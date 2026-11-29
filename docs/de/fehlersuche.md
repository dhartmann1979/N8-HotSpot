# 🩺 Fehlersuche

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · [Kalibrierung](kalibrierung.md) · [Modem-Firmware](firmware.md) · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · **Fehlersuche**

---

## Die häufigsten Fälle

| Symptom | Ursache | Lösung |
|---|---|---|
| **Modem** gelb | Der Funkdienst öffnet das Modem gerade oder bekommt keine Antwort; er versucht es mit wachsender Pause (2 bis 30 s) immer wieder | Port unter *Einstellungen → Modem* prüfen; *Admin → System → Dienste* → n8radio **↻ Neu starten**; `journalctl -u n8radio` |
| **✕ Modem** rot | falscher Port, Board nicht gesteckt, serielle Konsole oder Bluetooth belegen `/dev/ttyAMA0` | *Settings → Modem → 🔍 Find*: zeigt, wo ein Modem antwortet, und trägt den Port mit **Use** ein. Nach der Installation einmal neu starten. |
| Modem-Scan findet nichts / *no permission* | Weboberfläche nicht in der Gruppe `dialout`, Login-Konsole auf dem Port, oder der Funkdienst hält den (falschen) Port | Im Scan **Modem freigeben & suchen**; *Admin → System → 🔐 Berechtigungen & sudo* → **Korrigieren**, oder einmal `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms` |
| **✕ N8schicht: password wrong** | falsches Passwort beim Server | *Settings → DMR network → Password*: bei der N8schicht das FreeRadioID-Passwort oder das Gast-Passwort |
| **✕ N8schicht: login** | Der Server kennt die ID nicht oder lässt sie nicht zu | DMR-ID und Hotspot-Suffix prüfen (*Station*) |
| **✕ N8schicht: config** | Die ID ist schon verbunden, z. B. ein zweiter Hotspot mit gleicher ID | anderes Hotspot-Suffix nehmen |
| **✕ N8schicht: timeout** | Server nicht erreichbar | Internet, Adresse und Port prüfen; ausgehendes UDP darf nicht gesperrt sein |
| Hotspot empfängt schlecht, BER hoch | Frequenz-Offset | [Kalibrierung](kalibrierung.md) mit **🔎 Automatisch finden** |
| Firmware-Update: *no answer from the bootloader* | BOOT0/Reset nicht an GPIO 20/21, Bluetooth oder Konsole auf `ttyAMA0`, oder USB-Board | Unter **🔌 Weg in den Bootloader** Pins, Schnittstelle oder Weg ändern (notfalls **Von Hand** mit BOOT0-Jumper), Berechtigungen korrigieren; Schreiben lässt sich immer wiederholen. Siehe [Modem-Firmware](firmware.md) |
| Frequenz nach Firmware-Update weit daneben | falsche TCXO-Variante (14,7456 statt 12,288 MHz oder umgekehrt) | Variante mit dem TCXO deines Boards erneut schreiben |
| D-APRS: *no valid callsign* | Rufzeichen fehlt oder ist `N0CALL` | Rufzeichen unter *Einstellungen → Station* |
| D-APRS: Funkgerät erscheint nicht | Funkgerät sendet kein GPS im Sprachruf, oder seine ID steht nicht in der ID-Liste | GPS im Funkgerät einschalten, ID-Liste aktualisieren. Siehe [GPS & D-APRS](gps-aprs.md) |
| Nur Gast-Talkgroups gehen | mit dem Gast-Passwort angemeldet | persönliches Passwort von [FreeRadioID.net](https://freeradioid.net) eintragen |
| **✕ Live data** | Browser hat die Verbindung verloren, oder der Dienst `n8hotspot` läuft nicht | Seite neu laden; `sudo systemctl status n8hotspot` |
| Keine Live-Daten, aber Hotspot funktioniert | Weboberfläche erreicht den Funkdienst nicht (`data/radio.sock`) | *Admin → System → Dienste* → n8radio **↻ Neu starten**; `sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms` |
| Keine Avatare | Station nicht bei FreeRadioID.net registriert (kein FRID), kein eigenes Bild dort hinterlegt, Avatare abgeschaltet oder kein Internet | *System → FreeRadioID.net*: Zahl der registrierten IDs; *Settings → FreeRadioID.net → Show avatars*; *System → ⟳ Update now* |
| Rufzeichen statt Namen fehlen | ID-Liste noch nicht geladen | *System → DMR ID list → ⟳ Update now*; braucht Internet |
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
