# 📟 CPS & Funkbetrieb – Amateurfunk oder PMR446, Frequenzpläne, RepeaterMap, Profile

Seit **3.6.0** gibt es im Adminbereich unter **📡 Betrieb → 📟 CPS & Funkbetrieb** eine Programmier- und
Konfigurationsseite für den Hotspot (CPS = *Customer Programming Software*, wie bei Funkgeräten):

| Teil | Was er macht |
|---|---|
| 📶 **Betriebsart** | Umschalten zwischen **Amateurfunk** (alles, was die Hardware kann) und **PMR446** (Jedermannfunk, nur DMR446-Kanäle, Simplex, höchstens 500 mW) |
| 🗺️ **Band- und Frequenzpläne** | Mitgelieferte Pläne (PMR446, AFU 70 cm, AFU 2 m nach DARC-Bandplan), eigene Pläne als CSV oder CHIRP-Export, Kanal mit einem Klick übernehmen |
| 📡 **RepeaterMap** | Relais von repeatermap.de laden oder als Datei importieren, Relais in der Nähe anzeigen, **Warnung, wenn ein Relais deine Hotspot-Frequenz nutzt** |
| 💾 **CPS-Profile** | Alle Einstellungen und eigenen Frequenzpläne als Datei (`.n8cps`) sichern und wieder laden – mit Vorschau –, Grundeinstellungen als Profil auf dem Hotspot ablegen, ein Profil schon mit dem **N8 Image-Builder** ins Image schreiben |

<p align="center"><img src="../images/admin-cps.png" alt="CPS & Funkbetrieb" width="90%"></p>

## Was die Hardware kann – und was deshalb fehlt

N8-HotSpot steuert Hotspot-Boards mit einem **ADF7021** (MMDVM_HS_Hat, Dual Hat, ZUMspot, Nano hotSPOT, …) mit der eigenen
Firmware **N8-DMR-Modem**. Daraus ergeben sich feste Grenzen, die N8-HotSpot nicht umgehen kann:

| | |
|---|---|
| Frequenzen | Die Firmware nimmt nur **144–148, 219–225, 420–475 und 842–950 MHz** an und sperrt die Satelliten-Bereiche **145,8–146,0** und **435–438 MHz**. Die meisten Boards sind nur für **70 cm** bestückt; 2 m geht nur mit Dual-Band-Boards. |
| Betriebsart | Die Firmware kann **nur DMR** – kein analoges FM. |
| Sendeleistung | Der ADF7021 sendet laut Datenblatt höchstens etwa **+13 dBm ≈ 20 mW** (Einstellung *Sendeleistung (%)* → Stufe 0…63). |

Darum gibt es **nicht**:

- **📡 Freenet** (analog und DMR, 149,0 MHz) – 149 MHz liegt außerhalb dessen, was Boards und Firmware senden können.
- **🔊 Analog-FM** (PMR446 und Freenet) – die Firmware kann kein FM.

Beide stehen auf der Seite ausgegraut mit genau diesem Grund.

## 📶 Betriebsart umschalten

<p align="center"><img src="../images/admin-cps-pmr446.png" alt="Betriebsart PMR446" width="90%"></p>

**🎙️ Amateurfunk** – alles, was die Hardware kann: jede Frequenz, die die Firmware annimmt, Simplex und Duplex, volle Leistung.
Einzige Ausnahme: **446,0–446,2 MHz** ist PMR446 – dafür muss die Betriebsart PMR446 gewählt sein, damit deren Grenzen gelten.

**📻 PMR446 (Jedermannfunk)** – nur:

- die **16 DMR446-Kanäle** 446,00625 … 446,19375 MHz (12,5 kHz Raster) – Auswahl direkt neben der Frequenz,
- **Simplex** (Duplex und Zeitschlitz 1 aus),
- **höchstens 500 mW** – die Seite zeigt die geschätzte Leistung des Boards (z. B. *20 mW (100 %)*) neben der Grenze,
- nur mit einem **Hotspot-Board** (ADF7021). Ein MMDVM-Repeater-Board sendet über ein externes Funkgerät, dessen Leistung der
  Hotspot nicht kennt und nicht begrenzen kann – PMR446 ist dort gesperrt,
- an den DMR-Server gemeldete Leistung **0 W**.

