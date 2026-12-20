"""One foreground transfer per desktop. Private pairing data stays off disk."""
import base64
import ipaddress
import json
import os
from pathlib import Path
import signal
import re
import portable
from contextlib import closing
import ssl
import subprocess
import sys
import tempfile
import threading
import time

MAC = sys.platform == 'darwin'
HERE = Path(__file__).resolve().parent
NETWORKS = tuple(map(ipaddress.ip_network,('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')))


def addresses():
    if MAC:
        return []
    try:
        ips = subprocess.check_output(['hostname','-I'],text=True,timeout=3).split()
        return sorted({ip for ip in ips if ':' not in ip and
                       any(ipaddress.IPv4Address(ip) in net for net in NETWORKS)})
    except (OSError,ValueError,subprocess.SubprocessError):
        return []


def linux_ready(code):
    from linux_peer import IDENTITY
    png = ''
    try:
        image = subprocess.check_output(['qrencode','-o','-','-s','6'],
            input=(IDENTITY+':'+code).encode(),timeout=5)
        png = base64.b64encode(image).decode()
    except (OSError,subprocess.SubprocessError):
        pass
    print(json.dumps(dict(key=code,png=png)),flush=True)


def helper():
    # Only the private pipe to the parent receives the pairing key.
    from linux_peer import serve
    address, inbox, movie, ble = sys.argv[1:]
    source = Path(movie) if movie else None
    if os.getenv('REEL_REVIEW'):
        source = {look:source.parent/(look+'.mp4') for look in os.environ['REEL_REVIEW'].split(',')}
    result = serve(address,Path(inbox),source,ble=='yes',ready=linux_ready)
    if not source:
        print('PROJECT '+result.name,flush=True)
    print('COMPLETE',flush=True)


