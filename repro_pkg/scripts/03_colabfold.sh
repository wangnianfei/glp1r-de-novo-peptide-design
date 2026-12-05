#!/usr/bin/env bash
# 第 3 步: ColabFold 预测 "目标+设计肽" 复合物结构, 验证结合
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"
source "$META_FILE"   # TARGET_LEN / TARGET_SEQ

IN="$OUT_DIR/02_mpnn"
OUT="$OUT_DIR/03_colabfold"
mkdir -p "$OUT"

TARGET_SEQ="${TARGET_SEQ:-}"
FASTA="$OUT/all_designs.fasta"

# 汇总 MPNN 设计序列 -> 复合物 FASTA (目标:设计肽)
"$ENV_PROT/bin/python" "$SCRIPT_DIR/02b_make_cf_input.py" "$IN" "$TARGET_SEQ" "$FASTA"

count=$(grep -c '^>' "$FASTA" || true)
[ "$count" -eq 0 ] && { echo "!! 没有可用序列，请先运行 02_proteinmpnn.sh"; exit 1; }

# 修复 JAX 默认预分配 64GiB 统一内存导致的 OOM (Quadro RTX 5000 / WSL2)
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.8

"$ENV_CF/bin/colabfold_batch" \
  --msa-mode "$CF_MSA_MODE" \
  --num-recycle "$CF_RECYCLES" \
  --num-models "$CF_NUM_MODELS" \
  --model-type "$CF_MODEL_TYPE" \
  "$FASTA" "$OUT/results"

echo ">>> ColabFold 完成: $OUT/results"
