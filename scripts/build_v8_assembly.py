"""Build Top-Level Live-Linked Assembly (`cad/asm_squid_rov.sc`) for Project Squid Production V8.

Conforms strictly to Antigravity-CAD Bottom-Up & Single-Instance Assembly Architecture:
  - Contains ZERO part modeling features — ONLY live `component.insert_design` links downward into `cad/parts/`!
  - Instances the canonical single-quadrant propulsion module (`02_quad_shroud_module.sc`) 4x around the X axis
    (`reuse=True`, `axis=[1, 0, 0]`, `angle = 0 / 90 / 180 / 270 deg`) for single-source-of-truth edits & clean BOM counts!
  - Runs `inspect.interference` across the entire assembled ROV (verifying 0 solid collisions) and `assembly.bom`.
  - Renders native Vulkan GPU inspection views (Hero Front, Hero Rear, Side, Nose-On, Cutaway Y=0) for immediate visual review.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

ROOT = Path(__file__).resolve().parent.parent
CAD_DIR = ROOT / "cad"
PARTS_DIR = CAD_DIR / "parts"
ASM_SC = CAD_DIR / "asm_squid_rov.sc"
RENDER_DIR = ROOT / "renders" / "v8_production"


def build_assembly() -> Path:
    cmds: List[SC.Cmd] = [
        # 1. COTS Core (4" Tube, Flanges, Dome, 7x Penetrators, 2x Zeee 6S LiPos, Pi/FC/ESC/Cam, 1x Lumen R2)
        SC.insert_design(PARTS_DIR / "00_squid_cots_core.sc", name="Asm_COTS_Core", parent="root"),
        # 2. 2-Piece Printable Internal Sled (Sled_Aft + Sled_Fore)
        SC.insert_design(PARTS_DIR / "01_internal_sled.sc", name="Asm_Internal_Sled", parent="root"),
        # 3. 4x Instanced Canonical Monolithic Outrunner Propulsion Shrouds (0 / 90 / 180 / 270 deg, reuse=True!)
        SC.insert_design(PARTS_DIR / "02_quad_shroud_module.sc", name="Asm_Quad_UR_000", parent="root"),
        SC.insert_design(PARTS_DIR / "02_quad_shroud_module.sc", name="Asm_Quad_UL_090", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="90 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        SC.insert_design(PARTS_DIR / "02_quad_shroud_module.sc", name="Asm_Quad_LL_180", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="180 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        SC.insert_design(PARTS_DIR / "02_quad_shroud_module.sc", name="Asm_Quad_LR_270", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="270 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        # 3A-bis. Production Weight-Reduced V2 SLM 316L Counter-Rotating CW/CCW Kaplan Propellers (Ø96.000mm curved tips, R=2.0mm fillets!)
        #         UR (0°) & LL (180°) = CW; UL (90°) & LR (270°) = CCW for zero net roll torque!
        SC.insert_design(PARTS_DIR / "08a_prop_v2_cw.sc", name="Asm_Prop_UR_CW", parent="root"),
        SC.insert_design(PARTS_DIR / "08a_prop_v2_cw.sc", name="Asm_Prop_LL_CW", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="180 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        SC.insert_design(PARTS_DIR / "08b_prop_v2_ccw.sc", name="Asm_Prop_UL_CCW", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="90 deg", origin=[0.0, 0.0, 0.0]),
        SC.insert_design(PARTS_DIR / "08b_prop_v2_ccw.sc", name="Asm_Prop_LR_CCW", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="270 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        # 3B. Lower-Left & Lower-Right Fairings (Keel Ballast inserts on BELLY seam ONLY — ZERO unused flank holes!)
        SC.insert_design(PARTS_DIR / "02b_fairings_lower.sc", name="Asm_FairLow", parent="root"),
        # 3C. Upper-Right & Upper-Left Fairings (dorsal & tether holes ONLY on the TOP seam — ZERO unused flank holes!)
        SC.insert_design(PARTS_DIR / "02c_fairings_upper.sc", name="Asm_FairUp", parent="root"),
        # 4. Sleek Integral Cobra-Hood Dorsal Light Cowling & Spine
        SC.insert_design(PARTS_DIR / "03_dorsal_light_cowl.sc", name="Asm_Dorsal_Cowl", parent="root"),
        # 5. Modular Needle Tailboom + Integral Aft Tether Rail
        SC.insert_design(PARTS_DIR / "04_tailboom_modules.sc", name="Asm_Tailboom", parent="root"),
        # 5B. Field-Tunable Ventral Keel Ballast System (Keel_Ballast_Tray + Fore/Aft StandOffs + 5x Blue Robotics BR-101039 SS Weights!)
        SC.insert_design(PARTS_DIR / "07_keel_ballast.sc", name="Asm_Keel_Ballast", parent="root"),
        # 6. 4x Instanced Quadrant Waterproof Motor Harnesses, 60x SS316 M4 Screws & 28x Brass Inserts (`reuse=True`!)
        SC.insert_design(PARTS_DIR / "05_quad_cables_fasteners.sc", name="Asm_QuadHW_UR_000", parent="root"),
        SC.insert_design(PARTS_DIR / "05_quad_cables_fasteners.sc", name="Asm_QuadHW_UL_090", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="90 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        SC.insert_design(PARTS_DIR / "05_quad_cables_fasteners.sc", name="Asm_QuadHW_LL_180", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="180 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        SC.insert_design(PARTS_DIR / "05_quad_cables_fasteners.sc", name="Asm_QuadHW_LR_270", parent="root",
                         axis=[1.0, 0.0, 0.0], angle="270 deg", origin=[0.0, 0.0, 0.0], reuse=True),
        # 7. Centerline Waterproof Cables (Lumen R2, Safety-Yellow Fathom Tether, 12S Jumpers) & Hull/Sled Fasteners
        SC.insert_design(PARTS_DIR / "06_hull_cables_fasteners.sc", name="Asm_Hull_Cables_HW", parent="root"),
        SC.cmd("browser.toggle_reference"),
    ]

    print(f"Building live-linked top-level assembly -> {ASM_SC}...")
    SC.run_script(cmds, save_file=ASM_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(ASM_SC)
    print(f"  asm_squid_rov.sc: {len(ev['bodies'])} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))

    # Run native B-Rep interference check & BOM report!
    res = SC.run_script(
        [SC.cmd("inspect.interference"), SC.cmd("assembly.bom")],
        in_file=ASM_SC, results=True, timeout=180,
    )
    interf = res[0]
    bom = res[1]
    print("\n=== INTERFERENCE CHECK ===")
    print(json.dumps(interf, indent=2)[:2000])
    print("\n=== ASSEMBLY BOM ===")
    print(json.dumps(bom, indent=2)[:2000])
    return ASM_SC


def render_preview(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v8_hero_front.png", {"target": [-210, 0, 12], "yaw": -0.78, "pitch": 0.28, "distance": 1220}, None),
        ("v8_hero_rear.png",  {"target": [-225, 0, 10], "yaw": +0.78, "pitch": 0.28, "distance": 1220}, None),
        ("v8_side.png",       {"target": [-215, 0, 12], "yaw": 0.0,   "pitch": 0.0,  "distance": 1240}, None),
        ("v8_nose.png",       {"target": [0, 0, 10],    "yaw": -1.5708, "pitch": 0.0, "distance": 660}, None),
        ("v8_cutaway_y0.png", {"target": [-215, 0, 16], "yaw": 0.0,   "pitch": 0.04, "distance": 1220}, "y=0,flip"),
    ]
    for fname, cam, sec in views:
        out = RENDER_DIR / fname
        print(f"Rendering {fname}...")
        SC.snapshot_cad(sc_path, out, camera=cam, section=sec, width=1500, height=960, quality="fine", no_grid=True, no_axes=True)


if __name__ == "__main__":
    p = build_assembly()
    render_preview(p)
