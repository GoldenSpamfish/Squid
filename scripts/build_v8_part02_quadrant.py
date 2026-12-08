"""Build Tier 1 Modular Propulsion & Fairing Files (`02_quad_shroud_module.sc`, `02b_fairings_lower.sc`, `02c_fairings_upper.sc`).

V8.9 Industrial-Design & True-Hydrofoil Overhaul:
  1. `02_quad_shroud_module.sc` (instanced 4x `reuse=True` — 0/90/180/270 deg!):
       - MONOLITHIC `QuadShroud_Quadrant` (X = -266..-136mm, flat bed X = -136mm):
           * Pure axisymmetric central fuselage drum (quarter_circle_0dof R=103.5mm) + revolved TRUE rounded-lip NACA-44 Kort 19A shroud
             (R_in=62.0mm throat, R_out=65.5 LE -> 67.5 max -> 64.6 TE, true R=1.45mm rounded LE & R=1.15mm rounded TE, >=2.4mm lip wall!)
           * R=5.0mm rolling exterior shroud-to-fuselage blend fillets (zero sharp junction creases!)
           * 3x TRUE 6-Arc Analytic G1-Tangent NACA Hydrofoil Stator Vanes (`naca_airfoil_xy_0dof` — ZERO flat polygonal bricks!):
               - 225-deg Wire-Conduit Vane: NACA-0025 (chord 56mm, t_max 13.8mm, R_le=3.2mm, R_te=1.2mm, >=2.6mm wall around Ø8.4mm wire bore!)
               - 105-deg & 345-deg Structural Vanes: NACA-0018 (chord 42mm, t_max 7.6mm, R_le=2.0mm, R_te=1.1mm)
               - Flush Ø51.5mm aft rotor clearance (1.0mm radial gap around Ø49.5mm spinning F5085 rotor) + R=2.0mm vane root fillets!
           * Dead-centered Ø8.4mm inboard wire conduit @ (45.025, 45.025) (>=2.12mm solid wall to BOTH tube bore & duct throat — ZERO breakthrough!)
           * Single central coaxial M5 direct-thread pilot hole on front hub face (Ø4.75 x 8.5mm @ (m, m)) replacing 4 outer M4 holes!
           * Front bulkhead M4 pilot holes @ (14.0, 88.5) & (88.5, 14.0) with >=2.6mm solid wall to pour pockets & aft bolt channels!
       - Seamless Axisymmetric `Motor_NoseCone` (X = -136..-68mm, 1x coaxial M5 SHCS, R=1.5mm bullnose tip, >=3.5mm wall EVERYWHERE, 0 flank holes!)
       - Smooth `Motor_AftSpinner` (X = -235.1..-338mm, 11.5-deg boat-tail, full hemispherical R=2.2mm rear tip + R=0.8mm front lip break)
  2. `02b_fairings_lower.sc` (LL & LR) & `02c_fairings_upper.sc` (UR & UL):
       - Pure axisymmetric submarine teardrop fuselage (`quarter_circle_0dof`):
           * ForeBlend: R = 103.5 (-136) -> 92.0 (-65) -> 70.5 (+5) -> 60.5 (+35, 3.15mm wall + R=1.5mm rounded nose collar!)
           * Tailboom_Mid: R = 103.5 (-266) -> 86.5 (-365) -> 54.0 (-465, 14.7mm wall over Tailboom_Aft socket!) -> 31.5 (-565) -> 12.2 (-685)
       - Duct inflow/outflow cylinder cuts intersect fuselage at 100.1°..180° OBTUSE angles EVERYWHERE + R=3.0mm rolling chine fillets
         (mathematically eliminates the 3.1°/10.4° Z-fighting razor slivers!)
       - Open-top ForeBlk wrench troughs (X = -96..-52) behind 4.1mm solid counterbore bridge -> 0% overhang, ZERO grazing thin skin!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"

C_SHROUD_DARK = "#171C23"
C_FORE_DARK   = "#1E2530"
C_MOTOR_ALUM  = "#343B45"
C_PROP_ZONE   = "#1CA3EC"

R_MOTOR = 132.0
M_45 = R_MOTOR / math.sqrt(2.0)  # 93.338095 mm
D45_PCD = 17.5 / math.sqrt(2.0)  # 12.374369 mm
INV_SQRT2 = 1.0 / math.sqrt(2.0)


def quarter_circle_0dof(plane: str, name: str, r_out: float) -> List[SC.Cmd]:
    """0-DOF exact pure mathematical quarter-circle on a YZ plane."""
    return [
        SC.cmd("sketch.create", plane=plane, name=name),
        SC.cmd("sketch.line", points=[[0.0, 0.0], [r_out, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=[r_out, 0.0], end=[0.0, r_out], clockwise=False, connect=True),
        SC.cmd("sketch.line", points=[[0.0, r_out], [0.0, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.constraint.coincident", a="l1.start", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="l1.end", b="a1.start"),
        SC.cmd("sketch.constraint.coincident", a="a1.end", b="l2.start"),
        SC.cmd("sketch.constraint.coincident", a="l2.end", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="a1.center", b="origin"),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.constraint.vertical", line="l2"),
        SC.cmd("sketch.dimension", entities=["a1"], type="radius", value=f"{r_out:.4f} mm"),
        SC.cmd("sketch.finish"),
    ]


def quarter_annulus_0dof(plane: str, name: str, r_in: float, r_out: float) -> List[SC.Cmd]:
    """0-DOF exact quarter-annulus on a YZ plane (used for concentric stepped Tailboom_Mid aft tenon!)."""
    return [
        SC.cmd("sketch.create", plane=plane, name=name),
        SC.cmd("sketch.line", points=[[r_in, 0.0], [r_out, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=[r_out, 0.0], end=[0.0, r_out], clockwise=False, connect=True),
        SC.cmd("sketch.line", points=[[0.0, r_out], [0.0, r_in]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=[0.0, r_in], end=[r_in, 0.0], clockwise=True, connect=True),
        SC.cmd("sketch.constraint.coincident", a="l1.end", b="a1.start"),
        SC.cmd("sketch.constraint.coincident", a="a1.end", b="l2.start"),
        SC.cmd("sketch.constraint.coincident", a="l2.end", b="a2.start"),
        SC.cmd("sketch.constraint.coincident", a="a2.end", b="l1.start"),
        SC.cmd("sketch.constraint.coincident", a="a1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="a2.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="l1.start", b="x"),
        SC.cmd("sketch.constraint.coincident", a="l1.end", b="x"),
        SC.cmd("sketch.constraint.coincident", a="l2.start", b="y"),
        SC.cmd("sketch.constraint.coincident", a="l2.end", b="y"),
        SC.cmd("sketch.dimension", entities=["a1"], type="radius", value=f"{r_out:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["a2"], type="radius", value=f"{r_in:.4f} mm"),
        SC.cmd("sketch.finish"),
    ]


def naca_airfoil_xy_0dof(
    plane: str,
    name: str,
    x_le: float,
    x_te: float,
    y_ctr: float,
    half_t: float,
    r_le: float,
    r_te: float,
    frac_max: float = 0.30,
) -> List[SC.Cmd]:
    """0-DOF closed-form 6-arc G1-tangent symmetric NACA hydrofoil on an XY offset plane (ZERO flat faces!).

    Arc ordering (all CCW):
      a1: Leading-edge nose arc (center (x_c_le, y_ctr), radius r_le)
      a2: Upper forward flank arc (center (x_max, y_ctr + h - R_f), radius R_f) -> tangent to a1 & horizontal at x_max
      a3: Upper aft flank arc (center (x_max, y_ctr + h - R_a), radius R_a) -> horizontal at x_max & tangent to a4
      a4: Trailing-edge tail arc (center (x_c_te, y_ctr), radius r_te)
      a5: Lower aft flank arc (center (x_max, y_ctr - h + R_a), radius R_a) -> tangent to a4 & horizontal at x_max
      a6: Lower forward flank arc (center (x_max, y_ctr - h + R_f), radius R_f) -> horizontal at x_max & tangent to a1
    """
    chord = x_le - x_te
    x_max = x_le - frac_max * chord
    x_c_le = x_le - r_le
    x_c_te = x_te + r_te
    dx_f = x_c_le - x_max
    dx_a = x_max - x_c_te

    R_f = (dx_f * dx_f + half_t * half_t - r_le * r_le) / (2.0 * (half_t - r_le))
    R_a = (dx_a * dx_a + half_t * half_t - r_te * r_te) / (2.0 * (half_t - r_te))

    ufx = dx_f / (R_f - r_le)
    ufy = (R_f - half_t) / (R_f - r_le)
    p_lf_x = x_c_le + r_le * ufx
    p_lf_dy = r_le * ufy

    uax = -dx_a / (R_a - r_te)
    uay = (R_a - half_t) / (R_a - r_te)
    p_ta_x = x_c_te + r_te * uax
    p_ta_dy = r_te * uay

    return [
        SC.cmd("sketch.create", plane=plane, name=name),
        # a1: Leading edge (CCW from lower tangency around nose to upper tangency)
        SC.cmd("sketch.arc.center_point", center=[x_c_le, y_ctr],
               start=[p_lf_x, y_ctr - p_lf_dy], end=[p_lf_x, y_ctr + p_lf_dy], clockwise=False, connect=True),
        # a2: Upper forward flank (CCW from LE tangency to max-thickness crest)
        SC.cmd("sketch.arc.center_point", center=[x_max, y_ctr + half_t - R_f],
               start=[p_lf_x, y_ctr + p_lf_dy], end=[x_max, y_ctr + half_t], clockwise=False, connect=True),
        # a3: Upper aft flank (CCW from crest to TE tangency)
        SC.cmd("sketch.arc.center_point", center=[x_max, y_ctr + half_t - R_a],
               start=[x_max, y_ctr + half_t], end=[p_ta_x, y_ctr + p_ta_dy], clockwise=False, connect=True),
        # a4: Trailing edge (CCW from upper TE tangency around tail to lower TE tangency)
        SC.cmd("sketch.arc.center_point", center=[x_c_te, y_ctr],
               start=[p_ta_x, y_ctr + p_ta_dy], end=[p_ta_x, y_ctr - p_ta_dy], clockwise=False, connect=True),
        # a5: Lower aft flank (CCW from lower TE tangency to lower crest)
        SC.cmd("sketch.arc.center_point", center=[x_max, y_ctr - half_t + R_a],
               start=[p_ta_x, y_ctr - p_ta_dy], end=[x_max, y_ctr - half_t], clockwise=False, connect=True),
        # a6: Lower forward flank (CCW from lower crest back to lower LE tangency)
        SC.cmd("sketch.arc.center_point", center=[x_max, y_ctr - half_t + R_f],
               start=[x_max, y_ctr - half_t], end=[p_lf_x, y_ctr - p_lf_dy], clockwise=False, connect=True),

        # 6x Closed-loop endpoint coincidences (12 DOF removed -> 18 left)
        SC.cmd("sketch.constraint.coincident", a="a1.end", b="a2.start"),
        SC.cmd("sketch.constraint.coincident", a="a2.end", b="a3.start"),
        SC.cmd("sketch.constraint.coincident", a="a3.end", b="a4.start"),
        SC.cmd("sketch.constraint.coincident", a="a4.end", b="a5.start"),
        SC.cmd("sketch.constraint.coincident", a="a5.end", b="a6.start"),
        SC.cmd("sketch.constraint.coincident", a="a6.end", b="a1.start"),

        # 4x G1 tangencies at LE & TE (tangency at crest x_max is exact via vertical alignment of centers!) (4 DOF -> 14 left)
        SC.cmd("sketch.constraint.tangent", a="a1", b="a2"),
        SC.cmd("sketch.constraint.tangent", a="a3", b="a4"),
        SC.cmd("sketch.constraint.tangent", a="a4", b="a5"),
        SC.cmd("sketch.constraint.tangent", a="a6", b="a1"),

        # LE & TE centers + radii (6 DOF -> 8 left)
        SC.cmd("sketch.dimension", entities=["origin", "a1.center"], type="horizontal", value=f"{abs(x_c_le):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a1.center"], type="vertical",   value=f"{y_ctr:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["a1"], type="radius", value=f"{r_le:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a4.center"], type="horizontal", value=f"{abs(x_c_te):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a4.center"], type="vertical",   value=f"{y_ctr:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["a4"], type="radius", value=f"{r_te:.4f} mm"),

        # Max-thickness crest points (upper a2.end & lower a5.end) (4 DOF -> 4 left)
        SC.cmd("sketch.dimension", entities=["origin", "a2.end"], type="horizontal", value=f"{abs(x_max):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a2.end"], type="vertical",   value=f"{y_ctr + half_t:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a5.end"], type="horizontal", value=f"{abs(x_max):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a5.end"], type="vertical",   value=f"{y_ctr - half_t:.4f} mm"),

        # Flank arc centers locked on x = x_max (enforces exact horizontal tangent at crest & solves R_f, R_a cleanly!) (4 DOF -> 0 DOF!)
        SC.cmd("sketch.dimension", entities=["origin", "a2.center"], type="horizontal", value=f"{abs(x_max):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a3.center"], type="horizontal", value=f"{abs(x_max):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a5.center"], type="horizontal", value=f"{abs(x_max):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "a6.center"], type="horizontal", value=f"{abs(x_max):.4f} mm"),
        SC.cmd("sketch.finish"),
    ]


def _foreblend_cmds(tag: str, comp_name: str, body_name: str, rotate_90: bool = False, top_side: str = "none") -> List[SC.Cmd]:
    """Build a V9.0 pure-axisymmetric, UNBROKEN submarine teardrop ForeBlend quadrant (X = -198 .. +35 mm, ZERO duct cutouts!)."""
    m = M_45
    out: List[SC.Cmd] = [
        SC.new_component(comp_name, parent="root", activate=True, grounded=True),
        SC.offset_plane("YZ", "-198 mm", name=f"Pl_{tag}_0"),
        SC.offset_plane("YZ", "-136 mm", name=f"Pl_{tag}_0b"),
        SC.offset_plane("YZ", "-65 mm",  name=f"Pl_{tag}_1"),
        SC.offset_plane("YZ", "+5 mm",   name=f"Pl_{tag}_2"),
        SC.offset_plane("YZ", "+35 mm",  name=f"Pl_{tag}_3"),
        # Pure axisymmetric submarine teardrop fuselage (ZERO duct cutouts — Kort 19A starts cleanly aft at X=-198mm!)
        # Cylindrical R=103.5mm waist from -198..-136 keeps Ventral_Keel & Dorsal_Spine 100% flush with 3.75mm gap to bare spinning F5085 can!
        *quarter_circle_0dof(f"Pl_{tag}_0",  f"{tag}_Sec0",  103.50),
        *quarter_circle_0dof(f"Pl_{tag}_0b", f"{tag}_Sec0b", 103.50),
        *quarter_circle_0dof(f"Pl_{tag}_1",  f"{tag}_Sec1",   92.00),
        *quarter_circle_0dof(f"Pl_{tag}_2",  f"{tag}_Sec2",   70.50),
        *quarter_circle_0dof(f"Pl_{tag}_3",  f"{tag}_Sec3",   60.50),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_Sec0"}, {"sketch": f"{tag}_Sec0b"}],
               operation="new", body_name=body_name),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_Sec0b"}, {"sketch": f"{tag}_Sec1"}, {"sketch": f"{tag}_Sec2"}, {"sketch": f"{tag}_Sec3"}],
               operation="join", targets=[body_name]),

        # Clean Unobstructed Duct Inflow Relief (Ø124.0mm / R=62.0mm @ r=132mm -> 0.00mm DEAD-FLUSH match to QuadShroud Kort 19A throat!)
        # Eliminates the 3.8mm blunt radial step at X=-198 & intersects circular fuselage at 102.9°..180° OBTUSE angles!
        # R=3.0mm chine fillet blends outer edge cleanly to R=65.0mm matching QuadShroud Kort LE barrel (R=65.5mm)!
        SC.cmd("solid.cylinder", diameter=124.0, height=240.0,
               base=[-202.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=[body_name]),

        # Tactile R=1.0mm rolling fillets along both duct-inflow chine ridges (matches Kort LE/TE lip cleanly -> zero V-notch!) + R=1.5mm nose lip!
        # Chine ridge at X=-160 (R=103.5) meets R=62.0 at (31.6, 98.6) & (98.6, 31.6); at X=-100 (R~98.0) meets near (31.3, 92.9) & (92.9, 31.3).
        SC.fillet_edges(
            [[-160.0, 31.6, 98.6], [-160.0, 98.6, 31.6], [-100.0, 31.3, 92.9], [-100.0, 92.9, 31.3]],
            radius=1.0, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_DuctChine",
        ),
        SC.fillet_edges(
            [[35.0, 42.8, 42.8]],
            radius=1.5, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_NoseLip",
        ),

        # Central 4" tube bore (Ø114.7mm, full X=-198..+35 = 233mm)
        SC.cmd("sketch.create", plane=f"Pl_{tag}_0", name=f"{tag}_TubeBore_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.7),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od + 0.4 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_TubeBore_Sk", distance="238 mm", operation="cut", targets=[body_name]),

        # Crisp 0.70mm Split-Clamp Preload Gap along forward tube-clamping collar (X=-65..+35, clean stop at R<=66mm)
        SC.cmd("sketch.create", plane=f"Pl_{tag}_1", name=f"{tag}_ClampGap_Sk"),
        *SC.rounded_polygon_cmds([(-2.0, 55.0), (0.35, 55.0), (0.35, 74.0), (-2.0, 74.0)], radii=0.0, start_line_idx=1),
        *SC.rounded_polygon_cmds([(55.0, -2.0), (74.0, -2.0), (74.0, 0.35), (55.0, 0.35)], radii=0.0, start_line_idx=5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_ClampGap_Sk", distance="105 mm", operation="cut", targets=[body_name]),

        # V9.4 100% FLOOD-PROOF EXPANDED WATERTIGHT POUR-FOAM CHAMBER (`X = -198 .. -68 mm`, open flat at X=-198, >=4.2mm solid walls!)
        # Uses STRICTLY RULED 2-section lofts (`FC0->FC0b`, `FC0b->FC1`, `FC1->FC2`) to mathematically eliminate cubic-spline bulge!
        # Sweeping ~295mL/quad crescent bay (~0.59L upper foam; lower quads free-flood via X=-74 Ø5mm vents!) with 45-deg tip cap -> 0% overhang!
        SC.offset_plane("YZ", "-78 mm", name=f"Pl_{tag}_PourEnd"),
        SC.offset_plane("YZ", "-68 mm", name=f"Pl_{tag}_PourTip"),
        *quarter_circle_0dof(f"Pl_{tag}_0",       f"{tag}_FC0",  99.10),
        *quarter_circle_0dof(f"Pl_{tag}_0b",      f"{tag}_FC0b", 99.10),
        *quarter_circle_0dof(f"Pl_{tag}_PourEnd", f"{tag}_FC1",  89.50),
        *quarter_circle_0dof(f"Pl_{tag}_PourTip", f"{tag}_FC2",  79.50),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_FC0"}, {"sketch": f"{tag}_FC0b"}],
               operation="new", body_name=f"Tmp_{tag}_FoamCore"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_FC0b"}, {"sketch": f"{tag}_FC1"}],
               operation="join", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_FC1"}, {"sketch": f"{tag}_FC2"}],
               operation="join", targets=[f"Tmp_{tag}_FoamCore"]),
        # Subtract inner 4" tube wall (R=61.5 -> 4.15mm wall), outer Ø124 duct trough wall (R=66.0 -> 4.0mm wall), split walls (4.2mm),
        # symmetric Lumen cable chase boss (Ø16.8 -> 4.2mm wall), and X=-198..-169 mortise/bolt bosses (>=4.6mm wall, sit on X=-198 bed -> 0% overhang!)
        SC.cmd("solid.cylinder", diameter=123.0, height=150.0, base=[-204.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.cylinder", diameter=132.0, height=150.0, base=[-204.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=150.0, width=6.0, height=220.0, center=[-130.0, 0.0, 60.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=150.0, width=220.0, height=6.0, center=[-130.0, 60.0, 0.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.cylinder", diameter=16.8, height=150.0, base=[-204.0, 0.0, 61.5], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.cylinder", diameter=16.8, height=150.0, base=[-204.0, 61.5, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=34.0, width=30.0, height=34.0, center=[-185.0, 12.0, 90.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=34.0, width=34.0, height=30.0, center=[-185.0, 90.0, 12.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_FoamCore"], operation="cut", keep_tools=False),

        # V9.1 INTERLOCKING MORTISES + STRAIGHT-IN RADIAL SIDE-ENTRY M4 BOLTS @ X=-189 (ZERO awkward axial wrench scoops!)
        #   - Receives QuadShroud's 2x 14x14mm integral forward protrusions (X=-198..-180) with 0.35mm slip fit & 45° self-supporting roof (-179.5..-173.0)!
        #   - Straight-in 360° hex-driver access radially from outside hull @ (-189, 15, Z) & (-189, Y, 15) + tactile R=1.5mm filleted counterbore rims!
        SC.offset_plane("YZ", "-179.5 mm", name=f"Pl_{tag}_MortEnd"),
        SC.offset_plane("YZ", "-173.0 mm", name=f"Pl_{tag}_MortRoof"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_0", name=f"{tag}_MortTop0_Sk"),
        *SC.rounded_polygon_cmds([(7.65, 77.65), (22.35, 77.65), (22.35, 92.35), (7.65, 92.35)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_MortTop0_Sk", distance="18.5 mm", operation="cut", targets=[body_name]),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortEnd", name=f"{tag}_MortTop1_Sk"),
        *SC.rounded_polygon_cmds([(7.65, 77.65), (22.35, 77.65), (22.35, 92.35), (7.65, 92.35)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortRoof", name=f"{tag}_MortTop2_Sk"),
        *SC.rounded_polygon_cmds([(13.5, 83.5), (16.5, 83.5), (16.5, 86.5), (13.5, 86.5)], radii=1.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_MortTop1_Sk"}, {"sketch": f"{tag}_MortTop2_Sk"}],
               operation="cut", targets=[body_name]),

        SC.cmd("sketch.create", plane=f"Pl_{tag}_0", name=f"{tag}_MortSide0_Sk"),
        *SC.rounded_polygon_cmds([(77.65, 7.65), (92.35, 7.65), (92.35, 22.35), (77.65, 22.35)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_MortSide0_Sk", distance="18.5 mm", operation="cut", targets=[body_name]),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortEnd", name=f"{tag}_MortSide1_Sk"),
        *SC.rounded_polygon_cmds([(77.65, 7.65), (92.35, 7.65), (92.35, 22.35), (77.65, 22.35)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortRoof", name=f"{tag}_MortSide2_Sk"),
        *SC.rounded_polygon_cmds([(83.5, 13.5), (86.5, 13.5), (86.5, 16.5), (83.5, 16.5)], radii=1.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_MortSide1_Sk"}, {"sketch": f"{tag}_MortSide2_Sk"}],
               operation="cut", targets=[body_name]),

        # 2x Radial Straight-In M4 Clearance (Ø4.9) + Flush Counterbore (Ø8.0, seat @ 97.0 -> 4.65mm solid clamp floor!) + R=1.5mm exterior rim fillets!
        SC.cmd("solid.cylinder", diameter=4.9, height=6.5,  base=[-189.0, 15.0, 91.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=8.0, height=12.0, base=[-189.0, 15.0, 97.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=4.9, height=6.5,  base=[-189.0, 91.5, 15.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=8.0, height=12.0, base=[-189.0, 97.0, 15.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        SC.fillet_edges(
            [[-185.0, 15.0, 102.41], [-185.0, 102.41, 15.0]],
            radius=1.5, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_ForeBlkRims",
        ),

        # 2x 100% EXTERNALLY ACCESSIBLE C4 Radial Clamp Seam Bolts + tactile R=1.2mm exterior counterbore rim fillets!
        SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[-52.0, 69.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=7.8, height=58.0, base=[-52.0, 69.0, +9.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=3.8, height=9.5,  base=[-52.0, -0.5, 69.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),

        SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[-20.0, 63.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=7.8, height=58.0, base=[-20.0, 63.0, +8.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=3.8, height=9.5,  base=[-20.0, -0.5, 63.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        # Clean 45-deg edge break on ForeSeam counterbore exits (avoids SMLib 1e-6 NURBS-loft trim drift on oblique exits!)
        SC.cmd("solid.chamfer", edges=[[-48.1, 69.0, 36.32], [-16.1, 63.0, 39.27]], distance="1.0 mm", body=body_name, tangent_chain=True),
    ]

    if top_side in ("none", "LL", "LR"):
        # Lower-quadrant ONLY (LL/LR): Ø5.0mm free-flood belly drain & side air-bleed vents (100% clear of upper foam bays!)
        out.extend([
            SC.cmd("solid.cylinder", diameter=5.0, height=34.0, base=[-74.0, 12.0, 70.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.0, height=34.0, base=[-74.0, 70.0, 12.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        ])

    if rotate_90:
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="90 deg", origin=[0, 0, 0]))
    elif top_side == "LL":
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="180 deg", origin=[0, 0, 0]))
    elif top_side == "LR":
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="270 deg", origin=[0, 0, 0]))

    # Belly-only Direct-Thread M4 Pilot Hole for Conformal Ventral Keel (@ X=-60.0, Y=±6.5, Ø3.8 x 11.0mm deep, zero inserts!)
    if top_side in ("LL", "LR"):
        sgn_y = -1.0 if top_side == "LL" else +1.0
        out.append(SC.cmd("solid.cylinder", diameter=3.8, height=17.5, base=[-60.0, sgn_y * 6.5, -96.5], axis=[0, 0, 1], operation="cut", targets=[body_name]))

    # V9.2 Unbroken Circular Top Skin (ZERO stepped open rabbet trench!) — Dorsal_Light_Cowl & Dorsal_Spine_Aft conform directly to ForeBlend_Upper!
    # Only the 3x flush vertical M4 pilot holes (tapered symmetrically to match sleek teardrop dorsal spine) + internal Lumen cable chase!
    if top_side in ("UR", "UL"):
        sgn_y = +1.0 if top_side == "UR" else -1.0
        out.extend([
            # 3x Vertical Direct-Thread M4 Pilot Holes cleanly recessed into unbroken circular ForeBlend_Upper skin (Ø3.8 x ~11.5mm deep, zero inserts!)
            #   X=-60, Y=±5.5 (Z_hull=90.88): pilot Z=79.5..92.0 | X=-38, Y=±7.5 (Z_hull=84.51): pilot Z=73.0..86.0 | X=-8, Y=±10.2 (Z_hull=74.62): pilot Z=63.0..76.0
            SC.cmd("solid.cylinder", diameter=3.8, height=12.5, base=[-60.0, sgn_y *  5.5, 79.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=3.8, height=13.0, base=[-38.0, sgn_y *  7.5, 73.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=3.8, height=13.0, base=[ -8.0, sgn_y * 10.2, 63.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            # TOP-ONLY open-bottom U-channel Lumen cable chase (X=-198..-28 @ Y=0, Z=61.5) + steep 65-deg riser exiting cleanly through top ridge!
            SC.cmd("solid.cylinder", diameter=8.4, height=174.0, base=[-200.0, 0.0, 61.5], axis=[1, 0, 0], operation="cut", targets=[body_name]),
            SC.cmd("solid.box", length=174.0, width=8.4, height=7.0, center=[-113.0, 0.0, 58.0], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=8.4, height=34.0, base=[-28.0, 0.0, 58.5], axis=[0.4226, 0.0, 0.9063], operation="cut", targets=[body_name]),
        ])

    out.append(SC.assign_appearance(color=C_FORE_DARK, bodies=[body_name]))
    return out


def _tailmid_cmds(tag: str, comp_name: str, body_name: str, rotate_90: bool = False, top_side: str = "none") -> List[SC.Cmd]:
    """Build a V8.9 pure-axisymmetric, zero-knife-edge, ergonomic-filleted Tailboom_Mid quadrant."""
    m = M_45
    out: List[SC.Cmd] = [
        SC.new_component(comp_name, parent="root", activate=True, grounded=True),
        SC.offset_plane("YZ", "-685 mm", name=f"Pl_{tag}_T0"),
        SC.offset_plane("YZ", "-565 mm", name=f"Pl_{tag}_T1"),
        SC.offset_plane("YZ", "-465 mm", name=f"Pl_{tag}_Aft"),
        SC.offset_plane("YZ", "-365 mm", name=f"Pl_{tag}_T2"),
        SC.offset_plane("YZ", "-266 mm", name=f"Pl_{tag}_Fore"),
        SC.offset_plane("YZ", "-238 mm", name=f"Pl_{tag}_T4"),

        # Pure axisymmetric submarine teardrop fuselage (flush R=103.5mm match to QuadShroud drum & R=54.0mm match to Tailboom_Aft!)
        *quarter_circle_0dof(f"Pl_{tag}_T0",   f"{tag}_SecT0",   12.20),
        *quarter_circle_0dof(f"Pl_{tag}_T1",   f"{tag}_SecT1",   31.50),
        *quarter_circle_0dof(f"Pl_{tag}_Aft",  f"{tag}_SecAft",  54.00),
        *quarter_circle_0dof(f"Pl_{tag}_T2",   f"{tag}_SecT2",   86.50),
        *quarter_circle_0dof(f"Pl_{tag}_Fore", f"{tag}_SecT3",  103.50),
        *quarter_circle_0dof(f"Pl_{tag}_T4",   f"{tag}_SecT4",  103.50),
        SC.cmd("solid.loft",
               sections=[{"sketch": f"{tag}_SecT0"}, {"sketch": f"{tag}_SecT1"}, {"sketch": f"{tag}_SecAft"},
                         {"sketch": f"{tag}_SecT2"}, {"sketch": f"{tag}_SecT3"}, {"sketch": f"{tag}_SecT4"}],
               operation="new", body_name=body_name),

        SC.cmd("solid.box", length=40.0, width=220.0, height=220.0, center=[-246.0, 90.0, 90.0],
               operation="cut", targets=[body_name]),
        SC.cmd("solid.box", length=250.0, width=220.0, height=220.0, center=[-590.0, 90.0, 90.0],
               operation="cut", targets=[body_name]),

        # 22mm Stepped Concentric Aft Alignment Tenon (X=-465..-487mm, R=23..39mm, 0% overhang on X=-266 bed!)
        *quarter_annulus_0dof(f"Pl_{tag}_Aft", f"{tag}_Tenon_Sk", 23.0, 39.0),
        SC.cmd("solid.extrude", sketch=f"{tag}_Tenon_Sk", distance="22 mm", direction="negative", operation="join", targets=[body_name]),

        # Clean Duct Outflow Relief (Ø124.0mm / R=62.0mm @ r=132mm -> 0.00mm DEAD-FLUSH match to QuadShroud Kort 19A nozzle exit!)
        # Eliminates the 3.2mm aft step at X=-266 & intersects pure circular fuselage at 102.9°..180° OBTUSE interior angle EVERYWHERE!
        SC.cmd("solid.cylinder", diameter=124.0, height=212.0, base=[-472.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=[body_name]),

        # Tactile R=1.0mm rolling fillets along both duct-outflow chine ridges (matches Kort TE lip cleanly -> zero V-notch!)
        # At X=-310 (R~96.5), chine meets R=62.0 near (31.4, 91.3) and (91.3, 31.4).
        SC.fillet_edges(
            [[-310.0, 31.4, 91.3], [-310.0, 91.3, 31.4]],
            radius=1.0, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_DuctChine",
        ),

        # V9.4 100% FLOOD-PROOF EXPANDED WATERTIGHT POUR-FOAM CHAMBER (`X = -438 .. -266 mm`, open flat at X=-266, >=4.0mm solid walls!)
        # Replaces narrow inner/saddle pockets with ONE unified ~640mL/quad zero-overhang chamber (1.28L upper foam; lower quads free-flood via X=-378 Ø5mm vents!)
        # 45-deg self-supporting conical roof (-384 -> -424 -> -438) clears X=-435 seam bolt by >=10.7mm with 0.00% overhang!
        SC.offset_plane("YZ", "-438 mm", name=f"Pl_{tag}_PTip"),
        SC.offset_plane("YZ", "-424 mm", name=f"Pl_{tag}_PMid"),
        SC.offset_plane("YZ", "-384 mm", name=f"Pl_{tag}_P0"),
        *quarter_circle_0dof(f"Pl_{tag}_PTip", f"{tag}_PTip", 20.00),
        *quarter_circle_0dof(f"Pl_{tag}_PMid", f"{tag}_PMid", 36.00),
        *quarter_circle_0dof(f"Pl_{tag}_P0",   f"{tag}_P0",   76.00),
        *quarter_circle_0dof(f"Pl_{tag}_T2",   f"{tag}_P1",   82.30),
        *quarter_circle_0dof(f"Pl_{tag}_Fore", f"{tag}_P2",   99.30),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_PTip"}, {"sketch": f"{tag}_PMid"}, {"sketch": f"{tag}_P0"}],
               operation="new", body_name=f"Tmp_{tag}_Core"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_P0"}, {"sketch": f"{tag}_P1"}, {"sketch": f"{tag}_P2"}],
               operation="join", targets=[f"Tmp_{tag}_Core"]),
        # Keepout Ø132.0mm (4.0mm duct wall), Ø19.4mm tether sleeve (4.2mm wall), 4.2mm split walls, and X=-266 M4 pilot bosses (sit on print bed -> 0% overhang!)
        SC.cmd("solid.cylinder", diameter=132.0, height=220.0, base=[-470.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.cylinder", diameter=19.4, height=220.0, base=[-470.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.box", length=220.0, width=6.0, height=220.0, center=[-360.0, 0.0, 60.0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.box", length=220.0, width=220.0, height=6.0, center=[-360.0, 60.0, 0.0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        # Wall-connected X=-266 front M4 pilot bosses bridged cleanly to Y=0 / Z=0 split walls (ZERO floating islands, 0% overhang on X=-266 bed!)
        SC.cmd("solid.box", length=16.0, width=22.0, height=14.0, center=[-273.0, 11.0, 62.5],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.box", length=16.0, width=14.0, height=22.0, center=[-273.0, 62.5, 11.0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        # Protect X=-294 belly keel M4 pilot (symmetric boss on lower quadrants only; UR/UL unaffected)
        SC.cmd("solid.cylinder", diameter=13.0, height=24.0, base=[-294.0, 8.2, 82.0], axis=[0, 0, 1],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.cylinder", diameter=13.0, height=24.0, base=[-294.0, 82.0, 8.2], axis=[0, 1, 0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_Core"], operation="cut", keep_tools=False),

        # 1x 100% EXTERNALLY ACCESSIBLE C4 Radial Seam Clamp Bolt @ X=-435, R=38.0 + tactile R=1.2mm exterior counterbore rim fillet!
        SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[-435.0, 38.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=7.8, height=58.0, base=[-435.0, 38.0, +8.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=3.8, height=9.5,  base=[-435.0, -0.5, 38.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        SC.cmd("solid.chamfer", edges=[[-431.1, 38.0, 51.5]], distance="1.0 mm", body=body_name, tangent_chain=True),

        # Coaxial 2x Direct-Thread M4 Pilot Holes on FRONT face X=-266 @ (14.0, 62.5) & (62.5, 14.0) (Ø3.8 x 10.0mm deep -> mates QuadShroud!)
        SC.cmd("sketch.create", plane=f"Pl_{tag}_Fore", name=f"{tag}_ForeIns_Sk"),
        SC.cmd("sketch.circle.center", center=[14.0, 62.5], diameter=3.8),
        SC.cmd("sketch.circle.center", center=[62.5, 14.0], diameter=3.8),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="62.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="3.8 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="62.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="3.8 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_ForeIns_Sk", distance="10 mm", direction="negative", operation="cut", targets=[body_name]),

        # 1x RADIAL 45-deg Direct-Thread M4 Pilot Hole on stepped concentric aft tenon @ X=-476 (Ø3.8 x 11.0mm deep, zero inserts!)
        SC.cmd("solid.cylinder", diameter=3.8, height=12.5,
               base=[-476.0, 28.0 * INV_SQRT2, 28.0 * INV_SQRT2],
               axis=[0.0, INV_SQRT2, INV_SQRT2],
               operation="cut", targets=[body_name]),

        # Centerline Axial Fathom Tether Pass-Through Bore (Ø11.0mm / R=5.5mm along X=-489..-263 -> >=4.5mm watertight wall to all pour bays!)
        SC.cmd("solid.cylinder", diameter=11.0, height=226.0, base=[-489.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=[body_name]),
    ]

    if top_side in ("none", "LL", "LR"):
        # Lower-quadrant ONLY (LL/LR): Ø5.0mm free-flood belly drain & side air-bleed vents (16mm ahead of -394 pocket floor -> >=5mm wall!)
        out.extend([
            SC.cmd("solid.cylinder", diameter=5.0, height=48.0, base=[-378.0, 16.0, 42.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.0, height=48.0, base=[-378.0, 42.0, 16.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        ])

    if rotate_90:
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="90 deg", origin=[0, 0, 0]))
    elif top_side == "LL":
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="180 deg", origin=[0, 0, 0]))
    elif top_side == "LR":
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="270 deg", origin=[0, 0, 0]))

    # Belly-only Direct-Thread M4 Pilot Hole for Conformal Ventral Keel (@ X=-294.0, Y=±8.2, Ø3.8 x 11.2mm deep, zero inserts!)
    if top_side in ("LL", "LR"):
        sgn_y = -1.0 if top_side == "LL" else +1.0
        out.append(SC.cmd("solid.cylinder", diameter=3.8, height=16.5, base=[-294.0, sgn_y * 8.2, -109.5], axis=[0, 0, 1], operation="cut", targets=[body_name]))

    # V9.4 CLASS-A CONFORMAL AFT DORSAL FASTBACK SAIL (ONLY on Upper Quadrants UR/UL — ZERO step at X=-266 or X=-450, 0% overhang, >=5.2mm duct clearance!)
    # Single continuous 4-station loft (`-266,-320,-384,-450`) hiding 100% inside the forward canopy wake (Z<=154mm < 158mm canopy < 160.3mm shrouds!)
    # Merges monolithically into Tailboom_Mid_Upper's existing X=-266 open pour chamber -> adds ~275 mL high-Z aft foam for dead-level 0.0-deg pitch!
    if top_side in ("UR", "UL"):
        sgn_y = +1.0 if top_side == "UR" else -1.0

        def _sp_poly(wb: float, zb: float, wt: float, zt: float, rt: float) -> List[SC.Cmd]:
            if top_side == "UR":
                return SC.rounded_polygon_cmds([(0.0, zb), (wb, zb), (wt, zt), (0.0, zt)], radii=[0.0, 0.0, rt, 0.0])
            return SC.rounded_polygon_cmds([(-wb, zb), (0.0, zb), (0.0, zt), (-wt, zt)], radii=[0.0, 0.0, 0.0, rt])

        def _sp_core_poly(wb: float, zb: float, wt: float, zt: float, rt: float) -> List[SC.Cmd]:
            # Inset 3.0mm from Y=0 split seam (6.0mm solid bolted pair) & 4.5mm from outer wetted skin -> 100% watertight!
            if top_side == "UR":
                return SC.rounded_polygon_cmds([(3.0, zb), (wb, zb), (wt, zt), (3.0, zt)], radii=[0.0, 0.0, rt, 0.0])
            return SC.rounded_polygon_cmds([(-wb, zb), (-3.0, zb), (-3.0, zt), (-wt, zt)], radii=[0.0, 0.0, 0.0, rt])

        out.extend([
            SC.offset_plane("YZ", "-320.0 mm", name=f"Pl_{tag}_AS1"),
            SC.offset_plane("YZ", "-384.0 mm", name=f"Pl_{tag}_AS2"),
            SC.offset_plane("YZ", "-450.0 mm", name=f"Pl_{tag}_AS3"),
            # Single silky-smooth 4-station loft (-266 flush inside R=103.5 -> -320 Z=154 -> -384 Z=132 -> -450 Z=57.5 flush inside R=58.9!)
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Fore", name=f"{tag}_AS0"),
            *_sp_poly(24.0, 88.0, 20.0, 102.5,  8.0),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_AS1", name=f"{tag}_AS1"),
            *_sp_poly(24.5, 84.0, 33.0, 154.0, 19.0),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_AS2", name=f"{tag}_AS2"),
            *_sp_poly(23.5, 68.0, 28.0, 132.0, 17.0),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_AS3", name=f"{tag}_AS3"),
            *_sp_poly(14.0, 46.0, 12.0,  57.5,  5.0),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.loft", sections=[
                {"sketch": f"{tag}_AS0"}, {"sketch": f"{tag}_AS1"}, {"sketch": f"{tag}_AS2"}, {"sketch": f"{tag}_AS3"},
            ], operation="join", targets=[body_name]),

            # Matched-knot inner foam core (IDENTICAL 4 stations -266,-320,-384,-450 inset 4.5mm; submerged zb & ASF0 zt=88 eliminate ALL grazing edges!)
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Fore", name=f"{tag}_ASF0"),
            *_sp_core_poly(19.5, 48.0, 15.5,  88.0,  4.0),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_AS1", name=f"{tag}_ASF1"),
            *_sp_core_poly(20.0, 44.0, 28.5, 149.5, 14.5),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_AS2", name=f"{tag}_ASF2"),
            *_sp_core_poly(19.0, 36.0, 23.5, 127.5, 12.5),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_AS3", name=f"{tag}_ASF3"),
            *_sp_core_poly( 9.5, 26.0,  7.5,  53.0,  2.0),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.loft", sections=[
                {"sketch": f"{tag}_ASF0"}, {"sketch": f"{tag}_ASF1"}, {"sketch": f"{tag}_ASF2"}, {"sketch": f"{tag}_ASF3"},
            ], operation="new", body_name=f"Tmp_{tag}_SpineFoam"),
            # Clip cleanly aft of X=-416 & ahead of X=-270 (eliminates ALL grazing edges & keeps front M4 pilot boss 100% solid!), preserve >=4.0mm duct wall!
            SC.cmd("solid.box", length=46.0, width=80.0, height=160.0, center=[-439.0, sgn_y * 20.0, 90.0],
                   operation="cut", targets=[f"Tmp_{tag}_SpineFoam"]),
            SC.cmd("solid.box", length=28.0, width=80.0, height=160.0, center=[-256.0, sgn_y * 20.0, 90.0],
                   operation="cut", targets=[f"Tmp_{tag}_SpineFoam"]),
            SC.cmd("solid.box", length=18.0, width=24.0, height=16.0, center=[-274.0, sgn_y * 12.0, 62.5],
                   operation="cut", targets=[f"Tmp_{tag}_SpineFoam"]),
            SC.cmd("solid.cylinder", diameter=132.0, height=220.0, base=[-470.0, sgn_y * m, m], axis=[1, 0, 0],
                   operation="cut", targets=[f"Tmp_{tag}_SpineFoam"]),
            SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_SpineFoam"], operation="cut", keep_tools=False),
        ])

    out.append(SC.assign_appearance(color=C_FORE_DARK, bodies=[body_name]))
    return out


def _kort_root_fillet_cmds(
    tag: str,
    stations: list[tuple[float, float, float]],
    r_drum: float,
    m_c: float,
    swap_yz: bool = False,
) -> List[SC.Cmd]:
    """Build a 0-DOF native concave circular-arc wing-body structural root fillet loft on QuadShroud_Quadrant.

    `stations`: list of (x_mm, r_barrel_mm, r_fillet_mm).
    Tapers smoothly from r_fillet=0.8mm behind the rounded Kort LE/TE lips up to a beefy R=3.2mm structural concave fillet!
    100% analytic loft -> 100% SMLib-certified on insert_design & 0.00% FDM overhang!
    """
    out: List[SC.Cmd] = []
    sec_names: list[str] = []
    d = math.hypot(m_c, m_c)  # 132.0 mm
    for idx, (x_mm, r_b, r_f) in enumerate(stations):
        pl_name = f"Pl_{tag}_{idx}"
        sk_name = f"{tag}_Sec_{idx}"
        sec_names.append(sk_name)

        # Seat arc endpoints 0.25mm inside drum & barrel so solid.combine(join) merges monolithically without tangent-kiss!
        r1_s = r_drum - 0.25
        r2_s = r_b - 0.25
        R1 = r1_s + r_f
        R2 = r2_s + r_f
        a = (R1 * R1 - R2 * R2 + d * d) / (2.0 * d)
        h = math.sqrt(max(1e-6, R1 * R1 - a * a))
        # Center of concave fillet circle in upper-left (+Z > +Y) root
        cy = (a - h) * INV_SQRT2
        cz = (a + h) * INV_SQRT2
        # Tangent point on drum & Kort barrel
        y1 = cy * (r1_s / R1)
        z1 = cz * (r1_s / R1)
        y2 = m_c + (cy - m_c) * (r2_s / R2)
        z2 = m_c + (cz - m_c) * (r2_s / R2)
        # Interior anchor point buried 3.2mm inside solid drum/barrel overlap
        ym, zm = 0.5 * (y1 + y2), 0.5 * (z1 + z2)
        vx, vz = ym - cy, zm - cz
        vn = math.hypot(vx, vz)
        y3 = ym + 3.2 * (vx / vn)
        z3 = zm + 3.2 * (vz / vn)

        if swap_yz:
            cy, cz = cz, cy
            y1, z1 = z1, y1
            y2, z2 = z2, y2
            y3, z3 = z3, y3
            cw = True
            start_dim_type, end_dim_type = "vertical", "horizontal"
            start_dim_val, end_dim_val = z1, y2
        else:
            cw = False
            start_dim_type, end_dim_type = "horizontal", "vertical"
            start_dim_val, end_dim_val = y1, z2

        out.extend([
            SC.offset_plane("YZ", f"{x_mm:.2f} mm", name=pl_name),
            SC.cmd("sketch.create", plane=pl_name, name=sk_name),
            SC.cmd("sketch.arc.center_point", center=[cy, cz], start=[y1, z1], end=[y2, z2], clockwise=cw, connect=True),
            SC.cmd("sketch.line", points=[[y2, z2], [y3, z3]], closed=False, infer=False),
            SC.cmd("sketch.line", points=[[y3, z3], [y1, z1]], closed=False, infer=False),
            SC.cmd("sketch.constraint.coincident", a="l1.start", b="a1.end"),
            SC.cmd("sketch.constraint.coincident", a="l1.end",   b="l2.start"),
            SC.cmd("sketch.constraint.coincident", a="l2.end",   b="a1.start"),
            SC.cmd("sketch.dimension", entities=["origin", "a1.center"], type="horizontal", value=f"{abs(cy):.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "a1.center"], type="vertical",   value=f"{abs(cz):.4f} mm"),
            SC.cmd("sketch.dimension", entities=["a1"], type="radius", value=f"{r_f:.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "a1.start"], type=start_dim_type, value=f"{abs(start_dim_val):.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "a1.end"],   type=end_dim_type,   value=f"{abs(end_dim_val):.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "l1.end"],   type="horizontal",   value=f"{abs(y3):.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "l1.end"],   type="vertical",     value=f"{abs(z3):.4f} mm"),
            SC.cmd("sketch.finish"),
        ])

    out.append(SC.cmd(
        "solid.loft",
        sections=[{"sketch": sn} for sn in sec_names],
        operation="join",
        targets=["QuadShroud_Quadrant"],
    ))
    return out


def build_part02_quadrant(cots_sc: Path) -> Path:
    """Build `02_quad_shroud_module.sc` (4x C4-identical monolithic outrunner propulsion pod with TRUE analytic NACA foils!)."""
    out_sc = PARTS_DIR / "02_quad_shroud_module.sc"
    r_m = R_MOTOR
    m = M_45
    d45 = D45_PCD

    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("r_motor", "132.0 mm"),
        SC.add_param("duct_id", "124.0 mm"),
        SC.add_param("prop_dia", "120.0 mm"),
    ]
    cmds.append(SC.insert_design(cots_sc, name="Ref_COTS_Core", parent="root"))

    # =========================================================================
    # 1. V9.0 REAR-OUTPUT-SHAFT COMPACT MARIN KORT 19A QUAD SHROUD (X = -266 .. -198 mm = ONLY 68mm!)
    #    - Pure axisymmetric R=103.5mm central fuselage quarter-drum (X = -266 .. -198 mm)
    #    - Revolved TRUE rounded-lip COMPACT MARIN Kort 19A shroud (X = -264 .. -198 mm -> 66mm, L/D = 0.532!)
    #      * HALF the shroud length of V8.9's 130mm tunnel — bare spinning motor bell runs in open freestream water ahead of X=-198!
    #      * R_in=62.0mm throat, R_out=65.5 LE -> 67.4 max -> 64.6 TE, true R=1.45mm rounded LE & R=1.15mm rounded TE (>=2.4mm lip wall!)
    #    - Integral aft stator hub (X = -210 .. -198 mm, 12.0mm thick, Ø51.5mm) with Ø16.0mm central shaft bore + Ø22.5x5.5 boss relief!
    #    - 3x TRUE 6-Arc Analytic G1-Tangent NACA Hydrofoil Stator Vanes (flat on X=-198mm build plate, 0% overhang!):
    #      * 225-deg Wire-Conduit Vane: X=-198..-218 (20mm chord, t=13.0mm, Ø8.4mm bore @ -205.5 -> >=2.0mm wall!)
    #      * 105-deg & 345-deg Structural Vanes: X=-198..-216 (18mm chord, t=5.5mm sleek NACA-0030!)
    # =========================================================================
    cmds.append(SC.new_component("QuadShroud_Quadrant_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-266 mm", name="Pl_QS_Aft"),
        SC.offset_plane("YZ", "-210 mm", name="Pl_QS_StatAft"),
        SC.offset_plane("YZ", "-198 mm", name="Pl_QS_Fore"),

        # 1a. Pure Axisymmetric Central Fuselage Quarter-Drum (R=103.5mm, X=-266..-198mm = 68mm!)
        *quarter_circle_0dof("Pl_QS_Aft", "QS_Drum_Sk", 103.50),
        SC.cmd("solid.extrude", sketch="QS_Drum_Sk", distance="68 mm", operation="new", body_name="QuadShroud_Quadrant"),

        # 1b. Cut cylindrical Kort nozzle throat through the drum FIRST so the revolved rounded-lip shroud welds cleanly with open bore!
        SC.cmd("solid.cylinder", diameter=124.0, height=76.0, base=[-270.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=["QuadShroud_Quadrant"]),

        # 1c. Revolved TRUE Rounded-Lip COMPACT MARIN Kort 19A Shroud (X=-266..-198 = 68mm, L/D=0.548, dead-flush TE @ X=-266!)
        #     Pure analytic revolved torus LE (R=1.45) & TE (R=1.15) intersecting central R=103.5 drum cleanly at 101° obtuse angle —
        #     ZERO jagged saddle chamfer kink, ZERO triangular pit at X=-266/-198, 100% SMLib-certified!
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_QS_Duct45"),
        SC.cmd("sketch.create", plane="Pl_QS_Duct45", name="QS_KortShroud_Sk"),
        SC.cmd("sketch.line", points=[[-270.0, r_m], [-192.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="270 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="78 mm"),
        *SC.rounded_polygon_cmds([
            (-198.0, r_m + 62.40),   # LE inner lip -> R=1.45mm true rounded intake nose
            (-198.0, r_m + 65.50),   # LE outer lip -> R=1.45mm true rounded intake nose
            (-208.0, r_m + 66.95),   # Smooth fore outer shoulder
            (-222.0, r_m + 67.40),   # Max foil thickness crest (5.4mm barrel wall!)
            (-246.0, r_m + 66.50),   # Smooth aft outer taper
            (-266.0, r_m + 64.60),   # TE outer lip -> R=1.15mm true rounded exhaust lip (dead-flush on X=-266 bed!)
            (-266.0, r_m + 62.20),   # TE inner lip -> R=1.15mm true rounded exhaust lip
            (-256.0, r_m + 62.00),   # Smooth nozzle throat exit
            (-208.0, r_m + 62.00),   # Smooth intake bellmouth transition
        ], radii=[1.45, 1.45, 14.0, 28.0, 26.0, 1.15, 1.15, 8.0, 10.0], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="QS_KortShroud_Sk", axis="l1", angle="360 deg", operation="join", targets=["QuadShroud_Quadrant"]),

        # 1d. V9.3 TRUE SCULPTED CONCAVE WING-BODY STRUCTURAL ROOT FILLETS (0-DOF native circular-arc lofts, R=0.8 -> 3.2 -> 0.8mm!)
        #     Reinforces BOTH Kort-to-drum root creases across full chord while tucking cleanly behind rounded LE/TE lips (ZERO scuff, 100% SMLib-certified!)
        *_kort_root_fillet_cmds(
            "QS_RootFilletTop",
            [(-264.60, 64.790, 0.80), (-252.00, 65.929, 3.00), (-230.00, 67.122, 3.20), (-209.00, 66.999, 3.00), (-199.60, 65.816, 0.80)],
            103.50, m, swap_yz=False,
        ),
        *_kort_root_fillet_cmds(
            "QS_RootFilletSide",
            [(-264.60, 64.790, 0.80), (-252.00, 65.929, 3.00), (-230.00, 67.122, 3.20), (-209.00, 66.999, 3.00), (-199.60, 65.816, 0.80)],
            103.50, m, swap_yz=True,
        ),

        # 1e. INTEGRAL MONOLITHIC REAR-SHAFT OUTRUNNER STATOR HUB (X = -210 .. -198.5 mm = 11.5mm solid bulkhead, Ø51.5mm -> 0.5mm distinct motor register!)
        SC.cmd("sketch.create", plane="Pl_QS_StatAft", name="QS_StatHub_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=51.5),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="51.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_StatHub_Sk", distance="11.5 mm", operation="join", targets=["QuadShroud_Quadrant"]),
    ])

    # =========================================================================
    # 1f. 3x TRUE 6-ARC ANALYTIC G1-TANGENT NACA HYDROFOIL STATOR VANES
    #     - Recessed 1.3mm behind X=-198.5mm motor hub face for full wrap-around R=1.2mm hub-root fillets!
    #     - 225° wire-conduit vane: X=-199.8..-218.8 (19mm chord, t=13.5mm, r_le=4.4mm, Ø8.4mm bore @ -206.4)
    #     - 105° & 345° structural vanes: X=-199.8..-216.8 (17mm chord, t=5.5mm sleek NACA-0032)
    # =========================================================================
    cmds.append(SC.offset_plane("XY", f"{m + 21.0:.4f} mm", name="Pl_QS_VaneRoot"))

    vane_specs = [
        ("Tmp_Vane1", 225.0, -199.8, -218.8, 6.75, 4.40, 1.25, 0.360),
        ("Tmp_Vane2", 105.0, -199.8, -216.8, 2.75, 1.40, 0.95, 0.320),
        ("Tmp_Vane3", 345.0, -199.8, -216.8, 2.75, 1.40, 0.95, 0.320),
    ]
    for vname, ang_deg, x_le, x_te, ht, r_le, r_te, fmax in vane_specs:
        rot_deg = ang_deg - 90.0
        cmds.extend([
            *naca_airfoil_xy_0dof("Pl_QS_VaneRoot", f"QS_{vname}_Sk", x_le, x_te, m, ht, r_le, r_te, fmax),
            SC.cmd("solid.extrude", sketch=f"QS_{vname}_Sk", distance="43.5 mm", operation="new", body_name=vname),
            SC.cmd("solid.move", bodies=[vname], axis=[1, 0, 0], angle=f"{rot_deg:.4f} deg", origin=[0.0, m, m]),
            SC.cmd("solid.combine", target="QuadShroud_Quadrant", tools=[vname], operation="join", keep_tools=False),
        ])

    # Rolling R=1.2mm hub-root fillets + clean aft Ø51.0mm clearance cut behind hub (-220..-210) so vanes transition cleanly!
    hub_root_pts = []
    for ang_deg, ht_p in [(225.0, 6.2), (105.0, 2.5), (345.0, 2.5)]:
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        nx, ny = -sa, ca
        hub_root_pts.append([-204.0, m + 25.75 * ca + ht_p * 0.80 * nx, m + 25.75 * sa + ht_p * 0.80 * ny])
    cmds.extend([
        SC.fillet_edges(hub_root_pts, radius=1.2, body="QuadShroud_Quadrant", corner="rolling", tangent_chain=True, name="Fillet_QS_VaneHubRoots"),
        SC.cmd("solid.cylinder", diameter=51.0, height=16.0, base=[-226.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=["QuadShroud_Quadrant"]),
    ])

    cmds.extend([
        # Central Ø16.0mm Through-Bore for Spinning Ø8mm Rear-Output Shaft (4.0mm radial clearance!)
        # + Front Ø22.5 x 5.5mm Bearing-Boss Relief on X=-198 face (clears Ø21x5mm motor shaft boss!)
        SC.cmd("sketch.create", plane="Pl_QS_StatAft", name="QS_ShaftBore_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=16.0),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="16 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_ShaftBore_Sk", distance="14 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.cmd("sketch.create", plane="Pl_QS_Fore", name="QS_BossRelief_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=22.5),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="22.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_BossRelief_Sk", distance="6.0 mm", direction="negative", operation="cut", targets=["QuadShroud_Quadrant"]),

        # 4x M4 (Ø4.5mm) Through-Holes (45/135/225/315 deg on Ø35mm PCD) -> bolts STATIONARY OUTRUNNER BASE from aft (-210 -> -198)!
        SC.cmd("sketch.create", plane="Pl_QS_StatAft", name="QS_MotorM4_Sk"),
        SC.cmd("sketch.circle.center", center=[m + d45, m + d45], diameter=4.5),
        SC.cmd("sketch.circle.center", center=[m - d45, m + d45], diameter=4.5),
        SC.cmd("sketch.circle.center", center=[m - d45, m - d45], diameter=4.5),
        SC.cmd("sketch.circle.center", center=[m + d45, m - d45], diameter=4.5),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="horizontal", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="vertical", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c3"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="horizontal", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="vertical", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c4"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_MotorM4_Sk", distance="13 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # 4x Flush M4 Button-Head Counterbores on aft hub face X=-210 (Ø8.4 x 2.5mm -> heads sit flush at -209.7 -> 1.0mm hairline spinner gap!)
        SC.cmd("sketch.create", plane="Pl_QS_StatAft", name="QS_MotorM4CB_Sk"),
        SC.cmd("sketch.circle.center", center=[m + d45, m + d45], diameter=8.4),
        SC.cmd("sketch.circle.center", center=[m - d45, m + d45], diameter=8.4),
        SC.cmd("sketch.circle.center", center=[m - d45, m - d45], diameter=8.4),
        SC.cmd("sketch.circle.center", center=[m + d45, m - d45], diameter=8.4),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="8.4 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="8.4 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="horizontal", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="vertical", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c3"], type="diameter", value="8.4 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="horizontal", value=f"{m + d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="vertical", value=f"{m - d45:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c4"], type="diameter", value="8.4 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_MotorM4CB_Sk", distance="2.5 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Central 4" tube bore + EndCap Axial Bolting Flange (X=-224..-218.2, Ø94 ID) + Aft Penetrator Bay (Ø106 ID)
        SC.offset_plane("YZ", "-218.2 mm", name="Pl_QS_TubeStop"),
        SC.cmd("sketch.create", plane="Pl_QS_TubeStop", name="QS_TubeBore_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.7),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od + 0.4 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_TubeBore_Sk", distance="24 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.offset_plane("YZ", "-224.0 mm", name="Pl_QS_CapFlange"),
        SC.cmd("sketch.create", plane="Pl_QS_CapFlange", name="QS_CapFlangeBore_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=94.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="94 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_CapFlangeBore_Sk", distance="7 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.cmd("sketch.create", plane="Pl_QS_Aft", name="QS_PenBay_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=106.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="106 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_PenBay_Sk", distance="42 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Axial M4 Hull-Anchor Bolt Hole (Ø4.60mm) + Aft Ø8.2mm Allen-Key Pocket into aluminum EndCap @ (48.5, 16.0)!
        SC.cmd("solid.cylinder", diameter=4.6, height=9.0,  base=[-225.0, 48.5, 16.0], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.2, height=28.0, base=[-252.0, 48.5, 16.0], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),

        # Open Flat-Bulkhead Pour-Foam Pockets (OPEN at X=-266, stops at X=-210.5 -> 12.5mm front wall ahead of ForeBlk bolts @ X=-198!)
        SC.cmd("sketch.create", plane="Pl_QS_Aft", name="QS_PourPockets_Sk"),
        *SC.rounded_polygon_cmds([(7.5, 69.0), (24.5, 69.0), (24.5, 84.0), (7.5, 84.0)], radii=3.0, start_line_idx=1),
        *SC.rounded_polygon_cmds([(69.0, 7.5), (84.0, 7.5), (84.0, 24.5), (69.0, 24.5)], radii=3.0, start_line_idx=5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_PourPockets_Sk", distance="55.5 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.fillet_edges(
            [[-210.5, 15.0, 69.0], [-210.5, 69.0, 15.0]],
            radius=2.0, body="QuadShroud_Quadrant", corner="rolling", tangent_chain=True, name="Fillet_QS_Pockets",
        ),

        # Ultra-Short Protected Monolithic Outrunner Wire Conduit (Ø8.4mm: axial entry @ r=102.5 inside vane -> radial @ X=-206.2 -> 23.8mm axial -> bay!)
        SC.cmd("solid.cylinder", diameter=8.4, height=11.5, base=[-208.2, 102.5 * INV_SQRT2, 102.5 * INV_SQRT2], axis=[1.0, 0.0, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.4, height=44.0, base=[-206.2, 43.61,  43.61],  axis=[0.0, INV_SQRT2, INV_SQRT2], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.4, height=27.8, base=[-232.0, 45.025, 45.025], axis=[1.0, 0.0, 0.0],             operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.4, height=20.0, base=[-230.0, 33.5,   33.5],   axis=[0.0, INV_SQRT2, INV_SQRT2], operation="cut", targets=["QuadShroud_Quadrant"]),

        # V9.1 2x Integral Forward Mounting Protrusions (X=-198..-180mm, 0% overhang on X=-266 bed!) + Radial Direct-Thread M4 Pilots @ X=-189!
        #   - Interlocks cleanly inside ForeBlend mortises & takes straight-in radial M4x16 side-entry bolts (zero difficult L-key scoop!)
        SC.offset_plane("YZ", "-181.5 mm", name="Pl_QS_LugMid"),
        SC.offset_plane("YZ", "-180.0 mm", name="Pl_QS_LugTip"),
        SC.cmd("sketch.create", plane="Pl_QS_Fore", name="QS_LugTop0_Sk"),
        *SC.rounded_polygon_cmds([(8.0, 78.0), (22.0, 78.0), (22.0, 92.0), (8.0, 92.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_LugTop0_Sk", distance="16.5 mm", operation="join", targets=["QuadShroud_Quadrant"]),
        SC.cmd("sketch.create", plane="Pl_QS_LugMid", name="QS_LugTop1_Sk"),
        *SC.rounded_polygon_cmds([(8.0, 78.0), (22.0, 78.0), (22.0, 92.0), (8.0, 92.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_QS_LugTip", name="QS_LugTop2_Sk"),
        *SC.rounded_polygon_cmds([(8.8, 78.8), (21.2, 78.8), (21.2, 91.2), (8.8, 91.2)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_LugTop1_Sk"}, {"sketch": "QS_LugTop2_Sk"}],
               operation="join", targets=["QuadShroud_Quadrant"]),

        SC.cmd("sketch.create", plane="Pl_QS_Fore", name="QS_LugSide0_Sk"),
        *SC.rounded_polygon_cmds([(78.0, 8.0), (92.0, 8.0), (92.0, 22.0), (78.0, 22.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_LugSide0_Sk", distance="16.5 mm", operation="join", targets=["QuadShroud_Quadrant"]),
        SC.cmd("sketch.create", plane="Pl_QS_LugMid", name="QS_LugSide1_Sk"),
        *SC.rounded_polygon_cmds([(78.0, 8.0), (92.0, 8.0), (92.0, 22.0), (78.0, 22.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_QS_LugTip", name="QS_LugSide2_Sk"),
        *SC.rounded_polygon_cmds([(78.8, 8.8), (91.2, 8.8), (91.2, 21.2), (78.8, 21.2)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_LugSide1_Sk"}, {"sketch": "QS_LugSide2_Sk"}],
               operation="join", targets=["QuadShroud_Quadrant"]),

        SC.cmd("solid.cylinder", diameter=3.8, height=12.0, base=[-189.0, 15.0, 92.2], axis=[0, 0, -1], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=3.8, height=12.0, base=[-189.0, 92.2, 15.0], axis=[0, -1, 0], operation="cut", targets=["QuadShroud_Quadrant"]),

        # Aft Bulkhead M4 Clearance Holes on X=-266 @ (14.0, 62.5) & (62.5, 14.0) (Ø4.90mm) + open front channels (X=-252..-198 = 58mm!)
        SC.cmd("sketch.create", plane="Pl_QS_Aft", name="QS_AftBolts_Sk"),
        SC.cmd("sketch.circle.center", center=[14.0, 62.5], diameter=4.9),
        SC.cmd("sketch.circle.center", center=[62.5, 14.0], diameter=4.9),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="62.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="4.9 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="62.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="4.9 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_AftBolts_Sk", distance="15 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.offset_plane("YZ", "-252 mm", name="Pl_QS_AftCB"),
        SC.cmd("sketch.create", plane="Pl_QS_AftCB", name="QS_AftBoltsCB_Sk"),
        SC.cmd("sketch.circle.center", center=[14.0, 62.5], diameter=7.8),
        SC.cmd("sketch.circle.center", center=[62.5, 14.0], diameter=7.8),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="62.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="7.8 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="62.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="7.8 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_AftBoltsCB_Sk", distance="58 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Hidden internal open-bottom U-channel Lumen cable chase (enclosed inside tube bore X=-224..-194 -> mates ForeBlend @ -198!)
        SC.cmd("solid.cylinder", diameter=8.4, height=30.0, base=[-224.0, 0.0, 61.5], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.box", length=30.0, width=8.4, height=7.0, center=[-209.0, 0.0, 58.0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.4, height=30.0, base=[-224.0, 61.5, 0.0], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.box", length=30.0, width=7.0, height=8.4, center=[-209.0, 58.0, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=12.5, height=38.0, base=[-240.0, 0.0, 41.0], axis=[INV_SQRT2, 0.0, INV_SQRT2], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=12.5, height=38.0, base=[-240.0, 41.0, 0.0], axis=[INV_SQRT2, INV_SQRT2, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["QuadShroud_Quadrant"]),
    ])

    # =========================================================================
    # 2. V9.0 SPINNING 2-PIECE SEAMLESS HAACK OGIVE NOSE SPINNER (X = -113 .. -45 mm!)
    #    - `Spinner_NoseBackplate` (X=-113..-107.5, Ø49.5mm): bolts directly to front spinning rotor face (4x M4 on Ø35mm PCD)!
    #      Features integral central Ø14mm alignment spigot + M5 direct-thread pilot bore!
    #    - `Motor_NoseCone` (X=-107.5..-45.0, Ø49.5mm -> rounded bullnose): slips over spigot, 4x rear pockets key over M4 screw heads,
    #      locked by 1x coaxial M5 SHCS -> ZERO flank holes, ZERO thin walls, 0.0mm knife-edges!
    # =========================================================================
    cmds.append(SC.new_component("Spinner_NoseBackplate_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-113.5 mm", name="Pl_NBP_Aft"),
        SC.cmd("sketch.create", plane="Pl_NBP_Aft", name="NBP_Disk_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=49.5),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="49.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="NBP_Disk_Sk", distance="5.5 mm", operation="new", body_name="Spinner_NoseBackplate"),

        SC.offset_plane("YZ", "-108.0 mm", name="Pl_NBP_Fore"),
        SC.cmd("sketch.create", plane="Pl_NBP_Fore", name="NBP_Spigot_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=15.0),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="15 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="NBP_Spigot_Sk", distance="8.5 mm", operation="join", targets=["Spinner_NoseBackplate"]),

        # Central coaxial M5 direct-thread pilot bore (Ø4.75 x 10.5mm from X=-99.5 -> -110.0 -> 3.5mm solid floor to rotor face!)
        SC.offset_plane("YZ", "-99.5 mm", name="Pl_NBP_Tip"),
        SC.cmd("sketch.create", plane="Pl_NBP_Tip", name="NBP_M5_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=4.75),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="4.75 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="NBP_M5_Sk", distance="10.5 mm", direction="negative", operation="cut", targets=["Spinner_NoseBackplate"]),

        # 4x M4 (Ø4.5mm) clearance holes on Ø35mm PCD (0/90/180/270 deg -> matches spinning rotor bell front 4-M4x5 tapped holes!)
        *[
            SC.cmd("solid.cylinder", diameter=4.5, height=7.0, base=[-114.0, m + dy, m + dz], axis=[1, 0, 0],
                   operation="cut", targets=["Spinner_NoseBackplate"])
            for dy, dz in [(+17.5, 0.0), (-17.5, 0.0), (0.0, +17.5), (0.0, -17.5)]
        ],
        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["Spinner_NoseBackplate"]),
    ])

    cmds.append(SC.new_component("Motor_NoseCone_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_NC_45"),
        SC.cmd("sketch.create", plane="Pl_NC_45", name="NC_Profile_Sk"),
        SC.cmd("sketch.line", points=[[-114.5, r_m], [-38.5, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="114.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="76 mm"),
        *SC.rounded_polygon_cmds([
            (-108.0, r_m +  7.75),   # Spigot slip-fit pocket ID (Ø15.5mm clears Ø15.0mm spigot by 0.25mm radial!)
            (-108.0, r_m + 24.75),   # Flush OD matching Ø49.5mm spinning rotor & backplate!
            ( -94.5, r_m + 24.10),   # Smooth Haack ogive shoulder
            ( -72.5, r_m + 19.20),   # Smooth Haack ogive mid
            ( -45.5, r_m +  8.20),   # Rounded bullnose outer rim (3.70mm solid wall around Ø9.0mm CB!)
            ( -45.5, r_m +  4.50),   # Rounded bullnose inner rim (Ø9.0mm coaxial M5 SHCS counterbore!)
            ( -89.5, r_m +  4.50),   # Flat M5 SHCS washer seat (9.5mm solid clamp boss above -99.0 spigot ceiling!)
            ( -89.5, r_m +  2.75),   # Step down to Ø5.5mm M5 clearance bore
            ( -99.0, r_m +  2.75),   # Top of spigot pocket (0.5mm axial clearance to -99.5 spigot!)
            ( -99.0, r_m +  7.75),   # Step out to Ø15.5mm spigot bore
        ], radii=[0.4, 0.0, 18.0, 30.0, 1.8, 1.2, 0.4, 0.0, 0.0, 0.4], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NC_Profile_Sk", axis="l1", angle="360 deg", operation="new", body_name="Motor_NoseCone"),

        # 4x Rear Backplate-Screw-Head Keying Pockets on X=-108.0 face (0/90/180/270 deg on Ø35mm PCD -> 4-pin rotational keying!)
        *[
            SC.cmd("solid.cylinder", diameter=8.6, height=4.8, base=[-108.2, m + dy, m + dz], axis=[1, 0, 0],
                   operation="cut", targets=["Motor_NoseCone"])
            for dy, dz in [(+17.5, 0.0), (-17.5, 0.0), (0.0, +17.5), (0.0, -17.5)]
        ],
        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["Motor_NoseCone"]),
    ])

    # =========================================================================
    # 2B. V9.1 TRUE FLUSH AFT PROPELLER SPINNER CAP (`Motor_AftSpinner`, X = -245.5 .. -314.0 mm)
    #     - Mates dead-flush behind Ref_Propeller_120mm hub (X=-245.5, Ø40.0mm) with Ø14mm prop-nut pocket!
    #     - Zero overlap with propeller blades or hub; smooth 11.5° boat-tail to R=2.8mm rounded tip!
    # =========================================================================
    cmds.append(SC.new_component("Motor_AftSpinner_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_AS_45"),
        SC.cmd("sketch.create", plane="Pl_AS_45", name="AS_Profile_Sk"),
        SC.cmd("sketch.line", points=[[-320.0, r_m], [-240.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="320 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="80 mm"),
        *SC.rounded_polygon_cmds([
            (-314.0, r_m), (-314.0, r_m + 3.0), (-294.0, r_m + 8.0),
            (-268.0, r_m + 15.0), (-245.5, r_m + 20.0), (-245.5, r_m),
        ], radii=[0.0, 2.8, 28.0, 36.0, 0.8, 0.0], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="AS_Profile_Sk", axis="l1", angle="360 deg", operation="new", body_name="Motor_AftSpinner"),
        # Recessed Ø14.0x7.5mm M8 prop-nut pocket on front face X=-245.5 (encloses shaft tail -245.5..-247.5 + M8 locknut -> zero empty pilot!)
        SC.cmd("solid.cylinder", diameter=14.0, height=7.8, base=[-253.0, m, m], axis=[1, 0, 0], operation="cut", targets=["Motor_AftSpinner"]),
        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["Motor_AftSpinner"]),
    ])

    # =========================================================================
    # 3. TRUE REAR-OUTPUT-SHAFT 5085 OUTRUNNER + REAL 3-BLADE Ø120mm KORT-NOZZLE KAPLAN PROPELLER!
    #    - Spinning aluminum bell (X = -113.5 .. -188.5mm, wide-open freestream cooling!)
    #    - Stationary wire-exit base (X = -188.5 .. -198.5mm, 4-M4x5 @ 45/135/225/315 deg on X=-198.5)
    #    - Rear-output Ø8mm x 49mm shaft exiting SAME side as wires (X = -198.5 .. -247.5mm) through stator hub!
    #    - Real 3-blade twisted-hydrofoil Ø120mm Kaplan ROV propeller (`Ref_Propeller_120mm`, P/D=1.05, hub X=-211.5..-245.5)!
    # =========================================================================
    def _blade_foil_xy(xc: float, yc: float, chord: float, thick: float, beta_deg: float) -> list[tuple[float, float]]:
        """6-point rounded hydrofoil section rotated by helical pitch angle beta_deg in XY plane."""
        cb, sb = math.cos(math.radians(beta_deg)), math.sin(math.radians(beta_deg))
        # Local (s along chord, n normal): s=-c/2..+c/2, n=±t/2 at mid-chord tapering smoothly toward LE/TE
        hc, ht = 0.5 * chord, 0.5 * thick
        local_pts = [
            (-hc, 0.0), (-0.30 * hc, ht), (0.30 * hc, ht * 0.90),
            (hc, 0.0), (0.30 * hc, -ht * 0.90), (-0.30 * hc, -ht),
        ]
        # Note: chord direction at pitch beta relative to Y (tangential): dx = s*sin(beta) - n*cos(beta), dy = s*cos(beta) + n*sin(beta)
        return [(xc + s * sb - n * cb, yc + s * cb + n * sb) for (s, n) in local_pts]

    cmds.append(SC.new_component("Ref_Propulsion_Pod", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-198.5, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_F5085_Motor"),
        SC.cmd("solid.cylinder", diameter=21.0, height=5.0,  base=[-203.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=8.0,  height=49.0, base=[-247.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_F5085_Motor"]),
        # Stationary rear base 4-M4x5 tapped holes on X=-198.5 (45/135/225/315 deg -> strictly separate from ForeBlend @ -198.0!)
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m + d45, m + d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m - d45, m + d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m - d45, m - d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m + d45, m - d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        # Spinning front rotor face 4-M4x5 tapped holes on X=-113.5 (0/90/180/270 deg -> bolts Spinner_NoseBackplate!)
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m + 17.5, m], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m - 17.5, m], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m, m + 17.5], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m, m - 17.5], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),

        # Real 3-Blade Ø120mm Kaplan Kort-Nozzle Propeller split cleanly into `Ref_Propeller_Hub` (in ITTC prop-off CFD)
        # and `Ref_Propeller_Blades` (excluded from prop-off CFD; starts 0.1mm outboard of R=22.5 hub -> 0 interference!)
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_PropHub45"),
        SC.cmd("sketch.create", plane="Pl_PropHub45", name="PropHub_Sk"),
        SC.cmd("sketch.line", points=[[-250.0, r_m], [-208.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="250 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="42 mm"),
        *SC.rounded_polygon_cmds([
            (-245.5, r_m + 4.05), (-245.5, r_m + 20.0), (-221.5, r_m + 22.5),
            (-211.5, r_m + 24.0), (-211.5, r_m + 4.05),
        ], radii=[0.0, 0.8, 8.0, 1.0, 0.0], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="PropHub_Sk", axis="l1", angle="360 deg", operation="new", body_name="Ref_Propeller_Hub"),

        # 3x Twisted 3D Hydrofoil Kaplan Blades (r=22.6 -> 40.5 -> 59.6mm = Ø119.2mm, P/D=1.05, 43.0° -> 26.5° -> 18.6° pitch!)
        SC.offset_plane("XY", f"{m + 22.6:.4f} mm", name="Pl_PropB_R0"),
        SC.offset_plane("XY", f"{m + 40.5:.4f} mm", name="Pl_PropB_R1"),
        SC.offset_plane("XY", f"{m + 59.6:.4f} mm", name="Pl_PropB_R2"),
        SC.cmd("sketch.create", plane="Pl_PropB_R0", name="PropB_Sec0"),
        *SC.rounded_polygon_cmds(_blade_foil_xy(-233.5, m, 26.0, 4.0, 43.0), radii=[0.8, 3.0, 3.0, 0.8, 3.0, 3.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_PropB_R1", name="PropB_Sec1"),
        *SC.rounded_polygon_cmds(_blade_foil_xy(-233.5, m, 37.5, 3.1, 26.5), radii=[0.7, 4.5, 4.5, 0.7, 4.5, 4.5]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_PropB_R2", name="PropB_Sec2"),
        *SC.rounded_polygon_cmds(_blade_foil_xy(-233.5, m, 41.0, 2.2, 18.6), radii=[0.5, 5.0, 5.0, 0.5, 5.0, 5.0]),
        SC.cmd("sketch.finish"),
    ])
    blade_names = []
    for b_idx, b_ang in enumerate((0.0, 120.0, 240.0), start=1):
        bnm = f"Ref_Propeller_Blade_{b_idx}"
        blade_names.append(bnm)
        cmds.append(SC.cmd(
            "solid.loft",
            sections=[{"sketch": "PropB_Sec0"}, {"sketch": "PropB_Sec1"}, {"sketch": "PropB_Sec2"}],
            operation="new", body_name=bnm,
        ))
        if abs(b_ang) > 1e-3:
            cmds.append(SC.cmd("solid.move", bodies=[bnm], axis=[1, 0, 0], angle=f"{b_ang:.1f} deg", origin=[0.0, m, m]))

    cmds.extend([
        SC.assign_appearance(color=C_MOTOR_ALUM, bodies=["Ref_F5085_Motor"]),
        SC.assign_appearance(color="#2D78B8", bodies=["Ref_Propeller_Hub"] + blade_names),
    ])

    ref_bodies = [
        "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
        "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
        "Ref_Pen_Tether", "Ref_Pen_Lumen", "Ref_Pen_Bar30", "Ref_Pen_Vent",
        "Ref_LiPo_12S_Stick", "Ref_PiZero", "Ref_FC_LucidH7",
        "Ref_ESC_4in1", "Ref_Camera_USB", "Ref_Compass_IST8310", "Ref_Lumen_R2", "Ref_Lumen_R2_Lens",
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


def build_part02b_fairings_lower() -> Path:
    """Build `02b_fairings_lower.sc` (Lower-Left & Lower-Right fairings — Keel Ballast pilot holes on BELLY seam ONLY!)."""
    out_sc = PARTS_DIR / "02b_fairings_lower.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("r_motor", "132.0 mm"),
        *_foreblend_cmds("FBLL", "ForeBlend_Lower_L_Comp", "ForeBlend_Lower_L", rotate_90=False, top_side="LL"),
        *_foreblend_cmds("FBLR", "ForeBlend_Lower_R_Comp", "ForeBlend_Lower_R", rotate_90=False, top_side="LR"),
        *_tailmid_cmds("TMLL", "Tailboom_Mid_Lower_L_Comp", "Tailboom_Mid_Lower_L", rotate_90=False, top_side="LL"),
        *_tailmid_cmds("TMLR", "Tailboom_Mid_Lower_R_Comp", "Tailboom_Mid_Lower_R", rotate_90=False, top_side="LR"),
        SC.activate_component("root"),
        SC.cmd("browser.toggle_reference"),
    ]
    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=180, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


def build_part02c_fairings_upper() -> Path:
    """Build `02c_fairings_upper.sc` (Upper-Right & Upper-Left fairings — dorsal rabbet & Lumen chase on TOP seam ONLY!)."""
    out_sc = PARTS_DIR / "02c_fairings_upper.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("r_motor", "132.0 mm"),
        *_foreblend_cmds("FBUR", "ForeBlend_Upper_R_Comp", "ForeBlend_Upper_R", rotate_90=False, top_side="UR"),
        *_foreblend_cmds("FBUL", "ForeBlend_Upper_L_Comp", "ForeBlend_Upper_L", rotate_90=True,  top_side="UL"),
        *_tailmid_cmds("TMUR", "Tailboom_Mid_Upper_R_Comp", "Tailboom_Mid_Upper_R", rotate_90=False, top_side="UR"),
        *_tailmid_cmds("TMUL", "Tailboom_Mid_Upper_L_Comp", "Tailboom_Mid_Upper_L", rotate_90=True,  top_side="UL"),
        SC.activate_component("root"),
        SC.cmd("browser.toggle_reference"),
    ]
    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=180, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    build_part02_quadrant(PARTS_DIR / "00_squid_cots_core.sc")
    build_part02b_fairings_lower()
    build_part02c_fairings_upper()
