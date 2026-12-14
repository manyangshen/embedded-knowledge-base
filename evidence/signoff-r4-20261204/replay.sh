#!/usr/bin/env bash
set -euo pipefail

evidence=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
round2="$evidence/../product-signoff-r2-20261204"
round3="$evidence/../erc135-r3-20261204"
rx0="$evidence/../rx0-tuning-r3-20261204"
rx0_checker="$evidence/../j2-pcie-r1-20261204"
product_repo=${PRODUCT_REPO:-/data/home/pcb-carrier}
product_path=product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
product_head=1788fa55d97664eec6176f79e6aa9ae866259cd1
cli=${KICAD_CLI:-/tmp/AppDir/bin/kicad-cli}
pcb_python=${KICAD_PYTHON:-/tmp/AppDir/bin/python3.11}
kicad_data=${KICAD_DATA_DIR:-/tmp/AppDir/share/kicad}
export TMPDIR=/data/home/tmp-work LC_ALL=C PYTHONDONTWRITEBYTECODE=1
export KICAD10_SYMBOL_DIR="$kicad_data/symbols"
export KICAD10_FOOTPRINT_DIR="$kicad_data/footprints"
export KICAD10_TEMPLATE_DIR="$kicad_data/template"
test "$("$cli" version)" = 10.0.8

work=$(mktemp -d "$TMPDIR/r4-candidate-replay.XXXXXXXX")
printf 'Work directory is %s\n' "$work"
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
export XDG_STATE_HOME="$work/state" XDG_DATA_HOME="$work/data"
mkdir -p "$XDG_CONFIG_HOME/kicad/10.0" "$work"/{baseline,applied,before,after}
for kind in sym fp; do
    printf '(%s_lib_table\n (version 7)\n (lib (name "KiCad") (type "Table") (uri "${KICAD10_TEMPLATE_DIR}/%s-lib-table") (options "") (descr "KiCad Default Libraries"))\n)\n' \
        "$kind" "$kind" > "$XDG_CONFIG_HOME/kicad/10.0/$kind-lib-table"
done
git -C "$product_repo" archive "$product_head" "$product_path" | tar -xf - -C "$work/applied"
applicable="$work/applied/$product_path"
(cd "$applicable" && sha256sum --quiet -c "$evidence/product-tracked-sha256.txt")
cp -a "$applicable/." "$work/baseline/"
(
    cd "$work/baseline"
    patch --batch --forward --fuzz=0 -p1 < "$round2/patches/snapshot-candidate.patch"
    patch --batch --forward --fuzz=0 -p1 < "$round3/patches/round3.patch"
    patch --batch --forward --fuzz=0 -p0 < "$rx0/candidate.patch"
)
(cd "$work/applied" && git apply --check "$evidence/candidate.patch" && git apply "$evidence/candidate.patch")
(cd "$applicable" && sha256sum --quiet -c "$evidence/after/project-sha256.txt")

checker="$work/reference_screen.py"
git -C "$product_repo" show "$product_head:evidence/step3-baseline-adoption-20261203/reference_screen.py" > "$checker"
printf '%s  %s\n' 7cf4790e6bc73ebcfa763aebb876ac2a4da1644bfd91eb63ed8ca629a05a5aeb "$checker" | sha256sum -c -

expect_status() {
    local label=$1 expected=$2 actual=0
    shift 2
    "$@" || actual=$?
    printf '%s %d\n' "$label" "$actual" | tee -a "$report/exit-status.txt"
    test "$actual" -eq "$expected"
}

run_checks() (
    local stage=$1 project=$2 xml=$3 report="$work/$1"
    cd "$project"
    expect_status erc 5 "$cli" sch erc --severity-all --exit-code-violations --format json \
        -o "$report/erc.json" carrier-clean-sheet.kicad_sch > "$report/erc.log" 2>&1
    "$cli" sch export netlist --format kicadxml -o "$xml" carrier-clean-sheet.kicad_sch
    expect_status drc 0 "$cli" pcb drc --refill-zones --save-board --all-track-errors \
        --schematic-parity --severity-all --exit-code-violations --format json \
        -o "$report/drc.json" carrier-clean-sheet.kicad_pcb > "$report/drc.log" 2>&1
    expect_status reference-screen 1 "$pcb_python" -B "$checker" carrier-clean-sheet.kicad_pcb \
        > "$report/reference-screen.log" 2>&1
    sed '/^reference-screen 1$/d' "$report/reference-screen.log" > "$report/reference-screen.json"
    "$pcb_python" -B "$evidence/analyze-reference.py" carrier-clean-sheet.kicad_pcb \
        "$report/reference-screen.json" "$report/reference-analysis.json"
    python3 -B "$rx0_checker/check_j2.py" check carrier-clean-sheet.kicad_pcb > "$report/rx0-check.json"
    cmp "$report/exit-status.txt" "$evidence/$stage/exit-status.txt"
    for name in erc drc; do
        cmp <(jq 'del(.date)' "$report/$name.json") <(jq 'del(.date)' "$evidence/$stage/$name.json")
    done
    for name in reference-screen reference-analysis rx0-check; do
        cmp "$report/$name.json" "$evidence/$stage/$name.json"
    done
)

run_checks before "$work/baseline" "$work/baseline.xml"
run_checks after "$applicable" "$work/final.xml"
python3 -B "$evidence/verify-decisions.py" "$round3/erc-items.csv" "$round3/after/erc.json" "$work"
cmp "$work/erc-decisions.csv" "$evidence/erc-decisions.csv"
cmp "$work/erc-reconciliation.json" "$evidence/erc-reconciliation.json"
python3 -B "$evidence/audit-pcie.py" "$rx0_checker" "$work/baseline/carrier-clean-sheet.kicad_pcb" \
    "$applicable/carrier-clean-sheet.kicad_pcb" "$work/baseline.xml" "$work/final.xml" > "$work/pcie-route-audit.json"
cmp "$work/pcie-route-audit.json" "$evidence/pcie-route-audit.json"
printf 'Reproduced the candidate reports and remaining signoff blockers.\n'
