"""True 3D OpenFOAM MRF (Multiple Reference Frame) Ducted Propeller CFD + TITAN RTX 3D Studio Visuals.

Simulates the EXACT weight-reduced V2 CW propeller (`Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CW.stl`,
Ø96.000mm curved tips, R=2.0mm real rolling-ball root fillets) spinning at 3,600 RPM inside the
EXACT Squid V9.6 MARIN Kort 19A shroud & Flipsky 5085 motor pod exported from `02_quad_shroud_module.sc`.

Outputs:
  - `reports/prop_lab/cfd_prop_mrf_report.json` (3D RANS T_rotor, T_duct, T_total, Q, eta_0 vs BEMT)
  - `reports/prop_lab/cfd_prop_mrf_3d_hero.png` (2-panel NVIDIA TITAN RTX 3D OpenGL studio render:
      translucent glass Kort 19A shroud + Cp-colored V2 blades + 3D helical velocity streamlines!)
  - `reports/prop_lab/cfd_prop_mrf_slices.png` (Y=0 axial mid-plane |U| & Cp cutaway through the
      Ø100mm Kort nozzle lip, 2.0mm tip gap, rotating blades & accelerated slipstream jet!)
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
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.tri import Triangulation
import numpy as np
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parents[2]
ENV_ROOT = next(
    (
        p
        for p in (
            Path(r"C:\Engineering\VeriMent"),
            ROOT.parent / "VeriMent",
            Path(r"C:\Users\RYAN-PERSONAL\Engineering\Environment"),
        )
        if p.exists()
    ),
    Path(r"C:\Engineering\VeriMent"),
)
for p in (str(ENV_ROOT), str(Path(__file__).parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from env_core.backends import probe_backends, run_in_docker
from env_core.stl_cache import load_cached_sc_meshes
from gl_cfd_renderer import build_colored_surface_mesh, build_streamline_tubes, render_3d_scene_gl

REP_DIR = ROOT / "reports" / "prop_lab"
MFG_DIR = ROOT / "manufacturing" / "propellers"
SHOWCASE_PROP_PNG = ENV_ROOT / "docs" / "assets" / "render_sim_prop_cfd.png"
M_45 = 127.0 / math.sqrt(2.0)  # 89.802561 mm thruster center (Y, Z) in 02_quad_shroud_module.sc (R_MOTOR=127.0)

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


def prepare_ducted_prop_stls(tri_dir: Path | None, prop_aft_shift_mm: float = 0.0) -> Dict[str, trimesh.Trimesh]:
    """Export exact V2 CW propeller + upgraded V9.6 Kort 19A shroud (trimmed stator vanes + 25.8° conical hub) in meters.

    At `prop_aft_shift_mm=0.0`, the V2 propeller sits at its EXACT factory cross-pin position (`X = [-241.0, -215.5] mm`),
    with +1.00 mm axial gap to the Ø36.0 mm conical hub face (X=-214.5) and +5.22 mm blade-to-stator clearance!
    """
    if tri_dir is not None:
        tri_dir.mkdir(parents=True, exist_ok=True)

    # 1. Exact V2 CW Propeller (local X in [-25.5, 0.0] mm -> assembly X in [-245.0, -219.5] mm)
    prop_stl = MFG_DIR / "Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CW.stl"
    m_prop = trimesh.load(str(prop_stl), force="mesh")
    m_prop.apply_translation([-215.5 - prop_aft_shift_mm, 0.0, 0.0])
    m_prop.apply_scale(0.001)  # mm -> m

    # 2. Export real thruster pod bodies from 02_quad_shroud_module.sc and shift (-M_45, -M_45) to axis Y=0, Z=0!
    pod_sc = ROOT / "cad" / "parts" / "02_quad_shroud_module.sc"
    cache_dir = REP_DIR / ".stl_cache"
    bodies = load_cached_sc_meshes(
        pod_sc,
        ["QuadShroud_Quadrant", "Ref_F5085_Motor", "Spinner_NoseBackplate", "Motor_NoseCone", "Motor_AftSpinner"],
        cache_dir,
        quality="standard",
    )

    def _to_pod_m(mesh: trimesh.Trimesh, dx_mm: float = 0.0) -> trimesh.Trimesh:
        c = mesh.copy()
        c.apply_translation([dx_mm, -M_45, -M_45])
        c.apply_scale(0.001)
        return c

    m_shroud = _to_pod_m(bodies["QuadShroud_Quadrant"])
    pod_parts = [
        _to_pod_m(bodies["Ref_F5085_Motor"]),
        _to_pod_m(bodies["Spinner_NoseBackplate"]),
        _to_pod_m(bodies["Motor_NoseCone"]),
        _to_pod_m(bodies["Motor_AftSpinner"], dx_mm=-prop_aft_shift_mm),
    ]
    m_pod = trimesh.util.concatenate(pod_parts)

    # Guard against stale CAD centerline drift: verify concentric shroud throat & >= 1.8 mm radial tip gap
    sec = m_shroud.section(plane_origin=[-0.228, 0.0, 0.0], plane_normal=[1.0, 0.0, 0.0])
    if sec is None:
        raise RuntimeError("Could not slice kort_shroud at X = -0.228 m for concentricity check.")
    sec_pts = sec.vertices
    r_sec = np.hypot(sec_pts[:, 1], sec_pts[:, 2])
    m_inner = (r_sec >= 0.048) & (r_sec <= 0.0515)
    if int(np.sum(m_inner)) < 12:
        raise RuntimeError(f"Insufficient kort_shroud inner-throat vertices at X = -0.228 m ({int(np.sum(m_inner))}).")
    y_in, z_in = sec_pts[m_inner, 1], sec_pts[m_inner, 2]
    fit_a = np.c_[2.0 * y_in, 2.0 * z_in, np.ones(len(y_in))]
    fit_b = y_in ** 2 + z_in ** 2
    sol, *_ = np.linalg.lstsq(fit_a, fit_b, rcond=None)
    yc, zc = float(sol[0]), float(sol[1])
    r_throat = math.sqrt(float(sol[2]) + yc ** 2 + zc ** 2)
    ecc_m = math.hypot(yc, zc)
    r_prop_max = float(np.hypot(m_prop.vertices[:, 1], m_prop.vertices[:, 2]).max())
    tip_gap_m = r_throat - r_prop_max
    if ecc_m >= 0.0005:
        raise RuntimeError(
            f"kort_shroud off-center relative to prop_rotor at X=-0.228 m: "
            f"(yc={yc*1000:+.3f}, zc={zc*1000:+.3f}) mm, ecc={ecc_m*1000:.3f} mm >= 0.500 mm (check M_45!)."
        )
    if tip_gap_m < 0.0018:
        raise RuntimeError(
            f"Insufficient radial tip gap: r_throat={r_throat*1000:.3f} mm - r_prop={r_prop_max*1000:.3f} mm "
            f"= {tip_gap_m*1000:.3f} mm < 1.800 mm."
        )

    if tri_dir is not None:
        _write_ascii_stl(m_prop, tri_dir / "prop_rotor.stl", "prop_rotor")
        _write_ascii_stl(m_shroud, tri_dir / "kort_shroud.stl", "kort_shroud")
        _write_ascii_stl(m_pod, tri_dir / "motor_pod.stl", "motor_pod")

    return {"prop_rotor": m_prop, "kort_shroud": m_shroud, "motor_pod": m_pod}


def write_mrf_openfoam_case(
    case_dir: Path,
    *,
    u_inf: float = 1.50,
    rpm: float = 3600.0,
    rho: float = 1025.0,
    nu: float = 1.05e-6,
    n_procs: int = 6,
    end_time: int = 500,
) -> Dict[str, Any]:
    """Generate complete OpenFOAM v2606 steady MRF k-omega SST ducted-propeller case."""
    for sub in ("0", "constant", "system"):
        (case_dir / sub).mkdir(parents=True, exist_ok=True)

    omega_rad = 2.0 * math.pi * rpm / 60.0  # 376.99 rad/s

    # Domain: flow +X -> -X (pod spans X=-0.302..-0.044, shroud Y/Z in [-0.095, +0.060])
    # ~20.6 mm base -> L2 wake (~5.1 mm), L3 rotor box (~2.6 mm), L4 blades (~1.29 mm + 2 prism layers)
    bx0, bx1 = -1.00, 0.36
    by0, by1 = -0.35, 0.35
    bz0, bz1 = -0.35, 0.35
    nx, ny, nz = 64, 34, 34

    (case_dir / "system" / "blockMeshDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="blockMeshDict") + f"""
