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
                return json.load(response)

        with tempfile.TemporaryDirectory() as folder:
            run("-f","lavfi","-i","testsrc2=s=180x320:r=30:d=3",folder+"/video.mov")
            with subprocess.Popen([sys.executable,"director.py",folder,folder,"serve"],
                                  stdout=subprocess.PIPE) as server:
                try:
                    self.assertIn(b"Open",server.stdout.readline())
                    with client.urlopen(base) as page:
                        self.assertIn(b"Shape your rough cut",page.read())
                    plan = post("recommend",{})
                    result = post("render",plan)
                    self.assertTrue((Path(folder)/result["id"]/result["preview"]).exists())
                    for body,origin,status in [({},base,400),(plan,"https://example.org",403)]:
                        with self.assertRaises(HTTPError) as error:
                            post("render",body,origin)
                        self.assertEqual(error.exception.code,status)
                finally:
                    server.terminate()
