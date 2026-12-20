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


def drain(base):
    failed = 0
    for pending in sorted((base/'Queue').glob('*.pending'),key=lambda p:p.name):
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
            job.write_text(json.dumps(spec))
            print(base/'Edits'/result['id'])
            job.rename(job.with_suffix('.done'))
        except Exception as exc:
            print('Failed',job.stem,str(exc))
            job.rename(job.with_suffix('.failed'))
            failed += 1
    return failed


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser()
    cli.add_argument('--root',type=Path,default=Path.home()/'Videos'/'AI Director')
    commands = cli.add_subparsers(dest='action',required=True)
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
