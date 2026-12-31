"""Voice-memo inbox with optional faster-whisper transcripts."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

AUDIO_EXT = {".wav", ".m4a", ".mp3", ".aac", ".aiff", ".flac", ".ogg", ".webm"}


def inbox_dir(root: Path) -> Path:
    path = Path(root) / "idea-inbox"
    path.mkdir(parents=True, exist_ok=True)
    return path


def capture_memo(root: Path, src: Path, title: str | None = None) -> dict:
    src = Path(src)
    dest_dir = inbox_dir(root)
    dest = dest_dir / src.name
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    record = {
        "title": title or src.stem,
        "audio": str(dest),
        "transcript": transcribe_memo(dest),
    }
    (dest_dir / f"{dest.stem}.json").write_text(json.dumps(record, indent=2))
    return record


def transcribe_memo(path: Path) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {
            "ok": False,
            "text": "",
            "note": "Install faster-whisper to transcribe voice memos.",
        }
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(path))
    text = " ".join(seg.text.strip() for seg in segments).strip()
    return {"ok": True, "text": text, "language": getattr(info, "language", None)}


def scan_inbox(root: Path) -> list[dict]:
    found = []
    folder = inbox_dir(root)
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in AUDIO_EXT:
            continue
        meta = folder / f"{path.stem}.json"
        if meta.is_file():
            found.append(json.loads(meta.read_text()))
        else:
            found.append(capture_memo(root, path))
    return found
