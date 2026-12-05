
"""Single-trajectory MM/GBSA + interface metrics for one replica."""
import sys, os, json, math, builtins
import numpy as np
from openmm.app import *
from openmm import *
from openmm.unit import *

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dcdread import read_frames

workdir, tag = sys.argv[1], sys.argv[2]
start_ns = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
stride   = int(sys.argv[4]) if len(sys.argv) > 4 else 2
sa_every = int(sys.argv[5]) if len(sys.argv) > 5 else 20

KJ2KC = 1/4.184
pdb = PDBFile(os.path.join(workdir, 'prepared.pdb'))
sysxml = os.path.join(workdir, 'system.xml')

ff = ForceField('amber14-all.xml', 'implicit/gbn2.xml')

def subset(chains):
    mod = Modeller(pdb.topology, pdb.positions)
    idx = [a.index for a in mod.topology.atoms() if a.residue.chain.id in chains]
    mod.delete([a for a in mod.topology.atoms() if a.residue.chain.id not in chains])
    return mod, np.array(idx)

mods = {'c': None, 'r': None, 'l': None}
masks = {}
mods['c'] = Modeller(pdb.topology, pdb.positions); masks['c'] = np.arange(pdb.topology.getNumAtoms())
mods['r'], masks['r'] = subset(('A',))
mods['l'], masks['l'] = subset(('B',))

# consistency: subset topology atom order == complex atom order filtered by mask
for k in ('r','l'):
    names_sub = [a.name for a in mods[k].topology.atoms()]
    names_cplx = [list(pdb.topology.atoms())[i].name for i in masks[k]]
    assert names_sub == names_cplx, k

system = XmlSerializer.deserialize(open(sysxml).read())

def build(mod, mode):
    s = ff.createSystem(mod.topology, nonbondedMethod=NoCutoff, constraints=HBonds,
                        soluteDielectric=1.0, solventDielectric=78.5)
    if mode in ('noGB', 'LJ'):
        kill = [i for i in range(s.getNumForces())
                if s.getForce(i).__class__.__name__ in ('CustomGBForce', 'GBSAOBCForce')
                or 'GB' in s.getForce(i).getName()]
        for i in reversed(kill):
            s.removeForce(i)
    if mode == 'LJ':
        for f in s.getForces():
            if f.__class__.__name__ == 'NonbondedForce':
                for i in range(s.getNumParticles()):
                    q, sg, eps = f.getParticleParameters(i)
                    f.setParticleParameters(i, 0.0*elementary_charge, sg, eps)
                for i in range(f.getNumExceptions()):
                    p1, p2, q, sg, eps = f.getExceptionParameters(i)
                    f.setExceptionParameters(i, p1, p2, 0.0*elementary_charge**2, sg, eps)
    return s

_pname = os.environ.get('MMGBSA_PLATFORM', 'CUDA')
plat = Platform.getPlatformByName(_pname)
props = {'CudaPrecision': 'mixed'} if _pname == 'CUDA' else ({'Threads': '8'} if _pname == 'CPU' else {})
ints = {}
for k in ('c','r','l'):
    for mode in ('full','noGB','LJ'):
        s = build(mods[k], mode)
        ctx = Context(s, VerletIntegrator(0.002*picoseconds), plat, props)
        ints[(k,mode)] = ctx
        if k == 'c' and mode == 'full':
            q = builtins.sum(f.getParticleParameters(i)[0]._value for f in s.getForces()
                    if f.__class__.__name__=='NonbondedForce' for i in range(s.getNumParticles()))
print("platform: %s  total charge complex: %.2f" % (_pname, q), flush=True)

def energy(key, pos_nm, mask):
    ctx = ints[key]
    ctx.setPositions([Vec3(float(p[0]), float(p[1]), float(p[2])) for p in pos_nm[mask]])
    st = ctx.getState(getEnergy=True)
    return st.getPotentialEnergy()._value

# ---- SASA (Shrake-Rupley, heavy atoms) ----
RAD = {'C':1.70,'N':1.55,'O':1.52,'S':1.80,'H':1.20,'P':1.80,'F':1.47,'SE':1.90}
elems = [a.element.symbol if a.element is not None else 'C' for a in pdb.topology.atoms()]
heavy = np.array([i for i,e in enumerate(elems) if e != 'H'])
hrad = np.array([RAD.get(elems[i],1.7) + 1.4 for i in heavy], dtype='float32')

def sphere_points(n):
    i = np.arange(n, dtype='float32') + 0.5
    phi = np.arccos(1 - 2*i/n)
    theta = np.pi*(1+5**0.5)*i
    return np.stack([np.cos(theta)*np.sin(phi), np.sin(theta)*np.sin(phi), np.cos(phi)], 1)

NPTS = 24
SPH = sphere_points(NPTS)

def sasa(pos_nm, mask):
    """SASA in A^2 for atoms given by mask (heavy only, subset from heavy)."""
    sel = np.intersect1d(heavy, mask, assume_unique=True)
    if len(sel) == 0: return 0.0, None
    C = (pos_nm[sel]*10).astype('float32')
    r = np.array([RAD.get(elems[i],1.7)+1.4 for i in sel], dtype='float32')
    P = (C[:,None,:] + r[:,None,None]*SPH[None,:,:]).reshape(-1,3)
    acc = np.zeros(len(P), dtype=bool)
    for a in range(0, len(P), 4000):
        chunk = P[a:a+4000]
        d2 = ((chunk[:,None,:]-C[None,:,:])**2).sum(2)
        acc[a:a+4000] = ~(d2 < (r*r)[None,:]).any(1)
    return float((acc.reshape(len(sel), NPTS).sum(1)/NPTS * 4*np.pi*r*r).sum())

