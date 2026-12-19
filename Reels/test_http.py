import json
import subprocess
import sys
import tempfile
import unittest
import urllib.request as client
from urllib.error import HTTPError
from pathlib import Path
from reel import run


class HTTPContract(unittest.TestCase):
    def test_http(self):
        base = "http://127.0.0.1:8765"

        def post(action, data, origin=base):
            request = client.Request(base+"/v1/"+action,json.dumps(data).encode(),
                                     {"Origin":origin,"Content-Type":"application/json"})
            with client.urlopen(request, timeout=30) as response:
                if action == "thumbnail":
                    self.assertEqual(response.headers["Content-Type"], "image/jpeg")
                    return response.read()
                return json.load(response)

        with tempfile.TemporaryDirectory() as folder:
            run("-f","lavfi","-i","testsrc2=s=180x320:r=30:d=3",folder+"/video.mov")
            with subprocess.Popen([sys.executable,"director.py",folder,folder,"serve"],
                                  stdout=subprocess.PIPE) as server:
                try:
                    self.assertIn(b"Open",server.stdout.readline())
                    with client.urlopen(base) as page:
                        self.assertIn(b"Create three storyboards",page.read())
                    frame = post("thumbnail", {"file":"video.mov"})
                    self.assertTrue(frame.startswith(b"\xff\xd8"))
                    self.assertNotEqual(frame, post("thumbnail", {"file":"video.mov","start":1}))
                    run("-f","lavfi","-i","color=red:s=320x180","-frames:v","1",folder+"/photo.jpg")
                    self.assertTrue(post("thumbnail", {"file":"photo.jpg"}).endswith(b"\xff\xd9"))
                    Path(folder, "note.txt").write_text("ignore")
                    Path(folder, "alias.mov").symlink_to("video.mov")
                    for bad in ["../video.mov","alias.mov","note.txt","missing.jpg"]:
                        for action, body in [("thumbnail",{"file":bad}),("restore",{"shots":[{"file":bad}]})]:
                            with self.assertRaises(HTTPError) as err:
                                post(action,body)
                            self.assertEqual(err.exception.code,400)
                    for start in [-1, 4, 86401, True, "1"]:
                        with self.assertRaises(HTTPError) as err:
                            post("thumbnail",{"file":"video.mov","start":start})
                        self.assertEqual(err.exception.code,400)
                    saved = [{"file":"photo.jpg"},{"file":"video.mov","start":1},{"file":"photo.jpg"}]
                    restored = post("restore",{"shots":saved})
                    self.assertEqual([s["file"] for s in restored["shots"]], [s["file"] for s in saved])
                    self.assertEqual(restored["shots"][1]["start"],1)
                    self.assertEqual(restored["shots"][0]["seconds"],2)
                    self.assertFalse(post("handoff",{})["available"])
                    manifest = Path(folder,"shots.json")
                    manifest.write_text(json.dumps([{"file":"photo.jpg","seconds":3.5},
                                                    {"file":"video.mov","seconds":1.25,"start":0}]))
                    phone = post("handoff",{})
                    self.assertTrue(phone["available"])
                    self.assertEqual([(x["file"],x["seconds"]) for x in phone["shots"]],
                                     [("photo.jpg",3.5),("video.mov",1.25)])
                    manifest.write_text('[{"file":"missing.mov"}]')
                    with self.assertRaises(HTTPError):
                        post("handoff",{})
                    manifest.unlink()
                    plan = post("recommend",{})
                    self.assertEqual(len(post("stories",{})["stories"]),3)
                    result = post("render",plan)
                    url = base+"/v1/preview/"+result["id"]
                    with client.urlopen(client.Request(url,headers={"Range":"bytes=0-15"})) as response:
                        self.assertEqual(response.status,206)
                        self.assertEqual(response.read()[4:8], b"ftyp")
                    with self.assertRaises(HTTPError):
                        client.urlopen(base+"/v1/preview/"+"0"*32)
                    self.assertTrue((Path(folder)/result["id"]/result["preview"]).exists())
                    for body,origin,status in [({},base,400),(plan,"https://example.org",403)]:
                        with self.assertRaises(HTTPError) as error:
                            post("render",body,origin)
                        self.assertEqual(error.exception.code,status)
                finally:
                    server.terminate()
