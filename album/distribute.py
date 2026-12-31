"""Distributor-ready release package. Does not submit to any store."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image

from .meta import ARTIST, COPYRIGHT, PUBLISHER, YEAR

ART_SIZES = {
    "cover_3000": (3000, 3000),
    "cover_1400": (1400, 1400),
    "youtube_1280": (1280, 720),
}


def build_release_package(album_dir: Path, album: dict, songs: list[dict],
                          artwork: Path | None = None) -> dict:
    album_dir = Path(album_dir)
    out = album_dir / "distribution"
    out.mkdir(parents=True, exist_ok=True)
    art_out = {}
    if artwork and Path(artwork).is_file():
        art_out = _export_artwork(Path(artwork), out / "artwork")
    checklist = [
        "Masters exported as WAV",
        "Artwork at 3000x3000",
        "ISRC per track",
        "UPC for the release",
        "Credits and lyrics",
        "Release date",
        "Owner submits to the distributor",
    ]
    rows = []
    for song in songs:
        rows.append({
            "title": song.get("title"),
            "artist": song.get("artist") or ARTIST,
            "album": album.get("title"),
            "track": song.get("track"),
            "isrc": song.get("isrc") or "",
            "upc": album.get("upc") or "",
            "copyright": COPYRIGHT,
            "publisher": PUBLISHER,
            "year": YEAR,
            "release_date": album.get("release_date") or "",
            "lyrics": song.get("lyrics") or "",
        })
    sheet = out / "upload_sheet.csv"
    with sheet.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else [
            "title", "artist", "album", "track", "isrc", "upc"])
        writer.writeheader()
        writer.writerows(rows)
    package = {
        "album": album.get("title"),
        "artist": album.get("artist") or ARTIST,
        "upc": album.get("upc") or "",
        "release_date": album.get("release_date") or "",
        "checklist": checklist,
        "artwork": art_out,
        "tracks": rows,
        "upload_sheet": str(sheet),
        "distributors": ["DistroKid", "TuneCore", "CD Baby", "generic"],
        "submitted": False,
        "note": "This package is for the owner to upload. Nothing is submitted automatically.",
    }
    (out / "release_package.json").write_text(json.dumps(package, indent=2))
    (out / "checklist.txt").write_text("\n".join(f"[ ] {item}" for item in checklist) + "\n")
    return package


def _export_artwork(src: Path, dest_dir: Path) -> dict:
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    image = Image.open(src).convert("RGB")
    for name, size in ART_SIZES.items():
        canvas = Image.new("RGB", size, (12, 8, 6))
        fitted = image.copy()
        fitted.thumbnail(size)
        x = (size[0] - fitted.size[0]) // 2
        y = (size[1] - fitted.size[1]) // 2
        canvas.paste(fitted, (x, y))
        path = dest_dir / f"{name}.jpg"
        canvas.save(path, quality=92)
        out[name] = str(path)
    return out
