"""Social rollout drafts. Nothing posts without explicit UI approval."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

PLATFORMS = ("instagram", "facebook", "tiktok", "youtube", "x")

OFFICIAL_APIS = {
    "instagram": "Meta Graph API",
    "facebook": "Meta Graph API",
    "tiktok": "TikTok Content Posting API",
    "youtube": "YouTube Data API",
    "x": "X API",
}


def build_rollout(album: dict, songs: list[dict], out_dir: Path,
                  start: date | None = None) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    start = start or date.today()
    posts = []
    day = 0
    for song in songs or [{"title": album.get("title"), "lyrics": ""}]:
        for platform in PLATFORMS:
            posts.append(_draft_post(album, song, platform, start + timedelta(days=day)))
            day += 1
    calendar = {
        "album": album.get("title"),
        "posts": posts,
        "approval_required": True,
        "auto_post": False,
    }
    (out_dir / "content_calendar.json").write_text(json.dumps(calendar, indent=2))
    drafts = out_dir / "drafts.json"
    drafts.write_text(json.dumps({"drafts": posts, "approved": []}, indent=2))
    return calendar


def approve_draft(out_dir: Path, draft_id: str) -> dict:
    path = Path(out_dir) / "drafts.json"
    data = json.loads(path.read_text()) if path.is_file() else {"drafts": [], "approved": []}
    for draft in data.get("drafts") or []:
        if draft.get("id") == draft_id:
            draft["status"] = "approved"
            if draft_id not in data["approved"]:
                data["approved"].append(draft_id)
    path.write_text(json.dumps(data, indent=2))
    return data


def publish_draft(out_dir: Path, draft_id: str, credentials: dict | None = None) -> dict:
    """Official-API publish path. Refuses unless the draft is approved."""
    path = Path(out_dir) / "drafts.json"
    data = json.loads(path.read_text()) if path.is_file() else {"drafts": [], "approved": []}
    draft = next((d for d in data.get("drafts") or [] if d.get("id") == draft_id), None)
    if not draft:
        return {"ok": False, "error": "unknown draft"}
    if draft.get("status") != "approved" or draft_id not in (data.get("approved") or []):
        return {"ok": False, "error": "explicit approval required", "posted": False}
    adapter = OFFICIAL_APIS.get(draft.get("platform"))
    if not credentials:
        return {
            "ok": False,
            "posted": False,
            "error": "official API credentials are not connected",
            "adapter": adapter,
        }
    # Credentials may be present later; this build still does not post.
    return {
        "ok": False,
        "posted": False,
        "error": "posting adapters stay draft-and-approve; live publish is not enabled in this build",
        "adapter": adapter,
    }


def _draft_post(album: dict, song: dict, platform: str, when: date) -> dict:
    title = song.get("title") or album.get("title")
    artist = album.get("artist") or "Christian David Allen"
    caption = f"{title} — {artist}. New music from the album {album.get('title')}."
    hashtags = ["#ChristianDavidAllen", "#TrustworksStudios", "#NewMusic", f"#{platform}"]
    return {
        "id": f"{platform}-{title}".replace(" ", "-").lower(),
        "platform": platform,
        "date": when.isoformat(),
        "caption": caption,
        "hashtags": hashtags,
        "thumbnail": f"{platform}-thumb.jpg",
        "clip": f"{platform}-clip.mp4",
        "status": "draft",
        "api": OFFICIAL_APIS[platform],
    }
