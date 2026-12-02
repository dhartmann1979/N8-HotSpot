/* N8-HotSpot – German words for the web interface (N8 Kit, base language English).
 * Keys are the English texts without leading emoji and trailing punctuation; see n8-kit.js. */
N8Kit.i18n.add({
    base: 'en',
    de: {
        // header, live, statistics
        'DMR server': 'DMR-Server', 'Live data': 'Live-Daten', 'Idle': 'Ruhe', 'Heard here': 'Hier gehört', 'RF (local)': 'Funk (lokal)', 'Net': 'Netz', 'Network': 'Netz',
        'RF / Network': 'Funk / Netz', 'RF share': 'Funk-Anteil', 'Station': 'Station', 'DMR network': 'DMR-Netz', 'Modem': 'Modem', 'Last': 'Zuletzt', 'connected': 'verbunden',
        'Top talkgroups': 'Top-Talkgroups', 'Activity': 'Aktivität', 'Most active stations': 'Aktivste Stationen', 'by airtime': 'nach Sprechzeit', 'Share': 'Anteil', 'Calls (30 d)': 'Gespräche (30 T.)',
        'Show more': 'Mehr anzeigen', 'Live log': 'Live-Protokoll', 'Since': 'Seit', 'Slot': 'Slot',
        'The factory login n8schicht / n8schicht is still active.': 'Der Werks-Login n8schicht / n8schicht ist noch aktiv.',
        '🖥️ Hardware & data': '🖥️ Hardware & Daten', 'Hardware & data': 'Hardware & Daten', 'Anyone on your network could change your hotspot. Please set your own password.': 'Jeder in deinem Netz könnte deinen Hotspot verändern. Bitte setze ein eigenes Passwort.',
        'Change now': 'Jetzt ändern', 'MMDVMHost and DMRGateway use them after a restart.': 'MMDVMHost und DMRGateway übernehmen sie nach einem Neustart.', 'Settings saved': 'Einstellungen gespeichert',

        // talkgroups
        'Talkgroup list': 'Talkgroup-Liste', 'Talkgroup list of the N8schicht': 'Talkgroup-Liste der N8schicht', 'Own names': 'Eigene Namen', 'Search: number or name, e.g. 262 or Bayern': 'Suche: Nummer oder Name, z. B. 262 oder Bayern',
        'Names': 'Namen', 'Names from github.com/dhartmann1979/n8schicht, plus your own.': 'Namen von github.com/dhartmann1979/n8schicht, dazu deine eigenen.', 'copy shipped with N8-Hotspot': 'mit N8-Hotspot ausgelieferte Kopie',

        // admin: settings
        'Station': 'Station', 'Callsign, DMR ID and location': 'Rufzeichen, DMR-ID und Standort', 'Your callsign, e.g. DL1ABC': 'Dein Rufzeichen, z. B. DL1ABC', 'Hotspot ID': 'Hotspot-ID', 'Hotspot suffix': 'Hotspot-Endung',
        'Two digits that make the hotspot ID unique (DMR ID + suffix, e.g. 262123401). Empty = DMR ID only': 'Zwei Ziffern, die die Hotspot-ID eindeutig machen (DMR-ID + Endung, z. B. 262123401). Leer = nur die DMR-ID',
        'Location': 'Standort', 'City or locator, shown to the server': 'Ort oder Locator, wird dem Server gemeldet', 'Latitude': 'Breite', 'Longitude': 'Länge', 'Antenna height (m)': 'Antennenhöhe (m)', 'Power (W)': 'Leistung (W)',
        'Website': 'Webseite', 'Board, port, frequencies and levels': 'Board, Port, Frequenzen und Pegel', 'Modem board': 'Modem-Board', 'Serial port': 'Serieller Port', 'Port speed': 'Port-Geschwindigkeit',
        'Fills port, speed and simplex/duplex': 'Füllt Port, Geschwindigkeit und Simplex/Duplex', 'Find the modem': 'Modem suchen', 'Find': 'Suchen',
        'MMDVM_HS_Hat on the GPIO header (simplex)': 'MMDVM_HS_Hat auf der GPIO-Leiste (Simplex)', 'MMDVM_HS_Dual_Hat on the GPIO header (duplex)': 'MMDVM_HS_Dual_Hat auf der GPIO-Leiste (Duplex)',
        'ZUMspot / HS hat via USB (simplex)': 'ZUMspot / HS-Hat über USB (Simplex)', 'MMDVM repeater board via USB (duplex)': 'MMDVM-Repeater-Board über USB (Duplex)', 'Other / own values': 'Andere / eigene Werte',
        'RX frequency (MHz)': 'RX-Frequenz (MHz)', 'TX frequency (MHz)': 'TX-Frequenz (MHz)', 'Same as RX for simplex': 'Bei Simplex gleich RX', 'RX offset (Hz)': 'RX-Offset (Hz)', 'TX offset (Hz)': 'TX-Offset (Hz)',
        'From the calibration': 'Aus der Kalibrierung', 'RX level (%)': 'RX-Pegel (%)', 'TX level (%)': 'TX-Pegel (%)', 'RF power (%)': 'Sendeleistung (%)', 'RX invert': 'RX invertieren', 'TX invert': 'TX invertieren', 'PTT invert': 'PTT invertieren',
        'TX delay (ms)': 'TX-Verzögerung (ms)', 'DMR delay (ms)': 'DMR-Verzögerung (ms)', 'DMR mode': 'DMR-Betrieb', 'Color code, time slots, hang times': 'Farbcode, Zeitschlitze, Haltezeiten', 'Color code': 'Farbcode',
        'Duplex (two time slots)': 'Duplex (zwei Zeitschlitze)', 'Off for simplex hotspots (TS2 only)': 'Aus für Simplex-Hotspots (nur TS2)', 'Time slots': 'Zeitschlitze', 'Time slot 1': 'Zeitschlitz 1', 'Time slot 2': 'Zeitschlitz 2',
        'Only used in duplex mode': 'Nur im Duplex-Betrieb', 'Call hang (s)': 'Ruf-Haltezeit (s)', 'TX hang (s)': 'TX-Haltezeit (s)', 'RF mode hang (s)': 'Funk-Haltezeit (s)', 'Network mode hang (s)': 'Netz-Haltezeit (s)',
        'Only my own ID may transmit': 'Nur meine eigene ID darf senden', 'Send talker alias': 'Talker Alias senden', 'Morse callsign every 10 minutes': 'Rufzeichen alle 10 Minuten in Morse',
        'Connect to a DMR server': 'Mit einem DMR-Server verbinden', 'Server, password and options': 'Server, Passwort und Optionen', 'Server': 'Server', 'Fills name, address and port': 'Füllt Name, Adresse und Port',
        'Other server (HomeBrew)': 'Anderer Server (HomeBrew)', 'Server address': 'Serveradresse', 'Hostname / IP': 'Hostname / IP', 'Server port (UDP)': 'Server-Port (UDP)',
        'At the N8schicht: your FreeRadioID.net password (full access) or the guest password': 'Bei der N8schicht: dein FreeRadioID.net-Passwort (voller Zugang) oder das Gast-Passwort',
        'Optional, e.g. TS1=262;TS2=26500': 'Optional, z. B. TS1=262;TS2=26500', 'Jitter buffer (ms)': 'Jitter-Puffer (ms)', 'Timeout (s)': 'Zeitlimit (s)',
        'Title, public view, ID list': 'Titel, öffentliche Ansicht, ID-Liste', 'Public view': 'Öffentliche Ansicht', 'Off = only logged-in users see the dashboard': 'Aus = nur angemeldete Benutzer sehen das Dashboard',
        'Session length (hours)': 'Dauer einer Anmeldung (Stunden)', 'Keep calls for (days)': 'Gespräche aufheben (Tage)', 'Subtitle': 'Untertitel',
        'DMR ID list': 'DMR-ID-Liste', 'Callsigns and names for the dashboard and MMDVMHost (DMRIds.dat).': 'Rufzeichen und Namen für das Dashboard und MMDVMHost (DMRIds.dat).', 'Daily ID list update': 'ID-Liste täglich aktualisieren',
        'radioid.net only': 'nur radioid.net', 'Load registered FreeRadioID IDs': 'Registrierte FreeRadioID-IDs laden', 'Daily with the ID list: FRID badge, names of FreeRadioID-only IDs': 'Täglich mit der ID-Liste: FRID-Markierung, Namen von IDs nur bei FreeRadioID',
        'Avatars, profiles and registered IDs': 'Avatare, Profile und registrierte IDs', 'Show avatars': 'Avatare anzeigen', 'Profile pictures of FreeRadioID members; fetched when a station is heard, cached in the database': 'Profilbilder von FreeRadioID-Mitgliedern; geholt, wenn eine Station gehört wird, in der Datenbank zwischengespeichert',
        'Look up profiles': 'Profile abrufen', 'Name, place and remarks in the station view (live from the FreeRadioID API)': 'Name, Ort und Bemerkungen in der Stationsansicht (live von der FreeRadioID-API)',
        'Registered IDs': 'Registrierte IDs', 'Registered at FreeRadioID.net': 'Bei FreeRadioID.net registriert', 'Registered IDs (FRID badge) and avatars, loaded with the ID list.': 'Registrierte IDs (FRID-Markierung) und Avatare, mit der ID-Liste geladen.',
        'Avatars cached': 'Avatare zwischengespeichert', 'Cached': 'Zwischengespeichert', 'Talkgroup list URL': 'Adresse der Talkgroup-Liste', 'JSON in the format of talkgroup_ids.json': 'JSON im Format von talkgroup_ids.json',
        'Own talkgroup names': 'Eigene Talkgroup-Namen', 'One per line: 26500 = N8schicht Ortsrunde. Override the list or add missing talkgroups': 'Eine pro Zeile: 26500 = N8schicht Ortsrunde. Überschreibt die Liste oder ergänzt fehlende Talkgroups',
        'Names of ~1400 talkgroups (github.com/dhartmann1979/n8schicht), updated daily with the ID list': 'Namen von ~1400 Talkgroups (github.com/dhartmann1979/n8schicht), täglich mit der ID-Liste aktualisiert',
        'Expert': 'Experte', 'Additional lines for the ini files': 'Zusätzliche Zeilen für die ini-Dateien', 'Extra lines for MMDVM-Host.ini': 'Zusätzliche Zeilen für MMDVM-Host.ini', 'Extra lines for DMRGateway.ini': 'Zusätzliche Zeilen für DMRGateway.ini',
        '[Section] followed by Key=Value lines; they replace or add values': '[Abschnitt], gefolgt von Zeilen Key=Value; sie ersetzen oder ergänzen Werte', 'Undo': 'Rückgängig', 'Options': 'Optionen', 'Mode': 'Betrieb',

        // admin: calibration
        'Calibration': 'Kalibrierung', 'Frequency calibration': 'Frequenzkalibrierung', 'Finds the offset of your modem with the BER test of MMDVMCal.': 'Findet den Offset deines Modems mit dem BER-Test von MMDVMCal.',
        'Start frequency (MHz)': 'Startfrequenz (MHz)', 'Press Start': 'Start drücken', 'Press': 'Drücke', 'Program a': 'Programmiere einen', 'simplex channel': 'Simplex-Kanal', 'in your radio on': 'in deinem Funkgerät auf',
        'Transmit with your radio for a few seconds (no need to talk). The BER on the right appears.': 'Sende ein paar Sekunden mit deinem Funkgerät (sprechen ist nicht nötig). Rechts erscheint die BER.',
        'Move the frequency with': 'Verschiebe die Frequenz mit', 'until the BER is lowest (ideally below 1 %). Transmit again after each step.': 'bis die BER am kleinsten ist (am besten unter 1 %). Nach jedem Schritt erneut senden.',
        'Transmit with your radio – the BER appears here': 'Sende mit deinem Funkgerät – hier erscheint die BER', 'BER now': 'BER jetzt', 'Offset': 'Offset', 'Save offset': 'Offset speichern', 'Save offset (RX & TX)': 'Offset speichern (RX & TX)',
        'Saved offsets': 'Gespeicherte Offsets', 'More tests': 'Weitere Tests', 'For experienced users: deviation, RSSI and test patterns (the modem transmits!).': 'Für Erfahrene: Hub, RSSI und Testmuster (das Modem sendet!).',
        'Deviation +': 'Hub +', 'Deviation −': 'Hub −', 'Power +': 'Leistung +', 'Power −': 'Leistung −', 'DMR deviation (D)': 'DMR-Hub (D)', 'TX on/off (space)': 'TX an/aus (Leertaste)', 'Take over': 'Übernehmen',

        // admin: users, appearance, links
        'New user': 'Neuer Benutzer', 'Viewer': 'Betrachter', 'Admins change everything, viewers only see the dashboard (also when it is private).': 'Admins ändern alles, Betrachter sehen nur das Dashboard (auch wenn es privat ist).',
        'New password (min. 8)': 'Neues Passwort (mind. 8)', 'Repeat': 'Wiederholen', 'Create': 'Anlegen', 'factory password': 'Werkspasswort', 'My account': 'Mein Konto',
        'Colour scheme': 'Farbschema', 'Colour profile': 'Farbprofil', 'Own colours': 'Eigene Farben', 'Accent': 'Akzent', 'Accent 2': 'Akzent 2', 'Background': 'Hintergrund',
        'Pick a preset and change any colour you like. The preview is live – nothing is stored before “Save”. The same theme engine runs in HBlink4-FreeRadioID and the FRN dashboard, so one colour code looks the same everywhere.': 'Wähle eine Vorlage und ändere jede Farbe nach Wunsch. Die Vorschau ist live – gespeichert wird erst mit „Speichern“. Dieselbe Farbtechnik läuft in HBlink4-FreeRadioID und im FRN-Dashboard, ein Farbcode sieht also überall gleich aus.',
        'Click a colour to change it; ↺ takes it from the profile again.': 'Farbe anklicken zum Ändern; ↺ nimmt sie wieder aus dem Profil.', 'Back to the profile colour': 'Zurück zur Profilfarbe', 'Page colour behind everything': 'Seitenfarbe hinter allem',
        'Buttons, numbers, active tabs': 'Schaltflächen, Zahlen, aktive Tabs', 'Second colour of buttons and the title': 'Zweite Farbe von Schaltflächen und Titel', 'Glow top left': 'Leuchten oben links', 'Glow top right': 'Leuchten oben rechts',
        'Glow bottom': 'Leuchten unten', 'Card tint': 'Kartentönung', 'Colour mixed into the glass cards': 'In die Glaskarten gemischte Farbe', 'Card brightness': 'Kartenhelligkeit', 'How strongly the glass cards stand out': 'Wie stark die Glaskarten hervortreten',
        'Glass blur': 'Glasunschärfe', 'Background glow': 'Hintergrundleuchten', 'Roundness': 'Rundung', 'Corners of cards and buttons': 'Ecken von Karten und Schaltflächen', 'Off = faster on old phones': 'Aus = schneller auf alten Handys',
        'Readable (contrast 18.3 : 1)': 'Gut lesbar (Kontrast 18,3 : 1)', 'Empty = suits the background automatically': 'Leer = passt sich automatisch dem Hintergrund an', 'Default': 'Standard', 'from profile': 'aus dem Profil',
        'Copy the scheme to another N8 dashboard (HBlink4-FreeRadioID → Appearance, FRN → Theme) or paste one from there.': 'Kopiere das Schema in ein anderes N8-Dashboard (HBlink4-FreeRadioID → Aussehen, FRN → Theme) oder füge eines von dort ein.',
        'Export / import': 'Export / Import', 'Link menu': 'Link-Menü', 'Show the link menu': 'Link-Menü anzeigen', 'Button text': 'Text der Schaltfläche', 'Link': 'Link', 'Open in a new tab': 'In neuem Tab öffnen', 'New tab': 'Neuer Tab',
        'Site icon': 'Seitensymbol', 'Icon': 'Symbol', 'Fetch the favicon of the page': 'Favicon der Seite holen', 'Refresh site icons now': 'Seitensymbole jetzt neu laden',
        'Shown in the header for everybody. With “site icon” the hotspot fetches the favicon of the linked page once, keeps it in its database and shows it in the menu (the emoji is the fallback, e.g. while offline).': 'Steht für alle in der Kopfzeile. Mit „Seitensymbol“ holt der Hotspot einmal das Favicon der verlinkten Seite, behält es in seiner Datenbank und zeigt es im Menü (das Emoji ist der Ersatz, z. B. offline).',

        // admin: system, updates, logs, files
        'Hardware': 'Hardware', 'Board': 'Board', 'CPU temperature': 'CPU-Temperatur', 'Memory': 'Speicher', 'SD card': 'SD-Karte', 'Load': 'Last', 'Up': 'Läuft', 'Reboot': 'Neu starten', 'Shut down': 'Herunterfahren',
        'Services': 'Dienste', 'active': 'aktiv', 'stopped': 'gestoppt', 'MQTT live data': 'MQTT-Live-Daten', 'MQTT broker (mosquitto)': 'MQTT-Broker (mosquitto)', 'N8-Hotspot web interface': 'N8-Hotspot-Weboberfläche',
        'Data': 'Daten', 'Calls stored': 'Gespeicherte Gespräche', 'IDs': 'IDs', 'Updated': 'Aktualisiert', 'No Linux console on the modem UART': 'Keine Linux-Konsole auf dem Modem-UART',
        'Permissions': 'Berechtigungen', 'What the web interface may do: open the modem ports (scan, calibration), restart the services after an update, update its own folder.': 'Was die Weboberfläche darf: die Modem-Ports öffnen (Suche, Kalibrierung), die Dienste nach einem Update neu starten, ihren eigenen Ordner aktualisieren.',
        'Web interface is in the group dialout (modem scan, calibration)': 'Weboberfläche ist in der Gruppe dialout (Modemsuche, Kalibrierung)', 'sudo rule for service restarts (/etc/sudoers.d/n8hotspot)': 'sudo-Regel für Neustarts der Dienste (/etc/sudoers.d/n8hotspot)',
        'Program folder /opt/n8hotspot is writable (Update now)': 'Programmordner /opt/n8hotspot ist beschreibbar (Update jetzt)', 'Python environment is writable (new packages after an update)': 'Python-Umgebung ist beschreibbar (neue Pakete nach einem Update)',
        'Everything in order.': 'Alles in Ordnung.', 'Check again': 'Erneut prüfen', 'present': 'vorhanden', 'group dialout, mode 660': 'Gruppe dialout, Modus 660',
        'Update settings': 'Update-Einstellungen', 'Check for updates': 'Auf Updates prüfen', 'Asks GitHub every full hour (no login, no data about your hotspot is sent).': 'Fragt jede volle Stunde bei GitHub (ohne Login, es werden keine Daten über deinen Hotspot gesendet).',
        'Check every (hours)': 'Prüfen alle (Stunden)', 'Install automatically': 'Automatisch installieren', 'Installs a new version by itself during the chosen hour – only when nobody is transmitting and no calibration runs.': 'Installiert eine neue Version selbst in der gewählten Stunde – nur wenn niemand sendet und keine Kalibrierung läuft.',
        'Hour for automatic updates': 'Stunde für automatische Updates', 'Restart MMDVMHost & DMRGateway': 'Funkdienst neu starten', 'After an update the ini files are written again and both radio services restart, the web interface always restarts.': 'Nach einem Update wird die Konfiguration neu geschrieben und der Funkdienst neu gestartet; die Weboberfläche startet immer neu.',
        'Repository': 'Repository', 'Branch': 'Branch', 'Source': 'Quelle', 'Installed version': 'Installierte Version', 'Date of the installed version': 'Datum der installierten Version',
        'Show system journal': 'Systemjournal anzeigen', 'Config files': 'Konfigurationsdateien', 'Generated from the settings. Additional lines: Settings → Expert.': 'Aus den Einstellungen erzeugt. Zusätzliche Zeilen: Einstellungen → Experte.', 'Folder': 'Ordner',
        'Change log': 'Änderungsprotokoll', 'Sessions & log': 'Sitzungen & Protokoll', 'Active sessions': 'Aktive Sitzungen', 'Who': 'Wer', 'What': 'Was', 'End': 'Beenden', 'Address': 'Adresse',
        'This installation is not a git checkout – update with <code>sudo /opt/n8hotspot/scripts/update.sh</code>.': 'Diese Installation ist kein git-Checkout – aktualisieren mit <code>sudo /opt/n8hotspot/scripts/update.sh</code>.',
        'Please restart N8-Hotspot by hand: sudo systemctl restart n8hotspot': 'Bitte N8-Hotspot von Hand neu starten: sudo systemctl restart n8hotspot',
        '1. Download exactly': '1. Genau diesen Stand laden:', '(fast-forward only, no local changes)': '(nur vorwärts, keine lokalen Änderungen)', '2. Python packages if requirements.txt changed': '2. Python-Pakete, wenn requirements.txt sich geändert hat',
        '3. ini files again, restart MMDVMHost and DMRGateway': '3. ini-Dateien neu, MMDVMHost und DMRGateway neu starten', '3. ini files again': '3. ini-Dateien neu', '4. Restart the web interface – the page reloads by itself': '4. Weboberfläche neu starten – die Seite lädt von selbst neu',

        // 1.5.0: live view as a radio, vocoder & signal, services, permissions & sudo, update log (N8 Admin-Kit)
        'Receiving from a radio (RF)': 'Empfang von einem Funkgerät (RF)', 'Transmitting to the radios (from the network)': 'Sendet an die Funkgeräte (aus dem Netz)',
        'Mode of MMDVMHost': 'Betriebsart von MMDVMHost', 'Connection to the DMR server': 'Verbindung zum DMR-Server',
        'no network': 'kein Netz', 'failed': 'fehlgeschlagen', 'connecting': 'verbindet', 'not used · simplex hotspot (TS2 only)': 'nicht genutzt · Simplex-Hotspot (nur TS2)', 'Not used': 'Nicht genutzt', 'Simplex hotspot – only TS2': 'Simplex-Hotspot – nur TS2',
        'Last:': 'Zuletzt:', 'Nothing heard yet': 'Noch nichts gehört', 'no RSSI': 'kein RSSI', 'Data': 'Daten',
        'Bit error rate – below 1 % clean, above 3 % the vocoder struggles': 'Bitfehlerrate – unter 1 % sauber, über 3 % kämpft der Vocoder',
        'Vocoder & signal': 'Vocoder & Signal', 'BER live': 'BER live', 'Last calls · BER (RF) / loss (network)': 'Letzte Durchgänge · BER (Funk) / Verlust (Netz)',
        'RSSI (RF)': 'RSSI (Funk)', 'Voice quality today': 'Sprachqualität heute', 'RF': 'Funk',
        'Network call – BER is measured on RF only': 'Netz-Durchgang – BER wird nur über Funk gemessen', 'Waiting for an RF call …': 'Warte auf einen Funk-Durchgang …',
        'No calls yet.': 'Noch keine Durchgänge.', 'No RF call today.': 'Heute noch kein Funk-Durchgang.', 'no RF call today': 'heute noch kein Funk-Durchgang',
        'Ø BER (RF)': 'Ø BER (Funk)', 'max. BER': 'max. BER', 'Ø loss (network)': 'Ø Verlust (Netz)', 'Voice frames (AMBE+2)': 'Sprachrahmen (AMBE+2)',
        'via RF / network': 'über Funk / Netz', 'lost on the network': 'im Netz verloren', 'Calls': 'Gespräche', 'Airtime': 'Sprechzeit', 'RF BER': 'Funk-BER',
        'Services': 'Dienste', 'Status, autostart and start · stop · restart – only what this hotspot allows (sudo rules of the N8 Admin-Kit).':
            'Zustand, Autostart und Starten · Stoppen · Neu starten – nur, was dieser Hotspot erlaubt (sudo-Regeln des N8 Admin-Kits).',
        'running': 'läuft', 'stopped': 'gestoppt', 'starting': 'startet', 'Autostart': 'Autostart', 'Autostart on': 'Autostart an',
        'Not set up yet – run once on the console:': 'Noch nicht eingerichtet – einmal auf der Konsole ausführen:', 'Start': 'Starten', 'Stop': 'Stoppen', 'Restart': 'Neu starten',
        'Permissions & sudo': 'Berechtigungen & sudo', 'all fine': 'alles in Ordnung', 'not set up': 'nicht eingerichtet',
        'Program (root, read-only for the service), data and passwords, services, sudo, “Update now” and the modem port.':
            'Programm (root, für den Dienst schreibgeschützt), Daten und Passwörter, Dienste, sudo, „Update jetzt“ und die Modem-Schnittstelle.',
        'Console:': 'Konsole:', 'or': 'oder', 'Service user': 'Dienst-Benutzer', 'Program': 'Programm', 'Modem port': 'Modem-Schnittstelle', 'systemd': 'systemd',
        'Checking …': 'Prüfe …', 'Fix': 'Korrigieren', 'Fixing …': 'Korrigiere …', 'Permissions fixed – all fine': 'Berechtigungen korrigiert – alles in Ordnung',
        'Some problems remain': 'Einige Fehler bleiben', 'Update log': 'Update-Protokoll', 'requested': 'angefordert',
        '“Update now” runs as root through': '„Update jetzt“ läuft als root über',
        ': fast-forward only, packages, services and ini files, permissions and sudo, restart, check of the web interface – if it does not answer, back to the previous version.':
            ': nur vorspulen, Pakete, Dienste und ini-Dateien, Berechtigungen und sudo, Neustart, Prüfung der Weboberfläche – antwortet sie nicht, zurück auf die vorige Version.',
        'Last update': 'Letztes Update', 'Message': 'Meldung', 'No update through the web interface yet.': 'Noch kein Update über die Weboberfläche.', 'Reload': 'Neu laden',
        'Versions': 'Versionen', 'Stop the service?': 'Dienst stoppen?', 'The hotspot does not work without it until you start it again.': 'Ohne ihn funktioniert der Hotspot nicht, bis du ihn wieder startest.',
        '1. Fast-forward to': '1. Vorspulen auf', '(stops if files were changed by hand)': '(bricht ab, wenn Dateien von Hand geändert wurden)',
        '2. Python packages, services and ini files, permissions and sudo (N8 Admin-Kit, as root)': '2. Python-Pakete, Dienste und ini-Dateien, Berechtigungen und sudo (N8 Admin-Kit, als root)',
        '3. Restart MMDVMHost, DMRGateway and the web interface': '3. Funkdienst und Weboberfläche neu starten',
        '4. Check of the web interface – if it does not answer, back to the previous version; the page reloads by itself': '4. Prüfung der Weboberfläche – antwortet sie nicht, zurück auf die vorige Version; die Seite lädt von selbst neu',
        'Weboberfläche startet neu …': 'Weboberfläche startet neu …',
        'Every minute as root: checks each service for real (web interface, MQTT, modem, login at the DMR server), restarts sick ones after 3 minutes (at most 4× per hour), notices internet outages and restarts the network services afterwards, and reports to a heartbeat address.': 'Jede Minute als root: prüft jeden Dienst wirklich (Weboberfläche, MQTT, Modem, Anmeldung am DMR-Server), startet kranke Dienste nach 3 Minuten neu (höchstens 4× je Stunde), erkennt Internet-Ausfälle und startet danach die Netzdienste neu, und meldet sich bei einer Heartbeat-Adresse.',
        'Keep-Alive': 'Keep-Alive', 'active': 'aktiv', 'off': 'aus', 'paused': 'pausiert', 'not running': 'läuft nicht', 'healthy': 'gesund',
        'stopped by hand – Keep-Alive waits': 'von Hand gestoppt – Keep-Alive wartet', 'Internet': 'Internet', 'reachable': 'erreichbar', 'Last check': 'Letzte Prüfung',
        'just now': 'gerade eben', 'Heartbeat': 'Heartbeat', 'Keep-Alive on': 'Keep-Alive an', 'Restart network services after an internet outage': 'Netzdienste nach einem Internet-Ausfall neu starten',
        'Heartbeat address': 'Heartbeat-Adresse', 'Heartbeat on errors (optional)': 'Heartbeat bei Fehlern (optional)',
        'Called every minute while everything is fine (Uptime Kuma “Push”, Healthchecks.io …) – it alerts you when the calls stop.': 'Wird jede Minute aufgerufen, solange alles in Ordnung ist (Uptime Kuma „Push“, Healthchecks.io …) – bleiben die Aufrufe aus, alarmiert es dich.',
        'Resume': 'Fortsetzen', 'Pause 1 h (maintenance)': '1 h pausieren (Wartung)', 'Keep-Alive log': 'Keep-Alive-Protokoll', 'Keep-Alive saved': 'Keep-Alive gespeichert',
        'Keep-Alive paused for 1 hour': 'Keep-Alive für 1 Stunde pausiert', 'Keep-Alive active again': 'Keep-Alive wieder aktiv', 'Set up once on the console:': 'Einmal auf der Konsole einrichten:',

    },
    rules: [
        [/^→ TG (\d+) · just now$/, '→ TG $1 · gerade eben'], [/^Show all ([\d.,]+)$/, 'Alle $1 anzeigen'], [/^\((\d+) without picture\)$/, '($1 ohne Bild)'],
        [/^List of the N8schicht: ([\d.,]+) names$/, 'Liste der N8schicht: $1 Namen'], [/^(.+) – my account$/, '$1 – mein Konto'], [/^(.+) is starting$/, '$1 startet'],
        [/^Simplex · CC(\d+)$/, 'Simplex · FC$1'], [/^CC(\d+)$/, 'FC$1'], [/^Hotspot · DMR (Simplex|Duplex)$/, 'Hotspot · DMR $1'],
        [/^today · (\d+) RF \/ (\d+) network$/, 'heute · $1 Funk / $2 Netz'], [/^(\d+) problem\(s\)$/, '$1 Fehler'], [/^(\d+) checks in order$/, '$1 Prüfungen in Ordnung'], [/^(.+) · TS(\d) · now · (\d+) s$/, '$1 · TS$2 · jetzt · $3 s'], [/^(.+) · TS(\d) · last RF call · (\d+) s$/, '$1 · TS$2 · letzter Funk-Durchgang · $3 s'],
        [/^Stop (.+)\?$/, '$1 stoppen?'], [/^down since (.+)$/, 'weg seit $1'], [/^(\d+)× restarted(.*)$/, '$1× neu gestartet$2'], [/^failed · (.+)$/, 'fehlgeschlagen · $1'], [/^Duplex · CC(\d+)$/, 'Duplex · FC$1'], [/^(\d+) min ago$/, 'vor $1 Min.'],
    ],
});

