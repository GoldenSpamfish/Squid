"""Build high-res WebGL2 binary CAD meshes (`squid_v88_cad.bin` & `squid_prop_cad.bin`) from latest Squid CAD.

1. Refreshes STL exports for ONLY the active exterior bodies declared in `system.yaml`
   (`fluids.cfd.body_groups` + UR propeller hub/blades) whenever `cad/asm_squid_rov.sc` is newer.
2. Delegates directly to Blender 4.4 headless QEM decimation (`sim/build_cad_mesh_blender.py`)
   for glass-smooth crease-aware meshes (never coarse voxel clustering!).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import List

import yaml

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
OUT_BIN = SIM_DIR / "squid_v88_cad.bin"
BLENDER_SCRIPT = SIM_DIR / "build_cad_mesh_blender.py"

BLENDER_CANDIDATES = [
    Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"),
]

PROP_BODIES = [
    "Ref_Propeller_Hub",
    "Ref_Propeller_Blade_1",
    "Ref_Propeller_Blade_2",
    "Ref_Propeller_Blade_3",
]


def _find_blender() -> Path:
    for p in BLENDER_CANDIDATES:
        if p.exists():
            return p
    which = shutil.which("blender")
    if which:
        return Path(which)
    raise FileNotFoundError("Blender executable not found. Install Blender 4.4 or pass it on PATH.")


def _refresh_active_stls() -> None:
    cfg = yaml.safe_load((PROJECT_ROOT / "system.yaml").read_text(encoding="utf-8"))
    bg = cfg.get("fluids", {}).get("cfd", {}).get("body_groups", {})
    body_names: List[str] = [b for blist in bg.values() for b in blist]
    all_needed = list(dict.fromkeys(body_names + PROP_BODIES))
    sc_path = (PROJECT_ROOT / cfg.get("mechanical", {}).get("assembly_sc", "cad/asm_squid_rov.sc")).resolve()
    cache_root = PROJECT_ROOT / "reports" / "env_dossier" / ".stl_cache"

    if sc_path.exists() and all_needed:
        try:
            from antigravity_cad.fea_check import _safe_filename, load_sc_meshes

            load_sc_meshes(sc_path, all_needed, stl_cache_dir=cache_root, quality="standard")
            key = hashlib.md5(f"{sc_path}|standard".encode("utf-8")).hexdigest()[:10]
            work_dir = cache_root / f"{sc_path.stem}_{key}"
            expected = {_safe_filename(b) for b in all_needed}
            for p in work_dir.glob("*.stl"):
                if p.stem not in expected:
                    p.unlink()
        except Exception as exc:
            print(f"[CAD Packer] Skipping live SolidCraft refresh (using existing cache): {exc}")


def build_cad_binary() -> Path:
    _refresh_active_stls()
    blender = _find_blender()
    cmd = [str(blender), "--background", "--python", str(BLENDER_SCRIPT)]
    print(f"[CAD Packer] Running Blender QEM packer: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if res.returncode != 0:
        raise RuntimeError(f"Blender QEM packer exited with code {res.returncode}")
    return OUT_BIN


if __name__ == "__main__":
    build_cad_binary()
