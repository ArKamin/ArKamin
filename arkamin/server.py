"""Local web UI for ArKamin.

Serves a small single-page application and a JSON/SSE API that drives the
scanner. The server binds to localhost by default, so only the user running it
can reach the UI.

    python -m arkamin.server          # then open http://127.0.0.1:8765/
    arkamin-web                       # same, also opens the browser

Authorised use only — scan only networks/devices you own or may test.
"""

from __future__ import annotations

import argparse
import json
import threading
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import urlparse

from . import __version__
from .discovery import tcp_probe
from .targets import order_ports, parse_ports, parse_targets
from .webscan import detect_service, discover_paths
from .wordlist import load_wordlist, parse_wordlist

_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
}


# --------------------------------------------------------------------------- #
# Scan jobs
# --------------------------------------------------------------------------- #
class Job:
    """A running scan. Events are buffered so a client can (re)connect and
    replay the full history, then follow live updates."""

    def __init__(self, ips: list[str], ports: list[int], paths: list[str],
                 *, connect_timeout: float, http_timeout: float,
                 scan_workers: int, http_workers: int):
        self.id = uuid.uuid4().hex
        self.ips = ips
        self.ports = order_ports(ports)
        self.paths = paths
        self.connect_timeout = connect_timeout
        self.http_timeout = http_timeout
        self.scan_workers = scan_workers
        self.http_workers = http_workers

        self.events: list[dict] = []
        self.cond = threading.Condition()
        self.finished = False
        self.cancelled = False

    def emit(self, event: dict) -> None:
        with self.cond:
            self.events.append(event)
            self.cond.notify_all()

    def finish(self, summary: dict) -> None:
        with self.cond:
            self.events.append({"type": "done", "summary": summary})
            self.finished = True
            self.cond.notify_all()

    def cancel(self) -> None:
        with self.cond:
            self.cancelled = True
            self.cond.notify_all()


def _run_job(job: Job) -> None:
    total = len(job.ips) * len(job.ports)
    job.emit({
        "type": "start",
        "hosts": len(job.ips),
        "ports": len(job.ports),
        "total_probes": total,
        "paths": len(job.paths),
    })

    counter = {"done": 0, "open": 0, "web": 0, "findings": 0}
    lock = threading.Lock()

    def probe(ip: str, port: int) -> None:
        if job.cancelled:
            return
        try:
            if not tcp_probe(ip, port, job.connect_timeout):
                return
            with lock:
                counter["open"] += 1
            service = detect_service(ip, port, timeout=job.http_timeout)
            if service is None:
                job.emit({"type": "open_port", "ip": ip, "port": port})
                return
            with lock:
                counter["web"] += 1
            job.emit({
                "type": "service", "ip": ip, "port": port,
                "scheme": service.scheme, "server": service.server,
                "title": service.title,
            })
            if job.paths and not job.cancelled:
                findings = discover_paths(
                    service, job.paths,
                    timeout=job.http_timeout, workers=job.http_workers,
                )
                with lock:
                    counter["findings"] += len(findings)
                for f in findings:
                    job.emit({
                        "type": "finding", "ip": ip, "port": port,
                        "scheme": service.scheme, "path": f.path,
                        "status": f.status, "length": f.length,
                        "location": f.location,
                    })
        finally:
            with lock:
                counter["done"] += 1
                done = counter["done"]
            job.emit({"type": "progress", "done": done, "total": total})

    # Submit port 80 (then 443) first; the rest follow.
    pairs = [(ip, port) for port in job.ports for ip in job.ips]
    try:
        with ThreadPoolExecutor(max_workers=job.scan_workers) as pool:
            futures = [pool.submit(probe, ip, port) for ip, port in pairs]
            for fut in as_completed(futures):
                fut.result()  # surface unexpected errors
    except Exception as exc:  # pragma: no cover - defensive
        job.emit({"type": "error", "message": str(exc)})

    job.finish({
        "cancelled": job.cancelled,
        "open_ports": counter["open"],
        "web_services": counter["web"],
        "findings": counter["findings"],
    })