/* 1.6: texts found without translation by the language scan */
N8Kit.i18n.add({
    base: 'de',
    en: {
        "Alle Ports des N8 Hotspot an einer Stelle. Der Hotspot braucht keine Portfreigabe im Router: er verbindet sich nur nach draußen (DMR-Server); die Weboberfläche ist für das Heimnetz.": "All ports of the N8 Hotspot in one place. The hotspot needs no port forwarding in the router: it only connects outwards (DMR server); the web interface is for the home network.",
        "🌐 Weboberfläche": "🌐 Web interface",
        "Weboberfläche": "Web interface",
        "steht im systemd-Dienst (N8HS_PORT)": "set in the systemd service (N8HS_PORT)",
        "Server und Passwort unter Betrieb → Einstellungen → DMR-Netz.": "Server and password under Operation → Settings → DMR network.",
        "Verbindungen zwischen den Diensten auf dem Hotspot – nichts freigeben.": "Connections between the services on the hotspot – do not open anything.",
        "Live-Daten von MMDVMHost und DMRGateway an die Weboberfläche (127.0.0.1)": "Live data from MMDVMHost and DMRGateway to the web interface (127.0.0.1)",
        "Update-Auslöser („Update jetzt“)": "Update trigger (“Update now”)",
        "Demo – keine echte Prüfung": "Demo – no real check",
        "DMR-Server-Port": "DMR server port",
        "DMRGateway (DMR-Server)": "DMRGateway (DMR server)",
    },
    rules: [
        [/^zu (\S+) \(HomeBrew, Standard (\d+)\)$/, "to $1 (HomeBrew, default $2)"],
    ]
});

