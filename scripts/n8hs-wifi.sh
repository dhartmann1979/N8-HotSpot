#!/usr/bin/env bash
# N8-Hotspot – WLAN-Verwaltung für die Weboberfläche (Netze suchen, verbinden, WLAN-Profile, IP-Adresse, Ländercode).
# Übernommen aus dem N8 Gateway (n8g-wifi.sh).
#
# Läuft als root über sudo (/etc/sudoers.d/n8hotspot-n8admin erlaubt genau diese Aufrufe, siehe n8_sudo_extra in
# scripts/n8-admin.conf). Die eigentliche Arbeit macht n8hotspot/wifi.py mit dem Python des Systems (-I: keine Umgebung,
# kein Suchpfad aus dem Arbeitsordner), nur Standardbibliothek.
#   n8hs-wifi.sh status | scan                                       Zustand bzw. Netze in Reichweite (JSON)
#   n8hs-wifi.sh connect | save | forget | priority | ip | country   Eingaben als JSON auf stdin (Passwörter nie in der Befehlszeile)
#
# Jede Änderung wird mit Rückfall angewandt: alte Dateien sichern, neu verbinden, prüfen – kommt keine Verbindung,
# gilt wieder die alte Einstellung. Nur die WLAN-Schnittstelle wird angefasst, LAN bleibt unberührt.
set -euo pipefail
export LC_ALL=C
HERE="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
APP="$(dirname "$HERE")"
PY=/usr/bin/python3; [[ -x "$PY" ]] || PY="$(command -v python3)"
die() { printf '{"ok": false, "message": "%s"}\n' "$1"; exit 1; }
[[ $EUID -eq 0 ]] || die "nur als root (über sudo)"
case "${1:-}" in
  status|scan) ;;
  connect|save|forget|priority|ip|country)
    # Läuft die Weboberfläche in einer Sandbox (ProtectSystem: /etc schreibgeschützt), als kurzlebiger systemd-Dienst
    # außerhalb davon neu starten; stdin/stdout laufen über --pipe.
    if [[ -z "${N8HS_UNSANDBOXED:-}" && ! -w /etc ]]; then
      command -v systemd-run >/dev/null 2>&1 || die "/etc ist schreibgeschützt (Dienst-Sandbox) und systemd-run fehlt"
      exec systemd-run --quiet --wait --pipe --collect --service-type=exec -p "Description=N8-Hotspot – WLAN ($1)" \
        --setenv=N8HS_UNSANDBOXED=1 -- "$(readlink -f "${BASH_SOURCE[0]}")" "$@"
    fi ;;
  *) die "Aufruf: n8hs-wifi.sh status|scan|connect|save|forget|priority|ip|country" ;;
esac
[[ $# -eq 1 ]] || die "zu viele Argumente"
exec "$PY" -I "$APP/n8hotspot/wifi.py" "$1"
