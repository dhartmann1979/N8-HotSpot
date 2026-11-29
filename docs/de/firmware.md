# 📟 Modem-Firmware (N8-DMR-Modem)

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · [Kalibrierung](kalibrierung.md) · **Modem-Firmware** · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · [Fehlersuche](fehlersuche.md)

---

N8-Hotspot 2.0 bringt eine eigene Firmware für Hotspot-Boards mit STM32F103 und ADF7021 mit: **N8-DMR-Modem**, für **Simplex und Duplex**. Sie ist ein Fork von MMDVM_HS (CA6JAU), auf DMR reduziert und an vielen Stellen verbessert: stabilere Puffer, genauere Frequenz, Hardware-Watchdog und ein Diagnosebefehl. Alle Änderungen stehen in [`firmware/README.md`](../../firmware/README.md).

Das serielle Protokoll bleibt das MMDVM-Protokoll. Die Firmware läuft deshalb auch mit MMDVMHost, Pi-Star oder WPSD (nur DMR), ein Rückweg ist jederzeit möglich.

<p align="center"><img src="../images/admin-firmware.png" alt="Modem-Firmware" width="80%"></p>

## Im Browser schreiben

1. **Admin → Betrieb → Modem-Firmware.** Oben steht, was gerade am Modem-Port antwortet. Mit N8-DMR-Modem siehst du zusätzlich Laufzeit, letzten Neustart (z. B. *Watchdog*) und Pufferüberläufe.
2. Die Variante, die zu deinem Board passt, ist vorgewählt und als **„passt zu deinem Modem“** markiert. Erkannt wird sie am Firmware-Text des Modems: Board-Name, TCXO (14,7456 oder 12,288 MHz), ein oder zwei ADF7021, GPIO oder USB. Wird nichts erkannt, wähle die Variante, die auf deinem Board steht.
3. **⚡ Firmware schreiben**, Abfrage bestätigen. Der Fortschritt läuft rechts mit:
   *Modem-Port freigeben → Bootloader → Löschen → Schreiben → Prüfen (Zurücklesen) → Neustart → Modem antwortet*.
4. Nach etwa einer Minute meldet sich das Modem mit der neuen Firmware. Der Funkdienst übernimmt es wieder von selbst.

<p align="center">
  <img src="../images/firmware-flash.png" alt="Schreiben" width="45%">
  &nbsp;
  <img src="../images/firmware-done.png" alt="Fertig" width="45%">
</p>

> ✅ Jede Datei wird **vor** dem Löschen geprüft: Größe, Vektortabelle, Startadresse, bei mitgelieferten Dateien die SHA-256 aus `firmware/bin/manifest.json`. Nach dem Schreiben liest der Hotspot alles zurück und vergleicht es.
>
> 🛟 Der STM32-Bootloader steckt im ROM des Mikrocontrollers. Auch ein abgebrochenes Schreiben (Stromausfall) lässt sich immer wiederholen. Eine falsche TCXO-Variante ergibt nur eine falsche Frequenz und lässt sich durch erneutes Schreiben beheben.

## Wie geschrieben wird

| Board | Weg |
|---|---|
| Serielle Boards: Hats auf dem Pi (MMDVM_HS_Hat, Dual Hat, ZUMspot RPi, NanoDV NPi, Nano hotSPOT, D2RG, SkyBridge, MMDVM-Repeater-Hats) und Boards an einem Seriell-Adapter | STM32-ROM-Bootloader über eine serielle Schnittstelle (8E1, ST AN3155), wie WPSD und Pi-Star mit `stm32flash`. Wie das Board in den Bootloader kommt, stellst du unter **🔌 Weg in den Bootloader** ein, siehe unten. |
| USB-Boards (ZUMspot USB, NanoDV USB, LoneStar, Libre Kit) | Maple-Bootloader: Reset über die USB-Schnittstelle, dann `dfu-util` (Gerät 1eaf:0003). **Noch ohne Test an echter Hardware.** |

### 🔌 Weg in den Bootloader (GPIO, RS232/UART)

<p align="center"><img src="../images/firmware-how-gpio.png" alt="Weg in den Bootloader: GPIO" width="90%"></p>

