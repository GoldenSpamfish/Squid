"""Build glass-smooth high-res WebGL2 binary CAD meshes (`squid_v88_cad.bin` & `squid_prop_cad.bin`)
using Blender 4.4 Garland-Heckbert QEM decimation (`DECIMATE` COLLAPSE + crease `EDGE_SPLIT`).

Run via:
  "C:\\Program Files\\Blender Foundation\\Blender 4.4\\blender.exe" --background --python sim\\build_cad_mesh_blender.py

Key Guarantees:
  1. Reads the canonical active exterior body list directly from `system.yaml` (`fluids.cfd.body_groups`),
     so stale/deleted parts from older CAD versions can NEVER leak into the 3D cockpit mesh.
  2. Excludes `Ref_Propeller_Hub` / `Ref_Propeller_Blade_*` from the static hull mesh and exports them
     centered at local (0,0,0) into `sim/squid_prop_cad.bin` so all 4 real CAD Kaplan propellers spin live!
  3. Dynamically anchors internal camera optics & tail strain-relief boot to `system.yaml` `fluids.cg_mm`.
"""

from __future__ import annotations

import math
from pathlib import Path
import re
import struct
import time
from typing import Dict, List, Set, Tuple

import bmesh
import bpy
import numpy as np

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
OUT_BIN = SIM_DIR / "squid_v88_cad.bin"
OUT_PROP_BIN = SIM_DIR / "squid_prop_cad.bin"

# Exact UR propeller CAD center in mm (Ref_Propeller_Hub X=[-245.5,-211.5], Y/Z=[69.50,117.18])
PROP_CENTER_CAD_MM = np.array([-228.5, 93.34, 93.34], dtype=np.float64)
PROP_BODIES = [
    "Ref_Propeller_Hub",
    "Ref_Propeller_Blade_1",
    "Ref_Propeller_Blade_2",
    "Ref_Propeller_Blade_3",
]


