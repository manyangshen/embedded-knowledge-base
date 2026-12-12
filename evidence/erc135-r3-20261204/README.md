# 第三轮 ERC 135 项处置证据

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 推理档 | high |
| 输入提交 | `405e640`（`405e6405dfb942c89b8942703ede757114a0288c`） |
| 产物路径 | `docs/quality-upgrade-round3-erc135-2026-12-04.md`、`evidence/erc135-r3-20261204/` |
| 日期 | 2026-12-04（记录日期，JSON 保留 VM 实际运行时间） |
| 产品快照 | `1788fa55d97664eec6176f79e6aa9ae866259cd1`，第二轮候选补丁加第三轮增量 |

- [签核记录](../../docs/quality-upgrade-round3-erc135-2026-12-04.md)汇总关闭 1、书面豁免 0、产品待决 134，以及 PCIe 地铜筛查的定位与处置。
- [ERC 逐项表](erc-items.csv)含 135 行，按图页、类型、严重度、对象 UUID、描述和坐标与 KiCad JSON 核对。每条待决项记录两个选项及后果。源表的条目号沿用第二轮，保留编号空隙。 [核对结果](verification.json)
- [修复前 ERC](before/erc.json)和[修复前 DRC](before/drc.json)对应已应用第二轮补丁的产品副本。[修复后 ERC](after/erc.json)和[修复后 DRC](after/drc.json)再应用[第三轮增量](patches/round3.patch)。两阶段 ERC 退出 5，DRC 退出 0。补丁范围可由两阶段[修复前散列](before/project-sha256.txt)和[修复后散列](after/project-sha256.txt)核对。
- 两次筛查均 FAIL，退出 1。重放脚本验证前后逐线段和缺口坐标相同，归档一份明细。坐标为 PCB 绝对坐标，单位 mm。缺口表中的首末坐标是同一连续未覆盖区间内实际采到的中点，索引从 0 开始。 [修复前筛查](before/reference-screen.json) · [修复后筛查](after/reference-screen.json) · [线段及填铜轮廓](before/reference-segments.json) · [缺口坐标](before/reference-gaps.csv)
- 两条路径的验收均要求原筛查返回 `SCREEN_ONLY`、退出码为 0（有效线段数大于 0、跳过圆弧数为 0、未覆盖样本数为 0）。全严重度重填 DRC 的退出码须为 0，并分别报告零错误、零警告、零未连接、零一致性问题。
- [一段相邻走线的对照移除](probe/segment-coverage.json)仅用于验证缺铜原因，单独归档 [诊断 DRC](probe/drc.json)。
- [源目录前散列](product-input-sha256.txt)与[源目录后散列](product-output-sha256.txt)逐项一致。候选及诊断改动全在独立 `/tmp` 目录。实板验证未开展。 [重放日志](replay.log)

逐项表来源缩写

| 值 | 文档 |
| --- | --- |
| DG | NVIDIA Jetson Orin NX / Orin Nano Product Design Guide，DG-10931-001 v1.5。 [模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) |
| SP | NVIDIA Jetson Orin Nano Developer Kit Carrier Board Specification，SP-11324-001 v1.3。J2 的对照对象为 J11 x4，表 2-7。 [开发板规格](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) |
| V5、V2 | 产品提交 1788fa5 的 `requirements/v5-frozen-design-input.md` 与 `requirements/v2.md`，冒号后的数字为行号。 [V5](/data/home/pcb-carrier/requirements/v5-frozen-design-input.md) · [V2](/data/home/pcb-carrier/requirements/v2.md) |
| TE | TE 2309413-1 官方产品页 « PCB Mount Retention Type » 条目及产品图纸号。 [TE 连接器资料](https://www.te.com/en/product-2309413-1.html) |
| R2-REVIEW | 输入提交 405e640 的 [第二轮独立复核](../../docs/quality-upgrade-round2-signoff-review-2026-12-04.md) |

从知识库根目录运行。重放依赖 KiCad 10.0.8 及产品仓库，默认路径在脚本头部。环境等价时可用 `CARRIER_REPO`、`KICAD_CLI`、`KICAD_PYTHON`、`KICAD_DATA_DIR` 覆盖。重放输出由脚本打印，位于新建的 `/tmp/erc135-r3-replay-*` 目录。

    bash evidence/erc135-r3-20261204/replay.sh
    (cd evidence/erc135-r3-20261204 && sha256sum -c SHA256SUMS)
