"""Generate the 20-Plate High-Visual IKEA-Style Atlas for Project Squid V9.5 Final CDR.

Pushes the build manual heavily toward visuals (~85% visual diagrams / ~15% crisp callout text):
  - Every build phase/step gets its own dedicated 1880px annotated CAD plate with:
    * Top IKEA hardware pill strip (exact screw qty, thread, hex key, torque, LOCTITE vs NO LOCTITE badge)
    * Exploded assemblies, ghosted X-rays, section cutaways, and vector leader callouts / motion arrows
  - Saves all 20 plates cleanly into BOTH:
    * C:/Users/RYAN-PERSONAL/Engineering/Squid/docs/img/v95_manual/
    * C:/Users/RYAN-PERSONAL/.gemini/antigravity/brain/d8cb98bf-68fd-408d-b04f-47de2a117c4d/v95_manual/
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont
from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS = ROOT / "cad" / "parts"
ASM_SC = ROOT / "cad" / "asm_squid_rov.sc"
V94_IMG = ROOT / "docs" / "img" / "v94_guide"
V95_BLK = ROOT / "renders" / "v95_blockout"
RAW_DIR = ROOT / "renders" / "v95_manual_raw"
REV2_DIR = Path(r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v95_front_rev2")
BAY_DIR = Path(r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v95_bayonet")

OUT_DIR = ROOT / "docs" / "img" / "v95_manual"
ART_DIR = Path(r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v95_manual")

# Minimal Dark Engineering Style Guide (#121212 canvas, #1a1a1a flat cards, #d95a11/#f26c1d engineering orange)
BG_CANVAS = (18, 18, 18)
BG_CARD   = (26, 26, 26)
BG_HDR    = (34, 34, 34)
BORDER    = (54, 54, 54)
ORANGE    = (217, 90, 17)
ORANGE_HI = (242, 108, 29)
TXT_MAIN  = (242, 242, 242)
TXT_MUTED = (176, 176, 176)
GREEN_OK  = (56, 189, 120)
RED_NO    = (224, 72, 72)
CYAN_ACC  = (66, 175, 245)
YEL_WARN  = (234, 179, 8)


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


def crop_fit(im: Image.Image, tw: int, th: int, pad_frac: float = 0.06) -> Image.Image:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    bg = rgb.getpixel((6, 6))
    dark_bg = (bg[0] < 24 and bg[1] < 24 and bg[2] < 24)
    xmin, ymin, xmax, ymax = w, h, 0, 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if dark_bg:
                hit = (r > 22 or g > 22 or b > 22)
            else:
                hit = (r < 176 or g < 176 or b < 176) or (max(r, g, b) - min(r, g, b) > 35)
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
    w: int,
    h: int,
    badge: str,
    title: str,
    hw_pills: List[Tuple[str, Tuple[int, int, int]]] | None = None,
) -> Tuple[Image.Image, ImageDraw.ImageDraw, int]:
    """IKEA-style dark engineering header with optional hardware/tool pills right in the header bar."""
    im = Image.new("RGB", (w, h), BG_CANVAS)
    d = ImageDraw.Draw(im)
    hdr_h = 74 if not hw_pills else 104
    d.rectangle([0, 0, w, hdr_h], fill=BG_CARD)
    d.line([(0, hdr_h), (w, hdr_h)], fill=BORDER, width=1)
    bw = max(96, len(badge) * 11 + 26)
    d.rectangle([18, 14, 18 + bw, 54], fill=ORANGE)
    d.text((18 + 13, 22), badge, fill=(255, 255, 255), font=font(19, True, mono=True))
    d.text((18 + bw + 16, 17), title, fill=TXT_MAIN, font=font(23, True))
    d.line([(0, hdr_h), (18 + bw, hdr_h)], fill=ORANGE_HI, width=3)

    if hw_pills:
        px = 18
        py = 64
        f_p = font(13, True, mono=True)
        for label, col in hw_pills:
            tw = int(d.textlength(label, font=f_p)) + 20
            d.rectangle([px, py, px + tw, py + 28], fill=(22, 24, 28), outline=col, width=2)
            d.rectangle([px, py, px + 6, py + 28], fill=col)
            d.text((px + 12, py + 6), label, fill=TXT_MAIN if col != RED_NO else (255, 190, 190), font=f_p)
            px += tw + 10
    return im, d, hdr_h + 14


def draw_panel(
    im: Image.Image,
    d: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    step_num: str,
    title: str,
    spec: str,
    img_path: Path | None = None,
    *,
    pad_frac: float = 0.05,
    accent: Tuple[int, int, int] = ORANGE_HI,
    footer: List[str] | None = None,
) -> Tuple[int, int, int, int]:
    d.rectangle([x, y, x + w, y + h], fill=BG_CARD, outline=BORDER, width=1)
    cap_h = 52
    d.rectangle([x + 1, y + 1, x + w - 1, y + cap_h], fill=BG_HDR)
    d.line([(x + 1, y + cap_h), (x + w - 1, y + cap_h)], fill=BORDER, width=1)
    f_b = font(16, True, mono=True)
    tw_b = int(d.textlength(step_num, font=f_b))
    bw = max(36, tw_b + 16)
    d.rectangle([x + 10, y + 9, x + 10 + bw, y + 43], fill=accent)
    d.text((x + 10 + (bw - tw_b) // 2, y + 16), step_num, fill=(255, 255, 255), font=f_b)
    tx = x + 10 + bw + 12
    d.text((tx, y + 7), title, fill=TXT_MAIN, font=font(16, True))
    d.text((tx, y + 30), spec, fill=TXT_MUTED, font=font(12, False))

    foot_h = (len(footer) * 20 + 12) if footer else 0
    ix, iy = x + 1, y + cap_h + 1
    iw, ih = w - 2, h - cap_h - foot_h - 2
    if img_path is not None and img_path.exists():
        sub = crop_fit(Image.open(img_path), iw, ih, pad_frac=pad_frac)
        im.paste(sub, (ix, iy))

    if footer:
        fy = y + h - foot_h
        d.rectangle([x + 1, fy, x + w - 1, y + h - 1], fill=(22, 22, 22))
        d.line([(x + 1, fy), (x + w - 1, fy)], fill=BORDER, width=1)
        for i, line in enumerate(footer):
            col = ORANGE_HI if line.startswith("! ") else (GREEN_OK if line.startswith("+ ") else (RED_NO if line.startswith("X ") else TXT_MAIN))
            txt = line[2:] if line[:2] in ("! ", "+ ", "X ") else line
            d.text((x + 12, fy + 6 + i * 20), txt, fill=col, font=font(12, bold=line[:2] in ("! ", "X "), mono=True))
    return ix, iy, iw, ih


def draw_arrow(d: ImageDraw.ImageDraw, p0: Tuple[int, int], p1: Tuple[int, int], col=ORANGE_HI, width: int = 4, head: int = 14) -> None:
    d.line([p0, p1], fill=col, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a1 = ang + math.radians(150)
    a2 = ang - math.radians(150)
    q1 = (int(p1[0] + head * math.cos(a1)), int(p1[1] + head * math.sin(a1)))
    q2 = (int(p1[0] + head * math.cos(a2)), int(p1[1] + head * math.sin(a2)))
    d.polygon([p1, q1, q2], fill=col)


def draw_callout(d: ImageDraw.ImageDraw, target: Tuple[int, int], box_xy: Tuple[int, int], text: str, col=ORANGE_HI) -> None:
    f = font(12, True, mono=True)
    lines = text.split("\n")
    bw = max(int(d.textlength(ln, font=f)) for ln in lines) + 16
    bh = len(lines) * 16 + 10
    bx, by = box_xy
    # Connect nearest corner/edge center to target
    cx = max(bx, min(target[0], bx + bw))
    cy = max(by, min(target[1], by + bh))
    d.line([(cx, cy), target], fill=col, width=2)
    d.ellipse([target[0] - 4, target[1] - 4, target[0] + 4, target[1] + 4], fill=col, outline=(255, 255, 255), width=1)
    d.rectangle([bx, by, bx + bw, by + bh], fill=(20, 22, 26), outline=col, width=2)
    for i, ln in enumerate(lines):
        d.text((bx + 8, by + 5 + i * 16), ln, fill=(248, 248, 248), font=f)


def save_plate(im: Image.Image, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    dst1 = OUT_DIR / name
    dst2 = ART_DIR / name
    im.save(dst1)
    shutil.copy2(dst1, dst2)
    print(f"  Saved {name} ({im.width}x{im.height})", flush=True)


def render_extra_exploded_shots() -> None:
    """Render 7 crisp new exploded / dedicated close-up CAD shots for the 20-plate IKEA visual atlas."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Rendering dedicated IKEA exploded & zoomed CAD views ===", flush=True)

    # 1. Exploded Sled Splice (Sled_Aft + Sled_Fore separated by +45mm + 4x M3x18 splice screws floating in between!)
    MINI_SLED = RAW_DIR / "_mini_sled_exp.sc"
    SC.run_script([
        SC.insert_design(PARTS / "00_squid_cots_core.sc", name="A0", parent="root"),
        SC.insert_design(PARTS / "01_internal_sled.sc", name="A1", parent="root"),
        SC.insert_design(PARTS / "06_hull_cables_fasteners.sc", name="A6", parent="root"),
        SC.cmd("browser.toggle_reference"),
    ], save_file=MINI_SLED, timeout=120, force_overwrite=True)
    ev_s = SC.eval_design(MINI_SLED)
    s_all = [b["name"] for b in ev_s["bodies"]]

    def s_drop(keep_prefixes):
        keep = {n for n in s_all if any(n.startswith(p) for p in keep_prefixes)}
        return [n for n in s_all if n not in keep]

    # Shot A: Exploded Sled_Aft <-> Sled_Fore splice (Step 5)
    SC.snapshot_cad(
        MINI_SLED, RAW_DIR / "raw_ikea_sled_splice_exp.png",
        commands=[
            SC.remove_bodies(s_drop(("Sled_Aft", "Sled_Fore", "Screw_SledSplice_"))),
            SC.cmd("solid.move", bodies=["Sled_Fore"], translate=["48 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Screw_SledSplice_M3_1", "Screw_SledSplice_M3_2", "Screw_SledSplice_M3_3", "Screw_SledSplice_M3_4"], translate=["22 mm", "0 mm", "0 mm"]),
        ],
        camera={"target": [18, 0, -6], "yaw": -0.68, "pitch": 0.28, "distance": 460},
        bodies=[
            "Sled_Aft:color=#334155", "Sled_Fore:color=#475569",
            "Screw_SledSplice_M3_1:color=#f26c1d", "Screw_SledSplice_M3_2:color=#f26c1d",
            "Screw_SledSplice_M3_3:color=#f26c1d", "Screw_SledSplice_M3_4:color=#f26c1d",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # Shot B: Top-Down Populated 5-Board Deck (Step 6 — crystal clear board orientation!)
    SC.snapshot_cad(
        MINI_SLED, RAW_DIR / "raw_ikea_boards_topdown.png",
        commands=[SC.remove_bodies(s_drop((
            "Sled_Aft", "Sled_Fore", "Battery_Front_Gate", "Ref_Carrier_PDU", "Ref_FathomX", "Ref_PiZero",
            "Ref_FC_LucidH7", "Ref_Compass_IST8310", "Ref_Fuse_100A", "Ref_Camera_USB", "Ref_ReedSwitch_59140",
            "Screw_PDU_", "Screw_FathomX_", "Screw_PiZero_", "Screw_FC_", "Screw_Cam_", "Screw_ReedSwitch_",
        )))],
        camera={"target": [26, 2, 16], "yaw": -1.57, "pitch": 1.24, "distance": 430},
        bodies=[
            "Sled_Aft:color=#334155", "Sled_Fore:color=#475569", "Battery_Front_Gate:color=#e85d04",
            "Ref_ReedSwitch_59140:color=#f26c1d", "Ref_Carrier_PDU:color=#2563eb",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # Shot C: Exploded Zero-Machining Aft Cold-Pod Stack (Step 8!)
    SC.snapshot_cad(
        MINI_SLED, RAW_DIR / "raw_ikea_aft_exploded.png",
        commands=[
            SC.remove_bodies(s_drop((
                "Ref_WTE_EndCap_Aft", "EndCap_Anchor_Ring", "Screw_EndCapRing_",
                "Rear_ESC_Bracket", "Dowel_FlangeStandoff_", "Ref_ESC_4in1", "Screw_ESC_",
            ))),
            SC.cmd("solid.move", bodies=["EndCap_Anchor_Ring"], translate=["-34 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=[f"Screw_EndCapRing_M3_{i}" for i in range(1, 7)], translate=["-58 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Rear_ESC_Bracket"], translate=["+32 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Dowel_FlangeStandoff_M3_1", "Dowel_FlangeStandoff_M3_2"], translate=["+56 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Ref_ESC_4in1"], translate=["+32 mm", "0 mm", "+28 mm"]),
            SC.cmd("solid.move", bodies=[f"Screw_ESC_M3_{i}" for i in range(1, 5)], translate=["+32 mm", "0 mm", "+44 mm"]),
        ],
        camera={"target": [-185, 0, 14], "yaw": -2.35, "pitch": 0.24, "distance": 330},
        bodies=[
            "EndCap_Anchor_Ring:color=#f26c1d", "Rear_ESC_Bracket:color=#38bdf8",
            "Dowel_FlangeStandoff_M3_1:color=#eab308", "Dowel_FlangeStandoff_M3_2:color=#eab308",
            "Ref_WTE_EndCap_Aft:color=#475569", "Ref_ESC_4in1:color=#146c5e",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # Shot D: Battery Insert & Drawer Docking View (Step 10)
    SC.snapshot_cad(
        MINI_SLED, RAW_DIR / "raw_ikea_battery_slide.png",
        commands=[
            SC.remove_bodies(s_drop((
                "Sled_Aft", "Sled_Fore", "Battery_Front_Gate", "XT90_Keeper_Clamp", "Ref_LiPo_12S_Stick",
                "Ref_Camera_USB", "Ref_FC_LucidH7", "Ref_PiZero", "Ref_Carrier_PDU", "Ref_FathomX",
                "Conn_Pack_XT90", "Screw_BatStop_", "Screw_XT90Clamp_", "Ref_ReedSwitch_59140",
            ))),
            SC.cmd("solid.move", bodies=["Ref_LiPo_12S_Stick"], translate=["+95 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Battery_Front_Gate", "Ref_Camera_USB", "Screw_BatStop_M3_1", "Screw_BatStop_M3_2"], translate=["+135 mm", "0 mm", "0 mm"]),
        ],
        camera={"target": [75, -10, -4], "yaw": -0.78, "pitch": 0.24, "distance": 510},
        bodies=[
            "Sled_Aft:color=#334155", "Sled_Fore:color=#475569",
            "Battery_Front_Gate:color=#e85d04", "XT90_Keeper_Clamp:color=#f26c1d",
            "Conn_Pack_XT90:color=#eab308", "Ref_LiPo_12S_Stick:color=#2563eb",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # Shot E: Exploded Single Kort 19A Thruster Pod (Step 11-12!)
    MINI_POD = RAW_DIR / "_mini_pod_exp.sc"
    SC.run_script([
        SC.insert_design(PARTS / "02_quad_shroud_module.sc", name="A2", parent="root"),
        SC.insert_design(PARTS / "05_quad_cables_fasteners.sc", name="A5", parent="root"),
        SC.cmd("browser.toggle_reference"),
    ], save_file=MINI_POD, timeout=120, force_overwrite=True)
    ev_p = SC.eval_design(MINI_POD)
    p_all = [b["name"] for b in ev_p["bodies"]]
    pod_keep = (
        "QuadShroud_Quadrant", "Ref_F5085_Motor", "Spinner_NoseBackplate", "Motor_NoseCone",
        "Ref_Propeller_", "Nut_PropCoupling_M6", "Motor_AftSpinner",
        "Screw_OutrunnerBase_", "Screw_NoseBackplate_", "Screw_NoseCone_",
        "Dowel_PropDrive_2mm", "Screw_AftSpinner_M6",
    )
    p_drop = [n for n in p_all if not any(n.startswith(k) for k in pod_keep)]
    prop_b = [n for n in p_all if n.startswith("Ref_Propeller_")]
    SC.snapshot_cad(
        MINI_POD, RAW_DIR / "raw_ikea_pod_exploded.png",
        commands=[
            SC.remove_bodies(p_drop),
            SC.cmd("solid.move", bodies=["Ref_F5085_Motor"], translate=["+52 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Spinner_NoseBackplate"] + [n for n in p_all if n.startswith("Screw_NoseBackplate_")], translate=["+92 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Motor_NoseCone"] + [n for n in p_all if n.startswith("Screw_NoseCone_")], translate=["+138 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Dowel_PropDrive_2mm"], translate=["-16 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=prop_b, translate=["-34 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Nut_PropCoupling_M6"], translate=["-68 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Motor_AftSpinner"], translate=["-96 mm", "0 mm", "0 mm"]),
            SC.cmd("solid.move", bodies=["Screw_AftSpinner_M6"], translate=["-136 mm", "0 mm", "0 mm"]),
        ],
        camera={"target": [-185, 93, 93], "yaw": -0.68, "pitch": 0.22, "distance": 430},
        bodies=[
            "QuadShroud_Quadrant:color=#334155", "Ref_F5085_Motor:color=#64748b",
            "Spinner_NoseBackplate:color=#f26c1d", "Motor_NoseCone:color=#1e293b",
            "Motor_AftSpinner:color=#1e293b", "Nut_PropCoupling_M6:color=#eab308",
            "Screw_AftSpinner_M6:color=#22c55e", "Dowel_PropDrive_2mm:color=#38bdf8",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # Shot F: Tailboom_Aft + Fathom Slim Tether & X=-687.5 Strain-Relief Groove Zoom (Step 21!)
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "raw_ikea_tail_tether_zoom.png",
        commands=None,
        camera={"target": [-580, 0, 0], "yaw": -0.72, "pitch": 0.24, "distance": 340},
        bodies=[
            "Tailboom_Aft:opacity=0.62,color=#475569",
            "Tailboom_Mid_Upper:color=#334155", "Tailboom_Mid_Lower:color=#334155",
            "Cable_Fathom_Tether:color=#eab308",
        ],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )

    # Shot G: Aft-Looking 3D Thruster View (Step 13!)
    SC.snapshot_cad(
        ASM_SC, RAW_DIR / "raw_ikea_aft_3d.png",
        commands=None,
        camera={"target": [-240, 0, 0], "yaw": 2.86, "pitch": 0.14, "distance": 580},
        bodies=["Cable_Fathom_Tether:color=#eab308"],
        width=1280, height=780, quality="fine", no_grid=True, no_axes=True,
    )
    print("  Finished all 7 new exploded/zoomed CAD views!", flush=True)


def _draw_screw_icon(d: ImageDraw.ImageDraw, x: int, y: int, dia_px: int, len_px: int, label: str, sub: str, badge_col=ORANGE_HI) -> None:
    """Proportional IKEA-style silhouette screw/insert diagram."""
    d.rectangle([x, y, x + 216, y + 66], fill=(22, 24, 28), outline=BORDER, width=1)
    d.rectangle([x, y, x + 5, y + 66], fill=badge_col)
    # Screw silhouette centered vertically on left
    sx, sy = x + 22, y + 33
    hw = max(6, int(dia_px * 1.5))
    hh = max(6, int(dia_px * 1.1))
    d.rectangle([sx, sy - hw // 2, sx + hh, sy + hw // 2], fill=(200, 208, 220), outline=(255, 255, 255), width=1)
    d.rectangle([sx + hh, sy - dia_px // 2, sx + hh + len_px, sy + dia_px // 2], fill=(160, 170, 185))
    # Thread hatch
    for tx in range(sx + hh + 3, sx + hh + len_px - 1, 4):
        d.line([(tx, sy - dia_px // 2), (tx, sy + dia_px // 2)], fill=(90, 98, 110), width=1)
    d.text((x + 86, y + 10), label, fill=TXT_MAIN, font=font(14, True, mono=True))
    d.text((x + 86, y + 32), sub, fill=TXT_MUTED, font=font(11, False))


def compose_all_20_plates() -> None:
    print("=== Composing all 20 High-Visual IKEA Atlas Plates ===", flush=True)

    # PLATE 00: Parts + Hardware Visual Silhouette Legend
    im, d, y0 = start_plate(
        1880, 1340, "BOX 0",
        "WHAT'S IN THE BOX — 17 UNIQUE (28 TOTAL) ASA PRINTS & VISUAL FASTENER LEGEND",
        [("28x ASA PARTS (5.1 kg)", ORANGE_HI), ("117 FASTENERS + 25 INSERTS + 2 STANDOFFS", CYAN_ACC), ("0 ENDCAP MACHINING", GREEN_OK), ("NO LOCTITE ON ASA!", RED_NO)],
    )
    pw, ph, gap = 596, 420, 18
    cards0 = [
        ("A", "Internal Dry Sled (4 Parts — 15% Gyroid)", "Sled_Aft · Sled_Fore · Orange Gate · Orange XT90_Clamp", RAW_DIR / "raw_v95_sled_option_a.png"),
        ("B", "4x Kort 19A Pods (16 Parts — 100% SOLID)", "QuadShroud x4 · Backplate/NoseCone/AftSpinner x4", V94_IMG / "guide_03_quad_thruster.png"),
        ("C", "3x Upper Clamshells (100% SOLID + Pour Bays)", "Fore_Nose (235g) · Fore_Aft (301g) · Tail_Mid (439g)", RAW_DIR / "raw_upper_exterior.png"),
        ("D", "3x Lower Clamshells (100% SOLID Free-Flood)", "Recessed chin beam scoop + 3 flush ballast pockets", RAW_DIR / "raw_lower_belly_pockets.png"),
        ("E", "Bayonet Nose_Bezel_Fairing (100% SOLID)", "4-lug 25° bayonet tracks + 2x flush M5 plunger bores", BAY_DIR / "raw_bezel_inside_tracks.png"),
        ("F", "Tailboom_Aft + 3x Orange Spacers (100% SOLID)", "Integral Ø18mm tether sleeve + 3x 30.3g belly spacers", RAW_DIR / "raw_tailboom_aft_mouth.png"),
    ]
    for i, (tag, t1, t2, pimg) in enumerate(cards0):
        col, row = i % 3, i // 3
        draw_panel(im, d, 20 + col * (pw + gap), y0 + row * (ph + gap), pw, ph, tag, t1, t2, pimg, pad_frac=0.05)

    # Bottom IKEA Hardware Visual Strip (16 iconic silhouettes)
    hy = y0 + 2 * (ph + gap) + 4
    d.rectangle([20, hy, 1860, 1322], fill=BG_CARD, outline=BORDER, width=1)
    d.rectangle([21, hy + 1, 1859, hy + 34], fill=BG_HDR)
    d.text((34, hy + 8), "VISUAL HARDWARE BAG KEY — ORANGE = LOCTITE 243 (METAL ONLY!)   |   CYAN = NO LOCTITE (ASA PLASTIC)   |   GREEN = TOOL-FREE / SPECIAL", fill=TXT_MAIN, font=font(13, True, mono=True))
    hw_items = [
        (4, 16, "4x M2x8", "1.5mm · Cam", CYAN_ACC),
        (5, 14, "12x M2.5x6", "2.0mm · Boards", CYAN_ACC),
        (5, 18, "2x M2.5x8", "2.0mm · XT90", CYAN_ACC),
        (6, 18, "6x M3x8", "2.5mm · FC+Reed", CYAN_ACC),
        (6, 22, "4x M3x10 BH", "2.0mm · ESC", ORANGE_HI),
        (6, 26, "2x M3x12", "2.5mm · Lumen", ORANGE_HI),
        (6, 30, "6x M3x14", "2.5mm · Ring", ORANGE_HI),
        (6, 36, "4x M3x18", "2.5mm · Splice", CYAN_ACC),
        (8, 38, "2x DIN 464", "Hand · Gate", GREEN_OK),
        (8, 18, "4x M4x8", "3.0mm · Ring", ORANGE_HI),
        (8, 22, "16x M4x10BH", "2.5mm · Rotor", ORANGE_HI),
        (8, 28, "23x M4x14", "Base/Tail/Bal", ORANGE_HI),
        (8, 32, "8x M4x16", "3.0mm · Fore", CYAN_ACC),
        (8, 36, "10x M4x18", "3.0mm · Equat", CYAN_ACC),
        (8, 42, "8x M4x22", "3.0mm · Tail", CYAN_ACC),
        (10, 26, "2x M5 Plung", "2.0mm · Bezel", GREEN_OK),
    ]
    for idx, (dp, lp, l1, l2, col) in enumerate(hw_items):
        col_i, row_i = idx % 8, idx // 8
        _draw_screw_icon(d, 30 + col_i * 228, hy + 46 + row_i * 76, dp, lp, l1, l2, col)
    save_plate(im, "plate_00_parts_inventory.png")

    # PLATE 01: Keep our crisp vector Zero-Machining Blueprint (`plate_01_endcap_machining.png` already saved cleanly — skip overwrite!)
    # PLATE 02: Heat-set inserts (with crisp visual callouts!)
    im, d, y0 = start_plate(
        1880, 860, "STEP 3",
        "PRESS 25x BRASS HEAT-SET THREADED INSERTS (235–245 °C)",
        [("12x M2.5x4.0 SHORT!", ORANGE_HI), ("4x M3x4.0 SHORT!", ORANGE_HI), ("2x M3x6.8", CYAN_ACC), ("4x M2x4.8", CYAN_ACC), ("3x M4x6.0", GREEN_OK)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 910, 720, "3A", "Dry Sled — 22x Inserts (Sled_Aft + Sled_Fore + Gate)", "Deck inserts MUST be 4.0mm SHORT (keeps >=2.0mm floor above LiPo chute!)",
                                    RAW_DIR / "raw_ikea_boards_topdown.png", footer=["! Sled_Aft: 4x M2.5 (PDU) | Sled_Fore: 8x M2.5 (FX+Pi), 4x M3 (FC), 2x M3x6.8 (6-o'clock Gate) | Gate: 4x M2"])
    draw_callout(d, (ix1 + 465, iy1 + 195), (ix1 + 35, iy1 + 100), "4x M2.5x4.0 SHORT\nSled_Aft (PDU)", ORANGE_HI)
    draw_callout(d, (ix1 + 455, iy1 + 330), (ix1 + 35, iy1 + 285), "4x M2.5x4.0 SHORT\nSled_Fore (Fathom-X)", ORANGE_HI)
    draw_callout(d, (ix1 + 455, iy1 + 445), (ix1 + 595, iy1 + 315), "4x M2.5x4.0 SHORT\nSled_Fore (Pi 5)", ORANGE_HI)
    draw_callout(d, (ix1 + 455, iy1 + 555), (ix1 + 595, iy1 + 455), "4x M3x4.0 SHORT\nSled_Fore (Lucid H7 FC)", ORANGE_HI)
    draw_callout(d, (ix1 + 455, iy1 + 605), (ix1 + 35, iy1 + 520), "2x M3x6.8 (Gate Stops)\n+ 4x M2x4.8 (Camera)", CYAN_ACC)

    ix2, iy2, iw2, ih2 = draw_panel(im, d, 950, y0, 910, 720, "3B", "Belly Ballast — 3x M4x6.0 Inserts (Lower Clamshells)", "ForeBlend_Aft_Lower (-140, -76) + Tailboom_Mid_Lower (-315)",
                                    RAW_DIR / "raw_ballast_inserts.png", footer=["+ Press squarely from underside into Ø5.6mm bosses -> -0.2mm below flush, cool 30s"])
    draw_callout(d, (ix2 + 325, iy2 + 470), (ix2 + 35, iy2 + 110), "BAY 1: 1x M4x6.0\nTailboom_Mid (-315)", GREEN_OK)
    draw_callout(d, (ix2 + 565, iy2 + 345), (ix2 + 525, iy2 + 500), "BAY 2 & 3: 2x M4x6.0\nForeBlend_Aft (-140, -76)", GREEN_OK)
    save_plate(im, "plate_02_heatset_inserts.png")

    # PLATE 03: Carrier PDU v3.1 Bench Smoke Test & Pinout Callout Visual
    im, d, y0 = start_plate(
        1880, 860, "STEP 4",
        "CARRIER PDU v3.1 BENCH SMOKE TEST (MANDATORY GATE-2 CHECK BEFORE HULL!)",
        [("44.4 V @ 200 mA LIMIT", ORANGE_HI), ("J3 PIN 1 = OPEN (NC!)", RED_NO), ("J4 = 12.00 V", GREEN_OK), ("J6 = 5.05 V", GREEN_OK), ("J9 SHORT = 0 V RESET", CYAN_ACC)],
    )
    ix, iy, iw, ih = draw_panel(im, d, 20, y0, 1140, 720, "4A", "Carrier PDU v3.1 — Annotated 3D Connector & Test Map",
                                "4-Layer ENIG · 0 ERC / 0 DRC · +35.4 dB CISPR-32 Margin · U1 40W + U2 30W", V94_IMG / "guide_pdu_3d_iso.png", pad_frac=0.07)
    draw_callout(d, (ix + 145, iy + 275), (ix + 24, iy + 55), "J1 XT30 (12S IN)\n44.4V @ 200mA", YEL_WARN)
    draw_callout(d, (ix + 290, iy + 205), (ix + 260, iy + 32), "F1 5A FUSE + J2 12P\n(Aft Umbilical)", CYAN_ACC)
    draw_callout(d, (ix + 830, iy + 545), (ix + 775, iy + 575), "J3 ESC+PWM: PIN 1 = NC!\nVERIFY ∞ Ω BEFORE FC!", RED_NO)
    draw_callout(d, (ix + 740, iy + 495), (ix + 600, iy + 180), "J9 REED RESET\nShort=0V | Open=ON", GREEN_OK)
    draw_callout(d, (ix + 905, iy + 415), (ix + 835, iy + 65), "J6 5V/5A (Pi 5)\nJ4 12V (FC) · J5 (FX)", ORANGE_HI)

    # Right panel: Visual 4-Step Multimeter Check Cards
    rx, ry, rw, rh = 1180, y0, 680, 720
    rix, riy, riw, rih = draw_panel(im, d, rx, ry, rw, rh, "4B", "4-POINT PASS/FAIL BENCH CHECK", "Confirm ALL 4 green checks before plugging Pi 5 or Lucid H7", None, accent=GREEN_OK)
    d.rectangle([rix, riy, rix + riw, riy + rih], fill=(22, 24, 28))
    checks4 = [
        ("1. POWER-OFF OHMS (DMM Ω)", "J3 Pin 1 -> J1(+) = ∞ Ω (OPEN!)\nJ1(+/-), J4(+/-), J6(+/-) > 10 kΩ", RED_NO),
        ("2. RAIL VOLTAGES (44.4V @ 200mA)", "Idle < 35 mA | LED1 + LED2 + LED3 ON\nJ4 = 12.00 V | J6 = 5.05 V | J8.1 = 3.30 V", GREEN_OK),
        ("3. J9 REED HARD-RESET TEST", "Jumper J9 -> LED2 & LED3 OFF (0.0 V)\nRelease J9 -> clean soft-start to 12V/5V!", CYAN_ACC),
        ("4. LEAK & I2C BUS CHECK", "Wet finger on J7 -> J8.4 snaps < 0.2 V\nI2C: 0x40 INA238 · 0x76 Bar30 · 0x0E IST", ORANGE_HI),
    ]
    cy = riy + 24
    for ch_h, ch_b, col in checks4:
        d.rectangle([rix + 18, cy, rix + riw - 18, cy + 146], fill=(30, 34, 40), outline=col, width=2)
        d.rectangle([rix + 18, cy, rix + 26, cy + 146], fill=col)
        d.text((rix + 40, cy + 14), ch_h, fill=col, font=font(16, True, mono=True))
        d.multiline_text((rix + 40, cy + 48), ch_b, fill=TXT_MAIN, font=font(15, False, mono=True), spacing=10)
        cy += 162
    save_plate(im, "plate_03_pdu_smoke_test.png")

    # PLATE 04: Steps 5-6 — Exploded Sled Splice + Top-Down 5-Board Placement
    im, d, y0 = start_plate(
        1880, 860, "STEP 5-6",
        "SPLICE INTERNAL DRAWER (X = 0) & BOLT ALL 5 AVIONICS BOARDS",
        [("4x M3x18 SPLICE (NO LOCTITE)", CYAN_ACC), ("12x M2.5x6 BOARDS", CYAN_ACC), ("4x M3x8 FC + GROMMETS", CYAN_ACC), ("4x M2x8 CAM", CYAN_ACC), ("2x M3x8 REED", CYAN_ACC)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 910, 720, "5", "Exploded X=0 Sled Splice + EPDM Preload Strips",
                                    "Butt X=0 flat -> drive 4x M3x18 SHCS (2.5mm hex, 0.5 N·m) -> stick 2mm EPDM under roof", RAW_DIR / "raw_ikea_sled_splice_exp.png")
    draw_arrow(d, (ix1 + 560, iy1 + 290), (ix1 + 470, iy1 + 310), ORANGE_HI, 5, 16)
    draw_callout(d, (ix1 + 480, iy1 + 305), (ix1 + 575, iy1 + 120), "4x M3x18 SHCS\nNO LOCTITE (ASA)", ORANGE_HI)

    ix2, iy2, iw2, ih2 = draw_panel(im, d, 950, y0, 910, 720, "6", "Top-Down Board Orientation (Aft = Top -> Fore = Bottom)",
                                    "PDU (-102..-12) -> Fathom-X (+3..+35) -> Pi 5 (+49..+134) -> FRONT Lucid H7 FC (+138..+174)", RAW_DIR / "raw_ikea_boards_topdown.png")
    draw_callout(d, (ix2 + 465, iy2 + 195), (ix2 + 35, iy2 + 115), "PDU v3.1 (4x M2.5x6)\nJ1/J2 FACE AFT (TOP)", CYAN_ACC)
    draw_callout(d, (ix2 + 455, iy2 + 335), (ix2 + 35, iy2 + 310), "Fathom-X (4x M2.5x6)\nRJ45 FACES FORE (DOWN)", GREEN_OK)
    draw_callout(d, (ix2 + 455, iy2 + 445), (ix2 + 600, iy2 + 275), "Pi 5 (4x M2.5x6)\nUSB/RJ45 FACE AFT (UP)", ORANGE_HI)
    draw_callout(d, (ix2 + 455, iy2 + 560), (ix2 + 545, iy2 + 510), "FRONT LUCID H7 FC (4x M3x8)\nUSB-C & SD FACE FORE (+X)!", GREEN_OK)
    save_plate(im, "plate_04_sled_splice_boards.png")

    # PLATE 05: Step 7A — Zero-Trapped Open-Sided -Y 8 AWG Drop-In Harness + XT90_Keeper_Clamp
    im, d, y0 = start_plate(
        1880, 860, "STEP 7A",
        "PRE-SOLDER 8 AWG TRUNK ON BENCH -> DROP SIDEWAYS INTO OPEN -Y CHASE & BOLT XT90 VISE",
        [("8 AWG ETFE TRUNK (-Y PORT)", RED_NO), ("2x M2.5x8 XT90 CLAMP (NO LOCTITE)", ORANGE_HI), ("0 TRAPPED CONNECTORS!", GREEN_OK), ("20 AWG PDU TAP -> J1", CYAN_ACC)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 910, 720, "7A-1", "Port (-Y) Open Drop-In Channel & 45° Deck U-Notches",
                                    "Solder XT90-S + MIDI lug + aft XT90 on desk -> drop entire harness in sideways!", REV2_DIR / "raw_port_dropin_notches.png",
                                    footer=["+ Red 8AWG -> U-notch 1 (-18) -> 100A MIDI | Blk 8AWG -> U-notch 2 (-58) -> Aft XT90",
                                            "+ 20AWG PDU Tap drops straight off MIDI aft stud & -Y bus -> PDU J1 XT30"])
    draw_callout(d, (ix1 + 545, iy1 + 325), (ix1 + 610, iy1 + 500), "OPEN 45° U-NOTCH 1\nRed 8AWG drops in!", ORANGE_HI)
    draw_callout(d, (ix1 + 385, iy1 + 290), (ix1 + 60, iy1 + 495), "OPEN 45° U-NOTCH 2\nBlk 8AWG drops in!", CYAN_ACC)

    ix2, iy2, iw2, ih2 = draw_panel(im, d, 950, y0, 910, 720, "7A-2", "Bolt Orange XT90_Keeper_Clamp (6-DOF Rigid Vise)",
                                    "Locks sled-side XT90-S (>150 N) for 1-hand front power kill!", REV2_DIR / "raw_xt90_clamp_closeup.png",
                                    footer=["+ 2x M2.5x8 SHCS (2.0mm hex, NO LOCTITE) capture XT90-S center flange behind 2.1mm collar",
                                            "+ Unscrew 2x M2.5 anytime to lift entire 8AWG harness back out sideways!"])
    draw_callout(d, (ix2 + 410, iy2 + 375), (ix2 + 45, iy2 + 475), "XT90_Keeper_Clamp\n2x M2.5x8 SHCS", ORANGE_HI)
    draw_callout(d, (ix2 + 530, iy2 + 300), (ix2 + 570, iy2 + 80), "1-HAND PACK XT90-S\nPull straight +X!", YEL_WARN)
    save_plate(im, "plate_05_open_dropin_8awg.png")

    # PLATE 06: Step 7B — Starboard +Y Quiet Signal Loom, Connected 5V Rail & Bolted 2:30 Reed Switch
    im, d, y0 = start_plate(
        1880, 860, "STEP 7B",
        "STARBOARD (+Y) QUIET SIGNAL LOOM, 5 V RAIL & BOLTED 2:30 DOME REED SWITCH",
        [("2x M3x8 REED SWITCH (NO LOCTITE)", GREEN_OK), ("270.4 mm -> 0 SPLICE ON 300 mm LEADS!", GREEN_OK), ("ALL SIGNALS STRICTLY +Y", CYAN_ACC)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 960, 720, "7B-1", "Starboard (+Y) Tucked 5V / 12V / DShot / Reed Raceway",
                                    "18AWG 5V pair -> recessed +Y trough -> Pi 5 GPIO | Green reed pair -> PDU J9", REV2_DIR / "raw_plus_y_wires_rev2.png",
                                    footer=["+ PDU J5->FX (15mm) · FX->Pi Cat5e (12mm) · PDU J6->Pi 5V (153/160mm) · PDU J3/J4->FC (205/235mm)"])
    draw_callout(d, (ix1 + 145, iy1 + 412), (ix1 + 35, iy1 + 120), "BOLTED REED SWITCH\n2x M3x8 @ 2:30 Dome", GREEN_OK)
    draw_callout(d, (ix1 + 465, iy1 + 278), (ix1 + 350, iy1 + 85), "QUIET +Y SIGNAL LOOM\n12V + DShot + 5V + Reed", ORANGE_HI)

    ix2, iy2, iw2, ih2 = draw_panel(im, d, 1000, y0, 860, 720, "7B-2", "Front-Mouth Access Overview (Transparent Dome)",
                                    "Top 12:00 = FC USB-C/SD | 9:00 = XT90-S | 6:00 = DIN 464 Knobs | 2:30 = Reed", REV2_DIR / "raw_front_mouth_rev2.png", accent=GREEN_OK,
                                    footer=["+ Pi 5 MAVLink plugs into FC rear TELEM1 -> front FC USB-C & SD stay 100% open!",
                                            "+ Camera USB routes around -Y side of FC into gate's open-top slot (0 camera unplugs!)"])
    draw_callout(d, (ix2 + 540, iy2 + 270), (ix2 + 440, iy2 + 35), "12:00 FC USB-C & SD\nWide-Open Corridor!", CYAN_ACC)
    draw_callout(d, (ix2 + 725, iy2 + 320), (ix2 + 640, iy2 + 125), "2:30 REED SWITCH\nZero-Splice 270mm", GREEN_OK)
    draw_callout(d, (ix2 + 485, iy2 + 365), (ix2 + 40, iy2 + 475), "9:00 CLAMPED XT90-S\n1-Hand Pull +X", YEL_WARN)
    draw_callout(d, (ix2 + 585, iy2 + 480), (ix2 + 545, iy2 + 520), "6:00 DIN 464 KNOBS\nØ12mm Tool-Free", ORANGE_HI)
    save_plate(im, "plate_06_starboard_signal_reed.png")

    # PLATE 07: Step 8 — Exploded Zero-Machining Aft Cold-Pod & Heatsink-Down ESC
    im, d, y0 = start_plate(
        1880, 860, "STEP 8",
        "ASSEMBLE ZERO-MACHINING AFT COLD-POD (SENDCUTSEND 5052 STACK + HEATSINK-DOWN ESC)",
        [("6x M3x14 RING (LOCTITE 243)", ORANGE_HI), ("2x Ø5x15 STANDOFFS + M3x14 STUDS (LOCTITE 243)", ORANGE_HI), ("4x M3x10 BH ESC (LOCTITE 243)", ORANGE_HI), ("1.0 mm THERMAL PAD", CYAN_ACC)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 960, 720, "8A", "Exploded Zero-Machining Aft Stack (0 Endcap Drilling!)",
                                    "Metal-to-metal Anchor Ring (Ø108mm) + Factory BR-100665 M3 (Ø94mm) ESC Bracket + Standoffs", RAW_DIR / "raw_ikea_aft_exploded.png",
                                    footer=["+ Bolt Anchor Ring (6x M3x14, 0.8 N·m) -> Clamp ESC Bracket w/ 2x Ø5x15 standoffs -> Bolt ESC (0.6 N·m)"])
    draw_callout(d, (ix1 + 805, iy1 + 335), (ix1 + 650, iy1 + 70), "EndCap_Anchor_Ring\n6x M3x14 (Loctite 243)", ORANGE_HI)
    draw_callout(d, (ix1 + 330, iy1 + 320), (ix1 + 40, iy1 + 90), "Rear_ESC_Bracket\n2x Ø5x15 Standoffs", CYAN_ACC)
    draw_callout(d, (ix1 + 305, iy1 + 195), (ix1 + 330, iy1 + 45), "AM32 ESC Heatsink DOWN\n4x M3x10 BH + 1mm Pad", GREEN_OK)

    draw_panel(im, d, 1000, y0, 860, 720, "8B", "Assembled Cold-Pod Stack (Looking Into Open Ø88.5 mm Bore)",
               "7x WetLink blanks seal spare ports | Horizontal 63V 1000µF cap clears bore!", RAW_DIR / "raw_v95_aft_zeromachine.png",
               footer=["! Solder 1000µF cap HORIZONTALLY at front ESC BAT pads so Ø88.5mm bore stays 100% open!"])
    save_plate(im, "plate_07_aft_coldpod_esc.png")

    # PLATE 08: Step 9 — 15x Penetrators, 12x Motor Phases & Compact Aft Arches
    im, d, y0 = start_plate(
        1880, 860, "STEP 9",
        "INSTALL 15x PENETRATORS (8 ACTIVE + 7 BLANKS), 12x MOTOR PHASES & COMPACT AFT ARCHES",
        [("4x M14 MOTOR WLP", CYAN_ACC), ("2x M10 (LUMEN + SLIM)", CYAN_ACC), ("BAR30 + VENT + 7x BLANKS", GREEN_OK), ("MOLYKOTE 111 ON O-RINGS", ORANGE_HI)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 960, 720, "9A", "Y=0 Cutaway — 12x 14AWG Phase Risers & Compact Aft Arches",
                                    "All aft service loops stay strictly X <= -22mm (never flexed during front battery swaps!)", RAW_DIR / "raw_v95_coldpod_cut.png",
                                    footer=["+ Solder 12x 14AWG motor leads to M1..M4 | Crimp J2 Micro-Fit 12P (DEPIN ESC VBAT!)",
                                            "+ Drop J7 bilge leak sponge probe to lowest aft well (Z=-48mm); route Bar30 -> FC I2C (0x76)"])
    draw_callout(d, (ix1 + 345, iy1 + 280), (ix1 + 35, iy1 + 50), "15-PORT ENDCAP\n12x 14AWG Phase Risers", CYAN_ACC)
    draw_callout(d, (ix1 + 490, iy1 + 245), (ix1 + 520, iy1 + 50), "COMPACT AFT ARCHES\nStrictly X <= -22mm!", ORANGE_HI)
    draw_callout(d, (ix1 + 460, iy1 + 418), (ix1 + 520, iy1 + 510), "CYAN LUMEN CABLE\nDrops to Lower Chase", GREEN_OK)
    draw_panel(im, d, 1000, y0, 860, 720, "9B", "Complete Populated Sled Ready for Docking",
               "Verify compact aft XT90 + J2 Micro-Fit 12P mate smoothly with zero pinch", RAW_DIR / "raw_v95_sled_option_a.png",
               footer=["+ 4x M14 WetLink diagonals: UR/UL (±26.97,+24.27) · LL/LR (±30.28,-19.99)",
                       "+ 4x M10 active: Lumen (+9.72,+37.03) · Slim (0,+20.18) · Bar30 (+9.72,-12.58) · Vent (-9.72,-12.58)"])
    save_plate(im, "plate_08_penetrators_wiring.png")

    # PLATE 09: Step 10 — Load 12S Pack, Dock Sled & MANDATORY -10 inHg Vacuum Gate
    im, d, y0 = start_plate(
        1880, 860, "STEP 10",
        "LOAD 12S LIPO, SPIN 2x DIN 464 KNOBS & PASS MANDATORY -10 inHg VACUUM GATE!",
        [("2x DIN 464 Ø12mm THUMBSCREWS (HAND)", GREEN_OK), ("1-HAND XT90-S CLICK", YEL_WARN), ("-10 inHg FOR 20 MIN (< 0.5 inHg LOSS)", RED_NO)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 1140, 720, "10A", "Front-Load 12S Pack (Leads +X!) -> Spin DIN 464 Knobs -> Click XT90-S",
                                    "Slide pack to rear stops -> swing orange gate shut -> 2x DIN 464 hand-tight -> 1-hand plug XT90-S!", RAW_DIR / "raw_ikea_battery_slide.png",
                                    footer=["+ Slide entire drawer onto twin Ø5x15mm rear standoffs -> slide 4\" Al tube over -> lock front dome!"])
    draw_arrow(d, (ix1 + 910, iy1 + 315), (ix1 + 805, iy1 + 285), ORANGE_HI, 5, 16)
    draw_callout(d, (ix1 + 795, iy1 + 415), (ix1 + 485, iy1 + 65), "12S LIPO LEADS FACE +X!\n(Zero sled pull on swaps!)", CYAN_ACC)
    draw_callout(d, (ix1 + 990, iy1 + 465), (ix1 + 830, iy1 + 105), "ORANGE GATE\n2x DIN 464 Knobs", ORANGE_HI)

    # Right: Visual Vacuum Gauge Pass/Fail Graphic
    rx, ry, rw, rh = 1180, y0, 680, 720
    rix, riy, riw, rih = draw_panel(im, d, rx, ry, rw, rh, "10B", "PRE-HULL VACUUM GATE (-10 inHg)", "PASS THIS BEFORE BOLTING ANY EXTERIOR SHELL!", None, accent=GREEN_OK)
    d.rectangle([rix, riy, rix + riw, riy + rih], fill=(22, 24, 28))
    # Draw crisp vector vacuum gauge dial!
    gcx, gcy, gr = rix + riw // 2, riy + 215, 155
    d.ellipse([gcx - gr, gcy - gr, gcx + gr, gcy + gr], fill=(32, 36, 44), outline=(140, 150, 165), width=4)
    d.pieslice([gcx - gr + 12, gcy - gr + 12, gcx + gr - 12, gcy + gr - 12], 195, 255, fill=(24, 76, 48), outline=GREEN_OK, width=2)
    d.ellipse([gcx - gr + 42, gcy - gr + 42, gcx + gr - 42, gcy + gr - 42], fill=(26, 30, 36))
    # Gauge ticks & needle pointing to -10 inHg
    for deg, lbl in [(150, "0"), (195, "-5"), (240, "-10"), (285, "-15"), (330, "-20"), (30, "-30")]:
        a = math.radians(deg)
        p0 = (int(gcx + (gr - 16) * math.cos(a)), int(gcy + (gr - 16) * math.sin(a)))
        p1 = (int(gcx + (gr - 36) * math.cos(a)), int(gcy + (gr - 36) * math.sin(a)))
        d.line([p0, p1], fill=TXT_MAIN, width=3)
        ox = -28 if lbl == "-10" else -14
        tl = (int(gcx + (gr - 56) * math.cos(a)) + ox, int(gcy + (gr - 56) * math.sin(a)) - 8)
        d.text(tl, lbl, fill=GREEN_OK if lbl == "-10" else TXT_MUTED, font=font(13, True, mono=True))
    na = math.radians(240)
    d.line([(gcx, gcy), (int(gcx + (gr - 28) * math.cos(na)), int(gcy + (gr - 28) * math.sin(na)))], fill=ORANGE_HI, width=5)
    d.ellipse([gcx - 10, gcy - 10, gcx + 10, gcy + 10], fill=ORANGE_HI)
    d.text((gcx - 52, gcy + 46), "-10 inHg", fill=GREEN_OK, font=font(20, True, mono=True))
    d.text((gcx - 62, gcy + 74), "HOLD 20 MIN", fill=TXT_MAIN, font=font(14, True, mono=True))

    d.rectangle([rix + 28, riy + 405, rix + riw - 28, riy + 520], fill=(16, 42, 28), outline=GREEN_OK, width=2)
    d.text((rix + 44, riy + 418), "PASS: DROP < 0.5 inHg OVER 20 MIN", fill=GREEN_OK, font=font(16, True, mono=True))
    d.multiline_text((rix + 44, riy + 448), "Zero steady bleed -> CLEAR FOR HULL!\nReinstall M10 vent cap (-9.72,-12.58).", fill=TXT_MAIN, font=font(14, False), spacing=6)

    d.rectangle([rix + 28, riy + 536, rix + riw - 28, riy + 642], fill=(46, 18, 18), outline=RED_NO, width=2)
    d.text((rix + 44, riy + 548), "FAIL: ANY STEADY DROP? STOP!", fill=RED_NO, font=font(16, True, mono=True))
    d.multiline_text((rix + 44, riy + 578), "Re-wipe tube O-rings + Molykote 111,\nre-torque 7x blanks & 4x M14 trefoils NOW.", fill=TXT_MAIN, font=font(14, False), spacing=6)
    save_plate(im, "plate_09_vacuum_gate.png")

    # PLATE 10: Steps 11-12 — Exploded Single Ø100mm Kort 19A Thruster Pod (Flipsky FRONT-OUTPUT-SHAFT — Repeat 4x)
    im, d, y0 = start_plate(
        1880, 860, "STEP 11-12",
        "ASSEMBLE 4x Ø100 mm KORT 19A PODS (FLIPSKY FRONT-OUTPUT-SHAFT 5085 — REPEAT 4x)",
        [("16x M4x14 BASE (LOCTITE 243)", ORANGE_HI), ("16x M4x12 NOSE (LOCTITE 243)", ORANGE_HI), ("4x M6x20 COUPLING NUT + M6x16 SHCS (LOCTITE 243)", YEL_WARN), ("4x M5x20 CONE (NO LOCTITE)", CYAN_ACC)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 1220, 720, "11-12", "Exploded Thruster Stack (Aft -> Fore = Left to Right)",
                                    "Ø8->M6x8 shaft + Ø2 cross-pin -> M6x20 SS316 coupling nut (3.5 N·m) -> coaxial M6x16 bolted AftSpinner!", RAW_DIR / "raw_ikea_pod_exploded.png",
                                    footer=["! FLIPSKY 'FRONT OUTPUT SHAFT' SKU: Ø8->M6x8 shaft & 3x 14AWG wires exit SAME face (0/90/180/270° M4 clears 225° wire notch)!",
                                            "+ Spacer -> Ø2 pin -> Ø96mm CW/CCW Kaplan prop -> M6x20 coupling nut -> AftSpinner + M6x16 SHCS (all Loctite 243!)"])
    draw_callout(d, (ix1 + 120, iy1 + 210), (ix1 + 20, iy1 + 42), "M6x16 SHCS + AftSpinner\nKeys on M6x20 Coupling Nut!", GREEN_OK)
    draw_callout(d, (ix1 + 255, iy1 + 220), (ix1 + 25, iy1 + 515), "M6x20 SS316 Coupling Nut\n3.5 N·m + Loctite 243", YEL_WARN)
    draw_callout(d, (ix1 + 435, iy1 + 275), (ix1 + 295, iy1 + 35), "Ø96mm CW/CCW Kaplan Prop\n+ Ø2mm Cross-Drive Pin", CYAN_ACC)
    draw_callout(d, (ix1 + 515, iy1 + 165), (ix1 + 560, iy1 + 35), "Ø100mm Kort 19A Shroud\n4x M4x14 @ 0/90/180/270°", ORANGE_HI)
    draw_callout(d, (ix1 + 740, iy1 + 325), (ix1 + 530, iy1 + 515), "Flipsky 5085 Front-Shaft\nØ21x5 Nose Boss Clears Plate!", CYAN_ACC)
    draw_callout(d, (ix1 + 920, iy1 + 355), (ix1 + 855, iy1 + 515), "Backplate (4x M4x12)\n+ NoseCone (M5x20)", ORANGE_HI)

    draw_panel(im, d, 1260, y0, 600, 720, "SEC", "Axial Section — Positive Metal-to-Metal Stack",
               "Ø21x5 boss -> Ø2 pin -> M6x20 nut -> M6x16 SHCS", ART_DIR / "v96_pod_section.png",
               footer=["+ 6.3mm M6 shaft + 7.2mm M6 SHCS inside coupling nut!", "+ 2.0mm uniform tip gap inside Ø100mm throat!"])
    save_plate(im, "plate_10_thruster_pod_exploded.png")

    # PLATE 11: Step 13 — Thruster Clock & CW/CCW Handedness + 3D Aft View
    im, d, y0 = start_plate(
        1880, 860, "STEP 13",
        "THRUSTER CLOCK, CW / CCW PROP HANDEDNESS & UPPER FOAM VS. LOWER OPEN CODING",
        [("T1_UR & T3_LL = CW (+1)", ORANGE_HI), ("T2_UL & T4_LR = CCW (-1)", CYAN_ACC), ("UPPER 2 = POUR 27 mL", GREEN_OK), ("LOWER 2 = LEAVE OPEN!", RED_NO)],
    )
    draw_panel(im, d, 20, y0, 910, 720, "13A", "3D Aft Propulsion Section (Side-3/4 Reference)",
               "Counter-rotating X-quad cancels reaction torque & gives 780 N bollard thrust!", RAW_DIR / "raw_ikea_aft_3d.png",
               footer=["+ Verify tape labels BEFORE Step 15B foam pour so upper & lower shrouds never swap!"])
    # Right: Crisp Aft-Looking Clock Diagram
    rx, ry, rw, rh = 950, y0, 910, 720
    ix, iy, iw, ih = draw_panel(im, d, rx, ry, rw, rh, "13B", "AFT-LOOKING PROP HANDEDNESS & CHANNEL MAP", "Looking FORWARD from Tail (Aft -> Fore)", None, accent=CYAN_ACC)
    d.rectangle([ix, iy, ix + iw, iy + ih], fill=(238, 241, 246))
    cx, cy = ix + iw // 2, iy + ih // 2
    d.line([(cx - 340, cy), (cx + 340, cy)], fill=(185, 194, 206), width=1)
    d.line([(cx, cy - 290), (cx, cy + 290)], fill=(185, 194, 206), width=1)
    d.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=(42, 47, 56), outline=(18, 22, 28), width=3)
    d.text((cx - 46, cy - 16), "HULL BODY\n(AFT VIEW)", fill=(230, 235, 242), font=font(13, True, mono=True))
    for tid, ch, hand, sx, sy, col, flbl in [
        ("T1_UR", "M1 / SERVO1", "CW (+1)",  +1, -1, ORANGE,   "POUR 27mL"),
        ("T2_UL", "M2 / SERVO2", "CCW (-1)", -1, -1, CYAN_ACC, "POUR 27mL"),
        ("T3_LL", "M3 / SERVO3", "CW (+1)",  -1, +1, ORANGE,   "LEAVE OPEN"),
        ("T4_LR", "M4 / SERVO4", "CCW (-1)", +1, +1, CYAN_ACC, "LEAVE OPEN"),
    ]:
        qx, qy = cx + sx * 175, cy + sy * 155
        d.ellipse([qx - 76, qy - 76, qx + 76, qy + 76], fill=(32, 37, 44), outline=col, width=5)
        d.ellipse([qx - 22, qy - 22, qx + 22, qy + 22], fill=(70, 128, 185), outline=(255, 255, 255), width=2)
        d.text((qx - 34, qy - 62), tid, fill=(255, 255, 255), font=font(17, True, mono=True))
        d.text((qx - 38, qy + 30), hand, fill=col, font=font(15, True, mono=True))
        bx = qx - 102
        by = qy - 118 if sy < 0 else qy + 84
        d.rectangle([bx, by, bx + 204, by + 34], fill=(24, 28, 34), outline=col, width=1)
        d.text((bx + 8, by + 4), f"{ch} | {flbl}", fill=(245, 245, 245), font=font(11, True, mono=True))
        d.text((bx + 8, by + 18), "Prop = " + ("RIGHT-HAND (CW)" if hand.startswith("CW") else "LEFT-HAND (CCW)"), fill=TXT_MUTED, font=font(10, False, mono=True))
    save_plate(im, "plate_11_thruster_clock.png")

    # PLATE 12 & 13: Pour Foam (Upper 6 Bays) + Lower Free-Flood NO-POUR Dedicated Plate
    # Reuse existing high-res plate_06_pour_foam_bays.png for Steps 14-15, and create dedicated Plate 13 for Step 16 NO-POUR!
    im, d, y0 = start_plate(
        1880, 820, "STEP 16",
        "DO NOT POUR FOAM INTO LOWER CLAMSHELLS — VERIFY ALL FREE-FLOOD VENTS OPEN!",
        [("3x LOWER SHELLS = 100% EMPTY", RED_NO), ("T3_LL & T4_LR = 100% OPEN", RED_NO), ("ALL Ø5.0 mm VENTS CLEAR", GREEN_OK)],
    )
    ix1, iy1, iw1, ih1 = draw_panel(im, d, 20, y0, 910, 680, "16A", "Interior View — 3x Lower Shells Stay 100% Hollow (Free-Flood!)",
                                    "Filling lower shells ruins BG_z righting arm! Confirm zero foam & open Ø5mm drains!", RAW_DIR / "raw_lower_interior_vents.png", accent=RED_NO,
                                    footer=["X NEVER pour foam into Fore_Nose_Lower, Fore_Aft_Lower, or Tail_Mid_Lower!"])
    draw_callout(d, (ix1 + 435, iy1 + 295), (ix1 + 520, iy1 + 65), "NO FOAM! 100% HOLLOW\nFree-Flooding Ballast Bay", RED_NO)
    ix2, iy2, iw2, ih2 = draw_panel(im, d, 950, y0, 910, 680, "16B", "Belly Inspection — Drain Vents, Beam Scoop & Ballast Pockets",
                                    "Verify all Ø5.0 mm belly/side air-bleed vents pass light cleanly before Step 17!", RAW_DIR / "raw_lower_belly_pockets.png", accent=GREEN_OK,
                                    footer=["+ Air purges out side vents in 15s when pitched 30° nose-up in pool (Step 24)!"])
    draw_callout(d, (ix2 + 540, iy2 + 370), (ix2 + 505, iy2 + 495), "3x FLUSH BALLAST POCKETS\nVerify M4 Inserts Clean", CYAN_ACC)
    draw_callout(d, (ix2 + 720, iy2 + 240), (ix2 + 60, iy2 + 75), "RECESSED CHIN BEAM SCOOP\nClears 135° Lumen Beam", GREEN_OK)
    save_plate(im, "plate_13_lower_free_flood.png")

    # PLATE 14: Step 17 — Lumen R2 Bench Install (already plate_07_lumen_bench_install.png — crisp!)
    # PLATE 15: Steps 18–19 — Progressive Stage 18 (QuadShroud -> Anchor Ring) & Stage 19 (ForeBlend_Aft + Lumen Cable)
    im, d, y0 = start_plate(
        1880, 860, "STEP 18-19",
        "HULL INTEGRATION PART 1 — BOLT QUADSHROUD RING TO ANCHOR RING & MATE FOREBLEND_AFT",
        [("STEP 18: 4x M4x8 (LOCTITE 243!)", ORANGE_HI), ("STEP 19: 8x M4x16 + 4x M4x18 (NO LOCTITE)", CYAN_ACC), ("3.0 mm HEX KEY", GREEN_OK)],
    )
    draw_panel(im, d, 20, y0, 910, 720, "18", "Bolt 4x QuadShroud Ring -> SendCutSend EndCap_Anchor_Ring",
               "4x M4x8 SHCS + Loctite 243 (1.8 N·m) down open aft Ø8.2mm troughs into 15/105/195/285° taps", RAW_DIR / "raw_stage18_quadshroud.png",
               footer=["+ Confirm foam-potted T1_UR & T2_UL are ON TOP (+Z) & pry-tab pockets align!",
                       "+ Dress 4x motor 3-phase leads cleanly in quadrant chases into BR-102993-007 M14s"])
    draw_panel(im, d, 950, y0, 910, 720, "19", "Route Cyan Lumen Cable & Bolt ForeBlend_Aft Upper + Lower",
               "8x M4x16 radial (X=-189) + 4x M4x18 bottom-entry equator (-52, -32) — NO LOCTITE!", RAW_DIR / "raw_stage19_fore_aft.png",
               footer=["+ Sweep cyan Lumen cable around +Y aft bay (-259.5) -> lower chase (Z=-61.5/-64.8)!",
                       "+ Zero top-spine screw holes! Drive all 4x M4x18 upward from underneath (1.2 N·m)"])
    save_plate(im, "plate_15_hull_stage18_19.png")

    # PLATE 16: Step 20 — ForeBlend_Nose + EPDM Tube-Clamp Grip + 25° Bayonet Nose_Bezel_Fairing!
    im, d, y0 = start_plate(
        1880, 860, "STEP 20",
        "HULL INTEGRATION PART 2 — FOREBLEND_NOSE TUBE CLAMP & 4-LUG 25° BAYONET NOSE BEZEL",
        [("2x 1.5 mm EPDM TUBE GRIP RINGS", GREEN_OK), ("4x M4x18 EQUATOR (NO LOCTITE)", CYAN_ACC), ("2x M5x10 SS316 SPRING PLUNGERS", ORANGE_HI)],
    )
    draw_panel(im, d, 20, y0, 600, 720, "20A", "Clamp ForeBlend_Nose Over 1.5 mm EPDM Strips",
               "Key 4x Ø7.5 pins (-25) -> 4x M4x18 bottom-entry (+10, +112)", RAW_DIR / "raw_stage20_fore_nose.png",
               footer=["+ Wrap 2x 1.5mm EPDM rings @ X=+10/+112 on 112mm Al tube!"])
    draw_panel(im, d, 640, y0, 600, 720, "20B", "4-Lug 25° Bayonet Twist-Lock (0% Overhang)",
               "Push aft @ 25° CCW over 4 lugs -> twist 25° CW to lock!", BAY_DIR / "raw_bayonet_exploded_lugs.png",
               footer=["+ 4x 45°-ramped lugs (>1,350 N pull-off); 0 dome seal contact!"])
    ix3, iy3, iw3, ih3 = draw_panel(im, d, 1260, y0, 600, 720, "20C", "Flush Dual M5 SS316 Spring Plungers (+90°/+195°)",
                                    "2.20 mm engagement into self-flushing collar detents (CLICK!)", BAY_DIR / "raw_bayonet_section.png", accent=GREEN_OK,
                                    footer=["+ Flush M5 plungers (2.0mm hex) -> 0.0 N drag, 2-sec twist-off!"])
    draw_callout(d, (ix3 + 325, iy3 + 228), (ix3 + 35, iy3 + 55), "M5x10 SS316 PLUNGER\n2.20mm Collar Engagement", GREEN_OK)
    draw_callout(d, (ix3 + 430, iy3 + 248), (ix3 + 220, iy3 + 485), "45° BAYONET LUG STEP\n0% Overhang · 0 Dome Touch", ORANGE_HI)
    save_plate(im, "plate_16_hull_stage20_bayonet.png")

    # PLATE 17: Step 21 — Tailboom_Mid + Tailboom_Aft + Fathom Slim Tether Strain Relief
    im, d, y0 = start_plate(
        1880, 860, "STEP 21",
        "HULL INTEGRATION PART 3 — TAILBOOM_MID, TAILBOOM_AFT & FATHOM SLIM STRAIN RELIEF",
        [("8x M4x22 AFT BLK", CYAN_ACC), ("2x M4x18 EQUATOR", CYAN_ACC), ("4x M4x14 RADIAL TENON", CYAN_ACC), ("ALL NO LOCTITE (1.2 N·m)", ORANGE_HI), ("4 mm KELLUMS GRIP!", RED_NO)],
    )
    draw_panel(im, d, 20, y0, 960, 720, "21A", "Mate Tailboom_Mid Upper/Lower & Slip On Tailboom_Aft",
               "Feed yellow Ø4.0mm Fathom Slim tether down centerline Ø11/Ø18mm sleeve out X=-695!", RAW_DIR / "raw_stage21_complete.png",
               footer=["+ 8x M4x22 from QuadShroud (-252) -> 2x M4x18 equator (-435) -> 4x M4x14 radial (-476)"])
    ix2, iy2, iw2, ih2 = draw_panel(im, d, 1000, y0, 860, 720, "21B", "X-Ray Tail-Tip Zoom — Mandatory Tether Strain-Relief Groove",
                                    "Seat 4mm Kellums grip / Dyneema whip in X=-687.5 groove (0 N load on M10 penetrator!)", RAW_DIR / "raw_ikea_tail_tether_zoom.png", accent=RED_NO,
                                    footer=["! CRITICAL: Never pull ROV by M10 penetrator — 100% tether pull anchors at X=-687.5!"])
    draw_callout(d, (ix2 + 215, iy2 + 240), (ix2 + 40, iy2 + 465), "STRAIN-RELIEF GROOVE\nX = -687.5 (Ø21mm)\nTie 4mm Kellums Grip!", RED_NO)
    draw_callout(d, (ix2 + 370, iy2 + 265), (ix2 + 280, iy2 + 65), "Ø18 mm INTEGRAL SLEEVE\nPasses full M10 WetLink!", GREEN_OK)
    save_plate(im, "plate_17_hull_stage21_tail.png")

    # PLATE 18: Steps 22–24 — Field Quick-Reference Card (Belly Ballast, 3s Starboard Reset, 2s Unplug / 30s Swap)
    im, d, y0 = start_plate(
        1880, 880, "STEP 22-24",
        "FIELD OPS QUICK-CARD — BELLY BALLAST TRIM, 3-SEC MAGNETIC RESET & 2-SEC UNPLUG / 30-SEC SWAP",
        [("SW: 2x SS (+453 g)", CYAN_ACC), ("FW: 1x SS (+257 g)", GREEN_OK), ("RESET: MAGNET @ 2:30 DOME (3s)", ORANGE_HI), ("UNPLUG/FC: TWIST BEZEL 25° (0 TOOLS)", YEL_WARN)],
    )
    draw_panel(im, d, 20, y0, 600, 740, "22", "Flush Belly Ballast (3x M4x14 BH)",
               "10-sec SW <-> FW swap | 0.3 N drag!", V95_BLK / "v95_belly_closeup.png",
               footer=["+ SW: Bay 2+3 SS, Bay 1 Spacer (+453g, BG 12.1)",
                       "+ FW: Pull Bay 2 SS -> Spacer (+257g, BG 11.2)"])
    ix2, iy2, iw2, ih2 = draw_panel(im, d, 640, y0, 600, 740, "23-24A", "Dome-Mouth 4-Clock Quick Access",
                                    "Twist bezel 25° CCW + pull dome -> instant access!", REV2_DIR / "raw_front_mouth_rev2.png", accent=GREEN_OK,
                                    footer=["+ 12:00 = FC USB-C/SD | 9:00 = 1-hand XT90-S",
                                            "+ 6:00 = 2x DIN 464 knobs | 2:30 = 3s magnet reset!"])
    draw_callout(d, (ix2 + 390, iy2 + 270), (ix2 + 35, iy2 + 55), "12:00 FC USB-C / SD\nZero-Tool Access!", CYAN_ACC)
    draw_callout(d, (ix2 + 530, iy2 + 310), (ix2 + 350, iy2 + 55), "2:30 MAGNET RESET\nHold N52 3s (0 seal!)", GREEN_OK)
    draw_callout(d, (ix2 + 338, iy2 + 370), (ix2 + 24, iy2 + 515), "9:00 CLAMPED XT90-S\n1-Hand Pull (0 screws!)", YEL_WARN)
    draw_callout(d, (ix2 + 420, iy2 + 455), (ix2 + 345, iy2 + 525), "6:00 DIN 464 KNOBS\nHand-Turn Swap!", ORANGE_HI)

    draw_panel(im, d, 1260, y0, 600, 740, "24B", "Complete V9.5 Y=0 Cutaway & Pre-Dive SOP",
               "Pitch 30° nose-up 15s to purge lower shells!", RAW_DIR / "raw_v95_cutaway_y0_final.png",
               footer=["! REMOVE reset magnet before compass cal / dive!",
                       "! Quick 5-min -10 inHg vacuum check every dive!"])
    save_plate(im, "plate_18_field_ops_card.png")
    print(f"ALL VISUAL IKEA ATLAS PLATES SAVED -> {OUT_DIR} & {ART_DIR}", flush=True)


if __name__ == "__main__":
    render_extra_exploded_shots()
    compose_all_20_plates()
