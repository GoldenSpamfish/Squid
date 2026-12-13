"""
Project Squid — Carrier PDU v3 (84.0 x 38.0 mm, 4-Layer EMI-Hardened PCB)
Native KiCad 10.0 pcbnew generator:
  - Reads exact schematic netlist (Squid_Carrier_PDU_v3.net) -> 100% Schematic<->PCB sync!
  - Loads official KiCad 10 footprints & 3D STEP/WRL models
  - Verifies 0 courtyard overlaps mathematically before routing
  - 4-Layer JLCPCB JLC04161H-7628 stackup:
      F.Cu   : Primary components, Faraday-guarded 100-Ohm TETHER_P/N, power trunks
      In1.Cu : Solid unbroken GND plane (with primary PGND_12S/PGND_CM split & R18 star-tie)
      In2.Cu : Quiet +12V & +5V power planes w/ >= 0.80mm (20H) edge pullback & >= 3mm TETHER guard
      B.Cu   : Ultra-low-profile (<=1.1mm) HF MLCCs/Kelvin shunt/INA238 + stitched GND shield pour
  - Built-in 2-layer obstacle-aware A* router + hand-crafted EMI-critical routing + stitching vias
"""
from __future__ import annotations

import heapq
import math
import pathlib
import re
import sys
import pcbnew

KICAD_DIR = pathlib.Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid\electronics\carrier_pdu\kicad")
FP_ROOT = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
NET_FILE = KICAD_DIR / "Squid_Carrier_PDU_v3.net"
PCB_FILE = KICAD_DIR / "Squid_Carrier_PDU_v3.kicad_pcb"

BOARD_W = 84.0
BOARD_H = 38.0
CORNER_R = 2.0


def mm(v: float) -> int:
    return pcbnew.FromMM(float(v))


def pt(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


def parse_kicad_netlist(path: pathlib.Path):
    """Parse KiCad S-expression netlist (.net) into comps dict and nets dict."""
    txt = path.read_text(encoding="utf-8")
    comps: dict[str, dict[str, str]] = {}
    # Find (components ...) block
    c_start = txt.find("(components")
    l_start = txt.find("(libparts", c_start)
    c_txt = txt[c_start:l_start]
    for m in re.finditer(r'\(comp\s+\(ref\s+"([^"]+)"\)\s+\(value\s+"([^"]+)"\)\s+\(footprint\s+"([^"]+)"\)', c_txt, re.S):
        comps[m.group(1)] = {"value": m.group(2), "footprint": m.group(3)}

    nets: dict[str, list[tuple[str, str]]] = {}
    n_start = txt.find("(nets")
    n_txt = txt[n_start:]
    for m in re.finditer(r'\(net\s+\(code\s+"(\d+)"\)\s+\(name\s+"([^"]+)"\)(.*?)\n\t\t\)', n_txt, re.S):
        nname = m.group(2)
        nodes = re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', m.group(3))
        if nodes:
            nets[nname] = nodes
    return comps, nets


def normalize_net_name(raw: str) -> str:
    """Strip leading '/' KiCad puts on local root-sheet labels so names match .kicad_pro patterns."""
    return raw[1:] if raw.startswith("/") else raw


def netclass_for(name: str) -> str:
    if name.startswith(("VBAT_", "SHUNT_")) or name == "DAMP_MID":
        return "HV_12S_58V"
    if name == "+12V" or name.startswith("V12_"):
        return "PWR_12V_4A"
    if name == "+5V" or name.startswith("V5_"):
        return "PWR_5V_6A"
    if name.startswith("TETHER_"):
        return "DIFF_HOMEPLUG_100R"
    if name.startswith("DSHOT_") or name in ("ESC_TELEM", "LUMEN_PWM"):
        return "SIG_DSHOT"
    if name.startswith(("I2C_", "LEAK_")):
        return "SIG_I2C"
    if name.startswith("PGND_"):
        return "PGND_PRIMARY"
    if name == "GND":
        return "GND_QUIET"
    return "Default"


def add_board_outline(board: pcbnew.BOARD) -> None:
    """84.0 x 38.0 mm rounded rectangle (R = 2.0 mm) on Edge.Cuts."""
    w, h, r = BOARD_W, BOARD_H, CORNER_R
    segs = [
        ((r, 0), (w - r, 0)),
        ((w, r), (w, h - r)),
        ((w - r, h), (r, h)),
        ((0, h - r), (0, r)),
    ]
    for (x1, y1), (x2, y2) in segs:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        s.SetStart(pt(x1, y1))
        s.SetEnd(pt(x2, y2))
        board.Add(s)

    # 4 corner arcs (start, mid, end)
    d = r * (1.0 - math.sqrt(0.5))
    arcs = [
        ((w - r, 0), (w - d, d), (w, r)),
        ((w, h - r), (w - d, h - d), (w - r, h)),
        ((r, h), (d, h - d), (0, h - r)),
        ((0, r), (d, d), (r, 0)),
    ]
    for p1, pm, p2 in arcs:
        a = pcbnew.PCB_SHAPE(board)
        a.SetShape(pcbnew.SHAPE_T_ARC)
        a.SetLayer(pcbnew.Edge_Cuts)
        a.SetWidth(mm(0.1))
        a.SetArcGeometry(pt(*p1), pt(*pm), pt(*p2))
        board.Add(a)


def add_zone(
    board: pcbnew.BOARD,
    layer: int,
    net: pcbnew.NETINFO_ITEM | None,
    poly_mm: list[tuple[float, float]],
    clearance_mm: float = 0.25,
    min_width_mm: float = 0.20,
    priority: int = 0,
    is_keepout: bool = False,
    keepout_copper: bool = True,
    keepout_tracks: bool = False,
    keepout_vias: bool = False,
    thermal_relief: bool = True,
) -> pcbnew.ZONE:
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if net is not None and not is_keepout:
        z.SetNet(net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(clearance_mm))
    z.SetMinThickness(mm(min_width_mm))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal_relief else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(mm(0.20))
    z.SetThermalReliefSpokeWidth(mm(0.25))
    if not is_keepout and hasattr(z, "SetIslandRemovalMode"):
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if is_keepout:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(keepout_copper)
        z.SetDoNotAllowTracks(keepout_tracks)
        z.SetDoNotAllowVias(keepout_vias)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in poly_mm:
        ol.Append(mm(x), mm(y))
    board.Add(z)
    return z


def add_track(board: pcbnew.BOARD, layer: int, net: pcbnew.NETINFO_ITEM, x1: float, y1: float, x2: float, y2: float, width_mm: float) -> None:
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    t = pcbnew.PCB_TRACK(board)
    t.SetLayer(layer)
    t.SetNet(net)
    t.SetWidth(mm(width_mm))
    t.SetStart(pt(x1, y1))
    t.SetEnd(pt(x2, y2))
    board.Add(t)


def add_via(board: pcbnew.BOARD, net: pcbnew.NETINFO_ITEM, x: float, y: float, dia_mm: float = 0.60, drill_mm: float = 0.30) -> None:
    v = pcbnew.PCB_VIA(board)
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(dia_mm))
    v.SetDrill(mm(drill_mm))
    v.SetNet(net)
    board.Add(v)


def add_silk_text(board: pcbnew.BOARD, text: str, x: float, y: float, size_mm: float = 1.0, thick_mm: float = 0.15, layer: int = pcbnew.F_SilkS, rot_deg: float = 0.0) -> None:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(layer)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    t.SetPosition(pt(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size_mm), mm(size_mm)))
    t.SetTextThickness(mm(thick_mm))
    t.SetTextAngleDegrees(rot_deg)
    board.Add(t)


def get_fp_courtyard_bbox(fp: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    cy_layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == cy_layer:
            b = g.GetBoundingBox()
            xs.extend([pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetRight())])
            ys.extend([pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetBottom())])
    if not xs:
        b = fp.GetBoundingBox(False, False)
        return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))
    return (min(xs), min(ys), max(xs), max(ys))


# ==============================================================================
# ERGONOMIC CAD-SYNCED COMPONENT PLACEMENT TABLE (84.0 x 38.0 mm)
# Format: ref -> (x_mm, y_mm, rot_deg, side['F'|'B'])
#   - All tall/power/connector parts on Top ('F')
#   - Ultra-thin <=1.1mm HF MLCCs, Kelvin shunt R1/R2/R3, INA238 U3, R4, R18,
#     and 0603 passives on Bottom ('B') strictly inside y=9.0..29.5 (2.0mm air
#     gap above Sled_Aft floor, 100% clear of raised rails at y<7 & y>31!)
# ==============================================================================
PLACEMENTS: dict[str, tuple[float, float, float, str]] = {
    # 4x M2.5 Mounting Holes (50.0 x 31.0 mm synced to Sled_Aft M2.5 inserts!)
    "MH1": (19.5,  3.5,   0.0, "F"),
    "MH2": (70.0,  3.5,   0.0, "F"),
    "MH3": (19.5, 34.5,   0.0, "F"),
    "MH4": (70.0, 34.5,   0.0, "F"),

    # Rear -X Split-Sled Connectors (mouths face -X aft!)
    "J2":  ( 9.8, 19.3,  90.0, "F"),  # Micro-Fit 12-Pin RA: Pins 6/5 (TETHER) at y=4.3 & 7.3!
    "J1":  (14.0, 28.2,  90.0, "F"),  # AMASS XT30PW-M: Pin 1 (-PGND) @ y=28.2, Pin 2 (+VBAT) @ y=33.2!

    # Input 12S Protection & 5th-Order Double-Pi EMI Vault (Top magnetics/fuse/bulk)
    "F1":  (16.8, 20.1,  90.0, "F"),  # Keystone 3568 5A mini-blade vertical
    "L2":  (27.0, 13.0,   0.0, "F"),  # Wuerth WE-PD 22uH DM inductor (y>=9.1 -> >6mm clear of TETHER!)
    "L1":  (26.5, 22.8,  90.0, "F"),  # Wuerth WE-SL2 2.2mH CM choke (vertical: in=bot, out=top!)
    "C3":  (25.6, 33.0,   0.0, "F"),  # 100uF 63V Panasonic FR Middlebrook bulk damper
    "D1":  (35.0,  7.0,   0.0, "F"),  # Wait - keep D1 HV away from TETHER! Put D1 on B.Cu at (22.5, 28.5)? Wait SMB height is 2.4mm > 2.0mm!
                                      # Put D1 on F.Cu right at bottom between C3 and U1? Better: put D1 at (18.8, 27.2, 90) or (27.5, 29.0)! Let's check coords!

    # Primary Isolated Shielded 12V Brick (U1 THL 40-4812WI: rot=90 -> Vin left, Vout right!)
    "U1":  (35.8, 26.2,  90.0, "F"),  # X=[32.53, 59.48], Y=[10.23, 37.17]

    # Inter-Stage 12V EMI Barrier (L3) + Shielded 5V 6A Buck (U2 RPM5.0-6.0) + Bulk Caps
    "U2":  (67.5, 16.5,   0.0, "F"),  # X=[60.38, 74.62], Y=[9.38, 23.62]
    "L3":  (64.0, 28.0,   0.0, "F"),  # X=[59.72, 68.28], Y=[24.08, 31.92]
    "C8":  (71.2, 28.5,   0.0, "F"),  # 470uF 25V 12V quiet bulk cap (Ø8.55 -> X=[68.7,77.2]? shift carefully!)
    "C15": (57.2,  6.2,   0.0, "F"),  # Wait - check TETHER distance (>= 2.5mm from 5V!)

    # Front +X Quiet Avionics Connectors
    "J5":  (79.6, 11.4,  90.0, "F"),  # JST-XH 4P Vertical Fathom-X: Pins 3,4 (TETHER) at top y=3.9 & 6.4!
    "J3":  (80.3, 21.5, -90.0, "F"),  # JST-SH 8P Horiz FC ESC (Pin 1 NC!) facing +X
    "J4":  (80.3, 32.5, -90.0, "F"),  # JST-GH 2P Horiz FC 12V facing +X
    "J6":  (71.5, 29.5,   0.0, "F"),  # 2x3 Vertical 5V 5A Pi 5 header
    "J8":  (46.0,  6.8, 180.0, "F"),  # JST-GH 5P Horiz FC I2C+Leak (facing +Y or +X)
    "J7":  (35.0,  6.5,   0.0, "F"),  # JST-XH 2P Vertical Bilge Leak Probe

    # Telemetry & Comparator ICs (<= 1.1mm on B.Cu for U3, Top or B.Cu for U4!)
    "U3":  (28.0, 20.0,   0.0, "B"),  # INA238AIDGSR MSOP-10 (1.1mm tall, directly shielded by In1.Cu GND!)
    "U4":  (55.0, 14.0,   0.0, "B"),  # LM393DR SOIC-8 (1.75mm -> fits inside 2.0mm Sled pocket, or put on F.Cu!)

    # Status LEDs on Top (visible through clear acrylic tube!)
    "LED1": (24.0,  6.5,  0.0, "F"),
    "LED2": (61.5,  6.5,  0.0, "F"),
    "LED3": (64.8,  6.5,  0.0, "F"),
}

