#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Comprehensive reanalysis of GLP-1R de novo peptide design campaign."""

import os, sys, json, glob, math, struct, csv, re
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, "repro_pkg")
OUT = os.path.join(ROOT, "analysis")
os.makedirs(OUT, exist_ok=True)

AA3TO1 = {
    'ALA':'A','ARG':'R','ASN':'N','ASP':'D','CYS':'C','CYX':'C',
    'GLN':'Q','GLU':'E','GLY':'G','HIS':'H','HID':'H','HIE':'H','HIP':'H',
    'ILE':'I','LEU':'L','LYS':'K','MET':'M','PHE':'F','PRO':'P',
    'SER':'S','THR':'T','TRP':'W','TYR':'Y','VAL':'V'
}

KD = dict(A=1.8, R=-4.5, N=-3.5, D=-3.5, C=2.5, Q=-3.5, E=-3.5, G=-0.4, H=-3.2,
          I=4.5, L=3.8, K=-3.9, M=1.9, F=2.8, P=-1.6, S=-0.8, T=-0.7, W=-0.9,
          Y=-1.3, V=4.2)

MW_RES = dict(
    A=71.0788, R=156.1875, N=114.1038, D=115.0886, C=103.1388,
    E=129.1155, Q=128.1307, G=57.0519, H=137.1411, I=113.1594,
    L=113.1594, K=128.1741, M=131.1926, F=147.1766, P=97.1167,
    S=87.0782, T=101.1051, W=186.2132, Y=163.1760, V=99.1326
)

VDW_RAD = {'C': 1.70, 'N': 1.55, 'O': 1.52, 'S': 1.80, 'H': 1.20}

def parse_pdb_atoms(path, protein_only=True, heavy_only=False):
    atoms = []
    with open(path) as f:
        for line in f:
            if not line.startswith("ATOM"):
                continue
            name = line[12:16].strip()
            resname = line[17:20].strip()
            chain = line[21].strip() or "A"
            resseq = int(line[22:26])
            x = float(line[30:38])
            y = float(line[38:46])
            z = float(line[46:54])
            bfac = float(line[60:66]) if len(line) >= 66 and line[60:66].strip() else 0.0
            elem = line[76:78].strip() if len(line) >= 78 else ""
            if not elem:
                elem = re.sub(r'[^A-Za-z]', '', name)[0]
            if protein_only and resname not in AA3TO1:
                continue
            if heavy_only and (elem == 'H' or name.startswith('H')):
                continue
            atoms.append(dict(name=name, resname=resname, aa=AA3TO1.get(resname, 'X'),
                              chain=chain, resseq=resseq, xyz=np.array([x, y, z], dtype=np.float64),
                              bfac=bfac, elem=elem))
    return atoms

def get_chain_seq(atoms, chain):
    res = {}
    for a in atoms:
        if a['chain'] == chain:
            res[a['resseq']] = a['aa']
    return ''.join(res[k] for k in sorted(res)), sorted(res)

def kabsch_rmsd(P, Q):
    """Align P onto Q and return RMSD and aligned P."""
    cP = P.mean(axis=0)
    cQ = Q.mean(axis=0)
    P0 = P - cP
    Q0 = Q - cQ
    H = P0.T @ Q0
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1.0, 1.0, d])
    R = Vt.T @ D @ U.T
    P_rot = P0 @ R.T + cQ
    diff = P_rot - Q
    rmsd = math.sqrt((diff * diff).sum() / len(P))
    return rmsd, R, cP, cQ, P_rot

def calc_sasa_shrake_rupley(coords, radii, probe=1.4, n_sphere=92):
    """Fast vectorized Shrake-Rupley SASA in pure NumPy."""
    # Golden spiral sphere points
    idx = np.arange(n_sphere, dtype=np.float64) + 0.5
    phi = np.arccos(1 - 2 * idx / n_sphere)
    theta = np.pi * (1 + 5**0.5) * idx
    pts = np.stack([np.sin(phi)*np.cos(theta), np.sin(phi)*np.sin(theta), np.cos(phi)], axis=1)
    r_eff = radii + probe
    n = len(coords)
    sasa = np.zeros(n, dtype=np.float64)
    # Pairwise distance matrix
    diff = coords[:, None, :] - coords[None, :, :]
    dist2 = np.sum(diff * diff, axis=2)
    r_sum = r_eff[:, None] + r_eff[None, :]
    nbr_mask = (dist2 < r_sum * r_sum) & (dist2 > 1e-8)
    for i in range(n):
        nbrs = np.where(nbr_mask[i])[0]
        if len(nbrs) == 0:
            sasa[i] = 4.0 * math.pi * r_eff[i]**2
            continue
        sp = coords[i] + r_eff[i] * pts  # (n_sphere, 3)
        d2 = np.sum((sp[:, None, :] - coords[nbrs][None, :, :])**2, axis=2)
        covered = np.any(d2 < (r_eff[nbrs]**2)[None, :], axis=1)
        frac = np.mean(~covered)
        sasa[i] = 4.0 * math.pi * (r_eff[i]**2) * frac
    return sasa

def net_charge_at_ph(seq, ph=7.4):
    # Standard EMBOSS / ExPASy pKa
    pka_nterm = 8.6
    pka_cterm = 3.6
    pos = {'K': 10.8, 'R': 12.5, 'H': 6.5}
    neg = {'D': 3.9, 'E': 4.1, 'C': 8.5, 'Y': 10.1}
    q = 1.0 / (1.0 + 10**(ph - pka_nterm)) - 1.0 / (1.0 + 10**(pka_cterm - ph))
    for a in seq:
        if a in pos:
            q += 1.0 / (1.0 + 10**(ph - pos[a]))
        elif a in neg:
            q -= 1.0 / (1.0 + 10**(neg[a] - ph))
    return q

