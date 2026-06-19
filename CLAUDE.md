# CLAUDE.md

Guidance for Claude Code (and other AI assistants) working in this repository.

## Repository status

ArKamin is a small, dependency-free **local LAN web-surface scanner**: it finds
hosts on your subnet running a web server and probes them for hidden
configuration / admin pages. Runtime uses only the Python standard library.

- Remote: `arkamin/arkamin` on GitHub
- Default base branch: `main`
- Language: Python 3.10+ (no runtime dependencies; `pytest` for tests)
- **Authorised use only** — only scan networks/devices you own or are
  explicitly permitted to test.

## How to update this file

Whenever a change introduces or substantially alters any of the following,
update the relevant section here in the same PR:

- Languages, frameworks, or runtime versions
- Build / test / lint commands
- Top-level directory layout
- Coding conventions, formatters, or commit-message style
- Required environment variables or external services
- Release / deployment workflow

Keep it short. Prefer concrete commands and file paths over prose.

## Codebase structure

```
<root>
├── arkamin/              # the package
│   ├── cli.py            # CLI argument parsing + scan orchestration
│   ├── server.py         # web UI server + live (SSE) scan engine
│   ├── discovery.py      # host + port discovery (TCP connect scan)
│   ├── webscan.py        # HTTP(S) detection + content (hidden-page) discovery
│   ├── targets.py        # IP/range/CIDR + port spec parsing
│   ├── wordlist.py       # wordlist loading/parsing
│   ├── __main__.py       # `python -m arkamin` entry point
│   ├── web/              # browser UI (index.html, app.js, styles.css, favicon)
│   └── wordlists/
│       └── config_paths.txt   # bundled default path wordlist
├── tests/                # offline tests (spin up a local HTTP server)
├── scripts/
│   ├── build_standalone.sh        # build single-file executables (dist/*.pyz)
│   └── install_desktop_shortcut.sh # Desktop launcher for the web UI
├── pyproject.toml        # packaging + `arkamin` / `arkamin-web` scripts
└── README.md
```

## Development workflow

```
# Run without installing (only stdlib needed at runtime)
python -m arkamin --help          # CLI
python -m arkamin.server          # web UI at http://127.0.0.1:8765/

# Install (editable) with dev tools
pip install -e ".[dev]"

# Run the app
arkamin --network 192.168.1.0/24  # CLI
arkamin-web                       # web UI

# Run tests (fully offline)
pytest

# Build single-file executables (dist/*.pyz, gitignored)
sh scripts/build_standalone.sh
```

There is no separate lint/format/typecheck tooling wired up yet; keep the
existing style (PEP 8, type hints, `from __future__ import annotations`).

## Conventions

Adopt these defaults unless the project decides otherwise:

- **Branches**: feature work on `claude/<short-description>-<suffix>` or
  `feature/<short-description>`; bug fixes on `fix/<short-description>`.
- **Commits**: short imperative subject (≤72 chars). Body explains *why*, not
  *what*. One logical change per commit.
- **Pull requests**: open as **draft** first; include a Summary and Test plan
  section. Keep PRs focused — split unrelated changes.
- **Code style**: rely on a formatter (e.g. Prettier, Black, gofmt, rustfmt)
  rather than hand-formatting. Wire it into CI once chosen.
- **Tests**: add or update tests alongside behavior changes. New modules ship
  with at least one happy-path test.
- **Secrets**: never commit credentials, tokens, or `.env` files. Use
  `.env.example` for documenting required variables.

## Working with this repo as Claude

- Develop on the branch named in the task instructions. Do not push to `main`
  directly.
- Push with `git push -u origin <branch>`. After pushing, open a **draft** PR
  if one does not already exist.
- GitHub interactions go through the `mcp__github__*` MCP tools. The `gh` CLI
  is not available in this environment.
- MCP tool access is restricted to `arkamin/arkamin`. Do not attempt to
  read from or write to other repositories.
- Prefer editing existing files over creating new ones; do not create
  documentation files unless explicitly requested.
- Match the scope of changes to what was requested — no opportunistic
  refactors, dependency bumps, or formatting sweeps in unrelated files.

## Things to verify before marking work complete

- [ ] Code compiles / type-checks (when tooling exists)
- [ ] Tests pass locally (when tests exist)
- [ ] Lint / format clean
- [ ] No secrets, large binaries, or generated artifacts committed
- [ ] CLAUDE.md updated if any section above is now stale
- [ ] PR opened as draft with a clear summary and test plan
