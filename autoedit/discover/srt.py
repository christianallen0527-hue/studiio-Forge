"""SRT is a transport, not a LAN discovery protocol.

The installer records that SRT URLs can be added later. It does not scan
ports or attempt connections.
"""

from __future__ import annotations


def discover_srt() -> dict:
    return {
        "available": True,
        "optional": True,
        "discovery": "manual",
        "note": "Add SRT sources as srt:// URLs in machine config when needed.",
        "devices": [],
    }
