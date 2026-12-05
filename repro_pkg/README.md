# GLP-1R 激动剂 de novo 结合肽设计 —— 完整复现包

本包包含用于「GLP-1R 胞外域 (ECD) de novo 结合肽（类 GLP-1 激动剂候选）设计」的
**全部代码、输入数据、中间/最终结果与报告**，可用于完整复现本项目。

> 项目根目录约定：所有脚本假设项目位于 `~/glp1r_project`（WSL/Linux）。
> 若换机器复现，请将本包解压到 `~/glp1r_project` 并保持目录结构一致。

---

## 1. 项目概述

- **目标**：设计能结合 GLP-1R 胞外域（ECD）的 de novo 短肽，模拟天然 GLP-1 的 C 端螺旋，
  作为 GLP-1R 激动剂候选。
- **靶点**：GLP-1R ECD（取自 PDB 3IOL chain A，截取 100 aa，含 17 个热点残基）。
- **流程**：RFdiffusion（骨架生成）→ ProteinMPNN（序列设计）→ ColabFold/AF2-multimer（结构预测）
  → 过滤排序 → MSA 精修 → 点突变优化 → 分子动力学 (MD) + MM-GBSA 验证。

## 2. 最终候选与关键结果

### 2.1 最终候选（第二批，80 个新骨架筛选所得）

| 候选 | 序列（结合肽，56 aa） | ipTM | binder pLDDT | 说明 |
|---|---|---|---|---|
| **design_172_3**（母本） | `LEALLAALREAAALAFLARQVERYRAALAAAAAA` | 0.84 | 93.7 | 第二批最优 |
| **F16W** 点突变体（推荐） | 同上，第 16 位 F→W | 0.87 | 95.0 | 变体扫描最优，MM-GBSA 略优 |
| design_147_2 | — | 0.82 | 91.9 | 第二批次优 |
| design_6_2（第一批） | `SSEAALEAATRAADAAAAAACAGLPPAECRRLYNAALGAVMELAGATEAGAFFRRS` | 0.89* | 94.7 | 首批候选，含内部二硫键 |

\* design_6_2 的 0.89 为 5 模型 MSA 精修最佳值；单模型重检约 0.68。

### 2.2 验证结论

1. **AF2 结构预测**：design_172_3（ipTM 0.84）及 F16W 变体（ipTM 0.87）均为高置信结合。
2. **变体扫描**（ProteinMPNN 点突变 + ColabFold）：`opt_mpnn_13T_16W_28L_31K`（ipTM 0.88）与
   `F16W`（ipTM 0.87）优于母本。
3. **MM-GBSA 结合自由能**（OpenMM + GB-Neck2，20 ns × 3 重复，单轨迹）：

| 体系 | ΔG_bind (kcal/mol) | ΔΔG vs 母本 | 界面接触 |
|---|---|---|---|
| 母本 172_3 | −95.4 ± 6.0 | 0 | 203 |
| **F16W** | **−99.5 ± 8.2** | **−4.1（不显著）** | 222 |
| F16Y | −91.1 ± 6.5 | +4.4（不显著） | 201 |

   → F16W 方向最优（更多接触/更大埋藏面积），但 20 ns×3 采样下统计不显著；
     结构证据支持 F16W 作为最终候选。
4. **显式溶剂 MD**（design_6_2，100 ns，OpenMM + AMBER14SB + TIP3P）：结合界面全程保持
   （100%），两条盐桥（ARG12–GLU3、ARG93–GLU48）持续锚定（形成率 96%/83%）。

## 3. 目录结构

```
glp1r_project/
├── config.sh              # 中央配置（路径/参数）
├── scripts/               # 全部工作流与分析脚本（见 §5）
├── targets/               # 目标 PDB + 热点元数据
├── output/                # 各步骤输出（01~16 编号）
├── md/                    # 显式溶剂 MD（design_6_2）
├── md2/                   # GB 隐式溶剂 MD + MM-GBSA（172_3/F16W/F16Y）
└── report/                # 报告 PDF + 全部图
```

## 4. 环境安装（conda）

需要 4 个 conda 环境 + 1 个 PyMOL 环境（详见 `env_setup.md`）：

| 环境 | 用途 | 关键依赖 |
|---|---|---|
| `rf` | RFdiffusion | PyTorch 1.13.1+cu117、**DGL 0.9.1(CUDA)** |
| `prot` | ProteinMPNN | 官方 ProteinMPNN 依赖 |
| `colabfold` | ColabFold | colabfold 1.6.3、JAX/CUDA |
| `md` | OpenMM MD/MM-GBSA | openmm 8.6.1（**CUDA 12.9 构建**）、pdbfixer、mdtraj |
| `pymol` | 结构渲染 | pymol-open-source、dssp |

另外需要下载：
- RFdiffusion 权重：`RFdiffusion/models/Complex_base_ckpt.pt`（~3.4 GB）
- ProteinMPNN 权重：`ProteinMPNN/`（~180 MB）
- ColabFold 权重：`~/.cache/colabfold/params/`（~3.9 GB）

