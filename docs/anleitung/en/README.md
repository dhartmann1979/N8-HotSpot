# 📘 N8 Hotspot – Step by step

<sub>Language: [🇩🇪 Deutsch](../de/README.md) · **🇬🇧 English** · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · [🇳🇱 Nederlands](../nl/README.md) · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

The N8 Hotspot turns a Raspberry Pi with a modem hat into a DMR hotspot: its own radio service, its own modem firmware and a web interface. This guide takes you through the first steps.

> 💡 The yellow numbers in the pictures belong to the numbers in the text.

## Contents

1. [Install](#1-install)
2. [Log in](#2-log-in)
3. [Set your own password](#3-set-your-own-password)
4. [Choose the language](#4-choose-the-language)
5. [Enter the station](#5-enter-the-station)
6. [Set up the modem](#6-set-up-the-modem)
7. [Connect to the DMR server](#7-connect-to-the-dmr-server)
8. [Calibrate the frequency](#8-calibrate-the-frequency)
9. [Update](#9-update)
10. [The live dashboard](#10-the-live-dashboard)
11. [Switch on HTTPS](#11-switch-on-https)
12. [Set up WLAN](#12-set-up-wlan)
13. [Amateur radio or PMR446 and CPS profiles](#13-amateur-radio-or-pmr446-and-cps-profiles)

## 1. Install

The easiest way is the ready-made DietPi image: write it to an SD card, put it into the Raspberry Pi, power on. Alternatively on a running DietPi:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Afterwards the interface is at `http://n8-hotspot.local` (or the IP address).

## 2. Log in

<p align="center"><img src="../img/en/login.webp" alt="Log in" width="70%"></p>

Click **🔐 Log in** at the top right and log in in the login window ① with the factory login **n8schicht / n8schicht**. 👁 shows the password, “Stay logged in” saves the login next time.

On a fresh hotspot the factory login is shown in the box ① right in the login window – one click fills it in. It disappears once you have set your own password.

## 3. Set your own password

<p align="center"><img src="../img/en/password.webp" alt="Set your own password" width="70%"></p>

As long as the factory login is active, **🔑 My account** ① opens and no settings can be changed. Choose your own username and a password of at least 8 characters – afterwards the factory login no longer works.

## 4. Choose the language

<p align="center"><img src="../img/en/lang.webp" alt="Choose the language" width="70%"></p>

At the top right, **🌐 EN ▾** ① opens the language menu ② with nine languages. The choice applies at once and to all N8 interfaces on this server. On the first visit the language of the browser is used.

## 5. Enter the station

<p align="center"><img src="../img/en/station.webp" alt="Enter the station" width="100%"></p>

In the admin area under **📡 Operation → ⚙️ Settings → 📻 Station** ① enter callsign, DMR ID and location ②. Two digits as hotspot suffix make the hotspot ID unique if you have several devices.

## 6. Set up the modem

<p align="center"><img src="../img/en/modem.webp" alt="Set up the modem" width="100%"></p>

Under **📡 Modem** ① choose the modem board ② – this fills in port, speed and simplex/duplex. **Find the modem** finds the port by itself. Then enter transmit and receive frequency; for simplex both are the same.

## 7. Connect to the DMR server

<p align="center"><img src="../img/en/network.webp" alt="Connect to the DMR server" width="100%"></p>

Under **🛰️ DMR network** ① choose the server from the list ② (fills in name, address and port) and enter the password – at the N8schicht your FreeRadioID.net password for full access.

## 8. Calibrate the frequency

<p align="center"><img src="../img/en/cal.webp" alt="Calibrate the frequency" width="100%"></p>

Under **🎛️ Calibration** ① you find the frequency offset of your modem ②: press **Start**, transmit with your radio on the hotspot frequency and press **🔎 Find automatically** – or move the offset yourself with the buttons until the BER is lowest (ideally below 1 %). The hotspot keeps running meanwhile. Then **Save & finish**.

## 9. Update

<p align="center"><img src="../img/en/update.webp" alt="Update" width="100%"></p>

Under **🖥️ System → ⬆️ Update** ① you see the installed version and whether GitHub has a newer one ②. **⬆️ Install update now** downloads it, then checks the web interface and restores the previous version automatically if something goes wrong. No password is needed for this.

## 10. The live dashboard

<p align="center"><img src="../img/en/dash.webp" alt="Live dashboard" width="100%"></p>

The live view is laid out like the N8 Client: **stations** ④ on the left, the **radio** in the middle, **events** ⑤ like a chat on the right. **🎨** ① picks one of seven radio designs, **🧩** ② the layout (standard, cockpit, control room), and a click on the display title ③ switches between BER live, S-meter, waterfall and RSSI scope. Your choice stays in your browser; the admin sets the default for everybody under **🎨 Appearance**. On a phone you switch between radio, stations and events at the top.

## 11. Switch on HTTPS

<p align="center"><img src="../img/en/https.webp" alt="HTTPS" width="100%"></p>

Under **🌐 Network, ports & domains → 🔒 HTTPS** ① you see whether the encrypted web interface is running ② – on a normal install at `https://n8-hotspot.local`. The hotspot makes its own certificate; the browser asks once whether you trust it. Compare the **SHA-256** fingerprint ② with the one in your browser. Then open the page with `https://` and switch on **HTTPS only** ③ – from then on everything is encrypted. If you have a domain, install your own certificate on the right.

## 12. Set up WLAN

<p align="center"><img src="../img/en/wifi.webp" alt="Set up WLAN" width="100%"></p>

Under **🌐 Network, ports & domains → 📶 WLAN** ① the top shows which network the hotspot is connected to right now ⑥. **🔍 Search networks** ② lists all networks in range with signal, channel and encryption. Click **📶 Connect** ③ next to your network, enter the password ④ and confirm with **📶 Connect** ⑤. The hotspot saves the network, connects and checks the connection – if it fails (e.g. wrong password), it restores the old setting by itself after about 1½ minutes at the latest. Further down you order the **WLAN profiles** (the topmost one in range wins), set a **fixed IP address** or the **country code**.

## 13. Amateur radio or PMR446 and CPS profiles

<p align="center"><img src="../img/en/cps.webp" alt="Amateur radio or PMR446 and CPS profiles" width="100%"></p>

Under **📡 Operation → 📟 CPS & operating mode** you choose the operating mode: **🎙️ Amateur radio** ① – everything the hardware can do – or **📻 PMR446** ② – only the 16 DMR446 channels, simplex, at most 500 mW. Freenet and analog FM ③ are not possible with this hardware; they are greyed out with the reason. At ④ you see frequency, channel and the transmit power of the board next to the limit. Further down you take over channels from frequency plans, load the **RepeaterMap** (warning when a repeater uses your frequency) and save all settings as a **CPS profile** (`.n8cps`) – to restore, for a second hotspot or already in the N8 Image-Builder.

📖 More (German): [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Detailed description (German): [docs/de/installation.md](../../../docs/de/installation.md)
