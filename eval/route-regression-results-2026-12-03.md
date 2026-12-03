# 路线检索回归结果（指定文件日期 2026-12-03）

实际运行时间：2026-12-03 03:36:06 UTC。

方法：每条原句单独作为 `search` 的查询参数，取前 5 条；答案配置与题集分离，检索参数不含答案配置。新增 CLI 三题分别检查所有结果摘录、否定约束下首位及后缀查询首位；原有 30 题按前五条中最佳匹配判定：文档 ID 和该配置的全部小节关键词匹配为正确小节；只有可接受文档 ID 为命中文章但错小节；否则未命中。结果反映检索输出，不代表人工已经验证答案或故障原因。

未命中表示未命中配置中的答案，并不表示知识库没有相关内容。原九题按阶段8/9三个问题组的前三条统计，其余为阶段9新增题；DMA 和 RTOS 组各前三条为阶段10子集，其后新增题单独统计；阶段12原有六题单独统计；Linux 组第四题为阶段13修复问法。阶段13两组为新增子集；全部旧回归包括旧23题及修复问法。

承诺路线（失败计入门槛）：正确小节 33 题；命中文章但错小节 0 题；未命中 0 题。
探索性路线（不计入门槛）：正确小节 0 题；命中文章但错小节 0 题；未命中 0 题。
新增 CLI 三类：通过 3 题；失败 0 题。CLI 答案摘录 通过；CLI 否定约束 通过；CLI 文件后缀 通过。
本批迁移案例：正确小节 3 题；命中文章但错小节 0 题；未命中 0 题。
阶段13新增子集：正确小节 6 题；命中文章但错小节 0 题；未命中 0 题。
全部旧回归（含阶段13修复问法）：正确小节 24 题；命中文章但错小节 0 题；未命中 0 题。
旧23题：正确小节 23 题；命中文章但错小节 0 题；未命中 0 题。
阶段13修复问法：正确小节 1 题；命中文章但错小节 0 题；未命中 0 题。
阶段12子集：正确小节 6 题；命中文章但错小节 0 题；未命中 0 题。
阶段8/9子集：正确小节 10 题；命中文章但错小节 0 题；未命中 0 题。
原九题：正确小节 9 题；命中文章但错小节 0 题；未命中 0 题。
阶段9新增题：正确小节 1 题；命中文章但错小节 0 题；未命中 0 题。
阶段10子集：正确小节 6 题；命中文章但错小节 0 题；未命中 0 题。
阶段10组后续新增题：正确小节 1 题；命中文章但错小节 0 题；未命中 0 题。

## 第 1 题：I2C 提速读错

实际查询原句：I2C 原来读得好好的，一加快就读错，应该先看哪里？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000190，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000190` / 分支判据 / `docs/problems/i2c-speedup-read-errors.md`
2. `ekb-doc-000072` / 面试怎么问 / `05-问题速查/I2C无应答.md`
3. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
4. `ekb-fault-000005` / 关联文档与评测 / `docs/diagnosis/i2c-nack-bus-hang.md`
5. `未登记 ID` / 第 5 阶段验证状态审计（2026-12-02） / `docs/coverage-report.md`

## 第 2 题：I2C 提速读错

实际查询原句：I2C 调到 400kHz 后经常出现 NACK，读到的数据也不对，怎么查？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000190，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000190` / 分支判据 / `docs/problems/i2c-speedup-read-errors.md`
2. `ekb-fault-000005` / 分支决策表 / `docs/diagnosis/i2c-nack-bus-hang.md`
3. `ekb-doc-000072` / 常见坑与排查 / `05-问题速查/I2C无应答.md`
4. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
5. `ekb-doc-000071` / 常见坑与排查 / `05-问题速查/HardFault.md`

## 第 3 题：I2C 提速读错

实际查询原句：同一块板低速读传感器正常，高速偶尔读错，是什么原因？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000190，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000190` / 分支判据 / `docs/problems/i2c-speedup-read-errors.md`
2. `ekb-doc-000072` / 常见坑与排查 / `05-问题速查/I2C无应答.md`
3. `ekb-fault-000005` / 分支决策表 / `docs/diagnosis/i2c-nack-bus-hang.md`
4. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
5. `ekb-doc-000029` / 常见坑与排查 / `02-进阶知识/传感器融合.md`

## 第 4 题：I2C 提速读错

实际查询原句：总线从100k提到400k以后传感器偶尔读回错数，先看哪一拍

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000190，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000190` / 分支判据 / `docs/problems/i2c-speedup-read-errors.md`
2. `ekb-doc-000072` / 现场排查卡 / `05-问题速查/I2C无应答.md`
3. `ekb-fault-000005` / 分支决策表 / `docs/diagnosis/i2c-nack-bus-hang.md`
4. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
5. `ekb-doc-000018` / 常见坑与排查 / `02-进阶知识/FOC电机控制入门.md`

