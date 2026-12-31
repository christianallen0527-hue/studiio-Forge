"""Pluggable NLE adapters. The shipped adapter is Apple Final Cut Pro."""

from __future__ import annotations

from .apple import AppleAdapter
from .base import NleAdapter

_ADAPTERS = {
    "apple": AppleAdapter,
    "fcp": AppleAdapter,
    "finalcut": AppleAdapter,
}


def get_adapter(name: str | None) -> NleAdapter | None:
    if not name:
        return None
    cls = _ADAPTERS.get(str(name).strip().lower())
    return cls() if cls else None


def supported_backends() -> tuple[str, ...]:
    return ("ffmpeg", "apple")
