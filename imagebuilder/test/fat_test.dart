// Tests für den Kern: echte FAT-Dateisysteme von mkfs.fat (FAT12/16/32),
// in ein Image mit MBR oder GPT gesetzt, dann mit patchImage beschrieben und
// mit fsck.fat und mtools gegengeprüft. Ohne dosfstools/mtools werden diese
// Tests übersprungen.
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:n8_imagebuilder/core/boards.dart';
import 'package:n8_imagebuilder/core/builder.dart';
import 'package:n8_imagebuilder/core/config.dart';
import 'package:n8_imagebuilder/core/fat.dart';

final bool tools = ['mkfs.fat', 'fsck.fat', 'mcopy', 'mtype'].every((t) =>
    Process.runSync('sh', ['-c', 'command -v $t || test -x /usr/sbin/$t || test -x /sbin/$t']).exitCode == 0);

String tool(String t) => File('/usr/sbin/$t').existsSync() ? '/usr/sbin/$t' : (File('/sbin/$t').existsSync() ? '/sbin/$t' : t);

late Directory tmp;

const dietpiTxt = '''# DietPi-Automation settings
AUTO_SETUP_LOCALE=C.UTF-8
AUTO_SETUP_KEYBOARD_LAYOUT=gb
AUTO_SETUP_TIMEZONE=Europe/London
AUTO_SETUP_NET_HOSTNAME=DietPi
AUTO_SETUP_NET_WIFI_ENABLED=0
AUTO_SETUP_GLOBAL_PASSWORD=dietpi
AUTO_SETUP_AUTOMATED=0
SURVEY_OPTED_IN=-1
''';

/// FAT-Dateisystem bauen und Dateien hineinkopieren (wie DietPi es tut).
File makeFat(String name, int kib, String fat, String label, Map<String, String> files) {
  final img = File('${tmp.path}/$name.fat');
  if (img.existsSync()) img.deleteSync();
  var r = Process.runSync(tool('mkfs.fat'), ['-C', '-F', fat, '-n', label, img.path, '$kib']);
  expect(r.exitCode, 0, reason: r.stderr.toString());
  files.forEach((n, s) {
    final f = File('${tmp.path}/$n')..writeAsStringSync(s);
    r = Process.runSync('mcopy', ['-i', img.path, f.path, '::$n']);
    expect(r.exitCode, 0, reason: r.stderr.toString());
  });
  return img;
}

/// Image aus Partitionen (Start in Sektoren) mit MBR oder GPT.
File makeImage(String name, List<(int, File?, int)> parts, {bool gpt = false}) {
  final end = parts.map((p) => p.$1 + p.$3).reduce((a, b) => a > b ? a : b) + 64;
  final img = Uint8List(end * 512);
  void w32(int o, int v) => img.buffer.asByteData().setUint32(o, v, Endian.little);
  void w64(int o, int v) => img.buffer.asByteData().setUint64(o, v, Endian.little);
  img[510] = 0x55;
  img[511] = 0xAA;
  if (!gpt) {
    for (var i = 0; i < parts.length; i++) {
      final e = 446 + i * 16;
      img[e + 4] = parts[i].$2 != null ? 0x0c : 0x83;
      w32(e + 8, parts[i].$1);
      w32(e + 12, parts[i].$3);
    }
  } else {
    img[446 + 4] = 0xEE;
    w32(446 + 8, 1);
    w32(446 + 12, end - 1);
    img.setRange(512, 520, 'EFI PART'.codeUnits);
    w64(512 + 72, 2);
    w32(512 + 80, 128);
    w32(512 + 84, 128);
    for (var i = 0; i < parts.length; i++) {
      final o = 1024 + i * 128;
      img[o] = 0xA2; // irgendein Typ-GUID ≠ 0
      img[o + 1] = 0xA0;
      w64(o + 32, parts[i].$1);
      w64(o + 40, parts[i].$1 + parts[i].$3 - 1);
    }
  }
  for (final p in parts) {
    if (p.$2 != null) img.setRange(p.$1 * 512, p.$1 * 512 + p.$2!.lengthSync(), p.$2!.readAsBytesSync());
  }
  return File('${tmp.path}/$name.img')..writeAsBytesSync(img);
}

/// Partition wieder herauslösen und mit fsck.fat / mtype prüfen.
String extract(File img, int startSec, int sectors) {
  final raf = img.openSync();
  raf.setPositionSync(startSec * 512);
  final data = raf.readSync(sectors * 512);
  raf.closeSync();
  final p = '${img.path}.part';
  File(p).writeAsBytesSync(data);
  final r = Process.runSync(tool('fsck.fat'), ['-n', '-v', p]);
  expect(r.exitCode, 0, reason: 'fsck.fat: ${r.stdout}\n${r.stderr}');
  expect(r.stdout.toString(), isNot(contains('Free cluster summary wrong')));
  return p;
}

