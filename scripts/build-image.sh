#!/usr/bin/env bash
# =============================================================================
#  N8-Hotspot – eigenes Hotspot-Image auf Basis von DietPi bauen
#
#  Läuft auf einem Linux-PC (Debian/Ubuntu, auch WSL2 mit Root), nicht auf dem Pi:
#    sudo ./scripts/build-image.sh
#
#  Ergebnis: N8-Hotspot-DietPi-<datum>.img.xz zum Flashen (Raspberry Pi Imager,
#  balenaEtcher). Beim ersten Start richtet sich der Pi selbst ein: WLAN,
#  Passwort, Zeitzone, dann N8-Hotspot 2.0 (Funkdienst n8radio, Weboberfläche, Modem-Firmware).
#
#  Optionen (sonst wird gefragt):
#    --image DATEI       vorhandenes DietPi-Image (.img oder .img.xz) statt Download
#    --url URL           anderes DietPi-Image laden
#    --hostname NAME     Rechnername (Standard n8-hotspot → http://n8-hotspot.local)
#    --wifi-ssid SSID  --wifi-pass PASSWORT  --wifi-country DE
#    --password PW       Passwort für root/dietpi (SSH)
#    --timezone ZONE     Standard Europe/Berlin
#    --callsign DL1ABC --dmr-id 2621234 [--suffix 01] [--board 1-4] [--freq 438.8] [--net-password PW]
#                        Hotspot gleich mit einrichten (sonst nach dem Start im Browser)
#    --yes               nichts fragen, Standardwerte nehmen
# =============================================================================
set -euo pipefail

URL="https://dietpi.com/downloads/images/DietPi_RPi234-ARMv8-Bookworm.img.xz"
CALL=""; DMRID=""; SUFFIX=""; BOARD=""; FREQ=""; NETPW=""
IMAGE=""; HOST="n8-hotspot"; SSID=""; WPASS=""; COUNTRY="DE"; PW=""; TZ_="Europe/Berlin"; YES=0
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${WORK:-$REPO/build}"

C='\033[0;36m'; G='\033[0;32m'; Y='\033[1;33m'; R='\033[0;31m'; B='\033[1m'; N='\033[0m'
step() { echo; echo -e "${C}━━ $*${N}"; }
ok()   { echo -e "   ${G}✓${N} $*"; }
fail() { echo -e "   ${R}✗ $*${N}"; exit 1; }
ask()  { local var=$1 prompt=$2 def=${3:-} secret=${4:-0} v
         if [ "$YES" = 1 ] || [ -n "${!var}" ]; then [ -n "${!var}" ] || printf -v "$var" '%s' "$def"; return 0; fi
         if [ "$secret" = 1 ]; then read -r -s -p "   ? $prompt: " v; echo; else read -r -p "   ? $prompt [${def}]: " v; fi
         printf -v "$var" '%s' "${v:-$def}"; }

while [ $# -gt 0 ]; do
    case "$1" in
        --image) IMAGE=$2; shift 2;;  --url) URL=$2; shift 2;;  --hostname) HOST=$2; shift 2;;
        --wifi-ssid) SSID=$2; shift 2;;  --wifi-pass) WPASS=$2; shift 2;;  --wifi-country) COUNTRY=$2; shift 2;;
        --password) PW=$2; shift 2;;  --timezone) TZ_=$2; shift 2;;  --yes|-y) YES=1; shift;;
        --callsign) CALL=$2; shift 2;;  --dmr-id) DMRID=$2; shift 2;;  --suffix) SUFFIX=$2; shift 2;;
        --board) BOARD=$2; shift 2;;  --freq) FREQ=$2; shift 2;;  --net-password) NETPW=$2; shift 2;;
        -h|--help) sed -n '2,24p' "$0"; exit 0;;
        *) fail "Unbekannte Option: $1";;
    esac
done

[ "$(id -u)" -eq 0 ] || fail "Bitte mit sudo starten (zum Einhängen des Images)."
for t in losetup mount xz curl sha256sum tar; do command -v $t >/dev/null || fail "$t fehlt (sudo apt install xz-utils curl util-linux)"; done

echo -e "
   ${B}🌙 N8-Hotspot – Image-Bau${N}
   DietPi + Funkdienst n8radio + Weboberfläche + N8-DMR-Modem
"
step "1/5 Einstellungen für den ersten Start"
ask HOST "Rechnername" "$HOST"
ask SSID "WLAN-Name (leer = nur Netzwerkkabel)" ""
if [ -n "$SSID" ]; then ask WPASS "WLAN-Passwort" "" 1; ask COUNTRY "WLAN-Land" "$COUNTRY"; fi
ask PW "Passwort für SSH (root/dietpi), leer = dietpi" "" 1
PW="${PW:-dietpi}"
ask TZ_ "Zeitzone" "$TZ_"
ok "Rechnername $HOST · WLAN ${SSID:-aus} · Zeitzone $TZ_"

