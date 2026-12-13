"""True 3D Continuum Structural & Modal Propeller FEA (Gmsh + CalculiX 2.21 in Tier-2 Docker).

Evaluates the exact exported watertight CW propeller STL (`manufacturing/propellers/*.stl`)
under calibrated BEMT radial hydrodynamic thrust + drag torque (`dT/dr`, `dQ/dr`) +
centrifugal body loads (`*DLOAD, CENTRIF`) across ALL 12 Form Now, JLC3DP, and Bambu H2D
materials in `materials.yaml`.

Key high-fidelity mechanical modeling:
  1. Quadratic 10-node tetrahedral mesh (`C3D10`, zero bending shear-locking on thin tips).
  2. Cylindrical bore transform (`*TRANSFORM, TYPE=C`) locking ONLY radial `U_r = 0` on the
     smooth Ø8mm shaft bore -> 100% of shaft torque Q flows honestly into the Ø2.0mm
     cross-drive pin cradle pockets (zero artificial bore shear!).
  3. Separate Blade-Root (`r >= 17.5mm`) vs Hub/Pin-Cradle (`r < 17.5mm`) stress metrics
     (both p99 and peak) so blade integrity and Ø2mm shear-pin bearing are independently graded.
  4. Two full static load cases per material:
       - LC1 (Continuous 25A @ 44.4V): seawater high-cycle fatigue + cruise tip pitch washout
       - LC2 (Peak Shock 1.5x 50A @ 48V + 5200 RPM overspeed): yield/brittle fracture + shroud rub
  5. 6-mode `*FREQUENCY` eigenanalysis with Blevins submerged added-mass correction vs 1x shaft
     and 4x blade-passing excitation frequencies.
  6. Coupled BEMT surface-roughness (`Ra`) efficiency recalculation + Squid V9.6 CG/pitch impact.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import trimesh
import yaml

ROOT = Path(__file__).resolve().parents[2]
ENV_ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Environment")
for p in (str(ENV_ROOT), str(Path(__file__).parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from env_core.backends import probe_backends, run_in_docker
from bemt_hydro import PropDesign, solve_coupled_vehicle_performance

# ==============================================================================
# Container-Side Gmsh (1x C3D10 Mesh) + Multi-Material CalculiX 2.21 Batch Runner
# ==============================================================================

_CONTAINER_PROP_CCX_PY = r'''
import json, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np
import gmsh

work_dir = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
cfg = json.loads((work_dir / "prop_fea_job.json").read_text())
out_dir.mkdir(parents=True, exist_ok=True)

geom_path = str(work_dir / cfg.get("geom_filename", "prop.step"))
mesh_size = float(cfg.get("mesh_size_mm", 2.6))
elem_order = int(cfg.get("element_order", 2))
n_modes = int(cfg.get("n_modes", 6))
n_threads = int(cfg.get("n_threads", 12))

# ------------------------------------------------------------------
# 1. Mesh Propeller B-Rep STEP -> 3D C3D10 Quadratic Tetrahedra (ONCE!)
# ------------------------------------------------------------------
gmsh.initialize()
gmsh.option.setNumber("General.Terminal", 0)
gmsh.option.setNumber("Mesh.CharacteristicLengthMin", max(0.75, mesh_size * 0.30))
gmsh.option.setNumber("Mesh.CharacteristicLengthMax", mesh_size)
gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 10)
gmsh.option.setNumber("Mesh.Algorithm", 6)     # Frontal-Delaunay 2D
gmsh.option.setNumber("Mesh.Algorithm3D", 1)   # Delaunay 3D
gmsh.option.setNumber("Mesh.Optimize", 1)
gmsh.option.setNumber("Mesh.OptimizeNetgen", 0)

if geom_path.lower().endswith((".step", ".stp")):
    gmsh.model.occ.importShapes(geom_path)
    gmsh.model.occ.synchronize()
    vols = gmsh.model.getEntities(3)
    if not vols:
        raise RuntimeError("Gmsh OpenCASCADE imported 0 3D volumes from STEP.")
else:
    gmsh.merge(geom_path)
    surfs = gmsh.model.getEntities(2)
    if not surfs:
        raise RuntimeError("Gmsh failed to read surface triangles from STL.")
    loop = gmsh.model.geo.addSurfaceLoop([s[1] for s in surfs])
    gmsh.model.geo.addVolume([loop])
    gmsh.model.geo.synchronize()

gmsh.model.mesh.generate(3)
if elem_order == 2:
    gmsh.model.mesh.setOrder(2)

node_tags, node_coords, _ = gmsh.model.mesh.getNodes()
node_tags = np.asarray(node_tags, dtype=np.int64)
coords = np.asarray(node_coords, dtype=np.float64).reshape(-1, 3)
tag_to_idx = {int(t): i + 1 for i, t in enumerate(node_tags)}
n_nodes = len(node_tags)

tet_type = 11 if elem_order == 2 else 4
elem_types, _, elem_nodes_list = gmsh.model.mesh.getElements(3)
tets = None
for et, en in zip(elem_types, elem_nodes_list):
    if et == tet_type:
        npe = 10 if elem_order == 2 else 4
        raw = np.asarray(en, dtype=np.int64).reshape(-1, npe)
        mapped = np.vectorize(tag_to_idx.__getitem__)(raw)
        if elem_order == 2:
            # Swap nodes 8 & 9 between Gmsh tet10 and CalculiX C3D10!
            mapped = mapped[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
        tets = mapped
        break

surf_types, _, surf_nodes_list = gmsh.model.mesh.getElements(2)
surf_tris = []
for et, en in zip(surf_types, surf_nodes_list):
    if et == 2:
        raw = np.asarray(en, dtype=np.int64).reshape(-1, 3)
        surf_tris.append(np.vectorize(tag_to_idx.__getitem__)(raw) - 1)
    elif et == 9:
        raw = np.asarray(en, dtype=np.int64).reshape(-1, 6)[:, :3]
        surf_tris.append(np.vectorize(tag_to_idx.__getitem__)(raw) - 1)
surf_tris_arr = np.vstack(surf_tris) if surf_tris else np.zeros((0, 3), dtype=np.int32)
gmsh.finalize()

if tets is None or len(tets) == 0:
    raise RuntimeError("Gmsh produced 0 tetrahedra.")

# Ensure positive Jacobian on every tet
v0, v1, v2, v3 = coords[tets[:, 0]-1], coords[tets[:, 1]-1], coords[tets[:, 2]-1], coords[tets[:, 3]-1]
vol6 = np.einsum("ij,ij->i", np.cross(v1 - v0, v2 - v0), v3 - v0)
inv_mask = vol6 < 0
if np.any(inv_mask):
    if elem_order == 2:
        tets[inv_mask] = tets[inv_mask][:, [0, 2, 1, 3, 6, 5, 4, 7, 9, 8]]
    else:
        tets[inv_mask] = tets[inv_mask][:, [0, 2, 1, 3]]
vol_mm3 = float(np.sum(np.abs(vol6)) / 6.0)

# Extract unique surface nodes (0-based) for accurate hydrodynamic surface traction mapping
surf_nodes_0 = np.unique(surf_tris_arr.ravel()) if len(surf_tris_arr) else np.arange(n_nodes)
x_c = coords[:, 0]
y_c = coords[:, 1]
z_c = coords[:, 2]
r_yz = np.hypot(y_c, z_c)

# ------------------------------------------------------------------
# 2. Realistic Flipsky 5085 Hub Boundary Conditions
# ------------------------------------------------------------------
# A) Ø2.0mm Cross-Drive Pin Cradle Pockets (@ X=-8.0, |Y| in [4.0, 7.25], |Z| <= 1.28)
#    All torque Q and forward thrust T_rotor transfer honestly through these two pin ears!
pin_mask = (
    (x_c >= -9.35) & (x_c <= -6.65)
    & (np.abs(y_c) >= 4.00) & (np.abs(y_c) <= 7.35)
    & (np.abs(z_c) <= 1.35)
)
pin_idx = np.where(pin_mask)[0]
if len(pin_idx) < 12:
    # Widen slightly if mesh was coarse
    pin_mask = (x_c >= -9.6) & (x_c <= -6.4) & (np.abs(y_c) >= 3.8) & (np.abs(y_c) <= 7.6) & (np.abs(z_c) <= 1.6)
    pin_idx = np.where(pin_mask)[0]
pin_set = set(int(i) for i in pin_idx)

# B) Aft M6 Coupling-Nut / Shaft Shoulder Axial Clamp Stop (X <= -23.7, r_yz <= 6.2) -> ONLY axial U_x=0!
clamp_mask = (x_c <= -23.75) & (r_yz <= 6.2) & (r_yz >= 2.8)
clamp_idx = np.array([int(i) for i in np.where(clamp_mask)[0] if int(i) not in pin_set], dtype=np.int64)
clamp_set = set(int(i) for i in clamp_idx)

# C) Smooth Ø8.15mm Shaft Bore (r_yz <= 4.32, X in [-24.0, 0.0], excluding pin & clamp nodes)
#    Cylindrical *TRANSFORM locks ONLY radial U_r=0 (circumferential theta & axial X stay 100% FREE!)
bore_mask = (r_yz <= 4.32) & (x_c >= -24.1) & (x_c <= 0.1)
bore_idx = np.array([int(i) for i in np.where(bore_mask)[0] if int(i) not in pin_set and int(i) not in clamp_set], dtype=np.int64)

print(f"MESH_READY nodes={n_nodes} tets={len(tets)} vol_cm3={vol_mm3/1000.0:.2f} pin_n={len(pin_idx)} clamp_n={len(clamp_idx)} bore_n={len(bore_idx)}", flush=True)

# ------------------------------------------------------------------
# 3. Map BEMT Radial Thrust dT/dr & Torque dQ/dr onto Blade Surface Nodes
# ------------------------------------------------------------------
def build_hydro_cloads(rad_prof: dict, thrust_scale: float, torque_scale: float,
                       min_thrust_N: float = 0.0, min_torque_Nm: float = 0.0):
    r_m = np.asarray(rad_prof["r_m"], dtype=np.float64)
    dT_dr = np.maximum(0.0, np.asarray(rad_prof["dT_dr_N_per_m"], dtype=np.float64))
    dQ_dr = np.maximum(0.0, np.asarray(rad_prof["dQ_dr_Nm_per_m"], dtype=np.float64))
    dr = np.gradient(r_m)
    dT_strip = dT_dr * dr
    dQ_strip = dQ_dr * dr

    base_T = float(np.sum(dT_strip))
    base_Q = float(np.sum(dQ_strip))
    target_T = max(base_T * thrust_scale, min_thrust_N)
    target_Q = max(base_Q * torque_scale, min_torque_Nm)
    dT_strip = dT_strip * (target_T / max(base_T, 1e-6))
    dQ_strip = dQ_strip * (target_Q / max(base_Q, 1e-6))

    # Blade surface nodes (r_yz >= 17.5 mm)
    bs_idx = surf_nodes_0[r_yz[surf_nodes_0] >= 17.5]
    bs_r_mm = r_yz[bs_idx]
    r_mm_bins = r_m * 1000.0
    # Radial bin edges midway between stations
    edges = np.zeros(len(r_mm_bins) + 1)
    edges[1:-1] = 0.5 * (r_mm_bins[:-1] + r_mm_bins[1:])
    edges[0] = 17.5
    edges[-1] = 48.5

    cloads = {}  # node_1based -> [fx, fy, fz]
    tot_Fx = 0.0
    tot_Qx_Nmm = 0.0
    for bi in range(len(r_mm_bins)):
        in_bin = bs_idx[(bs_r_mm >= edges[bi]) & (bs_r_mm < edges[bi + 1])]
        if len(in_bin) == 0:
            continue
        f_ax_each = float(dT_strip[bi]) / len(in_bin)  # Forward thrust (+X)
        # Tangential hydrodynamic drag opposes CW rotation (-X spin => +Y on +Z blade => drag is (0, -z/r, +y/r))
        # Normalize exact sum(r_i * f_tang_each) = dQ_strip[bi] * 1000 N*mm!
        r_bin = r_yz[in_bin]
        sum_r = float(np.sum(r_bin))
        f_tan_each = (float(dQ_strip[bi]) * 1000.0) / max(sum_r, 1e-6)
        for ni in in_bin:
            ri = float(r_yz[ni])
            ty = -float(z_c[ni]) / ri
            tz = +float(y_c[ni]) / ri
            fx = f_ax_each
            fy = f_tan_each * ty
            fz = f_tan_each * tz
            nid = int(ni + 1)
            cloads[nid] = [fx, fy, fz]
            tot_Fx += fx
            tot_Qx_Nmm += float(y_c[ni]) * fz - float(z_c[ni]) * fy

    return cloads, tot_Fx, tot_Qx_Nmm / 1000.0

lc1_cloads, lc1_T, lc1_Q = build_hydro_cloads(
    cfg["cont_radial"], thrust_scale=1.0, torque_scale=1.0
)
lc2_cloads, lc2_T, lc2_Q = build_hydro_cloads(
    cfg["peak_radial"],
    thrust_scale=1.5,
    torque_scale=1.5,
    min_thrust_N=1.5 * 195.0,    # Conservative 1.5x rated thrust floor (292.5 N rotor!)
    min_torque_Nm=1.5 * 3.20,    # Conservative 1.5x peak shock/debris torque floor (4.80 N*m!)
)

# ------------------------------------------------------------------
# 4. Write Shared Mesh & Load Include Files
# ------------------------------------------------------------------
def write_nset(lines, name, idx_arr):
    lines.append(f"*NSET, NSET={name}")
    s = [str(int(i + 1)) for i in idx_arr]
    for k in range(0, len(s), 16):
        lines.append(", ".join(s[k:k+16]))

mesh_lines = ["*NODE, NSET=NALL"]
for i, c in enumerate(coords, start=1):
    mesh_lines.append(f"{i}, {c[0]:.5f}, {c[1]:.5f}, {c[2]:.5f}")
ccx_el = "C3D10" if elem_order == 2 else "C3D4"
mesh_lines.append(f"*ELEMENT, TYPE={ccx_el}, ELSET=EALL")
for ei, row in enumerate(tets, start=1):
    mesh_lines.append(f"{ei}, " + ", ".join(str(int(n)) for n in row))
write_nset(mesh_lines, "NPIN", pin_idx)
write_nset(mesh_lines, "NCLAMP", clamp_idx)
write_nset(mesh_lines, "NBORE", bore_idx)
# Cylindrical transform on NBORE (axis +X: DOF 1 = radial, DOF 2 = circumferential FREE, DOF 3 = axial FREE!)
mesh_lines.append("*TRANSFORM, NSET=NBORE, TYPE=C")
mesh_lines.append("0.0, 0.0, 0.0, 1.0, 0.0, 0.0")
(work_dir / "mesh.inc").write_text("\n".join(mesh_lines) + "\n")

def write_cload_inc(path: Path, cloads: dict):
    lines = ["*CLOAD"]
    for nid, fv in sorted(cloads.items()):
        for dof, val in enumerate(fv, start=1):
            if abs(val) > 1e-12:
                lines.append(f"{nid}, {dof}, {val:.6e}")
    path.write_text("\n".join(lines) + "\n")

write_cload_inc(work_dir / "lc1_cload.inc", lc1_cloads)
write_cload_inc(work_dir / "lc2_cload.inc", lc2_cloads)

# Helpers for FRD/DAT parsing
def parse_frd(frd_path: Path, n_nodes_tot: int):
    disp = np.zeros((n_nodes_tot, 3), dtype=np.float64)
    stress = np.zeros((n_nodes_tot, 6), dtype=np.float64)
    if not frd_path.exists():
        return disp, stress
    mode = None
    with frd_path.open("r", errors="ignore") as fh:
        for ln in fh:
            if ln.startswith(" -4  DISP"):
                mode = "DISP"
                continue
            elif ln.startswith(" -4  STRESS"):
                mode = "STRESS"
                continue
            elif ln.startswith(" -3"):
                mode = None
                continue
            if mode == "DISP" and ln.startswith(" -1"):
                nid = int(ln[3:13])
                if 1 <= nid <= n_nodes_tot:
                    disp[nid - 1, 0] = float(ln[13:25])
                    disp[nid - 1, 1] = float(ln[25:37])
                    disp[nid - 1, 2] = float(ln[37:49])
            elif mode == "STRESS" and ln.startswith(" -1"):
                nid = int(ln[3:13])
                if 1 <= nid <= n_nodes_tot:
                    stress[nid - 1, 0] = float(ln[13:25])
                    stress[nid - 1, 1] = float(ln[25:37])
                    stress[nid - 1, 2] = float(ln[37:49])
                    stress[nid - 1, 3] = float(ln[49:61])
                    stress[nid - 1, 4] = float(ln[61:73])
                    stress[nid - 1, 5] = float(ln[73:85])
    return disp, stress

def parse_modal_dat(dat_path: Path):
    modes = []
    if not dat_path.exists():
        return modes
    in_table = False
    for ln in dat_path.read_text(errors="ignore").splitlines():
        if "E I G E N V A L U E   O U T P U T" in ln:
            in_table = True
            continue
        if in_table:
            if "P A R T I C I P A T I O N" in ln or "E F F E C T I V E" in ln:
                break
            m = re.match(r"\s*(\d+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", ln)
            if m:
                modes.append({"mode": int(m.group(1)), "freq_hz": round(float(m.group(4)), 2)})
    return modes

# Node zone masks for clean separation of Blade Root vs Hub Pin Cradle vs Tip Twist!
blade_mask = r_yz >= 17.8                  # Pure blade (root fillet -> tip)
blade_root_mask = (r_yz >= 17.8) & (r_yz <= 25.0)
hub_pin_mask = (r_yz < 17.8) & (r_yz >= 3.8)
# Tip hydroelastic twist probes on Blade 0 (+Z blade, r in [43, 48] mm, |Y| < 18mm):
tip_b0_mask = (z_c >= 43.0) & (np.abs(y_c) <= 18.0)
tip_b0_idx = np.where(tip_b0_mask)[0]
# Leading edge = higher +Y on +Z CW blade; Trailing edge = lower Y
le_tip_idx = tip_b0_idx[y_c[tip_b0_idx] >= np.percentile(y_c[tip_b0_idx], 80)] if len(tip_b0_idx) > 6 else tip_b0_idx
te_tip_idx = tip_b0_idx[y_c[tip_b0_idx] <= np.percentile(y_c[tip_b0_idx], 20)] if len(tip_b0_idx) > 6 else tip_b0_idx

def summarize_static(disp, stress):
    sxx, syy, szz, sxy, syz, szx = [stress[:, k] for k in range(6)]
    vm = np.sqrt(0.5*((sxx-syy)**2 + (syy-szz)**2 + (szz-sxx)**2) + 3.0*(sxy**2 + syz**2 + szx**2))
    u_mag = np.linalg.norm(disp, axis=1)
    # Radial expansion u_r at tip (for 2.0mm Kort shroud rub check!)
    r_safe = np.maximum(r_yz, 1e-6)
    u_rad = (y_c * disp[:, 1] + z_c * disp[:, 2]) / r_safe
    tip_mask = r_yz >= 44.0

    # Hydroelastic tip untwist angle (deg): positive = pitch decreases (washes out) under thrust!
    if len(le_tip_idx) and len(te_tip_idx):
        ux_le = float(np.mean(disp[le_tip_idx, 0]))
        ux_te = float(np.mean(disp[te_tip_idx, 0]))
        dy_chord = max(float(np.mean(y_c[le_tip_idx]) - np.mean(y_c[te_tip_idx])), 5.0)
        dx_chord = float(np.mean(x_c[le_tip_idx]) - np.mean(x_c[te_tip_idx]))
        chord_eff = math.hypot(dx_chord, dy_chord)
        # Positive delta_beta = LE bends more forward (+X) than TE -> pitch increases; negative -> pitch washes out
        delta_beta_deg = math.degrees(math.atan2(ux_le - ux_te, chord_eff))
    else:
        delta_beta_deg = 0.0

    vm_b = vm[blade_mask]
    vm_h = vm[hub_pin_mask]
    # Note: exclude immediate fixed-BC nodes on NPIN from peak singularity, keep p99 + 99.5th percentile on hub!
    non_pin_hub = hub_pin_mask.copy()
    non_pin_hub[pin_idx] = False
    vm_h_clean = vm[non_pin_hub] if np.any(non_pin_hub) else vm_h

    return vm, u_mag, {
        "vm_blade_p99_MPa": round(float(np.percentile(vm_b, 99.0)), 3),
        "vm_blade_max_MPa": round(float(np.max(vm_b)), 3),
        "vm_hub_pin_p99_MPa": round(float(np.percentile(vm_h_clean, 99.0)), 3),
        "vm_hub_pin_p995_MPa": round(float(np.percentile(vm_h_clean, 99.5)), 3),
        "vm_hub_pin_max_MPa": round(float(np.max(vm_h)), 3),
        "s_axial_blade_p99_MPa": round(float(np.percentile(np.maximum(0.0, sxx[blade_mask]), 99.0)), 3),
        "u_tip_max_mm": round(float(np.max(u_mag[tip_mask])), 4),
        "u_tip_axial_mm": round(float(np.max(np.abs(disp[tip_mask, 0]))), 4),
        "u_tip_radial_mm": round(float(np.max(u_rad[tip_mask])), 4),
        "delta_beta_tip_deg": round(float(delta_beta_deg), 3),
    }

# ------------------------------------------------------------------
# 5. Run Full CalculiX (LC1 + LC2 + Modal) for Every Requested Material!
# ------------------------------------------------------------------
env = os.environ.copy()
env["OMP_NUM_THREADS"] = str(n_threads)

def run_ccx(job_name: str):
    p = subprocess.run(["ccx", "-i", job_name], cwd=str(work_dir), env=env, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ccx {job_name} failed (RC={p.returncode}):\n{(p.stdout + p.stderr)[-1500:]}")

omega1_sq = (2.0 * math.pi * float(cfg["rpm_lc1"]) / 60.0) ** 2
omega2_sq = (2.0 * math.pi * float(cfg["rpm_lc2"]) / 60.0) ** 2

mat_results = {}
saved_fields = {}

for mid, mat in cfg["materials"].items():
    rho_t = float(mat["density_kg_m3"]) * 1e-12
    e_xy = float(mat["E_xy_wet_MPa"])
    e_z = float(mat["E_z_wet_MPa"])
    nu = float(mat["nu"])
    if abs(e_z - e_xy) > 1.0:
        # Print axis = X (propeller printed hub-flat on build plate -> weak Z-layer axis is along X!)
        # Engineering constants in CalculiX: E1(X=weak print Z), E2(Y=XY), E3(Z=XY)
        nu_12 = min(0.32, nu * math.sqrt(e_z / max(e_xy, 1.0)))
        g_23 = e_xy / (2.0 * (1.0 + nu))
        g_12 = e_z / (2.0 * (1.0 + nu_12))
        mat_blk = f"""*MATERIAL, NAME=PMAT
