"""Optional NDI runtime detection. Does not load or change NDI sources."""

from __future__ import annotations

from pathlib import Path

from .common import finding, system, which


def discover_ndi() -> dict:
    osname = system()
    candidates = []
    if osname == "darwin":
        candidates = [
            Path("/Library/NDI SDK for Apple"),
            Path("/usr/local/lib/libndi.dylib"),
            Path("/Applications/NDI Video Monitor.app"),
        ]
    elif osname == "linux":
        candidates = [
            Path("/usr/lib/libndi.so"),
            Path("/usr/local/lib/libndi.so"),
        ]
    elif osname == "windows":
        candidates = [
            Path(r"C:\Program Files\NDI\NDI 6 Runtime"),
            Path(r"C:\Program Files\NDI\NDI 5 Runtime"),
        ]
    present = [str(p) for p in candidates if p.exists()]
    tool = which("ndi-directory-service") or which("ndi-record")
    available = bool(present or tool)
    return {
        "available": available,
        "optional": True,
        "paths": present,
        "tool": tool,
        "note": None if available else "NDI runtime not found (optional).",
        "devices": [
            finding("network_device", Path(p).name, protocol="ndi", path=p)
            for p in present
        ],
    }
