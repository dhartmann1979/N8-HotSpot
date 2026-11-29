#!/usr/bin/env bash
# =============================================================================
#  N8-DMR-Modem – alle Board-Varianten bauen
#
#    ./firmware/build.sh              # alle Varianten nach firmware/bin/
#    ./firmware/build.sh hs_hat       # nur eine Variante
#
#  Braucht: arm-none-eabi-gcc (Debian/Ubuntu: gcc-arm-none-eabi libnewlib-arm-none-eabi
#  libstdc++-arm-none-eabi-newlib), git, python3. Die ST-Bibliothek STM32F10X_Lib wird beim
#  ersten Lauf in einer festen Version geholt (sie ist nicht Teil dieses Repositorys).
# =============================================================================
set -euo pipefail
FW="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$FW/N8-DMR-Modem"
OUT="$FW/bin"
LIB_REPO=https://github.com/juribeparada/STM32F10X_Lib
LIB_REF=1debc23063f3942608e2bd62d04d5e1249c47fa3

# variant|config file|make target|board|mode|tcxo|host
VARIANTS=(
  "hs_hat|MMDVM_HS_Hat.h|hs|MMDVM_HS_Hat|simplex|14.7456|gpio"
  "hs_hat_12mhz|MMDVM_HS_Hat-12mhz.h|hs|MMDVM_HS_Hat|simplex|12.2880|gpio"
  "hs_dual_hat|MMDVM_HS_Dual_Hat.h|hs|MMDVM_HS_Dual_Hat|duplex|14.7456|gpio"
  "hs_dual_hat_12mhz|MMDVM_HS_Dual_Hat-12mhz.h|hs|MMDVM_HS_Dual_Hat|duplex|12.2880|gpio"
  "zumspot_rpi|ZUMspot_RPi.h|hs|ZUMspot RPi|simplex|14.7456|gpio"
  "zumspot_dualband|ZUMspot_dualband.h|hs|ZUMspot dual band|simplex|14.7456|gpio"
  "zumspot_duplex|ZUMspot_duplex.h|hs|ZUMspot duplex|duplex|14.7456|gpio"
  "zumspot_usb|ZUMspot_USB.h|bl|ZUMspot USB|simplex|14.7456|usb"
  "zumspot_libre|ZUMspot_Libre.h|bl|ZUMspot Libre Kit|simplex|14.7456|usb"
  "nano_hotspot|Nano_hotSPOT.h|hs|Nano hotSPOT|simplex|14.7456|gpio"
  "nanodv_npi|NanoDV_NPI.h|hs|NanoDV NPi|simplex|12.2880|gpio"
  "nanodv_usb|NanoDV_USB.h|bl|NanoDV USB|simplex|12.2880|usb"
  "d2rg_mmdvm_hs|D2RG_MMDVM_HS.h|hs|D2RG MMDVM_HS|simplex|14.7456|gpio"
  "skybridge_rpi|SkyBridge_RPi.h|hs|SkyBridge|simplex|14.7456|gpio"
  "lonestar_usb|LoneStar_USB.h|bl|LoneStar USB|simplex|14.7456|usb"
  "generic_gpio|generic_gpio.h|hs|generic GPIO|simplex|14.7456|gpio"
  "generic_duplex_gpio|generic_duplex_gpio.h|hs|generic duplex GPIO|duplex|14.7456|gpio"
  "generic_duplex_usb|generic_duplex_usb.h|bl|generic duplex USB|duplex|14.7456|usb"
)

command -v arm-none-eabi-g++ >/dev/null || { echo "arm-none-eabi-g++ fehlt (apt install gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib)"; exit 1; }
if [[ ! -f "$SRC/STM32F10X_Lib/Device/stm32f10x.h" ]]; then
  echo "› hole STM32F10X_Lib @ ${LIB_REF:0:7}"
  rm -rf "$SRC/STM32F10X_Lib"
  git clone -q "$LIB_REPO" "$SRC/STM32F10X_Lib"
  git -C "$SRC/STM32F10X_Lib" checkout -q "$LIB_REF"
fi

mkdir -p "$OUT"
VERSION="$(sed -n 's/^#define N8_VERSION *"\(.*\)"/\1/p' "$SRC/version.h")"
want="${1:-}"
built=()
for v in "${VARIANTS[@]}"; do
  IFS='|' read -r id cfg target board mode tcxo host <<<"$v"
  [[ -n "$want" && "$want" != "$id" ]] && continue
  cp "$SRC/configs/$cfg" "$SRC/Config.h"
  make -s -C "$SRC" clean >/dev/null 2>&1 || true
  make -s -C "$SRC" "$target" >/dev/null 2>"$OUT/.build.log" || { cat "$OUT/.build.log"; echo "✖ $id"; exit 1; }
  bin="$SRC/bin/mmdvm_f1.bin"; [[ "$target" == bl ]] && bin="$SRC/bin/mmdvm_f1bl.bin"
  cp "$bin" "$OUT/n8-dmr-modem_${id}.bin"
  built+=("$id|$cfg|$target|$board|$mode|$tcxo|$host")
  printf '  ✔ %-22s %6s Bytes  (%s, %s, %s MHz)\n' "$id" "$(stat -c %s "$bin")" "$board" "$mode" "$tcxo"
done
rm -f "$SRC/Config.h" "$OUT/.build.log"
make -s -C "$SRC" clean >/dev/null 2>&1 || true

# manifest.json: what the web interface offers for flashing (sha256 is checked before flashing)
python3 - "$OUT" "$VERSION" "${built[@]}" <<'PY'
import hashlib, json, os, sys
out, version, rows = sys.argv[1], sys.argv[2], sys.argv[3:]
path = os.path.join(out, "manifest.json")
old = {}
if os.path.exists(path):
    old = {v["id"]: v for v in json.load(open(path)).get("variants", [])}
for r in rows:
    vid, cfg, target, board, mode, tcxo, host = r.split("|")
    f = f"n8-dmr-modem_{vid}.bin"
    data = open(os.path.join(out, f), "rb").read()
    old[vid] = {"id": vid, "file": f, "board": board, "mode": mode, "tcxo": tcxo, "host": host,
                "config": cfg, "bootloader": target == "bl", "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest()}
json.dump({"name": "N8-DMR-Modem", "version": version, "license": "GPL-3.0-or-later",
           "source": "firmware/N8-DMR-Modem", "variants": [old[k] for k in sorted(old)]},
          open(path, "w"), indent=1)
print(f"  → {path} ({len(old)} Varianten, Version {version})")
PY
