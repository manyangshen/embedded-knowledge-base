# fix5 复核指南：DRC 退出码 5、未连接与整板签核

DRC（设计规则检查）返回 exit 5（退出码 5），但几何违规为 0，应查哪里？先看本次命令是否启用了 `--exit-code-violations`，再分别数报告中的几何违规、未连接项和原理图与 PCB 一致性问题。fix5 起点只报告了未连接错误，仍返回 5。

**整体签核、实板签核均未通过，禁止制造、装配、上电。** [2026-12-11 主机 CAD 检查记录](pcb-fix5-cad-status-2026-12-11.md)

## 适用范围、术语与证据等级

本例使用 KiCad 10.0.8 和 2026-12-11 的 fix5 归档工程。**来源证据**是固定提交、设计文件及文件哈希。**主机测试**包括 DRC、ERC（电气规则检查，按工程设置检查原理图连线和引脚等电气规则）和板图量测，等级为主机 CAD。本案证据等级为非实板：无仿真、实板测量或现场反馈证据。

- **网**是设计上应电气相连的一组端点。**未连接项**是 DRC 报告的一处同网连接缺口。同一网有多处缺口时会出现多项，例如起点的 `+1V8` 有 7 项。
- **mate** 是差分对 P、N 两线的铜边净距。RX3 的局部接入段和主线各有自己的量测对象。**skew** 是 P、N 两线铜长的绝对差。整 TX 须先分腿合计两段铜长，再求差。

## 从新 shell 复核

在同一个 Bash shell 依次运行以下五步。本机证据目录为 `/data/home/pcb-pcie-20261206/fix5-inputs`，产品仓为 `/data/home/pcb-carrier`。回读需要 Git、`sha256sum` 和 Python 3。工程复跑另需 KiCad 10.0.8，以及能载入同版 `pcbnew`、NumPy 和 Shapely 的 Python 3.11。命令使用归档所用的 `/tmp/AppDir`；量测程序还读取同一 PCIe 工作区内的辅助归档。

### ① 确认对象

先读工程文件的字节，再读固定提交的 Git blob。哈希不符时停在这一步，先弄清文件来源。

```bash
set -eo pipefail
evidence=/data/home/pcb-pcie-20261206/fix5-inputs
a="$evidence/repair-20261211"
b="$evidence/repair2-20261211"
final="$b/final-verification"
product=/data/home/pcb-carrier
commit=8deb0e5adb390cf906e091fac3ead7c5ebf31f85
pcb=carrier-clean-sheet.kicad_pcb
sch=carrier-clean-sheet.kicad_sch
pro=carrier-clean-sheet.kicad_pro
product_dir=product/jetson-carrier-v1
candidate_dir="$product_dir/CLEAN_SHEET_IN_PROGRESS"
candidate_sha=baf10a6ef58f4b2b4a0ecfa514b8ee9812b88524f6934909bf750ba5dd116c04
schematic_sha=f49ead19694c19428e83b4a447d8e5ddde877e3c7e12f5cecb5a6660d555c378
baseboard_sha=a715eb59182800d19bd77498ba22dd44a9bae4dad309d7678771b5d37e1c4c75

check_sha() {
  printf '%s  %s\n' "$1" "$2" | sha256sum --check
}
blob_sha() {
  git -C "$product" cat-file blob "$commit:$1" | sha256sum
}

sha256sum "$final/$pcb" "$final/$sch" "$final/$pro"
check_sha "$candidate_sha" "$final/$pcb"
check_sha "$schematic_sha" "$final/$sch"
candidate_blob=$(blob_sha "$candidate_dir/$pcb")
baseboard_blob=$(blob_sha "$product_dir/jetson-orin-baseboard.kicad_pcb")
printf '%s\n%s\n' "$candidate_blob" "$baseboard_blob"
test "${candidate_blob%% *}" = "$candidate_sha"
test "${baseboard_blob%% *}" = "$baseboard_sha"
for file in "$sch" "$pro"; do
  archive_hash=$(sha256sum "$final/$file")
  commit_hash=$(blob_sha "$candidate_dir/$file")
  printf '%s\n%s\n' "$archive_hash" "$commit_hash"
  test "${archive_hash%% *}" != "${commit_hash%% *}"
done
```

预期归档 PCB 和提交中的 `CLEAN_SHEET_IN_PROGRESS/carrier-clean-sheet.kicad_pcb` 均为 `baf10a6ef58f4b2b4a0ecfa514b8ee9812b88524f6934909bf750ba5dd116c04`。同一提交的 `jetson-orin-baseboard.kicad_pcb` 为 `a715eb59182800d19bd77498ba22dd44a9bae4dad309d7678771b5d37e1c4c75`。提交中的候选工程配套原理图和项目文件与终验副本逐文件比对均不同。DRC（含一致性）绑定归档工程和 PCB，板图量测绑定归档 PCB，ERC 绑定归档工程的 `carrier-clean-sheet.kicad_sch`，其 SHA-256 为 `f49ead19694c19428e83b4a447d8e5ddde877e3c7e12f5cecb5a6660d555c378`。

### ② 回读一次失败

打开归档命令和退出码。逐项读取报告中两个端点的方括号网名，验证同项两端同网，再按网去重。

