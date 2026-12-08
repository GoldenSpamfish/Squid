"""Render Native Vulkan GPU Animated Step-by-Step Assembly GIF & 6-Panel Storyboard for Project Squid V8.

- Renders EVERY frame directly from live-linked `cad/asm_squid_rov.sc` via `SC.snapshot_cad`
  using in-memory `browser.visibility` + `solid.move` transforms (NEVER mutates `asm_squid_rov.sc`!).
- Demonstrates the real 6-DOF grounded mechanical build order of all 279 bodies:
    Step 1: 4" WTE Pressure Hull, Tandem 12S LiPos, 2-Piece Internal Sled, 2x EndCap Anchor Screws & 20x Board/Splice Screws
    Step 2: 4x Monolithic QuadShroud Quadrants (Integral 3-Vane Stator Hub + R=3mm Fillets) & 4x Aluminum EndCap Hull-Anchor Bolts
    Step 3: 4x True Outrunner F5085 Motors (Stationary Base Bolted Forward), 16x Outrunner Base Bolts, 24x Shielded Wires & Prop Zones
    Step 4: 4x Sleek ForeBlend Collars, 4x Stationary Motor Nose Cones & 32x External Seam/Bulkhead/NoseCone M4 Bolts
    Step 5: Dorsal Spine Aft (4x Vertical M4), Dorsal Light Cowl, 4-Bolt Side Wrap-Strap, Lumen R2 & Isolated Cable Tunnel
    Step 6: Bump-Free Circular-Converging Tailboom, Spherical Torpedo Dome, 4-Bolt Tether Rail, External Tail Seam Bolts & Tether
    Step 7: Complete 360-deg Assembled Turntable Showcase (279 Bodies, 106 Screws, 90 Inserts, 0 Interferences, Retention PASS!)
"""

from __future__ import annotations

import math
import shutil
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont
from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
ASM = ROOT / "cad" / "asm_squid_rov.sc"
OUT_DIR = ROOT / "renders" / "v8_final_ultra"
FRAMES_DIR = OUT_DIR / "_assembly_frames"
ART_DIR = Path(
    r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v8_final"
)

W, H = 1024, 640


def _quad_all(base_names: Sequence[str], prefix: str) -> List[str]:
    """Expand canonical base body names to all 4 C4 occurrence names in `asm_squid_rov.sc`."""
    out: List[str] = []
    for nm in base_names:
        out.append(nm)
        for k in (2, 3, 4):
            out.append(f"{nm} ({prefix}:{k})")
    return out


# Exact body groups matching `asm_squid_rov.sc` (279 bodies total!)
G_WTE_CORE = [
    "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome", "Ref_WTE_EndCap_Aft",
    "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
    "Ref_Pen_Lumen", "Ref_Pen_Tether", "Ref_Pen_Vent",
    "Ref_LiPo_6S_Fore", "Ref_LiPo_6S_Aft", "Ref_PiZero", "Ref_FC_LucidH7",
    "Ref_ESC_4in1", "Ref_Camera_USB",
]
G_SLED_AFT = [
    "Sled_Aft", "Insert_SledSplice_M3_1", "Insert_SledSplice_M3_2", "Insert_SledSplice_M3_3", "Insert_SledSplice_M3_4",
    "Insert_ESC_M3_1", "Insert_ESC_M3_2", "Insert_ESC_M3_3", "Insert_ESC_M3_4",
    "Insert_FC_M3_1", "Insert_FC_M3_2", "Insert_FC_M3_3", "Insert_FC_M3_4",
]
G_SLED_FORE = [
    "Sled_Fore",
    "Insert_PiZero_M25_1", "Insert_PiZero_M25_2", "Insert_PiZero_M25_3", "Insert_PiZero_M25_4",
    "Insert_Cam_M2_1", "Insert_Cam_M2_2", "Insert_Cam_M2_3", "Insert_Cam_M2_4",
    "Insert_ExpBay_M3_1", "Insert_ExpBay_M3_2", "Insert_ExpBay_M3_3", "Insert_ExpBay_M3_4",
    "Insert_ExpBay_M3_5", "Insert_ExpBay_M3_6", "Insert_ExpBay_M3_7", "Insert_ExpBay_M3_8",
]
G_SLED_SCR = [
    "Screw_SledAnchor_M3_1", "Screw_SledAnchor_M3_2",
    "Screw_SledSplice_M3_1", "Screw_SledSplice_M3_2", "Screw_SledSplice_M3_3", "Screw_SledSplice_M3_4",
    "Screw_ESC_M3_1", "Screw_ESC_M3_2", "Screw_ESC_M3_3", "Screw_ESC_M3_4",
    "Screw_FC_M3_1", "Screw_FC_M3_2", "Screw_FC_M3_3", "Screw_FC_M3_4",
    "Screw_PiZero_M25_1", "Screw_PiZero_M25_2", "Screw_PiZero_M25_3", "Screw_PiZero_M25_4",
    "Screw_Cam_M2_1", "Screw_Cam_M2_2", "Screw_Cam_M2_3", "Screw_Cam_M2_4",
]
G_12S_WIRES = ["Cable_12S_Series_Red", "Cable_12S_Pos_Red", "Cable_12S_Neg_Blk", "Wire_IntCam_USB"]

