import json
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from portable import cancel,claim,connect,renew,sha,submit,work,worker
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
