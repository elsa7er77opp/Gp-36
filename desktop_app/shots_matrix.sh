#!/bin/bash
# Phase 6 screenshot matrix (design pass). Usage: bash shots_matrix.sh OUTDIR
OUT=${1:-screens/before}
mkdir -p "$OUT"
for th in dark light; do
  for sz in 1366x768 1920x1080 1280x720; do
    timeout 240 .venv/Scripts/python.exe -m gp36station --demo --multi --theme $th --size $sz --screens "$OUT" --screen-tag ${th}_${sz} > "$OUT/_log_${th}_${sz}.txt" 2>&1
    echo "$th $sz rc=$?"
  done
  timeout 120 .venv/Scripts/python.exe -m gp36station --no-worker --multi --theme $th --size 1366x768 --screens "$OUT" --screen-tag ${th}_empty > "$OUT/_log_${th}_empty.txt" 2>&1
  echo "$th empty rc=$?"
done
