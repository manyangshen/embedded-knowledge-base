# 无板入门：Buildroot + QEMU Linux

想观察设备节点，选 x86-64 虚拟盘。想查设备树匹配和延迟探测，选 ARM64 按键。两个实验都使用预编译的客体内核。想从源码制作系统，再按 Buildroot 步骤准备工具链和镜像。

| 想做什么 | 需要什么 | 验证进度 |
| --- | --- | --- |
| [核对串口记录](../problems/linux-driver-no-dev-node.md#qemu-没有-devvda) | Python 3 | 读现成记录，含错误设备号反例，不启动虚拟机 |
| [观察模块加载与设备节点出现](#qemu-两次启动实验) | QEMU、GNU cpio、预编译客体内核和静态 BusyBox | 实际启动无盘和有盘两组，自动检查 6 个观测点后关机 |
| [在运行中插拔虚拟盘](#qemu-热插拔与-mdev-实验) | 沿用 x86-64 客体文件 | 四组实测，区分扫描、收到事件、执行加载和驱动重新绑定 |
| [节点存在却无法读取](#qemu-udev-权限实验) | 沿用 x86-64 客体文件，另需主机 udev、setpriv 与 ldd | 核对规则重载、加组前后的进程凭据和不同挂载选项下的读回 |
| [终端看得到设备，服务读不了](#qemu-systemd-服务实验) | 同一套 x86-64 客体文件及主机 systemd 工具和库 | 对照六组服务的设备允许列表、私有视图和实际读回 |
| [设备重插后原服务读不到数据](#qemu-重插实验) | 沿用 x86-64 系统服务实验的工具与文件 | 对照拔盘后关闭或保留旧描述符，核对设备号、进程和读回 |
| [让服务随虚拟盘启停](#qemu-服务自动启停实验) | 沿用系统服务实验，另需 udevadm | 比较设备就绪前后、移除以及再次接入时的服务状态与应用数据 |
| [让两块盘的接入事件重叠](#qemu-并发实验) | 沿用 udev 权限实验的工具 | 对调两个事件的完成顺序，逐盘验证何时能读 |
| [服务依赖两块盘，第二块盘晚到](#qemu-等待设备实验) | 同一套系统服务和 udev 工具 | 区分设备作业超时与服务启动超时，验证自动触发和人工恢复 |
| [两次读取之间拔掉一块盘](#qemu-采样实验) | 同一套系统服务和 udev 工具 | 检查半条记录、上次完整样本和换盘后新旧描述符的读数 |
| [服务重启后又从第 1 轮开始](#qemu-会话实验) | 同一套系统服务和 udev 工具 | 对照重启与重载，检查旧样本与子进程重建后的重复计数 |
| [拔掉一块盘后检查另一块](#qemu-双盘实验) | 同一套系统服务和 udev 工具 | 对照共用服务与每盘一个实例，换盘前后按进程检查新读回 |
| [换个接入顺序后核对设备配置](#qemu-设备身份实验) | 沿用 udev 权限实验的工具 | 两种顺序、六种异常，逐盘核对应用输出和拒用原因 |
| [打开节点前后分别换盘](#qemu-换盘实验) | x86-64 客体文件、GCC 和静态 C 库 | 检查设备号复用、旧描述符短读和重新选配置后的读回 |
| [观察设备树匹配和延迟探测](#arm64-设备树与-gpio-按键实验) | QEMU ARM64、设备树工具、预编译客体文件 | 五组实测，比较相同模块在不同设备名、compatible 与控制器状态下的绑定 |
| [观察驱动绑定后的按键事件](#冷插拔与按键读回) | 沿用 ARM64 客体文件，另需 Python 3 | 四组实测，区分模块别名和打包路径，比较两种键码的按下与松开 |
| [用 Buildroot 生成自己的系统](#buildroot-配置与依赖检查) | 构建工具、网络、较多磁盘和时间 | 默认配置通过依赖检查。[外部工具链路径](#用外部工具链构建-buildroot-镜像)已构建镜像，在 QEMU 登录、读回并关机 |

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

## QEMU 热插拔与 mdev 实验

想区分“没收到事件”和“收到事件却没有加载驱动”，先读[四组排障对照](../problems/linux-driver-no-dev-node.md#mdev-热插拔后没有-devvda)。不装 QEMU 也能核对记录。在知识库根目录执行以下命令。

```sh
python3 tools/qemu_virtio_lab.py --hotplug --replay tools/data/qemu-virtio-hotplug.txt
```

试着在副本里只删除一条 `EVENT`，其余观测都不变。即使最后有正确节点，下面的核对也应退出 1。缺了一次动作记录，无法证明规则做了什么。

```sh
copy=$(mktemp)
sed '/^EVENT .*modprobe=0$/d' tools/data/qemu-virtio-hotplug.txt > "$copy"
python3 tools/qemu_virtio_lab.py --hotplug --replay "$copy"
```

要亲自插拔虚拟盘，沿用[两次启动实验](#qemu-两次启动实验)解包的 x86-64 客体文件。提示时粘贴当时 `lab=` 后面的路径。下面在新目录保存串口输出，约需四次启动的时间，每组最多等待 90 秒。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --hotplug \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/hotplug.txt"
  cat "$out/hotplug.txt"
)
```

2026-12-24 在 QEMU 10.0.13、Debian Linux 6.12.107 和静态 BusyBox 1.37.0 上实测。客体从内存启动，禁用网络。主机用 QMP 在运行中接入 1 MiB 空白只读盘。客体实际运行 BusyBox mdev。没有启动 udev，也没有操作主机模块、物理磁盘或实板。

[实验代码](../../tools/qemu_virtio_lab.py)在客体内放入以下 `/etc/mdev.conf` 规则。只匹配本例 VirtIO 块设备的别名。`@` 表示添加时运行，`/action` 是实验脚本生成的处理程序。它记录 `ACTION`、总线实例、`MODALIAS` 和执行结果。加载时调用 `/bin/busybox modprobe "$MODALIAS"`。这行依赖客体里的脚本，不能单独复制到主机使用。

```text
$MODALIAS=virtio:d00000002.* 0:0 660 @/bin/sh /action
```

- 没有 `READY add`，先查 initramfs、模块解压、`depmod` 和 BusyBox 是否支持 `mdev -d`、配置文件与命令执行。
- 有 `READY add` 却没有 `ALIAS`，先查 QMP 报错、PCI 热插拔支持和 VirtIO 传输驱动。本例内核有 `CONFIG_HOTPLUG_PCI_ACPI=y`。
- 已有 `ALIAS`，根据[扫描和守护进程的区别](../problems/linux-driver-no-dev-node.md#mdev--s-和-mdev--d-如何处理热插拔)核对 `SCAN` 或 `EVENT`。`modprobe=0` 后仍要检查绑定和设备号。
- 停在拔盘阶段，区分[删除请求与删除完成](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html#command-QMP-qdev.device_del)。程序同时等客体确认设备与节点消失，以及 QMP 对首个设备发出 `DEVICE_DELETED`，再插第二个实例。离线核对只读取串口证据，无法独立核实主机的 QMP 通知。

## QEMU udev 权限实验

先预测两个结果。规则改对后，只重载就能读盘吗？用户加入目标组后，已经运行的应用会立刻得到权限吗？在知识库根目录执行下面的命令，只用 Python 核对[原始串口记录](../../tools/data/qemu-udev-access.txt)。若单独下载脚本，将[主程序](../../tools/qemu_virtio_lab.py)和[权限实验模块](../../tools/qemu_udev_access.py)放在同一目录，按记录文件的实际位置调整路径。再看[规则与进程对照表](../problems/linux-driver-no-dev-node.md#设备节点存在却打不开为什么-devvda-报-permission-denied)。

```sh
python3 tools/qemu_virtio_lab.py --udev --replay tools/data/qemu-udev-access.txt
```

反例保留最后一次读取成功的记录，只删除加组后旧进程的身份。下面应退出 1。缺少这行，无法证明加组前后比较的是同一进程。

```sh
copy=$(mktemp)
sed '/^APP retained /d' tools/data/qemu-udev-access.txt > "$copy"
python3 tools/qemu_virtio_lab.py --udev --replay "$copy"
```

### 实际运行权限实验

沿用[两次启动实验](#qemu-两次启动实验)的 x86-64 内核、模块和静态 BusyBox。主机另需可信的 Debian 13 amd64 系统工具。2026-12-24 实测 QEMU 10.0.13、Linux `6.12.107+deb13-cloud-amd64`、BusyBox 1.37.0、udev `257.13-1~deb13u1` 和 util-linux `2.41.5-0+deb13u1`。以下命令在知识库根目录执行，粘贴第一次实验的 `lab=` 后面的路径。

```sh
(
  set -eu
  for file in /usr/bin/udevadm /usr/bin/setpriv /usr/bin/ldd; do
    test -x "$file" || { echo "缺少 $file"; exit 1; }
  done
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --udev \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/access.txt"
  cat "$out/access.txt"
)
```

[权限实验实现](../../tools/qemu_udev_access.py)用 [ldd](https://man7.org/linux/man-pages/man1/ldd.1.html) 查找两份固定系统程序的依赖，将程序和库复制进临时 initramfs。不要对不可信程序运行 ldd。若本机缺少这些工具，先用记录核对模式。实验不会复制主机账号或规则，也不在主机加载模块、改组或触发设备事件。

客体禁用网络，从内存启动。唯一的 VirtIO 盘是临时生成的 1 MiB 只读盘，首字节为 `Q`。客体使用独立的教学规则和虚构账号，不带发行版默认规则。**不要把实验中的整盘权限规则装到实际系统。**

- `RULE` 记录 udev 数据库中的最后一次事件和节点属性。若停在这里，核对 systemd-udevd 是否启动、规则内容、实际事件与设备名。
- `APP` 与 `READ` 记录非 root 进程身份及真实读回。权限判断要同时看 PID、组列表、退出码和读到的字节。若报 `setpriv: unrecognized option`，核对调用的是 util-linux 的 `/usr/bin/setpriv`。本次 BusyBox 同名命令不支持 `--reuid`。
- `EXEC rc=126` 是预期反例，表示从受限路径调用工具失败。
- `VIEW` 记录访问进程看到的 `/dev` 挂载选项和设备属性。预期 `ro` 和 `parent` 都读出 `Q`，只有 `nodev` 被拒。对照[挂载选项与实际读回](../problems/linux-driver-no-dev-node.md#组和权限都对为什么-nodev-挂载仍报-permission-denied)，不要按固定的 PID 或命名空间编号判断。若没有 `VIEW`，检查客体内核是否启用挂载命名空间、静态 BusyBox 是否带 `unshare` 和 `mount`。

只有整组记录核对通过才算完成。这里在客体内用私有挂载命名空间隔离改动，未测实板、磁盘写入、systemd 服务沙箱或完整发行版的规则优先级。

## QEMU systemd 服务实验

一个服务显示 `active`，另一个明确允许读取虚拟盘。能由此判定它们读到了数据吗？先用 Python 核对[六组服务记录](../../tools/data/qemu-systemd-access.txt)，再看[属性与读回对照](../problems/linux-driver-no-dev-node.md#systemd-服务找不到设备终端却能看到)。下列命令都在知识库根目录执行。单独下载时把[主程序](../../tools/qemu_virtio_lab.py)和[服务实验模块](../../tools/qemu_systemd_access.py)放在一起，并按实际位置指定记录路径。

```sh
python3 tools/qemu_virtio_lab.py --systemd --replay tools/data/qemu-systemd-access.txt
```

反例保留 `ActiveState=active` 和 `Result=success`，只删掉 private 组的节点观察。预期退出码为 1，提示缺少 `NODE`。服务状态不能补齐路径证据。

```sh
copy=$(mktemp)
sed '/^NODE no-block-node$/d' tools/data/qemu-systemd-access.txt > "$copy"
python3 tools/qemu_virtio_lab.py --systemd --replay "$copy"
```

### 实际启动六组系统服务

2026-12-25 在 Debian 13 amd64 主机上实测。沿用[两次启动实验](#qemu-两次启动实验)的 QEMU 10.0.13、Linux `6.12.107+deb13-cloud-amd64`、静态 BusyBox 1.37.0 与虚拟盘模块。另用主机的 systemd `257.13-1~deb13u1`、libbpf1 `1:1.5.0-3` 和 libkmod2 `34.2-2`。脚本只对固定的可信系统文件运行 `ldd`，将其和依赖复制到临时 initramfs。缺少对应工具时可先用上面的离线核对。

输入第一次实验 `lab=` 后面的目录。脚本只在无网卡的客体中创建教学账号、装载模块、设置设备权限、运行服务和关机。主机不需要以 root 运行。虚拟盘是临时生成的 1 MiB 只读文件。不要把服务配置、节点授权或读盘命令套用到真实设备。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --systemd \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/service.txt"
  cat "$out/service.txt"
)
```

- 看 `OBS loaded` 和 `MANAGER`。核对设备号一致、PID 1 为 systemd、挂载了 cgroup2。此处由客体启动脚本固定属组和模式，未运行上一节的 udev 规则。精简客体启动时出现过 `Failed to find module 'autofs4'`，后续六组均执行完成。仓库记录摘取启动标记、设备观察及 `MANAGER` 到 `END systemd` 的串口原文，去除了回车和控制台初始化序列。
- 每个 `UNIT` 下先看 `systemctl show` 的结果，再看非 root 服务内部的 `APP`、`MOUNT`、`NODE` 和 `READ`。plain、allow 和 again 读到 `Q`，filtered 与 closed 打开被拒，private 找不到路径。若限制组也能读盘，核对客体的设备过滤支持、服务属性及实际设备号，保留失败记录。
- 离线核对只验证记录，实际启动才运行 systemd 和内核设备过滤。这里未验证完整发行版的服务依赖、实板外设、热插拔后的策略更新或磁盘写入。

## QEMU 重插实验

用同一块只读虚拟盘做两次独立启动。两组都让服务打开设备，随后拔盘。release 组在重插前关闭旧描述符，hold 组保留它。先猜哪一组可以沿用旧路径，再看[重插后的排查步骤](../problems/linux-driver-no-dev-node.md#设备重插后服务读不到数据)。

在仓库根目录只用 Python 核对[两组重插记录](../../tools/data/qemu-systemd-replug.txt)。若单独下载，将[主程序](../../tools/qemu_virtio_lab.py)与[服务模块](../../tools/qemu_systemd_access.py)放在同一目录，按实际位置调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --replug --replay tools/data/qemu-systemd-replug.txt
```

反例只删除旧描述符的偏移记录，保留读取命令退出码和字节数。此时不能排除之前已读到末尾，核对应提示缺少 `OFFSET` 并以 1 退出。

```sh
copy=$(mktemp)
sed '/^OFFSET /d' tools/data/qemu-systemd-replug.txt > "$copy"
python3 tools/qemu_virtio_lab.py --replug --replay "$copy"
```

### 实际拔盘并重新接入

沿用[六组系统服务](#实际启动六组系统服务)的主机工具和[两次启动实验](#qemu-两次启动实验)的客体文件。2026-12-25 实测 QEMU 10.0.13、Debian Linux `6.12.107+deb13-cloud-amd64`、静态 BusyBox 1.37.0 和 systemd `257.13-1~deb13u1`。输入第一次实验的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --replug \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/replug.txt"
  cat "$out/replug.txt"
)
```

1. 每组开机时已接入临时生成的 1 MiB 只读盘。客体核对教学序列号、块节点和 sysfs 设备号，再设置组权限与别名。`reader` 和 `scoped` 两个非 root 服务都应先读到一个字节 `51`（十六进制，即 `Q`）。
2. 主机收到 `READY remove` 才通知 QEMU 移除设备。等 QMP 报告原设备删除、客体确认节点和 sysfs 路径都已消失且两个服务报告 `GAP` 后，才用同一后端与序列号接回虚拟盘。卡在这里时先看最后一个标记，不能用固定延时替代移除证据。
3. 比较 `DISK`、`UNIT` 和 `READ`。release 组原服务可读。hold 组旧描述符读出 0 字节，旧路径消失，别名只在普通组读回成功。两组都按原配置重启客体内的 `scoped` 做对照，要求新 PID 实际读出 `51`。两组都出现 `END systemd` 且校验通过才算完成。

仓库记录保留两次启动标记、初始设备观察和 `MANAGER` 至 `END systemd` 的串口输出，省略控制台初始化、自动挂载模块提示与关机行。服务在各阶段分别记录结果，控制进程按固定次序打印，不能据此推断两项服务的调度先后。核对失败时保存完整串口输出，按同一内核和工具版本复查。

该实验只在无网卡、从内存启动的客体内改设备权限、重建别名和重启服务，未运行发行版 udev 规则。不要用真实系统盘或业务盘复现拔盘。离线回放不启动虚拟机，以上观测不覆盖实板、写入或带挂载文件系统的设备。

## QEMU 服务自动启停实验

设备已经出现，服务何时启动？设备移除后，哪个服务还在？本次让 udev 和 systemd 根据设备事件管理服务。全程不手工启动或重启这三项服务。先看[自动启停记录](../../tools/data/qemu-systemd-lifecycle.txt)，用 [PID 和两次读回](../problems/linux-driver-no-dev-node.md#拔掉设备后服务还在运行重插后服务没有重新启动)检验判断。

在仓库根目录只用 Python 核对。单独下载时，把[主程序](../../tools/qemu_virtio_lab.py)、[服务模块](../../tools/qemu_systemd_access.py)和[启停模块](../../tools/qemu_systemd_lifecycle.py)放在同一目录，并调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --lifecycle --replay tools/data/qemu-systemd-lifecycle.txt
```

反例只删掉第二次启动的应用读回，保留 `active`、新 PID 和计数。预期退出码为 1，提示缺少对应的 `APP bound` 记录。

```sh
copy=$(mktemp)
sed '/^APP bound .* seq=2 /d' tools/data/qemu-systemd-lifecycle.txt > "$copy"
python3 tools/qemu_virtio_lab.py --lifecycle --replay "$copy"
```

### 用设备事件启动服务并验证第二次读回

沿用[六组系统服务](#实际启动六组系统服务)的主机工具和[两次启动实验](#qemu-两次启动实验)的客体文件，另需主机的 `/usr/bin/udevadm`。2026-12-25 实测 QEMU 10.0.13、Debian Linux `6.12.107+deb13-cloud-amd64`、systemd `257.13-1~deb13u1` 和 udev 257。输入第一次实验的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --lifecycle \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/lifecycle.txt"
  cat "$out/lifecycle.txt"
)
```

1. 客体从内存启动，先加载模块并确认 udev 守护进程响应，再由主机通过 QMP 接入只读虚拟盘。看 `EVENT gate1` 和 `STATE gate1`。已有设备号，规则也列出了服务名，为什么还没有服务进程？
2. 客体用标志文件模拟就绪并触发 `change`。看 `live1` 的 `PRIMARY` 和各项 `UNIT`。再看 `late` 阶段追加的服务。原来两项服务的 PID 应保持不变。
3. 主机发出移除请求，等 QMP 确认设备删除，客体确认节点和 sysfs 路径消失、两项绑定服务都已停止后才接回。比较 `removed`、`gate2` 和 `live2`。第二次未请求 late，只有 bound 启动了新进程。
4. 用最后四条 `APP` 对照进程号、磁盘序号和字节 `Q`。`runs` 是服务已写下的读回记录行数。三个服务都只在启动时读一次，控制程序按服务汇总输出，行序不代表调度先后。缺少读回时保留完整串口日志，先查最后一个完成的阶段。

回放不启动虚拟机。仓库记录摘取启动标记、内核版本和 `MANAGER` 至 `END systemd` 的串口原文。实际启动仅在无网卡的客体内应用教学规则，未测实板就绪信号、常驻程序自动重连或多盘并发。不要在主机或业务设备上重放事件或拔盘。

## QEMU 并发实验

两个节点都出现了，为什么等整个 udev 队列会超时，其中一块盘却已经能读？先比较[并发串口记录](../../tools/data/qemu-udev-parallel.txt)里两组 `APP one` 后的读数，再查[每个等待命令的条件](../problems/linux-driver-no-dev-node.md#udevadm-wait-和-udevadm-settle-分别等什么)。

从仓库根目录用 Python 回放。单独下载时将[主程序](../../tools/qemu_virtio_lab.py)、[udev 模块](../../tools/qemu_udev_access.py)和[并发模块](../../tools/qemu_udev_parallel.py)放在一起，调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --parallel --replay tools/data/qemu-udev-parallel.txt
```

反例保留两块盘最后的正确结果，只删去 `later` 组部分就绪时 B 的成功读回。回放应以 1 退出，指出缺少 `READ vdb rc=0 data=B3`。

```sh
copy=$(mktemp)
sed '/^RUN parallel=later$/,/^SETTLE both /{ /^READ vdb rc=0 data=B3$/d; }' tools/data/qemu-udev-parallel.txt > "$copy"
python3 tools/qemu_virtio_lab.py --parallel --replay "$copy"
```

### 对调两个 add 事件的完成顺序

沿用 [udev 权限实验](#实际运行权限实验)的主机工具及 x86-64 客体。实测 QEMU 10.0.13、Linux `6.12.107+deb13-cloud-amd64`、udev 257.13 和 setpriv 2.41.5。输入第一次实验打印的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --parallel \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/parallel.txt"
  cat "$out/parallel.txt"
)
```

1. 主机收到 `READY pair` 后连续发出两条 QMP 接入请求，中间不等待首盘初始化。客体在两个规则进程都记录了各自的事件序号后才允许其中一个继续。两行 `PENDING` 按盘名打印，先后关系要看序号。
2. `earlier` 先放行序号小的事件，`later` 先放行序号大的事件。`DONE` 表示指定节点通过默认初始化检查，并从 udev 数据库读回了规则保存的序号。此时全队列等待应超时，只有该盘能以 UID 1100、附加组 1900 读出正确的两个字节。
3. 放行另一个事件后，再等两个目标及队列。确认两组最终都按各自的标识读到 A3 和 B3。主机核对完整过程后才返回 0。

这是临时客体内的受控延迟。不要把等待脚本装到主机或产品规则中。[udev 的 PROGRAM](https://github.com/systemd/systemd/blob/v257.13/man/udev.xml#L342-L350) 只适合很短的前台任务。实验要求两个事件确实重叠，若已见 `NODES rc=0` 却等不到两条 `PENDING`，先检查客体的规则匹配和可用工作进程。

## QEMU 等待设备实验

一个程序要同时读两块盘。第二块盘迟到了几秒，程序还会启动吗？先在[等待设备串口记录](../../tools/data/qemu-systemd-wait.txt)里找 `STAGE arrived`，只看 `MANUAL` 之前的结果，再对照[两种超时的判据](../problems/linux-driver-no-dev-node.md#jobtimeoutsec-和-timeoutstartsec-分别从何时计时)。

在仓库根目录用 Python 回放。单独下载时把[主程序](../../tools/qemu_virtio_lab.py)、[服务公共模块](../../tools/qemu_systemd_access.py)和[等待实验模块](../../tools/qemu_systemd_wait.py)放在一起，调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --wait --replay tools/data/qemu-systemd-wait.txt
```

反例只从副本删除设备作业超时的警告。两项服务最后仍有正确读数，但无法确认原来为什么没有启动。回放应以 1 退出，提示 `late` 组缺少 `Job dev-vdb.device/start timed out.`。

```sh
copy=$(mktemp)
sed '/^dev-vdb\.device: Job dev-vdb\.device\/start timed out\.$/d' tools/data/qemu-systemd-wait.txt > "$copy"
python3 tools/qemu_virtio_lab.py --wait --replay "$copy"
```

### 对照设备晚到和程序启动超时

沿用[服务自动启停实验](#qemu-服务自动启停实验)的主机工具和[两次启动实验](#qemu-两次启动实验)的 x86-64 客体文件。实测 QEMU 10.0.13、Linux `6.12.107+deb13-cloud-amd64`、systemd `257.13-1~deb13u1` 和 udev 257。输入第一次实验的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --wait \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/wait.txt"
  cat "$out/wait.txt"
)
```

每组独立启动。A 请求 `only-a` 和 `either` 两个一次性服务，B 只请求 `either`。两个服务都以 UID 1100 读取两块只读虚拟盘。设备作业限时 8 秒，服务自身启动限时 1 秒。先核对 `queued` 与 `waiting`，隔了超过一秒，三个作业的编号应各自保持不变，应用还没执行。

1. `in-time` 在设备作业结束前接入 B。两个服务都应自动读到 A3、B3。
2. `late` 等设备作业超时并确认等待作业消失后才接入 B。此时只有 `either` 自动读到两块盘。客体控制脚本再执行 `systemctl start only-a.service`，核对首次读回。
3. `slow-app` 按时接入 B，让 `only-a` 在记录 PID 后延迟 15 秒。确认服务启动超时，解除延迟再显式启动，要求新进程读回成功。

后两组还要核对 `either` 的执行记录没有增加。脚本以 0 退出表示三组判据均满足，其中包括预期的超时。没有实板时延数据，不能把 8 秒当作产品推荐值。

**若超时出现在别的组**，先保存 `wait.txt`，按 `RUN wait=` 分组看第一条警告。一次与其他任务并跑的实测中，`slow-app` 组在 `READY second` 之前就出现了设备作业超时，随后连 `either` 也启动超时。此时第二块盘还没收到接入请求就已错过期限，无法用这组结果说明程序延迟的影响。先在主机空闲时单独重跑，若仍失败，核查两次采样的 `uptime`、作业号和 B 的就绪记录。主机等待单次 QEMU 退出的 90 秒上限与客体的两项期限相互独立。

## QEMU 采样实验

让一个服务读两块盘，写出一条结果。只读完第一块就拔掉另一块，服务会停，读者还能读到什么？先在[采样串口记录](../../tools/data/qemu-systemd-sample.txt)中比较 `VIEW paused`、`VIEW stopped` 和 `VIEW completed`，再对照[按轮次判读的表格](../problems/linux-driver-no-dev-node.md#采样途中拔盘服务停止后还留下半条数据)。

在仓库根目录回放。单独下载时，把[主程序](../../tools/qemu_virtio_lab.py)、[系统服务公共模块](../../tools/qemu_systemd_access.py)和[采样模块](../../tools/qemu_systemd_sample.py)放在一起，调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --sample --replay tools/data/qemu-systemd-sample.txt
```

反例保留最终的 `3:BC`，只删去恢复后重新读 B 的证据。脚本应以 1 退出，指出缺少第 3 轮对 `vdb` 的读取。换盘前后 B 的字节相同，单看最终值无法分辨是哪一次读取。

```sh
copy=$(mktemp)
sed '/^READ round=3 .* disk=vdb /d' tools/data/qemu-systemd-sample.txt > "$copy"
python3 tools/qemu_virtio_lab.py --sample --replay "$copy"
```

### 在两次读取之间拔盘

沿用[服务自动启停实验](#qemu-服务自动启停实验)的主机工具和[两次启动实验](#qemu-两次启动实验)的客体文件。2027-01-01 实测 x86-64 QEMU 10.0.13、Debian Linux `6.12.107+deb13-cloud-amd64`、BusyBox 1.37.0、systemd `257.13-1~deb13u1` 和 udev 257。输入第一次实验的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --sample \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/sample.txt"
  cat "$out/sample.txt"
)
```

脚本在一个客体内用 QMP 接入只读虚拟盘，采样结果写到客体的 `/run/log`。无需操作主机上的盘或服务。按这三步检查输出，进程号和磁盘序号以当次记录为准。

1. 让 A、B 都就绪。第 1 轮先 B 后 A，直接写入和整条替换都得到 `1:BA`。
2. 第 2 轮读完 B 后故意暂停。看到 `READY remove` 才移除 A。检查进程停止、临时文件被丢弃。此时两个公开路径分别留下半条记录和一条旧记录。
3. 确认移除完成后才接入 C。第 3 轮新进程重新读 B 和 C。结果文件被替换后，分别从新打开的路径和[一直保留的描述符](../problems/linux-driver-no-dev-node.md#文件已替换为什么仍读到旧样本)读取。前者应为 `3:BC`，后者仍为 `1:BA`。

## QEMU 会话实验

[上个实验](#qemu-采样实验)换盘后继续第 3 轮。这次让两块盘一直在位，只重启服务，轮次从 1 重新计数。打开[会话串口记录](../../tools/data/qemu-systemd-session.txt)，先遮住 `DECISION` 行，比较 `CHECK restarted` 和 `CHECK renewed` 的 `want` 与 `got`。两次的轮次和数据完全相同，哪条能用？对照[判读表](../problems/linux-driver-no-dev-node.md#采集进程重启后读到旧样本)检查。

在仓库根目录回放，不启动虚拟机。单独下载时，将[主程序](../../tools/qemu_virtio_lab.py)、[系统服务公共模块](../../tools/qemu_systemd_access.py)和[会话模块](../../tools/qemu_systemd_session.py)放在同一目录，调整脚本和记录路径。

```sh
python3 tools/qemu_virtio_lab.py --session --replay tools/data/qemu-systemd-session.txt
```

反例只从副本删去重载辅助进程的记录。主进程和所有采样结果都还在，但无法确认重载命令拿到了哪个调用标识。预计退出码为 1，提示缺少 `RELOAD`。

```sh
(
  set -eu
  copy=$(mktemp)
  trap 'rm -f "$copy"' EXIT
  sed '/^RELOAD pid=/d' tools/data/qemu-systemd-session.txt > "$copy"
  python3 tools/qemu_virtio_lab.py --session --replay "$copy"
)
```

### 固定两块盘，对照服务重启和重载

沿用[两次启动实验](#qemu-两次启动实验)的客体文件和[服务自动启停实验](#qemu-服务自动启停实验)的主机工具。2027-01-01 实测 x86-64 QEMU 10.0.13、Debian Linux `6.12.107+deb13-cloud-amd64`、BusyBox 1.37.0、systemd `257.13-1~deb13u1` 和 udev 257。输入准备客体文件时的 `lab=` 目录。以下操作只在客体中控制服务。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --session \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/session.txt"
  cat "$out/session.txt"
)
```

1. **重启前后**。两次 `DISK` 快照中的序列号、磁盘序号应逐盘相同。每次启动都核对 `UNIT` 与 `APP` 的进程号和调用标识。重启后两者都变了，服务状态仍显示 `active`。取新进程第一次读取前的旧文件，再对副本清空会话字段，依次应看到 `old-session` 和 `missing-session`。
2. **两次重载**。先确认新进程以 UID 1100 重新读到 `A3`、`B3`。再比较 `UNIT daemon-reload` 和 `UNIT reload` 之后的标记，只有后者产生辅助进程记录。核对[两种重载的区别](../problems/linux-driver-no-dev-node.md#systemctl-reload-和-restart-有何区别)。
3. **第 2 轮**。同一会话的第 1 轮仍应报 `old-round`。随后必须出现两行第 2 轮的 `READ` 和 `completed` 的接受记录。
4. **更换子进程**。服务继续运行，第 3、4 轮各启动一个子进程。两行 `WORKER` 的父进程和调用标识相同，子进程号不同。第 4 轮读盘前查[为什么局部计数会误收](../problems/linux-driver-no-dev-node.md#主进程没重启子进程重启后序号重复)。用主进程的请求号应先拒用第 3 轮结果，等第 4 轮读完且子进程成功退出才接受。

示例只保留串口中的实验标记，进程号、调用标识和磁盘序号以当次输出为准。

这里的子进程依次退出。若同一会话内允许两个请求并行，改做 [Linux 主机的发布顺序实验](../problems/linux-driver-no-dev-node.md#并行采样时旧数据覆盖新数据)，观察请求 10 先完成时能否挡住迟到的 9。该实验使用合成读数，不启动虚拟机。

## QEMU 双盘实验

两块虚拟盘向同一个服务发出启动请求，拔掉第一块后，第二块还能读吗？先用 Python 核对[双盘串口记录](../../tools/data/qemu-systemd-multi.txt)，再看[固定服务和模板实例的对照](../problems/linux-driver-no-dev-node.md#插入第二个设备只启动一个服务)。在仓库根目录执行。单独下载时把[主程序](../../tools/qemu_virtio_lab.py)、[服务模块](../../tools/qemu_systemd_access.py)和[双盘模块](../../tools/qemu_systemd_multi.py)放在一起，调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --multi --replay tools/data/qemu-systemd-multi.txt
```

反例只删掉移除 A 后、接入 C 前 B 的读回，保留 B 的活动状态、进程号和换盘后的成功记录。此时脚本应以 1 退出，提示缺少 `APP B reader@vdb`。

```sh
copy=$(mktemp)
sed '/^APP B reader@vdb /d' tools/data/qemu-systemd-multi.txt > "$copy"
python3 tools/qemu_virtio_lab.py --multi --replay "$copy"
```

### 让两块盘同时在线，再替换其中一块

沿用[服务自动启停实验](#qemu-服务自动启停实验)的主机依赖和[两次启动实验](#qemu-两次启动实验)的客体文件。2026-12-25 实测 QEMU 10.0.13、Debian Linux `6.12.107+deb13-cloud-amd64`、systemd `257.13-1~deb13u1` 和 udev 257。输入第一次实验的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --multi \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/multi.txt"
  cat "$out/multi.txt"
)
```

主机用 QMP 依次接入三块临时的 1 MiB 只读虚拟盘，最多两块同时在位。每块盘有不同的教学序列号和首字节。客体控制程序每次发出新采样请求，非 root 读盘服务重新打开节点、读一个字节并写下进程号和磁盘序号。用 `APP` 行的阶段标记对照。

| 阶段 | 先确认的事件 | 应看到的读回 |
| --- | --- | --- |
| A | A 挂到 `vda` | 共用服务和 A 实例都读到 A |
| AB | B 挂到 `vdb`，A 仍在 | 共用服务仍读 A，两个实例分别读 A、B |
| B | A 的节点和 sysfs 路径消失，绑定 A 的两项服务已停止 | B 原进程再次读到 B |
| CB | QMP 已确认 A 删除，换入 C | 共用服务和 `vda` 实例换了进程，读到 C。B 原进程仍读到 B |

`REQUEST` 取自 udev 数据库，`PRIMARY` 取自主设备单元，`PATH` 由只查询 sysfs 的短任务写出，可以[比较三个实例参数](../problems/linux-driver-no-dev-node.md#模板里的-i-和-i-能直接当路径吗)。`UNIT` 中 `ordered=1` 表示 `After` 列表包含绑定的设备单元。每个阶段按控制程序请求顺序输出，不据此判断并发调度顺序。失败时保留完整串口日志，核对最后一项完成的操作。

回放只检查记录。仓库摘录保留启动标记、内核版本和 `MANAGER` 至 `END systemd` 的串口输出。实际运行仅在无网卡的客体内插拔虚拟盘，未验证实板、挂载文件系统、并发写入或同时到达的插入事件。不要拔出业务盘做实验。

## QEMU 设备身份实验

先预测交换两块盘的接入顺序后，哪块盘应该得到 6，哪块应该得到 15。对照[身份实验记录](../../tools/data/qemu-disk-identity.txt)中的 `ab` 和 `ba`，看[为什么只验总和会漏掉错配](../problems/linux-driver-no-dev-node.md#交换接入顺序后读错配置)。

在仓库根目录用 Python 回放，无需启动 QEMU。单独下载时将[主程序](../../tools/qemu_virtio_lab.py)、[udev 模块](../../tools/qemu_udev_access.py)和[身份实验模块](../../tools/qemu_disk_identity.py)放在一起，调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --identity --replay tools/data/qemu-disk-identity.txt
```

只删除反序接入时第一块盘的配置记录，保留应用成功退出和所有原始读数。预期回放以 1 退出，指出 `ba` 组缺少 `APPLY vda`。

```sh
copy=$(mktemp)
sed '/^APPLY vda profile=LAB-B /d' tools/data/qemu-disk-identity.txt > "$copy"
python3 tools/qemu_virtio_lab.py --identity --replay "$copy"
```

### 交换两块盘的接入顺序，验证配置选择

准备[两次启动实验](#qemu-两次启动实验)的客体文件和 [udev 权限实验](#实际运行权限实验)的主机工具。2026-12-25 实测 QEMU 10.0.13、Debian Linux `6.12.107+deb13-cloud-amd64`、udev 257、util-linux setpriv 2.41.5。输入第一次实验的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --identity \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/identity.txt"
  cat "$out/identity.txt"
)
```

1. 主机生成两份 1 MiB 只读镜像，前两个字节分别为 `A3` 和 `B3`。前两组只改变接入顺序。每组单独启动，客体加载驱动并启动 udev。主机用 QMP 接入第一块盘，客体用 [udevadm wait](https://www.freedesktop.org/software/systemd/man/257/udevadm.html#--initialized=BOOL) 等待其初始化后才请求接入第二块。
2. 对照 `DISK`、`CONTROL` 和 `APPLY`。客体以 UID 1100 读两个节点，同一份输入先按节点顺序算一遍，再核对整组身份后选配置。正序和反序都应得到 A 为 6、B 为 15，应用退出码为 0。
3. 在 `duplicate`、`missing`、`unknown` 和 `swapped` 组，主机只改序列号。`property` 和 `noalias` 组改用正确序列号，分别在客体内追加一条改写属性或移除别名的规则。六组均须有[对应拒用原因](../problems/linux-driver-no-dev-node.md#设备序列号为空还是-id_serial-被规则改写了)、应用退出码 2，且不能出现 `APPLY`。脚本核对完八组才以 0 退出。

仓库摘录保留启动标记、内核及工具版本、就绪信号、应用观察和退出结果。实际实验在无网卡的临时客体中运行精简规则，未测实板、同时到达的事件或检查与读取之间换盘。不要在主机安装实验规则或对业务盘重放事件。

## QEMU 换盘实验

延续上面的增益例子，把 A 换成 B。先遮住[换盘串口记录](../../tools/data/qemu-fdseq.txt)的最后几行，猜猜哪一组的设备号和序号都没变，却读不到两个字节。对照[两种拒用原因](../problems/linux-driver-no-dev-node.md#核对身份后换盘设备号没变却读错盘)检查答案。

从仓库根目录回放只需 Python 3。单独下载时，把[主程序](../../tools/qemu_virtio_lab.py)和[换盘模块](../../tools/qemu_fdseq.py)放在一起，调整记录路径。

```sh
python3 tools/qemu_virtio_lab.py --fdseq --replay tools/data/qemu-fdseq.txt
```

只从副本删去旧描述符返回零字节的记录，保留拒用原因和 B 的正确结果。回放应以 1 退出，指出 `after-open` 组缺少 `READ offset=0 bytes=0`。

```sh
copy=$(mktemp)
sed '/^READ offset=0 bytes=0$/d' tools/data/qemu-fdseq.txt > "$copy"
python3 tools/qemu_virtio_lab.py --fdseq --replay "$copy"
```

### 在打开节点前后分别换盘

准备[两次启动实验](#qemu-两次启动实验)的 x86-64 主机工具和客体文件。另需主机 GCC、支持 `BLKGETDISKSEQ` 的 Linux 用户态头文件和静态 libc，单独下载时把 [C 源码](../../tools/qemu_fdseq.c)也放在主程序旁。实测 GCC 14.2.0、QEMU 10.0.13 和 Debian Linux `6.12.107+deb13-cloud-amd64`。输入首次实验打印的 `lab=` 目录。

```sh
(
  set -eu
  printf 'x86-64 实验目录：'
  IFS= read -r lab
  ver=6.12.107+deb13-cloud-amd64
  out=$(mktemp -d)
  echo "out=$out"
  python3 tools/qemu_virtio_lab.py --fdseq \
    --kernel "$lab/guest/boot/vmlinuz-$ver" \
    --module "$lab/guest/usr/lib/modules/$ver/kernel/drivers/block/virtio_blk.ko.xz" \
    --busybox "$lab/guest/usr/bin/busybox" > "$out/fdseq.txt"
  cat "$out/fdseq.txt"
)
```

主机在临时目录静态编译程序，准备两份只读虚拟盘。客体以 root 挂载 devtmpfs，PID 1 将只读描述符 3 复制到程序的标准输入，程序不按路径重开。每组都先读 A3 得到 6。主机收到移除请求后用 QMP 拔掉 A，等客体确认节点和 sysfs 设备消失、QEMU 报告删除完成，再接入 B。

- `before-open` 先关闭原描述符，换盘后按原路径打开。故意忽略序号和标记的 `CONTROL` 算出 6。对同一个打开对象再执行检查，应在读取之前拒用旧配置。
- `after-open` 保留原描述符。检查序号通过，随后读到 0 字节。若只核对序号，会漏掉这次失败。
- 两组都应有 `RESULT rc=2`，随后打开 B 并得到 15。主机核对两组后才以 0 退出。实测范围限于上述内核下的受控换盘，未覆盖实板、并发写入或服务权限。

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
  libncurses-dev curl qemu-system-x86 ipxe-qemu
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

这里的[内核配置输入](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/x86_64/linux.config)指定 `CONFIG_VIRTIO_BLK=y`。本次外部工具链构建的最终 `.config` 也保留了该值，块驱动随内核启动，挂载根盘前无需从 initramfs 加载该模块。

### 编译并检查镜像

下列两条构建路径任选一条。保留默认配置时，在源码根目录执行以下命令。默认路径包含编译工具链和主机 QEMU，本次只验证到配置与依赖检查。需要从头跟做本次实验，直接转到[外部工具链路径](#用外部工具链构建-buildroot-镜像)。

```sh
make
ls -lh output/images/
grep -E '^CONFIG_(VIRTIO_PCI|VIRTIO_BLK|SERIAL_8250_CONSOLE|DEVTMPFS|EXT4_FS)=' output/build/linux-6.1.44/.config
```

默认路径下的输出目录是 `output`。构建成功后应在 `output/images/` 看到本次生成的 `bzImage`、`rootfs.ext2` 和 `start-qemu.sh`。

### 用外部工具链构建 Buildroot 镜像

这条路线由 Buildroot 编译 Linux 6.1.44、BusyBox 1.36.1 并生成根文件系统。与上方默认配置有三处区别。

- 使用 [Bootlin x86-64 musl stable 2023.11-1](https://toolchains.bootlin.com/downloads/releases/toolchains/x86-64/tarballs/) 预编译工具链。默认是自行构建的 glibc 工具链，两个环境的动态程序不能直接混用。
- 关闭 host-qemu 的编译，改用已安装的 `qemu-system-x86_64`。
- 包内编译并行度设为 3。按主机资源调整。换工具链时使用独立的 `O=` 目录，避免旧的库和编译结果混入。

本次构建结束后，输出目录占约 2.9 GiB，下载缓存约 323 MiB。编译中还需预留临时空间。请确认 `mktemp -d` 所在分区空间充足、允许执行程序，且路径没有空格。

在 Buildroot 2024.02.11 源码根目录运行。示例先校验[内核源码包](https://www.kernel.org/pub/linux/kernel/v6.x/sha256sums.asc)，工具链散列来自[此版 Buildroot 的清单](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/toolchain/toolchain-external/toolchain-external-bootlin/toolchain-external-bootlin.hash)。首次构建还需要下载其他源码。本次在 Debian 13 上预先缓存了部分源码包，工具链、BusyBox 和主机构建工具由 Buildroot 按各自的散列清单核对。

```sh
(
  set -eu
  lab=$(mktemp -d)
  out="$lab/out"
  echo "out=$out"
  export BR2_DL_DIR="$lab/dl"
  mkdir -p "$BR2_DL_DIR/linux"
  (
    cd "$BR2_DL_DIR/linux"
    curl -fLsS https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.1.44.tar.xz -o linux-6.1.44.tar.xz
    echo '2e51d41fe11d082ae167cee05772bb07ca7f19448d2b46772d8ca2db7673a1a5  linux-6.1.44.tar.xz' | sha256sum -c -
  )
  make O="$out" qemu_x86_64_defconfig
  utils/config --file "$out/.config" \
    -d BR2_TOOLCHAIN_BUILDROOT -e BR2_TOOLCHAIN_EXTERNAL \
    -e BR2_TOOLCHAIN_EXTERNAL_BOOTLIN \
    -e BR2_TOOLCHAIN_EXTERNAL_BOOTLIN_X86_64_MUSL_STABLE \
    -d BR2_PACKAGE_HOST_QEMU -d BR2_PACKAGE_HOST_QEMU_SYSTEM_MODE \
    --set-val BR2_JLEVEL 3
  make O="$out" olddefconfig
  grep -x 'BR2_TOOLCHAIN_EXTERNAL_BOOTLIN_X86_64_MUSL_STABLE=y' "$out/.config"
  make O="$out"
  test -s "$out/images/bzImage"
  test -s "$out/images/rootfs.ext2"
  test -x "$out/images/start-qemu.sh"
  grep -E '^CONFIG_(VIRTIO_PCI|VIRTIO_BLK|SERIAL_8250_CONSOLE|DEVTMPFS|EXT4_FS)=' "$out/build/linux-6.1.44/.config"
  grep -E '^[^#].*/sbin/getty' "$out/target/etc/inittab"
)
```

圆括号内的变量不会留在当前终端。记下 `out=` 后面的绝对路径。若编译中断，先确认原 make 和编译进程已退出。在源码根目录用 `IFS= read -r out` 读入原路径，确认 `"$out/.config"` 是原文件后，再运行 `make O="$out" BR2_DL_DIR="$out/../dl"`。这次内核编译就从原目录续编，没有更改配置。若只有启动脚本缺失，先查[后处理参数](#buildroot-找不到-start-qemush-怎么排查)。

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

固定版本的[原始命令](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/x86_64/readme.txt)使用图形窗口和串口，说明中将登录提示放在图形窗口。若只有终端，可以给生成的[启动脚本](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/start-qemu.sh.in)传入 `--serial-only`。只在隔离的教学环境运行。默认脚本启用了用户网络，`-snapshot` 让临时磁盘写入在退出后丢弃。

使用外部工具链路径时，在下方提示中粘贴构建时输出的 `out=` 后面的路径。`--use-system-qemu` 选取主机 PATH 里的 QEMU。`--` 后才是传给模拟器的选项。这里假设系统 QEMU 能找到固件。本次在工作目录内解包 QEMU，另用 `-L` 和 `-bios` 指向对应的固件目录和 BIOS 文件。

```sh
(
  set -eu
  printf 'Buildroot 输出目录：'
  IFS= read -r out
  test -x "$out/images/start-qemu.sh"
  "$out/images/start-qemu.sh" --use-system-qemu --serial-only -- -snapshot
)
```

若已走完默认构建路径，可从源码根目录执行 `output/images/start-qemu.sh --serial-only -- -snapshot`，优先使用输出目录里的 QEMU。

| 卡在哪里 | 最先核查的证据 |
| --- | --- |
| QEMU 报 `failed to find romfile "efi-virtio.rom"` | 先查主机上的网卡固件和 QEMU 固件搜索目录。Debian 13 本地解包实验中，把 `ipxe-qemu` 的同名文件放入 `-L` 指定的目录后模拟器才通过设备初始化。此时 Linux 还没启动。 |
| 终端出现 `cannot use stdio by multiple character devices` | 使用 `--serial-only` 时不要再加 `-serial stdio`，避免默认监视器和显式串口争用标准输入输出。QEMU 10.0.13 已复现。 |
| 有内核输出，停在 `Waiting for root device` | [对照有盘与无盘两种情况](#接了盘为什么也会等待根设备)，核对接入方式、`root=` 和 `[vda]`。无 initramfs 时，根盘所需驱动须在挂载根文件系统前可用。仅把模块放进尚未挂载的根盘无法加载它。 |
| 已有 `[vda]` 但报 `VFS: Unable to mount root fs` | [对比根盘与分区](#根盘与分区为什么有设备号却挂载失败)，再核对镜像格式和内核文件系统支持。 |
| 看到内核启动，始终没有登录提示 | [比较启动脚本、getty 和控制台](#buildroot-有内核日志却没有登录提示怎么排查)。只有内核输出不能证明登录服务已运行。 |

看到 `buildroot login:` 后按当前配置登录。本次全新实验镜像输入 `root` 回车即进入 shell，没有设置口令，切勿暴露在外部网络中。以下命令在 **QEMU 客体** 内执行。

```sh
uname -r
cat /etc/os-release
cat /proc/cmdline
cat /proc/consoles
grep getty /etc/inittab
cat /proc/partitions
ls -l /dev/vda*
cat /sys/class/block/vda/dev
grep " / " /proc/mounts
```

本次用外部工具链生成的 `rootfs.ext2` 为 60 MiB。用 QEMU 10.0.13 启动两次，一次运行生成的脚本，一次直接指定同一对镜像并禁用网卡。两次登录后都读到 Linux `6.1.44` 和 `Buildroot 2024.02.11`。两次 `/proc/partitions` 都只有 `vda`，设备号为 `254:0`。设备号随系统而变，应在同一次启动内比较。

- 为什么看到 `EXT4-fs` 却挂载了 ext2？最终内核开启了 `CONFIG_EXT4_FS=y` 和 [CONFIG_EXT4_USE_FOR_EXT2=y](https://github.com/gregkh/linux/blob/v6.1.44/fs/ext4/Kconfig#L62-L71)。日志明确写着 `mounting ext2 file system using the ext4 subsystem`。
- 为什么启动时 `readonly`，登录后却是 `/dev/root / ext2 rw,relatime 0 0`？先由内核挂载，随后 BusyBox init 按 `/etc/inittab` 执行 `mount -o remount,rw /`。两条记录对应不同时间。

在客体内用 `poweroff` 正常关机。两次都见到 `reboot: Power down`，主机侧进程退出码为 0。使用快照前后，两份镜像的 SHA-256 均未变化。若仍需强制退出 `-nographic`，依次按 Ctrl+a、x。保存主机和工具版本、Buildroot 提交、配置、命令退出码、构建与启动日志和客体读回结果。虚拟机检查无法代替真实板级驱动与电气验证。

### 接了盘为什么也会等待根设备

`Waiting for root device /dev/vda...` 只说明当时还在等根设备。先看后面有没有挂载成功的记录。若启动停在这里，客体还没运行普通用户空间里的设备管理服务，改 udev 规则解决不了这个阶段的问题。

用[前面的 x86-64 Debian 内核](#qemu-两次启动实验)再做两次启动。这次不传 initramfs，也就没有早期的 `/init` 来加载 `virtio_blk.ko`。客体内核 `6.12.107+deb13-cloud-amd64` 把 VirtIO PCI 传输编进了内核，块驱动却是模块。

| QEMU 10.0.13 实测 | PCI 日志中的 `[1af4:1001]` | 内核等待 `/dev/vda` |
| --- | --- | --- |
| 不接盘 | 未观察到 | 是 |
| 接一块只读 VirtIO 空盘 | 出现 | 是 |

在[启动摘录前两组](../../tools/data/qemu-root-boot.txt)中，`RUN` 是主机标记，方括号开头的行来自客体。第二组已经枚举到这次配置的 VirtIO 块设备，仍需要块驱动注册磁盘。即使补齐驱动，空盘也没有可挂载的根文件系统。单独一条等待消息无法区分没接盘与驱动尚不可用。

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

### 根盘与分区为什么有设备号却挂载失败

同一块盘、同一个内核，只改变 `root=`，能不能让 `rootwait` 等到一个不存在的分区？先看[后四组串口摘录](../../tools/data/qemu-root-boot.txt)。在知识库根目录运行 `python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-root-boot.txt` 可以按行核对。每个 `RUN` 都是一次独立启动。

| 指定的根设备 | 内核和串口实测 | 下一步 |
| --- | --- | --- |
| `/dev/vda` | `[vda]`，随后 `VFS: Mounted root (ext2 filesystem) readonly on device 254:0.` | 已挂载。查 init 和登录提示。 |
| `/dev/vdb` | 仍枚举出 `[vda]`，停在 `Waiting for root device /dev/vdb...` | 检查指定盘名。等待期间没有第二块盘出现。 |
| `/dev/vda1` | `VFS: Cannot open root device "vda1" or unknown-block(254,1): error -6`，可用分区列表只有 `vda`，随后 panic | 核对镜像布局。本例的 ext2 从整盘起点开始，改回 `root=/dev/vda` 即可。 |

第三组末尾的 `Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(254,1)` 只告诉我们挂载失败。往前找才知道，尝试打开设备时就已报错，不能直接归因于缺少 ext2 支持。

Linux 6.1.44 会[把设备名拆为盘名和分区号](https://github.com/gregkh/linux/blob/v6.1.44/init/do_mounts.c#L183-L223)。本例 [VirtIO 块驱动](https://github.com/gregkh/linux/blob/v6.1.44/drivers/block/virtio_blk.c#L983)为每块盘预留 16 个次设备号。[查找函数](https://github.com/gregkh/linux/blob/v6.1.44/block/genhd.c#L1355-L1382)在这个范围内可以直接算出 `254:1`，即使分区还不存在。[等待逻辑](https://github.com/gregkh/linux/blob/v6.1.44/init/do_mounts.c#L634-L644)只在根设备号仍为零且启用了 `rootwait` 时进入循环。因此第三组已经走到尝试打开设备的步骤，再多等也不会生成分区。换成有分区表的镜像，必须按其实际布局选根分区。

### 用同一对镜像复现四种启动结果

在主机执行，输入外部工具链构建的输出目录。前三组只改盘名或分区，第四组 `video` 与第一组相比只交换控制台顺序。实验全部使用快照、不接网卡、不输入用户名。主机每组观察 35 秒后结束 QEMU，预期退出码均为 124。**以日志判定阶段**，超时本身无法判断启动成败。较慢主机可适当延长观察时间。模拟器报错单独保存在 `*.log.stderr`，避免退出消息接在无换行的登录提示后面。

```sh
(
  set -eu
  printf 'Buildroot 输出目录：'
  IFS= read -r out
  cd "$out/images"
  logs=$(mktemp -d)
  echo "logs=$logs"
  for case_id in vda vdb vda1 video; do
    disk=$case_id
    ports='console=tty1 console=ttyS0'
    if test "$case_id" = video; then
      disk=vda
      ports='console=ttyS0 console=tty1'
    fi
    log="$logs/$case_id.log"
    rc=0
    timeout 35s qemu-system-x86_64 -M pc -kernel bzImage \
      -drive file=rootfs.ext2,if=virtio,format=raw -snapshot \
      -append "rootwait root=/dev/$disk $ports" \
      -nic none -display none -monitor none -serial stdio \
      </dev/null >"$log" 2>"$log.stderr" || rc=$?
    echo "$case_id rc=$rc"
    grep -E '\[vda\]|Waiting for root|VFS:|Run /sbin/init|Waiting for interface|login:' "$log" || true
  done
)
```

要像本次一样不接网卡并交互登录，保留 `vda` 组的镜像与参数，去掉超时和重定向。在主机执行下列命令，登录后按[串口登录步骤](#buildroot-串口登录)读回并关闭客体。若要提前退出，使用 `-nographic` 提供的 Ctrl+a、x。

```sh
(
  set -eu
  printf 'Buildroot 输出目录：'
  IFS= read -r out
  cd "$out/images"
  qemu-system-x86_64 -M pc -kernel bzImage \
    -drive file=rootfs.ext2,if=virtio,format=raw -snapshot \
    -append 'rootwait root=/dev/vda console=tty1 console=ttyS0' \
    -nic none -nographic
)
```

### Buildroot 有内核日志却没有登录提示怎么排查

先找 `VFS: Mounted root`，再找 `Run /sbin/init as init process`。后者只表明内核开始尝试执行 init。前面 `vda` 和 `video` 两组都有这两行，只有 `vda` 组在串口看到登录提示。

1. **启动脚本还在等网络吗？** `vda` 组出现 `Starting network: Waiting for interface eth0 to appear............... timeout!`。这串点对应约 15 秒的等待。脚本打印 `FAIL`，随后仍出现 `buildroot login:`。这份镜像[为 eth0 配置了等待时间](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/package/ifupdown-scripts/ifupdown-scripts.mk#L23-32)，而 `-nic none` 没有提供网卡。[等待脚本](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/package/ifupdown-scripts/network/if-pre-up.d/wait_iface)失败只说明这次接口等待超时。
2. **getty 监听哪里？** 编译中途曾看到 `#ttyS0::respawn:...`，整行被注释。构建收尾时 [BusyBox 的配置步骤](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/package/busybox/busybox.mk#L242-252)才把通用登录口设为 `console`，[板级脚本](https://gitlab.com/buildroot.org/buildroot/-/blob/4d772ebe75a922695e3c0c71ae7236c89ba76e01/board/qemu/x86_64/post-build.sh)另加 `tty1`。本次最终镜像中有两个有效的 getty 条目，均未直接指定 `ttyS0`。
3. **串口是否接收用户空间输出？** 在这份内核中，视频和串口两类控制台都成功注册，内核消息可写到两处。根据 [Linux 串口说明](https://github.com/gregkh/linux/blob/v6.1.44/Documentation/admin-guide/serial-console.rst#L35-L45)，这里打开 `/dev/console` 时用最后指定的那一类。`console=tty1 console=ttyS0` 组登录后，[/proc/consoles](https://github.com/gregkh/linux/blob/v6.1.44/Documentation/filesystems/proc.rst#L1528-L1551) 两行都有 `E`，只有 `ttyS0` 有 `C`，即首选控制台。交换顺序后串口仍有内核消息，却看不到登录提示。不能把这条规则套在多个同类串口或直接绑定 `ttyS0` 的 getty 上。

无需登录也能检查自己的实验镜像。主机用 Buildroot 生成的 debugfs 只读打开文件，免挂载。将结果与 `"$out/target/etc/inittab"` 比较。本次完整文件逐字节一致。

```sh
(
  set -eu
  printf 'Buildroot 输出目录：'
  IFS= read -r out
  "$out/host/sbin/debugfs" -R 'cat /etc/inittab' "$out/images/rootfs.ext2" |
    grep -E '^[^#].*(/sbin/getty|/etc/init.d/rcS|remount,rw)'
)
```

### 图形窗口也停在早期日志怎么办

`video` 组还有一处容易误判。串口已出现 `Run /sbin/init`，但虚拟屏幕仍是早期的 PCI 输出。串口中有 `bochs-drm 0000:00:02.0: vgaarb: deactivate vga console` 和 `Console: switching to colour dummy device 80x25`。这份内核有 `CONFIG_DRM_BOCHS=y`，没有启用 `CONFIG_FB`。不能仅凭屏幕静止推断系统卡在 PCI 初始化。

沿用 `video` 的参数，在主机分别截取两次启动的虚拟屏幕。每次等 35 秒，通过 [QEMU 监视器](https://www.qemu.org/docs/master/system/monitor.html)保存截图并退出。串口单独写入文件。路径请勿含空格。

```sh
(
  set -eu
  printf 'Buildroot 输出目录：'
  IFS= read -r out
  cd "$out/images"
  lab=$(mktemp -d)
  echo "lab=$lab"
  for mode in normal nomodeset; do
    extra=
    if test "$mode" = nomodeset; then extra=nomodeset; fi
    { sleep 35; echo "screendump $lab/$mode.ppm"; echo quit; } |
      timeout 50s qemu-system-x86_64 -M pc -kernel bzImage \
        -drive file=rootfs.ext2,if=virtio,format=raw -snapshot \
        -append "rootwait root=/dev/vda console=ttyS0 console=tty1 $extra" \
        -nic none -display none -monitor stdio -serial "file:$lab/$mode.log" \
        >"$lab/$mode.monitor" 2>&1
    test -s "$lab/$mode.ppm"
  done
)
```

打开输出目录里的两张 PPM 图片。实测 `normal.ppm` 停在早期输出，`nomodeset.ppm` 出现 `buildroot login:`。两份串口日志都有挂载成功和尝试运行 init 的记录，都未出现登录提示。这里只用 [nomodeset](https://github.com/gregkh/linux/blob/v6.1.44/Documentation/admin-guide/kernel-parameters.txt#L3818-L3823) 临时禁用内核显示模式设置做对照。要在终端登录，恢复 `console=tty1 console=ttyS0` 并保留串口连接即可。
