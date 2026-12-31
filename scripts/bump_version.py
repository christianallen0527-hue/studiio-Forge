#!/usr/bin/env python3
"""Bump VERSION and prepend a CHANGELOG.md entry.

Usual next version is the next minor: 1.1 -> 1.2.
A major bump is manual and starts at minor 1: 1.4 -> 2.1.
"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_PATH = ROOT / "VERSION"
CHANGELOG_PATH = ROOT / "CHANGELOG.md"


def parse(text: str) -> tuple[int, int]:
    major, minor = text.strip().split(".")
    return int(major), int(minor)


def next_version(current: str, *, major: bool) -> str:
    maj, minor = parse(current)
    if major:
        return f"{maj + 1}.1"
    return f"{maj}.{minor + 1}"


def prepend_changelog(version: str, title: str, notes: list[str]) -> None:
    existing = CHANGELOG_PATH.read_text() if CHANGELOG_PATH.exists() else "# Changelog\n"
    bullets = "\n".join(f"- {note}" for note in notes) or "- "
    entry = f"## {version} — {title}\n\n{bullets}\n\n"
    if existing.startswith("# Changelog"):
        head, _, rest = existing.partition("\n")
        CHANGELOG_PATH.write_text(head + "\n\n" + entry + rest.lstrip("\n"))
    else:
        CHANGELOG_PATH.write_text("# Changelog\n\n" + entry + existing)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bump Studio Forge VERSION")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--minor", action="store_true", help="Next minor within this major")
    group.add_argument("--major", action="store_true", help="Start the next major at x.1")
    parser.add_argument("--title", required=True)
    parser.add_argument("--note", action="append", default=[])
    args = parser.parse_args()
    current = VERSION_PATH.read_text().strip()
    nxt = next_version(current, major=args.major)
    VERSION_PATH.write_text(nxt + "\n")
    prepend_changelog(nxt, args.title, args.note)
    print(nxt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
