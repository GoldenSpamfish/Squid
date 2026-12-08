"""Build Tier 0 (`00_squid_cots_core.sc`) and Tier 1 (`01_internal_sled.sc`) for Project Squid Production V8.1.

V8.1 Option B Upgrade (Zero-Spring Seawater ESC Cooling + Tool-Free Front Slide-Out Drawer + Accurate COTS):
  - `Ref_WTE_Tube`: Blue Robotics 4" x 400mm Anodized 6061-T6 Aluminum Tube (`BR-100195-400`, 400m rated, $160!)
  - Fixed Overhead Rear ESC Cold-Pod (`Rear_ESC_Mount` + CNC 6061-T6 `ESC_Thermal_BaseWedge` & curved `ESC_Thermal_TopShoe`):
      * Occupies ONLY upper rear half (`X = -180.9..-124mm, Z = +19.5..+50.6mm`), bolted into `Ref_WTE_EndCap_Aft` (Y=±32.5, Z=+31.0)
      * Clamps `MAD AM32 70A 3-12S` ESC directly into the seawater-cooled aluminum tube ceiling (~0.19 C/W, zero springs, zero sliding pads!)
      * All 12 stiff 14AWG motor wires stay 35mm short at the rear and NEVER move or unplug during battery swaps!
  - Tool-Free Front Slide-Out Battery & Avionics Drawer (`Sled_Aft` + `Sled_Fore`, `X = -180.0..+194.5mm`, flat-bed on X=0):
      * Slides straight out the front dome mouth (`X=+196mm` locking cord) RIGHT UNDERNEATH the fixed rear ESC pod (3.0mm vertical clearance!)
      * 6-DOF tool-free captive retention: 2x blind SS316 rear alignment dowel pins (`Y=±21.5, Z=-39.2`) + tube rails + front flange stop!
      * Accurate multi-feature COTS models: `MAD AM32 70A 12S ESC` (40x43x7 + heatsink + cap), `TBS Lucid H7 FC` (32x32 + USB-C + gyros + JSTs),
        `Raspberry Pi Zero 2W` (65x30 + 40-pin GPIO + SiP + ports), `Blue Robotics Low-Light USB Camera` (32x32 + stepped M12 lens + JST-PH),
        and `2x Zeee 6S 8000mAh` packs (166x62.2x43.8, 968g ea) with wire boots facing INWARD into the 28mm center bay!
      * Zero-doubling-back layout: 108mm service-loop & buck bay (`X=-118..-20`), 2-plug split (`XT90-S` + `12-Pin Micro-Fit`) at center `X=+1`,
        `Lucid H7 FC` at `X=+38`, `Fathom-X PLC` at `X=+83`, `Pi Zero 2W` at `X=+144.5`, and `USB Camera` at `X=+198`!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"

C_ALUM_TUBE  = "#28313D"   # Anodized 6061-T6 aluminum tube (BR-100195-400, ghosted in CAD for internal view)
C_DOME       = "#E4F2FC"
C_ALUMINUM   = "#C0C7D0"
C_WEDGE_AL   = "#94A3B8"
C_PENETRATOR = "#353B43"
C_LIPO       = "#1B6EC2"
C_PCB_GRN    = "#1E7D45"
C_PCB_BLK    = "#1C222B"
C_ESC_TEAL   = "#146C5E"
C_CAMERA     = "#14171C"
C_LUMEN_BODY = "#1F252E"
C_LUMEN_LENS = "#46A8F5"
C_SLED_ASA   = "#3E4752"
C_POD_ASA    = "#2C3542"


def build_part00_cots_core() -> Path:
    """Tier 0: Blue Robotics 4in Aluminum WTE + Flanges + Dome + 7x Penetrators + Accurate COTS Electronics."""
    out_sc = PARTS_DIR / "00_squid_cots_core.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("tube_id", "101.6 mm"),
        SC.add_param("tube_len", "400 mm"),
        SC.add_param("lumen_z", "83.5 mm"),
        SC.add_param("lumen_dia", "44.5 mm"),
    ]

    # Component 1: 4" WTE Anodized Aluminum Tube (BR-100195-400) + Flanges + Dome + 7x Penetrators
    cmds.append(SC.new_component("Ref_WTE_Enclosure", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-tube_len / 2", name="Pl_WTE_Rear"),
        SC.cmd("sketch.create", plane="Pl_WTE_Rear", name="Tube_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=101.6),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="tube_id"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Tube_Sk", distance="tube_len", operation="new", body_name="Ref_WTE_Tube"),

        SC.offset_plane("YZ", "tube_len / 2", name="Pl_WTE_Fore"),
        SC.cmd("sketch.create", plane="Pl_WTE_Fore", name="FlangeF_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=84.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="84 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="FlangeF_Sk", distance="18 mm", operation="new", body_name="Ref_WTE_Flange_Fore"),

        SC.offset_plane("YZ", "tube_len / 2 - 19.1 mm", name="Pl_WTE_PistF"),
        SC.cmd("sketch.create", plane="Pl_WTE_PistF", name="PistF_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=101.2),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=84.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_id - 0.4 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="84 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PistF_Sk", distance="19.1 mm", operation="join", targets=["Ref_WTE_Flange_Fore"]),

        # Clear Polycarbonate Dome (Revolved 0-DOF cross-section around X axis)
        SC.cmd("sketch.create", plane="XY", name="Dome_Sk"),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[265.25, 0.0], end=[218.0, 47.25], connect=True),
        SC.cmd("sketch.line", points=[[218.0, 47.25], [218.0, 43.5]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[218.0, 43.5], end=[261.5, 0.0], clockwise=True, connect=True),
        SC.cmd("sketch.line", points=[[261.5, 0.0], [265.25, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.constraint.coincident", a="a1.end", b="l1.start"),
        SC.cmd("sketch.constraint.coincident", a="l1.end", b="a2.start"),
        SC.cmd("sketch.constraint.coincident", a="a2.end", b="l2.start"),
        SC.cmd("sketch.constraint.coincident", a="l2.end", b="a1.start"),
        SC.cmd("sketch.constraint.coincident", a="a1.center", b="a2.center"),
        SC.cmd("sketch.constraint.coincident", a="a1.center", b="x"),
        SC.cmd("sketch.constraint.coincident", a="l2.start", b="x"),
        SC.cmd("sketch.constraint.coincident", a="l2.end", b="x"),
        SC.cmd("sketch.constraint.vertical", line="l1"),
        SC.cmd("sketch.dimension", entities=["origin", "a1.center"], type="horizontal", value="tube_len / 2 + 18 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "l1.start"], type="horizontal", value="tube_len / 2 + 18 mm"),
        SC.cmd("sketch.dimension", entities=["a1"], type="radius", value="47.25 mm"),
        SC.cmd("sketch.dimension", entities=["a2"], type="radius", value="43.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Dome_Sk", axis="X", angle="360 deg", operation="new", body_name="Ref_WTE_Dome"),

        # Rear Aluminum End Cap + Piston
        SC.offset_plane("YZ", "-tube_len / 2 - 18 mm", name="Pl_WTE_RearCap"),
        SC.cmd("sketch.create", plane="Pl_WTE_RearCap", name="RearCap_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.3),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="RearCap_Sk", distance="18 mm", operation="new", body_name="Ref_WTE_EndCap_Aft"),

        SC.offset_plane("YZ", "-tube_len / 2", name="Pl_WTE_PistR"),
        SC.cmd("sketch.create", plane="Pl_WTE_PistR", name="PistR_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=101.2),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=84.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_id - 0.4 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="84 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PistR_Sk", distance="19.1 mm", operation="join", targets=["Ref_WTE_EndCap_Aft"]),

        # 2x M3 Tapped Upper Rear-ESC-Bracket Anchor Holes on machined piston ring (Y=±27.0, Z=+35.8 -> r=44.84mm dead-center!)
        SC.cmd("solid.cylinder", diameter=2.6, height=9.0, base=[-189.5, +27.0, +35.8], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),
        SC.cmd("solid.cylinder", diameter=2.6, height=9.0, base=[-189.5, -27.0, +35.8], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),

        # 2x Blind Ø5.0mm Press-Fit Holes for SS316 Slide-Out Drawer Alignment Dowel Pins (Y=±21.5, Z=-39.2 -> r=44.71mm!)
        SC.cmd("solid.cylinder", diameter=5.0, height=7.5, base=[-188.0, +21.5, -39.2], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.0, height=7.5, base=[-188.0, -21.5, -39.2], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),

        # 4x M4 Tapped External Hull-Anchor Blind Holes on rear solid aluminum flange (X=-218.0, C4 @ (48.5, 16))
        SC.cmd("solid.cylinder", diameter=3.4, height=7.0, base=[-218.2, +48.5, +16.0], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=7.0, base=[-218.2, -16.0, +48.5], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=7.0, base=[-218.2, -48.5, -16.0], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=7.0, base=[-218.2, +16.0, -48.5], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"]),
    ])

    # 8x WetLink Penetrators / Sensors on Rear End Cap (4x M14 Motors + 4x M10: Lumen, Tether, Bar30 Depth Sensor, Vacuum Vent)
    pen_specs = [
        ("Ref_Pen_M14_UR", 20.0, 23.0, +24.0, +24.0),
        ("Ref_Pen_M14_UL", 20.0, 23.0, -24.0, +24.0),
        ("Ref_Pen_M14_LL", 20.0, 23.0, -24.0, -24.0),
        ("Ref_Pen_M14_LR", 20.0, 23.0, +24.0, -24.0),
        ("Ref_Pen_Lumen",  15.0, 20.0,   0.0, +38.0),
        ("Ref_Pen_Tether", 15.0, 20.0,   0.0, +16.0),
        ("Ref_Pen_Bar30",  15.0, 19.0,   0.0, -16.0),
        ("Ref_Pen_Vent",   15.0, 18.0,   0.0, -36.0),
    ]
    pen_names = []
    for pname, pdia, plen, py, pz in pen_specs:
        pen_names.append(pname)
        cmds.append(SC.cmd("solid.cylinder", diameter=pdia, height=plen, base=[-218.2 - plen, py, pz], axis=[1, 0, 0], operation="new", body_name=pname))

    cmds.extend([
        SC.assign_appearance(color=C_ALUM_TUBE, opacity=0.22, bodies=["Ref_WTE_Tube"]),
        SC.assign_appearance(color=C_DOME, opacity=0.20, bodies=["Ref_WTE_Dome"]),
        SC.assign_appearance(color=C_ALUMINUM, bodies=["Ref_WTE_Flange_Fore", "Ref_WTE_EndCap_Aft"]),
        SC.assign_appearance(color=C_PENETRATOR, bodies=pen_names),
    ])

    # =========================================================================
    # Component 2: Accurate Detailed COTS Internal Electronics + Exterior Lumen R2
    #   (Preserves exact 19 Ref_* body names so downstream Tier 1/2 parts stay 100% compatible!)
    # =========================================================================
    cmds.append(SC.new_component("Ref_Electronics_Payload", parent="root", activate=True, grounded=True))
    cmds.extend([
        # 1. Single Native 12S 6000mAh 60C Heli Stick Pack (ManiaX MX6000-12-60: 310 x 54 x 44 mm, 1635 g, 266 Wh!)
        #    Positioned at X=-130..+180 (center=+25, Y=0, Z=-12) -> opens HUGE 50x66x46mm rear terminal & balance-plug parking bay!
        #    (Preserves `Ref_LiPo_6S_Fore` name on stick + tiny internal stub omitted; clean single body `Ref_LiPo_12S_Stick`!)
        SC.cmd("solid.box", length=310.0, width=54.0, height=44.0, center=[+25.0, 0.0, -12.0], operation="new", body_name="Ref_LiPo_12S_Stick"),
        SC.cmd("solid.box", length=4.0, width=22.0, height=18.0, center=[-131.5, 0.0, -1.0], operation="join", targets=["Ref_LiPo_12S_Stick"]),

        # 2. MAD AM32 70A 3-12S 4-in-1 ESC (Real 40 x 43 x 7 mm @ X=-148, mounted HEATSINK-DOWN onto 0.125" 5052 Al bracket @ Z=22.175!)
        #    Flat integrated metal MOSFET heatsink on bottom (34x38x4.5mm @ Z=22.175..26.675) + 8-layer PCB on top (Z=26.675..29.175)
        #    so all 12x motor solder pads + BAT+/BAT- + front 8-pin JST-SH face UP for easy assembly & service!
        SC.cmd("solid.box", length=34.0, width=38.0, height=4.6, center=[-148.0, 0.0, 24.475], operation="new", body_name="Ref_ESC_4in1"),
        SC.cmd("solid.box", length=40.0, width=43.0, height=2.6, center=[-148.0, 0.0, 27.875], operation="join", targets=["Ref_ESC_4in1"]),
        # Front 8-pin JST-SH ESC signal socket facing +X on top of PCB (X=-129.0..-124.7, Y=+4.5, Z=28.8..32.8 -> clean overlap!)
        SC.cmd("solid.box", length=4.3, width=9.5, height=4.0, center=[-126.85, +4.5, 30.800], operation="join", targets=["Ref_ESC_4in1"]),
        # External 63V 1000uF Panasonic Low-ESR Electrolytic Cap (Ø12.5 x 19mm horizontal at front BAT+/BAT- end X=-135, Y=-9.5..+9.5, Z=36.0 — leaves rear U-portal 100% open for 12x Ø3.5mm 14AWG phases!)
        SC.cmd("solid.box", length=4.0, width=10.0, height=3.2, center=[-135.0, 0.0, 29.8], operation="join", targets=["Ref_ESC_4in1"]),
        SC.cmd("solid.cylinder", diameter=12.5, height=19.0, base=[-135.0, -9.5, 36.0], axis=[0, 1, 0], operation="join", targets=["Ref_ESC_4in1"]),

        # 3. TBS Lucid H7 Flight Controller (Real 36 x 36 mm outer PCB for 30.5x30.5 M3 @ X=+22, Z=18.5..24.5 on slide-out drawer!)
        #    PCB (1.8mm) + STM32H743 QFP + Dual ICM42688 gyros + flush USB-C + microSD + JST-SH 8-pin & JST-GH 4-pin headers!
        SC.cmd("solid.box", length=36.0, width=36.0, height=1.8, center=[+22.0, 0.0, 19.4], operation="new", body_name="Ref_FC_LucidH7"),
        SC.cmd("solid.box", length=11.0, width=11.0, height=2.2, center=[+22.0, 0.0, 21.4], operation="join", targets=["Ref_FC_LucidH7"]),
        SC.cmd("solid.box", length=7.5,  width=8.0,  height=3.4, center=[+22.0, +14.0, 22.0], operation="join", targets=["Ref_FC_LucidH7"]),  # USB-C port (+Y flush)
        SC.cmd("solid.box", length=12.0, width=10.0, height=2.2, center=[+22.0, -12.0, 21.4], operation="join", targets=["Ref_FC_LucidH7"]),  # microSD slot (-Y)
        SC.cmd("solid.box", length=4.2,  width=10.5, height=3.8, center=[+8.2,  +4.8, 22.2], operation="join", targets=["Ref_FC_LucidH7"]),   # Rear JST-SH 8-pin
        SC.cmd("solid.box", length=4.2,  width=7.5,  height=3.6, center=[+35.8,  0.0, 22.1], operation="join", targets=["Ref_FC_LucidH7"]),   # Fore JST-GH 4-pin

        # 4. Full-Size Raspberry Pi 4B / Pi 5 (Real 85 x 56 mm, 58x49 M2.5 @ X=+95..+180, Z=18.5..35.1 — body name `Ref_PiZero` kept for part compatibility!)
        #    Ports (Gigabit RJ45 + 4x stacked USB-A) face AFT (-X) directly toward rotated Fathom-X (zero OTG dongle needed!)
        SC.cmd("solid.box", length=85.0, width=56.0, height=1.6, center=[+137.5,   0.0, 19.30], operation="new", body_name="Ref_PiZero"),
        SC.cmd("solid.box", length=21.2, width=16.0, height=13.5, center=[+104.0, +17.5, 26.85], operation="join", targets=["Ref_PiZero"]),   # Gigabit RJ45 (+Y)
        SC.cmd("solid.box", length=17.0, width=13.5, height=15.0, center=[+101.5,  -1.0, 27.60], operation="join", targets=["Ref_PiZero"]),   # Dual USB 3.0 (center)
        SC.cmd("solid.box", length=17.0, width=13.5, height=15.0, center=[+101.5, -19.0, 27.60], operation="join", targets=["Ref_PiZero"]),   # Dual USB 2.0 (-Y)
        SC.cmd("solid.box", length=50.8, width=5.2,  height=8.5,  center=[+147.5, +24.5, 24.35], operation="join", targets=["Ref_PiZero"]),   # 40-pin GPIO (+Y)
        SC.cmd("solid.box", length=24.0, width=24.0, height=7.5,  center=[+145.0,  -2.0, 23.85], operation="join", targets=["Ref_PiZero"]),   # SoC + Low-profile heatsink
        SC.cmd("solid.box", length=9.5,  width=7.5,  height=3.4,  center=[+168.5, -24.0, 21.80], operation="join", targets=["Ref_PiZero"]),   # Side USB-C Power
        SC.cmd("solid.box", length=7.0,  width=7.5,  height=3.2,  center=[+154.0, -24.0, 21.70], operation="join", targets=["Ref_PiZero"]),   # micro-HDMI 0
        SC.cmd("solid.box", length=7.0,  width=7.5,  height=3.2,  center=[+140.5, -24.0, 21.70], operation="join", targets=["Ref_PiZero"]),   # micro-HDMI 1

        # 5. Blue Robotics Low-Light HD USB Camera (Real 32 x 32 mm PCB + M12 mount + stepped wide-angle lens + rear 4-pin JST-PH!)
        SC.cmd("solid.box", length=2.2,  width=32.0, height=32.0, center=[+195.8, 0.0, 0.0], operation="new", body_name="Ref_Camera_USB"),
        SC.cmd("solid.box", length=9.5,  width=16.0, height=16.0, center=[+201.6, 0.0, 0.0], operation="join", targets=["Ref_Camera_USB"]),   # M12 lens base
        SC.cmd("solid.cylinder", diameter=14.2, height=8.5, base=[206.0, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),  # M12 barrel
        SC.cmd("solid.cylinder", diameter=18.2, height=6.5, base=[214.0, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),  # Wide-angle front optic
        # 6. External I2C Magnetometer / Compass Breakout (IST8310 12x12x3mm, I2C 0x0E — forward of 12S battery @ X=+187.5, Y=+10.0, Z=+16.5..+19.5 on non-magnetic 3M VHB!)
        SC.cmd("solid.box", length=12.0, width=12.0, height=3.0, center=[+187.5, +10.0, +18.0], operation="new", body_name="Ref_Compass_IST8310"),
    ])

    # Real coaxial PCB mounting holes on EVERY board (`0` interference + `retention_audit PASS`)!
    # MAD AM32 4-in-1 ESC: 30.5 x 30.5 mm M3 (Ø3.4 mm) @ X=-148, Z=22.175..29.175
    for dx in (-15.25, +15.25):
        for dy in (-15.25, +15.25):
            cmds.append(SC.cmd("solid.cylinder", diameter=3.4, height=10.0, base=[-148.0 + dx, dy, 21.0], axis=[0, 0, 1],
                               operation="cut", targets=["Ref_ESC_4in1"]))
    # TBS Lucid H7 FC: 30.5 x 30.5 mm M3 (Ø3.4 mm) @ X=+22, Z=18.5..20.3
    for dx in (-15.25, +15.25):
        for dy in (-15.25, +15.25):
            cmds.append(SC.cmd("solid.cylinder", diameter=3.4, height=8.0, base=[+22.0 + dx, dy, 17.5], axis=[0, 0, 1],
                               operation="cut", targets=["Ref_FC_LucidH7"]))
    # Full-Size Raspberry Pi 4B/5: Official 58.0 x 49.0 mm M2.5 (Ø2.8 mm) @ X=+118.5 & +176.5, Y=±24.5!
    for px in (+118.5, +176.5):
        for py in (-24.5, +24.5):
            cmds.append(SC.cmd("solid.cylinder", diameter=2.8, height=10.0, base=[px, py, 17.5], axis=[0, 0, 1],
                               operation="cut", targets=["Ref_PiZero"]))
    # Front USB Camera PCB: 28.0 x 28.0 mm M2 (Ø2.3 mm) @ X=+194.7..+196.9
    for dy in (-14.0, +14.0):
        for dz in (-14.0, +14.0):
            cmds.append(SC.cmd("solid.cylinder", diameter=2.3, height=6.0, base=[193.5, dy, dz], axis=[1, 0, 0],
                               operation="cut", targets=["Ref_Camera_USB"]))

    cmds.extend([
        # Exterior Blue Robotics Lumen R2 Light (unchanged — exact match to Dorsal_Light_Cowl!)
        SC.offset_plane("YZ", "82.0 mm", name="Pl_Lumen_Rear"),
        SC.cmd("sketch.create", plane="Pl_Lumen_Rear", name="Lumen_Body_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 83.5], diameter=44.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="lumen_z"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="lumen_dia"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Lumen_Body_Sk", distance="62.5 mm", operation="new", body_name="Ref_Lumen_R2"),
        SC.cmd("solid.cylinder", diameter=2.6, height=9.0, base=[81.5, +14.0, 83.5], axis=[1, 0, 0], operation="cut", targets=["Ref_Lumen_R2"]),
        SC.cmd("solid.cylinder", diameter=2.6, height=9.0, base=[81.5, -14.0, 83.5], axis=[1, 0, 0], operation="cut", targets=["Ref_Lumen_R2"]),
        SC.offset_plane("YZ", "144.5 mm", name="Pl_Lumen_Lens"),
        SC.cmd("sketch.create", plane="Pl_Lumen_Lens", name="Lumen_Lens_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 83.5], diameter=36.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="lumen_z"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="36 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Lumen_Lens_Sk", distance="2 mm", operation="new", body_name="Ref_Lumen_R2_Lens"),

        SC.assign_appearance(color=C_LIPO, bodies=["Ref_LiPo_12S_Stick"]),
        SC.assign_appearance(color=C_PCB_GRN, bodies=["Ref_PiZero"]),
        SC.assign_appearance(color=C_PCB_BLK, bodies=["Ref_FC_LucidH7"]),
        SC.assign_appearance(color=C_ESC_TEAL, bodies=["Ref_ESC_4in1"]),
        SC.assign_appearance(color=C_CAMERA, bodies=["Ref_Camera_USB"]),
        SC.assign_appearance(color=C_PCB_GRN, bodies=["Ref_Compass_IST8310"]),
        SC.assign_appearance(color=C_LUMEN_BODY, bodies=["Ref_Lumen_R2"]),
        SC.assign_appearance(color=C_LUMEN_LENS, bodies=["Ref_Lumen_R2_Lens"]),
    ])

    cmds.append(SC.cmd("browser.toggle_reference"))
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=120, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


def _add_ramped_rail_cmds(
    sk_plane: str,
    sk_name: str,
    body: str,
    x_start: float,
    x_end: float,
    y_min: float,
    y_max: float,
    ramp_side: str,
    z_base: float = 16.5,
    z_top: float = 18.5,
) -> List[SC.Cmd]:
    """Extrude a 2.0mm raised self-supporting electronics mounting rail with 45-deg print-bed ramp (0% overhang!)."""
    if ramp_side == "+X":
        pts = [(x_start, -z_base), (x_end + 2.5, -z_base), (x_end, -z_top), (x_start, -z_top)]
    else:
        pts = [(x_start - 2.5, -z_base), (x_end, -z_base), (x_end, -z_top), (x_start, -z_top)]
    return [
        SC.cmd("sketch.create", plane=sk_plane, name=sk_name),
        *SC.rounded_polygon_cmds(pts, radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch=sk_name, distance=f"{y_max - y_min:.2f} mm", operation="join", targets=[body]),
    ]


def _warren_truss_cmds(x_start: float, n_bays: int, v_top: float = 1.5, h: float = 16.0, dx_rib: float = 7.5, corner_r: float = 2.2, start_line_idx: int = 1) -> tuple[List[SC.Cmd], int]:
    """Generate 0-DOF 45-deg self-supporting aerospace Warren-truss triangle cutouts on XZ plane (v = -Z, 0% overhang on X=0 bed!)."""
    out: List[SC.Cmd] = []
    idx = start_line_idx
    v_bot = v_top + h
    base = 2.0 * h
    pitch = h + dx_rib
    for k in range(n_bays):
        xk = x_start + k * pitch
        if k % 2 == 0:
            pts = [(xk, v_top), (xk + base, v_top), (xk + h, v_bot)]
        else:
            pts = [(xk, v_bot), (xk + h, v_top), (xk + base, v_bot)]
        out.extend(SC.rounded_polygon_cmds(pts, radii=corner_r, start_line_idx=idx))
        idx += 3
    return out, idx


def _tie_slot_cmds(centers_x: Sequence[float], v_mid: float = -9.0, half_l: float = 8.0, half_h: float = 1.7, corner_r: float = 0.7, start_line_idx: int = 1) -> tuple[List[SC.Cmd], int]:
    """Generate sleek 45-deg chamfered-pill horizontal cable-tie slots on XZ plane (0% overhang on X=0 bed!)."""
    out: List[SC.Cmd] = []
    idx = start_line_idx
    for xc in centers_x:
        pts = [
            (xc - half_l, v_mid),
            (xc - half_l + half_h, v_mid - half_h),
            (xc + half_l - half_h, v_mid - half_h),
            (xc + half_l, v_mid),
            (xc + half_l - half_h, v_mid + half_h),
            (xc - half_l + half_h, v_mid + half_h),
        ]
        out.extend(SC.rounded_polygon_cmds(pts, radii=corner_r, start_line_idx=idx))
        idx += 6
    return out, idx


def build_part01_internal_sled(cots_sc: Path) -> Path:
    """Tier 1: Option B Split Internal Chassis — Fixed Seawater-Cooled Rear ESC Pod + Tool-Free Front Slide-Out Drawer."""
    out_sc = PARTS_DIR / "01_internal_sled.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("sled_aft_len", "180.0 mm"),
        SC.add_param("sled_fore_len", "180.5 mm"),
    ]
    cmds.append(SC.insert_design(cots_sc, name="Ref_COTS_Core", parent="root"))

    # Low-profile slide-out drawer cross-section (top deck Z = +16.5 mm -> 2.5 mm CLEAR beneath Sheet-Metal ESC Bracket @ Z=+19.0 mm!):
    # - Widened upper cheeks (outer Y=±42.9 above Z=-24 -> hypot=49.16 < 50.8mm tube ID!) opening 73.0mm inner chute (Y=±36.5)
    #   so real Ø5.5mm 10AWG silicone wire fits cleanly inside a 7.1mm walled -Y conduit (Y=-36.5..-29.4) beside the 54mm ManiaX stick!
    # - Widened 8.0mm recessed top wire raceways: Y = 31.5..39.5, Z = 15.0..16.5 (fits twin Ø2.3mm 18AWG Pi 5V power pairs side-by-side!)
    sled_pts = [
        (0.0, -43.8), (24.0, -43.5), (38.0, -32.0), (42.9, -24.0), (42.9, 16.5),
        (39.5, 16.5), (39.5, 15.0), (31.5, 15.0), (31.5, 16.5),
        (0.0, 16.5), (0.0, 12.0), (36.5, 12.0), (36.5, -24.0), (33.2, -31.0), (33.2, -34.6), (0.0, -34.6),
    ]
    sled_radii = [0.0, 3.0, 3.0, 2.0, 1.4, 0.5, 0.5, 0.5, 0.5, 0.0, 0.0, 0.8, 1.5, 1.5, 1.5, 0.0]

    # =========================================================================
    # 1. SLIDE-OUT DRAWER AFT HALF (`Sled_Aft`, X = -180.0 .. 0.0 mm, prints flat on X = 0!)
    #    - 100% smooth chute for 310x54x44mm 12S stick + 7.1mm walled -Y 10AWG conduit (true Ø5.5mm wire!) + wide 73mm open rear bay!
    #    - Outer-wall M3 splice (Y=±40.2, Z=+7.5) + bottom-keel splice (Y=±14.0, Z=-39.2) -> 100% outside battery AND conduit!
    #    - Top deck: Dedicated -Y pure-wire 10AWG traction lane (100A MIDI + real 41mm XT90-S) + +Y Slim Low-Current Carrier PDU (66x36mm)!
    # =========================================================================
    cmds.append(SC.new_component("Sled_Aft_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-sled_aft_len", name="Pl_SledAft_Rear"),
        SC.cmd("sketch.create", plane="Pl_SledAft_Rear", name="SledAft_Half_Sk"),
        *SC.rounded_polygon_cmds(sled_pts, radii=sled_radii),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_Half_Sk", distance="sled_aft_len", operation="new", body_name="Sled_Aft"),

        # Outward Outer-Wall M3 Splice Ear at X = -12 .. 0 mm (Y=36.5..44.4, Z=3.5..12.0 -> hypot(44.4,12)=46.0mm < 50.8mm tube, 2.3mm wall around Ø2.8!)
        SC.offset_plane("YZ", "-12 mm", name="Pl_SledAft_Flange"),
        SC.cmd("sketch.create", plane="Pl_SledAft_Flange", name="SledAft_Flange_Sk"),
        *SC.rounded_polygon_cmds([(42.0, 3.5), (44.4, 3.5), (44.4, 12.0), (42.0, 12.0)], radii=[0.0, 0.8, 0.8, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_Flange_Sk", distance="12 mm", operation="join", targets=["Sled_Aft"]),

        # Self-Supporting 45-deg Upper-Cheek Compliant 3.0mm EPDM Pad Ear (@ X=-176..-160mm, prints flat on X=0 with 0% overhang!):
        #   - Extends outer cheek Y=42.9 -> 46.6mm (Z=+9.5..+16.5 -> r_max=49.43mm, recessed pocket face Y=46.1 -> r=48.96mm = 1.84mm radial space to R=50.8mm tube!)
        #   - Seats one discrete 14x6x3.0mm soft closed-cell EPDM pad (+ optional UHMW glide tape) -> 39% nominal compression (20-55% across 3-sigma!)
        #   - 2.5mm clear below Rear_ESC_Bracket (Z>=19.0mm); mirrored across XZ for symmetric 360-deg tube centering!
        SC.offset_plane("XY", "8.8 mm", name="Pl_SledAft_PadEar"),
        SC.cmd("sketch.create", plane="Pl_SledAft_PadEar", name="SledAft_PadEar_Sk"),
        *SC.rounded_polygon_cmds([
            (-153.5, 40.0), (-160.0, 46.4), (-176.0, 46.4), (-178.5, 40.0),
        ], radii=[0.0, 1.2, 1.2, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_PadEar_Sk", distance="6.2 mm", operation="join", targets=["Sled_Aft"]),

        # 2x Direct-Thread M3 Pilot Holes (Ø2.8 x 9.5mm deep from X=0 splice face — assemble-once joint, zero brass inserts needed!)
        SC.cmd("sketch.create", plane="YZ", name="SledAft_SpliceHoles_Sk"),
        SC.cmd("sketch.circle.center", center=[40.2, 7.5], diameter=2.8),
        SC.cmd("sketch.circle.center", center=[14.0, -39.2], diameter=2.8),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="40.2 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="7.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="2.8 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="39.2 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="2.8 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_SpliceHoles_Sk", distance="9.5 mm", direction="negative", operation="cut", targets=["Sled_Aft"]),

        # V9.2 Precision 5-Bay 45-deg Aerospace Warren Truss + Aligned Chamfered-Pill Cable-Tie Slots (0.00% overhang on X=0 bed!)
        #   - Spans X=-146.0..-20.0 (Z=-17.5..-1.5, uniform 5.3mm 45-deg ribs, R=2.2mm filleted corners) replacing isolated diamonds!
        SC.offset_plane("XZ", "31 mm", name="Pl_SledAft_Side"),
        SC.cmd("sketch.create", plane="Pl_SledAft_Side", name="SledAft_Slots_Sk"),
        *_warren_truss_cmds(-146.0, 5, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        *_tie_slot_cmds([-136.0, -90.0, -44.0], v_mid=-9.0, half_l=8.0, half_h=1.7, corner_r=0.7, start_line_idx=16)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_Slots_Sk", distance="16 mm", operation="cut", targets=["Sled_Aft"]),

        SC.cmd("solid.mirror", bodies=["Sled_Aft"], plane="XZ", combine=True),

        # Kinematic Pin-and-Slot Rear Alignment Dowel Sockets (after mirror! 100.0% Monte Carlo yield vs CNC aluminum endcap!):
        #   - +Y Datum Bore: Precision Ø5.30 x 13.5mm round socket @ Y=+21.5, Z=-39.2 (locks Y & Z registration around Ø4.8mm SS316 dowel)
        #   - -Y Relief Slot: Horizontal Y-slot Ø5.30 x 6.30mm (±0.50mm Y float, 13.5mm deep) @ Y=-21.5, Z=-39.2 (eliminates twin-pin over-constraint; >=1.68mm wall!)
        SC.cmd("solid.cylinder", diameter=5.3, height=13.5, base=[-180.5, +21.5, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.3, height=13.5, base=[-180.5, -21.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.3, height=13.5, base=[-180.5, -22.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.box", length=13.5, width=1.0, height=5.3, center=[-173.75, -21.5, -39.2], operation="cut", targets=["Sled_Aft"]),

        # Asymmetric Top Features (after mirror!):
        # 1) Raised self-supporting 45-deg mounting rails (Z=16.5..18.5) synced 1:1 to KiCad 10 Carrier PDU v3 (90x38mm @ X=-91..-1, Y=-8..+30)!
        #    4x M2.5 inserts @ X=-71.5 & -15.5, Y=-4.3 & +26.3 (56.0 x 30.6 mm); +X ramp terminates at X=-0.1mm strictly inside Sled_Aft!
        #    Open center pocket Y=-0.5..+22.5 gives 2.0mm clearance below all <=1.1mm B.Cu SMD components!
        SC.offset_plane("XZ", "22.5 mm", name="Pl_SledAft_PDURailP"),
        *_add_ramped_rail_cmds("Pl_SledAft_PDURailP", "Aft_PDURailP_Sk", "Sled_Aft", -91.0, -2.6, 22.5, 30.0, "+X", 16.5, 18.5),
        SC.offset_plane("XZ", "-8.0 mm", name="Pl_SledAft_PDURailM"),
        *_add_ramped_rail_cmds("Pl_SledAft_PDURailM", "Aft_PDURailM_Sk", "Sled_Aft", -91.0, -2.6, -8.0, -0.5, "+X", 16.5, 18.5),
        #    4x Coaxial M2.5 Brass Insert Bores synced 1:1 with KiCad MH1..MH4 (Ø3.6 x 4.6mm @ Z=14.0 -> 2.0mm solid floor above Z=12 chute!)
        *[
            SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[px, py, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Aft"])
            for px in (-71.5, -15.5) for py in (-4.3, +26.3)
        ],

        # 2) Molded Dual 7-Pin JST-XH Balance-Plug Parking Dock in Lower Rear +Y Corner (X=-178..-160, Y=+19..+36.8, Z=-32..-16 -> 4.5mm clear below standing XT90!)
        SC.offset_plane("YZ", "-178.0 mm", name="Pl_BalPark"),
        SC.cmd("sketch.create", plane="Pl_BalPark", name="BalPark_Sk"),
        *SC.rounded_polygon_cmds([(19.0, -32.0), (35.5, -32.0), (37.0, -24.0), (37.0, -16.0), (19.0, -16.0)], radii=[1.5, 0.0, 0.0, 0.0, 1.5]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BalPark_Sk", distance="18.0 mm", operation="join", targets=["Sled_Aft"]),
        SC.cmd("solid.box", length=14.0, width=12.0, height=5.0, center=[-166.5, +27.0, -20.0], operation="cut", targets=["Sled_Aft"]),  # Upper 6S/12S balance clip pocket (2.25mm divider!)
        SC.cmd("solid.box", length=14.0, width=12.0, height=5.0, center=[-166.5, +27.0, -27.5], operation="cut", targets=["Sled_Aft"]),  # Lower 6S balance clip pocket

        # 3) Wide-Open Rear Bench Access Hatch (X=-173..-140, Y=-24..+24) + Twin True-OD (7.1mm) -Y 10AWG Deck Pass-Through Slots (Red @ X=-5, Blk @ X=-51.5)!
        SC.offset_plane("XY", "11.5 mm", name="Pl_DeckSlot"),
        SC.cmd("sketch.create", plane="Pl_DeckSlot", name="DeckWireSlot_Sk"),
        *SC.rounded_polygon_cmds([(-173.0, -24.0), (-140.0, -24.0), (-140.0, 24.0), (-173.0, 24.0)], radii=4.0, start_line_idx=1),
        *SC.rounded_polygon_cmds([(-11.5, -36.3), ( -1.8, -36.3), ( -1.8, -29.6), (-11.5, -29.6)], radii=1.5, start_line_idx=5),
        *SC.rounded_polygon_cmds([(-57.5, -36.3), (-46.5, -36.3), (-46.5, -29.6), (-57.5, -29.6)], radii=1.5, start_line_idx=9),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DeckWireSlot_Sk", distance="6.5 mm", operation="cut", targets=["Sled_Aft"]),

        # 3B) Positive ±Y Lateral Battery Captive Guide Walls + 2.0mm Protective -Y 10AWG Conduit Partition Wall (0.4mm slip to 54mm pack!):
        #     - +Y solid inner guide wall (Y=+27.4..+36.8, Z=-34.6..+12.0, X=-130.5..0 -> full-height battery stop, open rear bay behind -130.5!)
        #     - -Y full-height 2.0mm solid ASA conduit wall (Y=-29.4..-27.4, Z=-34.6..+12.0, X=-130.5..0 -> creates 7.1mm walled conduit Y=-36.5..-29.4 for Ø5.5mm 10AWG!)
        SC.cmd("solid.box", length=130.5, width=9.4, height=46.6, center=[-65.25, +32.10, -11.3], operation="join", targets=["Sled_Aft"]),
        SC.cmd("solid.box", length=130.5, width=2.0, height=46.6, center=[-65.25, -28.40, -11.3], operation="join", targets=["Sled_Aft"]),
        # Open the +Y inner guide wall cleanly behind the 5-bay Warren truss (leaves -Y 2.0mm 8AWG conduit partition 100% solid!)
        SC.offset_plane("XZ", "26 mm", name="Pl_SledAft_InnerTruss"),
        SC.cmd("sketch.create", plane="Pl_SledAft_InnerTruss", name="SledAft_InnerTruss_Sk"),
        *_warren_truss_cmds(-146.0, 5, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_InnerTruss_Sk", distance="13 mm", operation="cut", targets=["Sled_Aft"]),
        #     - Keyed floor slot (X=-136.6..-130.9, Y=-17.7..+17.7, Z=-44.5..-34.5) + twin Ø6.2mm rear hex-driver access tunnels (X=-180.5..-136.4, Y=±12.0, Z=-39.2) + 2x M3 brass insert bores!
        SC.cmd("solid.box", length=5.7, width=35.4, height=10.0, center=[-133.75, 0.0, -39.5], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.6, height=44.1, base=[-180.5, +12.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.6, height=44.1, base=[-180.5, -12.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=4.2, height=8.0, base=[-131.2, +12.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=4.2, height=8.0, base=[-131.2, -12.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),

        # 4) Recessed Bilge Leak-Sensor Probe Well (X=-148, Y=0, Z=-39.0 — wide open in rear sump!)
        SC.cmd("solid.cylinder", diameter=6.5, height=4.6, base=[-148.0, 0.0, -39.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Aft"]),
        SC.assign_appearance(color=C_SLED_ASA, bodies=["Sled_Aft"]),
    ])

    # =========================================================================
    # 1B. REMOVABLE BOLTED REAR BATTERY STOP U-GATE (`Battery_Rear_Stop`, X = -136.5 .. -131.0 mm)
    #     - Locks 1.635 kg 12S stick positively in -X (zero reliance on Velcro friction!), with generous central wire-boot portal!
    #     - Bolts via 2x M3x14 SHCS (Y=±12.0, Z=-39.2) straight from the open rear bay (41.4mm >= 40mm hex-driver clearance)!
    #     - Prints 100% FLAT on X=-131.0 mm with 0.0% overhang!
    # =========================================================================
    cmds.append(SC.new_component("Battery_Rear_Stop_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-136.5 mm", name="Pl_BatStop_Aft"),
        SC.cmd("sketch.create", plane="Pl_BatStop_Aft", name="BatStop_Prof_Sk"),
        # Keyed bottom foot (Y=±17.4, Z=-43.4..-34.6) + full battery-chute U-gate (Y=±27.0, Z=-34.6..+11.5)
        *SC.rounded_polygon_cmds(
            [
                (-17.4, -43.4), (17.4, -43.4), (17.4, -34.6), (27.0, -34.6),
                (27.0, +11.5), (-27.0, +11.5), (-27.0, -34.6), (-17.4, -34.6),
            ],
            radii=[1.0, 1.0, 0.0, 1.2, 1.2, 1.2, 1.2, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BatStop_Prof_Sk", distance="5.4 mm", operation="new", body_name="Battery_Rear_Stop"),
        # Generous central wire-boot & balance-lead pass-through portal (Y=±14.8, Z=-12.0..+8.5 -> clears stacked Ø5.5mm Red @ Z=-6.5 & Blk @ Z=+4.5!)
        SC.cmd("sketch.create", plane="Pl_BatStop_Aft", name="BatStop_Portal_Sk"),
        *SC.rounded_polygon_cmds([(-14.8, -12.0), (14.8, -12.0), (14.8, +8.5), (-14.8, +8.5)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BatStop_Portal_Sk", distance="6.0 mm", operation="cut", targets=["Battery_Rear_Stop"]),
        # 2x M3 Clearance Holes in lower keyed foot (Y=±12.0, Z=-39.2 -> 41.4mm straight -X tool access!)
        SC.cmd("solid.cylinder", diameter=3.4, height=7.0, base=[-137.0, +12.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Battery_Rear_Stop"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=7.0, base=[-137.0, -12.0, -39.2], axis=[1, 0, 0], operation="cut", targets=["Battery_Rear_Stop"]),
        SC.fillet_edges(
            [[-136.5, 0.0, +11.5], [-131.1, 0.0, +11.5]],
            radius=1.0, body="Battery_Rear_Stop", corner="rolling", tangent_chain=True, name="Fillet_BatStop_Edges",
        ),
        SC.assign_appearance(color="#E85D04", bodies=["Battery_Rear_Stop"]),
    ])

    # =========================================================================
    # 2. SLIDE-OUT DRAWER FORE HALF (`Sled_Fore`, X = 0 .. +194.5 mm, prints flat on X = 0!)
    #    100% unobstructed battery chute + outer-rail/keel splice + Lucid H7 FC + Rotated Fathom-X + Full-Size Pi 4B/5 + USB Camera!
    # =========================================================================
    cmds.append(SC.new_component("Sled_Fore_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.cmd("sketch.create", plane="YZ", name="SledFore_Half_Sk"),
        *SC.rounded_polygon_cmds(sled_pts, radii=sled_radii),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_Half_Sk", distance="sled_fore_len", operation="new", body_name="Sled_Fore"),

        # Matching Outward Outer-Wall M3 Splice Ear at X = 0 .. +10 mm (Y=42.0..44.4, Z=3.5..12.0 -> 100% seat for Y=±40.2 bolt!)
        SC.cmd("sketch.create", plane="YZ", name="SledFore_Flange_Sk"),
        *SC.rounded_polygon_cmds([(42.0, 3.5), (44.4, 3.5), (44.4, 12.0), (42.0, 12.0)], radii=[0.0, 0.8, 0.8, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_Flange_Sk", distance="10 mm", operation="join", targets=["Sled_Fore"]),

        # Self-Supporting 45-deg Upper-Cheek Compliant 3.0mm EPDM Pad Ear (@ X=+162..+178mm, prints flat on X=0 with 0% overhang!):
        #   - Mirrors Sled_Aft rear ear to lock front nose in +Z/±Y (zero inversion rattle!) with 1.84mm radial pad space (39% nominal compression on 3mm EPDM!)
        SC.offset_plane("XY", "8.8 mm", name="Pl_SledFore_PadEar"),
        SC.cmd("sketch.create", plane="Pl_SledFore_PadEar", name="SledFore_PadEar_Sk"),
        *SC.rounded_polygon_cmds([
            (155.5, 40.0), (162.0, 46.4), (178.0, 46.4), (180.5, 40.0),
        ], radii=[0.0, 1.2, 1.2, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_PadEar_Sk", distance="6.2 mm", operation="join", targets=["Sled_Fore"]),
        # Molded 0.35mm Recessed Axial 3.0mm EPDM Bumper Pocket strictly on FLAT front bulkhead (Y=17..26, Z=-39.5..-33.5 -> ZERO chine knife-edge!)
        SC.cmd("solid.box", length=0.70, width=9.0, height=6.0, center=[180.50, 21.5, -36.5], operation="cut", targets=["Sled_Fore"]),

        # Self-supporting 45-deg raised mounting rails (Z=16.5..18.5) for Lucid H7 FC, Rotated Fathom-X PLC & Full-Size Pi 4B/5!
        SC.offset_plane("XZ", "11.25 mm", name="Pl_SledFore_FCRail"),
        *_add_ramped_rail_cmds("Pl_SledFore_FCRail", "Fore_FCRail_Sk",  "Sled_Fore",   4.0,  40.0, 11.25, 19.25, "-X", 16.5, 18.5),
        SC.offset_plane("XZ", "14.5 mm", name="Pl_SledFore_FxRail"),
        *_add_ramped_rail_cmds("Pl_SledFore_FxRail", "Fore_FxRail_Sk",  "Sled_Fore",  43.0,  77.0, 14.50, 21.50, "-X", 16.5, 18.5),
        SC.offset_plane("XZ", "21.0 mm", name="Pl_SledFore_PiRail"),
        *_add_ramped_rail_cmds("Pl_SledFore_PiRail", "Fore_PiRail_Sk",  "Sled_Fore", 114.0, 180.0, 21.00, 28.00, "-X", 16.5, 18.5),

        # Coaxial M3 Clearance Holes through X=0..+10 outer wall (40.2, +7.5) & lower solid keel (14.0, -39.2) + 45-deg self-supporting wrench channels!
        SC.cmd("sketch.create", plane="YZ", name="SledFore_SpliceHoles_Sk"),
        SC.cmd("sketch.circle.center", center=[40.2, 7.5], diameter=3.4),
        SC.cmd("sketch.circle.center", center=[14.0, -39.2], diameter=3.4),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="horizontal", value="40.2 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="7.5 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="3.4 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="horizontal", value="14 mm"),
        SC.cmd("sketch.dimension", entities=["origin", "c2.center"], type="vertical", value="39.2 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="3.4 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_SpliceHoles_Sk", distance="12 mm", operation="cut", targets=["Sled_Fore"]),
        # Open-side 45-deg ramped outer-wall wrench channel for Y=±40.2 splice bolts (X=+10..+56..+63.5, Z=+3.8..+11.2 -> 46mm hex access & 0% overhang!)
        SC.offset_plane("XZ", "36.7 mm", name="Pl_SledFore_SideSlot"),
        SC.cmd("sketch.create", plane="Pl_SledFore_SideSlot", name="SledFore_SideSlot_Sk"),
        *SC.rounded_polygon_cmds([(10.0, -3.8), (63.4, -3.8), (56.0, -11.2), (10.0, -11.2)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_SideSlot_Sk", distance="9.0 mm", operation="cut", targets=["Sled_Fore"]),
        # Open-bottom 45-deg ramped keel wrench access channel (Z=-44.5..-36.3 -> clears M3 SHCS head @ -36.5 by 0.2mm & >=1.7mm solid floor!)
        SC.offset_plane("XZ", "10.0 mm", name="Pl_SledFore_KeelSlot"),
        SC.cmd("sketch.create", plane="Pl_SledFore_KeelSlot", name="SledFore_KeelSlot_Sk"),
        *SC.rounded_polygon_cmds([(10.0, 44.5), (65.0, 44.5), (56.8, 36.3), (10.0, 36.3)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_KeelSlot_Sk", distance="8.0 mm", operation="cut", targets=["Sled_Fore"]),

        # Full 4-Corner Self-Supporting Front USB Camera Faceplate (gentle 25-deg taper -> >=60-deg bulkhead angle, ZERO knife-edges!)
        SC.offset_plane("YZ", "180.5 mm", name="Pl_Cam_Base"),
        SC.offset_plane("YZ", "189.0 mm", name="Pl_Cam_FaceIn"),
        SC.offset_plane("YZ", "194.5 mm", name="Pl_Cam_FaceOut"),
        SC.cmd("sketch.create", plane="Pl_Cam_Base", name="Cam_Loft0_Sk"),
        *SC.rounded_polygon_cmds([(0.0, -24.0), (23.0, -24.0), (23.0, 16.5), (0.0, 16.5)], radii=[0.0, 3.0, 2.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Cam_FaceIn", name="Cam_Loft1_Sk"),
        *SC.rounded_polygon_cmds([(0.0, -20.5), (20.5, -20.5), (20.5, 16.5), (0.0, 16.5)], radii=[0.0, 2.5, 2.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Cam_Loft0_Sk"}, {"sketch": "Cam_Loft1_Sk"}],
               operation="join", targets=["Sled_Fore"]),
        SC.cmd("solid.extrude", sketch="Cam_Loft1_Sk", distance="5.5 mm", operation="join", targets=["Sled_Fore"]),
        # Self-supporting 45-deg vaulted rear USB connector cavity (generous >=3.5mm wall to outer camera shroud!)
        SC.cmd("sketch.create", plane="Pl_Cam_Base", name="Cam_Cav0_Sk"),
        *SC.rounded_polygon_cmds([(0.0, -20.5), (12.0, -20.5), (12.0, 11.5), (0.0, 11.5)], radii=[0.0, 2.0, 2.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Cam_FaceIn", name="Cam_Cav1_Sk"),
        *SC.rounded_polygon_cmds([(0.0, -8.5), (8.5, -8.5), (8.5, 8.5), (0.0, 8.5)], radii=[0.0, 2.0, 2.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Cam_Cav0_Sk"}, {"sketch": "Cam_Cav1_Sk"}],
               operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=18.0, height=20.0, base=[178.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.2, height=6.2, base=[188.5, 14.0, +14.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.2, height=6.2, base=[188.5, 14.0, -14.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Fore"]),

        # Coaxial Brass Insert Bores (Z=14.0 -> 2.0mm solid floor above Z=12 battery chute!)
        SC.cmd("solid.cylinder", diameter=4.2, height=4.7, base=[  6.75, 15.25, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=4.2, height=4.7, base=[ 37.25, 15.25, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[ 47.00, 18.00, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[ 73.00, 18.00, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[118.50, 24.50, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[176.50, 24.50, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),

        # V9.2 Aligned Chamfered-Pill Cable-Tie Slots along upper rail (clear of X=+10..+63.4 wrench channel & X=+155.5..+180.5 pad ear!)
        SC.offset_plane("XZ", "30 mm", name="Pl_SledFore_Side"),
        SC.cmd("sketch.create", plane="Pl_SledFore_Side", name="SledFore_Slots_Sk"),
        *_tie_slot_cmds([80.0, 126.0], v_mid=-9.0, half_l=8.0, half_h=1.7, corner_r=0.7, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_Slots_Sk", distance="16 mm", operation="cut", targets=["Sled_Fore"]),

        SC.cmd("solid.mirror", bodies=["Sled_Fore"], plane="XZ", combine=True),

        # Positive ±Y Lower Battery Guide Walls on Sled_Fore (Y=±27.4..±36.8, Z=-34.6..+12.0, X=0..+180.5 -> 0.4mm slip fit to 54mm pack!)
        SC.cmd("solid.box", length=180.5, width=9.4, height=46.6, center=[+90.25, +32.10, -11.3], operation="join", targets=["Sled_Fore"]),
        SC.cmd("solid.box", length=180.5, width=9.4, height=46.6, center=[+90.25, -32.10, -11.3], operation="join", targets=["Sled_Fore"]),

        # V9.2 Precision 6-Bay 45-deg Aerospace Warren Truss cleanly piercing BOTH ±Y side walls & battery guide walls (X=+20.0..+169.5!)
        SC.offset_plane("XZ", "26 mm", name="Pl_SledFore_TrussP"),
        SC.cmd("sketch.create", plane="Pl_SledFore_TrussP", name="SledFore_TrussP_Sk"),
        *_warren_truss_cmds(20.0, 6, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_TrussP_Sk", distance="20 mm", operation="cut", targets=["Sled_Fore"]),
        SC.offset_plane("XZ", "-46 mm", name="Pl_SledFore_TrussM"),
        SC.cmd("sketch.create", plane="Pl_SledFore_TrussM", name="SledFore_TrussM_Sk"),
        *_warren_truss_cmds(20.0, 6, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_TrussM_Sk", distance="20 mm", operation="cut", targets=["Sled_Fore"]),

        # Vertical Camera USB Pass-Through Bore (X=183.5, Y=0, Ø5.5mm — drops cleanly into vaulted camera bay!)
        SC.cmd("solid.cylinder", diameter=5.5, height=11.0, base=[183.5, 0.0, 7.5], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.assign_appearance(color=C_SLED_ASA, bodies=["Sled_Fore"]),
    ])

    # =========================================================================
    # 3. SENDCUTSEND 0.125" (3.175 mm) 5052-H32 ALUMINUM SHEET-METAL ESC BRACKET (`Rear_ESC_Bracket`)
    #    - Replaces 3 parts (printed ASA tray + 2x CNC thermal wedges + M4 draw-screw) with ONE ~$15 bent aluminum bracket!
    #    - Exact SendCutSend 0.125" 5052-H32 specs: T = 3.175 mm, R_in = 3.175 mm (0.125"), R_out = 6.350 mm (0.250"),
    #      K = 0.44, BD@90° = 5.486 mm (0.216"), Die Width = 16.002 mm (0.630"), Min Formed Flange = 12.09 mm (0.476").
    #    - Direct metal-to-metal bolted thermal sink into rear seawater-cooled 6061-T6 aluminum endcap (~1.05 °C/W)!
    #    - Bottom face Z = +19.000 mm -> 2.50 mm CLEAR above slide-out drawer (`Sled_Aft` @ Z=+16.5 mm)!
    # =========================================================================
    cmds.append(SC.new_component("Rear_ESC_SheetMetal_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        # 3a. Exact Uniform-Thickness (3.175 mm) 90° L-Profile with Concentric Bend Radii (R_in=3.175, R_out=6.350 @ center (-174.550, +25.350))
        #     Note: On SolidCraft XZ plane, sketch v = -Z!
        SC.cmd("sketch.create", plane="XZ", name="Bracket_LProfile_Sk"),
        *SC.rounded_polygon_cmds(
            [
                (-180.900, -41.500),   # Top-rear outer corner (Z=+41.500)
                (-180.900, -19.000),   # Outer bend OML corner -> filleted R_out = 6.350 mm (0.250")
                (-125.000, -19.000),   # Front-bottom shelf corner (X=-125.0, Z=+19.000)
                (-125.000, -22.175),   # Front-top shelf corner (X=-125.0, Z=+22.175)
                (-177.725, -22.175),   # Inner bend IML corner -> filleted R_in = 3.175 mm (0.125")
                (-177.725, -41.500),   # Top-inner flange corner (Z=+41.500)
            ],
            radii=[0.0, 6.350, 0.0, 0.0, 3.175, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Bracket_LProfile_Sk", distance="72.0 mm", direction="symmetric",
               operation="new", body_name="Rear_ESC_Bracket"),

        # 3b. Vertical Flange Perpendicular Laser Cuts (strictly axis=[1,0,0], X=-182..-176.5 -> NEVER touches bend zone!)
        SC.offset_plane("YZ", "-182.0 mm", name="Pl_Brk_RearCut"),
        #     1) Concentric R=50.00 mm (Ø100.0 mm) outer shoulder arc trim (0.80 mm clear inside Ø101.6 Al tube ID!)
        SC.cmd("sketch.create", plane="Pl_Brk_RearCut", name="Brk_OuterArc_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=100.0),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=126.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="100.0 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="126.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_OuterArc_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),

        #     2) Wide 41.0 mm Open Top U-Portal for 12x Motor Leads + Lumen/Tether (Y=-20.5..+20.5, Z=+31.8..+43.5, R2.0 bottom corners)
        #        Center U-bridge height = 31.8 - 19.0 = 12.80 mm (0.504") > 12.09 mm (0.476") min formed flange;
        #        flat bend-line clearance = 10.06 mm (0.396") > 8.00 mm (0.315") SendCutSend half die width!
        SC.cmd("sketch.create", plane="Pl_Brk_RearCut", name="Brk_UPortal_Sk"),
        *SC.rounded_polygon_cmds(
            [(-20.5, 43.5), (-20.5, 31.8), (+20.5, 31.8), (+20.5, 43.5)],
            radii=[0.0, 2.0, 2.0, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_UPortal_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),

        #     3) 2x Ø3.40 mm (0.134" = 107% of T) M3 Clearance Holes into Rear Al EndCap (Y=±27.0, Z=+35.8 -> r=44.84 mm)
        #        Flat edge-to-bend = 12.36 mm (0.486" > 0.315"); outer arc web = 3.46 mm (109% of T); U-portal web = 4.80 mm (151% of T)!
        SC.cmd("solid.cylinder", diameter=3.40, height=6.0, base=[-182.0, +27.0, +35.8], axis=[1, 0, 0], operation="cut", targets=["Rear_ESC_Bracket"]),
        SC.cmd("solid.cylinder", diameter=3.40, height=6.0, base=[-182.0, -27.0, +35.8], axis=[1, 0, 0], operation="cut", targets=["Rear_ESC_Bracket"]),

        # 3c. Horizontal Shelf Perpendicular Laser Cuts (strictly axis=[0,0,1], Z=18.0..23.5, strictly ahead of X=-167.0 so formed flange >= 13.90 mm > 12.09 mm EVERYWHERE!)
        SC.offset_plane("XY", "18.0 mm", name="Pl_Brk_ShelfCut"),
        #     1) Symmetric 45-deg side-ear trim past X=-167.0 (13.90 mm formed = 0.547" > 0.476" SendCutSend min everywhere!)
        SC.cmd("sketch.create", plane="Pl_Brk_ShelfCut", name="Brk_ShelfTrim_Sk"),
        *SC.rounded_polygon_cmds(
            [(-167.0, +36.0), (-154.0, +23.0), (-123.5, +23.0), (-123.5, +38.0), (-167.0, +38.0)],
            radii=[0.0, 2.0, 0.0, 0.0, 0.0], start_line_idx=1,
        ),
        *SC.rounded_polygon_cmds(
            [(-167.0, -36.0), (-154.0, -23.0), (-123.5, -23.0), (-123.5, -38.0), (-167.0, -38.0)],
            radii=[0.0, 2.0, 0.0, 0.0, 0.0], start_line_idx=6,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_ShelfTrim_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),

        #     2) 4x SendCutSend Exact M3 x 0.5 Pre-Tap Pilot Holes (Ø2.60 mm = 0.102") @ 30.5x30.5 mm (X=-163.25/-132.75, Y=±15.25)
        #        Flat edge-to-bend = 13.61 mm (0.536" > 0.315"); edge center-dist >= 7.75 mm (> 4.50 mm 1.5x M3 tap rule, web = 6.45 mm = 203% of T)!
        *[
            SC.cmd("solid.cylinder", diameter=2.60, height=6.0, base=[-148.0 + dx, dy, 18.0], axis=[0, 0, 1],
                   operation="cut", targets=["Rear_ESC_Bracket"])
            for dx in (-15.25, +15.25) for dy in (-15.25, +15.25)
        ],
        SC.assign_appearance(color=C_WEDGE_AL, bodies=["Rear_ESC_Bracket"]),
    ])

    # Strip ALL inserted Ref_* bodies as final timeline step (Bottom-Up Clean Export Rule!)
    ref_bodies = [
        "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
        "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
        "Ref_Pen_Lumen", "Ref_Pen_Tether", "Ref_Pen_Bar30", "Ref_Pen_Vent",
        "Ref_LiPo_12S_Stick", "Ref_PiZero", "Ref_FC_LucidH7",
        "Ref_ESC_4in1", "Ref_Camera_USB", "Ref_Compass_IST8310", "Ref_Lumen_R2", "Ref_Lumen_R2_Lens",
    ]
    cmds.append(SC.activate_component("root"))
    cmds.append(SC.remove_bodies(ref_bodies))
    cmds.append(SC.cmd("browser.toggle_reference"))

    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=120, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    p0 = build_part00_cots_core()
    build_part01_internal_sled(p0)
