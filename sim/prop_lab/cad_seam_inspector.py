"""Automated CAD Seam-Protrusion Auditor & Macro Close-Up Contact-Sheet Inspector.

Solves the classic CAD-blindness gap where wide hero renders miss 1-2mm geometric defects
(floating planar blade-root caps, boolean stubs poking through curved walls, unintended
overhang ledges, or sharp re-entrant notches that also trigger FEA peak-to-p99 spikes).

Two-layer defense:
  Layer 1 — Deterministic 3D Mesh Invariants (Zero Vision Required):
    a) Radial-Blade Inward-Normal Audit: Outside the hub barrel (`r > r_hub_max(x)`),
       no blade surface should point strongly radially inward (`n · e_r < -0.82`) — that is
       mathematically an exposed flat root end-cap or floating horizontal shelf!
    b) Hub Pocket Intrusion Audit: Inside the 4 aft lightening pocket zones (`45/135/225/315°`),
       checks that buried blade stubs do not poke into the hollow pocket cavities.
    c) Sharp Re-Entrant Seam / FEA Peak-to-p99 Spike Cross-Check: Flags any non-BC node where
       `vm_max / vm_p99 > 2.5x` and automatically schedules a macro zoom at that exact XYZ!

  Layer 2 — Automated 6-Tile Macro Contact Sheet (High-Resolution Close-Ups):
    Renders tight close-up SolidCraft views (`distance = 28..45 mm`) aimed straight at every
    detected geometric anomaly, blade-root LE/TE junction, pin cradle, and aft pocket wall,
    composited into a single dark-orange engineering contact sheet for 1-call visual review.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from PIL import Image

from antigravity_cad import sc_client as SC

ROOT = Path(__file__).resolve().parents[2]


def hub_outer_radius_at_x(x_mm: np.ndarray) -> np.ndarray:
    """Exact nominal outer hub conical frustum profile r_hub(x) for X in [-25.5, 0.0]: 15.0 aft -> 18.0 fore."""
    return 15.0 + 3.0 * np.clip((x_mm + 25.5) / 25.5, 0.0, 1.0)


def audit_propeller_seams(
    stl_path: Path,
    fea_npz_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run deterministic protrusion / exposed-cap / inward-normal / FEA-spike checks."""
    mesh = trimesh.load(str(stl_path), force="mesh")
    fc = mesh.triangles_center          # (N, 3)
    fn = mesh.face_normals              # (N, 3)
    fa = mesh.area_faces                # (N,)

    x = fc[:, 0]
    y = fc[:, 1]
    z = fc[:, 2]
    r = np.hypot(y, z)
    r_safe = np.maximum(r, 1e-6)
    n_dot_er = (fn[:, 1] * y + fn[:, 2] * z) / r_safe

    r_hub_x = hub_outer_radius_at_x(x)

    # 1. Exposed Flat Root End-Cap / Floating Underside Shelf Detector:
    #    Any triangle sitting OUTSIDE the hub envelope (r > r_hub_x + 0.05) whose normal
    #    points radially INWARD toward the hub axis (n · e_r < -0.78) in the blade root band (r < 24mm)!
    exposed_cap_mask = (r > r_hub_x + 0.05) & (r < 24.0) & (n_dot_er < -0.78)
    exposed_area = float(fa[exposed_cap_mask].sum())
    exposed_clusters: List[Dict[str, Any]] = []
    if np.any(exposed_cap_mask):
        pts_e = fc[exposed_cap_mask]
        ar_e = fa[exposed_cap_mask]
        # Cluster by blade quadrant (0/90/180/270 deg)
        angs = (np.degrees(np.arctan2(pts_e[:, 1], pts_e[:, 2])) + 360.0) % 360.0
        for q_name, q_ang in (("+Z Blade", 0.0), ("+Y Blade", 90.0), ("-Z Blade", 180.0), ("-Y Blade", 270.0)):
            d_ang = np.abs(((angs - q_ang + 180.0) % 360.0) - 180.0)
            qm = d_ang < 45.0
            if np.any(qm):
                ctr = pts_e[qm].mean(axis=0)
                exposed_clusters.append({
                    "location": q_name,
                    "area_mm2": round(float(ar_e[qm].sum()), 2),
                    "n_tris": int(qm.sum()),
                    "xyz_mm": [round(float(v), 2) for v in ctr],
                    "r_max_mm": round(float(np.hypot(pts_e[qm, 1], pts_e[qm, 2]).max()), 2),
                    "hub_r_at_x_mm": round(float(hub_outer_radius_at_x(np.array([ctr[0]]))[0]), 2),
                })

    # 2. Cylindrical Envelope & Kort-19A Duct Tip-Clearance Audit (catches flat-planar tips poking past Ø96mm!)
    v_r = np.hypot(mesh.vertices[:, 1], mesh.vertices[:, 2])
    r_max_cyl = float(v_r.max())
    duct_r_mm = 50.0   # Exact Ø100.0 mm MARIN Kort 19A shroud throat radius!
    min_tip_gap_mm = duct_r_mm - r_max_cyl
    ax_over_fore = float(mesh.vertices[:, 0].max())
    ax_over_aft = float(mesh.vertices[:, 0].min())

    # 3. Pocket-Interior Blade Stub Check (any unexpected face inside 45/135/225/315° pocket void)
    #    In clean pockets (X in [-24.5, -4.0], r in [9.2, 12.2], |angle - 45/135/225/315| < 22 deg),
    #    there should be ZERO faces (completely empty air cavity!).
    ang_yz = (np.degrees(np.arctan2(z, y)) + 360.0) % 360.0
    in_pocket_ang = np.zeros(len(fc), dtype=bool)
    for qa in (45.0, 135.0, 225.0, 315.0):
        in_pocket_ang |= np.abs(((ang_yz - qa + 180.0) % 360.0) - 180.0) < 20.0
    pocket_stub_mask = in_pocket_ang & (x > -24.5) & (x < -4.0) & (r > 9.0) & (r < 12.2)
    pocket_stub_area = float(fa[pocket_stub_mask].sum())

    # 4. FEA Peak-to-p99 Anomaly Cross-Check (if CalculiX fields exist)
    fea_spike = None
    if fea_npz_path and fea_npz_path.exists():
        d = np.load(fea_npz_path)
        coords_f = d["coords"]
        vm_f = d["vm2"] if "vm2" in d else d["vm_jlc_slm_316l"]
        rf = np.hypot(coords_f[:, 1], coords_f[:, 2])
        bmask = rf >= (hub_outer_radius_at_x(coords_f[:, 0]) + 0.25)
        if np.any(bmask):
            p99 = float(np.percentile(vm_f[bmask], 99.0))
            b_idx = np.where(bmask)[0]
            imax = int(b_idx[np.argmax(vm_f[bmask])])
            vmax = float(vm_f[imax])
            ratio = vmax / max(p99, 1e-6)
            fea_spike = {
                "vm_p99_MPa": round(p99, 2),
                "vm_max_MPa": round(vmax, 2),
                "peak_to_p99_ratio": round(ratio, 2),
                "xyz_mm": [round(float(v), 2) for v in coords_f[imax]],
                "flagged": ratio > 2.5,
            }

    issues: List[str] = []
    if r_max_cyl > 48.10:
        issues.append(f"DUCT_TIP_OVERHANG: max cylindrical radius r={r_max_cyl:.2f} mm (Ø{2*r_max_cyl:.1f} mm) exceeds Ø96.0 mm spec! Gap to Ø100 mm Kort duct = {min_tip_gap_mm:+.2f} mm!")
    if exposed_area > 0.25:
        issues.append(f"EXPOSED_ROOT_CAP: {exposed_area:.2f} mm² of flat underside root ledge protrudes outside curved hub barrel (r_max={exposed_clusters[0]['r_max_mm']} vs hub r={exposed_clusters[0]['hub_r_at_x_mm']} mm)!")
    if pocket_stub_area > 0.50:
        issues.append(f"POCKET_STUB_INTRUSION: {pocket_stub_area:.2f} mm² of internal blade root stub pokes into aft lightening pockets!")
    if ax_over_fore > 0.15 or ax_over_aft < -25.65:
        issues.append(f"AXIAL_ENVELOPE_EXCEEDED: X=[{ax_over_aft:.2f}, {ax_over_fore:.2f}] mm exceeds [-25.5, 0.0] mm!")
    if fea_spike and fea_spike["flagged"]:
        issues.append(f"FEA_NOTCH_SPIKE: blade vm_max/p99 = {fea_spike['peak_to_p99_ratio']:.2f}x ({fea_spike['vm_max_MPa']} vs {fea_spike['vm_p99_MPa']} MPa) at {fea_spike['xyz_mm']} — inspect for sharp geometry artifact!")

    return {
        "stl": str(stl_path),
        "watertight": bool(mesh.is_watertight),
        "verdict": "PASS" if not issues else "FAIL",
        "issues": issues,
        "max_cylindrical_radius_mm": round(r_max_cyl, 3),
        "max_cylindrical_dia_mm": round(2.0 * r_max_cyl, 2),
        "min_kort_100mm_tip_gap_mm": round(min_tip_gap_mm, 3),
        "exposed_root_cap_area_mm2": round(exposed_area, 3),
        "exposed_clusters": exposed_clusters,
        "pocket_stub_area_mm2": round(pocket_stub_area, 3),
        "axial_bounds_mm": [round(ax_over_aft, 2), round(ax_over_fore, 2)],
        "fea_spike": fea_spike,
    }


