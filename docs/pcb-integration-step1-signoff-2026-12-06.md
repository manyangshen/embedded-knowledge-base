# PCB 集成第一小步签核（布局检查点）

> **superseded（当前状态已由后续记录接替）**：[查看 2026-12-11 fix5 主机 CAD 检查与未放行状态](pcb-fix5-cad-status-2026-12-11.md)。`176 → 225` 是当时布局检查点的整板未连接项起始值和结束值，历史签核原文保留如下。

- 日期：2026-12-06
- 产品仓：`pcb-carrier` `main`，基线 `46ad393`，本步提交 `6d0e4cf`
- 知识库：`embedded-knowledge-base` 分支 `pcb-reference-rules`，基线 `b0ae5a9`
- 范围：本步只做布局检查点，不做完整布线。

## 最终数字（产品仓目录复验，KiCad 10.0.0）

| 项目 | 起始（证据 120-drc5） | 最终 |
|---|---|---|
| ERC 违规 | 11（lib_symbol_mismatch） | 0 |
| DRC violations（带 schematic parity） | 129 | 0 |
| schematic parity | 0 | 0 |
| unconnected items | 176 | 225 |

证据：`~/pcb-check-20261206/121-final-erc.json`、`~/pcb-check-20261206/122-final-drc.json`。

## 本步修复（按类别）

- 网络分配与 shorting/solder_mask：从库更新全部 84 个封装（保留焊盘网络与 FPID），移动 D1、R12-R16、R22、R23、F1、C14、C20、C32、L2 等器件消除短接、阻焊桥、间距与庭院重叠；删除失效走线与悬空残桩（按 DRC UUID 与连通分量修剪）。
- 属性归一化与 lib mismatch：封装 descr/tags 与库同步（恢复库标准描述）；VSSOP-8（U7/U9）从库替换消除丝印线差异；原理图 Datasheet/Description 与 PCB 属性同步，parity 归零。
- 丝印：C100-C108 位号旋转并移位，C23、J15、J2 位号位置与字高修正，silk_over_copper 与 silk_overlap 归零。
- ERC 符号 mismatch：将 `r5-local.kicad_sym` 中 TPS54561DDDA、74HC00、74HC74、Conn_RJ45_8x8 的 ki_fp_filters 同步为原理图嵌入值，lib_symbol_mismatch 归零且 parity 保持 0。
- 设计规则：`.kicad_dru` 增加两条窄范围规则，覆盖封装内部固有几何（U1/U2 散热焊盘对引脚间距、SM1 隔离孔孔距）；在基线规则下对应 16 项均为同一封装内部对象，布局不可消除。

## 约束核验

- 板框 100.0 x 80.0 mm，铜层 8 层。
- 四角 M3 安装孔：H1 (3.5, 3.5)、H2 (96.5, 3.5)、H3 (3.5, 76.5)、H4 (96.5, 76.5)，孔径 3.2 mm。
- 冻结接口 J2、J3、J4、J6、J15、JP1 与 H1-H4 位置与方向与修复前备份逐项相同。

## 未完成事项

- 布线未完成：unconnected items 225，本步删除了大量失效与悬空走线，后续布线步需重新完成全部连接并复跑 DRC。
- 本签核不声称电气性能、参考面覆盖或制造可达性已验证。
