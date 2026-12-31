---
title: Album Studio
type: note
tags: [album, music, apple, distribution]
created: 2026-12-31
updated: 2026-12-31
summary: End-to-end album, music video, and rollout stages on the shared Studio Forge core.
---
# Album Studio

Back to [[Auto Edit Forge — HOME]]. Code: `album/`. UI: home → **Album studio**.

Each stage is a button and a CLI command:

```bash
.venv/bin/python -m album library --album "Night Songs" --song "First Light"
```

## Stages
1. **Library** — one folder per song: takes, stems, lyrics, MIDI, versions, metadata, artwork, plus album track order.
2. **Idea inbox** — voice memos in `idea-inbox/`, transcribed when faster-whisper is installed.
3. **Analysis** — tempo and key via librosa when installed, otherwise a numpy fallback. Writes click and arrangement templates.
4. **Devices** — OS audio inputs plus MIDI ports through mido/python-rtmidi. Names such as Clavinova or Spark are matched if present; nothing is hard-required.
5. **Stems** — Demucs when installed. Apple Silicon uses MLX/MPS when available.
6. **Mix / master** — pedalboard and matchering when installed, otherwise ffmpeg loudnorm. Streaming targets and album loudness spread. Logic handoff copies stems and bounces.
7. **Clean Export** — shows tags, strips Suno/AI branding metadata, writes Christian David Allen / Trustworks Studios tags, exports WAV, FLAC, and MP3. Does not touch in-audio watermarks. Never writes email, phone, or address.
8. **Music video** — beat-synced cuts, lyric captions, FCPXML for Final Cut Pro, Motion title note, vertical cutdown plan, Compressor handoff.
9. **Distribution** — checklist, artwork sizes, ISRC/UPC fields, upload sheet. The owner submits to DistroKid, TuneCore, CD Baby, or similar.
10. **Social** — per-platform captions, hashtags, thumbnail/clip names, and a calendar. Draft-and-approve only. Official APIs sit behind adapters. Nothing posts without approval, and this build still does not publish live.

## Suno
Watch folder: `suno-exports/`. Optional official Suno MCP adapter stays off until connected. No unofficial API wrappers.

## Optional install
```bash
.venv/bin/pip install -r requirements-music.txt
```
