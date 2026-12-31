---
title: Apple finishing & camera RAW
type: note
tags: [auto-edit-forge, apple, fcpxml, braw]
created: 2026-07-17
updated: 2026-12-31
summary: Final Cut Pro / Logic / Compressor finishing. DaVinci Resolve was removed.
---
# Apple finishing & camera RAW

Back to [[Auto Edit Forge — HOME]]. Code: `autoedit/nle/apple.py`.

DaVinci Resolve scripting is no longer part of this project.

## Apple adapter
- `output.backend: apple` writes `episode.fcpxml` for Final Cut Pro (multicam angles, cuts, markers, chapters, titles, captions, roles).
- Dialogue and per-mic WAVs land in `logic_stems/` for Logic Pro.
- `compressor_handoff.json` records whether Compressor is installed.
- `output.render: true` also bounces a preview movie with ffmpeg. On macOS the preview prefers VideoToolbox when that encoder exists.

## Camera RAW
ffmpeg cannot read some camera RAW originals. Record ProRes/H.264 or export proxies, then point `video:` at those files. Optional Blackmagic detection only lists `.braw` files it finds; it does not open Resolve.
