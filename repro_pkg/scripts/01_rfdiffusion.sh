#!/usr/bin/env bash
# 第 1 步: RFdiffusion 生成 de novo 结合骨架 (针对 GLP-1R 胞外域)
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"
source "$META_FILE"   # TARGET_LEN / HOTSPOTS

mkdir -p "$OUT_DIR/01_rfdiffusion"

echo ">>> 目标: $TARGET_PDB  (链 $TARGET_CHAIN, 长度 $TARGET_LEN)"
echo ">>> 热点残基: $HOTSPOTS"
echo ">>> 结合肽长度: ${BINDER_LEN_MIN}-${BINDER_LEN_MAX}, 数量: $NUM_DESIGNS"

cd "$RFDIFF_DIR"

"$ENV_RF/bin/python" scripts/run_inference.py \
  "inference.input_pdb=$TARGET_PDB" \
  "inference.output_prefix=$OUT_DIR/01_rfdiffusion/design" \
  "contigmap.contigs=[${TARGET_CHAIN}1-${TARGET_LEN}/0 ${BINDER_LEN_MIN}-${BINDER_LEN_MAX}]" \
  "ppi.hotspot_res=[$HOTSPOTS]" \
  "inference.num_designs=$NUM_DESIGNS" \
  "diffuser.T=$DIFFUSION_STEPS" \
  "denoiser.noise_scale_ca=0" \
  "inference.ckpt_override_path=models/Complex_base_ckpt.pt"

echo ">>> RFdiffusion 完成: $OUT_DIR/01_rfdiffusion/"
