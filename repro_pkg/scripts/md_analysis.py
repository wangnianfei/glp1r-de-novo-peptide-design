# -*- coding: utf-8 -*-
"""MD 轨迹分析 (修正版): 每链独立叠加 + PBC 最小镜像距离"""
import numpy as np
import mdtraj as md
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
font_manager.fontManager.addfont('/mnt/c/Windows/Fonts/simhei.ttf')
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'SimHei'
plt.rcParams['axes.unicode_minus'] = False

DCD = '/home/wangn/glp1r_project/md/traj.dcd'
TOP = '/home/wangn/glp1r_project/md/final.pdb'
OUT = '/home/wangn/glp1r_project/report/'

print('加载轨迹 ...')
traj = md.load(DCD, top=TOP, stride=5)
prot = traj.topology.select('protein')
traj = traj.atom_slice(prot)
top = traj.topology
time_ns = traj.time / 1000.0

# 原子选择
bbA = top.select('chainid 0 and backbone')
bbB = top.select('chainid 1 and backbone')
caA = top.select('chainid 0 and name CA')
caB = top.select('chainid 1 and name CA')

def find_atoms(chain_idx, resseq, names):
    out = []
    for atom in top.atoms:
        if atom.residue.chain.index == chain_idx and atom.residue.resSeq == resseq and atom.name in names:
            out.append(atom.index)
    return out

# ---------------- 1. 每条链自身 RMSD ----------------
rmsd_A = md.rmsd(traj, traj, frame=0, atom_indices=bbA) * 10
rmsd_B = md.rmsd(traj, traj, frame=0, atom_indices=bbB) * 10
print(f'链A (ECD) 主链 RMSD: 均值 {rmsd_A.mean():.2f} ± {rmsd_A.std():.2f} Å, 末帧 {rmsd_A[-1]:.2f}')
print(f'链B (结合肽) 主链 RMSD: 均值 {rmsd_B.mean():.2f} ± {rmsd_B.std():.2f} Å, 末帧 {rmsd_B[-1]:.2f}')

# ---------------- 2. 每链 RMSF ----------------
rmsf_A = md.rmsf(traj, traj, frame=0, atom_indices=caA) * 10
rmsf_B = md.rmsf(traj, traj, frame=0, atom_indices=caB) * 10

# ---------------- 3. 界面最小距离 + 接触数 (PBC 最小镜像) ----------------
# 所有 CA-CA 对
pairs = [[i, j] for i in caA for j in caB]
d_ca = md.compute_distances(traj, pairs, periodic=True) * 10  # Å
min_dist = d_ca.min(axis=1)
ca_contacts = (d_ca < 8.0).sum(axis=1)  # CA 距离 < 8 Å 视为接触
print(f'\n链间最小 CA 距离: 首帧 {min_dist[0]:.2f} Å, 末帧 {min_dist[-1]:.2f} Å, 全程均值 {min_dist.mean():.2f} ± {min_dist.std():.2f}')
print(f'CA 接触对数 (<8 Å): 首帧 {ca_contacts[0]}, 末帧 {ca_contacts[-1]}, 均值 {ca_contacts.mean():.0f}')
print(f'全程保持接触(最小距离<8Å)的时间占比: {(min_dist < 8).mean()*100:.1f}%')

# ---------------- 4. 盐桥/氢键 (PBC) ----------------
salt_bridges = {
    'ARG12–GLU3': (find_atoms(0, 12, ['NH1', 'NH2']), find_atoms(1, 3, ['OE1', 'OE2'])),
    'ARG93–GLU48': (find_atoms(0, 93, ['NH1', 'NH2']), find_atoms(1, 48, ['OE1', 'OE2'])),
    'GLU40–THR47': (find_atoms(0, 40, ['OE1', 'OE2']), find_atoms(1, 47, ['OG1'])),
    'ASP39–GLU48': (find_atoms(0, 39, ['OD1', 'OD2']), find_atoms(1, 48, ['OE1', 'OE2'])),
}
sb_series = {}
print()
for name, (i1, i2) in salt_bridges.items():
    if len(i1) == 0 or len(i2) == 0:
        print(f'  {name}: 原子未找到 (i1={len(i1)}, i2={len(i2)})')
        continue
    dmin = np.full(traj.n_frames, 1e9)
    for a in i1:
        for b in i2:
            d = md.compute_distances(traj, [[a, b]], periodic=True) * 10
            dmin = np.minimum(dmin, d[:, 0])
    sb_series[name] = dmin
    formed = (dmin < 4.0).mean() * 100
    print(f'{name}: 距离 {dmin.mean():.2f} ± {dmin.std():.2f} Å, <4Å 占比 {formed:.0f}%')

# ================= 图 =================
fig, axes = plt.subplots(2, 2, figsize=(11, 8.5), gridspec_kw=dict(hspace=0.5, wspace=0.3))

ax = axes[0, 0]
ax.plot(time_ns, rmsd_A, color='#3b82c4', lw=1.2, label='链A (ECD)')
ax.plot(time_ns, rmsd_B, color='#e11d48', lw=1.2, label='链B (结合肽)')
ax.set_xlabel('时间 (ns)')
ax.set_ylabel('主链 RMSD (Å)')
ax.set_title('(a) 各链结构稳定性', fontsize=10, loc='left')
ax.legend(fontsize=8, frameon=False)
ax.tick_params(labelsize=8)
ax.set_ylim(0, 6)

ax = axes[0, 1]
ax.plot(time_ns, min_dist, color='#334155', lw=1.2)
ax.axhline(8.0, color='#e11d48', ls='--', lw=0.9)
ax.set_xlabel('时间 (ns)')
ax.set_ylabel('链间最小 CA 距离 (Å)')
ax.set_title('(b) 结合界面维持 (虚线=8 Å 阈值)', fontsize=10, loc='left')
ax.tick_params(labelsize=8)

ax = axes[1, 0]
colors = ['#f59e0b', '#e11d48', '#7c3aed', '#0ea5e9']
for (name, s), c in zip(sb_series.items(), colors):
    ax.plot(time_ns, s, color=c, lw=1.0, label=name)
ax.axhline(4.0, color='gray', lw=0.6, ls=':')
ax.set_xlabel('时间 (ns)')
ax.set_ylabel('盐桥/氢键距离 (Å)')
ax.set_title('(c) 关键极性相互作用', fontsize=10, loc='left')
ax.legend(fontsize=7, frameon=False)
ax.tick_params(labelsize=8)
ax.set_ylim(0, 15)

ax = axes[1, 1]
ax.plot(np.arange(1, len(rmsf_A)+1), rmsf_A, color='#3b82c4', lw=1.0, label='链A (ECD)')
ax.plot(np.arange(1, len(rmsf_B)+1), rmsf_B, color='#e11d48', lw=1.1, label='链B (结合肽)')
ax.set_xlabel('链内残基序号')
ax.set_ylabel('RMSF (Å)')
ax.set_title('(d) 残基柔性', fontsize=10, loc='left')
ax.legend(fontsize=8, frameon=False)
ax.tick_params(labelsize=8)
ax.set_ylim(0, 5)

fig.suptitle('design_6_2 复合物 100 ns MD 分析', fontsize=12, y=0.99)
plt.savefig(OUT + 'fig_md.png', bbox_inches='tight', facecolor='white')
print('\n图已保存: fig_md.png')
