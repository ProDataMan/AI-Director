#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
for binary in python3 ffmpeg ffprobe; do
  if ! command -v "$binary" >/dev/null; then
    osascript -e 'display alert "Missing Reels tools" message "Install Python 3.9 or later and FFmpeg with ffprobe first. See Reels/README.md."'
    exit 1
  fi
done
python3 -c 'import sys; assert sys.version_info >= (3,9), "Python 3.9+ required"'
selection=$(osascript -e 'POSIX path of (choose folder with prompt "Choose the extracted AirDrop folder containing shots.json or a media folder")') || exit 0
output="$HOME/Movies/AI Director"
mkdir -p "$output"
echo "Your renders will appear in $output. Press Control-C to stop."
open "$output"
exec python3 director.py "$selection" "$output" serve --open
