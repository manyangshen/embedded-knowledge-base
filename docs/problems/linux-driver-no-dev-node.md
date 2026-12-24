---
id: ekb-doc-000195
title: Linux 驱动启动后没有设备节点
entity_type: doc
content_form: 操作指南
aliases: ["Linux 驱动未创建设备节点", "Linux 驱动没有设备节点", "设备节点不出来", "driver链接缺失", "设备节点不见", "/dev 找不到设备", "dev 下面找不到设备"]
keywords: ["Linux", "驱动", "设备节点", "/dev", "设备树", "compatible", "probe", "probe推迟", "probe defer", "probe deferred", "-517", "EPROBE_DEFER", "regulator未就绪", "依赖未就绪", "设备节点不出来", "driver链接缺失", "模块未加载", "devtmpfs", "udev", "driver", "绑定", "dev下面", "dev 下面", "/dev 找不到", "找不到设备", "进系统", "能进系统", "没有节点", "设备节点不见", "我的设备", "启动后", "用户空间", "设备节点缺失"]
domain: ["嵌入式开发"]
lifecycle: ["学习", "调试", "验证", "维护"]
user_tasks: ["分层定位 Linux 驱动不绑定或设备节点缺失"]
depth: 实践
platforms: ["嵌入式 Linux；具体板卡与内核未知"]
versions:
  - component: "目标内核、设备树与根文件系统"
    scope: "未知"
sources:
  - location: "docs/deep/linux-driver-model.md"
    note: "设备、驱动、probe 和用户接口的解释；目标版本需另核对"
  - location: "02-进阶知识/设备树编写与调试.md"
    note: "运行时设备树与绑定检查"
  - location: "docs/problems/linux_boot_log_diag.py"
    note: "合成日志的主机分支演示"
verification_level: simulated
verification:
  status: 待复核
  basis: "正文记录合成日志输入及主机脚本实际输出；无实板证据"
updated: "2026-12-24"
relations: [{"type": "prerequisite", "target": "ekb-doc-000189", "evidence": "零基础正向路径：设备匹配、probe 和设备接口"}]
---

# Linux 驱动启动后没有设备节点

先确认这个驱动的接口设计确实要求 `/dev` 节点：网络设备通常使用网络接口，其他子系统也可能仅提供 sysfs 等接口。没有节点本身不能证明驱动未绑定，节点存在也不能证明硬件正常。保存板卡、内核配置及版本、实际 DTB、模块、根文件系统版本和完整启动日志。

## 零基础正向路径

