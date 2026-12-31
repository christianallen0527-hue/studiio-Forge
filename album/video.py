"""Music video mode built on the existing edit engine and Apple FCPXML adapter."""

from __future__ import annotations

import json
from pathlib import Path

from autoedit.config import Angle, Config
from autoedit.nle.apple import build_fcpxml, compressor_handoff
from autoedit.switch import Segment

from .analysis import analyze_audio


def beat_segments(duration: float, bpm: float, cameras: list[str],
                  beats_per_cut: int = 4) -> list[Segment]:
    bpm = max(40.0, float(bpm or 120.0))
    cut = beats_per_cut * 60.0 / bpm
    segs = []
    t = 0.0
    i = 0
    names = cameras or ["performance"]
    while t < duration - 0.05:
        end = min(duration, t + cut)
        segs.append(Segment(t, end, names[i % len(names)]))
        t = end
        i += 1
    return segs


def build_music_video(song_dir: Path, audio: Path, cameras: list[Path],
                      lyrics: str = "", title: str = "Music Video",
                      title_card: bool = True) -> dict:
    song_dir = Path(song_dir)
    out = song_dir / "video"
    out.mkdir(parents=True, exist_ok=True)
    analysis = analyze_audio(audio)
    duration = _duration(audio)
    cam_paths = [Path(c) for c in cameras if Path(c).exists()]
    angles = [
        Angle(name=f"cam{i+1}", video=str(path), mic=str(audio))
        for i, path in enumerate(cam_paths)
    ] or [Angle(name="performance", video=str(audio), mic=str(audio))]
    segs = beat_segments(duration, analysis["tempo_bpm"], [a.name for a in angles])
    cfg = Config(
        angles=angles,
        fps=30, width=1920, height=1080,
        title_text=title if title_card else "",
        title_duration=3.0,
        project_name=title,
        backend="apple",
    )
    xml = build_fcpxml(cfg, segs, {}, str(audio), cues=_lyric_cues(lyrics, duration))
    fcpxml = out / "music_video.fcpxml"
    fcpxml.write_text(xml)
    vertical = out / "vertical_cutdowns.json"
    vertical.write_text(json.dumps({
        "reels": {"width": 1080, "height": 1920, "max_sec": 90},
        "shorts": {"width": 1080, "height": 1920, "max_sec": 60},
        "tiktok": {"width": 1080, "height": 1920, "max_sec": 60},
        "note": "Cutdowns are planned here; render with ffmpeg/VideoToolbox when picture exists.",
    }, indent=2))
    motion = out / "motion_title.json"
    motion.write_text(json.dumps({
        "app": "Motion",
        "template": "Basic Title",
        "title": title,
        "note": "Open this title in Motion if a custom template is preferred.",
    }, indent=2))
    compressor = compressor_handoff(out)
    plan = {
        "fcpxml": str(fcpxml),
        "bpm": analysis["tempo_bpm"],
        "segments": [{"start": s.start, "end": s.end, "angle": s.angle} for s in segs],
        "title_card": title_card,
        "vertical": str(vertical),
        "motion": str(motion),
        "compressor": compressor,
        "delivery": {
            "youtube": "1920x1080 H.264 / VideoToolbox on Mac",
            "social_vertical": "1080x1920",
        },
    }
    (out / "music_video.json").write_text(json.dumps(plan, indent=2))
    return plan


def render_title_card_video(dest: Path, title: str, audio: Path | None = None,
                            duration: float = 8.0) -> dict:
    from autoedit import titles
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    titles.make_title_card(title, "Trustworks Studios", dest, 1920, 1080, 30, duration)
    return {"ok": dest.exists(), "path": str(dest), "audio": str(audio) if audio else None}


def _duration(path: Path) -> float:
    try:
        from autoedit.ffmpeg import probe_duration
        return float(probe_duration(path))
    except Exception:
        return 30.0


class _Cue:
    def __init__(self, start, end, text):
        self.start = start
        self.end = end
        self.text = text


def _lyric_cues(lyrics: str, duration: float) -> list:
    lines = [ln.strip() for ln in (lyrics or "").splitlines() if ln.strip()]
    if not lines:
        return []
    step = max(1.5, duration / len(lines))
    cues = []
    t = 0.0
    for line in lines:
        cues.append(_Cue(t, min(duration, t + step), line))
        t += step
    return cues
