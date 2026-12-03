#!/usr/bin/env bash
set -euo pipefail

evidence_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd -- "$evidence_dir/../.." && pwd)
product_repo=${PRODUCT_REPO:-/data/home/pcb-carrier}
product="$product_repo/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS"
reference="$product_repo/evidence/step3-baseline-adoption-20261203/reference_screen.py"
check="$repo/evidence/j2-pcie-r1-20261204/check_j2.py"
cli=${KICAD_CLI:-/tmp/AppDir/usr/bin/kicad-cli}
kicad_python=${KICAD_PYTHON:-/tmp/AppDir/bin/python3.11}
work=$(mktemp -d /tmp/rx0-tuning-r3-20261204.XXXXXX)
reports="$work/reports"
board=carrier-clean-sheet.kicad_pcb
printf 'Work directory: %s\n' "$work"

mkdir -p "$reports" "$work"/{before,after,patch,config/kicad/10.0}
git -C "$repo" show edff869:evidence/j2-pcie-r1-20261204/check_j2.py | cmp "$check" -
printf '%s  %s\n' 7cf4790e6bc73ebcfa763aebb876ac2a4da1644bfd91eb63ed8ca629a05a5aeb "$reference" \
  | sha256sum --check --status

source_hashes() {
  (cd "$product" && sha256sum carrier-clean-sheet.kicad_{pcb,pro,dru,sch})
}

source_hashes > "$reports/product-input-sha256.txt"
cp "$product/$board" "$work/before/$board"
for stage in before after; do
  cp -r "$product"/carrier-clean-sheet.kicad_{pro,dru,sch} \
    "$product"/*.pretty "$product"/*.kicad_sym "$product"/{fp-lib-table,sym-lib-table} "$work/$stage/"
done

for table in fp-lib-table sym-lib-table; do
  path="${XDG_CONFIG_HOME:-$HOME/.config}/kicad/10.0/$table"
  if [[ -f "$path" ]]; then
    cp "$path" "$work/config/kicad/10.0/"
  fi
done
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
export XDG_STATE_HOME="$work/state" XDG_DATA_HOME="$work/data"

python3 "$evidence_dir/tune_rx0.py" "$work/before/$board" "$work/after/$board" > "$reports/geometry.json"
cp "$work/before/$board" "$work/patch/$board"
(cd "$work/patch" && patch --batch --forward --fuzz=0 -p0 < "$evidence_dir/candidate.patch")
cmp "$work/patch/$board" "$work/after/$board"

(cd "$work" && sha256sum "before/$board" "after/$board") > "$reports/boards-before-refill-sha256.txt"
python3 "$check" compare-zones "$work/before/$board" "$work/after/$board" > "$reports/zones-before-refill.json"
"$cli" pcb drc --help > "$reports/drc-help.txt"
rg --quiet -- '--refill-zones' "$reports/drc-help.txt"
printf 'KiCad CLI %s\n' "$("$cli" version)" > "$reports/exit-status.txt"

expect_exit() {
  local label=$1 expected=$2 actual=0
  shift 2
  "$@" || actual=$?
  printf '%s %d\n' "$label" "$actual" >> "$reports/exit-status.txt"
  if [[ "$actual" != "$expected" ]]; then
    printf '%s returned %d, expected %d\n' "$label" "$actual" "$expected" >&2
    return 1
  fi
}

for stage in before after; do
  check_exit=0
  if [[ "$stage" == before ]]; then
    check_exit=1
  fi
  (
    cd "$work/$stage"
    expect_exit "$stage-drc" 5 "$cli" pcb drc --refill-zones --save-board --all-track-errors \
      --severity-all --schematic-parity --exit-code-violations --format json \
      -o "$reports/$stage-drc.json" "$board" > "$reports/$stage-drc.log" 2>&1
    expect_exit "$stage-check" "$check_exit" python3 "$check" check "$board" > "$reports/$stage-check.json"
    expect_exit "$stage-reference-screen" 1 "$kicad_python" -B "$reference" "$board" \
      > "$reports/$stage-reference-screen.json"
  )
done

python3 "$check" compare-zones "$work/before/$board" "$work/after/$board" > "$reports/zones-after-refill.json"
python3 "$check" compare-drc "$reports/before-drc.json" "$reports/after-drc.json" > "$reports/drc-diff.json"
jq -e '
  [.violations, .unconnected_items, .schematic_parity] |
  all(.added == [] and .removed == [])
' "$reports/drc-diff.json" > /dev/null
jq -es '
  all(.original == .candidate and .changed_cached_fill == [])
' "$reports/zones-before-refill.json" "$reports/zones-after-refill.json" > /dev/null
jq -es '
  def connectivity: .legs | map_values({
    pads, expected_pad_mapping, pad_to_pad_connected, graph_components,
    single_unbranched_path, vias, widths_mm
  });
  (.[0] | connectivity) == (.[1] | connectivity) and
  .[0].min_opposite_track_edge_gap_by_layer == .[1].min_opposite_track_edge_gap_by_layer
' "$reports/before-check.json" "$reports/after-check.json" > /dev/null
expect_exit reference-diff 0 "$kicad_python" -B "$evidence_dir/compare_reference.py" \
  "$work/before/$board" "$work/after/$board" \
  "$reports/before-reference-screen.json" "$reports/after-reference-screen.json" > "$reports/reference-diff.json"

jq -s '
  def measurement: {
    planar_skew_abs_mm, with_vias_skew_abs_mm, status, skew_status, violations,
    legs: (.legs | map_values({
      pad_to_pad_planar_mm, pad_to_pad_via_mm, pad_to_pad_with_vias_mm
    }))
  };
  .[0].constraints.rx0_skew_or_matched_length_limit_mm as $limit |
  {limit_mm: $limit, margin_below_limit_mm: (($limit - .[1].planar_skew_abs_mm) * 1e6 | round / 1e6),
    before: (.[0] | measurement), after: (.[1] | measurement)}
' "$reports/before-check.json" "$reports/after-check.json" > "$reports/skew.json"

(cd "$work" && sha256sum "before/$board" "after/$board") > "$reports/boards-after-refill-sha256.txt"
source_hashes > "$reports/product-output-sha256.txt"
cmp "$reports/product-input-sha256.txt" "$reports/product-output-sha256.txt"
printf 'Reports: %s\n' "$reports"
