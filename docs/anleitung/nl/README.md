# 📘 N8 Hotspot – Stap voor stap

<sub>Taal: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · **🇳🇱 Nederlands** · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

De N8 Hotspot maakt van een Raspberry Pi met modem-hat een DMR-hotspot: eigen radiodienst, eigen modemfirmware en een webinterface. Deze handleiding leidt u door de eerste stappen.

> 💡 De gele cijfers in de afbeeldingen horen bij de cijfers in de tekst.

## Inhoud

1. [Installeren](#1-installeren)
2. [Aanmelden](#2-aanmelden)
3. [Eigen wachtwoord instellen](#3-eigen-wachtwoord-instellen)
4. [Taal kiezen](#4-taal-kiezen)
5. [Het station invoeren](#5-het-station-invoeren)
6. [Het modem instellen](#6-het-modem-instellen)
7. [Verbinden met de DMR-server](#7-verbinden-met-de-dmr-server)
8. [De frequentie kalibreren](#8-de-frequentie-kalibreren)
9. [Bijwerken](#9-bijwerken)
10. [Het live-dashboard](#10-het-live-dashboard)
11. [HTTPS inschakelen](#11-https-inschakelen)
12. [Wifi instellen](#12-wifi-instellen)
13. [Zendamateur of PMR446 en CPS-profielen](#13-zendamateur-of-pmr446-en-cps-profielen)

## 1. Installeren

Het eenvoudigst is de kant-en-klare DietPi-image: op een SD-kaart schrijven, in de Raspberry Pi steken, opstarten. Of op een draaiende DietPi:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Daarna is de interface bereikbaar op `http://n8-hotspot.local` (of het IP-adres).

## 2. Aanmelden

<p align="center"><img src="../img/nl/login.webp" alt="Aanmelden" width="70%"></p>

Klik rechtsboven op **🔐 Aanmelden** en meld u in het aanmeldvenster ① aan met de fabrieksaanmelding **n8schicht / n8schicht**. 👁 toont het wachtwoord, „Aangemeld blijven” bespaart de volgende keer het aanmelden.

Op een nieuwe hotspot staat de fabrieksaanmelding in het kader ① in het aanmeldvenster – één klik vult hem in. Hij verdwijnt zodra u een eigen wachtwoord hebt ingesteld.

## 3. Eigen wachtwoord instellen

<p align="center"><img src="../img/nl/password.webp" alt="Eigen wachtwoord instellen" width="70%"></p>

Zolang de fabrieksaanmelding geldt, opent **🔑 Mijn account** ① en kunnen geen instellingen worden gewijzigd. Kies een eigen gebruikersnaam en een wachtwoord van minstens 8 tekens – daarna werkt de fabrieksaanmelding niet meer.

## 4. Taal kiezen

<p align="center"><img src="../img/nl/lang.webp" alt="Taal kiezen" width="70%"></p>

Rechtsboven opent **🌐 NL ▾** ① het taalmenu ② met negen talen. De keuze geldt direct en voor alle N8-interfaces op deze server. Bij het eerste bezoek wordt de taal van de browser gebruikt.

## 5. Het station invoeren

<p align="center"><img src="../img/nl/station.webp" alt="Het station invoeren" width="100%"></p>

In het beheergedeelte onder **📡 Bedrijf → ⚙️ Instellingen → 📻 Station** ① voert u roepnaam, DMR-ID en locatie in ②. Twee cijfers als hotspot-achtervoegsel maken de hotspot-ID uniek als u meerdere apparaten hebt.

## 6. Het modem instellen

<p align="center"><img src="../img/nl/modem.webp" alt="Het modem instellen" width="100%"></p>

Onder **📡 Modem** ① kiest u het modemboard ② – dat vult poort, snelheid en simplex/duplex in. **Het modem zoeken** vindt de poort zelf. Voer daarna zend- en ontvangstfrequentie in; bij simplex zijn beide gelijk.

## 7. Verbinden met de DMR-server

<p align="center"><img src="../img/nl/network.webp" alt="Verbinden met de DMR-server" width="100%"></p>

Onder **🛰️ DMR-netwerk** ① kiest u de server uit de lijst ② (vult naam, adres en poort in) en voert u het wachtwoord in – bij de N8schicht uw FreeRadioID.net-wachtwoord voor volledige toegang.

## 8. De frequentie kalibreren

<p align="center"><img src="../img/nl/cal.webp" alt="De frequentie kalibreren" width="100%"></p>

Onder **🎛️ Kalibratie** ① vindt u de frequentie-offset van uw modem ②: druk op **Starten**, zend met uw portofoon op de hotspotfrequentie en druk op **🔎 Automatisch zoeken** – of verschuif de offset zelf met de knoppen tot de BER het laagst is (bij voorkeur onder 1 %). De hotspot blijft intussen werken. Daarna **Opslaan en afronden**.

## 9. Bijwerken

<p align="center"><img src="../img/nl/update.webp" alt="Bijwerken" width="100%"></p>

Onder **🖥️ Systeem → ⬆️ Update** ① ziet u de geïnstalleerde versie en of GitHub een nieuwere heeft ②. **⬆️ Update nu installeren** downloadt hem, controleert daarna de webinterface en zet bij een fout automatisch de vorige versie terug. Hiervoor is geen wachtwoord nodig.

## 10. Het live-dashboard

<p align="center"><img src="../img/nl/dash.webp" alt="Live-dashboard" width="100%"></p>

De live-weergave is opgebouwd zoals in de N8 Client: links de **stations** ④, in het midden de **radio**, rechts de **gebeurtenissen** ⑤ als een chat. **🎨** ① kiest een van zeven radio-ontwerpen, **🧩** ② de indeling (standaard, cockpit, meldkamer), en een klik op de titel van de weergave ③ wisselt tussen BER live, S-meter, waterval en RSSI-oscilloscoop. Je keuze blijft in je browser; de beheerder stelt de standaard voor iedereen in onder **🎨 Weergave**. Op de telefoon wissel je bovenaan tussen radio, stations en gebeurtenissen.

## 11. HTTPS inschakelen

<p align="center"><img src="../img/nl/https.webp" alt="HTTPS" width="100%"></p>

Onder **🌐 Netwerk, poorten en domeinen → 🔒 HTTPS** ① zie je of de versleutelde webinterface draait ② – bij een normale installatie op `https://n8-hotspot.local`. De hotspot maakt zijn eigen certificaat; de browser vraagt één keer of je het vertrouwt. Vergelijk de **SHA-256**-vingerafdruk ② met die in je browser. Open de pagina daarna met `https://` en zet **Alleen HTTPS** ③ aan – vanaf dan gaat alles versleuteld. Heb je een domein, installeer dan rechts een eigen certificaat.

## 12. Wifi instellen

<p align="center"><img src="../img/nl/wifi.webp" alt="Wifi instellen" width="100%"></p>

Onder **🌐 Netwerk, poorten en domeinen → 📶 Wifi** ① zie je bovenaan met welk netwerk de hotspot nu verbonden is ⑥. **🔍 Netwerken zoeken** ② toont alle netwerken binnen bereik met signaal, kanaal en versleuteling. Klik bij je netwerk op **📶 Verbinden** ③, vul het wachtwoord in ④ en bevestig met **📶 Verbinden** ⑤. De hotspot slaat het netwerk op, verbindt en controleert de verbinding – lukt het niet (bijv. verkeerd wachtwoord), dan herstelt hij na uiterlijk ongeveer 1½ minuut zelf de oude instelling. Verderop orden je de **wifi-profielen** (het bovenste binnen bereik wint), stel je een **vast IP-adres** of de **landcode** in.

## 13. Zendamateur of PMR446 en CPS-profielen

<p align="center"><img src="../img/en/cps.webp" alt="Zendamateur of PMR446 en CPS-profielen" width="100%"></p>

Onder **📟 CPS & werkwijze** kiest u de werkwijze: **🎙️ Zendamateur** ① – alles wat de hardware kan – of **📻 PMR446** ② – alleen de 16 DMR446-kanalen, simplex, hoogstens 500 mW. Freenet en analoge FM ③ zijn met deze hardware niet mogelijk; ze staan grijs met de reden. Bij ④ ziet u frequentie, kanaal en het zendvermogen van het bord naast de grens. Verderop kiest u kanalen uit frequentieplannen, laadt u de **RepeaterMap** (waarschuwing als een repeater uw frequentie gebruikt) en bewaart u alle instellingen als **CPS-profiel** (`.n8cps`) – ook bruikbaar in de N8 Image-Builder.

📖 Meer (Duits): [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Uitgebreide beschrijving (Duits): [docs/de/installation.md](../../../docs/de/installation.md)
