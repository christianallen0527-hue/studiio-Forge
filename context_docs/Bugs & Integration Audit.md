---
title: Bugs & Integration Audit
type: note
tags: [auto-edit-forge, audit, bugs]
created: 2026-07-21
updated: 2026-12-31
summary: Evidence-backed gaps vs a hands-off AUTOEDITING FORGE with login, progress, and health monitoring.
---
# Bugs & Integration Audit

Back to [[Auto Edit Forge — HOME]]. Audit date: 2026-07-21. Stabilization pass: 2026-12-31.

## Verdict

Core editorial pipeline exists. This pass made install, paths, CI, and job
state reliable, replaced the Resolve backend with an Apple FCPXML adapter, and
added read-only machine discovery. Remaining product gaps are listed below.

## P0 — Breaks the product promise

1. ~~**Review → edit not wired**~~ **DONE (2026-07-21)**
2. ~~**Resolve never rotates**~~ **REMOVED (2026-12-31)** — Resolve integration was taken out. Apple FCPXML is the finishing timeline.
3. **BRAW / camera RAW audio** — ffmpeg still cannot read some RAW camera originals; use proxies.
4. ~~**Auth API without login UI**~~ **DONE (2026-07-21)**
5. ~~**Resolve timeline name collision**~~ **REMOVED** with the Resolve backend.

## P1 — Reliability / security

6. ~~Job/review state not persisted~~ **DONE (2026-12-31)** — `ui/jobs/_state/`
7. ~~`/api/dashboard` unused~~ **DONE**
8. ~~Job runner stderr/stdout pipe deadlock risk~~ **DONE (2026-12-31)** — stdout is drained while stderr streams
9. ~~No concurrency control~~ **DONE (2026-12-31)** — single-flight job queue
10. BRAW review/thumbs fail hard or silently
11. ~~Resolve render success not verified~~ **REMOVED** with Resolve
12. ~~Default backend Resolve vs ingest `engine: ffmpeg` mismatch~~ **DONE** — backends are `apple` or `ffmpeg`
13. Auth opt-in; scan/thumb/media path hardening needed
14. Grade/operator still reachable from YAML/CLI — left available for local testing
15. `_build_yaml` drops `rotate` even if client sends it

## P2

16. Settings incomplete / not persisted
17. Progress/issue visibility gaps
18. Tests cover operator/facetrack more than review→edit
19. ~~Pillow/OpenCV not in hard deps~~ **DONE** — Flask + Pillow are core; OpenCV stays optional
20. ~~Doc/launcher drift~~ **DONE** — paths are repo-relative; setup writes machine config

## Follow-ups

- Camera RAW decode / proxy workflow
- Move ~60 MB of sponsor media out of git
- Optional NLE adapters beyond Apple
