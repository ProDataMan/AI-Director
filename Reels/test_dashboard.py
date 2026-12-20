import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import portable
from reel import run

URL = 'http://127.0.0.1:8765'


def request(path, data=None, **headers):
    body = None if data is None else json.dumps(data).encode()
    headers.setdefault('Origin',URL)
    headers['Content-Type'] = 'application/json'
    with urlopen(Request(URL+path,body,headers),timeout=15) as response:
        content = response.read()
        if response.headers.get_content_type()=='application/json':
            return json.loads(content)
        return content


def fixture(base):
    folder = base/'Inbox'/'Reel-private'
    folder.mkdir(parents=True)
    run('-f','lavfi','-i','testsrc2=s=180x320:r=30:d=2','-f','lavfi','-i','sine=duration=2',
        '-c:v','libx264','-c:a','aac',str(folder/'001.mov'))
    (folder/'shots.json').write_text(json.dumps([dict(file='001.mov',start=x,seconds=.4)
                                                 for x in (.2,1)]))
    return folder


def launch(base):
    return subprocess.Popen([sys.executable,'dashboard.py','--headless','--root',str(base)],
                            stdout=subprocess.PIPE)


class Dashboard(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = fixture(base)
            original = (folder/'001.mov').read_bytes()
            job, = portable.submit(base/'Portable',folder,['travel'],True)
            with launch(base) as server:
                try:
                    self.assertIn(b'Open',server.stdout.readline())
                    self.assertIn(b'Render queue',request('/'))
                    self.assertEqual(request("/desk/interpret",dict(brief="vivid, fade"))["grade"],"vivid")
                    project, = request('/desk/projects')
                    key = project['id']
                    self.assertTrue(request('/desk/poster/'+key).startswith(b'\xff\xd8'))
                    plan = request('/v1/handoff',{},**{'X-Project':key})
                    self.assertEqual([s['start'] for s in plan['shots']],[.2,1])
                    pair = '/desk/pair'
                    self.assertEqual(request(pair,dict(action='status')),{'phase':'idle'})
                    self.assertIn('addresses',request(pair,dict(action='options')))
                    with self.assertRaises(HTTPError) as blocked:
                        request(pair,dict(action='receive'),Origin='https://example.org')
                    self.assertEqual(blocked.exception.code,403)
                    self.assertNotIn('key',request('/desk/status'))
                    action = '/desk/action'
                    with self.assertRaises(HTTPError) as denied:
                        request(action,dict(action='resume'),Origin='https://example.org')
                    self.assertEqual(denied.exception.code,403)
                    request(action,dict(action='cancel',id=job))
                    self.assertEqual(request('/desk/status')['jobs'][0]['state'],'cancelled')
                    request(action,dict(action='retry',id=job))
                    request(action,dict(action='render',project=key,looks=['travel','food'],audio=True,workers=2))
                    for _ in range(600):
                        state = request('/desk/status')
                        if not state['busy']:
                            break
                        time.sleep(.2)
                    self.assertEqual([j['state'] for j in state['jobs']],['done','done'])
                    for j in state['jobs']:
                        token = j['media']
                        self.assertEqual(request('/v1/social/'+token,Range='bytes=4-7'),b'ftyp')
                        self.assertTrue(request('/v1/cover/'+token).startswith(b'\xff\xd8'))
                        codecs = subprocess.check_output(['ffprobe','-v','error','-show_entries',
                            'stream=codec_name','-of','csv=p=0',str(base/'Portable'/token/'Social.mp4')])
                        self.assertIn(b'aac',codecs)
                        self.assertIn(b'h264',codecs)
                    self.assertEqual(original,(folder/'001.mov').read_bytes())
                    refs = base/'References'
                    (refs/'sample.mov').write_bytes(original)
                    (refs/'ignore.mov').symlink_to(folder/'001.mov')
                    library = request('/desk/library')
                    self.assertEqual(list(library['References'].values()),['sample.mov'])
                    with self.assertRaises(HTTPError):
                        request(action,dict(action='style',project=key,reference='../sample.mov'))
                    request(action,dict(action='style',project=key,reference=next(iter(library['References']))))
                    for _ in range(300):
                        state = request('/desk/status')
                        if not state['busy']:
                            break
                        time.sleep(.2)
                    styled = state['jobs'][0]
                    self.assertEqual(styled['look'],'styled')
                    self.assertTrue((refs/(styled['media']+'.json')).is_file())
                    self.assertEqual(request('/v1/social/'+styled['media'],Range='bytes=4-7'),b'ftyp')
                    report = json.dumps(request('/desk/report'))
                    for sensitive in (job,key,tmp,'private',token):
                        self.assertNotIn(sensitive,report)
                finally:
                    server.terminate()
