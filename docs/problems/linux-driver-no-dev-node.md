---
id: ekb-doc-000195
title: Linux 驱动启动后没有设备节点
entity_type: doc
content_form: 操作指南
aliases: ["Linux 驱动未创建设备节点", "Linux 驱动没有设备节点", "设备节点不出来", "driver链接缺失", "设备节点不见", "/dev 找不到设备", "dev 下面找不到设备"]
keywords: ["Linux", "驱动", "设备节点", "/dev", "virtio_blk", "设备树", "compatible", "probe", "probe推迟", "probe defer", "probe deferred", "-517", "EPROBE_DEFER", "regulator未就绪", "依赖未就绪", "设备节点不出来", "driver链接缺失", "模块未加载", "devtmpfs", "udev", "driver", "绑定", "dev下面", "dev 下面", "/dev 找不到", "找不到设备", "进系统", "能进系统", "没有节点", "设备节点不见", "我的设备", "启动后", "用户空间", "设备节点缺失"]
domain: ["嵌入式开发"]
lifecycle: ["学习", "调试", "验证", "维护"]
user_tasks: ["分层定位 Linux 驱动不绑定或设备节点缺失"]
depth: 实践
platforms: ["嵌入式 Linux；具体板卡与内核未知"]
versions:
  - component: "目标内核、设备树与根文件系统"
    scope: "未知"
  - component: "虚拟机与实验内核"
    scope: "QEMU 10.0.13，Debian 6.12.107+deb13-cloud-amd64，virtio_blk 为模块"
  - component: "设备树实验"
    scope: "QEMU 10.0.13，Debian 6.12.107+deb13-arm64，gpio_keys 与 evdev 为模块"
  - component: "并行采样主机实验"
    scope: "Linux 6.18.64，本地 overlay 文件系统，Python 3.12.14 和 3.13"
sources:
  - location: "tools/sample_publish.py"
    note: "合成固定读数，在 Linux 主机用两个独立进程对调发布顺序，实测文件替换、锁的作用范围和写者异常退出后的重试"
  - location: "tools/data/qemu-systemd-session.txt"
    note: "QEMU 固定双盘，重启采集服务后重用第 1 轮，比较两种重载操作、同一会话的旧轮次及两个子进程的局部计数"
  - location: "tools/data/qemu-systemd-sample.txt"
    note: "QEMU 双盘两次读取之间拔盘，核对直接写入与同目录替换、停服清理和换盘后新旧描述符的读回"
  - location: "tools/data/qemu-systemd-wait.txt"
    note: "QEMU 三次启动，对照设备按时接入、设备作业超时与应用启动超时，记录逐次执行、重试及非 root 读回"
  - location: "tools/data/qemu-udev-parallel.txt"
    note: "两组 QEMU 客体内同时等待的 udev add 事件，按相反顺序放行，逐盘核对权限和非 root 读回"
  - location: "tools/data/qemu-fdseq.txt"
    note: "QEMU 在打开节点前后分别换盘，客体从同一描述符查询磁盘序号并按指定偏移读取"
  - location: "tools/data/qemu-disk-identity.txt"
    note: "QEMU 八次启动，对照接入顺序、序列号、udev 属性与别名、配置选择和应用输出"
  - location: "tools/data/qemu-systemd-multi.txt"
    note: "QEMU 双盘同时在位时的固定服务、按设备命名的实例和 sysfs 实例，含移除与换盘后的读回"
  - location: "tools/data/qemu-systemd-lifecycle.txt"
    note: "QEMU 内 systemd 257.13 与 udev 257 按虚拟盘就绪事件启动服务，比较移除时的状态和重插后的读回"
  - location: "tools/data/qemu-systemd-replug.txt"
    note: "两组 QEMU 实际移除及重插，对照旧描述符、磁盘实例和原服务与重启后的读回"
  - location: "tools/data/qemu-systemd-access.txt"
    note: "QEMU 内由 systemd 257 担任 PID 1，六组服务的管理器属性、挂载视图和实际读回"
  - location: "tools/data/qemu-udev-access.txt"
    note: "QEMU 内运行 systemd-udevd 257，记录事件、节点权限、进程身份及一个字节的读取结果"
  - location: "tools/data/qemu-virtio-hotplug.txt"
    note: "四次 QEMU 启动，BusyBox mdev 扫描、事件动作、索引恢复及重新插入"
  - location: "tools/data/qemu-gpio-events.txt"
    note: "ARM64 冷插拔四组对照，含模块索引、设备别名、字符设备号和按键事件"
  - location: "tools/data/qemu-gpio-probe.txt"
    note: "ARM64 客体五次启动，含运行时属性、驱动链接、延迟队列和内核警告"
  - location: "tools/data/qemu-virtio.txt"
    note: "两次虚拟机启动的串口输出，含主机标记和客体观测"
  - location: "docs/deep/linux-driver-model.md"
    note: "设备、驱动、probe 和用户接口的解释；目标版本需另核对"
  - location: "02-进阶知识/设备树编写与调试.md"
    note: "运行时设备树与绑定检查"
  - location: "docs/problems/linux_boot_log_diag.py"
    note: "合成日志与 QEMU 内核警告的主机解析"
  - location: "docs/problems/linux_device_check.py"
    note: "Linux 6.18.64 下只读比较类设备号与节点，未访问外设"
verification_level: simulated
verification:
  status: 待复核
  basis: "含合成日志、Linux 主机设备号与节点对照、并行写者发布顺序和文件锁实验、QEMU 虚拟块设备热插拔、udev 规则、systemd 服务的设备访问、自动启停、多盘实例、身份与配置匹配、换盘时的描述符核对、重叠事件下的非 root 读取、双设备依赖的等待与恢复、采样中断时的文件内容、服务及子进程重启前后的样本归属及 ARM64 平台设备的匹配、延迟探测、按别名加载和按键读回实测。未进行目标板回归"
updated: "2027-01-01"
relations: [{"type": "prerequisite", "target": "ekb-doc-000189", "evidence": "零基础正向路径：设备匹配、probe 和设备接口"}]
---

# Linux 驱动启动后没有设备节点

先确认这个驱动的接口设计确实要求 `/dev` 节点：网络设备通常使用网络接口，其他子系统也可能仅提供 sysfs 等接口。没有节点本身不能证明驱动未绑定，节点存在也不能证明硬件正常。保存板卡、内核配置及版本、实际 DTB、模块、根文件系统版本和完整启动日志。

## 零基础正向路径

