#!/bin/sh
D="$(cd "$(dirname "$0")" && pwd)"; mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/ezla.desktop <<EOF
[Desktop Entry]
Type=Application
Name=EZLA
Comment=Offline AI assistant
Exec=$D/start.sh
Terminal=false
Categories=Utility;
EOF
chmod +x ~/.local/share/applications/ezla.desktop "$D/start.sh"
[ -d ~/Desktop ] && cp ~/.local/share/applications/ezla.desktop ~/Desktop/ && chmod +x ~/Desktop/ezla.desktop
echo "EZLA added to your applications menu (and Desktop)."
