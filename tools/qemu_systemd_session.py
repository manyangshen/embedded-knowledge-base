"""Restart a collector without changing either disk. Reject complete but old records."""
import re

if __package__:
    from .qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init
else:
    from qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init

HOST_FILES = SYSTEMD_FILES + ('/usr/bin/udevadm',)
CASES = {'restart': (('A', 'LAB-A'), ('B', 'LAB-B'))}
SUMMARY = '已核对重启前后相同的第 1 轮、重载后的旧轮次和子进程重建后的请求号。'

_UNITS = r'''$bb mkdir -p /etc/udev/rules.d
$bb ln -s /usr/bin/udevadm /bin/systemd-udevd
$bb cat > /etc/udev/rules.d/80-lab.rules <<'RULES'
SUBSYSTEM=="block", KERNEL=="vd[ab]", TAG+="systemd", GROUP="1900", MODE="0640"
RULES
$bb cat >/collect <<'APP'
set -eu
bb=/bin/busybox
cd /run/log
id=$INVOCATION_ID
collect() {
    round=$1
    # Leave the old request and completion flags in place. A bare round number collides.
    key=$id.$round
    while [ ! -f "/run/ask.$key" ]; do $bb sleep 0.1; done
    data=
    for disk in vda vdb; do
        seq=$($bb cat "/sys/class/block/$disk/diskseq")
        bytes=$($bb dd if="/dev/$disk" bs=1 count=2 status=none)
        [ "${#bytes}" = 2 ]
        echo "READ pid=$$ round=$round disk=$disk seq=$seq bytes=$bytes" >>"reads.$key"
        data=$data$bytes
    done
    echo "$id:$round:$data" >pending
    $bb mv pending current
}
if [ "$#" -eq 1 ]; then
    # A fresh child performs exactly one read of the pair. Its own counter starts over.
    local_round=1
    echo "WORKER pid=$$ parent=$PPID INVOCATION_ID=$id request=$1 local=$local_round" >"worker.$id.$1"
    collect "$1"
    echo "$id:$local_round:$data" >pending
    $bb mv pending local
    exit 0
fi
echo "APP pid=$$ uid=$($bb id -u) INVOCATION_ID=$id" >"started.$id"
for request in 1 2 3 4; do
    if [ "$request" -le 2 ]; then
        collect "$request"
    else
        /bin/sh /collect "$request"
        echo "RETURN parent=$$ request=$request status=0" >>"reads.$id.$request"
    fi
    $bb touch "done.$id.$request"
done
exec $bb sleep 60
APP
$bb cat >/mark <<'RELOAD'
set -eu
echo "RELOAD pid=$$ INVOCATION_ID=$INVOCATION_ID" >/run/log/reloaded
RELOAD
cd /etc/systemd/system
$bb cat >collector.service <<'UNIT'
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
ExecStart=/bin/sh /collect
ExecReload=/bin/sh /mark
UNIT
'''

_CONTROLLER = r'''disk() {
    wait_for test -b "/dev/$1"
    udevadm wait --timeout=8 "/dev/$1"
    sys=/sys/class/block/$1
    echo "DISK $1 seq=$($bb cat "$sys/diskseq") serial=$($bb cat "$sys/serial")"
}
snapshot() {
    # Take the expected ID from PID 1, independently of the last result file.
    props=$(systemctl show collector.service -p ActiveState -p MainPID -p InvocationID)
    id=$(echo "$props" | $bb sed -n 's/^InvocationID=//p')
    pid=$(echo "$props" | $bb sed -n 's/^MainPID=//p')
    state=$(echo "$props" | $bb sed -n 's/^ActiveState=//p')
    echo "UNIT $1 collector.service MainPID=$pid InvocationID=$id ActiveState=$state"
    [ -n "$id" ] && [ "$state" = active ] || exit 1
}
action() {
    if [ "$1" = daemon-reload ]; then
        systemctl daemon-reload
    else
        systemctl "$1" collector.service
    fi
    snapshot "$1"
    if [ "$1" = daemon-reload ]; then
        [ ! -e reloaded ]
        echo "MARK ExecReload=absent"
    elif [ "$1" = reload ]; then
        $bb cat reloaded
    else
        wait_for test -s "started.$id"
        $bb cat "started.$id"
    fi
}
worker() {
    wait_for test -s "worker.$id.$1"
    $bb cat "worker.$id.$1"
}
sample() {
    key=$id.$1
    $bb touch "/run/ask.$key"
    wait_for test -f "done.$key"
    $bb cat "reads.$key"
}
check() {
    # In this controlled lab records are single lines with a fixed payload.
    IFS=: read -r owner number data <"$3"
    [ "$data" = A3B3 ]
    by_round=reject
    by_id=reject
    [ "$number" != "$2" ] || by_round=accept
    [ "$owner" != "$id" ] || by_id=accept
    if [ -z "$owner" ]; then verdict=missing-session
    elif [ "$owner" != "$id" ]; then verdict=old-session
    elif [ "$number" != "$2" ]; then verdict=old-round
    else verdict=accept
    fi
    echo "CHECK $1 want=$id:$2 got=$owner:$number:$data file=$3"
    echo "DECISION $1 round_only=$by_round session_only=$by_id verdict=$verdict"
}
cd /run/log
echo "READY add helper=udev"
disk vda
echo "READY second"
disk vdb
action start
sample 1
check original 1 current
action restart
disk vda
disk vdb
check restarted 1 current
$bb sed 's/^[^:]*:/:/' current >missing
check stripped 1 missing
sample 1
check renewed 1 current
action daemon-reload
action reload
check next 2 current
sample 2
check completed 2 current
worker 3
sample 3
check child 3 current
worker 4
snapshot workers
check collision 1 local
check protected 4 current
sample 4
check replaced 4 current
'''

