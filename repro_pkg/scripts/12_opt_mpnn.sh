#!/usr/bin/env bash
# 以已验证的 design_172_3 复合体为母本，用 ProteinMPNN 在界面附近做局部序列优化
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"

SRC="$OUT_DIR/11_seed_repeat/results/design_172_3_unrelaxed_rank_001_alphafold2_multimer_v3_model_3_seed_003.pdb"
OUT="$OUT_DIR/12_opt_mpnn"
mkdir -p "$OUT/input"

CLEAN="$OUT/input/parent_172_3.pdb"
"$ENV_CF/bin/python" - "$SRC" "$CLEAN" <<'PY'
import sys
src, dst = sys.argv[1], sys.argv[2]
out=[]
for l in open(src):
    if l.startswith('ATOM'):
        out.append(l)
    elif l.startswith('TER'):
        out.append('TER\n')
with open(dst,'w') as f:
    f.writelines(out)
    f.write('END\n')
print('atoms:', sum(1 for l in out if l.startswith('ATOM')))
PY

cd "$MPNN_DIR"
for t in 0.1 0.2 0.3; do
  echo "[$(date '+%T')] MPNN T=$t"
  "$ENV_PROT/bin/python" protein_mpnn_run.py \
    --pdb_path "$CLEAN" \
    --pdb_path_chains "$BINDER_CHAIN" \
    --out_folder "$OUT/temp_$t" \
    --num_seq_per_target 12 \
    --sampling_temp "$t" \
    --batch_size 12 \
    --model_name "$MPNN_MODEL" 2>&1 | tail -2
done
echo "[$(date '+%T')] MPNN 完成 -> $OUT"
