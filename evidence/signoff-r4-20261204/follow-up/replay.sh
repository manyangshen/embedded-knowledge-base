#!/usr/bin/env bash
set -euo pipefail

evidence=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
round4=$(dirname -- "$evidence")
rx0_checker="$round4/../j2-pcie-r1-20261204/check_j2.py"
product=${PRODUCT_REPO:-/data/home/pcb-carrier}
product_head=1788fa55d97664eec6176f79e6aa9ae866259cd1
project_path=product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
name=carrier-clean-sheet
cli=${KICAD_CLI:-/tmp/AppDir/bin/kicad-cli}
pcb_python=${KICAD_PYTHON:-/tmp/AppDir/bin/python3.11}
kicad_data=${KICAD_DATA_DIR:-/tmp/AppDir/share/kicad}

export TMPDIR=/data/home/tmp-work LC_ALL=C PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d "$TMPDIR/r4-follow-up-replay.XXXXXXXX")
printf 'Work directory is %s\n' "$work"
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
export XDG_STATE_HOME="$work/state" XDG_DATA_HOME="$work/data"
export KICAD10_SYMBOL_DIR="$kicad_data/symbols" KICAD10_FOOTPRINT_DIR="$kicad_data/footprints"
export KICAD10_TEMPLATE_DIR="$kicad_data/template"
test "$("$cli" version)" = 10.0.8
mkdir -p "$XDG_CONFIG_HOME/kicad/10.0"
for kind in sym fp; do
    printf '(%s_lib_table\n (version 7)\n (lib (name "KiCad") (type "Table") (uri "${KICAD10_TEMPLATE_DIR}/%s-lib-table") (options "") (descr "KiCad Default Libraries"))\n)\n' \
        "$kind" "$kind" > "$XDG_CONFIG_HOME/kicad/10.0/$kind-lib-table"
done

legacy="$work/reference_screen_legacy.py"
git -C "$product" show "$product_head:evidence/step3-baseline-adoption-20261203/reference_screen.py" > "$legacy"
printf '%s  %s\n' 7cf4790e6bc73ebcfa763aebb876ac2a4da1644bfd91eb63ed8ca629a05a5aeb "$legacy" | sha256sum --quiet -c -

prepare() (
    local label=$1 patch=$2 stage="$work/$1/project"
    mkdir -p "$stage" "$work/$label/report"
    git -C "$product" archive "$product_head" "$project_path" | tar -xf - -C "$stage"
    cd "$stage/$project_path"
    sha256sum --quiet -c "$round4/product-tracked-sha256.txt"
    cd "$stage"
    git apply --check "$patch"
    git apply "$patch"
    cd "$stage/$project_path"
    sha256sum --quiet -c "$evidence/$label/project-sha256.txt"
)

status() {
    local label=$1 expected=$2 actual=0
    shift 2
    "$@" || actual=$?
    printf '%s %d\n' "$label" "$actual" >> "$report/exit-status.txt"
    test "$actual" -eq "$expected"
}

run_checks() (
    local label=$1 report="$work/$1/report"
    cd "$work/$label/project/$project_path"
    status erc 5 "$cli" sch erc --severity-all --exit-code-violations --format json \
        -o "$report/erc.json" "$name.kicad_sch" > "$report/erc.log" 2>&1
    "$cli" sch export netlist --format kicadxml -o "$report/schematic.xml" "$name.kicad_sch"
    status drc 0 "$cli" pcb drc --refill-zones --save-board --all-track-errors \
        --schematic-parity --severity-all --exit-code-violations --format json \
        -o "$report/drc.json" "$name.kicad_pcb" > "$report/drc.log" 2>&1
    status reference-screen 1 "$pcb_python" -B "$evidence/reference_screen.py" "$name.kicad_pcb" \
        > "$report/reference-screen.json"
    status reference-screen-legacy 1 "$pcb_python" -B "$legacy" "$name.kicad_pcb" \
        > "$report/reference-screen-legacy.json"
    python3 -B "$rx0_checker" check "$name.kicad_pcb" > "$report/rx0-check.json"
    for file in erc drc; do
        cmp <(jq 'del(.date)' "$report/$file.json") <(jq 'del(.date)' "$evidence/$label/$file.json")
    done
    for file in exit-status.txt reference-screen.json reference-screen-legacy.json rx0-check.json; do
        cmp "$report/$file" "$evidence/$label/$file"
    done
)

prepare before "$round4/candidate.patch"
prepare after "$evidence/candidate.patch"
run_checks before
run_checks after
python3 -B "$evidence/verify_decisions.py" "$round4/erc-decisions.csv" "$work/before/report/erc.json" \
    "$work/after/report/erc.json" "$work/before/report/schematic.xml" "$work/after/report/schematic.xml" \
    "$work/after/report/erc-decisions.csv" > "$work/after/report/erc-reconciliation.json"
"$pcb_python" -B "$evidence/audit_geometry.py" "$work/before/project/$project_path/$name.kicad_pcb" \
    "$work/after/project/$project_path/$name.kicad_pcb" "$work/after/report/reference-screen.json" \
    > "$work/after/report/geometry-audit.json" 2> "$work/after/report/geometry-audit.log"
for file in erc-decisions.csv erc-reconciliation.json; do
    cmp "$work/after/report/$file" "$evidence/$file"
done
cmp "$work/after/report/geometry-audit.json" "$evidence/after/geometry-audit.json"
printf 'Reproduced 90 ERC errors, 339 considered uncovered samples, zero DRC findings and RX0 skew 0 mm.\n'
