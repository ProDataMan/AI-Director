import hashlib
import json
from pathlib import Path
import socket
import ssl
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

import linux_peer as peer
from studio import enqueue, drain
from reel import run


class Studio(unittest.TestCase):
    def test_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run('-f','lavfi','-i','color=red:s=180x320','-frames:v','1',str(root/'001.jpg'))
            plan = root/'shots.json'
            plan.write_text('[{"file":"001.jpg","seconds":0.4}]')
            job = enqueue(root,root,'travel')
            plan.write_text('[]')
            self.assertEqual(drain(root),0)
            result = json.loads(job.with_suffix('.done').read_text())['result']
            self.assertTrue((root/'Edits'/result['id']/'Social.mp4').is_file())
            self.assertEqual(drain(root),0)
            self.assertEqual(len(list((root/'Edits').iterdir())),1)


@unittest.skipUnless(getattr(ssl,'HAS_PSK',False),'Python 3.13 TLS PSK required')
class Peer(unittest.TestCase):
    def exchange(self,handler,client,wrong=False):
        key = bytes(range(16))
        with socket.create_server(('127.0.0.1',0)) as listener, ThreadPoolExecutor(1) as pool:
            listener.settimeout(5)
            def server():
                conn,_ = listener.accept()
                conn.settimeout(5)
                with peer.context(key).wrap_socket(conn,server_side=True) as s:
                    peer.authenticate(s,key)
                    return handler(s)
            task = pool.submit(server)
            with socket.create_connection(listener.getsockname(),timeout=5) as conn:
                with peer.context(bytes(16) if wrong else key,False).wrap_socket(conn) as s:
                    peer.authenticate(s,key,False)
                    client(s)
            return task.result()

    def test_bad_key(self):
        with self.assertRaises(ssl.SSLError):
            self.exchange(lambda s:None,lambda s:None,True)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = b'V'*(peer.BLOCK+23)
            files = {'001.mov':data,'shots.json':b'[{"file":"001.mov","start":2,"seconds":1}]'}
            items = [dict(name=k,size=len(v),digest=hashlib.sha256(v).hexdigest()) for k,v in files.items()]
            (root/'.cache').mkdir()
            (root/'.cache'/items[0]['digest']).write_bytes(data[:peer.BLOCK])
            def upload(s):
                peer.send(s,items)
                for i,v in enumerate(files.values()):
                    offset = peer.receive(s)
                    self.assertEqual(offset,0 if i else peer.BLOCK)
                    s.sendall(v[offset:])
                self.assertEqual(peer.receive(s),'saved')
            target = self.exchange(lambda s:peer.accept(s,root),upload)
            self.assertEqual((target/'001.mov').read_bytes(),data)
            def download(s):
                peer.send(s,'return-v1')
                meta = peer.receive(s)
                self.assertEqual(meta['digest'],items[0]['digest'])
                peer.send(s,peer.BLOCK)
                self.assertEqual(peer.read(s,23),data[-23:])
                peer.send(s,'verified')
            self.exchange(lambda s:peer.offer(s,target/'001.mov'),download)
            items[0]['name']='../001.mov'
            with self.assertRaises(ValueError):
                self.exchange(lambda s:peer.accept(s,root),lambda s:peer.send(s,items))


class Intermediates(unittest.TestCase):
    def test_full_handles(self):
        from linux_resolve import convert
        from phone_export import probe
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            movie = base/'camera.mov'
            run('-f','lavfi','-i','testsrc2=s=640x360:r=30:d=2','-f','lavfi','-i','sine=duration=2',
                '-c:v','libx264','-c:a','aac',str(movie))
            before = movie.read_bytes()
            (base/'shots.json').write_text('[{"file":"camera.mov","start":0.5,"seconds":1}]')
            result = convert(base,base)
            video,sound = probe(result/'001.mov')
            self.assertTrue(sound)
            self.assertEqual(video['codec_name'],'dnxhd')
            self.assertAlmostEqual(float(video['duration']),2,places=2)
            self.assertEqual(json.loads((result/'shots.json').read_text())[0]['start'],.5)
            self.assertEqual(movie.read_bytes(),before)


class Laptop(unittest.TestCase):
    def test_restart_without_network(self):
        from unittest.mock import patch
        from studio import laptop
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            queue = base/'Queue'
            queue.mkdir()
            spec = dict(folder=tmp,shots=[],look='travel')
            for name in ['old.running','other.pending']:
                (queue/name).write_text(json.dumps(spec))
            with patch('studio.execute',return_value={'id':'demo'}) as render:
                drain(base,queue/'other.pending')
                self.assertTrue((queue/'old.running').exists())
                with patch('linux_peer.serve') as network, patch('builtins.input',side_effect=['2','4']):
                    laptop(base)
                    network.assert_not_called()
                self.assertEqual(render.call_count,2)
                self.assertTrue((queue/'old.done').exists())
