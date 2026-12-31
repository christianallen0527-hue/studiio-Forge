# AUTOEDITING FORGE

Version: see `VERSION`. Current release line starts at 1.1.

A free, fully-automated multi-camera podcast editor. You give it your separately
recorded camera angles + one microphone per person, and it produces:

- **`episode.mp4`** — a preview movie of the finished long-form episode.
- **`episode.fcpxml`** — a Final Cut Pro timeline (multicam angles, cuts, markers, titles, captions, roles).
- **`logic_stems/`** — WAV stems for Logic Pro.
- **`shorts/short_01.mp4 …`** — vertical (9:16) clips of the best moments, with
  burned-in captions.
- **`episode.srt`** — captions for the full episode.
- **`editlist.json` / `offsets.json`** — a record of every edit decision.

It uses free tools (Python, ffmpeg, optional faster-whisper). On a Mac it also
hands finishing to Apple Creator Studio when those apps are installed.

---

## Install (macOS)

From a fresh clone, either double-click **`Install Studio Forge.command`** or run:

```bash
cd /path/to/studiio-Forge
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m autoedit.setup
```

`python -m autoedit.setup` creates the venv if needed, installs core Python
packages, checks or installs ffmpeg (Homebrew on macOS), scans cameras, audio,
the LAN, storage, and Apple apps, writes `data/setup/machine.json`, runs
`selftest.py`, and prints a status report.

Optional extras (transcripts, OpenCV review helpers, YouTube study):

```bash
.venv/bin/pip install -r requirements-optional.txt
```

Re-scan later without reinstalling:

```bash
.venv/bin/python -m autoedit.setup --detect-only
```

The web UI also has **Re-scan this machine** on the home dashboard.

Linux and Windows can use the same Python commands. Apple finishing is macOS-only;
the ffmpeg preview path stays available everywhere.

---

## Two engines (pick in `project.yaml` → `output.backend`)

| | `apple` (recommended on a Mac) | `ffmpeg` |
|---|---|---|
| Output | Final Cut Pro FCPXML + Logic stems + optional preview | finished mp4 directly |
| Finishing | Final Cut Pro, Logic Pro, Compressor | ffmpeg |
| Runs headless? | timeline export is headless; FCP import is manual | fully headless |

Import `out/episode.fcpxml` in Final Cut Pro. Open the WAV stems in Logic Pro.
Use Compressor for delivery presets.

## How to record so it works (important)

The automatic camera-switching decides who to show by listening to **each
person's own microphone**. So:

1. **One mic per person**, each recorded to its **own file** (host.wav,
   guest.wav, …). This is the single most important rule.
2. Record ProRes/H.264, or export proxies, and point the config at those files.
3. **Remote Zoom guest:** in Zoom, turn on *"Record a separate audio file of
   each participant."*
4. A **wide/room camera** (no mic) is optional but recommended.

---

## Edit one episode

**1. Make a project folder** with your files:

```
my-episode/
  raw/
    cam_host.mov     mic_host.wav
    cam_cohost.mov   mic_cohost.wav
    cam_guest.mov    mic_guest.wav
    cam_wide.mov
```

**2. Copy the example config** into that folder and rename it `project.yaml`,
then edit the file paths to match your files. The example is
`config.example.yaml`.

**3. Run it** from the repo root:

```bash
./.venv/bin/python edit.py "/path/to/my-episode/project.yaml"
```

When it finishes, `episode.mp4`, `episode.fcpxml`, and `shorts/` are inside
`my-episode/out/`.

Or open the UI:

```bash
STUDIO_FORGE=1 ./.venv/bin/python ui/server.py
```

Then visit http://127.0.0.1:8765. Double-click launchers live in `ui/` and
`desktop_app/Studio Forge.app`. After cloning to a new folder, run
`scripts/build_studio_forge_app.sh` so the app points at this clone.

---

## Turning on transcripts + shorts

```bash
./.venv/bin/pip install -r requirements-optional.txt
```

After that, every run also produces `episode.srt` and the vertical `shorts/`.

---

## Calling it from your own UI

- **Progress messages** go to **stderr**.
- A **JSON result** is printed to **stdout**.
- **Exit codes:** `0` = success, `1` = processing error, `2` = bad config.

```bash
./.venv/bin/python edit.py project.yaml --only assemble
./.venv/bin/python edit.py project.yaml --only transcribe,shorts
```

---

## Tuning the edit (in `project.yaml`)

| Setting | What it does |
|---|---|
| `switch.min_shot_sec` | Minimum time on one camera before it's allowed to cut again. |
| `switch.activation_db` | How loud a mic must be to count as "talking". |
| `switch.overlap_to_wide` | Cut to the wide shot when two+ people talk at once. |
| `switch.fallback` | During silence: show `wide`, or `hold` on the last camera. |
| `silence.remove: true` | Also automatically cut long dead-air gaps. |
| `shorts.count / min_sec / max_sec` | How many shorts and how long. |
| `output.backend` | `apple` or `ffmpeg`. |

---

## If the cameras/mics look out of sync

```bash
./.venv/bin/python edit.py project.yaml --check-sync
```

---

## Notes & limits

- Camera RAW originals need a decoder or proxy before the ffmpeg preview path can read them.
- Auto-switching is **loudness-based**: it needs isolated mics.
- Device discovery is read-only. It does not change camera, audio, or network settings.
- Jobs and reviews are saved under `ui/jobs/_state/` and survive a UI restart.
- Only one edit job runs at a time; later jobs wait in a queue.

## Album studio

The same app can build an album, music videos, and a release package. Open the UI and choose **Album studio**, or run one stage at a time:

```bash
./.venv/bin/python -m album library --album "Night Songs" --song "First Light"
./.venv/bin/pip install -r requirements-music.txt   # optional analysis, MIDI, stems, tags
```

Social posts are drafts until approved in the UI. Distribution packages are for manual upload. Suno Studio exports go in the `suno-exports` watch folder.

## For developers

- Core edit math is unit-tested without any media: `./.venv/bin/python selftest.py`.
- CI installs `requirements.txt`, runs a basic lint, and runs `selftest.py`.
- Package layout: `autoedit/` engine, `autoedit/discover/` device scan, `autoedit/nle/` editor adapters, UI in `ui/`.
