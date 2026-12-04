#!/usr/bin/env bash
# =============================================================================
#  N8-Hotspot – Ersteinrichtung eines frischen Images (ab 3.3.0), ohne SSH und ohne Handarbeit
#
#  Aufgerufen vom Starter /usr/local/sbin/n8hotspot-firstboot (siehe image/Automation_Custom_Script.sh) – beim ersten
#  Start und, falls etwas schiefging, bei jedem weiteren Start, bis alles einmal geklappt hat. Erledigt alles, was bis
#  3.2.2 noch per SSH nötig war:
#
#    1/7 Netzwerk und Uhrzeit abwarten (ohne Uhrzeit scheitern HTTPS und git)
#    2/7 Programm aktualisieren (git pull auf den neuesten Stand von main)
#    3/7 Installation (scripts/install.sh, übernimmt auch die Einstellungen aus dem Image-Builder)
#    4/7 Rechte und sudo-Freigaben (n8-admin.sh fix-perms, danach check-perms)
#    5/7 Keep-Alive-Timer und Absturz-Wächter (n8-admin.sh setup-keepalive)
#    6/7 Weboberfläche antwortet?
#    7/7 Login-Hinweis, fertig markieren, ein Neustart (serielle Schnittstelle, Gruppen)
#
#  Danach geht es im Browser weiter: http://<name>.local – Login n8schicht / n8schicht.
#  Von Hand (z. B. zum Testen):  sudo /opt/n8hotspot/scripts/firstboot.sh [--no-reboot]
#    N8_FB_FORCE=1 noch einmal, obwohl erledigt · N8_FB_NO_PULL=1 ohne git pull (Entwicklungsstand testen)
#  Stand:  /var/lib/n8hotspot-firstboot/status.json · Protokoll: /var/log/n8hotspot-firstboot.log
# =============================================================================
set -uo pipefail          # bewusst ohne -e: jeder Schritt prüft selbst und meldet, was fehlt

N8_DIR="${N8_DIR:-/opt/n8hotspot}"
ST="${N8_FB_STATE:-/var/lib/n8hotspot-firstboot}"
LOG="${N8_FB_LOG:-/var/log/n8hotspot-firstboot.log}"
MAX_TRIES="${N8_FB_MAX_TRIES:-5}"
REBOOT=1; [ "${1:-}" = "--no-reboot" ] || [ "${N8_FB_NO_REBOOT:-0}" = 1 ] && REBOOT=0
SELF="$N8_DIR/scripts/firstboot.sh"
OF=7

[ "$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten: sudo $SELF"; exit 1; }
mkdir -p "$ST"
[ -n "${N8_FB_TEE:-}" ] || { export N8_FB_TEE=1; exec > >(tee -a "$LOG") 2>&1; }

# nur eine Einrichtung zur Zeit (Starter aus DietPi und Dienst beim nächsten Start)
exec 9>"$ST/lock"
if command -v flock >/dev/null 2>&1 && ! flock -n 9; then echo "Ersteinrichtung läuft bereits – Ende."; exit 0; fi

if [ -f "$ST/done" ] && [ "${N8_FB_FORCE:-0}" != 1 ]; then echo "Ersteinrichtung ist schon erledigt ($ST/done)."; exit 0; fi

TRY="$(cat "$ST/tries" 2>/dev/null || echo 0)"; TRY=$((TRY + 1)); echo "$TRY" > "$ST/tries"

