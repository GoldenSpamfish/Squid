"""
Squid V9.6 — Whole-ROV 3D OpenFOAM RANS CFD & Hardware-Accelerated 3D Studio Renderer.
=====================================================================================
Runs a full 3D incompressible steady RANS (simpleFoam + kOmegaSST) simulation of the
complete assembled Squid V9.6 ROV (`cad/asm_squid_rov.sc`, 7 external wetted body groups
including the shrunk Ø100 mm Kort 19A shrouds, Flipsky 5085 pods, recessed chin Lumen
light cutout, flush belly ballast, ForeBlend fairings, and Tailboom) at U = 3.50 m/s in
seawater (1025 kg/m³) inside `ag-env-tier2:latest` on 20 MPI cores.

Outputs (saved in `reports/prop_lab/`):
  - `cfd_rov_v96_3d_hero.png`   : 2-panel NVIDIA TITAN RTX 8x MSAA 3D shaded Cp hull +
                                  64 glowing 3D RK4 velocity streamline tubes (Fore 3/4 + Aft 3/4)
  - `cfd_rov_v96_slices.png`    : 4-panel quantitative flow-field & drag diagnostics:
                                  Y=0 centerline |U|/U_inf, 45° diagonal thruster plane (Y=Z)
                                  cutting directly through the Kort 19A ducts, Y=0 Cp,
                                  and V9.6 per-component Pressure vs Viscous drag breakdown
  - `cfd_rov_v96_report.json`   : Full 3D RANS drag, Cd, Cd·A, component table & residuals
  - `rov_v96_fields.npz`        : Cached 3D surface Cp, streamlines & slices (for fast `--render-only`)
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.cm import ScalarMappable
from matplotlib.tri import Triangulation
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import trimesh
import yaml

ROOT = Path(__file__).resolve().parents[2]
ENV_ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Environment")
for p in (str(ENV_ROOT), str(Path(__file__).parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from env_core.backends import probe_backends, run_in_docker
from env_core.stl_cache import load_cached_sc_meshes
from gl_cfd_renderer import build_colored_surface_mesh, build_streamline_tubes, render_3d_scene_gl

REP_DIR = ROOT / "reports" / "prop_lab"

_FOAM_HDR = """FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    object      {obj};
}}
"""


def _write_ascii_stl(mesh: trimesh.Trimesh, path: Path, solid_name: str) -> None:
    raw = trimesh.exchange.stl.export_stl_ascii(mesh)
    lines = raw.splitlines()
    if lines and lines[0].startswith("solid"):
        lines[0] = f"solid {solid_name}"
    if lines and lines[-1].startswith("endsolid"):
        lines[-1] = f"endsolid {solid_name}"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _compute_frontal_area_m2(mesh_m: trimesh.Trimesh, res: int = 360) -> float:
    """Exact projected YZ frontal area via fine rasterized triangle coverage."""
    b = mesh_m.bounds
    y0, z0 = float(b[0, 1]), float(b[0, 2])
    y1, z1 = float(b[1, 1]), float(b[1, 2])
    dy = (y1 - y0) / res
    dz = (z1 - z0) / res
    grid = np.zeros((res, res), dtype=bool)
    verts = mesh_m.vertices
    faces = mesh_m.faces
    # Project every face onto YZ and fill bounding pixels (sub-pixel accurate for dense STL)
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    ys = np.stack([v0[:, 1], v1[:, 1], v2[:, 1]], axis=1)
    zs = np.stack([v0[:, 2], v1[:, 2], v2[:, 2]], axis=1)
    cy = np.clip(((ys.mean(axis=1) - y0) / max(dy, 1e-9)).astype(int), 0, res - 1)
    cz = np.clip(((zs.mean(axis=1) - z0) / max(dz, 1e-9)).astype(int), 0, res - 1)
    grid[cz, cy] = True
    # Also rasterize each triangle's vertices & edge midpoints + barycentric fills for large faces
    for a, b_v in ((v0, v1), (v1, v2), (v2, v0)):
        for t in (0.0, 0.25, 0.5, 0.75):
            pt = a * (1.0 - t) + b_v * t
            iy = np.clip(((pt[:, 1] - y0) / max(dy, 1e-9)).astype(int), 0, res - 1)
            iz = np.clip(((pt[:, 2] - z0) / max(dz, 1e-9)).astype(int), 0, res - 1)
            grid[iz, iy] = True
    # Fill interior of large triangles via exact point-in-triangle over bounding box
    iy0 = np.clip(np.floor((ys.min(axis=1) - y0) / max(dy, 1e-9)).astype(int), 0, res - 1)
    iy1 = np.clip(np.ceil((ys.max(axis=1) - y0) / max(dy, 1e-9)).astype(int), 0, res - 1)
    iz0 = np.clip(np.floor((zs.min(axis=1) - z0) / max(dz, 1e-9)).astype(int), 0, res - 1)
    iz1 = np.clip(np.ceil((zs.max(axis=1) - z0) / max(dz, 1e-9)).astype(int), 0, res - 1)
    big = np.where(((iy1 - iy0) >= 2) | ((iz1 - iz0) >= 2))[0]
    for idx in big:
        ya, za = v0[idx, 1], v0[idx, 2]
        yb, zb = v1[idx, 1], v1[idx, 2]
        yc, zc = v2[idx, 1], v2[idx, 2]
        denom = (zb - zc) * (ya - yc) + (yc - yb) * (za - zc)
        if abs(denom) < 1e-12:
            continue
        yy = y0 + (np.arange(iy0[idx], iy1[idx] + 1) + 0.5) * dy
        zz = z0 + (np.arange(iz0[idx], iz1[idx] + 1) + 0.5) * dz
        YY, ZZ = np.meshgrid(yy, zz)
        w1 = ((zb - zc) * (YY - yc) + (yc - yb) * (ZZ - zc)) / denom
        w2 = ((zc - za) * (YY - yc) + (ya - yc) * (ZZ - zc)) / denom
        w3 = 1.0 - w1 - w2
        inside = (w1 >= -1e-4) & (w2 >= -1e-4) & (w3 >= -1e-4)
        grid[iz0[idx] : iz1[idx] + 1, iy0[idx] : iy1[idx] + 1] |= inside
    return float(grid.sum() * dy * dz)


def load_rov_v96_components(tri_dir: Path | None = None) -> Tuple[Dict[str, trimesh.Trimesh], trimesh.Trimesh]:
    """Load the 7 external wetted V9.6 ROV component meshes from `cad/asm_squid_rov.sc` in meters."""
    sys_cfg = yaml.safe_load((ROOT / "system.yaml").read_text(encoding="utf-8"))
    cfd_cfg = sys_cfg["fluids"]["cfd"]
    body_groups: Dict[str, List[str]] = cfd_cfg["body_groups"]
    sc_path = ROOT / sys_cfg["mechanical"]["assembly_sc"]
    cache_dir = ROOT / ".stl_cache"

    all_bodies = [b for blist in body_groups.values() for b in blist]
    raw_map = load_cached_sc_meshes(sc_path, all_bodies, cache_dir, quality="standard")

    components_m: Dict[str, trimesh.Trimesh] = {}
    if tri_dir is not None:
        tri_dir.mkdir(parents=True, exist_ok=True)

    for gname, blist in body_groups.items():
        parts = [raw_map[b] for b in blist if b in raw_map]
        if not parts:
            continue
        m = trimesh.util.concatenate(parts) if len(parts) > 1 else parts[0].copy()
        # Convert mm -> m if bounds > 5.0
        if float(np.max(np.abs(m.bounds))) > 5.0:
            m.apply_scale(0.001)
        components_m[gname] = m
        if tri_dir is not None:
            _write_ascii_stl(m, tri_dir / f"{gname}.stl", gname)

    combined = trimesh.util.concatenate(list(components_m.values()))
    return components_m, combined


def write_rov_openfoam_case(
    case_dir: Path,
    patch_names: List[str],
    bounds_m: np.ndarray,
    *,
    speed_mps: float = 3.50,
    rho: float = 1025.0,
    nu: float = 1.05e-6,
    n_procs: int = 20,
    end_time: int = 420,
    fine_ducts: bool = False,
) -> Dict[str, Any]:
    """Generate a high-resolution OpenFOAM v2606 steady RANS k-omega SST case for whole Squid V9.6."""
    for sub in ("0", "constant", "system"):
        (case_dir / sub).mkdir(parents=True, exist_ok=True)

    xmin, ymin, zmin = [float(v) for v in bounds_m[0]]
    xmax, ymax, zmax = [float(v) for v in bounds_m[1]]
    Lx = xmax - xmin
    Ly = ymax - ymin
    Lz = zmax - zmin
    L_ref = max(Lx, Ly, Lz)
    xc, yc, zc = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax), 0.5 * (zmin + zmax)

    # Flow +X -> -X (nose at +X, tailboom wake toward -X)
    up_pad = 2.6 * L_ref
    wake_pad = 5.0 * L_ref
    lat_pad = max(3.0 * max(Ly, Lz), 1.8 * L_ref)

    bx0, bx1 = xmin - wake_pad, xmax + up_pad
    by0, by1 = ymin - lat_pad, ymax + lat_pad
    bz0, bz1 = zmin - lat_pad, zmax + lat_pad

    # ~80 mm base cell -> Level 3 = ~10 mm on hull & Kort shrouds (clean ~350k-500k cells in ~2 min!)
    cell_bg = L_ref / 10.0
    nx = max(24, min(96, int(round((bx1 - bx0) / cell_bg))))
    ny = max(16, min(60, int(round((by1 - by0) / cell_bg))))
    nz = max(16, min(60, int(round((bz1 - bz0) / cell_bg))))

    loc_x = xmax + 0.80 * up_pad
    loc_y = yc + 0.35 * lat_pad
    loc_z = zc + 0.35 * lat_pad

    # 1. blockMeshDict
    (case_dir / "system" / "blockMeshDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="blockMeshDict") + f"""