> ⚠️ 两个关键环境坑（已解决并写死在脚本中）：
> 1. **RFdiffusion 的 DGL 必须是 CUDA 版**（`dgl==2.1.0` 是 CPU 版会报
>    `Device API cuda is not enabled`）。本项目用 DGL 0.9.1(CUDA 11.7) + torch 1.13.1+cu117，
>    并把 `nvidia-*-cu11` 运行时库软链到 env 的 `lib/`。
> 2. **ColabFold 的 JAX 默认预分配 64 GiB 显存会 OOM**，脚本已加
>    `XLA_PYTHON_CLIENT_PREALLOCATE=false` 与 `XLA_PYTHON_CLIENT_MEM_FRACTION=0.8`。

## 5. 复现步骤

### 步骤 0：目标准备
```bash
cd ~/glp1r_project
$CONDA_BASE/envs/prot/bin/python scripts/00_fetch_target.py
```
生成 `targets/glp1r_ecd.pdb` 与 `targets/ecd_meta.env`（TARGET_LEN=100, 17 个热点）。

### 步骤 1–4：主流程（第一批小规模试运行）
```bash
bash scripts/run_all.sh
```
`run_all.sh` 串行执行：RFdiffusion（10 骨架）→ ProteinMPNN（每骨架 4 序列）→
ColabFold（单序列模式）→ 过滤排序（ipTM≥0.5, binder pLDDT≥70）。

### 第二批（80 个新骨架，design_100~）
```bash
bash scripts/06_new_batch.sh
```
产出 `output/06_rfdiffusion`、`07_mpnn`、`08_colabfold`、`09_final/msa_recheck_ranked.csv`。

### 精修 + MSA 重检 + 种子重复
```bash
bash scripts/08_msa_recheck.sh     # 对 top 候选做 MSA 重检
bash scripts/11_seed_repeat.sh     # 多种子重复验证
```

### 点突变优化 + 确认
```bash
bash scripts/12_opt_mpnn.sh        # 界面残基重设计/点突变扫描
bash scripts/13_opt_cf.sh          # 变体 ColabFold 预测
bash scripts/14_confirm.sh         # 全新 MSA 确认 top 变体
```
变体扫描结果在 `output/12_opt_mpnn/variant_scan.csv`。

### 分子动力学（显式溶剂，design_6_2）
```bash
$CONDA_BASE/envs/md/bin/python scripts/md_run.py          # 100 ns 生产（~1 天/GPU）
$CONDA_BASE/envs/md/bin/python scripts/md_analysis.py     # RMSD/RMSF/界面/盐桥分析
```
> 说明：`md_run.py` 与 `md_analysis.py` 也保存在 `scripts/` 下。

### GB 隐式溶剂 MD + MM-GBSA（172_3/F16W/F16Y）
```bash
bash scripts/15_md_gb.sh           # 每体系 20 ns × 3 重复 GB MD
bash scripts/16_mmgbsa.sh          # MM-GBSA 能量分解 + 汇总
```
结果：`output/16_mmgbsa_report.md`、`output/16_mmgbsa_summary.csv`、
以及 `md2/*/*.mmgbsa.json|csv`。

### 报告与图
```bash
# 在 report/ 下
python make_figs.py          # matplotlib 图（流程/序列/二级结构/接触图）
python make_pymol_figs.py    # PyMOL 图（三级结构/界面/表面）
python developability.py     # 可开发性分析图
python make_pdf.py           # 生成完整 PDF 报告
```

## 6. 数据说明（包含 / 排除）

**包含**：全部脚本、配置、目标结构、各步骤最终结果（PDB/序列/评分/排名/MM-GBSA 汇总）、
显式溶剂 MD 轨迹（`md/traj.dcd`，472 MB）、报告与图。

**排除（体积过大，可经脚本重新生成）**：
- `md2/*/*.dcd`：GB-MD 原始轨迹（共 ~48 GB），由 `15_md_gb.sh` 重新生成；
  其 MM-GBSA 结果（`.mmgbsa.json/.csv`）、最终结构（`*_final.pdb`）、
  力场系统（`system.xml`）已全部保留。
- `output/01_rfdiffusion/traj/`、`output/06_rfdiffusion/traj/`：RFdiffusion 扩散过程轨迹
  （诊断用），最终 `*.pdb`+`*.trb` 已保留，可由 `run_inference.py` 重新生成。

## 7. 关键文件速查

- 中央配置：`config.sh`
- 主流程：`scripts/run_all.sh`；第二批：`scripts/06_new_batch.sh`
- 过滤排序：`scripts/04_filter_rank.py`（第一批）、`scripts/07_filter_rank_v2.py`（第二批）
- 最终排名：`output/09_final/msa_recheck_ranked.csv`
- 变体扫描：`output/12_opt_mpnn/variant_scan.csv`
- MM-GBSA 报告：`output/16_mmgbsa_report.md`
- 完整报告：`report/design_6_2_报告.pdf`
