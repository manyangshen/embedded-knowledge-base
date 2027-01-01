"""Hold both guest add events before permissions and release one at a time."""
import re

if __package__:
    from .qemu_udev_access import HOST_FILES, UDEV_SETUP
else:
    from qemu_udev_access import HOST_FILES, UDEV_SETUP

SUMMARY = '已核对两次启动中重叠的 add 事件、两种放行顺序、等待结果和逐盘非 root 读回。'

INIT = UDEV_SETUP + r'''$bb insmod /virtio_blk.ko
export SYSTEMD_COLORS=0
# Short bounded fault injection for this isolated guest only.
$bb cat >/gate <<'GATE'
set -eu
bb=/bin/busybox
echo "$SEQNUM" >"/run/$1.seq"
i=0
while [ ! -e "/run/$1.go" ]; do
    i=$((i+1)); [ "$i" -lt 400 ]; $bb sleep 0.05
done
GATE
$bb cat >/etc/udev/rules.d/60-lab.rules <<'RULES'
ACTION=="add", SUBSYSTEM=="block", KERNEL=="vd[ab]", PROGRAM=="/bin/sh /gate %k", GROUP="1900", MODE="0640", ENV{LAB_SEQ}="$env{SEQNUM}"
RULES
$bb cat >/probe <<'APP'
set -eu
bb=/bin/busybox
echo "APP $1 uid=$($bb id -u) groups=$($bb id -G)"
for disk in vda vdb; do
    if result=$($bb dd if="/dev/$disk" bs=1 count=2 status=none 2>&1); then
        echo "READ $disk rc=0 data=$result"
    else
        echo "READ $disk rc=$? error=$result"
    fi
done
APP
probe() {
    for disk in vda vdb; do
        stat=$($bb stat -c '%g:%a' "/dev/$disk")
        echo "NODE $disk gid:mode=$stat"
    done
    /usr/bin/setpriv --reuid=1100 --regid=1100 --groups=1900 -- /bin/sh /probe "$1"
}
release() {
    $bb touch "/run/$1.go"
    udevadm wait --timeout=8 "/dev/$1"
    seq=$(udevadm info -q property --property=LAB_SEQ --value "/dev/$1")
    echo "DONE $1 seq=$seq"
}
/bin/systemd-udevd --daemon --children-max=8
udevadm control --ping
echo "TOOLS udev=$(udevadm --version) setpriv=$(/usr/bin/setpriv --version | $bb awk '{print $NF}')"
echo "READY pair"
udevadm wait --timeout=8 --initialized=no /dev/vda /dev/vdb
echo "NODES rc=$?"
i=0
until [ -s /run/vda.seq ] && [ -s /run/vdb.seq ]; do
    i=$((i+1)); [ "$i" -lt 160 ]; $bb sleep 0.05
done
for disk in vda vdb; do
    echo "PENDING $disk seq=$($bb cat /run/$disk.seq) serial=$($bb cat /sys/class/block/$disk/serial)"
done
probe pending
early=vda late=vdb
if [ "$($bb cat /run/vda.seq)" -gt "$($bb cat /run/vdb.seq)" ]; then early=vdb late=vda; fi
case "$($bb cat /proc/cmdline)" in
    *" lab=earlier") first=$early second=$late ;;
    *" lab=later") first=$late second=$early ;;
    *) exit 4 ;;
esac
release "$first"
rc=0
msg=$(udevadm settle --timeout=1 2>&1) || rc=$?
echo "SETTLE one rc=$rc $msg"
probe one
release "$second"
udevadm wait --timeout=8 --settle /dev/vda /dev/vdb
echo "SETTLE both rc=$?"
probe both
udevadm control --exit
echo "END parallel"
$bb poweroff -f
'''


def verify(log):
    """Sort by the kernel's event numbers, not the disk names or log line order."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，并发实验记录不完整')
    tags = ('RUN ', 'GUEST ', 'TOOLS ', 'READY ', 'NODES ', 'PENDING ', 'NODE ',
            'APP ', 'READ ', 'DONE ', 'SETTLE ', 'END ')
    rows = iter(line for line in log.splitlines() if line.startswith(tags))

    def expect(pattern):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'{mode} 组预期 {pattern}，实际 {row or "记录结束"}')
        return match.groups()

    def probe(phase, allowed):
        for node in serial:
            perms = '1900:640' if node in allowed else '0:600'
            expect(f'NODE {node} gid:mode={perms}')
        expect(f'APP {phase} uid=1100 groups=1100 1900')
        for node, label in serial.items():
            if node in allowed:
                expect(f'READ {node} rc=0 data={label}3')
            else:
                expect(f"READ {node} rc=1 error=dd: can't open '/dev/{node}': Permission denied")

    versions = None
    for mode in ('earlier', 'later'):
        expect(f'RUN parallel={mode}')
        kernel, = expect(r'GUEST kernel=(\S+)')
        tools, = expect(r'TOOLS (udev=\d+ setpriv=\d+[\d.]*)')
        if versions is not None and versions != (kernel, tools):
            raise ValueError('两组内核或工具版本不同')
        versions = kernel, tools
        expect('READY pair')
        expect('NODES rc=0')
        seq, serial = {}, {}
        for disk in ('vda', 'vdb'):
            event, serial[disk] = expect(fr'PENDING {disk} seq=([1-9]\d*) serial=LAB-([AB])')
            seq[disk] = int(event)
        if len(set(seq.values())) != 2 or len(set(serial.values())) != 2:
            raise ValueError(f'{mode} 组事件序号或盘标识重复')
        first, second = sorted(seq, key=seq.get, reverse=(mode == 'later'))
        probe('pending', set())
        expect(f'DONE {first} seq={seq[first]}')
        expect(r'SETTLE one rc=1 Timed out while waiting for udev queue to empty\.')
        probe('one', {first})
        expect(f'DONE {second} seq={seq[second]}')
        expect('SETTLE both rc=0')
        probe('both', {first, second})
        expect('END parallel')
    if next(rows, None) is not None:
        raise ValueError('并发记录尾部有多余观察')
