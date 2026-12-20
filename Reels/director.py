"""Local transport and FFmpeg adapter for the Reels v1 contract."""
import base64
import social
import argparse
import re
import webbrowser
from stories import LocalLabels, stories
import json
import math
import subprocess
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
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


def thumbnail(folder, request):
    if not isinstance(request, dict) or not isinstance(request.get("file"), str):
        raise ValueError("Expected a filename")
    path = media(folder).get(request["file"])
    start = request.get("start", 0)
    if path is None or type(start) not in (int, float) or not 0 <= start <= 86400:
        raise ValueError("Unknown file or invalid start")
    seek = [] if path.suffix.lower() in STILLS else ["-ss", str(start)]
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", *seek, "-i", str(path),
        "-frames:v", "1", "-vf", "scale=180:320:force_original_aspect_ratio=increase,crop=180:320,setsar=1",
        "-c:v", "mjpeg", "-f", "image2pipe", "pipe:1"], timeout=10)
    if not data:
        raise ValueError("No frame at that time")
    return data


def vision_labels(folder, candidates):
    """Optional Mac provider. Failure leaves manual labels and local rules available."""
    import platform
    import shutil
    if platform.system() != "Darwin" or not shutil.which("swift"):
        return {}, "Apple Vision needs macOS and the Swift toolchain."
    images = {}
    for shot in recommend(candidates, 25):
        try:
            jpeg = thumbnail(folder, dict(shot, start=shot["start"]+shot["seconds"]/2))
            images[shot["file"]] = base64.b64encode(jpeg).decode("ascii")
        except (ValueError, subprocess.SubprocessError):
            continue
    try:
        raw = subprocess.check_output(["swift",str(Path(__file__).with_name("VisionLabels.swift"))],
                                      input=json.dumps(images).encode(), timeout=120)
        tags = json.loads(raw)
        return tags, f"Vision returned labels for {sum(bool(v) for v in tags.values())} shots."
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}, "Vision unavailable. Using manual tags or filename order."


def execute(folder, output, action, body, progress=None):
    files = media(folder)
    if not isinstance(body, dict):
        raise ValueError("Expected JSON object")
    if action == "handoff":
        manifest = folder / "shots.json"
        if manifest.is_symlink():
            raise ValueError("Use a local shots.json file")
        if not manifest.is_file():
            return {"available":False}
        if manifest.stat().st_size > 65536:
            raise ValueError("Shot list exceeds 64 KiB")
        saved = json.loads(manifest.read_text(encoding="utf-8"))
        restored = execute(folder, output, "restore", {"shots":saved})
        return dict(available=True, **restored)
    if action in ("recommend", "stories"):
        candidates, skipped = [], []
        for name, path in files.items():
            try:
                candidates.append(sample(path))
            except (ValueError, subprocess.SubprocessError):
                skipped.append(name)
        if action == "stories":
            tag_file = folder / "labels.json"
            tags = {}
            if tag_file.is_file() and not tag_file.is_symlink():
                tags = json.loads(tag_file.read_text())
                if not isinstance(tags, dict):
                    raise ValueError("labels.json must map filenames to arrays of tags")
            note = ""
            if body.get("vision") is True:
                automatic, note = vision_labels(folder, candidates)
                tags = {**automatic, **tags}
            return dict(providerNote=note, stories=stories(candidates, LocalLabels(tags), body.get("limit",25)),
                        files=list(files), effects=list(effects), skipped=skipped)
        return dict(shots=recommend(candidates, body.get("limit",15)), skipped=skipped,
                    files=list(files), effects=list(effects))
    shots = body.get("shots")
    if action not in ("render", "restore") or not isinstance(shots,list) or not 1 <= len(shots) <= 25:
        raise ValueError("Supply 1 to 25 shots")
    for shot in shots:
        if (not isinstance(shot,dict) or not isinstance(shot.get("file"),str)
                or shot["file"] not in files or shot.get("effect","cut") not in list(effects)):
            raise ValueError("Unknown media or effect")
        for key, low, high in [("seconds",1/30,60),("start",0,86400)]:
            v = shot.get(key,low)
            if type(v) not in (float,int) or not low <= v <= high:
                raise ValueError("Invalid "+key)
    if action == "restore":
        normalized = [dict({"seconds":2,"start":0,"effect":"cut"}, **shot) for shot in shots]
        return dict(shots=normalized, files=list(files), skipped=[], effects=list(effects))
    settings = social.options(body["social"]) if "social" in body else None
    target = output / uuid.uuid4().hex
    build(folder, target, shots,progress=progress)
    response = dict(id=target.name, preview="preview.mp4", timeline="Reel.fcpxml")
    if settings:
        report = social.export(folder,target,shots,settings)
        response.update(social="Social.mp4",cover="Cover.jpg",coverShot=report["coverShot"])
    return response


