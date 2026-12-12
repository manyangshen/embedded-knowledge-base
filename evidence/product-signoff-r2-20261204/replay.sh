#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

evidence=$(cd "$(dirname "$0")" && pwd)
carrier=${CARRIER_REPO:-/data/home/pcb-carrier}
project=product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
cli=${KICAD_CLI:-/tmp/AppDir/bin/kicad-cli}
kicad_data=${KICAD_DATA_DIR:-/tmp/AppDir/share/kicad}
historical=841665cbe828d65170a292936bc4fc4c217b80a8
work=$(mktemp -d /tmp/product-signoff-r2-replay-XXXXXXXX)
printf 'outputs=%s\n' "$work"
test "$("$cli" version)" = 10.0.8
mkdir -p "$work"/{base,candidate,history,baseline-reports,candidate-reports,mechanical}

check() (
    set +e
    "$@"
    status=$?
    set -e
    printf 'exit=%s\n' "$status"
    test "$status" = 0 || test "$status" = 5
)

export KICAD10_SYMBOL_DIR="$kicad_data/symbols"
current_drc() (
    cd "$1"
    check "$cli" pcb drc --refill-zones --schematic-parity --severity-all \
        --exit-code-violations --format json -o "$2/drc.json" carrier-clean-sheet.kicad_pcb > "$2/drc.log" 2>&1
)
current_erc() (
    cd "$1"
    check "$cli" sch erc --severity-all --exit-code-violations \
        --format json -o "$2/erc.json" carrier-clean-sheet.kicad_sch > "$2/erc.log" 2>&1
)

cp -a "$carrier/$project/." "$work/base/"
(cd "$work/base" && sha256sum -c "$evidence/baseline/product-input-sha256.txt")
cp -a "$work/base/." "$work/candidate/"
current_drc "$work/base" "$work/baseline-reports"
current_erc "$work/base" "$work/baseline-reports"
(
    cd "$work/candidate"
    patch --batch --fuzz=0 -p1 < "$evidence/patches/snapshot-candidate.patch"
    sha256sum -c "$evidence/candidate/project-sha256.txt"
)
current_drc "$work/candidate" "$work/candidate-reports"
current_erc "$work/candidate" "$work/candidate-reports"
python3 "$evidence/erc_inventory.py" inventory "$work/baseline-reports/erc.json" \
    "$work/candidate-reports/erc.json" "$work/candidate-reports"
cmp "$evidence/erc-items.csv" "$work/candidate-reports/erc-items.csv"
cmp "$evidence/erc-groups.json" "$work/candidate-reports/erc-groups.json"

git -C "$carrier" archive "$historical" "$project" | tar -x -C "$work/history" --strip-components=3
for profile in with without bad-symbol-dir; do
    table=$profile
    symbols="$kicad_data/symbols"
    if [[ "$profile" == bad-symbol-dir ]]; then
        table=with
        symbols="$work/missing-symbol-dir"
    fi
    config="$work/config-$profile"
    for dir in "$config" "$config/10.0" "$config/kicad/10.0"; do
        mkdir -p "$dir"
        cp "$evidence/mechanical/control-$table-sym-lib-table" "$dir/sym-lib-table"
    done
    (
        cd "$work/history"
        check env -u KICAD_SYMBOL_DIR -u KICAD10_TEMPLATE_DIR XDG_CONFIG_HOME="$config" \
            KICAD_CONFIG_HOME="$config" KICAD10_SYMBOL_DIR="$symbols" "$cli" sch erc \
            --severity-all --exit-code-violations --format json \
            -o "$work/mechanical/$profile-erc.json" carrier-clean-sheet.kicad_sch
    ) > "$work/mechanical/$profile.log" 2>&1
done

python3 - "$evidence" "$work" <<'PY'
import json
from pathlib import Path
import sys

archive, replay = map(Path, sys.argv[1:])

def report(path):
    data = json.loads(path.read_text())
    data.pop("date")
    return data

for phase in ("baseline", "candidate"):
    for check in ("erc", "drc"):
        name = f"{check}.json"
        assert report(archive / phase / name) == report(replay / f"{phase}-reports" / name), (phase, check)
for case in ("with", "without"):
    name = f"{case}-erc.json"
    assert report(archive / "mechanical" / name) == report(replay / "mechanical" / name), case

bad = report(replay / "mechanical/bad-symbol-dir-erc.json")
items = [v for s in bad["sheets"] for v in s["violations"] if "Mechanical" in v["description"]]
assert len(items) == 4 and all("was not found at" in v["description"] for v in items)
print("baseline, candidate and Mechanical report checks passed")
PY
(cd "$carrier/$project" && sha256sum -c "$evidence/baseline/product-input-sha256.txt")
