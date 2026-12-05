# 环境安装详解

## 硬件/系统
- GPU：NVIDIA Quadro RTX 5000（16 GiB），驱动 ≥ CUDA 11.7
- 系统：Ubuntu 22.04（WSL2）
- conda：Miniconda（`~/miniconda3`）

## 1. RFdiffusion 环境 `rf`（Python 3.10）

```bash
conda create -n rf python=3.10 -y
conda activate rf
# 关键：RFdiffusion 需要 CUDA 版 DGL（conda 官方默认装的是 CPU 版 dgl 2.x，不可用）
# 本项目使用 DGL 0.9.1 (CUDA 11.7) + PyTorch 1.13.1+cu117
pip install torch==1.13.1+cu117 -f https://download.pytorch.org/whl/torch_stable.html
# DGL 0.9.1 CUDA 11.7 从 conda dglteam 频道获取：
#   conda install -c dglteam/label/cu117 dgl-cuda11.7=0.9.1  （或手动下载 tar.bz2 解压到 site-packages）
# 补齐 CUDA 11.7 运行时库：
pip install nvidia-cuda-runtime-cu11==11.7.99 nvidia-cublas-cu11==11.10.3.66 \
            nvidia-cusparse-cu11==11.7.4.91 nvidia-curand-cu11==10.2.10.91
# 把 nvidia/*/lib/*.so 软链到 env 的 lib/（libcudart/libcublas/libcusparse/libcurand）
```

克隆并放置权重：
```bash
git clone https://github.com/RosettaCommons/RFdiffusion ~/RFdiffusion
# 权重: ~/RFdiffusion/models/Complex_base_ckpt.pt
```

## 2. ProteinMPNN 环境 `prot`（Python 3.11）

```bash
conda create -n prot python=3.11 -y
conda activate prot
git clone https://github.com/dauparas/ProteinMPNN ~/ProteinMPNN
# 按官方 README 安装依赖；权重下载到 ~/ProteinMPNN/vanilla_model_weights/
```

## 3. ColabFold 环境 `colabfold`（Python 3.13）

```bash
conda create -n colabfold python=3.13 -y
conda activate colabfold
pip install "colabfold[colabfold]@git+https://github.com/sokrypton/ColabFold"
# 或 conda: conda install -c conda-forge -c bioconda colabfold
# 权重下载: colabfold_batch 首次运行会自动下载到 ~/.cache/colabfold/params/
```

> ⚠️ 运行前必须设置（已在脚本中固定）：
> ```bash
> export XLA_PYTHON_CLIENT_PREALLOCATE=false
> export XLA_PYTHON_CLIENT_MEM_FRACTION=0.8
> ```

## 4. OpenMM/MD 环境 `md`（Python 3.13，CUDA 12.9）

```bash
# 注意：必须用 CUDA ≤ 13.2 的 openmm 构建（conda-forge 默认 13.5 会在老驱动上报
# CUDA_ERROR_UNSUPPORTED_PTX_VERSION）。用 cuda-version 12.9 强制选择对应构建：
conda create -n md --override-channels -c conda-forge \
    python=3.13 openmm pdbfixer 'cuda-version=12.9' -y
conda activate md
pip install mdtraj matplotlib
```

## 5. PyMOL 环境 `pymol`

```bash
conda create -n pymol --override-channels -c conda-forge pymol-open-source dssp -y
```

## 6. 路径约定

所有脚本假定：
- 项目根：`~/glp1r_project`
- RFdiffusion：`~/RFdiffusion`
- ProteinMPNN：`~/ProteinMPNN`
- conda：`~/miniconda3`

修改 `config.sh` 顶部的 `CONDA_BASE` / `RFDIFF_DIR` / `MPNN_DIR` 即可适配不同机器。
