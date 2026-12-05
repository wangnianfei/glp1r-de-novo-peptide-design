#!/usr/bin/env bash
# 15_md_gb.sh — implicit-solvent (GB-Neck2) MD, 3 systems x 3 replicas
set -u
PY=/home/wangn/miniconda3/envs/md/bin/python
MD=/home/wangn/glp1r_project/scripts/md_gb.py
OUT=/home/wangn/glp1r_project/md2
LOG=/home/wangn/glp1r_project/output/15_md_gb.log
NS=20

D=/home/wangn/glp1r_project/output
declare -A PDB
PDB[WT172]="$D/10_msa_recheck/results/design_172_3_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb"
PDB[F16W]="$D/12_opt_mpnn/confirm/results/confirm_F16W_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb"
PDB[F16Y]="$D/12_opt_mpnn/confirm/results/confirm_F16Y_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb"

mkdir -p "$OUT"
echo "[$(date '+%F %T')] start 3 systems x 3 replicas x ${NS} ns" >> "$LOG"
for rep in 1 2 3; do
  for name in WT172 F16W F16Y; do
    echo "[$(date '+%F %T')] ==== $name rep$rep ====" >> "$LOG"
    $PY "$MD" "$name" "${PDB[$name]}" "$OUT/$name" "$rep" "$NS" >> "$LOG" 2>&1
    echo "[$(date '+%F %T')] ---- $name rep$rep exit=$? ----" >> "$LOG"
  done
done
echo "[$(date '+%F %T')] ALL DONE" >> "$LOG"
