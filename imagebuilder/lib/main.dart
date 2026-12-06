// N8 Image-Builder – Desktop-App (Linux, Windows, macOS), die ein fertiges
// N8-Hotspot-Image auf DietPi-Basis für das gewählte Board baut.
//
//   flutter run -d linux|windows|macos
//   N8IB_SHOTS=<ordner> → Screenshots aller Schritte (Demo-Daten), dann Ende
//   N8IB_SELFTEST=<image.img.xz> → echter Bau in der App mit dieser Datei, Ende mit 0/1
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:file_selector/file_selector.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:path_provider/path_provider.dart';

import 'core/boards.dart';
import 'core/builder.dart';
import 'core/config.dart';
import 'core/flasher.dart';
import 'ui/pages.dart';
import 'ui/theme.dart';

const appVersion = String.fromEnvironment('N8_VERSION', defaultValue: 'dev');

void main() => runApp(const N8App());

class N8App extends StatelessWidget {
  const N8App({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'N8 Image-Builder',
        debugShowCheckedModeBanner: false,
        theme: N8.theme(),
        home: const Home(),
      );
}

enum BuildState { idle, running, done, failed }

/// Zustand der App, geteilt von allen Seiten.
class AppState extends ChangeNotifier {
  final cfg = BuildConfig();
  int step = 0;
  Set<String>? available; // Images auf dietpi.com (null = noch nicht geladen / offline)
  String? listError;
  BuildState state = BuildState.idle;
  String stepName = '';
  double? fraction;
  String detail = '';
  final log = <String>[];
  String? result;
  String? error;
  ImageBuilder? _builder;
  String cacheDir = '';

  void go(int s) {
    step = s;
    notifyListeners();
  }

  void changed() {
    notifyListeners();
    save();
  }

  /// 📟 CPS-Profil laden (Fehlertext oder null). quiet: beim Start – fehlt die Datei, still vergessen.
  String? cpsError;
  String? loadCps(String path, {bool quiet = false}) {
    try {
      cfg.cps = readCps(File(path).readAsStringSync());
      cfg.cpsPath = path;
      cpsError = null;
    } on FormatException catch (e) {
      cpsError = quiet ? null : e.message;
      if (quiet) cfg.cpsPath = '';
    } on FileSystemException {
      cpsError = quiet ? null : 'Datei nicht lesbar: $path';
      if (quiet) cfg.cpsPath = '';
    }
    changed();
    return cpsError;
  }

  void clearCps() {
    cfg
      ..cps = null
      ..cpsPath = '';
    cpsError = null;
    changed();
  }

  File? _prefs;
  Future<void> init() async {
    try {
      final sup = await getApplicationSupportDirectory();
      _prefs = File('${sup.path}${Platform.pathSeparator}einstellungen.json');
      if (_prefs!.existsSync()) cfg.fromJson(jsonDecode(_prefs!.readAsStringSync()) as Map<String, dynamic>);
      if (cfg.cpsPath.isNotEmpty) loadCps(cfg.cpsPath, quiet: true);
      cacheDir = (await getApplicationCacheDirectory()).path;
      if (cfg.outDir.isEmpty) cfg.outDir = (await getDownloadsDirectory())?.path ?? cacheDir;
    } catch (_) {}
    notifyListeners();
    loadList();
  }

  void save() {
    try {
      _prefs?.writeAsStringSync(const JsonEncoder.withIndent(' ').convert(cfg.toJson()));
    } catch (_) {}
  }

  Future<void> loadList() async {
    listError = null;
    notifyListeners();
    try {
      available = await fetchImageList();
    } catch (e) {
      available = null;
      listError = 'dietpi.com nicht erreichbar ($e)';
    }
    notifyListeners();
  }

  String? imageFor(Board b) => available == null ? null : pickImage(b, available!, cfg.distro);

