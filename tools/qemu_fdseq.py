"""Check the identity of the open disk across a controlled replacement."""
import re

HOST_FILES = ()
SUMMARY = '已核对设备号复用、旧描述符短读、两次拒用旧配置和新盘读回。'

INIT = r'''$bb mount -t devtmpfs devtmpfs /dev
$bb insmod /virtio_blk.ko
mode=$($bb cat /proc/cmdline)
mode=${mode##*lab=}
snapshot() {
    set -- /dev/vd?
    [ "$#" = 1 ] && [ -b "$1" ] || exit 3
    disk=${1##*/}
    sys=/sys/class/block/$disk
    seq=$($bb cat "$sys/diskseq")
    serial=$($bb cat "$sys/serial")
    dev=$($bb cat "$sys/dev")
    [ "$seq" = "$($bb cat "$sys/diskseq")" ] || exit 3
    echo "DISK $disk dev=$dev seq=$seq serial=$serial"
}
snapshot
first=$seq profile=$serial
exec 3</dev/vda
/fdseq guard "$first" "$profile" <&3
case "$mode" in
    before-open) exec 3<&- ;;
    after-open) ;;
    *) exit 4 ;;
esac
# Command substitution itself can temporarily allocate fd 3 for a pipe.
if [ -L /proc/$$/fd/3 ]; then
    echo "ARM fd=$($bb readlink /proc/$$/fd/3)"
else
    echo "ARM fd=closed"
fi
echo "READY remove"
i=0
while [ -e /sys/class/block/vda ] || [ -e /dev/vda ]; do
    i=$((i+1)); [ "$i" -lt 200 ]; $bb sleep 0.05
done
echo "REMOVED sys=none node=none"
echo "READY reinsert"
i=0
until [ -b /dev/vda ] || [ -b /dev/vdb ]; do
    i=$((i+1)); [ "$i" -lt 200 ]; $bb sleep 0.05
done
snapshot
if [ "$mode" = before-open ]; then
    exec 3</dev/vda
    /fdseq control "$first" "$profile" <&3
fi
echo "RETRY fd=$($bb readlink /proc/$$/fd/3)"
rc=0
/fdseq guard "$first" "$profile" <&3 || rc=$?
echo "RESULT rc=$rc"
[ "$rc" = 2 ]
exec 3<&-
exec 3<"/dev/$disk"
/fdseq guard "$seq" "$serial" <&3
exec 3<&-
echo "END fdseq"
$bb poweroff -f
'''


def verify(log):
    """Correlate the guest's observations with the ioctl and pread on its open fd."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，换盘实验记录不完整')
    tags = ('RUN ', 'GUEST ', 'DISK ', 'ARM ', 'READY ', 'REMOVED ', 'RETRY ', 'FD ',
            'READ ', 'RECHECK ', 'CONTROL ', 'APPLY ', 'REJECT ', 'RESULT ', 'END ')
    rows = iter(line for line in log.splitlines() if line.startswith(tags))

    def expect(pattern):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'{mode} 组预期 {pattern}，实际 {row or "记录结束"}')
        return match.groups()

    def disk(node, profile):
        dev, seq = expect(fr'DISK {node} dev=([1-9]\d*:\d+) seq=([1-9]\d*) serial=LAB-{profile}')
        if int(seq) >= 2**64:
            raise ValueError('diskseq 超出 64 位无符号整数范围')
        return dev, seq

    def success(dev, seq, profile, gain):
        expect(f'FD guard dev={dev} expected={seq} actual={seq} profile=LAB-{profile}')
        expect('READ offset=0 bytes=2')
        expect(f'RECHECK actual={seq}')
        expect(f'APPLY data={profile}3 gain={gain} result={3 * gain}')

    version = None
    for mode in ('before-open', 'after-open'):
        expect(f'RUN fdseq={mode}')
        kernel, = expect(r'GUEST kernel=(\S+)')
        if version is not None and version != kernel:
            raise ValueError('两次启动的内核版本不一致')
        version = kernel
        before = mode == 'before-open'
        a, first = disk('vda', 'A')
        success(a, first, 'A', 2)
        expect('ARM fd=closed' if before else 'ARM fd=/dev/vda')
        expect('READY remove')
        expect('REMOVED sys=none node=none')
        expect('READY reinsert')
        b, second = disk('vda' if before else 'vdb', 'B')
        if (a == b) != before or int(second) <= int(first):
            raise ValueError(f'{mode} 组设备号复用情况或实例序号与预期不符')
        if before:
            expect(f'FD control dev={b} expected={first} actual={second} profile=LAB-A')
            expect('READ offset=0 bytes=2')
            expect('CONTROL data=B3 gain=2 result=6')
            expect('RETRY fd=/dev/vda')
            expect(f'FD guard dev={b} expected={first} actual={second} profile=LAB-A')
            expect('REJECT reason=changed applied=0')
        else:
            expect(r'RETRY fd=/dev/vda \(deleted\)')
            expect(f'FD guard dev={a} expected={first} actual={first} profile=LAB-A')
            expect('READ offset=0 bytes=0')
            expect('REJECT reason=short applied=0')
        expect('RESULT rc=2')
        success(b, second, 'B', 5)
        expect('END fdseq')
    if next(rows, None) is not None:
        raise ValueError('换盘记录尾部有多余观察')
