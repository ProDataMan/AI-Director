"""Create a disposable, offline two-camera Resolve handoff with known handles."""
import json
import tempfile
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from director import execute
from reel import run


def make_fixture(parent):
    parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="Handle test ",dir=parent))
    cuts = []
    for i, (fps, start, pattern) in enumerate([(30,1,"testsrc2"),(60,2,"smptebars")],1):
        path = folder/f"Camera {i}.mov"
        run("-f","lavfi","-i",f"{pattern}=s=360x640:r={fps}:d=6",
            "-f","lavfi","-i",f"sine=frequency={220*i}:duration=6",
            "-vf",f"drawbox=y=0:w=iw:h=100:color=red:t=fill:enable='lt(t,{start})',"
                  f"drawbox=y=540:w=iw:h=100:color=blue:t=fill:enable='gte(t,{start+2})'",
            "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(path))
        cuts.append(dict(file=path.name,start=start,seconds=2,effect="cut"))
    (folder/"shots.json").write_text(json.dumps(cuts,indent=2))
    plan = execute(folder,folder,"handoff",{})
    result = execute(folder,folder,"render",plan)
    output = folder/result["id"]
    tree = ET.parse(output/result["timeline"])
    clips = tree.findall(".//asset-clip")
    assets = {a.get("id"):a for a in tree.findall(".//asset")}
    assert len(clips) == 2
    for i,(clip,cut) in enumerate(zip(clips,cuts)):
        asset = assets[clip.get("ref")]
        assert asset.find("media-rep").get("src") == (folder/cut["file"]).resolve().as_uri()
        start, duration, offset = [Fraction(clip.get(k)[:-1]) for k in ("start","duration","offset")]
        assert (start,duration,offset) == (cut["start"],2,2*i)
        assert start >= 1 and Fraction(asset.get("duration")[:-1])-start-duration >= 1
        assert asset.get("hasAudio") == "1"
    run("-i",str(output/result["preview"]),"-f","null","-")
    (output/"CHECK.txt").write_text(
        "Import Reel.fcpxml in Resolve Free. Keep this folder and its parent together.\n"
        "Expect a four-second vertical timeline with two cuts of two seconds each.\n"
        "Source 1 has one second before and three after. Source 2 has two seconds on either side.\n"
        "Also compare Sources.fcpxml and Dissolves.fcpxml. Expect one dissolve at the two-second cut.\n"
        "Try a centered 12-frame dissolve. Extend the shots in a duplicate timeline.\n"
        "The extra head frames have a red top bar. Tail frames have a blue bottom bar.\n"
        "The original clips include different tones. The rendered preview is silent.\n")
    return output


if __name__ == "__main__":
    print(make_fixture(Path.home()/"Movies"/"AI Director"))
