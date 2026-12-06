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

  /// Hotspot-Daten schon ins Image schreiben? Standard (ab 3.4.1): nein – alles im Browser einrichten.
  bool hotspot = false;
  String callsign = '';
  String dmrId = '';
  String suffix = '01';
  String freq = '438.8000';
  String netPassword = '';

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
    if (hotspot) {
      if (!RegExp(r'^[A-Z0-9]{3,8}$').hasMatch(callsign.toUpperCase())) e.add('Rufzeichen: 3 bis 8 Buchstaben/Ziffern.');
      if (!RegExp(r'^\d{7}$').hasMatch(dmrId)) e.add('DMR-ID: genau 7 Ziffern.');
      if (!RegExp(r'^\d{2}$').hasMatch(suffix)) e.add('Hotspot-Suffix: zwei Ziffern, z. B. 01.');
      final f = double.tryParse(freq.replaceAll(',', '.'));
      if (f == null || f < 100 || f > 1000) e.add('Frequenz in MHz, z. B. 438.8000.');
    }
    return e;
  }

  String get sshPassword => password.isEmpty ? 'dietpi' : password;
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
    final f = double.parse(c.freq.replaceAll(',', '.')).toStringAsFixed(4);
    s.addAll({
      'station.callsign': c.callsign.toUpperCase(),
      'station.dmr_id': c.dmrId,
      'station.suffix': c.suffix,
      'modem.rx_freq': f,
      'modem.tx_freq': f,
      'network.password': c.netPassword.isEmpty ? 'passw0rd' : c.netPassword,
    });
  }
  return {'settings': s, 'refresh_ids': c.hotspot};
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
