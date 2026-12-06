# 📘 N8 Hotspot – Pas à pas

<sub>Langue: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · **🇧🇪 Français (Belgique)** · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · [🇳🇱 Nederlands](../nl/README.md) · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

Le N8 Hotspot transforme un Raspberry Pi équipé d’une carte modem en hotspot DMR : son propre service radio, son propre firmware de modem et une interface web. Ce guide vous accompagne dans les premières étapes.

> 💡 Les chiffres jaunes des images correspondent aux chiffres du texte.

## Sommaire

1. [Installer](#1-installer)
2. [Se connecter](#2-se-connecter)
3. [Définir son propre mot de passe](#3-définir-son-propre-mot-de-passe)
4. [Choisir la langue](#4-choisir-la-langue)
5. [Saisir la station](#5-saisir-la-station)
6. [Régler le modem](#6-régler-le-modem)
7. [Se connecter au serveur DMR](#7-se-connecter-au-serveur-dmr)
8. [Étalonner la fréquence](#8-étalonner-la-fréquence)
9. [Mettre à jour](#9-mettre-à-jour)
10. [Le tableau de bord en direct](#10-le-tableau-de-bord-en-direct)
11. [Activer HTTPS](#11-activer-https)
12. [Configurer le Wi-Fi](#12-configurer-le-wi-fi)
13. [Radioamateur ou PMR446 et profils CPS](#13-radioamateur-ou-pmr446-et-profils-cps)

## 1. Installer

Le plus simple est l’image DietPi prête à l’emploi : l’écrire sur une carte SD, l’insérer dans le Raspberry Pi, démarrer. Sinon, sur un DietPi en fonctionnement :

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Ensuite, l’interface est accessible sous `http://n8-hotspot.local` (ou l’adresse IP).

## 2. Se connecter

<p align="center"><img src="../img/fr-BE/login.webp" alt="Se connecter" width="70%"></p>

Cliquez sur **🔐 Se connecter** en haut à droite et connectez-vous dans la fenêtre de connexion ① avec l’identifiant d’usine **n8schicht / n8schicht**. 👁 affiche le mot de passe, « Rester connecté » évite de se reconnecter la prochaine fois.

Sur un hotspot neuf, l’identifiant d’usine est affiché dans l’encadré ① de la fenêtre de connexion – un clic le remplit. Il disparaît dès que vous avez choisi votre propre mot de passe.

## 3. Définir son propre mot de passe

<p align="center"><img src="../img/fr-BE/password.webp" alt="Définir son propre mot de passe" width="70%"></p>

Tant que l’identifiant d’usine est actif, **🔑 Mon compte** ① s’ouvre et aucun réglage ne peut être modifié. Choisissez votre propre nom d’utilisateur et un mot de passe d’au moins 8 caractères – l’identifiant d’usine ne fonctionne plus ensuite.

## 4. Choisir la langue

<p align="center"><img src="../img/fr-BE/lang.webp" alt="Choisir la langue" width="70%"></p>

En haut à droite, **🌐 BE ▾** ① ouvre le menu des langues ② avec neuf langues. Le choix s’applique immédiatement et à toutes les interfaces N8 de ce serveur. Lors de la première visite, la langue du navigateur est utilisée.

## 5. Saisir la station

<p align="center"><img src="../img/fr-BE/station.webp" alt="Saisir la station" width="100%"></p>

Dans l’espace admin, sous **📡 Exploitation → ⚙️ Réglages → 📻 Station** ①, saisissez l’indicatif, l’ID DMR et l’emplacement ②. Deux chiffres comme suffixe du hotspot rendent l’ID du hotspot unique si vous avez plusieurs appareils.

## 6. Régler le modem

<p align="center"><img src="../img/fr-BE/modem.webp" alt="Régler le modem" width="100%"></p>

Sous **📡 Modem** ①, choisissez la carte modem ② – cela remplit le port, la vitesse et simplex/duplex. **Trouver le modem** détecte le port tout seul. Ajoutez ensuite les fréquences d’émission et de réception ; en simplex, elles sont identiques.

## 7. Se connecter au serveur DMR

<p align="center"><img src="../img/fr-BE/network.webp" alt="Se connecter au serveur DMR" width="100%"></p>

Sous **🛰️ Réseau DMR** ①, choisissez le serveur dans la liste ② (remplit nom, adresse et port) et saisissez le mot de passe – chez la N8schicht, votre mot de passe FreeRadioID.net pour un accès complet.

## 8. Étalonner la fréquence

<p align="center"><img src="../img/fr-BE/cal.webp" alt="Étalonner la fréquence" width="100%"></p>

Sous **🎛️ Étalonnage** ①, déterminez le décalage de fréquence de votre modem ② : appuyez sur **Démarrer**, émettez avec votre radio sur la fréquence du hotspot et appuyez sur **🔎 Trouver automatiquement** – ou déplacez vous-même le décalage avec les boutons jusqu’à ce que le BER soit le plus bas (idéalement sous 1 %). Le hotspot continue de fonctionner. Ensuite **Enregistrer et terminer**.

## 9. Mettre à jour

<p align="center"><img src="../img/fr-BE/update.webp" alt="Mettre à jour" width="100%"></p>

Sous **🖥️ Système → ⬆️ Mise à jour** ①, vous voyez la version installée et si GitHub en propose une plus récente ②. **⬆️ Installer la mise à jour maintenant** la télécharge, vérifie ensuite l’interface web et restaure automatiquement la version précédente en cas de problème. Aucun mot de passe n’est nécessaire.

## 10. Le tableau de bord en direct

<p align="center"><img src="../img/fr-BE/dash.webp" alt="Tableau de bord en direct" width="100%"></p>

La vue en direct est organisée comme dans le N8 Client : les **stations** ④ à gauche, la **radio** au milieu, les **événements** ⑤ comme un chat à droite. **🎨** ① choisit l’un des sept designs de la radio, **🧩** ② la disposition (standard, cockpit, salle de contrôle), et un clic sur le titre de l’affichage ③ passe de BER en direct au S-mètre, à la cascade et à l’oscilloscope RSSI. Votre choix reste dans votre navigateur ; l’admin fixe la valeur par défaut sous **🎨 Apparence**. Sur téléphone, on passe en haut de la radio aux stations et aux événements.

## 11. Activer HTTPS

<p align="center"><img src="../img/fr-BE/https.webp" alt="HTTPS" width="100%"></p>

Sous **🌐 Réseau, ports et domaines → 🔒 HTTPS** ① vous voyez si l’interface web chiffrée fonctionne ② – sur une installation normale à `https://n8-hotspot.local`. Le hotspot crée son propre certificat ; le navigateur demande une fois si vous lui faites confiance. Comparez l’empreinte **SHA-256** ② avec celle du navigateur. Ouvrez ensuite la page avec `https://` et activez **HTTPS uniquement** ③ – tout est alors chiffré. Avec un domaine, installez votre propre certificat à droite.

## 12. Configurer le Wi-Fi

<p align="center"><img src="../img/fr-BE/wifi.webp" alt="Configurer le Wi-Fi" width="100%"></p>

Sous **🌐 Réseau, ports et domaines → 📶 Wi-Fi** ①, le haut de la page indique le réseau auquel le hotspot est connecté ⑥. **🔍 Rechercher les réseaux** ② liste tous les réseaux à portée avec signal, canal et chiffrement. Cliquez sur **📶 Connecter** ③ à côté de votre réseau, saisissez le mot de passe ④ et validez avec **📶 Connecter** ⑤. Le hotspot enregistre le réseau, se connecte et vérifie la connexion – en cas d’échec (p. ex. mauvais mot de passe), il restaure lui-même l’ancien réglage au plus tard après 1 min ½ environ. Plus bas, vous ordonnez les **profils Wi-Fi** (le premier à portée l’emporte), définissez une **adresse IP fixe** ou le **code pays**.

## 13. Radioamateur ou PMR446 et profils CPS

<p align="center"><img src="../img/en/cps.webp" alt="Radioamateur ou PMR446 et profils CPS" width="100%"></p>

Sous **📟 CPS & mode d’exploitation** vous choisissez le mode : **🎙️ Radioamateur** ① – tout ce que le matériel sait faire – ou **📻 PMR446** ② – uniquement les 16 canaux DMR446, simplex, 500 mW au maximum. Freenet et la FM analogique ③ ne sont pas possibles avec ce matériel ; ils sont grisés avec la raison. En ④ vous voyez la fréquence, le canal et la puissance de la carte à côté de la limite. Plus bas : canaux des plans de fréquences, import **RepeaterMap** (alerte si un relais utilise votre fréquence) et sauvegarde de tous les réglages en **profil CPS** (`.n8cps`), aussi utilisable dans le N8 Image-Builder.

📖 Plus (allemand) : [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Description détaillée (allemand): [docs/de/installation.md](../../../docs/de/installation.md)
