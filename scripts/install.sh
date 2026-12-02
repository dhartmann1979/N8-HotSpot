#!/usr/bin/env bash
# =============================================================================
#  N8-Hotspot 2.0 – Installation auf DietPi / Raspberry Pi OS / Debian
#
#  Installiert den Funkdienst n8radio (Modem, DMR-Server, GPS, D-APRS – in Python, ohne MMDVMHost,
#  DMRGateway und MQTT), die Weboberfläche N8-Hotspot und die systemd-Dienste. Nichts wird kompiliert.
#
#    sudo ./scripts/install.sh
#
#  Umgebungsvariablen (optional):
#    N8_DIR=/opt/n8hotspot      Zielverzeichnis
#    N8_PORT=80                 Web-Port
#    N8_SKIP_UART=1             serielle Schnittstelle des Raspberry Pi nicht anfassen
#
#  Ein vorhandenes 1.x wird umgestellt (MMDVMHost, DMRGateway und mosquitto abgeschaltet, nicht gelöscht).
#  Aufräumen danach: sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --yes
# =============================================================================
set -euo pipefail

N8_DIR="${N8_DIR:-/opt/n8hotspot}"
N8_PORT="${N8_PORT:-80}"
SVC_USER=n8hotspot
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG=/var/log/n8hotspot-install.log

