#!/usr/bin/env bash
# Install yt-dlp GUI into ~/.local (no root required).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"
APP_DIR="$PREFIX/share/yt-dlp-gui"
BIN_DIR="$PREFIX/bin"
ICON_DIR="$PREFIX/share/icons/hicolor/scalable/apps"
APPS_DIR="$PREFIX/share/applications"
META_DIR="$PREFIX/share/metainfo"

mkdir -p "$APP_DIR" "$BIN_DIR" "$ICON_DIR" "$APPS_DIR" "$META_DIR"

rm -rf "$APP_DIR/ytdlp_gui"
cp -r "$ROOT/ytdlp_gui" "$APP_DIR/ytdlp_gui"
find "$APP_DIR" -type d -name '__pycache__' -prune -exec rm -rf {} +

cat > "$BIN_DIR/yt-dlp-gui" <<EOF
#!/usr/bin/env python3
import sys
sys.path.insert(0, "$APP_DIR")
from ytdlp_gui.app import main

if __name__ == "__main__":
    raise SystemExit(main())
EOF
chmod +x "$BIN_DIR/yt-dlp-gui"

cp "$ROOT"/data/icons/hicolor/scalable/apps/*.svg "$ICON_DIR/"
cp "$ROOT"/data/*.metainfo.xml "$META_DIR/"
# Point the desktop entry at the launcher explicitly, so it works even when
# ~/.local/bin is not in the session PATH.
sed "s|^Exec=yt-dlp-gui\$|Exec=\"$BIN_DIR/yt-dlp-gui\"|" \
    "$ROOT/data/io.github.etiennushka.YtDlpGui.desktop" \
    > "$APPS_DIR/io.github.etiennushka.YtDlpGui.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "yt-dlp GUI installed to $PREFIX"
echo "Make sure $BIN_DIR is in your PATH, then launch 'yt-dlp-gui' or find it in your app menu."
