"""SSDP / UPnP discovery. Sends a standard M-SEARCH; never changes devices."""

from __future__ import annotations

import socket

from .common import finding

_MSEARCH = "\r\n".join([
    "M-SEARCH * HTTP/1.1",
    "HOST: 239.255.255.250:1900",
    'MAN: "ssdp:discover"',
    "MX: 1",
    "ST: ssdp:all",
    "",
    "",
]).encode("utf-8")


def discover_ssdp(timeout: float = 1.5) -> list[dict]:
    found: dict[str, dict] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.settimeout(timeout)
        sock.sendto(_MSEARCH, ("239.255.255.250", 1900))
        while True:
            try:
                data, addr = sock.recvfrom(2048)
            except socket.timeout:
                break
            text = data.decode("utf-8", "replace")
            headers = {}
            for line in text.splitlines()[1:]:
                if ":" in line:
                    key, val = line.split(":", 1)
                    headers[key.strip().lower()] = val.strip()
            key = headers.get("usn") or f"{addr[0]}:{headers.get('st', '')}"
            found[key] = finding(
                "network_device",
                headers.get("server") or headers.get("st") or addr[0],
                protocol="ssdp",
                discovery="ssdp",
                address=addr[0],
                location=headers.get("location"),
                st=headers.get("st"),
                usn=headers.get("usn"),
            )
    except OSError:
        return []
    finally:
        sock.close()
    return list(found.values())
