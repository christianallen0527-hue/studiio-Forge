"""NLE adapter interface."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class NleAdapter(Protocol):
    name: str

    def export(self, cfg, segments, offsets, master_audio: str, out_dir: Path,
               log=print, **kwargs) -> dict:
        ...
