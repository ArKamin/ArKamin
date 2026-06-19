#!/usr/bin/env sh
# Install an ArKamin web-UI launcher onto the Desktop.
#
# Builds the single-file web app (if needed), copies it to a stable location,
# and drops a clickable launcher on your Desktop. Works on Linux and macOS.
# (On Windows, just copy dist\arkamin-web.pyz to the Desktop and double-click.)
#
#   sh scripts/install_desktop_shortcut.sh
set -eu

ROOT="$(CDPATH= cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# 1) Build the web zipapp if it isn't there yet.
if [ ! -f dist/arkamin-web.pyz ]; then
    sh scripts/build_standalone.sh
fi

# 2) Copy it somewhere stable so the shortcut keeps working.
APPDIR="$HOME/.local/share/arkamin"
mkdir -p "$APPDIR"
cp dist/arkamin-web.pyz "$APPDIR/arkamin-web.pyz"
chmod +x "$APPDIR/arkamin-web.pyz"
APP="$APPDIR/arkamin-web.pyz"

DESKTOP="$HOME/Desktop"
mkdir -p "$DESKTOP"

case "$(uname -s)" in
  Darwin)
    LAUNCHER="$DESKTOP/ArKamin.command"
    cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
exec python3 "$APP"
EOF
    chmod +x "$LAUNCHER"
    echo "Created $LAUNCHER — double-click it to open the ArKamin web UI."
    ;;
  *)
    LAUNCHER="$DESKTOP/ArKamin.desktop"
    cat > "$LAUNCHER" <<EOF
[Desktop Entry]
Type=Application
Name=ArKamin
Comment=Local LAN web-surface scanner
Exec=python3 "$APP"
Terminal=true
Categories=Network;Security;
EOF
    chmod +x "$LAUNCHER"
    # Some file managers require the entry to be marked trusted.
    gio set "$LAUNCHER" metadata::trusted true 2>/dev/null || true
    echo "Created $LAUNCHER — double-click it to open the ArKamin web UI."
    ;;
esac
