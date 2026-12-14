# 第三轮 ERC 135 项处置与 PCIe 参考地铜复核

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 推理档 | high |
| 输入提交 | `405e640`（`405e6405dfb942c89b8942703ede757114a0288c`） |
| 产物路径 | `docs/quality-upgrade-round3-erc135-2026-12-04.md`、`evidence/erc135-r3-20261204/` |
| 日期 | 2026-12-04（记录日期，原始报告保留 VM 实际运行日期） |
| 产品输入 | `1788fa55d97664eec6176f79e6aa9ae866259cd1` 的 `product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/` 加第二轮候选补丁 |

135 条候选 ERC 错误逐项处置为 **关闭 1、书面豁免 0、需产品决策 134**。第三轮候选有 **134 条 ERC 错误、0 警告、0 排除**。DRC **0 错误、0 警告、0 未连接、0 原理图一致性问题**。PCIe 相邻地铜筛查仍为 **FAIL**，已定位缺口并给出两条产品处置路径。产品签核保持开放。本轮证据来自主机 CAD，实板验证未开展。 [135 项逐项表](../evidence/erc135-r3-20261204/erc-items.csv) · [机器核对结果](../evidence/erc135-r3-20261204/verification.json)

## 候选重建与复跑

从指定产品目录复制 17 个文件，以零模糊匹配依次应用第二轮和第三轮补丁。KiCad 10.0.8 使用全部严重度运行 ERC，DRC 启用全部严重度、重填与原理图一致性检查。第三轮修复前的 ERC、DRC JSON 除生成时间外分别与二轮候选归档完全一致。第三轮补丁只增加一个原理图 NC 标记。运行前后产品目录文件清单及 SHA-256 一致，工程检查规则未变，未提交或推送。 [第二轮记录](quality-upgrade-round2-signoff-2026-12-04.md) · [独立复核](quality-upgrade-round2-signoff-review-2026-12-04.md) · [证据和重放](../evidence/erc135-r3-20261204/README.md)

| 检查 | 第二轮候选复跑 | 第三轮候选复跑 |
| --- | ---: | ---: |
| ERC `pin_not_connected` | 133 | 132 |
| ERC `pin_not_driven` | 1 | 1 |
| ERC `power_pin_not_driven` | 1 | 1 |
| ERC 错误／警告／排除 | 135／0／0 | 134／0／0 |
| DRC 错误／警告／排除 | 0／0／0 | 0／0／0 |
| DRC 未连接／原理图一致性 | 0／0 | 0／0 |
| 原有忽略的检查类型，ERC／DRC | 4／0 | 4／0 |
| CLI 退出码，ERC／DRC／地铜筛查 | 5／0／1 | 5／0／1 |

## ERC 关闭与待决

