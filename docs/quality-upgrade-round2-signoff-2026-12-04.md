# 第二轮产品快照签核

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 请求推理档 | high |
| 输入提交 | 396da67（396da67c5de9ca819131604781be9372871eb8d1） |
| 产物路径 | docs/quality-upgrade-round2-signoff-2026-12-04.md、evidence/product-signoff-r2-20261204/ |
| 签核日期 | 2026-12-04 |
| 产品快照 | 产品仓库 1788fa55d97664eec6176f79e6aa9ae866259cd1 的 product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/ |

**签核未通过。** KiCad 10.0.8 在隔离副本复现基线 **0／3／164**。应用候选补丁后为 **0／0／135**，依次为 DRC 违规错误、PCB 未连接项、ERC 全部条目。三条 PCB 网络均已试布连通，29 条 ERC 诊断已关闭，**豁免 0 条**。剩余 135 条 ERC 均为开放错误，PCIe 相邻地铜筛查仍失败。本轮只做主机 CAD 检查，未进行实板、上电、SI/PI 或制造验证。产品源目录的 17 个文件全部通过前后散列核对，未提交或推送。 [证据索引](../evidence/product-signoff-r2-20261204/README.md) · [只读复核](../evidence/product-signoff-r2-20261204/baseline/product-readonly-verify.log)

## 基线与重放

| 报表成员 | 基线 | 候选补丁后 |
| --- | ---: | ---: |
| DRC violations 错误／警告／排除 | 0／0／0 | 0／0／0 |
| DRC unconnected_items | 3 | 0 |
| DRC schematic_parity | 0 | 0 |
| ERC sheets[].violations 错误／警告／排除 | 164／0／0 | 135／0／0 |
| 完全忽略的 DRC／ERC 检查类型 | 0／4 | 0／4 |
| CLI 退出码 DRC／ERC | 5／5 | 0／5 |

基线从指定产品目录逐文件复制。去掉 KiCad 生成日期后，基线原始 DRC/ERC 与产品提交 1788fa5 中 evidence/step3-drc-grid-20261203/ 的报告全文相同。知识库 evidence/step3-product-audit-h03-20261204/ 的 JSON 存的是业务历史快照 841665c 的复跑，用于本轮 Mechanical 对照。原始 JSON 保留 VM 实际运行时间 2026-12-03 UTC，签核记录使用请求日期 2026-12-04。 [基线 DRC](../evidence/product-signoff-r2-20261204/baseline/drc.json) · [基线 ERC](../evidence/product-signoff-r2-20261204/baseline/erc.json) · [归档比对](../evidence/product-signoff-r2-20261204/baseline/archived-report-compare.log) · [首轮快照归属核对](quality-upgrade-round1-review-2026-12-04.md)

DRC 启用内存重填与原理图一致性检查，DRC/ERC 均报告所有启用的严重度。补丁只含 PCB 铜几何和原理图 NC 标记。工程及自定义规则文件散列一致，既有四类 ERC 忽略检查列在原始 JSON 中。豁免统计针对本次基线的 167 条 ERC 和 PCB 未连接记录。已用独立的 /tmp 副本从补丁重建候选，四份报告去掉生成日期后与归档一致。 [候选 DRC](../evidence/product-signoff-r2-20261204/candidate/drc.json) · [候选 ERC](../evidence/product-signoff-r2-20261204/candidate/erc.json) · [补丁](../evidence/product-signoff-r2-20261204/patches/snapshot-candidate.patch) · [复现日志](../evidence/product-signoff-r2-20261204/replay.log)

## ERC 逐项处置

| 类型／严重度 | 基线 | 已关闭 | 未关闭 | 豁免 |
| --- | ---: | ---: | ---: | ---: |
| pin_not_connected／错误 | 161 | 28 | 133 | 0 |
| pin_not_driven／错误 | 2 | 1 | 1 | 0 |
| power_pin_not_driven／错误 | 1 | 0 | 1 | 0 |
| 合计 | 164 | 29 | 135 | 0 |

