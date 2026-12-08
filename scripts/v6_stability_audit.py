"""Exact V6 Ultra-Long, Razor-Thin, Single-Light Monocoque Quad-Duct Hydrostatics Audit."""

import math
from pathlib import Path
from antigravity_cad import sc_client as SC

sc = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid\cad\squid_rov_blockout_v6.sc")
ev = SC.eval_design(sc)
bmap = {b["name"]: b for b in ev["bodies"]}


def binfo(name):
    b = bmap[name]
    vol_L = b.get("volume_mm3", b.get("volume", 0.0)) / 1e6
    bb = b["bbox"]
    cx = 0.5 * (bb["min"][0] + bb["max"][0])
    cz = 0.5 * (bb["min"][2] + bb["max"][2])
    return vol_L, cx, cz


vf_d, xfd, zfd = binfo("Foam_Dorsal_Spine")
vf_top, xftop, zftop = binfo("Foam_Shroud_TopSaddle")
vf_s1, xfs, zfs = binfo("Foam_Shroud_SideSaddles")
vf_s2, _, _ = binfo("Foam_Shroud_SideSaddles (2)")
vf_side = vf_s1 + vf_s2
vf_t, xft, zft = binfo("Foam_Tailboom_Upper")
tot_f = vf_d + vf_top + vf_side + vf_t

print("MEASURED V6 BLOCKOUT FOAM (ALL REAL CARVED B-REP VOLUMES):")
print(f"  Foam_Dorsal_Spine (52mm) : {vf_d:.3f} L  @ X={xfd:+.1f} mm, Z={zfd:+.1f} mm")
print(f"  Foam_Shroud_TopSaddle    : {vf_top:.3f} L  @ X={xftop:+.1f} mm, Z={zftop:+.1f} mm")
print(f"  Foam_Shroud_SideSaddles  : {vf_side:.3f} L  @ X={xfs:+.1f} mm, Z={zfs:+.1f} mm")
print(f"  Foam_Tailboom_Upper      : {vf_t:.3f} L  @ X~-380 mm, Z~+42 mm")
print(f"  TOTAL MEASURED V6 FOAM   : {tot_f:.3f} L")

r_out = 0.05715
v_wte = math.pi * r_out ** 2 * 0.436 * 1000.0 + (2.0 / 3.0) * math.pi * (0.04725 ** 3) * 1000.0
rho_f = 0.192  # 12 lb/ft3 closed-cell buoyancy foam (net lift = +0.808 kg/L)

items = [
    ("4in Tube+Flanges+Dome (incl 3.24L air)", 1.535, v_wte, +4.0, 0.0),
    ("Rear Penetrators (7x)",                  0.165, 0.032, -228.0, 0.0),
    ("2x Zeee 6S LiPos (12S tandem)",          1.936, 0.000, 0.0, -13.9),
    ("Internal Sled + Pi/FC/ESC/Cam/Wires",    0.480, 0.000, -10.0, +6.0),
    ("1x Single Flush Lumen R2 Light",         0.135, 0.065, +145.0, +80.0),
    ("4x Flipsky F5085 Motors + Short Cables", 3.500, 0.726, -175.0, 0.0),
    ("4x 120mm Shrouded Props + Spinners",     0.260, 0.200, -234.0, 0.0),
    ("Printed Fairings + QuadShroud (ASA)",    2.400, 2.243, -195.0, +6.0),
    ("SS316 Fasteners",                        0.170, 0.021, -120.0, 0.0),
    ("FOAM: Razor 52mm Dorsal Spine",          vf_d * rho_f, vf_d, xfd, zfd),
    ("FOAM: Shroud Top Saddle Dead Spot",      vf_top * rho_f, vf_top, xftop, zftop),
    ("FOAM: Long Side Saddle Dead Spots",      vf_side * rho_f, vf_side, xfs, zfs),
    ("FOAM: Tailboom Upper",                   vf_t * rho_f, vf_t, -380.0, +42.0),
]

mt = sum(x[1] for x in items)
vt = sum(x[2] for x in items)
cgx = sum(x[1] * x[3] for x in items) / mt
cgz = sum(x[1] * x[4] for x in items) / mt
cbx = sum(x[2] * x[3] for x in items) / vt
cbz = sum(x[2] * x[4] for x in items) / vt
pitch = math.degrees(math.atan2(cbx - cgx, cbz - cgz))
print(f"\nV6 MEASURED HYDROSTATICS (ASA + 12 lb/ft3 Foam):")
print(f"  Dry={mt:.2f} kg | Disp={vt:.2f} L | Net Buoyancy={vt - mt:+.2f} kg FW")
print(f"  CG = ({cgx:+.1f} mm, Z={cgz:+.1f} mm) | CB = ({cbx:+.1f} mm, Z={cbz:+.1f} mm)")
print(f"  CB_x - CG_x = {cbx - cgx:+.1f} mm | BG_z = {cbz - cgz:+.1f} mm | Static Pitch = {pitch:+.1f} deg")
print(f"  Roll Righting Torque @ 90 deg = {mt * 9.81 * (cbz - cgz) / 1000.0:.2f} N-m")
qs_bb = bmap["Blk_QuadShroud"]["bbox"]
lx = qs_bb["max"][0] - qs_bb["min"][0]
ly = (qs_bb["max"][1] - qs_bb["min"][1]) / 2.0
lz = (qs_bb["max"][2] - qs_bb["min"][2]) / 2.0
print(f"  QuadShroud 1/4 Quadrant Print Box = {lx:.1f} x {ly:.1f} x {lz:.1f} mm (overall shroud {2*ly:.1f} x {2*lz:.1f} mm!)")
