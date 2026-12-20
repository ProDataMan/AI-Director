"""Desktop workspace. Only explicitly registered folders and received projects are exposed."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sqlite3
import ssl
import subprocess
import sys
import threading
import time

import portable
from pairing import Pairing
from director import execute, serve, thumbnail


def diagnostics():
    tools = {}
    for name in ('ffmpeg','ffprobe','avahi-publish-service','qrencode','swift'):
        tools[name] = bool(shutil.which(name))
    for flag,name in [('-encoders','libx264'),('-filters','ass')]:
        try:
            lines = subprocess.check_output(['ffmpeg','-hide_banner',flag],stderr=subprocess.DEVNULL,
                                            timeout=8,text=True)
            tools[name] = any(line.split()[1:2]==[name] for line in lines.splitlines())
        except (OSError,subprocess.SubprocessError):
            tools[name] = False
    return dict(system=platform.system(),python=platform.python_version(),tools=tools,
                tlsPSK=getattr(ssl,'HAS_PSK',False))


class Workspace:
    def __init__(self,base,extra=None):
        self.base = base
        self.pairing = Pairing(self)
        self.root = base/'Portable'
        self.extra = extra
        self.checks = diagnostics()
        self.lock = threading.Lock()
        self.busy = False
        self.note = ''
        self.refresh()

    def refresh(self):
        paths = list((self.base/'Inbox').glob('Reel-*'))
        if self.extra:
            paths.append(self.extra)
        self.folders = {hashlib.sha256(os.fsencode(p)).hexdigest()[:20]:p for p in paths
                        if p.is_dir() and not p.is_symlink()}

    def folder(self,key):
        if key not in self.folders:
            raise ValueError('Project unavailable. Refresh the dashboard.')
        folder = self.folders[key]
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError('Restore the project folder and refresh.')
        return folder

    def projects(self):
        self.refresh()
        rows = []
        for key in self.folders:
            try:
                folder = self.folder(key)
                plan = execute(folder,self.base,'handoff',{})
                shots = plan.get('shots',[])
                rows.append(dict(id=key,name=folder.name,shots=len(shots),
                                 duration=round(sum(s['seconds'] for s in shots),2)))
            except (OSError,ValueError):
                rows.append(dict(id=key,name='Check missing media or shots.json',shots=0,duration=0))
        return rows

    def poster(self,key):
        folder = self.folder(key)
        shots = execute(folder,self.base,'handoff',{}).get('shots',[])
        if not shots:
            raise ValueError('Missing shot')
        return thumbnail(folder,shots[0])

    def snapshot(self,report=False):
        now = time.time()
        jobs = []
        with closing(portable.connect(self.root)) as db, db:
            for row in db.execute('SELECT * FROM jobs ORDER BY rowid DESC'):
                spec = json.loads(row['manifest'])
                state = row['state']
                if state=='running' and row['expires']<=now:
                    state = 'interrupted'
                item = dict(state=state,attempts=row['attempts'],look=spec['look'])
                if state=='failed':
                    error = row['error'] or ''
                    item['issue'] = ('deadline' if 'deadline' in error else
                                     'storage' if 'No space' in error else 'renderer')
                if not report:
                    item.update(id=row['id'],audio=spec['audio'],shots=len(spec['shots']))
                    if 'direction' in spec:
                        item['direction'] = spec['direction']
                    if state=='done':
                        item['media'] = row['result']
                    elif state=='running':
                        try:
                            progress = json.loads((self.root/(row['token']+'.progress')).read_text())
                            item.update(progress)
                        except (ValueError,OSError):
                            pass
                jobs.append(item)
        result = dict(**self.checks,jobs=jobs,freeGiB=round(shutil.disk_usage(self.base).free/1024**3,1),
                      load=round(os.getloadavg()[0],2),cpus=os.cpu_count())
        if not report:
            result.update(busy=self.busy,note=self.note)
        return result

    def output(self,token):
        if not re.fullmatch('[0-9a-f]{32}',token):
            return None
        with closing(portable.connect(self.root)) as db, db:
            if db.execute("SELECT 1 FROM jobs WHERE result=? AND state='done'",(token,)).fetchone():
                return self.root/token

    def action(self,data):
        if not isinstance(data,dict):
            raise ValueError('Expected an action')
        op = data.get('action')
        if op in ('cancel','retry'):
            key = data.get('id')
            if not isinstance(key,str):
                raise ValueError('Select a job')
            with closing(portable.connect(self.root)) as db, db:
                if op=='cancel':
                    changed = portable.cancel(db,key)
                else:
                    changed = db.execute("""UPDATE jobs SET state='pending',attempts=0,error=NULL,
                        token=NULL,expires=NULL WHERE id=? AND state IN ('failed','cancelled')""",(key,)).rowcount
                if not changed:
                    raise ValueError('Job state changed. Refresh and try again.')
            return
        if op not in ('render','resume'):
            raise ValueError('Unknown action')
        workers = data.get('workers',1)
        if type(workers)!=int or workers not in (1,2):
            raise ValueError('Choose one or two workers')
        if op=='render':
            folder = self.folder(str(data.get('project')))
            looks = data.get('looks')
            if not isinstance(looks,list) or not 1<=len(looks)<=4 or not all(
                    isinstance(x,str) and x in portable.LOOKS for x in looks):
                raise ValueError('Select one or more looks')
            shots = execute(folder,self.base,'handoff',{}).get('shots',[])
            if any(s['effect']!='cut' for s in shots):
                raise ValueError('Use Open editor for custom effects.')
            if not shots:
                raise ValueError('Choose a received project with shots.json')
        missing = [tool for tool in ('ffmpeg','ffprobe','libx264') if not self.checks['tools'][tool]]
        if missing:
            raise ValueError('Install FFmpeg with '+', '.join(missing)+' and restart the dashboard.')
        if not self.lock.acquire(False):
            raise ValueError('A batch is already running')
        self.busy = True
        self.note = 'Preparing local copies…'
        def process():
            try:
                if op=='render':
                    portable.submit(self.root,folder,looks,data.get('audio') is True,data.get('directed') is True)
                self.note = 'Processing pending jobs'
                portable.work(self.root,workers)
                self.note = 'Batch stopped. Review job status below.'
            except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError):
                self.note = 'Check free space, media availability and tools. Retry the batch.'
            finally:
                self.busy = False
                self.lock.release()
        threading.Thread(target=process,daemon=False).start()


if __name__=='__main__':
    os.umask(0o077)
    cli = argparse.ArgumentParser()
    default = Path.home()/('Movies' if sys.platform=='darwin' else 'Videos')/'AI Director'
    cli.add_argument('--root',type=Path,default=default)
    cli.add_argument('--project',type=Path)
    cli.add_argument('--headless',action='store_true')
    cli.add_argument('--doctor',action='store_true')
    args = cli.parse_args()
    if args.doctor:
        print(json.dumps(diagnostics(),indent=2))
        sys.exit()
    base = args.root.resolve()
    base.mkdir(parents=True,exist_ok=True)
    hub = Workspace(base,args.project.resolve(strict=True) if args.project else None)
    import signal
    signal.signal(signal.SIGTERM,lambda *_: sys.exit(0))
    try:
        serve(None,base/'Edits',not args.headless,hub)
    finally:
        hub.pairing.close()
