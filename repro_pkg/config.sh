#!/usr/bin/env bash
# ============================================================
# GLP-1R 激动剂设计工作流 —— 中央配置
# 修改参数后运行: scripts/run_all.sh
# ============================================================
set -euo pipefail

# ---------- 环境路径 ----------
CONDA_BASE=/home/wangn/miniconda3
ENV_RF="$CONDA_BASE/envs/rf"          # RFdiffusion (Python 3.10)
ENV_PROT="$CONDA_BASE/envs/prot"      # ProteinMPNN (Python 3.11)
ENV_CF="$CONDA_BASE/envs/colabfold"   # ColabFold (Python 3.13)

# ---------- 目录 ----------
PROJECT_ROOT=/home/wangn/glp1r_project
RFDIFF_DIR=/home/wangn/RFdiffusion
MPNN_DIR=/home/wangn/ProteinMPNN
TARGET_DIR="$PROJECT_ROOT/targets"
OUT_DIR="$PROJECT_ROOT/output"

# ---------- 目标 (Track A: 胞外域 ECD) ----------
# GLP-1R 胞外域 = 3IOL chain A (UNP 24-145)，天然 GLP-1 的 C 端螺旋结合位点
TARGET_PDB="$TARGET_DIR/glp1r_ecd.pdb"
TARGET_CHAIN=A
BINDER_CHAIN=B             # RFdiffusion 生成的结合肽链 (目标 A, 结合肽 B)
META_FILE="$TARGET_DIR/ecd_meta.env"   # 00 脚本生成: TARGET_LEN / HOTSPOTS

# ---------- 设计参数 ----------
BINDER_LEN_MIN=30        # 结合肽最小长度 (天然 GLP-1≈30 aa)
BINDER_LEN_MAX=60        # 结合肽最大长度 (规则上限 250 aa，可调大)
NUM_DESIGNS=10           # RFdiffusion 生成骨架数 (小规模试运行)
DIFFUSION_STEPS=50       # 扩散步数
NUM_MPNN_SEQS=4          # 每个骨架设计的序列数 (小规模试运行)
MPNN_TEMP=0.1            # MPNN 采样温度 (越低越保守)
MPNN_MODEL=v_48_020      # MPNN 模型 (v_48_002/010/020)

# ---------- ColabFold ----------
CF_MODEL_TYPE=alphafold2_multimer_v3
CF_RECYCLES=3
CF_NUM_MODELS=1          # 每个复合物预测的模型数 (筛选阶段用 1 提速)
# MSA 模式: single_sequence=跳过MSA(快, 适合1600条初筛); mmseqs2_uniref_env=在线MSA(慢, 单条~10min, 留给top-N精修)
CF_MSA_MODE=single_sequence

# ---------- 过滤 ----------
TOPN=20                   # 最终保留候选数
MIN_IPTM=0.5              # 最低界面 pTM
MIN_BINDER_PLDDT=70       # 结合肽平均 pLDDT 下限
