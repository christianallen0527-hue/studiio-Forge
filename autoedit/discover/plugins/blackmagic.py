"""Optional Blackmagic / BRAW media detection. Does not require Resolve."""

from __future__ import annotations

from pathlib import Path

from ..common import finding, system


def discover_blackmagic() -> dict:
    volumes = []
    roots = []
    if system() == "darwin":
        roots.append(Path("/Volumes"))
    elif system() == "linux":
        roots.extend([Path("/media"), Path("/mnt"), Path("/run/media")])
    braw = []
    for root in roots:
        if not root.is_dir():
            continue
        try:
            children = list(root.iterdir())
        except OSError:
            continue
        for vol in children:
            if not vol.is_dir():
                continue
            volumes.append(str(vol))
            try:
                for path in list(vol.glob("*.braw")) + list(vol.glob("*/*.braw")):
                    braw.append(str(path))
                    if len(braw) >= 20:
                        break
            except OSError:
                continue
            if len(braw) >= 20:
                break
    desktop_video = Path("/Applications/Blackmagic Desktop Video").exists() or Path(
        "/Applications/Blackmagic Desktop Video Setup.app").exists()
    return {
        "available": bool(braw or desktop_video),
        "optional": True,
        "desktop_video": desktop_video,
        "volumes": volumes,
        "braw_samples": braw,
        "devices": [
            finding("media", Path(p).name, protocol="braw", path=p) for p in braw[:10]
        ],
        "note": "BRAW files are listed only. Playback needs a decoder or proxy.",
    }
