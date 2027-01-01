"""A minimal QEMU guest running systemd as PID 1, plus offline evidence checks."""
import re

# These are host-owned Debian 13 amd64 files. libbpf and libkmod are loaded dynamically.
HOST_FILES = (
    '/usr/lib/systemd/systemd', '/usr/lib/systemd/systemd-executor', '/usr/bin/systemctl',
    '/usr/lib/x86_64-linux-gnu/libbpf.so.1', '/usr/lib/x86_64-linux-gnu/libkmod.so.2',
)
SUMMARY = '已核对 systemd 管理器、六组服务属性、进程身份、设备视图和实际读取结果。'

# Appended to INIT_COMMON. All writes, unit starts and poweroff run inside QEMU.
_SETUP = r'''export PATH=/usr/bin:/bin
umask 022
$bb mount -t devtmpfs devtmpfs /dev
$bb mkdir -p /etc/systemd/system /run /tmp /var /usr/lib /root
$bb ln -s busybox /bin/sh
echo ID=lab > /usr/lib/os-release
echo 'root:x:0:0::/:/bin/sh' >/etc/passwd
echo 'labapp:x:1100:1100::/:/bin/sh' >>/etc/passwd
echo 'root:x:0:' >/etc/group
echo 'labapp:x:1100:' >>/etc/group
echo 'labread:x:1900:labapp' >>/etc/group
$bb insmod /virtio_blk.ko
'''

_BOOT_DISK = r'''observe loaded
$bb chown 0:1900 /dev/vda
$bb chmod 0640 /dev/vda

'''

_STATIC_UNITS = r'''$bb cat > /probe <<'PROBE'
set -eu
bb=/bin/busybox
echo "APP $1 uid=$($bb id -u) gid=$($bb id -g) groups=$($bb id -G) ns=$($bb readlink /proc/$$/ns/mnt)"
$bb awk '$2=="/dev" {print "MOUNT fs=" $3}' /proc/$$/mounts
if [ -b /dev/vda ]; then
    dev=$($bb stat -c '%t:%T' /dev/vda)
    dev=$($bb printf '%d:%d' "0x${dev%:*}" "0x${dev#*:}")
    echo "NODE dev=$dev $($bb stat -c 'uid=%u gid=%g mode=%a' /dev/vda)"
else
    echo 'NODE no-block-node'
fi
# Return success for completing the probe, even when the open failed.
rc=0
byte=$($bb dd if=/dev/vda bs=1 count=1 status=none) || rc=$?
echo "READ rc=$rc byte=$byte"
PROBE

cd /etc/systemd/system
unit() {
    $bb cat > "$1.service" <<EOF
[Unit]
DefaultDependencies=no
[Service]
Type=oneshot
RemainAfterExit=yes
User=1100
Group=1100
SupplementaryGroups=1900
PrivateDevices=$2
DevicePolicy=$3
DeviceAllow=$4
ExecStart=/bin/sh /probe $1
StandardOutput=file:/run/$1.log
StandardError=inherit
EOF
}
unit plain no auto ''
unit filtered no auto '/dev/null r'
unit closed no closed ''
unit allow no closed '/dev/vda r'
unit private yes closed '/dev/vda r'
unit again no auto ''
'''

_MANAGER = r'''$bb cat > default.target <<'UNIT'
[Unit]
DefaultDependencies=no
Requires=lab.service
UNIT
$bb cat > lab.service <<'UNIT'
[Unit]
DefaultDependencies=no
[Service]
Type=oneshot
ExecStart=/bin/sh /run-lab
UNIT
$bb cat > /run-lab <<'LAB'
exec >/dev/console 2>&1
set -eu
bb=/bin/busybox
export SYSTEMD_COLORS=0
echo
echo "MANAGER pid1=$($bb cat /proc/1/comm) version=$(systemctl show -p Version --value) cgroup=$($bb awk '$2=="/sys/fs/cgroup" {print $3}' /proc/mounts)"
'''

_STATIC_RUN = r'''for name in plain filtered closed allow private again; do
    echo "UNIT $name"
    systemctl start "$name.service"
    systemctl show "$name.service" -p DevicePolicy -p PrivateDevices -p Result -p ActiveState -p MainPID -p ExecMainStatus
    # An empty list produces no property line. Record it explicitly for replay.
    allow=$(systemctl show "$name.service" --value -p DeviceAllow)
    echo "DeviceAllow=${allow:-none}"
    $bb cat "/run/$name.log"
done
'''

