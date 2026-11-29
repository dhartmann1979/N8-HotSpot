#!/usr/bin/env bash
# N8-Hotspot aktualisieren:   sudo /opt/n8hotspot/scripts/update.sh
# Ab 2.0 läuft der Funkdienst n8radio statt MMDVMHost/DMRGateway; danach aufräumen:
#   sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --dry-run    (zeigen)   bzw.   --yes   (entfernen)
#
# Seit 1.5.0 über das gemeinsame N8 Admin-Kit (wie „Update jetzt“ im Browser): nur vorspulen (bricht bei von Hand
# geänderten Dateien ab), Python-Pakete, Dienste und ini-Dateien, Berechtigungen und sudo, Neustart, Prüfung der
# Weboberfläche – antwortet sie nicht, geht es automatisch zurück auf den alten Stand.
set -euo pipefail
N8_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ "$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
if [ "${1:-}" = "--rebuild" ]; then
    echo "--rebuild gibt es seit 2.0 nicht mehr: nichts muss kompiliert werden. Normales Update folgt."
fi
exec "$N8_DIR/scripts/n8-admin.sh" update
