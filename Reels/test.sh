#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ffmpeg -loglevel error -f lavfi -i testsrc2=s=180x320:r=60:d=3 "$tmp/source.mov"
ffmpeg -loglevel error -i "$tmp/source.mov" -frames:v 1 "$tmp/photo.jpg"
python3 - "$tmp" <<'PY'
from reel import *
folder = Path(sys.argv[1])
shots = [dict(file="photo.jpg" if e=="fade" else "source.mov",effect=e,start=0.1,seconds=0.5) for e in effects]
(folder/"shots.json").write_text(json.dumps(shots))
out = folder/"test & reel"
build(folder,out)
tree = ET.parse(out/"Reel.fcpxml")
assert [x.get("offset") for x in tree.findall(".//asset-clip")] == [f"{15*i}/30s" for i in range(6)]
assert tree.find(".//sequence").get("duration") == "90/30s"
run("-i",str(out/"preview.mp4"),"-f","null","-")
print("Six edits, 90 frames, preview decoded")
PY