_SHUTDOWN = r'''echo "END systemd"
$bb poweroff -f
LAB
cd /
exec /usr/lib/systemd/systemd --log-level=warning --show-status=no --log-target=console
'''


def systemd_init(units, controller, *, boot_disk=True):
    """Prepare synthetic accounts and run a controller inside a systemd guest."""
    return _SETUP + (_BOOT_DISK if boot_disk else '') + units + _MANAGER + controller + _SHUTDOWN


INIT = systemd_init(_STATIC_UNITS, _STATIC_RUN)

_UDEV_START = r'''$bb mkdir /run/log
$bb chown 1100:1100 /run/log
/bin/systemd-udevd --daemon
udevadm control --ping
echo "UDEV version=$(udevadm --version)"
wait_for() {
    n=0
    until "$@"; do
        n=$((n+1))
        [ "$n" -lt 60 ] || { echo "TIMEOUT $*"; $bb poweroff -f; }
        $bb sleep 0.1
    done
}
'''


def udev_init(units, controller):
    return systemd_init(units, _UDEV_START + controller, boot_disk=False)


def observations(log, extra_tags=()):
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，服务实验记录不完整')
    tags = ('RUN ', 'GUEST ', 'OBS ', 'MANAGER ', 'UNIT ', 'Result=', 'ActiveState=', 'MainPID=', 'ExecMainStatus=',
            'DevicePolicy=', 'DeviceAllow=', 'PrivateDevices=', 'APP ', 'MOUNT ',
            'NODE ', 'dd:', 'READ ', 'END ', 'DISK ', 'READY ', 'OPEN ', 'REMOVED ',
            'GAP ', 'OFFSET ', 'TIMEOUT ') + extra_tags
    rows = iter(row for row in log.splitlines() if row.startswith(tags))

    def expect(pattern, *, label=None):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'服务记录不符，预期 {label or pattern.split()[0]}，实际 {row or "记录结束"}')
        return match.groups()

    return rows, expect


def verify(log):
    """Check each unit's actual manager properties, mount view and read in order."""
    rows, expect = observations(log)
    expect('RUN disk=on')
    expect(r'GUEST kernel=\S+')
    number, = expect(r'OBS loaded bus=virtio\d+ module=1 driver=virtio_blk sys=(\d+:\d+) fs=devtmpfs node=\1')
    expect(r'MANAGER pid1=systemd version=\S+ cgroup=cgroup2')

    def check_unit(name, policy, allow, *, private=False, error=None):
        expect(f'UNIT {name}')
        # systemctl show may return the requested properties in any order.
        expected = {'Result=success', 'ActiveState=active', 'MainPID=0', 'ExecMainStatus=0',
                    f'DevicePolicy={policy}',
                    'PrivateDevices=yes' if private else 'PrivateDevices=no'}
        if {next(rows, '') for _ in expected} != expected:
            raise ValueError(f'{name} 缺少服务状态或设备策略不符')
        expect(f'DeviceAllow={allow}')
        ns, = expect(rf'APP {name} uid=1100 gid=1100 groups=1100 1900 ns=mnt:\[(\d+)\]')
        if private:
            expect('MOUNT fs=tmpfs')
            expect('NODE no-block-node')
        else:
            expect('MOUNT fs=devtmpfs')
            expect(f'NODE dev={number} uid=0 gid=1900 mode=640')
        if error:
            expect(f"dd: can't open '/dev/vda': {error}")
            expect('READ rc=1 byte=')
        else:
            expect('READ rc=0 byte=Q')
        return ns

    shared = check_unit('plain', 'auto', 'none')
    filtered = check_unit('filtered', 'auto', '/dev/null r', error='Operation not permitted')
    closed = check_unit('closed', 'closed', 'none', error='Operation not permitted')
    allowed = check_unit('allow', 'closed', '/dev/vda r')
    private = check_unit('private', 'closed', '/dev/vda r', private=True, error='No such file or directory')
    again = check_unit('again', 'auto', 'none')
    if not shared == filtered == closed == allowed == again or private == shared:
        raise ValueError('仅 private 组应看到独立的挂载命名空间')
    expect('END systemd')
    if next(rows, None) is not None:
        raise ValueError('存在重复或多余的服务记录')