**ERC-130，J15.217 MODULE_ID，关闭。** NVIDIA DG-10931-001 v1.5 第 18 页 §6.1 “Module ID” 将 J15.217 的载板上拉和宽压识别用于支持扩展 VDD_IN 范围的方案。产品 1788fa5 的 V5 冻结输入第 15 行选用 12 V 输入转换到 5 V 的 SoM 电源轨。本轮依该 5 V 方案在 (104.14, 133.35) mm 标 NC。KiCad 仅消除此诊断，新增诊断 0。220 个网名和逐针成员一致，且仅该单端点的导出类型增加 `+no_connect`。如果产品选择支持宽压 VDD_IN，须重做 MODULE_ID 检测、上拉与电源切换。VDD_IN 实际电源仍由 ERC-153 追踪。 [NVIDIA DG-10931-001 v1.5，第 18 页](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [V5 冻结输入第 15 行](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/requirements/v5-frozen-design-input.md) · [第三轮补丁](../evidence/erc135-r3-20261204/patches/round3.patch)

以下三条在逐项表中均记为“需产品决策”，当前 ERC 仍报错。

| 诊断 | 依据、选项与后果 |
| --- | --- |
| ERC-126，J15.213 CAM_I2C_SCL | DG v1.5 第 59–60 页相机连接图标作 3.3 V 相机 I²C 时钟，第 77 页表 14-1 允许未用 I²C 悬空。若确认相机及其他 3.3 V I²C 均不用，标 NC 并失去该总线用途。若复用，成对实现 SCL/SDA 并验证上拉、电源域和负载。 |
| ERC-128，J15.215 CAM_I2C_SDA | 同一连接图标作相机 I²C 数据，适用同一未用规则。选择 NC 须与 SCL 同步。若复用，保留双向数据通道，并与 SCL 一并核对目标器件和掉电状态。 |
| ERC-156，J2.10 LED | SP-11324-001 v1.3 第 14 页表 2-7 将开发板 J11.10 标为 “Unused”。若产品无活动灯且所选 SSD 允许悬空，可标 NC。若需要活动灯，按 SSD 的输出极性和驱动能力设计灯、限流和驱动。 |

这三项的资料与第二轮独立复核所用版本一致。相机两脚及灯的最终用途需要产品选择。 [模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [开发板规格](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) · [第二轮复核 §4](quality-upgrade-round2-signoff-review-2026-12-04.md)

逐项表保留第二轮记录号、图页 UUID、对象 UUID、坐标和原始诊断文本，每条开放项均列出依据、两个可执行选项及各自后果。专用 SFIO 的未用端接按 DG v1.5 §14.2 所指 Schematic Checklist 逐针核对，本轮未取得该附件内容。电源与时序项需实施实际电路，J15.252、J2.12、J2.1 所在网分别有 10、9、82 个端点。J2.68 同时有未连接和无驱动两条诊断，由同一个 SSD 时钟选择处置。机械焊脚、电源源端、排针复用、外设需求和 SSD 特性等待确定，也已逐项记录。 [逐项表](../evidence/erc135-r3-20261204/erc-items.csv) · [网表成员核对](../evidence/erc135-r3-20261204/verification.json) · [NVIDIA §14.2 与附件说明](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide)

## PCIe 相邻地铜 FAIL 的根因与处置

**7,669／13,080 个中心线采样点缺少相邻地铜，涉及 349 段中的 304 段。** 产品 1788fa5 的 `evidence/step3-baseline-adoption-20261203/reference_screen.py` 第 5–18 行按物理铜层顺序检查紧邻层，在 `/PCIE0_`、`/C_PCIE0_` 前缀的直线段上每不大于 0.1 mm 取一中心线中点，至少一层须命中已填 `/GND`。任一点未命中即 FAIL。该规则也覆盖 `/PCIE0_CLKREQ`、`/PCIE0_PERST`，范围不含 `/PCIE_WAKE`，本板无纳入范围的圆弧。筛查仅检查中心线投影，地铜全局连通、回流过孔、全线宽、焊盘、阻抗和 SI 需独立验证。 [规则原文](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/evidence/step3-baseline-adoption-20261203/reference_screen.py#L5) · [修复前筛查](../evidence/erc135-r3-20261204/before/reference-screen.json) · [修复后筛查](../evidence/erc135-r3-20261204/after/reference-screen.json)

**5,979 点的相邻层根本没有填充地铜区。** 当前地铜区只有 In1、In3、In6，其轮廓均为 (1, 1)–(99, 79) mm。自动试布同时把信号线放在这三层上，正好使这些信号两侧都没有地铜区。F.Cu、In2、In4、In5、B.Cu 上其余 **1,690 个缺失点** 落在至少一个相邻地铜区的轮廓里，重填后在相应坐标没有铜。下表列出可直接定位的线段，完整 UUID、采样首末坐标和相邻层见证据表。 [产品地铜区来源与限制（源码第 7 行）](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/evidence/step3-baseline-adoption-20261203/README.md) · [349 段清册](../evidence/erc135-r3-20261204/before/reference-segments.json) · [全部缺口坐标](../evidence/erc135-r3-20261204/before/reference-gaps.csv)

| 网络与走线层 | 线段 UUID／端点（mm） | 相邻参考面缺口 |
| --- | --- | --- |
| `/PCIE0_TX3_N` · In1.Cu | `b3494289-4855-4e88-99fb-56fdc3065425`，(66.5697, 39.2322) → (66.5697, 8.6602) | F.Cu、In2.Cu 均无填充地铜区。该段 306/306 点缺失。 |
| `/PCIE0_TX3_P` · In3.Cu | `30d328aa-cd8a-475c-913e-ff5c696b2208`，(68.4725, 7.2836) → (68.4725, 40.5896) | In2.Cu、In4.Cu 均无填充地铜区。该段 334/334 点缺失。 |
| `/PCIE0_RX3_N` · In6.Cu | `6a05ab47-c93c-4e4b-9449-6e6590788736`，(44.6214, 4.5744) → (70.4005, 4.5744) | In5.Cu、B.Cu 均无填充地铜区。该段 258/258 点缺失。 |
| `/PCIE0_RX1_P` · B.Cu | `40006c60-ca43-4549-8f3f-74b2177af14e`，(49.95, 4.55) → (51.60, 4.55) | In6 地铜区内，x=49.998529–51.551471、y=4.55 共 17/17 点缺失。相邻的上述 In6 RX3_N 线段中心相距 0.0244 mm，线宽 0.20 mm。 |
| `/PCIE0_RX2_N` · In4.Cu | `52c0f2ba-cf3c-4b6c-aa22-21852629deb0`，(75.0962, 30.2199) → (84.1283, 39.2520) | In5 无填充地铜区。In3 地铜区内，从 (75.131482, 30.255182) 至 (82.046683, 37.170383) 连续 99 个采样点缺铜。 |

在隔离诊断板上仅删除表中的 In6 RX3_N 线段，再用同样的规则重填。B.Cu RX1_P 样例的覆盖从 **0/17 增至 10/17**，验证该相邻层走线占据了部分参考地铜的投影。仍缺铜的 7 点及坐标已保留。诊断板因删线产生 2 条悬空警告和 1 个 PCB 未连接，该试验未纳入第三轮候选。 [对照坐标](../evidence/erc135-r3-20261204/probe/segment-coverage.json) · [对照 DRC](../evidence/erc135-r3-20261204/probe/drc.json)

**处置为待产品决策，PCIe 项继续阻断签核。** DG v1.5 §7.2.1 表 7-10 要求 PCIe 参考面为 GND，第 83 页表 17-2 限制跨参考面空洞。实测缺口分布于多个层，既有整段无相邻平面，也有进入试布信号区域后重填缺铜。单段改线无法解决整体分层问题。 [DG v1.5 §7.2.1、§17.5](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [V5 叠层和工艺输入第 9 行](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/requirements/v5-frozen-design-input.md)

1. **保留 8 层，重新分配信号和专用地层。** 先由板厂确认介质、阻抗目标和线宽间距，然后在有专用连续参考地的信号层成对重布 PCIe0 x4 与参考时钟，预留高速扇出及换层回流地过孔。现有试布需重做，电源和其它接口在同一叠层上的布线资源会减少，仍须验证能否完整布通。
2. **调整叠层或 J15/J2/C101–C108 布局后重布。** 更换层分配或移动器件可释放连续参考层和扇出走廊。需要板厂报价、阻抗/过孔能力、机械包络和差分拓扑复核，影响板成本和排期。产品先确认 8 层或机械约束的放宽范围。

两条路径都须保持 PCIe0 Gen3 x4 端点和串联电容拓扑，并按所选 SSD 和板厂确认的叠层协调冻结输入中的 90 Ω 目标与 DG 表 7-10 的阻抗要求。

两条路径的验收均要求原筛查返回 `SCREEN_ONLY`、退出码为 0（有效线段数大于 0、跳过圆弧数为 0、未覆盖样本数为 0）。全严重度重填 DRC 的退出码须为 0，并分别报告零错误、零警告、零未连接、零一致性问题。

同时检查整条差分路径、参考铜连通、换层回流、配对和阻抗。有关新增电源、接口和时序的 ERC 决策各自保留。 [第二轮 PCIe 拓扑与试布](quality-upgrade-round2-signoff-2026-12-04.md#pcb-未连接逐项处置) · [产品原始参考面限制（源码第 13 行）](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-input-1788fa5/evidence/step3-baseline-adoption-20261203/README.md)
