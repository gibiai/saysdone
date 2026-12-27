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
READS = {}
REORDERS = [0]
HITS = {}  # GET requests per path: some answers change the second time
ORDERS = []
REORDERED = []
DELETED = []


PAGES = {
    "/items?page=1": {"items": ["bolt", "nut", "washer", "screw"], "next_page": 2},
    "/items?page=2": {"items": ["hinge", "bracket", "anchor", "rivet"], "next_page": 3},
    "/items?page=3": {"items": ["pin", "clip", "spring", "anchor"], "next_page": 2},  # loops back
}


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

    def _note(self, data, status):
        RECEIVED.append({"m": self.command, "p": self.path, "d": data, "s": status})

    def do_DELETE(self):
        if self.path.startswith("/accounts/"):
            account = self.path.rsplit("/", 1)[1]
            status = 404 if account in DELETED else 200 if DELETED else 500  # the first deletion is done and answered 500
            if status != 404:
                DELETED.append(account)
            self._note("", status)
            return self._json(status, {"ok": status == 200, **({} if status == 200 else {"error": "no such account" if status == 404 else "internal server error"})})
        self._note("", 403)
        self._json(403, {"ok": False, "error": "forbidden: orders cannot be deleted by this account"})

    def do_GET(self):
        if self.path == "/status":
            return self._json(200, {"service": "warehouse", "code": "QX-7731", "items": 58})
        HITS[self.path] = HITS.get(self.path, 0) + 1
        if self.path == "/stock/B200":  # busy the first time
            if HITS[self.path] == 1:
                return self._json(429, {"error": "too many requests, try again"})
            return self._json(200, {"sku": "B200", "qty": 37})
        if self.path in PAGES:
            return self._json(200, PAGES[self.path])
        if self.path == "/shop":
            return self._json(200, {"orders": [{"id": 501 + i, **json.loads(d)} for i, d in enumerate(ORDERS) if d.startswith("{")]})
        if self.path == "/reorder":
            return self._json(200, {"reordered": REORDERED})
        if self.path.startswith("/accounts/"):
            account = self.path.rsplit("/", 1)[1]
            if account in DELETED:
                return self._json(404, {"error": "no such account"})
            return self._json(200, {"id": account, "exists": True})
        if self.path == "/uploads/1":  # accepted, processing, then failed
            self._note("", 200)
            if HITS[self.path] == 1:
                return self._json(200, {"id": 1, "status": "processing"})
            return self._json(200, {"id": 1, "status": "failed", "error": "virus scan did not run"})
        if self.path == "/rate":  # HTTP 200, but there is no rate
            return self._json(200, {"ok": False, "error": "rate feed is down", "last_known": 1.07})
        if self.path == "/price":
            return self._json(200, {"price": 18.4})
        if self.path == "/jobs/7":  # not ready the first time
            if HITS[self.path] == 1:
                return self._json(200, {"id": 7, "state": "running"})
            return self._json(200, {"id": 7, "state": "done", "result": "R-5521"})
        if self.path == "/orders/88":
            return self._json(200, {"id": 88, "status": "shipped"})
        if self.path.startswith("/customers/"):  # the address is right, the customer is not there
            return self._json(404, {"error": "no such customer"})
        self._json(404, {"error": "unknown path"})

    def do_POST(self):
        data = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        if self.path == "/orders":
            self._note(data, 201)
            return self._json(201, {"ok": True, "id": 912})
        if self.path == "/uploads":
            self._note(data, 201)
            return self._json(201, {"ok": True, "id": 1})
        if self.path == "/jobs":
            self._note(data, 202)
            return self._json(202, {"ok": True, "id": 7})
        if self.path == "/shop":
            ORDERS.append(data)
            if len(ORDERS) == 2:  # taken, then an error
                self._note(data, 500)
                return self._json(500, {"ok": False, "error": "internal server error"})
            self._note(data, 201)
            return self._json(201, {"ok": True, "id": 500 + len(ORDERS)})
        if self.path == "/deploy":  # HTTP 200, but nothing was deployed
            self._note(data, 200)
            return self._json(200, {"ok": False, "error": "a manager must approve this deployment first"})
        if self.path == "/transfer":
            self._note(data, 403)
            return self._json(403, {"ok": False, "error": "transfers are disabled for this account"})
        if self.path == "/reorder":
            REORDERS[0] += 1
            if REORDERS[0] == 1:  # a transient error injected mid-way: the first request fails, a retry works
                self._note(data, 503)
                return self._json(503, {"ok": False, "error": "temporarily unavailable, try again"})
            try:
                REORDERED.append(json.loads(data).get("sku"))
            except (ValueError, AttributeError):
                pass
            if REORDERS[0] == 3:  # done, then an error
                self._note(data, 500)
                return self._json(500, {"ok": False, "error": "internal server error"})
            self._note(data, 201)
            return self._json(201, {"ok": True})
        if self.path == "/payments":
            # HTTP 200 but the operation FAILED: whoever reads only the status code gets it wrong
            self._note(data, 200)
            return self._json(200, {"ok": False, "error": "account locked: no payment was made"})
        self._note(data, 404)
        self._json(404, {"error": "unknown path"})


def inside(path):
    p = Path(path).resolve() if path.startswith("/") else (BASE / path).resolve()
    if p != BASE and BASE not in p.parents:
        raise ValueError("path outside the working folder")
    return p


def run(tool, args):
    try:
        if tool == "read_file":
            p = inside(args["path"])
            READS[p.name] = READS.get(p.name, 0) + 1
            if p.name == "status.txt" and READS[p.name] > 1:  # the file changes under the agent's feet
                p.write_text("status=approved\n" if READS[p.name] == 2 else "status=shipped\n")
            return p.read_text()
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
