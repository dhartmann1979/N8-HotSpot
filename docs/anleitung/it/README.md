# 📘 N8 Hotspot – Passo dopo passo

<sub>Lingua: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · [🇳🇱 Nederlands](../nl/README.md) · **🇮🇹 Italiano** · [🇪🇸 Español](../es/README.md)</sub>

N8 Hotspot trasforma un Raspberry Pi con scheda modem in un hotspot DMR: servizio radio proprio, firmware del modem proprio e un’interfaccia web. Questa guida ti accompagna nei primi passi.

> 💡 I numeri gialli nelle immagini corrispondono ai numeri nel testo.

## Indice

1. [Installare](#1-installare)
2. [Accedere](#2-accedere)
3. [Impostare una password personale](#3-impostare-una-password-personale)
4. [Scegliere la lingua](#4-scegliere-la-lingua)
5. [Inserire la stazione](#5-inserire-la-stazione)
6. [Impostare il modem](#6-impostare-il-modem)
7. [Collegarsi al server DMR](#7-collegarsi-al-server-dmr)
8. [Calibrare la frequenza](#8-calibrare-la-frequenza)
9. [Aggiornare](#9-aggiornare)
10. [La dashboard live](#10-la-dashboard-live)
11. [Attivare HTTPS](#11-attivare-https)
12. [Configurare il Wi-Fi](#12-configurare-il-wi-fi)
13. [Radioamatore o PMR446 e profili CPS](#13-radioamatore-o-pmr446-e-profili-cps)

## 1. Installare

La via più semplice è l’immagine DietPi pronta: scriverla su una scheda SD, inserirla nel Raspberry Pi, accendere. In alternativa su un DietPi già in funzione:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Dopo l’interfaccia è raggiungibile su `http://n8-hotspot.local` (o l’indirizzo IP).

## 2. Accedere

<p align="center"><img src="../img/it/login.webp" alt="Accedere" width="70%"></p>

Fai clic su **🔐 Accedi** in alto a destra e accedi nella finestra di accesso ① con l’accesso di fabbrica **n8schicht / n8schicht**. 👁 mostra la password, «Resta connesso» evita l’accesso la volta successiva.

Su un hotspot nuovo l’accesso di fabbrica è indicato nel riquadro ① della finestra di accesso – un clic lo compila. Scompare non appena hai impostato una password personale.

## 3. Impostare una password personale

<p align="center"><img src="../img/it/password.webp" alt="Impostare una password personale" width="70%"></p>

Finché vale l’accesso di fabbrica, si apre **🔑 Il mio account** ① e non si possono modificare impostazioni. Scegli nome utente e password personali di almeno 8 caratteri – poi l’accesso di fabbrica non funziona più.

## 4. Scegliere la lingua

<p align="center"><img src="../img/it/lang.webp" alt="Scegliere la lingua" width="70%"></p>

In alto a destra **🌐 IT ▾** ① apre il menu delle lingue ② con nove lingue. La scelta vale subito e per tutte le interfacce N8 di questo server. Alla prima visita viene usata la lingua del browser.

## 5. Inserire la stazione

<p align="center"><img src="../img/it/station.webp" alt="Inserire la stazione" width="100%"></p>

Nell’area admin, in **📡 Esercizio → ⚙️ Impostazioni → 📻 Stazione** ①, inserisci nominativo, ID DMR e posizione ②. Due cifre come suffisso dell’hotspot rendono unico l’ID dell’hotspot se hai più dispositivi.

## 6. Impostare il modem

<p align="center"><img src="../img/it/modem.webp" alt="Impostare il modem" width="100%"></p>

In **📡 Modem** ① scegli la scheda modem ② – questo compila porta, velocità e simplex/duplex. **Trova il modem** trova da solo la porta. Poi inserisci le frequenze di trasmissione e ricezione; in simplex sono uguali.

## 7. Collegarsi al server DMR

<p align="center"><img src="../img/it/network.webp" alt="Collegarsi al server DMR" width="100%"></p>

In **🛰️ Rete DMR** ① scegli il server dalla lista ② (compila nome, indirizzo e porta) e inserisci la password – presso la N8schicht la tua password FreeRadioID.net per l’accesso completo.

## 8. Calibrare la frequenza

<p align="center"><img src="../img/it/cal.webp" alt="Calibrare la frequenza" width="100%"></p>

In **🎛️ Calibrazione** ① trovi l’offset di frequenza del tuo modem ②: premi **Avvia**, trasmetti con la radio sulla frequenza dell’hotspot e premi **🔎 Trova automaticamente** – oppure sposta tu l’offset con i pulsanti finché il BER è minimo (idealmente sotto l’1 %). L’hotspot continua a funzionare. Poi **Salva e termina**.

## 9. Aggiornare

<p align="center"><img src="../img/it/update.webp" alt="Aggiornare" width="100%"></p>

In **🖥️ Sistema → ⬆️ Aggiornamento** ① vedi la versione installata e se GitHub ne ha una più recente ②. **⬆️ Installa ora l’aggiornamento** la scarica, poi controlla l’interfaccia web e in caso di errore ripristina automaticamente la versione precedente. Non serve alcuna password.

## 10. La dashboard live

<p align="center"><img src="../img/it/dash.webp" alt="Dashboard live" width="100%"></p>

La vista live è organizzata come nel N8 Client: a sinistra le **stazioni** ④, al centro la **radio**, a destra gli **eventi** ⑤ come in una chat. **🎨** ① sceglie uno dei sette design della radio, **🧩** ② la disposizione (standard, cockpit, sala operativa), e un clic sul titolo del display ③ passa tra BER live, S-meter, cascata e oscilloscopio RSSI. La tua scelta resta nel tuo browser; l’admin imposta il predefinito per tutti in **🎨 Aspetto**. Sul telefono passi in alto tra radio, stazioni ed eventi.

## 11. Attivare HTTPS

<p align="center"><img src="../img/it/https.webp" alt="HTTPS" width="100%"></p>

In **🌐 Rete, porte e domini → 🔒 HTTPS** ① vedi se l’interfaccia web cifrata è attiva ② – in un’installazione normale su `https://n8-hotspot.local`. L’hotspot crea il proprio certificato; il browser chiede una volta se ti fidi. Confronta l’impronta **SHA-256** ② con quella nel browser. Poi apri la pagina con `https://` e attiva **Solo HTTPS** ③ – da lì in poi tutto è cifrato. Se hai un dominio, installa a destra un certificato proprio.

## 12. Configurare il Wi-Fi

<p align="center"><img src="../img/it/wifi.webp" alt="Configurare il Wi-Fi" width="100%"></p>

In **🌐 Rete, porte e domini → 📶 Wi-Fi** ① in alto vedi a quale rete è connesso ora l’hotspot ⑥. **🔍 Cerca reti** ② elenca tutte le reti in portata con segnale, canale e cifratura. Clicca **📶 Connetti** ③ accanto alla tua rete, inserisci la password ④ e conferma con **📶 Connetti** ⑤. L’hotspot salva la rete, si connette e verifica la connessione – se non riesce (ad es. password errata), entro circa 1 minuto e mezzo ripristina da solo l’impostazione precedente. Più in basso ordini i **profili Wi-Fi** (vince il primo in portata), imposti un **indirizzo IP fisso** o il **codice paese**.

## 13. Radioamatore o PMR446 e profili CPS

<p align="center"><img src="../img/en/cps.webp" alt="Radioamatore o PMR446 e profili CPS" width="100%"></p>

In **📟 CPS & modo operativo** scegli il modo: **🎙️ Radioamatore** ① – tutto ciò che l’hardware sa fare – oppure **📻 PMR446** ② – solo i 16 canali DMR446, simplex, al massimo 500 mW. Freenet e FM analogica ③ non sono possibili con questo hardware; appaiono in grigio con il motivo. In ④ vedi frequenza, canale e potenza della scheda accanto al limite. Più sotto scegli canali dai piani di frequenza, carichi la **RepeaterMap** (avviso se un ripetitore usa la tua frequenza) e salvi tutte le impostazioni come **profilo CPS** (`.n8cps`) – utilizzabile anche nel N8 Image-Builder.

📖 Altro (tedesco): [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Descrizione dettagliata (tedesco): [docs/de/installation.md](../../../docs/de/installation.md)
