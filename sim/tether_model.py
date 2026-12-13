"""Project Squid V8.4 — Project-Local Directional Fathom Tether Drag Plugin.

Lives inside `Squid/sim/` (not `Environment/`) so project-specific tether assumptions stay
versioned with Project Squid. Loaded dynamically by `Environment/solvers/rov_hydrodynamics.py`
and `rov_control_sim.py` via `fluids.force_plugins` in `Squid/system.yaml`.

Physics:
  - Axial/trailing component (along vehicle surge): streamlined turbulent skin friction
    C_f * pi * d * L (much lower than normal cylinder drag when swimming forward!).
  - Cross-flow components (lateral sway / vertical heave / cross-currents): normal cylinder
    drag C_d_n * d * L_eff_normal.
  - Applied at Squid's streamlined torpedo tail-tip exit (-695, 0, 0 mm CAD) for clean arrow-like weathervane stability and near-zero pitch disturbance torque.
"""

from __future__ import annotations

import math
from typing import Any, Dict
import numpy as np


class SquidFathomTetherPlugin:
    name = "Fathom Slim Tether (15m, Ø4.0mm)"

    def __init__(self, cg_frd_m: np.ndarray, cfg: Dict[str, Any], rho: float = 1025.0) -> None:
        self.rho = float(rho)
        ax, ay, az = cfg.get("attach_xyz_mm", [-695.0, 0.0, 0.0])
        attach_frd = np.array([float(ax), -float(ay), -float(az)], dtype=np.float64) / 1000.0
        self.arm_frd = attach_frd - cg_frd_m

        self.d_m = float(cfg.get("diameter_mm", 4.0)) / 1000.0
        self.length_m = float(cfg.get("drag_length_m", 15.0))
        self.cf_axial = float(cfg.get("cf_axial", 0.025))
        self.cd_normal = float(cfg.get("cd_normal", 1.2))
        # Effective fraction of tether bowed perpendicular to cross-flow
        self.normal_eff_frac = float(cfg.get("normal_eff_frac", 0.18))

        self.dq_axial = 0.5 * self.rho * self.cf_axial * (math.pi * self.d_m * self.length_m)
        self.dq_normal = 0.5 * self.rho * self.cd_normal * (self.d_m * self.length_m * self.normal_eff_frac)

    def surge_drag_quad_coeff(self) -> float:
        """Steady straight-ahead trailing quadratic drag coeff N/(m/s)^2 for speed polar."""
        return float(self.dq_axial)

    def compute_body_wrench(
        self,
        pos_ned: np.ndarray,
        rot_mat: np.ndarray,
        nu_rel: np.ndarray,
        sim: Any,
    ) -> np.ndarray:
        """Return 6-DOF FRD tether drag force + weathervane torque about CG."""
        v_attach = nu_rel[:3] + np.cross(nu_rel[3:], self.arm_frd)
        fx = -self.dq_axial * abs(v_attach[0]) * v_attach[0]
        fy = -self.dq_normal * abs(v_attach[1]) * v_attach[1]
        fz = -self.dq_normal * abs(v_attach[2]) * v_attach[2]
        f_body = np.array([fx, fy, fz], dtype=np.float64)
        tau_body = np.cross(self.arm_frd, f_body)
        return np.concatenate([f_body, tau_body])


def create_force_plugin(design: Any, cfg: Dict[str, Any]) -> SquidFathomTetherPlugin:
    fl = design.fluids or {}
    cg_cad = fl.get("cg_mm", [-128.0, 0.0, -4.0])
    cg_frd = np.array([float(cg_cad[0]), -float(cg_cad[1]), -float(cg_cad[2])], dtype=np.float64) / 1000.0
    rho = float(fl.get("water_density_kg_m3", 1025.0))
    return SquidFathomTetherPlugin(cg_frd_m=cg_frd, cfg=cfg, rho=rho)
