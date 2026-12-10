"""FinLedger local JSON API. Python 3.10+, no dependencies."""
import argparse,json,re
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from ledger import connect,post,reverse,close,state,trial_balance
ROOT=Path(__file__).resolve().parents[2]
class Handler(SimpleHTTPRequestHandler):
    def send_json(self,code,data):
        b=json.dumps(data).encode()
        self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if not self.path.startswith("/api/ledger/"): return super().do_GET()
        db=connect(self.server.db_path)
        try:
            if self.path=="/api/ledger/state": self.send_json(200,state(db))
            elif re.fullmatch(r"/api/ledger/trial/[0-9]{4}-[0-9]{2}",self.path): self.send_json(200,trial_balance(db,self.path.rsplit("/",1)[1]))
            else: self.send_json(404,{"error":"Not found"})
        except ValueError as e: self.send_json(400,{"error":str(e)})
        finally: db.close()
    def do_POST(self):
        if self.headers.get("Origin") not in (None,"http://127.0.0.1:8001","http://localhost:8001") or self.headers.get_content_type()!="application/json":
            self.send_json(403,{"error":"Local JSON requests only"});return
        db=connect(self.server.db_path)
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=1000000: raise ValueError("Invalid request size.")
            p=json.loads(self.rfile.read(n))
            if not isinstance(p,dict): raise ValueError("Expected JSON object.")
            if self.path=="/api/ledger/post": post(db,p)
            elif self.path=="/api/ledger/close": close(db,p.get("period"))
            elif (m:=re.fullmatch(r"/api/ledger/reverse/([0-9]+)",self.path)): reverse(db,int(m[1]),p)
            else: self.send_json(404,{"error":"Not found"});return
            self.send_json(200,state(db))
        except (ValueError,TypeError,KeyError) as e: self.send_json(400,{"error":str(e)})
        finally: db.close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",default=str(Path.home()/".finledger.sqlite3"));args=p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",8001),partial(Handler,directory=str(ROOT))) as s:
        s.db_path=args.db;print("Open http://127.0.0.1:8001/projects/finledger.html");s.serve_forever()
