# 💿 N8 Image-Builder – Hotspot-Image für jedes Board

<p align="center"><img src="../images/imagebuilder/logo.png" alt="N8 Image-Builder" width="70%"></p>

Der **N8 Image-Builder** ist ein Programm für **Linux, Windows und macOS**. Er baut ein fertiges N8-Hotspot-Image auf Basis
von **DietPi** – für den Raspberry Pi und gut 80 weitere Einplatinenrechner (Orange Pi, NanoPi, Odroid, Radxa/ROCK, Pine64 …).
Du wählst Board und Modem, gibst WLAN, Passwort und auf Wunsch gleich Rufzeichen, DMR-ID und Frequenz ein, und bekommst eine
`.img`-Datei zum Flashen. Beim ersten Start richtet sich der Hotspot selbst ein.

- 🧭 Assistent in fünf Schritten: **Board → Modem → Netzwerk & Zugang → Hotspot → Image bauen**
- 📋 Board- und Modem-Liste orientiert an **WPSD** (Pi-Modelle, MMDVM-Hats und USB-Modems), dazu alle Boards, für die DietPi Images baut
- ⚡ Bei jedem Modem steht, ob es eine Variante der eigenen Firmware **N8-DMR-Modem** gibt
- 🔒 Lädt das Image direkt von dietpi.com und prüft die **SHA-256-Prüfsumme**
- 🛡️ **Keine Administrator- oder Root-Rechte**: Die App schreibt die Einstellungen direkt in die FAT-Partition der Image-Datei,
  ohne sie einzuhängen. Das klappt deshalb überall gleich
- 💾 Merkt sich deine Angaben (ohne Passwörter)

