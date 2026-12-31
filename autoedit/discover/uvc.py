"""USB / UVC camera discovery. Read-only; never opens a capture session."""

from __future__ import annotations

from pathlib import Path

from .common import finding, run_cmd, system


def discover_uvc() -> list[dict]:
    osname = system()
    if osname == "darwin":
        return _darwin()
    if osname == "linux":
        return _linux()
    if osname == "windows":
        return _windows()
    return []


def _darwin() -> list[dict]:
    result = run_cmd(["system_profiler", "SPCameraDataType", "-json"], timeout=8)
    cameras = []
    if result and result.returncode == 0 and result.stdout.strip():
        import json
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError:
            payload = {}
        for cam in payload.get("SPCameraDataType") or []:
            cameras.append(finding(
                "camera",
                cam.get("_name") or "Camera",
                protocol="uvc",
                transport="usb",
                model=cam.get("spcamera_model-id") or cam.get("_name"),
                unique_id=cam.get("spcamera_unique-id"),
            ))
    return cameras


def _linux() -> list[dict]:
    cameras = []
    root = Path("/sys/class/video4linux")
    if not root.is_dir():
        return cameras
    for node in sorted(root.iterdir()):
        name = node.name
        label = name
        name_file = node / "name"
        try:
            if name_file.is_file():
                label = name_file.read_text().strip() or name
        except OSError:
            pass
        cameras.append(finding(
            "camera",
            label,
            protocol="uvc",
            transport="usb",
            device=f"/dev/{name}",
        ))
    return cameras


def _windows() -> list[dict]:
    result = run_cmd(
        ["powershell", "-NoProfile", "-Command",
         "Get-PnpDevice -Class Camera,Image -Status OK | "
         "Select-Object -ExpandProperty FriendlyName"],
        timeout=8,
    )
    cameras = []
    if not result or result.returncode != 0:
        return cameras
    for line in result.stdout.splitlines():
        name = line.strip()
        if name:
            cameras.append(finding(
                "camera", name, protocol="uvc", transport="usb"))
    return cameras
