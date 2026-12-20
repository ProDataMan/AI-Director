"""One foreground transfer per desktop. Private pairing data stays off disk."""
import base64
import ipaddress
import json
import os
from pathlib import Path
import signal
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
    serve(address,Path(inbox),Path(movie) if movie else None,ble=='yes',ready=linux_ready)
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
                self.active = True
                self.state = dict(phase='preparing',direction=op)
                self.thread = threading.Thread(target=self.run,args=(address,movie,body.get('ble') is True))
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
                    elif line.startswith('{'):
                        record = json.loads(line)
                        with self.lock:
                            if self.active:
                                self.state.update(phase='ready',key=record['key'],png=record['png'])
            if proc.wait()!=0 or (listener and not complete):
                raise RuntimeError

    def run(self,address,source,ble):
        timer = threading.Timer(900,self.stop,args=('expired',))
        timer.daemon = True
        outcome = 'failed'
        try:
            with tempfile.TemporaryDirectory() as tmp:
                inbox = self.workspace.base/'Inbox'
                inbox.mkdir(exist_ok=True)
                if inbox.is_symlink():
                    raise ValueError
                movie = Path(tmp)/'Phone.mp4'
                if source:
                    self.command([sys.executable,HERE/'phone_export.py',source,movie])
                if MAC:
                    binary = Path(tmp)/'Receiver'
                    self.command(['swiftc',HERE/'Nearby.swift',HERE/'PackageWriter.swift',
                                  HERE/'Receiver.swift','-o',binary])
                    args = [binary,'--return',movie] if source else [binary]
                    env = dict(os.environ,REEL_DESK_INBOX=str(inbox))
                else:
                    args = [sys.executable,HERE/'pairing.py',address,inbox,movie if source else '',
                            'yes' if ble else 'no']
                    env = None
                with self.lock:
                    self.deadline = time.monotonic()+900
                timer.start()
                self.command(args,env,True)
                outcome = 'delivered' if source else 'received'
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
            pass
        finally:
            timer.cancel()
            if timer.is_alive():
                timer.join()
            with self.lock:
                if self.active:
                    self.state = dict(phase=outcome)
                self.active = False
                self.process = None


if __name__=='__main__':
    helper()