| Weg | Wofür | Einstellungen |
|---|---|---|
| **📍 GPIO des Pi** (Vorgabe) | Hats auf der Stiftleiste | UART `/dev/ttyAMA0`, BOOT0 an **GPIO 20**, Reset an **GPIO 21** (BCM), wie `stm32flash -i 20,-21,21:-20,21`. Andere Pins lassen sich eintragen (2 bis 27, nicht 14/15). |
| **🔁 Seriell-Adapter (DTR/RTS)** | Board an einem USB-Seriell-Adapter (FTDI, CP210x, CH340), RS232/TTL | Schnittstelle z. B. `/dev/ttyUSB0`; Verdrahtung *RTS → BOOT0, DTR → Reset* oder umgekehrt; „Leitungen invertiert“ für Adapter mit Transistorstufe. |
| **✋ Von Hand (BOOT0-Jumper)** | jedes Board ohne Steuerleitungen, auch ein Board, dessen Firmware nicht mehr startet | Nach **Schreiben** BOOT0 auf 1 stellen und Reset drücken, der Hotspot wartet bis zu 90 Sekunden. Danach BOOT0 wieder auf 0 und Reset. |

<p align="center">
  <img src="../images/firmware-how-serial.png" alt="Seriell-Adapter" width="48%">
  &nbsp;
  <img src="../images/firmware-how-manual.png" alt="Von Hand" width="48%">
</p>

Dazu wählst du die **Geschwindigkeit** (19200 bis 115200 Baud, Vorgabe 57600; der Bootloader erkennt sie selbst). Die Wahl merkt sich der Hotspot in `data/firmware/flash.json`. Die Vorgabe für die Pins kommt aus `N8HS_BOOT0` / `N8HS_NRST` in der Unit der Weboberfläche, sonst 20/21.

> 🔍 **Antwortet der Bootloader nicht,** prüft der Hotspot selbst die Verdrahtung: Er fragt die normale Modem-Firmware einmal mit BOOT0 high und einmal bei gehaltenem Reset. Startet sie trotz BOOT0 high, ist BOOT0 bei diesem Board nicht mit dem eingestellten GPIO verbunden (häufig bei Hat-Klonen). Dann hilft der Weg **✋ Von Hand (BOOT0-Jumper)**. Antwortet sie sogar bei gehaltenem Reset, ist auch der Reset-Pin falsch. Gelöscht wird dabei nichts.

### 🚦 Statuszeile, BOOT0 und Reset von Hand

Oben auf der Seite steht eine Statuszeile mit dem Stand des **Updates** (mit Fortschritt), dem **Modem** und den **GPIO-Pins** TX, RX, BOOT0 und RST als Leuchten. Beim Weg *GPIO des Pi* hat sie zwei Knöpfe:

- Der Schalter **BOOT0 low/high** setzt den BOOT0-Pin von Hand (high nach einer Rückfrage).
- **⟲ Reset (RST)** gibt einen kurzen Reset-Impuls (100 ms low).

<p align="center"><img src="../images/firmware-status.png" alt="Statuszeile mit BOOT0 und Reset" width="95%"></p>

| BOOT0 | nach ⟲ Reset |
|---|---|
| low (Betrieb) | Das Modem startet seine Firmware neu, n8radio verbindet sich von selbst wieder. Hilft, wenn das Modem hängt. |
| high | Das Modem startet seinen **Bootloader**, der Hotspot sendet nicht mehr. So lässt sich zum Beispiel mit `stm32flash` von Hand schreiben. Danach den Schalter auf **low** und **⟲ Reset**. |

<p align="center"><img src="../images/firmware-status-boot0.png" alt="Statuszeile: BOOT0 high" width="95%"></p>

Die Knöpfe gibt es nur für Admins und nur mit GPIO-Zugriff. Sie sind gesperrt, solange die Firmware geschrieben wird oder die Kalibrierung läuft; Reset auch während eines Durchgangs. Jede Aktion steht im Audit-Protokoll.

### 📍 GPIO-Pins live und GPIO-Rechte

Beim Weg **GPIO des Pi** zeigt die Seite die vier Pins, auf die es ankommt, und frischt sie jede Sekunde auf, auch während die Firmware geschrieben wird:

| Pin | GPIO (BCM) · Stiftleiste | im Betrieb | beim Schreiben |
|---|---|---|---|
| **TX** | 14 · Pin 8 | UART TXD0, high in Ruhe | Daten zum Bootloader |
| **RX** | 15 · Pin 10 | UART RXD0, high in Ruhe | Antworten des Bootloaders |
| **BOOT0** | 20 · Pin 38 (einstellbar) | Ausgang, **low** = Firmware startet | **high** = Bootloader |
| **RST** | 21 · Pin 40 (einstellbar) | Ausgang, **high** = Modem läuft | kurz **low** = Reset |