## 第 5 题：全局变量初始化

实际查询原句：单片机刚上电，全局变量的初值是怎么在 main 前准备好的？

判定：**正确小节**。第 4 条的文档 ID 为 ekb-doc-000184，小节包含配置关键词：原理深入。

返回小节（按检索顺序）：

1. `ekb-doc-000191` / 全局变量在 main() 前如何初始化 / `docs/problems/global-init-before-main.md`
2. `未登记 ID` / 正向学习顺序 / `docs/routes/program-and-hardware.md`
3. `ekb-doc-000004` / 面试怎么问 / `00-宝宝教学/单片机是什么.md`
4. `ekb-doc-000184` / 原理深入 / `docs/deep/boot-process-and-linker-script.md`
5. `ekb-doc-000134` / 验证方法 / `08-工具链与调试/Map文件与符号分析.md`

## 第 6 题：全局变量初始化

实际查询原句：复位后带初值的全局变量不对，怎么检查启动代码和链接脚本？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000191，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000191` / 分支判据与修复后验证 / `docs/problems/global-init-before-main.md`
2. `ekb-doc-000184` / 常见故障案例与定位 / `docs/deep/boot-process-and-linker-script.md`
3. `ekb-doc-000143` / 常见故障与排查 / `02-进阶知识/复位电路与电平转换故障排查.md`
4. `ekb-doc-000038` / 常见坑与排查 / `02-进阶知识/链接脚本与内存布局.md`
5. `ekb-doc-000070` / 排查步骤 / `05-问题速查/Flash写入失败.md`

## 第 7 题：全局变量初始化

实际查询原句：Flash 里初值是对的，进 main 后 RAM 里的全局变量却不对，哪里出了问题？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000191，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000191` / 分支判据与修复后验证 / `docs/problems/global-init-before-main.md`
2. `ekb-skill-000006` / 输入 / `skills/analyze-resources/SKILL.md`
3. `ekb-doc-000070` / 从故障到原理与面试 / `05-问题速查/Flash写入失败.md`
4. `ekb-fault-000004` / 分支决策表 / `docs/diagnosis/hardfault-intermittent.md`
5. `ekb-doc-000077` / 现场排查卡 / `05-问题速查/下载失败.md`

## 第 8 题：串口丢数分层

实际查询原句：串口接收老是丢字节，怎么区分是硬件还是软件丢的？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000192，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000192` / 分支判据 / `docs/problems/uart-layer-loss.md`
2. `ekb-fault-000001` / 分支决策表 / `docs/diagnosis/serial-byte-loss.md`
3. `ekb-doc-000078` / 现场排查卡 / `05-问题速查/串口乱码.md`
4. `ekb-doc-000017` / 常见坑与排查 / `02-进阶知识/CAN总线详解.md`
5. `ekb-doc-000018` / 常见坑与排查 / `02-进阶知识/FOC电机控制入门.md`

## 第 9 题：串口丢数分层

实际查询原句：UART 接收出现 ORE，队列也可能满了，怎么分层定位丢字节？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000192，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000192` / 分支判据 / `docs/problems/uart-layer-loss.md`
2. `ekb-fault-000001` / 分支决策表 / `docs/diagnosis/serial-byte-loss.md`
3. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
4. `ekb-doc-000199` / 分支判据与对照测量 / `docs/problems/zephyr-stm32-uart-dma-nocache.md`
5. `ekb-doc-000078` / 现场排查卡 / `05-问题速查/串口乱码.md`

## 第 10 题：串口丢数分层

实际查询原句：发送端序号连续，应用拿到的数据有缺口，怎么逐层找丢失位置？

判定：**正确小节**。第 2 条的文档 ID 为 ekb-doc-000192，小节包含配置关键词：分层观测。

返回小节（按检索顺序）：

