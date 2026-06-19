#!/usr/bin/env sh
# Build a single-file executable (dist/arkamin.pyz) from the arkamin package.
#
# The result is a Python zipapp: one self-contained file that bundles the code
# and the wordlist. Copy it anywhere (e.g. your Desktop) and run it; only a
# Python 3.10+ interpreter is required, nothing to install.
#
#   sh scripts/build_standalone.sh
#   ./dist/arkamin.pyz --help
set -eu

cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd)"

rm -rf build/app
mkdir -p build/app dist
cp -r arkamin build/app/
# Drop any compiled caches so they don't bloat the archive.
find build/app -name '__pycache__' -type d -prune -exec rm -rf {} +

python -m zipapp build/app \
    --main "arkamin.cli:main" \
    --python "/usr/bin/env python3" \
    --output dist/arkamin.pyz
chmod +x dist/arkamin.pyz

echo "Built dist/arkamin.pyz"
