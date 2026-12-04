// SD-Karte schreiben: Laufwerkslisten der drei Systeme auswerten und das Schreib-Skript echt laufen lassen
// (Linux/macOS-Skript gegen eine Datei als „Laufwerk“ – ohne Root).
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:n8_imagebuilder/core/flasher.dart';

void main() {
  test('lsblk: nur Wechseldatenträger, nie das System', () {
    const j = '''{"blockdevices":[
      {"name":"nvme0n1","path":"/dev/nvme0n1","size":512110190592,"rm":false,"hotplug":false,"tran":"nvme","vendor":null,"model":"Samsung SSD","type":"disk","mountpoint":null,
       "children":[{"name":"nvme0n1p2","path":"/dev/nvme0n1p2","size":1,"rm":false,"type":"part","mountpoint":"/"}]},
      {"name":"sdb","path":"/dev/sdb","size":31914983424,"rm":true,"hotplug":true,"tran":"usb","vendor":"Generic ","model":"STORAGE DEVICE","type":"disk","mountpoint":null,
       "children":[{"name":"sdb1","path":"/dev/sdb1","size":1,"rm":true,"type":"part","mountpoint":"/media/funk/bootfs"}]},
      {"name":"mmcblk0","path":"/dev/mmcblk0","size":15931539456,"rm":"0","hotplug":"0","tran":null,"vendor":null,"model":null,"type":"disk","mountpoint":null},
      {"name":"sdc","path":"/dev/sdc","size":8000000000,"rm":"1","hotplug":"1","tran":"usb","model":"Stick","type":"disk",
       "children":[{"name":"sdc1","type":"part","mountpoint":"/boot"}]},
      {"name":"loop0","path":"/dev/loop0","size":1000,"rm":false,"type":"loop"}]}''';
    final d = parseLsblk(j);
    expect(d.map((e) => e.device), ['/dev/sdb', '/dev/mmcblk0']);
    expect(d.first.name, 'Generic STORAGE DEVICE');
    expect(d.first.mounts, ['/media/funk/bootfs']);
    expect(d[1].bus, 'SD');
    expect(d[1].sizeText, '15.9 GB');
  });

  test('diskutil (macOS)', () {
    const list = '<plist><dict><key>AllDisks</key><array><string>disk4</string><string>disk4s1</string></array>'
        '<key>WholeDisks</key><array><string>disk4</string></array></dict></plist>';
    expect(parseWholeDisks(list), ['disk4']);
    const info = '<dict><key>BusProtocol</key><string>USB</string><key>Internal</key><false/>'
        '<key>MediaName</key><string>SD Card Reader</string><key>TotalSize</key><integer>31914983424</integer>'
        '<key>VirtualOrPhysical</key><string>Physical</string></dict>';
    final d = parseDiskutilInfo('disk4', info)!;
    expect(d.device, '/dev/disk4');
    expect(d.name, 'SD Card Reader');
    expect(d.size, 31914983424);
    expect(parseDiskutilInfo('disk0', info.replaceFirst('<false/>', '<true/>')), isNull);
  });

  test('Get-Disk (Windows): ein Objekt oder Liste, Systemlaufwerk nie', () {
    expect(parseGetDisk('{"Number":2,"FriendlyName":"Generic SD/MMC","Size":31914983424,"BusType":"SD","IsBoot":false,"IsSystem":false}')
        .single.device, '2');
    final l = parseGetDisk('[{"Number":0,"FriendlyName":"SSD","Size":5,"BusType":"USB","IsBoot":true,"IsSystem":true},'
        '{"Number":3,"FriendlyName":"Stick","Size":8000000000,"BusType":"USB","IsBoot":false,"IsSystem":false}]');
    expect(l.map((e) => e.device), ['3']);
    expect(parseGetDisk(''), isEmpty);
  });

  test('Statuszeilen', () {
    expect(parseStatus('W 123')!.phase, FlashPhase.write);
    expect(parseStatus('V 9')!.bytes, 9);
    expect(parseStatus('OK')!.phase, FlashPhase.done);
    expect(parseStatus('ERR kaputt')!.message, 'kaputt');
    expect(parseStatus('CANCEL')!.phase, FlashPhase.cancelled);
    expect(parseStatus('?'), isNull);
  });

  test('Windows-Skript: Laufwerksnummer, Prüfung, kein Dollar im C#-Teil', () {
    final s = windowsScript(image: r"C:\Users\Max Muster\N8-Hotspot.img", disk: 3, status: r'C:\t\status');
    expect(s, contains(r"$img = 'C:\Users\Max Muster\N8-Hotspot.img'; $disk = 3"));
    expect(s, contains(r'@"\\.\PhysicalDrive" + disk'));
    expect(s, contains('IsSystem'));
    final cs = s.substring(s.indexOf("@'"), s.indexOf("'@"));
    expect(cs.contains(r'$'), isFalse);
  });

  test('Schreib-Skript (Linux) schreibt und prüft wirklich', () async {
    if (!Platform.isLinux) return;
    final dir = Directory.systemTemp.createTempSync('n8flash');
    final img = File('${dir.path}/test.img');
    final rnd = Random(7);
    // 70 MiB + 512 Byte: zwei Blöcke, der letzte unvollständig
    img.writeAsBytesSync(List.generate(70 * 1048576 + 512, (_) => rnd.nextInt(256)));
    final dev = File('${dir.path}/karte')..writeAsBytesSync(List.filled(100, 0xAA));
    final st = '${dir.path}/status';
    final sh = File('${dir.path}/flash.sh')
      ..writeAsStringSync(posixScript(image: img.path, device: dev.path, rawDevice: dev.path, status: st, mac: false));
    final r = await Process.run('bash', [sh.path]);
    expect(r.exitCode, 0, reason: '${r.stderr}');
    expect(File(st).readAsStringSync().trim(), 'OK');
    expect(dev.readAsBytesSync().sublist(0, img.lengthSync()), img.readAsBytesSync());

    // Fehler beim Prüfen wird gemeldet (Karte „gefälscht“: liest an einer Stelle anderes zurück)
    final bad = posixScript(image: img.path, device: dev.path, rawDevice: dev.path, status: st, mac: false)
        .replaceFirst('sync\n', 'sync\nprintf x | dd of="\$RAW" bs=1 seek=67200000 conv=notrunc 2>/dev/null\n');
    sh.writeAsStringSync(bad);
    final r2 = await Process.run('bash', [sh.path]);
    expect(r2.exitCode, 1);
    expect(File(st).readAsStringSync(), contains('ERR Prüfung fehlgeschlagen bei 64 MiB'));
    dir.deleteSync(recursive: true);
  });

  test('macOS-Skript ist gültiges bash (rdisk zum Schreiben, diskutil)', () async {
    if (Platform.isWindows) return;
    final dir = Directory.systemTemp.createTempSync('n8flash');
    final s = posixScript(image: '/x y/a.img', device: '/dev/disk4', rawDevice: '/dev/rdisk4', status: '/t/st', mac: true);
    expect(s, contains('diskutil unmountDisk force'));
    expect(s, contains("RAW='/dev/rdisk4'"));
    expect(s, isNot(contains('iflag=direct')));
    final f = File('${dir.path}/m.sh')..writeAsStringSync(s);
    expect((await Process.run('bash', ['-n', f.path])).exitCode, 0);
    dir.deleteSync(recursive: true);
  });

  test('Flasher lehnt zu kleines Laufwerk ab', () async {
    final dir = Directory.systemTemp.createTempSync('n8flash');
    final img = File('${dir.path}/x.img')..writeAsBytesSync(List.filled(4096, 1));
    final f = Flasher(image: img.path, drive: Drive(device: '/dev/null', name: 'mini', size: 1024));
    await expectLater(f.run(), throwsA(isA<FlashError>()));
    dir.deleteSync(recursive: true);
  });
}
