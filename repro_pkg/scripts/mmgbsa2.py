
"""Single-trajectory MM/GBSA + interface metrics for all replicas of one system."""
import sys, os, json, math, time, builtins
import numpy as np
from openmm.app import *
from openmm import *
from openmm.unit import *

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dcdread import read_dcd

name   = sys.argv[1]
start_ns = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
stride   = int(sys.argv[3]) if len(sys.argv) > 3 else 4      # in 50 ps frames
sa_every = int(sys.argv[4]) if len(sys.argv) > 4 else 4      # in analysed frames
REPS = [int(x) for x in os.environ.get('REPS', '1,2,3').split(',')]

MD = '/home/wangn/glp1r_project/md2'
workdir = os.path.join(MD, name)
KJ2KC = 1/4.184
T0 = time.time()
def log(*a):
    print("[%7.1fs] " % (time.time()-T0) + " ".join(str(x) for x in a), flush=True)

pdb = PDBFile(os.path.join(workdir, 'prepared.pdb'))
ff = ForceField('amber14-all.xml', 'implicit/gbn2.xml')

def subset(chains):
    mod = Modeller(pdb.topology, pdb.positions)
    idx = [a.index for a in mod.topology.atoms() if a.residue.chain.id in chains]
    mod.delete([a for a in mod.topology.atoms() if a.residue.chain.id not in chains])
    return mod, np.array(idx)

mods = {'c': Modeller(pdb.topology, pdb.positions), 'r': None, 'l': None}
masks = {'c': np.arange(pdb.topology.getNumAtoms())}
mods['r'], masks['r'] = subset(('A',))
mods['l'], masks['l'] = subset(('B',))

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
                    c, sg, eps = f.getParticleParameters(i)
                    f.setParticleParameters(i, 0.0*elementary_charge, sg, eps)
                for i in range(f.getNumExceptions()):
                    p1, p2, c, sg, eps = f.getExceptionParameters(i)
                    f.setExceptionParameters(i, p1, p2, 0.0*elementary_charge**2, sg, eps)
    return s

_pname = os.environ.get('MMGBSA_PLATFORM', 'CUDA')
plat = Platform.getPlatformByName(_pname)
props = {'CudaPrecision': 'mixed'} if _pname == 'CUDA' else ({'Threads': '8'} if _pname == 'CPU' else {})
ctx = {}
for k in ('c', 'r', 'l'):
    for mode in ('full', 'noGB', 'LJ'):
        s = build(mods[k], mode)
        ctx[(k, mode)] = Context(s, VerletIntegrator(0.002*picoseconds), plat, props)
        if k == 'c' and mode == 'full':
            q = builtins.sum(f.getParticleParameters(i)[0]._value for f in s.getForces()
                             if f.__class__.__name__ == 'NonbondedForce'
                             for i in range(s.getNumParticles()))
log("platform %s, 9 contexts ready, total charge %.2f" % (_pname, q))

def energy(key, pos_nm, mask):
    c = ctx[key]
    c.setPositions([Vec3(float(p[0]), float(p[1]), float(p[2])) for p in pos_nm[mask]])
    return c.getState(getEnergy=True).getPotentialEnergy()._value

# ---- SASA ----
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
    return float((acc.reshape(len(sel), NPTS).sum(1)/NPTS * 4*np.pi*r*r).sum())

chainA_heavy = np.array([a.index for a in atoms_l if a.residue.chain.id == 'A' and a.element.symbol != 'H'])
chainB_heavy = np.array([a.index for a in atoms_l if a.residue.chain.id == 'B' and a.element.symbol != 'H'])
GAMMA = 0.0072

for rep in REPS:
    tag = '%s_r%d' % (name, rep)
    dcd_path = os.path.join(workdir, '%s.dcd' % tag)
    if not os.path.exists(dcd_path):
        log('skip', tag); continue
    X = read_dcd(dcd_path)*0.1
    nfr = len(X)
    start = int(start_ns*1000/50)
    frames = list(range(start, nfr, stride))
    log('%s frames=%d analysing %d from %.1f ns' % (tag, nfr, len(frames), start*0.05))
    rows = []
    t1 = time.time()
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
        A = pos[chainA_heavy]*10; B = pos[chainB_heavy]*10
        d2 = ((B[:, None, :]-A[None, :, :])**2).sum(2)
        ncont = int((d2 < 4.5**2).sum())
        sa = None
        if n % sa_every == 0:
            sc = sasa(pos, masks['c']); sr = sasa(pos, masks['r']); sl = sasa(pos, masks['l'])
            sa = (sc, sr, sl, sc-sr-sl)
        rows.append(dict(n=n, t_ns=round(fi*0.05, 2), dE_lj=dE_lj, dE_coul=dE_coul,
                         dE_gb=dE_gb, dG_gb=dG_gb, ncont=ncont, sasa=sa))
        if n == 0:
            log('  first frame done in %.1fs -> ~%.2f s/frame' % (time.time()-t1, time.time()-t1))
        if n and n % 25 == 0:
            log('  %d/%d  %.1f ns  dE_lj=%.1f dE_coul=%.1f dE_gb=%.1f dG=%.1f'
                % (n, len(frames), fi*0.05, dE_lj, dE_coul, dE_gb, dG_gb))
    import csv
    with open(os.path.join(workdir, '%s.mmgbsa.csv' % tag), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['frame','t_ns','dE_lj','dE_coul','dE_gb','dG_gb','ncont',
                    'sasa_c','sasa_r','sasa_l','dSASA','dG_sa','dG_total'])
        for r in rows:
            base = [r['n'], r['t_ns'], '%.3f'%r['dE_lj'], '%.3f'%r['dE_coul'], '%.3f'%r['dE_gb'],
                    '%.3f'%r['dG_gb'], r['ncont']]
            if r['sasa']:
                sc, sr, sl, dsa = r['sasa']; gsa = GAMMA*dsa
                w.writerow(base + ['%.1f'%sc, '%.1f'%sr, '%.1f'%sl, '%.1f'%dsa,
                                   '%.3f'%gsa, '%.3f'%(r['dG_gb']+gsa)])
            else:
                w.writerow(base + ['']*6)
    dsa = np.array([r['sasa'][3] for r in rows if r['sasa']])
    dG  = np.array([r['dG_gb'] for r in rows])
    dLJ = np.array([r['dE_lj'] for r in rows])
    tot = dG + GAMMA*dsa
    out = dict(tag=tag, n_frames=len(rows), t_start_ns=start*0.05,
               dE_lj=float(dLJ.mean()), dE_lj_sd=float(dLJ.std(ddof=1)),
               dG_gb=float(dG.mean()), dG_gb_sd=float(dG.std(ddof=1)),
               dSASA=float(dsa.mean()), dG_sa=float(GAMMA*dsa.mean()),
               dG_total=float(tot.mean()), dG_total_sd=float(tot.std(ddof=1)),
               ncont=float(np.mean([r['ncont'] for r in rows])))
    json.dump(out, open(os.path.join(workdir, '%s.mmgbsa.json' % tag), 'w'), indent=2)
    log('%s  dG_total=%.2f (sd %.2f)  dE_lj=%.2f  dSASA=%.0f  ncont=%.0f'
        % (tag, out['dG_total'], out['dG_total_sd'], out['dE_lj'], out['dSASA'], out['ncont']))
