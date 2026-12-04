# 全仓质量升级 · 首轮修复记录

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 请求推理档 | high（跨文件排查） |
| 输入提交 | `d05df5e`（`d05df5eb661da376a28e0b4df9d7c3f16d207bf0`） |
| 产物路径 | `docs/quality-upgrade-round1-fixes-2026-12-04.md` |
| 日期 | 2026-12-04（任务指定；KiCad 原始报告保留运行环境时间） |

依据[首轮审计清单](quality-upgrade-round1-audit-2026-12-04.md)。H01、H02 已修复。H03 的历史快照三项数字已绑定并归档，当前产品快照与历史数字有差异，当前版签核证据仍待补。验证环境为 Linux、Python 3.13.5、Bash 5.2.37、KiCad CLI 和 pcbnew 10.0.8。验证范围为主机计算、教学试件和 CAD 报告，无实板验证。

## H01 · UART 接收容量单位

**修复前。** 在输入提交的工作区执行审计 L12 的两条命令。预算工具退出 0，给出 `capacity lower bound = 10 writable bytes; available = 10; sufficient for model`。独立的半字大小计算输出 `10 20`，即 10 帧需要 20 字节。

```sh
python3 tools/uart_buffer_budget.py --baud 110000 --data-bits 9 --parity none --stop-bits 1 --blackout-ms 1 --writable 10
python3 -c "import struct; n=110000//11//1000; print(n, n*struct.calcsize('<H'))"
```

**改动。** 先按线上帧长算到达帧并向上取整，再按接收元素宽度换算存储字节。默认 5–8 数据位占 1 字节、9 数据位占 2 字节；可用 `--storage-bytes-per-frame` 指定更宽的元素。保留 `--inflight-bytes` 的字节输入，并按整帧核验宽度。同步更新决策条目中的容量与 FIFO 条目口径。 [预算工具](../tools/uart_buffer_budget.py) · [决策条目](decisions/uart-buffer-budget.md) · [回归测试](../tools/tests/test_decision_tools.py)

**复跑。** 再执行上面原命令及下列命令。原命令现在报告 10000 帧/秒、10 帧、容量下界 20 字节、10 字节不足，`struct` 对照仍为 `10 20`。20 字节刚好满足模型，原 8N1 示例仍为 277 字节。预算 CLI 的退出 0 表示计算完成，容量判定见输出。单元测试退出 0，6 项通过，包括原 7E2 流控用例、9 位边界、更宽存储和非法宽度／非整帧在途字节。

```sh
python3 tools/uart_buffer_budget.py --baud 110000 --data-bits 9 --parity none --stop-bits 1 --blackout-ms 1 --writable 20
python3 tools/uart_buffer_budget.py --baud 921600 --data-bits 8 --parity none --stop-bits 1 --blackout-ms 3 --writable 277 --flow none
python3 -B -m unittest discover -s tools/tests -p 'test_*.py' -v
```

## H02 · PCB 参考铜重放验收

**修复前。** 直接复跑审计 P2 的 `git archive 046cc76` 命令。相关试件与脚本在 `046cc76`、`d05df5e` 间无差异。原始组 `runner=0`；仅以完整铜面的 `complete` 替换 `split30` 后，检查器从缺铜 1.400 mm²、退出 1 变成缺铜 0 mm²、退出 0，外层仍为 `runner=0`。

**改动。** 重放器逐例比较预期退出码和诊断，核对缺铜面积、x 范围、未知原因和断口 DRC 计数。所有命令仍写入 `results.txt`；断口仍单独生成 JSON。任一预期落空时，标准错误报告用例与退出码，整组退出 1。 [重放脚本](../evidence/reference-chain-20261203/run.sh) · [试件说明](../evidence/reference-chain-20261203/README.md)

**复跑。** 在仓库根目录执行。原始组退出 0，`results.txt` 与输入提交内原始日志逐字节一致。增强检查的 `split30`、`split24` 各退出 1，缺铜均为 1.400 mm²、x=35.000…39.000 mm；`complete` 退出 0；`gap`、`branch` 退出 2；`gap` DRC 有 2 项违规、1 项未连接，退出 5。替换组外层退出 1，日志保留 `split30 after` 缺铜 0 mm²、实际退出 0。独立的铜窗变异仍让检查器退出 1，但缺铜变为 1.750 mm²、x=35.000…40.000 mm，外层也退出 1。

