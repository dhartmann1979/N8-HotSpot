# 🧩 Technik

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · [Kalibrierung](kalibrierung.md) · [Modem-Firmware](firmware.md) · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · **Technik** · [Fehlersuche](fehlersuche.md)

---

## Aufbau (2.0)

```
 Funkgerät ))) Modem ── UART/USB ── n8radio ──HomeBrew/UDP── DMR-Server (z. B. dmr.die-n8schicht.de)
          (N8-DMR-Modem              │   │  └──TCP 14580── APRS-IS (D-APRS, optional)
           oder MMDVM_HS)            │   └──── gpsd / NMEA-GPS (optional)
                                     │
                         Unix-Socket data/radio.sock (JSON-Zeilen)
                                     │
                    N8-Hotspot (Python, FastAPI) ── SQLite ── Browser (HTTP + WebSocket)
```

- **n8radio** (`n8hotspot/radio/`, Dienst `n8radio.service`) ersetzt MMDVMHost, DMRGateway und mosquitto. Er ist ein eigener Prozess mit etwas höherer Priorität, damit Sprache auch dann flüssig läuft, wenn die Weboberfläche zu tun hat.
  - `modem.py`, `protocol.py`: MMDVM-Protokoll (Version 1) zum Modem, mit Zeitlimits, Puffer-Flusskontrolle und Wiederverbinden.
  - `dmr.py`: DMR-Luftschnittstelle nach ETSI TS 102 361 (Slot Type, EMB, BPTC, Embedded LC, Golay/Hamming der AMBE+2-Rahmen für die BER, GPS-Info-LC, Talker Alias), selbst nach dem Standard geschrieben.
  - `core.py`: Gesprächssteuerung je Zeitschlitz zwischen Funk und Netz, mit Jitter-Puffer, Hangtime und Timeout.
  - `homebrew.py`: Anmeldung am DMR-Server (HomeBrew-Protokoll mit Options, FreeRadioID-Login), Keep-alive, Wiederverbinden.
  - `calibrate.py`: Kalibrierung im laufenden Betrieb, `flash.py`: Firmware-Update, `gps.py`, `aprs.py`: GPS und D-APRS.
  - `ipc.py`: lokale Schnittstelle zur Weboberfläche. Die Live-Daten haben dieselbe Form wie die MQTT-Nachrichten von MMDVMHost und DMRGateway in 1.x, deshalb blieb die Weboberfläche dafür gleich.
- **Weboberfläche** (`n8hotspot/app.py`): speichert jedes Gespräch in SQLite, schickt Live-Daten per WebSocket an die Browser, schreibt `data/n8radio.json` aus den Einstellungen und schickt Befehle an n8radio (Neu laden, Kalibrierung, Modem freigeben fürs Firmware-Update).
- **N8-DMR-Modem** (`firmware/`): eigene Modem-Firmware, siehe [Modem-Firmware](firmware.md) und [`firmware/README.md`](../../firmware/README.md).

Welcher Weg aktiv ist, steht in `data/backend`: `n8radio` (2.0) oder `legacy` (1.x mit MMDVMHost). Siehe [Umstieg auf 2.0](update-2.0.md).

## Dateien und Dienste

| Was | Wo |
|---|---|
| Programm | `/opt/n8hotspot` (Python-Paket `n8hotspot/`, Funkdienst `n8hotspot/radio/`, Oberfläche `static/`, Firmware `firmware/`) |
| Datenbank | `/opt/n8hotspot/data/n8hotspot.db` mit den Tabellen `settings`, `users`, `sessions`, `audit`, `calls`, `dmrids`, `frid_ids`, `frid_avatars`, `tg_list` |
| Konfiguration des Funkdienstes | `data/n8radio.json` (aus den Einstellungen erzeugt, nur für den Dienst lesbar, 600) |
| Schnittstelle Funkdienst | `data/radio.sock` (Unix-Socket, 660) |
| ID-Liste | `data/DMRIds.dat` (aus der FreeRadioID-Liste, täglich neu) |
| Firmware-Dateien | `firmware/bin/*.bin` mit `firmware/bin/manifest.json` (SHA-256), Quellcode in `firmware/N8-DMR-Modem` |
| Dienste | `n8radio`, `n8hotspot`, `n8hotspot-update.path` (alle als Benutzer `n8hotspot`, Update als root) |
| udev-Regel | `/etc/udev/rules.d/99-n8-modem.rules` (USB-Bootloader 1eaf:0003 und 0483:df11 für die Gruppe `dialout`) |
| sudo-Regel | `/etc/sudoers.d/n8hotspot-n8admin` (N8 Admin-Kit) |
| Logs | `journalctl -u n8radio -u n8hotspot`; Installation in `/var/log/n8hotspot-install.log` |
| nur 1.x | `MMDVM-Host.ini`, `DMRGateway.ini`, `/usr/local/bin/MMDVMHost` & Co., Dienste `mmdvmhost`, `dmrgateway`, `mosquitto` – entfernt mit `scripts/cleanup-legacy.sh` |

