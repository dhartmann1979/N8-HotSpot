# 🛰️ GPS & D-APRS

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · [Kalibrierung](kalibrierung.md) · [Modem-Firmware](firmware.md) · **GPS & D-APRS** · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · [Fehlersuche](fehlersuche.md)

---

Seit **2.0** kann der Hotspot Positionen ins **APRS-IS** melden. Sie erscheinen dann zum Beispiel auf aprs.fi. Gemeldet werden zwei Arten von Positionen:

- **die eigene Position des Hotspots:** fest eingetragen oder live von einem GPS-Empfänger, im Auto mit SmartBeaconing
- **Positionen von Funkgeräten**, die per DMR ihr GPS senden (D-APRS). Der Hotspot leitet sie mit dem Rufzeichen des Funkgeräts weiter.

Beides stellst du unter **Admin → Betrieb → Einstellungen** ein, in den Abschnitten **GPS** und **APRS**. Mit **Jetzt anwenden** gilt es sofort.

<p align="center">
  <img src="../images/settings-gps.png" alt="Einstellungen GPS" width="48%">
  &nbsp;
  <img src="../images/settings-aprs.png" alt="Einstellungen APRS" width="48%">
</p>

## Positionsquelle (GPS)

| Quelle | Wofür | Einstellungen |
|---|---|---|
| **Fest** (Vorgabe) | Hotspot zu Hause | Breite und Länge aus *Station* |
| **gpsd** | GPS-Maus oder GPS-Hat, die schon von `gpsd` gelesen wird | Adresse und Port von gpsd (Vorgabe `127.0.0.1:2947`) |
| **NMEA (seriell)** | GPS-Empfänger direkt an USB oder UART | Schnittstelle (z. B. `/dev/ttyUSB0`, `/dev/ttyACM0`) und Geschwindigkeit (4800 … 115200, meist 9600) |
| **Aus** | keine Position | – |

Der Hotspot liest GGA- und RMC-Sätze, prüft jede Prüfsumme und verwirft fehlerhafte Sätze. Eine Live-Position gilt nur mit gültigem Fix (2D oder 3D) und nur, solange sie höchstens 30 Sekunden alt ist. Ohne Fix wird nichts gesendet, auch keine alte Position.

Der aktuelle Stand steht unter **Admin → System**, Kachel *📦 Versionen*: Quelle, Position und Zahl der Satelliten.

> 💡 **GPS am Pi:** Ein USB-GPS meldet sich meist als `/dev/ttyACM0`. Der Dienstbenutzer ist in der Gruppe `dialout` und darf es öffnen. Läuft auf dem Pi schon `gpsd`, nimm **gpsd**, sonst teilen sich zwei Programme eine Schnittstelle.

## APRS-IS

| Einstellung | Vorgabe | Bedeutung |
|---|---|---|
| Positionen an APRS-IS senden | aus | Hauptschalter |
| SSID des Hotspots | 15 | üblich für DMR-Hotspots, ergibt z. B. `DL1ABC-15` |
| APRS-IS-Server, Port | `euro.aprs2.net`, 14580 | jeder Server des APRS-IS-Netzes |
| Passcode | leer | wird aus dem Rufzeichen berechnet, nur bei Bedarf eintragen |
| Symbol, Kommentar | Antenne `/r`, „N8-Hotspot DMR“ | Kommentar höchstens 43 Zeichen, nur ASCII |
| Hotspot-Bake | an | eigene Position senden |
| Funkgeräte-Positionen weiterleiten | an | D-APRS, siehe unten |
| SSID für Funkgeräte | 7 | ergibt z. B. `DL2XYZ-7` |

Ohne gültiges Rufzeichen (unter *Station*) baut der Hotspot keine Verbindung auf. `N0CALL` wird nie gesendet. Bricht die Verbindung ab, baut der Hotspot sie mit wachsender Pause neu auf (5 Sekunden bis höchstens 5 Minuten).

### SmartBeaconing

Mit fester Position geht alle **30 Minuten** eine Bake hinaus. Mit Live-GPS richtet sich der Abstand nach der Geschwindigkeit:

| Lage | Abstand |
|---|---|
| steht (bis 5 km/h) | 30 Minuten, aber sofort, wenn sich die Position um mehr als 500 m geändert hat |
| fährt, ab 90 km/h | jede Minute |
| dazwischen | entsprechend länger, z. B. 50 km/h etwa alle 2 Minuten |
| Kurve | zusätzliche Bake, je langsamer, desto größer muss die Kurve sein |

Nie öfter als alle 30 Sekunden. In der Bake stehen auch Kurs, Geschwindigkeit und Höhe, wenn das GPS sie liefert.

## Positionen von Funkgeräten (D-APRS)

Viele DMR-Funkgeräte senden ihre GPS-Position mit, wenn das im Gerät eingeschaltet ist (*GPS info* im eingebetteten Link Control nach ETSI TS 102 361-2). Der Hotspot liest sie aus dem Sprachruf und

1. zeigt sie live in der Kachel des Zeitschlitzes an, mit 📍 und einem Link auf OpenStreetMap,
2. meldet sie ans APRS-IS, mit dem **Rufzeichen aus der ID-Liste** und der SSID für Funkgeräte. Gekennzeichnet sind sie mit `qAR` und dem Rufzeichen des Hotspots.

<p align="center"><img src="../images/radio-ta-gps.png" alt="Talker Alias und GPS in der Live-Ansicht" width="60%"></p>

Damit niemand eine falsche Station ins APRS bringen kann, gilt:

- Das Rufzeichen stammt nur aus der DMR-ID-Liste, nie aus dem Funk (Talker Alias). Unbekannte IDs werden nicht gemeldet.
- Breite und Länge werden auf gültige Werte geprüft, das Paket wird nur aus Zahlen gebaut. Freier Text aus dem Funk kommt nicht ins Paket.
- Je Funkgerät höchstens eine Position alle 30 Sekunden.

Den Zustand der Verbindung und die Zahl der gesendeten Pakete zeigt **Admin → System**, Kachel *📦 Versionen*, bei *D-APRS*.

## Talker Alias

Sendet ein Funkgerät einen **Talker Alias** (meist Rufzeichen und Name), zeigt die Live-Ansicht ihn mit 💬 unter der Station an. Er wird nur angezeigt und nirgends weitergegeben.

---

Weiter: [🆔 FreeRadioID](freeradioid.md)