/* 1.6: English texts without German (language scan) */
N8Kit.i18n.add({
    base: 'en',
    de: {
        "7-digit ID from radioid.net / FreeRadioID.net": "7-stellige ID von radioid.net / FreeRadioID.net",
        ". MMDVMHost and DMRGateway stop while the calibration runs.": ". MMDVMHost und DMRGateway stoppen, solange die Kalibrierung läuft.",
        ". The hotspot starts again with the new offset.": ". Der Hotspot startet danach mit dem neuen Offset.",
        "Transmit with your radio – the BER appears here": "Mit dem Funkgerät senden – die BER erscheint hier",
        "with the next ID list update": "mit der nächsten Aktualisierung der ID-Liste",
        "You are using the factory login. Choose your own username and password – the factory login stops working then.": "Du nutzt den Werks-Login. Wähle einen eigenen Benutzernamen und ein eigenes Passwort – der Werks-Login funktioniert danach nicht mehr.",
    },
    rules: [
        [/^([\d.,]+ ?[KMGT]?B) of ([\d.,]+ ?[KMGT]?B)$/, "$1 von $2"],
    ]
});

/* 1.13.0: portal feed for the adn-frn-server */
N8Kit.i18n.add({
    base: 'en',
    de: {
        "Live data for the ADN portal page": "Live-Daten für die Portal-Seite des ADN FRN Servers",
        "The portal page of the adn-frn-server in the same network shows this hotspot as a widget (status, talking now, last heard) – only into the local network, encrypted with the sync key":
            "Die Portal-Seite eines adn-frn-server im selben Netz zeigt diesen Hotspot als Widget (Status, wer gerade spricht, zuletzt gehört) – nur ins lokale Netz, verschlüsselt mit dem Sync-Schlüssel",
        "Sync key for the ADN portal page": "Sync-Schlüssel für die Portal-Seite",
        "Copy it from the portal (adn-frn-server: 📰 Portal → 🧩 Widgets → 🎲 New key) – at least 24 characters":
            "Aus dem Portal kopieren (adn-frn-server: 📰 Portal → 🧩 Widgets → 🎲 Neuer Schlüssel) – mindestens 24 Zeichen",
    },
});

