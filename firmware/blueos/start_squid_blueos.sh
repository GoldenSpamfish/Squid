#!/usr/bin/env bash
# ============================================================================
# Project Squid — Custom BlueOS 1.4.7 Container Entrypoint (`squid-blueos`)
# ============================================================================
# Runs `bluerobotics/blueos-core:1.4.7` with `--network host` & `--cap-add NET_ADMIN`:
#   - `lo`   (127.0.0.1)    : Unthrottled dry 4" WTE internal USB-C bus
#                             (ArduSub FC TCP :5760 + UVC MJPEG relay :8768)
#   - `eth0` (WSL2 eth0 IP) : Emulated 50 m Fathom-X HomePlug AV tether
#                             (Direct WebRTC H.264 host/prflx + BlueOS + Cockpit + MAVLink,
#                              shaped/cut strictly toward Windows Topside via `fathomx_link.sh`!)
# ============================================================================

set -euo pipefail

ARDUSUB_TCP_HOST="${ARDUSUB_TCP_HOST:-127.0.0.1}"
ARDUSUB_TCP_PORT="${ARDUSUB_TCP_PORT:-5760}"
TOPSIDE_IP="${TOPSIDE_IP:-172.18.224.1}"
MAV_PORT="${MAV_PORT:-14550}"
SQUID_UVC_MJPEG_URL="${SQUID_UVC_MJPEG_URL:-http://127.0.0.1:8768/uvc.mjpg}"
SQUID_H264_BITRATE_KBPS="${SQUID_H264_BITRATE_KBPS:-3500}"
WSL_ETH0_IP="$(ip -4 -o addr show dev eth0 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -n1)"

echo "=== Project Squid — BlueOS 1.4.7 Subsea Companion Boot (Host Net + Fathom-X eth0) ==="
echo "  eth0 (Fathom-X Tether) : ${WSL_ETH0_IP}  <-> Topside ${TOPSIDE_IP}"
echo "  lo   (Dry WTE USB-C)   : ArduSub tcp://${ARDUSUB_TCP_HOST}:${ARDUSUB_TCP_PORT} | UVC ${SQUID_UVC_MJPEG_URL}"

# 1. Configure and launch real mavlink-routerd v4
mkdir -p /etc/mavlink-router /var/logs/blueos/squid
cat << EOF > /etc/mavlink-router/main.conf
[General]
TcpServerPort=5777
ReportStats=false

[TcpEndpoint ArduSubWTE]
Address=${ARDUSUB_TCP_HOST}
Port=${ARDUSUB_TCP_PORT}

[UdpEndpoint Mavlink2Rest]
Mode=Server
Address=127.0.0.1
Port=14001

[UdpEndpoint TopsideGCS]
Mode=Normal
Address=${TOPSIDE_IP}
Port=${MAV_PORT}

[UdpEndpoint TopsideServer]
Mode=Server
Address=0.0.0.0
Port=14555
EOF

(
  while true; do
    mavlink-routerd -c /etc/mavlink-router/main.conf >>/var/logs/blueos/squid/mavlink-router.log 2>&1 || true
    sleep 1
  done
) &

# 2. Start emulated Subsea USB UVC -> Real H.264 RTSP server (over dry WTE lo -> local :8555)
(
  export SQUID_UVC_MJPEG_URL
  export SQUID_H264_BITRATE_KBPS
  export SQUID_RTSP_PORT=8555
  while true; do
    python3 /opt/squid_blueos/rtsp_uvc_bridge.py >>/var/logs/blueos/squid/rtsp_uvc.log 2>&1 || true
    sleep 1
  done
) &

# 3. Auto-register Squid Nose UVC H.264 stream into BlueOS mavlink-camera-manager once :6020 is up
(
  for _ in $(seq 1 45); do
    if curl -fsS http://127.0.0.1:6020/streams >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
  sleep 1
  CUR="$(curl -fsS http://127.0.0.1:6020/streams 2>/dev/null || echo '[]')"
  if ! echo "${CUR}" | grep -q "Squid Nose UVC"; then
    curl -fsS -X POST http://127.0.0.1:6020/streams \
      -H "Content-Type: application/json" \
      -d '{
        "name": "Squid Nose UVC (H264)",
        "source": "Redirect",
        "stream_information": {
          "endpoints": ["rtsp://127.0.0.1:8555/squid_fpv"],
          "configuration": {"type": "redirect"},
          "extended_configuration": {
            "thermal": false,
            "disable_mavlink": false,
            "disable_zenoh": false,
            "disable_thumbnails": false,
            "disable_lazy": true,
            "disable_recording": false
          }
        }
      }' >>/var/logs/blueos/squid/mcm_register.log 2>&1 || true
    echo "[Squid BlueOS] Registered 'Squid Nose UVC (H264)' in BlueOS mavlink-camera-manager"
  fi
) &

# 4. Boot real BlueOS 1.4.7 core services (video/mcm, mavlink2rest, nginx :80, linux2rest, iperf3, helper, bag)
export BLUEOS_DISABLE_STARTUP_UPDATE=true
export BLUEOS_DISABLE_MEMORY_LIMIT=true
export BLUEOS_DISABLE_SERVICES="autopilot,wifi,cable_guy,versionchooser,beacon,ping,pardal,bridget,nmea_injector,log_zipper,kraken"

/usr/bin/start-blueos-core
exec sleep infinity
