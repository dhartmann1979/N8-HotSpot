<p align="center">
  <img src="docs/images/n8-hotspot-banner.png" alt="N8-Hotspot – DMR Die N8schicht" width="100%">
</p>

<p align="center">
  <b>Eigener DMR-Hotspot mit eigenem Funkdienst, eigener Modem-Firmware und einer Weboberfläche im Design von DMR Die N8schicht</b><br>
  Fertiges Image auf Basis von DietPi · Live-Ansicht · Statistiken · Kalibrierung live · Firmware-Update im Browser · GPS &amp; D-APRS · alles in Python und SQLite<br>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/github/v/release/dhartmann1979/N8-HotSpot?label=Version&color=5ac8fa" alt="Version"></a>
</p>

<p align="center">
  <a href="#schnellstart">Schnellstart</a> ·
  🌍 <a href="docs/anleitung/README.md"><b>Schritt für Schritt</b> (9 Sprachen)</a> · 
  <a href="docs/de/installation.md">Installation &amp; Image</a> ·
  <a href="docs/de/bedienung.md">Live &amp; Statistik</a> ·
  <a href="docs/de/adminbereich.md">Adminbereich</a> ·
  <a href="docs/de/updates.md">Updates</a> ·
  <a href="docs/de/update-2.0.md"><b>Umstieg auf 2.0</b></a> ·
  <a href="docs/de/cps-funkbetrieb.md">CPS &amp; Funkbetrieb</a> ·
  <a href="docs/de/kalibrierung.md">Kalibrierung</a> ·
  <a href="docs/de/firmware.md">Modem-Firmware</a> ·
  <a href="docs/de/gps-aprs.md">GPS &amp; D-APRS</a> ·
  <a href="docs/de/freeradioid.md">FreeRadioID</a> ·
  <a href="docs/de/technik.md">Technik</a> ·
  <a href="docs/de/fehlersuche.md">Fehlersuche</a> ·
  <a href="docs/de/sicherheit.md">Sicherheit</a> ·
  <a href="docs/de/impressum-datenschutz.md">Impressum &amp; Datenschutz</a>
</p>

---

<table align="center"><tr><td align="center">
<a href="docs/de/imagebuilder.md"><img src="docs/images/imagebuilder/logo.png" alt="N8 Image-Builder" width="520"></a><br>
<b>💿 N8 Image-Builder – die App für dein Hotspot-Image</b><br>
Board und Modem wählen, WLAN und Rufzeichen eintragen, <b>Image bauen</b>, flashen. Raspberry Pi und gut 80 weitere DietPi-Boards.<br><br>
<p align="center">
  <a href="https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-Windows-x64.zip"><img alt="Windows herunterladen" src="https://img.shields.io/badge/Windows-herunterladen-0a84ff?style=for-the-badge"></a>
  <a href="https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-macOS.zip"><img alt="macOS herunterladen" src="https://img.shields.io/badge/macOS-herunterladen-5e5ce6?style=for-the-badge&logo=apple&logoColor=white"></a>
  <a href="https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-Linux-x64.tar.gz"><img alt="Linux herunterladen" src="https://img.shields.io/badge/Linux-herunterladen-30d158?style=for-the-badge&logo=linux&logoColor=white"></a>
</p>
<a href="docs/de/imagebuilder.md">📖 Anleitung mit Bildern</a>
</td></tr></table>

---

## Was ist das?

