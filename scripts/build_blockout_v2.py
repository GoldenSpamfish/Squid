"""Project Squid V2 Visual Blockout (Aft-Wing + 12S Dual-LiPo + Full 4L Buoyancy Architecture).

Purpose: Fast, proportion-accurate, zero-interference 3D blockout for user layout review BEFORE
detailing fasteners, fillets, and DFM features in the production master CAD.

Key V2 Architecture:
  - 4" (100mm) x 400mm Blue Robotics acrylic tube (X = -200..+200) with TRUE 19.1mm locking flange pistons.
  - BOTH Zeee 6S 8000mAh LiPos (166 x 62.2 x 43.8 mm) in TANDEM low inside tube for 12S series (44.4V):
      * Fore LiPo: X = +14..+180 (Z = -35.8..+8.0)
      * Aft  LiPo: X = -180..-14 (Z = -35.8..+8.0)
      * Center 28mm 12S series-jumper & power bus bay: X = -14..+14
  - Internal boards on upper sled deck (Z = +18..+28) directly above both batteries:
      * Pi Zero (X = +85), TBS Lucid H7 FC (X = -45), AM32 70A 3-12S 4-in-1 ESC (X = -125)
      * USB Camera on front stalk centered in polycarbonate dome (X = +194..+220)
  - AFT X-Wing & 4x Flipsky F5085 Propulsion Cluster moved to REAR of tube (X_hub = -200..-100,
    motor cans X = -198..-113, pusher props X = -216, spinners X = -226..-268, R_motor = 195 mm):
      * Motor cables route directly down hollow aft X-pylons straight into rear M14 WetLink penetrators!
      * 2x UPPER bullet nacelle noses foam-filled (~0.75 L @ Z=+138mm); 2x LOWER vented free-flooding!
  - Full ~4.0 L real syntactic/closed-cell buoyancy volume:
      * Blended Aft Dorsal Buoyancy Carapace (X = -200..+6, ~1.85 L)
      * Tapered Upper Tailcone Buoyancy Bay (X = -410..-200, ~1.15 L)
      * 2x Upper Nacelle Foam Noses (~0.75 L) + Fore Trim Fairing (~0.25 L)
      * CG-aligned 5-position Tether Tow Rail at X = -115..-30 (~100mm ahead of props!)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v2.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v2"

# Palette
C_CARBON_BODY = "#1F2227"
C_CARBON_WING = "#262A30"
C_CARBON_TRIM = "#2F343C"
C_SLED_SLATE  = "#3E4752"
C_ACRYLIC     = "#DCEAF7"
C_DOME        = "#E4F2FC"
C_ALUMINUM    = "#B5BCC6"
C_SPINNER     = "#CFD6DF"
C_MOTOR_CAN   = "#2B3038"
C_LUMEN       = "#1C7ED6"
C_LIPO        = "#1B6EC2"
C_PCB         = "#1E7D45"
C_TETHER_ORG  = "#E85D04"
C_FOAM_YEL    = "#E9C46A"
C_PENETRATOR  = "#383D45"
C_PROP_CF     = "#171A1E"
C_BALLAST     = "#5A5F66"


def _poly(pts: List[Tuple[float, float]], radii=0.0) -> List[SC.Cmd]:
    """Quick closed polygon helper for blockout sketches."""
    cmds = [SC.cmd("sketch.line", points=[[p[0], p[1]] for p in pts], closed=True, infer=False)]
    n = len(pts)
    if isinstance(radii, (int, float)):
        rlist = [float(radii)] * n
    else:
        rlist = [float(r) for r in radii]
    for i, r in enumerate(rlist):
        if r > 0.05:
            a = f"l{n if i == 0 else i}"
            b = f"l{i + 1}"
            cmds.append(SC.cmd("sketch.fillet", a=a, b=b, radius=f"{r:.2f} mm"))
    return cmds


def build_blockout_v2() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 200.0
    m_pos = r_m / math.sqrt(2.0)  # 141.4214 mm

    # ------------------------------------------------------------------
    # 1. Blue Robotics 4" x 400mm WTE (True 19.1mm locking pistons!)
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Ref_WTE_Enclosure", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-200 mm", name="Pl_WTE_Rear"),
        SC.cmd("sketch.create", plane="Pl_WTE_Rear", name="Tube_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=101.6),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Tube_Sk", distance="400 mm", operation="new", body_name="Ref_WTE_Tube"),

        # Front Locking Flange + True 19.1mm Piston (X = +180.9..+218, inner bore Ø84mm)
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

        # Front Optically Clear Polycarbonate Dome (R_out=47.25, R_in=43.5 centered at X=+218)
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
        # Camera PCB (X=+194..+200) + M12 lens (X=+200..+220) dead-center in dome!
        SC.cmd("solid.box", length=6.0, width=32.0, height=32.0, center=[197.0, 0.0, 0.0], operation="new", body_name="Ref_Camera_USB"),
        SC.cmd("solid.cylinder", diameter=15.0, height=20.0, base=[200.0, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),
        # TWO Zeee 6S 8000mAh LiPos (166 x 62.2 x 43.8 mm) in TANDEM for 12S series!
        # Fore LiPo: X = +14..+180 (ctr +97, Z = -35.8..+8.0 -> ctr -13.9)
        # Aft  LiPo: X = -180..-14 (ctr -97, Z = -35.8..+8.0 -> ctr -13.9)
        # Leaves 28mm center bay (X = -14..+14) for 12S series XT90/EC5 jumper + power feed straight up to ESC!
        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[+97.0, 0.0, -13.9], operation="new", body_name="Ref_LiPo_6S_Fore"),
        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[-97.0, 0.0, -13.9], operation="new", body_name="Ref_LiPo_6S_Aft"),
        # Boards mounted ABOVE the batteries on the upper sled deck (Z_bot = +18.0 -> well inside R=50.8 tube!)
        SC.cmd("solid.box", length=65.0, width=30.0, height=8.0, center=[+85.0, 0.0, 22.0], operation="new", body_name="Ref_PiZero"),
        SC.cmd("solid.box", length=36.0, width=36.0, height=8.0, center=[-45.0, 0.0, 22.0], operation="new", body_name="Ref_FC_LucidH7"),
        SC.cmd("solid.box", length=45.0, width=45.0, height=10.0, center=[-125.0, 0.0, 23.0], operation="new", body_name="Ref_ESC_4in1"),
        SC.assign_appearance(color=C_LIPO, bodies=["Ref_LiPo_6S_Fore", "Ref_LiPo_6S_Aft"]),
        SC.assign_appearance(color=C_PCB, bodies=["Ref_PiZero", "Ref_FC_LucidH7", "Ref_ESC_4in1"]),
        SC.assign_appearance(color="#111317", bodies=["Ref_Camera_USB"]),
    ])

    # Internal 2-Piece Dual-Battery Sled (fits strictly between real 19.1mm pistons X=-180.5..+180.5 + narrow camera stalk to +194!)
    cmds.append(SC.new_component("Blk_Internal_Sled", parent="root", activate=True, grounded=True))
    sled_pts = [(-20.0, -44.0), (20.0, -44.0), (33.0, -37.0), (33.0, 18.0), (-33.0, 18.0), (-33.0, -37.0)]
    cmds.extend([
        SC.offset_plane("YZ", "-180.5 mm", name="Pl_Sled_Rear"),
        SC.cmd("sketch.create", plane="Pl_Sled_Rear", name="Sled_Outer_Sk"),
        *_poly(sled_pts, radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Sled_Outer_Sk", distance="361 mm", operation="new", body_name="Blk_Sled_Main"),
        # Cut FULL-LENGTH open tandem dual-battery + center-wire bay (X = -180.5..+180.5, open sides, leaving top deck Z=+8.5..+18 & keel Z=-44..-36.2!)
        SC.cmd("sketch.create", plane="XZ", name="Sled_DualBay_Sk"),
        *_poly([(-182.0, -8.5), (182.0, -8.5), (182.0, 36.2), (-182.0, 36.2)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Sled_DualBay_Sk", distance="80 mm", direction="symmetric", operation="cut", targets=["Blk_Sled_Main"]),
        # Add clean front camera nose stalk passing INSIDE the Ø84mm front flange bore (X=+180.5..+194, 40x40mm)
        SC.cmd("solid.box", length=14.0, width=40.0, height=40.0, center=[187.0, 0.0, 0.0], operation="join", targets=["Blk_Sled_Main"]),
        # Add 2 slim vertical tie-pillars at X=+-176 (outside batteries X=+-180? Wait: put thin 6mm vertical posts on outer edge at X=0 Y=+-33? Better: leave X=-14..+14 open, add 2 structural webs at X=+-4, Y=+-30, or solid 6mm end bulkheads outside +-180!)
        # Actually put the vertical tie walls at X = -3..+3 ONLY on the left/right edges? Even cleaner: top deck + bottom keel join at front camera plate X=+180.5 AND rear bridge X=-180.5 (40mm wide at center, clearing piston!)
        SC.assign_appearance(color=C_SLED_SLATE, bodies=["Blk_Sled_Main"]),
    ])

    # ------------------------------------------------------------------
    # 3. Fore Clamp + Recessed 2x Lumen R2 Lights + Removable Front Keel Trim Pocket
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Fore_Lights", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "110 mm", name="Pl_FC_Start"),
        SC.cmd("sketch.create", plane="Pl_FC_Start", name="FC_Ring_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=136.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="FC_Ring_Sk", distance="84 mm", operation="new", body_name="Blk_Fore_Clamp"),
        # Lower keel trim ballast housing (holds ~0.4-0.55 kg removable lead bar to dial exact 0 deg level pitch!)
        SC.cmd("solid.box", length=78.0, width=52.0, height=18.0, center=[150.0, 0.0, -68.0], operation="new", body_name="Blk_Fore_KeelBallast"),
    ])
    for tag, sy in (("Port", +82.0), ("Stbd", -82.0)):
        cmds.extend([
            SC.cmd("solid.cylinder", diameter=37.0, height=78.4, base=[106.6, sy, -42.0], axis=[1, 0, 0], operation="new", body_name=f"Ref_Lumen_{tag}"),
            SC.cmd("solid.cylinder", diameter=47.0, height=84.0, base=[101.0, sy, -42.0], axis=[1, 0, 0], operation="new", body_name=f"Blk_LumenPod_{tag}"),
            SC.cmd("solid.cylinder", diameter=37.6, height=80.0, base=[106.0, sy, -42.0], axis=[1, 0, 0], operation="cut", targets=[f"Blk_LumenPod_{tag}"]),
            SC.cmd("solid.box", length=80.0, width=28.0, height=22.0, center=[146.0, sy * 0.72, -42.0], operation="join", targets=[f"Blk_LumenPod_{tag}"]),
        ])
    cmds.extend([
        SC.assign_appearance(color=C_CARBON_BODY, bodies=["Blk_Fore_Clamp", "Blk_LumenPod_Port", "Blk_LumenPod_Stbd"]),
        SC.assign_appearance(color=C_LUMEN, bodies=["Ref_Lumen_Port", "Ref_Lumen_Stbd"]),
        SC.assign_appearance(color=C_BALLAST, bodies=["Blk_Fore_KeelBallast"]),
    ])

    # ------------------------------------------------------------------
    # 4. AFT X-Wing Hub + 4x Swept Hydrofoil Pylons + 4x F5085 Bullet Nacelles + Pusher Props
    #    MOVED TO REAR OF 4" TUBE (X_hub = -200..-100, motors X = -198..-113, props X = -216)!
    #    -> Zero long wire runs along fuselage; motor cables drop straight into rear penetrators!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Aft_XWing_Propulsion", parent="root", activate=True, grounded=True))
    cmds.extend([
        # Aft WingHub Clamp gripping rear end of 4" tube (X = -200..-100)
        SC.offset_plane("YZ", "-200 mm", name="Pl_AftHub"),
        SC.cmd("sketch.create", plane="Pl_AftHub", name="AftHub_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=142.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AftHub_Sk", distance="100 mm", operation="new", body_name="Blk_Aft_WingHub"),

        # Swept Hydrofoil X-Pylon UR (r = 68..167mm at 45 deg, swept cleanly aft from X=-106..-192!)
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Pyl45"),
        SC.offset_plane("Pl_Pyl45", "68.0 mm", name="Pl_Pyl_Root"),
        SC.offset_plane("Pl_Pyl45", "167.0 mm", name="Pl_Pyl_Tip"),
        SC.cmd("sketch.create", plane="Pl_Pyl_Root", name="Pyl_Root_Sk"),
        *_poly([(-196.0, 0.0), (-166.0, -14.0), (-122.0, -14.0), (-102.0, 0.0), (-122.0, 14.0), (-166.0, 14.0)], radii=4.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Pyl_Tip", name="Pyl_Tip_Sk"),
        *_poly([(-192.0, 0.0), (-170.0, -12.0), (-132.0, -12.0), (-114.0, 0.0), (-132.0, 12.0), (-170.0, 12.0)], radii=3.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Pyl_Root_Sk"}, {"sketch": "Pyl_Tip_Sk"}], operation="new", body_name="Blk_XPylon_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Blk_XPylon_UR"], axis="X", count=4),

        # Sleek Bullet-Nose Torpedo Motor Nacelle UR (OD = 74mm, barrel X=-198..-113, long ogive bullet nose X=-113..+22 -> houses ~0.38L foam in each UPPER nose!)
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Nac_XY45"),
        SC.cmd("sketch.create", plane="Pl_Nac_XY45", name="Nac_Rev_Sk"),
        SC.cmd("sketch.line", points=[[-200.0, r_m], [30.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-198.0, r_m + 25.2],   # rear barrel inner bore wall
            [-198.0, r_m + 37.0],   # rear barrel OD = 74mm
            [-105.0, r_m + 37.0],   # straight cylindrical mid-section over motor
            [ -55.0, r_m + 33.0],   # sleek bullet taper 1
            [ -10.0, r_m + 22.0],   # sleek bullet taper 2
            [ +24.0, r_m +  5.0],   # bullet tip
            [ +24.0, r_m],          # centerline tip
            [ +15.0, r_m],          # hollow foam nose cavity inner tip
            [ -20.0, r_m + 18.0],   # cavity taper
            [ -70.0, r_m + 28.0],   # cavity max bore
            [-108.0, r_m + 28.0],   # front motor bulkhead wall (5mm solid wall!)
            [-108.0, r_m +  7.0],   # center cable bore
            [-113.0, r_m +  7.0],   # motor face X=-113
            [-113.0, r_m + 25.2],   # motor bore Ø50.4mm
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l3", b="l4", radius="45.0 mm"),
        SC.cmd("sketch.fillet", a="l4", b="l5", radius="45.0 mm"),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="25.0 mm"),
        SC.cmd("sketch.fillet", a="l6", b="l7", radius="4.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Nac_Rev_Sk", axis="l1", angle="360 deg", operation="new", body_name="Blk_Nacelle_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Blk_Nacelle_UR"], axis="X", count=4),

        # Upper-Nacelle Buoyancy Foam Insert (visualized in yellow inside UR & UL nose cones only -> 0.75L high-Z lift!)
        SC.cmd("sketch.create", plane="Pl_Nac_XY45", name="NacFoam_Sk"),
        SC.cmd("sketch.line", points=[[-108.0, r_m], [16.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-106.0, r_m],
            [-106.0, r_m + 26.5],
            [ -68.0, r_m + 26.5],
            [ -22.0, r_m + 16.5],
            [ +12.0, r_m +  2.0],
            [ +12.0, r_m],
        ], closed=True, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NacFoam_Sk", axis="l1", angle="360 deg", operation="new", body_name="Foam_Nacelle_UR"),
        SC.cmd("solid.mirror", bodies=["Foam_Nacelle_UR"], plane="XZ", name="Foam_Nacelle_UL_Mir"),

        # Flipsky F5085 Motor Can (Ø49.5 x 85mm: X=-198..-113) + Shaft (X=-226..-198)
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-198.0, m_pos, m_pos], axis=[1, 0, 0], operation="new", body_name="Ref_Motor_UR"),
        SC.cmd("solid.cylinder", diameter=8.0, height=28.0, base=[-226.0, m_pos, m_pos], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Motor_UR"], axis="X", count=4),

        # Ø140mm 3-Blade Open Pusher Prop (X = -216) + Conical Silver Spinner (X = -226..-270)
        SC.cmd("solid.cylinder", diameter=36.0, height=18.0, base=[-225.0, m_pos, m_pos], axis=[1, 0, 0], operation="new", body_name="Ref_Prop_UR"),
        SC.cmd("solid.box", length=5.0, width=18.0, height=58.0, center=[-216.0, m_pos, m_pos + 41.0], operation="new", body_name="Ref_Blade_Tmp"),
        SC.cmd("solid.move", bodies=["Ref_Blade_Tmp"], axis=[0, 0, 1], origin=[-216.0, m_pos, m_pos], angle="22 deg"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Blade_Tmp"], axis={"origin": [0.0, m_pos, m_pos], "dir": [1, 0, 0]}, count=3),
        SC.cmd("solid.combine", target="Ref_Prop_UR", tools=["Ref_Blade_Tmp", "Ref_Blade_Tmp (2)", "Ref_Blade_Tmp (3)"], operation="join"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Prop_UR"], axis="X", count=4),

        SC.cmd("solid.cone", radius=18.0, top_radius=2.5, height=44.0, base=[-226.0, m_pos, m_pos], axis=[-1, 0, 0], operation="new", body_name="Ref_Spinner_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Spinner_UR"], axis="X", count=4),

        SC.assign_appearance(color=C_CARBON_BODY, bodies=["Blk_Aft_WingHub", "Blk_Nacelle_UR", "Blk_Nacelle_UR (2)", "Blk_Nacelle_UR (3)", "Blk_Nacelle_UR (4)"]),
        SC.assign_appearance(color=C_CARBON_WING, bodies=["Blk_XPylon_UR", "Blk_XPylon_UR (2)", "Blk_XPylon_UR (3)", "Blk_XPylon_UR (4)"]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Nacelle_UR", "Foam_Nacelle_UR (2)"]),
    ])

    # ------------------------------------------------------------------
    # 5. Blended Interceptor Dorsal Buoyancy Carapace (~1.85L Aft + Sleek Fore Cowl)
    #    + CG-Aligned Tether Tow Rail (X = -115..-30, dead over CG & 100mm ahead of props!)
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Dorsal_Buoyancy_Carapace", parent="root", activate=True, grounded=True))
    # Continuous blended dorsal hull spanning X = -200..+196 (will split at X = +4 into 2 printable pieces <= 204mm!)
    # Wraps smoothly over upper flanks of tube in the wide mid-section (X = -100..+110) and narrows cleanly between the aft X-pylons (X = -200..-100)!
    carapace_secs = [
        ("DC_Sec0", -200.0, [(-56.0, 56.0), (56.0, 56.0), (62.0, 94.0), (34.0, 134.0), (-34.0, 134.0), (-62.0, 94.0)], [3, 3, 12, 10, 10, 12]),
        ("DC_Sec1", -100.0, [(-64.0, 52.0), (64.0, 52.0), (68.0, 98.0), (36.0, 144.0), (-36.0, 144.0), (-68.0, 98.0)], [4, 4, 14, 12, 12, 14]),
        ("DC_Sec2",    4.0, [(-78.0, 20.0), (78.0, 20.0), (76.0, 94.0), (38.0, 142.0), (-38.0, 142.0), (-76.0, 94.0)], [6, 6, 16, 12, 12, 16]),
        ("DC_Sec3",  108.0, [(-68.0, 32.0), (68.0, 32.0), (64.0, 82.0), (30.0, 118.0), (-30.0, 118.0), (-64.0, 82.0)], [5, 5, 14, 10, 10, 14]),
        ("DC_Sec4",  196.0, [(-46.0, 44.0), (46.0, 44.0), (44.0, 62.0), (20.0,  76.0), (-20.0,  76.0), (-44.0, 62.0)], [4, 4,  8,  6,  6,  8]),
    ]
    for sname, sx, pts, rads in carapace_secs:
        cmds.extend([
            SC.offset_plane("YZ", f"{sx:.1f} mm", name=f"Pl_{sname}"),
            SC.cmd("sketch.create", plane=f"Pl_{sname}", name=sname),
            *_poly(pts, radii=rads),
            SC.cmd("sketch.finish"),
        ])
    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": s[0]} for s in carapace_secs], operation="new", body_name="Blk_Dorsal_Carapace"),
        # Subtract 4" tube clearance bore (Ø116mm) + WingHub/ForeClamp clearance so carapace saddles cleanly over tube!
        SC.cmd("solid.cylinder", diameter=116.0, height=420.0, base=[-210.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Carapace"]),
        # Hollow out REAL ~1.9 L Aft-to-Mid Syntactic Foam Cavity (X = -194..+80) & visualize yellow foam block inside!
        SC.offset_plane("YZ", "-192.0 mm", name="Pl_DFoam0"),
        SC.cmd("sketch.create", plane="Pl_DFoam0", name="DFoam0_Sk"),
        *_poly([(-48.0, 64.0), (48.0, 64.0), (54.0, 94.0), (28.0, 126.0), (-28.0, 126.0), (-54.0, 94.0)], radii=8.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-100.0 mm", name="Pl_DFoam1"),
        SC.cmd("sketch.create", plane="Pl_DFoam1", name="DFoam1_Sk"),
        *_poly([(-54.0, 64.0), (54.0, 64.0), (60.0, 98.0), (30.0, 136.0), (-30.0, 136.0), (-60.0, 98.0)], radii=8.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "12.0 mm", name="Pl_DFoam2"),
        SC.cmd("sketch.create", plane="Pl_DFoam2", name="DFoam2_Sk"),
        *_poly([(-66.0, 42.0), (66.0, 42.0), (66.0, 94.0), (30.0, 134.0), (-30.0, 134.0), (-66.0, 94.0)], radii=8.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DFoam0_Sk"}, {"sketch": "DFoam1_Sk"}, {"sketch": "DFoam2_Sk"}], operation="cut", targets=["Blk_Dorsal_Carapace"]),
        # Add visible yellow syntactic foam core sitting inside the aft-mid dorsal bay (for cutaway clarity!)
        SC.cmd("solid.loft", sections=[{"sketch": "DFoam0_Sk"}, {"sketch": "DFoam1_Sk"}, {"sketch": "DFoam2_Sk"}], operation="new", body_name="Foam_Dorsal_Main"),
        SC.cmd("solid.cylinder", diameter=124.0, height=230.0, base=[-200.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Foam_Dorsal_Main"]),

        # CG-Aligned 5-Position Tether Tow Rail atop Dorsal Spine (X = -115..-30, Z = +142..+168 -> dead over CG & ~100mm ahead of props!)
        SC.cmd("solid.box", length=86.0, width=32.0, height=6.0, center=[-72.0, 0.0, 145.0], operation="new", body_name="Blk_Tether_TowRail"),
        SC.cmd("solid.box", length=70.0, width=10.0, height=20.0, center=[-72.0, 0.0, 158.0], operation="join", targets=["Blk_Tether_TowRail"]),
        SC.assign_appearance(color=C_CARBON_TRIM, bodies=["Blk_Dorsal_Carapace"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Dorsal_Main"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TowRail"]),
    ])

    # ------------------------------------------------------------------
    # 6. Long Tapered Interceptor Tailcone (X = -410..-196, L=214mm <= 256mm)
    #    Encloses rear penetrators & short aft motor harness + houses ~1.15L Upper Tailcone Foam!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Tailcone", parent="root", activate=True, grounded=True))
    tc_secs = [
        ("TC_S0", -196.0, [(-64.0, -44.0), (-26.0, -68.0), (26.0, -68.0), (64.0, -44.0), (72.0, 12.0), (62.0, 92.0), (34.0, 134.0), (-34.0, 134.0), (-62.0, 92.0), (-72.0, 12.0)], 6.0),
        ("TC_S1", -248.0, [(-54.0, -34.0), (-22.0, -56.0), (22.0, -56.0), (54.0, -34.0), (60.0, 12.0), (50.0, 76.0), (26.0, 108.0), (-26.0, 108.0), (-50.0, 76.0), (-60.0, 12.0)], 5.0),
        ("TC_S2", -325.0, [(-32.0, -20.0), (-14.0, -34.0), (14.0, -34.0), (32.0, -20.0), (36.0,  8.0), (30.0, 44.0), (16.0,  62.0), (-16.0,  62.0), (-30.0, 44.0), (-36.0,  8.0)], 4.0),
        ("TC_S3", -410.0, [(-11.0,  -8.0), ( -5.0, -14.0), ( 5.0, -14.0), (11.0,  -8.0), (13.0,  4.0), (10.0, 15.0), ( 5.0,  20.0), ( -5.0,  20.0), (-10.0, 15.0), (-13.0,  4.0)], 2.0),
    ]
    for sname, sx, pts, rad in tc_secs:
        cmds.extend([
            SC.offset_plane("YZ", f"{sx:.1f} mm", name=f"Pl_{sname}"),
            SC.cmd("sketch.create", plane=f"Pl_{sname}", name=sname),
            *_poly(pts, radii=rad),
            SC.cmd("sketch.finish"),
        ])
    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": s[0]} for s in tc_secs], operation="new", body_name="Blk_Tailcone_Body"),
        # Rear penetrator service bay cutout (X = -242..-194, Ø115mm bore clears tube, endcap, & all 8 penetrators without poking out lower tailcone!)
        SC.cmd("solid.cylinder", diameter=115.0, height=48.0, base=[-242.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Tailcone_Body"]),
        # Hollow Upper Tailcone Foam Bay (X = -355..-204, ~1.15 L syntactic foam right above & behind rear endcap!)
        SC.offset_plane("YZ", "-206.0 mm", name="Pl_TFoam0"),
        SC.cmd("sketch.create", plane="Pl_TFoam0", name="TFoam0_Sk"),
        *_poly([(-48.0, 56.0), (48.0, 56.0), (50.0, 86.0), (26.0, 122.0), (-26.0, 122.0), (-50.0, 86.0)], radii=6.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-262.0 mm", name="Pl_TFoam1"),
        SC.cmd("sketch.create", plane="Pl_TFoam1", name="TFoam1_Sk"),
        *_poly([(-44.0, 10.0), (44.0, 10.0), (42.0, 62.0), (20.0, 92.0), (-20.0, 92.0), (-42.0, 62.0)], radii=5.0),
        SC.cmd("sketch.finish"),
        SC.offset_plane("YZ", "-355.0 mm", name="Pl_TFoam2"),
        SC.cmd("sketch.create", plane="Pl_TFoam2", name="TFoam2_Sk"),
        *_poly([(-18.0, 4.0), (18.0, 4.0), (16.0, 24.0), (8.0, 36.0), (-8.0, 36.0), (-16.0, 24.0)], radii=3.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "TFoam0_Sk"}, {"sketch": "TFoam1_Sk"}, {"sketch": "TFoam2_Sk"}], operation="cut", targets=["Blk_Tailcone_Body"]),
        SC.cmd("solid.loft", sections=[{"sketch": "TFoam0_Sk"}, {"sketch": "TFoam1_Sk"}, {"sketch": "TFoam2_Sk"}], operation="new", body_name="Foam_Tailcone_Upper"),
        SC.assign_appearance(color=C_CARBON_BODY, bodies=["Blk_Tailcone_Body"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Tailcone_Upper"]),
    ])

    cmds.append(SC.cmd("browser.toggle_planes"))

    OUT_SC.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building Project Squid V2 Blockout ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V2 Blockout built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    return OUT_SC


def render_blockout_v2(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        # SolidCraft orbit camera convention: yaw=0 looks from -Y toward +Y (side), yaw=-pi/2 looks from +X (nose), yaw=+pi/2 looks from -X (rear)!
        # 1. TRUE Hero Front-3/4 matching Quantum Systems N3XT pose!
        ("v2_blockout_hero_front.png", {"target": [-65, 0, 15], "yaw": -0.78, "pitch": 0.32, "distance": 960}, None),
        # 2. TRUE Rear-3/4 showing aft X-wings, 4x pusher props, spinners & needle tailcone!
        ("v2_blockout_hero_rear.png",  {"target": [-80, 0, 15], "yaw": +0.78, "pitch": 0.30, "distance": 960}, None),
        # 3. TRUE Orthographic Side Profile!
        ("v2_blockout_side.png",       {"target": [-65, 0, 20], "yaw": 0.0,   "pitch": 0.0,  "distance": 950}, None),
        # 4. TRUE Nose-On Front View (100% clear dome camera view, recessed Lumen pods & generous prop clearance!)
        ("v2_blockout_nose.png",       {"target": [0, 0, 15],   "yaw": -1.5708, "pitch": 0.0, "distance": 740}, None),
        # 5. TRUE Centerline Hatched Cutaway from Side (showing BOTH 6S LiPos tandem, Pi/FC/ESC upper deck, Camera, AND yellow 4L foam bays!)
        ("v2_blockout_cutaway_y0.png", {"target": [-65, 0, 25], "yaw": 0.0,   "pitch": 0.04, "distance": 920}, "y=0,flip"),
        # 6. Top-Down Planform View (showing N3XT interceptor silhouette & aft X-wing prop clearance!)
        ("v2_blockout_top.png",        {"target": [-65, 0, 0],  "yaw": 0.0,   "pitch": 1.55, "distance": 980}, None),
    ]
    for fname, cam, sec in views:
        out = RENDER_DIR / fname
        print(f"Rendering {fname}...")
        SC.snapshot_cad(
            sc_path,
            out,
            camera=cam,
            section=sec,
            width=1400,
            height=920,
            quality="fine",
            no_grid=True,
            no_axes=True,
        )
    print(f"All V2 blockout renders saved -> {RENDER_DIR}")


if __name__ == "__main__":
    p = build_blockout_v2()
    render_blockout_v2(p)