json_esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g' | tr -d '\n'; }
status() {   # status PHASE SCHRITT MELDUNG
    printf '{"phase":"%s","step":%s,"of":%s,"msg":"%s","try":%s,"time":%s}\n' \
        "$1" "$2" "$OF" "$(json_esc "$3")" "$TRY" "$(date +%s)" > "$ST/status.json.tmp" && mv -f "$ST/status.json.tmp" "$ST/status.json"
    chmod 644 "$ST/status.json" 2>/dev/null || true
    case "$1" in
        running) bash "$N8_DIR/scripts/login-hint.sh" running "Schritt $2/$OF: $3" >/dev/null 2>&1 || true ;;
        failed|retry) bash "$N8_DIR/scripts/login-hint.sh" failed "Schritt $2/$OF: $3" >/dev/null 2>&1 || true ;;
        done) bash "$N8_DIR/scripts/login-hint.sh" done >/dev/null 2>&1 || true ;;
    esac
}
step() { echo; echo "━━ $1/$OF $2  ($(date '+%H:%M:%S'))"; status running "$1" "$2"; }
ok()   { echo "   ✓ $*"; }
warn() { echo "   ! $*"; }
give_up() {   # give_up SCHRITT MELDUNG – beim nächsten Start neuer Versuch (bis MAX_TRIES)
    if [ "$TRY" -ge "$MAX_TRIES" ]; then
        status failed "$1" "$2 – nach $TRY Versuchen aufgegeben. Hilfe: docs/de/fehlersuche.md"
        systemctl disable -q n8hotspot-firstboot.service 2>/dev/null || true
    else
        status retry "$1" "$2 – neuer Versuch beim nächsten Start ($TRY/$MAX_TRIES)"
    fi
    echo "   ✗ $2"; echo "=== Ersteinrichtung unterbrochen in Schritt $1/$OF (Versuch $TRY) ==="
    exit 1
}

echo "=== N8-Hotspot Ersteinrichtung: $(date) · Versuch $TRY/$MAX_TRIES ==="

# ---------------------------------------------------------------------------
step 1 "Netzwerk und Uhrzeit"
NET=0
for i in $(seq 1 60); do
    if getent hosts github.com >/dev/null 2>&1; then NET=1; break; fi
    sleep 5
done
[ "$NET" = 1 ] && ok "Internet erreichbar" || warn "github.com nicht erreichbar – weiter mit dem vorhandenen Stand"
# DietPi hat keine Echtzeituhr: vor der NTP-Synchronisierung steht die Uhr in der Vergangenheit → TLS-Fehler bei apt/git
for i in $(seq 1 36); do
    [ "$(date +%Y)" -ge 2025 ] && break
    sleep 5
done
[ "$(date +%Y)" -ge 2025 ] && ok "Uhrzeit: $(date '+%d.%m.%Y %H:%M')" || warn "Uhrzeit noch nicht gestellt ($(date))"

# ---------------------------------------------------------------------------
step 2 "Programm aktualisieren (git pull)"
if [ "${N8_FB_NO_PULL:-0}" != 1 ] && [ "$NET" = 1 ] && [ -d "$N8_DIR/.git" ] && command -v git >/dev/null 2>&1; then
    OLD="$(git -C "$N8_DIR" rev-parse --short HEAD 2>/dev/null || true)"
    if git -C "$N8_DIR" fetch -q --depth 1 https://github.com/dhartmann1979/N8-HotSpot main 2>&1 \
        && git -C "$N8_DIR" reset -q --hard FETCH_HEAD 2>&1; then
        NEW="$(git -C "$N8_DIR" rev-parse --short HEAD 2>/dev/null || true)"
        ok "Stand $NEW ($(cat "$N8_DIR/VERSION" 2>/dev/null || echo ?))${OLD:+, vorher $OLD}"
        # hat sich dieses Skript selbst geändert, mit der neuen Fassung weitermachen (einmal)
        if [ "$OLD" != "$NEW" ] && [ -z "${N8_FB_REEXEC:-}" ]; then
            echo "$((TRY - 1))" > "$ST/tries"; exec 9>&-
            N8_FB_REEXEC=1 exec bash "$SELF" "$@"
        fi
    else
        warn "git pull fehlgeschlagen – weiter mit Stand $OLD"
    fi
else
    ok "übersprungen (kein Netz oder kein Git-Arbeitsverzeichnis) – Stand $(cat "$N8_DIR/VERSION" 2>/dev/null || echo ?)"
fi

# ---------------------------------------------------------------------------
step 3 "Installation (install.sh)"
INSTALLED=0
for i in 1 2 3; do
    if N8_DIR="$N8_DIR" N8_QUIET_END=1 N8_FIRSTBOOT=1 bash "$N8_DIR/scripts/install.sh"; then INSTALLED=1; break; fi
    warn "install.sh fehlgeschlagen (Versuch $i/3) – neuer Versuch in 30 s"
    sleep 30