String mtype(String part, String name) =>
    Process.runSync('mtype', ['-i', part, '::$name']).stdout.toString();

BuildConfig cfg() => BuildConfig()
  ..board = 'RPi234'
  ..modem = 'hs_hat'
  ..hostname = 'n8-test'
  ..wifiSsid = "Mein WLAN's"
  ..wifiPass = r'ge$heim "123"'
  ..password = 'sicher123'
  ..callsign = 'dl1abc'
  ..dmrId = '2621234'
  ..freq = '438,8'
  ..hotspot = true;

const template = '#!/bin/bash\necho install\n';

void main() {
  setUpAll(() => tmp = Directory.systemTemp.createTempSync('n8ib'));
  tearDownAll(() => tmp.deleteSync(recursive: true));

  test('dietpi.txt-Schlüssel', () {
    final t = patchDietpiTxt(dietpiTxt, cfg());
    expect(t, contains('AUTO_SETUP_NET_HOSTNAME=n8-test\n'));
    expect(t, contains('AUTO_SETUP_AUTOMATED=1\n'));
    expect(t, contains('AUTO_SETUP_CUSTOM_SCRIPT_EXEC=0\n'));
    expect(t, contains('AUTO_SETUP_NET_WIFI_COUNTRY_CODE=DE\n'));
    expect(RegExp('^AUTO_SETUP_NET_HOSTNAME=', multiLine: true).allMatches(t).length, 1);
  });

  test('WLAN-Datei mit Sonderzeichen sicher für bash', () {
    final t = patchWifiTxt("aWIFI_SSID[0]=''\naWIFI_KEY[0]=''\naWIFI_SSID[1]=''\n", cfg());
    final r = Process.runSync('bash', ['-c', '${t.replaceAll('aWIFI_SSID[1]', 'X')}\nprintf "%s|%s" "\${aWIFI_SSID[0]}" "\${aWIFI_KEY[0]}"']);
    expect(r.stdout, "Mein WLAN's|ge\$heim \"123\"");
  });

  test('Setup-JSON wie build-image.sh', () {
    final c = cfg()..modem = 'zumspot_usb';
    final s = setupJson(c)['settings'] as Map;
    expect(s['station.callsign'], 'DL1ABC');
    expect(s['modem.preset'], 'hs_usb');
    expect(s['modem.port'], '/dev/ttyACM0');
    expect(s['modem.rx_freq'], '438.8000');
    expect(s['network.password'], 'passw0rd');
    final d = setupJson(cfg()..modem = 'hs_dual')['settings'] as Map;
    expect(d['modem.preset'], 'hs_dual');
    expect(d['modem.duplex'], true);
    expect(d['dmr.slot1'], true);
  });

  test('Automation-Skript enthält die Einstellungen als base64', () {
    final s = customScript(template, cfg());
    expect(s.startsWith('#!/bin/bash\n'), true);
    final b64 = RegExp(r"echo '([A-Za-z0-9+/=]+)' \| base64 -d").firstMatch(s)!.group(1)!;
    final j = jsonDecode(utf8.decode(base64.decode(b64)));
    expect(j['settings']['station.dmr_id'], '2621234');
    expect(s, contains('echo install'));
    // ohne Hotspot-Daten: nur das Modem, Rufzeichen & Co. fragt der Assistent im Browser
    final s2 = customScript(template, cfg()..hotspot = false);
    final j2 = jsonDecode(utf8.decode(base64.decode(RegExp(r"echo '([A-Za-z0-9+/=]+)' \| base64 -d").firstMatch(s2)!.group(1)!)));
    expect(j2['settings']['modem.preset'], 'hs_hat');
    expect((j2['settings'] as Map).containsKey('station.callsign'), isFalse);
    expect(BuildConfig().hotspot, isFalse, reason: 'Standard: alles im Browser einrichten');
  });

  test('Eingaben prüfen', () {
    expect(cfg().validate(), isEmpty);
    expect((cfg()..dmrId = '123').validate(), isNotEmpty);
    expect((cfg()..hostname = 'mit leerzeichen').validate(), isNotEmpty);
    expect((cfg()..hotspot = false..dmrId = '').validate(), isEmpty);
  });

  test('Image-Namen und Auswahl', () {
    final b = boardById('RPi234');
    expect(b.fileName('Trixie'), 'DietPi_RPi234-ARMv8-Trixie.img.xz');
    expect(pickImage(b, {'DietPi_RPi234-ARMv8-Bookworm.img.xz'}, 'Trixie'), 'DietPi_RPi234-ARMv8-Bookworm.img.xz');
    expect(pickImage(b, {'x'}, 'Trixie'), isNull);
    expect(boards.map((b) => b.id).toSet().length, boards.length);
    expect(modems.map((m) => m.id).toSet().length, modems.length);
    final fw = jsonDecode(File('../firmware/bin/manifest.json').readAsStringSync())['variants'] as List;
    final ids = fw.map((v) => v['id']).toSet();
    for (final m in modems.where((m) => m.n8fw.isNotEmpty)) {
      expect(ids, contains(m.n8fw), reason: m.name);
    }
  });

  test('Kopie des Installationsskripts ist aktuell', () {
    expect(File('assets/Automation_Custom_Script.sh').readAsStringSync(),
        File('../image/Automation_Custom_Script.sh').readAsStringSync(),
        reason: 'cp ../image/Automation_Custom_Script.sh assets/');
  });

  group('FAT', () {
    test('Raspberry Pi: FAT32-Boot-Partition', () {
      final fat = makeFat('rpi', 65536, '32', 'BOOT', {
        'dietpi.txt': dietpiTxt,
        'dietpi-wifi.txt': "aWIFI_SSID[0]=''\naWIFI_KEY[0]=''\n",
        'config.txt': '[all]\ndtparam=audio=on\n',
        'cmdline.txt': 'console=serial0,115200 console=tty1 root=PARTUUID=1-02 rootwait\n',
      });
      final img = makeImage('rpi', [(8192, fat, 131072), (139264, null, 4096)]);
      final r = patchImage(img.path, cfg(), template);
      expect(r.partition, contains('FAT32'));
      expect(r.files, containsAll(['dietpi.txt', 'dietpi-wifi.txt', 'config.txt', 'cmdline.txt', 'Automation_Custom_Script.sh']));
      final p = extract(img, 8192, 131072);
      expect(mtype(p, 'dietpi.txt'), contains('AUTO_SETUP_NET_HOSTNAME=n8-test'));
      expect(mtype(p, 'config.txt'), contains('enable_uart=1'));
      expect(mtype(p, 'cmdline.txt'), isNot(contains('serial0')));
      expect(mtype(p, 'Automation_Custom_Script.sh'), contains('echo install'));
      final dir = Process.runSync('mdir', ['-i', p, '::']).stdout.toString();
      expect(dir, contains('Automation_Custom_Script.sh'));
      // zweimal bauen: nichts doppelt
      patchImage(img.path, cfg(), template);
      final p2 = extract(img, 8192, 131072);
      expect(RegExp('enable_uart=1').allMatches(mtype(p2, 'config.txt')).length, 1);
      expect(RegExp('Automation_Custom_Script.sh').allMatches(Process.runSync('mdir', ['-i', p2, '::']).stdout.toString()).length, 1);
    }, skip: !tools);

    test('Raspberry Pi 5: uart0 statt disable-bt', () {
      final fat = makeFat('rpi5', 65536, '32', 'BOOT', {'dietpi.txt': dietpiTxt, 'config.txt': '[all]\n', 'cmdline.txt': 'console=tty1\n'});
      final img = makeImage('rpi5', [(8192, fat, 131072)]);
      patchImage(img.path, cfg()..board = 'RPi5', template);
      expect(mtype(extract(img, 8192, 131072), 'config.txt'), contains('dtparam=uart0=on'));
    }, skip: !tools);

    test('USB-Modem: config.txt bleibt unverändert', () {
      final fat = makeFat('usb', 65536, '32', 'BOOT', {'dietpi.txt': dietpiTxt, 'config.txt': '[all]\n'});
      final img = makeImage('usb', [(8192, fat, 131072)]);
      final r = patchImage(img.path, cfg()..modem = 'zumspot_usb', template);
      expect(r.files, isNot(contains('config.txt')));
    }, skip: !tools);

    test('Andere Boards: 1-MiB-Partition DIETPISETUP (FAT12) hinter ext4', () {
      final fat = makeFat('setup', 1024, '12', 'DIETPISETUP', {
        'dietpi.txt': dietpiTxt,
        'dietpi-wifi.txt': "aWIFI_SSID[0]=''\n",
        'dietpiEnv.txt': 'rootdev=UUID=x\n',
        'README.txt': 'DietPi config partition\n',
      });
      final img = makeImage('setup', [(32768, null, 20480), (53248, fat, 2048)]);
      final r = patchImage(img.path, cfg()..board = 'OrangePiZero3', template);
      expect(r.partition, contains('FAT12'));
      expect(r.partition, contains('DIETPISETUP'));
      final p = extract(img, 53248, 2048);
      expect(mtype(p, 'dietpi.txt'), contains('AUTO_SETUP_GLOBAL_PASSWORD=sicher123'));
      expect(mtype(p, 'dietpi-wifi.txt'), contains("aWIFI_SSID[0]='Mein WLAN'\\''s'"));
      expect(mtype(p, 'dietpiEnv.txt'), 'rootdev=UUID=x\n');
      final sh = mtype(p, 'Automation_Custom_Script.sh');
      final b64 = RegExp(r"echo '([A-Za-z0-9+/=]+)'").firstMatch(sh)!.group(1)!;
      expect(jsonDecode(utf8.decode(base64.decode(b64)))['settings']['modem.port'], '/dev/ttyS1');
    }, skip: !tools);

    test('GPT mit DIETPISETUP (FAT16)', () {
      final fat = makeFat('gpt', 32768, '16', 'DIETPISETUP', {'dietpi.txt': dietpiTxt});
      final img = makeImage('gpt', [(2048, null, 8192), (10240, fat, 65536)], gpt: true);
      final r = patchImage(img.path, cfg()..board = 'OrangePi6'..wifiSsid = '', template);
      expect(r.partition, contains('FAT16'));
      expect(mtype(extract(img, 10240, 65536), 'dietpi.txt'), contains('AUTO_SETUP_NET_HOSTNAME=n8-test'));
    }, skip: !tools);

    test('Große Datei über viele Cluster und volles Verzeichnis', () {
      final fat = makeFat('big', 1024, '12', 'DIETPISETUP', {'dietpi.txt': dietpiTxt});
      final img = makeImage('big', [(2048, fat, 2048)]);
      final raf = img.openSync(mode: FileMode.append);
      final v = FatVolume.tryOpen(raf, 2048 * 512)!;
      final data = List<int>.generate(300000, (i) => (i * 7) & 0xff);
      v.writeFile('Eine sehr lange Datei mit Umlauten äöü.bin', data);
      for (var i = 0; i < 20; i++) {
        v.writeFile('datei_nummer_$i.txt', utf8.encode('Inhalt $i'));
      }
      v.writeFile('KURZ.TXT', utf8.encode('x'));
      v.writeFile('klein.txt', utf8.encode('y'));
      expect(v.readFile('Eine sehr lange Datei mit Umlauten äöü.bin'), data);
      expect(() => v.writeFile('zu_gross.bin', List.filled(2000000, 1)), throwsA(isA<FatError>()));
      raf.closeSync();
      final p = extract(img, 2048, 2048);
      expect(mtype(p, 'datei_nummer_19.txt'), 'Inhalt 19');
      expect(mtype(p, 'klein.txt'), 'y');
      final dir = Process.runSync('mdir', ['-i', p, '::']).stdout.toString();
      expect(dir, contains('klein    txt'));
    }, skip: !tools);
  });

  test('xz: Größe aus dem Index und Entpacken', () async {
    final raw = File('${tmp.path}/x.img')..writeAsBytesSync(List<int>.generate(3 << 20, (i) => (i ~/ 4096) & 0xff));
    final r = Process.runSync('xz', ['-k', '-T1', raw.path]);
    if (r.exitCode != 0) return;
    expect(xzUncompressedSize('${raw.path}.xz'), 3 << 20);
  });

  test('Ganzer Bau aus einer eigenen .img.xz (Entpacken im Isolate + Einrichten)', () async {
    final fat = makeFat('e2e', 65536, '32', 'bootfs', {'dietpi.txt': dietpiTxt, 'config.txt': '[all]\n', 'cmdline.txt': 'console=serial0,115200 rootwait\n'});
    final img = makeImage('e2e', [(8192, fat, 131072), (139264, null, 65536)]);
    final r = Process.runSync('xz', ['-T1', '-1', img.path]);
    if (r.exitCode != 0) return;
    final out = Directory('${tmp.path}/out')..createSync();
    final steps = <String>{};
    // wie in der App: Rückrufe hängen an Objekten, die nicht in ein Isolate dürfen (Completer, Widgets …)
    final unsendable = Completer<void>();
    final c = cfg()..localImage = '${img.path}.xz'..outDir = out.path;
    final res = await ImageBuilder(c, template: template, cacheDir: tmp.path, log: (l) => unsendable.isCompleted,
        progress: (s, f, d) {
      steps.add(s);
      unsendable.isCompleted;
    }).run();
    expect(File(res.image).lengthSync(), (139264 + 65536 + 64) * 512);
    expect(res.files, contains('Automation_Custom_Script.sh'));
    expect(steps, contains('Image einrichten'));
    expect(mtype(extract(File(res.image), 8192, 131072), 'dietpi.txt'), contains('AUTO_SETUP_AUTOMATED=1'));
  }, skip: !tools);

  test('Keine DietPi-Partition → klare Meldung', () {
    final img = makeImage('leer', [(2048, null, 2048)]);
    expect(() => patchImage(img.path, cfg(), template), throwsA(isA<FatError>()));
  });
}
