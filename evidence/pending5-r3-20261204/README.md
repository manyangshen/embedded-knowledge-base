# 第三轮 pending 条目主机验证证据

| 记录项 | 值 |
| --- | --- |
| 请求模型 | `gpt-6.2-sol` |
| 推理档 | `high`（跨文件） |
| 输入提交 | `21db237`（`21db2379951b3676758498284d4c6775114dab83`） |
| 产物路径 | `docs/quality-upgrade-round3-pending5-2026-12-04.md`、`evidence/pending5-r3-20261204/` |
| 日期 | 2026-12-04（任务记录日期，实际 UTC 见运行环境） |

从仓库根目录运行下列命令即可重放。归档的同名 `ekb-doc-*.txt` 保存每条命令的原始 stdout 和 stderr。五条命令实际退出 0；GCC 脚本中的故意漏链命令退出 1，诊断内容已保留。主机环境与选取、分级依据见以下记录。 [执行环境](environment.txt) · [实施记录](../../docs/quality-upgrade-round3-pending5-2026-12-04.md)

```bash
python3 evidence/pending5-r3-20261204/ekb-doc-000072.py
bash evidence/pending5-r3-20261204/ekb-doc-000104.sh
bash evidence/pending5-r3-20261204/ekb-doc-000106.sh
python3 evidence/pending5-r3-20261204/ekb-doc-000113.py
python3 evidence/pending5-r3-20261204/ekb-doc-000116.py
```

| 条目 | 脚本 | 原始输出 |
| --- | --- | --- |
| `ekb-doc-000072` | [I2C 重放](ekb-doc-000072.py) | [stdout/stderr](ekb-doc-000072.txt) |
| `ekb-doc-000104` | [GCC 与 Make 主机构建](ekb-doc-000104.sh) | [stdout/stderr](ekb-doc-000104.txt) |
| `ekb-doc-000106` | [Git 文件范围走查](ekb-doc-000106.sh) | [stdout/stderr](ekb-doc-000106.txt) |
| `ekb-doc-000113` | [伪终端重放](ekb-doc-000113.py) | [stdout/stderr](ekb-doc-000113.txt) |
| `ekb-doc-000116` | [数字脉冲采样](ekb-doc-000116.py) | [stdout/stderr](ekb-doc-000116.txt) |

变更前后分别执行计数和链接检查；变更后运行 eval 单元测试与公开路线验收。公开路线的 `--output` 指向本轮证据目录。

```bash
python3 eval/count_verification_levels.py
python3 -m unittest discover -s eval -p 'test_*.py'
python3 eval/run_route_acceptance.py --output evidence/pending5-r3-20261204/eval-route-details.txt
python3 tools/check_links.py
```

[基线计数](count-before.txt) · [基线 pending 清单](pending-before.tsv) · [复跑计数](count-after.txt) · [层级差异](level-delta.txt) · [单元测试输出](eval-unittest.txt) · [路线摘要](eval-route.txt) · [路线逐题输出](eval-route-details.txt) · [基线链接输出](links-before.txt) · [复跑链接输出](links-after.txt)
