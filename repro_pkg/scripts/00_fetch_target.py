#!/usr/bin/env python3
"""下载并清洗 GLP-1R 目标结构，提取热点残基。

产物 (targets/):
  glp1r_ecd.pdb     GLP-1R 胞外域 (3IOL chain A, 重编号 1..N)
  glp1_peptide.pdb  天然配体 GLP-1 (3IOL chain B, 参考)
  ecd_meta.env      TARGET_LEN / HOTSPOTS (供 RFdiffusion 使用)
  glp1r_full.pdb    全长受体 (6X18 chain R, 可选 Track B)
  full_meta.env     Track B 的 TARGET_LEN / HOTSPOTS
"""
import os, math, urllib.request

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_DIR = os.path.join(PROJECT, "targets")
os.makedirs(TARGET_DIR, exist_ok=True)

CUTOFF = 4.5   # 热点残基判定距离 (Å)

AA3 = {'ALA':'A','ARG':'R','ASN':'N','ASP':'D','CYS':'C','GLN':'Q','GLU':'E',
       'GLY':'G','HIS':'H','ILE':'I','LEU':'L','LYS':'K','MET':'M','PHE':'F',
       'PRO':'P','SER':'S','THR':'T','TRP':'W','TYR':'Y','VAL':'V'}


def fetch(pdb):
    url = f"https://files.rcsb.org/download/{pdb}.pdb"
    return urllib.request.urlopen(url, timeout=90).read().decode()


def parse(pdb_text):
    """-> {chain: {reskey: {'name':.., 'atoms':[(atom,x,y,z),..]}}}"""
    chains = {}
    for line in pdb_text.splitlines():
        if not line.startswith("ATOM"):
            continue
        chain = line[21]
        resid = int(line[22:26])
        icode = line[26].strip()
        resname = line[17:20].strip()
        atom = line[12:16].strip()
        x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
        d = chains.setdefault(chain, {})
        d.setdefault((resid, icode), {"name": resname, "atoms": []})
        d[(resid, icode)]["atoms"].append((atom, x, y, z))
    return chains


def ordered(d):
    return [(k[0], k[1], v["name"], v["atoms"])
            for k, v in sorted(d.items(), key=lambda kv: kv[0][0])]


def min_dist(r1, r2):
    best = 1e18
    for (_, x1, y1, z1) in r1[3]:
        for (_, x2, y2, z2) in r2[3]:
            d = math.sqrt((x1-x2)**2 + (y1-y2)**2 + (z1-z2)**2)
            best = min(best, d)
    return best


def write_chain(path, residues, chain):
    out, n = [], 0
    for idx, (resid, icode, resname, atoms) in enumerate(residues, 1):
        for (atom, x, y, z) in atoms:
            n += 1
            out.append(f"ATOM  {n:5d} {atom:^4s} {resname:>3s} {chain}{idx:4d}"
                       f"    {x:8.3f}{y:8.3f}{z:8.3f}  1.00  0.00           C  ")
    with open(path, "w") as f:
        f.write("REMARK  prepared by 00_fetch_target.py\n")
        f.write("\n".join(out) + "\nEND\n")


def hotspots(target_res, lig_res, cutoff):
    hs = []
    for i, r in enumerate(target_res, 1):
        if min(min_dist(r, l) for l in lig_res) <= cutoff:
            hs.append(i)
    return hs


def seq_from_res(residues):
    return "".join(AA3.get(r[2], "X") for r in residues)


# ================= Track A: 胞外域 ECD (3IOL) =================
print("下载 3IOL (ECD + GLP-1) ...")
ch = parse(fetch("3IOL"))
ecd = ordered(ch["A"])
glp1 = ordered(ch["B"])
write_chain(os.path.join(TARGET_DIR, "glp1r_ecd.pdb"), ecd, "A")
write_chain(os.path.join(TARGET_DIR, "glp1_peptide.pdb"), glp1, "B")

hs = hotspots(ecd, glp1, CUTOFF)
with open(os.path.join(TARGET_DIR, "ecd_meta.env"), "w") as f:
    f.write(f"TARGET_LEN={len(ecd)}\n")
    f.write("HOTSPOTS=" + ",".join(f"A{h}" for h in hs) + "\n")
    f.write(f"TARGET_SEQ={seq_from_res(ecd)}\n")
print(f"[Track A] ECD: {len(ecd)} aa, {len(hs)} 个热点残基")
print("  HOTSPOTS = " + ",".join(f"A{h}" for h in hs))
print(f"  配体 GLP-1: {len(glp1)} aa")

# ================= Track B: 全长受体 (6X18) =================
try:
    print("下载 6X18 (全长受体 + GLP-1) ...")
    ch2 = parse(fetch("6X18"))
    full = ordered(ch2["R"])   # GLP-1 受体
    lig = ordered(ch2["P"])    # GLP-1(7-36)
    write_chain(os.path.join(TARGET_DIR, "glp1r_full.pdb"), full, "R")
    hs2 = hotspots(full, lig, CUTOFF)
    with open(os.path.join(TARGET_DIR, "full_meta.env"), "w") as f:
        f.write(f"TARGET_LEN={len(full)}\n")
        f.write("HOTSPOTS=" + ",".join(f"R{h}" for h in hs2) + "\n")
        f.write(f"TARGET_SEQ={seq_from_res(full)}\n")
    print(f"[Track B] 全长受体: {len(full)} aa, {len(hs2)} 个热点残基")
except Exception as e:
    print(f"[Track B] 可选，跳过: {e}")

print("完成。目标文件位于:", TARGET_DIR)