/* 2.0.0: calibration inside n8radio, modem firmware */
N8Kit.i18n.add({
    base: 'en',
    de: {
        'Measures live while the hotspot keeps running – nothing has to be stopped.': 'Misst live, während der Hotspot weiterläuft – nichts muss gestoppt werden.',
        'Receive (RX offset)': 'Empfang (RX-Offset)', 'Transmit (TX offset)': 'Senden (TX-Offset)',
        'Program a simplex channel on the hotspot frequency in your radio (frequency and color code below), any talkgroup.': 'Programmiere im Funkgerät einen Simplex-Kanal auf der Hotspot-Frequenz (Frequenz und Farbcode unten), beliebige Talkgroup.',
        'Press Start. Calls from the network pause during the measurement.': 'Drücke Start. Gespräche aus dem Netz pausieren während der Messung.',
        'Keep the radio keyed (no need to talk) and press “Find automatically” – or move the offset yourself until the BER is lowest.': 'Halte die Sendetaste gedrückt (sprechen ist nicht nötig) und drücke „Automatisch finden“ – oder verschiebe den Offset selbst, bis die BER am kleinsten ist.',
        'Press “Save & finish”. The new offset is active at once.': 'Drücke „Speichern & beenden“. Der neue Offset gilt sofort.',
        'Have a receiver or a second radio ready on the TX frequency, ideally with a frequency or BER display.': 'Halte einen Empfänger oder ein zweites Funkgerät auf der TX-Frequenz bereit, am besten mit Frequenz- oder BER-Anzeige.',
        'Press Start: the modem transmits the DMR 1031 Hz test signal for at most two minutes.': 'Drücke Start: das Modem sendet höchstens zwei Minuten lang das DMR-Testsignal 1031 Hz.',
        'Move the TX offset until the receiver shows no frequency error (or the clearest tone).': 'Verschiebe den TX-Offset, bis der Empfänger keine Frequenzablage mehr zeigt (oder den klarsten Ton).',
        'Press “Save & finish”.': 'Drücke „Speichern & beenden“.',
        'RX frequency': 'RX-Frequenz', 'TX frequency': 'TX-Frequenz', 'Color code': 'Farbcode', 'Start': 'Start', 'Switch': 'Wechseln',
        'Save & finish': 'Speichern & beenden', 'Discard': 'Verwerfen', 'Use the RX offset for TX as well (simplex hotspots: the same crystal)': 'RX-Offset auch für TX übernehmen (Simplex-Hotspots: derselbe Quarz)',
        'Live': 'Live', 'stopped': 'gestoppt', '● transmitting': '● sendet', '● searching': '● sucht', '● measuring': '● misst',
        'The modem transmits the 1031 Hz test signal': 'Das Modem sendet das Testsignal 1031 Hz', 'Signal received': 'Signal empfangen',
        'Waiting for a signal: key the radio (DMR, hotspot frequency)': 'Warte auf ein Signal: Funkgerät auf Sendung (DMR, Hotspot-Frequenz)',
        'TX test signal': 'TX-Testsignal', 'RX offset': 'RX-Offset', 'TX offset': 'TX-Offset', 'Find automatically': 'Automatisch finden', 'Searching …': 'Sucht …',
        'Key your radio – the BER appears here': 'Sende mit dem Funkgerät – hier erscheint die BER', 'Best RX offset': 'Bester RX-Offset',
        'Fine search': 'Feinsuche', 'Coarse search': 'Grobsuche', 'points': 'Messpunkte', 'no signal – sweep stopped': 'kein Signal – Suche abgebrochen', 'cancelled': 'abgebrochen',
        'Transmit the test signal?': 'Testsignal senden?', 'Transmit': 'Senden',
        'The modem transmits on the hotspot frequency for at most two minutes. Only start it with an antenna or a dummy load connected.': 'Das Modem sendet höchstens zwei Minuten auf der Hotspot-Frequenz. Nur mit angeschlossener Antenne oder Dummy-Load starten.',
        'Keep the radio keyed – the search takes about a minute': 'Sendetaste gedrückt halten – die Suche dauert etwa eine Minute',
        'Saved': 'Gespeichert', 'Calibration ended, offsets unchanged': 'Kalibrierung beendet, Offsets unverändert',
        'The calibration needs the radio service of N8-Hotspot 2.0. Finish the update first (Admin → System → Update).': 'Die Kalibrierung braucht den Funkdienst von N8-Hotspot 2.0. Schließe zuerst das Update ab (Admin → System → Update).',
        'Modem firmware': 'Modem-Firmware', 'What answers on the modem port right now.': 'Was gerade am Modem-Port antwortet.', 'Firmware': 'Firmware',
        'not installed': 'nicht installiert', 'Operation': 'Betrieb', 'Running for': 'Läuft seit', 'Last reset': 'Letzter Neustart', 'Buffer overflows': 'Pufferüberläufe',
        'This modem does not report an ADF7021 – N8-DMR-Modem is only for MMDVM_HS boards (hotspot boards with ADF7021).': 'Dieses Modem meldet keinen ADF7021 – N8-DMR-Modem ist nur für MMDVM_HS-Boards (Hotspot-Boards mit ADF7021).',
        'MMDVMHost is still in use: it is stopped while the firmware is written and started again afterwards.': 'MMDVMHost ist noch in Betrieb: er wird während des Schreibens gestoppt und danach wieder gestartet.',
        'fits your modem': 'passt zu deinem Modem', 'checksum wrong': 'Prüfsumme falsch', 'No firmware bundled.': 'Keine Firmware mitgeliefert.',
        'The board could not be recognised – choose the variant printed on your board. A wrong TCXO value only gives a wrong frequency and can be fixed by writing again.': 'Das Board wurde nicht erkannt – wähle die Variante, die auf deinem Board steht. Ein falscher TCXO-Wert ergibt nur eine falsche Frequenz und lässt sich durch erneutes Schreiben beheben.',
        'Write firmware': 'Firmware schreiben', 'Own file': 'Eigene Datei', 'A .bin you built yourself (e.g. from the source code). It is checked before anything is written.': 'Eine selbst gebaute .bin (z. B. aus dem Quellcode). Sie wird geprüft, bevor etwas geschrieben wird.',
        'USB board with bootloader (image from 0x08002000)': 'USB-Board mit Bootloader (Image ab 0x08002000)', 'Check file': 'Datei prüfen', 'File': 'Datei', 'Size': 'Größe',
        'Write this file': 'Diese Datei schreiben', 'Choose a file first': 'Bitte zuerst eine Datei wählen', 'File checked': 'Datei geprüft', 'Choose a variant': 'Bitte eine Variante wählen',
        'your own file': 'deine eigene Datei', 'Write the modem firmware?': 'Modem-Firmware schreiben?', 'Write': 'Schreiben',
        'The hotspot is off the air for about a minute. Do not switch it off while the firmware is written.': 'Der Hotspot ist etwa eine Minute nicht in der Luft. Während des Schreibens nicht ausschalten.',
        'Update': 'Update', 'ready': 'bereit', '● writing': '● schreibt', '● checking': '● prüft', '✓ done': '✓ fertig', '⚠️ check': '⚠️ prüfen', '✕ failed': '✕ fehlgeschlagen',
        'Choose a firmware below and press Write.': 'Wähle unten eine Firmware und drücke Schreiben.',
        'Offsets are limited to ±10 kHz.': 'Offsets sind auf ±10 kHz begrenzt.', 'No offset.': 'Kein Offset.', 'No uploaded file.': 'Keine hochgeladene Datei.', 'Please confirm.': 'Bitte bestätigen.',
        'Unknown firmware variant.': 'Unbekannte Firmware-Variante.', 'A firmware update is already running.': 'Ein Firmware-Update läuft bereits.',
        'Somebody is transmitting right now – please try again when the call has ended.': 'Gerade sendet jemand – bitte nach dem Durchgang noch einmal versuchen.',
        'The calibration is running – stop it first.': 'Die Kalibrierung läuft – bitte zuerst beenden.',
        'The bundled file does not match its checksum – update N8-Hotspot again.': 'Die mitgelieferte Datei passt nicht zu ihrer Prüfsumme – N8-Hotspot bitte erneut aktualisieren.',
        'The radio service n8radio does not answer (Admin → System → Services).': 'Der Funkdienst n8radio antwortet nicht (Admin → System → Dienste).',
        'the modem is not open': 'das Modem ist nicht geöffnet', 'a call is running, please wait until it ends': 'ein Durchgang läuft, bitte warten, bis er endet',
        'offset out of range (±10 kHz)': 'Offset außerhalb des Bereichs (±10 kHz)', 'TX time limit reached': 'TX-Zeitgrenze erreicht',
        'Radio service stopped': 'Funkdienst gestoppt', 'Radio service applied the settings': 'Funkdienst hat die Einstellungen übernommen', 'Radio service': 'Funkdienst',
        'The port the radio service already uses is not touched; its modem info comes from the radio service.': 'Der Port, den der Funkdienst schon nutzt, wird nicht angefasst; seine Modem-Angaben kommen vom Funkdienst.',
        'Releasing the modem, scanning, taking it back …': 'Modem wird freigegeben, gesucht, wieder übernommen …',
        'The radio service has a port open, so it is not asked directly.': 'Der Funkdienst hat einen Port offen, er wird deshalb nicht direkt gefragt.',
        'The radio service itself has no modem connection.': 'Der Funkdienst selbst hat keine Modem-Verbindung.',
        'For a full scan the radio service can release the modem for a few seconds.': 'Für eine vollständige Suche kann der Funkdienst das Modem ein paar Sekunden freigeben.',
        'The radio service has a port open, so it is not asked directly. The radio service itself has no modem connection.': 'Der Funkdienst hat einen Port offen, deshalb wird er nicht direkt gefragt. Der Funkdienst selbst hat keine Verbindung zum Modem.',
        'Release the modem & scan': 'Modem freigeben & suchen', 'The radio service released the modem for the scan and has it again.': 'Der Funkdienst hat das Modem für die Suche freigegeben und wieder übernommen.',
        'MMDVMHost (1.x, rollback)': 'MMDVMHost (1.x, Rückfall)',
        'Callsigns and names for the dashboard and the radio service (DMRIds.dat).': 'Rufzeichen und Namen für das Dashboard und den Funkdienst (DMRIds.dat).',
        'Modem & RF': 'Modem & Funk', 'The radio service takes them over when you apply them.': 'Der Funkdienst übernimmt sie, sobald du sie anwendest.', 'Mode of the modem': 'Betriebsart des Modems',
        'Apply now': 'Jetzt anwenden', 'Applying …': 'Wird angewendet …', 'n8radio & N8-DMR-Modem · MMDVM by G4KLX & MMDVM_HS by CA6JAU, thanks': 'n8radio & N8-DMR-Modem · MMDVM von G4KLX & MMDVM_HS von CA6JAU, danke',
        'off': 'aus', 'no fix': 'kein Fix', 'sent': 'gesendet', 'connecting': 'verbindet', 'failed': 'fehlgeschlagen',
        'Leftovers of version 1.x': 'Altteile von Version 1.x',
        'MMDVMHost, DMRGateway, MMDVMCal and the MQTT broker are not needed any more since the radio service n8radio took over. They stay until you remove them, so the update could go back to 1.x.': 'MMDVMHost, DMRGateway, MMDVMCal und der MQTT-Broker werden nicht mehr gebraucht, seit der Funkdienst n8radio übernommen hat. Sie bleiben, bis du sie entfernst – so könnte das Update noch auf 1.x zurück.',
        'Nothing left – the hotspot runs with the radio service only.': 'Nichts mehr übrig – der Hotspot läuft nur noch mit dem Funkdienst.',
        'The update has not switched over to the radio service yet.': 'Das Update hat noch nicht auf den Funkdienst umgestellt.',
        'The radio service delivers no live data right now – removing is only possible while it runs.': 'Der Funkdienst liefert gerade keine Live-Daten – entfernen geht nur, solange er läuft.',
        'Show what would be removed': 'Zeigen, was entfernt würde', 'Remove leftovers': 'Altteile entfernen', 'Working …': 'Läuft …',
        'Remove the leftovers of 1.x?': 'Altteile von 1.x entfernen?', 'Remove': 'Entfernen', 'Leftovers removed': 'Altteile entfernt', 'Removing failed – see the output': 'Entfernen fehlgeschlagen – siehe Ausgabe',
        'MMDVMHost, DMRGateway, MMDVMCal, their services and the MQTT broker are removed, the ini files are kept as a backup. Going back to 1.x is not possible afterwards.': 'MMDVMHost, DMRGateway, MMDVMCal, ihre Dienste und der MQTT-Broker werden entfernt, die ini-Dateien als Sicherung aufgehoben. Zurück auf 1.x geht danach nicht mehr.',
        'The cleanup is already running.': 'Das Aufräumen läuft bereits.', 'Only possible when the radio service n8radio runs and delivers live data.': 'Nur möglich, wenn der Funkdienst n8radio läuft und Live-Daten liefert.',
        'power-on': 'Einschalten', 'reset pin': 'Reset-Pin (Taste oder GPIO)', 'watchdog': 'Watchdog', 'software': 'Software', 'low power': 'Unterspannung', 'window watchdog': 'Fenster-Watchdog', 'watchdog on': 'Watchdog an',
        'Additional lines for the ini files of 1.x (only until the update switched over)': 'Zusätzliche Zeilen für die ini-Dateien von 1.x (nur bis das Update umgestellt hat)',
        'Blocked IDs': 'Gesperrte IDs', 'DMR IDs that may not use the hotspot via RF, separated by commas': 'DMR-IDs, die den Hotspot über Funk nicht nutzen dürfen, durch Kommas getrennt',
        'GPS': 'GPS', 'Position of the hotspot: GPS receiver or fixed': 'Position des Hotspots: GPS-Empfänger oder fest',
        'Position source': 'Positionsquelle', 'Fixed = latitude/longitude from Station. gpsd = GPS daemon on this Pi. NMEA = GPS receiver on a serial port': 'Fest = Breite/Länge aus „Station“. gpsd = GPS-Dienst auf diesem Pi. NMEA = GPS-Empfänger an einer seriellen Schnittstelle',
        'Fixed (Station settings)': 'Fest (Angaben unter Station)', 'NMEA receiver (serial)': 'NMEA-Empfänger (seriell)', 'Off': 'Aus',
        'NMEA serial port': 'NMEA-Schnittstelle', 'Only for NMEA, e.g. /dev/ttyUSB0 or /dev/ttyACM1': 'Nur für NMEA, z. B. /dev/ttyUSB0 oder /dev/ttyACM1', 'NMEA speed': 'NMEA-Geschwindigkeit',
        'gpsd address': 'gpsd-Adresse', 'gpsd port': 'gpsd-Port',
        'D-APRS': 'D-APRS', 'Positions to APRS-IS (aprs.fi)': 'Positionen an APRS-IS (aprs.fi)', 'Send positions to APRS-IS': 'Positionen an APRS-IS senden',
        'The hotspot position (with GPS: live, SmartBeaconing) and positions of radios that send GPS over DMR': 'Die Position des Hotspots (mit GPS: live, SmartBeaconing) und die Positionen von Funkgeräten, die GPS über DMR senden',
        'SSID of the hotspot': 'SSID des Hotspots', 'Usually 15 for a DMR hotspot': 'Meist 15 für einen DMR-Hotspot', 'APRS-IS server': 'APRS-IS-Server', 'APRS-IS port': 'APRS-IS-Port',
        'Passcode': 'Passcode', 'Empty = computed from the callsign': 'Leer = aus dem Rufzeichen berechnet', 'Symbol': 'Symbol',
        'Antenna (/r)': 'Antenne (/r)', 'Gateway (/&)': 'Gateway (/&)', 'Car (/>)': 'Auto (/>)', 'Person (/[)': 'Person (/[)', 'House (/-)': 'Haus (/-)', 'D-Star style gateway (D&)': 'Gateway im D-Star-Stil (D&)',
        'Comment': 'Kommentar', 'Beacon the hotspot': 'Hotspot-Position senden', 'Gate radio positions (D-APRS)': 'Positionen der Funkgeräte weiterleiten (D-APRS)',
        'Positions that radios send over DMR, with the callsign from the ID list': 'Positionen, die Funkgeräte über DMR senden, mit dem Rufzeichen aus der ID-Liste', 'SSID for radios': 'SSID für Funkgeräte',
        'Talker alias': 'Talker Alias', 'GPS position': 'GPS-Position',
        'Releasing the modem port': 'Modem-Port wird freigegeben', 'The radio service n8radio is not running – the port is free': 'Der Funkdienst n8radio läuft nicht – der Port ist frei', 'Written and verified. The radio service n8radio is stopped – start it (System → Services) so the modem is used again.': 'Geschrieben und geprüft. Der Funkdienst n8radio ist gestoppt – bitte starten (System → Dienste), damit das Modem wieder genutzt wird.', 'Writing': 'Schreiben', 'Verifying': 'Prüfen', 'Done': 'Fertig', 'Waiting for the modem with the new firmware': 'Warte auf das Modem mit der neuen Firmware',
        'Way to the bootloader': 'Weg in den Bootloader',
        'For serial boards (hats on the Pi and boards on a serial adapter) – like WPSD and Pi-Star with stm32flash. USB boards with bootloader use dfu-util instead.':
            'Für serielle Boards (Hats auf dem Pi und Boards an einem Seriell-Adapter) – wie bei WPSD und Pi-Star mit stm32flash. USB-Boards mit Bootloader nutzen stattdessen dfu-util.',
        'GPIO of the Pi': 'GPIO des Pi', 'Serial adapter (DTR/RTS)': 'Seriell-Adapter (DTR/RTS)', 'By hand (BOOT0 jumper)': 'Von Hand (BOOT0-Jumper)',
        'Serial port': 'Serielle Schnittstelle', 'Speed': 'Geschwindigkeit', 'BOOT0 (GPIO, BCM)': 'BOOT0 (GPIO, BCM)', 'Reset (GPIO, BCM)': 'Reset (GPIO, BCM)',
        'Wiring': 'Verdrahtung', 'Lines inverted (transistor stage)': 'Leitungen invertiert (Transistorstufe)',
        'Standard for MMDVM_HS_Hat, Dual Hat, ZUMspot RPi, NanoDV NPi, SkyBridge and the MMDVM repeater hats: UART /dev/ttyAMA0, BOOT0 on GPIO 20, reset on GPIO 21.':
            'Standard bei MMDVM_HS_Hat, Dual Hat, ZUMspot RPi, NanoDV NPi, SkyBridge und den MMDVM-Repeater-Hats: UART /dev/ttyAMA0, BOOT0 an GPIO 20, Reset an GPIO 21.',
        'For a board on a USB-serial adapter (FTDI, CP210x, CH340) with RTS and DTR wired to BOOT0 and reset, as with stm32flash -i.':
            'Für ein Board an einem USB-Seriell-Adapter (FTDI, CP210x, CH340), dessen RTS und DTR an BOOT0 und Reset gehen, wie bei stm32flash -i.',
        'After pressing Write: set BOOT0 to 1 and press the reset button of the board, the hotspot waits up to 90 seconds. Afterwards set BOOT0 back to 0 and press reset again.':
            'Nach „Schreiben“: BOOT0 auf 1 stellen und den Reset-Knopf des Boards drücken, der Hotspot wartet bis zu 90 Sekunden. Danach BOOT0 wieder auf 0 und noch einmal Reset drücken.',
        'Then set BOOT0 to 1 and press the reset button of the board.': 'Dann BOOT0 auf 1 stellen und den Reset-Knopf des Boards drücken.',
        'MMDVM repeater board (STM32F4/F7, up to 2 MB)': 'MMDVM-Repeaterboard (STM32F4/F7, bis 2 MB)',
        'Set BOOT0 to 1 (jumper) and press the reset button of the board – waiting for the bootloader': 'BOOT0 auf 1 (Jumper) und den Reset-Knopf des Boards drücken – warte auf den Bootloader',
        'Set BOOT0 back to 0 and press the reset button of the board': 'BOOT0 wieder auf 0 und den Reset-Knopf des Boards drücken',
        'Erasing the flash': 'Flash wird gelöscht', 'Starting the new firmware': 'Neue Firmware startet',
        'Unknown way to the bootloader.': 'Unbekannter Weg in den Bootloader.', 'Not a serial port (e.g. /dev/ttyAMA0 or /dev/ttyUSB0).': 'Keine serielle Schnittstelle (z. B. /dev/ttyAMA0 oder /dev/ttyUSB0).',
        'GPIO pins: two different BCM numbers from 2 to 27, not 14/15 (that is the UART).': 'GPIO-Pins: zwei verschiedene BCM-Nummern von 2 bis 27, nicht 14/15 (das ist der UART).',
    },
    rules: [
        [/^Own firmware for MMDVM_HS boards, simplex and duplex\. Free software \((.+)\); the source code is in$/, 'Eigene Firmware für MMDVM_HS-Boards, Simplex und Duplex. Freie Software ($1); der Quellcode liegt in'],
        [/^(Simplex|Duplex) · TCXO (.+) MHz · (GPIO|USB)$/, '$1 · TCXO $2 MHz · $3'],
        [/^RX (\d+) · TX (\d+) · frame errors (\d+)$/, 'RX $1 · TX $2 · Rahmenfehler $3'],
        [/^(.+) \(radio service stopped\)$/, '$1 (Funkdienst gestoppt)'],
        [/^Not accepted: (.+)$/, 'Nicht angenommen: $1'], [/^The file is too big \(at most (\d+) KB\)\.$/, 'Die Datei ist zu groß (höchstens $1 KB).'],
        [/^Saved: RX (.+) · TX (.+)$/, 'Gespeichert: RX $1 · TX $2'],
        [/^Modem answers: (.+)$/, 'Modem antwortet: $1'], [/^Failed: (.+)$/, 'Fehlgeschlagen: $1'],
        [/^Bootloader: BOOT0 \((GPIO \d+|RTS|DTR)\) high, reset \((GPIO \d+|RTS|DTR)\)$/, 'Bootloader: BOOT0 ($1) auf high, Reset ($2)'],
        [/^Bootloader found: (.+), (\d+) KB flash$/, 'Bootloader gefunden: $1, $2 KB Flash'],
    ],
});

