#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1

evidence=$(cd "$(dirname "$0")" && pwd)
round2=$(realpath "$evidence/../product-signoff-r2-20261204")
carrier=${CARRIER_REPO:-/data/home/pcb-carrier}
source_project="$carrier/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS"
cli=${KICAD_CLI:-/tmp/AppDir/bin/kicad-cli}
pcb_python=${KICAD_PYTHON:-/tmp/AppDir/bin/python3.11}
export KICAD10_SYMBOL_DIR="${KICAD_DATA_DIR:-/tmp/AppDir/share/kicad}/symbols"

work=$(mktemp -d /tmp/erc135-r3-replay-XXXXXXXX)
reports="$work/reports"
printf 'outputs=%s\n' "$reports"
project=carrier-clean-sheet
checker_path=evidence/step3-baseline-adoption-20261203/reference_screen.py
checker="$work/reference_screen.py"
test "$("$cli" version)" = 10.0.8
printf 'KiCad=%s\n' "$("$cli" version)"
git -C "$carrier" show "1788fa55d97664eec6176f79e6aa9ae866259cd1:$checker_path" > "$checker"
sha256sum "$checker"
mkdir -p "$work"/{before,after,probe} "$reports"/{before,after,probe}

check_status() (
    expected=$1
    shift
    set +e
    "$@"
    status=$?
    set -e
    printf 'exit=%s\n' "$status"
    test "$status" -eq "$expected"
)

project_hashes() (
    cd "$1"
    find . -type f -print0 | sort -z | xargs -0 sha256sum
)

project_hashes "$source_project" > "$reports/product-input-sha256.txt"
cmp "$round2/baseline/product-input-sha256.txt" "$reports/product-input-sha256.txt"
cp -a "$source_project/." "$work/before/"
(
    cd "$work/before"
    patch --batch --fuzz=0 -p1 < "$round2/patches/snapshot-candidate.patch"
    sha256sum -c "$round2/candidate/project-sha256.txt"
)
cp -a "$work/before/." "$work/after/"
(
    cd "$work/after"
    patch --batch --fuzz=0 -p1 < "$evidence/patches/round3.patch"
)
project_hashes "$work/before" > "$reports/before/project-sha256.txt"
project_hashes "$work/after" > "$reports/after/project-sha256.txt"
diff -u "$reports/before/project-sha256.txt" "$reports/after/project-sha256.txt" > "$reports/patch-scope.diff" || test "$?" = 1
test "$(diff --brief --recursive "$work/before" "$work/after" || test "$?" = 1)" = \
    "Files $work/before/$project.kicad_sch and $work/after/$project.kicad_sch differ"

for phase in before after; do
    (
        cd "$work/$phase"
        stage="$reports/$phase"
        check_status 5 "$cli" sch erc --severity-all --exit-code-violations --format json \
            -o "$stage/erc.json" "$project.kicad_sch" > "$stage/erc.log" 2>&1
        "$cli" sch export netlist --format kicadxml -o "$work/$phase.xml" "$project.kicad_sch"
        check_status 0 "$cli" pcb drc --refill-zones --save-board --schematic-parity --severity-all \
            --exit-code-violations --format json -o "$stage/drc.json" "$project.kicad_pcb" > "$stage/drc.log" 2>&1
        check_status 1 "$pcb_python" "$checker" "$project.kicad_pcb" > "$stage/reference-screen.log" 2>&1
        sed '/^exit=/d' "$stage/reference-screen.log" > "$stage/reference-screen.json"
        "$pcb_python" "$evidence/reference_gaps.py" "$project.kicad_pcb" "$stage/reference-screen.json" "$stage"
    )
done
cmp "$round2/candidate/reference-screen.json" "$reports/before/reference-screen.json"
for filename in reference-screen.json reference-segments.json reference-gaps.csv; do
    cmp "$reports/before/$filename" "$reports/after/$filename"
done
python3 "$evidence/verify_erc.py" "$round2" "$reports" "$work"

# Refill after deleting one track in a disposable diagnostic copy.
cp -a "$work/before/." "$work/probe/"
(
    cd "$work/probe"
    "$pcb_python" "$evidence/reference_probe.py" remove "$project.kicad_pcb"
    check_status 5 "$cli" pcb drc --refill-zones --save-board --schematic-parity --severity-all \
        --exit-code-violations --format json -o "$reports/probe/drc.json" "$project.kicad_pcb" > "$reports/probe/drc.log" 2>&1
    "$pcb_python" "$evidence/reference_probe.py" compare "$work/before/$project.kicad_pcb" "$project.kicad_pcb" \
        > "$reports/probe/segment-coverage.json"
)
project_hashes "$source_project" > "$reports/product-output-sha256.txt"
cmp "$reports/product-input-sha256.txt" "$reports/product-output-sha256.txt"
printf 'Candidate baseline, dispositions, DRC, reference-screen location and product read-only checks verified.\n'
