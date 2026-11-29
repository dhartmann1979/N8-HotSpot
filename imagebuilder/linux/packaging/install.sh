#!/bin/sh
# N8 Image-Builder für den aktuellen Benutzer einrichten (Startmenü-Eintrag, Symbol).
# Aufruf im entpackten Ordner:  ./install.sh      Entfernen:  ./install.sh --remove
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/512x512/apps"
if [ "$1" = "--remove" ]; then
    rm -f "$APPS/n8-imagebuilder.desktop" "$ICONS/n8-imagebuilder.png"
    echo "Startmenü-Eintrag entfernt. Den Ordner $DIR kannst du löschen."
    exit 0
fi
mkdir -p "$APPS" "$ICONS"
cp "$DIR/data/flutter_assets/assets/logo/icon-512.png" "$ICONS/n8-imagebuilder.png"
sed "s|^Exec=.*|Exec=\"$DIR/n8_imagebuilder\"|" "$DIR/n8-imagebuilder.desktop" > "$APPS/n8-imagebuilder.desktop"
chmod +x "$DIR/n8_imagebuilder"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true
echo "✓ N8 Image-Builder steht jetzt im Startmenü (Zubehör / Amateurfunk)."
