"""Loading of path wordlists."""

from __future__ import annotations

from pathlib import Path

_BUNDLED = Path(__file__).parent / "wordlists" / "config_paths.txt"


def parse_wordlist(text: str) -> list[str]:
    """Parse wordlist text into a de-duplicated, ordered list of paths.

    Blank lines and ``#`` comments are skipped. Every path is normalised to
    start with a single leading slash.
    """
    seen: set[str] = set()
    paths: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        path = line if line.startswith("/") else "/" + line
        if path not in seen:
            seen.add(path)
            paths.append(path)
    return paths


def load_wordlist(path: str | None = None) -> list[str]:
    """Load the bundled wordlist, or a custom file when ``path`` is given."""
    source = Path(path) if path else _BUNDLED
    return parse_wordlist(source.read_text(encoding="utf-8"))
