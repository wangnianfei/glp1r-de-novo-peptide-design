#!/usr/bin/env python3
"""从 ColabFold 结果过滤并排序设计。

排序依据: ipTM(界面置信度) 优先, 其次结合肽 pLDDT。
输出: output/04_final/ranked_designs.csv
"""
import json, glob, os, csv, sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "output")
RES = os.path.join(OUT, "03_colabfold", "results")

# 读取目标长度
meta = {}
for line in open(os.path.join(PROJECT, "targets", "ecd_meta.env")):
    if "=" in line:
        k, v = line.strip().split("=", 1)
        meta[k] = v
TARGET_LEN = int(meta["TARGET_LEN"])

TOPN = 20
MIN_IPTM = 0.5
MIN_BINDER_PLDDT = 70.0

rows = []
files = sorted(glob.glob(os.path.join(RES, "*_scores_rank_*.json")))
print(f">>> 读取 {len(files)} 个 ColabFold 结果")

for js in files:
    d = json.load(open(js))
    plddt = d.get("plddt", [])
    if len(plddt) <= TARGET_LEN:
        continue
    name = os.path.basename(js).split("_scores_")[0]
    binder = plddt[TARGET_LEN:]
    mean_plddt = sum(plddt) / len(plddt)
    binder_plddt = sum(binder) / len(binder)
    ptm = d.get("ptm", 0.0)
    iptm = d.get("iptm", d.get("ptm", 0.0))

    # 界面残基: 目标(i) × 结合肽(j) 的 PAE < 8 Å 的比例
    pae = d.get("pae", [])
    frac_contact = 0.0
    if pae and len(pae) == len(plddt):
        n_iface = TARGET_LEN * len(binder)
        n_contact = 0
        for i in range(TARGET_LEN):
            row = pae[i]
            for j in range(TARGET_LEN, len(plddt)):
                if row[j] < 8.0:
                    n_contact += 1
        frac_contact = n_contact / n_iface if n_iface else 0.0

    rows.append({
        "name": name,
        "len": len(binder),
        "iptm": round(iptm, 4),
        "ptm": round(ptm, 4),
        "mean_plddt": round(mean_plddt, 2),
        "binder_plddt": round(binder_plddt, 2),
        "frac_contact": round(frac_contact, 4),
    })

keep = [r for r in rows
        if r["iptm"] >= MIN_IPTM
        and r["binder_plddt"] >= MIN_BINDER_PLDDT
        and 10 <= r["len"] <= 250]
keep.sort(key=lambda r: (r["iptm"], r["binder_plddt"]), reverse=True)

os.makedirs(os.path.join(OUT, "04_final"), exist_ok=True)
out_csv = os.path.join(OUT, "04_final", "ranked_designs.csv")
fields = ["rank", "name", "len", "iptm", "ptm", "mean_plddt", "binder_plddt", "frac_contact"]
with open(out_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for i, r in enumerate(keep[:TOPN], 1):
        w.writerow({"rank": i, **{k: r[k] for k in fields if k != "rank"}})

print(f">>> 共 {len(rows)} 条预测, 通过过滤 {len(keep)} 条, 保留前 {min(TOPN, len(keep))} 条")
print(f">>> 结果: {out_csv}")
print()
for r in keep[:TOPN]:
    print(f"  #{r['name']:40s} len={r['len']:3d}  ipTM={r['iptm']:.3f}  "
          f"pLDDT_pep={r['binder_plddt']:.1f}  contact={r['frac_contact']:.2f}")
