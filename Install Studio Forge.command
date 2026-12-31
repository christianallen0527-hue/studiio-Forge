#!/bin/bash
# Double-click to install / refresh Studio Forge on this Mac.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
echo "Studio Forge setup — $ROOT"
PY="$(command -v python3)"
if [[ -z "$PY" ]]; then
  echo "Python 3 is required. Install it from https://www.python.org/downloads/ or Homebrew."
  read -r -p "Press Return to close."
  exit 1
fi
"$PY" -m autoedit.setup
echo ""
read -r -p "Setup finished. Press Return to close."
