import json, math
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
font_manager.fontManager.addfont('/mnt/c/Windows/Fonts/simhei.ttf')
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams['font.family'] = 'SimHei'
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 150

OUT = '/home/wangn/glp1r_project/report/'
DSSP = '/home/wangn/glp1r_project/output/05_refine/design_6_2/rank001.dssp'
SCORES = '/home/wangn/glp1r_project/output/05_refine/design_6_2/design_6_2_scores_rank_001_alphafold2_multimer_v3_model_2_seed_000.json'
PDB = '/home/wangn/glp1r_project/output/05_refine/design_6_2/design_6_2_unrelaxed_rank_001_alphafold2_multimer_v3_model_2_seed_000.pdb'

TARGET = 'TVSLWETVQKWREYRRQCQRSLTEDPPPATDLFCNRTFDEYACWPDGEPGSFVNVSCPWYLPWASSVPQGHVYRFCTAEGLWLQKDNSSLPWRDLSECEE'
BINDER = 'SSEAALEAATRAADAAAAAACAGLPPAECRRLYNAALGAVMELAGATEAGAFFRRS'

# ---------- 1. DSSP 解析 ----------
lines = open(DSSP).read().splitlines()
hdr = next(i for i, l in enumerate(lines) if 'STRUCTURE' in l and 'RESIDUE' in l)
recs = []
for l in lines[hdr + 1:]:
    if not l.startswith(' '):
        continue
    if len(l) < 17:
        continue
    aa = l[13]
    if aa not in 'ACDEFGHIKLMNPQRSTVWY':
        continue
    recs.append((l[11], l[6:10].strip(), aa, l[16]))
SSA = [r[3] for r in recs if r[0] == 'A']
SSB = [r[3] for r in recs if r[0] == 'B']

# ---------- 2. pLDDT ----------
d = json.load(open(SCORES))
plddt = list(d['plddt'])
plddtA = plddt[:100]
plddtB = plddt[100:]

# ---------- 3. 接触矩阵 (重原子最小距离) ----------
def parse_pdb(p):
    at = defaultdict(list)
    for line in open(p):
        if line.startswith('ATOM'):
            at[line[21]].append((int(line[22:26]), float(line[30:38]), float(line[38:46]), float(line[46:54])))
    return at

at = parse_pdb(PDB)

def resid_coords(chain):
    dd = defaultdict(list)
    for rn, x, y, z in at[chain]:
        dd[rn].append((x, y, z))
    return dd

ca = resid_coords('A')
cb = resid_coords('B')
Ares = sorted(ca)
Bres = sorted(cb)

def mindist(la, lb):
    m = 1e9
    for xa, ya, za in la:
        for xb, yb, zb in lb:
            m = min(m, math.dist((xa, ya, za), (xb, yb, zb)))
    return m

CM = np.full((len(Ares), len(Bres)), 15.0)
for i, ra in enumerate(Ares):
    for j, rb in enumerate(Bres):
        CM[i, j] = mindist(ca[ra], cb[rb])
CM = np.clip(CM, 0, 10)

# ---------- 氨基酸配色 ----------
def aa_color(a):
    if a in 'AVILMFYW':
        return '#3b82c4'   # 疏水
    if a in 'STNQ':
        return '#22a06b'   # 极性
    if a in 'DE':
        return '#e11d48'   # 酸性(-)
    if a in 'KRH':
        return '#7c3aed'   # 碱性(+)
    if a == 'C':
        return '#f5b700'   # 半胱氨酸
    if a == 'G':
        return '#9ca3af'   # 甘氨酸
    if a == 'P':
        return '#f97316'   # 脯氨酸
    return '#cccccc'

