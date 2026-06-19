#!/usr/bin/env sh
# Build single-file executables (Python zipapps) from the arkamin package.
#
# Each result is one self-contained file that bundles the code, the wordlist
# and the web UI. Copy it anywhere (e.g. your Desktop) and run it; only a
# Python 3.10+ interpreter is required, nothing to install.
#
#   sh scripts/build_standalone.sh
#   ./dist/arkamin-web.pyz        # web UI (opens the browser)
#   ./dist/arkamin.pyz --help     # command-line scanner
set -eu

cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd)"

rm -rf build/app
mkdir -p build/app dist
cp -r arkamin build/app/
# Drop any compiled caches so they don't bloat the archive.
find build/app -name '__pycache__' -type d -prune -exec rm -rf {} +

# Web UI (double-click to launch the browser-based scanner).
python -m zipapp build/app \
    --main "arkamin.server:main" \
    --python "/usr/bin/env python3" \
    --output dist/arkamin-web.pyz
chmod +x dist/arkamin-web.pyz

# Command-line scanner.
python -m zipapp build/app \
    --main "arkamin.cli:main" \
    --python "/usr/bin/env python3" \
    --output dist/arkamin.pyz
chmod +x dist/arkamin.pyz

echo "Built dist/arkamin-web.pyz and dist/arkamin.pyz"
