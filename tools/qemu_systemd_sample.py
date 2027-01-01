"""Unplug a required disk between two reads and inspect both publication paths."""
import re

if __package__:
    from .qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init
else:
    from qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init

HOST_FILES = SYSTEMD_FILES + ('/usr/bin/udevadm',)
SUMMARY = '已核对半条记录、停服清理、换盘后的完整样本及旧描述符的读回。'

_UNITS = r'''$bb mkdir -p /etc/udev/rules.d
$bb ln -s /usr/bin/udevadm /bin/systemd-udevd
$bb cat > /etc/udev/rules.d/80-lab.rules <<'RULES'
SUBSYSTEM=="block", KERNEL=="vd[ab]", TAG+="systemd", GROUP="1900", MODE="0640", ENV{SYSTEMD_WANTS}+="sampler.service"
RULES
$bb cat >/sample <<'APP'
set -eu
bb=/bin/busybox
cd /run/log
uid=$($bb id -u)
read_disk() {
    seq=$($bb cat "/sys/class/block/$1/diskseq")
    byte=$($bb dd if="/dev/$1" bs=1 count=1 status=none)
    # The three lab images contain one printable marker each.
    [ "LAB-$byte" = "$($bb cat "/sys/class/block/$1/serial")" ]
    echo "READ round=$round pid=$$ uid=$uid disk=$1 seq=$seq byte=$byte" >"$round.$1"
}
while :; do
    if [ -s /run/request ]; then
        read -r round </run/request
        if [ ! -e "$round.done" ]; then
            read_disk vdb
            printf '%s:%s' "$round" "$byte" >direct
            printf '%s:%s' "$round" "$byte" >pending
            $bb touch "$round.first"
            # The controller never releases round 2. Only a device event stops us.
            while [ ! -e "/run/continue.$round" ]; do $bb sleep 0.1; done
            read_disk vda
            printf '%s' "$byte" >>direct
            printf '%s' "$byte" >>pending
            $bb mv pending current
            $bb touch "$round.done"
        fi
    fi
    $bb sleep 0.1
done
APP
$bb cat >/discard <<'POST'
set -eu
bb=/bin/busybox
cd /run/log
if [ -f pending ]; then
    echo "DISCARD pending=$($bb cat pending) uid=$($bb id -u)" >>discard
    $bb rm pending
fi
POST
cd /etc/systemd/system
$bb cat >sampler.service <<'UNIT'
[Unit]
DefaultDependencies=no
BindsTo=dev-vda.device dev-vdb.device
After=dev-vda.device dev-vdb.device
[Service]
User=1100
Group=1100
SupplementaryGroups=1900
DevicePolicy=closed
DeviceAllow=/dev/vda r
DeviceAllow=/dev/vdb r
ExecStart=/bin/sh /sample
ExecStopPost=/bin/sh /discard
UNIT
'''

_CONTROLLER = r'''disk() {
    wait_for test -b "/dev/$1"
    udevadm wait --timeout=8 "/dev/$1"
    sys=/sys/class/block/$1
    echo "DISK $1 seq=$($bb cat "$sys/diskseq") serial=$($bb cat "$sys/serial")"
}
unit() {
    systemctl show sampler.service -p ActiveState -p MainPID -p BindsTo -p After >/run/state
    $bb awk -F= '
        $1=="ActiveState" { state=$2 }
        $1=="MainPID" { pid=$2 }
        $1=="BindsTo" { binds=$2 }
        $1=="After" { after=" " $2 " " }
        END { print "UNIT sampler.service state=" state " pid=" pid " ordered=" (index(after," dev-vda.device ") && index(after," dev-vdb.device ")) " binds=" binds }
    ' /run/state
}
stopped() {
    [ "$(systemctl show sampler.service --value -p ActiveState)" = inactive ]
}
begin() {
    echo "$1" >/run/next
    $bb mv /run/next /run/request
    wait_for test -f "$1.first"
    unit
    $bb cat "$1.vdb"
}
finish() {
    $bb touch "/run/continue.$1"
    wait_for test -f "$1.done"
    $bb cat "$1.vda"
}
report() {
    case "$4" in
        "$2":B[AC]) verdict=fresh ;;
        [1-3]:B[AC]) verdict=stale ;;
        *) verdict=partial ;;
    esac
    echo "VIEW $1 $3 value=$4 verdict=$verdict"
}
view() {
    # The writer is paused, done or stopped at each snapshot.
    for file in direct current pending; do
        if [ -e "$file" ]; then
            value=$($bb cat "$file")
            report "$1" "$2" "$file" "$value"
        else
            echo "VIEW $1 $file absent"
        fi
    done
}
cd /run/log
echo "READY add helper=udev"
disk vda
echo "READY second"
disk vdb
begin 1
finish 1
view baseline 1
begin 2
view paused 2
echo "READY remove"
wait_for test ! -e /dev/vda
wait_for test ! -e /sys/class/block/vda
wait_for stopped
echo "REMOVED vda sys=none node=none"
unit
$bb cat discard
[ ! -e 2.vda ] && [ ! -e 2.done ] || exit 1
view stopped 2
$bb rm /run/request
echo "READY reinsert"
disk vda
disk vdb
begin 3
view resumed 3
exec 3<current
echo "OPEN current fd=3"
finish 3
view completed 3
# Read this descriptor for the first time only after the rename.
held=$($bb cat <&3)
exec 3<&-
report completed 3 held-fd "$held"
'''

