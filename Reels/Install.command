#!/bin/bash
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v brew >/dev/null; then
  osascript -e 'display alert "Homebrew required for automatic setup" message "Install Homebrew from brew.sh or supply Python 3.9+ and FFmpeg yourself. Then open Start.command."'
  exit 1
fi
osascript -e 'display dialog "Install missing Python and FFmpeg dependencies using Homebrew?" buttons {"Cancel","Install"} default button "Install"'
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3,9))' 2>/dev/null; then
  brew install python
fi
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  brew install ffmpeg
fi
exec "$(dirname "$0")/Start.command"