def render_macro_seam_contact_sheet(
    sc_path: Path,
    audit: Dict[str, Any],
    out_png: Path,
    title: str = "Automated CAD Seam & Protrusion Macro Contact Sheet",
) -> Path:
    """Render 6 zoomed-in macro shots aimed straight at critical seams & flagged anomalies."""
    tmp_dir = out_png.parent / "_seam_tiles"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Target #1: Flagged exposed-cap cluster OR blade-root TE seam (+Z blade, X=-18, Y=-6, Z=15.5)
    if audit["exposed_clusters"]:
        t_anom = audit["exposed_clusters"][0]["xyz_mm"]
        lbl_anom = f"1. FLAGGED PROTRUSION ({audit['exposed_clusters'][0]['area_mm2']} mm²)"
    else:
        t_anom = [-18.5, -5.5, 16.0]
        lbl_anom = "1. Blade Root TE-to-Hub Seam (CLEAN)"

    # Target #2: FEA peak hotspot OR blade root LE seam
    if audit.get("fea_spike") and audit["fea_spike"]["flagged"]:
        t_fea = audit["fea_spike"]["xyz_mm"]
        lbl_fea = f"2. FEA SPIKE ({audit['fea_spike']['peak_to_p99_ratio']:.1f}x p99) @ {t_fea}"
    else:
        t_fea = [-8.0, 5.5, 16.8]
        lbl_fea = "2. Blade Root LE-to-Hub Seam"

    views = [
        (lbl_anom, {"target": t_anom, "yaw": -1.35, "pitch": 0.18, "distance": 34}),
        (lbl_fea,  {"target": t_fea,  "yaw": -0.55, "pitch": 0.25, "distance": 38}),
        ("3. Grazing Side Profile (Hub-Root Flush Check)", {"target": [-14.0, 0.0, 15.0], "yaw": -1.57, "pitch": 0.02, "distance": 44}),
        ("4. Aft Lightening Pockets & Spokes Macro",       {"target": [-22.0, 0.0, 0.0],  "yaw": 3.00,  "pitch": 0.22, "distance": 62}),
        ("5. Fore Cross-Pin Slot & Bore Macro",            {"target": [-2.0, 0.0, 0.0],   "yaw": -0.25, "pitch": 0.15, "distance": 52}),
        (f"6. Front Axial Duct Fit (Ø{audit['max_cylindrical_dia_mm']:.1f} / Ø100mm Duct)", {"target": [-12.7, 0.0, 0.0], "yaw": -1.5708, "pitch": 0.0, "distance": 140}),
    ]

    tile_paths = []
    for i, (lbl, cam) in enumerate(views):
        tp = tmp_dir / f"tile_{i}.png"
        SC.snapshot_cad(sc_path, tp, camera=cam, width=640, height=440, quality="fine", no_grid=True, no_axes=True)
        tile_paths.append((lbl, tp))

    # Composite into 1 crisp 2x3 minimal dark-orange engineering contact sheet
    fig, axes = plt.subplots(2, 3, figsize=(14.4, 9.2), dpi=135)
    fig.patch.set_facecolor("#121212")
    verdict_col = "#3fb950" if audit["verdict"] == "PASS" else "#e5534b"
    for ax, (lbl, tp) in zip(axes.ravel(), tile_paths):
        img = np.asarray(Image.open(tp))
        ax.imshow(img)
        ax.set_xticks([])
        ax.set_yticks([])
        is_bad = ("FLAGGED" in lbl) or ("SPIKE" in lbl)
        for sp in ax.spines.values():
            sp.set_color("#e5534b" if is_bad else "#333333")
            sp.set_linewidth(2.2 if is_bad else 1.0)
        ax.set_title(lbl, color="#e5534b" if is_bad else "#e6e6e6", fontsize=9.2, fontweight="bold", pad=6)

    sub_txt = " | ".join(audit["issues"]) if audit["issues"] else "0 exposed root caps · 0 pocket stubs · 0 axial overhangs · 0 FEA notch spikes"
    fig.suptitle(f"{title}  —  [{audit['verdict']}]", color=verdict_col, fontsize=11.5, fontweight="bold", y=0.98)
    fig.text(0.5, 0.942, sub_txt[:155], ha="center", color="#cccccc", fontsize=8.5, family="Consolas")
    fig.tight_layout(rect=[0, 0, 1, 0.925])
    fig.savefig(out_png, facecolor="#121212")
    plt.close(fig)
    return out_png


if __name__ == "__main__":
    stl = ROOT / "manufacturing" / "propellers" / "Squid_V96_Prop_Ka4_55_PD95_316L_LW_CW.stl"
    sc = stl.with_suffix(".sc")
    npz = ROOT / "reports" / "prop_lab" / "lw316_fields.npz"
    out_png = ROOT / "reports" / "prop_lab" / "seam_audit_before.png"
    res = audit_propeller_seams(stl, npz)
    print(json.dumps(res, indent=2))
    render_macro_seam_contact_sheet(sc, res, out_png, title="PRE-FIX SEAM AUDIT — 316L LW CW Prop")
    print(f"Saved contact sheet -> {out_png}")
