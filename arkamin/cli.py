"""Command-line interface for ArKamin."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__
from .discovery import DEFAULT_WEB_PORTS, default_network, scan_network
from .webscan import HostReport, detect_service, discover_paths
from .wordlist import load_wordlist

BANNER = f"""\
ArKamin {__version__} — local LAN web-surface scanner
Use only on networks you own or are explicitly authorised to test.
"""


def _parse_ports(value: str) -> tuple[int, ...]:
    ports: list[int] = []
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        ports.append(int(chunk))
    if not ports:
        raise argparse.ArgumentTypeError("no valid ports given")
    return tuple(ports)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arkamin",
        description="Discover LAN hosts running web servers and probe them "
        "for hidden configuration / admin pages.",
    )
    parser.add_argument(
        "-n", "--network",
        help="target subnet in CIDR notation (default: auto-detect a /24)",
    )
    parser.add_argument(
        "-p", "--ports", type=_parse_ports, default=DEFAULT_WEB_PORTS,
        help="comma-separated TCP ports to scan (default: common web ports)",
    )
    parser.add_argument(
        "-w", "--wordlist",
        help="path to a custom wordlist (default: bundled config_paths.txt)",
    )
    parser.add_argument(
        "--connect-timeout", type=float, default=0.5,
        help="TCP connect timeout for host discovery, seconds (default: 0.5)",
    )
    parser.add_argument(
        "--http-timeout", type=float, default=3.0,
        help="HTTP request timeout, seconds (default: 3.0)",
    )
    parser.add_argument(
        "--scan-workers", type=int, default=100,
        help="concurrent workers for port scanning (default: 100)",
    )
    parser.add_argument(
        "--http-workers", type=int, default=20,
        help="concurrent workers for path probing per host (default: 20)",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="emit machine-readable JSON instead of text",
    )
    parser.add_argument(
        "--no-probe", action="store_true",
        help="only discover hosts/web services, skip hidden-page probing",
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true",
        help="suppress progress output on stderr",
    )
    parser.add_argument("-V", "--version", action="version",
                        version=f"%(prog)s {__version__}")
    return parser


def _report_to_dict(report: HostReport) -> dict:
    return {
        "ip": report.ip,
        "services": [asdict(s) for s in report.services],
        "findings": {
            f"{svc}": [asdict(f) for f in fs]
            for svc, fs in report.findings.items()
        },
    }


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.quiet:
        print(BANNER, file=sys.stderr)

    network = args.network or default_network()
    if network is None:
        print("error: could not auto-detect a network; pass --network CIDR",
              file=sys.stderr)
        return 2

    if not args.quiet:
        print(f"[*] Scanning {network} on ports "
              f"{','.join(map(str, args.ports))} ...", file=sys.stderr)

    hosts = scan_network(
        network,
        ports=args.ports,
        timeout=args.connect_timeout,
        workers=args.scan_workers,
    )
    if not args.quiet:
        print(f"[*] {len(hosts)} host(s) with an open web port.",
              file=sys.stderr)

    wordlist = None if args.no_probe else load_wordlist(args.wordlist)
    reports: list[HostReport] = []

    for host in hosts:
        report = HostReport(ip=host.ip)
        for port in host.open_ports:
            service = detect_service(host.ip, port, timeout=args.http_timeout)
            if service is None:
                continue
            report.services.append(service)
            if args.no_probe or wordlist is None:
                continue
            findings = discover_paths(
                service, wordlist,
                timeout=args.http_timeout, workers=args.http_workers,
            )
            if findings:
                report.findings[f"{service.scheme}://{host.ip}:{port}"] = findings
        if report.services:
            reports.append(report)

    if args.json:
        print(json.dumps([_report_to_dict(r) for r in reports], indent=2))
    else:
        _print_text(reports)
    return 0


def _print_text(reports: list[HostReport]) -> None:
    if not reports:
        print("No web services found.")
        return
    for report in reports:
        print(f"\n=== {report.ip} ===")
        for service in report.services:
            label = f"{service.scheme}://{report.ip}:{service.port}"
            extra = " | ".join(
                part for part in (service.server, service.title) if part
            )
            print(f"  [web] {label}" + (f"  ({extra})" if extra else ""))
            findings = report.findings.get(label, [])
            if not findings:
                continue
            for finding in findings:
                line = f"      {finding.status}  {finding.path}  ({finding.length} B)"
                if finding.location:
                    line += f"  -> {finding.location}"
                print(line)


def main() -> None:
    try:
        sys.exit(run())
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        sys.exit(130)


if __name__ == "__main__":
    main()