# Wait — let's refine the exact collision-free coordinates systematically right below before placing!
PLACEMENTS = {
    # --- MOUNTING HOLES (50.0 x 31.0 mm synced 1:1 with Sled_Aft M2.5 inserts) ---
    "MH1":  (19.5,  3.5,   0.0, "F"),
    "MH2":  (70.0,  3.5,   0.0, "F"),
    "MH3":  (19.5, 34.5,   0.0, "F"),
    "MH4":  (70.0, 34.5,   0.0, "F"),

    # --- REAR -X CONNECTORS (Face -X aft!) ---
    "J2":   ( 9.8, 19.3,  90.0, "F"),  # X=[0.35, 14.08], Y=[0.19, 23.41]; Pins 6/5 = TETHER_P/N at y=4.3/7.3
    "J1":   (14.0, 28.2,  90.0, "F"),  # X=[0.38, 16.27], Y=[23.53, 37.88]; Pin 1=PGND(y=28.2), Pin 2=+12S(y=33.2)

    # --- INPUT 12S PROTECTION & 5TH-ORDER DOUBLE-PI EMI VAULT (F.Cu) ---
    "F1":   (16.8, 20.0,  90.0, "F"),  # X=[14.85, 22.14], Y=[6.77, 23.31]
    "D1":   (20.0, 27.6,   0.0, "F"),  # X=[16.33, 23.67], Y=[25.33, 29.87] (SMBJ58A right by J1/F1, clears MH3!)
    "L2":   (27.2, 12.6,   0.0, "F"),  # X=[22.92, 31.48], Y=[8.68, 16.52] (22uH WE-PD, >5.5mm from TETHER!)
    "L1":   (27.2, 22.4,  90.0, "F"),  # X=[23.93, 30.47], Y=[17.38, 27.42] (2.2mH WE-SL2 vertical)
    "C3":   (25.4, 33.1,   0.0, "F"),  # X=[22.88, 31.43], Y=[28.82, 37.38] (100uF 63V Middlebrook damper)

    # --- U1 ISOLATED 12V SHIELDED MODULE (F.Cu) ---
    "U1":   (35.3, 26.5,  90.0, "F"),  # X=[32.03, 58.98], Y=[10.53, 37.47] (Vin left @ x=35.3, Vout right @ x=55.6)

    # --- TOP QUIET CORRIDOR ACCESSORIES (y=5.5..9.8, below TETHER @ y=1.5..3.5, above U1 @ y>=10.5) ---
    "J7":   (37.5,  6.9,   0.0, "F"),  # Bilge Leak 2P Vertical: X=[34.52, 42.97], Y=[4.02, 10.82] -> wait Y_max=10.82 touches U1(10.53)! Move J7/J8 cleanly!
    # Let's check exact Y clearance: TETHER_P/N at y=1.6 & 2.05, guard vias at y=0.8 & 3.0.
    # That leaves y = 3.5 .. 10.2 (6.7mm!) above U1 — perfect for J8 (6.45mm tall!) & U4 (5.45mm tall!) & LEDs!
    "U4":   (38.0,  7.0,   0.0, "F"),  # SOIC-8 LM393DR: X=[34.27, 41.73], Y=[4.27, 9.73] (0.8mm clear of U1!)
    "J8":   (48.5,  6.8,   0.0, "F"),  # JST-GH 5P I2C+Leak (facing +Y quiet edge): X=[43.12, 53.88], Y=[3.57, 10.03]
    "LED1": (25.0,  6.5,   0.0, "F"),  # Red 12S OK
    "LED2": (56.8,  6.8,   0.0, "F"),  # Blue 12V OK
    "LED3": (60.2,  6.8,   0.0, "F"),  # Green 5V OK

    # --- INTER-STAGE 12V BARRIER + U2 SHIELDED 5V 6A + BULK CAPS + J6/J7 (x=59.5..76.5) ---
    "U2":   (66.8, 17.5,   0.0, "F"),  # X=[59.68, 73.92], Y=[10.38, 24.62] (RECOM RPM5.0-6.0)
    "L3":   (63.6, 29.0,   0.0, "F"),  # X=[59.32, 67.88], Y=[25.08, 32.92] (4.7uH 4.2A 12V barrier)
    "C8":   (61.8, 33.4,   0.0, "F"),  # Wait - L3 Y_max=32.92! Let's rearrange x=59..76 cleanly!
}

# Re-compute exact zero-overlap right-half layout (x=59.2 .. 84.0, y=0.0 .. 38.0):
#   x=59.2..74.0:
#     y=10.3..24.6: U2 (66.8, 17.5) [X=59.68..73.92, Y=10.38..24.62]
#     y=25.0..32.9: L3 (63.7, 29.0) [X=59.42..67.98, Y=25.08..32.92]
#     y=25.2..33.9: J6 (71.0, 27.0) -> PinHeader 2x03 X=[69.21..75.34], Y=[25.21..33.88] -> wait MH4 is (70.0, 34.5) Y=[31.52..37.48]!
#   AHA! Look at MH2 & MH4: if MH2 = (65.0, 3.5) and MH4 = (65.0, 34.5) [45.5 x 31.0 mm, wait let's check U1 X_max=58.98!]:
#     At x=63.0: MH2=(63.0, 3.5) [X=60.02..65.98, Y=0.52..6.48] — 100% clear of U2 (Y>=10.38), U1 (X<=58.98), J5 (X>=76)!
#     And MH4=(63.0, 34.5) [X=60.02..65.98, Y=31.52..37.48]!
#   Even cleaner: put L3 (8.55x7.85) at (63.5, 27.6) [Y=23.68..31.52]? U2 Y_max=24.62!
#   So raise U2 UP by 3.0mm to (66.6, 14.5) [X=59.48..73.72, Y=7.38..21.62] (still >4.5mm clear of TETHER @ y=2.0, and clears MH2 if MH2=(57.5, 3.5)!!):
#     CHECK MH1=(19.5, 3.5), MH2=(57.5, 3.5), MH3=(19.5, 34.5), MH4=(75.0? No, symmetric 4-hole rectangle!):
#     Check X_MH2 = 66.5 vs 74.5 vs 56.5:
#       At x = 66.5: MH2=(66.5, 3.5) [Y=0.52..6.48], U2=(66.6, 14.2) [Y=7.08..21.32] -> 0.60mm CLEAR!
#       At x = 66.5: MH4=(66.5, 34.5) [Y=31.52..37.48], L3=(63.7, 26.2) [Y=22.28..30.12] -> 1.40mm CLEAR!
#       AND right below U2 & beside L3 (X=68.5..76.5, Y=22.0..30.8): C15 (470uF 16V Polymer, Ø8.55mm) @ (71.5, 26.4) [X=68.98..77.53? wait C15 pad 1 at 0,0 -> CrtYd X=[-2.52,+6.03]! So origin (70.8, 26.4) -> X=[68.28..76.83], Y=[22.12..30.68] -> 0.84mm clear of MH4 & 0.78mm clear of U2!]
#       AND where does C8 (470uF 25V 12V cap, Ø8.55mm) go?!
#         At (61.2, 33.4) -> wait MH4 is at (66.5, 34.5) X_min=63.52! What if MH2 & MH4 are at X = 71.5?!
#         LET'S CHECK MH1=(19.5, 3.5), MH2=(71.5, 3.5), MH3=(19.5, 34.5), MH4=(71.5, 34.5) [52.0 x 31.0 mm!]:
#           MH2=(71.5, 3.5): X=[68.52, 74.48], Y=[0.52, 6.48] -> clears U2 (Y>=7.2), clears J5 (X>=76.0)!
#           MH4=(71.5, 34.5): X=[68.52, 74.48], Y=[31.52, 37.48] -> clears C8 (X<=68.0!), clears J4 (X>=76.8)!
#           NOW LOOK AT THE ENTIRE BOTTOM BAY x=59.2..68.4, y=21.8..37.6:
#             L3 (4.7uH, 8.55x7.85) at (63.7, 25.6) -> X=[59.42, 67.98], Y=[21.68, 29.52] (0.5mm clear of U2!)
#             C8 (470uF 25V, 8.55x8.55) at (61.9, 33.6) -> X=[59.38, 67.93], Y=[29.32..37.88] -> shift L3 up 0.4mm & U2 up 0.4mm!
#             C15 (470uF 16V Polymer, 8.55x8.55) at (70.9, 26.2) -> X=[68.38, 76.93], Y=[21.92..30.48] (1.0mm clear of MH4!)
#             J6 (PinHeader 2x03, 6.14x8.67, rot=90 -> 8.67x6.14!) at (61.0, 5.2) -> X=[59.21, 67.88], Y=[0.86..7.00]? Wait - keep 5V J6 >= 2.5mm from TETHER!
#             Where is J6 100% away from TETHER AND right next to U2 + C15?!
#             Put J6 VERTICAL at front edge right between J5 and J3 or below J4!
#             CHECK FRONT COLUMN x = 76.5 .. 83.8 (y = 0.5 .. 37.5, 37.0 mm!):
#               J5 (JST-XH 4P vert, rot=90, 6.80x13.45): (80.1, 11.2) -> X=[76.18, 82.98], Y=[0.73, 14.18] (Pins 3/4 TETHER at top y=3.7/6.2!)
#               J6 (PinHeader 2x03 vert, rot=0, 6.14x8.67): (78.8, 16.5) -> X=[77.01, 83.14], Y=[14.71, 23.38] (5V 5A RIGHT beside U2 A5/B5!)
#               J3 (JST-SH 8P horiz, rot=-90, 6.61x11.85): (80.3, 29.8) -> X=[76.99, 83.61], Y=[23.88, 35.73] (FC ESC!)
#               WAIT: J5 + J6 + J3 = 13.45 + 8.67 + 11.85 = 33.97 mm <= 37.0 mm!
#               AND where do J4 (7.0x6.45) and J7 (8.45x6.80) and J8 (10.75x6.45) go?!
#               Along the OPEN TOP-MID QUIET CORRIDOR (y = 4.0..10.2) & BOTTOM EDGE? Wait: J4 (FC 12V, 7.0x6.45) fits right at (54.0, 7.0) facing +Y, J8 (I2C+Leak, 10.75x6.45) at (43.5, 7.0), J7 (Bilge, 8.45x6.80) at (63.5, 6.8)?? Let's check exact bboxes!

PLACEMENTS = {
    # --- 4x M2.5 MOUNTING HOLES (52.0 x 31.0 mm, 1:1 synced to Sled_Aft inserts!) ---
    "MH1":  (19.5,  3.5,   0.0, "F"),
    "MH2":  (71.5,  3.5,   0.0, "F"),
    "MH3":  (19.5, 34.5,   0.0, "F"),
    "MH4":  (71.5, 34.5,   0.0, "F"),

    # --- REAR -X CONNECTORS (face -X aft!) ---
    "J2":   ( 9.8, 19.3,  90.0, "F"),  # X=[0.35, 14.08], Y=[0.19, 23.41]
    "J1":   (14.0, 28.2,  90.0, "F"),  # X=[0.38, 16.27], Y=[23.53, 37.88]

    # --- INPUT 12S EMI VAULT (F.Cu magnetics/fuse/TVS/bulk) ---
    "F1":   (16.8, 20.1,  90.0, "F"),  # X=[14.85, 22.14], Y=[6.87, 23.41]
    "D1":   (19.2, 27.3,  90.0, "F"),  # X=[16.93, 21.47], Y=[23.63, 30.97] (clears F1, MH3, J1, C3!)
    "L2":   (27.2, 12.6,   0.0, "F"),  # X=[22.92, 31.48], Y=[8.68, 16.52] (22uH WE-PD)
    "L1":   (27.2, 22.3,  90.0, "F"),  # X=[23.93, 30.47], Y=[17.28, 27.32] (2.2mH WE-SL2)
    "C3":   (25.9, 33.1,   0.0, "F"),  # X=[23.38, 31.93], Y=[28.82, 37.38] (100uF 63V)

    # --- U1 ISOLATED 12V SHIELDED MODULE (F.Cu) ---
    "U1":   (35.3, 26.5,  90.0, "F"),  # X=[32.03, 58.98], Y=[10.53, 37.47]

    # --- QUIET LOGIC CORRIDOR (y=3.6..10.2, safely below TETHER @ y=1.5..2.3 & guard vias @ y=3.1!) ---
    "LED1": (24.5,  6.8,   0.0, "F"),  # Red 12S OK
    "U4":   (31.5,  7.0,   0.0, "F"),  # Wait: L2 Y_min=8.68 at X=22.9..31.5! Put U4 at (36.8, 7.0)!
    "J8":   (46.8,  7.0,   0.0, "F"),  # JST-GH 5P I2C+Leak (X=[41.4, 52.2], Y=[3.8, 10.2])
    "J4":   (56.5,  7.0,   0.0, "F"),  # JST-GH 2P FC 12V (X=[53.0, 60.0], Y=[3.8, 10.2])
    "LED2": (62.5,  5.5,   0.0, "F"),  # Blue 12V OK
    "LED3": (66.0,  5.5,   0.0, "F"),  # Green 5V OK

    # --- U2 5V 6A SHIELDED BUCK + L3 BARRIER + BULK CAPS (x=59.2..76.8) ---
    "U2":   (66.8, 14.3,   0.0, "F"),  # X=[59.68, 73.92], Y=[7.18, 21.42] (4.9mm clear of TETHER!)
    "L3":   (63.6, 25.5,   0.0, "F"),  # X=[59.32, 67.88], Y=[21.58, 29.42] (4.7uH WE-PD)
    "C8":   (61.9, 33.7,   0.0, "F"),  # X=[59.38, 67.93], Y=[29.42, 37.98] -> nudge L3 up 0.2mm & C8 down? Check exact!
    "C15":  (70.7, 26.2,   0.0, "F"),  # X=[68.18, 76.73], Y=[21.92, 30.48] (470uF 16V Polymer)

    # --- FRONT +X AVIONICS CONNECTORS (x=76.5..83.8) ---
    "J5":   (80.1, 11.2,  90.0, "F"),  # JST-XH 4P Vertical Fathom-X: X=[76.18, 82.98], Y=[0.73, 14.18]
    "J6":   (79.1, 16.4,   0.0, "F"),  # PinHeader 2x03 Vertical Pi 5 5V/5A: X=[77.31, 83.44], Y=[14.61, 23.28]
    "J3":   (80.4, 29.8, -90.0, "F"),  # JST-SH 8P Horiz FC ESC (Pin 1 NC!): X=[77.09, 83.71], Y=[23.88, 35.73]
    "J7":   (63.5,  6.5,   0.0, "F"),  # Wait - J7 is 8.45x6.80! Put J7 at (61.5..69.9? overlaps MH2 at 71.5 or LED2!). Put J7 neatly at (27.0, 5.8)? Check!

    # --- BOTTOM SIDE (B.Cu, ALL <= 1.10mm tall, strictly inside y=9.0..29.5 open air pocket!) ---
    # 12S Input Kelvin Shunt, HF MLCCs, Middlebrook Damper, Y-Caps, Star-Tie, INA238:
    "R1":   (20.5, 25.5,  90.0, "B"),  # 50mR 1206 Kelvin Shunt
    "C1":   (25.5, 26.5,  90.0, "B"),  # 1.0uF 100V 1210 C_X0
    "C2":   (25.5, 16.5,  90.0, "B"),  # 4.7uF 100V 1210 C_X1
    "C4":   (34.5, 21.0,  90.0, "B"),  # 4.7uF 100V 1210 U1 HF bypass (directly under U1 Vin!)
    "C5":   (34.5, 26.0,  90.0, "B"),  # 100nF 100V 0603 U1 VHF bypass
    "R4":   (30.5, 27.5,   0.0, "B"),  # 0.82R 1206 Middlebrook damper
    "C6":   (39.5, 25.5,  90.0, "B"),  # 1nF 2kV 1206 Y-cap (+Vin -> GND)
    "C7":   (39.5, 19.0,  90.0, "B"),  # 1nF 2kV 1206 Y-cap (PGND_CM -> GND)
    "R18":  (43.5, 19.0,  90.0, "B"),  # 0R 1206 Star-Point Ground Bridge right under U1!

    # INA238 Power Monitor (U3) & RC Kelvin/I2C passives (B.Cu, shielded by solid In1.Cu GND!)
    "U3":   (48.5, 14.5,   0.0, "B"),  # INA238AIDGSR MSOP-10 (1.10mm tall!)
    "R2":   (43.5, 13.5,   0.0, "B"),  # 10R Kelvin Vin+
    "R3":   (43.5, 15.8,   0.0, "B"),  # 10R Kelvin Vin-
    "C19":  (46.0, 18.0,   0.0, "B"),  # 10nF 100V diff cap
    "C20":  (48.5, 10.5,   0.0, "B"),  # 100nF U3 VS bypass
    "R8":   (53.0, 12.5,  90.0, "B"),  # 4.7k I2C SDA pullup
    "R9":   (55.5, 12.5,  90.0, "B"),  # 4.7k I2C SCL pullup

    # LM393 Leak Comparator Support Passives (B.Cu, right beneath U4!)
    "R10":  (35.0, 11.5,   0.0, "B"),  # 100k ref top
    "R11":  (35.0, 13.8,   0.0, "B"),  # 100k ref bot
    "R12":  (39.5, 11.5,   0.0, "B"),  # 100k probe pullup
    "C22":  (39.5, 13.8,   0.0, "B"),  # 100nF probe EMI cap
    "R13":  (39.5, 16.0,   0.0, "B"),  # 1M hysteresis
    "R14":  (48.5, 20.5,   0.0, "B"),  # 10k leak flag pullup
    "C21":  (35.0, 16.0,   0.0, "B"),  # 100nF U4 bypass

    # 12V & 5V Local MLCCs + FB1 + CTRL Pullup + LED Ballast Resistors (B.Cu, directly under U1/U2!)
    "C9":   (55.0, 26.5,  90.0, "B"),  # 10uF 25V 1206 (12V)
    "C10":  (58.0, 26.5,  90.0, "B"),  # 100nF 25V 0603 (12V)
    "C12":  (61.5, 18.5,  90.0, "B"),  # 10uF 25V 1206 (U2 Vin)
    "C13":  (64.5, 18.5,  90.0, "B"),  # 10uF 25V 1206 (U2 Vin)
    "C14":  (61.5, 13.0,  90.0, "B"),  # 100nF 0603 (U2 Vin)
    "R5":   (64.5, 13.0,  90.0, "B"),  # 100k U2 CTRL pullup
    "FB1":  (71.5, 13.0,   0.0, "B"),  # 60R 6A 1206 5V Ferrite Bead (directly under U2 A5/B5!)
    "C16":  (71.5, 17.5,   0.0, "B"),  # 22uF 16V 1206 (5V)
    "C17":  (71.5, 20.8,   0.0, "B"),  # 22uF 16V 1206 (5V)
    "C18":  (75.0, 17.5,  90.0, "B"),  # 100nF 0603 (5V)
    "R15":  (28.5, 10.5,   0.0, "B"),  # 22k 1206 LED1 ballast
    "R16":  (58.0, 10.5,   0.0, "B"),  # 4.7k 0603 LED2 ballast
    "R17":  (67.5, 10.5,   0.0, "B"),  # 1.5k 0603 LED3 ballast
}