done
[ "$INSTALLED" = 1 ] || give_up 3 "Installation fehlgeschlagen (Protokoll: /var/log/n8hotspot-install.log)"
ok "installiert"

# ---------------------------------------------------------------------------
ADMIN="$N8_DIR/scripts/n8-admin.sh"
step 4 "Rechte und sudo-Freigaben (fix-perms)"
"$ADMIN" fix-perms || warn "fix-perms meldet Fehler – zweiter Durchgang"
if ! "$ADMIN" check-perms >/dev/null 2>&1; then
    sleep 5; "$ADMIN" fix-perms || true
fi
if "$ADMIN" check-perms >/dev/null 2>&1; then ok "Berechtigungen und sudo in Ordnung"
else
    "$ADMIN" check-perms || true
    give_up 4 "Rechte/sudo ließen sich nicht vollständig einrichten (sudo $ADMIN check-perms)"
fi

# ---------------------------------------------------------------------------
step 5 "Keep-Alive und Absturz-Wächter"
KA="$(sed -n 's/^N8_ID=//p' "$N8_DIR/scripts/n8-admin.conf" 2>/dev/null | tr -d '"'"'" | head -1 || true)"
KA="${KA:-n8hotspot}-keepalive.timer"
systemctl is-enabled -q "$KA" 2>/dev/null || "$ADMIN" setup-keepalive || true
if systemctl is-enabled -q "$KA" 2>/dev/null; then
    systemctl start "$KA" 2>/dev/null || true; ok "$KA aktiv"
else
    give_up 5 "Keep-Alive-Timer $KA fehlt"
fi

# ---------------------------------------------------------------------------
step 6 "Weboberfläche prüfen"
PORT="$(sed -n 's/^Environment=N8HS_PORT=//p' /etc/systemd/system/n8hotspot.service 2>/dev/null | head -1 || true)"
PORT="${PORT:-80}"; WEB=0
for i in $(seq 1 45); do
    if curl -fsS -o /dev/null -m 3 "http://127.0.0.1:$PORT/api/info" 2>/dev/null; then WEB=1; break; fi
    [ "$i" = 20 ] && systemctl restart n8hotspot 2>/dev/null
    sleep 2
done
if [ "$WEB" = 1 ]; then ok "antwortet auf Port $PORT"
else
    journalctl -u n8hotspot -n 30 --no-pager 2>/dev/null || true
    give_up 6 "Weboberfläche antwortet nicht (sudo journalctl -u n8hotspot -n 50)"
fi

# ---------------------------------------------------------------------------
step 7 "Abschluss"
systemctl disable -q n8hotspot-firstboot.service 2>/dev/null || true
date '+%Y-%m-%d %H:%M:%S' > "$ST/done"
status done 7 "Fertig – weiter im Browser: http://$(hostname).local (n8schicht / n8schicht)"
ok "Login-Hinweis auf dem Bildschirm und nach dem SSH-Login"
echo "=== ✅ Ersteinrichtung fertig: $(date) – weiter im Browser: http://$(hostname).local  Login n8schicht / n8schicht ==="

if [ "$REBOOT" = 1 ]; then
    # serielle Schnittstelle und neue Gruppen wirken erst nach einem Neustart. Läuft DietPi noch (Erststart), warten,
    # bis es fertig ist (.install_stage 2) – sonst bricht der Neustart dessen letzte Schritte ab. Eigene Unit über
    # systemd-run: ein Hintergrundprozess dieses Dienstes würde beim Ende des Dienstes mit beendet.
    RB='for i in $(seq 1 180); do s="$(cat /boot/dietpi/.install_stage 2>/dev/null || echo 2)"; [ "$s" = 2 ] && break; sleep 5; done; sleep 10; echo "Neustart: $(date)" >> '"$LOG"'; systemctl reboot || reboot'
    if command -v systemd-run >/dev/null 2>&1 && systemd-run --quiet --unit="n8hotspot-firstboot-reboot-$$" --no-block /bin/bash -c "$RB" 2>/dev/null; then :
    else nohup setsid /bin/bash -c "$RB" >/dev/null 2>&1 & fi
    echo "   Neustart in Kürze (einmalig, sobald DietPi fertig ist)."
fi
exit 0
