# 🎛️ Kalibrierung

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Live & Statistik](bedienung.md) · [Adminbereich](adminbereich.md) · [Updates](updates.md) · [Umstieg auf 2.0](update-2.0.md) · **Kalibrierung** · [Modem-Firmware](firmware.md) · [GPS & D-APRS](gps-aprs.md) · [FreeRadioID](freeradioid.md) · [Technik](technik.md) · [Fehlersuche](fehlersuche.md)

---

Die Quarze billiger Hotspot-Boards weichen oft einige hundert Hertz ab. Der Hotspot läuft dann zwar, aber mit hoher Bitfehlerrate (**BER**), abgehackter Sprache oder gar nicht. Die Kalibrierung findet den **Offset** und trägt ihn als RX- und TX-Offset ein.

Seit **2.0** misst der Funkdienst **n8radio** selbst. Es wird nichts mehr gestoppt und kein Programm wie MMDVMCal gestartet. Das Modem bleibt offen, nur die Gespräche aus dem Netz pausieren, solange gemessen wird. Jeder empfangene Sprach-Burst wird mit der Fehlerkorrektur von DMR geprüft, die BER erscheint vier Mal pro Sekunde. Einen neuen Offset stellt das Modem in Millisekunden um, ohne Neustart.

<p align="center">
  <img src="../images/admin-cal.png" alt="Kalibrierung" width="72%">
  &nbsp;
  <img src="../images/cal-mobile.png" alt="Kalibrierung am Smartphone" width="22%">
</p>

## Empfang (RX-Offset) – automatisch

1. **Funkgerät vorbereiten:** ein Simplex-Kanal auf der Hotspot-Frequenz, mit dem **Farbcode des Hotspots** (steht links unter „Farbcode“), beliebige Talkgroup.
2. **Admin → Betrieb → Kalibrierung**, Reiter **Empfang (RX-Offset)**, **▶ Start**.
3. **Sendetaste drücken und halten.** Sprechen ist nicht nötig. Rechts erscheint die BER groß, darunter der Verlauf.
4. **🔎 Automatisch finden.** Vorgabe ist **±5 kHz in 50-Hz-Schritten**. Du kannst auch einen anderen **Suchbereich** (±500 Hz, ±1 kHz, ±2 kHz, ±5 kHz oder ±10 kHz) und andere **Schritte** (1, 5, 10, 50, 100, 500 oder 1000 Hz) wählen. Der Hotspot misst zuerst ein grobes Raster über den ganzen Bereich (höchstens 21 Punkte, je 4 Bursts) und verfeinert dann Stufe für Stufe um das beste Ergebnis bis zur gewählten Schrittweite (letzte Stufe je 12 Bursts). Unter den Feldern steht, wie viele Messungen es werden und wie lange es etwa dauert.

   **Schnell auch über ±5 kHz:** Ein Offset, bei dem das Modem nichts dekodiert, kostet nur gut eine halbe Sekunde. Er wird als **„kein Sync“** markiert (graue Kästchen in der Kurve), und die Suche geht sofort weiter. Sie wartet dort nicht mehr auf ein Signal. Steht der Hotspot so weit daneben, dass beim aktuellen Offset gar nichts ankommt (mehr als etwa ±1,5 kHz), startet die Suche nach 3 Sekunden trotzdem und findet den Offset im groben Raster.

   **RSSI beim Empfang:** Zu jedem Messpunkt speichert der Hotspot neben der BER auch die **Signalstärke (RSSI)**. Sie erscheint als gelbe gestrichelte Linie in der Kurve. Am Ende nimmt er den **breitesten Bereich mit der kleinsten BER**. Sind zwei Bereiche gleich gut, gewinnt der mit dem stärkeren Signal. Innerhalb des Bereichs rückt die Mitte etwas zur stärkeren Seite. Das ist robuster als der eine beste Punkt, falls der Quarz noch etwas wandert. Das Ergebnis zeigt Offset, BER, RSSI und die Dauer der Suche.

   Lässt du die Taste während der Feinsuche los, wartet die Suche bis zu 8 Sekunden und nimmt dann das Beste aus dem bisher Gemessenen.

   | Suchbereich · Schritte | Stufen | Messungen | Dauer |
   |---|---|---|---|
   | ±5 kHz · 50 Hz (Vorgabe) | 500 → 100 → 50 Hz | etwa 31 | etwa 20 s |
   | ±1 kHz · 50 Hz | 100 → 50 Hz | etwa 23 | etwa 25 s |
   | ±10 kHz · 1 Hz | 1000 → 500 → 100 → 50 → 10 → 5 → 1 Hz | etwa 51 | etwa 30–40 s |

   > 💡 Das N8-DMR-Modem stellt die Frequenz in etwa **56-Hz-Schritten** ein (ADF7021 mit TCXO 14,7456 MHz auf 70 cm). Schritte unter 50 Hz messen deshalb dieselbe Einstellung mehrfach und machen das Ergebnis ruhiger, aber nicht genauer.
5. **💾 Speichern & beenden.** Der neue Offset gilt sofort. „RX-Offset auch für TX übernehmen“ ist ab 2.7.1 **standardmäßig aus**. Hake es nur an, wenn du sicher bist, dass Empfangs- und Sendeseite denselben Fehler haben. Nach einer fehlgeschlagenen oder unklaren Suche lässt es sich gar nicht anhaken.

   > ⚠️ **Schutz vor falschen Offsets:** Ist die automatische Suche fehlgeschlagen oder unklar, oder ändert sich ein Offset um **mehr als 1 kHz**, fragt der Hotspot vor dem Speichern mit einer deutlichen Warnung nach. Ein falscher Offset legt DMR-Empfang und -Senden lahm. Im Zweifel **✕ Verwerfen**.

   <p align="center"><img src="../images/cal-save-warning.png" alt="Warnung vor dem Speichern" width="70%"></p>