## Externe Dienste

| Was | Woher | Wann |
|---|---|---|
| DMR-ID-Liste | `freeradioid.net/api/subscriber_ids.csv` (oder radioid.net) | täglich, Uhrzeit einstellbar |
| FreeRadioID-registrierte IDs | `freeradioid.net/api/local_subscriber_ids.json` | mit der ID-Liste |
| Avatare | `freeradioid.net/api/idimg-<ID>.png` | wenn eine registrierte Station gehört wird; neu geprüft wöchentlich bzw. täglich |
| Profile | `freeradioid.net/api/dmr/user/?id=<ID>` | beim Öffnen der Stationsansicht, eine Stunde zwischengespeichert |
| Talkgroup-Namen | `raw.githubusercontent.com/dhartmann1979/n8schicht/main/talkgroup_ids.json` (Kopie liegt bei) | mit der ID-Liste |
| APRS-IS | eingestellter Server, Vorgabe `euro.aprs2.net:14580` | nur wenn D-APRS eingeschaltet ist |

Seit 2.0 wird bei Installation und Update nichts mehr aus fremden Quellen gebaut.

## Ports

| Port | Dienst | Erreichbar |
|---|---|---|
| TCP 80 | Weboberfläche | im lokalen Netz |
| `data/radio.sock` | Weboberfläche ⇄ n8radio | nur lokal (Unix-Socket, kein Netzport) |
| UDP (ausgehend), z. B. 62031 | n8radio → DMR-Server | ins Internet |
| TCP 14580 (ausgehend) | n8radio → APRS-IS | ins Internet, nur mit D-APRS |
| TCP 2947 | n8radio → gpsd | meist localhost, nur mit Quelle gpsd |

Eingehende Ports im Router sind **nicht** nötig. Unter **Admin → Netz, Ports & Domains** stehen alle Ports mit ihrem Zustand.

## Sicherheit

- **Werks-Login** `n8schicht`/`n8schicht` mit Warnung, bis das Passwort geändert ist; das Werkspasswort lässt sich nicht erneut setzen.
- **Passwörter** werden mit **scrypt** gehasht. Sitzungen sind zufällige Tokens; die Datenbank speichert nur deren SHA-256. Das Cookie ist `HttpOnly` und `SameSite=Strict`.
- Ändernde Anfragen brauchen den Header `X-N8: 1` (Schutz gegen CSRF).
- **Login-Sperre:** Nach 5 Fehlversuchen ist der Login 15 Minuten gesperrt. Das Protokoll zeichnet alle Änderungen mit IP auf.
- **Passwörter in den Configs:** Das DMR-Passwort und der APRS-Passcode stehen nur in `data/n8radio.json` (600, nur für `n8hotspot`); Anzeigen in der Oberfläche blenden sie aus.
- **Funkdienst abgeschottet:** `n8radio` läuft ohne Root-Rechte und ohne Capabilities, darf nur in `data/` schreiben (systemd `ProtectSystem=strict`), nur Unix- und IP-Sockets öffnen und keinen ausführbaren Speicher anlegen. Pakete vom DMR-Server werden nur von dessen Adresse angenommen, jede Länge wird geprüft.
- **D-APRS:** Rufzeichen für Funkgeräte kommen nur aus der ID-Liste, nie aus dem Funk; Pakete werden nur aus geprüften Zahlen gebaut.
- **Firmware-Update:** nur für Admins, nur mit Bestätigung; jede Datei wird vor dem Löschen geprüft (Größe, Vektortabelle, Startadresse, SHA-256 der mitgelieferten Dateien) und nach dem Schreiben zurückgelesen.
- **Updates im Browser** nur für Admins und nur mit erneuter Passwortabfrage. Installiert wird ausschließlich per Fast-Forward vom Git-Remote `origin`, der auf dem Hotspot eingetragen ist (nie eine Adresse aus dem Browser), und nur der Commit, der angezeigt wurde. Git läuft dabei ohne Hooks, ohne `file://`/`ext::`-Transporte und ohne Shell. Siehe [Updates](updates.md).
- **sudo-Regel** `/etc/sudoers.d/n8hotspot-n8admin`: nur Start/Stopp/Neustart/Autostart der eigenen Dienste, „Update jetzt“, Rechte prüfen/korrigieren, `cleanup-legacy.sh --dry-run|--yes`, Reboot und Shutdown – keine Shell, keine anderen Programme, keine frei wählbaren Argumente.
- **Site-Icons** des Link-Menüs werden nur von öffentlichen Adressen geholt (keine privaten/lokalen IPs, auch nicht nach Weiterleitungen), höchstens 256 KB, nur echte Bilddateien; SVG mit Skripten wird verworfen. Ausgeliefert werden sie mit strenger Content-Security-Policy.
- Die Weboberfläche ist für das **lokale Netz** gedacht. Nicht per Portweiterleitung ins Internet stellen, sondern bei Bedarf über VPN zugreifen.

