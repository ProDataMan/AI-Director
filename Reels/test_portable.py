import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from portable import cancel,claim,connect,publish,release,renew,sha,submit,sweep,work,worker
from reel import run


class Portable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name)
        self.root = self.src/'pool'
        run('-f','lavfi','-i','testsrc2=s=180x320:r=30:d=2','-f','lavfi','-i','sine=duration=2',
            '-c:v','libx264','-c:a','aac',str(self.src/'private.mov'))
        (self.src/'shots.json').write_text(json.dumps([dict(file='private.mov',start=x,seconds=.4)
                                                       for x in (.2,1)]))

    def test_parallel(self):
        looks = ['travel','food']
        baseline = self.src/'single'
        ids = submit(self.root,self.src,looks,True)
        self.assertEqual(ids,submit(self.root,self.src,looks,True))
        self.assertEqual(ids,submit(baseline,self.src,looks,True))
        self.assertEqual(len(list((self.root/'objects').iterdir())),1)
        (self.src/'private.mov').unlink()
        hashes = []
        for directory,count in [(baseline,1),(self.root,2)]:
            start = time.monotonic()
            work(directory,count)
            print('workers',count,'seconds',round(time.monotonic()-start,2))
            with connect(directory) as db:
                jobs = db.execute('SELECT * FROM jobs ORDER BY id').fetchall()
            self.assertEqual(len(jobs),2)
            for row in jobs:
                self.assertEqual(row['state'],'done',row['error'])
                self.assertNotIn('private.mov',row['manifest'])
                path = directory/row['result']
                self.assertEqual(sha(path/'Social.mp4'),(path/'video.sha256').read_text())
            hashes.append([sha(directory/j['result']/'Social.mp4') for j in jobs])
        self.assertEqual(*hashes)

    def test_cancel_and_reclaim(self):
        key, = submit(self.root,self.src,['travel'])
        with connect(self.root) as db, ThreadPoolExecutor(1) as pool:
            task = pool.submit(worker,self.root)
            for _ in range(100):
                if db.execute('SELECT state FROM jobs').fetchone()[0]=='running':
                    break
                time.sleep(.02)
            time.sleep(.15)
            self.assertTrue(cancel(db,key))
            task.result(timeout=10)
            self.assertEqual(db.execute('SELECT state FROM jobs').fetchone()[0],'cancelled')
            submit(self.root,self.src,['food'])
            first = claim(db)
            with db:
                db.execute('UPDATE jobs SET expires=0')
            second = claim(db)
            self.assertEqual(first[0],second[0])
            self.assertNotEqual(first[1],second[1])
            with db:
                db.execute('UPDATE jobs SET expires=0')
            self.assertIsNone(claim(db))
            self.assertEqual(db.execute("SELECT count(*) FROM jobs WHERE state='failed'").fetchone()[0],1)

    def test_expired_lease_cannot_renew(self):
        key, = submit(self.root,self.src,['travel'])
        with connect(self.root) as db:
            _, token = claim(db)
            expiry = db.execute('SELECT expires FROM jobs WHERE id=?',(key,)).fetchone()[0]
            self.assertFalse(renew(db,key,token,expiry))
            self.assertTrue(renew(db,key,token,expiry-1))
            with db:
                db.execute('UPDATE jobs SET expires=0 WHERE id=?',(key,))
            self.assertFalse(renew(db,key,token))
            _, replacement = claim(db)
            self.assertFalse(renew(db,key,token))
            self.assertTrue(renew(db,key,replacement))

    def ready(self,name):
        folder = self.src/name
        folder.mkdir()
        (folder/'Social.mp4').write_bytes(b'late')
        return folder

    def test_late_worker_cannot_publish_or_fail(self):
        key, = submit(self.root,self.src,['travel'])
        with connect(self.root) as db:
            _, stale = claim(db)
            expiry = db.execute('SELECT expires FROM jobs').fetchone()[0]
            # Expired but not yet reclaimed: the boundary instant is already too late.
            self.assertFalse(publish(db,self.root,key,stale,self.ready('a'),now=expiry))
            self.assertFalse(release(db,key,stale,'late failure',now=expiry))
            with db:
                db.execute('UPDATE jobs SET expires=0')
            _, current = claim(db)
            # Reclaimed: the stale worker can neither publish nor overwrite state.
            self.assertFalse(publish(db,self.root,key,stale,self.ready('b')))
            self.assertFalse(release(db,key,stale,'late failure'))
            self.assertFalse((self.root/stale).exists())
            row = db.execute('SELECT * FROM jobs').fetchone()
            self.assertEqual((row['state'],row['token'],row['error']),('running',current,None))
            self.assertTrue(publish(db,self.root,key,current,self.ready('c')))
            row = db.execute('SELECT * FROM jobs').fetchone()
            self.assertEqual((row['state'],row['result']),('done',current))
            self.assertEqual((self.root/current/'Social.mp4').read_bytes(),b'late')

    def test_sweep_keeps_live_and_referenced_files(self):
        submit(self.root,self.src,['travel','food'])
        with connect(self.root) as db:
            _, done = claim(db)
            _, live = claim(db)
        with connect(self.root) as db, db:
            key = db.execute('SELECT id FROM jobs WHERE token=?',(done,)).fetchone()[0]
        with connect(self.root) as db:
            self.assertTrue(publish(db,self.root,key,done,self.ready('r')))
        dead = '0'*32
        old = time.time()-3*3600
        paths = dict(
            result=self.root/done, orphan=self.root/dead,
            live_work=self.root/f'.work-{live}-abc', dead_work=self.root/f'.work-{dead}-abc',
            live_progress=self.root/f'{live}.progress', dead_progress=self.root/f'{dead}.progress',
            old_tmp=self.root/'tmpold', new_tmp=self.root/'tmpnew', old_stage=self.root/'objects'/'tmpstage',
            other=self.root/'notes.txt')
        for name,path in paths.items():
            if name not in ('result',):
                (path.mkdir() if 'progress' not in name and name!='other' else path.write_text('x'))
        for name in ('old_tmp','old_stage'):
            os.utime(paths[name],(old,old))
        counts = sweep(self.root)
        self.assertEqual(counts,dict(results=1,progress=1,work=1,temporary=2))
        for name in ('result','live_work','live_progress','new_tmp','other'):
            self.assertTrue(paths[name].exists(),name)
        for name in ('orphan','dead_work','dead_progress','old_tmp','old_stage'):
            self.assertFalse(paths[name].exists(),name)
        self.assertEqual(len([p for p in (self.root/'objects').iterdir()]),1,'asset store untouched')

    def test_coordinator_loss_stops_renderer_and_recovers(self):
        key, = submit(self.root,self.src,['travel'])
        env = dict(os.environ,REEL_TEST_HOLD='20')
        coordinator = subprocess.Popen([sys.executable,'portable.py','--root',str(self.root),'work'],
                                       cwd=Path(__file__).parent,env=env)
        self.addCleanup(lambda: coordinator.poll() is None and coordinator.kill())

        def renderers():
            out = subprocess.run(['ps','-A','-o','pid=,args='],capture_output=True,text=True).stdout
            return [int(line.split()[0]) for line in out.splitlines()
                    if '_render' in line and str(self.root) in line]

        deadline = time.monotonic()+15
        while not renderers() and time.monotonic()<deadline:
            time.sleep(.1)
        orphans = renderers()
        self.assertEqual(len(orphans),1,'renderer should be running')
        coordinator.send_signal(signal.SIGKILL)
        coordinator.wait()

        deadline = time.monotonic()+5
        while renderers() and time.monotonic()<deadline:
            time.sleep(.1)
        self.assertEqual(renderers(),[],'renderer must stop when its coordinator dies')
        leftovers = [p.name for p in self.root.iterdir() if p.name.startswith('.work-') or p.name.endswith('.progress')]
        self.assertTrue(leftovers,'a hard stop leaves work files behind')

        with connect(self.root) as db:
            with db:
                db.execute('UPDATE jobs SET expires=0')  # the 60-second lease runs out
        work(self.root,1)
        with connect(self.root) as db:
            row = db.execute('SELECT * FROM jobs WHERE id=?',(key,)).fetchone()
        self.assertEqual(row['state'],'done',row['error'])
        self.assertEqual(row['attempts'],2)
        names = sorted(p.name for p in self.root.iterdir() if not p.name.startswith('jobs.sqlite'))
        self.assertEqual(names,sorted(['objects',row['result']]),'only the asset store and the result remain')