/* 2.0.0: calibration and modem firmware in the other languages (texts without translation stay English) */
(() => {
    const K = ['Measures live while the hotspot keeps running – nothing has to be stopped.', 'Receive (RX offset)', 'Transmit (TX offset)',
        'Program a simplex channel on the hotspot frequency in your radio (frequency and color code below), any talkgroup.',
        'Press Start. Calls from the network pause during the measurement.',
        'Keep the radio keyed (no need to talk) and press “Find automatically” – or move the offset yourself until the BER is lowest.',
        'Press “Save & finish”. The new offset is active at once.', 'RX frequency', 'TX frequency', 'Color code', 'Save & finish', 'Discard',
        'Use the RX offset for TX as well (simplex hotspots: the same crystal)', '● measuring', '● searching', 'Signal received', 'RX offset', 'TX offset',
        'Find automatically', 'Best RX offset', 'Coarse search', 'Fine search', 'points', 'Press Start',
        'Waiting for a signal: key the radio (DMR, hotspot frequency)', 'Modem firmware'];
    const T = {
        en: null,
        fr: ['Mesure en direct pendant que le hotspot continue de fonctionner – rien à arrêter.', 'Réception (décalage RX)', 'Émission (décalage TX)',
            'Programmez dans votre radio un canal simplex sur la fréquence du hotspot (fréquence et code couleur ci-dessous), n’importe quel groupe.',
            'Appuyez sur Démarrer. Les appels du réseau sont suspendus pendant la mesure.',
            'Maintenez l’émission (inutile de parler) et appuyez sur « Trouver automatiquement » – ou déplacez vous-même le décalage jusqu’au BER le plus bas.',
            'Appuyez sur « Enregistrer et terminer ». Le nouveau décalage s’applique immédiatement.', 'Fréquence RX', 'Fréquence TX', 'Code couleur',
            'Enregistrer et terminer', 'Abandonner', 'Utiliser aussi le décalage RX pour TX (hotspots simplex : le même quartz)', '● mesure', '● recherche',
            'Signal reçu', 'Décalage RX', 'Décalage TX', 'Trouver automatiquement', 'Meilleur décalage RX', 'Recherche grossière', 'Recherche fine', 'points',
            'Appuyez sur Démarrer', 'En attente d’un signal : passez en émission (DMR, fréquence du hotspot)', 'Firmware du modem'],
        hu: ['Élőben mér, miközben a hotspot tovább működik – semmit sem kell leállítani.', 'Vétel (RX-eltolás)', 'Adás (TX-eltolás)',
            'Állítson be a rádióján egy szimplex csatornát a hotspot frekvenciáján (frekvencia és színkód lent), bármilyen beszélgetőcsoporttal.',
            'Nyomja meg az Indítást. A hálózati hívások a mérés alatt szünetelnek.',
            'Tartsa lenyomva az adásgombot (beszélni nem kell), és nyomja meg az „Automatikus keresés” gombot – vagy tolja el az eltolást, amíg a BER a legkisebb.',
            'Nyomja meg a „Mentés és befejezés” gombot. Az új eltolás azonnal érvényes.', 'RX-frekvencia', 'TX-frekvencia', 'Színkód',
            'Mentés és befejezés', 'Elvetés', 'Az RX-eltolás használata TX-hez is (szimplex hotspot: ugyanaz a kvarc)', '● mér', '● keres',
            'Jel érkezik', 'RX-eltolás', 'TX-eltolás', 'Automatikus keresés', 'Legjobb RX-eltolás', 'Durva keresés', 'Finom keresés', 'pont',
            'Nyomja meg az Indítást', 'Jelre vár: adjon a rádióval (DMR, hotspot frekvencia)', 'Modem firmware'],
        sv: ['Mäter live medan hotspoten fortsätter att gå – inget behöver stoppas.', 'Mottagning (RX-offset)', 'Sändning (TX-offset)',
            'Programmera en simplexkanal på hotspotens frekvens i din radio (frekvens och färgkod nedan), valfri talgrupp.',
            'Tryck på Starta. Samtal från nätet pausas under mätningen.',
            'Håll sändningsknappen nedtryckt (du behöver inte prata) och tryck på ”Hitta automatiskt” – eller flytta offseten själv tills BER är lägst.',
            'Tryck på ”Spara och avsluta”. Den nya offseten gäller direkt.', 'RX-frekvens', 'TX-frekvens', 'Färgkod',
            'Spara och avsluta', 'Förkasta', 'Använd RX-offseten även för TX (simplex-hotspots: samma kristall)', '● mäter', '● söker',
            'Signal mottagen', 'RX-offset', 'TX-offset', 'Hitta automatiskt', 'Bästa RX-offset', 'Grov sökning', 'Fin sökning', 'punkter',
            'Tryck på Starta', 'Väntar på signal: sänd med radion (DMR, hotspotens frekvens)', 'Modemfirmware'],
        nl: ['Meet live terwijl de hotspot gewoon doorloopt – er hoeft niets gestopt te worden.', 'Ontvangst (RX-offset)', 'Zenden (TX-offset)',
            'Programmeer in uw portofoon een simplexkanaal op de hotspotfrequentie (frequentie en kleurcode hieronder), willekeurige talkgroep.',
            'Druk op Starten. Gesprekken uit het netwerk pauzeren tijdens de meting.',
            'Houd de zendtoets ingedrukt (praten is niet nodig) en druk op „Automatisch zoeken” – of verschuif de offset zelf tot de BER het laagst is.',
            'Druk op „Opslaan en afronden”. De nieuwe offset geldt meteen.', 'RX-frequentie', 'TX-frequentie', 'Kleurcode',
            'Opslaan en afronden', 'Verwerpen', 'RX-offset ook voor TX gebruiken (simplex-hotspots: hetzelfde kristal)', '● meet', '● zoekt',
            'Signaal ontvangen', 'RX-offset', 'TX-offset', 'Automatisch zoeken', 'Beste RX-offset', 'Grove zoektocht', 'Fijne zoektocht', 'punten',
            'Druk op Starten', 'Wacht op een signaal: zend met de portofoon (DMR, hotspotfrequentie)', 'Modemfirmware'],
        it: ['Misura in tempo reale mentre l’hotspot continua a funzionare – non serve fermare nulla.', 'Ricezione (offset RX)', 'Trasmissione (offset TX)',
            'Programma nella radio un canale simplex sulla frequenza dell’hotspot (frequenza e color code qui sotto), qualsiasi talkgroup.',
            'Premi Avvia. Le chiamate dalla rete sono sospese durante la misura.',
            'Tieni premuto il PTT (non serve parlare) e premi «Trova automaticamente» – oppure sposta tu l’offset finché il BER è minimo.',
            'Premi «Salva e termina». Il nuovo offset vale subito.', 'Frequenza RX', 'Frequenza TX', 'Color code',
            'Salva e termina', 'Scarta', 'Usa l’offset RX anche per TX (hotspot simplex: stesso quarzo)', '● misura', '● cerca',
            'Segnale ricevuto', 'Offset RX', 'Offset TX', 'Trova automaticamente', 'Miglior offset RX', 'Ricerca grossolana', 'Ricerca fine', 'punti',
            'Premi Avvia', 'In attesa di segnale: trasmetti con la radio (DMR, frequenza dell’hotspot)', 'Firmware del modem'],
        es: ['Mide en directo mientras el hotspot sigue funcionando – no hay que detener nada.', 'Recepción (desplazamiento RX)', 'Transmisión (desplazamiento TX)',
            'Programe en su radio un canal simplex en la frecuencia del hotspot (frecuencia y código de color abajo), cualquier grupo de conversación.',
            'Pulse Iniciar. Las llamadas de la red se pausan durante la medición.',
            'Mantenga pulsado el PTT (no hace falta hablar) y pulse «Buscar automáticamente», o mueva usted el desplazamiento hasta que el BER sea el más bajo.',
            'Pulse «Guardar y terminar». El nuevo desplazamiento se aplica al instante.', 'Frecuencia RX', 'Frecuencia TX', 'Código de color',
            'Guardar y terminar', 'Descartar', 'Usar el desplazamiento RX también para TX (hotspots simplex: el mismo cristal)', '● midiendo', '● buscando',
            'Señal recibida', 'Desplazamiento RX', 'Desplazamiento TX', 'Buscar automáticamente', 'Mejor desplazamiento RX', 'Búsqueda gruesa', 'Búsqueda fina', 'puntos',
            'Pulse Iniciar', 'Esperando una señal: transmita con la radio (DMR, frecuencia del hotspot)', 'Firmware del módem'],
    };
    const out = { base: 'en' };
    for (const [l, v] of Object.entries(T)) if (v) out[l] = Object.fromEntries(K.map((k, i) => [k, v[i]]));
    out['fr-BE'] = out.fr;
    N8Kit.i18n.add(out);
})();

