# 无板入门：Buildroot + QEMU Linux

想观察设备节点，选 x86-64 虚拟盘。想查设备树匹配和延迟探测，选 ARM64 按键。两个实验都使用预编译的客体内核。想从源码制作系统，再按 Buildroot 步骤准备工具链和镜像。

| 想做什么 | 需要什么 | 2026-12-24 验证进度 |
| --- | --- | --- |
| [核对串口记录](../problems/linux-driver-no-dev-node.md#qemu-没有-devvda) | Python 3 | 读现成记录，含错误设备号反例，不启动虚拟机 |
| [观察模块加载与设备节点出现](#qemu-两次启动实验) | QEMU、GNU cpio、预编译客体内核和静态 BusyBox | 实际启动无盘和有盘两组，自动检查 6 个观测点后关机 |
| [观察设备树匹配和延迟探测](#arm64-设备树与-gpio-按键实验) | QEMU ARM64、设备树工具、预编译客体文件 | 五组实测，比较相同模块在不同设备名、compatible 与控制器状态下的绑定 |
| [观察驱动绑定后的按键事件](#冷插拔与按键读回) | 沿用 ARM64 客体文件，另需 Python 3 | 四组实测，区分模块别名和打包路径，比较两种键码的按下与松开 |
| [用 Buildroot 生成自己的系统](#buildroot-配置与依赖检查) | 构建工具、网络、较多磁盘和时间 | 已获取固定源码、生成默认配置、通过依赖检查并核对启动参数。尚未完整编译或登录这份 Buildroot 镜像 |

## QEMU 两次启动实验

在 Linux x86-64 主机准备 Python 3、GNU cpio、QEMU x86、curl、sha256sum、dpkg-deb 和 xz 解压支持。下面用 Debian 13 的同一份内核包取得内核与模块，BusyBox 供客体的 `/init` 使用。示例从[固定的 Debian 快照](https://snapshot.debian.org/archive/debian/20261117T190000Z/)读取约 34 MiB 的包，散列来自该快照的签名索引。只解包到新目录，主机无需安装客体内核。运行前核对可信来源，旧版本限于隔离教学。

在知识库根目录执行。圆括号将变量和出错退出限制在子 shell 内。下载目录会保留，路径在开头打印。

```sh
(
  set -eu
  lab=$(mktemp -d)
  echo "lab=$lab"
  base=https://snapshot.debian.org/archive/debian/20261117T190000Z/pool/main
  ver=6.12.107+deb13-cloud-amd64
  curl -fsSL "$base/l/linux-signed-amd64/linux-image-${ver}_6.12.107-1_amd64.deb" -o "$lab/kernel.deb"
  curl -fsSL "$base/b/busybox/busybox-static_1.37.0-6+b9_amd64.deb" -o "$lab/busybox.deb"
  (
    cd "$lab"
    echo '04434ff520f860423eafe4203d986a35682ce73c2f71baa39e988ca0da93ac91  kernel.deb' | sha256sum -c -
    echo '598a3fd92bdafc34cd81196b2952ad36e910e47a4ecf162f8ce5e8e262598e53  busybox.deb' | sha256sum -c -
    dpkg-deb -x kernel.deb guest
    dpkg-deb -x busybox.deb guest
  )
  python3 tools/qemu_virtio_lab.py \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$lab/serial.txt"
  cat "$lab/serial.txt"
)
```

本次使用 QEMU 10.0.13、GNU cpio 2.15 和 Python 3.12.14。主机工具放在工作目录，启动时另传 `-bios` 和 `-L` 指向同套 SeaBIOS 和 QEMU 固件目录。系统已正确安装时通常可直接运行上述命令。

[实验程序](../../tools/qemu_virtio_lab.py)用同一份 initramfs 连续启动两次。它使用 TCG 软件模拟、384 MiB 客体内存、串口输出和禁用网络的配置。第一次无盘，第二次增加 1 MiB 空白只读 VirtIO 盘。两次都从内存运行，客体中的 `insmod`、挂载和关机均由客体自己的 PID 1 执行。不要在宿主机上手动加载这个内核模块。脚本清理临时盘和 initramfs，保留上述下载目录及串口记录。

成功时标准错误显示“两次 QEMU 启动通过”，标准输出是原始记录。看[设备号对照表](../problems/linux-driver-no-dev-node.md#qemu-没有-devvda)解释 6 个观测点。若中途失败，保存首个报错和不完整的 `serial.txt`。脚本只接受这个实验的记录格式，每次启动最多等待 90 秒。QEMU 正常退出也可能没有运行完实验。

- 只有内核消息或出现 `Failed to execute /init` 时，先核对 BusyBox 架构、静态链接及内核的 initramfs 支持。
- 在 `initial` 后停止时，先检查模块与客体内核是否出自同一个包。此例要求 `CONFIG_VIRTIO_PCI=y`、`CONFIG_VIRTIO_BLK=m` 和 `CONFIG_DEVTMPFS=y`。内建块驱动的系统会有不同的观测顺序。
- 记录不完整时可以在另一台机器用 `--replay` 核对，缺失字段不能当作设备不存在。

## ARM64 设备树与 GPIO 按键实验

这次用 QEMU 的 `virt` 机器，观察 Linux platform 总线如何绑定一个 GPIO 按键。先读[五组观测和反例](../problems/linux-driver-no-dev-node.md#deferred-probe-pending-与设备树匹配)，再动手。前面的 x86-64 客体文件不能混用。

2026-12-24 实验环境为 Debian 13 x86-64 主机、QEMU 10.0.13、设备树编译器 1.7.2、GNU cpio 2.15。客体用 Linux `6.12.107+deb13-arm64` 和静态 BusyBox 1.37.0。该内核把 PL061 控制器驱动编进了内核，按键驱动为模块。主机需有 Bash、`qemu-system-aarch64`、`dtc`、`fdtput`、GNU cpio、xz、coreutils、curl 和 dpkg-deb。Debian 的模拟器和设备树工具分别在 `qemu-system-arm` 和 `device-tree-compiler` 包里。

在知识库根目录执行。命令从[固定的 Debian 快照](https://snapshot.debian.org/archive/debian/20261117T190000Z/)下载约 90 MiB，先用签名索引里的 SHA-256 校验，再把两个客体包解到同一新目录。无需替换主机内核。只在隔离的教学环境复现这些旧版本。

```sh
(
  set -eu
  lab=$(mktemp -d)
  echo "lab=$lab"
  base=https://snapshot.debian.org/archive/debian/20261117T190000Z/pool/main
  curl -fsSL "$base/l/linux-signed-arm64/linux-image-6.12.107+deb13-arm64_6.12.107-1_arm64.deb" -o "$lab/kernel.deb"
  curl -fsSL "$base/b/busybox/busybox-static_1.37.0-6+b9_arm64.deb" -o "$lab/busybox.deb"
  (
    cd "$lab"
    echo '20c92f3f97dd466e0400a6fcb792bde85af842fbb5e8b471370065e3de9d9fc9  kernel.deb' | sha256sum -c -
    echo 'c833be48abfa16bc19c4966ec93e289ff1ce5d2f1476cad3a57bd105378cd15c  busybox.deb' | sha256sum -c -
    dpkg-deb -x kernel.deb guest
    dpkg-deb -x busybox.deb guest
  )
  bash tools/qemu_gpio_probe.sh "$lab/guest" > "$lab/probe.txt"
  cat "$lab/probe.txt"
  python3 assistant/assistant.py analyze --format linux --input "$lab/probe.txt"
)
```

[启动脚本](../../tools/qemu_gpio_probe.sh)导出虚拟机的设备树并修改临时副本。五次启动共用一份内核和内存根文件系统，每次最多等 90 秒。客体每次用 512 MiB 内存，不接网络和磁盘，加载模块、挂载 debugfs 和关机都发生在客体里。下载文件、解包目录和串口记录保留在命令开头打印的目录。

**验收**看五个 `RUN` 段的 `GUEST`、`OBS before`、`OBS after` 和 `END gpio`。脚本逐组检查客体内核版本、节点名、运行时属性、模块、绑定和延迟队列。最后一组还检查恢复控制器后的 `OBS restored`，只在临时客体里解绑和重新绑定虚拟控制器。延迟组最多再等 8 秒收集内核警告。超时警告出现的时刻受调度影响，可能缺失，脚本用队列观测判定。助理只读提供的日志，不访问这台客体。

- 若没有 `GUEST`，先确认内核和 BusyBox 都为 arm64，再查串口 `ttyAMA0` 和 `/init` 的首个报错。
- 若只到 `OBS before`，检查 `gpio_keys.ko.xz` 是否来自同一个内核包，以及模块加载报错。
- 若修改 DTB 时出错，先查本机 QEMU 生成的树中是否仍有 `/gpio-keys` 和 `/pl061@9030000`。这些路径针对本次虚拟机，不可套用到实板。

### 冷插拔与按键读回

没有模拟器也可以从[按键事件对照](../problems/linux-driver-no-dev-node.md#有事件节点为什么收不到电源键)开始，只用 Python 检查随库串口记录。要在同一台 ARM64 虚拟机配置上复现，请先按上方步骤准备客体文件，再在仓库根目录运行下列命令。提示时粘贴上一步 `lab=` 后面的目录路径，不含 `lab=`。

```sh
(
  set -eu
  printf '客体包解压目录的上一级路径：'
  IFS= read -r lab
  events=$(mktemp "$lab/events.XXXXXX")
  echo "events=$events"
  bash tools/qemu_gpio_probe.sh "$lab/guest" --events > "$events"
  cat "$events"
  python3 assistant/assistant.py analyze --format linux --input "$events"
)
```

[启动脚本](../../tools/qemu_gpio_probe.sh)的 `--events` 选项另起四个临时客体，每个最多 90 秒。新模式从同一内核包再取 `evdev.ko.xz`，客体使用 BusyBox 建立模块索引，先按平台设备的别名查找驱动。实验只扫描目标设备及其输入子设备，未验证通用热插拔服务。

1. 在 cold-fallback 和 cold-missing 段找 `STEP platform rc=1`。两次解析都失败，再按模块名加载时只有第一组绑定。对照[别名、模块路径和错误原文](../problems/linux-driver-no-dev-node.md#gpio-keys-手动加载成功但自动加载失败)。助理逐行提示检查方向，不替代实验验收。
2. 在 power 和 volume 段核对 `OBS input`。两组都已绑定按键驱动，按输入设备的别名加载 evdev 后才有[对应的事件节点](../problems/linux-driver-no-dev-node.md#gpio-keys-已绑定却没有-devinputevent0)。若停在这一步，检查 `CONFIG_INPUT_EVDEV`、模块版本和 `input*/modalias`。
3. 客体打开事件节点并输出 `READY` 后，主机脚本通过专用管道向**本次启动的 QEMU** 发送 `system_powerdown`。在这个未使用 ACPI 电源按钮的 [virt 配置](https://github.com/qemu/qemu/blob/v10.0.13/hw/arm/virt.c#L1011-L1043)上，请求触发[虚拟 GPIO 按下和定时松开](https://github.com/qemu/qemu/blob/v10.0.13/hw/gpio/gpio_key.c#L61-L76)。请勿对工作中的虚拟机尝试，其他客体可能直接关机。
4. 脚本自动[核对四组完整记录](../../tools/qemu_gpio_events.py)。前两组比较索引与模块状态，后两组比较设备号、打开的节点、运行时键码和两对按键与同步事件。只有 `READY` 时先查 QEMU 控制请求和设备树中按键所接的引脚，不要把虚拟机退出当成读回成功。

本次按客体原生 ARM64 [input_event 布局](https://github.com/gregkh/linux/blob/v6.12.107/include/uapi/linux/input.h#L28-L47)每次读 24 字节，跳过前 16 字节时间戳。其他 ABI 的布局可能不同。实验没有验证实板的引脚接线、电平、机械消抖或产品电源策略。

## Buildroot 配置与依赖检查

选择固定的 [Buildroot 2024.02.11 配置](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/configs/qemu_x86_64_defconfig)，用于复现实验。生产项目应另选仍受维护的版本。先在普通用户终端检查 `uname -m`、`gcc --version`、`make --version`、`df -h .` 和网络条件。完整系统要求见[官方手册](https://buildroot.org/downloads/manual/manual.html#requirement)。

### 准备工具

以下是 Debian/Ubuntu 安装示例，需要管理员权限，会更改主机。此次实验在工作目录内准备工具，没有运行这两条系统安装命令。

```sh
sudo apt-get update
sudo apt-get install build-essential git wget cpio rsync bc file unzip \
  python3 perl patch gzip bzip2 tar sed diffutils findutils gawk \
  libncurses-dev qemu-system-x86
```

`libncurses-dev` 用于可选的菜单配置。此版本的默认配置包含主机 QEMU 构建选项，独立安装的系统 QEMU 也可用于前面的实验。主机 GCC 用于编译构建工具，目标程序的工具链由 Buildroot 配置决定。

### 生成默认配置

在空的工作目录执行。保留原项目的配置，勿在已定制过的源码树直接覆盖 `.config`。

```sh
git clone --branch 2024.02.11 --depth 1 https://gitlab.com/buildroot.org/buildroot.git buildroot
cd buildroot
git describe --tags --always
git rev-parse HEAD
make qemu_x86_64_defconfig
make dependencies
```

在 Debian 13 x86-64 主机上，实际提交为 `4d772ebe75a922695e3c0c71ae7236c89ba76e01`。标签检出时显示 detached HEAD 属正常现象。第一次生成 `.config` 成功，接着 `make dependencies` 失败，报出以下三项。

```text
You must install 'cpio' on your build machine
You must install 'rsync' on your build machine
You must install 'bc' on your build machine
```

补齐 GNU cpio 2.15、rsync 3.4.1 和 bc 1.07.1 后，同一目录重跑依赖检查退出 0。依赖通过只能说明这一关成功，还需分别检查下载、编译和镜像生成。默认配置选用 Linux 6.1.44、bzImage 和 ext2 根盘，可用下面的命令检查。

```sh
grep -E '^(BR2_LINUX_KERNEL_CUSTOM_VERSION_VALUE|BR2_LINUX_KERNEL_BZIMAGE|BR2_TARGET_ROOTFS_EXT2|BR2_TARGET_GENERIC_GETTY_PORT|BR2_PACKAGE_HOST_QEMU)=' .config
grep -E '^CONFIG_(VIRTIO_PCI|VIRTIO_BLK|SERIAL_8250_CONSOLE|DEVTMPFS|EXT4_FS)=' board/qemu/x86_64/linux.config
```

这里的[内核配置输入](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/x86_64/linux.config)指定 `CONFIG_VIRTIO_BLK=y`。若最终内核仍采用该值，块驱动随内核启动，不会出现上面 Debian 客体等待加载模块的阶段。构建后要再看生成的内核 `.config`。

### 编译并检查镜像

以下为待执行步骤。构建耗时和占用随配置及缓存变化，先确保工作分区有足够空间。保留首次报错，失败后先排除下载、依赖或空间问题。

```sh
make
ls -lh output/images/
grep -E '^CONFIG_(VIRTIO_PCI|VIRTIO_BLK|SERIAL_8250_CONSOLE|DEVTMPFS|EXT4_FS)=' output/build/linux-6.1.44/.config
```

只有构建成功并确认 `output/images/bzImage`、`rootfs.ext2` 和 `start-qemu.sh` 均由这次构建生成，才进入下一步。

### Buildroot 找不到 start-qemu.sh 怎么排查

先分清缺的是镜像还是启动脚本。`bzImage` 和 `rootfs.ext2` 存在，仍可能没有 `start-qemu.sh`。反过来，旧目录里留着一个脚本，也不能证明本轮已经更新了它。

在 Buildroot 2024.02.11 的源码根目录做下面的主机实验。不编译、不启动 QEMU，只在新目录里单独运行[镜像后处理脚本](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/post-image.sh)。两份配置内容相同，只有文件名不同。

```sh
(
  set -eu
  lab=$(mktemp -d)
  echo "lab=$lab"
  export HOST_DIR="$lab/host"
  cp configs/qemu_x86_64_defconfig "$lab/lab_defconfig"
  for cfg in configs/qemu_x86_64_defconfig "$lab/lab_defconfig"; do
    export BINARIES_DIR="$lab/${cfg##*/}.images"
    mkdir "$BINARIES_DIR"
    bash board/qemu/post-image.sh "$BINARIES_DIR" "$cfg"
    echo "${cfg##*/} rc=$?"
    if test -x "$BINARIES_DIR/start-qemu.sh"; then
      grep '^exec ' "$BINARIES_DIR/start-qemu.sh"
    else
      echo 'start-qemu.sh absent'
    fi
  done
)
```

实测两个调用都返回 0。原名组生成了调用 `qemu-system-x86_64` 的脚本，改名组输出 `start-qemu.sh absent`。这里没有构建镜像，不能直接运行实验生成的脚本。

原因在于[默认配置](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/configs/qemu_x86_64_defconfig)把 `$(BR2_DEFCONFIG)` 作为参数传给后处理脚本。脚本取路径的文件名，在 `board/qemu/*/readme.txt` 里按行尾标记查启动命令。本例命中的是 `# qemu_x86_64_defconfig`。找不到命令时它直接成功退出。

回到实际构建，先看最后一次 make 的退出状态和本次输出目录。若镜像齐全，核对该目录的 `.config` 中 `BR2_DEFCONFIG`、`BR2_ROOTFS_POST_IMAGE_SCRIPT`、`BR2_ROOTFS_POST_SCRIPT_ARGS`，再查构建日志是否执行了后处理。沿用原板型做实验时，可在新目录从原名 defconfig 开始，再改输出目录内的配置。自定义板型要核对内核、驱动、盘和串口参数，不能仅把旧脚本复制过去。

## Buildroot 串口登录

固定版本的[原始命令](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/x86_64/readme.txt)使用图形窗口和串口，说明中将登录提示放在图形窗口。若只有终端，优先在 Buildroot 根目录运行生成的[启动脚本](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/start-qemu.sh.in)。

```sh
output/images/start-qemu.sh --serial-only -- -snapshot
```

实测时在独立目录执行该版本的 `board/qemu/post-image.sh`，让临时程序打印收到的参数。确认上述调用选择 `-nographic`，保留 `rootwait root=/dev/vda console=tty1 console=ttyS0`，使用 VirtIO 原始盘并传入 `-snapshot`。这是启动参数核对，尚无这份镜像的登录记录。快照模式下正常退出会丢弃盘上改动。脚本默认启用用户网络，教学镜像请在隔离环境运行。

| 卡在哪里 | 最先核查的证据 |
| --- | --- |
| 终端出现 `cannot use stdio by multiple character devices` | 使用 `--serial-only` 时不要再加 `-serial stdio`，避免默认监视器和显式串口争用标准输入输出。QEMU 10.0.13 已复现。 |
| 有内核输出，停在 `Waiting for root device` | [对照有盘与无盘两种情况](#接了盘为什么也会等待根设备)，核对接入方式、`root=` 和 `[vda]`。无 initramfs 时，根盘所需驱动须在挂载根文件系统前可用。仅把模块放进尚未挂载的根盘无法加载它。 |
| 已有 `[vda]` 但报 `VFS: Unable to mount root fs` | 对照 `root=`、整盘或分区、镜像格式和内核文件系统支持。不要把单独的 ext2 镜像误当成含分区表的系统盘。 |
| 看到内核启动，始终没有登录提示 | 核对是否已启动 init、最终 `/etc/inittab` 的 getty 与实际控制台。只有内核输出不能证明登录服务已运行。 |

若看到 `buildroot login:`，按当前配置登录。默认用户名通常为 `root`，口令取决于配置。以下命令在 **QEMU 客体** 内执行。

```sh
uname -a
cat /etc/os-release
cat /proc/cmdline
ls -l /dev/vda
cat /sys/class/block/vda/dev
```

先用 `poweroff` 正常关机。若仍需强制退出 `-nographic`，依次按 Ctrl+a、x。保存主机和工具版本、Buildroot 提交、配置、命令退出码、构建与启动日志和客体读回结果。虚拟机检查无法代替真实板级驱动与电气验证。

### 接了盘为什么也会等待根设备

`Waiting for root device /dev/vda...` 只说明当时还在等根设备。先看后面有没有挂载成功的记录。若启动停在这里，客体还没运行普通用户空间里的设备管理服务，改 udev 规则解决不了这个阶段的问题。

用[前面的 x86-64 Debian 内核](#qemu-两次启动实验)再做两次启动。这次不传 initramfs，也就没有早期的 `/init` 来加载 `virtio_blk.ko`。客体内核 `6.12.107+deb13-cloud-amd64` 把 VirtIO PCI 传输编进了内核，块驱动却是模块。

| QEMU 10.0.13 实测 | PCI 日志中的 `[1af4:1001]` | 内核等待 `/dev/vda` |
| --- | --- | --- |
| 不接盘 | 未观察到 | 是 |
| 接一块只读 VirtIO 空盘 | 出现 | 是 |

在[启动摘录](../../tools/data/qemu-root-boot.txt)中，`RUN` 是主机标记，方括号开头的行来自客体。第二组已经枚举到这次配置的 VirtIO 块设备，仍需要块驱动注册磁盘。即使补齐驱动，空盘也没有可挂载的根文件系统。单独一条等待消息无法区分没接盘与驱动尚不可用。

要复现，请先完成页首 x86-64 实验，在下面的提示中输入那次 `lab=` 后面的路径。每组最多观察 30 秒。预期两组都打印等待消息，并由主机 `timeout` 结束，退出码 124。若只有超时没有消息，先检查串口和启动日志，不能据此认定内核正在等待根盘。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  kernel="$lab/guest/boot/vmlinuz-6.12.107+deb13-cloud-amd64"
  test -s "$kernel"
  dir=$(mktemp -d)
  echo "logs=$dir"
  cd "$dir"
  truncate -s 1M empty.img
  for disk in off on; do
    set --
    if test "$disk" = on; then
      set -- -drive file=empty.img,if=virtio,format=raw,readonly=on
    fi
    rc=0
    timeout 30 qemu-system-x86_64 -M pc -accel tcg -m 384M -nic none -nodefaults \
      -display none -monitor none -serial stdio -no-reboot \
      -kernel "$kernel" -append 'console=ttyS0 rootwait root=/dev/vda' \
      "$@" </dev/null > "$disk.log" 2>&1 || rc=$?
    echo "$disk rc=$rc"
    grep -E '1af4:1001|Waiting for root device' "$disk.log" || true
  done
)
```
