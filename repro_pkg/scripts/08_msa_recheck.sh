#!/usr/bin/env bash
# 用 MSA 模式复测指定的候选（默认: 本批 top10 + 上一批 design_6_2 对照）
# 用法: bash scripts/08_msa_recheck.sh [name1 name2 ...]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"

FASTA_IN="$OUT_DIR/08_colabfold/all_designs.fasta"
OUT="$OUT_DIR/10_msa_recheck"
mkdir -p "$OUT"

if [ "$#" -gt 0 ]; then
  NAMES="$*"
else
  NAMES="design_114_2 design_147_2 design_111_3 design_147_1 design_151_3 design_111_1 design_111_2 design_114_1 design_125_1 design_127_2"
fi

SUB="$OUT/recheck_input.fasta"
: > "$SUB"
for n in $NAMES; do
  awk -v want="$n" '
    /^>/ { keep = ($1 == ">" want); if (keep) print ">" want; next }
    keep { print }
  ' "$FASTA_IN" >> "$SUB"
done

# 上一批对照 design_6_2（若存在）
if [ -f "$OUT_DIR/03_colabfold/all_designs.fasta" ]; then
  awk '/^>/ { keep = ($1 == ">design_6_2"); if (keep) print ">ctrl_design_6_2"; next } keep { print }' \
    "$OUT_DIR/03_colabfold/all_designs.fasta" >> "$SUB"
fi

echo "[$(date '+%F %T')] 复测 $(grep -c '^>' "$SUB") 条，MSA 模式 mmseqs2_uniref_env -> $OUT/results"
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.8
"$ENV_CF/bin/colabfold_batch" \
  --msa-mode mmseqs2_uniref_env \
  --num-recycle "$CF_RECYCLES" \
  --num-models "$CF_NUM_MODELS" \
  --model-type "$CF_MODEL_TYPE" \
  "$SUB" "$OUT/results"

echo "[$(date '+%F %T')] 完成 -> $OUT/results"
