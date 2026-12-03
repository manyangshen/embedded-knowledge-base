---
id: "ekb-doc-000117"
title: "嵌入式学习与求职知识库"
entity_type: "doc"
content_form: "参考"
aliases: ["嵌入式学习求职知识库"]
keywords: ["嵌入式学习与求职知识库", "嵌入式知识库", "故障", "STM32", "LED", "测试"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅嵌入式学习与求职知识库"]
depth: "实践"
platforms: ["通用"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "README.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: simulated
verification: {"status": "待复核", "basis": "主机运行 README 排障模拟，证据见 docs/stage19-host-verification.md；仅覆盖模拟输入"}
updated: "2026-12-02"
relations: []
---
# 嵌入式学习与求职知识库

第六轮任务路径、闭环判断和已知缺口见[验收审计](索引/验收审计.md)。

第五轮新增 [STM32实验包](02-进阶知识/STM32实验包.md)、[模拟面试套题](04-面试题库/模拟面试套题.md) 与 [症状索引](05-问题速查/症状索引.md)。

从自己的目标进入：

| 读者 | 入口 | 第一个成果 |
| --- | --- | --- |
| 零基础 | [什么是嵌入式](00-宝宝教学/什么是嵌入式.md) → [点亮第一个LED](00-宝宝教学/点亮第一个LED.md) | 独立编译、烧录并解释 LED 闪烁 |
| 有 C 和 STM32 基础、准备求职 | [高频题速记卡](04-面试题库/高频题速记卡.md) → [项目深挖](04-面试题库/项目深挖.md) | 用证据讲清一个项目和一次故障 |
| 正在做项目 | [智能环境监测仪](03-企业级项目全流程/端到端示例项目-智能环境监测仪.md) → [模板集](03-企业级项目全流程/模板集.md) | 建立需求、设计、测试与发布记录 |
| 正在查故障 | [问题速查](05-问题速查/README.md) → [故障排查模板](05-问题速查/故障排查模板.md) | 记录复现、测量、修复和回归 |

## 三条学习路径

时间是建议投入节奏，不是完成保证；按自己的基础调整。每阶段留下可复现的笔记。

### 零基础：6 周

1. 第 1 周：[嵌入式](00-宝宝教学/什么是嵌入式.md)、[单片机](00-宝宝教学/单片机是什么.md)和 [C 语言最小集](00-宝宝教学/C%20语言最小够用集.md)；能解释变量、循环与 GPIO。
2. 第 2 周：[点灯教程](00-宝宝教学/点亮第一个LED.md)；完成接线、构建、烧录和一次故障记录。
3. 第 3 周：[数字电路](01-基础知识/数字电路.md)、[模拟电路](01-基础知识/模拟电路.md)及[数据手册](00-宝宝教学/看懂数据手册的方法.md)；画出 LED 电流回路。
4. 第 4 周：[STM32 外设](02-进阶知识/STM32外设全解.md)和[通信协议](02-进阶知识/通信协议.md)；理解 GPIO、定时器及 I2C。
5. 第 5 周：按[示例项目](03-企业级项目全流程/端到端示例项目-智能环境监测仪.md)搭建方案，记录配置、现象和实测值。
6. 第 6 周：执行项目测试与回归，整理[项目深挖模板](04-面试题库/项目深挖模板.md)，讲出设计取舍及未解决问题。

### 求职冲刺：2 周

- 第 1 周：复习 [C](04-面试题库/C语言.md)、[STM32](04-面试题库/STM32.md)、[通信](04-面试题库/通信协议.md)、[RTOS](04-面试题库/RTOS.md)；每天口述并补足薄弱原理。
- 第 2 周：用[项目深挖模板](04-面试题库/项目深挖模板.md)整理真实贡献和测试证据；从[故障链](索引/知识图谱.md)练习定位、原理及追问。

### 项目落地

[需求与追踪](03-企业级项目全流程/端到端示例项目-智能环境监测仪.md) → [选型](03-企业级项目全流程/方案选型.md) → 原理图与 PCB → 固件 → 测试、发布与维护；各阶段复制[模板集](03-企业级项目全流程/模板集.md)，用实测证据关闭需求。

## 边界与使用方式

本库是学习、项目设计和排障的导航与示例，不替代具体器件的数据手册、参考手册、勘误、板卡原理图及实际验证；型号、电气极限、工具界面和供应情况可能变化。示例项目是教学方案，测试结果需自行取得；不保证所有硬件兼容、参数达标、量产合规或通过面试。安全及产品认证需按适用要求独立评估。

[全局索引](索引/全局索引.md)列出文档，[知识图谱](索引/知识图谱.md)连接学习链与故障链，[学习路线图](索引/学习路线图.md)提供补充。提交贡献时请说明平台、版本和验证结果，检查相对链接，勿提交密钥或未经许可的资料。

## 目录导航

[入门](00-宝宝教学/README.md) · [基础](01-基础知识/README.md) · [进阶](02-进阶知识/README.md) · [项目](03-企业级项目全流程/README.md) · [面试](04-面试题库/README.md) · [故障](05-问题速查/README.md) · [开源](06-开源项目索引/README.md) · [国产芯片](07-国产芯片/README.md) · [工具](08-工具链与调试/README.md) · [索引](索引/README.md)

## v2 第 1 阶段入口

- [研究资料](research/README.md)：查看调研范围、来源和设计决策。
- [知识模型](docs/knowledge-model.md)：了解实体、元数据及关系的组织规则。
- [覆盖矩阵](docs/coverage-matrix.md)：查看各领域现状、证据与待补缺口。
- [诊断路径](docs/diagnosis/README.md)：按症状进入分支排查与验证方案。
- [评测框架](eval/README.md)：了解题集、执行方式和评分口径。
- [ID 登记表](docs/id-registry.md)：查询文档及诊断实体的稳定 ID 和路径。
- [阶段交付核查表](docs/stage1-checklist.md)：查看交付要求、核查方法和结果。

## v2 第 2 阶段成果

14 个领域各新增 4 篇专题，共 56 篇；另有 10 篇深度文档、4 条新诊断路径和 71 条来源索引。领域文档、深度文档与诊断路径的领域及 ID 可在[全局索引](索引/全局索引.md)查询。

- 深度文档包括[中断与 DMA](docs/deep/interrupt-and-dma.md)、[OTA 与掉电一致性](docs/deep/ota-power-loss-consistency.md)等，[10 篇完整清单](索引/全局索引.md#v2-第-2-阶段深度文档)涵盖中断、缓存、RTOS、通信、启动、OTA、低功耗、异常及 Linux 驱动。主机示例的 GCC 验证范围见各文。
- [来源索引](sources/README.md)：按 14 域查阅 71 条原始资料入口。
- 新诊断路径：[设备运行数小时后重启](docs/diagnosis/device-random-reboot.md)、[偶发 HardFault](docs/diagnosis/hardfault-intermittent.md)、[I2C 偶发 NACK 或总线挂死](docs/diagnosis/i2c-nack-bus-hang.md)、[低功耗唤醒后外设异常](docs/diagnosis/low-power-wake-peripheral.md)。
- [更新后的覆盖矩阵](docs/coverage-matrix.md)与[阶段 2 交付核查表](docs/stage2-checklist.md)：查看评级依据、剩余缺口及检查结果。


## v2 第 3 阶段成果

- [Skills 索引](skills/README.md)：12 个任务技能，提供输入、脚本、示例及运行记录。
- [工作流索引](workflows/README.md)：6 条跨阶段协作流程，连接技能、检查点和交付证据。
- [项目索引](projects/README.md)：4 个教学项目，涵盖传感器节点、故障注入、电机控制与联网网关，提供主机构建与测试记录。
- [助理使用说明](assistant/README.md)：提供关键词检索、串口排障模拟和栈分析工具入口。仓库根目录执行：

```sh
python3 assistant/assistant.py search '串口偶尔丢字节' --top 3
python3 assistant/assistant.py demo-troubleshoot
python3 assistant/assistant.py tool stack-analysis --input assistant/examples/03-tool-stack/input.su --out /tmp/stack-report.txt
```

主机样例和模拟不代表目标硬件验证；详见[阶段 3 交付核查表](docs/stage3-checklist.md)及[覆盖矩阵](docs/coverage-matrix.md)。

## v2 第 4 阶段入口

- [评测结果](eval/results-2026-12-02.md)：检索、排障、Skill 及回归的结果与证据边界。
- [覆盖报告](docs/coverage-report.md)：统计口径、领域成熟度、剩余缺口与保留集隔离说明。

## v2 第 8 阶段入口

- [三条先修路线](docs/routes/README.md)：从电路与信号、程序与硬件、时间与数据流选择学习顺序，并按现象反查原理。
- [I2C 提速后偶发读错](docs/problems/i2c-speedup-read-errors.md)：从波形、上升时间和事务证据选择下一步检查。
- [全局变量在 main() 前如何初始化](docs/problems/global-init-before-main.md)：理解启动初始化、段和加载与运行地址。
- [串口连续接收时数据丢在哪一层](docs/problems/uart-layer-loss.md)：按外设、搬运、缓冲和应用等层的计数定位丢失。
- [路线独立验收](eval/route-acceptance-2026-12-03.md)：查看六个案例的验收方法、判据和结果。
- [阶段 8 批次日志](docs/batch-log-2026-12-03.md)：追溯各批次改动、测试及证据边界。

## v2 第 10 阶段入口

- [DMA 完成后 CPU 偶尔读到旧数据](docs/problems/dma-cache-stale-data.md)：按数据方向、缓存维护和缓冲交接排查旧数据。
- [RTOS 高优先级任务偶尔被低优先级拖住](docs/problems/rtos-priority-inversion.md)：区分优先级反转与关中断等延迟，并选择下一步测量。
- [阶段 10 独立验收复测](eval/stage10-retest-2026-12-03.md)：查看修复后的四个案例及小节、原因和下一步的判定。
- [阶段 10 批次日志](docs/batch-log-2026-12-03.md)：追溯本阶段提交、测试、验收及证据边界。

## v2 第 12 阶段入口

- [Linux 板子启动后驱动没加载、/dev 下没有设备节点](docs/problems/linux-driver-no-dev-node.md)：从设备匹配、驱动绑定到设备节点分层排查，并用合成日志练习。
- [设备联网后偶尔断连或数据发不出去](docs/problems/network-disconnect-send-fail.md)：按链路、地址、连接、应用和休眠时间线定位，并用主机模拟练习。
- [阶段 12 独立验收复测](eval/stage12-retest-2026-12-03.md)：查看修复后的四个案例及小节、原因和下一步的判定。
- [阶段 12 批次日志](docs/batch-log-2026-12-03.md)：追溯本阶段提交、测试、验收及证据边界。

## v2 第 13 阶段入口

- [电池设备待机电流过高与续航不足](docs/problems/battery-standby-current.md)：按周期电流预算与测点分层排查续航问题。
- [量产设备现场偶发故障分层追溯](docs/problems/production-intermittent-fault.md)：使用日志回收与复现矩阵追溯现场故障。
- [阶段 13 独立验收](eval/stage13-acceptance-2026-12-03.md)：查看四个案例的小节、原因和下一步判定。
- [阶段 13 批次日志](docs/batch-log-2026-12-03.md)：追溯本阶段提交、测试及证据边界。

### 阶段 18：主机基准与无板 Linux

- [传感器节点故障注入基准](projects/sensor-node-benchmark/README.md)：主机运行串口丢字节、I2C 读错和队列满的注入及恢复。
- [Buildroot + QEMU Linux 路线](docs/routes/buildroot-qemu-linux.md)：含主机前置条件实测；构建与启动步骤尚未实测。

### 设计与发布决策实例

- [OTA 配置迁移与回滚](projects/connected-gateway-device/ota-persistence.md)：主机持久字节和四个重启点。
- [串口缓冲区预算](docs/decisions/uart-buffer-budget.md)：可调整帧、服务时间与流控，计算可写空间下界。
- [量产返修分组记录](docs/decisions/repair-analysis.md)：合成小样本、分组工具和跨团队模板。

以上为主机仿真或合成数据，均未在实板或真实量产数据上验证。
