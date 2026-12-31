"""Machine-local setup written by the installer / discovery pass.

Core code reads storage, editor, and watch paths from this file so the
pipeline is not tied to one NAS name, camera brand, or NLE install layout.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETUP_DIR = ROOT / "data" / "setup"
MACHINE_PATH = SETUP_DIR / "machine.json"
REPORT_PATH = SETUP_DIR / "last_report.json"

PORTABLE_ROOT = Path.home() / "Movies" / "Studio Forge"


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def expand_path(value: str | Path) -> Path:
    return Path(str(value)).expanduser()


def default_storage() -> dict:
    return {
        "inbox": str(PORTABLE_ROOT / "Inbox"),
        "jobs": str(PORTABLE_ROOT / "Jobs"),
        "staging": str(PORTABLE_ROOT / "Staging"),
        "watch_dirs": [],
        "permanent_volume": None,
        "require_permanent_volume": False,
    }


def default_machine() -> dict:
    return {
        "generated_at": None,
        "platform": None,
        "storage": default_storage(),
        "network": {"hostname": None, "ipv4": []},
        "cameras": [],
        "audio_inputs": [],
        "network_devices": [],
        "editors": [],
        "tools": {},
        "plugins": {},
        "nle": {},
    }


def load_machine(path: Path | None = None) -> dict:
    path = Path(path) if path else MACHINE_PATH
    data = default_machine()
    if path.is_file():
        try:
            raw = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            raw = {}
        if isinstance(raw, dict):
            data.update(raw)
            storage = default_storage()
            storage.update(raw.get("storage") or {})
            data["storage"] = storage
    return data


def save_machine(data: dict, path: Path | None = None) -> Path:
    path = Path(path) if path else MACHINE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)
    return path


def save_report(report: dict, path: Path | None = None) -> Path:
    path = Path(path) if path else REPORT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2))
    tmp.replace(path)
    return path


def load_report(path: Path | None = None) -> dict:
    path = Path(path) if path else REPORT_PATH
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def storage_paths(machine: dict | None = None) -> dict[str, Path]:
    machine = machine or load_machine()
    storage = machine.get("storage") or default_storage()
    return {
        "inbox": expand_path(storage.get("inbox") or default_storage()["inbox"]),
        "jobs": expand_path(storage.get("jobs") or default_storage()["jobs"]),
        "staging": expand_path(storage.get("staging") or default_storage()["staging"]),
    }


def watch_dirs(machine: dict | None = None) -> list[Path]:
    machine = machine or load_machine()
    dirs = []
    for item in (machine.get("storage") or {}).get("watch_dirs") or []:
        dirs.append(expand_path(item))
    return dirs


def permanent_volume(machine: dict | None = None) -> Path | None:
    machine = machine or load_machine()
    raw = (machine.get("storage") or {}).get("permanent_volume")
    return expand_path(raw) if raw else None


def permanent_storage_available(machine: dict | None = None) -> bool:
    """True when configured permanent storage is usable.

    If no separate volume is configured, local inbox storage is enough.
    """
    import os

    machine = machine or load_machine()
    storage = machine.get("storage") or default_storage()
    volume = storage.get("permanent_volume")
    require = bool(storage.get("require_permanent_volume"))
    if volume:
        path = expand_path(volume)
        try:
            return path.is_dir() and os.access(path, os.W_OK)
        except OSError:
            return False
    if require:
        return False
    inbox = expand_path(storage.get("inbox") or default_storage()["inbox"])
    try:
        inbox.mkdir(parents=True, exist_ok=True)
        return os.access(inbox, os.W_OK)
    except OSError:
        return False
