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
4. **🔎 Automatisch finden.** Der Hotspot misst zuerst grob von −1000 bis +1000 Hz in Schritten von 200 Hz und dann fein in 25-Hz-Schritten um das beste Ergebnis. Er nimmt die **Mitte des Bereichs mit der kleinsten BER**. Das ist robuster als der eine beste Punkt, falls der Quarz noch etwas wandert. Die Suche dauert etwa eine Minute. Lässt du die Taste los, wartet sie bis zu 8 Sekunden mit dem Hinweis „Warte auf ein Signal“ und bricht danach ab.
5. **💾 Speichern & beenden.** Der neue Offset gilt sofort. Ist „RX-Offset auch für TX übernehmen“ angehakt (Vorgabe bei Simplex-Hotspots, die nur einen Quarz haben), wird er auch als TX-Offset gespeichert.

<p align="center"><img src="../images/cal-sweep.png" alt="Automatische Suche mit Messkurve" width="55%"></p>

Die Kurve zeigt jeden Messpunkt. Die grüne gestrichelte Linie ist das Ergebnis, die Farbe der Punkte die Bewertung der BER.

## Empfang – von Hand

Statt der automatischen Suche kannst du den Offset auch selbst verschieben: mit den Knöpfen **−100 … +100** oder dem Schieberegler (±2 kHz; über das Eingabefeld unter *Einstellungen → Modem* bis ±10 kHz). Jede Änderung wirkt sofort, die BER-Anzeige beginnt neu. Ziel ist eine BER **unter 1 %**, besser nahe 0 %.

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
| Automatisch | – | Grob- und Feinsuche mit Kurve |
| Senden | mehrere Testmodi | 1031-Hz-Testsignal, zeitlich begrenzt |

Ein Firmware-Update ist während der Kalibrierung gesperrt, die Kalibrierung während eines laufenden Gesprächs ebenso.

---

Weiter: [📟 Modem-Firmware](firmware.md)
