# 🚀 Umstieg auf 2.0

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · **Umstieg auf 2.0** · [Kalibrierung](kalibrierung.md) · [Modem-Firmware](firmware.md) · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · [Fehlersuche](fehlersuche.md)

---

**N8-Hotspot 2.0** funkt ohne MMDVMHost, DMRGateway, MMDVMCal und MQTT. Ein eigener Funkdienst, **n8radio**, spricht direkt mit dem Modem und mit dem DMR-Server. Ein Hotspot mit 1.x lässt sich ganz normal aktualisieren. Danach kannst du entfernen, was nicht mehr gebraucht wird.

## Was bleibt, was ändert sich?

| | bleibt | neu in 2.0 |
|---|---|---|
| Einstellungen, Benutzer, Statistik, Talkgroups | ✅ alles in `data/n8hotspot.db` | – |
| RX-/TX-Offset | ✅ | Kalibrierung ohne Dienst-Neustart, mit automatischer Suche |
| DMR-Server, Passwort, Options, FreeRadioID-Login | ✅ | Anmeldung direkt aus n8radio (HomeBrew-Protokoll) |
| Live-Ansicht, Last Heard, BER, RSSI | ✅ | dazu Talker Alias und GPS-Position der Funkgeräte |
| Modem-Firmware | die alte läuft weiter | eigene Firmware **N8-DMR-Modem**, im Browser schreibbar |
| Positionen | – | GPS und D-APRS ins APRS-IS |
| Programme | MMDVMHost, DMRGateway, mosquitto | n8radio (Python, Teil des Hotspots) |

Die Funkfunktionen der 1.x bleiben erhalten: DMR-Client mit beiden Zeitschlitzen (Duplex), Simplex, alle Talkgroups und Einzelrufe, FreeRadioID-Login, gesperrte IDs, CW-ID und die Anzeige im Browser.

## 1. Aktualisieren

**Admin → System → ⬆️ Update → Update jetzt installieren**, wie bei jedem Update (siehe [Updates](updates.md)). Auf der Konsole geht es auch:

```bash
sudo /opt/n8hotspot/scripts/update.sh
```

Das Update erkennt den Wechsel von 1.x auf 2.0 und stellt selbst um:

1. Es richtet den Funkdienst `n8radio.service` und eine udev-Regel für die USB-Bootloader ein. Für USB-Boards installiert es `dfu-util`.
2. Es schreibt die Konfiguration `data/n8radio.json` aus deinen Einstellungen.
3. Es **stoppt** MMDVMHost, DMRGateway und mosquitto und schaltet ihren Autostart ab. Gelöscht wird dabei noch nichts.
4. Es trägt `n8radio` in `data/backend` ein und startet `n8radio` und die Weboberfläche neu.
5. Es prüft, ob die Weboberfläche antwortet. Wenn nicht, geht es von selbst auf die alte Version zurück und startet MMDVMHost und DMRGateway wieder.

> 🛡️ Bleibt die Umstellung auf halbem Weg stehen (zum Beispiel, weil noch der alte Updater das Update eingespielt hat), bringt **Keep-Alive** sie ab 2.1.1 jede Minute selbst zu Ende: MMDVMHost, DMRGateway und mosquitto werden abgeschaltet, nicht gelöscht, und n8radio wird eingeschaltet. Ein bewusster Rückfall auf 1.x (`legacy`) bleibt unberührt.

Nach etwa einer Minute ist der Hotspot wieder da. In der Kopfzeile leuchten **Live-Daten**, **Modem** und der Name deines DMR-Servers grün, unter **Admin → System → 📦 Versionen** steht *Funkdienst: n8radio 2.0.0*.

> 💡 Danach lohnt sich ein Blick in die [Kalibrierung](kalibrierung.md). Die alten Offsets gelten weiter, die neue automatische Suche findet sie aber oft genauer.

## 2. Altteile entfernen

Solange MMDVMHost & Co. noch auf der Karte liegen, ist der Rückweg zu 1.x möglich. Läuft 2.0 bei dir stabil, räumst du auf:

**Admin → System**, Kachel **🧹 Altteile von Version 1.x**

<p align="center"><img src="../images/legacy-cleanup.png" alt="Altteile entfernen" width="70%"></p>

1. **🔍 Zeigen, was entfernt würde** listet alles auf und ändert nichts.
2. **🧹 Altteile entfernen** und Abfrage bestätigen.

Entfernt werden:

- die Programme `MMDVMHost`, `DMRGateway` und `MMDVMCal` samt Quellen in `/usr/local/src/g4klx`
- ihre Dienste `mmdvmhost.service` und `dmrgateway.service`
- der MQTT-Broker **mosquitto**, aber nur, wenn ihn nichts anderes auf dem Pi nutzt
- die Build-Pakete `libmosquitto-dev` und `nlohmann-json3-dev` sowie das Python-Paket `paho-mqtt`
- die ini-Dateien von 1.x (als Sicherung in `data/backup/ini-1x-<Datum>.tar.gz`) und ihre alten Protokolle

Das geht nur, wenn n8radio läuft und Live-Daten liefert. Sonst bleibt alles, wie es ist. Danach gibt es **keinen Rückweg zu 1.x** mehr ohne neue Installation.

Auf der Konsole:

```bash
sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --dry-run   # nur zeigen
sudo /opt/n8hotspot/scripts/cleanup-legacy.sh --yes       # entfernen
```

## 3. Optional: N8-DMR-Modem schreiben

Die bisherige Modem-Firmware (MMDVM_HS) läuft mit 2.0 weiter. Die eigene Firmware **N8-DMR-Modem** ist kleiner, hat stabilere Puffer, eine genauere Frequenz, einen Watchdog und meldet Diagnosewerte. So geht es: [Modem-Firmware](firmware.md).

## Zurück zu 1.x

Geht beim Update etwas schief, kehrt der Hotspot von selbst zur alten Version zurück (Schritt 5 oben). Von Hand geht es, solange die Altteile nicht entfernt sind:

```bash
cd /opt/n8hotspot
sudo git log --oneline | grep -m1 "1\.14"                 # Commit der letzten 1.x suchen
sudo systemctl disable --now n8radio
echo legacy | sudo tee data/backend
sudo systemctl enable --now mosquitto dmrgateway mmdvmhost
sudo git reset --keep <Commit>
sudo systemctl restart n8hotspot
```

Die Einstellungen bleiben, weil sie in der Datenbank liegen. Schalte danach automatische Updates aus, sonst kommt 2.0 beim nächsten Update wieder.

## Neuinstallation

Eine frische Installation von 2.0 baut nichts mehr aus Quellen und ist deshalb in wenigen Minuten fertig: [Installation](installation.md).

---

Weiter: [🎛️ Kalibrierung](kalibrierung.md)
