"""A minimal QEMU guest running systemd as PID 1, plus offline evidence checks."""
import re

# These are host-owned Debian 13 amd64 files. libbpf and libkmod are loaded dynamically.
HOST_FILES = (
    '/usr/lib/systemd/systemd', '/usr/lib/systemd/systemd-executor', '/usr/bin/systemctl',
    '/usr/lib/x86_64-linux-gnu/libbpf.so.1', '/usr/lib/x86_64-linux-gnu/libkmod.so.2',
)
SUMMARY = '已核对 systemd 管理器、六组服务属性、进程身份、设备视图和实际读取结果。'

# Appended to INIT_COMMON. All writes, unit starts and poweroff run inside QEMU.
INIT = r'''export PATH=/usr/bin:/bin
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
observe loaded
$bb chown 0:1900 /dev/vda
$bb chmod 0640 /dev/vda

$bb cat > /probe <<'PROBE'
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
$bb cat > default.target <<'UNIT'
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
for name in plain filtered closed allow private again; do
    echo "UNIT $name"
    systemctl start "$name.service"
    systemctl show "$name.service" -p DevicePolicy -p PrivateDevices -p Result -p ActiveState -p MainPID -p ExecMainStatus
    # An empty list produces no property line. Record it explicitly for replay.
    allow=$(systemctl show "$name.service" --value -p DeviceAllow)
    echo "DeviceAllow=${allow:-none}"
    $bb cat "/run/$name.log"
done
echo "END systemd"
$bb poweroff -f
LAB
cd /
exec /usr/lib/systemd/systemd --log-level=warning --show-status=no --log-target=console
'''


def verify(log):
    """Check each unit's actual manager properties, mount view and read in order."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，服务实验记录不完整')
    tags = ('RUN ', 'GUEST ', 'OBS ', 'MANAGER ', 'UNIT ', 'Result=', 'ActiveState=', 'MainPID=', 'ExecMainStatus=',
            'DevicePolicy=', 'DeviceAllow=', 'PrivateDevices=', 'APP ', 'MOUNT ',
            'NODE ', 'dd:', 'READ ', 'END ')
    rows = iter(row for row in log.splitlines() if row.startswith(tags))

    def expect(pattern):
        row = next(rows, '')
        match = re.fullmatch(pattern, row)
        if not match:
            raise ValueError(f'服务记录不符，预期 {pattern.split()[0]}，实际 {row or "记录结束"}')
        return match.groups()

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
