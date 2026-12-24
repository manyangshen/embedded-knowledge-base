# 诊断路径索引

- [串口偶尔丢字节诊断路径](serial-byte-loss.md)：从线路到应用逐段定位。
- [开编译优化后偶尔读到旧数据诊断路径](stale-data-after-optimization.md)：区分编译器、并发、缓存和内存放置。
- [设备跑几小时自己重启诊断路径](device-random-reboot.md)：结合复位源、供电、软件和环境证据定位。
- [HardFault 偶发诊断路径](hardfault-intermittent.md)：从有效异常现场追查内存、中断及时钟配置。
- [I2C 偶发 NACK/总线挂死诊断路径](i2c-nack-bus-hang.md)：区分电气、协议、设备状态和驱动恢复。
- [低功耗唤醒后外设异常诊断路径](low-power-wake-peripheral.md)：核查时钟、状态、电源域和唤醒时序。

## 手头已经有记录

| 手头有什么 | 先做哪一步 |
| --- | --- |
| UART 错误计数、队列满次数 | [比较入口和出口序号](../problems/uart-layer-loss.md#uart-的-ore-和队列满怎么区分)，区分外设溢出和入队失败。 |
| I2C 每字节的 ACK/NACK | [从起始位数到第九拍](../problems/i2c-speedup-read-errors.md#i2c-最后一个字节的-nack-是谁发的)，区分地址、写数据和读结束。 |
| Zephyr 串口接收的 nocache 报错 | [核对版本、配置和缓冲区地址](../problems/zephyr-stm32-uart-dma-nocache.md#迁移核对表)。 |
| 断网前后的缓存深度和发送记录 | [比较恢复时有无新采样](../problems/net01-offline-recovery.md#零基础原理与最小实验)，区分未调度和发送后未送达。 |

## 写法说明

按[知识模型](../knowledge-model.md)登记故障实体并填写完整 front matter，明确适用范围和验证状态。先写现象与待收集的信息，再以证据、假设、下一步、判据和排除条件组成决策表；实验须给出输入、工具、步骤、产物、可观察判据和失败分支。每个假设配可证伪的检查，避免将相关性当成根因；最后列修复、回归、压力与长稳、真实关联文档和评测题号。测量阈值依据具体型号手册及项目要求确定。实验方案不代表已经实测。
