"""OS audio-input discovery. Read-only."""

from __future__ import annotations

from .common import finding, run_cmd, system


def discover_audio() -> list[dict]:
    osname = system()
    if osname == "darwin":
        return _darwin()
    if osname == "linux":
        return _linux()
    if osname == "windows":
        return _windows()
    return []


def _darwin() -> list[dict]:
    result = run_cmd(["system_profiler", "SPAudioDataType", "-json"], timeout=8)
    inputs = []
    if not result or result.returncode != 0:
        return inputs
    import json
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return inputs
    for group in payload.get("SPAudioDataType") or []:
        for item in group.get("_items") or [group]:
            name = item.get("_name")
            if not name:
                continue
            inputs.append(finding(
                "audio_input",
                name,
                protocol="os_audio",
                manufacturer=item.get("coreaudio_device_manufacturer"),
                input_channels=item.get("coreaudio_device_input"),
            ))
    return inputs


def _linux() -> list[dict]:
    inputs = []
    result = run_cmd(["pactl", "list", "short", "sources"], timeout=4)
    if result and result.returncode == 0:
        for line in result.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                inputs.append(finding(
                    "audio_input", parts[1], protocol="os_audio", device=parts[1]))
        return inputs
    result = run_cmd(["arecord", "-l"], timeout=4)
    if result and result.stdout:
        for line in result.stdout.splitlines():
            if line.startswith("card "):
                inputs.append(finding("audio_input", line.strip(), protocol="os_audio"))
    return inputs


def _windows() -> list[dict]:
    result = run_cmd(
        ["powershell", "-NoProfile", "-Command",
         "Get-PnpDevice -Class AudioEndpoint,MEDIA -Status OK | "
         "Select-Object -ExpandProperty FriendlyName"],
        timeout=8,
    )
    inputs = []
    if not result or result.returncode != 0:
        return inputs
    for line in result.stdout.splitlines():
        name = line.strip()
        if name:
            inputs.append(finding("audio_input", name, protocol="os_audio"))
    return inputs
