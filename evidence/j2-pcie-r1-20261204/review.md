# J2 PCIe RX0 局部恢复独立复核

- 请求模型 `gpt-6.2-astra`
- 推理档 `high`
- 输入提交 `c700251`（`c7002513f9a309f205d86a0962ec16aedf3d2f41`）
- 产物路径 `evidence/j2-pcie-r1-20261204/`
- 日期 2026-12-04（按请求记录）

**复核结论：四项均通过。** 候选板按预期触发一条线宽错误。

知识库 HEAD 与输入提交一致。待复核产物取自指定目录的未跟踪文件。产品仓库 HEAD 为 `1788fa55d97664eec6176f79e6aa9ae866259cd1`。本次使用全新临时目录 `/tmp/j2-pcie-r1-review.boCxN9/`；KiCad 报告的实际运行时间为 2026-12-03 17:23:57 和 17:24:00 UTC。

## 复跑命令

在知识库根目录的 Bash 中依次执行本节和各项核对命令。回填会改写临时工作板，因此在两次 DRC 之前先取回填前的铜区比较结果。

```bash
set -eu
product=/data/home/pcb-carrier/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
evidence="$PWD/evidence/j2-pcie-r1-20261204"
work=$(mktemp -d /tmp/j2-pcie-r1-review.XXXXXX)
cli=${KICAD_CLI:-/tmp/AppDir/usr/bin/kicad-cli}
board=carrier-clean-sheet.kicad_pcb
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
export XDG_STATE_HOME="$work/state" XDG_DATA_HOME="$work/data"
mkdir -p "$XDG_CONFIG_HOME/kicad/10.0"
for table in fp-lib-table sym-lib-table; do
  if [ -f "$HOME/.config/kicad/10.0/$table" ]; then
    cp "$HOME/.config/kicad/10.0/$table" "$XDG_CONFIG_HOME/kicad/10.0/"
  fi
done
(cd "$product" && sha256sum carrier-clean-sheet.kicad_{pcb,pro,dru,sch}) > "$work/before.sha256"
for mode in original candidate; do
  mkdir "$work/$mode"
  cp -r "$product"/carrier-clean-sheet.kicad_{pcb,pro,dru,sch} \
    "$product"/*.pretty "$product"/*.kicad_sym \
    "$product"/{fp-lib-table,sym-lib-table} "$work/$mode/"
done
(cd "$work/candidate" && patch --batch --forward --fuzz=0 -p0 < "$evidence/candidate.patch")
for mode in original candidate; do
  status=0
  python3 "$evidence/check_j2.py" check "$work/$mode/$board" > "$work/$mode-check.json" || status=$?
  printf '%s check exit=%s\n' "$mode" "$status"
done
python3 "$evidence/check_j2.py" compare-zones "$work/original/$board" "$work/candidate/$board" > "$work/zones-before-refill.json"
"$cli" version
for mode in original candidate; do
  (
    cd "$work/$mode"
    status=0
    "$cli" pcb drc --refill-zones --save-board --all-track-errors --severity-all \
      --schematic-parity --exit-code-violations --format json -o "$work/$mode-drc.json" "$board" || status=$?
    printf '%s drc exit=%s\n' "$mode" "$status"
    test "$status" -eq 5
  )
done
python3 "$evidence/check_j2.py" compare-drc "$work/original-drc.json" "$work/candidate-drc.json" > "$work/drc-diff.json"
python3 "$evidence/check_j2.py" compare-zones "$work/original/$board" "$work/candidate/$board" > "$work/zones-after-refill.json"
(cd "$product" && sha256sum carrier-clean-sheet.kicad_{pcb,pro,dru,sch}) > "$work/after.sha256"
```

运行输出节录（按执行顺序）：

```text
patching file carrier-clean-sheet.kicad_pcb
original check exit=0
candidate check exit=1
10.0.8
Found 0 violations
Found 3 unconnected items
Found 0 schematic parity issues
Saved DRC Report to /tmp/j2-pcie-r1-review.boCxN9/original-drc.json
Saved board
original drc exit=5
Found 1 violations
Found 3 unconnected items
Found 0 schematic parity issues
Saved DRC Report to /tmp/j2-pcie-r1-review.boCxN9/candidate-drc.json
Saved board
candidate drc exit=5
```

## 1. RX0 连通性、偏斜与候选线宽 — 通过

两板的 P 腿 J15.133 → J2.43 和 N 腿 J15.131 → J2.41 各为一个无分支连通分量。两板的平面偏斜和计入过孔的几何偏斜均为 1.664115 mm。工程未给出偏斜限值，此项只确认测量值。原始板脚本退出 0；候选板退出 1，唯一违规为 P 腿 In4.Cu 线段宽 0.080 mm，低于板级下限 0.100 mm。两份复跑 JSON 各自与交付文件逐字节一致。