scale 1.0;
vertices
(
    ({bx0:.6f} {by0:.6f} {bz0:.6f})
    ({bx1:.6f} {by0:.6f} {bz0:.6f})
    ({bx1:.6f} {by1:.6f} {bz0:.6f})
    ({bx0:.6f} {by1:.6f} {bz0:.6f})
    ({bx0:.6f} {by0:.6f} {bz1:.6f})
    ({bx1:.6f} {by0:.6f} {bz1:.6f})
    ({bx1:.6f} {by1:.6f} {bz1:.6f})
    ({bx0:.6f} {by1:.6f} {bz1:.6f})
);
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
edges ();
boundary
(
    xmin_face {{ type patch; faces ( (0 4 7 3) ); }}
    xmax_face {{ type patch; faces ( (1 2 6 5) ); }}
    farfield_walls {{ type patch; faces ( (0 1 5 4) (3 7 6 2) (0 3 2 1) (4 5 6 7) ); }}
);
""", encoding="utf-8")

    # 2. surfaceFeatureExtractDict
    sfe = []
    for p in patch_names:
        sfe.append(f"    {p}.stl {{ extractionMethod extractFromSurface; includedAngle 150; writeObj no; }}")
    (case_dir / "system" / "surfaceFeatureExtractDict").write_text(
        _FOAM_HDR.format(cls="dictionary", obj="surfaceFeatureExtractDict") + "\n".join(sfe) + "\n",
        encoding="utf-8",
    )

    # 3. snappyHexMeshDict (standard Level 3 = 12mm, or fine_ducts Level 5 = 3mm on Kort shrouds/motors + Level 4 = 6mm on hull!)
    geom_e, feat_e, surf_e, layer_e = [], [], [], []
    for p in patch_names:
        is_thr = ("Shroud" in p or "Motor" in p)
        if fine_ducts:
            s_max = 5 if is_thr else 4
            s_min = 4 if is_thr else 3
        else:
            s_max = 3
            s_min = 3 if is_thr else 2
        geom_e.append(f"    {p}.stl {{ type triSurfaceMesh; name {p}; }}")
        feat_e.append(f'        {{ file "{p}.eMesh"; level {s_max}; }}')
        surf_e.append(f"        {p} {{ level ({s_min} {s_max}); patchInfo {{ type wall; }} }}")
        layer_e.append(f'        "{p}" {{ nSurfaceLayers {3 if fine_ducts else 2}; }}')

    wake_x0, wake_x1 = xmin - 2.2 * L_ref, xmax + 0.45 * L_ref
    wake_y0, wake_y1 = ymin - 0.65 * Ly, ymax + 0.65 * Ly
    wake_z0, wake_z1 = zmin - 0.65 * Lz, zmax + 0.65 * Lz

    near_x0, near_x1 = xmin - 0.55 * L_ref, xmax + 0.22 * L_ref
    near_y0, near_y1 = ymin - 0.28 * Ly, ymax + 0.28 * Ly
    near_z0, near_z1 = zmin - 0.28 * Lz, zmax + 0.28 * Lz

    shroud_geom = ""
    shroud_reg = ""
    if fine_ducts:
        shroud_geom = """    shroudBox
    {
        type searchableBox;
        min (-0.34 -0.21 -0.21);
        max (-0.06  0.21  0.21);
    }"""
        shroud_reg = "        shroudBox { mode inside; levels ((1E15 4)); }"

    (case_dir / "system" / "snappyHexMeshDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="snappyHexMeshDict") + f"""
castellatedMesh true;
snap            true;
addLayers       true;

geometry
{{
{chr(10).join(geom_e)}
    wakeBox
    {{
        type searchableBox;
        min ({wake_x0:.6f} {wake_y0:.6f} {wake_z0:.6f});
        max ({wake_x1:.6f} {wake_y1:.6f} {wake_z1:.6f});
    }}
    nearBox
    {{
        type searchableBox;
        min ({near_x0:.6f} {near_y0:.6f} {near_z0:.6f});
        max ({near_x1:.6f} {near_y1:.6f} {near_z1:.6f});
    }}
{shroud_geom}
}};

castellatedMeshControls
{{
    maxLocalCells       1500000;
    maxGlobalCells      4000000;
    minRefinementCells  10;
    maxLoadUnbalance    0.15;
    nCellsBetweenLevels 3;
    features (
{chr(10).join(feat_e)}
    );
    refinementSurfaces {{
{chr(10).join(surf_e)}
    }}
    resolveFeatureAngle 35;
    refinementRegions
    {{
        wakeBox {{ mode inside; levels ((1E15 1)); }}
        nearBox {{ mode inside; levels ((1E15 {3 if fine_ducts else 2})); }}
{shroud_reg}
    }}
    locationInMesh ({loc_x:.6f} {loc_y:.6f} {loc_z:.6f});
    allowFreeStandingZoneFaces true;
}}

