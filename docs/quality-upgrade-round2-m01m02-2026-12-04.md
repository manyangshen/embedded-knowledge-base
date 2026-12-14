# 全仓质量升级 · M01/M02 修复记录

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 请求推理档 | high（跨文件） |
| 输入提交 | `cec5f5a`（`cec5f5a17834810b8ba51ce4e18b296a7f137b31`） |
| 产物路径 | `docs/quality-upgrade-round2-m01m02-2026-12-04.md` |
| 日期 | 2026-12-04 |

在仓库根目录使用 Python 3.13.5 复现并验证。问题编号沿用[首轮审计清单](quality-upgrade-round1-audit-2026-12-04.md)。

## 修复前原始报错

`python3 eval/count_coverage.py` 退出 1。以下为本次复现的完整 stderr，集合顺序随进程变化。

```text
Traceback (most recent call last):
  File "/data/home/embedded-knowledge-base/eval/count_coverage.py", line 37, in <module>
    raise ValueError(f'领域映射与文档不一致: {set(primary) ^ set(knowledge)}')
ValueError: 领域映射与文档不一致: {'ekb-doc-000195', 'ekb-doc-000197', 'ekb-doc-000198', 'ekb-doc-000194', 'ekb-doc-000200', 'ekb-doc-000192', 'ekb-doc-000199', 'ekb-doc-000191', 'ekb-doc-000196', 'ekb-doc-000193', 'ekb-doc-000190'}
```

`python3 eval/count_verification_levels.py` 退出 1。以下为完整 stderr。

```text
Traceback (most recent call last):
  File "/data/home/embedded-knowledge-base/eval/count_verification_levels.py", line 30, in <module>
    raise ValueError(f"ID 或 verification_level 无效: {relative}")
ValueError: ID 或 verification_level 无效: docs/problems/net01-offline-recovery.md
```

## 改动文件

| 文件 | 改动 |
| --- | --- |
| [docs/coverage-matrix.md](coverage-matrix.md) | 按主要问题逐篇核定 `000190` 到 `000200` 的主领域。把原有 10 篇深度文档和 6 条诊断路径的主属移入同一附录。每行给出依据和原文链接。 |
| [eval/count_coverage.py](../eval/count_coverage.py) | 统一从矩阵读取主属，移除编号上限和内嵌映射。实体重复、映射重复、主领域无效或文档与映射的 ID 集合不一致时均报错。打印 D01–D14 计数与领域合计。 |
| [docs/problems/net01-offline-recovery.md](problems/net01-offline-recovery.md) | 将登记条目 `ekb-doc-000200` 的 `verification_level` 从 `host-tested` 改为模型定义的 `host-compiled`。该条目有 GCC 主机编译和运行记录，接收端证据及未实板范围见原条目。 |
| [eval/test_knowledge_counts.py](../eval/test_knowledge_counts.py) | 校验两脚本的分组计数合计与登记表一致，覆盖缺失、重复和非法领域映射，并验证合法层级计数和非法层级退出 1。 |
| [.github/workflows/ci.yml](../.github/workflows/ci.yml) | 现有评测测试步骤同时发现路线和统计回归测试。 |
| `docs/quality-upgrade-round2-m01m02-2026-12-04.md` | 记录复现、改动、输出和独立复算方法。 |

