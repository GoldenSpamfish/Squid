#!/usr/bin/env python3
"""Zero-dependency RFC 6455 WebSocket signaling proxy for BlueOS `mavlink-camera-manager`.

Fixes a deterministic WebRTC ICE race condition in BlueRobotics Cockpit v1.19.0 on
low-latency local links (like WSL2 / localhost):
  - `mavlink-camera-manager` sends local `host` ICE candidates ~2 ms after the SDP Offer.
  - Cockpit calls `RTCPeerConnection.addIceCandidate()` immediately without queuing,
    so candidates arriving before Chrome resolves `setRemoteDescription(offer)` (~10-18 ms)
    fail with `InvalidStateError: The remote description was null` and are permanently dropped!

This proxy listens on `0.0.0.0:6021` and forwards to `mavlink-camera-manager` on
`127.0.0.1:6022`, buffering server-to-client `iceNegotiation` messages per `session_id`
until the client returns its `mediaNegotiation` (SDP Answer) — guaranteeing
`setRemoteDescription()` has resolved before any `addIceCandidate()` is called.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
import secrets
import socket
import struct
import subprocess
from typing import Dict, List, Optional, Tuple

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
LISTEN_HOST = os.environ.get("SQUID_WS_LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("SQUID_WS_LISTEN_PORT", "6021"))
UPSTREAM_HOST = os.environ.get("SQUID_WS_UPSTREAM_HOST", "127.0.0.1")
UPSTREAM_PORT = int(os.environ.get("SQUID_WS_UPSTREAM_PORT", "6022"))


def _detect_eth0_ip() -> str:
    env_ip = os.environ.get("SQUID_ETH0_IP", "").strip()
    if env_ip:
        return env_ip
    try:
        out = subprocess.check_output(["ip", "-4", "-o", "addr", "show", "dev", "eth0"], text=True, timeout=2)
        m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)/", out)
        if m:
            return m.group(1)
    except Exception:
        pass
    return ""


ETH0_IP = _detect_eth0_ip()


def _keep_server_ice(cand: str, peer_ip: str) -> bool:
    """Keep only reachable host ICE candidates (drop dead Linux docker0/br-*/10.255.x bridges)."""
    if not ETH0_IP:
        return True
    parts = cand.split()
    if len(parts) < 5:
        return True
    cand_ip = parts[4]
    if peer_ip == "127.0.0.1":
        return cand_ip in ("127.0.0.1", ETH0_IP)
    return cand_ip == ETH0_IP


async def _read_http_headers(reader: asyncio.StreamReader) -> Tuple[str, Dict[str, str]]:
    raw = await reader.readuntil(b"\r\n\r\n")
    lines = raw.decode("iso-8859-1", errors="replace").split("\r\n")
    first = lines[0]
    hdrs: Dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            hdrs[k.strip().lower()] = v.strip()
    return first, hdrs


async def _ws_read_frame(reader: asyncio.StreamReader) -> Optional[Tuple[int, bytes]]:
    """Read a complete (possibly fragmented) RFC 6455 WebSocket message."""
    chunks: List[bytes] = []
    msg_opcode: Optional[int] = None

    while True:
        try:
            hdr2 = await reader.readexactly(2)
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            return None
        b0, b1 = hdr2[0], hdr2[1]
        fin = (b0 & 0x80) != 0
        opcode = b0 & 0x0F
        masked = (b1 & 0x80) != 0
        length = b1 & 0x7F

        if length == 126:
            length = struct.unpack("!H", await reader.readexactly(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", await reader.readexactly(8))[0]

        mask_key = await reader.readexactly(4) if masked else b""
        payload = await reader.readexactly(length) if length > 0 else b""
        if masked and payload:
            payload = bytes(payload[i] ^ mask_key[i & 3] for i in range(len(payload)))

        # Control frames (8=close, 9=ping, 10=pong) can be interleaved & are never fragmented
        if opcode >= 8:
            return opcode, payload

        if msg_opcode is None:
            msg_opcode = opcode
        chunks.append(payload)
        if fin:
            return msg_opcode, b"".join(chunks)


def _ws_encode_frame(opcode: int, payload: bytes, *, mask: bool) -> bytes:
    b0 = 0x80 | (opcode & 0x0F)
    length = len(payload)
    mask_bit = 0x80 if mask else 0x00
    if length < 126:
        hdr = bytes([b0, mask_bit | length])
    elif length < 65536:
        hdr = struct.pack("!BBH", b0, mask_bit | 126, length)
    else:
        hdr = struct.pack("!BBQ", b0, mask_bit | 127, length)

    if mask:
        key = secrets.token_bytes(4)
        masked = bytes(payload[i] ^ key[i & 3] for i in range(length))
        return hdr + key + masked
    return hdr + payload


async def _ws_send(writer: asyncio.StreamWriter, opcode: int, payload: bytes, *, mask: bool) -> None:
    writer.write(_ws_encode_frame(opcode, payload, mask=mask))
    await writer.drain()


async def _handle_client(cli_r: asyncio.StreamReader, cli_w: asyncio.StreamWriter) -> None:
    up_w: Optional[asyncio.StreamWriter] = None
    try:
        req_line, hdrs = await asyncio.wait_for(_read_http_headers(cli_r), timeout=5.0)
        ws_key = hdrs.get("sec-websocket-key")
        if not ws_key:
            cli_w.write(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
            await cli_w.drain()
            return

        parts = req_line.split(" ")
        path = parts[1] if len(parts) >= 2 else "/"

        # Open upstream WebSocket to real mavlink-camera-manager on 127.0.0.1:6022
        up_r, up_w = await asyncio.wait_for(asyncio.open_connection(UPSTREAM_HOST, UPSTREAM_PORT), timeout=5.0)
        up_key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        up_req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {UPSTREAM_HOST}:{UPSTREAM_PORT}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {up_key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        up_w.write(up_req.encode("ascii"))
        await up_w.drain()
        up_status, _ = await asyncio.wait_for(_read_http_headers(up_r), timeout=5.0)
        if "101" not in up_status:
            cli_w.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            await cli_w.drain()
            return

        # Complete client WebSocket handshake
        accept = base64.b64encode(hashlib.sha1((ws_key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        cli_resp = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
        )
        cli_w.write(cli_resp.encode("ascii"))
        await cli_w.drain()

        peer = cli_w.get_extra_info("peername")
        print(f"[Proxy] +Client {peer}", flush=True)

        # Per-session ICE buffer: hold MCM->browser ICE candidates until browser returns SDP Answer!
        pending_ice: Dict[str, List[bytes]] = {}
        fallback_tasks: Dict[str, asyncio.Task[None]] = {}
        cli_send_lock = asyncio.Lock()

        async def _send_to_client(opcode: int, payload: bytes) -> None:
            async with cli_send_lock:
                await _ws_send(cli_w, opcode, payload, mask=False)

        async def _flush_ice(sid: str, delay_s: float = 0.0, reason: str = "answer") -> None:
            if delay_s > 0.0:
                await asyncio.sleep(delay_s)
            buf = pending_ice.pop(sid, None)
            t_old = fallback_tasks.pop(sid, None)
            if t_old is not None and t_old is not asyncio.current_task():
                t_old.cancel()
            if buf:
                print(f"[Proxy] {peer} sid={sid[:8]} flush {len(buf)} ICE ({reason})", flush=True)
                for raw_frame in buf:
                    await _send_to_client(1, raw_frame)

        async def _up_to_cli() -> None:
            while True:
                res = await _ws_read_frame(up_r)
                if res is None:
                    break
                opcode, payload = res
                if opcode == 8:
                    await _send_to_client(8, payload)
                    break
                if opcode == 1:
                    try:
                        msg = json.loads(payload.decode("utf-8"))
                    except Exception:
                        await _send_to_client(opcode, payload)
                        continue
                    if msg.get("type") == "negotiation":
                        inner = msg.get("content") or {}
                        ntype = inner.get("type")
                        body = inner.get("content") or {}
                        sid = body.get("session_id")
                        if ntype == "mediaNegotiation" and sid:
                            # Ensure RFC 6184 Constrained Baseline fmtp (packetization-mode=1) is advertised
                            # so Chrome/Edge/Firefox decode FU-A fragmented H.264 NALUs cleanly!
                            sdp_obj = body.get("sdp")
                            if isinstance(sdp_obj, dict) and sdp_obj.get("type") == "offer":
                                sdp_txt = str(sdp_obj.get("sdp", ""))
                                if "a=rtpmap:96 H264/90000" in sdp_txt and "a=fmtp:96 " not in sdp_txt:
                                    sdp_obj["sdp"] = sdp_txt.replace(
                                        "a=rtpmap:96 H264/90000\r\n",
                                        "a=rtpmap:96 H264/90000\r\na=fmtp:96 level-asymmetry-allowed=1;packetization-mode=1;profile-level-id=42e028\r\n",
                                        1,
                                    )
                                    payload = json.dumps(msg).encode("utf-8")
                            # SDP Offer from MCM -> buffer subsequent ICE until client sends Answer!
                            pending_ice[sid] = []
                            fallback_tasks[sid] = asyncio.create_task(_flush_ice(sid, delay_s=1.5, reason="timeout"))
                            print(f"[Proxy] {peer} sid={sid[:8]} -> OFFER", flush=True)
                            await _send_to_client(1, payload)
                            continue
                        if ntype == "iceNegotiation" and sid:
                            ice_obj = body.get("ice")
                            peer_ip = str(peer[0]) if (peer and len(peer) > 0) else ""
                            if isinstance(ice_obj, dict) and isinstance(ice_obj.get("candidate"), str):
                                if not _keep_server_ice(ice_obj["candidate"], peer_ip):
                                    continue
                            if sid in pending_ice:
                                pending_ice[sid].append(payload)
                                continue
                await _send_to_client(opcode, payload)

        async def _cli_to_up() -> None:
            while True:
                res = await _ws_read_frame(cli_r)
                if res is None:
                    break
                opcode, payload = res
                if opcode == 8:
                    await _ws_send(up_w, 8, payload, mask=True)
                    break
                if opcode == 1:
                    try:
                        msg = json.loads(payload.decode("utf-8"))
                    except Exception:
                        await _ws_send(up_w, opcode, payload, mask=True)
                        continue
                    if msg.get("type") == "negotiation":
                        inner = msg.get("content") or {}
                        ntype = inner.get("type")
                        body = inner.get("content") or {}
                        sid = body.get("session_id")
                        if ntype == "iceNegotiation":
                            ice_obj = body.get("ice")
                            if isinstance(ice_obj, dict) and isinstance(ice_obj.get("candidate"), str):
                                cand = ice_obj["candidate"]
                                if ".local" in cand and peer and isinstance(peer[0], str):
                                    new_cand = re.sub(r"\b[A-Za-z0-9-]+\.local\b", peer[0], cand)
                                    if new_cand != cand:
                                        ice_obj["candidate"] = new_cand
                                        payload = json.dumps(msg).encode("utf-8")
                                        print(f"[Proxy] {peer} sid={str(sid)[:8]} <- CLIENT_ICE (.local -> {peer[0]}): {new_cand[:90]}", flush=True)
                            await _ws_send(up_w, opcode, payload, mask=True)
                            continue
                        if ntype == "mediaNegotiation":
                            await _ws_send(up_w, opcode, payload, mask=True)
                            print(f"[Proxy] {peer} sid={str(sid)[:8]} <- ANSWER (pending={len(pending_ice.get(sid, []))})", flush=True)
                            if sid and sid in pending_ice:
                                # Client has completed setRemoteDescription + setLocalDescription!
                                # Flush buffered local ICE candidates cleanly now.
                                await _flush_ice(sid, delay_s=0.025, reason="answer")
                            continue
                await _ws_send(up_w, opcode, payload, mask=True)

        t1 = asyncio.create_task(_up_to_cli())
        t2 = asyncio.create_task(_cli_to_up())
        done, pending = await asyncio.wait({t1, t2}, return_when=asyncio.FIRST_COMPLETED)
        for t in pending:
            t.cancel()
        for t in fallback_tasks.values():
            t.cancel()
    except Exception:
        pass
    finally:
        for w in (cli_w, up_w):
            if w is not None:
                try:
                    w.close()
                except Exception:
                    pass


async def _serve() -> None:
    srv = await asyncio.start_server(_handle_client, LISTEN_HOST, LISTEN_PORT)
    print(
        f"[Squid WebRTC Proxy] Listening on ws://{LISTEN_HOST}:{LISTEN_PORT} -> ws://{UPSTREAM_HOST}:{UPSTREAM_PORT} (ICE ordered after SDP Answer)",
        flush=True,
    )
    async with srv:
        await srv.serve_forever()


if __name__ == "__main__":
    asyncio.run(_serve())
