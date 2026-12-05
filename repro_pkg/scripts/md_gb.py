
"""Implicit-solvent (GB-Neck2) MD driver for the GLP-1R binder variants."""
import sys, os, time
from openmm.app import *
from openmm import *
from openmm.unit import *

name, src, outdir, rep, prod_ns = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
os.makedirs(outdir, exist_ok=True)
tag = f"{name}_r{rep}"
logf = open(os.path.join(outdir, f"{tag}.run.log"), "a", buffering=1)
def P(*a):
    s = " ".join(str(x) for x in a); print(s); logf.write(s + "\n")

prep_pdb = os.path.join(outdir, "prepared.pdb")
sys_xml  = os.path.join(outdir, "system.xml")
if not os.path.exists(sys_xml):
    import pdbfixer
    fixer = pdbfixer.PDBFixer(src)
    fixer.removeHeterogens(keepWater=False)
    fixer.findMissingResidues(); fixer.findMissingAtoms()
    fixer.addMissingAtoms(); fixer.addMissingHydrogens(7.0)
    ff = ForceField('amber14-all.xml', 'implicit/gbn2.xml')
    system = ff.createSystem(fixer.topology, nonbondedMethod=NoCutoff,
                             constraints=HBonds, soluteDielectric=1.0, solventDielectric=78.5)
    PDBFile.writeFile(fixer.topology, fixer.positions, open(prep_pdb, 'w'))
    open(sys_xml, 'w').write(XmlSerializer.serialize(system))
    P("built system:", system.getNumParticles(), "atoms")

pdb = PDBFile(prep_pdb)
system = XmlSerializer.deserialize(open(sys_xml).read())
system.addForce(CMMotionRemover())
integ = LangevinMiddleIntegrator(300*kelvin, 1/picosecond, 0.002*picoseconds)
integ.setRandomNumberSeed(int(rep)*7919 + 13)
plat = Platform.getPlatformByName('CUDA')
sim = Simulation(pdb.topology, system, integ, plat, {'CudaPrecision':'mixed'})
sim.context.setPositions(pdb.positions)

t0 = time.time()
sim.minimizeEnergy(maxIterations=5000, tolerance=10*kilojoule_per_mole/nanometer)
P("minimized %.0fs E=%.0f kJ/mol" % (time.time()-t0,
  sim.context.getState(getEnergy=True).getPotentialEnergy()._value))

sim.context.setVelocitiesToTemperature(300*kelvin, int(rep)*7919+13)
DOF = 3*system.getNumParticles() - 3 - system.getNumConstraints()
sim.reporters.append(StateDataReporter(os.path.join(outdir, f"{tag}.eq.log"), 250,
                     step=True, time=True, potentialEnergy=True, temperature=True, separator=","))
sim.step(int(500/2))
sim.reporters.clear()
st = sim.context.getState(getPositions=True, getEnergy=True)
P("equilibrated 500 ps  E=%.0f  T=%.1f K" % (st.getPotentialEnergy()._value,
  2*st.getKineticEnergy()._value/(0.0083145*DOF)))

with open(os.path.join(outdir, f"{tag}_eq.pdb"), 'w') as f:
    PDBFile.writeFile(pdb.topology, st.getPositions(), f)

nsteps = int(prod_ns*500000)   # 2 fs/step
sim.reporters.append(DCDReporter(os.path.join(outdir, f"{tag}.dcd"), 25000))   # 50 ps frames
sim.reporters.append(StateDataReporter(os.path.join(outdir, f"{tag}.prod.log"), 500,
                     step=True, time=True, potentialEnergy=True, temperature=True,
                     speed=True, separator=","))
sim.reporters.append(CheckpointReporter(os.path.join(outdir, f"{tag}.chk"), 5000))
P("production %.1f ns (%d steps)" % (prod_ns, nsteps))
import json as _json
_json.dump({"dt_ps": 50.0, "frame_interval_steps": 25000, "n_atoms": pdb.topology.getNumAtoms()},
           open(os.path.join(outdir, f"{tag}.meta.json"), 'w'))
t0 = time.time()
for k in range(0, nsteps, 5000):
    sim.step(min(5000, nsteps-k))
    st = sim.context.getState(getEnergy=True)
    P("  prod %5.1f ns  %5.1f ns/day  E=%.0f  T=%.0f" % ((k+min(5000,nsteps-k))*0.002/1000,
      (k+min(5000,nsteps-k))*0.002/1000*86400/(time.time()-t0), st.getPotentialEnergy()._value,
      2*st.getKineticEnergy()._value/(0.0083145*DOF)))
with open(os.path.join(outdir, f"{tag}_final.pdb"), 'w') as f:
    PDBFile.writeFile(pdb.topology, sim.context.getState(getPositions=True).getPositions(), f)
P("DONE %s %.1f ns in %.2f h" % (tag, prod_ns, (time.time()-t0)/3600))
