"""Build a silent vertical rough cut from an ordered folder or JSON shot list."""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

effects = {
    "cut": "null",
    "fade": "fade=in:0:8",
    "pixel": "split[a][b];[b]scale=36:64,scale=1080:1920:flags=neighbor[p];[a][p]overlay=enable='lt(n,6)'",
    "tiles": "scale=540:960,split=4[a][b][c][d];[a][b]hstack[top];[c][d]hstack[bottom];[top][bottom]vstack",
    "slow": "setpts=2*PTS",
    "fast": "setpts=0.25*PTS"
}

def run(*args):
    subprocess.run(["ffmpeg","-loglevel","error","-nostdin",*args],check=True)

def build(folder, out, shots=None):
    plan = folder / "shots.json"
    if shots is None:
        shots = json.loads(plan.read_text()) if plan.exists() else [
        dict(file=p.name, effect="fade" if i == 0 else "cut", seconds=2)
        for i,p in enumerate(sorted(p for p in folder.iterdir()
            if p.suffix.lower() in {".jpg",".jpeg",".png",".mov",".mp4",".m4v"}))]
    if not shots:
        raise ValueError("No media found")
    out.mkdir(parents=True)
    root = ET.Element("fcpxml",version="1.9")
    add = ET.SubElement
    resources = add(root,"resources")
    add(resources,"format",id="r1",frameDuration="1/30s",width="1080",height="1920")
    event = add(add(root,"library"),"event",name="Reels")
    seq = add(add(event,"project",name=out.name),"sequence",format="r1",tcStart="0s",tcFormat="NDF")
    spine = add(seq,"spine")
    offset = 0
    concat = []
    for i,shot in enumerate(shots,2):
        src = (folder / shot["file"]).resolve()
        if src.parent != folder.resolve() or not src.is_file():
            raise ValueError(str(src))
        dst = out / f"shot-{i-1:03}.mp4"
        effect = shot.get("effect","cut")
        frames = round(30*float(shot.get("seconds",2)))
        start = float(shot.get("start",0))
        if not 1 <= frames <= 1800 or start < 0:
            raise ValueError(shot)
        opts = ["-loop","1","-framerate","30"] if src.suffix.lower() in (".jpg",".jpeg",".png") else ["-ss",str(start)]
        filters = ("setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,"
                   "crop=1080:1920,setsar=1,"+effects[effect]+",fps=30,format=yuv420p")
        run(*opts,"-i",str(src),"-an","-vf",filters,"-frames:v",str(frames),
            "-c:v","libx264","-preset","veryfast","-crf","17","-bf","0",str(dst))
        count = int(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
            "-show_entries","stream=nb_frames","-of","csv=p=0",str(dst)]))
        if count < 1: raise ValueError("No frames at requested start")
        duration = f"{count}/30s"
        ref = f"r{i}"
        asset = add(resources,"asset",id=ref,name=dst.name,start="0s",duration=duration,
                    hasVideo="1",format="r1")
        add(asset,"media-rep",kind="original-media",src=dst.resolve().as_uri())
        add(spine,"asset-clip",ref=ref,name=src.name,offset=f"{offset}/30s",start="0s",duration=duration)
        offset += count
        concat.append(f"file '{dst.name}'")
    seq.set("duration",f"{offset}/30s")
    (out/"shots.json").write_text(json.dumps(shots,indent=2))
    (out/"list.txt").write_text("\n".join(concat)+"\n")
    run("-f","concat","-safe","1","-i",str(out/"list.txt"),"-c","copy",str(out/"preview.mp4"))
    (out/"Reel.fcpxml").write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(root,encoding="utf-8"))

if __name__ == "__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))
