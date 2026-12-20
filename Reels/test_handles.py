import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET

from director import execute
from reel import run


class Handles(unittest.TestCase):
    def test_full_video_with_audio_and_two_ranges(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root/"full clip.mov"
            run("-f","lavfi","-i","testsrc2=s=180x320:r=60:d=6",
                "-f","lavfi","-i","sine=duration=6","-c:v","libx264","-c:a","aac",str(source))
            original = source.read_bytes()
            shots = [dict(file=source.name,start=1.5,seconds=2,effect="cut"),
                     dict(file=source.name,start=4,seconds=1,effect="cut")]
            (root/"shots.json").write_text(json.dumps(shots))
            plan = execute(root,root,"handoff",{})
            out = root/execute(root,root,"render",plan)["id"]
            timeline = ET.parse(out/"Reel.fcpxml")
            preview = ET.parse(out/"Preview.fcpxml")
            self.assertEqual(source.read_bytes(),original)
            self.assertEqual(json.loads((out/"shots.json").read_text()),shots)
            self.assertEqual(timeline.find(".//sequence").get("duration"),"90/30s")
            self.assertEqual(len(timeline.findall(".//asset-clip")),2)
            for asset in timeline.findall(".//asset"):
                self.assertEqual(asset.find("media-rep").get("src"),source.as_uri())
                self.assertEqual(asset.get("hasAudio"),"1")
                self.assertEqual(Fraction(asset.get("duration")[:-1]),6)
            for clip,shot in zip(timeline.findall(".//asset-clip"),shots):
                point = Fraction(clip.get("start")[:-1])
                length = Fraction(clip.get("duration")[:-1])
                self.assertEqual(point,shot["start"])
                self.assertEqual(length,shot["seconds"])
                self.assertGreater(6-point-length,0)
            self.assertEqual(preview.find(".//media-rep").get("src"),(out/"shot-001.mp4").as_uri())
