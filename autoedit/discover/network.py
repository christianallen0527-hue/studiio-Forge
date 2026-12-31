"""Local network identity. Read-only."""

from __future__ import annotations

import socket

from .common import local_ipv4


def discover_network() -> dict:
    hostname = None
    try:
        hostname = socket.gethostname()
    except OSError:
        pass
    return {
        "hostname": hostname,
        "ipv4": local_ipv4(),
    }
