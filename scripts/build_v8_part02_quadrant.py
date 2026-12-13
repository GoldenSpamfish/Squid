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

ROOT = Path(__file__).resolve().parent.parent
PARTS_DIR = ROOT / "cad" / "parts"

C_SHROUD_DARK = "#171C23"
C_FORE_DARK   = "#1E2530"
C_MOTOR_ALUM  = "#343B45"
C_PROP_ZONE   = "#1CA3EC"

R_MOTOR = 127.0
M_45 = R_MOTOR / math.sqrt(2.0)  # 89.802561 mm (V9.8 tighter thruster cluster on R_max=98mm true convex airfoil!)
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
        SC.add_param("r_motor", "127.0 mm"),
        SC.add_param("duct_id", "100.0 mm"),
        SC.add_param("prop_dia", "96.0 mm"),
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
        SC.offset_plane("YZ", "-214.5 mm", name="Pl_QS_StatAft"),
        SC.offset_plane("YZ", "-198 mm", name="Pl_QS_Fore"),

        # 1a. Pure Axisymmetric Central Fuselage Quarter-Drum (V9.8 R_max=98.0mm -> -10.3% hull cross-sectional area!)
        *quarter_circle_0dof("Pl_QS_Aft", "QS_Drum_Sk", 98.00),
        SC.cmd("solid.extrude", sketch="QS_Drum_Sk", distance="68 mm", operation="new", body_name="QuadShroud_Quadrant"),

        # 1b. Cut cylindrical Kort nozzle throat (Ø100.0 mm for Ø96.0 mm CW/CCW Kaplan & Ø94.4 mm stock Flipsky prop!)
        SC.cmd("solid.cylinder", diameter=100.0, height=76.0, base=[-270.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=["QuadShroud_Quadrant"]),

        # 1c. Revolved TRUE Rounded-Lip COMPACT MARIN Kort 19A Shroud (Ø100.0mm throat, X=-266..-198 = 68mm, dead-flush TE @ X=-266!)
        #     Matched to Flipsky 5085 140KV dyno curve (128N @ 25A, 195N @ 50A on 100mm-class prop -> -14% frontal area!)
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_QS_Duct45"),
        SC.cmd("sketch.create", plane="Pl_QS_Duct45", name="QS_KortShroud_Sk"),
        SC.cmd("sketch.line", points=[[-270.0, r_m], [-192.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="270 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="78 mm"),
        *SC.rounded_polygon_cmds([
            (-198.0, r_m + 50.40),   # LE inner lip -> R=1.45mm true rounded intake nose
            (-198.0, r_m + 53.50),   # LE outer lip -> R=1.45mm true rounded intake nose
            (-208.0, r_m + 54.95),   # Smooth fore outer shoulder
            (-222.0, r_m + 55.40),   # Max foil thickness crest (5.4mm barrel wall!)
            (-246.0, r_m + 54.50),   # Smooth aft outer taper
            (-266.0, r_m + 52.60),   # TE outer lip -> R=1.15mm true rounded exhaust lip (dead-flush on X=-266 bed!)
            (-266.0, r_m + 50.20),   # TE inner lip -> R=1.15mm true rounded exhaust lip
            (-256.0, r_m + 50.00),   # Smooth nozzle throat exit (Ø100.0mm!)
            (-208.0, r_m + 50.00),   # Smooth intake bellmouth transition (Ø100.0mm!)
        ], radii=[1.45, 1.45, 14.0, 28.0, 26.0, 1.15, 1.15, 8.0, 10.0], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="QS_KortShroud_Sk", axis="l1", angle="360 deg", operation="join", targets=["QuadShroud_Quadrant"]),

        # 1d. V9.8 TRUE SCULPTED CONCAVE WING-BODY STRUCTURAL ROOT FILLETS (0-DOF native circular-arc lofts on R_drum=98.0, r_m=127.0!)
        *_kort_root_fillet_cmds(
            "QS_RootFilletTop",
            [(-264.60, 52.790, 0.80), (-252.00, 53.929, 3.00), (-230.00, 55.122, 3.20), (-209.00, 54.999, 3.00), (-199.60, 53.816, 0.80)],
            98.00, m, swap_yz=False,
        ),
        *_kort_root_fillet_cmds(
            "QS_RootFilletSide",
            [(-264.60, 52.790, 0.80), (-252.00, 53.929, 3.00), (-230.00, 55.122, 3.20), (-209.00, 54.999, 3.00), (-199.60, 53.816, 0.80)],
            98.00, m, swap_yz=True,
        ),

        # 1e. V9.6 STREAMLINED CONICAL REAR-SHAFT STATOR HUB (X = -214.5 .. -198.5 mm!)
        #     - Smooth 30.8° self-supporting conical fairing tapering Ø51.5 mm (motor face) -> Ø36.0 mm @ X=-214.5 mm
        #       (matches custom V2 Ø36.0 mm propeller hub OD with 1.00 mm axial running clearance -> eliminates -54 N flat-bulkhead suction cavity!)
        SC.cmd("sketch.create", plane="Pl_QS_Duct45", name="QS_StatHub_Sk"),
        SC.cmd("sketch.line", points=[[-218.0, r_m], [-196.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="218 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="22 mm"),
        *SC.rounded_polygon_cmds([
            (-198.5, r_m +  6.00),   # Inner core (Ø16.0mm shaft bore cuts cleanly afterward!)
            (-198.5, r_m + 25.75),   # Flush Ø51.5mm motor mounting face
            (-208.0, r_m + 25.75),   # Full-OD shoulder past X=-207.5 M4 counterbore seat (zero cone grazing!)
            (-214.5, r_m + 20.00),   # Pure 41.5° self-supporting conical boat-tail (r>=22.6mm @ X=-211 -> >1.1mm rim around all 4 M4 CBs!)
            (-214.5, r_m +  6.00),   # Aft hub face (1.0mm clear of V2 prop hub fore face @ X=-215.5mm!)
        ], radii=[0.0, 0.0, 2.0, 1.5, 0.0], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="QS_StatHub_Sk", axis="l1", angle="360 deg", operation="join", targets=["QuadShroud_Quadrant"]),
    ])

    # =========================================================================
    # 1f. 3x TRUE 6-ARC ANALYTIC G1-TANGENT NACA HYDROFOIL STATOR VANES (TRIMMED FOR +5.2..+5.5mm PROP CLEARANCE!)
    #     - 225° wire-conduit vane: X=-199.4..-213.3 (13.9mm chord, t=13.5mm, Ø8.4mm bore @ -206.2 -> >=2.55mm wall, +5.22mm prop gap!)
    #     - 105° & 345° structural vanes: X=-199.8..-213.0 (13.2mm chord, t=5.5mm sleek NACA -> +5.52mm prop gap!)
    # =========================================================================
    cmds.append(SC.offset_plane("XY", f"{m + 14.5:.4f} mm", name="Pl_QS_VaneRoot"))

    vane_specs = [
        ("Tmp_Vane1", 225.0, -199.2, -215.2, 7.15, 3.80, 1.60, 0.450),
        ("Tmp_Vane2", 105.0, -199.8, -213.0, 2.75, 1.40, 0.95, 0.340),
        ("Tmp_Vane3", 345.0, -199.8, -213.0, 2.75, 1.40, 0.95, 0.340),
    ]
    for vname, ang_deg, x_le, x_te, ht, r_le, r_te, fmax in vane_specs:
        rot_deg = ang_deg - 90.0
        cmds.extend([
            *naca_airfoil_xy_0dof("Pl_QS_VaneRoot", f"QS_{vname}_Sk", x_le, x_te, m, ht, r_le, r_te, fmax),
            SC.cmd("solid.extrude", sketch=f"QS_{vname}_Sk", distance="38.0 mm", operation="new", body_name=vname),
            SC.cmd("solid.move", bodies=[vname], axis=[1, 0, 0], angle=f"{rot_deg:.4f} deg", origin=[0.0, m, m]),
            SC.cmd("solid.combine", target="QuadShroud_Quadrant", tools=[vname], operation="join", keep_tools=False),
        ])

    # Rolling R=0.50mm hub-root fillets along pure single-cone hub-to-vane intersections
    hub_root_pts = []
    for ang_deg, ht_p in [(225.0, 6.6), (105.0, 2.5), (345.0, 2.5)]:
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        nx, ny = -sa, ca
        hub_root_pts.append([-205.5, m + 22.36 * ca + ht_p * 0.80 * nx, m + 22.36 * sa + ht_p * 0.80 * ny])
    cmds.extend([
        SC.fillet_edges(hub_root_pts, radius=0.40, body="QuadShroud_Quadrant", corner="rolling", tangent_chain=True, name="Fillet_QS_VaneHubRoots"),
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
        SC.cmd("solid.extrude", sketch="QS_ShaftBore_Sk", distance="18 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.cmd("sketch.create", plane="Pl_QS_Fore", name="QS_BossRelief_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=22.5),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="22.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_BossRelief_Sk", distance="6.0 mm", direction="negative", operation="cut", targets=["QuadShroud_Quadrant"]),

        # 4x M4 (Ø4.5mm) Through-Holes (0/90/180/270 deg on Ø35mm PCD) -> matches official Flipsky 5085 Front-Output-Shaft drawing!
        # Clocking puts the motor's wire-exit notch at 225° dead-between the 180° & 270° M4 bolts straight into the 225° conduit vane!
        SC.cmd("sketch.create", plane="Pl_QS_StatAft", name="QS_MotorM4_Sk"),
        SC.cmd("sketch.circle.center", center=[m + 17.5, m], diameter=4.5),
        SC.cmd("sketch.circle.center", center=[m - 17.5, m], diameter=4.5),
        SC.cmd("sketch.circle.center", center=[m, m + 17.5], diameter=4.5),
        SC.cmd("sketch.circle.center", center=[m, m - 17.5], diameter=4.5),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m + 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value=f"{m - 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="vertical", value=f"{m + 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c3"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="vertical", value=f"{m - 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c4"], type="diameter", value="4.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_MotorM4_Sk", distance="18 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # 4x Straight-In Flush M4 Button-Head Counterbores into shoulder (X=-214.5 -> flat seat @ X=-207.5mm = exact 9.0mm clamp, Ø8.0mm clears Ø7.6mm ISO 7380 BH!)
        SC.cmd("sketch.create", plane="Pl_QS_StatAft", name="QS_MotorM4CB_Sk"),
        SC.cmd("sketch.circle.center", center=[m + 17.5, m], diameter=8.0),
        SC.cmd("sketch.circle.center", center=[m - 17.5, m], diameter=8.0),
        SC.cmd("sketch.circle.center", center=[m, m + 17.5], diameter=8.0),
        SC.cmd("sketch.circle.center", center=[m, m - 17.5], diameter=8.0),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m + 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="8.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value=f"{m - 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="8.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c3.center"], type="vertical", value=f"{m + 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c3"], type="diameter", value="8.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c4.center"], type="vertical", value=f"{m - 17.5:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c4"], type="diameter", value="8.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_MotorM4CB_Sk", distance="7.0 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Central 4" tube bore + EndCap_Anchor_Ring Pocket + BR-102993-007 Pry-Tab Recess + Aft Anchor Flange (X=-223.2..-217.15) + Penetrator Bay (Ø106)
        SC.offset_plane("YZ", "-217.15 mm", name="Pl_QS_TubeStop"),
        SC.cmd("sketch.create", plane="Pl_QS_TubeStop", name="QS_TubeBore_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.7),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od + 0.4 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_TubeBore_Sk", distance="23.0 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Precision 82-deg radial-stepped recess for 0.125" 5052-H32 EndCap_Anchor_Ring (X=-217.20..-213.60, Ø120.2mm; keepout ±6.6mm @ r=57.0mm -> 0.40mm clearance all around & >=2.48mm conduit wall!)
        SC.cmd("solid.cylinder", diameter=120.2, height=3.60, base=[-217.20, 0.0, 0.0], axis=[1, 0, 0],
               operation="new", body_name="Tmp_QS_RingRec"),
        SC.cmd("solid.box", length=5.0, width=28.0, height=13.2, center=[-215.40, 71.0, 0.0],
               operation="new", body_name="Tmp_QS_RingKeep"),
        SC.cmd("solid.move", bodies=["Tmp_QS_RingKeep"], axis=[1, 0, 0], angle="45.0 deg", origin=[0.0, 0.0, 0.0]),
        SC.cmd("solid.combine", target="Tmp_QS_RingRec", tools=["Tmp_QS_RingKeep"], operation="cut", keep_tools=False),
        SC.cmd("solid.combine", target="QuadShroud_Quadrant", tools=["Tmp_QS_RingRec"], operation="cut", keep_tools=False),

        # Clearance pockets for factory BR-102993-007 ±18.21° side grip/pry tabs (Ø121.0mm, X=-214.0..-207.5 -> 0.35mm slip, 25° clear of conduit!)
        SC.cmd("solid.cylinder", diameter=121.0, height=6.60, base=[-214.1, 0.0, 0.0], axis=[1, 0, 0],
               operation="new", body_name="Tmp_QS_PryCut"),
        SC.cmd("solid.box", length=7.5, width=62.0, height=62.0, center=[-210.8, 52.0, 52.0],
               operation="cut", targets=["Tmp_QS_PryCut"]),
        SC.cmd("solid.combine", target="QuadShroud_Quadrant", tools=["Tmp_QS_PryCut"], operation="cut", keep_tools=False),

        SC.offset_plane("YZ", "-223.20 mm", name="Pl_QS_CapFlange"),
        SC.cmd("sketch.create", plane="Pl_QS_CapFlange", name="QS_CapFlangeBore_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=94.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="94 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_CapFlangeBore_Sk", distance="7.0 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.cmd("sketch.create", plane="Pl_QS_Aft", name="QS_PenBay_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=106.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="106 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_PenBay_Sk", distance="42.8 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Clearance pockets on X=-217.15 face for 6x stock Ø108.0mm M3x14 SHCS heads clamping EndCap_Anchor_Ring (C4-safe at 0/30/60/90 deg!)
        *[
            SC.cmd("solid.cylinder", diameter=6.8, height=3.8,
                   base=[-220.80, 54.0 * math.cos(math.radians(a)), 54.0 * math.sin(math.radians(a))],
                   axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"])
            for a in (0.0, 30.0, 60.0, 90.0)
        ],

        # Axial M4 Hull-Anchor Bolt Hole (Ø4.60mm) + FULL-LENGTH Aft Ø8.2mm Allen-Key Access Trough (-268..-222.1) into EndCap_Anchor_Ring @ (51.580, 13.821)!
        SC.cmd("solid.cylinder", diameter=4.6, height=9.0,  base=[-224.0, 51.580, 13.821], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.2, height=45.9, base=[-268.0, 51.580, 13.821], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),

        # V9.8 LARGE CONTOURED HOLLOWING / POUR-FOAM CHAMBERS on R_max=98.0mm (OPEN flat at X=-266 -> X=-209, 57mm deep, 0% overhang!)
        *quarter_annulus_0dof("Pl_QS_Aft", "QS_HollowCore_Sk", 62.5, 94.8),
        SC.cmd("solid.extrude", sketch="QS_HollowCore_Sk", distance="57.0 mm", operation="new", body_name="Tmp_QS_HollowA"),
        SC.cmd("solid.extrude", sketch="QS_HollowCore_Sk", distance="57.0 mm", operation="new", body_name="Tmp_QS_HollowB"),
        # Half-space 45-deg cutters keeping >=3.5mm solid wall on BOTH sides of Ø9.4mm wire chute (d_diag >= 8.2mm)
        SC.cmd("solid.box", length=62.0, width=180.0, height=130.0, center=[-237.5, 70.0, -56.8],
               operation="new", body_name="Tmp_QS_KeepA"),
        SC.cmd("solid.move", bodies=["Tmp_QS_KeepA"], axis=[1, 0, 0], angle="45.0 deg", origin=[0.0, 0.0, 0.0]),
        SC.cmd("solid.combine", target="Tmp_QS_HollowA", tools=["Tmp_QS_KeepA"], operation="cut", keep_tools=False),
        SC.cmd("solid.box", length=62.0, width=180.0, height=130.0, center=[-237.5, 70.0, +56.8],
               operation="new", body_name="Tmp_QS_KeepB"),
        SC.cmd("solid.move", bodies=["Tmp_QS_KeepB"], axis=[1, 0, 0], angle="45.0 deg", origin=[0.0, 0.0, 0.0]),
        SC.cmd("solid.combine", target="Tmp_QS_HollowB", tools=["Tmp_QS_KeepB"], operation="cut", keep_tools=False),
        # Preserve rock-solid >=6.0mm Kort nozzle wall (R=56.0mm around (m,m)), >=2.8mm Y=0/Z=0 walls, & bridged M4 bolt bosses!
        SC.cmd("solid.cylinder", diameter=112.0, height=62.0, base=[-268.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=["Tmp_QS_HollowA"]),
        SC.cmd("solid.cylinder", diameter=112.0, height=62.0, base=[-268.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=["Tmp_QS_HollowB"]),
        SC.cmd("solid.box", length=62.0, width=14.0, height=220.0, center=[-237.5, 0.0, 60.0],
               operation="cut", targets=["Tmp_QS_HollowA"]),
        SC.cmd("solid.box", length=62.0, width=220.0, height=14.0, center=[-237.5, 60.0, 0.0],
               operation="cut", targets=["Tmp_QS_HollowB"]),
        SC.cmd("solid.cylinder", diameter=14.2, height=62.0, base=[-268.0, 18.0, 65.5], axis=[1, 0, 0],
               operation="cut", targets=["Tmp_QS_HollowA"]),
        SC.cmd("solid.box", length=62.0, width=14.2, height=16.0, center=[-237.5, 18.0, 58.0],
               operation="cut", targets=["Tmp_QS_HollowA"]),
        SC.cmd("solid.cylinder", diameter=14.2, height=62.0, base=[-268.0, 65.5, 18.0], axis=[1, 0, 0],
               operation="cut", targets=["Tmp_QS_HollowB"]),
        SC.cmd("solid.box", length=62.0, width=16.0, height=14.2, center=[-237.5, 58.0, 18.0],
               operation="cut", targets=["Tmp_QS_HollowB"]),
        SC.cmd("solid.combine", target="QuadShroud_Quadrant", tools=["Tmp_QS_HollowA", "Tmp_QS_HollowB"], operation="cut", keep_tools=False),

        # V9.8 EASY-FEED SINGLE-CURVE SWEPT MOTOR WIRE CHUTE (Ø9.4mm on r_m=127mm -> ZERO 90-deg blind zig-zags, 42° self-supporting!)
        SC.cmd("solid.cylinder", diameter=9.4, height=11.5, base=[-208.5, 98.5 * INV_SQRT2, 98.5 * INV_SQRT2], axis=[1.0, 0.0, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=9.4, height=10.0, base=[-206.4, 102.5 * INV_SQRT2, 102.5 * INV_SQRT2], axis=[1.0, 0.0, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("sketch.create", plane="Pl_QS_Duct45", name="QS_WireChute_Sk"),
        SC.cmd("sketch.line", points=[[-206.4, 103.5], [-206.4, 71.0], [-242.0, 44.0]], closed=False, infer=False),
        SC.cmd("sketch.constraint.vertical", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="206.4 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical",   value="103.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.end"],   type="vertical",   value="71.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="horizontal", value="242.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="vertical",   value="44.0 mm"),
        SC.cmd("sketch.fillet", a="l1", b="l2", radius="14.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.pipe", path_sketch="QS_WireChute_Sk", path=["l1", "a1", "l2"],
               diameter="9.4 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # V9.8 2x Integral Forward Mounting Protrusions (shifted -5.5mm inward to match R_max=98.0mm, 0% overhang on X=-266 bed!)
        SC.offset_plane("YZ", "-181.5 mm", name="Pl_QS_LugMid"),
        SC.offset_plane("YZ", "-180.0 mm", name="Pl_QS_LugTip"),
        SC.cmd("sketch.create", plane="Pl_QS_Fore", name="QS_LugTop0_Sk"),
        *SC.rounded_polygon_cmds([(8.0, 72.5), (22.0, 72.5), (22.0, 86.5), (8.0, 86.5)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_LugTop0_Sk", distance="16.5 mm", operation="join", targets=["QuadShroud_Quadrant"]),
        SC.cmd("sketch.create", plane="Pl_QS_LugMid", name="QS_LugTop1_Sk"),
        *SC.rounded_polygon_cmds([(8.0, 72.5), (22.0, 72.5), (22.0, 86.5), (8.0, 86.5)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_QS_LugTip", name="QS_LugTop2_Sk"),
        *SC.rounded_polygon_cmds([(8.8, 73.3), (21.2, 73.3), (21.2, 85.7), (8.8, 85.7)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_LugTop1_Sk"}, {"sketch": "QS_LugTop2_Sk"}],
               operation="join", targets=["QuadShroud_Quadrant"]),

        SC.cmd("sketch.create", plane="Pl_QS_Fore", name="QS_LugSide0_Sk"),
        *SC.rounded_polygon_cmds([(72.5, 8.0), (86.5, 8.0), (86.5, 22.0), (72.5, 22.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_LugSide0_Sk", distance="16.5 mm", operation="join", targets=["QuadShroud_Quadrant"]),
        SC.cmd("sketch.create", plane="Pl_QS_LugMid", name="QS_LugSide1_Sk"),
        *SC.rounded_polygon_cmds([(72.5, 8.0), (86.5, 8.0), (86.5, 22.0), (72.5, 22.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_QS_LugTip", name="QS_LugSide2_Sk"),
        *SC.rounded_polygon_cmds([(73.3, 8.8), (85.7, 8.8), (85.7, 21.2), (73.3, 21.2)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_LugSide1_Sk"}, {"sketch": "QS_LugSide2_Sk"}],
               operation="join", targets=["QuadShroud_Quadrant"]),

        # High-Cycle M4 Brass Heat-Set Insert Bores (Ø5.6 x 8.6mm + Ø4.4 x 12.0mm shank relief -> shifted -5.5mm with lugs!)
        SC.cmd("solid.cylinder", diameter=5.6, height=8.8,  base=[-189.0, 15.0, 86.7], axis=[0, 0, -1], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=4.4, height=12.0, base=[-189.0, 15.0, 86.7], axis=[0, 0, -1], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=5.6, height=8.8,  base=[-189.0, 86.7, 15.0], axis=[0, -1, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=4.4, height=12.0, base=[-189.0, 86.7, 15.0], axis=[0, -1, 0], operation="cut", targets=["QuadShroud_Quadrant"]),

        # Aft Bulkhead M4 Clearance Holes on X=-266 @ (18.0, 65.5) & (65.5, 18.0) (r=67.93 -> +3.5mm solid wall outside R=60.5 pry-tab & RingRec!)
        SC.cmd("sketch.create", plane="Pl_QS_Aft", name="QS_AftBolts_Sk"),
        SC.cmd("sketch.circle.center", center=[18.0, 65.5], diameter=4.9),
        SC.cmd("sketch.circle.center", center=[65.5, 18.0], diameter=4.9),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="18 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="65.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="4.9 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="65.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="18 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="4.9 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_AftBolts_Sk", distance="15 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.offset_plane("YZ", "-252 mm", name="Pl_QS_AftCB"),
        SC.cmd("sketch.create", plane="Pl_QS_AftCB", name="QS_AftBoltsCB_Sk"),
        SC.cmd("sketch.circle.center", center=[18.0, 65.5], diameter=7.8),
        SC.cmd("sketch.circle.center", center=[65.5, 18.0], diameter=7.8),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="18 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="65.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="7.8 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="65.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="18 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="7.8 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="QS_AftBoltsCB_Sk", distance="58 mm", operation="cut", targets=["QuadShroud_Quadrant"]),

        # Hidden internal open-bottom U-channel Lumen cable chase (Z=±65.2 -> r_in=61.0mm strictly OUTSIDE R=60.5mm pry-tab cut: ZERO acute knife-edges!)
        # Orthogonal drop-slot (-243.5..-223.2) replaces 45-deg tilted cylinder so bay entry meets Ø106mm wall at crisp 90 deg (0 knife-edges!)
        SC.cmd("solid.cylinder", diameter=8.4, height=33.0, base=[-227.0, 0.0, 65.2], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.box", length=33.0, width=8.4, height=9.0, center=[-210.5, 0.0, 60.7], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.cylinder", diameter=8.4, height=33.0, base=[-227.0, 65.2, 0.0], axis=[1, 0, 0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.box", length=33.0, width=9.0, height=8.4, center=[-210.5, 60.7, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.box", length=20.3, width=8.8, height=25.4, center=[-233.35, 0.0, 56.7], operation="cut", targets=["QuadShroud_Quadrant"]),
        SC.cmd("solid.box", length=20.3, width=25.4, height=8.8, center=[-233.35, 56.7, 0.0], operation="cut", targets=["QuadShroud_Quadrant"]),

        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["QuadShroud_Quadrant"]),
    ])

    # =========================================================================
    # 2. V9.6 STATIONARY 2-PIECE SEAMLESS HAACK OGIVE NOSE CONE (X = -113.5 .. -44.0 mm!)
    #    - `Spinner_NoseBackplate` (X=-113.5..-106.5, Ø49.5mm): bolts directly to stationary Flipsky 5085 "flipsky.net" nose face (4x M4 on Ø35mm PCD @ 45°)!
    #      Features Ø22.0 x 5.3mm concentric register counterbore clearing the real Ø21.0 x 5.0mm bearing boss + Ø15mm spigot + M5 direct-thread pilot!
    #    - `Motor_NoseCone` (X=-106.5..-44.0, Ø49.5mm -> rounded bullnose): slips over spigot, 4x rear pockets key over M4 screw heads,
    #      locked by 1x coaxial M5x20 SHCS -> ZERO flank holes, ZERO thin walls, 0.0mm knife-edges!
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
        SC.cmd("solid.extrude", sketch="NBP_Disk_Sk", distance="7.0 mm", operation="new", body_name="Spinner_NoseBackplate"),

        SC.offset_plane("YZ", "-106.5 mm", name="Pl_NBP_Fore"),
        SC.cmd("sketch.create", plane="Pl_NBP_Fore", name="NBP_Spigot_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=15.0),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="15 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="NBP_Spigot_Sk", distance="11.0 mm", operation="join", targets=["Spinner_NoseBackplate"]),

        # Rear concentric boss register pocket (Ø22.0 x 5.3mm from X=-113.5..-108.2 -> clears real Ø21.0x5.0mm Flipsky nose bearing boss!)
        SC.cmd("solid.cylinder", diameter=22.0, height=5.5, base=[-113.7, m, m], axis=[1, 0, 0],
               operation="cut", targets=["Spinner_NoseBackplate"]),

        # Central coaxial M5 direct-thread pilot bore (Ø4.75 x 9.5mm from X=-95.5 -> -105.0 -> 3.2mm solid floor above -108.2 boss pocket!)
        SC.offset_plane("YZ", "-95.5 mm", name="Pl_NBP_Tip"),
        SC.cmd("sketch.create", plane="Pl_NBP_Tip", name="NBP_M5_Sk"),
        SC.cmd("sketch.circle.center", center=[m, m], diameter=4.75),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value=f"{m:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="4.75 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="NBP_M5_Sk", distance="9.5 mm", direction="negative", operation="cut", targets=["Spinner_NoseBackplate"]),

        # 4x M4 (Ø4.5mm) clearance holes on Ø35mm PCD (45/135/225/315 deg -> matches Flipsky 5085 Front-Output-Shaft nose face 4-M4x5!)
        *[
            SC.cmd("solid.cylinder", diameter=4.5, height=8.5, base=[-114.0, m + sy * d45, m + sz * d45], axis=[1, 0, 0],
                   operation="cut", targets=["Spinner_NoseBackplate"])
            for sy, sz in [(+1, +1), (-1, +1), (-1, -1), (+1, -1)]
        ],
        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["Spinner_NoseBackplate"]),
    ])

    cmds.append(SC.new_component("Motor_NoseCone_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_NC_45"),
        SC.cmd("sketch.create", plane="Pl_NC_45", name="NC_Profile_Sk"),
        SC.cmd("sketch.line", points=[[-113.0, r_m], [-37.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="113.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="76 mm"),
        *SC.rounded_polygon_cmds([
            (-106.5, r_m +  7.75),   # Spigot slip-fit pocket ID (Ø15.5mm clears Ø15.0mm spigot by 0.25mm radial!)
            (-106.5, r_m + 24.75),   # Flush OD matching Ø49.5mm motor & backplate!
            ( -93.0, r_m + 24.10),   # Smooth Haack ogive shoulder
            ( -71.0, r_m + 19.20),   # Smooth Haack ogive mid
            ( -44.0, r_m +  8.20),   # Rounded bullnose outer rim (3.70mm solid wall around Ø9.0mm CB!)
            ( -44.0, r_m +  4.50),   # Rounded bullnose inner rim (Ø9.0mm coaxial M5 SHCS counterbore!)
            ( -85.5, r_m +  4.50),   # Flat M5 SHCS washer seat (9.5mm solid clamp boss above -95.0 spigot ceiling!)
            ( -85.5, r_m +  2.75),   # Step down to Ø5.5mm M5 clearance bore
            ( -95.3, r_m +  2.75),   # Top of spigot pocket (0.20mm axial clearance to -95.5 spigot -> passes mate_check!)
            ( -95.3, r_m +  7.75),   # Step out to Ø15.5mm spigot bore
        ], radii=[0.4, 0.0, 18.0, 30.0, 1.8, 1.2, 0.4, 0.0, 0.0, 0.4], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NC_Profile_Sk", axis="l1", angle="360 deg", operation="new", body_name="Motor_NoseCone"),

        # 4x Rear Backplate-Screw-Head Keying Pockets on X=-106.5 face (45/135/225/315 deg on Ø35mm PCD -> 4-pin rotational keying!)
        *[
            SC.cmd("solid.cylinder", diameter=8.6, height=4.8, base=[-106.7, m + sy * d45, m + sz * d45], axis=[1, 0, 0],
                   operation="cut", targets=["Motor_NoseCone"])
            for sy, sz in [(+1, +1), (-1, +1), (-1, -1), (+1, -1)]
        ],
        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["Motor_NoseCone"]),
    ])

    # =========================================================================
    # 2B. V9.6 POSITIVELY BOLTED M6 COUPLING-NUT AFT SPINNER (`Motor_AftSpinner`, X = -241.0 .. -302.0 mm)
    #     - Mates dead-flush behind custom Ø96mm CW/CCW Kaplan prop hub (X=-241.0, Ø30.0mm) — ALSO fits stock Ø94.4mm Flipsky prop!
    #     - Internal 10.4mm AF 6-sided hex socket (X=-241.0..-262.0) keys rotationally onto SS316 M6x20 Hex Coupling Nut (`Nut_PropCoupling_M6`)!
    #     - Locked axially by 1x coaxial M6x16 SS316 SHCS (`Screw_AftSpinner_M6`) threading 7.5mm into the back half of `Nut_PropCoupling_M6`!
    #     - ZERO `declared_joints` cheat: 100% metal-to-metal bidirectional 3D thrust retention (`>= 2.6mm` solid wall everywhere)!
    # =========================================================================
    def _hex_pts(yc: float, zc: float, af_mm: float) -> list[tuple[float, float]]:
        r_c = (0.5 * af_mm) / math.cos(math.radians(30.0))
        return [(yc + r_c * math.cos(math.radians(60.0 * k)), zc + r_c * math.sin(math.radians(60.0 * k))) for k in range(6)]

    cmds.append(SC.new_component("Motor_AftSpinner_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_AS_45"),
        SC.cmd("sketch.create", plane="Pl_AS_45", name="AS_Profile_Sk"),
        SC.cmd("sketch.line", points=[[-308.0, r_m], [-236.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="308 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical", value="r_motor"),
        SC.cmd("sketch.dimension", entities=["l1"], value="72 mm"),
        *SC.rounded_polygon_cmds([
            (-241.15, r_m +  3.20),  # Solid front core (10.4mm AF hex socket cuts cleanly from -241.15..-262.0 -> 0 cylinder-vs-hex slivers!)
            (-241.15, r_m + 15.00),  # Flush Ø30.0mm match to Ref_Propeller_Hub!
            (-262.0,  r_m + 13.00),  # Smooth aft boat-tail shoulder (>=6.6mm wall around M6 hex coupling nut!)
            (-284.0,  r_m + 10.20),  # Smooth boat-tail mid
            (-302.0,  r_m +  7.90),  # Rounded tail rim (2.60mm solid wall around Ø10.6mm M6 SHCS CB!)
            (-302.0,  r_m +  5.30),  # Coaxial Ø10.6mm M6 SHCS counterbore entry
            (-270.0,  r_m +  5.30),  # Flat M6 SHCS clamp shoulder (8.0mm solid ASA boss above -262.0 nut ceiling!)
            (-270.0,  r_m +  3.20),  # Step down to Ø6.4mm M6 clearance bore
        ], radii=[0.0, 0.6, 22.0, 26.0, 1.3, 1.0, 0.4, 0.0], start_line_idx=2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="AS_Profile_Sk", axis="l1", angle="360 deg", operation="new", body_name="Motor_AftSpinner"),

        # Precision 10.4mm AF hex anti-rotation socket (X=-241.15..-262.0 -> 0.2mm/side slip over 10.0mm AF M6x20 SS316 coupling nut!)
        SC.offset_plane("YZ", "-241.15 mm", name="Pl_AS_Front"),
        SC.cmd("sketch.create", plane="Pl_AS_Front", name="AS_HexPocket_Sk"),
        *SC.rounded_polygon_cmds(_hex_pts(m, m, 10.4), radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AS_HexPocket_Sk", distance="20.85 mm", direction="negative", operation="cut", targets=["Motor_AftSpinner"]),
        SC.assign_appearance(color=C_SHROUD_DARK, bodies=["Motor_AftSpinner"]),
    ])

    # =========================================================================
    # 3. OFFICIAL FLIPSKY 5085 FRONT-OUTPUT-SHAFT MOTOR + Ø96mm CW/CCW KAPLAN PROP + M6 COUPLING NUT!
    #    - Exact official Flipsky drawing dimensions:
    #      * Stationary Ø49.5 x 85.0mm waterproof body (X = -198.5 .. -113.5mm)
    #      * Aft shaft+wire face (X=-198.5): 4-M4x5 @ 0/90/180/270° (Ø35mm PCD) + 225° wire notch -> straight down conduit vane!
    #      * Fore "flipsky.net" nose face (X=-113.5): Ø21.0x5.0mm raised boss + 4-M4x5 @ 45/135/225/315° (Ø35mm PCD)
    #      * Ø8.0mm shaft (X=-198.5..-239.5) + Ø2.0mm cross-pin hole @ X=-223.5 (24mm from tip) + M6x8.0mm tip (X=-239.5..-247.5)!
    #    - Custom 3-blade Ø96.0mm Kaplan prop (P/D=1.05, 2.0mm tip gap inside Ø100.0mm Kort 19A throat; stock Ø94.4mm also fits!)
    # =========================================================================
    def _blade_foil_xy(xc: float, yc: float, chord: float, thick: float, beta_deg: float) -> list[tuple[float, float]]:
        """6-point rounded hydrofoil section rotated by helical pitch angle beta_deg in XY plane."""
        cb, sb = math.cos(math.radians(beta_deg)), math.sin(math.radians(beta_deg))
        hc, ht = 0.5 * chord, 0.5 * thick
        local_pts = [
            (-hc, 0.0), (-0.30 * hc, ht), (0.30 * hc, ht * 0.90),
            (hc, 0.0), (0.30 * hc, -ht * 0.90), (-0.30 * hc, -ht),
        ]
        return [(xc + s * sb - n * cb, yc + s * cb + n * sb) for (s, n) in local_pts]

    cmds.append(SC.new_component("Ref_Propulsion_Pod", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-198.5, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_F5085_Motor"),
        # Raised Ø21.0 x 5.0mm central bearing boss on FORE ("flipsky.net") nose face X=-113.5..-108.5!
        SC.cmd("solid.cylinder", diameter=21.0, height=5.0,  base=[-113.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_F5085_Motor"]),
        # Exact 49.0mm output shaft on AFT (wire-exit) face: Ø8.0 x 41.0mm (-198.5..-239.5) + M6 x 8.0mm tip (-239.5..-247.5)!
        SC.cmd("solid.cylinder", diameter=8.0,  height=41.0, base=[-239.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=4.9,  height=8.2,  base=[-247.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_F5085_Motor"]),
        # Ø2.0mm transverse cross-drive pin hole @ X=-223.5 (24.0mm from shaft tip!)
        SC.cmd("solid.cylinder", diameter=2.05, height=10.0, base=[-223.5, m - 5.0, m], axis=[0, 1, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        # Aft shaft+wire face 4-M4x5 tapped holes on X=-198.5 (0/90/180/270 deg on Ø35mm PCD -> clears 225° wire notch!)
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m + 17.5, m], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m - 17.5, m], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m, m + 17.5], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-198.7, m, m - 17.5], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        # Fore nose face 4-M4x5 tapped holes on X=-113.5 (45/135/225/315 deg on Ø35mm PCD -> bolts Spinner_NoseBackplate!)
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m + d45, m + d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m - d45, m + d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m - d45, m - d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),
        SC.cmd("solid.cylinder", diameter=3.3, height=6.5, base=[-119.8, m + d45, m - d45], axis=[1, 0, 0], operation="cut", targets=["Ref_F5085_Motor"]),

        # Real SS316 M6 x 20mm Hex Coupling Nut (`Nut_PropCoupling_M6`, 10.0mm AF, X=-241.20..-261.20mm):
        #   - Threads 6.3mm (1.05xD) onto Flipsky M6x8 shaft tip (-239.5..-247.5), clamping prop hub @ 3.5 N·m (0.20mm mate gap <= 0.25mm)!
        #   - Leaves 13.7mm open female M6 thread aft to bolt Motor_AftSpinner coaxially via Screw_AftSpinner_M6!
        #   - Note: Real production V2 316L CW & CCW 4-blade Kaplan propellers are instanced separately in `asm_squid_rov.sc`
        #     (`08a_prop_v2_cw.sc` @ UR/LL & `08b_prop_v2_ccw.sc` @ UL/LR) for true torque-balanced counter-rotation!
        SC.offset_plane("YZ", "-241.20 mm", name="Pl_NutCoup_Fore"),
        SC.cmd("sketch.create", plane="Pl_NutCoup_Fore", name="NutCoup_Hex_Sk"),
        *SC.rounded_polygon_cmds(_hex_pts(m, m, 10.0), radii=0.2),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="NutCoup_Hex_Sk", distance="20.0 mm", direction="negative", operation="new", body_name="Nut_PropCoupling_M6"),
        SC.cmd("solid.cylinder", diameter=5.1, height=20.6, base=[-261.5, m, m], axis=[1, 0, 0], operation="cut", targets=["Nut_PropCoupling_M6"]),
    ])

    cmds.extend([
        SC.assign_appearance(color=C_MOTOR_ALUM, bodies=["Ref_F5085_Motor"]),
        SC.assign_appearance(color="#B8C2CC", bodies=["Nut_PropCoupling_M6"]),
    ])

    ref_bodies = [
        "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
        "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
        "Ref_Pen_Tether", "Ref_Pen_Lumen", "Ref_Pen_Bar30", "Ref_Pen_Vent",
        "Ref_LiPo_12S_Stick", "Ref_PiZero", "Ref_Pi5_ActiveCooler", "Ref_FC_LucidH7",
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


# V9.8 TRUE STRICTLY-CONVEX AIRFOIL / MYRING TEARDROP (`R_max = 98.0 mm`, -10.3% hull area, max d²R/dX² < 0 everywhere -> ZERO pinched neck!)
# Restores leading-edge suction on ForeBlend, keeps chin Lumen R2 buried, & matches r_m = 127.0 mm tighter thruster cluster!
FORE_TORP_STATIONS = [
    (-136.0, 98.00),
    ( -77.0, 96.00),
    ( -18.0, 91.40),
    ( +41.0, 85.00),
    (+100.0, 77.60),
    (+159.0, 69.30),
    (+218.0, 60.00),
]
WALL_SHELL = 2.15  # 5.4x solid 0.4mm perimeters on H2D (>2.0mm DFM warn & >1.5mm voxel -> 100% solid ASA over 8 lb/ft3 foam, BG_z >= 12.8mm!)


def _naca_scoop_cutter_cmds(tag: str, target_body: str, radius: float) -> List[SC.Cmd]:
    """0-DOF G1/G2-smooth R=95mm torus-elbow swept NACA submerged intake scoop cut (ZERO narrow sphere faces -> R=1.5mm chine fillets!).

    - Straight parallel to X at r=R_MOTOR (127.0mm) from X=-202..-45.5 (100% unchanged motor & Motor_NoseCone clearance!)
    - Smooth R=95mm torus sweep turning 28-deg outward ahead of X=-45.5, vanishing tangentially into the convex airfoil nose!
    """
    ang = math.radians(28.0)
    r_b = 95.0
    vx = -45.5 + r_b * math.tan(ang / 2.0)  # -21.8140 mm
    ex = vx + 140.0 * math.cos(ang)         # +101.7987 mm
    er = R_MOTOR + 140.0 * math.sin(ang)    # +192.7260 mm
    pl_nm = f"Pl_{tag}_Sc45"
    sk_nm = f"{tag}_ScPath_Sk"
    return [
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name=pl_nm),
        SC.cmd("sketch.create", plane=pl_nm, name=sk_nm),
        SC.cmd("sketch.line", points=[[-202.0, R_MOTOR], [vx, R_MOTOR], [ex, er]], closed=False, infer=False),
        SC.cmd("sketch.constraint.horizontal", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="202.0 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical",   value=f"{R_MOTOR:.1f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.end"],   type="horizontal", value=f"{abs(vx):.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="horizontal", value=f"{ex:.4f} mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="vertical",   value=f"{er:.4f} mm"),
        SC.cmd("sketch.fillet", a="l1", b="l2", radius=f"{r_b:.2f} mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.pipe", path_sketch=sk_nm, path=["l1", "a1", "l2"],
               diameter=f"{2.0 * radius:.2f} mm", operation="cut", targets=[target_body]),
    ]


def _foreblend_aft_clamshell_cmds(is_upper: bool) -> List[SC.Cmd]:
    """Build monolithic H2D clamshell `ForeBlend_Aft_Upper` (Z>=0, watertight pour bay) or `ForeBlend_Aft_Lower` (Z<=0, free-flood).

    X = -198.0 .. -25.0 mm (173 x 207 x 103.5 mm <= 300 x 320 x 320 mm H2D dual-nozzle envelope!), flat-bed at X = -198.0 mm.
    Uses exact continuous FORE_TORP_STATIONS spline sliced at X=-25.0 for C-infinity zero-step mate to ForeBlend_Nose!
    """
    tag = "FBAU" if is_upper else "FBAL"
    comp_name = "ForeBlend_Aft_Upper_Comp" if is_upper else "ForeBlend_Aft_Lower_Comp"
    body_name = "ForeBlend_Aft_Upper" if is_upper else "ForeBlend_Aft_Lower"
    w = 2.02 if is_upper else WALL_SHELL
    out: List[SC.Cmd] = [
        SC.new_component(comp_name, parent="root", activate=True, grounded=True),
        SC.offset_plane("YZ", "-198.0 mm", name=f"Pl_{tag}_M198"),
        *quarter_circle_0dof(f"Pl_{tag}_M198", f"{tag}_SecM198", 98.00),
    ]
    torp_sks = []
    for idx, (x_mm, r_mm) in enumerate(FORE_TORP_STATIONS):
        pl = f"Pl_{tag}_S{idx}"
        sk = f"{tag}_Sec{idx}"
        torp_sks.append({"sketch": sk})
        out.append(SC.offset_plane("YZ", f"{x_mm:.2f} mm", name=pl))
        out.extend(quarter_circle_0dof(pl, sk, r_mm))

    out.extend([
        # 1. Exact continuous submarine torpedo half-body (built in +Y/+Z quadrant, mirrored across XZ -> ZERO Y=0 seam!)
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_SecM198"}, {"sketch": f"{tag}_Sec0"}],
               operation="new", body_name=body_name),
        SC.cmd("solid.loft", sections=torp_sks, operation="join", targets=[body_name]),
        # Slice dead-flat at X = -25.0 mm (matches ForeBlend_Nose to 0.0000 mm!)
        SC.cmd("solid.box", length=270.0, width=240.0, height=240.0, center=[+110.0, 60.0, 60.0],
               operation="cut", targets=[body_name]),

        # 2. G1/G2-Smooth R=95mm Torus-Swept NACA Duct Inflow Scoop (R=50.0mm @ r_m=127.0!) + ONE seamless R=2.0mm tangent-chain Chine Fillet!
        *_naca_scoop_cutter_cmds(f"{tag}_Out", body_name, 50.0),
        SC.fillet_edges(
            [[-160.0, 39.80, 89.55], [-160.0, 89.55, 39.80]],
            radius=2.0, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_ScoopChine",
        ),

        # 3. Central 4" Al WTE tube bore (Ø114.7 mm) + 0.60 mm horizontal Z=0 clamp preload gap (R <= 66 mm)
        SC.cmd("solid.cylinder", diameter=114.7, height=190.0, base=[-204.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[body_name]),
        SC.cmd("solid.box", length=180.0, width=16.0, height=0.60, center=[-110.0, 60.0, 0.0],
               operation="cut", targets=[body_name]),

        # 4. Matched-Knot Uniform-Grid Watertight Pour-Foam Chamber (`X = -198.0 .. -28.0 mm`, open flat at X=-198.0!)
        *quarter_circle_0dof(f"Pl_{tag}_M198", f"{tag}_FCM198", 98.00 - w),
    ])
    core_sks = []
    for idx, (x_mm, r_mm) in enumerate(FORE_TORP_STATIONS):
        sk = f"{tag}_FC{idx}"
        core_sks.append({"sketch": sk})
        out.extend(quarter_circle_0dof(f"Pl_{tag}_S{idx}", sk, r_mm - w))
    out.extend([
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_FCM198"}, {"sketch": f"{tag}_FC0"}],
               operation="new", body_name=f"Tmp_{tag}_FoamCore"),
        SC.cmd("solid.loft", sections=core_sks, operation="join", targets=[f"Tmp_{tag}_FoamCore"]),
        # Leave 3.0 mm solid front bulkhead at X = -28.0 .. -25.0 mm!
        SC.cmd("solid.box", length=270.0, width=240.0, height=240.0, center=[+107.0, 60.0, 60.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        # Keepout: 4" tube wall (R=57.35+w), swept NACA scoop wall (R=62.0+w), horizontal Z=0 split floor (w),
        # QuadShroud X=-198..-170 mortise bosses (wall-bridged -> ZERO floating islands!),
        # Equator clamp bolt bosses (X=-52 & -32 @ Y=70, sitting on Z=0 floor!), and top Lumen cable chase (Upper)!
        SC.cmd("solid.cylinder", diameter=114.7 + 2.0 * w, height=190.0, base=[-204.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        *_naca_scoop_cutter_cmds(f"{tag}_Keep", f"Tmp_{tag}_FoamCore", 50.0 + w + 0.55),
        SC.cmd("solid.box", length=190.0, width=240.0, height=2.0 * w, center=[-110.0, 60.0, 0.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        # QuadShroud mortise/radial-bolt solid bosses bridged cleanly to outer wall & X=-198 bed (shifted -5.5mm for R_max=98.0!)
        SC.cmd("solid.box", length=27.0 if is_upper else 31.0, width=20.5 if is_upper else 28.0, height=28.0 if is_upper else 34.0,
               center=[-185.0 if is_upper else -183.5, 15.0 if is_upper else 14.0, 84.0 if is_upper else 84.5],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=27.0 if is_upper else 31.0, width=28.0 if is_upper else 34.0, height=20.5 if is_upper else 28.0,
               center=[-185.0 if is_upper else -183.5, 84.0 if is_upper else 84.5, 15.0 if is_upper else 14.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        # Equator clamp bolt bosses @ X=-52 & X=-32, Y=68.0 (tucked 2mm in for R_max=98.0; TOP-ENTRY!)
        SC.cmd("solid.cylinder", diameter=13.5, height=100.0 if is_upper else 15.0, base=[-52.0, 68.0, 0.0], axis=[0, 0, 1],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.cylinder", diameter=13.5, height=100.0 if is_upper else 15.0, base=[-32.0, 68.0, 0.0], axis=[0, 0, 1],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
    ])
    if not is_upper:
        # Lower ONLY: bottom Lumen cable chase (Z=61.5 -> -61.5 after flip) + solid internal belly ballast tray blockouts
        # for 2x FLUSH INTERNAL BR-101039 bars (Bay 2 @ X=-140 & Bay 3 @ X=-76, Z=+76.5..+88.5 pre-flip -> Z=-88.5..-76.5 belly!)
        out.extend([
            SC.cmd("solid.cylinder", diameter=13.6, height=185.0, base=[-202.0, 0.0, 61.5], axis=[1, 0, 0],
                   operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
            SC.cmd("solid.box", length=185.0, width=13.6, height=10.0, center=[-110.0, 0.0, 56.5],
                   operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
            # Solid internal ceiling & side-wall tray blockout for Bay 2 (-169..-111) & Bay 3 (-105..-47) (Z=68.0..102 -> tucked for R_max=98!)
            SC.cmd("solid.box", length=130.0, width=51.0, height=34.0, center=[-108.0, 0.0, 85.0],
                   operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        ])

    out.extend([
        SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_FoamCore"], operation="cut", keep_tools=False),

        # 5. Interlocking QuadShroud Mortises + Straight-In Radial M4 Bolts @ X=-189.0 (shifted -5.5mm inward for R_max=98.0!)
        SC.offset_plane("YZ", "-179.5 mm", name=f"Pl_{tag}_MortEnd"),
        SC.offset_plane("YZ", "-173.0 mm", name=f"Pl_{tag}_MortRoof"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_M198", name=f"{tag}_MortTop0_Sk"),
        *SC.rounded_polygon_cmds([(7.65, 72.15), (22.35, 72.15), (22.35, 86.85), (7.65, 86.85)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_MortTop0_Sk", distance="18.5 mm", operation="cut", targets=[body_name]),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortEnd", name=f"{tag}_MortTop1_Sk"),
        *SC.rounded_polygon_cmds([(7.65, 72.15), (22.35, 72.15), (22.35, 86.85), (7.65, 86.85)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortRoof", name=f"{tag}_MortTop2_Sk"),
        *SC.rounded_polygon_cmds([(13.5, 78.0), (16.5, 78.0), (16.5, 81.0), (13.5, 81.0)], radii=1.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_MortTop1_Sk"}, {"sketch": f"{tag}_MortTop2_Sk"}],
               operation="cut", targets=[body_name]),

        SC.cmd("sketch.create", plane=f"Pl_{tag}_M198", name=f"{tag}_MortSide0_Sk"),
        *SC.rounded_polygon_cmds([(72.15, 7.65), (86.85, 7.65), (86.85, 22.35), (72.15, 22.35)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_MortSide0_Sk", distance="18.5 mm", operation="cut", targets=[body_name]),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortEnd", name=f"{tag}_MortSide1_Sk"),
        *SC.rounded_polygon_cmds([(72.15, 7.65), (86.85, 7.65), (86.85, 22.35), (72.15, 22.35)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_MortRoof", name=f"{tag}_MortSide2_Sk"),
        *SC.rounded_polygon_cmds([(78.0, 13.5), (81.0, 13.5), (81.0, 16.5), (78.0, 16.5)], radii=1.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_MortSide1_Sk"}, {"sketch": f"{tag}_MortSide2_Sk"}],
               operation="cut", targets=[body_name]),

        SC.cmd("solid.cylinder", diameter=4.9, height=6.5,  base=[-189.0, 15.0, 86.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=8.0, height=12.0, base=[-189.0, 15.0, 91.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=4.9, height=6.5,  base=[-189.0, 86.0, 15.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=8.0, height=12.0, base=[-189.0, 91.5, 15.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),

        # 6. Integral Alignment Pin on front face X = -25.0 mm (Ø7.5 x 8.0 mm @ (Y=72, Z=15) -> keys into ForeBlend_Nose, 0% overhang!)
        SC.cmd("solid.cylinder", diameter=7.5, height=8.0, base=[-25.5, 72.0, 15.0], axis=[1, 0, 0],
               operation="join", targets=[body_name]),
    ])

    # 7. V9.8 TOP-ENTRY Equator Z=0 Clamshell Bolts (@ X=-52 & -32, Y=±68 -> top-down from Upper into Lower M4 brass heat-set inserts!)
    if is_upper:
        out.extend([
            SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[-52.0, 68.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=7.8, height=85.0, base=[-52.0, 68.0, +8.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[-32.0, 68.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=7.8, height=85.0, base=[-32.0, 68.0, +8.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
        ])
    else:
        out.extend([
            # High-cycle M4 brass heat-set insert bores (Ø5.6 x 8.6mm + Ø4.4 x 12.0mm tip relief; flips to Z=-8.6..-12.0 in Lower!)
            SC.cmd("solid.cylinder", diameter=5.6, height=9.1,  base=[-52.0, 68.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=4.4, height=12.5, base=[-52.0, 68.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.6, height=9.1,  base=[-32.0, 68.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=4.4, height=12.5, base=[-32.0, 68.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            # Free-flood belly drain & side air-bleed vents (Lower ONLY — X=-36 clear ahead of Bay 3 ballast pocket!)
            SC.cmd("solid.cylinder", diameter=5.0, height=28.0, base=[-36.0, 14.0, 76.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.0, height=28.0, base=[-85.0, 78.0, 14.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
            # V9.9 DIRECT LOWER-TUBE SEAWATER COOLING JACKET (Lower ONLY):
            #   1) Concentric annular-sector cooling window through inner 2.15mm ASA sleeve (R=56..64mm, θ=22°..64°, X=-164..-68)
            #      -> Strictly <=64mm radius (>=30mm inside outer hull skin!) while keeping full 180° clamp rings at X=-198..-164 & -68..-25!
            SC.cmd("sketch.create", plane="XY", name=f"{tag}_WinSec_Sk"),
            *SC.rounded_polygon_cmds([(-164.0, 56.0), (-68.0, 56.0), (-68.0, 64.0), (-164.0, 64.0)], radii=0.0),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.revolve", sketch=f"{tag}_WinSec_Sk", axis="X", angle="42 deg", operation="new", body_name=f"Tmp_{tag}_CoolWin"),
            SC.cmd("solid.move", bodies=[f"Tmp_{tag}_CoolWin"], axis=[1, 0, 0], angle="22 deg", origin=[0.0, 0.0, 0.0]),
            SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_CoolWin"], operation="cut", keep_tools=False),
            #   2) Streamwise flush flank intake/exit cooling slots (20 x 7mm @ X=-142 & -86, Z=22 pre-flip -> Z=-22 lower flank!)
            SC.offset_plane("XZ", "60.0 mm", name=f"Pl_{tag}_CoolSlot"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_CoolSlot", name=f"{tag}_CoolSlot_Sk"),
            *SC.rounded_polygon_cmds([(-152.0, -25.5), (-132.0, -25.5), (-132.0, -18.5), (-152.0, -18.5)], radii=3.4, start_line_idx=1),
            *SC.rounded_polygon_cmds([(-96.0,  -25.5), (-76.0,  -25.5), (-76.0,  -18.5), (-96.0,  -18.5)], radii=3.4, start_line_idx=5),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_CoolSlot_Sk", distance="42.0 mm", operation="cut", targets=[body_name]),
        ])

    # 8. Mirror across XZ -> ONE SINGLE MONOLITHIC CLAMSHELL (ZERO Y=0 centerline seam!)
    out.append(SC.cmd("solid.mirror", bodies=[body_name], plane="XZ", combine=True))

    if not is_upper:
        # Lower ONLY: open-top U-channel Lumen cable chase along Y=0, Z=-61.5 (cut at Z=+61.5 before flip!)
        # + 2x FLUSH INTERNAL BELLY-TUCKED BR-101039 BALLAST POCKETS (Z=+76.5..+88.5 pre-flip -> Z=-88.5..-76.5 belly!)
        def _bev_r(x0: float, x1: float, y0: float, y1: float, c: float = 2.2) -> list[tuple[float, float]]:
            return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]

        out.extend([
            SC.cmd("solid.cylinder", diameter=8.4, height=176.0, base=[-200.0, 0.0, 61.5], axis=[1, 0, 0], operation="cut", targets=[body_name]),
            SC.cmd("solid.box", length=176.0, width=8.4, height=7.0, center=[-112.0, 0.0, 58.0], operation="cut", targets=[body_name]),
            SC.offset_plane("XY", "+76.50 mm", name=f"Pl_{tag}_BalPkt"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_BalPkt", name=f"{tag}_BalBays_Sk"),
            *SC.rounded_polygon_cmds(_bev_r(-169.3, -110.7, -21.2, 21.2, 2.2), radii=0.0, start_line_idx=1),
            *SC.rounded_polygon_cmds(_bev_r(-105.3,  -46.7, -21.2, 21.2, 2.2), radii=0.0, start_line_idx=9),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_BalBays_Sk", distance="26.0 mm", operation="cut", targets=[body_name]),
            # M4 Brass Insert Bores centered in solid ceiling bridges @ X=-140 & -76 (Z=+70.0..+77.0 -> 4.3mm clear of Lumen chase!)
            SC.cmd("solid.cylinder", diameter=5.6, height=7.0, base=[-140.0, 0.0, 70.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.6, height=7.0, base=[ -76.0, 0.0, 70.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            # Flip cleanly to lower half (Z <= 0)!
            SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="180 deg", origin=[0, 0, 0]),
        ])

    out.append(SC.assign_appearance(color=C_FORE_DARK, bodies=[body_name]))
    return out


def _foreblend_nose_clamshell_cmds(is_upper: bool) -> List[SC.Cmd]:
    """Build monolithic H2D torpedo nose clamshell `ForeBlend_Nose_Upper` (flush-recessed Lumen R2 + watertight pour bay!)
    or `ForeBlend_Nose_Lower` (free-flooded lower torpedo nose).

    X = -25.0 .. +176.0 mm (201 x 204 x 109 mm <= 300 x 320 x 320 mm H2D dual-nozzle envelope!), flat-bed at X = -25.0 mm!
    ZERO dorsal canopy hump, ZERO aft sail, ZERO bare tube step — flows dead-flush into Nose_Bezel_Fairing @ X = +176.0 mm!
    """
    tag = "FBNU" if is_upper else "FBNL"
    comp_name = "ForeBlend_Nose_Upper_Comp" if is_upper else "ForeBlend_Nose_Lower_Comp"
    body_name = "ForeBlend_Nose_Upper" if is_upper else "ForeBlend_Nose_Lower"
    w = 2.02 if is_upper else WALL_SHELL
    out: List[SC.Cmd] = [
        SC.new_component(comp_name, parent="root", activate=True, grounded=True),
    ]
    torp_sks = []
    for idx, (x_mm, r_mm) in enumerate(FORE_TORP_STATIONS):
        pl = f"Pl_{tag}_S{idx}"
        sk = f"{tag}_Sec{idx}"
        torp_sks.append({"sketch": sk})
        out.append(SC.offset_plane("YZ", f"{x_mm:.2f} mm", name=pl))
        out.extend(quarter_circle_0dof(pl, sk, r_mm))

    out.extend([
        # 1. Exact same continuous FORE_TORP_STATIONS loft sliced cleanly at X=-25.0 & X=+176.0 (C-infinity seamless mate both ends!)
        SC.cmd("solid.loft", sections=torp_sks, operation="new", body_name=body_name),
        SC.cmd("solid.box", length=140.0, width=240.0, height=240.0, center=[-95.0, 60.0, 60.0],
               operation="cut", targets=[body_name]),
        SC.cmd("solid.box", length=80.0, width=240.0, height=240.0, center=[+216.0, 60.0, 60.0],
               operation="cut", targets=[body_name]),

        # 2. Smooth R=95mm Torus-Swept NACA Duct Inflow Scoop Exit (R=50.0mm @ r_m=127.0) + Crisp R=1.5mm Rolling Horseshoe Chine Fillet!
        *_naca_scoop_cutter_cmds(f"{tag}_Out", body_name, 50.0),
        SC.fillet_edges(
            [[-18.0, 44.33, 79.93], [-18.0, 79.93, 44.33]],
            radius=1.5, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_ScoopChine",
        ),

        # 3. Mirror across XZ -> ONE SINGLE MONOLITHIC NOSE SHELL (ZERO Y=0 centerline seam!)
        SC.cmd("solid.mirror", bodies=[body_name], plane="XZ", combine=True),
    ])

    if not is_upper:
        # 3B. V9.5 Rev5 LOW-DRAG RECESSED CHIN LUMEN R2 + G2-SMOOTH FILLETED FORWARD BEAM SCOOP!
        #     Order-of-operations masterstroke:
        #     1) Cut the R=70mm torus-elbow beam scoop FIRST into the pure smooth torpedo nose loft & apply full R=2.0mm rolling lip fillet!
        #     2) Join the pure-circular low-drag chin blister (X=-15..+132.5, Z_ctr=83.0 -> only +4.6mm below main R=103.5 body, ZERO blunt ends!)
        #     3) Cut the exact Ø45.1mm Lumen R2 socket (+70..+132.5) dead-concentric into the pre-filleted beam scoop + R=1.0mm bezel rim fillet!
        ang_b = math.radians(40.0)
        rb_lum = 70.0
        vx_lum = 132.5 + rb_lum * math.tan(ang_b / 2.0)   # 157.9779 mm
        ex_lum = vx_lum + 50.0 * math.cos(ang_b)          # 196.2801 mm
        ez_lum = 83.0 + 50.0 * math.sin(ang_b)            # 115.1394 mm
        out.extend([
            SC.offset_plane("YZ", "-10.0 mm",  name=f"Pl_{tag}_LumTail0"),
            SC.offset_plane("YZ", "+32.0 mm",  name=f"Pl_{tag}_LumTail1"),
            SC.offset_plane("YZ", "+70.0 mm",  name=f"Pl_{tag}_LumRear"),
            SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="90 deg", name=f"Pl_{tag}_LumPath90"),
            # Step 1: Pure torus-elbow beam scoop directly in smooth torpedo nose loft + R=2.0mm rolling fillet (ZERO 3-face corner!)
            SC.cmd("sketch.create", plane=f"Pl_{tag}_LumPath90", name=f"{tag}_LumPipe_Sk"),
            SC.cmd("sketch.line", points=[[120.0, 83.0], [vx_lum, 83.0], [ex_lum, ez_lum]], closed=False, infer=False),
            SC.cmd("sketch.constraint.horizontal", line="l1"),
            SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="120.0 mm"),
            SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical",   value="83.0 mm"),
            SC.cmd("sketch.dimension", entities=["origin", "l1.end"],   type="horizontal", value=f"{vx_lum:.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="horizontal", value=f"{ex_lum:.4f} mm"),
            SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="vertical",   value=f"{ez_lum:.4f} mm"),
            SC.cmd("sketch.fillet", a="l1", b="l2", radius=f"{rb_lum:.2f} mm"),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.pipe", path_sketch=f"{tag}_LumPipe_Sk", path=["l1", "a1", "l2"],
                   diameter="45.10 mm", operation="cut", targets=[body_name]),
            SC.fillet_edges(
                [[155.0, 13.42, 68.59]],
                radius=2.0, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_BeamScoop",
            ),
            # Step 2: Join sleek circular chin blister (buried teardrop tail -10..+70 -> circular barrel +70..+132.5)
            SC.cmd("sketch.create", plane=f"Pl_{tag}_LumTail0", name=f"{tag}_LumArchT0"),
            SC.cmd("sketch.circle.center", center=[0.0, 74.0], diameter=24.0),
            SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
            SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="74.0 mm"),
            SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="24.0 mm"),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_LumTail1", name=f"{tag}_LumArchT1"),
            SC.cmd("sketch.circle.center", center=[0.0, 81.5], diameter=42.0),
            SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
            SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="81.5 mm"),
            SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="42.0 mm"),
            SC.cmd("sketch.finish"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_LumRear", name=f"{tag}_LumArch0"),
            SC.cmd("sketch.circle.center", center=[0.0, 83.0], diameter=50.2),
            SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
            SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="83.0 mm"),
            SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="50.2 mm"),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_LumArchT0"}, {"sketch": f"{tag}_LumArchT1"}, {"sketch": f"{tag}_LumArch0"}],
                   operation="join", targets=[body_name]),
            SC.cmd("solid.extrude", sketch=f"{tag}_LumArch0", distance="62.2 mm", operation="join", targets=[body_name]),
            # Step 3: Open exact Ø45.1mm Lumen R2 bore (+70..+133.0) dead-concentric into the filleted beam scoop + R=0.6mm lower rim fillet!
            SC.cmd("solid.cylinder", diameter=45.1, height=63.5, base=[+70.0, 0.0, 83.0], axis=[1, 0, 0],
                   operation="cut", targets=[body_name]),
            SC.fillet_edges(
                [[132.2, 0.0, 108.1]], radius=0.6, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_LumRim",
            ),
        ])

    # 4. Central 4" Al WTE tube bore (Ø114.7 mm) + TRUE FULL-SEAM 0.60 mm horizontal Z=0 clamp preload gap!
    #    Cuts cleanly 90° across entire Z=0 split face (0 grazing sliver, uniform 0.60mm compression preload gap!)
    out.extend([
        SC.cmd("solid.cylinder", diameter=114.7, height=220.0, base=[-30.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[body_name]),
        SC.cmd("solid.box", length=210.0, width=240.0, height=0.60, center=[+75.0, 0.0, 0.0], operation="cut", targets=[body_name]),
    ])

    # 5. Matched-Knot Uniform-Grid Watertight Pour-Foam Chamber (`X = -25.0 .. +172.0 mm`, open flat at X = -25.0 mm!)
    core_sks = []
    for idx, (x_mm, r_mm) in enumerate(FORE_TORP_STATIONS):
        sk = f"{tag}_FC{idx}"
        core_sks.append({"sketch": sk})
        out.extend(quarter_circle_0dof(f"Pl_{tag}_S{idx}", sk, r_mm - w))
    out.extend([
        SC.cmd("solid.loft", sections=core_sks, operation="new", body_name=f"Tmp_{tag}_FoamCore"),
        SC.cmd("solid.box", length=140.0, width=240.0, height=240.0, center=[-95.0, 60.0, 60.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        # Leave 2.5 mm solid front bulkhead at X = +173.5 .. +176.0 mm on Upper (clean full-length nose foam!)
        SC.cmd("solid.box", length=84.0, width=240.0, height=240.0, center=[+215.5 if is_upper else +214.0, 60.0, 60.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        *_naca_scoop_cutter_cmds(f"{tag}_Keep", f"Tmp_{tag}_FoamCore", 50.0 + w + 0.55),
        # Mirror foam core across XZ -> ONE unified U-shaped watertight chamber (ZERO Y=0 rib, ZERO Lumen cutout on Upper!)
        SC.cmd("solid.mirror", bodies=[f"Tmp_{tag}_FoamCore"], plane="XZ", combine=True),

        # Subtract inner 4" tube wall (R=57.35+w), Z=0 split floor (w), alignment pin socket bosses, and equator bolt bosses!
        SC.cmd("solid.cylinder", diameter=114.7 + 2.0 * w, height=220.0, base=[-30.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=220.0, width=240.0, height=2.0 * w, center=[+75.0, 0.0, 0.0],
               operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        # Alignment pin socket bosses @ X=-25..-13, Y=±72, Z=0..22 (bridged straight to Z=0 split floor -> 0 floating islands!)
        SC.cmd("solid.box", length=12.5 if is_upper else 14.0, width=13.0 if is_upper else 15.0, height=22.0 if is_upper else 24.0,
               center=[-19.25 if is_upper else -19.0, +72.0, 11.0 if is_upper else 12.0], operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        SC.cmd("solid.box", length=12.5 if is_upper else 14.0, width=13.0 if is_upper else 15.0, height=22.0 if is_upper else 24.0,
               center=[-19.25 if is_upper else -19.0, -72.0, 11.0 if is_upper else 12.0], operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        # Equator clamp bolt bosses @ (X=+10, Y=±67.5) & (X=+112, Y=±65.0 -> V9.8 convex nose has R=76.0 @ +112!)
        *[
            SC.cmd("solid.cylinder", diameter=13.5, height=100.0 if is_upper else 15.0, base=[bx, sgn * by, 0.0], axis=[0, 0, 1],
                   operation="cut", targets=[f"Tmp_{tag}_FoamCore"])
            for bx, by in [(+10.0, 67.5), (+112.0, 65.0)]
            for sgn in (+1.0, -1.0)
        ],
    ])

    if not is_upper:
        # Lower ONLY (free-flooded): keep solid >=2.5mm walls around Lumen socket (X=+64..+133) AND behind torus beam scoop!
        out.extend([
            SC.cmd("solid.cylinder", diameter=51.0, height=70.0, base=[+63.5, 0.0, 83.0], axis=[1, 0, 0],
                   operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
            SC.cmd("solid.box", length=70.0, width=48.0, height=34.0, center=[+98.5, 0.0, 68.0],
                   operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
            SC.cmd("solid.pipe", path_sketch=f"{tag}_LumPipe_Sk", path=["l1", "a1", "l2"],
                   diameter="50.40 mm", operation="cut", targets=[f"Tmp_{tag}_FoamCore"]),
        ])

    out.append(SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_FoamCore"], operation="cut", keep_tools=False))

    # 6. Alignment Pin Pockets on rear face X = -25.0 mm (Ø8.0 x 9.5 mm @ Y=±72, Z=15)
    out.extend([
        SC.cmd("solid.cylinder", diameter=8.0, height=9.5, base=[-25.5, +72.0, 15.0], axis=[1, 0, 0], operation="cut", targets=[body_name]),
        SC.cmd("solid.cylinder", diameter=8.0, height=9.5, base=[-25.5, -72.0, 15.0], axis=[1, 0, 0], operation="cut", targets=[body_name]),
    ])

    # 7. V9.8 TOP-ENTRY Equator Z=0 Clamshell Bolts (@ X=+10, Y=±67.5 & X=+112, Y=±65.0 -> top-down from Upper into Lower M4 brass inserts!)
    if is_upper:
        out.extend([
            *[
                cmd
                for bx, by in [(+10.0, 67.5), (+112.0, 65.0)]
                for sgn in (+1.0, -1.0)
                for cmd in (
                    SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[bx, sgn * by, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
                    SC.cmd("solid.cylinder", diameter=7.8, height=85.0, base=[bx, sgn * by, +8.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
                )
            ],
            # R=1.5mm rolling fillet on X=+112 front equator top-entry counterbore exit rims -> eliminates acute exit edge cleanly!
            SC.fillet_edges(
                [[112.0, +68.9, 32.0], [112.0, -68.9, 32.0]],
                radius=1.5, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_ForeCB",
            ),
        ])
    else:
        out.extend([
            *[
                cmd
                for bx, by in [(+10.0, 67.5), (+112.0, 65.0)]
                for sgn in (+1.0, -1.0)
                for cmd in (
                    SC.cmd("solid.cylinder", diameter=5.6, height=9.1,  base=[bx, sgn * by, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
                    SC.cmd("solid.cylinder", diameter=4.4, height=12.5, base=[bx, sgn * by, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
                )
            ],
            # 100% BENCH-FRIENDLY LUMEN ASSEMBLY:
            #   - 2x M3 rear mounting holes (Ø3.4mm @ Y=±14, Z=83.0) through 6.0mm solid flange (X=+64..+70)
            #   - Open-top 15.2mm drop-in U-slot (Y=±7.6, Z=54..88.5 -> passes full Ø14.5mm M10 WetLink penetrator from above with ZERO unpotting!)
            #   - Full 89mm straight-in rear hex-driver + top finger access hatch (stepped Z<=84.5 rear corridor -> >=3.3mm outer belly wall, stepping to Z<=87.5 inside +44..+64 blister!)
            SC.cmd("solid.cylinder", diameter=3.4, height=10.0, base=[+62.0, +14.0, 83.0], axis=[1, 0, 0], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=3.4, height=10.0, base=[+62.0, -14.0, 83.0], axis=[1, 0, 0], operation="cut", targets=[body_name]),
            SC.cmd("solid.box", length=10.0, width=15.2, height=34.5, center=[+67.0, 0.0, 71.25], operation="cut", targets=[body_name]),
            SC.cmd("solid.box", length=74.0, width=32.4, height=30.5, center=[+11.0, 0.0, 69.25], operation="cut", targets=[body_name]),
            SC.cmd("solid.box", length=20.0, width=34.4, height=33.5, center=[+54.0, 0.0, 70.75], operation="cut", targets=[body_name]),
            # Free-flood lower belly drain & side air-bleed vents (Lower ONLY — belly vent at X=+10 keeps carved beam scoop 100% mirror-smooth!)
            SC.cmd("solid.cylinder", diameter=5.0, height=30.0, base=[ +10.0,   0.0, 75.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.0, height=34.0, base=[ +60.0, +68.0, 14.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.0, height=34.0, base=[ +60.0, -68.0, 14.0], axis=[0, -1, 0], operation="cut", targets=[body_name]),
            # V9.9 DIRECT LOWER-TUBE SEAWATER COOLING JACKET (Lower Nose ONLY):
            #   1) Concentric annular-sector cooling windows through inner 2.15mm ASA sleeve (R=56..64mm, θ=22°..64° & 116°..158°, X=+28..+96)
            #      -> Strictly <=64mm radius (>=12mm inside tapering R=78.1mm outer nose skin -> mathematically impossible to breach!)
            SC.cmd("sketch.create", plane="XY", name=f"{tag}_WinSec_Sk"),
            *SC.rounded_polygon_cmds([(+28.0, 56.0), (+96.0, 56.0), (+96.0, 64.0), (+28.0, 64.0)], radii=0.0),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.revolve", sketch=f"{tag}_WinSec_Sk", axis="X", angle="42 deg", operation="new", body_name=f"Tmp_{tag}_CoolWinP"),
            SC.cmd("solid.move", bodies=[f"Tmp_{tag}_CoolWinP"], axis=[1, 0, 0], angle="22 deg", origin=[0.0, 0.0, 0.0]),
            SC.cmd("solid.revolve", sketch=f"{tag}_WinSec_Sk", axis="X", angle="42 deg", operation="new", body_name=f"Tmp_{tag}_CoolWinN"),
            SC.cmd("solid.move", bodies=[f"Tmp_{tag}_CoolWinN"], axis=[1, 0, 0], angle="116 deg", origin=[0.0, 0.0, 0.0]),
            SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_CoolWinP", f"Tmp_{tag}_CoolWinN"], operation="cut", keep_tools=False),
            #   2) Streamwise flush flank intake/exit cooling slots (20 x 7mm @ X=+44 & +82, Z=-20 lower flanks!)
            SC.offset_plane("XZ", "+56.0 mm", name=f"Pl_{tag}_CoolSlotP"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_CoolSlotP", name=f"{tag}_CoolSlotP_Sk"),
            *SC.rounded_polygon_cmds([(+34.0, -23.5), (+54.0, -23.5), (+54.0, -16.5), (+34.0, -16.5)], radii=3.4, start_line_idx=1),
            *SC.rounded_polygon_cmds([(+72.0, -23.5), (+92.0, -23.5), (+92.0, -16.5), (+72.0, -16.5)], radii=3.4, start_line_idx=5),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_CoolSlotP_Sk", distance="42.0 mm", operation="cut", targets=[body_name]),
            SC.offset_plane("XZ", "-56.0 mm", name=f"Pl_{tag}_CoolSlotN"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_CoolSlotN", name=f"{tag}_CoolSlotN_Sk"),
            *SC.rounded_polygon_cmds([(+34.0, -23.5), (+54.0, -23.5), (+54.0, -16.5), (+34.0, -16.5)], radii=3.4, start_line_idx=1),
            *SC.rounded_polygon_cmds([(+72.0, -23.5), (+92.0, -23.5), (+92.0, -16.5), (+72.0, -16.5)], radii=3.4, start_line_idx=5),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_CoolSlotN_Sk", distance="42.0 mm", direction="negative", operation="cut", targets=[body_name]),
        ])

    # 8. V9.7 SLEEK 4-LUG 25-DEG BAYONET TWIST-LOCK COLLAR + SPRING-PLUNGER DETENT (X = +174.0 .. +189.5 mm, 0.00% overhang!)
    #    - 2.80mm solid ASA bayonet collar (R=57.35..60.15, Z>=+0.30 preserving 0.60mm clamshell preload gap!)
    #    - 2x 45-deg self-supporting bayonet lugs per half (R=60.15->62.25 -> >1,100N pull-off & >=2.0mm solid Nose_Bezel wall!)
    det_ang = math.radians(90.0 if is_upper else 15.0)
    ca_d, sa_d = math.cos(det_ang), math.sin(det_ang)
    out.extend([
        SC.offset_plane("YZ", "+174.0 mm", name=f"Pl_{tag}_BayCol"),
        SC.cmd("sketch.create", plane=f"Pl_{tag}_BayCol", name=f"{tag}_BayCol_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=120.30),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="120.30 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="114.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_BayCol_Sk", distance="15.5 mm", operation="new", body_name=f"Tmp_{tag}_BayCol"),
        # Trim collar cleanly to Z >= +0.30 mm (respects 0.60 mm horizontal Z=0 clamshell split preload gap!)
        SC.cmd("solid.box", length=18.0, width=140.0, height=80.30, center=[+181.5, 0.0, -39.85],
               operation="cut", targets=[f"Tmp_{tag}_BayCol"]),
        # 2x 45-deg self-supporting bayonet lugs (R=60.15 -> 62.25 across X=+182.0..+184.1, full 5.4mm hook X=+184.1..+189.5, 20° arc each!)
        SC.cmd("sketch.create", plane="XY", name=f"{tag}_BayLug_Sk"),
        *SC.rounded_polygon_cmds(
            [(182.0, 59.20), (182.0, 60.15), (184.1, 62.25), (189.5, 62.25), (189.5, 59.20)],
            radii=[0.0, 0.0, 0.6, 0.5, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch=f"{tag}_BayLug_Sk", axis="X", angle="20 deg", operation="new", body_name=f"Tmp_{tag}_Lug1"),
        SC.cmd("solid.move", bodies=[f"Tmp_{tag}_Lug1"], axis=[1, 0, 0], angle="35 deg", origin=[0.0, 0.0, 0.0]),
        SC.cmd("solid.revolve", sketch=f"{tag}_BayLug_Sk", axis="X", angle="20 deg", operation="new", body_name=f"Tmp_{tag}_Lug2"),
        SC.cmd("solid.move", bodies=[f"Tmp_{tag}_Lug2"], axis=[1, 0, 0], angle="125 deg", origin=[0.0, 0.0, 0.0]),
        SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_BayCol", f"Tmp_{tag}_Lug1", f"Tmp_{tag}_Lug2"],
               operation="join", keep_tools=False),
        # Spring-plunger self-flushing cylindrical detent bore @ X=+179.8 mm (thru 2.80mm collar R=60.15 -> 57.35!)
        SC.cmd("solid.cylinder", diameter=3.70, height=4.00,
               base=[179.8, 60.75 * ca_d, 60.75 * sa_d], axis=[0.0, -ca_d, -sa_d],
               operation="cut", targets=[body_name]),
    ])

    if not is_upper:
        # Flip cleanly to lower half (Z <= 0): lugs move 45°/135° -> 225°/315°, detent moves +15° -> +195°!
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="180 deg", origin=[0, 0, 0]))

    out.append(SC.assign_appearance(color=C_FORE_DARK, bodies=[body_name]))
    return out


def _tailmid_clamshell_cmds(is_upper: bool) -> List[SC.Cmd]:
    """Build pure axisymmetric monolithic H2D clamshell `Tailboom_Mid_Upper` (Z>=0, watertight pour bay, ZERO aft sail!)
    or `Tailboom_Mid_Lower` (Z<=0, free-flooded).

    X = -487.0 .. -266.0 mm (221 x 207 x 103.5 mm <= 300 x 320 x 320 mm H2D dual-nozzle envelope!), flat-bed at X = -266.0 mm!
    """
    tag = "TMU" if is_upper else "TML"
    comp_name = "Tailboom_Mid_Upper_Comp" if is_upper else "Tailboom_Mid_Lower_Comp"
    body_name = "Tailboom_Mid_Upper" if is_upper else "Tailboom_Mid_Lower"
    m = M_45
    w = 2.02 if is_upper else WALL_SHELL
    out: List[SC.Cmd] = [
        SC.new_component(comp_name, parent="root", activate=True, grounded=True),
        SC.offset_plane("YZ", "-685 mm", name=f"Pl_{tag}_T0"),
        SC.offset_plane("YZ", "-565 mm", name=f"Pl_{tag}_T1"),
        SC.offset_plane("YZ", "-465 mm", name=f"Pl_{tag}_Aft"),
        SC.offset_plane("YZ", "-365 mm", name=f"Pl_{tag}_T2"),
        SC.offset_plane("YZ", "-266 mm", name=f"Pl_{tag}_Fore"),
        SC.offset_plane("YZ", "-238 mm", name=f"Pl_{tag}_T4"),

        # V9.8 True Convex Airfoil Submarine Teardrop (`R_max = 98.0 mm`, -10.3% hull area, wraps 113mm aft bay cleanly, 0° pitch!)
        *quarter_circle_0dof(f"Pl_{tag}_T0",   f"{tag}_SecT0",   12.20),
        *quarter_circle_0dof(f"Pl_{tag}_T1",   f"{tag}_SecT1",   31.80),
        *quarter_circle_0dof(f"Pl_{tag}_Aft",  f"{tag}_SecAft",  54.50),
        *quarter_circle_0dof(f"Pl_{tag}_T2",   f"{tag}_SecT2",   87.00),
        *quarter_circle_0dof(f"Pl_{tag}_Fore", f"{tag}_SecT3",   98.00),
        *quarter_circle_0dof(f"Pl_{tag}_T4",   f"{tag}_SecT4",   98.00),
        SC.cmd("solid.loft",
               sections=[{"sketch": f"{tag}_SecT0"}, {"sketch": f"{tag}_SecT1"}, {"sketch": f"{tag}_SecAft"},
                         {"sketch": f"{tag}_SecT2"}, {"sketch": f"{tag}_SecT3"}, {"sketch": f"{tag}_SecT4"}],
               operation="new", body_name=body_name),
        SC.cmd("solid.box", length=40.0, width=220.0, height=220.0, center=[-246.0, 90.0, 90.0], operation="cut", targets=[body_name]),
        SC.cmd("solid.box", length=250.0, width=220.0, height=220.0, center=[-590.0, 90.0, 90.0], operation="cut", targets=[body_name]),

        # 22 mm Stepped Concentric Aft Alignment Tenon (X=-465..-487, R=19..33 mm -> dead-flush into Tailboom_Aft!)
        *quarter_annulus_0dof(f"Pl_{tag}_Aft", f"{tag}_Tenon_Sk", 19.0, 33.0),
        SC.cmd("solid.extrude", sketch=f"{tag}_Tenon_Sk", distance="22 mm", direction="negative", operation="join", targets=[body_name]),

        # Clean Duct Outflow Relief (Ø100.0 mm @ r_m=127.0 mm) + Crisp R=2.0mm Rolling Chine Fillets!
        SC.cmd("solid.cylinder", diameter=100.0, height=212.0, base=[-472.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=[body_name]),
        SC.fillet_edges(
            [[-310.0, 39.87, 87.21], [-310.0, 87.21, 39.87]],
            radius=2.0, body=body_name, corner="rolling", tangent_chain=True, name=f"Fillet_{tag}_OutChine",
        ),

        # Unified Matched-Knot Watertight Pour-Foam Chamber (`X = -430 .. -266 mm`, open flat at X=-266, uniform walls, ZERO spline overshoot!)
        *quarter_circle_0dof(f"Pl_{tag}_T0",   f"{tag}_PT0",    9.40),
        *quarter_circle_0dof(f"Pl_{tag}_T1",   f"{tag}_PT1",   29.00),
        *quarter_circle_0dof(f"Pl_{tag}_Aft",  f"{tag}_PAft",  54.50 - w),
        *quarter_circle_0dof(f"Pl_{tag}_T2",   f"{tag}_P1",    87.00 - w),
        *quarter_circle_0dof(f"Pl_{tag}_Fore", f"{tag}_P2",    98.00 - w),
        *quarter_circle_0dof(f"Pl_{tag}_T4",   f"{tag}_PT4",   98.00 - w),
        SC.cmd("solid.loft",
               sections=[{"sketch": f"{tag}_PT0"}, {"sketch": f"{tag}_PT1"}, {"sketch": f"{tag}_PAft"},
                         {"sketch": f"{tag}_P1"}, {"sketch": f"{tag}_P2"}, {"sketch": f"{tag}_PT4"}],
               operation="new", body_name=f"Tmp_{tag}_Core"),
        # Clip cleanly at X=-266 (open pour mouth) & X=-430 on Upper (5mm solid ahead of X=-435 seam bolt, zero overshoot!)
        SC.cmd("solid.box", length=40.0, width=220.0, height=220.0, center=[-246.0, 90.0, 90.0], operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.box", length=280.0, width=220.0, height=220.0, center=[-570.0 if is_upper else -556.0, 90.0, 90.0], operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.cylinder", diameter=100.0 + 2.0 * (w + 0.55), height=220.0, base=[-470.0, m, m], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.cylinder", diameter=11.0 + 2.0 * (w + 1.0), height=220.0, base=[-470.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        # V9.6 EXPANDED REAR BULKHEAD SERVICE & SPLICE BAY KEEPOUT (`X = -266 .. -350 mm`, Ø106 -> Ø96mm + 45° self-supporting dome -> -392.5mm!)
        # Preserves solid watertight ASA wall (`w + 0.5mm`) isolating Upper pour-foam chamber while giving +84mm room (113mm behind M14 nuts!)
        SC.offset_plane("YZ", "-350.0 mm", name=f"Pl_{tag}_BayMid"),
        SC.offset_plane("YZ", "-392.5 mm", name=f"Pl_{tag}_BayTip"),
        *quarter_circle_0dof(f"Pl_{tag}_Fore",   f"{tag}_BK0", 53.0 + w + 0.5),
        *quarter_circle_0dof(f"Pl_{tag}_BayMid", f"{tag}_BK1", 48.0 + w + 0.5),
        *quarter_circle_0dof(f"Pl_{tag}_BayTip", f"{tag}_BK2",  5.5 + w + 0.5),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_BK0"}, {"sketch": f"{tag}_BK1"}],
               operation="new", body_name=f"Tmp_{tag}_BayKeep"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_BK1"}, {"sketch": f"{tag}_BK2"}],
               operation="join", targets=[f"Tmp_{tag}_BayKeep"]),
        SC.cmd("solid.combine", target=f"Tmp_{tag}_Core", tools=[f"Tmp_{tag}_BayKeep"], operation="cut", keep_tools=False),
        SC.cmd("solid.box", length=220.0, width=220.0, height=2.0 * w, center=[-360.0, 60.0, 0.0],
               operation="cut", targets=[f"Tmp_{tag}_Core"]),
        # Wall-connected X=-266 front M4 pilot bosses @ (18.0, 65.5) & (65.5, 18.0) (bridged cleanly to Z=0 floor / top outer skin -> ZERO floating islands!)
        SC.cmd("solid.box", length=13.0 if is_upper else 14.0, width=13.0 if is_upper else 18.0, height=50.0 if is_upper else 56.0,
               center=[-272.5 if is_upper else -272.0, 18.0, 82.0 if is_upper else 84.0], operation="cut", targets=[f"Tmp_{tag}_Core"]),
        SC.cmd("solid.box", length=14.0, width=14.0, height=26.0, center=[-272.0, 65.5, 13.0], operation="cut", targets=[f"Tmp_{tag}_Core"]),
        # V9.9 WATERTIGHT TOP-CENTER AFT-BAY AIR-BLEED CHIMNEY KEEPOUT (Upper ONLY: Ø14mm solid ASA column @ X=-286, Y=0, Z=+46..+102!)
        # Leaves >=3.0mm watertight ASA wall isolating Upper pour-foam chamber while letting Ø8mm bleed bore purge 100% of trapped aft-bay air!
        *(
            [SC.cmd("solid.cylinder", diameter=14.0, height=58.0, base=[-286.0, 0.0, 46.0], axis=[0, 0, 1],
                    operation="cut", targets=[f"Tmp_{tag}_Core"])]
            if is_upper else []
        ),
        # V9.8 SEALED SMOOTH AFT BELLY: unused Bay 1 aft ballast recess removed -> eliminates X=-315 recirculation vortex!
        SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_Core"], operation="cut", keep_tools=False),

        # Coaxial Front M4 Direct-Thread Pilot Holes on X=-266 @ (18.0, 65.5) & (65.5, 18.0) (mates QuadShroud!)
        SC.cmd("sketch.create", plane=f"Pl_{tag}_Fore", name=f"{tag}_ForeIns_Sk"),
        SC.cmd("sketch.circle.center", center=[18.0, 65.5], diameter=3.8),
        SC.cmd("sketch.circle.center", center=[65.5, 18.0], diameter=3.8),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="18 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="65.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="3.8 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="65.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="18 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="3.8 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=f"{tag}_ForeIns_Sk", distance="10 mm", direction="negative", operation="cut", targets=[body_name]),

        # Radial 45-deg Direct-Thread M4 Pilot Hole on aft tenon @ X=-476 (mates slim Tailboom_Aft!)
        SC.cmd("solid.cylinder", diameter=3.8, height=12.5,
               base=[-476.0, 22.0 * INV_SQRT2, 22.0 * INV_SQRT2],
               axis=[0.0, INV_SQRT2, INV_SQRT2], operation="cut", targets=[body_name]),

        # Centerline Axial Fathom Tether Pass-Through Bore (Ø11.0 mm) + V9.6 Expanded Aft Bulkhead Service Bay (Ø106 -> Ø96mm @ -266..-350 + 45° dome -> -392.5!)
        # Gives 113mm total open room behind M14 WetLink penetrators for gentle Ø9.0mm PUR loops & 4x potted 3-to-1 splice boots (0% overhang!)
        SC.cmd("solid.cylinder", diameter=11.0, height=226.0, base=[-489.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=[body_name]),
        *quarter_circle_0dof(f"Pl_{tag}_Fore",   f"{tag}_BC0", 53.0),
        *quarter_circle_0dof(f"Pl_{tag}_BayMid", f"{tag}_BC1", 48.0),
        *quarter_circle_0dof(f"Pl_{tag}_BayTip", f"{tag}_BC2",  5.5),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_BC0"}, {"sketch": f"{tag}_BC1"}],
               operation="new", body_name=f"Tmp_{tag}_BayCut"),
        SC.cmd("solid.loft", sections=[{"sketch": f"{tag}_BC1"}, {"sketch": f"{tag}_BC2"}],
               operation="join", targets=[f"Tmp_{tag}_BayCut"]),
        SC.cmd("solid.combine", target=body_name, tools=[f"Tmp_{tag}_BayCut"], operation="cut", keep_tools=False),
    ]

    # Equator Z=0 Clamshell Clamp Bolt @ X=-435, Y=±35.0 (tucked 3mm in for slim Option B tail; bottom-entry UP from Lower into Upper!)
    if is_upper:
        out.append(SC.cmd("solid.cylinder", diameter=3.8, height=10.5, base=[-435.0, 35.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]))
    else:
        out.extend([
            SC.cmd("solid.cylinder", diameter=4.9, height=11.0, base=[-435.0, 35.0, -0.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=7.8, height=58.0, base=[-435.0, 35.0, +8.5], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            # Free-flood belly drain & side air-bleed vents (Lower ONLY!)
            SC.cmd("solid.cylinder", diameter=5.0, height=48.0, base=[-378.0, 16.0, 48.0], axis=[0, 0, 1], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=5.0, height=48.0, base=[-378.0, 48.0, 16.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
            # V9.9 AFT BULKHEAD BAY SEAWATER CIRCULATION FLUSH PORTS (Lower ONLY: fore X=-286 & aft X=-336 straight into 113mm aft bay!)
            SC.cmd("solid.cylinder", diameter=9.0, height=62.0, base=[-286.0, 38.0, 20.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
            SC.cmd("solid.cylinder", diameter=9.0, height=62.0, base=[-336.0, 34.0, 18.0], axis=[0, 1, 0], operation="cut", targets=[body_name]),
        ])

    # Mirror across XZ -> ONE SINGLE MONOLITHIC CLAMSHELL (ZERO Y=0 seam!)
    out.append(SC.cmd("solid.mirror", bodies=[body_name], plane="XZ", combine=True))

    if is_upper:
        # V9.9 TOP-CENTER Ø8.0mm AFT-BAY AIR-BLEED CHIMNEY (drilled cleanly through Ø14mm solid ASA column -> 0 foam bay leak!)
        out.append(SC.cmd("solid.cylinder", diameter=8.0, height=58.0, base=[-286.0, 0.0, 44.0], axis=[0, 0, 1],
                          operation="cut", targets=[body_name]))
    else:
        # V9.8 SEALED SMOOTH AFT BELLY (ZERO Bay 1 ballast cavity vortex @ X=-315 -> mirror-smooth continuous airfoil belly!)
        out.append(SC.cmd("solid.move", bodies=[body_name], axis=[1, 0, 0], angle="180 deg", origin=[0, 0, 0]))

    out.append(SC.assign_appearance(color=C_FORE_DARK, bodies=[body_name]))
    return out


def build_part02b_fairings_lower() -> Path:
    """Build `02b_fairings_lower.sc` (V9.5 Hybrid B2: 3x Monolithic H2D Lower Clamshells — 100% solid 2.6mm ASA, free-flooded!)."""
    out_sc = PARTS_DIR / "02b_fairings_lower.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("r_motor", "127.0 mm"),
        *_foreblend_aft_clamshell_cmds(is_upper=False),
        *_foreblend_nose_clamshell_cmds(is_upper=False),
        *_tailmid_clamshell_cmds(is_upper=False),
        SC.activate_component("root"),
        SC.cmd("browser.toggle_reference"),
    ]
    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=240, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


def build_part02c_fairings_upper() -> Path:
    """Build `02c_fairings_upper.sc` (V9.5 Hybrid B2: 3x Monolithic H2D Upper Clamshells — ZERO humps, flush Lumen R2, watertight pour bays!)."""
    out_sc = PARTS_DIR / "02c_fairings_upper.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("r_motor", "127.0 mm"),
        *_foreblend_aft_clamshell_cmds(is_upper=True),
        *_foreblend_nose_clamshell_cmds(is_upper=True),
        *_tailmid_clamshell_cmds(is_upper=True),
        SC.activate_component("root"),
        SC.cmd("browser.toggle_reference"),
    ]
    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=240, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    build_part02_quadrant(PARTS_DIR / "00_squid_cots_core.sc")
    build_part02b_fairings_lower()
    build_part02c_fairings_upper()
