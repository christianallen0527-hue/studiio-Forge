"""Optional Camera Forge drop-folder detection."""

from __future__ import annotations

from pathlib import Path

from ..common import finding


def discover_camera_forge() -> dict:
    candidates = [
        Path.home() / "Library" / "Application Support" / "Camera Forge",
        Path.home() / "Desktop" / "BRAW from Camera Forge",
        Path.home() / "Movies" / "AUTOEDITING FORGE Staging",
    ]
    found = [p for p in candidates if p.exists()]
    return {
        "available": bool(found),
        "optional": True,
        "paths": [str(p) for p in found],
        "devices": [finding("drop_folder", p.name, path=str(p), protocol="folder")
                    for p in found],
    }
