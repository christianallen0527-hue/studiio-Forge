"""Generic audio and MIDI device detection, plus optional Clavinova routing."""

from __future__ import annotations

from autoedit.discover.audio import discover_audio


def list_audio_devices() -> list[dict]:
    return discover_audio()


def list_midi_devices() -> dict:
    try:
        import mido
    except ImportError:
        return {
            "available": False,
            "inputs": [],
            "outputs": [],
            "note": "Install mido and python-rtmidi for MIDI routing.",
        }
    try:
        inputs = list(mido.get_input_names())
        outputs = list(mido.get_output_names())
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "inputs": [], "outputs": [], "note": str(exc)}
    return {"available": True, "inputs": inputs, "outputs": outputs}


def find_named_device(devices: list[str], *needles: str) -> str | None:
    lowered = [(d, d.lower()) for d in devices]
    for needle in needles:
        for original, low in lowered:
            if needle.lower() in low:
                return original
    return None


def route_midi(source: str | None = None, dest: str | None = None) -> dict:
    """Open a MIDI route when ports exist. Does not change device settings."""
    ports = list_midi_devices()
    if not ports.get("available"):
        return {"ok": False, **ports}
    source = source or find_named_device(ports["inputs"], "clavinova", "cvp", "yamaha", "midi")
    dest = dest or find_named_device(ports["outputs"], "clavinova", "cvp", "yamaha", "midi")
    return {
        "ok": bool(source or dest),
        "source": source,
        "dest": dest,
        "inputs": ports["inputs"],
        "outputs": ports["outputs"],
        "note": "Route is detected only. Open the ports from Logic or a MIDI monitor to play.",
    }


def detect_studio_devices() -> dict:
    audio = list_audio_devices()
    midi = list_midi_devices()
    names = [d.get("name", "") for d in audio]
    return {
        "audio": audio,
        "midi": midi,
        "interface": _first_match(names, "spark", "usb", "interface"),
        "keyboard_audio": _first_match(names, "clavinova", "cvp", "yamaha"),
        "midi_route": route_midi(),
    }


def _first_match(names: list[str], *needles: str) -> str | None:
    return find_named_device(names, *needles)
