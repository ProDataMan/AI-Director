import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from director import execute
from reel import run


class Contract(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run("-f","lavfi","-i","testsrc2=s=180x320:r=30:d=3",str(root/"video.mov"))
            run("-f","lavfi","-i","color=black:s=180x320","-frames:v","1",str(root/"a.jpg"))
            (root/"b.jpg").write_bytes((root/"a.jpg").read_bytes())
            plan = execute(root,root,"recommend",{})
            self.assertEqual([s["file"] for s in plan["shots"]],["video.mov","a.jpg"])
            plan["shots"].reverse()
            result = execute(root,root,"render",plan)
            out = root/result["id"]
            self.assertTrue((out/result["timeline"]).exists())
            self.assertEqual(json.loads((out/"shots.json").read_text()),plan["shots"])
            self.assertEqual(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                "stream=nb_frames","-of","csv=p=0",str(out/result["preview"])]).strip(),b"120")
            for bad in [{"file":"../a.jpg"},{"file":"a.jpg","seconds":-1},
                        {"file":"a.jpg","effect":"unknown"}]:
                with self.assertRaises(ValueError):
                    execute(root,root,"render",{"shots":[bad]})
