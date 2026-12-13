"""Rigorous multi-node thermal resistance & transient soak analysis of Project Squid V9.8 shrouded 4" Al WTE tube,
113mm enclosed aft bulkhead bay, and 0.125" 5052-H32 Rear_ESC_Bracket -> BR-100665/BR-102993-007 heat path.

Compares:
  1. Naive bare-tube assumption (what thermal_enclosure.py currently models)
  2. ACTUAL V9.8 AS-IS (foam-insulated top half + stagnant free-flood lower fairing + stagnant enclosed 113mm aft bay)
  3. WORST-CASE TRAPPED AIR POCKET in enclosed 113mm aft bay + upper tube gap
  4. FIXED V9.8 WITH PASSIVE WATER-FLUSHING VENTS (aft bay top bleed + flush flow across endcap + lower tube flush slots)
"""
from __future__ import annotations

import math
import numpy as np
from scipy.integrate import solve_ivp

# --- Exact V9.8 Geometry & Material Properties ---
R_in = 0.05208       # 104.16 mm ID (BR-100195-400)
R_out = 0.056015     # 112.03 mm OD
L_tube = 0.400       # 400 mm Al tube
k_al6061 = 167.0     # W/m-K
k_al5052 = 138.0     # W/m-K (SendCutSend 0.125" Rear_ESC_Bracket)
k_asa = 0.16         # W/m-K (solid ASA)
k_foam = 0.032       # W/m-K (8 lb/ft3 closed-cell PU pour foam)
k_h2o = 0.60         # W/m-K (seawater @ 22°C)
k_air = 0.026        # W/m-K (air @ 35°C)

A_tube_in = 2 * math.pi * R_in * L_tube    # 0.1309 m² total inner Al cylinder
A_tube_out = 2 * math.pi * R_out * L_tube  # 0.1408 m² total outer Al cylinder
A_half_out = 0.5 * A_tube_out              # 0.0704 m² (top half vs bottom half)
# Rear aluminum endcap (BR-102993-007 Ø114.3mm): exposed wet area between 15 penetrators/blanks (~60% of disk = 0.0062 m²)
# PLUS EndCap_Anchor_Ring outer face (~0.0040 m²) -> ~0.0085 m² total exposed Al in aft bay
A_cap_wet = 0.0085   # m²
A_cap_in = math.pi * (R_in ** 2)           # 0.00852 m²

# --- 1. Exact Thermal Resistance of Rear_ESC_Bracket (ESC MOSFET heatsink -> BR-100665 flange -> Endcap + Tube) ---
# ESC heatsink (34x38mm = 12.9 cm²) mounted via 0.5mm 6 W/mK silicone thermal pad (or thermal grease) onto 3.175mm 5052 Al shelf:
R_pad_esc = 0.0005 / (6.0 * 0.034 * 0.038)  # 0.065 K/W
# Conduction along horizontal shelf (X=-148 -> -180 = 32mm, avg width ~65mm, t=3.175mm):
R_shelf = 0.032 / (k_al5052 * 0.065 * 0.003175)  # 1.12 K/W
# Conduction down BOTH vertical ears from Z=+22 -> Z=0 (22mm) across 2x ears (each ~12mm wide x 3.175mm thick):
R_ears = 0.022 / (k_al5052 * 2.0 * 0.012 * 0.003175)  # 2.09 K/W
# Contact resistance of 2x M3 bolted ears to BR-100665 flange (~2 x 1.5 cm² anodized-to-bare Al clamped at M3):
R_bolt_contact = 0.35  # K/W (conservative with thermal compound; ~0.7 K/W dry!)
# Conduction inside BR-100665 flange to BR-102993-007 endcap (6x M3 clamped metal-to-metal face, ~25 cm²):
R_flange_to_cap = 0.12  # K/W
# Parallel path from BR-100665 flange into Al tube wall across 0.125mm radial piston gap (19.15mm long, filled with silicone O-ring grease k=0.22 W/mK):
A_piston = math.pi * 0.104 * 0.01915  # 0.00626 m²
R_flange_to_tube = 0.000125 / (0.22 * A_piston)  # 0.091 K/W! (VERY good thermal coupling between endcap flange and tube!)
# Axial conduction along 400mm x 3.935mm Al tube wall from rear endcap to mid-tube (L_eff = 0.15 m, A_cross = pi*(R_out^2-R_in^2) = 0.001336 m²):
A_tube_ax = math.pi * (R_out ** 2 - R_in ** 2)
R_tube_axial = 0.15 / (k_al6061 * A_tube_ax)  # 0.67 K/W!

