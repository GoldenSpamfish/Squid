"""Build compact WebGL2-ready binary CAD mesh (`squid_v88_cad.bin`) from Squid V8.8 real CAD STLs.

Reads all 40 B-Rep exported CAD parts from `reports/env_dossier/.stl_cache/asm_squid_rov_*`,
performs per-part area-weighted spatial vertex clustering + crease-aware smooth normals,
transforms CAD mm (centered on system.yaml CG) into Body FRD meters, assigns authentic
per-part material RGBA matching Squid V8.8's hero renders, and writes a zero-parse
interleaved Float32 binary (`px,py,pz, nx,ny,nz, r,g,b,a`) served by `squid_pilot.py`.
"""

from __future__ import annotations

import math
from pathlib import Path
import struct
import time
from typing import Dict, List, Tuple

import numpy as np
import yaml

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
OUT_BIN = SIM_DIR / "squid_v88_cad.bin"


def _find_stl_cache_dir() -> Path:
    base = PROJECT_ROOT / "reports" / "env_dossier" / ".stl_cache"
    cands = sorted(base.glob("asm_squid_rov_*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not cands:
        raise FileNotFoundError(f"No asm_squid_rov_* STL cache directory found under {base}")
    return cands[0]


def _load_binary_stl(path: Path) -> np.ndarray:
    """Return float32 array of shape (N_tris, 3, 3) vertex positions in CAD mm."""
    raw = path.read_bytes()
    n_tris = struct.unpack_from("<I", raw, 80)[0]
    dt = np.dtype([
        ("normal", "<f4", (3,)),
        ("verts", "<f4", (3, 3)),
        ("attr", "<u2"),
    ])
    arr = np.frombuffer(raw, dtype=dt, offset=84, count=n_tris)
    return arr["verts"].astype(np.float64, copy=False)


def _decimate_part_smooth(
    tris_frd_m: np.ndarray,
    *,
    cell_m: float = 0.0042,
    crease_deg: float = 42.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Per-part area-weighted voxel vertex clustering + crease-preserving smooth normals.

    Returns (verts_flat (M*3, 3), normals_flat (M*3, 3)) in float32.
    """
    n_t = tris_frd_m.shape[0]
    if n_t == 0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.float32)

    # Quantize all triangle vertices to voxel grid
    pts = tris_frd_m.reshape(-1, 3)
    p_min = pts.min(axis=0)
    q = np.floor((pts - p_min) / cell_m).astype(np.int64)
    # Hash 3D integer cell coords to 1D key
    s1 = int(q[:, 1].max()) + 2
    s2 = int(q[:, 2].max()) + 2
    keys = (q[:, 0] * s1 + q[:, 1]) * s2 + q[:, 2]

    uniq_keys, inv = np.unique(keys, return_inverse=True)
    n_v = len(uniq_keys)

    # Compute vertex representative position as mean of points in each cell
    counts = np.bincount(inv, minlength=n_v).astype(np.float64)
    v_pos = np.zeros((n_v, 3), dtype=np.float64)
    for ax in range(3):
        v_pos[:, ax] = np.bincount(inv, weights=pts[:, ax], minlength=n_v) / np.maximum(counts, 1.0)

    faces = inv.reshape(n_t, 3)
    # Drop degenerate collapsed triangles (any two vertices in same cell)
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    faces = faces[keep]
    if len(faces) == 0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.float32)

    # Deduplicate identical vertex-index triangles (order-insensitive)
    sorted_f = np.sort(faces, axis=1)
    _, uniq_f_idx = np.unique(sorted_f, axis=0, return_index=True)
    faces = faces[uniq_f_idx]

    v0 = v_pos[faces[:, 0]]
    v1 = v_pos[faces[:, 1]]
    v2 = v_pos[faces[:, 2]]
    fn_cross = np.cross(v1 - v0, v2 - v0)
    f_area2 = np.linalg.norm(fn_cross, axis=1)
    good = f_area2 > 1e-11
    faces = faces[good]
    fn_cross = fn_cross[good]
    f_area2 = f_area2[good]
    if len(faces) == 0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.float32)

    fn_unit = fn_cross / f_area2[:, None]

    # Area-weighted smooth vertex normals
    v_norm = np.zeros((n_v, 3), dtype=np.float64)
    for k in range(3):
        idx = faces[:, k]
        for ax in range(3):
            np.add.at(v_norm[:, ax], idx, fn_cross[:, ax])
    vn_len = np.linalg.norm(v_norm, axis=1, keepdims=True)
    v_norm = v_norm / np.maximum(vn_len, 1e-9)

    # Crease-aware shading: use smooth vertex normal when within `crease_deg` of face normal, else crisp face normal!
    cos_thresh = math.cos(math.radians(crease_deg))
    out_v = np.empty((len(faces), 3, 3), dtype=np.float32)
    out_n = np.empty((len(faces), 3, 3), dtype=np.float32)
    for k in range(3):
        idx = faces[:, k]
        out_v[:, k, :] = v_pos[idx].astype(np.float32)
        vn_k = v_norm[idx]
        dot = np.sum(vn_k * fn_unit, axis=1, keepdims=True)
        use_smooth = dot >= cos_thresh
        out_n[:, k, :] = np.where(use_smooth, vn_k, fn_unit).astype(np.float32)

    return out_v.reshape(-1, 3), out_n.reshape(-1, 3)


def _part_material(stem: str) -> Tuple[Tuple[float, float, float, float], float, str]:
    """Return ((r, g, b, a), cell_mm, layer: 'opaque' | 'glass' | 'lens').

    Colors match Squid V8.8's stealth matte-charcoal ASA hull, anodized black aluminum WTE,
    machined metallic hardware, clear cast-acrylic dome, and Lumen R2 cobalt-cyan optic.
    """
    s = stem.lower()
    if "ref_wte_dome" in s:
        return (0.76, 0.90, 0.96, 0.28), 6.5, "glass"
    if "ref_lumen_r2_lens" in s:
        return (0.45, 0.88, 1.00, 1.00), 4.0, "lens"
    if "ref_lumen_r2" in s:
        return (0.14, 0.16, 0.19, 1.00), 7.0, "opaque"
    if "quadshroud" in s:
        return (0.16, 0.18, 0.21, 1.00), 9.5, "opaque"
    if "motor_nosecone" in s or "motor_aftspinner" in s:
        return (0.22, 0.25, 0.29, 1.00), 7.5, "opaque"
    if "ref_f5085_motor" in s:
        return (0.30, 0.33, 0.37, 1.00), 8.5, "opaque"
    if "ref_wte_tube" in s:
        return (0.25, 0.28, 0.32, 1.00), 9.0, "opaque"
    if "ref_wte_flange" in s or "ref_wte_endcap" in s:
        return (0.20, 0.22, 0.26, 1.00), 8.0, "opaque"
    if "ref_ballast" in s:
        return (0.36, 0.39, 0.43, 1.00), 9.0, "opaque"
    if "tailboom_aft" in s:
        return (0.16, 0.18, 0.21, 1.00), 9.0, "opaque"
    if "dorsal" in s or "cowl" in s or "nose_bezel" in s:
        return (0.18, 0.20, 0.23, 1.00), 9.0, "opaque"
    return (0.15, 0.17, 0.20, 1.00), 9.8, "opaque"


def _add_internal_camera_and_tail_accent(cg_frd: np.ndarray) -> np.ndarray:
    """Add tiny realistic details visible on V8.8: internal UVC lens behind clear dome + aft strain-relief collar."""
    verts: List[float] = []

    def push_tri(p0, p1, p2, col):
        a = np.asarray(p0, dtype=np.float64)
        b = np.asarray(p1, dtype=np.float64)
        c = np.asarray(p2, dtype=np.float64)
        n = np.cross(b - a, c - a)
        nl = float(np.linalg.norm(n))
        n = n / nl if nl > 1e-12 else np.array([1.0, 0.0, 0.0])
        for pt in (a, b, c):
            verts.extend([float(pt[0]), float(pt[1]), float(pt[2]), float(n[0]), float(n[1]), float(n[2]), col[0], col[1], col[2], col[3]])

    def add_cyl_x(x0, x1, r0, r1, cy, cz, segs, col):
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            p00 = (x0, cy + r0 * c0, cz + r0 * s0)
            p01 = (x0, cy + r0 * c1, cz + r0 * s1)
            p10 = (x1, cy + r1 * c0, cz + r1 * s0)
            p11 = (x1, cy + r1 * c1, cz + r1 * s1)
            push_tri(p00, p10, p11, col)
            push_tri(p00, p11, p01, col)
        # Front cap at x1
        center = (x1, cy, cz)
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            p10 = (x1, cy + r1 * math.cos(a0), cz + r1 * math.sin(a0))
            p11 = (x1, cy + r1 * math.cos(a1), cz + r1 * math.sin(a1))
            push_tri(center, p10, p11, col)

    # Transform CAD mm -> FRD m relative to CG
    def c2f(x_mm, y_mm, z_mm):
        return np.array([x_mm, -y_mm, -z_mm], dtype=np.float64) / 1000.0 - cg_frd

    # Internal camera barrel + dark sapphire lens inside clear acrylic dome (FRD X ~ +0.34..+0.38 m)
    add_cyl_x(0.320, 0.368, 0.025, 0.019, 0.0, -0.0116, 18, (0.10, 0.11, 0.13, 1.0))
    add_cyl_x(0.368, 0.374, 0.014, 0.013, 0.0, -0.0116, 18, (0.18, 0.45, 0.68, 1.0))
    # Subtle burnt-orange high-visibility orientation collar around front flange (X ~ +0.335 m FRD)
    add_cyl_x(0.328, 0.338, 0.0605, 0.0605, 0.0, -0.0116, 24, (0.92, 0.42, 0.11, 1.0))
    # Yellow Fathom strain-relief exit sleeve at exact CAD tail-tip (-0.544 m -> -0.592 m FRD)
    add_cyl_x(-0.592, -0.540, 0.0060, 0.0105, 0.0, -0.0116, 14, (0.94, 0.76, 0.14, 1.0))

    return np.asarray(verts, dtype=np.float32).reshape(-1, 10)


def build_cad_binary() -> Path:
    t0 = time.perf_counter()
    cfg = yaml.safe_load((PROJECT_ROOT / "system.yaml").read_text(encoding="utf-8"))
    cg_mm = cfg["fluids"]["cg_mm"]
    cg_frd = np.array([float(cg_mm[0]), -float(cg_mm[1]), -float(cg_mm[2])], dtype=np.float64) / 1000.0

    stl_dir = _find_stl_cache_dir()
    stl_files = sorted(stl_dir.glob("*.stl"))
    print(f"[CAD Packer] Packing {len(stl_files)} real CAD STLs from {stl_dir.name} (CG FRD={np.round(cg_frd,4)} m)")

    opaque_chunks: List[np.ndarray] = []
    glass_chunks: List[np.ndarray] = []
    lens_chunks: List[np.ndarray] = []

    tot_in_tris = 0
    tot_out_tris = 0

    for sf in stl_files:
        tris_cad_mm = _load_binary_stl(sf)
        tot_in_tris += tris_cad_mm.shape[0]
        # CAD mm -> Body FRD meters centered at CG: (x, -y, -z) / 1000 - cg_frd
        # Note: flipping Y and Z (det = (-1)*(-1) = +1) preserves right-handed triangle winding!
        tris_frd = np.empty_like(tris_cad_mm, dtype=np.float64)
        tris_frd[:, :, 0] = tris_cad_mm[:, :, 0] / 1000.0 - cg_frd[0]
        tris_frd[:, :, 1] = -tris_cad_mm[:, :, 1] / 1000.0 - cg_frd[1]
        tris_frd[:, :, 2] = -tris_cad_mm[:, :, 2] / 1000.0 - cg_frd[2]

        col, cell_mm, layer = _part_material(sf.stem)
        v_flat, n_flat = _decimate_part_smooth(tris_frd, cell_m=cell_mm / 1000.0, crease_deg=42.0)
        n_v = v_flat.shape[0]
        if n_v == 0:
            continue
        tot_out_tris += n_v // 3
        c_arr = np.broadcast_to(np.asarray(col, dtype=np.float32), (n_v, 4))
        interleaved = np.hstack([v_flat, n_flat, c_arr]).astype(np.float32, copy=False)

        if layer == "glass":
            glass_chunks.append(interleaved)
        elif layer == "lens":
            lens_chunks.append(interleaved)
        else:
            opaque_chunks.append(interleaved)

    # Add realistic internal camera lens + nose hi-vis ring + tail strain-relief sleeve
    opaque_chunks.append(_add_internal_camera_and_tail_accent(cg_frd))

    opaque_arr = np.vstack(opaque_chunks) if opaque_chunks else np.zeros((0, 10), dtype=np.float32)
    lens_arr = np.vstack(lens_chunks) if lens_chunks else np.zeros((0, 10), dtype=np.float32)
    glass_arr = np.vstack(glass_chunks) if glass_chunks else np.zeros((0, 10), dtype=np.float32)

    # Binary format: magic "SQ3D" + uint32 opaque_verts + uint32 lens_verts + uint32 glass_verts + raw Float32 data
    hdr = struct.pack("<4sIII", b"SQ3D", int(opaque_arr.shape[0]), int(lens_arr.shape[0]), int(glass_arr.shape[0]))
    OUT_BIN.write_bytes(hdr + opaque_arr.tobytes() + lens_arr.tobytes() + glass_arr.tobytes())

    dt = time.perf_counter() - t0
    kb = OUT_BIN.stat().st_size / 1024.0
    print(
        f"[CAD Packer] Wrote {OUT_BIN.name}: {tot_in_tris:,} -> {tot_out_tris:,} tris "
        f"(opaque={opaque_arr.shape[0]//3:,}, lens={lens_arr.shape[0]//3:,}, glass={glass_arr.shape[0]//3:,}) "
        f"| {kb:.1f} KB in {dt:.2f}s"
    )
    return OUT_BIN


if __name__ == "__main__":
    build_cad_binary()
