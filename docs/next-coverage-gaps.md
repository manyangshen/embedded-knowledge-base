# 下一轮覆盖缺口与优先级

排序是维护者基于当前仓库案例和可获取证据的规划假设，不是现场频率统计。先看预期出现频率，再看误判代价，最后看能否获得原始日志、版本或测量；高代价低频问题仍需进入发布门禁。H/M 是相对判断，缺少工单数据时应以真实工单频次、严重度及可提供证据重新排序。所有成果需注明版本及模拟/实测边界。

| 顺位/方向 | 频率 / 误判代价 / 证据可得性及理由 | 先解决的具体问题 | 先修底层知识 | 可用开源项目（按目标版本核对） | 可验收成果 |
| --- | --- | --- | --- | --- | --- |
| 1 通信 | H / M-H / H：丢包与超时常见，计数和抓包较易获取，错判可能掩盖数据丢失 | UART ORE 与队列溢出如何分层；I2C NACK 发生在哪一拍 | 帧时序、缓冲与中断、上拉和采样 | [Zephyr](https://github.com/zephyrproject-rtos/zephyr)、[sigrok](https://sigrok.org/wiki/Main_Page) | 含原错、反例和逐层计数的案例；题集要求指出缺失层及可复现实验 |
| 2 MCU/RTOS | H / H / M：死锁、栈溢出影响运行，任务与寄存器记录需配置 | 中断延迟与优先级反转如何区分；DMA 完成却读旧值 | 调度、锁、异常帧、DMA 与缓存所有权 | [FreeRTOS-Kernel](https://github.com/FreeRTOS/FreeRTOS-Kernel)、[Zephyr](https://github.com/zephyrproject-rtos/zephyr) | 带版本、任务时间线和反例的主机/目标案例；测试不得仅凭症状断言根因 |
| 3 嵌入式 Linux/BSP | H / H / M：设备不绑定或启动失败常见，需完整内核及板级信息 | probe defer、设备树不匹配和模块未加载如何区分 | 启动链、设备树、驱动模型、依赖 | [Linux](https://github.com/torvalds/linux)、[Buildroot](https://buildroot.org/) | 固定版本 QEMU 或可公开日志复现，含三分支与错误配置反例、可运行验收题 |
| 4 硬件上电 | M / H / M：上电失败易损硬件，测点和电源波形不总可得 | 电源未达标、复位保持与时钟未起振如何先后隔离 | 供电时序、复位阈值、时钟、限流与测量负载 | [KiCad](https://www.kicad.org/)、[ngspice](https://ngspice.sourceforge.io/) | 标注测点和器件限值的最小电路与合成波形，含反例和目标板待验证项 |
| 5 测量与低功耗 | M / H / M：误测或漏算会导致续航判断错误，仪表和波形较难获得 | 表的负担电压或采样带宽如何扭曲睡眠电流；唤醒尖峰如何计入平均值 | 测量不确定度、积分、占空比、睡眠状态 | [Joulescope UI](https://github.com/jetperch/pyjoulescope_ui)、[sigrok](https://sigrok.org/wiki/Main_Page) | 带单位和采样率的电流轨迹、积分脚本、低采样率反例及仪表限制 |
| 6 量产维护 | M / H / L-M：现场返修及 OTA 掉电代价高，但分母和掉电证据常受限 | 总体返修率变化是否由硬件批次混杂；回滚后校准值是否保留 | 分层统计、暴露与随访、原子写入、启动状态机 | [MCUboot](https://github.com/mcu-tools/mcuboot)、[Zephyr](https://github.com/zephyrproject-rtos/zephyr) | 匿名分层 CSV 与混杂反例；逐写入点掉电矩阵及目标设备数据读回记录 |

现有[覆盖矩阵](coverage-matrix.md)记录领域状态；[返修分组](decisions/repair-analysis.md)和 [OTA 模拟](../projects/connected-gateway-device/ota-persistence.md)可作为下一轮题目起点，均不是现场因果或目标板证据。

## 通信方向进展（2026-12-24）

[UART 三个接收窗口](problems/uart-layer-loss.md#uart-的-ore-和队列满怎么区分)和 [I2C 三笔事务](problems/i2c-speedup-read-errors.md#i2c-最后一个字节的-nack-是谁发的)已配套[主机练习](../assistant/README.md#通信取证练习)和[反例测试](../assistant/tests/test_communication.py)。两组数据均为合成输入。现有[传感器基准](../projects/sensor-node-benchmark/README.md)注入的是字节丢失、读值错误和队列满，不会生成真实的 ORE 或 NACK。

仍缺同一目标设备上的原始记录与修复回归。UART 需要首个缺口前后的收发序号、带时间戳的 ORE、队列拒入记录和驱动版本。I2C 需要带触发条件的 SDA/SCL 波形、器件与手册版本、期望长度和失败位置。取得授权公开的记录后，在同一负载下比较修改前后，只改变一个因素。

## 主机实验能回答哪些问题（2026-12-25）

从[无板排障自测](routes/README.md#无板排障自测)进入六个对照。接手复核时，可以按下表收集缺失证据。

| 方向 | 现有证据 | 仍待验证 |
| --- | --- | --- |
| MCU 与 RTOS | [同一完成时刻的不同原因](problems/rtos-priority-inversion.md#rtos-对照实验分开量中断延迟和等锁时间)与[共用缓存行的数据丢失](problems/dma-cache-stale-data.md#dma-与计数器共用缓存行会丢掉谁的写入)均可在主机复现 | 目标内核版本、调度轨迹、缓存属性及真实 DMA 缓冲布局 |
| Linux | [主机设备号核对](problems/linux-driver-no-dev-node.md#linux-主机实测sysfs-有设备号为什么-dev-没有节点)、[VirtIO 块设备](routes/buildroot-qemu-linux.md#qemu-两次启动实验)和 [ARM64 按键](problems/linux-driver-no-dev-node.md#deferred-probe-pending-与设备树匹配)已有主机或 QEMU 记录，覆盖设备树匹配、模块加载、延迟探测、提供者恢复后重新绑定和节点可见性。[按键读回](routes/buildroot-qemu-linux.md#冷插拔与按键读回)已验证启动脚本按别名加载及两种键码。[Buildroot 外部工具链](routes/buildroot-qemu-linux.md#用外部工具链构建-buildroot-镜像)已构建镜像，在 QEMU 登录读回并对照错误根设备与控制台顺序。[运行中插拔虚拟盘](routes/buildroot-qemu-linux.md#qemu-热插拔与-mdev-实验)已验证 BusyBox mdev 监听、按别名加载、依赖索引恢复和重插。[udev 权限实验](routes/buildroot-qemu-linux.md#qemu-udev-权限实验)已对照事件类型、节点权限、账号加组和 `nodev` 挂载下非 root 进程的读回。[systemd 服务实验](routes/buildroot-qemu-linux.md#qemu-systemd-服务实验)已对照六组服务的允许列表、私有设备视图和真实读回。[重插实验](routes/buildroot-qemu-linux.md#qemu-重插实验)对照了旧描述符、磁盘序号、别名与原服务和重启后的读回。[服务自动启停](routes/buildroot-qemu-linux.md#qemu-服务自动启停实验)已验证虚拟盘就绪、服务随移除停止与再接入后的新样本 | 默认 glibc 工具链与主机 QEMU 从源码构建、实板输入 |
| Linux 多设备 | [双盘实验](routes/buildroot-qemu-linux.md#qemu-双盘实验)已对照固定服务与模板实例，移除和换盘后另一实例仍由原进程读到对应数据。[身份实验](routes/buildroot-qemu-linux.md#qemu-设备身份实验)已实测交换接入顺序、按设备选择配置及六种异常下的整组拒用。[换盘实验](routes/buildroot-qemu-linux.md#qemu-换盘实验)区分设备号复用与旧描述符短读，核对拒用旧配置及恢复读回。[并发实验](routes/buildroot-qemu-linux.md#qemu-并发实验)在两个 add 事件重叠时对调完成顺序，逐盘验证权限和非 root 读取。[等待设备实验](routes/buildroot-qemu-linux.md#qemu-等待设备实验)已区分双盘依赖的作业超时与程序启动超时，并验证重新触发和逐盘读回。[采样实验](routes/buildroot-qemu-linux.md#qemu-采样实验)验证两次读取间拔盘、停服清理、换盘恢复及旧描述符读回。[会话实验](routes/buildroot-qemu-linux.md#qemu-会话实验)已固定两块盘，对照服务重启、重载和两个子进程各自从 1 计数时的误收，验证用会话和请求号拒用旧样本 | 仍需在目标采集服务核对各写者的会话与请求号是否一致 |
| Linux 并行采样 | [双写者主机实验](problems/linux-driver-no-dev-node.md#并行采样时旧数据覆盖新数据)已实测先后两种提交顺序、锁内重读和替换、误锁结果文件、缺号、重复号以及替换前后写者异常退出时的重试 | 旧会话的写者仍在运行，新会话已从 1 开始，怎样阻止旧写者用较大的请求号覆盖新会话的结果 |
| 上电与测量 | [复位监控器的四种情况](../02-进阶知识/复位电路与电平转换故障排查.md#四条合成波形)与[电荷积分](problems/battery-standby-current.md#唤醒脉冲和平均电流)使用合成数据 | 同步模拟波形、量程切换、带宽和测量电路压降 |
| OTA | [配置前缀写入](../projects/connected-gateway-device/ota-persistence.md#逐字节检查配置写入中断)覆盖 0～13 字节和校准值读回 | 真实擦写单元、确认记录损坏后的恢复策略与实机掉电读回 |