1. `ekb-doc-000193` / 分支判据 / `docs/problems/dma-cache-stale-data.md`
2. `ekb-doc-000192` / 分层观测 / `docs/problems/uart-layer-loss.md`
3. `ekb-doc-000071` / 常见坑与排查 / `05-问题速查/HardFault.md`
4. `ekb-doc-000072` / 常见坑与排查 / `05-问题速查/I2C无应答.md`
5. `ekb-doc-000077` / 常见坑与排查 / `05-问题速查/下载失败.md`

## 第 11 题：DMA 缓存旧数据

实际查询原句：DMA 接收完成了，为什么 CPU 读到的还是上一次的数据？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000193，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000193` / 分支判据 / `docs/problems/dma-cache-stale-data.md`
2. `ekb-doc-000192` / 分支判据 / `docs/problems/uart-layer-loss.md`
3. `ekb-doc-000199` / 分支判据与对照测量 / `docs/problems/zephyr-stm32-uart-dma-nocache.md`
4. `ekb-fault-000002` / 分支决策表 / `docs/diagnosis/stale-data-after-optimization.md`
5. `ekb-doc-000069` / 排查步骤 / `05-问题速查/DMA传输错误.md`

## 第 12 题：DMA 缓存旧数据

实际查询原句：打开 D-Cache 以后 DMA 发出去的数据老是旧的，怎么排查？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000193，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000193` / 分支判据 / `docs/problems/dma-cache-stale-data.md`
2. `ekb-doc-000199` / 分支判据与对照测量 / `docs/problems/zephyr-stm32-uart-dma-nocache.md`
3. `ekb-fault-000002` / 分支决策表 / `docs/diagnosis/stale-data-after-optimization.md`
4. `ekb-doc-000069` / 排查步骤 / `05-问题速查/DMA传输错误.md`
5. `ekb-doc-000181` / 验证实验 / `docs/deep/cache-coherency.md`

## 第 13 题：DMA 缓存旧数据

实际查询原句：DMA 半满中断来了，但环形缓冲里的序号不对，该先看什么？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000193，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000193` / 分支判据 / `docs/problems/dma-cache-stale-data.md`
2. `ekb-doc-000069` / 排查步骤 / `05-问题速查/DMA传输错误.md`
3. `ekb-doc-000028` / 常见坑与排查 / `02-进阶知识/中断与DMA详解.md`
4. `ekb-doc-000180` / 常见故障案例与定位 / `docs/deep/interrupt-and-dma.md`
5. `ekb-fault-000004` / 分支决策表 / `docs/diagnosis/hardfault-intermittent.md`

## 第 14 题：RTOS 优先级反转

实际查询原句：高优先级任务等锁超时，中优先级任务一直在跑，怎么回事？

判定：**正确小节**。第 3 条的文档 ID 为 ekb-doc-000182，小节包含配置关键词：原理深入。

返回小节（按检索顺序）：

1. `ekb-doc-000194` / 零基础正向路径 / `docs/problems/rtos-priority-inversion.md`
2. `ekb-doc-000148` / 目标与前置知识 / `02-进阶知识/RTOS任务设计与优先级分配.md`
3. `ekb-doc-000182` / 原理深入 / `docs/deep/rtos-scheduling-priority-inversion.md`
4. `ekb-doc-000088` / RTOS项目 / `06-开源项目索引/RTOS项目.md`
5. `ekb-doc-000059` / 基础 09：中断中使用 RTOS API 有何要求 / `04-面试题库/RTOS.md`

## 第 15 题：RTOS 优先级反转

实际查询原句：RTOS 里低优先级任务拿着互斥锁，高优先级任务为什么被拖慢？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000194，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000194` / 分支判据 / `docs/problems/rtos-priority-inversion.md`
2. `ekb-doc-000148` / 验证方法：具体实验方案 / `02-进阶知识/RTOS任务设计与优先级分配.md`
3. `ekb-doc-000182` / 验证实验 / `docs/deep/rtos-scheduling-priority-inversion.md`
4. `ekb-doc-000059` / 深挖 30：如何验证 RTOS 系统实时性 / `04-面试题库/RTOS.md`
5. `ekb-doc-000088` / 扩充项目索引 / `06-开源项目索引/RTOS项目.md`

## 第 16 题：RTOS 优先级反转

