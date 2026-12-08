"""Exact V3 CG vs CB Pitch-Moment & Roll-Stability Audit (measured from squid_rov_blockout_v3.sc)."""

import math
from pathlib import Path
from antigravity_cad import sc_client as SC

sc = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid\cad\squid_rov_blockout_v3.sc")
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
print("MEASURED V3 BLOCKOUT FOAM:")
print(f"  Foam_Dorsal_Spine   : {vf_d:.3f} L  @ bbox_ctr X={xfd:+.1f} mm, Z={zfd:+.1f} mm")
print(f"  Foam_Tailboom_Upper : {vf_t:.3f} L  @ bbox_ctr X={xft:+.1f} mm, Z={zft:+.1f} mm (true frustum centroid X~-335, Z~+45)")
print(f"  TOTAL MEASURED FOAM : {vf_d + vf_t:.3f} L")

r_out = 0.05715
v_tube = math.pi * r_out ** 2 * 0.400 * 1000.0
v_flf = math.pi * r_out ** 2 * 0.018 * 1000.0
v_dome = (2.0 / 3.0) * math.pi * (0.04725 ** 3) * 1000.0
v_flr = math.pi * r_out ** 2 * 0.018 * 1000.0

rho_f = 0.192  # 12 lb/ft3 closed-cell buoyancy foam (net lift = +0.808 kg/L)

items = [
    # Name, dry_kg, disp_L, X_mm, Z_mm
    ("4in Tube+Flanges+Dome (incl 3.24L air)", 1.535, v_tube + v_flf + v_dome + v_flr, +4.0, 0.0),
    ("Rear Penetrators (8x)",                  0.180, 0.035, -228.0, 0.0),
    ("2x Zeee 6S LiPos (12S tandem)",          1.936, 0.000, 0.0, -13.9),
    ("Internal Sled + Pi/FC/ESC/Cam/Wires",    0.480, 0.000, -10.0, +6.0),
    ("2x Flush Lumen R2 Lights",               0.270, 0.130, +145.0, +82.0),
    ("4x Flipsky F5085 Motors + Short Cables", 3.500, 0.726, -157.0, 0.0),
    ("4x 140mm Props + Spinners",              0.340, 0.260, -222.0, 0.0),
    ("Printed Fairings & Arms (ASA hollowed)", 1.850, 1.729, -135.0, +12.0),
    ("SS316 Fasteners",                        0.160, 0.020, -100.0, 0.0),
    ("FOAM: Dorsal Spine (1.334 L)",           vf_d * rho_f, vf_d, xfd, zfd),
    ("FOAM: Tailboom Upper (1.807 L)",         vf_t * rho_f, vf_t, -335.0, +45.0),
]

print("\n=== ITEMIZED NET WET FORCE TABLE (ASA + 12 lb/ft3 Foam) ===")
print(f"{'Subsystem':40s} | {'Dry kg':>6s} | {'Disp L':>6s} | {'NetWet':>7s} | {'X mm':>6s} | {'Z mm':>6s}")
print("-" * 86)
mt = vt = 0.0
for n, m, v, x, z in items:
    nw = v - m
    mt += m
    vt += v
    print(f"{n:40s} | {m:6.2f} | {v:6.2f} | {nw:+7.2f} | {x:+6.1f} | {z:+6.1f}")

cgx = sum(m * x for _, m, v, x, z in items) / mt
cgz = sum(m * z for _, m, v, x, z in items) / mt
cbx = sum(v * x for _, m, v, x, z in items) / vt
cbz = sum(v * z for _, m, v, x, z in items) / vt
pitch = math.degrees(math.atan2(cbx - cgx, cbz - cgz))
print("-" * 86)
print(f"TOTAL: Dry={mt:.2f} kg | Disp={vt:.2f} L | Net Buoyancy={vt - mt:+.2f} kg")
print(f"CG = ({cgx:+.1f} mm, Z={cgz:+.1f} mm)")
print(f"CB = ({cbx:+.1f} mm, Z={cbz:+.1f} mm)")
print(f"Longitudinal offset (CB_x - CG_x) = {cbx - cgx:+.1f} mm  (NEG = tail lifts UP / nose pitches DOWN!)")
print(f"Vertical stability  (CB_z - CG_z) = {cbz - cgz:+.1f} mm  (POS = passively upright; >+15mm is solid)")
print(f"Static Equilibrium Pitch Angle    = {pitch:+.1f} deg  (+ = nose up, - = nose down)")
print(f"Roll Righting Moment @ 90 deg     = {mt * 9.81 * (cbz - cgz) / 1000.0:.2f} N-m")

print("\n=== SENSITIVITY CHECK: MOTOR POSITION vs FOAM DISTRIBUTION (Targeting 0.0 deg Pitch & +0.20 kg Buoyancy) ===")
for x_mot, f_d_total, f_t_total, desc in [
    (-157.0, 1.334, 1.807, "As-drawn V3 blockout (3.14 L foam, motors @ -157)"),
    (-157.0, 1.850, 1.807, "Option A: Keep motors @ -157, add +0.52 L dorsal foam (+10mm taller spine Z=126)"),
    (-225.0, 1.550, 2.050, "Option B: Move motors AFT to -225 (at rear endcap!), 3.60 L foam"),
    (-265.0, 1.450, 2.150, "Option C: Move motors AFT to -265 (on Tailboom structural ring!), 3.60 L foam"),
]:
    it2 = []
    for n, m, v, x, z in items:
        if "Motors" in n:
            it2.append((n, m, v, x_mot, z))
        elif "Props" in n:
            it2.append((n, m, v, x_mot - 65.0, z))
        elif "Dorsal Spine" in n:
            it2.append((n, f_d_total * rho_f, f_d_total, -40.0, +88.0))
        elif "Tailboom Upper" in n:
            it2.append((n, f_t_total * rho_f, f_t_total, -340.0, +45.0))
        else:
            it2.append((n, m, v, x, z))
    m2 = sum(i[1] for i in it2)
    v2 = sum(i[2] for i in it2)
    gx = sum(i[1] * i[3] for i in it2) / m2
    gz = sum(i[1] * i[4] for i in it2) / m2
    bx = sum(i[2] * i[3] for i in it2) / v2
    bz = sum(i[2] * i[4] for i in it2) / v2
    pt = math.degrees(math.atan2(bx - gx, bz - gz))
    print(f"  {desc}:")
    print(f"    NetFW={v2 - m2:+.2f}kg | CG=({gx:+.1f},{gz:+.1f}) CB=({bx:+.1f},{bz:+.1f}) | CBx-CGx={bx - gx:+.1f}mm | BGz={bz - gz:+.1f}mm | pitch={pt:+.1f}deg")
