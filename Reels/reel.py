"""Build a silent vertical rough cut from an ordered folder or JSON shot list."""
import json
from fractions import Fraction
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

def fcptime(value):
    time = Fraction(value)
    return f"{time.numerator}/{time.denominator}s"


def original_timeline(root, sources):
    # Preserve the preview timeline separately. Only video references change.
    resources = root.find("resources")
    for asset, clip, (path, start, effect, frames) in zip(
            resources.findall("asset"), root.findall(".//asset-clip"), sources):
        if path.suffix.lower() in (".jpg", ".jpeg", ".png"):
            continue
        info = json.loads(subprocess.check_output([
            "ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        full = Fraction(video.get("duration") or info["format"]["duration"])
        rate = video.get("r_frame_rate","0/0")
        fps = Fraction(rate) if rate not in ("0/0","0/1") else Fraction(30)
        # Sequence boundaries use 30 fps. Keep the precise source selection in shots.json.
        point = Fraction(round(Fraction(str(start))*fps),1)/fps
        speed = {"slow":Fraction(1,2), "fast":Fraction(4)}.get(effect,Fraction(1))
        used = Fraction(frames,30)*speed
        point = max(Fraction(0), min(point,full-used))
        fmt = "fmt"+asset.get("id")
        ET.SubElement(resources,"format",id=fmt,frameDuration=fcptime(1/fps),
                      width=str(video["width"]),height=str(video["height"]))
        asset.attrib.update(name=path.name,format=fmt,duration=fcptime(full))
        audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
        if audio:
            asset.attrib.update(hasAudio="1",audioSources=str(len(audio)),
                                audioChannels=str(sum(s.get("channels",1) for s in audio)))
        asset.find("media-rep").set("src",path.as_uri())
        clip.set("start",fcptime(point))
        if speed != 1:
            mapping = ET.SubElement(clip,"timeMap")
            for local,source in [(point,point),(point+Fraction(frames,30),point+used)]:
                ET.SubElement(mapping,"timept",time=fcptime(local),value=fcptime(source),interp="linear")
        ET.SubElement(clip,"adjust-conform",type="fill")


def annotate(root, folder, shots, out):
    """Associate phone notes by approved file, even after a Mac reorder."""
    files = [folder / name for name in ("directions.json","shots.json")]
    if any(p.is_symlink() or not p.is_file() or p.stat().st_size > 65536 for p in files):
        return
    try:
        cues, approved = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    except (ValueError, OSError):
        return
    if not isinstance(cues,list) or not isinstance(approved,list):
        return
    notes = {}
    for cue in cues:
        if not isinstance(cue,dict):
            continue
        index, hint = cue.get("shot"), cue.get("suggestion")
        if type(index) is not int or not 1 <= index <= len(approved):
            continue
        if not isinstance(hint,str) or not hint.isprintable() or not 0 < len(hint) <= 80:
            continue
        saved = approved[index-1]
        if isinstance(saved,dict) and isinstance(saved.get("file"),str):
            notes[saved["file"]] = hint
    lines = []
    for i, (clip, shot) in enumerate(zip(root.findall(".//asset-clip"), shots),1):
        hint = notes.get(shot["file"])
        if hint and hint != "Cut":
            ET.SubElement(clip, "marker",start=clip.get("start"),duration="1/30s",value=hint)
            at = float(Fraction(clip.get("offset")[:-1]))
            lines.append(f"{at:07.2f}s  Shot {i:02}  {hint}")
    if lines:
        (out/"Directions.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def build(folder, out, shots=None, progress=None):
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
    sources = []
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
        sources.append((src,start,effect,count))
        offset += count
        if progress:
            progress(len(sources),len(shots))
        concat.append(f"file '{dst.name}'")
    seq.set("duration",f"{offset}/30s")
    (out/"shots.json").write_text(json.dumps(shots,indent=2))
    (out/"list.txt").write_text("\n".join(concat)+"\n")
    run("-f","concat","-safe","1","-i",str(out/"list.txt"),"-c","copy",str(out/"preview.mp4"))
    header = b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
    (out/"Preview.fcpxml").write_bytes(header+ET.tostring(root,encoding="utf-8"))
    original_timeline(root,sources)
    annotate(root,folder,shots,out)
    (out/"Reel.fcpxml").write_bytes(header+ET.tostring(root,encoding="utf-8"))
    from resolve_edit import prepare
    prepare(root,sources,out)

if __name__ == "__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))
