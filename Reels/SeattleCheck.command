#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
echo "Checking Mac tools. No media library access or installation."
missing=0
for tool in python3 ffmpeg ffprobe swift swiftc xcodebuild; do
  if ! command -v "$tool" >/dev/null; then echo "Missing $tool"; missing=1; fi
done
if [[ $missing != 0 ]]; then echo "See SEATTLE.md for setup."; exit 1; fi
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
python3 -c 'import sys; assert sys.version_info >= (3,9), "Python 3.9+ required"'
ffmpeg -hide_banner -encoders 2>/dev/null | grep -w libx264 >/dev/null || { echo 'FFmpeg needs libx264'; exit 1; }
df -h "$HOME"
echo "Testing the picker, video, audio, title placement and transfer logic on synthetic data."
python3 -m unittest test_planes test_surfaces test_finish.Lettering test_finish.FinishTests.test_portrait_container_roundtrip
python3 check_surface.py
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
swiftc Nearby.swift PackageWriter.swift Receiver.swift -o "$dir/receiver"
"$dir/receiver" --test
echo "Synthetic checks passed. Opening the Xcode project. See SEATTLE.md for phone testing."
open ReelDirector.xcodeproj
