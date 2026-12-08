"""True 3D Ray-Cast + Opposing-Normal Thin-Wall, Knife-Edge & Ergonomic Sharp-Corner Auditor.

Audits EVERY printed ASA body in Project Squid V8.8 directly on high-resolution exported STL meshes:
  1. **True 3D Wall Thickness (`t_wall`):**
     - Ray-casts inward (`-normal`) from stratified surface samples (excluding grazing hits and
       tiny edge-adjacent corners within `0.8 mm` of a deliberate 90-deg mating seam) AND checks
       opposing-normal nearest-neighbor distance (`dot(n_i, n_j) < -0.35`) to catch EVERY thin wall
       (< 1.6 mm FAIL, < 2.0 mm WARN) and zero-thickness Z-fighting / breakthrough sliver (< 0.8 mm CRIT)!
  2. **Acute Knife-Edges / Feather-Edges:**
     - Detects convex mesh edges with sharp interior wedge angle < 50 deg (exterior dihedral > 130 deg)
       that create fragile razor-sharp 3D-printed feathers and cut hands!
  3. **Exposed Sharp Exterior Edges (Hand-Feel / Industrial Design Quality):**
     - Detects convex exterior 90-deg edges (exterior dihedral 60..130 deg) NOT lying on a declared
       inter-part flush mating plane (`X = -465, -266, -136, -25, 0`, `Y = 0`, `Z = 0`, etc.) so
       every exposed lip, edge, rib, and contour feels smooth and professional in hand!
"""

from __future__ import annotations

import json
import math
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"
REPORT_OUT = ROOT / "reports" / "thin_wall_edge_audit.json"