Beim Umschalten auf PMR446 merkt sich der Hotspot deine **Amateurfunk-Frequenz, Duplex und Leistung**; beim Zurückschalten kommen
sie wieder.

**Wer prüft das?** Dreimal: die Weboberfläche (Speichern unter *Einstellungen* wird mit einer Meldung abgelehnt, wenn etwas nicht zur
Betriebsart passt), der Profil-Import und der **Funkdienst n8radio** selbst, direkt bevor die Frequenz an das Modem geht
(`band_guard` in `n8hotspot/radio/modem.py`). Steht in einer von Hand geänderten `n8radio.json` etwas anderes, sendet der Hotspot
nicht.

> ⚖️ **Rechtliches:** PMR446 ist in Deutschland per Allgemeinzuteilung der Bundesnetzagentur anmelde- und gebührenfrei, aber an
> Bedingungen geknüpft (u. a. Geräteart, Antenne, Anbindung an Netze). Prüfe selbst, ob deine Nutzung abgedeckt ist.
> N8-HotSpot setzt nur die technischen Grenzen durch.

## 🗺️ Band- und Frequenzpläne

Im Auswahlfeld stehen die mitgelieferten Pläne 📘 und deine eigenen 📗:

| Plan | Inhalt |
|---|---|
| PMR446 – DMR446-Kanäle 1–16 | 446,00625 … 446,19375 MHz |
| AFU 70 cm – DV-Simplex / Hotspot (DARC) | 430,350 (DV-Simplex-Gateways), U289–U295 (433,6125–433,6875, bemannte DV-Hotspots), 438,200–438,525 in 25-kHz-Schritten, 438,800 (Vorgabe) |
| AFU 2 m – DV-Simplex / Access-Point (DARC) | 144,8125–144,8625 MHz – nur für Dual-Band-Boards |

**Wählen** übernimmt RX/TX-Frequenz und Farbcode. Kanäle, die Betriebsart oder Hardware nicht erlauben, zeigen *nicht erlaubt*
(Mauszeiger darauf zeigt den Grund). Unter **📊 Bandplan-Übersicht** stehen die Segmente von 2 m, 70 cm, PMR446 und Freenet mit dem,
was der Hotspot dort darf. Quelle sind die DARC-Bandpläne (70 cm Stand 05/2025) – verbindlich ist immer der aktuelle Bandplan.

### Eigenen Plan importieren

Namen eintragen, **📄 CSV-Datei wählen**. Zwei Formate werden erkannt:

```
Name;RX MHz;TX MHz;CC;TS
OV-Hotspot 1;433.6125;433.6125;1;2
Relais-Ausweich;439.4125;431.8125;1;2
```

RX/TX aus Sicht des **Hotspots**; Trenner `;`, `,` oder Tab; Kopfzeile und Spalten CC/TS sind freiwillig. Außerdem ein
**CHIRP-Export** (Spalten `Name`, `Frequency`, `Duplex`, `Offset`) – Ablage `+`/`-` wird für den Hotspot umgedreht. Gleicher Name
ersetzt den alten Plan, **🗑️ Plan löschen** entfernt ihn.

## 📡 RepeaterMap

**🌐 Von repeatermap.de laden** holt die Relaisliste direkt vom Hotspot aus (`https://repeatermap.de/api.php`). Klappt das nicht
(kein Internet, Seite nicht erreichbar), die Datei im Browser herunterladen und mit **📄 Datei importieren (JSON)** einlesen – der
Browser schickt nur die Felder, die der Hotspot braucht (Rufzeichen, Ort, Locator, Betriebsart, Frequenzen, Position).

Danach:

- **Liste der Relais in der Nähe** mit Ausgabe, Eingabe, Betriebsart und Entfernung, Umkreis 10–250 km, Schalter **nur DMR**.
  Entfernungen ab der Position unter *Einstellungen → Station* (Breite/Länge; fehlt sie, steht ein Hinweis da). Relais ohne
  Koordinaten bekommen sie aus dem Locator.
- **Warnung oben auf der Seite**, wenn ein Relais im Umkreis von 100 km auf deiner Hotspot-Frequenz sendet oder empfängt
  (± 12,5 kHz) – dann besser einen anderen Kanal wählen, um es nicht zu stören.