# Step 2: Monolithic QuadShroud + Integral 3-Vane Outrunner Hub + EndCap Hull-Anchor Bolts
G_QS_BASE = ["QuadShroud_Quadrant"]
G_QS_INS_BASE = [
    "Insert_ForeBlk_M4_1", "Insert_ForeBlk_M4_2",
    "Insert_NoseCone_M4_1", "Insert_NoseCone_M4_2", "Insert_NoseCone_M4_3", "Insert_NoseCone_M4_4",
]
G_HULL_ANCHOR_SCR_BASE = ["Screw_HullAnchor_M4"]

# Step 3: True Outrunner Motors (sliding in from aft, stationary wire-end base forward!) + 16x Base Bolts + 24x Phase Wires + Prop Zones
G_MOTOR_BASE = ["Ref_F5085_Motor"]
G_OUTRUNNER_SCR_BASE = ["Screw_OutrunnerBase_M4_1", "Screw_OutrunnerBase_M4_2", "Screw_OutrunnerBase_M4_3", "Screw_OutrunnerBase_M4_4"]
G_MCABLE_BASE = ["Cable_Motor_PhaseA", "Cable_Motor_PhaseB", "Cable_Motor_PhaseC"]
G_INT_MOTOR_WIRES = [
    f"Wire_IntMotor_{side}_{ph}"
    for side in ("UR", "UL", "LR", "LL")
    for ph in ("A", "B", "C")
]
G_PROP_BASE = ["Ref_PropExclusionZone"]

# Step 4: Sleek ForeBlend Collars (2x Smooth Lower + 2x Top-Seam Upper) + External ForeSeam Bolts + Bulkhead Bolts + Stationary Nose Cones
G_FOREBLEND_MOVE = ["ForeBlend_Upper_R", "ForeBlend_Upper_L", "ForeBlend_Lower"]
G_FOREBLEND_ALL = ["ForeBlend_Upper_R", "ForeBlend_Upper_L", "ForeBlend_Lower", "ForeBlend_Lower (Asm_FairLow_LL_180:2)"]
G_FOREBLEND_INS_BASE = ["Insert_ForeSeam_M4_1", "Insert_ForeSeam_M4_2"]
G_FOREBLK_SCR_BASE = ["Screw_ForeBlk_M4_1", "Screw_ForeBlk_M4_2"]
G_FORESEAM_SCR_BASE = ["Screw_ForeSeam_M4_1", "Screw_ForeSeam_M4_2"]
G_NOSECONE_BASE = ["Motor_NoseCone"]
G_NOSECONE_SCR_BASE = ["Screw_NoseCone_M4_1", "Screw_NoseCone_M4_2", "Screw_NoseCone_M4_3", "Screw_NoseCone_M4_4"]