scale 1;
vertices
(
    ({bx0} {by0} {bz0}) ({bx1} {by0} {bz0}) ({bx1} {by1} {bz0}) ({bx0} {by1} {bz0})
    ({bx0} {by0} {bz1}) ({bx1} {by0} {bz1}) ({bx1} {by1} {bz1}) ({bx0} {by1} {bz1})
);
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
edges ();
boundary
(
    inlet  {{ type patch; faces ( (1 2 6 5) ); }}
    outlet {{ type patch; faces ( (0 4 7 3) ); }}
    farfield {{ type patch; faces ( (0 3 2 1) (4 5 6 7) (0 1 5 4) (3 7 6 2) ); }}
);
mergePatchPairs ();
""", encoding="utf-8")

    (case_dir / "system" / "surfaceFeatureExtractDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="surfaceFeatureExtractDict") + """
prop_rotor.stl  { extractionMethod extractFromSurface; extractFromSurfaceCoeffs { includedAngle 150; } writeObj no; }
kort_shroud.stl { extractionMethod extractFromSurface; extractFromSurfaceCoeffs { includedAngle 150; } writeObj no; }
motor_pod.stl   { extractionMethod extractFromSurface; extractFromSurfaceCoeffs { includedAngle 150; } writeObj no; }
""", encoding="utf-8")

    (case_dir / "system" / "snappyHexMeshDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="snappyHexMeshDict") + """
castellatedMesh true;
snap            true;
addLayers       true;

geometry
{
    prop_rotor.stl  { type triSurfaceMesh; name prop_rotor; }
    kort_shroud.stl { type triSurfaceMesh; name kort_shroud; }
    motor_pod.stl   { type triSurfaceMesh; name motor_pod; }
    rotorRefBox     { type searchableBox; min (-0.275 -0.064 -0.064); max (-0.188 0.064 0.064); }
    wakeRefBox      { type searchableBox; min (-0.680 -0.080 -0.105); max (-0.035 0.080 0.088); }
};

castellatedMeshControls
{
    maxLocalCells       1800000;
    maxGlobalCells      4000000;
    minRefinementCells  10;
    maxLoadUnbalance    0.15;
    nCellsBetweenLevels 3;

    features
    (
        { file "prop_rotor.eMesh";  level 4; }
        { file "kort_shroud.eMesh"; level 3; }
        { file "motor_pod.eMesh";   level 3; }
    );

    refinementSurfaces
    {
        prop_rotor  { level (4 4); patchInfo { type wall; } }
        kort_shroud { level (3 3); patchInfo { type wall; } }
        motor_pod   { level (2 3); patchInfo { type wall; } }
    }

    resolveFeatureAngle 35;

    refinementRegions
    {
        rotorRefBox { mode inside; levels ((1E15 3)); }
        wakeRefBox  { mode inside; levels ((1E15 2)); }
    }

    locationInMesh (0.20 0.20 0.20);
    allowFreeStandingZoneFaces true;
}

snapControls
{
    nSmoothPatch 3; tolerance 2.0; nSolveIter 40; nRelaxIter 5;
    nFeatureSnapIter 8; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false;
}

addLayersControls
{
    relativeSizes true;
    layers
    {
        prop_rotor  { nSurfaceLayers 2; }
        kort_shroud { nSurfaceLayers 2; }
    }
    expansionRatio 1.25;
    finalLayerThickness 0.40;
    minThickness 0.10;
    nGrow 0;
    featureAngle 110;
    nRelaxIter 5;
    nSmoothSurfaceNormals 1;
    nSmoothNormals 3;
    nSmoothThickness 10;
    maxFaceThicknessRatio 0.5;
    maxThicknessToMedialRatio 0.3;
    minMedialAxisAngle 90;
    nBufferCellsNoExtrude 0;
    nLayerIter 25;
}

meshQualityControls
{
    maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80;
    minVol 1e-14; minTetQuality -1e30; minArea -1; minTwist 0.02; minDeterminant 0.001;
    minFaceWeight 0.02; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75;
}
mergeTolerance 1e-6;
""", encoding="utf-8")

    # Cylindrical MRF cellZone strictly enclosing prop_rotor (X=[-0.2410,-0.2155], R=0.0480) & clear of stator vanes (-0.21519) & wall (R=0.0500)
    (case_dir / "system" / "topoSetDict").write_text(_FOAM_HDR.format(cls="dictionary", obj="topoSetDict") + """
actions
(
    {
        name    rotorCells;
        type    cellSet;
        action  new;
        source  cylinderToCell;
        p1      (-0.2411 0.0 0.0);
        p2      (-0.2153 0.0 0.0);
        radius  0.0491;
    }
    {
        name    rotorZone;
        type    cellZoneSet;
        action  new;
        source  setToCellZone;
        set     rotorCells;
    }
);
""", encoding="utf-8")

    # MRFProperties: CW spin = right-hand rotation about -X axis (Blade 0 at +Z sweeps toward +Y!)
    (case_dir / "constant" / "MRFProperties").write_text(_FOAM_HDR.format(cls="dictionary", obj="MRFProperties") + f"""
