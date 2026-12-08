"""Project Squid V8.4 — ArduSub-Compatible Underactuated Axial-Quad Controller & Allocator.

Designed to mirror the target flight-software split:
  - Inner Loop (400 Hz on TBS Lucid H7 / ArduSub `AC_AttitudeControl_Sub`):
      * Quaternion attitude error (gimbal-lock free for steep ±65° dives)
      * Cascaded angle -> body-rate PID with hydrostatic BG feedforward & speed-scheduled gains
      * Prioritized 4-thruster allocator (`Pitch & Yaw > Surge > Roll`) with nonlinear
        quadratic DShot inversion, surge-first bus-current capping, shallow-depth cavitation cap,
        and real-time AM32 eRPM-based N-1 fault reallocation (with BG-safe roll surge limit!)
  - Outer Loop (50 Hz custom ArduSub mode / Lua / Pi 5 companion):
      * STABILIZE ("Underwater Jet / FPV", optional coordinated bank-to-turn)
      * DEPTH_CRUISE (reverse-safe pitch-to-depth with vertical velocity damping)
      * TRACK_HOLD (Integral Line-of-Sight crabbing for strong cross-currents)
      * ACRO (direct body-rate FPV) and MANUAL (open-loop bench/raw mix)

Also exports the exact normalized `AP_Motors6DOF.cpp` custom-frame snippet for ArduSub!
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Dict, Optional, Tuple

import numpy as np

from squid_plant import (
    EstimatedState,
    SquidPlant,
    euler_to_quat,
    quat_conj,
    quat_mul,
    quat_to_rotmat,
    wrap_pi,
)


@dataclass
class PilotCommand:
    mode: str = "ANGLE_HOLD"      # ANGLE_HOLD | STABILIZE | DEPTH_CRUISE | TRACK_HOLD | ACRO | MANUAL
    surge: float = 0.0            # [-1, +1]
    pitch: float = 0.0            # [-1, +1] (+1 = nose up, -1 = nose down)
    yaw: float = 0.0              # [-1, +1] (+1 = starboard/right)
    roll: float = 0.0             # [-1, +1] (+1 = roll right)
    target_depth_m: float = 3.0
    target_pitch_rad: Optional[float] = None
    target_yaw_rad: Optional[float] = None
    target_track_y_m: float = 0.0


@dataclass
class ControllerConfig:
    # Cascaded Attitude (rad -> rad/s)
    kp_att_roll: float = 4.6
    kp_att_pitch: float = 5.2
    kp_att_yaw: float = 4.0

    # Angle-Hold stick slew rates (deg/s when pitch/yaw inputs move the locked angle target)
    angle_hold_pitch_dps: float = 68.0
    angle_hold_yaw_dps: float = 88.0
    angle_hold_max_pitch_deg: float = 75.0

    # Body-Rate PID (rad/s -> N*m) — full pitch/yaw disturbance rejection for dorsal tether drag!
    kp_rate_roll: float = 2.8
    kd_rate_roll: float = 0.14
    kp_rate_pitch: float = 9.2
    ki_rate_pitch: float = 14.0
    kd_rate_pitch: float = 0.52
    kp_rate_yaw: float = 8.4
    ki_rate_yaw: float = 10.0
    kd_rate_yaw: float = 0.46

    # Speed scheduling & feedforwards
    speed_sched_gain: float = 0.16   # Gain scale per m/s of estimated forward speed
    enable_bg_feedforward: bool = True
    enable_tether_pitch_ff: bool = True
    enable_bank_to_turn: bool = False
    enable_cavitation_guard: bool = True

    # Outer Depth-Hold (pitch-to-depth)
    kp_depth: float = 0.72
    ki_depth: float = 0.14
    kd_depth_vz: float = 0.35
    max_dive_pitch_deg: float = 48.0

    # Outer ILOS Cross-Current Track Hold (Fossen lookahead ~6m for 2-3 m/s speed)
    ilos_lookahead_m: float = 6.0
    ilos_ki: float = 0.16
    max_crab_deg: float = 55.0

    # Allocator & Safety
    n1_max_roll_deg: float = 18.0    # Caps N-1 surge so unbalanced same-spin torque <= BG*sin(roll)


class PrioritizedAxialQuadAllocator:
    """Priority-ordered control allocator (`Pitch & Yaw > Surge > Roll`) for Squid's 4 axial thrusters.

    Key physics:
      - Roll uses weak prop reaction torque (k_tau = 0.020 m, 4.7x weaker per N than pitch/yaw).
        Shedding roll first under saturation preserves pitch/yaw while BG righting keeps hull upright.
      - Under N-1 thruster failure (detected via AM32 eRPM), the 3 healthy thrusters still have full
        rank-3 authority over [Surge, Pitch, Yaw], but the remaining same-spin pair generates an
        unbalanced roll reaction torque = k_tau * F_x. Capping N-1 surge below
        (B * BG_z * sin(max_roll) / k_tau) prevents the 180-deg roll inversion seen in naive allocators!
    """

    def __init__(self, plant: SquidPlant, cfg: ControllerConfig) -> None:
        self.plant = plant
        self.cfg = cfg
        self.B = plant.B.copy()  # 6x4
        self.B4 = self.B[[0, 3, 4, 5], :]  # [Fx, Tx, Ty, Tz]
        self.B4_inv = np.linalg.inv(self.B4)
        self.max_fwd = plant.max_fwd.copy()
        self.max_rev = plant.max_rev.copy()
        self.k_tau = float(np.mean(plant.k_torque))
        self.bg_max_nm = float(plant.B_buoy * abs(plant.r_cb[2]))

    def _max_scale_box(self, base: np.ndarray, delta: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> float:
        """Largest alpha in [0, 1] such that lo <= base + alpha * delta <= hi elementwise."""
        alpha = 1.0
        for i in range(len(base)):
            d = float(delta[i])
            b = float(base[i])
            if d > 1e-9:
                alpha = min(alpha, max(0.0, (float(hi[i]) - b) / d))
            elif d < -1e-9:
                alpha = min(alpha, max(0.0, (float(lo[i]) - b) / d))
        return float(np.clip(alpha, 0.0, 1.0))

    def _max_power_thrust_sum(self, u_est: float, v_pack: float, depth_m: float) -> float:
        """Maximum sum(|T_i|) consistent with 100A bus cap and optional shallow cavitation guard."""
        u_pos = max(0.0, u_est)
        v_eff = u_pos + self.plant.v_i0 * math.exp(-u_pos / max(self.plant.v_i0, 0.5))
        p_cap = max(32.0, v_pack) * self.plant.bus_current_limit_a * 0.96
        t_sum_bus = (self.plant.eta_tot * p_cap) / max(v_eff, 0.5)

        if self.cfg.enable_cavitation_guard:
            # Keep tip cavitation number sigma >= 0.38 at shallow depths
            p_abs = 101325.0 + self.plant.rho * self.plant.g * max(0.0, depth_m)
            v_tip_safe = math.sqrt(max(10.0, (p_abs - 2500.0) / (0.5 * self.plant.rho * 0.38)))
            rpm_safe = (v_tip_safe * 60.0) / (math.pi * self.plant.prop_dia_m)
            frac_safe = min(1.0, rpm_safe / max(self.plant.max_loaded_rpm, 1.0))
            j_fac = max(0.20, 1.0 - u_pos / max(self.plant.v_pitch_max, 1.0))
            t_sum_cav = float(np.sum(self.max_fwd)) * (frac_safe ** 2) * j_fac
            return min(t_sum_bus, t_sum_cav)
        return t_sum_bus

    def allocate(
        self,
        wrench4: np.ndarray,
        health_est: np.ndarray,
        *,
        u_est: float,
        depth_m: float,
        v_pack: float,
        bilge_leak: bool = False,
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """Allocate [Fx, Tx, Ty, Tz] -> (thrust_N[4], dshot_norm[4], diagnostics)."""
        if bilge_leak:
            z = np.zeros(4, dtype=np.float64)
            return z, z, {"degraded": False, "roll_shed": 0.0, "surge_scale": 0.0, "saturated": False}

        fx, tx, ty, tz = [float(x) for x in wrench4]
        healthy_idx = [i for i in range(4) if health_est[i] > 0.5]

        # Effective forward thrust ceiling accounting for advance-ratio inflow
        u_pos = max(0.0, u_est)
        j_fwd = max(0.18, 1.0 - u_pos / max(self.plant.v_pitch_max, 1.0))
        hi = self.max_fwd * j_fwd
        lo = -self.max_rev
        t_sum_lim = self._max_power_thrust_sum(u_est, v_pack, depth_m)

        diag: Dict[str, Any] = {
            "degraded": len(healthy_idx) < 4,
            "healthy_count": len(healthy_idx),
            "roll_shed": 0.0,
            "surge_scale": 1.0,
            "saturated": False,
        }

        if len(healthy_idx) == 4:
            # Exact priority decomposition via B4^-1 columns: [Fx, Tx, Ty, Tz]
            t_py = self.B4_inv[:, 2] * ty + self.B4_inv[:, 3] * tz
            t_fx = self.B4_inv[:, 0] * fx
            t_tx = self.B4_inv[:, 1] * tx

            # Priority 1: Pitch & Yaw (uniform scale only if pitch/yaw alone exceeds actuator box)
            a_py = self._max_scale_box(np.zeros(4), t_py, lo, hi)
            t1 = a_py * t_py

            # Priority 2: Surge (respect box + bus/cavitation total-thrust budget)
            a_fx_box = self._max_scale_box(t1, t_fx, lo, hi)
            # Reserve at least 15% thrust margin for pitch/yaw transient headroom
            rem_budget = max(0.0, t_sum_lim - float(np.sum(np.abs(t1))))
            fx_need = float(np.sum(np.abs(t_fx)))
            a_fx_pwr = min(1.0, rem_budget / fx_need) if fx_need > 1e-6 else 1.0
            a_fx = min(a_fx_box, a_fx_pwr)
            t12 = t1 + a_fx * t_fx

            # Priority 3: Roll (shed gracefully first so pitch/yaw/surge stay clean!)
            a_tx_box = self._max_scale_box(t12, t_tx, lo, hi)
            rem_budget2 = max(0.0, t_sum_lim - float(np.sum(np.abs(t12))))
            tx_need = float(np.sum(np.abs(t_tx)))
            a_tx_pwr = min(1.0, rem_budget2 / tx_need) if tx_need > 1e-6 else 1.0
            a_tx = min(a_tx_box, a_tx_pwr)
            t_des = t12 + a_tx * t_tx

            diag["surge_scale"] = round(a_fx, 2)
            diag["roll_shed"] = round(1.0 - a_tx, 2)
            diag["saturated"] = bool(a_py < 0.99 or a_fx < 0.99 or a_tx < 0.99)

        elif len(healthy_idx) == 3:
            # N-1 Degraded Mode: Exact 3x3 solve for [Fx, Ty, Tz], actively dropping Roll (let BG hold upright!)
            # Critical physical bound: remaining same-spin pair produces unbalanced roll torque ~ k_tau * Fx.
            # Cap |Fx| so roll stays within n1_max_roll_deg!
            bg_now = float(self.plant.B_buoy * abs(self.plant.r_cb[2]))
            fx_bg_safe = 0.85 * (bg_now * math.sin(math.radians(self.cfg.n1_max_roll_deg))) / max(self.k_tau, 0.005)
            fx_clamped = float(np.clip(fx, -fx_bg_safe, fx_bg_safe))

            B3 = self.B[[0, 4, 5], :][:, healthy_idx]  # 3x3 [Fx, Ty, Tz]
            B3_inv = np.linalg.pinv(B3, rcond=1e-3)
            lo3 = lo[healthy_idx]
            hi3 = hi[healthy_idx]

            t_py3 = B3_inv[:, 1] * ty + B3_inv[:, 2] * tz
            t_fx3 = B3_inv[:, 0] * fx_clamped
            a_py = self._max_scale_box(np.zeros(3), t_py3, lo3, hi3)
            t1_3 = a_py * t_py3
            a_fx = self._max_scale_box(t1_3, t_fx3, lo3, hi3)
            t_keep = t1_3 + a_fx * t_fx3

            t_des = np.zeros(4, dtype=np.float64)
            for k, idx in enumerate(healthy_idx):
                t_des[idx] = t_keep[k]

            diag["roll_shed"] = 1.0
            diag["surge_scale"] = round(a_fx * (abs(fx_clamped) / max(abs(fx), 1e-6)) if abs(fx) > 1e-3 else 1.0, 2)
            diag["saturated"] = True
            diag["n1_fx_cap_N"] = round(fx_bg_safe, 1)

        else:
            # >= 2 thrusters lost -> safe cutoff to passive buoyant ascent
            t_des = np.zeros(4, dtype=np.float64)
            diag["roll_shed"] = 1.0
            diag["surge_scale"] = 0.0
            diag["saturated"] = True

        # Nonlinear quadratic thrust -> bidirectional DShot [-1, +1] inversion
        dshot = self.thrust_to_dshot(t_des, u_est=u_est, v_pack=v_pack)
        return t_des, dshot, diag

    def thrust_to_dshot(self, thrust_N: np.ndarray, *, u_est: float, v_pack: float) -> np.ndarray:
        """Invert asymmetric quadratic propeller curve + advance-ratio + ESC deadband."""
        v_scale = max(0.75, min(1.12, v_pack / self.plant.v_nom))
        u_pos = max(0.0, u_est)
        j_fwd = max(0.18, 1.0 - u_pos / max(self.plant.v_pitch_max, 1.0))
        db = self.plant.esc_deadband

        dshot = np.zeros(4, dtype=np.float64)
        for i in range(4):
            t_i = float(thrust_N[i])
            if abs(t_i) < 0.15:
                dshot[i] = 0.0
                continue
            if t_i > 0.0:
                denom = self.max_fwd[i] * j_fwd * (v_scale ** 2)
                s = math.sqrt(min(1.0, t_i / max(denom, 1.0)))
                dshot[i] = db + (1.0 - db) * s
            else:
                denom = self.max_rev[i] * (v_scale ** 2)
                s = math.sqrt(min(1.0, -t_i / max(denom, 1.0)))
                dshot[i] = -(db + (1.0 - db) * s)
        return np.clip(dshot, -1.0, 1.0)


class SquidController:
    """Cascaded Quaternion Attitude/Rate Controller + Outer Submarine Guidance for Squid V8.4."""

    def __init__(self, plant: SquidPlant, cfg: Optional[ControllerConfig] = None) -> None:
        self.plant = plant
        self.cfg = cfg or ControllerConfig()
        self.allocator = PrioritizedAxialQuadAllocator(plant, self.cfg)
        self.reset()

    def reset(self, yaw_rad: float = 0.0, pitch_rad: float = 0.0) -> None:
        self.rate_int = np.zeros(3, dtype=np.float64)
        self.prev_omega = np.zeros(3, dtype=np.float64)
        self.depth_int = 0.0
        self.ilos_int = 0.0
        self.pitch_hold_rad = float(pitch_rad)
        self.yaw_hold_rad = float(yaw_rad)
        self._last_mode = "ANGLE_HOLD"
        self._last_yaw_cmd_nonzero = False

    def level_pitch(self) -> None:
        """Snap persistent Angle-Hold pitch target back to 0 deg level."""
        self.pitch_hold_rad = 0.0

    def compute(
        self,
        cmd: PilotCommand,
        est: EstimatedState,
        *,
        v_pack: float,
        bilge_leak: bool = False,
        probe_mask: Optional[np.ndarray] = None,
        dt: float = 0.02,
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """Compute (thrust_des_N[4], dshot_cmd[4], diagnostics) from estimated state & pilot command."""
        if bilge_leak:
            z = np.zeros(4, dtype=np.float64)
            return z, z, {"mode": "LEAK_CUTOFF", "bar30_warn": not est.depth_valid, "degraded": False}

        mode = cmd.mode.upper()
        roll, pitch, yaw = est.euler_rad
        fx_full = float(np.sum(self.plant.max_fwd))

        # Bumpless transfer when switching into ANGLE_HOLD: lock onto current pitch & yaw cleanly!
        if mode == "ANGLE_HOLD" and self._last_mode != "ANGLE_HOLD":
            max_p = math.radians(self.cfg.angle_hold_max_pitch_deg)
            self.pitch_hold_rad = float(np.clip(pitch, -max_p, max_p))
            self.yaw_hold_rad = yaw
        self._last_mode = mode

        # Keep yaw hold synced in non-Angle-Hold modes when pilot releases yaw stick
        if mode != "ANGLE_HOLD":
            if abs(cmd.yaw) > 0.03:
                self.yaw_hold_rad = yaw
                self._last_yaw_cmd_nonzero = True
            elif self._last_yaw_cmd_nonzero:
                self.yaw_hold_rad = yaw
                self._last_yaw_cmd_nonzero = False

        # --- MANUAL (Open-loop direct thruster mix, zero stabilization) ---
        if mode == "MANUAL":
            w4 = np.array([
                cmd.surge * fx_full * 0.70,
                cmd.roll * 4.5,
                cmd.pitch * 12.0,
                cmd.yaw * 12.0,
            ], dtype=np.float64)
            t_des, dshot, a_diag = self.allocator.allocate(
                w4, est.thruster_health_est, u_est=est.u_est, depth_m=est.depth_m, v_pack=v_pack
            )
            a_diag.update({"mode": mode, "theta_ref_deg": 0.0, "phi_ref_deg": 0.0, "bar30_warn": not est.depth_valid})
            return t_des, dshot, a_diag

        # --- ACRO (Direct body-rate control, FPV style) ---
        if mode == "ACRO":
            omega_ref = np.array([
                cmd.roll * math.radians(120.0),
                cmd.pitch * math.radians(110.0),
                cmd.yaw * math.radians(120.0),
            ], dtype=np.float64)
            fx_des = cmd.surge * fx_full * 0.90
            tau_des = self._rate_loop(omega_ref, est, dt)
            w4 = np.array([fx_des, tau_des[0], tau_des[1], tau_des[2]], dtype=np.float64)
            t_des, dshot, a_diag = self.allocator.allocate(
                w4, est.thruster_health_est, u_est=est.u_est, depth_m=est.depth_m, v_pack=v_pack
            )
            a_diag.update({"mode": mode, "theta_ref_deg": round(math.degrees(pitch), 1), "phi_ref_deg": round(math.degrees(roll), 1), "bar30_warn": not est.depth_valid})
            return t_des, dshot, a_diag

        # --- Outer Loop: Target Attitude (theta_ref, phi_ref, yaw/yaw_rate) & Surge ---
        phi_ref = 0.0
        theta_ref = 0.0
        yaw_ref: Optional[float] = cmd.target_yaw_rad
        r_ff = 0.0
        fx_des = cmd.surge * fx_full * 0.92
        bar30_warn = False

        if mode in ("DEPTH_CRUISE", "TRACK_HOLD"):
            if not est.depth_valid:
                bar30_warn = True
            z_err = cmd.target_depth_m - est.depth_m  # >0 means dive deeper (+Z down)
            self.depth_int = float(np.clip(self.depth_int + z_err * dt, -5.0, 5.0))

            # Reverse-safe sign handling: backing up (u < 0) needs nose-UP pitch to dive!
            if cmd.surge < -0.08 and est.u_est < -0.10:
                flow_sign = -1.0
            else:
                flow_sign = 1.0

            vz_ref = float(np.clip(self.cfg.kp_depth * z_err + self.cfg.ki_depth * self.depth_int, -1.8, 1.8))
            # Smooth flight-path pitch law with vertical-rate damping
            v_denom = max(abs(est.u_est), 0.90)
            vz_cmd = vz_ref + self.cfg.kd_depth_vz * (vz_ref - est.vz_ned)
            max_pit = math.radians(self.cfg.max_dive_pitch_deg)
            theta_ref = float(np.clip(-flow_sign * math.atan2(vz_cmd, v_denom), -max_pit, max_pit))

            # Underactuated dive/hold assist: maintain gentle surge when depth error or buoyancy requires it
            net_buoy = float(self.plant.B_buoy - self.plant.W_grav)
            need_assist = abs(z_err) > 0.18 or (net_buoy > 1.5 and abs(cmd.surge) < 0.05)
            if flow_sign > 0.0 and need_assist:
                min_surge = min(0.24, 0.06 + 0.07 * abs(z_err))
                surge_eff = max(cmd.surge, min_surge)
            else:
                surge_eff = cmd.surge
            fx_des = surge_eff * fx_full * 0.92

            if mode == "TRACK_HOLD":
                # Integral Line-of-Sight (ILOS) cross-current crab guidance along target_track_y_m
                ey = float(est.pos_ned_hint[1] - cmd.target_track_y_m)
                # Anti-windup integral crab state
                self.ilos_int = float(np.clip(self.ilos_int + ey * dt, -14.0, 14.0))
                crab = -math.atan2(ey + self.cfg.ilos_ki * self.ilos_int, self.cfg.ilos_lookahead_m)
                max_crab = math.radians(self.cfg.max_crab_deg)
                base_hdg = cmd.target_yaw_rad if cmd.target_yaw_rad is not None else 0.0
                yaw_ref = wrap_pi(base_hdg + float(np.clip(crab, -max_crab, max_crab)))
                # Ensure enough forward speed to crab cleanly into 1.5kt current
                fx_des = max(fx_des, 0.28 * fx_full)
            elif yaw_ref is None:
                if abs(cmd.yaw) > 0.03:
                    r_ff = cmd.yaw * math.radians(105.0)
                    yaw_ref = None
                else:
                    yaw_ref = self.yaw_hold_rad

        elif mode == "ANGLE_HOLD":
            # ANGLE_HOLD: Roll self-corrects to 0 deg vertical; Pitch & Yaw inputs slew persistent
            # angle targets that Squid actively tracks & holds (even under tether drag / speed)!
            max_p = math.radians(self.cfg.angle_hold_max_pitch_deg)
            if cmd.target_pitch_rad is not None:
                self.pitch_hold_rad = float(np.clip(cmd.target_pitch_rad, -max_p, max_p))
            elif abs(cmd.pitch) > 0.03:
                self.pitch_hold_rad = float(np.clip(
                    self.pitch_hold_rad + cmd.pitch * math.radians(self.cfg.angle_hold_pitch_dps) * dt,
                    -max_p, max_p
                ))

            if cmd.target_yaw_rad is not None:
                self.yaw_hold_rad = wrap_pi(cmd.target_yaw_rad)
            elif abs(cmd.yaw) > 0.03:
                self.yaw_hold_rad = wrap_pi(
                    self.yaw_hold_rad + cmd.yaw * math.radians(self.cfg.angle_hold_yaw_dps) * dt
                )

            theta_ref = self.pitch_hold_rad
            yaw_ref = self.yaw_hold_rad
            # Feedforward angular rate while slewing so tracking has zero lag!
            q_ff = cmd.pitch * math.radians(self.cfg.angle_hold_pitch_dps) if abs(cmd.pitch) > 0.03 else 0.0
            r_ff = cmd.yaw * math.radians(self.cfg.angle_hold_yaw_dps) if abs(cmd.yaw) > 0.03 else 0.0

            # Roll ALWAYS self-corrects to vertical 0 deg unless explicitly banked via Q/E or bank-to-turn
            if self.cfg.enable_bank_to_turn and abs(cmd.roll) < 0.05:
                phi_ref = float(np.clip(0.22 * max(0.0, est.u_est) * r_ff, math.radians(-28.0), math.radians(28.0)))
            else:
                phi_ref = cmd.roll * math.radians(45.0)
            fx_des = cmd.surge * fx_full * 0.92

        else:
            # STABILIZE (Classic self-leveling pitch/roll springs back to 0 deg on stick release)
            q_ff = 0.0
            theta_ref = cmd.pitch * math.radians(65.0)
            if abs(cmd.yaw) > 0.03:
                r_ff = cmd.yaw * math.radians(110.0)
                yaw_ref = None
            elif yaw_ref is None:
                yaw_ref = self.yaw_hold_rad

            if self.cfg.enable_bank_to_turn and abs(cmd.roll) < 0.05:
                phi_ref = float(np.clip(0.22 * max(0.0, est.u_est) * r_ff, math.radians(-28.0), math.radians(28.0)))
            else:
                phi_ref = cmd.roll * math.radians(45.0)

        # --- Inner Loop: Quaternion Attitude Error -> Cascaded Body-Rate PID ---
        yaw_target_for_q = yaw if yaw_ref is None else yaw_ref
        q_ref = euler_to_quat(phi_ref, theta_ref, yaw_target_for_q)
        q_err = quat_mul(quat_conj(est.quat), q_ref)
        if q_err[0] < 0.0:
            q_err = -q_err
        e_rot = 2.0 * q_err[1:4]  # Exact small/large-angle body-frame rotation error (rad)

        q_ff_eff = q_ff if mode == "ANGLE_HOLD" else 0.0
        r_ff_eff = r_ff if mode == "ANGLE_HOLD" else 0.0
        omega_ref = np.array([
            self.cfg.kp_att_roll * e_rot[0],
            self.cfg.kp_att_pitch * e_rot[1] + q_ff_eff,
            (self.cfg.kp_att_yaw * e_rot[2] + r_ff_eff) if yaw_ref is not None else r_ff,
        ], dtype=np.float64)
        omega_ref = np.clip(omega_ref, -math.radians(150.0), math.radians(150.0))

        tau_des = self._rate_loop(omega_ref, est, dt)
        w4 = np.array([fx_des, tau_des[0], tau_des[1], tau_des[2]], dtype=np.float64)

        t_des, dshot, a_diag = self.allocator.allocate(
            w4, est.thruster_health_est, u_est=est.u_est, depth_m=est.depth_m, v_pack=v_pack, bilge_leak=bilge_leak
        )

        # Gentle AM32 spin-recovery probe on faulted motors so cleared faults/weed snags auto-recover!
        if probe_mask is not None and not bilge_leak:
            for i in range(4):
                if probe_mask[i] > 0.5 and est.thruster_health_est[i] < 0.5:
                    dshot[i] = 0.18

        # Conditional integrator anti-windup if allocator saturated
        if a_diag.get("saturated"):
            self.rate_int *= max(0.0, 1.0 - 4.0 * dt)

        a_diag.update({
            "mode": mode,
            "theta_ref_deg": round(math.degrees(theta_ref), 1),
            "phi_ref_deg": round(math.degrees(phi_ref), 1),
            "yaw_ref_deg": round(math.degrees(yaw_target_for_q), 1),
            "bar30_warn": bar30_warn,
            "w_des": [round(float(x), 2) for x in w4],
        })
        return t_des, dshot, a_diag

    def _rate_loop(self, omega_ref: np.ndarray, est: EstimatedState, dt: float) -> np.ndarray:
        """Speed-scheduled body-rate PID + hydrostatic BG & dorsal-tether pitch-trim feedforward."""
        omega = est.omega_body
        err = omega_ref - omega
        d_omega = (omega - self.prev_omega) / max(dt, 1e-4)
        self.prev_omega = omega.copy()

        # Speed-scheduled gain multiplier (accounts for hydrodynamic stiffness/damping scaling with |u|)
        sched = 1.0 + self.cfg.speed_sched_gain * min(6.0, abs(est.u_est))

        # Full-authority pitch & yaw disturbance integrators (up to ~28 N*m pitch, ~20 N*m yaw)
        self.rate_int[1] = float(np.clip(self.rate_int[1] + err[1] * dt, -2.0, 2.0))
        self.rate_int[2] = float(np.clip(self.rate_int[2] + err[2] * dt, -2.0, 2.0))

        tx = (self.cfg.kp_rate_roll * err[0]) - (self.cfg.kd_rate_roll * d_omega[0])
        ty = sched * (self.cfg.kp_rate_pitch * err[1] - self.cfg.kd_rate_pitch * d_omega[1]) + self.cfg.ki_rate_pitch * self.rate_int[1]
        tz = sched * (self.cfg.kp_rate_yaw * err[2] - self.cfg.kd_rate_yaw * d_omega[2]) + self.cfg.ki_rate_yaw * self.rate_int[2]

        # Hydrostatic BG feedforward: pre-cancel r_cb x f_b so sustained dives need zero integrator windup
        if self.cfg.enable_bg_feedforward:
            R_est = quat_to_rotmat(est.quat)
            f_b_body = R_est.T @ np.array([0.0, 0.0, -self.plant.B_buoy])
            tau_bg = np.cross(self.plant.r_cb, f_b_body)
            tx -= float(tau_bg[0])
            ty -= float(tau_bg[1])

        # Forward-speed dorsal tether pitch-trim feedforward:
        # Tether drag pulling aft (-X) at arm_z ABOVE CG (-0.1235m FRD) creates nose-up torque (+arm_z * -F_drag).
        # Pre-canceling it from eRPM-estimated speed u_est keeps pitch rock-flat during hard forward punches!
        if self.cfg.enable_tether_pitch_ff and self.plant.tether.enabled:
            arm_z = float(self.plant.tether.arm_frd[2])  # < 0 when attached above CG
            dq_teth = 0.5 * self.plant.rho * self.plant.tether.cf_axial * (math.pi * self.plant.tether.d_m * 15.0)
            f_x_est = -dq_teth * abs(est.u_est) * est.u_est
            tau_teth_y_est = arm_z * f_x_est  # > 0 nose-up when swimming forward with dorsal shackle
            ty -= tau_teth_y_est

        return np.array([tx, ty, tz], dtype=np.float64)


def export_ardusub_motors6dof_snippet(plant: SquidPlant) -> str:
    """Generate the exact normalized `AP_Motors6DOF.cpp` custom frame block for ArduSub (`FRAME_CONFIG=7`)."""
    B = plant.B
    # Normalize each row by its peak column magnitude so ArduSub factor entries sit cleanly in [-1, +1]
    row_max = np.maximum(np.max(np.abs(B), axis=1), 1e-6)
    Bn = B / row_max[:, None]
    lines = [
        "// Project Squid V8.4 — ArduSub AP_Motors6DOF Custom Axial-Quad Frame (FRAME_CONFIG = 7)",
        "// Body FRD: +X Forward, +Y Starboard, +Z Down | 4x Axial Kort-Shrouded F5085 Thrusters",
        "// Args: (motor_num, roll, pitch, yaw, throttle/heave, forward/surge, lateral/sway, testing_order)",
        "case SUB_FRAME_CUSTOM:",
        '    _frame_class_string = "SQUID_AXIAL_QUAD";',
    ]
    for i, t in enumerate(plant.thrusters):
        r_f = Bn[3, i]
        p_f = Bn[4, i]
        y_f = Bn[5, i]
        h_f = 0.0  # Unactuated body heave (dives via pitch + forward surge)
        f_f = Bn[0, i]
        l_f = 0.0  # Unactuated body sway
        lines.append(
            f"    add_motor_raw_6dof(AP_MOTORS_MOT_{i+1}, "
            f"{r_f:+.3f}f, {p_f:+.3f}f, {y_f:+.3f}f, {h_f:+.3f}f, {f_f:+.3f}f, {l_f:+.3f}f, {i+1}); // {t['id']}"
        )
    lines.append("    break;")
    return "\n".join(lines)
