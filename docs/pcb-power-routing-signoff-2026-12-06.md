# PCB 布线步第一小段签核（电源网络布线）

> **superseded（当前状态已由后续记录接替）**：[查看 2026-12-11 fix5 主机 CAD 检查与未放行状态](pcb-fix5-cad-status-2026-12-11.md)。`225 → 91` 是当时电源布线阶段的整板未连接项数，历史签核原文保留如下。

- 日期：2026-12-06
- 产品：`pcb-carrier` `main`，基线 `4db03c0`（布局检查点），本次提交 `b1d63451478c78a6c7a972e516f9ecba79f1dd1f`
- 知识库：`embedded-knowledge-base` 分支 `pcb-reference-rules`
- 范围：仅电源网络布线：12V 输入（`+12V_IN`、`+12V`）、5V（`VDD_IN`）、3.3V（`+3V3`）、`3V3_SSD` 及地（`/GND`）回流路径；信号与 PCIe 差分对留待下一小段，未改动其既有走线。

## 最终数字（产品仓复跑，KiCad 10.0.0）

| 项目 | 基线 | 最终 |
|---|---|---|
| ERC 违规 | 0 | 0 |
| DRC 违规（带 schematic parity，severity-all） | 0 | 0 |
| schematic parity | 0 | 0 |
| unconnected items | 225 | 91 |
| 电源网络 unconnected（/GND、+12V、+12V_IN、VDD_IN、+3V3、3V3_SSD） | 134 | 0 |

- 证据：产品仓 `evidence/step-power-routing-20261206/`（`drc.json`、`erc.json`、`README.md`）。
- 做法摘要：`VDD_IN`、`3V3_SSD` 内层平面加过孔引出；`+3V3` 平面过孔加走线连接；`+12V`/`+12V_IN` 走线连接；GND 焊盘簇过孔连接既有 In1/In6 地平面，GND 平面连接改为实心连接以消除热释放辐条不足。

## 约束核验

- 板框 100 x 80 mm、铜层 8 层不变。
- 四角 M3 孔 H1 (3.5, 3.5)、H2 (96.5, 3.5)、H3 (3.5, 76.5)、H4 (96.5, 76.5) 位置不变；84 个封装位置、方向与层与基线逐一相同，冻结接口位置不变。

## 未完成事项

- unconnected 91 项均为信号与 PCIe 网络，属下一小段（信号与 PCIe 差分对布线）范围。
- 本签核不声明整板布线完成，也不声明可投板；后续仍需信号/PCIe 布线、阻抗与完整性复核及投板前检查。
