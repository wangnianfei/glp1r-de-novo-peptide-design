#!/usr/bin/env python3
"""Render pristine studio-grade 3D structural figures with PyMOL (v2: closed ECD surface, proper DSS, optimal front views)."""
import os
from pymol import cmd

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, "repro_pkg")
ANA  = os.path.join(ROOT, "analysis")
OUT  = os.path.join(ROOT, "figures")
os.makedirs(OUT, exist_ok=True)

PDB_NAT  = f"{ANA}/native_glp1_ecd.pdb"
PDB_D62  = f"{BASE}/output/design_6_2/design_6_2_unrelaxed_rank_001_alphafold2_multimer_v3_model_2_seed_000.pdb"
PDB_F16W = f"{BASE}/output/confirm/results/confirm_F16W_unrelaxed_rank_001_alphafold2_multimer_v3_model_1_seed_000.pdb"

def setup_studio_style():
    cmd.bg_color("white")
    cmd.set("ray_opaque_background", 1)
    cmd.set("ray_trace_mode", 0)          # clean soft-lit studio look without harsh black interior edges
    cmd.set("ray_shadows", 0)             # clean flat shadows for ultra-crisp clarity
    cmd.set("two_sided_lighting", 1)
    cmd.set("ambient", 0.38)
    cmd.set("direct", 0.52)
    cmd.set("reflect", 0.35)
    cmd.set("specular", 0.22)
    cmd.set("shininess", 25)
    cmd.set("antialias", 2)
    cmd.set("orthoscopic", 1)
    cmd.set("depth_cue", 0)
    cmd.set("cartoon_fancy_helices", 1)
    cmd.set("cartoon_smooth_loops", 1)
    cmd.set("cartoon_oval_length", 1.15)
    cmd.set("cartoon_oval_width", 0.28)
    cmd.set("cartoon_loop_radius", 0.20)
    cmd.set("stick_radius", 0.17)
    cmd.set("dash_radius", 0.09)
    cmd.set("dash_gap", 0.22)
    cmd.set("dash_length", 0.24)
    cmd.set("surface_quality", 1)
    cmd.set("transparency_mode", 1)       # clean speckle-free transparency
    # Custom biotech palette
    cmd.set_color("ecd_gray",   [0.72, 0.78, 0.85])
    cmd.set_color("ecd_surf",   [0.86, 0.90, 0.94])
    cmd.set_color("ecd_hot",    [0.54, 0.76, 0.94])
    cmd.set_color("ecd_stick",  [0.32, 0.42, 0.54])
    cmd.set_color("nat_gold",   [0.92, 0.58, 0.08])
    cmd.set_color("d62_teal",   [0.05, 0.58, 0.53])
    cmd.set_color("d62_stick",  [0.05, 0.45, 0.42])
    cmd.set_color("f16w_rose",  [0.86, 0.16, 0.30])
    cmd.set_color("f16w_stick", [0.76, 0.13, 0.26])
    cmd.set_color("w16_amber",  [0.96, 0.62, 0.04])
    cmd.set_color("cys_yellow", [0.96, 0.78, 0.08])
    cmd.set_color("sb_gold",    [0.85, 0.44, 0.02])
    cmd.set_color("hb_blue",    [0.14, 0.39, 0.92])

# =========================================================================
# FIG P1: Triple Superposition (Native GLP-1 vs design_6_2 vs F16W on ECD)
# =========================================================================
cmd.reinitialize()
setup_studio_style()
cmd.load(PDB_NAT,  "nat")
cmd.load(PDB_D62,  "d62")
cmd.load(PDB_F16W, "f16w")
cmd.remove("hydro")
cmd.dss("nat")
cmd.dss("d62")
cmd.dss("f16w")
# Ensure native GLP-1 C-terminal helix (resi 5-25) and ECD secondary structure render cleanly
cmd.alter("nat and chain B and resi 5-25", "ss='H'")
cmd.rebuild("nat")

cmd.align("d62 and chain A and name CA",  "nat and chain A and name CA")
cmd.align("f16w and chain A and name CA", "nat and chain A and name CA")

# Use F16W's clean AF2 ECD cartoon+surface aligned to native 3IOL (0.57 Å RMSD) so ECD helices/sheets render crisply
cmd.create("ecd_obj", "f16w and chain A")
cmd.hide("everything")

