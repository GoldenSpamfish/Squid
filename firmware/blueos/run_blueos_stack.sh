#!/usr/bin/env bash
# ============================================================================
# Project Squid — Real BlueOS 1.4.7 + Fathom-X eth0 + Cockpit Orchestrator
# ============================================================================
# Uses Blue Robotics' official `--network host` mode for `bluerobotics/blueos-core:1.4.7`
# so WebRTC H.264 direct host/prflx candidates on WSL2 eth0 work natively in Windows Chrome
# with ZERO manual settings, while `fathomx_link.sh` applies scoped Linux kernel `tc netem`
# & `iptables` strictly to topside traffic on `eth0` (leaving dry-WTE `lo` & 400 Hz physics
# 100% untouched!).
# ============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ACTION="start"
HOST_IP="${HOST_IP:-}"
PILOT_PORT="${SQUID_PILOT_PORT:-8766}"
PHYS_UDP_PORT="${SQUID_UDP_PORT:-9002}"
MAV_PORT="${SQUID_MAV_PORT:-14550}"
ARDUSUB_TCP_PORT="${SQUID_ARDUSUB_TCP_PORT:-5760}"
BLUEOS_PORT="${SQUID_BLUEOS_PORT:-80}"
COCKPIT_PORT="${SQUID_COCKPIT_PORT:-8086}"
RELAY_PID_FILE="/tmp/squid_wte_uvc_relay.pid"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --start)            ACTION="start"; shift ;;
    --stop)             ACTION="stop"; shift ;;
    --host-ip)          HOST_IP="$2"; shift 2 ;;
    --pilot-port)       PILOT_PORT="$2"; shift 2 ;;
    --phys-udp-port)    PHYS_UDP_PORT="$2"; shift 2 ;;
    --mav-port)         MAV_PORT="$2"; shift 2 ;;
    --ardusub-tcp-port) ARDUSUB_TCP_PORT="$2"; shift 2 ;;
    --blueos-port)      BLUEOS_PORT="$2"; shift 2 ;;
    --cockpit-port)     COCKPIT_PORT="$2"; shift 2 ;;
    *) shift ;;
  esac
done

stop_stack() {
  echo "[Squid BlueOS Stack] Clearing Fathom-X eth0 rules & stopping containers..."
  bash "${SCRIPT_DIR}/fathomx_link.sh" clear >/dev/null 2>&1 || true
  if [[ -f "${RELAY_PID_FILE}" ]]; then
    kill "$(cat "${RELAY_PID_FILE}")" 2>/dev/null || true
    rm -f "${RELAY_PID_FILE}"
  fi
  pkill -f "wte_uvc_relay.py" 2>/dev/null || true
  docker rm -f squid-blueos squid-cockpit squid-turn >/dev/null 2>&1 || true
  rm -f /tmp/squid_fathomx_env
  echo "[Squid BlueOS Stack] Stopped cleanly."
}

if [[ "${ACTION}" == "stop" ]]; then
  stop_stack
  exit 0
fi

# Detect Windows host IP & WSL2 eth0 IP
if [[ -z "${HOST_IP}" ]]; then
  HOST_IP="$(ip route show default 2>/dev/null | awk '{print $3; exit}')"
  HOST_IP="${HOST_IP:-127.0.0.1}"
fi
WSL_ETH0_IP="$(ip -4 -o addr show dev eth0 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -n1)"
WSL_ETH0_IP="${WSL_ETH0_IP:-127.0.0.1}"

RELAY_TARGET_HOST="${HOST_IP}"
if curl -fsS --connect-timeout 1 "http://127.0.0.1:${PILOT_PORT}/health" >/dev/null 2>&1; then
  RELAY_TARGET_HOST="127.0.0.1"
fi

stop_stack

cat << EOF > /tmp/squid_fathomx_env
TOPSIDE_IP=${HOST_IP}
WSL_ETH0_IP=${WSL_ETH0_IP}
PHYS_UDP_PORT=${PHYS_UDP_PORT}
PILOT_HTTP_PORT=${PILOT_PORT}
EOF

# 1. Start dry-WTE UVC relay on lo (127.0.0.1:8768 -> Windows squid_pilot.py:/uvc.mjpg)
WTE_RELAY_BIND="127.0.0.1" \
WTE_RELAY_PORT="8768" \
WTE_RELAY_TARGET_HOST="${RELAY_TARGET_HOST}" \
WTE_RELAY_TARGET_PORT="${PILOT_PORT}" \
  nohup python3 "${SCRIPT_DIR}/wte_uvc_relay.py" >/tmp/squid_wte_uvc_relay.log 2>&1 &
echo $! > "${RELAY_PID_FILE}"

# 2. Start `squid-blueos` with `--network host` (direct WebRTC host/prflx candidates on WSL2 eth0!)
docker run -d \
  --name squid-blueos \
  --network host \
  --cap-add=NET_ADMIN \
  -v "${SCRIPT_DIR}:/opt/squid_blueos:ro" \
  -e "ARDUSUB_TCP_HOST=127.0.0.1" \
  -e "ARDUSUB_TCP_PORT=${ARDUSUB_TCP_PORT}" \
  -e "TOPSIDE_IP=${HOST_IP}" \
  -e "MAV_PORT=${MAV_PORT}" \
  -e "SQUID_UVC_MJPEG_URL=http://127.0.0.1:8768/uvc.mjpg" \
  --entrypoint /bin/bash \
  bluerobotics/blueos-core:1.4.7 \
  /opt/squid_blueos/start_squid_blueos.sh >/dev/null

# 3. Apply initial Nominal 50 m Fathom-X HomePlug AV `tc netem` shaping strictly on topside eth0!
bash "${SCRIPT_DIR}/fathomx_link.sh" nominal >/dev/null

# 4. Start official BlueRobotics Cockpit v1.19.0 topside GCS web app
docker run -d \
  --name squid-cockpit \
  -p "0.0.0.0:${COCKPIT_PORT}:8000" \
  bluerobotics/cockpit:v1.19.0 >/dev/null

echo "SQUID_WSL_IP=${WSL_ETH0_IP}"
echo "============================================================================"
echo "  Project Squid — Real BlueOS 1.4.7 + Fathom-X + Cockpit Stack RUNNING"
echo "============================================================================"
echo "  BlueOS 1.4.7 UI      : http://${WSL_ETH0_IP}/  (or http://127.0.0.1/)"
echo "  BlueRobotics Cockpit : http://${WSL_ETH0_IP}:${COCKPIT_PORT}/  (zero-config MAVLink + live WebRTC H.264!)"
echo "  mavlink2rest         : http://${WSL_ETH0_IP}:6040/"
echo "  Video Manager / WebRTC: http://${WSL_ETH0_IP}:6020/  |  ws://${WSL_ETH0_IP}:6021/"
echo "  Fathom-X Link Ctrl   : bash ${SCRIPT_DIR}/fathomx_link.sh {nominal|degraded|cut|status}"
echo "============================================================================"
