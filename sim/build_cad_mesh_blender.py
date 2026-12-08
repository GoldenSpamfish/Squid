"""Build glass-smooth WebGL2 binary CAD mesh (`squid_v88_cad.bin`) using Blender 4.4 QEM decimation.

Run via:
  "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" --background --python sim\build_cad_mesh_blender.py

Replaces coarse voxel vertex clustering (which crumpled thin-walled Kort shrouds and dome shells)
with true Garland-Heckbert Quadric Error Metrics (`DECIMATE` COLLAPSE) + `EDGE_SPLIT` (35 deg)
crease-aware smooth normals across all 44 pristine B-Rep STLs from SolidCraft's STL cache.
"""

from __future__ import annotations

import math
from pathlib import Path
import struct
import time
from typing import List, Tuple

import bmesh
import bpy
import numpy as np

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
OUT_BIN = SIM_DIR / "squid_v88_cad.bin"


def _read_cg_frd_m() -> np.ndarray:
    """Parse fluids.cg_mm from system.yaml without requiring PyYAML inside Blender's Python."""
    txt = (PROJECT_ROOT / "system.yaml").read_text(encoding="utf-8")
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("cg_mm:"):
            inside = s.split("[", 1)[1].split("]", 1)[0]
            vals = [float(x.strip()) for x in inside.split(",")]
            return np.array([vals[0], -vals[1], -vals[2]], dtype=np.float64) / 1000.0
    return np.array([-0.1508, 0.0, 0.0116], dtype=np.float64)


