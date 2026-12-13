"""Project Squid V9.5 — Live 3D WebGL2 Subsea Pilot Cockpit & ArduSub SITL/HITL Server.

Launch from PowerShell:
  # Run GUI directly from real ArduSub SITL (WSL2 lockstep JSON UDP 9002 + MAVLink UDP 14550):
  C:\\Users\\RYAN-PERSONAL\\Engineering\\Environment\\.venv\\Scripts\\python.exe sim\\squid_pilot.py --sitl

  # Standalone Python surrogate mode (no WSL2 / ArduSub required):
  C:\\Users\\RYAN-PERSONAL\\Engineering\\Environment\\.venv\\Scripts\\python.exe sim\\squid_pilot.py

Features:
  - True Lockstep ArduSub SITL JSON UDP server (`0.0.0.0:9002`, magic 18458 / 29569):
    steps the 6-DOF SquidPlant synchronously at ArduSub's 400 Hz physics rate (50 Hz PBD tether)
    and replies with `\n{...}\n` framed IMU/NED/attitude/velocity packets with strictly monotonic timestamps.
  - Pure-Python MAVLink v2 Bridge (`udp:0.0.0.0:14550` or `tcp:127.0.0.1:5760`):
    forwards browser keyboard/gamepad controls via `RC_CHANNELS_OVERRIDE` (CH1..CH12),
    handles Arm/Disarm (`COMMAND_LONG`), live `SQID_*` gain sliders (`PARAM_SET`), and displays
    real-time ArduSub `STATUSTEXT` + `squid_control.lua` `NAMED_VALUE_FLOAT` HUD targets!
  - Zero-dependency GPU WebGL2 3D underwater cockpit with CAD-matched Squid V8.6 hull,
    21-node yellow Fathom tether, caustics, volumetric headlight, and live strip charts.
"""

from __future__ import annotations

import argparse
import asyncio
import http.server
import io
import json
import math
from pathlib import Path
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
from typing import Any, Dict, Optional
import webbrowser

import numpy as np
import websockets

SIM_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SIM_DIR.parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from mavlink_sitl_bridge import MavlinkSitlBridge
from squid_controller import ControllerConfig, PilotCommand, SquidController
from squid_plant import OnboardObserver, SquidPlant, quat_to_euler, quat_to_rotmat


