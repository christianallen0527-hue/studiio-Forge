"""One callable per album stage."""

from __future__ import annotations

from pathlib import Path

from .analysis import analyze_audio, write_analysis
from .devices import detect_studio_devices
from .distribute import build_release_package
from .export import clean_export
from .ideas import capture_memo, scan_inbox
from .library import AlbumLibrary
from .mix import album_loudness_report, logic_handoff, master_track
from .social import approve_draft, build_rollout, publish_draft
from .stems import separate_stems
from .suno import official_mcp_status, scan_suno_exports
from .video import build_music_video

STAGES = (
    "library",
    "ideas",
    "analysis",
    "devices",
    "stems",
    "mix",
    "export",
    "video",
    "distribute",
    "social",
    "suno",
)


def run_stage(stage: str, payload: dict | None = None) -> dict:
    payload = payload or {}
    lib = AlbumLibrary(Path(payload["root"]) if payload.get("root") else None)
    album = payload.get("album") or "Untitled Album"
    song = payload.get("song") or "Untitled Song"

    if stage == "library":
        lib.create_album(album)
        created = lib.create_song(album, song)
        return {"ok": True, "album": lib.load_album(album), "song": created,
                "albums": lib.list_albums()}
    if stage == "ideas":
        if payload.get("memo"):
            return {"ok": True, "memo": capture_memo(lib.root, Path(payload["memo"]))}
        return {"ok": True, "inbox": scan_inbox(lib.root)}
    if stage == "analysis":
        song_dir = lib.song_dir(album, song)
        audio = Path(payload["audio"]) if payload.get("audio") else _first_audio(song_dir)
        if not audio:
            return {"ok": False, "error": "no audio take found"}
        result = analyze_audio(audio)
        write_analysis(song_dir, result)
        data = lib.load_song(album, song)
        data["bpm"] = result["tempo_bpm"]
        data["key"] = f"{result['key']} {result['mode']}"
        lib.save_song(album, song, data)
        return {"ok": True, "analysis": result}
    if stage == "devices":
        return {"ok": True, "devices": detect_studio_devices()}
    if stage == "stems":
        song_dir = lib.song_dir(album, song)
        audio = Path(payload["audio"]) if payload.get("audio") else _first_audio(song_dir)
        if not audio:
            return {"ok": False, "error": "no audio take found"}
        return separate_stems(audio, song_dir / "stems")
    if stage == "mix":
        song_dir = lib.song_dir(album, song)
        audio = Path(payload["audio"]) if payload.get("audio") else _first_audio(song_dir)
        if not audio:
            return {"ok": False, "error": "no audio take found"}
        mastered = master_track(audio, song_dir / "exports" / "master.wav",
                                target=payload.get("target") or "spotify")
        stems = list((song_dir / "stems").glob("*.wav"))
        handoff = logic_handoff(song_dir, stems, Path(mastered["path"]) if mastered.get("ok") else None)
        report = album_loudness_report([Path(mastered["path"])] if mastered.get("ok") else [])
        return {"ok": mastered.get("ok"), "master": mastered, "logic": handoff, "album_loudness": report}
    if stage == "export":
        song_dir = lib.song_dir(album, song)
        audio = Path(payload["audio"]) if payload.get("audio") else (
            song_dir / "exports" / "master.wav" if (song_dir / "exports" / "master.wav").exists()
            else _first_audio(song_dir))
        if not audio:
            return {"ok": False, "error": "no audio to export"}
        data = lib.load_song(album, song)
        art = Path(payload["artwork"]) if payload.get("artwork") else None
        return {"ok": True, "export": clean_export(
            audio, song_dir / "exports" / "clean",
            title=data.get("title") or song, album=album,
            track=data.get("track"), artwork=art)}
    if stage == "video":
        song_dir = lib.song_dir(album, song)
        audio = Path(payload["audio"]) if payload.get("audio") else _first_audio(song_dir)
        if not audio:
            return {"ok": False, "error": "no song audio found"}
        cameras = [Path(p) for p in payload.get("cameras") or []]
        data = lib.load_song(album, song)
        return {"ok": True, "video": build_music_video(
            song_dir, audio, cameras, lyrics=data.get("lyrics") or "",
            title=data.get("title") or song)}
    if stage == "distribute":
        album_data = lib.load_album(album)
        songs = [lib.load_song(album, title) for title in album_data.get("track_order") or [song]]
        art = Path(payload["artwork"]) if payload.get("artwork") else None
        return {"ok": True, "package": build_release_package(
            lib.album_dir(album), album_data, songs, artwork=art)}
    if stage == "social":
        album_data = lib.load_album(album)
        songs = [lib.load_song(album, title) for title in album_data.get("track_order") or [song]]
        out = lib.album_dir(album) / "social"
        if payload.get("approve"):
            return {"ok": True, "drafts": approve_draft(out, payload["approve"])}
        if payload.get("publish"):
            return publish_draft(out, payload["publish"], payload.get("credentials"))
        return {"ok": True, "calendar": build_rollout(album_data, songs, out)}
    if stage == "suno":
        return {"ok": True, "exports": scan_suno_exports(lib.root),
                "mcp": official_mcp_status(payload.get("config"))}
    return {"ok": False, "error": f"unknown stage '{stage}'"}


def _first_audio(song_dir: Path) -> Path | None:
    for folder in ("takes", "exports", "versions"):
        for path in sorted((song_dir / folder).glob("*")):
            if path.suffix.lower() in {".wav", ".mp3", ".flac", ".m4a", ".aiff"}:
                return path
    return None
