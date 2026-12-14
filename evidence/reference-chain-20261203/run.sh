#!/bin/bash
set -u
cd "$(dirname "$0")/../.." || exit 1
D=evidence/reference-chain-20261203
RULE=examples/pcb-reference-lab/rule.json

check_case() {
  local label=$1 expected_rc=$2 expected_output=$3
  shift 3
  local output actual_rc=0
  output=$("$@" 2>&1) || actual_rc=$?
  printf '\n%s\n%s\nexit=%s\n' "$label" "$output" "$actual_rc" || return 1
  if [[ $actual_rc -ne $expected_rc || $output != *"$expected_output"* ]]; then
    printf '%s: expected exit=%s and output containing [%s]; got exit=%s (see %s/results.txt)\n' \
      "$label" "$expected_rc" "$expected_output" "$actual_rc" "$D" >&2
    return 1
  fi
}

status=0
{
  /tmp/AppDir/bin/kicad-cli version 2>&1 || status=1
  for name in split30 split24 complete gap branch; do
    check_case "$name before" 2 '被测网络必须是单段直线' \
      /tmp/AppDir/bin/python3.11 "$D/check-before.py" "$D/$name.kicad_pcb" --rule "$RULE" || status=1
    case "$name" in
      split30|split24)
        expected_rc=1
        expected_output='缺铜 1.400 mm²，缺铜范围 x=35.000…39.000 mm'
        ;;
      complete)
        expected_rc=0
        expected_output='缺铜面积 0 mm²'
        ;;
      gap)
        expected_rc=2
        expected_output='线段必须无重叠且首尾相接'
        ;;
      branch)
        expected_rc=2
        expected_output='仅支持同层、等宽、共线的水平直线段'
        ;;
    esac
    check_case "$name after" "$expected_rc" "$expected_output" \
      /tmp/AppDir/bin/python3.11 examples/pcb-reference-lab/check_reference.py \
      "$D/$name.kicad_pcb" --rule "$RULE" || status=1
  done
  check_case 'gap DRC' 5 $'Found 2 violations\nFound 1 unconnected items' \
    /tmp/AppDir/bin/kicad-cli pcb drc --refill-zones --severity-all --exit-code-violations \
    --format json -o "$D/gap-drc.json" "$D/gap.kicad_pcb" || status=1
  exit "$status"
} > "$D/results.txt"