*ELASTIC, TYPE=ENGINEERING CONSTANTS
{e_z:.3f}, {e_xy:.3f}, {e_xy:.3f}, {nu_12:.4f}, {nu_12:.4f}, {nu:.4f}, {g_12:.3f}, {g_12:.3f}
{g_23:.3f}
*DENSITY
{rho_t:.6e}
*SOLID SECTION, ELSET=EALL, MATERIAL=PMAT
"""
    else:
        mat_blk = f"""*MATERIAL, NAME=PMAT
*ELASTIC
{e_xy:.3f}, {nu:.4f}
*DENSITY
{rho_t:.6e}
*SOLID SECTION, ELSET=EALL, MATERIAL=PMAT
"""

    bc_blk = """*BOUNDARY
NPIN, 1, 3, 0.0
NCLAMP, 1, 1, 0.0
NBORE, 1, 1, 0.0
"""

    # LC1: Continuous 25A @ 44.4V
    (work_dir / "j_lc1.inp").write_text(f"""*INCLUDE, INPUT=mesh.inc
{mat_blk}
{bc_blk}
*STEP
*STATIC
*INCLUDE, INPUT=lc1_cload.inc
*DLOAD
EALL, CENTRIF, {omega1_sq:.6e}, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0
*NODE FILE
U
*EL FILE
S
*END STEP
""")
    # LC2: Peak Shock 1.5x 50A @ 48V + 5200 RPM Overspeed
    (work_dir / "j_lc2.inp").write_text(f"""*INCLUDE, INPUT=mesh.inc
{mat_blk}
{bc_blk}
*STEP
*STATIC
*INCLUDE, INPUT=lc2_cload.inc
*DLOAD
EALL, CENTRIF, {omega2_sq:.6e}, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0
*NODE FILE
U
*EL FILE
S
*END STEP
""")
    # Modal *FREQUENCY
    (work_dir / "j_mod.inp").write_text(f"""*INCLUDE, INPUT=mesh.inc
{mat_blk}
{bc_blk}
*STEP
*FREQUENCY
{n_modes}
*END STEP
""")

    run_ccx("j_lc1")
    d1, s1 = parse_frd(work_dir / "j_lc1.frd", n_nodes)
    _, _, sum1 = summarize_static(d1, s1)

    run_ccx("j_lc2")
    d2, s2 = parse_frd(work_dir / "j_lc2.frd", n_nodes)
    vm2, u2, sum2 = summarize_static(d2, s2)

    run_ccx("j_mod")
    modes = parse_modal_dat(work_dir / "j_mod.dat")

    mat_results[mid] = {
        "lc1_cont_25A": sum1,
        "lc2_shock_50A": sum2,
        "modes_air": modes,
        "f1_air_hz": modes[0]["freq_hz"] if modes else None,
    }
    print(
        f"  SOLVED {mid:<20s} | LC2 blade_p99={sum2['vm_blade_p99_MPa']:5.1f}MPa "
        f"hub_p99={sum2['vm_hub_pin_p99_MPa']:5.1f}MPa u_tip={sum2['u_tip_max_mm']:.3f}mm "
        f"dBeta={sum2['delta_beta_tip_deg']:+.2f}deg f1_air={mat_results[mid]['f1_air_hz']}Hz",
        flush=True,
    )
    if mid in cfg.get("save_field_materials", []):
        saved_fields[f"vm_{mid}"] = vm2.astype(np.float32)
        saved_fields[f"disp_{mid}"] = d2.astype(np.float32)

summary_out = {
    "mesh": {
        "n_nodes": n_nodes,
        "n_elements": int(len(tets)),
        "element_type": ccx_el,
        "volume_cm3": round(vol_mm3 / 1000.0, 2),
        "n_pin_nodes": int(len(pin_idx)),
        "n_clamp_nodes": int(len(clamp_idx)),
        "n_bore_nodes": int(len(bore_idx)),
    },
    "loads_applied": {
        "lc1_T_rotor_N": round(lc1_T, 2),
        "lc1_Q_Nm": round(lc1_Q, 3),
        "lc1_rpm": round(float(cfg["rpm_lc1"]), 1),
        "lc2_T_rotor_N": round(lc2_T, 2),
        "lc2_Q_Nm": round(lc2_Q, 3),
        "lc2_rpm": round(float(cfg["rpm_lc2"]), 1),
    },
    "materials": mat_results,
}
(out_dir / "prop_ccx_results.json").write_text(json.dumps(summary_out, indent=2))
np.savez_compressed(
    out_dir / "prop_fea_fields.npz",
    coords=coords.astype(np.float32),
    surf_tris=surf_tris_arr.astype(np.int32),
    pin_idx=pin_idx.astype(np.int32),
    **saved_fields,
)
print("ALL_PROP_CCX_DONE", flush=True)
'''


def run_propeller_fea_suite(
    stl_path: Path,
    bemt_json_path: Path,
    materials_yaml_path: Path,
    out_dir: Path,
    mesh_size_mm: float = 2.8,
) -> Dict[str, Any]:
    """Run full 3D CalculiX FEA + marine fatigue/corrosion/roughness/CG trade study across all 12 materials."""
    t0 = time.perf_counter()
    out_dir.mkdir(parents=True, exist_ok=True)
    probes = probe_backends()
    if not probes["tier2_container"].available:
        raise RuntimeError(f"Tier-2 container unavailable: {probes['tier2_container'].detail}")

    bemt = json.loads(bemt_json_path.read_text(encoding="utf-8"))
    best = bemt["best"]
    prop_cfg = best["prop"]
    mats_raw = yaml.safe_load(materials_yaml_path.read_text(encoding="utf-8"))["materials"]

    # Prefer exact B-Rep STEP for clean curvature-adaptive Gmsh C3D10 meshing (avoids 130k-face STL bloat!)
    step_path = stl_path.with_suffix(".step")
    use_step = step_path.exists()
    if not use_step:
        mesh = trimesh.load(str(stl_path), force="mesh")
        if not mesh.is_watertight:
            raise RuntimeError(f"Propeller STL is NOT watertight: {stl_path}")
        if mesh.volume < 0:
            mesh.invert()

    # Prepare wet-knockdown elastic moduli for every material in CalculiX
    ccx_mats: Dict[str, Dict[str, Any]] = {}
    for mid, m in mats_raw.items():
        e_dry = float(m["E_MPa"])
        ez_dry = float(m.get("E_z_MPa", e_dry))
        wm = float(m.get("wet_modulus_factor", 1.0))
        ccx_mats[mid] = {
            "density_kg_m3": float(m["density_kg_m3"]),
            "E_xy_wet_MPa": e_dry * wm,
            "E_z_wet_MPa": ez_dry * wm,
            "nu": float(m.get("nu", 0.35)),
        }

    # Save full 3D stress/displacement fields for the top 5 contrasting archetypes for visualization
    save_fields = ["jlc_slm_316l", "jlc_slm_alsi10mg", "formnow_nylon11_cf", "formnow_rigid_10k", "jlc_sls_pa12_gf"]

    rpm_lc1 = float(best["bollard_25A_44V"]["rpm"])
    rpm_lc2 = max(5200.0, float(best["bollard_50A_48V"]["rpm"]) * 1.15)  # 1.15x overspeed!

    with tempfile.TemporaryDirectory(prefix="squid_prop_ccx_") as tmp_host:
        import shutil
        host_dir = Path(tmp_host)
        if use_step:
            geom_fn = "prop.step"
            shutil.copy2(step_path, host_dir / geom_fn)
        else:
            geom_fn = "prop.stl"
            mesh.export(str(host_dir / geom_fn))
        job = {
            "geom_filename": geom_fn,
            "mesh_size_mm": mesh_size_mm,
            "element_order": 2,
            "n_modes": 6,
            "n_threads": 12,
            "rpm_lc1": rpm_lc1,
            "rpm_lc2": rpm_lc2,
            "cont_radial": best["cont_load_radial_25A_44V"],
            "peak_radial": best["peak_load_radial_50A_48V"],
            "materials": ccx_mats,
            "save_field_materials": save_fields,
        }
        (host_dir / "prop_fea_job.json").write_text(json.dumps(job), encoding="utf-8")
        (host_dir / "run_prop_ccx.py").write_text(_CONTAINER_PROP_CCX_PY, encoding="utf-8")
        run_sh = f"""#!/usr/bin/env bash