# optional: hotspot settings, applied on the first start (otherwise in the browser)
HS=0
if [ "$YES" != 1 ] || [ -n "$CALL" ]; then
    if [ -n "$CALL" ]; then HS=1; else
        read -r -p "   ? Hotspot gleich mit einrichten (Rufzeichen, DMR-ID, Frequenz, Passwort)? [J/n]: " v
        case "${v:-j}" in [jJyY]*) HS=1;; esac
    fi
fi
if [ "$HS" = 1 ]; then
    ask CALL "Rufzeichen" "${CALL:-}"; CALL="${CALL^^}"
    ask DMRID "DMR-ID (7-stellig)" "${DMRID:-}"
    [[ "$DMRID" =~ ^[0-9]{7}$ ]] || fail "DMR-ID muss 7 Ziffern haben"
    ask SUFFIX "Hotspot-Suffix (2 Ziffern)" "${SUFFIX:-01}"
    echo "     1) MMDVM_HS_Hat GPIO (Simplex)  2) MMDVM_HS_Dual_Hat GPIO (Duplex)  3) ZUMspot/HS per USB  4) Repeaterboard USB"
    ask BOARD "Board" "${BOARD:-1}"
    ask FREQ "Frequenz in MHz" "${FREQ:-438.8000}"
    ask NETPW "Passwort für dmr.die-n8schicht.de (FreeRadioID; leer = Gast passw0rd)" "" 1
    ok "Hotspot $CALL · ${DMRID}${SUFFIX} · Board $BOARD · $FREQ MHz"
fi

step "2/5 DietPi-Image"
mkdir -p "$WORK"
if [ -z "$IMAGE" ]; then
    IMAGE="$WORK/$(basename "$URL")"
    if [ ! -f "$IMAGE" ]; then
        curl -fL --progress-bar -o "$IMAGE.part" "$URL" && mv "$IMAGE.part" "$IMAGE"
        if curl -fsL -o "$IMAGE.sha256" "$URL.sha256"; then
            (cd "$WORK" && sha256sum -c "$(basename "$IMAGE").sha256" >/dev/null) && ok "Prüfsumme stimmt" || fail "Prüfsumme falsch – Download wiederholen"
        fi
    fi
fi
[ -f "$IMAGE" ] || fail "Image nicht gefunden: $IMAGE"
OUT_IMG="$WORK/N8-Hotspot-DietPi-$(date +%Y%m%d).img"
case "$IMAGE" in
    *.xz) xz -dc "$IMAGE" > "$OUT_IMG" ;;
    *)    cp "$IMAGE" "$OUT_IMG" ;;
esac
ok "$(basename "$IMAGE") → $(basename "$OUT_IMG")"

step "3/5 Boot-Partition einrichten"
LOOP=$(losetup -Pf --show "$OUT_IMG")
MNT=$(mktemp -d)
cleanup() { umount "$MNT" 2>/dev/null || true; losetup -d "$LOOP" 2>/dev/null || true; rmdir "$MNT" 2>/dev/null || true; }
trap cleanup EXIT
sleep 1
[ -b "${LOOP}p1" ] || partx -a "$LOOP" 2>/dev/null || true      # containers/WSL without udev
if [ -b "${LOOP}p1" ]; then
    mount "${LOOP}p1" "$MNT"
else                                                            # last resort: mount by offset
    START=$(sfdisk -d "$OUT_IMG" | awk -F'[=,]' '/start=/{gsub(/ /,"",$2); print $2; exit}')
    mount -o loop,offset=$((START * 512)) "$OUT_IMG" "$MNT"
fi
[ -f "$MNT/dietpi.txt" ] || fail "Keine dietpi.txt auf der Boot-Partition – ist das ein DietPi-Image?"

setkv() {  # setkv KEY VALUE  (dietpi.txt)
    local k=$1 v=$2
    if grep -q "^$k=" "$MNT/dietpi.txt"; then sed -i "s|^$k=.*|$k=$v|" "$MNT/dietpi.txt"; else echo "$k=$v" >> "$MNT/dietpi.txt"; fi
}
setkv AUTO_SETUP_AUTOMATED 1
setkv AUTO_SETUP_ACCEPT_LICENSE 1
setkv AUTO_SETUP_NET_HOSTNAME "$HOST"
setkv AUTO_SETUP_GLOBAL_PASSWORD "$PW"
setkv AUTO_SETUP_TIMEZONE "$TZ_"
setkv AUTO_SETUP_LOCALE "de_DE.UTF-8"
setkv AUTO_SETUP_KEYBOARD_LAYOUT "de"
setkv AUTO_SETUP_CUSTOM_SCRIPT_EXEC 0
setkv AUTO_SETUP_HEADLESS 1
setkv SURVEY_OPTED_IN 0
setkv CONFIG_SERIAL_CONSOLE_ENABLE 0
if [ -n "$SSID" ]; then
    setkv AUTO_SETUP_NET_WIFI_ENABLED 1
    setkv AUTO_SETUP_NET_WIFI_COUNTRY_CODE "$COUNTRY"
    # dietpi-wifi.txt is sourced by bash: printf %q quotes SSID and key safely
    WF="$MNT/dietpi-wifi.txt"
    grep -v -e '^aWIFI_SSID\[0\]=' -e '^aWIFI_KEY\[0\]=' "$WF" > "$WF.new" || true
    { printf 'aWIFI_SSID[0]=%q\n' "$SSID"; printf 'aWIFI_KEY[0]=%q\n' "$WPASS"; } >> "$WF.new"
    mv "$WF.new" "$WF"
