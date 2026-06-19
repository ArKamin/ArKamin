# ArKamin

A small, dependency-free **local LAN web-surface scanner**.

It answers one question: *which devices on my network run a web server, and do
they expose hidden configuration / admin pages?*

It works in three stages:

1. **Host discovery** — TCP-connect scan of your subnet for common web ports.
2. **Web detection** — confirms HTTP(S), grabs the `Server` banner and page
   title for each open port.
3. **Content discovery** — requests a wordlist of typical Linux web-server
   config/admin paths (`/admin`, `/server-status`, `/.git/`, `/phpmyadmin/`,
   `/.env`, …) and reports the ones that respond in an interesting way
   (`200/301/302/401/403`).

Runtime uses **only the Python standard library** — nothing to `pip install`,
no raw sockets, no root required. Cross-platform (Linux/macOS/Windows).

## ⚠️ Authorised use only

Scanning networks and probing for hidden pages may be illegal without
permission. Use ArKamin **only on networks and devices you own or are
explicitly authorised to test**. You are responsible for how you use it.

## Requirements

- Python 3.10+

## Usage

Run directly from a checkout (no install needed):

```bash
# Auto-detect your /24 subnet, scan, and probe for hidden pages
python -m arkamin

# Target a specific subnet
python -m arkamin --network 192.168.1.0/24

# Custom ports and your own wordlist
python -m arkamin -p 80,443,8080 --wordlist my_paths.txt

# Just map web services, skip the path probing
python -m arkamin --no-probe

# Machine-readable output
python -m arkamin --json > scan.json
```

Or install it to get the `arkamin` command:

```bash
pip install -e .
arkamin --help
```

## Single-file executable (save to Desktop & run)

Build a self-contained single file you can drop anywhere — e.g. your Desktop —
and run without installing anything (only a Python 3.10+ interpreter is needed):

```bash
sh scripts/build_standalone.sh      # produces dist/arkamin.pyz
```

Then:

```bash
# Linux / macOS — copy it to the Desktop and run from a terminal
cp dist/arkamin.pyz ~/Desktop/
~/Desktop/arkamin.pyz --network 192.168.1.0/24

# Windows — copy arkamin.pyz to the Desktop, then double-click it,
# or from a terminal:
py arkamin.pyz --network 192.168.1.0/24
```

The `.pyz` bundles the code and the wordlist into one file (~18 KB). On Linux
the file is marked executable, so `./arkamin.pyz` works directly; on Windows the
Python launcher runs `.pyz` files on double-click.

### Example output

```
=== 192.168.1.10 ===
  [web] http://192.168.1.10:80  (nginx/1.24.0 | Router Admin)
      200  /login  (1423 B)
      401  /admin  (0 B)
      200  /server-status  (812 B)
  [web] https://192.168.1.10:8443  (lighttpd)
      403  /.git/  (0 B)
```

## Key options

| Option | Description |
| --- | --- |
| `-n, --network CIDR` | Subnet to scan (default: auto-detected /24). |
| `-p, --ports LIST` | Comma-separated TCP ports (default: common web ports). |
| `-w, --wordlist FILE` | Custom path wordlist (default: bundled list). |
| `--no-probe` | Only discover web services, skip path probing. |
| `--json` | Emit JSON instead of text. |
| `--connect-timeout` / `--http-timeout` | Tune timeouts (seconds). |
| `--scan-workers` / `--http-workers` | Tune concurrency. |
| `-q, --quiet` | Suppress progress on stderr. |

The bundled wordlist lives at `arkamin/wordlists/config_paths.txt` — copy and
extend it for your own needs.

## Development

```bash
pip install -e ".[dev]"
pytest
```

Tests run fully offline (they spin up a throwaway HTTP server on
`127.0.0.1`).

## Project layout

```
arkamin/
├── cli.py            # argument parsing + orchestration
├── discovery.py      # host + port discovery (TCP connect scan)
├── webscan.py        # HTTP(S) detection + content discovery
├── wordlist.py       # wordlist loading/parsing
└── wordlists/
    └── config_paths.txt
tests/                # offline tests
```

## License

MIT