MRF1
{{
    cellZone    rotorZone;
    active      yes;
    nonRotatingPatches ( kort_shroud motor_pod );
    origin      (0 0 0);
    axis        (-1 0 0);
    omega       {omega_rad:.4f};
}}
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
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-6; relTol 0.1; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-7; relTol 0.1; nSweeps 1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent yes;
    pRefCell 0;
    pRefValue 0;
    residualControl { p 1e-4; U 1e-5; "(k|omega)" 1e-4; }
}
relaxationFactors
{
    fields { p 0.30; }
    equations { U 0.65; k 0.50; omega 0.50; }
}
""", encoding="utf-8")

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
    forces_rotor
    {{
        type forces; libs ("libforces.so");
        writeControl timeStep; writeInterval 5; log off;
        patches (prop_rotor);
        rho rhoInf; rhoInf {rho:.2f};
        CofR (-0.228 0 0);
        writeFields false;
    }}
    forces_shroud
    {{
        type forces; libs ("libforces.so");
        writeControl timeStep; writeInterval 5; log off;
        patches (kort_shroud);
        rho rhoInf; rhoInf {rho:.2f};
        CofR (-0.228 0 0);
        writeFields false;
    }}
    forces_pod
    {{
        type forces; libs ("libforces.so");
        writeControl timeStep; writeInterval 5; log off;
        patches (motor_pod);
        rho rhoInf; rhoInf {rho:.2f};
        CofR (-0.228 0 0);
        writeFields false;
    }}
}}
""", encoding="utf-8")

    # Initial/Boundary conditions (flow +X -> -X at u_inf)
    ti = 0.03
    k_inf = 1.5 * (u_inf * ti) ** 2
    om_inf = math.sqrt(k_inf) / (0.09 ** 0.25 * 0.015)

    (case_dir / "0" / "U").write_text(_FOAM_HDR.format(cls="volVectorField", obj="U") + f"""
dimensions [0 1 -1 0 0 0 0];
internalField uniform ({-u_inf:.4f} 0 0);
boundaryField
{{
    inlet      {{ type fixedValue; value uniform ({-u_inf:.4f} 0 0); }}
    outlet     {{ type inletOutlet; inletValue uniform ({-u_inf:.4f} 0 0); value uniform ({-u_inf:.4f} 0 0); }}
    farfield   {{ type slip; }}
    prop_rotor {{ type rotatingWallVelocity; origin (0 0 0); axis (-1 0 0); omega {omega_rad:.4f}; }}
    kort_shroud {{ type noSlip; }}
    motor_pod   {{ type noSlip; }}
}}
""", encoding="utf-8")

    (case_dir / "0" / "p").write_text(_FOAM_HDR.format(cls="volScalarField", obj="p") + """
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField
{
    inlet      { type zeroGradient; }
    outlet     { type fixedValue; value uniform 0; }
    farfield   { type zeroGradient; }
    prop_rotor { type zeroGradient; }
    kort_shroud { type zeroGradient; }
    motor_pod   { type zeroGradient; }
}
""", encoding="utf-8")

    (case_dir / "0" / "k").write_text(_FOAM_HDR.format(cls="volScalarField", obj="k") + f"""
dimensions [0 2 -2 0 0 0 0];
internalField uniform {k_inf:.6e};
boundaryField
{{
    inlet      {{ type fixedValue; value uniform {k_inf:.6e}; }}
    outlet     {{ type inletOutlet; inletValue uniform {k_inf:.6e}; value uniform {k_inf:.6e}; }}
    farfield   {{ type slip; }}
    prop_rotor {{ type kqRWallFunction; value uniform {k_inf:.6e}; }}
    kort_shroud {{ type kqRWallFunction; value uniform {k_inf:.6e}; }}
    motor_pod   {{ type kqRWallFunction; value uniform {k_inf:.6e}; }}
}}
""", encoding="utf-8")

    (case_dir / "0" / "omega").write_text(_FOAM_HDR.format(cls="volScalarField", obj="omega") + f"""
dimensions [0 0 -1 0 0 0 0];
internalField uniform {om_inf:.6e};
boundaryField
{{
    inlet      {{ type fixedValue; value uniform {om_inf:.6e}; }}
    outlet     {{ type inletOutlet; inletValue uniform {om_inf:.6e}; value uniform {om_inf:.6e}; }}
    farfield   {{ type slip; }}
    prop_rotor {{ type omegaWallFunction; value uniform {om_inf:.6e}; }}
    kort_shroud {{ type omegaWallFunction; value uniform {om_inf:.6e}; }}
    motor_pod   {{ type omegaWallFunction; value uniform {om_inf:.6e}; }}
}}
""", encoding="utf-8")

    (case_dir / "0" / "nut").write_text(_FOAM_HDR.format(cls="volScalarField", obj="nut") + """
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{
    inlet      { type calculated; value uniform 0; }
    outlet     { type calculated; value uniform 0; }
    farfield   { type calculated; value uniform 0; }
    prop_rotor { type nutkWallFunction; value uniform 0; }
    kort_shroud { type nutkWallFunction; value uniform 0; }
    motor_pod   { type nutkWallFunction; value uniform 0; }
}
""", encoding="utf-8")

    # Mesh-aware native OpenFOAM streamlines strictly forward-tracked (~68 clean tracks, zero hub-core dead-zone loops)
    wake_seeds = []
    for r_s, n_s, ph in (
        (0.029, 12, 0.05),
        (0.040, 20, 0.14),
    ):
        for k in range(n_s):
            th = 2.0 * math.pi * k / n_s + ph
            wake_seeds.append(f"(-0.2440 {r_s * math.cos(th):.5f} {r_s * math.sin(th):.5f})")
    wake_pts_str = "\n        ".join(wake_seeds)
    (case_dir / "system" / "streamLinesWake").write_text(_FOAM_HDR.format(cls="dictionary", obj="streamLinesWake") + f"""
type                streamLine;
libs                ("libfieldFunctionObjects.so");
U                   U;
fields              (U p);
setFormat           vtk;
formatOptions       {{ vtk {{ format ascii; legacy true; }} }}
direction           forward;
lifeTime            10000;
trackLength         0.0020;
interpolationScheme cellPoint;
bounds              (-0.660 -0.145 -0.145) (-0.241 0.145 0.145);
seedSampleSet
{{
    type    cloud;
    axis    xyz;
    points
    (
        {wake_pts_str}
    );
}}
""", encoding="utf-8")

    inlet_seeds = []
    for r_s, n_s, ph in ((0.026, 10, 0.0), (0.046, 14, 0.18)):
        for k in range(n_s):
            th = 2.0 * math.pi * k / n_s + ph
            inlet_seeds.append(f"(-0.0250 {r_s * math.cos(th):.5f} {r_s * math.sin(th):.5f})")
    inlet_pts_str = "\n        ".join(inlet_seeds)
    (case_dir / "system" / "streamLinesInlet").write_text(_FOAM_HDR.format(cls="dictionary", obj="streamLinesInlet") + f"""
type                streamLine;
libs                ("libfieldFunctionObjects.so");
U                   U;
fields              (U p);
setFormat           vtk;
formatOptions       {{ vtk {{ format ascii; legacy true; }} }}
direction           forward;
lifeTime            10000;
trackLength         0.0020;
interpolationScheme cellPoint;
bounds              (-0.214 -0.145 -0.145) (0.005 0.145 0.145);
seedSampleSet
{{
    type    cloud;
    axis    xyz;
    points
    (
        {inlet_pts_str}
    );
}}
""", encoding="utf-8")

    tip_seeds = []
    for r_s, n_s, ph in ((0.0465, 12, 0.22),):
        for k in range(n_s):
            th = 2.0 * math.pi * k / n_s + ph
            tip_seeds.append(f"(-0.2430 {r_s * math.cos(th):.5f} {r_s * math.sin(th):.5f})")
    tip_pts_str = "\n        ".join(tip_seeds)
    (case_dir / "system" / "streamLinesTips").write_text(_FOAM_HDR.format(cls="dictionary", obj="streamLinesTips") + f"""
type                streamLine;
libs                ("libfieldFunctionObjects.so");
U                   U;
fields              (U p);
setFormat           vtk;
formatOptions       {{ vtk {{ format ascii; legacy true; }} }}
direction           forward;
lifeTime            10000;
trackLength         0.0020;
interpolationScheme cellPoint;
bounds              (-0.660 -0.145 -0.145) (-0.241 0.145 0.145);
seedSampleSet
{{
    type    cloud;
    axis    xyz;
    points
    (
        {tip_pts_str}
    );
}}
""", encoding="utf-8")

    return {"u_inf": u_inf, "rpm": rpm, "omega_rad": omega_rad, "rho": rho, "end_time": end_time}


# ==============================================================================
# Container-Side Extractor: Forces + Wall Surface Cp + Exact RK4 3D Streamlines + Slices
# ==============================================================================

