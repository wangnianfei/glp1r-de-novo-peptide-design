#!/usr/bin/env bash
# 16_mmgbsa.sh — MM/GBSA + interface metrics for every finished replica (OpenMM-only, 9 contexts)
set -u
PY=/home/wangn/miniconda3/envs/md/bin/python
S=/home/wangn/glp1r_project/scripts
MD=/home/wangn/glp1r_project/md2
LOG=/home/wangn/glp1r_project/output/16_mmgbsa.log
: > "$LOG"
for name in WT172 F16W F16Y; do
  for rep in 1 2 3; do
    tag="${name}_r${rep}"
    if [ ! -f "$MD/$name/${tag}.dcd" ]; then
      echo "[$(date +%T)] skip $tag (no dcd)" >> "$LOG"; continue
    fi
    echo "[$(date +%T)] ==== $tag ====" >> "$LOG"
    $PY "$S/mmgbsa.py" "$MD/$name" "$tag" 5 8 2 >> "$LOG" 2>&1
    echo "[$(date +%T)] ---- $tag done ----" >> "$LOG"
  done
done
$PY "$S/mmgbsa_summary.py" >> "$LOG" 2>&1
echo "[$(date +%T)] ANALYSIS DONE" >> "$LOG"