# ================= 图1: 方法流程图 =================
fig, ax = plt.subplots(figsize=(11, 3.4))
steps = [
    ('步骤0\n目标准备', '00_fetch_target.py\n3IOL ECD + 17 热点', '#64748b'),
    ('步骤1\n骨架生成', 'RFdiffusion\n(反向扩散, 50步)', '#3b82c4'),
    ('步骤2\n序列设计', 'ProteinMPNN\n(v_48_020)', '#22a06b'),
    ('步骤3\n结构预测', 'ColabFold\n(AF2-multimer_v3)', '#e11d48'),
    ('步骤4\n过滤排序', '04_filter_rank.py\nipTM/pLDDT阈值', '#f97316'),
]
for i, (t, sub, c) in enumerate(steps):
    x = i * 2.2
    ax.add_patch(plt.Rectangle((x, 0.9), 1.7, 1.4, fc=c, ec='none', alpha=0.9))
    ax.text(x + 0.85, 1.78, t, ha='center', va='center', fontsize=11, color='white', fontweight='bold')
    ax.text(x + 0.85, 1.35, sub, ha='center', va='center', fontsize=7.5, color='white')
    if i < 4:
        ax.annotate('', xy=(x + 1.85, 1.6), xytext=(x + 1.7, 1.6),
                    arrowprops=dict(arrowstyle='-|>', color='#334155', lw=1.6))
ax.set_xlim(-0.3, 11.3)
ax.set_ylim(0.3, 2.4)
ax.axis('off')
ax.text(5.4, 0.05, '图1  去新结合肽设计工作流 (de novo binder design pipeline)', ha='center', fontsize=10, color='#334155')
plt.tight_layout()
plt.savefig(OUT + 'fig_workflow.png', bbox_inches='tight', facecolor='white')
plt.close()

# ================= 图2: 一级结构 =================
fig, axes = plt.subplots(2, 1, figsize=(11, 5.2), gridspec_kw=dict(hspace=0.45))
for ax, seq, ss, title, nchain in [
    (axes[0], TARGET, SSA, '链 A — GLP-1R 胞外域 ECD (100 aa)', 'A'),
    (axes[1], BINDER, SSB, '链 B — de novo 结合肽 design_6_2 (56 aa)', 'B')]:
    for i, a in enumerate(seq):
        ax.add_patch(plt.Rectangle((i, 0), 1, 1, fc=aa_color(a), ec='white', lw=0.4))
        if i % 5 == 0:
            ax.text(i + 0.5, -0.42, str(i + 1), ha='center', va='top', fontsize=5.5, color='#64748b')
    if nchain == 'A':
        iface = [2, 3, 4, 5, 7, 8, 11, 12, 39, 40, 41, 60, 61, 62, 63, 90, 93, 95, 98, 99, 100]
    else:
        iface = [3, 6, 7, 10, 11, 13, 14, 30, 33, 34, 36, 37, 40, 41, 44, 45, 46, 47, 48, 49, 52, 53, 55, 56]
    for r in iface:
        ax.plot(r - 0.5, -0.18, marker='v', ms=5, color='#e11d48', clip_on=False)
    ax.set_xlim(0, len(seq))
    ax.set_ylim(-0.65, 1.2)
    ax.set_title(title, fontsize=10, loc='left', color='#111827')
    ax.axis('off')

from matplotlib.patches import Patch
legend_els = [Patch(fc=aa_color(a), label=l) for a, l in [
    ('A', '疏水 A/V/I/L/M/F/Y/W'), ('S', '极性 S/T/N/Q'), ('D', '酸性 D/E'),
    ('K', '碱性 K/R/H'), ('C', '半胱氨酸 C'), ('G', '甘氨酸 G'), ('P', '脯氨酸 P')]]
axes[0].legend(handles=legend_els, loc='upper right', fontsize=6.5, ncol=4, frameon=False)
axes[0].text(102, -0.18, '▼ 界面残基', fontsize=6.5, color='#e11d48', va='center')
fig.suptitle('图2  一级结构（氨基酸序列）与界面残基', fontsize=11, y=0.98)
plt.savefig(OUT + 'fig_sequence.png', bbox_inches='tight', facecolor='white')
plt.close()

# ================= 图3: 二级结构 =================
def ss_color(s):
    return {'H': '#e11d48', 'G': '#e11d48', 'I': '#e11d48',
            'E': '#f5b700', 'B': '#f5b700', 'T': '#22a06b',
            'S': '#9ca3af', ' ': '#d1d5db'}.get(s, '#d1d5db')

