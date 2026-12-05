import numpy as np
from pymol import cmd

PDB='/home/wangn/glp1r_project/output/05_refine/design_6_2/design_6_2_unrelaxed_rank_001_alphafold2_multimer_v3_model_2_seed_000.pdb'
OUT='/mnt/e/OneDrive/Desktop/design_6_2_rank001.png'

cmd.reinitialize()
cmd.load(PDB, 'complex')
cmd.bg_color('white')
cmd.hide('everything')
cmd.show('cartoon')
cmd.set('cartoon_transparency', 0.0)
cmd.set('cartoon_fancy_helices', 1)

# 链配色
cmd.color('gray70', 'chain A')
cmd.color('deepteal', 'chain B')

# 界面残基
iface_A='chain A and resi 2+3+4+5+7+8+11+12+39+40+41+60+61+62+63+90+93+95+98+99+100'
iface_B='chain B and resi 3+6+7+10+11+13+14+30+33+34+36+37+40+41+44+45+46+47+48+49+52+53+55+56'
cmd.select('iface_A', iface_A)
cmd.select('iface_B', iface_B)
cmd.show('sticks', 'iface_A or iface_B')
cmd.set('stick_radius', 0.18)
cmd.color('gray60', 'iface_A and elem C')
cmd.color('deepolive', 'iface_B and elem C')
cmd.color('red', 'elem O and (iface_A or iface_B)')
cmd.color('blue', 'elem N and (iface_A or iface_B)')

# 关键极性接触 (虚线, 无数字标签)
cmd.distance('sb1', '(chain A and resi 12 and name NH*)', '(chain B and resi 3 and name OE*)')
cmd.distance('sb2', '(chain A and resi 93 and name NH*)', '(chain B and resi 48 and name OE*)')
cmd.distance('hb1', '(chain A and resi 40 and name OE*)', '(chain B and resi 47 and name OG1)')
cmd.set('dash_color', 'yellow', 'sb1 sb2')
cmd.set('dash_color', 'orange', 'hb1')
cmd.set('dash_width', 2.5)
cmd.set('dash_gap', 0.25)
cmd.hide('labels', 'sb1 sb2 hb1')

# 链标签 -> 小字, 放两链外侧
A = np.array(cmd.centerofmass('chain A'))
B = np.array(cmd.centerofmass('chain B'))
v = A - B
v = v / np.linalg.norm(v)
margin = 26.0
cmd.pseudoatom('labA', pos=list(A + v * margin))
cmd.pseudoatom('labB', pos=list(B - v * margin))
cmd.label('labA', '"GLP-1R ECD  (A)"')
cmd.label('labB', '"design_6_2  (B)"')
cmd.hide('nonbonded', 'labA or labB')
cmd.show('label', 'labA or labB')
cmd.set('label_size', 13)
cmd.set('label_color', 'black')
cmd.set('label_font_id', 7)
cmd.set('label_shadow_mode', 0)

# 3D 质感: 阴影 + 高光 + 透视
cmd.set('ray_shadows', 1)
cmd.set('specular', 1)
cmd.set('spec_reflect', 0.35)
cmd.set('spec_power', 200)
cmd.set('ambient', 0.15)
cmd.set('orthoscopic', 0)
cmd.set('ray_shadow_decay_factor', 0.15)

# 取景: 略偏一个角度, 更有立体感
cmd.orient('complex')
cmd.turn('y', 18)
cmd.turn('x', -8)
cmd.zoom('complex or labA or labB', -6)
cmd.set('ray_opaque_background', 1)
cmd.set('antialias', 2)
cmd.ray(2400, 1800)
cmd.png(OUT, dpi=300)
print('SAVED:', OUT)
