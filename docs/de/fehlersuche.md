# 🩺 Fehlersuche

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · [Kalibrierung](kalibrierung.md) · [Modem-Firmware](firmware.md) · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · **Fehlersuche**

---

## Die häufigsten Fälle

| Symptom | Ursache | Lösung |
|---|---|---|
| **Modem** gelb | Der Funkdienst öffnet das Modem gerade oder bekommt keine Antwort; er versucht es mit wachsender Pause (2 bis 30 s) immer wieder | Port unter *Einstellungen → Modem* prüfen; *Admin → System → Dienste* → n8radio **↻ Neu starten**; `journalctl -u n8radio` |
| **✕ Modem** rot | falscher Port, Board nicht gesteckt, serielle Konsole oder Bluetooth belegen `/dev/ttyAMA0` | *Einstellungen → Modem → 🔍 Suchen*: zeigt, wo ein Modem antwortet, und trägt den Port mit **Wählen** ein. Nach der Installation einmal neu starten. |
| Modem-Suche findet nichts / *keine Berechtigung* | Weboberfläche nicht in der Gruppe `dialout`, Login-Konsole auf dem Port, oder der Funkdienst hält den (falschen) Port | In der Suche **Modem freigeben & suchen**; *Admin → System → 🔐 Berechtigungen & sudo* → **Korrigieren**, oder einmal `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms` |
| **✕ N8schicht: password wrong** | falsches Passwort beim Server | *Einstellungen → DMR-Netz → Passwort*: bei der N8schicht das FreeRadioID-Passwort oder das Gast-Passwort |
| **✕ N8schicht: login** | Der Server kennt die ID nicht oder lässt sie nicht zu | DMR-ID und Hotspot-Suffix prüfen (*Station*) |
| **✕ N8schicht: config** | Die ID ist schon verbunden, z. B. ein zweiter Hotspot mit gleicher ID | anderes Hotspot-Suffix nehmen |
| **✕ N8schicht: timeout** | Server nicht erreichbar | Internet, Adresse und Port prüfen; ausgehendes UDP darf nicht gesperrt sein |
| Nach dem Umstieg auf 2.0: Verbindung zum DMR-Server bricht alle 20–70 s ab, Modem flackert | Umstellung von 1.x nur halb fertig: DMRGateway meldet sich mit derselben ID an, MMDVMHost greift nach dem Modem | Ab 2.1.1 bringt **Keep-Alive** die Umstellung innerhalb einer Minute selbst zu Ende. Sofort: *Admin → System → 🔐 Berechtigungen & sudo* → **Korrigieren**, oder `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms`. Siehe [Umstieg auf 2.0](update-2.0.md) |
| Update-Dialog meldet „zurückgenommen“, die neue Version läuft aber | Dialog hat vor 2.1.1 nur 20 s auf den Neustart gewartet | Seite neu laden; ab 2.1.1 wartet der Dialog auf die neue Version |
| Firmware schreiben bricht bei 1 % ab (*No such file or directory*) | n8radio war gestoppt (bis 2.1.1) | ab 2.1.2 behoben; danach n8radio unter *Dienste* wieder starten |
| Hotspot empfängt schlecht, BER hoch | Frequenz-Offset | [Kalibrierung](kalibrierung.md) mit **🔎 Automatisch finden** |
| Nach einer Kalibrierung gar kein DMR mehr (weder Empfang noch Senden) | Offset falsch gespeichert, oft mehrere kHz daneben | Admin → Kalibrierung → **↩ Zurück auf vorherigen Offset**; bei Firmware mit AFC den RX-Offset nicht per Suche ändern ([Kalibrierung](kalibrierung.md#firmware-mit-afc-z-b-mmdvm_hs_hat-mit-wpsd-firmware)) |
| Firmware-Update: *no answer from the bootloader* | BOOT0/Reset nicht an GPIO 20/21, Bluetooth oder Konsole auf `ttyAMA0`, oder USB-Board | Unter **🔌 Weg in den Bootloader** Pins, Schnittstelle oder Weg ändern (notfalls **Von Hand** mit BOOT0-Jumper), Berechtigungen korrigieren; Schreiben lässt sich immer wiederholen. Siehe [Modem-Firmware](firmware.md) |
| Firmware-Update: *Kein Zugriff auf die GPIO-Pins* oder *GPIO 20 (BOOT0) bleibt low* | Weboberfläche nicht in der Gruppe `gpio`, `/dev/gpiomem` nur für root, `pinctrl` fehlt, oder falscher Pin | *Admin → System → 🔐 Berechtigungen & sudo* → **Korrigieren**, danach die Weboberfläche neu starten; die Live-Anzeige der GPIO-Pins zeigt, was fehlt. Siehe [Modem-Firmware](firmware.md#-gpio-pins-live-und-gpio-rechte) |
| Firmware-Update: *BOOT0 ist bei diesem Board vermutlich nicht mit GPIO 20 verbunden* | Hat-Klon ohne Verbindung von BOOT0 zur Stiftleiste; der Reset funktioniert, das Modem startet aber immer seine normale Firmware | Weg **✋ Von Hand (BOOT0-Jumper)**: BOOT0 auf dem Board auf 1 stellen (Lötbrücke/Jumper), Schreiben, danach zurück auf 0. Oder den richtigen BOOT0-Pin eintragen. Siehe [Modem-Firmware](firmware.md) |
| Frequenz nach Firmware-Update weit daneben | falsche TCXO-Variante (14,7456 statt 12,288 MHz oder umgekehrt) | Variante mit dem TCXO deines Boards erneut schreiben |
| D-APRS: *no valid callsign* | Rufzeichen fehlt oder ist `N0CALL` | Rufzeichen unter *Einstellungen → Station* |
| D-APRS: Funkgerät erscheint nicht | Funkgerät sendet kein GPS im Sprachruf, oder seine ID steht nicht in der ID-Liste | GPS im Funkgerät einschalten, ID-Liste aktualisieren. Siehe [GPS & D-APRS](gps-aprs.md) |
| Nur Gast-Talkgroups gehen | mit dem Gast-Passwort angemeldet | persönliches Passwort von [FreeRadioID.net](https://freeradioid.net) eintragen |
| **✕ Live-Daten** | Browser hat die Verbindung verloren, oder der Dienst `n8hotspot` läuft nicht | Seite neu laden; `sudo systemctl status n8hotspot` |
| Keine Live-Daten, aber Hotspot funktioniert | Weboberfläche erreicht den Funkdienst nicht (`data/radio.sock`) | *Admin → System → Dienste* → n8radio **↻ Neu starten**; `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms` |
| Keine Avatare | Station nicht bei FreeRadioID.net registriert (kein FRID), kein eigenes Bild dort hinterlegt, Avatare abgeschaltet oder kein Internet | *System → FreeRadioID.net*: Zahl der registrierten IDs; *Einstellungen → FreeRadioID.net → Avatare zeigen*; *System → ⟳ Jetzt aktualisieren* |
| Rufzeichen statt Namen fehlen | ID-Liste noch nicht geladen | *System → DMR-ID-Liste → ⟳ Jetzt aktualisieren*; braucht Internet |
| Frisches Image: Weboberfläche kommt nie hoch, `install.sh` hört bei **5/6 Dienste** ohne Meldung auf | Bis 3.2.0 brach die Installation auf einem neuen System still ab (die Dienst-Unit gab es noch nicht) | Ab 3.2.1 behoben. Auf dem Pi: `cd /opt/n8hotspot && sudo git pull && sudo ./scripts/install.sh` – übernimmt auch die Einstellungen aus dem Image-Builder. Oder Image neu bauen ([Installation hängt](#installation-hängt-oder-bricht-ab)) |
| Nach `install.sh`: *Keep-Alive fehlt*, *Freigaben /etc/sudoers.d/n8hotspot-n8admin fehlen* | Bis 3.2.1 brach das Einrichten auf neuen Systemen vorzeitig ab | Ab 3.2.2 behoben: `cd /opt/n8hotspot && sudo git pull && sudo ./scripts/n8-admin.sh fix-perms` |
| `reboot` meldet *Call to Reboot failed: Unit dbus-org.freedesktop.login1.service failed to load properly … File exists* | DietPi läuft ohne systemd-logind | harmlos, der Pi startet trotzdem neu (SSH-Verbindung bricht ab). Sonst `sudo systemctl reboot --force` |
| `http://n8-hotspot.local` geht nicht | Gerät oder Router ohne mDNS (Bonjour) | IP aus dem Router nehmen; Windows braucht ggf. die Bonjour-Dienste |

## Passwort vergessen

Per SSH auf dem Pi:

```bash
cd /opt/n8hotspot
sudo -u n8hotspot env N8HS_DATA=/opt/n8hotspot/data ./venv/bin/python -m n8hotspot reset-password n8schicht
```

Damit setzt du ein neues Passwort für den Benutzer, entsperrst ihn und beendest seine Sitzungen. Gibt es den Benutzer nicht, wird er als Admin angelegt. Statt `n8schicht` geht jeder andere Benutzername.

## Logs ansehen

```bash
journalctl -u n8radio -n 100 --no-pager                         # Funkdienst (Modem, DMR-Server, GPS, D-APRS)
journalctl -u n8hotspot -n 100 --no-pager                       # Weboberfläche
cat /var/log/n8hotspot-firstboot.log                            # erster Start des Images
```

Im Browser: **Admin → Logs** (live) und dort **Show system journal**.

## Installation hängt oder bricht ab

Ab 3.3.0 richtet sich ein frisches Image komplett selbst ein und versucht es nach einem Fehler beim **nächsten Start
automatisch noch einmal** (bis zu fünfmal) – meist genügt also: Netzwerk prüfen, Strom aus und wieder an. Den Stand zeigt der
Login-Bildschirm am Pi (Bildschirm anschließen) oder `status.json` (unten).

Ab 3.2.1 meldet `install.sh` jeden Abbruch mit Zeile und Befehl, z. B. `✗ Abbruch in scripts/install.sh Zeile 131 (Exit 2): …`.
Zum Selbsttesten per SSH auf dem Pi:

```bash
cat /var/log/n8hotspot-firstboot.log                  # was der erste Start gemacht hat (endet mit „✅ Ersteinrichtung fertig“?)
cat /var/lib/n8hotspot-firstboot/status.json          # Stand: Schritt, Meldung, Versuch (ab 3.3.0)
sudo N8_FB_FORCE=1 /opt/n8hotspot/scripts/firstboot.sh --no-reboot   # Ersteinrichtung noch einmal von Hand
tail -50 /var/log/n8hotspot-install.log               # Ausgabe aller Installationsläufe
sudo bash -x /opt/n8hotspot/scripts/install.sh 2>&1 | tail -40   # jeden Befehl mitschreiben – die letzte Zeile mit + ist der Übeltäter
systemctl status n8hotspot n8radio --no-pager         # laufen die Dienste?
journalctl -u n8hotspot -u n8radio -b -n 80 --no-pager
ss -ltnp | grep -E ':80 |:443 '                       # hört die Weboberfläche auf Port 80/443?
sudo /opt/n8hotspot/scripts/n8-admin.sh check-perms   # Berechtigungen, sudo, Dienste
```

Nach einem fehlgeschlagenen ersten Start liegen die Einstellungen aus dem Image-Builder (Rufzeichen, DMR-ID, Admin) noch als
`n8hotspot-setup.json` auf der Boot-Partition; ein erneuter Lauf von `install.sh` übernimmt sie ab 3.2.1 selbst.

## Sichern und wiederherstellen

Alles Wichtige steckt in `/opt/n8hotspot/data/n8hotspot.db`. Zum Sichern braucht es das Paket `sqlite3`:

```bash
sudo apt install sqlite3
sudo sqlite3 /opt/n8hotspot/data/n8hotspot.db ".backup '/home/dietpi/n8hotspot-$(date +%F).db'"
```

**Wiederherstellen:** Dienst stoppen (`sudo systemctl stop n8hotspot`), Datei zurückkopieren, Besitzer setzen (`sudo chown n8hotspot: /opt/n8hotspot/data/n8hotspot.db`) und Dienst starten. Die ini-Dateien schreibt N8-Hotspot beim Start neu.

## Neu installieren, ohne Daten zu verlieren

```bash
sudo N8_SKIP_BUILD=1 /opt/n8hotspot/scripts/install.sh
```

Datenbank und Einstellungen bleiben erhalten.

---

[← Zurück zur Übersicht](../../readme.md)
| Knöpfe unter *System → Dienste* tun nichts / *sudo: a password is required* | sudo-Regel des N8 Admin-Kits fehlt (z. B. direkt nach dem Update von 1.4.x) | einmal `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms` |
| *Update jetzt* bricht ab: *von Hand geänderte Dateien* | im Programmordner wurde etwas geändert | `cd /opt/n8hotspot && sudo git status`, Änderungen sichern, `sudo git stash`, erneut |
| Update zurückgenommen | die neue Version antwortete nicht innerhalb von 90 s | *Admin → Updates → 📜 Update-Protokoll*, `journalctl -u n8hotspot -n 80` |