实际查询原句：二值信号量保护资源时任务偶尔卡住，优先级继承为什么没生效？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000194，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000194` / 分支判据 / `docs/problems/rtos-priority-inversion.md`
2. `ekb-doc-000182` / 常见故障案例与定位 / `docs/deep/rtos-scheduling-priority-inversion.md`
3. `ekb-doc-000148` / 验证方法：具体实验方案 / `02-进阶知识/RTOS任务设计与优先级分配.md`
4. `ekb-doc-000059` / 深挖 30：如何验证 RTOS 系统实时性 / `04-面试题库/RTOS.md`
5. `ekb-doc-000088` / 扩充项目索引 / `06-开源项目索引/RTOS项目.md`

## 第 17 题：RTOS 优先级反转

实际查询原句：高优先级任务总被一个低优先级任务拖住，中间还有个任务在跑，怎么判断

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000194，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000194` / 分支判据：关中断与临界区时长 / `docs/problems/rtos-priority-inversion.md`
2. `ekb-doc-000148` / 验证方法：具体实验方案 / `02-进阶知识/RTOS任务设计与优先级分配.md`
3. `ekb-doc-000088` / 常见坑与排查 / `06-开源项目索引/RTOS项目.md`
4. `ekb-doc-000182` / 验证实验 / `docs/deep/rtos-scheduling-priority-inversion.md`
5. `ekb-doc-000059` / 深挖 30：如何验证 RTOS 系统实时性 / `04-面试题库/RTOS.md`

## 第 18 题：Linux 驱动无设备节点

实际查询原句：Linux 驱动启动后找不到设备节点，该从哪里查？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000195，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000195` / 分支判据 / `docs/problems/linux-driver-no-dev-node.md`
2. `ekb-doc-000021` / Linux 驱动 / `02-进阶知识/Linux驱动.md`
3. `ekb-doc-000057` / 深挖 29：如何验证崩溃恢复 / `04-面试题库/Linux.md`
4. `ekb-doc-000149` / 验证方法：具体实验方案 / `02-进阶知识/嵌入式Linux驱动模型入门.md`
5. `ekb-doc-000189` / 验证实验 / `docs/deep/linux-driver-model.md`

## 第 19 题：Linux 驱动无设备节点

实际查询原句：设备树里有设备，驱动却没绑定，compatible 怎么看？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000195，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000195` / 分支判据 / `docs/problems/linux-driver-no-dev-node.md`
2. `ekb-doc-000150` / 验证方法：具体实验方案 / `02-进阶知识/设备树编写与调试.md`
3. `ekb-doc-000189` / 验证实验 / `docs/deep/linux-driver-model.md`
4. `ekb-doc-000005` / 从零搭建并验证 / `00-宝宝教学/开发环境搭建.md`
5. `ekb-doc-000062` / 深挖 25：如何排查通信波形边沿差 / `04-面试题库/硬件基础.md`

## 第 20 题：Linux 驱动无设备节点

实际查询原句：probe 返回 EPROBE_DEFER，模块也没自动加载，该怎么排查？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000195，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000195` / 分支判据 / `docs/problems/linux-driver-no-dev-node.md`
2. `ekb-doc-000070` / 排查步骤 / `05-问题速查/Flash写入失败.md`
3. `ekb-doc-000071` / 现场排查卡 / `05-问题速查/HardFault.md`
4. `ekb-doc-000149` / 验证方法：具体实验方案 / `02-进阶知识/嵌入式Linux驱动模型入门.md`
5. `ekb-doc-000189` / 常见故障案例与定位 / `docs/deep/linux-driver-model.md`

## 第 21 题：Linux 驱动无设备节点

实际查询原句：板子能进系统但dev下面找不到我的设备，先看哪一层

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000195，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000195` / 分支判据 / `docs/problems/linux-driver-no-dev-node.md`
2. `ekb-doc-000192` / 分支判据 / `docs/problems/uart-layer-loss.md`
3. `ekb-doc-000194` / 分支判据 / `docs/problems/rtos-priority-inversion.md`
4. `ekb-doc-000154` / 常见故障与排查 / `02-进阶知识/远程管理与设备影子.md`
5. `ekb-doc-000191` / 分支判据与修复后验证 / `docs/problems/global-init-before-main.md`

## 第 22 题：联网断连发送失败

