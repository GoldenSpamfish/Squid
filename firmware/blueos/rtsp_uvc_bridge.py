#!/usr/bin/env python3
"""Emulated Subsea Low-Light USB UVC -> Real H.264 RTSP Server inside BlueOS.

Runs inside `squid-blueos` (`bluerobotics/blueos-core:1.4.7`) using the container's
built-in `libgstrtspserver-1.0.so` and `x264enc`.

Reads live MJPEG frames over `eth1`/`lo` (unthrottled dry WTE USB-C bus, 127.0.0.1:8768)
from Squid's 3D Lake Cockpit (`/uvc.mjpg`), encodes real 1080p30 H.264 (8 Mbps zero-latency,
matching the Blue Robotics Low-Light HD USB Camera over Fathom-X 75 Mbps Ethernet bridge),
and serves `rtsp://127.0.0.1:8555/squid_fpv` directly into BlueOS `mavlink-camera-manager`
(which wraps it into real WebRTC + MAVLink Camera Protocol for BlueRobotics Cockpit & QGC).
"""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import sys


def main() -> None:
    uvc_url = os.environ.get("SQUID_UVC_MJPEG_URL", "http://172.31.0.1:8768/uvc.mjpg")
    rtsp_port = os.environ.get("SQUID_RTSP_PORT", "8555")
    bitrate_kbps = os.environ.get("SQUID_H264_BITRATE_KBPS", "8000")
    width = os.environ.get("SQUID_UVC_WIDTH", "1920")
    height = os.environ.get("SQUID_UVC_HEIGHT", "1080")
    fps = os.environ.get("SQUID_UVC_FPS", "30")
    use_testsrc = os.environ.get("SQUID_VIDEO_TESTSRC", "0") == "1"

    glib = ctypes.CDLL(ctypes.util.find_library("glib-2.0") or "libglib-2.0.so.0")
    gst = ctypes.CDLL("/usr/local/lib/x86_64-linux-gnu/libgstreamer-1.0.so.0")
    rtsp = ctypes.CDLL("/usr/local/lib/x86_64-linux-gnu/libgstrtspserver-1.0.so.0")

    gst.gst_init.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gst.gst_init(None, None)

    rtsp.gst_rtsp_server_new.restype = ctypes.c_void_p
    rtsp.gst_rtsp_server_set_service.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    rtsp.gst_rtsp_server_get_mount_points.argtypes = [ctypes.c_void_p]
    rtsp.gst_rtsp_server_get_mount_points.restype = ctypes.c_void_p
    rtsp.gst_rtsp_media_factory_new.restype = ctypes.c_void_p
    rtsp.gst_rtsp_media_factory_set_launch.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    rtsp.gst_rtsp_media_factory_set_shared.argtypes = [ctypes.c_void_p, ctypes.c_int]
    rtsp.gst_rtsp_mount_points_add_factory.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p]
    rtsp.gst_rtsp_server_attach.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    rtsp.gst_rtsp_server_attach.restype = ctypes.c_uint

    glib.g_main_loop_new.argtypes = [ctypes.c_void_p, ctypes.c_int]
    glib.g_main_loop_new.restype = ctypes.c_void_p
    glib.g_main_loop_run.argtypes = [ctypes.c_void_p]

    if use_testsrc:
        launch = (
            "( videotestsrc is-live=true pattern=ball ! "
            f"video/x-raw,width={width},height={height},framerate={fps}/1 ! "
            f"x264enc tune=zerolatency speed-preset=superfast bitrate={bitrate_kbps} key-int-max=60 threads=1 option-string=aq-mode=2:aq-strength=1.1 ! "
            "video/x-h264,profile=constrained-baseline ! "
            "rtph264pay name=pay0 pt=96 config-interval=1 mtu=1200 )"
        )
    else:
        launch = (
            f"( souphttpsrc location={uvc_url} is-live=true do-timestamp=true retries=0 ! "
            "multipartdemux ! image/jpeg ! jpegdec ! videoconvert ! videoscale ! videorate ! "
            f"video/x-raw,format=I420,width={width},height={height},framerate={fps}/1 ! "
            f"x264enc tune=zerolatency speed-preset=superfast bitrate={bitrate_kbps} key-int-max=60 threads=1 option-string=aq-mode=2:aq-strength=1.1 ! "
            "video/x-h264,profile=constrained-baseline ! "
            "rtph264pay name=pay0 pt=96 config-interval=1 mtu=1200 )"
        )

    server = rtsp.gst_rtsp_server_new()
    rtsp.gst_rtsp_server_set_service(server, rtsp_port.encode("utf-8"))
    mounts = rtsp.gst_rtsp_server_get_mount_points(server)

    factory = rtsp.gst_rtsp_media_factory_new()
    rtsp.gst_rtsp_media_factory_set_launch(factory, launch.encode("utf-8"))
    rtsp.gst_rtsp_media_factory_set_shared(factory, 1)
    rtsp.gst_rtsp_mount_points_add_factory(mounts, b"/squid_fpv", factory)

    rtsp.gst_rtsp_server_attach(server, None)
    print(
        f"[Squid UVC -> H264 RTSP] Serving rtsp://127.0.0.1:{rtsp_port}/squid_fpv "
        f"({width}x{height}@{fps}fps, {bitrate_kbps}kbps veryfast) from {uvc_url}",
        flush=True,
    )

    loop = glib.g_main_loop_new(None, 0)
    glib.g_main_loop_run(loop)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