```bash
drc_summary() {
  python3 - "$@" <<'PY'
import json
import re
import sys
from collections import Counter
from pathlib import Path

directory = Path(sys.argv[1])
expected = tuple(map(int, sys.argv[2:]))
report = json.loads((directory / 'drc.json').read_text())
fields = [report[key] for key in ('violations', 'unconnected_items', 'schematic_parity')]
assert all(isinstance(rows, list) for rows in fields), directory

nets = Counter()
severity = Counter()
for row in fields[1]:
    names = [re.findall(r'\[([^\[\]]+)\]', end['description']) for end in row['items']]
    assert len(names) == 2 and len(names[0]) == 1 and names[0] == names[1], row
    nets[names[0][0]] += 1
    severity[row['severity']] += 1

counts = tuple(map(len, fields))
exit_code = int((directory / 'drc.exit').read_text())
print(directory, '/'.join(map(str, counts)), '网', len(nets), dict(severity), 'exit', exit_code)
print('未连接项按网计数', dict(sorted(nets.items())))
assert (*counts, len(nets), severity['error'], exit_code) == expected, directory
PY
}

cat "$a/00-baseline/drc.command" "$a/00-baseline/drc.exit"
check_sha 4c0066a85d6988027e1ba2febc211adf6d0c502e9359f690b09a4c524bf1eb72 "$a/00-baseline/$pcb"
# 参数顺序：几何、未连接、一致性、网数、未连接 error 数、退出码
drc_summary "$a/00-baseline" 0 75 0 43 75 5
```

预期命令含 `--exit-code-violations`，报告为 `0/75/0`、43 网、75 个 `error`，退出码为 5。网名清单包含 `/PCIE0_CLK_P`、`/PCIE0_CLK_N`、`/PCIE_WAKE`、`/USB_DP`、`/USB_DN`，其中没有 JTAG 网名。这个退出码对应本次未连接错误，具体失败类别由三个数组和严重度定位。

### ③ 找到交接点

沿参考时钟、PERST、CLKREQ 的三个归档阶段向前查，再比对交接双方及终验的报告和板身份。

```bash
handoff_sha=a14da17a1e8b4f3bf07f12b046680e377f40fdb20aee12d6c696747c17abf652
drc_summary "$a/09-refclk" 0 73 0 41 73 5
drc_summary "$a/10-perst" 0 72 0 40 72 5
drc_summary "$a/11-clkreq" 0 71 0 39 71 5
for directory in "$a/final-verification" "$b/01-baseline"; do
  check_sha "$handoff_sha" "$directory/$pcb"
  drc_summary "$directory" 0 71 0 39 71 5
done
check_sha "$candidate_sha" "$final/$pcb"
drc_summary "$final" 0 0 0 0 0 0
```

预期参考时钟 P、N 接通后剩 73 项，PERST 接通后剩 72 项，CLKREQ 接通后剩 71 项。两份交接报告都是 `0/71/0`、39 网，两块交接板哈希相同。续修终验为 `0/0/0`。按 `repair-sol-20261211.md` 的“逐簇实测”核对前四项消除，再从 `repair2-sol-20261211.md` 的“逐网消除与每次试板”确认哪些试板真正写入候选。

### ④ 检查局部修复代价

用存档 P、N 铜长重算长差。逐个检查 12 个分段和 4 条整 TX 的对象及字段，按原始精度比较门限。量测程序输出的 `layer`、`ids` 和 `objects` 可用于回到 PCB 定位间距的两个铜对象。

```bash
work=$(mktemp -d)
cat > "$work/read-lengths.py" <<'PY'
import json
import math
import sys
from pathlib import Path

directory, access_ok, segments_over, tx_over = sys.argv[1:5]
data = json.loads((Path(directory) / 'checks.json').read_text())
pairs, tx, watch = (data[key] for key in ('pairs', 'tx', 'watch'))
assert set(pairs) == {f'{part}{i}' for part in ('RX', 'TX0_', 'TXB_') for i in range(4)}
assert set(tx) == {f'TX{i}' for i in range(4)}

def verified_skew(row, p, n):
    skew = abs(p - n)
    assert math.isfinite(skew) and math.isclose(skew, row['skew'], abs_tol=1e-12), row
    return skew

segment = {name: verified_skew(row, row['P'], row['N']) for name, row in pairs.items()}
total = {}
for i in range(4):
    name = f'TX{i}'
    p, n = (sum(pairs[f'{part}_{i}'][leg] for part in ('TX0', 'TXB')) for leg in ('P', 'N'))
    assert all(math.isclose(a, b, abs_tol=1e-12) for a, b in ((p, tx[name]['P']), (n, tx[name]['N']))), name
    total[name] = verified_skew(tx[name], p, n)

access = watch['RX3_access']
main = pairs['RX3']['mate']
print(directory)
for label, probe in (('RX3 接入', access), ('RX3 主线', main)):
    assert math.isfinite(probe['mm'])
    print(label, repr(probe['mm']), f"显示 {probe['mm']:.9f} mm",
          f"余量 {probe['mm'] - 0.140:+.9f} mm", probe['layer'], probe['ids'])
print('RX3 分段长差原值', repr(segment['RX3']))
assert (access['mm'] >= 0.140) == (access_ok == 'yes')
for label, values, limit, expected in (
    ('分段', segment, 0.020, segments_over), ('整 TX', total, 0.150, tx_over),
):
    over = sorted(name for name, value in values.items() if value > limit)
    worst = max(values, key=values.__getitem__)
    print(label, len(values), '最大', worst, f'{values[worst]:.9f} mm', '超限', over)
    assert len(over) == int(expected), label

if len(sys.argv) == 6:
    archived = json.loads((Path(sys.argv[5]) / 'checks.json').read_text())
    for name in ('pairs', 'tx', 'watch'):
        assert data[name] == archived[name], f'{name} 与归档量测不一致'
PY
python3 "$work/read-lengths.py" "$a/00-baseline" no 7 3
python3 "$work/read-lengths.py" "$a/01-rx3-mate" yes 7 3
python3 "$work/read-lengths.py" "$a/02-rx3-length" yes 6 3
python3 "$work/read-lengths.py" "$a/08-rx2-length" yes 0 0
python3 "$work/read-lengths.py" "$final" yes 0 0
```