实际查询原句：设备联网老掉线，数据发不出去，怎么一层层查？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000196，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000196` / 分支判据 / `docs/problems/network-disconnect-send-fail.md`
2. `ekb-doc-000012` / 常见坑与排查 / `01-基础知识/数据结构.md`
3. `ekb-doc-000174` / 常见故障与排查 / `02-进阶知识/物联网安全接入与证书管理.md`
4. `ekb-doc-000150` / 验证记录与判定 / `02-进阶知识/设备树编写与调试.md`
5. `ekb-doc-000175` / 补充设计检查 / `02-进阶知识/边缘计算架构与数据管道.md`

## 第 23 题：联网断连发送失败

实际查询原句：DHCP 续租失败后连接断了，应该先看什么？

判定：**正确小节**。第 2 条的文档 ID 为 ekb-doc-000196，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000076` / 排查步骤 / `05-问题速查/USB枚举失败.md`
2. `ekb-doc-000196` / 分支判据 / `docs/problems/network-disconnect-send-fail.md`
3. `ekb-doc-000146` / 常见故障与排查 / `02-进阶知识/BLE与WiFi无线选型及共存.md`
4. `ekb-doc-000017` / 常见坑与排查 / `02-进阶知识/CAN总线详解.md`
5. `ekb-doc-000018` / 常见坑与排查 / `02-进阶知识/FOC电机控制入门.md`

## 第 24 题：联网断连发送失败

实际查询原句：休眠唤醒后 TCP 发送队列满，ACK 一直超时怎么定位？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000196，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000196` / 分支判据 / `docs/problems/network-disconnect-send-fail.md`
2. `ekb-doc-000197` / 分支判据 / `docs/problems/battery-standby-current.md`
3. `ekb-doc-000194` / 分支判据 / `docs/problems/rtos-priority-inversion.md`
4. `ekb-fault-000006` / 分支决策表 / `docs/diagnosis/low-power-wake-peripheral.md`
5. `ekb-doc-000190` / 分支判据 / `docs/problems/i2c-speedup-read-errors.md`

## 第 25 题：电池待机电流过高

实际查询原句：板子睡着了电池还是掉得很快，待机电流偏大先查什么？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000197，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000197` / 分支判据 / `docs/problems/battery-standby-current.md`
2. `ekb-doc-000186` / 常见故障案例与定位 / `docs/deep/low-power-design.md`
3. `ekb-doc-000079` / 现场排查卡 / `05-问题速查/功耗异常.md`
4. `ekb-fault-000005` / 分支决策表 / `docs/diagnosis/i2c-nack-bus-hang.md`
5. `ekb-fault-000006` / 分支决策表 / `docs/diagnosis/low-power-wake-peripheral.md`

## 第 26 题：电池待机电流过高

实际查询原句：设备休眠时电流一直降不下来，外设还是唤醒的问题怎么分？

判定：**正确小节**。第 2 条的文档 ID 为 ekb-doc-000197，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000196` / 分支判据 / `docs/problems/network-disconnect-send-fail.md`
2. `ekb-doc-000197` / 分支判据 / `docs/problems/battery-standby-current.md`
3. `ekb-fault-000006` / 分支决策表 / `docs/diagnosis/low-power-wake-peripheral.md`
4. `ekb-doc-000186` / 常见故障案例与定位 / `docs/deep/low-power-design.md`
5. `ekb-doc-000071` / 现场排查卡 / `05-问题速查/HardFault.md`

## 第 27 题：电池待机电流过高

实际查询原句：电池设备待机看着挺省电，隔几天却没电了，怎么查耗电？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000197，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000197` / 分支判据 / `docs/problems/battery-standby-current.md`
2. `ekb-doc-000186` / 常见故障案例与定位 / `docs/deep/low-power-design.md`
3. `ekb-doc-000146` / 专项设计与检查清单 / `02-进阶知识/BLE与WiFi无线选型及共存.md`
4. `ekb-doc-000151` / 验证记录与判定 / `02-进阶知识/IPC与同步原语选型.md`
5. `ekb-doc-000173` / 补充设计检查 / `02-进阶知识/TinyML开发工作流.md`

## 第 28 题：量产现场偶发故障

