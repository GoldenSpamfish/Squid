"""Generate the 10-Plate High-Visual IKEA-Level CAD & Exhaustive Wiring Atlas for Project Squid V9.9.

Every plate is rendered directly from LIVE V9.9 SolidCraft `.sc` models so the user can visually
inspect every single wire, bracket, thermal pad, fastener, cavity, and seam to catch build errors
before ordering hardware.

Outputs saved to BOTH:
  - C:/Users/RYAN-PERSONAL/Engineering/Squid/docs/img/v99_manual/
  - C:/Users/RYAN-PERSONAL/.gemini/antigravity/brain/d8cb98bf-68fd-408d-b04f-47de2a117c4d/v99_manual/
"""
from __future__ import annotations

import math
import shutil
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont
from antigravity_cad import sc_client as SC

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "cad" / "parts"
ASM_SC = ROOT / "cad" / "asm_squid_rov.sc"
RAW_DIR = ROOT / "renders" / "v99_manual_raw"
OUT_DIR = ROOT / "docs" / "img" / "v99_manual"
ART_DIR: Path | None = None  # Optional external artifact mirror directory

# Minimal Dark Engineering Style Guide
BG_CANVAS = (18, 18, 18)      # #121212
BG_CARD   = (26, 26, 26)      # #1a1a1a
BG_HDR    = (34, 34, 34)      # #222222
BORDER    = (54, 54, 54)      # #363636
ORANGE    = (217, 90, 17)     # #d95a11
ORANGE_HI = (242, 108, 29)    # #f26c1d
TXT_MAIN  = (242, 242, 242)
TXT_MUTED = (176, 176, 176)
GREEN_OK  = (56, 189, 120)
RED_NO    = (224, 72, 72)
CYAN_ACC  = (66, 175, 245)
YEL_WARN  = (234, 179, 8)
PURP_ACC  = (168, 85, 247)


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        cands = [r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf"]
    else:
        cands = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ]
    for p in cands:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def crop_fit(im: Image.Image, tw: int, th: int, pad_frac: float = 0.04) -> Image.Image:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    bg = rgb.getpixel((6, 6))
    dark_bg = (bg[0] < 24 and bg[1] < 24 and bg[2] < 24)
    xmin, ymin, xmax, ymax = w, h, 0, 0
    for y in range(0, h, 3):
        for x in range(0, w, 3):
            r, g, b = px[x, y]
            if dark_bg:
                hit = (r > 24 or g > 24 or b > 24)
            else:
                hit = (abs(r - bg[0]) > 16 or abs(g - bg[1]) > 16 or abs(b - bg[2]) > 16)
            if hit:
                if x < xmin: xmin = x
                if x > xmax: xmax = x
                if y < ymin: ymin = y
                if y > ymax: ymax = y
    if xmax <= xmin or ymax <= ymin:
        return rgb.resize((tw, th), Image.Resampling.LANCZOS)
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    bw, bh = xmax - xmin, ymax - ymin
    fill = 1.0 - 2.0 * pad_frac
    dw = max(bw / fill, (bh / fill) * (tw / th))
    dh = dw * (th / tw)
    x0, y0 = int(round(cx - dw / 2)), int(round(cy - dh / 2))
    x1, y1 = int(round(cx + dw / 2)), int(round(cy + dh / 2))
    canvas = Image.new("RGB", (max(1, x1 - x0), max(1, y1 - y0)), bg)
    sx0, sy0 = max(0, x0), max(0, y0)
    sx1, sy1 = min(w, x1), min(h, y1)
    canvas.paste(rgb.crop((sx0, sy0, sx1, sy1)), (sx0 - x0, sy0 - y0))
    return canvas.resize((tw, th), Image.Resampling.LANCZOS)


def start_plate(
    w: int, h: int, badge: str, title: str,
    hw_pills: List[Tuple[str, Tuple[int, int, int]]] | None = None,
) -> Tuple[Image.Image, ImageDraw.ImageDraw, int]:
    im = Image.new("RGB", (w, h), BG_CANVAS)
    d = ImageDraw.Draw(im)
    hdr_h = 102 if hw_pills else 70
    d.rectangle([0, 0, w, hdr_h], fill=BG_CARD)
    d.line([(0, hdr_h), (w, hdr_h)], fill=BORDER, width=1)
    bw = max(108, int(d.textlength(badge, font=font(18, True, mono=True))) + 26)
    d.rectangle([18, 12, 18 + bw, 50], fill=ORANGE)
    d.text((18 + 13, 21), badge, fill=(255, 255, 255), font=font(18, True, mono=True))
    d.text((18 + bw + 16, 15), title, fill=TXT_MAIN, font=font(22, True))
    d.line([(0, hdr_h), (18 + bw, hdr_h)], fill=ORANGE_HI, width=3)
    if hw_pills:
        px, py = 18, 62
        f_p = font(12, True, mono=True)
        for text, col in hw_pills:
            pw = int(d.textlength(text, font=f_p)) + 18
            d.rectangle([px, py, px + pw, py + 28], fill=(22, 24, 28), outline=col, width=1)
            d.rectangle([px, py, px + 4, py + 28], fill=col)
            d.text((px + 10, py + 7), text, fill=TXT_MAIN, font=f_p)
            px += pw + 10
    return im, d, hdr_h + 14