| 阶段（各目录的 `checks.json`） | RX3 接入 `watch.RX3_access.mm` 原值（mm） | RX3 分段 `pairs.RX3.skew` 原值（mm） | 判读 |
|---|---:|---:|---|
| `repair-20261211/00-baseline` | 0.13614866735805728 | 0.15865130333641986 | 两项均超限。 |
| `repair-20261211/01-rx3-mate` | 0.1548235933223938 | 0.1789181806368063 | 接入达标，长差仍超限。 |
| `repair-20261211/02-rx3-length` | 0.1548235933223938 | 1.4550515459177404e-08 | 给 RX3 N 腿补长后，两项均达标。 |
| `repair2-20261211/final-verification` | 0.1548235933223938 | 1.4550515459177404e-08 | 续修终验保留两项读数。 |

接入间距门限为 ≥0.140 mm。起点显示 **0.136148667 mm**，第 01 簇起显示 **0.154823593 mm**，余 **+0.014823593 mm**。终验 RX3 主线的 `pairs.RX3.mate.mm` 原值为 `0.14746874368075596` mm，显示 **0.147468744 mm**，在同一门限下余 **+0.007468744 mm**。两项分别定位至 In2.Cu 接入和主线的量测对象。

`prompt-sol-repair-20261211.md` 第 1、2 项给出间距和长差门限。起点超限的 **7 个分段**依修复顺序为 RX3、TX0_0、TX0_1、RX1、RX0、TX0_2、RX2，分别见第 02 至 08 簇。起点超限的 **3 条整 TX**为 TX0、TX1、TX2。到第 08 簇两组均无超限。

| 终验量测组 | 覆盖 | 最大对象 | 最大长差（mm，九位小数显示） | 门限（mm） | 原始字段 |
|---|---:|---|---:|---:|---|
| 分段长差 | 12 个 | TXB_0 | 0.009685818 | ≤0.020 | `pairs.*.P`、`pairs.*.N`、`pairs.*.skew` |
| 整 TX 长差 | 4 条 | TX0 | 0.009686542 | ≤0.150 | 对应 `TX0_i` 和 `TXB_i` 分腿求和，比对 `tx.*.P`、`tx.*.N`、`tx.*.skew` |

### ⑤ 从工程文件重建终验

先回读归档终验的 ERC 和两个退出码，再把整个工程复制到临时目录。副本保留项目设置、规则、本地库和库表，先移除副本中的旧输出以免误读。按归档参数复跑，再用归档程序读取副本 PCB 并在副本写出新量测。

```bash
erc_summary() {
  python3 - "$1" <<'PY'
import json
import sys
from pathlib import Path

directory = Path(sys.argv[1])
report = json.loads((directory / 'erc.json').read_text())
sheets = report['sheets']
assert isinstance(sheets, list) and sheets
violations = [page['violations'] for page in sheets]
assert all(isinstance(rows, list) for rows in violations)
total = sum(map(len, violations))
exit_code = int((directory / 'erc.exit').read_text())
severities = report['included_severities']
ignored = report['ignored_checks']
print(directory, 'ERC', total, 'exit', exit_code, severities, 'ignored_checks', len(ignored))
assert set(severities) == {'error', 'warning', 'exclusion'}
assert (total, exit_code, len(ignored)) == (0, 0, 4)
PY
}

cat "$final/drc.command" "$final/drc.exit" "$final/erc.command" "$final/erc.exit"
erc_summary "$final"
app=/tmp/AppDir
cli="$app/bin/kicad-cli"
measure_python="$app/bin/python3.11"
test -x "$cli" && test -x "$measure_python" && test "$("$cli" version)" = 10.0.8 || {
  echo '缺少归档所用的 KiCad 10.0.8 或 Python 3.11，请记录工程未复跑。' >&2
  exit 1
}
recheck="$work/engineering"
mkdir "$recheck"
cp -a "$final/." "$recheck/"
check_sha "$candidate_sha" "$recheck/$pcb"
check_sha "$schematic_sha" "$recheck/$sch"
(
  cd "$recheck"
  rm -- drc.json drc.exit erc.json erc.exit checks.json
  drc_exit=0
  "$cli" pcb drc --schematic-parity --format json --severity-all \
    --all-track-errors --exit-code-violations -o drc.json "$pcb" || drc_exit=$?
  printf '%s\n' "$drc_exit" > drc.exit
  erc_exit=0
  "$cli" sch erc --format json --severity-all --exit-code-violations \
    -o erc.json "$sch" || erc_exit=$?
  printf '%s\n' "$erc_exit" > erc.exit
  printf 'DRC exit %s，ERC exit %s\n' "$drc_exit" "$erc_exit"
  PYTHONPATH="$app/shared/lib/python3.11/dist-packages" \
    "$measure_python" -B "$a/check.py" .
)
drc_summary "$recheck" 0 0 0 0 0 0
erc_summary "$recheck"
python3 "$work/read-lengths.py" "$recheck" yes 0 0 "$final"
printf '复跑产物目录 %s\n' "$recheck"
```

