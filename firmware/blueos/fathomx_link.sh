#!/usr/bin/env bash
# ============================================================================
# Project Squid — Emulated 50 m Fathom-X HomePlug AV Tether Link Controller
# ============================================================================
# Shapes/cuts ONLY topside Fathom-X traffic on WSL2 `eth0` between BlueOS
# (`172.18.x.x`) and Windows Topside (`HOST_IP`), leaving:
#   - `lo` (dry 4" WTE USB-C to ArduSub FC & UVC relay) 100% UNTOUCHED
#   - 400 Hz physics lockstep UDP & internal UVC HTTP port 100% UNTOUCHED
#   - General WSL2 internet traffic 100% UNTOUCHED
#
# Usage:
#   bash fathomx_link.sh nominal     # 75 Mbps, 4ms ± 2ms jitter, 0% loss
#   bash fathomx_link.sh degraded    # 10 Mbps, 45ms ± 20ms jitter, 3% loss
#   bash fathomx_link.sh congested   # 2.5 Mbps, 120ms ± 40ms jitter, 8% loss
#   bash fathomx_link.sh cut         # 100% Fathom-X drop -> triggers real ArduSub FS_GCS_ENABLE!
#   bash fathomx_link.sh clear       # Remove all tc/iptables Fathom-X rules cleanly
#   bash fathomx_link.sh status      # Print JSON link status
# ============================================================================

set -euo pipefail

CONTAINER="${SQUID_BLUEOS_CONTAINER:-squid-blueos}"
PROFILE="${1:-status}"
DEV="eth0"

if [[ -f /tmp/squid_fathomx_env ]]; then
  # shellcheck disable=SC1091
  source /tmp/squid_fathomx_env
fi
TOPSIDE_IP="${TOPSIDE_IP:-$(ip route show default 2>/dev/null | awk '{print $3; exit}')}"
PHYS_UDP_PORT="${PHYS_UDP_PORT:-9002}"
PILOT_HTTP_PORT="${PILOT_HTTP_PORT:-8766}"

if [[ "${PROFILE}" != "clear" ]] && ! docker inspect -f '{{.State.Running}}' "${CONTAINER}" 2>/dev/null | grep -q true; then
  echo "{\"ok\":false,\"error\":\"container ${CONTAINER} is not running\"}"
  exit 1
fi

run_net() {
  if docker inspect -f '{{.State.Running}}' "${CONTAINER}" 2>/dev/null | grep -q true; then
    docker exec "${CONTAINER}" bash -c "$1"
  else
    sudo bash -c "$1" 2>/dev/null || bash -c "$1" 2>/dev/null || true
  fi
}

clear_cut_iptables() {
  run_net "
    iptables -D INPUT  -i ${DEV} -j SQUID_FATHOMX_IN  2>/dev/null || true
    iptables -D OUTPUT -o ${DEV} -j SQUID_FATHOMX_OUT 2>/dev/null || true
    iptables -D INPUT  -i lo     -j SQUID_FATHOMX_LO  2>/dev/null || true
    iptables -F SQUID_FATHOMX_IN  2>/dev/null || true
    iptables -F SQUID_FATHOMX_OUT 2>/dev/null || true
    iptables -F SQUID_FATHOMX_LO  2>/dev/null || true
    iptables -X SQUID_FATHOMX_IN  2>/dev/null || true
    iptables -X SQUID_FATHOMX_OUT 2>/dev/null || true
    iptables -X SQUID_FATHOMX_LO  2>/dev/null || true
  "
}

apply_tc_netem() {
  local netem_args="$1"
  local prof_name="$2"
  clear_cut_iptables
  # Prio qdisc on eth0:
  #   Band 1 (1:1): Unshaped (400 Hz physics UDP, dry-WTE UVC HTTP, general internet)
  #   Band 3 (1:3): Shaped by Fathom-X HomePlug AV `netem` (ONLY BlueOS/Cockpit/MAVLink/WebRTC to TOPSIDE_IP!)
  run_net "
    tc qdisc del dev ${DEV} root 2>/dev/null || true
    tc qdisc add dev ${DEV} root handle 1: prio bands 3 priomap 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0
    tc qdisc add dev ${DEV} parent 1:3 handle 30: netem ${netem_args}
    # Bypass 400 Hz physics lockstep UDP & internal UVC HTTP port into unshaped Band 1
    tc filter add dev ${DEV} protocol ip parent 1: prio 1 u32 match ip protocol 17 0xff match ip dport ${PHYS_UDP_PORT} 0xffff flowid 1:1
    tc filter add dev ${DEV} protocol ip parent 1: prio 1 u32 match ip protocol 17 0xff match ip sport ${PHYS_UDP_PORT} 0xffff flowid 1:1
    tc filter add dev ${DEV} protocol ip parent 1: prio 1 u32 match ip protocol 6 0xff match ip dport ${PILOT_HTTP_PORT} 0xffff flowid 1:1
    tc filter add dev ${DEV} protocol ip parent 1: prio 1 u32 match ip protocol 6 0xff match ip sport ${PILOT_HTTP_PORT} 0xffff flowid 1:1
    # Route ALL other topside traffic (BlueOS UI, Cockpit, MAVLink, WebRTC H.264!) through Band 3 Fathom-X netem!
    tc filter add dev ${DEV} protocol ip parent 1: prio 2 u32 match ip dst ${TOPSIDE_IP}/32 flowid 1:3
    echo '${prof_name}' > /tmp/fathomx_profile
  "
}