cmd.show("cartoon", "ecd_obj")
cmd.color("ecd_gray", "ecd_obj")
cmd.show("surface", "ecd_obj")
cmd.set("surface_color", "ecd_surf", "ecd_obj")
cmd.set("surface_color", "ecd_hot", "ecd_obj and resi 1+2+3+4+7+8+11+39+40+41+60+61+62+63+93+95+100")
cmd.set("transparency", 0.42, "ecd_obj")

# Three aligned peptides in foreground
cmd.show("cartoon", "nat and chain B")
cmd.color("nat_gold", "nat and chain B")

cmd.show("cartoon", "d62 and chain B")
cmd.color("d62_teal", "d62 and chain B")

cmd.show("cartoon", "f16w and chain B")
cmd.color("f16w_rose", "f16w and chain B")

cmd.orient("ecd_obj or (nat and chain B) or (d62 and chain B) or (f16w and chain B)")
cmd.turn("y", 155)
cmd.turn("x", -16)
cmd.zoom("ecd_obj or (d62 and chain B) or (f16w and chain B)", buffer=2.2)
cmd.ray(2400, 1650)
cmd.png(f"{OUT}/pymol_superposition.png", dpi=300)
print("Saved pymol_superposition.png")

# =========================================================================
# FIG P2: Primary Lead F16W Global Complex (Front Groove View!)
# =========================================================================
cmd.reinitialize()
setup_studio_style()
cmd.load(PDB_F16W, "f16w")
cmd.remove("hydro")
cmd.dss("f16w")

cmd.create("ecd_obj", "f16w and chain A")
cmd.create("pep_obj", "f16w and chain B")
cmd.delete("f16w")
cmd.hide("everything")

# Clean closed ECD surface with soft blue hotspot groove
cmd.show("cartoon", "ecd_obj")
cmd.color("ecd_gray", "ecd_obj")
cmd.show("surface", "ecd_obj")
cmd.set("surface_color", "ecd_surf", "ecd_obj")
cmd.set("surface_color", "ecd_hot", "ecd_obj and resi 1+2+3+4+7+8+11+39+40+41+60+61+62+63+93+95+100")
cmd.set("transparency", 0.34, "ecd_obj")

# F16W helix in foreground
cmd.show("cartoon", "pep_obj")
cmd.color("f16w_rose", "pep_obj")

key_B = "pep_obj and resi 6+10+14+16+17+21+24+25"
key_A = "ecd_obj and resi 2+11+15+41+60+63"
cmd.show("sticks", f"({key_B} or {key_A}) and not name C+O+N")
cmd.show("sticks", "ecd_obj and resi 2 and name C+O+CA")
cmd.color("f16w_stick", f"{key_B} and elem C")
cmd.color("w16_amber",  "pep_obj and resi 16 and elem C")
cmd.color("ecd_stick",  f"{key_A} and elem C")
cmd.color("red",  "elem O")
cmd.color("blue", "elem N")

cmd.distance("sb1", "ecd_obj and resi 15 and name NH2", "pep_obj and resi 6 and name OE1")
cmd.distance("sb2", "ecd_obj and resi 15 and name NH1", "pep_obj and resi 10 and name OE2")
cmd.distance("hb1", "ecd_obj and resi 2 and name O",    "pep_obj and resi 25 and name NH2")
cmd.set("dash_color", "sb_gold", "sb1 sb2")
cmd.set("dash_color", "hb_blue", "hb1")
cmd.hide("labels", "sb1 sb2 hb1")

# Orient with pep_obj facing the camera!
cmd.orient("ecd_obj or pep_obj")
cmd.turn("y", 155)
cmd.turn("x", -15)
cmd.zoom("ecd_obj or pep_obj", buffer=2.2)
cmd.ray(2400, 1700)
cmd.png(f"{OUT}/pymol_f16w_complex.png", dpi=300)
print("Saved pymol_f16w_complex.png")

# =========================================================================
# FIG P3: Atomic Zoom-In of F16W Interface (W16 Pocket + R15 Clamp + Y24-W63)
# =========================================================================
cmd.set("ray_trace_mode", 1)
cmd.set("ray_trace_gain", 0.06)
cmd.hide("surface", "ecd_obj")
cmd.set("cartoon_transparency", 0.45, "ecd_obj")
cmd.set("cartoon_transparency", 0.22, "pep_obj")
cmd.set("stick_radius", 0.21)

