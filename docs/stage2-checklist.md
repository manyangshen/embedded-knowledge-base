# v2 第 2 阶段交付核查表

核查日期：2026-12-02。以下计数以仓库当前文件、ID 登记表和下列检查命令为准；文档实验范围和待复核状态以各篇为准。

## 领域专题

| 领域 | 新增文档 ID | 篇数 |
| --- | --- | ---: |
| D01 数学物理与电路基础 | ekb-doc-000124–000127 | 4 |
| D02 编程语言与软件基础 | ekb-doc-000128–000131 | 4 |
| D03 编译链接与工具链 | ekb-doc-000132–000135 | 4 |
| D04 处理器架构与芯片平台 | ekb-doc-000136–000139 | 4 |
| D05 板级硬件与信号完整性 | ekb-doc-000140–000143 | 4 |
| D06 外设总线与通信 | ekb-doc-000144–000147 | 4 |
| D07 系统软件与操作系统 | ekb-doc-000148–000151 | 4 |
| D08 存储启动与生命周期 | ekb-doc-000152–000155 | 4 |
| D09 质量与可靠性 | ekb-doc-000156–000159 | 4 |
| D10 应用技术：感知、信号与控制 | ekb-doc-000160–000163 | 4 |
| D11 工程协作与生产 | ekb-doc-000164–000167 | 4 |
| D12 行业应用入口 | ekb-doc-000168–000171 | 4 |
| D13 物联网、边缘计算与嵌入式 AI | ekb-doc-000172–000175 | 4 |
| D14 安全与容错 | ekb-doc-000176–000179 | 4 |
| 合计 | ekb-doc-000124–000179 | **56** |

## 深度文档（10 篇）

- [中断与 DMA 深度](deep/interrupt-and-dma.md)：D04，`ekb-doc-000180`。
- [缓存一致性深度](deep/cache-coherency.md)：D04，`ekb-doc-000181`。
- [RTOS 调度与优先级反转深度](deep/rtos-scheduling-priority-inversion.md)：D07，`ekb-doc-000182`。
- [I2C/SPI/UART 时序深度](deep/i2c-spi-uart-timing.md)：D06，`ekb-doc-000183`。
- [启动过程与链接脚本深度](deep/boot-process-and-linker-script.md)：D03、D08，`ekb-doc-000184`。
- [OTA 与掉电一致性深度](deep/ota-power-loss-consistency.md)：D08、D14，`ekb-doc-000185`。
- [低功耗设计深度](deep/low-power-design.md)：D09、D04，`ekb-doc-000186`。
- [HardFault 定位深度](deep/hardfault-diagnosis.md)：D04，`ekb-doc-000187`。
- [CAN 总线深度](deep/can-bus-deep.md)：D06，`ekb-doc-000188`。
- [嵌入式 Linux 驱动模型深度](deep/linux-driver-model.md)：D07，`ekb-doc-000189`。

各文记录的主机示例环境为 Linux / `gcc (Debian 14.2.0-19) 14.2.0`；编译命令、输入与结果见各篇的验证实验。该结果限于文中主机示例，目标硬件和目标工具链未验证。

## 新诊断路径（4 条）

- [设备跑几小时自己重启诊断路径](diagnosis/device-random-reboot.md)：D09、D05，`ekb-fault-000003`。
- [HardFault 偶发诊断路径](diagnosis/hardfault-intermittent.md)：D04，`ekb-fault-000004`。
- [I2C 偶发 NACK/总线挂死诊断路径](diagnosis/i2c-nack-bus-hang.md)：D06、D05，`ekb-fault-000005`。
- [低功耗唤醒后外设异常诊断路径](diagnosis/low-power-wake-peripheral.md)：D04、D09，`ekb-fault-000006`。

## 来源、元数据与检查

- [来源索引](../sources/README.md)：14 个领域页共 **71 条**；按领域条目计数，跨域重复资料分别计入。
- 元数据覆盖：**195 个内容实体**均有唯一 ID，其中文档 **189** 篇（原有 123 + 新领域 56 + 深度 10），诊断路径 **6** 条（原有 2 + 新增 4）。因此按原有 123 加本阶段新增 70 项为 193，另加原有 2 条诊断路径得到 195。来源索引与本核查表是导航或设计文件，不纳入内容实体。
- `python3 tools/add_metadata.py`：首次运行处理 195 个文件，新增头部 0、补齐字段 0，变更 1 个文件（登记表）；第二次处理 195 个文件，变更 **0**，验证幂等。已有字段均保留。
- `python3 tools/check_links.py`：本地相对链接失效 **0**。该检查不验证外部链接、锚点或技术内容。
- Git 工作区：使用 `git status --short --untracked-files=all` 按文件计数，**修改 15 个、新增（未跟踪）86 个，共 101 个**；含阶段 2 原有工作及本次整合，未提交、未推送。

[覆盖矩阵](coverage-matrix.md)记录 14 域成熟度依据和待补缺口；[全局索引](../索引/全局索引.md)汇总文档、诊断与来源。