fig, axes = plt.subplots(2, 1, figsize=(11, 4.6), gridspec_kw=dict(hspace=0.4))
for ax, seq, ss, title in [(axes[0], TARGET, SSA, '链 A — GLP-1R ECD'),
                           (axes[1], BINDER, SSB, '链 B — design_6_2')]:
    for i, (a, s) in enumerate(zip(seq, ss)):
        ax.add_patch(plt.Rectangle((i, 0), 1, 1, fc=ss_color(s), ec='white', lw=0.3))
    ax.set_xlim(0, len(seq))
    ax.set_ylim(0, 1)
    ax.axis('off')
    ax.set_title(title + '  (红=α螺旋  黄=β折叠  绿=转角  灰=无规卷曲)', fontsize=9, loc='left')
    runs = []
    start = 0
    for i in range(1, len(ss) + 1):
        if i == len(ss) or ss[i] != ss[start]:
            runs.append((start, i - 1, ss[start]))
            start = i
    for a, b, s in runs:
        c = 'α' if s in 'HGI' else ('β' if s in 'EB' else ('T' if s == 'T' else 'C'))
        if s in 'HGI' or s == 'E':
            ax.text((a + b) / 2 + 0.5, 1.15, f'{c}({a+1}-{b+1})', ha='center', fontsize=6, color='#334155')
fig.suptitle('图3  二级结构（DSSP 指认）', fontsize=11, y=0.98)
plt.savefig(OUT + 'fig_ss.png', bbox_inches='tight', facecolor='white')
plt.close()

# ================= 图4: 接触图 + pLDDT =================
fig = plt.figure(figsize=(11, 5))
gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.35)
ax1 = fig.add_subplot(gs[0])
im = ax1.imshow(CM, cmap='RdYlBu_r', aspect='auto', vmin=0, vmax=10, interpolation='nearest')
ax1.set_xlabel('结合肽 (链 B) 残基编号', fontsize=9)
ax1.set_ylabel('目标 ECD (链 A) 残基编号', fontsize=9)
ax1.set_title('链 A–B 界面接触图（重原子最小距离, 埃）', fontsize=10)
ax1.set_xticks(np.arange(0, len(Bres), 5))
ax1.set_xticklabels([str(Bres[i]) for i in range(0, len(Bres), 5)], fontsize=6)
ax1.set_yticks(np.arange(0, len(Ares), 5))
ax1.set_yticklabels([str(Ares[i]) for i in range(0, len(Ares), 5)], fontsize=6)
cb = fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.03)
cb.ax.tick_params(labelsize=6)
ax2 = fig.add_subplot(gs[1])
x = np.arange(1, 157)
ax2.plot(x[:100], plddtA, lw=1.2, color='#3b82c4', label='链 A (ECD)')
ax2.plot(x[100:], plddtB, lw=1.2, color='#e11d48', label='链 B (结合肽)')
ax2.axhline(70, color='#9ca3af', ls='--', lw=0.8)
ax2.text(3, 71.5, 'pLDDT=70', fontsize=6, color='#64748b')
ax2.axhline(90, color='#22a06b', ls='--', lw=0.8)
ax2.text(3, 91, 'pLDDT=90', fontsize=6, color='#22a06b')
ax2.set_xlabel('残基序号 (1–100: 链A, 101–156: 链B)', fontsize=8)
ax2.set_ylabel('pLDDT', fontsize=9)
ax2.set_title('逐残基结构置信度 pLDDT', fontsize=10)
ax2.set_ylim(30, 102)
ax2.tick_params(labelsize=7)
ax2.legend(fontsize=7, frameon=False)
fig.suptitle('图4  界面接触图与结构置信度', fontsize=11, y=0.98)
plt.savefig(OUT + 'fig_contact_plddt.png', bbox_inches='tight', facecolor='white')
plt.close()

print('matplotlib 图完成: fig_workflow.png, fig_sequence.png, fig_ss.png, fig_contact_plddt.png')
