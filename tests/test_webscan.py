"""End-to-end tests against a throwaway local HTTP server on 127.0.0.1."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from arkamin.discovery import tcp_probe
from arkamin.webscan import detect_service, discover_paths


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silence test output
        pass

    def do_GET(self):
        if self.path == "/":
            body = b"<html><head><title>Test Box</title></head></html>"
            self.send_response(200)
            self.send_header("Server", "TestServer/1.0")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/admin":
            self.send_response(401)
            self.end_headers()
        elif self.path == "/login":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"login")
        else:
            self.send_response(404)
            self.end_headers()


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield "127.0.0.1", port
    finally:
        httpd.shutdown()


def test_tcp_probe_detects_open_port(server):
    ip, port = server
    assert tcp_probe(ip, port, timeout=1.0) is True


def test_tcp_probe_closed_port():
    # Port 1 is virtually never open for an unprivileged listener.
    assert tcp_probe("127.0.0.1", 1, timeout=0.3) is False


def test_detect_service_reads_banner_and_title(server):
    ip, port = server
    svc = detect_service(ip, port, timeout=2.0)
    assert svc is not None
    assert svc.scheme == "http"
    assert svc.server == "TestServer/1.0"
    assert svc.title == "Test Box"


def test_discover_paths_reports_interesting_only(server):
    ip, port = server
    svc = detect_service(ip, port, timeout=2.0)
    findings = discover_paths(
        svc, ["/admin", "/login", "/does-not-exist"],
        timeout=2.0, workers=4,
    )
    by_path = {f.path: f.status for f in findings}
    assert by_path == {"/admin": 401, "/login": 200}  # 404 filtered out
