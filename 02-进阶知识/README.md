---
id: "ekb-doc-000022"
title: "02-进阶知识"
entity_type: "doc"
content_form: "参考"
aliases: []
keywords: ["02-进阶知识", "进阶知识", "协议", "STM32", "低功耗", "电机"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅02-进阶知识"]
depth: "实践"
platforms: ["通用"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "02-进阶知识/README.md", "note": "原文定位；不代表独立验证证据"}]
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核"}
updated: "2026-12-02"
relations: []
---
# 02-进阶知识

场景实践：[FreeRTOS 串口队列](FreeRTOS.md)、[Linux I2C 身份检查](Linux驱动.md)、[串口帧解析](通信协议.md)、[双槽试运行](Bootloader与OTA.md)；平台片段与主机模型的验证边界见各文。

新增 [STM32实验包](STM32实验包.md)：固定硬件环境的六个递进实验。


从[故障链](../索引/知识图谱.md)选择对应原理，并结合[项目示例](../03-企业级项目全流程/端到端示例项目-智能环境监测仪.md)验证。
深入嵌入式系统、外设、算法及工程实践。

## 阅读顺序

建议先按下列顺序了解各主题，再按需要查阅；故障场景可直接选择对应现象。

## 文档

- [Bootloader与OTA](Bootloader%E4%B8%8EOTA.md): Bootloader与OTA的概念、实践或查阅入口。
- [FreeRTOS](FreeRTOS.md): FreeRTOS的概念、实践或查阅入口。
- [GUI与LVGL](GUI%E4%B8%8ELVGL.md): GUI与LVGL的概念、实践或查阅入口。
- [Linux驱动](Linux%E9%A9%B1%E5%8A%A8.md): Linux驱动的概念、实践或查阅入口。
- [RT-Thread](RT-Thread.md): RT-Thread的概念、实践或查阅入口。
- [STM32外设全解](STM32%E5%A4%96%E8%AE%BE%E5%85%A8%E8%A7%A3.md): STM32外设全解的概念、实践或查阅入口。
- [传感器融合](%E4%BC%A0%E6%84%9F%E5%99%A8%E8%9E%8D%E5%90%88.md): 传感器融合的概念、实践或查阅入口。
- [信号处理](%E4%BF%A1%E5%8F%B7%E5%A4%84%E7%90%86.md): 信号处理的概念、实践或查阅入口。
- [可靠性与EMC](%E5%8F%AF%E9%9D%A0%E6%80%A7%E4%B8%8EEMC.md): 可靠性与EMC的概念、实践或查阅入口。
- [控制算法](%E6%8E%A7%E5%88%B6%E7%AE%97%E6%B3%95.md): 控制算法的概念、实践或查阅入口。
- [文件系统](%E6%96%87%E4%BB%B6%E7%B3%BB%E7%BB%9F.md): 文件系统的概念、实践或查阅入口。
- [电机控制](%E7%94%B5%E6%9C%BA%E6%8E%A7%E5%88%B6.md): 电机控制的概念、实践或查阅入口。
- [电源与低功耗](%E7%94%B5%E6%BA%90%E4%B8%8E%E4%BD%8E%E5%8A%9F%E8%80%97.md): 电源与低功耗的概念、实践或查阅入口。
- [通信协议](%E9%80%9A%E4%BF%A1%E5%8D%8F%E8%AE%AE.md): 通信协议的概念、实践或查阅入口。
- [中断与DMA详解](中断与DMA详解.md)：中断与DMA详解的原理、实践与排查。
- [时钟树与低功耗模式](时钟树与低功耗模式.md)：时钟树与低功耗模式的原理、实践与排查。
- [链接脚本与内存布局](链接脚本与内存布局.md)：链接脚本与内存布局的原理、实践与排查。
- [TCPIP与网络编程](TCPIP与网络编程.md)：TCPIP与网络编程的原理、实践与排查。
- [USB协议与枚举](USB协议与枚举.md)：USB协议与枚举的原理、实践与排查。
- [CAN总线详解](CAN总线详解.md)：CAN总线详解的原理、实践与排查。
- [FOC电机控制入门](FOC电机控制入门.md)：FOC电机控制入门的原理、实践与排查。
## 当前文件清单

- [Bootloader与OTA](Bootloader与OTA.md)
- [CAN总线详解](CAN总线详解.md)
- [FOC电机控制入门](FOC电机控制入门.md)
- [FreeRTOS](FreeRTOS.md)
- [GUI与LVGL](GUI与LVGL.md)
- [Linux驱动](Linux驱动.md)
- [RT-Thread](RT-Thread.md)
- [STM32外设全解](STM32外设全解.md)
- [TCPIP与网络编程](TCPIP与网络编程.md)
- [USB协议与枚举](USB协议与枚举.md)
- [中断与DMA详解](中断与DMA详解.md)
- [传感器融合](传感器融合.md)
- [信号处理](信号处理.md)
- [可靠性与EMC](可靠性与EMC.md)
- [控制算法](控制算法.md)
- [文件系统](文件系统.md)
- [时钟树与低功耗模式](时钟树与低功耗模式.md)
- [电机控制](电机控制.md)
- [电源与低功耗](电源与低功耗.md)
- [通信协议](通信协议.md)
- [链接脚本与内存布局](链接脚本与内存布局.md)

- [STM32实验包](STM32实验包.md)