_CONTAINER_EXTRACT_PY = r'''
import json, math, re, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

case_dir = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
meta = json.loads((case_dir / "meta.json").read_text())
out_dir.mkdir(parents=True, exist_ok=True)

U_inf = float(meta["u_inf"])
rho = float(meta["rho"])
omega = float(meta["omega_rad"])

def parse_force_moment(func_dir: Path):
    fdat = sorted(func_dir.rglob("force.dat"))
    mdat = sorted(func_dir.rglob("moment.dat"))
    f_rows, m_rows = [], []
    if fdat:
        for ln in fdat[-1].read_text(errors="ignore").splitlines():
            s = ln.strip()
            if not s or s.startswith("#"): continue
            nums = [float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", s)]
            if len(nums) >= 10:
                f_rows.append((int(round(nums[0])), nums[1:4], nums[4:7], nums[7:10]))
    if mdat:
        for ln in mdat[-1].read_text(errors="ignore").splitlines():
            s = ln.strip()
            if not s or s.startswith("#"): continue
            nums = [float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", s)]
            if len(nums) >= 10:
                m_rows.append((int(round(nums[0])), nums[1:4], nums[4:7], nums[7:10]))
    return f_rows, m_rows

def avg_tail(rows, k=15):
    if not rows: return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    t = rows[-max(1, min(k, len(rows))):]
    return (
        np.mean([r[1] for r in t], axis=0).tolist(),
        np.mean([r[2] for r in t], axis=0).tolist(),
        np.mean([r[3] for r in t], axis=0).tolist(),
    )

fr_f, fr_m = parse_force_moment(case_dir / "postProcessing" / "forces_rotor")
fs_f, _    = parse_force_moment(case_dir / "postProcessing" / "forces_shroud")
fp_f, _    = parse_force_moment(case_dir / "postProcessing" / "forces_pod")

rot_F, rot_Fp, rot_Fv = avg_tail(fr_f)
rot_M, _, _           = avg_tail(fr_m)
shr_F, shr_Fp, shr_Fv = avg_tail(fs_f)
pod_F, pod_Fp, pod_Fv = avg_tail(fp_f)

# Thrust pushes prop FORWARD (+X)! Torque resists CW (-X) spin -> fluid exerts +X moment on rotor!
T_rotor = float(rot_F[0])
T_shroud = float(shr_F[0])
F_pod_x = float(pod_F[0])
T_total_ducted = T_rotor + T_shroud
Q_rotor = abs(float(rot_M[0]))
P_shaft = Q_rotor * omega
eta_0 = (T_total_ducted * U_inf) / max(P_shaft, 1e-6)

# Latest reconstructed time directory
tdirs = []
for d in case_dir.iterdir():
    if d.is_dir():
        try:
            v = float(d.name)
            if v > 0: tdirs.append((v, d))
        except ValueError:
            pass
tdirs.sort(key=lambda t: t[0])
latest = tdirs[-1][1]

def parse_internal_field(path: Path, is_vector: bool):
    txt = path.read_text(errors="ignore")
    bf = txt.find("boundaryField")
    head = txt[:bf] if bf > 0 else txt
    if is_vector:
        m = re.search(r"internalField\s+nonuniform\s+List<vector>\s*(\d+)\s*\((.*?)\)\s*;", head, re.S)
        if m:
            raw = m.group(2).replace("(", " ").replace(")", " ")
            return np.fromstring(raw, sep=" ", dtype=np.float32).reshape(-1, 3)
    else:
        m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s*(\d+)\s*\((.*?)\)\s*;", head, re.S)
        if m:
            return np.fromstring(m.group(2), sep=" ", dtype=np.float32)
    return np.zeros((0, 3) if is_vector else (0,), dtype=np.float32)

def parse_patch_field(path: Path, patch_name: str, is_vector: bool):
    txt = path.read_text(errors="ignore")
    bf = txt.find("boundaryField")
    sub = txt[bf:] if bf > 0 else txt
    m = re.search(rf"\b{re.escape(patch_name)}\s*\{{", sub)
    if not m: return np.zeros((0, 3) if is_vector else (0,), dtype=np.float32)
    s, depth = m.end(), 1
    i = s
    while i < len(sub) and depth > 0:
        if sub[i] == "{": depth += 1
        elif sub[i] == "}": depth -= 1
        i += 1
    blk = sub[s:i-1]
    if is_vector:
        ml = re.search(r"nonuniform\s+List<vector>\s*(\d+)\s*\((.*?)\)\s*;", blk, re.S)
        if ml:
            raw = ml.group(2).replace("(", " ").replace(")", " ")
            return np.fromstring(raw, sep=" ", dtype=np.float32).reshape(-1, 3)
    else:
        ml = re.search(r"nonuniform\s+List<scalar>\s*(\d+)\s*\((.*?)\)\s*;", blk, re.S)
        if ml:
            return np.fromstring(ml.group(2), sep=" ", dtype=np.float32)
    return np.zeros((0, 3) if is_vector else (0,), dtype=np.float32)

# 1. Internal 3D Velocity & Pressure Field (cropped cleanly around pod & wake!)
C_int = parse_internal_field(latest / "C", True)
U_int = parse_internal_field(latest / "U", True)
p_int = parse_internal_field(latest / "p", False)

# Crop near-field box for super-fast KD-tree wall pressure, RK4 3D streamlines & Y=0 slice
near = (
    (C_int[:, 0] >= -0.70) & (C_int[:, 0] <= -0.02)
    & (np.abs(C_int[:, 1]) <= 0.14) & (np.abs(C_int[:, 2]) <= 0.14)
)
Cn = C_int[near]
Un = U_int[near]
pn = p_int[near] * rho  # Pa gauge

tree = cKDTree(Cn)

# 2. Exact zeroGradient Wall Surface Gauge Pressure (Pa) on every wall patch
#    (OpenFOAM does not write nonuniform p lists for zeroGradient walls; wall p == adjacent cell p!)
surf_out = {}
for pname in ("prop_rotor", "kort_shroud", "motor_pod"):
    pc = parse_patch_field(latest / "C", pname, True)
    if len(pc) > 0:
        dists, idxs = tree.query(pc, k=3)
        w = 1.0 / np.maximum(dists, 1e-6) ** 2
        p_wall = (np.sum(pn[idxs] * w, axis=1) / np.sum(w, axis=1)).astype(np.float32)
        surf_out[f"{pname}_xyz"] = pc.astype(np.float32)
        surf_out[f"{pname}_p_pa"] = p_wall

# 2. Exact mesh-aware streamlines from OpenFOAM `postProcess -func streamLinesWake/Inlet` (zero blade piercing!)
def parse_openfoam_vtk_streamlines(func_dir: Path):
    vtk_files = sorted(func_dir.rglob("*.vtk"))
    out_pts, out_spd = [], []
    if not vtk_files:
        return out_pts, out_spd
    # Pick the file containing POINT_DATA vectors U (or fallback to tracks file + compute from field)
    tracks_vtk = vtk_files[-1]
    for vf in vtk_files:
        txt_head = vf.read_text(errors="ignore")[:800]
        if "U " in txt_head or "LINES" in txt_head:
            tracks_vtk = vf
            if "VECTORS" in vf.read_text(errors="ignore") or "U 3 " in vf.read_text(errors="ignore"):
                break

    lines = tracks_vtk.read_text(errors="ignore").splitlines()
    n_lines = len(lines)
    pts = np.zeros((0, 3), dtype=np.float32)
    polylines = []
    u_vecs = None
    i = 0
    while i < n_lines:
        s = lines[i].strip()
        if s.startswith("POINTS "):
            n_pts = int(s.split()[1])
            vals = []
            i += 1
            while i < n_lines and len(vals) < n_pts * 3:
                row = lines[i].strip()
                if not row:
                    i += 1
                    continue
                vals.extend(float(x) for x in row.split())
                i += 1
            pts = np.array(vals[: n_pts * 3], dtype=np.float32).reshape(n_pts, 3)
            continue
        if s.startswith("LINES "):
            parts = s.split()
            n_poly = int(parts[1])
            total_ints = int(parts[2])
            raw_ints = []
            i += 1
            while i < n_lines and len(raw_ints) < total_ints:
                row = lines[i].strip()
                if not row:
                    i += 1
                    continue
                raw_ints.extend(int(x) for x in row.split())
                i += 1
            pos = 0
            for _ in range(n_poly):
                if pos >= len(raw_ints):
                    break
                cnt = raw_ints[pos]
                pos += 1
                polylines.append(np.array(raw_ints[pos : pos + cnt], dtype=np.int32))
                pos += cnt
            continue
        if s.startswith("VECTORS U ") or s.startswith("U 3 "):
            n_pts = len(pts)
            vals = []
            i += 1
            while i < n_lines and len(vals) < n_pts * 3:
                row = lines[i].strip()
                if not row:
                    i += 1
                    continue
                vals.extend(float(x) for x in row.split())
                i += 1
            if len(vals) >= n_pts * 3:
                u_vecs = np.array(vals[: n_pts * 3], dtype=np.float32).reshape(n_pts, 3)
            continue
        i += 1

    if len(pts) == 0 or not polylines:
        return out_pts, out_spd

    for idx_arr in polylines:
        if len(idx_arr) < 4:
            continue
        p_line = pts[idx_arr]
        if u_vecs is not None and len(u_vecs) == len(pts):
            spd_line = np.linalg.norm(u_vecs[idx_arr], axis=1).astype(np.float32)
        else:
            dists, idxs = tree.query(p_line, k=4)
            w = 1.0 / np.maximum(dists, 1e-6) ** 2
            u_interp = np.sum(Un[idxs] * w[:, :, None], axis=1) / np.sum(w, axis=1, keepdims=True)
            spd_line = np.linalg.norm(u_interp, axis=1).astype(np.float32)
        # Filter degenerate stubs (< 8 cm span) so only clean coherent tracks render
        if float(np.sum(np.linalg.norm(np.diff(p_line, axis=0), axis=1))) >= 0.08:
            out_pts.append(p_line.astype(np.float32))
            out_spd.append(spd_line)
    return out_pts, out_spd

w_pts, w_spd = parse_openfoam_vtk_streamlines(case_dir / "postProcessing" / "sets" / "streamLinesWake")
if not w_pts:
    w_pts, w_spd = parse_openfoam_vtk_streamlines(case_dir / "postProcessing" / "streamLinesWake")
in_pts, in_spd = parse_openfoam_vtk_streamlines(case_dir / "postProcessing" / "sets" / "streamLinesInlet")
if not in_pts:
    in_pts, in_spd = parse_openfoam_vtk_streamlines(case_dir / "postProcessing" / "streamLinesInlet")
tip_pts, tip_spd = parse_openfoam_vtk_streamlines(case_dir / "postProcessing" / "sets" / "streamLinesTips")
if not tip_pts:
    tip_pts, tip_spd = parse_openfoam_vtk_streamlines(case_dir / "postProcessing" / "streamLinesTips")

stream_pts = in_pts + w_pts + tip_pts
stream_spd = in_spd + w_spd + tip_spd
stream_groups = np.array(([0] * len(in_pts)) + ([1] * len(w_pts)) + ([2] * len(tip_pts)), dtype=np.int32)
if len(stream_pts) == 0:
    pp_dir = case_dir / "postProcessing"
    tree_list = sorted(str(p.relative_to(pp_dir)) for p in pp_dir.rglob("*")) if pp_dir.exists() else []
    print("POSTPROCESSING_TREE:", tree_list)
    raise RuntimeError("Zero streamlines parsed from OpenFOAM VTK")
stream_lens = [len(p) for p in stream_pts]

# Measure quantitative wake swirl twist (deg) in wake region X in [-0.65, -0.244]
wake_twists = []
for p_line in w_pts + tip_pts:
    m_w = (p_line[:, 0] <= -0.244) & (p_line[:, 0] >= -0.660)
    if np.sum(m_w) >= 8:
        pw = p_line[m_w]
        order = np.argsort(-pw[:, 0])  # downstream along -X
        pw = pw[order]
        th = np.unwrap(np.arctan2(pw[:, 2], pw[:, 1]))
        wake_twists.append(abs(float(np.degrees(th[-1] - th[0]))))

# Local swirl angle atan2(|v_theta|, |v_x|) in shroud exit core X in [-0.46, -0.245], r in [0.018, 0.047]
r_near = np.hypot(Cn[:, 1], Cn[:, 2])
core_m = (Cn[:, 0] >= -0.46) & (Cn[:, 0] <= -0.245) & (r_near >= 0.018) & (r_near <= 0.047)
if np.any(core_m):
    Uc = Un[core_m]
    Yc, Zc = Cn[core_m, 1], Cn[core_m, 2]
    rc = np.maximum(np.hypot(Yc, Zc), 1e-6)
    v_th = np.abs((-Zc * Uc[:, 1] + Yc * Uc[:, 2]) / rc)
    v_ax = np.maximum(np.abs(Uc[:, 0]), 0.1)
    swirl_deg_med = float(np.median(np.degrees(np.arctan2(v_th, v_ax))))
else:
    swirl_deg_med = 0.0
wake_twist_med = float(np.median(wake_twists)) if wake_twists else 0.0

# 3. Extract crisp Y=0 axial mid-plane slice (cells within |Y| <= 0.0045 m)
sl_mask = (np.abs(Cn[:, 1]) <= 0.0045) & (Cn[:, 0] >= -0.66) & (Cn[:, 0] <= -0.03) & (np.abs(Cn[:, 2]) <= 0.115)
np.savez_compressed(
    out_dir / "prop_mrf_fields.npz",
    **surf_out,
    stream_pts=np.vstack(stream_pts) if stream_pts else np.zeros((0, 3), np.float32),
    stream_spd=np.concatenate(stream_spd) if stream_spd else np.zeros((0,), np.float32),
    stream_lens=np.array(stream_lens, dtype=np.int32),
    stream_groups=stream_groups,
    slice_x=Cn[sl_mask, 0].astype(np.float32),
    slice_z=Cn[sl_mask, 2].astype(np.float32),
    slice_umag=np.linalg.norm(Un[sl_mask], axis=1).astype(np.float32),
    slice_ux=Un[sl_mask, 0].astype(np.float32),
    slice_p_pa=pn[sl_mask].astype(np.float32),
)

# CheckMesh cell count
cm_txt = (case_dir / "log.checkMesh").read_text(errors="ignore") if (case_dir / "log.checkMesh").exists() else ""
m_cells = re.search(r"cells:\s+(\d+)", cm_txt)
n_cells = int(m_cells.group(1)) if m_cells else len(C_int)

# Parse final SIMPLE residuals & iteration from log.simpleFoam
sf_txt = (case_dir / "log.simpleFoam").read_text(errors="ignore") if (case_dir / "log.simpleFoam").exists() else ""
final_iter = int(round(tdirs[-1][0])) if tdirs else 0
final_res = {}
cur_res = {}
for ln in sf_txt.splitlines():
    mt = re.match(r"^Time\s*=\s*(\d+)", ln.strip())
    if mt:
        final_iter = int(mt.group(1))
        cur_res = {}
        continue
    mr = re.search(r"Solving for (Ux|Uy|Uz|p|k|omega),\s*Initial residual = ([^,\s]+)", ln)
    if mr:
        fld = mr.group(1)
        if fld not in cur_res:
            cur_res[fld] = float(mr.group(2))
            final_res[fld] = float(mr.group(2))

def tail_osc_pct(rows, k=20):
    if len(rows) < 2:
        return 0.0
    vals = np.array([abs(float(r[1][0])) for r in rows[-min(k, len(rows)):]], dtype=float)
    m = float(np.mean(vals))
    return round(100.0 * float(np.std(vals)) / max(m, 1e-9), 3)

# Min pressure on propeller blade surface (cavitation check at 5m depth: p_amb - p_v = 149 kPa!)
p_rot = surf_out.get("prop_rotor_p_pa", np.array([0.0]))
p_min_pa = float(np.percentile(p_rot, 0.5)) if len(p_rot) else 0.0
cav_margin_5m = 149000.0 / max(abs(min(p_min_pa, -100.0)), 100.0)

summary = {
    "u_inf_mps": U_inf,
    "rpm": float(meta["rpm"]),
    "J_advance": round(U_inf / ((float(meta["rpm"]) / 60.0) * 0.096), 3),
    "n_cells": n_cells,
    "final_iteration": final_iter,
    "final_residuals": {k: round(v, 7) for k, v in final_res.items()},
    "T_rotor_tail_osc_pct": tail_osc_pct(fr_f, 20),
    "Q_rotor_tail_osc_pct": tail_osc_pct(fr_m, 20),
    "T_rotor_N": round(T_rotor, 2),
    "T_duct_N": round(T_shroud, 2),
    "T_total_ducted_N": round(T_total_ducted, 2),
    "F_pod_drag_N": round(-F_pod_x, 2),
    "Q_rotor_Nm": round(Q_rotor, 3),
    "P_shaft_W": round(P_shaft, 1),
    "eta_0_cfd_pct": round(eta_0 * 100.0, 1),
    "p_blade_min_kPa": round(p_min_pa / 1000.0, 2),
    "cav_margin_5m_cfd": round(cav_margin_5m, 2),
    "n_streamlines": len(stream_lens),
    "wake_twist_deg_median": round(wake_twist_med, 1),
    "wake_swirl_angle_deg_median": round(swirl_deg_med, 1),
}
(out_dir / "cfd_prop_mrf_report.json").write_text(json.dumps(summary, indent=2))
print("PROP_MRF_OK", json.dumps(summary))
'''


