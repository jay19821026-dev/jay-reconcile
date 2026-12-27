from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from tempfile import TemporaryDirectory
import json, webbrowser
from reconcile import load_csv, reconcile
ROOT=Path(__file__).parent/'ui'
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT),**kw)
    def do_GET(self):
        if self.path in ('/','/index.html'):
            body=(ROOT/'index.html').read_text(encoding='utf-8').replace('</body>','<script src="brand.js"></script></body>').encode('utf-8')
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(body)
        else: super().do_GET()
    def do_POST(self):
        if self.path!='/api/reconcile': self.send_error(404); return
        try:
            data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            with TemporaryDirectory() as tmp:
                rows=[]
                for side in ('store','settlement'):
                    p=Path(tmp)/f'{side}.csv'; p.write_text(data[side],encoding='utf-8',newline=''); rows.append(load_csv(p,side))
                diffs,summary=reconcile(*rows)
            result={'diffs':diffs,'summary':summary}; code=200
        except (ValueError,KeyError) as e: result={'error':str(e)}; code=400
        body=json.dumps(result,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.end_headers(); self.wfile.write(body)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler); print('http://127.0.0.1:8765'); webbrowser.open('http://127.0.0.1:8765'); server.serve_forever()