R_esc_to_flange = R_pad_esc + R_shelf + R_ears + R_bolt_contact  # ~3.63 K/W!
print("=== EXACT ESC CONDUCTION PATH (Rear_ESC_Bracket -> Aft Flange) ===")
print(f"  Thermal pad (0.5mm, 6 W/mK):  {R_pad_esc:.2f} K/W")
print(f"  Al 5052 shelf (32mm x 3.2mm): {R_shelf:.2f} K/W")
print(f"  2x vertical ears (22mm):      {R_ears:.2f} K/W")
print(f"  2x M3 flange contact:         {R_bolt_contact:.2f} K/W")
print(f"  TOTAL R_esc_to_flange:        {R_esc_to_flange:.2f} K/W  (at 12W -> +{12*R_esc_to_flange:.1f}°C; at 40W sprint -> +{40*R_esc_to_flange:.1f}°C above flange!)")
print(f"  Flange -> Al Tube coupling:   {R_flange_to_tube:.2f} K/W (axial tube half-length: {R_tube_axial:.2f} K/W)\n")

# --- 2. External Heat Transfer Coefficients (U_eff [W/m²-K]) for Each Regime ---
# A. Top half of 4" Al tube: 2.1mm ASA + ~20mm 8 lb/ft3 PU foam + 2.1mm ASA
U_top_foam = 1.0 / (0.0042 / k_asa + 0.020 / k_foam)  # 1.53 W/m²-K (virtually adiabatic!)

# B. Bottom half of 4" Al tube:
#    - Case AS-IS (water fills 1.33mm gap -> 2.15mm inner ASA -> ~18mm stagnant water cavity -> 2.15mm outer ASA -> flowing water):
#      Note: ForeBlend_Aft_Lower & ForeBlend_Nose_Lower actually have an INNER ASA BORE WALL (2.15mm) around the Ø114.7mm tube bore!
R_bot_asis_m2 = (0.00133 / k_h2o) + (0.00215 / k_asa) + (1.0 / 90.0) + (0.00215 / k_asa) + (1.0 / 4000.0)
U_bot_asis = 1.0 / R_bot_asis_m2  # ~24.8 W/m²-K!
#    - Case TRAPPED AIR in 1.33mm tube-to-fairing gap (if not flushed/wetted):
R_bot_airgap_m2 = (0.00133 / k_air) + (0.00215 / k_asa) + (1.0 / 90.0) + (0.00215 / k_asa)
U_bot_airgap = 1.0 / R_bot_airgap_m2  # ~11.2 W/m²-K!
#    - Case ACTIVE FLUSHING (open water-jacket flush channels letting ~0.5 m/s flow right along the lower Al tube directly!):
#      At U_local = 0.5 m/s along 0.4 m Al wall: Nu_L ~ 0.037 * Re^0.8 * Pr^(1/3), Re = 0.5*0.4/1e-6 = 2e5, Pr=6.6 -> h ~ 1,200 W/m²-K!
#      Even conservative 0.15 m/s flush flow (laminar/mixed): h ~ 450 W/m²-K directly on the Al tube!
U_bot_flushed = 450.0  # W/m²-K (direct seawater contact on bottom 50% of Al tube!)

# C. Rear Aluminum Endcap (in 113mm enclosed aft bay):
#    - Case AS-IS (enclosed 113mm bay with zero forced flush, natural convection in small cavity + warm stratification):
#      Natural convection in 100mm water cavity @ ΔT=15K: Ra ~ 2e8 -> Nu ~ 35 -> h ~ 210 W/m²-K to BAY WATER,
#      BUT the bay water itself is enclosed by 2.15mm ASA + foam on top and 2.15mm ASA on bottom!
#      Aft bay outer wet surface (lower half Tailboom_Mid_Lower, X=-266..-350): A_bay_low ~ 0.025 m² through 2.15mm ASA (U ~ 45 W/m²-K -> G_bay_out = 1.13 W/K)!
#      PLUS tiny leakage exchange through Ø11mm tether gap (~0.5 mL/s?) -> if truly stagnant, bay water heats up!
#      Effective U_cap_asis (endcap -> trapped bay water -> lower ASA shell -> ambient ocean):
#      G_cap_to_bay = 200 * A_cap_wet = 1.70 W/K; G_bay_to_ocean = 45 * 0.025 = 1.13 W/K (or ~2.5 W/K w/ weak leakage) -> G_cap_eff = 0.68..1.01 W/K -> U_cap_eff ~ 100 W/m²-K!
U_cap_asis = 100.0     # W/m²-K (enclosed stagnant aft bay!)
U_cap_airtrap = 12.0   # W/m²-K (if top of enclosed 113mm aft bay traps an air bubble!)
U_cap_flushed = 1200.0 # W/m²-K (active flush vents feeding ~0.5 m/s cold seawater directly across endcap + out top bleed!)

