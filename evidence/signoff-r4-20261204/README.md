# 第四轮签核证据

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 推理档 | high |
| 输入提交 | `dc6f6dd`（`dc6f6dde0a6164f1303357ab920b6f8fb2504c0e`） |
| 产物路径 | `docs/quality-upgrade-round4-signoff-2026-12-04.md`、`evidence/signoff-r4-20261204/` |
| 日期 | 2026-12-04 |

候选为 CAD 试布。DRC 0 错误、0 警告、0 未连接、0 一致性问题。ERC 134 项关闭 16、书面豁免 0、开放 118。参考面筛查 `FAIL`，357 条有效线段、0 条跳过圆弧、1,852/13,144 个采样点未覆盖。产品没有本轮提交。[签核记录](../../docs/quality-upgrade-round4-signoff-2026-12-04.md)

| 文件或目录 | 内容 |
| --- | --- |
| [erc-decisions.csv](erc-decisions.csv) | 134 项逐项决策、ERC 对象 UUID、引脚、坐标、出处、实际修改和开放原因 |
| [erc-reconciliation.json](erc-reconciliation.json) | 逐对象对账、计数和网表变化 |
| [before/exit-status.txt](before/exit-status.txt) | 产品 HEAD 加第二轮、第三轮和 RX0 三份补丁后的报告 |
| [after/exit-status.txt](after/exit-status.txt) | 16 个新增 NC 和八层专用地层试布后的报告，含换层清单、补接路径和 RX0 复测 |
| [pcie-route-audit.json](pcie-route-audit.json) | 29 个 PCIe 数据、时钟、控制网的端点及前后走线几何 |
| [island-probe/reference-screen.json](island-probe/reference-screen.json) | 仅在隔离副本保留填充孤岛后的 DRC 和原筛查输出 |
| [product-existing/drc-refill.json](product-existing/drc-refill.json) | 原产品目录直接复跑的报告、挂载和文件散列 |
| [product-commit.txt](product-commit.txt) | 原产品 HEAD 及本轮落盘状态 |
| [candidate.patch](candidate.patch) | 针对产品原 HEAD 的原理图、PCB 差异 |
| [SHA256SUMS](SHA256SUMS) | 本目录证据文件清单及散列 |

从知识库运行 `bash evidence/signoff-r4-20261204/replay.sh` 可在 `/data/home/tmp-work/` 重建候选，核对报告及原筛查脚本散列。脚本使用 KiCad 10.0.8 和同版本 `pcbnew`，路径可由 `KICAD_CLI`、`KICAD_PYTHON`、`KICAD_DATA_DIR` 环境变量指定。脚本退出 0 表示复现证据，其中包括候选 ERC 和参考面筛查失败。产品路径用于读取输入对象。
