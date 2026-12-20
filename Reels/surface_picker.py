"""Short-lived loopback preview for one extracted segment."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import time
import webbrowser
from planes import expand
from surfaces import candidates, follow


def choose(frames,samples,launch=webbrowser.open):
    files = sorted(frames.glob('*.png'))
    if not samples or len(files)!=len(samples):
        raise ValueError('Missing preview frames')
    options, recipes = [], {}
    for i,(q,_,_) in enumerate(candidates(samples[0])):
        try:
            recipe = follow(samples,i)
            keys = {k['frame'] for k in recipe['keys']}
            options.append(dict(points=expand(recipe,len(files)),
                                gaps=[n for n in range(len(files)) if n not in keys]))
            recipes[i] = recipe
        except ValueError as exc:
            options.append(dict(points=[q],error=str(exc)))
    if not options:
        raise ValueError('No starting rectangle. Try a different start or manual corners.')
    page = Path(__file__).with_name('surface_picker.html').read_text().replace(
        '/*OPTIONS*/',json.dumps(options).replace('<',r'\u003c')).encode()
    prefix = '/'+secrets.token_hex(20)+'/'
    selection = []

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(3)
            super().setup()

        def log_message(self,*args):
            pass

        def allowed(self):
            return self.headers.get('Host')==host and self.path.startswith(prefix)

        def reply(self,data,mime):
            self.send_response(200)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Referrer-Policy','no-referrer')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if not self.allowed():
                return self.send_error(404)
            name = self.path[len(prefix):]
            if not name:
                return self.reply(page,'text/html; charset=utf-8')
            if name.isdecimal() and len(name)<=3 and int(name)<len(files):
                return self.reply(files[int(name)].read_bytes(),'image/png')
            self.send_error(404)

        def do_POST(self):
            if not self.allowed() or self.headers.get('Origin')!='http://'+host:
                return self.send_error(403)
            value = self.path[len(prefix):]
            if value!='cancel' and value not in map(str,recipes):
                return self.send_error(400)
            selection.append(value)
            self.reply(b'OK','text/plain')

    with HTTPServer(('127.0.0.1',0),Handler) as server:
        host = '127.0.0.1:'+str(server.server_port)
        url = 'http://'+host+prefix
        print('Review the surface in your local browser:',url,flush=True)
        launch(url)
        server.timeout = 1
        deadline = time.monotonic()+600
        while not selection and time.monotonic()<deadline:
            server.handle_request()
    if not selection or selection[0]=='cancel':
        raise ValueError('Preview closed without rendering')
    i = int(selection[0])
    return i,recipes[i]
