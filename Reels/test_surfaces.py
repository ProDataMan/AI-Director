import unittest
from surfaces import follow
from planes import expand


def sample(x=.1,light=85,confidence=.95):
    return dict(luma=[light]*256,candidates=[] if x is None else [
        dict(quad=[x,.1,x+.45,.12,x+.44,.36,x,.4],confidence=confidence)])


class SurfaceTests(unittest.TestCase):
    def test_motion_and_short_occlusion(self):
        samples = [sample(.1+i*.01) for i in range(12)]
        samples[4:6] = [sample(None),sample(None)]
        samples[7]['candidates'] += sample(.47)['candidates']
        frames = expand(follow(samples),12)
        for i,quad in enumerate(frames):
            self.assertAlmostEqual(quad[0],.1+i*.01)

    def test_reject_unreliable_geometry(self):
        for sequence in [[sample(None)], [sample(confidence=.2)], [sample(),sample(light=230)],
                         [sample()]+[sample(None)]*3+[sample()], [sample(),sample(.43)]]:
            with self.assertRaises(ValueError):
                follow(sequence)

    def test_pick_and_reacquire(self):
        samples = [sample(.1+.006*i) for i in range(30)]
        for i,item in enumerate(samples):
            if 8<=i<13:
                item['candidates'] = []
            item['candidates'].insert(0,sample(.52)['candidates'][0])
        frames = expand(follow(samples,1),30)
        self.assertAlmostEqual(frames[10][0],.16)
        self.assertAlmostEqual(frames[-1][0],.274)
        samples[13]['candidates'].pop()
        with self.assertRaises(ValueError):
            follow(samples,1)

    def test_preview_http(self):
        import tempfile
        from pathlib import Path
        from queue import Queue
        from concurrent.futures import ThreadPoolExecutor
        from urllib.request import Request, urlopen
        from urllib.error import HTTPError
        from surface_picker import choose
        with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as pool:
            folder = Path(tmp)
            (folder/'001.png').write_bytes(b'preview')
            urls = Queue()
            future = pool.submit(choose,folder,[sample()],urls.put)
            url = urls.get(timeout=5)
            origin = url.rsplit('/',2)[0]
            def post(value,host=origin):
                return urlopen(Request(url+value,data=b'',headers={'Origin':host}),timeout=3)
            try:
                self.assertIn(b'Choose a surface',urlopen(url).read())
                self.assertEqual(urlopen(url+'0').read(),b'preview')
                for value,host in [('0','http://invalid'),('8',origin)]:
                    with self.assertRaises(HTTPError):
                        post(value,host)
                post('0')
                self.assertEqual(future.result(timeout=3)[0],0)
            finally:
                if not future.done():
                    post('cancel')
