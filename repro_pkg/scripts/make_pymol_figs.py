from pymol import cmd

PDB = '/home/wangn/glp1r_project/output/05_refine/design_6_2/design_6_2_unrelaxed_rank_001_alphafold2_multimer_v3_model_2_seed_000.pdb'
OUT = '/home/wangn/glp1r_project/report/'

iface_A = 'chain A and resi 2+3+4+5+7+8+11+12+39+40+41+60+61+62+63+90+93+95+98+99+100'
iface_B = 'chain B and resi 3+6+7+10+11+13+14+30+33+34+36+37+40+41+44+45+46+47+48+49+52+53+55+56'

cmd.reinitialize()
cmd.load(PDB, 'm')
cmd.bg_color('white')

# 通用质感
cmd.set('ray_shadows', 1)
cmd.set('specular', 1)
cmd.set('spec_reflect', 0.35)
cmd.set('ambient', 0.15)
cmd.set('orthoscopic', 0)
cmd.set('ray_opaque_background', 1)
cmd.set('antialias', 2)

# ---------- 图5: 整体三级结构 ----------
cmd.hide('everything')
cmd.show('cartoon')
cmd.set('cartoon_fancy_helices', 1)
cmd.color('gray70', 'chain A')
cmd.color('deepteal', 'chain B')
cmd.select('ifA', iface_A)
cmd.select('ifB', iface_B)
cmd.show('sticks', 'ifA or ifB')
cmd.set('stick_radius', 0.18)
cmd.color('gray60', 'ifA and elem C')
cmd.color('deepolive', 'ifB and elem C')
cmd.color('red', 'elem O and (ifA or ifB)')
cmd.color('blue', 'elem N and (ifA or ifB)')
cmd.distance('sb1', '(chain A and resi 12 and name NH*)', '(chain B and resi 3 and name OE*)')
cmd.distance('sb2', '(chain A and resi 93 and name NH*)', '(chain B and resi 48 and name OE*)')
cmd.distance('hb1', '(chain A and resi 40 and name OE*)', '(chain B and resi 47 and name OG1)')
cmd.set('dash_color', 'yellow', 'sb1 sb2')
cmd.set('dash_color', 'orange', 'hb1')
cmd.set('dash_width', 2.5)
cmd.hide('labels', 'sb1 sb2 hb1')
cmd.orient('m')
cmd.turn('y', 18)
cmd.turn('x', -8)
cmd.zoom('m', -5)
cmd.ray(2000, 1500)
cmd.png(OUT + 'fig_tertiary.png', dpi=300)

# ---------- 图6: 界面放大 ----------
cmd.hide('everything')
cmd.show('cartoon')
cmd.color('gray80', 'chain A')
cmd.color('deepteal', 'chain B')
cmd.set('cartoon_transparency', 0.55, 'm')
cmd.show('sticks', 'ifA or ifB')
cmd.set('stick_radius', 0.22)
cmd.color('gray60', 'ifA and elem C')
cmd.color('deepolive', 'ifB and elem C')
cmd.color('red', 'elem O and (ifA or ifB)')
cmd.color('blue', 'elem N and (ifA or ifB)')
cmd.show('dashes', 'sb1 sb2 hb1')
cmd.hide('labels', 'sb1 sb2 hb1')
# 界面接触残基的周围 8 埃内都纳入取景
cmd.select('zoomsel', 'byres (ifA or ifB) around 6')
cmd.orient('zoomsel')
cmd.zoom('zoomsel', -2)
cmd.ray(2000, 1500)
cmd.png(OUT + 'fig_interface.png', dpi=300)

# ---------- 图7: 表面互补 ----------
cmd.hide('everything')
cmd.show('surface', 'chain A')
cmd.color('gray75', 'chain A')
cmd.set('surface_color', 'gray75', 'chain A')
cmd.set('transparency', 0.25, 'chain A')
cmd.show('cartoon', 'chain B')
cmd.color('deepteal', 'chain B')
cmd.show('sticks', 'chain B')
cmd.color('deepolive', 'chain B and elem C')
cmd.color('red', 'chain B and elem O')
cmd.color('blue', 'chain B and elem N')
cmd.orient('m')
cmd.turn('y', 18)
cmd.turn('x', -8)
cmd.zoom('m', -5)
cmd.ray(2000, 1500)
cmd.png(OUT + 'fig_surface.png', dpi=300)

print('PyMOL 图完成: fig_tertiary.png, fig_interface.png, fig_surface.png')
