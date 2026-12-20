"""Run the real Swift transfer client against the portable service on a hosted Mac."""
import base64
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import linux_peer as peer

with tempfile.TemporaryDirectory() as tmp, socket.create_server(('::1',0),family=socket.AF_INET6) as listener:
    listener.settimeout(15)
    key = secrets.token_bytes(16)
    ctx = peer.context(key)
    proc = subprocess.Popen(['/tmp/check-linux',str(listener.getsockname()[1])],stdin=subprocess.PIPE)
    try:
        proc.stdin.write(base64.b64encode(key)+b'\n')
        proc.stdin.close()
        for i in range(3):
            conn,_ = listener.accept()
            conn.settimeout(15)
            with conn,ctx.wrap_socket(conn,server_side=True) as stream:
                peer.authenticate(stream,key)
                if i==0:
                    folder = peer.accept(stream,Path(tmp))
                    assert (folder/"reference.bin").read_bytes()==b"reference"
                    assert (folder/"brief.json").is_file()
                elif i==1:
                    peer.offer(stream,folder/'001.mov')
                else:
                    second = folder/'second.mp4'
                    second.write_bytes(b'B'*100)
                    peer.offer(stream,{'travel':folder/'001.mov','food':second})
        assert proc.wait(timeout=15)==0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
