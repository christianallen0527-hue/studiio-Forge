#!/usr/bin/env bash
# CLI setup for macOS, Linux, or Windows Git Bash.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 -m autoedit.setup "$@"