# Step 5: Keyed Dorsal Spine (4x Vertical M4), Unbroken Light Cowl (2x Vertical M4 + 4-Bolt Side Wrap-Strap) & Lumen R2
G_DORSAL_SPINE = [
    "Dorsal_Spine_Aft",
    "Insert_DorsalMount_M4_1", "Insert_DorsalMount_M4_2", "Insert_DorsalMount_M4_3", "Insert_DorsalMount_M4_4",
]
G_DORSAL_COWL = [
    "Dorsal_Light_Cowl", "Ref_Lumen_R2", "Ref_Lumen_R2_Lens",
    "Insert_DorsalMount_M4_5", "Insert_DorsalMount_M4_6",
    "Insert_CowlClamp_M4_1", "Insert_CowlClamp_M4_2", "Insert_CowlClamp_M4_3", "Insert_CowlClamp_M4_4",
    "Cable_Lumen_R2", "Wire_IntLumen_Pwr", "Wire_IntLumen_PWM",
]
G_COWL_CLAMP = ["Cowl_TubeClamp_Lower"]
G_DORSAL_SCR = [
    "Screw_DorsalMount_M4_1", "Screw_DorsalMount_M4_2", "Screw_DorsalMount_M4_3", "Screw_DorsalMount_M4_4",
    "Screw_DorsalMount_M4_5", "Screw_DorsalMount_M4_6",
    "Screw_CowlClamp_M4_1", "Screw_CowlClamp_M4_2", "Screw_CowlClamp_M4_3", "Screw_CowlClamp_M4_4",
    "Screw_Lumen_M3_1", "Screw_Lumen_M3_2",
]

# Step 6: Bump-Free Circular-Converging Tailboom (2x Smooth Lower + 2x Top-Seam Upper), Spherical Torpedo Dome, 4x Radial Bolts & Tether Rail
G_TMID_MOVE = ["Tailboom_Mid_Upper_R", "Tailboom_Mid_Upper_L", "Tailboom_Mid_Lower"]
G_TMID_ALL = ["Tailboom_Mid_Upper_R", "Tailboom_Mid_Upper_L", "Tailboom_Mid_Lower", "Tailboom_Mid_Lower (Asm_FairLow_LL_180:2)"]
G_TMID_INS_BASE = ["Insert_AftBlk_M4_1", "Insert_AftBlk_M4_2", "Insert_TailSeam_M4", "Insert_TailTip_M4"]
G_AFTBLK_SCR_BASE = ["Screw_AftBlk_M4_1", "Screw_AftBlk_M4_2"]
G_TAILSEAM_SCR_BASE = ["Screw_TailSeam_M4"]
G_TAFT = ["Tailboom_Aft"]
G_TAFT_SCR_BASE = ["Screw_TailTip_M4"]
G_TRAIL = [
    "Tether_TailRail",
    "Insert_TetherRail_M4_1", "Insert_TetherRail_M4_2", "Insert_TetherRail_M4_3", "Insert_TetherRail_M4_4",
    "Screw_TetherRail_M4_1", "Screw_TetherRail_M4_2", "Screw_TetherRail_M4_3", "Screw_TetherRail_M4_4",
]
G_TETHER = ["Cable_Fathom_Tether", "Wire_IntTether_Yel"]

ALL_BODIES: List[str] = (
    G_WTE_CORE + G_SLED_AFT + G_SLED_FORE + G_SLED_SCR + G_12S_WIRES
    + _quad_all(G_QS_BASE, "Asm_Quad_UR_000")
    + _quad_all(G_QS_INS_BASE + G_HULL_ANCHOR_SCR_BASE, "Asm_QuadHW_UR_000")
    + _quad_all(G_MOTOR_BASE + G_PROP_BASE, "Asm_Quad_UR_000")
    + _quad_all(G_OUTRUNNER_SCR_BASE + G_MCABLE_BASE, "Asm_QuadHW_UR_000")
    + G_INT_MOTOR_WIRES
    + G_FOREBLEND_ALL
    + _quad_all(G_NOSECONE_BASE, "Asm_Quad_UR_000")
    + _quad_all(G_FOREBLEND_INS_BASE + G_FOREBLK_SCR_BASE + G_FORESEAM_SCR_BASE + G_NOSECONE_SCR_BASE, "Asm_QuadHW_UR_000")
    + G_DORSAL_SPINE + G_DORSAL_COWL + G_COWL_CLAMP + G_DORSAL_SCR
    + G_TMID_ALL
    + _quad_all(G_TMID_INS_BASE + G_AFTBLK_SCR_BASE + G_TAILSEAM_SCR_BASE + G_TAFT_SCR_BASE, "Asm_QuadHW_UR_000")
    + G_TAFT + G_TRAIL + G_TETHER
)


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


FONT_TITLE = _load_font(17, bold=True)
FONT_STEP = _load_font(16, bold=True)
FONT_SUB = _load_font(13, bold=False)


