#!/usr/bin/env bash
# ============================================================================
# Project Squid V8.6 — WSL2 ArduSub SITL Launcher (JSON Lockstep + Lua Script)
# ============================================================================
# Usage inside WSL2:
#   bash /mnt/c/Users/RYAN-PERSONAL/Engineering/Squid/firmware/ardusub/run_ardusub_sitl.sh
#
# Optional env vars / flags:
#   ARDUPILOT_DIR=~/ardupilot   Path to your ArduPilot checkout
#   HOST_IP=172.x.x.1           Override Windows host IP (auto-detected by default)
#   --mavproxy                  Launch via sim_vehicle.py + MAVProxy console instead of direct binary
#   --wipe                      Wipe SITL eeprom.bin before starting (re-applies all defaults cleanly)
# ============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LUA_SRC="${SCRIPT_DIR}/squid_control.lua"
PARM_SRC="${SCRIPT_DIR}/squid_sitl.parm"
WORK_DIR="${SQUID_SITL_DIR:-$HOME/.squid_sitl}"

USE_MAVPROXY=0
WIPE_EEPROM=0
USE_BLUEOS=0
UDP_PORT="${SQUID_UDP_PORT:-9002}"
MAV_PORT="${SQUID_MAV_PORT:-14550}"
SITL_INSTANCE="${SQUID_INSTANCE:-0}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mavproxy) USE_MAVPROXY=1; shift ;;
    --wipe)     WIPE_EEPROM=1; shift ;;
    --blueos)   USE_BLUEOS=1; shift ;;
    --udp-port) UDP_PORT="$2"; shift 2 ;;
    --mav-port) MAV_PORT="$2"; shift 2 ;;
    --instance) SITL_INSTANCE="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--mavproxy] [--wipe] [--blueos] [--udp-port 9002] [--mav-port 14550] [--instance 0]"
      echo "Env: ARDUPILOT_DIR=<path> HOST_IP=<windows_ip> SQUID_SITL_DIR=<dir>"
      exit 0
      ;;
    *) shift ;;
  esac
done

# 1. Locate ArduPilot checkout (or preinstalled ardusub binary) inside WSL2
find_ardupilot() {
  if [[ -n "${ARDUPILOT_DIR:-}" && -d "${ARDUPILOT_DIR}" ]]; then
    echo "${ARDUPILOT_DIR}"
    return 0
  fi
  for cand in "$HOME/ardupilot" /home/*/ardupilot "$HOME/dev/ardupilot" /home/*/dev/ardupilot "$HOME/src/ardupilot" "$HOME/repos/ardupilot" "/opt/ardupilot"; do
    if [[ -d "$cand/ArduSub" ]]; then
      echo "$cand"
      return 0
    fi
  done
  local sv
  sv="$(command -v sim_vehicle.py 2>/dev/null || true)"
  if [[ -n "$sv" && -f "$sv" ]]; then
    echo "$(cd "$(dirname "$sv")/../.." && pwd)"
    return 0
  fi
  local found
  found="$(find "$HOME" /home -maxdepth 5 -type d -name "ArduSub" 2>/dev/null | head -n 1 || true)"
  if [[ -n "$found" ]]; then
    echo "$(cd "$found/.." && pwd)"
    return 0
  fi
  return 1
}

ARDUSUB_BIN=""
ARDUPILOT_DIR=""
if ARDUPILOT_DIR="$(find_ardupilot)"; then
  ARDUSUB_BIN="${ARDUPILOT_DIR}/build/sitl/bin/ardusub"
elif command -v ardusub >/dev/null 2>&1; then
  ARDUSUB_BIN="$(command -v ardusub)"
  ARDUPILOT_DIR="(system PATH)"
else
  echo "[ERROR] Could not find ArduPilot repository or 'ardusub' binary in WSL2."
  echo "        If already cloned elsewhere, run:"
  echo "          ARDUPILOT_DIR=/path/to/ardupilot bash $0"
  echo "        If not cloned yet, install in ~/ardupilot with:"
  echo "          git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git ~/ardupilot"
  echo "          cd ~/ardupilot && Tools/environment_install/install-prereqs-ubuntu.sh -y"
  exit 1
fi

# 2. Detect Windows Host IP (supports both WSL2 Mirrored localhost AND standard WSL2 NAT)
if [[ -z "${HOST_IP:-}" ]]; then
  if command -v curl >/dev/null 2>&1 && curl -fsS --connect-timeout 1 "http://127.0.0.1:8766/health" >/dev/null 2>&1; then
    HOST_IP="127.0.0.1"
  else
    HOST_IP="$(ip route show default 2>/dev/null | awk '{print $3; exit}')"
    if [[ -z "$HOST_IP" ]]; then
      HOST_IP="$(grep -m1 '^nameserver' /etc/resolv.conf 2>/dev/null | awk '{print $2}')"
    fi
    HOST_IP="${HOST_IP:-127.0.0.1}"
  fi
fi

# 3. Stage clean SITL workspace with scripts/squid_control.lua & squid_sitl.parm
# Avoid creating root-owned files in /home/<user> if invoked from an elevated Admin PowerShell
if [[ "$(id -u)" -eq 0 && -z "${SQUID_SITL_DIR:-}" ]]; then
  WORK_DIR="/tmp/squid_sitl_admin"