meta_p = os.path.join(workdir, f'{tag}.meta.json')
if os.path.exists(meta_p):
    _m = json.load(open(meta_p)); dt_ps, keep = float(_m['dt_ps']), 1
else:
    dt_ps, keep = 0.05, 1000
X = read_frames(os.path.join(workdir, f'{tag}.dcd'), pdb.topology.getNumAtoms(), keep=keep)*0.1
nfr = len(X)
fdt = dt_ps*keep
start = int(round(start_ns*1000/fdt))
frames = list(range(start, nfr, stride))
print("frames: %d stored (%.0f ps apart), analysing %d from %.1f ns" % (nfr, fdt, len(frames), start*fdt/1000), flush=True)

# interface atoms for contact/hbond analysis
chainB_heavy = np.array([a.index for a in pdb.topology.atoms()
                         if a.residue.chain.id=='B' and a.element.symbol!='H'])
chainA_heavy = np.array([a.index for a in pdb.topology.atoms()
                         if a.residue.chain.id=='A' and a.element.symbol!='H'])
donors = set(); accs = set()
for a in pdb.topology.atoms():
    if a.element.symbol in ('N','O'):
        pass

rows = []
GAMMA = 0.0072
for n, fi in enumerate(frames):
    pos = X[fi]
    Ec  = energy(('c','full'), pos, masks['c'])*KJ2KC
    Er  = energy(('r','full'), pos, masks['r'])*KJ2KC
    El  = energy(('l','full'), pos, masks['l'])*KJ2KC
    dG_gb = Ec - Er - El
    Ec2 = energy(('c','noGB'), pos, masks['c'])*KJ2KC
    Er2 = energy(('r','noGB'), pos, masks['r'])*KJ2KC
    El2 = energy(('l','noGB'), pos, masks['l'])*KJ2KC
    dG_nb = Ec2 - Er2 - El2
    Ec3 = energy(('c','LJ'), pos, masks['c'])*KJ2KC
    Er3 = energy(('r','LJ'), pos, masks['r'])*KJ2KC
    El3 = energy(('l','LJ'), pos, masks['l'])*KJ2KC
    dE_lj = Ec3 - Er3 - El3
    dE_coul = dG_nb - dE_lj
    dE_gb = dG_gb - dG_nb
    # contacts
    A = (pos[chainA_heavy]*10); B = (pos[chainB_heavy]*10)
    d2 = ((B[:,None,:]-A[None,:,:])**2).sum(2)
    ncont = int((d2 < 4.5**2).sum())
    npair = int((d2.min(0) < 4.5).sum())     # receptor atoms contacted
    res = None; sa = None
    if n % sa_every == 0:
        sc = sasa(pos, masks['c']); sr = sasa(pos, masks['r']); sl = sasa(pos, masks['l'])
        dsa = sc - sr - sl
        sa = (sc, sr, sl, dsa)
    rows.append(dict(n=n, t_ns=round(fi*fdt/1000,3), dE_lj=dE_lj, dE_coul=dE_coul, dE_gb=dE_gb,
                     dG_gb=dG_gb, ncont=ncont, sasa=sa))
    if n % 25 == 0:
        print("  f%4d %.1f ns  dE_lj=%7.2f dE_coul=%8.2f dE_gb=%8.2f  dG=%7.2f kcal/mol" %
              (n, fi*fdt/1000, dE_lj, dE_coul, dE_gb, dG_gb), flush=True)

import csv
with open(os.path.join(workdir, f'{tag}.mmgbsa.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['frame','t_ns','dE_lj','dE_coul','dE_gb','dG_gb','ncont','sasa_c','sasa_r','sasa_l','dSASA','dG_sa','dG_total'])
    for r in rows:
        if r['sasa']:
            sc, sr, sl, dsa = r['sasa']
            gsa = GAMMA*dsa
            w.writerow([r['n'], r['t_ns'], '%.3f'%r['dE_lj'], '%.3f'%r['dE_coul'], '%.3f'%r['dE_gb'],
                        '%.3f'%r['dG_gb'], r['ncont'], '%.1f'%sc, '%.1f'%sr, '%.1f'%sl, '%.1f'%dsa,
                        '%.3f'%gsa, '%.3f'%(r['dG_gb']+gsa)])
        else:
            w.writerow([r['n'], r['t_ns'], '%.3f'%r['dE_lj'], '%.3f'%r['dE_coul'], '%.3f'%r['dE_gb'],
                        '%.3f'%r['dG_gb'], r['ncont'], '','','','','',''])

sa_rows = [r for r in rows if r['sasa']]
dsa = np.array([r['sasa'][3] for r in sa_rows])
dG  = np.array([r['dG_gb'] for r in rows])
dLJ = np.array([r['dE_lj'] for r in rows])
tot = np.array([r['dG_gb'] for r in sa_rows]) + GAMMA*dsa
out = dict(tag=tag, n_frames=len(rows), t_start_ns=start*fdt/1000,
           dE_lj=float(dLJ.mean()), dE_lj_sem=float(dLJ.std(ddof=1)/math.sqrt(len(dLJ))),
           dG_gb=float(dG.mean()), dG_gb_sem=float(dG.std(ddof=1)/math.sqrt(len(dG))),
           dSASA=float(dsa.mean()), dG_sa=float(GAMMA*dsa.mean()),
           dG_total=float(tot.mean()), dG_total_sem=float(tot.std(ddof=1)/math.sqrt(len(tot))),
           dG_total_sd=float(tot.std(ddof=1)),
           ncont=float(np.mean([r['ncont'] for r in rows])))
json.dump(out, open(os.path.join(workdir, f'{tag}.mmgbsa.json'), 'w'), indent=2)
print(json.dumps(out, indent=2))