zoom_B = "pep_obj and resi 6+10+14+16+17+24+25"
zoom_A = "ecd_obj and resi 2+8+11+15+41+60+61+63"
cmd.hide("sticks")
cmd.show("sticks", f"({zoom_B} or {zoom_A}) and not name C+O+N")
cmd.show("sticks", "ecd_obj and resi 2 and name C+O+CA")
cmd.color("f16w_stick", f"{zoom_B} and elem C")
cmd.color("w16_amber",  "pep_obj and resi 16 and elem C")
cmd.color("ecd_stick",  f"{zoom_A} and elem C")
cmd.color("red",  "elem O")
cmd.color("blue", "elem N")

cmd.distance("pi1", "ecd_obj and resi 41 and name CE2", "pep_obj and resi 16 and name CZ2")
cmd.distance("pi2", "ecd_obj and resi 63 and name CZ3", "pep_obj and resi 24 and name CE1")
cmd.set("dash_color", "d62_teal", "pi1 pi2")
cmd.hide("labels", "pi1 pi2")

cmd.select("focus_f16w", f"{zoom_B} or {zoom_A}")
cmd.orient("focus_f16w")
cmd.turn("x", 18)
cmd.turn("y", -14)
cmd.zoom("focus_f16w", buffer=4.5)
cmd.ray(2400, 1700)
cmd.png(f"{OUT}/pymol_f16w_zoom.png", dpi=300)
print("Saved pymol_f16w_zoom.png")

# =========================================================================
# FIG P4: Batch 1 Lead design_6_2 (Closed ECD Surface + C21-C29 Staple)
# =========================================================================
cmd.reinitialize()
setup_studio_style()
cmd.load(PDB_D62, "d62")
cmd.remove("hydro")
cmd.dss("d62")

cmd.create("ecd_obj", "d62 and chain A")
cmd.create("pep_obj", "d62 and chain B")
cmd.delete("d62")
cmd.hide("everything")

cmd.show("cartoon", "ecd_obj")
cmd.color("ecd_gray", "ecd_obj")
cmd.show("surface", "ecd_obj")
cmd.set("surface_color", "ecd_surf", "ecd_obj")
cmd.set("surface_color", "ecd_hot", "ecd_obj and resi 1+2+3+4+7+8+11+39+40+41+60+61+62+63+93+95+100")
cmd.set("transparency", 0.34, "ecd_obj")

cmd.show("cartoon", "pep_obj")
cmd.color("d62_teal", "pep_obj")

# C21-C29 disulfide staple emphasized
cmd.show("sticks", "pep_obj and resi 21+29 and (name CA+CB+SG)")
cmd.show("spheres", "pep_obj and resi 21+29 and name SG")
cmd.set("sphere_scale", 0.36)
cmd.color("cys_yellow", "pep_obj and resi 21+29 and (name CB+SG)")

# Key interface residues (R12-E3, R93-E48, E40-T47, F52/F53-Y41/W63)
key62_B = "pep_obj and resi 3+47+48+52+53"
key62_A = "ecd_obj and resi 11+12+40+41+63+93"
cmd.show("sticks", f"({key62_B} or {key62_A}) and not name C+O+N")
cmd.color("d62_stick", f"{key62_B} and elem C")
cmd.color("ecd_stick", f"{key62_A} and elem C")
cmd.color("red",  "elem O")
cmd.color("blue", "elem N")

cmd.distance("sb1", "ecd_obj and resi 12 and name NH1", "pep_obj and resi 3 and name OE2")
cmd.distance("sb2", "ecd_obj and resi 93 and name NH2", "pep_obj and resi 48 and name OE2")
cmd.distance("hb1", "ecd_obj and resi 40 and name OE2", "pep_obj and resi 47 and name OG1")
cmd.set("dash_color", "sb_gold", "sb1 sb2")
cmd.set("dash_color", "hb_blue", "hb1")
cmd.hide("labels", "sb1 sb2 hb1")

cmd.orient("ecd_obj or pep_obj")
cmd.turn("y", 22)
cmd.turn("x", -10)
cmd.zoom("ecd_obj or pep_obj", buffer=2.4)
cmd.ray(2400, 1700)
cmd.png(f"{OUT}/pymol_d62_complex.png", dpi=300)
print("Saved pymol_d62_complex.png")

print("ALL V2 PYMOL RENDERS COMPLETE!")