fi
mkdir -p "${WORK_DIR}/scripts" "${WORK_DIR}/logs"
cp -f "${LUA_SRC}"  "${WORK_DIR}/scripts/squid_control.lua"
cp -f "${PARM_SRC}" "${WORK_DIR}/squid_sitl.parm"
if [[ "${WIPE_EEPROM}" -eq 1 ]]; then
  rm -f "${WORK_DIR}/eeprom.bin"
  echo "[Squid SITL] Wiped ${WORK_DIR}/eeprom.bin"
fi

echo "============================================================================"
echo "  Project Squid V8.6 — ArduSub SITL (WSL2 -> Windows 3D Cockpit)"
echo "============================================================================"
echo "  ArduPilot Dir : ${ARDUPILOT_DIR}"
echo "  Work / Logs   : ${WORK_DIR} (DataFlash .BIN logs saved in ${WORK_DIR}/logs)"
echo "  Lua Script    : ${WORK_DIR}/scripts/squid_control.lua"
echo "  Params        : ${WORK_DIR}/squid_sitl.parm"
echo "  Windows Host  : ${HOST_IP} (JSON Lockstep UDP ${UDP_PORT} | MAVLink UDP ${MAV_PORT})"
echo "============================================================================"

if command -v curl >/dev/null 2>&1; then
  if ! curl -fsS --connect-timeout 1 "http://${HOST_IP}:8766/health" >/dev/null 2>&1; then
    echo "[NOTE] Windows 3D Cockpit was not reachable at http://${HOST_IP}:8766/health."
    echo "       Start it in PowerShell first:"
    echo "         C:\\Users\\RYAN-PERSONAL\\Engineering\\Environment\\.venv\\Scripts\\python.exe sim\\squid_pilot.py --sitl"
    echo "       (If already running on WSL2 NAT, allow UDP 9002 & 14550 in Windows Defender Firewall.)"
  fi
fi

# 4. Build ArduSub SITL binary if not built yet
if [[ ! -x "${ARDUSUB_BIN}" ]]; then
  echo "[Squid SITL] Building ArduSub SITL binary (one-time waf compile)..."
  (
    cd "${ARDUPILOT_DIR}"
    ./waf configure --board sitl
    ./waf sub
  )
fi

cd "${WORK_DIR}"

if [[ "${USE_MAVPROXY}" -eq 1 ]]; then
  echo "[Squid SITL] Launching via sim_vehicle.py + MAVProxy..."
  exec "${ARDUPILOT_DIR}/Tools/autotest/sim_vehicle.py" \
    -v ArduSub \
    --model "JSON:${HOST_IP}" \
    --sim-address "${HOST_IP}" \
    --sim-port-out 9002 \
    --add-param-file "${WORK_DIR}/squid_sitl.parm" \
    --out "udp:${HOST_IP}:14550" \
    --speedup 1 \
    --no-rebuild \
    --console
else
  # Clean up any leftover ardusub instance hogging TCP port 5762 when running primary instance 0
  if [[ "${SITL_INSTANCE}" -eq 0 ]] && pgrep -x ardusub >/dev/null 2>&1; then
    echo "[Squid SITL] Stopping stale background ardusub process..."
    pkill -x ardusub || true
    sleep 0.4
  fi

  DEFAULTS_ARG="${WORK_DIR}/squid_sitl.parm"
  if [[ -f "${ARDUPILOT_DIR}/Tools/autotest/default_params/sub.parm" ]]; then
    DEFAULTS_ARG="${ARDUPILOT_DIR}/Tools/autotest/default_params/sub.parm,${WORK_DIR}/squid_sitl.parm"
  fi

  SERIAL0_ARG="udpclient:${HOST_IP}:${MAV_PORT}"
  if [[ "${USE_BLUEOS}" -eq 1 ]]; then
    FAILSAFE_SRC="${SCRIPT_DIR}/../blueos/squid_blueos_failsafe.parm"
    if [[ -f "${FAILSAFE_SRC}" ]]; then
      cp -f "${FAILSAFE_SRC}" "${WORK_DIR}/squid_blueos_failsafe.parm"
      DEFAULTS_ARG="${DEFAULTS_ARG},${WORK_DIR}/squid_blueos_failsafe.parm"
    fi
    # In BlueOS mode, FC SERIAL0 is strictly a local TCP USB-C link into squid-blueos mavlink-routerd!
    SERIAL0_ARG="tcp:0"
  fi

  EXTRA_ARGS=()
  if [[ "${WIPE_EEPROM}" -eq 1 ]]; then
    EXTRA_ARGS+=(--wipe)
  fi
  if [[ "${SITL_INSTANCE}" -ne 0 ]]; then
    EXTRA_ARGS+=(--instance "${SITL_INSTANCE}")
  fi

  echo "[Squid SITL] Launching ArduSub SITL (serial0=${SERIAL0_ARG}, instance=${SITL_INSTANCE})..."
  exec "${ARDUSUB_BIN}" \
    "${EXTRA_ARGS[@]}" \
    --model JSON \
    --sim-address "${HOST_IP}" \
    --sim-port-out "${UDP_PORT}" \
    --defaults "${DEFAULTS_ARG}" \
    --serial0 "${SERIAL0_ARG}" \
    --home "33.7400,-118.4100,0,0" \
    --speedup 1
fi