核对命令

```bash
for mode in original candidate; do
  cmp "$work/$mode-check.json" "$evidence/$mode-check.json"
  jq -c '{status, legs: [.legs[] | {net, pads: [.pads[] | (.ref+"."+.pad)], pad_to_pad_connected, graph_components, single_unbranched_path, pad_to_pad_planar_mm, pad_to_pad_with_vias_mm}], planar_skew_abs_mm, with_vias_skew_abs_mm, skew_status, violations}' "$work/$mode-check.json"
done
```

原始板、候选板的复跑字段依次如下。 所有 `cmp` 均退出 0。

```text
{"status":"pass_checked_constraints","legs":[{"net":"/PCIE0_RX0_P","pads":["J15.133","J2.43"],"pad_to_pad_connected":true,"graph_components":1,"single_unbranched_path":true,"pad_to_pad_planar_mm":56.485576,"pad_to_pad_with_vias_mm":58.050576},{"net":"/PCIE0_RX0_N","pads":["J15.131","J2.41"],"pad_to_pad_connected":true,"graph_components":1,"single_unbranched_path":true,"pad_to_pad_planar_mm":58.149691,"pad_to_pad_with_vias_mm":59.714691}],"planar_skew_abs_mm":1.664115,"with_vias_skew_abs_mm":1.664115,"skew_status":"no_confirmed_limit","violations":[]}
{"status":"violation","legs":[{"net":"/PCIE0_RX0_P","pads":["J15.133","J2.43"],"pad_to_pad_connected":true,"graph_components":1,"single_unbranched_path":true,"pad_to_pad_planar_mm":56.485576,"pad_to_pad_with_vias_mm":58.050576},{"net":"/PCIE0_RX0_N","pads":["J15.131","J2.41"],"pad_to_pad_connected":true,"graph_components":1,"single_unbranched_path":true,"pad_to_pad_planar_mm":58.149691,"pad_to_pad_with_vias_mm":59.714691}],"planar_skew_abs_mm":1.664115,"with_vias_skew_abs_mm":1.664115,"skew_status":"no_confirmed_limit","violations":[{"rule":"board_min_track_width","net":"/PCIE0_RX0_P","minimum_mm":0.1,"uuid":"5e84c4a9-fc29-4b40-ae57-84a27308566b","layer":"In4.Cu","start_mm":[55.1658,25.1672],"end_mm":[73.4897,25.1672],"width_mm":0.08}]}
```

## 2. DRC 逐项计数与差异 — 通过

原始板规则错误 0 条，候选板新增 1 条 `track_width/error`，对象 UUID 与第 1 项相同。两板的 3 条 `unconnected_items/error` 逐项保留，涉及 `/PCIE0_RX1_P`、`/PCIE_WAKE` 和 `/PCIE0_PERST`。原理图一致性问题均为 0。两份复跑 DRC 与各自交付报告仅 `date` 不同。分别用交付报告和新报告重算的差异均与 `drc-diff.json` 逐字节一致，核对范围包含每条对象的 UUID、坐标及说明。

核对命令

```bash
for mode in original candidate; do
  cmp <(jq -S 'del(.date)' "$work/$mode-drc.json") <(jq -S 'del(.date)' "$evidence/$mode-drc.json")
  jq -c '{date, violations: [.violations[] | [.type,.severity,.items[0].uuid]], unconnected_items: [.unconnected_items[] | [.severity, (.items[] | .description)]], schematic_parity, ignored_checks}' "$evidence/$mode-drc.json"
done
python3 "$evidence/check_j2.py" compare-drc "$evidence/original-drc.json" "$evidence/candidate-drc.json" > "$work/from-records.json"
cmp "$work/from-records.json" "$evidence/drc-diff.json"
cmp "$work/drc-diff.json" "$evidence/drc-diff.json"
jq -c '(.violations,.unconnected_items,.schematic_parity) | {original_counts,candidate_counts,unchanged:(.unchanged|length),added:(.added|length),removed:(.removed|length)}' "$work/drc-diff.json"
```

前两行取自交付的原始、候选 DRC；后三行依次为复跑差异的规则违规、未连接、原理图一致性计数。 所有 `cmp` 均退出 0。

