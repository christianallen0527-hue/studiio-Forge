"""Persist UI jobs/reviews and drain child-process pipes without deadlock."""

from __future__ import annotations

import json
import threading
from pathlib import Path


def atomic_write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str))
    tmp.replace(path)


def load_json(path: Path, default):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return default


def drain_process(proc, on_stderr_line=None) -> tuple[int, str]:
    """Read stdout and stderr together so a full pipe cannot deadlock the job.

    The old runner consumed stderr to completion, then called stdout.read().
    If the child filled the stdout pipe buffer first, both sides blocked.
    """
    stdout_chunks: list[str] = []

    def _read_stdout() -> None:
        if proc.stdout is None:
            stdout_chunks.append("")
            return
        stdout_chunks.append(proc.stdout.read() or "")

    reader = threading.Thread(target=_read_stdout, name="job-stdout", daemon=True)
    reader.start()
    if proc.stderr is not None:
        for line in proc.stderr:
            if on_stderr_line is not None:
                on_stderr_line(line)
    returncode = proc.wait()
    reader.join(timeout=60)
    return returncode, "".join(stdout_chunks)


def mark_interrupted(records: dict, *, running_state: str = "running",
                     queued_ok: bool = True) -> dict:
    """After a restart, in-flight work cannot resume mid-ffmpeg; queued jobs can."""
    now_note = "Interrupted by server restart."
    for rec in records.values():
        state = rec.get("state")
        if state == running_state:
            rec["state"] = "error"
            rec["error"] = rec.get("error") or now_note
            log = rec.setdefault("log", [])
            if now_note not in log:
                log.append(now_note)
            rec["completed_at"] = rec.get("completed_at") or rec.get("updated_at")
        elif state == "queued" and not queued_ok:
            rec["state"] = "error"
            rec["error"] = now_note
    return records


class JobStore:
    """JSON files under ui/jobs/_state so status survives a server restart."""

    def __init__(self, state_dir: Path):
        self.state_dir = Path(state_dir)
        self.jobs_path = self.state_dir / "jobs.json"
        self.reviews_path = self.state_dir / "reviews.json"

    def load_jobs(self) -> dict:
        data = load_json(self.jobs_path, {})
        return data if isinstance(data, dict) else {}

    def load_reviews(self) -> dict:
        data = load_json(self.reviews_path, {})
        return data if isinstance(data, dict) else {}

    def save_jobs(self, jobs: dict) -> None:
        atomic_write_json(self.jobs_path, jobs)

    def save_reviews(self, reviews: dict) -> None:
        atomic_write_json(self.reviews_path, reviews)

    def next_queued_job_id(self, jobs: dict) -> str | None:
        queued = [
            (job.get("created_at") or "", job_id)
            for job_id, job in jobs.items()
            if job.get("state") == "queued"
        ]
        if not queued:
            return None
        queued.sort()
        return queued[0][1]