### Firmware mit AFC (z. B. MMDVM_HS_Hat mit WPSD-Firmware)

Manche Modem-Firmware gleicht Frequenzfehler beim Empfang selbst aus (AFC). Sie dekodiert dann über mehrere Kilohertz mit fast gleicher BER. Am echten Hotspot waren es 1,6–4 % bei 5 Hz, 325 Hz und 4000 Hz. Die Kurve ist flach, und jeder „beste“ Punkt wäre Zufall. Der Hotspot erkennt das, wenn über mindestens 4 kHz dekodiert wird oder die BER über mindestens 1,5 kHz fast gleich gut ist. Dann:

- wählt er **keinen** RX-Offset und stellt den bisherigen wieder ein,
- zeigt er „⚠️ Dekodierbar … – das Modem gleicht Frequenzfehler selbst aus (AFC)“,
- übernimmt er nichts nach TX.

Kalibriere in diesem Fall den **TX-Offset mit dem Testton** (siehe unten) und lass den RX-Offset, wie er war.

### ↩ Zurück auf vorherigen Offset

Bei jedem Speichern merkt sich der Hotspot die Offsets **von vorher** (die letzten 10). Links unter den gespeicherten Offsets steht dann **↩ Zurück auf vorherigen Offset** mit den alten Werten und dem Datum. Ein Klick stellt sie wieder her und schickt sie sofort ans Modem. Eine laufende Kalibrierung endet dabei ohne Speichern. Der Schritt steht im Audit-Protokoll.

<p align="center"><img src="../images/cal-previous.png" alt="Zurück auf vorherigen Offset" width="55%"></p>

<p align="center">
  <img src="../images/cal-sweep.png" alt="Automatische Suche ±5 kHz in 50-Hz-Schritten mit RSSI" width="45%">
  &nbsp;
  <img src="../images/cal-sweep-10k.png" alt="Automatische Suche ±10 kHz in 1-Hz-Schritten" width="45%">
</p>

Die Kurve zeigt jeden Messpunkt. Die Farbe der Punkte ist die Bewertung der BER. Die gelbe gestrichelte Linie ist die RSSI, graue Kästchen unten sind Offsets ohne Sync. Die grüne gestrichelte Linie ist das Ergebnis.

## Empfang – von Hand

Statt der automatischen Suche kannst du den Offset auch selbst verschieben: mit den Knöpfen **−1000, −500, −100, −50, −10, −5, −1** und **+1 … +1000** oder dem Schieberegler (±2 kHz, bei größerem Suchbereich bis ±10 kHz). Jede Änderung wirkt sofort, die BER-Anzeige beginnt neu. Ziel ist eine BER **unter 1 %**, besser nahe 0 %.

| Farbe der BER | Bewertung |
|---|---|
| 🟢 grün, unter 1 % | gut |
| 🟡 gelb, 1–3 % | geht, besser weiter abgleichen |
| 🔴 rot, über 3 % | Offset falsch, Pegel falsch oder Signal zu schwach oder zu stark |

> 💡 **Tipp:** Funkgerät nicht direkt neben den Hotspot legen, ein bis zwei Meter Abstand und kleine Leistung. Bei Übersteuerung steigt die BER, obwohl der Offset stimmt.

## Senden (TX-Offset)

Für Duplex-Boards oder zur Kontrolle: Reiter **Senden (TX-Offset)**, **▶ Start**, Sicherheitsabfrage bestätigen. Das Modem sendet das **DMR-Testsignal 1031 Hz** auf der TX-Frequenz (ab 2.6.0 wird es dafür ausdrücklich mit `CAL_DATA 01` eingeschaltet, vorher blieb das Modem stumm), höchstens **zwei Minuten** lang (zum Schutz der Endstufe), dann hört es von selbst auf. Mit einem Messempfänger, einem SDR oder einem zweiten Funkgerät mit Frequenzanzeige verschiebst du den TX-Offset, bis keine Ablage mehr zu sehen ist.

<p align="center"><img src="../images/cal-tx.png" alt="TX-Testsignal" width="55%"></p>

> ⚠️ Nur mit Antenne oder Dummy-Load senden.

## Abbrechen

**✕ Verwerfen** beendet die Messung und stellt die gespeicherten Offsets wieder ein. Auch ein Neustart des Funkdienstes oder des Hotspots verwirft nicht gespeicherte Werte.

## Was passiert dabei?

| | 1.x (MMDVMCal) | 2.0 (n8radio) |
|---|---|---|
| MMDVMHost/DMRGateway | gestoppt | es gibt sie nicht mehr; Modem und Server-Verbindung bleiben offen |
| Netz-Gespräche | weg | pausieren, nach dem Ende sofort wieder da |
| BER | Ausgabe von MMDVMCal, etwa 1 × pro Sekunde | eigene FEC-Prüfung jedes Bursts (Golay/Hamming der AMBE+2-Rahmen), 4 × pro Sekunde |
| Offset ändern | Tastendruck, MMDVMCal setzt neu | nur die Frequenz wird neu gesetzt (SET_FREQ), kein Neustart |
| Automatisch | – | Vorgabe ±5 kHz, bis ±10 kHz, Schritte 1 … 1000 Hz, Stufensuche mit BER- und RSSI-Kurve, in etwa 20 s |
| Senden | mehrere Testmodi | 1031-Hz-Testsignal, zeitlich begrenzt |

Ein Firmware-Update ist während der Kalibrierung gesperrt, die Kalibrierung während eines laufenden Gesprächs ebenso.

---

Weiter: [📟 Modem-Firmware](firmware.md)
