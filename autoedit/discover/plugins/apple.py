"""Detect Apple Creator Studio apps. Read-only."""

from __future__ import annotations

from pathlib import Path

from ..common import finding, system

APPLE_APPS = {
    "final_cut_pro": [
        Path("/Applications/Final Cut Pro.app"),
        Path("/Applications/Final Cut Pro Creator Studio.app"),
    ],
    "logic_pro": [
        Path("/Applications/Logic Pro.app"),
        Path("/Applications/Logic Pro X.app"),
    ],
    "motion": [Path("/Applications/Motion.app")],
    "compressor": [Path("/Applications/Compressor.app")],
    "pixelmator_pro": [Path("/Applications/Pixelmator Pro.app")],
    "mainstage": [Path("/Applications/MainStage.app")],
}


def discover_apple() -> dict:
    apps = {}
    devices = []
    if system() != "darwin":
        return {
            "available": False,
            "optional": True,
            "apps": {},
            "note": "Apple Creator Studio apps are macOS-only.",
        }
    for key, paths in APPLE_APPS.items():
        found = next((p for p in paths if p.exists()), None)
        apps[key] = {
            "installed": bool(found),
            "path": str(found) if found else None,
        }
        if found:
            devices.append(finding("editor_app", found.stem, protocol="apple",
                                   path=str(found), app=key))
    return {
        "available": any(v["installed"] for v in apps.values()),
        "optional": True,
        "apps": apps,
        "devices": devices,
        "primary_nle": "final_cut_pro" if apps.get("final_cut_pro", {}).get("installed") else None,
    }
