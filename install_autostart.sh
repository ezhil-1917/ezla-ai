#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$HOME/.config/autostart"
cat > "$HOME/.config/autostart/ezla-companion.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=EZLA Always There
Comment=Start your EZLA desktop companion at login
Exec=$ROOT/start.sh --companion-only
Terminal=false
X-GNOME-Autostart-enabled=true
Categories=Utility;
EOF
chmod +x "$ROOT/start.sh" "$HOME/.config/autostart/ezla-companion.desktop"
echo "EZLA Always There will start automatically at login."
