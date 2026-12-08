"""Project Squid V5 Visual Blockout — Continuous Sculpted Quad-Lobe Monocoque Shroud (ZERO Arms!).

Directly implements the user's red-pen architectural concept:
  - ZERO separate motor arms! All 4 Flipsky F5085 motors are pulled tight against the 4" tube
    (R_motor = 144 mm -> Y=Z=+-101.82 mm; only 14.85 mm solid structural wall between tube OD and
    Ø144 mm Kort-nozzle bore!).
  - ONE continuous, G1-tangent sculpted quad-lobe monocoque shroud (4x R=80mm duct lobes bridged by
    4x tangent R=36mm concave saddles on Top, Bottom, Port & Starboard -> 363.6 x 363.6 mm compact
    overall envelope; splits cleanly into 4 identical 182 x 182 x 178 mm quadrants for 256mm bed!).
  - Smooth forward-swept inter-duct fairing strakes blend the Top, Port, Starboard & Bottom saddles
    seamlessly forward onto the slim prismatic fuselage (X = -174 -> -72 mm), leaving 100% of all
    four Ø144mm Kort-nozzle intakes wide open!
  - Dead-spot buoyancy foam chambers enclosed right inside the Top Saddle + Port/Starboard Side
    Saddles (directly flanking & above the heavy aft motors!), while the Bottom Saddle stays hollow
    and free-flooding to raise CB_z well above CG_z!
  - Even slimmer 92mm-wide prismatic dorsal foam spine with 2x Blue Robotics Lumen R2 lights
    recessed FLUSH inside the angled leading prow (Y=+-21.5, Z=+84, X=+106..+185) + lower brow visor.
  - Tandem 12S dual Zeee 6S 8000mAh LiPos + Pi Zero / TBS Lucid H7 FC / AM32 4-in-1 ESC on upper sled
    deck + centered dome camera + sleek tapered faceted tailboom (X = -545..-268).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v5.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v5"

C_BODY_DARK   = "#22262C"
C_SHROUD_MID  = "#2B313A"
C_SPINE_CF    = "#181B1F"
C_SLED_SLATE  = "#3E4752"
C_ACRYLIC     = "#DCEAF7"
C_DOME        = "#E4F2FC"
C_ALUMINUM    = "#C0C7D0"
C_SPINNER     = "#D2D8E0"
C_MOTOR_CAN   = "#262B33"
C_LUMEN_BODY  = "#185FA8"
C_LUMEN_LENS  = "#4DABF7"
C_LIPO        = "#1B6EC2"
C_PCB         = "#1E7D45"
C_TETHER_ORG  = "#E85D04"
C_FOAM_YEL    = "#E9C46A"
C_PENETRATOR  = "#383D45"
C_PROP_CF     = "#15181C"


def _poly(pts: List[Tuple[float, float]], radii=0.0) -> List[SC.Cmd]:
    cmds = [SC.cmd("sketch.line", points=[[p[0], p[1]] for p in pts], closed=True, infer=False)]
    n = len(pts)
    rlist = [float(radii)] * n if isinstance(radii, (int, float)) else [float(r) for r in radii]
    for i, r in enumerate(rlist):
        if r > 0.05:
            a = f"l{n if i == 0 else i}"
            b = f"l{i + 1}"
            cmds.append(SC.cmd("sketch.fillet", a=a, b=b, radius=f"{r:.2f} mm"))
    return cmds


def _quad_lobe_quarter_sketch(plane: str, name: str, m: float, r_out: float, r_sad: float) -> List[SC.Cmd]:
    """Exact G1-tangent quarter profile (+Y >= 0, +Z >= 0) of the continuous 4-lobe monocoque shroud.

    In SolidCraft YZ plane: sketch x = world Y, sketch y = world Z!
    """
    dist_c = r_out + r_sad
    dz = math.sqrt(dist_c * dist_c - m * m)
    s_ctr = m + dz
    waist = s_ctr - r_sad
    t = r_out / dist_c
    t_small = m * (1.0 - t)
    t_large = m + dz * t

    # Trace CCW / closed quarter loop on (+Y, +Z):
    #   1) (0, 0) -> (waist, 0) along +Y
    #   2) Concave arc center=(s_ctr, 0), R=r_sad from (waist, 0) -> (t_large, t_small)  [CCW? center is to +Y, so going up-right is CW!]
    #   3) Convex lobe arc center=(m, m), R=r_out from (t_large, t_small) -> (t_small, t_large)  [CCW around (m,m)!]
    #   4) Concave arc center=(0, s_ctr), R=r_sad from (t_small, t_large) -> (0, waist)  [CW around (0,s_ctr)!]
    #   5) (0, waist) -> (0, 0) along +Z back to origin!
    return [
        SC.cmd("sketch.create", plane=plane, name=name),
        SC.cmd("sketch.line", points=[[0.0, 0.0], [waist, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[s_ctr, 0.0],
               start=[waist, 0.0], end=[t_large, t_small], clockwise=True, connect=True),
        SC.cmd("sketch.arc.center_point", center=[m, m],
               start=[t_large, t_small], end=[t_small, t_large], clockwise=False, connect=True),
        SC.cmd("sketch.arc.center_point", center=[0.0, s_ctr],
               start=[t_small, t_large], end=[0.0, waist], clockwise=True, connect=True),
        SC.cmd("sketch.line", points=[[0.0, waist], [0.0, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.constraint.coincident", a="l1.end", b="a1.start"),
        SC.cmd("sketch.constraint.coincident", a="a1.end", b="a2.start"),
        SC.cmd("sketch.constraint.coincident", a="a2.end", b="a3.start"),
        SC.cmd("sketch.constraint.coincident", a="a3.end", b="l2.start"),
        SC.cmd("sketch.constraint.coincident", a="l2.end", b="l1.start"),
        SC.cmd("sketch.finish"),
    ]


def build_blockout_v5() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 144.0
    m = r_m / math.sqrt(2.0)  # 101.8234 mm -> tight against Ø114.3 tube (14.85mm solid bridge, ZERO arms!)

    # ------------------------------------------------------------------
    # 1. Blue Robotics 4" x 400mm WTE (True 19.1mm locking pistons)
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Ref_WTE_Enclosure", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-200 mm", name="Pl_WTE_Rear"),
        SC.cmd("sketch.create", plane="Pl_WTE_Rear", name="Tube_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=101.6),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Tube_Sk", distance="400 mm", operation="new", body_name="Ref_WTE_Tube"),

        SC.offset_plane("YZ", "200 mm", name="Pl_WTE_Fore"),
        SC.cmd("sketch.create", plane="Pl_WTE_Fore", name="FlangeF_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=84.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="FlangeF_Sk", distance="18 mm", operation="new", body_name="Ref_WTE_Flange_Fore"),
        SC.offset_plane("YZ", "180.9 mm", name="Pl_WTE_PistF"),
        SC.cmd("sketch.create", plane="Pl_WTE_PistF", name="PistF_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=101.2),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=84.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PistF_Sk", distance="19.1 mm", operation="join", targets=["Ref_WTE_Flange_Fore"]),

        SC.cmd("sketch.create", plane="XY", name="Dome_Sk"),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[265.25, 0.0], end=[218.0, 47.25], connect=True),
        SC.cmd("sketch.line", points=[[218.0, 47.25], [218.0, 43.5]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[218.0, 43.5], end=[261.5, 0.0], clockwise=True, connect=True),
        SC.cmd("sketch.line", points=[[261.5, 0.0], [265.25, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Dome_Sk", axis="X", angle="360 deg", operation="new", body_name="Ref_WTE_Dome"),

        SC.offset_plane("YZ", "-218 mm", name="Pl_WTE_RearCap"),
        SC.cmd("sketch.create", plane="Pl_WTE_RearCap", name="RearCap_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.3),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="RearCap_Sk", distance="18 mm", operation="new", body_name="Ref_WTE_EndCap_Aft"),
        SC.offset_plane("YZ", "-200 mm", name="Pl_WTE_PistR"),
        SC.cmd("sketch.create", plane="Pl_WTE_PistR", name="PistR_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=101.2),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=84.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PistR_Sk", distance="19.1 mm", operation="join", targets=["Ref_WTE_EndCap_Aft"]),
    ])
    pen_specs = [
        ("Ref_Pen_M14_UR", 20.0, 23.0, +24.0, +24.0),
        ("Ref_Pen_M14_UL", 20.0, 23.0, -24.0, +24.0),
        ("Ref_Pen_M14_LL", 20.0, 23.0, -24.0, -24.0),
        ("Ref_Pen_M14_LR", 20.0, 23.0, +24.0, -24.0),
        ("Ref_Pen_Tether", 15.0, 20.0,   0.0, +34.0),
        ("Ref_Pen_LumenP", 15.0, 20.0, +34.0,   0.0),
        ("Ref_Pen_LumenS", 15.0, 20.0, -34.0,   0.0),
        ("Ref_Pen_Vent",   15.0, 18.0,   0.0, -34.0),
    ]
    pen_names = []
    for pname, pdia, plen, py, pz in pen_specs:
        pen_names.append(pname)
        cmds.append(SC.cmd("solid.cylinder", diameter=pdia, height=plen, base=[-218.2 - plen, py, pz], axis=[1, 0, 0], operation="new", body_name=pname))
    cmds.extend([
        SC.assign_appearance(color=C_ACRYLIC, opacity=0.22, bodies=["Ref_WTE_Tube"]),
        SC.assign_appearance(color=C_DOME, opacity=0.22, bodies=["Ref_WTE_Dome"]),
        SC.assign_appearance(color=C_ALUMINUM, bodies=["Ref_WTE_Flange_Fore", "Ref_WTE_EndCap_Aft"]),
        SC.assign_appearance(color=C_PENETRATOR, bodies=pen_names),
    ])

    # ------------------------------------------------------------------
    # 2. Internal 12S Dual-LiPo Layout + Upper-Deck Boards + Half-Mirrored Sled
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Ref_Electronics_12S", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("solid.box", length=6.0, width=32.0, height=32.0, center=[197.0, 0.0, 0.0], operation="new", body_name="Ref_Camera_USB"),
        SC.cmd("solid.cylinder", diameter=15.0, height=20.0, base=[200.0, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),
        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[+97.0, 0.0, -13.9], operation="new", body_name="Ref_LiPo_6S_Fore"),
        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[-97.0, 0.0, -13.9], operation="new", body_name="Ref_LiPo_6S_Aft"),
        SC.cmd("solid.box", length=65.0, width=30.0, height=8.0, center=[+85.0, 0.0, 22.0], operation="new", body_name="Ref_PiZero"),
        SC.cmd("solid.box", length=36.0, width=36.0, height=8.0, center=[-45.0, 0.0, 22.0], operation="new", body_name="Ref_FC_LucidH7"),
        SC.cmd("solid.box", length=45.0, width=45.0, height=10.0, center=[-125.0, 0.0, 23.0], operation="new", body_name="Ref_ESC_4in1"),
        SC.assign_appearance(color=C_LIPO, bodies=["Ref_LiPo_6S_Fore", "Ref_LiPo_6S_Aft"]),
        SC.assign_appearance(color=C_PCB, bodies=["Ref_PiZero", "Ref_FC_LucidH7", "Ref_ESC_4in1"]),
        SC.assign_appearance(color="#111317", bodies=["Ref_Camera_USB"]),
    ])

    cmds.append(SC.new_component("Blk_Internal_Sled", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-180.5 mm", name="Pl_Sled_Rear"),
        SC.cmd("sketch.create", plane="Pl_Sled_Rear", name="Sled_Half_Sk"),
        *_poly([(0.0, -44.0), (20.0, -44.0), (33.0, -37.0), (33.0, 18.0), (0.0, 18.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Sled_Half_Sk", distance="361 mm", operation="new", body_name="Blk_Sled_Main"),
        SC.cmd("solid.mirror", bodies=["Blk_Sled_Main"], plane="XZ", combine=True),
        SC.cmd("sketch.create", plane="XZ", name="Sled_Bay_Sk"),
        *_poly([(-182.0, -8.5), (182.0, -8.5), (182.0, 36.2), (-182.0, 36.2)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Sled_Bay_Sk", distance="80 mm", direction="symmetric", operation="cut", targets=["Blk_Sled_Main"]),
        SC.cmd("solid.box", length=14.0, width=40.0, height=40.0, center=[187.0, 0.0, 0.0], operation="join", targets=["Blk_Sled_Main"]),
        SC.assign_appearance(color=C_SLED_SLATE, bodies=["Blk_Sled_Main"]),
    ])

    # ------------------------------------------------------------------
    # 3. CONTINUOUS SCULPTED QUAD-LOBE MONOCOQUE SHROUD (ZERO ARMS!)
    #    - Quarter-modeled on (+Y, +Z), mirrored across XZ and XY -> ONE seamless 4-lobe cloverleaf!
    #    - Exact G1-tangent R=80mm lobes + R=36mm concave saddles (waist = 121.4mm, flush with dorsal spine!)
    #    - Spans X = -268..-174 (Kort-nozzle shroud with smooth bellmouth intake & tapered diffuser exit!)
    #    - Forward swept inter-duct fairing chines (X = -174 -> -80) blend Top, Port, Stbd, Bottom saddles
    #      smoothly onto the 4" fuselage while leaving 100% of all four Ø144mm intakes unobstructed!
    #    - Dead-spot buoyancy foam bays carved inside Top Saddle + Port & Stbd Side Saddles!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Monocoque_QuadShroud", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-268 mm", name="Pl_QS_Exit"),
        SC.offset_plane("YZ", "-244 mm", name="Pl_QS_AftMid"),
        SC.offset_plane("YZ", "-192 mm", name="Pl_QS_ForeMid"),
        SC.offset_plane("YZ", "-174 mm", name="Pl_QS_Inlet"),
        *_quad_lobe_quarter_sketch("Pl_QS_Exit",    "QS_S0", m, r_out=77.5, r_sad=38.5),
        *_quad_lobe_quarter_sketch("Pl_QS_AftMid",  "QS_S1", m, r_out=80.5, r_sad=35.5),
        *_quad_lobe_quarter_sketch("Pl_QS_ForeMid", "QS_S2", m, r_out=80.5, r_sad=35.5),
        *_quad_lobe_quarter_sketch("Pl_QS_Inlet",   "QS_S3", m, r_out=77.5, r_sad=38.5),
        # Piecewise linear loft across the 4 stations -> crisp Kort-nozzle taper with ZERO spline bulge!
        SC.cmd("solid.loft", sections=[{"sketch": "QS_S0"}, {"sketch": "QS_S1"}], operation="new", body_name="Blk_QuadShroud"),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_S1"}, {"sketch": "QS_S2"}], operation="join", targets=["Blk_QuadShroud"]),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_S2"}, {"sketch": "QS_S3"}], operation="join", targets=["Blk_QuadShroud"]),

        # Forward-Swept Side Saddle Blend Chine (tapers smoothly to a crisp chiseled wedge flush onto the 4" tube at X=-65!)
        SC.offset_plane("YZ", "-65 mm", name="Pl_QS_ForeBlend"),
        SC.cmd("sketch.create", plane="Pl_QS_Inlet", name="SideBlend0_Sk"),
        *_poly([(54.0, 0.0), (118.0, 0.0), (118.0, 18.0), (54.0, 26.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_QS_ForeBlend", name="SideBlend1_Sk"),
        *_poly([(54.0, 0.0), (58.0, 0.0), (58.0, 4.0), (54.0, 10.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "SideBlend0_Sk"}, {"sketch": "SideBlend1_Sk"}], operation="join", targets=["Blk_QuadShroud"]),

        # Carve smooth revolved Kort-nozzle bore in UR quarter (+Y, +Z) BEFORE mirroring -> mirrors to all 4 ducts cleanly!
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Duct_XY45"),
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="KortBore_Cut_Sk"),
        SC.cmd("sketch.line", points=[[-274.0, r_m], [-168.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-272.0, r_m],
            [-272.0, r_m + 74.0],
            [-268.0, r_m + 73.5],
            [-242.0, r_m + 72.0],
            [-190.0, r_m + 72.0],
            [-174.0, r_m + 75.5],
            [-170.0, r_m + 77.0],
            [-170.0, r_m],
        ], closed=True, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="KortBore_Cut_Sk", axis="l1", angle="360 deg", operation="cut", targets=["Blk_QuadShroud"]),

        # Add 3x streamlined stator struts + tight Ø58mm bullet-nose motor pod inside UR duct BEFORE mirroring!
        # Main inboard stator strut at 45 deg (short 42mm bridge straight from Ø114.3 tube wall to Ø58mm motor pod -> carries Ø12mm cable tunnel!)
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Stator45"),
        SC.offset_plane("Pl_Stator45", "58.0 mm", name="Pl_Stator_In"),
        SC.cmd("sketch.create", plane="Pl_Stator_In", name="StatorIn_Sk"),
        *_poly([(-214.0, 0.0), (-206.0, -8.5), (-186.0, -8.5), (-178.0, 0.0), (-186.0, 8.5), (-206.0, 8.5)], radii=1.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="StatorIn_Sk", distance="64 mm", operation="join", targets=["Blk_QuadShroud"]),
        # Two slim outer stator vanes (120 deg from inboard strut, 6mm thick x 34mm chord)
        SC.cmd("solid.box", length=34.0, width=6.0, height=52.0, center=[-196.0, m, m + 48.0], operation="new", body_name="Tmp_V1"),
        SC.cmd("solid.move", bodies=["Tmp_V1"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="75 deg"),
        SC.cmd("solid.box", length=34.0, width=6.0, height=52.0, center=[-196.0, m, m + 48.0], operation="new", body_name="Tmp_V2"),
        SC.cmd("solid.move", bodies=["Tmp_V2"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="-165 deg"),
        SC.cmd("solid.combine", target="Blk_QuadShroud", tools=["Tmp_V1", "Tmp_V2"], operation="join"),

        # Tight Ø58mm bullet-nose motor pod centered inside UR duct (motor can X=-217.5..-132.5, bullet tip X=-62)
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="NacPod_Rev_Sk"),
        SC.cmd("sketch.line", points=[[-220.0, r_m], [-55.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-217.5, r_m + 25.1],
            [-217.5, r_m + 29.0],
            [-130.0, r_m + 29.0],
            [ -98.0, r_m + 24.5],
            [ -74.0, r_m + 14.5],
            [ -60.0, r_m +  3.5],
            [ -60.0, r_m],
            [ -69.0, r_m],
            [ -94.0, r_m + 18.0],
            [-126.0, r_m + 21.0],
            [-126.0, r_m +  7.0],
            [-132.5, r_m +  7.0],
            [-132.5, r_m + 25.1],
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l3", b="l4", radius="30.0 mm"),
        SC.cmd("sketch.fillet", a="l4", b="l5", radius="26.0 mm"),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="14.0 mm"),
        SC.cmd("sketch.fillet", a="l6", b="l7", radius="3.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NacPod_Rev_Sk", axis="l1", angle="360 deg", operation="join", targets=["Blk_QuadShroud"]),

        # Carve Central 4" Tube Bore (Ø114.7mm, X=-200..-70) & Rear Penetrator Bay (Ø106mm, X=-244..-200)
        SC.cmd("solid.cylinder", diameter=114.7, height=140.0, base=[-200.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_QuadShroud"]),
        SC.cmd("solid.cylinder", diameter=106.0, height=46.0, base=[-244.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_QuadShroud"]),

        # Carve Dead-Spot Buoyancy Foam Pockets inside the Top Saddle (+Z) AND Side Saddle (+Y) of the quarter BEFORE mirroring!
        # Top Saddle dead spot (follows upper saddle flare up to Z=117 -> ~0.34 L high-Z buoyancy!)
        SC.offset_plane("YZ", "-262 mm", name="Pl_DeadFoam_Rear"),
        SC.cmd("sketch.create", plane="Pl_DeadFoam_Rear", name="TopDead_Sk"),
        *_poly([(0.0, 62.0), (24.0, 62.0), (26.0, 106.0), (34.0, 117.0), (0.0, 117.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="TopDead_Sk", distance="84 mm", operation="cut", targets=["Blk_QuadShroud"]),
        # Side Saddle dead spot (extending from X=-262 forward into the swept side fairing X=-95!)
        SC.cmd("sketch.create", plane="Pl_DeadFoam_Rear", name="SideDead_Sk"),
        *_poly([(62.0, 0.0), (115.0, 0.0), (115.0, 24.0), (62.0, 26.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SideDead_Sk", distance="84 mm", operation="cut", targets=["Blk_QuadShroud"]),
        # Swept forward side dead-spot foam cavity (X=-178..-95)
        SC.offset_plane("YZ", "-178 mm", name="Pl_SD_Mid"),
        SC.offset_plane("YZ", "-95 mm", name="Pl_SD_Fore"),
        SC.cmd("sketch.create", plane="Pl_SD_Mid", name="SD_Mid_Sk"),
        *_poly([(61.0, 0.0), (112.0, 0.0), (112.0, 16.0), (61.0, 22.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_SD_Fore", name="SD_Fore_Sk"),
        *_poly([(61.0, 0.0), (68.0, 0.0), (68.0, 7.0), (61.0, 11.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "SD_Mid_Sk"}, {"sketch": "SD_Fore_Sk"}], operation="cut", targets=["Blk_QuadShroud"]),

        # MIRROR QUARTER -> HALF (XZ) -> FULL CONTINUOUS 4-LOBE MONOCOQUE SHROUD (XY)!
        SC.cmd("solid.mirror", bodies=["Blk_QuadShroud"], plane="XZ", combine=True),
        SC.cmd("solid.mirror", bodies=["Blk_QuadShroud"], plane="XY", combine=True),

        # Visible Yellow Dead-Spot Foam Cores:
        #   - TOP Saddle Foam (+Z only -> high-Z buoyancy! Bottom saddle left hollow free-flooding!)
        #   - PORT & STBD Side Saddle Foam (full upper+mid side dead spots!)
        SC.cmd("solid.extrude", sketch="TopDead_Sk", distance="84 mm", operation="new", body_name="Foam_Shroud_TopSaddle"),
        SC.cmd("solid.mirror", bodies=["Foam_Shroud_TopSaddle"], plane="XZ", combine=True),

        SC.cmd("solid.extrude", sketch="SideDead_Sk", distance="84 mm", operation="new", body_name="Foam_Shroud_SideSaddles"),
        SC.cmd("solid.loft", sections=[{"sketch": "SD_Mid_Sk"}, {"sketch": "SD_Fore_Sk"}], operation="join", targets=["Foam_Shroud_SideSaddles"]),
        SC.cmd("solid.mirror", bodies=["Foam_Shroud_SideSaddles"], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=["Foam_Shroud_SideSaddles"], plane="XZ", combine=False),

        # 4x Flipsky F5085 Motors + Shrouded 140mm Props + Conical Silver Spinners
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-217.5, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_Motor_UR"),
        SC.cmd("solid.cylinder", diameter=8.0, height=26.0, base=[-243.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Motor_UR"], axis="X", count=4),

        SC.cmd("solid.cylinder", diameter=34.0, height=18.0, base=[-239.0, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_Prop_UR"),
        SC.cmd("solid.box", length=5.0, width=18.0, height=58.0, center=[-230.0, m, m + 41.0], operation="new", body_name="Ref_Blade_Tmp"),
        SC.cmd("solid.move", bodies=["Ref_Blade_Tmp"], axis=[0, 0, 1], origin=[-230.0, m, m], angle="22 deg"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Blade_Tmp"], axis={"origin": [0.0, m, m], "dir": [1, 0, 0]}, count=3),
        SC.cmd("solid.combine", target="Ref_Prop_UR", tools=["Ref_Blade_Tmp", "Ref_Blade_Tmp (2)", "Ref_Blade_Tmp (3)"], operation="join"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Prop_UR"], axis="X", count=4),

        SC.cmd("solid.cone", radius=17.0, top_radius=2.0, height=38.0, base=[-240.0, m, m], axis=[-1, 0, 0], operation="new", body_name="Ref_Spinner_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Spinner_UR"], axis="X", count=4),

        SC.assign_appearance(color=C_SHROUD_MID, bodies=["Blk_QuadShroud"]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Shroud_TopSaddle", "Foam_Shroud_SideSaddles", "Foam_Shroud_SideSaddles (2)"]),
    ])

    # ------------------------------------------------------------------
    # 4. ULTRA-SLIM PRISMATIC DORSAL FOAM SPINE (X = -174..+196) + FLUSH TWIN LUMEN R2 PROW
    #    - 92mm max width (Y=+-46mm), Z_top = +121.4mm (DEAD FLUSH with Top Concave Saddle of QuadShroud!)
    #    - Smoothly narrows over X=-78..-174 right into the Top Saddle valley between the 2 upper intakes
    #      -> ZERO blockage of the 4x Ø144mm Kort-nozzle intakes!
    #    - Twin Lumen R2 lights recessed FLUSH in the angled leading prow (Y=+-21.5, Z=+84, X=+106..+185)!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Prismatic_Dorsal_Spine", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-174 mm", name="Pl_DS_Rear"),
        SC.offset_plane("YZ", "-78 mm",  name="Pl_DS_Mid"),
        SC.offset_plane("YZ", "196 mm",  name="Pl_DS_Fore"),
        # Aft transition section at X=-174: narrows cleanly to Y=28mm so it clears the two upper Ø144mm intakes 100%!
        SC.cmd("sketch.create", plane="Pl_DS_Rear", name="DS_S0"),
        *_poly([(0.0, 54.0), (26.0, 54.0), (26.0, 121.4), (0.0, 121.4)], radii=0.0),
        SC.cmd("sketch.finish"),
        # Main razor-slim prismatic spine (X=-78..+196): 92mm wide (Y=46mm), 45-deg stealth bevel up to Y=26mm @ Z=121.4mm!
        SC.cmd("sketch.create", plane="Pl_DS_Mid", name="DS_S1"),
        *_poly([(0.0, 50.0), (46.0, 34.0), (46.0, 88.0), (26.0, 121.4), (0.0, 121.4)], radii=[0, 0, 2, 2, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_Fore", name="DS_S2"),
        *_poly([(0.0, 50.0), (46.0, 34.0), (46.0, 88.0), (26.0, 121.4), (0.0, 121.4)], radii=[0, 0, 2, 2, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DS_S0"}, {"sketch": "DS_S1"}], operation="new", body_name="Blk_Dorsal_Spine"),
        SC.cmd("solid.loft", sections=[{"sketch": "DS_S1"}, {"sketch": "DS_S2"}], operation="join", targets=["Blk_Dorsal_Spine"]),
        # Crisp chiseled stealth prow rake (cuts cleanly past X=+196 -> ZERO leftover edge sliver!)
        SC.cmd("sketch.create", plane="XZ", name="DS_ProwCut_Sk"),
        *_poly([(178.0, -132.0), (212.0, -132.0), (212.0, -52.0), (194.0, -52.0), (194.0, -68.0), (186.0, -110.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_ProwCut_Sk", distance="110 mm", direction="symmetric", operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Flush Lumen R2 Bore (+Y half @ Y=21.5, Z=84 -> mirrors to Port & Stbd!)
        SC.cmd("solid.cylinder", diameter=38.0, height=96.0, base=[106.0, 21.5, 84.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # 4" tube saddle bore
        SC.cmd("solid.cylinder", diameter=115.0, height=400.0, base=[-190.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Hollow Dorsal Buoyancy Foam Bay (X = -170..+102, fuller upper deck up to Z=117.5 -> ~1.30 L high-Z buoyancy!)
        SC.offset_plane("YZ", "-170 mm", name="Pl_DF_S0"),
        SC.offset_plane("YZ", "-76 mm",  name="Pl_DF_S1"),
        SC.offset_plane("YZ", "102 mm",  name="Pl_DF_S2"),
        SC.cmd("sketch.create", plane="Pl_DF_S0", name="DF_S0"),
        *_poly([(0.0, 60.0), (23.0, 60.0), (23.0, 117.5), (0.0, 117.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DF_S1", name="DF_S1"),
        *_poly([(0.0, 59.0), (43.0, 39.0), (43.0, 88.0), (25.0, 117.5), (0.0, 117.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DF_S2", name="DF_S2"),
        *_poly([(0.0, 59.0), (43.0, 39.0), (43.0, 88.0), (25.0, 117.5), (0.0, 117.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DF_S0"}, {"sketch": "DF_S1"}], operation="cut", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.loft", sections=[{"sketch": "DF_S1"}, {"sketch": "DF_S2"}], operation="cut", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Blk_Dorsal_Spine"], plane="XZ", combine=True),

        # Visible Yellow Dorsal Foam Core (carved cleanly around Ø121mm tube sleeve!)
        SC.cmd("solid.loft", sections=[{"sketch": "DF_S0"}, {"sketch": "DF_S1"}], operation="new", body_name="Foam_Dorsal_Spine"),
        SC.cmd("solid.loft", sections=[{"sketch": "DF_S1"}, {"sketch": "DF_S2"}], operation="join", targets=["Foam_Dorsal_Spine"]),
        SC.cmd("solid.cylinder", diameter=121.0, height=300.0, base=[-180.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Foam_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Foam_Dorsal_Spine"], plane="XZ", combine=True),

        # Slim Front Clamp Collar (X=+124..+194, OD=122mm)
        SC.offset_plane("YZ", "124 mm", name="Pl_ForeCollar"),
        SC.cmd("sketch.create", plane="Pl_ForeCollar", name="ForeCollar_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=122.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ForeCollar_Sk", distance="70 mm", operation="new", body_name="Blk_Fore_ClampCollar"),

        # 2x Flush Lumen R2 Lights (Y=+-21.5, Z=+84, X=+106.6..+185)
        SC.cmd("solid.cylinder", diameter=37.0, height=76.0, base=[106.6, 21.5, 84.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Port"),
        SC.cmd("solid.cylinder", diameter=33.0, height=2.4, base=[182.6, 21.5, 84.0], axis=[1, 0, 0], operation="new", body_name="Ref_LumenLens_Port"),
        SC.cmd("solid.mirror", bodies=["Ref_Lumen_Port"], plane="XZ", combine=False),
        SC.cmd("solid.mirror", bodies=["Ref_LumenLens_Port"], plane="XZ", combine=False),

        # CG-Aligned 5-Position Tether Tow Rail atop flush Z=121.4 deck (X=-148..-68, dead over CG=-108!)
        SC.cmd("solid.box", length=84.0, width=26.0, height=5.0, center=[-108.0, 0.0, 123.9], operation="new", body_name="Blk_Tether_TowRail"),
        SC.cmd("solid.box", length=68.0, width=8.0, height=17.0, center=[-108.0, 0.0, 134.9], operation="join", targets=["Blk_Tether_TowRail"]),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Dorsal_Spine"]),
        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Fore_ClampCollar"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Dorsal_Spine"]),
        SC.assign_appearance(color=C_LUMEN_BODY, bodies=["Ref_Lumen_Port", "Ref_Lumen_Port (2)"]),
        SC.assign_appearance(color=C_LUMEN_LENS, bodies=["Ref_LumenLens_Port", "Ref_LumenLens_Port (2)"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TowRail"]),
    ])

    # ------------------------------------------------------------------
    # 5. SLEEK TAPERED FACETED TAILBOOM (X = -560..-244, L = 316 mm!)
    #    - Emerges cleanly from the central core + Top/Side saddles behind the 4 Kort-nozzle outlets!
    #    - Splits at X=-405 into 2 short printable pieces <= 165mm!
    #    - Houses ~1.3-1.4 L upper syntactic foam + hollow free-flooding lower bilge!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Faceted_Tailboom", parent="root", activate=True, grounded=True))
    # Cross-section stays strictly INSIDE the 4x Ø144mm diffuser exits at X=-268 (width Y=+-28 at Z=+-121, Y=+-58 at Z=0!)
    tb_secs = [
        ("TB_S0", -244.0, [(0.0, -56.0), (26.0, -56.0), (56.0, -26.0), (56.0, 26.0), (28.0, 121.4), (0.0, 121.4)]),
        ("TB_S1", -268.0, [(0.0, -56.0), (26.0, -56.0), (56.0, -26.0), (56.0, 26.0), (28.0, 121.4), (0.0, 121.4)]),
        ("TB_S2", -405.0, [(0.0, -34.0), (16.0, -34.0), (42.0, -14.0), (42.0, 46.0), (22.0,  86.0), (0.0,  86.0)]),
        ("TB_S3", -560.0, [(0.0, -10.0), ( 4.0, -10.0), (10.0,  -4.0), (10.0, 16.0), ( 5.0,  24.0), (0.0,  24.0)]),
    ]
    for sname, sx, pts in tb_secs:
        cmds.extend([
            SC.offset_plane("YZ", f"{sx:.1f} mm", name=f"Pl_{sname}"),
            SC.cmd("sketch.create", plane=f"Pl_{sname}", name=sname),
            *_poly(pts, radii=0.0),
            SC.cmd("sketch.finish"),
        ])
    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S0"}, {"sketch": "TB_S1"}], operation="new", body_name="Blk_Tailboom"),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S1"}, {"sketch": "TB_S2"}], operation="join", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S2"}, {"sketch": "TB_S3"}], operation="join", targets=["Blk_Tailboom"]),
        # Clean upper tailboom foam cavity (X = -515..-248)
        SC.offset_plane("YZ", "-248.0 mm", name="Pl_TBF0"),
        SC.offset_plane("YZ", "-268.0 mm", name="Pl_TBF1"),
        SC.offset_plane("YZ", "-405.0 mm", name="Pl_TBF2"),
        SC.offset_plane("YZ", "-515.0 mm", name="Pl_TBF3"),
        SC.cmd("sketch.create", plane="Pl_TBF0", name="TBF0_Sk"),
        *_poly([(0.0, -10.0), (48.0, -10.0), (48.0, 24.0), (23.0, 114.0), (0.0, 114.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TBF1_Sk"),
        *_poly([(0.0, -10.0), (48.0, -10.0), (48.0, 24.0), (23.0, 114.0), (0.0, 114.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TBF2_Sk"),
        *_poly([(0.0, -6.0), (35.0, -6.0), (35.0, 42.0), (18.0, 79.0), (0.0, 79.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF3", name="TBF3_Sk"),
        *_poly([(0.0, -2.0), (14.0, -2.0), (14.0, 22.0), (7.0, 34.0), (0.0, 34.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF0_Sk"}, {"sketch": "TBF1_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        # Hollow lower free-flooding bilge
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TB_Bilge1_Sk"),
        *_poly([(0.0, -50.0), (22.0, -50.0), (48.0, -24.0), (48.0, -14.0), (0.0, -14.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TB_Bilge2_Sk"),
        *_poly([(0.0, -28.0), (12.0, -28.0), (34.0, -14.0), (34.0, -10.0), (0.0, -10.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_Bilge1_Sk"}, {"sketch": "TB_Bilge2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        # Trim any micro-overlap with the 4x Ø144mm diffuser exits cleanly
        SC.cmd("solid.mirror", bodies=["Blk_Tailboom"], plane="XZ", combine=True),

        # Visible Yellow Tailboom Upper Foam Core
        SC.cmd("solid.loft", sections=[{"sketch": "TBF0_Sk"}, {"sketch": "TBF1_Sk"}], operation="new", body_name="Foam_Tailboom_Upper"),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="join", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="join", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.mirror", bodies=["Foam_Tailboom_Upper"], plane="XZ", combine=True),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Tailboom"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Tailboom_Upper"]),
    ])

    cmds.append(SC.cmd("browser.toggle_planes"))

    OUT_SC.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building Project Squid V5 Continuous Monocoque Quad-Duct Blockout ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V5 Blockout built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    tot_foam = 0.0
    for b in ev.get("bodies", []):
        if "Foam" in b["name"]:
            v = b.get("volume_mm3", b.get("volume", 0)) / 1000.0
            tot_foam += v
            print(f"  MEASURED FOAM BODY: {b['name']:26s} = {v:6.1f} cm3 ({v/1000:.3f} L)")
    print(f"  TOTAL MEASURED V5 FOAM = {tot_foam:.1f} cm3 ({tot_foam/1000:.3f} L)")
    return OUT_SC


def render_blockout_v5(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v5_blockout_hero_front.png", {"target": [-145, 0, 15], "yaw": -0.78, "pitch": 0.30, "distance": 1100}, None),
        ("v5_blockout_hero_rear.png",  {"target": [-160, 0, 15], "yaw": +0.78, "pitch": 0.28, "distance": 1100}, None),
        ("v5_blockout_side.png",       {"target": [-155, 0, 20], "yaw": 0.0,   "pitch": 0.0,  "distance": 1100}, None),
        ("v5_blockout_nose.png",       {"target": [0, 0, 15],    "yaw": -1.5708, "pitch": 0.0, "distance": 700}, None),
        ("v5_blockout_cutaway_y0.png", {"target": [-155, 0, 25], "yaw": 0.0,   "pitch": 0.04, "distance": 1080}, "y=0,flip"),
        ("v5_blockout_top.png",        {"target": [-155, 0, 0],  "yaw": 0.0,   "pitch": 1.55, "distance": 1120}, None),
    ]
    for fname, cam, sec in views:
        out = RENDER_DIR / fname
        print(f"Rendering {fname}...")
        SC.snapshot_cad(
            sc_path,
            out,
            camera=cam,
            section=sec,
            width=1500,
            height=960,
            quality="fine",
            no_grid=True,
            no_axes=True,
        )
    print(f"All V5 blockout renders saved -> {RENDER_DIR}")


if __name__ == "__main__":
    p = build_blockout_v5()
    render_blockout_v5(p)
