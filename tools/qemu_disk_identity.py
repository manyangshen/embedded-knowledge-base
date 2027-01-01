"""Two read-only disks, swapped enumeration and deliberately ambiguous inventory."""
import re

if __package__:
    from .qemu_udev_access import HOST_FILES, UDEV_SETUP
else:
    from qemu_udev_access import HOST_FILES, UDEV_SETUP

SUMMARY = '已核对两种接入顺序的实际计算结果，以及六种身份或规则异常时整组拒用配置。'

# Host-side plan only. The application does not read the test name or QMP input.
A, B = ('A', 'LAB-A'), ('B', 'LAB-B')
CASES = {
    'ab': (A, B),
    'ba': (B, A),
    'duplicate': (A, ('B', 'LAB-A')),
    'missing': (A, ('B', None)),
    'unknown': (A, ('B', 'LAB-X')),
    'swapped': (('A', 'LAB-B'), ('B', 'LAB-A')),
    'property': (A, B),
    'noalias': (A, B),
}

INIT = UDEV_SETUP + r'''$bb insmod /virtio_blk.ko
$bb cat > /etc/udev/rules.d/60-lab.rules <<'RULES'
SUBSYSTEM=="block", KERNEL=="vd[ab]", GROUP="1900", MODE="0640", ENV{LAB_ACTION}="$env{ACTION}"
SUBSYSTEM=="block", KERNEL=="vd[ab]", ATTRS{serial}=="?*", ENV{ID_SERIAL}="$attr{serial}", SYMLINK+="disk/by-id/virtio-$env{ID_SERIAL}"
RULES
# Inject two rule faults before starting udev. The application never inspects the boot parameters.
case "$($bb cat /proc/cmdline)" in
    *" lab=property") echo 'KERNEL=="vdb", ENV{ID_SERIAL}="LAB-X"' > /etc/udev/rules.d/90-test.rules ;;
    *" lab=noalias") echo 'KERNEL=="vdb", SYMLINK-="disk/by-id/virtio-LAB-B"' > /etc/udev/rules.d/90-test.rules ;;
esac
echo 2 > /etc/LAB-A.gain
echo 5 > /etc/LAB-B.gain
$bb cat > /pair <<'APP'
set -eu
bb=/bin/busybox
echo "APP uid=$($bb id -u) groups=$($bb id -G)"
probe() {
    sys=/sys/class/block/$1
    serial=$($bb cat "$sys/serial")
    props=$(udevadm info -q property "$sys")
    id=$(echo "$props" | $bb sed -n 's/^ID_SERIAL=//p')
    links=$(echo "$props" | $bb sed -n 's/^DEVLINKS=//p')
    action=$(echo "$props" | $bb sed -n 's/^LAB_ACTION=//p')
    target=none
    if [ -n "$id" ] && [ -L "/dev/disk/by-id/virtio-$id" ]; then
        target=$($bb readlink -f "/dev/disk/by-id/virtio-$id")
    fi
    dev=$($bb stat -c '%t:%T' "/dev/$1")
    dev=$($bb printf '%d:%d' "0x${dev%:*}" "0x${dev#*:}")
    [ "$dev" = "$($bb cat "$sys/dev")" ]
    data=$($bb dd if="/dev/$1" bs=1 count=2 status=none)
    case "$data" in [AB][0-9]) ;; *) exit 1 ;; esac
    raw=${data#?}
    gain=$($bb cat "/etc/$2.gain")
    echo "DISK $1 dev=$dev seq=$($bb cat "$sys/diskseq") action=$action serial=${serial:-none} id=${id:-none} link=$target devlinks=${links:-none}"
    echo "CONTROL $1 data=$data slot=$2 gain=$gain result=$((gain * raw))"
}
reject() {
    echo "REJECT reason=$1 applied=0"
    exit 2
}
apply() {
    gain=$($bb cat "/etc/$2.gain")
    echo "APPLY $1 profile=$2 gain=$gain result=$((gain * $3))"
}
# Baseline assigns profiles by kernel name. Decide on the entire pair before applying either.
probe vda LAB-A
a=$serial aid=$id at=$target ad=$data ar=$raw
probe vdb LAB-B
[ -n "$a" ] && [ -n "$serial" ] || reject missing
[ "$a" != "$serial" ] || reject duplicate
case "$a,$serial" in LAB-A,LAB-B|LAB-B,LAB-A) ;; *) reject unknown ;; esac
[ "$aid" = "$a" ] && [ "$id" = "$serial" ] || reject property
[ "$at" = /dev/vda ] && [ "$target" = /dev/vdb ] || reject link
[ "$a" = "LAB-${ad%?}" ] && [ "$serial" = "LAB-${data%?}" ] || reject marker
apply vda "$a" "$ar"
apply vdb "$serial" "$raw"
APP
/bin/systemd-udevd --daemon
udevadm control --ping
echo "TOOLS udev=$(udevadm --version) setpriv=$(/usr/bin/setpriv --version | $bb awk '{print $NF}')"
echo "READY add helper=udev"
udevadm wait --timeout=8 /dev/vda
echo "READY second"
udevadm wait --timeout=8 /dev/vdb
rc=0
/usr/bin/setpriv --reuid=1100 --regid=1100 --groups=1900 -- /bin/sh /pair || rc=$?
echo "RESULT rc=$rc"
udevadm control --exit
echo 'END identity'
$bb poweroff -f
'''


