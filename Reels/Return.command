#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
video=$(osascript -e 'POSIX path of (choose file with prompt "Choose one completed Resolve or AI Director export for your iPhone")') || exit 0
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
python3 phone_export.py "$video" "$dir/Phone.mp4"
swiftc Nearby.swift PackageWriter.swift Receiver.swift -o "$dir/Return"
"$dir/Return" --return "$dir/Phone.mp4"
