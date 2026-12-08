"""Build Part 07: Integral Streamlined Conformal Ventral Keel Ballast System (`07_keel_ballast.sc`) — V8.9.

V8.9 Zero-Thin-Wall & Ergonomic Upgrade:
  - Top mating face boolean-sculpted directly against the EXACT V8.9 pure-axisymmetric lower hull (`quarter_circle_0dof`:
    ForeBlend R=103.5->92->70.5->60.5, QuadShroud R=103.5 drum, Tailboom_Mid R=103.5->86.5->54->31.5->12.2).
  - Widened keel sole (`y_bot=26.6mm, y_top=27.2mm, r_bot=3.0mm`) -> rock-solid >=2.4mm flat sole rim & >=5.4mm side walls
    around all 3x `Y=±21.2mm` ballast pockets (ZERO 0.57mm/0.89mm side thin walls!).
  - Full-width sole extends to `X=-65.0mm` (`4.7mm` solid wall ahead of Bay 3 `-69.7mm` -> ZERO 0.21mm front corner pinch!).
  - Thickened rounded skeg (`X=-422.0mm`, >=8.0mm solid below hull + R=2.5mm rounded end) and prow (`X=+16.0mm`, >=8.2mm solid + R=2.5mm end)
    -> ZERO 0.05mm feather tips, sleek hand-friendly submarine keel profile!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

sys.path.insert(0, str(Path(__file__).parent))
from build_v8_part02_quadrant import quarter_circle_0dof

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"

C_KEEL_ASA   = "#171D25"
C_SPACER_ASA = "#2D3748"
C_BALLAST_SS = [196, 202, 210]


def _beveled_rect(x0: float, x1: float, y0: float, y1: float, c: float) -> list[tuple[float, float]]:
    """8-vertex octagon (45-deg corner reliefs) -> clears R3 weight corners with ZERO partial-fillet DFM breaks!"""
    return [
        (x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c),
    ]


def _keel_half_sec(plane: str, name: str, y_top: float, y_bot: float, z_top: float, z_bot: float, r_bot: float) -> List[SC.Cmd]:
    """Symmetric half-section (Y >= 0, mirrored across XZ!) for smooth G2 submarine ventral keel loft."""
    return [
        SC.cmd("sketch.create", plane=plane, name=name),
        *SC.rounded_polygon_cmds(
            [(0.0, z_top), (y_top, z_top), (y_bot, z_bot), (0.0, z_bot)],
            radii=[0.0, 0.0, r_bot, 0.0],
        ),
        SC.cmd("sketch.finish"),
    ]


def _undrilled_tm_qs_cmds(prefix: str) -> tuple[List[SC.Cmd], list[str]]:
    """Exact V8.9 un-drilled pure-axisymmetric Tailboom_Mid + QuadShroud lower belly lofts."""
    b_tm, b_qs = f"Tmp_{prefix}_TM", f"Tmp_{prefix}_QS"
    cmds: List[SC.Cmd] = [
        SC.offset_plane("YZ", "-685 mm", name=f"Pl_{prefix}_TM0"),
        SC.offset_plane("YZ", "-565 mm", name=f"Pl_{prefix}_TM1"),
        SC.offset_plane("YZ", "-465 mm", name=f"Pl_{prefix}_TM2"),
        SC.offset_plane("YZ", "-365 mm", name=f"Pl_{prefix}_TM3"),
        SC.offset_plane("YZ", "-266 mm", name=f"Pl_{prefix}_TM4"),
        SC.offset_plane("YZ", "-238 mm", name=f"Pl_{prefix}_TM5"),
        *quarter_circle_0dof(f"Pl_{prefix}_TM0", f"{prefix}_TM0",  12.20),
        *quarter_circle_0dof(f"Pl_{prefix}_TM1", f"{prefix}_TM1",  31.50),
        *quarter_circle_0dof(f"Pl_{prefix}_TM2", f"{prefix}_TM2",  54.00),
        *quarter_circle_0dof(f"Pl_{prefix}_TM3", f"{prefix}_TM3",  86.50),
        *quarter_circle_0dof(f"Pl_{prefix}_TM4", f"{prefix}_TM4", 103.50),
        *quarter_circle_0dof(f"Pl_{prefix}_TM5", f"{prefix}_TM5", 103.50),
        SC.cmd("solid.loft",
               sections=[{"sketch": f"{prefix}_TM0"}, {"sketch": f"{prefix}_TM1"}, {"sketch": f"{prefix}_TM2"},
                         {"sketch": f"{prefix}_TM3"}, {"sketch": f"{prefix}_TM4"}, {"sketch": f"{prefix}_TM5"}],
               operation="new", body_name=b_tm),
        SC.cmd("solid.box", length=40.0, width=220.0, height=220.0, center=[-246.0, 90.0, 90.0], operation="cut", targets=[b_tm]),
        SC.cmd("solid.mirror", bodies=[b_tm], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=[b_tm], plane="XZ", combine=True),

        # QuadShroud pure axisymmetric R=103.5mm central drum (X = -266 .. -136)
        SC.cmd("solid.extrude", sketch=f"{prefix}_TM4", distance="130 mm", operation="new", body_name=b_qs),
        SC.cmd("solid.mirror", bodies=[b_qs], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=[b_qs], plane="XZ", combine=True),
    ]
    return cmds, [b_tm, b_qs]


def _undrilled_qs_fb_cmds(prefix: str) -> tuple[List[SC.Cmd], list[str]]:
    """Exact V8.9 un-drilled pure-axisymmetric QuadShroud + ForeBlend lower belly lofts."""
    b_qs, b_fb = f"Tmp_{prefix}_QS", f"Tmp_{prefix}_FB"
    cmds: List[SC.Cmd] = [
        SC.offset_plane("YZ", "-266 mm", name=f"Pl_{prefix}_QS0"),
        SC.offset_plane("YZ", "-136 mm", name=f"Pl_{prefix}_QS5"),
        *quarter_circle_0dof(f"Pl_{prefix}_QS0", f"{prefix}_QS0", 103.50),
        SC.cmd("solid.extrude", sketch=f"{prefix}_QS0", distance="130 mm", operation="new", body_name=b_qs),
        SC.cmd("solid.mirror", bodies=[b_qs], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=[b_qs], plane="XZ", combine=True),

        # ForeBlend exact V8.9 pure circular loft (R=103.5 -> 92.0 -> 70.5 -> 60.5)
        SC.offset_plane("YZ", "-65 mm", name=f"Pl_{prefix}_FB1"),
        SC.offset_plane("YZ", "+5 mm",  name=f"Pl_{prefix}_FB2"),
        SC.offset_plane("YZ", "+35 mm", name=f"Pl_{prefix}_FB3"),
        *quarter_circle_0dof(f"Pl_{prefix}_QS5", f"{prefix}_QS5", 103.50),
        *quarter_circle_0dof(f"Pl_{prefix}_FB1", f"{prefix}_FB1",  92.00),
        *quarter_circle_0dof(f"Pl_{prefix}_FB2", f"{prefix}_FB2",  70.50),
        *quarter_circle_0dof(f"Pl_{prefix}_FB3", f"{prefix}_FB3",  60.50),
        SC.cmd("solid.loft",
               sections=[{"sketch": f"{prefix}_QS5"}, {"sketch": f"{prefix}_FB1"},
                         {"sketch": f"{prefix}_FB2"}, {"sketch": f"{prefix}_FB3"}],
               operation="new", body_name=b_fb),
        SC.cmd("solid.mirror", bodies=[b_fb], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=[b_fb], plane="XZ", combine=True),
    ]
    return cmds, [b_qs, b_fb]


def build_part07_keel_ballast() -> Path:
    out_sc = PARTS_DIR / "07_keel_ballast.sc"
    cmds: List[SC.Cmd] = []

    # =========================================================================
    # 1. V9.1 SMOOTH G2 STREAMLINED CONFORMAL VENTRAL KEEL AFT (`Ventral_Keel_Aft`, X = -422 .. -194.5 mm = 227.5 mm <= 256 mm!)
    # =========================================================================
    cmds.append(SC.new_component("Ventral_Keel_Aft_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-425.0 mm", name="Pl_VKA_Cap"),
        SC.offset_plane("YZ", "-422.0 mm", name="Pl_VKA_0"),
        SC.offset_plane("YZ", "-365.0 mm", name="Pl_VKA_1"),
        SC.offset_plane("YZ", "-310.0 mm", name="Pl_VKA_2"),
        SC.offset_plane("YZ", "-282.0 mm", name="Pl_VKA_2b"),
        SC.offset_plane("YZ", "-272.0 mm", name="Pl_VKA_3"),
        SC.offset_plane("YZ", "-194.5 mm", name="Pl_VKA_4"),

        # Monotonic smooth G2 spline taper (ZERO double-inflection spline fold -> 0.0mm knife-edge!)
        *_keel_half_sec("Pl_VKA_Cap", "VKA_SecCap",  3.6,  2.6,  -60.0,  -71.5, 1.5),
        *_keel_half_sec("Pl_VKA_0",   "VKA_Sec0",    7.2,  6.0,  -60.0,  -76.5, 2.4),
        *_keel_half_sec("Pl_VKA_1",   "VKA_Sec1",   14.2, 13.0,  -78.0, -101.0, 3.0),
        *_keel_half_sec("Pl_VKA_2",   "VKA_Sec2",   20.4, 21.8,  -92.0, -120.5, 3.2),
        *_keel_half_sec("Pl_VKA_2b",  "VKA_Sec2b",  21.0, 25.4,  -94.5, -127.2, 3.1),
        *_keel_half_sec("Pl_VKA_3",   "VKA_Sec3",   21.2, 26.6,  -95.0, -128.5, 3.0),
        *_keel_half_sec("Pl_VKA_4",   "VKA_Sec4",   21.2, 26.6,  -95.0, -128.5, 3.0),

        SC.cmd("solid.loft",
               sections=[{"sketch": "VKA_SecCap"}, {"sketch": "VKA_Sec0"}],
               operation="new", body_name="Ventral_Keel_Aft"),
        SC.cmd("solid.loft",
               sections=[{"sketch": "VKA_Sec0"}, {"sketch": "VKA_Sec1"}, {"sketch": "VKA_Sec2"}],
               operation="join", targets=["Ventral_Keel_Aft"]),
        SC.cmd("solid.loft",
               sections=[{"sketch": "VKA_Sec2"}, {"sketch": "VKA_Sec2b"}, {"sketch": "VKA_Sec3"}],
               operation="join", targets=["Ventral_Keel_Aft"]),
        SC.cmd("solid.loft", sections=[{"sketch": "VKA_Sec3"}, {"sketch": "VKA_Sec4"}],
               operation="join", targets=["Ventral_Keel_Aft"]),
        SC.cmd("solid.mirror", bodies=["Ventral_Keel_Aft"], plane="XZ", combine=True),

        # Carve EXACT 0.000mm flush V8.9 pure-axisymmetric lower hull saddle
        *_undrilled_tm_qs_cmds("VKA_Hull")[0],
        SC.cmd("solid.combine", target="Ventral_Keel_Aft", tools=["Tmp_VKA_Hull_TM", "Tmp_VKA_Hull_QS"], operation="cut", keep_tools=False),

        # Carve upper lap-joint relief at front face (X=-205.5..-194.5, Z=-120.5..-95 -> leaves 11.0mm x 8.0mm lower tongue!)
        SC.cmd("sketch.create", plane="XZ", name="VKA_LapCut_Sk"),
        *SC.rounded_polygon_cmds([(-205.5, 95.0), (-193.5, 95.0), (-193.5, 120.5), (-205.5, 120.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="VKA_LapCut_Sk", distance="60.0 mm", direction="symmetric", operation="cut", targets=["Ventral_Keel_Aft"]),

        # Bay 1 Single-Layer Flush Ballast Pocket (X = -268.3 .. -209.7, Y = ±21.2, Z = -128.5 .. -116.2)
        SC.offset_plane("XY", "-129.0 mm", name="Pl_VKA_Pkt"),
        SC.cmd("sketch.create", plane="Pl_VKA_Pkt", name="VKA_Bay1_Sk"),
        *SC.rounded_polygon_cmds(_beveled_rect(-268.3, -209.7, -21.2, 21.2, 2.2), radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="VKA_Bay1_Sk", distance="12.8 mm", operation="cut", targets=["Ventral_Keel_Aft"]),

        # Bay 1 Central M4 Brass Insert Bore
        SC.cmd("solid.cylinder", diameter=5.6, height=7.0, base=[-239.0, 0.0, -116.5], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),

        # 2x Aft Hull-Anchor Axial-Slotted M4 Clearance Holes + Slotted Counterbores (@ X=-294, Y=±8.2, seat Z=-113.5!)
        *[
            cmd
            for sy in (+8.2, -8.2)
            for cmd in (
                SC.cmd("solid.cylinder", diameter=4.8, height=34.0, base=[-294.45, sy, -125.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),
                SC.cmd("solid.cylinder", diameter=4.8, height=34.0, base=[-293.55, sy, -125.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),
                SC.cmd("solid.box", length=0.90, width=4.8, height=34.0, center=[-294.0, sy, -108.0], operation="cut", targets=["Ventral_Keel_Aft"]),
                SC.cmd("solid.cylinder", diameter=9.6, height=16.5, base=[-294.45, sy, -130.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),
                SC.cmd("solid.cylinder", diameter=9.6, height=16.5, base=[-293.55, sy, -130.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),
                SC.cmd("solid.box", length=0.90, width=9.6, height=16.5, center=[-294.0, sy, -121.75], operation="cut", targets=["Ventral_Keel_Aft"]),
            )
        ],

        # Center Lap-Splice Vertical M4 Clearance Hole + Flush Counterbore (@ X=-200.0, Y=0.0, seat Z=-124.3!)
        SC.cmd("solid.cylinder", diameter=4.9, height=10.0, base=[-200.0, 0.0, -129.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),
        SC.cmd("solid.cylinder", diameter=7.8, height=4.7,  base=[-200.0, 0.0, -129.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Aft"]),
        SC.assign_appearance(color=C_KEEL_ASA, bodies=["Ventral_Keel_Aft"]),
    ])

    # =========================================================================
    # 2. V9.1 SMOOTH G2 DOLPHIN-PROW CONFORMAL VENTRAL KEEL FORE (`Ventral_Keel_Fore`, X = -205.3 .. +26.0 mm = 231.3 mm <= 256 mm!)
    #    - Eliminates C0 sharp kink at X=-65 via continuous multi-section G2 spline loft (-68 -> -56 -> -36 -> -10 -> +14 -> +26)!
    #    - Eliminates blunt vertical brick prow at X=+16 -> sleek tapered rounded bullnose prow (+26, 4.0mm below hull + R=2.5mm nose fillet)!
    # =========================================================================
    cmds.append(SC.new_component("Ventral_Keel_Fore_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-205.3 mm", name="Pl_VKF_0"),
        SC.offset_plane("YZ",  "-68.0 mm", name="Pl_VKF_1"),
        SC.offset_plane("YZ",  "-56.0 mm", name="Pl_VKF_1b"),
        SC.offset_plane("YZ",  "-36.0 mm", name="Pl_VKF_2"),
        SC.offset_plane("YZ",  "-10.0 mm", name="Pl_VKF_3"),
        SC.offset_plane("YZ",  "+14.0 mm", name="Pl_VKF_4"),
        SC.offset_plane("YZ",  "+24.0 mm", name="Pl_VKF_5"),
        SC.offset_plane("YZ",  "+28.0 mm", name="Pl_VKF_6"),

        *_keel_half_sec("Pl_VKF_0",  "VKF_Sec0",  21.2, 26.6,  -95.0, -128.5, 3.0),
        *_keel_half_sec("Pl_VKF_1",  "VKF_Sec1",  21.2, 26.6,  -85.0, -128.5, 3.0),
        *_keel_half_sec("Pl_VKF_1b", "VKF_Sec1b", 20.8, 25.0,  -82.5, -127.0, 3.2),
        *_keel_half_sec("Pl_VKF_2",  "VKF_Sec2",  19.2, 19.5,  -77.0, -115.0, 3.5),
        *_keel_half_sec("Pl_VKF_3",  "VKF_Sec3",  14.2, 12.5,  -69.0,  -94.0, 3.0),
        *_keel_half_sec("Pl_VKF_4",  "VKF_Sec4",   8.8,  7.2,  -60.0,  -75.0, 2.5),
        *_keel_half_sec("Pl_VKF_5",  "VKF_Sec5",   6.2,  4.8,  -56.0,  -68.2, 2.2),
        *_keel_half_sec("Pl_VKF_6",  "VKF_Sec6",   3.2,  2.2,  -55.0,  -64.5, 1.4),

        SC.cmd("solid.loft", sections=[{"sketch": "VKF_Sec0"}, {"sketch": "VKF_Sec1"}],
               operation="new", body_name="Ventral_Keel_Fore"),
        SC.cmd("solid.loft",
               sections=[{"sketch": "VKF_Sec1"}, {"sketch": "VKF_Sec1b"}, {"sketch": "VKF_Sec2"},
                         {"sketch": "VKF_Sec3"}, {"sketch": "VKF_Sec4"}, {"sketch": "VKF_Sec5"}],
               operation="join", targets=["Ventral_Keel_Fore"]),
        SC.cmd("solid.loft", sections=[{"sketch": "VKF_Sec5"}, {"sketch": "VKF_Sec6"}],
               operation="join", targets=["Ventral_Keel_Fore"]),
        SC.cmd("solid.mirror", bodies=["Ventral_Keel_Fore"], plane="XZ", combine=True),

        # Carve EXACT 0.000mm flush V8.9 pure-axisymmetric lower hull saddle
        *_undrilled_qs_fb_cmds("VKF_Hull")[0],
        SC.cmd("solid.combine", target="Ventral_Keel_Fore", tools=["Tmp_VKF_Hull_QS", "Tmp_VKF_Hull_FB"], operation="cut", keep_tools=False),

        # Carve matching lower lap-joint relief at aft face (X=-206.0..-194.3, Z=-129.0..-120.3)
        SC.cmd("sketch.create", plane="XZ", name="VKF_LapCut_Sk"),
        *SC.rounded_polygon_cmds([(-206.0, 120.3), (-194.3, 120.3), (-194.3, 129.0), (-206.0, 129.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="VKF_LapCut_Sk", distance="60.0 mm", direction="symmetric", operation="cut", targets=["Ventral_Keel_Fore"]),

        # Bay 2 (`X = -189.3..-130.7`, center -160) & Bay 3 (`X = -128.3..-69.7`, center -99) Single-Layer Flush Pockets!
        SC.offset_plane("XY", "-129.0 mm", name="Pl_VKF_Pkt"),
        SC.cmd("sketch.create", plane="Pl_VKF_Pkt", name="VKF_Bays_Sk"),
        *SC.rounded_polygon_cmds(_beveled_rect(-189.3, -130.7, -21.2, 21.2, 2.2), radii=0.0, start_line_idx=1),
        *SC.rounded_polygon_cmds(_beveled_rect(-128.3,  -69.7, -21.2, 21.2, 2.2), radii=0.0, start_line_idx=9),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="VKF_Bays_Sk", distance="12.8 mm", operation="cut", targets=["Ventral_Keel_Fore"]),

        # Bay 2 & Bay 3 Central M4 Brass Insert Bores
        SC.cmd("solid.cylinder", diameter=5.6, height=7.0, base=[-160.0, 0.0, -116.5], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),
        SC.cmd("solid.cylinder", diameter=5.6, height=7.0, base=[ -99.0, 0.0, -116.5], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),

        # Center Lap-Splice Direct-Thread M4 Pilot Hole (@ X=-200.0, Y=0.0)
        SC.cmd("solid.cylinder", diameter=3.8, height=11.0, base=[-200.0, 0.0, -120.6], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),

        # 2x Fore Hull-Anchor Axial-Slotted M4 Clearance Holes (@ X=-60, Y=±6.5, seat Z=-111.0!)
        *[
            cmd
            for sy in (+6.5, -6.5)
            for cmd in (
                SC.cmd("solid.cylinder", diameter=4.8, height=44.0, base=[-60.45, sy, -128.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),
                SC.cmd("solid.cylinder", diameter=4.8, height=44.0, base=[-59.55, sy, -128.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),
                SC.cmd("solid.box", length=0.90, width=4.8, height=44.0, center=[-60.0, sy, -106.0], operation="cut", targets=["Ventral_Keel_Fore"]),
                SC.cmd("solid.cylinder", diameter=9.6, height=18.0, base=[-60.45, sy, -129.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),
                SC.cmd("solid.cylinder", diameter=9.6, height=18.0, base=[-59.55, sy, -129.0], axis=[0, 0, 1], operation="cut", targets=["Ventral_Keel_Fore"]),
                SC.cmd("solid.box", length=0.90, width=9.6, height=18.0, center=[-60.0, sy, -120.0], operation="cut", targets=["Ventral_Keel_Fore"]),
            )
        ],
        SC.assign_appearance(color=C_KEEL_ASA, bodies=["Ventral_Keel_Fore"]),
    ])

    # =========================================================================
    # 3. 3x SINGLE-LAYER FLUSH BLUE ROBOTICS `BR-101039` 316 SS WEIGHTS (DEAD-FLUSH @ Z=-128.35!)
    # =========================================================================
    cmds.append(SC.new_component("Ref_Ballast_Weights_Comp", parent="root", activate=True, grounded=True))
    block_specs = [
        ("Ref_Ballast_Aft_1",    -239.0, -128.35, C_BALLAST_SS),
        ("Ref_Ballast_Mid_Bot",  -160.0, -128.35, C_BALLAST_SS),
        ("Ref_Ballast_Fore_Bot",  -99.0, -128.35, C_BALLAST_SS),
    ]
    ss_names = []
    for idx, (bnm, wx, wz_bot, col) in enumerate(block_specs, start=1):
        ss_names.append(bnm)
        pl_nm = f"Pl_BalW_{idx}"
        sk_nm = f"BalW_{idx}_Sk"
        cmds.extend([
            SC.offset_plane("XY", f"{wz_bot:.2f} mm", name=pl_nm),
            SC.cmd("sketch.create", plane=pl_nm, name=sk_nm),
            *SC.rounded_polygon_cmds([(wx - 29.0, -21.0), (wx + 29.0, -21.0), (wx + 29.0, 21.0), (wx - 29.0, 21.0)], radii=3.0),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=sk_nm, distance="12.0 mm", operation="new", body_name=bnm),
            SC.cmd("solid.cylinder", diameter=4.5, height=13.0, base=[wx, 0.0, wz_bot - 0.5], axis=[0, 0, 1], operation="cut", targets=[bnm]),
            SC.cmd("solid.cylinder", diameter=8.4, height=3.8,  base=[wx, 0.0, wz_bot - 0.5], axis=[0, 0, 1], operation="cut", targets=[bnm]),
        ])
    cmds.append(SC.assign_appearance(color=C_BALLAST_SS, bodies=ss_names))

    cmds.append(SC.activate_component("root"))
    cmds.append(SC.cmd("browser.toggle_reference"))

    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=240, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    build_part07_keel_ballast()