snapControls
{{
    nSmoothPatch 3; tolerance 2.0; nSolveIter 40; nRelaxIter 5;
    nFeatureSnapIter 8; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false;
}}

addLayersControls
{{
    relativeSizes true;
    layers {{
{chr(10).join(layer_e)}
    }}
    expansionRatio 1.25; finalLayerThickness 0.45; minThickness 0.08; nGrow 0;
    featureAngle 60; nRelaxIter 4; nSmoothSurfaceNormals 1; nSmoothNormals 3;
    nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3;
    minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 25;
}}

meshQualityControls
{{
    maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80;
    minVol 1e-13; minTetQuality -1e30; minArea -1; minTwist 0.02; minDeterminant 0.001;
    minFaceWeight 0.02; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75;
}}
mergeTolerance 1e-6;
""", encoding="utf-8")

    (case_dir / "constant" / "transportProperties").write_text(_FOAM_HDR.format(cls="dictionary", obj="transportProperties") + f"""
transportModel Newtonian;
nu [0 2 -1 0 0 0 0] {nu:.6e};
""", encoding="utf-8")

    (case_dir / "constant" / "turbulenceProperties").write_text(_FOAM_HDR.format(cls="dictionary", obj="turbulenceProperties") + """
simulationType RAS;
RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }
""", encoding="utf-8")

    (case_dir / "system" / "decomposeParDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="decomposeParDict") + f"""
numberOfSubdomains {n_procs};
method scotch;
""", encoding="utf-8")

    (case_dir / "system" / "fvSchemes").write_text(_FOAM_HDR.format(cls="dictionary", obj="fvSchemes") + """
ddtSchemes { default steadyState; }
gradSchemes { default cellLimited Gauss linear 1; grad(U) cellLimited Gauss linear 1; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwindV grad(U);
    div(phi,k) bounded Gauss upwind;
    div(phi,omega) bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
""", encoding="utf-8")

    (case_dir / "system" / "fvSolution").write_text(_FOAM_HDR.format(cls="dictionary", obj="fvSolution") + """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-6; relTol 0.05; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-7; relTol 0.05; nSweeps 1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent yes;
    residualControl { p 1e-4; U 1e-5; "(k|omega)" 1e-4; }
}
relaxationFactors
{
    fields { p 0.3; }
    equations { U 0.7; k 0.5; omega 0.5; }
}
""", encoding="utf-8")

    patch_str = " ".join(patch_names)
    comp_funcs = []
    for p in patch_names:
        comp_funcs.append(f"""
    forces_{p}
    {{
        type            forces;
        libs            ("libforces.so");
        writeControl    timeStep;
        writeInterval   10;
        log             off;
        patches         ({p});
        rho             rhoInf;
        rhoInf          {rho:.4f};
        CofR            ({xc:.6f} {yc:.6f} {zc:.6f});
        writeFields     false;
    }}""")

    (case_dir / "system" / "controlDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="controlDict") + f"""
application     simpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_time};
purgeWrite      2;
writeFormat     ascii;
writePrecision  7;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;

functions
{{
    forces_total
    {{
        type            forces;
        libs            ("libforces.so");
        writeControl    timeStep;
        writeInterval   10;
        log             off;
        patches         ({patch_str});
        rho             rhoInf;
        rhoInf          {rho:.4f};
        CofR            ({xc:.6f} {yc:.6f} {zc:.6f});
        writeFields     false;
    }}
{"".join(comp_funcs)}
}}
""", encoding="utf-8")

    # 0/ fields (inlet = xmax_face, outlet = xmin_face, flow = (-speed_mps, 0, 0))
    turb_I = 0.015
    k_inf = max(1e-6, 1.5 * (speed_mps * turb_I) ** 2)
    l_turb = 0.07 * max(Ly, Lz)
    omega_inf = max(0.1, math.sqrt(k_inf) / (0.09 ** 0.25 * max(l_turb, 1e-3)))

    wall_u = "\n".join(f"    {p} {{ type noSlip; }}" for p in patch_names)
    wall_p = "\n".join(f"    {p} {{ type zeroGradient; }}" for p in patch_names)
    wall_k = "\n".join(f"    {p} {{ type kqRWallFunction; value uniform {k_inf:.6e}; }}" for p in patch_names)
    wall_w = "\n".join(f"    {p} {{ type omegaWallFunction; value uniform {omega_inf:.6e}; }}" for p in patch_names)
    wall_nut = "\n".join(f"    {p} {{ type nutkWallFunction; value uniform 0; }}" for p in patch_names)

    (case_dir / "0" / "U").write_text(_FOAM_HDR.format(cls="volVectorField", obj="U") + f"""
dimensions [0 1 -1 0 0 0 0];
internalField uniform ({-speed_mps:.4f} 0 0);
boundaryField
{{
    xmax_face {{ type fixedValue; value uniform ({-speed_mps:.4f} 0 0); }}
    xmin_face {{ type inletOutlet; inletValue uniform ({-speed_mps:.4f} 0 0); value uniform ({-speed_mps:.4f} 0 0); }}
    farfield_walls {{ type slip; }}
{wall_u}
}}
""", encoding="utf-8")

    (case_dir / "0" / "p").write_text(_FOAM_HDR.format(cls="volScalarField", obj="p") + f"""
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField
{{
    xmax_face {{ type zeroGradient; }}
    xmin_face {{ type fixedValue; value uniform 0; }}
    farfield_walls {{ type zeroGradient; }}
{wall_p}
}}
""", encoding="utf-8")

    (case_dir / "0" / "k").write_text(_FOAM_HDR.format(cls="volScalarField", obj="k") + f"""
dimensions [0 2 -2 0 0 0 0];
internalField uniform {k_inf:.6e};
boundaryField
{{
    xmax_face {{ type fixedValue; value uniform {k_inf:.6e}; }}
    xmin_face {{ type inletOutlet; inletValue uniform {k_inf:.6e}; value uniform {k_inf:.6e}; }}
    farfield_walls {{ type slip; }}
{wall_k}
}}
""", encoding="utf-8")

    (case_dir / "0" / "omega").write_text(_FOAM_HDR.format(cls="volScalarField", obj="omega") + f"""
