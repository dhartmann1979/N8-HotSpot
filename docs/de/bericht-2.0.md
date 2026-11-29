# 📝 Bericht: N8-Hotspot 2.0

[← Übersicht](../../readme.md) · [Umstieg auf 2.0](update-2.0.md) · [Modem-Firmware](firmware.md) · [Technik](technik.md) · [Änderungen](../../CHANGELOG.md)

---

Stand: 29.11.2026, Version **2.0.0**, Firmware **N8-DMR-Modem 1.0.0**.

## Kurz

N8-Hotspot 2.0 ist von Grund auf neu gebaut. Der Hotspot braucht MMDVMHost, DMRGateway, MMDVMCal und mosquitto nicht mehr. Ein eigener Funkdienst **n8radio** übernimmt Modem und DMR-Server. Die eigene Firmware **N8-DMR-Modem** läuft auf den üblichen STM32/ADF7021-Boards. Kalibrierung und Firmware-Update laufen ganz im Browser. GPS und D-APRS sind neu. Ein Hotspot mit 1.x wird normal aktualisiert und lässt sich danach aufräumen.

Alles ist gegen simulierte Hardware getestet. **Ein Test an echter Hardware steht noch aus** (siehe [unten](#was-noch-an-echter-hardware-zu-prüfen-ist)).

## Was gebaut wurde

| Bereich | Ergebnis | Doku |
|---|---|---|
| 📡 Funkdienst n8radio | Modem-Treiber, DMR-Luftschnittstelle (ETSI TS 102 361), Gesprächssteuerung je Zeitschlitz, HomeBrew-Client, IPC zur Weboberfläche; rund 4.500 Zeilen Python, ohne Code von G4KLX | [Technik](technik.md) |
| 📟 N8-DMR-Modem | Fork von MMDVM_HS, nur DMR, 18 Varianten für Simplex und Duplex, reproduzierbar gebaut | [Modem-Firmware](firmware.md), [firmware/README.md](../../firmware/README.md) |
| ⚡ Firmware-Update | im Browser wie bei WPSD: AN3155 über GPIO-UART (Pins wählbar), über einen Seriell-Adapter mit DTR/RTS oder von Hand mit BOOT0-Jumper; `dfu-util` über USB; auch MMDVM-Repeaterboards (STM32F4/F7) mit eigener Datei; Prüfung vor und nach dem Schreiben | [Modem-Firmware](firmware.md) |
| 🎛️ Kalibrierung | live im Funkdienst, BER aus der FEC, Offset ohne Neustart, automatische Suche, TX-Testsignal | [Kalibrierung](kalibrierung.md) |
| 🛰️ GPS & D-APRS | gpsd, NMEA oder fest, SmartBeaconing, Positionen der Funkgeräte, Talker Alias | [GPS & D-APRS](gps-aprs.md) |
| ⬆️ Update von 1.x | automatische Umstellung mit Rückfall, Aufräumen per Knopf oder Skript | [Umstieg auf 2.0](update-2.0.md) |
| 📘 Handbuch | alle Seiten auf 2.0, drei neue Seiten, neue Screenshots, Anleitung in 9 Sprachen | [Übersicht](../../readme.md) |

Die DMR-Client-Funktionen von 1.x bleiben: Simplex und Duplex, beide Zeitschlitze, alle Talkgroups und Einzelrufe, Anmeldung mit Options und FreeRadioID-Passwort, gesperrte IDs, CW-ID, Live-Ansicht, Last Heard, Statistik.

## Firmware: gefundene Schwächen und Optimierungen

Beim Durchsehen von MMDVM_HS kamen echte Fehler zum Vorschein, nicht nur Optimierungsmöglichkeiten:

| Fund in MMDVM_HS | Folge | In N8-DMR-Modem |
|---|---|---|
| Ringpuffer mit geteiltem „voll“-Flag zwischen Interrupt und Hauptschleife | gelegentlich verlorenes Bit, DMR-Sync weg | eigener `BitRB` ohne geteiltes Flag |
| UART-FIFO: das 256. Byte machte den vollen Puffer „leer“ | alle Bytes im Puffer verloren | Off-by-one behoben |
| halbe Frames bei vollem Sendepuffer | Parser im Host aus dem Tritt | Frames ganz oder gar nicht |
| 8-Bit-PLL-Teiler über 470 MHz (14,7456-MHz-TCXO) | sendet still auf falscher Frequenz | Frequenz wird abgelehnt |
| Frame-Parser wartet bei Länge < 3 durch 256 Bytes | hängt bis zu 5 s | sofort verworfen, Timeout 50 ms |
| Gleitkomma-PLL | bis 42 Hz Fehler auf 70 cm | Ganzzahl-Rechnung, 28 Hz (halbe Rasterweite) |

Dazu: nur DMR (40 % weniger Flash, 28 % weniger RAM), bis zu 32 Bits je Durchlauf im Empfang, doppelt so großer RX-Puffer, Hardware-Watchdog (2 s), schnellere Sync-Suche und der Diagnosebefehl `N8_INFO`. Die Host-Tests in `firmware/tests/host_test.cpp` vergleichen Sync-Suche und PLL mit dem Original:

```
PLL worst error: original float code 140.5 Hz, N8 integer code 93.5 Hz
all host tests passed
```

## Stabilität

- **Funkdienst:** jeder Modem-Befehl hat ein Zeitlimit; ein stummes Modem wird geschlossen und mit wachsender Pause (2 bis 30 s) neu geöffnet. Frames gehen nur an das Modem, solange es Platz meldet. Der DMR-Server wird alle 5 s angepingt, bei Verlust neu angemeldet. Verlorene Sprachrahmen aus dem Netz werden durch Stille ersetzt, ein Jitter-Puffer glättet das Netz.
- **Dienste:** `n8radio` startet bei jedem Ende sofort neu (`Restart=always`, ohne Startlimit). Keep-Alive und Absturz-Wächter des N8 Admin-Kits prüfen ihn jede Minute: Live-Daten, Modem offen, Server verbunden.
- **Firmware:** Watchdog im Modem; ein Neustart durch den Watchdog erscheint in der Weboberfläche.
- **Update:** antwortet die neue Version nicht, kehrt der Hotspot von selbst zur alten zurück, auch von 2.0 auf 1.x.

## Sicherheit

Geprüft und umgesetzt:

- `n8radio` läuft als `n8hotspot` ohne Root, ohne Capabilities, mit `ProtectSystem=strict`, nur `data/` beschreibbar, nur Unix- und IP-Sockets, kein ausführbarer Speicher.
- Die Weboberfläche spricht mit n8radio nur über `data/radio.sock` (660). Zeilen sind auf 64 KiB, Clients auf 16 begrenzt.
- HomeBrew: Pakete nur von Adresse und Port des eigenen Servers, jede Länge geprüft.
- D-APRS: Rufzeichen nur aus der ID-Liste, Pakete nur aus geprüften Zahlen, höchstens ein Paket je Funkgerät in 30 s.
- Firmware-Update und Aufräumen nur für Admins, mit Bestätigung, gesperrt während Kalibrierung, Gespräch oder laufendem Schreiben. Jede Datei wird vor dem Löschen geprüft und nach dem Schreiben zurückgelesen.
- sudo-Regeln mit festen Argumenten (`cleanup-legacy.sh --dry-run` und `--yes`), keine Shell.
- `/api/n8/health` antwortet nur direkt von localhost, nie über einen Proxy.
- DMR-Passwort und APRS-Passcode nur in `data/n8radio.json` (600), in der Oberfläche ausgeblendet.
- Alle Texte aus dem Funk (Talker Alias) und aus Listen werden beim Anzeigen maskiert.

## Optische und technische Prüfung

Desktop (1440 px) und Smartphone (iPhone 13) im Demo-Modus durchgeklickt, deutsch und in den anderen Sprachen. Gefunden und behoben:

- Kalibrierung: Regler sprang beim Ziehen zurück (jetzt entprellt), Signalpunkt im TX-Modus, RSSI ohne Signal, Knöpfe brachen am Handy um (jetzt Raster mit sechs Spalten).
- Firmware: Prüfung der Eingaben kam erst nach den Sperren (falsche Meldung 409 statt 400), Fortschritt lud am Ende nicht neu.
- Gemischtsprachige Sätze in der Oberfläche, fehlende Übersetzungen der neuen Seiten (Deutsch vollständig; Kalibrierung auch in den anderen sieben Sprachen).
- Funkdienst: Verbindungsabbruch eines Clients am Socket wurde nicht abgefangen; Parität an Pseudo-Schnittstellen.
- Demo ließ sich nicht mit Strg+C beenden (Signal-Handler des Funkdienstes).
- Doku: alle Seiten auf MMDVMHost-Reste durchgesehen und auf 2.0 umgeschrieben.

## Tests

| Was | Ergebnis |
|---|---|
| Python-Tests (`pytest`, 15 Dateien) | **108 bestanden** |
| Firmware-Host-Tests (`g++`) | bestanden |
| Firmware-Build aller 18 Varianten | bestanden, byte-gleich reproduzierbar |
| `scripts/release.py --check` | ✓ v2.0.0 |

Abgedeckt sind unter anderem: DMR-Codes (Golay, QR, BPTC, Hamming, RS(12,9), Embedded LC, GPS-LC, Talker Alias) gegen den Standard; Gespräche Funk → Netz und Netz → Funk mit Late Entry und verlorenen Rahmen; HomeBrew-Anmeldung und falsches Passwort; ein Modem, das nicht mehr antwortet, wird neu geöffnet; Kalibrierung und Firmware über die Weboberfläche gegen den echten Funkdienst im Demo-Modus; Firmware-Schreiben gegen einen nachgebauten STM32-Bootloader (mit und ohne Leseschutz); Aufräumen; GPS-Sätze und APRS-Pakete.

## Was noch an echter Hardware zu prüfen ist

Ohne Hardware nicht prüfbar. Bitte in dieser Reihenfolge:

1. **Update von 1.x** auf einem bestehenden Hotspot: Umstellung, Modem und Server grün, Gespräche in beide Richtungen.
2. **Kalibrierung RX** mit einem Funkgerät: BER erscheint, automatische Suche findet einen Offset mit BER unter 1 %.
3. **Firmware schreiben** auf einem MMDVM_HS_Hat (GPIO 20/21), wenn vorhanden auch an einem Seriell-Adapter (DTR/RTS) und von Hand mit BOOT0-Jumper: Fortschritt bis „Modem antwortet“, danach Diagnose sichtbar. Ein Rückweg zur alten Firmware ist mit `stm32flash` jederzeit möglich.
4. **Duplex-Board** (Dual Hat): beide Zeitschlitze gleichzeitig.
5. **USB-Board** (ZUMspot USB): Firmware über `dfu-util`. Dieser Weg ist noch gar nicht an echter Hardware getestet.
6. **GPS und D-APRS**: GPS-Maus über gpsd oder NMEA, Funkgerät mit GPS; Positionen auf aprs.fi.
7. **Altteile entfernen**, wenn 1 bis 6 laufen.

## Bekannte Grenzen

- **Short LC (CACH)** wird beim Senden nicht erzeugt. Funkgeräte brauchen ihn nicht für Sprache, manche zeigen ohne ihn aber keine Kanalbelegung an.
- **USB-Firmware-Update** ist ungetestet (siehe oben). Ein Image für den USB-Bootloader lässt sich beim Hochladen nicht sicher von einem GPIO-Image unterscheiden; deshalb gibt es dafür einen eigenen Haken.
- Die Schrittmeldungen beim Firmware-Schreiben im Protokoll sind englisch.
- In den Sprachen außer Deutsch sind die neuen Seiten Firmware, GPS/APRS und Altteile noch englisch (die Kalibrierung ist übersetzt). So ist es im N8 Kit vorgesehen: ohne Übersetzung erscheint Englisch.
- **Datenbank-Verschlüsselung** (SQLCipher) ist weiter offen.

## Lizenz

- N8-Hotspot: GPL v3. Der Funkdienst ist eine eigene Umsetzung nach den ETSI-Standards, ohne Code aus MMDVMHost, DMRGateway oder MMDVMCal. G4KLX wird als Vorbild genannt.
- N8-DMR-Modem: Fork von MMDVM_HS (GPL v2 oder später), als Ganzes unter GPL v3 oder später. Alle Copyright-Vermerke bleiben, geänderte Dateien sind gekennzeichnet, der Quellcode jeder `.bin` liegt im Repository. Die MMDVM_HS-Bedingung **keine kommerzielle Nutzung** gilt weiter.
- **STM32F10X_Lib** (ST Standard Peripheral Library, STM32duino-USB von Roger Clark) holt `firmware/build.sh` beim Bauen und ist in den `.bin` enthalten, liegt aber nicht im Repository. **Vor einer Veröffentlichung als Release** sollten ihre Lizenzbedingungen geprüft werden, vor allem, ob der Quellcode dieser Teile mitgeliefert werden muss.
