#!/usr/bin/env bash
# Baut ein kleines DietPi-ähnliches Test-Image (MBR, FAT32-Boot + leere Root) als .img.xz
# für den Selbsttest der App:  N8IB_SELFTEST=<ziel>.img.xz ./n8_imagebuilder
# Braucht: python3, mkfs.fat (dosfstools), mcopy (mtools), xz
set -euo pipefail
OUT="${1:?Ziel, z. B. /tmp/test/DietPi_RPi234-ARMv8-Trixie.img.xz}"
IMG="${OUT%.xz}"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
truncate -s 192M "$IMG"
python3 - "$IMG" <<'PY'
import struct, sys
def e(t, start, n): return struct.pack('<B3sB3sII', 0, b'\0'*3, t, b'\0'*3, start, n)
with open(sys.argv[1], 'r+b') as f:
    f.seek(440); f.write(struct.pack('<I', 0x4e384953) + b'\0\0')
    f.write(e(0x0c, 8192, 131072) + e(0x83, 139264, 393216 - 139264) + b'\0' * 32 + b'\x55\xaa')
PY
truncate -s 64M "$T/boot.fat"
mkfs.fat -F 32 -n bootfs "$T/boot.fat" >/dev/null
printf 'AUTO_SETUP_AUTOMATED=0\nAUTO_SETUP_NET_HOSTNAME=DietPi\nAUTO_SETUP_GLOBAL_PASSWORD=dietpi\n' > "$T/dietpi.txt"
printf '[all]\n' > "$T/config.txt"
printf 'console=serial0,115200 console=tty1 root=PARTUUID=1-02 rootwait\n' > "$T/cmdline.txt"
printf 'aWIFI_SSID[0]=\x27\x27\n' > "$T/dietpi-wifi.txt"
mcopy -i "$T/boot.fat" "$T/dietpi.txt" "$T/config.txt" "$T/cmdline.txt" "$T/dietpi-wifi.txt" ::/
dd if="$T/boot.fat" of="$IMG" bs=512 seek=8192 conv=notrunc status=none
rm -f "$OUT"; xz -T0 -1 "$IMG"
echo "$OUT"
