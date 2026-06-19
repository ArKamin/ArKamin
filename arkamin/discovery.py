"""Host and port discovery for the local network.

Uses plain TCP connect probes (no raw sockets), so it runs without root
privileges and works the same on Linux, macOS and Windows.
"""

from __future__ import annotations

import ipaddress
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

# Ports that commonly host a web interface (admin panels, routers, NAS,
# printers, embedded Linux devices, dev servers, ...).
DEFAULT_WEB_PORTS: tuple[int, ...] = (
    80, 443, 8080, 8443, 8000, 8888, 5000, 7547, 9000, 81, 8081, 10000,
)


@dataclass
class HostResult:
    """A single discovered host and the web ports found open on it."""

    ip: str
    open_ports: list[int] = field(default_factory=list)


def local_ipv4() -> str | None:
    """Best-effort guess of this machine's primary IPv4 address.

    Opens a UDP socket "towards" a public address; no packets are actually
    sent, but the OS picks the outbound interface so we can read its IP.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 53))  # TEST-NET-1, never routed
            return sock.getsockname()[0]
    except OSError:
        return None


def default_network() -> str | None:
    """Infer a /24 CIDR from the local IPv4 address (e.g. 192.168.1.0/24)."""
    ip = local_ipv4()
    if ip is None:
        return None
    iface = ipaddress.ip_interface(f"{ip}/24")
    return str(iface.network)


def tcp_probe(ip: str, port: int, timeout: float) -> bool:
    """Return True if a TCP connection to ``ip:port`` succeeds."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        try:
            return sock.connect_ex((str(ip), port)) == 0
        except OSError:
            return False


def scan_targets(
    ips: list[str],
    ports: tuple[int, ...],
    *,
    timeout: float = 0.5,
    workers: int = 100,
    progress=None,
) -> list[HostResult]:
    """Scan an explicit list of ``ips`` for the given TCP ``ports``.

    Returns the hosts that have at least one open port. ``progress`` is an
    optional callable invoked once per completed (ip, port) probe.
    """
    targets = [(ip, port) for ip in ips for port in ports]

    found: dict[str, HostResult] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(tcp_probe, ip, port, timeout): (ip, port)
            for ip, port in targets
        }
        for future in as_completed(futures):
            ip, port = futures[future]
            if progress is not None:
                progress(ip, port)
            if future.result():
                found.setdefault(ip, HostResult(ip)).open_ports.append(port)

    results = list(found.values())
    for host in results:
        host.open_ports.sort()
    results.sort(key=lambda h: tuple(int(p) for p in h.ip.split(".")))
    return results


def scan_network(
    network: str,
    ports: tuple[int, ...] = DEFAULT_WEB_PORTS,
    *,
    timeout: float = 0.5,
    workers: int = 100,
    progress=None,
) -> list[HostResult]:
    """Scan every host in ``network`` for the given TCP ``ports``."""
    net = ipaddress.ip_network(network, strict=False)
    ips = [str(ip) for ip in net.hosts()] or [str(net.network_address)]
    return scan_targets(
        ips, ports, timeout=timeout, workers=workers, progress=progress
    )
