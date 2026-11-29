# N8-DMR-Modem – eigene Firmware für ADF7021-Hotspots

**N8-DMR-Modem** ist die Firmware des N8-Hotspot 2.0 für Hotspot-Platinen mit STM32F103 und ADF7021
(MMDVM_HS_Hat, MMDVM_HS_Dual_Hat, ZUMspot, Nano hotSPOT, NanoDV, D2RG, SkyBridge, LoneStar und Selbstbau).
Sie ist ein Fork von [MMDVM_HS](https://github.com/juribeparada/MMDVM_HS) von Andy Uribe CA6JAU,
reduziert auf **DMR** (Simplex und Duplex) und an vielen Stellen verbessert.

Das serielle Protokoll bleibt das MMDVM-Protokoll (Version 1). Die Firmware arbeitet deshalb mit dem
N8-Hotspot 2.0 **und** weiterhin mit MMDVMHost, Pi-Star oder WPSD (nur im Modus DMR). Ein Rückweg ist
also jederzeit möglich.

## Was gegenüber MMDVM_HS besser ist

| # | Änderung | Wirkung |
|---|---|---|
| 1 | **Nur DMR**: D-Star, YSF, P25, NXDN, M17, POCSAG und der Modus-Scan entfernt | 40 % weniger Flash (57,9 → 35,0 KB), 28 % weniger statischer RAM (12,4 → 8,9 KB), kürzere Hauptschleife, keine Moduswechsel durch Fehlerkennung |
| 2 | **Ringpuffer ohne geteiltes „voll“-Flag** (`BitRB`) | Behebt eine Race-Condition zwischen Interrupt und Hauptschleife: das Flag konnte nach einem Lesen gesetzt bleiben, dann ging ein empfangenes Bit verloren (Bit-Slip → DMR-Sync verloren), obwohl Platz war |
| 3 | **UART-FIFO Off-by-one behoben** (`SerialSTM`) | Das 256. Byte machte Kopf = Ende, ein voller Puffer sah leer aus und alle Bytes darin gingen verloren |
| 4 | **Frames ganz oder gar nicht senden** | Passt ein Frame nicht mehr in den Sendepuffer, wartet die Firmware kurz und verwirft sonst den ganzen Frame – vorher kam ein halber Frame beim Host an und brachte dessen Parser aus dem Tritt |
| 5 | **Empfang: bis zu 32 Bits je Durchlauf** statt genau einem | Der Empfangspuffer läuft nicht mehr über, wenn die serielle Schnittstelle gerade viel zu tun hat; RX-Puffer zusätzlich auf 2048 Bit (213 ms) verdoppelt |
| 6 | **Exakte PLL-Rechnung mit Ganzzahlen** statt `double`/`float` | 70 cm: größter Frequenzfehler 42 → 28 Hz (das ist die halbe Rasterweite, besser geht es nicht), 23 cm/UHF2: 84 → 56 Hz; kein Soft-Float mehr im Flash |
| 7 | **Frequenzen außerhalb des PLL-Bereichs werden abgelehnt** | Mit 14,7456-MHz-TCXO lief der 8-Bit-Teiler oberhalb 470 MHz über und die alte Firmware sendete still auf einer falschen Frequenz; außerdem müssen jetzt RX **und** TX im Band liegen (vorher reichte eine der beiden), und die Sendeleistung wird erst nach gültiger Frequenz übernommen |
| 8 | **Robuster Frame-Parser** | Längenbyte < 3 wird sofort verworfen (vorher lief der Parser durch alle 256 Pufferbytes), ein angefangener Frame wird nach 50 ms ohne neues Byte verworfen (vorher erst nach 5 s ohne Statusabfrage) |
| 9 | **Hardware-Watchdog (IWDG, ca. 2 s)** | Hängt die Firmware irgendwo (z. B. Warten auf einen toten ADF7021-Takt), startet der Mikrocontroller neu, statt stumm zu bleiben |
| 10 | **Schnellere Sync-Suche** (SWAR-Popcount mit Früh-Abbruch) | Die Sync-Korrelation läuft bei jedem Bit (9600/s) gegen vier Sync-Wörter; statt 8 Tabellenzugriffen je Vergleich genügt meist eine 32-Bit-Prüfung |
| 11 | **Diagnose-Befehl `0xA0` (N8_INFO)** | Laufzeit, Überläufe RX/TX, verworfene Frames, Grund des letzten Neustarts (z. B. Watchdog) und Build-Merkmale – die Weboberfläche zeigt sie an |
| 12 | **Reproduzierbare Builds** | Keine Uhrzeit, keine Git-ID im Versionstext: derselbe Quellcode ergibt Byte für Byte dieselbe Datei, die Weboberfläche prüft die SHA-256 vor dem Flashen |

Die Versionskennung sieht so aus: `MMDVM_HS_Hat-v1.6.0-N8.1.0.0 20261129 14.7456MHz ADF7021 N8-DMR-Modem (MMDVM_HS by CA6JAU)`.
Der Board-Name bleibt vorne, daran erkennen Hosts die HS-Familie.

Die Tests in [`tests/host_test.cpp`](tests/host_test.cpp) vergleichen die neue Sync-Korrelation mit dem Original
(2 Mio. Muster) und die PLL-Rechnung mit der exakten Frequenz und dem alten Gleitkomma-Code in allen Bändern.

## Varianten

`./firmware/build.sh` baut alle Varianten nach [`bin/`](bin/), dazu `bin/manifest.json` mit Board, Simplex/Duplex,
TCXO, Größe und SHA-256. Die Weboberfläche des Hotspots liest dieses Manifest (**Admin → Betrieb → Modem-Firmware**).

| Datei | Board | Betrieb | TCXO |
|---|---|---|---|
| `n8-dmr-modem_hs_hat.bin` | MMDVM_HS_Hat 1.1–1.4 | Simplex | 14,7456 MHz |
| `n8-dmr-modem_hs_hat_12mhz.bin` | MMDVM_HS_Hat | Simplex | 12,288 MHz |
| `n8-dmr-modem_hs_dual_hat.bin` | MMDVM_HS_Dual_Hat 1.0 | Duplex | 14,7456 MHz |
| `n8-dmr-modem_hs_dual_hat_12mhz.bin` | MMDVM_HS_Dual_Hat | Duplex | 12,288 MHz |
| `n8-dmr-modem_zumspot_rpi.bin` · `_dualband` · `_duplex` | ZUMspot RPi | Simplex / Duplex | 14,7456 MHz |
| `n8-dmr-modem_zumspot_usb.bin` · `_libre` | ZUMspot USB, Libre Kit (USB-Bootloader) | Simplex | 14,7456 MHz |
| `n8-dmr-modem_nano_hotspot.bin` | Nano hotSPOT | Simplex | 14,7456 MHz |
| `n8-dmr-modem_nanodv_npi.bin` · `_usb` | NanoDV NPi / USB | Simplex | 12,288 MHz |
| `n8-dmr-modem_d2rg_mmdvm_hs.bin` | D2RG MMDVM_HS | Simplex | 14,7456 MHz |
| `n8-dmr-modem_skybridge_rpi.bin` | BridgeCom SkyBridge | Simplex | 14,7456 MHz |
| `n8-dmr-modem_lonestar_usb.bin` | LoneStar USB-Stick | Simplex | 14,7456 MHz |
| `n8-dmr-modem_generic_gpio.bin` · `_duplex_gpio` · `_duplex_usb` | Selbstbau | Simplex / Duplex | 14,7456 MHz |

## Selbst bauen

```bash
sudo apt install gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
./firmware/build.sh            # alle
./firmware/build.sh hs_hat     # eine
```

Die ST-Bibliothek `STM32F10X_Lib` holt das Skript beim ersten Lauf in einer festen Version von
[juribeparada/STM32F10X_Lib](https://github.com/juribeparada/STM32F10X_Lib); sie liegt nicht in diesem Repository.

## Flashen

Am einfachsten im Browser: **Admin → Betrieb → Modem-Firmware** wählt die passende Datei, prüft sie, flasht über den
STM32-Bootloader (GPIO-Platinen: BOOT0 = GPIO 20, Reset = GPIO 21, `/dev/ttyAMA0`), liest zur Kontrolle zurück und
startet das Modem neu. Von Hand geht es wie bisher mit `stm32flash`:

```bash
sudo stm32flash -v -w firmware/bin/n8-dmr-modem_hs_hat.bin -g 0x0 -R -i 20,-21,21:-20,21 /dev/ttyAMA0
```

Der STM32-Bootloader steckt im ROM des Mikrocontrollers – auch ein abgebrochenes Flashen lässt sich immer wiederholen.

## Lizenz

MMDVM_HS steht unter **GPLv2 oder später** ([LICENCE](N8-DMR-Modem/LICENCE)); alle Copyright-Vermerke der
ursprünglichen Autorinnen und Autoren (G4KLX, CA6JAU, KI6ZUM, DB9MAT, DF2ET, DB4PLE, G4EML u. a.) bleiben erhalten.
N8-DMR-Modem wird als Ganzes unter **GPLv3 oder später** weitergegeben, wie der N8-Hotspot. Geänderte Dateien
tragen den Vermerk „N8-DMR-Modem contributors“; der unveränderte Ausgangsstand ist der erste Firmware-Commit im
Verlauf dieses Repositorys (MMDVM_HS @ `183a03f`). Der Quellcode zu jeder `.bin` liegt in diesem Repository.

Die README von MMDVM_HS ([README.MMDVM_HS.md](N8-DMR-Modem/README.MMDVM_HS.md)) schließt eine kommerzielle Nutzung
der Firmware aus; daran halten wir uns, N8-DMR-Modem ist für den Amateurfunk gedacht.

Die `STM32F10X_Lib` enthält Code von STMicroelectronics (Standard Peripheral Library) und von Roger Clark
(STM32duino, USB). Ihre Lizenzbedingungen gelten für diese Teile; vor einer Weitergabe außerhalb des
Amateurfunk-Projekts bitte prüfen.