**Bootloader → 内核 → 设备树 compatible → 驱动 probe → devtmpfs/udev 节点**。Bootloader 装载并传入内核和硬件描述；内核从实际设备树及总线创建相应设备，驱动注册后按总线规则匹配 compatible；匹配后 probe 获取资源并初始化，成功绑定后，只有提供相应设备接口及设备号的驱动才可能产生 `/dev` 节点。devtmpfs 可创建设备节点，udev 可处理事件、命名和权限；具体取决于系统配置。打开节点前还要确认所属接口及访问权限。可沿[驱动模型](../deep/linux-driver-model.md#逐层确认设备绑定)、[设备树从硬件到运行节点](../../02-进阶知识/设备树编写与调试.md#从硬件连接到运行节点)和[驱动资源时序](../../02-进阶知识/嵌入式Linux驱动模型入门.md#匹配到解绑的资源时序)理解。

## 故障反向路径

从应用报错和预期节点倒查：先确认设备接口、路径及权限；再查驱动注册的设备号、`/sys/bus/<总线>/devices/<设备>/driver` 链接和 probe 日志；若设备无绑定则查匹配、模块与资源供应者；若设备本身不存在则查运行时设备树、父总线及内核；最后对照 Bootloader 实际加载的内核、DTB 和启动参数。不同内核及总线路径、日志和可用命令可能不同，下面 `<总线>`、`<设备>` 是待替换占位符，不可原样执行。

## 分支判据

板子能进系统后，在 dev 下面或 /dev 找不到我的设备、没有节点、设备节点不见，先确认设备接口是否应有设备节点，再从用户空间倒查绑定和启动过程。设备节点缺失或找不到设备需按下表分层取证。

probe推迟（probe deferred、`-EPROBE_DEFER` 或 `-517`）、regulator未就绪和其他依赖未就绪都应沿供应者与资源引用检查；设备节点不出来或 driver链接缺失时也要先区分未绑定与节点创建问题。

| 观察及判据 | 下一步 |
| --- | --- |
| `dmesg` 首条相关错误出现在内核启动或父总线初始化前；实际内核、DTB 与构建不一致 | 保存 Bootloader 启动输出、启动参数、内核版本和 DTB 来源/散列，核对实际加载映像、父总线及节点 `status`。没有日志并不证明代码未执行。 |
| `/sys/bus/<总线>/devices/<设备>` 不存在 | 核对所选总线、运行中的 `/proc/device-tree`、节点状态和父总线是否创建；不能只看源码 DTS。 |
| 设备存在但 `driver` 链接不存在 | 比较运行时 compatible 与驱动匹配表及 binding；核对模块是否注册，并检查 probe 返回。绑定规则按总线和内核版本确定。 |
| compatible 不匹配 | 比较运行时字符串列表及顺序与目标驱动的匹配表、对应硬件 binding；修正实际加载的 DTB 或正确驱动，不能随意伪造硬件标识。 |
| 日志 `-EPROBE_DEFER`（通常数值为 `-517`） | 检查内核支持时的 `/sys/kernel/debug/devices_deferred` 和首次资源错误；核对供应者是否绑定、时钟、稳压器及引用。可能重试，不应把延迟直接当永久失败。 |
| 驱动为模块且未加载或未自动加载 | 先区分内建与模块：核对目标配置、`lsmod`、`modinfo` 的别名/依赖、`/sys/bus/.../modalias`、模块与内核版本及用户空间热插拔机制；`lsmod` 看不到内建驱动。 |
| probe 报其他错误 | 记录首个失败资源及错误码，追查供电、时钟、复位、中断、地址、依赖和驱动自身失败路径。 |
| `driver` 链接存在且 probe 成功，但应有的 `/dev` 节点缺失 | 先确认驱动是否注册对应字符/块设备及设备号，查看对应 `/sys/class` 的 `dev`；检查 `mount` 中 devtmpfs、内核配置与挂载位置，再查 udev 是否运行及事件和规则。节点存在却 `Permission denied` 时用 `ls -l`、用户组和规则核对权限；权限问题与缺节点不同。 |

例如现场可保存 `dmesg`、`ls -l /sys/bus/<总线>/devices/<设备>/driver`、运行时 compatible 和实际模块状态。命令的权限及日志文字因系统而异；不存在 `driver` 链接是未绑定的状态观察，不足以独立判断是哪种原因。

## 合成日志与主机模拟

以下是**合成日志和人工状态摘要，不是实板日志**。真实内核未必打印这些英文标记；[脚本](linux_boot_log_diag.py)接受标准输入或文件，识别摘要中的明确线索，支持同时报告多项，无法凭日志缺失推断模块未加载。无法识别时提示补证；文件读取失败退出 2。脚本不读取真实 sysfs，也不证明设备状态。

2026-12-02 在仓库根目录使用 Python 3.13.5 实际运行，以下四条命令均退出 0（每条输出末行相同）：

```sh
printf '%s\n' 'sysfs: compatible mismatch; driver link absent' | python3 docs/problems/linux_boot_log_diag.py
printf '%s\n' 'dmesg: probe error -EPROBE_DEFER; driver link absent' | python3 docs/problems/linux_boot_log_diag.py
printf '%s\n' 'sysfs: module not loaded; driver link absent' | python3 docs/problems/linux_boot_log_diag.py
printf '%s\n' 'dmesg: probe success; sysfs: driver link present; /dev node missing' | python3 docs/problems/linux_boot_log_diag.py
```

```text
设备树匹配层：compatible 不匹配。下一步：比较运行中设备树、目标驱动匹配表及绑定文档。
驱动 probe 层：探测被延迟。下一步：检查 deferred 设备列表及电源、时钟等供应者和引用。
驱动加载层：模块未加载。下一步：核对内建配置、模块版本、modalias 和自动加载机制。
用户接口层：probe 成功但 /dev 节点缺失。下一步：确认驱动是否应创建节点，再查设备号、devtmpfs 和 udev。
以上是文本线索，需结合实际设备、时间和系统状态核实；多项线索可能并存。
```

上述四行分别是四次运行的首行，最后一行为每次的共同末行。合成状态中的 `driver link` 是人工摘要，不能代替实际符号链接检查。

## 修复后验证

保留修改前后的内核、DTB、模块和根文件系统版本，按同一启动方式重启并保存完整日志。核对实际设备树与 binding、设备及 `driver` 链接、probe 和供应者状态；对要求设备节点的接口核对设备号、节点、所有权及权限。以目标设备规定的已知输入输出验证功能，并覆盖重启及原先延迟依赖就绪场景；按项目预定次数和时间记录失败与结果。未复现或缺少目标板观察时保持待复核。**本页无实板证据**，模拟不证明目标系统正常。
