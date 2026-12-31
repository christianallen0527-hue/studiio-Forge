"""Apple Creator Studio adapter: FCPXML, Logic stems, Compressor notes."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from ..discover.plugins.apple import discover_apple
from ..switch import Segment


def _fcpx_time(seconds: float, fps: int) -> str:
    frames = max(0, int(round(float(seconds) * fps)))
    return f"{frames}/{fps}s"


class AppleAdapter:
    name = "apple"

    def export(self, cfg, segments, offsets, master_audio: str, out_dir: Path,
               log=print, intro_paths=None, outro_paths=None, cues=None,
               chapters=None, **_kwargs) -> dict:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        fcpxml = out_dir / "episode.fcpxml"
        xml = build_fcpxml(
            cfg, segments, offsets, master_audio,
            intro_paths=intro_paths or [],
            outro_paths=outro_paths or [],
            cues=cues or [],
            chapters=chapters or [],
        )
        fcpxml.write_text(xml)
        log(f"  Final Cut Pro timeline → {fcpxml.name}")

        stems = export_logic_stems(cfg, master_audio, out_dir, log=log)
        compressor = compressor_handoff(out_dir, log=log)
        detected = discover_apple()
        return {
            "adapter": self.name,
            "fcpxml": str(fcpxml),
            "logic_stems": stems,
            "compressor": compressor,
            "apple_apps": detected.get("apps") or {},
        }


def build_fcpxml(cfg, segments, offsets, master_audio: str, intro_paths=None,
                 outro_paths=None, cues=None, chapters=None) -> str:
    fps = int(cfg.fps or 30)
    width = int(cfg.width or 1920)
    height = int(cfg.height or 1080)
    assets = []
    asset_ids = {}

    def add_asset(path: str, kind: str) -> str:
        path = str(Path(path).resolve()) if path else path
        if path in asset_ids:
            return asset_ids[path]
        aid = f"r{len(asset_ids) + 2}"
        asset_ids[path] = aid
        src = Path(path).as_uri() if path else ""
        assets.append(
            f'    <asset id="{aid}" name="{escape(Path(path).name)}" '
            f'src="{escape(src)}" start="0s" hasVideo="{"1" if kind == "video" else "0"}" '
            f'hasAudio="1" format="r1"/>'
        )
        return aid

    for angle in cfg.angles:
        add_asset(cfg.resolve(angle.video), "video")
    if master_audio:
        add_asset(master_audio, "audio")
    for extra in list(intro_paths or []) + list(outro_paths or []):
        add_asset(extra, "video")

    spine = []
    cursor = 0.0
    for path in intro_paths or []:
        aid = add_asset(path, "video")
        spine.append(
            f'          <asset-clip name="{escape(Path(path).stem)}" ref="{aid}" '
            f'offset="{_fcpx_time(cursor, fps)}" duration="4/{fps}s" '
            f'start="0s" tcFormat="NDF" role="video"/>'
        )
        cursor += 4.0

    # Multicam resource when more than one camera is present.
    multicam = ""
    if len(cfg.angles) > 1:
        angles_xml = []
        for angle in cfg.angles:
            aid = add_asset(cfg.resolve(angle.video), "video")
            angles_xml.append(
                f'      <mc-angle name="{escape(angle.name)}" angleID="{escape(angle.name)}">'
                f'<asset-clip name="{escape(angle.name)}" ref="{aid}" duration="1/1s"/>'
                f'</mc-angle>'
            )
        multicam = (
            '    <media id="mc1" name="Multicam">\n'
            '      <multicam format="r1" tcStart="0s">\n'
            + "\n".join(angles_xml)
            + "\n      </multicam>\n    </media>"
        )

    for seg in segments or []:
        dur = max(0.04, float(seg.end) - float(seg.start))
        angle = cfg.angle_by_name(seg.angle) if seg.angle else cfg.angles[0]
        aid = add_asset(cfg.resolve(angle.video), "video")
        start = float(seg.start) + float(offsets.get(f"vid:{angle.name}", 0.0) or 0.0)
        role = "video.wide" if cfg.wide and angle.name == cfg.wide else "video.camera"
        spine.append(
            f'          <asset-clip name="{escape(angle.name)}" ref="{aid}" '
            f'offset="{_fcpx_time(cursor, fps)}" duration="{_fcpx_time(dur, fps)}" '
            f'start="{_fcpx_time(max(0.0, start), fps)}" tcFormat="NDF" '
            f'role="{role}">'
            f'<adjust-volume amount="0dB"/>'
            f'</asset-clip>'
        )
        cursor += dur

    for path in outro_paths or []:
        aid = add_asset(path, "video")
        spine.append(
            f'          <asset-clip name="{escape(Path(path).stem)}" ref="{aid}" '
            f'offset="{_fcpx_time(cursor, fps)}" duration="4/{fps}s" '
            f'start="0s" tcFormat="NDF" role="video"/>'
        )
        cursor += 4.0

    markers = []
    if cfg.title_text:
        markers.append(
            f'          <marker start="0s" duration="1/{fps}s" '
            f'value="{escape(cfg.title_text)}"/>'
        )
        markers.append(
            f'          <title name="Title" offset="0s" duration="{_fcpx_time(cfg.title_duration, fps)}" '
            f'role="titles">'
            f'<text><text-style ref="ts1">{escape(cfg.title_text)}</text-style></text>'
            f'</title>'
        )
    for chapter in chapters or []:
        markers.append(
            f'          <chapter-marker start="{_fcpx_time(chapter.get("start", 0), fps)}" '
            f'duration="1/{fps}s" value="{escape(str(chapter.get("title") or "Chapter"))}"/>'
        )
    for cue in cues or []:
        markers.append(
            f'          <caption start="{_fcpx_time(getattr(cue, "start", 0), fps)}" '
            f'duration="{_fcpx_time(max(0.04, getattr(cue, "end", 0) - getattr(cue, "start", 0)), fps)}" '
            f'role="iTT?captionFormat=ITT.en">'
            f'<text>{escape(getattr(cue, "text", "") or "")}</text>'
            f'</caption>'
        )

    audio_id = add_asset(master_audio, "audio") if master_audio else None
    audio_clip = ""
    if audio_id:
        audio_clip = (
            f'          <asset-clip name="Master dialogue" ref="{audio_id}" '
            f'lane="-1" offset="0s" duration="{_fcpx_time(cursor or 1, fps)}" '
            f'start="0s" role="dialogue"/>'
        )

    resources = [
        f'    <format id="r1" name="FFVideoFormat{height}p{fps}" '
        f'frameDuration="1/{fps}s" width="{width}" height="{height}"/>',
        *assets,
    ]
    if multicam:
        resources.append(multicam)

    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE fcpxml>',
        '<fcpxml version="1.11">',
        '  <resources>',
        *resources,
        '    <effect id="ts1" name="Basic Title" uid=".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti"/>',
        '  </resources>',
        '  <library>',
        f'    <event name="{escape(cfg.project_name or "Studio Forge")}">',
        f'      <project name="{escape(cfg.project_name or "Episode")}">',
        f'        <sequence format="r1" duration="{_fcpx_time(cursor or 1, fps)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">',
        '          <spine>',
        *spine,
        audio_clip,
        *markers,
        '          </spine>',
        '        </sequence>',
        '      </project>',
        '    </event>',
        '  </library>',
        '</fcpxml>',
        '',
    ])


def export_logic_stems(cfg, master_audio: str, out_dir: Path, log=print) -> dict:
    stems_dir = Path(out_dir) / "logic_stems"
    stems_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    if master_audio and Path(master_audio).is_file():
        dest = stems_dir / "dialogue_master.wav"
        shutil.copy2(master_audio, dest)
        written["dialogue_master"] = str(dest)
    for angle in cfg.mic_angles():
        src = Path(cfg.resolve(angle.mic))
        if not src.is_file():
            continue
        dest = stems_dir / f"{angle.name}.wav"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(src),
                 "-acodec", "pcm_s16le", str(dest)],
                capture_output=True, timeout=120, check=False)
            if dest.exists():
                written[angle.name] = str(dest)
        except (OSError, subprocess.SubprocessError):
            continue
    handoff = stems_dir / "logic_handoff.json"
    handoff.write_text(json.dumps({
        "app": "Logic Pro",
        "stems": written,
        "note": "Import the WAV stems into Logic Pro. Roles: dialogue.",
    }, indent=2))
    log(f"  Logic Pro stems → {stems_dir.name}/")
    return {"dir": str(stems_dir), "files": written, "handoff": str(handoff)}


def compressor_handoff(out_dir: Path, log=print) -> dict:
    app = Path("/Applications/Compressor.app")
    info = {
        "installed": app.exists(),
        "path": str(app) if app.exists() else None,
        "preset": "Apple Devices HD",
        "note": "Open the rendered movie in Compressor, or apply an Apple delivery preset.",
    }
    binary = app / "Contents" / "MacOS" / "Compressor"
    if binary.exists():
        try:
            subprocess.run([str(binary), "-help"], capture_output=True, timeout=4)
            info["scriptable"] = True
        except (OSError, subprocess.SubprocessError):
            info["scriptable"] = False
    path = Path(out_dir) / "compressor_handoff.json"
    path.write_text(json.dumps(info, indent=2))
    if info["installed"]:
        log("  Compressor delivery handoff written")
    return info
