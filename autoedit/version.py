"""Read the repo VERSION file (MAJOR.MINOR)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_PATH = ROOT / "VERSION"


def read_version(path: Path | None = None) -> str:
    target = Path(path) if path else VERSION_PATH
    text = target.read_text().strip()
    parts = text.split(".")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        raise ValueError(f"VERSION must be MAJOR.MINOR, got {text!r}")
    major, minor = int(parts[0]), int(parts[1])
    if major < 1 or minor < 1:
        raise ValueError(f"VERSION minor counts from 1, got {text!r}")
    return f"{major}.{minor}"


def version_tuple(text: str) -> tuple[int, int]:
    major, minor = text.split(".")
    return int(major), int(minor)