  Future<void> build() async {
    state = BuildState.running;
    log.clear();
    error = null;
    result = null;
    fraction = null;
    notifyListeners();
    final template = await rootBundle.loadString('assets/Automation_Custom_Script.sh');
    _builder = ImageBuilder(cfg, template: template, cacheDir: cacheDir, log: (l) {
      log.add(l);
      notifyListeners();
    }, progress: (s, f, d) {
      stepName = s;
      fraction = f;
      detail = d;
      notifyListeners();
    });
    try {
      final r = await _builder!.run();
      result = r.image;
      flashImage = r.image;
      flashPhase = null;
      state = BuildState.done;
    } catch (e, st) {
      // kurze Meldung für die Anzeige, alles Weitere ins Protokoll
      final full = e.toString().trim();
      final first = full.split('\n').first;
      error = first.length > 300 ? '${first.substring(0, 300)} …' : first;
      log.add('✗ $full');
      log.add(st.toString().split('\n').take(8).join('\n'));
      state = BuildState.failed;
    }
    _builder = null;
    notifyListeners();
  }

  void cancel() => _builder?.cancel();

  // ── SD-Karte schreiben ──────────────────────────────────────────────────────
  List<Drive>? drives; // null = noch nicht gesucht
  String? driveError;
  String? drive; // Gerät des gewählten Laufwerks
  String flashImage = '';
  bool verify = true;
  bool flashing = false;
  FlashPhase? flashPhase;
  int flashBytes = 0, flashTotal = 0;
  String? flashError;
  Flasher? _flasher;
  bool get busy => state == BuildState.running || flashing;

  Drive? get selectedDrive => drives?.where((d) => d.device == drive).firstOrNull;

  Future<void> loadDrives() async {
    driveError = null;
    notifyListeners();
    try {
      drives = await listDrives();
      if (selectedDrive == null) drive = drives!.length == 1 ? drives!.first.device : null;
    } catch (e) {
      drives = const [];
      driveError = 'Laufwerke ließen sich nicht abfragen: $e';
    }
    notifyListeners();
  }

  Future<void> flash() async {
    final d = selectedDrive;
    if (d == null || flashImage.isEmpty) return;
    flashing = true;
    flashError = null;
    flashPhase = FlashPhase.write;
    flashBytes = 0;
    flashTotal = File(flashImage).existsSync() ? File(flashImage).lengthSync() : 0;
    notifyListeners();
    _flasher = Flasher(image: flashImage, drive: d, verify: verify, onStatus: (s) {
      if (s.phase == FlashPhase.write || s.phase == FlashPhase.verify) {
        flashPhase = s.phase;
        flashBytes = s.bytes;
        notifyListeners();
      }
    });
    try {
      final r = await _flasher!.run();
      flashPhase = r.phase;
    } catch (e) {
      flashPhase = FlashPhase.failed;
      flashError = '$e';
    }
    _flasher = null;
    flashing = false;
    notifyListeners();
    if (flashPhase == FlashPhase.done) loadDrives();
  }

  void cancelFlash() => _flasher?.cancel();
}

class Home extends StatefulWidget {
  const Home({super.key});
  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  final app = AppState();
  final shotKey = GlobalKey();

  static const steps = [
    ('Board', Icons.developer_board),
    ('Modem', Icons.settings_input_antenna),
    ('Netzwerk & Zugang', Icons.wifi),
    ('Hotspot', Icons.cell_tower),
    ('Image bauen', Icons.build_circle),
    ('SD-Karte schreiben', Icons.sd_card),
  ];

