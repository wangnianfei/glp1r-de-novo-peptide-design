#!/usr/bin/env bash
# 16_wait_and_analyze.sh — wait for MD batch, then run MM/GBSA analysis
L=/home/wangn/glp1r_project/output/15_md_gb.log
for i in $(seq 1 720); do
  if grep -q "ALL DONE" "$L" 2>/dev/null; then
    echo "[$(date '+%F %T')] MD batch finished, starting analysis" >> /home/wangn/glp1r_project/output/16_mmgbsa.log
    bash /home/wangn/glp1r_project/scripts/16_mmgbsa.sh
    exit 0
  fi
  sleep 120
done
echo "[$(date '+%F %T')] TIMEOUT waiting for MD batch" >> /home/wangn/glp1r_project/output/16_mmgbsa.log
