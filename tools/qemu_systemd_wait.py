"""Two required disks. A second request can recover a timed-out start job."""
import re
from decimal import Decimal

if __package__:
    from .qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init
else:
    from qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init

HOST_FILES = SYSTEMD_FILES + ('/usr/bin/udevadm',)
CASES = dict.fromkeys(('in-time', 'late', 'slow-app'), (('A', 'LAB-A'), ('B', 'LAB-B')))
SUMMARY = '已区分设备作业超时和服务启动超时，核对了第二次启动请求与逐盘读回。'

_UNITS = r'''export SYSTEMD_COLORS=0
$bb mkdir -p /etc/udev/rules.d
$bb ln -s /usr/bin/udevadm /bin/systemd-udevd
$bb cat > /etc/udev/rules.d/80-lab.rules <<'RULES'
SUBSYSTEM=="block", KERNEL=="vd[ab]", TAG+="systemd", GROUP="1900", MODE="0640"
SUBSYSTEM=="block", KERNEL=="vda", ENV{SYSTEMD_WANTS}+="only-a.service either.service"
SUBSYSTEM=="block", KERNEL=="vdb", ENV{SYSTEMD_WANTS}+="either.service"
RULES
$bb cat >/sample <<'APP'
set -eu
bb=/bin/busybox
echo "$$" >>"/run/log/$1.starts"
if [ "$1" = only-a ] && [ -e /run/slow ]; then exec $bb sleep 15; fi
a=$($bb dd if=/dev/vda bs=1 count=2 status=none)
b=$($bb dd if=/dev/vdb bs=1 count=2 status=none)
echo "APP $1 pid=$$ uid=$($bb id -u) vda=$a vdb=$b" >>"/run/log/$1.data"
APP
cd /etc/systemd/system
$bb mkdir dev-vdb.device.d
$bb printf '[Unit]\nJobTimeoutSec=8s\n' >dev-vdb.device.d/timeout.conf
for name in only-a either; do
    $bb cat >"$name.service" <<'UNIT'
[Unit]
DefaultDependencies=no
Requires=dev-vda.device dev-vdb.device
After=dev-vda.device dev-vdb.device
[Service]
Type=oneshot
RemainAfterExit=yes
TimeoutStartSec=1s
User=1100
Group=1100
SupplementaryGroups=1900
DevicePolicy=closed
DeviceAllow=/dev/vda r
DeviceAllow=/dev/vdb r
ExecStart=/bin/sh /sample %N
UNIT
done
'''

_CONTROLLER = r'''property() {
    systemctl show "$1" --value -p "$2"
}
jobs() {
    systemctl list-jobs --no-pager --no-legend --full --plain > /run/jobs || exit 1
}
pending() {
    jobs
    $bb grep -q 'either[.]service .*waiting' /run/jobs
}
idle() {
    jobs
    ! $bb grep -Eq 'only-a[.]service|either[.]service|dev-vdb[.]device' /run/jobs
}
active() {
    [ "$(property "dev-$1.device" ActiveState)" = active ]
}
disk() {
    udevadm wait --timeout=8 "/dev/$1"
    wait_for active "$1"
    primary=$(property "dev-$1.device" Following)
    wants=$(property "$primary" Wants)
    echo "DISK $1 serial=$($bb cat /sys/class/block/$1/serial) wants=$wants"
}
field() {
    $bb awk -v unit="Id=$1" -v key="$2=" 'BEGIN {RS=""} {
        found=0; value=""
        for(i=1;i<=NF;i++) {
            if($i==unit) found=1
            if(index($i,key)==1) value=substr($i,length(key)+1)
        }
        if(found) print value
    }' /run/state
}
snapshot() {
    jobs
    read -r now rest </proc/uptime
    systemctl show dev-vda.device dev-vdb.device only-a.service either.service \
        -p Id -p ActiveState -p Result > /run/state
    echo "STAGE $1 uptime=$now vda=$(field dev-vda.device ActiveState) vdb=$(field dev-vdb.device ActiveState)"
    for u in dev-vdb.device only-a.service either.service; do
        job=$($bb awk -v u="$u" '$2==u {print $1 ":" $3 ":" $4}' /run/jobs)
        echo "JOB $u ${job:-none}"
    done
    for u in only-a either; do
        starts=none
        if [ -s "/run/log/$u.starts" ]; then starts=$($bb xargs <"/run/log/$u.starts"); fi
        echo "UNIT $u state=$(field "$u.service" ActiveState) result=$(field "$u.service" Result) pids=$starts"
        if [ -e "/run/log/$u.data" ]; then $bb cat "/run/log/$u.data"; fi
    done
}
mode=$($bb cat /proc/cmdline)
mode=${mode##*lab=}
if [ "$mode" = slow-app ]; then $bb touch /run/slow; fi
echo "LIMIT device=$(property dev-vdb.device JobTimeoutUSec) only-a=$(property only-a.service TimeoutStartUSec) either=$(property either.service TimeoutStartUSec)"
echo "READY add helper=udev"
wait_for pending
disk vda
snapshot queued
$bb sleep 1.2
snapshot waiting
if [ "$mode" = late ]; then
    wait_for idle
    snapshot expired
fi
echo "READY second"
# Let PID 1 finish logging any start failure before reporting the second disk.
wait_for test -s /run/log/either.data
wait_for idle
disk vdb
snapshot arrived
if [ "$mode" != in-time ]; then
    $bb rm -f /run/slow
    systemctl start only-a.service
    echo "MANUAL only-a rc=$?"
    snapshot recovered
fi
'''