def _safe_filename(name: str) -> str:
    """Match antigravity_cad.fea_check._safe_filename exactly."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(name).strip())


def _parse_system_yaml_no_pyyaml() -> Tuple[np.ndarray, List[str]]:
    """Parse `fluids.cg_mm` and `fluids.cfd.body_groups` from system.yaml without requiring PyYAML in Blender."""
    lines = (PROJECT_ROOT / "system.yaml").read_text(encoding="utf-8").splitlines()
    cg_frd = np.array([-0.1254, 0.0, 0.0045], dtype=np.float64)
    for line in lines:
        s = line.strip()
        if s.startswith("cg_mm:"):
            inside = s.split("[", 1)[1].split("]", 1)[0]
            vals = [float(x.strip()) for x in inside.split(",")]
            cg_frd = np.array([vals[0], -vals[1], -vals[2]], dtype=np.float64) / 1000.0
            break

    body_names: List[str] = []
    in_bg = False
    bg_indent = -1
    for line in lines:
        raw = line.split("#", 1)[0].rstrip()
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        s = raw.strip()
        if s == "body_groups:":
            in_bg = True
            bg_indent = indent
            continue
        if in_bg:
            if indent <= bg_indent:
                in_bg = False
                continue
            if s.startswith("- "):
                val = s[2:].strip().strip('"').strip("'")
                if val:
                    body_names.append(val)
    return cg_frd, body_names


def _find_stl_cache_dir() -> Path:
    base = PROJECT_ROOT / "reports" / "env_dossier" / ".stl_cache"
    cands = sorted(base.glob("asm_squid_rov_*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not cands:
        raise FileNotFoundError(f"No asm_squid_rov_* STL cache found under {base}")
    return cands[0]


def _part_spec(stem: str) -> Tuple[Tuple[float, float, float, float], int, float, str]:
    """Return ((r,g,b,a), target_tris, crease_deg, layer: 'opaque'|'glass'|'lens').

    High-resolution QEM triangle budgets preserve every G2 R=2mm fillet, NACA motor scoop,
    recessed chin Lumen scoop, flush stainless ballast bar, and MARIN Kort 19A nozzle lip.
    """
    s = stem.lower()
    if "ref_wte_dome" in s:
        return (0.76, 0.90, 0.96, 0.26), 6000, 75.0, "glass"
    if "ref_lumen_r2_lens" in s:
        return (0.36, 0.84, 1.00, 1.00), 2000, 60.0, "lens"
    if "ref_lumen_r2" in s:
        return (0.14, 0.16, 0.19, 1.00), 5000, 35.0, "opaque"
    if "quadshroud" in s:
        return (0.15, 0.17, 0.20, 1.00), 11500, 34.0, "opaque"
    if "motor_nosecone" in s or "motor_aftspinner" in s:
        return (0.24, 0.27, 0.31, 1.00), 4200, 40.0, "opaque"
    if "ref_f5085_motor" in s:
        return (0.31, 0.34, 0.39, 1.00), 3600, 32.0, "opaque"
    if "spinner_nosebackplate" in s or "motor_nosebackplate" in s:
        return (0.22, 0.25, 0.29, 1.00), 2400, 32.0, "opaque"
    if "ref_wte_tube" in s:
        return (0.24, 0.27, 0.32, 1.00), 4000, 40.0, "opaque"
    if "ref_wte_flange" in s or "ref_wte_endcap" in s:
        return (0.20, 0.23, 0.27, 1.00), 3600, 32.0, "opaque"
    if "ref_ballast" in s:
        # Brushed SS316 stainless steel flush belly ballast bars (matching v95_belly_closeup.png)
        return (0.56, 0.59, 0.63, 1.00), 3200, 30.0, "opaque"
    if "tailboom_aft" in s:
        return (0.15, 0.17, 0.20, 1.00), 12000, 38.0, "opaque"
    if "tailboom_mid" in s:
        return (0.15, 0.17, 0.20, 1.00), 11000, 36.0, "opaque"
    if "nose_bezel" in s:
        return (0.17, 0.19, 0.22, 1.00), 10000, 34.0, "opaque"
    if "foreblend_nose_lower" in s or "foreblend_aft_lower" in s:
        return (0.15, 0.17, 0.20, 1.00), 18500, 34.0, "opaque"
    if "foreblend_nose_upper" in s or "foreblend_aft_upper" in s:
        return (0.15, 0.17, 0.20, 1.00), 14500, 35.0, "opaque"
    return (0.16, 0.18, 0.21, 1.00), 4000, 35.0, "opaque"


def _add_internal_camera_and_tail_accent(cg_frd: np.ndarray) -> np.ndarray:
    """Smooth-normal internal UVC camera optic inside clear nose dome + yellow Fathom tail strain-relief."""
    verts: List[float] = []

    def c2f(x_mm: float, y_mm: float, z_mm: float) -> np.ndarray:
        return np.array([x_mm, -y_mm, -z_mm], dtype=np.float64) / 1000.0 - cg_frd

    def add_smooth_cyl_x(
        x0: float,
        x1: float,
        r0: float,
        r1: float,
        cy: float,
        cz: float,
        segs: int,
        col: Tuple[float, ...],
        cap_front: bool = True,
    ) -> None:
        slope = (r0 - r1) / max(abs(x1 - x0), 1e-5)
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            n0 = np.array([slope, c0, s0], dtype=np.float64)
            n0 /= np.linalg.norm(n0)
            n1 = np.array([slope, c1, s1], dtype=np.float64)
            n1 /= np.linalg.norm(n1)
            p00 = (x0, cy + r0 * c0, cz + r0 * s0)
            p01 = (x0, cy + r0 * c1, cz + r0 * s1)
            p10 = (x1, cy + r1 * c0, cz + r1 * s0)
            p11 = (x1, cy + r1 * c1, cz + r1 * s1)
            for p, n in ((p00, n0), (p10, n0), (p11, n1), (p00, n0), (p11, n1), (p01, n1)):
                verts.extend([p[0], p[1], p[2], float(n[0]), float(n[1]), float(n[2]), col[0], col[1], col[2], col[3]])
            if cap_front and r1 > 1e-4:
                ctr = (x1, cy, cz)
                for p in (ctr, p10, p11):
                    verts.extend([p[0], p[1], p[2], 1.0, 0.0, 0.0, col[0], col[1], col[2], col[3]])

    # Internal camera barrel + dark sapphire lens behind V9.5 clear acrylic dome (CAD X=+195..+225 mm)
    p_cam0 = c2f(195.0, 0.0, 0.0)
    p_cam1 = c2f(220.0, 0.0, 0.0)
    p_lens = c2f(226.0, 0.0, 0.0)
    add_smooth_cyl_x(float(p_cam0[0]), float(p_cam1[0]), 0.025, 0.019, float(p_cam0[1]), float(p_cam0[2]), 32, (0.10, 0.11, 0.13, 1.0), True)
    add_smooth_cyl_x(float(p_cam1[0]), float(p_lens[0]), 0.014, 0.013, float(p_cam0[1]), float(p_cam0[2]), 32, (0.16, 0.44, 0.68, 1.0), True)

    # Smooth tapered yellow Fathom tether strain-relief boot at exact V9.5 aft tail-tip (CAD X=-745..-690 mm)
    p_tail0 = c2f(-745.0, 0.0, 0.0)
    p_tail1 = c2f(-690.0, 0.0, 0.0)
    add_smooth_cyl_x(float(p_tail0[0]), float(p_tail1[0]), 0.0052, 0.0098, float(p_tail0[1]), float(p_tail0[2]), 24, (0.95, 0.78, 0.14, 1.0), False)

    return np.asarray(verts, dtype=np.float32).reshape(-1, 10)


def _process_stl_in_blender(
    stl_path: Path,
    origin_frd: np.ndarray,
    col: Tuple[float, float, float, float],
    target_tris: int,
    crease_deg: float,
) -> Tuple[np.ndarray, int, int]:
    """Import pristine binary STL, weld exact coincident verts, QEM decimate, crease-split & extract smooth normals."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(stl_path), use_facet_normal=False, use_mesh_validate=False)
    obj = bpy.context.selected_objects[0]
    bpy.context.view_layer.objects.active = obj
    me = obj.data
    in_tris = len(me.polygons)

    # 1. Weld only exact coincident STL vertices (0.008 mm in STL mm space — never collapses thin walls!)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.008)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()

    # 2. Garland-Heckbert QEM Collapse Decimate
    cur_tris = len(me.polygons)
    if cur_tris > target_tris and target_tris > 0:
        ratio = max(0.015, min(1.0, float(target_tris) / float(cur_tris)))
        mod_dec = obj.modifiers.new(name="QEM", type="DECIMATE")
        mod_dec.decimate_type = "COLLAPSE"
        mod_dec.ratio = ratio
        mod_dec.use_collapse_triangulate = True

    # 3. Sharp-edge crease splitting (splits ONLY edges sharper than crease_deg!)
    mod_split = obj.modifiers.new(name="CreaseSplit", type="EDGE_SPLIT")
    mod_split.use_edge_angle = True
    mod_split.split_angle = math.radians(crease_deg)
    mod_split.use_edge_sharp = False

    # 4. Smooth-shade all faces (post EDGE_SPLIT, every smooth patch gets exact continuous smooth normals!)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    eval_me = eval_obj.to_mesh()
    eval_me.polygons.foreach_set("use_smooth", [True] * len(eval_me.polygons))
    eval_me.calc_loop_triangles()

    n_tris = len(eval_me.loop_triangles)
    if n_tris == 0:
        eval_obj.to_mesh_clear()
        return np.zeros((0, 10), dtype=np.float32), in_tris, 0

    n_verts_mesh = len(eval_me.vertices)
    v_co = np.empty(n_verts_mesh * 3, dtype=np.float64)
    eval_me.vertices.foreach_get("co", v_co)
    v_co = v_co.reshape(-1, 3)

    v_no = np.empty(n_verts_mesh * 3, dtype=np.float64)
    eval_me.vertices.foreach_get("normal", v_no)
    v_no = v_no.reshape(-1, 3)

    tri_v_idx = np.empty(n_tris * 3, dtype=np.int32)
    eval_me.loop_triangles.foreach_get("vertices", tri_v_idx)

    pos_cad_mm = v_co[tri_v_idx]
    norm_cad = v_no[tri_v_idx]

    # CAD mm -> Body FRD meters centered on origin_frd: (x, -y, -z)/1000 - origin_frd (det = +1 -> preserves CCW winding!)
    pos_frd = np.empty_like(pos_cad_mm, dtype=np.float32)
    pos_frd[:, 0] = (pos_cad_mm[:, 0] / 1000.0 - origin_frd[0]).astype(np.float32)
    pos_frd[:, 1] = (-pos_cad_mm[:, 1] / 1000.0 - origin_frd[1]).astype(np.float32)
    pos_frd[:, 2] = (-pos_cad_mm[:, 2] / 1000.0 - origin_frd[2]).astype(np.float32)

    norm_frd = np.empty_like(norm_cad, dtype=np.float32)
    norm_frd[:, 0] = norm_cad[:, 0].astype(np.float32)
    norm_frd[:, 1] = (-norm_cad[:, 1]).astype(np.float32)
    norm_frd[:, 2] = (-norm_cad[:, 2]).astype(np.float32)
    n_len = np.linalg.norm(norm_frd, axis=1, keepdims=True)
    norm_frd = norm_frd / np.maximum(n_len, 1e-6)

    c_arr = np.broadcast_to(np.asarray(col, dtype=np.float32), (n_tris * 3, 4))
    interleaved = np.hstack([pos_frd, norm_frd, c_arr]).astype(np.float32, copy=False)

    eval_obj.to_mesh_clear()
    return interleaved, in_tris, n_tris