清单每行保留类型、严重度、引脚、对象 UUID、坐标、处置和来源。脚本按图页路径、类型和对象 UUID 对照复跑结果，检测意外消失和新出现的条目。前后导出的 220 个网络名称和端点成员完全相同。 [164 项完整清单](../evidence/product-signoff-r2-20261204/erc-items.csv) · [分组计数](../evidence/product-signoff-r2-20261204/erc-groups.json) · [清单脚本](../evidence/product-signoff-r2-20261204/erc_inventory.py) · [网表比对](../evidence/product-signoff-r2-20261204/candidate/netlist-compare.log)

- **明确 NC 的 28 个引脚。** 产品仓库 1788fa5:requirements/v5-frozen-design-input.md 第 5–7 行冻结了 PCIe0 x4 NVMe、USB 调试及 UART/GPIO 接口范围。本候选不分配 J15 的 SPI、I²S、摄像头控制/时钟、显示控制及 PCIe1 两个边带，共 26 脚，按模块设计指南表 14-1 的未用 MPIO 要求处理。J2.40/42 的 SMBus 信号在本候选原生 PCIe/NVMe 接口中不分配功能，NVIDIA x4 参考连接器对应脚均明确未用。确定 SSD 型号及管理接口时需复核该设计决策。J2.40 的 NC 标记同时关闭未连接和无驱动两条诊断。 [NVIDIA 模块设计指南 DG-10931-001 v1.5](https://developer.nvidia.com/embedded/downloads#?search=Jetson%20Orin%20NX%20Series%20and%20Orin%20Nano%20Series%20Design%20Guide) · [NVIDIA 开发板规格 SP-11324-001 v1.3 表 2-7](https://developer.nvidia.com/embedded/downloads#?search=Jetson%20Orin%20Nano%20Developer%20Kit%20Carrier%20Board%20Specification)
- **133 条引脚未连接保留开放。** VDD_IN、SSD 3.3 V、模块 ID、供电/复位/恢复/时序与 USB/UART/GPIO 等仍需完成电路或引脚分配。专用 SFIO 需对照模块设计指南 §14.2 及其附件逐针核实。J15.261/262 机械焊盘及 J2 的 ALERT、LED 等未取得本产品的逐针处置依据。 [未关闭项与逐项依据](../evidence/product-signoff-r2-20261204/erc-items.csv)
- **其余两条保留开放。** J2.68 SUSCLK 的驱动随所选 SSD 和时钟方案确认。J2.1 所属 GND 已共网，载板实际供电回路尚未设计。本轮未增加 PWR_FLAG、ERC 排除或严重度改动。 [候选 ERC](../evidence/product-signoff-r2-20261204/candidate/erc.json)

剩余豁免清单为空。本轮不通过项包括上述 135 条 ERC 错误、PCIe 参考面筛查，以及尚待验证的差分配对、换层回流和边带时序。

## PCB 未连接逐项处置

| 网络 | 基线端点（mm） | 处置与复跑 |
| --- | --- | --- |
| /PCIE0_RX1_P | J15.139 F.Cu (48.869, 1.974) → J2.31 B.Cu (82.775, 35.752) | 应连接。PCIe0 x4 RX1 差分 P 端。候选在 F.Cu/B.Cu 试布，1 个通孔，基线未连接项消失。 |
| /PCIE_WAKE | J15.179 F.Cu (36.869, 1.974) → J2.54 B.Cu (75.227, 30.001) | 应连接。现有 Root Port 唤醒网络。候选在 F.Cu/B.Cu 试布，1 个通孔，基线未连接项消失。 |
| /PCIE0_PERST | J15.181 F.Cu (36.369, 1.974) → J2.50 B.Cu (75.227, 31.001) | 应连接。现有 Root Port 复位网络。候选在 F.Cu/In5.Cu/B.Cu 试布，2 个通孔，基线未连接项消失。 |

连接依据为产品提交 1788fa5 中 evidence/step3-pcie-source-audit-20261203/README.md 第 5–9 行的 x4 引脚映射、evidence/step3-controls-rules-20261203/README.md 第 5–9 行的 Root Port 网络设计，以及本轮独立导出的同名网络端点。三项均保留原焊盘与网络。为腾出扇出，候选局部改线涉及 GND、J2 3.3 V、RX1_N 和 RX0_P。新增信号主走线宽 0.15 mm，RX1_N/RX0_P 局部收窄至现有规则容许的 0.10 mm。RX1_P/N 的平面线长约 60.415／61.368 mm，通孔数分别为 1／4，层间路径不同。该差分对仍需配对、阻抗和换层回流复核。WAKE/PERST 的电平、上拉和电源次序须随实际 SoM/SSD 验证。 [原始端点与 UUID](../evidence/product-signoff-r2-20261204/baseline/drc.json) · [改线清册](../evidence/product-signoff-r2-20261204/candidate/routing-inventory.json) · [重填后参考面筛查](../evidence/product-signoff-r2-20261204/candidate/reference-screen.json) · [NVIDIA 模块设计指南表 7-10、7-11](https://developer.nvidia.com/embedded/downloads#?search=Jetson%20Orin%20NX%20Series%20and%20Orin%20Nano%20Series%20Design%20Guide)

## H1–H4 的 Mechanical 配置差异

| 核对项 | 历史业务原报告 | H03 历史复跑与本轮对照 |
| --- | --- | --- |
| 工程与 KiCad CLI | 产品输入 841665c。原 README 记录 /tmp/AppDir/bin/kicad-cli 10.0.8。 | 同一历史输入散列。H03 及本轮均用同路径 10.0.8。本机 PATH 默认 /usr/bin/kicad-cli 是 9.0.2。 |
| 项目符号库表 | 历史输入的本地表无 Mechanical。 | 项目表相同。 |
| 全局符号库表与 Mechanical | 无运行时全局表副本。原始诊断明确指出有效配置未包含该库。 | 本机 10.0 全局表引用 KICAD10_TEMPLATE_DIR 下的 sym-lib-table。模板第 157 行注册 KICAD10_SYMBOL_DIR 下的 Mechanical.kicad_symdir，含 MountingHole.kicad_sym。 |
| KICAD_SYMBOL_DIR、KICAD10_SYMBOL_DIR | 无运行时变量记录。 | 本轮观测的 shell 均未导出，10.0 配置 environment.vars 为空。本轮实验保持通用变量未设置，显式固定版本化符号路径。 |

**差异原因已复现。** 在同一历史工程、同一 CLI、同一有效库文件目录下，单独移除隔离全局表中的 Mechanical 条目，报告由 172 错误／10 警告变为 172／14。新增正是 H1–H4 的“当前配置不包含该符号库”，全部违规与原报告精确匹配。还原条目后与 H03 复跑精确匹配。保留条目并指向不存在的版本化符号路径也会新增四条警告，但内容是“在指定路径找不到库”，与业务原报告不同。历史原运行的全局表文件和变量值未存档，证据能确定有效库注册差异，无法追溯当时是哪份全局表或配置切换导致漏注册。 [原运行命令摘录](../evidence/product-signoff-r2-20261204/mechanical/original-command-excerpt.txt) · [环境记录](../evidence/product-signoff-r2-20261204/mechanical/environment.txt) · [对象级差集](../evidence/product-signoff-r2-20261204/mechanical/comparison.txt)

从知识库根目录运行下方命令可重放基线、候选补丁及 Mechanical 三组对照。重放输出保存在新建的 /tmp/product-signoff-r2-replay-* 目录。 [复现脚本](../evidence/product-signoff-r2-20261204/replay.sh)

    bash evidence/product-signoff-r2-20261204/replay.sh
