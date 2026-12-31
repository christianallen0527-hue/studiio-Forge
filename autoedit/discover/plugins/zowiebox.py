"""Optional ZowieBox tagging from already-discovered network devices.

Does not hard-code an IP or login. The installer fills those from discovery.
"""

from __future__ import annotations


def tag_zowiebox(devices: list[dict]) -> list[dict]:
    tagged = []
    for dev in devices:
        blob = " ".join(str(dev.get(k) or "") for k in
                        ("name", "server", "st", "scopes", "manufacturer")).lower()
        if "zowie" in blob:
            item = dict(dev)
            item["plugin"] = "zowiebox"
            item["role"] = "monitor"
            tagged.append(item)
    return tagged


def discover_zowiebox() -> dict:
    return {
        "available": False,
        "optional": True,
        "note": "ZowieBox is tagged from ONVIF/mDNS/SSDP results when present.",
        "devices": [],
    }
