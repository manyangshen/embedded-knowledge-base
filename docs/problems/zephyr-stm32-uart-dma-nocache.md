---
id: ekb-doc-000199
title: STM32F7 升级 Zephyr 后 UART DMA 接收缓冲区 nocache 报错
entity_type: doc
content_form: 案例
aliases: ["Rx buffer should be placed in a nocache memory region", "Zephyr STM32F7 UART DMA", "Zephyr 升级串口 DMA 缓冲区报错", "串口接收缓冲区需要放在非缓存内存"]
keywords: ["STM32F7", "STM32H7", "Zephyr", "3.6.0", "3.7.0", "3.7.0-rc1", "UART", "串口", "DMA", "异步接收", "缓冲区", "nocache", "D-Cache", "CONFIG_DCACHE", "CONFIG_NOCACHE_MEMORY", "堆崩溃"]
requires: ["DMA", "D-Cache"]
domain: ["嵌入式开发"]
lifecycle: ["迁移", "调试", "验证"]
user_tasks: ["核对升级后的 UART DMA 缓冲位置", "区分缓存报错和堆崩溃"]
depth: 实践
platforms: ["STM32F7，Zephyr 3.6.0 至 3.7.0-rc1；具体配置须核实"]
versions:
  - component: "Zephyr"
    scope: "上游报告从 3.6.0 迁至 3.7.0-rc1；发布说明为 3.7.0"
sources:
  - location: "https://github.com/zephyrproject-rtos/zephyr/discussions/75032"
    note: "报告、回答及报告者后续反馈"
  - location: "https://github.com/zephyrproject-rtos/zephyr/pull/70503"
    note: "驱动与测试修改的上游 PR"
  - location: "https://docs.zephyrproject.org/3.7.0/releases/release-notes-3.7.html"
    note: "3.7.0 Drivers / Serial 与 SoC / ARM 说明"
verification_level: source-listed
verification:
  status: 待复核
  basis: "上游公开材料及主机检索；未在目标板复现或验证"
updated: "2026-12-03"
relations:
  - type: prerequisite
    target: ekb-doc-000193
    evidence: "缓存与 DMA 所有权见正文链接"
---

# STM32F7 升级 Zephyr 后 UART DMA 接收缓冲区 nocache 报错

## 零基础短路径

RAM 是存数据的地方，CPU 的 D-Cache 是部分 RAM 内容的高速副本；UART 接收时 DMA 可以绕过 CPU 把字节写到 RAM。若 CPU 仍读旧缓存行，或脏缓存行后来覆盖 DMA 写入，就可能看到不一致的数据。缓冲区是 DMA 和 CPU 交接的那段 RAM，普通 `malloc()` 只说明获得 RAM，不能证明其地址不可缓存、DMA 可达或生命周期足够。不可缓存区能避免该路径的 D-Cache 副本问题；仍要检查 DMA 可达性、所有权和长度。进一步阅读 [DMA 缓存与所有权](dma-cache-stale-data.md)。

## 上游现象与证据

