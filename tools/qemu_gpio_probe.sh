#!/usr/bin/env bash
# Run with the unpacked, version-matched Debian arm64 guest directory.
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 || ( $# == 2 && $2 != --events ) ]]; then
    echo "用法：bash tools/qemu_gpio_probe.sh 客体解包目录 [--events]" >&2
    exit 2
fi
version=6.12.107+deb13-arm64
guest=$(cd -- "$1" && pwd)
kernel="$guest/boot/vmlinuz-$version"
input="$guest/usr/lib/modules/$version/kernel/drivers/input"
module="$input/keyboard/gpio_keys.ko.xz"
for file in "$kernel" "$module" "$guest/usr/bin/busybox"; do
    [[ -f "$file" ]] || { echo "缺少客体文件 $file" >&2; exit 2; }
done
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work"/root/{bin,proc,sys,dev}
cp "$guest/usr/bin/busybox" "$work/root/bin/"
mods="$work/root/lib/modules/$version"
mkdir -p "$mods"
xz -dc "$module" > "$mods/gpio_keys.ko"
if [[ ${2:-} == --events ]]; then
    xz -dc "$input/evdev.ko.xz" > "$mods/evdev.ko"
fi

# This here-document is /init inside QEMU. No host mounts or module loading.
cat > "$work/root/init" <<'GUEST'
#!/bin/busybox sh
set -eu
[ "$$" = 1 ] || exit 2
b=/bin/busybox
$b mount -t proc proc /proc
$b mount -t sysfs sysfs /sys
$b mount -t devtmpfs devtmpfs /dev
$b mount -t debugfs debugfs /sys/kernel/debug
dev=/sys/bus/platform/devices/kb-keys
[ -d "$dev" ] || dev=/sys/bus/platform/devices/gpio-keys
name=${dev##*/}
compat=$($b tr -d '\000' < "$dev/of_node/compatible")
status=/sys/firmware/devicetree/base/pl061@9030000/status
pl061=absent
if [ -f "$status" ]; then pl061=$($b tr -d '\000' < "$status"); fi
echo "GUEST kernel=$($b uname -r) name=$name compatible=$compat pl061_status=$pl061"
observe() {
    mod=no link=none waiting=no
    if [ -d /sys/module/gpio_keys ]; then mod=yes; fi
    if [ -L "$dev/driver" ]; then link=$($b readlink "$dev/driver"); fi
    deferred=$($b cat /sys/kernel/debug/devices_deferred)
    if echo "$deferred" | $b grep -qE "^$name([[:space:]]|$)"; then waiting=yes; fi
    echo "OBS $1 module=$mod driver=${link##*/} deferred=$waiting"
}
mods=/lib/modules/$($b uname -r)
# A one-shot coldplug scan, with no hotplug daemon in this initramfs.
coldplug() {
    if [ "$lab_case" = cold-missing ]; then
        # This is a disposable guest. Exclude only the key driver from depmod.
        $b mv "$mods/gpio_keys.ko" /gpio_keys.ko
    fi
    $b depmod -a
    $b cat "$mods/modules.dep" "$mods/modules.alias"
    observe before
    alias=$($b cat "$dev/modalias")
    echo "ALIAS platform=$alias"
    rc=0
    $b modprobe "$alias" || rc=$?
    echo "STEP platform rc=$rc"
    observe alias
    if [ "$lab_case" = cold-fallback ] || [ "$lab_case" = cold-missing ]; then
        rc=0
        $b modprobe gpio_keys || rc=$?
        echo "STEP by-name rc=$rc"
        observe by-name
        return
    fi

    # Device tree cells are big endian, regardless of the guest CPU.
    cell=$($b hexdump -v -e '4/1 "%02x"' "$dev/of_node/poweroff/linux,code")
    echo "OBS linux,code=$((0x$cell))"
    set -- "$dev"/input/input*
    [ "$#" = 1 ] && [ -f "$1/modalias" ] || exit 1
    input=$1
    alias=$($b cat "$input/modalias")
    echo "ALIAS ${input##*/}=$alias"
    [ ! -d /sys/module/evdev ] || exit 1
    for path in "$input"/event* /dev/input/event*; do
        [ ! -e "$path" ] || exit 1
    done
    echo 'OBS input evdev=no event=none node=none'
    $b modprobe "$alias"
    [ -d /sys/module/evdev ] || exit 1
    set -- "$input"/event*
    [ "$#" = 1 ] && [ -f "$1/dev" ] || exit 1
    path=/dev/input/${1##*/}
    [ -c "$path" ] || exit 1
    hex=$($b stat -c '%t:%T' "$path")
    node=$($b printf '%d:%d' "0x${hex%:*}" "0x${hex#*:}")
    echo "OBS input evdev=yes event=${1##*/} sys=$($b cat "$1/dev") node=$node"

    # Open before signalling the host. Native arm64 input_event is 24 bytes.
    exec 3<"$path"
    echo "READY $path"
    for n in 1 2 3 4; do
        $b dd bs=24 count=1 of=/event <&3 2>/dev/null
        [ "$($b stat -c %s /event)" = 24 ] || exit 1
        $b hexdump -v -s 16 -e '"EVENT " 1/2 "%u" " " 1/2 "%u" " " 1/4 "%u\n"' /event
    done
}
case "$lab_case" in
    cold-fallback|cold-missing|power|volume)
        coldplug
        echo 'END gpio'
        $b poweroff -f
        exit 0
        ;;
esac
pl=/sys/bus/amba/drivers/pl061_gpio
if [ "${lab_case:-}" = retry ]; then
    [ -L "$pl/9030000.pl061" ] || exit 1
    echo 9030000.pl061 > "$pl/unbind"
    [ ! -L "$pl/9030000.pl061" ] || exit 1
    echo 'STEP pl061 unbound'
fi
observe before
$b insmod "$mods/gpio_keys.ko"
$b sleep 1
observe after
if [ "$waiting" = yes ]; then
    echo "$deferred" | $b grep -E "^$name([[:space:]]|$)"
    # The timeout warning is emitted asynchronously and may be absent.
    for n in 1 2 3 4 5 6 7 8; do
        if $b dmesg | $b grep -F "platform $name: deferred probe pending:"; then break; fi
        $b sleep 1
    done
fi
if [ "${lab_case:-}" = retry ]; then
    echo 9030000.pl061 > "$pl/bind"
    [ -L "$pl/9030000.pl061" ] || exit 1
    echo 'STEP pl061 rebound'
    for n in 1 2 3 4 5; do
        [ -L "$dev/driver" ] && break
        $b sleep 1
    done
    observe restored
fi
echo 'END gpio'

$b poweroff -f
GUEST
chmod 755 "$work/root/init"
(cd "$work/root" && find bin proc sys dev lib init -print |
    cpio --quiet -o -H newc --owner=0:0) > "$work/init.cpio"

qemu=(qemu-system-aarch64 -accel tcg -cpu cortex-a57 -m 512M -nic none
      -nodefaults -display none -monitor none -no-reboot)
"${qemu[@]}" -machine "virt,dumpdtb=$work/virt.dtb" </dev/null
# Keep the original phandles. Rename the consumer so a name match cannot
# conceal the intentionally wrong compatible in the mismatch case.
dtc -q -I dtb -O dts "$work/virt.dtb" > "$work/virt.dts"
sed 's/^\([[:space:]]*\)gpio-keys {/\1kb-keys {/' "$work/virt.dts" |
    dtc -q -I dts -O dtb -o "$work/reference.dtb"
cp "$work/reference.dtb" "$work/mismatch.dtb"
fdtput -t s "$work/mismatch.dtb" /kb-keys compatible kb,wrong-key
cp "$work/virt.dtb" "$work/fallback.dtb"
fdtput -t s "$work/fallback.dtb" /gpio-keys compatible kb,wrong-key
cp "$work/reference.dtb" "$work/defer.dtb"
fdtput -t s "$work/defer.dtb" /pl061@9030000 status disabled

cp "$work/reference.dtb" "$work/retry.dtb"

# Send the virtual button request only after the guest has opened its event node.
run_input() {
    local label=$1 tree=$2 serial="$work/serial" qmp="$work/qmp" pid rc=0
    echo "RUN $label"
    : > "$serial"
    timeout 90 "${qemu[@]}" -machine virt -kernel "$kernel" -dtb "$work/$tree.dtb" \
        -initrd "$work/init.cpio" -append "console=ttyAMA0 panic=1 loglevel=4 lab_case=$label" \
        -serial "file:$serial" -qmp stdio <&"$control" > "$qmp" &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        if grep -q '^READY /dev/input/event' "$serial"; then
            printf '%s\n' '{"execute":"qmp_capabilities"}' '{"execute":"system_powerdown"}' >&"$control"
            break
        fi
        sleep 0.1
    done
    wait "$pid" || rc=$?
    tr -d '\r' < "$serial"
    if [[ $rc != 0 ]] || grep -q '"error"' "$qmp" ||
       [[ $label != cold-* && $(grep -c '"return"' "$qmp") != 2 ]]; then
        cat "$qmp" >&2
        echo "$label 启动、按键请求或退出失败（状态 $rc）" >&2
        exit 1
    fi
}
if [[ ${2:-} == --events ]]; then
    cp "$work/reference.dtb" "$work/volume.dtb"
    fdtput -t i "$work/volume.dtb" /kb-keys/poweroff linux,code 115
    mkfifo "$work/control"
    exec {control}<>"$work/control"
    {
        run_input cold-fallback fallback
        run_input cold-missing reference
        run_input power reference
        run_input volume volume
    } | tee "$work/events.txt"
    python3 "$(dirname "$0")/qemu_gpio_events.py" "$work/events.txt"
    exit 0
fi

run_case() {
    local label=$1 name=$2 compat=$3 status=$4 driver=$5 waiting=$6
    local out="$work/$label.txt"
    echo "RUN $label"
    timeout 90 "${qemu[@]}" -serial stdio -machine virt -kernel "$kernel" -dtb "$work/$label.dtb" \
        -initrd "$work/init.cpio" -append "console=ttyAMA0 panic=1 loglevel=4 deferred_probe_timeout=3 lab_case=$label" \
        </dev/null | tr -d '\r' | tee "$out"
    # A reboot after an init failure can also give QEMU exit status zero.
    for row in "GUEST kernel=$version name=$name compatible=$compat pl061_status=$status" \
               'OBS before module=no driver=none deferred=no' \
               "OBS after module=yes driver=$driver deferred=$waiting" 'END gpio'; do
        grep -Fxq "$row" "$out" || { echo "$label 缺少预期观测：$row" >&2; exit 1; }
    done
    if [[ "$label" = retry ]]; then
        grep -Fxq 'OBS restored module=yes driver=gpio-keys deferred=no' "$out" ||
            { echo "供应者恢复后未观察到绑定" >&2; exit 1; }
    fi
}
run_case reference kb-keys   gpio-keys    absent   gpio-keys no
run_case mismatch  kb-keys   kb,wrong-key absent   none      no
run_case fallback  gpio-keys kb,wrong-key absent   gpio-keys no
run_case defer     kb-keys   gpio-keys    disabled none      yes
run_case retry     kb-keys   gpio-keys    absent   none      yes
echo "五组启动的模块、绑定及延迟队列观测均符合预期，恢复组重新绑定成功。" >&2
