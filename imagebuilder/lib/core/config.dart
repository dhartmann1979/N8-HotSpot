// N8 Image-Builder – Einstellungen und die Dateien, die daraus auf die
// FAT-Partition des DietPi-Images geschrieben werden. Gleiche Schlüssel wie
// scripts/build-image.sh, damit beide Wege dasselbe Ergebnis liefern.
import 'dart:convert';

import 'boards.dart';

class BuildConfig {
  String board = 'RPi234';
  String modem = 'hs_hat';
  String distro = 'Trixie';
  String hostname = 'n8-hotspot';
  String wifiSsid = '';
  String wifiPass = '';
  String wifiCountry = 'DE';
  String password = '';
  String timezone = 'Europe/Berlin';
  String locale = 'de_DE.UTF-8';
  String keyboard = 'de';

  /// Hotspot-Daten schon ins Image schreiben? Standard (ab 3.5.1): nein – alles im Browser einrichten.
  bool hotspot = false;
  String callsign = '';
  String dmrId = '';
  String suffix = '01';
  String freq = '438.8000';
  String netPassword = '';

  /// 📶 Betriebsart (ab 3.6.0): 'afu' (Amateurfunk, alles was die Hardware kann) oder 'pmr446'
  /// (nur DMR446-Kanäle 1–16, Simplex, höchstens 500 mW) – gleiche Regeln wie n8hotspot/bandplan.py.
  String band = 'afu';
  int pmrChannel = 1;

  /// 📟 CPS-Profil (.n8cps aus der Weboberfläche: Admin → CPS & Funkbetrieb) – landet im Image und wird beim
  /// ersten Start übernommen; die Eingaben oben gehen danach vor.
  String cpsPath = '';
  Map<String, dynamic>? cps;

  /// Eigene Image-Datei (.img oder .img.xz) statt Download.
  String localImage = '';
  String outDir = '';

  Board get boardInfo => boardById(board);
  Modem get modemInfo => modemById(modem);

  Map<String, dynamic> toJson({bool secrets = false}) => {
        'board': board,
        'modem': modem,
        'distro': distro,
        'hostname': hostname,
        'wifiSsid': wifiSsid,
        if (secrets) 'wifiPass': wifiPass,
        'wifiCountry': wifiCountry,
        'timezone': timezone,
        'locale': locale,
        'keyboard': keyboard,
        'hotspot': hotspot,
        'callsign': callsign,
        'dmrId': dmrId,
        'suffix': suffix,
        'freq': freq,
        'band': band,
        'pmrChannel': pmrChannel,
        'cpsPath': cpsPath,
        'outDir': outDir,
      };

  void fromJson(Map<String, dynamic> j) {
    String s(String k, String d) => (j[k] is String) ? j[k] as String : d;
    board = s('board', board);
    modem = s('modem', modem);
    distro = s('distro', distro);
    hostname = s('hostname', hostname);
    wifiSsid = s('wifiSsid', wifiSsid);
    wifiPass = s('wifiPass', wifiPass);
    wifiCountry = s('wifiCountry', wifiCountry);
    timezone = s('timezone', timezone);
    locale = s('locale', locale);
    keyboard = s('keyboard', keyboard);
    hotspot = j['hotspot'] is bool ? j['hotspot'] as bool : hotspot;
    callsign = s('callsign', callsign);
    dmrId = s('dmrId', dmrId);
    suffix = s('suffix', suffix);
    freq = s('freq', freq);
    band = bands.containsKey(j['band']) ? j['band'] as String : band;
    pmrChannel = (j['pmrChannel'] is int && (j['pmrChannel'] as int) >= 1 && (j['pmrChannel'] as int) <= 16)
        ? j['pmrChannel'] as int
        : pmrChannel;
    cpsPath = s('cpsPath', cpsPath);
    outDir = s('outDir', outDir);
  }

