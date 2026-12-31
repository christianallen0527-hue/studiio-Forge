"""Shared helpers for read-only discovery."""

from __future__ import annotations

import platform
import shutil
import socket
import subprocess
from typing import Any


def run_cmd(args: list[str], timeout: float = 3.0) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return None


def which(name: str) -> str | None:
    return shutil.which(name)


def system() -> str:
    return platform.system().lower()


def local_ipv4() -> list[str]:
    found: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in found:
                found.append(ip)
    except OSError:
        pass
    # UDP connect does not send packets; it only asks the OS for a route.
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.3)
        sock.connect(("1.1.1.1", 80))
        ip = sock.getsockname()[0]
        sock.close()
        if ip and not ip.startswith("127.") and ip not in found:
            found.append(ip)
    except OSError:
        pass
    return found


def finding(kind: str, name: str, **extra: Any) -> dict:
    item = {"kind": kind, "name": name, "read_only": True}
    item.update(extra)
    return item
