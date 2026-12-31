#!/usr/bin/env python3
"""Album studio tests that do not need Demucs, Logic, or a distributor."""

from __future__ import annotations

import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from album.analysis import analyze_audio, click_template
from album.distribute import build_release_package
from album.export import clean_export, read_tags
from album.library import AlbumLibrary
from album.meta import ARTIST, COPYRIGHT, PUBLISHER
from album.social import approve_draft, build_rollout, publish_draft
from album.stages import run_stage
from album.suno import official_mcp_status, scan_suno_exports
from album.video import beat_segments, build_music_video


def _tone(path: Path, seconds: float = 2.0, sr: int = 22050, freq: float = 440.0) -> Path:
    t = np.arange(int(sr * seconds)) / sr
    samples = (0.2 * np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(samples.tobytes())
    return path


def test_library_and_order():
    with tempfile.TemporaryDirectory() as td:
        lib = AlbumLibrary(Path(td))
        lib.create_album("Night Songs")
        lib.create_song("Night Songs", "First Light")
        lib.create_song("Night Songs", "Second Wind")
        lib.set_track_order("Night Songs", ["Second Wind", "First Light"])
        album = lib.load_album("Night Songs")
        assert album["track_order"] == ["Second Wind", "First Light"]
        song = lib.load_song("Night Songs", "First Light")
        assert song["artist"] == ARTIST
        song_dir = lib.song_dir("Night Songs", "First Light")
        assert (song_dir / "takes").is_dir()
        assert (song_dir / "stems").is_dir()
    print("  album library stores songs, folders, and track order  OK")


def test_analysis_and_click():
    with tempfile.TemporaryDirectory() as td:
        wav = _tone(Path(td) / "tone.wav")
        result = analyze_audio(wav)
        assert result["tempo_bpm"] > 0
        assert result["key"]
        click = click_template(120)
        assert click["click_times"][1] == 0.5
    print("  tempo/key analysis and click template  OK")


def test_clean_export_strips_ai_tags():
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "suno_bounce.wav"
        _tone(src)
        tagged = Path(td) / "tagged.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(src),
             "-metadata", "comment=Made with Suno Studio",
             "-metadata", "artist=Someone Else",
             str(tagged)],
            check=True)
        before = read_tags(tagged)
        assert any("suno" in str(v).lower() for v in before.values())
        log = clean_export(tagged, Path(td) / "clean", title="First Light",
                           album="Night Songs", track=1)
        assert log["watermark_removal"] is False
        assert log["written"]["artist"] == ARTIST
        assert log["written"]["copyright"] == COPYRIGHT
        assert log["written"]["publisher"] == PUBLISHER
        assert "email" not in log["written"]
        assert any("suno" in str(item.get("value", "")).lower() for item in log["removed"])
        for fmt in ("wav", "flac", "mp3"):
            assert Path(log["outputs"][fmt]).is_file()
        after = read_tags(Path(log["outputs"]["wav"]))
        blob = json.dumps(after).lower()
        assert "suno" not in blob
    print("  clean export strips AI tags and writes owner metadata  OK")


def test_social_requires_approval():
    with tempfile.TemporaryDirectory() as td:
        calendar = build_rollout({"title": "Night Songs", "artist": ARTIST},
                                 [{"title": "First Light"}], Path(td))
        draft_id = calendar["posts"][0]["id"]
        denied = publish_draft(Path(td), draft_id)
        assert denied["posted"] is False
        assert "approval" in denied["error"]
        approve_draft(Path(td), draft_id)
        still = publish_draft(Path(td), draft_id)
        assert still["posted"] is False
    print("  social posts stay drafts until approval, and still do not auto-post  OK")


def test_distribution_package_not_submitted():
    with tempfile.TemporaryDirectory() as td:
        package = build_release_package(
            Path(td),
            {"title": "Night Songs", "artist": ARTIST, "upc": "", "release_date": "2026-06-01"},
            [{"title": "First Light", "track": 1, "isrc": "", "lyrics": "hello"}],
        )
        assert package["submitted"] is False
        assert Path(package["upload_sheet"]).is_file()
    print("  distribution package writes an upload sheet and does not submit  OK")


def test_music_video_fcpxml_and_beats():
    segs = beat_segments(8.0, 120.0, ["cam1", "cam2"], beats_per_cut=4)
    assert segs[0].end == 2.0
    assert segs[1].angle == "cam2"
    with tempfile.TemporaryDirectory() as td:
        wav = _tone(Path(td) / "song.wav", seconds=2.0)
        plan = build_music_video(Path(td), wav, [], lyrics="hello\nworld", title="First Light")
        xml = Path(plan["fcpxml"]).read_text()
        assert "<fcpxml" in xml
        assert "hello" in xml
    print("  music video beat cuts and FCPXML lyric export  OK")


def test_suno_watch_folder_only():
    status = official_mcp_status({})
    assert status["available"] is False
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "suno-exports").mkdir()
        _tone(root / "suno-exports" / "idea.wav")
        found = scan_suno_exports(root)
        assert found and found[0]["source"] == "suno-watch-folder"
    print("  Suno uses a watch folder; official MCP stays off until connected  OK")


def test_stage_library():
    with tempfile.TemporaryDirectory() as td:
        result = run_stage("library", {"root": td, "album": "Night Songs", "song": "First Light"})
        assert result["ok"] is True
        devices = run_stage("devices", {"root": td})
        assert "devices" in devices
    print("  stage runner creates a library and reports devices  OK")


if __name__ == "__main__":
    test_library_and_order()
    test_analysis_and_click()
    test_clean_export_strips_ai_tags()
    test_social_requires_approval()
    test_distribution_package_not_submitted()
    test_music_video_fcpxml_and_beats()
    test_suno_watch_folder_only()
    test_stage_library()
    from autoedit.version import read_version
    print(f"\nAll album self-tests passed. Version {read_version()}.")
