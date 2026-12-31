"""Optional brand / app adapters. None of these are required by the core."""

from __future__ import annotations

from .apple import discover_apple
from .blackmagic import discover_blackmagic
from .camera_forge import discover_camera_forge
from .ollama import discover_ollama
from .zowiebox import discover_zowiebox

PLUGINS = {
    "apple": discover_apple,
    "blackmagic": discover_blackmagic,
    "camera_forge": discover_camera_forge,
    "ollama": discover_ollama,
    "zowiebox": discover_zowiebox,
}


def discover_plugins() -> dict:
    out = {}
    for name, fn in PLUGINS.items():
        try:
            out[name] = fn()
        except Exception as exc:  # noqa: BLE001
            out[name] = {"available": False, "optional": True, "error": str(exc)}
    return out