# Reuse the same PID 1 and synthetic accounts. QMP now waits for both services.
_REPLUG_UNITS = r'''$bb cat > /probe <<'PROBE'
set -eu
bb=/bin/busybox
who=$1
out=/run/sync/$who
sample() {
    rc=0
    if [ "$1" = old ]; then
        $bb dd bs=1 count=1 status=none <&3 >"$out.byte" || rc=$?
    else
        $bb dd if="$2" bs=1 count=1 status=none >"$out.byte" || rc=$?
    fi
    # Shell command substitution alone would hide NUL or newline bytes.
    bytes=$($bb wc -c <"$out.byte")
    hex=$($bb od -An -tx1 "$out.byte" | $bb tr -d ' \n')
    echo "READ $who $1 pid=$$ path=$2 rc=$rc bytes=$bytes hex=$hex"
}
identity() {
    echo "APP $who pid=$$ uid=$($bb id -u) gid=$($bb id -g) groups=$($bb id -G)"
}
# Publish each stage only after its last observation. The manager prints
# the two workers in a fixed order, independently of their scheduling.
exec >"$out.tmp" 2>&1
identity
if [ -f /run/restart ]; then
    sample restart /dev/lab-disk
    $bb mv "$out.tmp" "$out.restart"
    exec $bb sleep 90
fi
if [ "$who" = reader ]; then
    exec 3</dev/vda
    echo "OPEN reader pid=$$ fd=3 target=$($bb readlink /proc/$$/fd/3)"
fi
sample first /dev/lab-disk
$bb mv "$out.tmp" "$out.ready"
while [ ! -f /run/removed ]; do $bb sleep 0.1; done
exec >"$out.tmp" 2>&1
if [ "$who" = reader ] && [ "$2" = release ]; then exec 3<&-; fi
fd=closed
if [ -L /proc/$$/fd/3 ]; then fd=$($bb readlink /proc/$$/fd/3); fi
echo "GAP $who pid=$$ fd=$fd"
$bb mv "$out.tmp" "$out.gap"
while [ ! -f /run/new ]; do $bb sleep 0.1; done
exec >"$out.tmp" 2>&1
if [ "$who" = reader ] && [ "$2" = hold ]; then
    $bb awk '/^pos:/ {print "OFFSET fd=3 pos=" $2}' /proc/$$/fdinfo/3
    sample old fd3
    exec 3<&-
fi
sample retry /dev/vda
sample alias /dev/lab-disk
$bb mv "$out.tmp" "$out.done"
exec $bb sleep 90
PROBE
cd /etc/systemd/system
mode=$($bb sed -n 's/.*lab=\([a-z]*\).*/\1/p' /proc/cmdline)
for name in reader scoped; do
    $bb cat > "$name.service" <<EOF
[Unit]
DefaultDependencies=no
[Service]
Type=simple
User=1100
Group=1100
SupplementaryGroups=1900
ExecStart=/bin/sh /probe $name $mode
EOF
done
echo DevicePolicy=closed >> scoped.service
echo 'DeviceAllow=/dev/lab-disk r' >> scoped.service
'''

_REPLUG_RUN = r'''$bb mkdir /run/sync
$bb chown 1100:1100 /run/sync
wait_for() {
    n=0
    until "$@"; do
        n=$((n+1))
        [ "$n" -lt 100 ] || { echo "TIMEOUT $*"; $bb poweroff -f; }
        $bb sleep 0.1
    done
}
disk_ready() {
    [ -b /dev/vda ] || [ -b /dev/vdb ]
}
bind_disk() {
    # Only one synthetic VirtIO disk is present in this guest.
    set -- /dev/vd?
    [ "$#" = 1 ] && [ -b "$1" ] || exit 1
    name=${1##*/}
    sys=/sys/class/block/$name
    serial=$($bb cat "$sys/serial")
    [ "$serial" = LAB-Q ]
    dev=$($bb stat -c '%t:%T' "$1")
    dev=$($bb printf '%d:%d' "0x${dev%:*}" "0x${dev#*:}")
    [ "$dev" = "$($bb cat "$sys/dev")" ]
    $bb chown 0:1900 "$1"
    $bb chmod 0640 "$1"
    $bb ln -s "$name" /dev/lab-disk
    seq=$($bb cat "$sys/diskseq")
    link=$($bb readlink /dev/lab-disk)
    echo "DISK $name dev=$dev seq=$seq serial=$serial link=$link $($bb stat -c 'gid=%g mode=%a' "$1")"
}
report() {
    for u in reader scoped; do
        wait_for test -s "/run/sync/$u.$1"
        $bb cat "/run/sync/$u.$1"
    done
}
properties() {
    pid=$(systemctl show "$1.service" --value -p MainPID)
    policy=$(systemctl show "$1.service" --value -p DevicePolicy)
    allow=$(systemctl show "$1.service" --value -p DeviceAllow)
    echo "UNIT $1 pid=$pid policy=$policy allow=${allow:-none}"
}
bind_disk
systemctl start reader.service scoped.service
properties reader
properties scoped
report ready
echo "READY remove"
wait_for test ! -e /sys/class/block/vda
wait_for test ! -e /dev/vda
$bb rm /dev/lab-disk
echo "REMOVED sys=none node=none"
$bb touch /run/removed
report gap
echo "READY reinsert"
wait_for disk_ready
bind_disk
$bb touch /run/new
report done
properties scoped
$bb touch /run/restart
systemctl restart scoped.service
wait_for test -s /run/sync/scoped.restart
properties scoped
$bb cat /run/sync/scoped.restart
'''

