#!/bin/bash
# Run only on an ephemeral hosted macOS runner with no personal Photos library.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]] || exit 2
device=$(xcrun simctl list devices available -j | python3 -c '
import json,sys
for version, devices in sorted(json.load(sys.stdin)["devices"].items()):
    if "iOS-" in version and int(version.split("iOS-")[1].split("-")[0]) >= 18:
        for d in sorted(devices,key=lambda x: "Pro" in x["name"]):
            if d["name"].startswith("iPhone"):
                print(d["udid"])
                sys.exit()
sys.exit("No available iPhone simulator")')
app=$(find Reels/build -name ReelDirector.app -type d | head -1)
test -d "$app"
echo "Booting $device"
xcrun simctl bootstatus "$device" -b
id=com.prodataman.reeldirector
xcrun simctl install "$device" "$app"
xcrun simctl privacy "$device" grant photos "$id"
python3 - <<'PY'
import zlib,struct
def integer(n):
    return struct.pack(">I",n)
def chunk(k,d):
    return integer(len(d))+k+d+integer(zlib.crc32(k+d))
for i in range(3):
    data = b"".join(b"\0"+bytes((x+y+i*90)%256 for x in range(480)) for y in range(240))
    png = b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",integer(160)+integer(240)+bytes([8,2,0,0,0]))+chunk(b"IDAT",zlib.compress(data))+chunk(b"IEND",b"")
    open(f"/tmp/synthetic{i}.png","wb").write(png)
PY
xcrun simctl addmedia "$device" /tmp/synthetic{0,1,2}.png
xcrun simctl launch --stdout=/tmp/reel-out.log --stderr=/tmp/reel-err.log "$device" "$id" --test-reel-scan
root=$(xcrun simctl get_app_container "$device" "$id" data)
echo "Waiting for the scan in $root"
for _ in {1..120}; do
  if [[ -f "$root/Documents/progress.txt" ]]; then cat "$root/Documents/progress.txt"; echo; fi
  if [[ -f "$root/Documents/scan-check.txt" ]]; then
    cat "$root/Documents/scan-check.txt"
    grep -q '^PASS' "$root/Documents/scan-check.txt"
    exit 0
  fi
  sleep 2
done
echo "Timed out waiting for the simulator scan"
tail -30 /tmp/reel-*.log || true
find "$root" -name "scan-check.txt" || true
exit 1