NET-01 的路径和 ID 与[登记表](id-registry.md)一致。[知识模型](knowledge-model.md#验证证据层级判定)与[层级计数器](../eval/count_verification_levels.py)均采用 `host-compiled`、`simulated`、`source-listed`、`pending` 四值，计数器继续逐条验证登记的 ID 和层级。

## 修复后完整输出

`python3 eval/count_coverage.py`，退出码 **0**，stderr 为空。

```text
知识文档： 206 （doc 200 fault 6 ）
知识文档验证状态： {'主机测试及接收端验证，未实板': 1, '待复核': 205}
全部实体验证状态： {'主机测试及接收端验证，未实板': 1, '待复核': 211}
D01 9
D02 9
D03 16
D04 32
D05 15
D06 28
D07 16
D08 8
D09 13
D10 8
D11 40
D12 4
D13 4
D14 4
领域合计： 206
深度文档： 10
诊断路径： 6
tools 脚本： 7
Skill 脚本： 13
Skill： 0
工作流： 6
项目： 4
```

覆盖脚本的 `Skill：0` 沿用文件级 ID 口径。登记表有 12 个 Skill，其 `SKILL.md` 的 front matter 使用 `name`，没有顶层 `id`。

`python3 eval/count_verification_levels.py`，退出码 **0**，stderr 为空。

```text
host-compiled: 47
simulated: 12
source-listed: 56
pending: 91
合计: 206
```

## 独立复算

在仓库根目录用 Bash 运行。脚本先比较登记表、领域矩阵和 Markdown 文件头的完整 ID 列表。列表保留重复行，任一来源有额外、缺失或重复 ID 时，`diff` 会报差异并停止复算。之后分别按主领域和文件头的证据层级汇总。

```bash
(
  set -euo pipefail
  counts_tmp=$(mktemp -d)
  trap 'rm -r "$counts_tmp"' EXIT

  grep -E '^\| ekb-(doc|fault)-[0-9]{6} \|' docs/id-registry.md |
    awk -F '|' '{gsub(/[[:space:]]/, "", $2); print $2}' |
    sort > "$counts_tmp/registry"
  grep -E '^\| ekb-(doc|fault)-[0-9]{6} \|' docs/coverage-matrix.md |
    awk -F '|' '{
      gsub(/[[:space:]]/, "", $2)
      gsub(/[[:space:]*]/, "", $4)
      split($4, domains, "、")
      print $2, domains[1]
    }' | sort > "$counts_tmp/domains"
  find . -name .git -prune -o -type f -name '*.md' -exec awk '
    FNR == 1 { in_header = ($0 == "---"); id = level = ""; next }
    in_header && $0 == "---" {
      if (id ~ /^ekb-(doc|fault)-[0-9]+$/) print id, level
      in_header = 0
    }
    in_header && /^id:[[:space:]]*/ {
      id = $0
      sub(/^id:[[:space:]]*/, "", id)
      gsub(/[[:space:]"\047]/, "", id)
    }
    in_header && /^verification_level:[[:space:]]*/ {
      level = $0
      sub(/^verification_level:[[:space:]]*/, "", level)
      gsub(/[[:space:]"\047]/, "", level)
    }
  ' {} + | sort > "$counts_tmp/levels"

  cut -d ' ' -f 1 "$counts_tmp/domains" > "$counts_tmp/domain_ids"
  cut -d ' ' -f 1 "$counts_tmp/levels" > "$counts_tmp/level_ids"
  diff -u "$counts_tmp/registry" "$counts_tmp/domain_ids"
  diff -u "$counts_tmp/registry" "$counts_tmp/level_ids"

  awk '{print $2}' "$counts_tmp/domains" | sort | uniq -c
  awk '{print $2}' "$counts_tmp/levels" | sort | uniq -c
  cut -d '-' -f 2 "$counts_tmp/registry" | sort | uniq -c
  for source in registry domains levels; do
    printf '%s ' "$source"
    wc -l < "$counts_tmp/$source"
  done
  grep -h '^ekb-doc-000200 ' "$counts_tmp/domains" "$counts_tmp/levels"
)
```

两次 `diff` 均退出 0，三份清单各 206 行。各领域、各层级及 `doc`/`fault` 的复算值与完整输出一致。NET-01 的两条复算结果为 `ekb-doc-000200 D06` 和 `ekb-doc-000200 host-compiled`。

## 回归验证

- `python3 -B -m unittest discover -s eval -p 'test_*.py' -v` 退出 0，7 项通过，含新增统计测试 3 项与原路线测试 4 项。
- `python3 -B -m unittest discover -s tools/tests -p 'test_*.py' -v` 退出 0，6 项通过。
- 使用 `python3 eval/run_route_acceptance.py --output` 将公开路线结果写入临时目录，退出 0。承诺路线 36/36 命中正确小节，CLI 3/3 通过。
- 按 NET-01 条目的命令复跑修复版 GCC 主机验收和 Python 接收端测试，均退出 0。两组各恢复 4/4 帧，接收端 2 项测试通过。
- `python3 tools/check_links.py` 退出 0，失效链接 0。
