"""Mix/master helpers, streaming loudness, and Logic stem handoff."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

TARGETS = {
    "spotify": -14.0,
    "apple_music": -16.0,
    "youtube": -14.0,
    "tidal": -14.0,
    "amazon": -14.0,
}


def measure_lufs(path: Path) -> float | None:
    proc = subprocess.run(
        ["ffmpeg", "-i", str(path), "-af", "ebur128=framelog=verbose", "-f", "null", "-"],
        capture_output=True, text=True)
    text = (proc.stderr or "") + (proc.stdout or "")
    last = None
    for line in text.splitlines():
        if "I:" in line and "LUFS" in line:
            try:
                last = float(line.split("I:")[1].split("LUFS")[0].strip())
            except (IndexError, ValueError):
                continue
    return last


def master_track(src: Path, dest: Path, target: str = "spotify") -> dict:
    src, dest = Path(src), Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    target_lufs = TARGETS.get(target, -14.0)
    engine = "ffmpeg"
    try:
        from pedalboard.io import AudioFile
        from pedalboard import Pedalboard, Compressor, Gain, Limiter
        import numpy as np
        board = Pedalboard([
            Compressor(threshold_db=-18, ratio=2.5),
            Gain(gain_db=0),
            Limiter(threshold_db=-1.0),
        ])
        with AudioFile(str(src)) as reader:
            audio = reader.read(reader.frames)
            sr = reader.samplerate
        effected = board(audio, sr)
        with AudioFile(str(dest), "w", sr, effected.shape[0]) as writer:
            writer.write(effected)
        engine = "pedalboard"
        del np
    except Exception:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(src),
             "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
             str(dest)],
            check=False, capture_output=True)
    matched = _maybe_matchering(src, dest)
    lufs = measure_lufs(dest) if dest.exists() else None
    return {
        "ok": dest.exists(),
        "path": str(dest),
        "engine": "matchering" if matched else engine,
        "target": target,
        "target_lufs": target_lufs,
        "measured_lufs": lufs,
    }


def album_loudness_report(paths: list[Path], target: str = "spotify") -> dict:
    target_lufs = TARGETS.get(target, -14.0)
    tracks = []
    values = []
    for path in paths:
        lufs = measure_lufs(path)
        tracks.append({"path": str(path), "lufs": lufs})
        if lufs is not None:
            values.append(lufs)
    spread = (max(values) - min(values)) if len(values) >= 2 else 0.0
    return {
        "target": target,
        "target_lufs": target_lufs,
        "tracks": tracks,
        "spread_lu": round(spread, 2),
        "consistent": spread <= 1.0,
    }


def logic_handoff(song_dir: Path, stems: list[Path], bounce: Path | None = None) -> dict:
    dest = Path(song_dir) / "exports" / "logic"
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    for stem in stems:
        stem = Path(stem)
        if stem.is_file():
            out = dest / stem.name
            shutil.copy2(stem, out)
            copied.append(str(out))
    if bounce and Path(bounce).is_file():
        out = dest / Path(bounce).name
        shutil.copy2(bounce, out)
        copied.append(str(out))
    note = dest / "logic_handoff.json"
    payload = {
        "app": "Logic Pro",
        "files": copied,
        "note": "Import these stems and bounces into Logic Pro. No project file is rewritten.",
    }
    note.write_text(json.dumps(payload, indent=2))
    return payload


def _maybe_matchering(reference: Path, target: Path) -> bool:
    try:
        import matchering as mg
    except ImportError:
        return False
    try:
        tmp = target.with_suffix(".matched.wav")
        mg.process(target=str(target), reference=str(reference), results=[mg.pcm16(str(tmp))])
        if tmp.exists():
            tmp.replace(target)
            return True
    except Exception:
        return False
    return False