print("=== EXTERNAL HEAT TRANSFER SUMMARY (vs Naive Bare-Tube Solver) ===")
print(f"  Naive solver assumed:      U_wall = 350.0 W/m²K (G_wall = {350*A_tube_out:5.1f} W/K) | U_cap = 450.0 W/m²K (G_cap = {450*A_cap_wet:4.2f} W/K)")
print(f"  ACTUAL Top Half (foam):    U_top  = {U_top_foam:5.2f} W/m²K (G_top  = {U_top_foam*A_half_out:5.2f} W/K) <-- 99.6% INSULATED!")
print(f"  ACTUAL Bot Half (AS-IS):   U_bot  = {U_bot_asis:5.1f} W/m²K (G_bot  = {U_bot_asis*A_half_out:5.2f} W/K) <-- 14x WORSE than bare tube!")
print(f"  ACTUAL Bot Half (airgap):  U_bot  = {U_bot_airgap:5.1f} W/m²K (G_bot  = {U_bot_airgap*A_half_out:5.2f} W/K)")
print(f"  ACTUAL Endcap (AS-IS bay): U_cap  = {U_cap_asis:5.1f} W/m²K (G_cap  = {U_cap_asis*A_cap_wet:5.2f} W/K)")
print(f"  ACTUAL Endcap (air trap):  U_cap  = {U_cap_airtrap:5.1f} W/m²K (G_cap  = {U_cap_airtrap*A_cap_wet:5.2f} W/K)")
print(f"  FLUSHED Bot + Endcap:      U_bot  = {U_bot_flushed:5.1f} W/m²K (G_bot  = {U_bot_flushed*A_half_out:5.1f} W/K) | U_cap = {U_cap_flushed:6.1f} W/m²K (G_cap = {U_cap_flushed*A_cap_wet:4.1f} W/K)\n")

