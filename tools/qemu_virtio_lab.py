#!/usr/bin/env python3
"""对照两次 QEMU 启动，或只核对已保存的串口记录。"""
import argparse
import lzma
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

# This runs as PID 1 only inside the guest. Its root is the initramfs, not vda.
INIT = r'''#!/bin/busybox sh
set -eu
[ "$$" = 1 ] || exit 2
bb=/bin/busybox
$bb mount -t proc proc /proc
$bb mount -t sysfs sysfs /sys
echo "GUEST kernel=$($bb uname -r)"
observe() {
    bus=none driver=none module=0 sys=none node=none fs=none
    for path in /sys/bus/virtio/devices/virtio*; do
        [ -f "$path/device" ] || continue
        [ "$($bb cat "$path/device")" = 0x0002 ] || continue
        bus=${path##*/}
        if [ -L "$path/driver" ]; then
            link=$($bb readlink "$path/driver")
            driver=${link##*/}
        fi
    done
    if [ -d /sys/module/virtio_blk ]; then module=1; fi
    if [ -f /sys/class/block/vda/dev ]; then
        [ -e "/sys/bus/virtio/devices/$bus/block/vda" ] || exit 3
        sys=$($bb cat /sys/class/block/vda/dev)
    fi
    while read -r source target kind rest; do
        if [ "$target" = /dev ]; then fs=$kind; fi
    done < /proc/mounts
    if [ -b /dev/vda ]; then
        node=$($bb stat -c '%t:%T' /dev/vda)
        node=$($bb printf '%d:%d' "0x${node%:*}" "0x${node#*:}")
    fi
    echo "OBS $1 bus=$bus module=$module driver=$driver sys=$sys fs=$fs node=$node"
}
observe initial
$bb insmod /virtio_blk.ko
observe loaded
$bb mount -t devtmpfs devtmpfs /dev
observe mounted
echo 'END virtio'
$bb poweroff -f
'''


def verify(log):
    """Match two whole lab runs in order, without assuming a fixed major number."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，请查看首次异常和 /init 输出')
    rows = [s for s in log.splitlines() if s.startswith(('RUN ', 'GUEST ', 'OBS ', 'END '))]
    if len(rows) != 12:
        raise ValueError('需要两次完整启动的记录，不能缺行、重复或拼接额外轮次')
    if not re.fullmatch(r'GUEST kernel=\S+', rows[1]) or rows[1] != rows[7]:
        raise ValueError('两次启动应使用同一内核版本')
    expected = [
        'OBS initial bus=none module=0 driver=none sys=none fs=none node=none',
        'OBS loaded bus=none module=1 driver=none sys=none fs=none node=none',
        'OBS mounted bus=none module=1 driver=none sys=none fs=devtmpfs node=none',
    ]
    if rows[:6] != ['RUN disk=off', rows[1], *expected, 'END virtio']:
        raise ValueError('无盘对照不符，检查是否接入额外设备或内建了 virtio_blk')
    match = re.fullmatch(r'OBS loaded bus=(virtio[0-9]+) module=1 driver=virtio_blk '
                         r'sys=([0-9]+:[0-9]+) fs=none node=none', rows[9])
    if not match:
        raise ValueError('有盘组加载后未得到预期绑定与设备号，请查客体内核配置和模块版本')
    bus, number = match.groups()
    if rows[6:] != ['RUN disk=on', rows[7],
                    f'OBS initial bus={bus} module=0 driver=none sys=none fs=none node=none',
                    rows[9],
                    f'OBS mounted bus={bus} module=1 driver=virtio_blk sys={number} fs=devtmpfs node={number}',
                    'END virtio']:
        raise ValueError('有盘组的设备、顺序或节点不一致，请核对总线、挂载视图及主次设备号')
    return number


def build_initramfs(root, busybox, module):
    for dirname in ('bin', 'sys', 'dev', 'proc'):
        (root / dirname).mkdir()
    shutil.copyfile(busybox, root / 'bin/busybox')
    (root / 'bin/busybox').chmod(0o755)
    (root / 'init').write_text(INIT, encoding='ascii')
    (root / 'init').chmod(0o755)
    opener = lzma.open if module.name.endswith('.xz') else open
    with opener(module, 'rb') as src, (root / 'virtio_blk.ko').open('wb') as out:
        shutil.copyfileobj(src, out)
    files = b'bin\nbin/busybox\nsys\ndev\nproc\ninit\nvirtio_blk.ko\n'
    with (root / 'root.cpio').open('wb') as archive:
        subprocess.run(['cpio', '--quiet', '-o', '-H', 'newc', '--owner=0:0'],
                       input=files, cwd=root, stdout=archive, check=True)


def boot(args):
    logs = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        build_initramfs(root, args.busybox, args.module)
        with (root / 'disk.img').open('wb') as disk:
            disk.truncate(1024 * 1024)
        base = [args.qemu, '-machine', 'pc', '-accel', 'tcg', '-m', '384M', '-nodefaults',
                '-display', 'none', '-monitor', 'none', '-serial', 'stdio', '-nic', 'none',
                '-no-reboot', '-kernel', str(args.kernel.resolve()), '-initrd', 'root.cpio',
                '-append', 'console=ttyS0 panic=1 loglevel=4']
        for mode in ('off', 'on'):
            drive = ['-drive', 'file=disk.img,format=raw,if=virtio,readonly=on'] if mode == 'on' else []
            marker = f'RUN disk={mode}\n'
            print(marker, end='', flush=True)
            try:
                result = subprocess.run(base + drive, cwd=root, stdin=subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
            except subprocess.TimeoutExpired as exc:
                print((exc.stdout or b'').decode(errors='replace'))
                raise ValueError('客体 90 秒内未退出，请检查串口和 /init') from exc
            output = result.stdout.decode(errors='replace')
            print(output, end='' if output.endswith('\n') else '\n')
            result.check_returncode()
            logs.append(marker + output)
    return '\n'.join(logs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--replay', type=Path, help='只核对本实验记录，不启动 QEMU')
    mode.add_argument('--kernel', type=Path, help='客体 x86-64 vmlinuz，virtio_pci 内建，virtio_blk 为模块')
    parser.add_argument('--module', type=Path, help='与客体内核配套的 virtio_blk.ko 或 .ko.xz')
    parser.add_argument('--busybox', type=Path, help='静态链接的 x86-64 BusyBox')
    parser.add_argument('--qemu', default='qemu-system-x86_64', help='QEMU 命令名或绝对路径')
    args = parser.parse_args()
    if args.kernel and not (args.module and args.busybox):
        parser.error('--kernel 需要同时指定 --module 和 --busybox')
    if args.replay and (args.module or args.busybox):
        parser.error('核对记录请只指定 --replay')
    try:
        if args.replay:
            log = args.replay.read_text(encoding='utf-8')
            label = '记录核对通过（未启动虚拟机）'
        else:
            log = boot(args)
            label = '两次 QEMU 启动通过'
        number = verify(log)
    except (OSError, EOFError, ValueError, lzma.LZMAError, subprocess.CalledProcessError) as exc:
        print(f'实验未通过。{exc}', file=sys.stderr)
        return 1
    print(f'{label}。无盘时加载模块仍无 vda。有盘时先出现 sysfs 设备号 {number}，'
          '挂载 devtmpfs 后 /dev/vda 的设备号才与之相同。', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
