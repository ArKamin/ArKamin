"""Parsing of target (IP / range / CIDR) and port specifications.

Kept separate from the scanning logic so it can be unit-tested and reused by
both the CLI and the web UI.
"""

from __future__ import annotations

import ipaddress

# Safety guard so a typo like a huge CIDR doesn't expand into millions of IPs.
MAX_TARGETS = 65536

_LOCALHOST_ALIASES = {"localhost", "this", "thismachine", "this-machine", "me"}


def _expand_dash_range(token: str) -> list[str]:
    """Expand ``A-B`` where B is a full IP or a bare last-octet number.

    Examples::

        192.168.1.1-50            -> .1 .. .50
        192.168.1.10-192.168.2.5  -> full range between the two addresses
    """
    left_s, right_s = (part.strip() for part in token.split("-", 1))
    start = ipaddress.ip_address(left_s)
    if any(sep in right_s for sep in ".:"):
        end = ipaddress.ip_address(right_s)
    else:
        octets = left_s.split(".")
        if len(octets) != 4:
            raise ValueError(f"invalid range: {token!r}")
        octets[-1] = right_s
        end = ipaddress.ip_address(".".join(octets))
    if int(end) < int(start):
        raise ValueError(f"range end before start: {token!r}")
    return [str(ipaddress.ip_address(i)) for i in range(int(start), int(end) + 1)]


def parse_targets(spec: str) -> list[str]:
    """Parse a comma-separated target spec into a de-duplicated list of IPs.

    Each comma-separated item may be:

    * a single IP            ``192.168.1.10``
    * a dash range           ``192.168.1.1-255`` / ``192.168.1.1-192.168.1.50``
    * a CIDR network         ``192.168.1.0/24``
    * the word ``localhost`` (-> ``127.0.0.1``)
    """
    if spec is None or not spec.strip():
        raise ValueError("no target given")

    ips: list[str] = []
    seen: set[str] = set()

    def add(ip: str) -> None:
        if ip not in seen:
            seen.add(ip)
            ips.append(ip)
            if len(ips) > MAX_TARGETS:
                raise ValueError(f"too many targets (limit {MAX_TARGETS})")

    for raw in spec.split(","):
        token = raw.strip()
        if not token:
            continue
        if token.lower() in _LOCALHOST_ALIASES:
            token = "127.0.0.1"
        if "/" in token:
            net = ipaddress.ip_network(token, strict=False)
            hosts = [str(h) for h in net.hosts()] or [str(net.network_address)]
            for ip in hosts:
                add(ip)
        elif "-" in token:
            for ip in _expand_dash_range(token):
                add(ip)
        else:
            add(str(ipaddress.ip_address(token)))

    if not ips:
        raise ValueError("no target given")
    return ips


def parse_ports(spec: str | None) -> list[int]:
    """Parse a port spec into a de-duplicated, ordered list of ports.

    Accepts single ports, comma lists and ``A-B`` ranges, e.g. ``80``,
    ``80,443,8080`` or ``80-65535``. Empty / missing spec defaults to ``[80]``.
    """
    if spec is None or not spec.strip():
        return [80]

    ports: list[int] = []
    seen: set[int] = set()
    for raw in spec.split(","):
        token = raw.strip()
        if not token:
            continue
        if "-" in token:
            a_s, b_s = (part.strip() for part in token.split("-", 1))
            a, b = int(a_s), int(b_s)
            if a > b:
                a, b = b, a
            candidates = range(a, b + 1)
        else:
            candidates = [int(token)]
        for port in candidates:
            if not 1 <= port <= 65535:
                raise ValueError(f"port out of range (1-65535): {port}")
            if port not in seen:
                seen.add(port)
                ports.append(port)

    return ports or [80]


def order_ports(ports: list[int]) -> list[int]:
    """Return ``ports`` with 80 first (then 443), as the UI scans 80 first."""
    priority = [p for p in (80, 443) if p in ports]
    rest = [p for p in ports if p not in priority]
    return priority + rest
