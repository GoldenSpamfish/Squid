"""Project Squid V7-Clean (Internal Ring Light, NO Exterior Top Light) + Side-by-Side Comparison Sheet.

Compares directly against V7 (Exterior Flush Lumen R2):
  - Removes the exterior top Lumen R2 light & blunt front brow completely!
  - Adds an internal LED Ring Light + matte-black optical lens baffle cone inside the 4" polycarbonate dome
    (baffle seals the camera M12 lens FOV cone right up to the inner dome surface to eliminate dome glare!).
  - Smoothly blends a razor-sleek low-profile tapered dorsal fairing from DEAD FLUSH with the front flange
    (X=+194, Z=+57.5mm -> ZERO blunt frontal step!) smoothly back into the Top Concave Saddle (X=-174, Z=+103.4mm)
    AND extends the smooth continuous G2 monocoque swell forward to X=+90mm so the entire hull flows like
    one pure liquid-smooth torpedo-to-quad-shroud-to-needle-tail sculpture!
  - Models the EXACT motor drawing uploaded by the user (Ø49.5x85mm stationary-can inrunner, Ø21x5mm boss,
    49mm Ø8mm shaft with Ø2mm pin @ 24mm + M6 tip, direct water-cooled can + Ø49.5mm bullet nose cone!).
  - Contoured pour-in-place marine/syntactic foam bays (~3.5 L) with open bulkhead pour faces!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont
from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v7_ringlight.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v7_ringlight"
V7_DIR = ROOT / "renders" / "blockout_v7"

C_BODY_DARK   = "#20242A"
C_SHROUD_MID  = "#292F38"
C_SPINE_CF    = "#171A1E"
C_SLED_SLATE  = "#3E4752"
C_ACRYLIC     = "#DCEAF7"
C_DOME        = "#E4F2FC"
C_ALUMINUM    = "#C0C7D0"
C_SPINNER     = "#D2D8E0"
C_MOTOR_CAN   = "#2D333C"
C_RING_LED    = "#5BC0FF"
C_BAFFLE_BLK  = "#0E1013"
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


def build_v7_ringlight() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 132.0
    m = r_m / math.sqrt(2.0)  # 93.3381 mm

    # 1. Blue Robotics 4" x 400mm WTE (True 19.1mm locking pistons)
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
    # Only 6 penetrators needed now (4x M14 motors, 1x M10 tether, 1x M10 vent -> ZERO light penetrator!)
    pen_specs = [
        ("Ref_Pen_M14_UR", 20.0, 23.0, +24.0, +24.0),
        ("Ref_Pen_M14_UL", 20.0, 23.0, -24.0, +24.0),
        ("Ref_Pen_M14_LL", 20.0, 23.0, -24.0, -24.0),
        ("Ref_Pen_M14_LR", 20.0, 23.0, +24.0, -24.0),
        ("Ref_Pen_Tether", 15.0, 20.0,   0.0, +34.0),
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

    # 2. Internal 12S Dual-LiPo + Upper-Deck Boards + Internal Ring Light & Anti-Glare Optical Baffle inside Dome!
    cmds.append(SC.new_component("Ref_Electronics_12S", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("solid.box", length=6.0, width=32.0, height=32.0, center=[197.0, 0.0, 0.0], operation="new", body_name="Ref_Camera_USB"),
        SC.cmd("solid.cylinder", diameter=15.0, height=20.0, base=[200.0, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),
        # Internal High-Output LED Ring Light (OD=78mm, ID=50mm at X=+208..+214 inside front flange/dome perimeter!)
        SC.offset_plane("YZ", "208 mm", name="Pl_RingLED"),
        SC.cmd("sketch.create", plane="Pl_RingLED", name="RingLED_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=78.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=50.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="RingLED_Sk", distance="6 mm", operation="new", body_name="Ref_Internal_RingLight"),
        # Matte-Black Optical Lens Glare Baffle Cone (isolates M12 camera FOV from internal LED ring right to inner dome!)
        SC.cmd("solid.cone", radius=16.0, top_radius=24.0, height=24.0, base=[204.0, 0.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Blk_Optical_Baffle"),
        SC.cmd("solid.cone", radius=13.0, top_radius=21.0, height=26.0, base=[203.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Optical_Baffle"]),

        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[+97.0, 0.0, -13.9], operation="new", body_name="Ref_LiPo_6S_Fore"),
        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[-97.0, 0.0, -13.9], operation="new", body_name="Ref_LiPo_6S_Aft"),
        SC.cmd("solid.box", length=65.0, width=30.0, height=8.0, center=[+85.0, 0.0, 22.0], operation="new", body_name="Ref_PiZero"),
        SC.cmd("solid.box", length=36.0, width=36.0, height=8.0, center=[-45.0, 0.0, 22.0], operation="new", body_name="Ref_FC_LucidH7"),
        SC.cmd("solid.box", length=45.0, width=45.0, height=10.0, center=[-125.0, 0.0, 23.0], operation="new", body_name="Ref_ESC_4in1"),
        SC.assign_appearance(color=C_LIPO, bodies=["Ref_LiPo_6S_Fore", "Ref_LiPo_6S_Aft"]),
        SC.assign_appearance(color=C_PCB, bodies=["Ref_PiZero", "Ref_FC_LucidH7", "Ref_ESC_4in1"]),
        SC.assign_appearance(color="#111317", bodies=["Ref_Camera_USB"]),
        SC.assign_appearance(color=C_RING_LED, bodies=["Ref_Internal_RingLight"]),
        SC.assign_appearance(color=C_BAFFLE_BLK, bodies=["Blk_Optical_Baffle"]),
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

    # 3. SINGLE CONTINUOUS G2 MONOCOQUE — PURE TORPEDO NOSE (NO EXTERIOR LIGHT!)
    #    - Starts DEAD FLUSH with the 4" tube front flange at X = +185 (ZERO blunt top brow!),
    #      swelling smoothly along the upper/side contours into the 325.6mm quad-lobe shroud (-174..-258)
    #      and tapering smoothly into the needle tailboom (-700)!
    #    - Uses the EXACT water-cooled Ø49.5x85mm motor drawing (shaft-end bolted to stator bulkhead @ X=-205,
    #      49mm Ø8mm shaft to X=-254, direct water-cooled aluminum can + Ø49.5mm front bullet nosecone + slim
    #      inboard wire fairwater covering the radial 3x14AWG exit straight into the hollow inboard stator strut!).
    cmds.append(SC.new_component("Blk_Continuous_Monocoque", parent="root", activate=True, grounded=True))
    master_stations = [
        ("MS_0_TailTip",   -700.0,  4.0,  9.0, 18.0),
        ("MS_1_TailAft",   -530.0, 18.0, 26.0, 36.0),
        ("MS_2_TailMid",   -360.0, 50.0, 48.0, 36.0),
        ("MS_3_ShrExit",   -258.0,    m, 69.5, 33.5),
        ("MS_4_ShrInlet",  -174.0,    m, 69.5, 33.5),
        ("MS_5_ForeBlend",  -75.0, 58.0, 54.0, 32.0),   # sleek extended forward swell (holds extra pour-foam smoothly!)
        ("MS_6_TubeFlush",  +65.0,  8.0, 51.0, 60.0),   # merges 100% tangent & flush onto Ø114.3mm 4" tube!
    ]
    for sname, sx, sm, sro, srs in master_stations:
        cmds.append(SC.offset_plane("YZ", f"{sx:.1f} mm", name=f"Pl_{sname}"))
        cmds.extend(_quad_lobe_quarter_sketch(f"Pl_{sname}", sname, sm, sro, srs))

    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": "MS_0_TailTip"}, {"sketch": "MS_1_TailAft"}, {"sketch": "MS_2_TailMid"}, {"sketch": "MS_3_ShrExit"}],
               operation="new", body_name="Blk_Monocoque_Hull"),
        SC.cmd("solid.loft", sections=[{"sketch": "MS_3_ShrExit"}, {"sketch": "MS_4_ShrInlet"}],
               operation="join", targets=["Blk_Monocoque_Hull"]),
        SC.cmd("solid.loft", sections=[{"sketch": "MS_4_ShrInlet"}, {"sketch": "MS_5_ForeBlend"}, {"sketch": "MS_6_TubeFlush"}],
               operation="join", targets=["Blk_Monocoque_Hull"]),

        # Carve continuous Ø124mm Kort-Nozzle Flow Tunnel (X = +80 to -710)
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Duct_XY45"),
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="FlowTunnel_Cut_Sk"),
        SC.cmd("sketch.line", points=[[-710.0, r_m], [80.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-710.0, r_m],
            [-710.0, r_m + 64.5],
            [-262.0, r_m + 63.5],
            [-242.0, r_m + 62.0],
            [-188.0, r_m + 62.0],
            [-172.0, r_m + 64.5],
            [ +80.0, r_m + 64.5],
            [ +80.0, r_m],
        ], closed=True, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="FlowTunnel_Cut_Sk", axis="l1", angle="360 deg", operation="cut", targets=["Blk_Monocoque_Hull"]),

        # Exact Drawing Motor Mount inside UR duct:
        #   - 8mm thick stationary stator hub at X=-213..-205 (4-M4 @ Ø35mm PCD + Ø21.4x5.5mm pilot bore)
        #   - 3x streamlined stator vanes (X=-213..-180) + slim inboard wire fairwater hiding radial 3x14AWG leads from X=-124 -> -190!
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Stator45"),
        SC.offset_plane("Pl_Stator45", "58.0 mm", name="Pl_Stator_In"),
        SC.cmd("sketch.create", plane="Pl_Stator_In", name="StatorIn_Sk"),
        *_poly([(-213.0, 0.0), (-205.0, -8.5), (-184.0, -8.5), (-176.0, 0.0), (-184.0, 8.5), (-205.0, 8.5)], radii=1.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="StatorIn_Sk", distance="54 mm", operation="join", targets=["Blk_Monocoque_Hull"]),
        SC.cmd("solid.box", length=32.0, width=6.0, height=44.0, center=[-196.0, m, m + 42.0], operation="new", body_name="Tmp_V1"),
        SC.cmd("solid.move", bodies=["Tmp_V1"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="75 deg"),
        SC.cmd("solid.box", length=32.0, width=6.0, height=44.0, center=[-196.0, m, m + 42.0], operation="new", body_name="Tmp_V2"),
        SC.cmd("solid.move", bodies=["Tmp_V2"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="-165 deg"),
        # Stationary stator motor mounting hub (Ø49.5mm x 14mm, X=-213..-199, flush with direct water-cooled Ø49.5 motor can!)
        SC.cmd("solid.cylinder", diameter=49.5, height=14.0, base=[-213.0, m, m], axis=[1, 0, 0], operation="new", body_name="Tmp_StatorHub"),
        # Slim teardrop inboard wire fairwater covering the radial 3x14AWG exit (X=-124 -> -200 along inboard side of motor can!)
        SC.offset_plane("Pl_Stator45", "101.0 mm", name="Pl_WireFair"),
        SC.cmd("sketch.create", plane="Pl_WireFair", name="WireFair_Sk"),
        *_poly([(-202.0, -7.0), (-120.0, -7.0), (-120.0, 7.0), (-202.0, 7.0)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="WireFair_Sk", distance="12 mm", operation="new", body_name="Tmp_WireFair"),
        SC.cmd("solid.combine", target="Blk_Monocoque_Hull", tools=["Tmp_V1", "Tmp_V2", "Tmp_StatorHub", "Tmp_WireFair"], operation="join"),
        # Center Ø8.6mm shaft clearance through stator hub
        SC.cmd("solid.cylinder", diameter=9.0, height=20.0, base=[-216.0, m, m], axis=[1, 0, 0], operation="cut", targets=["Blk_Monocoque_Hull"]),

        # Central 4" Tube Bore (X = -200..+80) & Rear Penetrator Service Bay (X = -246..-200)
        SC.cmd("solid.cylinder", diameter=114.7, height=285.0, base=[-200.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Monocoque_Hull"]),
        SC.cmd("solid.cylinder", diameter=106.0, height=48.0, base=[-246.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Monocoque_Hull"]),

        # MIRROR QUARTER -> FULL CONTINUOUS G2-BLENDED MONOCOQUE!
        SC.cmd("solid.mirror", bodies=["Blk_Monocoque_Hull"], plane="XZ", combine=True),
        SC.cmd("solid.mirror", bodies=["Blk_Monocoque_Hull"], plane="XY", combine=True),

        # Contoured Pour-In-Place Foam Bays (Top + Extended Forward Side Shoulders + Upper Tailboom!)
        SC.offset_plane("YZ", "-260 mm", name="Pl_FShr_Aft"),
        SC.offset_plane("YZ", "-174 mm", name="Pl_FShr_Mid"),
        SC.offset_plane("YZ", "-75 mm",  name="Pl_FShr_Fore"),
        SC.offset_plane("YZ", "+15 mm",  name="Pl_FShr_Tip"),
        SC.cmd("sketch.create", plane="Pl_FShr_Aft", name="FT_0"),
        *_poly([(0.0, 62.0), (24.0, 62.0), (24.0, 97.5), (0.0, 97.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Mid", name="FT_1"),
        *_poly([(0.0, 62.0), (24.0, 62.0), (24.0, 97.5), (0.0, 97.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Fore", name="FT_2"),
        *_poly([(0.0, 61.0), (24.0, 61.0), (24.0, 84.0), (0.0, 84.0)], radii=0.0),
        SC.cmd("sketch.finish"),

        SC.cmd("sketch.create", plane="Pl_FShr_Aft", name="FS_0"),
        *_poly([(62.0, -10.0), (96.0, -10.0), (96.0, 24.0), (62.0, 26.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Mid", name="FS_1"),
        *_poly([(62.0, -10.0), (96.0, -10.0), (96.0, 24.0), (62.0, 26.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Fore", name="FS_2"),
        *_poly([(61.0, -8.0), (88.0, -8.0), (88.0, 24.0), (61.0, 30.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Tip", name="FS_3"),
        *_poly([(61.0, -2.0), (68.0, -2.0), (68.0, 12.0), (61.0, 16.0)], radii=0.0),
        SC.cmd("sketch.finish"),

        SC.offset_plane("YZ", "-248 mm", name="Pl_FTB_0"),
        SC.offset_plane("YZ", "-360 mm", name="Pl_FTB_1"),
        SC.offset_plane("YZ", "-525 mm", name="Pl_FTB_2"),
        SC.cmd("sketch.create", plane="Pl_FTB_0", name="FTB_0"),
        *_poly([(0.0, -8.0), (49.0, -8.0), (49.0, 22.0), (24.0, 96.0), (0.0, 96.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FTB_1", name="FTB_1"),
        *_poly([(0.0, -6.0), (64.0, -6.0), (50.0, 32.0), (24.0, 72.0), (0.0, 72.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FTB_2", name="FTB_2"),
        *_poly([(0.0, -2.0), (32.0, -2.0), (24.0, 22.0), (10.0, 36.0), (0.0, 36.0)], radii=0.0),
        SC.cmd("sketch.finish"),

        SC.cmd("solid.loft", sections=[{"sketch": "FT_0"}, {"sketch": "FT_1"}], operation="new", body_name="Foam_Monocoque_Top"),
        SC.cmd("solid.loft", sections=[{"sketch": "FT_1"}, {"sketch": "FT_2"}], operation="join", targets=["Foam_Monocoque_Top"]),
        SC.cmd("solid.mirror", bodies=["Foam_Monocoque_Top"], plane="XZ", combine=True),

        SC.cmd("solid.loft", sections=[{"sketch": "FS_0"}, {"sketch": "FS_1"}], operation="new", body_name="Foam_Monocoque_Sides"),
        SC.cmd("solid.loft", sections=[{"sketch": "FS_1"}, {"sketch": "FS_2"}, {"sketch": "FS_3"}], operation="join", targets=["Foam_Monocoque_Sides"]),
        SC.cmd("solid.cylinder", diameter=133.0, height=380.0, base=[-280.0, m, m], axis=[1, 0, 0], operation="cut", targets=["Foam_Monocoque_Sides"]),
        SC.cmd("solid.cylinder", diameter=133.0, height=380.0, base=[-280.0, m, -m], axis=[1, 0, 0], operation="cut", targets=["Foam_Monocoque_Sides"]),
        SC.cmd("solid.mirror", bodies=["Foam_Monocoque_Sides"], plane="XZ", combine=False),

        SC.cmd("solid.loft", sections=[{"sketch": "FTB_0"}, {"sketch": "FTB_1"}, {"sketch": "FTB_2"}], operation="new", body_name="Foam_Tailboom_Upper"),
        SC.cmd("solid.cylinder", diameter=133.0, height=500.0, base=[-600.0, m, m], axis=[1, 0, 0], operation="cut", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.cylinder", diameter=133.0, height=500.0, base=[-600.0, m, -m], axis=[1, 0, 0], operation="cut", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.mirror", bodies=["Foam_Tailboom_Upper"], plane="XZ", combine=True),

        SC.cmd("solid.combine", target="Blk_Monocoque_Hull",
               tools=["Foam_Monocoque_Top", "Foam_Monocoque_Sides", "Foam_Monocoque_Sides (2)", "Foam_Tailboom_Upper"],
               operation="cut", keep_tools=True),

        # Hollow Free-Flooding Bottom Saddle + Lower Tail Bilge
        SC.cmd("sketch.create", plane="Pl_FShr_Aft", name="BotSad_0"),
        *_poly([(0.0, -96.0), (22.0, -96.0), (22.0, -62.0), (0.0, -62.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BotSad_0", distance="86 mm", operation="new", body_name="Tmp_BotSad"),
        SC.cmd("solid.mirror", bodies=["Tmp_BotSad"], plane="XZ", combine=True),
        SC.cmd("solid.combine", target="Blk_Monocoque_Hull", tools=["Tmp_BotSad"], operation="cut", keep_tools=False),

        SC.cmd("sketch.create", plane="Pl_FTB_0", name="Bilge_0"),
        *_poly([(0.0, -52.0), (22.0, -52.0), (46.0, -24.0), (46.0, -14.0), (0.0, -14.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FTB_1", name="Bilge_1"),
        *_poly([(0.0, -60.0), (24.0, -60.0), (48.0, -28.0), (48.0, -12.0), (0.0, -12.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FTB_2", name="Bilge_2"),
        *_poly([(0.0, -32.0), (14.0, -32.0), (26.0, -14.0), (26.0, -8.0), (0.0, -8.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Bilge_0"}, {"sketch": "Bilge_1"}, {"sketch": "Bilge_2"}], operation="new", body_name="Tmp_Bilge"),
        SC.cmd("solid.cylinder", diameter=134.0, height=500.0, base=[-600.0, m, -m], axis=[1, 0, 0], operation="cut", targets=["Tmp_Bilge"]),
        SC.cmd("solid.mirror", bodies=["Tmp_Bilge"], plane="XZ", combine=True),
        SC.cmd("solid.combine", target="Blk_Monocoque_Hull", tools=["Tmp_Bilge"], operation="cut", keep_tools=False),

        # EXACT DRAWING MOTOR: Direct Water-Cooled Ø49.5 x 85mm Can (X=-205..-120) + 49mm Ø8mm Shaft (X=-254..-205)
        # + Bolt-On Ø49.5mm Bullet Nose Cone (X=-120..-58, bolts onto front 4-M4 @ Ø35mm!)
        SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-205.0, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_Motor_UR"),
        SC.cmd("solid.cylinder", diameter=21.0, height=5.0,  base=[-210.0, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.cylinder", diameter=8.0,  height=49.0, base=[-254.0, m, m], axis=[1, 0, 0], operation="join", targets=["Ref_Motor_UR"]),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Motor_UR"], axis="X", count=4),

        # Sleek Ø49.5mm Bolt-On Bullet Nose Cone (zero excess sleeve diameter -> -27% hub blockage in duct!)
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="SlimCone_Sk"),
        SC.cmd("sketch.line", points=[[-122.0, r_m], [-55.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-120.0, r_m],
            [-120.0, r_m + 24.75],
            [-106.0, r_m + 24.75],
            [ -82.0, r_m + 18.5],
            [ -60.0, r_m +  3.0],
            [ -60.0, r_m],
        ], closed=True, infer=False),
        SC.cmd("sketch.fillet", a="l3", b="l4", radius="28.0 mm"),
        SC.cmd("sketch.fillet", a="l4", b="l5", radius="14.0 mm"),
        SC.cmd("sketch.fillet", a="l5", b="l6", radius="2.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="SlimCone_Sk", axis="l1", angle="360 deg", operation="new", body_name="Blk_MotorCone_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Blk_MotorCone_UR"], axis="X", count=4),

        # 120mm Shrouded Prop centered right on the Ø2mm cross-pin at X=-230 + Conical M6 Spinner (X=-240..-272)
        SC.cmd("solid.cylinder", diameter=30.0, height=18.0, base=[-239.0, m, m], axis=[1, 0, 0], operation="new", body_name="Ref_Prop_UR"),
        SC.cmd("solid.box", length=5.0, width=17.0, height=48.0, center=[-230.0, m, m + 36.0], operation="new", body_name="Ref_Blade_Tmp"),
        SC.cmd("solid.move", bodies=["Ref_Blade_Tmp"], axis=[0, 0, 1], origin=[-230.0, m, m], angle="22 deg"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Blade_Tmp"], axis={"origin": [0.0, m, m], "dir": [1, 0, 0]}, count=3),
        SC.cmd("solid.combine", target="Ref_Prop_UR", tools=["Ref_Blade_Tmp", "Ref_Blade_Tmp (2)", "Ref_Blade_Tmp (3)"], operation="join"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Prop_UR"], axis="X", count=4),

        SC.cmd("solid.cone", radius=15.0, top_radius=2.0, height=34.0, base=[-240.0, m, m], axis=[-1, 0, 0], operation="new", body_name="Ref_Spinner_UR"),
        SC.cmd("solid.pattern.circular", bodies=["Ref_Spinner_UR"], axis="X", count=4),

        SC.assign_appearance(color=C_SHROUD_MID, bodies=["Blk_Monocoque_Hull", "Blk_MotorCone_UR", "Blk_MotorCone_UR (2)", "Blk_MotorCone_UR (3)", "Blk_MotorCone_UR (4)"]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Monocoque_Top", "Foam_Monocoque_Sides", "Foam_Monocoque_Sides (2)", "Foam_Tailboom_Upper"]),
    ])

    # 4. ZERO-LIGHT RAZOR TAPERED DORSAL FAIRING + AFT TAILBOOM TETHER RAIL
    #    - Starts DEAD FLUSH with the 4" tube front flange at X=+190 (Z=+58.5mm -> ZERO blunt front light step!)
    #      and sweeps sleekly like a supersonic fighter spine up to Z=+103.4mm at the Top Saddle (X=-174)!
    #    - Houses a smooth contoured pour-in-place dorsal foam cavity right above the forward 12S battery!
    cmds.append(SC.new_component("Blk_Clean_Dorsal_Taper", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-174 mm", name="Pl_CD_0"),
        SC.offset_plane("YZ", "-70 mm",  name="Pl_CD_1"),
        SC.offset_plane("YZ", "+75 mm",  name="Pl_CD_2"),
        SC.offset_plane("YZ", "+190 mm", name="Pl_CD_3"),
        SC.cmd("sketch.create", plane="Pl_CD_0", name="CD_0"),
        *_poly([(0.0, 52.0), (26.0, 52.0), (26.0, 88.0), (17.0, 103.4), (0.0, 103.4)], radii=[0, 0, 2.0, 2.0, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CD_1", name="CD_1"),
        *_poly([(0.0, 48.0), (54.0, 24.0), (54.0, 54.0), (20.0, 103.4), (0.0, 103.4)], radii=[0, 0, 3.0, 2.5, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CD_2", name="CD_2"),
        *_poly([(0.0, 48.0), (50.0, 28.0), (46.0, 52.0), (18.0, 88.0), (0.0, 88.0)], radii=[0, 0, 3.0, 2.5, 0]),
        SC.cmd("sketch.finish"),
        # Flush razor nose feathering smoothly down to Z=+60mm right behind the aluminum front flange!
        SC.cmd("sketch.create", plane="Pl_CD_3", name="CD_3"),
        *_poly([(0.0, 52.0), (26.0, 50.0), (20.0, 56.0), (8.0, 61.5), (0.0, 61.5)], radii=[0, 0, 1.5, 1.5, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "CD_0"}, {"sketch": "CD_1"}, {"sketch": "CD_2"}, {"sketch": "CD_3"}],
               operation="new", body_name="Blk_Clean_Dorsal"),
        SC.cmd("solid.cylinder", diameter=115.0, height=390.0, base=[-185.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Clean_Dorsal"]),

        # Contoured Pour-In-Place Forward Dorsal Foam Bay (X = -75..+145)
        SC.offset_plane("YZ", "-75 mm",  name="Pl_CDF_0"),
        SC.offset_plane("YZ", "+70 mm",  name="Pl_CDF_1"),
        SC.offset_plane("YZ", "+150 mm", name="Pl_CDF_2"),
        SC.cmd("sketch.create", plane="Pl_CDF_0", name="CDF_0"),
        *_poly([(0.0, 56.0), (48.0, 30.0), (48.0, 52.0), (17.0, 99.0), (0.0, 99.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CDF_1", name="CDF_1"),
        *_poly([(0.0, 56.0), (44.0, 34.0), (41.0, 50.0), (15.0, 84.0), (0.0, 84.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CDF_2", name="CDF_2"),
        *_poly([(0.0, 58.0), (24.0, 54.0), (20.0, 60.0), (9.0, 67.0), (0.0, 67.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "CDF_0"}, {"sketch": "CDF_1"}, {"sketch": "CDF_2"}],
               operation="new", body_name="Foam_Clean_Dorsal"),
        SC.cmd("solid.cylinder", diameter=121.0, height=250.0, base=[-85.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Foam_Clean_Dorsal"]),
        SC.cmd("solid.combine", target="Blk_Clean_Dorsal", tools=["Foam_Clean_Dorsal"], operation="cut", keep_tools=True),
        SC.cmd("solid.mirror", bodies=["Blk_Clean_Dorsal"], plane="XZ", combine=True),
        SC.cmd("solid.mirror", bodies=["Foam_Clean_Dorsal"], plane="XZ", combine=True),

        # Aft Tailboom Tether Attachment Rail (same exact spot user sketched!)
        SC.cmd("sketch.create", plane="XZ", name="AftTether_Sk"),
        *_poly([(-354.0, -76.0), (-274.0, -96.0), (-274.0, -108.0), (-286.0, -112.0), (-344.0, -96.0), (-354.0, -86.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AftTether_Sk", distance="24 mm", direction="symmetric", operation="new", body_name="Blk_Tether_TailRail"),
        SC.cmd("solid.cylinder", diameter=8.0, height=32.0, base=[-315.0, -16.0, 96.0], axis=[0, 1, 0], operation="cut", targets=["Blk_Tether_TailRail"]),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Clean_Dorsal"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Clean_Dorsal"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TailRail"]),
    ])

    cmds.append(SC.cmd("browser.toggle_reference"))

    OUT_SC.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building V7-Clean (Internal Ring Light, Exact Motor Drawing) ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V7-Clean built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    tot_foam = 0.0
    for b in ev.get("bodies", []):
        if "Foam" in b["name"]:
            v = b.get("volume_mm3", b.get("volume", 0)) / 1000.0
            tot_foam += v
            print(f"  MEASURED FOAM BODY: {b['name']:26s} = {v:6.1f} cm3 ({v/1000:.3f} L)")
    print(f"  TOTAL MEASURED V7-CLEAN FOAM = {tot_foam:.1f} cm3 ({tot_foam/1000:.3f} L)")
    return OUT_SC


def render_and_compare(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v7c_hero_front.png", {"target": [-215, 0, 10], "yaw": -0.78, "pitch": 0.28, "distance": 1220}, None),
        ("v7c_hero_rear.png",  {"target": [-225, 0, 10], "yaw": +0.78, "pitch": 0.28, "distance": 1220}, None),
        ("v7c_side.png",       {"target": [-220, 0, 12], "yaw": 0.0,   "pitch": 0.0,  "distance": 1240}, None),
        ("v7c_nose.png",       {"target": [0, 0, 8],     "yaw": -1.5708, "pitch": 0.0, "distance": 650}, None),
        ("v7c_cutaway_y0.png", {"target": [-220, 0, 16], "yaw": 0.0,   "pitch": 0.04, "distance": 1220}, "y=0,flip"),
    ]
    for fname, cam, sec in views:
        out = RENDER_DIR / fname
        print(f"Rendering {fname}...")
        SC.snapshot_cad(sc_path, out, camera=cam, section=sec, width=1500, height=960, quality="fine", no_grid=True, no_axes=True)

    # Compose crisp side-by-side comparison sheet (3 rows x 2 cols: Hero Front, Side Profile, Nose-On)
    pairs = [
        ("FRONT 3/4 HERO", V7_DIR / "v7_blockout_hero_front.png", RENDER_DIR / "v7c_hero_front.png"),
        ("SIDE PROFILE",   V7_DIR / "v7_blockout_side.png",       RENDER_DIR / "v7c_side.png"),
        ("NOSE-ON FRONT",  V7_DIR / "v7_blockout_nose.png",       RENDER_DIR / "v7c_nose.png"),
    ]
    tw, th = 900, 576
    hdr = 64
    pad = 16
    sheet = Image.new("RGB", (tw * 2 + pad * 3, th * 3 + hdr + pad * 4), (242, 245, 249))
    draw = ImageDraw.Draw(sheet)
    try:
        font_h = ImageFont.truetype("arialbd.ttf", 26)
        font_s = ImageFont.truetype("arialbd.ttf", 19)
    except Exception:
        font_h = ImageFont.load_default()
        font_s = font_h

    draw.rectangle([0, 0, sheet.width, hdr], fill=(24, 28, 34))
    draw.text((pad + 10, 18), "LEFT: Exterior Flush Lumen R2 (V7)   |   RIGHT: Internal Ring Light + Optical Baffle (V7-Clean, Zero Exterior Light)", fill=(255, 255, 255), font=font_h)

    for row, (label, p_left, p_right) in enumerate(pairs):
        y = hdr + pad + row * (th + pad)
        im_l = Image.open(p_left).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        im_r = Image.open(p_right).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im_l, (pad, y))
        sheet.paste(im_r, (tw + pad * 2, y))
        draw.rectangle([pad, y, pad + 310, y + 32], fill=(24, 28, 34))
        draw.text((pad + 10, y + 6), f"{label} — EXTERIOR LUMEN R2", fill=(255, 255, 255), font=font_s)
        draw.rectangle([tw + pad * 2, y, tw + pad * 2 + 370, y + 32], fill=(24, 28, 34))
        draw.text((tw + pad * 2 + 10, y + 6), f"{label} — INTERNAL RING LIGHT (CLEAN)", fill=(120, 210, 255), font=font_s)

    comp_path = RENDER_DIR / "v7_light_side_by_side.png"
    sheet.save(comp_path, quality=95)
    print(f"Saved side-by-side comparison -> {comp_path}")


if __name__ == "__main__":
    p = build_v7_ringlight()
    render_and_compare(p)
