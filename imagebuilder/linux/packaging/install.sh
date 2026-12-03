#!/bin/sh
# N8 Image-Builder für den aktuellen Benutzer einrichten: Startmenü-Eintrag und hochauflösende Icons (GNOME, KDE, XFCE …).
# Aufruf im entpackten Ordner:  ./install.sh      Entfernen:  ./install.sh --remove
# Bequemer: DEB/RPM/Arch-Paket oder die N8-Paketquelle – siehe N8-Portal → N8-Software → N8-Hotspot.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
ID=de.die_n8schicht.n8_imagebuilder
SHARE="${XDG_DATA_HOME:-$HOME/.local/share}"
APPS="$SHARE/applications"; ICONS="$SHARE/icons/hicolor"; BIN="$HOME/.local/bin"
refresh() {
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t -f "$ICONS" 2>/dev/null || true
    command -v update-desktop-database >/dev/null && update-desktop-database -q "$APPS" 2>/dev/null || true
    for k in kbuildsycoca6 kbuildsycoca5; do command -v $k >/dev/null && { $k --noincremental >/dev/null 2>&1 || true; break; }; done
    return 0
}
remove() {
    rm -f "$APPS/n8-imagebuilder.desktop" "$APPS/$ID.desktop" "$BIN/n8-hotspot-imagebuilder"
    find "$ICONS" \( -name "n8-imagebuilder.png" -o -name "$ID.png" -o -name "$ID.svg" \) -delete 2>/dev/null || true
}
if [ "$1" = "--remove" ]; then
    remove; refresh
    echo "Startmenü-Eintrag entfernt. Den Ordner $DIR kannst du löschen."
    exit 0
fi
remove                                   # auch den alten Eintrag n8-imagebuilder.desktop (bis 3.0) entfernen
mkdir -p "$APPS" "$ICONS" "$BIN"
cp -r "$DIR/icons/hicolor/." "$ICONS/"
sed -e "s|^Exec=.*|Exec=\"$DIR/n8_imagebuilder\"|" -e "s|^TryExec=.*|TryExec=$DIR/n8_imagebuilder|" "$DIR/$ID.desktop" > "$APPS/$ID.desktop"
ln -sf "$DIR/n8_imagebuilder" "$BIN/n8-hotspot-imagebuilder"
chmod +x "$DIR/n8_imagebuilder"; chmod 644 "$APPS/$ID.desktop"
refresh
echo "✓ N8 Image-Builder steht jetzt im Startmenü (Zubehör / Amateurfunk), Icons in $(find "$ICONS" -name "$ID.*" | wc -l) Größen."
