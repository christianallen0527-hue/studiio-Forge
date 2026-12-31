"""mDNS / Bonjour browse. Read-only; does not publish or change services."""

from __future__ import annotations

from .common import finding, run_cmd, system

_SERVICES = (
    ("_rtsp._tcp", "rtsp"),
    ("_onvif._tcp", "onvif"),
    ("_ndi._tcp", "ndi"),
    ("_http._tcp", "http"),
)


def discover_mdns(timeout: float = 2.0) -> list[dict]:
    osname = system()
    found: list[dict] = []
    if osname == "darwin":
        for service, protocol in _SERVICES:
            found.extend(_dns_sd(service, protocol, timeout))
    elif osname == "linux":
        for service, protocol in _SERVICES:
            found.extend(_avahi(service, protocol, timeout))
    return found


def _dns_sd(service: str, protocol: str, timeout: float) -> list[dict]:
    # dns-sd browse stays open; timeout ends the read-only snapshot.
    result = run_cmd(["dns-sd", "-B", service, "local."], timeout=timeout)
    items = []
    text = ""
    if result:
        text = (result.stdout or "") + (result.stderr or "")
    for line in text.splitlines():
        if "Add" not in line and protocol not in line.lower():
            continue
        parts = line.split()
        if len(parts) < 7:
            continue
        name = " ".join(parts[6:]).strip()
        if not name or name.lower() in {"instance", "name"}:
            continue
        items.append(finding(
            "network_device", name, protocol=protocol, discovery="mdns",
            service=service))
    return items


def _avahi(service: str, protocol: str, timeout: float) -> list[dict]:
    result = run_cmd(
        ["avahi-browse", "-rpt", service], timeout=timeout)
    items = []
    if not result:
        return items
    for line in (result.stdout or "").splitlines():
        if not line.startswith("="):
            continue
        parts = line.split(";")
        if len(parts) < 4:
            continue
        name = parts[3]
        host = parts[6] if len(parts) > 6 else None
        addr = parts[7] if len(parts) > 7 else None
        items.append(finding(
            "network_device", name, protocol=protocol, discovery="mdns",
            host=host, address=addr, service=service))
    return items