**N8-Hotspot** macht aus einem Raspberry Pi mit MMDVM-Board einen DMR-Hotspot, ähnlich wie Pi-Star oder WPSD, aber schlanker und im Look des [N8schicht-Dashboards](https://github.com/dhartmann1979/HBlink4-FreeRadioID). Ab Werk verbindet er sich mit **dmr.die-n8schicht.de**.

**Neu in 2.0:** Der Funkdienst **n8radio** ersetzt MMDVMHost, DMRGateway und MQTT. Er spricht direkt mit dem Modem und dem DMR-Server, misst die BER selbst und stellt die Frequenz ohne Neustart um. Dazu kommen die eigene Modem-Firmware **N8-DMR-Modem** (Simplex und Duplex), GPS mit **D-APRS** und eine Kalibrierung mit automatischer Suche. Ein Hotspot mit 1.x wird ganz normal aktualisiert und kann danach aufgeräumt werden: [Umstieg auf 2.0](docs/de/update-2.0.md).

| | |
|---|---|
| 📻 **Live wie ein Funkgerät** | Ein Block wie ein digitales Funkgerät: **LEDs** für RX, TX, Modus, Netz und Modem, ein **Display mit beiden Zeitschlitzen** (Rufzeichen, Talkgroup, Sprechzeit, S-Meter, BER-Balken) und die Bilanz des Tages. Dazu schlankes Last Heard. |
| 🖥️ **Dashboard wie im N8 Client** (3.0) | Drei Spalten: **Stationen** mit TG-Chips · **Funkgerät** · **Ereignisse** wie im Chat. **7 Designs** (N8 Nacht, Bernstein-LCD, Grün-LCD, OLED, Feldfunk, Arktis, Röhre & Holz), **4 Anzeigen** (BER live, S-Meter, Wasserfall, RSSI-Oszilloskop), **3 Anordnungen**, eigene Ansicht für Tablet und Handy ([mehr](docs/de/bedienung.md#-das-live-dashboard-seit-300)) |
| 📟 **CPS & Funkbetrieb** (3.6) | Umschalten **Amateurfunk ↔ PMR446** (DMR446-Kanäle 1–16, Simplex, max. 500 mW – auch im Funkdienst durchgesetzt), Band- und Frequenzpläne (DARC, eigene CSV/CHIRP), **RepeaterMap-Import** mit Warnung bei belegter Frequenz, **Profile** als `.n8cps` sichern, laden (mit Vorschau) und im Image-Builder voreinstellen ([mehr](docs/de/cps-funkbetrieb.md)) |
| 📶 **WLAN im Browser** (3.4) | Netze suchen, mit Passwort verbinden, WLAN-Profile ordnen, feste IP-Adresse und Ländercode – aus dem N8 Gateway übernommen. Jede Änderung wird geprüft, ohne Verbindung geht der Hotspot **von selbst zurück** ([mehr](docs/de/adminbereich.md#-wlan-seit-340)) |
| 🔒 **HTTPS** (3.0) | Weboberfläche verschlüsselt mit eigenem Zertifikat (Fingerabdruck zum Prüfen) oder eigenem PEM-Zertifikat, „Nur HTTPS“ abschaltbar; Live-Daten über `wss://` ([mehr](docs/de/adminbereich.md#-https-seit-300)) |
| 🎚️ **Vocoder & Signal** | **BER live** des laufenden Funk-Durchgangs, BER/Paketverlust der letzten 40 Durchgänge, RSSI-Verlauf, Sprachqualität des Tages (sauber/hörbar/schlecht) und die AMBE+2-Sprachrahmen über Funk und Netz |
| 🛡️ **FreeRadioID.net** | **Avatare**, **FRID**-Kennzeichen, Profile und die **DMR-ID-Datenbank** direkt aus der FreeRadioID-API; Stationsansicht per Klick auf ein Rufzeichen |
| 🗂️ **Talkgroups** | rund 1.400 Talkgroup-Namen aus der [N8schicht-Liste](https://github.com/dhartmann1979/n8schicht/blob/main/talkgroup_ids.json) überall in der Oberfläche, eigener Tab mit Suche und „hier gehört“ |
| ⚖️ **Impressum & Datenschutz** | `/impressum` und `/datenschutz`, in jeder Fußzeile verlinkt; im Adminpanel unter 🎨 Darstellung pflegbar (Vorlage oder eigener Text), Hinweisbalken solange nicht bestätigt – [Anleitung](docs/de/impressum-datenschutz.md) |
| 📰 **Portal-Widget** | Live-Daten als Widget am Rand der Portal-Seite eines adn-frn-server **im lokalen Netz** – verschlüsselt mit dem Sync-Schlüssel ([mehr](docs/de/adminbereich.md)) |
| 🔍 **Modem finden** | Scan aller seriellen Schnittstellen mit MMDVM-Abfrage, Erklärung der Ports, Übernahme per Klick |
| 📈 **Statistiken** | Talkgroups, Sprechzeit, RF und Netz, aktivste Stationen; heute, 24 h, 7 oder 30 Tage, als Diagramm und Tabelle |
| 📡 **Funkdienst n8radio** | DMR-Client Simplex und Duplex, beide Zeitschlitze, alle Talkgroups und Einzelrufe, HomeBrew-Anmeldung mit FreeRadioID-Login, Talker Alias, CW-ID; eigener abgeschotteter Dienst ohne Root-Rechte |
| 🎛️ **Kalibrierung live** | BER aus der FEC jedes Sprach-Bursts, 4 × pro Sekunde, Offset per Knopf oder Regler ohne Neustart, **automatische Suche** mit Messkurve, TX-Testsignal mit Zeitlimit |
| 📟 **N8-DMR-Modem** | eigene Firmware für STM32/ADF7021-Boards (Fork von MMDVM_HS): 40 % kleiner, stabilere Puffer, genauere Frequenz, Watchdog, Diagnose; **im Browser schreiben** mit Prüfung vor und nach dem Schreiben |
| 🛰️ **GPS & D-APRS** | Position fest, über gpsd oder einen NMEA-Empfänger, SmartBeaconing; GPS-Positionen der Funkgeräte gehen mit ihrem Rufzeichen ins APRS-IS |
| ⚙️ **Adminbereich** | Station, Modem, Frequenzen, DMR-Server, Zeitschlitze, Expertenzeilen. Dazu Benutzer, Logs, System-Infos, Neustart. |
| 🧩 **Dienste & Berechtigungen** | schlanke Dienste-Liste (Autostart an/aus, Starten, Stoppen, Neu starten) und **Berechtigungen & sudo prüfen und korrigieren** auf Knopfdruck – das gemeinsame **N8 Admin-Kit** wie im adn-frn-server, HBlink4 und N8 Crosslink |
| ⬆️ **Update prüfen · Update jetzt** | Prüfung zu jeder vollen Stunde auf GitHub, Hinweis für Admins, **Update jetzt** mit Passwortabfrage: läuft als root (N8 Admin-Kit) – nur vorspulen, Pakete, Dienste, ini-Dateien, Rechte und sudo, Neustart, Prüfung; antwortet die Weboberfläche nicht, automatisch zurück. Update-Protokoll im Browser, auf Wunsch automatisch nachts |
| 🌐 **Deutsch / Englisch** | Umschalter **DE \| EN** in der Kopfzeile, Standard Deutsch; gilt für alle N8schicht-Oberflächen auf dem Gerät |
| 🎨 **Eigene Farben** | N8 Theme wie im HBlink4-Dashboard: 7 Profile (auch hell), jede Farbe frei wählbar, Export/Import zwischen allen N8-Dashboards |
| 🧭 **Ein Menü + Statusleiste** | Kopfzeile mit Logo, Reitern, Links und Login ganz rechts (ohne Aufklappmenü, **⚙️ Admin** nach dem Login als Menüpunkt); darunter eine schmale Statusleiste für Live-Daten, Modem, DMR-Server und Modus |
| 🔗 **Link-Menü** | eigene Links oben rechts, mit den Favicons der verlinkten Seiten (im Hotspot zwischengespeichert) |
| 👁️ **Sichtbereich** | Die Live-Ansicht ist öffentlich (abschaltbar). Benutzer der Rolle *Viewer* sehen alles, ändern aber nichts. |
| 🔐 **Standard-Login** | `n8schicht` / `n8schicht`. Bis zur Änderung im Adminbereich erscheint eine deutliche Warnung. |
| 🗄️ **SQLite + Python** | Einstellungen, Benutzer, Gespräche und ID-Liste liegen in einer Datenbank; daraus entsteht die Konfiguration des Funkdienstes. Nichts wird mehr kompiliert. |
| 🧭 **Geführte Einrichtung** | `scripts/setup.sh` fragt Station, Modem, Frequenz, Server, Passwort und FreeRadioID ab, prüft die DMR-ID live bei FreeRadioID und installiert alles |
| 💿 **N8 Image-Builder** | Desktop-App für **Linux, Windows und macOS**: Board (Raspberry Pi und 80 weitere DietPi-Boards) und Modem wählen, WLAN und Hotspot-Daten eingeben, fertiges Image bauen und **direkt auf die SD-Karte schreiben und prüfen**. Der erste Start richtet danach alles selbst ein – ohne SSH. [Anleitung](docs/de/imagebuilder.md) |
| 🥧 **DietPi-Image** | `scripts/build-image.sh` baut ein Image mit WLAN, Passwort und auf Wunsch fertigen Hotspot-Einstellungen. Der Pi installiert sich beim ersten Start selbst. |

<p align="center">
  <img src="docs/images/live.png" alt="Live-Ansicht" width="72%">
  &nbsp;
  <img src="docs/images/live-mobile.png" alt="Live-Ansicht am Smartphone" width="22%">
</p>

## Schnellstart

**Variante A – N8 Image-Builder (am einfachsten).** Die App laden
([Windows](https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-Windows-x64.zip) · [macOS](https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-macOS.zip) · [Linux](https://github.com/dhartmann1979/N8-HotSpot/releases/latest/download/N8-Image-Builder-Linux-x64.tar.gz)), Board und Modem wählen, **Image bauen**,
**auf SD-Karte schreiben** (gleich in der App), Karte in den Pi – der Rest läuft von selbst, dann im Browser mit **n8schicht / n8schicht** weiter. ➡️ **[Anleitung mit Bildern](docs/de/imagebuilder.md)**

<p align="center"><img src="docs/images/imagebuilder/01-board.png" alt="N8 Image-Builder" width="72%"></p>

**Variante A2 – Image per Skript.** Auf einem Linux-PC:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/build-image.sh
```

Das Image auf eine microSD flashen und den Pi starten. Nach 20–40 Minuten ist der Hotspot unter **http://n8-hotspot.local** erreichbar.

**Variante B – geführt auf einem laufenden Pi** (DietPi, Raspberry Pi OS, Debian):

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot && cd N8-HotSpot
sudo ./scripts/setup.sh
```

Ohne vorher eingetragene Hotspot-Einstellungen geht es im Browser weiter: **Login** `n8schicht` / `n8schicht` → eigenes Passwort setzen → **Admin → Settings**. Dort Rufzeichen, DMR-ID, Frequenz und FreeRadioID-Passwort eintragen, dann **Save** und **Restart now**.

<p align="center">
  <img src="docs/images/build-image.png" alt="Image bauen" width="49%">
  <img src="docs/images/setup-1.png" alt="Geführte Einrichtung" width="49%">
</p>

➡️ Ausführlich: **[Installation & Image](docs/de/installation.md)** · 🌍 **[Schritt für Schritt (9 Sprachen)](docs/anleitung/README.md)**

## So sieht es aus

<p align="center"><img src="docs/images/dash-designs.png" alt="Sieben Designs des Funkgeräts" width="80%"><br><b>🎨 Sieben Designs</b> des Funkgeräts – wie im N8 Client</p>

<table>
<tr>
<td width="50%"><img src="docs/images/dash-displays.png" alt="Vier Anzeigen"><br><b>📈 Vier Anzeigen</b>: BER live, S-Meter, Wasserfall beider Zeitschlitze, RSSI-Oszilloskop.</td>
<td width="50%"><img src="docs/images/admin-tls.png" alt="HTTPS"><br><b>🔒 HTTPS</b>: eigenes Zertifikat, Fingerabdruck, „Nur HTTPS“, Übersicht der Verschlüsselung.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/stats.png" alt="Statistik"><br><b>📈 Statistik</b>: Top-Talkgroups, Verlauf nach Talkgroup oder RF/Netz, aktivste Stationen.</td>
<td width="50%"><img src="docs/images/admin-cal.png" alt="Kalibrierung"><br><b>🎛️ Kalibrierung</b>: BER live, automatische Suche, Offset ohne Neustart.</td>
</tr>
<tr>
<td><img src="docs/images/admin-firmware.png" alt="Modem-Firmware"><br><b>📟 Modem-Firmware</b>: passende Variante erkannt, Schreiben mit Fortschritt.</td>
<td><img src="docs/images/cal-sweep.png" alt="Automatische Suche"><br><b>🔎 Automatische Suche</b>: grob, dann fein, Ergebnis in der Mitte des besten Bereichs.</td>
</tr>
<tr>
<td><img src="docs/images/station.png" alt="Stationsansicht"><br><b>🛡️ Stationsansicht</b>: Avatar und Profil von FreeRadioID.net, Gespräche und Talkgroups.</td>
<td><img src="docs/images/admin-settings.png" alt="Einstellungen"><br><b>⚙️ Einstellungen</b>: Station, Modem, DMR-Server, DMR-Modus, Dashboard, Experte.</td>
</tr>
<tr>
<td><img src="docs/images/talkgroups.png" alt="Talkgroups"><br><b>🗂️ Talkgroups</b>: Verzeichnis mit Suche, Namen aus der N8schicht-Liste.</td>
<td><img src="docs/images/serial-scan.png" alt="Modem finden"><br><b>🔍 Modem finden</b>: Scan der seriellen Schnittstellen.</td>
</tr>
<tr>
<td><img src="docs/images/admin-keepalive.png" alt="Keep-Alive"><br><b>💓 Keep-Alive</b>: prüft jede Minute Modem, DMR-Server, Funkdienst und Weboberfläche, startet neu, Heartbeat.</td>
<td><img src="docs/images/setup-2.png" alt="Zusammenfassung"><br><b>🧭 Geführte Einrichtung</b>: Zusammenfassung, Installation, fertig.</td>
</tr>
<tr>
<td><img src="docs/images/admin-abstuerze.png" alt="Abstürze"><br><b>💥 Abstürze</b>: jeder Absturz mit Teil, Ursache und Protokoll, automatischer Neustart, Zähler je Teil.</td>
<td><img src="docs/images/absturz-hinweis.png" alt="Hinweis nach der Anmeldung"><br><b>Hinweis nach der Anmeldung</b>: neue Abstürze erscheinen sofort, bis sie als gelesen markiert sind.</td>
</tr>
<tr>
<td><img src="docs/images/admin-updates.png" alt="Update"><br><b>⬆️ Update</b>: Baum-Menü wie in allen N8-Systemen, Update ohne Passwort, Update-Protokoll.</td>
<td><img src="docs/images/admin-appearance.png" alt="Aussehen"><br><b>🎨 Appearance</b>: Farbprofile, eigene Farben, Vorschau mit Lesbarkeit.</td>
</tr>
<tr>
<td><img src="docs/images/theme-daylight.png" alt="Daylight"><br><b>☀️ Daylight</b>: helles Profil für Tageslicht.</td>
<td><img src="docs/images/admin-links.png" alt="Links"><br><b>🔗 Links</b>: Link-Menü mit Site-Icons.</td>
</tr>
</table>

## Dokumentation

| Anleitung | Inhalt |
|---|---|
| 💿 [N8 Image-Builder](docs/de/imagebuilder.md) | Desktop-App für Linux, Windows, macOS: Download, Installation je System, Schritt für Schritt mit Bildern, Board- und Modem-Liste, Flashen, Fehlersuche |
| 📦 [Installation & Image](docs/de/installation.md) | Hardware, Image bauen und flashen, geführte Einrichtung, Installation ohne Fragen, erster Start, Aktualisieren |
| 🎙️ [Live & Statistik](docs/de/bedienung.md) | Live-Dashboard (Designs, Anzeigen, Anordnungen), Kopfzeile, das Funkgerät (LEDs, Display, Zeitschlitze), Vocoder & Signal, Last Heard, Talkgroup-Verzeichnis, Statistik-Diagramme |
| 🔐 [Sicherheit & N8 Kit](docs/de/sicherheit.md) | HTTPS, Sicherheits-Header, API-Doku aus, Reverse-Proxy (Caddy/nginx), neun Sprachen, Anmeldefenster, Updates mit Prüfung und Rollback |
| ⚙️ [Adminbereich](docs/de/adminbereich.md) | Baum-Menü, Standard-Login, alle Einstellungen, Modem finden, Benutzer, Aussehen, Links, System, Logs, Konfigurationsdateien |
| ⬆️ [Updates & Versionen](docs/de/updates.md) | Update-Prüfung, Update jetzt (N8 Admin-Kit), Update-Protokoll, automatische Updates, Dienste, Berechtigungen & sudo, Keep-Alive, Versionsnummern, [Änderungen](CHANGELOG.md) |
| 🚀 [Umstieg auf 2.0](docs/de/update-2.0.md) | Update von 1.x, was sich ändert, Altteile entfernen, Rückweg |
| 📟 [CPS & Funkbetrieb](docs/de/cps-funkbetrieb.md) | Amateurfunk/PMR446, was die Hardware kann (und warum Freenet/Analog fehlen), Frequenzpläne, RepeaterMap, Profile sichern und voreinstellen |
| 🎛️ [Kalibrierung](docs/de/kalibrierung.md) | RX-Offset automatisch oder von Hand, TX-Testsignal |
| 📟 [Modem-Firmware](docs/de/firmware.md) | N8-DMR-Modem im Browser schreiben, Varianten, eigene Datei, von Hand |
| 🛰️ [GPS & D-APRS](docs/de/gps-aprs.md) | Positionsquelle, APRS-IS, SmartBeaconing, Positionen der Funkgeräte |
| 🛡️ [FreeRadioID](docs/de/freeradioid.md) | Avatare, FRID, Profile, ID-Datenbank, Stationsansicht |
| 🧩 [Technik](docs/de/technik.md) | Aufbau mit n8radio, Dateien, Ports, API, Sicherheit, Demo-Modus |
| 📝 [Bericht 2.0](docs/de/bericht-2.0.md) | Was in 2.0 neu gebaut wurde, Firmware-Optimierungen, Tests, Sicherheit, offene Punkte |
| 🩺 [Fehlersuche](docs/de/fehlersuche.md) | Modem, Verbindung, Passwort vergessen, Logs, Sicherung |

## Aktualisieren

Im Browser: **Admin → System → ⬆️ Update → Update jetzt** (ohne Passwort) – der Hotspot prüft stündlich selbst und meldet neue Versionen. Das Update läuft
als root über das N8 Admin-Kit mit Prüfung und automatischem Rückweg; das Protokoll steht gleich daneben
(➡️ [Updates & Versionen](docs/de/updates.md), alle Änderungen in [CHANGELOG.md](CHANGELOG.md)). Auf der Konsole:

```bash
sudo /opt/n8hotspot/scripts/update.sh              # wie „Update jetzt“
sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms  # Berechtigungen & sudo prüfen und korrigieren (einmal nach dem Update von 1.4.x)
sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --dry-run   # nach dem Umstieg auf 2.0: zeigen, was von 1.x übrig ist
```

## Danksagung & Lizenz

- **MMDVM, MMDVMHost, DMRGateway** von Jonathan Naylor, G4KLX: [github.com/g4klx](https://github.com/g4klx). Version 1.x des Hotspots baute auf ihnen auf. Der Funkdienst n8radio von 2.0 ist eine eigene Umsetzung nach den ETSI-Standards und enthält keinen Code daraus.
- **MMDVM_HS** von Andy Uribe, CA6JAU: [github.com/juribeparada/MMDVM_HS](https://github.com/juribeparada/MMDVM_HS). N8-DMR-Modem ist ein Fork davon, mit allen Copyright-Vermerken und ohne kommerzielle Nutzung.
- **DietPi**: [dietpi.com](https://dietpi.com)
- Vorbild für den Funktionsumfang: **Pi-Star** und **WPSD**
- Design, Logo und Betrieb des Servers: **DMR Die N8schicht** · ID-Listen von **FreeRadioID.net** (DO5ALF)

N8-Hotspot steht unter der **GNU GPL v3**, siehe [LICENSE](LICENSE). Die Firmware in `firmware/` baut auf MMDVM_HS (GPL v2 oder später) auf und wird als Ganzes ebenfalls unter der GPL v3 weitergegeben, siehe [firmware/README.md](firmware/README.md).

<p align="center"><img src="static/n8schicht-icon-192.png" width="96" alt="DMR Die N8schicht"></p>

---

⚖️ [Impressum](IMPRESSUM.md)