case "${PROFILE}" in
  nominal)
    # Strictly FIFO 4 ms wire propagation delay (no random jitter packet reordering!)
    apply_tc_netem "delay 4ms rate 75mbit" "nominal"
    echo '{"ok":true,"profile":"nominal","rate_mbps":75,"delay_ms":4,"jitter_ms":0,"loss_pct":0,"cut":false}'
    ;;
  degraded)
    apply_tc_netem "delay 45ms loss 3% rate 10mbit" "degraded"
    echo '{"ok":true,"profile":"degraded","rate_mbps":10,"delay_ms":45,"jitter_ms":0,"loss_pct":3.0,"cut":false}'
    ;;
  congested)
    apply_tc_netem "delay 120ms loss 8% rate 2500kbit" "congested"
    echo '{"ok":true,"profile":"congested","rate_mbps":2.5,"delay_ms":120,"jitter_ms":0,"loss_pct":8.0,"cut":false}'
    ;;
  cut)
    clear_cut_iptables
    run_net "
      iptables -N SQUID_FATHOMX_IN
      iptables -N SQUID_FATHOMX_OUT
      iptables -N SQUID_FATHOMX_LO
      # Keep 400 Hz physics lockstep & internal dry-WTE UVC relay alive!
      iptables -A SQUID_FATHOMX_IN  -p udp --sport ${PHYS_UDP_PORT} -j RETURN
      iptables -A SQUID_FATHOMX_IN  -p udp --dport ${PHYS_UDP_PORT} -j RETURN
      iptables -A SQUID_FATHOMX_OUT -p udp --sport ${PHYS_UDP_PORT} -j RETURN
      iptables -A SQUID_FATHOMX_OUT -p udp --dport ${PHYS_UDP_PORT} -j RETURN
      iptables -A SQUID_FATHOMX_IN  -p tcp --sport ${PILOT_HTTP_PORT} -j RETURN
      iptables -A SQUID_FATHOMX_OUT -p tcp --dport ${PILOT_HTTP_PORT} -j RETURN
      # Drop 100% of topside Fathom-X traffic on eth0 (BlueOS, Cockpit, MAVLink, WebRTC video!)
      iptables -A SQUID_FATHOMX_IN  -s ${TOPSIDE_IP} -j DROP
      iptables -A SQUID_FATHOMX_OUT -d ${TOPSIDE_IP} -j DROP
      # Also block WSL2 localhostForwarding topside UI/Cockpit ports (:80, :6040, :6020, :6021) on lo
      # (dry-WTE internal ArduSub :5760, MCM :5777, RTSP :8555 & UVC :8768 remain 100% UP!)
      iptables -A SQUID_FATHOMX_LO  -p tcp -m multiport --dports 80,6040,6020,6021 -j DROP
      iptables -I INPUT  1 -i ${DEV} -j SQUID_FATHOMX_IN
      iptables -I OUTPUT 1 -o ${DEV} -j SQUID_FATHOMX_OUT
      iptables -I INPUT  1 -i lo     -j SQUID_FATHOMX_LO
      echo 'cut' > /tmp/fathomx_profile
    "
    echo '{"ok":true,"profile":"cut","rate_mbps":0,"delay_ms":0,"jitter_ms":0,"loss_pct":100,"cut":true}'
    ;;
  clear)
    clear_cut_iptables
    run_net "tc qdisc del dev ${DEV} root 2>/dev/null || true; rm -f /tmp/fathomx_profile"
    echo '{"ok":true,"profile":"cleared"}'
    ;;
  status)
    PROF="$(run_net 'cat /tmp/fathomx_profile 2>/dev/null || echo nominal')"
    QDISC="$(run_net "tc qdisc show dev ${DEV} | tr '\n' ' ' | sed 's/\"/\\\\\"/g'")"
    echo "{\"ok\":true,\"profile\":\"${PROF}\",\"qdisc\":\"${QDISC}\"}"
    ;;
  *)
    echo "Usage: $0 {nominal|degraded|congested|cut|clear|status}" >&2
    exit 2
    ;;
esac