## API

Alle Antworten sind JSON. Die Oberfläche nutzt dieselbe API.

| Methode & Pfad | Zugriff | Inhalt |
|---|---|---|
| `GET /api/info` | öffentlich* | Station, Frequenz, Netz, Talkgroup-Namen, angemeldeter Benutzer; immer `theme`, `links` und `build` (Version) |
| `GET /api/live` | Sichtbereich | Modem, Modus, Verbindung, aktive Zeitschlitze, Last Heard, Dienste |
| `GET /api/stats?range=today\|24h\|7d\|30d` | Sichtbereich | Statistik wie in den Diagrammen |
| `GET /api/station/{id}` | Sichtbereich | Stationsansicht: FreeRadioID-Profil, Gespräche und Talkgroups der letzten 30 Tage, letzte Gespräche |
| `GET /api/avatar/{id}` | Sichtbereich | Avatar (WebP) für bei FreeRadioID registrierte IDs, sonst 404 |
| `GET /api/talkgroups` | Sichtbereich | alle Talkgroup-Namen (Liste + eigene) und was der Hotspot in 30 Tagen darauf gehört hat |
| `POST /api/admin/serial/scan` | Admin | serielle Schnittstellen mit Typ, USB-Daten, Belegung und MMDVM-Antwort; mit `{"stop_mmdvmhost": true}` gibt der Funkdienst das Modem dafür kurz frei; dazu fehlende Berechtigungen |
| `GET /api/admin/permissions` | Admin | Modem-Zugriff der laufenden Weboberfläche (dialout, Schnittstellen, Konsole) |
| `GET /api/signal` | Sichtbereich | Vocoder & Signal: BER/RSSI über Funk, Paketverlust im Netz, Sprachrahmen, je Stunde, letzte 40 Durchgänge |
| `GET /api/admin/services` · `POST /api/admin/services/{unit}/{action}` | Admin | Dienste (N8 Admin-Kit): Zustand, Autostart, start/stop/restart/enable/disable |
| `GET /api/admin/perms` · `POST /api/admin/perms/fix` | Admin | Berechtigungen & sudo prüfen / korrigieren (`n8-admin.sh`) |
| `GET /api/admin/update-log` | Admin | Protokoll und Ergebnis von „Update jetzt“ |
| `WS /ws` | Sichtbereich | Live-Ereignisse `status`, `slot`, `heard`, `ui` (neues Farbschema/Links); für Admins zusätzlich `log`, `radiocal`, `flash`, `position`, `update` |
| `POST /api/auth/login`, `logout`, `password` | – | Anmeldung, eigenes Konto |
| `GET/POST /api/admin/settings`, `POST /api/admin/apply` | Admin | Einstellungen lesen/speichern, Dienste neu starten |
| `GET /api/admin/config-files` | Admin | erzeugte Konfiguration `n8radio.json` (Passwörter ausgeblendet) |
| `…/admin/users`, `…/sessions`, `…/audit` | Admin | Benutzer, Sitzungen, Protokoll |
| `GET /api/admin/system`, `POST …/service`, `…/power`, `…/idlist/refresh` | Admin | System, Dienste, Reboot/Shutdown, ID-Liste und FreeRadioID-Liste |
| `GET /api/admin/logs`, `…/journal?service=` | Admin | Live-Log, systemd-Journal |
| `GET /api/link-icon/{key}` | öffentlich | Site-Icon eines eingetragenen Links aus dem SQLite-Cache |
| `GET /api/admin/ui`, `POST /api/admin/ui/theme\|links\|update` | Admin | Farbschema, Link-Menü, Update-Einstellungen |
| `GET /api/admin/update?force=true`, `POST /api/admin/update/install` | Admin | Update prüfen; installieren (Body: `password`, `expected` = Commit) |
| `GET /api/admin/cal` | Admin | Zustand der Kalibrierung: Modus, Offsets, BER, Bursts, Signal, RSSI, Suchkurve |
| `POST /api/admin/cal/start` `{mode: rx\|tx}` · `…/cal/offset` `{rx_offset, tx_offset}` · `…/cal/sweep` · `…/cal/stop` `{save, tx}` | Admin | Kalibrierung starten, Offset live setzen (±10000 Hz), automatische Suche, beenden mit oder ohne Speichern |
| `GET /api/admin/firmware` | Admin | Modem (Firmware-Text, N8-Diagnose), mitgelieferte Varianten mit Prüfung, Empfehlung, laufender Schreibvorgang |
| `POST /api/admin/firmware/upload` (Body: rohe `.bin`) · `…/firmware/flash` `{variant, confirm}` | Admin | eigene Datei prüfen; Firmware schreiben (409, solange kalibriert, geschrieben oder gesendet wird) |
| `GET /api/admin/legacy` · `POST /api/admin/legacy/cleanup` `{dry_run, confirm}` | Admin | Altteile von 1.x anzeigen bzw. entfernen (`scripts/cleanup-legacy.sh`) |
| `GET /api/n8/health` | nur localhost | Zustand von Weboberfläche und Funkdienst für Update-Prüfung und Keep-Alive |

