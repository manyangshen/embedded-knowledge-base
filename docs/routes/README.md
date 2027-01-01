# 三条先修路线

从三个问题选择入口；三条路线可以交叉学习，遇到不熟悉的概念按链接回看。每步先预测、再实验、记录结果；目标板实验依赖具体板卡、工具和器件手册，文中的算例与实验方案不是目标板实测报告。

| 入口问题 | 路线解决什么 | 适合谁 | 与另两个问题的关系 |
| --- | --- | --- | --- |
| 板上电压和波形为何这样？ | [电路与信号](circuit-and-signal.md)：从电流回路、测量到采样、边沿和总线上拉 | 首次接触电路或需要看懂波形的读者 | 波形由程序配置产生；波形变化的先后和速率需要时间与数据流解释。 |
| 程序如何让硬件工作？ | [程序与硬件](program-and-hardware.md)：从源代码、映像、复位到变量、寄存器和外设 | 会用电脑但刚接触单片机的读者 | 寄存器配置最终体现为电路上的信号；中断和数据搬运需要时间与数据流知识。 |
| 数据何时产生、为何延迟或丢失？ | [时间与数据流](time-and-dataflow.md)：从周期和时序到缓冲、队列、吞吐与延迟 | 会阅读简单程序、需要理解采集和通信过程的读者 | 时间线可对应电路波形；缓冲和中断由程序与硬件共同实现。 |

完全零基础建议先读电路路线前两步和程序路线前三步，再进入时间与数据流；三条路线均有按现象反查的入口。涉及器件电气限值、寄存器、测量仪器接地及实验条件时，以具体型号手册、原理图和仪器说明为准。

## 无板实践路线