实际查询原句：出货的板子只有一部分偶尔出问题，怎么按批次找线索？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000198，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000198` / 分支判据 / `docs/problems/production-intermittent-fault.md`
2. `ekb-doc-000017` / 常见坑与排查 / `02-进阶知识/CAN总线详解.md`
3. `ekb-doc-000018` / 常见坑与排查 / `02-进阶知识/FOC电机控制入门.md`
4. `ekb-doc-000026` / 常见坑与排查 / `02-进阶知识/TCPIP与网络编程.md`
5. `ekb-doc-000027` / 常见坑与排查 / `02-进阶知识/USB协议与枚举.md`

## 第 29 题：量产现场偶发故障

实际查询原句：量产设备到了现场偶发异常，不同固件版本和物料怎么对比？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000198，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000198` / 分支判据 / `docs/problems/production-intermittent-fault.md`
2. `ekb-doc-000054` / 常见坑与排查 / `03-企业级项目全流程/量产测试与产线烧录.md`
3. `ekb-doc-000079` / 现场排查卡 / `05-问题速查/功耗异常.md`
4. `ekb-fault-000006` / 分支决策表 / `docs/diagnosis/low-power-wake-peripheral.md`
5. `ekb-doc-000044` / 常见坑与排查 / `03-企业级项目全流程/固件版本管理与发布流程.md`

## 第 30 题：量产现场偶发故障

