#!/usr/bin/env bash
# 一键运行 GLP-1R 激动剂设计全流程
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../config.sh"

echo "============================================"
echo " GLP-1R 激动剂设计工作流"
echo " 目标: 生成 de novo 结合肽 -> 序列设计 -> 结构验证 -> 排序"
echo "============================================"

if [ ! -f "$META_FILE" ] || [ ! -f "$TARGET_PDB" ]; then
  echo ""
  echo "[0/4] 准备目标结构 (下载 + 热点提取) ..."
  "$ENV_PROT/bin/python" "$SCRIPT_DIR/00_fetch_target.py"
else
  echo ""
  echo "[0/4] 目标结构已存在，跳过"
fi

echo ""
echo "[1/4] RFdiffusion 骨架生成 ..."
bash "$SCRIPT_DIR/01_rfdiffusion.sh"

echo ""
echo "[2/4] ProteinMPNN 序列设计 ..."
bash "$SCRIPT_DIR/02_proteinmpnn.sh"

echo ""
echo "[3/4] ColabFold 复合物结构预测 ..."
bash "$SCRIPT_DIR/03_colabfold.sh"

echo ""
echo "[4/4] 过滤与排序 ..."
"$ENV_CF/bin/python" "$SCRIPT_DIR/04_filter_rank.py"

echo ""
echo "============================================"
echo " 全部完成! 最终候选: $OUT_DIR/04_final/ranked_designs.csv"
echo "============================================"
