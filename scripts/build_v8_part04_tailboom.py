"""Build Tier 2 (`04_tailboom_modules.sc`) — Streamlined Torpedo Tail Cone with Centerline Tail-Tip Tether Nozzle.

V8.6 Hydrodynamic Tail-Tip Tether Exit Upgrade:
  - Eliminates the protruding dorsal `Tether_TailRail` fin and dorsal tether wake (zero parasitic fin drag & zero pitch-up drag torque!).
  - `Tailboom_Aft` (`X = -695.0 .. -465.0 mm`, 230.0 x 108 x 108 mm <= 256 mm bed, prints flat on X = -465!):
      * Pure mathematical circular convergence (`quarter_circle_0dof`) ending in a sleek tapered tail-tip exit nozzle (`X = -695.0 mm`)
        with a smooth `Ø10.5 mm` axial tether bore + `45°` chafing-free exit bellmouth (`Ø10.5 -> Ø14.5 mm`) and a recessed `45°`-beveled
        circumferential Kellums-grip / Dyneema strain-relief groove (`Ø21.0 mm` @ `X = -687.5 mm`, 0% overhang, zero load on M10 penetrator!).
      * Concentric `Ø78.6 mm` front slip-socket (`X = -465..-487.5 mm`) with `4×` externally accessible flush radial M4x12 SHCS (`Ø4.8 mm` ASA clearance).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

sys.path.insert(0, str(Path(__file__).parent))
from build_v8_part02_quadrant import quarter_circle_0dof

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"

C_TIP_DARK   = "#1A1F27"
C_TETHER_ORG = "#E85D04"
INV_SQRT2 = 1.0 / math.sqrt(2.0)


def build_part04_tailboom(cots_sc: Path, upper_sc: Path) -> Path:
    out_sc = PARTS_DIR / "04_tailboom_modules.sc"

    cmds: List[SC.Cmd] = [
        SC.add_param("tail_split_x", "-465.0 mm"),
        SC.add_param("tail_dome_base_x", "-685.0 mm"),
    ]
    cmds.append(SC.insert_design(cots_sc,  name="Ref_COTS_Core",   parent="root"))
    cmds.append(SC.insert_design(upper_sc, name="Ref_Fairings_Up", parent="root"))

    # =========================================================================
    # 1. TAILBOOM AFT TORPEDO CONE + SPHERICAL DOME + EXTERNAL RADIAL BOLTS (X = -699.4 .. -465 mm!)
    # =========================================================================
    cmds.append(SC.new_component("Tailboom_Aft_Comp", parent="root", activate=True, grounded=True))
    m = 132.0 / (2.0 ** 0.5)
    cmds.extend([
        SC.offset_plane("YZ", "-685 mm", name="Pl_TA_T0"),
        SC.offset_plane("YZ", "-565 mm", name="Pl_TA_T1"),
        SC.offset_plane("YZ", "-465 mm", name="Pl_TA_Fore"),
        SC.offset_plane("YZ", "-365 mm", name="Pl_TA_T2"),
        SC.offset_plane("YZ", "-266 mm", name="Pl_TA_T3"),
        SC.offset_plane("YZ", "-238 mm", name="Pl_TA_T4"),

        # Pure axisymmetric submarine teardrop fuselage matching Tailboom_Mid 100.000% (14.7mm solid wall at X=-465 slip-socket!)
        *quarter_circle_0dof("Pl_TA_T0",   "TA_SecT0",   12.20),
        *quarter_circle_0dof("Pl_TA_T1",   "TA_SecT1",   31.50),
        *quarter_circle_0dof("Pl_TA_Fore", "TA_SecFore", 54.00),
        *quarter_circle_0dof("Pl_TA_T2",   "TA_SecT2",   86.50),
        *quarter_circle_0dof("Pl_TA_T3",   "TA_SecT3",  103.50),
        *quarter_circle_0dof("Pl_TA_T4",   "TA_SecT4",  103.50),

        SC.cmd("solid.loft",
               sections=[{"sketch": "TA_SecT0"}, {"sketch": "TA_SecT1"}, {"sketch": "TA_SecFore"},
                         {"sketch": "TA_SecT2"}, {"sketch": "TA_SecT3"}, {"sketch": "TA_SecT4"}],
               operation="new", body_name="Tailboom_Aft"),
        SC.cmd("solid.box", length=250.0, width=220.0, height=220.0, center=[-340.0, 90.0, 90.0],
               operation="cut", targets=["Tailboom_Aft"]),
        SC.cmd("solid.mirror", bodies=["Tailboom_Aft"], plane="XZ", combine=True),
        SC.cmd("solid.mirror", bodies=["Tailboom_Aft"], plane="XY", combine=True),

        # Smooth Revolved Torpedo Tail-Tip Tether Nozzle (`X=-684.5 -> -695.0 mm`, >=2.6mm rounded toroidal exit lip, R=1.0mm Kellums groove!)
        SC.cmd("sketch.create", plane="XY", name="TA_Nozzle_Sk"),
        *SC.rounded_polygon_cmds([
            (-684.5,  5.25),
            (-684.5, 12.20),
            (-685.5, 12.10),
            (-687.3, 10.40),
            (-691.3, 10.40),
            (-692.2, 11.40),
            (-695.0,  9.60),
            (-695.0,  7.00),
            (-693.0,  5.25),
        ], radii=[0.0, 0.0, 0.9, 0.9, 0.9, 0.9, 1.25, 1.25, 0.6]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="TA_Nozzle_Sk", axis="X", angle="360 deg", operation="join", targets=["Tailboom_Aft"]),

        # Concentric Slip-Socket (Ø78.6mm, X=-465..-487.5) + V9.4 Expanded Conical Annular Pour-Foam Chamber (>=4.2mm solid wall, 0% overhang!)
        # Uses STRICTLY RULED 2-section lofts (`Sec0->Sec1`, `Sec1->Sec2`, `Sec2->Sec3`) so wall never dips below 4.25mm anywhere!
        SC.offset_plane("YZ", "-650 mm",   name="Pl_TAP_Tip"),
        SC.offset_plane("YZ", "-503 mm",   name="Pl_TAP_Step"),
        SC.offset_plane("YZ", "-487.5 mm", name="Pl_TAP_SockEnd"),

        SC.cmd("sketch.create", plane="Pl_TAP_Tip", name="TAP_Sec0"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=22.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="22 mm"),
        SC.cmd("sketch.finish"),

        SC.cmd("sketch.create", plane="Pl_TA_T1", name="TAP_Sec1"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=54.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="54.5 mm"),
        SC.cmd("sketch.finish"),

        SC.cmd("sketch.create", plane="Pl_TAP_Step", name="TAP_Sec2"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=74.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="74 mm"),
        SC.cmd("sketch.finish"),

        SC.cmd("sketch.create", plane="Pl_TAP_SockEnd", name="TAP_Sec3"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=78.6),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="78.6 mm"),
        SC.cmd("sketch.finish"),

        SC.cmd("sketch.create", plane="Pl_TA_Fore", name="TAP_Sec4"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=78.6),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="78.6 mm"),
        SC.cmd("sketch.finish"),

        SC.cmd("solid.loft", sections=[{"sketch": "TAP_Sec0"}, {"sketch": "TAP_Sec1"}],
               operation="cut", targets=["Tailboom_Aft"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TAP_Sec1"}, {"sketch": "TAP_Sec2"}],
               operation="cut", targets=["Tailboom_Aft"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TAP_Sec2"}, {"sketch": "TAP_Sec3"}],
               operation="cut", targets=["Tailboom_Aft"]),
        SC.cmd("solid.extrude", sketch="TAP_Sec4", distance="22.8 mm", direction="negative",
               operation="cut", targets=["Tailboom_Aft"]),
        # V9.4 Integral Ø18.0mm Solid Watertight Centerline Tether Guide Sleeve (X=-656..-465, sits flat on X=-465 print bed -> 0% overhang!)
        # Completely isolates the ~340 mL conical annular pour-foam chamber (X=-655..-487.5) from the Ø10.5mm axial tether bore (3.75mm solid wall!)
        SC.cmd("solid.cylinder", diameter=18.0, height=191.0, base=[-656.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="join", targets=["Tailboom_Aft"]),
        # Connect Ø10.5mm axial tether bore cleanly from X=-686 straight through X=-465 inside the integral watertight guide sleeve!
        SC.cmd("solid.cylinder", diameter=10.5, height=222.0, base=[-686.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=["Tailboom_Aft"]),

        # 4x 100% EXTERNALLY ACCESSIBLE Flush-Counterbored Radial M4 Mounting Holes (@ X=-476, 45/135/225/315 deg, Ø4.8mm ASA clearance)!
        # Bolts straight through Tailboom_Aft outer wall (seat r=43.2 -> 3.9mm solid clamping shoulder!) into Tailboom_Mid tenon direct-thread pilots!
        *[
            SC.cmd("solid.cylinder", diameter=4.8, height=12.0,
                   base=[-476.0, sy * 38.0 * INV_SQRT2, sz * 38.0 * INV_SQRT2],
                   axis=[0.0, sy * INV_SQRT2, sz * INV_SQRT2],
                   operation="cut", targets=["Tailboom_Aft"])
            for sy, sz in [(+1, +1), (-1, +1), (-1, -1), (+1, -1)]
        ],
        *[
            SC.cmd("solid.cylinder", diameter=7.8, height=20.0,
                   base=[-476.0, sy * 43.2 * INV_SQRT2, sz * 43.2 * INV_SQRT2],
                   axis=[0.0, sy * INV_SQRT2, sz * INV_SQRT2],
                   operation="cut", targets=["Tailboom_Aft"])
            for sy, sz in [(+1, +1), (-1, +1), (-1, -1), (+1, -1)]
        ],

        SC.assign_appearance(color=C_TIP_DARK, bodies=["Tailboom_Aft"]),
    ])

    ref_bodies = [
        "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
        "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
        "Ref_Pen_Tether", "Ref_Pen_Lumen", "Ref_Pen_Bar30", "Ref_Pen_Vent",
        "Ref_LiPo_12S_Stick", "Ref_PiZero", "Ref_FC_LucidH7",
        "Ref_ESC_4in1", "Ref_Camera_USB", "Ref_Compass_IST8310", "Ref_Lumen_R2", "Ref_Lumen_R2_Lens",
        "ForeBlend_Upper_R", "ForeBlend_Upper_L", "Tailboom_Mid_Upper_R", "Tailboom_Mid_Upper_L",
    ]
    cmds.append(SC.activate_component("root"))
    cmds.append(SC.remove_bodies(ref_bodies))
    cmds.append(SC.cmd("browser.toggle_reference"))

    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=180, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    build_part04_tailboom(
        PARTS_DIR / "00_squid_cots_core.sc",
        PARTS_DIR / "02c_fairings_upper.sc",
    )
