#!/usr/bin/env python3
"""Minimal dry-WTE USB camera relay running on WSL2 host (172.31.0.1:8768 -> Windows 8766).

Keeps Squid's emulated internal USB UVC MJPEG feed strictly on the unthrottled dry WTE
network (`squid-wte-usb`, eth1) so cutting or degrading the wet Fathom-X tether (`eth0`)
NEVER cuts the internal Pi 5 <-> UVC camera USB cable.
"""

from __future__ import annotations

import os
import socket
import sys
import threading


def _pipe(src: socket.socket, dst: socket.socket) -> None:
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def _handle(client: socket.socket, target_host: str, target_port: int) -> None:
    upstream = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        upstream.settimeout(5.0)
        upstream.connect((target_host, target_port))
        upstream.settimeout(None)
        t1 = threading.Thread(target=_pipe, args=(client, upstream), daemon=True)
        t2 = threading.Thread(target=_pipe, args=(upstream, client), daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()
    except OSError:
        pass
    finally:
        try:
            client.close()
        except OSError:
            pass
        try:
            upstream.close()
        except OSError:
            pass


def main() -> None:
    bind_ip = os.environ.get("WTE_RELAY_BIND", "172.31.0.1")
    bind_port = int(os.environ.get("WTE_RELAY_PORT", "8768"))
    target_host = os.environ.get("WTE_RELAY_TARGET_HOST", "127.0.0.1")
    target_port = int(os.environ.get("WTE_RELAY_TARGET_PORT", "8766"))

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((bind_ip, bind_port))
    srv.listen(16)
    print(f"[WTE UVC Relay] {bind_ip}:{bind_port} -> {target_host}:{target_port}", flush=True)

    while True:
        try:
            cli, _ = srv.accept()
            threading.Thread(target=_handle, args=(cli, target_host, target_port), daemon=True).start()
        except KeyboardInterrupt:
            break
        except OSError:
            break


if __name__ == "__main__":
    main()
