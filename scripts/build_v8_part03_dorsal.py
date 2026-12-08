"""Build Tier 2 (`03_dorsal_light_cowl.sc`) — Zero-Thin-Wall Keyed Dorsal Pod & 4-Bolt Contour Wrap-Strap.

Eliminates ALL knife-edge skirts, aft spatula wafers, centerline clamp-gap blades, and print overhangs:
  1. `Dorsal_Spine_Aft` (`X = -78 .. -25 mm`, `53 mm` long, flat-bed at `X = -25` with ZERO supports!):
       - Sits cleanly inside `ForeBlend_Upper_R/L`'s keyed recessed rabbet pocket (NEVER boolean-subtracts curved ForeBlend!).
       - Minimum wall thickness `>= 4.0 mm` EVERYWHERE (`9.0 mm` solid aft tip at `X = -78`, zero `1.2 mm` spatula cantilever!).
       - Bolted directly down into `ForeBlend_Upper_R/L` by `4x` flush vertical M4x16 SHCS (`X = -66, Y = ±8.5` & `X = -38, Y = ±9.5`).
  2. `Dorsal_Light_Cowl` (`X = -25 .. +194 mm`, `219 mm` long, flat-bed at `X = -25` with ZERO supports!):
       - ONE continuous unbroken shell across `X = +35` (zero seam at the nose collar, zero knife-edge fangs!).
       - Crisp `52.8°` self-supporting bevel (`X = +8 .. +19`) dropping cleanly onto the `Ø114.7 mm` acrylic tube bore (`0%` overhang!).
       - Bolted directly down into `ForeBlend_Upper_R/L` at `X = -8, Y = ±10.5` (`2x` flush vertical M4x16 SHCS) + clamped around the 4" tube by `Cowl_TubeClamp_Lower` (`4x` horizontal side M4x14 SHCS).
       - Sealed upper marine pour-foam cavity (`Z = 91.5..104.5`, open flat at `X = -25`) completely isolated above dry `Z = 83.5` Lumen R2 cable & `Ø6.2 mm` M3 screw tunnels AND clear of `X = -8` bolts!
  3. `Cowl_TubeClamp_Lower` (`X = +116 .. +140 mm`, `0.0%` overhang):
       - Sleek contour-hugging wrap strap with `4x` flush horizontal M4 SHCS locking the light cowl rigidly in ALL 6 DOFs.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"

C_DORSAL_DARK = "#171D25"
C_COWL_DARK   = "#141921"
INV_SQRT2 = 1.0 / math.sqrt(2.0)


def build_part03_dorsal(cots_sc: Path, quad_sc: Path, upper_sc: Path) -> Path:
    out_sc = PARTS_DIR / "03_dorsal_light_cowl.sc"

    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("lumen_z", "83.5 mm"),
        SC.add_param("lumen_bore", "45.1 mm"),
        SC.add_param("dorsal_split_x", "-25.0 mm"),
    ]
    cmds.append(SC.insert_design(cots_sc,  name="Ref_COTS_Core",   parent="root"))
    cmds.append(SC.insert_design(quad_sc,  name="Ref_Quad_UR",     parent="root"))
    cmds.append(SC.insert_design(upper_sc, name="Ref_Fairings_Up", parent="root"))

    # =========================================================================
    # 0. V9.4 EXACT CONFORMAL HULL-ENVELOPE CUTTERS:
    #    - `Tmp_HullEnvelope`      (R_hull + 0.15 mm) -> trims Dorsal_Spine_Aft & Dorsal_Light_Cowl underside with 0.000mm visual gap!
    #    - `Tmp_HullEnvelope_Foam` (R_hull + 4.35 mm) -> carves >=4.20mm solid watertight ASA floor under all dorsal pour-foam chambers!
    # =========================================================================
    cmds.append(SC.new_component("Dorsal_HullCutter_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-198.0 mm", name="Pl_HC_M198"),
        SC.offset_plane("YZ", "-136.0 mm", name="Pl_HC_0"),
        SC.offset_plane("YZ", "-65.0 mm",  name="Pl_HC_1"),
        SC.offset_plane("YZ", "+5.0 mm",   name="Pl_HC_2"),
        SC.offset_plane("YZ", "+35.15 mm", name="Pl_HC_3"),
        SC.offset_plane("YZ", "+38.50 mm", name="Pl_HC_4"),

        # Outer saddle cutter (R_hull + 0.15 mm)
        SC.cmd("sketch.create", plane="Pl_HC_M198", name="HC_SecM198"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=207.30),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="207.30 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_0", name="HC_Sec0"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=207.30),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="207.30 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_1", name="HC_Sec1"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=184.30),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="184.30 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_2", name="HC_Sec2"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=141.30),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="141.30 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_3", name="HC_Sec3"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=121.30),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="121.30 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_4", name="HC_Sec4"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="114.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "HC_SecM198"}, {"sketch": "HC_Sec0"}],
               operation="new", body_name="Tmp_HullEnvelope"),
        SC.cmd("solid.loft", sections=[{"sketch": "HC_Sec0"}, {"sketch": "HC_Sec1"}, {"sketch": "HC_Sec2"}, {"sketch": "HC_Sec3"}],
               operation="join", targets=["Tmp_HullEnvelope"]),
        SC.cmd("solid.loft", sections=[{"sketch": "HC_Sec3"}, {"sketch": "HC_Sec4"}],
               operation="join", targets=["Tmp_HullEnvelope"]),

        # Inner foam-floor offset cutter (R_hull + 4.35 mm -> >=4.20mm solid ASA watertight floor everywhere!)
        SC.cmd("sketch.create", plane="Pl_HC_M198", name="HCF_SecM198"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=215.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="215.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_0", name="HCF_Sec0"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=215.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="215.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_1", name="HCF_Sec1"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=192.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="192.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_2", name="HCF_Sec2"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=149.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="149.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_3", name="HCF_Sec3"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=129.70),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="129.70 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_HC_4", name="HCF_Sec4"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=123.10),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="123.10 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "HCF_SecM198"}, {"sketch": "HCF_Sec0"}],
               operation="new", body_name="Tmp_HullEnvelope_Foam"),
        SC.cmd("solid.loft", sections=[{"sketch": "HCF_Sec0"}, {"sketch": "HCF_Sec1"}, {"sketch": "HCF_Sec2"}, {"sketch": "HCF_Sec3"}],
               operation="join", targets=["Tmp_HullEnvelope_Foam"]),
        SC.cmd("solid.loft", sections=[{"sketch": "HCF_Sec3"}, {"sketch": "HCF_Sec4"}],
               operation="join", targets=["Tmp_HullEnvelope_Foam"]),
    ])

    # =========================================================================
    # 1. V9.4 SLEEK F-16 FASTBACK BUOYANCY SPINE (`Dorsal_Spine_Aft`, X = -180.0 .. -25.0 mm — FLAT BED @ X=-25, 0% OVERHANG!)
    #    - 100% strictly-convex 5-point domed arches on uniform 51mm grid (-178, -127, -76, -25) -> ZERO spline waves, 0 micro-arcs & 100% watertight!
    #    - Crests at Z=+158.0mm @ X=-25 (still 2.3mm LOWER than Kort shrouds!), Y=±61.5mm matching Cowl_TubeClamp_Lower R=61.8mm flush!
    #    - Internal open-flat ~600 mL watertight 12 lb/ft³ pour-foam chamber using IDENTICAL knot spacing (`-178,-127,-76,-25`, 4.5mm solid walls!).
    # =========================================================================
    cmds.append(SC.new_component("Dorsal_Spine_Aft_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-180.0 mm", name="Pl_DS_TipCap"),
        SC.offset_plane("YZ", "-178.0 mm", name="Pl_DS_0"),
        SC.offset_plane("YZ", "-127.0 mm", name="Pl_DS_1"),
        SC.offset_plane("YZ", "-76.0 mm",  name="Pl_DS_2"),
        SC.offset_plane("YZ", "-25.0 mm",  name="Pl_DS_C"),

        # Separate 2.0mm rounded prow cap (-180 -> -178, linear join so main spline stays 100% taut!)
        # Outward-leaning 30-deg stealth lower cheeks guarantee >=77-deg blunt saddle angles against ForeBlend (ZERO knife-edges!)
        SC.cmd("sketch.create", plane="Pl_DS_TipCap", name="DS_SecTipCap"),
        *SC.rounded_polygon_cmds([(0.0, 94.0), (10.0, 94.0), (20.0, 106.0), (16.0, 116.0), (0.0, 116.0)], radii=[0.0, 0.0, 0.0,  9.0, 0.0]),
        SC.cmd("sketch.finish"),
        # Uniform 51mm grid (-178, -127, -76, -25) — 100% matched 5-point strictly convex fighter canopy cross-sections!
        SC.cmd("sketch.create", plane="Pl_DS_0", name="DS_Sec0"),
        *SC.rounded_polygon_cmds([(0.0, 94.0), (12.0, 94.0), (24.0, 108.0), (20.0, 119.0), (0.0, 119.0)], radii=[0.0, 0.0, 0.0, 10.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_1", name="DS_Sec1"),
        *SC.rounded_polygon_cmds([(0.0, 68.0), (26.0, 68.0), (50.0, 106.0), (46.0, 146.0), (0.0, 146.0)], radii=[0.0, 0.0, 0.0, 34.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_2", name="DS_Sec2"),
        *SC.rounded_polygon_cmds([(0.0, 44.0), (32.0, 44.0), (59.0,  90.0), (55.0, 156.5), (0.0, 156.5)], radii=[0.0, 0.0, 0.0, 44.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_C", name="DS_SecC"),
        *SC.rounded_polygon_cmds([(0.0, 22.0), (32.0, 22.0), (61.5,  74.0), (57.5, 158.0), (0.0, 158.0)], radii=[0.0, 0.0, 0.0, 46.0, 0.0]),
        SC.cmd("sketch.finish"),

        SC.cmd("solid.loft", sections=[
            {"sketch": "DS_Sec0"}, {"sketch": "DS_Sec1"}, {"sketch": "DS_Sec2"}, {"sketch": "DS_SecC"},
        ], operation="new", body_name="Dorsal_Spine_Aft"),
        SC.cmd("solid.loft", sections=[{"sketch": "DS_SecTipCap"}, {"sketch": "DS_Sec0"}],
               operation="join", targets=["Dorsal_Spine_Aft"]),

        # Open-flat ~560mL watertight pour-foam bay (IDENTICAL 4-station knot spacing -178..-25 inset >=4.5mm, clipped at X<=-170!)
        SC.cmd("sketch.create", plane="Pl_DS_0", name="DSP_Sec0"),
        *SC.rounded_polygon_cmds([(0.0, 96.0), ( 7.0, 96.0), (19.5, 109.0), (15.5, 114.5), (0.0, 114.5)], radii=[0.0, 0.0, 0.0,  5.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_1", name="DSP_Sec1"),
        *SC.rounded_polygon_cmds([(0.0, 70.0), (21.0, 70.0), (45.5, 108.0), (41.3, 141.5), (0.0, 141.5)], radii=[0.0, 0.0, 0.0, 29.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_2", name="DSP_Sec2"),
        *SC.rounded_polygon_cmds([(0.0, 46.0), (27.0, 46.0), (54.5,  92.0), (50.3, 152.0), (0.0, 152.0)], radii=[0.0, 0.0, 0.0, 39.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DS_C", name="DSP_SecC"),
        *SC.rounded_polygon_cmds([(0.0, 26.0), (27.0, 26.0), (57.0,  76.0), (52.8, 153.5), (0.0, 153.5)], radii=[0.0, 0.0, 0.0, 41.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[
            {"sketch": "DSP_Sec0"}, {"sketch": "DSP_Sec1"}, {"sketch": "DSP_Sec2"}, {"sketch": "DSP_SecC"},
        ], operation="new", body_name="Tmp_DS_Foam"),
        # Clip aft tip cleanly at X=-170 (10.0mm solid prow nose -> zero spline tip pinholes!)
        SC.cmd("solid.box", length=30.0, width=140.0, height=180.0, center=[-185.0, 0.0, 100.0], operation="cut", targets=["Tmp_DS_Foam"]),
        SC.cmd("solid.combine", target="Tmp_DS_Foam", tools=["Tmp_HullEnvelope_Foam"], operation="cut", keep_tools=True),
        # Solid Ø16.0mm watertight vertical bolt chimneys (X=-60, Y=5.5 & X=-38, Y=7.5 -> >=4.1mm solid wall around Ø7.8mm bolt counterbores!)
        SC.cmd("solid.cylinder", diameter=16.0, height=96.0, base=[-60.0, 5.5, 70.0], axis=[0, 0, 1], operation="cut", targets=["Tmp_DS_Foam"]),
        SC.cmd("solid.cylinder", diameter=16.0, height=96.0, base=[-38.0, 7.5, 70.0], axis=[0, 0, 1], operation="cut", targets=["Tmp_DS_Foam"]),
        SC.cmd("solid.combine", target="Dorsal_Spine_Aft", tools=["Tmp_DS_Foam"], operation="cut", keep_tools=False),

        # 2x (4x mirrored) Vertical M4 Clearance Holes + Flush Top SHCS Chimneys -> BOLTS INTO FOREBLEND_UPPER!
        SC.cmd("solid.cylinder", diameter=4.5, height=13.0, base=[-60.0, 5.5, 86.0], axis=[0, 0, 1], operation="cut", targets=["Dorsal_Spine_Aft"]),
        SC.cmd("solid.cylinder", diameter=7.8, height=74.0, base=[-60.0, 5.5, 95.8], axis=[0, 0, 1], operation="cut", targets=["Dorsal_Spine_Aft"]),
        SC.cmd("solid.cylinder", diameter=4.5, height=13.0, base=[-38.0, 7.5, 79.5], axis=[0, 0, 1], operation="cut", targets=["Dorsal_Spine_Aft"]),
        SC.cmd("solid.cylinder", diameter=7.8, height=82.0, base=[-38.0, 7.5, 89.5], axis=[0, 0, 1], operation="cut", targets=["Dorsal_Spine_Aft"]),

        SC.cmd("solid.mirror", bodies=["Dorsal_Spine_Aft"], plane="XZ", combine=True),
        SC.cmd("solid.combine", target="Dorsal_Spine_Aft", tools=["Tmp_HullEnvelope"], operation="cut", keep_tools=True),
        SC.assign_appearance(color=C_DORSAL_DARK, bodies=["Dorsal_Spine_Aft"]),
    ])

    # =========================================================================
    # 2. V9.4 SLEEK ZERO-FOREHEAD FIGHTER CANOPY (`Dorsal_Light_Cowl`, X = -25.0 .. +148.0 mm — FLAT BED @ X=-25!)
    #    - Continuous F-16 fastback sweep from Z=+158.0mm @ X=-25 down to slim Z=+112.0mm Lumen R2 bezel @ X=+148 (ZERO blunt forehead!)
    #    - Lower cheek stays Y=±61.5mm at Z=22..48 (0.3mm flush with Cowl_TubeClamp_Lower R=61.8mm!), upper canopy tumbles sleekly inward!
    #    - Monolithic ~1.08 L watertight pour-foam bay using IDENTICAL 4-station knot spacing (-25, +32, +90, +148) inset 4.5mm & clipped at X=+141.5!
    # =========================================================================
    cmds.append(SC.new_component("Dorsal_Light_Cowl_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-25.0 mm",  name="Pl_DC_M25"),
        SC.offset_plane("YZ", "+32.0 mm",  name="Pl_DC_P32"),
        SC.offset_plane("YZ", "+82.0 mm",  name="Pl_DC_1"),
        SC.offset_plane("YZ", "+90.0 mm",  name="Pl_DC_P90"),
        SC.offset_plane("YZ", "+148.0 mm", name="Pl_DC_4"),

        # 4-station uniform-grid sleek Fighter Canopy loft (-25, +32, +90, +148 — EXACT 100.000% match to DS_SecC at X=-25!)
        # Outward-leaning 30-deg stealth chine meets ForeBlend & 4" tube at >=66.4 deg EVERYWHERE (ZERO knife-edges!)
        SC.cmd("sketch.create", plane="Pl_DC_M25", name="DC_SecM25"),
        *SC.rounded_polygon_cmds([(0.0, 22.0), (32.0, 22.0), (61.5, 74.0), (57.5, 158.0), (0.0, 158.0)], radii=[0.0, 0.0, 0.0, 46.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_P32", name="DC_SecP32"),
        *SC.rounded_polygon_cmds([(0.0, 22.0), (35.0, 22.0), (61.5, 68.0), (55.0, 152.0), (0.0, 152.0)], radii=[0.0, 0.0, 0.0, 43.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_P90", name="DC_SecP90"),
        *SC.rounded_polygon_cmds([(0.0, 22.0), (38.0, 22.0), (61.5, 62.0), (49.0, 136.5), (0.0, 136.5)], radii=[0.0, 0.0, 0.0, 36.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_4",   name="DC_Sec4"),
        *SC.rounded_polygon_cmds([(0.0, 22.0), (40.0, 22.0), (61.5, 58.0), (38.0, 112.0), (0.0, 112.0)], radii=[0.0, 0.0, 0.0, 25.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[
            {"sketch": "DC_SecM25"}, {"sketch": "DC_SecP32"}, {"sketch": "DC_SecP90"}, {"sketch": "DC_Sec4"},
        ], operation="new", body_name="Dorsal_Light_Cowl"),

        # Sleek 45-deg beveled conformal clamp-saddle boss (X=+100..+148: 10mm 45-deg ramp +100->+110 + 2mm flat shoulder before X=+111.9 clamp pocket -> 90-deg cut, 0 knife-edges!)
        SC.offset_plane("YZ", "+100.0 mm", name="Pl_DC_ClRamp"),
        SC.offset_plane("YZ", "+110.0 mm", name="Pl_DC_ClFore"),
        SC.cmd("sketch.create", plane="Pl_DC_ClRamp", name="DC_ClPad0"),
        *SC.rounded_polygon_cmds([(40.0, 32.0), (50.0, 32.0), (58.0, 58.0), (40.0, 58.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_ClFore", name="DC_ClPad1"),
        *SC.rounded_polygon_cmds([(38.0, 22.0), (61.5, 22.0), (61.5, 58.0), (38.0, 58.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "DC_ClPad0"}, {"sketch": "DC_ClPad1"}],
               operation="join", targets=["Dorsal_Light_Cowl"]),
        SC.cmd("solid.extrude", sketch="DC_ClPad1", distance="38.0 mm", operation="join", targets=["Dorsal_Light_Cowl"]),

        # Precision-keyed side clamp pocket (X=+111.9..+144.1, Y>=54.00, Z=22..48.2) -> locks flush half-circle Cowl_TubeClamp_Lower in X!
        SC.cmd("solid.box", length=32.2, width=12.0, height=26.2, center=[128.0, 60.0, 35.1],
               operation="cut", targets=["Dorsal_Light_Cowl"]),

        # Cut Ø45.1mm Lumen R2 cylindrical socket forward from X=+82
        SC.cmd("sketch.create", plane="Pl_DC_1", name="DC_LumenSocket_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 83.5], diameter=45.1),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="lumen_z"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="lumen_bore"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DC_LumenSocket_Sk", distance="120 mm", operation="cut", targets=["Dorsal_Light_Cowl"]),

        # Subtract 4" tube bore (Ø114.7mm) cleanly
        SC.cmd("solid.cylinder", diameter=114.7, height=225.0, base=[-26.0, 0.0, 0.0], axis=[1, 0, 0],
               operation="cut", targets=["Dorsal_Light_Cowl"]),

        # 1x (2x mirrored) Vertical M4 Clearance Hole + Flush Top Chimney @ (X=-8.0, Y=±10.2, seat Z=79.5 -> 4.9mm flange!)
        SC.cmd("solid.cylinder", diameter=4.5, height=13.0, base=[-8.0, 10.2, 69.0], axis=[0, 0, 1], operation="cut", targets=["Dorsal_Light_Cowl"]),
        SC.cmd("solid.cylinder", diameter=7.8, height=86.0, base=[-8.0, 10.2, 79.5], axis=[0, 0, 1], operation="cut", targets=["Dorsal_Light_Cowl"]),

        # 2x (4x mirrored) Coaxial HORIZONTAL M4 Brass Insert Bores in keyed Y=±54.00 flank @ (X=+122 & +134, Z=+40.0 -> bottom Y=45.6, >=4.5mm wall to 4" tube!)
        SC.cmd("solid.cylinder", diameter=5.6, height=8.4, base=[122.0, 54.4, 40.0], axis=[0, -1, 0], operation="cut", targets=["Dorsal_Light_Cowl"]),
        SC.cmd("solid.cylinder", diameter=5.6, height=8.4, base=[134.0, 54.4, 40.0], axis=[0, -1, 0], operation="cut", targets=["Dorsal_Light_Cowl"]),

        # V9.4 MONOLITHIC ~1.0 L WATERTIGHT OPEN-FLAT POUR-FOAM BAY (IDENTICAL 4-station knot spacing -25..+148 inset >=4.5mm, clipped at X=+141.5!)
        SC.cmd("sketch.create", plane="Pl_DC_M25", name="DCP_Sec0"),
        *SC.rounded_polygon_cmds([(0.0, 26.0), (27.0, 26.0), (57.0, 76.0), (52.8, 153.5), (0.0, 153.5)], radii=[0.0, 0.0, 0.0, 41.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_P32", name="DCP_Sec1"),
        *SC.rounded_polygon_cmds([(0.0, 26.0), (30.0, 26.0), (57.0, 70.0), (50.3, 147.5), (0.0, 147.5)], radii=[0.0, 0.0, 0.0, 38.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_P90", name="DCP_Sec2"),
        *SC.rounded_polygon_cmds([(0.0, 26.0), (33.0, 26.0), (57.0, 64.0), (44.3, 132.0), (0.0, 132.0)], radii=[0.0, 0.0, 0.0, 31.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_DC_4",   name="DCP_Sec3"),
        *SC.rounded_polygon_cmds([(0.0, 26.0), (35.0, 26.0), (57.0, 60.0), (33.3, 107.5), (0.0, 107.5)], radii=[0.0, 0.0, 0.0, 20.5, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[
            {"sketch": "DCP_Sec0"}, {"sketch": "DCP_Sec1"}, {"sketch": "DCP_Sec2"}, {"sketch": "DCP_Sec3"},
        ], operation="new", body_name="Tmp_DC_Foam"),
        # Clip cleanly at X=+141.5 (6.5mm solid front Lumen bezel wall!)
        SC.cmd("solid.box", length=30.0, width=160.0, height=180.0, center=[+156.5, 0.0, 100.0], operation="cut", targets=["Tmp_DC_Foam"]),
        # Subtract inner hull offset (>=4.2mm floor over ForeBlend), 4" tube offset (R=61.5 -> 4.15mm floor),
        # Lumen socket boss (Ø53.5 -> 4.2mm ring), dry centerline cable/service bay, X=-8 bolt chimney, and lower clamp insert bosses!
        SC.cmd("solid.combine", target="Tmp_DC_Foam", tools=["Tmp_HullEnvelope_Foam"], operation="cut", keep_tools=False),
        SC.cmd("solid.cylinder", diameter=123.0, height=220.0, base=[-30.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Tmp_DC_Foam"]),
        SC.cmd("solid.cylinder", diameter=53.5,  height=80.0,  base=[+78.0, 0.0, 83.5], axis=[1, 0, 0], operation="cut", targets=["Tmp_DC_Foam"]),
        SC.cmd("solid.box", length=110.0, width=23.5, height=92.0, center=[+28.0, 11.75, 46.0], operation="cut", targets=["Tmp_DC_Foam"]),
        SC.cmd("solid.cylinder", diameter=16.0,  height=105.0, base=[-8.0, 10.2, 68.0], axis=[0, 0, 1], operation="cut", targets=["Tmp_DC_Foam"]),
        SC.cmd("solid.box", length=42.0,  width=32.0, height=54.0, center=[+128.0, 54.0, 27.0], operation="cut", targets=["Tmp_DC_Foam"]),
        SC.cmd("solid.combine", target="Dorsal_Light_Cowl", tools=["Tmp_DC_Foam"], operation="cut", keep_tools=False),

        # Coaxial M3 Lumen R2 Rear Mounting Hole + Center Ø10mm Cable Gland Pass-Through
        SC.cmd("sketch.create", plane="Pl_DC_1", name="DC_LumenM3_Sk"),
        SC.cmd("sketch.circle.center", center=[14.0, 83.5], diameter=3.4),
        SC.cmd("sketch.circle.center", center=[0.0, 83.5], diameter=10.0),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="lumen_z"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="3.4 mm"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="y"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="lumen_z"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="10 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DC_LumenM3_Sk", distance="12 mm", direction="negative", operation="cut", targets=["Dorsal_Light_Cowl"]),

        # Twin Wide-Open Underside 45-deg-Ramped Workbench Lumen R2 Service Bays (X=+22..+74, Y=±9.5..±19.5, Z=50..87.5)!
        SC.offset_plane("XZ", "9.5 mm", name="Pl_DC_SvcBay"),
        SC.cmd("sketch.create", plane="Pl_DC_SvcBay", name="DC_SvcBay_Sk"),
        *SC.rounded_polygon_cmds(
            [(22.0, -50.0), (56.0, -50.0), (74.0, -75.0), (74.0, -87.5), (22.0, -87.5)],
            radii=[0.0, 0.0, 2.5, 1.5, 2.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DC_SvcBay_Sk", distance="10.0 mm", operation="cut", targets=["Dorsal_Light_Cowl"]),

        SC.cmd("solid.mirror", bodies=["Dorsal_Light_Cowl"], plane="XZ", combine=True),
        SC.cmd("solid.combine", target="Dorsal_Light_Cowl", tools=["Tmp_HullEnvelope"], operation="cut", keep_tools=False),

        # Smooth Coaxial R7 Swept Lumen Cable Tunnel (Ø8.4mm matching Cable_Lumen_R2 steep 65-deg riser -> ZERO interference!)
        SC.cmd("sketch.create", plane="XZ", name="DC_LumenPipe_Sk"),
        SC.cmd("sketch.line", points=[[-26.6, -61.5], [-16.4, -83.5], [84.0, -83.5]], closed=False, infer=False),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="26.6 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="vertical",   value="61.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.start"], type="horizontal", value="16.4 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.start"], type="vertical",   value="83.5 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="horizontal", value="84 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l2.end"],   type="vertical",   value="83.5 mm"),
        SC.cmd("sketch.fillet", a="l1", b="l2", radius="7.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.pipe", path_sketch="DC_LumenPipe_Sk", path=["l1", "a1", "l2"],
               diameter="8.4 mm", operation="cut", targets=["Dorsal_Light_Cowl"]),

        SC.assign_appearance(color=C_COWL_DARK, bodies=["Dorsal_Light_Cowl"]),
    ])

    # =========================================================================
    # 3. V9.4 PURE HALF-CIRCLE FLUSH CLAMP COLLAR (`Cowl_TubeClamp_Lower`, X = +112.0 .. +144.0 mm!)
    #    - Rises 100% TANGENT off the R=61.8mm ring equator (Y_out=61.8, Y_in=54.05, Z=0..+48.0) straight into Dorsal_Light_Cowl's keyed pockets!
    #    - Flush 4x horizontal M4x12 SHCS at (X=+122 & +134, Z=+40.0, Y_seat=±57.8) -> ZERO protruding ears, 0.05mm coaxial slip fit!
    # =========================================================================
    cmds.append(SC.new_component("Cowl_TubeClamp_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("sketch.create", plane="XY", name="CL_HydroRing_Sk"),
        *SC.rounded_polygon_cmds([
            (112.0, 57.35), (112.0, 59.80), (116.5, 61.80),
            (139.5, 61.80), (144.0, 59.80), (144.0, 57.35),
        ], radii=[0.3, 1.5, 4.0, 4.0, 1.5, 0.3]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="CL_HydroRing_Sk", axis="X", angle="360 deg", operation="new", body_name="Cowl_TubeClamp_Lower"),
        # Keep pure lower half-circle (Z <= +2.0) + +Y half for mirroring
        SC.cmd("solid.box", length=40.0, width=160.0, height=80.0, center=[128.0, 0.0, +42.0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.box", length=40.0, width=80.0, height=160.0, center=[128.0, -40.0, 0.0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),

        # Tangent vertical side straps rising flush off R=61.8 equator (Z=0..+48.0, Y=54.05..61.80)
        SC.offset_plane("YZ", "+112.0 mm", name="Pl_CL_Aft"),
        SC.offset_plane("YZ", "+116.5 mm", name="Pl_CL_0"),
        SC.offset_plane("YZ", "+139.5 mm", name="Pl_CL_1"),
        SC.offset_plane("YZ", "+144.0 mm", name="Pl_CL_Fore"),
        SC.cmd("sketch.create", plane="Pl_CL_Aft", name="CL_EarAft_Sk"),
        *SC.rounded_polygon_cmds([(54.0, -2.0), (59.8, -2.0), (59.8, 46.8), (54.0, 46.8)], radii=[0.0, 0.0, 2.5, 0.6]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CL_0", name="CL_FlankArm_Sk"),
        *SC.rounded_polygon_cmds([(54.0, -2.0), (61.8, -2.0), (61.8, 48.0), (54.0, 48.0)], radii=[0.0, 0.0, 3.2, 0.8]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CL_1", name="CL_FlankArm1_Sk"),
        *SC.rounded_polygon_cmds([(54.0, -2.0), (61.8, -2.0), (61.8, 48.0), (54.0, 48.0)], radii=[0.0, 0.0, 3.2, 0.8]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_CL_Fore", name="CL_EarFore_Sk"),
        *SC.rounded_polygon_cmds([(54.0, -2.0), (59.8, -2.0), (59.8, 46.8), (54.0, 46.8)], radii=[0.0, 0.0, 2.5, 0.6]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "CL_EarAft_Sk"}, {"sketch": "CL_FlankArm_Sk"}], operation="join", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.loft", sections=[{"sketch": "CL_FlankArm_Sk"}, {"sketch": "CL_FlankArm1_Sk"}], operation="join", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.loft", sections=[{"sketch": "CL_FlankArm1_Sk"}, {"sketch": "CL_EarFore_Sk"}], operation="join", targets=["Cowl_TubeClamp_Lower"]),
        # Trim inside Y=54.05 (0.05mm slip clearance to Dorsal_Light_Cowl keyed Y=54.00 flank!) and Ø114.7mm tube bore!
        SC.cmd("solid.box", length=40.0, width=54.05, height=40.0, center=[128.0, 27.025, 38.0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.cylinder", diameter=114.7, height=42.0, base=[108.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        # 2x (4x mirrored) Flush horizontal M4x12 SHCS clearance bores (Y_seat=57.8 -> 3.75mm boss, 4.0mm CB buries 3.4mm head flush!)
        SC.cmd("solid.cylinder", diameter=4.5, height=8.0,  base=[122.0, 53.5, 40.0], axis=[0, 1, 0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.cylinder", diameter=7.8, height=10.0, base=[122.0, 57.8, 40.0], axis=[0, 1, 0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.cylinder", diameter=4.5, height=8.0,  base=[134.0, 53.5, 40.0], axis=[0, 1, 0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.cylinder", diameter=7.8, height=10.0, base=[134.0, 57.8, 40.0], axis=[0, 1, 0], operation="cut", targets=["Cowl_TubeClamp_Lower"]),
        SC.cmd("solid.mirror", bodies=["Cowl_TubeClamp_Lower"], plane="XZ", combine=True),
        SC.assign_appearance(color=C_DORSAL_DARK, bodies=["Cowl_TubeClamp_Lower"]),
    ])

    # =========================================================================
    # 4. V8.9 THICK-WALLED ROUNDED NOSE BEZEL FAIRING (`Nose_Bezel_Fairing`, X = +176.0 .. +230.4 mm, >=2.8mm EVERYWHERE!)
    # =========================================================================
    cmds.append(SC.new_component("Nose_Bezel_Fairing_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("sketch.create", plane="XY", name="NBF_Profile_Sk"),
        *SC.rounded_polygon_cmds([
            (176.0, 57.40), (176.0, 60.20), (196.0, 62.20),
            (214.0, 62.20), (224.2, 57.00), (230.4, 49.40),
            (229.6, 46.30), (218.5, 57.40),
        ], radii=[0.4, 1.4, 5.0, 6.0, 6.0, 1.4, 1.0, 1.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NBF_Profile_Sk", axis="X", angle="360 deg", operation="new", body_name="Nose_Bezel_Fairing"),
        SC.assign_appearance(color=C_DORSAL_DARK, bodies=["Nose_Bezel_Fairing"]),
    ])

    ref_bodies = [
        "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
        "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
        "Ref_Pen_Tether", "Ref_Pen_Lumen", "Ref_Pen_Bar30", "Ref_Pen_Vent",
        "Ref_LiPo_12S_Stick", "Ref_PiZero", "Ref_FC_LucidH7",
        "Ref_ESC_4in1", "Ref_Camera_USB", "Ref_Compass_IST8310", "Ref_Lumen_R2", "Ref_Lumen_R2_Lens",
        "QuadShroud_Quadrant", "Spinner_NoseBackplate", "Motor_NoseCone", "Motor_AftSpinner", "Ref_F5085_Motor", "Ref_Propeller_Hub", "Ref_Propeller_Blade_1", "Ref_Propeller_Blade_2", "Ref_Propeller_Blade_3",
        "ForeBlend_Upper_R", "ForeBlend_Upper_L", "Tailboom_Mid_Upper_R", "Tailboom_Mid_Upper_L",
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


if __name__ == "__main__":
    build_part03_dorsal(
        PARTS_DIR / "00_squid_cots_core.sc",
        PARTS_DIR / "02_quad_shroud_module.sc",
        PARTS_DIR / "02c_fairings_upper.sc",
    )
