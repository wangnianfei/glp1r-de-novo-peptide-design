
"""MM/GBSA (3 GB contexts + analytic LJ/Coulomb) + interface metrics, all replicas of one system."""
import sys, os, json, time, builtins, csv
import numpy as np
from openmm.app import *
from openmm import *
from openmm.unit import *

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dcdread import read_frames

name = sys.argv[1]
start_ns = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
stride   = int(sys.argv[3]) if len(sys.argv) > 3 else 4
sa_every = int(sys.argv[4]) if len(sys.argv) > 4 else 4
REPS = [int(x) for x in os.environ.get('REPS', '1,2,3').split(',')]

MD = '/home/wangn/glp1r_project/md2'
workdir = os.path.join(MD, name)
KJ2KC, COUL = 1/4.184, 332.0636
T0 = time.time()
def log(*a):
    print("[%6.1fs] " % (time.time()-T0) + " ".join(str(x) for x in a), flush=True)

pdb = PDBFile(os.path.join(workdir, 'prepared.pdb'))
ff = ForceField('amber14-all.xml', 'implicit/gbn2.xml')

def mod_del(chains):
    mod = Modeller(pdb.topology, pdb.positions)
    idx = [a.index for a in mod.topology.atoms() if a.residue.chain.id in chains]
    mod.delete([a for a in mod.topology.atoms() if a.residue.chain.id not in chains])
    return mod, np.array(idx)

mods = {'c': Modeller(pdb.topology, pdb.positions)}
masks = {'c': np.arange(pdb.topology.getNumAtoms())}
mods['r'], masks['r'] = mod_del(('A',))
mods['l'], masks['l'] = mod_del(('B',))

_pname = os.environ.get('MMGBSA_PLATFORM', 'CUDA')
plat = Platform.getPlatformByName(_pname)
props = {'CudaPrecision': 'mixed'} if _pname == 'CUDA' else ({'Threads': '8'} if _pname == 'CPU' else {})
ctx, sysd = {}, {}
for k in ('c', 'r', 'l'):
    s = ff.createSystem(mods[k].topology, nonbondedMethod=NoCutoff, constraints=HBonds,
                        soluteDielectric=1.0, solventDielectric=78.5)
    ctx[k] = Context(s, VerletIntegrator(0.002*picoseconds), plat, props)
    sysd[k] = s
log("platform %s, 3 contexts ready" % _pname)

# --- per-atom LJ/Coulomb parameters from the complex system ---
nb = [f for f in sysd['c'].getForces() if f.__class__.__name__ == 'NonbondedForce'][0]
Q = np.zeros(sysd['c'].getNumParticles()); S = np.zeros_like(Q); E = np.zeros_like(Q)
for i in range(len(Q)):
    c, sg, ep = nb.getParticleParameters(i)
    Q[i] = c._value; S[i] = sg._value; E[i] = ep._value
log("charges read, sum=%.2f" % Q.sum())

def energy(k, pos_nm):
    ctx[k].setPositions([Vec3(float(p[0]), float(p[1]), float(p[2])) for p in pos_nm[masks[k]]])
    return ctx[k].getState(getEnergy=True).getPotentialEnergy()._value

Aidx, Bidx = masks['r'], masks['l']
def mm_terms(pos_nm):
    """analytic cross-chain LJ and Coulomb (kcal/mol), no cutoff"""
    A = pos_nm[Aidx]*10.0; B = pos_nm[Bidx]*10.0
    d = B[:, None, :] - A[None, :, :]
    r2 = (d*d).sum(2)
    keep = r2 < 40.0**2
    r2k = r2[keep]
    sig = (0.5*(S[Bidx][:, None] + S[Aidx][None, :])*10.0)[keep]   # nm -> A
    eps = np.sqrt(E[Bidx][:, None]*E[Aidx][None, :])[keep]
    sr6 = (sig*sig/r2k)**3
    lj = 4*eps*(sr6*sr6 - sr6)*KJ2KC   # kJ/mol -> kcal/mol
    qq = (Q[Bidx][:, None]*Q[Aidx][None, :])[keep]
    coul = COUL*qq/np.sqrt(r2k)   # r in A, 332.0636 factor
    return float(lj.sum()), float(coul.sum()), keep

RAD = {'C':1.70,'N':1.55,'O':1.52,'S':1.80,'H':1.20,'P':1.80,'F':1.47,'SE':1.90}
atoms_l = list(pdb.topology.atoms())
elems = [a.element.symbol if a.element is not None else 'C' for a in atoms_l]
heavy = np.array([i for i, e in enumerate(elems) if e != 'H'])
NPTS = 24
_i = np.arange(NPTS, dtype='float32') + 0.5
_phi = np.arccos(1 - 2*_i/NPTS); _theta = np.pi*(1+5**0.5)*_i
SPH = np.stack([np.cos(_theta)*np.sin(_phi), np.sin(_theta)*np.sin(_phi), np.cos(_phi)], 1)

