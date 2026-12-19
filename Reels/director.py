"""Local transport and FFmpeg adapter for the Reels v1 contract."""
import argparse
import json
import math
import subprocess
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from planner import recommend
from reel import build, effects

STILLS = {".jpg", ".jpeg", ".png"}


def media(folder):
    return {p.name:p for p in sorted(folder.iterdir()) if p.is_file() and not p.is_symlink()
            and p.suffix.lower() in STILLS | {".mov", ".mp4", ".m4v"}}


def sample(path):
    duration = 2.0
    if path.suffix.lower() not in STILLS:
        duration = float(subprocess.check_output([
            "ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=duration",
            "-of","csv=p=0",str(path)], timeout=30))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid duration")
    samples = []
    for fraction in (0, .25, .5, .75, 1):
        start = round(max(0, duration-2)*fraction, 3)
        if samples and start == samples[-1][0]:
            continue
        seek = [] if path.suffix.lower() in STILLS else ["-ss",str(start+min(1,duration/2))]
        frame = subprocess.check_output(["ffmpeg","-nostdin","-v","error",*seek,"-i",str(path),
            "-frames:v","1","-vf","scale=18:32:force_original_aspect_ratio=increase,crop=18:32",
            "-pix_fmt","gray","-f","rawvideo","pipe:1"], timeout=30)
        if len(frame) == 576:
            samples.append((start, frame))
    if not samples:
        raise ValueError("No frame")
    return path.name, duration, samples


def execute(folder, output, action, body):
    files = media(folder)
    if not isinstance(body, dict):
        raise ValueError("Expected JSON object")
    if action == "recommend":
        candidates, skipped = [], []
        for name, path in files.items():
            try:
                candidates.append(sample(path))
            except (ValueError, subprocess.SubprocessError):
                skipped.append(name)
        return dict(shots=recommend(candidates, body.get("limit",15)), skipped=skipped,
                    files=list(files), effects=list(effects))
    shots = body.get("shots")
    if action != "render" or not isinstance(shots,list) or not 1 <= len(shots) <= 25:
        raise ValueError("Supply 1 to 25 shots")
    for shot in shots:
        if (not isinstance(shot,dict) or not isinstance(shot.get("file"),str)
                or shot["file"] not in files or shot.get("effect","cut") not in list(effects)):
            raise ValueError("Unknown media or effect")
        for key, low, high in [("seconds",1/30,60),("start",0,86400)]:
            v = shot.get(key,low)
            if type(v) not in (float,int) or not low <= v <= high:
                raise ValueError("Invalid "+key)
    target = output / uuid.uuid4().hex
    build(folder, target, shots)
    return dict(id=target.name, preview="preview.mp4", timeline="Reel.fcpxml")


def serve(folder, output):
    class API(BaseHTTPRequestHandler):
        def reply(self, status, data, mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("X-Frame-Options","DENY")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") != address or self.path != "/":
                return self.send_error(404)
            self.reply(200, Path(__file__).with_name("index.html").read_bytes(),"text/html; charset=utf-8")

        def do_POST(self):
            if (self.headers.get("Host") != address or
                    self.headers.get("Origin") not in (None,"http://"+address) or
                    self.headers.get_content_type() != "application/json" or
                    self.path not in ("/v1/recommend","/v1/render")):
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length","0"))
                if not 0 < size <= 65536:
                    raise ValueError("Invalid request size")
                result = execute(folder,output,self.path.split("/")[-1],json.loads(self.rfile.read(size)))
                self.reply(200,json.dumps(result).encode())
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                self.reply(400,json.dumps({"error":str(error) if isinstance(error,ValueError)
                                           else "Media processing failed. Check terminal."}).encode())
    address = "127.0.0.1:8765"
    with HTTPServer(("127.0.0.1",8765),API) as server:
        print("Open http://"+address,flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("action",choices=["serve","recommend","render"])
    args = parser.parse_args()
    source = args.folder.resolve(strict=True)
    if args.action == "serve":
        serve(source,args.output.resolve())
    else:
        import sys
        request = json.load(sys.stdin) if args.action == "render" else {}
        print(json.dumps(execute(source,args.output.resolve(),args.action,request),indent=2))