预期复跑 DRC 三项为 **0/0/0**，ERC 逐页合计 **0**，两个退出码分别为 **0、0**，分段、整 TX 及间距探针读数与归档一致。ERC 的全严重度覆盖 `error`、`warning`、`exclusion`，归档配置仍跳过 `ignored_checks` 中的 4 项规则。报告时间戳可以不同。工具、工程或量测依赖缺失时，记录具体缺项及已完成的检查，在回执中分别写明“归档回读”和“工程复跑”的结果。

## 失败轨迹与板身份

| 阶段 | 未连接（项／网） | DRC（几何／未连接／一致性） | 原始证据 |
|---|---:|---:|---|
| fix5 起点 | **75／43** | 0／75／0 | `repair-20261211/00-baseline/drc.json` |
| 初修交接／续修起点 | **71／39** | 0／71／0 | `repair-20261211/final-verification/drc.json` 和 `repair2-20261211/01-baseline/drc.json` |
| 续修终验 | **0／0** | 0／0／0 | `repair2-20261211/final-verification/drc.json` |

三行均由 `violations`、`unconnected_items`、`schematic_parity` 的数组长度得到 DRC 计数。网数来自各行 `unconnected_items[].items[].description` 的端点网名去重。交接双方的 PCB SHA-256 均为 `a14da17a1e8b4f3bf07f12b046680e377f40fdb20aee12d6c696747c17abf652`。

昨日状态页的候选板哈希片段勘误为 `…4a0ecfa5…`，依据是步骤①实读的归档 PCB 和固定提交 blob。昨日回执 `/data/home/kb-20261212/review.out` 前段的 `PASS` 来自 `review.py` 的正文字符串匹配，同一回执后段印出的哈希才是文件字节的量测结果。两块产品 PCB 的哈希和工程归属见步骤①。产品仓配置下的报告归属仍待核，`jetson-orin-baseboard.kicad_pcb` 也需要绑定到本板及其配套工程的 DRC、ERC 和板图量测。

## 复核规则与反例

| 规则与触发条件 | 判读与查询 | 反例 | 下一步 |
|---|---|---|---|
| DRC 返回 5 | 跑步骤②，先查 `drc.command` 和 `drc.exit`，再查三个数组及各项 `severity`。 | **错误说法：**退出码 5 一定表示几何违规。起点几何与一致性数组为空，75 个未连接 error 足以触发这次退出。 | 按失败类别定位。遇到未连接，先核 `items[].description` 的两端网名及端点，再按网处理和回归。 |
| 几何违规为 0 | 跑步骤③、④、⑤，分别查 `unconnected_items`、`schematic_parity`、`watch.RX3_access.mm`、`pairs.*.skew`、`tx.*.skew` 和 ERC 的 `sheets[].violations`，同时核验签核凭证。 | 起点几何为 0 仍有 75 项未连接。第 01 簇 RX3 接入间距达标时，长差仍超限。 | 每项分别记账，数值回归齐全后仍按下文签核停点处理。 |
| 使用中间态判断修复进度 | 跑步骤③，查同阶段的 `unconnected_items` 和端点网名，同时对同目录 PCB 执行 `sha256sum`。 | **错误说法：**把交接的 39 网写进起点，或把放弃试板计入候选消除量。 | 只用写入候选的阶段计数。若中间证据缺失，可记“已核起点 75 项、终点 0 项；交接板及报告缺失，中间计数待核”。本案两份报告和板身份均已核对，中间态为 71 项／39 网。 |

## 紧余量、阻塞与停点

以下字段均来自 `repair2-20261211/final-verification/checks.json`。先以未舍入值判读，再显示余量。历史探针疑点见 `diagnosis-astra.md` 的“每次回查及紧余量”。[昨日状态页](pcb-fix5-cad-status-2026-12-11.md)

| 紧余量对象 | 候选板读数与余量 | 原始字段及待核项 |
|---|---|---|
| TXB_2 worst | **0.202124203 mm**，门限 0.20 mm，余 **+0.002124203 mm** | `pairs.TXB_2.worst.mm`。 |
| TXB_1 J2 端部铜边距 | 原始值 **0.24271287790885732 mm**，门限 0.24 mm，余约 **+2.713 μm** | `watch.J2.mm`。昨日任务给值 **0.242712678 mm** 的归属待核。 |
| TXB_1 P 端接入替代探针 | **0.244399180 mm**，门限 0.24 mm，余 **+0.004399180 mm** | `watch.access.mm`。原零余量未独立核实，原探针和适用板版本待核。 |

### TXB_1 P 端接入原零余量如何独立核实

**结论（来源、主机测试／CAD）**　历史板身份未确认，TXB_1 P 端原零余量未独立核实，FIX5 终验替代探针可复算。仿真、实板测量和现场反馈本批均无新增证据。

从新开的 Bash 开始，后续步骤沿用步骤①设置的路径。差分对结果表（`requested.tsv`、`pairs20.txt`、`pairs19.txt`）提供按 `pair` 保存的 `worst_mm` 和 `mate_mm`。板图 `*.kicad_pcb` 提供铜段、焊盘和过孔。选点规则决定从板图挑哪些铜、在哪层和哪些对象量距，再按对应门限和比较条件判定。步骤①、②锁定并复算终验板，步骤③、④核对历史表和题给零值。

**① 锁定终验板**

- **作用**　对实际 PCB 文件计算 SHA-256，与 `$E/repair2-sol-20261211.md` 第 125 行的候选板哈希核对。
- **命令**