def decorate_frame(img_path: Path, step_label: str, subtitle: str, progress: float) -> Image.Image:
    """Add a sleek top caption bar & progress indicator to a native Vulkan CAD frame."""
    im = Image.open(img_path).convert("RGBA")
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bar_h = 54
    draw.rectangle([(0, 0), (im.width, bar_h)], fill=(18, 24, 34, 232))
    draw.rectangle([(0, bar_h - 3), (im.width, bar_h)], fill=(45, 58, 76, 255))
    prog_w = int(im.width * max(0.0, min(1.0, progress)))
    draw.rectangle([(0, bar_h - 3), (prog_w, bar_h)], fill=(56, 189, 248, 255))

    draw.text((18, 8), "PROJECT SQUID V8", fill=(56, 189, 248, 255), font=FONT_TITLE)
    draw.text((18, 29), f"{step_label}  —  {subtitle}", fill=(241, 245, 249, 255), font=FONT_STEP)

    right_txt = "279 Bodies  •  106 Screws  •  90 Inserts  •  0 Interferences  •  6-DOF PASS"
    bbox = draw.textbbox((0, 0), right_txt, font=FONT_SUB)
    tw = bbox[2] - bbox[0]
    draw.text((im.width - tw - 18, 17), right_txt, fill=(148, 163, 184, 255), font=FONT_SUB)

    comp = Image.alpha_composite(im, overlay).convert("RGB")
    return comp