使用设备树的典型路径为 **Bootloader → 内核 → 设备树 compatible → 驱动 probe → devtmpfs/udev 节点**。Bootloader 装载并传入内核和硬件描述；内核从实际设备树及总线创建相应设备，驱动注册后按总线规则匹配 compatible；匹配后 probe 获取资源并初始化，成功绑定后，只有提供相应设备接口及设备号的驱动才可能产生 `/dev` 节点。devtmpfs 可创建设备节点，udev 可处理事件、命名和权限；具体取决于系统配置。打开节点前还要确认所属接口及访问权限。可沿[驱动模型](../deep/linux-driver-model.md#逐层确认设备绑定)、[设备树从硬件到运行节点](../../02-进阶知识/设备树编写与调试.md#从硬件连接到运行节点)和[驱动资源时序](../../02-进阶知识/嵌入式Linux驱动模型入门.md#匹配到解绑的资源时序)理解。

先认准实际总线。下方 [QEMU 的 VirtIO 块设备](#qemu-没有-devvda)由 PCI 枚举和 VirtIO 设备标识匹配，不要求先找到设备树 compatible。

## 故障反向路径

从应用报错和预期节点倒查：先确认设备接口、路径及权限；再查驱动注册的设备号、`/sys/bus/<总线>/devices/<设备>/driver` 链接和 probe 日志；若设备无绑定则查匹配、模块与资源供应者；若设备本身不存在则查运行时设备树、父总线及内核；最后对照 Bootloader 实际加载的内核、DTB 和启动参数。不同内核及总线路径、日志和可用命令可能不同，下面 `<总线>`、`<设备>` 是待替换占位符，不可原样执行。

## 分支判据

板子能进系统后，在 dev 下面或 /dev 找不到我的设备、没有节点、设备节点不见，先确认设备接口是否应有设备节点，再从用户空间倒查绑定和启动过程。设备节点缺失或找不到设备需按下表分层取证。

**probe defer（延迟探测）** 常见于 regulator 等依赖尚未就绪。遇到 probe 推迟、probe deferred、`-EPROBE_DEFER` 或 `-517`，先沿资源引用核对供应者。设备节点不出来或 driver 链接缺失时，还要分清未绑定与节点创建问题。

| 观察及判据 | 下一步 |
| --- | --- |
| `dmesg` 首条相关错误出现在内核启动或父总线初始化前；实际内核、DTB 与构建不一致 | 保存 Bootloader 启动输出、启动参数、内核版本和 DTB 来源/散列，核对实际加载映像、父总线及节点 `status`。没有日志并不证明代码未执行。 |
| `/sys/bus/<总线>/devices/<设备>` 不存在 | 核对所选总线和父总线是否创建。设备树平台另查运行中的 `/proc/device-tree` 和节点状态；不能只看源码 DTS。 |
| 设备存在但 `driver` 链接不存在 | 按总线比较设备标识和驱动匹配表。设备树平台核对 compatible 及 binding。再查驱动是否注册和 probe 返回值。 |
| compatible 不匹配 | 比较运行时字符串列表、驱动匹配表及 binding。平台总线还可能[按设备名匹配](#deferred-probe-pending-与设备树匹配)，绑定成功本身不能证明设备描述正确。 |
| 日志 `-EPROBE_DEFER`（通常数值为 `-517`） | 检查内核支持时的 `/sys/kernel/debug/devices_deferred` 和首次资源错误；核对供应者是否绑定、时钟、稳压器及引用。可能重试，不应把延迟直接当永久失败。 |
| 驱动为模块且未加载或未自动加载 | 先区分内建与模块：核对目标配置、`lsmod`、`modinfo` 的别名/依赖、[设备别名与模块索引](#gpio-keys-手动加载成功但自动加载失败)、模块与内核版本及[用户空间热插拔机制](#mdev-热插拔后没有-devvda)；`lsmod` 看不到内建驱动。 |
| probe 报其他错误 | 记录首个失败资源及错误码，追查供电、时钟、复位、中断、地址、依赖和驱动自身失败路径。 |
| 整盘已出现，却没有预期的分区节点 | 读 `/proc/partitions`，核对镜像中是否真的有分区表。例如 [Buildroot 的整盘 ext2](../routes/buildroot-qemu-linux.md#根盘与分区为什么有设备号却挂载失败)只出现 `vda`，不应手动补建 `vda1`。 |
| `driver` 链接存在且 probe 成功，但应有的 `/dev` 节点缺失 | 先确认驱动是否注册对应字符/块设备及设备号，查看对应 `/sys/class` 的 `dev`；检查 `mount` 中 devtmpfs、内核配置与挂载位置，再查 udev 是否运行及事件和规则。节点存在却报 [Permission denied](#设备节点存在却打不开为什么-devvda-报-permission-denied) 时，另查实际失败路径、进程组列表与节点权限。 |
| 终端看得到节点，只有系统服务报打开失败或路径不存在 | 对照[服务的设备策略和私有视图](#systemd-服务找不到设备终端却能看到)，核对访问进程的有效身份、挂载点、设备号和实际读取结果。 |
| 拔盘后服务仍在，接回后没有新数据 | 对照[设备状态、服务依赖与两次读回](#拔掉设备后服务还在运行重插后服务没有重新启动)，分清进程常驻和随设备启停。 |

例如现场可保存 `dmesg`、`ls -l /sys/bus/<总线>/devices/<设备>/driver`、运行时 compatible 和实际模块状态。命令的权限及日志文字因系统而异；不存在 `driver` 链接是未绑定的状态观察，不足以独立判断是哪种原因。

## deferred probe pending 与设备树匹配

**看到 `deferred probe pending` 时，先查同一设备的后续绑定记录和资源供应者。** 这条警告说明内核打印它时，设备仍在延迟探测队列里。当前是否已绑定，需要重新查看 `driver` 链接。仅凭警告不能认定驱动永久失败，也不能推断一定是 GPIO 或电源故障。

### 同样没有 driver 链接，下一步查什么

2026-12-24 在 QEMU 10.0.13 的 ARM64 `virt` 机器上实际启动五次。客体为 Debian Linux `6.12.107+deb13-arm64`。按键驱动 `CONFIG_KEYBOARD_GPIO=m`，控制器驱动 `CONFIG_GPIO_PL061=y`。客体没有自动加载模块的服务，每次先观察，再手动加载同一个 `gpio_keys.ko`，一秒后复查。比较[串口原始观测](../../tools/data/qemu-gpio-probe.txt)时只在同一 `RUN` 段内连读前后状态。

五组加载前都有平台设备，均为 `module=no driver=none deferred=no`。只看到这个快照时，先核对实际运行内核的配置和模块状态。不能从没有链接直接推断设备树写错。

| 组别 | 平台设备名 | 运行中 compatible | PL061 控制器 | 加载后 driver | 延迟队列有此设备 |
| --- | --- | --- | --- | --- | --- |
| reference | kb-keys | gpio-keys | 默认启用 | gpio-keys | 否 |
| mismatch | kb-keys | kb,wrong-key | 默认启用 | 无 | 否 |
| fallback | gpio-keys | kb,wrong-key | 默认启用 | gpio-keys | 否 |
| defer | kb-keys | gpio-keys | disabled | 无 | 是 |
| retry | kb-keys | gpio-keys | 暂时解绑 | 无 | 是 |

五组加载后都能看到模块。记录里的 `pl061_status=absent` 表示该节点没有显式的 status 属性，节点本身存在。两处故意写错的标识只用于虚拟实验。

<details>
<summary>为什么错误的 compatible 也能绑定？为什么正确的反而要等？</summary>

1. 对比 reference 和 mismatch。仅更改 compatible 就失去绑定。现场应核对运行中的完整字符串列表、设备绑定规范和驱动匹配表。单独一次队列为空不足以证明匹配失败。
2. 对比 mismatch 和 fallback。保留错误的 compatible，仅将节点名改回 `gpio-keys`，驱动又绑定了。该版本的 [platform_match](https://github.com/gregkh/linux/blob/v6.12.107/drivers/base/platform.c#L1305-L1329) 先看驱动覆盖设置，再看设备树、ACPI 和平台 ID 表。若没有平台 ID 表，最后还会比较平台设备名与驱动名。[gpio_keys 驱动](https://github.com/gregkh/linux/blob/v6.12.107/drivers/input/keyboard/gpio_keys.c#L1099-L1108) 满足这一条件。这里模块已手动加载，不能据此推断自动加载成功，更不能用改节点名替代正确的 binding。
3. 对比 reference 和 defer。保持按键设备不变，仅在设备树停用它引用的 GPIO 控制器。内核能解析引用，但还找不到已注册的 GPIO 提供者。[GPIO 查找代码](https://github.com/gregkh/linux/blob/v6.12.107/drivers/gpio/gpiolib-of.c#L405-L421)在这种情况下可返回 `-EPROBE_DEFER`。本例等待也不会自行启用被停用的控制器。

</details>

### 同一次启动里，警告后还能恢复吗

在随库保存的这次记录中，defer 与 retry 在加载后都有相同的警告。先遮住 retry 的最后两步，试着从警告判断最终状态。

```text
STEP pl061 unbound
OBS before module=no driver=none deferred=no
OBS after module=yes driver=none deferred=yes
...
STEP pl061 rebound
OBS restored module=yes driver=gpio-keys deferred=no
```

retry 沿用 reference 的设备树。实验先在虚拟机内暂时解绑 PL061，再加载按键模块，只在打印警告或等待窗口结束后恢复 PL061。全过程没有重启客体、重载按键模块或手动要求按键设备重新探测。恢复提供者后，按键设备的 `driver` 链接出现，队列里也不再有它。这与 [Linux 6.12.107 的 driver_bound](https://github.com/gregkh/linux/blob/v6.12.107/drivers/base/dd.c#L457-L478) 触发[延迟探测重试](https://github.com/gregkh/linux/blob/v6.12.107/drivers/base/dd.c#L158-L187)的机制一致。

第二次完整复跑时，retry 组仍记录了 `deferred=yes`，但在采集窗口内没有读到这条警告。恢复后同样观察到 `driver=gpio-keys deferred=no`。因此，缺少超时警告不能排除曾经等待过资源。

只看到队列清空，仍无法证明绑定成功。复核时要在**同一启动、同一设备**上检查后来的链接和错误记录。生产设备不能照搬解绑控制器的实验，其他使用者可能依赖该控制器。

### 从内核警告回到设备

defer 组的 `devices_deferred` 快照和稍后的内核警告如下。第一行来自 debugfs，第二行来自内核日志。

```text
kb-keys	gpio-keys: failed to get gpio
[    5.406544] platform kb-keys: deferred probe pending: gpio-keys: failed to get gpio
```

在知识库根目录运行下列命令，第一条读取保存的记录，第二条只保留资源报错作反例。

```sh
python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-gpio-probe.txt
printf '%s\n' 'gpio-keys: failed to get gpio' | python3 docs/problems/linux_boot_log_diag.py
```

第一条会指出两条警告所在行。逐段对照后续状态，只有 retry 记录了恢复。第二条缺少队列或错误码上下文，不能单凭取 GPIO 失败断定发生延迟探测。[内核超时处理](https://github.com/gregkh/linux/blob/v6.12.107/drivers/base/dd.c#L304-L319)输出的是当时仍在等待的设备，较早重试成功的设备可能从未打印这条警告。

在可交互的 Linux 系统中，将下面的设备名换成实际枚举到的名字。以下只读检查需要 sysfs，队列还要求内核支持 debugfs、已挂载且当前用户可读。

```sh
dev=/sys/bus/platform/devices/kb-keys
ls -ld "$dev" "$dev/driver" /sys/module/gpio_keys
tr '\0' '\n' < "$dev/of_node/compatible"
cat "$dev/modalias"
cat /sys/kernel/debug/devices_deferred
```

读不到队列时记为未知。这五组只验证到平台驱动绑定。若已绑定但应用仍看不到按键，继续[查输入设备和事件节点](#gpio-keys-已绑定却没有-devinputevent0)。要亲自启动五组，见 [ARM64 实验步骤](../routes/buildroot-qemu-linux.md#arm64-设备树与-gpio-按键实验)。

## gpio-keys 手动加载成功但自动加载失败

**先比较两次请求。** 手动加载成功时，modprobe 收到的可能是模块名，自动加载失败时，它收到的可能是设备别名。 BusyBox 报 `not found in modules.dep` 时，模块文件仍可能在。下面是 [ARM64 四组串口记录](../../tools/data/qemu-gpio-events.txt)里的两条原文。

```text
modprobe: module of:Ngpio-keysT(null)Ckb,wrong-key not found in modules.dep
modprobe: module of:Nkb-keysT(null)Cgpio-keys not found in modules.dep
```

在同一版 QEMU 和 Debian ARM64 内核上，客体的启动脚本用 BusyBox 1.37.0 的 `depmod -a` 生成索引，读取平台设备的 `modalias` 后执行 `modprobe "$alias"`。这一步模拟用户空间在启动时扫描已有设备，称为冷插拔。两组失败后都在**各自同一次启动中**改用 `modprobe gpio_keys` 对照。

| 组别 | 设备树 compatible | 索引含 gpio_keys.ko | 按平台设备的别名加载 | 再按模块名加载 |
| --- | --- | --- | --- | --- |
| cold-fallback | kb,wrong-key | 有 | 报错，未绑定 | 成功，按设备名绑定 |
| cold-missing | gpio-keys | 无 | 报错，未绑定 | 同样报错，未绑定 |
| power | gpio-keys | 有 | 成功并绑定 | 无需再试 |

第一组的 `modules.dep` 明明有 `gpio_keys.ko:`。关键在于 [platform 的 modalias_show](https://github.com/gregkh/linux/blob/v6.12.107/drivers/base/platform.c#L1236-L1258) 优先返回设备树别名。这里得到的字符串以 `of:` 开头，末尾的 `Ckb,wrong-key` 不匹配模块声明的 `of:N*T*Cgpio-keys`。即使索引里另有 `platform:gpio-keys`，这一次请求也用不上。手动按模块名加载后，才轮到[总线按设备名匹配](#deferred-probe-pending-与设备树匹配)。

第二组与 power 用同一份设备树。实验只在第二组客体内将 `gpio_keys.ko` 移出版本目录再生成索引。别名和模块名都找不到它，但文件仍在客体别处。只看错误行就让人重新编译内核，会漏查根文件系统的打包路径。

现场先确认内核配置是内建、模块还是未启用。对编成模块的驱动，可在运行系统只读核对以下信息。把 `kb-keys` 换成实际的平台设备名。

```sh
dev=/sys/bus/platform/devices/kb-keys
mods=/lib/modules/$(uname -r)
cat "$dev/modalias"
grep -F gpio_keys "$mods/modules.alias" "$mods/modules.dep"
find "$mods" -name 'gpio_keys.ko*'
```

如果加载器[连依赖索引都打不开](#modulesdep-不存在和查不到模块有什么区别)，先查路径和工具版本。使用 kmod 的系统还可用 `modprobe -R "$(cat "$dev/modalias")"` 查询解析结果，不加载模块。若能解析却没有自动加载，再查冷插拔扫描、uevent 处理及加载策略。这组实验没有运行 udev 守护进程。

## gpio-keys 已绑定却没有 /dev/input/event0

**gpio-keys 已绑定却没有 `/dev/input/event0`，先从绑定的设备找 input，再从 input 找 event。** `event0` 只是这次分配的编号。按键驱动注册输入设备后，还需要 evdev 提供用户空间事件接口。若已有 `event3` 对应这颗按键，继续找 `event0` 就会查错设备。

在 power 组，`CONFIG_KEYBOARD_GPIO=m` 和 `CONFIG_INPUT_EVDEV=m`，devtmpfs 从一开始就已挂载。绑定后已能读到 `input0/modalias`，这时没有事件节点。启动脚本用**输入设备**的别名再执行一次 modprobe，加载 evdev 后才有下列变化。

```text
OBS alias module=yes driver=gpio-keys deferred=no
OBS linux,code=116
ALIAS input0=input:b0019v0001p0001e0100-e0,1,k74,ramlsfw
OBS input evdev=no event=none node=none
OBS input evdev=yes event=event0 sys=13:64 node=13:64
READY /dev/input/event0
```

在能访问 sysfs 的目标系统上，沿实际的父子关系检查。第一条列出输入设备，循环只查看它们的事件接口，不打开节点。

```sh
dev=/sys/bus/platform/devices/kb-keys
ls -ld "$dev/driver" "$dev"/input/input*
for ev in "$dev"/input/input*/event*; do
    [ -d "$ev" ] || continue
    cat "$ev/dev"
    ls -l "/dev/input/${ev##*/}"
done
```

- 有 `driver` 但看不到输入设备，先核对选中的父设备、驱动设计和注册日志。
- 已有输入设备却没有 `event*`，查内核配置、evdev 是否可用和接口注册错误。[evdev_connect](https://github.com/gregkh/linux/blob/v6.12.107/drivers/input/evdev.c#L1339-L1390) 分配编号并注册字符设备。此时只改 `/dev` 权限没有帮助。
- 已有 `event*/dev`，应用却看不到或打不开节点，按[设备号与挂载视图](#linux-主机实测sysfs-有设备号为什么-dev-没有节点)核对字符节点和访问权限。可在目标系统的仓库根目录运行 `python3 docs/problems/linux_device_check.py input event0 /dev/input/event0`，两处编号都要换成实际值。

## 有事件节点，为什么收不到电源键

在 [power 和 volume 两组记录](../../tools/data/qemu-gpio-events.txt)中，驱动相同，应用都能打开 `/dev/input/event0`，设备号都是 `13:64`。两次向虚拟机发送相同的按键请求，只把设备树按键子节点的 `linux,code` 从 116 改为 115。下面每行依次是事件类型、键码和取值。

| 观察点 | power | volume |
| --- | --- | --- |
| 按下 | `EVENT 1 116 1` | `EVENT 1 115 1` |
| 同步 | `EVENT 0 0 0` | `EVENT 0 0 0` |
| 松开 | `EVENT 1 116 0` | `EVENT 1 115 0` |
| 同步 | `EVENT 0 0 0` | `EVENT 0 0 0` |

[Linux 键码表](https://github.com/gregkh/linux/blob/v6.12.107/include/uapi/linux/input-event-codes.h#L190-L191)中 116 是 `KEY_POWER`，115 是 `KEY_VOLUMEUP`。如果应用只处理电源键，第二组会被过滤掉。此时先比较运行中的 `linux,code`、实际键码和应用过滤条件。若打开了对应设备却没有任何事件，再查测试动作、输入设备是否被独占、中断和 GPIO 电平。

[事件协议](https://github.com/gregkh/linux/blob/v6.12.107/Documentation/input/event-codes.rst#L97-L128)规定 `EV_KEY` 的值 1 表示按下，0 表示松开，2 表示重复。`SYN_REPORT` 标记一组变化结束。删掉松开事件，剩余记录无法证明按键已经释放，也不能证明按键卡住。

仅用 Python 3 就能[核对记录](../../tools/qemu_gpio_events.py)。第二次核对从临时副本删去电源键松开这一行，预期报错并退出 1。

```sh
python3 tools/qemu_gpio_events.py tools/data/qemu-gpio-events.txt
copy=$(mktemp)
sed '/^EVENT 1 116 0$/d' tools/data/qemu-gpio-events.txt > "$copy"
python3 tools/qemu_gpio_events.py "$copy"
```

要重新生成这四组记录，见[冷插拔与按键读回](../routes/buildroot-qemu-linux.md#冷插拔与按键读回)。核对条件仅适用于该虚拟按键的这次操作，不能拿固定四行去判断其他输入设备。

## 合成日志与主机模拟

先保留完整启动记录，再按设备标识和时间定位。[日志脚本](linux_boot_log_diag.py)从标准输入或文件读取人工摘要，按行输出可见线索。下列输入均为合成记录，真实驱动的日志格式可能不同。

```sh
printf '%s\n' 'sysfs: compatible mismatch; driver link absent' | python3 docs/problems/linux_boot_log_diag.py
printf '%s\n' 'dmesg: probe error -EPROBE_DEFER; driver link absent' | python3 docs/problems/linux_boot_log_diag.py
printf '%s\n' 'sysfs: module not loaded; driver link absent' | python3 docs/problems/linux_boot_log_diag.py
printf '%s\n' 'dmesg: probe success; sysfs: driver link present; /dev node missing' | python3 docs/problems/linux_boot_log_diag.py
```

在 Python 3.12.14 上复跑，四次都退出 0。前三条依次提示检查运行中设备树、延迟探测和模块加载。最后一条分别给出探测成功与节点缺失两个提示。读取文件失败时退出 2。不要把历史上的一次 `-517` 当成设备当前状态，还要查后续探测、解绑及当前 `driver` 链接。

### 反例：两条消息来自不同设备

```sh
printf '%s\n' 'sensor0 probe success' 'sensor1 /dev node missing' 'no compatible mismatch' | python3 assistant/assistant.py analyze --format linux
```

第 1 行只说 sensor0 探测成功，第 2 行只说 sensor1 缺节点。两者都不能回答 sensor1 是否绑定。第 3 行明确否定不匹配，不能作为设备树错误的证据。删去第 1 行再试，节点缺失提示应当保留。工具只处理有限的短语和相邻否定词，不会核实设备身份、解析所有自然语言或读取系统状态。[回归测试](../../assistant/tests/test_linux.py)还检查了相似错误码、重试成功和权限不足。

## Linux 主机实测：sysfs 有设备号，为什么 /dev 没有节点

先从设备接口文档或 sysfs 的 `uevent` 确认应有的节点名。当前进程看到的 `/sys` 和 `/dev` 可能来自不同的挂载视图。已注册设备号、路径存在、指向正确设备、应用有权使用是四件独立的事。

在 Linux 主机的仓库根目录运行[只读核对脚本](linux_device_check.py)。三个参数依次是设备类、类下的设备名、期望节点路径。脚本读 `/sys/class/<类>/<设备>/dev`，用 `stat` 查看节点目标的类型和 `st_rdev`。只检查元数据，不打开或创建设备。适用于 `block` 类的块设备及有字符设备号的其他类。

```sh
python3 docs/problems/linux_device_check.py mem null /dev/null
python3 docs/problems/linux_device_check.py mem null /dev/zero
python3 docs/problems/linux_device_check.py tty ttyS0 /dev/ttyS0
python3 docs/problems/linux_device_check.py net lo /dev/lo
```

2026-12-24 在 Linux 6.18.64、Python 3.12.14 的当前运行环境只读观察。第二组故意传错期望路径。其他环境未必有 ttyS0，不要求复现相同设备布局。

| 设备与对照 | 本次观察 | 能判断什么 |
| --- | --- | --- |
| null 与 /dev/null | sysfs 和字符节点均为 `1:3` | 设备号一致，还没验证应用权限与功能。 |
| null 与 /dev/zero | sysfs 为 `1:3`，节点为 `1:5` | 两个路径都存在也可能配错设备。 |
| ttyS0 与 /dev/ttyS0 | sysfs 为 `4:64`，`uevent` 中有 `DEVNAME=ttyS0`，当前视图无对应路径 | 先核实挂载视图、节点创建规则与运行环境的设备映射。缺节点本身不能证明 probe 失败，也不能单凭此例确定原因。 |
| lo 与 /dev/lo | 没有对应的 sysfs `dev` 属性 | 回环网络接口按网络设备检查，不要求存在同名字符节点。 |

脚本退出 0 表示已报告观察结果，可能包括缺失或不符。参数错误、权限不足、设备号格式异常等退出 2。若设备热插拔，分两步取得的状态可能来自不同瞬间，需在同一启动、相同挂载视图和设备稳定时复核。上述观察没有验证实际外设读写、板级驱动或 QEMU 启动。

## QEMU 没有 /dev/vda

**QEMU 没有 /dev/vda，先重新编译驱动吗？** 先查客体有没有看到 VirtIO 块设备，再看 virtio_blk 是否绑定，最后对比设备号和挂载视图。下面三种情况都看不到节点，但下一步各不相同。

2026-12-24 用 QEMU 10.0.13、x86-64 Debian Linux `6.12.107+deb13-cloud-amd64` 和静态 BusyBox 1.37.0 实际启动。客体从内存运行，故意推迟加载块驱动和挂载 devtmpfs。两次启动只改变有无虚拟盘。先打开[串口记录](../../tools/data/qemu-virtio.txt)，遮住每行的 `node` 列，预测哪一步首次出现节点。

| 启动与阶段 | VirtIO 块设备 | 模块与绑定 | sysfs 设备号 | /dev 挂载 | /dev/vda |
| --- | --- | --- | --- | --- | --- |
| 无盘 initial | 无 | 未加载 | 无 | 无 | 无 |
| 无盘 loaded | 无 | 已加载，无设备可绑 | 无 | 无 | 无 |
| 无盘 mounted | 无 | 已加载，无设备可绑 | 无 | devtmpfs | 无 |
| 有盘 initial | virtio0 | 未加载，未绑定 | 无 | 无 | 无 |
| 有盘 loaded | virtio0 | 已绑定 virtio_blk | 254:0 | 无 | 无 |
| 有盘 mounted | virtio0 | 已绑定 virtio_blk | 254:0 | devtmpfs | 块设备 254:0 |

<details>
<summary>为什么同样没有节点，排查顺序却不同？</summary>

- 无盘组的 `mounted` 已经加载模块并挂载 devtmpfs，仍然没有块设备。先检查 QEMU 是否接了盘、选了哪种接口，再查 PCI 传输驱动和总线枚举。此处 `bus=none` 只表示没有找到类型为 `0x0002` 的 VirtIO 设备。
- 有盘组的 `initial` 能看到设备，尚无 `driver` 链接。加载 `virtio_blk` 后要再次检查链接和设备号，模块在内存中并不保证它已绑定。此实验已知块驱动编成模块，下一步对照加载前后。其他系统要先查内核配置，有些驱动已编入内核。
- 有盘组的 `loaded` 已经看到驱动链接和设备号。只改变挂载视图，`mounted` 就出现相同设备号的块节点。此时优先核对应用所见的 `/dev`、设备管理规则和容器映射。直接重编驱动无法解释这组差异。

</details>

观测来自 `/sys/bus/virtio/devices/*/device`、同一设备的 `driver` 链接和 `block/vda`、`/sys/class/block/vda/dev`、`/proc/mounts` 以及块节点的主次设备号。BusyBox 的 `stat -c '%t:%T'` 输出十六进制，实验转换为十进制再与 sysfs 比较。其他版本的设备名和设备号可能不同，不能硬套 `254:0`。

在知识库根目录运行以下命令，只用 Python 3 即可核对两组记录。再把有盘组末行的节点号改成 `254:1` 写入副本，预期拒绝不匹配的记录。若只删掉一行也应失败，缺记录不能解释为没有设备。

```sh
python3 tools/qemu_virtio_lab.py --replay tools/data/qemu-virtio.txt
copy=$(mktemp)
sed 's/node=254:0/node=254:1/' tools/data/qemu-virtio.txt > "$copy"
python3 tools/qemu_virtio_lab.py --replay "$copy"
```

第二条核对命令预期退出 1。要实际启动，按[两次启动实验](../routes/buildroot-qemu-linux.md#qemu-两次启动实验)准备工具和客体文件。此例验证到块节点可见和设备号一致，未验证文件系统挂载或读写。若盘在系统启动后才接入，转查 [mdev 事件与自动加载](#mdev-热插拔后没有-devvda)。这里的空盘也没有根文件系统。若系统仍在等待根盘，还没进入可执行上述检查的用户空间，转查[根盘和串口启动](../routes/buildroot-qemu-linux.md#buildroot-串口登录)。

## mdev 热插拔后没有 /dev/vda

**正在运行的客体插入第一块虚拟盘，能读到设备的 modalias，为什么没有 `/dev/vda`？** 先看是否有处理程序收到了这次添加事件，再查规则有没有请求加载、加载是否成功，最后检查驱动链接与块设备号。仅挂载 devtmpfs 不能让尚未绑定的驱动注册磁盘。

[四组串口原文](../../tools/data/qemu-virtio-hotplug.txt)使用同一套 x86-64 客体文件。每组启动时均无盘、没有加载 `virtio_blk`，已挂载 devtmpfs。主机等客体准备好后再插入同一类只读虚拟盘。先遮住 `EVENT` 行，只看 `OBS inserted`，能区分前三组吗？

| 组别 | 本次插入时做了什么 | 自动处理后的结果 | 同次启动的对照 |
| --- | --- | --- | --- |
| scan | 插入前后各运行一次 `mdev -s` | 找到 VirtIO 设备，规则没有留下事件记录，无节点 | 按设备别名手动加载后有节点 |
| listen | `mdev -d` 收到 `add`，规则只做记录 | `modprobe=skipped`，无节点 | 按同一别名手动加载后有节点 |
| missing | 守护进程收到 `add`，规则尝试加载，依赖索引缺失 | `modprobe=1`，无节点 | 在客体内重建索引后按原别名加载成功 |
| load | 守护进程收到 `add`，规则按别名加载 | `modprobe=0`，驱动链接指向 `virtio_blk`，节点号与 sysfs 一致 | 拔盘再插，故意跳过加载仍能绑定 |

`RUN` 由主机标记，其他行来自客体。`EVENT` 是本实验规则写出的记录，`modprobe` 字段记录退出码或明确跳过。没有这一行时，只知道缺少动作证据。不能仅据此判断内核有没有发事件。

### mdev -s 和 mdev -d 如何处理热插拔

`mdev -s` 扫描一次就退出。即使在插入后重扫，scan 组也没有触发这条加载规则。BusyBox 1.37.0 的[扫描函数](https://sources.debian.org/src/busybox/1%3A1.37.0-6/util-linux/mdev.c/#L1137)从 `/sys/dev` 进入，寻找[已有设备号的 dev 文件](https://sources.debian.org/src/busybox/1%3A1.37.0-6/util-linux/mdev.c/#L855)。此时只有未绑定的 VirtIO 总线设备，还没有 `block/vda/dev`。重扫不会为这个父设备重放带 `MODALIAS` 的原始总线事件。

`mdev -d` 在这个版本中[先订阅内核 uevent 的 netlink 组，再做初始扫描](https://sources.debian.org/src/busybox/1%3A1.37.0-6/util-linux/mdev.c/#L1172)，之后持续监听。这里先启动监听，再插盘。若设备在监听前已有，先核对启动时谁负责枚举总线别名，可对照 [ARM64 冷插拔](#gpio-keys-手动加载成功但自动加载失败)。

**/proc/sys/kernel/hotplug 不存在，还能收事件吗？** 实验内核未启用 `CONFIG_UEVENT_HELPER`，四组 `helper=0`，后三组照样收到事件。旧教程让内核为每次事件启动助手，需要该接口。这里运行的是常驻进程。不要为此手工创建 proc 文件，也不要在已有 udev 的系统上再启动一个管理器。

### mdev 自动加载失败怎么排查

对照 listen 和 missing。两组都收到了同一个 [VirtIO 总线别名](https://github.com/gregkh/linux/blob/v6.12.107/drivers/virtio/virtio.c#L98-L104)，两组都没有驱动链接。前者没有调用加载器，后者调用了却没能打开索引。

按下面三个问题取证，注意保留同一次插入的设备路径。

1. 谁收到事件？先看 mdev 启动时机，再看规则匹配的 `ACTION`、`DEVPATH` 和 `MODALIAS`。只有进程名不能证明规则执行过。
2. 规则实际执行了哪条命令？同时保留退出码和标准错误。`skipped` 表示这次实验明确跳过，不能当成退出 0。
3. 命令成功后有驱动链接吗？沿同一个 VirtIO 实例检查 `driver` 与 `block/vda/dev`，再比较应用视图里的节点。设备出现和异步处理结束之间可能有时间差。

如果删去 `EVENT`、错误行和索引状态，只留下 `bus=virtio0 module=0 driver=none`，前三组证据相同。后补一次成功的手动加载无法还原之前的动作。

### modules.dep 不存在和查不到模块有什么区别

在 missing 组，规则实际调用了加载器，留下两条相关记录。

```text
EVENT action=add bus=virtio0 alias=virtio:d00000002v00001AF4 modprobe=1
modprobe: can't open 'modules.dep': No such file or directory
```

此处 [BusyBox modprobe](https://sources.debian.org/src/busybox/1%3A1.37.0-6/modutils/modprobe.c/#L511)打不开依赖文件。另一种错误 [module … not found in modules.dep](#gpio-keys-手动加载成功但自动加载失败)发生在查找模块时。先区分这两种报错，别急着重编驱动。

在能登录的 BusyBox 系统里，可以只读检查以下内容。按实际情况替换设备路径和 BusyBox 位置。实验会自动关机，不等待交互输入。本次另在 missing 组的恢复前后各插入一次下列检查。索引缺失时 `ls` 和 `grep` 会报错，需保留错误并继续收集其余结果。

```sh
bb=/bin/busybox
dev=/sys/bus/virtio/devices/virtio0
mods=/lib/modules/$("$bb" uname -r)
"$bb" cat "$dev/modalias"
"$bb" readlink "$dev/driver" || echo 'driver link unavailable'
"$bb" ls -l "$mods/modules.dep" "$mods/modules.alias"
"$bb" find "$mods" -name 'virtio_blk.ko*'
"$bb" grep -F virtio_blk "$mods/modules.dep" "$mods/modules.alias"
```

| 同一次启动的读回 | 重建索引前 | 重建索引并按原别名加载后 |
| --- | --- | --- |
| `find` 找到模块文件 | `virtio_blk.ko` | `virtio_blk.ko` |
| `modules.alias` 中的规则 | `alias virtio:d00000002v* virtio_blk` | 规则相同 |
| `modules.dep` | `No such file or directory` | `virtio_blk.ko:` |
| `driver` 链接 | 读不到 | 指向 `virtio_blk` |

在 missing 组，`INDEX ko=1 alias=1 dep=0` 表示模块文件和别名索引非空，依赖索引不可读。本实验只移除了内存文件系统内的 `modules.dep`。执行 `depmod -a` 后依赖索引可读，再用**原别名**加载才出现节点。现场还要核对运行内核版本、实际根文件系统及模块打包步骤。使用 kmod 时需检查它采用的二进制索引，不能直接套用本例的文本文件判据。

### 拔掉设备后模块还在，重插成功说明什么

如果驱动已经重新绑定，但原服务仍读不到数据，先查[旧描述符和重插后的设备号](#设备重插后服务读不到数据)。

load 组拔盘后，`OBS removed` 显示总线设备、块设备号和节点都消失了，`module=1`。重插时规则明确跳过了加载，仍有 `driver=virtio_blk`，sysfs 与节点的设备号仍相符。已经注册的驱动可以匹配新设备。**重插成功无法证明首次自动加载有效**。要测试首次加载，应从确认模块未加载的干净客体重新开始。不要在运行中的系统卸载根盘驱动来制造初始状态。

这次重插复用了 `virtio0` 和 `254:0`。名称和编号相同也不能证明设备实例一直存在。核对时先找移除记录，再在新一次添加内比较总线实例和设备号。见[复现实验与删行反例](../routes/buildroot-qemu-linux.md#qemu-热插拔与-mdev-实验)。

## 设备节点存在却打不开，为什么 /dev/vda 报 Permission denied

节点存在但打不开时，先看报错里**哪个路径**被拒绝。下面两行来自[同一次启动的串口记录](../../tools/data/qemu-udev-access.txt)，下一步检查的对象不同。

```text
dd: can't open '/dev/vda': Permission denied
/probe: line 10: /restricted/busybox: Permission denied
```

- 第一行由已经运行的 `dd` 打印。它尝试打开 `/dev/vda` 时被拒，退出码为 1。先比较[节点实际属组和模式](#udev-规则不生效重载后还缺什么)与[应用进程的组列表](#用户已加组旧进程为什么还是没权限)。
- 第二行由 shell 打印。这个进程刚刚通过 `/bin/busybox` 从虚拟盘读出了 `Q`。再次调用时，指向同一工具的链接位于 root 所有的 `0700` 目录下，应用不能穿过该目录。shell 返回 126，读取程序没有启动。修改设备权限对此无效。

只剩 `Permission denied` 就无法区分两者。先补回报错原文、访问路径、进程身份和请求的读写方式。下面只验证了对一块教学虚拟盘的**只读访问**。不要在实机照抄裸盘读取或赋权命令。

### udev 规则不生效，重载后还缺什么

实验先手动加载 `virtio_blk` 并挂载 devtmpfs。驱动已绑定，sysfs 和块节点设备号都是 `254:0`。接下来才启动 systemd-udevd。这里研究已有节点的权限，驱动自动加载另见 [mdev 热插拔](#mdev-热插拔后没有-devvda)。

下面是客体中修正后的两条规则。第一条独立记录最后一次事件的类型和序号。第二条才负责权限与别名。按 [udev 257 匹配规则](https://www.freedesktop.org/software/systemd/man/257/udev.html#ACTION)，同一行里的匹配条件要同时成立。初始故意把第二行的 `KERNEL` 写成 `vda1`，而这块盘只有 `vda`。

```text
SUBSYSTEM=="block", KERNEL=="vda", ENV{LAB_ACTION}="$env{ACTION}", ENV{LAB_SEQ}="$env{SEQNUM}"
ACTION=="add", SUBSYSTEM=="block", KERNEL=="vda", GROUP="1900", MODE="0640", SYMLINK+="lab-disk"
```

| 客体中的操作 | 从 udev 数据库读回的最后事件 | 节点 GID、模式、别名 | 含组 1900 的进程 |
| --- | --- | --- | --- |
| mismatch，名称写错，发送 add | add，694 | 0，0600，无 | 打开被拒 |
| reload，修正名称，执行 `udevadm control --reload` | add，仍是 694 | 0，0600，无 | 未试读 |
| change，触发时省略 `--action` | change，695 | 0，0600，无 | 打开被拒 |
| add，明确触发 add | add，696 | 1900，0640，`lab-disk → vda` | 读得 `Q` |

[重载规则](https://www.freedesktop.org/software/systemd/man/257/udevadm.html#-R)不会给已有设备重放事件。第二行读到的是上一次 add 的记录。[trigger 默认发送 change](https://www.freedesktop.org/software/systemd/man/257/udevadm.html#-c1)，所以第三行已经处理了新事件，却不符合 `ACTION=="add"`。`--settle` 等待事件处理结束，不能保证某条规则命中。事件序号可能跳号，应比较同一设备前后的变化。

实际排查时，先只读核对 `udevadm info --query=property --name=/dev/vda` 和 `ls -ln /dev/vda`，将路径换成目标设备。`LAB_ACTION` 与 `LAB_SEQ` 只由这份教学规则写入。普通系统可在正常插拔时用 `udevadm monitor --kernel --udev --property` 观察，按设备路径、动作与序号核对内核事件和处理结果。对外分享前去掉序列号等标识。若动作和设备都对，继续核查后续规则是否改写了属组或模式。若同一时刻部分节点已经可读，先查[两块盘的事件是否都已处理完](#两块盘同时插入为什么后插的设备先就绪)。

### 用户已加组，旧进程为什么还是没权限

节点固定为 `root:1900`、`0640`，应用的 UID 和主 GID 均为 1100。这一轮改的是实验账号 `labapp` 的附加组。每次试读都重新打开设备，不沿用之前的文件描述符。

| 时刻 | 账号查询 `id -G labapp` | 进程自身 `id -G` | 读回 |
| --- | --- | --- | --- |
| old，加组前 | 1100 | PID 191，1100 | 拒绝 |
| retained，加组后，同一进程 | 1100 1900 | PID 191，仍为 1100 | 拒绝 |
| fresh，按新组列表启动 | 1100 1900 | PID 204，1100 1900 | `Q` |

[附加组是进程凭据的一部分](https://man7.org/linux/man-pages/man7/credentials.7.html)。修改账号数据库不会回写已运行进程的凭据。仅从旧进程派生一个子进程也可能继承原组列表。本例用 [setpriv 的 --init-groups](https://man7.org/linux/man-pages/man1/setpriv.1.html) 按账号重新初始化组列表。前三次规则对照则显式指定了组 1900，与账号当时的组配置无关。

在有权限查看的 Linux 系统中，输入真正执行访问的进程 PID。看 [proc 状态字段](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html)中 `Gid` 的第四个数字（文件系统 GID）和 `Groups` 的附加组，再与节点数值 GID 比较。`id -G` 含主组，输出不一定与 `Groups` 逐字一致。

```sh
(
  printf '应用 PID：'
  IFS= read -r pid
  case "$pid" in ''|*[!0-9]*) exit 2 ;; esac
  grep -E '^(Uid|Gid|Groups):' "/proc/$pid/status"
)
```

不要拿当前终端的 `id` 替代服务进程的凭据。确认授权后，交互用户可重新建立登录会话。服务要检查启动身份和附加组配置，按维护流程重新启动并复核新进程。若组和模式已符合请求，继续查[应用看到的挂载选项](#组和权限都对为什么-nodev-挂载仍报-permission-denied)、目录搜索权限、ACL 和安全策略。不要用 `chmod 666` 掩盖原因。可[重跑权限实验](../routes/buildroot-qemu-linux.md#qemu-udev-权限实验)验证每个判断。

### 组和权限都对，为什么 nodev 挂载仍报 Permission denied

`ls -l` 能看到块设备，`stat` 也能读出正确的设备号，打开时仍可能被拒绝。检查**访问进程所在的挂载命名空间**，特别是设备路径所在挂载点有没有 `nodev`。只看自己终端里的 `mount` 可能漏掉这项限制。

在[同一次 QEMU 启动](../../tools/data/qemu-udev-access.txt)中，客体先创建私有挂载命名空间，在其中对 `/dev` 做两次对照，再回原命名空间复测。三个应用进程都是 UID 1100、主 GID 1100、附加组含 1900。每次都能看到 `254:0`、`root:1900`、`0640`，随后重新打开同一块只读虚拟盘。

| 串口标记 | 挂载命名空间编号 | `/dev` 的挂载选项 | 读取首字节 |
| --- | --- | --- | --- |
| `VIEW ro` | 4026532132 | `ro,relatime` | `Q` |
| `VIEW nodev` | 4026532132 | `ro,nodev,relatime` | 打开被拒，退出码 1 |
| `VIEW parent` | 4026531841 | `rw,relatime` | `Q` |

前两行只差 `nodev`。把 `/dev` 设为只读挂载（`ro`）后，应用仍能打开设备读取。加上 [nodev](https://man7.org/linux/man-pages/man8/mount.8.html) 后，[Linux 6.12.107 的 may_open](https://github.com/gregkh/linux/blob/v6.12.107/fs/namei.c#L3385-L3413) 对块设备和字符设备检查 `may_open_dev`，失败返回 `-EACCES`。第三行说明改动只作用于子命名空间。`rw` 也不能证明虚拟盘可写。

在有权限查看的系统上，输入仍在运行的应用 PID。下面只读检查应用和当前 shell 的视图，适用于本例中 `/dev/vda` 直接位于单一 `/dev` 挂载点的情况。

```sh
(
  set -eu
  printf '应用 PID：'
  IFS= read -r pid
  case "$pid" in ''|*[!0-9]*) exit 2 ;; esac
  for who in "$pid" "$$"; do
    printf 'PID %s ' "$who"
    readlink "/proc/$who/ns/mnt"
    awk '$5 == "/dev" {print $5, $6}' "/proc/$who/mountinfo"
  done
)
```

按 [mountinfo 字段说明](https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html)，第 5 列是挂载点，**第 6 列**才是该挂载点的选项。行尾的超级块选项可能仍显示 `rw`。若访问的是符号链接、单独挂载的设备文件或叠加挂载，先在目标视图定位实际生效的挂载点。没读到记录或两个命名空间编号不同，都不能单独断定有 `nodev`。若没有这项限制，再核对服务的设备访问策略和安全审计日志，保留原隔离设置。

## systemd 服务找不到设备，终端却能看到

如果 systemd 服务读不了设备，先分清两件事。**访问进程能解析到这个路径吗？能看到节点时，它获准打开设备吗？** 在同一次 [QEMU 启动记录](../../tools/data/qemu-systemd-access.txt)里，相同身份的服务对同一块虚拟盘报过两种错。

```text
dd: can't open '/dev/vda': Operation not permitted
dd: can't open '/dev/vda': No such file or directory
```

- 第一行来自看得到块节点的进程。先核对设备类型、设备号和[进程凭据](#用户已加组旧进程为什么还是没权限)，再对照服务的设备访问策略。`Operation not permitted` 单独出现无法证明由 systemd 拒绝。
- 第二行来自使用私有 `/dev` 的进程。先在服务自己的视图确认路径、挂载及链接目标，也要排除拼写错误和设备已经移除。不能从这行推出驱动加载失败。
- 遇到 [Permission denied](#设备节点存在却打不开为什么-devvda-报-permission-denied) 还要检查拒绝的是工具路径还是设备路径。三种报错在本例中都可能伴随非零退出码。

### DevicePolicy=auto 时 DeviceAllow 怎么影响设备读取

[六组服务](../routes/buildroot-qemu-linux.md#qemu-systemd-服务实验)顺序运行，均用 UID 1100、主 GID 1100 和附加组 1900。前后两组是重复基线。除 private 外，进程都看见同一个 devtmpfs 挂载和 `254:0`、`root:1900`、`0640` 的块节点。每组都重新打开设备，只读虚拟盘首字节。

| 组别 | DevicePolicy | DeviceAllow | PrivateDevices | 读回或打开错误 |
| --- | --- | --- | --- | --- |
| plain | auto | 空 | no | `Q` |
| filtered | auto | `/dev/null r` | no | Operation not permitted |
| closed | closed | 空 | no | Operation not permitted |
| allow | closed | `/dev/vda r` | no | `Q` |
| private | closed | `/dev/vda r` | yes | No such file or directory |
| again | auto | 空 | no | `Q` |

**plain 与 filtered** 只改变允许列表。按 [systemd 257 的 DevicePolicy 定义](https://www.freedesktop.org/software/systemd/man/257/systemd.resource-control.html#DevicePolicy=auto%7Cclosed%7Cstrict)，`auto` 在没有显式允许项时才默认允许所有设备。只列 `/dev/null r` 后，该组就读不到虚拟盘了。排查时不要只摘录 `auto`。

**closed 与 allow** 都使用 `DevicePolicy=closed`，只改变对虚拟盘的授权。该策略还允许一组标准伪设备，虚拟盘不在其中。[DeviceAllow](https://www.freedesktop.org/software/systemd/man/257/systemd.resource-control.html#DeviceAllow=) 中的 `r` 指读取。本例基于 cgroup v2，systemd 使用 eBPF 实施设备过滤。允许列表不能代替路径和文件权限检查，实际系统还需核对上级控制组与其他安全策略。

### PrivateDevices=yes 时设备节点去了哪里

对比 **allow 与 private**。两边都能查到 `DeviceAllow=/dev/vda r`，私有组的挂载命名空间编号却变了，`/dev` 从 devtmpfs 变为 tmpfs，里面没有 `vda`。[PrivateDevices](https://www.freedesktop.org/software/systemd/man/257/systemd.exec.html#PrivateDevices=) 为服务建立精简的 `/dev`，保留 `/dev/null` 等伪设备，并附带其他限制。允许读取某个设备不会把它的节点放进这个视图。末尾 again 仍能读到 `Q`。

这与 [nodev 挂载](#组和权限都对为什么-nodev-挂载仍报-permission-denied)有可测的区别。上一个实验里应用仍能 `stat` 到正确的设备号。在这里连块节点都看不到。仅凭挂载命名空间不同也不能断定路径缺失，要在访问进程内核实。保留隔离设置，先确认该服务是否确实需要直接操作设备。

### 服务显示 active，为什么 MainPID=0

在有权查看的系统上，输入实际系统服务名，例如 `sensor.service`。以下命令只查询[管理器属性](https://www.freedesktop.org/software/systemd/man/257/systemctl.html)。记录时保留单元名和采集时间。

```sh
(
  set -eu
  printf '系统服务名：'
  IFS= read -r unit
  case "$unit" in -*) exit 2 ;; *.service) ;; *) exit 2 ;; esac
  systemctl show "$unit" -p DevicePolicy -p PrivateDevices -p Result -p ActiveState -p MainPID -p ExecMainStatus
  systemctl show "$unit" --value -p DeviceAllow
)
```

在本例中，第二条命令查询空列表时不输出内容。实验脚本在查询成功后用 `DeviceAllow=none` 标记空列表，不能把这个标记写回单元文件。先排除单元不存在、属性不可用或查询失败。

六组均为 `Type=oneshot`，设置了 [RemainAfterExit=yes](https://www.freedesktop.org/software/systemd/man/257/systemd.service.html#RemainAfterExit=)。外层脚本记录 `dd` 的退出码后正常结束，所以即使 `READ rc=1`，仍有 `Result=success`、`ExecMainStatus=0`、`ActiveState=active` 和 `MainPID=0`。此时没有可以回查的主进程。要在下一次正常执行时从进程内部记录身份、挂载视图、节点和实际读回。常驻服务也要先确认执行 I/O 的是否是主进程，再[按实际 PID 比较挂载](#组和权限都对为什么-nodev-挂载仍报-permission-denied)。

## 设备重插后服务读不到数据

设备重插后重新打开旧路径也可能失败，即使原服务仍在运行。先追踪**这次读取用的是什么**。沿用旧文件描述符、按旧设备名重新打开、通过别名打开，可能有三个不同的结果。

[两组串口记录](../../tools/data/qemu-systemd-replug.txt)来自两次独立的 QEMU 启动。每组都拔下再接回同一块只读虚拟盘。两个服务都以 UID 1100、主 GID 1100 和附加组 1900 运行。控制脚本核对设备身份后重建 `/dev/lab-disk` 别名。拔盘前两个服务都能从别名读到首字节 `Q`。区分两组的操作只有一个，`reader` 在拔盘和重插之间是否关闭额外打开的文件描述符 3。

| 观察 | release 组，先关闭 | hold 组，保留到重插后 |
| --- | --- | --- |
| 重插前后名称和设备号 | `vda 254:0` → `vda 254:0` | `vda 254:0` → `vdb 254:16` |
| 同一次启动里的 `diskseq` | 1 → 2 | 1 → 2 |
| 原 `reader` 读旧描述符 | 已关，不读 | 偏移 0，读到 0 字节 |
| 两个原服务重新打开 `/dev/vda` | 都读到 `Q` | 都找不到路径 |
| 两个原服务通过别名重新打开 | 都读到 `Q` | `reader` 读到 `Q`，`scoped` 打开被拒 |
| 按相同配置重启 `scoped` 后读别名 | 读到 `Q` | 读到 `Q` |

### 重插后 vda 变成 vdb，怎么用 diskseq 核对

先找记录中的 `REMOVED`，确认原 sysfs 路径和节点都消失过。再比较接回后的 `DISK`。release 组名称和设备号都复用了，但 `diskseq` 仍从 1 变成 2。这个[磁盘序号](https://github.com/gregkh/linux/blob/v6.12.107/Documentation/ABI/stable/sysfs-block#L78-L87)由内核分配，某些设备更换后端也会更新它。只在同一次启动内比较，不要当成硬件序列号。这里的 `serial=LAB-Q` 是虚拟盘固定的教学标识。

在 Linux 6.12.107 中，VirtIO 块驱动[分配索引](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L1447-L1452)来[生成盘名和起始次设备号](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L1510-L1517)。[移除设备](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L1558-L1582)时注销磁盘并放下引用，等[最后的引用释放](https://github.com/gregkh/linux/blob/v6.12.107/block/genhd.c#L1443-L1459)才会走到[归还索引](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L864-L869)。hold 组的旧描述符仍引用原盘，新盘用了另一个索引。这个对照解释了本次差异，不能据此预测其他驱动的命名。

现场可在正常移除前和接回后分别执行下面的只读检查，输入实际整盘名，如 `vda`。先确认服务使用的别名指向哪个节点，再按该节点查。若内核没有 `diskseq`，保留设备事件和可核实的标识，不能仅凭同名推断设备连续存在。

```sh
(
  set -eu
  printf '整盘名：'
  IFS= read -r name
  case "$name" in ''|*[!a-zA-Z0-9_-]*) exit 2 ;; esac
  sys=/sys/class/block/$name
  test -d "$sys" && test ! -e "$sys/partition" || exit 1
  dev=$(cat "$sys/dev")
  printf 'dev=%s\n' "$dev"
  if test -r "$sys/diskseq"; then
    seq=$(cat "$sys/diskseq")
    printf 'diskseq=%s\n' "$seq"
  fi
)
```

### 旧文件描述符为什么读到 0 字节

`reader` 先单独打开描述符 3，首字节基线用另一次打开读取。下列三行摘自 hold 组，进程 PID 相同。旧路径已删除，描述符的[当前位置](https://man7.org/linux/man-pages/man5/proc_pid_fdinfo.5.html)仍为 0。

```text
GAP reader pid=172 fd=/dev/vda (deleted)
OFFSET fd=3 pos=0
READ reader old pid=172 path=fd3 rc=0 bytes=0 hex=
```

[已打开的描述符](https://man7.org/linux/man-pages/man2/open.2.html)不会随路径重建而转到新设备。这里 `rc=0` 是 BusyBox `dd` 的退出状态，`bytes=0` 才是实际输出长度。实验先把输出保存到客体内存文件，再用 `wc -c` 和 `od` 核对，避免把单个换行或零字节值误当成空输出。预期值是 `bytes=1 hex=51`。若缺少偏移记录，普通的[文件末尾](https://man7.org/linux/man-pages/man2/read.2.html)也能解释零字节。其他驱动还可能报 I/O 错误或阻塞。若要直接从描述符查磁盘实例，见 [BLKGETDISKSEQ](#打开设备后如何确认是同一块盘用-blkgetdiskseq-核对)。

### 设备别名没变，为什么 DeviceAllow 仍然拒绝

hold 组中两个服务使用同一个别名，节点属组 1900、模式 0640。原 `reader` 通过别名读到了 `Q`，原 `scoped` 却报告下面的错误。

```text
dd: can't open '/dev/lab-disk': Operation not permitted
```

`scoped` 的 [DevicePolicy](#devicepolicyauto-时-deviceallow-怎么影响设备读取) 为 `closed`，`DeviceAllow=/dev/lab-disk r`。systemd v257.13 [应用设备策略](https://github.com/systemd/systemd/blob/v257.13/src/core/cgroup.c#L1945-L1955)时，对这种路径[调用 stat 并取设备类型和主次设备号](https://github.com/systemd/systemd/blob/v257.13/src/core/bpf-devices.c#L367-L392)。别名从 `vda` 改指 `vdb` 后，管理器仍显示同一行配置，原进程对新设备号的读取没有自动获准。重启该实验服务后，新 PID 281 按相同配置读到了 `Q`。release 组设备号复用，重启前已能读，不能把重启当作通用修复。

现场先停用失效的句柄，核实新设备的身份和用途，再按授权策略重新打开并校验长度和内容。若同一节点仅受限服务打不开，保留失败时的 PID、[生效属性](#服务显示-active为什么-mainpid0)和设备号，确认[服务如何随设备启停](#拔掉设备后服务还在运行重插后服务没有重新启动)。不要仅靠旧路径重试或扩大允许范围。可用 [QEMU 重插实验](../routes/buildroot-qemu-linux.md#qemu-重插实验)复现两种结果。

## 拔掉设备后服务还在运行，重插后服务没有重新启动

如果是[第二个设备没有独立的服务进程](#插入第二个设备只启动一个服务)，先比较两次请求的单元名。重插后，看到服务仍然是 `active`，先核对这项服务的设计。常驻程序可以自己处理断开和重连。若约定每次接入都启动一个新进程，就要同时核对**谁启动它、谁停止它、新进程读到了哪次接入的数据**。如果新进程已经启动却打不开设备，转查[进程权限与设备视图](#systemd-服务找不到设备终端却能看到)。

[QEMU 串口记录](../../tools/data/qemu-systemd-lifecycle.txt)里，两个非 root 服务都只在启动时读一次 `/dev/vda`，随后保持运行。两次接入的设备号都是 `254:0`，这次启动内的 [diskseq](#重插后-vda-变成-vdb怎么用-diskseq-核对) 从 1 变成 2。对照 `UNIT` 的 PID 和 `APP` 的读回，试着只看最后一行状态，再看整段过程。

| 阶段 | sticky.service | bound.service |
| --- | --- | --- |
| 首次就绪 `live1` | PID 204 读到 `seq=1 byte=Q` | PID 203 读到 `seq=1 byte=Q` |
| 节点与 sysfs 路径都消失 `removed` | 仍为 PID 204 | 已停止，主进程号为 0 |
| 重插但未就绪 `gate2` | 仍为 PID 204 | 仍未运行 |
| 再次就绪 `live2` | active，仍只有第一次读回 | active，新 PID 316 读到 `seq=2 byte=Q` |

### BindsTo 和 After 为什么要一起看

两项服务都有 [`After=dev-vda.device`](https://www.freedesktop.org/software/systemd/man/257/systemd.unit.html#Before=)。它约束启动顺序，单靠它不会拉起服务，也不会在拔盘时让服务停止。`bound.service` 的 `[Unit]` 还配置了 [`BindsTo=dev-vda.device`](https://www.freedesktop.org/software/systemd/man/257/systemd.unit.html#BindsTo=)。两项配合，使服务只有在所绑定的设备单元活动时才能保持活动。设备消失时它随之停止。再次就绪时，设备对它的新启动请求才会产生第二次读回。

现场先在设备在位时记下实际的单元名，分别在拔出前、移除后、再次就绪后查询。下面用实验里的名字，只读取状态。

```sh
systemctl show dev-vda.device -p ActiveState
systemctl show sticky.service bound.service -p Id -p ActiveState -p MainPID -p After -p BindsTo
```

缺少移除时的快照，就从同一次启动的服务日志补查停止和启动记录。PID 可复用，长时间运行的系统还应核对调用标识、时间及应用对新设备的读回。若设计为常驻，检查断开时是否释放[旧描述符](#旧文件描述符为什么读到-0-字节)，以及重连后的第一条有效样本。

### SYSTEMD_READY=0 时节点已经出现，服务为什么没启动

先看 udev 数据库里的 `systemd` 标签以及就绪和启动属性。在设备存在时查询，例如本实验的虚拟盘。

```sh
udevadm info -q property /sys/class/block/vda
```

`gate1` 已有块节点，udev 数据库也已列出服务名，但 [`SYSTEMD_READY=0`](https://www.freedesktop.org/software/systemd/man/257/systemd.device.html#SYSTEMD_READY=) 让 systemd 仍把设备视为未接入，设备单元为 `inactive`。此时先查预期的就绪条件和后续事件。实验在客体内用标志文件模拟就绪，发出 `change` 后规则才把属性改为 1。`udevadm trigger --settle` 等待对应的 udev 事件处理完成，服务是否已读到数据还要看应用记录。

### SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空

[`SYSTEMD_WANTS`](https://www.freedesktop.org/software/systemd/man/257/systemd.device.html#SYSTEMD_WANTS=) 由带 `systemd` 标签的设备向指定服务发起启动请求。先查设备路径对应的单元，再沿 `Following` 找到主单元。以下命令可在设备就绪后执行。

```sh
systemctl show dev-vda.device -p ActiveState -p Wants -p Following
primary=$(systemctl show dev-vda.device --value -p Following)
if [ -n "$primary" ]; then
  systemctl show "$primary" -p ActiveState -p Wants
fi
```

在 `live1`，`dev-vda.device` 的 `Wants` 为空，`Following` 指向以 `sys-` 开头的设备单元。它的 `Wants` 里能找到两个服务。systemd v257.13 [按 sysfs 路径确定主单元](https://github.com/systemd/systemd/blob/v257.13/src/core/device.c#L943-L962)，[在主单元处理 udev 依赖](https://github.com/systemd/systemd/blob/v257.13/src/core/device.c#L706-L716)。若主单元也缺少请求，先核对规则命中、标签以及设备首次变为活动时的属性。已有依赖却没启动，再查服务状态、失败原因和日志。

**设备已经活动后才追加服务会怎样？** 按手册描述，只有设备首次变为活动时才会处理这些启动依赖。实验又发了一次 `change`，仅追加 `late.service`。它确实启动了，前两项服务的 PID 和读回次数均未变化。这与 [v257.13 的补偿逻辑](https://github.com/systemd/systemd/blob/v257.13/src/core/device.c#L583-L611) 一致。不要依赖其他版本也会补启动，更不能用重复的 `change` 保证重启。可在 [QEMU 服务自动启停实验](../routes/buildroot-qemu-linux.md#qemu-服务自动启停实验)里复核这次追加和下一次接入的区别。

## 两块盘同时插入，为什么后插的设备先就绪

两块盘同时插入时，先看到 `vda` 的内核事件，却只有 `vdb` 能读。先把**事件产生的先后**和**每个节点何时能被应用打开**分开看。

[并发实验记录](../../tools/data/qemu-udev-parallel.txt)里，两个 `add` 事件都进入了 udev 规则，先暂停在设置权限之前。两组使用相同的只读虚拟盘和相同的进程身份。只改变先让哪个事件继续。观察 `APP one` 后的两次实际读取。

| 时点 | 先完成序号小的事件 `earlier` | 先完成序号大的事件 `later` |
| --- | --- | --- |
| `pending` 两个节点都存在 | 都是 GID 0、0600，两次打开均被拒绝 | 同左 |
| `one` 仅一条规则处理完 | `vda` 已改为 GID 1900、0640，读到 A3。`vdb` 被拒绝 | `vdb` 已改为 GID 1900、0640，读到 B3。`vda` 被拒绝 |
| `both` 两个事件都处理完 | A3、B3 均读到 | 同左 |

`later` 组先出现 `DONE vdb seq=698`，再出现 `DONE vda seq=691`。这里的 `seq` 取自 Linux [给事件分配的 SEQNUM](https://github.com/gregkh/linux/blob/v6.12.107/lib/kobject_uevent.c#L601-L606)，中间可以夹着其他设备的事件。后插的设备先就绪，说明只按内核事件序号推断处理完成顺序会出错。它也不能代替[磁盘实例序号](#重插后-vda-变成-vdb怎么用-diskseq-核对)。只保留最终读数，就分不清两组。

### udevadm wait 和 udevadm settle 分别等什么

看见 `Timed out while waiting for udev queue to empty.`，先确定应用依赖哪些设备。两组的 `SETTLE one rc=1` 都来自一秒超时。此时指定的第一个节点已通过 `udevadm wait`，并且非 root 程序能读它，另一个事件还在等待放行。

| 需要的证据 | systemd 257 的检查 | 仍需确认 |
| --- | --- | --- |
| 目标设备已出现 | `udevadm wait --initialized=no --timeout=8 /dev/vda /dev/vdb` | `NODES rc=0` 时两个节点都存在，权限规则可能还没应用 |
| 指定设备都完成初始化 | `udevadm wait --timeout=8 /dev/vda /dev/vdb` | 只依赖一个设备就只列它。检查规则属性、节点权限和应用读回 |
| 当前 udev 队列已空 | `udevadm settle --timeout=1` | 其他设备也可能拖住队列。队列为空不能保证目标设备已到达 |
| 同时检查目标设备和队列 | `udevadm wait --timeout=8 --settle /dev/vda /dev/vdb` | 仍需核对应用实际打开了谁，是否得到完整样本 |

参见 systemd v257.13 的 [wait 逐设备判断](https://github.com/systemd/systemd/blob/v257.13/src/udev/udevadm-wait.c#L48-L96)与 [settle 队列判断](https://github.com/systemd/systemd/blob/v257.13/src/udev/udevadm-settle.c#L157-L174)。示例超时仅用于实验。旧系统先查本机 `udevadm wait --help` 是否支持相应参数。

### 设备节点有了但 udev 还没处理完，如何取证

在正常接入前启动监听，观察到目标事件后按 Ctrl+C 结束。对外分享前去掉序列号等标识。

```sh
udevadm monitor --kernel --udev --property --subsystem-match=block
```

- 按 `DEVPATH`、`ACTION` 和 `SEQNUM` 配对 KERNEL 和 UDEV 记录。只看到前者时，先核对是否从接入前就开始记录、是否漏收消息。两条记录时间接近也不能证明属于同一事件。
- 在应用报错时及对应 UDEV 事件后，分别核对 `ls -ln`、[实际进程的附加组](#用户已加组旧进程为什么还是没权限)及逐台读回。节点先出现、权限随后才改变，能解释为什么同一身份第一次打开被拒、稍后重试成功。
- 若要求每盘一个进程，继续查[服务实例名](#插入第二个设备只启动一个服务)。若同一个程序需要两台设备，查[设备作业与启动请求](#服务等待两块盘第二块盘晚到服务没启动)。

[QEMU 并发实验](../routes/buildroot-qemu-linux.md#qemu-并发实验)人为控制了两次完成顺序。它演示了排查方法，不能据此估算实板上乱序的概率或需要等待的毫秒数。

## 插入第二个设备只启动一个服务

两台设备只启动一个服务时，先查第二个设备实际请求的**完整服务名**。两个设备都请求 `shared.service` 时，systemd 只管理这一个同名单元。它已在运行，再请求启动它不会自动多出一个进程。若应用本来就负责多个设备，检查它是否发现并打开了第二个节点。若约定每盘一个进程，则要核对模板实例名、绑定对象和实际打开的路径。

[双盘实验记录](../../tools/data/qemu-systemd-multi.txt)中，A、B 依次接入后同时在线。两块盘各请求一次固定名称的服务和各自的读盘实例。看 `APP AB`，固定服务 PID 168 读到 A，两个实例 PID 167 和 224 分别读到 A 和 B。只看两条 udev 请求就断定启动了两个固定服务，会漏掉这个区别。

### systemd 多设备如何使用模板服务

下面是[客体规则](../../tools/qemu_systemd_multi.py)里同一个属性的三种写法，放在同一行做对照。它只匹配实验的 `vda` 和 `vdb`，不要在主机上安装。

```text
ENV{SYSTEMD_WANTS}+="shared.service reader@%k.service path@.service"
```

| 规则中的名字 | B 接入时 udev 数据库的 `REQUEST` | systemd 主设备单元的 `PRIMARY` |
| --- | --- | --- |
| `shared.service` | `shared.service` | 与 A 指向同一服务 |
| `reader@%k.service` | `reader@vdb.service` | `reader@vdb.service`，实例名为 `vdb` |
| `path@.service` | 仍是 `path@.service` | `path@sys-devices-…-block-vdb.service`，实例名来自转义后的 sysfs 路径 |

### %k 和 %i 在哪一步替换

[udev 的 %k](https://www.freedesktop.org/software/systemd/man/257/udev.html#%24kernel,%20%25k) 先取内核设备名。systemd 加载 `reader@.service` 时再把 [`%i`](https://www.freedesktop.org/software/systemd/man/257/systemd.unit.html#Specifiers) 换成实例名。下面摘出读盘模板中必须一起核对的几行。

```ini
[Unit]
BindsTo=dev-%i.device
After=dev-%i.device
[Service]
DeviceAllow=/dev/%i r
ExecStart=/bin/sh /reader %N %i
```

在 B 上，`%N` 是去掉后缀的 `reader@vdb`，脚本用第二个参数 `vdb` 打开 `/dev/vdb`。本例的 `%k` 只用于简单盘名。其他设备还要核对名称中的转义字符。

### 模板里的 %i 和 %I 能直接当路径吗

若改用[空实例模板](https://www.freedesktop.org/software/systemd/man/257/systemd.device.html#SYSTEMD_WANTS=)，systemd 会[从 sysfs 路径生成实例名](https://github.com/systemd/systemd/blob/v257.13/src/core/device.c#L552-L565)。看 B 的 `PATH seq=2`。短任务 `path@.service` 用第三个参数定位 `diskseq`，再将三个参数和序号一起写入日志。表中省略 PCI 地址中段。

| 说明符 | 记录字段和结果 | 可以怎样用 |
| --- | --- | --- |
| `%i` | `instance=sys-devices-…-virtio1-block-vdb` | 作为转义后的实例名，直接拼到 `/dev/` 下会找错节点 |
| `%I` | `unescaped=sys/devices/…/virtio1/block/vdb` | 反转义后没有开头的 `/`，作为路径使用会受工作目录影响 |
| `%f` | `sys=/sys/devices/…/virtio1/block/vdb` | 这里给出绝对 sysfs 路径，可查磁盘序号 |

[这些说明符](https://www.freedesktop.org/software/systemd/man/257/systemd.unit.html#Specifiers)取决于实例名的来源。若实例名只是 `vdb`，`%f` 展开为 `/vdb`，不会自动补出 `/dev/`。

### 拔掉一个设备另一个服务也停了

在双盘都在位时执行下面的只读查询，移除 A 后再查一次。实际排查请替换为现场单元名。若找不到设备的启动依赖，先沿 [Following 查看主设备单元](#systemd_wants-已设置为什么设备单元的-wants-为空)。

```sh
udevadm info -q property --property=SYSTEMD_WANTS /sys/class/block/vdb
systemctl show shared.service reader@vda.service reader@vdb.service \
  -p Id -p ActiveState -p MainPID -p BindsTo -p After -p DeviceAllow
```

- `shared.service` 虽然也受 B 请求，却只绑定 `dev-vda.device`。A 消失后，它和 `reader@vda.service` 一起停止。若 B 的实例也停止，先查它的 [BindsTo 和 After](#bindsto-和-after-为什么要一起看) 是否误写死为 A，再查服务日志。
- `reader@vdb.service` 绑定 `dev-vdb.device`，仍为 PID 224。控制程序在确认 A 已移除后才请求新读回，`APP B reader@vdb` 显示 `seq=2 byte=B`。若进程还在但读不到 B，检查打开路径和[设备允许列表](#devicepolicyauto-时-deviceallow-怎么影响设备读取)。缺少这次读回，只能确认服务状态。
- 换入 C 后，盘名 `vda`、设备号 `254:0` 和 `reader@vda.service` 都被复用。新 PID 340 读到 `seq=3 byte=C`，序列号从 `LAB-A` 变为 `LAB-C`。B 的原进程再次读到 B。现场要按用途核验设备身份，[diskseq](#重插后-vda-变成-vdb怎么用-diskseq-核对) 只区分本次启动中的磁盘实例。

可用 [QEMU 双盘实验](../routes/buildroot-qemu-linux.md#qemu-双盘实验)重跑四个阶段。这里验证了各次采样，不能推断采样之间一直没有中断。若服务从未启动，且需要两块盘一起就绪，先查[设备等待作业](#服务一直等设备先看-systemctl-list-jobs)。若进程都在却用错了参数，继续查[设备身份与配置选择](#交换接入顺序后读错配置)。

## 服务等待两块盘，第二块盘晚到服务没启动

两个设备单元现在都是 `active`，为什么应用仍没读数？先看**第一块盘到达时发出的启动请求还在不在**。对照[三组串口记录](../../tools/data/qemu-systemd-wait.txt)，两项服务执行同一段程序，必须读到 A3 和 B3 才算完成。A 请求 `only-a.service` 和 `either.service`，B 只请求 `either.service`。

| B 到达后，人工干预前 | `only-a` | `either` | 如何判断 |
| --- | --- | --- | --- |
| `in-time`，B 在作业超时前到达 | 读到 A3、B3 | 读到 A3、B3 | 只由 A 触发，也能等到 B 再执行 |
| `late`，设备作业已经超时 | `inactive`，没有执行记录 | 收到 B 的请求，读到 A3、B3 | B 可读，先查是否缺少新的启动请求 |
| `slow-app`，B 按时到达，故意让 `only-a` 卡在读取前 | `failed`，PID 223 已执行，未读回 | 读到 A3、B3 | 设备已就绪，继续查程序启动过程 |

### 服务一直等设备，先看 systemctl list-jobs

在第二块盘还没接入时，替换为现场单元名做只读查询。若作业已经结束，保留同次启动的日志和应用执行记录。最后一条适用于有 journal 的系统，最小实验客体直接看串口。

```sh
systemctl list-jobs --no-pager --full
systemctl show dev-vdb.device -p ActiveState -p Job -p JobTimeoutUSec -p JobRunningTimeoutUSec
systemctl show only-a.service -p Requires -p After -p Job -p TimeoutStartUSec -p ActiveState -p Result -p ExecMainPID
journalctl -b -u dev-vdb.device -u only-a.service -u either.service --no-pager
```

在 `in-time` 组，客体启动后 6.90 秒与 8.47 秒两次采样，设备作业 11 都是 `start:running`，服务作业 12 和 5 都是 `start:waiting`。等了超过一秒，两个服务的 `pids=none` 仍未改变。这里 `running` 描述设备作业，不能据此判断采样程序已运行。串口中的 `pids` 由程序入口逐次记录，`APP` 来自完成两次读取后的输出。重复显示同一 PID 的同一条记录只算一次执行。

### JobTimeoutSec 和 TimeoutStartSec 分别从何时计时

- 看到 `dev-vdb.device: Job dev-vdb.device/start timed out.`，核查设备单元的 [JobTimeoutSec](https://github.com/systemd/systemd/blob/v257.13/man/systemd.unit.xml#L1134-L1155)。本例在 `dev-vdb.device.d/timeout.conf` 的 `[Unit]` 段设为 8 秒，从作业入队开始计时。`JobRunningTimeoutSec` 从作业开始运行计时，若两者都有限制，先到的期限生效。设备作业超时后，`late` 组两个服务的等待作业都消失了，仍显示 `state=inactive result=success pids=none`。这里的 `success` 不能证明程序执行过。
- 看到 `only-a.service: start operation timed out. Terminating.`，核查服务的 [TimeoutStartSec](https://github.com/systemd/systemd/blob/v257.13/man/systemd.service.xml#L628-L637)。它限制服务自身的启动阶段。本例为 `Type=oneshot` 显式设了 1 秒，程序启动后故意等待 15 秒。进程被终止，留下 `only-a.service: Failed with result 'timeout'.`。把这个值调大无法延长前一组的设备作业期限。
- 现场还可能见到 [Timed out waiting for device](https://github.com/systemd/systemd/blob/v257.13/src/core/device.c#L1282-L1287) 和 [Dependency failed for](https://github.com/systemd/systemd/blob/v257.13/src/core/job.c#L644-L650)。前者指向设备等待，后者仅说明依赖失败，需要沿单元名查前面的原因。这两句来自源码，本次客体串口实际记录的是上面的[作业警告](https://github.com/systemd/systemd/blob/v257.13/src/core/job.c#L1118-L1125)。

### 服务等设备超时，为什么作业限时显示 infinity

服务等设备时，作业可能先排队，再开始运行。只看设备的 `JobTimeoutUSec=infinity` 会漏掉运行阶段的期限。按 [systemd 257.13 的单元默认值](https://github.com/systemd/systemd/blob/v257.13/man/systemd.unit.xml#L1143-L1153)，设备的 `JobRunningTimeoutSec` 默认取管理器的 `DefaultDeviceTimeoutSec`。对照上面的 `systemctl show`，以下是两组示例值，和实验中显式设置的 8 秒分开看。

| 设备的 `JobTimeoutUSec` | 同一设备的 `JobRunningTimeoutUSec` | 可以判断什么 |
| --- | --- | --- |
| `infinity` | `30s` | 从设备作业开始运行算起，等满 30 秒仍未完成就会超时。排队时间另算。 |
| `infinity` | `infinity` | 这两项都没有设期限。沿第一条超时日志查其他单元及其作业。 |

缺少第二列时，不能断定设备会无限等待。再看服务的类型，`Type=oneshot` [默认关闭启动超时](https://github.com/systemd/systemd/blob/v257.13/man/systemd.service.xml#L628-L637)，要从实际配置核实是否像实验一样另设了期限。

### 设备到齐后怎样恢复服务

[实验配置](../../tools/qemu_systemd_wait.py)中两个服务都有以下依赖。`Requires` 拉入两个设备单元，`After` 约束启动顺序。两者[配合使用](https://github.com/systemd/systemd/blob/v257.13/man/systemd.unit.xml#L665-L676)，让设备启动失败时依赖它的服务不会继续启动。

```ini
[Unit]
Requires=dev-vda.device dev-vdb.device
After=dev-vda.device dev-vdb.device
```

若第二块盘晚到服务没启动，查[主设备的 Wants](#systemd_wants-已设置为什么设备单元的-wants-为空)。实验让两个带 `systemd` 标签的设备都用 [SYSTEMD_WANTS](https://github.com/systemd/systemd/blob/v257.13/man/systemd.device.xml#L95-L109) 请求 `either.service`。B 首次就绪带来了新请求。`only-a.service` 只接收 A 的请求，超时后没有自动补跑。

对照 `MANUAL` 前后。`late` 组显式启动 `only-a` 后，PID 348 首次读到两块盘。`slow-app` 组解除延迟再启动，PID 从 223 换成 271 才读到 A3 和 B3。两组的 `either` 都没有多执行一次。两个服务都设了 `RemainAfterExit=yes`，成功退出后仍显示 `active`。现场重试前先确认操作能否安全重复，再核对新执行记录和逐台数据。

[QEMU 等待设备实验](../routes/buildroot-qemu-linux.md#qemu-等待设备实验)只验证固定顺序接入和一次性读取。若已开始读取才掉盘，检查[停服后留下的样本](#采样途中拔盘服务停止后还留下半条数据)和 [BindsTo 与 After](#bindsto-和-after-为什么要一起看)。盘序可能变化时还要[核对设备身份](#交换接入顺序后读错配置)。

## 交换接入顺序后读错配置

两块盘都能读，两个服务也都在运行，为什么换个顺序，校准值就用反了？先确认配置是跟随**设备**还是跟随**安装位置**。本例的增益属于设备。若项目要求按工位选择参数，要另核对端口拓扑和工位表。

为单独检查配置选择，[八组串口记录](../../tools/data/qemu-disk-identity.txt)来自一个同时核对两块盘的非 root 程序。这次未运行上一节的模板服务。只读盘 A 存着 `A3`，B 存着 `B3`。首字母是独立写入的教学标记，第二个字符是原始值 3。A 的增益为 2，B 的增益为 5。只交换接入顺序，比较同一次采样的两种计算。

| 接入顺序 | `vda`、`vdb` 分别读到 | 按盘名套用增益 `CONTROL` | 按核验后的身份选配置 `APPLY` |
| --- | --- | --- | --- |
| `ab` | A3、B3 | A 得 6，B 得 15 | A 得 6，B 得 15 |
| `ba` | B3、A3 | **B 得 6，A 得 15** | B 得 15，A 得 6 |

两种顺序下，两种算法的输出总和都是 21。只验总和或进程状态会漏掉错配。回归时逐台记录设备身份、原始输入、实际选中的配置和输出。先把输入固定，再交换顺序，核对 A 始终得到 6、B 始终得到 15。

### 盘符变了配置跟着错了，先查什么

盘符变化后，先把两次观察按设备身份对齐。这两次启动的 `vda` 都是 `254:0`、`diskseq=1`，却分别对应 A 和 B。Linux 6.12.107 的 VirtIO 块驱动[分配索引](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L1447-L1451)后[生成盘名](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L1510)，[磁盘序号](#重插后-vda-变成-vdb怎么用-diskseq-核对)也不能跨启动认盘。按盘名启动的[模板服务](#systemd-多设备如何使用模板服务)能分开两个进程，应用仍需选择正确的配置。

在有权查看的系统上，用实际节点替换示例盘名。下面只查属性和链接，不读磁盘内容。`serial=<>` 表示成功读到空值，属性文件不存在或读取报错要单独记录。对外分享前用一致的代号替换序列号及含标识的路径。

```sh
for disk in vda vdb; do
  sys=/sys/class/block/$disk
  printf '%s\n' "$disk"
  for key in dev diskseq serial; do
    value=$(cat "$sys/$key") || continue
    printf '%s=<%s>\n' "$key" "$value"
  done
  udevadm info -q property "$sys" | sed -n '/^ID_SERIAL=/p; /^DEVLINKS=/p'
done
for link in /dev/disk/by-id/virtio-*; do
  [ -L "$link" ] || continue
  printf '%s -> %s\n' "$link" "$(readlink -f "$link")"
done
```

### 磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接

看到 `REJECT reason=duplicate applied=0`，先逐盘列出声明了这个名字的设备。`duplicate` 组两块盘的 `serial` 和 `ID_SERIAL` 都是 `LAB-A`。两个节点均可读，`/dev/disk/by-id/virtio-LAB-A` 却只能指向一块盘。这次记录中两次查询都指向 `/dev/vdb`。按 [udev 的 SYMLINK 规则](https://www.freedesktop.org/software/systemd/man/257/udev.html#SYMLINK1)，未指定链接优先级时归属未定义。不要据此推断最后插入的盘一定获胜。

本实验只取 [systemd v257.13 的 VirtIO 规则](https://github.com/systemd/systemd/blob/v257.13/rules.d/60-persistent-storage.rules.in#L57-L58)中适用于整盘的部分。`ID_SERIAL` 取自 `serial`，别名又取自 `ID_SERIAL`。三者一致仍可能是同一个错误的延续。`swapped` 组两块盘的序列号互换，属性和别名都自洽，对照独立写入的 A、B 标记才发现问题，程序报告 `REJECT reason=marker applied=0`。

### 设备序列号为空，还是 ID_SERIAL 被规则改写了

| 观察 B 盘 | 应用给出的拒用原因 | 先查哪一层 |
| --- | --- | --- |
| `missing` 组出现 `serial=none id=none link=none` | `REJECT reason=missing` | 本例未给 B 设置序列号。[驱动读取标识](https://github.com/gregkh/linux/blob/v6.12.107/drivers/block/virtio_blk.c#L890-L910)也可能返回空值。保留读取结果，先核对设备是否提供标识。 |
| `unknown` 的原始值和属性都是 `LAB-X` | `REJECT reason=unknown` | 链接存在，但配置表没有这台设备。核对登记记录，不给它套默认增益。 |
| `property` 的原始值是 `LAB-B`，却有 `ID_SERIAL=LAB-X` | `REJECT reason=property` | 后续规则改写属性时，`DEVLINKS` 仍列出 `virtio-LAB-B`，用新属性却查不到 `virtio-LAB-X`。核对赋值和链接创建的先后顺序。 |
| `noalias` 的原始值和属性都是 `LAB-B`，却有 `link=none` | `REJECT reason=link` | 本例后续规则移除了别名。检查别名生成条件和进程的设备视图。 |

`devlinks` 记录 udev 为该设备登记的别名，`id` 是 `ID_SERIAL` 属性，`link` 只表示按该属性查到的别名目标。`link=none` 不能证明没有其他链接。[QEMU 设备身份实验](../routes/buildroot-qemu-linux.md#qemu-设备身份实验)约定两台设备都通过核对才应用增益。现场要按业务要求处理冲突，不能把可改写的序列号或教学标记当成身份认证。若核对期间发生热插拔，丢弃本次观察，重新确认设备实例和实际读回。

## 核对身份后换盘，设备号没变却读错盘

应用给 A 选了增益 2，下一次采样结果仍是 6。能据此确认采到了 A 吗？看[换盘记录](../../tools/data/qemu-fdseq.txt)里的 `CONTROL data=B3 gain=2 result=6`。应用重新打开了旧路径，设备号没变，拿到的却是 B 的原始值 3。沿用 A 的增益便会算出 6，用 B 的增益 5 才会得到 15。

[QEMU 换盘实验](../routes/buildroot-qemu-linux.md#qemu-换盘实验)在 A 的首次正确读回与下次采样之间换入 B。先看 `ARM`，判断换盘时应用是否还持有原描述符，再看 `RETRY` 之后的记录。

| 下次采样用什么 | 打开对象的设备号和磁盘序号 | 为什么拒用旧配置 |
| --- | --- | --- |
| `before-open` 重新打开 `/dev/vda` | 仍是 `254:0`，期望 1，实际 2 | [核对打开对象的序号](#打开设备后如何确认是同一块盘用-blkgetdiskseq-核对)，在读取前发现已换盘。 |
| `after-open` 保留 A 的描述符 | 仍是 `254:0`，期望和实际都是 1。B 在 `vdb 254:16` | 旧描述符仍指向 A，[从偏移 0 读到零字节](#换盘后读到零字节)。 |

### 打开设备后如何确认是同一块盘，用 BLKGETDISKSEQ 核对

打开设备后再按路径查 sysfs，查到的是此刻路径对应的实例。要判断手中的描述符是否仍对应同一块盘，查询对象也得换成描述符。[客体 C 程序](../../tools/qemu_fdseq.c)用 `ioctl(fd, BLKGETDISKSEQ, &seq)` 查询实际打开的对象。Linux 6.12.107 的[接口参数](https://github.com/gregkh/linux/blob/v6.12.107/include/uapi/linux/fs.h#L205)是 `__u64` 的地址，[内核从该块设备所属的磁盘取序号](https://github.com/gregkh/linux/blob/v6.12.107/block/ioctl.c#L579-L580)。

1. 确定配置时保存本次启动内的[磁盘序号](#重插后-vda-变成-vdb怎么用-diskseq-核对)。实验在读取 `serial` 和设备号前后各查一次 `diskseq`，有变化就放弃。现场还要验证[身份是否唯一可信](#磁盘序列号重复为什么-devdiskby-id-仍有链接)。
2. 打开后用 `fstat` 确认是块设备并记录 `st_rdev`，再比较序号。若出现 `REJECT reason=changed applied=0`，关闭描述符并重新识别。不能只把期望值更新为 2，继续用 A 的参数。
3. 在**同一描述符**上读取完整样本，复查序号和内容标记，最后才计算。若内核不支持查询、调用出错或证据不一致，停止本次计算。按路径另开一次读取会重新引入换盘的机会。

### 换盘后读到零字节

先区分 `bytes=0` 和读到一个值为零的字节。`after-open` 用 [pread](https://man7.org/linux/man-pages/man2/pread.2.html) 显式从偏移 0 请求两个字节，排除了上次读取推进偏移的影响。原对象的序号仍为 1，但 `READ offset=0 bytes=0`，没有可供计算的样本。保留旧数据或把缺失值填成 0 都会掩盖此次失败。

Linux 6.12.107 [删除磁盘](https://github.com/gregkh/linux/blob/v6.12.107/block/genhd.c#L643-L676)时会[把容量设为 0](https://github.com/gregkh/linux/blob/v6.12.107/block/genhd.c#L588-L603)。[块设备读取路径](https://github.com/gregkh/linux/blob/v6.12.107/block/fops.c#L740-L756)在起点已达到设备大小时返回 0。这解释了本次 `REJECT reason=short applied=0`。其他时序也可能遇到错误，需记录返回值，失败时保留 `errno`。

两组都要看到重新识别 B、打开新描述符、完整读回并得到 `APPLY data=B3 gain=5 result=15`。这些检查只覆盖此次采样。序号不能跨启动认盘，也不能区分同盘的不同分区，前后核对不保证后续写入期间设备仍在。

## 采样途中拔盘，服务停止后还留下半条数据

**先核对样本是否完整，再核对它属于哪一轮。** 采样途中拔盘，服务即使已经停止，文件里也可能有半条新数据，或者一条完整的旧数据。两者都不能当成本轮读数。

看[客体串口记录](../../tools/data/qemu-systemd-sample.txt)。每轮先读 `vdb`，再读 `vda`，各取一个字节。`1:BA` 表示第 1 轮先读到 B，再读到 A。同一进程把相同的字节分两次写入 `direct` 和 `pending`，只有两次读取都成功且标记符合预期，才用 `pending` 替换 `current`。下表每一格都从对应路径重新打开读取。

| 观察时点 | 直接写的 `direct` | 完整后替换的 `current` | 临时文件 `pending` |
| --- | --- | --- | --- |
| 第 1 轮完成 `baseline` | `1:BA` | `1:BA` | 无 |
| 第 2 轮刚读完 B，尚未拔盘 `paused` | `2:B` | `1:BA` | `2:B` |
| 拔掉 A，服务停止 `stopped` | `2:B` | `1:BA` | 无 |
| 换入 C，第 3 轮刚读完 B `resumed` | `3:B` | `1:BA` | `3:B` |
| 第 3 轮完成 `completed` | `3:BC` | `3:BC` | 无 |

### 两块盘采样只读到一半，怎样丢弃不完整样本

若两块盘采样只读到一半，先找最后一次成功读取。第 2 轮只见 `READ round=2` 读到 B。拔盘前 `direct` 已经露出 `2:B`，即使系统能立即停服，也无法收回读者可能已读到的内容。

- **停服**。在[实验单元](../../tools/qemu_systemd_sample.py)里，`BindsTo` 和 `After` 都列出两台设备。[systemd 257.13 的绑定语义](https://github.com/systemd/systemd/blob/v257.13/man/systemd.unit.xml#L715-L732)解释了 A 消失后为什么服务从 `active` 变成 `inactive pid=0`。这条状态只说明服务已停。
- **丢弃**。只让读者打开 `current`。单写者在同一目录组装一条样本，读写失败就放弃临时文件。本例在 [ExecStopPost](https://github.com/systemd/systemd/blob/v257.13/man/systemd.service.xml#L547-L560) 中检查临时文件是否存在，记录 `DISCARD pending=2:B uid=1100` 后删除它。再看 `VIEW stopped pending absent`，才知道本次清理完成。不能依靠停服钩子处理突然断电。
- **拒用**。停服后同时检查下面两行。`partial` 表示格式不完整，`stale` 表示格式完整但轮次已旧。若消费者不知道期望轮次，即使读到完整的 `1:BA`，也无法判断有没有漏掉第 2 轮。

```text
VIEW stopped direct value=2:B verdict=partial
VIEW stopped current value=1:BA verdict=stale
```

让采集请求和结果带相同的轮次标识，跨重启还要[区分会话](#采集进程重启后读到旧样本)。若业务允许沿用上一条，显式标注来源和时间，避免把旧样本算进本轮统计。

### 设备重插后如何恢复采样

设备重插后先确认是否允许替换件参与采样。本例允许 C 替换 A。两块盘都用 [SYSTEMD_WANTS](#systemd_wants-已设置为什么设备单元的-wants-为空) 请求 `sampler.service`。客体清掉未完成的第 2 轮请求，换盘后给新进程下发第 3 轮请求，从 B 重新读起。不能沿用上次读到的 B 来拼接 C。

在有 systemd 的现场系统上替换单元名和盘名，分别在移除前、移除后和重新接入后查询。节点消失时对应的 `diskseq` 可能已不可读，保留报错并对照同次启动的服务状态和应用记录。

```sh
systemctl show sampler.service -p ActiveState -p MainPID -p BindsTo -p After
for d in vda vdb; do
  printf '%s ' "$d"
  cat "/sys/class/block/$d/diskseq"
done
```

实验中 `vda` 的磁盘序号从 1 变成 3，`vdb` 保持 2。PID 169 停止后，PID 231 以 UID 1100 在**同一轮**读到序号 2 的 B 和序号 3 的 C。只有 `3:BC` 而缺少第 3 轮读 B 的记录，不能排除复用了旧值。现场还要在[同一个已打开的块设备描述符上核对身份](#核对身份后换盘设备号没变却读错盘)，不能仅凭路径和当前的 sysfs 快照关联两次读数。

### 文件已替换，为什么仍读到旧样本

文件已替换，消费者却仍读到旧样本时，先查它何时打开文件。对照 `VIEW completed current value=3:BC verdict=fresh` 和 `VIEW completed held-fd value=1:BA verdict=stale`。两次读取都发生在替换之后。后者用的是替换前打开、从未读取的 fd 3。它仍指向旧文件，回到文件开头也不会切换到新文件。要获取新样本，重新打开 `current`，一次打开读完整条，再核对轮次。

只验证文件替换时，在 Linux 主机的 shell 中就能复现。预期输出 `path=3:BC held=1:BA`。这里手工写入两条示例记录，不涉及设备或服务。

```sh
(
  set -eu
  d=$(mktemp -d)
  printf '%s' '1:BA' > "$d/current"
  exec 3< "$d/current"
  printf '%s' '3:BC' > "$d/pending"
  mv "$d/pending" "$d/current"
  path=$(cat "$d/current")
  held=$(cat <&3)
  exec 3<&-
  printf 'path=%s held=%s\n' "$path" "$held"
  rm "$d/current"
  rmdir "$d"
  test "$path" = '3:BC' && test "$held" = '1:BA'
)
```

[BusyBox 1.37.0 源码包](https://deb.debian.org/debian/pool/main/b/busybox/busybox_1.37.0.orig.tar.bz2) 的 `coreutils/mv.c` 第 137 行先调用 [rename(2)](https://man7.org/linux/man-pages/man2/rename.2.html)。本例在同一目录中成功替换时，路径指向新文件，已经打开的描述符不变。跨挂载点复制没有这个保证。实验只观察客体 `/run` 中的文件可见性，掉电持久性还要考虑[文件和父目录的同步](https://man7.org/linux/man-pages/man2/fsync.2.html)及目标存储实测。

[重跑 QEMU 采样实验](../routes/buildroot-qemu-linux.md#qemu-采样实验)。这里控制的是两次读取之间的拔盘，没有测试单次 I/O 进行中拔盘或多写者竞争。

## 采集进程重启后读到旧样本

**第 1 轮的结果是哪个进程写的？** 若轮次从 1 重新计数，即使消费者已[重新打开文件](#文件已替换为什么仍读到旧样本)，上次运行留下的完整文件也能通过轮次检查。

重启后序号重复，先分清采集进程分配的轮次和内核分配的[磁盘序号](#打开设备后如何确认是同一块盘用-blkgetdiskseq-核对)。要查前者，可以在隔离环境保留旧文件，分别在新进程第一次读设备前、读完后查看文件。

[会话串口记录](../../tools/data/qemu-systemd-session.txt)来自同一次 QEMU 启动。两块只读盘的序列号和 `diskseq` 都没变，读数始终是 `A3B3`。把重启前后的两次服务运行简记为 X、Y，表中只写出结果文件的前两个字段。

| 检查时点 | 消费者期望 | 文件内容 | 只比轮次 | 只比会话 | 两者都核对 |
| --- | --- | --- | --- | --- | --- |
| 首次读完 `original` | X:1 | X:1 | 通过 | 通过 | 接受 |
| 新进程还没采样 `restarted` | Y:1 | X:1 | 误收 | 拒绝 | 上次运行 |
| 副本去掉会话号 `stripped` | Y:1 | `:1` | 误收 | 拒绝 | 归属未知 |
| 新进程读完两块盘 `renewed` | Y:1 | Y:1 | 通过 | 通过 | 接受 |
| 等待第 2 轮 `next` | Y:2 | Y:1 | 拒绝 | 误收 | 上一轮 |
| 第 2 轮读完 `completed` | Y:2 | Y:2 | 通过 | 通过 | 接受 |

### 服务重启后读到旧数据，先核对 InvocationID

服务重启后读到旧数据，先从服务管理器获取这次运行的 `InvocationID`，再与采集程序启动时记录的 `$INVOCATION_ID` 核对。在使用 systemd 的系统上，替换示例单元名后只读查询。

```sh
systemctl show collector.service -p ActiveState -p MainPID -p InvocationID
```

[systemd 257.13 的环境变量说明](https://github.com/systemd/systemd/blob/v257.13/man/systemd.exec.xml#L3818-L3826)规定，单元从非活动进入启动中或活动状态时分配一个新的 128 位随机标识。同一轮服务运行中的进程共享它。记录中 `UNIT restart` 的[调用标识属性](https://github.com/systemd/systemd/blob/v257.13/man/org.freedesktop.systemd1.xml#L2130)与新 `APP` 行的 32 个十六进制字符一致。本次重启后主进程从 168 换成 197，两次查询都显示 `ActiveState=active`，但新进程读盘前 `current` 仍属于 X。PID 可能复用，不能单独充当会话号。

```text
DECISION restarted round_only=accept session_only=reject verdict=old-session
DECISION stripped round_only=accept session_only=reject verdict=missing-session
```

1. **发请求时保存期望值**。消费者从管理器取得 Y，自己指定第 1 轮。不要从待验证的文件抄出 Y。若单元未运行、查不到标识或两端对不上，就保留为待确认。
2. **请求和完成信号也要区分会话**。[实验程序](../../tools/qemu_systemd_session.py)故意保留 X 的请求与完成文件。新进程只等 `ask.Y.1`，读完两块盘、替换 `current` 后才创建 `done.Y.1`。单用 `done.1` 会把上次完成当成本次完成。
3. **验收时重新核对**。一次打开读完整条，检查格式、预期会话和轮次，再对照同一进程本轮两次 `READ`。若读取期间服务可能重启，复查当前运行标识，发生变化就作废重试。两次查询之间仍可能有竞争，要求验收与重启互斥时须由控制程序串行处理。

### systemctl reload 和 restart 有何区别

排查旧样本时，先看服务有没有经历一次完整的停止和启动。以下操作由[QEMU 会话实验](../routes/buildroot-qemu-linux.md#qemu-会话实验)在客体内执行。

- [systemctl restart](https://github.com/systemd/systemd/blob/v257.13/man/systemctl.xml#L475-L486) 停止再启动运行中的服务，本例从 X 变为 Y。
- [systemctl daemon-reload](https://github.com/systemd/systemd/blob/v257.13/man/systemctl.xml#L1477-L1490) 让管理器重新读取单元文件并重建依赖。本例主进程和 Y 都没变，`MARK ExecReload=absent` 表示没有观察到服务的重载标记。
- [systemctl reload](https://github.com/systemd/systemd/blob/v257.13/man/systemctl.xml#L455-L470) 请求服务重载自身配置。本例的 [ExecReload](https://github.com/systemd/systemd/blob/v257.13/man/systemd.service.xml#L476-L490) 只写标记。辅助进程 250 也拿到 Y，主进程仍为 197。该标记只能证明命令执行过，无法证明新配置生效或采样完成。

### 同一会话里读到上一轮结果

同一会话里读到上一轮结果，先核对请求号。即使服务重载成功，调用标识也区分不了 Y 内的两次请求。

```text
DECISION next round_only=reject session_only=accept verdict=old-round
DECISION completed round_only=accept session_only=accept verdict=accept
```

第 2 轮开始前，文件还是 `Y:1:A3B3`。直到看到第 2 轮对两块盘的读取与 `Y:2:A3B3` 才能接受。只有同一会话内的轮次不重复，这个判据才成立。

### 主进程没重启，子进程重启后序号重复

采集子进程重启后序号重复，**即使会话和局部轮次都对得上，也可能读到上个子进程的结果**。看[同一份记录](../../tools/data/qemu-systemd-session.txt)末尾的两行 `WORKER`。主进程 197 依次启动两个子进程，每个只采一次就退出。它们都继承 Y，局部计数都从 1 开始。主进程给它们分配的请求号分别是 3 和 4。

子进程 273 已退出、287 尚未读盘时，比较上一次采样生成的两种记录。

| 文件 | 检查时用的期望值 | 实际读到 | 后果 |
| --- | --- | --- | --- |
| `local` 用子进程自己的计数 | Y:1 | `Y:1:A3B3` | `collision` 误收请求 3 的旧值 |
| `current` 用主进程的请求号 | Y:4 | `Y:3:A3B3` | `protected` 拒用，继续等请求 4 |

```text
DECISION collision round_only=accept session_only=accept verdict=accept
DECISION protected round_only=reject session_only=accept verdict=old-round
```

这里第一行的 `accept` 是故意保留的反例。再往下，必须看到 287 在第 4 轮重新读两块盘、父进程记录 `RETURN parent=197 request=4 status=0`，以及 `replaced` 读到 `Y:4:A3B3`。把请求号从发起方传给子进程，写入结果并原样返回，重试时不要复用未决的编号。

实验中的子进程串行执行、正常退出。若允许旧任务晚到，还要[防止它覆盖较新的结果](#并行采样时旧数据覆盖新数据)。会话和请求号只能关联请求与结果，不能证明传感器产生了新值，也不能保证结果只消费一次。

## 并行采样时旧数据覆盖新数据

发现旧结果覆盖新结果，先对齐[请求发出和结果发布两条时间线](../routes/time-and-dataflow.md#画时间线)。假设服务一直运行，两个写者先后接下请求 9、10，读数都是 `A3B3`。若 10 已经发布，9 才来替换文件，晚完成的请求覆盖了新样本。消费者即使每次重新打开文件，也可能先读到 10，再读到 9。

本例只维护一个“最新结果”文件。**同一会话内，只有通过校验且请求号更大的结果才能替换它**。请求号由发起方单调分配，不回绕。它表示发起顺序，不能用来推断传感器的实际取样时间。若每条结果都要保留，应另用队列或逐条存储。

在 Linux 主机运行[双写者实验](../../tools/sample_publish.py)。从仓库根目录执行下面的命令，单独下载时去掉 `tools/`。只需 Python 3 标准库和支持 `flock` 的本地临时目录。读数是合成的，进程、锁和文件替换在主机上实际执行。无需 QEMU 或设备权限。

```sh
python3 tools/sample_publish.py
```

两个写者各自准备独立的临时文件。看到两行 `READY` 的 PID 不同、`snapshot=8` 相同后，对照两组 `ORDER`。父进程用管道逐个放行，每次等写者返回就重新打开两个文件读回。

| 放行顺序 | `split` 分开加锁 | `current` 锁内重读、比较并替换 |
| --- | --- | --- |
| 9 先，10 后 | 8 → 9 → 10 | 8 → 9 → 10 |
| 10 先，9 后 | 8 → 10 → 9 | 8 → 10 → 10 |

### 采样序号倒退，先检查再替换为什么还会回退

两个写者都先检查再替换，仍出现采样序号倒退时，先查两步之间有没有解锁。反例 `split` 的两次操作都持锁，但写者 9 依据的是第一次加锁时看到的 8。等它再次拿到锁时，10 已经发布。[os.replace](https://docs.python.org/3.12/library/os.html#os.replace) 在同一目录成功替换路径时具有原子性，**此前对 8 的比较不在这个原子操作内**。

```text
STEP request=10 split=10 seen=8 action=publish current=10
STEP request=9 split=9 seen=10 action=stale current=10
```

第二行的 `seen=10` 是写者 9 在正确路径上拿锁后重新读出的值。它拒绝旧结果，`current` 留在 10。现场可在每次提交时记录会话、请求号、锁内读到的已发布号、替换结果和消费者读回值。只知道最后读到了 9，无法判断 10 是从未发布，还是发布后被覆盖。

1. 锁外完成采集和耗时处理。每个写者在目标目录独占自己的候选文件，写完并关闭。
2. 所有写者分别打开同一个[独立锁文件](#flock-加在结果文件上为什么失效)，取得排他锁。**持锁期间才打开 `current`**，核对当前会话、请求号、记录完整性及候选与请求的对应关系。按整数比较，按字符串排序会把 `10` 排到 `9` 前面。
3. 只有请求号严格更大才替换，替换成功后才能报告发布成功。比较和替换之间始终持锁。基线文件缺失或损坏时本实验报错退出，不能猜成 0。服务换代还要单独核对[会话归属](#采集进程重启后读到旧样本)。

### flock 加在结果文件上为什么失效

把 `flock` 加在结果文件 `current` 或单独的 `publish.lock` 上，区别在哪里？在 `LOCK` 对照中，同一进程先打开被测路径并持有排他锁，分别在替换结果前、替换后、释放原锁后独立打开该路径，用 `LOCK_EX | LOCK_NB` 试锁。每次探测后都关闭第二个描述符。

```text
LOCK target=current before=blocked same_inode=0 after=acquired released=acquired
LOCK target=publish.lock before=blocked same_inode=1 after=blocked released=acquired
```

- `before` 都被阻止。替换 `current` 后，第一行的 `same_inode=0` 表示旧描述符与该路径现在指向不同文件。旧锁仍在，另一个打开者却能拿到新文件上的锁。
- 第二行始终锁住独立文件，替换结果后仍被阻止，到原锁释放才成功。不要在每次解锁时删除锁文件，否则同一路径又可能指向另一个文件。

Linux 的 [flock(2)](https://man7.org/linux/man-pages/man2/flock.2.html) 把锁关联到内核的打开文件描述（open file description）。`dup` 复制的描述符和 `fork` 继承的描述符都引用原来的打开文件描述，共享同一把锁。做对照时要[独立打开](https://man7.org/linux/man-pages/man2/open.2.html)。[重命名](https://man7.org/linux/man-pages/man2/rename.2.html)不会让已打开的描述符改指新文件。本例依赖所有写者遵守同一锁约定，不覆盖网络文件系统、断电恢复或实板时序。

### 新请求失败后还能发布旧结果吗

新请求失败后，能否发布较早的结果取决于业务如何定义“最新”。实验另起一组，已发布到 8，把合成记录 `Y:10:A3B3` 的请求号删掉，只留下 `Y::A3B3`。这里用 Y 代表本次会话。这条记录无法关联请求，不能把已发布号推进到 10。

```text
CHECK request=10 seen=8 action=invalid current=8
CHECK request=9 seen=8 action=publish current=9
CHECK request=9 seen=9 action=duplicate current=9
```

9 虽然发得早，仍比 8 新，所以可以发布一次。若业务规定一旦发出 10 就撤销 9，则需要在同一互斥范围内维护最新发出的请求号和撤销状态。本例没有实施这种策略。

### 写者异常退出，没收到确认能直接重试吗

写者异常退出后，没收到确认不代表替换失败。先核对同一会话下的请求号。脚本最后两组都从 8 开始，子进程准备发布 9，在替换前或替换成功后仍持锁时调用 [os._exit(23)](https://docs.python.org/3.12/library/os.html#os._exit)，跳过 Python 清理和成功确认。23 是实验自选的退出码。

```text
EXIT point=before code=23 lock=acquired pending=1 seen=8 retry=publish current=9
EXIT point=after code=23 lock=acquired pending=0 seen=9 retry=duplicate current=9
```

写者退出后锁还在吗？本例中锁文件由子进程独立打开，退出时最后一个引用关闭，父进程两次都能重新取得锁。若其他进程继承了同一打开文件描述并保留引用，且没有显式解锁，锁仍可能存在。先查[谁持有同一把锁](#flock-加在结果文件上为什么失效)。

**拿到锁不能证明上一次发布成功。** 临时文件可能被清理，两组最终的 `current=9` 也一样。要区分两组，看重试时在锁内重新打开结果文件读出的 `seen`。

- `seen=8` 时，9 尚未发布。本例重新准备相同结果，保留原请求号，再发布一次。不要直接沿用可能没写完的临时文件。
- `seen=9` 时，9 已经发布。重复提交不再替换文件。若已推进到 10，也应拒绝迟到的 9，但仅凭 10 无法知道 9 是否曾经发布。

这里能重试的前提是同一请求对应同一份不可变结果。重新读传感器可能得到不同的数据，不能沿用 9 冒充重发。该实验只中断一个进程，主机内核和文件系统仍在运行，不验证掉电持久性或外设操作恰好执行一次。

## 修复后验证

保留修改前后的内核、DTB、模块和根文件系统版本，按同一启动方式重启并保存完整日志。核对实际设备树与 binding、设备及 `driver` 链接、probe 和供应者状态；对要求设备节点的接口核对设备号、节点、所有权及权限。以目标设备规定的已知输入输出验证功能，并覆盖重启及原先延迟依赖就绪场景；按项目预定次数和时间记录失败与结果。未复现或缺少目标板观察时保持待复核。**本页无实板证据**，模拟不证明目标系统正常。
