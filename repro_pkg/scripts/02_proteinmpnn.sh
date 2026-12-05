#!/usr/bin/env bash
# 第 2 步: ProteinMPNN 为每个骨架设计序列 (固定目标链, 只设计结合肽)
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"
source "$META_FILE"   # TARGET_LEN

IN="$OUT_DIR/01_rfdiffusion"
OUT="$OUT_DIR/02_mpnn"
mkdir -p "$OUT"

cd "$MPNN_DIR"
BATCH=$(( NUM_MPNN_SEQS < 16 ? NUM_MPNN_SEQS : 16 ))   # batch 不能大于序列数，否则 0 条
n=0
for pdb in "$IN"/*.pdb; do
  [ -e "$pdb" ] || { echo "!! 未找到 RFdiffusion 输出 PDB，请先运行 01_rfdiffusion.sh"; exit 1; }
  name=$(basename "$pdb" .pdb)
  "$ENV_PROT/bin/python" protein_mpnn_run.py \
    --pdb_path "$pdb" \
    --pdb_path_chains "$BINDER_CHAIN" \
    --out_folder "$OUT/$name" \
    --num_seq_per_target "$NUM_MPNN_SEQS" \
    --sampling_temp "$MPNN_TEMP" \
    --model_name "$MPNN_MODEL" \
    --batch_size "$BATCH" > /dev/null 2>&1
  n=$((n+1))
  [ $((n % 20)) -eq 0 ] && echo "  已处理 $n 个骨架"
done
echo ">>> ProteinMPNN 完成 (共 $n 个骨架): $OUT"