```bash
set -eo pipefail
R=/data/home/pcb-pcie-20261206
E="$R/fix5-inputs"
F="$E/repair2-20261211/final-verification"
pcb="$F/carrier-clean-sheet.kicad_pcb"
sha=baf10a6ef58f4b2b4a0ecfa514b8ee9812b88524f6934909bf750ba5dd116c04
printf '%s  %s\n' "$sha" "$pcb" | sha256sum -c -
```

- **预期输出**　终验 PCB 路径后显示 `OK`。
- **判读**　哈希不匹配或文件不可读时，停在版本归属，不引用终验量测。当前 `fix3-inputs/candidate` 下的 PCB 与终验板同哈希，该目录名还曾用于其他版本。初修交接板和诊断时的交付板哈希前缀分别是 `a14da17a` 和 `4c0066a8`，见 `$E/repair-sol-20261211.md` 和 `$E/diagnosis-astra.md`。

**② 从终验 PCB 重算两个已知探针**

- **作用**　只调用归档检查器的内存量测函数 `measure()`，核对读数、层、UUID、限制对象和接入段集合。检查器的主程序会写回 `checks.json`，归档目录只用于读取。
- **命令**

```bash
PYTHONPATH=/tmp/AppDir/shared/lib/python3.11/dist-packages \
  /tmp/AppDir/bin/python3.11 -B - "$R" "$E" "$F" <<'PY'
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

root, evidence, final = map(Path, sys.argv[1:])
routes = {
    'panel-inputs/route.json': '1b0094e7b7161843f7fe6ab9ed43411aa3ab6d7e6a7e3f58b4574b50a139b0fe',
    'txb1gg-inputs/historical/route.json': 'b788cc0ec3aa078cb1a8962c6f6f78cfd4fa80832bd3769e2162ec5c415883e2',
}
for rel, expected in routes.items():
    assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == expected, rel
sys.path.insert(0, str(evidence / 'repair-20261211'))
from check import NAME, measure
import pcbnew

actual = json.loads(json.dumps(measure(final)['watch']))
board = pcbnew.LoadBoard(str(final / NAME))
selected = {str(track.m_Uuid.AsString()): track for track in board.GetTracks()
            if track.GetNetname() == '/C_PCIE0_TX1_P'}
layer_counts = Counter(board.GetLayerName(selected[uid].GetLayer()) for uid in actual['access_ids'])
assert layer_counts == {'F.Cu': 7, 'B.Cu': 1}, layer_counts
saved = json.loads((final / 'checks.json').read_text())['watch']
for key in ('J2', 'access', 'access_ids'):
    assert actual[key] == saved[key], key
print(actual['J2']['mm'], actual['access']['mm'], len(actual['access_ids']))
PY
```

- **预期输出**　`0.24271287790885732 0.24439918027136742 8`。前两项单位为 mm，最后一项是替代探针选取的铜段数。
- **判读**　输出对应 `$F/checks.json` 的 `watch.J2`、`watch.access` 和 `watch.access_ids`。若比对失败，停在报错字段。若缺少该 KiCad/Python 环境，停止 PCB 重算。需要继续查历史记录时，在新 Bash 重跑步骤①，再执行步骤③和④，并将从 JSON 取得的终验读数记为“仅回读归档，未从 PCB 重算”。

两个已知探针的门限来自 `$E/repair-20261211/check.py` 中 `threshold` 的 `J2` 和 `access` 项，均为 `0.240 mm`。先用原值减门限，再换单位和舍入。

| 读数归属 | 限制对象与余量 |
|---|---|
| 终验 J2 端部铜边距 `0.24271287790885732 mm` | `watch.J2` 为 F.Cu 上 P 线对 N 线。余 `+0.00271287790885732 mm`，即 `+2.71287790885732 μm`，显示为 `+2.713 μm`。摘要的 `0.242712878 mm` 是净距取九位小数的显示值。 |
| 昨日任务给出的 J2 值 `0.242712678 mm` | 按昨日状态页所列 `0.240 mm` 门限计算，余 `+2.712678 μm`，取三位小数也为 `+2.713 μm`。原始量测、探针和板版本待核。 [昨日状态页](pcb-fix5-cad-status-2026-12-11.md) |
| 终验 P 端接入替代探针 `0.24439918027136742 mm` | `watch.access` 为 F.Cu 上 P 线对 J2.33 地线。余 `+0.00439918027136742 mm`，显示为 `+0.004399180 mm`。`$E/repair2-sol-20261211.md` 的“TXB_1 P 端”行指此替代探针。 |

**③ 按字节排除表候选，用 R19 同值行验证认板停点**

- **作用（来源、主机测试）**　题述写作七位 `abc677e`，身份日志实际要求 `pairs20.txt` 的 MD5 前缀 `abc6777e`。另存的字面串只有 30 个十六进制字符，完整 MD5 需 32 个。现有记录缺历史 PCB SHA-256 和可绑定的 Git 提交。
- **命令**