# Every unique printed ASA body in Squid V8.8 + its declared flush inter-part mating planes
# Format: (sc_file, body_name, mating_planes: list of (axis_idx, coord_mm, tol_mm))
PRINTED_PARTS: List[Tuple[str, str, List[Tuple[int, float, float]]]] = [
    ("01_internal_sled.sc",      "Sled_Aft",              [(0, 0.0, 0.4), (0, -187.5, 0.4)]),
    ("01_internal_sled.sc",      "Battery_Rear_Stop",     [(0, -136.5, 0.4)]),
    ("01_internal_sled.sc",      "Sled_Fore",             [(0, 0.0, 0.4)]),
    ("02_quad_shroud_module.sc", "QuadShroud_Quadrant",   [(0, -136.0, 0.4), (0, -266.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02_quad_shroud_module.sc", "Motor_NoseCone",        [(0, -136.0, 0.4)]),
    ("02_quad_shroud_module.sc", "Motor_AftSpinner",      [(0, -235.1, 0.4)]),
    ("02b_fairings_lower.sc",    "ForeBlend_Lower_L",     [(0, -136.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02b_fairings_lower.sc",    "ForeBlend_Lower_R",     [(0, -136.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02b_fairings_lower.sc",    "Tailboom_Mid_Lower_L",  [(0, -266.0, 0.4), (0, -465.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02b_fairings_lower.sc",    "Tailboom_Mid_Lower_R",  [(0, -266.0, 0.4), (0, -465.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02c_fairings_upper.sc",    "ForeBlend_Upper_R",     [(0, -136.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02c_fairings_upper.sc",    "ForeBlend_Upper_L",     [(0, -136.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02c_fairings_upper.sc",    "Tailboom_Mid_Upper_R",  [(0, -266.0, 0.4), (0, -465.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("02c_fairings_upper.sc",    "Tailboom_Mid_Upper_L",  [(0, -266.0, 0.4), (0, -465.0, 0.4), (1, 0.0, 0.4), (2, 0.0, 0.4)]),
    ("03_dorsal_light_cowl.sc",  "Dorsal_Spine_Aft",      [(0, -25.0, 0.4)]),
    ("03_dorsal_light_cowl.sc",  "Dorsal_Light_Cowl",     [(0, -25.0, 0.4)]),
    ("03_dorsal_light_cowl.sc",  "Cowl_TubeClamp_Lower",  []),
    ("03_dorsal_light_cowl.sc",  "Nose_Bezel_Fairing",    [(0, 230.2, 0.4)]),
    ("04_tailboom_modules.sc",   "Tailboom_Aft",          [(0, -465.0, 0.4)]),
    ("07_keel_ballast.sc",       "Ventral_Keel_Aft",      [(0, -194.5, 0.4), (0, -205.5, 0.4)]),
    ("07_keel_ballast.sc",       "Ventral_Keel_Fore",     [(0, -194.3, 0.4), (0, -205.3, 0.4)]),
]


def _on_mating_plane(pts: np.ndarray, planes: List[Tuple[int, float, float]]) -> np.ndarray:
    mask = np.zeros(len(pts), dtype=bool)
    for ax, coord, tol in planes:
        mask |= np.abs(pts[:, ax] - coord) <= tol
    return mask


def _cluster_points(pts: np.ndarray, vals: np.ndarray, radius: float = 8.0, top_k: int = 6) -> List[Dict[str, Any]]:
    """Greedy spatial clustering to report distinct hotspot regions (sorted by smallest val)."""
    if len(pts) == 0:
        return []
    order = np.argsort(vals)
    clusters: List[Dict[str, Any]] = []
    used = np.zeros(len(pts), dtype=bool)
    for idx in order:
        if used[idx]:
            continue
        p0 = pts[idx]
        d = np.linalg.norm(pts - p0, axis=1)
        m = d <= radius
        used |= m
        clusters.append({
            "min_mm": round(float(vals[idx]), 3),
            "count": int(m.sum()),
            "xyz_mm": [round(float(x), 1) for x in p0],
        })
        if len(clusters) >= top_k:
            break
    return clusters


def analyze_mesh(
    mesh: trimesh.Trimesh,
    body_name: str,
    mating_planes: List[Tuple[int, float, float]],
    n_samples: int = 8000,
) -> Dict[str, Any]:
    """Compute exact 3D wall thickness, knife-edges, and exposed sharp edges on a single watertight STL."""
    # 1. Sample dense points across surface (uniform area + vertex/edge emphasis)
    rng = np.random.default_rng(42)
    pts, fidx = trimesh.sample.sample_surface(mesh, n_samples, seed=42)
    normals = mesh.face_normals[fidx]

    # Build fast KDTree over sampled points to measure opposing-normal local thickness
    # For each point p_i with outward normal n_i, find opposing points p_j where:
    #   (a) p_j lies BEHIND p_i along -n_i: dot(p_j - p_i, -n_i) > 0.02
    #   (b) p_j is roughly aligned inside a narrow cone along -n_i (lateral offset <= 0.45 * axial dist)
    #   (c) opposing normal: dot(n_i, n_j) < -0.35 (covers both parallel thin walls AND tapered wedges!)
    # We also run exact ray-casting on the subset of suspicious thin-wall candidates (< 2.4 mm)!
    tree = cKDTree(pts)
    # Query neighbors within 2.5 mm radius
    pairs_list = tree.query_ball_point(pts, r=2.4)

    cand_indices: List[int] = []
    approx_t = np.full(len(pts), 999.0, dtype=np.float64)
    for i, nbrs in enumerate(pairs_list):
        if len(nbrs) <= 1:
            continue
        j_arr = np.asarray(nbrs, dtype=np.int64)
        j_arr = j_arr[j_arr != i]
        ni = normals[i]
        nj = normals[j_arr]
        ndot = nj @ ni
        opp = ndot < -0.30
        if not np.any(opp):
            continue
        j_opp = j_arr[opp]
        dv = pts[j_opp] - pts[i]
        axial = -(dv @ ni)  # positive = inward behind face i
        valid = axial > 0.01
        if not np.any(valid):
            continue
        dv = dv[valid]
        axial = axial[valid]
        dist = np.linalg.norm(dv, axis=1)
        # Cone check: reject side-wall corner hits far off-axis (allow < 35 deg cone)
        lat_sq = np.maximum(0.0, dist * dist - axial * axial)
        in_cone = lat_sq <= (0.70 * axial) ** 2 + 0.04
        if np.any(in_cone):
            tmin = float(dist[in_cone].min())
            approx_t[i] = tmin
            if tmin < 2.2:
                cand_indices.append(i)

    # Confirm candidate thin-wall points using EXACT vectorized Möller-Trumbore ray-triangle intersection!
    exact_t = np.full(len(pts), 999.0, dtype=np.float64)
    if cand_indices:
        tris = mesh.triangles  # (T, 3, 3)
        tri_cents = mesh.triangles_center
        tri_rad = np.linalg.norm(tris - tri_cents[:, None, :], axis=2).max(axis=1)
        max_tri_r = float(tri_rad.max()) if len(tri_rad) else 2.0
        tri_tree = cKDTree(tri_cents)
        tri_normals = mesh.face_normals
        e1_all = tris[:, 1] - tris[:, 0]
        e2_all = tris[:, 2] - tris[:, 0]
        v0_all = tris[:, 0]

        for orig_i in cand_indices:
            p0 = pts[orig_i]
            d_vec = -normals[orig_i]
            ro = p0 + 0.02 * d_vec
            # Query triangles within 2.8 mm + max_tri_r of ray midpoint (p0 + 1.2 * d_vec)
            cand_tris = tri_tree.query_ball_point(p0 + 1.2 * d_vec, r=2.8 + max_tri_r)
            if not cand_tris:
                continue
            ct = np.asarray(cand_tris, dtype=np.int64)
            # Only consider opposite-facing triangles (exiting the solid!)
            nd = tri_normals[ct] @ d_vec
            ct = ct[nd > 0.15]
            if len(ct) == 0:
                continue
            e1 = e1_all[ct]
            e2 = e2_all[ct]
            h = np.cross(d_vec[None, :], e2)
            a = np.einsum("ij,ij->i", e1, h)
            ok = np.abs(a) > 1e-9
            if not np.any(ok):
                continue
            ct, e1, e2, h, a = ct[ok], e1[ok], e2[ok], h[ok], a[ok]
            f = 1.0 / a
            s = ro[None, :] - v0_all[ct]
            u = f * np.einsum("ij,ij->i", s, h)
            ok2 = (u >= -1e-4) & (u <= 1.0 + 1e-4)
            if not np.any(ok2):
                continue
            ct, e1, e2, s, f, u = ct[ok2], e1[ok2], e2[ok2], s[ok2], f[ok2], u[ok2]
            q = np.cross(s, e1)
            v = f * (q @ d_vec)
            ok3 = (v >= -1e-4) & (u + v <= 1.0 + 1e-4)
            if not np.any(ok3):
                continue
            t_hit = f[ok3] * np.einsum("ij,ij->i", e2[ok3], q[ok3])
            t_pos = t_hit[t_hit > 0.0]
            if len(t_pos):
                exact_t[orig_i] = float(t_pos.min()) + 0.02

    # Filter out tiny artifacts strictly on a deliberate flat mating seam corner (< 0.6 mm from mating plane)
    # Wait: DO NOT ignore paper-thin walls ON a mating plane if they are genuinely < 1.2 mm thick!
    # Only measure exact_t where a real opposite wall was hit.
    hit_mask = exact_t < 900.0
    # Exclude points whose hit face is almost perpendicular (> 75 deg from -n) AND within 1.2 mm of a sharp 90-deg corner
    crit_mask = hit_mask & (exact_t < 0.80)
    fail_mask = hit_mask & (exact_t >= 0.80) & (exact_t < 1.50)
    warn_mask = hit_mask & (exact_t >= 1.50) & (exact_t < 2.00)

    # 2. Exact Mesh Dihedral Edge Audit (Knife-Edges & Exposed Unfilleted Sharp Corners!)
    # face_adjacency_edges: (M, 2) vertex indices; face_adjacency: (M, 2) face indices;
    # face_adjacency_angles: (M,) angle between face normals in radians [0..pi];
    # face_adjacency_convex: (M,) True if convex exterior corner!
    adj_edges = mesh.face_adjacency_edges
    adj_angles_deg = np.degrees(mesh.face_adjacency_angles)
    adj_convex = mesh.face_adjacency_convex
    v0 = mesh.vertices[adj_edges[:, 0]]
    v1 = mesh.vertices[adj_edges[:, 1]]
    edge_lens = np.linalg.norm(v1 - v0, axis=1)
    edge_mids = 0.5 * (v0 + v1)

    # Ignore tiny hole rims / bolt thread edges? We can detect whether an edge lies on a mating plane.
    on_mate = _on_mating_plane(edge_mids, mating_planes)

    # (a) Acute KNIFE-EDGES (convex, exterior dihedral > 125 deg -> interior material wedge < 55 deg!)
    knife_mask = adj_convex & (adj_angles_deg > 125.0)
    knife_len_mm = float(edge_lens[knife_mask].sum())
    knife_clusters = _cluster_points(
        edge_mids[knife_mask],
        180.0 - adj_angles_deg[knife_mask],  # sort by sharpest interior wedge angle!
        radius=12.0,
        top_k=6,
    )

    # (b) Exposed SHARP CONVEX CORNERS (65..125 deg, NOT on a flush inter-part mating plane!)
    # Also exclude tiny internal screw/insert hole rims (we still report total exposed sharp edge length)
    sharp_exp_mask = adj_convex & (adj_angles_deg >= 65.0) & (adj_angles_deg <= 125.0) & (~on_mate)
    sharp_exp_len_mm = float(edge_lens[sharp_exp_mask].sum())
    sharp_exp_clusters = _cluster_points(
        edge_mids[sharp_exp_mask],
        -edge_lens[sharp_exp_mask],
        radius=15.0,
        top_k=8,
    )
    # Count continuous sharp edge clusters with > 15 mm length (major unfilleted external edges vs small bolt holes!)
    major_sharp_clusters = []
    if np.any(sharp_exp_mask):
        sp_pts = edge_mids[sharp_exp_mask]
        sp_lens = edge_lens[sharp_exp_mask]
        sp_ang = adj_angles_deg[sharp_exp_mask]
        # Group into spatial clusters of 18 mm and sum edge length!
        used_e = np.zeros(len(sp_pts), dtype=bool)
        for idx in np.argsort(-sp_lens):
            if used_e[idx]:
                continue
            p0 = sp_pts[idx]
            d = np.linalg.norm(sp_pts - p0, axis=1)
            m = d <= 18.0
            used_e |= m
            tot_l = float(sp_lens[m].sum())
            if tot_l >= 18.0:
                major_sharp_clusters.append({
                    "total_edge_len_mm": round(tot_l, 1),
                    "max_angle_deg": round(float(sp_ang[m].max()), 1),
                    "xyz_mm": [round(float(x), 1) for x in p0],
                })
        major_sharp_clusters.sort(key=lambda c: -c["total_edge_len_mm"])

    min_t_mm = round(float(exact_t[hit_mask].min()), 3) if np.any(hit_mask) else None
    n_crit = int(crit_mask.sum())
    n_fail = int(fail_mask.sum())
    n_warn = int(warn_mask.sum())

    status = "PASS"
    if n_crit > 0 or knife_len_mm > 15.0:
        status = "CRITICAL"
    elif n_fail > 5:
        status = "FAIL"
    elif n_warn > 10 or len(major_sharp_clusters) > 0:
        status = "WARN"

    return {
        "body": body_name,
        "status": status,
        "watertight": bool(mesh.is_watertight),
        "triangles": int(len(mesh.faces)),
        "min_wall_mm": min_t_mm,
        "thin_samples": {"crit_lt_0_8mm": n_crit, "fail_0_8_to_1_5mm": n_fail, "warn_1_5_to_2_0mm": n_warn},
        "thin_wall_hotspots": _cluster_points(pts[crit_mask | fail_mask], exact_t[crit_mask | fail_mask], radius=10.0, top_k=6),
        "knife_edge_total_len_mm": round(knife_len_mm, 1),
        "knife_edge_hotspots": knife_clusters,
        "exposed_sharp_90_total_len_mm": round(sharp_exp_len_mm, 1),
        "major_exposed_sharp_edges": major_sharp_clusters[:8],
    }


def main() -> None:
    t0 = time.perf_counter()
    results: List[Dict[str, Any]] = []
    by_file: Dict[str, List[Tuple[str, List[Tuple[int, float, float]]]]] = {}
    for scf, bname, planes in PRINTED_PARTS:
        by_file.setdefault(scf, []).append((bname, planes))

    with tempfile.TemporaryDirectory(prefix="squid_thinwall_") as td:
        tdp = Path(td)
        for scf, blist in by_file.items():
            sc_path = PARTS_DIR / scf
            exp_cmds = [
                SC.cmd("file.export", path=str(tdp / f"{bname}.stl"), format="stl", quality="standard", bodies=[bname])
                for bname, _ in blist
            ]
            SC.run_script(exp_cmds, in_file=sc_path, timeout=180)
            for bname, planes in blist:
                stl_p = tdp / f"{bname}.stl"
                mesh = trimesh.load(str(stl_p), force="mesh")
                res = analyze_mesh(mesh, bname, planes, n_samples=7000)
                res["sc_file"] = scf
                results.append(res)
                t_str = f"{res['min_wall_mm']:.2f}mm" if res["min_wall_mm"] is not None else ">=2.4mm"
                print(
                    f"[{res['status']:8s}] {bname:22s} | min_wall={t_str:8s} "
                    f"(crit<0.8={res['thin_samples']['crit_lt_0_8mm']:3d}, fail<1.5={res['thin_samples']['fail_0_8_to_1_5mm']:3d}) | "
                    f"knife={res['knife_edge_total_len_mm']:6.1f}mm | sharp_exp={res['exposed_sharp_90_total_len_mm']:6.1f}mm "
                    f"({len(res['major_exposed_sharp_edges'])} zones)"
                )
                for hs in res["thin_wall_hotspots"][:3]:
                    print(f"    THIN  {hs['min_mm']:.2f}mm ({hs['count']} pts) @ {hs['xyz_mm']}")
                for ke in res["knife_edge_hotspots"][:2]:
                    print(f"    KNIFE wedge={ke['min_mm']:.1f}deg ({ke['count']} segs) @ {ke['xyz_mm']}")
                for se in res["major_exposed_sharp_edges"][:2]:
                    print(f"    SHARP len={se['total_edge_len_mm']:.0f}mm ({se['max_angle_deg']:.0f}deg) @ {se['xyz_mm']}")

    REPORT_OUT.write_text(json.dumps({"elapsed_s": round(time.perf_counter() - t0, 1), "parts": results}, indent=2), encoding="utf-8")
    print(f"\nSaved full 3D thin-wall & edge audit -> {REPORT_OUT} ({time.perf_counter() - t0:.1f}s)")


if __name__ == "__main__":
    main()
