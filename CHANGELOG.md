# Änderungen

Alle Versionen von **N8-Hotspot** (DMR Die N8schicht), die neueste oben.
Die Nummern folgen [Semantic Versioning](https://semver.org/lang/de/): `MAJOR.MINOR.PATCH`.
Wie Versionen und Updates funktionieren, steht in [docs/de/updates.md](docs/de/updates.md).

## [3.6.0] – 2026-12-06

### 📟 CPS & Funkbetrieb – Amateurfunk oder PMR446, Frequenzpläne, RepeaterMap und Profile

**Was neu ist**
- **Neue Seite Admin → 📡 Betrieb → 📟 CPS & Funkbetrieb** – die Programmier- und Konfigurationsfunktion des Hotspots.
- **📶 Umschalten Amateurfunk ↔ PMR446:**
  - **🎙️ Amateurfunk** – alles frei, so weit die Hardware reicht (Frequenzen, Simplex/Duplex, volle Leistung).
  - **📻 PMR446 (Jedermannfunk)** – nur die **16 DMR446-Kanäle** (446,00625–446,19375 MHz, 12,5 kHz), **Simplex**, **höchstens
    500 mW**, nur mit Hotspot-Board (ADF7021), gemeldete Leistung 0 W. Kanal direkt auf der Seite wählbar. Die
    Amateurfunk-Frequenz, Duplex und Leistung merkt sich der Hotspot und stellt sie beim Zurückschalten wieder her.
  - Durchgesetzt an drei Stellen: Einstellungen speichern, Profil laden – und im **Funkdienst n8radio** direkt vor dem
    Frequenzbefehl ans Modem. Im Amateurfunk-Modus ist 446,0–446,2 MHz gesperrt (dafür gibt es PMR446 mit seinen Grenzen).
- **Nur, was die Hardware kann:** Die Hotspot-Boards (ADF7021) mit der Firmware N8-DMR-Modem senden nur DMR in 144–148,
  219–225, 420–475 und 842–950 MHz (ohne Satelliten-Bereiche), höchstens etwa 20 mW. Deshalb gibt es **kein Freenet**
  (149 MHz liegt außerhalb) und **kein Analog-FM** (die Firmware kann nur DMR) – beide stehen ausgegraut mit Begründung da.
  Die geschätzte Sendeleistung des Boards steht neben der Grenze.
- **🗺️ Band- und Frequenzpläne:** mitgeliefert PMR446, AFU 70 cm und AFU 2 m (Hotspot-/DV-Simplex-Frequenzen nach
  DARC-Bandplan) plus Bandplan-Übersicht. **Eigene Pläne importieren** als CSV (`Name;RX MHz;TX MHz;CC;TS`) oder
  **CHIRP-Export**. Ein Klick auf **Wählen** übernimmt Frequenz und Farbcode; was Betriebsart oder Hardware nicht erlauben,
  ist ausgegraut.
- **📡 RepeaterMap-Import:** online von repeatermap.de oder als JSON-Datei. Relais in der Nähe mit Entfernung (Position oder
  Locator), Filter **nur DMR**, und eine **Warnung**, wenn ein Relais im Umkreis von 100 km deine Hotspot-Frequenz nutzt.
- **💾 CPS-Profile:** alle Einstellungen und eigenen Pläne als **`.n8cps`-Datei** sichern (Passwörter nur auf Wunsch) und
  wieder laden – mit **Vorschau** aller Änderungen; passt das Profil nicht zur Hardware, ändert sich nichts. Grundeinstellungen
  als **Profile auf dem Hotspot** ablegen (bis zu 30) und mit einem Klick umschalten.
- **💿 Image-Builder:** Betriebsart **Amateurfunk/PMR446 mit Kanal** und ein **CPS-Profil voreinstellen** – das Profil kommt ins
  Image und wird beim ersten Start übernommen.

<p align="center"><img src="docs/images/admin-cps-pmr446.png" alt="CPS & Funkbetrieb" width="85%"></p>

**Technik**
- Neu: `n8hotspot/bandplan.py` (Regeln, Pläne, Parser, Konfliktsuche), `n8hotspot/cps.py` (Profile, Pläne, RepeaterMap;
  Tabellen `cps_profiles`, `cps_plans`, `cps_repeaters`), `static/cps.js`, API `/api/admin/cps/…`, Audit `cps_changed`/`cps_export`.
- `settings.py`: Felder `band.mode`, `band.afu_*`; Änderungen an Frequenz, Duplex, Board, Leistung, TS1 oder Betriebsart laufen
  durch `bandplan.check()`. `n8radio.json` bekommt `band.mode`; `radio/modem.py` `band_guard()` prüft vor `SET_FREQ`.
- `python -m n8hotspot apply-setup` übernimmt `cps` aus `n8hotspot-setup.json` (Image-Builder `setupJson()`).
- Anzeige: Frequenzen mit 6,25/12,5-kHz-Raster jetzt mit fünf Nachkommastellen (446,03125 statt 446,0313).
- Tests: `tests/test_cps.py` (12), `imagebuilder/test/config_test.dart` (5).
- Doku: [CPS & Funkbetrieb](docs/de/cps-funkbetrieb.md), Adminbereich, Image-Builder, Anleitung Schritt 13 (9 Sprachen).

## [3.5.2] – 2026-12-06

### 🧰 N8 Guard 1.2.1 – wieder gleich in allen N8-Systemen

**Was neu ist**
- `n8hotspot/n8_guard.py` ist jetzt **1.2.1**, dieselbe Datei wie im Portal (adn-frn-server 2.79.0), in n8-gateway, N8 Crosslink
  und HBlink4-FreeRadioID.
- **1.2:** Neuer Parameter `big=((Pfad, Bytes), …)` – die allgemeine Grenze (`max_body`) bleibt klein, nur die genannten Pfade
  (z. B. Mail mit Anhängen oder das Hochladen einer Sicherung) dürfen mehr. Gilt beim `Content-Length` und beim Mitzählen
  ohne `Content-Length` (`Transfer-Encoding: chunked`).
- **1.2.1:** Diese Pfade gelten **ohne Rücksicht auf Groß-/Kleinschreibung** – Handys schreiben `/Microsoft-Server-ActiveSync`,
  Outlook `/EWS/Exchange.asmx`.
- Für den Hotspot ändert sich nichts: er nutzt `big` nicht, die Grenze bleibt bei **4 MB** (JSON 2 MB, Portal-Feed 256 KB).

**Technik**
- Tests: `test_big_body_only_for_named_paths`, `test_big_body_prefix_ignores_case` (`tests/test_n8_guard.py`).
- Doku: [Sicherheit → N8 Guard](docs/de/sicherheit.md#schutz-vor-flooding-und-brute-force-n8-guard).

## [3.5.1] – 2026-12-06

### 🚀 Vom ersten Einschalten bis zur Weboberfläche ohne eine einzige Frage – eingestellt wird im Browser

**Was neu ist**
- **Einrichtungs-Assistent im Browser:** Auf einem frischen Hotspot öffnet sich nach dem eigenen Passwort **🚀 Hotspot
  einrichten** – Rufzeichen, DMR-ID, Endung, Standort, Modem-Board und Port (**🔍 Suchen** findet das Modem), RX/TX-Frequenz,
  DMR-Server und Passwort. **Speichern und starten** übernimmt alles und startet den Funkdienst. Er erscheint, bis Rufzeichen
  und DMR-ID eingetragen sind; **Später** schließt ihn für die Sitzung. In allen 9 Sprachen.
- **Image-Builder:** Die Hotspot-Daten im Image sind jetzt **optional und standardmäßig aus** – eingestellt wird im Browser.
  Das gewählte Modem (Board und Port) kommt trotzdem ins Image, damit der Assistent es schon vorausgefüllt zeigt.
- **Keine Rückfragen bei der Installation:** apt übernimmt bei geänderten Konfigurationsdateien still die vorhandene Fassung
  (`--force-confdef`/`--force-confold`), auch der Starter des ersten Starts läuft mit `DEBIAN_FRONTEND=noninteractive`.

**Der Ablauf jetzt**
1. Image-Builder: Board, Modem, WLAN → Image bauen → auf SD-Karte schreiben.
2. Karte in den Pi, Strom an. DietPi und N8-Hotspot richten sich ohne jede Eingabe ein, ein Neustart (10–20 Minuten).
3. Browser: **http://n8-hotspot.local** → Login **n8schicht / n8schicht** → eigenes Passwort → Einrichtungs-Assistent → fertig.

<p align="center"><img src="docs/images/einrichtung-assistent.png" alt="Einrichtungs-Assistent" width="55%"></p>

**Technik**
- `/api/info` meldet dem Admin `setup_needed`, solange Rufzeichen `N0CALL` oder DMR-ID `1234567` (Werte ab Werk) gelten;
  `static/app.js` `openSetup()` nutzt die vorhandenen Endpunkte `/api/admin/settings`, `/api/admin/serial/scan` und `/api/admin/apply`.
- `setupJson()` im Image-Builder schreibt das Modem immer, Station/Frequenz/Passwort nur bei eingeschaltetem Schalter.
- Tests: `tests/test_firstboot.py` (Assistent bis zur Station), `imagebuilder/test/fat_test.dart` (Modem ohne Stationsdaten).
## [3.5.0] – 2026-12-06

### 🛡️ Strenge Content-Security-Policy – kein Inline-Code mehr

**Was neu ist**
- Die Weboberfläche läuft jetzt mit `script-src 'self'` – **ohne `'unsafe-inline'`**. Der Browser führt nur noch Skripte aus, die als
  Datei vom Hotspot kommen. Sollte jemals HTML in die Seite gelangen (etwa über einen Talker Alias oder einen Stationsnamen), läuft
  darin enthaltener Code nicht mehr – das ist eine zweite Schutzschicht neben dem Escapen.
- Alle **62 Inline-Handler** (`onclick`, `onchange`, `onsubmit`, `onkeydown`, `onerror`) in `app.js`, `n8-admin.js`, `dash.js`,
  `wifi.js` und `index.html` sind ersetzt durch `data-click` / `data-change` / `data-submit` mit Werten als JSON in `data-args`;
  ein Verteiler in `static/app.js` ruft die Funktion auf. Das Inline-Skript am Ende von `index.html` steht jetzt in `static/boot.js`.
- `n8_security.py` bleibt die gemeinsame Datei aller N8-Systeme; der Hotspot verschärft die Regel in `app.py`.

**🐞 Nebenbei behoben**
- „Port übernehmen“ in der Modem-Suche und „Benutzer bearbeiten“ hatten ihre Daten als JSON in einem einfach angeführten Attribut –
  ein Apostroph in einer Modem-Beschreibung oder einem Namen hätte den Knopf zerbrochen. Jetzt sauber maskiert.
- Stationszeilen im Dashboard: Enter auf einer fokussierten Zeile öffnet die Station weiter wie zuvor, jetzt über den gemeinsamen Verteiler.

**🧪 Tests & Doku**
- Neu `tests/test_csp_strict.py`: keine Inline-Handler und kein Inline-Skript in den App-Dateien, jede genannte Funktion existiert,
  der Header lautet `script-src 'self'`. Im Browser geprüft: Live, Statistik, Talkgroups, Impressum, Datenschutz und alle Admin-Seiten
  ohne eine einzige CSP-Meldung.
- Doku: [Sicherheit](docs/de/sicherheit.md).

## [3.4.0] – 2026-12-05

### 📶 WLAN im Browser einrichten – der WLAN-Manager aus dem N8 Gateway

**Was neu ist**
- **Neuer Bereich Admin → 🌐 Netz, Ports & Domains → 📶 WLAN.** Der WLAN-Manager des N8 Gateway ist jetzt auch im Hotspot –
  angepasst an Aufbau und Design des Hotspots und in allen 9 Sprachen. Nach dem automatischen ersten Start geht damit auch das
  WLAN komplett im Browser: kein SSH, kein `dietpi-config`.
- **🔍 Netze suchen:** alle Netze in Reichweite mit Signalbalken, dBm, Kanal, 2,4/5 GHz und Verschlüsselung (WPA2, WPA2/WPA3,
  WPA3, offen), je Netzname der stärkste Zugangspunkt. **📶 Verbinden** → Passwort → fertig. Auch **versteckte Netze**.
- **⭐ WLAN-Profile:** Der Hotspot verbindet sich von selbst mit dem obersten Profil, das in Reichweite ist – z. B. erst das
  Heimnetz, unterwegs das Handy. Reihenfolge mit ▲ ▼, **Bearbeiten**, **Umschalten**, **Löschen**, *Automatisch* an/aus und
  **Profil anlegen**, ohne gleich umzuschalten.
- **🌐 Feste IP-Adresse** (mit Präfix, Gateway, DNS) oder DHCP, dazu der **Ländercode** für die erlaubten Kanäle.
- **↩️ Schutz gegen Aussperren:** Jede Änderung wird geprüft. Kommt nach bis zu 60 Sekunden keine Verbindung (falsches Passwort,
  Netz weg, IP passt nicht), stellt der Hotspot die alte Einstellung **von selbst** wieder her und verbindet wie vorher. Das
  einzige Netz lässt sich ohne LAN-Kabel nicht löschen. Wer gerade über das WLAN angemeldet ist, wird vorher gewarnt.

<p align="center"><img src="docs/images/admin-wifi.png" alt="WLAN-Verwaltung" width="85%"></p>

**So geht es** ([Anleitung, Schritt 12](docs/anleitung/de/README.md#12-wlan-einrichten) · [Adminbereich](docs/de/adminbereich.md#-wlan-seit-340))
1. Admin → 🌐 Netz, Ports & Domains → **📶 WLAN** → **🔍 Netze suchen**.
2. Beim eigenen Netz **📶 Verbinden**, Passwort eintragen, bestätigen.
3. Warten, bis oben *verbunden* steht – klappt es nicht, ist nach etwa 1½ Minuten wieder alles wie vorher.

**Für bestehende Hotspots:** einfach aktualisieren (*Update jetzt*). Das Update richtet die neue sudo-Freigabe ein und installiert
`iw` und `wpasupplicant` nach, wenn das Board WLAN hat.

**Technik**
- Neu `n8hotspot/wifi.py` (aus dem N8 Gateway, nur Standardbibliothek): Parser für `wpa_cli`, `iw` und `nmcli`, Bearbeitung von
  `wpa_supplicant.conf` und dem WLAN-Block in `/etc/network/interfaces` (andere Blöcke bleiben Zeichen für Zeichen gleich),
  NetworkManager-Verbindungsdateien `n8hs-*.nmconnection`, PSK-Hash statt Klartext-Passwort, Änderung mit Rückfall als eigener
  systemd-Dienst `n8hotspot-wifi-apply`, Sicherung und Protokoll in `/var/lib/n8hotspot/wifi/` (0700).
- Neu `scripts/n8hs-wifi.sh` als einziger root-Helfer; sudo-Freigabe je Befehl ohne Platzhalter (`n8_sudo_extra` in
  `scripts/n8-admin.conf`), Eingaben als JSON über stdin – Passwörter nie in einer Befehlszeile.
- API `GET /api/admin/wifi`, `POST /api/admin/wifi/{scan,connect,save,forget,priority,ip,country}` (nur Admins, geprüfte Eingaben,
  Einträge im 📜 Protokoll), Oberfläche in `static/wifi.js`, Demo-Modus mit ausgedachten Netzen (`n8hotspot/wifi_demo.py`).
- Nicht übernommen: die Treiberpflege für den XR819-Chip (Orange Pi Zero) – die bleibt beim Gateway.
- Neue Tests: `tests/test_wifi.py` (17 Tests: Parser, Prüfungen, Verbinden mit Erfolg und Rückfall, feste IP, Profile, sudo-Regeln,
  API, Demo).

## [3.3.0] – 2026-12-04

### 🚀 Erster Start ganz ohne SSH – und die SD-Karte schreibt der Image-Builder selbst

**Was neu ist**
- **Ein frisches Image richtet sich komplett selbst ein.** Alles, was bisher noch per SSH nötig war (`git pull`, `install.sh`,
  `n8-admin.sh fix-perms`, Keep-Alive-Timer, sudo-Freigaben, Neustart), erledigt jetzt der erste Start – in sieben Schritten:
  Netzwerk und Uhrzeit abwarten → neuesten Stand von GitHub holen → installieren (mit den Einstellungen aus dem Image-Builder) →
  Rechte und sudo einrichten **und prüfen** → Keep-Alive und Absturz-Wächter → Weboberfläche testen → ein Neustart.
  Danach geht es **im Browser** weiter.
- **Klappt etwas nicht** (kein Netz, GitHub nicht erreichbar, Strom weg), macht der neue Dienst `n8hotspot-firstboot` beim
  **nächsten Start automatisch weiter** – bis zu fünf Versuche. Einfach Strom aus und wieder an.
- **Login-Hinweis überall:** Das Anmeldefenster der Weboberfläche zeigt auf einem frischen Hotspot
  **User: n8schicht · Passwort: n8schicht** (ein Klick trägt ihn ein) – bis ein eigenes Passwort gesetzt ist. Auch der
  Login-Bildschirm am Pi (HDMI) und der SSH-Login zeigen Adresse der Weboberfläche, Werks-Login und den Stand der Einrichtung.
- 💿 **N8 Image-Builder: neuer Schritt 6 „SD-Karte schreiben“** – für Linux, Windows und macOS. Karte einstecken, auswählen,
  schreiben; danach liest die App jeden Block zurück und vergleicht (findet defekte und gefälschte Karten). Angeboten werden
  nur Wechseldatenträger (USB, SD/MMC), nie die Festplatte des Rechners. Raspberry Pi Imager oder balenaEtcher braucht es nicht mehr.

<p align="center"><img src="docs/images/imagebuilder/08-sd-karte.png" alt="SD-Karte schreiben" width="70%"></p>

**So geht es jetzt** ([Anleitung](docs/de/imagebuilder.md))
1. Image-Builder: Board, Modem, WLAN, Hotspot → **Image bauen** → **Auf SD-Karte schreiben**.
2. Karte in den Pi, Strom an, 10–20 Minuten warten.
3. Im Browser **http://n8-hotspot.local**, Login **n8schicht / n8schicht**, eigenes Passwort setzen – fertig.

**Schon gebaute Images** profitieren mit: Der Starter holt `scripts/firstboot.sh` beim ersten Start frisch von GitHub. Ein Image,
das mit 3.2.x schon gestartet wurde, wird nicht nachträglich umgestellt – dort hilft wie bisher
`cd /opt/n8hotspot && sudo git pull && sudo ./scripts/install.sh && sudo reboot`.

**Technik**
- `image/Automation_Custom_Script.sh` legt `/usr/local/sbin/n8hotspot-firstboot` und `n8hotspot-firstboot.service`
  (`ConditionPathExists=!/var/lib/n8hotspot-firstboot/done`) an; neu `scripts/firstboot.sh` (bewusst ohne `set -e`, jeder Schritt
  prüft selbst, Stand in `/var/lib/n8hotspot-firstboot/status.json`, `flock` gegen Doppelstart, Neustart über `systemd-run`, wartet
  auf DietPis `.install_stage` 2) und `scripts/login-hint.sh` (`/etc/issue.d/n8hotspot.issue`, `/etc/profile.d/n8hotspot.sh`).
- `install.sh`: apt wartet bis zu 10 Minuten auf die Paketsperre (DietPi installiert beim ersten Start parallel).
- `/api/info` meldet `factory_login`, solange der Werks-Login gilt; Hinweis im Anmeldefenster in allen 9 Sprachen.
- Image-Builder `lib/core/flasher.dart`: Laufwerke über `lsblk`, `diskutil`, `Get-Disk`; geschrieben wird von einem kleinen
  Skript mit Admin-Rechten (`pkexec`, `osascript … with administrator privileges`, UAC), Fortschritt über eine Statusdatei,
  Abbrechen nach dem aktuellen 64-MiB-Block.
- Neue Tests: `tests/test_firstboot.py`, `imagebuilder/test/flasher_test.dart` (Schreiben und Prüfen echt gegen eine Datei,
  Fehlererkennung). Die komplette Ersteinrichtung lief im Test-Container mit systemd-Ersatz von Anfang bis Ende durch.

## [3.2.2] – 2026-12-04

### 🩹 Frische Images: Keep-Alive und sudo-Freigaben werden jetzt eingerichtet

**Was behoben ist**
- Nach der Erstinstallation meldete Schritt 5/6 *„Keep-Alive (n8hotspot-keepalive.timer) fehlt“* und *„Freigaben
  /etc/sudoers.d/n8hotspot-n8admin fehlen“* – „Nicht alles ließ sich einrichten“. Ursache: Das Admin-Kit wollte beim
  Einrichten des Absturz-Wächters die Datei `crashwatch.json` dem Dienst übergeben, bevor es sie gab; unter `set -e` endete
  `fix-perms` dort still. Ohne die sudo-Freigaben gehen im Browser u. a. *Dienste neu starten*, *Update jetzt* und *Neustart*
  nicht. Bestehende Hotspots waren nicht betroffen.
- Weitere Stellen im Admin-Kit, die auf die gleiche Weise still hätten abbrechen können, abgesichert.

**Schon installierten Hotspot reparieren** (per SSH):
```bash
cd /opt/n8hotspot && sudo git pull && sudo ./scripts/n8-admin.sh fix-perms
```

**Hinweis zu DietPi:** Die Meldung *„Call to Reboot failed: Unit dbus-org.freedesktop.login1.service failed to load
properly … File exists“* bei `reboot` kommt von DietPi selbst (ohne systemd-logind) und ist harmlos – der Pi startet trotzdem neu.

## [3.2.1] – 2026-12-04

### 🩹 Frische Images: Installation bricht nicht mehr still bei „5/6 Dienste“ ab

**Was behoben ist**
- Auf einem **neuen System** (frisches Image aus dem Image-Builder, Erstinstallation mit `install.sh`) hörte die Installation
  bei **5/6 Dienste** einfach auf – ohne Fehlermeldung, die Weboberfläche kam nie hoch. Ursache: Das Skript las den alten
  Web-Port aus der Dienst-Unit, die es bei einer Neuinstallation noch nicht gibt; unter `set -o pipefail` beendete dieser
  harmlose Fehlschlag das ganze Skript. Updates bestehender Hotspots waren nicht betroffen.
- Derselbe Fehler steckte im **N8 Admin-Kit** (`n8-admin.sh`, `update.sh`, `cleanup-legacy.sh`): ohne installierte Unit brachen
  auch diese still ab.
- `install.sh` meldet jetzt **jeden Abbruch** mit Zeile, Befehl und Protokoll – nie wieder stilles Aufhören.
- Lief der erste Start des Images schief, übernimmt ein erneuter Aufruf von `install.sh` auch die **Einstellungen aus dem
  Image-Builder** (Rufzeichen, DMR-ID, Admin), die noch auf der Boot-Partition liegen.
- Neuer Abschnitt **[Installation hängt oder bricht ab](docs/de/fehlersuche.md#installation-hängt-oder-bricht-ab)** mit
  Befehlen zum Selbsttesten.

**Schon gebautes Image retten** (per SSH auf dem Pi):
```bash
cd /opt/n8hotspot && sudo git pull && sudo ./scripts/install.sh && sudo reboot
```
Oder einfach ein neues Image bauen: der erste Start holt N8-Hotspot frisch von GitHub, also schon mit diesem Fix.

**Technik**
- `VAR="$(sed … datei | head -1)"` → `… | head -1 || true` an allen Stellen; ERR-Trap in `install.sh`; `install -D` für die udev-Regel.
- Neuer Test `tests/test_install_scripts.py`: findet solche Pipes, prüft den Trap und den Schritt 5/6 ohne Unit.

## [3.2.0] – 2026-12-03

### 🍓 N8 Image-Builder für ARM64: Raspberry Pi 4/5, Snapdragon- und andere ARM-Notebooks

**Was neu ist**
- Den **N8 Image-Builder** gibt es für Linux und Windows jetzt auch für **ARM64** – man kann das Hotspot-Image also direkt auf
  einem Raspberry Pi 4/5 (64-Bit-System) oder einem ARM-Notebook bauen:

  | Datei | Für |
  |---|---|
  | `n8-hotspot-imagebuilder_3.2.0-1_arm64.deb` | Raspberry Pi OS (64 Bit), Debian, Ubuntu auf ARM64 |
  | `n8-hotspot-imagebuilder-3.2.0-1.aarch64.rpm` | Fedora, openSUSE auf ARM64 |
  | `n8-hotspot-imagebuilder-3.2.0-1-aarch64.pkg.tar.zst` | Arch Linux ARM, Manjaro ARM |
  | `N8-Image-Builder-Linux-arm64.tar.gz` | alle anderen ARM64-Distributionen |
  | `N8-Image-Builder-Windows-arm64.zip` | Windows 11 auf ARM |

- Die **N8-Paketquelle** führt die ARM64-Pakete mit – apt, dnf und pacman nehmen die passende Architektur selbst.
  Anleitung: **[N8-Software → N8-Hotspot](https://www.auf-der-nachtschicht.de/software/hotspot)**.
- Auch auf ARM64 läuft im Workflow der **echte Selbsttest** (Image bauen mit einem Test-Image), bevor die Pakete ans Release gehen.
- 32-Bit-Systeme (armhf) gibt es nicht – Flutter baut Desktop-Programme nur für 64 Bit.

**Technik**
- Workflow-Matrix um `ubuntu-22.04-arm` und `windows-11-arm` erweitert; Flutter kommt dort aus dem Git-Repository.
- `linux/packaging/build-packages.sh` nimmt die Architektur als 4. Wert (`amd64`/`arm64`), `nfpm.yaml` hat `arch: ${N8_ARCH}`.
- Prüfung im Workflow: Architektur des DEB-Pakets passt zur Matrix.

## [3.1.0] – 2026-12-03

### 📦 Image-Builder als DEB, RPM und Arch-Paket · Paketquelle · hochauflösende Icons für GNOME und KDE

**Was neu ist**
- Den **N8 Image-Builder** gibt es für Linux jetzt zusätzlich als Paket **`n8-hotspot-imagebuilder`**:

  | Paket | Für |
  |---|---|
  | `n8-hotspot-imagebuilder_3.1.0-1_amd64.deb` | Debian 12+, Ubuntu 22.04+, Linux Mint 21+ |
  | `n8-hotspot-imagebuilder-3.1.0-1.x86_64.rpm` | Fedora, openSUSE |
  | `n8-hotspot-imagebuilder-3.1.0-1-x86_64.pkg.tar.zst` | Arch, CachyOS, Manjaro |
  | `N8-Image-Builder-Linux-x64.tar.gz` | alle anderen, wie bisher |

- Die Pakete liegen auch in der **signierten Paketquelle der N8schicht** (`https://dhartmann1979.github.io/adn-frn-server`, apt, dnf/zypper, pacman) –
  zusammen mit dem N8-Client und dem Gateway-Image-Builder. Anleitung je Distribution mit Bildern:
  **[N8-Software → N8-Hotspot](https://www.auf-der-nachtschicht.de/software/hotspot)**.
- Nach der Installation: Startmenü → **N8 Image-Builder** oder `n8-hotspot-imagebuilder` im Terminal.

**🖼️ Hochauflösende Icons für GNOME und KDE**
- Neues Icon-Set im hicolor-Schema: PNG in **16, 22, 24, 32, 48, 64, 96, 128, 256 und 512 px**, jeweils auch in doppelter Auflösung
  (`@2`) für HiDPI-Bildschirme.
- Die App meldet sich mit der Kennung `de.die_n8schicht.n8_imagebuilder` (Startmenü-Datei, `StartupWMClass`, Fenster-Icon) –
  **Dock, Taskleiste, Alt+Tab und die KDE-Fensterleiste zeigen damit beim Ausführen das N8-Logo**, unter X11 und Wayland.
  Liegt das Icon-Thema nicht im System (tar.gz ohne `install.sh`), setzt die App das Fenster-Icon direkt aus ihren eigenen Dateien.
- `install.sh` aus dem tar.gz legt das Icon-Set für den eigenen Benutzer an, verlinkt `~/.local/bin/n8-hotspot-imagebuilder`,
  frischt Menü- und Icon-Caches auf (KDE: `kbuildsycoca`) und räumt den alten Eintrag `n8-imagebuilder.desktop` weg.
  `./install.sh --remove` entfernt alles wieder.

**Technik**
- Pakete mit nFPM 2.43 (`imagebuilder/linux/packaging/nfpm.yaml`, `build-packages.sh`), Icon-Set mit `imagebuilder/tool/linux_icons.py`.
- Der Linux-Build läuft auf **Ubuntu 22.04** (glibc 2.35), damit der Image-Builder auch auf Debian 12 und Mint 21 startet.
- `N8-Image-Builder-SHA256SUMS.txt` enthält auch die Pakete.

## [3.0.0] – 2026-12-02

### 📻 Live-Dashboard nach Vorbild des N8 Client · 🔒 HTTPS für die Weboberfläche · 🛡️ Prüfung auf Fehler, Sicherheitslücken und Optimierung

**📻 Das neue Live-Dashboard**
- Die Live-Ansicht ist neu aufgebaut – wie die Funk-Ansicht im **N8 Client**: drei Spalten **👥 Stationen · 📻 Funkgerät · 💬 Ereignisse**.
- **👥 Stationen:** alle Stationen von heute, wer spricht ganz oben (lila, „spricht“). Filter Alle · 📻 Funk · 🌐 Netz und die gehörten
  **Talkgroups als Chips** mit Anzahl – ein Klick zeigt nur diese TG. Avatar, Rufzeichen mit FRID, Name, TG, Ort, Uhrzeit, Anzahl heute.
- **💬 Ereignisse wie im Chat:** jeder Durchgang als Nachricht (Funk/Netz, Zeitschlitz, TG, Dauer, BER bzw. Paketverlust, RSSI), das laufende
  Gespräch oben mit „● spricht“, dazu Systemmeldungen (DMR-Server verbunden/getrennt, Modem, Live-Daten, neue Version). Filter Alle · Funk · Netz · System.
- **🎨 Sieben Designs des Funkgeräts:** N8 Nacht, Bernstein-LCD, Grün-LCD, OLED Schwarz, Feldfunk Oliv, Arktis Weiß, Röhre & Holz – mit Vorschau im Menü.
- **📈 Vier Anzeigen im Display:** BER live, **S-Meter** (Zeigerinstrument S1 … S9+40 mit Spitzenwert), **Wasserfall** beider Zeitschlitze
  (zwei Minuten, RX magenta, TX rot) und **RSSI-Oszilloskop**. Alles aus echten Modem-Werten – kein erfundenes Audio-Spektrum.
- **🧩 Drei Anordnungen:** Standard, Cockpit (nur das Funkgerät, breit) und Leitstelle (breite Listen).
- **📱 Tablet und Handy:** auf dem Tablet Stationen und Funkgerät nebeneinander, Ereignisse darunter; auf dem Handy Reiter
  📻 Funkgerät · 👥 Stationen · 💬 Ereignisse mit Zähler für ungelesene Ereignisse.
- Jeder Besucher wählt Design, Anzeige und Anordnung selbst (bleibt im Browser). Die **Vorgabe für alle** stellt der Admin unter
  🎨 Darstellung → Aussehen → **📻 Live-Dashboard** ein (`ui.dash`, `POST /api/admin/ui/dash`).
- Neu: `static/dash.js`, `static/dash.css`; Texte in allen neun Sprachen.

**🔒 HTTPS – Kommunikation verschlüsselt**
- Die Weboberfläche ist jetzt auch über **`https://`** erreichbar, die Live-Daten über **`wss://`**. Standard: Port **443**, wenn die
  Weboberfläche auf Port 80 läuft (normale Installation); `N8HS_TLS_PORT` ändert ihn, `0` schaltet HTTPS ab.
- **Eigenes Zertifikat beim ersten Start** (EC P-256, SHA-256, 10 Jahre, für Hostname, *Hostname*.local, localhost und die IP-Adressen),
  30 Tage vor Ablauf erneuert. Der **SHA-256-Fingerabdruck** steht im Adminbereich zum Vergleich mit dem Browser.
- Neue Seite **🌐 Netz, Ports & Domains → 🔒 HTTPS:** Status, Fingerabdruck, Namen, Gültigkeit, **🔄 Neues Zertifikat**,
  **📄 Eigenes Zertifikat** (PEM mit Kette + Schlüssel, geprüft, kein passwortgeschützter Schlüssel; Schlüssel 0600, Ordner 0700) und **♻️ Neustart**.
- **Nur HTTPS:** leitet `http://` mit 308 auf `https://` um – einschaltbar nur über eine HTTPS-Seite (kein Aussperren); ausgenommen der
  Rechner selbst und der Portal-Feed. Läuft HTTPS nicht, wird nie umgeleitet.
- Übersicht **🔐 Verschlüsselung zwischen den N8-Systemen**: Browser ↔ Hotspot (TLS), Hotspot ↔ Portal (Feed Ende-zu-Ende mit dem
  Sync-Schlüssel), Ticker/Impressum/Updates/ID-Listen (nur https), DMR-Server und APRS-IS (Protokoll ohne Verschlüsselung – ehrlich ausgewiesen).
- **Portal-Push nur noch an `https://`-Adressen**, die **Talkgroup-Liste nur noch über `https://`** (Einstellung und Abruf).
- Installer installiert `openssl` mit; Ports-Seite zeigt den HTTPS-Port.

**🛡️ Sicherheit (Prüfung)**
- **WebSocket nur von der eigenen Seite** (Origin muss zum Host passen, sonst 4403) – keine fremde Seite kann Live-Daten im Browser eines
  angemeldeten Besuchers mitlesen.
- Wird die **öffentliche Ansicht abgeschaltet**, trennt der Hotspot sofort alle nicht angemeldeten Live-Verbindungen.
- **Größe einer Anfrage** von 64 MB auf **4 MB** gesenkt; JSON wird beim Lesen auf **2 MB** begrenzt (auch ohne Längenangabe),
  der Portal-Feed auf **256 KB**.
- Portal-Feed: Anfragen werden **nacheinander** entschlüsselt (jede kostet ein scrypt mit 16 MB) – viele gleichzeitige Anfragen können den
  Speicher nicht mehr füllen.

**⚡ Optimierung**
- Live-Nachrichten werden **einmal** serialisiert und **parallel** an alle Browser geschickt; wer 5 Sekunden nicht abnimmt, wird getrennt
  und bremst die anderen nicht mehr.
- Datenbank: neuer Index `calls(src_id, ts)` für Stationsansicht und Stationsliste, `synchronous = NORMAL` (mit WAL sicher, weniger Schreiblast auf der SD-Karte).
- Stationsliste und Ereignisse zeichnen nur neu, wenn sich sichtbar etwas geändert hat; Wasserfall auf einem Canvas.

**🐞 Fehler behoben**
- Kopfzeile zwischen 901 und 1180 px Breite: Menü überlappte die Statusleiste – jetzt einzeilig mit kurzen Beschriftungen.
- Fußzeile: „ImpressumDatenschutz“ stand ohne Abstand.
- Adminbereich → Aussehen: Kacheln wurden auf die Höhe des Farbschemas gestreckt.
- Funkgeräte-Leiste: in langen Sprachen (fr, hu …) rutschten die LEDs in eine zweite Zeile.

**🧪 Tests & Doku**
- `tests/test_dash_tls.py`: Dashboard-Vorgaben, HTTPS-Port, Zertifikat erzeugen/einspielen/prüfen, „Nur HTTPS“ samt Umleitungsregeln, Talkgroup-Liste nur https.
- Doku: [Live & Statistik](docs/de/bedienung.md) (neues Dashboard), [Adminbereich](docs/de/adminbereich.md) (Live-Dashboard, 🔒 HTTPS),
  [Sicherheit](docs/de/sicherheit.md), Anleitung in neun Sprachen um die Schritte **10. Live-Dashboard** und **11. HTTPS** ergänzt – alles mit neuen Screenshots (erfundene Demo-Daten).

## [2.11.0] – 2026-12-02

### 🆘 Notzugang vom Portal

**Was neu ist**
- N8 Hotspot nimmt den **Notzugang des N8-Portals** an: einen Admin-Zugang für den Notfall, wenn die eigenen Konten kaputt, vergessen
  oder gesperrt sind. Festgelegt wird er im Portal (adn-frn-server ab 2.71: 🔐 Admin → 👥 Benutzer & Zugang → 🆘 Notzugang).
- Er kommt mit dem **Portal-Feed** – verschlüsselt und signiert mit dem Sync-Schlüssel, nur aus einer gültigen Anfrage des Portals,
  **nur als scrypt-Hash**, nie als Passwort. Jeder Stand trägt eine Revision; nur eine neuere wird übernommen, ein alter Stand hebt
  keinen Widerruf auf. Unvernünftige scrypt-Werte werden abgelehnt.
- **Anmelden** im normalen Anmeldefenster: Scheitert die normale Anmeldung und passen Name und Passwort zum Notzugang, entsteht beim
  ersten Gebrauch ein Admin-Konto mit seinem Namen (Anzeigename „🆘 Notzugang“, ohne nutzbares eigenes Passwort).
- **5 falsche Passwörter in 15 Minuten** sperren den Notzugang 15 Minuten.
- **Widerruf im Portal** löscht das angelegte Konto samt Sitzungen, sobald der neue Stand ankommt.
- Jede Anmeldung und jede Sperre meldet N8 Hotspot mit der nächsten Zusammenfassung (mit Push sofort) ans Portal – dort Protokoll und
  🔔 Sicherheits-Mail an die Admins. Die Rückmeldung erscheint nie öffentlich.

**Neuer Punkt im Adminbereich: 👥 Benutzer & Zugang → 🆘 Notzugang**
- Zeigt, ob ein Notzugang da ist (Konto, wer ihn wann festgelegt hat, wann er ankam), ob er gerade gesperrt ist, und die letzten
  Ereignisse. **„Notzugang vom Portal auf diesem System annehmen“** (Standard: an) lehnt ihn ab; ein angelegtes Konto wird dann gelöscht.

**Technik**
- Neu: `n8hotspot/n8_emergency.py` und `static/n8-emergency.js` (**N8 Notzugang 1.0**, in allen N8-Repositorys gleich); Zustand unter `n8.emergency` in der Datenbank;
  API `GET/POST /api/admin/emergency`.
- Tests: `tests/test_emergency.py`. Doku: [docs/de/notzugang.md](docs/de/notzugang.md).

## [2.10.0] – 2026-12-02

### 🔒 Sicherheit verbessert · 🧹 wöchentliche Datenbank-Pflege

- **🧹 Datenbank einmal pro Woche pflegen** (N8 DB-Wartung 1.1, neu in diesem System): Prüfen, Verkleinern (`VACUUM` beim ersten Mal,
  danach `incremental_vacuum`), `ANALYZE`/`PRAGMA optimize`, `-wal` leeren – in der Nacht von Samstag auf Sonntag um 04:00, verpasst
  spätestens nach 8 Tagen. Ergebnis in `dbmaint.json` im Datenordner und im Dienstprotokoll.
- **N8 Guard 1.1:** Auch Anfragen ohne Längenangabe (`Transfer-Encoding: chunked`) werden beim Eintreffen gezählt und über der
  Grenze mit `413` abgewiesen – sie können den Speicher nicht mehr füllen.
- **N8 Admin-Kit angeglichen:** `scripts/n8-admin.sh` und `n8_admin.py` sind wieder in allen N8-Systemen gleich. Die Root-Helfer
  (Keep-Alive, Absturz-Wächter, Rechte) fassen den Datenordner nur noch mit den Rechten des Dienstes an und folgen keinem Symlink (aus
  N8 Gateway 0.10.1). Dazu (Keep-Alive fragt
  Ports nur beim Kernel ab, harmlose Journal-Zeilen werden im Absturzbericht nur gezählt, längere Zeit für „Berechtigungen korrigieren“,
  Demo-Absturzprotokolle).
- Doku: *Sicherheit* um „Datenbank-Pflege einmal pro Woche“ ergänzt.
- Tests: `tests/test_n8_hardening.py` (DB-Pflege), `tests/test_n8_guard.py` (Anfragen ohne Längenangabe).
- Gepflegt wird `n8hotspot.db` (mit der DMR-ID-Liste); im Demo-Modus nicht.
- `tests/test_security.py`: Der Test „Admin-Kit in allen Projekten gleich“ ist wieder grün.

## [2.9.0] – 2026-12-01

### 📰 News-Ticker des Portals · ⚖️ Impressum & Datenschutz vom Portal übernehmen · ⚡ Widget im Portal live per Push

**📰 News-Ticker unter der Kopfzeile (N8 Kit 1.7.0)**
- Unter der Kopfzeile läuft eine schmale Leiste über die ganze Breite mit den **neuesten Schlagzeilen des N8-Portals** – wie im Live-Dashboard
  des adn-frn-server. Angeheftete zuerst, wichtige in Orange, mit Symbol und Datum; ein Klick öffnet die News, „Alle News →“ die Übersicht.
- Läuft langsam, hält unter der Maus und mit Tastaturfokus an, steht bei „Bewegung reduzieren“ still. Auf dem Handy kompakt (nur Symbol + Titel).
- **Ohne Anfrage aus dem Browser beim Portal:** N8-HotSpot holt die Schlagzeilen selbst und reicht sie unter `GET /api/n8/ticker` weiter –
  höchstens alle 2 Minuten für alle Besucher zusammen, bedingt mit `If-None-Match` (ohne Änderung 304), bereinigt (nur bekannte Felder,
  nur http/https-Links, höchstens 15). Fällt das Portal aus, bleibt die letzte Liste bis zu einer Stunde stehen. Passt zur
  Content-Security-Policy (`connect-src 'self'`) und schickt keine Besucherdaten an Dritte.
- Die Leiste verschwindet, wenn das Portal den Ticker abschaltet oder keine News hat.
- Neuer gemeinsamer Baustein **N8 Ticker 1.0** (`n8hotspot/n8_ticker.py`, nur Standardbibliothek); `n8-kit.js` auf **N8 Kit 1.7.0**
  (`N8Kit.ticker`, Vorgabe für die Kopfzeile jetzt `.n8-topbar, .topbar`), Ticker-Stil in `static/n8-header.css (wie adn-frn-server)`.

**⚖️ Impressum & Datenschutz vom Portal übernehmen (N8 Legal 1.1)**
- **Standard: vom N8-Portal übernehmen** (`https://www.auf-der-nachtschicht.de`) – die Angaben werden nur noch am Portal gepflegt und
  sind in allen N8-Systemen gleich. Abschaltbar mit **✏️ Eigene Angaben** unter 🎨 Darstellung → ⚖️ Impressum & Datenschutz → 🔗 Quelle der Angaben.
- **Stündlicher Abgleich** (erster nach 1,5–5,5 Minuten) und **🔄 Jetzt abgleichen**: bedingter Abruf mit `ETag`/`If-None-Match` – hat
  sich am Portal nichts geändert, antwortet es mit **304, nichts wird übertragen**. Prüfsumme SHA-256, nur `https://`, höchstens 512 KB.
- Übernommene Angaben sind im Adminpanel nur zum Ansehen (🔒) mit Herkunft, Änderungs- und Prüfzeit; die Datenschutzerklärung entsteht
  weiter aus den Funktionen von N8-HotSpot.
- Wer eigene, bestätigte Angaben hat, die vom Portal abweichen, behält sie beim ersten Abgleich automatisch („Eigene Angaben“).
- Neu: `GET /api/legal/export` (mit ETag, 304) – jedes N8-System kann selbst Quelle sein; `POST /api/admin/legal/source`,
  `POST /api/admin/legal/sync`. Zustand als `n8.legal.sync` in der Tabelle n8_kv.
- `n8_legal.py` und `n8-legal.js` auf **N8 Legal 1.1.0** (gleich wie im adn-frn-server 2.65.0).

**⚡ Widget im Portal live per Push**
- N8-HotSpot meldet sich **selbst beim Portal**, sobald sich etwas ändert – das Widget auf der Portal-Seite ist damit **ohne Verzögerung live**.
  Nur bei echter Änderung (Fingerabdruck ohne Zeit), höchstens 1× je Sekunde, sonst alle 5 Minuten ein Lebenszeichen; das Portal fragt
  dann nur noch alle 15 Minuten. Deutlich **weniger Verkehr** als das bisherige Abfragen alle 30 Sekunden.
- Ziel und Takt kommen verschlüsselt mit jeder Anfrage des Portals (`data.push`, geprüft: http/https-Adresse auf `/api/n8/feed/push`,
  Widget-Nummer, Takt 1–60 s / 30–3600 s). Der Push ist N8PF1-verschlüsselt mit dem Sync-Schlüssel; kein Push vor der ersten Anfrage
  und keiner mehr 30 Minuten nach der letzten. Bei Fehlern wartet N8-HotSpot länger (5 s bis 5 min), bei 403/404/410 bis zur nächsten Anfrage.
- Der kleine Push-Thread startet erst, wenn ein Portal fragt. Die Zahlen von heute kommen dafür höchstens alle 10 s aus der Datenbank.
- `n8hotspot/n8feed.py` gleich wie im adn-frn-server 2.66.0 (`Pusher`, `push_target_from`).
- **Nur im lokalen Netz:** Das Portal nimmt den Push eines Hotspots nur von LAN-Adressen an – wie beim Abruf.

**🧪 Tests**
- `tests/test_n8_ticker.py` (seltener, bedingter, bereinigter Abruf, Ausfall, Adresswechsel), `tests/test_legal.py` (Übernahme vom
  Portal, 304 ohne Übertragung, nur ansehen, eigene Angaben, Export mit ETag, Ticker über den eigenen Server),
  `tests/test_portal_feed.py` (Push nur bei Änderung, Lebenszeichen, verschlüsselt, Widget-Nummer).
- Doku: [docs/de/bedienung.md](docs/de/bedienung.md) (Ticker), [docs/de/adminbereich.md](docs/de/adminbereich.md) (Push) und [docs/de/impressum-datenschutz.md](docs/de/impressum-datenschutz.md) mit neuen Screenshots (erfundene Demo-Daten).

## [2.8.0] – 2026-11-30

### ⚖️ Impressum und Datenschutzerklärung – auf jeder Seite, im Adminpanel pflegbar (N8 Legal, gleich in allen N8-Systemen)

**📄 Öffentliche Seiten**
- **`/impressum`** – Angaben nach § 5 DDG (Name, Anschrift, Kontakt), Verantwortlicher nach § 18 Abs. 2 MStV, Haftung für Inhalte und
  Links, Hinweis zur Verbraucherschlichtung.
- **`/datenschutz`** – Datenschutzerklärung mit Verantwortlichem, Server-Protokollen, Cookies (nur technisch notwendige: Sitzung,
  Sprache, Anzeige), Benutzerkonten, Funkbetrieb und Live-Anzeige (Rufzeichen/DMR-ID), **Profilbilder von FreeRadioID.net** (vom Hotspot geladen), Statistiken, Hosting/TLS und den Rechten nach Art. 15–21 und 77 DSGVO.
- Beide Seiten werden **auf dem Server erzeugt** – lesbar ohne Anmeldung und ohne JavaScript, im N8-Design.
- In der **Fußzeile** stehen jetzt **„Impressum · Datenschutz“**. Für einen Hotspot nur im eigenen Netz ist kein Impressum nötig – wer ihn
  aber öffentlich erreichbar macht, trägt hier seine Angaben ein.

**⚙️ Adminpanel: 🎨 Darstellung → ⚖️ Impressum & Datenschutz**
- Betreiber & Anschrift (Name, Verein/Club/Firma, Straße, PLZ/Ort, Land, Rufzeichen), Kontakt & Verantwortung (E-Mail, Telefon,
  Verantwortlicher nach MStV, Register/USt-IdNr., Hosting-Anbieter), Zusatztext fürs Impressum.
- E-Mail wahlweise **verschleiert** (`info(at)…`, Vorgabe) oder als Mail-Link.
- Datenschutzerklärung als **Vorlage** (aus den Angaben und den Funktionen von N8-HotSpot erzeugt, mit Ergänzung) oder als **eigener
  Text**; „📋 Vorlage übernehmen“ kopiert die Vorlage zum Anpassen. Texte in Markdown light, sicher umgewandelt (kein HTML/Script).
- **💾 Speichern & bestätigen**, **⟲ Standard**, Vorschau-Knöpfe; jede Änderung steht im Admin-Protokoll (`legal_changed`).
- Gespeichert als ein Wert in der SQLite-Datenbank des Dashboards.

**🔔 Vorbelegung und Hinweisbalken**
- Vorbelegt mit **Dennis Prohl · info(at)auf-der-nachtschicht.de** (Die N8schicht). Wer N8-HotSpot selbst betreibt, trägt seine eigenen
  Angaben ein.
- Bis die Angaben **bestätigt** sind und Name, E-Mail und **Postanschrift** vorliegen, sehen Admins nach der Anmeldung einen
  **Hinweisbalken** („Jetzt prüfen“) und im Menü ein **!** – auch bestehende Installationen nach diesem Update.

**🧩 Technik**
- Neuer gemeinsamer Baustein **N8 Legal 1.0** (n8hotspot/n8_legal.py, static/n8-legal.js) – dieselben Dateien in adn-frn-server, HBlink4-FreeRadioID, N8 Crosslink,
  N8-HotSpot und N8-Gateway.
- Neue Routen: `GET /impressum`, `GET /datenschutz`, `GET /api/legal`, `GET|POST /api/admin/legal`, `POST /api/admin/legal/reset`.
- Neuer Test `tests/test_legal.py`; neue Anleitung [docs/de/impressum-datenschutz.md](docs/de/impressum-datenschutz.md) mit
  Screenshots; `IMPRESSUM.md` im Repository.

## [2.7.3] – 2026-11-30

### 💿 N8 Image-Builder besser zu finden

- **Eigener Kasten ganz oben auf jeder Release-Seite:** Logo, kurze Beschreibung und drei Knöpfe „Windows / macOS / Linux
  herunterladen“, dazu Anleitung und Prüfsummen. Die Hotspot-Änderungen stehen darunter.
- **Klare Dateinamen:** `N8-Image-Builder-Windows-x64.zip`, `N8-Image-Builder-macOS.zip` und
  `N8-Image-Builder-Linux-x64.tar.gz`. Weil die Namen gleich bleiben, laden die Knöpfe im README und in der Anleitung immer
  die neueste Version.
- **README:** Der Image-Builder steht mit Logo und Download-Knöpfen direkt unter dem Menü, im Schnellstart gibt es direkte
  Links je System.

## [2.7.2] – 2026-11-29

### 🛠️ Image-Builder: „Image bauen“ bricht nicht mehr sofort ab

Beim Klick auf „Image bauen“ brach die App nach dem Download mit „object is unsendable … _AsyncCompleter“ ab. Das
Entpacken der .img.xz lief in einem eigenen Isolate und nahm dabei versehentlich die ganze App mit (Fenster, Fortschritt,
Rückrufe), was Dart nicht erlaubt.

- **Entpacken repariert:** Das Isolate bekommt jetzt nur noch die beiden Dateipfade. Der Fortschritt läuft weiter wie
  bisher.
- **Kurze Fehlermeldung:** Die App zeigt bei einem Fehler nur noch die erste Zeile. Die ganze Meldung steht im Protokoll
  darunter.
- **Selbsttest in der echten App:** `N8IB_SELFTEST=<image.img.xz>` baut über denselben Weg wie der Knopf ein Image aus
  einer lokalen Datei. Die CI prüft so bei jedem Release die fertige Linux-App mit einem Test-Image
  (`imagebuilder/tool/make_test_image.sh`).
- Test: Ganzer Bau mit Rückrufen, die nicht in ein Isolate dürfen (stellt den Fehler nach).

## [2.7.1] – 2026-11-29

### 🛡️ Kalibrierung abgesichert – kein falscher Offset mehr durch die Auto-Suche

Befund am echten Hotspot (MMDVM_HS_Hat mit WPSD-Firmware 1.6.1): Nach mehreren Kalibrierungen stand der Offset 4300 Hz
statt der funktionierenden 4000 Hz auf RX und TX, und DMR ging gar nicht mehr. Diese Firmware gleicht Frequenzfehler beim
Empfang selbst aus (AFC) und dekodiert über mehrere Kilohertz mit fast gleicher BER. Die Suche lieferte so einen beliebigen
Wert, und „RX auch für TX“ setzte den Sender kHz daneben.

- **AFC-Firmware erkannt:** Dekodiert das Modem über mindestens 4 kHz, oder ist die BER über mindestens 1,5 kHz fast
  gleich gut, wählt die Suche keinen RX-Offset. Sie stellt den bisherigen wieder ein und rät: TX mit dem Testton
  kalibrieren.
- **„RX-Offset auch für TX übernehmen“ ist standardmäßig aus.** Nach einer fehlgeschlagenen oder unklaren Suche ist es
  gesperrt.
- **Warnung vor dem Speichern** nach fehlgeschlagener oder unklarer Suche und bei einer Änderung über 1 kHz („Trotzdem
  speichern“ nur bewusst).
- **↩ Zurück auf vorherigen Offset:** Der Hotspot merkt sich bei jedem Speichern die Offsets von vorher (die letzten 10).
  Ein Klick stellt sie wieder her und schickt sie sofort ans Modem. Der Schritt steht im Audit-Protokoll.
- **Keine falsche Meldung „Modem neu gestartet“ mehr bei der CW-ID:** Während der Kennung und 2 s danach meldet das Modem
  „idle“, das ist kein Neustart. n8radio öffnete das Modem deswegen unnötig neu.
- Tests: AFC-Simulation, Rückweg auf den vorherigen Offset, CW-ID ohne Fehlalarm.

## [2.7.0] – 2026-11-29

### 💿 Neu: N8 Image-Builder – Hotspot-Image als Desktop-App für Linux, Windows und macOS

- **Eigene App** (Dart/Flutter, Ordner `imagebuilder/`): baut ein fertiges N8-Hotspot-Image auf Basis von **DietPi** in einem
  Assistenten mit fünf Schritten – **Board → Modem → Netzwerk & Zugang → Hotspot → Image bauen**. Ergebnis ist eine
  `.img`-Datei für Raspberry Pi Imager oder balenaEtcher. Beim ersten Start richtet sich der Hotspot selbst ein.
- **82 Boards in 7 Familien:** Raspberry Pi 1/Zero, 2, 3/4/Zero 2 W, 5/500 (wie WPSD) und alle weiteren Boards, für die DietPi
  Images baut – Orange Pi, NanoPi/FriendlyELEC, Odroid, Radxa/ROCK, Pine64, Tinker Board, VisionFive 2 u. a. Suche, Familien,
  Abzeichen für 40-Pin-Stecker und Architektur. Trixie (Debian 13) oder Bookworm; die App fragt die aktuelle Image-Liste bei
  dietpi.com ab und weicht automatisch auf die vorhandene Version aus.
- **27 Modems wie bei WPSD/Pi-Star:** MMDVM_HS_Hat (auch 12,288 MHz), Dual Hat, ZUMspot (RPi, USB, Libre, Dualband, Duplex),
  Nano hotSPOT, NanoDV, D2RG, SkyBridge, MDO, Vyehs, DVMega, LoneStar, OpenGD77, Repeaterboards … – gruppiert nach GPIO/USB und
  Simplex/Duplex, daraus die passende Voreinstellung (Port, Duplex, Zeitschlitz). Abzeichen **⚡ N8-DMR-Modem**, wenn es eine
  Variante der eigenen Firmware gibt (geprüft gegen `firmware/bin/manifest.json`).
- **Keine Root- oder Administratorrechte:** Die App liest MBR/GPT und schreibt direkt in das FAT12/16/32-Dateisystem der
  Image-Datei – beim Pi in die Boot-Partition, bei allen anderen Boards in DietPis Partition **DIETPISETUP**. Eingerichtet werden
  `dietpi.txt`, `dietpi-wifi.txt`, beim Pi mit GPIO-Modem `config.txt`/`cmdline.txt` (Pi 5: `dtparam=uart0=on`) und
  `Automation_Custom_Script.sh` mit den Hotspot-Einstellungen, die nach dem Einlesen gelöscht werden.
- **Sicher geladen:** Download von dietpi.com mit **SHA-256-Prüfsumme**, geladene Images werden wiederverwendet; xz-Entpacken in
  reinem Dart (rund 15 s pro GB), Fortschritt und Protokoll in der App, Abbrechen jederzeit. Oder eine eigene `.img`/`.img.xz` wählen.
- **N8-Look:** eigenes Logo im N8schicht-Logo-Set-Stil, App-Symbole für alle drei Systeme, Schriften IBM Plex Sans und
  JetBrains Mono eingebaut. Die App merkt sich die Angaben, aber keine Passwörter.
- **Release-Dateien:** GitHub Actions baut bei jeder Version `N8-Image-Builder-<version>-linux-x64.tar.gz` (mit
  `install.sh` für das Startmenü), `…-windows-x64.zip` (mit Visual-C++-Laufzeit) und `…-macos.zip` und hängt sie mit
  Prüfsummen an das Release.
- **Anleitung mit Screenshots:** [docs/de/imagebuilder.md](docs/de/imagebuilder.md) – Download, Installation und erster Start je
  System (SmartScreen unter Windows, Gatekeeper unter macOS), alle Schritte, Flashen, Board- und Modem-Tabelle, Fehlersuche.
- Tests: echte Dateisysteme von `mkfs.fat` (FAT12 wie DIETPISETUP, FAT16, FAT32), MBR und GPT, geprüft mit `fsck.fat` und
  `mtools`; lange Dateinamen, Dateien über viele Cluster, zweimal bauen ohne Doppelungen, WLAN-Passwort mit Sonderzeichen in
  bash, ganzer Bau aus einer `.img.xz`.

## [2.6.0] – 2026-11-29

### ⚡ Automatische Kalibrierung: schnell über ±5 kHz · 📶 RSSI · 📡 TX-Testton wirklich auf Sendung

- **Viel schneller:** Ein Offset, bei dem das Modem nichts dekodiert, kostet nur noch gut eine halbe Sekunde und wird als
  „kein Sync“ markiert. Vorher wartete die Suche dort bis zu 8 Sekunden und brach dann ab. Das grobe Raster misst nur noch
  4 Bursts pro Punkt, erst die letzte Stufe 12. **±5 kHz in 50-Hz-Schritten** (31 Messungen) dauert in der Demo etwa
  **17 Sekunden**, ±10 kHz in 1-Hz-Schritten etwa 30 Sekunden.
- **Vorgabe ±5 kHz · 50 Hz.** Steht der Hotspot so weit daneben, dass beim aktuellen Offset nichts ankommt, startet die Suche
  nach 3 Sekunden trotzdem und findet den Offset im groben Raster.
- **RSSI beim Empfangskalibrieren:** Jeder Messpunkt speichert neben der BER die Signalstärke. Die Kurve zeigt sie als gelbe
  Linie, Punkte ohne Sync als graue Kästchen. Bei gleich guten Bereichen gewinnt der stärkere, die Mitte rückt zur stärkeren
  Seite. Das Ergebnis zeigt Offset, BER, RSSI und Dauer.
- **TX-Kalibrierung sendet den DMR-Testton:** Das Modem bekommt jetzt `CAL_DATA 01`, damit es das 1031-Hz-Testmuster
  tatsächlich sendet (vorher blieb es im Kalibriermodus stumm). Nach jedem Verstellen des TX-Offsets wird es neu
  eingeschaltet, beim Beenden mit `CAL_DATA 00` abgeschaltet.
- Tests: Suche ±5 kHz mit 2,35 kHz Ablage (kein Empfang beim Start-Offset), RSSI-Auswahl, Testton an/aus. Der Simulator
  bildet jetzt Empfangsgrenze und RSSI abhängig von der Ablage nach.

## [2.5.0] – 2026-11-29

### 📟 Modem-Suche erkennt das N8-DMR-Modem · ⟲ Reset direkt aus der Suche

- **Modem suchen** (Einstellungen → Modem → 🔍 Suchen) erkennt die eigene Firmware **N8-DMR-Modem**: Abzeichen mit Version,
  dazu Laufzeit, letzter Reset (Einschalten, Reset-Pin, Watchdog …) und ob der Watchdog an ist – auch für den Port, den
  n8radio gerade nutzt, und für freie Ports (die Suche fragt dann zusätzlich `N8_INFO`).
- **⟲ Reset** in jeder Zeile eines Modems auf der GPIO-Leiste (`ttyAMA`, `ttyS0`): Impuls auf dem Reset-Pin (Vorgabe GPIO 21,
  wie unter Modem-Firmware eingestellt), danach fragt der Hotspot das Modem neu und zeigt das Ergebnis – beim N8-DMR-Modem mit
  „letzter Reset: Reset-Pin“ und frischer Laufzeit als Beweis. USB-Boards: Hinweis, einmal aus- und einzustecken.
  Gesperrt während Firmware-Schreiben, Kalibrierung und laufendem Durchgang; steht im Audit-Protokoll.
- **Stabilität – Modem-Neustart erkannt:** Startet das Modem neu (Reset-Pin, Watchdog, Spannungseinbruch), meldet es sich
  wieder „idle“ und hat Frequenz und Konfiguration vergessen – der Hotspot war dann taub, bis n8radio neu startete. Jetzt erkennt
  n8radio das (Status „idle“ statt DMR, oder die Laufzeit des N8-DMR-Modems springt zurück), öffnet das Modem neu und schickt
  alles wieder. Das gilt auch für den Reset-Knopf der Firmware-Seite.
- **BOOT0 als Schalter:** Statt zweier Knöpfe steht in der Statuszeile der Firmware-Seite ein Schalter BOOT0 low/high
  (high mit Rückfrage, Schalter springt bei Abbruch oder Fehler zurück).
- Tests: N8-Erkennung in der Suche (Demo und simuliertes Modem), Reset aus der Suche, Neustart-Erkennung im Funkdienst.

## [2.4.0] – 2026-11-29

### 🔎 Automatische Kalibrierung bis ±10 kHz mit wählbaren Schritten

- **Suchbereich** der automatischen Suche wählbar: ±500 Hz, ±1 kHz (Vorgabe), ±2 kHz, ±5 kHz oder **±10 kHz** – so weit, wie
  der Offset reicht.
- **Schrittweite** wählbar: **1, 5, 10, 50 (Vorgabe), 100, 500 oder 1000 Hz**. Die Suche beginnt mit einem groben Raster
  (höchstens 21 Messpunkte über den ganzen Bereich) und verfeinert sich dann Stufe für Stufe um den besten Punkt bis zur
  gewählten Schrittweite, z. B. ±10 kHz mit 1 Hz: 1000 → 500 → 100 → 50 → 10 → 5 → 1 Hz, rund 50 Messungen, etwa eine Minute.
  Die Seite zeigt vorher, wie viele Messungen es werden und wie lange es dauert; das Ergebnis wird auf die Schrittweite gerundet.
- **Offset von Hand** jetzt in denselben Schritten: −1000 … −1 / +1 … +1000 Hz, der Regler reicht so weit wie der Suchbereich.
- Hinweis: Das N8-DMR-Modem stellt die Frequenz in etwa **56-Hz-Schritten** ein (ADF7021, 70 cm, TCXO 14,7456 MHz).
  Feinere Schritte messen dieselbe Einstellung mehrfach und machen das Ergebnis nur ruhiger, nicht genauer.
- Tests: Suchplan für alle Bereiche und Schritte, Suche gegen das simulierte Modem, ungültige Eingaben.

### 🩹 Befunde vom echten Hotspot (Pi 3B, MMDVM_HS-Hat-Klon)

- **GPIO-Live-Anzeige ohne Pegel bei Ausgängen:** `pinctrl` gibt Ausgangspins mit zwei Feldern aus
  (`20: op -- -- | lo // GPIO20 = output`), das kannte der Hotspot nicht. BOOT0 und RST zeigten nach dem Schreiben oder den
  Knöpfen keinen Pegel, und die Prüfung „BOOT0 bleibt low“ griff nie. Jetzt werden alle Felder bis `|` gelesen.
- **Bootloader antwortet nicht – jetzt mit Ursache:** Der Hotspot fragt danach die normale Modem-Firmware (115200 Bd) einmal
  mit BOOT0 high und einmal bei gehaltenem Reset. Startet die Firmware trotz BOOT0 high, meldet er „BOOT0 ist bei diesem Board
  vermutlich nicht mit GPIO 20 verbunden – Weg ‚Von Hand (BOOT0-Jumper)‘ nutzen oder Pins prüfen“; antwortet sie sogar bei
  gehaltenem Reset, ist auch RST nicht verbunden. Typisch für Hat-Klone. Gelöscht wird in keinem Fall etwas.

## [2.3.0] – 2026-11-29

### 🚦 Statuszeile auf der Firmware-Seite · ⬆️ BOOT0 und ⟲ Reset von Hand

- **Statuszeile** oben auf Admin → Betrieb → Modem-Firmware: **Update** (bereit / schreibt mit Fortschritt / fertig /
  fehlgeschlagen), **Modem** (antwortet, Firmware) und **GPIO** (TX, RX, BOOT0, RST als Leuchten, Zugriff ok oder nicht),
  jede Sekunde aktuell.
- **⬆️ BOOT0 high / ⬇️ BOOT0 low:** setzt den BOOT0-Pin (Vorgabe GPIO 20) von Hand, mit Rückfrage. Solange BOOT0 high ist,
  warnt die Statuszeile: nach einem Reset startet das Modem seinen Bootloader statt der Firmware.
- **⟲ Reset (RST):** ein 100-ms-Impuls auf dem Reset-Pin (Vorgabe GPIO 21). Mit BOOT0 low startet das Modem neu, n8radio
  verbindet sich von selbst wieder; mit BOOT0 high geht es in den Bootloader (z. B. für `stm32flash` von Hand).
- Beide Knöpfe nur für Admins, nur mit GPIO-Zugriff, nicht während die Firmware geschrieben wird oder die Kalibrierung läuft,
  Reset nicht während eines Durchgangs. Jede Aktion steht im Audit-Protokoll (`gpio_boot0`, `gpio_reset`).
- Tests für Schalten, Impuls, Sperren, Rechte und Audit.

## [2.2.0] – 2026-11-29

### 📍 Firmware-Update über GPIO: Pins live, Rechte geprüft, GPIO-Unterstützung nachinstalliert

- **GPIO-Pins live** (Admin → Betrieb → Modem-Firmware → 🔌 Weg in den Bootloader → GPIO des Pi): **TX**, **RX**, **BOOT0**
  und **RST** mit BCM-Nummer, Pin auf der Stiftleiste, Funktion (UART, Ausgang, Eingang), Pull und Pegel (high/low), jede
  Sekunde aufgefrischt – auch während die Firmware geschrieben wird. Warnt, wenn der UART nicht auf GPIO 14/15 liegt oder
  BOOT0 im Betrieb high ist. Nur lesend, an den Pins ändert die Anzeige nichts.
- **GPIO-Rechte geprüft:** Werkzeug (`pinctrl`/`raspi-gpio`), Gruppe `gpio` und die Geräte `/dev/gpiomem*`, `/dev/gpiochip*`
  werden angezeigt und **vor** dem Schreiben geprüft. Fehlt etwas, bricht das Update ab, bevor das Modem freigegeben oder
  etwas gelöscht wird – mit Grund und Reparatur-Befehl. Neu auch in Admin → System → 🔐 Berechtigungen & sudo.
- **GPIO-Unterstützung repariert und nachinstalliert** (Installation, jedes Update, **Korrigieren**/`fix-perms`):
  `pinctrl` (Paket `raspi-utils`, sonst `raspi-gpio`) wird bei Bedarf installiert, die Gruppe `gpio` angelegt, der
  Dienstbenutzer aufgenommen, `/dev/gpiomem*` und `/dev/gpiochip*` per udev-Regel (`99-n8-gpio.rules`) für die Gruppe
  freigegeben und `enable_uart=1` + `dtoverlay=disable-bt` gesetzt, wenn es fehlt (danach einmal neu starten).
  `check-perms` meldet jeden dieser Punkte.
- Beim Schreiben prüft der Hotspot, ob BOOT0 wirklich high geht, und meldet sonst „GPIO 20 (BOOT0) bleibt low“ statt eines
  späteren „no answer from the bootloader“.
- Tests: Auslesen von `pinctrl` und `raspi-gpio`, Rechteprüfung, Abbruch ohne GPIO-Rechte, Live-Endpunkt.

## [2.1.3] – 2026-11-29

### 🌐 Modem-Suche auf Deutsch · 📖 Handbuch und Screenshots für 2.1

- **Modem suchen** (Einstellungen → Modem → 🔍 Suchen) war noch ganz auf Englisch. Der Dialog ist jetzt übersetzt, die
  Tabelle bleibt in jeder Sprache im Fenster (der Knopf **Wählen** wurde vorher abgeschnitten).
- Kopfzeile: der Farbcode heißt auch dort **FC** statt *CC*.
- Demo: die Modem-Suche zeigt den Port als *belegt von n8radio* statt *MMDVMHost*; die Meldung „läuft nicht“ nennt bei 2.x den
  Funkdienst n8radio.
- **Handbuch:** Fehlersuche mit den Fällen aus 2.1.1/2.1.2 (halbe Umstellung, Update-Meldung, Firmware bei gestopptem Funkdienst)
  und deutschen Bezeichnungen; Umstieg auf 2.0 mit dem Keep-Alive-Abschluss; `--rebuild` gibt es nicht mehr.
- **Screenshots** neu aus der 2.1-Oberfläche: Live, Statistik, Funk-Kachel, Signal, Fußzeile, Mobil, alle Admin-Seiten und die
  Modem-Suche – ohne MMDVMHost, DMRGateway und MQTT.

## [2.1.2] – 2026-11-29

### 🩹 Modem-Firmware schreiben bei gestopptem Funkdienst

- **Firmware schreiben** brach bei 1 % mit „[Errno 2] No such file or directory“ ab, wenn der Funkdienst n8radio gestoppt war:
  Der Hotspot wollte den Modem-Port bei n8radio freigeben und fand dessen Socket nicht. Jetzt gilt der Port dann als frei, die
  Firmware wird geschrieben, und am Ende steht der Hinweis, n8radio wieder zu starten.

## [2.1.1] – 2026-11-29

### 🩹 Umstieg von 1.x, Update-Meldung, Live-Daten, Modem-Suche

**Fehler:** Wer von 1.x auf 2.0 aktualisiert hat, bekam das Update noch vom alten Updater eingespielt. Der kannte die
Umstellung nicht („Funk-Teil unverändert – MMDVMHost und DMRGateway laufen weiter“): DMRGateway meldete sich mit derselben ID
am DMR-Server an und warf n8radio immer wieder hinaus (MSTNAK, neue Anmeldung alle 20–70 s), MMDVMHost startete in einer
Schleife neu und griff dabei nach dem Modem. n8radio war außerdem nicht für den Systemstart eingeschaltet.

- **Keep-Alive** bringt eine halbe Umstellung jetzt selbst zu Ende (jede Minute geprüft): MMDVMHost, DMRGateway und mosquitto
  werden abgeschaltet (nicht entfernt – Rückfall bleibt möglich), `data/backend` auf `n8radio`, n8radio eingeschaltet und
  neu gestartet. Ein gewollter Rückfall (`legacy`) bleibt unberührt.
- **Rechte prüfen/korrigieren** (`n8-admin.sh check-perms` / `fix-perms`) meldet und behebt denselben Zustand.
- Neuer Hook `n8_keepalive_extra` im N8 Admin-Kit.

- **Update-Dialog:** meldete „Das Update wurde zurückgenommen“, obwohl es geklappt hatte. Er wartete nur 20 Sekunden auf den
  Neustart; ein Update braucht aber oft eine Minute, und solange antwortete noch die alte Version. Jetzt endet das Warten erst,
  wenn die neue Version antwortet oder das Ergebnis dieses Updates (`data/update.result`) vorliegt.
- **Live-Daten brachen ab:** Der Empfang der Live-Daten von n8radio lief als Hintergrund-Task ohne feste Referenz und wurde vom
  Garbage Collector beendet („keine Live-Daten vom Funkdienst“, Modem und DMR-Server in der Oberfläche falsch). Dasselbe für die
  übrigen Hintergrundschleifen der Weboberfläche.
- **Modem suchen:** „Internal Server Error“, wenn ein Port beim Abfragen einen Ein-/Ausgabefehler meldet (z. B. `/dev/ttyS0`
  bei abgeschaltetem Mini-UART) – der Port wird jetzt als Fehler gelistet.
- **Veraltete Skripte im Browser:** die eigenen Skripte und Stylesheets hatten seit 1.12.1 denselben Cache-Schlüssel, der Browser
  behielt alte Fassungen (z. B. englische Texte mit „MMDVMHost“). Der Schlüssel ist jetzt immer die Programmversion.

## [2.1.0] – 2026-11-29

### 🔌 Firmware-Update über GPIO/UART wie bei WPSD · 🛠️ MMDVM-Repeaterboards

**🔌 Weg in den Bootloader** (Admin → Betrieb → Modem-Firmware)
- **📍 GPIO des Pi:** Hats auf der Stiftleiste über `/dev/ttyAMA0`, BOOT0 und Reset auf wählbaren GPIO-Pins (Vorgabe 20/21, wie
  WPSD und Pi-Star mit stm32flash) – bisher nur über `N8HS_BOOT0`/`N8HS_NRST` in der Unit.
- **🔁 Seriell-Adapter (DTR/RTS):** Board an einem USB-Seriell-Adapter (RS232/TTL: FTDI, CP210x, CH340), RTS und DTR an BOOT0 und
  Reset, Verdrahtung umschaltbar, Leitungen invertierbar.
- **✋ Von Hand (BOOT0-Jumper):** für jedes Board ohne Steuerleitungen, auch eines, dessen Firmware nicht mehr startet; der Hotspot
  wartet bis zu 90 Sekunden auf den Bootloader.
- Schnittstelle (`ttyAMA`, `serial`, `ttyS`, `ttyUSB`, `ttyACM`) und Geschwindigkeit (19200–115200) wählbar; die Wahl steht in
  `data/firmware/flash.json` und wird vor dem Start geprüft.

**🛠️ MMDVM-Repeaterboards (STM32F4/F7)**
- MMDVM_HAT, ZUM Board, Repeater Builder u. a. lassen sich mit einer eigenen Datei bis 2 MB beschreiben (Haken
  „MMDVM-Repeaterboard“ unter Eigene Datei). Der Bootloader meldet Chip und Flash-Größe; eine zu große Datei wird vor dem Löschen
  abgelehnt. N8-DMR-Modem selbst schreibt der Hotspot nur auf STM32F1-Hotspot-Boards.
- Massenlöschen wartet bis zu 90 s (STM32F7 mit 2 MB).

**Doku & Tests**
- [`docs/de/firmware.md`](docs/de/firmware.md) mit neuen Screenshots, Fehlersuche und Bericht ergänzt.
- Neue Tests: Seriell-Adapter (DTR/RTS-Folge), von Hand auf ein STM32F446, Ablehnung von N8-DMR-Modem auf einem Repeaterboard,
  Prüfung der Einstellungen in der Weboberfläche. 112 Tests grün.

## [2.0.0] – 2026-11-29

### 📡 Eigener Funkdienst n8radio · 📟 eigene Modem-Firmware N8-DMR-Modem · 🎛️ Kalibrierung live · 🛰️ GPS & D-APRS

Version 2.0 baut den Hotspot von Grund auf neu. MMDVMHost, DMRGateway, MMDVMCal und mosquitto werden nicht mehr gebraucht.
Ein Hotspot mit 1.x wird ganz normal aktualisiert und stellt sich selbst um: [Umstieg auf 2.0](docs/de/update-2.0.md).

**📡 Funkdienst n8radio (`n8hotspot/radio/`)**
- Eigener Dienst `n8radio.service` spricht direkt mit dem Modem (MMDVM-Protokoll) und mit dem DMR-Server (HomeBrew mit Options
  und FreeRadioID-Login). Eine eigene Umsetzung nach ETSI TS 102 361, ohne Code aus MMDVMHost oder DMRGateway.
- DMR-Client wie bisher: Simplex und Duplex, beide Zeitschlitze, alle Talkgroups und Einzelrufe, gesperrte IDs, CW-ID.
- Neu: **Talker Alias** und **GPS-Position** der Funkgeräte in der Live-Ansicht (📍 mit Link auf OpenStreetMap).
- Stabil: Zeitlimits für jeden Modem-Befehl, Wiederverbinden mit wachsender Pause, Flusskontrolle zum Modem-Puffer,
  Jitter-Puffer und Ersatz verlorener Sprachrahmen aus dem Netz.
- Sicher: läuft ohne Root und ohne Capabilities, darf nur in `data/` schreiben, nimmt Pakete nur vom eigenen Server an.
  Die Weboberfläche spricht über den Unix-Socket `data/radio.sock` (660) mit ihm, kein Netzwerk-Port.

**📟 N8-DMR-Modem 1.0.0 (`firmware/`)**
- Eigene Firmware für STM32/ADF7021-Hotspots, Fork von MMDVM_HS (CA6JAU), nur DMR, Simplex und Duplex, 18 Varianten.
- 40 % weniger Flash, 28 % weniger RAM; Race-Condition im Bit-Ringpuffer und Off-by-one im UART-FIFO behoben;
  Frames nur ganz oder gar nicht; genauere PLL-Rechnung (70 cm: Fehler 42 → 28 Hz); Frequenzen außerhalb des PLL-Bereichs
  werden abgelehnt; robuster Frame-Parser; Hardware-Watchdog; schnellere Sync-Suche; Diagnosebefehl `N8_INFO`;
  reproduzierbare Builds. Alle Punkte in [firmware/README.md](firmware/README.md).
- **Im Browser schreiben:** Admin → Betrieb → Modem-Firmware erkennt die passende Variante, prüft jede Datei vor dem Löschen
  (Größe, Vektortabelle, Startadresse, SHA-256), schreibt über den STM32-ROM-Bootloader oder `dfu-util` (USB) und liest zurück.
  Eigene `.bin` lässt sich hochladen und prüfen.

**🎛️ Kalibrierung live**
- Misst im laufenden Funkdienst: nichts wird gestoppt, nur Gespräche aus dem Netz pausieren.
- BER aus der Fehlerkorrektur jedes Sprach-Bursts, 4 × pro Sekunde, mit Verlauf und RSSI.
- Offset per Knopf (±5 … ±100 Hz) oder Regler, wirkt in Millisekunden ohne Neustart.
- **🔎 Automatisch finden:** Grobsuche ±1000 Hz, Feinsuche in 25-Hz-Schritten, Ergebnis in der Mitte des besten Bereichs, mit Kurve.
- TX-Testsignal 1031 Hz mit Zeitlimit von zwei Minuten.

**🛰️ GPS & D-APRS**
- Position fest, über gpsd oder einen NMEA-Empfänger (Prüfsummen, Fix, Alter geprüft), SmartBeaconing.
- GPS-Positionen der Funkgeräte gehen mit dem Rufzeichen aus der ID-Liste ins APRS-IS (`qAR`), nie mit Text aus dem Funk.

**⬆️ Update und Aufräumen**
- Das Update von 1.x stellt selbst um (`data/backend`), schaltet MMDVMHost, DMRGateway und mosquitto nur ab und geht bei einem
  Fehler automatisch zurück.
- Neu: **🧹 Altteile von Version 1.x** unter Admin → System und `scripts/cleanup-legacy.sh --dry-run|--yes` entfernen Programme,
  Quellen, Dienste, mosquitto (nur wenn ungenutzt), Build-Pakete, `paho-mqtt` und alte Protokolle; die ini-Dateien kommen in eine Sicherung.
- Installation ohne Compiler: `install.sh` in sechs Schritten, das Image ist in 10–20 Minuten fertig. `--rebuild` gibt es nicht mehr.
- Keep-Alive, Absturz-Wächter, sudo-Regeln und Dienste-Liste kennen n8radio.

**Doku & Tests**
- Neu: [Umstieg auf 2.0](docs/de/update-2.0.md), [Modem-Firmware](docs/de/firmware.md), [GPS & D-APRS](docs/de/gps-aprs.md),
  [Bericht 2.0](docs/de/bericht-2.0.md); Kalibrierung, Technik, Installation, Adminbereich, Updates, Fehlersuche und Readme neu
  geschrieben; neue Screenshots; Schritt-für-Schritt-Anleitung (Kalibrierung) in allen neun Sprachen.
- Demo-Modus mit dem echten Funkdienst gegen ein simuliertes Modem und einen simulierten DMR-Server.
- Neue Tests: DMR-Codes, Gespräche in beide Richtungen, HomeBrew, Kalibrierung über die Weboberfläche, Firmware-Schreiben gegen
  einen nachgebauten STM32-Bootloader, Aufräumen; Firmware-Tests in `firmware/tests/`.

## [1.14.0] – 2026-11-29

### 🔗 Die N8-Systeme über Kreuz in der Link-Liste · ⚡ Updates starten nur geänderte Dienste neu · 🌙 N8schicht-Logo-Set

**🔗 Link-Liste über Kreuz (wie Master & Backup)**
- Holt die Portal-Seite eines adn-frn-server (ab 2.39.0) die Live-Daten dieses Hotspots, schickt sie die **Links des N8-Netzes** mit: das
  Portal selbst (bei Master & Backup beide) und alle anderen Systeme mit Widget (HBlink4 DMR, N8 Crosslink, N8 Gateway).
- Sie stehen **oben in der Link-Liste**, jeweils mit dem **Logo des Systems** (Mini-Badge aus dem N8schicht-Logo-Set). Eigene Links folgen
  darunter, doppelte Adressen nur einmal.
- Nur aus einer gültigen, verschlüsselten Anfrage aus dem LAN; geprüft (bekannte Systeme, nur http/https, höchstens 8), gespeichert in
  `data/n8net.json`, nach 24 h ohne Abruf wieder weg. LAN-Adressen sehen nur Besucher aus dem LAN.
- `n8hotspot/n8feed.py` (in allen N8-Systemen gleich): `answer_request(…, on_data)`, `links_from()`, `NetLinks`.

**⚡ Update: nur geänderte Dienste neu starten (N8 Admin-Kit, in allen N8schicht-Projekten gleich)**
- Bisher startete die Weboberfläche bei jedem Update neu. Jetzt entscheidet das Kit für jeden Dienst:
  - **n8hotspot** (Weboberfläche) nur bei Änderungen an `n8hotspot/`, `static/`, `requirements.txt`, `VERSION` oder seiner Unit;
  - **DMRGateway / MMDVMHost** nur, wenn sich ihre ini-Dateien, Programme (`/usr/local/bin/…`) oder Units ändern (wie bisher – jetzt
    über `N8_RESTART_WATCH` statt eigener Funktion);
  - Doku, Tests, Skripte: kein Neustart. Ein Dienst, der nicht läuft (aber aktiviert ist), wird gestartet.
- Im Protokoll je Dienst der Grund; beim Rollback startet genau das wieder, was neu gestartet wurde.
- Neu: `n8-admin.sh restart-plan [ALT NEU]` zeigt vorab, welche Dienste neu starten würden (ändert nichts).
- Dazu aus dem Kit: nach dem Vorspulen werden die Projektdaten (`n8-admin.conf`) der **neuen** Version gelesen.

**🌙 N8schicht-Logo-Set**
- `static/n8logos/`: für jedes N8schicht-System Icon (512×512), breites Logo (1200×360), Symbol und Mini-Badge als SVG – erzeugt mit
  `tools/n8logos/make.py` im adn-frn-server, gleich in allen Projekten.

**Doku & Tests**
- [`docs/de/updates.md`](docs/de/updates.md) (Neustart nur geänderter Dienste), [`docs/de/adminbereich.md`](docs/de/adminbereich.md) (Link-Liste).
- Test `test_portal_feed.py::test_network_links_across`.

## [1.13.0] – 2026-11-27

### 📰 Live-Daten für die Portal-Seite des ADN FRN Servers – nur im lokalen Netz

- **Neu: Portal-Feed.** Ein adn-frn-server (ab 2.33.0) im selben Netz zeigt diesen Hotspot als **Widget am Rand seiner Portal-Seite**:
  Status (Netz verbunden, MMDVMHost läuft), Netz, wer gerade spricht (TG mit Namen, Zeitschlitz, RF oder Netz), Durchgänge, Sprechzeit
  und Stationen heute, zuletzt gehört.
- Einstellung unter **Einstellungen → 🌐 Dashboard**: *Live-Daten für die Portal-Seite* (Standard aus) und *Sync-Schlüssel für die
  Portal-Seite* (kommt aus dem Portal: 📰 Portal → 🧩 Widgets → 🎲 Neuer Schlüssel).
- Neuer Endpunkt `POST /api/n8/feed`: **nur aus dem lokalen Netz** (private Adressen, Loopback, Link-Local), **verschlüsselt mit dem
  Sync-Schlüssel** (scrypt, SHAKE-256, HMAC-SHA-256), jede Anfrage nur einmal und höchstens 5 Minuten gültig. Keine IP-Adressen,
  keine Konten.
- Neue Datei `n8hotspot/n8feed.py` (in allen N8-Systemen gleich). Tests: `tests/test_portal_feed.py`.
- Doku: [docs/de/adminbereich.md](docs/de/adminbereich.md) Abschnitt „📰 Live-Daten für die Portal-Seite“ mit Bildschirmfoto.

## [1.12.1] – 2026-11-26

### 📘 Neue Schritt-für-Schritt-Anleitung in neun Sprachen, bereinigte Doku

**Neu: [`docs/anleitung/`](docs/anleitung/README.md) – bebilderte Anleitung in neun Sprachen**
- Eine Anleitung mit Bildern für die ersten Schritte mit dem N8 Hotspot, jeweils in **Deutsch, English, Français, Français (Belgique),
  Magyar, Svenska, Nederlands, Italiano und Español**. Die Texte sind mit den Fachbegriffen des Funkbetriebs übersetzt und
  verwenden genau die Menünamen, die die Oberfläche in der jeweiligen Sprache zeigt.
- Jede Sprache hat **eigene Bildschirmfotos**: die Oberfläche ist darauf in dieser Sprache zu sehen. Gelbe Rahmen mit Ziffern
  zeigen, wo man klickt: ① ist der Punkt im Menübaum links, ② der Bereich, um den es geht. Die Ziffern im Text gehören dazu.
- Schritte: Installieren (Image oder Skript) · Anmelden mit dem Werks-Login · eigenes Passwort setzen · Sprache wählen · Station eintragen · Modem einstellen · mit dem DMR-Server verbinden · Frequenz kalibrieren · Aktualisieren.
- Oben in jeder Anleitung wechselt eine Sprachleiste zwischen den neun Sprachen; unten steht der Link zur ausführlichen
  deutschen Beschreibung. Die Übersicht [`docs/anleitung/README.md`](docs/anleitung/README.md) listet alle Sprachen.
- Die Bilder sind WebP-Dateien (rund 50 KB pro Bild), damit das Repository klein bleibt.
- Verlinkt in der readme oben in der Doku-Leiste und unter „Schnellstart“.

**Übersetzungen vollständiger**
- Jede Sprachdatei (`n8-i18n-*.js`) enthält jetzt alle Texte aller vier N8-Systeme, nicht nur die des eigenen Systems.
  Damit sind auch Texte übersetzt, die mehrere Systeme gemeinsam nutzen und die bisher nur in einem System gefunden wurden
  (z. B. in Meldungen des Keep-Alive, der Updates oder der Dienste). Die Dateien werden weiter erst geladen, wenn die Sprache
  gewählt ist – Deutsch und Englisch laden nichts zusätzlich.

**Doku bereinigt**
- Alle Stellen, die noch den alten Knopf **🔐 Login** und das Abmelden mit **⏻** neben dem Namen beschrieben, zeigen jetzt das
  neue **Anmeldefenster** und das Benutzermenü **Avatar + Name ▾** (Rolle, Passwort, Adminbereich, Abmelden).
- Alle Links und Bilder der Doku geprüft: keine toten Verweise.

## [1.12.0] – 2026-11-26

### 🌐 Neun Sprachen, neue Kopfleiste und ein Anmeldefenster für alle N8-Systeme (N8 Kit 1.6.0)

**Sprachmenü mit neun Sprachen**
- Statt des Umschalters **DE | EN** gibt es das Sprachmenü **🌐 DE ▾** mit **Deutsch, English, Français, Français (Belgique), Magyar, Svenska,
  Nederlands, Italiano und Español** – in der Kopfleiste und unten im Anmeldefenster. Bedienbar auch mit der Tastatur (↓ ↑, Esc).
- Übersetzt sind über **2200 Texte** der vier N8-Systeme mit den Fachbegriffen des Funkbetriebs (Rufzeichen → *indicatif*, *hívójel*,
  *anropssignal*, *roepnaam*, *nominativo*, *indicativo*; Talkgroup, Time Slot und Color Code bleiben wie im DMR-Alltag), dazu Regeln für
  Zahlen und Zeitangaben („vor 5 Min.“ → „il y a 5 min“, „5 perce“ …). **Français (Belgique)** nutzt das Französische mit belgischen
  Abweichungen (z. B. „GSM“) und dem belgischen Datumsformat.
- **Beim ersten Besuch gilt die Sprache des Browsers**, wenn es eine der neun ist, sonst Deutsch. Die Wahl gilt sofort und per Cookie für alle
  N8-Oberflächen auf demselben Server; `?lang=fr` (bzw. `hu`, `sv`, `nl`, `it`, `es`, `fr-BE`) im Link wählt die Sprache direkt.
- **Datum, Uhrzeit und Zahlen** folgen der Sprache (bisher immer deutsches Format).
- Jede weitere Sprache liegt in einer eigenen Datei `static/n8-i18n-<sprache>.js` (rund 80 KB) und wird **nur geladen, wenn sie gewählt ist** –
  beim ersten Aufruf noch vor dem Anzeigen der Seite, damit nichts auf Deutsch aufblitzt.
- Mit einem Sprach-Scan aller Seiten wurden außerdem Texte gefunden, denen bisher die deutsche oder englische Übersetzung fehlte; sie sind ergänzt.

**Einheitliches Anmeldefenster**
- In allen N8-Systemen dasselbe Fenster: Logo und Titel, Benutzername und Passwort mit **👁** zum Anzeigen, Hinweis bei eingeschalteter
  **Feststelltaste**, Schalter **„Angemeldet bleiben“**, Sprachmenü und ein Hinweis, ob die Verbindung verschlüsselt ist (🔒 HTTPS / HTTP).
- Fehler und Sperren (Login-Sperre des N8 Guard) erscheinen direkt im Fenster, das Fenster wackelt kurz; während der Anmeldung dreht ein
  Ladekreis im Knopf. Esc oder ✕ schließt (außer, wenn das Dashboard privat ist und die Anmeldung verlangt).

**Benutzermenü ▾ in der Kopfleiste**
- Angemeldet zeigt die Kopfleiste **Avatar + Name ▾**. Das Menü darunter: Name, Rolle (Superadmin, Admin, …) und die passenden Einträge –
  Konto bzw. Passwort, Adminbereich und **⏻ Abmelden**. Vorher waren es zwei lose Knöpfe.

**Kopfleiste auf Handy und Tablet**
- Unter 900 px Breite ist die Kopfleiste überall gleich aufgebaut: oben Logo, Titel und rechts Sprache · Links · Anmeldung als kompakte
  Knöpfe, darunter die Reiter als wischbare Leiste. Bisher sah jedes System auf dem Handy anders aus.

**Im N8-Hotspot**
- Benutzermenü mit 🔑 Mein Konto, ⚙️ Admin und Abmelden.
- Ergänzt: die deutsche Übersetzung des Werks-Login-Hinweises („Du nutzt den Werks-Login …“), der Kalibrier-Hinweise und von „x MB von y MB“;
  die englische Übersetzung der Ports-Seite (Weboberfläche, DMR-Server-Port, Live-Daten …).
- Statistik, Talkgroups, Kalibrierung und System zeigen Zahlen und Datum im Format der gewählten Sprache.
- Alle Dateien der Oberfläche tragen die Version im Link (`?v=1.12.0`), damit der Browser nach dem Update die neuen lädt.
- Doku: [Sicherheit & N8 Kit](docs/de/sicherheit.md) – Sprachen, Anmeldefenster, Benutzermenü; Kopfleisten- und Werks-Login-Bilder erneuert.

## [1.11.0] – 2026-11-26

### 🔐 Sicherheits-Update
Prüfung aller N8-Portale auf Sicherheitslücken, Fehler, Flooding, Brute-Force und Hintertüren. Hintertüren wurden keine gefunden. Verbessert:

- **N8 Guard gegen Flooding** – neuer, in allen N8-Systemen gleicher Wächter vor dem Dashboard (`n8_guard.py`, Version 1.0.0):
  Anfragen-Budget je IP-Adresse (API 1200/min, Seiten 600/min, Anmeldung 30/min, WebSocket 60 neue/min und höchstens 24 gleichzeitig),
  darüber `429 Too Many Requests` mit `Retry-After`; zu große Anfragen werden mit `413` abgewiesen, bevor sie gelesen werden (Grenze 64 MB).
  Statische Dateien und die Let's-Encrypt-Prüfung zählen nicht mit. Der Speicher für die Zähler ist begrenzt (höchstens 20 000 IPs),
  damit ein Angriff mit vielen Adressen den Server nicht vollschreibt.
- **Login-Sperre über den N8 Guard:** 5 Fehlversuche für denselben Benutzernamen oder 10 von derselben IP in 15 Minuten sperren 15 Minuten –
  auch für Benutzernamen, die es nicht gibt.
- **Werks-Login:** Solange `n8schicht / n8schicht` gilt, lässt das Dashboard keine Änderungen zu, nur das Ändern des Passworts unter
  *Admin → Benutzer & Zugang*. Bisher wurde nur ein Hinweis gezeigt.
- Tests: Prüfungen für Sperre, Werks-Login und Flooding.
- Doku: [Sicherheit](docs/de/sicherheit.md) ergänzt.

## [1.10.0] – 2026-11-25

### 📻 Grafen und Statistik im Funkgerät
- Die Live-Ansicht ist jetzt **ein einziges Funkgerät über die ganze Browserbreite**: Kopfleiste mit Modell, Tageszahlen und LEDs; darunter
  zwei Displays nebeneinander – **TS1/TS2** (gleich hoch) und **BER live** als zweites Display im selben Stil –; darunter drei
  eingebaute Instrumente **RSSI (Funk)**, **Sprachqualität heute** und **Letzte Durchgänge (BER/Verlust)**; ganz unten die
  Tagesstatistik (Gespräche, Sprechzeit, Funk lokal, Netz, Funk-BER).
- Alle Blöcke einer Reihe gleich hoch; die Grafiken füllen ihren Platz. Bis 1100 px Breite stehen die Displays untereinander und die
  Instrumente 2 + 1, auf dem Handy alles untereinander.
- **LED-Farben wie in allen N8-Systemen:** RX **Magenta**, TX **Rot**, Dienst ok **Grün** – die RX-LED und ein empfangender Slot
  (▼ RX) leuchten jetzt magenta statt grün, die Betriebsart-LED (DMR) grün statt blau; NET und MODEM bleiben grün bei ok.
- Screenshots *live.png* und *live-mobile.png* neu.

## [1.9.1] – 2026-11-25

### 📐 Live-Ansicht symmetrisch
- **TS1 und TS2 sind immer gleich hoch** – auch wenn TS1 beim Simplex-Hotspot nicht genutzt wird („Nicht genutzt · Simplex-Hotspot –
  nur TS2“ jetzt zweizeilig wie ein ruhender Slot) und wenn auf TS2 gerade jemand mit Avatar spricht. Die beiden Slots teilen sich die
  Höhe des Displays.
- **Gleich hohe Blöcke über die ganze Browserbreite:** Die Live-Ansicht ist jetzt ein 2 × 2-Raster – oben *Hotspot* | *BER live*,
  unten *RSSI + Sprachqualität* | *Letzte Durchgänge*. Jede Reihe ist links und rechts gleich hoch (vorher war die rechte Spalte höher
  und RSSI hatte eine große leere Fläche). Die Grafiken füllen den Platz, den sie bekommen, und drücken die Karten nicht mehr auf.
- Auf sehr breiten Bildschirmen (ab 1800 px) etwas mehr Luft, unter 1060 px untereinander in der Reihenfolge Hotspot, BER live, RSSI +
  Sprachqualität, letzte Durchgänge.
- Screenshots *live.png* und *live-mobile.png* neu.

## [1.9.0] – 2026-11-25

### 🔤 Schriftauswahl mit Vorschau – in allen N8-Systemen (N8 Theme 2.1)
- Unter *Darstellung → 🎨 Aussehen* neue **Schriftauswahl mit Vorschau** (Rufzeichen, TG, Frequenz, Umlaute, Ziffern in jeder Schrift):
  **IBM Plex Sans** (neuer Standard, technisch und sehr gut lesbar), Inter, Barlow, Exo 2, Rajdhani oder die Systemschrift. Ein Klick wirkt
  sofort, gespeichert wird mit dem Aussehen.
- Zahlen, Anzeigen und Code stehen jetzt überall in **JetBrains Mono** (`--n8-mono`, auch `--mono`).
- Alle Schriften **selbst gehostet** (`fonts/` neben `n8-theme.js`, Fontsource 5.3.0, Schnitte 400/600/700, Latin + Latin-Extended, SIL OFL 1.1,
  Lizenz je Ordner) – keine Anfrage an Google Fonts oder andere fremde Server; die Sicherheitsregeln (`font-src 'self'`) bleiben unverändert.
- Gemeinsame Dateien `n8-theme.js`/`n8-theme.css` (N8 Theme 2.1) und die Prüfung des Themes um `font` erweitert; Doku um „Schrift“ ergänzt.

## [1.8.4] – 2026-11-25

### 🗑 Abstürze bereinigen – in allen N8-Systemen
- **Admin → System → 💥 Abstürze**: jeder aufgeklappte Befund hat **🗑 Diesen Befund löschen**, unten gibt es **🗑 Alle löschen**
  (bzw. **🗑 Angezeigte löschen**, wenn nach einem Dienst gefiltert ist) – jeweils mit Rückfrage. Gelöscht werden der Eintrag in
  `crashes.jsonl` und das Protokoll `crash/<id>.log`; bei „Alle“ auch Reste und der Gelesen-Stand. Die laufende
  Faulthandler-Datei bleibt. Neue Befunde danach zählen wieder als neu.
- Neue Adresse `POST /api/admin/crashes/delete` (`{"all": true}` oder `{"ids": [...]}`), Konsole `n8-admin.sh crashes-clear`.
- Gemeinsame Bausteine `n8_admin.py`, N8 Kit 1.4.2 (`n8-kit.js`) und `n8-admin.sh` – gleich in allen N8-Systemen; Test `tests/test_crash_delete.py`.

## [1.8.3] – 2026-11-25

### 🐛 Update-Fenster: „Nicht aktualisiert“ statt fälschlich „zurückgenommen“
- Brach ein Update ab, bevor es irgendetwas geändert hatte (z. B. „von Hand geänderte Dateien“), meldete das Update-Fenster trotzdem
  „Das Update wurde zurückgenommen“ und hakte „Dienst startet neu“ ab – irreführend. Jetzt liest es das Ergebnis des Updates
  (`/api/admin/update-log`) und zeigt **„Nicht aktualisiert – es läuft unverändert die bisherige Version“** mit dem Grund. Nur ein
  echter Rückbau heißt weiter „zurückgenommen“ (mit Grund). N8 Kit 1.4.1, gleich in allen N8-Systemen.

## [1.8.2] – 2026-11-25

### 🛠️ Update: fehlende Programmdateien werden wiederhergestellt statt das Update abzubrechen
- „Update jetzt“ (`scripts/n8-admin.sh update`) brach ab mit „Im Programmverzeichnis wurden Dateien von Hand geändert – nichts
  aktualisiert“, wenn im Programmordner nur Dateien **fehlten** (z. B. Doku, LICENSE, `.github` – etwa nach einer Installation, die
  nicht alles kopiert hat). Jetzt stellt das Update **fehlende** Dateien aus git wieder her (`git checkout -- <Datei>`, im Protokoll:
  „N fehlende Programmdatei(en) aus git wiederhergestellt“) und läuft weiter. Wirklich **geänderte** Dateien sind weiterhin ein
  Grund zum Abbruch – nichts von Hand Geändertes geht verloren.
- Gemeinsames N8 Admin-Kit (`scripts/n8-admin.sh`), gleich in allen N8-Systemen.

## [1.8.1] – 2026-11-25

### 🐛 Behoben: nach jedem Update „Modem“ gelb / Modem scheinbar weg
- **Ursache:** MMDVMHost meldet „Modem geöffnet“ (`Modem`-JSON und die Log-Zeile `MMDVM protocol version …`) nur **einmal beim Start**
  über MQTT – ohne `retain`. Das Update startete DMRGateway, **dann MMDVMHost und erst zuletzt die Weboberfläche** neu. Bis die neue
  Weboberfläche wieder mit MQTT verbunden war, war die Meldung längst vorbei: Der Zustand blieb „unbekannt“, Statuszeile und LED
  **Modem** zeigten gelb bzw. blinkten, obwohl das Modem in Ordnung war. Zusätzlich wurde das Modem bei **jedem** Update unnötig
  zurückgesetzt (kurze Funkpause, laufende Durchgänge abgebrochen).
- **Jetzt holt die Weboberfläche den Zustand selbst nach:** Ist er unbekannt und MMDVMHost läuft, liest sie das Journal genau des
  laufenden MMDVMHost-Prozesses (`journalctl _SYSTEMD_UNIT=mmdvmhost.service _PID=…`) und wertet die letzte Zeile „protocol version“
  (offen, mit Firmware) bzw. „Unable to read the firmware version / Cannot open …“ (Fehler) aus. Außerdem zählt **Betriebsart Idle/DMR**
  und jeder **Funkempfang** als „Modem offen“. Die echte `Modem`-Meldung von MMDVMHost hat immer Vorrang.
- **Update startet den Funk-Teil nur noch bei Bedarf neu:** zuerst die Weboberfläche, **MMDVMHost und DMRGateway nur**, wenn sich
  ihre ini-Dateien, Dienst-Dateien oder Programme geändert haben (Prüfsumme vor/nach dem Einspielen) oder sie nicht laufen. Das
  Update-Protokoll sagt „Funk-Teil unverändert – MMDVMHost und DMRGateway laufen weiter“ bzw. „Funk-Teil neu gestartet“.
- Hinweis: Das Update **auf** 1.8.1 läuft noch mit dem alten Ablauf (startet alles neu); die neue Anzeige erkennt das Modem dann
  trotzdem nach wenigen Sekunden. Ab dem nächsten Update bleibt der Funk-Teil ohne Änderungen einfach an.
- Test `test_modem_state_after_web_restart`; Fehlersuche-Tabelle um „Modem gelb nach einem Update“ ergänzt.

## [1.8.0] – 2026-11-25

### 👥 Benutzer & Zugang wie in HBlink4-FreeRadioID
- **👥 Benutzer**, **🔑 Sitzungen** und **📜 Protokoll** sind jetzt drei eigene Einträge mit der gemeinsamen Ansicht des N8 Kit 1.4
  (Vorlage HBlink4): „＋ Benutzer anlegen“ in einer Zeile, Tabelle mit Kürzel, Rolle (Admin/Betrachter) und letzter Anmeldung,
  **Bearbeiten** mit Anzeigename, Passwort, Rolle, gesperrt und Löschen; Sitzungen mit Rolle, IP, Browser, Ablauf und **Abmelden**.

### 🌐 Neue Rubrik „Netz, Ports & Domains“ – wie in N8 Crosslink
- **🔌 Ports**: Web-Port, DMR-Server-Port (UDP, ausgehend, änderbar) und MQTT (intern) an einer Stelle, mit Hinweis, dass der Hotspot
  keine Portfreigabe im Router braucht. Ein eigenes HTTPS hat der Hotspot nicht (Heimnetz). Neue Adressen `GET/POST /api/admin/ports`.

### 🛡️ Absturz-Wächter: Neustart nach einem Update ist kein „Absturz“
- Beendet sich die Weboberfläche nach einem Update selbst, meldet sie das vorher als geplant (`n8_crash.mark_planned`).

## [1.7.1] – 2026-11-25

### 🐛 Behoben: „Fehler -15“ beim Neustart des eigenen Dienstes (Admin → System → Dienste)
- **Ursache:** Startet man die Weboberfläche über *Dienste* neu (oder stoppt sie), beendet systemd **alle** Prozesse des Dienstes – auch das
  gerade laufende `sudo systemctl …`. Das meldete sich mit Rückgabewert −15 (SIGTERM) zurück, die Oberfläche zeigte „Fehler -15“, obwohl
  der Neustart geklappt hatte; im Ereignisprotokoll stand „restart … – Fehler -15“.
- **Jetzt:** Der eigene Dienst wird erkannt (`/proc/self/cgroup`), die Antwort geht zuerst raus, eine Sekunde später wird der Neustart
  ausgelöst. Die Ansicht zeigt „Die Weboberfläche startet neu – einen Moment …“ und lädt sich von selbst neu, sobald sie wieder antwortet.
  Gemeinsamer Baustein (`n8_admin.py`, `n8-kit.js`), gleich in allen N8-Systemen.

### 🖥️ Ganze Browser-Breite: überall genau wie N8 Crosslink
- **Gleicher Seitenrand** in allen N8-Systemen: 12 px links und rechts, Kopfzeile und Inhalt stehen auf den Pixel genau wie in N8 Crosslink
  (vorher je nach System 12–16 px; `n8-kit.css`).

## [1.7.0] – 2026-11-25

### 💥 Neu: Absturz-Erkennung – jeder Absturz wird mit Ursache und Protokoll festgehalten, gemeldet und der Dienst neu gestartet
Gleiche Grundlage in allen N8-Systemen (N8 Kit 1.3, `scripts/n8-admin.sh`, `n8_crash.py`) – ausgelöst durch häufige Abstürze von N8 Crosslink,
bei denen nicht erkennbar war, welcher Teil schuld ist. Überwacht werden hier: MMDVMHost, DMRGateway, MQTT (mosquitto) und die Weboberfläche (`n8hotspot.service`).
- **Absturz-Wächter (systemd, als root):** jeder Dienst bekommt ein Drop-in `n8-crashwatch-<id>.conf` mit `ExecStopPost=+… crash-hook`.
  Nach **jedem** Ende prüft er, ob es geplant war (Stoppen/Neustart von Hand, Update, Keep-Alive, Herunterfahren); alles andere wird
  festgehalten – **Absturz durch ein Signal**, **Fehlercode**, **systemd-Watchdog**, **Speicher voll (OOM)**, **Zeitüberschreitung**,
  **unerwartetes Ende** – mit den letzten 200 Journal-Zeilen, Coredump-Kurzinfo und Python-Stack. systemd startet den Dienst sofort neu
  (Dienste ohne `Restart=` bekommen `Restart=on-failure`); bleibt er ausgefallen (`failed`), startet ihn der Keep-Alive neu (`reset-failed`,
  höchstens 4× je Stunde). Neustarts durch den Keep-Alive werden mit Grund festgehalten.
- **Welcher Teil war es?** Die Python-Dienste melden selbst: **faulthandler** (Stack aller Threads beim harten Ende, auch beim Watchdog),
  **Hänger-Wächter** (Event-Loop steht > 8 s → Stack und Teil, z. B. „Datenbank ← Live-Daten“), abgestürzte Tasks und Threads.
  Teile: Live-Daten (MQTT) · Kalibrierung · Konfiguration (ini) · ID-Listen · Statistik · Datenbank · Update · Modem-Suche · System · Anmeldung · Einstellungen · Webinterface.
- **⚙️ Admin → 🖥️ System → 💥 Abstürze:** alle Befunde mit Zeit, Art, Teil, Ursache und vollständigem Protokoll zum Aufklappen, Zähler je Teil
  (7 Tage, als Filter) und die überwachten Dienste.
- **Hinweisfenster nach der Anmeldung:** neue Befunde erscheinen direkt nach dem Admin-Login als Fenster („Gelesen“, „Später“, „Alle Abstürze
  ansehen“) und als roter Zähler im Admin-Menü, bis sie als gelesen markiert sind.
- Konsole: `sudo /opt/n8hotspot/scripts/n8-admin.sh crashes`; einrichten von Hand: `sudo /opt/n8hotspot/scripts/n8-admin.sh setup-crashwatch` (macht sonst „Update jetzt“, die
  Berechtigungsprüfung oder spätestens der Keep-Alive). Dateien im Datenordner: `crashes.jsonl`, `crash/<id>.log`.
- Neue Adressen (gleich in allen N8-Systemen): `GET /api/admin/crashes`, `GET /api/admin/crashes/<id>`, `POST /api/admin/crashes/ack`.

## [1.6.4] – 2026-11-25

### 🖥️ Ganze Browser-Breite und dieselbe Menüleiste in allen N8-Systemen
- **Volle Breite:** Seiten, Fußzeile nutzen jetzt die **ganze Breite des Browserfensters** (vorher höchstens 1400–1600 Pixel);
  der Rand passt sich der Fensterbreite an (10–24 Pixel).
- **Einheitliche Menüleiste nach dem Vorbild des ADN-FRN-Servers:** gleiche Höhe (64 px), gleiche Glas-Kachel, Logo 46 px, Titel 19 px mit
  Farbverlauf, Untertitel 12 px, das Hauptmenü als Pille in der Mitte (gleiche Knöpfe, gleiche Hervorhebung der aktiven Seite), rechts Links,
  DE | EN und Anmelden/Benutzer in gleicher Größe, darunter die schmale Statusleiste. Das gilt in HobbyRadioPortal, ADN-FRN-Server,
  HBlink4-FreeRadioID, N8 Hotspot und N8 Crosslink gleich (N8 Kit 1.2 „N8 Frame“, gemeinsam in `n8-kit.css`). Auf dem Handy bleibt die
  jeweilige kompakte Kopfzeile.

## [1.6.3] – 2026-11-25

### 🧭 Baum-Menü: anfangs zugeklappt, überall gleich
- Alle Gruppen des Admin-Menüs sind jetzt **standardmäßig zugeklappt** – offen ist nur die Gruppe der gerade gewählten Seite.
  Eine Gruppe, die du aufklappst, bleibt offen, bis du den Browser-Tab schließt (vorher wurde der Zustand dauerhaft gespeichert).
- Das gilt in allen fünf N8-Systemen gleich: HobbyRadioPortal, ADN-FRN-Server, HBlink4-FreeRadioID, N8 Hotspot und N8 Crosslink
  nutzen denselben Baum aus dem N8 Kit, mit denselben Gruppen in derselben Reihenfolge.
- Status-Punkte im Menü (z. B. ● online) stehen schlank rechts statt als Plakette.

## [1.6.2] – 2026-11-25

### 🧭 Frühere Unter-Menüs im Baum-Menü
- **⚙️ Einstellungen** hat jetzt Zweige im Baum: 📻 Station · 📡 Modem · DMR-Netz · DMR-Betrieb · Dashboard · FreeRadioID.net · Experte.
  Ein Klick auf einen Zweig zeigt nur diesen Abschnitt in voller Breite, „Einstellungen“ selbst zeigt wie bisher alle.
- N8 Kit: Einträge im Baum können Zweige haben (`children`); sie klappen mit ihrem Eintrag auf und zu.

## [1.6.1] – 2026-11-25

### 🐛 Fix: Keep-Alive startete einen gesunden Dienst neu („Antwort ist kein JSON“)
- **Ursache:** Macht die Anwendung HTTPS selbst (Let's Encrypt im Dashboard), leitet Port 80 nur noch auf `https://<domain>/` weiter.
  Der Keep-Alive fragte `http://127.0.0.1/api/n8/health`, bekam die Weiterleitung statt der Antwort, meldete „Antwort ist kein JSON“ –
  und startete deswegen MQTT, MMDVMHost oder DMRGateway alle paar Minuten neu (bis zur Grenze von 4× je Stunde). Die Prüfung der Weboberfläche hielt die
  Weiterleitung dagegen fälschlich für „gesund“.
- **Weiterleitungen werden jetzt verfolgt – aber immer zurück auf 127.0.0.1** (gleiches Schema, gleicher Port, gleicher Pfad). So wird
  stets die Anwendung auf diesem Rechner gefragt, nie die öffentliche Adresse (kein Hairpin-NAT, kein Zertifikatsproblem, und
  `/api/n8/health` bleibt „nur lokal“). Eine Weiterleitung ins Leere zählt nicht mehr als „Weboberfläche antwortet“.
- **„Zustand unbekannt“ führt nie mehr zu einem Neustart.** Startet ein Dienst neu, dann nur, wenn die Anwendung ihn ausdrücklich als
  gestört meldet (oder wenn er nicht läuft / sein Port nichts annimmt). Keine oder eine fremde Antwort von `/api/n8/health` wird mit
  ❔ angezeigt und einmal ins Protokoll geschrieben – ob die Weboberfläche selbst lebt, prüft weiterhin ihre eigene Prüfung.
- Gilt für alle fünf N8-Systeme (gemeinsames `scripts/n8-admin.sh`).

> Auf bestehenden Servern genügt „Update jetzt“; danach den Keep-Alive unter *System → 💓 Keep-Alive* wieder fortsetzen, falls er pausiert ist.

## [1.6.0] – 2026-11-25

### 🧭 Neu: Admin-Menü als Baum – in allen fünf N8-Systemen gleich
- Die Reiterleiste im Adminbereich ist einem **Baum-Menü links** gewichen, wie im HobbyRadioPortal. Alle N8-Systeme
  (HobbyRadioPortal, ADN-FRN-Server, HBlink4-FreeRadioID, N8 Hotspot, N8 Crosslink) nutzen jetzt **dieselben Gruppen in derselben
  Reihenfolge**: 📡 Betrieb · 👥 Benutzer & Zugang · 🎨 Darstellung · 🌐 Netz & Domains · 🖥️ System.
- Gruppen lassen sich auf- und zuklappen (der Zustand wird im Browser gemerkt); auf dem Handy wird das Menü zu einer
  aufklappbaren Leiste „☰ <aktueller Bereich>“.
- Hotspot: Einstellungen, Kalibrierung, Protokolle und Konfigurationsdateien unter **Betrieb**; „🖥️ Hardware & Daten“
  unter **System**.

### 🖥️ Neu: Derselbe Bereich „System“ überall
- **⬆️ Update · 🧩 Dienste · 🔐 Berechtigungen & sudo · 💓 Keep-Alive** sind gemeinsame Ansichten des N8 Kit 1.1.0 und sehen in
  allen N8-Systemen gleich aus – mit denselben Texten, Knöpfen und Adressen (`/api/admin/services`, `/api/admin/perms`,
  `/api/admin/perms/fix`, `/api/admin/keepalive`, `/api/admin/update-log`).
- **Update:** Stand, GitHub, „Jetzt prüfen“, „Update jetzt installieren“ und daneben das **Update-Protokoll** mit dem Ergebnis des
  letzten Updates (erfolgreich / zurückgenommen).
  Darunter die **Update-Einstellungen** des Hotspots (Prüfintervall, automatisch installieren, Stunde, Funkdienste neu starten).
- **Dienste:** Zustand, Autostart-Schalter und Starten · Stoppen · Neu starten – nur, was die sudo-Regeln freigeben.
- **Berechtigungen & sudo:** zeigt zuerst nur, was nicht stimmt; die bestandenen Prüfungen klappen auf. **🛠️ Korrigieren**
  repariert und prüft erneut.
- **Keep-Alive:** Zustand je Dienst, Internet, Heartbeat, Einstellungen und Protokoll.

### 🔓 Update ohne Passwort
- **„Update jetzt installieren“ fragt nicht mehr nach dem Passwort.** Eine Admin-Sitzung mit CSRF-Header genügt; installiert
  wird wie bisher als root mit Prüfung und automatischem Zurücksetzen.

### 📐 Symmetrische Blöcke
- Kacheln einer Reihe sind im Adminbereich jetzt **gleich hoch**, die Knöpfe stehen unten bündig; eine einzelne letzte Kachel
  nimmt die volle Breite ein.

### 🧰 Kleinigkeiten
- N8 Kit: Schriften im Menü und auf den Knöpfen werden jetzt richtig gesetzt (die `font`-Kurzform mit `inherit` war ungültig und
  wurde vom Browser verworfen).

### 💓 Neu: Keep-Alive – hohe Verfügbarkeit ohne Zutun
- **Dienste-Wächter:** Ein systemd-Timer (`n8hotspot-keepalive.timer`) prüft **jede Minute als root**, ob jeder Dienst wirklich arbeitet –
  nicht nur „läuft“, sondern die Weboberfläche antwortet, MQTT läuft, das Modem offen ist und DMRGateway mit dem DMR-Server verbunden ist. Bleibt ein Dienst 3 Minuten krank (oder steht er auf `failed`), wird er neu gestartet,
  **höchstens 4× je Stunde** – danach meldet der Keep-Alive „aufgegeben“ statt endlos neu zu starten.
- **Netz-Wiederverbindung:** Fällt das Internet aus (1.1.1.1, 9.9.9.9 und github.com auf Port 443 nicht erreichbar), startet der
  Keep-Alive **nicht** sinnlos neu. Ist das Netz nach mindestens 60 s wieder da, startet er die Netzdienste einmal neu, damit
  alle Verbindungen sofort wieder stehen (abschaltbar).
- **Externer Ping (Heartbeat):** Optional eine Adresse für Uptime Kuma („Push“) oder Healthchecks.io – jede Minute ein Ping,
  wenn alles gesund ist, sonst die Fehler-Adresse. So merkst du auch, wenn der ganze Server weg ist.
- **Von Hand gestoppt bleibt gestoppt:** Wer einen Dienst im Webinterface stoppt, wird vom Keep-Alive nicht übergangen; erst
  „Starten“ gibt ihn wieder frei. Für Wartungen gibt es **⏸ 1 h pausieren**.
- Neue lokale Adresse `/api/n8/health` (nur von 127.0.0.1, nie über einen Proxy) liefert dem Keep-Alive den echten Zustand.
- Eingerichtet von `install`, `update` und `fix-perms`; `check-perms` prüft den Timer mit.

> Auf bestehenden Servern genügt „Update jetzt“ im Webinterface; der Keep-Alive richtet sich dabei selbst ein.

## [1.5.3] – 2026-11-25

### 🐛 Fix: „sudo verweigert“ und „Installiert vX · ?“ nach dem Umstellen auf das N8 Admin-Kit
- **git `safe.directory`:** Seit der Programmordner root gehört, lehnte git ihn für den Dienst-Benutzer ab („dubious ownership“) –
  das Webinterface sah keinen Commit (`?`) und bot kein „Update jetzt“ an. `fix-perms` trägt den Ordner jetzt systemweit ein
  (`git config --system`), `check-perms` prüft es.
- **Webinterface noch mit NoNewPrivileges gestartet:** Die Unit war korrigiert, der laufende Prozess aber noch alt – sudo wurde
  abgelehnt. `check-perms` prüft jetzt den **laufenden** Prozess (`/proc/<pid>/status`), `fix-perms` startet das Webinterface dann
  nach 5 Sekunden selbst neu (auch wenn „Korrigieren“ im Browser gedrückt wurde).
- Die Meldung „sudo verweigert“ zeigt jetzt auch den Grund (letzte Zeile von sudo).

> Einmal auf der Konsole: `sudo git -c safe.directory=/opt/n8hotspot -C /opt/n8hotspot pull --ff-only && sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms`

## [1.5.2] – 2026-11-25

### 🐛 Fix: `n8-admin.sh fix-perms` brach nach „korrigiere …“ ohne Meldung ab
- Im gemeinsamen N8 Admin-Kit endete die Hilfsfunktion für die Ausschlüsse im Programmordner (`prune_args`) mit dem Status des
  letzten Vergleichs. Unter `set -e` beendete das das ganze Skript – **ohne Fehlermeldung**, direkt nach „korrigiere …“.
  Betroffen waren `fix-perms`, „Korrigieren“ im Webinterface und **jedes Update** (Abbruch nach der Zeile „Version: …“, also vor
  Rechten, sudo, Neustart und Prüfung). Die Funktion gibt jetzt immer 0 zurück; im Test korrigiert `fix-perms` alle Fehler und prüft erneut.
- `n8-admin.conf`: Werte aus der Unit (`grep … | cut`) brechen nicht mehr ab, wenn die Zeile fehlt (z. B. kein eigener Port eingetragen).

> **Auf bestehenden Servern einmalig** (das laufende alte Skript kann sich nicht selbst reparieren):
> `sudo git -c safe.directory=/opt/n8hotspot -C /opt/n8hotspot pull --ff-only && sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms`

## [1.5.1] – 2026-11-25

### 📐 Live-Ansicht symmetrisch
- Funkgerät und **Vocoder & Signal** stehen jetzt als **zwei gleich breite, gleich hohe Blöcke** nebeneinander: links das Funkgerät mit
  RSSI und Sprachqualität darunter, rechts *Vocoder & Signal* im selben Gehäuse-Stil (eigene Kopfleiste wie das Funkgerät).
- Die Diagramme *BER live* und *Letzte Durchgänge* wachsen mit der Höhe mit und zeichnen sich bei jeder Größenänderung neu.
- Zeitschlitz-Zeile enger gesetzt: lange Namen und Talkgroups werden gekürzt statt sich zu überlappen (FRID-Marke, kürzerer BER-Balken).
- Screenshots `live.png`, `radio.png`, `signal.png`, `live-mobile.png` neu.

## [1.5.0] – 2026-11-25

**Der Hotspot sieht aus wie ein Funkgerät – und aktualisiert sich wie die anderen N8schicht-Projekte.**

> **Einmalig nach dem Update von 1.4.x:** `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms` – richtet die neuen sudo-Regeln und
> „Update jetzt“ ein (das erste Update läuft noch über den alten Weg). Danach geht alles im Browser.

### 📻 Live-Ansicht als digitales Funkgerät
- Die Zeitschlitze bilden **einen Block wie ein Funkgerät**: Gehäuse mit **LED-Leiste** und einem **Display** mit beiden Zeitschlitzen.
- **LEDs:** **RX** (grün, pulsiert – ein Funkgerät sendet in den Hotspot), **TX** (rot – der Hotspot sendet, Gespräch aus dem Netz),
  **Modus** (DMR blau, IDLE grau, LOCKOUT gelb blinkend, ERROR/STOPPED rot), **NET** (Anmeldung am DMR-Server) und **MODEM**.
- **Display:** Kopfzeile mit Rufzeichen, Frequenz (bei Duplex RX/TX), Color Code, DMR-Server mit Verbindungsstatus und Uhrzeit;
  je Zeitschlitz eine Zeile mit **▼ RX / ▲ TX**, Avatar, Rufzeichen und FRID, Name und Ort, Talkgroup mit Namen, laufender
  Sprechzeit sowie bei Funk einem **S-Meter** (RSSI, ab S9 gelb) und einem **BER-Balken** (grün < 1 %, gelb bis 3 %, rot darüber).
  Beim Simplex-Hotspot steht TS1 abgedunkelt als *nicht genutzt*. Fußzeile mit Hotspot-ID, Simplex/Duplex, Modem, Standort.
- **Heute** (Gespräche, Sprechzeit, Funk, Netz, Funk-BER) sitzt schlank im Gehäuse; die eigene Karte *Hotspot* entfällt – alles steht im Display.
- Achtung, Farben gedreht: Funk-Durchgänge sind jetzt **grün (RX)**, Netz-Durchgänge **rot (TX)** – aus Sicht des Hotspots wie bei einem Funkgerät.

### 🎚️ Vocoder & Signal (neu)
- **BER live:** die Bitfehlerrate des laufenden Funk-Durchgangs zweimal pro Sekunde als Kurve mit den Bereichen sauber / hörbar / schlecht;
  nach dem Durchgang bleibt sie bis zum nächsten stehen.
- **Letzte Durchgänge:** Balken für die letzten 40 – BER (Funk, farbig) und Paketverlust (Netz, blau), mit Zeit und Rufzeichen beim Überfahren.
- **RSSI (Funk):** Verlauf der Empfangsstärke mit Mittelwert.
- **Sprachqualität heute:** Anteil sauberer/hörbarer/schlechter Funk-Durchgänge, Ø und max. BER, Ø Paketverlust, **AMBE+2-Sprachrahmen**
  über Funk und Netz (50 je Sekunde) und die geschätzt im Netz verlorenen.
- Neue Schnittstelle `GET /api/signal` (Sichtbereich): heute, je Stunde, letzte 40 Durchgänge.
- **Last Heard schlanker:** eine Zeile je Gespräch, Quelle als 📻/🌐 am Rufzeichen, erst 12 Zeilen, **Mehr anzeigen** bis 40.
- Demo: realistischere BER/RSSI (auch schwache Signale), der erste Durchgang nach dem Start kommt über Funk.

### 🧩 Dienste, Berechtigungen & „Update jetzt“ – das N8 Admin-Kit
Derselbe Baustein wie im HobbyRadioPortal, adn-frn-server und HBlink4-FreeRadioID (nach dem Vorbild von N8 Crosslink):
`scripts/n8-admin.sh` (root-Helfer, identisch in allen Repos) + `scripts/n8-admin.conf` (Hotspot-Daten) + `n8hotspot/n8_admin.py`.
- **Admin → System → 🧩 Dienste:** MMDVMHost, DMRGateway, MQTT, Weboberfläche und Update-Auslöser mit Zustand, **Autostart**-Schalter,
  **Neu starten · Starten · Stoppen** (die Weboberfläche nur neu starten).
- **Admin → System → 🔐 Berechtigungen & sudo:** prüfen und **Korrigieren** auf Knopfdruck (prüfen → korrigieren → erneut prüfen) –
  Dienst-Benutzer und Gruppen, Programm root und schreibgeschützt, Daten und Passwörter (Datenbank, ini-Dateien 600), Units,
  „Update jetzt“, sudo (installiert, eingebunden, gültig, aktuell, wirksam) und die **Modem-Schnittstelle** (Zugriff, Linux-/Login-Konsole,
  Bluetooth-UART; über die neuen Kit-Hooks `n8_check_extra`/`n8_fix_extra`).
- **Update jetzt** schreibt nur `data/update.request`; `n8hotspot-update.path` startet das Update **als root**: nur vorspulen (Abbruch bei
  von Hand geänderten Dateien), Pakete, Dienste aus den Vorlagen, ini-Dateien, Rechte und sudo, Neustart, **Prüfung 90 s**, sonst
  **automatisch zurück**. **📜 Update-Protokoll** unter *Admin → Updates*. Automatische Updates nachts laufen genauso.
- **Programmordner gehört jetzt root** (für den Dienst schreibgeschützt), nur `data/` gehört `n8hotspot`.
- sudo: `/etc/sudoers.d/n8hotspot-n8admin` mit exakten Befehlen; die alte `/etc/sudoers.d/n8hotspot` entfernt das erste Update.
- Entfernt: N8 update guard (`n8_update_guard.py`, `n8-update-guard.sh`, `ExecStartPre` in der Unit). `scripts/permissions.sh` und
  `scripts/update.sh` rufen jetzt `n8-admin.sh` auf; `install.sh` richtet alles mit `fix-perms` ein.
- Neue API: `GET /api/admin/services`, `POST /api/admin/services/{unit}/{action}`, `GET /api/admin/perms`, `POST /api/admin/perms/fix`,
  `GET /api/admin/update-log`. `GET /api/admin/permissions` prüft nur noch den Modem-Zugriff der laufenden Weboberfläche.

### 📚 Doku
- [Live & Statistik](docs/de/bedienung.md): *Das Funkgerät* (LEDs, Display), *Vocoder & Signal*, Last Heard; [Updates](docs/de/updates.md):
  Update jetzt über das Kit, *Dienste, Berechtigungen & sudo*, sudo-Befehle; [Technik](docs/de/technik.md) (API, sudo), [Sicherheit](docs/de/sicherheit.md),
  [Fehlersuche](docs/de/fehlersuche.md), [Adminbereich](docs/de/adminbereich.md), [Installation](docs/de/installation.md), README.
- Screenshots neu: `live.png`, `live-mobile.png`, `radio.png`, `signal.png`, `admin-system.png`, `admin-updates.png`; `on-air.png` und `permissions.png` entfernt.

### 🧪 Tests
- 38 Tests grün, neu: Kit-Endpunkte (Dienste, Rechte, Update-Protokoll), Signal-Statistik, Funkgerät-Ansicht, Kit identisch in allen Repos.

## [1.4.2] – 2026-11-24

### 🎨 Eine Designsprache mit dem HobbyRadioPortal
Der N8 Hotspot bleibt **eigenständig** (eigenes Image, eigene Weboberfläche, kein Plugin im Portal), spricht aber jetzt
dieselbe Designsprache wie das neue [HobbyRadioPortal](https://github.com/dhartmann1979/HobbyRadioPortal):
- **N8 Look 1.0** (`static/n8-look.css`) – dieselbe Datei wie im Portal (`portal/static/vendor/n8-look.css`). Sie liegt über N8 Theme 2 und gleicht die Feinheiten an:
  - der Hintergrund des Themes läuft über die ganze Seitenlänge (vorher endete der Farbverlauf nach einer Bildschirmhöhe),
  - die Kennzahl-Kacheln unter **Heute** leuchten unten rechts in eigener Farbe (Gespräche blau, Sprechzeit grün, Funk orange, Netz violett, BER rot) wie die Kacheln im Portal,
  - Abschnittsüberschriften klein, gesperrt und in Großbuchstaben wie im Portal,
  - die **Fußzeile** ist eine Glaskarte mit dem N8-Icon.
- Im Portal erscheint der Hotspot (abschaltbar) nur als Verweis mit Erreichbarkeitsprüfung – siehe Plugin `hotspot` im Portal.
- Doku: Screenshot **Live** neu, neuer Screenshot der Fußzeile (`docs/images/footer.png`), Abschnitt „Aussehen“ in der Bedienung ergänzt.

## [1.4.1] – 2026-11-24

### 🌐 N8 Kit 1.0.1
- Absätze, die im Quelltext über mehrere Zeilen gehen, werden beim Umschalten **DE | EN** als Ganzes übersetzt (vorher Zeile für Zeile,
  deshalb blieben längere Hilfetexte manchmal in der Originalsprache). `n8-kit.js` ist wieder in allen vier N8schicht-Projekten gleich
  (HBlink4-FreeRadioID 1.6.0, adn-frn-server, N8-HotSpot, N8 Crosslink).

## [1.4.0] – 2026-11-24

Sprache **DE | EN**, Updates mit Fortschritt und Rollback und strengere Sicherheits-Header – mit dem **N8 Kit**, das jetzt in N8-HotSpot,
HBlink4-FreeRadioID, adn-frn-server und N8 Crosslink gleich ist. Ausführlich: [docs/de/sicherheit.md](docs/de/sicherheit.md).

### 🌐 Sprache DE | EN
- Umschalter **DE | EN** in der Kopfzeile zwischen 🔗 Links und Anmeldung, **Standard Deutsch**. Umschalten ohne Neuladen; die Wahl gilt
  per Cookie (`n8_lang`) für alle N8schicht-Oberflächen auf dem Gerät. `?lang=en` für Links.
- Deutsche Texte für Kopfzeile, Statusleiste, Live, Statistik, Talkgroups und den ganzen Adminbereich (Settings mit Modem, DMR-Betrieb,
  Server, ID-Liste, FreeRadioID, Experte; Kalibrierung; Benutzer; Aussehen; Links; System; Updates mit Berechtigungen; Protokolle;
  Konfigurationsdateien; Sitzungen) in `static/i18n-app.js`.

### ⬆️ Updates wie in N8 Crosslink
- **Hinweis** unter der Statusleiste im N8-Kit-Stil: *Update verfügbar: alt → neu* mit **Was ist neu?**, **Jetzt aktualisieren**,
  **Details**, **Später** (einen Tag). Ersetzt den blauen Balken mit *Show*.
- **Admin → Updates → ⬆️ Updates**: gleiche Kachel wie in den anderen Projekten (installiert, GitHub, zuletzt geprüft, automatische Prüfung,
  letztes Update, Quelle, Neuerungen). Die Update-Einstellungen und die Berechtigungen bleiben daneben.
- **Fortschritt:** Fenster mit Neuerungen, Ablauf und Passwortabfrage, danach *geladen und eingespielt → Dienst startet neu →
  Weboberfläche wird geprüft*; ein falsches Passwort lässt das Fenster offen. Fehlgeschlagene Teilschritte erscheinen als Hinweis.
- **Rollback:** Vor dem Neustart wird der alte Stand gemerkt (`data/update.pending`), auch bei automatischen Updates. Die neue Version
  prüft ihre Weboberfläche; antwortet sie nicht, setzt `scripts/n8-update-guard.sh` (neu als `ExecStartPre` in `n8hotspot.service`)
  nach drei Starts auf den alten Commit zurück. Ergebnis unter *Letztes Update*. `permissions.sh` (von `update.sh` aufgerufen) erneuert
  die Unit.

### 🔐 Sicherheit
- Neue Header: `Content-Security-Policy`, `Strict-Transport-Security` über HTTPS (auch hinter einem Proxy), `Permissions-Policy`,
  `Cross-Origin-Opener-Policy`/`-Resource-Policy`; kein `server: uvicorn` mehr. Die API-Doku war schon aus; zum Entwickeln `N8_API_DOCS=1`.
- Doku mit Beispielen für **Caddy** und **nginx** als Reverse-Proxy.

### 🧪 Tests
- `tests/test_security.py`: API-Doku aus, Header, HSTS hinter Proxy, kein `server`-Header, Rollback nach drei Starts, Bestätigung nach
  erfolgreichem Start, Unit mit Guard, Kit-Dateien eingebunden.

## [1.3.0] – 2026-11-22

Neue Kopfzeile: statt zwei Leisten (Status-Chips oben, Reiter darunter) gibt es jetzt **ein Menü** und darunter eine schmale
**Statusleiste** – im gleichen Aufbau wie bei HBlink4-FreeRadioID und frn_adn.

### 🧭 Ein Menü in der Kopfzeile
- Die Reiter **🎙️ Live · 📈 Statistics · 🗂️ Talkgroups** sitzen jetzt in der Kopfzeile zwischen Logo/Titel und den Knöpfen rechts.
  Die Kopfzeile bleibt beim Scrollen stehen, die Ansicht wechselst du also von überall.
- **⚙️ Admin** ist nach dem Login (Rolle Admin) ein eigener Menüpunkt, gestrichelt umrandet, statt im Benutzermenü versteckt.
- **🔐 Login** steht ganz rechts. Angemeldet zeigt der Platz deinen **👤 Namen** (Klick öffnet *My account*) und daneben **⏻ Abmelden**.
  Das Aufklappmenü unter dem Namen entfällt.
- Logo und Titel sind etwas kompakter (44 px), der Untertitel wird bei Platzmangel gekürzt statt umzubrechen.
- Unter 1180 px rutschen die Reiter in eine zweite Zeile über die volle Breite; am Smartphone mit kurzen Namen (*Stats*, *TGs*),
  ohne Untertitel, Links und Benutzer als Symbole.

### 🟢 Statusleiste unter dem Menü
- Neue, nur 22 px hohe Leiste direkt unter der Kopfzeile, bewusst kleiner als das Menü: **Live data**, **Modem**, **DMR-Server**
  (Name des Netzes) und rechts der **Modus** (💤 Idle / 📡 DMR / ⏸ Stopped).
- Der Zustand steht als farbiger Punkt davor (grün ok, gelb wartet, rot Fehler, blau aktiv, grau aus); die Texte sind kurz und ohne ✓/✕,
  z. B. *Modem not found*, *N8schicht connecting*, *N8schicht: password wrong*, *Live data offline*.
- Am Smartphone bleibt sie einstellig; die bisherigen Statuspunkte in der Kopfzeile entfallen.

### 🛠️ Technik
- Neue gemeinsame Datei `static/n8-header.css` (identisch mit frn_adn): `.n8-topbar`, `.n8-strip`, `.n8-ss` mit den Punkt-Klassen
  `ok / warn / bad / info / idle / plain`, `.n8-user`, `.n8-logout`, `.n8-menu-admin`, helles Theme und Smartphone-Regeln.
- `userMenu()` entfällt; `renderUser()` baut Name + ⏻, `renderChips()` schreibt in die Statusleiste. Die Element-IDs
  (`chipLive`, `chipModem`, `chipNet`, `chipMode`, `mainTabs`, `tabAdminBtn`) sind gleich geblieben.

### 📚 Doku
- *Live & Statistik*: neuer Abschnitt **Kopfzeile und Statusleiste** mit den Screenshots `header-desktop.png` / `header-mobile.png`.
- Alle Screenshots mit Kopfzeile neu: Live, Statistik, Talkgroups (Desktop und Smartphone) und alle Admin-Seiten.
- Installation und Adminbereich verweisen auf Statusleiste bzw. den Namen oben rechts statt auf das alte Menü.

## [1.2.1] – 2026-11-22

- Website-Site-Icons werden täglich um Mitternacht neu geladen; unter **Admin → Links** gibt es **Refresh site icons now** für einen sofortigen Neuabruf.
- Automatische GitHub-Updateprüfungen laufen zu vollen Stunden.

## [1.2.0] – 2026-11-22

Der Modem-Scan funktioniert wieder zuverlässig, und N8-Hotspot prüft und repariert jetzt seine Berechtigungen – bei jedem Update.

### 🔍 Modem-Scan
- **Stop MMDVMHost & scan:** Hält MMDVMHost eine Schnittstelle offen, wurde sie bisher nur „in use“ gemeldet – hing MMDVMHost am
  falschen Port, fand der Scan das Modem nie. Jetzt hält ein Knopf MMDVMHost für ein paar Sekunden an, fragt alle Schnittstellen
  direkt und startet MMDVMHost danach wieder (nicht während einer Kalibrierung; steht im Protokoll).
- Darf die Weboberfläche eine Schnittstelle nicht öffnen, zeigt der Scan oben den Grund und den Befehl zum Reparieren.
- **Warum der Scan scheitern konnte:** (1) MMDVMHost hält die Modem-Schnittstelle offen – der Scan fasst sie nicht an, und hängt
  MMDVMHost am falschen Port, meldet niemand ein Modem; (2) der Weboberfläche fehlt die Gruppe `dialout` (ältere Installation, Gruppe
  nachträglich gesetzt, Dienst nicht neu gestartet) – dann ist jede Schnittstelle *no permission*; (3) eine Login-Konsole belegt den UART.
  Für (1) gibt es den neuen Knopf, (2) und (3) prüft und repariert die neue Berechtigungsprüfung. `n8hotspot.service` hat die
  Gruppe jetzt zusätzlich fest eingetragen (`SupplementaryGroups=dialout`, wie MMDVMHost).

### 🔐 Berechtigungen
- Neue Kachel **Admin → Updates → 🔐 Permissions** (auch `GET /api/admin/permissions`): Gruppe `dialout`, Zugriff auf jede
  Modem-Schnittstelle, Linux-Konsole auf dem UART, Bluetooth/Mini-UART am Pi, sudo-Regel für Neustarts, Schreibrechte für
  Programmordner und Python-Umgebung – jeweils mit Grund und Lösung.
- Neues Skript **`scripts/permissions.sh`** (root): prüft (`--check`) und repariert Gruppen, systemd-Dienste (Port bleibt erhalten),
  sudo-Regel, Besitzer des Programmordners, Login-Konsole auf der Modem-Schnittstelle und die Kernel-Konsole am Pi.
- **`scripts/update.sh` ruft es bei jedem Update auf**, `install.sh` ebenso. Nach einem Update im Browser wird die Prüfung
  angezeigt; ändern sich Dienst-Dateien oder fehlt etwas, nennt der Update-Dialog den einmaligen Befehl.
- `update.sh` ist gegen das Ersetzen während des Laufs geschützt (bash liest das Skript jetzt vollständig vor dem `git pull`).

### Doku
- Adminbereich (Modem-Scan), Updates (neuer Abschnitt *Berechtigungen*), Fehlersuche, Technik (API); neue Screenshots.

## [1.1.0] – 2026-11-22

Updates direkt im Browser, frei einstellbare Farben und ein Link-Menü – N8-Hotspot bekommt damit denselben Adminbereich
wie das Dashboard von [HBlink4-FreeRadioID](https://github.com/dhartmann1979/HBlink4-FreeRadioID).

### ⬆️ Updates im Browser
- **Neuer Tab Admin → Updates.** Zeigt die installierte Version (Nummer und Commit), den Stand auf GitHub,
  die Änderungen der neuen Version aus dieser Datei und die Quelle des Updates.
- **Stündliche Prüfung:** N8-Hotspot fragt einmal pro Stunde bei GitHub nach (einstellbar 1–168 Stunden, abschaltbar).
  Es werden keine Daten über den Hotspot übertragen, nur die öffentliche Commit-Liste gelesen.
- **Hinweis für Admins:** Gibt es eine neue Version, steht oben ein blauer Balken „Version x.y.z is available“ mit **Show**.
- **Update now:** installiert genau die angezeigte Version. Zur Sicherheit wird das eigene Passwort noch einmal abgefragt
  (mit derselben Sperre nach Fehlversuchen wie beim Login). Danach läuft alles von selbst:
  1. `git fetch` + Fast-Forward auf den gezeigten Commit (nie ein fremder Server, keine Git-Hooks, keine lokalen Änderungen überschrieben)
  2. Python-Pakete neu, wenn sich `requirements.txt` geändert hat
  3. `MMDVM-Host.ini` und `DMRGateway.ini` neu schreiben, **MMDVMHost und DMRGateway neu starten** (abschaltbar)
  4. **Weboberfläche neu starten** – die Seite lädt sich danach von selbst neu
- **Automatische Updates (optional):** auf Wunsch installiert der Hotspot neue Versionen selbst, in einer frei wählbaren
  Stunde (Vorgabe 04:00) und nur, wenn gerade niemand sendet und keine Kalibrierung läuft.
- Die Dienste werden über die bestehende sudo-Regel aus `install.sh` neu gestartet; es ist **keine Änderung an `/etc/sudoers`** nötig.
- Jedes Update steht im Protokoll (*Sessions & log*) mit Benutzer und Commit-Bereich.

### 🎨 Aussehen (N8 Theme)
- **Neuer Tab Admin → Appearance** mit derselben Farb-Engine wie HBlink4-FreeRadioID und der FRN-Weboberfläche.
- **7 Farbprofile:** N8 Night (Vorgabe), Ocean, Aurora, Ember, Violet, Graphite und das helle **Daylight**.
- **Jede Farbe frei wählbar:** Akzent, Akzent 2, Hintergrund, drei Leuchtfarben, Text und Kartentönung.
  Dazu Regler für Hintergrund-Leuchten, Kartenhelligkeit, Rundung und Glas-Unschärfe.
- **Live-Vorschau** mit Kontrollanzeige: warnt, wenn Text auf dem Hintergrund schlecht lesbar ist (Kontrast < 4,5 : 1).
- **Export / Import:** Farbschema als JSON kopieren und in einem anderen N8-Dashboard einfügen – sieht überall gleich aus.
- Heller Modus für alle Bereiche (Live, Statistik, Talkgroups, Admin, Dialoge).

### 🔗 Link-Menü
- **Neuer Tab Admin → Links:** eigene Links (Name, Adresse, Emoji, neuer Tab) für ein Menü oben rechts, für alle Besucher sichtbar.
- **Site-Icons:** Der Hotspot holt das Favicon der verlinkten Seite einmal, speichert es in seiner SQLite-Datenbank
  und zeigt es im Menü. Ohne Internet bleibt das Emoji stehen. Nur öffentliche Adressen werden abgefragt (Schutz gegen SSRF),
  SVG-Icons werden auf Skripte geprüft.
- Ab Werk: DMR Die N8schicht und FreeRadioID.net.

### 📱 Darstellung
- **Kopfzeile am Handy kompakter:** Live-Daten und Modem sind zwei Statuspunkte, Links und Benutzer nur noch Symbole.
- **Admin-Tabs am Handy** in einer wischbaren Zeile, der aktive Tab rückt automatisch ins Bild.
- **Neue Fußzeile** mit © Die N8schicht, Version, Commit und Datum.

### Technik
- Neue Module `n8hotspot/updater.py`, `n8hotspot/uiconfig.py`, `n8hotspot/n8theme.py`, `n8hotspot/siteicons.py`.
- Neue API: `GET /api/admin/update`, `POST /api/admin/update/install`, `GET/POST /api/admin/ui…`, `GET /api/link-icon/{key}`;
  `/api/info` liefert zusätzlich `theme`, `links` und `build`.
- Version steht in der Datei `VERSION`; GitHub erzeugt Tag und Release automatisch aus dieser Datei (`.github/workflows/release.yml`).
- 6 neue Tests (Links, Update-Einstellungen, Passwortabfrage, Icon-Cache, Theme), insgesamt 27.

## [1.0.0] – 2026-11-19

Erste Ausgabe von N8-Hotspot: MMDVMHost- und DMRGateway-Weboberfläche im Design von DMR Die N8schicht.

- Live-Ansicht mit ON AIR, Zeitschlitzen, Hotspot-Daten und Last Heard (RF und Netz, BER, RSSI)
- Statistik (heute, 24 h, 7 und 30 Tage), Talkgroup-Verzeichnis mit der N8schicht-Liste
- FreeRadioID.net: Avatare, FRID-Kennzeichen, Profile und DMR-ID-Datenbank
- Kalibrierung mit MMDVMCal im Browser, Modem-Suche für alle seriellen Schnittstellen
- Adminbereich: Einstellungen, Benutzer (Admin/Viewer), System und Dienste, Logs, Konfigurationsdateien, Sitzungen und Protokoll
- Geführte Einrichtung (`setup.sh`), Installation ohne Fragen (`install.sh`) und eigenes DietPi-Image (`build-image.sh`)
