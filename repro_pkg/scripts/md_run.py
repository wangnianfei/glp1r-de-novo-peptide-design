# -*- coding: utf-8 -*-
"""design_6_2 复合物 (GLP-1R ECD + 结合肽) 分子动力学模拟
OpenMM 8.6 + AMBER14SB + TIP3P, GPU 加速
"""
import os
from pdbfixer import PDBFixer
from openmm.app import (PDBFile, Modeller, ForceField, PME, HBonds,
                        Simulation, DCDReporter, StateDataReporter,
                        CheckpointReporter)
from openmm.app import element
from openmm import (LangevinMiddleIntegrator, MonteCarloBarostat,
                    CustomExternalForce, Platform)
from openmm.unit import (kelvin, picosecond, femtosecond, nanometer,
                         kilojoule_per_mole, molar, bar)

TEST_MODE = False         # True = 冒烟测试; False = 完整生产 100 ns
PROD_NS = 100.0

PDB = '/home/wangn/glp1r_project/output/05_refine/design_6_2/design_6_2_unrelaxed_rank_001_alphafold2_multimer_v3_model_2_seed_000.pdb'
OUTDIR = '/home/wangn/glp1r_project/md'
os.makedirs(OUTDIR, exist_ok=True)

# ---------------- 1. 体系准备 ----------------
print('[1/5] PDBFixer 修复结构 ...')
fixer = PDBFixer(PDB)
fixer.findMissingResidues()
fixer.findNonstandardResidues()
fixer.replaceNonstandardResidues()
fixer.removeHeterogens(True)
fixer.findMissingAtoms()
fixer.addMissingAtoms()

forcefield = ForceField('amber14-all.xml', 'amber14/tip3p.xml')
modeller = Modeller(fixer.topology, fixer.positions)

# ---------------- 2. 加氢 + 二硫键 (addHydrogens 自动检测) ----------------
print('[2/5] 加氢 + 二硫键建模 ...')
variants = modeller.addHydrogens(forcefield)  # 原地修改; 返回每残基变体名
residues = list(modeller.topology.residues())
renamed = 0
for i, v in enumerate(variants):
    if v is not None and i < len(residues):
        residues[i].name = v
        renamed += 1
print(f'  重命名残基 {renamed} 个 (CYX=二硫键半胱氨酸, HID=组氨酸质子态)')

# ---------------- 3. 溶剂化 + 离子 ----------------
print('[3/5] 加溶剂与离子 (TIP3P, 0.15 M NaCl) ...')
modeller.addSolvent(forcefield, model='tip3p', padding=1.0 * nanometer,
                    ionicStrength=0.15 * molar, neutralize=True)
n_atoms = modeller.topology.getNumAtoms()
box = modeller.topology.getPeriodicBoxVectors()
print(f'  总原子数: {n_atoms}')
boxnm = [[round(float(x), 2) for x in v.value_in_unit(nanometer)] for v in box]
print(f'  盒子边长: {boxnm} nm')

# ---------------- 4. 力场系统 ----------------
print('[4/5] 构建力场系统 ...')
system = forcefield.createSystem(modeller.topology, nonbondedMethod=PME,
                                 nonbondedCutoff=1.0 * nanometer,
                                 constraints=HBonds, rigidWater=True)

# 位置约束 (蛋白重原子) 用于平衡
restraint = CustomExternalForce('k*periodicdistance(x, y, z, x0, y0, z0)^2')
restraint.addGlobalParameter('k', 1000 * kilojoule_per_mole / nanometer**2)
restraint.addPerParticleParameter('x0')
restraint.addPerParticleParameter('y0')
restraint.addPerParticleParameter('z0')
for i, atom in enumerate(modeller.topology.atoms()):
    if atom.residue.name not in ('HOH', 'Na+', 'Cl-') and atom.element is not element.hydrogen:
        pos = modeller.positions[i].value_in_unit(nanometer)
        restraint.addParticle(i, [pos[0], pos[1], pos[2]])
system.addForce(restraint)

integrator = LangevinMiddleIntegrator(300 * kelvin, 1 / picosecond, 2 * femtosecond)
platform = Platform.getPlatformByName('CUDA')
print('  平台:', platform.getName())

simulation = Simulation(modeller.topology, system, integrator, platform)
simulation.context.setPositions(modeller.positions)

# ---------------- 5. 最小化 + 平衡 + 生产 ----------------
print('[5/5] 最小化 + 平衡 + 生产 ...')
simulation.minimizeEnergy(maxIterations=2000)
state = simulation.context.getState(getEnergy=True)
print(f'  最小化后势能: {state.getPotentialEnergy().value_in_unit(kilojoule_per_mole):.1f} kJ/mol')

simulation.context.setVelocitiesToTemperature(300 * kelvin)

nvt_steps = 1000 if TEST_MODE else 50000    # 2 ps / 100 ps
simulation.step(nvt_steps)
print(f'  NVT 平衡完成 ({nvt_steps} 步)')

system.addForce(MonteCarloBarostat(1 * bar, 300 * kelvin))
simulation.context.reinitialize(preserveState=True)
simulation.context.setParameter('k', 100 * kilojoule_per_mole / nanometer**2)

npt_steps = 1000 if TEST_MODE else 50000    # 2 ps / 100 ps
simulation.step(npt_steps)
print(f'  NPT 平衡完成 ({npt_steps} 步)')

simulation.context.setParameter('k', 0 * kilojoule_per_mole / nanometer**2)

if TEST_MODE:
    prod_steps = 5000
    report_interval = 100
else:
    prod_steps = int(PROD_NS * 1e6 / 2)     # 2 fs, 100 ns = 50M 步
    report_interval = 5000                  # 每 10 ps

simulation.reporters.append(StateDataReporter(
    os.path.join(OUTDIR, 'md_log.txt'), report_interval,
    step=True, time=True, potentialEnergy=True, temperature=True,
    volume=True, density=True, speed=True))
simulation.reporters.append(DCDReporter(
    os.path.join(OUTDIR, 'traj.dcd'), 50000 if not TEST_MODE else 100))
if not TEST_MODE:
    simulation.reporters.append(CheckpointReporter(
        os.path.join(OUTDIR, 'chk.cpt'), 2500000))  # 每 5 ns

print(f'  生产模拟: {prod_steps} 步 ...')
simulation.step(prod_steps)

final_pos = simulation.context.getState(getPositions=True).getPositions()
PDBFile.writeFile(simulation.topology, final_pos,
                  open(os.path.join(OUTDIR, 'final.pdb'), 'w'))
print('完成! 最终结构已保存: final.pdb')
