# 第三轮 ERC 135 项处置独立复核

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-astra |
| 推理档 | high |
| 输入提交 | `405e640`（`405e6405dfb942c89b8942703ede757114a0288c`） |
| 产物路径 | `docs/quality-upgrade-round3-erc135-review-2026-12-04.md` |
| 日期 | 2026-12-04（指定记录日期，VM 复跑于 2026-12-03 UTC） |

**第 1、2、3、5 项通过。第 4 项不通过，仅因后续验收条件表述不完整。** PCIe 缺口统计、局部根因、隔离试验和两条待选路径均得到支持。候选仍有 134 条 ERC 错误，相邻地铜筛查仍为 `FAIL`，产品签核继续开放。

知识库 HEAD 与输入提交一致。第三轮记录和证据是另外提供的未跟踪输入。记录的 SHA-256 为 `5a44422c9a1cda71b1140c72ddfa460045e1730714241a50ac22d1d813feb7f6`，证据清单的 SHA-256 为 `c2bc63cedfe95ea8d6838c3a7270b1a86378f46d5fea28486603eef6be31345a`，清单 31/31 项校验通过。以 KiCad 10.0.8 在新建临时目录 `/tmp/erc135-r3-replay-NeavG6N7` 重建前后候选及删线对照板，重放脚本退出 0。以下计数独立读取 JSON、CSV、重导出的 XML 网表及重填后的 PCB 得出。[被复核记录](quality-upgrade-round3-erc135-2026-12-04.md) · [证据清单](../evidence/erc135-r3-20261204/SHA256SUMS) · [重放脚本](../evidence/erc135-r3-20261204/replay.sh)

## 1. 135 项完整性与 ERC、DRC 对账　通过

从输入提交的二轮 CSV 筛出 135 条“未关闭”，按原编号与三轮 CSV 核对，135 个编号均唯一。逐行以图页 UUID 路径、诊断类型、严重度、引脚对象 UUID、KiCad 原始对象描述、X/Y 坐标组成键，并保留重复次数。修复前全部 135 条、修复后仍开放的 134 条，各自与对应 ERC JSON 完全相等。漏列、重复、多列和新增诊断均为 0。J2.68 的 ERC-161 与 ERC-163 共用引脚 UUID，按诊断类型分别计数。处置为**关闭 1、书面豁免 0、需产品决策 134**。134 行均填写了依据、来源和两种选项各自的后果。[二轮编号](../evidence/product-signoff-r2-20261204/erc-items.csv) · [三轮处置表](../evidence/erc135-r3-20261204/erc-items.csv)

| 原始报告成员 | 修复前 | 修复后 |
| --- | ---: | ---: |
| ERC 未连接引脚／输入无驱动／电源输入无驱动 | 133／1／1 | 132／1／1 |
| ERC 错误／警告／排除 | 135／0／0 | 134／0／0 |
| DRC 违规错误／警告／排除 | 0／0／0 | 0／0／0 |
| DRC 未连接／原理图一致性问题 | 0／0 | 0／0 |
| 完全忽略的类型数，ERC／DRC | 4／0 | 4／0 |
| CLI 退出码，ERC／DRC | 5／0 | 5／0 |

复跑启用全部严重度，DRC 同时重填及检查原理图一致性。四份复跑 JSON 各自仅去掉顶层 `date` 后与第三轮归档全文一致。唯一消失的诊断是 ERC-130。[前 ERC](../evidence/erc135-r3-20261204/before/erc.json) · [后 ERC](../evidence/erc135-r3-20261204/after/erc.json) · [前 DRC](../evidence/erc135-r3-20261204/before/drc.json) · [后 DRC](../evidence/erc135-r3-20261204/after/drc.json)

## 2. ERC-130 的关闭依据　通过（限 5 V SoM 候选）

