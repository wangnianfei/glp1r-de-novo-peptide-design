#!/usr/bin/env bash
# 新一批骨架: RFdiffusion -> ProteinMPNN -> ColabFold -> 排序
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"
source "$META_FILE"

N_SCAFF=80
N_SEQ=3
RF_OUT="$OUT_DIR/06_rfdiffusion"
MPNN_OUT="$OUT_DIR/07_mpnn"
CF_OUT="$OUT_DIR/08_colabfold"
mkdir -p "$RF_OUT" "$MPNN_OUT" "$CF_OUT"

ts() { date '+%F %T'; }

echo "[$(ts)] [1/4] RFdiffusion: $N_SCAFF 个新骨架 (binder ${BINDER_LEN_MIN}-${BINDER_LEN_MAX})"
cd "$RFDIFF_DIR"
"$ENV_RF/bin/python" scripts/run_inference.py \
  "inference.input_pdb=$TARGET_PDB" \
  "inference.output_prefix=$RF_OUT/design" \
  "contigmap.contigs=[${TARGET_CHAIN}1-${TARGET_LEN}/0 ${BINDER_LEN_MIN}-${BINDER_LEN_MAX}]" \
  "ppi.hotspot_res=[$HOTSPOTS]" \
  "inference.num_designs=$N_SCAFF" \
  "inference.design_startnum=100" \
  "diffuser.T=$DIFFUSION_STEPS" \
  "denoiser.noise_scale_ca=0" \
  "inference.ckpt_override_path=models/Complex_base_ckpt.pt"

echo "[$(ts)] [2/4] ProteinMPNN: 每骨架 $N_SEQ 条序列"
cd "$MPNN_DIR"
n=0
for pdb in "$RF_OUT"/*.pdb; do
  name=$(basename "$pdb" .pdb)
  "$ENV_PROT/bin/python" protein_mpnn_run.py \
    --pdb_path "$pdb" \
    --pdb_path_chains "$BINDER_CHAIN" \
    --out_folder "$MPNN_OUT/$name" \
    --num_seq_per_target "$N_SEQ" \
    --sampling_temp "$MPNN_TEMP" \
    --model_name "$MPNN_MODEL" \
    --batch_size "$N_SEQ" > /dev/null 2>&1
  n=$((n+1))
  [ $((n % 20)) -eq 0 ] && echo "[$(ts)]   MPNN $n/$N_SCAFF"
done
echo "[$(ts)] [2/4] MPNN 完成: $n 个骨架"

echo "[$(ts)] [3/4] 汇总 ColabFold 输入"
TARGET_SEQ_V="${TARGET_SEQ:-}"
FASTA="$CF_OUT/all_designs.fasta"
"$ENV_PROT/bin/python" "$SCRIPT_DIR/02b_make_cf_input.py" "$MPNN_OUT" "$TARGET_SEQ_V" "$FASTA"

export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.8
echo "[$(ts)] [3/4] ColabFold 预测 $(grep -c '^>' "$FASTA") 个复合物"
"$ENV_CF/bin/colabfold_batch" \
  --msa-mode "$CF_MSA_MODE" \
  --num-recycle "$CF_RECYCLES" \
  --num-models "$CF_NUM_MODELS" \
  --model-type "$CF_MODEL_TYPE" \
  "$FASTA" "$CF_OUT/results"

echo "[$(ts)] [4/4] 排序"
"$ENV_CF/bin/python" "$SCRIPT_DIR/07_filter_rank_v2.py"
echo "[$(ts)] 全部完成 -> $OUT_DIR/09_final/ranked_v2.csv"
