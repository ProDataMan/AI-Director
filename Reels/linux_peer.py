"""Foreground Linux adapter for Nearby.swift. Requires Python 3.13 with TLS PSK."""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

BLOCK = 1024**2
IDENTITY = 'ReelDirector-v1'


def require(ok):
    if not ok:
        raise ValueError('Invalid transfer')


def context(key, server=True):
    if not getattr(ssl, 'HAS_PSK', False):
        raise RuntimeError('Use Python 3.13+ built with OpenSSL PSK support')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.options |= ssl.OP_NO_TICKET
    ctx.set_ciphers('PSK-AES128-GCM-SHA256')
    if server:
        ctx.set_psk_server_callback(lambda name: key if name == IDENTITY else b'')
    else:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE  # PSK-only client for loopback tests
        ctx.set_psk_client_callback(lambda hint: (IDENTITY,key))
    return ctx


def read(s,n):
    buf = bytearray()
    while len(buf)<n:
        chunk = s.recv(n-len(buf))
        if not chunk:
            raise EOFError
        buf.extend(chunk)
    return bytes(buf)


def send(s,obj):
    data = json.dumps(obj).encode()
    s.sendall(len(data).to_bytes(4,'big')+data)


def receive(s):
    n = int.from_bytes(read(s,4),'big')
    require(0<n<=65536)
    return json.loads(read(s,n))


def authenticate(s,key,server=True):
    # RFC 5869, one SHA-256 block, matching Nearby.swift.
    prk = hmac.digest(bytes(32),key,'sha256')
    session = hmac.digest(prk,b'ReelDirector-v1-session\x01','sha256')
    nonce = secrets.token_bytes(32)
    s.sendall(nonce)
    peer = read(s,32)
    transcript = peer+nonce if server else nonce+peer
    def proof(role):
        return hmac.digest(session,bytes([int(role)])+transcript,'sha256')
    s.sendall(proof(server))
    require(hmac.compare_digest(read(s,32),proof(not server)))


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def accept(s,root):
    from director import execute
    items = receive(s)
    require(isinstance(items,list) and 2<=len(items)<=29)
    names = set()
    for item in items:
        require(isinstance(item,dict))
        name,size,sha = (item.get(k) for k in ('name','size','digest'))
        require(isinstance(name,str) and name not in names and type(size) is int and size>0)
        require(isinstance(sha,str) and re.fullmatch('[0-9a-f]{64}',sha))
        if name in ('shots.json','directions.json','brief.json'):
            require(size<=65536)
        else:
            require((name=='reference.bin' or re.fullmatch(r'(00[1-9]|01[0-9]|02[0-5])\.(jpg|mov|mp4|m4v)',name)) and size<=64*1024**3)
        names.add(name)
    require('shots.json' in names)
    cache = root/'.cache'
    cache.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(not cache.is_symlink())
    target = root/('Reel-'+uuid.uuid4().hex)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)/'incoming'
        stage.mkdir()
        for item in items:
            path = cache/item['digest']
            size = item['size']
            require(not path.is_symlink())
            with path.open('ab') as f:
                offset = f.tell()
                require(offset<=size)
                send(s,offset)
                while offset<size:
                    data = read(s,min(BLOCK,size-offset))
                    f.write(data)
                    offset += len(data)
            if digest(path)!=item['digest']:
                path.unlink()
                raise ValueError('Checksum mismatch')
            shutil.copyfile(path,stage/item['name'])
        plan = execute(stage,root,'handoff',{})
        require({x['file'] for x in plan['shots']} == names-{'shots.json','directions.json','reference.bin','brief.json'})
        require(all(x['effect']=='cut' for x in plan['shots']))
        stage.rename(target)
    send(s,'saved')
    return target


def offer(s,path):
    if isinstance(path,dict):
        require(receive(s)=='review-v1')
        variants = [dict(look=k,movie=dict(size=p.stat().st_size,digest=digest(p))) for k,p in path.items()]
        send(s,variants)
        for p in path.values():
            send_media(s,p)
        return
    require(receive(s)=='return-v1')
    size = path.stat().st_size
    require(0<size<=4*1024**3)
    send(s,dict(size=size,digest=digest(path)))
    send_media(s,path)


def send_media(s,path):
    size = path.stat().st_size
    offset = receive(s)
    require(type(offset) is int and 0<=offset<=size)
    with path.open('rb') as stream:
        stream.seek(offset)
        while data:=stream.read(BLOCK):
            s.sendall(data)
    require(receive(s)=='verified')


def serve(address,root,movie=None,ble=False,ready=None):
    import ipaddress
    ip = ipaddress.IPv4Address(address)
    require(any(ip in ipaddress.ip_network(net) for net in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")))
    key = secrets.token_bytes(16)
    ctx = context(key)
    service = '_reelreturn._tcp' if movie else '_reeldirector._tcp'
    with socket.create_server((address,0)) as listener:
        listener.settimeout(1)
        ad = subprocess.Popen(['avahi-publish-service','AI Director Linux',service,str(listener.getsockname()[1])])
        beacon = None
        try:
            if ble:
                import sys
                beacon = subprocess.Popen([sys.executable,str(Path(__file__).with_name('beacon.py')),
                    address,str(listener.getsockname()[1]),'1' if movie else '0'])
            code = base64.b64encode(key).decode()
            if ready:
                ready(code)
            else:
                print('Private one-use key (15 minutes):',code,flush=True)
            if not ready and shutil.which("qrencode"):
                subprocess.run(['qrencode','-t','ANSIUTF8'],input=(IDENTITY+':'+code).encode())
            end = time.monotonic()+900
            while time.monotonic()<end:
                if ad.poll() is not None:
                    raise RuntimeError('Check Avahi and service name')
                try:
                    conn,_ = listener.accept()
                except TimeoutError:
                    continue
                try:
                    with conn:
                        conn.settimeout(15)
                        with ctx.wrap_socket(conn,server_side=True) as s:
                            authenticate(s,key)
                            s.settimeout(90)
                            if movie:
                                return offer(s,movie)
                            return accept(s,root)
                except (EOFError,OSError,ValueError) as exc:
                    print('Connection stopped. Retry before expiry.',type(exc).__name__)
            raise TimeoutError('Pairing expired')
        finally:
            if beacon:
                beacon.terminate()
                beacon.wait()
            ad.terminate()
            ad.wait()
