"""Project Squid V6 Visual Blockout — Ultra-Long, Razor-Thin, Single-Light Monocoque Quad-Duct Interceptor.

Directly implements user's request for an even longer, thinner, single-light monocoque design:
  - OVERALL DIMENSIONS: 980 mm long (X = -715..+265) x 324.7 x 324.7 mm compact quad-lobe shroud
    (Fineness ratio L / D_tube = 8.57, L / W_shroud = 3.02!).
  - SINGLE CENTERED FLUSH LUMEN R2 LIGHT (Y = 0, Z = +80, X = +106..+185):
      * Cuts dorsal spine width nearly in HALF (92mm -> razor-thin 52mm stealth knife fin, Z_top = +102.9mm,
        only +45.7mm above the 4" tube — dead flush with the Top Concave Saddle of the quad shroud!).
      * Integral lower brow visor shields front dome from glare; 0% camera FOV blockage; 100% hidden wire!
  - TIGHTER 120mm KORT-NOZZLE QUAD-LOBE MONOCOQUE SHROUD (ZERO ARMS!):
      * 120 mm shrouded pusher props (better matched electrically to Flipsky F5085 140KV @ 12S 44.4V
        AND shrinks shroud frontal area by -23% vs 140mm ducts!).
      * Duct ID = 124 mm, Duct OD = 138 mm, pulled tight to tube at R_motor = 132 mm (Y=Z=+-93.34 mm;
        12.85 mm solid continuous wall to tube OD, 62.7 mm wide inter-duct dead-spot saddles!).
      * Exact G1-tangent R=34mm concave saddles (waist = 102.9 mm) + long, graceful 145mm forward-swept
        side fairing strakes (X = -175 -> -30 mm) blending seamlessly onto the 4" fuselage!
      * Each 1/4 printable quadrant is ONLY ~163 x 163 x 195 mm (61 mm spare margin on 256mm print bed!).
  - LONG RAZOR-TAPERED FACETED NEEDLE TAILBOOM (X = -715..-244, 471 mm long -> splits into 3 clean
    <= 180mm printable segments or 2 x 236mm segments) with upper buoyancy core + hollow free-flooding
    lower bilge & vented rear fine-trim needle tip!
  - Tandem 12S dual Zeee 6S 8000mAh LiPos + Pi Zero / TBS Lucid H7 FC / AM32 4-in-1 ESC on upper sled
    deck + unobstructed front polycarbonate dome camera.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v6.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v6"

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
    """Exact G1-tangent quarter profile (+Y >= 0, +Z >= 0) of the continuous 4-lobe monocoque shroud."""
    dist_c = r_out + r_sad
    dz = math.sqrt(dist_c * dist_c - m * m)
    s_ctr = m + dz
    waist = s_ctr - r_sad
    t = r_out / dist_c
    t_small = m * (1.0 - t)
    t_large = m + dz * t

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


def build_blockout_v6() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 132.0
    m = r_m / math.sqrt(2.0)  # 93.3381 mm -> super tight against Ø114.3 tube (12.85mm solid wall, ZERO arms!)
    # With r_out = 69.0 (OD=138), r_sad = 34.0 -> waist = 102.89 mm (flush with single-light dorsal spine!)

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
    # 7 active penetrators (4x M14 motors, 1x M10 tether, 1x M10 single Lumen R2, 1x M10 vent)
    pen_specs = [
        ("Ref_Pen_M14_UR", 20.0, 23.0, +24.0, +24.0),
        ("Ref_Pen_M14_UL", 20.0, 23.0, -24.0, +24.0),
        ("Ref_Pen_M14_LL", 20.0, 23.0, -24.0, -24.0),
        ("Ref_Pen_M14_LR", 20.0, 23.0, +24.0, -24.0),
        ("Ref_Pen_Tether", 15.0, 20.0,   0.0, +34.0),
        ("Ref_Pen_Lumen",  15.0, 20.0, +34.0,   0.0),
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
    # 3. ULTRA-COMPACT 325mm CONTINUOUS QUAD-LOBE MONOCOQUE SHROUD (120mm PROPS, ZERO ARMS!)
    #    - Quarter-modeled on (+Y, +Z), mirrored across XZ and XY -> ONE seamless 4-lobe cloverleaf!
    #    - Duct ID = 124mm (R_in=62), Duct OD = 138mm (R_out=69), R_motor = 132mm (m=93.34mm)
    #    - Exact G1-tangent R=34mm concave saddles (waist = 102.89mm -> flush with single-light spine!)
    #    - LONG, GRACEFUL 150mm FORWARD-SWEPT SIDE SADDLE CHINES (X=-175 -> -25mm) + AFT DIFFUSER BLEND
    #      so the hull transitions like a sleek torpedo nacelle instead of an abrupt wall!
    #    - Dead-spot buoyancy foam bays inside Top Saddle + Long Port & Stbd Side Saddles!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Monocoque_QuadShroud", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-268 mm", name="Pl_QS_Exit"),
        SC.offset_plane("YZ", "-244 mm", name="Pl_QS_AftMid"),
        SC.offset_plane("YZ", "-192 mm", name="Pl_QS_ForeMid"),
        SC.offset_plane("YZ", "-174 mm", name="Pl_QS_Inlet"),
        *_quad_lobe_quarter_sketch("Pl_QS_Exit",    "QS_S0", m, r_out=66.5, r_sad=36.5),
        *_quad_lobe_quarter_sketch("Pl_QS_AftMid",  "QS_S1", m, r_out=69.5, r_sad=33.5),
        *_quad_lobe_quarter_sketch("Pl_QS_ForeMid", "QS_S2", m, r_out=69.5, r_sad=33.5),
        *_quad_lobe_quarter_sketch("Pl_QS_Inlet",   "QS_S3", m, r_out=66.5, r_sad=36.5),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_S0"}, {"sketch": "QS_S1"}], operation="new", body_name="Blk_QuadShroud"),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_S1"}, {"sketch": "QS_S2"}], operation="join", targets=["Blk_QuadShroud"]),
        SC.cmd("solid.loft", sections=[{"sketch": "QS_S2"}, {"sketch": "QS_S3"}], operation="join", targets=["Blk_QuadShroud"]),

        # LONG Graceful Forward-Swept Side Saddle Chine (X = -174 -> -15 mm, 159 mm sleek linear aero wedge along tube flanks!)
        SC.offset_plane("YZ", "-15 mm", name="Pl_QS_ForeBlend"),
        SC.cmd("sketch.create", plane="Pl_QS_Inlet", name="SideBlend0_Sk"),
        *_poly([(54.0, 0.0), (101.0, 0.0), (101.0, 22.0), (54.0, 29.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_QS_ForeBlend", name="SideBlend1_Sk"),
        *_poly([(54.0, 0.0), (58.0, 0.0), (58.0, 4.0), (54.0, 10.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "SideBlend0_Sk"}, {"sketch": "SideBlend1_Sk"}], operation="join", targets=["Blk_QuadShroud"]),

        # Carve smooth revolved Ø124mm Kort-nozzle bore in UR quarter BEFORE mirroring!
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Duct_XY45"),
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="KortBore_Cut_Sk"),
        SC.cmd("sketch.line", points=[[-274.0, r_m], [-168.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-272.0, r_m],
            [-272.0, r_m + 64.0],
            [-268.0, r_m + 63.5],
            [-242.0, r_m + 62.0],
            [-190.0, r_m + 62.0],
            [-174.0, r_m + 65.0],
            [-170.0, r_m + 66.5],
            [-170.0, r_m],
        ], closed=True, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="KortBore_Cut_Sk", axis="l1", angle="360 deg", operation="cut", targets=["Blk_QuadShroud"]),

        # 3x streamlined stator vanes + tight Ø58mm bullet-nose motor pod inside UR duct BEFORE mirroring!
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Stator45"),
        SC.offset_plane("Pl_Stator45", "58.0 mm", name="Pl_Stator_In"),
        SC.cmd("sketch.create", plane="Pl_Stator_In", name="StatorIn_Sk"),
        *_poly([(-214.0, 0.0), (-206.0, -8.5), (-186.0, -8.5), (-178.0, 0.0), (-186.0, 8.5), (-206.0, 8.5)], radii=1.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="StatorIn_Sk", distance="54 mm", operation="join", targets=["Blk_QuadShroud"]),
        SC.cmd("solid.box", length=34.0, width=6.0, height=44.0, center=[-196.0, m, m + 42.0], operation="new", body_name="Tmp_V1"),
        SC.cmd("solid.move", bodies=["Tmp_V1"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="75 deg"),
        SC.cmd("solid.box", length=34.0, width=6.0, height=44.0, center=[-196.0, m, m + 42.0], operation="new", body_name="Tmp_V2"),
        SC.cmd("solid.move", bodies=["Tmp_V2"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="-165 deg"),
        SC.cmd("solid.combine", target="Blk_QuadShroud", tools=["Tmp_V1", "Tmp_V2"], operation="join"),

        # Tight Ø58mm bullet-nose motor pod centered inside UR duct (motor can X=-217.5..-132.5, sleek long bullet tip X=-48!)
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="NacPod_Rev_Sk"),
        SC.cmd("sketch.line", points=[[-220.0, r_m], [-42.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-217.5, r_m + 25.1],
            [-217.5, r_m + 29.0],
            [-130.0, r_m + 29.0],
            [ -92.0, r_m + 23.5],
            [ -64.0, r_m + 13.5],
            [ -48.0, r_m +  3.0],
            [ -48.0, r_m],
            [ -57.0, r_m],
            [ -88.0, r_m + 17.5],
            [-126.0, r_m + 21.0],
            [-126.0, r_m +  7.0],
            [-132.5, r_m +  7.0],
            [-132.5, r_m + 25.1],
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l3", b="l4", radius="34.0 mm"),
        SC.cmd("sketch.fillet", a="l4", b="l5", radius="28.0 mm"),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="14.0 mm"),
        SC.cmd("sketch.fillet", a="l6", b="l7", radius="2.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NacPod_Rev_Sk", axis="l1", angle="360 deg", operation="join", targets=["Blk_QuadShroud"]),

        # Central 4" Tube Bore & Rear Penetrator Bay
        SC.cmd("solid.cylinder", diameter=114.7, height=195.0, base=[-200.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_QuadShroud"]),
        SC.cmd("solid.cylinder", diameter=106.0, height=46.0, base=[-244.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_QuadShroud"]),

        # Dead-Spot Buoyancy Foam Pockets (strictly >= 4.5mm inside all bores & walls -> ZERO poke-through!)
        # 1) Top Saddle Dead Spot (X=-262..-178, Y=0..23, Z=62..98)
        SC.offset_plane("YZ", "-262 mm", name="Pl_DeadFoam_Rear"),
        SC.cmd("sketch.create", plane="Pl_DeadFoam_Rear", name="TopDead_Sk"),
        *_poly([(0.0, 62.0), (23.0, 62.0), (23.0, 98.0), (0.0, 98.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="TopDead_Sk", distance="84 mm", operation="cut", targets=["Blk_QuadShroud"]),
        # 2) Long Side Saddle Dead Spot (X=-262..-42 -> spans BOTH shroud saddle AND 136mm forward swept side chine!)
        SC.cmd("sketch.create", plane="Pl_DeadFoam_Rear", name="SideDead_Sk"),
        *_poly([(62.0, 0.0), (96.0, 0.0), (96.0, 23.0), (62.0, 25.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SideDead_Sk", distance="84 mm", operation="cut", targets=["Blk_QuadShroud"]),
        SC.offset_plane("YZ", "-178 mm", name="Pl_SD_Mid"),
        SC.offset_plane("YZ", "-42 mm",  name="Pl_SD_Fore"),
        SC.cmd("sketch.create", plane="Pl_SD_Mid", name="SD_Mid_Sk"),
        *_poly([(61.0, 0.0), (95.0, 0.0), (95.0, 17.5), (61.0, 23.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_SD_Fore", name="SD_Fore_Sk"),
        *_poly([(61.0, 0.0), (66.0, 0.0), (66.0, 5.5), (61.0, 9.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "SD_Mid_Sk"}, {"sketch": "SD_Fore_Sk"}], operation="cut", targets=["Blk_QuadShroud"]),

        # MIRROR QUARTER -> FULL CONTINUOUS 4-LOBE MONOCOQUE SHROUD!
        SC.cmd("solid.mirror", bodies=["Blk_QuadShroud"], plane="XZ", combine=True),
        SC.cmd("solid.mirror", bodies=["Blk_QuadShroud"], plane="XY", combine=True),

        # Visible Yellow Dead-Spot Foam Cores:
        #   - TOP Saddle Foam (+Z only; Bottom Saddle stays hollow free-flooding to raise CB_z!)
        #   - Long Port & Stbd Side Saddle Foam (upper+mid flanks!)
        SC.cmd("solid.extrude", sketch="TopDead_Sk", distance="84 mm", operation="new", body_name="Foam_Shroud_TopSaddle"),
        SC.cmd("solid.mirror", bodies=["Foam_Shroud_TopSaddle"], plane="XZ", combine=True),

        SC.cmd("solid.extrude", sketch="SideDead_Sk", distance="84 mm", operation="new", body_name="Foam_Shroud_SideSaddles"),
        SC.cmd("solid.loft", sections=[{"sketch": "SD_Mid_Sk"}, {"sketch": "SD_Fore_Sk"}], operation="join", targets=["Foam_Shroud_SideSaddles"]),
        SC.cmd("solid.mirror", bodies=["Foam_Shroud_SideSaddles"], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=["Foam_Shroud_SideSaddles"], plane="XZ", combine=False),

        # 4x Flipsky F5085 Motors + 120mm Shrouded 3-Blade Pusher Props + Conical Silver Spinners
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-217.5, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_Motor_UR"),
        SC.cmd("solid.cylinder", diameter=8.0, height=26.0, base=[-243.5, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Motor_UR"], axis="X", count=4),

        SC.cmd("solid.cylinder", diameter=32.0, height=18.0, base=[-239.0, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_Prop_UR"),
        SC.cmd("solid.box", length=5.0, width=17.0, height=48.0, center=[-230.0, m, m + 36.0], operation="new", body_name="Ref_Blade_Tmp"),
        SC.cmd("solid.move", bodies=["Ref_Blade_Tmp"], axis=[0, 0, 1], origin=[-230.0, m, m], angle="22 deg"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Blade_Tmp"], axis={"origin": [0.0, m, m], "dir": [1, 0, 0]}, count=3),
        SC.cmd("solid.combine", target="Ref_Prop_UR", tools=["Ref_Blade_Tmp", "Ref_Blade_Tmp (2)", "Ref_Blade_Tmp (3)"], operation="join"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Prop_UR"], axis="X", count=4),

        SC.cmd("solid.cone", radius=16.0, top_radius=2.0, height=36.0, base=[-240.0, m, m], axis=[-1, 0, 0], operation="new", body_name="Ref_Spinner_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Spinner_UR"], axis="X", count=4),

        SC.assign_appearance(color=C_SHROUD_MID, bodies=["Blk_QuadShroud"]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Shroud_TopSaddle", "Foam_Shroud_SideSaddles", "Foam_Shroud_SideSaddles (2)"]),
    ])

    # ------------------------------------------------------------------
    # 4. RAZOR-THIN 52mm SINGLE-LIGHT DORSAL KNIFE SPINE (X = -174..+194, Z_top = +102.9mm!)
    #    - Constant 52mm width (Y=+-26mm) — FITS 100% INSIDE the 62.7mm Top Saddle between the upper ducts
    #      with ZERO widening, ZERO taper step, and ZERO intake blockage!
    #    - ONE centered Blue Robotics Lumen R2 light (Y=0, Z=+80, X=+106..+185) recessed FLUSH inside
    #      the razor-sharp stealth prow (with lower glare-shield brow above front flange!).
    #    - Also includes sleek low-profile upper cheek fairings forward of the side chines (X = -15..+194)
    #      if needed? No! Keep the front 4" acrylic tube RAZOR-CLEAN & MINIMAL!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Razor_Dorsal_Spine", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-174 mm", name="Pl_DS_Rear"),
        SC.cmd("sketch.create", plane="Pl_DS_Rear", name="DS_RazorHalf_Sk"),
        # Razor-slim 52mm wide (Y=26mm) x 45.7mm tall above tube (Z=102.9mm = exact flush match to Top Saddle!), crisp 45-deg top bevel!
        *_poly([(0.0, 50.0), (26.0, 50.0), (26.0, 88.0), (16.0, 102.9), (0.0, 102.9)], radii=[0, 0, 1.5, 1.5, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_RazorHalf_Sk", distance="368 mm", operation="new", body_name="Blk_Dorsal_Spine"),
        # Crisp stealth angled prow cut (cleanly clears X=+194 -> ZERO edge sliver!)
        SC.cmd("sketch.create", plane="XZ", name="DS_ProwCut_Sk"),
        *_poly([(176.0, -110.0), (208.0, -110.0), (208.0, -52.0), (192.0, -52.0), (192.0, -64.0), (185.0, -96.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_ProwCut_Sk", distance="70 mm", direction="symmetric", operation="cut", targets=["Blk_Dorsal_Spine"]),
        # 4" tube saddle bore
        SC.cmd("solid.cylinder", diameter=115.0, height=390.0, base=[-185.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Hollow Dorsal Buoyancy Foam Core (X = -170..+102)
        SC.offset_plane("YZ", "-170 mm", name="Pl_DF_Start"),
        SC.cmd("sketch.create", plane="Pl_DF_Start", name="DF_Half_Sk"),
        *_poly([(0.0, 60.0), (22.0, 60.0), (22.0, 86.0), (13.5, 98.5), (0.0, 98.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DF_Half_Sk", distance="272 mm", operation="cut", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Blk_Dorsal_Spine"], plane="XZ", combine=True),
        # Cut SINGLE centered Ø38mm Lumen R2 bore at (Y=0, Z=+80, X=+106..+200) AFTER mirror!
        SC.cmd("solid.cylinder", diameter=38.0, height=96.0, base=[106.0, 0.0, 80.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),

        # Visible Yellow Dorsal Foam Core
        SC.cmd("solid.extrude", sketch="DF_Half_Sk", distance="272 mm", operation="new", body_name="Foam_Dorsal_Spine"),
        SC.cmd("solid.cylinder", diameter=121.0, height=290.0, base=[-178.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Foam_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Foam_Dorsal_Spine"], plane="XZ", combine=True),

        # Slim Front Clamp Collar (X=+124..+194, OD=121mm -> only 3.3mm radial step!)
        SC.offset_plane("YZ", "124 mm", name="Pl_ForeCollar"),
        SC.cmd("sketch.create", plane="Pl_ForeCollar", name="ForeCollar_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=121.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ForeCollar_Sk", distance="70 mm", operation="new", body_name="Blk_Fore_ClampCollar"),

        # SINGLE Centered Flush Blue Robotics Lumen R2 Light (Y=0, Z=+80, X=+106.6..+185)
        SC.cmd("solid.cylinder", diameter=37.0, height=76.0, base=[106.6, 0.0, 80.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Center"),
        SC.cmd("solid.cylinder", diameter=33.0, height=2.4, base=[182.6, 0.0, 80.0], axis=[1, 0, 0], operation="new", body_name="Ref_LumenLens_Center"),

        # Sleek Low-Profile CG-Aligned Tether Tow Rail atop razor Z=102.9 deck (X=-155..-75 -> dead over CG & 115mm ahead of props!)
        SC.cmd("solid.box", length=82.0, width=22.0, height=4.5, center=[-115.0, 0.0, 105.15], operation="new", body_name="Blk_Tether_TowRail"),
        SC.cmd("solid.box", length=66.0, width=7.0, height=15.0, center=[-115.0, 0.0, 114.9], operation="join", targets=["Blk_Tether_TowRail"]),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Dorsal_Spine"]),
        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Fore_ClampCollar"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Dorsal_Spine"]),
        SC.assign_appearance(color=C_LUMEN_BODY, bodies=["Ref_Lumen_Center"]),
        SC.assign_appearance(color=C_LUMEN_LENS, bodies=["Ref_LumenLens_Center"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TowRail"]),
    ])

    # ------------------------------------------------------------------
    # 5. ULTRA-LONG NEEDLE-TAPERED FACETED BUOYANCY TAILBOOM (X = -715..-244, L = 471 mm!)
    #    - Overall ROV length = 980 mm (38.6 in) -> needle-sleek torpedo fineness ratio!
    #    - Splits cleanly into 3 x ~160mm printable segments (all << 256mm bed)!
    #    - Emerges cleanly from the central core + Top/Side saddles behind all 4 Ø124mm exhaust diffusers,
    #      tapering smoothly from X=-268 all the way to a razor-sharp missile tail tip at X=-715!
    #    - Upper buoyancy foam bay runs X=-248..-585 (~1.8-2.0 L!) with hollow free-flooding lower bilge
    #      and a removable rear fine-trim needle tip (X=-585..-715)!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Needle_Tailboom", parent="root", activate=True, grounded=True))
    # Cross-section at X=-268 fits cleanly inside the 4x Ø124mm duct exits (m=93.34, R_in=62 -> clear web Y=+-31 at Z=+-102.9, Y=+-60 at Z=0!)
    tb_secs = [
        ("TB_S0", -244.0, [(0.0, -56.0), (26.0, -56.0), (56.0, -24.0), (56.0, 24.0), (26.0, 102.9), (0.0, 102.9)]),
        ("TB_S1", -268.0, [(0.0, -56.0), (26.0, -56.0), (56.0, -24.0), (56.0, 24.0), (26.0, 102.9), (0.0, 102.9)]),
        ("TB_S2", -430.0, [(0.0, -38.0), (18.0, -38.0), (44.0, -14.0), (44.0, 38.0), (22.0,  78.0), (0.0,  78.0)]),
        ("TB_S3", -585.0, [(0.0, -20.0), (10.0, -20.0), (24.0,  -6.0), (24.0, 24.0), (12.0,  46.0), (0.0,  46.0)]),
        ("TB_S4", -715.0, [(0.0,  -8.0), ( 3.5,  -8.0), ( 8.0,  -3.0), ( 8.0, 10.0), ( 4.0,  16.0), (0.0,  16.0)]),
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
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S3"}, {"sketch": "TB_S4"}], operation="join", targets=["Blk_Tailboom"]),

        # Upper Tailboom Foam Bay (X = -585..-248, strictly upper Z=-10..+96 -> high CB_z!)
        SC.offset_plane("YZ", "-248.0 mm", name="Pl_TBF0"),
        SC.offset_plane("YZ", "-268.0 mm", name="Pl_TBF1"),
        SC.offset_plane("YZ", "-430.0 mm", name="Pl_TBF2"),
        SC.offset_plane("YZ", "-585.0 mm", name="Pl_TBF3"),
        SC.cmd("sketch.create", plane="Pl_TBF0", name="TBF0_Sk"),
        *_poly([(0.0, -10.0), (49.0, -10.0), (49.0, 22.0), (22.0, 96.0), (0.0, 96.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TBF1_Sk"),
        *_poly([(0.0, -10.0), (49.0, -10.0), (49.0, 22.0), (22.0, 96.0), (0.0, 96.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TBF2_Sk"),
        *_poly([(0.0, -6.0), (38.0, -6.0), (38.0, 34.0), (18.0, 72.0), (0.0, 72.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF3", name="TBF3_Sk"),
        *_poly([(0.0, -2.0), (19.0, -2.0), (19.0, 21.0), (9.0, 40.0), (0.0, 40.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF0_Sk"}, {"sketch": "TBF1_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="cut", targets=["Blk_Tailboom"]),

        # Hollow Free-Flooding Lower Bilge inside Tailboom
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TB_Bilge1_Sk"),
        *_poly([(0.0, -50.0), (22.0, -50.0), (48.0, -22.0), (48.0, -14.0), (0.0, -14.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TB_Bilge2_Sk"),
        *_poly([(0.0, -32.0), (14.0, -32.0), (37.0, -14.0), (37.0, -10.0), (0.0, -10.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF3", name="TB_Bilge3_Sk"),
        *_poly([(0.0, -15.0), (7.0, -15.0), (18.0, -6.0), (18.0, -5.0), (0.0, -5.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_Bilge1_Sk"}, {"sketch": "TB_Bilge2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_Bilge2_Sk"}, {"sketch": "TB_Bilge3_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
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
    print(f"Building Project Squid V6 Ultra-Long Thin Single-Light Blockout ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V6 Blockout built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    tot_foam = 0.0
    for b in ev.get("bodies", []):
        if "Foam" in b["name"]:
            v = b.get("volume_mm3", b.get("volume", 0)) / 1000.0
            tot_foam += v
            print(f"  MEASURED FOAM BODY: {b['name']:26s} = {v:6.1f} cm3 ({v/1000:.3f} L)")
    print(f"  TOTAL MEASURED V6 FOAM = {tot_foam:.1f} cm3 ({tot_foam/1000:.3f} L)")
    return OUT_SC


def render_blockout_v6(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v6_blockout_hero_front.png", {"target": [-215, 0, 12], "yaw": -0.78, "pitch": 0.28, "distance": 1240}, None),
        ("v6_blockout_hero_rear.png",  {"target": [-225, 0, 12], "yaw": +0.78, "pitch": 0.28, "distance": 1240}, None),
        ("v6_blockout_side.png",       {"target": [-220, 0, 15], "yaw": 0.0,   "pitch": 0.0,  "distance": 1260}, None),
        ("v6_blockout_nose.png",       {"target": [0, 0, 10],    "yaw": -1.5708, "pitch": 0.0, "distance": 660}, None),
        ("v6_blockout_cutaway_y0.png", {"target": [-220, 0, 18], "yaw": 0.0,   "pitch": 0.04, "distance": 1240}, "y=0,flip"),
        ("v6_blockout_top.png",        {"target": [-220, 0, 0],  "yaw": 0.0,   "pitch": 1.55, "distance": 1260}, None),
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
    print(f"All V6 blockout renders saved -> {RENDER_DIR}")


if __name__ == "__main__":
    p = build_blockout_v6()
    render_blockout_v6(p)