def verify(log):
    """Check both boots and all six negative controls, not just the application's verdict."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，身份实验记录不完整')
    tags = ('RUN ', 'GUEST ', 'TOOLS ', 'READY ', 'APP ', 'DISK ', 'CONTROL ', 'APPLY ',
            'REJECT ', 'RESULT ', 'END ', 'dd:', 'setpriv:', '/pair:')
    rows = iter(line for line in log.splitlines() if line.startswith(tags))

    def expect(pattern):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'{mode} 组预期 {pattern}，实际 {row or "记录结束"}')
        return match.groups()

    gains = {'A': 2, 'B': 5}
    versions = None
    for mode, pair in CASES.items():
        expect(f'RUN identity={mode}')
        kernel, = expect(r'GUEST kernel=(\S+)')
        tools, = expect(r'TOOLS (udev=\d+ setpriv=\d+[\d.]*)')
        if versions is not None and (kernel, tools) != versions:
            raise ValueError(f'{mode} 组内核或工具版本与首组不符')
        versions = kernel, tools
        expect('READY add helper=udev')
        expect('READY second')
        expect('APP uid=1100 groups=1100 1900')
        first_number = None
        last_seq = 0
        link = None
        for name, slot, (image, serial) in zip(('vda', 'vdb'), 'AB', pair):
            label = serial or 'none'
            prop = 'LAB-X' if mode == 'property' and name == 'vdb' else label
            # DEVLINKS records the name claimed at rule evaluation, even if a later
            # rule changes ID_SERIAL or another disk wins the same link.
            claimed = f'/dev/disk/by-id/virtio-{label}' if serial else 'none'
            if mode == 'noalias' and name == 'vdb':
                claimed = 'none'
            target = f'/dev/{name}'
            if name == 'vdb' and mode in ('missing', 'noalias', 'property'):
                target = 'none'
            if mode == 'duplicate':
                # Neither claimant has a higher priority. Require a single consistent target.
                target = link or '/dev/vd[ab]'
            number, seq, link = expect(rf'DISK {name} dev=(\d+:\d+) seq=([1-9]\d*) action=add '
                                       rf'serial={label} id={prop} link=({target}) devlinks={claimed}')
            if number == first_number or int(seq) <= last_seq:
                raise ValueError(f'{mode} 组缺少两块独立、依次接入的磁盘')
            first_number, last_seq = number, int(seq)
            gain = gains[slot]
            expect(f'CONTROL {name} data={image}3 slot=LAB-{slot} gain={gain} result={3 * gain}')
        if mode in ('ab', 'ba'):
            for name, (image, _) in zip(('vda', 'vdb'), pair):
                gain = gains[image]
                expect(f'APPLY {name} profile=LAB-{image} gain={gain} result={3 * gain}')
            expect('RESULT rc=0')
        else:
            reason = {'swapped': 'marker', 'noalias': 'link'}.get(mode, mode)
            expect(f'REJECT reason={reason} applied=0')
            expect('RESULT rc=2')
        expect('END identity')
    if next(rows, None) is not None:
        raise ValueError('存在多余的设备身份记录')
