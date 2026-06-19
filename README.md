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

It ships with both a **browser-based web app** and a command-line tool.

## ⚠️ Authorised use only

Scanning networks and probing for hidden pages may be illegal without
permission. Use ArKamin **only on networks and devices you own or are
explicitly authorised to test**. You are responsible for how you use it.

## Requirements

- Python 3.10+

## Web app (recommended)

A local, browser-based UI — like an IP/port scanner, but it only hunts for the
HTTP-reachable surface (web servers + hidden files/directories).

```bash
# From a checkout
python -m arkamin.server          # opens http://127.0.0.1:8765/ in your browser

# Or, after `pip install -e .`
arkamin-web
```

The page lets you enter:

- **Target** — a single IP (`192.168.1.10`), a range
  (`192.168.1.1-255` or `192.168.1.1-192.168.1.50`), a whole network
  (`192.168.1.0/24`), or `localhost` / the **This PC** button. Combine several
  with commas.
- **Ports** — default `80`; lists and ranges up to `80-65535` are allowed.
  Port 80 is scanned first, then the rest.
- **Wordlist** — optional file upload; otherwise the built-in config/admin path
  list is used.

Hit **Scan** and results stream in live (open ports → web services → findings),
grouped per host, with a progress bar and an activity log. The server binds to
`127.0.0.1` only, so the UI is reachable from your machine alone.

### One-click desktop launcher

Drop a clickable launcher on your Desktop:

```bash
sh scripts/install_desktop_shortcut.sh      # Linux & macOS
```

On Windows, copy `dist\arkamin-web.pyz` (see below) to the Desktop and
double-click it.

## Command-line usage

Run directly from a checkout (no install needed):

```bash
# Auto-detect your /24 subnet, scan, and probe for hidden pages
python -m arkamin

# Target a specific subnet, an IP, or a range
python -m arkamin --network 192.168.1.0/24
python -m arkamin --network 192.168.1.1-50

# Custom ports (lists and ranges) and your own wordlist
python -m arkamin -p 80,443,8000-8100 --wordlist my_paths.txt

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

## Single-file executables (save to Desktop & run)

Build self-contained single files you can drop anywhere — e.g. your Desktop —
and run without installing anything (only a Python 3.10+ interpreter is needed):

```bash
sh scripts/build_standalone.sh
# -> dist/arkamin-web.pyz   (web UI; double-click to launch)
# -> dist/arkamin.pyz       (command-line scanner)
```

Then:

```bash
# Web app — double-click arkamin-web.pyz, or:
./dist/arkamin-web.pyz                       # Linux/macOS
py dist\arkamin-web.pyz                       # Windows

# CLI
./dist/arkamin.pyz --network 192.168.1.0/24  # Linux/macOS
py dist\arkamin.pyz --network 192.168.1.0/24  # Windows
```

Each `.pyz` bundles the code, wordlist and web UI into one file (~50 KB). On
Linux/macOS they are marked executable; on Windows the Python launcher runs
`.pyz` files on double-click. See `scripts/install_desktop_shortcut.sh` for a
one-click Desktop launcher.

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
├── cli.py            # command-line interface + orchestration
├── server.py         # web UI server + live (SSE) scan engine
├── discovery.py      # host + port discovery (TCP connect scan)
├── webscan.py        # HTTP(S) detection + content discovery
├── targets.py        # IP/range/CIDR + port parsing
├── wordlist.py       # wordlist loading/parsing
├── web/              # browser UI (index.html, app.js, styles.css)
└── wordlists/
    └── config_paths.txt
scripts/              # build + desktop-shortcut helpers
tests/                # offline tests
```

## License

MIT
