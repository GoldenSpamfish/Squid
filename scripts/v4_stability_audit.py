"""Exact V4 Blended Quad-Duct CG vs CB Pitch-Moment & Roll-Stability Audit."""

import math
from pathlib import Path
from antigravity_cad import sc_client as SC

sc = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid\cad\squid_rov_blockout_v4.sc")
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
vf_t, xft, zft = binfo("Foam_Tailboom_Upper")
vf_u1, xfu, zfu = binfo("Foam_UpperDuct_UR")
vf_u2, _, _ = binfo("Foam_UpperDuct_UR (2)")
vf_ud = vf_u1 + vf_u2

print("MEASURED V4 BLOCKOUT FOAM:")
print(f"  Foam_Dorsal_Spine    : {vf_d:.3f} L  @ X={xfd:+.1f} mm, Z={zfd:+.1f} mm")
print(f"  Foam_UpperDuct (2x)  : {vf_ud:.3f} L  @ X={xfu:+.1f} mm, Z={zfu:+.1f} mm")
print(f"  Foam_Tailboom_Upper  : {vf_t:.3f} L  @ X~-338 mm, Z~+46 mm")
print(f"  TOTAL MEASURED FOAM  : {vf_d + vf_ud + vf_t:.3f} L")

r_out = 0.05715
v_wte = math.pi * r_out ** 2 * 0.436 * 1000.0 + (2.0 / 3.0) * math.pi * (0.04725 ** 3) * 1000.0
rho_f = 0.192  # 12 lb/ft3 closed-cell buoyancy foam (net lift = +0.808 kg/L)

items = [
    ("4in Tube+Flanges+Dome (incl 3.24L air)", 1.535, v_wte, +4.0, 0.0),
    ("Rear Penetrators (8x)",                  0.180, 0.035, -228.0, 0.0),
    ("2x Zeee 6S LiPos (12S tandem)",          1.936, 0.000, 0.0, -13.9),
    ("Internal Sled + Pi/FC/ESC/Cam/Wires",    0.480, 0.000, -10.0, +6.0),
    ("2x Flush Lumen R2 Lights",               0.270, 0.130, +145.0, +83.0),
    ("4x Flipsky F5085 Motors + Short Cables", 3.500, 0.726, -175.0, 0.0),
    ("4x 140mm Shrouded Props + Spinners",     0.340, 0.260, -234.0, 0.0),
    ("Printed Fairings + 4x Blended Ducts (ASA)", 2.350, 2.196, -165.0, +10.0),
    ("SS316 Fasteners",                        0.180, 0.022, -120.0, 0.0),
    ("FOAM: Dorsal Spine",                     vf_d * rho_f, vf_d, xfd, zfd),
    ("FOAM: Upper 2 Blended Duct Roots",       vf_ud * rho_f, vf_ud, xfu, zfu),
    ("FOAM: Tailboom Upper",                   vf_t * rho_f, vf_t, -338.0, +46.0),
]

mt = sum(x[1] for x in items)
vt = sum(x[2] for x in items)
cgx = sum(x[1] * x[3] for x in items) / mt
cgz = sum(x[1] * x[4] for x in items) / mt
cbx = sum(x[2] * x[3] for x in items) / vt
cbz = sum(x[2] * x[4] for x in items) / vt
pitch = math.degrees(math.atan2(cbx - cgx, cbz - cgz))
print(f"\nV4 MEASURED HYDROSTATICS (ASA + 12 lb/ft3 Foam):")
print(f"  Dry={mt:.2f} kg | Disp={vt:.2f} L | Net Buoyancy={vt - mt:+.2f} kg FW")
print(f"  CG = ({cgx:+.1f} mm, Z={cgz:+.1f} mm) | CB = ({cbx:+.1f} mm, Z={cbz:+.1f} mm)")
print(f"  CB_x - CG_x = {cbx - cgx:+.1f} mm | BG_z = {cbz - cgz:+.1f} mm | Static Pitch = {pitch:+.1f} deg")
print(f"  Roll Righting Torque @ 90 deg = {mt * 9.81 * (cbz - cgz) / 1000.0:.2f} N-m")
