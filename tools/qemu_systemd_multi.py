"""Observe fixed, kernel-name and sysfs instances with two live VirtIO disks."""
import re

if __package__:
    from .qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init
else:
    from qemu_systemd_access import HOST_FILES as SYSTEMD_FILES, observations, udev_init

HOST_FILES = SYSTEMD_FILES + ('/usr/bin/udevadm',)
SUMMARY = '已核对双盘的服务实例、移除和换盘期间留存进程的独立读回。'

_UNITS = r'''$bb mkdir -p /etc/udev/rules.d
$bb ln -s /usr/bin/udevadm /bin/systemd-udevd
$bb cat > /etc/udev/rules.d/80-lab.rules <<'RULES'
SUBSYSTEM=="block", KERNEL=="vd[ab]", TAG+="systemd", GROUP="1900", MODE="0640", ENV{SYSTEMD_WANTS}+="shared.service reader@%k.service path@.service"
RULES
$bb cat >/reader <<'READER'
set -eu
bb=/bin/busybox
while :; do
    if [ -s "/run/ask.$1" ]; then
        read -r stage <"/run/ask.$1"
        log="/run/log/$stage.$1"
        if [ ! -e "$log" ]; then
            seq=$($bb cat /sys/class/block/"$2"/diskseq)
            byte=$($bb dd if="/dev/$2" bs=1 count=1 status=none)
            echo "APP $stage $1 pid=$$ uid=$($bb id -u) disk=$2 seq=$seq byte=$byte" >"$log.tmp"
            $bb mv "$log.tmp" "$log"
        fi
    fi
    $bb sleep 0.1
done
READER
$bb cat >/identify <<'IDENTIFY'
set -eu
seq=$(/bin/busybox cat "$3/diskseq")
echo "PATH seq=$seq instance=$1 unescaped=$2 sys=$3" >"/run/log/path.$seq"
IDENTIFY
cd /etc/systemd/system
for name in shared reader@; do
    disk=vda
    if [ "$name" = reader@ ]; then disk=%i; fi
    $bb cat >"$name.service" <<EOF
[Unit]
DefaultDependencies=no
BindsTo=dev-$disk.device
After=dev-$disk.device
[Service]
User=1100
Group=1100
SupplementaryGroups=1900
DevicePolicy=closed
DeviceAllow=/dev/$disk r
ExecStart=/bin/sh /reader %N $disk
EOF
done
$bb cat >path@.service <<'UNIT'
[Unit]
DefaultDependencies=no
After=%i.device
[Service]
Type=oneshot
User=1100
Group=1100
ExecStart=/bin/sh /identify %i %I %f
UNIT
'''

_CONTROLLER = r'''attach() {
    sys=/sys/class/block/$1
    wait_for test -b "/dev/$1"
    seq=$($bb cat "$sys/diskseq")
    wait_for test -s "/run/log/path.$seq"
    serial=$($bb cat "$sys/serial")
    dev=$($bb stat -c '%t:%T' "/dev/$1")
    dev=$($bb printf '%d:%d' "0x${dev%:*}" "0x${dev#*:}")
    [ "$dev" = "$($bb cat "$sys/dev")" ]
    echo "DISK $1 dev=$dev seq=$seq serial=$serial"
    echo "REQUEST $1 $(udevadm info -q property --property=SYSTEMD_WANTS --value "$sys")"
    main=$(systemctl show "dev-$1.device" --value -p Following)
    echo "PRIMARY $main wants=$(systemctl show "$main" --value -p Wants)"
    $bb cat "/run/log/path.$seq"
}
sample() {
    # The same surviving service must open its device afresh for each requested stage.
    echo "$1" >"/run/ask.$2.tmp"
    $bb mv "/run/ask.$2.tmp" "/run/ask.$2"
    wait_for test -s "/run/log/$1.$2"
    unit "$2"
    $bb cat "/run/log/$1.$2"
}
unit() {
    systemctl show "$1.service" -p Id -p ActiveState -p MainPID -p BindsTo -p After -p DeviceAllow >/run/state
    $bb awk -F= '
        $1=="Id" { name=$2 }
        $1=="ActiveState" { state=$2 }
        $1=="MainPID" { pid=$2 }
        $1=="BindsTo" { binds=$2 }
        $1=="After" { after=$2 }
        $1=="DeviceAllow" { allow=$2 }
        END { print "UNIT " name " state=" state " pid=" pid " binds=" binds " ordered=" (index(" " after " ", " " binds " ")>0) " allow=" allow }
    ' /run/state
}
stopped() {
    [ "$(systemctl show "$1.service" --value -p ActiveState)" = inactive ]
}
echo "READY add helper=udev"
attach vda
sample A shared
sample A reader@vda
echo "READY second"
attach vdb
sample AB shared
sample AB reader@vda
sample AB reader@vdb
echo "READY remove"
wait_for test ! -e /dev/vda
wait_for test ! -e /sys/class/block/vda
wait_for stopped shared
wait_for stopped reader@vda
echo "REMOVED vda sys=none node=none"
unit shared
unit reader@vda
sample B reader@vdb
echo "READY reinsert"
attach vda
sample CB shared
sample CB reader@vda
sample CB reader@vdb
'''

