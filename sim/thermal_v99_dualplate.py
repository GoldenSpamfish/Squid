"""Thermal verification for Project Squid V9.9:
  - Dual-plate 5052-H32 SendCutSend ESC cooling sandwich (Lower -> (±47,0) + Upper -> (0,+47) factory BR-100665 M3 holes!)
  - Official Raspberry Pi 5 Active Cooler (SC1148: 63.5x42.5x13.7 mm, 30mm radial blower stirring internal tube air!)
  - Passive hull seawater cooling jacket (open lower inner ASA sleeve between clamp rings + flush vents) + Aft bay top bleed chimney
"""
from __future__ import annotations

import numpy as np

k5052 = 138.0
A_fets_side = 12 * 0.005 * 0.006  # 12 MOSFETs per side (5x6mm each) = 3.6 cm²/side
R_pad_side = 0.0015 / (12.0 * A_fets_side)  # 1.5mm compressed 12 W/mK silicone gap pad (Gelid GP-Ultimate / Odyssey) = 0.347 K/W per side

A_in = 0.1309
A_half = 0.0704
A_cap_w = 0.0085
A_cap_in = 0.00852

for label, t in [("0.125 in (3.175 mm) EXACT BUILT V9.9 CAD", 0.003175)]:
    # Lower plate: 12 bottom FETs -> 32mm shelf (avg w=46mm) -> 2x widened 15.9mm vertical ears (22mm tall) -> (±47,0) M3
    R_lo_shelf = 0.032 / (k5052 * 0.046 * t)
    R_lo_ears = 0.022 / (k5052 * 2 * 0.0159 * t)
    R_lo_cont = 0.30
    R_lo = R_pad_side + R_lo_shelf + R_lo_ears + R_lo_cont

    # Upper plate: 12 top FETs -> 32mm shelf (avg w=35mm) -> 15mm unbroken 37.6mm vertical upward flange -> (0,+47) M3 + top flange contact
    R_up_shelf = 0.032 / (k5052 * 0.035 * t)
    R_up_flng = 0.015 / (k5052 * 0.0376 * t)
    R_up_cont = 0.35
    R_up = R_pad_side + R_up_shelf + R_up_flng + R_up_cont

    R_par = 1.0 / (1.0 / R_lo + 1.0 / R_up)
    print(f"=== DUAL-PLATE SANDWICH: {label} 5052-H32 ===")
    print(f"  Lower plate: pad={R_pad_side:.2f} + shelf={R_lo_shelf:.2f} + ears={R_lo_ears:.2f} + cont={R_lo_cont:.2f} = {R_lo:.2f} K/W")
    print(f"  Upper plate: pad={R_pad_side:.2f} + shelf={R_up_shelf:.2f} + flng={R_up_flng:.2f} + cont={R_up_cont:.2f} = {R_up:.2f} K/W")
    print(f"  PARALLEL R_esc_to_flange = {R_par:.2f} K/W  (Split: Lower {100*R_par/R_lo:.0f}% / Upper {100*R_par/R_up:.0f}%)")

    for h_lbl, h_int, pi_dt, u_bot, u_cap in [
        ("Flushed Hull + Pi5 Active Cooler (h_int=18)", 18.0, 14.0, 450.0, 1200.0),
        ("Conservative Flush (U_bot=250, U_cap=600) + Active Cooler", 16.0, 14.0, 250.0, 600.0),
    ]:
        G_ec = 1.0 / (R_par + 0.12)
        G_ea = 20.0 * 0.0030
        G_aw = h_int * A_in
        G_ac = h_int * A_cap_in
        G_ct = 1.31
        G_wa = 1.54 * A_half + u_bot * A_half
        G_ca = u_cap * A_cap_w
        Gmat = np.array([
            [G_ec + G_ea, -G_ea, 0.0, -G_ec],
            [-G_ea, G_ea + G_aw + G_ac, -G_aw, -G_ac],
            [0.0, -G_aw, G_aw + G_ct + G_wa, -G_ct],
            [-G_ec, -G_ac, -G_ct, G_ec + G_ac + G_ct + G_ca],
        ])
        print(f"  [{h_lbl}]")
        for mode, Q_esc, Q_av in [
            ("Cruise 3.5m/s (14W ESC + 16.6W av)", 14.0, 16.6),
            ("Sprint 4.5m/s (40W ESC + 16.6W av)", 40.0, 16.6),
        ]:
            T = 22.0 + np.linalg.solve(Gmat, np.array([Q_esc, Q_av, 0.0, 0.0]))
            T_mos = T[0] + Q_esc * 0.30
            T_pi = T[1] + pi_dt
            print(f"    {mode:36s}: Air={T[1]:4.1f}°C | Tube={T[2]:4.1f}°C | Cap={T[3]:4.1f}°C | ESC_mos={T_mos:5.1f}°C | Pi5_CPU={T_pi:4.1f}°C")
    print()
