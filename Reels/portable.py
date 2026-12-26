"""Local coordinator prototype. Run from Reels with python3 portable.py --help."""
import argparse
from contextlib import closing
import concurrent.futures
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import uuid

from director import execute
from social import LOOKS


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def connect(root):
    root.mkdir(parents=True,exist_ok=True)
    db = sqlite3.connect(root/'jobs.sqlite',timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, manifest TEXT, state TEXT DEFAULT 'pending',
        attempts INTEGER DEFAULT 0, token TEXT, expires REAL, result TEXT, error TEXT)""")
    return db


def submit(root,folder,looks,audio=False,directed=False):
    plan = execute(folder,root,'handoff',{})
    if not plan['available'] or not looks or any(x not in LOOKS for x in looks):
        raise ValueError('Select a phone project and valid looks')
    store = root/'objects'
    store.mkdir(parents=True,exist_ok=True)
    shots,known = [],{}
    for shot in plan['shots']:
        src = folder/shot['file']
        if shot['effect']!='cut':
            raise ValueError('Use approved phone cuts')
        if src not in known:
            with tempfile.TemporaryDirectory(dir=store) as tmp:
                staged = Path(tmp)/'asset'
                shutil.copyfile(src,staged)
                key = sha(staged)
                if not (store/key).exists():
                    staged.rename(store/key)
                known[src] = key
        shots.append(dict(asset=known[src],ext=src.suffix.lower(),start=shot['start'],
                          seconds=shot['seconds']))
    if directed:
        from creative_plan import analyze, decisions
        cues = [analyze(folder/s['file'],s['start'],s['seconds']) for s in plan['shots']]
    ids = []
    with closing(connect(root)) as db, db:
        for look in looks:
            spec = dict(version=1,engine='social-1',shots=shots,look=look,
                audio=audio,output='h264-1080x1920-30')
            if directed:
                spec['direction'] = decisions(shots,cues,look)
                spec['engine'] = 'directed-1'
            manifest = json.dumps(spec,sort_keys=True,separators=(',',':'))
            key = hashlib.sha256(manifest.encode()).hexdigest()
            db.execute('INSERT OR IGNORE INTO jobs(id,manifest) VALUES (?,?)',(key,manifest))
            ids.append(key)
    return ids


def claim(db,only=None):
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute("""UPDATE jobs SET state=CASE WHEN attempts>=2 THEN 'failed' ELSE 'pending' END,
            token=NULL,error='lease expired' WHERE state='running' AND expires<=?""",(time.time(),))
        scope = '' if only is None else ' AND id IN ('+','.join('?' for _ in only)+')'
        row = db.execute("SELECT * FROM jobs WHERE state='pending'"+scope+" ORDER BY rowid LIMIT 1",
                         only or ()).fetchone()
        if not row:
            return None
        token = uuid.uuid4().hex
        db.execute("""UPDATE jobs SET state='running', attempts=attempts+1,token=?,expires=?,error=NULL
            WHERE id=?""",(token,time.time()+60,row['id']))
        return row['id'],token


def cancel(db,key):
    with db:
        return db.execute("""UPDATE jobs SET state='cancelled',token=NULL WHERE id=?
            AND state IN ('pending','running')""",(key,)).rowcount


def renew(db,key,token,now=None):
    """An expired lease cannot be revived by a stalled worker."""
    now = time.time() if now is None else now
    with db:
        return bool(db.execute("""UPDATE jobs SET expires=? WHERE id=? AND token=?
            AND state='running' AND expires>?""",(now+60,key,token,now)).rowcount)


def publish(db,root,key,token,ready,now=None):
    """Move a verified result into place only while this worker still owns an unexpired lease.

    The rename happens inside the write transaction, so a concurrent sweep or a
    replacement worker cannot interleave. Returns False for a late or revoked worker."""
    now = time.time() if now is None else now
    with db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute("""UPDATE jobs SET state='done',result=?,token=NULL WHERE id=? AND token=?
                AND state='running' AND expires>?""",(token,key,token,now)).rowcount:
            return False
        Path(ready).rename(root/token)
        return True


def release(db,key,token,error,now=None):
    """Record a failure for a job this worker still owns. A stale worker changes nothing."""
    now = time.time() if now is None else now
    with db:
        return bool(db.execute("""UPDATE jobs SET state=CASE WHEN attempts<2 THEN 'pending' ELSE 'failed' END,
            error=?,token=NULL WHERE id=? AND token=? AND state='running' AND expires>?""",
            (error,key,token,now)).rowcount)


TOKEN = re.compile('[0-9a-f]{32}')
WORK = re.compile(r'\.work-([0-9a-f]{32})-')


def sweep(root,now=None,stale=7200):
    """Remove files a hard stop left behind. Never touches a live lease or a referenced result.

    Deletes unreferenced result folders, progress files and work folders whose
    token has no running, unexpired lease, plus temporary folders from older
    versions and interrupted submits once they are older than `stale` seconds."""
    if not (root/'jobs.sqlite').exists():
        return dict(results=0,progress=0,work=0,temporary=0)
    now = time.time() if now is None else now
    removed = dict(results=0,progress=0,work=0,temporary=0)
    def drop(path,kind):
        if path.is_symlink():
            return
        if path.is_dir():
            shutil.rmtree(path,ignore_errors=True)
        else:
            path.unlink(missing_ok=True)
        removed[kind] += 1
    with closing(connect(root)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        live = {r[0] for r in db.execute("SELECT token FROM jobs WHERE state='running' AND expires>? AND token IS NOT NULL",(now,))}
        kept = {r[0] for r in db.execute('SELECT result FROM jobs WHERE result IS NOT NULL')}
        for path in root.iterdir():
            name = path.name
            if TOKEN.fullmatch(name) and path.is_dir():
                if name not in kept and name not in live:
                    drop(path,'results')
            elif name.endswith('.progress') and TOKEN.fullmatch(name[:-9]):
                if name[:-9] not in live:
                    drop(path,'progress')
            elif (m := WORK.match(name)) and path.is_dir():
                if m.group(1) not in live:
                    drop(path,'work')
            elif name.startswith('tmp') and path.is_dir() and now-path.lstat().st_mtime>stale:
                drop(path,'temporary')
        objects = root/'objects'
        if objects.is_dir():
            for path in objects.iterdir():
                if path.name.startswith('tmp') and path.is_dir() and now-path.lstat().st_mtime>stale:
                    drop(path,'temporary')
    return removed


def watch_parent(parent):
    """Stop this renderer and its FFmpeg children if the coordinator disappears.

    The renderer runs in its own session so the coordinator can kill the whole
    group; without this watchdog a killed coordinator would leave it running."""
    def loop():
        while os.getppid()==parent:
            time.sleep(.5)
        os.killpg(os.getpgrp(),signal.SIGKILL)
    threading.Thread(target=loop,daemon=True).start()


def render(root,key,tmp):
    with closing(connect(root)) as db, db:
        raw = db.execute('SELECT manifest FROM jobs WHERE id=?',(key,)).fetchone()[0]
    spec = json.loads(raw)
    if hashlib.sha256(raw.encode()).hexdigest()!=key or spec['engine'] not in ('social-1','directed-1') or spec['version']!=1:
        raise ValueError('Manifest mismatch')
    shots = []
    for i,item in enumerate(spec['shots'],1):
        src = root/'objects'/item['asset']
        dest = tmp/(f'{i:03}'+item['ext'])
        if sha(src)!=item['asset']:
            raise ValueError('Changed asset')
        os.link(src,dest)
        shots.append(dict(file=dest.name,start=item['start'],seconds=item['seconds'],
                          effect=spec['direction'][i-1]['effect'] if spec['engine']=='directed-1' else 'cut'))
    started = time.monotonic()
    def progress(done,total):
        token = os.environ.get('REEL_PROGRESS')
        if token and len(token)==32 and token.isalnum():
            path = root/(token+'.progress')
            elapsed = time.monotonic()-started
            stats = dict(completed=done,elapsed=round(elapsed,1),
                         eta=round(elapsed*(total-done)/done) if done and done<total else None)
            path.write_text(json.dumps(stats))
    progress(0,len(shots))
    job = execute(tmp,tmp,'render',dict(shots=shots,social=dict(look=spec['look'],audio=spec['audio'])),progress=progress)
    out = tmp/job['id']
    movie = out/'Social.mp4'
    streams = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))['streams']
    v = streams[0]
    frames = sum(round(s['seconds']*30) for s in shots)
    if (v['width'],v['height'],int(v['nb_frames']),v['codec_name'])!=(1080,1920,frames,'h264'):
        raise ValueError('Unexpected video delivery')
    if spec['audio'] and (len(streams)<2 or abs(float(streams[1]['duration'])-frames/30)>.06):
        raise ValueError('Audio mismatch')
    ready = tmp/'ready'
    ready.mkdir()
    for name in ('Social.mp4','Cover.jpg','Social.json'):
        (out/name).rename(ready/name)
    (ready/'manifest.json').write_text(raw)
    (ready/'video.sha256').write_text(sha(ready/'Social.mp4'))


def worker(root,timeout=3600,only=None):
    db = connect(root)
    while task:=claim(db,only):
        key,token = task
        tmp = Path(tempfile.mkdtemp(dir=root,prefix=f'.work-{token}-'))
        proc = None
        try:
            env = dict(os.environ,REEL_PROGRESS=token,REEL_PARENT=str(os.getpid()))
            proc = subprocess.Popen([sys.executable,__file__,'--root',str(root),'_render',key,str(tmp)],
                                    start_new_session=True,env=env)
            started = time.monotonic()
            while proc.poll() is None:
                if time.monotonic()-started>timeout:
                    raise TimeoutError('Render deadline')
                if not renew(db,key,token):
                    raise InterruptedError('Lease revoked or expired')
                time.sleep(.25)
            if proc.returncode:
                raise ValueError('Renderer exited '+str(proc.returncode))
            publish(db,root,key,token,tmp/'ready')
        except Exception as exc:
            release(db,key,token,str(exc))
        finally:
            if proc and proc.poll() is None:
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
            shutil.rmtree(tmp,ignore_errors=True)
            (root/(token+".progress")).unlink(missing_ok=True)
    db.close()


def work(root,count,only=None):
    sweep(root)
    with concurrent.futures.ThreadPoolExecutor(count) as pool:
        tasks = [pool.submit(worker,root,only=only) for _ in range(count)]
        for task in tasks:
            task.result()


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path.home()/'Videos'/'AI Director'/'Portable')
    commands = parser.add_subparsers(dest='action',required=True)
    add = commands.add_parser('submit')
    add.add_argument('folder',type=Path)
    add.add_argument('--looks',nargs='+',choices=list(LOOKS),default=['travel','adventure','cinematic'])
    add.add_argument('--audio',action='store_true')
    commands.add_parser('work').add_argument('--workers',type=int,choices=[1,2],default=1)
    commands.add_parser('status')
    commands.add_parser('cancel').add_argument('id')
    commands.add_parser('sweep',help='Remove files left by interrupted workers')
    internal = commands.add_parser('_render')
    internal.add_argument('id')
    internal.add_argument('tmp',type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.action=='submit':
        print(*submit(root,args.folder,args.looks,args.audio),sep='\n')
    elif args.action=='work':
        work(root,args.workers)
    elif args.action=='_render':
        parent = os.environ.get('REEL_PARENT','')
        if parent.isdigit():
            watch_parent(int(parent))
        hold = os.environ.get('REEL_TEST_HOLD','')
        if hold:  # test seam: keep the renderer alive so coordinator loss can be simulated
            time.sleep(min(float(hold),30))
        render(root,args.id,args.tmp)
    elif args.action=='sweep':
        print(json.dumps(sweep(root)))
    else:
        with closing(connect(root)) as db, db:
            if args.action=='cancel':
                print('Cancelled' if cancel(db,args.id) else 'No active job')
            for row in db.execute('SELECT * FROM jobs'):
                print(row['id'],json.loads(row['manifest'])['look'],row['state'],
                      root/row['result']/'Social.mp4' if row['result'] else row['error'] or '')


if __name__=='__main__':
    main()
