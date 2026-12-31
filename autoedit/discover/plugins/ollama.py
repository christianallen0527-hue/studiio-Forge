"""Optional local vision runtime."""

from __future__ import annotations

from ..common import which


def discover_ollama() -> dict:
    path = which("ollama")
    return {
        "available": bool(path),
        "optional": True,
        "path": path,
        "note": None if path else "Install Ollama if you want semantic footage review.",
    }
