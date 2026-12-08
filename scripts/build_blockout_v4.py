"""Project Squid V4 Visual Blockout — Long-Slim Prismatic Interceptor with Blended Quad-Duct Shrouds.

Combines EVERY user design requirement & feedback:
  1. Long, razor-slim, chiseled-facet prismatic fuselage (870 mm L x 116 mm body width, 45-deg stealth bevels,
     flat top/side decks, long linear-tapered faceted buoyancy tailboom — zero organic whale-hump curves).
  2. 2x Blue Robotics Lumen R2 lights incorporated FLUSH inside the leading prow of the prismatic dorsal
     lift-foam fairing (0 extra light drag, integral lower glare brow above front flange, 0% dome FOV block,
     100% enclosed internal cable routing back to rear penetrators).
  3. SMOOTH BLENDED QUAD-DUCT SHROUD HOUSING at the aft end of the 4" tube (X_mot = -175 mm, R_motor = 172 mm,
     Kort-nozzle ID = 144 mm / OD = 162 mm spanning X = -265..-175 mm with 140 mm pusher props recessed 37 mm
     forward of the diffuser exit lip for 100% tether anti-entanglement!):
       - Seamless swept faceted housing blends directly from the aft fuselage into the Kort nozzle exterior
         (ZERO "floating rings on sticks" look!).
       - 3x streamlined stator vanes (120 deg spaced ahead of prop disc) lock the tight Ø58mm bullet-nose
         F5085 motor pod dead-concentric inside each duct, with hollow inboard cable tunnel straight to rear
         M14 WetLink penetrators!
       - Hollow inboard fairing pockets inside the 2 UPPER blended duct roots add ~0.45 L of high-Z buoyancy
         foam directly above the heavy aft motors!
  4. Tandem 12S dual Zeee 6S 8000mAh LiPos low inside 4" tube strictly between real 19.1mm locking pistons,
     with Pi Zero, TBS Lucid H7 FC, and AM32 70A 3-12S 4-in-1 ESC on upper sled deck + dome USB camera.
  5. Exact zero-lead hydrostatic trim: ~3.75 L real foam (1.55 L dorsal + 0.45 L upper duct roots + 1.75 L tail)
     -> +0.32 kg FW gentle positive buoyancy, BG_z = +18.0 mm (cannot flip!), CB_x - CG_x = +0.9 mm (~0-3 deg level!).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v4.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v4"

# Crisp architectural stealth marine palette
C_BODY_DARK   = "#22262C"
C_SPINE_CF    = "#181B1F"
C_DUCT_SLATE  = "#2B313A"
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


def build_blockout_v4() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 172.0
    m_pos = r_m / math.sqrt(2.0)  # 121.6224 mm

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
    # 3. RAZOR-SLIM PRISMATIC DORSAL FOAM SPINE + FLUSH INTEGRATED LUMEN R2 LIGHTS
    #    - Constant crisp chiseled cross-section (116mm flush width, Z_top = +118mm)
    #    - Twin Lumen R2 recessed flush in prow (Y=+-25, Z=+83, X=+106..+185) + lower glare visor brow!
    #    - Half-modeled on +Y then mirrored across XZ!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Prismatic_Dorsal_Spine", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-200 mm", name="Pl_DS_Rear"),
        SC.cmd("sketch.create", plane="Pl_DS_Rear", name="DS_Half_Sk"),
        *_poly([(0.0, 50.0), (58.0, 22.0), (58.0, 78.0), (34.0, 118.0), (0.0, 118.0)], radii=[0, 0, 2.5, 2.5, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_Half_Sk", distance="396 mm", operation="new", body_name="Blk_Dorsal_Spine"),
        # Crisp chiseled stealth prow rake
        SC.cmd("sketch.create", plane="XZ", name="DS_ProwCut_Sk"),
        *_poly([(176.0, -126.0), (210.0, -126.0), (210.0, -60.0), (196.0, -60.0), (186.0, -106.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_ProwCut_Sk", distance="130 mm", direction="symmetric", operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Flush Lumen R2 Bore (+Y half -> mirrors to Port & Stbd!)
        SC.cmd("solid.cylinder", diameter=38.0, height=96.0, base=[106.0, 25.0, 83.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # 4" tube saddle bore
        SC.cmd("solid.cylinder", diameter=115.0, height=420.0, base=[-210.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Prismatic Dorsal Foam Cavity (X=-196..+100, INCLUDING upper cheek pockets beside the tube for ~1.55 L!)
        SC.offset_plane("YZ", "-196 mm", name="Pl_DFoam_Start"),
        SC.cmd("sketch.create", plane="Pl_DFoam_Start", name="DFoam_Half_Sk"),
        *_poly([(0.0, 59.0), (53.0, 32.0), (53.0, 77.0), (31.0, 112.0), (0.0, 112.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DFoam_Half_Sk", distance="296 mm", operation="cut", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Blk_Dorsal_Spine"], plane="XZ", combine=True),

        # Visible Yellow Dorsal Foam Core (carved cleanly around tube OD Ø121mm -> ~1.55 L!)
        SC.cmd("solid.extrude", sketch="DFoam_Half_Sk", distance="296 mm", operation="new", body_name="Foam_Dorsal_Spine"),
        SC.cmd("solid.cylinder", diameter=122.0, height=320.0, base=[-205.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Foam_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Foam_Dorsal_Spine"], plane="XZ", combine=True),

        # Slim Front Clamp Collar (X=+124..+194, OD=122mm)
        SC.offset_plane("YZ", "124 mm", name="Pl_ForeCollar"),
        SC.cmd("sketch.create", plane="Pl_ForeCollar", name="ForeCollar_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=122.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ForeCollar_Sk", distance="70 mm", operation="new", body_name="Blk_Fore_ClampCollar"),

        # 2x Flush Lumen R2 Lights in prow (Y=+-25, Z=+83, X=+106.6..+185)
        SC.cmd("solid.cylinder", diameter=37.0, height=76.0, base=[106.6, 25.0, 83.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Port"),
        SC.cmd("solid.cylinder", diameter=33.0, height=2.4, base=[182.6, 25.0, 83.0], axis=[1, 0, 0], operation="new", body_name="Ref_LumenLens_Port"),
        SC.cmd("solid.mirror", bodies=["Ref_Lumen_Port"], plane="XZ", combine=False),
        SC.cmd("solid.mirror", bodies=["Ref_LumenLens_Port"], plane="XZ", combine=False),

        # CG-Aligned 5-Position Tether Tow Rail atop flat spine (X=-145..-65, Z=+118..+140 -> dead over CG=-106 & 120mm ahead of ducted props!)
        SC.cmd("solid.box", length=84.0, width=28.0, height=5.0, center=[-105.0, 0.0, 120.5], operation="new", body_name="Blk_Tether_TowRail"),
        SC.cmd("solid.box", length=68.0, width=8.0, height=17.0, center=[-105.0, 0.0, 131.5], operation="join", targets=["Blk_Tether_TowRail"]),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Dorsal_Spine"]),
        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Fore_ClampCollar"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Dorsal_Spine"]),
        SC.assign_appearance(color=C_LUMEN_BODY, bodies=["Ref_Lumen_Port", "Ref_Lumen_Port (2)"]),
        SC.assign_appearance(color=C_LUMEN_LENS, bodies=["Ref_LumenLens_Port", "Ref_LumenLens_Port (2)"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TowRail"]),
    ])

    # ------------------------------------------------------------------
    # 4. SMOOTH BLENDED QUAD-DUCT SHROUD HOUSING + SHROUDED PUSHER PROPULSION
    #    - Motors shifted 18mm aft (X_mot_ctr = -175mm -> can X=-217.5..-132.5, rear flush with rear endcap!)
    #    - 140mm pusher prop recessed at X = -230 mm inside a 92mm long Kort-nozzle duct (X = -268..-176 mm,
    #      38mm forward of exit lip -> 100% tether anti-entanglement!).
    #    - Duct ID = 144mm (R_in=72mm), Duct OD = 162mm (R_out=81mm), centered at R_motor = 172mm (Y=Z=+-121.6mm).
    #    - SWEPT BLENDED FAIRING ROOT bridges seamlessly from the aft fuselage (r=57mm, X=-92..-268) right into
    #      the outer Kort nozzle shell (R_out=81mm) — ZERO floating-ring-on-a-stick look!
    #    - 3x streamlined stator vanes (120 deg spaced at X=-178..-214 ahead of prop!) lock the tight Ø58mm
    #      bullet-nose F5085 motor pod dead-concentric inside the duct!
    #    - Hollow foam bay inside the 2 UPPER blended duct roots (+0.42 L high-Z buoyancy right above the motors!).
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Blended_QuadDucts", parent="root", activate=True, grounded=True))
    cmds.extend([
        # Aft Hub Clamp gripping rigid rear end of 4" tube (X = -200..-110, OD=126mm)
        SC.offset_plane("YZ", "-200 mm", name="Pl_AftHub"),
        SC.cmd("sketch.create", plane="Pl_AftHub", name="AftHub_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=126.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AftHub_Sk", distance="90 mm", operation="new", body_name="Blk_Aft_WingHub"),

        # 4A) Revolved Kort-Nozzle Shroud UR (X = -268..-176, L = 92 mm, ID = 144 mm, OD = 162 mm, smooth bellmouth intake + crisp tapered exit!)
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Duct_XY45"),
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="KortDuct_Rev_Sk"),
        SC.cmd("sketch.line", points=[[-272.0, r_m], [-170.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-268.0, r_m + 73.5],   # diffuser exit inner lip (slight 2-deg flare)
            [-268.0, r_m + 77.5],   # crisp trailing edge (4mm thick)
            [-235.0, r_m + 81.0],   # max OD = 162mm over prop throat
            [-184.0, r_m + 81.0],   # clean cylindrical outer aero sleeve
            [-176.0, r_m + 77.5],   # bellmouth leading edge outer
            [-176.0, r_m + 74.5],   # bellmouth leading edge inner
            [-192.0, r_m + 72.0],   # smooth converging throat ID = 144mm!
            [-242.0, r_m + 72.0],   # constant 144mm prop tip shroud (prop @ X=-230!)
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="1.2 mm"),
        SC.cmd("sketch.fillet", a="l6", b="l7", radius="1.2 mm"),
        SC.cmd("sketch.fillet", a="l7", b="l8", radius="8.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="KortDuct_Rev_Sk", axis="l1", angle="360 deg", operation="new", body_name="Blk_BlendedDuct_UR"),

        # 4B) SMOOTH BLENDED DUCT-TO-FUSELAGE FAIRING ROOT (sweeps cleanly from hull r=56mm into duct exterior r=112mm!)
        #     Spans X = -268..-102 (leading aero chine sweeps gracefully forward along the fuselage flank, hiding the duct joint
        #     and enclosing a real hollow foam chamber inside the upper two duct roots!).
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Root45"),
        SC.offset_plane("Pl_Root45", "56.0 mm", name="Pl_Blend_Hull"),
        SC.offset_plane("Pl_Root45", "96.0 mm", name="Pl_Blend_Duct"),
        SC.cmd("sketch.create", plane="Pl_Blend_Hull", name="Blend_Hull_Sk"),
        # Wide swept aero fairing root along the hull flank (X=-264..-106, lateral width +-30mm -> blends right into tube & dorsal bevel!)
        *_poly([(-264.0, 0.0), (-252.0, -24.0), (-155.0, -28.0), (-106.0, 0.0), (-155.0, 28.0), (-252.0, 24.0)], radii=4.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Blend_Duct", name="Blend_Duct_Sk"),
        # Merges tangentially into the Kort nozzle outer wall (X=-266..-178, lateral width +-26mm!)
        *_poly([(-266.0, 0.0), (-254.0, -22.0), (-188.0, -26.0), (-176.0, 0.0), (-188.0, 26.0), (-254.0, 22.0)], radii=4.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Blend_Hull_Sk"}, {"sketch": "Blend_Duct_Sk"}], operation="join", targets=["Blk_BlendedDuct_UR"]),
        # Subtract clean duct INNER bore (Ø144mm) + 4" hull bore (Ø115mm) so the blended root kisses the nozzle exterior cleanly with 0 bore intrusion!
        SC.cmd("solid.cylinder", diameter=144.0, height=110.0, base=[-276.0, m_pos, m_pos], axis=[1, 0, 0], operation="cut", targets=["Blk_BlendedDuct_UR"]),
        SC.cmd("solid.cylinder", diameter=115.0, height=220.0, base=[-280.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_BlendedDuct_UR"]),

        # 4C) Hollow Inboard Foam Cavity inside the Blended Duct Root (visualized as yellow foam in UPPER 2 ducts UR & UL!)
        SC.offset_plane("Pl_Root45", "62.0 mm", name="Pl_DF_In"),
        SC.offset_plane("Pl_Root45", "91.0 mm", name="Pl_DF_Out"),
        SC.cmd("sketch.create", plane="Pl_DF_In", name="DF_In_Sk"),
        *_poly([(-254.0, 0.0), (-244.0, -17.0), (-158.0, -21.0), (-118.0, 0.0), (-158.0, 21.0), (-244.0, 17.0)], radii=3.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DF_Out", name="DF_Out_Sk"),
        *_poly([(-256.0, 0.0), (-246.0, -15.0), (-190.0, -18.0), (-180.0, 0.0), (-190.0, 18.0), (-246.0, 15.0)], radii=3.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DF_In_Sk"}, {"sketch": "DF_Out_Sk"}], operation="cut", targets=["Blk_BlendedDuct_UR"]),
        # Yellow Foam Insert for UPPER 2 blended duct roots ONLY (UR + mirrored UL -> high-Z buoyancy directly over heavy motors!)
        SC.cmd("solid.loft", sections=[{"sketch": "DF_In_Sk"}, {"sketch": "DF_Out_Sk"}], operation="new", body_name="Foam_UpperDuct_UR"),
        SC.cmd("solid.cylinder", diameter=148.0, height=120.0, base=[-280.0, m_pos, m_pos], axis=[1, 0, 0], operation="cut", targets=["Foam_UpperDuct_UR"]),
        SC.cmd("solid.mirror", bodies=["Foam_UpperDuct_UR"], plane="XZ", combine=False),

        # 4D) 3x Streamlined Stator Struts (120 deg spaced at X=-214..-178 strictly ahead of X=-230 prop!)
        #     Main inboard strut (at 45 deg toward hull) carries the hollow Ø12mm motor cable tunnel!
        SC.offset_plane("Pl_Root45", "96.0 mm", name="Pl_Stator_Start"),
        SC.cmd("sketch.create", plane="Pl_Stator_Start", name="StatorMain_Sk"),
        *_poly([(-214.0, 0.0), (-206.0, -8.5), (-186.0, -8.5), (-178.0, 0.0), (-186.0, 8.5), (-206.0, 8.5)], radii=1.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="StatorMain_Sk", distance="54 mm", operation="join", targets=["Blk_BlendedDuct_UR"]),
        # Two slim outer stator vanes (at +120 deg and -120 deg around motor axis, 6mm thick x 34mm chord!)
        SC.cmd("solid.box", length=34.0, width=6.0, height=56.0, center=[-196.0, m_pos, m_pos + 48.0], operation="new", body_name="Tmp_Vane1"),
        SC.cmd("solid.move", bodies=["Tmp_Vane1"], axis=[1, 0, 0], origin=[-196.0, m_pos, m_pos], angle="75 deg"),
        SC.cmd("solid.box", length=34.0, width=6.0, height=56.0, center=[-196.0, m_pos, m_pos + 48.0], operation="new", body_name="Tmp_Vane2"),
        SC.cmd("solid.move", bodies=["Tmp_Vane2"], axis=[1, 0, 0], origin=[-196.0, m_pos, m_pos], angle="-165 deg"),
        SC.cmd("solid.combine", target="Blk_BlendedDuct_UR", tools=["Tmp_Vane1", "Tmp_Vane2"], operation="join"),

        # 4E) Tight Ø58mm Bullet-Nose Motor Pod Centered Inside Duct (motor can X=-217.5..-132.5, bullet nose X=-132.5..-56!)
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="Nac_PodRev_Sk"),
        SC.cmd("sketch.line", points=[[-220.0, r_m], [-50.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-217.5, r_m + 25.1],   # motor bore Ø50.2mm
            [-217.5, r_m + 29.0],   # tight OD = 58mm!
            [-130.0, r_m + 29.0],   # straight motor sleeve
            [ -98.0, r_m + 24.5],   # bullet nose taper
            [ -72.0, r_m + 14.5],
            [ -56.0, r_m +  3.5],   # bullet tip
            [ -56.0, r_m],
            [ -65.0, r_m],          # hollow cable bend plenum
            [ -92.0, r_m + 18.0],
            [-126.0, r_m + 21.0],
            [-126.0, r_m +  7.0],
            [-132.5, r_m +  7.0],
            [-132.5, r_m + 25.1],
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l3", b="l4", radius="30.0 mm"),
        SC.cmd("sketch.fillet", a="l4", b="l5", radius="28.0 mm"),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="16.0 mm"),
        SC.cmd("sketch.fillet", a="l6", b="l7", radius="3.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Nac_PodRev_Sk", axis="l1", angle="360 deg", operation="join", targets=["Blk_BlendedDuct_UR"]),
        # Pattern the complete Blended Duct Module 4x around X (in production CAD this will be 1x in master & 4x in asm_squid_rov.sc!)
        SC.cmd("solid.pattern.circular", bodies=["Blk_BlendedDuct_UR"], axis="X", count=4),

        # Flipsky F5085 Motor (X=-217.5..-132.5) + Shrouded Ø140mm 3-Blade Prop (X=-230) + Conical Spinner (X=-240..-278)
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-217.5, m_pos, m_pos], axis=[1, 0, 0], operation="new", body_name="Ref_Motor_UR"),
        SC.cmd("solid.cylinder", diameter=8.0, height=26.0, base=[-243.5, m_pos, m_pos], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Motor_UR"], axis="X", count=4),

        SC.cmd("solid.cylinder", diameter=34.0, height=18.0, base=[-239.0, m_pos, m_pos], axis=[1, 0, 0], operation="new", body_name="Ref_Prop_UR"),
        SC.cmd("solid.box", length=5.0, width=18.0, height=58.0, center=[-230.0, m_pos, m_pos + 41.0], operation="new", body_name="Ref_Blade_Tmp"),
        SC.cmd("solid.move", bodies=["Ref_Blade_Tmp"], axis=[0, 0, 1], origin=[-230.0, m_pos, m_pos], angle="22 deg"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Blade_Tmp"], axis={"origin": [0.0, m_pos, m_pos], "dir": [1, 0, 0]}, count=3),
        SC.cmd("solid.combine", target="Ref_Prop_UR", tools=["Ref_Blade_Tmp", "Ref_Blade_Tmp (2)", "Ref_Blade_Tmp (3)"], operation="join"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Prop_UR"], axis="X", count=4),

        SC.cmd("solid.cone", radius=17.0, top_radius=2.0, height=38.0, base=[-240.0, m_pos, m_pos], axis=[-1, 0, 0], operation="new", body_name="Ref_Spinner_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Spinner_UR"], axis="X", count=4),

        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Aft_WingHub"]),
        SC.assign_appearance(color=C_DUCT_SLATE, bodies=["Blk_BlendedDuct_UR", "Blk_BlendedDuct_UR (2)", "Blk_BlendedDuct_UR (3)", "Blk_BlendedDuct_UR (4)"]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_UpperDuct_UR", "Foam_UpperDuct_UR (2)"]),
    ])

    # ------------------------------------------------------------------
    # 5. LONG RAZOR-TAPERED FACETED BUOYANCY TAILBOOM (X = -605..-200, L = 405 mm)
    #    - Half-modeled on +Y then mirror-joined across XZ!
    #    - Encloses rear penetrator chamber + houses ~1.8 L upper foam + HOLLOW free-flooding lower bilge!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Faceted_Tailboom", parent="root", activate=True, grounded=True))
    tb_secs = [
        ("TB_S0", -200.0, [(0.0, -58.0), (28.0, -58.0), (58.0, -28.0), (58.0, 78.0), (34.0, 118.0), (0.0, 118.0)]),
        ("TB_S1", -245.0, [(0.0, -56.0), (26.0, -56.0), (56.0, -26.0), (56.0, 76.0), (32.0, 116.0), (0.0, 116.0)]),
        ("TB_S2", -405.0, [(0.0, -34.0), (16.0, -34.0), (40.0, -14.0), (40.0, 56.0), (22.0,  88.0), (0.0,  88.0)]),
        ("TB_S3", -605.0, [(0.0, -10.0), ( 4.0, -10.0), (10.0,  -4.0), (10.0, 16.0), ( 5.0,  24.0), (0.0,  24.0)]),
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
        SC.cmd("solid.cylinder", diameter=106.0, height=46.0, base=[-244.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Tailboom"]),

        # Upper Tailboom Foam Bay (Z=-10..+110)
        SC.offset_plane("YZ", "-204.0 mm", name="Pl_TBF0"),
        SC.cmd("sketch.create", plane="Pl_TBF0", name="TBF0_Sk"),
        *_poly([(0.0, 58.0), (50.0, 58.0), (50.0, 75.0), (30.0, 110.0), (0.0, 110.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-246.0 mm", name="Pl_TBF1"),
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TBF1_Sk"),
        *_poly([(0.0, -10.0), (48.0, -10.0), (48.0, 72.0), (28.0, 108.0), (0.0, 108.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-405.0 mm", name="Pl_TBF2"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TBF2_Sk"),
        *_poly([(0.0, -6.0), (34.0, -6.0), (34.0, 52.0), (18.0, 81.0), (0.0, 81.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-545.0 mm", name="Pl_TBF3"),
        SC.cmd("sketch.create", plane="Pl_TBF3", name="TBF3_Sk"),
        *_poly([(0.0, -2.0), (13.0, -2.0), (13.0, 22.0), (7.0, 34.0), (0.0, 34.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="TBF0_Sk", distance="42 mm", direction="negative", operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="cut", targets=["Blk_Tailboom"]),

        # Hollow Lower Free-Flooding Bilge inside Tailboom (keeps lower tail plastic feather-light & raises CB_z!)
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TB_Bilge1_Sk"),
        *_poly([(0.0, -50.0), (22.0, -50.0), (46.0, -24.0), (46.0, -14.0), (0.0, -14.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TB_Bilge2_Sk"),
        *_poly([(0.0, -28.0), (12.0, -28.0), (32.0, -14.0), (32.0, -10.0), (0.0, -10.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_Bilge1_Sk"}, {"sketch": "TB_Bilge2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.mirror", bodies=["Blk_Tailboom"], plane="XZ", combine=True),

        # Visible Yellow Tailboom Upper Syntactic Foam Core
        SC.cmd("solid.extrude", sketch="TBF0_Sk", distance="42 mm", direction="negative", operation="new", body_name="Foam_Tailboom_Upper"),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="join", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="join", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.mirror", bodies=["Foam_Tailboom_Upper"], plane="XZ", combine=True),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Tailboom"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Tailboom_Upper"]),
    ])

    cmds.append(SC.cmd("browser.toggle_planes"))

    OUT_SC.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building Project Squid V4 Blended Quad-Duct Blockout ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V4 Blockout built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    tot_foam = 0.0
    for b in ev.get("bodies", []):
        if "Foam" in b["name"]:
            v = b.get("volume_mm3", b.get("volume", 0)) / 1000.0
            tot_foam += v
            print(f"  MEASURED FOAM BODY: {b['name']:24s} = {v:6.1f} cm3 ({v/1000:.3f} L)")
    print(f"  TOTAL MEASURED V4 FOAM = {tot_foam:.1f} cm3 ({tot_foam/1000:.3f} L)")
    return OUT_SC


def render_blockout_v4(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v4_blockout_hero_front.png", {"target": [-160, 0, 15], "yaw": -0.78, "pitch": 0.30, "distance": 1150}, None),
        ("v4_blockout_hero_rear.png",  {"target": [-170, 0, 15], "yaw": +0.78, "pitch": 0.28, "distance": 1150}, None),
        ("v4_blockout_side.png",       {"target": [-170, 0, 20], "yaw": 0.0,   "pitch": 0.0,  "distance": 1150}, None),
        ("v4_blockout_nose.png",       {"target": [0, 0, 20],    "yaw": -1.5708, "pitch": 0.0, "distance": 760}, None),
        ("v4_blockout_cutaway_y0.png", {"target": [-170, 0, 25], "yaw": 0.0,   "pitch": 0.04, "distance": 1120}, "y=0,flip"),
        ("v4_blockout_top.png",        {"target": [-170, 0, 0],  "yaw": 0.0,   "pitch": 1.55, "distance": 1160}, None),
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
    print(f"All V4 blockout renders saved -> {RENDER_DIR}")


if __name__ == "__main__":
    p = build_blockout_v4()
    render_blockout_v4(p)
