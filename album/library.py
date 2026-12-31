"""Album project and song library on disk."""

from __future__ import annotations

import json
import re
from pathlib import Path

from autoedit.machine import load_machine

from .meta import ARTIST, COPYRIGHT, PUBLISHER, YEAR

SONG_DIRS = ("takes", "stems", "lyrics", "midi", "versions", "artwork", "exports", "video")


def default_album_root() -> Path:
    machine = load_machine()
    raw = ((machine.get("storage") or {}).get("album_root")
           or str(Path.home() / "Music" / "Studio Forge Albums"))
    return Path(raw).expanduser()


def slug(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9]+", "-", (text or "").strip()).strip("-").lower()
    return text or "untitled"


class AlbumLibrary:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else default_album_root()
        self.root.mkdir(parents=True, exist_ok=True)

    def album_dir(self, album: str) -> Path:
        return self.root / slug(album)

    def create_album(self, title: str, **settings) -> dict:
        path = self.album_dir(title)
        path.mkdir(parents=True, exist_ok=True)
        (path / "artwork").mkdir(exist_ok=True)
        (path / "songs").mkdir(exist_ok=True)
        data = {
            "title": title,
            "artist": settings.get("artist") or ARTIST,
            "copyright": COPYRIGHT,
            "publisher": PUBLISHER,
            "year": YEAR,
            "track_order": [],
            "upc": settings.get("upc") or "",
            "release_date": settings.get("release_date") or "",
            "settings": settings,
        }
        self._write(path / "album.json", data)
        return data

    def load_album(self, title: str) -> dict:
        path = self.album_dir(title) / "album.json"
        if not path.is_file():
            return self.create_album(title)
        return json.loads(path.read_text())

    def save_album(self, title: str, data: dict) -> dict:
        self._write(self.album_dir(title) / "album.json", data)
        return data

    def create_song(self, album: str, title: str, track: int | None = None) -> dict:
        album_data = self.load_album(album)
        order = album_data.setdefault("track_order", [])
        if title not in order:
            order.append(title)
        if track is None:
            track = order.index(title) + 1
        song_dir = self.song_dir(album, title, track)
        for name in SONG_DIRS:
            (song_dir / name).mkdir(parents=True, exist_ok=True)
        data = {
            "title": title,
            "album": album,
            "artist": album_data.get("artist") or ARTIST,
            "track": track,
            "isrc": "",
            "bpm": None,
            "key": None,
            "lyrics": "",
            "versions": [],
        }
        self._write(song_dir / "song.json", data)
        self.save_album(album, album_data)
        return data

    def song_dir(self, album: str, title: str, track: int | None = None) -> Path:
        album_data = self.load_album(album) if (self.album_dir(album) / "album.json").exists() else {"track_order": [title]}
        if track is None:
            order = album_data.get("track_order") or [title]
            track = order.index(title) + 1 if title in order else len(order) + 1
        return self.album_dir(album) / "songs" / f"{int(track):02d}-{slug(title)}"

    def load_song(self, album: str, title: str) -> dict:
        path = self.song_dir(album, title) / "song.json"
        if not path.is_file():
            return self.create_song(album, title)
        return json.loads(path.read_text())

    def save_song(self, album: str, title: str, data: dict) -> dict:
        self._write(self.song_dir(album, title) / "song.json", data)
        return data

    def list_albums(self) -> list[dict]:
        albums = []
        for path in sorted(self.root.glob("*/album.json")):
            try:
                albums.append(json.loads(path.read_text()))
            except json.JSONDecodeError:
                continue
        return albums

    def set_track_order(self, album: str, order: list[str]) -> dict:
        data = self.load_album(album)
        data["track_order"] = list(order)
        return self.save_album(album, data)

    @staticmethod
    def _write(path: Path, data: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2))
