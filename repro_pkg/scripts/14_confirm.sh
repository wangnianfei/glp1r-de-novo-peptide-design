#!/usr/bin/env bash
# 用全新 MSA（重新做同源搜索）确认 top 变体，不用转移的母本 MSA
set -euo pipefail
source /home/wangn/glp1r_project/config.sh
IN="$OUT_DIR/12_opt_mpnn/confirm/inputs"
OUT="$OUT_DIR/12_opt_mpnn/confirm/results"
mkdir -p "$OUT"
echo "[$(date '+%F %T')] 全新 MSA 确认 $(ls "$IN"/*.fasta | wc -l) 条"
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.6
"$ENV_CF/bin/colabfold_batch" \
  --msa-mode mmseqs2_uniref_env \
  --num-recycle 3 \
  --num-models 1 \
  --num-seeds 1 \
  --model-type alphafold2_multimer_v3 \
  "$IN" "$OUT"
echo "[$(date '+%F %T')] 完成 -> $OUT"