def serve(folder, output, launch=False, hub=None):
    ready = set()
    class API(BaseHTTPRequestHandler):
        def reply(self, status, data, mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Frame-Options","DENY")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") != address or self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.send_error(403)
            if hub:
                if self.path=='/':
                    return self.reply(200,Path(__file__).with_name('dashboard.html').read_bytes(),'text/html; charset=utf-8')
                if self.path=='/desk/library':
                    return self.reply(200,json.dumps(hub.library()).encode())
                if self.path in ('/desk/status','/desk/report','/desk/projects'):
                    data = hub.projects() if self.path=='/desk/projects' else hub.snapshot(self.path=='/desk/report')
                    return self.reply(200,json.dumps(data).encode())
                poster = re.fullmatch('/desk/poster/([a-f0-9]{20})',self.path)
                if poster:
                    try:
                        return self.reply(200,hub.poster(poster[1]),'image/jpeg')
                    except (ValueError,OSError,subprocess.SubprocessError):
                        return self.send_error(404)
                if re.fullmatch('/edit/[a-f0-9]{20}',self.path):
                    return self.reply(200,Path(__file__).with_name('index.html').read_bytes(),'text/html; charset=utf-8')
            match = re.fullmatch(r"/v1/(preview|social|cover)/([0-9a-f]{32})", self.path)
            directory = None
            if match and match[2] in ready:
                directory = output/match[2]
            elif hub and match and match[1]!='preview':
                directory = hub.output(match[2])
            if directory:
                name = {"social":"Social.mp4","cover":"Cover.jpg","preview":"preview.mp4"}[match[1]]
                video = directory / name
                if not video.is_file() or video.is_symlink() or video.parent.is_symlink():
                    return self.send_error(404)
                if name == "Cover.jpg":
                    return self.reply(200,video.read_bytes(),"image/jpeg")
                size = video.stat().st_size
                first, last = 0, size-1
                requested = self.headers.get("Range")
                if requested:
                    parts = re.fullmatch(r"bytes=([0-9]{1,16})-([0-9]{0,16})", requested)
                    if not parts:
                        return self.send_error(416)
                    first = int(parts[1])
                    last = min(last, int(parts[2] or last))
                    if first > last:
                        return self.send_error(416)
                self.send_response(206 if requested else 200)
                if requested:
                    self.send_header("Content-Range",f"bytes {first}-{last}/{size}")
                self.send_header("Content-Type","video/mp4")
                self.send_header("Accept-Ranges","bytes")
                self.send_header("Cache-Control","no-store")
                self.send_header("Content-Length",str(last-first+1))
                self.end_headers()
                with video.open("rb") as stream:
                    stream.seek(first)
                    while first <= last:
                        block = stream.read(min(65536,last-first+1))
                        if not block:
                            break
                        self.wfile.write(block)
                        first += len(block)
                return
            if self.path != "/":
                return self.send_error(404)
            self.reply(200, Path(__file__).with_name("index.html").read_bytes(),"text/html; charset=utf-8")

        def do_POST(self):
            if (self.headers.get("Host") != address or
                    self.headers.get("Origin") not in (None,"http://"+address) or
                    self.headers.get_content_type() != "application/json" or
                    not (hub and self.path in ("/desk/action","/desk/pair","/desk/interpret")) and self.path not in ("/v1/recommend","/v1/handoff","/v1/stories","/v1/render","/v1/thumbnail","/v1/restore")):
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length","0"))
                if not 0 < size <= 65536:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(size))
                if hub and self.path in ('/desk/action','/desk/pair','/desk/interpret'):
                    if self.headers.get('Origin')!='http://'+address:
                        return self.send_error(403)
                    if self.path=='/desk/interpret':
                        from brief import parse
                        plan = parse(body.get('brief') if isinstance(body,dict) else None)
                        return self.reply(200,json.dumps(plan).encode())
                    if self.path=='/desk/pair':
                        return self.reply(200,json.dumps(hub.pairing.handle(body)).encode())
                    hub.action(body)
                    return self.reply(200,b'{}')
                project = hub.folder(self.headers.get('X-Project')) if hub else folder
                if self.path == "/v1/thumbnail":
                    return self.reply(200, thumbnail(project, body), "image/jpeg")
                result = execute(project,output,self.path.split("/")[-1],body)
                if "id" in result:
                    ready.add(result["id"])
                self.reply(200,json.dumps(result).encode())
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                self.reply(400,json.dumps({"error":str(error) if isinstance(error,ValueError)
                                           else "Media processing failed. Check terminal."}).encode())
    address = "127.0.0.1:8765"
    with (ThreadingHTTPServer if hub else HTTPServer)(("127.0.0.1",8765),API) as server:
        print("Open http://"+address,flush=True)
        if launch:
            webbrowser.open("http://"+address)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("action",choices=["serve","recommend","render","stories"])
    parser.add_argument("--open",action="store_true")
    args = parser.parse_args()
    source = args.folder.resolve(strict=True)
    if args.action == "serve":
        serve(source,args.output.resolve(),args.open)
    else:
        import sys
        request = json.load(sys.stdin) if args.action == "render" else {}
        print(json.dumps(execute(source,args.output.resolve(),args.action,request),indent=2))
