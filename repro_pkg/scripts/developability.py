# -*- coding: utf-8 -*-
import math
from collections import Counter
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
font_manager.fontManager.addfont('/mnt/c/Windows/Fonts/simhei.ttf')
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams['font.family'] = 'SimHei'
plt.rcParams['axes.unicode_minus'] = False

BINDER = 'SSEAALEAATRAADAAAAAACAGLPPAECRRLYNAALGAVMELAGATEAGAFFRRS'

# ------- 基本理化性质 -------
from Bio.SeqUtils.ProtParam import ProteinAnalysis as PA
pa = PA(BINDER)
mw = pa.molecular_weight()
pI = pa.isoelectric_point()
gravy = pa.gravy()
instab = pa.instability_index()
aroma = pa.aromaticity()

# 净电荷 (pH 7)
pKa = dict(D=3.9, E=4.3, H=6.0, C=8.3, Y=10.1, K=10.5, R=12.5)
charge = 0
for a in BINDER:
    if a in 'DE':
        charge -= 1
    elif a in 'KR':
        charge += 1
    elif a == 'H':
        charge += 0.1
charge += 1  # N端
charge -= 1  # C端

# ------- 氨基酸组成 -------
comp = Counter(BINDER)

# ------- 疏水性 (Kyte-Doolittle) -------
KD = dict(A=1.8, R=-4.5, N=-3.5, D=-3.5, C=2.5, Q=-3.5, E=-3.5, G=-0.4, H=-3.2,
         I=4.5, L=3.8, K=-3.9, M=1.9, F=2.8, P=-1.6, S=-0.8, T=-0.7, W=-0.9,
         Y=-1.3, V=4.2)
hydro = [KD[a] for a in BINDER]

# ------- 聚集倾向扫描 (7 aa 滑动窗口平均疏水) -------
def agg_scan(seq, w=7):
    out = []
    for i in range(len(seq) - w + 1):
        avg = sum(KD[a] for a in seq[i:i+w]) / w
        out.append(avg)
    return out
agg = agg_scan(BINDER)
agg_x = np.arange(4, 4 + len(agg))  # 窗口中心位置

# ------- 螺旋疏水矩 (Eisenberg) -------
def hydrophobic_moment(seq, window=18):
    best = (0, 0)
    for i in range(len(seq) - window + 1):
        seg = seq[i:i+window]
        hx = sum(KD[a] * math.cos(math.radians(100 * j)) for j, a in enumerate(seg))
        hy = sum(KD[a] * math.sin(math.radians(100 * j)) for j, a in enumerate(seg))
        mu = math.sqrt(hx*hx + hy*hy) / window
        if mu > best[0]:
            best = (mu, i)
    return best

mu, mu_start = hydrophobic_moment(BINDER)

# ------- 二级结构 (从 DSSP) -------
DSSP = '/home/wangn/glp1r_project/output/05_refine/design_6_2/rank001.dssp'
lines = open(DSSP).read().splitlines()
hdr = next(i for i, l in enumerate(lines) if 'STRUCTURE' in l and 'RESIDUE' in l)
ssB = []
for l in lines[hdr+1:]:
    if not l.startswith(' ') or len(l) < 17:
        continue
    if l[13] not in 'ACDEFGHIKLMNPQRSTVWY':
        continue
    if l[11] == 'B':
        ssB.append(l[16])
helix = sum(1 for s in ssB if s in 'HGI')
helix_pct = helix / len(ssB) * 100

# ------- 输出文本 -------
print('=' * 60)
print('design_6_2 可开发性分析')
print('=' * 60)
print(f'分子量: {mw:.1f} Da (56 aa)')
print(f'等电点 pI: {pI:.2f}')
print(f'净电荷 (pH 7): {charge:+.1f}')
print(f'亲水性 GRAVY: {gravy:+.3f}  ({("亲水" if gravy < 0 else "疏水")})')
print(f'不稳定指数: {instab:.1f}  ({("不稳定" if instab > 40 else "稳定")}, 阈值40)')
print(f'芳香性: {aroma:.2f}')
print(f'α螺旋含量: {helix_pct:.0f}%')
print(f'最大螺旋疏水矩: {mu:.3f} (起于残基 {mu_start+1})')
print(f'半胱氨酸: 2 个 (CYS21, CYS29), SG 距离 2.25 Å -> 形成二硫键')
print(f'氨基酸组成 (top): {comp.most_common(5)}')
print()
print('聚集倾向扫描 (7aa 窗口平均疏水, >1.0 为疏水聚集危险区):')
hot = [(i+1, round(v, 2)) for i, v in enumerate(agg) if v > 1.0]
print('  危险窗口:', hot if hot else '无')
print(f'  全序列平均疏水: {sum(KD[a] for a in BINDER)/len(BINDER):+.2f}')

# ------- 图 -------
fig, axes = plt.subplots(3, 1, figsize=(9, 7.5), gridspec_kw=dict(hspace=0.55))
x = np.arange(1, len(BINDER)+1)

ax = axes[0]
ax.bar(x, hydro, color=['#e11d48' if h > 1.5 else ('#3b82c4' if h < -1.5 else '#9ca3af') for h in hydro])
ax.axhline(0, color='#334155', lw=0.8)
ax.set_title('(a) 逐残基疏水性 (Kyte-Doolittle)', fontsize=11, loc='left')
ax.set_ylabel('疏水性')
ax.tick_params(labelsize=7)
ax.set_xlim(0.5, 56.5)

ax = axes[1]
ax.plot(agg_x, agg, color='#e11d48', lw=1.4)
ax.axhline(1.0, color='#e11d48', ls='--', lw=0.9)
ax.fill_between(agg_x, agg, 1.0, where=np.array(agg) > 1.0, color='#e11d48', alpha=0.15)
ax.set_title('(b) 聚集倾向扫描 (7 aa 窗口平均疏水, 虚线=危险阈值)', fontsize=11, loc='left')
ax.set_ylabel('窗口平均疏水')
ax.tick_params(labelsize=7)
ax.set_xlim(0.5, 56.5)

ax = axes[2]
charges = []
for a in BINDER:
    charges.append(-1 if a in 'DE' else (1 if a in 'KR' else 0))
ax.bar(x, charges, color=['#22a06b' if c < 0 else ('#7c3aed' if c > 0 else '#d1d5db') for c in charges])
ax.set_title('(c) 带电残基分布 (蓝=碱性+, 绿=酸性-)', fontsize=11, loc='left')
ax.set_ylabel('电荷')
ax.set_xlabel('残基编号')
ax.tick_params(labelsize=7)
ax.set_ylim(-1.2, 1.2)
ax.set_xlim(0.5, 56.5)

fig.suptitle('design_6_2 可开发性分析 (理化性质与聚集风险评估)', fontsize=12, y=0.99)
plt.savefig('/home/wangn/glp1r_project/report/fig_developability.png', bbox_inches='tight', facecolor='white')
print()
print('图已保存: fig_developability.png')
