#!/usr/bin/env bash
# 用已完成复测的 a3m 直接推理（跳过 MSA 搜索），对 top2 做 seed x model 一致性验证
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"

SRC="$OUT_DIR/10_msa_recheck/results"
OUT="$OUT_DIR/11_seed_repeat"
IN="$OUT/inputs"
mkdir -p "$IN"

for n in design_172_3 design_147_2; do
  cp "$SRC/$n.a3m" "$IN/$n.a3m"
done

echo "[$(date '+%F %T')] 开始 seed/model 复现验证: 2 设计 x 3 seed x 3 model（复用已有 a3m，不做 MSA 搜索）"
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.6
"${ENV_CF}/bin/colabfold_batch" \
  --num-recycle 3 \
  --num-models 3 \
  --num-seeds 3 \
  --random-seed 1 \
  --model-type alphafold2_multimer_v3 \
  "$IN" "$OUT/results"

echo "[$(date '+%F %T')] 完成 -> $OUT/results"