```sh
bash -n evidence/reference-chain-20261203/run.sh
D=evidence/reference-chain-20261203
d=$(mktemp -d)
git archive d05df5e examples/pcb-reference-lab "$D" | tar -x -C "$d"
cp "$D/run.sh" "$d/$D/run.sh"
(cd "$d" && bash "$D/run.sh")
echo "runner=$?"
diff -u "$D/results.txt" "$d/$D/results.txt"
cp "$d/$D/complete.kicad_pcb" "$d/$D/split30.kicad_pcb"
(cd "$d" && bash "$D/run.sh")
echo "runner=$?"
rg -A2 '^split30 after' "$d/$D/results.txt"
git show "d05df5e:$D/split30.kicad_pcb" > "$d/$D/split30.kicad_pcb"
sed -i 's/(xy 39 21) (xy 39 10)/(xy 40 21) (xy 40 10)/' "$d/$D/split30.kicad_pcb"
(cd "$d" && bash "$D/run.sh")
echo "runner=$?"
rg -A2 '^split30 after' "$d/$D/results.txt"
```

## H03 · 产品板 DRC、未连接与 ERC 证据

用 KiCad 10.0.8 分别复跑两个隔离副本。当前目录对应业务提交 `1788fa55d97664eec6176f79e6aa9ae866259cd1`。业务仓库 `b7f7305c2009b4987ac21cc45970d6f2cd4df2ad` 的 `evidence/step3-final-review-20261203/` 记录了历史输入 `841665cbe828d65170a292936bc4fc4c217b80a8`、原始 DRC/ERC 和板、原理图、工程、规则的散列。历史导出经原散列校验；两次 CAD 检查均读取该完整历史工程的同一份副本，检查前后工程输入散列一致。现复跑报告、工程本地库表和库文件散列均已归档。 [原始 DRC JSON](../evidence/step3-product-audit-h03-20261204/drc.json) · [原始 ERC JSON](../evidence/step3-product-audit-h03-20261204/erc.json) · [输入 SHA-256](../evidence/step3-product-audit-h03-20261204/input-sha256.txt) · [报告 SHA-256](../evidence/step3-product-audit-h03-20261204/SHA256SUMS)

| KiCad 统计口径 | 业务历史报告 | 历史快照复跑 | 当前快照复跑 |
| --- | ---: | ---: | ---: |
| DRC `violations`，错误／警告／排除 | 27／0／0 | 27／0／0 | 0／0／0 |
| DRC `unconnected_items` | 1 | 1 | 3 |
| DRC `schematic_parity` | 0 | 0 | 0 |
| ERC `sheets[].violations`，错误／警告／排除 | 172／14／0 | 172／10／0 | 164／0／0 |
| DRC／ERC CLI 退出码 | 5／5 | 5／5 | 5／5 |

历史 DRC 的 18 项净距、9 项线宽错误和未连接对象与业务原报告相符。未连接为 `/PCIE0_RX1_P`，J15.139（`58d3e13e-bf6f-4477-b280-a664b0a888ed`）到 J2.31（`b3ab5ecb-c262-4990-a769-7e13d57b7dfd`）。历史 ERC 的 172 条错误逐项一致，由 167 条引脚未连接、4 条无驱动引脚、1 条无驱动电源组成。本次历史 ERC 的 182 条总数含 10 条警告，较业务原报告少 4 条 H1–H4 的 `Mechanical` 符号库配置警告。原运行的全局库环境仍待核实。历史复跑报告列有 5 类被忽略的 DRC 检查和 4 类被忽略的 ERC 检查。

当前副本的三条未连接为 `/PCIE0_RX1_P`（J15.139→J2.31）、`/PCIE_WAKE`（J15.179→J2.54）和 `/PCIE0_PERST`（J15.181→J2.50）。当前数字 **0／3／164** 无法支持当前版的 **27／1／172** 声明。当前版签核仍待补证据；历史报告对应历史输入，其三项错误或未连接计数均已复现。当前目录关键输入的 SHA-256 如下。

| 文件 | 当前快照 SHA-256 |
| --- | --- |
| `carrier-clean-sheet.kicad_pcb` | `5925439af7175d7157183853117303d93822262ad0d08a1a7650ca57b48f99e5` |
| `carrier-clean-sheet.kicad_sch` | `6b3b00401a3e465210227e67310d4dd3889c950a1b3f88487ca7dcc6a2c14651` |
| `carrier-clean-sheet.kicad_pro` | `e9fe57789e3ab3d1ce3042313831c6f9d96e8ba8cb78830aed9708d23739cc27` |
| `carrier-clean-sheet.kicad_dru` | `5061562735afd0a9ce2af5549a5b8ddddb3527fa7794387292a06868380ca6d1` |

