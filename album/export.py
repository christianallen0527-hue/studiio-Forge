"""Clean Export: show tags, strip AI branding, write owner tags. No watermark removal."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .meta import AI_BRAND_MARKERS, FORBIDDEN_TAG_KEYS, default_release_tags

AUDIO_EXT = {".wav", ".flac", ".mp3", ".m4a", ".aiff", ".aif"}


def read_tags(path: Path) -> dict:
    path = Path(path)
    tags = _ffprobe_tags(path)
    tags.update(_mutagen_tags(path))
    return tags


def clean_export(src: Path, dest_dir: Path, *, title: str, album: str,
                 track: int | None = None, artwork: Path | None = None) -> dict:
    src = Path(src)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    before = read_tags(src)
    removed = _removed_tags(before)
    written = default_release_tags(title=title, album=album, track=track)
    outputs = {}
    for fmt in ("wav", "flac", "mp3"):
        dest = dest_dir / f"{_safe_name(title)}.{fmt}"
        _transcode(src, dest, fmt)
        _write_tags(dest, written, artwork)
        outputs[fmt] = str(dest)
    log = {
        "source": str(src),
        "tags_before": before,
        "removed": removed,
        "written": written,
        "artwork": str(artwork) if artwork else None,
        "outputs": outputs,
        "watermark_removal": False,
        "note": "In-audio watermarks are left untouched.",
    }
    (dest_dir / "clean_export_log.json").write_text(json.dumps(log, indent=2))
    return log


def _removed_tags(tags: dict) -> list[dict]:
    removed = []
    for key, value in tags.items():
        low_key = str(key).lower()
        low_val = str(value).lower()
        if low_key in FORBIDDEN_TAG_KEYS or any(m in low_val or m in low_key for m in AI_BRAND_MARKERS):
            removed.append({"key": key, "value": value, "reason": "ai-brand-or-contact"})
        elif low_key in {"comment", "encoded_by", "encoder", "software", "description"}:
            if any(m in low_val for m in AI_BRAND_MARKERS):
                removed.append({"key": key, "value": value, "reason": "ai-brand"})
    return removed


def _ffprobe_tags(path: Path) -> dict:
    proc = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(path)],
        capture_output=True, text=True)
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {}
    return dict((data.get("format") or {}).get("tags") or {})


def _mutagen_tags(path: Path) -> dict:
    try:
        import mutagen
    except ImportError:
        return {}
    try:
        audio = mutagen.File(str(path), easy=True)
    except Exception:
        return {}
    if not audio:
        return {}
    out = {}
    for key, val in dict(audio).items():
        out[key] = val[0] if isinstance(val, list) and val else val
    return out


def _transcode(src: Path, dest: Path, fmt: str) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-map_metadata", "-1"]
    if fmt == "wav":
        cmd += ["-c:a", "pcm_s24le"]
    elif fmt == "flac":
        cmd += ["-c:a", "flac"]
    else:
        cmd += ["-c:a", "libmp3lame", "-q:a", "2"]
    cmd.append(str(dest))
    subprocess.run(cmd, check=False, capture_output=True)


def _write_tags(path: Path, tags: dict, artwork: Path | None) -> None:
    try:
        import mutagen
        from mutagen.easyid3 import EasyID3
        from mutagen.flac import FLAC, Picture
        from mutagen.id3 import APIC, ID3
        from mutagen.wave import WAVE
    except ImportError:
        _ffmpeg_tags(path, tags)
        return
    suffix = path.suffix.lower()
    try:
        if suffix == ".mp3":
            try:
                audio = EasyID3(str(path))
            except Exception:
                audio = mutagen.File(str(path), easy=True)
                if audio is None:
                    audio = EasyID3()
                    audio.save(str(path))
                    audio = EasyID3(str(path))
            for key in ("title", "artist", "album", "date", "tracknumber"):
                if tags.get(key) or tags.get("track" if key == "tracknumber" else key):
                    audio[key] = tags.get(key) or tags.get("year" if key == "date" else key) or ""
            audio["copyright"] = tags["copyright"]
            audio["organization"] = tags["publisher"]
            audio.save(str(path))
            if artwork and Path(artwork).is_file():
                id3 = ID3(str(path))
                id3.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="Cover",
                             data=Path(artwork).read_bytes()))
                id3.save(str(path))
        elif suffix == ".flac":
            audio = FLAC(str(path))
            for key, val in tags.items():
                if val:
                    audio[key] = str(val)
            if artwork and Path(artwork).is_file():
                pic = Picture()
                pic.data = Path(artwork).read_bytes()
                pic.type = 3
                pic.mime = "image/jpeg"
                audio.add_picture(pic)
            audio.save()
        elif suffix == ".wav":
            audio = WAVE(str(path))
            if audio.tags is None:
                audio.add_tags()
            audio.tags["TIT2"] = tags.get("title", "")
            audio.tags["TPE1"] = tags.get("artist", "")
            audio.tags["TALB"] = tags.get("album", "")
            audio.tags["TCOP"] = tags.get("copyright", "")
            audio.tags["TPUB"] = tags.get("publisher", "")
            audio.save()
        else:
            _ffmpeg_tags(path, tags)
    except Exception:
        _ffmpeg_tags(path, tags)


def _ffmpeg_tags(path: Path, tags: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tagged" + path.suffix)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path), "-map_metadata", "-1", "-c", "copy"]
    for key, val in tags.items():
        if val:
            cmd += ["-metadata", f"{key}={val}"]
    cmd.append(str(tmp))
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode == 0 and tmp.exists():
        tmp.replace(path)
    elif tmp.exists():
        tmp.unlink()


def _safe_name(title: str) -> str:
    return "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in title).strip() or "track"