```bash
python3 -B - "$R" <<'PY'
import csv
import hashlib
import json
import os
import re
import stat
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

root = Path(sys.argv[1])
identity = root / 'tune2-inputs/abc6777e-identity.log'
prefix = re.search(r'^required_md5_prefix=([0-9a-f]+)$', identity.read_text(), re.M)[1]
literal = (root / 'r20-inputs/inputs/requested-md5.txt').read_text().strip()
assert prefix == 'abc6777e' and literal.startswith(prefix) and re.fullmatch(r'[0-9a-f]{30}', literal)

def raise_scan_error(error):
    raise error

names = {'pairs20.txt', 'baseline-pairs20.txt'}
paths = []
for directory, _, filenames in os.walk(root, onerror=raise_scan_error, followlinks=False):
    for name in names.intersection(filenames):
        path = Path(directory) / name
        if stat.S_ISREG(path.lstat().st_mode):
            paths.append(path)

digests = {}
for path in sorted(paths):
    data = path.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    sha256 = hashlib.sha256(data).hexdigest()
    rel = path.relative_to(root).as_posix()
    digests[rel] = (md5, sha256)
    print(f'{rel}\tmd5={md5}\tsha256={sha256}')

master = 'pairs20.txt'
baseline_copy = 'tune4-inputs/baseline-pairs20.txt'
outlier = 'tx01b-inputs/all-p/pairs20.txt'
master_md5 = 'adcc7777d07b26d103f91b1d46dbe0fb'
master_sha = '9b39e34e2b11e7d06617af995678b93cf604e791605162d61fb21815398ce804'
outlier_md5 = 'bc4dc862fb9f3249e490f0db2baaf302'
outlier_sha = '8712c53fc5a24568291e19dcc7917d957948a161cf4695df121ba2d6fb7ab70a'
expected_copies = {
    master, baseline_copy,
    'r20-inputs/inputs/pairs20.txt', 'r20-inputs/replay/pairs20.txt',
    'tune2-inputs/replay-1/pairs20.txt', 'tune2-inputs/replay-2/pairs20.txt',
    'tune4-inputs/replay-1/pairs20.txt', 'tune4-inputs/replay-2/pairs20.txt',
    'tx01b-inputs/mixed/pairs20.txt',
}
counts = Counter(md5 for md5, _ in digests.values())
name_counts = Counter(path.name for path in paths)
hits = [path for path, (md5, _) in digests.items() if md5.startswith(prefix)]
print(json.dumps(dict(prefix=prefix, literal_length=len(literal), candidate_count=len(paths),
                      name_counts=name_counts, md5_counts=counts, prefix_matches=hits), ensure_ascii=False))
assert not hits, ('表候选命中，待核对 PCB 及回放归属', hits)
assert digests.keys() == expected_copies | {outlier}, sorted(digests)
assert name_counts == {'pairs20.txt': 9, 'baseline-pairs20.txt': 1}, name_counts
assert counts == {master_md5: 9, outlier_md5: 1}, counts
assert all(digests[rel] == (master_md5, master_sha) for rel in expected_copies)
assert digests[outlier] == (outlier_md5, outlier_sha)

def read_pairs(path):
    with (root / path).open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    by_pair = {row['pair']: row for row in rows}
    assert len(rows) == len(by_pair) == 12, path
    return by_pair

def values(row):
    return tuple(Decimal(row[field]) for field in ('worst_mm', 'mate_mm'))

requested = read_pairs('r20-inputs/inputs/requested.tsv')
r20 = read_pairs(master)
r19 = read_pairs('pairs19.txt')
assert requested.keys() == r20.keys() == r19.keys()
different = sorted(pair for pair in requested if values(requested[pair]) != values(r20[pair]))
assert different == ['TX0_0', 'TX0_1', 'TX0_2', 'TX0_3', 'TXB_1'], different
pair = 'TXB_1'
given, master_values, r19_values = (values(table[pair]) for table in (requested, r20, r19))
assert given == r19_values == (Decimal('0.313644'), Decimal('0.245004'))
assert master_values == (Decimal('0.260113'), Decimal('0.245004'))
twistfails = sorted(pair for pair, row in r19.items() if row['result'] == 'TWISTFAIL')
assert twistfails == ['TX0_1', 'TX0_2', 'TX0_3'], twistfails
print(json.dumps(dict(pairs_per_table=len(requested), different_pairs=different,
                      TXB_1_requested=list(map(str, given)), TXB_1_R20=list(map(str, master_values)),
                      TXB_1_R19=list(map(str, r19_values)), R19_TWISTFAIL=twistfails,
                      historical_board_status='未确认'), ensure_ascii=False))
PY
```

- **预期输出**　范围为 `$R` 下的常规文件，不跟随符号链接。逐项打印 10 个相对路径及 MD5、SHA-256，其中 9 个同名 `pairs20.txt`，另 1 个是 `tune4-inputs/baseline-pairs20.txt`。两种 MD5 分别为 `adcc7777d07b26d103f91b1d46dbe0fb`（9 份）和 `bc4dc862fb9f3249e490f0db2baaf302`（`tx01b-inputs/all-p/pairs20.txt`）。`prefix_matches=[]`，正本 SHA-256 为 `9b39e34e2b11e7d06617af995678b93cf604e791605162d61fb21815398ce804`。
- **预期输出（逐对反例）**　各表 12 个唯一键。指定表与 R20 正本在 `TX0_0`、`TX0_1`、`TX0_2`、`TX0_3`、`TXB_1` 五对有差异。TXB_1 指定表和 R19 都为 `0.313644 / 0.245004 mm`，R20 正本为 `0.260113 / 0.245004 mm`。R19 原表同时有 `TX0_1` 至 `TX0_3` 三项 `TWISTFAIL`，`historical_board_status` 仍为“未确认”。
- **停点**　文件集合或摘要变化时，保留新输入及完整清单，重新列举并核对来源。发现前缀匹配时只登记“表候选命中”。表解析、键集合或反例核对不符时，停在对应断言，检查表版本和列。R21 两次 12/12 回放明确绑定 `adcc7777…` 正本，R19 的 TXB_1 同值行只能登记为局部一致。原始依据见 `$R/tune2-inputs/abc6777e-identity.log`、`$R/tune4-inputs/assemble.py` 和 `$R/evid-20261208-tune4.md`。