实际查询原句：客户那边机器偶尔坏但日志不全，怎么收集信息和复现？

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000198，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000198` / 分支判据 / `docs/problems/production-intermittent-fault.md`
2. `ekb-doc-000153` / 验证方法：具体实验方案 / `02-进阶知识/嵌入式日志系统设计.md`
3. `ekb-doc-000071` / 常见坑与排查 / `05-问题速查/HardFault.md`
4. `ekb-doc-000072` / 常见坑与排查 / `05-问题速查/I2C无应答.md`
5. `ekb-doc-000077` / 常见坑与排查 / `05-问题速查/下载失败.md`

## 第 31 题：CLI 答案摘录

实际查询原句：I2C 原来读得好好的，一加快就读错，应该先看哪里？

CLI 断言：**通过**。返回 5 条，非空正文摘录 5 条。

1. `ekb-doc-000190` / 分支判据 / `docs/problems/i2c-speedup-read-errors.md`
2. `ekb-doc-000072` / 面试怎么问 / `05-问题速查/I2C无应答.md`
3. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
4. `ekb-fault-000005` / 关联文档与评测 / `docs/diagnosis/i2c-nack-bus-hang.md`
5. `未登记 ID` / 第 5 阶段验证状态审计（2026-12-02） / `docs/coverage-report.md`

- 答案摘录：仅靠单个计数不能证明根因。每次保留同一失败事务的原始 SDA/SCL 波形、时间戳、目标引脚电压、速率、配置、供电、设备型号及日志，核对解码与原始波形。
- 答案摘录：问：I2C无应答的关键是什么？答：先说明目标与约束，再解释输入、处理和输出的关系，并给出可测量的验证方式。
- 答案摘录：地址 ACK 但数据错误：核对寄存器地址宽度、重复 START 和字节顺序
- 答案摘录：I2C无应答：检查供电、地址和上拉；通信协议：核对开漏总线及时序；
- 答案摘录：仍有主要缺口：板级电源、复位、串口/I2C 波形及同故障回归；真实 Flash 掉电、信任链和回滚；

## 第 32 题：CLI 否定约束

实际查询原句：没有示波器，怎么判断I2C波形对不对

CLI 断言：**通过**。首位 ekb-doc-000190 / 日志计数与统计 / docs/problems/i2c-speedup-read-errors.md。

1. `ekb-doc-000190` / 日志计数与统计 / `docs/problems/i2c-speedup-read-errors.md`
2. `ekb-doc-000072` / 常见坑与排查 / `05-问题速查/I2C无应答.md`
3. `ekb-doc-000183` / 常见故障案例与定位 / `docs/deep/i2c-spi-uart-timing.md`
4. `ekb-fault-000005` / 分支决策表 / `docs/diagnosis/i2c-nack-bus-hang.md`
5. `未登记 ID` / 三、成熟度、统计规则及领域汇总 / `docs/coverage-matrix.md`

- 答案摘录：超时数：每次尝试因预先设定的同一超时阈值而退出计 1，并记录等待阶段、实际耗时及 SDA/SCL；地址 NACK 后已终止的尝试不再记作超时。
- 答案摘录：只验证正常路径：检查边界、超时、异常输入和恢复，并保留日志或波形。
- 答案摘录：I2C 地址无 ACK：先确认供电、共地、七位地址和读写位约定
- 答案摘录：在最远端测上升时间和高低电平，核算并联电阻及电容；实测超时序/电平限值或灌电流限制，调整后改善；最坏电容和负载下各端电平及时序满足规格
- 答案摘录：M2：有入门及局部实践，覆盖不均；编译链接与启动流程、链接脚本与内存布局、GCC与Makefile

## 第 33 题：CLI 文件后缀

实际查询原句：.su文件怎么看栈占用

CLI 断言：**通过**。首位 ekb-skill-000006 / 执行步骤 / skills/analyze-resources/SKILL.md。

1. `ekb-skill-000006` / 执行步骤 / `skills/analyze-resources/SKILL.md`
2. `未登记 ID` / 助理 CLI 回归 / `docs/stage3-checklist.md`
3. `未登记 ID` / 输入材料 / `skills/analyze-resources/example.md`
4. `未登记 ID` / 样例运行记录 / `skills/analyze-resources/run-record.md`
5. `未登记 ID` / README 模拟与工具示例 / `docs/stage19-host-verification.md`

- 答案摘录：用与目标一致的工具链和优化选项构建并保留 .su 和 map；运行脚本排序函数栈帧，另核对 map 中段及内存区域、调用链、中断嵌套和运行时高水位与执行时间。
- 答案摘录：0；输出单函数栈占用报告，默认阈值 100 字节。
- 答案摘录：以下内容与 input.su 完全一致；保存文件后运行技能中的命令。
- 答案摘录：此记录仅证明主机样例处理结果，不证明目标硬件或完整工程已验证。
- 答案摘录：README 的 simulated 仅反映排障演示；栈报告不代表总栈或目标验证。

## 第 34 题：Zephyr STM32 UART DMA 迁移案例

实际查询原句：Rx buffer should be placed in a nocache memory region

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000199，小节包含配置关键词：上游现象与证据。

返回小节（按检索顺序）：

1. `ekb-doc-000199` / 上游现象与证据 / `docs/problems/zephyr-stm32-uart-dma-nocache.md`
2. `ekb-doc-000184` / GNU ld 脚本片段：理解地址而非直接烧录 / `docs/deep/boot-process-and-linker-script.md`
3. `ekb-doc-000119` / v2 第 13 阶段问题条目 / `索引/全局索引.md`
4. `ekb-doc-000010` / 实战示例 / `01-基础知识/操作系统概念.md`
5. `ekb-doc-000145` / 操作步骤与决策 / `02-进阶知识/Modbus工业协议端到端实践.md`

## 第 35 题：Zephyr STM32 UART DMA 迁移案例

实际查询原句：Zephyr 升级后串口异步 DMA 接收缓冲区报错还堆崩溃

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000199，小节包含配置关键词：分支判据。

返回小节（按检索顺序）：

1. `ekb-doc-000199` / 分支判据与对照测量 / `docs/problems/zephyr-stm32-uart-dma-nocache.md`
2. `ekb-doc-000193` / 分支判据 / `docs/problems/dma-cache-stale-data.md`
3. `ekb-doc-000192` / 分支判据 / `docs/problems/uart-layer-loss.md`
4. `ekb-doc-000069` / 排查步骤 / `05-问题速查/DMA传输错误.md`
5. `ekb-doc-000028` / 常见坑与排查 / `02-进阶知识/中断与DMA详解.md`

## 第 36 题：Zephyr STM32 UART DMA 迁移案例

实际查询原句：STM32F7 Zephyr 3.7.0 UART DMA

判定：**正确小节**。第 1 条的文档 ID 为 ekb-doc-000199，小节包含配置关键词：上游现象与证据。

返回小节（按检索顺序）：

1. `ekb-doc-000199` / 上游现象与证据 / `docs/problems/zephyr-stm32-uart-dma-nocache.md`
2. `ekb-doc-000193` / 零基础正向路径 / `docs/problems/dma-cache-stale-data.md`
3. `ekb-doc-000028` / 实战示例 / `02-进阶知识/中断与DMA详解.md`
4. `ekb-doc-000183` / 原理深入 / `docs/deep/i2c-spi-uart-timing.md`
5. `ekb-doc-000069` / 现象 / `05-问题速查/DMA传输错误.md`
