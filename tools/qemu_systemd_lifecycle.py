"""Device-driven systemd starts, stops and new samples inside an isolated QEMU guest."""
import re

if __package__:
    from .qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, systemd_init
else:
    from qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, systemd_init

HOST_FILES = SYSTEMD_FILES + ('/usr/bin/udevadm',)
SUMMARY = '已核对设备就绪、主设备单元依赖、移除时停止和重插后的实际读回。'

# Run as part of guest PID 1 before starting the manager. No disk at boot.
_UNITS = r'''$bb mkdir -p /etc/udev/rules.d
$bb ln -s /usr/bin/udevadm /bin/systemd-udevd
$bb cat > /etc/udev/rules.d/80-lab.rules <<'RULES'
SUBSYSTEM=="block", KERNEL=="vda", TAG+="systemd", GROUP="1900", MODE="0640", ENV{SYSTEMD_WANTS}+="sticky.service bound.service", ENV{SYSTEMD_READY}="0", ENV{LAB_EVENT}="$env{ACTION}"
SUBSYSTEM=="block", KERNEL=="vda", ACTION=="change", TEST=="/run/ready", ENV{SYSTEMD_READY}="1"
SUBSYSTEM=="block", KERNEL=="vda", ACTION=="change", TEST=="/run/late", ENV{SYSTEMD_WANTS}+="late.service"
RULES
$bb cat > /worker <<'WORKER'
set -eu
bb=/bin/busybox
seq=$($bb cat /sys/class/block/vda/diskseq)
byte=$($bb dd if=/dev/vda bs=1 count=1 status=none)
echo "APP $1 pid=$$ seq=$seq uid=$($bb id -u) groups=$($bb id -G) byte=$byte" >>"/run/log/$1"
exec $bb sleep 120
WORKER
cd /etc/systemd/system
# All three are ordered after the device. Only sticky lacks a lifetime dependency.
for name in bound sticky late; do
    bind=
    if [ "$name" != sticky ]; then bind=BindsTo=dev-vda.device; fi
    $bb cat > "$name.service" <<EOF
[Unit]
DefaultDependencies=no
After=dev-vda.device
$bind
[Service]
Type=simple
User=1100
Group=1100
SupplementaryGroups=1900
DevicePolicy=closed
DeviceAllow=/dev/vda r
ExecStart=/bin/sh /worker $name
EOF
done
'''

_CONTROLLER = r'''$bb mkdir /run/log
$bb chown 1100:1100 /run/log
/bin/systemd-udevd --daemon
udevadm control --ping
echo "UDEV version=$(udevadm --version)"
disk=/sys/class/block/vda
wait_for() {
    n=0
    until "$@"; do
        n=$((n+1))
        [ "$n" -lt 60 ] || { echo "TIMEOUT $*"; $bb poweroff -f; }
        $bb sleep 0.1
    done
}
info() {
    udevadm info -q property --property="$1" --value "$disk"
}
initialized() {
    [ -b /dev/vda ] && [ "$(info SYSTEMD_READY)" = 0 ]
}
stopped() {
    [ "$(systemctl show "$1.service" --value -p ActiveState)" = inactive ]
}
sampled() {
    [ -s "/run/log/$1" ] && $bb grep -q " seq=$seq " "/run/log/$1"
}
event() {
    seq=$($bb cat "$disk/diskseq")
    dev=$($bb stat -c '%t:%T' /dev/vda)
    dev=$($bb printf '%d:%d' "0x${dev%:*}" "0x${dev#*:}")
    [ "$dev" = "$($bb cat "$disk/dev")" ]
    echo "EVENT $1 action=$(info LAB_EVENT) ready=$(info SYSTEMD_READY) dev=$dev seq=$seq wants=$(info SYSTEMD_WANTS)"
}
# Separate the /dev unit from the primary sysfs unit. Dependencies need not
# be duplicated on both. The order of services returned by Wants can vary.
snapshot() {
    systemctl show dev-vda.device -p ActiveState -p Following -p Wants >/run/state
    main=$($bb sed -n 's/^Following=//p' /run/state)
    active=$($bb sed -n 's/^ActiveState=//p' /run/state)
    wants=$($bb sed -n 's/^Wants=//p' /run/state)
    echo "STATE $1 device=$active wants=${wants:-none} following=${main:-none}"
    if [ -n "$main" ]; then
        list=$(systemctl show "$main" --value -p Wants)
        echo "PRIMARY $main wants=$list"
    fi
    for name in bound sticky late; do
        count=0
        if [ -e "/run/log/$name" ]; then count=$($bb wc -l <"/run/log/$name"); fi
        systemctl show "$name.service" -p ActiveState -p MainPID -p BindsTo -p After >/run/state
        $bb awk -F= -v name="$name" -v count="$count" '
            $1=="ActiveState" { state=$2 }
            $1=="MainPID" { pid=$2 }
            $1=="After" { after=((" " $2 " ") ~ / dev-vda[.]device /) }
            $1=="BindsTo" { binds=($2==""?"none":$2) }
            END { print "UNIT " name " state=" state " pid=" pid " runs=" count " after=" after " binds=" binds }
        ' /run/state
    done
}
activate() {
    wait_for initialized
    event "gate$1"
    snapshot "gate$1"
    $bb touch /run/ready
    udevadm trigger --action=change --settle "$disk"
    event "live$1"
    # --settle waits for udev, not the service's read. Require this insertion.
    wait_for sampled bound
    if [ "$1" = 1 ]; then wait_for sampled sticky; fi
    snapshot "live$1"
}
[ ! -e /dev/vda ] && [ ! -e "$disk" ] || exit 1
snapshot initial
echo "READY add helper=udev"
activate 1
# The device is already active. Only the new request should launch a worker.
$bb touch /run/late
udevadm trigger --action=change --settle "$disk"
event late
wait_for sampled late
snapshot late
$bb rm /run/ready /run/late
echo "READY remove"
wait_for test ! -e /dev/vda
wait_for test ! -e "$disk"
wait_for stopped bound
wait_for stopped late
echo "REMOVED sys=none node=none"
snapshot removed
echo "READY reinsert"
activate 2
$bb cat /run/log/bound /run/log/sticky /run/log/late
'''

