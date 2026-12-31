# Changelog

Versions use MAJOR.MINOR. The minor number counts up within a major: 1.1, 1.2, 1.3, then 2.1, 2.2.

## 1.2 — Album Studio

- Song library, idea inbox, tempo and key analysis, device detection, stems, mix and master.
- Clean Export writes owner tags and strips Suno/AI branding metadata without touching in-audio watermarks.
- Music video FCPXML, distribution upload sheets, and draft-and-approve social rollout.

## 1.1 — Stabilization and Apple finishing

- Reliable core install: numpy, PyYAML, Flask, and Pillow, with optional extras documented.
- Repo-relative launchers and a one-command setup that scans the machine and writes local config.
- Jobs and reviews persist across UI restarts, with a single-flight queue and a pipe-deadlock fix.
- DaVinci Resolve integration removed. Final Cut Pro FCPXML, Logic stems, and Compressor handoff added.
- GitHub Actions runs lint and selftest.
