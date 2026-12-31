#!/bin/zsh
# Install the daily learning LaunchAgent using this clone's real path.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$HOME/Library/LaunchAgents/com.autoeditingforge.dailylearning.plist"
LOG_DIR="$HOME/Movies/AUTOEDITING FORGE Staging"
mkdir -p "$HOME/Library/LaunchAgents" "$LOG_DIR"
PY="$ROOT/.venv/bin/python"
if [[ ! -x "$PY" ]]; then PY="$(command -v python3)"; fi
cat > "$DEST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.autoeditingforge.dailylearning</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PY</string>
    <string>-m</string>
    <string>autoedit.learning</string>
    <string>daily</string>
    <string>--per-category</string>
    <string>3</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$ROOT</string>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key>
    <integer>6</integer>
    <key>Minute</key>
    <integer>30</integer>
  </dict>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/learning-daily.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/learning-daily.err</string>
</dict>
</plist>
EOF
launchctl unload "$DEST" >/dev/null 2>&1 || true
launchctl load "$DEST"
echo "Installed daily learning for $ROOT"
echo "  $DEST"
