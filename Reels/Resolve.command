#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
mode=$(osascript -e 'set picked to choose from list {"Prepare edit","Captions from Cuts.csv","Transparent titles from SRT"} with prompt "Resolve finishing" default items {"Prepare edit"}' -e 'if picked is false then return "Cancel"' -e 'return picked as text') || exit 0
if [[ "$mode" == Cancel ]]; then
  exit 0
elif [[ "$mode" == "Transparent titles from SRT" ]]; then
  file=$(osascript -e 'POSIX path of (choose file with prompt "Select an SRT starting at timeline zero, up to five minutes")') || exit 0
  folder=$(python3 resolve_edit.py layer "$file")
elif [[ "$mode" == "Captions from Cuts.csv" ]]; then
  file=$(osascript -e 'POSIX path of (choose file with prompt "Choose the edited Cuts.csv beside Sources.fcpxml")') || exit 0
  folder=$(python3 resolve_edit.py captions "$file")
else
  source=$(osascript -e 'POSIX path of (choose folder with prompt "Choose the received project with shots.json and full sources")') || exit 0
  folder=$(python3 resolve_edit.py prepare "$source")
  open "$folder/Resolve.txt"
fi
open "$folder"
