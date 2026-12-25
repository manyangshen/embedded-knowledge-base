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
updated: "2026-12-24"
relations: []
---
# 嵌入式学习与求职知识库

从当前目标直接进入：

| 入口 | 从这里开始 |
| --- | --- |
| [我要从零学习](docs/routes/README.md) | 选择先修路线，沿实验理解电路、程序与数据流。 |
| [我带着故障来](docs/diagnosis/README.md) | 按症状选择诊断路径，或将日志交给[助理](assistant/README.md#分析日志配置或表格)。 |
| [我要比较方案](docs/decisions/uart-buffer-budget.md) | 用 UART 可写空间预算比较缓冲方案，并核对模型假设。 |
| [我要验证发版](workflows/firmware-release.md) | 依据发布工作流检查候选镜像、升级、回滚及证据。 |

## 没有开发板也能先排一次故障

- [串口丢了第 43 帧](docs/problems/uart-layer-loss.md#uart-的-ore-和队列满怎么区分)。比较三个窗口，找出哪一处记录能证明帧在入队时被拒绝。
- [I2C 读到最后一个字节出现 NACK](docs/problems/i2c-speedup-read-errors.md#i2c-最后一个字节的-nack-是谁发的)。对比第 18、27、45 拍，判断谁在应答，何时需要继续排查。

想看一次 Linux 启动时设备节点是怎么出现的，可以[核对两份 QEMU 串口记录](docs/problems/linux-driver-no-dev-node.md#qemu-没有-devvda)，也可以[自己启动虚拟机](docs/routes/buildroot-qemu-linux.md#qemu-两次启动实验)。

还可以试试[无板排障自测](docs/routes/README.md#无板排障自测)。六道题从上电复位讲到 OTA 迁移，每题展开后都有推理和复现实验。

有 Python 3 就能运行这两组[助理练习](assistant/README.md#通信取证练习)。想离线查资料，在仓库根目录运行 `python3 tools/build_site.py --offline`，再打开 `site/index.html`。构建会重新生成 `site/`。在搜索框用空格分开关键词，如 `UART ORE 队列满`，点结果可直接进入小节。结果旁的证据标签描述该文档已有的验证范围，具体限制见正文。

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

## 更多入口与维护

[问题案例](docs/problems/zephyr-stm32-uart-dma-nocache.md) · [NET-01 离线缓存恢复案例](docs/problems/net01-offline-recovery.md) · [业务项目接入](templates/project-onboarding/README.md) · [工具与 Skills](skills/README.md) · [项目](projects/README.md) · [来源](sources/README.md) · [验收题集](eval/README.md) · [贡献说明](CONTRIBUTING.md)

维护者可查看[批次开发记录](docs/batch-log-2026-12-03.md)、[知识模型](docs/knowledge-model.md)、[覆盖矩阵](docs/coverage-matrix.md)和[下一轮覆盖缺口](docs/next-coverage-gaps.md)。
