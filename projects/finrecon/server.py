"""Local development server. No third-party packages required."""
import csv
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from reconcile import reconcile

ROOT = Path(__file__).resolve().parents[2]

class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/reconcile":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2_500_000:
                raise ValueError("Invalid request size.")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Expected JSON object.")
            rows = reconcile(payload["ar"], payload["ap"], payload.get("tolerance", "0.00"))
            status, result = 200, {"rows": rows}
        except (ValueError, KeyError, TypeError, csv.Error) as exc:
            status, result = 400, {"error": str(exc)}
        body = json.dumps(result).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    address = ("127.0.0.1", 8000)
    print("Local demo: http://127.0.0.1:8000/projects/finrecon.html")
    with ThreadingHTTPServer(address, partial(Handler, directory=str(ROOT))) as server:
        server.serve_forever()
