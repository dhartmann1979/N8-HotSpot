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
4. **🔎 Automatisch finden.** Vorher wählst du **Suchbereich** (±500 Hz, ±1 kHz, ±2 kHz, ±5 kHz oder ±10 kHz) und **Schritte** (1, 5, 10, 50, 100, 500 oder 1000 Hz). Der Hotspot misst zuerst ein grobes Raster über den ganzen Bereich (höchstens 21 Punkte) und verfeinert dann Stufe für Stufe um das beste Ergebnis bis zur gewählten Schrittweite. Unter den Feldern steht, wie viele Messungen es werden und wie lange es etwa dauert. Am Ende nimmt er die **Mitte des Bereichs mit der kleinsten BER**, gerundet auf die Schrittweite. Das ist robuster als der eine beste Punkt, falls der Quarz noch etwas wandert. Lässt du die Taste los, wartet die Suche bis zu 8 Sekunden mit dem Hinweis „Warte auf ein Signal“ und bricht danach ab.

   | Suchbereich · Schritte | Stufen | Messungen | Dauer |
   |---|---|---|---|
   | ±1 kHz · 50 Hz (Vorgabe) | 100 → 50 Hz | etwa 23 | ½ Minute |
   | ±2 kHz · 10 Hz | 500 → 100 → 50 → 10 Hz | etwa 27 | ½ Minute |
   | ±10 kHz · 1 Hz | 1000 → 500 → 100 → 50 → 10 → 5 → 1 Hz | etwa 51 | 1 Minute |

   > 💡 Das N8-DMR-Modem stellt die Frequenz in etwa **56-Hz-Schritten** ein (ADF7021 mit TCXO 14,7456 MHz auf 70 cm). Schritte unter 50 Hz messen deshalb dieselbe Einstellung mehrfach und machen das Ergebnis ruhiger, aber nicht genauer. ±10 kHz brauchst du nur, wenn der Hotspot gar nichts empfängt; meist reicht ±1 kHz.
5. **💾 Speichern & beenden.** Der neue Offset gilt sofort. Ist „RX-Offset auch für TX übernehmen“ angehakt (Vorgabe bei Simplex-Hotspots, die nur einen Quarz haben), wird er auch als TX-Offset gespeichert.

<p align="center">
  <img src="../images/cal-sweep.png" alt="Automatische Suche ±2 kHz in 10-Hz-Schritten" width="45%">
  &nbsp;
  <img src="../images/cal-sweep-10k.png" alt="Automatische Suche ±10 kHz in 1-Hz-Schritten" width="45%">
</p>

Die Kurve zeigt jeden Messpunkt. Die grüne gestrichelte Linie ist das Ergebnis, die Farbe der Punkte die Bewertung der BER.

## Empfang – von Hand

Statt der automatischen Suche kannst du den Offset auch selbst verschieben: mit den Knöpfen **−1000, −500, −100, −50, −10, −5, −1** und **+1 … +1000** oder dem Schieberegler (±2 kHz, bei größerem Suchbereich bis ±10 kHz). Jede Änderung wirkt sofort, die BER-Anzeige beginnt neu. Ziel ist eine BER **unter 1 %**, besser nahe 0 %.

| Farbe der BER | Bewertung |
|---|---|
| 🟢 grün, unter 1 % | gut |
| 🟡 gelb, 1–3 % | geht, besser weiter abgleichen |
| 🔴 rot, über 3 % | Offset falsch, Pegel falsch oder Signal zu schwach oder zu stark |

> 💡 **Tipp:** Funkgerät nicht direkt neben den Hotspot legen, ein bis zwei Meter Abstand und kleine Leistung. Bei Übersteuerung steigt die BER, obwohl der Offset stimmt.

## Senden (TX-Offset)

Für Duplex-Boards oder zur Kontrolle: Reiter **Senden (TX-Offset)**, **▶ Start**, Sicherheitsabfrage bestätigen. Das Modem sendet das **DMR-Testsignal 1031 Hz** auf der TX-Frequenz, höchstens **zwei Minuten** lang (zum Schutz der Endstufe), dann hört es von selbst auf. Mit einem Messempfänger, einem SDR oder einem zweiten Funkgerät mit Frequenzanzeige verschiebst du den TX-Offset, bis keine Ablage mehr zu sehen ist.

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
| Automatisch | – | Suchbereich bis ±10 kHz, Schritte 1 … 1000 Hz, Stufensuche mit Kurve |
| Senden | mehrere Testmodi | 1031-Hz-Testsignal, zeitlich begrenzt |

Ein Firmware-Update ist während der Kalibrierung gesperrt, die Kalibrierung während eines laufenden Gesprächs ebenso.

---

Weiter: [📟 Modem-Firmware](firmware.md)
