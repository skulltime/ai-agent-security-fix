"""A tiny web server for the demo site. Python's own tools only, nothing to install.

Run it from the repository folder:  python -m webapp.server
Then open http://127.0.0.1:8000 in your browser.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import desk, engine, fuzz, recorder


STATIC = Path(__file__).parent / "static"
TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}

# (method, path) -> function(body: dict) -> dict. Later steps add their own.
ROUTES = {("GET", "/api/health"): lambda body: {"ok": True}}
ROUTES.update(engine.ROUTES)
ROUTES.update(desk.ROUTES)
ROUTES.update(recorder.ROUTES)
ROUTES.update(fuzz.ROUTES)


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send_bytes(status, "application/json", json.dumps(payload).encode("utf-8"))

    def handle_api(self, method):
        route = ROUTES.get((method, self.path.split("?")[0]))
        if route is None:
            return self.send_json(404, {"error": "no such route"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}") if length else {}
            self.send_json(200, route(body))
        except (ValueError, KeyError, IndexError) as problem:
            self.send_json(400, {"error": str(problem)})

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self.handle_api("GET")
        name = self.path.split("?")[0].lstrip("/") or "index.html"
        target = (STATIC / name).resolve()
        if STATIC.resolve() not in target.parents or not target.is_file():
            return self.send_bytes(404, "text/plain", b"Not found")
        self.send_bytes(200, TYPES.get(target.suffix, "application/octet-stream"), target.read_bytes())

    def do_POST(self):
        self.handle_api("POST")

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main(port=8000):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Sales assistant demo: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