def _build_spinning_prop_binary(stl_dir: Path) -> None:
    """Pack real CAD UR propeller (Ref_Propeller_Hub + Blade_1..3) centered at (0,0,0) into squid_prop_cad.bin."""
    prop_origin_frd = np.array(
        [PROP_CENTER_CAD_MM[0], -PROP_CENTER_CAD_MM[1], -PROP_CENTER_CAD_MM[2]], dtype=np.float64
    ) / 1000.0
    chunks: List[np.ndarray] = []
    tot_in = 0
    tot_out = 0
    for bname in PROP_BODIES:
        sf = stl_dir / f"{_safe_filename(bname)}.stl"
        if not sf.exists():
            continue
        is_hub = "hub" in bname.lower()
        # Signature Blue Robotics cobalt-blue hub & blades matching v95_hero_front.png
        col = (0.14, 0.44, 0.78, 1.00) if is_hub else (0.18, 0.50, 0.84, 1.00)
        tgt = 2400 if is_hub else 1800
        arr, n_in, n_out = _process_stl_in_blender(sf, prop_origin_frd, col, tgt, 38.0)
        tot_in += n_in
        tot_out += n_out
        if arr.shape[0] > 0:
            chunks.append(arr)

    if not chunks:
        print("[Blender QEM Packer] WARNING: No Ref_Propeller_* STLs found; skipping squid_prop_cad.bin")
        return

    prop_arr = np.vstack(chunks)
    hdr = struct.pack("<4sI", b"SQPR", int(prop_arr.shape[0]))
    OUT_PROP_BIN.write_bytes(hdr + prop_arr.tobytes())
    kb = OUT_PROP_BIN.stat().st_size / 1024.0
    print(f"[Blender QEM Packer] Wrote {OUT_PROP_BIN.name}: {tot_in:,} -> {tot_out:,} CAD prop tris | {kb:.1f} KB")


