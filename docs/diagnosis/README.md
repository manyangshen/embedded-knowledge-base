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
| 电源、手动复位和复位输出波形 | [从正确的边沿计时](../../02-进阶知识/复位电路与电平转换故障排查.md#四条合成波形)，先判断是否已满足释放条件。 |
| 中断和任务切换时间戳 | [分别量就绪延迟和等锁时间](../problems/rtos-priority-inversion.md#rtos-对照实验分开量中断延迟和等锁时间)。 |
| DMA 接收区地址、分区和行长 | [核对最后一行和中间分界](../problems/dma-cache-stale-data.md#dma-与计数器共用缓存行会丢掉谁的写入)。 |
| 内核正在等根设备 | [对照有盘与无盘的 PCI 记录](../routes/buildroot-qemu-linux.md#接了盘为什么也会等待根设备)，再看块驱动能否在挂载根盘之前加载。 |
| 能看到磁盘，内核却打不开根设备 | [对照整盘与分区](../routes/buildroot-qemu-linux.md#根盘与分区为什么有设备号却挂载失败)，核对错误中的设备号和可用分区。 |
| 根盘已挂载，串口只有内核输出 | [查网络等待、最终 getty 和控制台顺序](../routes/buildroot-qemu-linux.md#buildroot-有内核日志却没有登录提示怎么排查)。 |
| QEMU 能启动，客体中没有 /dev/vda | [核对总线、驱动链接和挂载视图](../problems/linux-driver-no-dev-node.md#qemu-没有-devvda)。如果尚未进入用户空间，先查[串口和根盘启动](../routes/buildroot-qemu-linux.md#buildroot-串口登录)。 |
| 开机后插入设备，节点没出现 | [查 mdev 扫描、监听和加载动作](../problems/linux-driver-no-dev-node.md#mdev-热插拔后没有-devvda)。有添加事件也要核对规则动作和返回码。 |
| 设备节点存在，应用却报 `Permission denied` | [先辨认失败路径](../problems/linux-driver-no-dev-node.md#设备节点存在却打不开为什么-devvda-报-permission-denied)，再核对规则处理过的事件与应用的实际附加组。 |
| 终端能看到节点，系统服务却报 `Operation not permitted` 或找不到路径 | [从服务进程区分设备策略和私有挂载](../problems/linux-driver-no-dev-node.md#systemd-服务找不到设备终端却能看到)，不要仅凭 `active` 推断读回成功。 |
| 设备拔出再接回，原服务读不到数据 | [比较旧描述符、旧路径和别名的读回](../problems/linux-driver-no-dev-node.md#设备重插后服务读不到数据)，确认是新一次接入后再查服务策略。 |
| 拔掉设备后服务还在运行，重新接入却没有新样本 | [查设备就绪、服务依赖和第二次读回](../problems/linux-driver-no-dev-node.md#拔掉设备后服务还在运行重插后服务没有重新启动)，先确认服务是否应随设备停止。 |
| 两块盘共用一个服务，拔掉第一块后第二块也读不了 | [比较请求的完整服务名](../problems/linux-driver-no-dev-node.md#插入第二个设备只启动一个服务)，再核对绑定对象和剩余设备的新样本。 |
| 第二块盘接入后服务仍没采到数据 | [区分等待设备、等待作业已消失和程序已启动后超时](../problems/linux-driver-no-dev-node.md#服务等待两块盘第二块盘晚到服务没启动)。 |
| 采样中断，服务停了但结果文件还在 | [按轮次区分半条记录和旧样本](../problems/linux-driver-no-dev-node.md#采样途中拔盘服务停止后还留下半条数据)，再查[消费者有没有重新打开文件](../problems/linux-driver-no-dev-node.md#文件已替换为什么仍读到旧样本)。 |
| 发布进程异常退出，未收到完成确认 | [比较替换前后的锁内读回](../problems/linux-driver-no-dev-node.md#写者异常退出没收到确认能直接重试吗)，判断是否需要重发同一结果。 |
| 服务一直运行，结果文件却从第 10 轮退回第 9 轮 | [对齐预检和提交顺序](../problems/linux-driver-no-dev-node.md#采样序号倒退先检查再替换为什么还会回退)，再查[锁住的文件是否被替换](../problems/linux-driver-no-dev-node.md#flock-加在结果文件上为什么失效)。 |
| 服务重新启动，两次第 1 轮的值一样 | [比较请求和文件的会话与轮次](../problems/linux-driver-no-dev-node.md#采集进程重启后读到旧样本)，再查[同一会话里的旧结果](../problems/linux-driver-no-dev-node.md#同一会话里读到上一轮结果)。 |
| 两块盘都出现了，却只有后到的那块能读 | [逐台对照内核事件、udev 完成顺序与进程读回](../problems/linux-driver-no-dev-node.md#两块盘同时插入为什么后插的设备先就绪)。 |
| 换了插入顺序，读数正常却用错了校准参数 | [从盘名追到配置与逐台输出](../problems/linux-driver-no-dev-node.md#交换接入顺序后读错配置)，再对比序列号、别名和独立标记。 |
| 换盘后设备号没变，读数是否还可信 | [从实际打开的描述符查到读取长度](../problems/linux-driver-no-dev-node.md#核对身份后换盘设备号没变却读错盘)，区分重开时拿错盘与原盘已移除。 |
| 内核警告 `deferred probe pending` | [对比模块未加载、匹配失败和等待资源](../problems/linux-driver-no-dev-node.md#deferred-probe-pending-与设备树匹配)，再核对同一设备当前是否绑定。 |
| 模块按名称能加载，启动时却报找不到 | [对比实际设备别名和模块索引](../problems/linux-driver-no-dev-node.md#gpio-keys-手动加载成功但自动加载失败)。 |
| 按键驱动已绑定，应用仍无响应 | [找对应的输入事件节点](../problems/linux-driver-no-dev-node.md#gpio-keys-已绑定却没有-devinputevent0)，再对照[按下和松开的键码](../problems/linux-driver-no-dev-node.md#有事件节点为什么收不到电源键)。 |
| sysfs 设备号和预期节点路径 | [只读核对设备类型和主次设备号](../problems/linux-driver-no-dev-node.md#linux-主机实测sysfs-有设备号为什么-dev-没有节点)。 |
| 电流记录及各区间时长 | [算电荷并检查是否漏采唤醒脉冲](../problems/battery-standby-current.md#唤醒脉冲和平均电流)。 |
| 升级前后校准值和配置文件 | [核对确认时机与冷启动读值](../../projects/connected-gateway-device/ota-persistence.md#校准值能否通过确认)。 |
| 新旧版本按硬件分组的观察数与返修数 | [比较实际比例和加权比例](../decisions/repair-analysis.md#固定硬件构成后再比返修率)，检查是否缺少可比组。 |

## 写法说明

按[知识模型](../knowledge-model.md)登记故障实体并填写完整 front matter，明确适用范围和验证状态。先写现象与待收集的信息，再以证据、假设、下一步、判据和排除条件组成决策表；实验须给出输入、工具、步骤、产物、可观察判据和失败分支。每个假设配可证伪的检查，避免将相关性当成根因；最后列修复、回归、压力与长稳、真实关联文档和评测题号。测量阈值依据具体型号手册及项目要求确定。实验方案不代表已经实测。
