---
id: "ekb-doc-000069"
title: "DMA传输错误"
entity_type: "doc"
content_form: "操作指南"
aliases: ["DMA传输故障"]
keywords: ["DMA传输错误", "问题速查", "DMA", "中断", "故障", "HardFault"]
domain: ["嵌入式开发"]
lifecycle: ["调试", "维护"]
user_tasks: ["排查DMA传输错误"]
depth: "实践"
platforms: ["通用"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "05-问题速查/DMA传输错误.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: pending
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核"}
updated: "2026-12-02"
relations: [{"type": "may_fail_with", "target": "ekb-fault-000001", "condition": "串口 DMA 接收配置或缓冲区错误时", "evidence": "正文 DMA 地址、宽度和缓冲区说明"}, {"type": "may_fail_with", "target": "ekb-fault-000002", "condition": "DMA 缓冲区与 CPU 缓存不一致时", "evidence": "正文缓存和缓冲区说明"}]
---
# DMA传输错误

## 现象

DMA 中断报错、数据不更新或缓冲区内容错位。记录硬件版本、固件版本、复现频率与最近变化，避免覆盖故障现场。

## 可能原因

地址不可访问、传输宽度或对齐错误、请求映射错误、缓存一致性或缓冲区生命周期问题。这些是待验证的假设，具体行为以器件手册和实际系统设计为准。

## 排查步骤

记录 DMA 错误标志和剩余计数；核对总线可访问区域、地址对齐、方向、数据宽度及请求映射；确认源数据和目标缓冲区在传输期间有效；有数据缓存时按平台要求维护缓存。每次只改变一个因素，记录操作与结果。

## 解决办法

改正配置和存储区域；明确 CPU 与 DMA 的缓冲区所有权，按平台要求清理或失效缓存；测试半传输、完成和错误恢复。

## 关联阅读

[系统调试](../03-企业级项目全流程/系统调试.md) · [HardFault](HardFault.md) · [通信协议](../02-进阶知识/通信协议.md)

## 从故障到原理与面试

- 原理：从 DMA 请求、缓冲区和中断理解传输，阅读[中断与DMA详解](../02-进阶知识/中断与DMA详解.md)。
- 面试：练习DMA 的作用与配置，阅读[STM32](../04-面试题库/STM32.md)，结合实测结果说明定位过程。
- 用[故障排查模板](故障排查模板.md)保存复现、测量、修复与回归证据。

## 相关诊断路径

[串口偶尔丢字节诊断路径](../docs/diagnosis/serial-byte-loss.md)、[开编译优化后偶尔读到旧数据诊断路径](../docs/diagnosis/stale-data-after-optimization.md)。根据实际证据选择分支，适用范围及实验状态见路径正文。