Geschrieben in **Dart/Flutter**, Quelltext im Ordner [`imagebuilder/`](../../imagebuilder). GPLv3 wie der ganze Hotspot.
Für Linux gibt es weiterhin das Kommandozeilen-Skript [`scripts/build-image.sh`](installation.md#variante-a-eigenes-image-bauen-empfohlen).

## Inhalt

1. [Herunterladen](#herunterladen)
2. [Installieren und starten: Linux](#-linux) · [Windows](#-windows) · [macOS](#-macos)
3. [Schritt für Schritt](#schritt-für-schritt)
4. [Image auf die microSD schreiben](#image-auf-die-microsd-schreiben)
5. [Unterstützte Boards](#unterstützte-boards) · [Modems](#unterstützte-modems)
6. [So funktioniert es](#so-funktioniert-es) · [Fehlersuche](#fehlersuche) · [Selbst bauen](#selbst-bauen)

## Herunterladen

<p align="center">
  <a href="https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-Windows-x64.zip"><img alt="Windows herunterladen" src="https://img.shields.io/badge/Windows-herunterladen-0a84ff?style=for-the-badge"></a>
  <a href="https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-macOS.zip"><img alt="macOS herunterladen" src="https://img.shields.io/badge/macOS-herunterladen-5e5ce6?style=for-the-badge&logo=apple&logoColor=white"></a>
  <a href="https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-Linux-x64.tar.gz"><img alt="Linux herunterladen" src="https://img.shields.io/badge/Linux-herunterladen-30d158?style=for-the-badge&logo=linux&logoColor=white"></a>
</p>

Ein Klick lädt immer die neueste Version. Alle Versionen stehen auf der
[Release-Seite](https://github.com/dhartmann1979/N8-HotSpot/releases/latest), dort ganz oben im Kasten **N8 Image-Builder**:

| System | Datei | Voraussetzung |
|---|---|---|
| 🐧 Linux DEB / RPM / Arch | `n8-hotspot-imagebuilder_…_amd64.deb`, `n8-hotspot-imagebuilder-….x86_64.rpm`, `n8-hotspot-imagebuilder-…-x86_64.pkg.tar.zst` | Debian 12 / Ubuntu 22.04 / Mint 21 oder neuer, Fedora, openSUSE, Arch, CachyOS |
| 🍓 Linux ARM64 (Raspberry Pi 4/5 mit 64-Bit-System, ARM-Notebooks) | `n8-hotspot-imagebuilder_…_arm64.deb`, `….aarch64.rpm`, `…-aarch64.pkg.tar.zst`, `N8-Image-Builder-Linux-arm64.tar.gz` | Raspberry Pi OS 64 Bit, Debian, Ubuntu, Fedora, Arch Linux ARM |
| 🪟 Windows ARM64 | `N8-Image-Builder-Windows-arm64.zip` | Windows 11 auf ARM (Snapdragon) |
| 🐧 Linux (x86_64, alle anderen) | `N8-Image-Builder-Linux-x64.tar.gz` | Ubuntu 22.04 / Debian 12 oder neuer, GTK 3 |
| 🪟 Windows | `N8-Image-Builder-Windows-x64.zip` | Windows 10 oder 11, 64 Bit |
| 🍎 macOS | `N8-Image-Builder-macOS.zip` | macOS 12 oder neuer (Intel und Apple Silicon) |

Prüfsummen stehen in `N8-Image-Builder-SHA256SUMS.txt`. Für das fertige Image brauchst du etwa **4 GB freien Platz**
(Download 200–400 MB plus entpacktes Image 1–3 GB).

## 🐧 Linux

### Mit Paket (Debian, Ubuntu, Mint, Fedora, openSUSE, Arch, CachyOS)

```bash
sudo apt install ./n8-hotspot-imagebuilder_*_$(dpkg --print-architecture).deb   # Debian, Ubuntu, Mint, Raspberry Pi OS
sudo dnf install ./n8-hotspot-imagebuilder-*.$(uname -m).rpm         # Fedora (openSUSE: sudo zypper install …)
sudo pacman -U n8-hotspot-imagebuilder-*-$(uname -m).pkg.tar.zst     # Arch, CachyOS, Manjaro, Arch Linux ARM
```

Danach im Startmenü **N8 Image-Builder** oder `n8-hotspot-imagebuilder` im Terminal. Entfernen: `sudo apt remove` bzw.
`sudo dnf remove` / `sudo pacman -R n8-hotspot-imagebuilder`.

**Paketquelle einbinden** (Updates kommen dann mit den normalen System-Updates):

```bash
# Debian, Ubuntu, Mint
curl -fsSL https://dhartmann1979.github.io/adn-frn-server/n8schicht.gpg | sudo tee /usr/share/keyrings/n8schicht.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/n8schicht.gpg] https://dhartmann1979.github.io/adn-frn-server/deb stable main" | sudo tee /etc/apt/sources.list.d/n8schicht.list
sudo apt update && sudo apt install n8-hotspot-imagebuilder

# Fedora, openSUSE
sudo curl -fsSL -o /etc/yum.repos.d/n8schicht.repo https://dhartmann1979.github.io/adn-frn-server/n8schicht.repo
sudo dnf install n8-hotspot-imagebuilder            # openSUSE: sudo zypper addrepo https://dhartmann1979.github.io/adn-frn-server/n8schicht.repo && sudo zypper install n8-hotspot-imagebuilder

# Arch, CachyOS, Manjaro – Schlüssel holen, Fingerabdruck mit der Seite N8-Software vergleichen, dann:
curl -fsSL https://dhartmann1979.github.io/adn-frn-server/n8schicht.asc | sudo pacman-key --add -
sudo pacman-key --lsign-key <Fingerabdruck>
printf '\n[n8schicht]\nServer = https://dhartmann1979.github.io/adn-frn-server/arch/$arch\n' | sudo tee -a /etc/pacman.conf
sudo pacman -Sy n8-hotspot-imagebuilder
```

Alle Schritte mit Bildern und Kopier-Knöpfen: **[N8-Software im Portal](https://www.auf-der-nachtschicht.de/software)**.

**Icons:** Der Image-Builder bringt ein hochauflösendes Icon-Set (16–512 px, HiDPI) für **GNOME und KDE** mit. Dock, Taskleiste
und Alt+Tab zeigen beim Ausführen das N8-Logo.

### Mit tar.gz (alle anderen)

```bash
tar xzf N8-Image-Builder-Linux-x64.tar.gz
cd N8-Image-Builder-*-linux-x64
./n8_imagebuilder            # sofort starten
./install.sh                 # optional: Startmenü-Eintrag, Icons für GNOME/KDE, Befehl n8-hotspot-imagebuilder (nur für dich, ohne sudo)
```

Fehlt GTK (sehr schlanke Systeme): `sudo apt install libgtk-3-0`. Das fertige Image landet im Ordner **Downloads**.
Entfernen: `./install.sh --remove` und den Ordner löschen.

## 🪟 Windows

1. ZIP-Datei mit Rechtsklick → **Alle extrahieren …** entpacken, z. B. nach `Dokumente\N8 Image-Builder`.
2. `n8_imagebuilder.exe` doppelklicken.
3. Das Programm ist nicht von Microsoft signiert. Zeigt Windows **„Der Computer wurde durch Windows geschützt“** (SmartScreen),
   auf **Weitere Informationen** und dann **Trotzdem ausführen** klicken. Das kommt nur beim ersten Start.
4. Fragt die Windows-Firewall nach: Die App braucht nur ausgehende Verbindungen zu dietpi.com, „Abbrechen“ ist in Ordnung.

Das Image landet im Ordner **Downloads**. Die nötigen Visual-C++-Dateien liegen bei, es muss nichts nachinstalliert werden.

## 🍎 macOS

1. ZIP-Datei doppelklicken, **N8 Image-Builder.app** in den Ordner **Programme** ziehen.
2. Beim ersten Start: Die App ist nicht von Apple beglaubigt. Rechtsklick (Ctrl-Klick) auf die App → **Öffnen** → **Öffnen**.
   Ab macOS 15: einmal normal starten, dann **Systemeinstellungen → Datenschutz & Sicherheit → „Dennoch öffnen“**.
3. Alternativ im Terminal: `xattr -dr com.apple.quarantine "/Applications/N8 Image-Builder.app"`

Das Image landet im Ordner **Downloads** (beim ersten Speichern fragt macOS eventuell, ob die App darauf zugreifen darf).

## Schritt für Schritt

Die App sieht auf allen drei Systemen gleich aus (eigene Schrift und N8-Farben), die Bilder unten stammen aus der Linux-Fassung.

### 1. Board wählen

<p align="center"><img src="../images/imagebuilder/01-board.png" alt="Schritt 1: Board" width="90%"></p>

Oben die Familien (Raspberry Pi, Orange Pi, NanoPi, Odroid, Radxa/ROCK, Pine64, Weitere) oder einfach suchen.
Jede Karte zeigt Architektur, ob ein 40-poliger Pi-kompatibler Stecker da ist und welches DietPi-Image geladen wird.
**Empfohlen** ist der Raspberry Pi 3 / 4 / Zero 2 W – wie bei WPSD. **Debian-Version**: Trixie (Debian 13, Standard)
oder Bookworm; gibt es ein Board nur mit einer der beiden, nimmt die App automatisch die vorhandene.

<p align="center"><img src="../images/imagebuilder/01b-board-orangepi.png" alt="Orange Pi" width="70%"></p>

Unten unter **Image-Quelle** kannst du statt des Downloads eine schon geladene DietPi-Datei (`.img.xz` oder `.img`) wählen.

### 2. Modem wählen

<p align="center"><img src="../images/imagebuilder/02-modem.png" alt="Schritt 2: Modem" width="90%"></p>

Gruppiert nach Anschluss (GPIO-Stecker oder USB) und Betrieb (Simplex, Duplex). Daraus setzt die App die Voreinstellung von
N8-Hotspot (Port, Duplex, Zeitschlitz 1). Das gelbe Abzeichen **⚡ N8-DMR-Modem** heißt: Für dieses Board gibt es eine Variante
der eigenen Firmware, die du nach dem Start unter Admin → Betrieb → Modem-Firmware schreiben kannst ([Modem-Firmware](firmware.md)).

<p align="center"><img src="../images/imagebuilder/02b-modem-hinweis.png" alt="Hinweis bei anderen Boards" width="70%"></p>

Bei Boards, die kein Raspberry Pi sind, warnt die App bei GPIO-Modems: Dort muss die UART erst freigeschaltet werden
(`dietpi-config` oder Overlay in `dietpiEnv.txt`), danach wählst du im Browser unter **Einstellungen → Modem → 🔍 Suchen**
den richtigen Port. Mit einem USB-Modem geht es ohne Bastelei.

### 3. Netzwerk & Zugang

<p align="center"><img src="../images/imagebuilder/03-netzwerk.png" alt="Schritt 3: Netzwerk" width="90%"></p>

- **Rechnername** – der Hotspot ist danach unter `http://<name>.local` erreichbar (Vorgabe `n8-hotspot`).
- **WLAN** – Name, Passwort (8–63 Zeichen) und Land. Leer lassen, wenn der Hotspot am Netzwerkkabel hängt.
- **SSH-Passwort** für `root` und `dietpi` (leer = `dietpi`). Das Login der Weboberfläche ist davon getrennt: `n8schicht` / `n8schicht`.
- **Zeitzone** und **Sprache/Tastatur**.

### 4. Hotspot-Daten (optional – normalerweise aus)

<p align="center"><img src="../images/imagebuilder/04-hotspot.png" alt="Schritt 4: Hotspot" width="90%"></p>

Ab 3.5.1 ist der Schalter **aus**: Rufzeichen, DMR-ID, Modem, Frequenz und Server-Passwort fragt nach dem ersten Start der
**Einrichtungs-Assistent im Browser** ab (siehe unten). Wer mag, schaltet ihn ein und trägt die Daten schon hier ein – dann
funkt der Hotspot nach dem ersten Start sofort. Das gewählte Modem (Schritt 2) kommt in jedem Fall ins Image. Das DMR-Passwort steht nur im Image, wird beim ersten
Start übernommen und danach von der Karte gelöscht – die App selbst speichert keine Passwörter.

**Ab 3.6.0:** Mit den Hotspot-Daten lässt sich die **Betriebsart** wählen – *Amateurfunk* (Frequenz frei, so weit die Hardware
reicht) oder *PMR446* mit einem der 16 **DMR446-Kanäle** (Simplex, nur Hotspot-Boards, gemeldet 0 W). Darunter kann ein
**CPS-Profil** (`.n8cps`, gesichert in der Weboberfläche unter *Admin → 📟 CPS & Funkbetrieb*) ins Image: der neue Hotspot startet
dann mit denselben Grundeinstellungen und Frequenzplänen. Board und Modem aus dem Assistenten und die Hotspot-Daten gehen vor.
Mehr: [CPS & Funkbetrieb](cps-funkbetrieb.md).

<p align="center"><img src="../images/imagebuilder/04b-hotspot-pmr446-cps.png" alt="Betriebsart PMR446 und CPS-Profil" width="85%"></p>

### 5. Image bauen

<p align="center"><img src="../images/imagebuilder/05-bauen.png" alt="Schritt 5: Übersicht" width="90%"></p>

Übersicht prüfen, Zielordner wählen, **Image bauen**. Die App lädt das DietPi-Image (bereits geladene Images werden nach
Prüfsummenvergleich wiederverwendet), entpackt es und schreibt die Einstellungen hinein:

<p align="center"><img src="../images/imagebuilder/06-bauen-laeuft.png" alt="Bauen läuft" width="49%"> <img src="../images/imagebuilder/07-fertig.png" alt="Fertig" width="49%"></p>

Fertig ist die Datei `N8-Hotspot-<Board>-<Datum>.img`. **Weiter: auf SD-Karte schreiben** führt direkt zu Schritt 6.

### 6. SD-Karte schreiben (ab 3.3.0)

<p align="center"><img src="../images/imagebuilder/08-sd-karte.png" alt="Schritt 6: SD-Karte wählen" width="90%"></p>

Die App schreibt das Image selbst auf die microSD-Karte (oder einen USB-Stick) – Raspberry Pi Imager oder balenaEtcher braucht
es nicht mehr:

1. Karte einstecken. Die App zeigt **nur Wechseldatenträger** (USB, SD/MMC) – nie die Festplatte des Rechners, nie ein
   eingehängtes System (`/`, `/boot`, Windows-Systemlaufwerk). Steckt die Karte erst später, **Aktualisieren** drücken.
2. Laufwerk anklicken (Name, Größe, Gerät). Passt das Image nicht darauf, sagt die App es gleich.
3. **Auf SD-Karte schreiben** → Sicherheitsabfrage mit Laufwerk und Größe → das System fragt **einmal nach dem Admin-Passwort**
   (Linux: Polkit/`pkexec`, macOS: Passwortfenster, Windows: Benutzerkontensteuerung).
4. Die App hängt die Karte aus, schreibt in 64-MiB-Blöcken und **prüft danach** jeden Block durch Zurücklesen (abschaltbar,
   aber empfohlen – findet defekte und gefälschte Karten). **Abbrechen** stoppt nach dem aktuellen Block.

<p align="center"><img src="../images/imagebuilder/09-sd-schreiben.png" alt="Schreiben läuft" width="49%"> <img src="../images/imagebuilder/10-sd-fertig.png" alt="Geschrieben und geprüft" width="49%"></p>

Mit **Andere Datei** lässt sich auch ein schon früher gebautes `.img` schreiben.

| System | Laufwerke finden | Schreiben |
|---|---|---|
| 🐧 Linux | `lsblk` (nur `RM`/`HOTPLUG`/USB/MMC) | `pkexec` → `umount`, `dd … conv=fsync` blockweise, Prüfung mit `iflag=direct` |
| 🍎 macOS | `diskutil list external physical` | Passwortfenster (`osascript`) → `diskutil unmountDisk`, `dd` auf `/dev/rdiskN`, danach Auswerfen |
| 🪟 Windows | `Get-Disk` (BusType USB/SD/MMC, nie Boot/System) | UAC → `Clear-Disk`, roh auf `\\.\PhysicalDriveN`, Prüfung durch Zurücklesen |

Windows meldet nach dem Schreiben eventuell „Datenträger muss formatiert werden“ – das ist die Linux-Partition: **Abbrechen**
klicken, auf keinen Fall formatieren.

## Image auf anderem Weg schreiben

Wer lieber ein anderes Programm nimmt:

| | Raspberry Pi Imager | balenaEtcher | Kommandozeile |
|---|---|---|---|
| 🐧 Linux | „Betriebssystem wählen → **Eigenes Image**“, Datei wählen, Karte wählen, **keine** OS-Anpassung | Flash from file | `sudo dd if=N8-Hotspot-….img of=/dev/sdX bs=4M conv=fsync status=progress` |
| 🪟 Windows | wie links | wie links | – |
| 🍎 macOS | wie links | wie links | `sudo dd if=… of=/dev/rdiskN bs=4m` (Gerät mit `diskutil list` prüfen) |

Wichtig: Im Raspberry Pi Imager die Frage nach den **OS-Anpassungen mit „Nein“** beantworten – die Einstellungen stehen schon
im Image. Mindestens 8 GB microSD, besser 16 GB.

## Erster Start – ganz ohne SSH (ab 3.3.0)

Karte ins Board, Modem aufstecken oder anschließen, Strom an. Der erste Start richtet **alles selbst ein**, in 10–20 Minuten:

| Schritt | Was passiert |
|---|---|
| DietPi | richtet sich ein (Rechnername, WLAN, Passwort, Zeitzone) |
| 1/7 Netzwerk und Uhrzeit | wartet auf Internet und die Uhrzeit (der Pi hat keine Uhr – ohne sie scheitern HTTPS und git) |
| 2/7 Programm aktualisieren | `git pull` auf den neuesten Stand von GitHub |
| 3/7 Installation | `install.sh` – inklusive der Einstellungen aus dem Image-Builder (Rufzeichen, DMR-ID, Frequenz) |
| 4/7 Rechte und sudo | `n8-admin.sh fix-perms`, danach `check-perms` – erst wenn alles grün ist, geht es weiter |
| 5/7 Keep-Alive | Keep-Alive-Timer und Absturz-Wächter |
| 6/7 Weboberfläche | prüft, dass sie antwortet |
| 7/7 Abschluss | Hinweis auf dem Login-Bildschirm, **ein Neustart** (wartet, bis DietPi fertig ist) |

Danach geht es **im Browser** weiter: **http://n8-hotspot.local** – das Anmeldefenster zeigt den Werks-Login
**n8schicht / n8schicht** (ein Klick trägt ihn ein), dann eigenes Passwort setzen. Bis dahin gab es **keine einzige Frage** –
weder am Pi noch per SSH.

### Einrichtungs-Assistent im Browser (ab 3.5.1)

<p align="center"><img src="../images/einrichtung-assistent.png" alt="Einrichtungs-Assistent" width="60%"></p>

Nach dem eigenen Passwort öffnet sich **🚀 Hotspot einrichten**: Rufzeichen, DMR-ID, Endung und Standort, Modem-Board und
Port (**🔍 Suchen** findet das Modem), RX/TX-Frequenz, DMR-Server und Passwort. **Speichern und starten** übernimmt alles und
startet den Funkdienst – fertig. Alles Weitere (Kalibrierung, Firmware, WLAN, Aussehen …) steht unter **Admin**. Mit **Später**
lässt sich der Assistent für diese Sitzung schließen; er kommt wieder, bis Rufzeichen und DMR-ID eingetragen sind.

Wer einen Bildschirm am Pi hat, sieht auf dem Login-Bildschirm der Konsole den Stand der Einrichtung, die Adresse der
Weboberfläche und den Werks-Login; nach einem SSH-Login steht dasselbe oben.

**Geht etwas schief** (kein Netz, Stromausfall, GitHub nicht erreichbar), versucht es der Dienst `n8hotspot-firstboot` beim
**nächsten Start automatisch noch einmal** – bis zu fünfmal. Einfach Strom aus und wieder an. Der Stand steht in
`/var/lib/n8hotspot-firstboot/status.json`, das Protokoll in `/var/log/n8hotspot-firstboot.log`.

## Unterstützte Boards

82 Boards in 7 Familien, mit den Namen der DietPi-Images (`DietPi_<Name>-<Architektur>-<Debian>.img.xz`).
„WPSD“ = auch von WPSD offiziell unterstützt. „40-Pin“ = Pi-kompatibler Stecker, Modem-Hats passen mechanisch;
„USB-Modem“ = besser ein USB-Modem nehmen.

| Familie | Board | DietPi-Name | Architektur | WPSD | Modem |
|---|---|---|---|---|---|
| Raspberry Pi | Raspberry Pi 3 / 4 / Zero 2 W | `RPi234` | ARMv8 (64 Bit) | ✅ | 40-Pin |
| Raspberry Pi | Raspberry Pi 5 / 500 | `RPi5` | ARMv8 (64 Bit) | ✅ | 40-Pin |
| Raspberry Pi | Raspberry Pi 2 | `RPi2` | ARMv7 | ✅ | 40-Pin |
| Raspberry Pi | Raspberry Pi 1 / Zero / Zero W | `RPi1` | ARMv6 | ✅ | 40-Pin |
| Orange Pi | Orange Pi Zero 3 | `OrangePiZero3` | ARMv8 (64 Bit) |  | USB-Modem |
| Orange Pi | Orange Pi Zero 2W | `OrangePiZero2W` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi Zero 3W | `OrangePiZero3W` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi Zero 4 | `OrangePiZero4` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 3B | `OrangePi3B` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 3 LTS | `OrangePi3LTS` | ARMv8 (64 Bit) |  | USB-Modem |
| Orange Pi | Orange Pi 3 | `OrangePi3` | ARMv8 (64 Bit) |  | USB-Modem |
| Orange Pi | Orange Pi 4A | `OrangePi4A` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 4 LTS | `OrangePi4LTS` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 4 Pro | `OrangePi4Pro` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 5 | `OrangePi5` | ARMv8 (64 Bit) |  | USB-Modem |
| Orange Pi | Orange Pi 5B | `OrangePi5B` | ARMv8 (64 Bit) |  | USB-Modem |
| Orange Pi | Orange Pi 5 Plus | `OrangePi5Plus` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 5 Pro | `OrangePi5Pro` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 5 Max | `OrangePi5Max` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 5 Ultra | `OrangePi5Ultra` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi CM5 | `OrangePiCM5` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi 6 | `OrangePi6` | ARMv8 (64 Bit) |  | 40-Pin |
| Orange Pi | Orange Pi RV | `OrangePiRV` | RISC-V |  | 40-Pin |
| Orange Pi | Orange Pi RV2 | `OrangePiRV2` | RISC-V |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi NEO | `NanoPiNEO` | ARMv7 |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi NEO Air | `NanoPiNEOAir` | ARMv7 |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi NEO2 | `NanoPiNEO2` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi NEO2 Black | `NanoPiNEO2Black` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi NEO Plus2 | `NanoPiNEOPlus2` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi NEO3 | `NanoPiNEO3` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi NEO4 | `NanoPiNEO4` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi Zero2 | `NanoPiZero2` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi M1 | `NanoPiM1` | ARMv7 |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi M1 Plus | `NanoPiM1Plus` | ARMv7 |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi K1 Plus | `NanoPiK1Plus` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi K2 | `NanoPiK2` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi M4 | `NanoPiM4` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi M4V2 | `NanoPiM4V2` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi M5 | `NanoPiM5` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi M6 | `NanoPiM6` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPC-T4 | `NanoPCT4` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPC-T6 | `NanoPCT6` | ARMv8 (64 Bit) |  | 40-Pin |
| NanoPi / FriendlyELEC | NanoPi R1 | `NanoPiR1` | ARMv7 |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R2S | `NanoPiR2S` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R3S | `NanoPiR3S` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R4S | `NanoPiR4S` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R5S | `NanoPiR5S` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R5C | `NanoPiR5C` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R6S | `NanoPiR6S` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | NanoPi R6C | `NanoPiR6C` | ARMv8 (64 Bit) |  | USB-Modem |
| NanoPi / FriendlyELEC | ZeroPi | `ZeroPi` | ARMv7 |  | USB-Modem |
| Odroid | Odroid C4 | `OdroidC4` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid HC4 | `OdroidHC4` | ARMv8 (64 Bit) |  | USB-Modem |
| Odroid | Odroid N2 / N2+ | `OdroidN2` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid C2 | `OdroidC2` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid C5 | `OdroidC5` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid M1 | `OdroidM1` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid M1S | `OdroidM1S` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid M2 | `OdroidM2` | ARMv8 (64 Bit) |  | 40-Pin |
| Odroid | Odroid XU4 | `OdroidXU4` | ARMv7 |  | USB-Modem |
| Odroid | Odroid C1 / C1+ | `OdroidC1` | ARMv7 |  | 40-Pin |
| Radxa / ROCK | Radxa ZERO 3E / 3W | `RadxaZERO3` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | Radxa Zero | `RadxaZero` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | ROCK 3A | `ROCK3A` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | ROCK 4 SE | `ROCK4SE` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | ROCK 4C+ | `ROCK4CPlus` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | ROCK Pi 4 | `ROCKPi4` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | ROCK Pi S | `ROCKPiS` | ARMv8 (64 Bit) |  | USB-Modem |
| Radxa / ROCK | ROCK 5A | `ROCK5A` | ARMv8 (64 Bit) |  | 40-Pin |
| Radxa / ROCK | ROCK 5B | `ROCK5B` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | PINE A64 | `PINEA64` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | PINE H64 | `PINEH64` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | ROCK64 | `ROCK64` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | ROCKPro64 | `ROCKPro64` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | Quartz64 Model A | `Quartz64A` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | Quartz64 Model B | `Quartz64B` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | SOQuartz | `SOQuartz` | ARMv8 (64 Bit) |  | 40-Pin |
| Pine64 | Star64 | `Star64` | RISC-V |  | 40-Pin |
| Weitere | ASUS Tinker Board | `ASUSTB` | ARMv7 |  | 40-Pin |
| Weitere | ASUS Tinker Board 2/2S | `ASUSTB2` | ARMv8 (64 Bit) |  | 40-Pin |
| Weitere | LubanCat 4 | `LubanCat4` | ARMv8 (64 Bit) |  | 40-Pin |
| Weitere | StarFive VisionFive 2 | `VisionFive2` | RISC-V |  | 40-Pin |

Die App fragt beim Start die aktuelle Liste von dietpi.com ab und zeigt an, wenn es für ein Board (gerade) kein Image gibt.

## Unterstützte Modems

Wie in der Modem-Auswahl von WPSD und Pi-Star. Alle sprechen das MMDVM-Protokoll; die Spalte „N8-DMR-Modem“ nennt die
passende Variante der eigenen Firmware aus [`firmware/bin`](../../firmware/bin).

| Modem | Hersteller | Anschluss | Betrieb | N8-DMR-Modem |
|---|---|---|---|---|
| MMDVM_HS_Hat | DB9MAT & DF2ET | GPIO | Simplex | `hs_hat` |
| MMDVM_HS_Hat (12,288 MHz) | DB9MAT & DF2ET | GPIO | Simplex | `hs_hat_12mhz` |
| ZUMspot RPi | ZUM Radio | GPIO | Simplex | `zumspot_rpi` |
| ZUMspot Dualband | ZUM Radio | GPIO | Simplex | `zumspot_dualband` |
| Nano hotSPOT | BI7JTA | GPIO | Simplex | `nano_hotspot` |
| NanoDV NPi | BG4TGO | GPIO | Simplex | `nanodv_npi` |
| D2RG MMDVM_HS | D2RG | GPIO | Simplex | `d2rg_mmdvm_hs` |
| SkyBridge | BridgeCom | GPIO | Simplex | `skybridge_rpi` |
| MMDVM_HS_MDO | BG3MDO | GPIO | Simplex | `generic_gpio` |
| Vyehs | VR2VYE | GPIO | Simplex | `generic_gpio` |
| MMDVM_HS (generisch, GPIO) | diverse | GPIO | Simplex | `generic_gpio` |
| DVMega (GPIO) | PE1PLM | GPIO | Simplex | – |
| MMDVM_HS_Dual_Hat | DB9MAT, DF2ET & DO7EN | GPIO | Duplex | `hs_dual_hat` |
| MMDVM_HS_Dual_Hat (12,288 MHz) | DB9MAT, DF2ET & DO7EN | GPIO | Duplex | `hs_dual_hat_12mhz` |
| ZUMspot Duplex | ZUM Radio | GPIO | Duplex | `zumspot_duplex` |
| MMDVM_HS Duplex (generisch, GPIO) | diverse | GPIO | Duplex | `generic_duplex_gpio` |
| MMDVM_HAT / Repeater-Hat (STM32F4) | F0DEI, ZUM, Repeater Builder | GPIO | Duplex | – |
| ZUMspot USB | ZUM Radio | USB | Simplex | `zumspot_usb` |
| ZUMspot Libre Kit | ZUM Radio | USB | Simplex | `zumspot_libre` |
| NanoDV USB | BG4TGO | USB | Simplex | `nanodv_usb` |
| LoneStar LS MMDVM USB | LoneStar | USB | Simplex | `lonestar_usb` |
| MMDVM_HS USB-Stick (generisch) | diverse | USB | Simplex | – |
| DVMega USB / BlueStack | PE1PLM | USB | Simplex | – |
| OpenGD77 als Hotspot (USB) | OpenGD77 | USB | Simplex | – |
| MMDVM_HS Duplex USB (generisch) | diverse | USB | Duplex | `generic_duplex_usb` |
| STM32-DVM / Repeater Builder (USB) | Repeater Builder | USB | Duplex | – |
| MMDVM-Repeaterboard (Arduino Due / Nucleo, USB) | diverse | USB | Duplex | – |

## So funktioniert es

1. **Image finden:** Die App liest die Liste unter `https://dietpi.com/downloads/images/` und nimmt
   `DietPi_<Board>-<Architektur>-Trixie.img.xz` (sonst Bookworm).
2. **Laden und prüfen:** Download in den Cache-Ordner der App, SHA-256 gegen die `.sha256`-Datei von dietpi.com.
3. **Entpacken:** xz in reinem Dart (kein externes Programm), etwa 15 Sekunden pro GB.
4. **Einrichten:** Die App liest die Partitionstabelle (MBR oder GPT) und sucht die FAT-Partition mit `dietpi.txt`:
   beim Raspberry Pi die Boot-Partition, bei allen anderen Boards die kleine Partition **DIETPISETUP**, die DietPi beim ersten
   Start übernimmt und dann entfernt. Dort schreibt sie direkt in das FAT12/16/32-Dateisystem:
   - `dietpi.txt` – automatische Einrichtung, Rechnername, Passwort, Zeitzone, Sprache, WLAN-Land (gleiche Schlüssel wie `build-image.sh`)
   - `dietpi-wifi.txt` – WLAN-Name und Passwort (sicher für bash gequotet)
   - Raspberry Pi mit GPIO-Modem: `config.txt` (`enable_uart=1`, `dtoverlay=disable-bt`; Pi 5: `dtparam=uart0=on`) und
     `cmdline.txt` (serielle Konsole aus), damit `/dev/ttyAMA0` frei ist
   - `Automation_Custom_Script.sh` – der Starter aus [`image/`](../../image/Automation_Custom_Script.sh), davor die
     Hotspot-Einstellungen (base64), die beim ersten Start als `n8hotspot-setup.json` eingelesen und dann gelöscht werden.
     Er legt `/usr/local/sbin/n8hotspot-firstboot` und den Dienst `n8hotspot-firstboot.service` an und übergibt an
     [`scripts/firstboot.sh`](../../scripts/firstboot.sh) aus dem Repository – Korrekturen auf GitHub wirken so auch für
     schon gebaute Images.
5. **Gegenprobe:** Alle Dateien werden noch einmal gelesen.

Getestet wird das mit echten Dateisystemen von `mkfs.fat` (FAT12 wie DIETPISETUP, FAT16, FAT32), MBR und GPT, die danach mit
`fsck.fat` und `mtools` geprüft werden (`imagebuilder/test/fat_test.dart`, läuft in GitHub Actions).

## Fehlersuche

| Meldung | Abhilfe |
|---|---|
| „dietpi.com nicht erreichbar“ | Internetverbindung, Proxy oder Firewall prüfen; alternativ das Image im Browser laden und unter **Eigene Image-Datei** wählen. |
| „Kein DietPi-Image gefunden“ | Für dieses Board gibt es derzeit kein Image in dieser Debian-Version – andere Version wählen oder Image selbst laden. |
| „Prüfsumme falsch“ | Download war unvollständig. Noch einmal bauen, die App lädt neu. |
| „Keine FAT-Partition mit dietpi.txt“ | Die gewählte Datei ist kein DietPi-Image (z. B. Raspberry Pi OS). |
| „Keine Admin-Rechte erteilt“ | Die Passwortabfrage wurde abgebrochen. Linux ohne Polkit-Agent: App einmal mit `sudo` starten. |
| „Prüfung fehlgeschlagen bei … MiB“ | Die Karte liest anderes zurück, als geschrieben wurde – defekt oder gefälscht (zu klein). Andere Karte nehmen. |
| „Laufwerk ist noch eingehängt“ | Karte im Dateimanager auswerfen (nicht herausziehen) und noch einmal schreiben. |
| Hotspot nicht unter `.local` erreichbar | Manche Router/Windows-Versionen lösen `.local` nicht auf – IP-Adresse im Router nachsehen. Erster Start dauert bis zu 20 Minuten. |
| GPIO-Modem auf anderem Board antwortet nicht | UART freischalten (`dietpi-config`), dann im Browser **Einstellungen → Modem → 🔍 Suchen**. |

Das Protokoll des ersten Starts liegt auf dem Hotspot unter `/var/log/n8hotspot-firstboot.log`, der Stand in
`/var/lib/n8hotspot-firstboot/status.json`.

## Selbst bauen

```bash
cd imagebuilder
flutter pub get
flutter test                       # braucht dosfstools und mtools für die FAT-Tests
flutter run -d linux               # oder windows / macos
flutter build linux --release --dart-define=N8_VERSION=$(cat ../VERSION)
N8IB_SHOTS=/tmp/shots ./build/linux/x64/release/bundle/n8_imagebuilder   # Screenshots aller Schritte
./tool/make_test_image.sh /tmp/t/DietPi_RPi234-ARMv8-Trixie.img.xz   # kleines Test-Image
N8IB_SELFTEST=/tmp/t/DietPi_RPi234-ARMv8-Trixie.img.xz ./build/linux/x64/release/bundle/n8_imagebuilder   # echter Bau, Ende mit 0/1
```

Ändert sich `image/Automation_Custom_Script.sh`, die Kopie in `imagebuilder/assets/` mitziehen
(`cp image/Automation_Custom_Script.sh imagebuilder/assets/`) – ein Test passt darauf auf.
Die Release-Dateien baut [`.github/workflows/imagebuilder.yml`](../../.github/workflows/imagebuilder.yml) auf Linux-, Windows- und
macOS-Rechnern von GitHub und hängt sie an das Release der Version aus `VERSION` – **bei jedem Release automatisch**, auch wenn
sich am Image-Builder nichts geändert hat. Ein älteres Release nachrüsten: Actions → **Image-Builder** → *Run workflow*, Tag
eintragen (z. B. `v2.7.0`).
