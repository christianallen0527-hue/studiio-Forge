"""Stem separation via Demucs, preferring MLX on Apple Silicon when present."""

from __future__ import annotations

import platform
import shutil
import subprocess
from pathlib import Path


def mlx_available() -> bool:
    if platform.system() != "Darwin" or platform.machine() not in {"arm64", "aarch64"}:
        return False
    try:
        import mlx  # noqa: F401
        return True
    except ImportError:
        return False


def separate_stems(src: Path, out_dir: Path) -> dict:
    src = Path(src)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    demucs = shutil.which("demucs")
    if not demucs:
        return {
            "ok": False,
            "stems": [],
            "note": "Install demucs to separate stems. On Apple Silicon, MLX is used when available.",
            "mlx": mlx_available(),
        }
    cmd = [demucs, "-o", str(out_dir), str(src)]
    if mlx_available():
        cmd = [demucs, "-d", "mps", "-o", str(out_dir), str(src)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    stems = [str(p) for p in out_dir.rglob("*.wav")]
    return {
        "ok": proc.returncode == 0 and bool(stems),
        "stems": stems,
        "mlx": mlx_available(),
        "log": (proc.stdout or "")[-2000:],
        "error": (proc.stderr or "")[-1000:] if proc.returncode else None,
    }
