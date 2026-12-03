# 第二轮产品快照签核独立复核

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-astra |
| 推理档 | high |
| 输入提交 | `396da67`（`396da67c5de9ca819131604781be9372871eb8d1`） |
| 产物路径 | `docs/quality-upgrade-round2-signoff-review-2026-12-04.md` |
| 日期 | 2026-12-04（请求日期，VM 实际复跑于 2026-12-03 UTC） |

**原记录的“产品签核未通过”结论成立。** 正式候选的 135 条 ERC 均为开放错误，PCIe 相邻地铜筛查也复现为 `FAIL`。六项复核中，第 1、2、3、5、6 项通过。第 4 项的逐项清单通过，处置依据的完整性不通过。已批准豁免数为 0，但有三条开放项可以写出具体的条件性 NC 依据。

知识库 HEAD 为上述输入提交。指定的签核记录及证据目录是同一工作区另行提供的未跟踪文件。复核时，签核记录的 SHA-256 为 `e6c370d0c6f1af797c23733b425473c0334c8adc5cd1d2858980535554c3fd58`，证据清单 `SHA256SUMS` 的 SHA-256 为 `78bb79eb6b4bd9250957d94cf4ac3c6b6852ab23c22fe2e007e7507fd5a95cd3`，其列出的 42 个文件全部通过校验。产品仓库单独固定到 `1788fa55d97664eec6176f79e6aa9ae866259cd1`。 [原签核记录](quality-upgrade-round2-signoff-2026-12-04.md) · [证据清单](../evidence/product-signoff-r2-20261204/SHA256SUMS)

## 1. 基线与候选计数　通过

从知识库根目录执行 `bash evidence/product-signoff-r2-20261204/replay.sh`，返回 0。本轮新目录为 `/tmp/product-signoff-r2-replay-NrEqC6WK`。脚本用 `/tmp/AppDir/bin/kicad-cli` 10.0.8 复制基线并以 `patch --fuzz=0` 重建候选。DRC 启用重填和原理图一致性检查，两种检查均启用 `--severity-all --exit-code-violations`。下表为独立读取证据 JSON 所得的计数，最后一列为本轮 CLI 的原始退出码。 [复现脚本](../evidence/product-signoff-r2-20261204/replay.sh)

| 输入 | DRC `violations` 错／警／排除 | `unconnected_items` | `schematic_parity` | ERC 各页 `violations` 错／警／排除 | DRC／ERC 退出码 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 基线 | 0／0／0 | 3（均为 error） | 0 | 164／0／0 | 5／5 |
| 正式候选 | 0／0／0 | 0 | 0 | 135／0／0 | 0／5 |

从每份报告仅移去顶层 `date`，四份复跑 JSON 分别与归档全文相等。基线两份也分别与产品提交 `1788fa5:evidence/step3-drc-grid-20261203/` 同名报告相等。两阶段 DRC 忽略类型均为 0，ERC 均为原有的 4 类。 [基线 DRC](../evidence/product-signoff-r2-20261204/baseline/drc.json) · [基线 ERC](../evidence/product-signoff-r2-20261204/baseline/erc.json) · [候选 DRC](../evidence/product-signoff-r2-20261204/candidate/drc.json) · [候选 ERC](../evidence/product-signoff-r2-20261204/candidate/erc.json)

## 2. 28 个 NC 引脚与 29 条诊断　通过（候选范围）

直接比较两份原理图，NC 标记从 11 个增至 39 个，新增 28 个，原有标记移除 0 个。新增标记的坐标与消失诊断对应的 28 个不同引脚位置完全相同。重新导出 XML 网表，28 脚在候选中均只有自身一个端点并带 `+no_connect`。两次 ERC 的对象差集为移除 29 条、新增 0 条。J2.40 的同一位置 (742.95, 64.77) mm 同时消除了 ERC-158 的 `pin_not_connected` 和 ERC-162 的 `pin_not_driven`。 [补丁](../evidence/product-signoff-r2-20261204/patches/snapshot-candidate.patch) · [诊断和坐标](../evidence/product-signoff-r2-20261204/erc-items.csv)

