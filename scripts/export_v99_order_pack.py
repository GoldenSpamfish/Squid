"""Export & verify the complete Project Squid V9.9 Order-Ready Manufacturing Package:

1. SendCutSend 3-Part Same-Lot 0.125" (3.175mm) 5052-H32 Aluminum Pack (`manufacturing/sendcutsend/`):
   - Rear_ESC_Bracket_V99_5052_0125in.step + unfolded _flat.dxf + 10-gate DFM audit
   - Rear_ESC_Bracket_Upper_V99_5052_0125in.step + unfolded _flat.dxf + DFM audit
   - EndCap_Anchor_Ring_V99_5052_0125in.step + DFM audit
2. Bambu Lab H2D Production STL Pack (`manufacturing/stl_v99/`):
   - All 16 unique printable ASA parts (28 total printed pieces), fine STL quality,
     verified watertight via trimesh, exact H2D bounding-box check, volume & dry mass!
3. JLCPCB Carrier PDU v3.1 Upload Bundle (`manufacturing/pcb_pdu_v31/`):
   - Ready-to-upload Gerbers ZIP + BOM + CPL/POS + Schematic PDF
4. Form Now / JLC3DP Custom 316L SLM Propeller Verification (`manufacturing/propellers/`):
   - Verifies V2 CW & CCW STEP/STL integrity and writes SHA-256 manifest.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

import trimesh
from antigravity_cad import sc_client as SC

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "cad" / "parts"
MFG = ROOT / "manufacturing"
SCS_DIR = MFG / "sendcutsend"
STL_DIR = MFG / "stl_v99"
PCB_DIR = MFG / "pcb_pdu_v31"
PROP_DIR = MFG / "propellers"
_SM_BIN = shutil.which("agcad-sheetmetal") or str(Path(sys.executable).parent / "agcad-sheetmetal.exe")
AGCARD_SM = Path(_SM_BIN)

ASA_RHO_G_CM3 = 1.07

# (sc_file, body_name, qty, color, infill_policy, flat_bed_note)
PRINT_SPEC: List[Tuple[str, str, int, str, str, str]] = [
    ("01_internal_sled.sc",       "Sled_Aft",              1, "Black ASA",  "20% gyroid, 4 walls (dry internal)",         "Flat on X = 0.0 mm splice face"),
    ("01_internal_sled.sc",       "Sled_Fore",             1, "Black ASA",  "20% gyroid, 4 walls (dry internal)",         "Flat on X = 0.0 mm splice face"),
    ("01_internal_sled.sc",       "Battery_Front_Gate",    1, "Orange ASA", "40% gyroid, 4 walls (dry internal)",         "Flat on X = +196.8 mm front face"),
    ("01_internal_sled.sc",       "XT90_Keeper_Clamp",     1, "Orange ASA", "100% solid (high-clamp vise plate)",         "Flat on Y = -39.6 mm outer face"),
    ("02_quad_shroud_module.sc",  "QuadShroud_Quadrant",   4, "Black ASA",  "100% SOLID (0% flood-proof air!)",           "Flat on X = -266.0 mm aft face"),
    ("02_quad_shroud_module.sc",  "Spinner_NoseBackplate", 4, "Black ASA",  "100% SOLID",                                 "Flat on X = -113.5 mm aft face"),
    ("02_quad_shroud_module.sc",  "Motor_NoseCone",        4, "Orange ASA", "100% SOLID",                                 "Flat on X = -106.5 mm base face"),
    ("02_quad_shroud_module.sc",  "Motor_AftSpinner",      4, "Orange ASA", "100% SOLID",                                 "Flat on X = -241.15 mm base face"),
    ("02b_fairings_lower.sc",     "ForeBlend_Aft_Lower",   1, "Black ASA",  "100% SOLID (free-flood + cooling jacket)",   "Flat on X = -198.0 mm aft face"),
    ("02b_fairings_lower.sc",     "ForeBlend_Nose_Lower",  1, "Black ASA",  "100% SOLID (optional HIPS Lumen support)",   "Flat on X = -25.0 mm aft face"),
    ("02b_fairings_lower.sc",     "Tailboom_Mid_Lower",    1, "Black ASA",  "100% SOLID (free-flood + flush ports)",      "Flat on X = -266.0 mm fore face"),
    ("02c_fairings_upper.sc",     "ForeBlend_Aft_Upper",   1, "Black ASA",  "100% SOLID shell (pour foam @ X=-198)",      "Flat on X = -198.0 mm aft face"),
    ("02c_fairings_upper.sc",     "ForeBlend_Nose_Upper",  1, "Black ASA",  "100% SOLID shell (pour foam @ X=-25)",       "Flat on X = -25.0 mm aft face"),
    ("02c_fairings_upper.sc",     "Tailboom_Mid_Upper",    1, "Black ASA",  "100% SOLID shell (pour foam @ X=-266)",      "Flat on X = -266.0 mm fore face"),
    ("03_dorsal_light_cowl.sc",   "Nose_Bezel_Fairing",    1, "Black ASA",  "100% SOLID (bayonet twist-lock)",            "Flat on X = +176.0 mm aft face"),
    ("04_tailboom_modules.sc",    "Tailboom_Aft",          1, "Orange ASA", "100% SOLID (tether strain nozzle)",          "Flat on X = -465.0 mm fore face"),
]


def sha256_short(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def export_sendcutsend() -> List[Dict]:
    SCS_DIR.mkdir(parents=True, exist_ok=True)
    sled_sc = PARTS / "01_internal_sled.sc"
    scs_parts = [
        ("Rear_ESC_Bracket",       "Rear_ESC_Bracket_V99_5052_0125in",       [],     True),
        ("Rear_ESC_Bracket_Upper", "Rear_ESC_Bracket_Upper_V99_5052_0125in", [],     True),
        ("EndCap_Anchor_Ring",     "EndCap_Anchor_Ring_V99_5052_0125in",     ["M4"], False),
    ]
    # Batch-export all 3 STEPs in one solidcraft invocation!
    cmds = [
        SC.cmd("file.export", path=str(SCS_DIR / f"{stem}.step"), format="step", bodies=[bname])
        for bname, stem, _, _ in scs_parts
    ]
    print("Exporting 3x V9.9 SendCutSend 0.125\" 5052-H32 Al STEPs...")
    SC.run_script(cmds, in_file=sled_sc, timeout=120)

    results = []
    for bname, stem, taps, make_dxf in scs_parts:
        step_p = SCS_DIR / f"{stem}.step"
        dxf_p = SCS_DIR / f"{stem}_flat.dxf"
        rep_p = SCS_DIR / f"{stem}_dfm_report.json"
        plt_p = SCS_DIR / f"{stem}_dfm_sheet.png"
        args = [
            str(AGCARD_SM),
            "--step", str(step_p),
            "--material", "5052 Aluminum",
            "--thickness-in", "0.125",
            "--out", str(rep_p),
            "--plot", str(plt_p),
        ]
        if make_dxf:
            args.extend(["--export-dxf", str(dxf_p)])
        if taps:
            args.extend(["--taps", *taps])
        print(f"  Auditing {stem}.step via agcad-sheetmetal...")
        proc = subprocess.run(args, capture_output=True, text=True, check=False)
        rep = json.loads(rep_p.read_text(encoding="utf-8")) if rep_p.exists() else {"verdict": "ERROR", "stderr": proc.stderr}
        print(f"    -> Verdict: {rep.get('verdict')} | Order Ready: {rep.get('sendcutsend_order_ready')} | Flat: {rep.get('flat_pattern_mm')}")
        results.append({
            "body": bname,
            "step": step_p.name,
            "dxf": dxf_p.name if (make_dxf and dxf_p.exists()) else None,
            "report": rep_p.name,
            "verdict": rep.get("verdict"),
            "order_ready": rep.get("sendcutsend_order_ready"),
            "taps": taps,
            "flat_mm": rep.get("flat_pattern_mm"),
            "sha256": sha256_short(step_p),
        })
    return results


def export_bambu_stls() -> List[Dict]:
    STL_DIR.mkdir(parents=True, exist_ok=True)
    # Group by source .sc file so each .sc opens only ONCE!
    by_sc: Dict[str, List[Tuple[str, int, str, str, str]]] = {}
    for sc_fn, bname, qty, col, inf, bed in PRINT_SPEC:
        by_sc.setdefault(sc_fn, []).append((bname, qty, col, inf, bed))

    manifest = []
    for sc_fn, items in by_sc.items():
        sc_p = PARTS / sc_fn
        cmds = [
            SC.cmd("file.export", path=str(STL_DIR / f"Squid_V99_{bname}.stl"), format="stl", quality="fine", bodies=[bname])
            for bname, *_ in items
        ]
        print(f"Exporting {len(items)} fine STLs from {sc_fn}...")
        SC.run_script(cmds, in_file=sc_p, timeout=180)
        for bname, qty, col, inf, bed in items:
            stl_p = STL_DIR / f"Squid_V99_{bname}.stl"
            m = trimesh.load(str(stl_p), force="mesh")
            ext = [round(float(x), 1) for x in m.extents]
            vol_cm3 = round(abs(float(m.volume)) / 1000.0, 1)
            # Effective fill factor (1.00 for 100% solid, 0.55 for 20% gyroid w/ 4 thick walls, 0.70 for 40% gyroid)
            fill_f = 1.00 if "100%" in inf else (0.70 if "40%" in inf else 0.55)
            mass_ea_g = round(vol_cm3 * ASA_RHO_G_CM3 * fill_f, 1)
            h2d_ok = (sorted(ext)[0] <= 300.0 and sorted(ext)[1] <= 320.0 and sorted(ext)[2] <= 320.0)
            row = {
                "file": stl_p.name,
                "body": bname,
                "qty": qty,
                "color": col,
                "infill": inf,
                "flat_bed": bed,
                "bbox_mm": ext,
                "fits_h2d": h2d_ok,
                "watertight": bool(m.is_watertight),
                "triangles": int(len(m.faces)),
                "vol_cm3_ea": vol_cm3,
                "mass_g_ea": mass_ea_g,
                "mass_g_total": round(mass_ea_g * qty, 1),
                "sha256": sha256_short(stl_p),
            }
            manifest.append(row)
            print(f"  {stl_p.name:36s} | x{qty} | {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:5.1f}mm | WT={row['watertight']} | {mass_ea_g:5.1f}g ea ({row['mass_g_total']:6.1f}g tot)")
    return manifest


def stage_pcb_and_props() -> Dict:
    PCB_DIR.mkdir(parents=True, exist_ok=True)
    kicad_exp = ROOT / "electronics" / "carrier_pdu" / "kicad" / "exports"
    gerber_src = kicad_exp / "gerbers"
    gerber_zip = PCB_DIR / "Squid_Carrier_PDU_v31_JLCPCB_Gerbers.zip"
    with zipfile.ZipFile(gerber_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(gerber_src.iterdir()):
            if p.is_file():
                zf.write(p, arcname=p.name)
    for fn in ("Squid_Carrier_PDU_v3_BOM.csv", "Squid_Carrier_PDU_v3_POS.csv", "Squid_Carrier_PDU_v3_schematic.pdf", "Squid_Carrier_PDU_v3.step"):
        src = kicad_exp / fn
        if src.exists():
            shutil.copy2(src, PCB_DIR / fn)
    priced = ROOT / "electronics" / "carrier_pdu" / "squid_carrier_pdu_v3_bom_priced.csv"
    if priced.exists():
        shutil.copy2(priced, PCB_DIR / priced.name)

    props = []
    for hand, quads in [("CW", "UR (0 deg) & LL (180 deg)"), ("CCW", "UL (90 deg) & LR (270 deg)")]:
        sp = PROP_DIR / f"Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_{hand}.step"
        stlp = PROP_DIR / f"Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_{hand}.stl"
        m = trimesh.load(str(stlp), force="mesh")
        vol_cm3 = round(abs(float(m.volume)) / 1000.0, 2)
        props.append({
            "hand": hand,
            "qty": 2,
            "quadrants": quads,
            "step": sp.name,
            "stl": stlp.name,
            "watertight": bool(m.is_watertight),
            "vol_cm3": vol_cm3,
            "mass_316L_g_ea": round(vol_cm3 * 7.98, 1),
            "sha256_step": sha256_short(sp),
        })
    return {
        "pcb_gerber_zip": gerber_zip.name,
        "pcb_gerber_sha256": sha256_short(gerber_zip),
        "propellers": props,
    }


def main() -> None:
    scs = export_sendcutsend()
    stls = export_bambu_stls()
    pcb_props = stage_pcb_and_props()

    black_g = sum(r["mass_g_total"] for r in stls if "Black" in r["color"])
    orange_g = sum(r["mass_g_total"] for r in stls if "Orange" in r["color"])
    total_pcs = sum(r["qty"] for r in stls)
    all_wt = all(r["watertight"] for r in stls)
    all_h2d = all(r["fits_h2d"] for r in stls)

    out_manifest = {
        "version": "V9.9",
        "sendcutsend": scs,
        "bambu_h2d_stls": {
            "unique_parts": len(stls),
            "total_printed_pieces": total_pcs,
            "all_watertight": all_wt,
            "all_fit_h2d": all_h2d,
            "black_asa_total_g": round(black_g, 1),
            "orange_asa_total_g": round(orange_g, 1),
            "total_asa_kg": round((black_g + orange_g) / 1000.0, 2),
            "parts": stls,
        },
        **pcb_props,
    }
    man_p = MFG / "V9_9_ORDER_MANIFEST.json"
    man_p.write_text(json.dumps(out_manifest, indent=2), encoding="utf-8")
    print(f"\n=== V9.9 ORDER PACK SUMMARY ===")
    print(f"  SendCutSend 5052 Al: {sum(1 for r in scs if r['order_ready'])}/{len(scs)} ORDER-READY")
    print(f"  Bambu Lab H2D STLs : {len(stls)} unique ({total_pcs} pcs) | Watertight={all_wt} | H2D Fit={all_h2d}")
    print(f"  Filament Totals    : Black ASA = {black_g/1000:.2f} kg | Orange ASA = {orange_g/1000:.2f} kg | Total = {(black_g+orange_g)/1000:.2f} kg")
    print(f"  Manifest           -> {man_p}")


if __name__ == "__main__":
    main()
