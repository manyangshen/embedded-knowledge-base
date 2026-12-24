"""Guest setup and trace checks for qemu_virtio_lab.py --udev (Debian 13 amd64)."""
from pathlib import Path
import re
import shutil
import subprocess


def stage_tools(root):
    """Copy only the two trusted system programs and their dynamic dependencies."""
    # Never run ldd on a user-supplied guest binary. Ignore host LD_* overrides.
    programs = (Path('/usr/bin/udevadm'), Path('/usr/bin/setpriv'))
    sources = set(programs)
    for program in programs:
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


# Appended to INIT_COMMON, running as PID 1 in the disposable guest.
INIT = r'''export PATH=/usr/bin:/bin
umask 022
$bb mount -t devtmpfs devtmpfs /dev
$bb mkdir -p /etc/udev/rules.d /run /tmp
$bb mount -t tmpfs tmpfs /run
$bb ln -s busybox /bin/sh
$bb ln -s /usr/bin/udevadm /bin/systemd-udevd
echo 'root:x:0:0::/:/bin/sh' >/etc/passwd
echo 'labapp:x:1100:1100::/:/bin/sh' >>/etc/passwd
echo 'root:x:0:' >/etc/group
echo 'labapp:x:1100:' >>/etc/group
echo 'labread:x:1900:' >>/etc/group

# Even the allowed process cannot traverse this alternate path to the tool.
$bb mkdir -m 0700 /restricted
$bb ln -s /bin/busybox /restricted/busybox
$bb insmod /virtio_blk.ko
observe loaded
echo "TOOLS udev=$(udevadm --version) setpriv=$(/usr/bin/setpriv --version | $bb awk '{print $NF}')"
rule=/etc/udev/rules.d/80-lab.rules
write_rules() {
    # Record the latest event independently of the permission rule.
    echo 'SUBSYSTEM=="block", KERNEL=="vda", ENV{LAB_ACTION}="$env{ACTION}", ENV{LAB_SEQ}="$env{SEQNUM}"' >"$rule"
    $bb printf 'ACTION=="add", SUBSYSTEM=="block", KERNEL=="%s", GROUP="1900", MODE="0640", SYMLINK+="lab-disk"\n' "$1" >>"$rule"
}
write_rules vda1
/bin/systemd-udevd --daemon
udevadm control --ping
disk=/sys/class/block/vda
report() {
    sym=none
    if [ -L /dev/lab-disk ]; then sym=$($bb readlink /dev/lab-disk); fi
    last=$(udevadm info -q property --property=LAB_ACTION --value "$disk")
    seq=$(udevadm info -q property --property=LAB_SEQ --value "$disk")
    echo "RULE $1 last=$last seq=$seq $($bb stat -c 'uid=%u gid=%g mode=%a' /dev/vda) link=$sym"
}
$bb cat > /probe <<'APP'
set -eu
bb=/bin/busybox
read_disk() {
    echo "APP $1 pid=$$ uid=$($bb id -u) gid=$($bb id -g) groups=$($bb id -G)"
    rc=0
    byte=$($bb dd if=/dev/vda bs=1 count=1 status=none) || rc=$?
    echo "READ rc=$rc byte=$byte"
    if [ "$1" = fresh ]; then
        rc=0
        /restricted/busybox dd if=/dev/vda bs=1 count=1 status=none > /dev/null || rc=$?
        echo "EXEC rc=$rc"
    fi
}
read_disk "$1"
if [ "$1" = old ]; then
    echo ready > /run/ready
    while [ ! -f /run/updated ]; do $bb sleep 0.1; done
    read_disk retained
fi
APP
read_as() {
    /usr/bin/setpriv --reuid=1100 --regid=1100 "$1" -- /bin/sh /probe "$2"
}
udevadm trigger --settle --action=add "$disk"
report mismatch
read_as --groups=1900 mismatch
write_rules vda
udevadm control --reload
report reload
udevadm trigger --settle "$disk"
report change
read_as --groups=1900 change
udevadm trigger --settle --action=add "$disk"
report add
read_as --groups=1900 matched
echo "DIR restricted $($bb stat -c 'uid=%u mode=%a' /restricted)"
echo "ACCOUNT before groups=$($bb id -G labapp)"
# Synchronize on the first failed read, not on a guessed startup delay.
$bb mkfifo /run/ready
$bb chown 1100:1100 /run/ready
read_as --init-groups old &
child=$!
read -r phase < /run/ready
[ "$phase" = ready ]
$bb sed -i 's/^labread:x:1900:$/labread:x:1900:labapp/' /etc/group
echo "ACCOUNT after groups=$($bb id -G labapp)"
$bb touch /run/updated
wait "$child"
read_as --init-groups fresh
udevadm control --exit
echo 'END access'
$bb poweroff -f
'''


def verify(log):
    """Check the rule, same-process and fresh-process controls in order."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，权限实验记录不完整')
    tags = ('RUN ', 'GUEST ', 'OBS ', 'TOOLS ', 'RULE ', 'APP ', 'READ ', 'ACCOUNT ',
            'DIR ', 'EXEC ', 'END ', 'dd:', '/probe:')
    rows = iter(row for row in log.splitlines() if row.startswith(tags))

    def expect(pattern):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'权限记录缺失或不符，预期 {pattern.split()[0]}，实际 {row or "记录结束"}')
        return match.groups()

    def check_read(step, member, allowed):
        groups = '1100 1900' if member else '1100'
        pid, = expect(rf'APP {step} pid=([1-9]\d*) uid=1100 gid=1100 groups={groups}')
        if allowed:
            expect('READ rc=0 byte=Q')
        else:
            expect("dd: can't open '/dev/vda': Permission denied")
            expect('READ rc=1 byte=')
        return pid

    expect('RUN disk=on')
    expect(r'GUEST kernel=\S+')
    expect(r'OBS loaded bus=virtio\d+ module=1 driver=virtio_blk sys=(\d+:\d+) fs=devtmpfs node=\1')
    expect(r'TOOLS udev=\d+ setpriv=\d+[\d.]*')
    first, = expect(r'RULE mismatch last=add seq=(\d+) uid=0 gid=0 mode=600 link=none')
    check_read('mismatch', member=True, allowed=False)
    expect(f'RULE reload last=add seq={first} uid=0 gid=0 mode=600 link=none')
    change, = expect(r'RULE change last=change seq=(\d+) uid=0 gid=0 mode=600 link=none')
    check_read('change', member=True, allowed=False)
    add, = expect(r'RULE add last=add seq=(\d+) uid=0 gid=1900 mode=640 link=vda')
    if not int(first) < int(change) < int(add):
        raise ValueError('触发后的事件序号没有递增')
    check_read('matched', member=True, allowed=True)
    expect('DIR restricted uid=0 mode=700')
    expect('ACCOUNT before groups=1100')
    old = check_read('old', member=False, allowed=False)
    expect('ACCOUNT after groups=1100 1900')
    if check_read('retained', member=False, allowed=False) != old:
        raise ValueError('加组前后没有观测到同一进程')
    if check_read('fresh', member=True, allowed=True) == old:
        raise ValueError('缺少新进程的独立对照')
    expect(r'/probe: line \d+: /restricted/busybox: Permission denied')
    expect('EXEC rc=126')
    expect('END access')
    if next(rows, None) is not None:
        raise ValueError('存在重复或多余的权限记录')
