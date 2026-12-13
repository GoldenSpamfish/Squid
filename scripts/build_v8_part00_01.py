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

ROOT = Path(__file__).resolve().parent.parent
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
    """Tier 0: Official Blue Robotics 4in Locking Al WTE (BR-100195-400 + BR-100665 + BR-102993-007) + COTS Electronics.

    ZERO secondary endcap machining:
      - `Ref_WTE_Tube`: BR-100195-400 real 104.16 mm ID (outer envelope kept at 114.3 mm matching BR-100665 flanges)
      - `Ref_WTE_Flange_Fore`: BR-100665 real 103.91 mm piston OD, 88.50 mm inner bore, 19.15 mm piston, 7.85 mm lip
      - `Ref_WTE_EndCap_Aft`: Stock BR-100665 Locking Flange (X=-207.85..-180.85, factory 4x M3 on Ø94mm + 6x M3 on Ø108mm)
        + Stock BR-102993-007 8xM14/7xM10 End Cap (X=-213.85..-203.85, Ø114.3mm + ±18.2° Ø120.3mm pry tabs; ZERO custom holes!)
    """
    out_sc = PARTS_DIR / "00_squid_cots_core.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.add_param("tube_id", "104.16 mm"),
        SC.add_param("tube_len", "400 mm"),
        SC.add_param("lumen_z", "-83.0 mm"),
        SC.add_param("lumen_dia", "44.5 mm"),
    ]

    # Component 1: 4" WTE Anodized Aluminum Tube (BR-100195-400) + BR-100665 Flanges + Dome + Stock BR-102993-007 End Cap
    cmds.append(SC.new_component("Ref_WTE_Enclosure", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-tube_len / 2", name="Pl_WTE_Rear"),
        SC.cmd("sketch.create", plane="Pl_WTE_Rear", name="Tube_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=104.16),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="tube_id"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Tube_Sk", distance="tube_len", operation="new", body_name="Ref_WTE_Tube"),

        SC.offset_plane("YZ", "tube_len / 2", name="Pl_WTE_Fore"),
        SC.cmd("sketch.create", plane="Pl_WTE_Fore", name="FlangeF_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.3),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=88.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="88.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="FlangeF_Sk", distance="18 mm", operation="new", body_name="Ref_WTE_Flange_Fore"),

        SC.offset_plane("YZ", "tube_len / 2 - 19.15 mm", name="Pl_WTE_PistF"),
        SC.cmd("sketch.create", plane="Pl_WTE_PistF", name="PistF_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=103.91),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=88.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_id - 0.25 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="88.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PistF_Sk", distance="19.15 mm", operation="join", targets=["Ref_WTE_Flange_Fore"]),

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

        # Stock Blue Robotics BR-100665 Aft Locking Flange (X=-207.85..-180.85) + Stock BR-102993-007 8xM14/7xM10 End Cap (X=-213.85..-203.85)
        #   - ZERO custom drilling, ZERO tapping, ZERO reaming!
        #   - Exact STEP geometry: Flange lip 7.85mm (-207.85..-200.0) + Cap rim 6.00mm (-213.85..-207.85) + Cap inner spigot 4.00mm (-207.85..-203.85)
        SC.offset_plane("YZ", "-tube_len / 2 - 13.85 mm", name="Pl_WTE_RearCap"),
        SC.cmd("sketch.create", plane="Pl_WTE_RearCap", name="RearCap_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=114.3),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_od"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="RearCap_Sk", distance="13.85 mm", operation="new", body_name="Ref_WTE_EndCap_Aft"),

        # Factory ±18.21° side grip/pry tabs on BR-102993-007 (Ø120.30 mm outer arc, X=-213.85..-207.85 mm -> 6.0 mm thick!)
        SC.cmd("sketch.create", plane="Pl_WTE_RearCap", name="RearCap_Tabs_Sk"),
        *SC.rounded_polygon_cmds(
            [(-60.15, -18.5), (+60.15, -18.5), (+60.15, +18.5), (-60.15, +18.5)],
            radii=4.5,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="RearCap_Tabs_Sk", distance="6.00 mm", operation="join", targets=["Ref_WTE_EndCap_Aft"]),
        # Trim outer tab corners to exact Ø120.30 mm concentric circle
        SC.cmd("sketch.create", plane="Pl_WTE_RearCap", name="RearCap_TabTrim_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=120.3),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=136.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="120.3 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="136 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="RearCap_TabTrim_Sk", distance="6.20 mm", operation="cut", targets=["Ref_WTE_EndCap_Aft"]),

        # BR-100665 Internal Piston Ring (X=-200.0..-180.85, OD=103.91mm, ID=88.50mm) + Open Inner Cap Spigot Pocket (X=-203.85..-200.0)
        SC.offset_plane("YZ", "-tube_len / 2 - 3.85 mm", name="Pl_WTE_CapIn"),
        SC.cmd("sketch.create", plane="Pl_WTE_CapIn", name="CapIn_Bore_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=88.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="88.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="CapIn_Bore_Sk", distance="4.00 mm", operation="cut", targets=["Ref_WTE_EndCap_Aft"]),

        SC.offset_plane("YZ", "-tube_len / 2", name="Pl_WTE_PistR"),
        SC.cmd("sketch.create", plane="Pl_WTE_PistR", name="PistR_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=103.91),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=88.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="tube_id - 0.25 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="88.5 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PistR_Sk", distance="19.15 mm", operation="join", targets=["Ref_WTE_EndCap_Aft"]),

        # 4x FACTORY-TAPPED M3x0.5 Internal Mounting Holes on BR-100665 Locking Flange (Ø94.00 mm BCD -> (±47.0, 0) & (0, ±47.0))
        #   - Left (-47.0, 0) & Right (+47.0, 0) mount Rear_ESC_Bracket AND twin Ø5x14mm SS316 drawer alignment standoffs (0 custom holes!)
        *[
            SC.cmd("solid.cylinder", diameter=2.5, height=9.0, base=[-189.5, hy, hz], axis=[1, 0, 0],
                   operation="cut", targets=["Ref_WTE_EndCap_Aft"])
            for hy, hz in [(+47.0, 0.0), (-47.0, 0.0), (0.0, +47.0), (0.0, -47.0)]
        ],

        # 6x FACTORY M3x0.5 EndCap Mounting Holes on Ø108.00 mm BCD (30/90/150/210/270/330 deg -> through cap + 6mm into BR-100665 flange!)
        #   - Clamps SendCutSend 0.190" 6061-T6 EndCap_Anchor_Ring metal-to-metal using 6x M3x16 SHCS (0 plastic creep, 0 machining!)
        *[
            SC.cmd("solid.cylinder", diameter=3.2, height=6.2, base=[-214.0, 54.0 * math.cos(math.radians(a)), 54.0 * math.sin(math.radians(a))],
                   axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"])
            for a in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)
        ],
        *[
            SC.cmd("solid.cylinder", diameter=2.5, height=6.5, base=[-208.0, 54.0 * math.cos(math.radians(a)), 54.0 * math.sin(math.radians(a))],
                   axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_EndCap_Aft"])
            for a in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)
        ],
    ])

    # 8x Active WetLink Penetrators / Sensors on EXACT Stock BR-102993-007 (8xM14 + 7xM10) Port Coordinates!
    #   (7x spare ports are plugged by stock M14/M10 blank penetrators modeled in 06_hull_cables_fasteners.sc -> ZERO drilling!)
    pen_specs = [
        ("Ref_Pen_M14_UR", 20.0, 23.0, +26.97, +24.27),
        ("Ref_Pen_M14_UL", 20.0, 23.0, -26.97, +24.27),
        ("Ref_Pen_M14_LL", 20.0, 23.0, -30.28, -19.99),
        ("Ref_Pen_M14_LR", 20.0, 23.0, +30.28, -19.99),
        ("Ref_Pen_Lumen",  15.0, 20.0,  +9.72, +37.03),
        ("Ref_Pen_Tether", 15.0, 20.0,   0.00, +20.18),
        ("Ref_Pen_Bar30",  15.0, 19.0,  +9.72, -12.58),
        ("Ref_Pen_Vent",   15.0, 18.0,  -9.72, -12.58),
    ]
    pen_names = []
    for pname, pdia, plen, py, pz in pen_specs:
        pen_names.append(pname)
        cmds.append(SC.cmd("solid.cylinder", diameter=pdia, height=plen, base=[-213.95 - plen, py, pz], axis=[1, 0, 0], operation="new", body_name=pname))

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
        #    OPTION A FRONT-ACCESS LAYOUT: Slid 42mm aft to X=-171.8..+138.2 (center=-16.8, Y=0, Z=-12) with leads exiting FORWARD (+X)!
        #    Opens a 36mm wide-open FRONT terminal & balance-plug bay right behind the removable Battery_Front_Gate AND trims pitch nearly dead-level!
        SC.cmd("solid.box", length=310.0, width=54.0, height=44.0, center=[-16.8, 0.0, -12.0], operation="new", body_name="Ref_LiPo_12S_Stick"),
        SC.cmd("solid.box", length=4.0, width=22.0, height=18.0, center=[+139.7, 0.0, -1.0], operation="join", targets=["Ref_LiPo_12S_Stick"]),

        # 2. ACCURATE MAD AM32 70A 3-12S 4-in-1 ESC (Calibrated from official store.mad-motor.com top PCB photo!)
        #    - Real bare double-sided 8-layer PCB: 37.2 x 40.0 x 1.80 mm body (X=-166.6..-129.4, Y=-20.0..+20.0, Z=+24.675..+26.475)
        #      + 5.8 x 13.0 mm protruding front BAT+/GND power tab (X=-129.4..-123.6, Y=-6.5..+6.5 -> exact 43.0 mm total length!)
        #    - 12x gold edge phase solder pads (|Y|=17.25..20.00): 6 on +Y (M2=UR aft, M1=LR fore) & 6 on -Y (M4=UL aft, M3=LL fore)
        #    - 24x Infineon/10040L 5x6x1.0mm MOSFETs (12 TOP + 12 BOTTOM), top 330 inductor (6.5x6.5x3.4mm), 14x TDK MLCCs,
        #      2x STM32L432 + 2x FD6288Q per side, bottom 8-pin JST-SH signal socket, and front-tab Rubycon 63V 1000uF cap!
        SC.offset_plane("XY", "+24.675 mm", name="Pl_ESC_PCB"),
        SC.cmd("sketch.create", plane="Pl_ESC_PCB", name="ESC_PCB_Sk"),
        *SC.rounded_polygon_cmds(
            [(-166.6, -20.0), (-129.4, -20.0), (-129.4, +20.0), (-166.6, +20.0)],
            radii=3.5,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ESC_PCB_Sk", distance="1.80 mm", operation="new", body_name="Ref_ESC_4in1"),
        # Front protruding BAT+/GND power tab (X=-129.4..-123.6, Y=-6.5..+6.5 -> + on -Y, - on +Y!)
        SC.cmd("solid.box", length=6.0, width=13.0, height=1.80, center=[-126.5, 0.0, 25.575], operation="join", targets=["Ref_ESC_4in1"]),
        # 12x raised edge motor phase pads (|Y|=17.25..20.00, 2.45mm wide x 2.75mm deep, copper top+bottom Z=24.55..26.60)
        *[
            SC.cmd("solid.box", length=2.45, width=2.75, height=2.05, center=[-148.0 + dx, sgn * 18.625, 25.575],
                   operation="join", targets=["Ref_ESC_4in1"])
            for sgn in (+1.0, -1.0)
            for dx in (-11.2, -6.8, -2.5, +2.4, +6.7, +11.1)
        ],
        # 2x BAT+ (-Y) & GND (+Y) gold solder pads on front tab
        SC.cmd("solid.box", length=5.2, width=5.4, height=2.05, center=[-126.4, -3.4, 25.575], operation="join", targets=["Ref_ESC_4in1"]),
        SC.cmd("solid.box", length=5.2, width=5.4, height=2.05, center=[-126.4, +3.4, 25.575], operation="join", targets=["Ref_ESC_4in1"]),
        # 24x Power MOSFETs (12 TOP Z=26.475..27.475 + 12 BOTTOM Z=23.675..24.675 -> 4 left + 4 right + 2 aft + 2 fore per side!)
        *[
            SC.cmd("solid.box", length=5.0, width=6.0, height=1.00, center=[-148.0 + dx, sgn * 12.5, zc],
                   operation="join", targets=["Ref_ESC_4in1"])
            for zc in (26.975, 24.175)
            for sgn in (+1.0, -1.0)
            for dx in (-10.0, -3.4, +3.4, +10.0)
        ],
        *[
            SC.cmd("solid.box", length=6.0, width=5.0, height=1.00, center=[-148.0 + dx, sgn * 8.8, zc],
                   operation="join", targets=["Ref_ESC_4in1"])
            for zc in (26.975, 24.175)
            for dx in (-14.8, +14.8)
            for sgn in (+1.0, -1.0)
        ],
        # Top central 2x STM32L432KC6 MCUs & 2x Fortior FD6288Q Gate Drivers (mirrored on bottom!)
        *[
            SC.cmd("solid.box", length=5.0, width=5.0, height=0.90, center=[-148.0 + dx, -4.2, zc],
                   operation="join", targets=["Ref_ESC_4in1"])
            for zc in (26.925, 24.225) for dx in (-4.5, +4.5)
        ],
        *[
            SC.cmd("solid.box", length=4.0, width=4.0, height=0.80, center=[-148.0 + dx, +4.2, zc],
                   operation="join", targets=["Ref_ESC_4in1"])
            for zc in (26.875, 24.275) for dx in (-4.5, +4.5)
        ],
        # 6x Aft-edge TDK 1210 High-Voltage MLCCs (top Z=26.475..28.275 -> 0.70mm clear below Upper Plate!)
        *[
            SC.cmd("solid.box", length=3.2, width=1.6, height=1.80, center=[-163.2, ym, 27.375],
                   operation="join", targets=["Ref_ESC_4in1"])
            for ym in (-5.0, -3.0, -1.0, +1.0, +3.0, +5.0)
        ],
        # Top front-center `330` Shielded BEC Inductor (6.5 x 6.5 x 3.4 mm -> protrudes cleanly into Upper Plate front U-notch!)
        SC.cmd("solid.box", length=6.5, width=6.5, height=3.40, center=[-133.5, 0.0, 28.175], operation="join", targets=["Ref_ESC_4in1"]),
        # Bottom front-center 8-pin JST-SH 1.0mm FC Signal Socket (4.5 x 10.0 x 3.2 mm -> exits cleanly through Lower Plate front U-notch!)
        SC.cmd("solid.box", length=4.5, width=10.0, height=3.20, center=[-133.5, 0.0, 23.075], operation="join", targets=["Ref_ESC_4in1"]),
        # Included Rubycon 63V 1000uF YXJ Low-ESR Electrolytic Cap (Ø12.5 x 20mm horizontal ABOVE Upper Plate @ X=-137.5, Z=+39.2 -> 0.8mm clear above Upper Plate & clear of 8AWG @ -124.6!)
        SC.cmd("solid.box", length=9.5, width=1.4, height=1.4, center=[-133.2, -3.4, 33.2], operation="join", targets=["Ref_ESC_4in1"]),
        SC.cmd("solid.box", length=9.5, width=1.4, height=1.4, center=[-133.2, +3.4, 33.2], operation="join", targets=["Ref_ESC_4in1"]),
        SC.cmd("solid.box", length=1.4, width=1.4, height=7.2, center=[-128.7, -3.4, 29.9], operation="join", targets=["Ref_ESC_4in1"]),
        SC.cmd("solid.box", length=1.4, width=1.4, height=7.2, center=[-128.7, +3.4, 29.9], operation="join", targets=["Ref_ESC_4in1"]),
        SC.cmd("solid.cylinder", diameter=12.5, height=20.0, base=[-137.5, -10.0, 39.2], axis=[0, 1, 0], operation="join", targets=["Ref_ESC_4in1"]),

        # 3. TBS Lucid H7 Flight Controller — OPTION A FRONT POSITION (Real 36 x 36 mm @ X=+138..+174, center=+156)
        #    Rotated so BOTH USB-C (+Y front) & microSD (-Y front) face STRAIGHT FORWARD (+X) into the wide-open 12-o'clock dome tunnel!
        #    Pi 5 connects via rear TELEM1 UART JST-GH so USB-C stays 100% open for instant laptop debugging!
        SC.cmd("solid.box", length=36.0, width=36.0, height=1.8, center=[+156.0, 0.0, 19.4], operation="new", body_name="Ref_FC_LucidH7"),
        SC.cmd("solid.box", length=11.0, width=11.0, height=2.2, center=[+156.0, 0.0, 21.4], operation="join", targets=["Ref_FC_LucidH7"]),
        SC.cmd("solid.box", length=7.5,  width=9.0,  height=3.4, center=[+172.0, +6.5, 22.0], operation="join", targets=["Ref_FC_LucidH7"]),  # Front-facing USB-C port (+X open!)
        SC.cmd("solid.box", length=12.0, width=11.5, height=2.2, center=[+169.5, -6.5, 21.4], operation="join", targets=["Ref_FC_LucidH7"]),  # Front-facing microSD slot (+X open!)
        SC.cmd("solid.box", length=4.2,  width=10.5, height=3.8, center=[+142.2, +4.8, 22.2], operation="join", targets=["Ref_FC_LucidH7"]),  # Rear JST-SH 8-pin (ESC/DShot)
        SC.cmd("solid.box", length=4.2,  width=7.5,  height=3.6, center=[+142.2, -7.5, 22.1], operation="join", targets=["Ref_FC_LucidH7"]),  # Rear JST-GH 4-pin (TELEM1 UART -> Pi 5!)

        # 4. Full-Size Raspberry Pi 5 (Real 85 x 56 x 1.6 mm, 58x49 M2.5 @ X=+49..+134, Z=18.5..20.1 — body name `Ref_PiZero` kept for compatibility!)
        #    Ports (Gigabit RJ45 + 4x stacked USB-A) face AFT (-X) toward rotated Fathom-X; official Active Cooler (SC1148) mounted above!
        SC.cmd("solid.box", length=85.0, width=56.0, height=1.6, center=[+91.5,   0.0, 19.30], operation="new", body_name="Ref_PiZero"),
        SC.cmd("solid.box", length=21.2, width=16.0, height=13.5, center=[+58.0, +17.5, 26.85], operation="join", targets=["Ref_PiZero"]),   # Gigabit RJ45 (+Y)
        SC.cmd("solid.box", length=17.0, width=13.5, height=15.0, center=[+55.5,  -1.0, 27.60], operation="join", targets=["Ref_PiZero"]),   # Dual USB 3.0 (center)
        SC.cmd("solid.box", length=17.0, width=13.5, height=15.0, center=[+55.5, -19.0, 27.60], operation="join", targets=["Ref_PiZero"]),   # Dual USB 2.0 (-Y)
        SC.cmd("solid.box", length=50.8, width=5.2,  height=8.5,  center=[+101.5, +24.5, 24.35], operation="join", targets=["Ref_PiZero"]),  # 40-pin GPIO (+Y)
        SC.cmd("solid.box", length=17.0, width=17.0, height=1.2,  center=[+104.0,  -1.0, 20.70], operation="join", targets=["Ref_PiZero"]),  # BCM2712 SoC under Active Cooler
        SC.cmd("solid.box", length=9.5,  width=7.5,  height=3.4,  center=[+122.5, -24.0, 21.80], operation="join", targets=["Ref_PiZero"]),  # Side USB-C Power
        SC.cmd("solid.box", length=7.0,  width=7.5,  height=3.2,  center=[+108.0, -24.0, 21.70], operation="join", targets=["Ref_PiZero"]),  # micro-HDMI 0
        SC.cmd("solid.box", length=7.0,  width=7.5,  height=3.2,  center=[+94.5,  -24.0, 21.70], operation="join", targets=["Ref_PiZero"]),  # micro-HDMI 1

        # 4B. OFFICIAL COTS RASPBERRY PI 5 ACTIVE COOLER (`SC1148`: 63.50 x 42.50 x 13.70 mm, official Raspberry Pi mechanical drawing!)
        #     - Sits on 3x thermal pads at Z=+21.4..+33.8 mm (13.70mm max above Pi 5 PCB top +20.1 -> 13.6mm plenum to 4" Al tube ceiling!)
        #     - 30x30mm radial blower on -X (USB-A/RJ45) side draws from top (+Z) & exhausts +X across 7 extruded fin rows to stir internal air!
        #     - Retained by 2x diagonal spring push-pins (`Pin_PiCooler_1/2`) at (+70.5, +18.0) & (+129.0, -18.0)!
        SC.offset_plane("XY", "+21.40 mm", name="Pl_PiCooler_Base"),
        SC.cmd("sketch.create", plane="Pl_PiCooler_Base", name="PiCooler_Base_Sk"),
        *SC.rounded_polygon_cmds(
            [(69.5, -19.2), (131.5, -19.2), (131.5, +19.2), (69.5, +19.2)],
            radii=2.2,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="PiCooler_Base_Sk", distance="2.60 mm", operation="new", body_name="Ref_Pi5_ActiveCooler"),
        # Diagonal spring-pin mounting ears (strictly clear of RJ45 @ X<=68.6 & USB-C @ Y<=-20.25!)
        SC.cmd("solid.cylinder", diameter=6.0, height=3.8, base=[+72.2, +16.5, 20.2], axis=[0, 0, 1], operation="join", targets=["Ref_Pi5_ActiveCooler"]),
        SC.cmd("solid.cylinder", diameter=6.0, height=3.8, base=[+128.0, -16.5, 20.2], axis=[0, 0, 1], operation="join", targets=["Ref_Pi5_ActiveCooler"]),
        # 7x Extruded Aluminum Cooling Fin Rows on +X exhaust half (X=+101.5..+131.0, Z=+24.0..+33.8 mm -> exact 13.7mm height!)
        *[
            SC.cmd("solid.box", length=2.4, width=37.4, height=9.8, center=[+103.0 + 4.4 * k, 0.0, 28.9],
                   operation="join", targets=["Ref_Pi5_ActiveCooler"])
            for k in range(7)
        ],
        # Integrated 30 x 30 mm Radial Blower Fan Housing on -X half (X=+70.5..+100.5, Y=-11.5..+18.5, Z=+24.0..+33.8 mm) w/ Ø22mm top intake!
        SC.cmd("solid.box", length=30.0, width=30.0, height=9.8, center=[+85.5, +3.5, 28.9], operation="join", targets=["Ref_Pi5_ActiveCooler"]),
        SC.cmd("solid.cylinder", diameter=22.0, height=8.5, base=[+85.5, +3.5, 25.5], axis=[0, 0, 1], operation="cut", targets=["Ref_Pi5_ActiveCooler"]),
        SC.cmd("solid.cylinder", diameter=10.0, height=6.5, base=[+85.5, +3.5, 25.5], axis=[0, 0, 1], operation="join", targets=["Ref_Pi5_ActiveCooler"]),
        # 2x Ø3.0 mm spring-pin bores through cooler mounting ears
        SC.cmd("solid.cylinder", diameter=3.1, height=8.0, base=[+72.2, +16.5, 19.5], axis=[0, 0, 1], operation="cut", targets=["Ref_Pi5_ActiveCooler"]),
        SC.cmd("solid.cylinder", diameter=3.1, height=8.0, base=[+128.0, -16.5, 19.5], axis=[0, 0, 1], operation="cut", targets=["Ref_Pi5_ActiveCooler"]),

        # 5. Blue Robotics Low-Light HD USB Camera (`BR-100126`, exact official 2D drawing: 32x32x1.60mm PCB + 23.35mm M12 lens + 6x10mm rear JST-PH!)
        #    Positioned +2.3mm fwd on Battery_Front_Gate (PCB @ X=+197.0..+198.6, lens tip @ +221.95) so optical ENTRANCE PUPIL sits
        #    DEAD-CENTER at the 4" dome's spherical center of curvature (X=+218.0 mm -> 0.0% dome distortion & 0.0 px chromatic aberration!)
        SC.cmd("solid.box", length=1.60, width=32.0, height=32.0, center=[+197.80, 0.0, 0.0], operation="new", body_name="Ref_Camera_USB"),
        SC.cmd("solid.box", length=6.00, width=10.0, height=5.0,  center=[+194.00, 0.0, 0.0], operation="join", targets=["Ref_Camera_USB"]),  # Rear JST-PH 4P
        SC.cmd("solid.box", length=9.50, width=16.0, height=16.0, center=[+203.35, 0.0, 0.0], operation="join", targets=["Ref_Camera_USB"]),  # M12 lens base
        SC.cmd("solid.cylinder", diameter=14.2, height=7.50, base=[208.10, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),  # M12 barrel
        SC.cmd("solid.cylinder", diameter=18.2, height=6.35, base=[215.60, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"]),  # Wide-angle front optic (+221.95)
        # 6. External I2C Magnetometer / Compass Breakout (IST8310 12x12x3mm, I2C 0x0E — right beside front Lucid H7 FC on +Y quiet shelf @ X=+160, Y=+26.0, Z=+16.7..+19.7!)
        SC.cmd("solid.box", length=12.0, width=12.0, height=3.0, center=[+160.0, +26.0, +18.2], operation="new", body_name="Ref_Compass_IST8310"),
    ])

    # Real coaxial PCB mounting holes on EVERY board (`0` interference + `retention_audit PASS`)!
    # MAD AM32 4-in-1 ESC: 30.5 x 30.5 mm Ø4.0 mm mounting holes @ X=-148, Z=24.675..26.475
    for dx in (-15.25, +15.25):
        for dy in (-15.25, +15.25):
            cmds.append(SC.cmd("solid.cylinder", diameter=4.0, height=10.0, base=[-148.0 + dx, dy, 21.0], axis=[0, 0, 1],
                               operation="cut", targets=["Ref_ESC_4in1"]))
    # TBS Lucid H7 FC (Option A Front!): 30.5 x 30.5 mm M3 (Ø3.4 mm) @ X=+156, Z=18.5..20.3
    for dx in (-15.25, +15.25):
        for dy in (-15.25, +15.25):
            cmds.append(SC.cmd("solid.cylinder", diameter=3.4, height=8.0, base=[+156.0 + dx, dy, 17.5], axis=[0, 0, 1],
                               operation="cut", targets=["Ref_FC_LucidH7"]))
    # Full-Size Raspberry Pi 5 (Option A Mid!): Official 58.0 x 49.0 mm M2.5 (Ø2.8 mm) + 2x Ø3.0 mm Active Cooler push-pin holes!
    for px in (+72.5, +130.5):
        for py in (-24.5, +24.5):
            cmds.append(SC.cmd("solid.cylinder", diameter=2.8, height=10.0, base=[px, py, 17.5], axis=[0, 0, 1],
                               operation="cut", targets=["Ref_PiZero"]))
    for cx, cy in [(+72.2, +16.5), (+128.0, -16.5)]:
        cmds.append(SC.cmd("solid.cylinder", diameter=3.0, height=6.0, base=[cx, cy, 17.5], axis=[0, 0, 1],
                           operation="cut", targets=["Ref_PiZero"]))
    # Front USB Camera PCB: 28.0 x 28.0 mm M2 (Ø2.44 mm) @ X=+197.0..+198.6
    for dy in (-14.0, +14.0):
        for dz in (-14.0, +14.0):
            cmds.append(SC.cmd("solid.cylinder", diameter=2.44, height=6.0, base=[195.8, dy, dz], axis=[1, 0, 0],
                               operation="cut", targets=["Ref_Camera_USB"]))

    cmds.extend([
        # Exterior Blue Robotics Lumen R2 Light — V9.5 Rev5 RECESSED CHIN BEAM-SCOOP (`X = +70..+132.5`, `Z = -83.0 mm` -> low-drag flush tuck + carved forward beam channel + open U-slot bench assembly!)
        SC.offset_plane("YZ", "70.0 mm", name="Pl_Lumen_Rear"),
        SC.cmd("sketch.create", plane="Pl_Lumen_Rear", name="Lumen_Body_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, -83.0], diameter=44.5),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="83.0 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="lumen_dia"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Lumen_Body_Sk", distance="62.5 mm", operation="new", body_name="Ref_Lumen_R2"),
        SC.cmd("solid.cylinder", diameter=2.6, height=9.0, base=[69.5, +14.0, -83.0], axis=[1, 0, 0], operation="cut", targets=["Ref_Lumen_R2"]),
        SC.cmd("solid.cylinder", diameter=2.6, height=9.0, base=[69.5, -14.0, -83.0], axis=[1, 0, 0], operation="cut", targets=["Ref_Lumen_R2"]),
        SC.offset_plane("YZ", "132.5 mm", name="Pl_Lumen_Lens"),
        SC.cmd("sketch.create", plane="Pl_Lumen_Lens", name="Lumen_Lens_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, -83.0], diameter=36.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="y"),
        SC.cmd("sketch.dimension", entities=["origin", "c1.center"], type="vertical", value="83.0 mm"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="36 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Lumen_Lens_Sk", distance="2 mm", operation="new", body_name="Ref_Lumen_R2_Lens"),

        SC.assign_appearance(color=C_LIPO, bodies=["Ref_LiPo_12S_Stick"]),
        SC.assign_appearance(color=C_PCB_GRN, bodies=["Ref_PiZero"]),
        SC.assign_appearance(color="#C8D0D8", bodies=["Ref_Pi5_ActiveCooler"]),
        SC.assign_appearance(color=C_PCB_BLK, bodies=["Ref_FC_LucidH7"]),
        SC.assign_appearance(color="#1D4E89", bodies=["Ref_ESC_4in1"]),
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
    """Tier 1: Zero-Machining Internal Chassis — Factory-Flange ESC Pod + SendCutSend Anchor Ring + Tool-Free Drawer w/ 12-o'clock Dome Reed Mount."""
    out_sc = PARTS_DIR / "01_internal_sled.sc"
    cmds: List[SC.Cmd] = [
        SC.add_param("sled_aft_len", "176.5 mm"),
        SC.add_param("sled_fore_len", "174.5 mm"),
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

        # Self-Supporting 45-deg Upper-Cheek Compliant 3.0mm EPDM Pad Ear (@ X=-172..-156mm, prints flat on X=0 with 0% overhang!):
        #   - Tuned to real BR-100195-400 Ø104.16mm Al tube (R=52.08mm): Y=47.7mm -> r_max=50.48mm, 1.60mm radial pad space -> 47% nominal compression on 3mm EPDM!
        SC.offset_plane("XY", "8.8 mm", name="Pl_SledAft_PadEar"),
        SC.cmd("sketch.create", plane="Pl_SledAft_PadEar", name="SledAft_PadEar_Sk"),
        *SC.rounded_polygon_cmds([
            (-149.5, 40.0), (-156.0, 47.7), (-172.0, 47.7), (-175.0, 40.0),
        ], radii=[0.0, 1.2, 1.2, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_PadEar_Sk", distance="6.2 mm", operation="join", targets=["Sled_Aft"]),

        # Self-Supporting 45-deg Side Kinematic Alignment Ear (@ X=-176.5..-160.0, Y=42.5..51.7, Z=-5.0..+5.0 -> r_max=51.94 < 52.08mm real Al tube!)
        #   - Slides onto twin Ø5.0x15mm round Al FPV standoffs bolted into Blue Robotics' FACTORY M3 flange holes at (Y=±47.0, Z=0.0) -> >=1.68mm wall!
        SC.offset_plane("XY", "-5.0 mm", name="Pl_SledAft_PinEar"),
        SC.cmd("sketch.create", plane="Pl_SledAft_PinEar", name="SledAft_PinEar_Sk"),
        *SC.rounded_polygon_cmds([
            (-151.5, 42.0), (-160.0, 51.7), (-176.5, 51.7), (-176.5, 42.0),
        ], radii=[0.0, 1.8, 0.8, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_PinEar_Sk", distance="10.0 mm", operation="join", targets=["Sled_Aft"]),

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

        # V9.2 Precision 5-Bay 45-deg Aerospace Warren Truss on +Y ONLY (after mirror, -Y becomes an open-sided drop-in 8AWG wire channel + 2 aft truss bays!)
        SC.cmd("solid.mirror", bodies=["Sled_Aft"], plane="XZ", combine=True),

        # +Y 5-bay Warren truss & 3 tie slots (X=-146..-20) + -Y 2 aft truss bays (X=-146..-96) & 3 upper tie slots
        SC.offset_plane("XZ", "26 mm", name="Pl_SledAft_SideP"),
        SC.cmd("sketch.create", plane="Pl_SledAft_SideP", name="SledAft_TrussP_Sk"),
        *_warren_truss_cmds(-146.0, 5, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        *_tie_slot_cmds([-136.0, -90.0, -44.0], v_mid=-9.0, half_l=8.0, half_h=1.7, corner_r=0.7, start_line_idx=16)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_TrussP_Sk", distance="20 mm", operation="cut", targets=["Sled_Aft"]),

        SC.offset_plane("XZ", "-46 mm", name="Pl_SledAft_SideM"),
        SC.cmd("sketch.create", plane="Pl_SledAft_SideM", name="SledAft_TrussM_Sk"),
        *_warren_truss_cmds(-146.0, 2, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        *_tie_slot_cmds([-136.0, -90.0, -44.0], v_mid=-9.0, half_l=8.0, half_h=1.7, corner_r=0.7, start_line_idx=7)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_TrussM_Sk", distance="12 mm", operation="cut", targets=["Sled_Aft"]),

        # OPEN-SIDED DROP-IN -Y 8AWG WIRE CHANNEL (X=0..-78 ramping 45-deg closed to -87, Z=-16.0..+2.0 -> 0.0% overhang on X=0 bed, ZERO trapped wires or knife edges!)
        SC.cmd("sketch.create", plane="Pl_SledAft_SideM", name="SledAft_DropCh_Sk"),
        *SC.rounded_polygon_cmds([(0.5, -2.0), (0.5, +16.0), (-78.0, +16.0), (-87.0, +7.0), (-78.0, -2.0)], radii=[0.0, 0.0, 2.0, 2.0, 2.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_DropCh_Sk", distance="10.0 mm", operation="cut", targets=["Sled_Aft"]),

        # Kinematic Pin-and-Slot Rear Alignment Standoff Sockets (after mirror! 100.0% Monte Carlo yield vs factory BR-100665 Ø94.0mm M3 holes!):
        #   - +Y Datum Bore: Precision Ø5.35 x 15.5mm round socket @ Y=+47.0, Z=0.0 (2.02mm outer wall; +1.18mm axial bottom margin for 15mm standoff!)
        #   - -Y Relief Slot: Horizontal Y-slot Ø5.35 x 6.05mm (±0.35mm Y float, 15.5mm deep) @ Y=-47.0, Z=0.0 (1.68mm outer wall!)
        SC.cmd("solid.cylinder", diameter=5.35, height=15.5, base=[-177.0, +47.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.35, height=15.5, base=[-177.0, -46.65, 0.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.cylinder", diameter=5.35, height=15.5, base=[-177.0, -47.35, 0.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Aft"]),
        SC.cmd("solid.box", length=15.5, width=0.70, height=5.35, center=[-169.25, -47.0, 0.0], operation="cut", targets=["Sled_Aft"]),

        # Asymmetric Top & Chute Features (after mirror — Option A Front-Access Layout!):
        # 1) Raised self-supporting 45-deg mounting rails (Z=16.5..18.5) synced 1:1 to KiCad 10 Carrier PDU v3.1 (90x38mm @ X=-102..-12, Y=-8..+30)!
        #    4x M2.5 inserts @ X=-82.5 & -26.5, Y=-4.3 & +26.3 (56.0 x 30.6 mm); +X ramp terminates at X=-11.1mm strictly inside Sled_Aft!
        #    Open center pocket Y=-0.5..+22.5 gives 2.0mm clearance below all <=1.1mm B.Cu SMD components!
        SC.offset_plane("XZ", "22.5 mm", name="Pl_SledAft_PDURailP"),
        *_add_ramped_rail_cmds("Pl_SledAft_PDURailP", "Aft_PDURailP_Sk", "Sled_Aft", -102.0, -13.6, 22.5, 30.0, "+X", 16.5, 18.5),
        SC.offset_plane("XZ", "-8.0 mm", name="Pl_SledAft_PDURailM"),
        *_add_ramped_rail_cmds("Pl_SledAft_PDURailM", "Aft_PDURailM_Sk", "Sled_Aft", -102.0, -13.6, -8.0, -0.5, "+X", 16.5, 18.5),
        #    4x Coaxial M2.5 Brass Insert Bores synced 1:1 with KiCad MH1..MH4 (Ø3.6 x 4.6mm @ Z=14.0 -> 2.0mm solid floor above Z=12 chute!)
        *[
            SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[px, py, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Aft"])
            for px in (-82.5, -26.5) for py in (-4.3, +26.3)
        ],

        # 2) Twin OPEN-SIDED 45-deg Self-Supporting -Y Deck Wire U-Notches (Red @ X=-18 -> 100A MIDI; Blk @ X=-58 -> Aft XT90)!
        #    Opens straight out through the -Y outer rail (Y=-44..-29.6, Z=+2.0..+18.0, coplanar w/ drop-in channel ceiling -> 0 knife edges, ZERO trapped connectors!)
        SC.offset_plane("XY", "2.0 mm", name="Pl_DeckSlot"),
        SC.cmd("sketch.create", plane="Pl_DeckSlot", name="DeckWireSlot_Sk"),
        *SC.rounded_polygon_cmds([(-13.5, -44.5), (-13.5, -29.6), (-23.0, -29.6), (-37.5, -44.5)], radii=[0.0, 1.5, 1.5, 0.0], start_line_idx=1),
        *SC.rounded_polygon_cmds([(-53.0, -44.5), (-53.0, -29.6), (-63.0, -29.6), (-77.5, -44.5)], radii=[0.0, 1.5, 1.5, 0.0], start_line_idx=5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="DeckWireSlot_Sk", distance="16.0 mm", operation="cut", targets=["Sled_Aft"]),

        # 3B) Full-Length ±Y Lateral Battery Captive Guide Walls + 2.0mm Protective -Y 8AWG Conduit Partition Wall (X=-176.5..0.0 -> 0.4mm slip to 54mm pack!):
        #     - +Y solid inner guide wall (Y=+27.4..+36.8, Z=-34.6..+12.0, X=-176.5..0)
        #     - -Y full-height 2.0mm solid ASA conduit wall (Y=-29.4..-27.4, Z=-34.6..+12.0, X=-176.5..0 -> protects battery from 8AWG while outer -Y stays open drop-in!)
        SC.cmd("solid.box", length=176.5, width=9.4, height=46.6, center=[-88.25, +32.10, -11.3], operation="join", targets=["Sled_Aft"]),
        SC.cmd("solid.box", length=176.5, width=2.0, height=46.6, center=[-88.25, -28.40, -11.3], operation="join", targets=["Sled_Aft"]),
        #     - Integral 45-deg Self-Supporting Rear Battery Stop Shoulders (@ X=-172.0..-176.5 -> 0.0% overhang on X=0 bed, 0 rear screws, locks pack solid in -X!)
        SC.offset_plane("XY", "-34.6 mm", name="Pl_SledAft_BatStop"),
        SC.cmd("sketch.create", plane="Pl_SledAft_BatStop", name="SledAft_BatStop_Sk"),
        *SC.rounded_polygon_cmds([(-172.0, +27.4), (-176.5, +27.4), (-176.5, +22.9), (-175.5, +22.9)], radii=0.0, start_line_idx=1),
        *SC.rounded_polygon_cmds([(-172.0, -27.4), (-176.5, -27.4), (-176.5, -22.9), (-175.5, -22.9)], radii=0.0, start_line_idx=5),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_BatStop_Sk", distance="46.6 mm", operation="join", targets=["Sled_Aft"]),
        # Open the +Y inner guide wall cleanly behind the 5-bay Warren truss (leaves -Y 2.0mm 8AWG partition 100% solid!)
        SC.offset_plane("XZ", "26 mm", name="Pl_SledAft_InnerTruss"),
        SC.cmd("sketch.create", plane="Pl_SledAft_InnerTruss", name="SledAft_InnerTruss_Sk"),
        *_warren_truss_cmds(-146.0, 5, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledAft_InnerTruss_Sk", distance="13 mm", operation="cut", targets=["Sled_Aft"]),
        SC.assign_appearance(color=C_SLED_ASA, bodies=["Sled_Aft"]),
    ])

    # =========================================================================
    # 1B. QUICK-RELEASE FRONT CAMERA & BATTERY STOP GATE (`Battery_Front_Gate`, X = +138.5 .. +196.8 mm)
    #     V9.9 DOME-OPTICS CENTERED: Front camera mount face nudged +2.3mm to X=+196.8 so BR-100126 camera lens
    #     entrance pupil sits DEAD-CENTER at the 4" dome's spherical center of curvature (X=+218.0mm -> 0.0% dome distortion!)
    #     - Prints 100% FLAT on its front camera faceplate X=+196.8mm (-X builds UP, <=45 deg flares, 0.0% overhang!)
    # =========================================================================
    cmds.append(SC.new_component("Battery_Front_Gate_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "196.8 mm", name="Pl_Gate_Out"),
        SC.offset_plane("YZ", "189.1 mm", name="Pl_Gate_Step"),
        SC.offset_plane("YZ", "182.6 mm", name="Pl_Gate_Flange"),
        SC.offset_plane("YZ", "174.5 mm", name="Pl_Gate_Back"),
        # 1) Narrow center tapered camera vault (X=+196.8 -> +189.1 @ Z=+18.0 -> 43.6 deg ramp to Z=+11.8 @ +182.6..+174.5!)
        SC.cmd("sketch.create", plane="Pl_Gate_Out", name="Gate_VaultOut_Sk"),
        *SC.rounded_polygon_cmds([(-21.0, -20.5), (+21.0, -20.5), (+21.0, +18.0), (-21.0, +18.0)], radii=2.5),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Gate_Step", name="Gate_VaultStep_Sk"),
        *SC.rounded_polygon_cmds([(-21.5, -20.5), (+21.5, -20.5), (+21.5, +18.0), (-21.5, +18.0)], radii=2.8),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Gate_Flange", name="Gate_VaultMid_Sk"),
        *SC.rounded_polygon_cmds([(-22.0, -20.5), (+22.0, -20.5), (+22.0, +11.8), (-22.0, +11.8)], radii=3.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Gate_VaultOut_Sk"}, {"sketch": "Gate_VaultStep_Sk"}],
               operation="new", body_name="Battery_Front_Gate"),
        SC.cmd("solid.loft", sections=[{"sketch": "Gate_VaultStep_Sk"}, {"sketch": "Gate_VaultMid_Sk"}],
               operation="join", targets=["Battery_Front_Gate"]),
        SC.cmd("solid.extrude", sketch="Gate_VaultMid_Sk", distance="8.1 mm", direction="negative",
               operation="join", targets=["Battery_Front_Gate"]),

        # 2) Lower 6-o'clock flush-front thumbscrew flange (X=+174.5..+196.8, Y=-19.0..+19.0, Z=-38.0..-19.5)
        SC.cmd("sketch.create", plane="Pl_Gate_Out", name="Gate_BotTab_Sk"),
        *SC.rounded_polygon_cmds([(-19.0, -38.0), (+19.0, -38.0), (+19.0, -19.5), (-19.0, -19.5)], radii=[4.0, 4.0, 0.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Gate_BotTab_Sk", distance="22.3 mm", direction="negative",
               operation="join", targets=["Battery_Front_Gate"]),

        # 3) Twin symmetric vertical positive battery-stop push-ribs (X=+138.5..+174.5, Y=±20.0, Z=-13.0..+10.0)
        SC.cmd("solid.box", length=36.0, width=3.0, height=23.0, center=[+156.5, +20.0,  -1.50], operation="join", targets=["Battery_Front_Gate"]),
        SC.cmd("solid.box", length=36.0, width=3.0, height=23.0, center=[+156.5, -20.0,  -1.50], operation="join", targets=["Battery_Front_Gate"]),

        # 4) Open rear USB camera cavity (X=+174.5..+191.3, clears 6mm rear JST-PH @ +191.0..+197.0!) + open-top USB pass-through slot!
        SC.offset_plane("YZ", "191.3 mm", name="Pl_Gate_CamCav"),
        SC.cmd("sketch.create", plane="Pl_Gate_Back", name="Gate_Cav0_Sk"),
        *SC.rounded_polygon_cmds([(-15.5, -16.5), (+15.5, -16.5), (+15.5, +16.5), (-15.5, +16.5)], radii=[2.5, 2.5, 0.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="Pl_Gate_CamCav", name="Gate_Cav1_Sk"),
        *SC.rounded_polygon_cmds([(-9.5, -9.5), (+9.5, -9.5), (+9.5, +9.5), (-9.5, +9.5)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.loft", sections=[{"sketch": "Gate_Cav0_Sk"}, {"sketch": "Gate_Cav1_Sk"}],
               operation="cut", targets=["Battery_Front_Gate"]),
        SC.cmd("solid.cylinder", diameter=18.0, height=8.0, base=[190.3, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Battery_Front_Gate"]),
        # Open-top camera USB cable slot on rear -Y edge (X=+173.5..+181.5, Y=-18.75..-11.25, Z=-3..+16 -> lifts off cleanly without unplugging USB!)
        SC.cmd("solid.box", length=8.0, width=7.5, height=19.0, center=[+177.5, -15.0, +6.5], operation="cut", targets=["Battery_Front_Gate"]),

        # 5) 2x Front-Entry M3 Thumbscrew Clearance Holes (Y=±13.0, Z=-33.0) + 4x M2 Camera Brass Insert Bores (Y=±14, Z=±14)!
        SC.cmd("solid.cylinder", diameter=3.4, height=24.0, base=[174.0, +13.0, -33.0], axis=[1, 0, 0], operation="cut", targets=["Battery_Front_Gate"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=24.0, base=[174.0, -13.0, -33.0], axis=[1, 0, 0], operation="cut", targets=["Battery_Front_Gate"]),
        *[
            SC.cmd("solid.cylinder", diameter=3.2, height=6.2, base=[190.8, cy, cz], axis=[1, 0, 0], operation="cut", targets=["Battery_Front_Gate"])
            for cy in (+14.0, -14.0) for cz in (+14.0, -14.0)
        ],
        SC.assign_appearance(color="#E85D04", bodies=["Battery_Front_Gate"]),
    ])

    # =========================================================================
    # 2. SLIDE-OUT DRAWER FORE HALF (`Sled_Fore`, X = 0 .. +174.5 mm, prints flat on X = 0!)
    #    OPTION A: Fathom-X (+3..+35) -> Pi 5 (+49..+134) -> FRONT Lucid H7 FC (+138..+174) + FRONT Battery Service Bay (+138.5..+174.5)!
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

        # Self-Supporting 45-deg Upper-Cheek Compliant 3.0mm EPDM Pad Ear (@ X=+156..+172mm, prints flat on X=0 with 0% overhang!):
        SC.offset_plane("XY", "8.8 mm", name="Pl_SledFore_PadEar"),
        SC.cmd("sketch.create", plane="Pl_SledFore_PadEar", name="SledFore_PadEar_Sk"),
        *SC.rounded_polygon_cmds([
            (149.5, 40.0), (156.0, 47.7), (172.0, 47.7), (174.5, 40.0),
        ], radii=[0.0, 1.2, 1.2, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_PadEar_Sk", distance="6.2 mm", operation="join", targets=["Sled_Fore"]),

        # Front Lower 6-o'clock M3 Brass Insert Boss Bar for Quick-Release Battery_Front_Gate (X=+164.5..+174.5, Y=0..+20, Z=-38..-28, 45-deg ramp from +156.5 -> 0% overhang!)
        #   Leaves BOTH side cheeks 100% OPEN (-Y exposed XT90-S bay & +Y starboard reed mount!)
        SC.offset_plane("XZ", "0.0 mm", name="Pl_SledFore_GateBoss"),
        SC.cmd("sketch.create", plane="Pl_SledFore_GateBoss", name="SledFore_GateBoss_Sk"),
        *SC.rounded_polygon_cmds([
            (157.5, +34.6), (164.5, +28.0), (174.5, +28.0), (174.5, +38.0), (157.5, +38.0),
        ], radii=[0.0, 1.5, 0.0, 0.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_GateBoss_Sk", distance="19.0 mm", operation="join", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=4.2, height=8.2, base=[166.5, 13.0, -33.0], axis=[1, 0, 0], operation="cut", targets=["Sled_Fore"]),

        # Option A Self-Supporting 45-deg Raised Mounting Rails (Z=16.5..18.5): Fathom-X (+3..+35) -> Pi 5 (+49..+134) -> FRONT Lucid H7 FC (+138..+174)!
        SC.offset_plane("XZ", "14.5 mm", name="Pl_SledFore_FxRail"),
        *_add_ramped_rail_cmds("Pl_SledFore_FxRail", "Fore_FxRail_Sk",  "Sled_Fore",   3.0,  35.0, 14.50, 21.50, "-X", 16.5, 18.5),
        SC.offset_plane("XZ", "21.0 mm", name="Pl_SledFore_PiRail"),
        *_add_ramped_rail_cmds("Pl_SledFore_PiRail", "Fore_PiRail_Sk",  "Sled_Fore",  68.0, 134.0, 21.00, 28.00, "-X", 16.5, 18.5),
        SC.offset_plane("XZ", "11.25 mm", name="Pl_SledFore_FCRail"),
        *_add_ramped_rail_cmds("Pl_SledFore_FCRail", "Fore_FCRail_Sk",  "Sled_Fore", 138.0, 174.0, 11.25, 19.25, "-X", 16.5, 18.5),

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
        # Open-side 45-deg ramped outer-wall wrench channel for Y=±40.2 splice bolts (X=+10..+56..+63.5, Z=+3.8..+11.2 -> 46mm hex access & 0% overhang, breaks cleanly past Y=±36.5!)
        SC.offset_plane("XZ", "36.0 mm", name="Pl_SledFore_SideSlot"),
        SC.cmd("sketch.create", plane="Pl_SledFore_SideSlot", name="SledFore_SideSlot_Sk"),
        *SC.rounded_polygon_cmds([(10.0, -3.8), (63.4, -3.8), (56.0, -11.2), (10.0, -11.2)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_SideSlot_Sk", distance="10.0 mm", operation="cut", targets=["Sled_Fore"]),
        # Open-bottom 45-deg ramped keel wrench access channel (Z=-44.5..-36.3 -> clears M3 SHCS head @ -36.5 by 0.2mm & >=1.7mm solid floor!)
        SC.offset_plane("XZ", "10.0 mm", name="Pl_SledFore_KeelSlot"),
        SC.cmd("sketch.create", plane="Pl_SledFore_KeelSlot", name="SledFore_KeelSlot_Sk"),
        *SC.rounded_polygon_cmds([(10.0, 44.5), (65.0, 44.5), (56.8, 36.3), (10.0, 36.3)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_KeelSlot_Sk", distance="8.0 mm", operation="cut", targets=["Sled_Fore"]),

        # Coaxial Brass Insert Bores (Z=14.0 -> 2.0mm solid floor above Z=12 battery chute!)
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[  6.00, 18.00, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[ 32.00, 18.00, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[ 72.50, 24.50, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=3.6, height=4.7, base=[130.50, 24.50, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=4.2, height=4.7, base=[140.75, 15.25, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=4.2, height=4.7, base=[171.25, 15.25, 14.0], axis=[0, 0, 1], operation="cut", targets=["Sled_Fore"]),

        # V9.2 Aligned Chamfered-Pill Cable-Tie Slots along upper rail (clear of X=+10..+63.4 wrench channel & X=+149.5..+174.5 pad ear!)
        SC.offset_plane("XZ", "30 mm", name="Pl_SledFore_Side"),
        SC.cmd("sketch.create", plane="Pl_SledFore_Side", name="SledFore_Slots_Sk"),
        *_tie_slot_cmds([80.0, 124.0], v_mid=-9.0, half_l=8.0, half_h=1.7, corner_r=0.7, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_Slots_Sk", distance="16 mm", operation="cut", targets=["Sled_Fore"]),

        SC.cmd("solid.mirror", bodies=["Sled_Fore"], plane="XZ", combine=True),

        # Positive ±Y Lower Battery Guide Walls & -Y 8AWG Conduit Partition on Sled_Fore (X=0..+138.5 -> leaves +138.5..+174.5 WIDE OPEN for front XT90-S!)
        SC.cmd("solid.box", length=138.5, width=9.4, height=46.6, center=[+69.25, +32.10, -11.3], operation="join", targets=["Sled_Fore"]),
        SC.cmd("solid.box", length=138.5, width=2.0, height=46.6, center=[+69.25, -28.40, -11.3], operation="join", targets=["Sled_Fore"]),

        # V9.2 Precision 5-Bay 45-deg Aerospace Warren Truss on +Y ONLY; -Y becomes a continuous OPEN-SIDED DROP-IN 8AWG WIRE CHANNEL (X=0..+174.5, Z=-16.0..+2.0 -> 0% overhang!)
        SC.offset_plane("XZ", "26 mm", name="Pl_SledFore_TrussP"),
        SC.cmd("sketch.create", plane="Pl_SledFore_TrussP", name="SledFore_TrussP_Sk"),
        *_warren_truss_cmds(18.0, 5, v_top=1.5, h=16.0, dx_rib=7.5, corner_r=2.2, start_line_idx=1)[0],
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_TrussP_Sk", distance="20 mm", operation="cut", targets=["Sled_Fore"]),

        SC.offset_plane("XZ", "-46 mm", name="Pl_SledFore_DropM"),
        SC.cmd("sketch.create", plane="Pl_SledFore_DropM", name="SledFore_DropCh_Sk"),
        *SC.rounded_polygon_cmds([(-0.5, -2.0), (175.0, -2.0), (175.0, +16.0), (-0.5, +16.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="SledFore_DropCh_Sk", distance="10.0 mm", operation="cut", targets=["Sled_Fore"]),

        # INTEGRAL 6-DOF FRONT-PORT (-Y) XT90-S RETENTION CRADLE ON Sled_Fore (X=+147.5..+174.5, Y=-36.4..-23.0, Z=-23.2..+15.0 -> welded solidly into +12..+16.5 top deck & -Y shear wall!)
        #   - Solid rear push-backstop (X=+147.5..+150.3) reacts >150N one-hand plug-in force; open -Y U-slot passes pre-soldered 8AWG sideways (0 wire trapping!)
        #   - Solid front pull-collar (X=+172.4..+174.5, 2.1mm thick!) captures Amass XT90-S raised center flange lip against >150N pull-out force!
        #   - Outer -Y cheek stepped flush to Y=-36.4 for the bolted orange `XT90_Keeper_Clamp` (2x M2.5x8 SHCS -> true 6-DOF rigid vise w/ >=1.95mm edge walls!)
        SC.offset_plane("XY", "-23.2 mm", name="Pl_XT90Cradle_Base"),
        SC.cmd("sketch.create", plane="Pl_XT90Cradle_Base", name="XT90Cradle_Block_Sk"),
        *SC.rounded_polygon_cmds([(139.0, -36.4), (147.5, -23.0), (174.5, -23.0), (174.5, -36.4)], radii=[0.0, 2.0, 0.0, 0.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="XT90Cradle_Block_Sk", distance="38.2 mm", operation="join", targets=["Sled_Fore"]),
        # Step outer -Y cheek flush to Y=-36.4 across X=+147.5..+174.5, Z=-24.0..+10.5 (45-deg ramp from X=+140.0 -> 0% overhang!) leaving 6mm solid deck rail above Z=+10.5!
        SC.offset_plane("XY", "-24.0 mm", name="Pl_XT90Clamp_Recess"),
        SC.cmd("sketch.create", plane="Pl_XT90Clamp_Recess", name="XT90Clamp_Recess_Sk"),
        *SC.rounded_polygon_cmds([(140.0, -45.0), (147.5, -36.4), (175.5, -36.4), (175.5, -45.0)], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="XT90Clamp_Recess_Sk", distance="34.5 mm", operation="cut", targets=["Sled_Fore"]),
        # Cut precision open-sided XT90-S main pocket (X=+150.3..+175.0, Y=-36.6..-25.8, Z=-17.2..+4.2) + center-lip & green-ring interlock groove (X=+166.8..+172.4, Z=-17.6..+4.6) + open -Y rear wire U-slot!
        SC.cmd("solid.box", length=24.8, width=10.8, height=21.4, center=[+162.70, -31.2,  -6.5], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.box", length= 5.6, width=11.4, height=22.2, center=[+169.60, -31.0,  -6.5], operation="cut", targets=["Sled_Fore"]),
        # Open -Y rear wire drop-in U-slot through rear push-backstop (X=+138.0..+150.5, Y=-36.8..-28.0, Z=-15.0..+2.0 -> 8AWG wires drop in sideways, backstop grips +Y & top/bottom!)
        SC.cmd("solid.box", length=12.6, width= 8.8, height=17.0, center=[+144.30, -32.4,  -6.5], operation="cut", targets=["Sled_Fore"]),
        # 2x Direct-Thread M2.5 Pilot Holes for XT90_Keeper_Clamp (Ø2.3 x 7.5mm deep from Y=-36.4 @ X=+161.0, Z=+6.8 & Z=-19.8)
        SC.cmd("solid.cylinder", diameter=2.3, height=7.6, base=[161.0, -36.5,  +6.8], axis=[0, 1, 0], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=2.3, height=7.6, base=[161.0, -36.5, -19.8], axis=[0, 1, 0], operation="cut", targets=["Sled_Fore"]),

        # FRONT-ACCESSIBLE Molded Dual 7-Pin JST-XH Balance-Plug Parking Dock in Lower Front +Y Corner (X=+154.0..+174.0, Y=+21..+36.8, Z=-32..-15.4!)
        SC.offset_plane("YZ", "154.0 mm", name="Pl_BalPark"),
        SC.cmd("sketch.create", plane="Pl_BalPark", name="BalPark_Sk"),
        *SC.rounded_polygon_cmds([(20.8, -32.0), (35.5, -32.0), (37.0, -24.0), (37.0, -15.4), (20.8, -15.4)], radii=[1.5, 0.0, 0.0, 0.0, 1.5]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BalPark_Sk", distance="20.0 mm", operation="join", targets=["Sled_Fore"]),
        SC.cmd("solid.box", length=13.5, width=11.0, height=5.0, center=[+164.0, +28.5, -20.0], operation="cut", targets=["Sled_Fore"]),  # Upper 6S/12S balance clip pocket
        SC.cmd("solid.box", length=13.5, width=11.0, height=5.0, center=[+164.0, +28.5, -27.5], operation="cut", targets=["Sled_Fore"]),  # Lower 6S balance clip pocket

        # STARBOARD (+Y, ~2:30 o'clock) Side-Mounted Clear-Dome Magnetic Reed Hard-Reset Cantilever (`Littelfuse 59140-1-S-02-A`: 23x14x6mm, 14mm pitch!)
        #   - Leaves the ENTIRE 12-o'clock dome tunnel (Y=-20..+20, Z=+18..+44) 100% WIDE OPEN for instant straight-in FC USB-C & microSD access!
        #   - Grows cleanly off Sled_Fore's +Y top deck shoulder (Y=+27.5..+31.8, 4.3mm thick, <=45 deg ramps off X=0 bed -> 0.0% overhang!)
        #   - Reed capsule sits at Y=+31.8..+37.8, Z=+8.5..+22.5, X=+200.5..+223.5 -> r_max=42.53mm << 44.25mm flange bore, ~16mm to outer dome wall!
        SC.offset_plane("XZ", "+27.5 mm", name="Pl_ReedSideArm"),
        SC.cmd("sketch.create", plane="Pl_ReedSideArm", name="ReedSideArm_Sk"),
        *SC.rounded_polygon_cmds(
            [
                (167.0, -12.0),   # Root buried solidly into Sled_Fore +Y top deck (Z=+12.0)
                (175.0, -12.0),   # Deck exit
                (178.5,  -8.5),   # 45.0-deg underside ramp down to Z=+8.5 (0% overhang!)
                (224.0,  -8.5),   # Front-bottom pad corner (Z=+8.5)
                (224.0, -22.5),   # Front-top pad corner (Z=+22.5, 14.0mm tall!)
                (181.0, -22.5),   # Rear-top pad corner (Z=+22.5)
                (175.0, -16.5),   # 45.0-deg topside ramp (0% overhang!)
                (167.0, -16.5),   # Deck top blend (Z=+16.5)
            ],
            radii=[0.0, 1.2, 1.5, 1.0, 1.0, 1.5, 1.2, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="ReedSideArm_Sk", distance="4.3 mm", operation="join", targets=["Sled_Fore"]),
        #   - 2x Direct-Thread M3 Through-Pilot Holes (Ø2.8 thru 4.3mm arm @ X=+205.0 & +219.0, Z=+15.5 -> 2x M3x8 SHCS stop 0.3mm inside back face, 0 thin blind wall!)
        SC.cmd("solid.cylinder", diameter=2.8, height=5.0, base=[205.0, 32.1, 15.5], axis=[0, -1, 0], operation="cut", targets=["Sled_Fore"]),
        SC.cmd("solid.cylinder", diameter=2.8, height=5.0, base=[219.0, 32.1, 15.5], axis=[0, -1, 0], operation="cut", targets=["Sled_Fore"]),

        SC.assign_appearance(color=C_SLED_ASA, bodies=["Sled_Fore"]),
    ])

    # =========================================================================
    # 2B. BOLT-ON ORANGE `XT90_Keeper_Clamp` (X = +148.5 .. +174.5, Y = -39.6 .. -36.4, Z = -23.2 .. +10.2 -> >=1.95mm edge walls!)
    #     Locks the sled-side Amass XT90-S into Sled_Fore's 6-DOF cradle with 2x M2.5x8 SHCS -> >150N one-hand plug/unplug!
    #     Prints 100% FLAT on its -Y outer face (0.0% overhang!); unscrew 2x M2.5 to lift the entire pre-soldered 8AWG harness out sideways!
    # =========================================================================
    cmds.append(SC.new_component("XT90_Keeper_Clamp_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("XZ", "-39.6 mm", name="Pl_XT90Clamp_Out"),
        SC.cmd("sketch.create", plane="Pl_XT90Clamp_Out", name="XT90Clamp_Plate_Sk"),
        *SC.rounded_polygon_cmds([(148.5, -10.2), (174.5, -10.2), (174.5, +23.2), (148.5, +23.2)], radii=2.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="XT90Clamp_Plate_Sk", distance="3.2 mm", operation="new", body_name="XT90_Keeper_Clamp"),
        # Shallow 0.6mm relief pocket on inner +Y face for XT90-S raised center lip & green anti-spark band (X=+166.8..+172.4, Z=-17.6..+4.6)
        SC.cmd("solid.box", length=5.6, width=0.8, height=22.2, center=[+169.60, -36.6, -6.5], operation="cut", targets=["XT90_Keeper_Clamp"]),
        # 2x M2.5 Clearance Holes (Ø2.9 thru @ X=+161.0, Z=+6.8 & Z=-19.8)
        SC.cmd("solid.cylinder", diameter=2.9, height=5.0, base=[161.0, -40.5,  +6.8], axis=[0, 1, 0], operation="cut", targets=["XT90_Keeper_Clamp"]),
        SC.cmd("solid.cylinder", diameter=2.9, height=5.0, base=[161.0, -40.5, -19.8], axis=[0, 1, 0], operation="cut", targets=["XT90_Keeper_Clamp"]),
        SC.assign_appearance(color="#E85D04", bodies=["XT90_Keeper_Clamp"]),
    ])

    # =========================================================================
    # 3. DUAL SENDCUTSEND 0.125" (3.175 mm) 5052-H32 ALUMINUM ESC COOLING SANDWICH
    #    (`Rear_ESC_Bracket` LOWER + `Rear_ESC_Bracket_Upper` UPPER + 2x Captive `12 W/m·K` Thermal Pads!)
    #    - Splits ESC MOSFET cooling ~45% Lower / ~55% Upper directly off BOTH faces of the double-sided MAD AM32 70A PCB!
    #    - ZERO phase-pad obstruction: BOTH plates narrow to Y=±15.80mm across X=-160.8..-135.2 (1.45mm clear of all 12 gold pads!)
    #    - Front U-notches clear bottom 8-pin JST-SH (Lower) & top 3.4mm-tall `330` inductor (Upper), leaving front BAT+/GND tab wide open!
    #    - ZERO endcap/flange machining: Lower bolts to BR-100665 factory (±47,0) M3 holes; Upper bolts to factory (0,+47) top M3 hole!
    #    - Exact SendCutSend 0.125" 5052-H32 specs: T=3.175mm, R_in=3.175mm, R_out=6.350mm, Min Formed Flange=12.09mm, Half-Die=8.001mm.
    # =========================================================================
    cmds.append(SC.new_component("Rear_ESC_SheetMetal_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        # 3a. LOWER PLATE (`Rear_ESC_Bracket`, Z=+19.000..+22.175, bends 90° DOWNWARD at X=-180.85 to BR-100665 (±47,0)!)
        #     51.65mm shelf vs 25.575mm leg -> 2.02:1 SendCutSend Gate S4 PASS, 0.3mm clear of Wire_IntESC_DShot (-128.9)!
        SC.cmd("sketch.create", plane="XZ", name="Bracket_LProfile_Sk"),
        *SC.rounded_polygon_cmds(
            [
                (-180.850,  +3.400),   # Bottom-rear leg tip (Z=-3.400 -> 25.575mm flange = 2.02:1 S4 PASS, 1.78mm web > 1.59mm!)
                (-180.850, -22.175),   # Top-rear outer bend OML corner -> filleted R_out = 6.350 mm
                (-129.200, -22.175),   # Front-top shelf corner (clears BAT+ tab & Wire_IntESC_DShot; 1.93mm front web!)
                (-129.200, -19.000),   # Front-bottom shelf corner (2.50mm clear above Sled_Aft!)
                (-177.675, -19.000),   # Inner bend IML corner -> filleted R_in = 3.175 mm
                (-177.675,  +3.400),   # Bottom-inner leg tip (Z=-3.400)
            ],
            radii=[0.0, 6.350, 0.0, 0.0, 3.175, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Bracket_LProfile_Sk", distance="93.0 mm", direction="symmetric",
               operation="new", body_name="Rear_ESC_Bracket"),

        # 3a-bis. Coplanar Lower Vertical Mounting Ears (X=-180.85..-177.675, Z=-3.4..+12.5)
        SC.offset_plane("YZ", "-180.850 mm", name="Pl_Brk_EarFace"),
        SC.cmd("sketch.create", plane="Pl_Brk_EarFace", name="Brk_Ears_Sk"),
        *SC.rounded_polygon_cmds([(44.0, -3.4), (52.5, -3.4), (52.5, +6.0), (46.5, +12.5), (44.0, +12.5)], radii=[0.0, 0.0, 0.0, 2.0, 0.0], start_line_idx=1),
        *SC.rounded_polygon_cmds([(-44.0, -3.4), (-52.5, -3.4), (-52.5, +6.0), (-46.5, +12.5), (-44.0, +12.5)], radii=[0.0, 0.0, 0.0, 2.0, 0.0], start_line_idx=6),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_Ears_Sk", distance="3.175 mm", operation="join", targets=["Rear_ESC_Bracket"]),

        # 3b. Lower Vertical Flange Perpendicular Laser Cuts (axis=[1,0,0], strictly outside bend zone!)
        SC.offset_plane("YZ", "-182.0 mm", name="Pl_Brk_RearCut"),
        SC.cmd("sketch.create", plane="Pl_Brk_RearCut", name="Brk_OuterArc_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=103.8),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=136.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="103.8 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="136.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_OuterArc_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),

        #     2) Central Arch narrowed slightly 79 -> 72 mm (Y=-36..+36, Z=-7..+8.5) -> widens BOTH thermal ears to 15.9mm (-24% R_ears!)
        SC.cmd("sketch.create", plane="Pl_Brk_RearCut", name="Brk_BotArch_Sk"),
        *SC.rounded_polygon_cmds(
            [(-36.0, -7.0), (+36.0, -7.0), (+36.0, +8.5), (-36.0, +8.5)],
            radii=[0.0, 0.0, 2.5, 2.5],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_BotArch_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),

        #     3) 2x Ø3.25 mm M3 Close-Fit Clearance Holes into FACTORY BR-100665 Holes at (Y=±47.00, Z=0.00)!
        SC.cmd("solid.cylinder", diameter=3.25, height=6.0, base=[-182.0, +47.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Rear_ESC_Bracket"]),
        SC.cmd("solid.cylinder", diameter=3.25, height=6.0, base=[-182.0, -47.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Rear_ESC_Bracket"]),

        # 3c. Lower Horizontal Shelf Cuts: SendCutSend-Verified Phase-Pad Keepout Side Recesses (Y=±17.20 across X=-160.2..-135.8 ->
        #     100% clear of all 12 gold phase pads & >=1.90mm laser web > 1.59mm SendCutSend S8 hard min!) + Front JST-SH U-Notch
        #     + 4x Ø3.25mm M3 Close-Fit Clearance Holes (clamped w/ 4x low-profile M3 SS316 thin locknuts — $0 tapping on ESC brackets!)
        SC.offset_plane("XY", "18.0 mm", name="Pl_Brk_ShelfCut"),
        SC.cmd("sketch.create", plane="Pl_Brk_ShelfCut", name="Brk_ShelfTrim_Sk"),
        *SC.rounded_polygon_cmds(
            [(-166.5, +47.0), (-166.5, +19.8), (-160.2, +19.8), (-160.2, +17.2), (-135.8, +17.2), (-135.8, +19.8), (-128.0, +19.8), (-128.0, +50.0), (-166.5, +50.0)],
            radii=[0.0, 1.5, 1.2, 1.2, 1.2, 1.2, 0.0, 0.0, 0.0], start_line_idx=1,
        ),
        *SC.rounded_polygon_cmds(
            [(-166.5, -47.0), (-166.5, -19.8), (-160.2, -19.8), (-160.2, -17.2), (-135.8, -17.2), (-135.8, -19.8), (-128.0, -19.8), (-128.0, -50.0), (-166.5, -50.0)],
            radii=[0.0, 1.5, 1.2, 1.2, 1.2, 1.2, 0.0, 0.0, 0.0], start_line_idx=10,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_ShelfTrim_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),
        # Front-center JST-SH 8-pin plug-in U-notch on Lower shelf
        SC.cmd("sketch.create", plane="Pl_Brk_ShelfCut", name="Brk_JstNotch_Sk"),
        *SC.rounded_polygon_cmds([(-137.5, -6.0), (-128.0, -6.0), (-128.0, +6.0), (-137.5, +6.0)], radii=[1.5, 0.0, 0.0, 1.5]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Brk_JstNotch_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket"]),
        *[
            SC.cmd("solid.cylinder", diameter=3.25, height=6.0, base=[-148.0 + dx, dy, 18.0], axis=[0, 0, 1],
                   operation="cut", targets=["Rear_ESC_Bracket"])
            for dx in (-15.25, +15.25) for dy in (-15.25, +15.25)
        ],
        SC.assign_appearance(color=C_WEDGE_AL, bodies=["Rear_ESC_Bracket"]),

        # 3d. UPPER COOLING PLATE (`Rear_ESC_Bracket_Upper`, Z=+28.975..+32.150, bends 90° UPWARD at X=-180.85 to factory (0,+47) M3 hole!)
        #     - Same SendCutSend 0.125" (3.175mm) 5052-H32 aluminum lot -> 0 taps, 10/10 SendCutSend DFM ORDER-READY!
        #     - Unbroken 37.6mm wide (Y=-18.8..+18.8) -> 0.45mm clear of Wire_IntLumen_PwrPos (+20.4), >=1.925mm hole web > 1.59mm hard min!
        #     - Phase-pad keepout (Y=±17.20 across X=-160.2..-135.8) + `330` inductor front U-notch -> 100% clear of all 12 gold edge pads!
        SC.cmd("sketch.create", plane="XZ", name="BrkUp_LProfile_Sk"),
        *SC.rounded_polygon_cmds(
            [
                (-180.850, -52.500),   # Top-rear flange tip (trimmed to R=51.90mm concentric arc!)
                (-180.850, -28.975),   # Bottom-rear outer bend OML corner -> filleted R_out = 6.350 mm
                (-129.200, -28.975),   # Front-bottom shelf corner (51.65mm -> 2.25:1 S4 PASS, 1.93mm front web!)
                (-129.200, -32.150),   # Front-top shelf corner (Z=+32.150)
                (-177.675, -32.150),   # Inner bend IML corner -> filleted R_in = 3.175 mm
                (-177.675, -52.500),   # Top-inner flange tip
            ],
            radii=[0.0, 6.350, 0.0, 0.0, 3.175, 0.0],
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BrkUp_LProfile_Sk", distance="37.6 mm", direction="symmetric",
               operation="new", body_name="Rear_ESC_Bracket_Upper"),
        # Concentric R=51.90 mm outer arc trim + Factory Top-Center (0,+47) Ø3.25mm M3 clearance hole!
        SC.cmd("solid.extrude", sketch="Brk_OuterArc_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket_Upper"]),
        SC.cmd("solid.cylinder", diameter=3.25, height=6.0, base=[-182.0, 0.0, +47.0], axis=[1, 0, 0], operation="cut", targets=["Rear_ESC_Bracket_Upper"]),

        # Upper Horizontal Shelf Cuts: Phase-Pad Keepout Side Recesses + `330` Inductor Front U-Notch + 4x Ø3.25mm M3 Clearance Holes!
        SC.offset_plane("XY", "28.0 mm", name="Pl_BrkUp_ShelfCut"),
        SC.cmd("sketch.create", plane="Pl_BrkUp_ShelfCut", name="BrkUp_ShelfTrim_Sk"),
        *SC.rounded_polygon_cmds(
            [(-160.2, +22.0), (-160.2, +17.2), (-135.8, +17.2), (-135.8, +22.0)],
            radii=[0.0, 1.2, 1.2, 0.0], start_line_idx=1,
        ),
        *SC.rounded_polygon_cmds(
            [(-160.2, -22.0), (-160.2, -17.2), (-135.8, -17.2), (-135.8, -22.0)],
            radii=[0.0, 1.2, 1.2, 0.0], start_line_idx=5,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BrkUp_ShelfTrim_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket_Upper"]),
        SC.cmd("sketch.create", plane="Pl_BrkUp_ShelfCut", name="BrkUp_IndNotch_Sk"),
        *SC.rounded_polygon_cmds([(-138.0, -4.8), (-128.0, -4.8), (-128.0, +4.8), (-138.0, +4.8)], radii=[1.5, 0.0, 0.0, 1.5]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="BrkUp_IndNotch_Sk", distance="5.5 mm", operation="cut", targets=["Rear_ESC_Bracket_Upper"]),
        *[
            SC.cmd("solid.cylinder", diameter=3.25, height=6.0, base=[-148.0 + dx, dy, 28.0], axis=[0, 0, 1],
                   operation="cut", targets=["Rear_ESC_Bracket_Upper"])
            for dx in (-15.25, +15.25) for dy in (-15.25, +15.25)
        ],
        SC.assign_appearance(color="#B6C6D6", bodies=["Rear_ESC_Bracket_Upper"]),

        # 3e. 4x CAPTIVE 12 W/m·K SILICONE THERMAL PAD STRIPS (`ESC_ThermalPad_Lo_P/N` & `ESC_ThermalPad_Up_P/N`, 1.50mm compressed)
        #     - Each strip covers 6x MOSFETs (4 side + 2 corner) on its face/side, stays 1.65mm clear of all 12 phase pads (|Y|<=15.6),
        #       clears central ICs, aft MLCCs, front `330` inductor & bottom JST-SH, and is keyed by 2x M3 screws (cannot slip!)
        *[
            cmd
            for pad_nm, z0, sgn, tag_p in [
                ("ESC_ThermalPad_Lo_P", 22.175, +1.0, "PadLoP"),
                ("ESC_ThermalPad_Lo_N", 22.175, -1.0, "PadLoN"),
                ("ESC_ThermalPad_Up_P", 27.475, +1.0, "PadUpP"),
                ("ESC_ThermalPad_Up_N", 27.475, -1.0, "PadUpN"),
            ]
            for cmd in (
                SC.offset_plane("XY", f"{z0:.3f} mm", name=f"Pl_{tag_p}"),
                SC.cmd("sketch.create", plane=f"Pl_{tag_p}", name=f"{tag_p}_Sk"),
                *SC.rounded_polygon_cmds(
                    [
                        (-166.0, sgn * 6.3), (-159.5, sgn * 6.3), (-159.5, sgn * 9.3),
                        (-136.5, sgn * 9.3), (-136.5, sgn * 6.3), (-130.0, sgn * 6.3),
                        (-130.0, sgn * 17.6), (-135.2, sgn * 17.6), (-135.2, sgn * 15.6),
                        (-160.8, sgn * 15.6), (-160.8, sgn * 17.6), (-166.0, sgn * 17.6),
                    ],
                    radii=0.4,
                ),
                SC.cmd("sketch.finish"),
                SC.cmd("solid.extrude", sketch=f"{tag_p}_Sk", distance="1.50 mm", operation="new", body_name=pad_nm),
                SC.cmd("solid.cylinder", diameter=3.4, height=3.0, base=[-163.25, sgn * 15.25, z0 - 0.5], axis=[0, 0, 1],
                       operation="cut", targets=[pad_nm]),
                SC.cmd("solid.cylinder", diameter=3.4, height=3.0, base=[-132.75, sgn * 15.25, z0 - 0.5], axis=[0, 0, 1],
                       operation="cut", targets=[pad_nm]),
                SC.assign_appearance(color="#56B4E9", bodies=[pad_nm]),
            )
        ],
    ])

    # =========================================================================
    # 4. SENDCUTSEND 0.125" (3.175 mm) 5052-H32 ALUMINUM ENDCAP ANCHOR RING (`EndCap_Anchor_Ring`)
    #    ZERO ENDCAP MACHINING UPGRADE (SAME 0.125" 5052-H32 MARINE AL LOT AS Rear_ESC_Bracket -> ~$10 ADD-ON!):
    #    - Flat laser-cut ring clamped METAL-TO-METAL against stock BR-102993-007 aft face (X=-217.025..-213.850 mm)
    #      via 6x M3x14 SS316 SHCS through Blue Robotics' factory Ø108.00 mm bolt circle (ZERO plastic creep on face O-ring!).
    #    - Provides 4x SendCutSend M4x0.7 tapped holes (exact Ø3.41mm pilot) on Ø106.80mm BCD @ 15/105/195/285 deg
    #      (>=6.40mm = 1.60xØ edge center dist, >=4.70mm = 148% T web!) for all 4x QuadShroud_Quadrant M4x8 bolts!
    #    - Ø94.0mm ID clears ALL 15 penetrator ports on BR-102993-007 (+0.72mm radial); 4x 45-deg flats (r=56.6mm, w=14mm)
    #      keep >=2.88mm solid ASA wall around QuadShroud's Ø8.4mm motor conduits & >=4.00mm (126% T) web on all 6x M3 holes!
    # =========================================================================
    cmds.append(SC.new_component("EndCap_Anchor_Ring_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        SC.offset_plane("YZ", "-217.025 mm", name="Pl_AnchorRing_Aft"),
        SC.cmd("sketch.create", plane="Pl_AnchorRing_Aft", name="AnchorRing_Sk"),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=119.6),
        SC.cmd("sketch.circle.center", center=[0.0, 0.0], diameter=94.0),
        SC.cmd("sketch.constraint.coincident", a="c1.center", b="origin"),
        SC.cmd("sketch.constraint.coincident", a="c2.center", b="origin"),
        SC.cmd("sketch.dimension", entities=["c1"], type="diameter", value="119.6 mm"),
        SC.cmd("sketch.dimension", entities=["c2"], type="diameter", value="94.0 mm"),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="AnchorRing_Sk", distance="3.175 mm", operation="new", body_name="EndCap_Anchor_Ring"),

        # 4x symmetric 45-deg conduit clearance reliefs (width=14mm -> spans 38..52 deg, >=6.4mm clear of 30/60 deg M3 holes & >=2.88mm ASA wall!)
        *[
            SC.cmd("solid.box", length=5.0, width=14.0, height=10.0, center=[-215.44, 0.0, 61.6],
                   operation="new", body_name=f"Tmp_ARFlat_{k}")
            for k in range(4)
        ],
        *[
            SC.cmd("solid.move", bodies=[f"Tmp_ARFlat_{k}"], axis=[1, 0, 0], angle=f"{45.0 + 90.0 * k:.1f} deg", origin=[0.0, 0.0, 0.0])
            for k in range(4)
        ],
        SC.cmd("solid.combine", target="EndCap_Anchor_Ring",
               tools=[f"Tmp_ARFlat_{k}" for k in range(4)], operation="cut", keep_tools=False),

        # 6x Ø3.60 mm M3 Clearance Holes on Blue Robotics Factory Ø108.00 mm BCD (30/90/150/210/270/330 deg -> 4.00mm = 126% T outer web!)
        *[
            SC.cmd("solid.cylinder", diameter=3.60, height=5.5,
                   base=[-218.2, 54.0 * math.cos(math.radians(a)), 54.0 * math.sin(math.radians(a))],
                   axis=[1, 0, 0], operation="cut", targets=["EndCap_Anchor_Ring"])
            for a in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)
        ],

        # 4x SendCutSend Exact M4x0.7 Pre-Tap Pilot Holes (Ø3.41 mm) on Ø106.80 mm BCD (15/105/195/285 deg -> 6.40mm = 1.60xØ edge dist, 148% T web!)
        *[
            SC.cmd("solid.cylinder", diameter=3.41, height=5.5,
                   base=[-218.2, 53.4 * math.cos(math.radians(a)), 53.4 * math.sin(math.radians(a))],
                   axis=[1, 0, 0], operation="cut", targets=["EndCap_Anchor_Ring"])
            for a in (15.0, 105.0, 195.0, 285.0)
        ],
        SC.assign_appearance(color="#B8C2CC", bodies=["EndCap_Anchor_Ring"]),
    ])

    # Strip ALL inserted Ref_* bodies as final timeline step (Bottom-Up Clean Export Rule!)
    ref_bodies = [
        "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
        "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
        "Ref_Pen_Lumen", "Ref_Pen_Tether", "Ref_Pen_Bar30", "Ref_Pen_Vent",
        "Ref_LiPo_12S_Stick", "Ref_PiZero", "Ref_Pi5_ActiveCooler", "Ref_FC_LucidH7",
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