# --------------------------------------------------------------------------- #
# HTTP handler
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = f"ArKaminWeb/{__version__}"
    jobs: dict[str, Job] = {}
    jobs_lock = threading.Lock()
    quiet = False

    # -- helpers ----------------------------------------------------------- #
    def log_message(self, fmt, *args):  # noqa: A003
        if not self.quiet:
            super().log_message(fmt, *args)

    def _send_json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_asset(self, name: str):
        suffix = name[name.rfind("."):]
        try:
            data = (files("arkamin") / "web" / name).read_bytes()
        except (FileNotFoundError, OSError):
            self._send_json({"error": "not found"}, status=404)
            return
        self.send_response(200)
        self.send_header("Content-Type",
                         _CONTENT_TYPES.get(suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    # -- routing ----------------------------------------------------------- #
    def do_GET(self):  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send_asset("index.html")
        elif path in ("/app.js", "/styles.css", "/favicon.svg"):
            self._send_asset(path.lstrip("/"))
        elif path.startswith("/api/scan/") and path.endswith("/stream"):
            self._stream(path.split("/")[3])
        else:
            self._send_json({"error": "not found"}, status=404)

    def do_POST(self):  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/scan":
            self._start_scan()
        elif path.startswith("/api/scan/") and path.endswith("/cancel"):
            self._cancel(path.split("/")[3])
        else:
            self._send_json({"error": "not found"}, status=404)

    # -- endpoints --------------------------------------------------------- #
    def _start_scan(self):
        try:
            body = self._read_json_body()
            ips = parse_targets(body.get("target", ""))
            ports = parse_ports(body.get("ports", "80"))
            wl_text = body.get("wordlist") or ""
            paths = parse_wordlist(wl_text) if wl_text.strip() else load_wordlist()
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json({"error": str(exc)}, status=400)
            return

        job = Job(
            ips, ports, paths,
            connect_timeout=float(body.get("connect_timeout", 0.5)),
            http_timeout=float(body.get("http_timeout", 3.0)),
            scan_workers=int(body.get("scan_workers", 200)),
            http_workers=int(body.get("http_workers", 20)),
        )
        with self.jobs_lock:
            self.jobs[job.id] = job
        threading.Thread(target=_run_job, args=(job,), daemon=True).start()
        self._send_json({"job_id": job.id, "hosts": len(ips),
                         "ports": len(ports), "paths": len(paths)})

    def _cancel(self, job_id: str):
        with self.jobs_lock:
            job = self.jobs.get(job_id)
        if job is None:
            self._send_json({"error": "unknown job"}, status=404)
            return
        job.cancel()
        self._send_json({"cancelled": True})

    def _stream(self, job_id: str):
        with self.jobs_lock:
            job = self.jobs.get(job_id)
        if job is None:
            self._send_json({"error": "unknown job"}, status=404)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        idx = 0
        try:
            while True:
                with job.cond:
                    while idx >= len(job.events) and not job.finished:
                        job.cond.wait(timeout=10)
                    new = job.events[idx:]
                    idx = len(job.events)
                    finished = job.finished
                if not new:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                for ev in new:
                    self.wfile.write(
                        ("data: " + json.dumps(ev) + "\n\n").encode("utf-8"))
                    self.wfile.flush()
                if finished and idx >= len(job.events):
                    break
        except (BrokenPipeError, ConnectionResetError):
            pass


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arkamin-web",
        description="Start the ArKamin local web UI (browser-based scanner).",
    )
    parser.add_argument("--host", default="127.0.0.1",
                        help="bind address (default: 127.0.0.1 — localhost only)")
    parser.add_argument("--port", type=int, default=8765,
                        help="port for the web UI (default: 8765)")
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open a browser automatically")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="suppress HTTP request logging")
    parser.add_argument("-V", "--version", action="version",
                        version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    Handler.quiet = args.quiet

    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    httpd.daemon_threads = True
    url = f"http://{args.host}:{args.port}/"

    print(f"ArKamin web UI {__version__} — serving {url}")
    print("Authorised use only — scan only networks/devices you may test.")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # pragma: no cover - headless environments
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