想知道为什么 `/dev/vda` 没出现，先看[两次启动的六个观测点](../problems/linux-driver-no-dev-node.md#qemu-没有-devvda)，只需 Python 就能核对记录。装有 QEMU 可以[亲自启动两次 Linux](buildroot-qemu-linux.md#qemu-两次启动实验)，观察加载驱动和挂载 devtmpfs 前后的区别。

想查开机后插入的盘为什么没有节点，做 [QEMU 热插拔与 mdev 实验](buildroot-qemu-linux.md#qemu-热插拔与-mdev-实验)。先判断[拔盘后模块还在](../problems/linux-driver-no-dev-node.md#拔掉设备后模块还在重插成功说明什么)会怎样影响下一次插入。

节点已经出现，应用还是读不了，做 [udev 权限实验](buildroot-qemu-linux.md#qemu-udev-权限实验)。比较同一账号下的旧进程与新进程分别读到了什么。

终端能看到设备，系统服务却读不了，做 [QEMU systemd 服务实验](buildroot-qemu-linux.md#qemu-systemd-服务实验)。只改每组的设备策略或私有视图，观察同一个读取程序在哪里失败。

如果只在拔盘重插后失败，做 [QEMU 重插实验](buildroot-qemu-linux.md#qemu-重插实验)。同一块虚拟盘、同一个别名，为什么原服务有时能读，有时只读到 0 字节？

想让服务随设备启停，做 [QEMU 服务自动启停实验](buildroot-qemu-linux.md#qemu-服务自动启停实验)。两个服务最后都在运行，哪个读到了第二次接入的数据？

两块盘几乎同时接入，试试 [QEMU 并发实验](buildroot-qemu-linux.md#qemu-并发实验)。为什么队列还没清空，应用已能读到其中一块盘？

同一个服务要读两块盘，做 [QEMU 等待设备实验](buildroot-qemu-linux.md#qemu-等待设备实验)。第二块盘晚到时，怎样区分程序还没执行和执行后卡住？

读完第一块、还没读第二块就拔盘，做 [QEMU 采样实验](buildroot-qemu-linux.md#qemu-采样实验)。服务恢复了，为什么消费者还读到上一次的结果？

若重启后轮次又从 1 开始，做 [QEMU 会话实验](buildroot-qemu-linux.md#qemu-会话实验)。让两次第 1 轮的读数相同，找出哪一次属于旧进程。服务没重启却读到更小的请求号，试试[并行发布的主机实验](../problems/linux-driver-no-dev-node.md#并行采样时旧数据覆盖新数据)。

两块盘同时在位时，做 [QEMU 双盘实验](buildroot-qemu-linux.md#qemu-双盘实验)。拔掉第一块再换入另一块，怎样确认留下的那块盘仍由原进程读取？

如果两块盘都能读，交换接入顺序后总和也没变，试试 [QEMU 设备身份实验](buildroot-qemu-linux.md#qemu-设备身份实验)。检查每块盘用的增益是否正确，再给两块盘设置相同的序列号做对照。

核对配置后发生热插拔，做 [QEMU 换盘实验](buildroot-qemu-linux.md#qemu-换盘实验)。重新打开旧路径和保留原描述符，哪种情况会把 B 的读数算成 A 的结果？

想排查设备树绑定，试试 [ARM64 按键实验](buildroot-qemu-linux.md#arm64-设备树与-gpio-按键实验)。先猜一猜，为什么改错 compatible 以后仍能绑定？再用[五组实际观测](../problems/linux-driver-no-dev-node.md#deferred-probe-pending-与设备树匹配)核对。

想从源码构建系统，进入 [Buildroot 配置与依赖检查](buildroot-qemu-linux.md#buildroot-配置与依赖检查)。可用[外部工具链构建镜像](buildroot-qemu-linux.md#用外部工具链构建-buildroot-镜像)，在 QEMU 串口登录后再[故意改错根盘或控制台](buildroot-qemu-linux.md#用同一对镜像复现四种启动结果)。

## 无板排障自测

每道题先写下能确定的结论，再写一条还缺的证据。点开题目核对推理，答不准的地方可以跟着链接复现。以下均为教学情境。

<details>
<summary>1. 上电后 40 ms，复位脚还低。手册给的最大释放延时为 37 ms，已经超时了吗？</summary>

先找对计时起点。假设电源刚在第 30 ms 越过上升门限，手动复位始终无效，其他条件满足手册要求，此时只过去 10 ms。应同步量电源、手动复位和复位输出，确认从哪一个边沿开始计时。对照[上电波形甲到丁](../../02-进阶知识/复位电路与电平转换故障排查.md#四条合成波形)。

</details>

<details>
<summary>2. 事件在 2 ms 到达，任务在 5 ms 就绪，7 ms 请求锁，8 ms 获锁。它等了 6 ms 的锁吗？</summary>

等锁只有 1 ms。事件到就绪用了 3 ms，就绪到请求又用了 2 ms。要区分中断占用、调度等待和任务本身的工作，还得找 ISR 入口和首次运行时间。判断优先级反转还需要持锁者及抢占轨迹。复现[相同完成时刻的两条时间线](../problems/rtos-priority-inversion.md#rtos-对照实验分开量中断延迟和等锁时间)。

</details>

<details>
<summary>3. 缓存行长 32 字节，96 字节接收区首尾都对齐，能让 CPU 和 DMA 各管一半吗？</summary>

若按整行维护非一致缓存，两个半区仍会相互影响。分界在偏移 48，两边共用偏移 32～63 这一行。先画出行边界，再核对控制器允许的块大小和帧长。复现[共享一行时两种写入丢失](../problems/dma-cache-stale-data.md#dma-与计数器共用缓存行会丢掉谁的写入)。

</details>

<details>
<summary>4. Linux 应用能找到设备文件。路径指向的字符设备号为 1:5，目标在 sysfs 中为 1:3，接下来查权限吗？</summary>

两者次设备号不同。先核对符号链接指向、挂载视图和节点映射，再查访问权限。仅根据路径能找到文件，无法证明应用访问到了目标设备。试试[用 /dev/zero 充当错误路径](../problems/linux-driver-no-dev-node.md#linux-主机实测sysfs-有设备号为什么-dev-没有节点)。

</details>

<details>
<summary>5. 每毫秒内有 100 µs 消耗 3010 µA，余下 900 µs 消耗 10 µA。每毫秒读到一次 10 µA，能按它算续航吗？</summary>

周期平均是 `(3010 × 100 + 10 × 900) / 1000 = 310 µA`。固定相位的瞬时读数可能每次都避开唤醒段。先确认仪表给的是点读数还是整窗均值，再检查带宽与缺样。试算[改变起始相位的电流轨迹](../problems/battery-standby-current.md#唤醒脉冲和平均电流)。

</details>

<details>
<summary>6. OTA 后新配置的 CRC 正确，校准值恰好等于出厂值。可以确认新版本吗？</summary>

证据还不够。旧配置也可能本来就用出厂值。先读取迁移前样本，按单位和比例换算后比较，再用一个有效的非默认值做对照，同时验证回滚后的读值。复现[格式正确但数值错误的迁移](../../projects/connected-gateway-device/ota-persistence.md#校准值能否通过确认)。

</details>

回看自己的答案。如果找错了计时起点，先读[时间与数据流](time-and-dataflow.md)。如果拿不准探头和仪表能看见什么，回到[电路与信号](circuit-and-signal.md)。如果混淆了地址、设备或配置的归属，沿[程序与硬件](program-and-hardware.md)检查程序实际访问的对象。