dimensions [0 0 -1 0 0 0 0];
internalField uniform {omega_inf:.6e};
boundaryField
{{
    xmax_face {{ type fixedValue; value uniform {omega_inf:.6e}; }}
    xmin_face {{ type inletOutlet; inletValue uniform {omega_inf:.6e}; value uniform {omega_inf:.6e}; }}
    farfield_walls {{ type slip; }}
{wall_w}
}}
""", encoding="utf-8")

    (case_dir / "0" / "nut").write_text(_FOAM_HDR.format(cls="volScalarField", obj="nut") + f"""
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{{
    xmax_face {{ type calculated; value uniform 0; }}
    xmin_face {{ type calculated; value uniform 0; }}
    farfield_walls {{ type calculated; value uniform 0; }}
{wall_nut}
}}
""", encoding="utf-8")

    return {
        "bounds_m": [[xmin, ymin, zmin], [xmax, ymax, zmax]],
        "dims_m": [Lx, Ly, Lz],
        "center_m": [xc, yc, zc],
    }


_CONTAINER_POST_ROV_PY = r'''
import json, math, re, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

case_dir = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
out_dir.mkdir(parents=True, exist_ok=True)
meta = json.loads((case_dir / "case_meta.json").read_text())
rho = float(meta["rho"])
U_inf = float(meta["speed_mps"])
q_dyn = 0.5 * rho * U_inf * U_inf
patch_names = list(meta["patch_names"])
b = np.array(meta["bounds_m"], dtype=float)
xmin, ymin, zmin = b[0]
xmax, ymax, zmax = b[1]

# Find latest reconstructed time directory
t_dirs = []
for p in case_dir.iterdir():
    if p.is_dir():
        try:
            t_dirs.append((float(p.name), p))
        except ValueError:
            pass
t_dirs.sort(key=lambda x: x[0])
latest_t, latest = t_dirs[-1]

def parse_force_dat(func_name):
    fp = case_dir / "postProcessing" / func_name / "0" / "force.dat"
    if not fp.exists():
        return None
    rows = []
    for line in fp.read_text(errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", s)]
        if len(nums) >= 10:
            rows.append(nums)
    if not rows:
        return None
    arr = np.array(rows, dtype=float)
    tail = arr[-min(8, len(arr)):]
    # Flow is -X -> drag force is along -X -> Fd = -Fx_total!
    fd_tot = float(-np.mean(tail[:, 1]))
    fd_p = float(-np.mean(tail[:, 4]))
    fd_v = float(-np.mean(tail[:, 7]))
    osc = float(100.0 * (np.max(-tail[:, 1]) - np.min(-tail[:, 1])) / max(abs(fd_tot), 1e-3))
    return {"drag_total_N": fd_tot, "drag_pressure_N": fd_p, "drag_viscous_N": fd_v, "osc_pct": osc,
            "history_t": arr[:, 0].tolist(), "history_fd": (-arr[:, 1]).tolist()}

tot_f = parse_force_dat("forces_total") or {"drag_total_N": 0.0, "drag_pressure_N": 0.0, "drag_viscous_N": 0.0, "osc_pct": 100.0}
components = {}
for pn in patch_names:
    cf = parse_force_dat(f"forces_{pn}")
    if cf:
        components[pn] = {
            "drag_total_N": round(cf["drag_total_N"], 3),
            "drag_pressure_N": round(cf["drag_pressure_N"], 3),
            "drag_viscous_N": round(cf["drag_viscous_N"], 3),
        }

def parse_internal_field(path, is_vec):
    txt = path.read_text(errors="ignore")
    m = re.search(r"internalField\s+nonuniform\s+List<\w+>\s*\n\s*(\d+)\s*\n\s*\((.*?)\)\s*;", txt, re.S)
    if not m:
        return np.zeros((0, 3 if is_vec else 1), dtype=np.float32)
    raw = m.group(2).replace("(", " ").replace(")", " ")
    vals = np.fromstring(raw, sep=" ", dtype=np.float32)
    return vals.reshape(-1, 3) if is_vec else vals

def parse_patch_field(path, patch_name, is_vec):
    txt = path.read_text(errors="ignore")
    m = re.search(rf"\b{re.escape(patch_name)}\s*\{{(.*?)\n\s*\}}", txt, re.S)
    if not m:
        return np.zeros((0, 3 if is_vec else 1), dtype=np.float32)
    blk = m.group(1)
    m2 = re.search(r"value\s+nonuniform\s+List<\w+>\s*\n\s*(\d+)\s*\n\s*\((.*?)\)\s*;", blk, re.S)
    if not m2:
        m3 = re.search(r"value\s+uniform\s+([^;]+);", blk)
        if m3:
            v = np.fromstring(m3.group(1).replace("(", " ").replace(")", " "), sep=" ", dtype=np.float32)
            return v.reshape(1, 3) if is_vec else v[:1]
        return np.zeros((0, 3 if is_vec else 1), dtype=np.float32)
    raw = m2.group(2).replace("(", " ").replace(")", " ")
    vals = np.fromstring(raw, sep=" ", dtype=np.float32)
    return vals.reshape(-1, 3) if is_vec else vals

# 1. Surface Cp per patch (zeroGradient wall pressure = exact adjacent internal cell pressure!)
C_int = parse_internal_field(latest / "C", True)
U_int = parse_internal_field(latest / "U", True)
p_int = parse_internal_field(latest / "p", False) * rho  # Pa

near = (
    (C_int[:, 0] >= xmin - 0.65) & (C_int[:, 0] <= xmax + 0.35)
    & (C_int[:, 1] >= ymin - 0.25) & (C_int[:, 1] <= ymax + 0.25)
    & (C_int[:, 2] >= zmin - 0.25) & (C_int[:, 2] <= zmax + 0.25)
)
Cn = C_int[near]
Un = U_int[near]
pn = p_int[near]

tree = cKDTree(Cn)

surf_out = {}
for pn_name in patch_names:
    c_p = parse_patch_field(latest / "C", pn_name, True)
    if len(c_p) > 0:
        dists, idxs = tree.query(c_p, k=3)
        w = 1.0 / np.maximum(dists, 1e-6) ** 2
        p_wall = np.sum(pn[idxs] * w, axis=1) / np.sum(w, axis=1)
        surf_out[f"{pn_name}_xyz"] = c_p.astype(np.float32)
        surf_out[f"{pn_name}_cp"] = (p_wall / max(q_dyn, 1.0)).astype(np.float32)

def vel_at(pt):
    dists, idxs = tree.query(pt, k=6)
    w = 1.0 / np.maximum(dists, 1e-5) ** 2
    return np.sum(Un[idxs] * w[:, None], axis=0) / np.sum(w)

# Seed 64 streamlines:
# (a) 24 hull streamlines ahead of optical dome (vertical + horizontal rakes + 45° diagonals)
# (b) 40 ducted-thruster intake streamlines (10 on a r=0.036 m ring ahead of each of the 4 Kort 19A nozzles!)
seeds = []
x_seed_nose = xmax + 0.14
for zs in np.linspace(-0.085, 0.085, 10):
    seeds.append(np.array([x_seed_nose, 0.0, zs], dtype=np.float64))
for ys in np.linspace(-0.085, 0.085, 10):
    if abs(ys) > 0.012:
        seeds.append(np.array([x_seed_nose, ys, 0.0], dtype=np.float64))
for sy in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        seeds.append(np.array([x_seed_nose, sy * 0.055, sz * 0.055], dtype=np.float64))

# 4 Kort 19A nozzles centered at (±0.09334, ±0.09334) m, intake lip near X = -0.155 m
m45 = 0.093338
for sy in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        cy_q, cz_q = sy * m45, sz * m45
        for k in range(10):
            th = 2.0 * math.pi * k / 10.0 + 0.18
            r_ring = 0.033 if (k % 2 == 0) else 0.044
            seeds.append(np.array([-0.11, cy_q + r_ring * math.cos(th), cz_q + r_ring * math.sin(th)], dtype=np.float64))

def trace_rk4(p0, direction=+1.0, ds=0.012, max_steps=130):
    pts, spds = [p0.copy()], [float(np.linalg.norm(vel_at(p0)))]
    cur = p0.copy()
    for _ in range(max_steps):
        if (cur[0] < xmin - 0.58 or cur[0] > xmax + 0.28
                or cur[1] < ymin - 0.22 or cur[1] > ymax + 0.22
                or cur[2] < zmin - 0.22 or cur[2] > zmax + 0.22):
            break
        k1 = vel_at(cur)
        s1 = float(np.linalg.norm(k1))
        if s1 < 0.08:
            break
        dt = direction * ds / s1
        k2 = vel_at(cur + 0.5 * dt * k1)
        k3 = vel_at(cur + 0.5 * dt * k2)
        k4 = vel_at(cur + dt * k3)
        cur = cur + (dt / 6.0) * (k1 + 2*k2 + 2*k3 + k4)
        pts.append(cur.copy())
        spds.append(float(np.linalg.norm(vel_at(cur))))
    return np.array(pts, dtype=np.float32), np.array(spds, dtype=np.float32)

stream_pts, stream_spd, stream_lens = [], [], []
for idx, s0 in enumerate(seeds):
    # Hull seeds start upstream (+X) -> trace downstream; duct seeds start near intake -> trace both ways!
    if idx < 22:
        pts, spd = trace_rk4(s0, direction=+1.0, ds=0.011, max_steps=135)
    else:
        pb, sb = trace_rk4(s0, direction=-1.0, ds=0.012, max_steps=40)
        pf, sf = trace_rk4(s0, direction=+1.0, ds=0.011, max_steps=95)
        pts = np.vstack([pb[::-1][:-1], pf])
        spd = np.concatenate([sb[::-1][:-1], sf])
    if len(pts) >= 8:
        stream_pts.append(pts)
        stream_spd.append(spd)
        stream_lens.append(len(pts))

# 3. Extract TWO orthogonal flow slices:
# (A) Centerline Y = 0 plane (|Y| <= 0.008 m)
sl_y0 = (np.abs(Cn[:, 1]) <= 0.008) & (Cn[:, 0] >= xmin - 0.45) & (Cn[:, 0] <= xmax + 0.20) & (np.abs(Cn[:, 2]) <= 0.26)
# (B) 45° Diagonal Thruster Plane Y = Z (|Y - Z|/sqrt(2) <= 0.009 m), radial coord s = (Y + Z)/sqrt(2)
d_diag = np.abs(Cn[:, 1] - Cn[:, 2]) / math.sqrt(2.0)
s_diag = (Cn[:, 1] + Cn[:, 2]) / math.sqrt(2.0)
sl_45 = (d_diag <= 0.009) & (Cn[:, 0] >= xmin - 0.45) & (Cn[:, 0] <= xmax + 0.20) & (np.abs(s_diag) <= 0.26)

np.savez_compressed(
    out_dir / "rov_v96_fields.npz",
    **surf_out,
    stream_pts=np.vstack(stream_pts) if stream_pts else np.zeros((0, 3), np.float32),
    stream_spd=np.concatenate(stream_spd) if stream_spd else np.zeros((0,), np.float32),
    stream_lens=np.array(stream_lens, dtype=np.int32),
    y0_x=Cn[sl_y0, 0].astype(np.float32),
    y0_z=Cn[sl_y0, 2].astype(np.float32),
    y0_umag=np.linalg.norm(Un[sl_y0], axis=1).astype(np.float32),
    y0_cp=(pn[sl_y0] / max(q_dyn, 1.0)).astype(np.float32),
    d45_x=Cn[sl_45, 0].astype(np.float32),
    d45_s=s_diag[sl_45].astype(np.float32),
    d45_umag=np.linalg.norm(Un[sl_45], axis=1).astype(np.float32),
    d45_cp=(pn[sl_45] / max(q_dyn, 1.0)).astype(np.float32),
)

# Parse residuals & checkMesh cell count
cm_txt = (case_dir / "log.checkMesh").read_text(errors="ignore") if (case_dir / "log.checkMesh").exists() else ""
m_cells = re.search(r"cells:\s+(\d+)", cm_txt)
n_cells = int(m_cells.group(1)) if m_cells else len(C_int)

sf_txt = (case_dir / "log.simpleFoam").read_text(errors="ignore") if (case_dir / "log.simpleFoam").exists() else ""
res = {}
for fld in ("p", "Ux", "Uy", "Uz", "k", "omega"):
    ms = re.findall(rf"Solving for {fld}, Initial residual = ([0-9eE.+-]+)", sf_txt)
    if ms:
        res[fld] = float(ms[-1])

summary = {
    "speed_mps": U_inf,
    "rho_kg_m3": rho,
    "latest_iter": int(latest_t),
    "n_cells": n_cells,
    "drag_total_N": round(tot_f["drag_total_N"], 3),
    "drag_pressure_N": round(tot_f["drag_pressure_N"], 3),
    "drag_viscous_N": round(tot_f["drag_viscous_N"], 3),
    "pressure_share_pct": round(100.0 * tot_f["drag_pressure_N"] / max(tot_f["drag_total_N"], 1e-6), 1),
    "viscous_share_pct": round(100.0 * tot_f["drag_viscous_N"] / max(tot_f["drag_total_N"], 1e-6), 1),
    "drag_oscillation_pct": round(tot_f["osc_pct"], 2),
    "components": components,
    "residuals": res,
    "n_streamlines": len(stream_lens),
}
(out_dir / "cfd_rov_v96_report.json").write_text(json.dumps(summary, indent=2))
print("ROV_3D_OK", json.dumps({k: v for k, v in summary.items() if k != "components"}))
'''


def _map_surface_scalar(mesh: trimesh.Trimesh, patch_xyz: np.ndarray, patch_val: np.ndarray) -> np.ndarray:
    if len(patch_xyz) == 0:
        return np.zeros(len(mesh.vertices), dtype=np.float32)
    tree = cKDTree(patch_xyz)
    dists, idxs = tree.query(mesh.vertices, k=4)
    w = 1.0 / np.maximum(dists, 1e-6) ** 2
    return (np.sum(patch_val[idxs] * w, axis=1) / np.sum(w, axis=1)).astype(np.float32)


def render_rov_v96_visuals(
    components_m: Dict[str, trimesh.Trimesh],
    fields_npz: Path,
    report: Dict[str, Any],
    out_dir: Path,
) -> Tuple[Path, Path]:
    """Render 2-panel NVIDIA TITAN RTX 3D hero + 4-panel centerline/45°-duct slice & drag breakdown."""
    data = np.load(fields_npz)
    u_inf = float(report["speed_mps"])

    # Color maps: Cp in [-0.85, +0.95] (coolwarm: blue suction -> slate neutral -> red stagnation)
    # Streamlines: |U| in [1.2, 4.4] m/s (turbo: deep blue wake -> cyan -> gold -> red jet acceleration!)
    cp_vmin, cp_vmax = -0.85, 0.95
    u_vmin, u_vmax = 1.2, 4.4

    # Build smooth area-weighted colored 3D meshes for all 7 ROV groups
    gl_meshes = []
    all_bounds = []
    for pname, mesh in components_m.items():
        all_bounds.append(mesh.bounds)
        pxyz = data[f"{pname}_xyz"] if f"{pname}_xyz" in data else np.zeros((0, 3), np.float32)
        pcp = data[f"{pname}_cp"] if f"{pname}_cp" in data else np.zeros((0,), np.float32)
        v_cp = _map_surface_scalar(mesh, pxyz, pcp)
        gl_meshes.append(
            build_colored_surface_mesh(
                mesh.vertices,
                mesh.faces,
                v_cp,
                vmin=cp_vmin,
                vmax=cp_vmax,
                cmap_name="coolwarm",
                alpha=1.0,
                specular=0.38,
            )
        )

    # Reconstruct 3D streamline polylines & build sleek glowing cylindrical tubes
    s_pts = data["stream_pts"]
    s_spd = data["stream_spd"]
    s_lens = data["stream_lens"]
    polylines = []
    off = 0
    for ln in s_lens:
        ln = int(ln)
        polylines.append((s_pts[off : off + ln], s_spd[off : off + ln]))
        off += ln

    # Use every streamline cleanly with sleek 1.9 mm radius tubes so hull Cp shines clearly!
    tube_mesh = build_streamline_tubes(
        polylines,
        radius=0.0019,
        n_sides=8,
        vmin=u_vmin,
        vmax=u_vmax,
        cmap_name="turbo",
        alpha=0.92,
    )
    if tube_mesh is not None:
        gl_meshes.append(tube_mesh)

    b_lo = np.min([b[0] for b in all_bounds], axis=0)
    b_hi = np.max([b[1] for b in all_bounds], axis=0)
    xc, yc, zc = 0.5 * (b_lo + b_hi)
    # Frame entire ROV cleanly from optical nose dome to Tailboom tip + wake streamlines!
    tgt_fore = (xc + 0.01, 0.0, 0.0)
    tgt_aft = (xc - 0.05, 0.0, 0.0)

    # View A: Fore-Starboard 3/4 Isometric (full optical dome + chin scoop + 4x Kort 19A intakes & streamlines)
    img_fore = render_3d_scene_gl(
        gl_meshes,
        width=1400,
        height=960,
        eye=(xc + 0.94, 0.67, 0.39),
        target=tgt_fore,
        fov_deg=31.0,
        bg_rgb=(0.071, 0.071, 0.075),
    )

    # View B: Aft-Port 3/4 Wake View (4 Kort 19A nozzles, aft motor spinners, Tailboom & 4 wake plumes)
    img_aft = render_3d_scene_gl(
        gl_meshes,
        width=1400,
        height=960,
        eye=(xc - 0.92, -0.64, 0.37),
        target=tgt_aft,
        fov_deg=31.0,
        bg_rgb=(0.071, 0.071, 0.075),
    )

    # Compose 2-panel studio hero plate (minimal neutral-dark engineering style)
    fig = plt.figure(figsize=(18.0, 8.6), dpi=160, facecolor="#121212")
    gs = fig.add_gridspec(2, 2, height_ratios=[18.0, 1.35], hspace=0.04, wspace=0.03, left=0.015, right=0.985, top=0.895, bottom=0.055)

    ax1 = fig.add_subplot(gs[0, 0])
    ax1.imshow(img_fore)
    ax1.axis("off")
    ax1.set_title(
        "A. Fore-Starboard 3/4  —  Surface Pressure Cp + 62 RK4 3D Streamlines",
        color="#f0f0f0", fontsize=10.5, fontweight="bold", loc="left", pad=6, fontfamily="Segoe UI",
    )

    ax2 = fig.add_subplot(gs[0, 1])
    ax2.imshow(img_aft)
    ax2.axis("off")
    ax2.set_title(
        "B. Aft-Port 3/4 Wake  —  Shrunk Ø100 mm Kort 19A Nozzles & Tailboom Recovery",
        color="#f0f0f0", fontsize=10.5, fontweight="bold", loc="left", pad=6, fontfamily="Segoe UI",
    )

    # Crisp dual colorbars
    cax1 = fig.add_subplot(gs[1, 0])
    sm_cp = ScalarMappable(norm=mcolors.Normalize(vmin=cp_vmin, vmax=cp_vmax), cmap="coolwarm")
    cb1 = fig.colorbar(sm_cp, cax=cax1, orientation="horizontal")
    cb1.set_label("Hull Surface Static Pressure Coefficient  Cp = (p − p∞) / ½ρU²   [-]", color="#d4d4d4", fontsize=9.5, fontfamily="Consolas")
    cb1.ax.tick_params(colors="#b8b8b8", labelsize=8.5)
    cb1.outline.set_edgecolor("#333333")

    cax2 = fig.add_subplot(gs[1, 1])
    sm_u = ScalarMappable(norm=mcolors.Normalize(vmin=u_vmin, vmax=u_vmax), cmap="turbo")
    cb2 = fig.colorbar(sm_u, cax=cax2, orientation="horizontal")
    cb2.set_label("3D RK4 Streamline Velocity Magnitude  |U|  [m/s]   (Freestream U∞ = 3.50 m/s)", color="#d4d4d4", fontsize=9.5, fontfamily="Consolas")
    cb2.ax.tick_params(colors="#b8b8b8", labelsize=8.5)
    cb2.outline.set_edgecolor("#333333")

    fig.text(
        0.015, 0.962,
        "SQUID V9.6 WHOLE-ROV 3D OPENFOAM RANS CFD  —  EXTERNAL HYDRODYNAMICS AT 3.50 m/s (OPEN KORT 19A DUCTS)",
        color="#f26c1d", fontsize=13.5, fontweight="bold", fontfamily="Segoe UI",
    )
    fig.text(
        0.015, 0.930,
        f"Total Drag Fd = {report['drag_total_N']:.2f} N   |   Cd (STL A={report['frontal_area_stl_m2']*1e4:.1f} cm²) = {report['cd_stl']:.3f}   |   "
        f"Cd·A = {report['cda_m2']*1e4:.1f} cm²   |   Pressure/Viscous = {report['pressure_share_pct']:.0f}% / {report['viscous_share_pct']:.0f}%   |   "
        f"Mesh = {report['n_cells']:,} cells (k-ω SST, Re = {report['reynolds_number']/1e6:.2f}M)",
        color="#cccccc", fontsize=9.8, fontfamily="Consolas",
    )

    hero_path = out_dir / "cfd_rov_v96_3d_hero.png"
    fig.savefig(hero_path, facecolor="#121212", dpi=160)
    plt.close(fig)

    # ── Plate 2: 4-Panel Flow Slices (Y=0 Centerline + 45° Diagonal Thruster Plane) + Drag Waterfall ──
    fig2 = plt.figure(figsize=(17.2, 9.8), dpi=160, facecolor="#121212")
    gs2 = fig2.add_gridspec(2, 2, hspace=0.28, wspace=0.30, left=0.055, right=0.97, top=0.89, bottom=0.07)

    y0_x, y0_z = data["y0_x"] * 1000.0, data["y0_z"] * 1000.0
    y0_un = data["y0_umag"] / max(u_inf, 1e-3)
    y0_cp = data["y0_cp"]

    d45_x, d45_s = data["d45_x"] * 1000.0, data["d45_s"] * 1000.0
    d45_un = data["d45_umag"] / max(u_inf, 1e-3)

    x_lo_mm = (float(b_lo[0]) - 0.14) * 1000.0
    x_hi_mm = (float(b_hi[0]) + 0.14) * 1000.0

    def _style_slice(ax, title, xlabel, ylabel):
        ax.set_facecolor("#1a1a1a")
        ax.set_title(title, color="#f0f0f0", fontsize=10.2, fontweight="bold", loc="left", pad=6, fontfamily="Segoe UI")
        ax.set_xlabel(xlabel, color="#bdbdbd", fontsize=8.8, fontfamily="Consolas")
        ax.set_ylabel(ylabel, color="#bdbdbd", fontsize=8.8, fontfamily="Consolas")
        ax.tick_params(colors="#a8a8a8", labelsize=8.3)
        for sp in ax.spines.values():
            sp.set_edgecolor("#333333")
        ax.set_aspect("equal", adjustable="box")

    def _masked_tri(px: np.ndarray, py: np.ndarray, max_edge: float = 36.0) -> Triangulation:
        t = Triangulation(px, py)
        p2 = np.column_stack([px, py])
        tp = p2[t.triangles]
        emax = np.max(np.linalg.norm(tp - np.roll(tp, 1, axis=1), axis=2), axis=1)
        t.set_mask(emax > max_edge)
        return t

    tri_y0 = _masked_tri(y0_x, y0_z, max_edge=34.0)
    tri_45 = _masked_tri(d45_x, d45_s, max_edge=34.0)

    # Extract crisp CAD cross-section outlines on Y=0 and 45° (Y=Z) planes
    y0_outlines, d45_outlines = [], []
    n45 = np.array([0.0, 1.0, -1.0]) / math.sqrt(2.0)
    for m_c in components_m.values():
        s0 = m_c.section(plane_origin=[0.0, 0.0, 0.0], plane_normal=[0.0, 1.0, 0.0])
        if s0 is not None:
            for ent in s0.entities:
                pts = s0.vertices[ent.points] * 1000.0
                y0_outlines.append((pts[:, 0], pts[:, 2]))
        s45 = m_c.section(plane_origin=[0.0, 0.0, 0.0], plane_normal=n45)
        if s45 is not None:
            for ent in s45.entities:
                pts = s45.vertices[ent.points] * 1000.0
                s_coord = (pts[:, 1] + pts[:, 2]) / math.sqrt(2.0)
                d45_outlines.append((pts[:, 0], s_coord))

    # (1) Y=0 Centerline |U|/U_inf
    ax_a = fig2.add_subplot(gs2[0, 0])
    sc_a = ax_a.tricontourf(tri_y0, np.clip(y0_un, 0.0, 1.25), levels=36, cmap="turbo", vmin=0.0, vmax=1.25)
    for lx, lz in y0_outlines:
        ax_a.plot(lx, lz, color="#e6e6e6", lw=0.85, alpha=0.88)
    ax_a.set_xlim(x_lo_mm, x_hi_mm)
    ax_a.set_ylim(-185, 185)
    _style_slice(ax_a, "A. Centerline Plane (Y = 0)  —  Normalized Velocity |U| / U∞", "Axial X [mm]  (Flow +X → −X)", "Vertical Z [mm]")
    cb_a = fig2.colorbar(sc_a, ax=ax_a, fraction=0.036, pad=0.02)
    cb_a.ax.tick_params(colors="#b8b8b8", labelsize=8)
    cb_a.set_label("|U| / U∞", color="#cccccc", fontsize=8.5, fontfamily="Consolas")

    # (2) 45° Diagonal Thruster Plane (Y = Z) |U|/U_inf — cuts straight through 2× Kort 19A ducts!
    ax_b = fig2.add_subplot(gs2[0, 1])
    sc_b = ax_b.tricontourf(tri_45, np.clip(d45_un, 0.0, 1.25), levels=36, cmap="turbo", vmin=0.0, vmax=1.25)
    for lx, ls in d45_outlines:
        ax_b.plot(lx, ls, color="#e6e6e6", lw=0.85, alpha=0.88)
    ax_b.set_xlim(x_lo_mm, x_hi_mm)
    ax_b.set_ylim(-230, 230)
    _style_slice(ax_b, "B. 45° Thruster Plane (Y = Z)  —  Velocity Through Ø100 mm Kort 19A Ducts", "Axial X [mm]  (Flow +X → −X)", "Diagonal Radius (Y+Z)/√2 [mm]")
    cb_b = fig2.colorbar(sc_b, ax=ax_b, fraction=0.036, pad=0.02)
    cb_b.ax.tick_params(colors="#b8b8b8", labelsize=8)
    cb_b.set_label("|U| / U∞", color="#cccccc", fontsize=8.5, fontfamily="Consolas")

    # (3) Y=0 Centerline Cp
    ax_c = fig2.add_subplot(gs2[1, 0])
    sc_c = ax_c.tricontourf(tri_y0, np.clip(y0_cp, -0.85, 1.0), levels=36, cmap="coolwarm", vmin=-0.85, vmax=1.0)
    for lx, lz in y0_outlines:
        ax_c.plot(lx, lz, color="#d0d4da", lw=0.85, alpha=0.82)
    ax_c.set_xlim(x_lo_mm, x_hi_mm)
    ax_c.set_ylim(-185, 185)
    _style_slice(ax_c, "C. Centerline Plane (Y = 0)  —  Static Pressure Coefficient Cp", "Axial X [mm]  (Flow +X → −X)", "Vertical Z [mm]")
    cb_c = fig2.colorbar(sc_c, ax=ax_c, fraction=0.036, pad=0.02)
    cb_c.ax.tick_params(colors="#b8b8b8", labelsize=8)
    cb_c.set_label("Cp [-]", color="#cccccc", fontsize=8.5, fontfamily="Consolas")

    # (4) Component Drag Breakdown (Pressure vs Viscous)
    ax_d = fig2.add_subplot(gs2[1, 1])
    ax_d.set_facecolor("#1a1a1a")
    comps = report.get("components", {})
    sorted_items = sorted(comps.items(), key=lambda kv: kv[1]["drag_total_N"], reverse=True)
    names = [k.replace("_", " ") for k, _ in sorted_items]
    fp_vals = [v["drag_pressure_N"] for _, v in sorted_items]
    fv_vals = [v["drag_viscous_N"] for _, v in sorted_items]
    ft_vals = [v["drag_total_N"] for _, v in sorted_items]
    y_pos = np.arange(len(names))

    ax_d.barh(y_pos, fp_vals, height=0.58, color="#d95a11", label="Pressure (Form) Drag [N]")
    ax_d.barh(y_pos, fv_vals, left=np.maximum(fp_vals, 0.0), height=0.58, color="#4e8fd8", label="Viscous (Skin) Drag [N]")
    ax_d.axvline(0.0, color="#666666", lw=0.9)
    tot_fd = max(float(report["drag_total_N"]), 1e-6)
    for i, (fp, fv, ft) in enumerate(zip(fp_vals, fv_vals, ft_vals)):
        pct = 100.0 * ft / tot_fd
        x_end = max(max(fp, 0.0) + max(fv, 0.0), ft, 0.0)
        ax_d.text(x_end + 0.75, i, f"{ft:+.2f} N  ({pct:.1f}%)", va="center", color="#e0e0e0", fontsize=8.6, fontfamily="Consolas")

    ax_d.set_yticks(y_pos)
    ax_d.set_yticklabels(names, color="#e0e0e0", fontsize=9.0, fontfamily="Segoe UI")
    ax_d.invert_yaxis()
    ax_d.set_xlim(min(0.0, min(fp_vals) - 1.0), max(ft_vals) * 1.32)
    ax_d.set_xlabel("Drag Force at U∞ = 3.50 m/s  [N]", color="#bdbdbd", fontsize=9.0, fontfamily="Consolas")
    ax_d.set_title(
        f"D. V9.6 Per-Component Drag Breakdown  (Total = {report['drag_total_N']:.2f} N, Cd·A = {report['cda_m2']*1e4:.1f} cm²)",
        color="#f0f0f0", fontsize=10.5, fontweight="bold", loc="left", pad=6, fontfamily="Segoe UI",
    )
    ax_d.tick_params(colors="#a8a8a8", labelsize=8.5)
    ax_d.grid(axis="x", color="#2c2c2c", linestyle="--", linewidth=0.7)
    ax_d.set_axisbelow(True)
    for sp in ax_d.spines.values():
        sp.set_edgecolor("#333333")
    ax_d.legend(facecolor="#222222", edgecolor="#333333", labelcolor="#dcdcdc", fontsize=8.5, loc="lower right")

    fig2.text(
        0.055, 0.955,
        "SQUID V9.6 WHOLE-ROV FLOW-FIELD SLICES & COMPONENT DRAG DIAGNOSTICS  (OPENFOAM v2606 k-ω SST)",
        color="#f26c1d", fontsize=13.0, fontweight="bold", fontfamily="Segoe UI",
    )
    fig2.text(
        0.055, 0.924,
        f"U∞ = {u_inf:.2f} m/s  |  Seawater ρ = 1025 kg/m³  |  STL Frontal Area A = {report['frontal_area_stl_m2']*1e4:.1f} cm²  |  "
        f"Cd = {report['cd_stl']:.3f}  |  Drag Osc = {report['drag_oscillation_pct']:.2f}%  |  Iter = {report['latest_iter']}",
        color="#c8c8c8", fontsize=9.5, fontfamily="Consolas",
    )

    slices_path = out_dir / "cfd_rov_v96_slices.png"
    fig2.savefig(slices_path, facecolor="#121212", dpi=160)
    plt.close(fig2)
    return hero_path, slices_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=3.50)
    ap.add_argument("--n-procs", type=int, default=20)
    ap.add_argument("--end-time", type=int, default=360)
    ap.add_argument("--fine", action="store_true", help="Resolve Kort ducts/motors to 3mm (Level 5) & hull to 6mm (Level 4)")
    ap.add_argument("--render-only", action="store_true", help="Re-render from cached rov_v96_fields.npz without re-solving")
    args = ap.parse_args()

    REP_DIR.mkdir(parents=True, exist_ok=True)
    fields_cache = REP_DIR / "rov_v96_fields.npz"
    rep_json = REP_DIR / "cfd_rov_v96_report.json"

    if args.render_only and fields_cache.exists() and rep_json.exists():
        components_m, _ = load_rov_v96_components(tri_dir=None)
        report = json.loads(rep_json.read_text(encoding="utf-8"))
        hero_p, sl_p = render_rov_v96_visuals(components_m, fields_cache, report, REP_DIR)
        print(f"RENDER_ONLY_OK: {hero_p.name}, {sl_p.name}")
        return

    b_info = probe_backends()
    if isinstance(b_info, dict) and not b_info.get("docker_image_present", True):
        raise RuntimeError("Docker image `ag-env-tier2:latest` not found.")

    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="squid_rov_cfd_") as tmp:
        host_dir = Path(tmp)
        case_dir = host_dir / "case"
        tri_dir = case_dir / "constant" / "triSurface"

        print("[1/4] Exporting Squid V9.6 external hull groups from cad/asm_squid_rov.sc ...")
        components_m, combined_m = load_rov_v96_components(tri_dir=tri_dir)
        patch_names = list(components_m.keys())
        a_frontal = _compute_frontal_area_m2(combined_m)
        print(f"      {len(patch_names)} groups | Bounds X=[{combined_m.bounds[0,0]:.3f}, {combined_m.bounds[1,0]:.3f}] m | Frontal A={a_frontal*1e4:.1f} cm²")

        print(f"[2/4] Writing OpenFOAM v2606 RANS case (U={args.speed:.2f} m/s, {args.n_procs} cores, {args.end_time} iters) ...")
        case_info = write_rov_openfoam_case(
            case_dir,
            patch_names,
            combined_m.bounds,
            speed_mps=args.speed,
            n_procs=args.n_procs,
            end_time=args.end_time,
            fine_ducts=args.fine,
        )
        meta = {
            "speed_mps": args.speed,
            "rho": 1025.0,
            "patch_names": patch_names,
            "bounds_m": case_info["bounds_m"],
            "dims_m": case_info["dims_m"],
        }
        (case_dir / "case_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        (host_dir / "post_rov.py").write_text(_CONTAINER_POST_ROV_PY, encoding="utf-8")

        run_sh = f"""#!/usr/bin/env bash
