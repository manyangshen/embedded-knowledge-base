#!/bin/bash
set -u
cd "$(dirname "$0")/../.."
D=evidence/reference-chain-20261203
RULE=examples/pcb-reference-lab/rule.json
{
/tmp/AppDir/bin/kicad-cli version
for name in split30 split24 complete gap branch; do
  for version in before after; do
    if [ "$version" = before ]; then script="$D/check-before.py"; else script=examples/pcb-reference-lab/check_reference.py; fi
    printf '\n%s %s\n' "$name" "$version"
    /tmp/AppDir/bin/python3.11 "$script" "$D/$name.kicad_pcb" --rule "$RULE" 2>&1
    printf 'exit=%s\n' "$?"
  done
done
printf '\ngap DRC\n'
/tmp/AppDir/bin/kicad-cli pcb drc --refill-zones --severity-all --exit-code-violations --format json -o "$D/gap-drc.json" "$D/gap.kicad_pcb" 2>&1
printf 'exit=%s\n' "$?"
} > "$D/results.txt"