INIT = udev_init(_UNITS, _CONTROLLER)


def verify(log):
    """Require both publication paths at the same barriers, including the unplug gap."""
    rows, expect = observations(log, ('UDEV ', 'VIEW ', 'DISCARD ', 'sampler.service:'))

    def literal(line):
        expect(re.escape(line), label=line)

    def disk(name, letter):
        seq, = expect(rf'DISK {name} seq=([1-9]\d*) serial=LAB-{letter}',
                      label=f'{name} 的 LAB-{letter} 身份与磁盘序号')
        return seq

    def unit(state):
        pid, binds = expect(rf'UNIT sampler\.service state={state} pid=(0|[1-9]\d*) ordered=1 binds=(.+)',
                            label=f'sampler.service 的 {state} 状态和双盘启动顺序')
        if sorted(binds.split()) != ['dev-vda.device', 'dev-vdb.device']:
            raise ValueError('采样服务没有同时绑定两块盘')
        if (state == 'inactive' and pid != '0') or (state == 'active' and int(pid) <= 1):
            raise ValueError('采样进程与服务状态不一致')
        return pid

    def read(number, pid, name, seq, byte):
        literal(f'READ round={number} pid={pid} uid=1100 disk={name} seq={seq} byte={byte}')

    def view(stage, direct, current, pending=None):
        # Require the expected payload and its classification independently for each file.
        direct_verdict = 'partial' if len(direct) < 4 else 'fresh'
        current_verdict = 'fresh' if stage in ('baseline', 'completed') else 'stale'
        literal(f'VIEW {stage} direct value={direct} verdict={direct_verdict}')
        literal(f'VIEW {stage} current value={current} verdict={current_verdict}')
        if pending is None:
            literal(f'VIEW {stage} pending absent')
        else:
            literal(f'VIEW {stage} pending value={pending} verdict=partial')

    literal('RUN sample')
    expect(r'GUEST kernel=\S+')
    expect(r'MANAGER pid1=systemd version=\S+ cgroup=cgroup2')
    expect(r'UDEV version=\d+')
    literal('READY add helper=udev')
    a = disk('vda', 'A')
    literal('READY second')
    b = disk('vdb', 'B')
    if int(b) <= int(a):
        raise ValueError('第二块盘缺少新的磁盘序号')
    first = unit('active')
    read(1, first, 'vdb', b, 'B')
    read(1, first, 'vda', a, 'A')
    view('baseline', '1:BA', '1:BA')
    if unit('active') != first:
        raise ValueError('拔盘前采样进程已变更')
    read(2, first, 'vdb', b, 'B')
    view('paused', '2:B', '1:BA', '2:B')
    literal('READY remove')
    literal('REMOVED vda sys=none node=none')
    unit('inactive')
    literal('DISCARD pending=2:B uid=1100')
    view('stopped', '2:B', '1:BA')
    literal('READY reinsert')
    c = disk('vda', 'C')
    if int(c) <= int(b) or disk('vdb', 'B') != b:
        raise ValueError('换盘后应确认 C 的新序号和 B 的原序号')
    new = unit('active')
    if new == first:
        raise ValueError('换盘后缺少独立的新进程记录')
    read(3, new, 'vdb', b, 'B')
    view('resumed', '3:B', '1:BA', '3:B')
    literal('OPEN current fd=3')
    read(3, new, 'vda', c, 'C')
    view('completed', '3:BC', '3:BC')
    literal('VIEW completed held-fd value=1:BA verdict=stale')
    literal('END systemd')
    if next(rows, None) is not None:
        raise ValueError('采样实验有多余的观察记录')
