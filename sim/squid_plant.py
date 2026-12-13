"""Project Squid V8.4 — High-Fidelity 6-DOF Subsea Plant, AM32 Propulsion, Dynamic Tether & Sensors.

Project-local simulation kernel living in `Squid/sim/` (loaded directly from `Squid/system.yaml`)
to prototype and validate Squid's ArduSub-compatible underactuated control architecture before
promoting reusable features to `Environment/`.

Physical upgrades over baseline Tier-1 Fossen model:
  1. Nonlinear quadratic propeller model (T = k_f * omega * |omega| * J_factor) with asymmetric
     forward/reverse thrust (195 N / 135 N), ESC deadband, spin-up inertia, and real-time AM32
     `ESC_TELEM` eRPM + phase current feedback.
  2. Depth-dependent cavitation thrust/efficiency derating per thruster using local cavitation
     number sigma_i(z, omega_i).
  3. Hull angle-of-attack normal lift + Munk moment + aft Kort-shroud / tailboom weathervane
     restoring moments.
  4. Multi-segment (8-node) dynamic tether catenary model from surface anchor to aft shackle
     with axial/normal drag, slight buoyancy, and slack/taut tension forces (also exported to 3D UI).
  5. Realistic sensor suite + Mahony/complementary observer (ICM42688 dual IMU noise/bias/prop
     vibration, wet Bar30 MS5837 depth sensor with toggle to simulate missing Bar30 / sealed baro,
     compass current disturbance, and AM32 eRPM telemetry).

Coordinate Convention:
  - World: NED (+X North, +Y East, +Z Down = depth in meters)
  - Body:  FRD (+X Forward, +Y Starboard, +Z Down) — identical to ArduSub / MAVLink.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import yaml


# ==============================================================================
# 1. Quaternion & Rotation Helpers (FRD <-> NED, scalar-first [w, x, y, z])
# ==============================================================================

def _cross3(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.array([
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ], dtype=np.float64)


def quat_normalize(q: np.ndarray) -> np.ndarray:
    """Unit-normalize quaternion on S^3 WITHOUT flipping hemisphere (keeps RK4 continuous across Yaw=180 deg!)."""
    n = float(np.linalg.norm(q))
    if n < 1e-12:
        return np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float64)
    return q / n


def quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ], dtype=np.float64)


def quat_conj(q: np.ndarray) -> np.ndarray:
    return np.array([q[0], -q[1], -q[2], -q[3]], dtype=np.float64)


def quat_to_rotmat(q: np.ndarray) -> np.ndarray:
    """Rotation matrix R (Body FRD -> World NED)."""
    w, x, y, z = q
    return np.array([
        [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - w * z),       2.0 * (x * z + w * y)],
        [2.0 * (x * y + w * z),       1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - w * x)],
        [2.0 * (x * z - w * y),       2.0 * (y * z + w * x),       1.0 - 2.0 * (x * x + y * y)],
    ], dtype=np.float64)


def quat_to_euler(q: np.ndarray) -> Tuple[float, float, float]:
    """Return ZYX (roll, pitch, yaw) in radians."""
    w, x, y, z = q
    roll = math.atan2(2.0 * (w * x + y * z), 1.0 - 2.0 * (x * x + y * y))
    sinp = max(-1.0, min(1.0, 2.0 * (w * y - z * x)))
    pitch = math.asin(sinp)
    yaw = math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))
    return roll, pitch, yaw


def euler_to_quat(roll: float, pitch: float, yaw: float) -> np.ndarray:
    cr, sr = math.cos(0.5 * roll), math.sin(0.5 * roll)
    cp, sp = math.cos(0.5 * pitch), math.sin(0.5 * pitch)
    cy, sy = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    return quat_normalize(np.array([
        cr * cp * cy + sr * sp * sy,
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy,
    ], dtype=np.float64))


def quat_deriv(q: np.ndarray, omega: np.ndarray) -> np.ndarray:
    w, x, y, z = q
    p, qy, r = omega
    return 0.5 * np.array([
        -x * p - y * qy - z * r,
         w * p + y * r  - z * qy,
         w * qy - x * r + z * p,
         w * r + x * qy - y * p,
    ], dtype=np.float64)


def wrap_pi(angle: float) -> float:
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def _cad_mm_to_frd_m(xyz_mm: List[float]) -> np.ndarray:
    return np.array([float(xyz_mm[0]), -float(xyz_mm[1]), -float(xyz_mm[2])], dtype=np.float64) / 1000.0


def _cad_dir_to_frd(d_cad: List[float]) -> np.ndarray:
    v = np.array([float(d_cad[0]), -float(d_cad[1]), -float(d_cad[2])], dtype=np.float64)
    return v / max(float(np.linalg.norm(v)), 1e-9)


# ==============================================================================
# 2. Dynamic Multi-Segment Tether Model (PBD Inextensible Cable + Water Drag)
# ==============================================================================

class DynamicTether:
    """50-segment (51-node) PBD Fathom tether with flexural bending stiffness, tail strain-relief & drag.

    Why 51-node PBD + bending stiffness:
      - 1.0 m segment resolution (vs 2.5 m) + polyurethane flexural stiffness eliminates sharp
        polygonal kinks both physically and visually (further Catmull-Rom smoothed in WebGL2).
      - Vectorized NumPy hydrodynamic drag keeps 50 Hz updates < 0.35 ms (400+ Hz SITL friendly).
      - Exits Squid's aft tailboom strain-relief boot smoothly along -X body before curving naturally
        into a floating buoyant catenary up to the surface marker buoy.
    """

    def __init__(
        self,
        *,
        attach_frd_m: np.ndarray,
        cg_frd_m: np.ndarray,
        length_m: float = 50.0,
        n_nodes: int = 51,
        diameter_mm: float = 4.0,
        rho: float = 1025.0,
        anchor_ned: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.cg_frd = cg_frd_m.copy()
        self.tail_attach_frd = attach_frd_m.copy()
        # Legacy dorsal tail-rail (+110mm CAD) kept as comparison toggle
        self.dorsal_attach_frd = _cad_mm_to_frd_m([-318.0, 0.0, 110.0])
        self.axial_attach_frd = np.array([float(attach_frd_m[0]), 0.0, float(cg_frd_m[2])], dtype=np.float64)
        self.attach_mode = "axial"  # "axial" (V8.8 CAD tail-tip) | "dorsal" (legacy +110mm dorsal rail)
        self.attach_frd = self.tail_attach_frd.copy()
        self.arm_frd = self.attach_frd - self.cg_frd

        self.length_m = float(length_m)
        self.n_nodes = max(16, int(n_nodes))
        self.n_segs = self.n_nodes - 1
        self.seg_len = self.length_m / self.n_segs
        self.d_m = float(diameter_mm) / 1000.0
        self.rho = float(rho)
        self.anchor_ned = np.array(anchor_ned, dtype=np.float64)

        # Blue Robotics Fathom tether: slightly positively buoyant in fresh/seawater (~+0.035 N/m)
        self.node_mass = 0.28 * self.seg_len
        self.buoy_per_node_ned = np.array([0.0, 0.0, -0.035 * self.seg_len], dtype=np.float64)
        self.cd_normal = 1.15
        self.cf_axial = 0.025

        self.nodes_pos = np.zeros((self.n_nodes, 3), dtype=np.float64)
        self.nodes_vel = np.zeros((self.n_nodes, 3), dtype=np.float64)
        self.last_tension_N = 0.0
        self.last_drag_N = 0.0
        self.enabled = True
        self.auto_payout = False  # True = topside tender pays out slack (open-water benchmark mode)
        self.reset(np.array([0.0, 0.0, 3.5]), np.eye(3))

    def set_attach_mode(self, mode: str) -> None:
        if mode == "dorsal":
            self.attach_mode = "dorsal"
            self.attach_frd = self.dorsal_attach_frd.copy()
        else:
            self.attach_mode = "axial"
            self.attach_frd = self.tail_attach_frd.copy()
        self.arm_frd = self.attach_frd - self.cg_frd

    def reset(self, rov_pos_ned: np.ndarray, rot_mat: np.ndarray) -> None:
        attach_ned = rov_pos_ned + rot_mat @ self.arm_frd
        aft_dir = rot_mat @ np.array([-1.0, 0.0, 0.0], dtype=np.float64)
        span = float(np.linalg.norm(attach_ned - self.anchor_ned))
        slack_bow = min(5.0, max(1.2, 0.16 * max(0.0, self.length_m - span)))
        # Smooth sweeping floating S-curve behind Squid's tailboom (zero kinks on spawn)
        for i in range(self.n_nodes):
            s = i / self.n_segs
            p = (1.0 - s) * self.anchor_ned + s * attach_ned
            bow = math.sin(math.pi * s)
            p = p + aft_dir * (slack_bow * bow * (0.45 + 0.55 * s))
            # Gentle lateral drift arc so tether looks natural from chase & orbit cameras
            p[1] += 0.32 * slack_bow * math.sin(2.0 * math.pi * s) * bow
            # Positively buoyant tether arches gracefully near mid-depth rather than dropping straight down
            p[2] = max(0.08, p[2] + 0.30 * slack_bow * bow)
            self.nodes_pos[i] = p
        self.nodes_pos[0] = self.anchor_ned
        self.nodes_pos[-1] = attach_ned
        self.nodes_vel[:] = 0.0
        self.last_tension_N = 0.0
        self.last_drag_N = 0.0

    def step_and_wrench(
        self,
        rov_pos_ned: np.ndarray,
        rot_mat: np.ndarray,
        nu_rov: np.ndarray,
        v_current_ned: np.ndarray,
        dt: float,
    ) -> np.ndarray:
        """Advance 51-node PBD+bending tether with vectorized water drag & return 6-DOF FRD wrench."""
        if not self.enabled:
            self.last_tension_N = 0.0
            self.last_drag_N = 0.0
            return np.zeros(6, dtype=np.float64)

        attach_ned = rov_pos_ned + rot_mat @ self.arm_frd
        v_attach_body = nu_rov[:3] + _cross3(nu_rov[3:], self.arm_frd)
        v_attach_ned = rot_mat @ v_attach_body

        # Effective segment length (auto_payout extends gracefully during long benchmark runs)
        span = float(np.linalg.norm(attach_ned - self.anchor_ned))
        eff_len = max(self.length_m, span * 1.15) if self.auto_payout else self.length_m
        seg_l = eff_len / self.n_segs

        # 1. Vectorized hydrodynamic drag + gentle positive buoyancy on interior nodes
        prev_pos = self.nodes_pos.copy()
        self.nodes_pos[0] = self.anchor_ned
        self.nodes_vel[0] = 0.0
        self.nodes_pos[-1] = attach_ned
        self.nodes_vel[-1] = v_attach_ned

        dp = prev_pos[1:] - prev_pos[:-1]
        dist = np.linalg.norm(dp, axis=1, keepdims=True)
        t_hat = dp / np.maximum(dist, 1e-6)
        v_seg = 0.5 * (self.nodes_vel[:-1] + self.nodes_vel[1:]) - v_current_ned
        v_ax_s = np.sum(v_seg * t_hat, axis=1, keepdims=True)
        v_ax = v_ax_s * t_hat
        v_n = v_seg - v_ax
        l_wet = np.minimum(seg_l, np.maximum(0.10, dist))
        f_ax = -0.5 * self.rho * self.cf_axial * (math.pi * self.d_m * l_wet) * np.abs(v_ax_s) * v_ax
        f_n = -0.5 * self.rho * self.cd_normal * (self.d_m * l_wet) * np.linalg.norm(v_n, axis=1, keepdims=True) * v_n
        f_d = f_ax + f_n

        drag_mid = 0.5 * (f_d[:-1] + f_d[1:])
        a_mid = (drag_mid + self.buoy_per_node_ned) / self.node_mass
        a_mag = np.linalg.norm(a_mid, axis=1, keepdims=True)
        a_mid = np.where(a_mag > 28.0, a_mid * (28.0 / np.maximum(a_mag, 1e-6)), a_mid)

        self.nodes_vel[1:-1] = (self.nodes_vel[1:-1] + a_mid * dt) * 0.945
        self.nodes_pos[1:-1] = prev_pos[1:-1] + self.nodes_vel[1:-1] * dt
        self.nodes_pos[1:-1, 2] = np.clip(self.nodes_pos[1:-1, 2], 0.05, 17.85)

        # 2. Flexural bending stiffness (polyurethane jacket curvature smoothing) + aft tail strain-relief
        aft_unit = rot_mat @ np.array([-1.0, 0.0, 0.0], dtype=np.float64)
        p_aft_1 = attach_ned + aft_unit * min(0.35, 0.45 * seg_l)
        p_aft_2 = attach_ned + aft_unit * min(0.75, 0.90 * seg_l)
        pos = self.nodes_pos
        n_m1 = self.n_nodes - 1
        # Soft Laplacian bending passes eliminate sharp polygonal folds & distribute curvature smoothly
        for _ in range(3):
            pos[1:-1] += 0.18 * (0.5 * (pos[:-2] + pos[2:]) - pos[1:-1])
            pos[-2] += 0.14 * (p_aft_1 - pos[-2])
            if n_m1 >= 3:
                pos[-3] += 0.06 * (p_aft_2 - pos[-3])

        # 3. Inextensible PBD distance constraint projection (14 Gauss-Seidel passes, alternating sweep!)
        for it in range(14):
            pos[0] = self.anchor_ned
            pos[-1] = attach_ned
            idx_iter = range(self.n_segs) if (it % 2 == 0) else range(self.n_segs - 1, -1, -1)
            for i in idx_iter:
                dx = pos[i + 1, 0] - pos[i, 0]
                dy = pos[i + 1, 1] - pos[i, 1]
                dz = pos[i + 1, 2] - pos[i, 2]
                d = math.sqrt(dx * dx + dy * dy + dz * dz)
                if d > seg_l and d > 1e-6:
                    fac = (d - seg_l) / d
                    cx = dx * fac
                    cy = dy * fac
                    cz = dz * fac
                    if i == 0:
                        pos[1, 0] -= cx; pos[1, 1] -= cy; pos[1, 2] -= cz
                    elif i + 1 == n_m1:
                        pos[i, 0] += cx; pos[i, 1] += cy; pos[i, 2] += cz
                    else:
                        pos[i, 0] += 0.5 * cx; pos[i, 1] += 0.5 * cy; pos[i, 2] += 0.5 * cz
                        pos[i + 1, 0] -= 0.5 * cx; pos[i + 1, 1] -= 0.5 * cy; pos[i + 1, 2] -= 0.5 * cz

        # Final subtle smoothness pass + seabed/surface clamp + velocity update
        pos[1:-1] += 0.06 * (0.5 * (pos[:-2] + pos[2:]) - pos[1:-1])
        pos[1:-1, 2] = np.clip(pos[1:-1, 2], 0.05, 17.85)
        self.nodes_vel[1:-1] = (pos[1:-1] - prev_pos[1:-1]) / max(dt, 1e-4)

        # 4. Physical force transmitted to Squid at the aft tether shackle:
        v_rel_att = v_attach_body - (rot_mat.T @ v_current_ned)
        dq_ax = 0.5 * self.rho * self.cf_axial * (math.pi * self.d_m * 15.0)
        dq_n = 0.5 * self.rho * self.cd_normal * (self.d_m * 15.0 * 0.18)
        f_drag_body = np.array([
            -dq_ax * abs(v_rel_att[0]) * v_rel_att[0],
            -dq_n * abs(v_rel_att[1]) * v_rel_att[1],
            -dq_n * abs(v_rel_att[2]) * v_rel_att[2],
        ], dtype=np.float64)
        self.last_drag_N = float(np.linalg.norm(f_drag_body))

        # Leash tension ONLY when ROV approaches full payout length
        f_leash_ned = np.zeros(3, dtype=np.float64)
        if not self.auto_payout and span > (eff_len * 0.96):
            over = span - (eff_len * 0.96)
            u_to_anchor = (self.anchor_ned - attach_ned) / max(span, 1e-6)
            v_away = -float(np.dot(v_attach_ned, u_to_anchor))
            t_mag = min(220.0, max(0.0, 95.0 * over + 28.0 * max(0.0, v_away)))
            f_leash_ned = t_mag * u_to_anchor
            self.last_tension_N = t_mag
        else:
            self.last_tension_N = self.last_drag_N

        f_body = f_drag_body + (rot_mat.T @ f_leash_ned)
        tau_body = _cross3(self.arm_frd, f_body)
        return np.concatenate([f_body, tau_body])


# ==============================================================================
# 3. Sensor Measurements & Onboard State Estimator (ArduSub EKF3 Surrogate)
# ==============================================================================

@dataclass
class SensorPacket:
    t: float
    gyro_body: np.ndarray           # rad/s (ICM42688)
    accel_body: np.ndarray          # m/s^2 specific force (ICM42688)
    mag_body: np.ndarray            # normalized magnetic field vector
    depth_m: float                  # m (Bar30 wet sensor, or stuck internal baro if disabled!)
    depth_valid: bool               # True if wet Bar30 is installed & healthy
    esc_erpm: np.ndarray            # Electrical/mechanical RPM reported by AM32 ESC_TELEM
    esc_current_a: np.ndarray       # Per-motor current estimate (A)
    pack_v: float                   # INA238 12S voltage
    pack_a: float                   # Pack total current
    bilge_leak_flag: bool           # LM393 comparator flag (PDU J8 Pin 4)


@dataclass
class EstimatedState:
    quat: np.ndarray                # Estimated body attitude [w, x, y, z]
    euler_rad: Tuple[float, float, float]
    omega_body: np.ndarray          # Filtered gyro rates [p, q, r] rad/s
    depth_m: float                  # Estimated depth (m)
    vz_ned: float                   # Estimated vertical speed (+down, m/s)
    u_est: float                    # Estimated forward speed (m/s, open-loop from RPM + accel)
    depth_valid: bool
    pos_ned_hint: np.ndarray        # External position reference (for mission track-hold tests)
    thruster_health_est: np.ndarray # Fault-detector output (1=OK, 0=FAULT) from AM32 ESC_TELEM!


class OnboardObserver:
    """Mahony AHRS + Bar30 alpha-beta depth observer + eRPM forward-speed estimator."""

    def __init__(self, prop_pitch_m: float = 0.126, drag_quad_x: float = 12.5, max_rpm: float = 4973.0) -> None:
        self.prop_pitch_m = prop_pitch_m
        self.drag_quad_x = drag_quad_x
        self.max_rpm = max_rpm
        self.reset()

    def reset(self, depth_m: float = 2.0, yaw_rad: float = 0.0) -> None:
        self.q = euler_to_quat(0.0, 0.0, yaw_rad)
        self.gyro_bias_est = np.zeros(3, dtype=np.float64)
        self.omega_filt = np.zeros(3, dtype=np.float64)
        self.depth_est = float(depth_m)
        self.vz_est = 0.0
        self.u_est = 0.0
        self._last_depth_sample = float(depth_m)
        self.fault_timers = np.zeros(4, dtype=np.float64)
        self.health_est = np.ones(4, dtype=np.float64)
        self.probe_timers = np.zeros(4, dtype=np.float64)

    def clear_thruster_fault(self, idx: int) -> None:
        if 0 <= idx < len(self.health_est):
            self.health_est[idx] = 1.0
            self.fault_timers[idx] = 0.0
            self.probe_timers[idx] = 0.0

    def get_recovery_probe_mask(self) -> np.ndarray:
        """Returns 1.0 for faulted motors currently in a brief periodic AM32 spin-up recovery probe."""
        mask = np.zeros(4, dtype=np.float64)
        for i in range(4):
            if self.health_est[i] < 0.5 and (self.probe_timers[i] % 1.4) >= 1.15:
                mask[i] = 1.0
        return mask

    def update(
        self,
        sens: SensorPacket,
        u_dshot_cmd: np.ndarray,
        pos_ned_ext: np.ndarray,
        dt: float,
    ) -> EstimatedState:
        # 1. Low-pass filter gyro (mimics ArduSub INS_GYRO_FILTER ~25 Hz)
        alpha_g = min(1.0, dt / 0.015)
        self.omega_filt += alpha_g * (sens.gyro_body - self.omega_filt)

        # 2. Mahony complementary quaternion AHRS with EKF3-style acceleration gating!
        #    Hard forward surge acceleration (|a| >> g) looks like nose-up tilt to a naive accel
        #    vector — smoothly gate down accel tilt trust whenever ||a|| deviates from 1g!
        R_est = quat_to_rotmat(self.q)
        acc_norm = float(np.linalg.norm(sens.accel_body))
        err_vec = np.zeros(3, dtype=np.float64)
        g_dev = abs(acc_norm - 9.80665)
        if acc_norm > 4.0 and g_dev < 3.5:
            # Smooth Gaussian-like trust weight: 1.0 near 1g, drops to ~0.04 under hard acceleration
            w_acc = math.exp(-((g_dev / 0.85) ** 2))
            a_meas = sens.accel_body / acc_norm
            a_pred = R_est.T @ np.array([0.0, 0.0, -1.0])
            err_vec += np.cross(a_meas, a_pred) * (1.25 * w_acc)

        mag_norm = float(np.linalg.norm(sens.mag_body))
        if mag_norm > 0.2:
            m_meas = sens.mag_body / mag_norm
            # Reference Earth field pointing North (+X NED)
            m_world = R_est @ m_meas
            m_horiz = np.array([m_world[0], m_world[1], 0.0])
            mh_n = float(np.linalg.norm(m_horiz))
            if mh_n > 1e-4:
                m_ref_world = np.array([1.0, 0.0, 0.0])
                # Horizontal heading correction around NED Z
                yaw_corr_ned = np.cross(m_horiz / mh_n, m_ref_world)
                err_vec += (R_est.T @ yaw_corr_ned) * 0.9

        self.gyro_bias_est -= 0.03 * err_vec * dt
        omega_corr = sens.gyro_body - self.gyro_bias_est + err_vec
        self.q = quat_normalize(self.q + quat_deriv(self.q, omega_corr) * dt)

        # 3. Depth + vertical velocity observer (Bar30 + rotated accel prediction)
        R_est = quat_to_rotmat(self.q)
        # World linear accel Z: (R * specific_force)_z + g
        az_world = float((R_est @ sens.accel_body)[2]) + 9.80665
        az_world = float(np.clip(az_world, -6.0, 6.0))
        self.depth_est += self.vz_est * dt + 0.5 * az_world * dt * dt
        self.vz_est += az_world * dt

        if sens.depth_valid:
            innov = sens.depth_m - self.depth_est
            self.depth_est += 0.28 * innov
            self.vz_est += 0.75 * innov
            # Mild velocity damping to reject accel drift
            self.vz_est *= max(0.0, 1.0 - 0.15 * dt)
        else:
            # Sealed internal barometer reads ~0m constantly -> observer drifts!
            innov = sens.depth_m - self.depth_est
            self.depth_est += 0.08 * innov
            self.vz_est *= max(0.0, 1.0 - 0.4 * dt)

        # 4. Forward speed observer (Squid has no DVL -> estimate u from mean AM32 RPM!)
        # Steady equilibrium: thrust(rpm, u) ~ drag(u). Pitch speed v_p = (rpm/60)*pitch_m.
        mean_rpm = float(np.mean(sens.esc_erpm))
        v_pitch_cmd = (mean_rpm / 60.0) * self.prop_pitch_m
        # Empirically calibrated slip ratio for Squid's shrouded props (~0.52 of pitch speed)
        u_rpm_target = 0.52 * v_pitch_cmd
        self.u_est += min(1.0, dt / 0.45) * (u_rpm_target - self.u_est)

        # 5. Real-time N-1 thruster fault detector using AM32 ESC_TELEM eRPM!
        #    - If commanded |u| > 0.12 for >= 0.18s while |rpm| < 180 -> latch fault.
        #    - Periodic recovery probe timer lets faulted motors auto-recover if a snag/ESC fault clears!
        for i in range(min(len(u_dshot_cmd), len(self.fault_timers))):
            cmd_mag = abs(float(u_dshot_cmd[i]))
            rpm_mag = abs(float(sens.esc_erpm[i]))
            if self.health_est[i] < 0.5:
                self.probe_timers[i] += dt
                if rpm_mag > 260.0:
                    self.health_est[i] = 1.0
                    self.fault_timers[i] = 0.0
                    self.probe_timers[i] = 0.0
            else:
                self.probe_timers[i] = 0.0
                if cmd_mag > 0.12 and rpm_mag < 180.0:
                    self.fault_timers[i] += dt
                    if self.fault_timers[i] >= 0.18:
                        self.health_est[i] = 0.0
                else:
                    self.fault_timers[i] = max(0.0, self.fault_timers[i] - 2.0 * dt)

        return EstimatedState(
            quat=self.q.copy(),
            euler_rad=quat_to_euler(self.q),
            omega_body=self.omega_filt.copy(),
            depth_m=float(self.depth_est),
            vz_ned=float(self.vz_est),
            u_est=float(self.u_est),
            depth_valid=sens.depth_valid,
            pos_ned_hint=pos_ned_ext.copy(),
            thruster_health_est=self.health_est.copy(),
        )


# ==============================================================================
# 4. High-Fidelity 6-DOF Squid Subsea Plant
# ==============================================================================

class SquidPlant:
    """High-fidelity 6-DOF Fossen + nonlinear AM32 thruster + dynamic tether + sensor plant."""

    def __init__(self, manifest_path: str | Path, *, seed: int = 42) -> None:
        self.manifest_path = Path(manifest_path).resolve()
        self.cfg = yaml.safe_load(self.manifest_path.read_text(encoding="utf-8"))
        self.project_name = self.cfg.get("project", {}).get("name", "Project Squid V8.4")
        self.rng = np.random.default_rng(seed)

        fl = self.cfg["fluids"]
        self.rho = float(fl.get("water_density_kg_m3", 1025.0))
        self.g = 9.80665
        self.m = float(fl.get("mass_kg", 17.20))
        self.vol_default_m3 = float(fl.get("displaced_volume_L", 17.42)) / 1000.0
        self.vol_m3 = self.vol_default_m3
        self.W_grav = self.m * self.g
        self.B_buoy = self.rho * self.g * self.vol_m3

        self.cg_frd = _cad_mm_to_frd_m(fl.get("cg_mm", [-128.0, 0.0, -4.0]))
        self.cb_frd = _cad_mm_to_frd_m(fl.get("cb_mm", [-128.0, 0.0, +10.5]))
        self.r_cb = self.cb_frd - self.cg_frd

        I_rb = np.array(fl.get("inertia_kg_m2", [0.22, 0.92, 0.92]), dtype=np.float64)
        disp_m = self.rho * self.vol_m3
        M_rb = np.array([self.m, self.m, self.m, I_rb[0], I_rb[1], I_rb[2]], dtype=np.float64)
        M_a = np.array([
            0.14 * disp_m,
            0.85 * disp_m,
            0.85 * disp_m,
            0.12 * I_rb[0],
            0.65 * I_rb[1],
            0.65 * I_rb[2],
        ], dtype=np.float64)
        self.M_rb_diag = M_rb
        self.M_a_diag = M_a
        self.M_diag = M_rb + M_a
        self.M_inv = 1.0 / self.M_diag

        dims = fl.get("hull_dims_m", {})
        self.hull_length = float(dims.get("length", 0.89))
        self.hull_width = float(dims.get("width", 0.335))
        self.hull_height = float(dims.get("height", 0.345))
        a_front = float(dims.get("frontal_area_m2", 0.044))
        a_side = float(dims.get("side_area_m2", 0.185))
        a_plan = float(dims.get("plan_area_m2", 0.175))
        cd_x = float(dims.get("cd_surge", 0.38))
        cd_y = float(dims.get("cd_sway", 1.15))
        cd_z = float(dims.get("cd_heave", 1.15))

        dq_x = 0.5 * self.rho * cd_x * a_front
        dq_y = 0.5 * self.rho * cd_y * a_side
        dq_z = 0.5 * self.rho * cd_z * a_plan
        r_eff = 0.25 * (self.hull_width + self.hull_height)
        l_eff = 0.32 * self.hull_length
        dq_k = 0.5 * self.rho * 0.9 * (a_side * 0.25) * (r_eff ** 3) + 0.35
        dq_m = 0.5 * self.rho * 1.1 * a_plan * (l_eff ** 3) + 1.8
        dq_n = 0.5 * self.rho * 1.1 * a_side * (l_eff ** 3) + 1.8

        self.D_quad = np.array([dq_x, dq_y, dq_z, dq_k, dq_m, dq_n], dtype=np.float64)
        self.D_lin = np.array([0.18 * dq_x, 0.30 * dq_y, 0.30 * dq_z, 0.35 * dq_k, 0.35 * dq_m, 0.35 * dq_n], dtype=np.float64)

        # Calibrate surge drag (pressure + ITTC-57 Re-scaled viscous) & zero-AoA hydrodynamic lift
        # directly from the most up-to-date OpenFOAM RANS CFD report when available!
        self.cfd_enabled = False
        self.cfd_u_ref = 3.5
        self.cfd_re_ref = 3.2e6
        self.cfd_cf_ref = 0.075 / ((math.log10(self.cfd_re_ref) - 2.0) ** 2)
        self.cfd_kp_fwd = dq_x * 0.90
        self.cfd_kv0 = dq_x * 0.10
        self.cfd_rev_pressure_mult = 1.22
        self.cfd_u_stokes = 0.15
        self.cfd_k_lift0_frd = 0.0
        self.cfd_k_pitch0 = 0.0
        self.cfd_summary: Dict[str, Any] = {
            "source": "system.yaml analytical",
            "speed_mps": 3.5,
            "drag_total_N": round(dq_x * 3.5 * 3.5, 2),
            "cd_stl": round(cd_x, 4),
            "frontal_area_m2": round(a_front, 5),
            "quad_drag_kg_m": round(dq_x, 4),
        }
        self._load_cfd_drag_model(a_front, cd_x)

        # Slender-body / Kort-shroud weathervane stabilization + hull normal lift
        # Only needs to overcome added-mass Munk moment (M_a_trans - M_a_x) with ~30% static margin!
        munk_p = max(0.0, float(self.M_a_diag[2] - self.M_a_diag[0]))
        munk_y = max(0.0, float(self.M_a_diag[1] - self.M_a_diag[0]))
        self.c_fin_pitch = munk_p * 1.32 + 2.2
        self.c_fin_yaw = munk_y * 1.32 + 2.2
        # Cross-flow lift generated by 4x Kort ducts + hull at angle of attack (N / (m/s)^2)
        self.c_lift_z = 0.5 * self.rho * 0.24 * a_plan
        self.c_lift_y = 0.5 * self.rho * 0.24 * a_side

        # Battery & propulsion parameters
        batt = fl["battery"]
        self.v_nom = float(batt.get("nominal_v", 44.4))
        self.cap_ah = float(batt.get("capacity_ah", 10.0))
        self.esr = float(batt.get("esr_ohm", 0.055))
        self.p_avionics = float(batt.get("avionics_power_w", 30.0))
        self.bus_current_limit_a = float(batt.get("bus_current_limit_a", 95.0))

        prop = fl.get("propulsion", {})
        self.eta_tot = float(prop.get("propulsive_eff", 0.52))
        self.v_i0 = float(prop.get("bollard_induced_vel_mps", 2.1))

        # Thrusters & 6x4 CAD allocation matrix
        self.thrusters = fl["thrusters"]
        self.n_t = len(self.thrusters)
        B_cols = []
        self.thruster_arms = []
        self.thruster_dirs = []
        for t in self.thrusters:
            p_frd = _cad_mm_to_frd_m(t["pos_mm"])
            d_frd = _cad_dir_to_frd(t["dir"])
            r_arm = p_frd - self.cg_frd
            spin = float(t.get("spin", 1.0))
            k_tau = float(t.get("k_torque_m", 0.020))
            torque_per_n = np.cross(r_arm, d_frd) + spin * k_tau * d_frd
            B_cols.append(np.concatenate([d_frd, torque_per_n]))
            self.thruster_arms.append(r_arm)
            self.thruster_dirs.append(d_frd)

        self.B = np.column_stack(B_cols)
        self.max_fwd = np.array([float(t.get("max_fwd_N", 195.0)) for t in self.thrusters], dtype=np.float64)
        self.max_rev = np.array([float(t.get("max_rev_N", 135.0)) for t in self.thrusters], dtype=np.float64)
        self.spin = np.array([float(t.get("spin", 1.0)) for t in self.thrusters], dtype=np.float64)
        self.k_torque = np.array([float(t.get("k_torque_m", 0.020)) for t in self.thrusters], dtype=np.float64)
        self.kv = float(self.thrusters[0].get("kv", 140.0))
        self.prop_dia_m = float(self.thrusters[0].get("prop_dia_m", 0.120))
        self.prop_pitch_ratio = float(self.thrusters[0].get("prop_pitch_ratio", 1.05))
        self.prop_pitch_m = self.prop_dia_m * self.prop_pitch_ratio
        self.max_loaded_rpm = self.kv * self.v_nom * 0.80  # ~4973 RPM
        self.v_pitch_max = (self.max_loaded_rpm / 60.0) * self.prop_pitch_m
        self.tau_motor_s = 0.095  # Mechanical + ESC spin-up time constant
        self.esc_deadband = 0.025

        # Dynamic 8-segment tether attached at Squid's aft tether rail (-318, 0, +110 mm CAD)
        tether_cfg = {}
        for fp in fl.get("force_plugins", []):
            if isinstance(fp, dict) and "tether" in str(fp.get("path", "")).lower():
                tether_cfg = fp.get("config", {})
        attach_frd = _cad_mm_to_frd_m(tether_cfg.get("attach_xyz_mm", [-318.0, 0.0, 110.0]))
        self.tether = DynamicTether(
            attach_frd_m=attach_frd,
            cg_frd_m=self.cg_frd,
            length_m=50.0,  # BOM GSE-01 default 50m Blue Robotics Fathom Slim 1-Pair Tether (Ø4.0 mm)
            diameter_mm=float(tether_cfg.get("diameter_mm", 4.0)),
            rho=self.rho,
        )

        # Sensor realism flags
        self.realistic_sensors = True
        self.bar30_installed = True
        self.trim_neutral_bom = False  # False = system.yaml (+6.4 N); True = BOM (+0.5 N / +50g)

        self.reset()

    def _load_cfd_drag_model(self, a_front_fallback: float, cd_fallback: float) -> None:
        """Load the latest OpenFOAM RANS CFD run (`reports/env_dossier/openfoam_drag_report.json`).

        Splits surge drag into exact form/pressure drag (~U^2) + ITTC-57 Reynolds-scaled viscous
        skin friction (anchored to 0.00% error at the CFD run speed U_ref), plus zero-AoA
        hydrodynamic lift and chin-pod drag pitching moment from the CFD surface integration.
        """
        cfd_path = self.manifest_path.parent / "reports" / "env_dossier" / "openfoam_drag_report.json"
        if not cfd_path.exists():
            return
        try:
            cfd = json.loads(cfd_path.read_text(encoding="utf-8"))
        except Exception:
            return
        fd_tot = float(cfd.get("drag_total_N", 0.0))
        u_ref = float(cfd.get("speed_mps", 0.0))
        if fd_tot <= 0.0 or u_ref <= 0.1:
            return

        rho_ref = float(cfd.get("rho_kg_m3", 1025.0))
        rho_scale = self.rho / max(rho_ref, 1.0)
        fd_p = float(cfd.get("drag_pressure_N", fd_tot * 0.90))
        fd_v = float(cfd.get("drag_viscous_N", max(0.0, fd_tot - fd_p)))
        re_ref = max(1e5, float(cfd.get("reynolds_number", 3.2e6)))
        a_front_cfd = float(cfd.get("frontal_area_stl_m2", a_front_fallback))
        cd_cfd = float(cfd.get("cd_stl", cd_fallback))
        lift_z_cad = float(cfd.get("lift_z_N", 0.0))

        # Chin Lumen pod drag acts below CG (CAD Z ~ -0.083 m -> FRD +Z below CG -> subtle nose-down moment)
        k_chin_pitch = 0.0
        for comp in cfd.get("components", []):
            if "chin_lumen" in str(comp.get("name", "")).lower():
                chin_fd = float(comp.get("drag_total_N", 0.0))
                z_cad = -0.083
                for hs in cfd.get("drag_hotspots", []):
                    if "chin_lumen" in str(hs.get("patch", "")).lower():
                        xyz = hs.get("xyz_m", [])
                        if len(xyz) == 3:
                            z_cad = float(xyz[2])
                            break
                z_arm_frd = (-z_cad) - float(self.cg_frd[2])
                # Drag force is -X -> tau_y = z_arm_frd * (-F_chin)
                k_chin_pitch = -z_arm_frd * (chin_fd / (u_ref * u_ref)) * rho_scale
                break

        self.cfd_enabled = True
        self.cfd_u_ref = u_ref
        self.cfd_re_ref = re_ref
        self.cfd_cf_ref = 0.075 / ((math.log10(re_ref) - 2.0) ** 2)
        self.cfd_kp_fwd = (fd_p / (u_ref * u_ref)) * rho_scale
        self.cfd_kv0 = (fd_v / (u_ref * u_ref)) * rho_scale
        # OpenFOAM CAD +Z is UP -> negate for FRD +Z down
        self.cfd_k_lift0_frd = -(lift_z_cad / (u_ref * u_ref)) * rho_scale
        self.cfd_k_pitch0 = k_chin_pitch

        # Sync surge drag diagonal with exact OpenFOAM total drag (no double-counted linear parasite!)
        self.D_quad[0] = (fd_tot / (u_ref * u_ref)) * rho_scale
        self.D_lin[0] = 0.0
        self.cfd_summary = {
            "source": "OpenFOAM RANS (k-w SST)",
            "speed_mps": round(u_ref, 2),
            "rho_kg_m3": round(rho_ref, 1),
            "drag_total_N": round(fd_tot * rho_scale, 2),
            "drag_pressure_N": round(fd_p * rho_scale, 2),
            "drag_viscous_N": round(fd_v * rho_scale, 2),
            "lift_z_N": round(lift_z_cad * rho_scale, 2),
            "cd_stl": round(cd_cfd, 4),
            "frontal_area_m2": round(a_front_cfd, 5),
            "quad_drag_kg_m": round(float(self.D_quad[0]), 4),
            "cells": int(cfd.get("mesh", {}).get("cells", 0)),
        }

    def hull_surge_drag_N(self, u_rel: float) -> Tuple[float, float, float]:
        """Return signed surge drag force (total, pressure, viscous) in FRD +X resisting `u_rel`."""
        if not self.cfd_enabled:
            ft = -(self.D_lin[0] * u_rel + self.D_quad[0] * abs(u_rel) * u_rel)
            return ft, ft * 0.9, ft * 0.1
        au = abs(u_rel)
        u_eff = au if au >= self.cfd_u_stokes else self.cfd_u_stokes
        re = max(5e4, self.cfd_re_ref * (u_eff / self.cfd_u_ref))
        cf_ratio = min(1.85, max(0.75, (0.075 / ((math.log10(re) - 2.0) ** 2)) / self.cfd_cf_ref))
        kp = self.cfd_kp_fwd if u_rel >= 0.0 else (self.cfd_kp_fwd * self.cfd_rev_pressure_mult)
        kv = self.cfd_kv0 * cf_ratio
        fp = -kp * u_eff * u_rel
        fv = -kv * u_eff * u_rel
        return fp + fv, fp, fv

    def set_buoyancy_trim(self, neutral_bom: bool) -> None:
        """Toggle between system.yaml (+6.4 N) and BOM saltwater trim (+0.5 N / +50g)."""
        self.trim_neutral_bom = bool(neutral_bom)
        if self.trim_neutral_bom:
            self.B_buoy = self.W_grav + 0.50  # +50 g positive trim per BOM WTE-11
        else:
            self.B_buoy = self.rho * self.g * self.vol_default_m3

    def reset(self, depth_m: float = 3.0, yaw_rad: float = 0.0, pos_xy: Tuple[float, float] = (0.0, 0.0)) -> None:
        self.t = 0.0
        self.pos = np.array([float(pos_xy[0]), float(pos_xy[1]), float(depth_m)], dtype=np.float64)
        self.quat = euler_to_quat(0.0, 0.0, yaw_rad)
        self.nu = np.zeros(6, dtype=np.float64)
        self.dshot_cmd = np.zeros(self.n_t, dtype=np.float64)
        self.rpm_act = np.zeros(self.n_t, dtype=np.float64)
        self.thrust_act = np.zeros(self.n_t, dtype=np.float64)
        self.cav_factor = np.ones(self.n_t, dtype=np.float64)
        self.cav_sigma = np.full(self.n_t, 9.9, dtype=np.float64)
        self.esc_current_a = np.zeros(self.n_t, dtype=np.float64)
        self.thruster_health = np.ones(self.n_t, dtype=np.float64)
        self.bilge_leak = False
        self.v_current_ned = np.zeros(3, dtype=np.float64)
        self.soc = 1.0
        self.ah_used = 0.0
        self.pack_v = self.v_nom * 1.08
        self.pack_a = self.p_avionics / self.pack_v
        self.pack_w = self.p_avionics
        self.last_accel_body = np.array([0.0, 0.0, -self.g], dtype=np.float64)
        self.last_tether_wrench = np.zeros(6, dtype=np.float64)
        self._tether_accum_dt = 0.0
        self.gyro_bias_true = self.rng.normal(0.0, 0.004, size=3)
        self._baro_timer = 0.0
        self._baro_held_m = float(depth_m)
        self.tether.reset(self.pos, quat_to_rotmat(self.quat))

    def _dshot_to_target_rpm(self, u_norm: np.ndarray) -> np.ndarray:
        """Map normalized bidirectional DShot [-1, +1] -> target propeller RPM (with deadband & V_pack scaling)."""
        v_scale = max(0.75, min(1.12, self.pack_v / self.v_nom))
        rpm_max = self.max_loaded_rpm * v_scale
        out = np.zeros(self.n_t, dtype=np.float64)
        for i in range(self.n_t):
            u = float(np.clip(u_norm[i], -1.0, 1.0)) * self.thruster_health[i]
            if self.bilge_leak or abs(u) < self.esc_deadband:
                out[i] = 0.0
            else:
                # Re-scale active range [deadband..1] -> [0..1]
                s = math.copysign((abs(u) - self.esc_deadband) / (1.0 - self.esc_deadband), u)
                # AM32 RPM is nearly linear with duty under load; thrust scales as RPM*|RPM|
                out[i] = s * rpm_max
        return out

    def _rpm_to_thrust_and_cavitation(self, rpm: np.ndarray, depth_m: float, u_fwd: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Quadratic propeller thrust with advance-ratio roll-off & depth-dependent cavitation loss."""
        thrust = np.zeros(self.n_t, dtype=np.float64)
        sigma_arr = np.full(self.n_t, 9.9, dtype=np.float64)
        cav_arr = np.ones(self.n_t, dtype=np.float64)

        p_abs = 101325.0 + self.rho * self.g * max(0.0, depth_m)
        p_vap = 2500.0
        rpm_ref = self.max_loaded_rpm

        for i in range(self.n_t):
            w_rpm = float(rpm[i])
            if abs(w_rpm) < 1e-2:
                continue
            frac = w_rpm / rpm_ref
            # Static bollard quadratic thrust: T_bollard = T_max * frac * |frac|
            t_bol = (self.max_fwd[i] if w_rpm >= 0.0 else self.max_rev[i]) * frac * abs(frac)

            # Advance-ratio inflow decay when prop pushes along forward flow
            if w_rpm > 0.0 and u_fwd > 0.0:
                v_pitch_i = (w_rpm / 60.0) * self.prop_pitch_m
                j_fac = max(0.05, 1.0 - u_fwd / max(v_pitch_i, 0.8))
                t_bol *= j_fac

            # Propeller tip-speed cavitation number sigma = (P_abs - P_vap) / (0.5 * rho * v_tip^2)
            v_tip = math.pi * self.prop_dia_m * abs(w_rpm) / 60.0
            if v_tip > 3.0:
                sigma = (p_abs - p_vap) / max(0.5 * self.rho * v_tip * v_tip, 1.0)
                sigma_arr[i] = min(9.9, sigma)
                # Inception around sigma < 0.40: thrust smoothly drops as blades cavitate
                if sigma < 0.40:
                    cav_loss = max(0.58, 1.0 - 0.95 * (0.40 - sigma))
                    cav_arr[i] = cav_loss
                    t_bol *= cav_loss

            thrust[i] = t_bol

        return thrust, sigma_arr, cav_arr

    def _body_accel(self, pos: np.ndarray, quat: np.ndarray, nu: np.ndarray, thrust: np.ndarray, tau_tether: np.ndarray) -> np.ndarray:
        R = quat_to_rotmat(quat)
        v_body = nu[:3]
        omega = nu[3:]

        subm = float(np.clip((pos[2] + 0.17) / 0.34, 0.0, 1.0))
        f_g = R[2, :] * self.W_grav
        f_b = R[2, :] * (-subm * self.B_buoy)
        tau_b = _cross3(self.r_cb, f_b)
        tau_hydro = np.concatenate([f_g + f_b, tau_b])

        v_curr_body = R.T @ self.v_current_ned
        nu_rel = nu.copy()
        nu_rel[:3] -= v_curr_body

        # Fossen linear + quadratic drag on sway/heave/rotations + OpenFOAM CFD surge & zero-AoA lift!
        tau_drag = -(self.D_lin * nu_rel + self.D_quad * np.abs(nu_rel) * nu_rel)
        u_r, v_r, w_r = nu_rel[0], nu_rel[1], nu_rel[2]
        fx_hull, _, _ = self.hull_surge_drag_N(float(u_r))
        tau_drag[0] = fx_hull
        if self.cfd_enabled and u_r > 0.0:
            u2 = u_r * u_r
            tau_drag[2] += self.cfd_k_lift0_frd * u2
            tau_drag[4] += self.cfd_k_pitch0 * u2

        # Slender-body / Kort-shroud angle-of-attack lift & weathervane moments
        tau_drag[1] += -self.c_lift_y * abs(u_r) * v_r
        tau_drag[2] += -self.c_lift_z * abs(u_r) * w_r
        tau_drag[4] += -self.c_fin_pitch * u_r * w_r
        tau_drag[5] += +self.c_fin_yaw * u_r * v_r

        # Exact Fossen Coriolis separation: C_RB(nu)*nu + C_A(nu_rel)*nu_rel
        p_rb_lin = self.M_rb_diag[:3] * v_body
        p_rb_ang = self.M_rb_diag[3:] * omega
        tau_cor_rb = np.concatenate([
            -_cross3(omega, p_rb_lin),
            -_cross3(omega, p_rb_ang),
        ])
        v_rel = nu_rel[:3]
        p_a_lin = self.M_a_diag[:3] * v_rel
        p_a_ang = self.M_a_diag[3:] * omega
        tau_cor_a = np.concatenate([
            -_cross3(omega, p_a_lin),
            -_cross3(omega, p_a_ang) - _cross3(v_rel, p_a_lin),
        ])
        tau_cor = tau_cor_rb + tau_cor_a

        tau_thr = self.B @ thrust
        tau_tot = tau_thr + tau_hydro + tau_drag + tau_tether + tau_cor
        return self.M_inv * tau_tot

    def step(self, dshot_norm_cmd: np.ndarray, dt: float = 0.02, *, skip_sensors: bool = False) -> Optional[SensorPacket]:
        """Advance Squid physics by `dt` seconds given normalized bidirectional DShot [-1, +1]."""
        self.dshot_cmd = np.clip(np.asarray(dshot_norm_cmd, dtype=np.float64), -1.0, 1.0)

        # 1. Motor/propeller spin-up dynamics + bus current protection
        rpm_tgt = self._dshot_to_target_rpm(self.dshot_cmd)
        alpha = float(np.clip(dt / self.tau_motor_s, 0.0, 1.0))
        self.rpm_act += alpha * (rpm_tgt - self.rpm_act)
        # Hard kill dead motors quickly via hydrodynamic drag
        self.rpm_act *= np.where(self.thruster_health > 0.5, 1.0, max(0.0, 1.0 - dt / 0.12))
        if self.bilge_leak:
            self.rpm_act *= max(0.0, 1.0 - dt / 0.10)

        u_fwd = max(0.0, float(self.nu[0]))
        thrust_raw, sigma_arr, cav_arr = self._rpm_to_thrust_and_cavitation(self.rpm_act, float(self.pos[2]), u_fwd)

        # Enforce AM32 / 100A bus current ceiling on electrical power
        v_oc = 39.6 + 10.8 * self.soc
        v_eff = u_fwd + self.v_i0 * math.exp(-u_fwd / max(self.v_i0, 0.5))
        p_each = np.abs(thrust_raw) * v_eff / max(self.eta_tot, 0.1)
        p_tot_req = float(np.sum(p_each))
        p_cap = v_oc * self.bus_current_limit_a
        if p_tot_req > p_cap and p_tot_req > 1e-6:
            scale = p_cap / p_tot_req
            thrust_raw *= scale
            p_each *= scale
            # Also reflect bus-limited RPM droop
            self.rpm_act *= math.sqrt(scale)

        self.thrust_act = thrust_raw
        self.cav_sigma = sigma_arr
        self.cav_factor = cav_arr
        self.esc_current_a = p_each / max(v_oc, 30.0)

        # 2. Advance dynamic tether at 50 Hz (decoupled from 400 Hz SITL lockstep for fast real-time physics)
        R_now = quat_to_rotmat(self.quat)
        if not self.tether.enabled:
            self.tether.last_tension_N = 0.0
            self.tether.last_drag_N = 0.0
            tau_tether = np.zeros(6, dtype=np.float64)
            self.last_tether_wrench = tau_tether
            self._tether_accum_dt = 0.0
        else:
            self._tether_accum_dt += dt
            if self._tether_accum_dt >= 0.0195 or self.t < 1e-6:
                tau_tether = self.tether.step_and_wrench(
                    self.pos, R_now, self.nu, self.v_current_ned, self._tether_accum_dt
                )
                self.last_tether_wrench = tau_tether
                self._tether_accum_dt = 0.0
            else:
                tau_tether = self.last_tether_wrench

        # 3. RK4 rigid-body integration
        def deriv(p_s: np.ndarray, q_s: np.ndarray, nu_s: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
            qn = quat_normalize(q_s)
            Rm = quat_to_rotmat(qn)
            return Rm @ nu_s[:3], quat_deriv(qn, nu_s[3:]), self._body_accel(p_s, qn, nu_s, self.thrust_act, tau_tether)

        k1_p, k1_q, k1_n = deriv(self.pos, self.quat, self.nu)
        k2_p, k2_q, k2_n = deriv(self.pos + 0.5 * dt * k1_p, self.quat + 0.5 * dt * k1_q, self.nu + 0.5 * dt * k1_n)
        k3_p, k3_q, k3_n = deriv(self.pos + 0.5 * dt * k2_p, self.quat + 0.5 * dt * k2_q, self.nu + 0.5 * dt * k2_n)
        k4_p, k4_q, k4_n = deriv(self.pos + dt * k3_p, self.quat + dt * k3_q, self.nu + dt * k3_n)

        self.pos += (dt / 6.0) * (k1_p + 2.0 * k2_p + 2.0 * k3_p + k4_p)
        self.quat = quat_normalize(self.quat + (dt / 6.0) * (k1_q + 2.0 * k2_q + 2.0 * k3_q + k4_q))
        self.nu += (dt / 6.0) * (k1_n + 2.0 * k2_n + 2.0 * k3_n + k4_n)

        # Specific force felt by IMU accelerometer: (dv_body/dt + omega x v_body) - R^T * g_ned
        R_new = quat_to_rotmat(self.quat)
        self.last_accel_body = k1_n[:3] + _cross3(self.nu[3:], self.nu[:3]) - (R_new[2, :] * self.g)

        # Water surface clamp (z >= -0.05 m) & seabed clamp (z <= 22.0 m)
        if self.pos[2] < -0.05:
            self.pos[2] = -0.05
            v_w = R_new @ self.nu[:3]
            if v_w[2] < 0.0:
                v_w[2] = 0.0
                self.nu[:3] = R_new.T @ v_w
        elif self.pos[2] > 21.8:
            self.pos[2] = 21.8
            v_w = R_new @ self.nu[:3]
            if v_w[2] > 0.0:
                v_w[2] = 0.0
                self.nu[:3] = R_new.T @ v_w

        # 4. Battery update
        i_motors = float(np.sum(self.esc_current_a))
        i_av = self.p_avionics / max(v_oc, 30.0)
        self.pack_a = min(self.bus_current_limit_a + i_av, i_motors + i_av)
        self.pack_v = max(30.0, v_oc - self.pack_a * self.esr)
        self.pack_w = self.pack_v * self.pack_a
        self.ah_used += self.pack_a * (dt / 3600.0)
        self.soc = float(np.clip(1.0 - self.ah_used / self.cap_ah, 0.0, 1.0))
        self.t += dt

        if skip_sensors:
            return None
        return self.read_sensors(dt)

    def read_sensors(self, dt: float) -> SensorPacket:
        """Synthesize ICM42688 IMU, Bar30 depth sensor, compass, INA238, and AM32 ESC_TELEM."""
        R = quat_to_rotmat(self.quat)
        mag_true = R.T @ np.array([1.0, 0.0, 0.0])

        # Bar30 updates at 25 Hz (every 40 ms)
        self._baro_timer += dt
        if self._baro_timer >= 0.04:
            self._baro_timer = 0.0
            if self.bar30_installed:
                noise_z = float(self.rng.normal(0.0, 0.015)) if self.realistic_sensors else 0.0
                self._baro_held_m = max(0.0, float(self.pos[2]) + noise_z)
            else:
                # Sealed internal aluminum tube baro: only sees minor thermal pressure drift (~0.05m equiv)
                self._baro_held_m = 0.05 + 0.02 * math.sin(0.2 * self.t)

        if self.realistic_sensors:
            # Prop vibration proportional to mean RPM^2
            rpm_frac = float(np.mean(np.abs(self.rpm_act))) / max(self.max_loaded_rpm, 1.0)
            vib_gyro = 0.018 * (rpm_frac ** 2) * math.sin(2.0 * math.pi * 18.0 * self.t)
            gyro_m = self.nu[3:] + self.gyro_bias_true + self.rng.normal(0.0, 0.006, size=3) + vib_gyro
            accel_m = self.last_accel_body + self.rng.normal(0.0, 0.08 + 0.15 * rpm_frac, size=3)
            # Subtle magnetic interference from 12S main traction bus current
            mag_disturb = np.array([0.0, 0.0007 * self.pack_a, 0.0])
            mag_m = mag_true + mag_disturb + self.rng.normal(0.0, 0.012, size=3)
            erpm_m = self.rpm_act + self.rng.normal(0.0, 12.0, size=self.n_t) * (np.abs(self.rpm_act) > 50.0)
            curr_m = np.maximum(0.0, self.esc_current_a + self.rng.normal(0.0, 0.15, size=self.n_t))
        else:
            gyro_m = self.nu[3:].copy()
            accel_m = self.last_accel_body.copy()
            mag_m = mag_true.copy()
            erpm_m = self.rpm_act.copy()
            curr_m = self.esc_current_a.copy()

        return SensorPacket(
            t=self.t,
            gyro_body=gyro_m,
            accel_body=accel_m,
            mag_body=mag_m,
            depth_m=self._baro_held_m,
            depth_valid=self.bar30_installed,
            esc_erpm=erpm_m,
            esc_current_a=curr_m,
            pack_v=self.pack_v,
            pack_a=self.pack_a,
            bilge_leak_flag=self.bilge_leak,
        )

    def telemetry_dict(self, est: Optional[EstimatedState] = None, ctrl_diag: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        rl, pit, yw = quat_to_euler(self.quat)
        speed = float(np.linalg.norm(self.nu[:3]))
        R = quat_to_rotmat(self.quat)
        vel_ned = R @ self.nu[:3]
        u_rel_now = float(self.nu[0] - (R.T @ self.v_current_ned)[0])
        fd_tot_now, fd_p_now, fd_v_now = self.hull_surge_drag_N(u_rel_now)
        out: Dict[str, Any] = {
            "t": round(self.t, 3),
            "pos_ned": [round(float(x), 3) for x in self.pos],
            "quat": [round(float(x), 5) for x in self.quat],
            "euler_deg": [round(math.degrees(rl), 2), round(math.degrees(pit), 2), round(math.degrees(yw), 2)],
            "vel_body": [round(float(x), 3) for x in self.nu[:3]],
            "vel_ned": [round(float(x), 3) for x in vel_ned],
            "omega_dps": [round(math.degrees(float(x)), 2) for x in self.nu[3:]],
            "speed_mps": round(speed, 2),
            "depth_m": round(float(self.pos[2]), 2),
            "hull_drag_N": round(abs(fd_tot_now), 1),
            "hull_drag_pressure_N": round(abs(fd_p_now), 1),
            "hull_drag_viscous_N": round(abs(fd_v_now), 1),
            "cfd_model": self.cfd_summary,
            "thrusters_N": [round(float(x), 2) for x in self.thrust_act],
            "thrusters_rpm": [round(float(x), 0) for x in self.rpm_act],
            "dshot_cmd": [round(float(x), 3) for x in self.dshot_cmd],
            "cav_sigma": [round(float(x), 2) for x in self.cav_sigma],
            "cav_factor": [round(float(x), 2) for x in self.cav_factor],
            "thruster_health": [int(x > 0.5) for x in self.thruster_health],
            "bilge_leak": self.bilge_leak,
            "pack_v": round(self.pack_v, 2),
            "pack_a": round(self.pack_a, 1),
            "pack_w": round(self.pack_w, 0),
            "soc_pct": round(self.soc * 100.0, 1),
            "current_ned": [round(float(x), 2) for x in self.v_current_ned],
            "tether_enabled": self.tether.enabled,
            "tether_attach_mode": self.tether.attach_mode,
            "tether_tension_N": round(float(self.tether.last_tension_N), 1),
            "tether_pitch_torque_Nm": round(float(self.last_tether_wrench[4]), 2),
            "tether_nodes": [[round(float(c), 3) for c in p] for p in self.tether.nodes_pos],
            "bar30_installed": self.bar30_installed,
            "realistic_sensors": self.realistic_sensors,
            "trim_neutral_bom": self.trim_neutral_bom,
            "net_buoyancy_N": round(float(self.B_buoy - self.W_grav), 2),
        }
        if est is not None:
            e_rl, e_pit, e_yw = est.euler_rad
            out["est"] = {
                "euler_deg": [round(math.degrees(e_rl), 2), round(math.degrees(e_pit), 2), round(math.degrees(e_yw), 2)],
                "depth_m": round(est.depth_m, 2),
                "u_est": round(est.u_est, 2),
                "health_est": [int(x > 0.5) for x in est.thruster_health_est],
            }
        if ctrl_diag is not None:
            out["ctrl"] = ctrl_diag
        return out
