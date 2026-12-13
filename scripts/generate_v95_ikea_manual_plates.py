"""Generate all 10 IKEA-level visual step-by-step CAD plates for the Project Squid V9.5 Build Manual.

Outputs crisp annotated PNG plates into both:
  - C:/Users/RYAN-PERSONAL/Engineering/Squid/docs/img/v95_manual/
  - C:/Users/RYAN-PERSONAL/.gemini/antigravity/brain/d8cb98bf-68fd-408d-b04f-47de2a117c4d/v95_manual/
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
OUT_DIR = ROOT / "docs" / "img" / "v95_manual"
ART_DIR = Path(r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v95_manual")

BG_CANVAS = (18, 18, 18)      # #121212 minimal dark engineering canvas
BG_CARD   = (26, 26, 26)      # #1a1a1a flat card
BG_HDR    = (34, 34, 34)      # #222222 header strip
BORDER    = (54, 54, 54)      # #363636 crisp 1px rule
ORANGE    = (217, 90, 17)     # #d95a11 burnt engineering orange
ORANGE_HI = (242, 108, 29)    # #f26c1d highlight orange
TXT_MAIN  = (242, 242, 242)
TXT_MUTED = (176, 176, 176)
GREEN_OK  = (56, 189, 120)
RED_NO    = (224, 72, 72)
CYAN_ACC  = (66, 175, 245)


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


def crop_fit(im: Image.Image, tw: int, th: int, pad_frac: float = 0.08) -> Image.Image:
    """Tightly frame CAD/PCB subject ignoring uniform light sky OR pure-black canvas, resize cleanly to (tw, th)."""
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


def start_plate(w: int, h: int, badge: str, title: str, subtitle: str) -> Tuple[Image.Image, ImageDraw.ImageDraw, int]:
    im = Image.new("RGB", (w, h), BG_CANVAS)
    d = ImageDraw.Draw(im)
    hdr_h = 72
    d.rectangle([0, 0, w, hdr_h], fill=BG_CARD)
    d.line([(0, hdr_h), (w, hdr_h)], fill=BORDER, width=1)
    # Orange step badge pill (sharp 2px style)
    bw = max(92, len(badge) * 11 + 24)
    d.rectangle([18, 16, 18 + bw, 56], fill=ORANGE)
    d.text((18 + 12, 24), badge, fill=(255, 255, 255), font=font(19, True, mono=True))
    d.text((18 + bw + 16, 13), title, fill=TXT_MAIN, font=font(22, True))
    d.text((18 + bw + 16, 43), subtitle, fill=TXT_MUTED, font=font(13, False))
    d.line([(0, hdr_h), (18 + bw, hdr_h)], fill=ORANGE_HI, width=3)
    return im, d, hdr_h + 14


def draw_panel_box(
    im: Image.Image,
    d: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    step_num: str,
    title: str,
    spec_line: str,
    img_path: Path | None = None,
    *,
    pad_frac: float = 0.08,
    accent: Tuple[int, int, int] = ORANGE_HI,
    footer_lines: List[str] | None = None,
) -> Tuple[int, int, int, int]:
    """Draw one IKEA-style framed CAD panel with numbered badge, title, image, and optional bottom spec strip."""
    d.rectangle([x, y, x + w, y + h], fill=BG_CARD, outline=BORDER, width=1)
    cap_h = 54
    d.rectangle([x + 1, y + 1, x + w - 1, y + cap_h], fill=BG_HDR)
    d.line([(x + 1, y + cap_h), (x + w - 1, y + cap_h)], fill=BORDER, width=1)
    # Dynamic-width step badge so multi-char tags ("11-12", "23-24") never touch title text
    f_badge = font(17, True, mono=True)
    tw_badge = int(d.textlength(step_num, font=f_badge))
    bw = max(36, tw_badge + 16)
    d.rectangle([x + 10, y + 10, x + 10 + bw, y + 44], fill=accent)
    d.text((x + 10 + (bw - tw_badge) // 2, y + 16), step_num, fill=(255, 255, 255), font=f_badge)
    tx = x + 10 + bw + 12
    d.text((tx, y + 8), title, fill=TXT_MAIN, font=font(16, True))
    d.text((tx, y + 31), spec_line, fill=TXT_MUTED, font=font(12, False))

    foot_h = (len(footer_lines) * 20 + 14) if footer_lines else 0
    ix, iy = x + 1, y + cap_h + 1
    iw, ih = w - 2, h - cap_h - foot_h - 2

    if img_path is not None and img_path.exists():
        sub = crop_fit(Image.open(img_path), iw, ih, pad_frac=pad_frac)
        im.paste(sub, (ix, iy))

    if footer_lines:
        fy = y + h - foot_h
        d.rectangle([x + 1, fy, x + w - 1, y + h - 1], fill=(22, 22, 22))
        d.line([(x + 1, fy), (x + w - 1, fy)], fill=BORDER, width=1)
        for i, line in enumerate(footer_lines):
            col = ORANGE_HI if line.startswith("!") else (GREEN_OK if line.startswith("+") else (RED_NO if line.startswith("X ") else TXT_MAIN))
            txt = line[2:] if line[:2] in ("! ", "+ ", "X ") else line
            d.text((x + 12, fy + 7 + i * 20), txt, fill=col, font=font(12, bold=line[:2] in ("! ", "X "), mono=True))

    return ix, iy, iw, ih


def save_plate(im: Image.Image, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    dst1 = OUT_DIR / name
    dst2 = ART_DIR / name
    im.save(dst1)
    shutil.copy2(dst1, dst2)
    print(f"  Saved {name} ({im.width}x{im.height})")


def render_raw_v95_cad_shots() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Rendering fresh V9.5 Vulkan CAD shots for IKEA Manual ===")

    # Cache body lists per .sc file so we can cleanly hide unwanted bodies via solid.remove
    body_cache: dict[Path, List[str]] = {}

    def get_bodies(sc_file: Path) -> List[str]:
        if sc_file not in body_cache:
            ev = SC.eval_design(sc_file)
            body_cache[sc_file] = [b["name"] for b in ev["bodies"]]
        return body_cache[sc_file]

    # Pre-fetch assembly body list for progressive build stages
    all_names = get_bodies(ASM_SC)

    def pick(prefixes: Tuple[str, ...]) -> List[str]:
        return [n for n in all_names if any(n.startswith(p) for p in prefixes)]

    stage1_new = pick(("QuadShroud_Quadrant", "Ref_F5085_", "Spinner_NoseBackplate",
                       "Motor_NoseCone", "Motor_AftSpinner", "Ref_Propeller_", "Cable_Motor_",
                       "EndCap_Anchor_Ring", "Screw_EndCapRing",
                       "Screw_HullAnchor", "Screw_OutrunnerBase", "Screw_NoseBackplate", "Screw_NoseCone"))
    stage1 = pick(("Ref_WTE_", "Ref_Pen_")) + stage1_new

    stage2_new = (
        pick(("ForeBlend_Aft_Upper", "ForeBlend_Aft_Lower", "Cable_Lumen_R2", "Screw_ForeBlk"))
        + [n for n in all_names if n in {"Screw_ClamshellEq_M4_1", "Screw_ClamshellEq_M4_2",
                                         "Screw_ClamshellEq_M4_3", "Screw_ClamshellEq_M4_4"}]
    )
    stage2 = stage1 + stage2_new

    stage3_new = (
        pick(("ForeBlend_Nose_Upper", "ForeBlend_Nose_Lower", "Ref_Lumen_R2",
              "Nose_Bezel_Fairing", "Screw_Lumen_M3"))
        + [n for n in all_names if n in {"Screw_ClamshellEq_M4_5", "Screw_ClamshellEq_M4_6",
                                         "Screw_ClamshellEq_M4_7", "Screw_ClamshellEq_M4_8"}]
    )
    stage3 = stage2 + stage3_new

    stage4_new = (
        pick(("Tailboom_Mid_Upper", "Tailboom_Mid_Lower", "Tailboom_Aft",
              "Cable_Fathom_Tether", "Ref_Ballast_", "Screw_AftBlk", "Screw_TailTip", "Screw_Ballast"))
        + [n for n in all_names if n in {"Screw_ClamshellEq_M4_9", "Screw_ClamshellEq_M4_10"}]
    )
    stage4 = stage3 + stage4_new

    # Tuple: (sc_file, fname, camera, keep_bodies_or_None, style_overrides_or_None)
    part_shots: List[Tuple[Path, str, dict, List[str] | None, List[str] | None]] = [
        (PARTS / "02c_fairings_upper.sc", "raw_upper_pour_mouths.png",
         {"target": [-140, 0, 50], "yaw": 2.35, "pitch": 0.42, "distance": 760}, None,
         ["ForeBlend_Nose_Upper:color=#465466", "ForeBlend_Aft_Upper:color=#465466", "Tailboom_Mid_Upper:color=#465466"]),
        (PARTS / "02c_fairings_upper.sc", "raw_upper_exterior.png",
         {"target": [-140, 0, 50], "yaw": -0.78, "pitch": 0.28, "distance": 760}, None,
         ["ForeBlend_Nose_Upper:color=#465466", "ForeBlend_Aft_Upper:color=#465466", "Tailboom_Mid_Upper:color=#465466"]),
        (PARTS / "02b_fairings_lower.sc", "raw_lower_belly_pockets.png",
         {"target": [-140, 0, -50], "yaw": -0.78, "pitch": -0.62, "distance": 760}, None,
         ["ForeBlend_Nose_Lower:color=#465466", "ForeBlend_Aft_Lower:color=#465466", "Tailboom_Mid_Lower:color=#465466"]),
        (PARTS / "02b_fairings_lower.sc", "raw_lower_interior_vents.png",
         {"target": [-140, 0, -50], "yaw": 2.35, "pitch": 0.65, "distance": 760}, None,
         ["ForeBlend_Nose_Lower:color=#465466", "ForeBlend_Aft_Lower:color=#465466", "Tailboom_Mid_Lower:color=#465466"]),
        (PARTS / "03_dorsal_light_cowl.sc", "raw_nose_bezel.png",
         {"target": [200, 0, 0], "yaw": -0.75, "pitch": 0.28, "distance": 260}, None,
         ["Nose_Bezel_Fairing:color=#465466"]),
        (PARTS / "04_tailboom_modules.sc", "raw_tailboom_aft_mouth.png",
         {"target": [-560, 0, 0], "yaw": -0.82, "pitch": 0.25, "distance": 340}, None,
         ["Tailboom_Aft:color=#465466"]),
        # Dedicated close-ups looking straight into each open pour bay mouth
        (PARTS / "02c_fairings_upper.sc", "raw_pour_fore_nose.png",
         {"target": [70, 0, 48], "yaw": 2.58, "pitch": 0.20, "distance": 345},
         ["ForeBlend_Nose_Upper"], ["ForeBlend_Nose_Upper:color=#4b596c"]),
        (PARTS / "02c_fairings_upper.sc", "raw_pour_fore_aft.png",
         {"target": [-110, 0, 48], "yaw": 2.58, "pitch": 0.20, "distance": 345},
         ["ForeBlend_Aft_Upper"], ["ForeBlend_Aft_Upper:color=#4b596c"]),
        (PARTS / "02c_fairings_upper.sc", "raw_pour_tail_mid.png",
         {"target": [-355, 0, 40], "yaw": -0.58, "pitch": 0.20, "distance": 385},
         ["Tailboom_Mid_Upper"], ["Tailboom_Mid_Upper:color=#4b596c"]),
        # Bench-assembly rear-open X-ray tunnel view of ForeBlend_Nose_Lower + Lumen R2 + 2x M3 orange screws + cyan cable
        (ASM_SC, "raw_lumen_bench_inside.png",
         {"target": [52, 0, -68], "yaw": 2.52, "pitch": 0.08, "distance": 255},
         ["ForeBlend_Nose_Lower", "Ref_Lumen_R2", "Ref_Lumen_R2_Lens",
          "Screw_Lumen_M3_1", "Screw_Lumen_M3_2", "Cable_Lumen_R2"],
         ["ForeBlend_Nose_Lower:opacity=0.55,color=#435061", "Ref_Lumen_R2:color=#9aa5b1",
          "Ref_Lumen_R2_Lens:color=#38bdf8",
          "Screw_Lumen_M3_1:color=#f26c1d", "Screw_Lumen_M3_2:color=#f26c1d",
          "Cable_Lumen_R2:color=#22b8cf"]),
        # Underside insert view of ForeBlend_Aft_Lower + Tailboom_Mid_Lower + 3x Brass Ballast Inserts
        (ASM_SC, "raw_ballast_inserts.png",
         {"target": [-195, 0, -75], "yaw": -0.78, "pitch": -0.68, "distance": 510},
         ["ForeBlend_Aft_Lower", "Tailboom_Mid_Lower",
          "Insert_Ballast_M4_1", "Insert_Ballast_M4_2", "Insert_Ballast_M4_3"],
         ["ForeBlend_Aft_Lower:color=#435061", "Tailboom_Mid_Lower:color=#435061",
          "Insert_Ballast_M4_1:color=#eab308", "Insert_Ballast_M4_2:color=#eab308",
          "Insert_Ballast_M4_3:color=#eab308"]),
    ]

    cam_prog = {"target": [-170, 0, 0], "yaw": -0.78, "pitch": 0.22, "distance": 1160}
    part_shots.extend([
        (ASM_SC, "raw_stage18_quadshroud.png", cam_prog, stage1,
         None),
        (ASM_SC, "raw_stage19_fore_aft.png",   cam_prog, stage2,
         ["ForeBlend_Aft_Upper:color=#c85a17", "ForeBlend_Aft_Lower:color=#c85a17",
          "Cable_Lumen_R2:color=#22b8cf"]),
        (ASM_SC, "raw_stage20_fore_nose.png",  cam_prog, stage3,
         ["ForeBlend_Nose_Upper:color=#c85a17", "ForeBlend_Nose_Lower:color=#c85a17",
          "Nose_Bezel_Fairing:color=#e06c1f"]),
        (ASM_SC, "raw_stage21_complete.png",   cam_prog, stage4,
         ["Tailboom_Mid_Upper:color=#c85a17", "Tailboom_Mid_Lower:color=#c85a17",
          "Tailboom_Aft:color=#e06c1f", "Cable_Fathom_Tether:color=#eab308"]),
    ])

    # Force re-render of shots touched by Rev 2 front-mouth ergonomics (clamped XT90-S, open-sided -Y wire chase, DIN 464 knobs, starboard reed)
    force_rerender: set[str] = {
        "raw_v95_reed_dome_closeup.png",
        "raw_v95_sled_option_a.png",
    }
    # Dedicated V9.5 close-ups for (1) Front-mouth clamped XT90-S + DIN 464 thumbscrews + starboard reed + open 12-o'clock FC, (2) Zero-machining aft stack, and (3) Full Option A Sled & Harness
    reed_keep = pick((
        "Sled_Fore", "Battery_Front_Gate", "XT90_Keeper_Clamp", "Ref_ReedSwitch_59140", "Screw_ReedSwitch_M3_", "Wire_ReedSwitch_Reset",
        "Ref_Camera_USB", "Ref_FC_LucidH7", "Ref_Compass_IST8310", "Wire_IntCam_USB", "Conn_Pack_XT90", "Conn_BalPlug_Parked",
        "Cable_12S_PackStub_", "Cable_12S_Chase", "Ref_WTE_Dome", "Ref_WTE_Flange_Fore",
        "Screw_Cam_M2_", "Screw_FC_M3_", "Screw_BatStop_M3_", "Screw_XT90Clamp_M25_",
    ))
    aft_keep = pick((
        "Ref_WTE_EndCap_Aft", "Ref_Pen_", "EndCap_Anchor_Ring", "Screw_EndCapRing_M3_",
        "Rear_ESC_Bracket", "Dowel_FlangeStandoff_M3_", "Ref_ESC_4in1", "Screw_ESC_M3_",
        "Sled_Aft", "Ref_Carrier_PDU", "Wire_IntMotor_", "Cable_12S_SplitLoop_",
    ))
    sled_opt_a_keep = pick((
        "Sled_Aft", "Sled_Fore", "Battery_Front_Gate", "XT90_Keeper_Clamp", "Rear_ESC_Bracket", "Dowel_FlangeStandoff_M3_",
        "Ref_LiPo_12S_Stick", "Ref_ESC_4in1", "Ref_Carrier_PDU", "Ref_FathomX", "Ref_PiZero", "Ref_FC_LucidH7",
        "Ref_Compass_IST8310", "Ref_Camera_USB", "Ref_ReedSwitch_59140", "Ref_Fuse_100A",
        "Conn_", "Cable_12S_", "Wire_", "Screw_PDU_", "Screw_FC_", "Screw_FathomX_", "Screw_PiZero_",
        "Screw_Cam_", "Screw_BatStop_", "Screw_XT90Clamp_", "Screw_SledSplice_", "Screw_ReedSwitch_", "Screw_ESC_",
    ))
    part_shots.extend([
        (ASM_SC, "raw_v95_reed_dome_closeup.png",
         {"target": [182, -4, 0], "yaw": -1.04, "pitch": 0.20, "distance": 215},
         reed_keep,
         ["Ref_WTE_Dome:opacity=0.14,color=#a5d8ff", "Ref_WTE_Flange_Fore:opacity=0.22,color=#64748b",
          "Ref_ReedSwitch_59140:color=#f26c1d", "Wire_ReedSwitch_Reset:color=#22c55e",
          "Battery_Front_Gate:color=#e85d04", "XT90_Keeper_Clamp:color=#f26c1d",
          "Conn_Pack_XT90:color=#eab308", "Sled_Fore:color=#435061"]),
        (ASM_SC, "raw_v95_aft_zeromachine.png",
         {"target": [-182, 0, 8], "yaw": 2.48, "pitch": 0.24, "distance": 260},
         aft_keep,
         ["EndCap_Anchor_Ring:color=#f26c1d", "Rear_ESC_Bracket:color=#38bdf8",
          "Dowel_FlangeStandoff_M3_1:color=#eab308", "Dowel_FlangeStandoff_M3_2:color=#eab308",
          "Ref_WTE_EndCap_Aft:color=#475569", "Sled_Aft:color=#3b4758"]),
        (ASM_SC, "raw_v95_sled_option_a.png",
         {"target": [22, 0, 6], "yaw": -0.62, "pitch": 0.34, "distance": 465},
         sled_opt_a_keep,
         ["Battery_Front_Gate:color=#e85d04", "XT90_Keeper_Clamp:color=#f26c1d", "Rear_ESC_Bracket:color=#38bdf8",
          "Conn_Pack_XT90:color=#eab308", "Ref_ReedSwitch_59140:color=#f26c1d", "Wire_ReedSwitch_Reset:color=#22c55e",
          "Sled_Aft:color=#435061", "Sled_Fore:color=#4b596c"]),
    ])
    for sc_file, fname, cam, keep_bodies, styles in part_shots:
        dst = RAW_DIR / fname
        if dst.exists() and fname not in force_rerender:
            print(f"  Cached {fname} (skipping re-render)")
            continue
        cmds = None
        if keep_bodies is not None:
            keep_set = set(keep_bodies)
            drop = [n for n in get_bodies(sc_file) if n not in keep_set]
            if drop:
                cmds = [SC.remove_bodies(drop)]
        safe_styles = [s for s in (styles or []) if ":" in s and s.count(":") == 1] or None
        print(f"  Rendering {fname} ({'all' if keep_bodies is None else len(keep_bodies)} bodies)...")
        SC.snapshot_cad(
            sc_file, dst, commands=cmds, camera=cam, bodies=safe_styles,
            width=1280, height=840, quality="fine", no_grid=True, no_axes=True
        )

    # Extra dedicated V9.5 shots: (a) genuine V9.5 Y=0 Cold-Pod cutaway (re-render for zero-machining stack!), (b) Full Option A Y=0 cutaway, (c) QuadShroud open X=-266 pour pockets
    coldpod_dst = RAW_DIR / "raw_v95_coldpod_cut.png"
    print("  Rendering raw_v95_coldpod_cut.png (V9.5 Y=0 zero-machining cold-pod section)...")
    SC.snapshot_cad(
        ASM_SC, coldpod_dst,
        camera={"target": [-168, 5, 10], "yaw": 0.48, "pitch": 0.22, "distance": 430},
        section="y=0,flip", width=1280, height=840, quality="fine", no_grid=True, no_axes=True
    )
    cut_dst = RAW_DIR / "raw_v95_cutaway_y0_final.png"
    print("  Rendering raw_v95_cutaway_y0_final.png (V9.5 Option A + Zero-Machining full Y=0 cutaway)...")
    SC.snapshot_cad(
        ASM_SC, cut_dst,
        camera={"target": [-165, 0, 12], "yaw": 0.0, "pitch": 0.06, "distance": 1060},
        section="y=0,flip", width=1400, height=840, quality="fine", no_grid=True, no_axes=True
    )
    qs_pour_dst = RAW_DIR / "raw_quadshroud_pour_pockets.png"
    if not qs_pour_dst.exists():
        print("  Rendering raw_quadshroud_pour_pockets.png (QuadShroud X=-266 pour mouths)...")
        qs_sc = PARTS / "02_quad_shroud_module.sc"
        qs_drop = [n for n in get_bodies(qs_sc) if n != "QuadShroud_Quadrant"]
        SC.snapshot_cad(
            qs_sc, qs_pour_dst,
            commands=[SC.remove_bodies(qs_drop)] if qs_drop else None,
            camera={"target": [-240, 55, 55], "yaw": 2.48, "pitch": 0.24, "distance": 320},
            bodies=["QuadShroud_Quadrant:color=#4b596c"],
            width=1280, height=840, quality="fine", no_grid=True, no_axes=True
        )


def build_plate_00_parts_inventory() -> None:
    im, d, y0 = start_plate(
        1880, 1260, "PARTS",
        "WHAT'S IN THE BOX — ALL 17 UNIQUE (28 TOTAL) BAMBU LAB H2D PRINTED ASA PARTS",
        "Zero-Infill-Air Subsea Standard: ALL exterior parts 100% SOLID ASA (1.05 g/cm³) | Only dry internal sled uses 15% gyroid | Total ASA: 5.10 kg (6 spools)"
    )
    pw, ph, gap = 595, 560, 18
    cards = [
        ("A", "Internal Dry Sled (4 Parts — 15% Gyroid)", "Sled_Aft · Sled_Fore · Orange Gate · Orange XT90_Keeper_Clamp",
         RAW_DIR / "raw_v95_sled_option_a.png",
         ["+ Bed faces: Flat X=0 (Sled), X=+194.5 (Gate), Y=-39.6 (Clamp)", "  Dry 0 atm inside Al tube -> 4 walls / 15% gyroid (0% support)"]),
        ("B", "4x Kort 19A Propulsion Modules (16 Parts — 100% SOLID)", "QuadShroud x4 (371g) · Backplate/Nose/AftSpin x4 (120g/pod)",
         V94_IMG / "guide_03_quad_thruster.png",
         ["+ Bed face: Flat X=-266 aft face (QuadShroud, 0% support)", "! Match all 4 spinner sets within +-0.5 g for zero vibration"]),
        ("C", "3x Upper Monolithic Clamshells (100% SOLID + Pour Bays)", "Fore_Nose (235g) · Fore_Aft (301g) · Tail_Mid (439g)",
         RAW_DIR / "raw_upper_exterior.png",
         ["+ Fits Bambu H2D 300x320x320 (max 221x207x104 mm, 0 HIPS!)", "! 100% SOLID 2.02 mm shells -> 3 watertight upper pour bays"]),
        ("D", "3x Lower Monolithic Clamshells (100% SOLID Free-Flood)", "Fore_Nose (316g) · Fore_Aft (436g) · Tail_Mid (591g)",
         RAW_DIR / "raw_lower_belly_pockets.png",
         ["+ Recessed chin beam scoop + 3 flush belly ballast pockets", "! Use HIPS dual-nozzle support only in Nose_Lower Lumen bay"]),
        ("E", "Nose_Bezel_Fairing (x1 — 100% SOLID ASA)", "138 x 138 x 54 mm | 141.0 g | Flat bed face X=+176 mm",
         RAW_DIR / "raw_nose_bezel.png",
         ["+ C-infinity seamless mate from ForeBlend_Nose to dome flange", "+ Pops off tool-free with front dome for 60-sec battery swap"]),
        ("F", "Tailboom_Aft + 3x Orange Ballast Spacers (100% SOLID)", "Tailboom_Aft (230x108x108 mm, 309g) + 3x Spacers (30.3g ea)",
         RAW_DIR / "raw_tailboom_aft_mouth.png",
         ["+ Bed face: Flat X=-465 mouth | Integral Ø18mm tether sleeve", "+ Print 3x 57x41x11.5mm orange spacers (1 SW / 3 FW)"]),
    ]
    for i, (tag, t1, t2, img, flines) in enumerate(cards):
        col, row = i % 3, i // 3
        x = 20 + col * (pw + gap)
        y = y0 + row * (ph + gap)
        draw_panel_box(im, d, x, y, pw, ph, tag, t1, t2, img, pad_frac=0.06, footer_lines=flines)
    save_plate(im, "plate_00_parts_inventory.png")


def build_plate_01_endcap_machining() -> None:
    """Exact vector-accurate ZERO-MACHINING blueprint for stock Blue Robotics BR-102993-007 (15-port), SendCutSend EndCap_Anchor_Ring & BR-100665 factory flange."""
    im, d, y0 = start_plate(
        1880, 1020, "STEP 1-2",
        "ZERO-MACHINING AFT ENDCAP — STOCK BR-102993-007 (15-PORT) + SENDCUTSEND ANCHOR RING & BR-100665 FLANGE",
        "0 Drilling · 0 Tapping · 0 Reaming! | Stock Blue Robotics BR-102993-007 + BR-100665 + Same-Lot SendCutSend 0.125\" 5052-H32 Stack"
    )
    pw, ph = 910, 910
    panels = [
        (20, y0, "1", "OUTER AFT FACE — Stock BR-102993-007 + EndCap_Anchor_Ring", "4x M14 Motors · 4x M10 Aux · 7x Blanks · 6x M3x14 Clamp · 4x M4 Taps", "outer"),
        (950, y0, "2", "INNER FLANGE FACE — Stock BR-100665 Factory Ø94 mm M3 Holes", "2x Factory M3x0.5 @ (±47.0, 0.0) -> ESC Bracket + Ø5x15mm Drawer Standoffs", "inner"),
    ]
    for x, y, num, t1, t2, mode in panels:
        ix, iy, iw, ih = draw_panel_box(
            im, d, x, y, pw, ph, num, t1, t2, None,
            footer_lines=(
                ["+ 6x M3x14 SHCS (Ø108mm) clamp 0.125\" 5052 Anchor Ring METAL-TO-METAL (0 plastic creep!)",
                 "+ 4x SendCutSend M4x0.7 taps (Ø106.8mm @ 15/105/195/285°) anchor QuadShroud w/ M4x8 + Loctite 243"]
                if mode == "outer" else
                ["+ ZERO ENDCAP MACHINING! Uses Blue Robotics' factory-tapped BR-100665 M3 holes @ (±47.0, 0.0)!",
                 "+ 2x M3x14 studs + Ø5.0x15mm round Al standoffs clamp Rear_ESC_Bracket & guide Sled_Aft (94mm span!)"]
            )
        )
        d.rectangle([ix, iy, ix + iw, iy + ih], fill=(238, 241, 246))
        cx, cy = ix + iw // 2, iy + ih // 2 - 10
        scale = 5.15  # px per mm -> R=60.15 mm => 310 px radius

        # Crosshairs
        d.line([(cx - 355, cy), (cx + 355, cy)], fill=(195, 202, 212), width=1)
        d.line([(cx, cy - 355), (cx, cy + 355)], fill=(195, 202, 212), width=1)
        d.text((cx + 305, cy - 18), "+Y (STBD)", fill=(90, 96, 108), font=font(12, True, mono=True))
        d.text((cx - 38, cy - 352), "+Z (UP)", fill=(90, 96, 108), font=font(12, True, mono=True))

        def pt(ym: float, zm: float) -> Tuple[int, int]:
            return int(round(cx + ym * scale)), int(round(cy - zm * scale))

        if mode == "outer":
            # Stock BR-102993-007 ±18.21° side pry tabs (R = 60.15 mm) drawn behind main disc
            r_pry = int(60.15 * scale)
            d.pieslice([cx - r_pry, cy - r_pry, cx + r_pry, cy + r_pry], -19, 19, fill=(92, 100, 112), outline=(22, 26, 32), width=2)
            d.pieslice([cx - r_pry, cy - r_pry, cx + r_pry, cy + r_pry], 161, 199, fill=(92, 100, 112), outline=(22, 26, 32), width=2)
            # SendCutSend 0.125" 5052-H32 EndCap_Anchor_Ring (R_out = 59.8 mm, ID = 94.0 mm) highlighted in warm metallic orange tint
            r_ring = int(59.8 * scale)
            r_cap = int(57.15 * scale)
            r_bore = int(47.0 * scale)
            d.ellipse([cx - r_ring, cy - r_ring, cx + r_ring, cy + r_ring], fill=(196, 102, 42), outline=(22, 26, 32), width=3)
            d.ellipse([cx - r_cap, cy - r_cap, cx + r_cap, cy + r_cap], fill=None, outline=(255, 224, 190), width=1)
            d.ellipse([cx - r_bore, cy - r_bore, cx + r_bore, cy + r_bore], fill=(66, 74, 86), outline=(28, 32, 38), width=2)

            # All 15 REAL factory BR-102993-007 ports (exact STEP coords!)
            active_ports = [
                (+26.97, +24.27, 7.0, "T1_UR\nM14", (45, 130, 210)),
                (-26.97, +24.27, 7.0, "T2_UL\nM14", (45, 130, 210)),
                (-30.28, -19.99, 7.0, "T3_LL\nM14", (45, 130, 210)),
                (+30.28, -19.99, 7.0, "T4_LR\nM14", (45, 130, 210)),
                ( +9.72, +37.03, 5.0, "LUMEN", (14, 165, 233)),
                (  0.00, +20.18, 5.0, "TETH",  (234, 179, 8)),
                ( +9.72, -12.58, 5.0, "BAR30", (56, 189, 120)),
                ( -9.72, -12.58, 5.0, "VENT",  (200, 205, 215)),
            ]
            blank_ports = [
                (+36.18,  +2.70, 7.0, "M14"),
                (-36.18,  +2.70, 7.0, "M14"),
                (+11.73, -34.34, 7.0, "M14"),
                (-11.73, -34.34, 7.0, "M14"),
                ( -9.72, +37.03, 5.0, "M10"),
                (+14.62,  +6.25, 5.0, "M10"),
                (-14.62,  +6.25, 5.0, "M10"),
            ]
            for py, pz, rad_mm, sz in blank_ports:
                px, ppy = pt(py, pz)
                rp = int(rad_mm * scale)
                d.ellipse([px - rp, ppy - rp, px + rp, ppy + rp], fill=(42, 47, 54), outline=(120, 128, 140), width=2)
                d.text((px - 14, ppy - 7), "BLK", fill=(165, 172, 184), font=font(10, True, mono=True))
            for py, pz, rad_mm, lbl, col in active_ports:
                px, ppy = pt(py, pz)
                rp = int(rad_mm * scale)
                d.ellipse([px - rp, ppy - rp, px + rp, ppy + rp], fill=col, outline=(18, 22, 28), width=2)
                d.text((px - rp + 5, ppy - (12 if "\n" in lbl else 6)), lbl, fill=(14, 18, 24) if col == (234, 179, 8) or col == (200, 205, 215) else (255, 255, 255), font=font(10, True, mono=True))

            # 6x Factory Ø108.00mm M3x14 SHCS (30/90/150/210/270/330 deg -> clamps Anchor Ring metal-to-metal!)
            for ang in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
                my, mz = 54.0 * math.cos(math.radians(ang)), 54.0 * math.sin(math.radians(ang))
                mx, mpy = pt(my, mz)
                rm = int(2.5 * scale)
                d.ellipse([mx - rm, mpy - rm, mx + rm, mpy + rm], fill=GREEN_OK, outline=(255, 255, 255), width=2)

            # 4x SendCutSend M4x0.7 Tapped Hull Anchors on Ø106.80mm (15/105/195/285 deg!)
            for idx, ang in enumerate((15.0, 105.0, 195.0, 285.0), start=1):
                my, mz = 53.4 * math.cos(math.radians(ang)), 53.4 * math.sin(math.radians(ang))
                mx, mpy = pt(my, mz)
                rm = int(3.0 * scale)
                d.ellipse([mx - rm, mpy - rm, mx + rm, mpy + rm], fill=(255, 255, 255), outline=ORANGE, width=3)
                ox = mx + (28 if my >= 0 else -168)
                oy = mpy + (-26 if mz >= 0 else 10)
                d.line([(mx, mpy), (ox + (0 if my >= 0 else 142), oy + 12)], fill=ORANGE, width=2)
                d.rectangle([ox, oy, ox + 152, oy + 26], fill=(28, 18, 12), outline=ORANGE_HI, width=1)
                d.text((ox + 5, oy + 6), f"M4#{idx} {int(ang)}° ({my:+.1f},{mz:+.1f})", fill=(255, 225, 200), font=font(10, True, mono=True))

            # Legend strip inside top-left
            d.rectangle([ix + 12, iy + 12, ix + 258, iy + 84], fill=(24, 28, 34), outline=BORDER, width=1)
            d.text((ix + 20, iy + 18), "GREEN = 6x M3x14 Factory Ø108", fill=GREEN_OK, font=font(11, True, mono=True))
            d.text((ix + 20, iy + 36), "WHITE = 4x M4 Tap (AnchorRing)", fill=(255, 225, 200), font=font(11, True, mono=True))
            d.text((ix + 20, iy + 54), "BLK   = 7x WetLink Blanks (4+3)", fill=TXT_MUTED, font=font(11, True, mono=True))
        else:
            # Inner BR-100665 Flange Face (Piston OD = 103.91mm, Clear Bore = Ø88.50mm, 4x Factory M3 @ Ø94.0mm)
            r_fl = int(57.15 * scale)
            r_pis = int(51.95 * scale)
            r_cb = int(44.25 * scale)
            d.ellipse([cx - r_fl, cy - r_fl, cx + r_fl, cy + r_fl], fill=(56, 63, 74), outline=(22, 26, 32), width=3)
            d.ellipse([cx - r_pis, cy - r_pis, cx + r_pis, cy + r_pis], fill=(82, 92, 106), outline=(185, 195, 210), width=2)
            d.ellipse([cx - r_cb, cy - r_cb, cx + r_cb, cy + r_cb], fill=(42, 48, 56), outline=(145, 155, 170), width=2)

            # Outline of SendCutSend Rear_ESC_Bracket downward flange bolted across (-47, 0) & (+47, 0) -> ESC shelf Z=+22.175!
            bx0, by0 = pt(-50.5, +22.2)
            bx1, by1 = pt(+50.5, -5.0)
            d.rectangle([bx0, by0, bx1, by1], fill=(32, 92, 134), outline=(120, 210, 255), width=2)
            d.text((cx - 115, by0 + 14), "SendCutSend 0.125\" 5052-H32\nRear_ESC_Bracket (Downward Flange)", fill=(235, 248, 255), font=font(12, True, mono=True))

            # 2x ACTIVE Factory-Tapped BR-100665 M3 Holes @ (±47.0, 0.0)
            for sgn, lbl in [(+1, "+47.0, 0.0"), (-1, "-47.0, 0.0")]:
                mx, mpy = pt(sgn * 47.0, 0.0)
                rm = int(3.4 * scale)
                d.ellipse([mx - rm, mpy - rm, mx + rm, mpy + rm], fill=ORANGE_HI, outline=(255, 255, 255), width=2)
                ox = mx + (-155 if sgn > 0 else -18)
                oy = mpy + 42
                d.line([(mx, mpy), (ox + 85, oy)], fill=ORANGE_HI, width=2)
                d.rectangle([ox, oy, ox + 178, oy + 52], fill=(28, 18, 12), outline=ORANGE_HI, width=1)
                d.text((ox + 6, oy + 5), "FACTORY BR-100665 M3", fill=ORANGE_HI, font=font(11, True, mono=True))
                d.text((ox + 6, oy + 20), f"({lbl}) -> M3x14 Stud", fill=(245, 245, 245), font=font(10, True, mono=True))
                d.text((ox + 6, oy + 34), "+ Ø5.0x15mm Standoff!", fill=CYAN_ACC, font=font(10, True, mono=True))

            # 2x Unused spare factory BR-100665 M3 holes @ (0, ±47.0)
            for sz in (+47.0, -47.0):
                mx, mpy = pt(0.0, sz)
                rm = int(2.2 * scale)
                d.ellipse([mx - rm, mpy - rm, mx + rm, mpy + rm], fill=(130, 140, 154), outline=(40, 46, 54), width=2)
                d.text((mx + 14, mpy - 7), f"Spare Factory M3 (0,{sz:+.0f})", fill=(40, 48, 60), font=font(10, True, mono=True))

            # Central bore clearance callout
            d.text((cx - 102, cy + 128), "Ø88.50 mm Clear Bore\n100% OPEN for 12x 14AWG\nMotor Wires & Aux Loops!", fill=(220, 232, 244), font=font(12, True, mono=True))

    save_plate(im, "plate_01_endcap_machining.png")


def build_plate_02_heatset_inserts() -> None:
    im, d, y0 = start_plate(
        1880, 820, "STEP 3",
        "BRASS HEAT-SET THREADED INSERTS — ONLY 25 TOTAL INSERTS (70% REDUCED VS. TYPICAL ROV)",
        "Soldering iron @ 235-245 °C | Press slowly and squarely -0.2 mm below surface | Let cool 30 s untouched | Permanent hull seams self-tap into Ø3.8 mm pilots!"
    )
    draw_panel_box(
        im, d, 20, y0, 910, 710, "3A",
        "Internal Dry Sled — 22x Inserts (Sled_Aft + Sled_Fore + Front Gate)",
        "12x M2.5 (4.0mm!) · 4x M3 (4.0mm!) · 2x M3 (6.8mm FrontGate) · 4x M2 (4.8mm Cam)",
        RAW_DIR / "raw_v95_sled_option_a.png", pad_frac=0.06,
        footer_lines=[
            "! CRITICAL: Deck inserts MUST be 4.0 mm SHORT (keeps >=2.0 mm floor above Z=+12 LiPo chute!)",
            "+ Sled_Aft: 4x M2.5 (PDU) | Sled_Fore: 8x M2.5 (Fathom/Pi), 4x M3 (Front FC), 2x M3 (Gate) | Gate: 4x M2 (Cam)",
        ],
    )
    draw_panel_box(
        im, d, 950, y0, 910, 710, "3B",
        "Flush Belly Ballast Pockets — 3x M4 Inserts (Lower Clamshells)",
        "ForeBlend_Aft_Lower: 2x M4x6.0 (X=-140, -76) | Tailboom_Mid_Lower: 1x M4x6.0 (X=-315)",
        RAW_DIR / "raw_ballast_inserts.png", pad_frac=0.06,
        footer_lines=[
            "+ Press squarely from underside into the 3 recessed ceiling bosses (Ø5.6 mm bores)",
            "+ Rated for 100+ field salt<->freshwater ballast swaps without stripping ASA threads!",
        ],
    )
    save_plate(im, "plate_02_heatset_inserts.png")


def build_plate_03_internal_sled() -> None:
    im, d, y0 = start_plate(
        1880, 860, "STEP 4-7",
        "CARRIER PDU v3.1 BRING-UP, OPEN-SIDED DROP-IN -Y HARNESS, CLAMPED XT90-S & STARBOARD REED",
        "Complete Gate-2 Bench Smoke Test BEFORE installing hull! Pre-solder 8 AWG harness on bench and drop straight into open -Y channel & 45° deck U-notches!"
    )
    draw_panel_box(
        im, d, 20, y0, 560, 750, "4",
        "Carrier PDU v3.1 Smoke Test (44.4 V @ 200 mA)",
        "J3 Pin 1 = NC | 12.00 V @ J4 | 5.05 V @ J6 | J9 Reed",
        V94_IMG / "guide_pdu_3d_iso.png", pad_frac=0.06,
        footer_lines=[
            "! VERIFY J3 PIN 1 = NC (50.4V kills 8S Lucid H7!)",
            "+ Short J9 -> 12V & 5V snap 0V; open -> clean boot!",
            "+ J7 wet -> J8.4 <0.2V | I2C: 0x40·0x76·0x0E",
        ],
    )
    draw_panel_box(
        im, d, 598, y0, 622, 750, "5-6",
        "Option A Front-Access Sled + Open-Sided -Y Drop-In Chase",
        "Zero trapped wires! Bolt orange XT90_Keeper_Clamp (2x M2.5x8)",
        RAW_DIR / "raw_v95_sled_option_a.png", pad_frac=0.04,
        footer_lines=[
            "+ Pre-solder 8AWG trunk on bench -> drop sideways into -Y U-notches!",
            "+ Front Lucid H7 FC @ X=+138..+174 (wide-open 12-o'clock USB-C/SD!)",
            "+ All 5V/12V/signal wires run +Y; zero floating stubs anywhere",
        ],
    )
    draw_panel_box(
        im, d, 1238, y0, 622, 750, "7",
        "Clamped -Y XT90-S, DIN 464 Knobs & Starboard Side Reed",
        "XT90_Keeper_Clamp (2x M2.5x8) · DIN 464 Ø12mm · Reed (2:30)",
        RAW_DIR / "raw_v95_reed_dome_closeup.png", pad_frac=0.05, accent=GREEN_OK,
        footer_lines=[
            "+ Pop dome -> 1-hand unplug clamped -Y XT90-S (0 screws!) or plug FC USB!",
            "+ Spin 2x DIN 464 Ø12mm knurled thumbscrews @ 6 o'clock -> swap battery!",
            "+ Hold N52 magnet at 2:30 (starboard) dome wall 3s = cold reset!",
        ],
    )
    save_plate(im, "plate_03_internal_sled_avionics.png")


def build_plate_04_endcap_coldpod() -> None:
    im, d, y0 = start_plate(
        1880, 840, "STEP 8-10",
        "ZERO-MACHINING AFT COLD-POD (SENDCUTSEND ANCHOR RING + FACTORY FLANGE ESC) & -10 inHg VACUUM GATE",
        "ALWAYS pass the 20-minute -10 inHg dry vacuum hold BEFORE bolting exterior fairings! Zero drilling or tapping anywhere on endcap."
    )
    draw_panel_box(
        im, d, 20, y0, 610, 730, "8",
        "Zero-Machining Aft Stack (BR-102993-007 + Ring + ESC)",
        "6x M3x14 Anchor Ring · 2x Ø5x15mm Factory Standoffs",
        RAW_DIR / "raw_v95_aft_zeromachine.png", pad_frac=0.05,
        footer_lines=[
            "+ Bolt EndCap_Anchor_Ring (orange) w/ 6x M3x14 (Ø108mm)",
            "+ Clamp Rear_ESC_Bracket (blue) w/ 2x Ø5x15 standoffs!",
            "+ Seal 7x spare BR-102993-007 ports w/ 4xM14+3xM10 blanks",
        ],
    )
    draw_panel_box(
        im, d, 648, y0, 612, 730, "9",
        "Heatsink-Down AM32 ESC & 12x 14 AWG Phase Risers",
        "1.0mm thermal pads | Horizontal 1000uF cap | Y=0 Cutaway",
        RAW_DIR / "raw_v95_coldpod_cut.png", pad_frac=0.04,
        footer_lines=[
            "+ ESC->Bracket: 4x M3x10 BH + Loctite 243 (0.6 N·m)",
            "! Solder 63V 1000uF cap HORIZONTALLY at front BAT+/BAT-",
            "+ Wide-open Ø88.5mm bore feeds 12x 14AWG + aux loops!",
        ],
    )
    # Right checklist card: Step 10 Mandatory Dry Vacuum Gate
    x, y, w, h = 1280, y0, 580, 730
    ix, iy, iw, ih = draw_panel_box(
        im, d, x, y, w, h, "10",
        "MANDATORY PRE-HULL VACUUM GATE",
        "Pass BEFORE installing ANY exterior hull shell!",
        None, accent=GREEN_OK,
    )
    d.rectangle([ix, iy, ix + iw, iy + ih], fill=(22, 24, 28))
    steps_txt = [
        ("1. INSERT 12S LIPO & LOCK FRONT GATE",
         "Slide ManiaX 12S 6000mAh stick in (leads FORWARD +X!)\nuntil seated on rear stops. Spin 2x DIN 464 Ø12mm knurled\nthumbscrews @ 6 o'clock, then 1-hand plug clamped -Y XT90-S."),
        ("2. MATE AFT SERVICE PLUGS & DOCK SLED",
         "Mate compact aft XT90 + J2 Micro-Fit 12P (arches X<=-22).\nSlide Sled_Aft straight onto twin Ø5x15mm factory-flange\nstandoffs (±47,0). (Never needs pulling for battery swaps!)"),
        ("3. SEAL 4\" Al WTE TUBE & DOME",
         "Clean tube bores + O-rings with IPA. Apply whisper-\nthin Molykote 111. Slide 400 mm tube over drawer\nand seat front acrylic dome flange."),
        ("4. PULL -10 inHg (-34 kPa) FOR 20 MIN",
         "Remove M10 vent cap (-9.72,-12.58), attach vacuum\npump, pull -10 inHg, lock valve, wait 20 minutes."),
        ("PASS CRITERIA: < 0.5 inHg LOSS",
         "Zero steady drop = CLEAR FOR HULL ASSEMBLY!\nCheck 7x blank plugs, 4x M14 trefoils & O-rings now\n(2-min bench fix vs. 45-min teardown later)."),
    ]
    cy = iy + 22
    for head, body in steps_txt:
        is_pass = head.startswith("PASS")
        col = GREEN_OK if is_pass else ORANGE_HI
        d.rectangle([ix + 16, cy, ix + iw - 16, cy + (118 if not is_pass else 112)], fill=(30, 34, 40) if not is_pass else (16, 40, 28), outline=col, width=1)
        d.text((ix + 28, cy + 10), head, fill=col, font=font(14, True, mono=True))
        d.multiline_text((ix + 28, cy + 34), body, fill=TXT_MAIN, font=font(13, False), spacing=5)
        cy += 129
    save_plate(im, "plate_04_endcap_coldpod.png")


def build_plate_05_propulsion_quadrant() -> None:
    im, d, y0 = start_plate(
        1880, 840, "STEP 11-13",
        "4x REAR-OUTPUT-SHAFT MARIN KORT 19A PROPULSION MODULES & CW / CCW PROP CLOCK",
        "Assemble all 4 quadrants identically on bench (all 100% SOLID ASA) | Verify 2.4 mm uniform radial prop tip clearance!"
    )
    draw_panel_box(
        im, d, 20, y0, 1140, 730, "11-12",
        "Per-Quadrant Motor, 2-Piece Haack Spinner & Ø120 mm Kaplan Prop Stack (Repeat 4x)",
        "4x M4x14 BH (motor base, Loctite 243) · 4x M4x10 BH (backplate, Loctite 243) · 1x M5x20 (nose cone, NO Loctite)",
        V94_IMG / "guide_03_quad_thruster.png", pad_frac=0.05,
        footer_lines=[
            "! ORDER REAR-OUTPUT-SHAFT F5085: shaft exits SAME stationary base as 3 motor phase wires (X=-198.5)!",
            "+ Torque M8 prop locknut 4-5 N·m -> spin by hand -> confirm 2.4 mm gap around Ø124.8 mm Kort throat -> seat AftSpinner",
        ],
    )
    # Right panel: Vector Aft-Looking Thruster Handedness & Spin Clock!
    x, y, w, h = 1180, y0, 680, 730
    ix, iy, iw, ih = draw_panel_box(
        im, d, x, y, w, h, "13",
        "THRUSTER CLOCK & CW / CCW PROP MAP",
        "Viewed Looking FORWARD from Tail (Aft -> Fore)",
        None, accent=CYAN_ACC,
        footer_lines=[
            "+ Upper 2 shrouds (T1_UR, T2_UL) get 27 mL pour foam each",
            "+ Lower 2 shrouds (T3_LL, T4_LR) stay OPEN (free-flood)",
        ],
    )
    d.rectangle([ix, iy, ix + iw, iy + ih], fill=(238, 241, 246))
    cx, cy = ix + iw // 2, iy + ih // 2
    # Crosshairs BEHIND hull circle
    d.line([(cx - 260, cy), (cx + 260, cy)], fill=(185, 194, 206), width=1)
    d.line([(cx, cy - 255), (cx, cy + 255)], fill=(185, 194, 206), width=1)
    # Central torpedo hull circle
    d.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=(42, 47, 56), outline=(18, 22, 28), width=3)
    d.text((cx - 46, cy - 16), "HULL BODY\n(AFT VIEW)", fill=(230, 235, 242), font=font(13, True, mono=True))

    quads = [
        ("T1_UR", "M1 / SERVO1", "CW (+1)",  +1, -1, ORANGE,   "POUR 27mL"),
        ("T2_UL", "M2 / SERVO2", "CCW (-1)", -1, -1, CYAN_ACC, "POUR 27mL"),
        ("T3_LL", "M3 / SERVO3", "CW (+1)",  -1, +1, ORANGE,   "LEAVE OPEN"),
        ("T4_LR", "M4 / SERVO4", "CCW (-1)", +1, +1, CYAN_ACC, "LEAVE OPEN"),
    ]
    off = 148
    for tid, ch, hand, sx, sy, col, foam_lbl in quads:
        qx, qy = cx + sx * off, cy + sy * off
        d.ellipse([qx - 76, qy - 76, qx + 76, qy + 76], fill=(32, 37, 44), outline=col, width=5)
        d.ellipse([qx - 22, qy - 22, qx + 22, qy + 22], fill=(70, 128, 185), outline=(255, 255, 255), width=2)
        # Rotation direction label inside ring
        d.text((qx - 34, qy - 62), tid, fill=(255, 255, 255), font=font(17, True, mono=True))
        d.text((qx - 38, qy + 30), hand, fill=col, font=font(15, True, mono=True))
        # Outer tag box
        bx = qx - 96
        by = qy - 118 if sy < 0 else qy + 84
        d.rectangle([bx, by, bx + 192, by + 34], fill=(24, 28, 34), outline=col, width=1)
        d.text((bx + 8, by + 4), f"{ch} | {foam_lbl}", fill=(245, 245, 245), font=font(11, True, mono=True))
        d.text((bx + 8, by + 18), "Prop = " + ("RIGHT-HAND (CW)" if hand.startswith("CW") else "LEFT-HAND (CCW)"), fill=TXT_MUTED, font=font(10, False, mono=True))

    save_plate(im, "plate_05_propulsion_quadrant.png")


def build_plate_06_pour_foam_bays() -> None:
    im, d, y0 = start_plate(
        1880, 1240, "STEP 14-16",
        "CLOSED-CELL MARINE POUR FOAM — 6 WATERTIGHT UPPER BAYS = 3.823 L (0 LEAKS, 0.000 L INFILL AIR)",
        "Use U.S. Composites 8 lb/ft³ (0.128 g/cm³, 250 psi / 171 m crush, SF=4.28x @ 40m) | Stand each bay vertically, pour 100% flush, seal with 2 coats West System 105/205!"
    )
    pw, ph, gap = 595, 550, 18
    bays = [
        ("14A", "ForeBlend_Nose_Upper — 982.0 mL (100% Full)", "Open flat mouth X=-25 mm | ~138 g mixed liquid (2 lifts)",
         RAW_DIR / "raw_pour_fore_nose.png", GREEN_OK,
         ["+ Stand nose-down on padded towel -> pour flat X=-25 up", "+ 100% unbroken chamber (0 Lumen holes on upper shell!)"]),
        ("14B", "ForeBlend_Aft_Upper — 927.9 mL (100% Full)", "Open flat mouth X=-198 mm | ~130 g mixed liquid (2 lifts)",
         RAW_DIR / "raw_pour_fore_aft.png", GREEN_OK,
         ["+ Mask 4x QuadShroud mortises & bolt bores before pouring", "+ Flush-trim cured dome to flat X=-198 bulkhead"]),
        ("14C", "Tailboom_Mid_Upper — 1,526.2 mL (100% Full)", "Open flat mouth X=-266 mm | ~215 g mixed liquid (3 lifts)",
         RAW_DIR / "raw_pour_tail_mid.png", GREEN_OK,
         ["+ Largest single buoyancy bay! Pour in 3x 70g lifts (15m apart)", "+ Mask Ø11mm centerline tether slot & X=-266 pilot holes"]),
        ("15A", "Tailboom_Aft Cone — 333.3 mL (To -487.5 Shoulder)", "Open flat mouth X=-465 mm | ~47 g mixed liquid (1 lift)",
         RAW_DIR / "raw_tailboom_aft_mouth.png", GREEN_OK,
         ["+ Mask Ø18mm integral tether sleeve & X=-465..-487.5 socket!", "+ Trim foam cleanly to inner X=-487.5 tenon step"]),
        ("15B", "2x QuadShroud_Upper Pockets — 54.0 mL Total", "T1_UR (27 mL) & T2_UL (27 mL) @ X=-266 | ~8 g liquid",
         RAW_DIR / "raw_quadshroud_pour_pockets.png", GREEN_OK,
         ["+ Pour ONLY T1_UR & T2_UL upper pockets (2x 13.5 mL each)", "+ Leave T3_LL & T4_LR lower pockets completely open!"]),
        ("16", "DO NOT POUR — 3x LOWER CLAMSHELLS FREE-FLOOD!", "Fore_Nose_Lower · Fore_Aft_Lower · Tail_Mid_Lower = EMPTY",
         RAW_DIR / "raw_lower_interior_vents.png", RED_NO,
         ["X NEVER pour foam into lower shells (ruins BG_z righting!)", "+ Confirm all Ø5.0 mm belly/side flood vents are 100% open"]),
    ]
    for i, (num, t1, t2, img, acc, flines) in enumerate(bays):
        col, row = i % 3, i // 3
        x = 20 + col * (pw + gap)
        y = y0 + row * (ph + gap)
        draw_panel_box(im, d, x, y, pw, ph, num, t1, t2, img, pad_frac=0.06, accent=acc, footer_lines=flines)
    save_plate(im, "plate_06_pour_foam_bays.png")


def build_plate_07_lumen_bench_install() -> None:
    im, d, y0 = start_plate(
        1880, 820, "STEP 17",
        "BENCH INSTALLATION OF RECESSED CHIN LUMEN R2 (ZERO-FRUSTRATION DROP-IN ASSEMBLY)",
        "Install Blue Robotics Lumen R2 into ForeBlend_Nose_Lower UPSIDE-DOWN ON THE BENCH BEFORE mounting onto the 4\" WTE tube!"
    )
    draw_panel_box(
        im, d, 20, y0, 910, 710, "17A",
        "Inside Bench View — Drop-In 15.2 mm WetLink U-Slot & 89 mm Rear Access",
        "Slide Lumen in from +X -> drop M10 WetLink/cable into open U-slot -> drive 2x M3x12 SHCS!",
        RAW_DIR / "raw_lumen_bench_inside.png", pad_frac=0.05,
        footer_lines=[
            "+ Open 15.2 mm U-slot passes full Ø14.5 mm M10 WetLink plug (ZERO unpotting/re-crimping!)",
            "+ Full 89 mm straight-in rear hex-driver tunnel -> 2x M3x12 SHCS + Loctite 243 (metal Lumen ONLY!)",
        ],
    )
    draw_panel_box(
        im, d, 950, y0, 910, 710, "17B",
        "Exterior Inspection — Flush Bezel Inside R=2.0 mm Carved Beam Scoop",
        "Verify 100% full 360-deg Ø36 mm blue lens visibility + flush R=0.6 mm bezel seat",
        V95_BLK / "v95_nose_lumen.png", pad_frac=0.04,
        footer_lines=[
            "+ Lumen sits at Z=-83.0 mm (only +4.6 mm below main R=103.5 mm hull -> 5.6 N drag @ 3.5 m/s!)",
            "+ Carved R=2.0 mm filleted beam scoop clears >+19 deg upward sightline past front dome bezel",
        ],
    )
    save_plate(im, "plate_07_lumen_bench_install.png")


def build_plate_08_hull_sequence() -> None:
    im, d, y0 = start_plate(
        1880, 1220, "STEP 18-21",
        "PROGRESSIVE EXTERIOR HULL CLAMSHELL INTEGRATION (0 TRAPPED FASTENERS, 100% EXTERNAL HEX)",
        "Follow exact order 18 -> 19 -> 20 -> 21 | NO Loctite on ASA plastic! Use Loctite 243 ONLY on Step 18 aluminum endcap M4 threads."
    )
    pw, ph, gap = 910, 545, 20
    stages = [
        ("18", "Bolt 4x QuadShroud Ring to SendCutSend EndCap_Anchor_Ring",
         "4x M4x8 SHCS + Loctite 243 (1.8 N·m) into tapped 5052 Anchor Ring (15/105/195/285°)",
         RAW_DIR / "raw_stage18_quadshroud.png",
         ["+ Dress 4x motor 3-phase leads cleanly in quadrant split chases -> BR-102993-007 M14s",
          "+ Confirm T1_UR & T2_UL (potted foam) are ON TOP (+Z) & pry-tab pockets align!"]),
        ("19", "Mate ForeBlend_Aft Upper + Lower & Route Chin Lumen Cable",
         "8x M4x16 radial (X=-189) + 4x M4x18 bottom-entry equator (X=-52, -32)",
         RAW_DIR / "raw_stage19_fore_aft.png",
         ["+ Lay cyan Lumen cable in bottom chase (Z=-61.5/-64.8) -> +Y aft bay (-259.5) -> M10 (+9.72,+37.03)!",
          "+ Slide Upper & Lower over QuadShroud mortises; tighten 1.2 N·m (NO Loctite)"]),
        ("20", "Slide ForeBlend_Nose Upper + Lower & Pop-On Nose_Bezel_Fairing",
         "Key onto 4x integral Ø7.5 alignment pins + 4x M4x18 bottom-entry equator (X=+10, +112)",
         RAW_DIR / "raw_stage20_fore_nose.png",
         ["+ Route Lumen cable cleanly into open U-channel before closing equator clamshell",
          "+ Slip Nose_Bezel_Fairing coaxially over front dome flange (C-infinity zero step!)"]),
        ("21", "Bolt Tailboom_Mid Upper + Lower & Tailboom_Aft + Fathom Slim Strain Relief",
         "8x M4x22 (QuadShroud->TailMid) + 2x M4x18 equator (-435) + 4x M4x14 radial (-476)",
         RAW_DIR / "raw_stage21_complete.png",
         ["+ Feed Ø4.0mm Fathom Slim 1-pair tether from M10 (0,+20.18) down Ø11/Ø18 sleeve out X=-695",
          "! CRITICAL: Tie 4mm Kellums grip / Dyneema whip in X=-687.5 groove (0 N load on M10 penetrator!)"]),
    ]
    for i, (num, t1, t2, img, flines) in enumerate(stages):
        col, row = i % 2, i // 2
        x = 20 + col * (pw + gap)
        y = y0 + row * (ph + gap)
        draw_panel_box(im, d, x, y, pw, ph, num, t1, t2, img, pad_frac=0.05, footer_lines=flines)
    save_plate(im, "plate_08_hull_clamshell_sequence.png")


def build_plate_09_ballast_and_swap() -> None:
    im, d, y0 = start_plate(
        1880, 820, "STEP 22-24",
        "FLUSH BELLY BALLAST TRIM, 3-SEC MAGNETIC HARD-RESET & 60-SEC BATTERY SWAP",
        "Zero external keel | Touch pocket N52 magnet to front dome rim 3 s to cold-reboot Pi 5 + FC + Fathom-X (0 seal break!) | Tool-free dome battery swap."
    )
    draw_panel_box(
        im, d, 20, y0, 910, 710, "22",
        "Flush Belly-Tucked Ballast Bays (3x M4x14 Low-Head BH into Brass Inserts)",
        "Bay 1: Tail_Mid (-315) · Bay 2: Fore_Aft (-140) · Bay 3: Fore_Aft (-76) — 0.3 N total drag!",
        V95_BLK / "v95_belly_closeup.png", pad_frac=0.04,
        footer_lines=[
            "+ SALTWATER (1025 kg/m³): 2x BR-101039 SS (Bay 2 & 3) + 1x Orange Spacer (Bay 1) -> +444g, BG_z=12.1mm!",
            "+ FRESHWATER (1000 kg/m³): Pull Bay 2 SS -> 1x SS (Bay 3) + 2x Spacers (10 sec!) -> +248g, BG_z=11.1mm!",
        ],
    )
    draw_panel_box(
        im, d, 950, y0, 910, 710, "23-24",
        "Complete Y=0 Cutaway, 3-Sec Starboard Magnetic Reset & 0-Screw Unplug",
        "RESET: Magnet @ 2:30 dome wall 3s | UNPLUG/FC: Pop Dome (0 screws!) | SWAP: 2x DIN 464 Knobs!",
        RAW_DIR / "raw_v95_cutaway_y0_final.png", pad_frac=0.04,
        footer_lines=[
            "+ 12-o'clock tunnel stays wide open for FC USB-C/SD; camera stays bolted during pack swap!",
            "! ALWAYS pull a quick 5-min -10 inHg vacuum check after closing the front dome before every dive!",
        ],
    )
    save_plate(im, "plate_09_belly_ballast_and_swap.png")


def main() -> None:
    render_raw_v95_cad_shots()
    print("=== Composing all 10 IKEA-level visual plates ===")
    build_plate_00_parts_inventory()
    build_plate_01_endcap_machining()
    build_plate_02_heatset_inserts()
    build_plate_03_internal_sled()
    build_plate_04_endcap_coldpod()
    build_plate_05_propulsion_quadrant()
    build_plate_06_pour_foam_bays()
    build_plate_07_lumen_bench_install()
    build_plate_08_hull_sequence()
    build_plate_09_ballast_and_swap()
    print(f"ALL 10 IKEA MANUAL PLATES SAVED -> {OUT_DIR} & {ART_DIR}")


if __name__ == "__main__":
    main()
