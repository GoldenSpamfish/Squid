"""Exact V3 Hydrostatics, 12S Dual-LiPo Trim, Frontal-Area & Foam Audit for Project Squid ROV."""

import math

# ---------------------------------------------------------------------------
# 1. Exact Blue Robotics 4" (100mm) Watertight Enclosure Displacement
#    Uses OD = 114.3 mm x 400 mm -> counts 100% of sealed internal air (3.243 L)
#    + acrylic wall (0.861 L) + front/rear locking flanges & polycarbonate dome!
# ---------------------------------------------------------------------------
r_out = 0.05715
r_in = 0.05080
v_tube_ext = math.pi * (r_out ** 2) * 0.400 * 1000.0
v_tube_air = math.pi * (r_in ** 2) * 0.400 * 1000.0
v_flange_f = math.pi * (r_out ** 2) * 0.018 * 1000.0
v_dome_ext = (2.0 / 3.0) * math.pi * (0.04725 ** 3) * 1000.0
v_flange_r = math.pi * (r_out ** 2) * 0.018 * 1000.0
v_wte_total = v_tube_ext + v_flange_f + v_dome_ext + v_flange_r

# ---------------------------------------------------------------------------
# 2. V3 Long-Slim Prismatic Interceptor (870 mm L x 118 mm W x 172 mm H)
#    - Flush 2x Lumen R2 inside leading face of dorsal foam spine (0 extra drag!)
#    - Tight Ø58mm bullet-nose motor nacelles hugging Ø49.5mm F5085 (-40% nacelle area)
#    - Long 405 mm faceted buoyancy tailboom (0 bulge beyond 118mm fuselage width)
#    - ZERO lead ballast required for 0-deg level pitch trim!
# ---------------------------------------------------------------------------
def poly_area(pts):
    return 0.5 * abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                         for i in range(len(pts))))

# Exact V3 frontal cross-section comparison (cm^2)
a_v2_front = (15.6 * 18.0 * 0.85) + 2 * (math.pi * 2.35**2) + 4 * (math.pi * 3.7**2)
a_v3_front = (math.pi * 5.715**2 + 11.6 * 5.8 * 0.86) + 0.0 + 4 * (math.pi * 2.9**2)
print("=== V3 FRONTAL AREA REDUCTION ===")
print(f"  V2 bulbous fuselage + hanging lights + Ø74 nacelles: ~{a_v2_front:.0f} cm^2")
print(f"  V3 prismatic fuselage + flush lights + Ø58 nacelles: ~{a_v3_front:.0f} cm^2  ({(a_v3_front/a_v2_front - 1)*100:+.1f}%)")

# Real foam bay volumes (m^3 -> L)
v_dorsal  = 1.58   # Prismatic dorsal spine behind flush Lumen lights (X=-200..+100, Z_ctr=+83)
v_overpen = 0.24   # Upper arch over rear penetrators (X=-245..-200, Z_ctr=+83)
v_tailmid = 1.37   # Tailboom_Mid upper foam core (X=-405..-245, Z_ctr=+48)
v_tailaft = 0.44   # Tailboom_Aft upper trim core (X=-545..-405, Z_ctr=+35)
v_foreroof = 0.16  # Foam pocket around/above flush Lumen R2 lights (X=+100..+185, Z_ctr=+98)

print("\n=== V3 HYDROSTATICS & ZERO-LEAD LEVEL TRIM (12S DUAL-LIPO) ===")
for mat, rho_p, rho_f, flab, fill_ta in [
    ("ASA (1.07 g/cm3)",  1.07, 0.192, "12 lb/ft3 foam", 0.72),
    ("PETG (1.27 g/cm3)", 1.27, 0.192, "12 lb/ft3 foam", 1.00),
    ("ASA (1.07 g/cm3)",  1.07, 0.288, "18 lb/ft3 foam", 1.00),
]:
    v_print = 3.10
    items = [
        ("WTE_Tube",        1.004, v_tube_ext,   0.0,   0.0),
        ("WTE_FrontFlange", 0.115, v_flange_f, +209.0,  0.0),
        ("WTE_Dome",        0.081, v_dome_ext, +236.0,  0.0),
        ("WTE_RearCap",     0.335, v_flange_r, -209.0,  0.0),
        ("Penetrators",     0.180, 0.035,      -228.0,  0.0),
        ("LiPo_Fore_6S",    0.968, 0.0,         +97.0, -13.9),
        ("LiPo_Aft_6S",     0.968, 0.0,         -97.0, -13.9),
        ("Camera_USB",      0.045, 0.0,        +205.0,  0.0),
        ("PiZero",          0.025, 0.0,         +85.0, +22.0),
        ("FC_LucidH7",      0.020, 0.0,         -45.0, +22.0),
        ("ESC_AM32_4in1",   0.045, 0.0,        -125.0, +23.0),
        ("Sled_2pc",        0.44 * 0.45 * rho_p, 0.0, 0.0, -6.0),
        ("Internal_Wires",  0.140, 0.0,         -20.0,  +4.0),
        ("Motors_4x_F5085", 3.360, 0.656,      -155.5,  0.0),
        ("Props_4x_140mm",  0.340, 0.260,      -216.0,  0.0),
        ("Short_MotCables", 0.140, 0.070,      -195.0,  0.0),
        ("Lights_2x_Flush", 0.270, 0.130,      +145.0, +82.0),
        ("Print_Airframe",  v_print * 0.55 * rho_p, v_print * 0.55, -130.0, +16.0),
        ("Fasteners_SS316", 0.160, 0.020,      -100.0,  0.0),
        ("Foam_ForeRoof",   v_foreroof * rho_f,          v_foreroof,         +140.0, +98.0),
        ("Foam_Dorsal",     v_dorsal * rho_f,            v_dorsal,            -50.0, +83.0),
        ("Foam_OverPen",    v_overpen * rho_f,           v_overpen,          -222.0, +83.0),
        ("Foam_TailMid",    v_tailmid * rho_f,           v_tailmid,          -320.0, +48.0),
        ("Foam_TailAft",    v_tailaft * fill_ta * rho_f, v_tailaft * fill_ta,-455.0, +35.0),
    ]
    mt = sum(x[1] for x in items)
    vt = sum(x[2] for x in items)
    cgx = sum(x[1] * x[3] for x in items) / mt
    cgz = sum(x[1] * x[4] for x in items) / mt
    cbx = sum(x[2] * x[3] for x in items) / vt
    cbz = sum(x[2] * x[4] for x in items) / vt
    pitch = math.degrees(math.atan2(cbx - cgx, cbz - cgz))
    ftot = v_foreroof + v_dorsal + v_overpen + v_tailmid + v_tailaft * fill_ta
    print(f"  {mat:17s} + {flab} ({ftot:.2f}L): M={mt:.2f}kg V={vt:.2f}L (FW {vt-mt:+.2f}kg) | CG=({cgx:+.1f},{cgz:+.1f}) CB=({cbx:+.1f},{cbz:+.1f}) | BG_z={cbz-cgz:+.1f}mm | pitch={pitch:+.1f}deg")
