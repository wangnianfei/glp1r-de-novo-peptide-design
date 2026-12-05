#!/usr/bin/env python3
"""新批次 (06/07/08) 结果过滤排序 -> output/09_final/ranked_v2.csv"""
import json, glob, os, csv

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "output")
RES = os.path.join(OUT, "08_colabfold", "results")

meta = {}
for line in open(os.path.join(PROJECT, "targets", "ecd_meta.env")):
    if "=" in line:
        k, v = line.strip().split("=", 1)
        meta[k] = v
TARGET_LEN = int(meta["TARGET_LEN"])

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
    pae = d.get("pae", [])
    n_if_e = n_if_b = 0
    iface_pae = []
    if pae and len(pae) == len(plddt):
        for i in range(TARGET_LEN):
            row = pae[i]
            hit = False
            for j in range(TARGET_LEN, len(plddt)):
                if row[j] < 8.0:
                    n_if_e += 1
                    iface_pae.append(row[j])
                    hit = True
            if hit:
                n_if_b += 1
    rows.append({
        "name": name,
        "len": len(binder),
        "iptm": round(d.get("iptm", d.get("ptm", 0.0)), 4),
        "ptm": round(d.get("ptm", 0.0), 4),
        "binder_plddt": round(sum(binder) / len(binder), 2),
        "mean_plddt": round(sum(plddt) / len(plddt), 2),
        "iface_pairs": n_if_e,
        "iface_ecd": n_if_b,
        "iface_pae": round(sum(iface_pae) / len(iface_pae), 2) if iface_pae else 0.0,
    })

os.makedirs(os.path.join(OUT, "09_final"), exist_ok=True)
fields = ["rank", "name", "len", "iptm", "ptm", "binder_plddt", "mean_plddt",
          "iface_pairs", "iface_ecd", "iface_pae"]
rows.sort(key=lambda r: (r["iptm"], r["binder_plddt"]), reverse=True)
with open(os.path.join(OUT, "09_final", "ranked_v2.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for i, r in enumerate(rows[:50], 1):
        w.writerow({"rank": i, **{k: r[k] for k in fields if k != "rank"}})

print(f">>> {len(rows)} 条预测; ipTM>=0.5 且 pLDDT>=70 的: "
      f"{sum(1 for r in rows if r['iptm'] >= 0.5 and r['binder_plddt'] >= 70)}")
for r in rows[:15]:
    print(f"  #{r['name']:22s} len={r['len']:3d} ipTM={r['iptm']:.3f} "
          f"pLDDT={r['binder_plddt']:.1f} iface={r['iface_pairs']}")