def calc_pI(seq):
    lo, hi = 0.0, 14.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if net_charge_at_ph(seq, mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

def calc_mw(seq, n_disulfides=0):
    return sum(MW_RES[a] for a in seq) + 18.01528 - 2.01588 * n_disulfides

def calc_hydrophobic_moment(seq, window=18, angle=100.0):
    best = (0.0, 0)
    w = min(window, len(seq))
    for i in range(len(seq) - w + 1):
        seg = seq[i:i+w]
        hx = sum(KD[a] * math.cos(math.radians(angle * j)) for j, a in enumerate(seg))
        hy = sum(KD[a] * math.sin(math.radians(angle * j)) for j, a in enumerate(seg))
        mu = math.sqrt(hx*hx + hy*hy) / w
        if mu > best[0]:
            best = (mu, i + 1)
    return best

def calc_aliphatic_index(seq):
    n = len(seq)
    xa = 100.0 * seq.count('A') / n
    xv = 100.0 * seq.count('V') / n
    xi = 100.0 * seq.count('I') / n
    xl = 100.0 * seq.count('L') / n
    return xa + 2.9 * xv + 3.9 * (xi + xl)

def calc_agg_scan(seq, w=7):
    return [(i + (w//2) + 1, sum(KD[a] for a in seq[i:i+w]) / w) for i in range(len(seq) - w + 1)]

def calc_helix_fraction_by_dihedral(atoms, chain):
    """Simple phi/psi + i->i+4 O-N H-bond helix detector."""
    res_atoms = defaultdict(dict)
    for a in atoms:
        if a['chain'] == chain:
            res_atoms[a['resseq']][a['name']] = a['xyz']
    rids = sorted(res_atoms)
    # Check i -> i+4 C=O ... N H-bond (< 3.5 Å)
    helix_set = set()
    for idx in range(len(rids) - 4):
        r1, r5 = rids[idx], rids[idx+4]
        if 'O' in res_atoms[r1] and 'N' in res_atoms[r5]:
            d = np.linalg.norm(res_atoms[r1]['O'] - res_atoms[r5]['N'])
            if d < 3.55:
                for k in range(idx+1, idx+4):
                    helix_set.add(rids[k])
                helix_set.add(r1)
                helix_set.add(r5)
    return len(helix_set), len(rids), sorted(helix_set)

def analyze_complex_interface(pdb_path, chainA='A', chainB='B', label='complex'):
    atoms = parse_pdb_atoms(pdb_path, protein_only=True, heavy_only=True)
    atA = [a for a in atoms if a['chain'] == chainA]
    atB = [a for a in atoms if a['chain'] == chainB]
    seqA, ridsA = get_chain_seq(atoms, chainA)
    seqB, ridsB = get_chain_seq(atoms, chainB)

    # Group by residue
    resA = defaultdict(list)
    resB = defaultdict(list)
    for a in atA: resA[a['resseq']].append(a)
    for a in atB: resB[a['resseq']].append(a)

    # Heavy atom minimum distance matrix
    CM = np.zeros((len(ridsA), len(ridsB)), dtype=np.float64)
    pairs_5A = []
    salt_bridges = []
    hbonds = []
    hydrophobic = []
    arom_pairs = []

    for i, ra in enumerate(ridsA):
        coordsA = np.array([a['xyz'] for a in resA[ra]])
        rnA = resA[ra][0]['resname']
        for j, rb in enumerate(ridsB):
            coordsB = np.array([a['xyz'] for a in resB[rb]])
            rnB = resB[rb][0]['resname']
            dmat = np.sqrt(np.sum((coordsA[:, None, :] - coordsB[None, :, :])**2, axis=2))
            md = float(dmat.min())
            CM[i, j] = md
            if md < 5.0:
                pairs_5A.append((ra, rnA, rb, rnB, round(md, 2)))
            # Check specific polar interactions
            for ia, aa in enumerate(resA[ra]):
                for ib, ab in enumerate(resB[rb]):
                    d = float(dmat[ia, ib])
                    # Salt bridge: sidechain charged N <-> O < 4.0 Å
                    is_posA = (rnA in ('ARG','LYS') and aa['name'] in ('NH1','NH2','NE','NZ'))
                    is_negA = (rnA in ('ASP','GLU') and aa['name'] in ('OD1','OD2','OE1','OE2'))
                    is_posB = (rnB in ('ARG','LYS') and ab['name'] in ('NH1','NH2','NE','NZ'))
                    is_negB = (rnB in ('ASP','GLU') and ab['name'] in ('OD1','OD2','OE1','OE2'))
                    if d < 4.0 and ((is_posA and is_negB) or (is_negA and is_posB)):
                        salt_bridges.append((f"{rnA}{ra}:{aa['name']}", f"{rnB}{rb}:{ab['name']}", round(d, 2)))
                    # H-bond proxy: N/O <-> N/O < 3.5 Å (excluding same-charge repulsion)
                    elif d < 3.5 and aa['elem'] in ('N','O') and ab['elem'] in ('N','O'):
                        if not ((is_negA and is_negB) or (is_posA and is_posB)):
                            hbonds.append((f"{rnA}{ra}:{aa['name']}", f"{rnB}{rb}:{ab['name']}", round(d, 2)))
                    # Hydrophobic C-C < 4.2 Å
                    if d < 4.2 and aa['elem'] == 'C' and ab['elem'] == 'C' and rnA in ('ALA','VAL','ILE','LEU','MET','PHE','TRP','TYR','PRO') and rnB in ('ALA','VAL','ILE','LEU','MET','PHE','TRP','TYR','PRO'):
                        hydrophobic.append((f"{rnA}{ra}", f"{rnB}{rb}", round(d, 2)))
                    if d < 4.5 and aa['elem'] == 'C' and ab['elem'] == 'C' and rnA in ('PHE','TRP','TYR','HIS') and rnB in ('PHE','TRP','TYR','HIS'):
                        arom_pairs.append((f"{rnA}{ra}", f"{rnB}{rb}", round(d, 2)))

    # Deduplicate residue-pair interactions keeping shortest distance
    def best_per_respair(lst, split_atom=True):
        best = {}
        for a, b, d in lst:
            ka = a.split(':')[0] if split_atom else a
            kb = b.split(':')[0] if split_atom else b
            k = (ka, kb)
            if k not in best or d < best[k][2]:
                best[k] = (a, b, d)
        return sorted(best.values(), key=lambda x: x[2])

    sb_clean = best_per_respair(salt_bridges, True)
    hb_clean = best_per_respair(hbonds, True)
    # Remove salt bridges from hbonds list
    sb_res = set((a.split(':')[0], b.split(':')[0]) for a, b, _ in sb_clean)
    hb_only = [x for x in hb_clean if (x[0].split(':')[0], x[1].split(':')[0]) not in sb_res]
    hp_clean = best_per_respair(hydrophobic, False)
    ar_clean = best_per_respair(arom_pairs, False)

    # Buried surface area (BSA = 0.5 * (SASA_A + SASA_B - SASA_AB))
    cA = np.array([a['xyz'] for a in atA])
    rA = np.array([VDW_RAD.get(a['elem'], 1.7) for a in atA])
    cB = np.array([a['xyz'] for a in atB])
    rB = np.array([VDW_RAD.get(a['elem'], 1.7) for a in atB])
    cAB = np.vstack([cA, cB])
    rAB = np.concatenate([rA, rB])

    sasa_A = float(calc_sasa_shrake_rupley(cA, rA).sum())
    sasa_B = float(calc_sasa_shrake_rupley(cB, rB).sum())
    sasa_AB = float(calc_sasa_shrake_rupley(cAB, rAB).sum())
    bsa_total = sasa_A + sasa_B - sasa_AB  # total buried surface (both sides)
    bsa_half = 0.5 * bsa_total             # standard interface area (one-sided)

    iface_A = sorted(set(p[0] for p in pairs_5A))
    iface_B = sorted(set(p[2] for p in pairs_5A))

    # Disulfide bonds (SG-SG < 2.5 Å)
    cys_sg = [a for a in atoms if a['resname'] in ('CYS','CYX') and a['name'] == 'SG']
    disulfides = []
    for i in range(len(cys_sg)):
        for j in range(i+1, len(cys_sg)):
            d = float(np.linalg.norm(cys_sg[i]['xyz'] - cys_sg[j]['xyz']))
            if d < 2.8:
                disulfides.append((f"{cys_sg[i]['chain']}:CYS{cys_sg[i]['resseq']}",
                                   f"{cys_sg[j]['chain']}:CYS{cys_sg[j]['resseq']}", round(d, 2)))

    n_helB, n_totB, hel_ridsB = calc_helix_fraction_by_dihedral(atoms, chainB)

    return dict(
        label=label, seqA=seqA, seqB=seqB, lenA=len(ridsA), lenB=len(ridsB),
        ridsA=ridsA, ridsB=ridsB, CM=CM,
        n_pairs_5A=len(pairs_5A), iface_A=iface_A, iface_B=iface_B,
        salt_bridges=sb_clean, hbonds=hb_only,
        n_hydrophobic_pairs=len(hp_clean), top_hydrophobic=hp_clean[:12],
        aromatic_pairs=ar_clean,
        sasa_A=round(sasa_A, 1), sasa_B=round(sasa_B, 1), sasa_AB=round(sasa_AB, 1),
        bsa_total=round(bsa_total, 1), bsa_interface=round(bsa_half, 1),
        disulfides=disulfides,
        helix_B_est=f"{n_helB}/{n_totB} ({100*n_helB/n_totB:.1f}%)"
    )

# =========================================================================
# 1. CAMPAIGN SCREENING DATA (Batch 1, Batch 2, MSA recheck, Variants, Confirm)
# =========================================================================
print("[1/5] Parsing campaign screening results ...")
# Parse all score jsons in output/results
res_scores = []
for jf in sorted(glob.glob(f"{BASE}/output/results/*_scores_rank_001_*.json")):
    bn = os.path.basename(jf)
    name = bn.split("_scores_rank_001_")[0]
    d = json.load(open(jf))
    plddt = d['plddt']
    iptm = d.get('iptm', None)
    ptm = d.get('ptm', None)
    # Determine length of binder (total - 100)
    blen = len(plddt) - 100
    b_plddt = float(np.mean(plddt[100:])) if blen > 0 else float(np.mean(plddt))
    c_plddt = float(np.mean(plddt))
    if name.startswith("design_6_nocys"):
        group = "NoCys_test"
    elif name.startswith("ctrl_"):
        group = "Control_MSA"
    elif re.match(r'^design_[0-9]_', name):
        group = "Batch1_single"
    elif re.match(r'^design_[1-9][0-9]{2}_', name):
        group = "Batch2_screen"
    else:
        group = "Other"
    res_scores.append(dict(name=name, group=group, binder_len=blen,
                           iptm=iptm, ptm=ptm, binder_plddt=round(b_plddt, 2),
                           complex_plddt=round(c_plddt, 2)))

with open(f"{OUT}/all_results_scores.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=['name','group','binder_len','iptm','ptm','binder_plddt','complex_plddt'])
    w.writeheader()
    w.writerows(res_scores)

grp_counts = Counter(r['group'] for r in res_scores)
print("  output/results breakdown:", dict(grp_counts))

# Parse design_6_2 5-model MSA refinement
d62_models = []
for jf in sorted(glob.glob(f"{BASE}/output/design_6_2/*_scores_rank_*.json")):
    bn = os.path.basename(jf)
    m_rank = re.search(r'rank_(\d+)', bn).group(1)
    m_mod = re.search(r'model_(\d+)', bn).group(1)
    d = json.load(open(jf))
    plddt = d['plddt']
    pae = np.array(d['pae'])
    # Inter-chain mean PAE
    inter_pae = 0.5 * (pae[:100, 100:].mean() + pae[100:, :100].mean())
    d62_models.append(dict(
        rank=int(m_rank), model=int(m_mod),
        iptm=round(d['iptm'], 4), ptm=round(d['ptm'], 4),
        complex_plddt=round(float(np.mean(plddt)), 2),
        ecd_plddt=round(float(np.mean(plddt[:100])), 2),
        binder_plddt=round(float(np.mean(plddt[100:])), 2),
        inter_pae=round(float(inter_pae), 2)
    ))
print("  design_6_2 5-model refinement:", d62_models)

# Parse confirm results (F16W, F16Y, mpnn_13T_16W_28L_31K)
confirm_models = []
for jf in sorted(glob.glob(f"{BASE}/output/confirm/results/*_scores_rank_001_*.json")):
    bn = os.path.basename(jf)
    name = bn.split("_scores_rank_001_")[0]
    d = json.load(open(jf))
    plddt = d['plddt']
    pae = np.array(d['pae'])
    inter_pae = 0.5 * (pae[:100, 100:].mean() + pae[100:, :100].mean())
    confirm_models.append(dict(
        name=name, iptm=round(d['iptm'], 4), ptm=round(d['ptm'], 4),
        complex_plddt=round(float(np.mean(plddt)), 2),
        ecd_plddt=round(float(np.mean(plddt[:100])), 2),
        binder_plddt=round(float(np.mean(plddt[100:])), 2),
        inter_pae=round(float(inter_pae), 2)
    ))
print("  confirm_models:", confirm_models)

# Save pLDDT and PAE for design_6_2 rank_001 and confirm_F16W rank_001
d62_r1 = json.load(open(f"{BASE}/output/design_6_2/design_6_2_scores_rank_001_alphafold2_multimer_v3_model_2_seed_000.json"))
f16w_r1 = json.load(open(f"{BASE}/output/confirm/results/confirm_F16W_scores_rank_001_alphafold2_multimer_v3_model_1_seed_000.json"))
wt172_r1 = json.load(open(f"{BASE}/output/cf_results/opt_PARENT_scores_rank_001_alphafold2_multimer_v3_model_1_seed_000.json"))
mpnn4_r1 = json.load(open(f"{BASE}/output/confirm/results/confirm_mpnn_13T_16W_28L_31K_scores_rank_001_alphafold2_multimer_v3_model_1_seed_000.json"))

np.savetxt(f"{OUT}/pae_design_6_2.csv", np.array(d62_r1['pae']), delimiter=",", fmt="%.2f")
np.savetxt(f"{OUT}/pae_F16W.csv", np.array(f16w_r1['pae']), delimiter=",", fmt="%.2f")

with open(f"{OUT}/plddt_comparison.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(['system','chain','resseq','plddt'])
    for sysname, obj in [('design_6_2', d62_r1), ('design_172_3', wt172_r1), ('F16W', f16w_r1), ('mpnn_4mut', mpnn4_r1)]:
        for i, v in enumerate(obj['plddt']):
            ch = 'A' if i < 100 else 'B'
            rn = (i + 1) if i < 100 else (i - 99)
            w.writerow([sysname, ch, rn, round(v, 2)])

# =========================================================================
# 2. 3D STRUCTURAL & INTERFACE ANALYSIS + NATIVE GLP-1 COMPARISON
# =========================================================================
print("[2/5] Analyzing 3D structures, interfaces, BSA, and native GLP-1 overlap ...")
# Native GLP-1R ECD + native GLP-1
nat_ecd_atoms = parse_pdb_atoms(f"{BASE}/targets/glp1r_ecd.pdb", heavy_only=True)
nat_pep_atoms = parse_pdb_atoms(f"{BASE}/targets/glp1_peptide.pdb", heavy_only=True)
# Combine native into temp PDB to run same analyzer
nat_tmp = f"{OUT}/native_glp1_ecd.pdb"
with open(nat_tmp, "w") as out:
    for fn, ch in [(f"{BASE}/targets/glp1r_ecd.pdb", "A"), (f"{BASE}/targets/glp1_peptide.pdb", "B")]:
        for line in open(fn):
            if line.startswith("ATOM"):
                out.write(line[:21] + ch + line[22:])
        out.write("TER\n")

# Analyze all complexes
complex_paths = {
    'native_GLP1': nat_tmp,
    'design_6_2': f"{BASE}/output/design_6_2/design_6_2_unrelaxed_rank_001_alphafold2_multimer_v3_model_2_seed_000.pdb",
    'design_172_3': f"{BASE}/output/cf_results/opt_PARENT_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb",
    'F16W': f"{BASE}/output/confirm/results/confirm_F16W_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb",
    'F16Y': f"{BASE}/output/confirm/results/confirm_F16Y_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb",
    'mpnn_4mut': f"{BASE}/output/confirm/results/confirm_mpnn_13T_16W_28L_31K_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb",
}

HOTSPOTS = [1,2,3,4,7,8,11,39,40,41,60,61,62,63,93,95,100]

# Native ECD CA coordinates for RMSD alignment
nat_caA = np.array([a['xyz'] for a in parse_pdb_atoms(nat_tmp, heavy_only=True) if a['chain']=='A' and a['name']=='CA'])

iface_summary = {}
for name, p in complex_paths.items():
    res = analyze_complex_interface(p, label=name)
    # Save contact matrix for design_6_2 and F16W and native
    if name in ('design_6_2', 'F16W', 'native_GLP1'):
        np.savetxt(f"{OUT}/cm_{name}.csv", res['CM'], delimiter=",", fmt="%.2f")
    # Align ECD CA onto native ECD
    caA = np.array([a['xyz'] for a in parse_pdb_atoms(p, heavy_only=True) if a['chain']=='A' and a['name']=='CA'])
    ecd_rmsd = None
    if len(caA) == len(nat_caA):
        ecd_rmsd, _, _, _, _ = kabsch_rmsd(caA, nat_caA)
        ecd_rmsd = round(ecd_rmsd, 2)
    hs_hit = sorted(set(res['iface_A']) & set(HOTSPOTS))
    res_json = {k: v for k, v in res.items() if k != 'CM'}
    res_json['ecd_ca_rmsd_vs_3IOL'] = ecd_rmsd
    res_json['hotspots_hit'] = hs_hit
    res_json['hotspots_recall'] = f"{len(hs_hit)}/{len(HOTSPOTS)} ({100*len(hs_hit)/len(HOTSPOTS):.1f}%)"
    iface_summary[name] = res_json
    print(f"  {name:14s}: lenB={res['lenB']:2d}, BSA_1side={res['bsa_interface']:6.1f} Å², pairs<5Å={res['n_pairs_5A']:2d}, "
          f"SB={len(res['salt_bridges'])}, HB={len(res['hbonds'])}, HS={len(hs_hit)}/17, ECD_RMSD={ecd_rmsd} Å")

# Compare overlap with native GLP-1 ECD interface residues
nat_iface_A = set(iface_summary['native_GLP1']['iface_A'])
for name in iface_summary:
    sA = set(iface_summary[name]['iface_A'])
    inter = sorted(sA & nat_iface_A)
    jacc = len(inter) / len(sA | nat_iface_A) if (sA | nat_iface_A) else 0
    iface_summary[name]['overlap_with_native_GLP1_ifaceA'] = inter
    iface_summary[name]['jaccard_vs_native_GLP1'] = round(jacc, 3)

with open(f"{OUT}/interface_summary.json", "w") as f:
    json.dump(iface_summary, f, indent=2, ensure_ascii=False)

# Also parse design_6_2 DSSP
dssp_lines = open(f"{BASE}/output/design_6_2/rank001.dssp").read().splitlines()
hdr_i = next(i for i, l in enumerate(dssp_lines) if 'STRUCTURE' in l and 'RESIDUE' in l)
dssp_recs = []
for l in dssp_lines[hdr_i+1:]:
    if l.startswith(' ') and len(l) >= 17 and l[13] in 'ACDEFGHIKLMNPQRSTVWY':
        dssp_recs.append((l[11], int(l[6:10].strip()), l[13], l[16]))
with open(f"{OUT}/design_6_2_dssp.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(['chain','resseq','aa','ss'])
    w.writerows(dssp_recs)

# =========================================================================
# 3. DEVELOPABILITY PROFILING (ALL KEY CANDIDATES + NATIVE GLP-1)
# =========================================================================
print("[3/5] Computing developability & physicochemical profiles ...")
dev_seqs = [
    ('Native GLP-1(7-36)', iface_summary['native_GLP1']['seqB'], 0),
    ('design_6_2',         iface_summary['design_6_2']['seqB'], 1),
    ('design_172_3',       iface_summary['design_172_3']['seqB'], 0),
    ('F16W',               iface_summary['F16W']['seqB'], 0),
    ('mpnn_4mut',          iface_summary['mpnn_4mut']['seqB'], 0),
]

dev_rows = []
dev_prof_rows = []
for label, seq, nds in dev_seqs:
    mw = calc_mw(seq, nds)
    pI = calc_pI(seq)
    q70 = net_charge_at_ph(seq, 7.0)
    q74 = net_charge_at_ph(seq, 7.4)
    gravy = sum(KD[a] for a in seq) / len(seq)
    mu18, mu18_pos = calc_hydrophobic_moment(seq, 18)
    ai = calc_aliphatic_index(seq)
    agg = calc_agg_scan(seq, 7)
    agg_hot = [pos for pos, val in agg if val > 1.0]
    n_cys = seq.count('C')
    n_ala = seq.count('A')
    n_pos = sum(seq.count(x) for x in 'KR')
    n_neg = sum(seq.count(x) for x in 'DE')
    dev_rows.append(dict(
        name=label, length=len(seq), seq=seq, mw_da=round(mw, 1),
        pI=round(pI, 2), charge_pH70=round(q70, 2), charge_pH74=round(q74, 2),
        gravy=round(gravy, 3), muH_18=round(mu18, 3), muH_pos=mu18_pos,
        aliphatic_idx=round(ai, 1), n_cys=n_cys, ala_pct=round(100*n_ala/len(seq), 1),
        n_pos=n_pos, n_neg=n_neg, agg_hot_windows=len(agg_hot),
        agg_max=round(max(v for _, v in agg), 3) if agg else 0
    ))
    agg_map = dict(agg)
    for i, a in enumerate(seq):
        pos = i + 1
        ch = 1 if a in 'KR' else (-1 if a in 'DE' else 0)
        dev_prof_rows.append(dict(
            name=label, resseq=pos, aa=a, kd=KD[a],
            agg7=round(agg_map[pos], 3) if pos in agg_map else '',
            charge=ch
        ))

with open(f"{OUT}/developability_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(dev_rows[0].keys()))
    w.writeheader()
    w.writerows(dev_rows)

with open(f"{OUT}/developability_profiles.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=['name','resseq','aa','kd','agg7','charge'])
    w.writeheader()
    w.writerows(dev_prof_rows)

for r in dev_rows:
    print(f"  {r['name']:20s}: len={r['length']:2d}, MW={r['mw_da']:6.1f}, pI={r['pI']:4.2f}, "
          f"q7.4={r['charge_pH74']:+5.2f}, GRAVY={r['gravy']:+6.3f}, muH={r['muH_18']:.2f}, Cys={r['n_cys']}, agg_hot={r['agg_hot_windows']}")

# =========================================================================
# 4. FULL 100 ns EXPLICIT-SOLVENT MD REANALYSIS (design_6_2)
# =========================================================================
print("[4/5] Re-analyzing full 100 ns explicit-solvent MD trajectory (1000 frames) ...")
# Parse topology from md/final.pdb
md_atoms = []
with open(f"{BASE}/md/final.pdb") as f:
    idx = 0
    for line in f:
        if line.startswith("ATOM") or line.startswith("HETATM"):
            name = line[12:16].strip()
            resname = line[17:20].strip()
            chain = line[21].strip() or "A"
            rs_str = line[22:26].strip()
            resseq = int(rs_str) if rs_str.lstrip('-').isdigit() else -1
            elem = line[76:78].strip() if len(line) >= 78 else re.sub(r'[^A-Za-z]', '', name)[0]
            md_atoms.append((idx, chain, resseq, resname, name, elem))
            idx += 1

natoms_tot = len(md_atoms)
prot_idx = np.array([a[0] for a in md_atoms if a[3] in AA3TO1], dtype=np.int32)
nprot = len(prot_idx)
print(f"  MD topology: total={natoms_tot}, protein={nprot}")

# Map protein-local indices
p_atoms = [md_atoms[i] for i in prot_idx]
# Identify chain A (first 100 res) and chain B (next 56 res)
chains_seen = sorted(set(a[1] for a in p_atoms))
print(f"  Protein chains in final.pdb: {chains_seen}")
chA_id, chB_id = chains_seen[0], chains_seen[1]

idx_A = np.array([i for i, a in enumerate(p_atoms) if a[1] == chA_id], dtype=np.int32)
idx_B = np.array([i for i, a in enumerate(p_atoms) if a[1] == chB_id], dtype=np.int32)
bb_A = np.array([i for i, a in enumerate(p_atoms) if a[1] == chA_id and a[4] in ('N','CA','C','O')], dtype=np.int32)
bb_B = np.array([i for i, a in enumerate(p_atoms) if a[1] == chB_id and a[4] in ('N','CA','C','O')], dtype=np.int32)
ca_A = np.array([i for i, a in enumerate(p_atoms) if a[1] == chA_id and a[4] == 'CA'], dtype=np.int32)
ca_B = np.array([i for i, a in enumerate(p_atoms) if a[1] == chB_id and a[4] == 'CA'], dtype=np.int32)
heavy_A = np.array([i for i, a in enumerate(p_atoms) if a[1] == chA_id and a[5] != 'H' and not a[4].startswith('H')], dtype=np.int32)
heavy_B = np.array([i for i, a in enumerate(p_atoms) if a[1] == chB_id and a[5] != 'H' and not a[4].startswith('H')], dtype=np.int32)
res_heavy_A = np.array([p_atoms[i][2] for i in heavy_A])
res_heavy_B = np.array([p_atoms[i][2] for i in heavy_B])

def find_md_atoms(ch, resseq, names):
    return [i for i, a in enumerate(p_atoms) if a[1] == ch and a[2] == resseq and a[4] in names]

sb_defs = {
    'ARG12_GLU3':  (find_md_atoms(chA_id, 12, ['NH1','NH2']), find_md_atoms(chB_id, 3, ['OE1','OE2'])),
    'ARG93_GLU48': (find_md_atoms(chA_id, 93, ['NH1','NH2']), find_md_atoms(chB_id, 48, ['OE1','OE2'])),
    'GLU40_THR47': (find_md_atoms(chA_id, 40, ['OE1','OE2']), find_md_atoms(chB_id, 47, ['OG1'])),
    'ASP39_GLU48': (find_md_atoms(chA_id, 39, ['OD1','OD2']), find_md_atoms(chB_id, 48, ['OE1','OE2'])),
    'CYS21_CYS29': (find_md_atoms(chB_id, 21, ['SG']), find_md_atoms(chB_id, 29, ['SG'])),
}
print("  MD atom selections:", {k: (len(v[0]), len(v[1])) for k, v in sb_defs.items()})

# Read all 1000 frames of protein coordinates + box lengths from traj.dcd
dcd_path = f"{BASE}/md/traj.dcd"
nframes = 1000
hdr_bytes = 276
uc_bytes = 56  # 4 + 48 + 4
coord_rec = 4 + 4 * natoms_tot + 4
frame_bytes = uc_bytes + 3 * coord_rec

prot_xyz = np.empty((nframes, nprot, 3), dtype=np.float32)
boxes = np.empty((nframes, 3), dtype=np.float64)

with open(dcd_path, 'rb') as f:
    f.seek(hdr_bytes)
    for k in range(nframes):
        uc_rec = f.read(uc_bytes)
        # OpenMM DCD unitcell: 6 doubles: [a, cos_gamma, b, cos_beta, cos_alpha, c] (or a, gamma, b, beta, alpha, c)
        uc = struct.unpack('<6d', uc_rec[4:52])
        boxes[k] = [uc[0], uc[2], uc[5]]
        for axis in range(3):
            rec = f.read(coord_rec)
            arr = np.frombuffer(rec[4:4+4*natoms_tot], '<f4')
            prot_xyz[k, :, axis] = arr[prot_idx]

print(f"  Loaded {nframes} frames! Mean box = {boxes.mean(axis=0).round(2)} Å")

# Re-image each chain whole (no chain split across PBC) and image chain B nearest to chain A
def make_chain_whole(xyz, box):
    """Unwrap sequential atoms inside a chain relative to atom 0."""
    out = xyz.copy()
    for i in range(1, len(out)):
        diff = out[i] - out[i-1]
        shift = np.round(diff / box) * box
        if np.any(shift != 0):
            out[i] -= shift
    return out

for k in range(nframes):
    box = boxes[k]
    prot_xyz[k, idx_A] = make_chain_whole(prot_xyz[k, idx_A], box)
    prot_xyz[k, idx_B] = make_chain_whole(prot_xyz[k, idx_B], box)
    # Image chain B COM relative to chain A COM
    comA = prot_xyz[k, idx_A].mean(axis=0)
    comB = prot_xyz[k, idx_B].mean(axis=0)
    shift = np.round((comB - comA) / box) * box
    prot_xyz[k, idx_B] -= shift

# Compute RMSD (aligned to frame 0)
ref_bbA = prot_xyz[0, bb_A].astype(np.float64)
ref_bbB = prot_xyz[0, bb_B].astype(np.float64)
ref_bbAB = np.vstack([ref_bbA, ref_bbB])
bb_AB = np.concatenate([bb_A, bb_B])

rmsd_A = np.zeros(nframes)
rmsd_B = np.zeros(nframes)
rmsd_AB = np.zeros(nframes)
aligned_caA = np.zeros((nframes, len(ca_A), 3), dtype=np.float64)
aligned_caB = np.zeros((nframes, len(ca_B), 3), dtype=np.float64)

min_ca_dist = np.zeros(nframes)
n_ca_contacts_8A = np.zeros(nframes, dtype=np.int32)
sb_dists = {k: np.zeros(nframes) for k in sb_defs}
# Also track persistent heavy-atom contact frequency across all 1000 frames (stride 5 for speed = 200 frames)
res_contact_freq = np.zeros((100, 56), dtype=np.float64)

for k in range(nframes):
    box = boxes[k]
    # Chain A RMSD + aligned CA
    cur_bbA = prot_xyz[k, bb_A].astype(np.float64)
    rA, RA, cPA, cQA, _ = kabsch_rmsd(cur_bbA, ref_bbA)
    rmsd_A[k] = rA
    aligned_caA[k] = (prot_xyz[k, ca_A].astype(np.float64) - cPA) @ RA.T + cQA

    # Chain B RMSD + aligned CA
    cur_bbB = prot_xyz[k, bb_B].astype(np.float64)
    rB, RB, cPB, cQB, _ = kabsch_rmsd(cur_bbB, ref_bbB)
    rmsd_B[k] = rB
    aligned_caB[k] = (prot_xyz[k, ca_B].astype(np.float64) - cPB) @ RB.T + cQB

    # Complex RMSD
    cur_bbAB = prot_xyz[k, bb_AB].astype(np.float64)
    rAB, _, _, _, _ = kabsch_rmsd(cur_bbAB, ref_bbAB)
    rmsd_AB[k] = rAB

    # Inter-chain CA distances (with PBC min image)
    cA_pos = prot_xyz[k, ca_A].astype(np.float64)
    cB_pos = prot_xyz[k, ca_B].astype(np.float64)
    diff = cA_pos[:, None, :] - cB_pos[None, :, :]
    diff -= np.round(diff / box) * box
    d_ca = np.sqrt(np.sum(diff * diff, axis=2))
    min_ca_dist[k] = d_ca.min()
    n_ca_contacts_8A[k] = int((d_ca < 8.0).sum())

    # Salt bridges / H-bonds / disulfide (with PBC min image)
    for name, (i1, i2) in sb_defs.items():
        p1 = prot_xyz[k, i1].astype(np.float64)
        p2 = prot_xyz[k, i2].astype(np.float64)
        df = p1[:, None, :] - p2[None, :, :]
        df -= np.round(df / box) * box
        sb_dists[name][k] = math.sqrt(float(np.min(np.sum(df * df, axis=2))))

# Compute proper Kabsch-aligned per-residue Cα RMSF (relative to mean structure!)
mean_caA = aligned_caA.mean(axis=0)
rmsf_A = np.sqrt(np.mean(np.sum((aligned_caA - mean_caA[None, :, :])**2, axis=2), axis=0))
mean_caB = aligned_caB.mean(axis=0)
rmsf_B = np.sqrt(np.mean(np.sum((aligned_caB - mean_caB[None, :, :])**2, axis=2), axis=0))

time_ns = (np.arange(nframes) + 1) * 0.1  # 0.1 ns to 100.0 ns!

# Save MD time series CSV
with open(f"{OUT}/md_timeseries_100ns.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(['time_ns','rmsd_A','rmsd_B','rmsd_complex','min_ca_dist','ca_contacts_8A',
                'ARG12_GLU3','ARG93_GLU48','GLU40_THR47','ASP39_GLU48','CYS21_CYS29'])
    for k in range(nframes):
        w.writerow([
            round(time_ns[k], 2), round(rmsd_A[k], 3), round(rmsd_B[k], 3), round(rmsd_AB[k], 3),
            round(min_ca_dist[k], 3), int(n_ca_contacts_8A[k]),
            round(sb_dists['ARG12_GLU3'][k], 3), round(sb_dists['ARG93_GLU48'][k], 3),
            round(sb_dists['GLU40_THR47'][k], 3), round(sb_dists['ASP39_GLU48'][k], 3),
            round(sb_dists['CYS21_CYS29'][k], 3)
        ])

# Save RMSF CSV
with open(f"{OUT}/md_rmsf_100ns.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(['chain','resseq','rmsf_A','is_iface'])
    ifaceA_set = set(iface_summary['design_6_2']['iface_A'])
    ifaceB_set = set(iface_summary['design_6_2']['iface_B'])
    for i, val in enumerate(rmsf_A):
        w.writerow(['A', i+1, round(float(val), 3), int((i+1) in ifaceA_set)])
    for i, val in enumerate(rmsf_B):
        w.writerow(['B', i+1, round(float(val), 3), int((i+1) in ifaceB_set)])

# Parse md_log.txt thermodynamic stats
temps, dens, pe = [], [], []
with open(f"{BASE}/md/md_log.txt") as f:
    next(f)
    for line in f:
        parts = line.strip().split(',')
        if len(parts) >= 6:
            pe.append(float(parts[2]))
            temps.append(float(parts[3]))
            dens.append(float(parts[5]))

md_summary = dict(
    n_atoms=natoms_tot,
    n_protein_atoms=nprot,
    box_mean_A=[round(float(x), 2) for x in boxes.mean(axis=0)],
    n_frames=nframes,
    total_time_ns=100.0,
    temp_mean_K=round(float(np.mean(temps)), 2),
    temp_sd_K=round(float(np.std(temps)), 2),
    density_mean_g_mL=round(float(np.mean(dens)), 4),
    rmsd_A_mean=round(float(rmsd_A.mean()), 2), rmsd_A_sd=round(float(rmsd_A.std()), 2),
    rmsd_B_mean=round(float(rmsd_B.mean()), 2), rmsd_B_sd=round(float(rmsd_B.std()), 2),
    rmsd_AB_mean=round(float(rmsd_AB.mean()), 2), rmsd_AB_sd=round(float(rmsd_AB.std()), 2),
    rmsf_A_mean=round(float(rmsf_A.mean()), 2), rmsf_A_max=round(float(rmsf_A.max()), 2),
    rmsf_B_mean=round(float(rmsf_B.mean()), 2), rmsf_B_max=round(float(rmsf_B.max()), 2),
    min_ca_first=round(float(min_ca_dist[0]), 2), min_ca_last=round(float(min_ca_dist[-1]), 2),
    min_ca_mean=round(float(min_ca_dist.mean()), 2), min_ca_sd=round(float(min_ca_dist.std()), 2),
    ca_contacts_first=int(n_ca_contacts_8A[0]), ca_contacts_last=int(n_ca_contacts_8A[-1]),
    ca_contacts_mean=round(float(n_ca_contacts_8A.mean()), 1), ca_contacts_sd=round(float(n_ca_contacts_8A.std()), 1),
    bound_frac_pct=round(float((min_ca_dist < 8.0).mean() * 100), 1),
    interactions={}
)
for name, arr in sb_dists.items():
    md_summary['interactions'][name] = dict(
        mean=round(float(arr.mean()), 2),
        sd=round(float(arr.std()), 2),
        pct_lt_4A=round(float((arr < 4.0).mean() * 100), 1),
        pct_lt_35A=round(float((arr < 3.5).mean() * 100), 1),
    )

with open(f"{OUT}/md_summary.json", "w") as f:
    json.dump(md_summary, f, indent=2, ensure_ascii=False)

print("  MD 100 ns summary:")
print(f"    RMSD A = {md_summary['rmsd_A_mean']} ± {md_summary['rmsd_A_sd']} Å, B = {md_summary['rmsd_B_mean']} ± {md_summary['rmsd_B_sd']} Å, Complex = {md_summary['rmsd_AB_mean']} ± {md_summary['rmsd_AB_sd']} Å")
print(f"    RMSF A mean={md_summary['rmsf_A_mean']} (max {md_summary['rmsf_A_max']}) Å, B mean={md_summary['rmsf_B_mean']} (max {md_summary['rmsf_B_max']}) Å")
print(f"    Min CA = {md_summary['min_ca_mean']} ± {md_summary['min_ca_sd']} Å, Contacts(<8Å) = {md_summary['ca_contacts_mean']} ± {md_summary['ca_contacts_sd']}")
for k, v in md_summary['interactions'].items():
    print(f"    {k:12s}: {v['mean']:.2f} ± {v['sd']:.2f} Å (<4Å: {v['pct_lt_4A']:.1f}%)")

# =========================================================================
# 5. MM/GBSA REPLICATE & FRAME DATA (md2: WT172, F16W, F16Y)
# =========================================================================
print("[5/5] Consolidating MM/GBSA replicate & frame-level results ...")
mm_frames = []
mm_reps = []
for sysname in ['WT172', 'F16W', 'F16Y']:
    for r in [1, 2, 3]:
        jp = f"{BASE}/md2/{sysname}/{sysname}_r{r}.mmgbsa.json"
        cp = f"{BASE}/md2/{sysname}/{sysname}_r{r}.mmgbsa.csv"
        jd = json.load(open(jp))
        mm_reps.append(dict(system=sysname, rep=f"r{r}", **jd))
        with open(cp) as f:
            rdr = csv.DictReader(f)
            for row in rdr:
                mm_frames.append(dict(system=sysname, rep=f"r{r}", **row))

with open(f"{OUT}/mmgbsa_replicates.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(mm_reps[0].keys()))
    w.writeheader()
    w.writerows(mm_reps)

with open(f"{OUT}/mmgbsa_frames.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(mm_frames[0].keys()))
    w.writeheader()
    w.writerows(mm_frames)

print("  MM/GBSA replicate keys:", list(mm_reps[0].keys()))
print("  MM/GBSA frame rows:", len(mm_frames))
print("ALL ANALYSIS COMPLETE!")