  @override
  void initState() {
    super.initState();
    app.addListener(() => setState(() {}));
    final shots = Platform.environment['N8IB_SHOTS'];
    final selftest = Platform.environment['N8IB_SELFTEST'];
    if (shots != null && shots.isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _screenshots(shots));
    } else if (selftest != null && selftest.isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _selftest(selftest));
    } else {
      app.init();
    }
  }

  bool get canNext {
    final c = app.cfg;
    switch (app.step) {
      case 0:
        return c.localImage.isNotEmpty || app.available == null || app.imageFor(c.boardInfo) != null;
      case 2:
        final e = (BuildConfig()..fromJson(c.toJson())..wifiPass = c.wifiPass..password = c.password..hotspot = false)
            .validate();
        return e.isEmpty;
      case 3:
        return c.validate().isEmpty;
    }
    return true;
  }

  @override
  Widget build(BuildContext context) {
    final page = [
      BoardPage(app: app),
      ModemPage(app: app),
      NetworkPage(app: app),
      HotspotPage(app: app),
      BuildPage(app: app),
      FlashPage(app: app),
    ][app.step];
    final busy = app.busy;
    return RepaintBoundary(
      key: shotKey,
      child: Scaffold(
        body: Container(
          decoration: const BoxDecoration(gradient: N8.gradient),
          child: Row(children: [
            _sidebar(busy),
            Expanded(
              child: Column(children: [
                Expanded(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.fromLTRB(32, 28, 32, 20),
                    child: page,
                  ),
                ),
                _footer(busy),
              ]),
            ),
          ]),
        ),
      ),
    );
  }

  Widget _sidebar(bool busy) => Container(
        width: 250,
        decoration: const BoxDecoration(
            color: Color(0x33070A1C), border: Border(right: BorderSide(color: N8.border))),
        padding: const EdgeInsets.fromLTRB(18, 22, 18, 16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Image.asset('assets/logo/icon-512.png', width: 46, height: 46),
            const SizedBox(width: 10),
            const Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('N8 Image-Builder', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                Text('DietPi · N8-Hotspot', style: TextStyle(color: N8.dim, fontSize: 12)),
              ]),
            ),
          ]),
          const SizedBox(height: 26),
          for (var i = 0; i < steps.length; i++) _stepTile(i, busy),
          const Spacer(),
          _summary(),
          const SizedBox(height: 12),
          Text('Version $appVersion · GPLv3', style: const TextStyle(color: N8.dim, fontSize: 11)),
        ]),
      );

  Widget _stepTile(int i, bool busy) {
    final on = app.step == i, done = app.step > i;
    return MouseRegion(
      cursor: busy ? SystemMouseCursors.basic : SystemMouseCursors.click,
      child: GestureDetector(
        onTap: busy ? null : () => app.go(i),
        child: Container(
          margin: const EdgeInsets.only(bottom: 6),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          decoration: BoxDecoration(
            color: on ? N8.accent.withValues(alpha: .16) : Colors.transparent,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: on ? N8.accent.withValues(alpha: .6) : Colors.transparent),
          ),
          child: Row(children: [
            Container(
              width: 26,
              height: 26,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: on || done ? N8.button : null,
                color: on || done ? null : N8.glass,
              ),
              child: done
                  ? const Icon(Icons.check, size: 15, color: Colors.white)
                  : Text('${i + 1}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
            ),
            const SizedBox(width: 10),
            Icon(steps[i].$2, size: 17, color: on ? N8.accent : N8.dim),
            const SizedBox(width: 8),
            Text(steps[i].$1,
                style: TextStyle(fontWeight: on ? FontWeight.w700 : FontWeight.w500, color: on ? N8.text : N8.dim)),
          ]),
        ),
      ),
    );
  }

  Widget _summary() {
    final c = app.cfg;
    Widget row(IconData i, String t) => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(children: [
            Icon(i, size: 13, color: N8.dim),
            const SizedBox(width: 6),
            Expanded(child: Text(t, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: N8.dim))),
          ]),
        );
    return Glass(
      padding: const EdgeInsets.all(12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        row(Icons.developer_board, c.boardInfo.name),
        row(Icons.settings_input_antenna, c.modemInfo.name),
        row(Icons.dns, '${c.hostname}.local'),
        row(Icons.wifi, c.wifiSsid.isEmpty ? 'nur Netzwerkkabel' : c.wifiSsid),
        row(Icons.cell_tower,
            c.hotspot ? '${c.callsign.isEmpty ? '–' : c.callsign.toUpperCase()} · ${c.dmrId}${c.suffix}' : 'im Browser einrichten'),
      ]),
    );
  }

  Widget _footer(bool busy) => Container(
        padding: const EdgeInsets.fromLTRB(32, 12, 32, 16),
        decoration: const BoxDecoration(border: Border(top: BorderSide(color: N8.border))),
        child: Row(children: [
          if (app.step > 0)
            TextButton.icon(
              onPressed: busy ? null : () => app.go(app.step - 1),
              icon: const Icon(Icons.arrow_back, size: 18),
              label: const Text('Zurück'),
            ),
          const Spacer(),
          if (app.step < steps.length - 1)
            GradientButton(
              label: 'Weiter',
              icon: Icons.arrow_forward,
              onPressed: canNext && !busy ? () => app.go(app.step + 1) : null,
            ),
        ]),
      );

  // ── Screenshots für Anleitung und Release ─────────────────────────────────
  Future<void> _shot(String dir, String name) async {
    await Future<void>.delayed(const Duration(milliseconds: 500));
    await WidgetsBinding.instance.endOfFrame;
    final b = shotKey.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final img = await b.toImage(pixelRatio: 2);
    final png = await img.toByteData(format: ui.ImageByteFormat.png);
    File('$dir/$name.png').writeAsBytesSync(png!.buffer.asUint8List());
  }

  /// Selbsttest: derselbe Weg wie der Knopf „Image bauen“, nur mit lokaler Datei.
  Future<void> _selftest(String image) async {
    app
      ..cacheDir = File(image).parent.path
      ..cfg.board = 'RPi234'
      ..cfg.modem = 'hs_hat'
      ..cfg.hostname = 'n8-hotspot'
      ..cfg.password = 'selbsttest1'
      ..cfg.callsign = 'DL1ABC'
      ..cfg.dmrId = '2621234'
      ..cfg.freq = '446.1938'
      ..cfg.localImage = image
      ..cfg.outDir = File(image).parent.path;
    app.go(4);
    await app.build();
    for (final l in app.log) {
      stdout.writeln(l);
    }
    final shots = Platform.environment['N8IB_SELFTEST_SHOT'];
    if (shots != null && shots.isNotEmpty) await _shot(shots, '07-fertig-echt');
    stdout.writeln(app.state == BuildState.done ? 'SELBSTTEST OK: ${app.result}' : 'SELBSTTEST FEHLER: ${app.error}');
    exit(app.state == BuildState.done ? 0 : 1);
  }

  Future<void> _screenshots(String dir) async {
    Directory(dir).createSync(recursive: true);
    final c = app.cfg
      ..board = 'RPi234'
      ..modem = 'hs_hat'
      ..hostname = 'n8-hotspot'
      ..wifiSsid = 'Funkbude'
      ..wifiPass = 'geheim-123'
      ..password = 'sicher123'
      ..callsign = 'DL1ABC'
      ..dmrId = '2621234'
      ..suffix = '01'
      ..freq = '438.8000'
      ..outDir = '/home/funk/Downloads';
    app.available = {
      for (final b in boards)
        if (b.id != 'NanoPiZero2') b.fileName('Trixie'),
      'DietPi_NanoPiZero2-ARMv8-Bookworm.img.xz',
    };
    app.cacheDir = '/tmp';
    for (final (i, n) in [(0, '01-board'), (1, '02-modem'), (2, '03-netzwerk'), (3, '04-hotspot'), (4, '05-bauen')]) {
      app.go(i);
      await _shot(dir, n);
    }
    // 3.6.0: Betriebsart PMR446 und ein CPS-Profil
    c
      ..hotspot = true
      ..callsign = 'DL0ABC'
      ..dmrId = '2621234'
      ..band = 'pmr446'
      ..pmrChannel = 3
      ..cps = {
        'format': 'n8-cps', 'version': 1, 'name': 'OV-Fieldday PMR446', 'band_mode': 'pmr446',
        'settings': {'band.mode': 'pmr446', 'station.callsign': 'DL0ABC', 'modem.rx_freq': 446031250, 'dmr.color_code': 1},
        'plans': [{'name': 'OV F01 Hotspots', 'channels': []}],
      }
      ..cpsPath = '/home/funk/Downloads/OV-Fieldday_PMR446.n8cps';
    app.go(3);
    await _shot(dir, '04b-hotspot-pmr446-cps');
    c
      ..hotspot = false
      ..band = 'afu'
      ..cps = null
      ..cpsPath = '';
    BoardPage.demoFamily = 'Orange Pi';
    c.board = 'OrangePiZero3';
    app.go(0);
    await _shot(dir, '01b-board-orangepi');
    BoardPage.demoFamily = null;
    c.board = 'RPi234';
    app.go(1);
    c.board = 'OrangePiZero3';
    await _shot(dir, '02b-modem-hinweis');
    c.board = 'RPi234';
    app
      ..step = 4
      ..state = BuildState.running
      ..stepName = 'Entpacken'
      ..fraction = .62
      ..detail = '1312 MB von 2116 MB'
      ..log.addAll([
        'Lade https://dietpi.com/downloads/images/DietPi_RPi234-ARMv8-Trixie.img.xz',
        'Prüfsumme stimmt (sha256 3f9a1c0b7d2e4a51…)',
        'Entpacke DietPi_RPi234-ARMv8-Trixie.img.xz',
      ]);
    app.go(4);
    await _shot(dir, '06-bauen-laeuft');
    app
      ..state = BuildState.done
      ..fraction = 1
      ..result = '/home/funk/Downloads/N8-Hotspot-RPi234-20261129.img'
      ..log.addAll([
        'Konfiguration auf FAT32 "bootfs" (Partition 1), 118342 KiB frei',
        '  ✓ dietpi.txt',
        '  ✓ dietpi-wifi.txt',
        '  ✓ config.txt',
        '  ✓ cmdline.txt',
        '  ✓ Automation_Custom_Script.sh',
        '✅ Fertig: /home/funk/Downloads/N8-Hotspot-RPi234-20261129.img (2116 MB)',
      ]);
    app.go(4);
    await _shot(dir, '07-fertig');
    // SD-Karte schreiben
    FlashPage.demoImageSize = 2116 * 1048576;
    app
      ..flashImage = app.result!
      ..drives = [
        Drive(device: '/dev/sdb', name: 'Generic STORAGE DEVICE', size: 31914983424, bus: 'USB', mounts: ['/media/funk/bootfs']),
        Drive(device: '/dev/mmcblk0', name: 'SD-Karte', size: 15931539456, bus: 'SD'),
      ]
      ..drive = '/dev/sdb';
    app.go(5);
    await _shot(dir, '08-sd-karte');
    app
      ..flashing = true
      ..flashPhase = FlashPhase.write
      ..flashTotal = 2116 * 1048576
      ..flashBytes = 1388 * 1048576;
    app.go(5);
    await _shot(dir, '09-sd-schreiben');
    app
      ..flashing = false
      ..flashPhase = FlashPhase.done;
    app.go(5);
    await _shot(dir, '10-sd-fertig');
    exit(0);
  }
}

