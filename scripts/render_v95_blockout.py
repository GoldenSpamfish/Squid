"""Render crisp Vulkan GPU visual blockout views of Squid V9.5 Rev4 (Zero External Keel, Belly-Tucked Ballast, Filleted NACA Scoops, Full-Circle Chin Lumen)."""

from __future__ import annotations

import shutil
from pathlib import Path

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
ASM_SC = ROOT / "cad" / "asm_squid_rov.sc"
OUT_DIR = ROOT / "renders" / "v95_blockout"
ART_DIR = Path(r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v95_blockout")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("v95_hero_front.png",    {"target": [-170, 0,   6], "yaw": -0.78, "pitch":  0.22, "distance": 1200}, None),
        ("v95_hero_rear.png",     {"target": [-225, 0,   6], "yaw": +0.78, "pitch":  0.22, "distance": 1200}, None),
        ("v95_side.png",          {"target": [-195, 0,   4], "yaw":  0.00, "pitch":  0.00, "distance": 1240}, None),
        ("v95_nose_lumen.png",    {"target": [ +95, 0, -25], "yaw": -0.92, "pitch": -0.28, "distance":  470}, None),
        ("v95_belly_closeup.png", {"target": [-125, 0, -55], "yaw": -0.75, "pitch": -0.62, "distance":  680}, None),
        ("v95_cutaway_y0.png",    {"target": [-195, 0,   6], "yaw":  0.00, "pitch":  0.03, "distance": 1240}, "y=0,flip"),
    ]
    for fname, cam, sec in views:
        dst = OUT_DIR / fname
        print(f"Rendering {fname}...")
        SC.snapshot_cad(ASM_SC, dst, camera=cam, section=sec, width=1500, height=960, quality="fine", no_grid=True, no_axes=True)
        shutil.copy2(dst, ART_DIR / fname)
    print(f"Saved {len(views)} V9.5 Rev4 blockout renders -> {OUT_DIR} & {ART_DIR}")


if __name__ == "__main__":
    main()
