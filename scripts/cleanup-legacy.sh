#!/usr/bin/env bash
# =============================================================================
#  N8-Hotspot 2.0 – remove what version 1.x needed and 2.0 does not need any more
#
#    sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --dry-run   only show what would be removed
#    sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --yes       remove it
#
#  Removed: MMDVMHost, DMRGateway, MMDVMCal (programs, sources in /usr/local/src/g4klx, DMRGateway audio),
#  their systemd units, the MQTT broker mosquitto (only if nothing else uses it), the 1.x ini files
#  (kept as a backup in data/backup/), the Python package paho-mqtt and the 1.x build headers.
#  Runs only when the radio service n8radio of 2.0 is running and answers – otherwise nothing is touched.
#  After this there is no way back to 1.x without a new installation.
# =============================================================================
set -euo pipefail
export LC_ALL=C.UTF-8 2>/dev/null || export LC_ALL=C
SELF="$(readlink -f "${BASH_SOURCE[0]}")"
APP="$(cd "$(dirname "$SELF")/.." && pwd)"
DATA="$APP/data"
MODE="${1:-}"

if [[ -t 1 ]]; then G=$'\e[38;5;77m'; Y=$'\e[38;5;221m'; E=$'\e[38;5;203m'; C=$'\e[38;5;81m'; R0=$'\e[0m'
else G=""; Y=""; E=""; C=""; R0=""; fi
ok()   { echo "  ${G}✔${R0} $*"; }
warn() { echo "  ${Y}⚠${R0} $*"; }
info() { echo "  ${C}›${R0} $*"; }
fail() { echo "  ${E}✖ $*${R0}" >&2; exit 1; }

[[ "$MODE" == --dry-run || "$MODE" == --yes ]] || { sed -n '2,13p' "$SELF" | sed 's/^# \{0,1\}//'; exit 2; }
[[ $EUID -eq 0 ]] || fail "Bitte mit sudo starten."

# from the web interface the call comes out of the sandbox of the service (/etc read-only): run as a short systemd job
if [[ "$MODE" == --yes && -z "${N8_UNSANDBOXED:-}" && ! -w /etc ]]; then
    command -v systemd-run >/dev/null 2>&1 || fail "/etc ist schreibgeschützt (Dienst-Sandbox) und systemd-run fehlt"
    exec systemd-run --quiet --wait --pipe --collect --service-type=exec -p "Description=N8-Hotspot – Altteile entfernen" \
        --setenv=N8_UNSANDBOXED=1 -- "$SELF" "$@"
fi

# ---------------------------------------------------------------- safety: 2.0 must be running
port="$(sed -n 's/^Environment=N8HS_PORT=//p' /etc/systemd/system/n8hotspot.service 2>/dev/null | head -1 || true)"
health="$(curl -fsS -m 5 "http://127.0.0.1:${port:-80}/api/n8/health" 2>/dev/null || true)"
[[ -d "$APP/n8hotspot/radio" ]] || fail "Hier läuft noch nicht N8-Hotspot 2.0 – zuerst aktualisieren."
[[ "$(cat "$DATA/backend" 2>/dev/null)" == n8radio ]] || fail "Der Hotspot ist noch nicht auf den Funkdienst n8radio umgestellt (data/backend) – zuerst das Update abschließen."
systemctl is-active -q n8radio.service || fail "Der Funkdienst n8radio läuft nicht – erst wenn er läuft, werden die Altteile entfernt."
if [[ "$health" != *'"radio": {"ok": true'* && "$health" != *'"radio":{"ok":true'* ]]; then
    fail "Der Funkdienst n8radio liefert keine Live-Daten an die Weboberfläche – nichts entfernt."
fi
ok "Funkdienst n8radio läuft und antwortet"

# ---------------------------------------------------------------- what is there
FILES=(); UNITS=(); DIRS=(); PKGS=()
for b in /usr/local/bin/MMDVMHost /usr/local/bin/DMRGateway /usr/local/bin/MMDVMCal; do [[ -e "$b" ]] && FILES+=("$b"); done
for d in /usr/local/src/g4klx /usr/local/share/DMRGateway; do [[ -d "$d" ]] && DIRS+=("$d"); done
for u in mmdvmhost dmrgateway; do
    [[ -f "/etc/systemd/system/$u.service" ]] && UNITS+=("$u.service")
    [[ -d "/etc/systemd/system/$u.service.d" ]] && DIRS+=("/etc/systemd/system/$u.service.d")
done
MOSQ=0
if [[ -f /etc/mosquitto/conf.d/n8hotspot.conf ]]; then
    FILES+=(/etc/mosquitto/conf.d/n8hotspot.conf)
    # mosquitto only goes when no other configuration uses it
    others="$(find /etc/mosquitto/conf.d -maxdepth 1 -type f -name '*.conf' ! -name n8hotspot.conf 2>/dev/null | head -1 || true)"
    if [[ -z "$others" ]] && dpkg -s mosquitto >/dev/null 2>&1; then MOSQ=1; PKGS+=(mosquitto); fi
    [[ -n "$others" ]] && warn "mosquitto bleibt: es gibt weitere Konfiguration ($others)"