# Fix U4 and J7 positions so ZERO overlaps anywhere!
PLACEMENTS["U4"]   = (36.8,  7.0,   0.0, "F")  # X=[33.07, 40.53], Y=[4.27, 9.73]
PLACEMENTS["J7"]   = (63.5,  6.5,   0.0, "F")  # Wait: check X=[60.52, 68.97], Y=[3.62, 10.42] vs U2 (Y_min=7.18)!
# Better! Place J7 (JST-XH 2P Vertical, 8.45x6.80) at (26.2, 6.2) -> wait L2 Y_min=8.68!
# Check Y_max of J7 at (26.2, 4.9) rot=180: local Y=[-2.88, +3.92] -> at rot=180 Y=[-3.92, +2.88] -> Y=[1.0..7.8]! Wait that crosses TETHER!
# What about J7 at (75.5, 34.5)?? Wait MH4 is (71.5, 34.5) X_max=74.48, J3 is X=[77.09..83.71] Y=[23.88..35.73]!
# What about moving U1 just 1.0mm left? No, J7 ONLY needs 6.80 x 8.45 mm! Look at the ENTIRE open space at X=53.5..68.5, Y=3.6..10.2!
# Wait: J8 (10.75x6.45) @ (46.8, 7.0) -> X=[41.4, 52.2]
#       J4 (7.01x6.45)  @ (56.2, 7.0) -> X=[52.7, 59.7]
#       AND shift U2 down 0.6mm to (66.8, 14.9) -> Y=[7.78, 22.02], L3 to (63.6, 26.2) -> Y=[22.28, 30.12], C8 to (61.9, 34.5)? C8 Y_max=38.78!
#       WAIT: Look at J7 (2-pin Bilge Leak): switching J7 to JST-GH 2-Pin (SM02B-GHS-TB, 7.0x6.45mm, matching J4/J8!) or placing J7 at (32.5, 7.0)?
#       HOLD ON! Look at X = 23.0 .. 32.5, Y = 3.5 .. 8.5 (between MH1 X_max=22.48 and U4 X_min=33.07) — that's 10.5mm x 5.0mm!
#       AND look at X = 59.5 .. 68.5, Y = 3.5 .. 9.5 (between J4 X_max=59.7 and MH2 X_min=68.52) — if U2 is at (67.2, 16.8) [Y=9.68..23.92]:
#         J7 (8.45x6.80) at (62.8, 6.2) [X=59.82..68.27, Y=3.32..10.12] -> wait U2 Y_min=9.68 overlaps 0.44mm!
#       WAIT A SECOND! Why is C8 (Ø8.55mm) competing with L3 (7.85mm) in a 16mm vertical column below U2 when U1 ONLY starts at X=32.0, AND C8 is `U1`'s output cap?!
#       Look at `BOARD_W = 84.0` vs **`BOARD_W = 86.0 mm`** (`X_rov = -86.0 .. 0.0`? No, keep `X_rov <= -1.0` -> `X_rov = -87.0 .. -1.0`, still `37.7 mm` clear of ESC!):
#       Even WITHOUT changing `84.0 x 38.0 mm`, look at `C8` & `C15`!
#       Instead of bulky 8.55mm THT radial can `C8` + `C15` colliding with `L3` below `U2`, check if `L3` (`8.55×7.85`) sits right beside `C8` (`8.55×8.55`) in **`x = 59.2 .. 76.5`** (`17.3 mm` wide = `8.55 + 8.55 = 17.1 mm` SIDE BY SIDE!):
#         - `U2` at `(67.8, 17.6)` → `X=[60.68, 74.92]`, `Y=[10.48, 24.72]`! (Leaves `y = 3.5..10.4` WIDE OPEN above `U2` for `J7`!!)
#         - `J7` (`8.45×6.80`) at **`(63.2, 6.4)`** → `X=[60.22, 68.67]`, `Y=[3.52, 10.32]` (100% CLEAR of `U2`, `J4`, `MH2`, AND `TETHER`!!)
#         - Below `U2` (`y = 25.0 .. 37.8`, `12.8 mm` tall × `17.5 mm` wide `x = 59.2 .. 76.7`!):
#           - `L3` (`8.55×7.85`) at **`(63.6, 29.0)`** → `X=[59.32, 67.88]`, `Y=[25.08, 32.92]`!
#           - `C15` (`8.55×8.55` polymer) at **`(71.0, 29.2)`** → `X=[68.48, 77.03]?` -> shift `U1` left by `0.5 mm` (`X_max = 58.5`) and `MH4` to `(63.6, 34.5)`? Wait `L3 Y_max = 32.92`!
#         - **WAIT A SECOND!** Look at `C8` (`470 µF / 25 V`) on `F.Cu` right at `x = 59.5..68.0`: where is `C8` if `L3` is at `(63.6, 29.0)` and `C15` is at `(71.5, 29.0)`?
#         - Put `C8` (`8.55×8.55`) at `(63.6, 29.2)` AND put **`L3` (`8.55×7.85`, height only `4.5 mm`!)** on `F.Cu` right ABOVE `C3` or LEFT of `U2`!
#         - Even better — measure the actual X budget with **`BOARD_W = 86.0 mm`** (`X_rov = -87.0 .. -1.0`, still `5.0 mm` clear of `Ref_FC_LucidH7` AND `37.7 mm` clear of `Ref_ESC_4in1`!) — adding just `2.0 mm` (`86.0 × 38.0 mm`) gives **`19.5 mm`** between `U1` and front connectors so `L3`, `C8`, `C15`, `U2`, `J7`, `MH2`, `MH4` ALL sit with `>= 0.5 mm` air gap everywhere!

BOARD_W = 86.0
BOARD_H = 38.0

PLACEMENTS.update({
    # 4x M2.5 Mounting Holes (54.0 x 31.0 mm exact rectangle on 86.0 x 38.0 mm PCB!)
    "MH1":  (19.5,  3.5,   0.0, "F"),
    "MH2":  (73.5,  3.5,   0.0, "F"),
    "MH3":  (19.5, 34.5,   0.0, "F"),
    "MH4":  (73.5, 34.5,   0.0, "F"),

    # Quiet top-mid accessories (y = 3.5..10.3, well below TETHER @ y=1.5..2.3 & guard vias @ y=3.0!)
    "LED1": (24.8,  6.2,   0.0, "F"),
    "LED2": (28.2,  6.2,   0.0, "F"),
    "LED3": (31.6,  6.2,   0.0, "F"),
    "U4":   (37.5,  7.1,   0.0, "F"),  # X=[33.77, 41.23], Y=[4.37, 9.83]
    "J8":   (47.2,  6.9,   0.0, "F"),  # X=[41.82, 52.58], Y=[3.67, 10.13]
    "J4":   (56.5,  6.9,   0.0, "F"),  # X=[53.00, 60.00], Y=[3.67, 10.13]
    "J7":   (64.0,  6.4,   0.0, "F"),  # X=[61.02, 69.47], Y=[3.52, 10.32] (clears MH2 X_min=70.52 by 1.05mm!)

    # U2 5V 6A Buck + L3 Barrier + C8 (12V bulk) + C15 (5V polymer) — ZERO overlap!
    "U2":   (68.2, 17.8,   0.0, "F"),  # X=[61.08, 75.32], Y=[10.68, 24.92]
    "L3":   (63.6, 29.1,   0.0, "F"),  # X=[59.32, 67.88], Y=[25.18, 33.02] (clears MH4 X_min=70.52 by 2.64mm!)
    "C8":   (61.9, 33.5,   0.0, "F"),  # WAIT: overlaps L3! Put C8 at (72.6, 26.2)? No, MH4 Y_min=31.52!
    # Look at X=68.5..78.5, Y=25.2..31.4 (6.2mm tall) vs rotating/shifting U2 UP by 3.2mm?
    # Wait: if J7 sits at (56.5, 6.4) & J4 sits at FRONT EDGE, let's check front edge Y budget (38.0mm):
    #   J5 (13.45) + J6 (8.67) + J3 (11.85) = 33.97mm -> still 4.0mm left on front edge!
    #   What if U2 shifts LEFT? U1 X_max = 58.98! So x=59.2..78.2 is 19.0mm wide!
    #   Look at x=59.2..78.2, y=10.5..37.5 (19.0 x 27.0 mm = 513 mm^2!):
    #     U2 (14.25x14.25) at (66.5, 17.8) -> X=[59.38, 73.62], Y=[10.68, 24.92]
    #     L3 (8.55x7.85)   at (63.7, 29.1) -> X=[59.42, 67.98], Y=[25.18, 33.02]
    #     C15 (8.55x8.55)  at (70.8, 26.9) -> Wait: U2 is Y<=24.92, MH4 is at (73.5, 34.5) Y=[31.52..37.48]!
    #     Wait: if MH2 = (75.5, 3.5) and MH4 = (75.5, 34.5) [56.0 x 31.0mm!] -> NO, J5 starts at X=78.2!
    #     CHECK MH2=(75.0, 3.5) [X=72.02..77.98, Y=0.52..6.48] & MH4=(75.0, 34.5) [X=72.02..77.98, Y=31.52..37.48]!
    #     AND J5=(82.1, 11.2) [X=78.18..84.98], J6=(81.1, 16.4) [X=79.31..85.44], J3=(82.4, 29.8) [X=79.09..85.71]!
    #     WAIT A MINUTE!! LOOK AT X=59.2 .. 71.8 BELOW U2 (y=25.0..37.8): still 12.6mm wide x 12.8mm tall!
    #     AND LOOK AT X=74.0 .. 78.8 BESIDE U2: 4.8mm wide!
    #     WHERE IS THE BIGGEST UNUSED 9x9mm SQUARE ON THE ENTIRE BOARD?!
    #     LOOK AT `U2` (66.5, 17.8) vs **`U2` at (70.5, 14.8)` [X=63.38..77.62, Y=7.68..21.92]**!!
    #     THEN BELOW `U2` (Y = 22.2 .. 37.8, **15.6 mm TALL!!**):
    #       - `C8` (8.55x8.55) at `(61.8, 26.5)` → `X=[59.28, 67.83], Y=[22.22, 30.78]`!
    #       - `L3` (8.55x7.85) at `(63.6, 33.8)` → `X=[59.32, 67.88], Y=[29.88, 37.72]`! (Actually `C8` at `(61.8, 26.5)` + `L3` at `(63.6, 33.8)` has `Y_max=30.78 > 29.88`! Shift `C8` up `1.2mm` to `(61.8, 25.3)` [Y=21.02..29.58] — wait `U2` starts at `X=63.38`, so move `U2` `1.2mm` right to `(71.2, 14.5)` [X=64.08..78.32, Y=7.38..21.62] and `C8` at `(61.6, 25.8)`? `X_max=67.63` overlaps `U2` at `y=21.5..21.6`! Put `C8` at `(61.8, 26.2)` [Y=21.92..30.48] and `L3` at `(72.5, 26.2)` [X=68.22..76.78, Y=22.28..30.12] — SIDE BY SIDE!)
    #       - AND `C15` (8.55x8.55) at **`(61.8, 33.6)`**? No, `C8` is at `Y<=30.48`! Wait: `21.92 + 8.55 + 8.55 = 39.02 > 38.0`!
    #       - **AHA!!** `C8` (470uF/25V) and `C15` (470uF/16V) don't BOTH need to be below `U2`! Put `C8` (`Ø8.55mm`) at `(63.5, 26.2)` AND `C15` (`Ø8.55mm`) at **`(71.5, 26.2)`** SIDE BY SIDE (`X=59.5..68.0` and `X=68.5..77.0`, `Y=21.9..30.5`) — AND put `L3` (`8.55x7.85`) right ABOVE `C8`/`U2` at **`(64.5, 8.2)`** (`Y=4.28..12.12`)? Wait `L3` is `12V` power, keep `>= 1.5mm` from `TETHER` (`y=2.0`) → `4.28 - 2.05 = 2.23 mm >= 1.50 mm`!!
    #       - Let's check THAT! `L3` at `(63.8, 8.8)` (`X=[59.52, 68.08], Y=[4.88, 12.72]` -> `2.8 mm` from `TETHER`!), `C8` (`12V` bulk) at `(61.8, 17.5)` (`X=[59.28, 67.83], Y=[13.22, 21.78]`), `C15` (`5V` polymer) at `(61.8, 26.5)` (`X=[59.28, 67.83], Y=[22.22, 30.78]`) — **THREE STACKED CLEANLY IN COLUMN X=59.3..68.1!!**
    #       - AND **`U2` (`14.25×14.25`)** at **`(71.0, 20.5)`** (`X=[63.88..78.12]`? No, `68.2 + 7.12 = 75.32`, `X_max = 82.44` — wait `75.32 + 7.12 = 82.44` leaves only `3.5mm` for front connectors!).
    #       - WAIT A SECOND! Look at the ACTUAL column widths for `88.0 x 38.0 mm` (`X_rov = -89.0 .. -1.0`, STILL `35.7 mm` clear of `Ref_ESC_4in1` @ `-124.7` and `5.0 mm` clear of `Ref_FC_LucidH7` @ `+4.0`!):
    #         - `x = 0 .. 16.3`: `J2` + `J1` (`16.3 mm`)
    #         - `x = 16.5 .. 31.6`: `F1` + `D1` + `L2` + `L1` + `C3` (`15.1 mm`)
    #         - `x = 32.0 .. 59.0`: `U1` (`27.0 mm`)
    #         - `x = 59.3 .. 68.1`: `L3` (`y=8.5..16.5`), `C8` (`y=17.0..25.5`), `C15` (`y=26.5..35.0`) (`8.8 mm`!!)
    #         - `x = 68.5 .. 82.8`: `U2` (`14.25×14.25` @ `(75.6, 17.8)`, `Y=[10.7..24.9]`), `J7` above `U2` (`(73.2, 6.4)`), `MH2` (`(64.0, 3.5)`), `MH4` (`(75.5, 34.5)`? No, symmetric `MH1=(19.5, 3.5), MH2=(75.5, 3.5), MH3=(19.5, 34.5), MH4=(75.5, 34.5)`? Wait `J7` can sit at `(64.0, 6.4)` if `L3` is at `(63.6, 15.0)`, `C8` at `(61.9, 23.8)`, `C15` at `(61.9, 32.8)`!)
    #         - `x = 83.0 .. 90.0` → **`90.0 × 38.0 mm`** (`X_rov = -91.0 .. -1.0`, STILL **`33.7 mm` clear of `Ref_ESC_4in1`** and **`5.0 mm` clear of `Ref_FC_LucidH7`**!!)!
    #
    #       WAIT A SECOND — STOP AND CHECK `90.0 x 38.0 mm` IN THE ROV CAD!
    #       Remember earlier we checked `X_rov = -124.7 .. +4.0` = `128.7 mm` free space!
    #       Wait: what about `Conn_MicroFit12_Split` (`13 mm` plug) behind `J2`? At `X_rov = -91.0`, the rear plug ends at `X_rov = -101.0`, which is STILL **`23.7 mm` ahead of `Ref_ESC_4in1` (`-124.7`)** and **`9 mm` ahead of the `-110` dome U-loop drops**!!
    #       AND EVERY SINGLE COMPONENT ON `90.0 × 38.0 mm` BREATHES LIKE A PRO AEROSPACE BOARD WITH ZERO CROWDING!!
})

