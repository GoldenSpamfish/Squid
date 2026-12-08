"""Zero-dependency Pure-Python MAVLink v2 Bridge for ArduSub SITL & Squid 3D Cockpit.

Supports:
  - UDP server bind  (`udp:0.0.0.0:14550`, default — works seamlessly with WSL2 `sim_vehicle.py --out udp:<WIN_IP>:14550`
                      or `ardusub --serial0 udpclient:<WIN_IP>:14550` without needing WSL2's dynamic IP!)
  - UDP client send  (`udpout:127.0.0.1:14550`)
  - TCP client       (`tcp:127.0.0.1:5760`, for direct `ardusub` binary under localhost forwarding)

Implemented MAVLink v2 messages (X.25 CRC-16 + canonical CRC_EXTRA):
  Outbound (GCS -> ArduSub):
    - HEARTBEAT (0, CRC_EXTRA=50)
    - SET_MODE (11, CRC_EXTRA=89)
    - PARAM_SET (23, CRC_EXTRA=168)
    - RC_CHANNELS_OVERRIDE (70, CRC_EXTRA=124, with v2 CH9..CH18 extensions)
    - COMMAND_LONG (76, CRC_EXTRA=152; MAV_CMD_COMPONENT_ARM_DISARM = 400)
  Inbound (ArduSub -> GCS):
    - HEARTBEAT (0): armed state, ArduSub custom_mode, vehicle sysid/compid
    - COMMAND_ACK (77): Arm/Disarm acknowledgement tracking
    - NAMED_VALUE_FLOAT (251): Live `SQ_PIT`, `SQ_YAW`, `SQ_MOD`, `SQ_SHED`, `SQ_HLTH` from `squid_control.lua`
    - STATUSTEXT (253): Live ArduSub & Lua status messages for 3D cockpit HUD ticker
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import socket
import struct
import threading
import time
from typing import Any, Deque, Dict, List, Optional, Tuple


# Canonical MAVLink CRC_EXTRA bytes (verified against MAVLink common.xml wire-order definitions)
CRC_EXTRA: Dict[int, int] = {
    0: 50,     # HEARTBEAT
    11: 89,    # SET_MODE
    23: 168,   # PARAM_SET
    70: 124,   # RC_CHANNELS_OVERRIDE
    76: 152,   # COMMAND_LONG
    77: 143,   # COMMAND_ACK
    251: 170,  # NAMED_VALUE_FLOAT
    253: 83,   # STATUSTEXT
}

# Full (untrimmed) payload sizes for inbound decoding
PAYLOAD_SIZES: Dict[int, int] = {
    0: 9,      # HEARTBEAT: <IBBBBB
    77: 3,     # COMMAND_ACK base: <HB
    251: 18,   # NAMED_VALUE_FLOAT: <If10s
    253: 51,   # STATUSTEXT base: <B50s
}

MAV_SEVERITY_NAMES: Dict[int, str] = {
    0: "EMERG",
    1: "ALERT",
    2: "CRIT",
    3: "ERR",
    4: "WARN",
    5: "NOTICE",
    6: "INFO",
    7: "DEBUG",
}

ARDUSUB_MODE_NAMES: Dict[int, str] = {
    0: "STABILIZE",
    1: "ACRO",
    2: "ALT_HOLD",
    3: "AUTO",
    4: "GUIDED",
    7: "CIRCLE",
    9: "SURFACE",
    16: "POSHOLD",
    19: "MANUAL",
}

SQUID_LUA_MODE_ID: Dict[str, int] = {
    "ANGLE_HOLD": 1100,
    "DEPTH_CRUISE": 1300,
    "TRACK_HOLD": 1300,   # Maps to Depth Hold in Lua (no DVL/GPS underwater)
    "STABILIZE": 1500,
    "ACRO": 1700,
    "MANUAL": 1900,
}

LUA_ID_TO_SQUID_MODE: Dict[int, str] = {
    1: "ANGLE_HOLD",
    2: "DEPTH_CRUISE",
    3: "STABILIZE",
    4: "ACRO",
    5: "MANUAL",
}


def x25_crc(data: bytes, init: int = 0xFFFF) -> int:
    """MAVLink CRC-16/MCRF4XX (X.25)."""
    crc = init
    for b in data:
        tmp = b ^ (crc & 0xFF)
        tmp ^= (tmp << 4) & 0xFF
        crc = ((crc >> 8) ^ (tmp << 8) ^ (tmp << 3) ^ (tmp >> 4)) & 0xFFFF
    return crc


def pack_mavlink2(
    msgid: int,
    payload: bytes,
    *,
    seq: int,
    sysid: int = 255,
    compid: int = 190,
) -> bytes:
    """Encode a valid MAVLink v2 frame with zero-trimming and X.25 + CRC_EXTRA checksum."""
    extra = CRC_EXTRA[msgid]
    # MAVLink v2 strips trailing zero bytes from payload (keeping >= 1 byte)
    trimmed = payload.rstrip(b"\x00")
    if not trimmed:
        trimmed = b"\x00"
    hdr = struct.pack(
        "<BBBBBBBBBB",
        0xFD,
        len(trimmed),
        0,  # incompat_flags
        0,  # compat_flags
        seq & 0xFF,
        sysid & 0xFF,
        compid & 0xFF,
        msgid & 0xFF,
        (msgid >> 8) & 0xFF,
        (msgid >> 16) & 0xFF,
    )
    crc = x25_crc(hdr[1:] + trimmed + bytes([extra]))
    return hdr + trimmed + struct.pack("<H", crc)


@dataclass
class DecodedMavFrame:
    version: int
    sysid: int
    compid: int
    msgid: int
    payload: bytes


class MavlinkStreamParser:
    """Incremental MAVLink v1/v2 stream parser resilient to fragmentation and unknown msg IDs."""

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, chunk: bytes) -> List[DecodedMavFrame]:
        self._buf.extend(chunk)
        frames: List[DecodedMavFrame] = []
        buf = self._buf
        i = 0
        n = len(buf)
        while i < n:
            stx = buf[i]
            if stx == 0xFD:
                # MAVLink v2: 10-byte header + plen + 2-byte CRC (+ optional 13-byte signature)
                if i + 10 > n:
                    break
                plen = buf[i + 1]
                incompat = buf[i + 2]
                sig_len = 13 if (incompat & 0x01) else 0
                total = 10 + plen + 2 + sig_len
                if i + total > n:
                    break
                sysid = buf[i + 5]
                compid = buf[i + 6]
                msgid = buf[i + 7] | (buf[i + 8] << 8) | (buf[i + 9] << 16)
                payload = bytes(buf[i + 10 : i + 10 + plen])
                crc_rx = buf[i + 10 + plen] | (buf[i + 11 + plen] << 8)
                if msgid in CRC_EXTRA:
                    crc_calc = x25_crc(bytes(buf[i + 1 : i + 10 + plen]) + bytes([CRC_EXTRA[msgid]]))
                    if crc_calc == crc_rx:
                        frames.append(DecodedMavFrame(2, sysid, compid, msgid, payload))
                        i += total
                        continue
                    # False start byte -> advance by 1
                    i += 1
                    continue
                # Unknown message ID: skip frame length optimistically
                i += total
            elif stx == 0xFE:
                # MAVLink v1: 6-byte header + plen + 2-byte CRC
                if i + 6 > n:
                    break
                plen = buf[i + 1]
                total = 6 + plen + 2
                if i + total > n:
                    break
                sysid = buf[i + 3]
                compid = buf[i + 4]
                msgid = buf[i + 5]
                payload = bytes(buf[i + 6 : i + 6 + plen])
                crc_rx = buf[i + 6 + plen] | (buf[i + 7 + plen] << 8)
                if msgid in CRC_EXTRA:
                    crc_calc = x25_crc(bytes(buf[i + 1 : i + 6 + plen]) + bytes([CRC_EXTRA[msgid]]))
                    if crc_calc == crc_rx:
                        frames.append(DecodedMavFrame(1, sysid, compid, msgid, payload))
                        i += total
                        continue
                    i += 1
                    continue
                i += total
            else:
                i += 1

        if i > 0:
            del buf[:i]
        # Prevent unbounded growth on garbage streams
        if len(buf) > 4096:
            del buf[:-256]
        return frames


def parse_mavlink_endpoint(spec: str) -> Tuple[str, str, int]:
    """Parse specs like `udp:0.0.0.0:14550`, `udpout:127.0.0.1:14550`, or `tcp:127.0.0.1:5760`."""
    parts = spec.strip().split(":")
    if len(parts) == 3:
        proto, host, port_s = parts
        return proto.lower(), host, int(port_s)
    if len(parts) == 2:
        return parts[0].lower(), "0.0.0.0", int(parts[1])
    return "udp", "0.0.0.0", int(spec)


class MavlinkSitlBridge:
    """Threaded zero-dependency MAVLink v2 link between Squid 3D Cockpit and ArduSub SITL."""

    def __init__(
        self,
        endpoint: str = "udp:0.0.0.0:14550",
        *,
        gcs_sysid: int = 255,
        gcs_compid: int = 190,
    ) -> None:
        self.endpoint = endpoint
        self.proto, self.host, self.port = parse_mavlink_endpoint(endpoint)
        self.gcs_sysid = gcs_sysid
        self.gcs_compid = gcs_compid

        self._lock = threading.Lock()
        self._seq = 0
        self._stop = threading.Event()
        self._sock: Optional[socket.socket] = None
        self._udp_peer: Optional[Tuple[str, int]] = None
        if self.proto == "udpout":
            self._udp_peer = (self.host, self.port)

        self._parser = MavlinkStreamParser()

        # Live inbound ArduSub telemetry state
        self.target_sysid: int = 1
        self.target_compid: int = 1
        self.last_hb_monotonic: float = 0.0
        self.armed: bool = False
        self.custom_mode: int = 19
        self.base_mode: int = 0
        self.system_status: int = 0
        self.named_floats: Dict[str, float] = {}
        self.statustext_log: Deque[Dict[str, Any]] = deque(maxlen=24)
        self.rx_packets: int = 0
        self.tx_packets: int = 0

        self._rx_thread: Optional[threading.Thread] = None
        self._hb_thread: Optional[threading.Thread] = None

    @property
    def connected(self) -> bool:
        return (time.monotonic() - self.last_hb_monotonic) < 3.5

    def start(self) -> None:
        if self.proto in ("udp", "udpout"):
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if self.proto == "udp":
                sock.bind((self.host, self.port))
            else:
                sock.bind(("0.0.0.0", 0))
            sock.settimeout(0.25)
            self._sock = sock
            print(f"[MAVLink Bridge] Listening {self.proto.upper()} on {self.host}:{self.port} (GCS sysid={self.gcs_sysid})")
        elif self.proto == "tcp":
            print(f"[MAVLink Bridge] TCP client targeting {self.host}:{self.port} (auto-reconnect)")
        else:
            raise ValueError(f"Unsupported MAVLink protocol: {self.proto}")

        self._rx_thread = threading.Thread(target=self._rx_loop, name="mavlink-rx", daemon=True)
        self._hb_thread = threading.Thread(target=self._hb_loop, name="mavlink-hb", daemon=True)
        self._rx_thread.start()
        self._hb_thread.start()

    def stop(self) -> None:
        self._stop.set()
        with self._lock:
            if self._sock is not None:
                try:
                    self._sock.close()
                except OSError:
                    pass
                self._sock = None

    def _next_seq(self) -> int:
        s = self._seq
        self._seq = (self._seq + 1) & 0xFF
        return s

    def _send_raw(self, pkt: bytes) -> bool:
        with self._lock:
            sock = self._sock
            peer = self._udp_peer
        if sock is None:
            return False
        try:
            if self.proto in ("udp", "udpout"):
                if peer is None:
                    return False
                sock.sendto(pkt, peer)
            else:
                sock.sendall(pkt)
            self.tx_packets += 1
            return True
        except OSError:
            if self.proto == "tcp":
                with self._lock:
                    if self._sock is sock:
                        try:
                            sock.close()
                        except OSError:
                            pass
                        self._sock = None
            return False

    def _rx_loop(self) -> None:
        while not self._stop.is_set():
            if self.proto == "tcp":
                if self._sock is None:
                    try:
                        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        s.settimeout(1.5)
                        s.connect((self.host, self.port))
                        s.settimeout(0.25)
                        with self._lock:
                            self._sock = s
                    except OSError:
                        time.sleep(0.5)
                        continue
                try:
                    data = self._sock.recv(2048)
                    if not data:
                        with self._lock:
                            if self._sock:
                                self._sock.close()
                                self._sock = None
                        continue
                    self._handle_bytes(data)
                except socket.timeout:
                    if self.last_hb_monotonic > 0.0 and (time.monotonic() - self.last_hb_monotonic) > 4.5:
                        with self._lock:
                            if self._sock:
                                try:
                                    self._sock.close()
                                except OSError:
                                    pass
                                self._sock = None
                    continue
                except OSError:
                    with self._lock:
                        if self._sock:
                            try:
                                self._sock.close()
                            except OSError:
                                pass
                            self._sock = None
                    time.sleep(0.3)
            else:
                sock = self._sock
                if sock is None:
                    break
                try:
                    data, addr = sock.recvfrom(2048)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if data:
                    with self._lock:
                        self._udp_peer = addr
                    self._handle_bytes(data)

    def _hb_loop(self) -> None:
        while not self._stop.is_set():
            self.send_heartbeat()
            time.sleep(0.5)

    def _handle_bytes(self, data: bytes) -> None:
        for fr in self._parser.feed(data):
            self.rx_packets += 1
            pad_len = PAYLOAD_SIZES.get(fr.msgid, len(fr.payload))
            p = fr.payload.ljust(pad_len, b"\x00")
            if fr.msgid == 0:
                # HEARTBEAT
                custom_mode, mav_type, autopilot, base_mode, sys_stat, _ = struct.unpack_from("<IBBBBB", p, 0)
                if fr.compid != 1 or autopilot == 8 or mav_type in (6, 18, 30) or fr.sysid == self.gcs_sysid:
                    continue  # Only track autopilot component (compid=1); ignore GCS/BlueOS/Camera heartbeats
                new_armed = bool(base_mode & 0x80)
                first_conn = (self.last_hb_monotonic == 0.0)
                arm_changed = (not first_conn) and (new_armed != self.armed)
                with self._lock:
                    self.target_sysid = fr.sysid
                    self.target_compid = fr.compid
                    self.custom_mode = int(custom_mode)
                    self.base_mode = int(base_mode)
                    self.armed = new_armed
                    self.system_status = int(sys_stat)
                    self.last_hb_monotonic = time.monotonic()
                if first_conn:
                    m_name = ARDUSUB_MODE_NAMES.get(int(custom_mode), str(custom_mode))
                    print(f"[MAVLink Bridge] Connected to ArduSub sysid={fr.sysid} (mode={m_name}, armed={new_armed}, peer={self._udp_peer})")
                elif arm_changed:
                    print(f"[MAVLink Bridge] ArduSub state -> {'ARMED' if new_armed else 'DISARMED'}")
            elif fr.msgid == 253:
                # STATUSTEXT
                sev, raw_txt = struct.unpack_from("<B50s", p, 0)
                txt = raw_txt.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
                if txt:
                    sev_lbl = MAV_SEVERITY_NAMES.get(int(sev), str(sev))
                    print(f"[ArduSub {sev_lbl}] {txt}")
                    with self._lock:
                        self.statustext_log.append({
                            "t": round(time.time() % 100000.0, 1),
                            "sev": sev_lbl,
                            "sev_num": int(sev),
                            "text": txt,
                        })
            elif fr.msgid == 251:
                # NAMED_VALUE_FLOAT (live targets streamed by squid_control.lua!)
                _, val, raw_name = struct.unpack_from("<If10s", p, 0)
                nm = raw_name.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip()
                if nm:
                    with self._lock:
                        self.named_floats[nm] = float(val)
            elif fr.msgid == 77:
                # COMMAND_ACK
                cmd_id, res = struct.unpack_from("<HB", p, 0)
                if cmd_id == 400 and res != 0:
                    with self._lock:
                        self.statustext_log.append({
                            "t": round(time.time() % 100000.0, 1),
                            "sev": "WARN",
                            "sev_num": 4,
                            "text": f"ARM/DISARM CMD_ACK result={res}",
                        })

    # ---- Outbound MAVLink Commands ----

    def send_heartbeat(self) -> bool:
        payload = struct.pack("<IBBBBB", 0, 6, 8, 0, 4, 3)  # MAV_TYPE_GCS=6, INVALID=8, ACTIVE=4
        pkt = pack_mavlink2(0, payload, seq=self._next_seq(), sysid=self.gcs_sysid, compid=self.gcs_compid)
        return self._send_raw(pkt)

    def send_arm(self, arm: bool, *, force: bool = True) -> bool:
        p1 = 1.0 if arm else 0.0
        p2 = 21196.0 if force else 0.0  # Magic ArduPilot force arm/disarm code for bench/SITL
        payload = struct.pack(
            "<fffffffHBBB",
            p1, p2, 0.0, 0.0, 0.0, 0.0, 0.0,
            400,  # MAV_CMD_COMPONENT_ARM_DISARM
            self.target_sysid,
            self.target_compid,
            0,
        )
        pkt = pack_mavlink2(76, payload, seq=self._next_seq(), sysid=self.gcs_sysid, compid=self.gcs_compid)
        return self._send_raw(pkt)

    def send_set_mode(self, custom_mode: int) -> bool:
        payload = struct.pack("<IBB", int(custom_mode), self.target_sysid, 1)  # MAV_MODE_FLAG_CUSTOM_MODE_ENABLED
        pkt = pack_mavlink2(11, payload, seq=self._next_seq(), sysid=self.gcs_sysid, compid=self.gcs_compid)
        return self._send_raw(pkt)

    def send_param_set(self, param_id: str, value: float) -> bool:
        pid = param_id.encode("ascii", errors="ignore")[:16].ljust(16, b"\x00")
        payload = struct.pack(
            "<fBB16sB",
            float(value),
            self.target_sysid,
            self.target_compid,
            pid,
            9,  # MAV_PARAM_TYPE_REAL32
        )
        pkt = pack_mavlink2(23, payload, seq=self._next_seq(), sysid=self.gcs_sysid, compid=self.gcs_compid)
        return self._send_raw(pkt)

    def send_rc_override(
        self,
        *,
        roll: float = 0.0,
        pitch: float = 0.0,
        heave: float = 0.0,
        yaw: float = 0.0,
        surge: float = 0.0,
        lateral: float = 0.0,
        squid_mode: str = "ANGLE_HOLD",
        level_pitch_pulse: bool = False,
        target_depth_m: float = 3.5,
        cav_guard: bool = True,
        bg_ff: bool = True,
        teth_ff: bool = True,
        bank_turn: bool = False,
        bilge_leak: bool = False,
        thruster_health: Optional[List[int]] = None,
    ) -> bool:
        """Encode pilot controls & Squid switches into MAVLink v2 RC_CHANNELS_OVERRIDE (CH1..CH12)."""
        def _axis_pwm(v: float) -> int:
            return max(1100, min(1900, int(round(1500.0 + max(-1.0, min(1.0, v)) * 400.0))))

        ch1 = _axis_pwm(roll)
        ch2 = _axis_pwm(pitch)
        ch3 = _axis_pwm(heave)
        ch4 = _axis_pwm(yaw)
        ch5 = _axis_pwm(surge)
        ch6 = _axis_pwm(lateral)
        ch7 = SQUID_LUA_MODE_ID.get(squid_mode.upper(), 1100)
        ch8 = 1900 if level_pitch_pulse else 1000
        ch9 = max(1000, min(2000, int(round(1000.0 + max(0.0, min(20.0, target_depth_m)) * 50.0))))

        flags = (1 if cav_guard else 0) | (2 if bg_ff else 0) | (4 if teth_ff else 0) | (8 if bank_turn else 0)
        ch10 = 1050 + flags * 50
        ch11 = 1900 if bilge_leak else 1000

        h_mask = 15
        if thruster_health is not None and len(thruster_health) >= 4:
            h_mask = 0
            for idx in range(4):
                if thruster_health[idx]:
                    h_mask |= (1 << idx)
        ch12 = 1050 + h_mask * 50

        payload = struct.pack(
            "<8HBB10H",
            ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8,
            self.target_sysid,
            self.target_compid,
            ch9, ch10, ch11, ch12, 0, 0, 0, 0, 0, 0,
        )
        pkt = pack_mavlink2(70, payload, seq=self._next_seq(), sysid=self.gcs_sysid, compid=self.gcs_compid)
        return self._send_raw(pkt)

    def status_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            lua_mode_id = int(round(self.named_floats.get("SQ_MOD", 0.0)))
            return {
                "mavlink_connected": self.connected,
                "armed": self.armed,
                "ardusub_mode": ARDUSUB_MODE_NAMES.get(self.custom_mode, f"MODE_{self.custom_mode}"),
                "custom_mode": self.custom_mode,
                "lua_mode": LUA_ID_TO_SQUID_MODE.get(lua_mode_id, None),
                "lua_theta_ref_deg": self.named_floats.get("SQ_PIT", None),
                "lua_yaw_ref_deg": self.named_floats.get("SQ_YAW", None),
                "lua_roll_shed": self.named_floats.get("SQ_SHED", 0.0),
                "lua_healthy_count": int(round(self.named_floats.get("SQ_HLTH", 4.0))),
                "messages": list(self.statustext_log)[-6:],
                "rx_packets": self.rx_packets,
                "tx_packets": self.tx_packets,
            }