<p align="center"><img src="../images/firmware-gpio-flash.png" alt="GPIO-Pins während des Schreibens: BOOT0 high" width="90%"></p>

Zu jedem Pin stehen Funktion (UART, Ausgang, Eingang), Pull-Widerstand und Pegel. Die Seite warnt, wenn TX/RX nicht auf dem UART liegen (`enable_uart=1` fehlt) oder BOOT0 im Betrieb high ist. Die Anzeige liest nur, an den Pins ändert sie nichts.

Darunter steht, ob die Weboberfläche die Pins schalten darf: das Werkzeug (`pinctrl` oder `raspi-gpio`), die Gruppe `gpio` und die Geräte `/dev/gpiomem*` und `/dev/gpiochip*`. Dasselbe prüft der Hotspot **vor** dem Schreiben. Fehlt etwas, bricht er ab, bevor das Modem freigegeben oder etwas gelöscht wird.

<p align="center"><img src="../images/firmware-gpio-perm.png" alt="Kein Zugriff auf die GPIO-Pins" width="90%"></p>

Repariert wird mit **Admin → System → 🔐 Berechtigungen & sudo → Korrigieren** oder auf der Konsole:

```bash
sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms
sudo systemctl restart n8hotspot      # nur, wenn die Gruppe gpio neu dazukam
```

Das installiert `pinctrl` (Paket `raspi-utils`, auf älteren Systemen `raspi-gpio`) nach, legt die Gruppe `gpio` an, nimmt den Dienstbenutzer auf, gibt `/dev/gpiomem*` und `/dev/gpiochip*` mit der udev-Regel `/etc/udev/rules.d/99-n8-gpio.rules` für die Gruppe frei und setzt `enable_uart=1` und `dtoverlay=disable-bt`, wenn sie in `config.txt` fehlen (dann einmal neu starten). Installation und jedes Update erledigen das ebenso.

Erkannt werden STM32F1 (MMDVM_HS) und STM32F4/F7 (MMDVM-Repeaterboards). N8-DMR-Modem passt nur auf STM32F1. Auf einem F4/F7 bricht der Hotspot vor dem Löschen ab.

## Eigene Datei

Unter **📁 Eigene Datei** kannst du eine selbst gebaute `.bin` hochladen (höchstens 128 KB). Mit **MMDVM-Repeaterboard (STM32F4/F7, bis 2 MB)** geht auch eine MMDVM-Firmware für Repeaterboards wie MMDVM_HAT, ZUM Board oder Repeater Builder, über denselben seriellen Weg wie bei WPSD. Sie wird geprüft und mit ihrem Firmware-Text angezeigt. Erst dann kannst du sie schreiben. Ein ELF-, HEX- oder ZIP-Archiv wird abgelehnt, ebenso eine Datei für die falsche Startadresse (GPIO ab `0x08000000`, USB-Bootloader ab `0x08002000`).

Selbst bauen:

```bash
sudo apt install gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
./firmware/build.sh hs_hat
```

## Von Hand (ohne Weboberfläche)

```bash
sudo systemctl stop n8radio
sudo stm32flash -v -w /opt/n8hotspot/firmware/bin/n8-dmr-modem_hs_hat.bin -g 0x0 -R -i 20,-21,21:-20,21 /dev/ttyAMA0
sudo systemctl start n8radio
```

## Lizenz

MMDVM_HS steht unter der **GPL v2 oder später**, N8-DMR-Modem wird als Ganzes wie der Hotspot unter der **GPL v3 oder später** weitergegeben. Alle Copyright-Vermerke von MMDVM_HS (CA6JAU) und MMDVM (G4KLX) bleiben erhalten. Der vollständige Quellcode jeder mitgelieferten `.bin` liegt in [`firmware/N8-DMR-Modem`](../../firmware/N8-DMR-Modem), gebaut wird reproduzierbar mit `firmware/build.sh`. Die Nutzungsbedingungen von MMDVM_HS gelten weiter: **keine kommerzielle Nutzung**.

---

Weiter: [🛰️ GPS & D-APRS](gps-aprs.md)