INIT = udev_init(_UNITS, _CONTROLLER)


def verify(log):
    """Tie each decision to the manager, writer and both actual reads in order."""
    rows, expect = observations(log, ('UDEV ', 'CHECK ', 'DECISION ', 'RELOAD ', 'MARK ',
                                     'WORKER ', 'RETURN ', 'collector.service:'))

    def literal(line):
        expect(re.escape(line), label=line)

    def start(action):
        pid, session = expect(rf'UNIT {action} collector\.service MainPID=([1-9]\d*) '
                              r'InvocationID=([0-9a-f]{32}) ActiveState=active')
        if pid == '1' or session == '0' * 32:
            raise ValueError('缺少采集进程或有效的调用标识')
        literal(f'APP pid={pid} uid=1100 INVOCATION_ID={session}')
        return pid, session

    def reads(pid, number):
        literal(f'READ pid={pid} round={number} disk=vda seq={a} bytes=A3')
        literal(f'READ pid={pid} round={number} disk=vdb seq={b} bytes=B3')

    def check(stage, session, number, owner, actual, verdict, file='current'):
        literal(f'CHECK {stage} want={session}:{number} got={owner}:{actual}:A3B3 file={file}')
        by_round = 'accept' if number == actual else 'reject'
        by_id = 'accept' if session == owner else 'reject'
        literal(f'DECISION {stage} round_only={by_round} session_only={by_id} verdict={verdict}')

    literal('RUN session=restart')
    expect(r'GUEST kernel=\S+')
    expect(r'MANAGER pid1=systemd version=\S+ cgroup=cgroup2')
    expect(r'UDEV version=\d+')
    literal('READY add helper=udev')
    a, = expect(r'DISK vda seq=([1-9]\d*) serial=LAB-A')
    literal('READY second')
    b, = expect(r'DISK vdb seq=([1-9]\d*) serial=LAB-B')
    if int(a) >= int(b):
        raise ValueError('请核对先后接入的两块盘的 diskseq')
    first, x = start('start')
    reads(first, 1)
    check('original', x, 1, x, 1, 'accept')

    second, y = start('restart')
    if x == y or first == second:
        raise ValueError('重启对照缺少新的调用标识或独立的主进程记录')
    literal(f'DISK vda seq={a} serial=LAB-A')
    literal(f'DISK vdb seq={b} serial=LAB-B')
    check('restarted', y, 1, x, 1, 'old-session')
    check('stripped', y, 1, '', 1, 'missing-session', 'missing')
    reads(second, 1)
    check('renewed', y, 1, y, 1, 'accept')

    unit = f'collector.service MainPID={second} InvocationID={y} ActiveState=active'
    literal(f'UNIT daemon-reload {unit}')
    literal('MARK ExecReload=absent')
    literal(f'UNIT reload {unit}')
    helper, = expect(rf'RELOAD pid=([1-9]\d*) INVOCATION_ID={y}')
    if helper in ('1', second):
        raise ValueError('缺少独立的 ExecReload 进程记录')
    check('next', y, 2, y, 1, 'old-round')
    reads(second, 2)
    check('completed', y, 2, y, 2, 'accept')

    def worker(request):
        pid, = expect(rf'WORKER pid=([1-9]\d*) parent={second} INVOCATION_ID={y} request={request} local=1')
        if pid in ('1', second):
            raise ValueError('子进程身份与主进程不符')
        return pid

    third = worker(3)
    reads(third, 3)
    literal(f'RETURN parent={second} request=3 status=0')
    check('child', y, 3, y, 3, 'accept')
    fourth = worker(4)
    if third == fourth:
        raise ValueError('缺少独立的第二个采集子进程')
    literal(f'UNIT workers {unit}')
    # The local counter accepts request 3's result before the new child reads anything.
    check('collision', y, 1, y, 1, 'accept', 'local')
    check('protected', y, 4, y, 3, 'old-round')
    reads(fourth, 4)
    literal(f'RETURN parent={second} request=4 status=0')
    check('replaced', y, 4, y, 4, 'accept')
    literal('END systemd')
    if next(rows, None) is not None:
        raise ValueError('会话实验有多余的观察记录')
