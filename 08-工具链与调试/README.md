---
id: "ekb-doc-000111"
title: "08-工具链与调试"
entity_type: "doc"
content_form: "参考"
aliases: ["工具链与调试目录"]
keywords: ["08-工具链与调试", "工具链与调试", "STM32", "GCC", "GDB", "HardFault"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅08-工具链与调试"]
depth: "实践"
platforms: ["通用"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "08-工具链与调试/README.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: pending
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核"}
updated: "2026-12-02"
relations: []
---
# 08-工具链与调试

点灯所需构建与调试入口见[点灯教程](../00-宝宝教学/点亮第一个LED.md)，故障定位可从[症状索引](../05-问题速查/症状索引.md)开始。

构建和调试练习可结合 [STM32实验包](../02-进阶知识/STM32实验包.md) 及 [症状索引](../05-问题速查/症状索引.md)。


从[固定开发板点灯教程](../00-宝宝教学/点亮第一个LED.md)建立工具链；测量后用[故障排查模板](../05-问题速查/故障排查模板.md)留证。
学习构建、下载、调试与测量工具。

## 阅读顺序

建议先按下列顺序了解各主题，再按需要查阅；故障场景可直接选择对应现象。

## 文档

- [GCC与Makefile](GCC%E4%B8%8EMakefile.md): GCC与Makefile的概念、实践或查阅入口。
- [GDB](GDB.md): GDB的概念、实践或查阅入口。
- [Git规范](Git%E8%A7%84%E8%8C%83.md): Git规范的概念、实践或查阅入口。
- [Keil](Keil.md): Keil的概念、实践或查阅入口。
- [OpenOCD](OpenOCD.md): OpenOCD的概念、实践或查阅入口。
- [PlatformIO](PlatformIO.md): PlatformIO的概念、实践或查阅入口。
- [STM32CubeMX](STM32CubeMX.md): STM32CubeMX的概念、实践或查阅入口。
- [串口工具](%E4%B8%B2%E5%8F%A3%E5%B7%A5%E5%85%B7.md): 串口工具的概念、实践或查阅入口。
- [示波器](%E7%A4%BA%E6%B3%A2%E5%99%A8.md): 示波器的概念、实践或查阅入口。
- [逻辑分析仪](%E9%80%BB%E8%BE%91%E5%88%86%E6%9E%90%E4%BB%AA.md): 逻辑分析仪的概念、实践或查阅入口。
- [HardFault定位实战](HardFault定位实战.md)：HardFault定位实战的原理、实践与排查。
- [示波器与逻辑分析仪实战](示波器与逻辑分析仪实战.md)：示波器与逻辑分析仪实战的原理、实践与排查。
## 当前文件清单

- [GCC与Makefile](GCC与Makefile.md)
- [GDB](GDB.md)
- [Git规范](Git规范.md)
- [HardFault定位实战](HardFault定位实战.md)
- [Keil](Keil.md)
- [OpenOCD](OpenOCD.md)
- [PlatformIO](PlatformIO.md)
- [STM32CubeMX](STM32CubeMX.md)
- [串口工具](串口工具.md)
- [示波器](示波器.md)
- [示波器与逻辑分析仪实战](示波器与逻辑分析仪实战.md)
- [逻辑分析仪](逻辑分析仪.md)

## 第二阶段专题

- [示波器测量误差与探头接地](示波器测量误差与探头接地.md)：D01 专题，验证边界见正文。
- [跨工具链ABI与兼容性](跨工具链ABI与兼容性.md)：D03 专题，验证边界见正文。
- [可重现构建与CMake工程化](可重现构建与CMake工程化.md)：D03 专题，验证边界见正文。
- [Map文件与符号分析](Map文件与符号分析.md)：D03 专题，验证边界见正文。
- [优化等级与代码尺寸取舍](优化等级与代码尺寸取舍.md)：D03 专题，验证边界见正文。