INIT = udev_init(_UNITS, _CONTROLLER)

DEVICE_TIMEOUT = 'dev-vdb.device: Job dev-vdb.device/start timed out.'
APP_TIMEOUT = 'only-a.service: start operation timed out. Terminating.'


def _check_unplanned_timeouts(log):
    """Report a missed deadline even when a warning interrupts a snapshot."""
    case = None
    for row in log.splitlines():
        if row.startswith('RUN wait='):
            case = row.split('=', 1)[1]
        elif case in CASES and (
            (row == DEVICE_TIMEOUT and case != 'late')
            or (row == APP_TIMEOUT and case != 'slow-app')
            or row.startswith('either.service: start operation timed out.')
        ):
            raise ValueError(f'{case} 组出现非预期超时 {row} '
                             '请对照 READY second 和作业记录，在主机空闲时单独重跑实验')


def verify(log):
    """Prove the same jobs waited, and distinguish a missed request from a failed process."""
    rows, expect = observations(log, ('UDEV ', 'LIMIT ', 'STAGE ', 'JOB ', 'MANUAL ',
                                      'dev-vdb.device:', 'only-a.service:', 'either.service:'))
    _check_unplanned_timeouts(log)

    def literal(line):
        expect(re.escape(line), label=f'{mode} 组的 {line}')

    def stage(phase):
        present = phase in ('arrived', 'recovered')
        state = 'active' if present else 'inactive'
        stamp, = expect(rf'STAGE {phase} uptime=(\d+\.\d+) vda=active vdb={state}', label=f'STAGE {phase}')
        now = Decimal(stamp)
        if times and now <= times[-1]:
            raise ValueError(f'{mode} 组的采样时间没有递增')
        times.append(now)
        for unit in ('dev-vdb.device', 'only-a.service', 'either.service'):
            if phase == 'queued':
                status = 'running' if unit.endswith('.device') else 'waiting'
                job, = expect(rf'JOB {re.escape(unit)} ([1-9]\d*):start:{status}', label=f'JOB {unit}')
                if any(job == previous for previous, _ in jobs.values()):
                    raise ValueError('不同单元共用了作业号')
                jobs[unit] = job, status
            elif phase == 'waiting':
                job, status = jobs[unit]
                literal(f'JOB {unit} {job}:start:{status}')
            else:
                literal(f'JOB {unit} none')
        for name in ('only-a', 'either'):
            if not present or (phase == 'arrived' and name == 'only-a' and mode == 'late'):
                literal(f'UNIT {name} state=inactive result=success pids=none')
                continue
            if phase == 'recovered' and name == 'either':
                # A manual retry of only-a must not run either a second time.
                pid = pids[name]
                literal(f'UNIT {name} state=active result=success pids={pid}')
            else:
                failed = phase == 'arrived' and mode == 'slow-app' and name == 'only-a'
                status = 'failed result=timeout' if failed else 'active result=success'
                prefix = pids[name] + ' ' if name in pids else ''
                pid, = expect(rf'UNIT {name} state={status} pids={prefix}([1-9]\d*)',
                              label=f'{mode} 组 {phase} 的 {name} 状态和执行记录')
                if pid == '1' or pid in pids.values():
                    raise ValueError(f'{name} 缺少独立的新进程')
                pids[name] = pid
                if failed:
                    continue
            literal(f'APP {name} pid={pid} uid=1100 vda=A3 vdb=B3')

    versions = None
    for mode in CASES:
        jobs, times, pids = {}, [], {}
        literal(f'RUN wait={mode}')
        kernel, = expect(r'GUEST kernel=(\S+)')
        systemd, = expect(r'MANAGER pid1=systemd version=(\S+) cgroup=cgroup2')
        udev, = expect(r'UDEV version=(\d+)')
        if versions is not None and versions != (kernel, systemd, udev):
            raise ValueError('各组内核或工具版本不同')
        versions = kernel, systemd, udev
        literal('LIMIT device=8s only-a=1s either=1s')
        literal('READY add helper=udev')
        wants, = expect(r'DISK vda serial=LAB-A wants=(.+)')
        if sorted(wants.split()) != ['either.service', 'only-a.service']:
            raise ValueError('第一块盘应请求两个服务')
        stage('queued')
        stage('waiting')
        if times[1] - times[0] <= 1:
            raise ValueError('两次观察未跨过 1 秒的服务启动时限')
        if mode == 'late':
            literal(DEVICE_TIMEOUT)
            stage('expired')
        literal('READY second')
        if mode == 'slow-app':
            literal(APP_TIMEOUT)
            literal('only-a.service: Main process exited, code=killed, status=15/TERM')
            literal("only-a.service: Failed with result 'timeout'.")
        literal('DISK vdb serial=LAB-B wants=either.service')
        stage('arrived')
        if mode != 'in-time':
            literal('MANUAL only-a rc=0')
            stage('recovered')
        literal('END systemd')
    if next(rows, None) is not None:
        raise ValueError('等待设备实验尾部有多余观察')