fi
for p in libmosquitto-dev nlohmann-json3-dev; do dpkg -s "$p" >/dev/null 2>&1 && PKGS+=("$p"); done
INI=()
for f in "$DATA/MMDVM-Host.ini" "$DATA/DMRGateway.ini"; do [[ -f "$f" ]] && INI+=("$f"); done
LOGS=()
while IFS= read -r f; do LOGS+=("$f"); done < <(find "$DATA" -maxdepth 1 -type f \( -name 'MMDVM-*.log' -o -name 'DMRGateway-*.log' \) 2>/dev/null)
PAHO=0; "$APP/venv/bin/python" -c "import paho.mqtt" >/dev/null 2>&1 && PAHO=1

n=$(( ${#FILES[@]} + ${#DIRS[@]} + ${#UNITS[@]} + ${#PKGS[@]} + ${#INI[@]} + ${#LOGS[@]} + PAHO ))
if (( n == 0 )); then ok "Nichts mehr zu entfernen – der Hotspot ist bereits bereinigt."; exit 0; fi
echo
info "Zu entfernen:"
for u in "${UNITS[@]}"; do echo "     Dienst      $u"; done
for f in "${FILES[@]}"; do echo "     Datei       $f"; done
for d in "${DIRS[@]}"; do echo "     Ordner      $d ($(du -sh "$d" 2>/dev/null | cut -f1))"; done
for p in "${PKGS[@]}"; do echo "     Paket       $p"; done
for f in "${INI[@]}"; do echo "     ini-Datei   $f (Sicherung in data/backup/)"; done
for f in "${LOGS[@]}"; do echo "     Protokoll   $f"; done
(( PAHO )) && echo "     Python      paho-mqtt"
echo
if [[ "$MODE" == --dry-run ]]; then ok "Probelauf – nichts geändert."; exit 0; fi

# ---------------------------------------------------------------- remove
for u in "${UNITS[@]}"; do
    systemctl disable --now -q "$u" 2>/dev/null || true
    rm -f "/etc/systemd/system/$u"; ok "Dienst $u entfernt"
done
if (( MOSQ )); then systemctl disable --now -q mosquitto.service 2>/dev/null || true; fi
for f in "${FILES[@]}"; do rm -f -- "$f"; ok "$f entfernt"; done
for d in "${DIRS[@]}"; do rm -rf -- "$d"; ok "$d entfernt"; done
systemctl daemon-reload || true
systemctl reset-failed mmdvmhost.service dmrgateway.service 2>/dev/null || true
if (( ${#INI[@]} )); then
    mkdir -p "$DATA/backup"
    tar -C "$DATA" -czf "$DATA/backup/ini-1x-$(date +%Y%m%d-%H%M%S).tar.gz" "${INI[@]##*/}"
    chown -R "$(stat -c %U "$DATA"):$(stat -c %G "$DATA")" "$DATA/backup"; chmod 700 "$DATA/backup"; chmod 600 "$DATA"/backup/*.tar.gz
    rm -f -- "${INI[@]}"; ok "ini-Dateien von 1.x gesichert (data/backup/) und entfernt"
fi
(( ${#LOGS[@]} )) && { rm -f -- "${LOGS[@]}"; ok "${#LOGS[@]} alte Protokolle entfernt"; }
(( PAHO )) && { "$APP/venv/bin/pip" uninstall -q -y paho-mqtt >/dev/null 2>&1 && ok "paho-mqtt entfernt" || warn "paho-mqtt ließ sich nicht entfernen"; }
if (( ${#PKGS[@]} )); then
    DEBIAN_FRONTEND=noninteractive apt-get purge -y -q "${PKGS[@]}" >/dev/null 2>&1 && ok "Pakete entfernt: ${PKGS[*]}" || warn "Pakete ließen sich nicht entfernen: ${PKGS[*]}"
    DEBIAN_FRONTEND=noninteractive apt-get autoremove -y -q >/dev/null 2>&1 || true
fi
echo cleaned > "$DATA/backend.cleaned"; chown "$(stat -c %U "$DATA"):$(stat -c %G "$DATA")" "$DATA/backend.cleaned"
# sudo rules and the service list follow (the 1.x units are gone)
"$APP/scripts/n8-admin.sh" sudo-setup >/dev/null 2>&1 || warn "sudo-Freigaben bitte prüfen: sudo $APP/scripts/n8-admin.sh fix-perms"
ok "Fertig – N8-Hotspot läuft nur noch mit dem Funkdienst n8radio."