def build_frame_spec() -> List[Dict]:
    """Construct the exact 56-frame step-by-step assembly sequence + 360-deg turntable orbit."""
    frames: List[Dict] = []

    def add_frame(
        visible: Sequence[str],
        moves: Sequence[Tuple[Sequence[str], Sequence[float]]],
        cam: Dict,
        step_label: str,
        subtitle: str,
        duration_ms: int = 120,
        story_key: str | None = None,
    ) -> None:
        vis_set = set(visible)
        hidden = [b for b in ALL_BODIES if b not in vis_set]
        cmds: List[SC.Cmd] = []
        if hidden:
            cmds.append(SC.cmd("browser.visibility", items=hidden, visible=False))
        for m_bodies, vec in moves:
            if abs(vec[0]) > 0.1 or abs(vec[1]) > 0.1 or abs(vec[2]) > 0.1:
                cmds.append(SC.cmd("solid.move", bodies=list(m_bodies), translate=[round(v, 2) for v in vec]))
        frames.append({
            "cmds": cmds,
            "cam": cam,
            "step_label": step_label,
            "subtitle": subtitle,
            "duration_ms": duration_ms,
            "story_key": story_key,
        })

    # Cumulative visible lists
    v1 = list(G_WTE_CORE + G_SLED_AFT + G_SLED_FORE + G_SLED_SCR + G_12S_WIRES)
    v2 = v1 + _quad_all(G_QS_BASE, "Asm_Quad_UR_000") + _quad_all(G_QS_INS_BASE + G_HULL_ANCHOR_SCR_BASE, "Asm_QuadHW_UR_000")
    v3 = (
        v2
        + _quad_all(G_MOTOR_BASE + G_PROP_BASE, "Asm_Quad_UR_000")
        + _quad_all(G_OUTRUNNER_SCR_BASE + G_MCABLE_BASE, "Asm_QuadHW_UR_000")
        + G_INT_MOTOR_WIRES
    )
    v4 = (
        v3
        + G_FOREBLEND_ALL
        + _quad_all(G_NOSECONE_BASE, "Asm_Quad_UR_000")
        + _quad_all(G_FOREBLEND_INS_BASE + G_FOREBLK_SCR_BASE + G_FORESEAM_SCR_BASE + G_NOSECONE_SCR_BASE, "Asm_QuadHW_UR_000")
    )
    v5 = v4 + G_DORSAL_SPINE + G_DORSAL_COWL + G_COWL_CLAMP + G_DORSAL_SCR
    v6 = (
        v5
        + G_TMID_ALL
        + _quad_all(G_TMID_INS_BASE + G_AFTBLK_SCR_BASE + G_TAILSEAM_SCR_BASE + G_TAFT_SCR_BASE, "Asm_QuadHW_UR_000")
        + G_TAFT + G_TRAIL + G_TETHER
    )

    # --- STEP 1: Core 4" WTE, Tandem 12S LiPos, 2-Piece Internal Sled & 22x Screws (6 frames) ---
    for i, t in enumerate([0.0, 0.25, 0.55, 0.82, 1.0, 1.0]):
        e = ease_out(t)
        d_sled = (1.0 - e) * 140.0
        d_scr = (1.0 - ease_out(max(0.0, (t - 0.35) / 0.65))) * 85.0
        d_wire = (1.0 - ease_out(max(0.0, (t - 0.45) / 0.55))) * 55.0
        moves = [
            (G_SLED_FORE, [+d_sled, 0.0, 0.0]),
            (G_SLED_AFT,  [-d_sled, 0.0, 0.0]),
            (G_SLED_SCR,  [+d_sled + d_scr, 0.0, 0.0]),
            (G_12S_WIRES, [0.0, 0.0, +d_wire]),
        ]
        add_frame(
            v1, moves,
            {"target": [-35, 0, 6], "yaw": lerp(-0.62, -0.70, i / 5.0), "pitch": 0.28, "distance": 1160},
            "STEP 1 / 6", "4\" WTE Hull, EndCap-Anchored Avionics Sled & 22x Screws",
            duration_ms=260 if i == 5 else 125,
            story_key="step1" if i == 1 else None,
        )

    # --- STEP 2: 4x Monolithic QuadShroud Quadrants (Integral 3-Vane Stator Hubs) + 4x EndCap Hull Anchors (7 frames) ---
    for i, t in enumerate([0.0, 0.20, 0.45, 0.72, 0.90, 1.0, 1.0]):
        e_qs = ease_out(min(1.0, t / 0.72))
        e_sc = ease_out(max(0.0, (t - 0.35) / 0.65))
        d_rad = (1.0 - e_qs) * 135.0
        d_sc = (1.0 - e_sc) * 90.0
        moves = [
            (G_QS_BASE,              [0.0, d_rad, d_rad]),
            (G_QS_INS_BASE,          [0.0, d_rad, d_rad]),
            (G_HULL_ANCHOR_SCR_BASE, [-d_sc, d_rad, d_rad]),
        ]
        add_frame(
            v2, moves,
            {"target": [-140, 0, 8], "yaw": lerp(-0.70, -0.52, i / 6.0), "pitch": 0.30, "distance": 1240},
            "STEP 2 / 6", "4x Monolithic Shrouds (Integral 3-Vane Stators) & EndCap Anchors",
            duration_ms=260 if i == 6 else 120,
            story_key="step2" if i == 1 else None,
        )

    # --- STEP 3: True Outrunner F5085 Motors (Stationary Wire-End Base Forward!), 16x Base Bolts, 24x Phase Wires & Prop Zones (8 frames) ---
    for i, t in enumerate([0.0, 0.16, 0.34, 0.54, 0.74, 0.90, 1.0, 1.0]):
        e_mot = ease_out(min(1.0, t / 0.62))
        e_scr = ease_out(max(0.0, (t - 0.28) / 0.62))
        e_cab = ease_out(max(0.0, (t - 0.35) / 0.65))
        e_prp = ease_out(max(0.0, (t - 0.48) / 0.52))
        moves = [
            (G_MOTOR_BASE,         [-(1.0 - e_mot) * 210.0, 0.0, 0.0]),
            (G_OUTRUNNER_SCR_BASE, [+(1.0 - e_scr) * 145.0, 0.0, 0.0]),
            (G_MCABLE_BASE,        [0.0, +(1.0 - e_cab) * 85.0, +(1.0 - e_cab) * 85.0]),
            (G_INT_MOTOR_WIRES,    [0.0, 0.0, +(1.0 - e_cab) * 35.0]),
            (G_PROP_BASE,          [-(1.0 - e_prp) * 195.0, 0.0, 0.0]),
        ]
        add_frame(
            v3, moves,
            {"target": [-175, 0, 10], "yaw": lerp(-0.42, +0.62, i / 7.0), "pitch": 0.28, "distance": 1250},
            "STEP 3 / 6", "True Outrunner Motors (Base-Mounted), 16x M4 & 24x Shielded Wires",
            duration_ms=280 if i == 7 else 120,
            story_key="step3" if i == 2 else None,
        )

    # --- STEP 4: 4x Sleek ForeBlend Collars, Stationary Motor Nose Cones & 32x External/Bulkhead/Cone M4 Bolts (7 frames) ---
    for i, t in enumerate([0.0, 0.20, 0.44, 0.68, 0.88, 1.0, 1.0]):
        e_fb = ease_out(min(1.0, t / 0.68))
        e_nc = ease_out(max(0.0, (t - 0.30) / 0.70))
        e_sc = ease_out(max(0.0, (t - 0.42) / 0.58))
        moves = [
            (G_FOREBLEND_MOVE,     [+(1.0 - e_fb) * 220.0, 0.0, 0.0]),
            (G_FOREBLEND_INS_BASE, [+(1.0 - e_fb) * 220.0, 0.0, 0.0]),
            (G_FOREBLK_SCR_BASE,   [+(1.0 - e_fb) * 220.0 + (1.0 - e_sc) * 85.0, 0.0, 0.0]),
            (G_FORESEAM_SCR_BASE,  [+(1.0 - e_fb) * 220.0, 0.0, +(1.0 - e_sc) * 80.0]),
            (G_NOSECONE_BASE,      [+(1.0 - e_nc) * 265.0, 0.0, 0.0]),
            (G_NOSECONE_SCR_BASE,  [+(1.0 - e_nc) * 265.0 + (1.0 - e_sc) * 70.0, 0.0, 0.0]),
        ]
        add_frame(
            v4, moves,
            {"target": [-145, 0, 10], "yaw": lerp(+0.38, -0.74, i / 6.0), "pitch": 0.28, "distance": 1280},
            "STEP 4 / 6", "4x Sleek ForeBlend Collars, Stationary Cones & 32x M4 Bolts",
            duration_ms=260 if i == 6 else 120,
            story_key="step4" if i == 2 else None,
        )

    # --- STEP 5: Bolted Dorsal Spine, Light Cowl, 4-Bolt Contour Wrap-Strap, Lumen R2 & Isolated Cable (7 frames) ---
    for i, t in enumerate([0.0, 0.22, 0.48, 0.74, 0.90, 1.0, 1.0]):
        e_sp = ease_out(min(1.0, t / 0.72))
        e_cw = ease_out(max(0.0, (t - 0.16) / 0.74))
        e_cl = ease_out(max(0.0, (t - 0.24) / 0.70))
        e_sc = ease_out(max(0.0, (t - 0.42) / 0.58))
        moves = [
            (G_DORSAL_SPINE, [0.0, 0.0, +(1.0 - e_sp) * 145.0]),
            (G_DORSAL_COWL,  [+(1.0 - e_cw) * 65.0, 0.0, +(1.0 - e_cw) * 165.0]),
            (G_COWL_CLAMP,   [0.0, 0.0, -(1.0 - e_cl) * 140.0]),
            (G_DORSAL_SCR,   [+(1.0 - e_sc) * 55.0, 0.0, +(1.0 - e_cw) * 165.0]),
        ]
        add_frame(
            v5, moves,
            {"target": [-140, 0, 26], "yaw": lerp(-0.74, -0.62, i / 6.0), "pitch": 0.30, "distance": 1240},
            "STEP 5 / 6", "Bolted Dorsal Spine, Light Cowl, 4-Bolt Wrap-Strap & Lumen R2",
            duration_ms=260 if i == 6 else 120,
            story_key="step5" if i == 1 else None,
        )

    # --- STEP 6: Bump-Free Torpedo Tailboom, 4-Bolt Tether Rail, External Seam Bolts & Fathom Tether (9 frames) ---
    for i, t in enumerate([0.0, 0.14, 0.30, 0.48, 0.66, 0.82, 0.94, 1.0, 1.0]):
        e_tm = ease_out(min(1.0, t / 0.52))
        e_ta = ease_out(max(0.0, (t - 0.22) / 0.58))
        e_tr = ease_out(max(0.0, (t - 0.45) / 0.45))
        e_te = ease_out(max(0.0, (t - 0.55) / 0.45))
        moves = [
            (G_TMID_MOVE,         [-(1.0 - e_tm) * 215.0, 0.0, 0.0]),
            (G_TMID_INS_BASE,     [-(1.0 - e_tm) * 215.0, 0.0, 0.0]),
            (G_AFTBLK_SCR_BASE,   [+(1.0 - e_tm) * 90.0, 0.0, 0.0]),
            (G_TAILSEAM_SCR_BASE, [-(1.0 - e_tm) * 215.0, 0.0, +(1.0 - e_ta) * 75.0]),
            (G_TAFT,              [-(1.0 - e_ta) * 290.0, 0.0, 0.0]),
            (G_TAFT_SCR_BASE,     [-(1.0 - e_ta) * 290.0, +(1.0 - e_ta) * 75.0, +(1.0 - e_ta) * 75.0]),
            (G_TRAIL,             [0.0, 0.0, +(1.0 - e_tr) * 140.0]),
            (G_TETHER,            [-(1.0 - e_te) * 210.0, 0.0, +(1.0 - e_te) * 75.0]),
        ]
        add_frame(
            v6, moves,
            {"target": [-240, 0, 16], "yaw": lerp(-0.55, +0.78, i / 8.0), "pitch": 0.28, "distance": 1300},
            "STEP 6 / 6", "Torpedo-Dome Tailboom, 4-Bolt Tether Rail, 20x M4 & Tether",
            duration_ms=340 if i == 8 else 120,
            story_key="step6" if i == 2 else None,
        )

    # --- STEP 7: Smooth Full 360-deg Turntable Showcase of Assembled Project Squid V8 (12 frames) ---
    n_orb = 12
    for i in range(n_orb):
        frac = i / float(n_orb - 1)
        yaw = lerp(0.78, 0.78 + (2.0 * math.pi - 1.56), frac)
        add_frame(
            v6, [],
            {"target": [-215, 0, 12], "yaw": yaw, "pitch": 0.28, "distance": 1200},
            "COMPLETE", "Assembled Project Squid V8 — 100% 6-DOF Bolted Monolithic Outrunner ROV",
            duration_ms=1600 if i == n_orb - 1 else 135,
        )

    return frames


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    # Verify 100% exact 1-to-1 match with live asm_squid_rov.sc bodies!
    ev = SC.eval_design(ASM)
    asm_names = {b["name"] for b in ev["bodies"]}
    our_names = set(ALL_BODIES)
    missing = sorted(asm_names - our_names)
    extra = sorted(our_names - asm_names)
    if missing or extra:
        raise RuntimeError(f"Body mismatch! missing={missing[:10]}, extra={extra[:10]}")
    print(f"Verified exact 1-to-1 match for all {len(asm_names)} assembly bodies!")

    specs = build_frame_spec()
    n = len(specs)
    print(f"Rendering {n} native Vulkan GPU assembly frames ({W}x{H}, quality='fine')...")

    pil_frames: List[Image.Image] = []
    durations: List[int] = []
    story_imgs: Dict[str, Image.Image] = {}

    for idx, sp in enumerate(specs):
        raw_png = FRAMES_DIR / f"frame_{idx:03d}.png"
        SC.snapshot_cad(
            ASM, raw_png, commands=sp["cmds"],
            camera=sp["cam"], width=W, height=H,
            quality="fine", no_grid=True, no_axes=True,
        )
        prog = (idx + 1) / float(n)
        dec = decorate_frame(raw_png, sp["step_label"], sp["subtitle"], prog)
        pil_frames.append(dec)
        durations.append(sp["duration_ms"])
        if sp["story_key"]:
            story_imgs[sp["story_key"]] = dec.copy()
        if (idx + 1) % 8 == 0 or idx == n - 1:
            print(f"  Rendered {idx + 1:2d}/{n} frames ({time.time() - t0:.1f}s elapsed)")

    gif_out = OUT_DIR / "squid_v8_assembly.gif"
    print(f"Encoding animated GIF -> {gif_out}...")
    pal_frames = [f.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG) for f in pil_frames]
    pal_frames[0].save(
        gif_out,
        save_all=True,
        append_images=pal_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    shutil.copy2(gif_out, ART_DIR / gif_out.name)
    print(f"  GIF saved: {gif_out.stat().st_size / (1024*1024):.2f} MB ({n} frames)")

    story_keys = ["step1", "step2", "step3", "step4", "step5", "step6"]
    pw, ph = 640, 400
    pad = 12
    board = Image.new("RGB", (3 * pw + 4 * pad, 2 * ph + 3 * pad), (15, 20, 28))
    for k_idx, sk in enumerate(story_keys):
        r, c = divmod(k_idx, 3)
        tile = story_imgs[sk].resize((pw, ph), Image.Resampling.LANCZOS)
        board.paste(tile, (pad + c * (pw + pad), pad + r * (ph + pad)))
    sb_out = OUT_DIR / "squid_v8_assembly_storyboard.png"
    board.save(sb_out, optimize=True)
    shutil.copy2(sb_out, ART_DIR / sb_out.name)
    print(f"  Storyboard saved: {sb_out} ({sb_out.stat().st_size / 1024:.0f} KB)")

    shutil.rmtree(FRAMES_DIR, ignore_errors=True)
    print(f"Done in {time.time() - t0:.1f}s! Staged -> {ART_DIR}")


if __name__ == "__main__":
    main()
