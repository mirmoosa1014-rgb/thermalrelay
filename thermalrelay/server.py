"""Loopback-only interactive replay server. No external services or hardware access."""
import argparse,json,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .model import load
from .simulation import compare
ROOT=Path(__file__).resolve().parents[1]

def create_server(port=8769):
    model=load(ROOT/'results/thermal.json')
    selected=json.loads((ROOT/'results/benchmark.json').read_text())['selected']
    gate=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(5)
        def reply(self,status,data,kind='application/json'):
            body=data if isinstance(data,bytes) else json.dumps(data,allow_nan=False).encode()
            self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(body)
        def do_GET(self):
            routes={'/':('web/index.html','text/html; charset=utf-8'),'/app.js':('web/app.js','text/javascript'),'/style.css':('web/style.css','text/css'),'/api/demo':('results/demo.json','application/json'),'/api/benchmark':('results/benchmark.json','application/json')}
            route=routes.get(urlsplit(self.path).path)
            if not route:return self.reply(404,{'error':'Not found'})
            self.reply(200,(ROOT/route[0]).read_bytes(),route[1])
        def do_POST(self):
            if self.path!='/api/run':return self.reply(404,{'error':'Not found'})
            allowed={f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}
            if self.headers.get('Origin') not in allowed:return self.reply(403,{'error':'Local same-origin requests only'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'error':'Expected application/json'})
            if self.headers.get_all('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:
                return self.reply(400,{'error':'Expected one Content-Length and no Transfer-Encoding'})
            try:length=int(self.headers.get('Content-Length','0'))
            except ValueError:return self.reply(400,{'error':'Invalid content length'})
            if not 1<=length<=1024:return self.reply(413,{'error':'Request must be 1–1024 bytes'})
            if not gate.acquire(blocking=False):return self.reply(429,{'error':'Replay already in progress'})
            try:
                raw=self.rfile.read(length)
                if len(raw)!=length:raise ValueError('Incomplete request')
                data=json.loads(raw)
                if not isinstance(data,dict) or set(data)!={'seed','family'}:raise ValueError('Expected seed and family only')
                result=compare(model,data['seed'],data['family'],selected['margin'],selected['headroom'])
                self.reply(200,result)
            except (ValueError,TypeError,UnicodeError) as exc:self.reply(400,{'error':str(exc)})
            except TimeoutError:self.reply(408,{'error':'Request timed out'})
            finally:gate.release()
        def log_message(self,*args):pass
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8769);args=p.parse_args()
    with create_server(args.port) as server:
        print(f'ThermalRelay: http://127.0.0.1:{server.server_port}',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
