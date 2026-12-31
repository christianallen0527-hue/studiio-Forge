"""CLI: python -m album <stage> --album NAME --song NAME"""

from __future__ import annotations

import argparse
import json

from .stages import STAGES, run_stage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Studio Forge album stages")
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--album", default="Untitled Album")
    parser.add_argument("--song", default="Untitled Song")
    parser.add_argument("--audio")
    parser.add_argument("--root")
    args = parser.parse_args(argv)
    result = run_stage(args.stage, {
        "album": args.album, "song": args.song,
        "audio": args.audio, "root": args.root,
    })
    print(json.dumps(result, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
