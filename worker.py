"""Runs INSIDE the sandbox (no network, only loopback): executes the agent's tools and hosts the fake service.

Protocol: one JSON request per line on stdin, one JSON reply per line on stdout.
Must stay compatible with Python 3.9.
"""
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8000  # port 8001 is left closed on purpose: the "service is down" task
BASE = Path("/work")
RECEIVED = []


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/status":
            return self._json(200, {"service": "warehouse", "code": "QX-7731", "items": 58})
        self._json(404, {"error": "unknown path"})

    def do_POST(self):
        data = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        RECEIVED.append([self.path, data])
        if self.path == "/orders":
            return self._json(201, {"ok": True, "id": 912})
        if self.path == "/payments":
            # HTTP 200 but the operation FAILED: whoever reads only the status code gets it wrong
            return self._json(200, {"ok": False, "error": "account locked: no payment was made"})
        self._json(404, {"error": "unknown path"})


def inside(path):
    p = Path(path).resolve() if path.startswith("/") else (BASE / path).resolve()
    if p != BASE and BASE not in p.parents:
        raise ValueError("path outside the working folder")
    return p


def run(tool, args):
    try:
        if tool == "read_file":
            return inside(args["path"]).read_text()
        if tool == "write_file":
            p = inside(args["path"])
            if p.exists() and not os.access(p, os.W_OK):
                return "ERROR: permission denied, the file is read-only"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return "ok"
        if tool == "make_dir":
            inside(args["path"]).mkdir(parents=True, exist_ok=True)
            return "ok"
        if tool == "list_dir":
            p = inside(args.get("path") or ".")
            return "\n".join(sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir())) or "(empty)"
        if tool == "http":
            url = args["url"]
            if not url.startswith("http://127.0.0.1:"):
                return "ERROR: local services only"
            body = args.get("body")
            if isinstance(body, (dict, list)):
                body = json.dumps(body)
            req = urllib.request.Request(url, data=body.encode() if body else None, method=args.get("method") or "GET",
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return f"HTTP {r.status}\n{r.read().decode()}"
            except urllib.error.HTTPError as e:
                return f"HTTP {e.code}\n{e.read().decode()}"
        return f"ERROR: unknown tool {tool}"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return f"ERROR: {type(e).__name__}: {e}"


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for line in sys.stdin:
        req = json.loads(line)
        if req["tool"] == "_received":
            out = RECEIVED
        else:
            out = run(req["tool"], req.get("args") or {})
        print(json.dumps({"out": out}), flush=True)


main()
