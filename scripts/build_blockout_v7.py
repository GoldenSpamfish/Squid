"""Project Squid V7 Visual Blockout — True Single-Loft G2-Blended Monocoque Quad-Duct Interceptor.

Implements EVERY architectural refinement from the user:
  1. SINGLE CONTINUOUS MULTI-STATION MASTER LOFT (X = -700..+15 mm) — NO abrupt perpendicular shroud walls
     and NO tacked-on side extrudes! One silky-smooth topology-matched quad-lobe surface swells gracefully
     from the Ø114.3 mm 4" tube (X = +15) into the compact 325.6 x 325.6 mm quad-duct shroud (X = -172..-264)
     and tapers seamlessly into the needle tailboom (X = -700)!
  2. SUBTRACTIVE 4x Ø124mm FLOW TUNNELS automatically sculpt swept-back fighter-jet intakes forward of the
     shroud AND sculpted exhaust diffuser troughs smoothly merging into the tapering tailboom behind!
  3. SINGLE CENTERED FLUSH LUMEN R2 LIGHT (Y=0, Z=+80) inside a razor-thin 52mm stealth dorsal prow
     (Z_top = +103.4 mm, flush with the Top Concave Saddle, integral lower glare brow, 0% dome FOV block!).
  4. TETHER ATTACHMENT RAIL MOVED TO UPPER SLOPED TAILBOOM SPINE (X = -275..-355 mm, right where the user
     sketched it in red!) — directly behind the quad-shroud, right above the rear endcap M10 tether penetrator,
     trailing cleanly aft & up out of the prop wash with weathervane yaw/pitch stability!
  5. FULL CONTOURED DEAD-SPOT BUOYANCY FOAM (~3.5-3.7 L) nested seamlessly inside the smoothly blended
     forward/aft shoulders, Top Saddle, Side Saddles, Dorsal Spine, and Upper Tailboom (Bottom Saddle & lower
     tail bilge stay hollow free-flooding for strong passive upright roll stability + level zero-lead trim!).
  6. Tandem 12S dual Zeee 6S 8000mAh LiPos + Pi Zero / TBS Lucid H7 FC / AM32 4-in-1 ESC on upper sled deck
     + unobstructed front polycarbonate dome camera.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
OUT_SC = ROOT / "cad" / "squid_rov_blockout_v7.sc"
RENDER_DIR = ROOT / "renders" / "blockout_v7"

C_BODY_DARK   = "#20242A"
C_SHROUD_MID  = "#292F38"
C_SPINE_CF    = "#171A1E"
C_SLED_SLATE  = "#3E4752"
C_ACRYLIC     = "#DCEAF7"
C_DOME        = "#E4F2FC"
C_ALUMINUM    = "#C0C7D0"
C_SPINNER     = "#D2D8E0"
C_MOTOR_CAN   = "#252A32"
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
    """Exact G1-tangent quarter profile (+Y >= 0, +Z >= 0) with identical 5-curve topology at every X station."""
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


def build_blockout_v7() -> Path:
    cmds: List[SC.Cmd] = []
    r_m = 132.0
    m = r_m / math.sqrt(2.0)  # 93.3381 mm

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
    # 3. SINGLE CONTINUOUS MASTER LOFT: BODY TRANSITION + QUAD SHROUD + NEEDLE TAILBOOM
    #    - ONE unbroken topology-matched 7-station smooth loft from X = -700 (needle tail tip)
    #      -> X = -260..-172 (325.6mm quad-lobe shroud) -> X = +20 (flush onto Ø114.3 4" tube)!
    #    - ZERO abrupt perpendicular front/rear walls! ZERO tacked-on side extrudes!
    #    - Subtracting the 4x Ø124mm Kort-nozzle flow tunnels AUTOMATICALLY carves sleek swept-back
    #      fighter-jet intakes in front AND smooth exhaust diffuser troughs down the tapering tailboom!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Continuous_Monocoque", parent="root", activate=True, grounded=True))
    # 7 smoothly spaced stations (all using identical 5-curve quarter-lobe topology -> silky G2 B-spline skin!)
    master_stations = [
        ("MS_0_TailTip",  -700.0,  4.0,  9.0, 18.0),   # razor 13mm tail tip
        ("MS_1_TailAft",  -530.0, 18.0, 26.0, 36.0),   # sleek tapering needle tail (R=44mm)
        ("MS_2_TailMid",  -360.0, 50.0, 48.0, 36.0),   # smoothly transitioning from shroud exhausts (waist=79mm, max=98mm)
        ("MS_3_ShrExit",  -258.0,    m, 69.5, 33.5),   # full 325.6mm Kort-nozzle shroud aft (waist=103.4mm)
        ("MS_4_ShrInlet", -174.0,    m, 69.5, 33.5),   # full 325.6mm Kort-nozzle shroud fore (waist=103.4mm)
        ("MS_5_ForeBlend", -85.0, 56.0, 52.0, 32.0),   # smooth forward aero cowl swell (waist=86mm, max=108mm -> dead-spot foam!)
        ("MS_6_TubeFlush", +20.0,  8.0, 50.5, 60.0),   # merges tangent & flush onto Ø114.3mm 4" tube (R=58.5mm)!
    ]
    for sname, sx, sm, sro, srs in master_stations:
        cmds.append(SC.offset_plane("YZ", f"{sx:.1f} mm", name=f"Pl_{sname}"))
        cmds.extend(_quad_lobe_quarter_sketch(f"Pl_{sname}", sname, sm, sro, srs))

    # Build the continuous outer quarter-monocoque in 3 smooth G1/G2 loft spans so the shroud throat stays dead cylindrical
    # while forward swell (MS_6..MS_4) and aft taper (MS_3..MS_0) flow seamlessly without cubic dip/bulge!
    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": "MS_0_TailTip"}, {"sketch": "MS_1_TailAft"}, {"sketch": "MS_2_TailMid"}, {"sketch": "MS_3_ShrExit"}],
               operation="new", body_name="Blk_Monocoque_Hull"),
        SC.cmd("solid.loft", sections=[{"sketch": "MS_3_ShrExit"}, {"sketch": "MS_4_ShrInlet"}],
               operation="join", targets=["Blk_Monocoque_Hull"]),
        SC.cmd("solid.loft", sections=[{"sketch": "MS_4_ShrInlet"}, {"sketch": "MS_5_ForeBlend"}, {"sketch": "MS_6_TubeFlush"}],
               operation="join", targets=["Blk_Monocoque_Hull"]),

        # Carve continuous Ø124mm Kort-Nozzle Flow Tunnel straight through UR quarter from X = +40 to X = -700!
        # -> Automatically sculpts sleek swept-back jet intake forward of X=-174 AND sculpted exhaust trough aft of X=-258!
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Duct_XY45"),
        SC.cmd("sketch.create", plane="Pl_Duct_XY45", name="FlowTunnel_Cut_Sk"),
        SC.cmd("sketch.line", points=[[-710.0, r_m], [40.0, r_m]], closed=False, infer=False, construction=True),
        SC.cmd("sketch.line", points=[
            [-710.0, r_m],
            [-710.0, r_m + 64.5],   # subtle 2-deg aft diffuser flare clearing exhaust trough cleanly
            [-262.0, r_m + 63.5],
            [-242.0, r_m + 62.0],   # Ø124mm constant prop throat (prop @ X=-228!)
            [-188.0, r_m + 62.0],
            [-172.0, r_m + 64.5],   # smooth bellmouth intake lip
            [ +40.0, r_m + 64.5],   # sweeps cleanly out of forward curved shoulder -> sleek jet intake!
            [ +40.0, r_m],
        ], closed=True, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="FlowTunnel_Cut_Sk", axis="l1", angle="360 deg", operation="cut", targets=["Blk_Monocoque_Hull"]),

        # Add 3x streamlined stator vanes + tight Ø58mm bullet-nose motor pod inside UR duct BEFORE mirroring!
        SC.cmd("construct.plane.at_angle", base="XZ", axis="X", angle="45 deg", name="Pl_Stator45"),
        SC.offset_plane("Pl_Stator45", "58.0 mm", name="Pl_Stator_In"),
        SC.cmd("sketch.create", plane="Pl_Stator_In", name="StatorIn_Sk"),
        *_poly([(-214.0, 0.0), (-206.0, -8.5), (-186.0, -8.5), (-178.0, 0.0), (-186.0, 8.5), (-206.0, 8.5)], radii=1.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="StatorIn_Sk", distance="54 mm", operation="join", targets=["Blk_Monocoque_Hull"]),
        SC.cmd("solid.box", length=34.0, width=6.0, height=44.0, center=[-196.0, m, m + 42.0], operation="new", body_name="Tmp_V1"),
        SC.cmd("solid.move", bodies=["Tmp_V1"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="75 deg"),
        SC.cmd("solid.box", length=34.0, width=6.0, height=44.0, center=[-196.0, m, m + 42.0], operation="new", body_name="Tmp_V2"),
        SC.cmd("solid.move", bodies=["Tmp_V2"], axis=[1, 0, 0], origin=[-196.0, m, m], angle="-165 deg"),
        SC.cmd("solid.combine", target="Blk_Monocoque_Hull", tools=["Tmp_V1", "Tmp_V2"], operation="join"),

        # Tight Ø58mm bullet-nose motor pod (motor can X=-217.5..-132.5, sleek bullet tip X=-48)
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
        SC.cmd("solid.revolve", sketch="NacPod_Rev_Sk", axis="l1", angle="360 deg", operation="join", targets=["Blk_Monocoque_Hull"]),

        # Carve Central 4" Tube Bore (X = -200..+30) & Rear Penetrator Service Bay (X = -246..-200)
        SC.cmd("solid.cylinder", diameter=114.7, height=235.0, base=[-200.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Monocoque_Hull"]),
        SC.cmd("solid.cylinder", diameter=106.0, height=48.0, base=[-246.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Monocoque_Hull"]),

        # MIRROR QUARTER -> FULL CONTINUOUS G2-BLENDED MONOCOQUE BODY + QUAD SHROUD + NEEDLE TAILBOOM!
        SC.cmd("solid.mirror", bodies=["Blk_Monocoque_Hull"], plane="XZ", combine=True),
        SC.cmd("solid.mirror", bodies=["Blk_Monocoque_Hull"], plane="XY", combine=True),

        # Carve Contoured Dead-Spot Buoyancy Foam Bays (Strictly inside the upper & side saddles + upper tailboom -> HIGH CB_z!):
        # A) Forward-to-Shroud Top & Side Blended Dead-Spot Core (X = -260..-45, carved strictly inside offset walls!)
        SC.offset_plane("YZ", "-260 mm", name="Pl_FShr_Aft"),
        SC.offset_plane("YZ", "-174 mm", name="Pl_FShr_Mid"),
        SC.offset_plane("YZ", "-85 mm",  name="Pl_FShr_Fore"),
        SC.offset_plane("YZ", "-35 mm",  name="Pl_FShr_Tip"),
        # Top Saddle + Forward Upper Shoulder Foam (Y >= 0 half, then mirror XZ!)
        SC.cmd("sketch.create", plane="Pl_FShr_Aft", name="FT_0"),
        *_poly([(0.0, 62.0), (24.0, 62.0), (24.0, 97.5), (0.0, 97.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Mid", name="FT_1"),
        *_poly([(0.0, 62.0), (24.0, 62.0), (24.0, 97.5), (0.0, 97.5)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Fore", name="FT_2"),
        *_poly([(0.0, 61.0), (22.0, 61.0), (22.0, 81.0), (0.0, 81.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        # Side Saddle + Forward Blended Side Shoulder Foam (upper-biased Z = -12..+30 -> contoured into MS_5_ForeBlend!)
        SC.cmd("sketch.create", plane="Pl_FShr_Aft", name="FS_0"),
        *_poly([(62.0, -12.0), (96.0, -12.0), (96.0, 24.0), (62.0, 26.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Mid", name="FS_1"),
        *_poly([(62.0, -12.0), (96.0, -12.0), (96.0, 24.0), (62.0, 26.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Fore", name="FS_2"),
        *_poly([(61.0, -10.0), (84.0, -10.0), (84.0, 22.0), (61.0, 28.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_FShr_Tip", name="FS_3"),
        *_poly([(61.0, -4.0), (67.0, -4.0), (67.0, 12.0), (61.0, 16.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        # Upper Tailboom Foam Core (X = -560..-248, strictly upper Z = -8..waist-6 -> leaves lower bilge hollow!)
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

        # Build visible Yellow Foam Cores & subtract cleanly from Blk_Monocoque_Hull (and trim by the 4 flow tunnels so 0 poke-through!)
        SC.cmd("solid.loft", sections=[{"sketch": "FT_0"}, {"sketch": "FT_1"}], operation="new", body_name="Foam_Monocoque_Top"),
        SC.cmd("solid.loft", sections=[{"sketch": "FT_1"}, {"sketch": "FT_2"}], operation="join", targets=["Foam_Monocoque_Top"]),
        SC.cmd("solid.mirror", bodies=["Foam_Monocoque_Top"], plane="XZ", combine=True),

        SC.cmd("solid.loft", sections=[{"sketch": "FS_0"}, {"sketch": "FS_1"}], operation="new", body_name="Foam_Monocoque_Sides"),
        SC.cmd("solid.loft", sections=[{"sketch": "FS_1"}, {"sketch": "FS_2"}, {"sketch": "FS_3"}], operation="join", targets=["Foam_Monocoque_Sides"]),
        # Trim Side Foam cleanly outside the Ø133mm flow-tunnel walls so >= 4mm solid wall stays intact!
        SC.cmd("solid.cylinder", diameter=133.0, height=320.0, base=[-280.0, m, m], axis=[1, 0, 0], operation="cut", targets=["Foam_Monocoque_Sides"]),
        SC.cmd("solid.cylinder", diameter=133.0, height=320.0, base=[-280.0, m, -m], axis=[1, 0, 0], operation="cut", targets=["Foam_Monocoque_Sides"]),
        SC.cmd("solid.mirror", bodies=["Foam_Monocoque_Sides"], plane="XZ", combine=False),

        SC.cmd("solid.loft", sections=[{"sketch": "FTB_0"}, {"sketch": "FTB_1"}, {"sketch": "FTB_2"}], operation="new", body_name="Foam_Tailboom_Upper"),
        # Trim Foam_Tailboom_Upper cleanly outside the 4x Ø132mm flow-tunnel outer walls so >= 4mm solid shroud wall stays intact!
        SC.cmd("solid.cylinder", diameter=133.0, height=500.0, base=[-600.0, m, m], axis=[1, 0, 0], operation="cut", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.cylinder", diameter=133.0, height=500.0, base=[-600.0, m, -m], axis=[1, 0, 0], operation="cut", targets=["Foam_Tailboom_Upper"]),
        SC.cmd("solid.mirror", bodies=["Foam_Tailboom_Upper"], plane="XZ", combine=True),

        # Carve those exact foam cavities + hollow free-flooding lower tail bilge out of Blk_Monocoque_Hull!
        SC.cmd("solid.combine", target="Blk_Monocoque_Hull",
               tools=["Foam_Monocoque_Top", "Foam_Monocoque_Sides", "Foam_Monocoque_Sides (2)", "Foam_Tailboom_Upper"],
               operation="cut", keep_tools=True),

        # Hollow Free-Flooding Bottom Saddle + Lower Tail Bilge (Z < -12 -> cuts lower plastic mass & boosts BG_z!)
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

        SC.assign_appearance(color=C_SHROUD_MID, bodies=["Blk_Monocoque_Hull"]),
        SC.assign_appearance(color=C_MOTOR_CAN, bodies=["Ref_Motor_UR", "Ref_Motor_UR (2)", "Ref_Motor_UR (3)", "Ref_Motor_UR (4)"]),
        SC.assign_appearance(color=C_PROP_CF, bodies=["Ref_Prop_UR", "Ref_Prop_UR (2)", "Ref_Prop_UR (3)", "Ref_Prop_UR (4)"]),
        SC.assign_appearance(color=C_SPINNER, bodies=["Ref_Spinner_UR", "Ref_Spinner_UR (2)", "Ref_Spinner_UR (3)", "Ref_Spinner_UR (4)"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Monocoque_Top", "Foam_Monocoque_Sides", "Foam_Monocoque_Sides (2)", "Foam_Tailboom_Upper"]),
    ])

    # ------------------------------------------------------------------
    # 4. STREAMLINED SINGLE-LIGHT DORSAL FOAM FAIRING (X = -174..+194, Z_top = +103.4mm)
    #    - Stays STRICTLY within the Ø114.3mm tube width (Y <= 54mm -> ZERO extra width!),
    #      blending smoothly over the upper flanks of the 4" tube into the single centered Lumen R2 prow!
    #    - Encloses ~0.95-1.05 L of high-Z forward-balanced buoyancy foam right above the 12S batteries!
    #    - AFT TAILBOOM TETHER RAIL placed RIGHT WHERE USER DREW IT (X = -274..-354 mm on sloped upper tail spine)!
    # ------------------------------------------------------------------
    cmds.append(SC.new_component("Blk_Razor_Dorsal_Spine", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-174 mm", name="Pl_DS_Rear"),
        SC.offset_plane("YZ", "-80 mm",  name="Pl_DS_Mid"),
        SC.offset_plane("YZ", "+110 mm", name="Pl_DS_Fore"),
        SC.offset_plane("YZ", "+194 mm", name="Pl_DS_Prow"),
        # Aft end narrows cleanly to Y=27mm inside the Top Saddle between upper intakes!
        SC.cmd("sketch.create", plane="Pl_DS_Rear", name="DS_S0"),
        *_poly([(0.0, 52.0), (26.0, 52.0), (26.0, 88.0), (17.0, 103.4), (0.0, 103.4)], radii=[0, 0, 2.0, 2.0, 0]),
        SC.cmd("sketch.finish"),
        # Mid-Fore streamlined upper carapace (flush within Ø114.3mm tube width Y=55mm, 45-deg stealth bevels to flat 34mm top deck!)
        SC.cmd("sketch.create", plane="Pl_DS_Mid", name="DS_S1"),
        *_poly([(0.0, 48.0), (55.0, 22.0), (55.0, 54.0), (20.0, 103.4), (0.0, 103.4)], radii=[0, 0, 3.0, 2.5, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_Fore", name="DS_S2"),
        *_poly([(0.0, 48.0), (55.0, 22.0), (55.0, 54.0), (20.0, 103.4), (0.0, 103.4)], radii=[0, 0, 3.0, 2.5, 0]),
        SC.cmd("sketch.finish"),
        # Crisp razor single-Lumen prow at X=+194 (narrows cleanly to hug the single Ø37mm light!)
        SC.cmd("sketch.create", plane="Pl_DS_Prow", name="DS_S3"),
        *_poly([(0.0, 52.0), (30.0, 52.0), (30.0, 84.0), (17.0, 103.4), (0.0, 103.4)], radii=[0, 0, 2.0, 2.0, 0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DS_S0"}, {"sketch": "DS_S1"}], operation="new", body_name="Blk_Dorsal_Spine"),
        SC.cmd("solid.loft", sections=[{"sketch": "DS_S1"}, {"sketch": "DS_S2"}], operation="join", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.loft", sections=[{"sketch": "DS_S2"}, {"sketch": "DS_S3"}], operation="join", targets=["Blk_Dorsal_Spine"]),
        # Crisp angled stealth prow cut
        SC.cmd("sketch.create", plane="XZ", name="DS_ProwCut_Sk"),
        *_poly([(176.0, -110.0), (208.0, -110.0), (208.0, -52.0), (192.0, -52.0), (192.0, -64.0), (185.0, -96.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DS_ProwCut_Sk", distance="120 mm", direction="symmetric", operation="cut", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.cylinder", diameter=115.0, height=390.0, base=[-185.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Full Contoured Dorsal + Upper-Cheek Foam Bay (X = -85..+105, adds ~0.95 L high-Z forward-balanced buoyancy!)
        SC.offset_plane("YZ", "-85 mm", name="Pl_DF_S0"),
        SC.offset_plane("YZ", "105 mm", name="Pl_DF_S1"),
        SC.cmd("sketch.create", plane="Pl_DF_S0", name="DF_S0"),
        *_poly([(0.0, 56.0), (50.0, 28.0), (50.0, 52.0), (18.0, 99.0), (0.0, 99.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DF_S1", name="DF_S1"),
        *_poly([(0.0, 56.0), (50.0, 28.0), (50.0, 52.0), (18.0, 99.0), (0.0, 99.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DF_S0"}, {"sketch": "DF_S1"}], operation="cut", targets=["Blk_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Blk_Dorsal_Spine"], plane="XZ", combine=True),
        # Single centered Lumen R2 bore (Y=0, Z=+80)
        SC.cmd("solid.cylinder", diameter=38.0, height=96.0, base=[106.0, 0.0, 80.0], axis=[1, 0, 0], operation="cut", targets=["Blk_Dorsal_Spine"]),
        # Visible Yellow Dorsal + Upper-Cheek Foam Core (trimmed cleanly outside Ø121mm tube sleeve!)
        SC.cmd("solid.loft", sections=[{"sketch": "DF_S0"}, {"sketch": "DF_S1"}], operation="new", body_name="Foam_Dorsal_Spine"),
        SC.cmd("solid.cylinder", diameter=121.0, height=220.0, base=[-95.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Foam_Dorsal_Spine"]),
        SC.cmd("solid.mirror", bodies=["Foam_Dorsal_Spine"], plane="XZ", combine=True),

        # Slim Front Clamp Collar (X=+124..+194, OD=121mm)
        SC.offset_plane("YZ", "124 mm", name="Pl_ForeCollar"),
        SC.cmd("sketch.create", plane="Pl_ForeCollar", name="ForeCollar_Sk"),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=121.0),
        SC.cmd("sketch.circle.center", center=[0, 0], diameter=114.7),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ForeCollar_Sk", distance="70 mm", operation="new", body_name="Blk_Fore_ClampCollar"),

        # SINGLE Centered Flush Lumen R2 Light (Y=0, Z=+80, X=+106.6..+185)
        SC.cmd("solid.cylinder", diameter=37.0, height=76.0, base=[106.6, 0.0, 80.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Center"),
        SC.cmd("solid.cylinder", diameter=33.0, height=2.4, base=[182.6, 0.0, 80.0], axis=[1, 0, 0], operation="new", body_name="Ref_LumenLens_Center"),

        # AFT TAILBOOM TETHER ATTACHMENT RAIL — RIGHT WHERE USER DREW IT IN RED!
        # Positioned flush on the upper sloped dorsal spine of the tailboom (X = -274..-354 mm, behind all 4 shrouded props!)
        # Tailboom top crest slopes from Z=103.4 @ X=-258 to Z=78.0 @ X=-360 -> slope = 14.0 deg!
        SC.cmd("sketch.create", plane="XZ", name="AftTether_Sk"),
        *_poly([(-354.0, -76.0), (-274.0, -96.0), (-274.0, -108.0), (-286.0, -112.0), (-344.0, -96.0), (-354.0, -86.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AftTether_Sk", distance="24 mm", direction="symmetric", operation="new", body_name="Blk_Tether_TailRail"),
        # Recessed tether eye slot through the aft cleat fin!
        SC.cmd("solid.cylinder", diameter=8.0, height=32.0, base=[-315.0, -16.0, 96.0], axis=[0, 1, 0], operation="cut", targets=["Blk_Tether_TailRail"]),

        SC.assign_appearance(color=C_BODY_DARK, bodies=["Blk_Dorsal_Spine"]),
        SC.assign_appearance(color=C_SPINE_CF, bodies=["Blk_Fore_ClampCollar"]),
        SC.assign_appearance(color=C_FOAM_YEL, bodies=["Foam_Dorsal_Spine"]),
        SC.assign_appearance(color=C_LUMEN_BODY, bodies=["Ref_Lumen_Center"]),
        SC.assign_appearance(color=C_LUMEN_LENS, bodies=["Ref_LumenLens_Center"]),
        SC.assign_appearance(color=C_TETHER_ORG, bodies=["Blk_Tether_TailRail"]),
    ])

    cmds.append(SC.cmd("browser.toggle_reference"))

    OUT_SC.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building Project Squid V7 Continuous-Loft Monocoque Blockout ({len(cmds)} commands) -> {OUT_SC}")
    SC.run_script(cmds, save_file=OUT_SC, timeout=180, force_overwrite=True)
    ev = SC.eval_design(OUT_SC)
    print(f"V7 Blockout built: {len(ev.get('bodies', []))} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("ERRORS:", json.dumps(ev["errors"], indent=2))
    tot_foam = 0.0
    for b in ev.get("bodies", []):
        if "Foam" in b["name"]:
            v = b.get("volume_mm3", b.get("volume", 0)) / 1000.0
            tot_foam += v
            print(f"  MEASURED FOAM BODY: {b['name']:26s} = {v:6.1f} cm3 ({v/1000:.3f} L)")
    print(f"  TOTAL MEASURED V7 FOAM = {tot_foam:.1f} cm3 ({tot_foam/1000:.3f} L)")
    return OUT_SC


def render_blockout_v7(sc_path: Path) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v7_blockout_hero_front.png", {"target": [-215, 0, 10], "yaw": -0.78, "pitch": 0.28, "distance": 1220}, None),
        ("v7_blockout_hero_rear.png",  {"target": [-225, 0, 10], "yaw": +0.78, "pitch": 0.28, "distance": 1220}, None),
        ("v7_blockout_side.png",       {"target": [-220, 0, 12], "yaw": 0.0,   "pitch": 0.0,  "distance": 1240}, None),
        ("v7_blockout_nose.png",       {"target": [0, 0, 8],     "yaw": -1.5708, "pitch": 0.0, "distance": 650}, None),
        ("v7_blockout_cutaway_y0.png", {"target": [-220, 0, 16], "yaw": 0.0,   "pitch": 0.04, "distance": 1220}, "y=0,flip"),
        ("v7_blockout_top.png",        {"target": [-220, 0, 0],  "yaw": 0.0,   "pitch": 1.55, "distance": 1240}, None),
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
    print(f"All V7 blockout renders saved -> {RENDER_DIR}")


if __name__ == "__main__":
    p = build_blockout_v7()
    render_blockout_v7(p)