def _find_stl_cache_dir() -> Path:
    base = PROJECT_ROOT / "reports" / "env_dossier" / ".stl_cache"
    cands = sorted(base.glob("asm_squid_rov_*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not cands:
        raise FileNotFoundError(f"No asm_squid_rov_* STL cache found under {base}")
    return cands[0]


def _part_spec(stem: str) -> Tuple[Tuple[float, float, float, float], int, float, str]:
    """Return ((r,g,b,a), target_tris, crease_deg, layer: 'opaque'|'glass'|'lens')."""
    s = stem.lower()
    if "ref_wte_dome" in s:
        return (0.76, 0.90, 0.96, 0.28), 3800, 75.0, "glass"
    if "ref_lumen_r2_lens" in s:
        return (0.45, 0.88, 1.00, 1.00), 1700, 60.0, "lens"
    if "ref_lumen_r2" in s:
        return (0.16, 0.18, 0.21, 1.00), 2200, 35.0, "opaque"
    if "quadshroud" in s:
        return (0.17, 0.19, 0.22, 1.00), 6500, 35.0, "opaque"
    if "motor_nosecone" in s or "motor_aftspinner" in s:
        return (0.27, 0.30, 0.34, 1.00), 2200, 40.0, "opaque"
    if "ref_f5085_motor" in s:
        return (0.34, 0.37, 0.42, 1.00), 2000, 32.0, "opaque"
    if "motor_nosebackplate" in s:
        return (0.24, 0.27, 0.31, 1.00), 900, 32.0, "opaque"
    if "ref_wte_tube" in s:
        return (0.26, 0.29, 0.34, 1.00), 2800, 40.0, "opaque"
    if "ref_wte_flange" in s or "ref_wte_endcap" in s:
        return (0.22, 0.25, 0.29, 1.00), 2400, 32.0, "opaque"
    if "ref_ballast" in s:
        return (0.40, 0.43, 0.47, 1.00), 1200, 32.0, "opaque"
    if "tailboom_aft" in s:
        return (0.17, 0.19, 0.22, 1.00), 3200, 38.0, "opaque"
    if "dorsal" in s or "cowl" in s or "nose_bezel" in s:
        return (0.19, 0.21, 0.24, 1.00), 3200, 35.0, "opaque"
    if "foreblend" in s or "tailboom_mid" in s:
        return (0.17, 0.19, 0.22, 1.00), 3400, 35.0, "opaque"
    return (0.18, 0.20, 0.23, 1.00), 2200, 35.0, "opaque"


def _add_internal_camera_and_tail_accent() -> np.ndarray:
    """Smooth-normal internal UVC lens behind clear dome + subtle nose collar + aft strain-relief sleeve."""
    verts: List[float] = []

    def add_smooth_cyl_x(x0: float, x1: float, r0: float, r1: float, cy: float, cz: float, segs: int, col: Tuple[float, ...], cap_front: bool = True) -> None:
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

    # Internal camera barrel + dark sapphire lens inside clear acrylic dome
    add_smooth_cyl_x(0.320, 0.368, 0.025, 0.019, 0.0, -0.0116, 28, (0.10, 0.11, 0.13, 1.0), True)
    add_smooth_cyl_x(0.368, 0.374, 0.014, 0.013, 0.0, -0.0116, 28, (0.18, 0.45, 0.68, 1.0), True)
    # Crisp high-vis burnt-orange orientation ring at front WTE flange
    add_smooth_cyl_x(0.328, 0.338, 0.0605, 0.0605, 0.0, -0.0116, 40, (0.92, 0.42, 0.11, 1.0), False)
    # Smooth tapered yellow Fathom strain-relief boot at exact aft tail-tip (-0.592 .. -0.540 m FRD)
    add_smooth_cyl_x(-0.592, -0.540, 0.0060, 0.0105, 0.0, -0.0116, 24, (0.95, 0.78, 0.14, 1.0), False)

    return np.asarray(verts, dtype=np.float32).reshape(-1, 10)


def _process_stl_in_blender(
    stl_path: Path,
    cg_frd: np.ndarray,
    col: Tuple[float, float, float, float],
    target_tris: int,
    crease_deg: float,
) -> Tuple[np.ndarray, int, int]:
    """Import pristine binary STL, weld exact coincident verts, QEM decimate, crease-split & extract smooth normals."""
    # Start clean scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(stl_path), use_facet_normal=False, use_mesh_validate=False)
    obj = bpy.context.selected_objects[0]
    bpy.context.view_layer.objects.active = obj
    me = obj.data
    in_tris = len(me.polygons)

    # 1. Weld only exact coincident STL vertices (0.008 mm in STL mm space — never collapses 3-4mm walls!)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.008)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()

    # 2. Garland-Heckbert QEM Collapse Decimate (preserves curvature, silhouette & thin walls cleanly!)
    cur_tris = len(me.polygons)
    if cur_tris > target_tris and target_tris > 0:
        ratio = max(0.012, min(1.0, float(target_tris) / float(cur_tris)))
        mod_dec = obj.modifiers.new(name="QEM", type="DECIMATE")
        mod_dec.decimate_type = "COLLAPSE"
        mod_dec.ratio = ratio
        mod_dec.use_collapse_triangulate = True

    # 3. Sharp-edge crease splitting (splits ONLY edges sharper than crease_deg so flat caps stay crisp & curves stay glass-smooth!)
    mod_split = obj.modifiers.new(name="CreaseSplit", type="EDGE_SPLIT")
    mod_split.use_edge_angle = True
    mod_split.split_angle = math.radians(crease_deg)
    mod_split.use_edge_sharp = False

    # 4. Smooth-shade all faces (after EDGE_SPLIT, every smooth patch gets exact continuous smooth normals!)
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

    # Extract vertex positions & smooth vertex normals (post EDGE_SPLIT, vertex normals ARE crease-aware!)
    n_verts_mesh = len(eval_me.vertices)
    v_co = np.empty(n_verts_mesh * 3, dtype=np.float64)
    eval_me.vertices.foreach_get("co", v_co)
    v_co = v_co.reshape(-1, 3)

    v_no = np.empty(n_verts_mesh * 3, dtype=np.float64)
    eval_me.vertices.foreach_get("normal", v_no)
    v_no = v_no.reshape(-1, 3)

    # Loop triangle vertex indices
    tri_v_idx = np.empty(n_tris * 3, dtype=np.int32)
    eval_me.loop_triangles.foreach_get("vertices", tri_v_idx)

    pos_cad_mm = v_co[tri_v_idx]
    norm_cad = v_no[tri_v_idx]

    # CAD mm -> Body FRD meters centered on CG: (x, -y, -z)/1000 - cg_frd (det = +1 -> preserves CCW winding!)
    pos_frd = np.empty_like(pos_cad_mm, dtype=np.float32)
    pos_frd[:, 0] = (pos_cad_mm[:, 0] / 1000.0 - cg_frd[0]).astype(np.float32)
    pos_frd[:, 1] = (-pos_cad_mm[:, 1] / 1000.0 - cg_frd[1]).astype(np.float32)
    pos_frd[:, 2] = (-pos_cad_mm[:, 2] / 1000.0 - cg_frd[2]).astype(np.float32)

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


def main() -> None:
    t0 = time.perf_counter()
    cg_frd = _read_cg_frd_m()
    stl_dir = _find_stl_cache_dir()
    stl_files = sorted(stl_dir.glob("*.stl"))
    print(f"[Blender QEM Packer] Processing {len(stl_files)} B-Rep STLs from {stl_dir.name} (CG FRD={np.round(cg_frd,4)} m)")

    opaque_chunks: List[np.ndarray] = []
    lens_chunks: List[np.ndarray] = []
    glass_chunks: List[np.ndarray] = []
    tot_in = 0
    tot_out = 0

    for sf in stl_files:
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

    opaque_chunks.append(_add_internal_camera_and_tail_accent())

    opaque_arr = np.vstack(opaque_chunks) if opaque_chunks else np.zeros((0, 10), dtype=np.float32)
    lens_arr = np.vstack(lens_chunks) if lens_chunks else np.zeros((0, 10), dtype=np.float32)
    glass_arr = np.vstack(glass_chunks) if glass_chunks else np.zeros((0, 10), dtype=np.float32)

    hdr = struct.pack("<4sIII", b"SQ3D", int(opaque_arr.shape[0]), int(lens_arr.shape[0]), int(glass_arr.shape[0]))
    OUT_BIN.write_bytes(hdr + opaque_arr.tobytes() + lens_arr.tobytes() + glass_arr.tobytes())

    dt = time.perf_counter() - t0
    kb = OUT_BIN.stat().st_size / 1024.0
    print(
        f"[Blender QEM Packer] Wrote {OUT_BIN.name}: {tot_in:,} -> {tot_out:,} clean QEM tris "
        f"(opaque={opaque_arr.shape[0]//3:,}, lens={lens_arr.shape[0]//3:,}, glass={glass_arr.shape[0]//3:,}) "
        f"| {kb:.1f} KB in {dt:.2f}s"
    )


if __name__ == "__main__":
    main()