/* 2.1.3: modem search (serial scan) in German */
N8Kit.i18n.add({
    base: 'en',
    de: {
        'Where is the modem': 'Wo steckt das Modem',
        'The scan lists all serial ports and asks each free one for its MMDVM firmware. The port the radio service already uses is not touched; its modem info comes from the radio service.':
            'Die Suche listet alle seriellen Ports auf und fragt jeden freien nach seiner MMDVM-Firmware. Den Port, den der Funkdienst schon nutzt, fasst sie nicht an; dessen Modem-Daten kommen vom Funkdienst.',
        'Hat on the GPIO header (MMDVM_HS_Hat, Dual Hat, …). Needs the UART switched on and Bluetooth off – the installer does that.':
            'Hat auf der GPIO-Leiste (MMDVM_HS_Hat, Dual Hat, …). Braucht den eingeschalteten UART und abgeschaltetes Bluetooth – das erledigt die Installation.',
        'Alias of the GPIO UART; points to ttyAMA0 (or ttyS0 while Bluetooth is on).': 'Zweitname des GPIO-UART; zeigt auf ttyAMA0 (oder auf ttyS0, solange Bluetooth an ist).',
        'Mini UART of the Pi. A hat only lands here while Bluetooth is on – unreliable, re-run the installer.': 'Mini-UART des Pi. Ein Hat landet nur hier, solange Bluetooth an ist – unzuverlässig, Installation noch einmal ausführen.',
        'USB with native USB serial: ZUMspot, MMDVM_HS via USB, STM32 repeater boards.': 'USB mit eigener USB-Seriell-Schnittstelle: ZUMspot, MMDVM_HS über USB, STM32-Repeater-Boards.',
        'Board behind a USB-serial adapter (CH340, CP210x, FTDI).': 'Board hinter einem USB-Seriell-Adapter (CH340, CP210x, FTDI).',
        'Releasing the modem, scanning, taking it back … (up to 15 seconds)': 'Modem wird freigegeben, gesucht und wieder übernommen … (bis zu 15 Sekunden)',
        'Scanning … (up to 15 seconds)': 'Suche läuft … (bis zu 15 Sekunden)',
        'Scan again': 'Noch einmal suchen', 'MMDVM modem': 'MMDVM-Modem', 'no answer': 'keine Antwort', 'no permission': 'keine Berechtigung', 'error': 'Fehler',
        'GPIO mini UART': 'GPIO-Mini-UART', 'serial': 'seriell', 'Port': 'Port', 'Type': 'Typ', 'Status': 'Status', 'Firmware': 'Firmware', 'Use': 'Wählen', 'set': 'eingestellt',
        'Permissions are not complete': 'Berechtigungen sind unvollständig', '– the scan may not be able to open every port:': '– die Suche kann eventuell nicht jeden Port öffnen:',
        'Repair once on the console:': 'Einmal auf der Konsole reparieren:',
        'The radio service has a port open, so it is not asked directly.': 'Der Funkdienst hat einen Port offen, deshalb wird er nicht direkt gefragt.',
        'The radio service itself has no modem connection.': 'Der Funkdienst selbst hat keine Verbindung zum Modem.',
        'For a full scan the radio service can release the modem for a few seconds.': 'Für eine vollständige Suche kann der Funkdienst das Modem ein paar Sekunden freigeben.',
        'Release the modem & scan': 'Modem freigeben & suchen',
        'The radio service released the modem for the scan and has it again.': 'Der Funkdienst hat das Modem für die Suche freigegeben und wieder übernommen.',
        'Modem found on': 'Modem gefunden an',
        'No modem answered. Is the board plugged in? On a GPIO hat: reboot once after the installation.': 'Kein Modem hat geantwortet. Steckt das Board? Bei einem GPIO-Hat: nach der Installation einmal neu starten.',
    },
    rules: [
        [/^in use by (.+)$/, 'belegt von $1'], [/^(.+) · CC(\d+)( · .+)?$/, (m, a, b, c) => a + ' · FC' + b + (c || '')], [/^(\S+) set – press Save in “Modem”$/, '$1 eingestellt – unter „Modem“ auf Speichern drücken'],
    ],
});