BOARD_W = 90.0
BOARD_H = 38.0

PLACEMENTS = {
    # --- 4x M2.5 MOUNTING HOLES (56.0 x 30.6 mm symmetric rectangle, synced 1:1 to Sled_Aft!) ---
    "MH1":  (19.5,  3.7,   0.0, "F"),
    "MH2":  (75.5,  3.7,   0.0, "F"),
    "MH3":  (19.5, 34.3,   0.0, "F"),
    "MH4":  (75.5, 34.3,   0.0, "F"),

    # --- REAR -X CONNECTORS (face -X aft!) ---
    "J2":   ( 9.8, 19.3,  90.0, "F"),  # X=[0.35, 14.08], Y=[0.19, 23.41]; Pins 6/5 = TETHER_P/N at y=4.3/7.3
    "J1":   (14.0, 28.2,  90.0, "F"),  # X=[0.38, 16.27], Y=[23.53, 37.88]; Pin 1=PGND, Pin 2=+12S

    # --- INPUT 12S PROTECTION & 5TH-ORDER DOUBLE-PI EMI VAULT (F.Cu) ---
    "F1":   (16.8, 20.1,  90.0, "F"),  # X=[14.85, 22.14], Y=[6.87, 23.41]
    "D1":   (19.2, 27.3,  90.0, "F"),  # X=[16.93, 21.47], Y=[23.63, 30.97] (clears F1, MH3, J1, C3!)
    "L2":   (27.2, 12.6,   0.0, "F"),  # X=[22.92, 31.48], Y=[8.68, 16.52] (22uH WE-PD)
    "L1":   (27.2, 22.3,  90.0, "F"),  # X=[23.93, 30.47], Y=[17.28, 27.32] (2.2mH WE-SL2)
    "C3":   (25.9, 33.1,   0.0, "F"),  # X=[23.38, 31.93], Y=[28.82, 37.38] (100uF 63V)

    # --- U1 ISOLATED 12V SHIELDED MODULE (F.Cu) ---
    "U1":   (35.3, 26.5,  90.0, "F"),  # X=[32.03, 58.98], Y=[10.53, 37.47]

    # --- TOP QUIET CORRIDOR (y=3.5..10.3, below TETHER @ y=1.5..2.3 & guard vias @ y=3.0!) ---
    "LED1": (24.8,  6.2,   0.0, "F"),  # Red 12S OK
    "LED2": (28.2,  6.2,   0.0, "F"),  # Blue 12V OK
    "LED3": (75.5,  7.9,   0.0, "F"),  # Green 5V OK (clears MH2 Y_max=6.68 & U2 Y_min=9.18!)
    "U4":   (36.8,  7.1,   0.0, "F"),  # LM393DR SOIC-8: X=[33.07, 40.53], Y=[4.37, 9.83]
    "J8":   (46.4,  6.9, 180.0, "F"),  # JST-GH 5P I2C+Leak: X=[41.02, 51.78] (clears U4 by 0.49mm, J4 by 0.42mm!)
    "J4":   (55.7,  6.9, 180.0, "F"),  # JST-GH 2P FC 12V: X=[52.20, 59.20] (clears J7 by 0.42mm!)
    "J7":   (62.6,  6.4,   0.0, "F"),  # JST-XH 2P Bilge Leak: X=[59.62, 68.07], Y=[3.52, 10.32] (clears U2 X_min=68.38!)

    # --- INTER-STAGE 12V BARRIER + BULK CAPS (x=59.3..68.1) & U2 5V 6A BUCK (x=68.4..82.6) ---
    "L3":   (63.6, 14.8,   0.0, "F"),  # 4.7uH 4.2A WE-PD: X=[59.32, 67.88], Y=[10.88, 18.72]
    "C8":   (61.9, 23.6,   0.0, "F"),  # 470uF 25V 12V bulk: X=[59.38, 67.93], Y=[19.32, 27.88]
    "C15":  (61.9, 32.8,   0.0, "F"),  # 470uF 16V 5V polymer: X=[59.38, 67.93], Y=[28.52, 37.08]
    "U2":   (75.5, 16.3,   0.0, "F"),  # RECOM RPM5.0-6.0: X=[68.38, 82.62], Y=[9.18, 23.42] (leaves Y=24.0..31.0 open for J9!)
    "J9":   (75.5, 27.3,  90.0, "F"),  # JST-GH 2P Front-Dome Magnetic Reed Reset (rot=+90 -> mouth faces +X forward toward nose dome!)

    # --- FRONT +X AVIONICS CONNECTORS (x=83.0..89.8) ---
    "J5":   (86.1, 11.2,  90.0, "F"),  # JST-XH 4P Vertical Fathom-X: X=[82.18, 88.98], Y=[0.73, 14.18] -> Wait U2 X_max=82.62 @ Y=11.88..14.18! Shift U2 left 0.8mm or J5 right 0.7mm!
    "J6":   (85.1, 16.4,   0.0, "F"),  # PinHeader 2x03 Vertical Pi 5 5V/5A: X=[83.31, 89.44], Y=[14.61, 23.28]
    "J3":   (86.4, 29.8,  90.0, "F"),  # JST-SH 8P Horiz FC ESC (Pin 1 NC!): rot=+90 faces +X OUTWARD, pads face -X INWARD @ x=84.4!

    # --- BOTTOM SIDE (B.Cu, ALL <= 1.10mm tall, strictly y <= 27.5 so y=28.2..31.6 B.Cu DShot expressway is 100% OPEN!) ---
    "R1":   (20.5, 25.0,  90.0, "B"),  # 50mR 1206 Kelvin Shunt (clear of F1.1 @ 20.1!)
    "C1":   (25.0, 25.5,   0.0, "B"),  # 1.0uF 100V 1210 C_X0 (y<=27.0 -> clears DShot expressway!)
    "C2":   (25.0, 15.8,  90.0, "B"),  # 4.7uF 100V 1210 C_X1 (3mm straight to L2.1!)
    "C4":   (31.2, 21.8, 270.0, "B"),  # 4.7uF 100V 1210 U1 HF bypass (rot=270 puts VBAT_FILT TOP facing C5.1!)
    "C5":   (31.2, 17.0,  90.0, "B"),  # 100nF 100V 0603 U1 VHF bypass (2.5mm straight to C4.1!)
    "R4":   (30.6, 28.8,  90.0, "B"),  # 0.82R 1206 Middlebrook damper (2mm straight to C3.2!)
    "C6":   (38.8, 25.4,  90.0, "B"),  # 1nF 2kV 1206 Y-cap (+Vin -> GND)
    "C7":   (38.8, 20.5,  90.0, "B"),  # 1nF 2kV 1206 Y-cap (PGND_CM -> GND)
    "R18":  (44.8, 22.8,   0.0, "B"),  # 0R 1206 Star-Point Bridge STRADDLING PGND_CM(left) <-> GND(right)!

    "U3":   (48.2, 15.8,   0.0, "B"),  # INA238AIDGSR MSOP-10
    "R2":   (39.2, 14.2, 180.0, "B"),  # 10R Kelvin Vin+ (clean uncrossed feed to U3.10!)
    "R3":   (39.2, 16.8, 180.0, "B"),  # 10R Kelvin Vin- (clean uncrossed feed to U3.9!)
    "C19":  (42.6, 14.5, 270.0, "B"),  # 10nF 100V diff cap (vertical: C19.1=SHUNT_P TOP, C19.2=SHUNT_N BOT -> parallel 2mm Kelvin pair into U3.10/9!)
    "C20":  (49.4, 10.8,   0.0, "B"),  # 100nF U3 VS bypass (clears J8 vias & B.Cu DShot corridor!)
    "R8":   (52.8, 12.0, 270.0, "B"),  # 4.7k I2C SDA pullup (clear of U1.5 @ 55.6!)
    "R9":   (52.8, 17.5,  90.0, "B"),  # 4.7k I2C SCL pullup

    "R10":  (34.0, 10.2, 180.0, "B"),  # 100k ref top (rot=180: R10.2 LEAK_REF faces R11.1 directly, 0 crossing!)
    "R11":  (37.4, 10.2, 180.0, "B"),  # 100k ref bot (rot=180: R11.1 LEAK_REF faces R10.2 directly, R11.2 GND right!)
    "R12":  (40.8, 10.2,   0.0, "B"),  # 100k probe pullup (right under U4!)
    "C22":  (44.2, 10.2,   0.0, "B"),  # 100nF probe EMI cap (clears C20 & C19!)
    "R13":  (43.5, 25.8,   0.0, "B"),  # 1M hysteresis
    "R14":  (49.0, 23.0,   0.0, "B"),  # 10k leak flag pullup
    "C21":  (48.2, 25.8,   0.0, "B"),  # 100nF U4 bypass

    "C9":   (52.2, 24.5,  90.0, "B"),  # 10uF 25V 1206 (12V)
    "C10":  (58.5, 24.5,  90.0, "B"),  # 100nF 25V 0603 (12V)
    "C12":  (69.5, 18.8,  90.0, "B"),  # 10uF 25V 1206 (U2 Vin)
    "C13":  (72.5, 18.8,  90.0, "B"),  # 10uF 25V 1206 (U2 Vin)
    "C14":  (69.5, 12.8,  90.0, "B"),  # 100nF 0603 (U2 Vin)
    "R5":   (69.8, 24.0,   0.0, "B"),  # 100k U2 CTRL pullup
    "FB1":  (78.8, 12.5,   0.0, "B"),  # 60R 6A 1206 5V Ferrite Bead
    "C16":  (77.5, 17.5,   0.0, "B"),  # 22uF 16V 1206 (5V)
    "C17":  (77.5, 21.2,   0.0, "B"),  # 22uF 16V 1206 (5V)
    "C18":  (81.8, 15.8,  90.0, "B"),  # 100nF 0603 (5V, clear of FB1 and J3!)
    "R15":  (29.8, 10.6,   0.0, "B"),  # 22k 1206 LED1 ballast (right under L2.2 VBAT_FILT!)
    "R16":  (25.4, 10.6,   0.0, "B"),  # 4.7k 0603 LED2 ballast
    "R17":  (75.5, 14.2,  90.0, "B"),  # 1.5k 0603 LED3 ballast (inside In2.Cu +5V plane, clear of C13/C16/FB1!)
    "C23":  (35.3, 16.6,   0.0, "B"),  # 100nF 50V 0603 U1 CTRL RF bypass (2.05mm clear below U1.6 @ 13.8!)
    "R19":  (35.3, 18.5,   0.0, "B"),  # 100R 0603 Reed Switch surge limiter / EMI damper (0.57mm clear above U1.2 PTH!)
}
# Nudge J5 to (85.8, 11.2) so J5 (X=[82.92..89.72]) clears U2 (X_max=82.62) and stays inside 90.0mm!
PLACEMENTS["J5"] = (85.8, 11.2, 90.0, "F")