def sasa(pos_nm, mask):
    sel = np.intersect1d(heavy, mask, assume_unique=True)
    C = (pos_nm[sel]*10).astype('float32')
    r = np.array([RAD.get(elems[i], 1.7)+1.4 for i in sel], dtype='float32')
    P = (C[:, None, :] + r[:, None, None]*SPH[None, :, :]).reshape(-1, 3)
    acc = np.zeros(len(P), dtype=bool)
    for a in range(0, len(P), 4000):
        ch = P[a:a+4000]
        d2 = ((ch[:, None, :]-C[None, :, :])**2).sum(2)
        acc[a:a+4000] = ~(d2 < (r*r)[None, :]).any(1)
    return float((acc.reshape(len(sel), NPTS).sum(1)/NPTS*4*np.pi*r*r).sum())

chainA_heavy = np.array([a.index for a in atoms_l if a.residue.chain.id == 'A' and a.element.symbol != 'H'])
chainB_heavy = np.array([a.index for a in atoms_l if a.residue.chain.id == 'B' and a.element.symbol != 'H'])
GAMMA = 0.0072

for rep in REPS:
    tag = '%s_r%d' % (name, rep)
    p = os.path.join(workdir, '%s.dcd' % tag)
    if not os.path.exists(p):
        log('skip', tag); continue
    meta_p = os.path.join(workdir, '%s.meta.json' % tag)
    if os.path.exists(meta_p):
        m = json.load(open(meta_p)); dt_ps = float(m['dt_ps']); keep = 1
    else:
        dt_ps, keep = 0.05, 1000        # legacy: 25-step frames, subsample to 50 ps
    natoms = pdb.topology.getNumAtoms()
    X = read_frames(p, natoms, keep=keep)*0.1
    fdt = dt_ps*keep
    start = int(round(start_ns*1000/fdt))
    frames = list(range(start, len(X), stride))
    log('%s: %d frames stored (%.0f ps apart), analysing %d from %.1f ns'
        % (tag, len(X), fdt, len(frames), start*fdt/1000))
    rows = []
    t1 = time.time()
    for n, fi in enumerate(frames):
        pos = X[fi]
        dG_full = (energy('c', pos) - energy('r', pos) - energy('l', pos))*KJ2KC
        dE_lj, dE_coul, _ = mm_terms(pos)
        dE_gb = dG_full - dE_lj - dE_coul
        A = pos[chainA_heavy]*10; B = pos[chainB_heavy]*10
        d2 = ((B[:, None, :]-A[None, :, :])**2).sum(2)
        ncont = int((d2 < 4.5**2).sum())
        sa = None
        if n % sa_every == 0:
            sc = sasa(pos, masks['c']); sr = sasa(pos, masks['r']); sl = sasa(pos, masks['l'])
            sa = (sc, sr, sl, sc-sr-sl)
        rows.append(dict(n=n, t_ns=round(fi*fdt/1000, 3), dE_lj=dE_lj, dE_coul=dE_coul,
                         dE_gb=dE_gb, dG_gb=dG_full, ncont=ncont, sasa=sa))
        if n == 0:
            log('first frame %.1fs -> %.2f s/frame' % (time.time()-t1, time.time()-t1))
        elif n % 25 == 0:
            log('%d/%d %.2f ns dE_lj=%.1f dE_coul=%.1f dE_gb=%.1f dG=%.1f'
                % (n, len(frames), fi*fdt/1000, dE_lj, dE_coul, dE_gb, dG_full))
    with open(os.path.join(workdir, '%s.mmgbsa.csv' % tag), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['frame','t_ns','dE_lj','dE_coul','dE_gb','dG_gb','ncont',
                    'sasa_c','sasa_r','sasa_l','dSASA','dG_sa','dG_total'])
        for r in rows:
            base = [r['n'], r['t_ns'], '%.3f'%r['dE_lj'], '%.3f'%r['dE_coul'], '%.3f'%r['dE_gb'],
                    '%.3f'%r['dG_gb'], r['ncont']]
            if r['sasa']:
                sc, sr, sl, dsa = r['sasa']; g = GAMMA*dsa
                w.writerow(base + ['%.1f'%sc, '%.1f'%sr, '%.1f'%sl, '%.1f'%dsa, '%.3f'%g, '%.3f'%(r['dG_gb']+g)])
            else:
                w.writerow(base + ['']*6)
    dsa = np.array([r['sasa'][3] for r in rows if r['sasa']])
    dG = np.array([r['dG_gb'] for r in rows]); dLJ = np.array([r['dE_lj'] for r in rows])
    tot = dG + GAMMA*dsa
    out = dict(tag=tag, n_frames=len(rows), t_start_ns=start*fdt/1000,
               dE_lj=float(dLJ.mean()), dE_lj_sd=float(dLJ.std(ddof=1)),
               dG_gb=float(dG.mean()), dG_gb_sd=float(dG.std(ddof=1)),
               dSASA=float(dsa.mean()), dG_sa=float(GAMMA*dsa.mean()),
               dG_total=float(tot.mean()), dG_total_sd=float(tot.std(ddof=1)),
               ncont=float(np.mean([r['ncont'] for r in rows])))
    json.dump(out, open(os.path.join(workdir, '%s.mmgbsa.json' % tag), 'w'), indent=2)
    log('%s dG=%.2f (sd %.2f) dE_lj=%.2f dSASA=%.0f ncont=%.0f'
        % (tag, out['dG_total'], out['dG_total_sd'], out['dE_lj'], out['dSASA'], out['ncont']))
