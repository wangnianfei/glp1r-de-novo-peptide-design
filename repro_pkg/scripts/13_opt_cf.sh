#!/usr/bin/env bash
# 变体（含野生型对照）单模型快速扫描：复用母本 MSA，纯推理
set -euo pipefail
source /home/wangn/glp1r_project/config.sh
IN="$OUT_DIR/12_opt_mpnn/cf_inputs"
OUT="$OUT_DIR/12_opt_mpnn/cf_results"
mkdir -p "$OUT"
cp "$OUT_DIR/11_seed_repeat/results/design_172_3.a3m" "$IN/opt_PARENT.a3m"
echo "[$(date '+%F %T')] 变异体扫描 $(ls "$IN"/*.a3m | wc -l) 条"
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.6
"$ENV_CF/bin/colabfold_batch" \
  --num-recycle 3 \
  --num-models 1 \
  --num-seeds 1 \
  --model-type alphafold2_multimer_v3 \
  "$IN" "$OUT"
echo "[$(date '+%F %T')] 完成 -> $OUT"
