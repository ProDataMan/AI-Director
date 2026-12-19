import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from director import execute, sample
from reel import run
from stories import stories, LocalLabels


class StoryTests(unittest.TestCase):
    def test_ranking(self):
        detail = bytes([30,220]*288)
        inputs = [("a.mov",5,[(0,detail)]),("b.mov",5,[(0,bytes([80]*576)),(1,bytes([160]*576))]),
                  ("c.jpg",2,[(0,bytes([120]*576))])]
        choices = stories(inputs,LocalLabels({"c.jpg":["SUSHI"]}))
        self.assertEqual([c["shots"][0]["file"] for c in choices],["a.mov","b.mov","c.jpg"])
        self.assertEqual(stories([],LocalLabels({}))[0]["shots"],[])
        many = [(f"{i}.jpg",2,[(0,bytes([i*10]*576))]) for i in range(25)]
        for choice in stories(many,LocalLabels({})):
            self.assertLessEqual(sum(x["seconds"] for x in choice["shots"]),30.001)

    def test_provider_fallback(self):
        with tempfile.TemporaryDirectory() as tmp, patch("platform.system",return_value="Linux"):
            result = execute(Path(tmp),Path(tmp),"stories",{"vision":True})
            self.assertIn("macOS",result["providerNote"])
            self.assertEqual(len(result["stories"]),3)

    def test_one_scan_three_cuts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            run("-f","lavfi","-i","testsrc2=s=180x320:r=30:d=3",folder+"/1.mov")
            run("-f","lavfi","-i","color=red:s=180x320","-frames:v","1",folder+"/2.jpg")
            with patch("director.sample",wraps=sample) as wrapped:
                data = execute(root,root,"stories",{})
                self.assertEqual(wrapped.call_count,2)
            plans = data["stories"]
            self.assertEqual(len(plans),3)
            plans[0]["shots"][0]["seconds"] = 0.5
            self.assertEqual(plans[1]["shots"][0]["seconds"],1.2)
            for plan in plans:
                result = execute(root,root,"render",plan)
                output = root/result["id"]
                self.assertTrue((output/result["timeline"]).is_file())
                run("-i",str(output/result["preview"]),"-f","null","-")