复跑命令从知识库根目录执行。两个副本均在 `/tmp`，DRC 只在内存重填。计数读取 JSON 条目，排除项同时检查 `excluded` 标记和严重度。

```bash
carrier=/data/home/pcb-carrier
project=product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
history=841665cbe828d65170a292936bc4fc4c217b80a8
prior=b7f7305c2009b4987ac21cc45970d6f2cd4df2ad
prior_reports=evidence/step3-final-review-20261203
archive="$PWD/evidence/step3-product-audit-h03-20261204"
cli=/tmp/AppDir/bin/kicad-cli
tmp=$(mktemp -d)
mkdir "$tmp"/{current,history,current-reports,history-reports}
cp -a "$carrier/$project/." "$tmp/current/"
git -C "$carrier" archive "$history" "$project" | tar -x -C "$tmp/history"
git -C "$carrier" show "$prior:$prior_reports/SHA256SUMS" > "$tmp/prior-sha256.txt"
(cd "$tmp/history" && sha256sum -c "$tmp/prior-sha256.txt")
(cd "$archive" && sha256sum -c SHA256SUMS)
"$cli" version

check_product() (
  cd "$1" || exit 1
  find . -type f \( -name '*.kicad_pcb' -o -name '*.kicad_sch' -o -name '*.kicad_pro' \
    -o -name '*.kicad_dru' -o -name '*.kicad_sym' -o -name '*.kicad_mod' \
    -o -name fp-lib-table -o -name sym-lib-table \) -print0 |
    LC_ALL=C sort -z | xargs -0 sha256sum > "$2/input-sha256.txt"
  "$cli" pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations \
    --format json -o "$2/drc.json" carrier-clean-sheet.kicad_pcb
  echo "drc=$?"
  "$cli" sch erc --severity-all --exit-code-violations \
    --format json -o "$2/erc.json" carrier-clean-sheet.kicad_sch
  echo "erc=$?"
  sha256sum -c "$2/input-sha256.txt"
)

check_product "$tmp/current" "$tmp/current-reports"
(cd "$carrier/$project" && sha256sum -c "$tmp/current-reports/input-sha256.txt")
check_product "$tmp/history/$project" "$tmp/history-reports"
diff -u "$archive/input-sha256.txt" "$tmp/history-reports/input-sha256.txt"

for reports in "$tmp/current-reports" "$tmp/history-reports" "$archive"; do
  jq -s 'def counts:
    group_by(if .excluded then "exclusion" else .severity end)
    | map({key: (.[0] | if .excluded then "exclusion" else .severity end), value: length})
    | from_entries;
    {drc: (.[0].violations | counts), unconnected: (.[0].unconnected_items | length),
     parity: (.[0].schematic_parity | length), erc: ([.[1].sheets[].violations[]] | counts)}' \
    "$reports/drc.json" "$reports/erc.json"
done
```

## 其余审计项与回退范围

- `python3 tools/check_links.py` 退出 0，失效链接 0。路线验收以 `d=$(mktemp -d); PYTHONDONTWRITEBYTECODE=1 python3 eval/run_route_acceptance.py --output "$d/routes.md"` 复跑，退出 0，承诺路线 36/36、CLI 3/3。
- Sol 首批清单共 H01、H02、H03 三项。H03 的当前版签核和历史 ERC 警告环境差异保留待补。
- M01、M02 在审计中列为中优先级。复跑 `python3 eval/count_coverage.py` 仍退出 1，缺 `ekb-doc-000190` 至 `ekb-doc-000200` 的领域映射；`python3 eval/count_verification_levels.py` 仍退出 1，NET-01 的 `host-tested` 层级未被接受。领域归属与层级口径需分别处理。其余 M03–M08、F01–F02 依审计原优先级留待后续。
- H01 的差异范围为 `tools/uart_buffer_budget.py`、`tools/tests/test_decision_tools.py` 和 `docs/decisions/uart-buffer-budget.md`。H02 的差异范围为 `evidence/reference-chain-20261203/{run.sh,README.md}`。可按项用 `git diff d05df5e -- <该项路径>` 审阅，必要时将同一差异反向应用。
- H03 仅新增 `evidence/step3-product-audit-h03-20261204/` 内的两份 JSON 和两份散列清单。归档和本修复记录可独立移除。产品工程和教学试件均在临时目录复跑。
