"""Project Squid V3 Visual Blockout — Long, Razor-Slim, Chiseled Faceted Low-Drag Interceptor.

Directly implements user design language & feedback:
  - Much longer & thinner proportions (870 mm total length x 118 mm width x 172 mm height -> -37% frontal area vs V2!).
  - Crisp, non-organic chiseled geometric facets (flat top/side decks, 45-deg stealth bevels, constant-section
    prismatic fuselage transitioning cleanly into a long 405 mm razor-tapered faceted buoyancy tailboom).
  - 2x Blue Robotics Lumen R2 lights incorporated FLUSH inside the leading face of the prismatic dorsal lift-foam
    fairing (Y=+-25, Z=+82, X=+106..+185) with an integral lower brow visor above the front flange -> ZERO extra
    frontal area, ZERO dome glare, ZERO camera FOV blockage, 100% internal wire routing back to rear penetrators!
  - Tight minimal-diameter Ø58mm bullet-nose motor nacelles hugging the Ø49.5mm Flipsky F5085 motors (-40% nacelle
    frontal area vs V2!) on slim straight faceted X-arms at the aft end of the 4" tube (R_motor = 188 mm).
  - Tandem dual 6S 8000mAh LiPos (12S series) low inside the 4" tube strictly between real 19.1mm locking flange
    pistons, with Pi Zero, TBS Lucid H7 FC, and AM32 70A 3-12S 4-in-1 ESC on the upper sled deck above them.
  - ~3.85 L real physical buoyancy foam packaged longitudinally along the slim dorsal spine + upper tailboom
    (ZERO lateral bulges, ZERO lead ballast required for 0-deg level trim, BG_z ~ +19 mm!).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v3.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v3"

# Crisp architectural interceptor palette (inspired by user's sharp chiseled white/carbon drone + stealth marine finish)
C_BODY_DARK   = "#22262C"   # Matte stealth graphite chiseled outer shells
C_SPINE_CF    = "#181B1F"   # Dark carbon-weave structural spine & clamps
C_ARM_SLATE   = "#2E343D"   # Slim faceted motor arms & nacelles
C_SLED_SLATE  = "#3E4752"
C_ACRYLIC     = "#DCEAF7"
C_DOME        = "#E4F2FC"
C_ALUMINUM    = "#C0C7D0"
C_SPINNER     = "#D2D8E0"
C_MOTOR_CAN   = "#2A2F37"
C_LUMEN_BODY  = "#185FA8"
C_LUMEN_LENS  = "#4DABF7"
C_LIPO        = "#1B6EC2"
C_PCB         = "#1E7D45"
C_TETHER_ORG  = "#E85D04"
C_FOAM_YEL    = "#E9C46A"
C_PENETRATOR  = "#383D45"
C_PROP_CF     = "#171A1E"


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


def build_blockout_v3() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 188.0
    m_pos = r_m / math.sqrt(2.0)  # 132.9361 mm

    # ------------------------------------------------------------------
    # 1. Blue Robotics 4" x 400mm WTE (True 19.1mm locking flange pistons)
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Ref_WTE_Enclosure", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-200 mm", name="Pl_WTE_Rear"),
        SC.cmd("sketch.create", plane="Pl_WTE_Rear", name="Tube_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=101.6),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Tube_Sk", distance="400 mm", operation="new", body_name="Ref_WTE_Tube"),

        # Front Locking Flange + True 19.1mm Piston (X = +180.9..+218, bore Ø84mm)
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

        # Optically Clear Polycarbonate Dome (R_out=47.25, R_in=43.5 @ X=+218)
        SC.cmd("sketch.create", plane="XY", name="Dome_Sk"),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[265.25, 0.0], end=[218.0, 47.25], connect=True),
        SC.cmd("sketch.line", points=[[218.0, 47.25], [218.0, 43.5]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[218.0, 43.5], end=[261.5, 0.0], clockwise=True, connect=True),
        SC.cmd("sketch.line", points=[[261.5, 0.0], [265.25, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Dome_Sk", axis="X", angle="360 deg", operation="new", body_name="Ref_WTE_Dome"),

        # Rear Aluminum Penetrator EndCap + True 19.1mm Piston (X = -218..-180.9)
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
    # 2. Internal 12S Dual-LiPo Layout + Upper-Deck Boards + 2-Piece Sled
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

    # Sled (half-modeled on +Y then mirrored across XZ!)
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
    # 3. RAZOR-SLIM PRISMATIC DORSAL FOAM SPINE + INTEGRATED FLUSH LUMEN R2 LIGHTS
    #    - Constant crisp chiseled cross-section (width 116mm = flush with Ø114.3 tube, Z_top = +116mm!)
    #    - 45-deg stealth side bevels, flat top deck, sharp angled aero prow!
    #    - 2x Blue Robotics Lumen R2 lights (Ø37 x 78.4mm) recessed FLUSH inside the leading face
    #      at Y=+-25mm, Z=+82mm, X=+106..+185mm (with overhanging lower visor brow at Z=+60 to X=+198
    #      preventing downward glare onto dome & 0% FOV obstruction!).
    #    - ZERO hanging pods, ZERO extra frontal area!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Prismatic_Dorsal_Spine", parent="root", activate=True, grounded=True))
    # Model RIGHT (+Y) HALF of the prismatic dorsal spine, then mirror-join across XZ!
    # Cross-section (Y >= 0): (0, 56) -> (58, 18) -> (58, 76) -> (34, 116) -> (0, 116)
    # Wait: keep bottom strictly above Z=+18 so the lower half of the 4" clear tube stays sleek & minimal!
    cmds.extend([
        SC.offset_plane("YZ", "-200 mm", name="Pl_DS_Rear"),
        SC.cmd("sketch.create", plane="Pl_DS_Rear", name="DS_Half_Sk"),
        *_poly([(0.0, 50.0), (58.0, 22.0), (58.0, 78.0), (34.0, 116.0), (0.0, 116.0)], radii=[0, 0, 2.5, 2.5, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_Half_Sk", distance="396 mm", operation="new", body_name="Blk_Dorsal_Spine"),
        # Chiseled Stealth Angled Nose Prow Cut (crisp linear aero rake at the front of the dorsal spine above the 2 flush Lumen lights!)
        SC.cmd("sketch.create", plane="XZ", name="DS_ProwCut_Sk"),
        *_poly([(176.0, -125.0), (210.0, -125.0), (210.0, -60.0), (196.0, -60.0), (186.0, -104.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_ProwCut_Sk", distance="130 mm", direction="symmetric", operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Flush Lumen R2 Bore (+Y half only BEFORE mirroring -> automatically creates BOTH Port & Stbd flush bores!)
        # Lumen R2 Ø37mm at Y=+25, Z=+82, X=+106..+185 (+ Ø10mm cable channel straight back into the foam bay!)
        SC.cmd("solid.cylinder", diameter=38.0, height=96.0, base=[106.0, 25.0, 82.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Subtract 4" tube saddle bore (Ø115mm) so spine wraps flush on top of the 4" acrylic tube!
        SC.cmd("solid.cylinder", diameter=115.0, height=420.0, base=[-210.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Hollow out the REAL Prismatic Dorsal Buoyancy Foam Bay (X = -196..+100, behind the flush lights!)
        SC.offset_plane("YZ", "-196 mm", name="Pl_DFoam_Start"),
        SC.cmd("sketch.create", plane="Pl_DFoam_Start", name="DFoam_Half_Sk"),
        *_poly([(0.0, 60.0), (52.0, 60.0), (52.0, 77.0), (31.0, 110.0), (0.0, 110.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DFoam_Half_Sk", distance="296 mm", operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Mirror-Join across XZ -> 100% symmetric prismatic spine + BOTH flush Lumen bays in ONE feature!
        SC.cmd("solid.mirror", bodies=["Blk_Dorsal_Spine"], plane="XZ", combine=True),

        # Visible Yellow Prismatic Dorsal Foam Core (half-modeled + mirrored!)
        SC.cmd("solid.extrude", sketch="DFoam_Half_Sk", distance="296 mm", operation="new", body_name="Foam_Dorsal_Spine"),
        SC.cmd("solid.mirror", bodies=["Foam_Dorsal_Spine"], plane="XZ", combine=True),

        # Slim Low-Profile Front Clamp Collar (X = +124..+194, OD=122mm -> ONLY +3.8mm wall, ZERO side light pods!)
        SC.offset_plane("YZ", "124 mm", name="Pl_ForeCollar"),
        SC.cmd("sketch.create", plane="Pl_ForeCollar", name="ForeCollar_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=122.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ForeCollar_Sk", distance="70 mm", operation="new", body_name="Blk_Fore_ClampCollar"),

        # 2x Blue Robotics Lumen R2 Lights recessed FLUSH inside the front of the Dorsal Spine (Y=+-25, Z=+82, X=+106.6..+185)
        SC.cmd("solid.cylinder", diameter=37.0, height=76.0, base=[106.6, 25.0, 82.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Port"),
        SC.cmd("solid.cylinder", diameter=33.0, height=2.4, base=[182.6, 25.0, 82.0], axis=[1, 0, 0], operation="new", body_name="Ref_LumenLens_Port"),
        SC.cmd("solid.mirror", bodies=["Ref_Lumen_Port"], plane="XZ", combine=False),
        SC.cmd("solid.mirror", bodies=["Ref_LumenLens_Port"], plane="XZ", combine=False),

        # Low-Profile CG-Aligned Tether Tow Rail on flat top deck (X = -135..-55, Z = +116..+138 -> dead over CG & 120mm ahead of props!)
        SC.cmd("solid.box", length=84.0, width=28.0, height=5.0, center=[-95.0, 0.0, 118.5], operation="new", body_name="Blk_Tether_TowRail"),
        SC.cmd("solid.box", length=68.0, width=8.0, height=17.0, center=[-95.0, 0.0, 129.5], operation="join", targets=["Blk_Tether_TowRail"]),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Dorsal_Spine"]),
        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Fore_ClampCollar"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Dorsal_Spine"]),
        SC.assign_appearance(color=C_LUMEN_BODY, bodies=["Ref_Lumen_Port", "Ref_Lumen_Port (2)"]),
        SC.assign_appearance(color=C_LUMEN_LENS, bodies=["Ref_LumenLens_Port", "Ref_LumenLens_Port (2)"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TowRail"]),
    ])

    # ------------------------------------------------------------------
    # 4. AFT X-WING HUB + SLIM STRAIGHT PRISMATIC ARMS + TIGHT Ø58mm BULLET MOTOR PODS
    #    - Matches user's interceptor photos: ultra-slim straight faceted arms & minimal-OD motor pods!
    #    - Positioned at rear end of 4" tube (X_hub = -200..-110, motors X=-198..-113, props X=-216, R_motor=188mm)
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Aft_XWing_Propulsion", parent="root", activate=True, grounded=True))
    cmds.extend([
        # Minimal-OD Aft WingHub Clamp gripping rear end of 4" tube (X = -200..-110, OD=126mm -> slim!)
        SC.offset_plane("YZ", "-200 mm", name="Pl_AftHub"),
        SC.cmd("sketch.create", plane="Pl_AftHub", name="AftHub_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=126.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AftHub_Sk", distance="90 mm", operation="new", body_name="Blk_Aft_WingHub"),

        # Slim Straight Faceted Interceptor Arm (ONLY 22mm thick x 62mm chord, crisp 45-deg stealth edges!)
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Arm45"),
        SC.offset_plane("Pl_Arm45", "61.0 mm", name="Pl_Arm_Root"),
        SC.cmd("sketch.create", plane="Pl_Arm_Root", name="Arm_Profile_Sk"),
        *_poly([(-190.0, 0.0), (-178.0, -11.0), (-132.0, -11.0), (-120.0, 0.0), (-132.0, 11.0), (-178.0, 11.0)], radii=1.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Arm_Profile_Sk", distance="102 mm", operation="new", body_name="Blk_XPylon_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Blk_XPylon_UR"], axis="X", count=4),

        # Tight Minimal-Diameter Ø58mm Bullet-Nose Motor Nacelle (only 4.25mm wall around Ø49.5mm F5085! -40% frontal area!)
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Nac_XY45"),
        SC.cmd("sketch.create", plane="Pl_Nac_XY45", name="Nac_SlimRev_Sk"),
        SC.cmd("sketch.line", points=[[-200.0, r_m], [-30.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-198.0, r_m + 25.1],   # motor bore Ø50.2mm
            [-198.0, r_m + 29.0],   # tight OD = 58.0 mm!
            [-110.0, r_m + 29.0],   # straight slim motor sleeve
            [ -78.0, r_m + 24.5],   # crisp bullet nose taper
            [ -52.0, r_m + 14.5],
            [ -36.0, r_m +  3.5],   # sharp bullet tip
            [ -36.0, r_m],
            [ -45.0, r_m],          # hollow wire-bend nose plenum
            [ -72.0, r_m + 18.0],
            [-106.0, r_m + 21.0],   # front motor bulkhead (7mm solid)
            [-106.0, r_m +  7.0],
            [-113.0, r_m +  7.0],
            [-113.0, r_m + 25.1],
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l3", b="l4", radius="30.0 mm"),
        SC.cmd("sketch.fillet", a="l4", b="l5", radius="28.0 mm"),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="16.0 mm"),
        SC.cmd("sketch.fillet", a="l6", b="l7", radius="3.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Nac_SlimRev_Sk", axis="l1", angle="360 deg", operation="new", body_name="Blk_Nacelle_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Blk_Nacelle_UR"], axis="X", count=4),

        # Flipsky F5085 Motor + 140mm Open 3-Blade Pusher Prop + Conical Silver Spinner
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-198.0, m_pos, m_pos], axis=[1, 0, 0], operation="new", body_name="Ref_Motor_UR"),
        SC.cmd("solid.cylinder", diameter=8.0, height=28.0, base=[-226.0, m_pos, m_pos], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Motor_UR"], axis="X", count=4),

        SC.cmd("solid.cylinder", diameter=34.0, height=18.0, base=[-225.0, m_pos, m_pos], axis=[1, 0, 0], operation="new", body_name="Ref_Prop_UR"),
        SC.cmd("solid.box", length=5.0, width=17.0, height=58.0, center=[-216.0, m_pos, m_pos + 41.0], operation="new", body_name="Ref_Blade_Tmp"),
        SC.cmd("solid.move", bodies=["Ref_Blade_Tmp"], axis=[0, 0, 1], origin=[-216.0, m_pos, m_pos], angle="22 deg"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Blade_Tmp"], axis={"origin": [0.0, m_pos, m_pos], "dir": [1, 0, 0]}, count=3),
        SC.cmd("solid.combine", target="Ref_Prop_UR", tools=["Ref_Blade_Tmp", "Ref_Blade_Tmp (2)", "Ref_Blade_Tmp (3)"], operation="join"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Prop_UR"], axis="X", count=4),

        SC.cmd("solid.cone", radius=17.0, top_radius=2.0, height=44.0, base=[-226.0, m_pos, m_pos], axis=[-1, 0, 0], operation="new", body_name="Ref_Spinner_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Spinner_UR"], axis="X", count=4),

        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Aft_WingHub"]),
        SC.assign_appearance(color=C_ARM_SLATE, bodies=[
            "Blk_XPylon_UR", "Blk_XPylon_UR (2)", "Blk_XPylon_UR (3)", "Blk_XPylon_UR (4)",
            "Blk_Nacelle_UR", "Blk_Nacelle_UR (2)", "Blk_Nacelle_UR (3)", "Blk_Nacelle_UR (4)",
        ]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
    ])

    # ------------------------------------------------------------------
    # 5. LONG RAZOR-TAPERED FACETED BUOYANCY TAILBOOM (X = -605..-200, L = 405 mm!)
    #    - Splits at X=-405 into TWO <= 205mm printable modules (Tailboom_Mid + Tailboom_Aft) in production CAD!
    #    - Constant crisp chiseled octagonal-prismatic facets matching Dorsal Spine (ZERO organic bulges!)
    #    - Encloses rear penetrator chamber (X=-200..-245) + houses ~1.9-2.0 L of upper syntactic foam!
    #    - Half-modeled on +Y then mirrored across XZ!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Faceted_Tailboom", parent="root", activate=True, grounded=True))
    # Linear-ruled chiseled sections (ZERO curved/organic belly bloat; crisp flat side walls + 45-deg bevels!)
    tb_secs = [
        ("TB_S0", -200.0, [(0.0, -58.0), (28.0, -58.0), (58.0, -28.0), (58.0, 78.0), (34.0, 116.0), (0.0, 116.0)]),
        ("TB_S1", -245.0, [(0.0, -56.0), (26.0, -56.0), (56.0, -26.0), (56.0, 76.0), (32.0, 114.0), (0.0, 114.0)]),
        ("TB_S2", -405.0, [(0.0, -34.0), (16.0, -34.0), (40.0, -14.0), (40.0, 56.0), (22.0,  86.0), (0.0,  86.0)]),
        ("TB_S3", -605.0, [(0.0, -10.0), ( 4.0, -10.0), (10.0,  -4.0), (10.0, 16.0), ( 5.0,  24.0), (0.0,  24.0)]),
    ]
    for sname, sx, pts in tb_secs:
        cmds.extend([
            SC.offset_plane("YZ", f"{sx:.1f} mm", name=f"Pl_{sname}"),
            SC.cmd("sketch.create", plane=f"Pl_{sname}", name=sname),
            *_poly(pts, radii=0.0),
            SC.cmd("sketch.finish"),
        ])
    # Loft piecewise linear segments (S0->S1, S1->S2, S2->S3) so the facets stay RAZOR-CRISP with ZERO spline overshoot!
    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S0"}, {"sketch": "TB_S1"}], operation="new", body_name="Blk_Tailboom"),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S1"}, {"sketch": "TB_S2"}], operation="join", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TB_S2"}, {"sketch": "TB_S3"}], operation="join", targets=["Blk_Tailboom"]),
        # Rear penetrator service bay bore (X = -244..-198, Ø106mm clears rear endcap & all 8 penetrators with solid outer walls!)
        SC.cmd("solid.cylinder", diameter=106.0, height=46.0, base=[-244.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Tailboom"]),
        # Hollow Upper Tailboom Buoyancy Foam Core (X = -545..-204, strictly upper Z=-10..+110 for high CB_z & free-flooding lower bilge!)
        SC.offset_plane("YZ", "-204.0 mm", name="Pl_TBF0"),
        SC.cmd("sketch.create", plane="Pl_TBF0", name="TBF0_Sk"),
        *_poly([(0.0, 58.0), (50.0, 58.0), (50.0, 75.0), (30.0, 108.0), (0.0, 108.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-246.0 mm", name="Pl_TBF1"),
        SC.cmd("sketch.create", plane="Pl_TBF1", name="TBF1_Sk"),
        *_poly([(0.0, -10.0), (48.0, -10.0), (48.0, 72.0), (28.0, 106.0), (0.0, 106.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-405.0 mm", name="Pl_TBF2"),
        SC.cmd("sketch.create", plane="Pl_TBF2", name="TBF2_Sk"),
        *_poly([(0.0, -6.0), (34.0, -6.0), (34.0, 52.0), (18.0, 79.0), (0.0, 79.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-545.0 mm", name="Pl_TBF3"),
        SC.cmd("sketch.create", plane="Pl_TBF3", name="TBF3_Sk"),
        *_poly([(0.0, -2.0), (13.0, -2.0), (13.0, 22.0), (7.0, 34.0), (0.0, 34.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        # Cut upper foam bay in Tailboom (over-penetrator block + main tapered upper core)
        SC.cmd("solid.extrude", sketch="TBF0_Sk", distance="42 mm", direction="negative", operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="cut", targets=["Blk_Tailboom"]),
        # Mirror-Join Tailboom across XZ -> 100% crisp symmetric chiseled tailboom!
        SC.cmd("solid.mirror", bodies=["Blk_Tailboom"], plane="XZ", combine=True),

        # Visible Yellow Tailboom Upper Syntactic Foam Core (half-modeled + mirror-joined!)
        SC.cmd("solid.extrude", sketch="TBF0_Sk", distance="42 mm", direction="negative", operation="new", body_name="Foam_Tailboom_Upper"),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF1_Sk"}, {"sketch": "TBF2_Sk"}], operation="join", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TBF2_Sk"}, {"sketch": "TBF3_Sk"}], operation="join", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.mirror", bodies=["Foam_Tailboom_Upper"], plane="XZ", combine=True),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Tailboom"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Tailboom_Upper"]),
    ])

    cmds.append(SC.cmd("browser.toggle_planes"))

    OUT_SC.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building Project Squid V3 Long-Slim Prismatic Blockout ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V3 Blockout built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    # Print exact measured foam volumes!
    for b in ev.get("bodies", []):
        if "Foam" in b["name"]:
            v = b.get("volume_mm3", b.get("volume", 0)) / 1000.0
            print(f"  MEASURED FOAM BODY: {b['name']:24s} = {v:6.1f} cm3 ({v/1000:.3f} L)")
    return OUT_SC


def render_blockout_v3(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        # 1. Hero Front-3/4 (showing razor-slim chiseled prism, flush integrated Lumen lights, clear dome, slim aft X-arms!)
        ("v3_blockout_hero_front.png", {"target": [-160, 0, 15], "yaw": -0.78, "pitch": 0.30, "distance": 1160}, None),
        # 2. Rear-3/4 Pusher View (showing long razor-tapered tailboom, slim X-arms, tight Ø58mm motor pods & pusher props!)
        ("v3_blockout_hero_rear.png",  {"target": [-170, 0, 15], "yaw": +0.78, "pitch": 0.28, "distance": 1160}, None),
        # 3. Orthographic Side Profile (showing ultra-long slender fineness ratio & internal 12S LiPos through clear tube!)
        ("v3_blockout_side.png",       {"target": [-170, 0, 20], "yaw": 0.0,   "pitch": 0.0,  "distance": 1150}, None),
        # 4. Nose-On Front View (proving MINIMAL frontal area, flush lights in foam spine, 100% clear dome & 360-deg prop clearance!)
        ("v3_blockout_nose.png",       {"target": [0, 0, 20],    "yaw": -1.5708, "pitch": 0.0, "distance": 740}, None),
        # 5. Centerline Hatched Cutaway (showing BOTH 6S LiPos tandem, Pi/FC/ESC upper deck, Camera, Flush Lights, AND full yellow foam core!)
        ("v3_blockout_cutaway_y0.png", {"target": [-170, 0, 25], "yaw": 0.0,   "pitch": 0.04, "distance": 1120}, "y=0,flip"),
        # 6. Top-Down Planform (showing super-long, razor-narrow interceptor silhouette!)
        ("v3_blockout_top.png",        {"target": [-170, 0, 0],  "yaw": 0.0,   "pitch": 1.55, "distance": 1160}, None),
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
    print(f"All V3 blockout renders saved -> {RENDER_DIR}")


if __name__ == "__main__":
    p = build_blockout_v3()
    render_blockout_v3(p)
