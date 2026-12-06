# 📘 N8 Hotspot – Steg för steg

<sub>Språk: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · **🇸🇪 Svenska** · [🇳🇱 Nederlands](../nl/README.md) · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

N8 Hotspot gör en Raspberry Pi med modemkort till en DMR-hotspot: egen radiotjänst, egen modemfirmware och ett webbgränssnitt. Denna guide tar dig genom de första stegen.

> 💡 De gula siffrorna i bilderna hör till siffrorna i texten.

## Innehåll

1. [Installera](#1-installera)
2. [Logga in](#2-logga-in)
3. [Sätt ett eget lösenord](#3-sätt-ett-eget-lösenord)
4. [Välj språk](#4-välj-språk)
5. [Ange stationen](#5-ange-stationen)
6. [Ställ in modemet](#6-ställ-in-modemet)
7. [Anslut till DMR-servern](#7-anslut-till-dmr-servern)
8. [Kalibrera frekvensen](#8-kalibrera-frekvensen)
9. [Uppdatera](#9-uppdatera)
10. [Live-dashboarden](#10-live-dashboarden)
11. [Slå på HTTPS](#11-slå-på-https)
12. [Ställ in WLAN](#12-ställ-in-wlan)
13. [Amatörradio eller PMR446 och CPS-profiler](#13-amatörradio-eller-pmr446-och-cps-profiler)

## 1. Installera

Enklast är den färdiga DietPi-avbilden: skriv den till ett SD-kort, sätt in det i Raspberry Pi, starta. Alternativt på en körande DietPi:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Därefter nås gränssnittet på `http://n8-hotspot.local` (eller IP-adressen).

## 2. Logga in

<p align="center"><img src="../img/sv/login.webp" alt="Logga in" width="70%"></p>

Klicka på **🔐 Logga in** uppe till höger och logga in i inloggningsfönstret ① med fabriksinloggningen **n8schicht / n8schicht**. 👁 visar lösenordet, ”Förbli inloggad” sparar inloggningen nästa gång.

På en ny hotspot visas fabriksinloggningen i rutan ① direkt i inloggningsfönstret – ett klick fyller i den. Den försvinner när du har valt ett eget lösenord.

## 3. Sätt ett eget lösenord

<p align="center"><img src="../img/sv/password.webp" alt="Sätt ett eget lösenord" width="70%"></p>

Så länge fabriksinloggningen gäller öppnas **🔑 Mitt konto** ① och inga inställningar kan ändras. Välj ett eget användarnamn och ett lösenord på minst 8 tecken – därefter fungerar fabriksinloggningen inte längre.

## 4. Välj språk

<p align="center"><img src="../img/sv/lang.webp" alt="Välj språk" width="70%"></p>

Uppe till höger öppnar **🌐 SV ▾** ① språkmenyn ② med nio språk. Valet gäller direkt och för alla N8-gränssnitt på denna server. Vid första besöket används webbläsarens språk.

## 5. Ange stationen

<p align="center"><img src="../img/sv/station.webp" alt="Ange stationen" width="100%"></p>

I adminområdet under **📡 Drift → ⚙️ Inställningar → 📻 Station** ① anger du anropssignal, DMR-ID och plats ②. Två siffror som hotspot-suffix gör hotspot-ID:t unikt om du har flera enheter.

## 6. Ställ in modemet

<p align="center"><img src="../img/sv/modem.webp" alt="Ställ in modemet" width="100%"></p>

Under **📡 Modem** ① väljer du modemkortet ② – det fyller i port, hastighet och simplex/duplex. **Hitta modemet** hittar porten själv. Ange sedan sänd- och mottagningsfrekvens; vid simplex är de lika.

## 7. Anslut till DMR-servern

<p align="center"><img src="../img/sv/network.webp" alt="Anslut till DMR-servern" width="100%"></p>

Under **🛰️ DMR-nätverk** ① väljer du servern i listan ② (fyller i namn, adress och port) och anger lösenordet – hos N8schicht ditt FreeRadioID.net-lösenord för full åtkomst.

## 8. Kalibrera frekvensen

<p align="center"><img src="../img/sv/cal.webp" alt="Kalibrera frekvensen" width="100%"></p>

Under **🎛️ Kalibrering** ① hittar du modemets frekvensoffset ②: tryck på **Starta**, sänd med din radio på hotspotens frekvens och tryck på **🔎 Hitta automatiskt** – eller flytta offseten själv med knapparna tills BER är lägst (helst under 1 %). Hotspoten fortsätter att gå under tiden. Sedan **Spara och avsluta**.

## 9. Uppdatera

<p align="center"><img src="../img/sv/update.webp" alt="Uppdatera" width="100%"></p>

Under **🖥️ System → ⬆️ Uppdatering** ① ser du den installerade versionen och om GitHub har en nyare ②. **⬆️ Installera uppdateringen nu** laddar ner den, kontrollerar sedan webbgränssnittet och återställer automatiskt den tidigare versionen om något går fel. Inget lösenord behövs för detta.

## 10. Live-dashboarden

<p align="center"><img src="../img/sv/dash.webp" alt="Live-dashboard" width="100%"></p>

Livevyn är uppbyggd som i N8 Client: **stationer** ④ till vänster, **radion** i mitten, **händelser** ⑤ som en chatt till höger. **🎨** ① väljer en av sju radiodesigner, **🧩** ② layouten (standard, cockpit, ledningscentral), och ett klick på displayens rubrik ③ växlar mellan BER live, S-meter, vattenfall och RSSI-oscilloskop. Ditt val stannar i din webbläsare; admin ställer in standard för alla under **🎨 Utseende**. På mobilen växlar du överst mellan radio, stationer och händelser.

## 11. Slå på HTTPS

<p align="center"><img src="../img/sv/https.webp" alt="HTTPS" width="100%"></p>

Under **🌐 Nätverk, portar och domäner → 🔒 HTTPS** ① ser du om det krypterade webbgränssnittet körs ② – vid en vanlig installation på `https://n8-hotspot.local`. Hotspoten skapar ett eget certifikat; webbläsaren frågar en gång om du litar på det. Jämför **SHA-256**-fingeravtrycket ② med det i webbläsaren. Öppna sedan sidan med `https://` och slå på **Endast HTTPS** ③ – därefter går allt krypterat. Har du en domän installerar du ett eget certifikat till höger.

## 12. Ställ in WLAN

<p align="center"><img src="../img/sv/wifi.webp" alt="Ställ in WLAN" width="100%"></p>

Under **🌐 Nätverk, portar och domäner → 📶 WLAN** ① visas överst vilket nätverk hotspoten är ansluten till just nu ⑥. **🔍 Sök nätverk** ② listar alla nätverk inom räckhåll med signal, kanal och kryptering. Klicka på **📶 Anslut** ③ vid ditt nätverk, ange lösenordet ④ och bekräfta med **📶 Anslut** ⑤. Hotspoten sparar nätverket, ansluter och kontrollerar anslutningen – misslyckas det (t.ex. fel lösenord) återställer den själv den gamla inställningen efter högst ca 1½ minut. Längre ner ordnar du **WLAN-profilerna** (den översta inom räckhåll vinner), ställer in en **fast IP-adress** eller **landskoden**.

## 13. Amatörradio eller PMR446 och CPS-profiler

<p align="center"><img src="../img/en/cps.webp" alt="Amatörradio eller PMR446 och CPS-profiler" width="100%"></p>

Under **📟 CPS & driftläge** väljer du driftläge: **🎙️ Amatörradio** ① – allt hårdvaran klarar – eller **📻 PMR446** ② – bara de 16 DMR446-kanalerna, simplex, högst 500 mW. Freenet och analog FM ③ går inte med denna hårdvara; de visas gråa med skälet. Vid ④ ser du frekvens, kanal och kortets sändeffekt bredvid gränsen. Längre ner väljer du kanaler ur frekvensplaner, laddar **RepeaterMap** (varning om en repeater använder din frekvens) och sparar alla inställningar som **CPS-profil** (`.n8cps`) – även för N8 Image-Builder.

📖 Mer (tyska): [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Utförlig beskrivning (tyska): [docs/de/installation.md](../../../docs/de/installation.md)