def launch_squid_pilot(
    manifest_path: Path,
    *,
    port: int = 8766,
    ardupilot_udp_port: int = 0,
    mavlink_endpoint: str = "",
    sitl_primary: bool = False,
    launch_wsl: bool = False,
    wsl_wipe: bool = False,
    wsl_mavproxy: bool = False,
    wsl_instance: int = 0,
    blueos_stack: bool = False,
    blueos_port: int = 8085,
    cockpit_port: int = 8086,
    open_browser: bool = True,
) -> None:
    plant = SquidPlant(manifest_path, seed=42)
    plant.reset(depth_m=3.5, yaw_rad=0.0)
    cfg = ControllerConfig()
    ctrl = SquidController(plant, cfg)
    ctrl.reset(yaw_rad=0.0)
    obs = OnboardObserver(
        prop_pitch_m=plant.prop_pitch_m,
        drag_quad_x=float(plant.D_quad[0]),
        max_rpm=plant.max_loaded_rpm,
    )
    obs.reset(depth_m=3.5, yaw_rad=0.0)

    ui_path = SIM_DIR / "cockpit_3d.html"
    ws_port = port + 1
    plant_lock = threading.Lock()
    stop_event = threading.Event()

    sitl_configured = bool(sitl_primary or ardupilot_udp_port > 0 or blueos_stack)
    if sitl_configured and ardupilot_udp_port <= 0:
        ardupilot_udp_port = 9002
    if sitl_configured and not mavlink_endpoint:
        # In --blueos mode, ALL topside MAVLink strictly traverses squid-blueos eth0 (Fathom-X tc netem)!
        mavlink_endpoint = "tcp:127.0.0.1:5777" if blueos_stack else "udp:0.0.0.0:14550"

    blueos_state: Dict[str, Any] = {
        "active": bool(blueos_stack),
        "blueos_url": f"http://127.0.0.1:{blueos_port}/",
        "cockpit_url": f"http://127.0.0.1:{cockpit_port}/",
        "fathomx_profile": "nominal",
        "fathomx_busy": False,
    }
    uvc_lock = threading.Lock()
    uvc_cond = threading.Condition(uvc_lock)
    uvc_state: Dict[str, Any] = {
        "jpeg": None,
        "ts": 0.0,
        "frames": 0,
        "fps": 0.0,
        "fps_t0": time.monotonic(),
        "fps_n": 0,
        "owner": "",
        "owner_visible": False,
    }

    def _win_to_wsl_path(p: Path) -> str:
        rp = p.resolve()
        drv = rp.drive.rstrip(":").lower()
        rest = rp.as_posix().split(":", 1)[-1].lstrip("/")
        return f"/mnt/{drv}/{rest}"

    def _apply_fathomx_profile(profile: str) -> Dict[str, Any]:
        if profile not in ("nominal", "degraded", "congested", "cut", "status"):
            return {"ok": False, "error": f"Unknown profile {profile}"}
        script_posix = _win_to_wsl_path(PROJECT_ROOT / "firmware" / "blueos" / "fathomx_link.sh")
        blueos_state["fathomx_busy"] = True
        try:
            res = subprocess.run(
                ["wsl.exe", "--", "bash", script_posix, profile],
                capture_output=True, text=True, timeout=8,
            )
            txt = (res.stdout or "").strip()
            data = json.loads(txt) if txt.startswith("{") else {"ok": res.returncode == 0, "raw": txt}
            if data.get("ok") and profile != "status":
                blueos_state["fathomx_profile"] = profile
                print(f"[Fathom-X tc-netem] Applied profile={profile}: {txt}")
            return data
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            blueos_state["fathomx_busy"] = False

    def _render_synthetic_uvc_jpeg() -> bytes:
        """Render a lightweight 1280x720 underwater HUD/horizon MJPEG fallback frame when browser UVC push is idle."""
        from PIL import Image, ImageDraw
        W, H = 1280, 720
        with plant_lock:
            z = float(plant.pos[2])
            rl, pit, yw = quat_to_euler(plant.quat)
            spd = float(np.linalg.norm(plant.nu[:3]))
            pv = float(plant.pack_v)
            pa = float(plant.pack_a)
            t_sim = float(plant.t)
        d_frac = min(1.0, max(0.0, z / 18.0))
        bg_r = int(18 * (1 - d_frac) + 6 * d_frac)
        bg_g = int(54 * (1 - d_frac) + 20 * d_frac)
        bg_b = int(46 * (1 - d_frac) + 18 * d_frac)
        img = Image.new("RGB", (W, H), (bg_r, bg_g, bg_b))
        dr = ImageDraw.Draw(img)
        # Subtle animated drifting lake particulates & horizon pitch line
        pit_deg = math.degrees(pit)
        rl_deg = math.degrees(rl)
        hdg = math.degrees(yw) % 360.0
        cx, cy = W // 2, H // 2
        y_hor = int(cy + pit_deg * 3.0)
        dx = int(120 * math.cos(-rl))
        dy = int(120 * math.sin(-rl))
        dr.line([(cx - dx, y_hor - dy), (cx + dx, y_hor + dy)], fill=(242, 108, 29), width=2)
        dr.rectangle([cx - 6, cy - 6, cx + 6, cy + 6], outline=(56, 189, 248), width=1)
        for k in range(18):
            px = int((k * 97 + t_sim * (24 + (k % 5) * 8)) % W)
            py = int((k * 53 + math.sin(t_sim + k) * 14) % H)
            dr.ellipse([px - 1, py - 1, px + 2, py + 2], fill=(130, 165, 145))
        dr.rectangle([0, 0, W, 28], fill=(18, 18, 18))
        dr.rectangle([0, 28, W, 30], fill=(242, 108, 29))
        dr.text(
            (10, 8),
            f"SQUID UVC H264 | D {z:4.2f}m | SPD {spd:4.2f}m/s | HDG {hdg:05.1f} | P {pit_deg:+5.1f} R {rl_deg:+5.1f} | {pv:4.1f}V {pa:4.1f}A",
            fill=(232, 232, 232),
        )
        dr.rectangle([0, H - 24, W, H], fill=(18, 18, 18))
        dr.text(
            (10, H - 18),
            f"BLUEOS FATHOM-X: {blueos_state['fathomx_profile'].upper()}  |  T+{t_sim:6.1f}s  |  Open http://127.0.0.1:{port}/ for live 3D Nose FPV",
            fill=(170, 170, 170),
        )
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=76)
        return buf.getvalue()

    cmd_state: Dict[str, Any] = {
        "mode": "ANGLE_HOLD",
        "surge": 0.0,
        "pitch": 0.0,
        "yaw": 0.0,
        "roll": 0.0,
        "target_depth": 3.5,
        "target_yaw_rad": None,
        "target_track_y": 0.0,
        "level_pitch_until": 0.0,
        "backend": "sitl" if sitl_configured else "surrogate",
        "scenario": "FREE_PILOT",
        "scenario_t0": 0.0,
        "paused": False,
    }

    sitl_state: Dict[str, Any] = {
        "last_pkt_t": 0.0,
        "hz": 0.0,
        "pwms": [1500, 1500, 1500, 1500],
        "frames": 0,
        "timestamp_s": 0.0,
        "last_frame_count": -1,
        "esc_neutral_streak": 0,
        "esc_armed_ready": False,
        "last_logged_msg_count": 0,
    }

    # Optionally launch real BlueOS 1.4.7 + Fathom-X + BlueRobotics Cockpit stack in WSL2 Docker
    # NOTE: Start BlueOS BEFORE MavlinkSitlBridge so we learn WSL_ETH0_IP and route topside MAVLink strictly over eth0!
    if blueos_stack:
        blueos_script_posix = _win_to_wsl_path(PROJECT_ROOT / "firmware" / "blueos" / "run_blueos_stack.sh")
        ardusub_tcp_port = 5760 + 10 * int(wsl_instance)
        print(f"[BlueOS Stack] Launching real BlueOS 1.4.7 + Cockpit (:{cockpit_port}) + Fathom-X tc-netem...")
        try:
            r_bo = subprocess.run(
                [
                    "wsl.exe", "--", "bash", blueos_script_posix,
                    "--start",
                    "--pilot-port", str(port),
                    "--phys-udp-port", str(ardupilot_udp_port),
                    "--mav-port", "14550",
                    "--ardusub-tcp-port", str(ardusub_tcp_port),
                    "--blueos-port", str(blueos_port),
                    "--cockpit-port", str(cockpit_port),
                ],
                capture_output=True, text=True, timeout=45,
            )
            if r_bo.stdout.strip():
                print(r_bo.stdout.strip())
                for line in r_bo.stdout.splitlines():
                    if line.startswith("SQUID_WSL_IP="):
                        wsl_ip = line.split("=", 1)[1].strip()
                        if wsl_ip:
                            blueos_state["wsl_ip"] = wsl_ip
                            blueos_state["blueos_url"] = f"http://{wsl_ip}/"
                            blueos_state["cockpit_url"] = f"http://{wsl_ip}:{cockpit_port}/"
            if r_bo.returncode != 0 and r_bo.stderr.strip():
                print(f"[BlueOS Stack ERROR] {r_bo.stderr.strip()}")
        except Exception as exc:
            print(f"[BlueOS Stack ERROR] Failed to start BlueOS stack: {exc}")

    if blueos_stack and mavlink_endpoint == "tcp:127.0.0.1:5777" and blueos_state.get("wsl_ip"):
        # Route Squid's topside MAVLink strictly over WSL2 eth0 (Fathom-X tc-netem & cut!)
        mavlink_endpoint = f"tcp:{blueos_state['wsl_ip']}:5777"

    # Optional MAVLink v2 Bridge (RC override, Arm/Disarm, PARAM_SET, STATUSTEXT, NAMED_VALUE_FLOAT)
    mav_bridge: Optional[MavlinkSitlBridge] = None
    if mavlink_endpoint:
        mav_bridge = MavlinkSitlBridge(mavlink_endpoint)
        mav_bridge.start()

    # True Lockstep ArduPilot JSON UDP Physics Server (binds 0.0.0.0 so WSL2 NAT & localhost both work!)
    udp_sock_holder: Dict[str, Optional[socket.socket]] = {"sock": None}
    if ardupilot_udp_port > 0:
        def _ardupilot_udp_loop() -> None:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("0.0.0.0", ardupilot_udp_port))
            sock.settimeout(0.25)
            udp_sock_holder["sock"] = sock
            print(f"[ArduSub SITL Lockstep] Listening JSON UDP on 0.0.0.0:{ardupilot_udp_port}")
            hz_window_t0 = time.monotonic()
            hz_window_n = 0

            while not stop_event.is_set():
                try:
                    pkt, addr = sock.recvfrom(1024)
                except socket.timeout:
                    continue
                except OSError:
                    break

                if len(pkt) < 40:
                    continue
                magic, frame_rate, frame_count = struct.unpack_from("<HHI", pkt, 0)
                if magic == 18458 and len(pkt) >= 40:
                    pwms = struct.unpack_from("<16H", pkt, 8)
                elif magic == 29569 and len(pkt) >= 72:
                    pwms = struct.unpack_from("<32H", pkt, 8)
                else:
                    continue

                rate_hz = max(50, min(2000, int(frame_rate) if frame_rate > 0 else 400))
                dt_sitl = 1.0 / float(rate_hz)

                # Detect fresh SITL process restart (frame_count wraps back near 0)
                prev_fc = sitl_state["last_frame_count"]
                if prev_fc >= 0 and frame_count < prev_fc and frame_count < 15:
                    sitl_state["timestamp_s"] = 0.0
                    sitl_state["esc_neutral_streak"] = 0
                    sitl_state["esc_armed_ready"] = False
                sitl_state["last_frame_count"] = int(frame_count)

                # Realistic AM32 3D ESC PWM decoder:
                #   1. pwm < 900 or > 2200 (e.g. 0 us disabled/boot output) -> 0.0 (OFF, NEVER full reverse!)
                #   2. Like real AM32 3D ESCs, stay locked OFF until >=10 consecutive neutral (1460..1540 us)
                #      frames are seen (prevents ArduSub boot 0/1100 us pre-Lua pulses from blasting full reverse!)
                raw4 = [int(x) for x in pwms[: plant.n_t]]
                all_neutral = all(1460 <= p <= 1540 for p in raw4)
                if not sitl_state["esc_armed_ready"]:
                    if all_neutral:
                        sitl_state["esc_neutral_streak"] += 1
                        if sitl_state["esc_neutral_streak"] >= 10:
                            sitl_state["esc_armed_ready"] = True
                            print(f"[AM32 ESC Sim] Valid 1500us neutral seen -> 3D ESCs ready (PWM={raw4})")
                    else:
                        sitl_state["esc_neutral_streak"] = 0

                dshot = np.zeros(plant.n_t, dtype=np.float64)
                if sitl_state["esc_armed_ready"]:
                    for i, p_us in enumerate(raw4):
                        if 900 <= p_us <= 2200:
                            dshot[i] = float(np.clip((p_us - 1500.0) / 400.0, -1.0, 1.0))
                        else:
                            dshot[i] = 0.0

                with plant_lock:
                    if cmd_state["backend"] == "sitl" and not cmd_state["paused"]:
                        plant.step(dshot, dt_sitl, skip_sensors=True)
                    sitl_state["timestamp_s"] += dt_sitl
                    ts_out = sitl_state["timestamp_s"]
                    rl, pit, yw = quat_to_euler(plant.quat)
                    R = quat_to_rotmat(plant.quat)
                    vel_ned = (R @ plant.nu[:3]).tolist()
                    pos_out = (
                        plant.pos.tolist()
                        if plant.bar30_installed
                        else [float(plant.pos[0]), float(plant.pos[1]), 0.05]
                    )
                    gyro_out = plant.nu[3:].tolist()
                    accel_out = plant.last_accel_body.tolist()

                now_m = time.monotonic()
                sitl_state["last_pkt_t"] = now_m
                sitl_state["pwms"] = [int(x) for x in pwms[: plant.n_t]]
                sitl_state["frames"] += 1
                hz_window_n += 1
                if now_m - hz_window_t0 >= 0.5:
                    sitl_state["hz"] = round(hz_window_n / max(now_m - hz_window_t0, 1e-3), 1)
                    hz_window_t0 = now_m
                    hz_window_n = 0

                reply = {
                    "timestamp": round(ts_out, 6),
                    "imu": {
                        "gyro": gyro_out,
                        "accel_body": accel_out,
                    },
                    "position": pos_out,
                    "attitude": [rl, pit, yw],
                    "velocity": vel_ned,
                }
                # ArduPilot SIM_JSON.cpp requires newline-framed JSON: `\n{...}\n`
                try:
                    sock.sendto(("\n" + json.dumps(reply) + "\n").encode("utf-8"), addr)
                except OSError:
                    pass

        threading.Thread(target=_ardupilot_udp_loop, name="sitl-json-lockstep", daemon=True).start()

    # HTTP server serving live-reloaded cockpit_3d.html
    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                html = ui_path.read_text(encoding="utf-8")
                html = html.replace("__WS_PORT__", str(ws_port)).replace("__ROV_NAME__", plant.project_name)
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            elif self.path in ("/mesh/squid_v88_cad.bin", "/mesh/squid_prop_cad.bin"):
                mesh_p = SIM_DIR / Path(self.path).name
                if mesh_p.exists():
                    body = mesh_p.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()
            elif self.path == "/uvc.mjpg":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                last_seq = -1
                last_send = 0.0
                try:
                    while not stop_event.is_set():
                        with uvc_cond:
                            if uvc_state["frames"] == last_seq:
                                uvc_cond.wait(timeout=1.0 / 30.0)
                            now_m = time.monotonic()
                            if uvc_state["jpeg"] is not None and (now_m - uvc_state["ts"]) < 2.0:
                                jpg = uvc_state["jpeg"]
                                last_seq = uvc_state["frames"]
                            else:
                                jpg = None
                        if jpg is None:
                            jpg = _render_synthetic_uvc_jpeg()
                        hdr = (
                            b"--frame\r\n"
                            b"Content-Type: image/jpeg\r\n"
                            + f"Content-Length: {len(jpg)}\r\n\r\n".encode("ascii")
                        )
                        self.wfile.write(hdr + jpg + b"\r\n")
                        self.wfile.flush()
                        now_send = time.monotonic()
                        # Pace cleanly to <= 30 fps max so GStreamer never backs up
                        rem = (1.0 / 30.0) - (now_send - last_send)
                        if rem > 0.002:
                            time.sleep(rem)
                        last_send = time.monotonic()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return
            elif self.path == "/health":
                body = json.dumps({
                    "ok": True,
                    "project": plant.project_name,
                    "ws_port": ws_port,
                    "sitl_configured": sitl_configured,
                    "sitl_udp_port": ardupilot_udp_port,
                    "mavlink": mavlink_endpoint,
                    "blueos_active": blueos_state["active"],
                    "blueos_url": blueos_state["blueos_url"],
                    "cockpit_url": blueos_state["cockpit_url"],
                    "wsl_ip": blueos_state.get("wsl_ip", "127.0.0.1"),
                    "fathomx_profile": blueos_state["fathomx_profile"],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self) -> None:
            clen = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(clen) if clen > 0 else b""
            if self.path == "/uvc_frame":
                if raw and len(raw) > 256:
                    now_m = time.monotonic()
                    cid = self.headers.get("X-UVC-Client", "") or self.client_address[0]
                    vis = self.headers.get("X-UVC-Visible", "1") != "0"
                    with uvc_cond:
                        cur_owner = uvc_state["owner"]
                        stale = (now_m - uvc_state["ts"]) > 0.8
                        can_take = (
                            not cur_owner
                            or cur_owner == cid
                            or stale
                            or (vis and not uvc_state["owner_visible"])
                        )
                        if can_take:
                            uvc_state["owner"] = cid
                            uvc_state["owner_visible"] = vis
                            uvc_state["jpeg"] = raw
                            uvc_state["ts"] = now_m
                            uvc_state["frames"] += 1
                            uvc_state["fps_n"] += 1
                            if now_m - uvc_state["fps_t0"] >= 1.0:
                                uvc_state["fps"] = round(uvc_state["fps_n"] / max(now_m - uvc_state["fps_t0"], 1e-3), 1)
                                uvc_state["fps_t0"] = now_m
                                uvc_state["fps_n"] = 0
                            uvc_cond.notify_all()
                self.send_response(204)
                self.end_headers()
            elif self.path == "/fathomx":
                try:
                    req = json.loads(raw.decode("utf-8")) if raw else {}
                except Exception:
                    req = {}
                res = _apply_fathomx_profile(str(req.get("profile", "status")))
                body = json.dumps(res).encode("utf-8")
                self.send_response(200 if res.get("ok") else 500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:
            return

    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", port), _Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    url = f"http://127.0.0.1:{port}/"
    cs = plant.cfd_summary
    print(f"\n=== Project Squid V9.5 — WebGL2 3D Subsea Pilot & ArduSub SITL Cockpit ===")
    print(f"  Cockpit URL : {url}")
    print(f"  WebSocket   : ws://127.0.0.1:{ws_port}")
    print(
        f"  CFD Drag    : {cs.get('source')} | Fd={cs.get('drag_total_N')}N "
        f"(P={cs.get('drag_pressure_N','-')}N, V={cs.get('drag_viscous_N','-')}N) @ {cs.get('speed_mps')}m/s "
        f"| Cd={cs.get('cd_stl')} | Lift={cs.get('lift_z_N', 0.0)}N"
    )
    if sitl_configured:
        print(f"  SITL Mode   : ACTIVE (JSON Lockstep UDP 0.0.0.0:{ardupilot_udp_port} | MAVLink {mavlink_endpoint})")
    else:
        print("  SITL Mode   : Python Surrogate (pass --sitl to drive from ArduSub SITL)")
    print("  Controls    : W/S Surge | A/D Yaw | Up/Down Pitch | Q/E Roll | X Level 0° | M Arm/Disarm | 1-6 Modes | C Cam")
    print("  Press Ctrl+C to stop.\n")

    # Optionally launch & manage WSL2 ArduSub SITL directly (single-window, clean teardown!)
    wsl_proc: Optional[subprocess.Popen[Any]] = None
    if launch_wsl:
        wsl_script_win = (PROJECT_ROOT / "firmware" / "ardusub" / "run_ardusub_sitl.sh").resolve()
        drive = wsl_script_win.drive.rstrip(":").lower()
        rest = wsl_script_win.as_posix().split(":", 1)[-1].lstrip("/")
        wsl_script_posix = f"/mnt/{drive}/{rest}"
        mav_port_num = int(mavlink_endpoint.rsplit(":", 1)[-1]) if ":" in mavlink_endpoint else 14550
        bash_args = [
            "bash", wsl_script_posix,
            "--udp-port", str(ardupilot_udp_port),
            "--mav-port", str(mav_port_num),
            "--instance", str(wsl_instance),
        ]
        if wsl_wipe:
            bash_args.append("--wipe")
        if wsl_mavproxy:
            bash_args.append("--mavproxy")
        if blueos_stack:
            bash_args.append("--blueos")
        wsl_log_dir = PROJECT_ROOT / "reports"
        wsl_log_dir.mkdir(parents=True, exist_ok=True)
        wsl_log_path = wsl_log_dir / "ardusub_wsl_sitl.log"
        wsl_cmd_str = " ".join(bash_args) + " >/tmp/squid_ardusub_$(id -u).log 2>&1"
        print(f"[WSL2 SITL] Starting managed ArduSub SITL in WSL2 ({' '.join(bash_args[1:])})...")
        wsl_proc = subprocess.Popen(
            ["wsl.exe", "--", "bash", "-c", wsl_cmd_str],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        def _watch_wsl() -> None:
            assert wsl_proc is not None
            rc = wsl_proc.wait()
            if not stop_event.is_set():
                out = ""
                try:
                    if wsl_proc.stdout:
                        out = wsl_proc.stdout.read().strip()
                except Exception:
                    pass
                print(f"[WSL2 SITL ERROR] WSL2 launcher exited early (RC={rc}). {out}")
                try:
                    tail = subprocess.run(
                        ["wsl.exe", "--", "bash", "-c", "tail -n 25 /tmp/squid_ardusub_$(id -u).log"],
                        capture_output=True, text=True, timeout=4,
                    ).stdout.strip()
                    if tail:
                        print("[WSL2 SITL LOG TAIL]\n" + tail)
                except Exception:
                    pass
        threading.Thread(target=_watch_wsl, name="wsl-sitl-watch", daemon=True).start()
        print("[WSL2 SITL] Launched (live ArduSub stdout logged in WSL2 /tmp/squid_ardusub_<uid>.log)")

    if open_browser:
        webbrowser.open(url)

    def _reset_all(depth: float = 3.5, yaw: float = 0.0, pos_xy: tuple[float, float] = (0.0, 0.0)) -> None:
        with plant_lock:
            plant.reset(depth_m=depth, yaw_rad=yaw, pos_xy=pos_xy)
        ctrl.reset(yaw_rad=yaw)
        obs.reset(depth_m=depth, yaw_rad=yaw)
        cmd_state["target_depth"] = depth
        cmd_state["target_yaw_rad"] = None
        cmd_state["scenario"] = "FREE_PILOT"

    def _start_scenario(name: str) -> None:
        if name == "DIVE_12M":
            _reset_all(depth=1.5, yaw=0.0)
            cmd_state.update({"mode": "DEPTH_CRUISE", "surge": 0.35, "target_depth": 12.0, "target_yaw_rad": 0.0, "scenario": name})
        elif name == "CROSS_CURRENT":
            _reset_all(depth=8.0, yaw=0.0)
            with plant_lock:
                plant.v_current_ned = np.array([0.0, 0.75, 0.0])
            cmd_state.update({"mode": "TRACK_HOLD", "surge": 0.36, "target_depth": 8.0, "target_yaw_rad": 0.0, "target_track_y": 0.0, "scenario": name})
        elif name == "T1_FAULT":
            _reset_all(depth=11.0, yaw=0.0)
            with plant_lock:
                plant.thruster_health[0] = 0.0
            cmd_state.update({"mode": "DEPTH_CRUISE", "surge": 0.35, "target_depth": 1.0, "target_yaw_rad": 0.0, "scenario": name})
        elif name == "REVERSE_DIVE":
            _reset_all(depth=5.0, yaw=0.0)
            cmd_state.update({"mode": "DEPTH_CRUISE", "surge": -0.28, "target_depth": 9.0, "target_yaw_rad": 0.0, "scenario": name})
        elif name == "HOOP_RUN":
            _reset_all(depth=4.0, yaw=0.0, pos_xy=(-2.0, 0.0))
            cmd_state.update({"mode": "DEPTH_CRUISE", "surge": 0.42, "target_depth": 4.0, "target_yaw_rad": 0.0, "scenario": name})
        else:
            cmd_state["scenario"] = "FREE_PILOT"
        cmd_state["scenario_t0"] = plant.t

    async def _ws_main() -> None:
        clients: set[Any] = set()
        active_driver: Dict[str, Any] = {"ws": None, "last_input_t": 0.0}
        last_dshot = np.zeros(4, dtype=np.float64)

        async def _handler(ws: Any) -> None:
            clients.add(ws)
            if active_driver["ws"] is None:
                active_driver["ws"] = ws
            try:
                async for raw in ws:
                    try:
                        msg = json.loads(raw)
                        mtype = msg.get("type")
                        if mtype == "controls":
                            now_m = time.monotonic()
                            is_focused = bool(msg.get("focused", True))
                            has_input = any(abs(float(msg.get(k, 0.0))) > 0.02 for k in ("surge", "pitch", "yaw", "roll"))
                            if has_input:
                                active_driver["ws"] = ws
                                active_driver["last_input_t"] = now_m
                            elif active_driver["ws"] is not ws:
                                if is_focused and (now_m - active_driver["last_input_t"]) > 0.4:
                                    active_driver["ws"] = ws
                                else:
                                    continue

                            if has_input:
                                cmd_state["scenario"] = "FREE_PILOT"
                                cmd_state["target_yaw_rad"] = None
                            if cmd_state["scenario"] == "FREE_PILOT":
                                cmd_state["surge"] = float(msg.get("surge", 0.0))
                                cmd_state["pitch"] = float(msg.get("pitch", 0.0))
                                cmd_state["yaw"] = float(msg.get("yaw", 0.0))
                                cmd_state["roll"] = float(msg.get("roll", 0.0))
                                if "mode" in msg:
                                    cmd_state["mode"] = str(msg["mode"])
                                if "target_depth" in msg:
                                    cmd_state["target_depth"] = float(msg["target_depth"])
                        elif mtype == "set_mode":
                            active_driver["ws"] = ws
                            cmd_state["mode"] = str(msg.get("mode", "ANGLE_HOLD"))
                            cmd_state["scenario"] = "FREE_PILOT"
                            cmd_state["target_yaw_rad"] = None
                        elif mtype == "level_pitch":
                            active_driver["ws"] = ws
                            ctrl.level_pitch()
                            cmd_state["level_pitch_until"] = time.monotonic() + 0.30
                        elif mtype == "arm":
                            active_driver["ws"] = ws
                            want_arm = bool(msg.get("arm", True))
                            if mav_bridge is not None:
                                print(
                                    f"[Cockpit -> MAVLink] Sending ARM={want_arm} "
                                    f"(mavlink_connected={mav_bridge.connected}, esc_ready={sitl_state['esc_armed_ready']}, pwms={sitl_state['pwms']})"
                                )
                                if want_arm:
                                    # Ensure ArduSub base mode is MANUAL (19) so squid_control.lua owns SERVO1..4 cleanly
                                    mav_bridge.send_set_mode(19)
                                mav_bridge.send_arm(want_arm, force=True)
                        elif mtype == "set_backend":
                            active_driver["ws"] = ws
                            want_be = str(msg.get("backend", "sitl")).lower()
                            if want_be in ("sitl", "surrogate"):
                                cmd_state["backend"] = want_be
                        elif mtype == "fathomx":
                            prof = str(msg.get("profile", "nominal")).lower()
                            threading.Thread(target=_apply_fathomx_profile, args=(prof,), daemon=True).start()
                        elif mtype == "scenario":
                            active_driver["ws"] = ws
                            _start_scenario(str(msg.get("name", "FREE_PILOT")))
                        elif mtype == "fault":
                            active_driver["ws"] = ws
                            with plant_lock:
                                if "toggle_thruster" in msg:
                                    idx = int(msg["toggle_thruster"])
                                    if 0 <= idx < plant.n_t:
                                        new_ok = 0.0 if plant.thruster_health[idx] > 0.5 else 1.0
                                        plant.thruster_health[idx] = new_ok
                                        if new_ok > 0.5:
                                            obs.clear_thruster_fault(idx)
                                if "bilge_leak" in msg:
                                    plant.bilge_leak = bool(msg["bilge_leak"])
                                if "current_mps" in msg:
                                    plant.v_current_ned = np.array([0.0, float(msg["current_mps"]), 0.0])
                                if "bar30_installed" in msg:
                                    plant.bar30_installed = bool(msg["bar30_installed"])
                                if "realistic_sensors" in msg:
                                    plant.realistic_sensors = bool(msg["realistic_sensors"])
                                if "tether_enabled" in msg:
                                    plant.tether.enabled = bool(msg["tether_enabled"])
                                if "tether_attach_mode" in msg:
                                    plant.tether.set_attach_mode(str(msg["tether_attach_mode"]))
                                    if mav_bridge is not None:
                                        mav_bridge.send_param_set("SQID_TETH_Z", float(plant.tether.arm_frd[2]))
                                if "heavy_buoyancy" in msg:
                                    if bool(msg["heavy_buoyancy"]):
                                        plant.B_buoy = plant.W_grav + 5.0
                                    else:
                                        plant.set_buoyancy_trim(False)
                                if "paused" in msg:
                                    cmd_state["paused"] = bool(msg["paused"])
                            if msg.get("reset"):
                                _reset_all(depth=3.5, yaw=0.0)
                                last_dshot[:] = 0.0
                        elif mtype == "tuning":
                            active_driver["ws"] = ws
                            if "enable_cavitation_guard" in msg:
                                cfg.enable_cavitation_guard = bool(msg["enable_cavitation_guard"])
                            if "enable_bank_to_turn" in msg:
                                cfg.enable_bank_to_turn = bool(msg["enable_bank_to_turn"])
                            if "enable_bg_feedforward" in msg:
                                cfg.enable_bg_feedforward = bool(msg["enable_bg_feedforward"])
                            if "enable_tether_pitch_ff" in msg:
                                cfg.enable_tether_pitch_ff = bool(msg["enable_tether_pitch_ff"])
                            if "kp_att_pitch" in msg:
                                v = float(msg["kp_att_pitch"])
                                cfg.kp_att_pitch = v
                                cfg.kp_att_yaw = v * 0.80
                                if mav_bridge is not None:
                                    mav_bridge.send_param_set("SQID_KP_ATT", v)
                            if "kp_rate_pitch" in msg:
                                v = float(msg["kp_rate_pitch"])
                                cfg.kp_rate_pitch = v
                                cfg.kp_rate_yaw = v * 0.92
                                if mav_bridge is not None:
                                    mav_bridge.send_param_set("SQID_KP_RATE", v)
                            if "kp_depth" in msg:
                                v = float(msg["kp_depth"])
                                cfg.kp_depth = v
                                if mav_bridge is not None:
                                    mav_bridge.send_param_set("SQID_KP_DEP", v)
                            if "speed_sched_gain" in msg:
                                v = float(msg["speed_sched_gain"])
                                cfg.speed_sched_gain = v
                                if mav_bridge is not None:
                                    mav_bridge.send_param_set("SQID_SPD_SCH", v)
                    except Exception:
                        traceback.print_exc()
            except websockets.exceptions.ConnectionClosed:
                pass
            except Exception:
                traceback.print_exc()
            finally:
                clients.discard(ws)
                if active_driver["ws"] is ws:
                    active_driver["ws"] = next(iter(clients), None)
                    cmd_state["surge"] = cmd_state["pitch"] = cmd_state["yaw"] = cmd_state["roll"] = 0.0

        async def _physics_loop() -> None:
            nonlocal last_dshot
            dt = 1.0 / 50.0
            with plant_lock:
                sens = plant.read_sensors(dt)
            loop_tick = 0

            while not stop_event.is_set():
                t0 = time.perf_counter()
                now_m = time.monotonic()
                loop_tick += 1

                sitl_live = (ardupilot_udp_port > 0) and ((now_m - sitl_state["last_pkt_t"]) < 1.0)
                mav_snap = mav_bridge.status_snapshot() if mav_bridge is not None else {
                    "mavlink_connected": False,
                    "armed": False,
                    "ardusub_mode": "N/A",
                    "lua_mode": None,
                    "lua_theta_ref_deg": None,
                    "lua_yaw_ref_deg": None,
                    "lua_roll_shed": 0.0,
                    "lua_healthy_count": 4,
                    "messages": [],
                }

                # Forward pilot controls & switches to ArduSub SITL via MAVLink RC_CHANNELS_OVERRIDE at 25 Hz
                if mav_bridge is not None and cmd_state["backend"] == "sitl" and (loop_tick % 2 == 0):
                    with plant_lock:
                        h_list = [int(x > 0.5) for x in plant.thruster_health]
                        leak_now = bool(plant.bilge_leak)
                    mav_bridge.send_rc_override(
                        roll=cmd_state["roll"],
                        pitch=cmd_state["pitch"],
                        heave=0.0,
                        yaw=cmd_state["yaw"],
                        surge=cmd_state["surge"],
                        lateral=0.0,
                        squid_mode=cmd_state["mode"],
                        level_pitch_pulse=(now_m < cmd_state["level_pitch_until"]),
                        target_depth_m=cmd_state["target_depth"],
                        cav_guard=cfg.enable_cavitation_guard,
                        bg_ff=cfg.enable_bg_feedforward,
                        teth_ff=cfg.enable_tether_pitch_ff and plant.tether.enabled,
                        bank_turn=cfg.enable_bank_to_turn,
                        bilge_leak=leak_now,
                        thruster_health=h_list,
                    )

                if cmd_state["backend"] == "sitl":
                    # In SITL mode, the lockstep UDP JSON thread advances `plant` synchronously at 400 Hz!
                    with plant_lock:
                        sens = plant.read_sensors(dt)
                        est = obs.update(sens, plant.dshot_cmd, plant.pos, dt if sitl_live else 1e-4)
                    rl_now, pit_now, yw_now = est.euler_rad
                    theta_ref_deg = mav_snap["lua_theta_ref_deg"]
                    yaw_ref_deg = mav_snap["lua_yaw_ref_deg"]
                    hcnt = int(mav_snap["lua_healthy_count"])
                    c_diag = {
                        "mode": mav_snap["lua_mode"] or cmd_state["mode"],
                        "theta_ref_deg": round(float(theta_ref_deg), 1) if theta_ref_deg is not None else round(math.degrees(pit_now), 1),
                        "yaw_ref_deg": round(float(yaw_ref_deg), 1) if yaw_ref_deg is not None else round(math.degrees(yw_now), 1),
                        "phi_ref_deg": 0.0,
                        "roll_shed": round(float(mav_snap["lua_roll_shed"]), 2),
                        "healthy_count": hcnt,
                        "degraded": hcnt < 4,
                        "n1_fx_cap_N": 27.0,
                        "surge_scale": 1.0,
                        "bar30_warn": not est.depth_valid,
                        "source": "ARDUSUB_LUA" if sitl_live else "WAITING_SITL",
                    }
                else:
                    # Standalone Python Surrogate mode (50 Hz)
                    if not cmd_state["paused"]:
                        with plant_lock:
                            est = obs.update(sens, last_dshot, plant.pos, dt)
                            if cmd_state["scenario"] == "HOOP_RUN":
                                hoops = [(8.0, 0.0, 4.5), (17.0, 4.0, 8.5), (26.0, -2.0, 12.0), (16.0, -11.0, 6.5)]
                                best_hp = hoops[int((plant.t - cmd_state["scenario_t0"]) / 7.5) % len(hoops)]
                                dx = best_hp[0] - float(plant.pos[0])
                                dy = best_hp[1] - float(plant.pos[1])
                                cmd_state["target_yaw_rad"] = math.atan2(dy, dx)
                                cmd_state["target_depth"] = best_hp[2]

                            p_cmd = PilotCommand(
                                mode=cmd_state["mode"],
                                surge=cmd_state["surge"],
                                pitch=cmd_state["pitch"],
                                yaw=cmd_state["yaw"],
                                roll=cmd_state["roll"],
                                target_depth_m=cmd_state["target_depth"],
                                target_yaw_rad=cmd_state["target_yaw_rad"],
                                target_track_y_m=cmd_state["target_track_y"],
                            )
                            _, dshot, c_diag = ctrl.compute(
                                p_cmd,
                                est,
                                v_pack=sens.pack_v,
                                bilge_leak=sens.bilge_leak_flag,
                                probe_mask=obs.get_recovery_probe_mask(),
                                dt=dt,
                            )
                            sens = plant.step(dshot, dt)
                            last_dshot = dshot
                    else:
                        with plant_lock:
                            est = obs.update(sens, last_dshot, plant.pos, 1e-4)
                        c_diag = {"mode": cmd_state["mode"], "paused": True, "bar30_warn": not est.depth_valid}

                if clients:
                    with plant_lock:
                        payload = plant.telemetry_dict(est=est, ctrl_diag=c_diag)
                    payload["mode"] = cmd_state["mode"]
                    payload["target_depth"] = round(float(cmd_state["target_depth"]), 2)
                    payload["ardupilot_active"] = bool(sitl_live and cmd_state["backend"] == "sitl")
                    payload["sitl_configured"] = sitl_configured
                    payload["backend"] = cmd_state["backend"]
                    payload["sitl_connected"] = bool(sitl_live)
                    payload["sitl_udp_port"] = ardupilot_udp_port
                    payload["sitl_hz"] = sitl_state["hz"] if sitl_live else 0.0
                    payload["sitl_pwms"] = sitl_state["pwms"]
                    payload["esc_armed_ready"] = bool(sitl_state["esc_armed_ready"])
                    payload["mavlink_connected"] = bool(mav_snap["mavlink_connected"])
                    payload["sitl_armed"] = bool(mav_snap["armed"])
                    payload["sitl_ardusub_mode"] = mav_snap["ardusub_mode"]
                    payload["ardusub_messages"] = mav_snap["messages"]
                    payload["scenario"] = cmd_state["scenario"]
                    payload["paused"] = cmd_state["paused"]
                    payload["blueos_active"] = blueos_state["active"]
                    payload["blueos_url"] = blueos_state["blueos_url"]
                    payload["cockpit_url"] = blueos_state["cockpit_url"]
                    payload["fathomx_profile"] = blueos_state["fathomx_profile"]
                    payload["uvc_fps"] = uvc_state["fps"] if (time.monotonic() - uvc_state["ts"]) < 2.0 else 0.0
                    payload["tuning"] = {
                        "enable_cavitation_guard": cfg.enable_cavitation_guard,
                        "enable_bank_to_turn": cfg.enable_bank_to_turn,
                        "enable_bg_feedforward": cfg.enable_bg_feedforward,
                        "enable_tether_pitch_ff": cfg.enable_tether_pitch_ff,
                        "kp_att_pitch": cfg.kp_att_pitch,
                        "kp_rate_pitch": cfg.kp_rate_pitch,
                        "kp_depth": cfg.kp_depth,
                        "speed_sched_gain": cfg.speed_sched_gain,
                    }
                    txt = json.dumps(payload)
                    await asyncio.gather(*(c.send(txt) for c in list(clients)), return_exceptions=True)

                elapsed = time.perf_counter() - t0
                await asyncio.sleep(max(0.001, dt - elapsed))

        async with websockets.serve(_handler, "127.0.0.1", ws_port):
            await _physics_loop()

    try:
        asyncio.run(_ws_main())
    except KeyboardInterrupt:
        print("\nSquid 3D Pilot closed.")
    finally:
        stop_event.set()
        if blueos_stack:
            try:
                blueos_script_posix = _win_to_wsl_path(PROJECT_ROOT / "firmware" / "blueos" / "run_blueos_stack.sh")
                subprocess.run(["wsl.exe", "--", "bash", blueos_script_posix, "--stop"], capture_output=True, timeout=15)
            except Exception:
                pass
        if wsl_proc is not None:
            try:
                if wsl_instance == 0:
                    subprocess.run(["wsl.exe", "--", "pkill", "-x", "ardusub"], capture_output=True, timeout=4)
                else:
                    subprocess.run(["wsl.exe", "--", "pkill", "-f", f"instance {wsl_instance}"], capture_output=True, timeout=4)
            except Exception:
                pass
            try:
                wsl_proc.terminate()
            except Exception:
                pass
        if mav_bridge is not None:
            mav_bridge.stop()
        if udp_sock_holder["sock"] is not None:
            try:
                udp_sock_holder["sock"].close()
            except OSError:
                pass
        httpd.shutdown()


def main() -> None:
    ap = argparse.ArgumentParser(description="Project Squid V9.5 — WebGL2 3D Subsea Pilot Cockpit & ArduSub SITL Bridge")
    ap.add_argument("--manifest", default=str(PROJECT_ROOT / "system.yaml"), help="Path to Squid system.yaml")
    ap.add_argument("--port", type=int, default=8766, help="HTTP cockpit port (WebSocket uses port + 1)")
    ap.add_argument("--sitl", action="store_true", help="Run directly from ArduSub SITL (UDP JSON 9002 + MAVLink UDP 14550)")
    ap.add_argument("--launch-wsl", action="store_true", help="Automatically launch & manage WSL2 ArduSub SITL in the same session")
    ap.add_argument("--wipe", action="store_true", help="Wipe SITL eeprom.bin when launching WSL2 ArduSub")
    ap.add_argument("--mavproxy", action="store_true", help="Launch via sim_vehicle.py + MAVProxy when using --launch-wsl")
    ap.add_argument("--instance", type=int, default=0, help="ArduSub SITL instance index (default 0)")
    ap.add_argument("--ardupilot-udp", type=int, default=0, help="ArduSub JSON UDP lockstep port (default 9002 with --sitl)")
    ap.add_argument("--mavlink", default="", help="MAVLink endpoint (e.g. udp:0.0.0.0:14550 or udpout:127.0.0.1:14555)")
    ap.add_argument("--blueos", action="store_true", help="Launch real BlueOS 1.4.7 + Fathom-X tc-netem + BlueRobotics Cockpit in WSL2 Docker")
    ap.add_argument("--blueos-port", type=int, default=8085, help="Host HTTP port for BlueOS UI (default 8085)")
    ap.add_argument("--cockpit-port", type=int, default=8086, help="Host HTTP port for BlueRobotics Cockpit (default 8086)")
    ap.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = ap.parse_args()
    launch_squid_pilot(
        Path(args.manifest),
        port=args.port,
        ardupilot_udp_port=args.ardupilot_udp,
        mavlink_endpoint=args.mavlink,
        sitl_primary=bool(args.sitl or args.launch_wsl or args.blueos),
        launch_wsl=bool(args.launch_wsl or args.blueos),
        wsl_wipe=args.wipe,
        wsl_mavproxy=args.mavproxy,
        wsl_instance=args.instance,
        blueos_stack=args.blueos,
        blueos_port=args.blueos_port,
        cockpit_port=args.cockpit_port,
        open_browser=not args.no_browser,
    )


if __name__ == "__main__":
    main()
