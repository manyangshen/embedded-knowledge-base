# 首轮质量升级独立复核记录

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-astra |
| 请求推理档 | high |
| 输入提交 | `d05df5e`（`d05df5eb661da376a28e0b4df9d7c3f16d207bf0`） |
| 产物路径 | `docs/quality-upgrade-round1-review-2026-12-04.md` |
| 日期 | 2026-12-04（任务指定） |

H01、H02 和 H03 的数值与证据核对均通过。H03 当前产品板仍有 3 项未连接、164 项 ERC 错误，产品签核仍开放。第 4 项中，受控差异均与修复相关，工作区另有 7 个无关的未跟踪条目。以下命令从知识库根目录以 Bash 执行，CAD 重放使用临时副本。核对依据为[首轮审计清单](quality-upgrade-round1-audit-2026-12-04.md)与[Sol 修复记录](quality-upgrade-round1-fixes-2026-12-04.md)。

## 1. H01 · UART 预算通过

9N1 每帧有 11 个线上位，110000 baud 持续 1 ms 到达 10 帧。按每帧存一个半字计算，需要 20 字节。8N1 每帧有 10 个线上位，921600 baud 持续 3 ms 到达 276.48 帧，向上取整后需要 277 个单字节元素。三个 CLI 调用均退出 0，容量是否足够由输出的最后一个计算项判定。

```bash
for n in 10 20; do
  python3 -B tools/uart_buffer_budget.py --baud 110000 --data-bits 9 --parity none --stop-bits 1 --blackout-ms 1 --writable "$n"
  echo "rc=$?"
done
python3 -B tools/uart_buffer_budget.py --baud 921600 --data-bits 8 --parity none --stop-bits 1 --blackout-ms 3 --writable 277 --flow none
echo "rc=$?"
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tools/tests -p 'test_*.py' -v
```

原始输出节选，依命令顺序排列。单元测试退出 0，其中 5 项属于预算工具。

```text
arrivals = 10000 × 0.001 s = 10.000 frames; ceil = 10
buffered frames = 10 + 0 extra in-flight = 10; storage = 2 bytes/frame
capacity lower bound = 20 writable bytes; available = 10; insufficient
rc=0
capacity lower bound = 20 writable bytes; available = 20; sufficient for model
rc=0
arrivals = 92160 × 0.003 s = 276.480 frames; ceil = 277
buffered frames = 277 + 0 extra in-flight = 277; storage = 1 bytes/frame
capacity lower bound = 277 writable bytes; available = 277; sufficient for model
rc=0
Ran 6 tests in 0.141s

OK
```

## 2. H02 · PCB 参考铜重放通过

从输入提交提取规则、检查器和试件，叠加工作区待复核的 `run.sh`。原始组退出 0，日志与提交内的原始日志逐字节相同。随后仅用完整铜面覆盖 `split30.kicad_pcb`。此时检查器正确报告缺铜面积为 0，外层脚本发现缺铜负例失效，退出 1。

```bash
D=evidence/reference-chain-20261203
t=$(mktemp -d)
git archive d05df5e examples/pcb-reference-lab "$D" | tar -x -C "$t"
cp "$D/run.sh" "$t/$D/run.sh"
(cd "$t" && bash "$D/run.sh")
echo "original=$?"
cat "$t/$D/results.txt"
git show "d05df5e:$D/results.txt" | cmp - "$t/$D/results.txt"
echo "cmp=$?"
cp "$t/$D/complete.kicad_pcb" "$t/$D/split30.kicad_pcb"
(cd "$t" && bash "$D/run.sh")
echo "replacement=$?"
rg -A2 '^split30 after' "$t/$D/results.txt"
```

原始输出节选，`exit` 为用例退出码，`original` 和 `replacement` 为整组退出码。

```text
original=0
10.0.8
split30 after
FAIL 受检走线投影缺铜 1.400 mm²，缺铜范围 x=35.000…39.000 mm
exit=1
gap DRC
Found 2 violations
Found 1 unconnected items
Saved DRC Report to evidence/reference-chain-20261203/gap-drc.json
exit=5
cmp=0
split30 after: expected exit=1 and output containing [缺铜 1.400 mm²，缺铜范围 x=35.000…39.000 mm]; got exit=0 (see evidence/reference-chain-20261203/results.txt)
replacement=1
split30 after
PASS 受检走线投影全部有参考铜，缺铜面积 0 mm²
exit=0
```