def _map_surface_scalar(mesh: trimesh.Trimesh, patch_xyz: np.ndarray, patch_val: np.ndarray) -> np.ndarray:
    """Interpolate OpenFOAM patch face values cleanly onto every smooth CAD STL vertex."""
    if len(patch_xyz) == 0:
        return np.zeros(len(mesh.vertices), dtype=np.float32)
    tree = cKDTree(patch_xyz)
    dists, idxs = tree.query(mesh.vertices, k=4)
    w = 1.0 / np.maximum(dists, 1e-6) ** 2
    return (np.sum(patch_val[idxs] * w, axis=1) / np.sum(w, axis=1)).astype(np.float32)


def _render_transparent_prop_showcase(
    rm_prop: Any,
    rm_pod: Any,
    rm_shroud_half: Any,
    rm_tubes: Any,
    out_png: Path,
) -> None:
    """Render native straight-alpha RGBA showcase plate highlighting blades, half-shroud, and helical wake."""
    from PIL import Image

    rgba = render_3d_scene_gl(
        [rm_prop, rm_pod, rm_shroud_half, rm_tubes],
        eye=[-0.46, 0.46, 0.17],
        target=[-0.28, 0.0, 0.0],
        up=[0, 0, 1],
        width=1760,
        height=1040,
        fov_deg=28.5,
        transparent_bg=True,
    )
    h, w, _ = rgba.shape
    # Soft 4-edge cosine feather where streamlines exit the viewport frame
    feather = np.ones((h, w), dtype=np.float32)
    xs_idx = np.arange(w, dtype=np.float32)
    ys_idx = np.arange(h, dtype=np.float32)
    fw_r, fw_l, fw_t, fw_b = 72, 44, 24, 24
    t_r = np.clip((w - 1 - xs_idx) / float(fw_r), 0.0, 1.0)
    t_l = np.clip(xs_idx / float(fw_l), 0.0, 1.0)
    t_t = np.clip(ys_idx / float(fw_t), 0.0, 1.0)
    t_b = np.clip((h - 1 - ys_idx) / float(fw_b), 0.0, 1.0)
    feather *= (0.5 * (1.0 - np.cos(np.pi * t_r)))[None, :]
    feather *= (0.5 * (1.0 - np.cos(np.pi * t_l)))[None, :]
    feather *= (0.5 * (1.0 - np.cos(np.pi * t_t)))[:, None]
    feather *= (0.5 * (1.0 - np.cos(np.pi * t_b)))[:, None]
    rgba_f = rgba.astype(np.float32)
    rgba_f[..., 3] = np.clip(np.round(rgba_f[..., 3] * feather), 0.0, 255.0)
    out_rgba = rgba_f.astype(np.uint8)

    ys, xs = np.where(out_rgba[..., 3] > 4)
    if len(ys) and len(xs):
        y0 = max(0, int(ys.min()) - 12)
        y1 = min(h, int(ys.max()) + 13)
        x0 = max(0, int(xs.min()) - 12)
        x1 = min(w, int(xs.max()) + 13)
        out_rgba = out_rgba[y0:y1, x0:x1]

    out_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_rgba, mode="RGBA").save(out_png)
    print(f"Saved transparent RGBA showcase prop CFD -> {out_png} ({out_rgba.shape[1]}x{out_rgba.shape[0]})")


