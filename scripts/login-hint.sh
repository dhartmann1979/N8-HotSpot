#!/usr/bin/env bash
# =============================================================================
#  N8-Hotspot – Hinweis auf dem Login-Bildschirm (Konsole/HDMI und SSH)
#
#    login-hint.sh running "Schritt 3/7: Installation"   während der Ersteinrichtung
#    login-hint.sh done                                   fertig: Adresse der Weboberfläche + Werks-Login
#
#  Schreibt /etc/issue.d/n8hotspot.issue (vor dem Login, agetty ersetzt \4 durch die IP und \n durch den Namen)
#  und /etc/profile.d/n8hotspot.sh (nach dem SSH-Login, liest den Stand aus status.json).
# =============================================================================
set -uo pipefail
MODE="${1:-done}"; MSG="${2:-}"
PORT="$(sed -n 's/^Environment=N8HS_PORT=//p' /etc/systemd/system/n8hotspot.service 2>/dev/null | head -1 || true)"
SFX=""; [ -n "$PORT" ] && [ "$PORT" != 80 ] && SFX=":$PORT"
mkdir -p /etc/issue.d /etc/profile.d

if [ "$MODE" = running ]; then
    STATE="   ⏳ Ersteinrichtung läuft – bitte warten (10–20 Minuten, danach ein Neustart)
      ${MSG}
      Protokoll: /var/log/n8hotspot-firstboot.log"
elif [ "$MODE" = failed ]; then
    STATE="   ⚠ Ersteinrichtung unvollständig: ${MSG}
      Sie wird beim nächsten Start automatisch fortgesetzt. Protokoll: /var/log/n8hotspot-firstboot.log"
else
    STATE="   ✅ Bereit – weiter geht es im Browser"
fi

cat > /etc/issue.d/n8hotspot.issue <<EOF

 ┌───────────────────────────────────────────────────────────────┐
   🌙 N8-Hotspot · DMR Die N8schicht
${STATE}

   Weboberfläche:  http://\n.local${SFX}   oder   http://\4${SFX}
   Web-Login:      User: n8schicht    Passwort: n8schicht
                   (Werks-Login – beim ersten Anmelden eigenes Passwort setzen)
 └───────────────────────────────────────────────────────────────┘

EOF
chmod 644 /etc/issue.d/n8hotspot.issue

cat > /etc/profile.d/n8hotspot.sh <<'EOF'
# N8-Hotspot: Hinweis nach dem Login (angelegt von scripts/login-hint.sh)
if [ -n "${PS1:-}" ] && [ -z "${N8HS_HINT_SHOWN:-}" ]; then
    export N8HS_HINT_SHOWN=1
    _n8ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
    _n8port="$(sed -n 's/^Environment=N8HS_PORT=//p' /etc/systemd/system/n8hotspot.service 2>/dev/null | head -1 || true)"
    _n8sfx=""; [ -n "$_n8port" ] && [ "$_n8port" != 80 ] && _n8sfx=":$_n8port"
    echo
    echo "  🌙 N8-Hotspot – Weboberfläche: http://$(hostname).local${_n8sfx}  oder  http://${_n8ip}${_n8sfx}"
    echo "     Web-Login:  User: n8schicht   Passwort: n8schicht   (Werks-Login, im Browser ändern)"
    if [ -f /var/lib/n8hotspot-firstboot/status.json ] && [ ! -f /var/lib/n8hotspot-firstboot/done ]; then
        _n8msg="$(sed -n 's/.*"msg":"\([^"]*\)".*/\1/p' /var/lib/n8hotspot-firstboot/status.json 2>/dev/null)"
        echo "     ⏳ Ersteinrichtung läuft: ${_n8msg:-…}  (tail -f /var/log/n8hotspot-firstboot.log)"
    fi
    echo
    unset _n8ip _n8port _n8sfx _n8msg
fi
EOF
chmod 644 /etc/profile.d/n8hotspot.sh
exit 0
