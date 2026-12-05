# GLP-1R ECD *De Novo* Peptide Binder Design & Multi-Modal Validation

[![Target](https://img.shields.io/badge/Target-GLP--1R%20ECD%20(PDB%203IOL)-0F172A)](#)
[![Primary Lead](https://img.shields.io/badge/Primary%20Lead-F16W%20(34%20aa%2C%200%20Cys)-E11D48)](#)
[![Pipeline](https://img.shields.io/badge/Pipeline-RFdiffusion%20%E2%86%92%20ProteinMPNN%20%E2%86%92%20AF2--Multimer%20%E2%86%92%20OpenMM-4F46E5)](#)
[![Report](https://img.shields.io/badge/Full%20Report-10--Page%20PDF-0D9488)](GLP1R_de_novo_结合肽设计综合报告.pdf)

面向 **胰高血糖素样肽-1 受体胞外域（GLP-1R ECD，PDB `3IOL` Chain A）** 的两阶段 *de novo* 结合肽从头设计、界面点突变优化、全原子分子动力学（100 ns 显式溶剂 MD & 20 ns × 3 GB-MD MM/GBSA）及多维可开发性评估完整数据与复现代码库。

> **完整 10 页研发综合报告**：点击查看或下载 [GLP1R_de_novo_结合肽设计综合报告.pdf](GLP1R_de_novo_结合肽设计综合报告.pdf)（或直接浏览器预览 [report_modern.html](report_modern.html)）。

---

## 核心视觉预览（Visual Highlights）

| 天然 GLP-1 与两阶段设计肽三维叠合 | 主推先导 `F16W` 界面关键作用原子级放大 |
| :---: | :---: |
| ![3D Superposition](figures/pymol_superposition.png) | ![F16W Interface Zoom](figures/pymol_f16w_zoom.png) |

![Two-Stage Screening Evolution](figures/fig1_screening_evolution.png)

---

## 核心候选分子与天然配体综合性能对比

| 候选分子 | 批次 / 架构 | 长度 / Cys | AF2 ipTM（复检） | 肽链 pLDDT | 单侧 BSA (Å²) | 热点覆盖 | GRAVY | 推荐等级 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`F16W`** | 二批 · 单螺旋 | 34 aa / 0 | **0.87** (**0.865**) | **94.9** | 718.5 | 14/17 | **−0.412** | **主推 Lead 1** |
| **`13T/16W/28L/31K`** | 二批 · 4 点突变 | 34 aa / 0 | **0.88** (**0.867**) | **94.9** | 687.6 | 13/17 | −0.253 | **备选 Lead 1b** |
| **`design_172_3`** | 二批 · 母本 | 34 aa / 0 | 0.84 (0.843*) | 93.7 | 726.4 | 15/17 | −0.303 | 对照母本 |
| **`design_6_2`** | 一批 · 双螺旋 | 56 aa / 2 | 0.89† (0.68) | 94.7 | **937.2** | **16/17** | +0.296 | **备选 Lead 2** |
| **Native GLP-1 (`3IOL`)** | 晶体对照 | 26 aa‡ / 0 | — (实验) | — | 559.2 | 17/17 | +0.096 | 晶体基线 |

<sub>* `design_172_3` 复检值为 3 模型 × 3 种子共 9 次独立预测均值（0.843 ± 0.005）；† `design_6_2` 的 0.89 为 5 模型 MSA 精修最高值（model 2），单模型复检 0.68；‡ PDB `3IOL` 解析的天然 GLP-1 片段为 26 aa。</sub>

### 候选先导氨基酸序列（FASTA）

```fasta
>F16W_Lead1 (34 aa, 0 Cys, MW 3.87 kDa)
SSLLQELLREEQALKWLEEQVARYRAAQAARAAA
>13T_16W_28L_31K_Lead1b (34 aa, 0 Cys, MW 3.86 kDa)
SSLLQELLREEQTLKWLEEQVARYRAALAAKAAA
>design_172_3_WT (34 aa, 0 Cys, MW 3.83 kDa)
SSLLQELLREEQALKFLEEQVARYRAAQAARAAA
>design_6_2_Lead2 (56 aa, C21-C29 disulfide, MW 5.51 kDa)
MGEKLKALEKAALAIKKAIECLVAAGAAGCGAGLKEAVEAARALVEAELVAAVAAL
```

> **科学定位说明（B 类 GPCR 双结构域机制）**：GLP-1R 属于 B 类 GPCR，天然配体遵循“双结构域”激活机制——C 端 α-螺旋高亲和力锚定于胞外域（ECD）结合沟槽，进而引导 N 端序列插入跨膜区（TMD）正构口袋激活 Gαs/cAMP 通路。本阶段设计均针对 GLP-1R ECD 沟槽构建，因此候选分子定位为 **GLP-1R ECD 高亲和力结合肽 / 激动剂先导锚定骨架**；湿实验需同步开展 SPR/BLI 结合动力学测定与全长受体细胞 cAMP 功能评价，并视需要构建 N 端激活模体嵌合体。

---

## 仓库目录结构（Repository Layout）

```text
.
├── GLP1R_de_novo_结合肽设计综合报告.pdf   # 最终出版级 10 页研发综合报告 (WeasyPrint)
├── report_modern.html                     # 可直接在浏览器打开的 HTML 源文件
├── run_full_analysis.py                   # 从零重算评分、界面接触、100 ns MD、MM/GBSA 与可开发性
├── render_pymol.py                        # PyMOL 光线追踪 3D 结构图渲染脚本 (300 DPI)
├── generate_r_figures.R                   # R (ggplot2 + patchwork + ragg) 6 套多面板出版级统计图脚本
├── build_report.py                        # 现代 Biotech HTML/CSS + WeasyPrint PDF 报告构建脚本
├── analysis/                              # 全部重算得到的结构化 CSV / JSON 数据与 3IOL 参考结构
│   ├── all_results_scores.csv
│   ├── interface_summary.json
│   ├── developability_summary.csv / developability_profiles.csv
│   ├── md_timeseries_100ns.csv / md_rmsf_100ns.csv / md_summary.json
│   ├── mmgbsa_replicates.csv / mmgbsa_frames.csv
│   └── pae_*.csv / cm_F16W.csv / plddt_comparison.csv / design_6_2_dssp.csv / native_glp1_ecd.pdb
├── figures/                               # 4 张 PyMOL 3D 渲染图 + 6 张 R 多面板统计图 (300 DPI PNG)
└── repro_pkg/                             # 原始两阶段设计管线脚本、配置、靶点及 AF2 / MD2 全套原始输出
    ├── config.sh / env_setup.md / README.md
    ├── scripts/                           # RFdiffusion / ProteinMPNN / ColabFold / OpenMM 原始管线脚本
    ├── targets/                           # GLP-1R ECD 靶点 PDB 与热点定义
    ├── output/                            # Batch 1 & Batch 2 设计骨架、AF2-Multimer 预测与复检结果
    ├── md/                                # design_6_2 100 ns 显式 MD 终态结构与日志 (*注: traj.dcd 见下方说明)
    ├── md2/                               # WT172 / F16W / F16Y 20 ns × 3 GB-MD 轨迹与 MM/GBSA 原始输出
    └── report/                            # 早期初版报告归档（供对照修订记录）
```

> **关于大文件 `repro_pkg/md/traj.dcd` 的说明**：100 ns 全原子显式溶剂轨迹文件 `repro_pkg/md/traj.dcd` 大小为 **471 MB**，超过 GitHub 单文件 100 MB 硬性限制，因此通过 `.gitignore` 排除在 Git 追踪之外。该轨迹的完整重分析结果（经 PBC 去缠绕与 Kabsch 叠合校正的 1,000 帧时间序列、残基级 RMSF 及关键盐桥/二硫键统计）已全部保存在 `analysis/md_timeseries_100ns.csv`、`analysis/md_rmsf_100ns.csv` 与 `analysis/md_summary.json` 中，可直接复现所有图表与报告。

---

## 本地复现指南（Quick Start）

### 1. 重新渲染 PyMOL 三维结构图（需安装 PyMOL）
```bash
pymol -cq render_pymol.py
```

### 2. 重新生成 6 套出版级 R 统计图（需 R 及 `ggplot2`, `dplyr`, `tidyr`, `patchwork`, `scales`, `ggrepel`, `ragg`）
```bash
Rscript generate_r_figures.R
```

### 3. 重新构建 10 页 PDF 报告（需 Python 3 及 `weasyprint`）
```bash
python3 build_report.py
```

### 4. 从原始输出重新执行全量数据分析（如需重算 100 ns MD 轨迹，需额外放入 `repro_pkg/md/traj.dcd`）
```bash
python3 run_full_analysis.py
```
