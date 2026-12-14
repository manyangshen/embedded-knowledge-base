# 第四轮 ERC 与 PCIe 产品签核记录

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 推理档 | high |
| 输入提交 | `dc6f6dd`（`dc6f6dde0a6164f1303357ab920b6f8fb2504c0e`） |
| 产物路径 | `docs/quality-upgrade-round4-signoff-2026-12-04.md`、`evidence/signoff-r4-20261204/` |
| 日期 | 2026-12-04（指定记录日期，原始报告保留 VM 运行日期） |
| 产品路径 | `/data/home/pcb-carrier/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/` |
| 产品输入 HEAD | `1788fa55d97664eec6176f79e6aa9ae866259cd1` |
| 本轮产品提交 | 无。产品路径为只读挂载，候选的 ERC 和参考面筛查尚未达标。 |

**签核未通过。** ERC 134 项中关闭 **16** 项、书面豁免 **0** 项、开放 **118** 项，新增诊断 0。八层候选通过全严重度重填 DRC，PCIe 原参考面筛查仍报 `FAIL`。实板验证未开展。[ERC 逐项决策](../evidence/signoff-r4-20261204/erc-decisions.csv) · [证据和重放](../evidence/signoff-r4-20261204/README.md)

| 检查 | 产品原文件 | 三补丁基线候选 | 第四轮候选 |
| --- | ---: | ---: | ---: |
| DRC 错误／警告 | 0／0 | 0／0 | **0／0** |
| PCB 未连接／原理图一致性 | 3／0 | 0／0 | **0／0** |
| ERC 错误／警告／排除 | 164／4／0 | 134／0／0 | **118／0／0** |
| PCIe 有效线段／跳过圆弧 | 238／0 | 357／0 | **357／0** |
| 参考面未覆盖／样本总数 | 7,398／11,883 | 7,669／13,101 | **1,852／13,144** |
| 原参考面筛查及退出码 | `FAIL`／1 | `FAIL`／1 | **`FAIL`／1** |
| 全严重度重填 DRC 退出码 | 5 | 0 | **0** |
| 全严重度 ERC 退出码 | 5 | 5 | **5** |

产品原文件的 DRC 在只读目录运行，在内存中重填。该列的参考面筛查读取产品 PCB 已保存的地铜。两组候选的参考面筛查均读取本次重填并保存的 PCB。[产品原文件实测](../evidence/signoff-r4-20261204/product-existing/drc-refill.json) · [三补丁基线](../evidence/signoff-r4-20261204/before/exit-status.txt) · [第四轮候选实测](../evidence/signoff-r4-20261204/after/exit-status.txt)

## ERC 决策

以产品 HEAD 的 16 个跟踪文件为输入，依次应用第二轮签核补丁、第三轮 ERC-130 补丁和 RX0 调谐补丁，补丁使用零模糊匹配。KiCad 10.0.8 复现 **132 条未连接引脚、1 条输入无驱动、1 条电源输入无驱动**。基线和第三轮归档逐对象一致。第四轮在原理图新增 16 个 NC 标记，网表保留 220 个网名和 347 个针脚成员，只有对应的 16 个单端点导出为 `passive+no_connect`。既有 4 项 ERC 忽略类型和 DRC 的 0 项忽略类型前后一致。项目配置、规则及库的内容与产品输入一致。[补丁日志](../evidence/signoff-r4-20261204/patches.log) · [逐对象和网表对账](../evidence/signoff-r4-20261204/erc-reconciliation.json)