def draw_panel(
    im: Image.Image, d: ImageDraw.ImageDraw,
    x: int, y: int, w: int, h: int,
    tag: str, title: str, spec: str,
    img_path: Path | None = None,
    *, footer: List[str] | None = None, accent=ORANGE_HI, pad_frac: float = 0.04, rotate90: int = 0,
) -> Tuple[int, int, int, int]:
    d.rectangle([x, y, x + w, y + h], fill=BG_CARD, outline=BORDER, width=1)
    cap_h = 52
    d.rectangle([x + 1, y + 1, x + w - 1, y + cap_h], fill=BG_HDR)
    d.line([(x + 1, y + cap_h), (x + w - 1, y + cap_h)], fill=BORDER, width=1)
    fb = font(15, True, mono=True)
    bw = max(36, int(d.textlength(tag, font=fb)) + 16)
    d.rectangle([x + 10, y + 9, x + 10 + bw, y + 43], fill=accent)
    d.text((x + 10 + (bw - int(d.textlength(tag, font=fb))) // 2, y + 17), tag, fill=(255, 255, 255), font=fb)
    tx = x + 10 + bw + 12
    d.text((tx, y + 7), title, fill=TXT_MAIN, font=font(16, True))
    d.text((tx, y + 30), spec, fill=TXT_MUTED, font=font(12, False))

    foot_h = (len(footer) * 19 + 12) if footer else 0
    ix, iy = x + 1, y + cap_h + 1
    iw, ih = w - 2, h - cap_h - foot_h - 2
    if img_path is not None and img_path.exists():
        raw_im = Image.open(img_path)
        if rotate90 == 90:
            raw_im = raw_im.transpose(Image.Transpose.ROTATE_90)
        elif rotate90 == -90 or rotate90 == 270:
            raw_im = raw_im.transpose(Image.Transpose.ROTATE_270)
        sub = crop_fit(raw_im, iw, ih, pad_frac=pad_frac)
        im.paste(sub, (ix, iy))
    if footer:
        fy = y + h - foot_h
        d.rectangle([x + 1, fy, x + w - 1, y + h - 1], fill=(22, 22, 22))
        d.line([(x + 1, fy), (x + w - 1, fy)], fill=BORDER, width=1)
        for i, line in enumerate(footer):
            col = ORANGE_HI if line.startswith("! ") else (GREEN_OK if line.startswith("+ ") else (RED_NO if line.startswith("X ") else TXT_MAIN))
            txt = line[2:] if line[:2] in ("! ", "+ ", "X ") else line
            d.text((x + 12, fy + 6 + i * 19), txt, fill=col, font=font(12, bold=line[:2] in ("! ", "X "), mono=True))
    return ix, iy, iw, ih


def save_plate(im: Image.Image, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dst1 = OUT_DIR / name
    im.save(dst1)
    if ART_DIR is not None:
        ART_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dst1, ART_DIR / name)
    print(f"  Saved {name} ({im.width}x{im.height})", flush=True)


def render_v99_raw_shots() -> None:
    """Render all live V9.9 CAD close-ups, exploded views, and wiring cutaways."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Rendering Live V9.9 Manual CAD Shots ===", flush=True)

    # Build fast mini-assembly containing COTS Core + Internal Sled + Hull Cables/Hardware
    MINI_INT = RAW_DIR / "_mini_v99_internal.sc"
    SC.run_script([
        SC.insert_design(PARTS / "00_squid_cots_core.sc", name="A0", parent="root"),
        SC.insert_design(PARTS / "01_internal_sled.sc", name="A1", parent="root"),
        SC.insert_design(PARTS / "06_hull_cables_fasteners.sc", name="A6", parent="root"),
        SC.cmd("browser.toggle_reference"),
    ], save_file=MINI_INT, timeout=120, force_overwrite=True)
    ev_i = SC.eval_design(MINI_INT)
    i_all = [b["name"] for b in ev_i["bodies"]]

    def i_drop(keep_prefixes: Sequence[str]) -> List[str]:
        keep = {n for n in i_all if any(n.startswith(p) for p in keep_prefixes)}
        return [n for n in i_all if n not in keep]

    # Build mini-assembly for 1x Motor Pod + V2 316L Prop + Quad HW
    MINI_POD = RAW_DIR / "_mini_v99_pod.sc"
    SC.run_script([
        SC.insert_design(PARTS / "02_quad_shroud_module.sc", name="Q0", parent="root"),
        SC.insert_design(PARTS / "08a_prop_v2_cw.sc", name="P0", parent="root"),
        SC.insert_design(PARTS / "05_quad_cables_fasteners.sc", name="H0", parent="root"),
        SC.cmd("browser.toggle_reference"),
    ], save_file=MINI_POD, timeout=120, force_overwrite=True)
    ev_p = SC.eval_design(MINI_POD)
    p_all = [b["name"] for b in ev_p["bodies"]]

    def p_drop(keep_prefixes: Sequence[str]) -> List[str]:
        keep = {n for n in p_all if any(n.startswith(p) for p in keep_prefixes)}
        return [n for n in p_all if n not in keep]

    # 1. Plate 02: Heat-set inserts on Sled_Aft/Fore + Battery_Front_Gate
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p02_sled_inserts.png",
        commands=[SC.remove_bodies(i_drop(("Sled_Aft", "Sled_Fore", "Battery_Front_Gate", "Insert_PDU_", "Insert_FathomX_", "Insert_PiZero_", "Insert_FC_", "Insert_BatStop_", "Insert_Cam_")))],
        camera={"target": [30, 0, 10], "yaw": -0.62, "pitch": 0.56, "distance": 460},
        bodies=[
            "Sled_Aft:color=#334155,opacity=0.65", "Sled_Fore:color=#475569,opacity=0.65",
            "Battery_Front_Gate:color=#d95a11,opacity=0.65",
        ],
        width=1200, height=760, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p02_hull_inserts.png",
        camera={"target": [-80, 0, -10], "yaw": -0.65, "pitch": 0.45, "distance": 620},
        section="z=2,flip",
        width=1200, height=760, quality="fine", no_grid=True, no_axes=True,
    )

    # 2. Plate 03: Dual-Plate ESC Sandwich — Exploded Stackup + Assembled + Side Clearances
    esc_keep = (
        "Ref_WTE_EndCap_Aft", "Rear_ESC_Bracket", "ESC_ThermalPad_", "Ref_ESC_4in1",
        "Screw_ESC_M3_", "Screw_ESCUpper_Flange_M3", "Dowel_FlangeStandoff_",
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p03_esc_exploded.png",
        commands=[
            SC.remove_bodies(i_drop(esc_keep)),
            SC.cmd("solid.move", bodies=["Rear_ESC_Bracket"], translate=["0 mm", "0 mm", "-26 mm"]),
            SC.cmd("solid.move", bodies=["ESC_ThermalPad_Lo_P", "ESC_ThermalPad_Lo_N"], translate=["0 mm", "0 mm", "-14 mm"]),
            SC.cmd("solid.move", bodies=["ESC_ThermalPad_Up_P", "ESC_ThermalPad_Up_N"], translate=["0 mm", "0 mm", "+14 mm"]),
            SC.cmd("solid.move", bodies=["Rear_ESC_Bracket_Upper"], translate=["0 mm", "0 mm", "+28 mm"]),
            SC.cmd("solid.move", bodies=["Screw_ESC_M3_1", "Screw_ESC_M3_2", "Screw_ESC_M3_3", "Screw_ESC_M3_4"], translate=["0 mm", "0 mm", "+42 mm"]),
            SC.cmd("solid.move", bodies=["Screw_ESCUpper_Flange_M3"], translate=["+16 mm", "0 mm", "+28 mm"]),
            SC.cmd("solid.move", bodies=["Dowel_FlangeStandoff_M3_1", "Dowel_FlangeStandoff_M3_2"], translate=["+18 mm", "0 mm", "-26 mm"]),
        ],
        camera={"target": [-160, 0, 26], "yaw": -0.72, "pitch": 0.30, "distance": 215},
        bodies=[
            "Ref_WTE_EndCap_Aft:color=#475569,opacity=0.35",
            "Rear_ESC_Bracket:color=#94a3b8",
            "Rear_ESC_Bracket_Upper:color=#cbd5e1",
            "ESC_ThermalPad_Lo_P:color=#38bdf8", "ESC_ThermalPad_Lo_N:color=#38bdf8",
            "ESC_ThermalPad_Up_P:color=#38bdf8", "ESC_ThermalPad_Up_N:color=#38bdf8",
            "Screw_ESC_M3_1:color=#f26c1d", "Screw_ESC_M3_2:color=#f26c1d",
            "Screw_ESC_M3_3:color=#f26c1d", "Screw_ESC_M3_4:color=#f26c1d",
            "Screw_ESCUpper_Flange_M3:color=#f26c1d",
            "Dowel_FlangeStandoff_M3_1:color=#eab308", "Dowel_FlangeStandoff_M3_2:color=#eab308",
        ],
        width=1280, height=840, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p03_esc_assembled_wires.png",
        commands=[SC.remove_bodies(i_drop(esc_keep + ("Wire_IntMotor_", "Wire_IntESC_DShot", "Cable_12S_SplitLoop_")))],
        camera={"target": [-156, 0, 26], "yaw": -0.60, "pitch": 0.42, "distance": 165},
        bodies=[
            "Ref_WTE_EndCap_Aft:color=#475569,opacity=0.25",
            "Rear_ESC_Bracket:color=#94a3b8",
            "Rear_ESC_Bracket_Upper:color=#cbd5e1",
        ],
        width=1280, height=840, quality="fine", no_grid=True, no_axes=True,
    )

    # 3. Plate 04: Rear-Bay Internal Wire-by-Wire Routing (Top-Down + Rear YZ Cross-Section + Side 3/4)
    rear_keep = (
        "Ref_WTE_EndCap_Aft", "Ref_Pen_", "Rear_ESC_Bracket", "ESC_ThermalPad_", "Ref_ESC_4in1",
        "Ref_Carrier_PDU", "Conn_XT90S_Split", "Conn_MicroFit12_Split", "Ref_Fuse_100A",
        "Wire_IntMotor_", "Wire_IntESC_DShot", "Wire_IntLumen_", "Wire_IntTether_",
        "Cable_12S_SplitLoop_", "Wire_12S_PDUTap_", "Dowel_FlangeStandoff_", "Screw_ESC",
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p04_rear_wires_top.png",
        commands=[SC.remove_bodies(i_drop(rear_keep))],
        camera={"target": [-140, 0, 24], "yaw": 0.0, "pitch": 1.48, "distance": 185},
        bodies=["Ref_WTE_EndCap_Aft:color=#475569,opacity=0.30", "Rear_ESC_Bracket_Upper:color=#cbd5e1,opacity=0.75"],
        width=1400, height=620, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p04_rear_wires_iso.png",
        commands=[SC.remove_bodies(i_drop(rear_keep + ("Sled_Aft",)))],
        camera={"target": [-145, 0, 22], "yaw": 0.65, "pitch": 0.36, "distance": 235},
        bodies=[
            "Ref_WTE_EndCap_Aft:color=#475569,opacity=0.25",
            "Sled_Aft:color=#334155,opacity=0.45",
        ],
        width=1280, height=840, quality="fine", no_grid=True, no_axes=True,
    )

    # 4. Plate 05: Full Sled Board Layout, Pi 5 Active Cooler & Signal Routing (Top-Down + Port -Y + Starboard +Y)
    sled_full_keep = (
        "Sled_Aft", "Sled_Fore", "Battery_Front_Gate", "XT90_Keeper_Clamp",
        "Ref_Carrier_PDU", "Ref_FathomX", "Ref_PiZero", "Ref_Pi5_ActiveCooler", "Pin_PiCooler_",
        "Ref_FC_LucidH7", "Ref_Compass_IST8310", "Ref_Camera_USB", "Ref_ReedSwitch_59140",
        "Ref_Fuse_100A", "Conn_Pack_XT90", "Conn_XT90S_Split", "Conn_MicroFit12_Split",
        "Wire_PDU_", "Wire_FathomX_", "Wire_FC_ToPi_", "Wire_IntCam_", "Wire_ReedSwitch_",
        "Wire_12S_PDUTap_", "Cable_12S_Chase", "Cable_12S_FuseOut", "Cable_12S_PackStub",
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p05_sled_top.png",
        commands=[SC.remove_bodies(i_drop(sled_full_keep))],
        camera={"target": [42, 0, 14], "yaw": 0.0, "pitch": 1.48, "distance": 385},
        width=1800, height=520, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p05_sled_stbd.png",
        commands=[SC.remove_bodies(i_drop(sled_full_keep))],
        camera={"target": [55, 0, 16], "yaw": 2.75, "pitch": 0.30, "distance": 380},
        width=1200, height=720, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p05_sled_port_cooler.png",
        commands=[SC.remove_bodies(i_drop(sled_full_keep + ("Ref_WTE_Tube",)))],
        camera={"target": [96, 0, 22], "yaw": -0.58, "pitch": 0.30, "distance": 245},
        bodies=["Ref_WTE_Tube:color=#94a3b8,opacity=0.14"],
        width=1200, height=720, quality="fine", no_grid=True, no_axes=True,
    )

    # 5. Plate 06: 100A Traction Drop-In -Y Channel, Clamped XT90-S, & Dome-Centered Camera + Open FC Front
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p06_port_xt90_dropin.png",
        commands=[SC.remove_bodies(i_drop(sled_full_keep + ("Ref_LiPo_12S_Stick", "Screw_XT90Clamp_", "Screw_BatStop_")))],
        camera={"target": [48, -16, 4], "yaw": -0.42, "pitch": 0.18, "distance": 320},
        bodies=["Ref_LiPo_12S_Stick:color=#1e293b,opacity=0.55"],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        MINI_INT, RAW_DIR / "p06_front_dome_gate.png",
        commands=[SC.remove_bodies(i_drop((
            "Sled_Fore", "Battery_Front_Gate", "XT90_Keeper_Clamp", "Ref_LiPo_12S_Stick",
            "Ref_FC_LucidH7", "Ref_Camera_USB", "Ref_ReedSwitch_59140", "Ref_WTE_Dome", "Ref_WTE_Flange_Fore",
            "Conn_Pack_XT90", "Cable_12S_PackStub", "Wire_IntCam_", "Wire_ReedSwitch_",
            "Screw_BatStop_", "Screw_Cam_", "Screw_ReedSwitch_", "Screw_XT90Clamp_",
        )))],
        camera={"target": [190, 0, 4], "yaw": -1.10, "pitch": 0.22, "distance": 220},
        bodies=[
            "Ref_WTE_Dome:color=#7dd3fc,opacity=0.22",
            "Ref_WTE_Flange_Fore:color=#64748b,opacity=0.30",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # 6. Plate 07: Motor Pod & V2 316L CW/CCW Propeller Exploded Stackup
    SC.snapshot_cad(
        MINI_POD, RAW_DIR / "p07_pod_exploded.png",
        commands=[
            SC.remove_bodies(p_drop((
                "QuadShroud_Quadrant", "Ref_F5085_Motor", "Spinner_NoseBackplate", "Motor_NoseCone",
                "Propeller", "Nut_PropCoupling_M6", "Motor_AftSpinner",
                "Dowel_PropDrive_2mm", "Screw_AftSpinner_M6", "Screw_NoseCone_M5", "Screw_OutrunnerBase_", "Screw_NoseBackplate_",
            ))),
            SC.cmd("solid.move", bodies=["Ref_F5085_Motor"], translate=["+36 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Spinner_NoseBackplate", "Screw_NoseBackplate_M4_1", "Screw_NoseBackplate_M4_2", "Screw_NoseBackplate_M4_3", "Screw_NoseBackplate_M4_4"], translate=["+72 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Motor_NoseCone", "Screw_NoseCone_M5"], translate=["+106 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Dowel_PropDrive_2mm"], translate=["-22 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Propeller"], translate=["-48 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Nut_PropCoupling_M6"], translate=["-76 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Motor_AftSpinner", "Screw_AftSpinner_M6"], translate=["-112 mm", "0 mm", "0 mm"]),
        ],
        camera={"target": [-195, 90, 90], "yaw": -0.55, "pitch": 0.25, "distance": 420},
        bodies=[
            "QuadShroud_Quadrant:color=#334155,opacity=0.68",
            "Propeller:color=#cbd5e1",
            "Nut_PropCoupling_M6:color=#f59e0b",
            "Dowel_PropDrive_2mm:color=#ef4444",
            "Motor_AftSpinner:color=#f26c1d",
            "Motor_NoseCone:color=#f26c1d",
        ],
        width=1360, height=820, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p07_quad_props_rear.png",
        camera={"target": [-235, 0, 0], "yaw": 1.57, "pitch": 0.0, "distance": 460},
        width=1000, height=820, quality="fine", no_grid=True, no_axes=True,
    )

    # 7. Plate 08: Exterior 42° Vane -> Potted Splice Boot -> Ø9.0mm PUR Whip -> 113mm Aft Bay
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p08_aftbay_cutaway_top.png",
        camera={"target": [-275, 0, 10], "yaw": 0.45, "pitch": 0.58, "distance": 350},
        section="z=48",
        width=1280, height=820, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p08_aftbay_cutaway_y0.png",
        camera={"target": [-265, 0, 6], "yaw": 0.0, "pitch": 0.08, "distance": 340},
        section="y=0,flip",
        width=1280, height=820, quality="fine", no_grid=True, no_axes=True,
    )

    # 8. Plate 09: Watertight Foam Bays (6/6) + Lower Cooling Jacket & Flush Belly Ballast
    SC.snapshot_cad(
        PARTS / "02c_fairings_upper.sc", RAW_DIR / "p09_upper_foam_bays.png",
        camera={"target": [-140, 0, 40], "yaw": 0.68, "pitch": -0.35, "distance": 740},
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p09_lower_cooling_ballast.png",
        camera={"target": [-60, 0, -45], "yaw": -0.52, "pitch": -0.42, "distance": 620},
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # 9. Plate 10: Final Top-Entry Clamshell Closure + Bayonet Nose Bezel
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p10_top_entry_service.png",
        camera={"target": [-10, 0, 20], "yaw": -0.58, "pitch": 0.52, "distance": 660},
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "p10_bayonet_cutaway.png",
        camera={"target": [180, 0, 8], "yaw": -0.25, "pitch": 0.14, "distance": 265},
        section="y=0,flip",
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )
    print("  All V9.9 raw CAD renders complete!", flush=True)


def draw_endcap_15port_vector(im: Image.Image, d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int) -> None:
    """Draw exact-scale annotated 15-port BR-102993-007 endcap schematic (viewed looking AFT from inside dry tube!)."""
    cx = x + w // 2
    cy = y + h // 2 + 12
    scale = min(w - 90, h - 110) / 128.0  # Ø119.6mm Anchor Ring fits comfortably

    # Outer EndCap_Anchor_Ring (Ø119.6mm) & BR-102993-007 (Ø114.3mm) & Inner Bore (Ø94.0mm)
    for r_mm, fill_c, out_c, lw in [
        (59.8, (36, 40, 48), (140, 150, 165), 2),
        (57.15, (28, 32, 38), (90, 100, 115), 1),
        (47.0, (20, 23, 28), ORANGE, 2),
    ]:
        rr = int(r_mm * scale)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=fill_c, outline=out_c, width=lw)

    # Factory BR-100665 Ø94mm M3 holes used for ESC brackets!
    for label, ym, zm, col in [
        ("ESC-LO (-47,0)", -47.0, 0.0, ORANGE_HI),
        ("ESC-LO (+47,0)", +47.0, 0.0, ORANGE_HI),
        ("ESC-UP (0,+47)", 0.0, +47.0, CYAN_ACC),
    ]:
        px = int(cx + ym * scale)
        py = int(cy - zm * scale)
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=col, outline=(255, 255, 255), width=1)

    # Exact BR-102993-007 15-port coordinates (Y, Z, dia_mm, label, color, active)
    ports = [
        # 4 Active M14 Motor PUR Whips
        (+26.97, +24.27, 14.0, "UR\nM14", (220, 38, 38), True),
        (-26.97, +24.27, 14.0, "UL\nM14", (220, 38, 38), True),
        (-30.28, -19.99, 14.0, "LL\nM14", (37, 99, 235), True),
        (+30.28, -19.99, 14.0, "LR\nM14", (37, 99, 235), True),
        # 4 Active M10 Ports
        (+9.72,  +37.03, 10.0, "LUM", (14, 165, 233), True),
        (0.00,   +20.18, 10.0, "TETH", (245, 183, 0), True),
        (+9.72,  -12.58, 10.0, "BAR30", (56, 189, 120), True),
        (-9.72,  -12.58, 10.0, "VENT", (168, 85, 247), True),
        # 7 Blank Plugs (4x M14 + 3x M10)
        (0.00,    0.00,  14.0, "BLK", (75, 85, 99), False),
        (+15.0,  -33.0,  14.0, "BLK", (75, 85, 99), False),
        (-15.0,  -33.0,  14.0, "BLK", (75, 85, 99), False),
        (-9.72,  +37.03, 10.0, "BLK", (75, 85, 99), False),
        (+36.0,   +2.0,  10.0, "BLK", (75, 85, 99), False),
        (-36.0,   +2.0,  10.0, "BLK", (75, 85, 99), False),
        (0.00,   -28.0,  10.0, "BLK", (75, 85, 99), False),
    ]
    f_p = font(11, True, mono=True)
    for ym, zm, dia, lbl, col, act in ports:
        px = int(cx + ym * scale)
        py = int(cy - zm * scale)
        rr = max(12, int((dia * 0.62) * scale))
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col if act else (35, 39, 46), outline=(240, 240, 240) if act else (110, 118, 130), width=2 if act else 1)
        lines = lbl.split("\n")
        for li, ln in enumerate(lines):
            tw = int(d.textlength(ln, font=f_p))
            ty = py - (len(lines) * 12) // 2 + li * 12
            d.text((px - tw // 2, ty), ln, fill=(255, 255, 255) if act else (150, 158, 170), font=f_p)

    # Coordinate orientation labels
    f_ax = font(12, True, mono=True)
    d.text((x + 12, y + 6), "LOOKING AFT FROM INSIDE TUBE (+Y STBD RIGHT, +Z UP)", fill=ORANGE_HI, font=f_ax)
    d.text((cx - 32, y + h - 22), "BOTTOM (-Z)", fill=TXT_MUTED, font=f_ax)
    d.text((x + 12, cy - 8), "PORT\n(-Y)", fill=TXT_MUTED, font=f_ax)
    d.text((x + w - 52, cy - 8), "STBD\n(+Y)", fill=TXT_MUTED, font=f_ax)


def draw_pad_template_vector(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int) -> None:
    """Draw exact-dimension 1:1 thermal pad cutting template + dual-plate MOSFET/phase-pad keepout diagram."""
    d.rectangle([x + 10, y + 10, x + w - 10, y + h - 10], fill=(20, 22, 26), outline=BORDER, width=1)
    f_t = font(14, True, mono=True)
    f_s = font(12, False, mono=True)
    d.text((x + 22, y + 20), "EXACT THERMAL PAD CUTTING TEMPLATE (CUT 4x IDENTICAL STRIPS)", fill=CYAN_ACC, font=f_t)
    d.text((x + 22, y + 40), "Material: 2.0mm Soft 12-15 W/mK Silicone (Gelid GP-Ultimate) -> Compresses to 1.50mm", fill=TXT_MUTED, font=f_s)

    # Draw MAD AM32 ESC 40x43mm PCB outline centered in panel (clear above bottom text!)
    sc = 4.9  # px per mm
    pcx = x + w // 2
    pcy = y + h // 2 - 2
    pw2, ph2 = int(20.0 * sc), int(21.5 * sc)  # X=40mm wide horizontally, Y=43mm tall vertically
    d.rectangle([pcx - pw2, pcy - ph2, pcx + pw2, pcy + ph2], fill=(32, 36, 44), outline=(140, 150, 165), width=2)

    # 12 Gold Edge Phase Pads along top (+Y) & bottom (-Y) edges (Y=±18.6mm)
    for sy_sgn, lbl_l, lbl_r in [(-1, "M2 (UR AFT)", "M1 (LR FORE)"), (+1, "M4 (UL AFT)", "M3 (LL FORE)")]:
        for xi, x_rel in enumerate([-11.2, -6.8, -2.5, +2.4, +6.7, +10.85]):
            px = int(pcx + x_rel * sc)
            py = int(pcy + sy_sgn * 18.6 * sc)
            d.rectangle([px - 8, py - 7, px + 8, py + 7], fill=(212, 161, 62), outline=(255, 220, 120), width=1)
        d.text((pcx - pw2 + 2, pcy + sy_sgn * (ph2 + 12) - 6), f"{lbl_l}    |    {lbl_r}", fill=(234, 179, 8), font=f_s)

    # 2x Thermal Pad Strips (top +Y bank & bottom -Y bank: X=-18..+18, |Y|=6.3..15.6/17.6)
    for sy_sgn in (-1, +1):
        y1 = int(pcy + sy_sgn * 6.3 * sc)
        y2 = int(pcy + sy_sgn * 15.6 * sc)
        top_y, bot_y = min(y1, y2), max(y1, y2)
        d.rectangle([pcx - int(18.0 * sc), top_y, pcx + int(18.0 * sc), bot_y], fill=(24, 96, 130), outline=CYAN_ACC, width=2)
        # 2x M3 screw holes @ X=±15.25, Y=±15.25
        for sx in (-15.25, +15.25):
            hx = int(pcx + sx * sc)
            hy = int(pcy + sy_sgn * 15.25 * sc)
            d.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=(20, 22, 26), outline=ORANGE_HI, width=2)

    # Central keepout zones (ICs + Front Inductor / Bottom JST-SH + Front BAT+/GND tab)
    d.rectangle([pcx - int(11.5 * sc), pcy - int(5.2 * sc), pcx + int(11.5 * sc), pcy + int(5.2 * sc)], fill=(45, 35, 35), outline=RED_NO, width=1)
    d.text((pcx - 56, pcy - 7), "MCU / MLCC NO-PAD", fill=RED_NO, font=f_s)
    # Front BAT+/GND tab on right (+X)
    d.rectangle([pcx + pw2, pcy - 28, pcx + pw2 + 28, pcy + 28], fill=(180, 45, 45), outline=(255, 120, 120), width=1)
    d.text((pcx + pw2 + 4, pcy - 20), "B+\nB-", fill=(255, 255, 255), font=f_s)

    d.text((x + 22, y + h - 54), "STRIP SIZE: 36.0 mm (L) x 9.3 mm (W) [or 11.3 mm at corners], notch 1.65 mm CLEAR of all 12 gold pads!", fill=GREEN_OK, font=f_s)
    d.text((x + 22, y + h - 34), "CRITICAL: Place 2.5mm nylon washer at EVERY M3 corner (4 bot + 4 top) so plates stop at exact 1.50mm pad squeeze!", fill=ORANGE_HI, font=f_s)


def compose_all_10_plates() -> None:
    W, H = 1920, 1120
    PROD = ROOT / "renders" / "v8_production"
    PROP_LAB = ROOT / "reports" / "prop_lab"

    # =========================================================================
    # PLATE 01: V9.9 SYSTEM OVERVIEW & 8-PHASE INSTALL ORDER FLOWCHART
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 01",
        "Project Squid V9.9 — Complete Architecture & Mandatory 8-Phase Build Order",
        [
            ("313 CAD BODIES | 0 INTERFERENCES", GREEN_OK),
            ("16 UNIQUE ASA PARTS (28 PCS)", CYAN_ACC),
            ("3x SENDCUTSEND 0.125\" 5052 AL", ORANGE_HI),
            ("4x V2 316L SLM PROPS (2 CW / 2 CCW)", CYAN_ACC),
            ("40 BRASS INSERTS | 123 FASTENERS | 54 WIRES", YEL_WARN),
        ],
    )
    draw_panel(im, d, 18, y0, 610, 470, "1A", "Hero Front 3/4 (V9.9 Slim Convex Hull)", "960mm LOA | R_max=98mm | Dome-centered optics", PROD / "v8_hero_front.png")
    draw_panel(im, d, 646, y0, 610, 470, "1B", "Hero Rear 3/4 (V2 316L Kaplan Props)", "2x CW (UR/LL) + 2x CCW (UL/LR) | Ø100mm Kort 19A", PROD / "v8_hero_rear.png")
    draw_panel(im, d, 1274, y0, 628, 470, "1C", "Centerline Cutaway (Y=0 Full Internals)", "Dual-plate ESC -> PDU -> FX -> Pi5 Cooler -> FC -> Cam", PROD / "v8_cutaway_y0.png")

    # Bottom master 8-phase build order flowchart
    fy = y0 + 488
    fh = H - fy - 18
    d.rectangle([18, fy, W - 18, fy + fh], fill=BG_CARD, outline=BORDER, width=1)
    d.rectangle([19, fy + 1, W - 19, fy + 44], fill=BG_HDR)
    d.text((32, fy + 12), "MANDATORY 8-PHASE BUILD ORDER — DO NOT SKIP OR REORDER (PREVENTS TRAPPED WIRES & SEAL DAMAGE)", fill=ORANGE_HI, font=font(16, True))
    phases = [
        ("PHASE 1", "Bench Pre-Test", "Smoke-test PDU v3.1\nDEPIN J3 Pin 1 VBAT!\nFlash AM32 & BlueOS\n40x Brass Inserts", GREEN_OK),
        ("PHASE 2", "Dual-Plate ESC", "Mount Lower Plate\nSolder 12x Phase Pads\n+ BAT+/GND + JST-SH\nBolt Upper Plate", RED_NO),
        ("PHASE 3", "15-Port Endcap", "Fit 7 Blanks + Bar30\n+ Vent + M10 Lumen/Teth\n+ 4x M14 Motor Whips\nRoute Rear-Bay Wires", ORANGE_HI),
        ("PHASE 4", "Internal Sled", "Splice Sled_Aft+Fore\nMount PDU/FX/Pi5/FC\nInstall Drop-In 8AWG\n+ Clamped XT90-S", CYAN_ACC),
        ("PHASE 5", "Dry-Tube Seal", "Slide Sled onto Pins\nMount Cam + Reed\nVACUUM TEST -10 inHg\nBEFORE ANY FOAM!", RED_NO),
        ("PHASE 6", "Motor Pods", "Clock 225° Wire Exit\nFeed 42° Vane Chute\nEpoxy-Pot 3-to-1 Boot\nBolt V2 316L Props", YEL_WARN),
        ("PHASE 7", "Pour Foam 3.53L", "Pour 6 Upper Bays\nKeep Ø8 Chimney Open\nTrim + Epoxy Seal\nFit Anchor Ring", PURP_ACC),
        ("PHASE 8", "Clamshell Close", "Wrap 1.5mm EPDM\nBolt Lower + Ballast\nClose Top Shell (8xM4)\nBayonet Nose + Tail", GREEN_OK),
    ]
    bw_p = (W - 60 - 7 * 14) // 8
    for idx, (ph, t, desc, col) in enumerate(phases):
        bx = 30 + idx * (bw_p + 14)
        by = fy + 62
        bh = fh - 82
        d.rectangle([bx, by, bx + bw_p, by + bh], fill=(20, 22, 26), outline=col, width=2)
        d.rectangle([bx, by, bx + bw_p, by + 32], fill=col)
        d.text((bx + 10, by + 7), ph, fill=(18, 18, 18) if col in (YEL_WARN, GREEN_OK, CYAN_ACC) else (255, 255, 255), font=font(14, True, mono=True))
        d.text((bx + 10, by + 42), t, fill=TXT_MAIN, font=font(15, True))
        for li, ln in enumerate(desc.split("\n")):
            d.text((bx + 10, by + 70 + li * 24), ln, fill=TXT_MUTED if not ln.startswith(("DEPIN", "VACUUM")) else RED_NO, font=font(12, bold=ln.startswith(("DEPIN", "VACUUM")), mono=True))
        if idx < 7:
            ax = bx + bw_p + 2
            ay = by + bh // 2
            d.polygon([(ax + 10, ay), (ax, ay - 7), (ax, ay + 7)], fill=ORANGE_HI)
    save_plate(im, "plate_01_inventory_order_map.png")

    # =========================================================================
    # PLATE 02: EXACT 40x HEAT-SET BRASS INSERT MAP
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 02",
        "Phase 1 — Exact 40x Brass Heat-Set Insert Installation Map (ASA: 240°C Iron)",
        [
            ("16x M4x8.0 (OD 5.4)", ORANGE_HI),
            ("2x M4x6.0 (BELLY)", YEL_WARN),
            ("2x M3x6.8 + 4x M3x4.0", CYAN_ACC),
            ("12x M2.5x4.0 + 4x M2x4.8", GREEN_OK),
            ("NEVER USE LOCTITE ON ASA!", RED_NO),
        ],
    )
    draw_panel(
        im, d, 18, y0, 932, 980, "2A", "Internal Sled & Camera Gate (22x Brass Inserts)",
        "4x M2.5x4 PDU | 4x M2.5x4 Fathom-X | 4x M2.5x4 Pi5 | 4x M3x4 FC | 2x M3x6.8 Gate | 4x M2x4.8 Cam",
        RAW_DIR / "p02_sled_inserts.png",
        footer=[
            "! USE SHORT 4.0mm INSERTS ON DECK RAILS (PDU/FX/Pi5/FC) -> 2.0mm solid ceiling above LiPo!",
            "+ Battery_Front_Gate: 4x M2x4.8 inserts on front face (X=+196.8) for dome-centered BR-100126",
            "+ Sled_Fore front lower boss: 2x M3x6.8 inserts for DIN 464 M3x28 thumbscrews",
            "+ Sled splice (4x M3x18), XT90 clamp (2x M2.5x8) & Reed arm (2x M3x8) are DIRECT-THREAD (0 inserts)",
        ],
    )
    draw_panel(
        im, d, 968, y0, 934, 980, "2B", "Exterior Hull Clamshells & QuadShrouds (18x M4 Brass Inserts)",
        "8x M4x8 QuadShroud ForeBlk (2 per quad) | 8x M4x8 Top-Entry Equator | 2x M4x6 Flush Belly Ballast",
        RAW_DIR / "p02_hull_inserts.png",
        footer=[
            "+ ForeBlend_Aft_Lower: 4x M4x8 @ X=-52/-32, Y=+-68 (Z=0 seam) + 2x M4x6 @ X=-140/-76 (ballast)",
            "+ ForeBlend_Nose_Lower: 4x M4x8 @ X=+10 (Y=+-67.5) & X=+112 (Y=+-65.0) at Z=0 equator seam",
            "+ QuadShroud_Quadrant (x4): 2x M4x8 per quad in fore mortise tenons @ X=-189 (8 total)",
            "! Tailboom_Mid equator (2x M4x18), AftBlk (8x M4x22) & TailTip (4x M4x14) are DIRECT-THREAD",
        ],
    )
    save_plate(im, "plate_02_heatset_inserts_map.png")

    # =========================================================================
    # PLATE 03: DUAL-PLATE ESC COOLING SANDWICH (CRITICAL SOLDERING ORDER!)
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 03",
        "Phase 2 — Dual SendCutSend 5052 Al ESC Cooling Sandwich (49%/51% Split, R_par = 1.88 K/W)",
        [
            ("4x M3x16 BH + 4x M3 THIN NUTS + 8x NYLON WASHERS", ORANGE_HI),
            ("1x M3x10 SHCS (TOP 0,+47) + LOCTITE 243", CYAN_ACC),
            ("2x Ø5x15 STANDOFFS (+-47,0) + LOCTITE 243", YEL_WARN),
            ("4x 12-15 W/mK 2.0mm PADS", GREEN_OK),
            ("SOLDER ALL 12 PHASE PADS BEFORE UPPER PLATE!", RED_NO),
        ],
    )
    draw_panel(
        im, d, 18, y0, 930, 560, "3A", "Exploded Dual-Plate Sandwich Stackup (Bottom-to-Top Order)",
        "Lower 5052 Plate (0 taps!) -> Pads+Washers -> MAD AM32 ESC -> Pads+Washers -> Upper 5052 Plate",
        RAW_DIR / "p03_esc_exploded.png",
        footer=[
            "1. Bolt Lower Plate to BR-100665 factory (+-47,0) via 2x Ø5x15 Al standoffs + M3x14 studs + paste",
            "2. Place 4x 2.5mm nylon washers + 2x lower silicone pad strips -> set MAD AM32 ESC on top",
            "! 3. STOP! Solder ALL 12x 14AWG phase pads + 2x 8AWG BAT+/GND + 63V 1000uF cap + plug JST-SH NOW!",
            "4. Place 2x upper pads + 4x nylon washers -> drop Upper Plate -> torque 4x M3x16 BH+thin nuts + M3x10",
        ],
    )
    draw_panel(
        im, d, 966, y0, 936, 560, "3B", "Assembled Sandwich + Zero-Obstruction Edge Phase Wiring",
        "Both plates narrow to Y=+-15.8mm -> 1.45mm clearance to all 12 gold edge pads; front notches clear JST-SH & 330 inductor",
        RAW_DIR / "p03_esc_assembled_wires.png",
        footer=[
            "+ Bottom U-notch (Y=+-6.0mm) gives clean access to 8-pin JST-SH DShot/Telem plug (VBAT DEPINNED!)",
            "+ Top U-notch (Y=+-4.8mm) clears 3.4mm-tall '330' shielded inductor by >=1.25mm",
            "+ Cruise (3.5 m/s, 14W): ESC = 53.1 C | Hard Sprint (4.5 m/s, 40W cont): ESC = 109.2 C",
        ],
    )
    # Bottom full-width exact 1:1 thermal pad template & safety callouts
    d.rectangle([18, y0 + 576, W - 18, H - 18], fill=BG_CARD, outline=BORDER, width=1)
    draw_pad_template_vector(d, 18, y0 + 576, 1180, H - (y0 + 576) - 18)
    # Right checklist box
    rx, ry, rw, rh = 1214, y0 + 576, W - 1232, H - (y0 + 576) - 18
    d.rectangle([rx, ry, rx + rw, ry + rh], fill=(20, 22, 26), outline=RED_NO, width=2)
    d.rectangle([rx, ry, rx + rw, ry + 36], fill=RED_NO)
    d.text((rx + 14, ry + 9), "CRITICAL SHORT-CIRCUIT & CRUSH CHECKS", fill=(255, 255, 255), font=font(14, True, mono=True))
    checks = [
        "1. NEVER tighten M3x16 BH screws without",
        "   2.5mm nylon compression-stop washers at",
        "   all 4 corners (top + bottom = 8 washers)!",
        "2. Verify continuity = OPEN (>1 MOhm) from",
        "   BOTH aluminum brackets to BAT+, GND,",
        "   and ALL 12 phase pads BEFORE powering!",
        "3. Apply thin coat of Noctua NT-H1 thermal",
        "   paste on BOTH vertical flange faces",
        "   touching BR-100665 (+-47,0 & 0,+47).",
        "4. Solder Rubycon 63V 1000uF electrolytic",
        "   cap directly across front BAT+/GND tabs",
        "   with short <=8mm leads (polarity check!).",
        "5. Depin/remove VBAT wire from ESC 8-pin",
        "   JST-SH plug BEFORE mating to PDU J2!",
    ]
    for ci, ln in enumerate(checks):
        d.text((rx + 14, ry + 48 + ci * 24), ln, fill=TXT_MAIN if not ln.startswith(("1.", "2.", "5.")) else YEL_WARN, font=font(13, bold=ln[:2] in ("1.", "2.", "5."), mono=True))
    save_plate(im, "plate_03_dual_esc_sandwich.png")

    # =========================================================================
    # PLATE 04: 15-PORT ENDCAP MAP & COMPLETE REAR-BAY INTERNAL WIRING
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 04",
        "Phase 3 — BR-102993-007 15-Port Map & Complete Rear-Bay Internal Wire Routing",
        [
            ("4x WLP-M14-9.5MM-HC (MOTORS)", RED_NO),
            ("2x WLP-M10 (LUMEN + SLIM TETHER)", CYAN_ACC),
            ("1x BAR30 + 1x VENT + 7x BLANKS", GREEN_OK),
            ("12x 14AWG PHASE | 4x AUX | 2x 8AWG | 1x DSHOT", ORANGE_HI),
        ],
    )
    # Left: Exact-scale 15-port vector schematic
    d.rectangle([18, y0, 610, H - 18], fill=BG_CARD, outline=BORDER, width=1)
    d.rectangle([19, y0 + 1, 609, y0 + 52], fill=BG_HDR)
    d.text((32, y0 + 14), "4A — Stock BR-102993-007 Port Assignment", fill=TXT_MAIN, font=font(16, True))
    draw_endcap_15port_vector(im, d, 24, y0 + 60, 580, 540)
    # Port coordinate legend table inside bottom of 4A
    tbl_y = y0 + 610
    port_rows = [
        ("M14 UR (+26.97,+24.27)", "-> ESC +Y AFT M2 (Tier 1 Z=+25.2)", (220, 38, 38)),
        ("M14 UL (-26.97,+24.27)", "-> ESC -Y AFT M4 (Tier 1 Z=+25.2)", (220, 38, 38)),
        ("M14 LR (+30.28,-19.99)", "-> ESC +Y FORE M1 (Tier 2 Z=+29.4)", (66, 175, 245)),
        ("M14 LL (-30.28,-19.99)", "-> ESC -Y FORE M3 (Tier 2 Z=+29.4)", (66, 175, 245)),
        ("M10 LUM (+9.72,+37.03)", "-> +Y Arch -> PDU J2 Micro-Fit", (14, 165, 233)),
        ("M10 TETH (0.00,+20.18)", "-> +Y Arch -> PDU J2 Micro-Fit", YEL_WARN),
        ("M10 BAR30 (+9.72,-12.58)", "-> I2C1 Bus (0x76) -> FC / PDU J8", GREEN_OK),
        ("M10 VENT (-9.72,-12.58)", "-> Vacuum Test Port (-10 inHg)", PURP_ACC),
        ("7x SPARE PORTS (4M14+3M10)", "-> Stock BR Blank Plugs (1.5 N-m)", TXT_MUTED),
    ]
    for ri, (c1, c2, col) in enumerate(port_rows):
        d.text((30, tbl_y + ri * 38), c1, fill=col, font=font(13, True, mono=True))
        d.text((30, tbl_y + ri * 38 + 16), "   " + c2, fill=TXT_MAIN, font=font(12, False, mono=True))

    # Top-Right: Top-Down Rear Bay Wire Lanes (rotated horizontal so wires fill wide panel!)
    draw_panel(
        im, d, 628, y0, 1274, 476, "4B", "Top-Down Rear-Bay Phase & Aux Routing (ZERO Crossing, 100% Outboard of Plates)",
        "Tier 1 (Z=+25.2): UR(M2) & UL(M4) straight in | Tier 2 (Z=+29.4): LR(M1) & LL(M3) nested aft risers -> drop onto fore pads",
        RAW_DIR / "p04_rear_wires_top.png",
        footer=[
            "+ +Y Starboard (6 pads): M2(UR) A=-159.2 / B=-154.8 / C=-150.5 (Tier 1) | M1(LR) A=-145.6 / B=-141.6 / C=-137.85 (Tier 2)",
            "+ -Y Port      (6 pads): M4(UL) A=-159.2 / B=-154.8 / C=-150.5 (Tier 1) | M3(LL) A=-145.6 / B=-141.6 / C=-137.85 (Tier 2)",
        ],
    )
    # Bottom-Right: Rear 3/4 Isometric Service Loop Arch View
    draw_panel(
        im, d, 628, y0 + 492, 1274, H - (y0 + 492) - 18, "4C", "Rear 3/4 Service Arches (Aft Service XT90 + Molex Micro-Fit 12-Pin J2 Disconnect)",
        "Pull sled forward 80mm to unplug ONLY 2 connectors (Aft XT90 + J2 Micro-Fit) for complete sled extraction!",
        RAW_DIR / "p04_rear_wires_iso.png",
        footer=[
            "+ 8AWG BAT+/GND service arches (242mm Red / 315mm Blk) fold cleanly above ESC -> Aft Service XT90 @ X=-88",
            "+ 4x Aux wires (Lumen +12V/GND/PWM + Fathom Slim 1-pair) hug +Y outside Upper Plate -> PDU J2 Molex 12P",
            "! 6-wire ESC DShot bundle exits bottom JST-SH via lower plate U-notch -> +Y arch -> PDU J2 (Pin 1 VBAT NC!)",
        ],
    )
    save_plate(im, "plate_04_endcap_15port_and_rear_wires.png")

    # =========================================================================
    # PLATE 05: INTERNAL SLED LAYOUT, PI 5 ACTIVE COOLER & SIGNAL ROUTING
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 05",
        "Phase 4A — Sled Avionics Layout, Pi 5 Active Cooler (SC1148) & Quiet Signal Looms",
        [
            ("12x M2.5x6 (PDU/FX/Pi5)", CYAN_ACC),
            ("4x M3x8 (FRONT FC) + 4x M3x18 (SPLICE)", ORANGE_HI),
            ("2x SC1148 PUSH-PINS (COOLER)", GREEN_OK),
            ("J3 PIN 1 VBAT DEPINNED (8S FC!)", RED_NO),
            ("13.6mm CLEAR TOP INTAKE PLENUM", YEL_WARN),
        ],
    )
    draw_panel(
        im, d, 18, y0, 1884, 468, "5A", "Top-Down Populated Option-A Sled (Aft -> Fore: PDU v3.1 -> Fathom-X -> Pi 5 + SC1148 -> Front Lucid H7 FC -> Cam)",
        "100A noisy traction isolated strictly to PORT (-Y); quiet signals, BEC power & reed reset isolated strictly to STARBOARD (+Y)!",
        RAW_DIR / "p05_sled_top.png",
        footer=[
            "+ Board order minimizes wire crossings: PDU(-12) --15mm--> Fathom-X(+3..+35) --12mm Cat5e--> Pi5(+49..+134) --UART--> FC(+138..+174)",
            "! CRITICAL: Verify Carrier PDU J3 Pin 1 (VBAT) wire is DEPINNED / NC before plugging into Lucid H7 (8S max; powered by 12V on J4!)",
        ],
    )
    draw_panel(
        im, d, 18, y0 + 484, 932, H - (y0 + 484) - 18, "5B", "Starboard (+Y) Quiet Signal Corridor (5V BEC + 12V FC + DShot + Reed)",
        "PDU J6 (2x 18AWG 5V/5A -> Pi5 GPIO) | J4 (2x 20AWG 12V -> FC) | J3 (7-wire DShot) | J9 (Reed)",
        RAW_DIR / "p05_sled_stbd.png",
        footer=[
            "+ 18AWG 5V BEC pair tucks into +Y recessed trough (Y=+33.5/+36.5) -> Pi 5 GPIO pins 2/4 (+5V) & 6/9 (GND)",
            "+ Reed switch twisted pair (270mm) runs tucked along +Y (Z=+25.4) straight into PDU J9 JST-GH 2P",
        ],
    )
    draw_panel(
        im, d, 968, y0 + 484, 934, H - (y0 + 484) - 18, "5C", "Port (-Y) Pi 5 Active Cooler (SC1148) & Tucked USB/UART Clearances",
        "Wire_IntCam_USB (Y=-25.5) & Wire_FC_ToPi_USB (Y=-33.0) stay 100% clear of SC1148 blower intake!",
        RAW_DIR / "p05_sled_port_cooler.png",
        footer=[
            "+ Press official SC1148 spring pins into Pi 5 Ø3.0mm cooler holes; plug 4-pin fan header into Pi 5 FAN",
            "+ 13.6mm open crown plenum between SC1148 top & Al WTE tube inner wall stirs dry air (CPU 43.7 C!)",
            "+ Pi 5 -> Lucid H7 uses rear TELEM1 JST-GH UART so front FC USB-C & microSD stay 100% open!",
        ],
    )
    save_plate(im, "plate_05_sled_avionics_and_pi_cooler.png")

    # =========================================================================
    # PLATE 06: 100A TRACTION DROP-IN HARNESS, CLAMPED XT90-S & DOME CAMERA
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 06",
        "Phase 4B & 5 — 100A Drop-In Traction Harness, Clamped XT90-S & Dome-Centered Camera",
        [
            ("2x M2.5x8 (XT90_KEEPER_CLAMP)", ORANGE_HI),
            ("2x DIN 464 M3x28 THUMBSCREWS", CYAN_ACC),
            ("4x M2x8 (BR-100126 CAM)", GREEN_OK),
            ("2x M3x8 (STARBOARD REED)", YEL_WARN),
            ("ZERO TRAPPED WIRES — DROP IN SIDEWAYS!", GREEN_OK),
        ],
    )
    draw_panel(
        im, d, 18, y0, 932, 980, "6A", "Port (-Y) Open-Sided Drop-In 8AWG ETFE Trunk + Clamped XT90-S",
        "Solder complete 8AWG harness ON THE BENCH first, then lay sideways into open -Y channel & bolt orange clamp!",
        RAW_DIR / "p06_port_xt90_dropin.png",
        footer=[
            "1. Pre-solder XT90-S (sled side) -> 8AWG Red (+) (208mm) to 100A MIDI -> 8mm bridge to Aft XT90 (+)",
            "2. Pre-solder XT90-S (-) -> 8AWG Blk (-) (252mm) straight to Aft XT90 (-); tap 20AWG pair to PDU J1 XT30",
            "3. Drop XT90-S into Sled_Fore 6-DOF pocket, snap 8AWG leads into open U-notches (-18 & -58), bolt Clamp",
            "! 4. Result: >150N one-hand plug/unplug right behind front dome with ZERO wires trapped through plastic!",
        ],
    )
    draw_panel(
        im, d, 968, y0, 934, 980, "6B", "Front Dome Bay: Optical Center Camera (0.0% Dist.), Open FC USB-C & Starboard Reed",
        "Battery_Front_Gate @ X=+196.8mm puts BR-100126 entrance pupil dead-center at X=+218.0mm dome CoC!",
        RAW_DIR / "p06_front_dome_gate.png",
        footer=[
            "+ 12-o'clock tunnel above camera is 100% OPEN: plug laptop USB-C or pull microSD with dome off!",
            "+ 9-o'clock (-Y) XT90-S unplugs in 2 seconds WITHOUT touching camera or removing sled!",
            "+ 3-o'clock (+Y, ~2:30) Littelfuse 59140 reed switch sits 16mm from dome -> hold N52 magnet to reboot",
            "+ Undo 2x DIN 464 M3x28 thumbscrews to swing camera gate aside & slide ManiaX 12S LiPo straight out",
        ],
    )
    save_plate(im, "plate_06_traction_power_and_battery_gate.png")

    # =========================================================================
    # PLATE 07: MOTOR POD & CUSTOM V2 316L KAPLAN PROPELLERS
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 07",
        "Phase 6A — Flipsky 5085 Front-Output-Shaft Pod, V2 316L Prop & Spinner Stackup (x4)",
        [
            ("16x M4x14 BH (MOTORS) + 16x M4x12 BH (NOSE)", ORANGE_HI),
            ("4x M5x20 (NOSE CONE) + 4x M6x16 (AFT SPINNER)", CYAN_ACC),
            ("4x M6x20 COUPLING NUTS + LOCTITE 243", RED_NO),
            ("4x Ø2x13.4 SHEAR PINS", YEL_WARN),
            ("CHECK CW (UR/LL) vs CCW (UL/LR)!", RED_NO),
        ],
    )
    draw_panel(
        im, d, 18, y0, 1210, 980, "7A", "Exploded Thruster Pod Stackup (Install Exact Left-to-Right Order!)",
        "Flipsky 5085 Front-Output-Shaft (wire-exit notch clocked 225°!) -> QuadShroud -> Ø2 Pin -> V2 316L Prop -> M6x20 Nut -> Aft Spinner",
        RAW_DIR / "p07_pod_exploded.png",
        footer=[
            "1. Clock Flipsky 5085 so 3x 14AWG wire exit notch points dead into 225° hollow vane; feed 3 leads gently through 42° chute",
            "2. Bolt motor to QuadShroud w/ 4x M4x14 ISO 7380 BH (Loctite 243 on motor aluminum threads ONLY — wipe excess off ASA!)",
            "3. Bolt Spinner_NoseBackplate (4x M4x12 BH + Loctite 243) -> direct-thread Motor_NoseCone (1x M5x20, NO Loctite!)",
            "4. Slide Ø8mm sleeve + insert Ø2x13.4mm shear pin -> slide V2 316L prop over pin -> torque M6x20 coupling nut (3.5 N-m + 243)",
            "5. Bolt orange Motor_AftSpinner into female rear of M6x20 coupling nut via M6x16 SHCS + Loctite 243 (2.5 N-m)",
        ],
    )
    draw_panel(
        im, d, 1246, y0, 656, 980, "7B", "Rear Handedness Check (Looking Forward at Tail)",
        "UR (Top-Right) & LL (Bot-Left) = CW | UL (Top-Left) & LR (Bot-Right) = CCW",
        RAW_DIR / "p07_quad_props_rear.png",
        footer=[
            "! VERIFY BEFORE TORQUING M6x20 NUTS:",
            "  UR (0 deg)   -> Squid_V96_Prop_..._V2_CW",
            "  UL (90 deg)  -> Squid_V96_Prop_..._V2_CCW",
            "  LL (180 deg) -> Squid_V96_Prop_..._V2_CW",
            "  LR (270 deg) -> Squid_V96_Prop_..._V2_CCW",
            "+ Radial tip clearance inside Ø100mm Kort 19A = 2.0mm",
            "+ Spin each prop by hand: ZERO scrape anywhere!",
        ],
    )
    save_plate(im, "plate_07_motor_pod_and_v2_316l_prop.png")

    # =========================================================================
    # PLATE 08: EXTERIOR WET MOTOR WHIP ROUTING & 113mm AFT BAY POTTING
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 08",
        "Phase 6B — Exterior 3-to-1 Water-Block Motor Splices & 113 mm Aft-Bay PUR Whip Routing",
        [
            ("4x Ø9.0mm 12/3 PUR WHIPS (~250mm EA)", ORANGE_HI),
            ("4x WLP-M14-9.5MM-HC PENETRATORS", RED_NO),
            ("SCOTCHCAST 2131 / MARINE EPOXY POTTING", CYAN_ACC),
            ("KEEP TOP Ø8mm BLEED CHIMNEY CLEAR!", YEL_WARN),
        ],
    )
    draw_panel(
        im, d, 18, y0, 932, 980, "8A", "Horizontal Cutaway (Z=+48) — 4x Potted Splice Boots & PUR U-Loops",
        "Each 3x14AWG motor bundle meets a Ø15.5x34mm potted boot @ X=-270..-304 -> Ø9.0mm PUR U-loop @ X=-336 -> M14 WLP!",
        RAW_DIR / "p08_aftbay_cutaway_top.png",
        footer=[
            "1. Trim Flipsky 14AWG motor leads to ~135mm past motor base (exiting 42° vane chute at X=-250)",
            "2. Cut 4x 240mm lengths of BR Ø9.0mm 12/3 PUR; install WLP-M14-9.5MM-HC seal & nut BEFORE soldering!",
            "3. Strip 30mm of outer PUR jacket; STAGGER-solder 3x 14AWG to 3x 12AWG + individual 3:1 adhesive sleeves",
            "! 4. Slide Ø18mm 3:1 adhesive boot over splice & INJECT marine potting epoxy between all 3 strands (water-block!)",
            "5. Clock smooth U-loops at X=-336 (UR +38.8,+5.5 | UL -38.8,+5.5 | LL -13.0,-36.5 | LR +13.0,-36.5)",
        ],
    )
    draw_panel(
        im, d, 968, y0, 934, 980, "8B", "Centerline Cutaway (Y=0) — Chin Lumen Sweep, Tether Exit & Bleed Chimney",
        "Cable_Lumen_R2 sweeps up at X=-263 AHEAD of all 4 splice boots; Tether exits straight aft to X=-695!",
        RAW_DIR / "p08_aftbay_cutaway_y0.png",
        footer=[
            "+ Cable_Lumen_R2 (Ø5.6mm, 515mm): routes up bottom belly chase -> sweeps +Y @ X=-263 -> M10 (+9.72,+37.03)",
            "+ Cable_Fathom_Tether (Ø4.0mm): exits M10 (0,+20.18) -> smooth S-curve to centerline -> Tailboom_Aft X=-695",
            "+ V9.9 TOP BLEED CHIMNEY (X=-286, Y=0): exits trapped aft-bay air automatically on launch -> keeps",
            "  seawater circulating directly across stock 6061-T6 BR-102993-007 endcap (ESC heat rejection!)",
        ],
    )
    save_plate(im, "plate_08_aft_bay_pur_potting.png")

    # =========================================================================
    # PLATE 09: WATERTIGHT POUR-FOAM (6/6 BAYS) & LOWER COOLING JACKET / BALLAST
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 09",
        "Phase 7 — Watertight 8 lb/ft³ Pour-Foam (3.53 L) & Lower Cooling Jacket / Belly Ballast",
        [
            ("3.53 L TOTAL (6/6 WATERTIGHT BAYS)", PURP_ACC),
            ("6x M3x14 + 4x M4x8 (ANCHOR RING)", ORANGE_HI),
            ("2x M4x14 (2x 191g BELLY BALLAST)", CYAN_ACC),
            ("2x M3x12 (CHIN LUMEN R2)", GREEN_OK),
            ("1.5mm EPDM WRAP CLEARS COOLING WINDOWS!", RED_NO),
        ],
    )
    draw_panel(
        im, d, 18, y0, 932, 980, "9A", "6x Watertight Upper Foam Bays (Pour Vertical, Flat Bulkhead Up -> Epoxy Seal!)",
        "ForeBlend_Aft/Nose_Upper + Tailboom_Mid_Upper + Tailboom_Aft + ONLY 2x UPPER QuadShrouds (UR & UL)!",
        RAW_DIR / "p09_upper_foam_bays.png",
        footer=[
            "1. Pour ONLY: ForeBlend_Nose_Up, ForeBlend_Aft_Up, UR+UL QuadShrouds (NOT LL/LR!), TailMid_Up & TailAft!",
            "2. Tape over Tailboom_Mid_Upper Ø8mm top bleed chimney exit just in case (walled solid inside cavity!)",
            "3. Pour US Composites 8 lb/ft³ 1:1 foam in 2 staged lifts; let cure 2 hrs; flush-trim foam with hacksaw blade",
            "! 4. Brush 2 coats of marine penetrating epoxy over EVERY exposed cut foam face (100% closed-cell seal!)",
            "+ Verified Hydrostatics: 13.62 kg dry | SW +0.211 kg (+7.4° pitch, BG_z 12.5mm) | FW (1x ballast) +0.034 kg",
        ],
    )
    draw_panel(
        im, d, 968, y0, 934, 980, "9B", "Lower Hull Clamshells: Cooling Slots, Recessed Lumen Bay & Flush Belly Ballast",
        "ForeBlend_Aft_Lower + ForeBlend_Nose_Lower + Tailboom_Mid_Lower (100% free-flooded, ZERO foam in lower!)",
        RAW_DIR / "p09_lower_cooling_ballast.png",
        footer=[
            "+ Clamp SendCutSend EndCap_Anchor_Ring onto BR-102993-007 (6x M3x14 + Loctite 243) -> bolt 4x QuadShrouds (4x M4x8)",
            "+ Stick 1.5mm EPDM grip pads ONLY on ForeBlend clamp bands (X=-198..-164, -68..+28, +96..+176) —",
            "!   DO NOT COVER the concentric R=56..64mm lower cooling windows or 20x7mm flank cooling slots!",
            "+ Drop Lumen R2 + M10 WLP straight through open U-slot in ForeBlend_Nose_Lower -> bolt 2x M3x12 from rear",
            "+ Bolt 2x BR-101039 (191g) ballast bars into ForeBlend_Aft_Lower belly pockets (2x M4x14; use 1x for FW)",
        ],
    )
    save_plate(im, "plate_09_foam_pour_and_lower_hull.png")

    # =========================================================================
    # PLATE 10: FINAL TOP-ENTRY CLOSURE, BAYONET NOSE & 3-TIER FIELD SERVICE
    # =========================================================================
    im, d, y0 = start_plate(
        W, H, "PLATE 10",
        "Phase 8 — Top-Entry Clamshell Closure, 25° Bayonet Nose & 3-Tier Service Access",
        [
            ("8x M4x18 TOP-ENTRY + 8x M4x16 RADIAL", ORANGE_HI),
            ("8x M4x22 AFTBLK + 4x M4x14 TAILTIP", CYAN_ACC),
            ("2x M5x8 SPRING PLUNGERS (NOSE BAYONET)", GREEN_OK),
            ("VACUUM TEST -10 inHg BEFORE EVERY DIVE!", RED_NO),
        ],
    )
    draw_panel(
        im, d, 18, y0, 932, 620, "10A", "Final Hull Closure (Top-Entry M4 Clamshells — ZERO Flipping Required!)",
        "Seat ForeBlend_Aft_Upper + ForeBlend_Nose_Upper onto alignment pins -> drive 8x M4x18 straight down from top!",
        RAW_DIR / "p10_top_entry_service.png",
        footer=[
            "1. Mate ForeBlend_Aft_Upper & ForeBlend_Nose_Upper via Ø7.5mm alignment pins -> torque 8x M4x18 top-entry",
            "   equator bolts evenly until 0.60mm Z=0 preload gap grips 4in Al WTE tube firmly (1.2 N-m, NO Loctite!)",
            "2. Drive 8x M4x16 radial ForeBlk bolts (QuadShroud inserts) + 8x M4x22 AftBlk + 2x M4x18 Tailboom equator",
            "3. Feed Fathom Slim tether + 4mm Dyneema Kellums grip into Tailboom_Aft -> bolt 4x M4x14 radial TailTip screws",
        ],
    )
    draw_panel(
        im, d, 968, y0, 934, 620, "10B", "Nose_Bezel_Fairing 4-Lug 25° Bayonet Twist-Lock + Spring Plungers",
        "Slide straight onto nose collar -> twist 25° CCW until BOTH M5x8 SS316 spring plungers click home!",
        RAW_DIR / "p10_bayonet_cutaway.png",
        footer=[
            "+ Thread 2x M5x8 SS316 pin-nose spring plungers (McMaster 84985A72) flush into Nose_Bezel_Fairing",
            "+ Push bezel flush to X=+176mm seam & twist 25° -> engages 4x 45° lugs (>1,100N pull-off retention!)",
            "+ Pull bezel off in 2 seconds (twist 25° CW) to access BR-100665 locking cord & acrylic dome!",
        ],
    )

    # Bottom 3-Tier Service Maintenance Strip
    sy = y0 + 636
    sh = H - sy - 18
    d.rectangle([18, sy, W - 18, sy + sh], fill=BG_CARD, outline=BORDER, width=1)
    d.rectangle([19, sy + 1, W - 19, sy + 42], fill=BG_HDR)
    d.text((32, sy + 12), "3-TIER FIELD & BENCH SERVICE ACCESS MATRIX (V9.9 ROV ENGINEER UPGRADE)", fill=ORANGE_HI, font=font(15, True))
    tiers = [
        ("TIER 1 — 30 SEC (NO TOOLS!)", "Battery Swap / USB-C / microSD / Hard Reboot",
         "• Hard Reboot (0 tools, stays sealed): Touch N52 magnet to 2:30 dome edge\n"
         "• Battery / USB-C / SD: Twist Bayonet Nose 25° CW -> pull cord -> pop dome\n"
         "• Unplug clamped XT90-S one-handed; undo 2x thumbscrews -> slide 12S out!", GREEN_OK),
        ("TIER 2 — 2 MIN (1 HEX KEY!)", "Full Tube-Off Avionics Bench Debugging",
         "• Leave ROV upright! Undo 8x top-entry M4x18 + 4x upper radial M4x16 (12)\n"
         "• Lift ForeBlend_Aft_Upper + ForeBlend_Nose_Upper straight off like a hood\n"
         "• Slide 4in Al WTE tube forward off rear O-rings -> ENTIRE sled exposed LIVE!", CYAN_ACC),
        ("TIER 3 — 5 MIN (2 PLUGS!)", "Complete Sled Extraction / ESC Service",
         "• After Tier 2 tube-off: pull sled 60mm forward off twin Ø5x15mm guide pins\n"
         "• Unplug ONLY 2 plugs: Aft Service XT90 + PDU J2 Molex 12-Pin Micro-Fit\n"
         "• Lift entire avionics sled clear! Dual-plate ESC stays bolted on endcap!", ORANGE_HI),
    ]
    tw_box = (W - 60 - 2 * 16) // 3
    for idx, (t1, t2, body, col) in enumerate(tiers):
        bx = 30 + idx * (tw_box + 16)
        by = sy + 54
        bh = sh - 68
        d.rectangle([bx, by, bx + tw_box, by + bh], fill=(20, 22, 26), outline=col, width=2)
        d.rectangle([bx, by, bx + tw_box, by + 30], fill=col)
        d.text((bx + 12, by + 6), t1, fill=(18, 18, 18), font=font(13, True, mono=True))
        d.text((bx + 12, by + 38), t2, fill=TXT_MAIN, font=font(15, True))
        for li, ln in enumerate(body.split("\n")):
            d.text((bx + 12, by + 66 + li * 25), ln, fill=TXT_MUTED, font=font(11, False, mono=True))
    save_plate(im, "plate_10_clamshell_closure_and_service.png")


if __name__ == "__main__":
    render_v99_raw_shots()
    compose_all_10_plates()
    print("=== ALL 10 V9.9 MANUAL PLATES GENERATED CLEANLY ===")