# --- 3. Coupled 4-Node Steady-State & 30-Min Transient Network ---
# Nodes: [T_esc_case, T_air_int, T_tube_wall, T_endcap]
# Heat loads:
#   - Cruise (3.5 m/s, 85N drag -> ~300W shaft / ~420W elec): Q_esc = 14 W, Q_avionics = 15.6 W (Pi5 8.5W + FC 1.5W + FX 2.2W + PDU 3.4W) -> 29.6 W total
#   - Hard Sprint (4.5 m/s / 1,200W elec): Q_esc = 40 W, Q_avionics = 15.6 W -> 55.6 W total
def solve_network(label: str, U_top: float, U_bot: float, U_cap: float, Q_esc: float, Q_av: float = 15.6,
                  R_esc_brkt: float = R_esc_to_flange, T_amb: float = 22.0, h_int: float = 7.5):
    # Conductances (W/K)
    G_esc_cap = 1.0 / (R_esc_brkt + R_flange_to_cap)
    # ESC also loses small heat to internal air (top PCB + sides ~0.0025 m² @ h=10 W/m²K -> 0.025 W/K)
    G_esc_air = 10.0 * 0.0030
    G_air_tube = h_int * A_tube_in           # 0.982 W/K (note: internal natural convection is ALSO a real bottleneck!)
    G_air_cap = h_int * A_cap_in             # 0.064 W/K
    G_cap_tube = 1.0 / (R_flange_to_tube + R_tube_axial)  # 1.31 W/K (metal conduction flange -> Al tube!)
    G_tube_amb = U_top * A_half_out + U_bot * A_half_out
    G_cap_amb = U_cap * A_cap_wet

    # Thermal capacitances (J/K): ESC(50g=40), Air+Sled+LiPo_surface(1200), Tube(1.03kg Al=927), Endcap+Flange(0.45kg Al=405)
    C = np.array([40.0, 1200.0, 927.0, 405.0])

    def rhs(_t, y):
        te, ta, tw, tc = y
        q_ec = (te - tc) * G_esc_cap
        q_ea = (te - ta) * G_esc_air
        q_aw = (ta - tw) * G_air_tube
        q_ac = (ta - tc) * G_air_cap
        q_ct = (tc - tw) * G_cap_tube
        q_wa = (tw - T_amb) * G_tube_amb
        q_ca = (tc - T_amb) * G_cap_amb
        return np.array([
            (Q_esc - q_ec - q_ea) / C[0],
            (Q_av + q_ea - q_aw - q_ac) / C[1],
            (q_aw + q_ct - q_wa) / C[2],
            (q_ec + q_ac - q_ct - q_ca) / C[3],
        ])

    sol = solve_ivp(rhs, (0.0, 3600.0), np.full(4, T_amb), t_eval=[1800.0, 3600.0], method="Radau")
    # Steady state linear solve G * dT = Q:
    Gmat = np.array([
        [G_esc_cap + G_esc_air, -G_esc_air, 0.0, -G_esc_cap],
        [-G_esc_air, G_esc_air + G_air_tube + G_air_cap, -G_air_tube, -G_air_cap],
        [0.0, -G_air_tube, G_air_tube + G_cap_tube + G_tube_amb, -G_cap_tube],
        [-G_esc_cap, -G_air_cap, -G_cap_tube, G_esc_cap + G_air_cap + G_cap_tube + G_cap_amb],
    ])
    dT_ss = np.linalg.solve(Gmat, np.array([Q_esc, Q_av, 0.0, 0.0]))
    T_ss = T_amb + dT_ss
    T_30 = sol.y[:, 0]
    T_pi_ss = T_ss[1] + 22.0   # Pi 5 CPU sits ~+22°C above internal air at 8.5W
    T_mos_ss = T_ss[0] + Q_esc * 0.45  # MOSFET junction ~+0.45 K/W above ESC metal heatsink
    G_tot_ext = G_tube_amb + G_cap_amb
    print(
        f"{label:42s} | G_ext={G_tot_ext:5.2f} W/K | "
        f"30m(Air/Tube/Cap/ESC)={T_30[1]:4.1f}/{T_30[2]:4.1f}/{T_30[3]:4.1f}/{T_30[0]:5.1f}°C | "
        f"SS: Air={T_ss[1]:4.1f} Tube={T_ss[2]:4.1f} Cap={T_ss[3]:4.1f} ESC_mos={T_mos_ss:5.1f} Pi5={T_pi_ss:4.1f}°C"
    )

print("=== 4-NODE THERMAL SIMULATION @ 22°C SEAWATER — CRUISE (3.5 m/s: 14W ESC + 15.6W Avionics = 29.6W) ===")
solve_network("1. Naive Bare Tube (current solver)",     350.0,      350.0,       450.0,       14.0)
solve_network("2. ACTUAL V9.8 AS-IS (stagnant bay/bot)", U_top_foam, U_bot_asis,  U_cap_asis,  14.0)
solve_network("3. ACTUAL V9.8 WORST (trapped air!)",     U_top_foam, U_bot_airgap,U_cap_airtrap,14.0)
solve_network("4. V9.8 + Passive Water-Flush Vents",     U_top_foam, U_bot_flushed,U_cap_flushed,14.0)
solve_network("5. V9.8 + Flush + Direct Tube ThermalPad",U_top_foam, U_bot_flushed,U_cap_flushed,14.0, R_esc_brkt=1.10)

print("\n=== 4-NODE THERMAL SIMULATION @ 22°C SEAWATER — HARD SPRINT (4.5 m/s: 40W ESC + 15.6W Avionics = 55.6W) ===")
solve_network("1. Naive Bare Tube (current solver)",     350.0,      350.0,       450.0,       40.0)
solve_network("2. ACTUAL V9.8 AS-IS (stagnant bay/bot)", U_top_foam, U_bot_asis,  U_cap_asis,  40.0)
solve_network("3. ACTUAL V9.8 WORST (trapped air!)",     U_top_foam, U_bot_airgap,U_cap_airtrap,40.0)
solve_network("4. V9.8 + Passive Water-Flush Vents",     U_top_foam, U_bot_flushed,U_cap_flushed,40.0)
solve_network("5. V9.8 + Flush + Direct Tube ThermalPad",U_top_foam, U_bot_flushed,U_cap_flushed,40.0, R_esc_brkt=1.10)