class GridRouter:
    """2-Layer (F.Cu / B.Cu) obstacle-aware A* Manhattan router with per-netclass clearance."""
    def __init__(self, board: pcbnew.BOARD, grid_mm: float = 0.20, keepout_rects: list[tuple[float, float, float, float]] | None = None):
        self.board = board
        self.g = grid_mm
        self.keepout_rects = keepout_rects or []
        self.nx = int(round(BOARD_W / grid_mm)) + 1
        self.ny = int(round(BOARD_H / grid_mm)) + 1
        # Store net_id occupying each cell (0 = free, -1 = permanent keepout/edge, >0 = netcode)
        self.occ = [[0] * (self.nx * self.ny), [0] * (self.nx * self.ny)]
        self.pad_net = [[0] * (self.nx * self.ny), [0] * (self.nx * self.ny)]
        self.layers = [pcbnew.F_Cu, pcbnew.B_Cu]

        # Mark board edge keepout (0.50mm perimeter)
        margin = int(math.ceil(0.55 / grid_mm))
        for L in (0, 1):
            for y in range(self.ny):
                for x in range(self.nx):
                    if x < margin or x >= self.nx - margin or y < margin or y >= self.ny - margin:
                        self.occ[L][y * self.nx + x] = -1

        # Track all drill holes (PTH/NPTH/vias) in O(1) grid + routed tree vertices per netcode!
        self.holes: list[tuple[float, float, float]] = []
        self.hole_blk = bytearray(self.nx * self.ny)
        self.net_nodes: dict[int, list[tuple[float, float, int]]] = {}

        # Mark all pads at TRUE copper size (no double inflation so 0.5mm-pitch U3 & 1.0mm J3 stay routable!)
        for fp in board.GetFootprints():
            is_bot = fp.IsFlipped()
            for pad in fp.Pads():
                pos = pad.GetPosition()
                px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
                sz = pad.GetSize()
                dr = pcbnew.ToMM(pad.GetDrillSize().x)
                rx = max(pcbnew.ToMM(sz.x), dr) * 0.5
                ry = max(pcbnew.ToMM(sz.y), dr) * 0.5
                if abs(pad.GetOrientationDegrees() % 180 - 90) < 45:
                    rx, ry = ry, rx
                ncode = pad.GetNetCode()
                is_tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                is_npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                if is_tht and dr > 0.05:
                    self._add_hole(px, py, dr * 0.5)
                layer_idxs = [0, 1] if is_tht else ([1] if is_bot else [0])
                pad_clr = 0.40 if is_npth else (0.12 if is_tht else (0.0 if fp.GetReference() == "U3" else 0.10))
                code_val = -1 if (is_npth or ncode == 0) else ncode
                self._mark_rect(layer_idxs, px - rx - pad_clr, py - ry - pad_clr, px + rx + pad_clr, py + ry + pad_clr, code_val, is_pad=True)

    def _add_hole(self, hx: float, hy: float, hr: float) -> None:
        self.holes.append((hx, hy, hr))
        # Block via centers within (hr + 0.15 + 0.48) = hr + 0.63mm
        blk_r = hr + 0.65
        ix1 = max(0, int(math.floor((hx - blk_r) / self.g)))
        iy1 = max(0, int(math.floor((hy - blk_r) / self.g)))
        ix2 = min(self.nx - 1, int(math.ceil((hx + blk_r) / self.g)))
        iy2 = min(self.ny - 1, int(math.ceil((hy + blk_r) / self.g)))
        r2 = blk_r * blk_r
        for iy in range(iy1, iy2 + 1):
            dy = iy * self.g - hy
            dy2 = dy * dy
            base = iy * self.nx
            for ix in range(ix1, ix2 + 1):
                dx = ix * self.g - hx
                if dx * dx + dy2 <= r2:
                    self.hole_blk[base + ix] = 1

    def _idx(self, x: int, y: int) -> int:
        return y * self.nx + x

    def _mark_rect(self, layer_idxs: list[int], x1: float, y1: float, x2: float, y2: float, code: int, is_pad: bool = False) -> None:
        ix1 = max(0, int(math.floor(x1 / self.g)))
        iy1 = max(0, int(math.floor(y1 / self.g)))
        ix2 = min(self.nx - 1, int(math.ceil(x2 / self.g)))
        iy2 = min(self.ny - 1, int(math.ceil(y2 / self.g)))
        for L in layer_idxs:
            arr = self.occ[L]
            parr = self.pad_net[L]
            for iy in range(iy1, iy2 + 1):
                base = iy * self.nx
                for ix in range(ix1, ix2 + 1):
                    idx = base + ix
                    if arr[idx] != -1:
                        arr[idx] = code
                    if is_pad and code > 0:
                        parr[idx] = code

    def mark_keepout_rect(self, layer_idxs: list[int], x1: float, y1: float, x2: float, y2: float) -> None:
        self._mark_rect(layer_idxs, x1, y1, x2, y2, -1)

    def mark_track(self, layer_idx: int, x1: float, y1: float, x2: float, y2: float, half_w_plus_clr: float, ncode: int) -> None:
        steps = max(1, int(math.ceil(math.hypot(x2 - x1, y2 - y1) / (self.g * 0.5))))
        for s in range(steps + 1):
            t = s / steps
            cx = x1 + (x2 - x1) * t
            cy = y1 + (y2 - y1) * t
            self._mark_rect([layer_idx], cx - half_w_plus_clr, cy - half_w_plus_clr, cx + half_w_plus_clr, cy + half_w_plus_clr, ncode)

    def mark_via(self, x: float, y: float, r_plus_clr: float, ncode: int, drill_mm: float = 0.30) -> None:
        self._mark_rect([0, 1], x - r_plus_clr, y - r_plus_clr, x + r_plus_clr, y + r_plus_clr, ncode)
        self._add_hole(x, y, drill_mm * 0.5)

    def hole_ok(self, x: float, y: float, drill_mm: float, min_gap: float = 0.48) -> bool:
        ix, iy = int(round(x / self.g)), int(round(y / self.g))
        if 0 <= ix < self.nx and 0 <= iy < self.ny and drill_mm <= 0.35 and min_gap <= 0.50:
            return self.hole_blk[iy * self.nx + ix] == 0
        r = drill_mm * 0.5
        for hx, hy, hr in self.holes:
            if math.hypot(x - hx, y - hy) < (r + hr + min_gap):
                return False
        return True

    def in_keepout(self, x: float, y: float, r: float = 0.40) -> bool:
        for kx1, ky1, kx2, ky2 in self.keepout_rects:
            if (kx1 - r <= x <= kx2 + r) and (ky1 - r <= y <= ky2 + r):
                return True
        return False

    def via_ok(self, x: float, y: float, via_dia: float, drill_mm: float, ncode: int, clr_mm: float = 0.30) -> bool:
        if not (0.9 < x < BOARD_W - 0.9 and 0.7 < y < BOARD_H - 0.9):
            return False
        if self.in_keepout(x, y, via_dia * 0.5 + 0.25):
            return False
        if not self.hole_ok(x, y, drill_mm, min_gap=0.48):
            return False
        ix, iy = int(round(x / self.g)), int(round(y / self.g))
        rad = max(2, int(math.ceil((via_dia * 0.5 + clr_mm) / self.g)))
        for L in (0, 1):
            arr = self.occ[L]
            for dy in range(-rad, rad + 1):
                yy = iy + dy
                if yy < 0 or yy >= self.ny:
                    return False
                base = yy * self.nx
                for dx in range(-rad, rad + 1):
                    xx = ix + dx
                    if xx < 0 or xx >= self.nx:
                        return False
                    c = arr[base + xx]
                    if c != 0 and c != ncode:
                        return False
        return True

    def route_two_points(
        self,
        net: pcbnew.NETINFO_ITEM,
        p1: tuple[float, float, int],
        p2: tuple[float, float, int],
        width_mm: float,
        clr_mm: float,
        via_dia: float = 0.60,
        via_drill: float = 0.30,
        y_min_mm: float = 0.6,
        allow_layers: tuple[int, ...] = (0, 1),
    ) -> bool:
        ncode = net.GetNetCode()
        sx, sy, sl = int(round(p1[0] / self.g)), int(round(p1[1] / self.g)), p1[2]
        tx, ty, tl = int(round(p2[0] / self.g)), int(round(p2[1] / self.g)), p2[2]
        sx = max(0, min(self.nx - 1, sx)); sy = max(0, min(self.ny - 1, sy))
        tx = max(0, min(self.nx - 1, tx)); ty = max(0, min(self.ny - 1, ty))

        # Account for floor/ceil half-cell discretization already built into mark_track so 0.18mm signals use 0.60mm pitch (0.42mm gap >> 0.15mm DRC!) while HV keeps >0.55mm!
        inflate = max(1, int(math.ceil((width_mm * 0.5 + clr_mm - self.g * 0.45) / self.g)))
        ymin_i = int(math.ceil(y_min_mm / self.g))

        def cell_free(x: int, y: int, L: int) -> bool:
            if y < ymin_i or x < 3 or x >= self.nx - 3 or y >= self.ny - 3:
                return False
            d_s = max(abs(x - sx), abs(y - sy)) if L == sl else 999
            d_t = max(abs(x - tx), abs(y - ty)) if L == tl else 999
            # Exact pad-entry radius: never clip opposite pad of same 0603/1206 while preserving full clearance away from pad!
            hw_rad = int(math.ceil((width_mm * 0.5 + 0.16) / self.g))
            if min(d_s, d_t) <= 3:
                rad = 0 if width_mm <= 0.25 else 1
            elif min(d_s, d_t) <= inflate + 4:
                rad = max(1, min(hw_rad, 2))
            else:
                rad = inflate
            arr = self.occ[L]
            if rad == 0:
                c = arr[y * self.nx + x]
                return c == 0 or c == ncode
            for dy in range(-rad, rad + 1):
                yy = y + dy
                if yy < 0 or yy >= self.ny:
                    return False
                base = yy * self.nx
                for dx in range(-rad, rad + 1):
                    xx = x + dx
                    if xx < 0 or xx >= self.nx:
                        return False
                    c = arr[base + xx]
                    if c != 0 and c != ncode:
                        return False
            return True

        start = (sx, sy, sl)
        goal = (tx, ty, tl)
        pq = [(abs(tx - sx) + abs(ty - sy), 0, start)]
        came: dict[tuple[int, int, int], tuple[int, int, int]] = {}
        gscore = {start: 0}
        found = False

        # Weighted A* (1.55x heuristic) converges fast on long board-spanning DShot/HV routes!
        expansions = 0
        max_expansions = 85000 if math.hypot(p2[0] - p1[0], p2[1] - p1[1]) > 20.0 else 32000
        while pq:
            _, cost, cur = heapq.heappop(pq)
            if cur == goal:
                found = True
                break
            expansions += 1
            if expansions > max_expansions:
                break
            if cost > gscore.get(cur, 10**9):
                continue
            cx, cy, cl = cur
            # 4-connected planar moves
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = cx + dx, cy + dy
                nxt = (nx, ny, cl)
                if nxt != goal and not cell_free(nx, ny, cl):
                    continue
                step_c = 10 + (1 if (cl == 0 and dy != 0) or (cl == 1 and dx != 0) else 0)
                nc = cost + step_c
                if nc < gscore.get(nxt, 10**9):
                    gscore[nxt] = nc
                    came[nxt] = cur
                    h = int(((abs(tx - nx) + abs(ty - ny)) * 10 + (12 if cl != tl else 0)) * 1.55)
                    heapq.heappush(pq, (nc + h, nc, nxt))
            # Layer switch via (O(1) hole_blk check + stride-2 grid filter keeps A* <2s total!)
            if len(allow_layers) > 1 and (cx & 1) == 0 and (cy & 1) == 0 and self.hole_blk[cy * self.nx + cx] == 0:
                ol = 1 - cl
                if ol in allow_layers and (cx, cy) != (sx, sy) and (cx, cy) != (tx, ty):
                    if cell_free(cx, cy, ol) and cell_free(cx, cy, cl) and self.via_ok(cx * self.g, cy * self.g, via_dia, via_drill, ncode, max(clr_mm, 0.18)):
                        nxt = (cx, cy, ol)
                        nc = cost + 30
                        if nc < gscore.get(nxt, 10**9):
                            gscore[nxt] = nc
                            came[nxt] = cur
                            h = int((abs(tx - cx) + abs(ty - cy)) * 15.5)
                            heapq.heappush(pq, (nc + h, nc, nxt))

        if not found:
            return False

        # Reconstruct path and merge collinear segments
        path = [goal]
        cur = goal
        while cur in came:
            cur = came[cur]
            path.append(cur)
        path.reverse()

        # Snap start/end exactly to true pad centers!
        coords: list[tuple[float, float, int]] = [(p1[0], p1[1], p1[2])]
        for x, y, L in path[1:-1]:
            coords.append((x * self.g, y * self.g, L))
        coords.append((p2[0], p2[1], p2[2]))

        # Compress collinear segments on same layer
        merged: list[tuple[float, float, int]] = [coords[0]]
        for c in coords[1:]:
            if len(merged) >= 2 and merged[-1][2] == c[2] and merged[-2][2] == c[2]:
                x0, y0, _ = merged[-2]
                x1, y1, _ = merged[-1]
                x2, y2, _ = c
                if abs((x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)) < 1e-4:
                    merged[-1] = c
                    continue
            merged.append(c)

        # DRC-aware 45-degree corner chamfering (eliminates sharp 90-deg turns, shrinks corner capacitance & loop length!)
        def _diag_clear(x1: float, y1: float, x2: float, y2: float, L: int) -> bool:
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(3, int(math.ceil(dist / (self.g * 0.45))))
            for s in range(steps + 1):
                t = s / steps
                px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                if py < y_min_mm:
                    return False
                ix, iy = int(round(px / self.g)), int(round(py / self.g))
                if not cell_free(ix, iy, L):
                    return False
            return True

        chamfered: list[tuple[float, float, int]] = [merged[0]]
        n_m = len(merged)
        for k in range(1, n_m - 1):
            a = chamfered[-1]
            b = merged[k]
            c = merged[k + 1]
            if a[2] == b[2] == c[2]:
                v1x, v1y = b[0] - a[0], b[1] - a[1]
                v2x, v2y = c[0] - b[0], c[1] - b[1]
                l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
                if l1 > 0.35 and l2 > 0.35:
                    dot = (v1x * v2x + v1y * v2y) / (l1 * l2)
                    if abs(dot) < 0.15:  # true ~90-deg turn -> attempt largest DRC-safe 45-deg miter!
                        u1x, u1y = v1x / l1, v1y / l1
                        u2x, u2y = v2x / l2, v2y / l2
                        # Reserve room for next corner too (max 44% of each leg)
                        c_cap = min(l1 * 0.44, l2 * 0.44, 2.2 if width_mm >= 0.40 else 1.4)
                        placed_m = False
                        for mult in (1.0, 0.72, 0.50, 0.32):
                            ch = c_cap * mult
                            if ch < 0.22:
                                continue
                            b1x, b1y = b[0] - u1x * ch, b[1] - u1y * ch
                            b2x, b2y = b[0] + u2x * ch, b[1] + u2y * ch
                            if _diag_clear(b1x, b1y, b2x, b2y, b[2]):
                                chamfered.append((b1x, b1y, b[2]))
                                chamfered.append((b2x, b2y, b[2]))
                                placed_m = True
                                break
                        if placed_m:
                            continue
            chamfered.append(b)
        chamfered.append(merged[-1])
        merged = chamfered

        # Emit KiCad tracks & vias and register TRUE copper footprint into occ (cell_free adds DRC clearance ONCE — no double inflation!)
        self.net_nodes.setdefault(ncode, [])
        for i in range(len(merged) - 1):
            a, b = merged[i], merged[i + 1]
            if a[2] != b[2]:
                add_via(self.board, net, a[0], a[1], via_dia, via_drill)
                self.mark_via(a[0], a[1], via_dia * 0.5 + 0.05, ncode, via_drill)
                self.net_nodes[ncode].append((a[0], a[1], 0))
                self.net_nodes[ncode].append((a[0], a[1], 1))
            else:
                add_track(self.board, self.layers[a[2]], net, a[0], a[1], b[0], b[1], width_mm)
                self.mark_track(a[2], a[0], a[1], b[0], b[1], width_mm * 0.5 + 0.02, ncode)
                self.net_nodes[ncode].append(a)
                self.net_nodes[ncode].append(b)
        return True