\* Ist die öffentliche Ansicht aus, liefert `/api/info` ohne Login nur Titel, Farbschema, Links und Version.

## Entwicklung und Demo-Modus

```bash
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt pytest httpx    # Pillow verkleinert die Avatare
N8HS_DEMO=1 N8HS_DATA=/tmp/n8demo N8HS_PORT=8090 ./venv/bin/python -m n8hotspot   # ohne Modem, simulierter Verkehr
./venv/bin/python -m pytest -q
```

Im Demo-Modus läuft der **echte Funkdienst n8radio** im selben Prozess, aber gegen zwei Simulatoren: ein Modem an einer Pseudo-Schnittstelle (`n8hotspot/radio/sim.py`, mit einem absichtlichen Quarzfehler von +175 Hz) und einen DMR-Server auf localhost. Dazu kommen ausgedachte Stationen mit Talker Alias und GPS; die Avatare sind gezeichnete Landschaften statt echter Fotos. Kalibrierung, automatische Suche und Firmware-Update laufen dadurch durch dieselbe Kette wie auf dem Hotspot (Browser → Weboberfläche → Socket → n8radio → Modem). Ohne Internet steht das N8schicht-Logo als Site-Icon für dmr.die-n8schicht.de im Cache; mit `N8HS_FETCH_ICONS=1` holt auch die Demo echte Icons. Damit sind auch die Screenshots in dieser Doku entstanden.

Die Tests (`tests/`) prüfen unter anderem die DMR-Codes gegen den Standard, Gespräche in beide Richtungen, die HomeBrew-Anmeldung, die Kalibrierung über die Weboberfläche und das Firmware-Schreiben gegen einen nachgebauten STM32-Bootloader. Die Firmware hat eigene Tests in `firmware/tests/`.

---

Weiter: [🩺 Fehlersuche](fehlersuche.md)