INIT = systemd_init(_UNITS, _CONTROLLER, boot_disk=False)


def verify(log):
    """Check udev properties, both device units, each MainPID and the worker samples."""
    rows, expect = observations(log, ('UDEV ', 'STATE ', 'PRIMARY ', 'EVENT '))
    expect('RUN lifecycle')
    expect(r'GUEST kernel=\S+')
    expect(r'MANAGER pid1=systemd version=\S+ cgroup=cgroup2')
    expect(r'UDEV version=\d+')
    names = ('bound', 'sticky', 'late')
    runs = dict.fromkeys(names, 0)
    pids = {}

    def check_wants(stage, value):
        requested = names if stage == 'late' else names[:2]
        if sorted(value.split()) != sorted(name + '.service' for name in requested):
            raise ValueError(f'{stage} 的服务依赖不完整或重复')

    def event(stage, ready):
        action = 'change' if ready else 'add'
        prefix = f'EVENT {stage} action={action} ready={int(ready)}'
        dev, seq, wants = expect(prefix + r' dev=(\d+:\d+) seq=([1-9]\d*) wants=(.+)', label=prefix)
        check_wants(stage, wants)
        return dev, int(seq)

    def snapshot(stage, workers, *, active=False):
        # Each non-empty slot names an invocation, not just a service.
        main = None
        if active:
            prefix = f'STATE {stage} device=active wants=none'
            main, = expect(prefix + r' following=(sys-\S+-block-vda\.device)', label=prefix + ' following=sys-…')
            wants, = expect(rf'PRIMARY {re.escape(main)} wants=(.+)', label=f'{stage} 的 PRIMARY {main}')
            check_wants(stage, wants)
        else:
            idle = f'STATE {stage} device=inactive wants=none following=none'
            expect(idle, label=idle)
        for name, invocation in zip(names, workers):
            state = 'active' if invocation else 'inactive'
            binding = 'none' if name == 'sticky' else 'dev-vda.device'
            if invocation and invocation not in pids:
                runs[name] += 1
            unit = f'UNIT {name} state={state}'
            props = f'runs={runs[name]} after=1 binds={binding}'
            pid, = expect(rf'{unit} pid=(\d+) {re.escape(props)}', label=f'{stage} 的 {unit} {props}')
            if not invocation:
                if pid != '0':
                    raise ValueError(f'{stage} 的 {name} 停止后仍有主进程')
            elif invocation in pids:
                if pids[invocation] != pid:
                    raise ValueError(f'{stage} 的 {name} 进程意外改变')
            elif int(pid) <= 1 or pid in pids.values():
                raise ValueError(f'{stage} 的 {name} 缺少独立的新进程')
            else:
                pids[invocation] = pid
        return main

    snapshot('initial', (None, None, None))
    expect('READY add helper=udev')
    first = event('gate1', False)
    snapshot('gate1', (None, None, None))
    if event('live1', True) != first:
        raise ValueError('首次就绪前后设备实例不一致')
    primary = snapshot('live1', ('first', 'sticky', None), active=True)
    if event('late', True) != first or snapshot('late', ('first', 'sticky', 'late'), active=True) != primary:
        raise ValueError('追加依赖时的设备实例或主单元发生变化')
    expect('READY remove')
    expect('REMOVED sys=none node=none')
    snapshot('removed', (None, 'sticky', None))
    expect('READY reinsert')
    second = event('gate2', False)
    snapshot('gate2', (None, 'sticky', None))
    if second[1] <= first[1] or event('live2', True) != second:
        raise ValueError('未观察到重插后的新磁盘实例或就绪事件不符')
    snapshot('live2', ('second', 'sticky', None), active=True)
    for name, invocation, seq in [('bound', 'first', first[1]), ('bound', 'second', second[1]),
                                  ('sticky', 'sticky', first[1]), ('late', 'late', first[1])]:
        sample = f'APP {name} pid={pids[invocation]} seq={seq} uid=1100 groups=1100 1900 byte=Q'
        expect(sample, label=sample)
    expect('END systemd')
    if next(rows, None) is not None:
        raise ValueError('存在重复或多余的启停记录')