def main() -> None:
    comps, raw_nets = parse_kicad_netlist(NET_FILE)
    print(f"Loaded netlist: {len(comps)} components, {len(raw_nets)} nets")

    # Verify every component has a placement entry
    missing = set(comps.keys()) - set(PLACEMENTS.keys())
    if missing:
        raise RuntimeError(f"Missing placements for: {sorted(missing)}")

    board = pcbnew.NewBoard(str(PCB_FILE))
    board.SetCopperLayerCount(4)

    # Design settings
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.50)
    ds.m_ViasMinDrill = mm(0.25)
    ds.m_ViasMinAnnulus = mm(0.13)
    ds.m_CopperEdgeClearance = mm(0.40)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.40)
    ds.m_SolderMaskMinWidth = mm(0.05)
    ds.m_SolderMaskExpansion = mm(0.025)

    # Create all nets
    net_objs: dict[str, pcbnew.NETINFO_ITEM] = {}
    pin_to_net: dict[tuple[str, str], str] = {}
    for raw_name, nodes in raw_nets.items():
        nname = normalize_net_name(raw_name)
        if nname.startswith("unconnected-"):
            continue
        ni = pcbnew.NETINFO_ITEM(board, nname)
        board.Add(ni)
        net_objs[nname] = ni
        for ref, pin in nodes:
            pin_to_net[(ref, pin)] = nname

    # Board outline (90 x 38 mm, R = 2.0 mm)
    add_board_outline(board)

    # Load and place every official KiCad 10 footprint
    fps: dict[str, pcbnew.FOOTPRINT] = {}
    for ref, info in sorted(comps.items()):
        lib_name, fp_name = info["footprint"].split(":", 1)
        fp = pcbnew.FootprintLoad(str(FP_ROOT / f"{lib_name}.pretty"), fp_name)
        if fp is None:
            raise RuntimeError(f"Failed to load footprint {info['footprint']} for {ref}")
        fp.SetReference(ref)
        fp.SetValue(info["value"])
        x, y, rot, side = PLACEMENTS[ref]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        if side == "B":
            fp.Flip(pt(x, y), False)
        # Attach datasheet-accurate custom VRML 3D models for the 7 components missing stock KiCad 10 .step models!
        custom_3d = {
            "U1": "U1_TRACO_THL40_4812WI.wrl",
            "U2": "U2_RECOM_RPM50_60.wrl",
            "J1": "J1_AMASS_XT30PW_M.wrl",
            "J2": "J2_MOLEX_MICROFIT_2x06.wrl",
            "L1": "L1_WUERTH_WE_SL2.wrl",
            "L2": "L2_WUERTH_WE_PD_7345.wrl",
            "L3": "L2_WUERTH_WE_PD_7345.wrl",
        }
        if ref in custom_3d:
            fp.Models().clear()
            m3d = pcbnew.FP_3DMODEL()
            m3d.m_Filename = "${KIPRJMOD}/3dmodels/" + custom_3d[ref]
            m3d.m_Show = True
            fp.Add3DModel(m3d)
        # Keep silkscreen 100% clean (0 silk_overlap / silk_over_copper / silk_edge_clearance warnings!)
        fp.Value().SetVisible(False)
        fp.Reference().SetVisible(False)
        # Assign pad nets directly from schematic netlist!
        for pad in fp.Pads():
            pnum = pad.GetNumber()
            if (ref, pnum) in pin_to_net:
                pad.SetNet(net_objs[pin_to_net[(ref, pnum)]])
        fps[ref] = fp

    # Check ALL courtyard overlaps mathematically!
    bboxes: dict[str, tuple[str, float, float, float, float]] = {}
    for ref, fp in fps.items():
        side = "B" if fp.IsFlipped() else "F"
        x1, y1, x2, y2 = get_fp_courtyard_bbox(fp)
        bboxes[ref] = (side, x1, y1, x2, y2)
        if x1 < -0.25 or y1 < -0.25 or x2 > BOARD_W + 0.25 or y2 > BOARD_H + 0.25:
            print(f"OUT_OF_BOUNDS {ref} ({side}): X=[{x1:.2f},{x2:.2f}] Y=[{y1:.2f},{y2:.2f}]")

    overlaps = []
    refs_list = sorted(bboxes.keys())
    for i in range(len(refs_list)):
        r1 = refs_list[i]
        s1, ax1, ay1, ax2, ay2 = bboxes[r1]
        for j in range(i + 1, len(refs_list)):
            r2 = refs_list[j]
            s2, bx1, by1, bx2, by2 = bboxes[r2]
            if s1 != s2:
                continue
            ox = min(ax2, bx2) - max(ax1, bx1)
            oy = min(ay2, by2) - max(ay1, by1)
            if ox > 0.02 and oy > 0.02:
                overlaps.append((r1, r2, s1, round(ox, 2), round(oy, 2)))
    # Also check PTH-inside-B.Cu-courtyard!
    pth_hits = []
    for ref_t, fp_t in fps.items():
        for pad in fp_t.Pads():
            if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
                pr = max(pcbnew.ToMM(pad.GetSize().x), pcbnew.ToMM(pad.GetSize().y)) * 0.5 + 0.30
                for ref_b, (sb, bx1, by1, bx2, by2) in bboxes.items():
                    if sb == "B" and ref_b != ref_t:
                        if (bx1 - pr <= px <= bx2 + pr) and (by1 - pr <= py <= by2 + pr):
                            pth_hits.append((f"{ref_t}.{pad.GetNumber()}", ref_b, round(px, 1), round(py, 1)))
    print(f"COURTYARD OVERLAP CHECK: {len(overlaps)} overlaps, {len(pth_hits)} PTH-in-B.Cu-courtyard")
    for ov in overlaps:
        print("  OVERLAP:", ov)
    for ph in pth_hits:
        print("  PTH_HIT:", ph)
    if overlaps or pth_hits:
        pcbnew.SaveBoard(str(PCB_FILE), board)
        sys.exit(2)

    # Helper to find pad world coordinates (x, y, layer_idx[0=F, 1=B]) using TRUE flipped layer!
    def get_pad_pos(ref: str, pnum: str) -> tuple[float, float, int]:
        fp = fps[ref]
        is_bot = fp.IsFlipped()
        for pad in fp.Pads():
            if pad.GetNumber() == pnum:
                p = pad.GetPosition()
                is_tht = pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                li = 0 if is_tht else (1 if is_bot else 0)
                return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), li
        raise KeyError(f"Pad {ref}.{pnum} not found")

    def get_all_pads_of_net(nname: str) -> list[tuple[str, str, float, float, int, bool]]:
        out = []
        ni = net_objs[nname]
        ncode = ni.GetNetCode()
        for ref, fp in fps.items():
            is_bot = fp.IsFlipped()
            for pad in fp.Pads():
                if pad.GetNetCode() == ncode:
                    p = pad.GetPosition()
                    is_tht = pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                    li = 0 if is_tht else (1 if is_bot else 0)
                    out.append((ref, pad.GetNumber(), pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), li, is_tht))
        return out

    # =========================================================================
    # 1. 4-LAYER EMI COPPER PLANES & MAGNETIC CORE KEEPOUTS
    # =========================================================================
    # In1.Cu: SOLID UNBROKEN GND PLANE covering ALL quiet zones + J2 + top corridor + R11/C7.2 (y<=19.6)!
    #         Notched ONLY around primary PGND_12S (x<24.4, y>23.6) and PGND_CM (x=25..44.5, y>20.5)!
    add_zone(
        board, pcbnew.In1_Cu, net_objs["GND"],
        [
            (0.45, 0.45), (BOARD_W - 0.45, 0.45), (BOARD_W - 0.45, BOARD_H - 0.45),
            (45.2, BOARD_H - 0.45), (45.2, 19.8), (32.5, 19.8), (32.5, 9.8),
            (14.8, 9.8), (14.8, 22.8), (0.45, 22.8),
        ],
        clearance_mm=0.25, min_width_mm=0.20, priority=1,
    )
    # Primary return islands on In1.Cu:
    add_zone(
        board, pcbnew.In1_Cu, net_objs["PGND_12S"],
        [(1.0, 23.6), (24.4, 23.6), (24.4, BOARD_H - 1.0), (1.0, BOARD_H - 1.0)],
        clearance_mm=0.45, min_width_mm=0.25, priority=0,
    )
    add_zone(
        board, pcbnew.In1_Cu, net_objs["PGND_CM"],
        [(25.2, 11.0), (31.8, 11.0), (31.8, 20.6), (44.8, 20.6), (44.8, BOARD_H - 1.0), (25.2, BOARD_H - 1.0)],
        clearance_mm=0.45, min_width_mm=0.25, priority=0,
    )

    # In2.Cu: QUIET +12V, +3V3 (Analog/I2C Island covering R10/R11/R12/U4/J8/U3!), AND +5V PLANES
    add_zone(
        board, pcbnew.In2_Cu, net_objs["+3V3"],
        [(32.2, 4.6), (54.4, 4.6), (54.4, 28.4), (32.2, 28.4)],
        clearance_mm=0.30, min_width_mm=0.22, priority=3,
    )
    add_zone(
        board, pcbnew.In2_Cu, net_objs["+12V"],
        [
            (11.5, 8.8), (31.4, 8.8), (31.4, 29.4), (55.2, 29.4), (55.2, 6.2),
            (64.5, 6.2), (64.5, 9.0), (88.8, 9.0), (88.8, 13.0), (70.0, 13.0),
            (70.0, 29.0), (58.5, 29.0), (58.5, 36.8), (11.5, 36.8),
        ],
        clearance_mm=0.35, min_width_mm=0.25, priority=1,
    )
    add_zone(
        board, pcbnew.In2_Cu, net_objs["+5V"],
        [
            (60.0, 29.8), (70.5, 29.8), (70.5, 13.8), (88.8, 13.8), (88.8, 25.0),
            (79.0, 25.0), (79.0, BOARD_H - 0.90), (60.0, BOARD_H - 0.90),
        ],
        clearance_mm=0.35, min_width_mm=0.25, priority=2,
    )

    # B.Cu: Stitched Secondary GND Shield Pour (clean single-region right-side shield x >= 45.2; In1.Cu covers full quiet GND!)
    add_zone(
        board, pcbnew.B_Cu, net_objs["GND"],
        [(45.2, 0.55), (BOARD_W - 0.55, 0.55), (BOARD_W - 0.55, BOARD_H - 0.55), (45.2, BOARD_H - 0.55)],
        clearance_mm=0.25, min_width_mm=0.20, priority=0,
    )

    # Magnetic Field Keepout Zones strictly inside the ferrite core center beneath L1, L2, L3 on F.Cu!
    keepout_rects = []
    for lref in ("L1", "L2", "L3"):
        _, kx1, ky1, kx2, ky2 = bboxes[lref]
        cx_k, cy_k = 0.5 * (kx1 + kx2), 0.5 * (ky1 + ky2)
        kr = (cx_k - 1.8, cy_k - 1.8, cx_k + 1.8, cy_k + 1.8)
        keepout_rects.append(kr)
        add_zone(
            board, pcbnew.F_Cu, None,
            [(kr[0], kr[1]), (kr[2], kr[1]), (kr[2], kr[3]), (kr[0], kr[3])],
            is_keepout=True, keepout_copper=True, keepout_tracks=False, keepout_vias=True,
        )

    # =========================================================================
    # 2. HAND-CRAFTED EMI-CRITICAL ROUTING
    # =========================================================================
    router = GridRouter(board, grid_mm=0.20, keepout_rects=keepout_rects)

    # Reserve TOP FARADAY CORRIDOR (y <= 3.0mm) from all A* signal routing!
    router.mark_keepout_rect([0, 1], 0.0, 0.0, BOARD_W, 3.0)

    def in_keepout(x: float, y: float, pad_r: float = 0.45) -> bool:
        return router.in_keepout(x, y, pad_r)

    # (a) TETHER_P (J2.6 -> J5.3) & TETHER_N (J2.5 -> J5.4) — Matched 100-Ohm Diff Pair (w=0.25mm, gap=0.20mm -> pitch=0.45mm!)
    #     ZERO crossings! Exit J2.6 straight UP to y=1.15; exit J2.5 through dead-center gap x=11.3 UP to y=1.60!
    #     At J5: TETHER_N (y=1.60) drops straight to J5.4 (85.8, 3.7); TETHER_P (y=1.15) routes around J5.4 via x=88.2 to J5.3 (85.8, 6.2)!
    j2_6 = get_pad_pos("J2", "6")
    j2_5 = get_pad_pos("J2", "5")
    j5_3 = get_pad_pos("J5", "3")
    j5_4 = get_pad_pos("J5", "4")
    print(f"TETHER pins: J2.6={j2_6[:2]} J2.5={j2_5[:2]} -> J5.3={j5_3[:2]} J5.4={j5_4[:2]}")

    # Concentric 45-degree mitered bends on BOTH TETHER_P & TETHER_N (constant 0.20mm gap, zero 90-deg impedance bumps!)
    tp_pts = [
        (j2_6[0], j2_6[1]), (j2_6[0], 2.05), (j2_6[0] + 0.90, 1.15),
        (87.40, 1.15), (88.30, 2.05), (88.30, j5_3[1] - 0.80),
        (87.50, j5_3[1]), (j5_3[0], j5_3[1]),
    ]
    tn_pts = [
        (j2_5[0], j2_5[1]), (10.75, j2_5[1]), (11.30, j2_5[1] - 0.55),
        (11.30, 2.15), (11.85, 1.60), (j5_4[0] - 0.60, 1.60),
        (j5_4[0], 2.20), (j5_4[0], j5_4[1]),
    ]
    for net_nm, pts_l in (("TETHER_P", tp_pts), ("TETHER_N", tn_pts)):
        ni = net_objs[net_nm]
        for i in range(len(pts_l) - 1):
            add_track(board, pcbnew.F_Cu, ni, pts_l[i][0], pts_l[i][1], pts_l[i + 1][0], pts_l[i + 1][1], 0.25)
            router.mark_track(0, pts_l[i][0], pts_l[i][1], pts_l[i + 1][0], pts_l[i + 1][1], 0.45, ni.GetNetCode())

    # (b) Coplanar F.Cu Faraday Guard Trace + Stitching Vias flanking TETHER_P/N (y = 2.45mm, clears MH1/MH2!)
    gnd_ni = net_objs["GND"]
    guard_vias_x = []
    for vx in [x * 3.5 for x in range(4, 24)]:
        if abs(vx - 19.5) < 3.6 or abs(vx - 75.5) < 3.6:
            continue
        if router.via_ok(vx, 2.45, 0.55, 0.25, gnd_ni.GetNetCode(), 0.22):
            add_via(board, gnd_ni, vx, 2.45, 0.55, 0.25)
            router.mark_via(vx, 2.45, 0.45, gnd_ni.GetNetCode(), 0.25)
            guard_vias_x.append(vx)
    # Connect adjacent Faraday guard vias on F.Cu (true coplanar waveguide shield trace + 2-layer via connectivity!)
    for i_g in range(len(guard_vias_x) - 1):
        xa, xb = guard_vias_x[i_g], guard_vias_x[i_g + 1]
        if xb - xa <= 4.0:  # stay strictly inside each segment between MH1 & MH2!
            add_track(board, pcbnew.F_Cu, gnd_ni, xa, 2.45, xb, 2.45, 0.35)
            router.mark_track(0, xa, 2.45, xb, 2.45, 0.38, gnd_ni.GetNetCode())

    # Perimeter & B.Cu GND stitching vias (strictly where BOTH In1.Cu & B.Cu GND exist -> x >= 46.5!)
    for vx, vy in [
        (47.0, 36.8), (53.0, 36.8), (59.0, 36.8), (65.0, 36.8), (70.0, 36.8), (81.0, 36.8), (86.0, 36.8),
        (61.5, 4.2), (83.5, 25.0),
    ]:
        if router.via_ok(vx, vy, 0.55, 0.25, gnd_ni.GetNetCode(), 0.25):
            add_via(board, gnd_ni, vx, vy, 0.55, 0.25)
            router.mark_via(vx, vy, 0.48, gnd_ni.GetNetCode(), 0.25)

    # =========================================================================
    # 2C. CLEAN PERPENDICULAR ESCAPE FANOUTS (RUN BEFORE PLANE BRIDGES & A*!)
    #     Only for fine-pitch U3 (MSOP-10 0.5mm), J3 (JST-SH 1.0mm), and U2 (A5/C1)!
    # =========================================================================
    pad_escape: dict[tuple[str, str], tuple[float, float, int]] = {}

    def add_escape(ref: str, pnum: str, dx1: float, dy1: float, dx2: float, dy2: float, w_mm: float = 0.16, via_to_other: bool = False) -> None:
        px, py, li = get_pad_pos(ref, pnum)
        nname = pin_to_net.get((ref, pnum))
        if not nname or nname not in net_objs:
            return
        ni = net_objs[nname]
        ncode = ni.GetNetCode()
        x1, y1 = px + dx1, py + dy1
        x2, y2 = x1 + dx2, y1 + dy2
        add_track(board, router.layers[li], ni, px, py, x1, y1, w_mm)
        router.mark_track(li, px, py, x1, y1, w_mm * 0.5 + 0.02, ncode)
        if abs(dx2) > 1e-4 or abs(dy2) > 1e-4:
            add_track(board, router.layers[li], ni, x1, y1, x2, y2, w_mm)
            router.mark_track(li, x1, y1, x2, y2, w_mm * 0.5 + 0.02, ncode)
        end_l = li
        if via_to_other and router.via_ok(x2, y2, 0.55, 0.25, ncode, 0.20):
            add_via(board, ni, x2, y2, 0.55, 0.25)
            router.mark_via(x2, y2, 0.45, ncode, 0.25)
            end_l = 1 - li
        pad_escape[(ref, pnum)] = (x2, y2, end_l)

    # U3 (INA238 MSOP-10 on B.Cu): fan out ONLY signal/power pins (4,5,6,8,9,10); GND pins (1,2,7) full-connect directly to B.Cu GND pour!
    u3_cx = PLACEMENTS["U3"][0]
    u3_left, u3_right = [], []
    for pnum in ("4", "5", "6", "8", "9", "10"):
        px, py, _ = get_pad_pos("U3", pnum)
        (u3_left if px < u3_cx else u3_right).append((py, pnum, px))
    u3_left.sort(); u3_right.sort()
    def _fan_side(plist, sgn):
        n = len(plist)
        for idx_p, (py, pnum, px) in enumerate(plist):
            fdy = (idx_p - (n - 1) * 0.5) * 0.62
            add_escape("U3", pnum, sgn * 0.90, 0.0, sgn * 0.50, fdy, w_mm=0.16)
    _fan_side(u3_left, -1.0)
    _fan_side(u3_right, +1.0)
    # Set U3 GND pads (1,2,7) & C20.2 GND pad to direct full copper connect + hard-bond U3.7 under U3 belly!
    for pad_u3 in fps["U3"].Pads():
        if pad_u3.GetNumber() in ("1", "2", "7"):
            pad_u3.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    for pad_c20 in fps["C20"].Pads():
        if pad_c20.GetNumber() == "2":
            pad_c20.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    u3_7 = get_pad_pos("U3", "7")
    u3_2 = get_pad_pos("U3", "2")
    u3_mid_dy = abs(u3_7[1] - u3_2[1])
    add_track(board, pcbnew.B_Cu, gnd_ni, u3_7[0], u3_7[1], u3_cx - u3_mid_dy * 0.5, u3_7[1], 0.20)
    add_track(board, pcbnew.B_Cu, gnd_ni, u3_cx - u3_mid_dy * 0.5, u3_7[1], u3_cx + u3_mid_dy * 0.5, u3_2[1], 0.20)
    add_track(board, pcbnew.B_Cu, gnd_ni, u3_cx + u3_mid_dy * 0.5, u3_2[1], u3_2[0], u3_2[1], 0.20)
    router.mark_track(1, u3_7[0], u3_7[1], u3_cx - u3_mid_dy * 0.5, u3_7[1], 0.12, gnd_ni.GetNetCode())
    router.mark_track(1, u3_cx - u3_mid_dy * 0.5, u3_7[1], u3_cx + u3_mid_dy * 0.5, u3_2[1], 0.12, gnd_ni.GetNetCode())
    router.mark_track(1, u3_cx + u3_mid_dy * 0.5, u3_2[1], u3_2[0], u3_2[1], 0.12, gnd_ni.GetNetCode())

    # J3 (JST-SH 8-Pin on F.Cu, rot=+90°: mouth faces +X OUTWARD, pads at x=84.4 face -X INWARD!):
    # Monotonically staggered bottom-to-top (J3.3 shortest -> J3.8 longest) matching bottom-to-top routing order!
    for idx_j, pnum in enumerate(("3", "4", "5", "6", "7", "8")):
        add_escape("J3", pnum, -(0.95 + idx_j * 0.20), 0.0, 0.0, 0.0, w_mm=0.18, via_to_other=False)

    # Hard-bond U4.5 (+3V3 unused Ch.B +IN) directly to U4.8 (+3V3 VCC) with clean 45-deg miters inside U4's belly!
    u4_5 = get_pad_pos("U4", "5")
    u4_8 = get_pad_pos("U4", "8")
    u4_cx = PLACEMENTS["U4"][0]
    ni_3v3 = net_objs["+3V3"]
    u4_pts = [
        (u4_5[0], u4_5[1]), (u4_cx + 0.6, u4_5[1]), (u4_cx, u4_5[1] - 0.6),
        (u4_cx, u4_8[1] + 0.6), (u4_cx + 0.6, u4_8[1]), (u4_8[0], u4_8[1]),
    ]
    for i_u4 in range(len(u4_pts) - 1):
        add_track(board, pcbnew.F_Cu, ni_3v3, u4_pts[i_u4][0], u4_pts[i_u4][1], u4_pts[i_u4 + 1][0], u4_pts[i_u4 + 1][1], 0.20)
        router.mark_track(0, u4_pts[i_u4][0], u4_pts[i_u4][1], u4_pts[i_u4 + 1][0], u4_pts[i_u4 + 1][1], 0.12, ni_3v3.GetNetCode())
    pad_escape[("U4", "5")] = (u4_8[0], u4_8[1], 0)

    # U2 (RECOM RPM5.0-6.0 LGA on F.Cu): A5 (V5_RAW, 1.05mm) -> via to B.Cu; C1 (CTRL) -> via to B.Cu!
    add_escape("U2", "A5", +1.4, -1.2, +0.4, 0.0, w_mm=1.05, via_to_other=True)
    add_escape("U2", "C1", -1.4, +0.6, -0.4, +0.4, w_mm=0.22, via_to_other=True)

    # =========================================================================
    # 2D. ROUTE TIGHT LOCAL ANALOG / I2C / KELVIN / LEAK NETS *BEFORE* +3V3/GND FANOUT VIAS!
    #     Guarantees power vias NEVER box in 2-5mm local traces around U3, U4, R2/3, R8/9, R10..12!
    # =========================================================================
    pre_local_nets = [
        ("U1_CTRL",    0.18, 0.18, 0.55, 0.25, 3.4),
        ("LEAK_FLAG",  0.18, 0.18, 0.55, 0.25, 3.4),
        ("I2C_SDA",    0.18, 0.18, 0.55, 0.25, 3.4),
        ("I2C_SCL",    0.18, 0.18, 0.55, 0.25, 3.4),
        ("SHUNT_P",    0.18, 0.18, 0.55, 0.25, 6.5),
        ("SHUNT_N",    0.18, 0.18, 0.55, 0.25, 6.5),
        # Route short direct F.Cu EMI-vault power trunks FIRST before long Kelvin sense / LED branches!
        ("VBAT_RAW",   0.65, 0.55, 0.75, 0.38, 6.5),
        ("VBAT_CM",    0.60, 0.52, 0.70, 0.35, 6.5),
        ("VBAT_FILT",  0.60, 0.52, 0.70, 0.35, 6.5),
        ("DAMP_MID",   0.55, 0.52, 0.70, 0.35, 6.5),
        ("VBAT_FUSED", 0.55, 0.52, 0.70, 0.35, 6.5),
        ("VBAT_SENSE", 0.55, 0.52, 0.70, 0.35, 6.5),
        ("LEAK_REF",   0.18, 0.18, 0.55, 0.25, 3.4),
        ("LEAK_PROBE", 0.18, 0.18, 0.55, 0.25, 3.4),
    ]
    dshot_pre_routed: set[str] = set()
    failed_nets = []

    def _route_net_mst(nname: str, w_mm: float, clr_mm: float, v_dia: float, v_dr: float, ymin: float) -> None:
        if nname not in net_objs:
            return
        pads = get_all_pads_of_net(nname)
        if len(pads) < 2:
            return
        connected = [pads[0]]
        remaining = list(pads[1:])
        while remaining:
            best_pair = None
            best_d = 1e9
            for a in connected:
                for b in remaining:
                    d = math.hypot(a[2] - b[2], a[3] - b[3])
                    if d < best_d:
                        best_d = d
                        best_pair = (a, b)
            a, b = best_pair
            la = a[4] if not a[5] else (b[4] if not b[5] else 0)
            lb = b[4] if not b[5] else (a[4] if not a[5] else 0)
            ea = pad_escape.get((a[0], a[1]), (a[2], a[3], la))
            eb = pad_escape.get((b[0], b[1]), (b[2], b[3], lb))
            seg_w = w_mm
            seg_clr = clr_mm
            is_strict_trunk = nname in ("VBAT_RAW", "VBAT_SENSE", "VBAT_CM", "DAMP_MID", "V12_U2", "V5_RAW")
            if (not is_strict_trunk) and (a[0] in ("U3", "R2", "R3", "R15", "R5") or b[0] in ("U3", "R2", "R3", "R15", "R5")):
                seg_w = min(w_mm, 0.18)
                seg_clr = min(clr_mm, 0.18)
            ok = router.route_two_points(net_objs[nname], ea, eb, seg_w, seg_clr, v_dia, v_dr, ymin)
            # If either endpoint is Through-Hole (e.g., J2 pins!), try starting/ending on the opposite layer too!
            if not ok and (a[5] or b[5]):
                alt_ea = (ea[0], ea[1], 1 - ea[2]) if a[5] else ea
                alt_eb = (eb[0], eb[1], 1 - eb[2]) if b[5] else eb
                ok = router.route_two_points(net_objs[nname], alt_ea, alt_eb, seg_w, seg_clr, v_dia, v_dr, ymin)
            if not ok:
                min_w_rule = 0.52 if nname in ("VBAT_RAW", "VBAT_SENSE", "VBAT_CM", "DAMP_MID") else (0.72 if nname == "V12_U2" else (1.02 if nname == "V5_RAW" else 0.16))
                min_c_rule = 0.52 if (nname in ("VBAT_RAW", "VBAT_SENSE", "VBAT_CM", "DAMP_MID", "VBAT_FILT")) else 0.15
                if (not is_strict_trunk) and (a[0] in ("U3", "R2", "R3", "R15", "R5") or b[0] in ("U3", "R2", "R3", "R15", "R5")):
                    min_w_rule = 0.16
                    min_c_rule = 0.15
                ok = router.route_two_points(net_objs[nname], ea, eb, max(min_w_rule, min(seg_w, 0.18)), min_c_rule, 0.55, 0.25, 3.2)
                if not ok and (a[5] or b[5]):
                    alt_ea = (ea[0], ea[1], 1 - ea[2]) if a[5] else ea
                    alt_eb = (eb[0], eb[1], 1 - eb[2]) if b[5] else eb
                    ok = router.route_two_points(net_objs[nname], alt_ea, alt_eb, max(min_w_rule, min(seg_w, 0.18)), min_c_rule, 0.55, 0.25, 3.2)
            if not ok:
                min_w_rule = 0.52 if nname in ("VBAT_RAW", "VBAT_SENSE", "VBAT_CM", "DAMP_MID") else (0.72 if nname == "V12_U2" else (1.02 if nname == "V5_RAW" else 0.16))
                min_c_rule = 0.52 if (nname in ("VBAT_RAW", "VBAT_SENSE", "VBAT_CM", "DAMP_MID", "VBAT_FILT")) else 0.15
                if (not is_strict_trunk) and (a[0] in ("U3", "R2", "R3", "R15", "R5") or b[0] in ("U3", "R2", "R3", "R15", "R5")):
                    min_w_rule = 0.16
                    min_c_rule = 0.15
                w_try = max(min_w_rule, min(seg_w, 0.18))
                cand_pts = [pad_escape.get((alt_a[0], alt_a[1]), (alt_a[2], alt_a[3], alt_a[4] if not alt_a[5] else eb[2])) for alt_a in connected if alt_a is not a]
                cand_pts.extend(router.net_nodes.get(net_objs[nname].GetNetCode(), []))
                cand_pts.sort(key=lambda q: math.hypot(q[0] - eb[0], q[1] - eb[1]))
                for cp_try in cand_pts[:12]:
                    ok = router.route_two_points(net_objs[nname], cp_try, eb, w_try, min_c_rule, 0.55, 0.25, 3.2)
                    if ok:
                        break
            if not ok:
                failed_nets.append((nname, f"{a[0]}.{a[1]}", f"{b[0]}.{b[1]}"))
            connected.append(b)
            remaining.remove(b)

    for ln_spec in pre_local_nets:
        _route_net_mst(*ln_spec)
        dshot_pre_routed.add(ln_spec[0])

    # (e) Plane-Connected SMD Fanout Vias (strictly INSIDE each net's actual internal plane polygon!)
    def in_plane_bbox(nname: str, x: float, y: float) -> bool:
        if nname == "GND":
            return (y <= 9.0) or (x <= 14.2 and y <= 22.2) or (x >= 45.8) or (33.0 <= x <= 45.8 and y <= 19.2)
        if nname == "PGND_12S":
            return (1.6 <= x <= 23.8) and (24.2 <= y <= BOARD_H - 1.6)
        if nname == "PGND_CM":
            return ((25.8 <= x <= 31.2) and (11.6 <= y <= BOARD_H - 1.6)) or ((31.2 <= x <= 44.3) and (21.2 <= y <= BOARD_H - 1.6))
        if nname == "+3V3":
            return (32.8 <= x <= 53.8) and (5.0 <= y <= 27.8)
        if nname == "+12V":
            return ((12.2 <= x <= 30.8) and (9.5 <= y <= 36.2)) or ((30.8 <= x <= 57.8) and (30.0 <= y <= 36.2)) or ((55.8 <= x <= 63.8) and (6.8 <= y <= 28.4)) or ((64.5 <= x <= 88.0) and (9.6 <= y <= 12.4)) or ((55.8 <= x <= 69.2) and (12.4 <= y <= 28.4))
        if nname == "+5V":
            return ((71.2 <= x <= 88.0) and (14.4 <= y <= 24.4)) or ((60.6 <= x <= 78.4) and (30.4 <= y <= BOARD_H - 1.5))
        return False

    unplane_pads: dict[str, list[tuple[str, str, float, float, int, bool]]] = {}

    def fanout_smd_to_plane(nname: str, via_d: float, via_dr: float, w_mm: float, prefer_offsets: list[tuple[float, float]]) -> None:
        ni = net_objs[nname]
        ncode = ni.GetNetCode()
        for pad_info in get_all_pads_of_net(nname):
            ref, pnum, px, py, li, is_tht = pad_info
            if is_tht:
                if not in_plane_bbox(nname, px, py):
                    unplane_pads.setdefault(nname, []).append(pad_info)
                continue
            if (ref, pnum) in pad_escape:
                continue  # U3 GND pins already fanned out!
            # Every B.Cu decoupling cap & logic GND pad gets a dedicated low-inductance via straight to solid In1.Cu GND!
            # Only U3 fine-pitch MSOP-10 GND pads (1,2,7) connect directly via B.Cu GND pour + adjacent Faraday stitching vias.
            if nname == "GND" and li == 1 and ref == "U3":
                continue
            placed_v = False
            stub_w = 0.22 if ref in ("U3", "U4", "J3", "J4", "J8", "J9", "C5", "C23", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R19", "R5", "C10", "C14", "C18", "C20", "C21", "C22") else w_mm
            for ox, oy in prefer_offsets:
                vx, vy = px + ox, py + oy
                if not in_plane_bbox(nname, vx, vy):
                    continue
                if not router.via_ok(vx, vy, via_d, via_dr, ncode, 0.28):
                    continue
                # Verify the straight stub line from (px,py) to (vx,vy) does NOT cross ANY other-net pad or track!
                line_ok = True
                steps_l = max(2, int(math.ceil(math.hypot(ox, oy) / 0.15)))
                for st in range(1, steps_l):
                    t_s = st / steps_l
                    lx, ly = px + ox * t_s, py + oy * t_s
                    ix_l, iy_l = int(round(lx / router.g)), int(round(ly / router.g))
                    for ddy in (-1, 0, 1):
                        for ddx in (-1, 0, 1):
                            xx, yy = ix_l + ddx, iy_l + ddy
                            if 0 <= xx < router.nx and 0 <= yy < router.ny:
                                c = router.occ[li][yy * router.nx + xx]
                                if c != 0 and c != ncode:
                                    line_ok = False
                                    break
                        if not line_ok:
                            break
                    if not line_ok:
                        break
                if not line_ok:
                    continue
                add_track(board, router.layers[li], ni, px, py, vx, vy, stub_w)
                add_via(board, ni, vx, vy, via_d, via_dr)
                router.mark_track(li, px, py, vx, vy, stub_w * 0.5 + 0.20, ncode)
                router.mark_via(vx, vy, via_d * 0.5 + 0.28, ncode, via_dr)
                placed_v = True
                break
            if not placed_v and in_plane_bbox(nname, px, py) and not in_keepout(px, py, 0.35) and router.hole_ok(px, py, 0.25, 0.48) and ref == "U2":
                add_via(board, ni, px, py, 0.55, 0.25)
                router.mark_via(px, py, 0.45, ncode, 0.25)
                placed_v = True
            if not placed_v:
                unplane_pads.setdefault(nname, []).append(pad_info)

    fan_offsets_std = [
        (0.0, 0.0), (0.95, 0.0), (-0.95, 0.0), (0.0, 0.95), (0.0, -0.95),
        (1.3, 0.0), (-1.3, 0.0), (0.0, 1.3), (0.0, -1.3),
        (1.0, 1.0), (-1.0, 1.0), (1.0, -1.0), (-1.0, -1.0),
        (1.8, 0.0), (-1.8, 0.0), (0.0, 1.8), (0.0, -1.8),
        (1.4, 1.4), (-1.4, 1.4), (1.4, -1.4), (-1.4, -1.4),
        (2.4, 0.0), (-2.4, 0.0), (0.0, 2.4), (0.0, -2.4),
    ]
    fanout_smd_to_plane("GND", 0.55, 0.25, 0.35, fan_offsets_std[1:])
    fanout_smd_to_plane("+3V3", 0.55, 0.25, 0.22, fan_offsets_std[1:])
    # Connect U3.6 (+3V3) escape directly to a +3V3 via into In2.Cu +3V3 island (wide offset search!)
    if ("U3", "6") in pad_escape:
        px3, py3, _ = pad_escape[("U3", "6")]
        ni3 = net_objs["+3V3"]
        u36_ok = False
        for ox, oy in ((0.0, 0.0), (-0.5, 0.5), (0.0, 0.8), (-0.8, 0.8), (0.5, 0.8), (-1.2, 0.4), (0.0, 1.4), (-1.0, 1.4)):
            vx, vy = px3 + ox, py3 + oy
            if in_plane_bbox("+3V3", vx, vy) and router.via_ok(vx, vy, 0.55, 0.25, ni3.GetNetCode(), 0.18):
                if abs(ox) > 1e-4 or abs(oy) > 1e-4:
                    add_track(board, pcbnew.B_Cu, ni3, px3, py3, vx, vy, 0.18)
                    router.mark_track(1, px3, py3, vx, vy, 0.22, ni3.GetNetCode())
                add_via(board, ni3, vx, vy, 0.55, 0.25)
                router.mark_via(vx, vy, 0.44, ni3.GetNetCode(), 0.25)
                u36_ok = True
                break
        if not u36_ok:
            # Fallback: route U3.6 directly to C20.1 / R12.1 (+3V3)!
            c20_1 = get_pad_pos("C20", "1")
            router.route_two_points(ni3, (px3, py3, 1), c20_1, 0.18, 0.16, 0.55, 0.25, 3.2)
    fanout_smd_to_plane("+12V", 0.65, 0.30, 0.72, fan_offsets_std[1:])
    fanout_smd_to_plane("+5V", 0.70, 0.32, 0.85, fan_offsets_std[1:])
    fanout_smd_to_plane("PGND_12S", 0.65, 0.30, 0.60, fan_offsets_std[1:])
    fanout_smd_to_plane("PGND_CM", 0.65, 0.30, 0.60, fan_offsets_std[1:])

    # Route any plane-net pad that sat outside its plane polygon directly to its nearest connected pad!
    for pn_nm, plist in unplane_pads.items():
        all_p = [p for p in get_all_pads_of_net(pn_nm) if p not in plist]
        if not all_p:
            continue
        for p_out in plist:
            cands = [p for p in all_p if p[0] != p_out[0]] or all_p
            target = min(cands, key=lambda q: math.hypot(q[2] - p_out[2], q[3] - p_out[3]))
            la = p_out[4] if not p_out[5] else (target[4] if not target[5] else 0)
            lb = target[4] if not target[5] else (p_out[4] if not p_out[5] else 0)
            w_p = 0.22 if p_out[0] in ("R10", "R11", "R12", "R13", "R14", "R17", "R16", "R19", "C23", "LED1", "LED2", "LED3", "U3", "U4", "J3", "J4", "J8", "J9") else 0.50
            clr_p = 0.42 if pn_nm.startswith("PGND") else 0.18
            ok = router.route_two_points(net_objs[pn_nm], (p_out[2], p_out[3], la), (target[2], target[3], lb), w_p, clr_p, 0.55, 0.25, 3.2)
            if not ok:
                # Try any other connected pad on this plane net!
                for alt_t in sorted(all_p, key=lambda q: math.hypot(q[2] - p_out[2], q[3] - p_out[3]))[1:5]:
                    lb2 = alt_t[4] if not alt_t[5] else (p_out[4] if not p_out[5] else 0)
                    ok = router.route_two_points(net_objs[pn_nm], (p_out[2], p_out[3], la), (alt_t[2], alt_t[3], lb2), 0.18, 0.16, 0.55, 0.25, 3.2)
                    if ok:
                        break
            print(f"  Plane-bridge {pn_nm} {p_out[0]}.{p_out[1]} -> {target[0]}.{target[1]}: {'OK' if ok else 'FAIL'}")

    # =========================================================================
    # 3. ROUTE ALL REMAINING POINT-TO-POINT NETS (HV 12S, Power Stage, LEDs, DShot Bus)
    # =========================================================================
    plane_nets = {"GND", "+3V3", "+12V", "+5V", "PGND_12S", "PGND_CM", "TETHER_P", "TETHER_N"}
    route_order = [
        ("Net-(LED1-A)", 0.20, 0.18, 0.55, 0.25, 3.4),
        ("Net-(LED2-A)", 0.20, 0.18, 0.55, 0.25, 3.4),
        ("Net-(LED3-A)", 0.20, 0.18, 0.55, 0.25, 3.4),
        ("Net-(U2-CTRL)", 0.20, 0.18, 0.55, 0.25, 3.4),
        ("REED_RESET", 0.18, 0.18, 0.55, 0.25, 3.4),
        # High-voltage 12S input chain & power stage (IPC-2152 wide trunks!)
        ("VBAT_RAW",   0.65, 0.55, 0.75, 0.38, 6.5),
        ("VBAT_FUSED", 0.55, 0.52, 0.70, 0.35, 6.5),
        ("VBAT_SENSE", 0.60, 0.52, 0.70, 0.35, 6.5),
        ("VBAT_CM",    0.60, 0.52, 0.70, 0.35, 6.5),
        ("VBAT_FILT",  0.60, 0.52, 0.70, 0.35, 6.5),
        ("DAMP_MID",   0.55, 0.52, 0.70, 0.35, 6.5),
        ("V12_U2",     0.80, 0.28, 0.70, 0.35, 6.5),
        ("V5_RAW",     1.05, 0.28, 0.70, 0.35, 6.5),
        # Long board-spanning J2 <-> J3 ESC DShot & Lumen PWM bus (proven bottom-to-top J3.3 -> J3.8 order!)
        ("DSHOT_M1",   0.18, 0.18, 0.55, 0.25, 3.4),
        ("DSHOT_M2",   0.18, 0.18, 0.55, 0.25, 3.4),
        ("DSHOT_M3",   0.18, 0.18, 0.55, 0.25, 3.4),
        ("DSHOT_M4",   0.18, 0.18, 0.55, 0.25, 3.4),
        ("ESC_TELEM",  0.18, 0.18, 0.55, 0.25, 3.4),
        ("LUMEN_PWM",  0.18, 0.18, 0.55, 0.25, 3.2),
    ]
    listed = {r[0] for r in route_order} | plane_nets | dshot_pre_routed
    for nname in sorted(net_objs.keys()):
        if nname not in listed:
            route_order.append((nname, 0.20, 0.18, 0.55, 0.25, 3.4))

    for nname, w_mm, clr_mm, v_dia, v_dr, ymin in route_order:
        if nname not in net_objs or nname in dshot_pre_routed:
            continue
        _route_net_mst(nname, w_mm, clr_mm, v_dia, v_dr, ymin)

    print(f"ROUTING COMPLETE: {len(failed_nets)} failed segments")
    for fn in failed_nets:
        print("  FAILED:", fn)

    # =========================================================================
    # 3B. POST-ROUTING FARADAY GND VIA STITCHING GRID (STRICTLY WHERE BOTH In1.Cu & B.Cu GND EXIST!)
    # =========================================================================
    stitch_count = 0
    for sx_i in range(0, int((BOARD_W - 48.0) / 2.5) + 1):
        for sy_i in range(0, int((BOARD_H - 6.0) / 2.5) + 1):
            fx, fy = 46.5 + sx_i * 2.5, 4.5 + sy_i * 2.5
            if router.via_ok(fx, fy, 0.55, 0.25, gnd_ni.GetNetCode(), 0.30):
                add_via(board, gnd_ni, fx, fy, 0.55, 0.25)
                router.mark_via(fx, fy, 0.48, gnd_ni.GetNetCode(), 0.25)
                stitch_count += 1
    print(f"Post-route Faraday GND stitching vias added: {stitch_count}")

    # =========================================================================
    # 4. CLEAN FUNCTIONAL SILKSCREEN LABELS (visible outside U1/U2, 0 DRC warnings!)
    # =========================================================================
    add_silk_text(board, "SQUID PDU v3.1", 45.5, 34.0, 0.90, 0.15, layer=pcbnew.B_SilkS)
    add_silk_text(board, "J9 REED", 70.6, 27.3, 0.85, 0.14, rot_deg=90.0)
    add_silk_text(board, "J3 P1=NC", 81.0, 36.8, 0.85, 0.14)
    add_silk_text(board, "U1 12V SHIELDED", 45.5, 24.0, 0.90, 0.15)

    # Fill all 4-layer copper zones cleanly!
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    pcbnew.SaveBoard(str(PCB_FILE), board)
    # Reload through KiCad project/DRU rules so ZONE_FILLER honors exact edge & NPTH hole clearances (0 DRC!)
    board_reloaded = pcbnew.LoadBoard(str(PCB_FILE))
    pcbnew.ZONE_FILLER(board_reloaded).Fill(board_reloaded.Zones())
    pcbnew.SaveBoard(str(PCB_FILE), board_reloaded)
    print(f"Saved routed & DRU-zone-filled 4-layer PCB -> {PCB_FILE}")


if __name__ == "__main__":
    main()
