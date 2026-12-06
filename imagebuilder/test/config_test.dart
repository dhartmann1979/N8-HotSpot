// 📶 Betriebsart und 📟 CPS-Profil im Image (ab 3.6.0) – gleiche Regeln wie n8hotspot/bandplan.py.
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:n8_imagebuilder/core/config.dart';

BuildConfig hs() => BuildConfig()
  ..hotspot = true
  ..callsign = 'DL0ABC'
  ..dmrId = '2621234'
  ..suffix = '01';

void main() {
  test('PMR446: Kanal, Simplex und 0 W gehen ins Image', () {
    final c = hs()
      ..band = 'pmr446'
      ..pmrChannel = 3;
    expect(c.validate(), isEmpty);
    final s = setupJson(c)['settings'] as Map<String, dynamic>;
    expect(s['band.mode'], 'pmr446');
    expect(s['modem.rx_freq'], '446.03125');
    expect(s['modem.tx_freq'], '446.03125');
    expect(s['modem.duplex'], false);
    expect(s['station.power'], 0);
  });

  test('PMR446 nicht mit Duplex- oder Repeater-Modem', () {
    final c = hs()
      ..band = 'pmr446'
      ..modem = 'hs_dual';
    expect(c.modemInfo.duplex, isTrue);
    expect(c.validate().any((e) => e.startsWith('PMR446 ist nur Simplex')), isTrue);
  });

  test('AFU: Satelliten-Bereich und fremde Bänder lehnt schon die App ab', () {
    expect((hs()..freq = '436.5').validate().single, contains('Satelliten'));
    expect((hs()..freq = '149.025').validate().single, contains('außerhalb'));
    expect((hs()..freq = '438.8000').validate(), isEmpty);
    expect((hs()..freq = '446.00625').validate().single, contains('PMR446'));
    expect(setupJson(hs())['settings']['band.mode'], 'afu');
  });

  test('CPS-Profil: prüfen und mitschicken', () {
    expect(() => readCps('kein json'), throwsFormatException);
    expect(() => readCps('{"format":"x","settings":{}}'), throwsFormatException);
    expect(() => readCps('{"format":"n8-cps","version":9,"settings":{}}'), throwsFormatException);
    final p = readCps(jsonEncode({'format': 'n8-cps', 'version': 1, 'name': 'A', 'settings': {'band.mode': 'pmr446'}}));
    final c = BuildConfig()..cps = p;
    expect(c.cpsBand, 'pmr446');
    expect(setupJson(c)['cps'], p);
    expect(setupJson(BuildConfig()).containsKey('cps'), isFalse);
  });

  test('Einstellungen merken Betriebsart und Kanal', () {
    final c = BuildConfig()..fromJson({'band': 'pmr446', 'pmrChannel': 7, 'cpsPath': '/x.n8cps'});
    expect([c.band, c.pmrChannel, c.cpsPath], ['pmr446', 7, '/x.n8cps']);
    final d = BuildConfig()..fromJson({'band': 'freenet', 'pmrChannel': 99});
    expect([d.band, d.pmrChannel], ['afu', 1]);
  });
}