INIT = udev_init(_UNITS, _CONTROLLER)


def verify(log):
    """Correlate each udev request with its expanded dependencies, units and reads."""
    rows, expect = observations(log, ('UDEV ', 'REQUEST ', 'PRIMARY ', 'PATH '))
    expect('RUN multi')
    expect(r'GUEST kernel=\S+')
    expect(r'MANAGER pid1=systemd version=\S+ cgroup=cgroup2')
    expect(r'UDEV version=\d+')
    disks = {}
    pids = {}

    def attach(name, letter):
        number, seq = expect(rf'DISK {name} dev=(\d+:\d+) seq=([1-9]\d*) serial=LAB-{letter}',
                             label=f'DISK {name} 对应 LAB-{letter}')
        if any(int(seq) <= int(old) for _, old in disks.values()):
            raise ValueError(f'LAB-{letter} 缺少新磁盘序号')
        if number in {dev for other, (dev, _) in disks.items() if other != name}:
            raise ValueError('在位的两块盘不能使用相同的设备号')
        disks[name] = number, seq
        reader = f'reader@{name}.service'
        request = f'REQUEST {name} shared.service {reader} path@.service'
        expect(re.escape(request), label=request)
        instance, wants = expect(rf'PRIMARY (sys-devices-\S+-block-{name})\.device wants=(.+)',
                                 label=f'{name} 的主设备依赖')
        if sorted(wants.split()) != sorted(['shared.service', reader, f'path@{instance}.service']):
            raise ValueError(f'{name} 的服务名或模板展开不符')
        unescaped, sysfs = expect(rf'PATH seq={seq} instance={re.escape(instance)} '
                                  rf'unescaped=(\S+) sys=(/sys/devices/\S+/block/{name})',
                                  label=f'{name} 的 PATH seq={seq}')
        # In this PCI lab all path components use ASCII letters, digits, ":" or ".".
        if '/' + unescaped != sysfs or unescaped.replace('/', '-') != instance:
            raise ValueError(f'{name} 的实例名与 sysfs 路径不一致')

    def unit(service, name, active=True):
        state = 'active' if active else 'inactive'
        binding = f'binds=dev-{name}.device ordered=1 allow=/dev/{name} r'
        pid, = expect(rf'UNIT {service}\.service state={state} pid=(0|[1-9]\d*) {re.escape(binding)}',
                      label=f'UNIT {service}.service state={state} {binding}')
        if not active and pid != '0':
            raise ValueError(f'{service} 停止后仍有主进程')
        return pid

    def sample(stage, service, letter):
        name = 'vdb' if letter == 'B' else 'vda'
        pid = unit(service, name)
        key = service, letter
        if key in pids:
            if pid != pids[key]:
                raise ValueError(f'{stage} 的 {service} 未保持原进程')
        elif int(pid) <= 1 or pid in pids.values():
            raise ValueError(f'{stage} 的 {service} 缺少独立的新进程')
        pids[key] = pid
        record = f'APP {stage} {service} pid={pid} uid=1100 disk={name} seq={disks[name][1]} byte={letter}'
        expect(re.escape(record), label=record)

    expect('READY add helper=udev')
    attach('vda', 'A')
    sample('A', 'shared', 'A')
    sample('A', 'reader@vda', 'A')
    expect('READY second')
    attach('vdb', 'B')
    sample('AB', 'shared', 'A')
    sample('AB', 'reader@vda', 'A')
    sample('AB', 'reader@vdb', 'B')
    expect('READY remove')
    expect('REMOVED vda sys=none node=none')
    unit('shared', 'vda', active=False)
    unit('reader@vda', 'vda', active=False)
    sample('B', 'reader@vdb', 'B')
    expect('READY reinsert')
    attach('vda', 'C')
    sample('CB', 'shared', 'C')
    sample('CB', 'reader@vda', 'C')
    sample('CB', 'reader@vdb', 'B')
    expect('END systemd')
    if next(rows, None) is not None:
        raise ValueError('存在多余的双盘实验记录')
