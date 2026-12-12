#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

# Use two existing changes for the two roles in the paper example.
firmware_commit=cb5053b5c358a618e54f572c4eee2dd5a1fcb4de
board_commit=f6a3c6ec1925fd2e09bd197034aea384508dd5e5
firmware_path=projects/sensor-node-benchmark/src/main.c
board_path=examples/pcb-reference-lab/moved-void.kicad_pro

PS4='+ '
set -x
git --no-pager show --stat --no-notes --format='%H %s' "$firmware_commit"
git --no-pager show --stat --no-notes --format='%H %s' "$board_commit"

firmware_paths=$(git diff-tree --no-commit-id --name-only -r "$firmware_commit" -- "$firmware_path" "$board_path")
board_paths=$(git diff-tree --no-commit-id --name-only -r "$board_commit" -- "$firmware_path" "$board_path")
test "$firmware_paths" = "$firmware_path"
test "$board_paths" = "$board_path"
