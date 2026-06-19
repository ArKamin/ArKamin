"""Web server detection and content (hidden-page) discovery.

Given a host:port that answered on a web port, this module:

* probes whether it speaks HTTP and over which scheme (http/https),
* grabs the ``Server`` banner and page title,
* requests a list of candidate paths from a wordlist and reports the ones
  that look "interesting" (login pages, admin panels, exposed config, ...).

Only the Python standard library is used, so there is nothing to install.
"""

from __future__ import annotations

import http.client
import re
import ssl
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

USER_AGENT = "ArKamin/0.1 (local LAN scanner; authorised use only)"
_TITLE_RE = re.compile(rb"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)

# Status codes worth surfacing. 401/403 often guard exactly the config pages
# we are interested in, so they count as findings, not just 200.
INTERESTING_STATUS = {200, 201, 301, 302, 307, 308, 401, 403}


@dataclass
class WebService:
    """A confirmed HTTP(S) service on a host."""

    ip: str
    port: int
    scheme: str
    server: str = ""
    title: str = ""


@dataclass
class PathFinding:
    """A single probed path that returned an interesting response."""

    path: str
    status: int
    length: int
    location: str = ""


@dataclass
class HostReport:
    """Everything discovered for one host."""

    ip: str
    services: list[WebService] = field(default_factory=list)
    findings: dict[str, list[PathFinding]] = field(default_factory=dict)


def _connect(ip: str, port: int, scheme: str, timeout: float):
    if scheme == "https":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE  # self-signed certs are the norm on LAN
        return http.client.HTTPSConnection(ip, port, timeout=timeout, context=ctx)
    return http.client.HTTPConnection(ip, port, timeout=timeout)


def _request(ip: str, port: int, scheme: str, path: str, timeout: float):
    """Issue a GET and return (status, headers, body) or None on failure."""
    conn = _connect(ip, port, scheme, timeout)
    try:
        conn.request("GET", path, headers={"User-Agent": USER_AGENT,
                                            "Accept": "*/*",
                                            "Connection": "close"})
        resp = conn.getresponse()
        body = resp.read(65536)
        return resp.status, dict(resp.getheaders()), body
    except (http.client.HTTPException, OSError, ssl.SSLError):
        return None
    finally:
        conn.close()


def detect_service(ip: str, port: int, timeout: float = 3.0) -> WebService | None:
    """Probe ``ip:port`` for HTTP, trying https first on TLS-typical ports."""
    schemes = ("https", "http") if port in (443, 8443) else ("http", "https")
    for scheme in schemes:
        result = _request(ip, port, scheme, "/", timeout)
        if result is None:
            continue
        status, headers, body = result
        title_match = _TITLE_RE.search(body)
        title = ""
        if title_match:
            title = title_match.group(1).decode("utf-8", "replace").strip()
            title = re.sub(r"\s+", " ", title)[:120]
        return WebService(
            ip=ip,
            port=port,
            scheme=scheme,
            server=headers.get("Server", ""),
            title=title,
        )
    return None


def discover_paths(
    service: WebService,
    paths: list[str],
    *,
    timeout: float = 3.0,
    workers: int = 20,
    progress=None,
) -> list[PathFinding]:
    """Request each path against ``service`` and collect interesting hits."""
    findings: list[PathFinding] = []

    def probe(path: str) -> PathFinding | None:
        result = _request(service.ip, service.port, service.scheme, path, timeout)
        if progress is not None:
            progress(service, path)
        if result is None:
            return None
        status, headers, body = result
        if status not in INTERESTING_STATUS:
            return None
        return PathFinding(
            path=path,
            status=status,
            length=len(body),
            location=headers.get("Location", ""),
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(probe, p) for p in paths]
        for future in as_completed(futures):
            finding = future.result()
            if finding is not None:
                findings.append(finding)

    findings.sort(key=lambda f: f.path)
    return findings
