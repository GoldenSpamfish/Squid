"""Exact V9.5 Hybrid B2 B-Rep Printability (Bambu Lab H2D) & Hydrostatics Refresher (`reports/v8_verification_summary.json`).

Computes exact B-Rep part volumes, bounding boxes (verified against Bambu Lab H2D 300x320x320 mm dual-nozzle envelope),
and centers of mass directly from the live V9.5 SolidCraft `.sc` part files (`01`..`07`) plus the voxel-verified watertight
pour-foam cavities (`reports/cavity_audit.json`), evaluating full-vehicle weight, buoyancy, CG, CB, BG_z, and static pitch trim
with 100% solid wetted ASA shells (0.000 L infill air trusted) + US Composites 8 lb/ft3 closed-cell marine pour foam (171 m crush, SF=4.28x @ 40m).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"
REPORTS_DIR = ROOT / "reports"


def _eval_part_bodies(fn: str) -> Dict[str, dict]:
    ev = SC.eval_design(PARTS_DIR / fn)
    return {b["name"]: b for b in ev.get("bodies", [])}


def refresh_v86_summary() -> dict:
    cav_path = REPORTS_DIR / "cavity_audit.json"
    cav = json.loads(cav_path.read_text(encoding="utf-8"))

    b01 = _eval_part_bodies("01_internal_sled.sc")
    b02 = _eval_part_bodies("02_quad_shroud_module.sc")
    b02b = _eval_part_bodies("02b_fairings_lower.sc")
    b02c = _eval_part_bodies("02c_fairings_upper.sc")
    b03 = _eval_part_bodies("03_dorsal_light_cowl.sc")
    b04 = _eval_part_bodies("04_tailboom_modules.sc")
    b07 = _eval_part_bodies("07_keel_ballast.sc")

    rho_asa_solid = 1.05
    rho_sled = 0.42
    rho_foam = 0.128  # US Composites 8 lb/ft³ closed-cell marine pour foam (250 psi / 1.724 MPa / 171 m crush, SF=4.28x @ 40 m)
    rho_sw = 1.025

    # Bambu Lab H2D dual-nozzle overlap envelope (300 x 320 x 320 mm; single-nozzle 325 x 320 x 325 mm)
    print_specs: List[Tuple[str, dict, int, float, str]] = [
        ("Sled_Aft",              b01["Sled_Aft"],              1, rho_sled,      "Flat splice face X=0 (Dry 15% gyroid)"),
        ("Battery_Front_Gate",    b01["Battery_Front_Gate"],    1, rho_sled,      "Flat front camera face X=+194.5 (Dry 15% gyroid)"),
        ("Sled_Fore",             b01["Sled_Fore"],             1, rho_sled,      "Flat splice face X=0 (Dry 15% gyroid)"),
        ("XT90_Keeper_Clamp",     b01["XT90_Keeper_Clamp"],     1, rho_sled,      "Flat outer face Y=-39.6 (Dry 15% gyroid, orange ASA)"),
        ("QuadShroud_Upper",      b02["QuadShroud_Quadrant"],   2, rho_asa_solid, "Flat aft face X=-266 (100% SOLID ASA + pour bays)"),
        ("QuadShroud_Lower",      b02["QuadShroud_Quadrant"],   2, rho_asa_solid, "Flat aft face X=-266 (100% SOLID ASA)"),
        ("Spinner_NoseBackplate", b02["Spinner_NoseBackplate"], 4, rho_asa_solid, "Flat aft mount face X=-113.5 (100% SOLID ASA)"),
        ("Motor_NoseCone",        b02["Motor_NoseCone"],        4, rho_asa_solid, "Flat aft mount face X=-108 (100% SOLID ASA)"),
        ("Motor_AftSpinner",      b02["Motor_AftSpinner"],      4, rho_asa_solid, "Flat front face X=-245.5 (100% SOLID ASA)"),
        ("ForeBlend_Aft_Upper",   b02c["ForeBlend_Aft_Upper"],  1, rho_asa_solid, "Flat aft bulkhead X=-198 (H2D monolithic 2.6mm SOLID + pour bay)"),
        ("ForeBlend_Nose_Upper",  b02c["ForeBlend_Nose_Upper"], 1, rho_asa_solid, "Flat aft seam X=-25 (H2D monolithic 2.6mm SOLID + flush Lumen + pour bay, HIPS ceiling)"),
        ("ForeBlend_Aft_Lower",   b02b["ForeBlend_Aft_Lower"],  1, rho_asa_solid, "Flat aft bulkhead X=-198 (H2D monolithic 2.6mm SOLID free-flood)"),
        ("ForeBlend_Nose_Lower",  b02b["ForeBlend_Nose_Lower"], 1, rho_asa_solid, "Flat aft seam X=-25 (H2D monolithic 2.6mm SOLID free-flood)"),
        ("Tailboom_Mid_Upper",    b02c["Tailboom_Mid_Upper"],   1, rho_asa_solid, "Flat front bulkhead X=-266 (H2D monolithic 2.6mm SOLID + pour bay)"),
        ("Tailboom_Mid_Lower",    b02b["Tailboom_Mid_Lower"],   1, rho_asa_solid, "Flat front bulkhead X=-266 (H2D monolithic 2.6mm SOLID free-flood)"),
        ("Nose_Bezel_Fairing",    b03["Nose_Bezel_Fairing"],    1, rho_asa_solid, "Flat aft face X=+176 (100% SOLID ASA)"),
        ("Tailboom_Aft",          b04["Tailboom_Aft"],          1, rho_asa_solid, "Flat front mouth X=-465 (100% SOLID shell + cone pour bay)"),
    ]

    parts_summary: Dict[str, dict] = {}
    tot_asa_vol_L = 0.0
    tot_asa_mass_kg = 0.0
    for pname, b, qty, rho_eff, bed_face in print_specs:
        vol_cm3 = b["volume_mm3"] / 1000.0
        bb = b["bbox"]
        dims = [round(bb["max"][i] - bb["min"][i], 1) for i in range(3)]
        mass_g = vol_cm3 * rho_eff
        parts_summary[pname] = {
            "qty": qty,
            "bbox_mm": dims,
            "fits_h2d_300": all(d <= 300.0 for d in dims),
            "fits_256": all(d <= 256.0 for d in dims),
            "vol_cm3": round(vol_cm3, 2),
            "eff_density_g_cm3": round(rho_eff, 3),
            "mass_g_asa": round(mass_g, 1),
            "bed_face": bed_face,
        }
        tot_asa_vol_L += qty * vol_cm3 / 1000.0
        tot_asa_mass_kg += qty * mass_g / 1000.0

    # Exact 4" x 400mm 6061-T6 Aluminum WTE outer displaced volume
    v_cyl = math.pi * (0.05715 ** 2) * 0.400 * 1000.0
    v_cap = math.pi * (0.05715 ** 2) * 0.018 * 1000.0
    v_df = 0.133 + (2.0 / 3.0) * math.pi * (0.05715 ** 3) * 1000.0
    v_wte = v_cyl + v_cap + v_df
    x_wte = (v_cyl * 0.0 + v_cap * (-209.0) + v_df * (+221.0)) / v_wte

    base_items: List[Tuple[str, float, float, float, float]] = [
        ("4in Al WTE Tube + Flanges + Acrylic Dome", 1.840, v_wte, x_wte, 0.0),
        ("8x WetLink Penetrators + Bar30 + 7x Blanks", 0.255, 0.055, -225.0, +1.0),
        ("12S 6000mAh ManiaX LiPo Stick",            1.635, 0.000, -16.8, -12.0),
        ("Rear_ESC_Bracket (0.125in 5052 Al)",       b01["Rear_ESC_Bracket"]["volume_mm3"] / 1e6 * 2.68, 0.0,
         b01["Rear_ESC_Bracket"]["center_of_mass"][0], b01["Rear_ESC_Bracket"]["center_of_mass"][2]),
        ("EndCap_Anchor_Ring (0.125in 5052 Al)",     b01["EndCap_Anchor_Ring"]["volume_mm3"] / 1e6 * 2.68,
         b01["EndCap_Anchor_Ring"]["volume_mm3"] / 1e6,
         b01["EndCap_Anchor_Ring"]["center_of_mass"][0], b01["EndCap_Anchor_Ring"]["center_of_mass"][2]),
        ("Internal Avionics (Pi5+FC+PDUv3.1+Reed+IST)", 0.480, 0.000, +15.0, +22.5),
        ("Blue Robotics Lumen R2 Wet Light (Chin)",  0.135, 0.099, +101.3, -83.0),
        ("4x F5085 Waterproof Outrunner Motors",     3.400, 4.0 * b02["Ref_F5085_Motor"]["volume_mm3"] / 1e6, b02["Ref_F5085_Motor"]["center_of_mass"][0], 0.0),
        ("4x 120mm Propellers + Spinners",           0.240, 0.180, -230.0, 0.0),
        ("SS316 Fasteners + 25x Brass Inserts",      0.205, 0.026, -150.0, -5.0),
    ]

    for nm in ("Sled_Aft", "Battery_Front_Gate", "Sled_Fore", "XT90_Keeper_Clamp"):
        v = b01[nm]["volume_mm3"] / 1e6
        cg = b01[nm]["center_of_mass"]
        base_items.append((nm, v * rho_sled, 0.0, cg[0], cg[2]))

    qv = b02["QuadShroud_Quadrant"]["volume_mm3"] / 1e6
    qcg = b02["QuadShroud_Quadrant"]["center_of_mass"]
    bpv = b02["Spinner_NoseBackplate"]["volume_mm3"] / 1e6
    bpcg = b02["Spinner_NoseBackplate"]["center_of_mass"]
    nv = b02["Motor_NoseCone"]["volume_mm3"] / 1e6
    ncg = b02["Motor_NoseCone"]["center_of_mass"]
    av = b02["Motor_AftSpinner"]["volume_mm3"] / 1e6
    acg = b02["Motor_AftSpinner"]["center_of_mass"]
    base_items.extend([
        ("2x QuadShroud_Upper",     2.0 * qv * rho_asa_solid,  2.0 * qv,  qcg[0],  +abs(qcg[2])),
        ("2x QuadShroud_Lower",     2.0 * qv * rho_asa_solid,  2.0 * qv,  qcg[0],  -abs(qcg[2])),
        ("2x NoseBackplate_Upper",  2.0 * bpv * rho_asa_solid, 2.0 * bpv, bpcg[0], +89.80),
        ("2x NoseBackplate_Lower",  2.0 * bpv * rho_asa_solid, 2.0 * bpv, bpcg[0], -89.80),
        ("2x NoseCone_Upper",       2.0 * nv * rho_asa_solid,  2.0 * nv,  ncg[0],  +89.80),
        ("2x NoseCone_Lower",       2.0 * nv * rho_asa_solid,  2.0 * nv,  ncg[0],  -89.80),
        ("2x AftSpinner_Upper",     2.0 * av * rho_asa_solid,  2.0 * av,  acg[0],  +89.80),
        ("2x AftSpinner_Lower",     2.0 * av * rho_asa_solid,  2.0 * av,  acg[0],  -89.80),
    ])

    for nm, src in [
        ("ForeBlend_Aft_Upper",  b02c),
        ("ForeBlend_Nose_Upper", b02c),
        ("Tailboom_Mid_Upper",   b02c),
        ("ForeBlend_Aft_Lower",  b02b),
        ("ForeBlend_Nose_Lower", b02b),
        ("Tailboom_Mid_Lower",   b02b),
        ("Nose_Bezel_Fairing",   b03),
        ("Tailboom_Aft",         b04),
    ]:
        v = src[nm]["volume_mm3"] / 1e6
        cg = src[nm]["center_of_mass"]
        base_items.append((nm, v * rho_asa_solid, v, cg[0], cg[2]))

    # Saltwater Default: ZERO external keel, mirror-smooth aft belly! 2x Flush Belly-Tucked BR-101039 SS bars (Mid -140 & Fore -76)!
    ballast_cfg = [
        ("BR-101039 Mid",       0.191,                   0.02882, -140.0, -82.50),
        ("BR-101039 Fore",      0.191,                   0.02882,  -76.0, -82.50),
    ]
    base_items.extend(ballast_cfg)

    m_base = sum(x[1] for x in base_items)
    v_base = sum(x[2] for x in base_items)

    foam_items: List[Tuple[str, float, float, float, float]] = []
    for c in cav["cavities"]:
        v_L = (c["volume_cm3"] * c["qty"]) / 1000.0
        cb = c["cb_mm"]
        z_eff = 0.5 * (cb[1] + cb[2]) if "QuadShroud" in c["name"] else cb[2]
        foam_items.append((f"Foam:{c['name']}", v_L * rho_foam, v_L, cb[0], z_eff))

    foam_vol_L = sum(x[2] for x in foam_items)
    foam_x_mm = sum(x[2] * x[3] for x in foam_items) / foam_vol_L
    foam_z_mm = sum(x[2] * x[4] for x in foam_items) / foam_vol_L

    all_items = base_items + foam_items
    mt = sum(x[1] for x in all_items)
    vt = sum(x[2] for x in all_items)
    net_sw_kg = vt * rho_sw - mt
    cgx = sum(x[1] * x[3] for x in all_items) / mt
    cgz = sum(x[1] * x[4] for x in all_items) / mt
    cbx = sum(x[2] * x[3] for x in all_items) / vt
    cbz = sum(x[2] * x[4] for x in all_items) / vt
    bg_z = cbz - cgz
    righting_Nm = mt * 9.81 * bg_z / 1000.0
    pitch_deg = math.degrees(math.atan2(cbx - cgx, max(bg_z, 0.1)))

    # Freshwater swap (1x BR-101039 Fore -76 + 2x flush ASA spacers -> 10-second single-bolt Bay 2 Mid removal!)
    fw_items = [x for x in all_items if not x[0].startswith("BR-101039") and not x[0].startswith("Ballast_Spacer")]
    fw_items.extend([
        ("Ballast_Spacer_Mid",  0.02882 * rho_asa_solid, 0.02882, -140.0, -82.50),
        ("BR-101039 Fore",      0.191,                   0.02882,  -76.0, -82.50),
    ])
    mt_fw = sum(x[1] for x in fw_items)
    vt_fw = sum(x[2] for x in fw_items)
    net_fw_kg = vt_fw * 1.000 - mt_fw
    cgx_fw = sum(x[1] * x[3] for x in fw_items) / mt_fw
    cgz_fw = sum(x[1] * x[4] for x in fw_items) / mt_fw
    cbx_fw = sum(x[2] * x[3] for x in fw_items) / vt_fw
    cbz_fw = sum(x[2] * x[4] for x in fw_items) / vt_fw
    bg_fw = cbz_fw - cgz_fw
    righting_fw = mt_fw * 9.81 * bg_fw / 1000.0
    pitch_fw = math.degrees(math.atan2(cbx_fw - cgx_fw, max(bg_fw, 0.1)))

    summary = {
        "version": "9.5",
        "printability": {
            "printer": "Bambu Lab H2D (300x320x320 mm dual-nozzle ASA + HIPS)",
            "parts": parts_summary,
            "total_asa_vol_L": round(tot_asa_vol_L, 3),
            "total_asa_mass_kg": round(tot_asa_mass_kg, 2),
            "infill_schedule": {
                "exterior_wetted_asa_g_cm3": rho_asa_solid,
                "infill_air_relied_upon_L": 0.0,
                "lower_fairings_mode": "100% solid 2.6mm monolithic H2D clamshells, free-flooded via Ø5.0mm drain/air-bleed vents",
                "internal_dry_sled_g_cm3": rho_sled,
            },
        },
        "hydrostatics": {
            "water_density_kg_m3": 1025.0,
            "ballast_config": "100% Flood-Proof Zero-Keel Spear (0.00L infill air): 100% Solid ASA + 8 lb/ft3 Marine Foam + 2x Flush Belly-Tucked BR-101039 SS",
            "baseline_dry_kg": round(m_base, 2),
            "baseline_disp_L": round(v_base, 2),
            "req_8lb_foam_L": round(foam_vol_L, 3),
            "req_12lb_foam_L": round(foam_vol_L, 3),
            "target_foam_x_mm": round(foam_x_mm, 1),
            "target_foam_z_mm": round(foam_z_mm, 1),
            "trimmed_dry_kg": round(mt, 2),
            "trimmed_disp_L": round(vt, 2),
            "net_buoyancy_sw_kg": round(net_sw_kg, 3),
            "cg_mm": [round(cgx, 1), 0.0, round(cgz, 1)],
            "cb_mm": [round(cbx, 1), 0.0, round(cbz, 1)],
            "bg_z_mm": round(bg_z, 1),
            "roll_righting_Nm": round(righting_Nm, 2),
            "static_pitch_deg": round(pitch_deg, 1),
            "freshwater_swap_1x_ss": {
                "dry_kg": round(mt_fw, 2),
                "disp_L": round(vt_fw, 2),
                "net_buoyancy_fw_kg": round(net_fw_kg, 3),
                "bg_z_mm": round(bg_fw, 1),
                "roll_righting_Nm": round(righting_fw, 2),
                "static_pitch_deg": round(pitch_fw, 1),
            },
        },
    }

    out = REPORTS_DIR / "v8_verification_summary.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Updated {out}:")
    print(json.dumps(summary["hydrostatics"], indent=2))
    return summary


if __name__ == "__main__":
    refresh_v86_summary()
