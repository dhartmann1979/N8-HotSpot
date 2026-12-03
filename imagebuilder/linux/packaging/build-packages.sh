#!/usr/bin/env bash
# N8 Image-Builder – Linux-Pakete bauen: DEB (Debian, Ubuntu, Mint), RPM (Fedora, openSUSE) und Arch (pacman).
#   linux/packaging/build-packages.sh <bundle-ordner> <version> <ziel-ordner>      (aus dem Ordner imagebuilder/)
# Braucht nfpm (https://nfpm.goreleaser.com).
set -euo pipefail
cd "$(dirname "$0")/../.."
BUNDLE="$(realpath "${1:?Bundle-Ordner fehlt}")"; V="${2:?Version fehlt}"; OUT="${3:?Ziel-Ordner fehlt}"
mkdir -p "$OUT"; OUT="$(realpath "$OUT")"
command -v nfpm >/dev/null || { echo "nfpm fehlt – siehe https://nfpm.goreleaser.com/install/" >&2; exit 1; }
test -x "$BUNDLE/n8_imagebuilder" || { echo "$BUNDLE/n8_imagebuilder fehlt" >&2; exit 1; }
find "$BUNDLE" -type d -exec chmod 755 {} +
find "$BUNDLE" -type f -exec chmod 644 {} +
chmod 755 "$BUNDLE/n8_imagebuilder"; [ -f "$BUNDLE/install.sh" ] && chmod 755 "$BUNDLE/install.sh"
find "$BUNDLE/lib" -name '*.so*' -exec chmod 755 {} + 2>/dev/null || true
CFG="$(mktemp --suffix=.yaml)"; trap 'rm -f "$CFG"' EXIT
sed -e "s#\${N8_BUNDLE}#$BUNDLE#g" -e "s#\${N8_VERSION}#$V#g" linux/packaging/nfpm.yaml > "$CFG"
for p in deb rpm archlinux; do nfpm package -f "$CFG" -p "$p" -t "$OUT/"; done
ls -l "$OUT"
