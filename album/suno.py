"""Suno Studio watch folder. No unofficial API wrappers."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

EXPORT_EXT = {".wav", ".mp3", ".flac", ".m4a", ".aiff"}


def watch_dir(root: Path) -> Path:
    path = Path(root) / "suno-exports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def scan_suno_exports(root: Path) -> list[dict]:
    found = []
    for path in sorted(watch_dir(root).iterdir()):
        if path.suffix.lower() in EXPORT_EXT:
            found.append({"path": str(path), "name": path.name, "source": "suno-watch-folder"})
    return found


def import_suno_export(root: Path, src: Path, song_dir: Path) -> dict:
    src = Path(src)
    dest = Path(song_dir) / "takes" / src.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    record = {"source": str(src), "imported": str(dest), "adapter": "watch-folder"}
    (Path(song_dir) / "suno_import.json").write_text(json.dumps(record, indent=2))
    return record


def official_mcp_status(config: dict | None = None) -> dict:
    """Optional official Suno MCP adapter. Inactive unless the owner connects it."""
    config = config or {}
    enabled = bool(config.get("suno_mcp_enabled"))
    endpoint = config.get("suno_mcp_url")
    return {
        "available": bool(enabled and endpoint),
        "enabled": enabled,
        "endpoint": endpoint if enabled else None,
        "note": (
            "Official Suno MCP is used only when connected in config. "
            "Unofficial API wrappers are not included."
        ),
    }
