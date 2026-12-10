"""Local-only FinRecon 2.0 API. Standard library, Python 3.10+."""
import argparse
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from store import connect,create_run,get_run,list_runs,advance
from report import workbook

ROOT=Path(__file__).resolve().parents[2]
class Handler(SimpleHTTPRequestHandler):
    def send_payload(self,status,data,mime="application/json",filename=None):
        body=json.dumps(data).encode() if mime=="application/json" else data
        self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store")
        if filename: self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if not self.path.startswith("/api/v2/"): return super().do_GET()
        db=connect(self.server.db_path)
        try:
            if self.path=="/api/v2/runs": self.send_payload(200,list_runs(db));return
            m=re.fullmatch(r"/api/v2/runs/([0-9a-f]{32})(/report.xlsx)?",self.path)
            if not m: self.send_payload(404,{"error":"Not found"});return
            run=get_run(db,m[1])
            if m[2]: self.send_payload(200,workbook(run),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","finrecon-report.xlsx")
            else: self.send_payload(200,run)
        except ValueError as e: self.send_payload(400,{"error":str(e)})
        finally: db.close()
    def do_POST(self):
        if self.headers.get("Origin") not in (None,"http://127.0.0.1:8000","http://localhost:8000"):
            self.send_payload(403,{"error":"Origin not allowed"});return
        if self.headers.get_content_type()!="application/json":
            self.send_payload(415,{"error":"Expected JSON"});return
        db=connect(self.server.db_path)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=2500000: raise ValueError("Invalid payload size.")
            p=json.loads(self.rfile.read(size))
            if not isinstance(p,dict): raise ValueError("Expected JSON object.")
            if self.path=="/api/v2/runs": result=create_run(db,p)
            else:
                m=re.fullmatch(r"/api/v2/runs/([0-9a-f]{32})/advance",self.path)
                if not m: self.send_payload(404,{"error":"Not found"});return
                result=advance(db,m[1],p)
            self.send_payload(200,result)
        except (ValueError,TypeError,KeyError) as e: self.send_payload(400,{"error":str(e)})
        finally: db.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--db",default=str(Path.home()/".finrecon-v2.sqlite3"));args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",8000),partial(Handler,directory=str(ROOT))) as server:
        server.db_path=args.db
        print("Open http://127.0.0.1:8000/projects/finrecon-v2.html")
        server.serve_forever()
