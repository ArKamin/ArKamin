"""Integration tests for the web UI server, driven over real HTTP."""

from __future__ import annotations

import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from arkamin.server import Handler


class _Target(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence
        pass

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Server", "lighttpd/1.4")
            self.end_headers()
            self.wfile.write(b"<title>NAS</title>")
        elif self.path in ("/admin", "/server-status"):
            self.send_response(401)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()


@pytest.fixture
def target():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Target)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield port
    finally:
        httpd.shutdown()


@pytest.fixture
def web():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    Handler.quiet = True
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()


def _read_stream(url):
    events = []
    with urllib.request.urlopen(url, timeout=15) as stream:
        for raw in stream:
            line = raw.decode().strip()
            if line.startswith("data:"):
                ev = json.loads(line[5:].strip())
                events.append(ev)
                if ev["type"] == "done":
                    break
    return events


def test_serves_landing_page(web):
    body = urllib.request.urlopen(web + "/").read()
    assert b"ArKamin" in body
    assert urllib.request.urlopen(web + "/app.js").status == 200
    assert urllib.request.urlopen(web + "/styles.css").status == 200


def test_full_scan_flow(web, target):
    req = urllib.request.Request(
        web + "/api/scan",
        data=json.dumps({"target": "127.0.0.1", "ports": str(target)}).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = json.loads(urllib.request.urlopen(req).read())
    job = started["job_id"]
    assert started["hosts"] == 1 and started["ports"] == 1

    events = _read_stream(web + f"/api/scan/{job}/stream")
    types = [e["type"] for e in events]
    assert types[0] == "start" and types[-1] == "done"

    services = [e for e in events if e["type"] == "service"]
    assert services and services[0]["server"] == "lighttpd/1.4"
    assert services[0]["title"] == "NAS"

    findings = {e["path"]: e["status"] for e in events if e["type"] == "finding"}
    assert findings.get("/admin") == 401
    assert findings.get("/server-status") == 401

    summary = events[-1]["summary"]
    assert summary["web_services"] == 1
    assert summary["findings"] == 2


def test_bad_target_returns_400(web):
    req = urllib.request.Request(
        web + "/api/scan",
        data=json.dumps({"target": "not-an-ip"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(req)
    assert exc.value.code == 400
