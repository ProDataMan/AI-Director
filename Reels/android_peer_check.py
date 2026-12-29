"""Loopback harness that drives the real linux_peer for the Android JVM interop tests.

Usage:
  python3.13 android_peer_check.py fixture DIR [--large]
  python3.13 android_peer_check.py serve --root DIR --key-hex HEX --mode upload|return|review [--movie [LOOK=]FILE ...]
Prints "PORT <n>" once listening, then one JSON line: {"saved": folder} | {"sent": true} | {"error": type}.
"""
import argparse
import json
import socket
import subprocess
import sys
from pathlib import Path

import linux_peer as peer


def fixture(folder, large):
    folder.mkdir(parents=True, exist_ok=True)
    video = 'testsrc2=s=1280x720:r=30:d=2,noise=alls=60:allf=t' if large else 'testsrc2=s=180x320:r=30:d=1'
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'lavfi', '-i', video,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(folder / '001.mp4')], check=True)
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=180x320:d=1',
                    '-frames:v', '1', str(folder / '002.jpg')], check=True)


def serve(root, key, mode, movies):
    with socket.create_server(('127.0.0.1', 0)) as listener:
        listener.settimeout(30)
        print('PORT', listener.getsockname()[1], flush=True)
        conn, _ = listener.accept()
        try:
            with conn:
                conn.settimeout(15)  # same as linux_peer.serve: handshake and proof must finish in 15 s
                with peer.context(key).wrap_socket(conn, server_side=True) as s:
                    peer.authenticate(s, key)
                    s.settimeout(90)
                    if mode == 'upload':
                        return {'saved': str(peer.accept(s, root))}
                    if mode == 'return':
                        peer.offer(s, Path(movies[0]))
                    else:
                        peer.offer(s, {k: Path(v) for k, v in (m.split('=', 1) for m in movies)})
                    return {'sent': True}
        except (EOFError, OSError, ValueError) as exc:
            return {'error': type(exc).__name__}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    fix = sub.add_parser('fixture')
    fix.add_argument('folder', type=Path)
    fix.add_argument('--large', action='store_true')
    srv = sub.add_parser('serve')
    srv.add_argument('--root', type=Path, required=True)
    srv.add_argument('--key-hex', required=True)
    srv.add_argument('--mode', choices=('upload', 'return', 'review'), required=True)
    srv.add_argument('--movie', nargs='*', default=[])
    args = parser.parse_args()
    if args.command == 'fixture':
        fixture(args.folder, args.large)
        return
    print(json.dumps(serve(args.root, bytes.fromhex(args.key_hex), args.mode, args.movie)), flush=True)


if __name__ == '__main__':
    sys.exit(main())
