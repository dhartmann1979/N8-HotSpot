#!/bin/bash
# DietPi runs this once at the end of the first boot (AUTO_SETUP_CUSTOM_SCRIPT_EXEC=0).
#
# Ab 3.3.0 richtet sich der Hotspot hier komplett selbst ein – ohne SSH, ohne Handarbeit:
#   1. Ein kleiner Starter /usr/local/sbin/n8hotspot-firstboot und der Dienst n8hotspot-firstboot.service werden
#      angelegt. Der Dienst läuft bei JEDEM Start, bis die Einrichtung einmal vollständig geklappt hat (kein Netz beim
#      ersten Start, Stromausfall mitten drin … → beim nächsten Start geht es einfach weiter).
#   2. Der Starter holt N8-Hotspot (Kopie auf der Boot-Partition oder git clone von GitHub) und ruft
#      scripts/firstboot.sh auf: aktualisieren (git pull), install.sh, Rechte und sudo (n8-admin.sh fix-perms),
#      Keep-Alive-Timer, Weboberfläche prüfen, Login-Hinweis, ein Neustart. Danach geht es im Browser weiter.
# Fortschritt: /var/log/n8hotspot-firstboot.log · /var/lib/n8hotspot-firstboot/status.json · Login-Bildschirm
mkdir -p /usr/local/sbin /var/lib/n8hotspot-firstboot

cat > /usr/local/sbin/n8hotspot-firstboot <<'STARTER'
#!/bin/bash
# N8-Hotspot – Starter der Ersteinrichtung (angelegt vom Image beim ersten Start).
# Holt das Programm, falls es noch fehlt, und übergibt an scripts/firstboot.sh (kommt aus dem Repository –
# Korrekturen auf GitHub wirken so auch für schon gebaute Images).
LOG=/var/log/n8hotspot-firstboot.log
ST=/var/lib/n8hotspot-firstboot
DEST=/opt/n8hotspot
REPO=https://github.com/dhartmann1979/N8-HotSpot
exec >>"$LOG" 2>&1
export DEBIAN_FRONTEND=noninteractive
[ -f "$ST/done" ] && exit 0
mkdir -p "$ST"
echo "=== N8-Hotspot Ersteinrichtung (Starter): $(date) ==="
if [ ! -f "$DEST/scripts/firstboot.sh" ]; then
    for d in /boot /boot/firmware; do
        if [ -f "$d/n8hotspot.tar.gz" ]; then
            mkdir -p "$DEST" && tar -C "$DEST" -xzf "$d/n8hotspot.tar.gz" && echo "entpackt: $d/n8hotspot.tar.gz"
            break
        fi
    done
fi
if [ ! -f "$DEST/scripts/firstboot.sh" ]; then
    printf '{"phase":"running","step":1,"of":7,"msg":"Warte auf Netzwerk, um N8-Hotspot zu laden","time":%s}\n' "$(date +%s)" > "$ST/status.json"
    for i in $(seq 1 120); do getent hosts github.com >/dev/null 2>&1 && break; sleep 5; done
    command -v git >/dev/null 2>&1 || { apt-get -o DPkg::Lock::Timeout=600 update -q; apt-get -o DPkg::Lock::Timeout=600 install -y -q git; }
    for i in 1 2 3; do
        [ -d "$DEST" ] && mv "$DEST" "$DEST.alt-$(date +%s)"
        git clone --depth 1 "$REPO" "$DEST" && break
        echo "git clone fehlgeschlagen (Versuch $i) – neuer Versuch in 30 s"; sleep 30
    done
fi
if [ ! -f "$DEST/scripts/firstboot.sh" ]; then
    printf '{"phase":"retry","step":1,"of":7,"msg":"N8-Hotspot ließ sich nicht laden (Netzwerk?) – neuer Versuch beim nächsten Start","time":%s}\n' "$(date +%s)" > "$ST/status.json"
    exit 1
fi
N8_FB_TEE=1 exec bash "$DEST/scripts/firstboot.sh"
STARTER
chmod 755 /usr/local/sbin/n8hotspot-firstboot

cat > /etc/systemd/system/n8hotspot-firstboot.service <<'UNIT'
[Unit]
Description=N8-Hotspot Ersteinrichtung (läuft bei jedem Start, bis alles fertig ist)
Wants=network-online.target
After=network-online.target time-sync.target
ConditionPathExists=!/var/lib/n8hotspot-firstboot/done

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/n8hotspot-firstboot
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable -q n8hotspot-firstboot.service

# jetzt gleich ausführen (DietPi wartet hier, das Paketsystem ist frei); der Neustart am Ende wartet, bis DietPi fertig ist
/usr/local/sbin/n8hotspot-firstboot
echo "=== Ersteinrichtung beendet mit $? (Details: /var/log/n8hotspot-firstboot.log) ===" | tee -a /var/log/n8hotspot-firstboot.log
exit 0