## 3. H03 · 产品板计数、散列与环境差异核对通过

| 证据来源 | DRC 错误 | 未连接 | 原理图一致性问题 | ERC 错误 | ERC 警告 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 历史输入 `841665c`，业务提交 `b7f7305` 留存的原报告 | 27 | 1 | 0 | 172 | 14 |
| 知识库 H03 归档，同一历史输入的 Sol 复跑报告 | 27 | 1 | 0 | 172 | 10 |
| 当前业务提交 `1788fa5`，该提交留存的报告 | 0 | 3 | 0 | 164 | 0 |
| 本次从 `1788fa5` 导出后独立生成的报告 | 0 | 3 | 0 | 164 | 0 |

**历史输入与报告。** 直接对两份归档 JSON 求 SHA-256，与归档清单逐字一致。历史导出的 11 个工程及本地库输入全部通过归档清单校验，其中板、原理图、工程和规则还通过业务原报告随附清单的校验。

```bash
A="$PWD/evidence/step3-product-audit-h03-20261204"
B=/data/home/pcb-carrier
P=product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
H=841665cbe828d65170a292936bc4fc4c217b80a8
O=b7f7305c2009b4987ac21cc45970d6f2cd4df2ad
C=1788fa55d97664eec6176f79e6aa9ae866259cd1
R=evidence/step3-final-review-20261203
G=evidence/step3-drc-grid-20261203
T=$(mktemp -d)
mkdir "$T"/{history,prior,current}
git -C "$B" archive "$H" "$P" | tar -x -C "$T/history"
git -C "$B" archive "$O" "$R" | tar -x -C "$T/prior"
(cd "$A" && sha256sum drc.json erc.json && sha256sum -c SHA256SUMS)
(cd "$T/history/$P" && sha256sum -c "$A/input-sha256.txt")
(cd "$T/history" && sha256sum -c "$T/prior/$R/SHA256SUMS")
```

```text
70515b2eea53de231debb8ce5c6d03de9716a4af8678e9bc33ffa428779f759c  drc.json
69056bdc25fc068e418ebc2c3db69d727e94e2e5fc2d7c3b69e47eb6860e715f  erc.json
drc.json: OK
erc.json: OK
```

**当前快照。** 知识库 H03 目录只归档了历史复跑 JSON。当前数字另有可定位的原始证据，位于业务提交 `1788fa5` 的 `evidence/step3-drc-grid-20261203/{drc.json,erc.json}`。用 KiCad CLI 10.0.8 对该提交的产品工程独立复跑。四个输入散列与 Sol 表格一致，复跑前后校验通过。对新旧报告分别删除生成日期并规范化 JSON 后，DRC 和 ERC 各自全文相同。

```bash
git -C "$B" archive "$C" "$P" "$G" | tar -x -C "$T/current"
(cd "$T/current" && sha256sum -c "$G/SHA256SUMS")
cli=/tmp/AppDir/bin/kicad-cli
"$cli" version
(
  cd "$T/current/$P" || exit 1
  sha256sum carrier-clean-sheet.kicad_{pcb,sch,pro,dru} | tee "$T/current-inputs"
  "$cli" pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations --format json -o "$T/drc.json" carrier-clean-sheet.kicad_pcb
  echo "drc=$?"
  "$cli" sch erc --severity-all --exit-code-violations --format json -o "$T/erc.json" carrier-clean-sheet.kicad_sch
  echo "erc=$?"
  sha256sum -c "$T/current-inputs"
)
for report in drc erc; do
  diff -q <(jq -S 'del(.date)' "$T/current/$G/$report.json") <(jq -S 'del(.date)' "$T/$report.json")
  echo "$report cmp=$?"
done
```

```text
Found 0 violations
Found 3 unconnected items
Found 0 schematic parity issues
drc=5
Found 164 violations
erc=5
drc cmp=0
erc cmp=0
```

**计数口径与四条警告。** 分别读取 DRC 的 `violations`、`unconnected_items`、`schematic_parity` 及所有 ERC sheet 的 `violations`。严重度分组前先处理排除标志，下列输出中空对象表示零条目。ERC 再按 sheet UUID 路径及完整 violation 对象作多重集差，保留重复次数。

