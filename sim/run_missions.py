"""Project Squid V8.6 — Automated 7-Mission Control & Realism Verification Suite.

Tests the upgraded ArduSub-compatible quaternion cascaded controller, prioritized
`Pitch/Yaw > Surge > Roll` allocator, AM32 eRPM N-1 fault detector, ILOS cross-current
crabbing, reverse-safe pitch-to-depth, and Bar30 observability under realistic noisy sensors
and dynamic multi-segment tether physics.

Outputs:
  - Squid/reports/squid_control_v2_dashboard.png
  - Squid/reports/squid_control_v2_report.json
  - Squid/reports/ardusub_custom_frame_snippet.cpp
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from squid_controller import (
    ControllerConfig,
    PilotCommand,
    SquidController,
    export_ardusub_motors6dof_snippet,
)
from squid_plant import OnboardObserver, SquidPlant, quat_to_euler, wrap_pi


def _make_stack(manifest: Path, *, seed: int = 42, cav_guard: bool = True, bar30: bool = True):
    plant = SquidPlant(manifest, seed=seed)
    plant.realistic_sensors = True
    plant.bar30_installed = bar30
    plant.tether.auto_payout = True  # Topside reel pays out slack during open-water benchmark missions
    cfg = ControllerConfig(enable_cavitation_guard=cav_guard)
    ctrl = SquidController(plant, cfg)
    obs = OnboardObserver(
        prop_pitch_m=plant.prop_pitch_m,
        drag_quad_x=float(plant.D_quad[0]),
        max_rpm=plant.max_loaded_rpm,
    )
    return plant, ctrl, obs


def run_all_missions() -> None:
    manifest = PROJECT_ROOT / "system.yaml"
    reports_dir = PROJECT_ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    dt = 0.02

    # ------------------------------------------------------------------
    # M1: Top-Speed Tethered Surge @ 10m Depth (with Cavitation Guard ON)
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=101, cav_guard=True)
    plant.reset(depth_m=10.0, yaw_rad=0.0)
    ctrl.reset(yaw_rad=0.0)
    obs.reset(depth_m=10.0, yaw_rad=0.0)
    dshot = np.zeros(4)
    m1_t, m1_u, m1_v, m1_sig = [], [], [], []
    for _ in range(int(14.0 / dt)):
        sens = plant.read_sensors(dt) if plant.t == 0.0 else sens
        est = obs.update(sens, dshot, plant.pos, dt)
        _, dshot, _ = ctrl.compute(PilotCommand(mode="DEPTH_CRUISE", surge=1.0, target_depth_m=10.0, target_yaw_rad=0.0), est, v_pack=sens.pack_v, dt=dt)
        sens = plant.step(dshot, dt)
        m1_t.append(plant.t); m1_u.append(float(plant.nu[0])); m1_v.append(plant.pack_v); m1_sig.append(float(np.min(plant.cav_sigma)))
    m1_vmax = max(m1_u)
    m1_vmin = min(m1_v)
    m1_min_sig = min(m1_sig)

    # ------------------------------------------------------------------
    # M2: Steep Pitch-to-Dive (1.5m -> 12.0m) + Bar30 vs Missing-Bar30 Check
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=102, cav_guard=True, bar30=True)
    plant.reset(depth_m=1.5, yaw_rad=0.0)
    ctrl.reset(yaw_rad=0.0)
    obs.reset(depth_m=1.5, yaw_rad=0.0)
    dshot = np.zeros(4)
    m2_t, m2_z, m2_z_est, m2_pit = [], [], [], []
    sens = plant.read_sensors(dt)
    for _ in range(int(24.0 / dt)):
        est = obs.update(sens, dshot, plant.pos, dt)
        _, dshot, _ = ctrl.compute(PilotCommand(mode="DEPTH_CRUISE", surge=0.35, target_depth_m=12.0, target_yaw_rad=0.0), est, v_pack=sens.pack_v, dt=dt)
        sens = plant.step(dshot, dt)
        _, pit, _ = quat_to_euler(plant.quat)
        m2_t.append(plant.t); m2_z.append(float(plant.pos[2])); m2_z_est.append(est.depth_m); m2_pit.append(math.degrees(pit))
    m2_err = abs(m2_z[-1] - 12.0)
    m2_over = max(0.0, max(m2_z) - 12.0)

    # ------------------------------------------------------------------
    # M3: 90-deg Yaw Turn Maneuver (Quaternion Cascaded Rate Control)
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=103)
    plant.reset(depth_m=6.0, yaw_rad=0.0)
    ctrl.reset(yaw_rad=0.0)
    obs.reset(depth_m=6.0, yaw_rad=0.0)
    dshot = np.zeros(4)
    m3_t, m3_yaw, m3_roll = [], [], []
    sens = plant.read_sensors(dt)
    for _ in range(int(14.0 / dt)):
        est = obs.update(sens, dshot, plant.pos, dt)
        _, dshot, _ = ctrl.compute(PilotCommand(mode="DEPTH_CRUISE", surge=0.32, target_depth_m=6.0, target_yaw_rad=math.pi / 2.0), est, v_pack=sens.pack_v, dt=dt)
        sens = plant.step(dshot, dt)
        rl, _, yw = quat_to_euler(plant.quat)
        m3_t.append(plant.t); m3_yaw.append(math.degrees(yw)); m3_roll.append(math.degrees(rl))
    m3_err = abs(wrap_pi(math.radians(m3_yaw[-1]) - math.pi / 2.0)) * 180.0 / math.pi
    m3_max_roll = max(abs(r) for r in m3_roll)

    # ------------------------------------------------------------------
    # M4: 1.5 kt (0.75 m/s) Cross-Current ILOS Track Hold (was 10.07m drift!)
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=104)
    plant.reset(depth_m=8.0, yaw_rad=0.0)
    plant.v_current_ned = np.array([0.0, 0.75, 0.0])
    ctrl.reset(yaw_rad=0.0)
    obs.reset(depth_m=8.0, yaw_rad=0.0)
    dshot = np.zeros(4)
    m4_t, m4_y, m4_yaw = [], [], []
    sens = plant.read_sensors(dt)
    for _ in range(int(22.0 / dt)):
        est = obs.update(sens, dshot, plant.pos, dt)
        _, dshot, _ = ctrl.compute(PilotCommand(mode="TRACK_HOLD", surge=0.36, target_depth_m=8.0, target_yaw_rad=0.0, target_track_y_m=0.0), est, v_pack=sens.pack_v, dt=dt)
        sens = plant.step(dshot, dt)
        _, _, yw = quat_to_euler(plant.quat)
        m4_t.append(plant.t); m4_y.append(float(plant.pos[1])); m4_yaw.append(math.degrees(yw))
    m4_max_drift = max(abs(y) for y in m4_y)
    m4_final_drift = abs(m4_y[-1])

    # ------------------------------------------------------------------
    # M5: Single-Thruster-Out (T1_UR Killed mid-dive @ t=1.5s) via AM32 eRPM Detection!
    #     Old baseline flipped to 179.9 deg roll; new BG-safe allocator must stay upright!
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=105)
    plant.reset(depth_m=10.0, yaw_rad=0.0)
    ctrl.reset(yaw_rad=0.0)
    obs.reset(depth_m=10.0, yaw_rad=0.0)
    dshot = np.zeros(4)
    m5_t, m5_z, m5_roll, m5_det = [], [], [], []
    fault_detect_t = None
    sens = plant.read_sensors(dt)
    for _ in range(int(28.0 / dt)):
        if plant.t >= 1.5 and plant.thruster_health[0] > 0.5:
            plant.thruster_health[0] = 0.0  # Sudden T1_UR motor/ESC failure!
        est = obs.update(sens, dshot, plant.pos, dt)
        if fault_detect_t is None and est.thruster_health_est[0] < 0.5:
            fault_detect_t = plant.t - 1.5
        _, dshot, _ = ctrl.compute(PilotCommand(mode="DEPTH_CRUISE", surge=0.35, target_depth_m=0.5, target_yaw_rad=0.0), est, v_pack=sens.pack_v, dt=dt)
        sens = plant.step(dshot, dt)
        rl, _, _ = quat_to_euler(plant.quat)
        m5_t.append(plant.t); m5_z.append(float(plant.pos[2])); m5_roll.append(math.degrees(rl)); m5_det.append(int(est.thruster_health_est[0] < 0.5))
    m5_surfaced = m5_z[-1] < 1.2
    m5_max_roll = max(abs(r) for r in m5_roll)

    # ------------------------------------------------------------------
    # M6: Reverse-Safe Depth Hold (backing up u < 0 while changing depth 5m -> 8m)
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=106)
    plant.reset(depth_m=5.0, yaw_rad=0.0)
    ctrl.reset(yaw_rad=0.0)
    obs.reset(depth_m=5.0, yaw_rad=0.0)
    dshot = np.zeros(4)
    m6_t, m6_z, m6_u, m6_pit = [], [], [], []
    sens = plant.read_sensors(dt)
    for _ in range(int(20.0 / dt)):
        est = obs.update(sens, dshot, plant.pos, dt)
        _, dshot, _ = ctrl.compute(PilotCommand(mode="DEPTH_CRUISE", surge=-0.28, target_depth_m=8.0, target_yaw_rad=0.0), est, v_pack=sens.pack_v, dt=dt)
        sens = plant.step(dshot, dt)
        _, pit, _ = quat_to_euler(plant.quat)
        m6_t.append(plant.t); m6_z.append(float(plant.pos[2])); m6_u.append(float(plant.nu[0])); m6_pit.append(math.degrees(pit))
    m6_rev_err = abs(m6_z[-1] - 8.0)

    # ------------------------------------------------------------------
    # M7: Bilge Leak Emergency Cutoff & Passive Upright Float-Up (with V8.6 +0.71N trim)
    # ------------------------------------------------------------------
    plant, ctrl, obs = _make_stack(manifest, seed=107)
    plant.reset(depth_m=5.0, yaw_rad=0.0)
    plant.nu[0] = 1.8
    plant.nu[3] = 0.45
    plant.bilge_leak = True
    m7_t, m7_z, m7_roll = [], [], []
    for _ in range(int(90.0 / dt)):
        plant.step(np.zeros(4), dt)
        rl, _, _ = quat_to_euler(plant.quat)
        m7_t.append(plant.t); m7_z.append(float(plant.pos[2])); m7_roll.append(math.degrees(rl))
    m7_upright = abs(m7_roll[-1]) < 3.0

    # Export ArduSub AP_Motors6DOF snippet
    snippet = export_ardusub_motors6dof_snippet(plant)
    snippet_path = reports_dir / "ardusub_custom_frame_snippet.cpp"
    snippet_path.write_text(snippet + "\n", encoding="utf-8")

    summary = {
        "m1_top_speed_mps": round(m1_vmax, 2),
        "m1_min_pack_v": round(m1_vmin, 2),
        "m1_min_cav_sigma": round(m1_min_sig, 2),
        "m2_dive_12m_final_err_m": round(m2_err, 2),
        "m2_dive_12m_overshoot_m": round(m2_over, 2),
        "m3_yaw90_err_deg": round(m3_err, 1),
        "m3_max_roll_deg": round(m3_max_roll, 1),
        "m4_ilos_max_drift_m": round(m4_max_drift, 2),
        "m4_ilos_final_drift_m": round(m4_final_drift, 2),
        "m5_t1_out_detect_latency_s": round(fault_detect_t, 2) if fault_detect_t is not None else None,
        "m5_t1_out_surfaced": bool(m5_surfaced),
        "m5_t1_out_final_depth_m": round(m5_z[-1], 2),
        "m5_t1_out_max_roll_deg": round(m5_max_roll, 1),
        "m6_reverse_depth_hold_err_m": round(m6_rev_err, 2),
        "m6_reverse_min_u_mps": round(min(m6_u), 2),
        "m7_leak_final_depth_m": round(m7_z[-1], 2),
        "m7_leak_upright": bool(m7_upright),
    }
    report_path = reports_dir / "squid_control_v2_report.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # Render 6-Panel Dark Engineering Dashboard PNG
    # ------------------------------------------------------------------
    dash_path = reports_dir / "squid_control_v2_dashboard.png"
    fig, axes = plt.subplots(2, 3, figsize=(15.0, 8.2), dpi=145)
    fig.patch.set_facecolor("#09111f")
    for ax in axes.flat:
        ax.set_facecolor("#111d30")
        ax.tick_params(colors="#cbd5e1", labelsize=8)
        for sp in ax.spines.values():
            sp.set_color("#273a56")
        ax.grid(True, color="#1e314d", alpha=0.65)

    # Panel 1: M1 Surge + Pack V + Cavitation Sigma
    ax = axes[0, 0]
    ax.plot(m1_t, m1_u, color="#38bdf8", lw=2.2, label=f"Surge ({m1_vmax:.2f} m/s)")
    ax_r = ax.twinx()
    ax_r.plot(m1_t, m1_sig, color="#f59e0b", lw=1.6, ls="--", label=f"Min σ={m1_min_sig:.2f}")
    ax_r.axhline(0.38, color="#ef4444", ls=":", lw=1.0)
    ax_r.set_ylim(0, 2.5)
    ax_r.tick_params(colors="#fbbf24", labelsize=8)
    ax.set_title(f"M1: Tethered Surge @ 10m (v_max={m1_vmax:.2f} m/s)", color="#f8fafc", fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Speed (m/s)", color="#38bdf8")
    ax.legend(loc="lower right", facecolor="#09111f", edgecolor="#273a56", labelcolor="#e2e8f0", fontsize=7.5)

    # Panel 2: M2 Pitch-to-Dive (Noisy Bar30 + Observer)
    ax = axes[0, 1]
    ax.plot(m2_t, m2_z, color="#22c55e", lw=2.2, label="True Depth (m)")
    ax.plot(m2_t, m2_z_est, color="#38bdf8", lw=1.2, ls="--", label="Bar30 Observer")
    ax.axhline(12.0, color="#ef4444", ls=":", lw=1.2, label="Target 12m")
    ax.invert_yaxis()
    ax.set_title(f"M2: Noisy Bar30 Dive 1.5->12m (err={m2_err:.2f}m)", color="#f8fafc", fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Depth (m)", color="#e2e8f0")
    ax.legend(facecolor="#09111f", edgecolor="#273a56", labelcolor="#e2e8f0", fontsize=7.5)

    # Panel 3: M3 90-deg Turn
    ax = axes[0, 2]
    ax.plot(m3_t, m3_yaw, color="#a78bfa", lw=2.2, label=f"Yaw (err={m3_err:.1f}°)")
    ax.plot(m3_t, m3_roll, color="#38bdf8", lw=1.5, ls="--", label=f"Roll (max {m3_max_roll:.1f}°)")
    ax.axhline(90.0, color="#22c55e", ls=":", lw=1.2)
    ax.set_title("M3: Quaternion 90° Yaw Turn (Noisy IMU)", color="#f8fafc", fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Angle (deg)", color="#e2e8f0")
    ax.legend(facecolor="#09111f", edgecolor="#273a56", labelcolor="#e2e8f0", fontsize=7.5)

    # Panel 4: M4 1.5kt Cross-Current ILOS Crabbing
    ax = axes[1, 0]
    ax.plot(m4_t, m4_y, color="#f97316", lw=2.2, label=f"Cross-Track Y (max {m4_max_drift:.2f}m)")
    ax.axhline(0.0, color="#22c55e", ls=":", lw=1.2, label="Target Track")
    ax_r4 = ax.twinx()
    ax_r4.plot(m4_t, m4_yaw, color="#38bdf8", lw=1.3, ls="--", alpha=0.85, label="Crab Yaw (deg)")
    ax_r4.tick_params(colors="#7dd3fc", labelsize=8)
    ax.set_title(f"M4: 1.5kt Current ILOS Hold (was 10.1m -> {m4_max_drift:.2f}m!)", color="#f8fafc", fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Lateral Drift Y (m)", color="#f97316")
    ax.legend(loc="upper right", facecolor="#09111f", edgecolor="#273a56", labelcolor="#e2e8f0", fontsize=7.5)

    # Panel 5: M5 Single-Thruster-Out (AM32 eRPM Detected + BG-Safe Surge Cap)
    ax = axes[1, 1]
    ax.plot(m5_t, m5_z, color="#22c55e", lw=2.2, label=f"Depth (end {m5_z[-1]:.2f}m)")
    ax.invert_yaxis()
    ax.axvline(1.5, color="#ef4444", ls="--", lw=1.1, label="T1 Killed @ 1.5s")
    ax_r5 = ax.twinx()
    ax_r5.plot(m5_t, m5_roll, color="#f59e0b", lw=1.7, label=f"Roll (max {m5_max_roll:.1f}°)")
    ax_r5.set_ylim(-45, 45)
    ax_r5.tick_params(colors="#fbbf24", labelsize=8)
    ax.set_title(f"M5: T1-Out Recovery (was 179.9° flip -> {m5_max_roll:.1f}°!)", color="#f8fafc", fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Depth (m)", color="#22c55e")
    ax.legend(loc="lower left", facecolor="#09111f", edgecolor="#273a56", labelcolor="#e2e8f0", fontsize=7.5)

    # Panel 6: M6 Reverse Depth Hold
    ax = axes[1, 2]
    ax.plot(m6_t, m6_z, color="#38bdf8", lw=2.2, label=f"Depth (err={m6_rev_err:.2f}m)")
    ax.axhline(8.0, color="#22c55e", ls=":", lw=1.2, label="Target 8m")
    ax.invert_yaxis()
    ax_r6 = ax.twinx()
    ax_r6.plot(m6_t, m6_pit, color="#e879f9", lw=1.4, ls="--", label="Pitch (deg, nose-UP)")
    ax_r6.tick_params(colors="#f0abfc", labelsize=8)
    ax.set_title(f"M6: Reverse-Safe Depth Hold (u={min(m6_u):.2f} m/s)", color="#f8fafc", fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Depth (m)", color="#38bdf8")
    ax.legend(loc="upper right", facecolor="#09111f", edgecolor="#273a56", labelcolor="#e2e8f0", fontsize=7.5)

    fig.suptitle("Project Squid V8.6 — ArduSub-Compatible Underactuated Control Suite (Noisy Sensors + Dynamic Tether)", color="#f8fafc", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(dash_path, facecolor=fig.get_facecolor())
    plt.close(fig)

    print("=== Squid V8.6 Control v2 Mission Benchmark ===")
    print(json.dumps(summary, indent=2))
    print(f"\nDashboard -> {dash_path}")
    print(f"ArduSub Snippet -> {snippet_path}\n")
    print(snippet)


if __name__ == "__main__":
    run_all_missions()