  /// Fehler in den Eingaben (leer = alles in Ordnung).
  List<String> validate() {
    final e = <String>[];
    if (!RegExp(r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$').hasMatch(hostname)) {
      e.add('Rechnername: nur Buchstaben, Ziffern und Bindestrich, höchstens 63 Zeichen.');
    }
    if (wifiSsid.isNotEmpty && wifiPass.isNotEmpty && (wifiPass.length < 8 || wifiPass.length > 63)) {
      e.add('WLAN-Passwort: 8 bis 63 Zeichen (WPA2).');
    }
    if (!RegExp(r'^[A-Z]{2}$').hasMatch(wifiCountry)) e.add('WLAN-Land: zwei Buchstaben, z. B. DE.');
    if (password.isNotEmpty && password.length < 6) e.add('SSH-Passwort: mindestens 6 Zeichen.');
    if (password.contains('\n') || password.contains("'")) e.add('SSH-Passwort: keine Zeilenumbrüche oder Apostrophe.');
    final pmr = (hotspot && band == 'pmr446') || cpsBand == 'pmr446';
    if (pmr && !adf7021Presets.contains(modemInfo.preset)) {
      e.add('PMR446 nur mit einem Hotspot-Board (MMDVM_HS/ZUMspot): ein Repeater-Board sendet über ein externes '
          'Funkgerät, dessen Leistung der Hotspot nicht begrenzen kann.');
    }
    if (pmr && modemInfo.duplex) e.add('PMR446 ist nur Simplex – bitte ein Simplex-Modem wählen.');
    if (hotspot) {
      if (!RegExp(r'^[A-Z0-9]{3,8}$').hasMatch(callsign.toUpperCase())) e.add('Rufzeichen: 3 bis 8 Buchstaben/Ziffern.');
      if (!RegExp(r'^\d{7}$').hasMatch(dmrId)) e.add('DMR-ID: genau 7 Ziffern.');
      if (!RegExp(r'^\d{2}$').hasMatch(suffix)) e.add('Hotspot-Suffix: zwei Ziffern, z. B. 01.');
      final f = double.tryParse(freq.replaceAll(',', '.'));
      if (band == 'afu') {
        if (f == null || f < 100 || f > 1000) {
          e.add('Frequenz in MHz, z. B. 438.8000.');
        } else if (f >= 446.0 && f <= 446.2) {
          e.add('Frequenz 446,0–446,2 MHz ist PMR446 – dafür die Betriebsart PMR446 (mit ihren Grenzen) wählen.');
        } else if (adf7021Presets.contains(modemInfo.preset)) {
          final r = hardwareReason((f * 1000000).round());
          if (r.isNotEmpty) e.add(r);
        }
      }
    }
    return e;
  }

  /// Betriebsart im geladenen CPS-Profil ('' = keins geladen).
  String get cpsBand => cps == null ? '' : ((cps!['settings'] as Map?)?['band.mode'] as String? ?? cps!['band_mode'] as String? ?? 'afu');

  int get pmrHz => pmrChannelHz(pmrChannel);

  String get sshPassword => password.isEmpty ? 'dietpi' : password;
}

// ── 📶 Betriebsart: dieselben Regeln wie n8hotspot/bandplan.py ────────────────
const bands = {'afu': 'Amateurfunk (AFU)', 'pmr446': 'PMR446 (Jedermannfunk, DMR446)'};
const adf7021Presets = {'hs_hat', 'hs_dual', 'hs_usb'};
int pmrChannelHz(int ch) => 446006250 + (ch - 1) * 12500;

/// Was die Firmware N8-DMR-Modem verweigert ('' = in Ordnung) – firmware/N8-DMR-Modem/IO.h.
String hardwareReason(int hz) {
  final m = (hz / 1e6).toStringAsFixed(4);
  if ((hz >= 145800000 && hz <= 146000000) || (hz >= 435000000 && hz <= 438000000)) {
    return '$m MHz liegt in einem Satelliten-Bereich – die Modem-Firmware verweigert sie.';
  }
  const ok = [[144000000, 148000000], [219000000, 225000000], [420000000, 475000000], [842000000, 950000000]];
  if (!ok.any((b) => hz >= b[0] && hz < b[1])) {
    return '$m MHz liegt außerhalb der Bänder, die das Modem kann (144–148, 219–225, 420–475, 842–950 MHz).';
  }
  return '';
}

/// .n8cps-Datei prüfen; wirft FormatException mit deutschem Text.
Map<String, dynamic> readCps(String text) {
  final Object? j;
  try {
    j = jsonDecode(text);
  } on FormatException {
    throw const FormatException('Das ist kein CPS-Profil (kein JSON).');
  }
  if (j is! Map<String, dynamic> || j['format'] != 'n8-cps') {
    throw const FormatException('Das ist kein CPS-Profil von N8-HotSpot (.n8cps).');
  }
  if ((j['version'] is int ? j['version'] as int : 0) > 1) {
    throw const FormatException('Das Profil stammt von einem neueren N8-HotSpot – bitte die App aktualisieren.');
  }
  if (j['settings'] is! Map) throw const FormatException('Das Profil enthält keine Einstellungen.');
  return j;
}

/// KEY=VALUE in dietpi.txt setzen oder anhängen.
String setKv(String text, String key, String value) {
  final re = RegExp('^${RegExp.escape(key)}=.*\$', multiLine: true);
  final line = '$key=$value';
  if (re.hasMatch(text)) return text.replaceFirst(re, line);
  return '${text.endsWith('\n') || text.isEmpty ? text : '$text\n'}$line\n';
}

String patchDietpiTxt(String t, BuildConfig c) {
  final kv = <String, String>{
    'AUTO_SETUP_AUTOMATED': '1',
    'AUTO_SETUP_ACCEPT_LICENSE': '1',
    'AUTO_SETUP_NET_HOSTNAME': c.hostname,
    'AUTO_SETUP_GLOBAL_PASSWORD': c.sshPassword,
    'AUTO_SETUP_TIMEZONE': c.timezone,
    'AUTO_SETUP_LOCALE': c.locale,
    'AUTO_SETUP_KEYBOARD_LAYOUT': c.keyboard,
    'AUTO_SETUP_CUSTOM_SCRIPT_EXEC': '0',
    'AUTO_SETUP_HEADLESS': '1',
    'SURVEY_OPTED_IN': '0',
    'CONFIG_SERIAL_CONSOLE_ENABLE': '0',
    if (c.wifiSsid.isNotEmpty) 'AUTO_SETUP_NET_WIFI_ENABLED': '1',
    if (c.wifiSsid.isNotEmpty) 'AUTO_SETUP_NET_WIFI_COUNTRY_CODE': c.wifiCountry,
  };
  kv.forEach((k, v) => t = setKv(t, k, v));
  return t;
}

/// Bash-sicher in einfache Anführungszeichen setzen (dietpi-wifi.txt wird von bash gelesen).
String shQuote(String s) => "'${s.replaceAll("'", r"'\''")}'";

String patchWifiTxt(String t, BuildConfig c) {
  final lines = t.split('\n').where((l) => !l.startsWith('aWIFI_SSID[0]=') && !l.startsWith('aWIFI_KEY[0]='));
  var out = lines.join('\n');
  if (!out.endsWith('\n')) out += '\n';
  return '${out}aWIFI_SSID[0]=${shQuote(c.wifiSsid)}\naWIFI_KEY[0]=${shQuote(c.wifiPass)}\n';
}

/// Raspberry Pi: PL011-UART auf GPIO 14/15 für das Modem, Bluetooth aus.
String patchConfigTxt(String t, Board b) {
  if (t.contains('# N8-Hotspot')) return t;
  final extra = b.isRpi5
      ? '\n# N8-Hotspot: UART0 auf GPIO 14/15 für das MMDVM-Modem (/dev/ttyAMA0)\ndtparam=uart0=on\n'
      : '\n# N8-Hotspot: PL011-UART für das MMDVM-Modem (GPIO 14/15), Bluetooth aus\nenable_uart=1\ndtoverlay=disable-bt\n';
  return (t.endsWith('\n') ? t : '$t\n') + extra;
}

String patchCmdline(String t) =>
    t.replaceAll(RegExp(r'console=(serial0|ttyAMA0|ttyS0),[0-9]+ ?'), '');

/// n8hotspot-setup.json für `python -m n8hotspot apply-setup`.
Map<String, dynamic> setupJson(BuildConfig c) {
  final m = c.modemInfo, b = c.boardInfo;
  // Modem (Board und Port) immer – das weiß die App schon; Rufzeichen, DMR-ID, Frequenz und Passwort nur, wenn sie
  // im Image-Builder eingegeben wurden. Sonst fragt der Einrichtungs-Assistent im Browser danach.
  final s = <String, dynamic>{
    'modem.preset': m.preset,
    'modem.port': m.portFor(b),
    'modem.duplex': m.duplex,
    'dmr.slot1': m.duplex,
  };
  if (c.hotspot) {
    final pmr = c.band == 'pmr446';
    final f = pmr ? (c.pmrHz / 1e6).toStringAsFixed(5) : double.parse(c.freq.replaceAll(',', '.')).toStringAsFixed(4);
    s.addAll({
      'station.callsign': c.callsign.toUpperCase(),
      'station.dmr_id': c.dmrId,
      'station.suffix': c.suffix,
      'band.mode': c.band,
      'modem.rx_freq': f,
      'modem.tx_freq': f,
      'network.password': c.netPassword.isEmpty ? 'passw0rd' : c.netPassword,
      if (pmr) 'modem.duplex': false,
      if (pmr) 'dmr.slot1': false,
      if (pmr) 'station.power': 0,
    });
  }
  return {'settings': s, 'refresh_ids': c.hotspot, if (c.cps != null) 'cps': c.cps};
}

/// Automation_Custom_Script.sh: vorne die Hotspot-Einstellungen (base64, landen
/// als /boot/n8hotspot-setup.json und werden nach dem Einlesen gelöscht),
/// dahinter das Installationsskript aus image/Automation_Custom_Script.sh.
String customScript(String template, BuildConfig c) {
  final head = StringBuffer('#!/bin/bash\n# N8 Image-Builder: Board ${c.board}, Modem ${c.modem}\n');
  final b64 = base64.encode(utf8.encode(jsonEncode(setupJson(c))));
  head
    ..writeln('umask 077')
    ..writeln("echo '$b64' | base64 -d > /boot/n8hotspot-setup.json")
    ..writeln('umask 022');
  final body = template.startsWith('#!') ? template.substring(template.indexOf('\n') + 1) : template;
  return '$head$body';
}