产品 `1788fa5:requirements/v5-frozen-design-input.md` 第 5–7 行给出“设备树及 pinmux 未实现”“M.2 2280 Key M，PCIe Gen3 x4”和“USB 2.0 调试口”。候选记录另行明确哪些功能本轮不分配。对 J15，以 NVIDIA DG-10931-001 v1.5 第 77 页 §14.1 的原文 “can be left unconnected” 和表 14-1 的信号组核对。对 J2，以 SP-11324-001 v1.3 第 14–15 页表 2-7 的 **J11 x4** 插座为对应参考。抽查结果如下。 [NVIDIA 模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [NVIDIA 开发板规格](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf)

| 抽查对象（ERC 清单号） | 依据原文中的对应项 | 本候选的具体判断 |
| --- | --- | --- |
| J15.89 SPI0_MOSI（052） | 表 14-1 “SPI” | 未分配 SPI0 外设，MOSI 属于允许悬空的未用组。 |
| J15.94 HDMI_CEC、J15.96 DP1_HPD（055、057） | 表 14-1 “DP1_HPD, HDMI_CEC” | 两个显示控制脚均由表中点名，候选无显示接口。 |
| J15.114 CAM0_PWDN、J15.116 CAM0_MCLK（072、074） | 表 14-1 “CAM Control, Clock” | §10 的相机连接图把这两脚映射为相机 0 控制和时钟，候选未用。 |
| J15.182 PCIE1_CLKREQ*、J15.183 PCIE1_RST*（099、100） | 表 14-1 `PCIE[1:0]_CLK/RST/CLKREQ/WAKE` | 两脚属于未用的 PCIe1。候选 NVMe 使用 PCIe0，其复位和公共唤醒网仍保留。 |
| J15.193 I2S0_DOUT（110） | 表 14-1 “I2S” | 未分配音频接口，数据输出可悬空。 |
| J2.40 SMB_CLK、J2.42 SMB_DATA（158、159、162） | 表 2-7，J11 的 40、42 脚均为 “Unused” | 候选未采用 SSD 带外 SMBus 管理。选定 SSD 和管理方案后须重审。 |

闭合的引脚共计 J15 的 SPI 10 脚、I²S 8 脚、显示控制 2 脚、相机控制／时钟 4 脚、PCIe1 边带 2 脚，以及 J2 的 SMBus 2 脚。该依据支持候选选用 NC 的设计决定。最终器件、GPIO 复用及接口分配仍以产品定版为准。

## 3. 三条 PCB 网络试布连通　通过

两次独立导出的原理图 XML 各有 220 个网络，按网络名逐一比较全部 `(ref, pin)` 成员完全相等。对重建的两份板用 KiCad 10.0.8 `pcbnew` 构建连通图，从各 J15 焊盘查询 `GetConnectedItems`。基线三个起点均只返回自身。候选三次均在同一铜连接分量中找到指定 J2 焊盘 UUID。走线段与过孔从板文件重新计数。 [基线断点及焊盘 UUID](../evidence/product-signoff-r2-20261204/baseline/drc.json) · [试布清册](../evidence/product-signoff-r2-20261204/candidate/routing-inventory.json)

| 网络 | 端点 | 候选铜层 | 走线段／过孔 | 平面线长 | 连通分量对象数（基线→候选） |
| --- | --- | --- | ---: | ---: | ---: |
| `/PCIE0_RX1_P` | J15.139 → J2.31 | F.Cu、B.Cu | 57／1 | 60.415 mm | 1 → 60 |
| `/PCIE_WAKE` | J15.179 → J2.54 | F.Cu、B.Cu | 24／1 | 51.022 mm | 1 → 27 |
| `/PCIE0_PERST` | J15.181 → J2.50 | F.Cu、In5.Cu、B.Cu | 51／2 | 55.590 mm | 1 → 55 |

重填后，候选 DRC 的未连接项为 0。另在临时副本保存重填板，运行产品提交 `1788fa5` 的 `reference_screen.py`，结果与归档 JSON 相等。PCIe 走线共筛查 349 段，相邻地铜覆盖 5,411／13,080 个中心线采样点，结果为 `FAIL`。此次通过仅针对三条网络的铜连通。 [参考面筛查原始结果](../evidence/product-signoff-r2-20261204/candidate/reference-screen.json)

## 4. 剩余 135 条 ERC 与可豁免项　不通过（处置依据不完整）

**清单完整性通过。** 独立按图页 UUID 路径、诊断类型、严重度、对象 UUID、对象描述和坐标匹配 JSON 与 CSV，保留重复次数。CSV 有 164 个唯一记录号，全部匹配基线。筛选“未关闭”后，135 行与候选 135 个诊断一一匹配，漏行、重复行、多余行均为 0。ERC-161 和 ERC-163 同指 J2.68，分别为未连接和输入无驱动，两行均应计入。 [逐项清单](../evidence/product-signoff-r2-20261204/erc-items.csv) · [归档分组](../evidence/product-signoff-r2-20261204/erc-groups.json)

| ERC 类型（均为 error） | 基线 | 消失 | 候选开放 | 已批准豁免 |
| --- | ---: | ---: | ---: | ---: |
| `pin_not_connected` | 161 | 28 | 133 | 0 |
| `pin_not_driven` | 2 | 1 | 1 | 0 |
| `power_pin_not_driven` | 1 | 0 | 1 | 0 |

**有三条开放项值得补录条件性 NC 依据。** 对照第 2 项已采用的判据，这三脚均为候选网表中的单端点。手册允许的处理和实际产品是否选用该处理应分别记录。

| 清单项 | 原清单处置 | 复核判定 |
| --- | --- | --- |
| ERC-126 J15.213 CAM_I2C_SCL、ERC-128 J15.215 CAM_I2C_SDA | 两行均以 §14.2“专用 SFIO”待查 | DG v1.5 第 60 页相机连接图逐针标为相机 I²C 时钟和数据，表 14-1 明列 I2C。候选已声明不分配摄像头控制，若也不复用于其他 3.3 V I²C 外设，可据 §14.1 逐针标 NC。两行所引的未用端接类别有误。 |
| ERC-156 J2.10 LED | 已引用表 2-7，仍待决定活动灯用途与 SSD 要求 | 同一张 x4 表第 14 页把 J11.10 列为 “Unused”，与已接受的 40／42 脚有同类参考依据。若产品不装活动灯且所选 SSD 允许，此脚可标 NC。现有记录列出了待决事项，遗漏了该参考设计已给出的处理选项。 |

上述判断采用已签核记录引用的同版本手册。冻结范围没有列出摄像头或 SSD 活动灯，亦未固定这三脚的最终复用。额外在临时副本上仅为这三脚加 NC 后，KiCad 返回 `Found 132 violations`、退出 5，对象差集只减少 ERC-126、128、156，新增 0。该实验验证诊断归属。正式候选仍有 135 条，三项都需产品选择，已批准豁免仍为 0。 [模块设计指南 §10、§14](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [开发板规格表 2-7](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf)

保留开放也有明确依据。J15.252 所在网有 10 个 VDD_IN 引脚，J2.12 所在网有 9 个 3.3 V 焊盘，J2.1 的 GND 网有 82 个端点，载板电源源端尚未实现。J2.44、J2.68 在开发板分别承担 Alert、32 kHz 时钟，J15.261／262 的机械焊盘仍待连接器图纸及接地方案确认。USB 调试、UART／GPIO 属冻结功能。对其未定分配及其余高速专用 SFIO，本轮没有取得同时满足逐针端接和产品用途的豁免依据。

## 5. H1–H4 的 Mechanical 对照　通过

使用历史产品输入 `841665c` 和同一 KiCad 10.0.8。确认归档的业务原报告逐字节等于产品 `b7f7305:evidence/step3-final-review-20261203/erc.json`，H03 报告逐字节等于知识库输入提交中的 `evidence/step3-product-audit-h03-20261204/erc.json`。两个隔离全局表仅差 Mechanical 的注册行。按图页和完整违规对象做多重集对照。 [两表及环境](../evidence/product-signoff-r2-20261204/mechanical/environment.txt) · [归档对象差集](../evidence/product-signoff-r2-20261204/mechanical/comparison.txt)

| 本轮实跑配置 | 错误／警告 | 对照结果 |
| --- | ---: | --- |
| 保留条目，符号目录有效 | 172／10 | 182 个诊断与 H03 全部匹配。 |
| 移除条目，符号目录有效 | 172／14 | 186 个诊断与业务原报告全部匹配。相对 H03 仅新增 H1–H4 四条 `lib_symbol_issues`。 |
| 在上一行同一隔离配置中恢复条目 | 172／10 | 四条全部消失。移除顶层日期后，整份 ERC JSON 与首行相等。 |
| 保留条目，改用不存在的符号目录 | 172／14 | H1–H4 的诊断文字变为 `was not found at` 并带路径，区别于移除注册行。 |

移除条目时四条原文均为 `The current configuration does not include the symbol library 'Mechanical'`。抽查 H1 的对象 UUID 为 `3c91acb7-78cf-4f6c-9039-f5960e04eef2`，H4 为 `7401343e-131a-459a-8afa-b6c177b9205b`。四次 ERC 均退出 5，历史工程仍有 172 条错误。本实验复现了有效库注册差异，历史运行实际加载的全局文件路径和变量值因未归档而无法确定。 [历史原报告](../evidence/product-signoff-r2-20261204/mechanical/original-erc.json) · [H03 复跑报告](../evidence/product-signoff-r2-20261204/mechanical/h03-replay-erc.json)

## 6. 产品原文件哈希　通过

递归枚举产品源目录的实际文件，将路径集合及每个文件的 SHA-256 与原清单比较，17／17 相等，缺失和额外文件均为 0。原只读日志有 17 个 `OK`，本轮重放在基线副本和复跑结束后的源目录也分别得到 17 个 `OK`。另从产品提交读取该目录的全部 16 个 Git blob，逐个计算 SHA-256，16／16 匹配。第 17 个 `carrier-clean-sheet.kicad_prl` 是工作区未跟踪文件，其内容由本次与原始清单的比对覆盖。 [源文件清单](../evidence/product-signoff-r2-20261204/baseline/product-input-sha256.txt) · [原只读核对日志](../evidence/product-signoff-r2-20261204/baseline/product-readonly-verify.log)

| 文件 | 产品原件 SHA-256 | 候选副本 SHA-256 |
| --- | --- | --- |
| `carrier-clean-sheet.kicad_pcb` | `5925439af7175d7157183853117303d93822262ad0d08a1a7650ca57b48f99e5` | `6532929d0fc9a74d8c0a38533a37bcc23f927e37326467c578b7709000a0a81e` |
| `carrier-clean-sheet.kicad_sch` | `6b3b00401a3e465210227e67310d4dd3889c950a1b3f88487ca7dcc6a2c14651` | `0774fbd4ff61a51062834a1f5e802707501b9d1652512a7b055a7ac3d55924b4` |

基线与候选两份清单仅以上两项不同。其余 15 个文件均相等，含工程设置 `.kicad_pro` 和规则 `.kicad_dru`。 [候选文件清单](../evidence/product-signoff-r2-20261204/candidate/project-sha256.txt)