REPLUG_INIT = systemd_init(_REPLUG_UNITS, _REPLUG_RUN)


def verify_replug(log):
    """Keep identities within a boot. Check every read, including a zero-byte success."""
    rows, expect = observations(log)

    def disk(name):
        return expect(rf'DISK {name} dev=(\d+:\d+) seq=(\d+) serial=LAB-Q link={name} gid=1900 mode=640')

    def scoped_service():
        pid, = expect(r'UNIT scoped pid=([1-9]\d*) policy=closed allow=/dev/lab-disk r')
        return pid

    def app(name, pid):
        expect(f'APP {name} pid={pid} uid=1100 gid=1100 groups=1100 1900')

    def check_read(name, step, pid, path='/dev/lab-disk', error=None):
        if error:
            expect(f"dd: can't open '{path}': {error}")
        result = 'rc=1 bytes=0 hex=' if error else 'rc=0 bytes=1 hex=51'
        expect(f'READ {name} {step} pid={pid} path={path} {result}')

    versions = None
    for mode in ('release', 'hold'):
        hold = mode == 'hold'
        expect(f'RUN replug={mode}')
        kernel, = expect(r'GUEST kernel=(\S+)')
        number, = expect(r'OBS loaded bus=virtio\d+ module=1 driver=virtio_blk sys=(\d+:\d+) fs=devtmpfs node=\1')
        manager, = expect(r'MANAGER pid1=systemd version=(\S+) cgroup=cgroup2')
        if versions and versions != (kernel, manager):
            raise ValueError('两组的内核或 systemd 版本不一致')
        versions = kernel, manager
        before, first = disk('vda')
        if before != number:
            raise ValueError('初始节点与驱动报告的设备号不符')
        reader, = expect(r'UNIT reader pid=([1-9]\d*) policy=auto allow=none')
        scoped = scoped_service()
        if reader == scoped:
            raise ValueError('两项服务应有独立进程')
        app('reader', reader)
        expect(f'OPEN reader pid={reader} fd=3 target=/dev/vda')
        check_read('reader', 'first', reader)
        app('scoped', scoped)
        check_read('scoped', 'first', scoped)
        expect('READY remove')
        expect('REMOVED sys=none node=none')
        target = r'/dev/vda \(deleted\)' if hold else 'closed'
        expect(f'GAP reader pid={reader} fd={target}')
        expect(f'GAP scoped pid={scoped} fd=closed')
        expect('READY reinsert')
        after, second = disk('vdb' if hold else 'vda')
        if int(second) <= int(first) or (after != before) != hold:
            raise ValueError(f'{mode} 组的 diskseq 或重插设备号变化不符')
        if hold:
            expect('OFFSET fd=3 pos=0')
            expect(f'READ reader old pid={reader} path=fd3 rc=0 bytes=0 hex=')
        for name, pid in [('reader', reader), ('scoped', scoped)]:
            check_read(name, 'retry', pid, '/dev/vda', 'No such file or directory' if hold else None)
            denied = hold and name == 'scoped'
            check_read(name, 'alias', pid, error='Operation not permitted' if denied else None)
        if scoped_service() != scoped:
            raise ValueError('重插前后没有跟踪同一受限服务进程')
        restarted = scoped_service()
        if restarted in (scoped, reader):
            raise ValueError('缺少重启后的新服务进程')
        app('scoped', restarted)
        check_read('scoped', 'restart', restarted)
        expect('END systemd')
    if next(rows, None) is not None:
        raise ValueError('存在重复或多余的重插记录')
