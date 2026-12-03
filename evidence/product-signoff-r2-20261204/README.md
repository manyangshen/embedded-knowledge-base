# 产品快照签核证据

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 请求推理档 | high |
| 输入提交 | 396da67 |
| 日期 | 2026-12-04 |
| 产物路径 | docs/quality-upgrade-round2-signoff-2026-12-04.md、evidence/product-signoff-r2-20261204/ |

- [签核记录](../../docs/quality-upgrade-round2-signoff-2026-12-04.md)记录未通过项及每条 PCB 网络和 ERC 分组的处置。
- 基线 DRC／未连接／ERC 为 0／3／164。 [基线 DRC](baseline/drc.json) · [基线 ERC](baseline/erc.json) · [输入 SHA-256](baseline/product-input-sha256.txt) · [源文件复核](baseline/product-readonly-verify.log)
- 候选在 KiCad 10.0.8 与原规则下为 0／0／135。 [候选 DRC](candidate/drc.json) · [候选 ERC](candidate/erc.json) · [候选 SHA-256](candidate/project-sha256.txt) · [CAD 补丁](patches/snapshot-candidate.patch)
- ERC 清单共 164 行数据，28 个引脚的 NC 标记关闭 29 条诊断，135 条保留开放，豁免 0。 [逐项 CSV](erc-items.csv) · [分组 JSON](erc-groups.json) · [生成脚本](erc_inventory.py)
- Mechanical 对照按图页及完整违规对象比较原报告、H03 与隔离控制。 [对象级对照](mechanical/comparison.txt) · [重放日志](replay.log)

在知识库根目录运行以下命令。重放依赖 VM 已有的 KiCad 10.0.8 AppImage 解包目录及产品仓库。可用 KICAD_CLI、KICAD_DATA_DIR、CARRIER_REPO 指定等价环境。

    bash evidence/product-signoff-r2-20261204/replay.sh
    (cd evidence/product-signoff-r2-20261204 && sha256sum -c SHA256SUMS)

参考面筛查在另两份 /tmp 副本运行。先用相同的 DRC 命令加 --save-board 保存重填后的板，再用业务仓库的 evidence/step3-baseline-adoption-20261203/reference_screen.py 读取临时板。基线和候选筛查均退出 1。 [基线参考面报告](baseline/reference-screen.json) · [候选参考面报告](candidate/reference-screen.json)