<p align="center"><img src="../images/admin-cps-afu.png" alt="Betriebsart Amateurfunk" width="80%"></p>

## 💾 CPS-Profile – sichern, laden, voreinstellen

- **⬇️ Profil als Datei sichern** lädt eine `.n8cps`-Datei herunter: alle Einstellungen und deine eigenen Frequenzpläne.
  Passwörter (DMR-Server, APRS, Portal-Schlüssel) nur mit Haken bei **mit Passwörtern** – sonst bleiben beim Laden die Passwörter
  des Ziel-Hotspots.
- **📤 Profil-Datei laden** zeigt erst eine **Vorschau**: jede Einstellung, die sich ändert (jetzt → aus dem Profil), welche Pläne
  dazukommen und ob das Ergebnis zur Betriebsart und Hardware passt. Passt etwas nicht, lässt sich das Profil nicht laden – es ändert
  sich dann gar nichts.
- **💾 Aktuelle Einstellungen als Profil ablegen** speichert den jetzigen Stand unter einem Namen auf dem Hotspot (bis zu 30
  Profile, mit Passwörtern), z. B. *Zuhause AFU* und *PMR446 Fieldday*. **📥 Übernehmen** lädt eines (mit Vorschau), **⬇️ Datei**
  lädt es herunter, 🗑️ löscht es.

<p align="center"><img src="../images/admin-cps-profil-laden.png" alt="Vorschau beim Laden eines Profils" width="55%"></p>

Das Format ist JSON (`"format": "n8-cps"`, `"version": 1`) mit `settings` (Schlüssel wie in `n8hotspot/settings.py`) und `plans`.
Unbekannte Schlüssel (z. B. aus einer neueren Version) werden übersprungen und in der Vorschau genannt.

### Im N8 Image-Builder voreinstellen

Im Schritt **4. Hotspot** des [N8 Image-Builders](imagebuilder.md):

- **Betriebsart** *Amateurfunk* oder *PMR446* mit **PMR446-Kanal** (nur wenn die Hotspot-Daten ins Image sollen),
- **CPS-Profil voreinstellen** – eine `.n8cps`-Datei von einem anderen Hotspot. Sie kommt ins Image und wird beim ersten Start
  übernommen; Board und Modem aus dem Assistenten und die Hotspot-Daten darüber gehen vor.

<p align="center"><img src="../images/imagebuilder/04b-hotspot-pmr446-cps.png" alt="Image-Builder: PMR446 und CPS-Profil" width="85%"></p>

## Technik

| Datei | Inhalt |
|---|---|
| `n8hotspot/bandplan.py` | Hardware-Grenzen, Betriebsarten, `check()` (Regeln), `switch()`, mitgelieferte Pläne, CSV/CHIRP- und RepeaterMap-Parser, Konfliktsuche |
| `n8hotspot/cps.py` | Profile (Export, Vorschau, Laden, gespeicherte Profile), eigene Pläne, RepeaterMap-Daten (Tabellen `cps_profiles`, `cps_plans`, `cps_repeaters`) |
| `n8hotspot/settings.py` | Felder `band.mode` und `band.afu_*`; jede Änderung an Frequenz, Duplex, Board, Leistung oder Betriebsart läuft durch `bandplan.check()` |
| `n8hotspot/radio/modem.py` | `band_guard()` – letzte Prüfung vor `SET_FREQ` im Funkdienst |
| `static/cps.js` | die Seite (CSP-konform mit `data-click`/`data-change`) |
| `imagebuilder/lib/core/config.dart` | Betriebsart, PMR446-Kanal und CPS-Profil im Image (`cps` in `n8hotspot-setup.json`) |

API (nur Admins): `GET /api/admin/cps`, `POST /api/admin/cps/mode`, `…/channel`, `…/plan/import`, `…/plan/delete`,
`…/repeaters/fetch`, `…/repeaters/import`, `…/repeaters/clear`, `GET …/repeaters?radius=&dmr=`, `GET …/export?secrets=`,
`POST …/preview`, `…/apply`, `…/profiles/save|apply|preview|delete`, `GET …/profiles/download?name=`. Jede Änderung steht im
Protokoll (`cps_changed`, `cps_export`).

Tests: `tests/test_cps.py`, `imagebuilder/test/config_test.dart`.
