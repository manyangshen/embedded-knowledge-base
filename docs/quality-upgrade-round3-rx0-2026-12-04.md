# 第三轮质量升级 · J2 PCIe RX0 等长调谐

| 记录项 | 值 |
| --- | --- |
| 请求模型 | `gpt-6.2-sol` |
| 请求推理档 | `high` |
| 输入提交 | `edff869`（`edff8694a9c5f1025387a4df95fec7e62493c5f6`，知识库） |
| 产物路径 | `evidence/rx0-tuning-r3-20261204/`、`docs/quality-upgrade-round3-rx0-2026-12-04.md` |
| 日期 | 2026-12-04（任务记录日期，DRC 报告保留实际运行时间 2026-12-03 UTC） |
| 产品输入 | `1788fa55d97664eec6176f79e6aa9ae866259cd1` 的 `product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/carrier-clean-sheet.kicad_pcb` |

RX0 端到端平面偏斜从 **1.664115 mm** 降至 **0.000000 mm**（检查器报告精度），满足 DG-10931-001 v1.5 §7.2.1 表 7-10 的 **0.15 mm** 上限。直接用 PCB 线段坐标求和的残差约为 **0.0000000224 mm**，距上限约 **0.15 mm**。RX0 连通、线宽和相邻参考铜筛查均无回退。全板 DRC 仍有 3 项既有未连接，参考面筛查仍有 7,428 个既有缺铜样点。 [偏斜数据](../evidence/rx0-tuning-r3-20261204/skew.json) · [限值出处与测量口径](quality-upgrade-round2-skew-2026-12-04.md#限值原文与检查口径)

## 候选几何

脚本替换较短的 `/PCIE0_RX0_P` 腿上一段 In4.Cu 走线（原 UUID `5e84c4a9-fc29-4b40-ae57-84a27308566b`）。原线段从 (55.165800, 25.167200) 至 (73.489700, 25.167200) mm。蛇形布在 **x=61.638917–67.016583 mm、y=24.162817–26.171582 mm** 的中心线范围内，包含两个方向相反的 45° 绕行，分别偏离原中心线 1.004382 和 1.004383 mm。保留两端直线和原始接点，一段替换为九段，统一保持 **0.200 mm**，中心线总长净增 **1.664115413 mm**。N 腿、焊盘和过孔保持原几何。三个地铜区定义和重填后的缓存逐项一致，板级及封装内保护区计数均为 0。 [调谐脚本](../evidence/rx0-tuning-r3-20261204/tune_rx0.py) · [顶点与长度](../evidence/rx0-tuning-r3-20261204/geometry.json) · [候选补丁](../evidence/rx0-tuning-r3-20261204/candidate.patch) · [回填前铜区](../evidence/rx0-tuning-r3-20261204/zones-before-refill.json) · [回填后铜区](../evidence/rx0-tuning-r3-20261204/zones-after-refill.json)

In4.Cu 上原本没有 RX0 N 腿铜线。保留两腿同层线段之间的全部最小边缘间距见证位置。工程适用的异网线段净距下限为 **0.200 mm**，最小板级线宽为 **0.100 mm**。工程的默认差分间距 **0.250 mm** 是布线目标，本工程没有 RX0 专用的差分间距上限或未耦合长度限值。 [工程规则来源](../evidence/j2-pcie-r1-20261204/README.md#约束及出处)

## 逐项验证

| 检查项 | 调谐前 | 调谐后 |
| --- | --- | --- |
| `check_j2.py` | 退出 **1**，仅 1 项偏斜违规 | 退出 **0**，0 项违规 |
| P 腿平面长度 | 56.485576 mm | 58.149691 mm |
| N 腿平面长度 | 58.149691 mm | 58.149691 mm |
| 平面及含过孔的几何偏斜 | 两项均为 1.664115 mm | 两项均为 0.000000 mm |
| P 腿连通 | J15.133 → J2.43，1 个连通分量、无分支，9 段、3 过孔 | 同一对端点、1 个连通分量、无分支，17 段、同 3 过孔 |
| N 腿连通 | J15.131 → J2.41，1 个连通分量、无分支，10 段、3 过孔 | 端点、连通图、10 段和 3 过孔均一致 |
| 两腿线宽及线宽违规 | 全部 0.200 mm，0 项 | 全部 0.200 mm，0 项 |
| 同层 P/N 最小边缘间距 | F.Cu 0.300 mm、B.Cu 0.301 mm、In3.Cu 16.3152 mm | 三层数值及对应线段 UUID 一致 |
| KiCad 10.0.8 DRC，重填后 | 几何违规 0、未连接 3、原理图一致性问题 0，退出 **5** | 几何违规 0、相同未连接 3、原理图一致性问题 0，退出 **5** |
| PCIe 相邻参考铜筛查 | **FAIL**，4,455 / 11,883 样点覆盖，7,428 缺铜 | **FAIL**，4,476 / 11,904 样点覆盖，7,428 缺铜 |
| RX0 P / N 参考铜筛查 | P 265 / 569 覆盖，N 209 / 587 覆盖 | P 286 / 590 覆盖，N 209 / 587 覆盖 |

[调谐前 check](../evidence/rx0-tuning-r3-20261204/before-check.json) · [调谐后 check](../evidence/rx0-tuning-r3-20261204/after-check.json) · [调谐前 DRC](../evidence/rx0-tuning-r3-20261204/before-drc.json) · [调谐后 DRC](../evidence/rx0-tuning-r3-20261204/after-drc.json) · [DRC 逐项差异](../evidence/rx0-tuning-r3-20261204/drc-diff.json) · [工具退出码](../evidence/rx0-tuning-r3-20261204/exit-status.txt)

阻止全板 DRC 清零的三条未连接在两个报告中逐条一致。此次替换的走线没有新增间距、线宽、板边、短接或未连接报告。 [DRC 逐项差异](../evidence/rx0-tuning-r3-20261204/drc-diff.json)

| 既有未连接网络 | 起点（mm） | 终点（mm） |
| --- | --- | --- |
| `/PCIE0_RX1_P` | J15.139 (48.869, 1.974)，F.Cu | J2.31 (82.775, 35.752)，B.Cu |
| `/PCIE_WAKE` | J15.179 (36.869, 1.974)，F.Cu | J2.54 (75.227, 30.001)，B.Cu |
| `/PCIE0_PERST` | J15.181 (36.369, 1.974)，F.Cu | J2.50 (75.227, 31.001)，B.Cu |

参考铜比较按产品筛查规则在重填后的走线中心线以不大于 0.1 mm 的间距取样，检查紧邻铜层的已填 `/GND`。237 条共有线段逐点命中一致。替换段两侧保留直线各比较 65 个样点，坐标差最多 1 nm，命中一致。中间原直线路径的 54 个样点和蛇形路径的 75 个样点全部命中 In3.Cu 地铜。其余层的筛查计数相同。 [调谐前筛查](../evidence/rx0-tuning-r3-20261204/before-reference-screen.json) · [调谐后筛查](../evidence/rx0-tuning-r3-20261204/after-reference-screen.json) · [逐样点比对](../evidence/rx0-tuning-r3-20261204/reference-diff.json)

## 复现与范围

从知识库执行以下命令。复现脚本调用 KiCad 10.0.8 的 `pcb drc --refill-zones --save-board --all-track-errors --severity-all --schematic-parity --exit-code-violations`，在新建的 `/tmp` 目录生成重填前后 PCB 和报告，并验证用补丁生成的 PCB 与调谐脚本输出逐字节一致。首选本机已安装的 `/tmp/AppDir`，可用 `KICAD_CLI` 和 `KICAD_PYTHON` 指定等效的 CLI 与带 `pcbnew` 的 Python。

```bash
bash evidence/rx0-tuning-r3-20261204/replay.sh
```

归档报告对应的工作目录是 `/tmp/rx0-tuning-r3-20261204.KfM83C`。产品 PCB、工程、规则和原理图在跑前跑后的 SHA-256 一致。工作副本和证据文件未提交或推送。 [产品输入散列](../evidence/rx0-tuning-r3-20261204/product-input-sha256.txt) · [产品复跑后散列](../evidence/rx0-tuning-r3-20261204/product-output-sha256.txt) · [工作板回填前散列](../evidence/rx0-tuning-r3-20261204/boards-before-refill-sha256.txt) · [工作板回填后散列](../evidence/rx0-tuning-r3-20261204/boards-after-refill-sha256.txt)

结论限于 CAD 的端到端几何偏斜、连通、DRC 和相邻参考铜中心线筛查。过孔不连续点之间的分段匹配、阻抗、实际传播时延和实板链路均未测。
