#!/usr/bin/env bash
# 只设计界面残基（B 链 13 个接触位点），其余固定 -> 真正的局部序列优化
set -euo pipefail
source /home/wangn/glp1r_project/config.sh
OUT="$OUT_DIR/12_opt_mpnn"
CLEAN="$OUT/input/parent_172_3.pdb"
FIX="$OUT/iface/fixed.jsonl"
cd "$MPNN_DIR"
for t in 0.1 0.2 0.3 0.5; do
  echo "[$(date '+%T')] iface-only T=$t"
  "$ENV_PROT/bin/python" protein_mpnn_run.py \
    --pdb_path "$CLEAN" \
    --pdb_path_chains "$BINDER_CHAIN" \
    --fixed_positions_jsonl "$FIX" \
    --out_folder "$OUT/iface/temp_$t" \
    --num_seq_per_target 12 \
    --sampling_temp "$t" \
    --batch_size 12 \
    --model_name "$MPNN_MODEL" 2>&1 | tail -1
done
echo "[$(date '+%T')] done"
