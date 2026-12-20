#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
mode=$(osascript -e 'set picked to choose from list {"Montage","Depth montage","Music sync","Photo collage","Moving title","Stationary title","Surface title","Pick a surface","Road credits","Graffiti","Billboard","Animated captions"} with prompt "Create a separate finish from your approved media" default items {"Montage"}' -e 'if picked is false then return "Cancel"' -e 'return picked as text') || exit 0
[[ "$mode" != Cancel ]] || exit 0
base="$HOME/Movies/AI Director"
mkdir -p "$base"
out="$base/Finish-$(uuidgen)"
case "$mode" in
  Montage|"Depth montage"|"Music sync"|"Photo collage")
    source=$(osascript -e 'POSIX path of (choose folder with prompt "Select the iPhone folder containing shots.json")') || exit 0
    set -- montage "$source" "$out"
    if [[ "$mode" == "Depth montage" ]]; then
      text=$(osascript -e 'text returned of (display dialog "Title behind a person" default answer "SEATTLE")') || exit 0
      set -- "$@" "--depth-title=$text"
    fi
    if [[ "$mode" == "Music sync" ]]; then
      music=$(osascript -e 'POSIX path of (choose file with prompt "Music to use instead of camera audio")') || exit 0
      set -- "$@" --music "$music"
    elif [[ "$mode" == "Photo collage" ]]; then
      set -- "$@" --tiles
    fi ;;
  "Moving title"|"Stationary title"|"Surface title"|"Pick a surface"|"Road credits"|"Graffiti"|"Billboard")
    source=$(osascript -e 'POSIX path of (choose file with prompt "Choose a short video")') || exit 0
    title=$(osascript -e 'text returned of (display dialog "Title (separate road credits or billboard cards with |)" default answer "ROAD TRIP")') || exit 0
    start=$(osascript -e 'text returned of (display dialog "Start in seconds" default answer "0")') || exit 0
    seconds=$(osascript -e 'text returned of (display dialog "Duration in seconds (up to 15)" default answer "3")') || exit 0
    set -- portrait "$source" "$out" "--title=$title" --start "$start" --seconds "$seconds"
    if [[ "$mode" == "Surface title" ]]; then set -- "$@" --auto-surface; fi
    if [[ "$mode" == "Stationary title" ]]; then set -- "$@" --stationary; fi
    if [[ "$mode" == "Road credits" ]]; then set -- "$@" --style road; fi
    if [[ "$mode" == "Graffiti" ]]; then set -- "$@" --style graffiti --pick-surface; fi
    if [[ "$mode" == "Billboard" ]]; then set -- "$@" --style billboard --pick-surface; fi
    if [[ "$mode" == "Pick a surface" ]]; then set -- "$@" --pick-surface; fi ;;
  "Animated captions")
    source=$(osascript -e 'POSIX path of (choose file with prompt "Select an SRT transcript")') || exit 0
    video=$(osascript -e 'POSIX path of (choose file with prompt "Select the matching edited video")') || exit 0
    set -- captions "$source" "$out" --video "$video" ;;
  *) exit 1 ;;
esac
echo "Output in $out"
python3 finish.py "$@"
open "$out"