/* 2.2.0: firmware update over GPIO – live pins and permissions */
N8Kit.i18n.add({
    base: 'en',
    de: {
        'Reading the GPIO pins': 'GPIO-Pins werden gelesen', 'GPIO pins live': 'GPIO-Pins live', 'updated every second': 'jede Sekunde aktualisiert',
        'Pi → modem (UART)': 'Pi → Modem (UART)', 'modem → Pi (UART)': 'Modem → Pi (UART)',
        'low = firmware, high = bootloader': 'low = Firmware, high = Bootloader', 'low = reset, high = running': 'low = Reset, high = läuft',
        'Output': 'Ausgang', 'Input': 'Eingang', 'Off': 'Aus',
        'The UART is not on this pin – enable_uart=1 missing': 'Der UART liegt nicht auf diesem Pin – fehlt enable_uart=1',
        'BOOT0 is high: the modem starts its bootloader instead of the firmware': 'BOOT0 ist high: das Modem startet seinen Bootloader statt der Firmware',
        'GPIO access ok': 'GPIO-Zugriff in Ordnung', 'No access to the GPIO pins': 'Kein Zugriff auf die GPIO-Pins',
        '– writing over GPIO would fail:': '– Schreiben über GPIO würde scheitern:',
        'Repair: Admin → System → Permissions & sudo → Fix, or on the console': 'Reparieren: Admin → System → Berechtigungen & sudo → Korrigieren, oder auf der Konsole',
        'no GPIO device': 'kein GPIO-Gerät', 'no GPIO access': 'kein GPIO-Zugriff', 'no answer': 'keine Antwort',
        'not exported (readable while the firmware is written)': 'nicht freigegeben (lesbar, während die Firmware geschrieben wird)',
        'no GPIO tool (pinctrl or raspi-gpio) and no /sys/class/gpio': 'kein GPIO-Werkzeug (pinctrl oder raspi-gpio) und kein /sys/class/gpio',
        'the web interface is not in the group gpio (restart it after fix-perms)': 'die Weboberfläche ist nicht in der Gruppe gpio (nach fix-perms neu starten)',
        'no GPIO device (/dev/gpiomem, /dev/gpiochip*) – not a Raspberry Pi': 'kein GPIO-Gerät (/dev/gpiomem, /dev/gpiochip*) – kein Raspberry Pi',
        'Web interface can switch the GPIO pins (BOOT0/RESET for the firmware update)': 'Weboberfläche darf die GPIO-Pins schalten (BOOT0/RESET für das Firmware-Update)',
    },
    rules: [
        [/^\((\S+), group gpio\)$/, '($1, Gruppe gpio)'],
        [/^no GPIO device can be opened: (.+)$/, 'kein GPIO-Gerät lässt sich öffnen: $1'],
        [/^No access to the GPIO pins: (.+)\. Repair: (.+)$/, 'Kein Zugriff auf die GPIO-Pins: $1. Reparieren: $2'],
        [/^GPIO (\d+) \(BOOT0\) stays low – wrong pin, or something else drives it$/, 'GPIO $1 (BOOT0) bleibt low – falscher Pin, oder etwas anderes treibt ihn'],
    ],
});

/* 2.3.0: status line and BOOT0/reset by hand */
N8Kit.i18n.add({
    base: 'en',
    de: {
        'ready': 'bereit', 'writing': 'schreibt', 'checking': 'prüft', 'done': 'fertig', 'check': 'prüfen', 'failed': 'fehlgeschlagen',
        'not used (serial adapter)': 'nicht genutzt (Seriell-Adapter)', 'not used (BOOT0 jumper)': 'nicht genutzt (BOOT0-Jumper)',
        'access ok': 'Zugriff ok', 'no access': 'kein Zugriff', 'BOOT0 high': 'BOOT0 high', 'BOOT0 low': 'BOOT0 low',
        'BOOT0 is high – after a reset the modem starts its bootloader, not the firmware. Set BOOT0 low and press Reset to get the modem back':
            'BOOT0 ist high – nach einem Reset startet das Modem seinen Bootloader statt der Firmware. BOOT0 auf low stellen und Reset drücken, dann ist das Modem wieder da',
        'Set BOOT0 high? After the next reset the modem starts its bootloader and the hotspot is off the air until BOOT0 is low again and the modem is reset.':
            'BOOT0 auf high setzen? Nach dem nächsten Reset startet das Modem seinen Bootloader, und der Hotspot ist nicht in der Luft, bis BOOT0 wieder low ist und das Modem neu gestartet wurde.',
        'BOOT0 is high': 'BOOT0 ist high', 'BOOT0 is low': 'BOOT0 ist low', 'Reset sent to the modem': 'Reset an das Modem gesendet',
        'The firmware is being written – the pins belong to the update now.': 'Die Firmware wird geschrieben – die Pins gehören gerade dem Update.',
    },
});

/* 2.4.0: automatic calibration with search range and steps */
N8Kit.i18n.add({
    base: 'en',
    de: {
        'Search range': 'Suchbereich', 'Steps': 'Schritte', 'about': 'etwa', 'measurements': 'Messungen',
        'Keep the radio keyed until the search is done': 'Funkgerät gedrückt halten, bis die Suche fertig ist',
        'search range or step not supported': 'Suchbereich oder Schrittweite nicht möglich',
        'The step is larger than the search range.': 'Die Schrittweite ist größer als der Suchbereich.',
        'Search range ±500 Hz … ±10 kHz, steps 1, 5, 10, 50, 100, 500 or 1000 Hz.': 'Suchbereich ±500 Hz … ±10 kHz, Schritte 1, 5, 10, 50, 100, 500 oder 1000 Hz.',
    },
    rules: [[/^about (\d+) measurements · ≈ (\d+) min · (.+)$/, 'etwa $1 Messungen · ≈ $2 Min. · $3'],
        [/^(Failed: )?after a reset with GPIO (\d+) high the modem started its normal firmware: BOOT0 is probably not connected to GPIO \d+ on this board \(reset on GPIO (\d+) works\)\. Use "By hand \(BOOT0 jumper\)" or check the pins$/,
            (m, f, b, r) => (f ? 'Fehlgeschlagen: ' : '') + `Nach einem Reset mit GPIO ${b} auf high startete das Modem seine normale Firmware: BOOT0 ist bei diesem Board vermutlich nicht mit GPIO ${b} verbunden (Reset an GPIO ${r} funktioniert). Weg „Von Hand (BOOT0-Jumper)“ nutzen oder Pins prüfen`],
        [/^(Failed: )?the modem firmware still answers while GPIO (\d+) \(RST\) is held low – RESET is probably not connected to GPIO \d+ on this board \(and BOOT0 not to GPIO (\d+)\)\. Use "By hand \(BOOT0 jumper\)" or check the pins$/,
            (m, f, r, b) => (f ? 'Fehlgeschlagen: ' : '') + `Die Modem-Firmware antwortet sogar, während GPIO ${r} (RST) low gehalten wird: Reset ist bei diesem Board vermutlich nicht mit GPIO ${r} verbunden (und BOOT0 nicht mit GPIO ${b}). Weg „Von Hand (BOOT0-Jumper)“ nutzen oder Pins prüfen`],
        [/^(Failed: )?the STM32 bootloader does not answer, and neither does the modem firmware – (.+)$/,
            (m, f) => (f ? 'Fehlgeschlagen: ' : '') + 'Weder der STM32-Bootloader noch die Modem-Firmware antworten – UART prüfen (enable_uart=1, Bluetooth aus, keine Login-Konsole), Port und BOOT0/RST-Pins, oder Weg „Von Hand (BOOT0-Jumper)“ nutzen'],
        [/^The bootloader does not answer – checking the wiring$/, 'Der Bootloader antwortet nicht – Verdrahtung wird geprüft'],
    ],
});

/* 2.5.0: N8-DMR-Modem in the modem scan, reset from there */
N8Kit.i18n.add({
    base: 'en',
    de: {
        'running for': 'läuft seit', 'last reset': 'letzter Reset', 'Resetting the modem and asking it again': 'Modem wird zurückgesetzt und neu gefragt',
        'Reset on': 'Reset an', 'the modem answers again': 'das Modem antwortet wieder',
        'Reset sent – the modem does not answer yet. Wait a few seconds and scan again.': 'Reset gesendet – das Modem antwortet noch nicht. Ein paar Sekunden warten und noch einmal suchen.',
        'This modem is not on the GPIO header – a USB board is reset by unplugging it once.': 'Dieses Modem steckt nicht auf der GPIO-Leiste – ein USB-Board setzt du zurück, indem du es einmal aus- und wieder einsteckst.',
    },
    rules: [[/^RESET on GPIO (\d+)$/, 'RESET an GPIO $1']],
});

// 2.6.0: fast ±5 kHz search with RSSI
N8Kit.i18n.add({
    base: 'en',
    de: {
        'without sync': 'ohne Sync', 'no sync': 'kein Sync',
        'no offset decodable – key the radio, check frequency and color code': 'bei keinem Offset dekodierbar – Funkgerät tasten, Frequenz und Color Code prüfen',
    },
});