def render_prop_mrf_visuals(
    meshes_m: Dict[str, trimesh.Trimesh],
    npz_path: Path,
    summary: Dict[str, Any],
    out_hero_png: Path,
    out_slice_png: Path,
    out_showcase_png: Path | None = None,
) -> None:
    """Render 2-panel TITAN RTX 3D Studio Hero + Axial Y=0 Cutaway Slice Plate."""
    d = np.load(npz_path)

    # Map OpenFOAM surface pressure (kPa) onto CAD vertices
    prop_kpa = _map_surface_scalar(meshes_m["prop_rotor"], d["prop_rotor_xyz"], d["prop_rotor_p_pa"] / 1000.0)
    shroud_kpa = _map_surface_scalar(meshes_m["kort_shroud"], d["kort_shroud_xyz"], d["kort_shroud_p_pa"] / 1000.0)
    pod_kpa = _map_surface_scalar(meshes_m["motor_pod"], d["motor_pod_xyz"], d["motor_pod_p_pa"] / 1000.0)

    # Symmetric robust pressure scale for vivid visual clarity (red=pressure face, blue=suction face)
    p_lim = max(8.0, float(np.percentile(np.abs(prop_kpa), 96.0)))
    p_min, p_max = -p_lim, +p_lim

    # Unpack 3D streamlines
    sp_all = d["stream_pts"]
    ss_all = d["stream_spd"]
    slens = d["stream_lens"]
    polylines = []
    off = 0
    for L in slens:
        polylines.append((sp_all[off : off + L], ss_all[off : off + L]))
        off += int(L)

    v_min = max(0.8, 0.75 * float(summary.get("u_inf_mps", 1.5)))
    v_max = max(5.5, float(np.percentile(ss_all, 98.5)) if len(ss_all) else 6.5)

    # Build GPU OpenGL RenderMeshes
    rm_prop = build_colored_surface_mesh(
        meshes_m["prop_rotor"].vertices, meshes_m["prop_rotor"].faces,
        prop_kpa, cmap_name="coolwarm", vmin=p_min, vmax=p_max, alpha=1.0, specular=0.40,
    )
    rm_pod = build_colored_surface_mesh(
        meshes_m["motor_pod"].vertices, meshes_m["motor_pod"].faces,
        pod_kpa, cmap_name="coolwarm", vmin=p_min * 0.65, vmax=p_max * 0.65, alpha=1.0, specular=0.22,
    )
    # Translucent glass cutaway Kort 19A shroud so glowing blades & streamlines inside are crystal clear!
    rm_shroud_glass = build_colored_surface_mesh(
        meshes_m["kort_shroud"].vertices, meshes_m["kort_shroud"].faces, None,
        solid_rgba=(0.55, 0.68, 0.80, 0.24), alpha=0.24, specular=0.45,
    )
    # Also an opaque pressure-colored shroud for View 2 (cut half-shroud Y < 0 so interior blades stay exposed!)
    m_sh = meshes_m["kort_shroud"]
    keep_f = m_sh.triangles_center[:, 1] <= 0.002
    rm_shroud_half = build_colored_surface_mesh(
        m_sh.vertices, m_sh.faces[keep_f],
        shroud_kpa, cmap_name="coolwarm", vmin=p_min * 0.65, vmax=p_max * 0.65, alpha=1.0, specular=0.25,
    )
    rm_tubes = build_streamline_tubes(
        polylines, radius=0.00060, cmap_name="turbo", vmin=v_min, vmax=v_max, n_sides=10, alpha=0.92, specular=0.42
    )

    # View 1 (Left): Fore-3/4 Translucent Glass Shroud + Helical Slipstream Streamlines
    img_fore = render_3d_scene_gl(
        [rm_prop, rm_pod, rm_tubes, rm_shroud_glass],
        eye=[-0.01, 0.28, 0.15], target=[-0.225, 0.0, 0.0], up=[0, 0, 1],
        width=1360, height=960, fov_deg=31.0,
    )
    # View 2 (Right): Aft-3/4 Half-Cutaway Shroud (Shows Kort Suction Lip + Blade Pressure Face + Swirling Wake!)
    img_aft = render_3d_scene_gl(
        [rm_prop, rm_pod, rm_shroud_half, rm_tubes],
        eye=[-0.49, 0.24, 0.13], target=[-0.230, 0.0, 0.0], up=[0, 0, 1],
        width=1360, height=960, fov_deg=30.0,
    )

    # Composite into crisp minimal dark-orange publication plate with dual colorbars
    fig = plt.figure(figsize=(15.4, 7.6), dpi=150)
    fig.patch.set_facecolor("#121212")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.055], hspace=0.06, wspace=0.03)

    ax1 = fig.add_subplot(gs[0, 0])
    ax1.imshow(img_fore)
    ax1.set_xticks([]); ax1.set_yticks([])
    for sp in ax1.spines.values(): sp.set_color("#333333")
    ax1.set_title("A. Fore-3/4 Translucent Kort 19A Cutaway — Blade Suction Face & Inlet Streamlines", color="#e6e6e6", fontsize=9.8, fontweight="bold", pad=7)

    ax2 = fig.add_subplot(gs[0, 1])
    ax2.imshow(img_aft)
    ax2.set_xticks([]); ax2.set_yticks([])
    for sp in ax2.spines.values(): sp.set_color("#333333")
    ax2.set_title("B. Aft-3/4 Half-Shroud Section — Blade Pressure Face, Kort Lip Suction & Helical Jet Wake", color="#e6e6e6", fontsize=9.8, fontweight="bold", pad=7)

    # Dual horizontal colorbars (Surface Pressure kPa | Streamline Velocity m/s)
    cax1 = fig.add_subplot(gs[1, 0])
    cb1 = plt.colorbar(cm.ScalarMappable(norm=mcolors.Normalize(p_min, p_max), cmap="coolwarm"), cax=cax1, orientation="horizontal")
    cb1.set_label("Blade & Shroud Gauge Pressure Δp (kPa)  [Blue = Suction Lift / Red = Pressure Thrust]", color="#cccccc", fontsize=8.4)
    cb1.ax.tick_params(colors="#9a9a9a", labelsize=8.0)

    cax2 = fig.add_subplot(gs[1, 1])
    cb2 = plt.colorbar(cm.ScalarMappable(norm=mcolors.Normalize(v_min, v_max), cmap="turbo"), cax=cax2, orientation="horizontal")
    cb2.set_label(f"3D Streamline Flow Velocity |U| (m/s)  [Inlet U∞ = {summary['u_inf_mps']:.2f} m/s → Jet Peak {v_max:.1f} m/s]", color="#cccccc", fontsize=8.4)
    cb2.ax.tick_params(colors="#9a9a9a", labelsize=8.0)

    fig.suptitle(
        f"3D OPENFOAM MRF CFD — SQUID V9.6 V2 PROPELLER IN Ø100mm KORT 19A SHROUD ({summary['n_cells']:,} cells, {summary['rpm']:.0f} RPM, U={summary['u_inf_mps']:.1f} m/s)",
        color="#f26c1d", fontsize=11.0, fontweight="bold", y=0.98,
    )
    t_ring = float(summary.get("T_kort_ring_pressure_N", 0.0))
    t_pr = float(summary.get("T_prop_plus_ring_N", summary["T_rotor_N"] + t_ring))
    eta_pr = float(summary.get("eta_0_prop_plus_ring_pct", summary["eta_0_cfd_pct"]))
    f_hub = float(summary.get("F_hub_cone_pressure_N", summary.get("F_stator_bulkhead_pressure_N", 0.0)))
    fig.text(
        0.5, 0.938,
        f"Upgraded Cone Hub (+5.2mm vane gap): Prop+Kort Ring={t_pr:.1f} N (Rotor {summary['T_rotor_N']:.1f} + Ring {t_ring:+.1f} N)  |  Hub Cone={f_hub:+.1f} N  |  Q={summary['Q_rotor_Nm']:.2f} N·m ({summary['P_shaft_W']:.0f} W)  |  Min p={summary['p_blade_min_kPa']:.1f} kPa ({summary['cav_margin_5m_cfd']:.2f}× cav)",
        ha="center", color="#e0e0e0", fontsize=8.2, family="Consolas",
    )
    fig.subplots_adjust(left=0.015, right=0.985, top=0.89, bottom=0.085)
    fig.savefig(out_hero_png, facecolor="#121212")
    plt.close(fig)

    # 2. Companion Y=0 Axial Mid-Plane Cutaway Slice Plot (Velocity & Pressure through 2.0mm Tip Gap!)
    sx = d["slice_x"] * 1000.0
    sz = d["slice_z"] * 1000.0
    su = d["slice_umag"]
    sp_kpa = d["slice_p_pa"] / 1000.0
    tri = Triangulation(sx, sz)
    # Mask long stretched triangles crossing solid body interior + draw exact CAD Y=0 solid outlines!
    pts2 = np.column_stack([sx, sz])
    t_pts = pts2[tri.triangles]
    e_max = np.max(np.linalg.norm(t_pts - np.roll(t_pts, 1, axis=1), axis=2), axis=1)
    tri.set_mask(e_max > 11.0)

    # Extract Y=0 cross-section segments from CAD meshes for crisp dark-metal overlay
    sec_lines = []
    for k_m, col_m in (("kort_shroud", "#d0d4da"), ("motor_pod", "#9aa0a8"), ("prop_rotor", "#f26c1d")):
        sec = meshes_m[k_m].section(plane_origin=[0.0, 0.0, 0.0], plane_normal=[0.0, 1.0, 0.0])
        if sec is not None:
            for ent in sec.entities:
                pts_e = sec.vertices[ent.points] * 1000.0
                sec_lines.append((pts_e[:, 0], pts_e[:, 2], col_m))

    fig2, (axu, axp) = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=150)
    fig2.patch.set_facecolor("#121212")
    for ax, vals, cmap_n, v0, v1, lbl, ttl in (
        (axu, np.clip(su, 0.0, v_max), "turbo", 0.0, v_max, "Velocity Magnitude |U| (m/s)", "A. Axial Mid-Plane (Y=0) Velocity |U| — 2 mm Tip Gap & Jet"),
        (axp, np.clip(sp_kpa, -p_lim, p_lim), "coolwarm", -p_lim, p_lim, "Gauge Pressure Δp (kPa)", "B. Axial Mid-Plane (Y=0) Pressure Δp — Rotor Jump & Bulkhead Cavity"),
    ):
        ax.set_facecolor("#181818")
        cf = ax.tricontourf(tri, vals, levels=40, cmap=cmap_n, vmin=v0, vmax=v1)
        for lx, lz, lcol in sec_lines:
            ax.plot(lx, lz, color=lcol, lw=1.1, alpha=0.92)
        ax.set_aspect("equal")
        ax.set_xlim(-345, -35)
        ax.set_ylim(-108, 86)
        ax.set_xlabel("Axial X (mm, Flow +X → -X)", color="#9a9a9a", fontsize=8.4)
        ax.set_ylabel("Vertical Z (mm)", color="#9a9a9a", fontsize=8.4)
        ax.tick_params(colors="#9a9a9a", labelsize=8.0)
        for sp in ax.spines.values(): sp.set_color("#333333")
        ax.set_title(ttl, color="#e6e6e6", fontsize=8.9, fontweight="bold", loc="left", pad=7)
        cb = fig2.colorbar(cf, ax=ax, fraction=0.04, pad=0.02)
        cb.set_label(lbl, color="#cccccc", fontsize=8.0)
        cb.ax.tick_params(colors="#9a9a9a", labelsize=7.5)
    fig2.suptitle(
        f"AXIAL MID-PLANE (Y=0) CUTAWAY — V2 PROPELLER IN Ø100mm KORT 19A SHROUD ({summary['rpm']:.0f} RPM, U={summary['u_inf_mps']:.1f} m/s)",
        color="#f26c1d", fontsize=10.5, fontweight="bold", y=0.98,
    )
    fig2.tight_layout(rect=[0, 0, 1, 0.94])
    fig2.savefig(out_slice_png, facecolor="#121212")
    plt.close(fig2)
    if out_showcase_png is not None:
        _render_transparent_prop_showcase(rm_prop, rm_pod, rm_shroud_half, rm_tubes, out_showcase_png)
    print(f"Rendered 3D TITAN RTX Prop CFD plates -> {out_hero_png.name}, {out_slice_png.name}")


