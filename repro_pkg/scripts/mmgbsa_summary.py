
"""Aggregate MM/GBSA per-replica JSONs into a per-system table with error bars."""
import json, os, glob, statistics as st

MD = '/home/wangn/glp1r_project/md2'
OUT = '/home/wangn/glp1r_project/output/16_mmgbsa_summary.csv'
names = ['WT172', 'F16W', 'F16Y']

def collect(name):
    reps = []
    for f in sorted(glob.glob(os.path.join(MD, name, f'{name}_r*.mmgbsa.json'))):
        reps.append(json.load(open(f)))
    return reps

rows = []
for name in names:
    reps = collect(name)
    if not reps:
        continue
    d = {}
    for k in ('dE_lj', 'dG_gb', 'dG_sa', 'dG_total', 'ncont', 'dSASA'):
        vals = [r[k] for r in reps]
        d[k] = (st.mean(vals), st.stdev(vals) if len(vals) > 1 else 0.0)
    d['nrep'] = len(reps)
    d['frames'] = sum(r['n_frames'] for r in reps)
    d['name'] = name
    rows.append(d)

wt = next((r for r in rows if r['name'] == 'WT172'), None)
lines = []
hdr = ['system','n_rep','frames','dE_lj_kcal','dG_GB_kcal','dG_SA_kcal','dG_bind_kcal','sd_over_rep','ddG_vs_WT','n_contacts']
lines.append(','.join(hdr))
for r in rows:
    ddg = (r['dG_total'][0] - wt['dG_total'][0]) if wt else 0.0
    lines.append(','.join([
        r['name'], str(r['nrep']), str(r['frames']),
        '%.2f' % r['dE_lj'][0], '%.2f' % r['dG_gb'][0],
        '%.2f' % r['dG_sa'][0], '%.2f' % r['dG_total'][0],
        '%.2f' % r['dG_total'][1], '%+.2f' % ddg, '%.0f' % r['ncont'][0]]))
open(OUT, 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
print('\nper-replica dG_total:')
for name in names:
    reps = collect(name)
    if reps:
        print(' ', name, ['%.2f' % r['dG_total'] for r in reps])