class Pairing:
    def __init__(self,workspace):
        self.workspace = workspace
        self.lock = threading.RLock()
        self.state = dict(phase='idle')
        self.process = None
        self.active = False
        self.deadline = 0
        self.closed = False
        self.thread = None

    def stop(self,phase='cancelled'):
        with self.lock:
            if not self.active:
                return
            self.active = False
            self.state = dict(phase=phase)
            if self.process and self.process.poll() is None:
                try:
                    os.killpg(self.process.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def close(self):
        with self.lock:
            self.closed = True
            self.stop()

    def handle(self,body):
        if not isinstance(body,dict):
            raise ValueError('Expected a pairing request')
        op = body.get('action')
        with self.lock:
            if op=='options':
                return dict(mac=MAC,addresses=addresses())
            if op=='stop':
                self.stop()
            elif op in ('receive','return'):
                if self.closed or self.active or (self.thread and self.thread.is_alive()):
                    raise ValueError('Wait for the previous pairing to close.')
                address = body.get('address')
                if not MAC:
                    if not getattr(ssl,'HAS_PSK',False):
                        raise ValueError('Restart with Python 3.13+ supporting TLS PSK.')
                    if address not in addresses():
                        raise ValueError('Choose the private address of your trusted LAN.')
                movie = None
                if op=='return':
                    token = body.get('media')
                    folder = self.workspace.output(token) if isinstance(token,str) else None
                    if not folder or folder.is_symlink():
                        raise ValueError('Select a completed export.')
                    movie = folder/'Social.mp4'
                    if not movie.is_file() or movie.is_symlink():
                        raise ValueError('Restore the missing export.')
                auto = op=='receive' and body.get('auto') is True
                if auto and self.workspace.busy:
                    raise ValueError('Wait for the current renders to finish.')
                self.project = None
                self.active = True
                self.state = dict(phase='preparing',direction=op)
                self.thread = threading.Thread(target=self.run,args=(address,movie,body.get('ble') is True,auto,body.get('audio') is True))
                self.thread.start()
            elif op!='status':
                raise ValueError('Unknown pairing action')
            state = self.state.copy()
            if state['phase']=='ready':
                state['remaining'] = max(0,int(self.deadline-time.monotonic()))
            return state

    def command(self,args,env=None,listener=False):
        with self.lock:
            if not self.active:
                raise InterruptedError
            proc = self.process = subprocess.Popen(args,env=env,start_new_session=True,
                stdout=subprocess.PIPE if listener else subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,text=True)
        complete = False
        with proc:
            if listener:
                for line in proc.stdout:
                    if line.strip()=='COMPLETE':
                        complete = True
                    elif re.fullmatch(r'PROJECT Reel-[a-fA-F0-9-]{32,36}',line.strip()):
                        self.project = self.workspace.base/'Inbox'/line.strip()[8:]
                    elif line.startswith('{'):
                        record = json.loads(line)
                        with self.lock:
                            if self.active:
                                self.state.update(phase='ready',key=record['key'],png=record['png'])
            if proc.wait()!=0 or (listener and not complete):
                raise RuntimeError

    def listen(self,address,inbox,movie,ble,binary,looks=''):
        env = dict(os.environ,REEL_REVIEW=looks)
        if MAC:
            args = [binary,'--return',movie] if movie else [binary]
            env['REEL_DESK_INBOX'] = str(inbox)
        else:
            args = [sys.executable,HERE/'pairing.py',address,inbox,movie or '',
                    'yes' if ble else 'no']
        timer = threading.Timer(900,self.stop,args=('expired',))
        timer.daemon = True
        with self.lock:
            self.deadline = time.monotonic()+900
        timer.start()
        try:
            self.command(args,env,True)
        finally:
            timer.cancel()
            timer.join()

    def batch(self,tmp,audio):
        desk = self.workspace
        if not self.project or self.project.is_symlink() or not desk.lock.acquire(False):
            raise ValueError('Project or worker unavailable')
        desk.busy = True
        try:
            looks = ['travel','adventure','cinematic']
            desk.note = 'Analyzing approved shots'
            ids = portable.submit(desk.root,self.project,looks,audio,directed=True)
            desk.note = 'Rendering Director versions'
            portable.work(desk.root,1,only=ids)
            with closing(portable.connect(desk.root)) as db:
                for look,key in zip(looks,ids):
                    row = db.execute("SELECT result FROM jobs WHERE id=? AND state='done'",(key,)).fetchone()
                    if not row:
                        raise ValueError('Incomplete render')
                    folder = desk.output(row['result'])
                    if not folder or folder.is_symlink() or (folder/'Social.mp4').is_symlink():
                        raise ValueError('Missing output')
                    self.command([sys.executable,HERE/'phone_export.py',folder/'Social.mp4',tmp/(look+'.mp4')])
            return looks
        finally:
            desk.busy = False
            desk.note = 'Check the render queue for individual results.'
            desk.lock.release()

    def run(self,address,source,ble,auto,audio):
        outcome = 'failed'
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                inbox = self.workspace.base/'Inbox'
                inbox.mkdir(exist_ok=True)
                if inbox.is_symlink():
                    raise ValueError
                movie = None
                if source:
                    movie = tmp/'Phone.mp4'
                    self.command([sys.executable,HERE/'phone_export.py',source,movie])
                binary = tmp/'Receiver'
                if MAC:
                    self.command(['swiftc',HERE/'Nearby.swift',HERE/'PackageWriter.swift',
                                  HERE/'Receiver.swift','-o',binary])
                self.listen(address,inbox,movie,ble,binary)
                if auto:
                    with self.lock:
                        if not self.active:
                            return
                        self.state = dict(phase='rendering',direction='review')
                    looks = self.batch(tmp,audio)
                    self.listen(address,inbox,tmp/(looks[0]+'.mp4'),ble,binary,','.join(looks))
                outcome = 'delivered' if source or auto else 'received'
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
            pass
        finally:
            with self.lock:
                if self.active:
                    self.state = dict(phase=outcome)
                self.active = False
                self.process = None


if __name__=='__main__':
    helper()