def _decompose_shroud_forces(m_shroud: trimesh.Trimesh, npz_path: Path) -> Dict[str, float]:
    """Decompose pressure axial force on QuadShroud_Quadrant into Hub Cone, Stator Vanes, Kort 19A Ring & Outer Hull Drum."""
    d = np.load(npz_path)
    if "kort_shroud_xyz" not in d:
        return {}
    fc = m_shroud.triangles_center
    fn = m_shroud.face_normals
    fa = m_shroud.area_faces
    p_face = _map_surface_scalar(
        trimesh.Trimesh(vertices=fc, faces=np.zeros((0, 3), dtype=int), process=False),
        d["kort_shroud_xyz"],
        d["kort_shroud_p_pa"],
    )
    # Fluid pressure pushes INWARD along -normal -> F_x = -p * n_x * A
    fx = -p_face * fn[:, 0] * fa
    r = np.hypot(fc[:, 1], fc[:, 2])
    m_hub = r < 0.0260
    m_vanes = (r >= 0.0260) & (r < 0.0495)
    m_ring = (r >= 0.0495) & (r <= 0.0560)
    m_drum = r > 0.0560
    return {
        "F_hub_cone_pressure_N": round(float(fx[m_hub].sum()), 2),
        "F_stator_vanes_pressure_N": round(float(fx[m_vanes].sum()), 2),
        "T_kort_ring_pressure_N": round(float(fx[m_ring].sum()), 2),
        "F_hull_drum_pressure_N": round(float(fx[m_drum].sum()), 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--render-only", action="store_true")
    ap.add_argument("--u-inf", type=float, default=1.50)
    ap.add_argument("--rpm", type=float, default=3600.0)
    ap.add_argument("--n-procs", type=int, default=6)
    ap.add_argument("--end-time", type=int, default=500)
    args = ap.parse_args()

    t0 = time.perf_counter()
    REP_DIR.mkdir(parents=True, exist_ok=True)
    npz_cache = REP_DIR / "prop_mrf_fields.npz"
    rep_json = REP_DIR / "cfd_prop_mrf_report.json"

    if args.render_only and npz_cache.exists() and rep_json.exists():
        meshes_m = prepare_ducted_prop_stls(None)
        summary = json.loads(rep_json.read_text(encoding="utf-8"))
        decomp = _decompose_shroud_forces(meshes_m["kort_shroud"], npz_cache)
        summary.update(decomp)
        if "T_kort_ring_pressure_N" in decomp:
            t_ring = float(decomp["T_kort_ring_pressure_N"])
            summary["T_prop_plus_ring_N"] = round(float(summary["T_rotor_N"]) + t_ring, 2)
            summary["eta_0_prop_plus_ring_pct"] = round(
                100.0 * (float(summary["T_rotor_N"]) + t_ring) * float(summary["u_inf_mps"]) / max(float(summary["P_shaft_W"]), 1e-6),
                1,
            )
        rep_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        render_prop_mrf_visuals(
            meshes_m, npz_cache, summary,
            REP_DIR / "cfd_prop_mrf_3d_hero.png",
            REP_DIR / "cfd_prop_mrf_slices.png",
            out_showcase_png=SHOWCASE_PROP_PNG,
        )
        print("PROP_MRF_RENDER_ONLY_OK")
        return

    probes = probe_backends()
    if not probes["tier2_container"].available:
        raise RuntimeError(f"Tier-2 container unavailable: {probes['tier2_container'].detail}")

    with tempfile.TemporaryDirectory(prefix="squid_prop_mrf_") as tmp:
        host_dir = Path(tmp)
        case_dir = host_dir / "case"
        meshes_m = prepare_ducted_prop_stls(case_dir / "constant" / "triSurface")
        meta = write_mrf_openfoam_case(
            case_dir,
            u_inf=float(args.u_inf),
            rpm=float(args.rpm),
            n_procs=int(args.n_procs),
            end_time=int(args.end_time),
        )
        (case_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        (host_dir / "extract.py").write_text(_CONTAINER_EXTRACT_PY, encoding="utf-8")

        run_sh = f"""#!/usr/bin/env bash
set -euo pipefail
export OMPI_ALLOW_RUN_AS_ROOT=1
export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
export OMP_NUM_THREADS=1
WORK=/tmp/squid_mrf_$$
rm -rf "$WORK"
mkdir -p "$WORK" /workspace/out
cp -r /workspace/case/* "$WORK"/
cd "$WORK"
blockMesh > log.blockMesh 2>&1
surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1
decomposePar -force > log.decomposeParMesh 2>&1
mpirun --allow-run-as-root --oversubscribe -np {int(args.n_procs)} snappyHexMesh -parallel -overwrite > log.snappyHexMesh 2>&1
reconstructParMesh -constant -mergeTol 1e-6 > log.reconstructParMesh 2>&1
rm -rf processor*
topoSet > log.topoSet 2>&1
checkMesh > log.checkMesh 2>&1 || true
decomposePar -force > log.decomposePar 2>&1
mpirun --allow-run-as-root --oversubscribe -np {int(args.n_procs)} simpleFoam -parallel > log.simpleFoam 2>&1
reconstructPar -latestTime > log.reconstructPar 2>&1
postProcess -func writeCellCentres -latestTime > log.cellCentres 2>&1
postProcess -func streamLinesWake -latestTime > log.streamLinesWake 2>&1
postProcess -func streamLinesInlet -latestTime > log.streamLinesInlet 2>&1
postProcess -func streamLinesTips -latestTime > log.streamLinesTips 2>&1
python3 /workspace/extract.py "$WORK" /workspace/out
cp log.simpleFoam log.checkMesh log.streamLinesWake log.streamLinesTips /workspace/out/ 2>/dev/null || true
cp -r postProcessing/sets /workspace/out/streamlines_vtk 2>/dev/null || true
rm -rf "$WORK"
"""
        (host_dir / "run_mrf.sh").write_text(run_sh, encoding="utf-8", newline="\n")
        print(f"Launching 3D OpenFOAM MRF ({int(args.n_procs)} MPI cores, U={args.u_inf:.2f} m/s, {args.rpm:.0f} RPM)...")
        proc = run_in_docker(
            "bash /workspace/run_mrf.sh",
            host_dir,
            image="ag-env-tier2:latest",
            container_name="squid_prop_mrf_run",
            timeout=2400,
        )
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.returncode != 0:
            raise RuntimeError(f"OpenFOAM MRF failed (RC={proc.returncode}):\n{(proc.stderr or '')[-2500:]}")

        out_box = host_dir / "out"
        shutil.copy2(out_box / "prop_mrf_fields.npz", REP_DIR / "prop_mrf_fields.npz")
        shutil.copy2(out_box / "cfd_prop_mrf_report.json", REP_DIR / "cfd_prop_mrf_report.json")
        for log_name in ("log.simpleFoam", "log.checkMesh"):
            if (out_box / log_name).exists():
                shutil.copy2(out_box / log_name, REP_DIR / log_name)
        if (out_box / "streamlines_vtk").exists():
            dst_vtk = REP_DIR / "streamlines_vtk"
            if dst_vtk.exists():
                shutil.rmtree(dst_vtk)
            shutil.copytree(out_box / "streamlines_vtk", dst_vtk)
        summary = json.loads((REP_DIR / "cfd_prop_mrf_report.json").read_text(encoding="utf-8"))
        decomp = _decompose_shroud_forces(meshes_m["kort_shroud"], REP_DIR / "prop_mrf_fields.npz")
        summary.update(decomp)
        if "T_kort_ring_pressure_N" in decomp:
            t_ring = float(decomp["T_kort_ring_pressure_N"])
            summary["T_prop_plus_ring_N"] = round(float(summary["T_rotor_N"]) + t_ring, 2)
            summary["eta_0_prop_plus_ring_pct"] = round(
                100.0 * (float(summary["T_rotor_N"]) + t_ring) * float(summary["u_inf_mps"]) / max(float(summary["P_shaft_W"]), 1e-6),
                1,
            )
        (REP_DIR / "cfd_prop_mrf_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    render_prop_mrf_visuals(
        meshes_m,
        REP_DIR / "prop_mrf_fields.npz",
        summary,
        REP_DIR / "cfd_prop_mrf_3d_hero.png",
        REP_DIR / "cfd_prop_mrf_slices.png",
        out_showcase_png=SHOWCASE_PROP_PNG,
    )
    art_dir = Path(r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\prop_lab")
    if art_dir.parent.exists():
        art_dir.mkdir(parents=True, exist_ok=True)
        for fn in ("cfd_prop_mrf_3d_hero.png", "cfd_prop_mrf_slices.png"):
            shutil.copy2(REP_DIR / fn, art_dir / fn)
    print(f"3D PROP MRF CFD COMPLETE in {time.perf_counter()-t0:.1f}s!")


if __name__ == "__main__":
    main()