/// Ordner im Dateimanager öffnen.
Future<void> openFolder(String path) async {
  final dir = FileSystemEntity.isDirectorySync(path) ? path : File(path).parent.path;
  if (Platform.isWindows) {
    await Process.run('explorer', [dir]);
  } else if (Platform.isMacOS) {
    await Process.run('open', [dir]);
  } else {
    await Process.run('xdg-open', [dir]);
  }
}

Future<String?> pickFolder(String initial) => getDirectoryPath(initialDirectory: initial.isEmpty ? null : initial);

Future<String?> pickRawImage(String initial) async {
  final f = await openFile(
      initialDirectory: initial.isEmpty ? null : File(initial).parent.path,
      acceptedTypeGroups: const [XTypeGroup(label: 'Image (.img)', extensions: ['img'])]);
  return f?.path;
}

Future<String?> pickCpsFile() async {
  final f = await openFile(acceptedTypeGroups: const [
    XTypeGroup(label: 'CPS-Profil (.n8cps)', extensions: ['n8cps', 'json']),
  ]);
  return f?.path;
}

Future<String?> pickImageFile() async {
  final f = await openFile(acceptedTypeGroups: const [
    XTypeGroup(label: 'DietPi-Image', extensions: ['xz', 'img']),
  ]);
  return f?.path;
}
