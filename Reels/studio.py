"""Shared project runner and Linux desktop CLI."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import uuid

from director import execute, serve


def enqueue(base,folder,look):
    folder = folder.resolve(strict=True)
    plan = execute(folder,base,'handoff',{})
    if not plan['available']:
        raise ValueError('Select an approved shots.json project')
    jobs = base/'Queue'
    jobs.mkdir(parents=True,exist_ok=True)
    path = jobs/(uuid.uuid4().hex+'.pending')
    path.with_suffix('.tmp').write_text(json.dumps(dict(folder=str(folder),shots=plan['shots'],look=look)))
    path.with_suffix('.tmp').rename(path)
    return path


def drain(base, only=None):
    import fcntl
    queue = base/'Queue'
    queue.mkdir(parents=True,exist_ok=True)
    with (queue/'.worker.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('A worker is already processing this queue')
        # A stopped process releases its lock even after a reboot.
        for job in queue.glob('*.running'):
            if only is None or job.stem == only.stem:
                job.rename(job.with_suffix('.pending'))
        return process(base,only)


def process(base,only):
    failed = 0
    for pending in sorted((base/'Queue').glob('*.pending'),key=lambda p:p.name):
        if only is not None and pending != only:
            continue
        job = pending.with_suffix('.running')
        try:
            pending.rename(job)
        except FileNotFoundError:
            continue
        try:
            spec = json.loads(job.read_text())
            body = dict(shots=spec['shots'],social=dict(look=spec['look']))
            result = execute(Path(spec['folder']),base/'Edits','render',body)
            spec['result'] = result
            job.with_suffix('.result').write_text(json.dumps(spec))
            job.with_suffix('.result').replace(job)
            print(base/'Edits'/result['id'])
            job.rename(job.with_suffix('.done'))
        except Exception as exc:
            print('Failed',job.stem,str(exc))
            job.rename(job.with_suffix('.failed'))
            failed += 1
    return failed


def laptop(base):
    from linux_peer import serve as transfer
    from phone_export import prepare
    import subprocess
    import ipaddress

    def address():
        addresses = []
        for candidate in subprocess.check_output(['hostname','-I'],text=True).split():
            ip = ipaddress.ip_address(candidate)
            if ip.version == 4 and ip.is_private and not ip.is_loopback:
                addresses.append(candidate)
        print('Local addresses:', ', '.join(addresses) or 'No private IPv4 found')
        return input('Enter the trusted Wi-Fi or LAN address: ').strip()

    while True:
        print('\n1 Receive and edit   2 Resume queue offline   3 Send finished video   4 Quit   5 Receive three looks')
        choice = input('Choose: ').strip()
        if choice=='4':
            return
        try:
            if choice=='5':
                import portable
                folder = transfer(address(),base/'Inbox')
                print('Phone can disconnect. Rendering silent Travel, Adventure and Cinematic copies.')
                portable.submit(base/'Portable',folder,['travel','adventure','cinematic'])
                portable.work(base/'Portable',2)
                print('Portable queue stopped. Choose 3 for completed videos.')
            elif choice=='1':
                host = address()
                folder = transfer(host,base/'Inbox')
                print('Transfer complete. Phone can disconnect. Keep the laptop awake.',folder)
                job = enqueue(base,folder,'travel')
                if not drain(base,job):
                    print('Ready. Choose 3 now or return another time.')
            elif choice=='2':
                drain(base)
                if (base/'Portable'/'jobs.sqlite').exists():
                    import portable
                    portable.work(base/'Portable',1)
            elif choice=='3':
                movies = sorted((base/'Edits').glob('*/Social.mp4'),
                                key=lambda path:path.stat().st_mtime,reverse=True)
                # Offer only completed queue outputs or an explicitly selected file.
                completed = {json.loads(j.read_text())['result']['id']
                             for j in (base/'Queue').glob('*.done')}
                movies = [m for m in movies if m.parent.name in completed]
                if (base/'Portable'/'jobs.sqlite').exists():
                    import portable
                    with portable.connect(base/'Portable') as db:
                        for row in db.execute("SELECT result FROM jobs WHERE state='done'"):
                            file = base/'Portable'/row['result']/'Social.mp4'
                            if file.is_file():
                                movies.append(file)
                for number,path in enumerate(movies,1):
                    manifest = path.parent/"manifest.json"
                    look = json.loads(manifest.read_text())["look"] if manifest.is_file() else ""
                    print(number,look,path)
                pick = input('Choose a number or enter a Resolve export path (blank cancels): ').strip()
                if not pick:
                    continue
                if pick.isdecimal():
                    if not 1<=int(pick)<=len(movies):
                        continue
                    source = movies[int(pick)-1]
                else:
                    source = Path(pick).expanduser()
                host = address()
                with tempfile.TemporaryDirectory() as tmp:
                    movie = Path(tmp)/'Phone.mp4'
                    prepare(source,movie)
                    transfer(host,base,movie)
                    print('Verified on phone')
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
            print('Session stopped:',exc)


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser()
    cli.add_argument('--root',type=Path,default=Path.home()/'Videos'/'AI Director')
    commands = cli.add_subparsers(dest='action',required=True)
    commands.add_parser('laptop')
    for mode in ('edit','queue','work','receive','return','resolve'):
        sub = commands.add_parser(mode)
        if mode in ('edit','queue','return','resolve'):
            sub.add_argument('path',type=Path)
        if mode in ('receive','return'):
            sub.add_argument('--address',required=True)
            sub.add_argument('--ble',action='store_true')
        if mode in ('queue','receive'):
            sub.add_argument('--look',choices=['travel','food','adventure','cinematic'],default='travel')
        if mode=='receive':
            sub.add_argument('--render',action='store_true')
        if mode=='edit':
            sub.add_argument('--headless',action='store_true')
    args = cli.parse_args()
    base = args.root.resolve()
    base.mkdir(parents=True,exist_ok=True)
    if args.action=='laptop':
        return laptop(base)
    if args.action=='edit':
        serve(args.path.resolve(strict=True),base/'Edits',not args.headless)
    elif args.action=='resolve':
        from linux_resolve import convert
        source = convert(args.path,base)
        plan = execute(source,base,'handoff',{})
        result = execute(source,base/'Edits','render',plan)
        print(base/'Edits'/result['id']/'Sources.fcpxml')
    elif args.action=='queue':
        print(enqueue(base,args.path,args.look))
    elif args.action=='work':
        return bool(drain(base))
    else:
        from linux_peer import serve as transfer
        if args.action=='receive':
            folder = transfer(args.address,base/'Inbox',ble=args.ble)
            print(folder)
            if args.render:
                print(enqueue(base,folder,args.look))
                return bool(drain(base))
        else:
            from phone_export import prepare
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'Phone.mp4'
                prepare(args.path,path)
                transfer(args.address,base,path,ble=args.ble)
                print('Verified on phone')


if __name__=='__main__':
    raise SystemExit(main())