```bash
for dir in "$T/prior/$R" "$A" "$T/current/$G" "$T"; do
  jq -cs 'def counts: group_by(if .excluded then "exclusion" else .severity end)
    | map({(if .[0].excluded then "exclusion" else .[0].severity end):length}) | add // {};
    {drc:(.[0].violations|counts),unconnected:(.[0].unconnected_items|length),
     parity:(.[0].schematic_parity|length),erc:([.[1].sheets[].violations[]]|counts)}' "$dir/drc.json" "$dir/erc.json"
done
python3 - "$T/prior/$R/erc.json" "$A/erc.json" <<'PY'
import sys, json
from collections import Counter
def items(path):
    with open(path) as f:
        return Counter(json.dumps([s['uuid_path'], v], sort_keys=True)
                       for s in json.load(f)['sheets'] for v in s['violations'])
old, new = map(items, sys.argv[1:])
for group in [old-new, new-old]:
    print('count', group.total())
    for row in sorted(group.elements()):
        v = json.loads(row)[1]
        print(v['severity'], v['type'], v['items'][0]['description'], v['description'])
PY
```

```text
{"drc":{"error":27},"unconnected":1,"parity":0,"erc":{"error":172,"warning":14}}
{"drc":{"error":27},"unconnected":1,"parity":0,"erc":{"error":172,"warning":10}}
{"drc":{},"unconnected":3,"parity":0,"erc":{"error":164}}
{"drc":{},"unconnected":3,"parity":0,"erc":{"error":164}}
count 4
warning lib_symbol_issues Symbol H1 [MountingHole] The current configuration does not include the symbol library 'Mechanical'
warning lib_symbol_issues Symbol H2 [MountingHole] The current configuration does not include the symbol library 'Mechanical'
warning lib_symbol_issues Symbol H3 [MountingHole] The current configuration does not include the symbol library 'Mechanical'
warning lib_symbol_issues Symbol H4 [MountingHole] The current configuration does not include the symbol library 'Mechanical'
count 0
```

172 条历史 ERC 错误逐项一致。Sol 如实标注了历史复跑少 4 条警告及原运行全局库配置待核实。差集能确认受影响的库和符号，原环境为何缺少该库仍待证。当前三条未连接涉及 `/PCIE0_RX1_P`、`/PCIE_WAKE`、`/PCIE0_PERST`，当前快照签核仍开放。

## 4. 改动范围 · 受控 diff 通过，工作区全量纯净性不通过

在新建本记录前检查了相对输入提交的完整补丁、暂存区和未跟踪文件。

```bash
git rev-parse HEAD
git diff d05df5e
git diff --name-status d05df5e
git diff --cached --name-only
git ls-files --others --exclude-standard
```

HEAD 为 `d05df5eb661da376a28e0b4df9d7c3f16d207bf0`。暂存区命令输出为空。五个受控文件中，H01 占三个，分别对应计算、测试和决策说明。H02 占两个，对应重放器和试件说明。

```text
M	docs/decisions/uart-buffer-budget.md
M	evidence/reference-chain-20261203/README.md
M	evidence/reference-chain-20261203/run.sh
M	tools/tests/test_decision_tools.py
M	tools/uart_buffer_budget.py
```

未跟踪清单共 12 个条目，其中修复交付物为下列 5 个。

```text
docs/quality-upgrade-round1-fixes-2026-12-04.md
evidence/step3-product-audit-h03-20261204/SHA256SUMS
evidence/step3-product-audit-h03-20261204/drc.json
evidence/step3-product-audit-h03-20261204/erc.json
evidence/step3-product-audit-h03-20261204/input-sha256.txt
```

另外 7 个条目在本次复核开始时已经存在。原审计清单也记有这些类型的 KiCad 状态、历史、锁文件和测试程序。Git 未跟踪清单无法判定各文件的创建者。

```text
evidence/reference-chain-20261203/complete.kicad_prl
evidence/reference-chain-20261203/gap.kicad_prl
examples/pcb-reference-lab/.history/
examples/pcb-reference-lab/moved-void.kicad_prl
examples/pcb-reference-lab/~moved-void.kicad_pcb.lck
examples/pcb-reference-lab/~moved-void.kicad_pro.lck
projects/connected-gateway-device/test_runner
```