DG-10931-001 v1.5 第 18 页 §6.1 规定载板须支持 5 V，支持扩展 VDD_IN 的载板才需要在第 217 脚上拉并按模块标识选择电压。SP-11324-001 v1.3 第 1 页另有固定 5 V、载板不装 MODULE_ID 上拉的实例。产品提交 `1788fa5` 的 V5 第 15 行将 12 V 列为板级输入，拟经转换向 SoM 供 5 V。在该方案下，J15.217 可以标 NC。若引入宽压供电，必须重审识别与切换。实际 5 V 源仍由 ERC-153 追踪。[NVIDIA 模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [NVIDIA 开发板规格](https://developer.nvidia.com/embedded/downloads#?search=Jetson%20Orin%20Nano%20Developer%20Kit%20Carrier%20Board%20Specification) · [V5 第 15 行](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/requirements/v5-frozen-design-input.md#L15)

修复前诊断为 `pin_not_connected`，对象 `db93ce94-1943-4761-a352-76b618680302`，J15.217 `GND(MODULE_ID)`，位置 (104.14, 133.35) mm。三轮补丁只在该坐标增加一个 NC，标记总数 39 → 40。前后 220 个网名及全部引脚成员一致。唯一的类型变化发生在该单端点，由 `passive` 变为 `passive+no_connect`。ERC 对象差集减少 1、增加 0。[三轮补丁](../evidence/erc135-r3-20261204/patches/round3.patch) · [网表对照](../evidence/erc135-r3-20261204/verification.json)

## 3. 条件性 NC 和其他待决项抽查　通过

| 条目及当前结果 | 可标 NC 的依据和前提 | 保留功能的选项及后果 |
| --- | --- | --- |
| ERC-126，J15.213 CAM_I2C_SCL，单端点、未连接 | DG 第 10 章将其定义为带模块侧 3.3 V 上拉的相机 I²C 时钟，表 14-1 允许未用 I²C 悬空。确认相机与其他 I²C 外设均不使用本总线后，两脚可一并标 NC。 | 用作相机或其他兼容外设的时钟，需与 SDA 成对连接，并核对已有上拉、负载和供电域。 |
| ERC-128，J15.215 CAM_I2C_SDA，单端点、未连接 | 同一总线的双向开漏数据脚，适用同一条款。选择 NC 同时放弃该总线的数据通道。 | 保留双向 SDA，并与 SCL 一同核对目标器件、电平及掉电状态。 |
| ERC-156，J2.10 LED，单端点、未连接 | SP 第 14 页表 2-7 明列参考板 x4 插座 J11 的 6、8、10 脚未用。产品确认不装活动灯且所选 SSD 允许悬空后，才可标 NC。 | 保留硬件活动指示，按 SSD 输出极性、电流能力设计指示灯、限流及必要驱动。 |

三行的选项、前提和功能后果完整。另从三轮候选复制一份原理图，只给这三脚加 NC，KiCad 返回 `Found 131 violations`、退出 5。相对正式候选 134 条，逐对象仅消失上述三条，新增 0。该实验验证诊断归属，产品尚未作出这三项选择。[逐项依据](../evidence/erc135-r3-20261204/decision-basis.tsv) · [DG 第 10、14 章](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [SP 表 2-7](https://developer.nvidia.com/embedded/downloads#?search=Jetson%20Orin%20Nano%20Developer%20Kit%20Carrier%20Board%20Specification)

另抽查 **12 条**，覆盖允许悬空但用途待定的接口、专用信号、真实供电和 SSD 特性。下表“单端点”及端点数均来自本次重导网表。每条仍报 error；样本中可凭现有设计直接关闭或已有书面依据可豁免而被漏列的条目为 **0**。[处置表](../evidence/erc135-r3-20261204/erc-items.csv) · [V5 冻结输入](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/requirements/v5-frozen-design-input.md) · [模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [开发板规格](https://developer.nvidia.com/embedded/downloads#?search=Jetson%20Orin%20Nano%20Developer%20Kit%20Carrier%20Board%20Specification)

| 条目 | 原始结果 | 保留待决的理由 |
| --- | --- | --- |
| ERC-001，J15.3 CSI1_D0_N | 单端点，未连接 | DG §14.2 将专用 CSI 的未用端接指向附件。现有证据缺少该脚的附件条目，省略摄像头控制脚不足以决定差分数据脚端接。 |
| ERC-060，J15.99 UART0_TXD | 单端点，未连接 | V5 要求外部 3.3 V TTL UART，端口未定。表 14-1 的悬空条件取决于最终是否使用 UART0。 |
| ERC-068，J15.109 USB0_D_N | 单端点，未连接 | DG 第 3 章指定 USB0 用于强制恢复。与 USB 调试口共用或留给工装，都需落实差分连接。 |
| ERC-076，J15.118 GPIO01/CLK | 单端点，未连接 | GPIO 排针已列入需求，GPIO01 的位置和时钟复用尚未分配，直接 NC 会排除该选择。 |
| ERC-102，J15.185 I2C0_SCL | 单端点，未连接 | 表 14-1 允许未用 I²C 悬空。尚缺 I2C0 连同 SDA 是否留给外设的决定。 |
| ERC-145，J15.233 SHUTDOWN_REQ* | 单端点，未连接 | DG §6.1 要求模块请求关断时载板撤销 POWER_EN，候选缺少响应电路。 |
| ERC-149，J15.237 POWER_EN | 单端点，未连接 | 主电源稳定后需使能，上述关断时需撤销。自动启动和按键启动均需电源控制源。 |
| ERC-153，J15.252 VDD_IN | 同网 10 个端点，隐藏脚仍报未连接 | 十个模块电源脚仍缺实际 5 V 源。关闭 MODULE_ID 后这条诊断仍在。 |
| ERC-157，J2.12 3V3 | 同网 9 个端点，未连接 | SSD 供电脚虽同网，V5 要求的受控 3.3 V 供电源和保护仍待实现。 |
| ERC-161，J2.68 SUSCLK | 单端点，`pin_not_connected` | SP 表 2-7 的 J11.68 提供 3.3 V、32 kHz 时钟。所选 SSD 是否允许省略尚待确认。 |
| ERC-163，J2.68 SUSCLK | 同一 UUID，`pin_not_driven` | 输入无驱动是另一条诊断。供钟方案还需确认电平和时序，J15.210 的 1.8 V 输出不能直接视为符合要求。 |
| ERC-164，J2.1 GND | `/GND` 有 82 个端点，`power_pin_not_driven` | 实际电源入口和回流尚未实现。仅加 PWR_FLAG 虽可表达驱动，无法补全电流回路。 |

## 4. PCIe 相邻地铜与后续验收　不通过（验收条件不完整）

**采样与根因通过。** 在重填板上按物理层序读取紧邻层 `/GND` 区，逐段按原规则取间隔不大于 0.1 mm 的中心线中点，分别测试填铜命中与轮廓包含。只纳入 `/PCIE0_`、`/C_PCIE0_` 前缀，含 CLKREQ、PERST，未含 `/PCIE_WAKE`。每个缺失点的线段 UUID、点索引和原因均与归档 342 个连续区间一致。前后均为 349 段、304 段有缺口、跳过圆弧 0、筛查退出 1。[产品原筛查脚本](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/evidence/step3-baseline-adoption-20261203/reference_screen.py) · [段清册](../evidence/erc135-r3-20261204/before/reference-segments.json) · [缺口区间](../evidence/erc135-r3-20261204/before/reference-gaps.csv)

| 信号层 | 采样 | 命中地铜 | 紧邻层无填充地铜区 | 在紧邻地铜区轮廓内仍缺铜 |
| --- | ---: | ---: | ---: | ---: |
| F.Cu | 541 | 186 | 0 | 355 |
| In1.Cu | 1,926 | 0 | 1,926 | 0 |
| In2.Cu | 2,641 | 2,340 | 0 | 301 |
| In3.Cu | 2,776 | 0 | 2,776 | 0 |
| In4.Cu | 1,423 | 1,033 | 0 | 390 |
| In5.Cu | 1,558 | 1,201 | 0 | 357 |
| In6.Cu | 1,277 | 0 | 1,277 | 0 |
| B.Cu | 938 | 651 | 0 | 287 |
| **合计** | **13,080** | **5,411** | **5,979** | **1,690** |

只有 In1、In3、In6 有已填地铜区，三层上的信号两侧均无地铜区，共缺 5,979 点。另 1,690 点虽位于相邻地铜区的轮廓内，重填后未命中。轮廓外缺失 0 点，两类缺失合计 7,669 点。[修复前筛查](../evidence/erc135-r3-20261204/before/reference-screen.json) · [修复后筛查](../evidence/erc135-r3-20261204/after/reference-screen.json)

**隔离试验通过。** B.Cu 的 `/PCIE0_RX1_P` 段 `40006c60-ca43-4549-8f3f-74b2177af14e` 从 (49.95, 4.55) 至 (51.60, 4.55) mm。其正上方 In6.Cu 的 `/PCIE0_RX3_N` 段 `6a05ab47-c93c-4e4b-9449-6e6590788736` 横跨同一 x 区间，线宽 0.20 mm，中心线在投影上仅相距 0.0244 mm。对照板仅删除该信号段再重填，目标段覆盖 **0/17 → 10/17**。余下 7 点位于 y=4.55、x=49.998529 至 50.580882 mm。该走线的局部影响得到复现，余下 7 点的成因仍待定位。对照 DRC 为 `via_dangling`、`track_dangling` 警告各 1，RX3_N 未连接错误 1，一致性问题 0，退出 5。正式候选保留该段。[隔离前后坐标](../evidence/erc135-r3-20261204/probe/segment-coverage.json) · [对照 DRC](../evidence/erc135-r3-20261204/probe/drc.json)

**两条待选路径通过。** 其一保留 8 层，重新分配连续专用地层并成对重布，代价是其他信号与电源层资源减少。其二调整叠层或移动 J15、J2 及串联电容后重布，需确认板厂能力、机械包络、成本与排期。两条路径都保留 Gen3 x4 端点及串联电容拓扑，要求核实差分配对、整条路径的参考铜连通、换层回流和阻抗。DG 表 7-10 指定 GND 参考面及 85 Ω 差分标称值（±15%），V5 的 90 Ω 目标须结合所选 SSD 和板厂叠层确认。[原记录末节](quality-upgrade-round3-erc135-2026-12-04.md) · [DG 表 7-10、17-2](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide)

**验收条件不通过。** 原记录末段列出 DRC 零错误、零未连接、零一致性问题，遗漏零警告。本轮实际 DRC 使用全严重度并要求退出 0，后续按文字验收会放过仅有警告的回归。另外，“0 个未覆盖样本”未完整表达原脚本的成功条件。若没有纳入的直线段，或重布出现被跳过的圆弧，即使未覆盖中点为 0，原脚本也返回 `FAIL`。两条路径验收均应记录原筛查返回 `SCREEN_ONLY`、退出 0（有效线段大于 0、跳过圆弧 0、未覆盖点 0），全严重度重填 DRC 退出 0 并分别报告零错误、零警告、零未连接、零一致性问题。整条回流与阻抗仍按原记录独立检查。此缺项影响后续验收，对本次筛查 `FAIL` 和 DRC 实测零警告的判定无影响。[原验收文字](quality-upgrade-round3-erc135-2026-12-04.md) · [原脚本判定](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/evidence/step3-baseline-adoption-20261203/reference_screen.py#L19) · [候选 DRC 日志](../evidence/erc135-r3-20261204/after/drc.log)

## 5. 产品原文件 SHA-256　通过

对产品 `CLEAN_SHEET_IN_PROGRESS/` 递归重新枚举并计算 SHA-256。当前 17 个文件的路径、内容散列与归档前后清单、本次重放前后清单逐项一致，增删改均为 0。两个归档清单本身的 SHA-256 同为 `42aa33de2e9a68ca0d3a7e3d2b62909ebe3b9c50ed7e0fc97d52617084d229c7`。其中 16 个文件还与产品提交 `1788fa55d97664eec6176f79e6aa9ae866259cd1` 中对应 Git 对象逐字节散列一致；第 17 个文件 `carrier-clean-sheet.kicad_prl` 是运行前已有的未跟踪文件，其依据是工作区前后清单。[产品输入清单](../evidence/erc135-r3-20261204/product-input-sha256.txt) · [产品输出清单](../evidence/erc135-r3-20261204/product-output-sha256.txt)

隔离候选两阶段清单仅原理图散列变化，PCB、工程配置及规则文件一致。知识库仅新建本复核文件，未提交、未推送。[候选前清单](../evidence/erc135-r3-20261204/before/project-sha256.txt) · [候选后清单](../evidence/erc135-r3-20261204/after/project-sha256.txt)
