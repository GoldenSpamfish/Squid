"""Compute exact Squid V9.9 expected top speed, sprint thrust, and cruise endurance.

Uses:
  - Calibrated Flipsky 5085 140KV + MAD AM32 70A ESC model from `sim/prop_lab/bemt_hydro.py`
  - Custom V2 316L LW Ka4-55 P/D=0.95 Ø96.0mm Kort-19A propeller
  - Real 793k-cell OpenFOAM V9.8/V9.9 CFD hull drag (Cd*A = 0.01361 m^2, Fd = 85.443 N @ 3.5 m/s)
  - Fathom Slim Ø4.0mm 1-pair tether drag across slack/untethered, 15m, and 50m (straight & bowed)
  - Cross-check against OpenFOAM 3D MRF single-thruster point (71.89 N @ 3,600 RPM, 3.5 m/s)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sim.prop_lab.bemt_hydro import (
    RHO_SW,
    V96_AVIONICS_W,
    V96_BATT_WH,
    PropDesign,
    flipsky_5085_electrical,
    solve_bemt_point,
    solve_operating_point_by_current,
)

# Exact V9.8 / V9.9 793k-cell OpenFOAM CFD hull drag
CDA_HULL_CFD = 0.01361  # m^2 -> 0.5 * 1025 * 3.5^2 * 0.01361 = 85.447 N
# Add small +3% allowance for V9.9 lower cooling slots & aft bleed flush ports
CDA_HULL_V99 = CDA_HULL_CFD * 1.03  # 0.01402 m^2 (~88.0 N @ 3.5 m/s)
TETH_DIA = 0.004  # Fathom Slim 1-pair 4.0 mm


def total_drag_n(v_mps: float, cda_hull: float, teth_len_m: float, bow_frac: float) -> tuple[float, float, float]:
    q = 0.5 * RHO_SW * v_mps * v_mps
    d_hull = q * cda_hull
    if teth_len_m <= 0.0:
        return d_hull, d_hull, 0.0
    d_ax = q * 0.025 * (math.pi * TETH_DIA * teth_len_m)
    d_nm = q * 1.20 * (TETH_DIA * teth_len_m * bow_frac)
    d_teth = d_ax + d_nm
    return d_hull + d_teth, d_hull, d_teth


def solve_vmax(prop: PropDesign, cda_hull: float, teth_len_m: float, bow_frac: float,
               i_bus_total: float, v_bus: float, depth_m: float = 5.0, thrust_scale: float = 1.0) -> dict:
    v_lo, v_hi = 1.0, 8.5
    best = None
    for _ in range(22):
        vm = 0.5 * (v_lo + v_hi)
        pt = solve_operating_point_by_current(prop, i_bus_total / 4.0, v_bus, vm, depth_m=depth_m, ducted=True)
        d_tot, d_hull, d_teth = total_drag_n(vm, cda_hull, teth_len_m, bow_frac)
        if 4.0 * float(pt["T_total_N"]) * thrust_scale >= d_tot:
            v_lo = vm
            best = (pt, d_tot, d_hull, d_teth)
        else:
            v_hi = vm
    pt, d_tot, d_hull, d_teth = best
    p_tot = 4.0 * float(pt["p_elec_W"]) + V96_AVIONICS_W
    end_min = (V96_BATT_WH * 0.85 / p_tot) * 60.0
    return {
        "v_mps": round(v_lo, 2),
        "v_kt": round(v_lo * 1.94384, 2),
        "v_mph": round(v_lo * 2.23694, 2),
        "drag_total_N": round(d_tot, 1),
        "drag_hull_N": round(d_hull, 1),
        "drag_teth_N": round(d_teth, 1),
        "quad_thrust_N": round(4.0 * float(pt["T_total_N"]) * thrust_scale, 1),
        "rpm": round(float(pt["rpm"]), 0),
        "duty": round(float(pt["duty"]), 3),
        "i_bus_total_A": round(4.0 * float(pt["i_bus_A"]), 1),
        "p_elec_total_W": round(p_tot, 0),
        "eta_0": round(float(pt["eta_0"]), 3),
        "cav_margin_5m": round(float(pt["min_cav_margin"]), 2),
        "endurance_min_85pct": round(end_min, 1),
    }


def solve_cruise(prop: PropDesign, cda_hull: float, teth_len_m: float, bow_frac: float,
                 v_cr: float, v_bus: float = 44.4) -> dict:
    d_tot, d_hull, d_teth = total_drag_n(v_cr, cda_hull, teth_len_m, bow_frac)
    r_lo, r_hi = 500.0, 6200.0
    for _ in range(22):
        rm = 0.5 * (r_lo + r_hi)
        hyd = solve_bemt_point(prop, rm, v_cr, depth_m=5.0, ducted=True, n_r=20)
        if 4.0 * float(hyd["T_total_N"]) >= d_tot:
            r_hi = rm
        else:
            r_lo = rm
    hyd = solve_bemt_point(prop, r_hi, v_cr, depth_m=5.0, ducted=True, n_r=20)
    el = flipsky_5085_electrical(r_hi, float(hyd["Q_Nm"]), v_bus=v_bus)
    p_tot = 4.0 * el["p_elec_W"] + V96_AVIONICS_W
    end_min = (V96_BATT_WH * 0.85 / p_tot) * 60.0
    return {
        "v_mps": v_cr,
        "v_kt": round(v_cr * 1.94384, 2),
        "drag_total_N": round(d_tot, 1),
        "drag_hull_N": round(d_hull, 1),
        "drag_teth_N": round(d_teth, 1),
        "rpm": round(r_hi, 0),
        "i_bus_total_A": round(4.0 * el["i_bus_A"], 1),
        "p_elec_total_W": round(p_tot, 0),
        "esc_loss_W": round(4.0 * el["p_elec_W"] * 0.025, 1),  # ~2.5% conduction + switching loss
        "eta_0": round(float(hyd["eta_0"]), 3),
        "endurance_min_85pct": round(end_min, 1),
        "range_km": round(v_cr * end_min * 60.0 / 1000.0, 2),
    }


def main() -> None:
    prop = PropDesign(
        name="Ka4_55_PD95_316L_LW_V2",
        n_blades=4, diameter_mm=96.0, duct_id_mm=100.0,
        pd_07=0.95, ear=0.55, camber_max=0.026,
        t_root_mm=4.0, t_tip_mm=1.6, skew_deg=12.0, ra_um=6.5,
    )

    # First cross-check BEMT vs OpenFOAM 3D MRF point (3600 RPM, 3.5 m/s)
    mrf_bemt = solve_bemt_point(prop, 3600.0, 3.5, depth_m=5.0, ducted=True, n_r=24)
    mrf_cfd_T = 71.89  # From reports/prop_lab/cfd_prop_mrf_report.json (prop + duct ring)
    print(f"MRF Cross-Check @ 3600 RPM, 3.5 m/s:")
    print(f"  BEMT T_total = {mrf_bemt['T_total_N']:.2f} N (rotor {mrf_bemt['T_rotor_N']:.2f} N + duct {mrf_bemt['T_duct_N']:.2f} N), Q = {mrf_bemt['Q_Nm']:.3f} Nm")
    print(f"  OpenFOAM MRF = {mrf_cfd_T:.2f} N  -> CFD/BEMT ratio = {mrf_cfd_T / mrf_bemt['T_total_N']:.2f}x")

    scenarios = [
        ("Untethered / Slack Tether (44.4V, 95A cont)",       CDA_HULL_V99,  0.0, 0.00,  95.0, 44.4),
        ("Untethered / Slack Tether (48.0V, 160A burst)",     CDA_HULL_V99,  0.0, 0.00, 160.0, 48.0),
        ("15m Fathom Slim Straight (44.4V, 95A cont)",        CDA_HULL_V99, 15.0, 0.04,  95.0, 44.4),
        ("15m Fathom Slim Bowed/18% (44.4V, 95A cont)",       CDA_HULL_V99, 15.0, 0.18,  95.0, 44.4),
        ("15m Fathom Slim Bowed/18% (48.0V, 160A burst)",     CDA_HULL_V99, 15.0, 0.18, 160.0, 48.0),
        ("50m Fathom Slim Straight (44.4V, 95A cont)",        CDA_HULL_V99, 50.0, 0.04,  95.0, 44.4),
        ("50m Fathom Slim Bowed/18% (44.4V, 95A cont)",       CDA_HULL_V99, 50.0, 0.18,  95.0, 44.4),
        ("50m Fathom Slim Bowed/18% (48.0V, 160A burst)",     CDA_HULL_V99, 50.0, 0.18, 160.0, 48.0),
    ]
    print("\n=== SQUID V9.9 TOP SPEED TABLE (OpenFOAM CFD Hull CdA=0.01402 m^2 + Ka4-55 P/D=0.95) ===")
    results = {"mrf_check": {"bemt_N": round(mrf_bemt["T_total_N"], 2), "cfd_mrf_N": mrf_cfd_T}, "sprint": [], "cruise": []}
    for label, cda, tl, bf, ib, vb in scenarios:
        r_nom = solve_vmax(prop, cda, tl, bf, ib, vb, thrust_scale=1.00)
        r_cfd = solve_vmax(prop, cda, tl, bf, ib, vb, thrust_scale=0.75)
        r_nom["scenario"] = label
        r_nom["v_mps_cfd_derated"] = r_cfd["v_mps"]
        r_nom["v_kt_cfd_derated"] = r_cfd["v_kt"]
        r_nom["v_mph_cfd_derated"] = r_cfd["v_mph"]
        results["sprint"].append(r_nom)
        print(f"  {label:<46} | CFD-cal {r_cfd['v_mps']:4.2f} .. BEMT {r_nom['v_mps']:4.2f} m/s ({r_cfd['v_kt']:4.1f}–{r_nom['v_kt']:4.1f} kt / {r_cfd['v_mph']:4.1f}–{r_nom['v_mph']:4.1f} mph) | {r_nom['rpm']:4.0f} RPM | {r_nom['i_bus_total_A']:5.1f} A")

    print("\n=== SQUID V9.9 CRUISE ENDURANCE (15m Fathom Slim Bowed 18%, 44.4V) ===")
    for vc in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5):
        cr = solve_cruise(prop, CDA_HULL_V99, 15.0, 0.18, vc, 44.4)
        results["cruise"].append(cr)
        print(f"  {vc:3.1f} m/s ({cr['v_kt']:4.2f} kt) | Drag {cr['drag_total_N']:5.1f} N | {cr['rpm']:4.0f} RPM | {cr['i_bus_total_A']:5.1f} A | {cr['p_elec_total_W']:5.0f} W | End {cr['endurance_min_85pct']:5.1f} min | Range {cr['range_km']:4.2f} km")

    # Also check bollard thrust (0 m/s)
    b_cont = solve_operating_point_by_current(prop, 23.75, 44.4, 0.0, depth_m=5.0, ducted=True)
    b_burst = solve_operating_point_by_current(prop, 50.0, 48.0, 0.0, depth_m=5.0, ducted=True)
    print(f"\nBollard Thrust: 95A@44.4V = {4*b_cont['T_total_N']:.1f} N ({b_cont['T_total_N']:.1f} N/motor) | 200A@48.0V = {4*b_burst['T_total_N']:.1f} N ({b_burst['T_total_N']:.1f} N/motor)")

    out = ROOT / "reports" / "v99_top_speed.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
