import base64
import hashlib
import os
from pathlib import Path
import socket
import ssl
import tempfile
import time
import unittest
from unittest.mock import patch

import linux_peer as peer
from dashboard import Workspace
from test_dashboard import fixture

# Exercise production TLS and helper subprocesses without a real LAN or mDNS.
LOOPBACK = """
import socket, sys, pairing
create = socket.create_server
socket.create_server = lambda addr: create(('127.0.0.1',0))
sys.argv = sys.argv[1:]
pairing.helper()
"""


@unittest.skipUnless(getattr(ssl,'HAS_PSK',False),'Needs TLS PSK')
class Transfers(unittest.TestCase):
    @patch('pairing.MAC',False)
    @patch('pairing.addresses',return_value=['192.168.1.2'])
    def test_sessions(self,_):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = fixture(root)
            desk = Workspace(root)
            pair = desk.pairing
            port = root/'port'
            ad = root/'avahi-publish-service'
            ad.write_text('#!/bin/sh\necho "$3" > "$TEST_PORT"\nexec sleep 90\n')
            ad.chmod(0o700)
            original = pair.command
            def command(args,env=None,listener=False):
                if listener:
                    args = [args[0],'-c',LOOPBACK,*args[1:]]
                    env = dict(os.environ,TEST_PORT=str(port),PATH=tmp+':'+os.environ['PATH'])
                original(args,env,listener)
            pair.command = command
            def start(action):
                port.unlink(missing_ok=True)
                pair.handle(dict(action=action,address='192.168.1.2',media='a'*32))
                for _ in range(400):
                    state = pair.handle(dict(action='status'))
                    if state['phase']=='ready' and port.exists() and port.read_text().strip():
                        return base64.b64decode(state['key'])
                    time.sleep(.025)
                self.fail(state['phase'])
            def connect(key):
                conn = socket.create_connection(('127.0.0.1',int(port.read_text())),timeout=5)
                s = peer.context(key,False).wrap_socket(conn)
                peer.authenticate(s,key,False)
                return s
            def finished(phase):
                pair.thread.join(5)
                self.assertEqual(pair.handle(dict(action='status')),dict(phase=phase))
            try:
                first = start('receive')
                with self.assertRaises(ValueError):
                    pair.handle(dict(action='receive'))
                pair.handle(dict(action='stop'))
                finished('cancelled')
                key = start('receive')
                self.assertNotEqual(first,key)
                files = {f.name:f.read_bytes() for f in src.iterdir()}
                with connect(key) as s:
                    peer.send(s,[dict(name=k,size=len(v),digest=hashlib.sha256(v).hexdigest())
                                 for k,v in files.items()])
                    for data in files.values():
                        s.sendall(data[peer.receive(s):])
                    self.assertEqual(peer.receive(s),'saved')
                finished('received')
                self.assertEqual(len(desk.projects()),2)
                with patch.object(desk,'output',return_value=src):
                    (src/'Social.mp4').write_bytes(files['001.mov'])
                    key = start('return')
                    with connect(key) as s:
                        peer.send(s,'return-v1')
                        meta = peer.receive(s)
                        peer.send(s,0)
                        data = peer.read(s,meta['size'])
                        self.assertEqual(hashlib.sha256(data).hexdigest(),meta['digest'])
                        peer.send(s,'verified')
                    finished('delivered')
            finally:
                pair.close()
                if pair.thread:
                    pair.thread.join(5)
