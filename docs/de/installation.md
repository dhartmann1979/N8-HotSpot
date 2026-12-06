# 📦 Installation & Image

[← Übersicht](../../readme.md) · **Installation** · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · [Kalibrierung](kalibrierung.md) · [Modem-Firmware](firmware.md) · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · [Fehlersuche](fehlersuche.md)

---

## Was du brauchst

| | |
|---|---|
| **Raspberry Pi** | Zero 2 W, 3, 4 (64 Bit). Ein Zero 2 W reicht völlig. |
| **Modem** | MMDVM_HS_Hat, MMDVM_HS_Dual_Hat, ZUMspot oder ein anderes MMDVM-Board, auf der Stiftleiste (GPIO) oder per USB |
| **microSD** | ab 8 GB |
| **Netz** | WLAN oder Netzwerkkabel mit Internet |
| **Zugangsdaten** | eigene DMR-ID; für volle Rechte bei der N8schicht ein Passwort von [FreeRadioID.net](https://freeradioid.net), sonst Gastzugang |

> ⚠️ **Nur mit Amateurfunk-Zulassung senden.** Frequenz und Leistung müssen zu deiner Zulassung und zum Bandplan passen. Im 70-cm-Band sind Simplex-Hotspot-Frequenzen üblich, die nicht im Satelliten- oder Relaisbereich liegen.

## Variante A: eigenes Image bauen (empfohlen)

> 💿 **Ohne Linux und ohne Kommandozeile:** Der **[N8 Image-Builder](imagebuilder.md)** baut dasselbe Image als Desktop-App
> unter Linux, Windows und macOS – und zwar nicht nur für den Raspberry Pi, sondern für alle Boards, für die es DietPi gibt.


Das Skript läuft auf einem **Linux-PC** (Debian, Ubuntu, auch WSL2), nicht auf dem Pi. Es lädt das offizielle DietPi-Image für Raspberry Pi 2/3/4/Zero 2 und richtet die Boot-Partition so ein, dass der Pi beim ersten Start alles selbst installiert.

```bash
sudo apt install git xz-utils curl
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/build-image.sh
```

<p align="center"><img src="../images/build-image.png" alt="build-image.sh" width="80%"></p>

| Frage | Bedeutung |
|---|---|
| Rechnername | Name im Netz, Vorgabe `n8-hotspot` → **http://n8-hotspot.local** |
| WLAN-Name / Passwort / Land | leer lassen, wenn der Pi am Kabel hängt – später jederzeit im Browser unter Admin → 📶 WLAN änderbar ([mehr](adminbereich.md#-wlan-seit-340)) |
| Passwort für SSH | für `root` und `dietpi`; leer = `dietpi` |
| Zeitzone | Vorgabe `Europe/Berlin` |
| Hotspot gleich mit einrichten? | Bei **J** fragt das Skript Rufzeichen, DMR-ID, Suffix, Board, Frequenz und das Passwort für dmr.die-n8schicht.de (FreeRadioID) ab. Die Werte landen in `n8hotspot-setup.json` auf der Boot-Partition und werden beim ersten Start eingelesen; danach wird die Datei gelöscht, weil sie das Passwort enthält. Bei **n** stellst du alles später im Browser ein. |

Alle Fragen gehen auch als Option, z. B. für eigene Serien-Images:

```bash
sudo ./scripts/build-image.sh --hostname n8-hotspot --wifi-ssid "MeinWLAN" --wifi-pass "geheim" \
     --password "ssh-passwort" --callsign DL1ABC --dmr-id 2621234 --board 1 --freq 438.8 \
     --net-password "FreeRadioID-Passwort" --yes
sudo ./scripts/build-image.sh --image ~/Downloads/DietPi_RPi234-ARMv8-Bookworm.img.xz   # ohne Download
```

**Was das Skript in das Image schreibt:**

- **`dietpi.txt`**: automatische Einrichtung ohne Rückfragen, mit Rechnername, Passwort, Zeitzone, deutscher Tastatur und abgeschalteter serieller Konsole
- **`dietpi-wifi.txt`**: WLAN-Name und Passwort
- **`config.txt` / `cmdline.txt`**: `enable_uart=1` und `dtoverlay=disable-bt`; die Konsole auf `serial0` wird entfernt, damit **/dev/ttyAMA0** frei für das Modem ist
- **`Automation_Custom_Script.sh`** und **`n8hotspot.tar.gz`**: vollautomatische Ersteinrichtung beim ersten Start (Dienst `n8hotspot-firstboot`, [`scripts/firstboot.sh`](../../scripts/firstboot.sh))

Ergebnis: `build/N8-Hotspot-DietPi-<datum>.img.xz` mit Prüfsumme.

### Flashen und starten

1. Mit dem **N8 Image-Builder** (Schritt 6 „SD-Karte schreiben“), dem **Raspberry Pi Imager** („Eigenes Image verwenden“, *keine* OS-Anpassungen) oder **balenaEtcher** auf die microSD schreiben.
2. Modem aufstecken, Karte in den Pi, Strom an.
3. **10–20 Minuten warten – ohne SSH, ohne Handarbeit.** DietPi richtet sich ein, dann holt der Pi den neuesten Stand von GitHub, installiert den Hotspot, richtet Rechte, sudo-Freigaben und Keep-Alive ein, prüft die Weboberfläche und startet einmal neu ([Ablauf](imagebuilder.md#erster-start--ganz-ohne-ssh-ab-330)). Klappt etwas nicht (z. B. kein Netz), geht es beim nächsten Start automatisch weiter. Den Stand zeigt der Login-Bildschirm am Pi; per SSH: `/var/log/n8hotspot-firstboot.log`.
4. Im Browser **http://n8-hotspot.local** öffnen und mit dem Werks-Login **n8schicht / n8schicht** anmelden (steht auch im Anmeldefenster), eigenes Passwort setzen. Danach fragt der **Einrichtungs-Assistent** nach Rufzeichen, DMR-ID, Modem, Frequenz und Server – alle Einstellungen passieren im Browser. Klappt `.local` nicht, findest du die IP im Router oder auf dem Login-Bildschirm am Pi.

## Variante B: geführte Einrichtung auf einem vorhandenen System

Auf einem laufenden DietPi, Raspberry Pi OS (Bookworm) oder Debian 12, per SSH:

```bash
sudo apt install git
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

## Geführte Einrichtung (setup.sh)

`setup.sh` fragt zuerst alles ab, zeigt eine Zusammenfassung und installiert erst nach deinem **J**. Jede Frage hat eine Vorgabe in `[Klammern]`, die du mit Enter übernimmst. Läuft das Skript auf einem schon eingerichteten Hotspot, schlägt es die aktuellen Werte vor. So änderst du später Frequenz oder Passwort auch per SSH.

<p align="center"><img src="../images/setup-1.png" alt="setup.sh Schritte 1–5" width="80%"></p>

| Schritt | Fragen | Hinweise |
|---|---|---|
| 1 System | – | zeigt Board und Betriebssystem und **sucht das Modem**: Jede freie serielle Schnittstelle wird nach ihrer MMDVM-Firmware gefragt (`/dev/ttyAMA0` = GPIO, `/dev/ttyACM0`/`ttyUSB0` = USB). Das gefundene Modem bestimmt die Vorgabe in Schritt 3. Ein GPIO-Hat antwortet oft erst nach dem Neustart, den die Installation verlangt. |
| 2 Station | **DMR-ID**, Rufzeichen, Hotspot-Suffix, Standort | Die ID wird **live bei FreeRadioID.net geprüft**. Das Skript schlägt Rufzeichen und Ort vor und sagt, ob die ID dort registriert ist, also ob ein persönliches Passwort möglich ist. |
| 3 Modem & Frequenz | **Board** 1–4, Frequenz in MHz (Komma oder Punkt), bei Duplex RX und TX, Color Code | Das Board legt Port, Geschwindigkeit und Simplex/Duplex fest. Die Frequenz wird geprüft (100–1000 MHz). |
| 4 DMR-Server | N8schicht oder anderer Server, **Passwort** | Bei der N8schicht: FreeRadioID-Passwort, Enter = Gast `passw0rd`. Auf einem eingerichteten Hotspot behält Enter das bisherige Passwort. |
| 5 FreeRadioID.net | Avatare, Profile, FRID-Liste | alle drei Vorgabe **ja**, siehe [FreeRadioID](freeradioid.md) |
| 6 Weboberfläche & Login | Titel, öffentlich ja/nein, **eigener Admin** | Mit eigenem Admin entfällt der Werks-Login `n8schicht`. Sonst bleibt er und die Oberfläche warnt, bis du ihn änderst. |
| 7 Zusammenfassung | **So einrichten? [J/n]** | Erst ab hier wird etwas verändert. |
| 8 Installation | – | `install.sh` (siehe unten), dann werden die Einstellungen gespeichert, die DMR-ID-Liste und die FreeRadioID-Liste geladen und die Dienste neu gestartet |

<p align="center"><img src="../images/setup-2.png" alt="setup.sh Schritte 6–8" width="80%"></p>

Wer nur die Einstellungen ändern will, ohne neu zu installieren: `sudo N8_SETUP_ONLY=1 ./scripts/setup.sh`. 

## Variante C: ohne Fragen installieren (install.sh)

`install.sh` ist der Teil, den `setup.sh` in Schritt 8 aufruft. Allein gestartet installiert es mit Vorgabewerten; alles Weitere stellst du dann im Browser ein.

```bash
sudo git clone https://github.com/dhartmann1979/N8-HotSpot /opt/n8hotspot
sudo /opt/n8hotspot/scripts/install.sh
```

<p align="center"><img src="../images/install.png" alt="install.sh" width="80%"></p>

| Schritt | Was passiert |
|---|---|
| 1 Systempakete | git, Python, avahi (für `name.local`), `dfu-util` (Firmware-Update für USB-Modems). Kein Compiler, kein MQTT-Broker. |
| 2 Dienst-Benutzer | `n8hotspot` in den Gruppen `dialout` (Modem, GPS), `gpio` (Firmware-Update), `systemd-journal` (Logs) |
| 3 Programm | Python-Umgebung in `/opt/n8hotspot/venv`, Datenbank und Konfiguration `n8radio.json` in `/opt/n8hotspot/data`. Ein vorhandenes 1.x wird nur abgeschaltet, nicht gelöscht. |
| 4 Serielle Schnittstelle | nur auf einem Raspberry Pi: UART an, Bluetooth und Konsole von `ttyAMA0` weg; danach einmal neu starten |
| 5 Dienste | Funkdienst `n8radio` und Weboberfläche `n8hotspot` als systemd-Dienste, Start beim Booten; udev-Regel für USB-Bootloader; Berechtigungen und sudo über das N8 Admin-Kit |
| 6 Modem-Firmware | N8-DMR-Modem liegt bei, geschrieben wird im Browser: [Modem-Firmware](firmware.md) |

Optionen per Umgebungsvariable:

| Variable | Wirkung |
|---|---|
| `N8_PORT=8080` | anderer Web-Port (Vorgabe 80) |
| `N8_SKIP_UART=1` | serielle Schnittstelle nicht anfassen (z. B. Modem per USB) |

## Erster Start

Hast du das Image mit Hotspot-Einstellungen gebaut oder `setup.sh` benutzt, sind die Schritte 3 und 4 schon erledigt.

1. **http://n8-hotspot.local** öffnen. Die Live-Ansicht ist sofort sichtbar.
2. **🔐 Anmelden** mit `n8schicht` / `n8schicht`. Es erscheint sofort **🔑 Mein Konto**: eigenen Benutzernamen und ein neues Passwort setzen. Solange der Werks-Login gilt, lassen sich keine Einstellungen ändern; danach funktioniert er nicht mehr.
3. **Admin → Settings**:
   - **📻 Station**: Rufzeichen, DMR-ID, zwei Ziffern für die Hotspot-ID (z. B. `01` → `262123401`), Ort
   - **📡 Modem**: Board auswählen, das trägt Port, Geschwindigkeit und Simplex/Duplex ein. Dazu die Frequenz.
   - **🛰️ DMR network**: Server (Vorgabe **DMR Die N8schicht**) und **Passwort**. Bei der N8schicht ist das dein persönliches FreeRadioID-Passwort; mit dem allgemeinen Gast-Passwort darfst du nur auf die Gast-Talkgroups senden.
4. Bei jedem Abschnitt **Save**, dann oben **Restart now**.
5. In der Statusleiste unter dem Menü müssen **Modem** und **N8schicht** einen grünen Punkt haben.
6. Einmal die [Kalibrierung](kalibrierung.md) machen.

## Aktualisieren

Am einfachsten im Browser: Hinweis **Update verfügbar → Jetzt aktualisieren** oder **Admin → ⬆️ Updates → ⬆️ Update jetzt installieren** (ab Version 1.1.0). Der Hotspot prüft jede volle Stunde selbst,
ob es eine neue Version gibt, und zeigt Admins dann einen Hinweis. Details: **[⬆️ Updates & Versionen](updates.md)**.

Auf der Konsole:

```bash
sudo /opt/n8hotspot/scripts/update.sh              # wie „Update jetzt“: vorspulen, Pakete, Dienste, Rechte, Neustart, Prüfung
```

Einstellungen, Benutzer und Statistik bleiben erhalten, sie liegen in `/opt/n8hotspot/data/n8hotspot.db`. Von 1.x auf 2.0: [Umstieg auf 2.0](update-2.0.md).

---

Weiter: [🎙️ Live & Statistik](bedienung.md)