**④ 追到题给零值的赋值，核对替代探针并登记缺口**

- **作用（来源、主机测试／CAD）**　对照归档 JSON 与生成源码，分别定位题给零值、复现标记和计算得到的替代读数。用终验替代探针的正余量走一次原探针判读，检查能否补齐原谓词和门限。
- **命令**

```bash
python3 -B - "$R" "$F" <<'PY'
import ast
import json
import sys
from decimal import Decimal
from pathlib import Path

root, final = map(Path, sys.argv[1:])
record = json.loads((root / 'tune2-inputs/abc6777e-tight-watch.json').read_text())
given = record['required_reference']['TXB1_P_access_margin_mm']
measurements = record['required_baseline_measurements']
archive = record['archive_diagnostic_only']
reference_key = 'TXB1_P_access_user_reference_margin_mm'
reproduced_key = 'TXB1_P_access_user_reference_reproduced'
probe_key = 'TXB1_P_access_probe_min_mm'
assert given == 0.0 and measurements == [] and len(archive) == 16
assert record['blocked_reason'] == 'required_md5_prefix_not_mounted'
assert all(row[reference_key] == given and row[reproduced_key] is False for row in archive)
assert archive[0][probe_key] == 0.24439918027137297

source = root / 'tune-inputs/verify.py'
assignments = {node.arg: node.value for node in ast.walk(ast.parse(source.read_text()))
               if isinstance(node, ast.keyword) and node.arg in (reference_key, reproduced_key, probe_key)}
assert ast.unparse(assignments[reference_key]) == '0.0'
assert ast.unparse(assignments[reproduced_key]) == 'False'
assert ast.unparse(assignments[probe_key]) == 'min(probe)'
for key, value in assignments.items():
    print(f'{source.relative_to(root)}:{value.lineno} {key}={ast.unparse(value)}')

saved = json.loads((final / 'checks.json').read_text(), parse_float=Decimal)['watch']
access = saved['access']['mm']
threshold = Decimal('0.240')  # repair-20261211/check.py, threshold['access']
assert saved['J2']['mm'] == Decimal('0.24271287790885732')
assert access == Decimal('0.24439918027136742')
assert len(set(saved['access_ids'])) == len(saved['access_ids']) == 8
assert access > threshold
print(json.dumps(dict(
    historical_board_status='未确认', requested_margin_mm=given, historical_pcb_sha256=None,
    required_baseline_measurements=measurements, original_reproduced=archive[0][reproduced_key],
    archive_diagnostic_count=len(archive), first_archive_probe_min_mm=archive[0][probe_key],
    blocked_reason=record['blocked_reason'], original_status='未独立核实',
    original_clearance_mm=None, original_threshold_mm=None, original_comparison=None,
    original_margin_mm=None, final_J2_mm=str(saved['J2']['mm']), final_access_mm=str(access),
    final_access_threshold_mm=str(threshold), final_access_margin_mm=str(access - threshold),
    final_access_ids=saved['access_ids'],
), ensure_ascii=False))
PY
sed -n '27,37p;89,104p;119,133p' "$R/fix4-inputs/measure.py"
sed -n '79,84p' "$E/repair-20261211/check.py"
```

- **预期输出（历史项）**　题给 `0.0`、指定基线量测 `[]`、原项复现 `false`，16 条诊断记录均保留同一个 `0.0` 和 `false`。源码将常量写入 `TXB1_P_access_user_reference_margin_mm`，将 `min(probe)` 写入 `TXB1_P_access_probe_min_mm`，首条诊断读数为 `0.24439918027137297 mm`。历史 PCB 摘要及原项实测净距、门限、比较符和余量均输出 `null`。
- **预期输出（终验归档）**　J2 为 `0.24271287790885732 mm`，替代净距为 `0.24439918027136742 mm`，替代门限 `0.240 mm`，余 `+0.004399180 mm`（显示九位小数），同时列出 8 个选段 UUID。此步读取 `checks.json`，几何结果是否已从板图重算由步骤②确定。对照归档 R21 时，`0.000000000 mm` 是同一替代探针读数的变化量。依据为 `$R/evid-20261208-fix4.md` 的“四处紧余量”。
- **停点**　源码赋值或归档字段不符时，停在对应断言，核对生成版本。替代探针正余量只支撑终验局部判读，原项仍停在缺少原板和原规则。重复记录题给零值不增加原项的量测证据。

**资深复核依据（来源、主机测试／CAD）**