C='\033[0;36m'; G='\033[0;32m'; Y='\033[1;33m'; R='\033[0;31m'; B='\033[1m'; N='\033[0m'
step()  { echo; echo -e "${C}━━ $*${N}"; }
ok()    { echo -e "   ${G}✓${N} $*"; }
warn()  { echo -e "   ${Y}!${N} $*"; }
fail()  { echo -e "   ${R}✗ $*${N}"; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "Bitte mit sudo starten: sudo $0"
exec > >(tee -a "$LOG") 2>&1

echo -e "
   ${B}🌙 N8-Hotspot 2.0 – Installation${N}
   Funkdienst n8radio · N8-DMR-Modem-Firmware · Weboberfläche im Design von DMR Die N8schicht
"

# ---------------------------------------------------------------------------
step "1/6 Systempakete"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null
apt-get install -y -q --no-install-recommends git ca-certificates openssl curl python3 python3-venv python3-pip sudo \
    avahi-daemon dfu-util >/dev/null
ok "git, Python, avahi (Name.local), dfu-util (Firmware-Update über USB), openssl (HTTPS-Zertifikat)"

# ---------------------------------------------------------------------------
step "2/6 Dienst-Benutzer ${SVC_USER}"
if ! id "$SVC_USER" >/dev/null 2>&1; then
    useradd --system --create-home --home-dir "/var/lib/$SVC_USER" --shell /usr/sbin/nologin "$SVC_USER"
fi
for g in dialout systemd-journal adm gpio i2c spi; do
    getent group "$g" >/dev/null && usermod -aG "$g" "$SVC_USER"
done
ok "${SVC_USER} (dialout für Modem und GPS, gpio für das Firmware-Update, systemd-journal für die Logs)"

# ---------------------------------------------------------------------------
step "3/6 Programm nach ${N8_DIR}"
if [ "$SRC_DIR" != "$N8_DIR" ]; then
    mkdir -p "$N8_DIR"
    tar -C "$SRC_DIR" --exclude=./data --exclude=./venv --exclude=./.git -cf - . | tar -C "$N8_DIR" -xf -
    [ -d "$SRC_DIR/.git" ] && [ ! -d "$N8_DIR/.git" ] && cp -r "$SRC_DIR/.git" "$N8_DIR/"
fi
mkdir -p "$N8_DIR/data"
python3 -m venv "$N8_DIR/venv"
"$N8_DIR/venv/bin/pip" install -q --upgrade pip >/dev/null
"$N8_DIR/venv/bin/pip" install -q -r "$N8_DIR/requirements.txt"
chown -R "$SVC_USER:$SVC_USER" "$N8_DIR/data"      # Programm gehört root (n8-admin.sh fix-perms in Schritt 5)
sudo -u "$SVC_USER" env N8HS_DATA="$N8_DIR/data" "$N8_DIR/venv/bin/python" -c \
    "import sys; sys.path.insert(0, '$N8_DIR'); from n8hotspot.__main__ import main; main(['', 'write-config'])" >/dev/null
# Funkdienst n8radio statt MMDVMHost/DMRGateway (ein vorhandenes 1.x wird nur abgeschaltet – Rückfall möglich)
if [ -f /etc/systemd/system/mmdvmhost.service ] || [ -f /etc/systemd/system/dmrgateway.service ]; then
    systemctl disable --now -q mmdvmhost dmrgateway 2>/dev/null || true
    [ -f /etc/mosquitto/conf.d/n8hotspot.conf ] && systemctl disable --now -q mosquitto 2>/dev/null || true
    warn "1.x gefunden: MMDVMHost, DMRGateway und mosquitto abgeschaltet (entfernen: scripts/cleanup-legacy.sh --yes)"
fi
echo n8radio > "$N8_DIR/data/backend"; chown "$SVC_USER:$SVC_USER" "$N8_DIR/data/backend"
ok "Python-Umgebung, Datenbank und Konfiguration (n8radio.json) in $N8_DIR/data"

# ---------------------------------------------------------------------------
step "4/6 Serielle Schnittstelle (Raspberry Pi)"
MODEL="$( { tr -d '\0' < /proc/device-tree/model; } 2>/dev/null || true)"
REBOOT=0
if [ "${N8_SKIP_UART:-0}" != "1" ] && [[ "$MODEL" == *Raspberry* ]]; then
    CFG=/boot/firmware/config.txt; [ -f "$CFG" ] || CFG=/boot/config.txt
    CMD=/boot/firmware/cmdline.txt; [ -f "$CMD" ] || CMD=/boot/cmdline.txt
    if ! grep -q '^# N8-Hotspot' "$CFG"; then
        printf '\n# N8-Hotspot: PL011-UART für das MMDVM-Modem (GPIO 14/15), Bluetooth aus\nenable_uart=1\ndtoverlay=disable-bt\n' >> "$CFG"
        REBOOT=1
    fi
    if grep -qE 'console=(serial0|ttyAMA0),[0-9]+ ?' "$CMD"; then
        sed -i -E 's/console=(serial0|ttyAMA0),[0-9]+ ?//g' "$CMD"
        REBOOT=1
    fi
    systemctl disable --now -q hciuart.service 2>/dev/null || true
    systemctl disable --now -q serial-getty@ttyAMA0.service serial-getty@serial0.service 2>/dev/null || true
    command -v pinctrl >/dev/null 2>&1 || command -v raspi-gpio >/dev/null 2>&1 \
        || apt-get install -y -q --no-install-recommends raspi-utils >/dev/null 2>&1 \
        || apt-get install -y -q --no-install-recommends raspi-gpio >/dev/null 2>&1 || true
    getent group gpio >/dev/null || groupadd -r gpio
    ok "$MODEL: /dev/ttyAMA0 frei für das Modem"
    ok "GPIO für das Firmware-Update: $(command -v pinctrl || command -v raspi-gpio || echo '/sys/class/gpio')"
else
    ok "übersprungen (${MODEL:-kein Raspberry Pi})"
fi

# ---------------------------------------------------------------------------
step "5/6 Dienste"
# Dienste aus den Vorlagen (Pfad und Web-Port), dann Berechtigungen, sudo und „Update jetzt“ – das N8 Admin-Kit,
# dasselbe wie bei jedem Update (scripts/n8-admin.sh, wie im adn-frn-server, HBlink4 und N8 Crosslink)
PORT_OLD="$(sed -n 's/^Environment=N8HS_PORT=//p' /etc/systemd/system/n8hotspot.service 2>/dev/null | head -1)"
for s in n8radio n8hotspot; do
    sed "s#/opt/n8hotspot#${N8_DIR}#g; s#N8HS_PORT=80#N8HS_PORT=${PORT_OLD:-$N8_PORT}#" "$N8_DIR/systemd/$s.service" > "/etc/systemd/system/$s.service"
    chmod 644 "/etc/systemd/system/$s.service"
done
install -m 644 "$N8_DIR/systemd/99-n8-modem.rules" /etc/udev/rules.d/99-n8-modem.rules
udevadm control --reload-rules 2>/dev/null || true
rm -f /etc/sudoers.d/n8hotspot         # bis 1.4: eigene Regel
chmod 755 "$N8_DIR/scripts/n8-admin.sh" "$N8_DIR/scripts/cleanup-legacy.sh"
"$N8_DIR/scripts/n8-admin.sh" fix-perms || warn "Nicht alles ließ sich einrichten – siehe oben (sudo $N8_DIR/scripts/n8-admin.sh check-perms)"
systemctl daemon-reload
systemctl enable -q n8radio n8hotspot
systemctl restart n8radio n8hotspot
ok "n8radio und n8hotspot gestartet und beim Booten aktiv"

# ---------------------------------------------------------------------------
step "6/6 Modem-Firmware"
ok "N8-DMR-Modem (Simplex und Duplex) liegt bei – schreiben im Browser: Admin → Betrieb → Modem-Firmware"

[ "${N8_QUIET_END:-0}" = 1 ] && { [ "$REBOOT" = 1 ] && echo -e "   ${Y}Serielle Schnittstelle umgestellt: nach der Einrichtung einmal neu starten (sudo reboot).${N}"; exit 0; }
IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
PORTSFX=""; [ "$N8_PORT" != "80" ] && PORTSFX=":$N8_PORT"
echo -e "
${G}━━ ✅ Fertig!${N}
   Weboberfläche:  ${B}http://$(hostname).local${PORTSFX}${N}  oder  ${B}http://${IP}${PORTSFX}${N}
   Login:          ${B}n8schicht${N} / ${B}n8schicht${N}  → bitte gleich ändern (Admin → My account)
   Danach:         Admin → Einstellungen: Rufzeichen, DMR-ID, Frequenz, Passwort → Speichern → Jetzt anwenden
                   Admin → Modem-Firmware (N8-DMR-Modem) und Admin → Kalibrierung
"
[ "$REBOOT" = "1" ] && echo -e "   ${Y}Die serielle Schnittstelle wurde umgestellt: bitte einmal neu starten (sudo reboot).${N}\n"
exit 0