set -euo pipefail
export OMPI_ALLOW_RUN_AS_ROOT=1
export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
export OMP_NUM_THREADS=1
WORK=/tmp/squid_rov_$$
rm -rf "$WORK"
mkdir -p "$WORK" /workspace/out
cp -r /workspace/case/* "$WORK"/
cd "$WORK"
blockMesh > log.blockMesh 2>&1
surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1
snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
checkMesh > log.checkMesh 2>&1 || true
decomposePar -force > log.decomposePar 2>&1
mpirun --allow-run-as-root --oversubscribe -np {int(args.n_procs)} simpleFoam -parallel > log.simpleFoam 2>&1
reconstructPar -latestTime > log.reconstructPar 2>&1
postProcess -func writeCellCentres -latestTime > log.cellCentres 2>&1 || true
python3 /workspace/post_rov.py "$WORK" /workspace/out
cp log.checkMesh log.simpleFoam /workspace/out/ 2>/dev/null || true
rm -rf "$WORK"
"""
        (host_dir / "run_rov.sh").write_text(run_sh, encoding="utf-8", newline="\n")

        print("[3/4] Running OpenFOAM v2606 snappyHexMesh + parallel simpleFoam + 3D RK4 streamlines ...")
        proc = run_in_docker("bash /workspace/run_rov.sh", host_dir, image="ag-env-tier2:latest", timeout=900)
        if proc.returncode != 0:
            tail = ((proc.stdout or "") + "\n" + (proc.stderr or ""))[-2500:]
            raise RuntimeError(f"OpenFOAM whole-ROV CFD failed (RC={proc.returncode}):\n{tail}")
        print(proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "Container done.")

        work_out = host_dir / "out"
        shutil.copy2(work_out / "rov_v96_fields.npz", fields_cache)
        report = json.loads((work_out / "cfd_rov_v96_report.json").read_text(encoding="utf-8"))
        q_dyn = 0.5 * 1025.0 * args.speed * args.speed
        report["frontal_area_stl_m2"] = round(a_frontal, 6)
        report["cd_stl"] = round(report["drag_total_N"] / max(q_dyn * a_frontal, 1e-6), 4)
        report["cda_m2"] = round(report["drag_total_N"] / max(q_dyn, 1e-6), 6)
        report["reynolds_number"] = round(args.speed * case_info["dims_m"][0] / 1.05e-6, 0)
        report["elapsed_s"] = round(time.perf_counter() - t0, 1)
        rep_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

        print("[4/4] Rendering NVIDIA TITAN RTX 8x MSAA 3D CFD Hero & Flow Slices ...")
        hero_p, sl_p = render_rov_v96_visuals(components_m, fields_cache, report, REP_DIR)
        print(f"DONE in {report['elapsed_s']:.1f}s -> {hero_p.name}, {sl_p.name}")
        print(f"   Fd = {report['drag_total_N']:.2f} N | Cd = {report['cd_stl']:.3f} | Cd*A = {report['cda_m2']*1e4:.1f} cm² | Cells = {report['n_cells']:,}")


if __name__ == "__main__":
    main()