- `watch()` 从 `$R/panel-inputs/route.json` 的 `fixed_endpoint_delta.paths` 定位 J2 的两组 F.Cu 端线并逐段互量。替代探针纳入板上 P 网全部 7 条 F.Cu 线和该路线首条非 F.Cu P 段（B.Cu），在同层对象中排除本对 P/N 后求最小净距。量测模块同时读取 `$R/txb1gg-inputs/historical/route.json`，用于区分 TX0 主线跨线段。两份路线的 SHA-256 依次为 `1b0094e7b7161843f7fe6ab9ed43411aa3ab6d7e6a7e3f58b4574b50a139b0fe` 和 `b788cc0ec3aa078cb1a8962c6f6f78cfd4fa80832bd3769e2162ec5c415883e2`。步骤②以整条记录比对 `J2`、`access` 和 `access_ids`，包括限制对象、网名、层、端点、线宽、未舍入读数及全部选段 UUID。
- `watch.J2` 和 `watch.access` 的 `ids` 按序对应 `objects`。下表来自终验 PCB 与量测记录，坐标和宽度均为 nm。对这两组限制线段，`Scene.measured()` 用中心线间最短距离减去两段各自的半线宽，再除以 `1e6` 得到 mm。该函数对过孔使用分层半径，对焊盘使用外接框。结果表中的 `worst/mate` 是按对汇总的外部／对内净距，J2 端部与 P 端替代净距各有选段规则。

| 限制线段用途 | UUID | 网名／层 | 端点（nm） | 线宽（nm） |
|---|---|---|---|---:|
| J2、替代探针共用的 P 线 | `64ed23fe-0cf8-499e-803f-c2eb89b22129` | `/C_PCIE0_TX1_P`／F.Cu | (74300000, 34751000) → (73750000, 34565000) | 200000 |
| J2 的 N 线 | `ce7391f7-821c-451c-ac76-51fc1fd78a0c` | `/C_PCIE0_TX1_N`／F.Cu | (74220000, 34251000) → (73750000, 34100000) | 200000 |
| 替代探针的 J2.33 地线 | `e6d8b9d1-f304-4e7b-b0b3-017aa8cd6562` | `/GND`／F.Cu | (74320000, 35252000) → (73830000, 35090000) | 250000 |

终验检查器在有前一阶段记录时，对两个已知探针使用 `value < threshold or value < old['watch'][name]['mm']` 报失败。等于门限时还需满足相对前一阶段无下降。上述 `0.240 mm` 和比较条件来自 `$E/repair-20261211/check.py`，历史原预检的门限和比较条件仍缺。

**恢复原项（来源）**　先取得匹配指定前缀的原表，以及可把表绑定到同轮路线、固定障碍、回放入口和具体 PCB 的记录。给 PCB 计算并记录 SHA-256，登记可追溯的提交或归档来源。再取得原预检谓词或足以重建它的见证，包括铜段、层、对比对象、门限、比较符和恰等于门限时的判法。缺任一环便记录对应缺口。全部溯源后才复算，输出限制对象、层、未舍入净距、门限与有符号余量，按实际数值和原比较条件判定。依据为 `$R/evid-20261208-tune2.md` 的恢复条件及 `$R/tune3-inputs/acceptance.tsv` 的 TXB_1 行。

待补齐的四项签核证据为 **J2 采购来料凭证、受控客户图、装配书面许可、SSD 端链路训练**。当前停在归档候选工程的主机 CAD 复核阶段。**整体签核、实板签核均未通过，禁止制造、装配、上电。**

## 经验四层

| 层 | 从症状到下一步 |
|---|---|
| 解法 | 退出码 5 先按失败类别定位。对局部改线，分别复核接入间距、主线间距、分段长差和整 TX，再沿候选板的实际交接复核整板连接。 |
| 坑 | 只看几何计数容易漏掉连接失败，只看接入探针容易漏掉长差回退，只看正文字符串容易把哈希拼写误当成文件身份。 |
| 查询方式 | 步骤②读取 `drc.command`、`drc.exit` 和 `unconnected_items[].items[].description`。步骤④用 `watch.RX3_access`、`pairs.RX3.mate` 的层和 UUID 定位铜对象，用 `pairs.RX3.P`、`pairs.RX3.N` 重算长差。步骤①、③将读数绑定到板身份。 |
| 决策记录 | 第 01 簇 RX3 接入越过 0.140 mm 门限，长差仍高于 0.020 mm，因此第 02 簇给 N 腿补长，再查其余分段与整 TX。第 08 簇确认两组长差均无超限。交接后仅将实际写入候选的布线纳入主轨迹，终验留存三类 DRC、逐页 ERC、退出码和量测。保留该版本用于主机 CAD 复核，签核停点仍适用。 |

## 重新运行 CAD 并绑定工程与报告

补齐取证后，从指定产品提交或独立归档导出专用、自包含的工程目录，包含对应的 PCB、原理图、项目文件及存在的规则和本地库。不要用另一份工程的原理图来验证同名 PCB。先将导出记录与提交／归档绑定，再用 KiCad 10.0.8 从全新目录运行：

```bash
python3 tools/kicad_evidence.py run "$INPUT_DIR" carrier-clean-sheet "$NEW_OUTPUT"
python3 tools/kicad_evidence.py verify "$INPUT_DIR" "$NEW_OUTPUT" "$PINNED_MANIFEST_SHA256"
```

[检查器](../tools/kicad_evidence.py)锁定输入文件和 JSON 报告的 SHA-256、命令参数及退出码，并列出实际启用严重度和忽略的检查。把首条命令打印的 manifest 哈希独立记录到受审版本；不要用待验文件自己给自己发证。对系统库或外部模型另做版本锁定。用[回归测试](../tools/tests/test_kicad_evidence.py)检查漏文件、输入变更和报告篡改等反例。

退出码 0 仅表示该自包含工程的主机 CAD 四项计数为零；1 表示有发现或 KiCad 报违规；2 表示证据不可验证。几何专用探针、规则覆盖、外部依赖和工程签核仍要单独核查。该流程没有找到历史 TXB_1 P 原探针或证明产品仓等于候选板，不解除制造、装配或上电停点。