set -euo pipefail
WORK=/tmp/squid_prop_ccx_$$
rm -rf "$WORK"
mkdir -p "$WORK" /workspace/out
cp /workspace/{geom_fn} /workspace/prop_fea_job.json "$WORK"/
python3 /workspace/run_prop_ccx.py "$WORK" /workspace/out
rm -rf "$WORK"
"""
        (host_dir / "run_ccx.sh").write_text(run_sh, encoding="utf-8", newline="\n")

        print(f"Launching 3D CalculiX C3D10 batch ({len(ccx_mats)} materials x [LC1 + LC2 + Modal]) in ag-env-tier2...")
        proc = run_in_docker("bash /workspace/run_ccx.sh", host_dir, image="ag-env-tier2:latest", timeout=900)
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.returncode != 0:
            raise RuntimeError(f"Propeller CalculiX batch failed (RC={proc.returncode}):\n{(proc.stderr or '')[-2000:]}")

        ccx_res = json.loads((host_dir / "out" / "prop_ccx_results.json").read_text(encoding="utf-8"))
        # Persist surface stress field archive for plotting!
        import shutil
        shutil.copy2(host_dir / "out" / "prop_fea_fields.npz", out_dir / "prop_fea_fields.npz")

    # ------------------------------------------------------------------
    # Post-Process All 12 Materials: Wet SF, Seawater Fatigue, Submerged
    # Modal Separation, Roughness Efficiency, Pin Shear & Squid CG Trim!
    # ------------------------------------------------------------------
    vol_m3 = ccx_res["mesh"]["volume_cm3"] * 1e-6
    q_50a = float(best["bollard_50A_48V"]["Q_Nm"])
    q_shock = float(ccx_res["loads_applied"]["lc2_Q_Nm"])
    rpm_50a = float(best["bollard_50A_48V"]["rpm"])
    f_shaft_hz = rpm_50a / 60.0               # ~74 Hz (1x)
    f_bpf_hz = prop_cfg["n_blades"] * f_shaft_hz  # ~296 Hz (4x blade-passing!)

    # Analytic Ø2.0 mm SS316 Cross-Drive Pin Double-Shear Verification
    # Torque transmitted across two shear planes at r_shaft = 4.0 mm (A_pin = pi * 1.0^2 = 3.1416 mm^2 each)
    a_pin_single_mm2 = math.pi * (1.0 ** 2)
    tau_pin_50a_MPa = (q_50a / (2.0 * 0.004)) / a_pin_single_mm2
    tau_pin_shock_MPa = (q_shock / (2.0 * 0.004)) / a_pin_single_mm2
    pin_check = {
        "pin_dia_mm": 2.0,
        "shaft_radius_mm": 4.0,
        "tau_50A_steady_MPa": round(tau_pin_50a_MPa, 1),
        "tau_shock_4_8Nm_MPa": round(tau_pin_shock_MPa, 1),
        "sf_hardened_17_4ph_or_stock_pin": round(460.0 / tau_pin_shock_MPa, 2),
        "sf_cold_drawn_316_pin": round(300.0 / tau_pin_shock_MPa, 2),
        "sf_soft_annealed_316_pin": round(167.0 / tau_pin_shock_MPa, 2),
        "recommendation": "Use Flipsky factory hardened SS pin or ISO 8734 hardened A4/17-4PH Ø2.0x13.4mm dowel pin (avoid soft annealed wire).",
    }

    # Cache BEMT efficiency vs Ra roughness (only ~6 distinct Ra values!)
    ra_cache: Dict[float, Dict[str, float]] = {}
    def get_roughness_perf(ra_um: float) -> Dict[str, float]:
        r_key = round(ra_um, 1)
        if r_key not in ra_cache:
            p_ra = PropDesign(**{**prop_cfg, "ra_um": r_key})
            perf = solve_coupled_vehicle_performance(p_ra, v_bus=44.4)
            ra_cache[r_key] = {
                "eta0_sprint": round(float(perf["sprint_tethered"]["eta_0"]), 4),
                "v_sprint_mps": round(float(perf["sprint_tethered"]["v_max_mps"]), 3),
                "T_25A_N": round(float(perf["bollard_25A_44V"]["T_total_N"]), 1),
                "T_50A_48V_N": round(float(perf["bollard_50A_48V"]["T_total_N"]), 1),
                "endurance_2mps_min": round(float(perf["cruise_2_0mps"]["endurance_min_85pct"]), 1),
            }
        return ra_cache[r_key]

    # Mean blade chord/thickness ratio for Blevins added-mass water immersion frequency drop
    c_bar_mm = float(np.mean(best["peak_load_radial_50A_48V"]["chord_mm"]))
    t_bar_mm = float(np.mean(best["peak_load_radial_50A_48V"]["thick_mm"]))
    rho_sw = 1025.0

    # Squid V9.6 mass/pitch sensitivity (baseline = 4x 35g polymer props at X = -228 mm, CG_x = -80 mm, BG_z = 13.8 mm, M_rov = 9.40 kg)
    m_base_prop_g = 35.0
    lever_x_mm = -228.0 - (-80.0)  # -148 mm aft of CG

    evaluated: List[Dict[str, Any]] = []
    for mid, m in mats_raw.items():
        fea = ccx_res["materials"][mid]
        lc1 = fea["lc1_cont_25A"]
        lc2 = fea["lc2_shock_50A"]

        rho = float(m["density_kg_m3"])
        y_wet = float(m["yield_dry_MPa"]) * float(m["wet_strength_factor"])
        fat_lim = y_wet * float(m["fatigue_endurance_ratio"])
        sf_req = float(m["brittle_notch_sf_req"])
        is_brittle = float(m["elongation_pct"]) < 3.0

        # Safety Factors (Blade Root & Hub Cross-Pin Cradle separately!)
        sf_blade_shock = y_wet / max(lc2["vm_blade_p99_MPa"], 1e-3)
        sf_blade_peak = y_wet / max(lc2["vm_blade_max_MPa"], 1e-3)
        # For hub pin cradle, use p99.5 (captures real local bearing face stress without single-node BC corner artifact)
        hub_stress_ref = lc2["vm_hub_pin_p995_MPa"]
        sf_hub_pin_shock = y_wet / max(hub_stress_ref, 1e-3)
        sf_blade_fatigue = fat_lim / max(lc1["vm_blade_p99_MPa"], 1e-3)
        sf_hub_fatigue = fat_lim / max(lc1["vm_hub_pin_p995_MPa"], 1e-3)

        # Submerged Blevins added-mass natural frequency reduction:
        # m_water / m_blade ≈ (pi/4) * (rho_sw / rho) * (c_bar / t_bar) * 0.48 (3D finite-aspect tip relief)
        am_ratio = (math.pi / 4.0) * (rho_sw / rho) * (c_bar_mm / t_bar_mm) * 0.48
        f1_air = float(fea["f1_air_hz"] or 0.0)
        f1_wet = f1_air / math.sqrt(1.0 + am_ratio)
        # Modal pass: f1_wet must stay clear of 4x BPF (296 Hz) by >=20% (ideally > 355 Hz!)
        bpf_margin_ratio = f1_wet / f_bpf_hz

        # Tip clearance & hydroelastic pitch fidelity
        u_tip_mm = float(lc2["u_tip_max_mm"])
        u_rad_mm = float(lc2["u_tip_radial_mm"])
        tip_gap_rem_mm = 2.0 - max(0.0, u_rad_mm)  # 2.0 mm nominal tip gap in Ø100 mm Kort 19A
        abs_d_beta = abs(float(lc2["delta_beta_tip_deg"]))

        # Roughness-adjusted hydrodynamic efficiency
        r_perf = get_roughness_perf(float(m["ra_um"]))

        # Mass & Squid V9.6 trim impact
        mass_prop_g = vol_m3 * rho * 1000.0
        delta_mass_4x_g = 4.0 * (mass_prop_g - m_base_prop_g)
        # Static pitch shift: atan(delta_m * lever_x / (M_rov * BG_z))
        # Note: submerged weight delta uses (rho - rho_sw) / rho!
        delta_submerged_g = 4.0 * vol_m3 * (rho - rho_sw) * 1000.0 - 4.0 * (m_base_prop_g * (1.0 - rho_sw / 1150.0))
        pitch_shift_deg = math.degrees(math.atan2(delta_submerged_g * lever_x_mm, 9400.0 * 13.8))

        # Engineering Go/No-Go Verdict Logic
        reasons = []
        if sf_blade_shock < sf_req:
            reasons.append(f"Blade shock SF {sf_blade_shock:.2f}x < {sf_req:.1f}x")
        if sf_hub_pin_shock < sf_req:
            reasons.append(f"Ø2 pin hub SF {sf_hub_pin_shock:.2f}x < {sf_req:.1f}x")
        if sf_blade_fatigue < 1.5:
            reasons.append(f"Blade SW fatigue SF {sf_blade_fatigue:.2f}x < 1.5x")
        if sf_hub_fatigue < 1.25:
            reasons.append(f"Pin hub SW fatigue SF {sf_hub_fatigue:.2f}x < 1.25x")
        if abs_d_beta > 2.5:
            reasons.append(f"Pitch washout {lc2['delta_beta_tip_deg']:+.2f}° > 2.5°")
        if tip_gap_rem_mm < 1.2:
            reasons.append(f"Tip rub risk (gap {tip_gap_rem_mm:.2f}mm)")
        if 0.80 <= bpf_margin_ratio <= 1.20:
            reasons.append(f"Submerged f1={f1_wet:.0f}Hz near 4x BPF ({f_bpf_hz:.0f}Hz)")
        if is_brittle:
            reasons.append("Brittle resin (1.7% elong -> kelp/impact shatter risk)")

        # Distinguish PASS, CONDITIONAL (e.g. <=25A prototype or galvanic coating), FAIL
        if not reasons:
            verdict = "PASS"
            if "CAUTION" in str(m.get("galvanic_note", "")):
                verdict = "PASS (COAT)"
        elif (
            sf_blade_shock >= 1.5
            and sf_hub_pin_shock >= 1.15
            and not is_brittle
            and len([r for r in reasons if "Blade shock" in r or "Tip rub" in r]) == 0
        ):
            verdict = "MARGINAL (<=25A)"
        else:
            verdict = "FAIL"

        # Composite engineering ranking score (for clear top-pick selection)
        score = (
            (100.0 if verdict.startswith("PASS") else (35.0 if verdict.startswith("MARGINAL") else -100.0))
            + 18.0 * min(sf_blade_shock, 6.0)
            + 20.0 * min(sf_hub_pin_shock, 6.0)
            + 120.0 * (r_perf["eta0_sprint"] - 0.60)
            - 6.0 * abs_d_beta
            - 0.12 * float(m["est_usd_4x_set"])
            - (12.0 if "CAUTION" in str(m.get("galvanic_note", "")) else 0.0)
            - (18.0 if is_brittle else 0.0)
            - 1.8 * abs(pitch_shift_deg)
        )

        evaluated.append({
            "id": mid,
            "vendor": m["vendor"],
            "process": m["process"],
            "name": m["name"],
            "category": m["category"],
            "verdict": verdict,
            "reasons": reasons,
            "score": round(score, 1),
            "mass_prop_g": round(mass_prop_g, 1),
            "delta_mass_4x_g": round(delta_mass_4x_g, 0),
            "pitch_shift_deg": round(pitch_shift_deg, 2),
            "est_usd_4x_set": float(m["est_usd_4x_set"]),
            "yield_wet_MPa": round(y_wet, 1),
            "fatigue_wet_MPa": round(fat_lim, 1),
            "vm_blade_shock_p99_MPa": lc2["vm_blade_p99_MPa"],
            "vm_blade_shock_max_MPa": lc2["vm_blade_max_MPa"],
            "vm_hub_pin_shock_p995_MPa": hub_stress_ref,
            "vm_blade_cont_p99_MPa": lc1["vm_blade_p99_MPa"],
            "vm_hub_pin_cont_p995_MPa": lc1["vm_hub_pin_p995_MPa"],
            "sf_blade_shock": round(sf_blade_shock, 2),
            "sf_blade_peak": round(sf_blade_peak, 2),
            "sf_hub_pin_shock": round(sf_hub_pin_shock, 2),
            "sf_blade_fatigue": round(sf_blade_fatigue, 2),
            "sf_hub_fatigue": round(sf_hub_fatigue, 2),
            "sf_req": sf_req,
            "u_tip_shock_mm": u_tip_mm,
            "u_tip_cont_mm": lc1["u_tip_max_mm"],
            "delta_beta_shock_deg": lc2["delta_beta_tip_deg"],
            "delta_beta_cont_deg": lc1["delta_beta_tip_deg"],
            "tip_gap_rem_mm": round(tip_gap_rem_mm, 3),
            "f1_air_hz": round(f1_air, 1),
            "f1_wet_hz": round(f1_wet, 1),
            "f_bpf_50A_hz": round(f_bpf_hz, 1),
            "ra_um": float(m["ra_um"]),
            "eta0_sprint": r_perf["eta0_sprint"],
            "v_sprint_mps": r_perf["v_sprint_mps"],
            "T_25A_N": r_perf["T_25A_N"],
            "T_50A_48V_N": r_perf["T_50A_48V_N"],
            "endurance_2mps_min": r_perf["endurance_2mps_min"],
            "galvanic_note": m["galvanic_note"],
            "notes": m["notes"],
        })

    evaluated.sort(key=lambda r: r["score"], reverse=True)
    report = {
        "propeller_name": prop_cfg["name"],
        "stl_path": str(stl_path),
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "mesh": ccx_res["mesh"],
        "loads_applied": ccx_res["loads_applied"],
        "excitation_hz": {"shaft_1x_50A": round(f_shaft_hz, 1), "blade_pass_4x_50A": round(f_bpf_hz, 1)},
        "cross_pin_check": pin_check,
        "materials_ranked": evaluated,
    }
    out_json = out_dir / "prop_fea_trade_study.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n=== 12-MATERIAL 3D CALCULIX FEA + MARINE TRADE STUDY ===")
    print(f"  {'Material':<32} {'Vendor':<16} {'Verdict':<16} | {'SF_Bld':>6} {'SF_Pin':>6} {'SF_Fat':>6} | {'uTip':>6} {'dBeta':>6} {'f1_w':>6} | {'eta0':>5} {'Mass':>5} {'4x$':>5}")
    for r in evaluated:
        print(
            f"  {r['name'][:31]:<32} {r['vendor'][:15]:<16} {r['verdict']:<16} | "
            f"{r['sf_blade_shock']:>5.2f}x {r['sf_hub_pin_shock']:>5.2f}x {r['sf_blade_fatigue']:>5.2f}x | "
            f"{r['u_tip_shock_mm']:>5.2f}m {r['delta_beta_shock_deg']:>+5.2f}d {r['f1_wet_hz']:>5.0f}H | "
            f"{r['eta0_sprint']*100:>4.1f}% {r['mass_prop_g']:>4.0f}g ${r['est_usd_4x_set']:>4.0f}"
        )
    print(f"\nSaved trade study -> {out_json} (elapsed {report['elapsed_s']}s)")
    return report


if __name__ == "__main__":
    opt = json.loads((ROOT / "reports" / "prop_lab" / "bemt_optimization.json").read_text(encoding="utf-8"))
    prop_name = opt["best"]["prop"]["name"]
    stl = ROOT / "manufacturing" / "propellers" / f"Squid_V96_Prop_{prop_name}_CW.stl"
    run_propeller_fea_suite(
        stl_path=stl,
        bemt_json_path=ROOT / "reports" / "prop_lab" / "bemt_optimization.json",
        materials_yaml_path=Path(__file__).parent / "materials.yaml",
        out_dir=ROOT / "reports" / "prop_lab",
    )