- **三条条件性 NC 均关闭。** ERC-126、ERC-128 对应 J15.213/215。最小版省略相机和相机 I²C 复用，两腿按 DG-10931-001 v1.5 §10、§14.1 成对悬空。ERC-156 对应 J2.10。最小版省略活动 LED，按 SP-11324-001 v1.3 表 2-7 的 x4 插座处理，SSD 定版后核对该端接。[NVIDIA 模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [NVIDIA 开发板规格](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf)
- **另外 13 项关闭。** 最小版省略 I²C0/1/2 外设和 ID EEPROM，保留 UART0 TX/RX，省略 UART0 硬件流控及 UART1/2。数据流控依赖源端与 ACK 协议，待接口实现。RTC 后备电源按 DG 表 6-1 的可选功能处理，冻结的恢复验收使用 ID、长度和 CRC，省略断电走时。[ERC 逐项决策](../evidence/signoff-r4-20261204/erc-decisions.csv) · V5 冻结输入（产品仓 `requirements/v5-frozen-design-input.md`） · V6 产品工作契约（产品仓 `requirements/v6-product-contract.md`）
- **118 项开放。** 116 条未连接引脚、1 条输入无驱动、1 条电源输入无驱动。5 V SoM 入电、SSD 受控 3.3 V、输入与真实地回路、POWER_EN、SHUTDOWN_REQ、SYS_RESET 和 USB0 恢复电路仍待实施。专用 SFIO 缺少对应引脚的设计检查表条目。GPIO 与接口分配、SSD SUSCLK/ALERT、J15 焊脚处理仍缺冻结的端接或物料依据。基线项目库及封装无独立的 ERC 警告项。电源标志和引脚类型修正需以已实施的电路或实际引脚定义为依据。[开放项逐条依据](../evidence/signoff-r4-20261204/erc-decisions.csv) · [第三轮独立复核](quality-upgrade-round3-erc135-review-2026-12-04.md)

## 八层参考面与布线

保留八层，将 In1.Cu、In3.Cu、In6.Cu 分配为专用地铜层。三层的非地直线段从 **28／28／18** 变为 **0／0／0**。迁移使用 F.Cu、In2.Cu、In4.Cu、In5.Cu 和 B.Cu，补接 `/PCIE0_RX2_P`，并重填三个地铜区。29 个 PCIe 数据、时钟和控制网络的端点关系与基线一致，包含 J15、J2 和 C101–C108。全严重度重填 DRC 退出 0。[走线迁移](../evidence/signoff-r4-20261204/after/layer-moves.json) · [RX2_P 补接](../evidence/signoff-r4-20261204/after/route-graft.json) · [网络与几何审计](../evidence/signoff-r4-20261204/pcie-route-audit.json)

- `/PCIE0_RX3_N` 线段 `6a05ab47-c93c-4e4b-9449-6e6590788736` 移至 In4.Cu，覆盖从 0/258 提升至 237/258。原受其影响的 B.Cu `/PCIE0_RX1_P` 样例由 0/17 提升至 10/17。
- **仍有 1,852 个未覆盖样本。** 266 个落在与线段直接相接的同网贯通孔钻孔投影内，剩余 1,586 个为其它局部缺口或避让。原脚本按不大于 0.1 mm 的步长取中点，与过孔中心相接的线段末端采样点可距中心至多 0.05 mm。样例钻孔直径 0.3 mm，贯通孔穿过相邻层时，专用地层调整无法在孔内补铜。隔离副本中保留填铜孤岛，筛查计数未改善。验收要求原筛查返回 `SCREEN_ONLY`、退出 0、有效段大于 0、跳过圆弧 0、未覆盖样本 0。[采样复核](../evidence/signoff-r4-20261204/after/reference-analysis.json) · [孤岛对照](../evidence/signoff-r4-20261204/island-probe/reference-screen.json)
- RX0 两腿平面各长 58.149691 mm，复测差 0.000000 mm。其他差分对有 7 对平面长度差超出 DG 表 7-10 的 0.15 mm，其中 TX0 为 9.584772 mm，参考时钟为 7.726769 mm，重布后的 RX2 为 0.788456 mm。配对、换层回流和板厂叠层阻抗仍有工程验收项。[RX0 复测](../evidence/signoff-r4-20261204/after/rx0-check.json) · [全链路长度审计](../evidence/signoff-r4-20261204/pcie-route-audit.json) · [NVIDIA 设计指南表 7-10](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide)

## 续跑复算与阻塞

**PCB 产品修复因需求未冻结而阻塞，候选未落产品仓。** 仍需冻结 GPIO 与专用 SFIO 的逐针分配和端接、SSD 型号与 SUSCLK/ALERT 规则，以及 USB0 恢复、供电保护与时序的实施依据。

从产品 HEAD 在隔离副本重建第四轮原始候选，重放退出 0。KiCad 10.0.8 全严重度 ERC 仍有 118 项开放，退出 5。重填 DRC 退出 0，原参考面筛查仍为 FAIL，357 段上有 1,852／13,144 个采样点未覆盖，退出 1。 [重放退出码](../evidence/signoff-r4-20261204/follow-up/resume-baseline/replay-exit-status.txt) · [复算退出码](../evidence/signoff-r4-20261204/follow-up/resume-baseline/after/exit-status.txt) · [ERC 原始报告](../evidence/signoff-r4-20261204/follow-up/resume-baseline/after/erc.log) · [原筛查结果](../evidence/signoff-r4-20261204/follow-up/resume-baseline/after/reference-screen.json)

另一个 follow-up 候选归档记录 90 个 ERC 开放项。原筛查仍报 FAIL，未覆盖 605／13,144 点。另版筛查排除钻孔采样后报告 339 个未覆盖点，验收仍沿用原筛查。 [另一个候选的 ERC](../evidence/signoff-r4-20261204/follow-up/after/erc.log) · [原筛查](../evidence/signoff-r4-20261204/follow-up/after/reference-screen-legacy.json) · [另版筛查](../evidence/signoff-r4-20261204/follow-up/after/reference-screen.json)

## 产品落盘

产品仓库在 `main` 上，起止 HEAD 均为 `1788fa55d97664eec6176f79e6aa9ae866259cd1`，原文件复跑前后 SHA-256 一致。候选补丁通过针对产品工作树的 `git apply --check`，并在临时目录应用后重跑。产品路径只读，候选还存在 ERC 和参考面阻塞，因此本轮没有产品提交。产品仓本轮未推送。[产品版本记录](../evidence/signoff-r4-20261204/product-commit.txt) · [挂载证据](../evidence/signoff-r4-20261204/product-existing/mount.txt) · [候选补丁](../evidence/signoff-r4-20261204/candidate.patch)

## 冻结输入后实施结果（2026-12-04）

原始第四轮报告与 Astra 复核保留作为基线。实际知识库基线为 `acef2d3ca148c1882e46d97785470267dd2a5b49`，查询 `acef2b3` 退出 128。Astra 已按实际提交复核 5 个 pending 提升及 PCB 阻塞。其链接问题也成立，旧提交把 9 个链接转为路径文字，其中 7 个原先检查失败。现将 9 处引用恢复为指向入仓产品快照的可点击链接。5 个模拟脚本复跑输出与原归档一致，原样运行链接检查得 0 失效、退出 0。 [提交查询](../evidence/signoff-r4-20261204/follow-up/frozen-input/revisions.log) · [链接复查](../evidence/signoff-r4-20261204/follow-up/frozen-input/check-links-restored.log) · [模拟复查](../evidence/signoff-r4-20261204/follow-up/frozen-input/pending-replay.log)

产品候选已提交到本地 `main` 的 `39e33c16b6a942cf11fd4d9a3dff3144e648ab30`。产品仓未配置远端，SSH 推送失败，同名 GitHub 仓的只读探测返回 `Repository not found`。本轮在 P3767 和 M.2 接口落实有依据的 NC、常开恢复跳线和 PCIe 调长布线，并采用重新布线、过孔和覆铜调整后的中间候选。**整体签核仍未通过。** [冻结设计决策](design-decisions-r4-2026-12-04.md) · [产品提交](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-commit.txt) · [推送日志](../evidence/signoff-r4-20261204/follow-up/frozen-input/product-push.log) · [落仓补丁](../evidence/signoff-r4-20261204/follow-up/frozen-input/product.patch.gz)

| 检查 | 落仓候选结果 |
| --- | --- |
| 全严重度 ERC | 原 118 项中关闭 103 项、开放 15 项、豁免 0 项、新增 0 项。13 未连接、1 输入无驱动、1 电源输入无驱动。退出 5 |
| 全严重度重填 DRC | 错误、警告、未连接、原理图一致性均为 0。退出 0 |
| 原参考面筛查 | 417 段，跳过圆弧 0，未覆盖 605／13,524，基线 1,852／13,144。FAIL，退出 1 |
| PCIe 平面长度差，mm | RX0 0、RX1 0、RX2 0.000001、RX3 0.000001、TX0 0.000001、TX1 0.000001、TX2 0、TX3 0.067861、CLK 0.000001。九对均 ≤0.15 |

Astra 的 118 项基线仍可重放。此轮从归档的 90 项、605 个未覆盖点的候选继承已验证的走线与恢复跳线，再按厂商依据关闭 75 项。用户列出的七个差值与本次输入文件的逐焊盘路径测量略有出入，实际输入和最终值已入档。第一轮调长暴露了在无项目文件的临时路径保存会引入 KiCad 默认规则，以及 J2 NPTH 避让不足，已用原项目文件和补充 NPTH 几何约束修正。附加地铜试验未降低未覆盖点，未进入产品提交。原筛查保留全部钻孔采样，仍需改进实物回流。平面等长仅度量连续铜线路径，过孔时延、差分耦合、阻抗、回流与 SI/PI 仍未通过验收。 [逐项 ERC](../evidence/signoff-r4-20261204/follow-up/frozen-input/erc-decisions.csv) · [落仓版复跑](../evidence/signoff-r4-20261204/follow-up/frozen-input/06-committed/exit-status.txt) · [原项目差分路径复核](../evidence/signoff-r4-20261204/follow-up/frozen-input/06-committed/route-audit.json)

### 未决条目

| ERC | 剩余工作或所缺证据 |
| --- | --- |
| 051、068、070 | USB0 GPIO00 VBUS 检测、D−/D+ 接口、ESD 与差分布线；需要落实设备端连接器和防反灌电路。JP1 已落图 |
| 060、062 | UART0 TX/RX 接口、电平转换、IOFF、防反灌及接线 |
| 081、082 | GPIO02/03 外引、电平转换、默认态、pinmux 及方向约定 |
| 145、149、151 | SHUTDOWN_REQ# / POWER_EN / SYS_RESET# 监控和开漏复位电路，需监督器与掉电保持设计 |
| 153 | 受保护 12 V 至 5 V SoM 完整电源树、去耦和启动瞬态 |
| 157 | 受控 3.3 V SSD、浪涌、峰值电流及布线载流量 |
| 161、163 | J2.68 SUSCLK 的振荡器、3.3 V 供电、阻尼和 SSD 电平确认 |
| 164 | 实体输入负端及供电回流闭环，J2 GND 的电源输入无驱动仍开放 |

SSD 完整料号、BSP、PCB 阻抗和回流、制造及实板验收均未闭合。落仓候选继续禁止制造、装配、上电及投板。
