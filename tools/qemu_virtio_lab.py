#!/usr/bin/env python3
"""对照 QEMU 启动、热插拔与设备访问，或只核对已保存的串口记录。"""
import argparse
import importlib
import json
import lzma
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

# This runs as PID 1 only inside the guest. Its root is the initramfs, not vda.
INIT_COMMON = r'''#!/bin/busybox sh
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
'''

INIT = INIT_COMMON + r'''observe initial
$bb insmod /virtio_blk.ko
observe loaded
$bb mount -t devtmpfs devtmpfs /dev
observe mounted
echo 'END virtio'
$bb poweroff -f
'''


HOTPLUG_INIT = INIT_COMMON + r'''$bb mount -t devtmpfs devtmpfs /dev
$bb ln -s busybox /bin/sh
mods=/lib/modules/$($bb uname -r)
$bb mkdir -p "$mods" /etc
$bb mv /virtio_blk.ko "$mods/"
$bb depmod -a
mode=$($bb cat /proc/cmdline)
mode=${mode##*lab=}

# A completed file signals that the rule has finished, even on loader failure.
echo '$MODALIAS=virtio:d00000002.* 0:0 660 @/bin/sh /action' >/etc/mdev.conf
$bb cat >/action <<'RULE'
set -eu
bb=/bin/busybox
status=skipped
if [ ! -e /skip ]; then
    status=0
    $bb modprobe "$MODALIAS" 2>/loader.log || status=$?
fi
echo "EVENT action=$ACTION bus=${DEVPATH##*/} alias=$MODALIAS modprobe=$status" >/pending
$bb mv /pending /event
RULE

check_index() {
    dep=0
    if [ -r "$mods/modules.dep" ]; then dep=1; fi
    [ -s "$mods/virtio_blk.ko" ] && [ -s "$mods/modules.alias" ] || exit 4
    echo "INDEX ko=1 alias=1 dep=$dep"
}
case "$mode" in
    scan) $bb mdev -s ;;
    listen) $bb touch /skip; $bb mdev -d ;;
    missing) $bb rm "$mods/modules.dep"; $bb mdev -d ;;
    load) $bb mdev -d ;;
    *) exit 5 ;;
esac
check_index
observe initial
helper=0
if [ -e /proc/sys/kernel/hotplug ]; then helper=1; fi
echo "READY add helper=$helper"
while :; do
    for path in /sys/bus/virtio/devices/virtio*; do
        [ -r "$path/modalias" ] || continue
        alias=$($bb cat "$path/modalias")
        case "$alias" in virtio:d00000002*) break 2 ;; esac
    done
    $bb sleep 0.1
done
echo "ALIAS bus=${path##*/} alias=$alias"
if [ "$mode" = scan ]; then
    $bb mdev -s
    [ ! -e /event ]
    echo 'SCAN again'
else
    while [ ! -s /event ]; do $bb sleep 0.1; done
    $bb cat /event
    if [ -s /loader.log ]; then $bb cat /loader.log; fi
fi
observe inserted
if [ "$mode" != load ]; then
    if [ "$mode" = missing ]; then
        $bb depmod -a
        check_index
    fi
    $bb modprobe "$alias"
    observe manual
else
    echo 'READY remove'
    while [ -L "$path" ] || [ -b /dev/vda ]; do $bb sleep 0.1; done
    observe removed
    $bb touch /skip
    $bb rm /event
    echo 'READY reinsert'
    while [ ! -s /event ] || [ ! -b /dev/vda ]; do $bb sleep 0.1; done
    $bb cat /event
    observe reinserted
fi
echo 'END hotplug'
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


def access_lab(args):
    """Keep the original boot and hotplug labs usable as a standalone script."""
    modules = {'udev': 'qemu_udev_access', 'systemd': 'qemu_systemd_access',
               'replug': 'qemu_systemd_access', 'lifecycle': 'qemu_systemd_lifecycle',
               'multi': 'qemu_systemd_multi', 'identity': 'qemu_disk_identity',
               'fdseq': 'qemu_fdseq', 'parallel': 'qemu_udev_parallel',
               'wait': 'qemu_systemd_wait', 'sample': 'qemu_systemd_sample',
               'session': 'qemu_systemd_session'}
    flag = next((name for name in modules if getattr(args, name)), None)
    if not flag:
        return None
    module = modules[flag]
    required = [module]
    if args.lifecycle or args.multi or args.wait or args.sample or args.session:
        required.append('qemu_systemd_access')
    if args.identity or args.parallel:
        required.append('qemu_udev_access')
    for name in required:
        if not Path(__file__).with_name(name + '.py').is_file():
            raise ValueError(f'使用 --{flag} 时，请将同版本的 {name}.py 放在本脚本旁')
    try:
        lab = importlib.import_module(f'{__package__}.{module}' if __package__ else module)
    except ImportError as exc:
        raise ValueError(f'请同步更新 {"、".join(required)} 与主脚本：{exc}') from exc
    if not hasattr(lab, 'HOST_FILES') or (args.replug and not hasattr(lab, 'REPLUG_INIT')):
        raise ValueError(f'请同步更新 {module}.py 与主脚本')
    return lab


def stage_tools(root, host_files):
    """Only stage fixed system files and their dynamic dependencies."""
    # Never run ldd on a user-supplied guest binary. Ignore host LD_* overrides.
    programs = tuple(map(Path, host_files))
    sources = set(programs)
    for program in programs:
        if not program.is_file():
            raise ValueError(f'缺少主机文件 {program}，也可用 --replay 离线核对')
        output = subprocess.check_output(['/usr/bin/ldd', program], text=True,
                                         env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
        if 'not found' in output:
            raise ValueError(f'{program} 的主机动态库不完整')
        for line in output.splitlines():
            name = line.split('=>')[-1].strip()
            if name.startswith('/'):
                sources.add(Path(name.split()[0]))
    paths = set()
    for source in sources:
        dest = root / source.relative_to('/')
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        dest.chmod(0o755)
        paths.add(dest.relative_to(root))
        for parent in dest.parents:
            if parent == root:
                break
            parent.chmod(0o755)
            paths.add(parent.relative_to(root))
    # Make the guest tool reachable even with host umask 077.
    (root / 'bin').chmod(0o755)
    return sorted(paths)


def build_initramfs(root, busybox, module, init=INIT, *, host_files=(), fdseq=False):
    for dirname in ('bin', 'sys', 'dev', 'proc'):
        (root / dirname).mkdir()
    shutil.copyfile(busybox, root / 'bin/busybox')
    (root / 'bin/busybox').chmod(0o755)
    (root / 'init').write_text(init, encoding='ascii')
    (root / 'init').chmod(0o755)
    opener = lzma.open if module.name.endswith('.xz') else open
    with opener(module, 'rb') as src, (root / 'virtio_blk.ko').open('wb') as out:
        shutil.copyfileobj(src, out)
    files = b'bin\nbin/busybox\nsys\ndev\nproc\ninit\nvirtio_blk.ko\n'
    if fdseq:
        source = Path(__file__).with_name('qemu_fdseq.c')
        if not source.is_file():
            raise ValueError('请将同版本的 qemu_fdseq.c 放在本脚本旁')
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                        str(source), '-o', str(root / 'fdseq')], check=True)
        (root / 'fdseq').chmod(0o755)
        files += b'fdseq\n'
    if host_files:
        files += b''.join(str(p).encode() + b'\n' for p in stage_tools(root, host_files))
    with (root / 'root.cpio').open('wb') as archive:
        subprocess.run(['cpio', '--quiet', '-o', '-H', 'newc', '--owner=0:0'],
                       input=files, cwd=root, stdout=archive, check=True)


HOTPLUG_MODES = ('scan', 'listen', 'missing', 'load')


def verify_hotplug(log):
    """Check each boot, device identity and transition. No QMP or guest is needed."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，热插拔记录不完整')
    tags = ('RUN ', 'GUEST ', 'INDEX ', 'OBS ', 'READY ', 'ALIAS ', 'EVENT ', 'SCAN ', 'modprobe:', 'END ')
    rows = iter(row for row in log.splitlines() if row.startswith(tags))

    def take(pattern):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'{mode} 组记录缺失或不符，预期 {pattern.split()[0]}，实际 {row or "记录结束"}')
        return match.groups()

    def bound(stage, bus):
        take(rf'OBS {stage} bus={bus} module=1 driver=virtio_blk sys=(\d+:\d+) fs=devtmpfs node=\1')

    kernel = alias = None
    for mode in HOTPLUG_MODES:
        take(f'RUN hotplug={mode}')
        version, = take(r'GUEST kernel=(\S+)')
        take(f'INDEX ko=1 alias=1 dep={int(mode != "missing")}')
        take('OBS initial bus=none module=0 driver=none sys=none fs=devtmpfs node=none')
        take('READY add helper=0')
        bus, device = take(r'ALIAS bus=(virtio\d+) alias=(virtio:d00000002v[0-9a-fA-F]{8})')
        if kernel is None:
            kernel, alias = version, device
        if (kernel, alias) != (version, device):
            raise ValueError('四组应使用同一内核版本和同一类虚拟盘')
        if mode == 'scan':
            take('SCAN again')
        else:
            status = {'listen': 'skipped', 'missing': '1', 'load': '0'}[mode]
            take(f'EVENT action=add bus={bus} alias={alias} modprobe={status}')
            if mode == 'missing':
                take(r"modprobe: can't open 'modules\.dep': No such file or directory")
        if mode == 'load':
            bound('inserted', bus)
            take('READY remove')
            take('OBS removed bus=none module=1 driver=none sys=none fs=devtmpfs node=none')
            take('READY reinsert')
            new_bus, = take(rf'EVENT action=add bus=(virtio\d+) alias={alias} modprobe=skipped')
            bound('reinserted', new_bus)
        else:
            take(f'OBS inserted bus={bus} module=0 driver=none sys=none fs=devtmpfs node=none')
            if mode == 'missing':
                take('INDEX ko=1 alias=1 dep=1')
            bound('manual', bus)
        take('END hotplug')
    if next(rows, None) is not None:
        raise ValueError('存在重复或多余的热插拔记录')


REPLUG_MODES = ('release', 'hold')
FDSEQ_MODES = ('before-open', 'after-open')
PARALLEL_MODES = ('earlier', 'later')


def hotplug_run(base, root, mode, *, pair=None):
    """Wait for guest milestones before sending QMP commands over private pipes."""
    serial = root / f'{mode}.log'
    qmp = root / f'{mode}.jsonl'
    cmd = base + ['-serial', f'file:{serial.name}', '-qmp', 'stdio',
                  '-append', f'console=ttyS0 panic=1 loglevel=4 lab={mode}',
                  '-blockdev', 'driver=raw,node-name=labdisk,file.driver=file,'
                               'file.filename=disk.img,read-only=on']
    device = dict(driver='virtio-blk-pci', drive='labdisk')
    if pair is not None or mode in ('multi', 'sample') or mode in FDSEQ_MODES + PARALLEL_MODES:
        cmd += ['-blockdev', 'driver=raw,node-name=second,file.driver=file,'
                             'file.filename=second.img,read-only=on']
    if pair is not None:
        steps = []
        for marker, (image, label) in zip(('READY add helper=', 'READY second'), pair):
            params = dict(device, id=image, drive={'A': 'labdisk', 'B': 'second'}[image])
            if label is not None:
                params['serial'] = label
            steps.append((marker, 'device_add', params))
    elif mode in ('multi', 'sample'):
        # A and B coexist. Replace A with a different disk C after confirmed removal.
        cmd += ['-blockdev', 'driver=raw,node-name=third,file.driver=file,'
                             'file.filename=third.img,read-only=on']
        steps = [('READY add helper=', 'device_add', dict(device, id='first', serial='LAB-A')),
                 ('READY second', 'device_add', dict(device, id='second', drive='second', serial='LAB-B')),
                 ('READY remove', 'device_del', dict(id='first')),
                 ('READY reinsert', 'device_add', dict(device, id='third', drive='third', serial='LAB-C'))]
    elif mode in PARALLEL_MODES:
        steps = [('READY pair', 'device_add', dict(device, id='first', serial='LAB-A')),
                 ('READY pair', 'device_add', dict(device, id='second', drive='second', serial='LAB-B'))]
    elif mode in FDSEQ_MODES:
        cmd += ['-device', 'virtio-blk-pci,drive=labdisk,id=first,serial=LAB-A']
        steps = [('READY remove', 'device_del', dict(id='first')),
                 ('READY reinsert', 'device_add', dict(device, id='second', drive='second', serial='LAB-B'))]
    elif mode in REPLUG_MODES:
        # Same read-only backend and synthetic serial on both attachments.
        cmd += ['-device', 'virtio-blk-pci,drive=labdisk,id=first,serial=LAB-Q']
        device['serial'] = 'LAB-Q'
        steps = []
    else:
        steps = [('READY add helper=', 'device_add', dict(device, id='first'))]
    if mode in ('load', 'lifecycle') or mode in REPLUG_MODES:
        steps.extend([('READY remove', 'device_del', dict(id='first')),
                      ('READY reinsert', 'device_add', dict(device, id='second'))])
    replies = []
    with qmp.open('wb') as output, subprocess.Popen(cmd, cwd=root, stdin=subprocess.PIPE, stdout=output) as proc:
        def send(command, params):
            data = json.dumps({'execute': command, 'arguments': params})
            proc.stdin.write((data + '\n').encode())
            proc.stdin.flush()

        deadline = time.monotonic() + 90
        try:
            send('qmp_capabilities', {})
            while proc.poll() is None:
                if time.monotonic() >= deadline:
                    raise ValueError(f'{mode} 组等待超过 90 秒，请查最后一条串口记录与热插拔支持')
                # Read only complete replies. device_del acknowledges the request
                # before ACPI unplug completes. Wait for the matching device event.
                lines = qmp.read_bytes().split(b'\n')[:-1]
                for line in lines[len(replies):]:
                    reply = json.loads(line)
                    if 'error' in reply:
                        raise ValueError(f"QMP 命令失败：{reply['error']}")
                    replies.append(reply)
                if steps and serial.exists():
                    marker = steps[0][0]
                    deleted = any(r.get('event') == 'DEVICE_DELETED' and
                                  r.get('data', {}).get('device') == 'first' for r in replies)
                    if (marker != 'READY reinsert' or deleted) and marker.encode() in serial.read_bytes():
                        # Issue all requests for this milestone without a guest round trip.
                        while steps and steps[0][0] == marker:
                            _, command, params = steps.pop(0)
                            send(command, params)
                time.sleep(0.05)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            log = serial.read_text(errors='replace') if serial.exists() else ''
            print(log, end='' if log.endswith('\n') else '\n', flush=True)
    if proc.returncode or steps:
        raise ValueError(f'{mode} 组未完成热插拔，QEMU 退出码 {proc.returncode}')
    return log


def boot(args, access):
    logs = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        init = HOTPLUG_INIT if args.hotplug else INIT
        if access:
            init = INIT_COMMON + (access.REPLUG_INIT if args.replug else access.INIT)
        build_initramfs(root, args.busybox, args.module, init,
                        host_files=access.HOST_FILES if access else (), fdseq=args.fdseq)
        images = [('disk', b'Q' if access else b'')]
        if args.multi or args.sample:
            images = [('disk', b'A'), ('second', b'B'), ('third', b'C')]
        if args.identity or args.fdseq or args.parallel or args.wait or args.session:
            images = [('disk', b'A3'), ('second', b'B3')]
        for name, content in images:
            with (root / f'{name}.img').open('wb') as disk:
                disk.write(content)
                disk.truncate(1024 * 1024)
        base = [args.qemu, '-machine', 'pc', '-accel', 'tcg', '-m', '384M', '-nodefaults',
                '-display', 'none', '-nic', 'none', '-no-reboot',
                '-kernel', str(args.kernel.resolve()), '-initrd', 'root.cpio']
        for name in ('identity', 'wait', 'session'):
            if not getattr(args, name):
                continue
            for mode, pair in access.CASES.items():
                marker = f'RUN {name}={mode}\n'
                print(marker, end='', flush=True)
                logs.append(marker + hotplug_run(base, root, mode, pair=pair))
            return '\n'.join(logs)
        if args.lifecycle or args.multi or args.sample:
            mode = 'sample' if args.sample else 'multi' if args.multi else 'lifecycle'
            marker = f'RUN {mode}\n'
            print(marker, end='', flush=True)
            return marker + hotplug_run(base, root, mode)
        for name, modes in [('hotplug', HOTPLUG_MODES), ('replug', REPLUG_MODES),
                            ('fdseq', FDSEQ_MODES), ('parallel', PARALLEL_MODES)]:
            if not getattr(args, name):
                continue
            for mode in modes:
                marker = f'RUN {name}={mode}\n'
                print(marker, end='', flush=True)
                logs.append(marker + hotplug_run(base, root, mode))
            return '\n'.join(logs)
        base += ['-monitor', 'none', '-serial', 'stdio', '-append', 'console=ttyS0 panic=1 loglevel=4']
        for mode in (('on',) if access else ('off', 'on')):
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
    lab = parser.add_mutually_exclusive_group()
    lab.add_argument('--udev', action='store_true', help='运行或核对 udev 规则和进程权限实验')
    lab.add_argument('--hotplug', action='store_true', help='运行或核对四组 BusyBox mdev 热插拔实验')
    lab.add_argument('--systemd', action='store_true', help='运行或核对 systemd 服务的设备访问实验')
    lab.add_argument('--replug', action='store_true', help='对照设备重插后旧文件描述符和服务的实际读取')
    lab.add_argument('--lifecycle', action='store_true', help='用 udev 设备事件验证 systemd 服务自动启停和读回')
    lab.add_argument('--multi', action='store_true', help='对照两块虚拟盘共用服务和按设备实例化时的实际读回')
    lab.add_argument('--identity', action='store_true', help='交换两块虚拟盘的接入顺序，对照盘名、序列号和应用配置')
    lab.add_argument('--fdseq', action='store_true', help='对照打开节点前后换盘，验证描述符序列号和完整读回')
    lab.add_argument('--parallel', action='store_true', help='比较两盘 add 事件序号、udev 初始化顺序和非 root 读回')
    lab.add_argument('--wait', action='store_true', help='对照第二块盘在设备作业超时前后接入，核对两种服务的恢复')
    lab.add_argument('--sample', action='store_true', help='两次读取之间拔盘，比较直接写入与整条样本发布并验证换盘恢复')
    lab.add_argument('--session', action='store_true', help='对照服务重启和重载，用调用标识与轮次识别旧样本')
    args = parser.parse_args()
    if args.kernel and not (args.module and args.busybox):
        parser.error('--kernel 需要同时指定 --module 和 --busybox')
    if args.replay and (args.module or args.busybox):
        parser.error('核对记录请只指定 --replay')
    try:
        access = access_lab(args)
        if args.replay:
            log = args.replay.read_text(encoding='utf-8')
            label = '记录核对通过（未启动虚拟机）'
        else:
            log = boot(args, access)
            label = ('QEMU 采样会话实验通过' if args.session else
                     'QEMU 采样实验通过' if args.sample else
                     'QEMU 等待设备实验通过' if args.wait else
                     'QEMU 并发实验通过' if args.parallel else
                     'QEMU 换盘实验通过' if args.fdseq else
                     'QEMU 设备身份实验通过' if args.identity else
                     'QEMU 双盘实验通过' if args.multi else
                     'QEMU 自动启停实验通过' if args.lifecycle else
                     'QEMU 权限实验通过' if access else
                     '四次 QEMU 启动通过' if args.hotplug else '两次 QEMU 启动通过')
        if args.replug:
            access.verify_replug(log)
            print(f'{label}。已核对重插前后的设备实例、旧描述符、服务身份和实际字节数。', file=sys.stderr)
            return 0
        if access:
            access.verify(log)
            print(f'{label}。{access.SUMMARY}', file=sys.stderr)
            return 0
        if args.hotplug:
            verify_hotplug(log)
            print(f'{label}。已核对扫描、监听、索引缺失与按别名加载，以及拔盘和重插。', file=sys.stderr)
            return 0
        number = verify(log)
    except (OSError, EOFError, ValueError, lzma.LZMAError, subprocess.CalledProcessError) as exc:
        print(f'实验未通过。{exc}', file=sys.stderr)
        return 1
    print(f'{label}。无盘时加载模块仍无 vda。有盘时先出现 sysfs 设备号 {number}，'
          '挂载 devtmpfs 后 /dev/vda 的设备号才与之相同。', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
