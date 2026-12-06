# 📘 N8 Hotspot – Lépésről lépésre

<sub>Nyelv: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · **🇭🇺 Magyar** · [🇸🇪 Svenska](../sv/README.md) · [🇳🇱 Nederlands](../nl/README.md) · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

Az N8 Hotspot egy modem-hattal felszerelt Raspberry Pi-ből DMR hotspotot készít: saját rádiószolgáltatással, saját modem firmware-rel és webes felülettel. Ez az útmutató végigvezet az első lépéseken.

> 💡 A képeken lévő sárga számok a szövegben szereplő számokhoz tartoznak.

## Tartalom

1. [Telepítés](#1-telepítés)
2. [Bejelentkezés](#2-bejelentkezés)
3. [Saját jelszó beállítása](#3-saját-jelszó-beállítása)
4. [Nyelv kiválasztása](#4-nyelv-kiválasztása)
5. [Az állomás megadása](#5-az-állomás-megadása)
6. [A modem beállítása](#6-a-modem-beállítása)
7. [Csatlakozás a DMR-szerverhez](#7-csatlakozás-a-dmr-szerverhez)
8. [A frekvencia kalibrálása](#8-a-frekvencia-kalibrálása)
9. [Frissítés](#9-frissítés)
10. [Az élő dashboard](#10-az-élő-dashboard)
11. [HTTPS bekapcsolása](#11-https-bekapcsolása)
12. [WiFi beállítása](#12-wifi-beállítása)
13. [Rádióamatőr vagy PMR446 és CPS-profilok](#13-rádióamatőr-vagy-pmr446-és-cps-profilok)

## 1. Telepítés

A legegyszerűbb a kész DietPi-képfájl: írja SD-kártyára, tegye a Raspberry Pi-be, kapcsolja be. Vagy egy futó DietPi-n:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Utána a felület itt érhető el: `http://n8-hotspot.local` (vagy az IP-cím).

## 2. Bejelentkezés

<p align="center"><img src="../img/hu/login.webp" alt="Bejelentkezés" width="70%"></p>

Kattintson jobbra fent a **🔐 Bejelentkezés** gombra, és a bejelentkezési ablakban ① lépjen be a gyári **n8schicht / n8schicht** adatokkal. A 👁 megmutatja a jelszót, a „Bejelentkezve maradok” megspórolja a következő bejelentkezést.

Új hotspoton a gyári belépési adatok a bejelentkezési ablak ① keretében láthatók – egy kattintás kitölti őket. Saját jelszó beállítása után eltűnik.

## 3. Saját jelszó beállítása

<p align="center"><img src="../img/hu/password.webp" alt="Saját jelszó beállítása" width="70%"></p>

Amíg a gyári bejelentkezés érvényes, a **🔑 Fiókom** ① nyílik meg, és semmilyen beállítás nem módosítható. Válasszon saját felhasználónevet és legalább 8 karakteres jelszót – ezután a gyári bejelentkezés nem működik.

## 4. Nyelv kiválasztása

<p align="center"><img src="../img/hu/lang.webp" alt="Nyelv kiválasztása" width="70%"></p>

Jobbra fent a **🌐 HU ▾** ① megnyitja a nyelvi menüt ② kilenc nyelvvel. A választás azonnal érvényes, és a szerver összes N8-felületére vonatkozik. Az első látogatáskor a böngésző nyelve érvényes.

## 5. Az állomás megadása

<p align="center"><img src="../img/hu/station.webp" alt="Az állomás megadása" width="100%"></p>

Az admin területen az **📡 Üzem → ⚙️ Beállítások → 📻 Állomás** alatt ① adja meg a hívójelet, a DMR ID-t és a helyszínt ②. Két számjegy hotspot-utótagként egyedivé teszi a hotspot ID-t, ha több eszköze van.

## 6. A modem beállítása

<p align="center"><img src="../img/hu/modem.webp" alt="A modem beállítása" width="100%"></p>

A **📡 Modem** alatt ① válassza ki a modempanelt ② – ez kitölti a portot, a sebességet és a simplex/duplex módot. A **Modem keresése** magától megtalálja a portot. Ezután adja meg az adási és vételi frekvenciát; simplexnél a kettő azonos.

## 7. Csatlakozás a DMR-szerverhez

<p align="center"><img src="../img/hu/network.webp" alt="Csatlakozás a DMR-szerverhez" width="100%"></p>

A **🛰️ DMR-hálózat** alatt ① válassza ki a szervert a listából ② (kitölti a nevet, a címet és a portot), és adja meg a jelszót – az N8schichtnél a FreeRadioID.net-jelszavát a teljes hozzáféréshez.

## 8. A frekvencia kalibrálása

<p align="center"><img src="../img/hu/cal.webp" alt="A frekvencia kalibrálása" width="100%"></p>

A **🎛️ Kalibrálás** alatt ① megtalálja a modem frekvenciaeltolását ②: nyomja meg az **Indítás** gombot, adjon a rádiójával a hotspot frekvenciáján, és nyomja meg az **🔎 Automatikus keresés** gombot – vagy tolja el az eltolást a gombokkal, amíg a BER a legalacsonyabb (ideálisan 1 % alatt). A hotspot közben tovább működik. Ezután **Mentés és befejezés**.

## 9. Frissítés

<p align="center"><img src="../img/hu/update.webp" alt="Frissítés" width="100%"></p>

A **🖥️ Rendszer → ⬆️ Frissítés** alatt ① látja a telepített verziót, és hogy van-e újabb a GitHubon ②. A **⬆️ Frissítés telepítése most** letölti, majd ellenőrzi a webes felületet, és hiba esetén automatikusan visszaállítja az előző verziót. Ehhez nem kell jelszó.

## 10. Az élő dashboard

<p align="center"><img src="../img/hu/dash.webp" alt="Élő dashboard" width="100%"></p>

Az élő nézet olyan, mint az N8 Clientben: balra az **állomások** ④, középen a **rádió**, jobbra az **események** ⑤ csevegésként. A **🎨** ① a rádió hét kinézetének egyikét választja, a **🧩** ② az elrendezést (standard, pilótafülke, irányítóterem), a kijelző címére ③ kattintva válthatsz BER live, S-mérő, vízesés és RSSI-oszcilloszkóp között. A választásod a böngésződben marad; az alapértéket az admin állítja be a **🎨 Megjelenés** alatt. Telefonon felül váltasz rádió, állomások és események között.

## 11. HTTPS bekapcsolása

<p align="center"><img src="../img/hu/https.webp" alt="HTTPS" width="100%"></p>

A **🌐 Hálózat, portok és domainek → 🔒 HTTPS** ① alatt látod, fut-e a titkosított webes felület ② – normál telepítésnél a `https://n8-hotspot.local` címen. A hotspot saját tanúsítványt készít; a böngésző egyszer megkérdezi, megbízol-e benne. Hasonlítsd össze a **SHA-256** ujjlenyomatot ② a böngészőben láthatóval. Ezután nyisd meg az oldalt `https://`-sel és kapcsold be a **Csak HTTPS** ③ opciót – onnantól minden titkosítva megy. Ha van domained, jobbra saját tanúsítványt is telepíthetsz.

## 12. WiFi beállítása

<p align="center"><img src="../img/hu/wifi.webp" alt="WiFi beállítása" width="100%"></p>

A **🌐 Hálózat, portok és domainek → 📶 WiFi** ① oldal tetején látod, melyik hálózathoz csatlakozik épp a hotspot ⑥. A **🔍 Hálózatok keresése** ② kilistázza a hatótávon belüli hálózatokat jellel, csatornával és titkosítással. Kattints a hálózatod melletti **📶 Csatlakozás** ③ gombra, add meg a jelszót ④, és erősítsd meg a **📶 Csatlakozás** ⑤ gombbal. A hotspot menti a hálózatot, csatlakozik és ellenőrzi a kapcsolatot – ha nem sikerül (pl. rossz jelszó), legkésőbb kb. 1,5 perc múlva magától visszaállítja a régi beállítást. Lejjebb sorba rendezheted a **WiFi-profilokat** (a legfelső elérhető nyer), beállíthatsz **fix IP-címet** vagy **országkódot**.

## 13. Rádióamatőr vagy PMR446 és CPS-profilok

<p align="center"><img src="../img/en/cps.webp" alt="Rádióamatőr vagy PMR446 és CPS-profilok" width="100%"></p>

A **📟 CPS & üzemmód** alatt választod ki az üzemmódot: **🎙️ Rádióamatőr** ① – minden, amit a hardver tud – vagy **📻 PMR446** ② – csak a 16 DMR446-csatorna, szimplex, legfeljebb 500 mW. A Freenet és az analóg FM ③ ezzel a hardverrel nem lehetséges; indoklással szürkén jelennek meg. A ④-nél látod a frekvenciát, a csatornát és a panel adóteljesítményét a határ mellett. Lejjebb frekvenciatervekből választasz csatornát, betöltöd a **RepeaterMap**-et (figyelmeztetés, ha egy átjátszó a frekvenciádat használja), és minden beállítást **CPS-profilként** (`.n8cps`) mentesz – az N8 Image-Builderben is használható.

📖 Bővebben (németül): [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Részletes leírás (német): [docs/de/installation.md](../../../docs/de/installation.md)