// 2.7.1: safer calibration
N8Kit.i18n.add({
    base: 'en',
    de: {
        'Back to the previous offset': 'Zurück auf vorherigen Offset', 'Back to the previous offset?': 'Zurück auf den vorherigen Offset?',
        'A running calibration ends without saving.': 'Eine laufende Kalibrierung endet ohne Speichern.',
        'Restore': 'Wiederherstellen', 'Restored': 'Wiederhergestellt', 'Save anyway': 'Trotzdem speichern',
        'Really save this offset?': 'Diesen Offset wirklich speichern?',
        'The automatic search failed:': 'Die automatische Suche ist fehlgeschlagen:',
        'The modem decodes over a wide range (AFC firmware), so the search cannot find the RX offset.': 'Das Modem dekodiert über einen breiten Bereich (Firmware mit AFC), die Suche kann den RX-Offset so nicht finden.',
        'more than 1 kHz change': 'mehr als 1 kHz Änderung',
        'A wrong offset stops DMR reception and transmission. If in doubt, discard.': 'Ein falscher Offset legt DMR-Empfang und -Senden lahm. Im Zweifel verwerfen.',
        'Decodable': 'Dekodierbar',
        'decodes over a wide range – the modem evens out frequency errors (AFC); the RX offset cannot be found this way, keep the previous one and calibrate TX with the test tone':
            'das Modem gleicht Frequenzfehler selbst aus (AFC). Der RX-Offset lässt sich so nicht finden: bisherigen behalten und TX mit dem Testton kalibrieren',
        'No previous offset saved yet.': 'Noch kein vorheriger Offset gespeichert.',
    },
});

// 3.0.0: live dashboard after the N8 Client
N8Kit.i18n.add({
    base: 'en',
    de: {
        'Radio': 'Funkgerät', 'Stations': 'Stationen', 'Events': 'Ereignisse', 'Clear the list': 'Liste leeren', 'on air': 'spricht',
        'No events yet.': 'Noch keine Ereignisse.', 'Nothing heard yet.': 'Noch nichts gehört.', 'Position': 'Position', 'loss': 'Verlust',
        'LAST': 'ZULETZT', 'Today': 'Heute', 'now': 'jetzt', 'last RF call': 'letzter Funk-Durchgang', '2 min': '2 min',
        'Design of the radio': 'Design des Funkgeräts', 'Layout': 'Anordnung', 'Display': 'Anzeige', 'Choose the display': 'Anzeige wählen',
        'Saved in this browser. The admin sets the default under Admin → Appearance.': 'Gilt für diesen Browser. Die Vorgabe für alle stellt der Admin unter Admin → Darstellung ein.',
        'N8 Night': 'N8 Nacht', 'Glass look of the N8 portals, cyan display': 'Glas-Optik der N8-Portale, cyanfarbenes Display',
        'Amber LCD': 'Bernstein-LCD', 'Classic radio with an orange lit display and segment digits': 'Klassisches Funkgerät mit orange beleuchtetem Display und Segment-Ziffern',
        'Green LCD': 'Grün-LCD', 'Handheld with a green backlit display – like in the 90s': 'Handfunkgerät mit grün hinterleuchtetem Display – wie aus den 90ern',
        'OLED black': 'OLED Schwarz', 'Modern digital radio: deep black display, razor-sharp text': 'Modernes Digitalfunkgerät: tiefschwarzes Display, gestochen scharfe Schrift',
        'Field olive': 'Feldfunk Oliv', 'Rugged field radio: olive housing, phosphor display with scan lines': 'Robustes Feldfunkgerät: olivgrünes Gehäuse, Phosphor-Display mit Rasterzeilen',
        'Arctic white': 'Arktis Weiß', 'Light housing and blue-grey display': 'Helles Gehäuse und blau-graues Display',
        'Tube & wood': 'Röhre & Holz', 'Nostalgia: walnut housing and orange glowing display': 'Nostalgie: Nussbaum-Gehäuse und orange glühende Anzeige',
        'BER live': 'BER live', 'Bit error rate of the running RF call, second by second': 'Bitfehlerrate des laufenden Funk-Durchgangs, Sekunde für Sekunde',
        'S-meter': 'S-Meter', 'Pointer instrument: signal strength (RSSI) and BER of the running RF call': 'Zeigerinstrument: Signalstärke (RSSI) und BER des laufenden Funk-Durchgangs',
        'Waterfall': 'Wasserfall', 'Activity of both time slots over the last two minutes – RX (RF) magenta, TX (network) red': 'Belegung beider Zeitschlitze der letzten zwei Minuten – RX (Funk) magenta, TX (Netz) rot',
        'RSSI scope': 'RSSI-Oszilloskop', 'Signal strength of the running RF call as an oscilloscope trace': 'Signalstärke des laufenden Funk-Durchgangs als Oszilloskop-Spur',
        'Standard': 'Standard', 'Stations · radio · events – like the N8 Client': 'Stationen · Funkgerät · Ereignisse – wie im N8 Client',
        'Cockpit': 'Cockpit', 'Only the radio, wide, with instruments and last heard': 'Nur das Funkgerät, breit, mit Instrumenten und „Zuletzt gehört“',
        'Control room': 'Leitstelle', 'Wide station and event lists, radio without instruments': 'Breite Stations- und Ereignislisten, Funkgerät ohne Instrumente',
        'Network call – RSSI is measured on RF only': 'Netz-Durchgang – RSSI wird nur über Funk gemessen',
        'Connected to the DMR server': 'Mit dem DMR-Server verbunden', 'Connection to the DMR server failed': 'Verbindung zum DMR-Server fehlgeschlagen',
        'Connection to the DMR server lost – reconnecting': 'Verbindung zum DMR-Server verloren – verbinde neu', 'Modem found again': 'Modem wieder gefunden',
        'Modem not found': 'Modem nicht gefunden', 'Modem in lockout': 'Modem gesperrt (Lockout)', 'Modem error': 'Modem-Fehler',
        'Live data connected again': 'Live-Daten wieder verbunden', 'Live data offline – reconnecting': 'Live-Daten getrennt – verbinde neu',
        'A new version is available': 'Eine neue Version ist verfügbar', 'RF calls today: clean / audible / bad': 'Funk-Durchgänge heute: sauber / hörbar / gestört',
        'Live dashboard': 'Live-Dashboard', 'Dashboard defaults saved': 'Vorgaben des Dashboards gespeichert',
        'Default for everybody who opens the live view: design of the radio, display and layout. Every visitor can pick their own with 🎨 and 🧩 under the radio – that stays in their browser.':
            'Vorgabe für alle, die die Live-Ansicht öffnen: Design des Funkgeräts, Anzeige und Anordnung. Jeder Besucher kann mit 🎨 und 🧩 am Funkgerät selbst wählen – das bleibt in seinem Browser.',
    },
});

// 3.0.0: 🔒 HTTPS
N8Kit.i18n.add({
    base: 'en',
    de: {
        'HTTPS': 'HTTPS', 'Own certificate': 'Eigenes Zertifikat', 'This page': 'Diese Seite', 'Certificate': 'Zertifikat', 'Valid until': 'Gültig bis', 'Names': 'Namen',
        'self-signed by the hotspot': 'vom Hotspot selbst ausgestellt', 'own certificate': 'eigenes Zertifikat', 'encrypted': 'verschlüsselt', 'unencrypted (http)': 'unverschlüsselt (http)',
        'Open with HTTPS': 'Mit HTTPS öffnen', 'HTTPS off': 'HTTPS aus', 'HTTPS only': 'Nur HTTPS', 'New certificate': 'Neues Zertifikat', 'New certificate?': 'Neues Zertifikat?',
        'Restart web interface': 'Weboberfläche neu starten', 'Install certificate': 'Zertifikat einspielen', 'Certificate (PEM)': 'Zertifikat (PEM)', 'Private key (PEM)': 'Privater Schlüssel (PEM)',
        'the port could not be opened or the certificate is missing': 'der Port ließ sich nicht öffnen oder das Zertifikat fehlt', 'N8HS_TLS_PORT is 0': 'N8HS_TLS_PORT ist 0',
        'HTTPS only is on': 'Nur HTTPS ist an', 'HTTPS only is off': 'Nur HTTPS ist aus', 'The web interface restarts – the page reloads in a few seconds': 'Die Weboberfläche startet neu – die Seite lädt in ein paar Sekunden neu',
        'The browser will ask again whether to trust it. The web interface restarts afterwards.': 'Der Browser fragt dann noch einmal, ob er ihm vertrauen soll. Die Weboberfläche startet danach neu.',
        'The web interface is also reachable encrypted. Logins, passwords and settings then travel encrypted through your network, live data runs over a secure WebSocket (wss). The hotspot makes its own certificate – the browser asks once whether to trust it. Compare the fingerprint below with the one your browser shows.':
            'Die Weboberfläche ist auch verschlüsselt erreichbar. Anmeldung, Passwörter und Einstellungen gehen dann verschlüsselt durch dein Netz, die Live-Daten laufen über einen sicheren WebSocket (wss). Der Hotspot stellt sein Zertifikat selbst aus – der Browser fragt einmal, ob er ihm vertrauen soll. Vergleiche den Fingerabdruck unten mit dem, den dein Browser anzeigt.',
        'Plain http:// is redirected to https:// (not for this machine itself and not for the portal feed, which is end-to-end encrypted anyway).':
            'Unverschlüsseltes http:// wird auf https:// umgeleitet (nicht für diesen Rechner selbst und nicht für den Portal-Feed, der ohnehin Ende-zu-Ende verschlüsselt ist).',
        'Do you have a domain and a certificate for it (e.g. Let’s Encrypt)? Paste certificate (with chain) and private key as PEM. The key is stored readable only for the hotspot service.':
            'Du hast eine Domain und ein Zertifikat dafür (z. B. Let’s Encrypt)? Zertifikat (mit Kette) und privaten Schlüssel als PEM einfügen. Der Schlüssel ist nur für den Hotspot-Dienst lesbar.',
        'Encryption between the N8 systems': 'Verschlüsselung zwischen den N8-Systemen', 'Browser ↔ hotspot': 'Browser ↔ Hotspot', 'Hotspot ↔ N8 portal': 'Hotspot ↔ N8-Portal',
        'News ticker, Impressum': 'News-Ticker, Impressum', 'Updates, ID lists, FreeRadioID': 'Updates, ID-Listen, FreeRadioID', 'DMR server (HomeBrew)': 'DMR-Server (HomeBrew)',
        'HTTPS / WSS (TLS 1.2+) with this certificate': 'HTTPS / WSS (TLS 1.2+) mit diesem Zertifikat',
        'Portal feed: end-to-end encrypted with the sync key (scrypt, SHAKE-256, HMAC-SHA-256) and HTTPS; push only to https:// addresses': 'Portal-Feed: Ende-zu-Ende verschlüsselt mit dem Sync-Schlüssel (scrypt, SHAKE-256, HMAC-SHA-256) und HTTPS; Push nur an https://-Adressen',
        'only https:// (certificate checked)': 'nur https:// (Zertifikat geprüft)',
        'UDP with password challenge (SHA-256) – the DMR protocol itself has no encryption': 'UDP mit Passwort-Challenge (SHA-256) – das DMR-Protokoll selbst kennt keine Verschlüsselung',
        'TCP as the APRS network demands – positions are public anyway': 'TCP, wie es das APRS-Netz vorgibt – Positionen sind ohnehin öffentlich',
        'Switch on “HTTPS only” from an HTTPS page – open the hotspot with https:// first, so you do not lock yourself out.': '„Nur HTTPS“ bitte von einer HTTPS-Seite aus einschalten – erst den Hotspot mit https:// öffnen, damit du dich nicht aussperrst.',
    },
});