```text
{"date":"2026-12-03T17:20:13","violations":[],"unconnected_items":[["error","Pad 139 [/PCIE0_RX1_P] of J15 on F.Cu","Pad 31 [/PCIE0_RX1_P] of J2 on B.Cu"],["error","Pad 179 [/PCIE_WAKE] of J15 on F.Cu","Pad 54 [/PCIE_WAKE] of J2 on B.Cu"],["error","Pad 181 [/PCIE0_PERST] of J15 on F.Cu","Pad 50 [/PCIE0_PERST] of J2 on B.Cu"]],"schematic_parity":[],"ignored_checks":[]}
{"date":"2026-12-03T17:20:16","violations":[["track_width","error","5e84c4a9-fc29-4b40-ae57-84a27308566b"]],"unconnected_items":[["error","Pad 139 [/PCIE0_RX1_P] of J15 on F.Cu","Pad 31 [/PCIE0_RX1_P] of J2 on B.Cu"],["error","Pad 179 [/PCIE_WAKE] of J15 on F.Cu","Pad 54 [/PCIE_WAKE] of J2 on B.Cu"],["error","Pad 181 [/PCIE0_PERST] of J15 on F.Cu","Pad 50 [/PCIE0_PERST] of J2 on B.Cu"]],"schematic_parity":[],"ignored_checks":[]}
{"original_counts":[],"candidate_counts":[{"type":"track_width","severity":"error","count":1}],"unchanged":0,"added":1,"removed":0}
{"original_counts":[{"type":"unconnected_items","severity":"error","count":3}],"candidate_counts":[{"type":"unconnected_items","severity":"error","count":3}],"unchanged":3,"added":0,"removed":0}
{"original_counts":[],"candidate_counts":[],"unchanged":0,"added":0,"removed":0}
```

## 3. 回填前后的铜区与 keepout — 通过

分别在回填前、回填后横向比较原始板与候选板。两次比较均为每板 3 个铜区、0 个 keepout，铜区新增、删除、定义变化及填充缓存差异均为 0。两份复跑 JSON 各自与交付文件逐字节一致。

核对命令

```bash
for phase in before after; do
  file="zones-$phase-refill.json"
  cmp "$work/$file" "$evidence/$file"
  jq -c . "$work/$file"
done
```

第一行为回填前，第二行为回填后。 所有 `cmp` 均退出 0。

```text
{"original":{"zones":3,"keepouts":0},"candidate":{"zones":3,"keepouts":0},"added":[],"removed":[],"changed_definitions":[],"changed_cached_fill":[],"zone_ids":["board:47e27957-9bff-41df-9cf9-aa6b817daf5c","board:507b2080-d31b-49a3-8e0e-9dd5e25e31bf","board:e7690101-cd63-46b2-a3ac-6b1900c89b42"]}
{"original":{"zones":3,"keepouts":0},"candidate":{"zones":3,"keepouts":0},"added":[],"removed":[],"changed_definitions":[],"changed_cached_fill":[],"zone_ids":["board:47e27957-9bff-41df-9cf9-aa6b817daf5c","board:507b2080-d31b-49a3-8e0e-9dd5e25e31bf","board:e7690101-cd63-46b2-a3ac-6b1900c89b42"]}
```

## 4. 产品原件 SHA-256 — 通过

从产品目录读取 PCB、工程、规则、原理图，在复制工作板前和完成回填检查后各计算一次 SHA-256。两次清单逐字节一致，四个哈希逐项匹配 README 的产品原件记录。

核对命令

```bash
sed -nE 's/^\| [^|]*`(carrier-clean-sheet\.kicad_[a-z]+)` \| `([0-9a-f]{64})` \|$/\2  \1/p' "$evidence/README.md" > "$work/recorded.sha256"
test "$(wc -l < "$work/recorded.sha256")" -eq 4
cmp "$work/before.sha256" "$work/after.sha256"
cmp "$work/after.sha256" "$work/recorded.sha256"
cat "$work/after.sha256"
(cd "$product" && sha256sum -c "$work/recorded.sha256")
```

以下为复跑后产品原件的完整哈希和按 README 清单再次校验的输出。 所有 `cmp` 均退出 0。

```text
5925439af7175d7157183853117303d93822262ad0d08a1a7650ca57b48f99e5  carrier-clean-sheet.kicad_pcb
e9fe57789e3ab3d1ce3042313831c6f9d96e8ba8cb78830aed9708d23739cc27  carrier-clean-sheet.kicad_pro
5061562735afd0a9ce2af5549a5b8ddddb3527fa7794387292a06868380ca6d1  carrier-clean-sheet.kicad_dru
6b3b00401a3e465210227e67310d4dd3889c950a1b3f88487ca7dcc6a2c14651  carrier-clean-sheet.kicad_sch
carrier-clean-sheet.kicad_pcb: OK
carrier-clean-sheet.kicad_pro: OK
carrier-clean-sheet.kicad_dru: OK
carrier-clean-sheet.kicad_sch: OK
```