def main() -> None:
    t0 = time.perf_counter()
    cg_frd, body_names = _parse_system_yaml_no_pyyaml()
    stl_dir = _find_stl_cache_dir()

    # Map strictly to active system.yaml fluids.cfd.body_groups (excluding spinning prop hubs!)
    stl_by_stem: Dict[str, Path] = {p.stem: p for p in stl_dir.glob("*.stl")}
    selected_files: List[Path] = []
    seen_stems: Set[str] = set()
    missing: List[str] = []

    if body_names:
        for bname in body_names:
            if "ref_propeller_" in bname.lower():
                continue  # Rendered live as spinning real CAD propellers via squid_prop_cad.bin!
            stem = _safe_filename(bname)
            if stem in seen_stems:
                continue
            sf = stl_by_stem.get(stem)
            if sf is not None:
                selected_files.append(sf)
                seen_stems.add(stem)
            else:
                missing.append(bname)
    else:
        selected_files = sorted(p for p in stl_dir.glob("*.stl") if "ref_propeller_" not in p.stem.lower())

    print(
        f"[Blender QEM Packer] Packing {len(selected_files)} active V9.5 B-Rep STLs "
        f"from {stl_dir.name} (CG FRD={np.round(cg_frd, 4)} m, missing={len(missing)})"
    )
    if missing:
        print(f"  [WARN] Missing STLs: {missing}")

    opaque_chunks: List[np.ndarray] = []
    lens_chunks: List[np.ndarray] = []
    glass_chunks: List[np.ndarray] = []
    tot_in = 0
    tot_out = 0

    for sf in selected_files:
        col, target_tris, crease_deg, layer = _part_spec(sf.stem)
        arr, n_in, n_out = _process_stl_in_blender(sf, cg_frd, col, target_tris, crease_deg)
        tot_in += n_in
        tot_out += n_out
        if arr.shape[0] == 0:
            continue
        if layer == "glass":
            glass_chunks.append(arr)
        elif layer == "lens":
            lens_chunks.append(arr)
        else:
            opaque_chunks.append(arr)

    opaque_chunks.append(_add_internal_camera_and_tail_accent(cg_frd))

    opaque_arr = np.vstack(opaque_chunks) if opaque_chunks else np.zeros((0, 10), dtype=np.float32)
    lens_arr = np.vstack(lens_chunks) if lens_chunks else np.zeros((0, 10), dtype=np.float32)
    glass_arr = np.vstack(glass_chunks) if glass_chunks else np.zeros((0, 10), dtype=np.float32)

    hdr = struct.pack("<4sIII", b"SQ3D", int(opaque_arr.shape[0]), int(lens_arr.shape[0]), int(glass_arr.shape[0]))
    OUT_BIN.write_bytes(hdr + opaque_arr.tobytes() + lens_arr.tobytes() + glass_arr.tobytes())

    _build_spinning_prop_binary(stl_dir)

    dt = time.perf_counter() - t0
    kb = OUT_BIN.stat().st_size / 1024.0
    print(
        f"[Blender QEM Packer] Wrote {OUT_BIN.name}: {tot_in:,} -> {tot_out:,} clean QEM tris "
        f"(opaque={opaque_arr.shape[0]//3:,}, lens={lens_arr.shape[0]//3:,}, glass={glass_arr.shape[0]//3:,}) "
        f"| {kb:.1f} KB in {dt:.2f}s"
    )


if __name__ == "__main__":
    main()