fi
ok "dietpi.txt: automatische Einrichtung, Rechnername, Passwort, Zeitzone${SSID:+, WLAN}"

CFG="$MNT/config.txt"
if [ -f "$CFG" ] && ! grep -q '^# N8-Hotspot' "$CFG"; then
    printf '\n# N8-Hotspot: PL011-UART für das MMDVM-Modem (GPIO 14/15), Bluetooth aus\nenable_uart=1\ndtoverlay=disable-bt\n' >> "$CFG"
fi
[ -f "$MNT/cmdline.txt" ] && sed -i -E 's/console=(serial0|ttyAMA0),[0-9]+ ?//g' "$MNT/cmdline.txt"
ok "config.txt/cmdline.txt: /dev/ttyAMA0 frei für das Modem"

install -m 755 "$REPO/image/Automation_Custom_Script.sh" "$MNT/Automation_Custom_Script.sh"
if [ "$HS" = 1 ]; then
    command -v python3 >/dev/null || fail "python3 fehlt (für die Hotspot-Einstellungen)"
    N8J_CALL="$CALL" N8J_ID="$DMRID" N8J_SUF="$SUFFIX" N8J_BOARD="${BOARD:-1}" N8J_FREQ="${FREQ:-438.8}" N8J_PW="$NETPW" \
    python3 - "$MNT/n8hotspot-setup.json" <<'EOF'
import json, os, sys
e = os.environ
board = {"1": ("hs_hat", "/dev/ttyAMA0", False), "2": ("hs_dual", "/dev/ttyAMA0", True),
         "3": ("hs_usb", "/dev/ttyACM0", False), "4": ("rpt_usb", "/dev/ttyACM0", True)}.get(e["N8J_BOARD"], ("hs_hat", "/dev/ttyAMA0", False))
s = {"station.callsign": e["N8J_CALL"], "station.dmr_id": e["N8J_ID"], "station.suffix": e["N8J_SUF"],
     "modem.preset": board[0], "modem.port": board[1], "modem.duplex": board[2], "dmr.slot1": board[2],
     "modem.rx_freq": e["N8J_FREQ"], "modem.tx_freq": e["N8J_FREQ"],
     "network.password": e["N8J_PW"] or "passw0rd"}
json.dump({"settings": s, "refresh_ids": True}, open(sys.argv[1], "w"))
EOF
    ok "n8hotspot-setup.json: Rufzeichen, ID, Board, Frequenz, Passwort (wird nach dem Einlesen gelöscht)"
fi
tar -C "$REPO" --exclude=./build --exclude=./data --exclude=./venv --exclude=./.pytest_cache --exclude='*/__pycache__' \
    -czf "$MNT/n8hotspot.tar.gz" .
HASH="$(git -C "$REPO" log -1 --format=%h 2>/dev/null || true)"
ok "N8-Hotspot${HASH:+ ($HASH)} und Installationsskript für den ersten Start"
sync
cleanup
trap - EXIT

step "4/5 Packen"
rm -f "$OUT_IMG.xz"
xz -T0 -6 "$OUT_IMG"
ok "$(basename "$OUT_IMG").xz ($(du -h "$OUT_IMG.xz" | cut -f1))"

step "5/5 Prüfsumme"
(cd "$WORK" && sha256sum "$(basename "$OUT_IMG").xz" > "$(basename "$OUT_IMG").xz.sha256")
ok "$(cut -c1-16 "$OUT_IMG.xz.sha256")…"

echo -e "
${G}━━ ✅ Image fertig:${N} ${B}$OUT_IMG.xz${N}

   1. Mit dem N8 Image-Builder (Schritt \"SD-Karte schreiben\"), dem Raspberry Pi Imager (\"Eigenes Image\", ohne
      OS-Anpassung) oder balenaEtcher auf eine microSD schreiben.
   2. Hotspot-Board aufstecken, microSD in den Pi, Strom an.
   3. Etwa 10–20 Minuten warten – der Pi richtet alles selbst ein (DietPi, N8-Hotspot, Rechte, ein Neustart).
   4. Im Browser ${B}http://$HOST.local${N} öffnen, Login ${B}n8schicht${N} / ${B}n8schicht${N}.
"
