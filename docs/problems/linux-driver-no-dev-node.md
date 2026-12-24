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
sources:
  - location: "tools/data/qemu-virtio.txt"
    note: "两次虚拟机启动的串口输出，含主机标记和客体观测"
  - location: "docs/deep/linux-driver-model.md"
    note: "设备、驱动、probe 和用户接口的解释；目标版本需另核对"
  - location: "02-进阶知识/设备树编写与调试.md"
    note: "运行时设备树与绑定检查"
  - location: "docs/problems/linux_boot_log_diag.py"
    note: "合成日志的主机分支演示"
  - location: "docs/problems/linux_device_check.py"
    note: "Linux 6.18.64 下只读比较类设备号与节点，未访问外设"
verification_level: simulated
verification:
  status: 待复核
  basis: "探测线索来自合成日志，另有当前 Linux 主机设备号与节点对照、QEMU 虚拟块设备启动实测。未进行目标板回归"
updated: "2026-12-24"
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

probe推迟（probe deferred、`-EPROBE_DEFER` 或 `-517`）、regulator未就绪和其他依赖未就绪都应沿供应者与资源引用检查；设备节点不出来或 driver链接缺失时也要先区分未绑定与节点创建问题。

| 观察及判据 | 下一步 |
| --- | --- |
| `dmesg` 首条相关错误出现在内核启动或父总线初始化前；实际内核、DTB 与构建不一致 | 保存 Bootloader 启动输出、启动参数、内核版本和 DTB 来源/散列，核对实际加载映像、父总线及节点 `status`。没有日志并不证明代码未执行。 |
| `/sys/bus/<总线>/devices/<设备>` 不存在 | 核对所选总线和父总线是否创建。设备树平台另查运行中的 `/proc/device-tree` 和节点状态；不能只看源码 DTS。 |
| 设备存在但 `driver` 链接不存在 | 按总线比较设备标识和驱动匹配表。设备树平台核对 compatible 及 binding。再查驱动是否注册和 probe 返回值。 |
| compatible 不匹配 | 比较运行时字符串列表及顺序与目标驱动的匹配表、对应硬件 binding；修正实际加载的 DTB 或正确驱动，不能随意伪造硬件标识。 |
| 日志 `-EPROBE_DEFER`（通常数值为 `-517`） | 检查内核支持时的 `/sys/kernel/debug/devices_deferred` 和首次资源错误；核对供应者是否绑定、时钟、稳压器及引用。可能重试，不应把延迟直接当永久失败。 |
| 驱动为模块且未加载或未自动加载 | 先区分内建与模块：核对目标配置、`lsmod`、`modinfo` 的别名/依赖、`/sys/bus/.../modalias`、模块与内核版本及用户空间热插拔机制；`lsmod` 看不到内建驱动。 |
| probe 报其他错误 | 记录首个失败资源及错误码，追查供电、时钟、复位、中断、地址、依赖和驱动自身失败路径。 |
| `driver` 链接存在且 probe 成功，但应有的 `/dev` 节点缺失 | 先确认驱动是否注册对应字符/块设备及设备号，查看对应 `/sys/class` 的 `dev`；检查 `mount` 中 devtmpfs、内核配置与挂载位置，再查 udev 是否运行及事件和规则。节点存在却 `Permission denied` 时用 `ls -l`、用户组和规则核对权限；权限问题与缺节点不同。 |

例如现场可保存 `dmesg`、`ls -l /sys/bus/<总线>/devices/<设备>/driver`、运行时 compatible 和实际模块状态。命令的权限及日志文字因系统而异；不存在 `driver` 链接是未绑定的状态观察，不足以独立判断是哪种原因。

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

第二条核对命令预期退出 1。要实际启动，按[两次启动实验](../routes/buildroot-qemu-linux.md#qemu-两次启动实验)准备工具和客体文件。此例验证到块节点可见和设备号一致，未验证文件系统挂载或读写。这里的空盘也没有根文件系统。若系统仍在等待根盘，还没进入可执行上述检查的用户空间，转查[根盘和串口启动](../routes/buildroot-qemu-linux.md#buildroot-串口登录)。

## 修复后验证

保留修改前后的内核、DTB、模块和根文件系统版本，按同一启动方式重启并保存完整日志。核对实际设备树与 binding、设备及 `driver` 链接、probe 和供应者状态；对要求设备节点的接口核对设备号、节点、所有权及权限。以目标设备规定的已知输入输出验证功能，并覆盖重启及原先延迟依赖就绪场景；按项目预定次数和时间记录失败与结果。未复现或缺少目标板观察时保持待复核。**本页无实板证据**，模拟不证明目标系统正常。
