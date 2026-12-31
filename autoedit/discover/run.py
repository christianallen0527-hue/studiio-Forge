"""Run the full read-only discovery pass and build a machine config."""

from __future__ import annotations

import platform
from pathlib import Path

from ..machine import default_storage, utcnow
from .audio import discover_audio
from .common import which
from .mdns import discover_mdns
from .ndi import discover_ndi
from .network import discover_network
from .onvif import discover_onvif
from .plugins import discover_plugins
from .plugins.zowiebox import tag_zowiebox
from .srt import discover_srt
from .ssdp import discover_ssdp
from .uvc import discover_uvc


def _tool(name: str) -> dict:
    path = which(name)
    return {"available": bool(path), "path": path}


def _pick_storage(plugins: dict) -> dict:
    storage = default_storage()
    watch = []
    camera = plugins.get("camera_forge") or {}
    for path in camera.get("paths") or []:
        watch.append(path)
    # Prefer a large mounted volume when one is already present.
    for candidate in (
        Path("/Volumes/Studio Files"),
        Path("/Volumes/Media"),
        Path("/mnt/media"),
    ):
        if candidate.is_dir():
            storage["permanent_volume"] = str(candidate)
            storage["inbox"] = str(candidate / "Studio Forge Inbox")
            storage["jobs"] = str(candidate / "Studio Forge Jobs")
            storage["require_permanent_volume"] = True
            watch.append(str(candidate / "Studio Forge Inbox"))
            break
    storage["watch_dirs"] = watch
    return storage


def discover() -> dict:
    plugins = discover_plugins()
    network_devices = []
    network_devices.extend(discover_mdns())
    network_devices.extend(discover_ssdp())
    network_devices.extend(discover_onvif())
    ndi = discover_ndi()
    network_devices.extend(ndi.get("devices") or [])
    zowie = tag_zowiebox(network_devices)
    if zowie:
        plugins["zowiebox"] = {
            "available": True,
            "optional": True,
            "devices": zowie,
            "role": "monitor",
        }

    apple = plugins.get("apple") or {}
    machine = {
        "generated_at": utcnow(),
        "platform": platform.system().lower(),
        "storage": _pick_storage(plugins),
        "network": discover_network(),
        "cameras": discover_uvc(),
        "audio_inputs": discover_audio(),
        "network_devices": network_devices,
        "editors": [
            {"id": "apple", "available": bool(apple.get("available")),
             "apps": apple.get("apps") or {}},
            {"id": "ffmpeg", "available": bool(which("ffmpeg"))},
        ],
        "tools": {
            "python": _tool("python3"),
            "ffmpeg": _tool("ffmpeg"),
            "ffprobe": _tool("ffprobe"),
            "ollama": plugins.get("ollama") or {},
        },
        "plugins": plugins,
        "ndi": ndi,
        "srt": discover_srt(),
        "nle": {
            "adapter": "apple" if apple.get("available") else "ffmpeg",
        },
    }
    return machine


def format_report(machine: dict, selftest: dict | None = None) -> str:
    lines = ["Studio Forge setup report", "=" * 28]
    lines.append(f"Platform: {machine.get('platform')}")
    net = machine.get("network") or {}
    lines.append(f"Host: {net.get('hostname')}  IP: {', '.join(net.get('ipv4') or []) or 'none'}")
    storage = machine.get("storage") or {}
    lines.append(f"Inbox: {storage.get('inbox')}")
    lines.append(f"Jobs:  {storage.get('jobs')}")
    lines.append("")
    lines.append(f"Cameras ({len(machine.get('cameras') or [])}):")
    for cam in machine.get("cameras") or []:
        lines.append(f"  - {cam.get('name')} [{cam.get('protocol')}]")
    if not machine.get("cameras"):
        lines.append("  - none found")
    lines.append(f"Audio inputs ({len(machine.get('audio_inputs') or [])}):")
    for src in machine.get("audio_inputs") or []:
        lines.append(f"  - {src.get('name')}")
    if not machine.get("audio_inputs"):
        lines.append("  - none found")
    lines.append(f"Network devices ({len(machine.get('network_devices') or [])}):")
    for dev in machine.get("network_devices") or []:
        lines.append(f"  - {dev.get('name')} [{dev.get('protocol')}] {dev.get('address') or ''}")
    if not machine.get("network_devices"):
        lines.append("  - none found (mDNS/SSDP/ONVIF/NDI)")
    apple = ((machine.get("plugins") or {}).get("apple") or {}).get("apps") or {}
    lines.append("Apple apps:")
    if apple:
        for name, info in apple.items():
            mark = "found" if info.get("installed") else "missing"
            lines.append(f"  - {name}: {mark}")
    else:
        lines.append("  - not checked on this OS")
    tools = machine.get("tools") or {}
    lines.append("Tools:")
    for name in ("ffmpeg", "ffprobe", "python"):
        info = tools.get(name) or {}
        lines.append(f"  - {name}: {'ok' if info.get('available') else 'MISSING'}")
    missing = []
    if not (tools.get("ffmpeg") or {}).get("available"):
        missing.append("Install ffmpeg (macOS: brew install ffmpeg).")
    if machine.get("platform") == "darwin" and not apple.get("final_cut_pro", {}).get("installed"):
        missing.append("Install Final Cut Pro to import the FCPXML timeline.")
    if selftest:
        lines.append("")
        lines.append(f"Self-test: {'passed' if selftest.get('ok') else 'FAILED'}")
        if selftest.get("output"):
            lines.append(selftest["output"].strip().splitlines()[-1])
    if missing:
        lines.append("")
        lines.append("Fix:")
        for item in missing:
            lines.append(f"  - {item}")
    else:
        lines.append("")
        lines.append("Ready.")
    return "\n".join(lines) + "\n"