- [讨论 #75032 原始问题和已采纳回答](https://github.com/zephyrproject-rtos/zephyr/discussions/75032)：报告者的 STM32F7 从 Zephyr 3.6.0 升到 **3.7.0-rc1**（页面标题写 3.7.1-rc1，以正文为准），使用异步 UART、`malloc()` RX 缓冲，看到 `Rx buffer should be placed in a nocache memory region`，随后出现堆边界损坏断言及随机崩溃。回答指出该 STM32 异步路径使用 DMA，驱动当时不自行维护缓存一致性，开启 D-Cache 时检查缓冲位置；建议关闭 D-Cache 或采用非缓存区。
- [讨论中 RobMeades 的 2024-06-26 后续反馈](https://github.com/zephyrproject-rtos/zephyr/discussions/75032)：报告者关闭 D-Cache 后确认**报错消失**；但**崩溃仍存在**，贴出 Zephyr heap `free_chunk` 路径的 bus fault 并称会另行调试。没有给出该崩溃根因或最终修复，不能称关闭缓存解决了堆损坏，也不能断言两者同因。
- [PR #70503 的描述与合并记录](https://github.com/zephyrproject-rtos/zephyr/pull/70503)：2024-05-13 合入；开启 D-Cache 时检查 STM32 异步 DMA 缓冲是否位于不可缓存内存，测试也将 DMA 缓冲放入该区域。这是检查和内存放置约束，不是任意缓冲的自动缓存维护。
- [Zephyr 3.7.0 发布说明：Drivers / Serial](https://docs.zephyrproject.org/3.7.0/releases/release-notes-3.7.html#drivers-and-sensors)：STM32 F7/H7 在 DMA 缓冲位于不可缓存段时支持开启 `CONFIG_DCACHE` 的异步 DMA UART；`uart_stm32` 增加缓冲区缓存属性识别。SoC 的 ARM 条目还提到在兼容系列启用 D-cache；不能据此假定所有板或版本的最终配置一致。

## 迁移核对表

1. **范围**：记录芯片具体型号、板卡、Zephyr 精确版本和驱动源码/补丁；原案例是 F7、3.6.0→3.7.0-rc1。3.7.0 发布说明提 F7/H7；其他系列或新版需检查对应驱动、内存映射及配置，不直接推广。先确认 UART 实际走异步 DMA；轮询/中断非 DMA、无 D-Cache 或硬件一致路径不能直接套用本案例。
2. **最终配置**：对比构建目录 `build/zephyr/.config` 的 `CONFIG_DCACHE`、`CONFIG_NOCACHE_MEMORY`、UART 异步及 DMA 相关选项；查 `build/zephyr/zephyr.dts` 中 UART DMA 通道、内存区域以及相关 chosen/区域定义，查实际版本的 Kconfig 依赖和驱动。`prj.conf` 没写不代表最终关闭。核对 MPU 属性、链接脚本、map 和 SoC 手册中 DMA 可访问的 RAM；配置开关本身不保证每个缓冲自动进入正确区域。
3. **地址与生命周期**：在调用 `uart_rx_enable()` 及每次 `uart_rx_buf_rsp()` 前记录实际指针、长度、结束地址（防溢出）、分配来源和释放时间；用 map/ELF 区段及链接符号、运行时 MPU 属性和内存映射核对完整范围落在非缓存且该 DMA 可访问区。动态分配地址不能只看静态 map；确认后续缓冲同样满足要求，且直到驱动释放事件前不重用或释放。TX 也要按该版本驱动检查其约束。
4. **处理**：按实际板卡和 Zephyr 版本的 nocache 区域、链接及 MPU 方案放置 DMA 缓冲，核对大小、对齐、DMA 可达性及 API 生命周期；参考 PR 测试，不盲抄其他板的区域定义。临时关闭 D-Cache 可做对照，但有性能影响，也不证明崩溃已解决。改动后重复原负载并核对接收序号、校验、DMA/缓冲事件及错误计数。

## 分支判据与对照测量

在可控测试环境保持固件、输入序号与校验、波特率和负载一致，分别记录 D-Cache 开启时正确放置于已核实非缓存区与关闭 D-Cache 的运行；对照保留缓存开启的原配置（若驱动拒绝，记录返回值，切勿强行绕过检查），记录每次地址/属性、API 返回、DMA 事件、丢包、堆断言或 fault 栈与复现次数。必要时反复交替运行并记录时序差异。若仅原可缓存配置触发驱动报错，符合驱动检查；若合法非缓存区和关闭缓存均不再出现数据异常，支持缓存路径解释，但变更可能影响时序，仍需验证。若两种合法配置下相同堆崩溃仍出现，应独立查 DMA 写入范围、越界、缓冲生命周期、重复释放、并发和 fault 现场；这支持其他原因而非证明具体根因。若症状随负载变化或结果不一致，继续缩小变量，不能直接下结论。

只有“串口偶发丢字节”时先走[串口分层排查](uart-layer-loss.md)，逐层比较线上、外设、DMA/中断、缓冲与应用计数；无 D-Cache 或非 DMA 接收同样先查相应路径。测试方案是建议，本文没有实际板级测量。

## 继续验证与回归

[缓存一致性实验](../deep/cache-coherency.md#验证实验)解释 CPU 与 DMA 何时可能看到不同内容；[版本差异工具](../../skills/version-diff-migration/SKILL.md)可对比受支持的配置语法，但不能替代源码和最终配置核对。[原始报错与非 DMA 反例验收](../../eval/route-regression-queries.md#zephyr-stm32-uart-dma-迁移案例)检查检索是否回到本案例；[自动适用性测试](../../assistant/tests/test_case_applicability.py)检查明确否定必要条件时的排除。
