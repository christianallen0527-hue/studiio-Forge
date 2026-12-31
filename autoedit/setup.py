"""One-command setup: deps, read-only discovery, config, self-test, report."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from .discover import discover, format_report
from .machine import ROOT, save_machine, save_report, utcnow

INGEST_PATH = ROOT / "ui" / "ingest.json"


def _venv_python() -> Path:
    if os.name == "nt":
        return ROOT / ".venv" / "Scripts" / "python.exe"
    return ROOT / ".venv" / "bin" / "python"


def ensure_venv(install: bool) -> Path:
    py = _venv_python()
    if not py.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(ROOT / ".venv")])
    if install:
        pip = [str(py), "-m", "pip", "install", "-U", "pip"]
        subprocess.check_call(pip)
        subprocess.check_call(
            [str(py), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])
    return py


def ensure_ffmpeg() -> dict:
    from shutil import which
    if which("ffmpeg") and which("ffprobe"):
        return {"available": True, "installed_now": False}
    if sys.platform == "darwin" and which("brew"):
        subprocess.call(["brew", "install", "ffmpeg"])
    return {"available": bool(which("ffmpeg")), "installed_now": True}


def write_ingest(machine: dict) -> None:
    storage = machine.get("storage") or {}
    payload = {
        "sources": [],
        "watch_raw_volumes": False,
        "watch_dirs": storage.get("watch_dirs") or [],
        "staging_dirs": [storage.get("staging")] if storage.get("staging") else [],
        "inbox": storage.get("inbox"),
        "jobs": storage.get("jobs"),
        "auto_backend": (machine.get("nle") or {}).get("adapter") or "ffmpeg",
    }
    INGEST_PATH.write_text(__import__("json").dumps(payload, indent=2) + "\n")


def run_selftest(py: Path) -> dict:
    proc = subprocess.run(
        [str(py), str(ROOT / "selftest.py")],
        cwd=str(ROOT), capture_output=True, text=True,
        env={**os.environ, "AUTOEDIT_VISION": "0"},
    )
    return {
        "ok": proc.returncode == 0,
        "output": (proc.stdout or "") + (proc.stderr or ""),
        "returncode": proc.returncode,
    }


def run_setup(*, install: bool = True, detect_only: bool = False) -> dict:
    py = Path(sys.executable)
    if not detect_only:
        py = ensure_venv(install=install)
        ffmpeg = ensure_ffmpeg()
    else:
        ffmpeg = {"available": True}
    machine = discover()
    save_machine(machine)
    write_ingest(machine)
    selftest = None if detect_only else run_selftest(py if py.exists() else Path(sys.executable))
    report = {
        "generated_at": utcnow(),
        "machine": machine,
        "ffmpeg": ffmpeg,
        "selftest": selftest,
        "text": format_report(machine, selftest),
    }
    save_report(report)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Studio Forge machine setup")
    parser.add_argument("--detect-only", action="store_true",
                        help="Re-scan devices and rewrite config; skip installs")
    parser.add_argument("--no-install", action="store_true",
                        help="Do not pip-install; still detect and test")
    args = parser.parse_args(argv)
    report = run_setup(install=not args.no_install, detect_only=args.detect_only)
    print(report["text"], end="")
    selftest = report.get("selftest") or {}
    if selftest and not selftest.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
