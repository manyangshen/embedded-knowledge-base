# 第四轮冻结设计决策（2026-12-04）

本页记录产品 V5、V6 和本轮负责人指令下的设计取舍。器件额定值、时序裕量和实板性能归入各自的验证记录。产品输入为 `1788fa55d97664eec6176f79e6aa9ae866259cd1`。

| 冻结项目 | 设计决策与实施状态 | 来源和章节 |
| --- | --- | --- |
| 专用 SFIO 和 CSI | 省略所有 CSI 摄像头、DP、原生 GbE、USB1/2 和全部 USB SS，仅用 PCIe0/C4 x4。未用的各 CSI 数据和时钟、DP 主链路和 AUX、GbE MDI/LED、USB 和 PCIe 数据/时钟脚按检查表逐针 NC。原理图已落入候选。 | DG-10931-001 v1.5 §7、§8、§9、§10、§14.2；随附 Schematic Checklist 0.3 的 `Disp_Cam` 38–45、`USB_PEX` 41–45、`Ethernet` 15–17 |
| GPIO 和低速接口 | 最小外部 GPIO 保留 J15.124 GPIO02、J15.126 GPIO03，模块侧 1.8 V，外侧 3.3 V，方向和上电默认状态需跟 pinmux 及电平转换一并实现。UART0 只保留 J15.99 TX 与 .101 RX，采用电平转换和防反灌；ACK 提供协议流控。GPIO00 用于 USB0 VBUS 检测。未分配的 MPIO 按表 14-1 NC。GPIO08/14 不分配风扇监控或 PWM，具体散热方案仍须满足 V6。 | DG v1.5 表 4-2、表 7-8、§12.3、§13.1、表 14-1；产品 V5 接口和 V6 主线 |
| SSD ALERT# | 最小版仅用 PCIe 带内 NVMe，省略带外 SMBus 管理。J2.44 NC 已进原理图，选型需确认 SSD 支持该构型。P3768 的 GPIO10 管理支路作为支持该功能时的参考。 | PCI-SIG PCI Express M.2 r4.0 v1.0 §3.3 表 3-26、表 3-29、§5.2 和表 5-8；SP-11324-001 v1.3 表 2-7；P3768 A04 Concept 第 21–22 页 |
| SSD SUSCLK | J2.68 保留主机 32.768 kHz 时钟，优先使用 P3768 J11 的独立 3.3 V 振荡器和 33 Ω 串联阻尼，电源来自受控 SSD 电源。按 SSD 的电平、功耗状态和时钟要求复核后落图。候选的 J2.68 仍开放。 | M.2 r4.0 v1.0 表 3-26、表 3-29、表 5-8；SP v1.3 表 2-7；P3768 A04 Concept 第 21 页 |
| 5 V SoM | 保护后的 12 V 输入降压到 5 V 接全部 VDD_IN 供电脚。固定 5 V 方案省略 MODULE_ID 上拉。采用 V5 预算，先核实模块料号、供电容差、纹波、启动瞬态和关断保持能量，再确定保护、稳压器、去耦和布局。VDD_IN 尚未实现。 | DG v1.5 表 6-1、§6.1 及图 6-1/6-2；Checklist `Power` 27–43；P3768 A04 Concept 第 8–12 页；V5 电源预算 |
| 受控 3.3 V SSD、输入回流 | 从保护后 12 V 派生受控 3.3 V，遵循 SYS_RESET# 释放后才供电的顺序，接全部 J2 供电脚。12 V 输入负端、保护和稳压器回流、SoM 及 SSD GND 接实体地铜，最小化功率开关热回路并保证信号参考面连续。真实输入供电回路和器件仍未实施。 | DG v1.5 §6.1、图 6-4/6-5；Checklist `Power` 19、29、37–43；P3768 A04 Concept 第 8–12、21 页；M.2 r4.0 v1.0 表 3-26 |
| POWER_EN / SHUTDOWN_REQ# / SYS_RESET# | 采用接电自动启动。5 V 稳定后拉高 POWER_EN；SHUTDOWN_REQ# 拉低后，电平兼容的监督电路应立即撤销 POWER_EN。突然掉电时按检查表保持 VDD_IN 高于 3.0 V 至少 10 ms。SYS_RESET# 释放后才使能与模块接口相连的供电，外部复位使用开漏拉低。尚缺监督器、实际器件接法和保持能量设计。 | DG v1.5 表 6-1、§6.1、§6.2，图 6-4 至 6-7；Checklist `Power` 27–43；P3768 A04 Concept 第 12 页 |
| USB0 恢复 | 用设备模式的 USB 2.0 Micro-B 最小拓扑。J15.109/.111 接 D−/D+，接口侧做 ESD，外部 VBUS 经 5 V 到 1.8 V 检测电路接 GPIO00，避免反灌。复位释放时拉低 FORCE_RECOVERY# 进入恢复。板背常开 JP1 到地已实现，连接器、ESD、VBUS 检测及配对布线尚未实施。 | DG v1.5 §3.2、§7.1 图 7-1、表 7-7/7-8；Checklist `High_Priority` 9 和 `USB_PEX` 10–11；P3768 A04 Concept 第 5、13 页 |
| PCIe 回流和长度 | 八层候选，In1/In3/In6 为地参考层。保留原参考面筛查的采样口径。七对走线用 45° 走线段做平面长度补偿，TX 计入串联电容两侧。制造叠层、垂直时延、差分耦合和回流仍待验。 | DG v1.5 §7.2.1 表 7-10、§17.5 表 17-2；V5 工艺输入 |

## 来源版本

- DG-10931-001 v1.5，2026 年 2 月的官网 PDF。随附的 `Jetson_Orin_NX_Orin_Nano_Schematic_Checklist.nvxlsx` 由 PDF 嵌入附件提取，工作簿 Revision History 最新列为 0.3。 [NVIDIA 模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide)
- SP-11324-001 v1.3，2024 年 12 月。 [NVIDIA 载板规格](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf)
- P3768 A04 20230320，使用 ZIP 内的 `P3768_A04_Concept_schematics.pdf` 核对参考连接。 [NVIDIA 参考设计](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_reference_design_files_a04_20230320.zip/)
- PCI Express M.2 Specification Revision 4.0 Version 1.0，Socket 3 条文及平台端针表；资料来源为 PCI-SIG 版面及其公开镜像。 [PCI-SIG 版本记录](https://pcisig.com/PCIExpress/Specs/M.2/_4.0_1.0) · [规范文本镜像](https://dokumen.pub/pci-express-m2-specification-revision-40-version-10.html)

[来源文件散列](../evidence/signoff-r4-20261204/follow-up/frozen-input/public-sources-sha256.txt) · [118 项逐项处置](../evidence/signoff-r4-20261204/follow-up/frozen-input/erc-decisions.csv) · [检查数据与签核状态](quality-upgrade-round4-signoff-2026-12-04.md)
