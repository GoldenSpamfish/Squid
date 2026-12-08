"""Project Squid V8.6 — Autonomous 5-Waypoint Subsea Mission + ArduPilot DataFlash Log Generator.

Runs a complete 3D underwater waypoint inspection mission using Squid's realistic 6-DOF plant
(noisy ICM42688 IMU, noisy 25 Hz Bar30 MS5837 wet depth sensor, IST8310 compass, AM32 nonlinear
thrusters + eRPM telemetry, 21-node PBD Fathom tether, and 0.7 kt cross-current) controlled by
Squid's ArduSub-compatible quaternion controller + ILOS 3D path guidance.

Outputs (in `Squid/reports/waypoint_mission/`):
  - `squid_wp_mission.bin`          (Standard ArduPilot DataFlash binary log — open at plot.ardupilot.org!)
  - `squid_wp_mission.log`          (Matching ArduPilot ASCII DataFlash log)
  - `squid_wp_mission_summary.png`  (4-panel mission track, depth, attitude & propulsion plot)
  - `squid_wp_mission_summary.json` (Waypoint hit accuracy, timing, energy & log verification stats)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from ardupilot_log_writer import ArduPilotLogWriter, verify_bin_log
from squid_controller import ControllerConfig, PilotCommand, SquidController
from squid_plant import OnboardObserver, SquidPlant, quat_to_euler, quat_to_rotmat, wrap_pi


# Monterey Bay offshore test site (actual ocean water so satellite maps look authentic!)
ORIGIN_LAT = 36.804400
ORIGIN_LON = -121.786900
METERS_PER_DEG_LAT = 111132.92
METERS_PER_DEG_LON = 111412.84 * math.cos(math.radians(ORIGIN_LAT))


def ned_to_latlon(n_m: float, e_m: float) -> Tuple[float, float]:
    return (ORIGIN_LAT + n_m / METERS_PER_DEG_LAT, ORIGIN_LON + e_m / METERS_PER_DEG_LON)


def run_waypoint_mission() -> Dict[str, Any]:
    manifest = PROJECT_ROOT / "system.yaml"
    out_dir = PROJECT_ROOT / "reports" / "waypoint_mission"
    out_dir.mkdir(parents=True, exist_ok=True)

    bin_path = out_dir / "squid_wp_mission.bin"
    log_path = out_dir / "squid_wp_mission.log"
    png_path = out_dir / "squid_wp_mission_summary.png"
    json_path = out_dir / "squid_wp_mission_summary.json"

    # 5-waypoint 3D subsea inspection loop: (Name, North_m, East_m, Depth_m)
    waypoints: List[Tuple[str, float, float, float]] = [
        ("WP1_Dive_Entry",    16.0,   0.0,  6.0),
        ("WP2_Deep_Stbd",     32.0,  14.0, 11.5),
        ("WP3_Pipe_West",     30.0, -10.0, 10.5),
        ("WP4_Climb_Back",    14.0,  -8.0,  4.5),
        ("WP5_Home_Surface",   0.0,   0.0,  1.2),
    ]
    accept_radius_m = 2.0

    # Initialize Squid V8.6 plant (realistic sensors + Bar30 + 0.7 kt cross-current + auto-payout tether)
    plant = SquidPlant(manifest, seed=2026)
    plant.realistic_sensors = True
    plant.bar30_installed = True
    plant.tether.auto_payout = True
    plant.reset(depth_m=1.5, yaw_rad=0.0, pos_xy=(0.0, 0.0))
    plant.v_current_ned = np.array([0.0, 0.35, 0.0], dtype=np.float64)  # 0.7 kt East cross-current

    cfg = ControllerConfig(enable_cavitation_guard=True, enable_bg_feedforward=True, enable_tether_pitch_ff=True)
    ctrl = SquidController(plant, cfg)
    ctrl.reset(yaw_rad=0.0)
    obs = OnboardObserver(plant.prop_pitch_m, float(plant.D_quad[0]), plant.max_loaded_rpm)
    obs.reset(depth_m=1.5, yaw_rad=0.0)

    # Open ArduPilot DataFlash Log Writer & declare standard ArduSub 4.6 message schemas
    log = ArduPilotLogWriter(bin_path, log_path)
    log.define(132, "PARM", "QNff", ["TimeUS", "Name", "Value", "Default"])
    log.define(133, "MSG",  "QZ",   ["TimeUS", "Message"])
    log.define(134, "MODE", "QMBB", ["TimeUS", "Mode", "ModeNum", "Rsn"])
    log.define(135, "CMD",  "QHHHffffddfB", ["TimeUS", "CTot", "CNum", "CId", "Prm1", "Prm2", "Prm3", "Prm4", "Lat", "Lng", "Alt", "Frame"])
    log.define(136, "ATT",  "QffffffBB", ["TimeUS", "DesRoll", "Roll", "DesPitch", "Pitch", "DesYaw", "Yaw", "AEKF", "F"])
    log.define(137, "RATE", "Qffffffffffff", ["TimeUS", "RDes", "R", "ROut", "PDes", "P", "POut", "YDes", "Y", "YOut", "ADes", "A", "AOut"])
    log.define(138, "IMU",  "QBffffffIIfBB", ["TimeUS", "I", "GyrX", "GyrY", "GyrZ", "AccX", "AccY", "AccZ", "EG", "EA", "T", "GH", "AH"])
    log.define(139, "BARO", "QBffcfIffB", ["TimeUS", "I", "Alt", "Press", "Temp", "CRt", "SMS", "Offset", "GndTemp", "Health"])
    log.define(140, "MAG",  "QBhhhhhhhhhBI", ["TimeUS", "I", "MagX", "MagY", "MagZ", "OfsX", "OfsY", "OfsZ", "MOX", "MOY", "MOZ", "Health", "S"])
    log.define(141, "POS",  "QLLfff", ["TimeUS", "Lat", "Lng", "Alt", "RelHomeAlt", "RelOriginAlt"])
    log.define(142, "XKF1", "QBccCfffffff", ["TimeUS", "C", "Roll", "Pitch", "Yaw", "VN", "VE", "VD", "dPD", "PN", "PE", "PD"])
    log.define(143, "RCOU", "QHHHHHHHH", ["TimeUS", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"])
    log.define(144, "ESC",  "QBefffff", ["TimeUS", "Instance", "RPM", "Volt", "Curr", "Temp", "CTot", "MotTemp"])
    log.define(145, "BAT",  "QBfffffB", ["TimeUS", "Instance", "Volt", "VoltR", "Curr", "CurrTot", "EnrgTot", "Temp"])
    log.define(146, "SQID", "QffffffB", ["TimeUS", "TethN", "TethTy", "CavSig", "Uest", "WpIdx", "WpDist", "Bar30"])

    # Startup ArduSub banner & Squid V8.6 parameters
    log.write("MSG", 0, "ArduSub V4.6.1 (Squid V8.6 Python-Surrogate Sim)")
    log.write("MSG", 1000, "Frame: SQUID_AXIAL_QUAD (Rank 4/6) | Board: TBS_LUCID_H7")
    log.write("MSG", 2000, "Sensors: Dual ICM42688 + Bar30 MS5837 + IST8310 + AM32 eRPM")
    log.write("MSG", 3000, "Note: Generated by Squid 6-DOF sim (not ArduSub SITL binary)")

    params = [
        ("FRAME_CONFIG", 7.0, 0.0),
        ("SERVO_DSHOT_ESC", 1.0, 0.0),
        ("SERVO_BLH_3DMASK", 15.0, 0.0),
        ("BATT_MONITOR", 21.0, 4.0),
        ("BATT_CAPACITY", 6000.0, 3300.0),
        ("BARO_PROBE_EXT", 4.0, 0.0),
        ("LEAK1_PIN", 1.0, -1.0),
        ("ATC_ANG_RLL_P", cfg.kp_att_roll, 4.5),
        ("ATC_ANG_PIT_P", cfg.kp_att_pitch, 4.5),
        ("ATC_ANG_YAW_P", cfg.kp_att_yaw, 4.5),
        ("ATC_RAT_PIT_P", cfg.kp_rate_pitch, 0.135),
        ("ATC_RAT_PIT_I", cfg.ki_rate_pitch, 0.135),
        ("ATC_RAT_PIT_D", cfg.kd_rate_pitch, 0.0036),
        ("ATC_RAT_YAW_P", cfg.kp_rate_yaw, 0.18),
        ("PSC_POSZ_P", cfg.kp_depth, 1.0),
        ("WPNAV_SPEED", 240.0, 100.0),
    ]
    for k, (pname, pval, pdef) in enumerate(params):
        log.write("PARM", 5000 + k * 500, pname, pval, pdef)

    # Record uploaded mission items (CMD: MAV_CMD_NAV_WAYPOINT = 16, Frame 3 = global relative alt)
    home_lat, home_lon = ned_to_latlon(0.0, 0.0)
    log.write("CMD", 15000, len(waypoints) + 1, 0, 16, 0, 0, 0, 0, home_lat, home_lon, -1.5, 3)
    for idx, (wname, wn, we, wd) in enumerate(waypoints, start=1):
        wlat, wlon = ned_to_latlon(wn, we)
        log.write("CMD", 15000 + idx * 1000, len(waypoints) + 1, idx, 16, 0, accept_radius_m, 0, 0, wlat, wlon, -wd, 3)

    # Enter ArduSub AUTO mode (ModeNum = 3)
    log.write("MODE", 25000, 3, 3, 1)
    log.write("MSG", 26000, "Arming motors - Starting 5-WP subsea inspection mission")

    dt = 0.02
    max_time_s = 95.0
    dshot = np.zeros(4, dtype=np.float64)
    sens = plant.read_sensors(dt)

    wp_idx = 0
    leg_start = np.array([0.0, 0.0, 1.5], dtype=np.float64)
    leg_int_ey = 0.0
    wp_hits: List[Dict[str, Any]] = []
    min_dist_cur = 1e9

    # Plot histories
    h_t, h_n, h_e, h_z, h_zt = [], [], [], [], []
    h_roll, h_pit, h_yaw, h_pit_des = [], [], [], []
    h_u, h_rpm, h_v, h_a, h_sig, h_teth = [], [], [], [], [], []
    energy_wh = 0.0
    esc_ah = np.zeros(4, dtype=np.float64)

    mission_done = False
    post_done_s = 0.0
    step = 0

    while plant.t < max_time_s:
        t_us = int(round((plant.t + 0.05) * 1e6))
        est = obs.update(sens, dshot, plant.pos, dt)

        if not mission_done:
            wname, wn, we, wd = waypoints[wp_idx]
            tgt = np.array([wn, we, wd], dtype=np.float64)
            diff_3d = tgt - plant.pos
            dist_3d = float(np.linalg.norm(diff_3d))
            dist_xy = float(math.hypot(diff_3d[0], diff_3d[1]))
            min_dist_cur = min(min_dist_cur, dist_3d)

            # Check waypoint arrival
            if dist_3d <= accept_radius_m or (dist_xy <= accept_radius_m and abs(diff_3d[2]) <= 1.2):
                wp_hits.append({
                    "wp_index": wp_idx + 1,
                    "name": wname,
                    "target_ned_m": [wn, we, wd],
                    "reached_at_s": round(plant.t, 2),
                    "miss_3d_m": round(dist_3d, 2),
                    "depth_err_m": round(float(plant.pos[2] - wd), 2),
                })
                log.write("MSG", t_us, f"Reached {wname} at t={plant.t:.1f}s (miss={dist_3d:.2f}m)")
                leg_start = tgt.copy()
                leg_int_ey = 0.0
                min_dist_cur = 1e9
                wp_idx += 1
                if wp_idx >= len(waypoints):
                    mission_done = True
                    log.write("MODE", t_us + 500, 2, 2, 1)  # Switch to ALT_HOLD (2)
                    log.write("MSG", t_us + 1000, "Mission complete - holding shallow station & disarming")
                    continue
                wname, wn, we, wd = waypoints[wp_idx]
                tgt = np.array([wn, we, wd], dtype=np.float64)
                diff_3d = tgt - plant.pos
                dist_3d = float(np.linalg.norm(diff_3d))
                dist_xy = float(math.hypot(diff_3d[0], diff_3d[1]))

            # 3D ILOS Path Guidance along leg (leg_start -> tgt)
            leg_vec = tgt[:2] - leg_start[:2]
            leg_len = max(float(np.linalg.norm(leg_vec)), 0.1)
            path_psi = math.atan2(leg_vec[1], leg_vec[0])
            # Cross-track error perpendicular to leg
            rel_xy = plant.pos[:2] - leg_start[:2]
            along_s = float(rel_xy[0] * math.cos(path_psi) + rel_xy[1] * math.sin(path_psi))
            cross_e = float(-rel_xy[0] * math.sin(path_psi) + rel_xy[1] * math.cos(path_psi))

            if dist_xy > 3.5:
                leg_int_ey = float(np.clip(leg_int_ey + cross_e * dt, -10.0, 10.0))
                yaw_cmd = wrap_pi(path_psi - math.atan2(cross_e + 0.14 * leg_int_ey, 5.2))
            else:
                # Direct terminal homing inside 3.5 m
                yaw_cmd = math.atan2(diff_3d[1], diff_3d[0])

            # Smooth depth ramp along leg (leads slightly ahead so Squid arrives on depth cleanly)
            frac_s = float(np.clip((along_s + 3.5) / leg_len, 0.0, 1.0))
            depth_tgt = float((1.0 - frac_s) * leg_start[2] + frac_s * wd)

            # Adaptive cruise surge (slow down gently on sharp turns or close approach)
            _, _, yaw_now = est.euler_rad
            hdg_err = abs(wrap_pi(yaw_cmd - yaw_now))
            turn_slow = max(0.35, math.cos(min(math.pi * 0.45, hdg_err)))
            approach_slow = 0.65 if dist_3d < 4.5 else 1.0
            surge_cmd = 0.34 * turn_slow * approach_slow

            cmd = PilotCommand(
                mode="DEPTH_CRUISE",
                surge=surge_cmd,
                target_depth_m=depth_tgt,
                target_yaw_rad=yaw_cmd,
            )
            _, dshot, c_diag = ctrl.compute(cmd, est, v_pack=sens.pack_v, probe_mask=obs.get_recovery_probe_mask(), dt=dt)
        else:
            # Post-mission 2s smooth brake & disarm
            post_done_s += dt
            dist_3d = float(np.linalg.norm(plant.pos - np.array([0.0, 0.0, 1.2])))
            depth_tgt = 1.2
            if post_done_s < 2.0:
                cmd = PilotCommand(mode="ANGLE_HOLD", surge=0.0, target_pitch_rad=0.0, target_yaw_rad=0.0)
                _, dshot, c_diag = ctrl.compute(cmd, est, v_pack=sens.pack_v, dt=dt)
            else:
                dshot = np.zeros(4)
                c_diag = {"theta_ref_deg": 0.0, "phi_ref_deg": 0.0, "yaw_ref_deg": 0.0, "w_des": [0, 0, 0, 0]}
                log.write("MSG", t_us, "Disarmed cleanly at surface recovery point")
                break

        sens = plant.step(dshot, dt)
        energy_wh += plant.pack_w * (dt / 3600.0)
        esc_ah += plant.esc_current_a * (dt / 3600.0)

        # ---- Write authentic ArduPilot DataFlash log packets ----
        rl, pit, yw = quat_to_euler(plant.quat)
        rl_d, pit_d, yw_d = math.degrees(rl), math.degrees(pit), math.degrees(yw) % 360.0
        des_rl = float(c_diag.get("phi_ref_deg", 0.0))
        des_pit = float(c_diag.get("theta_ref_deg", 0.0))
        des_yw = float(c_diag.get("yaw_ref_deg", yw_d)) % 360.0
        w_des = c_diag.get("w_des", [0.0, 0.0, 0.0, 0.0])

        R_now = quat_to_rotmat(plant.quat)
        v_ned = R_now @ plant.nu[:3]
        lat, lon = ned_to_latlon(float(plant.pos[0]), float(plant.pos[1]))
        alt_sub = -float(plant.pos[2])  # ArduSub convention: surface=0m, underwater is negative altitude!

        # 50 Hz high-rate core messages: ATT, IMU, RCOU
        log.write("ATT", t_us, des_rl, rl_d, des_pit, pit_d, des_yw, yw_d, 3, 0)
        log.write(
            "IMU", t_us, 0,
            float(sens.gyro_body[0]), float(sens.gyro_body[1]), float(sens.gyro_body[2]),
            float(sens.accel_body[0]), float(sens.accel_body[1]), float(sens.accel_body[2]),
            0, 0, 38.5, 1, 1,
        )
        pwms = [int(round(1500.0 + float(np.clip(u, -1.0, 1.0)) * 400.0)) for u in dshot]
        log.write("RCOU", t_us, pwms[0], pwms[1], pwms[2], pwms[3], 1500, 1500, 1500, 1500)

        # 25 Hz messages: BARO (MS5837 Bar30), RATE, POS, XKF1, SQID
        if step % 2 == 0:
            press_pa = 101325.0 + plant.rho * plant.g * max(0.0, sens.depth_m)
            log.write("BARO", t_us, 0, -float(sens.depth_m), press_pa, 16.5, -float(v_ned[2]), int(plant.t * 1000), 0.0, 16.5, 1)
            log.write(
                "RATE", t_us,
                0.0, math.degrees(float(plant.nu[3])), float(w_des[1]),
                0.0, math.degrees(float(plant.nu[4])), float(w_des[2]),
                0.0, math.degrees(float(plant.nu[5])), float(w_des[3]),
                0.0, -float(v_ned[2]), float(w_des[0]),
            )
            log.write("POS", t_us, lat, lon, alt_sub, alt_sub, alt_sub)
            log.write(
                "XKF1", t_us, 0,
                rl_d, pit_d, yw_d,
                float(v_ned[0]), float(v_ned[1]), float(v_ned[2]),
                0.0, float(plant.pos[0]), float(plant.pos[1]), float(plant.pos[2]),
            )
            log.write(
                "SQID", t_us,
                float(plant.tether.last_tension_N),
                float(plant.last_tether_wrench[4]),
                float(np.min(plant.cav_sigma)),
                float(est.u_est),
                float(min(wp_idx + 1, len(waypoints))),
                float(dist_3d),
                1 if plant.bar30_installed else 0,
            )

        # 10 Hz messages: BAT (INA238), ESC (4x AM32), MAG (IST8310)
        if step % 5 == 0:
            log.write("BAT", t_us, 0, plant.pack_v, plant.pack_v, plant.pack_a, plant.ah_used * 1000.0, energy_wh, 34)
            for mi in range(4):
                log.write(
                    "ESC", t_us, mi,
                    abs(float(sens.esc_erpm[mi])),
                    plant.pack_v,
                    float(sens.esc_current_a[mi]),
                    41.0 + 0.3 * float(sens.esc_current_a[mi]),
                    float(esc_ah[mi] * 1000.0),
                    36.0,
                )
            mag_mg = sens.mag_body * 480.0
            log.write("MAG", t_us, 0, int(mag_mg[0]), int(mag_mg[1]), int(mag_mg[2]), 0, 0, 0, 0, 0, 0, 1, int(plant.t * 1000))

        # Plot history (10 Hz)
        if step % 5 == 0:
            h_t.append(plant.t); h_n.append(float(plant.pos[0])); h_e.append(float(plant.pos[1]))
            h_z.append(float(plant.pos[2])); h_zt.append(depth_tgt)
            h_roll.append(rl_d); h_pit.append(pit_d); h_yaw.append(yw_d); h_pit_des.append(des_pit)
            h_u.append(float(plant.nu[0])); h_rpm.append(float(np.mean(np.abs(plant.rpm_act))))
            h_v.append(plant.pack_v); h_a.append(plant.pack_a)
            h_sig.append(float(np.min(plant.cav_sigma))); h_teth.append(float(plant.tether.last_tension_N))

        step += 1

    log.close()
    verify = verify_bin_log(bin_path)

    # Render crisp 4-panel dark engineering mission plot
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 8.8), dpi=145)
    fig.patch.set_facecolor("#08101e")
    for ax in axes.flat:
        ax.set_facecolor("#101c2f")
        ax.tick_params(colors="#cbd5e1", labelsize=8.5)
        for sp in ax.spines.values():
            sp.set_color("#263b59")
        ax.grid(True, color="#1c304d", alpha=0.65)

    # Panel 1: Top-down NED track (East vs North)
    ax = axes[0, 0]
    w_e = [0.0] + [w[2] for w in waypoints]
    w_n = [0.0] + [w[1] for w in waypoints]
    ax.plot(w_e, w_n, color="#64748b", ls="--", lw=1.4, label="Planned Course")
    sc = ax.scatter(h_e, h_n, c=h_z, cmap="viridis_r", s=14, zorder=4, label="Squid Track (color=Depth)")
    label_offs = [(-7.5, -1.2), (-8.5, 1.4), (1.0, 1.2), (-1.5, -2.6), (1.2, 1.2)]
    for i, (wnm, wn, we, wd) in enumerate(waypoints, start=1):
        ax.scatter([we], [wn], s=95, facecolors="none", edgecolors="#f59e0b", lw=2.0, zorder=5)
        ox, oy = label_offs[i - 1]
        ax.text(we + ox, wn + oy, f"WP{i} ({wd:.1f}m)", color="#fde68a", fontsize=8, fontweight="bold")
    ax.set_xlim(-14, 18)
    ax.set_ylim(-3, 36)
    cb = plt.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label("Depth (m)", color="#cbd5e1", fontsize=8)
    cb.ax.tick_params(colors="#cbd5e1", labelsize=7.5)
    ax.set_aspect("equal", "box")
    ax.set_title("3D Subsea Waypoint Track (0.7 kt East Current + Tether)", color="#f8fafc", fontsize=10, fontweight="bold")
    ax.set_xlabel("East (m)", color="#cbd5e1"); ax.set_ylabel("North (m)", color="#cbd5e1")
    ax.legend(loc="lower right", facecolor="#08101e", edgecolor="#263b59", labelcolor="#e2e8f0", fontsize=7.8)

    # Panel 2: Depth profile vs Target
    ax = axes[0, 1]
    ax.plot(h_t, h_zt, color="#64748b", ls="--", lw=1.5, label="Leg Depth Target")
    ax.plot(h_t, h_z, color="#22c55e", lw=2.2, label="Squid Depth (Bar30)")
    for hit in wp_hits:
        ax.axvline(hit["reached_at_s"], color="#f59e0b", ls=":", lw=1.0, alpha=0.7)
        ax.text(hit["reached_at_s"] + 0.3, hit["target_ned_m"][2] - 0.5, f"WP{hit['wp_index']}", color="#fde68a", fontsize=7.5)
    ax.invert_yaxis()
    ax.set_title("Depth Tracking Profile (Pitch-to-Dive + Noisy Bar30)", color="#f8fafc", fontsize=10, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Depth (m)", color="#cbd5e1")
    ax.legend(facecolor="#08101e", edgecolor="#263b59", labelcolor="#e2e8f0", fontsize=8)

    # Panel 3: Attitude (Pitch vs Target, Roll)
    ax = axes[1, 0]
    ax.plot(h_t, h_pit_des, color="#7dd3fc", ls="--", lw=1.2, alpha=0.8, label="DesPitch (deg)")
    ax.plot(h_t, h_pit, color="#38bdf8", lw=2.0, label="Actual Pitch (deg)")
    ax.plot(h_t, h_roll, color="#f59e0b", lw=1.6, label=f"Roll (max {max(abs(r) for r in h_roll):.1f}°)")
    ax.axhline(0.0, color="#475569", lw=0.8)
    ax.set_title("Attitude Tracking (Quaternion Cascaded PID + Tether FF)", color="#f8fafc", fontsize=10, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Angle (deg)", color="#cbd5e1")
    ax.legend(facecolor="#08101e", edgecolor="#263b59", labelcolor="#e2e8f0", fontsize=8)

    # Panel 4: Speed, Current Draw & Cavitation Sigma
    ax = axes[1, 1]
    ax.plot(h_t, h_u, color="#38bdf8", lw=2.0, label=f"Surge u (peak {max(h_u):.2f} m/s)")
    ax.plot(h_t, h_sig, color="#a78bfa", lw=1.5, ls="--", label=f"Min Cav σ={min(h_sig):.2f}")
    ax.axhline(0.38, color="#ef4444", ls=":", lw=1.0)
    ax.set_ylim(-0.5, 4.0)
    ax_r = ax.twinx()
    ax_r.plot(h_t, h_a, color="#22c55e", lw=1.6, label=f"12S Bus A (peak {max(h_a):.1f}A)")
    ax_r.tick_params(colors="#86efac", labelsize=8)
    ax_r.set_ylabel("12S Bus Current (A)", color="#22c55e")
    ax.set_title(f"Propulsion, Cavitation & Energy ({energy_wh:.1f} Wh used)", color="#f8fafc", fontsize=10, fontweight="bold")
    ax.set_xlabel("Time (s)", color="#cbd5e1"); ax.set_ylabel("Speed (m/s) / σ", color="#cbd5e1")
    ax.legend(loc="upper right", facecolor="#08101e", edgecolor="#263b59", labelcolor="#e2e8f0", fontsize=7.8)

    fig.suptitle("Project Squid V8.6 — Autonomous 5-Waypoint Subsea Mission (ArduPilot DataFlash Logged)", color="#f8fafc", fontsize=11.8, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(png_path, facecolor=fig.get_facecolor())
    plt.close(fig)

    summary = {
        "mission_completed": mission_done,
        "waypoints_reached": len(wp_hits),
        "waypoints_total": len(waypoints),
        "duration_s": round(plant.t, 2),
        "distance_traveled_m": round(float(sum(math.hypot(h_n[i]-h_n[i-1], h_e[i]-h_e[i-1]) for i in range(1, len(h_n)))), 1),
        "max_speed_mps": round(max(h_u), 2),
        "max_depth_m": round(max(h_z), 2),
        "max_abs_roll_deg": round(max(abs(r) for r in h_roll), 2),
        "min_cavitation_sigma": round(min(h_sig), 2),
        "min_pack_v": round(min(h_v), 2),
        "peak_pack_a": round(max(h_a), 1),
        "energy_used_wh": round(energy_wh, 2),
        "wp_hits": wp_hits,
        "bin_log_path": str(bin_path),
        "ascii_log_path": str(log_path),
        "plot_path": str(png_path),
        "bin_verification": verify,
    }
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_waypoint_mission()
