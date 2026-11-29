// N8 Image-Builder – der eigentliche Bau: DietPi-Image suchen, laden, prüfen,
// entpacken und vorkonfigurieren. Ohne Flutter nutzbar (auch für Tests und
// die Kommandozeile bin/n8imagebuilder.dart).
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:isolate';

import 'package:archive/archive_io.dart';
import 'package:convert/convert.dart';
import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;

import 'boards.dart';
import 'config.dart';
import 'fat.dart';

typedef Log = void Function(String line);
typedef Progress = void Function(String step, double? fraction, String detail);

class BuildCancelled implements Exception {
  @override
  String toString() => 'Abgebrochen';
}

class BuildResult {
  BuildResult(this.image, this.partition, this.files);
  final String image;
  final String partition;
  final List<String> files;
}

/// Dateinamen der DietPi-Images (aus https://dietpi.com/downloads/images/).
Future<Set<String>> fetchImageList({http.Client? client}) async {
  final c = client ?? http.Client();
  try {
    final r = await c.get(Uri.parse(dietpiImages)).timeout(const Duration(seconds: 20));
    if (r.statusCode != 200) throw HttpException('dietpi.com antwortet mit ${r.statusCode}');
    return RegExp(r'DietPi_[A-Za-z0-9_.+-]+?\.img\.xz(?![.A-Za-z])')
        .allMatches(r.body)
        .map((m) => m.group(0)!)
        .toSet();
  } finally {
    if (client == null) c.close();
  }
}

/// Bestes Image für ein Board: gewünschte Debian-Version, sonst die nächste.
String? pickImage(Board b, Set<String> names, String distro) {
  final order = [distro, ...distros.where((d) => d != distro)];
  for (final d in order) {
    final n = b.fileName(d);
    if (names.contains(n)) return n;
  }
  return null;
}

String _mb(int b) => '${(b / 1048576).toStringAsFixed(b < 10485760 ? 1 : 0)} MB';

class ImageBuilder {
  ImageBuilder(this.cfg, {required this.template, required this.cacheDir, this.log, this.progress});

  final BuildConfig cfg;
  final String template; // image/Automation_Custom_Script.sh
  final String cacheDir;
  final Log? log;
  final Progress? progress;
  bool _cancel = false;

  void cancel() => _cancel = true;
  void _check() {
    if (_cancel) throw BuildCancelled();
  }

  void _log(String s) => log?.call(s);
  void _p(String step, double? f, [String d = '']) => progress?.call(step, f, d);

  Future<BuildResult> run() async {
    final errs = cfg.validate();
    if (errs.isNotEmpty) throw FatError(errs.join('\n'));
    final b = cfg.boardInfo;
    Directory(cacheDir).createSync(recursive: true);
    final outDir = cfg.outDir.isEmpty ? cacheDir : cfg.outDir;
    Directory(outDir).createSync(recursive: true);

    // 1. Quelle
    String src;
    if (cfg.localImage.isNotEmpty) {
      src = cfg.localImage;
      if (!File(src).existsSync()) throw FatError('Datei nicht gefunden: $src');
      _log('Eigenes Image: $src');
    } else {
      _p('DietPi-Image suchen', null);
      final names = await fetchImageList();
      final name = pickImage(b, names, cfg.distro) ??
          (throw FatError('Kein DietPi-Image für ${b.name} (${b.baseName}) gefunden'));
      if (!name.contains(cfg.distro)) _log('Hinweis: ${cfg.distro} gibt es für ${b.name} nicht, nehme $name');
      src = '$cacheDir${Platform.pathSeparator}$name';
      await _download('$dietpiImages$name', src);
    }
    _check();

    // 2. Entpacken
    final stamp = DateTime.now();
    final day = '${stamp.year}${stamp.month.toString().padLeft(2, '0')}${stamp.day.toString().padLeft(2, '0')}';
    final out = '$outDir${Platform.pathSeparator}N8-Hotspot-${b.id}-$day.img';
    if (src.endsWith('.xz')) {
      await _unxz(src, out);
    } else {
      _p('Image kopieren', null);
      await File(src).copy(out);
    }
    _check();

    // 3. Vorkonfigurieren
    _p('Image einrichten', null);
    final r = patchImage(out, cfg, template, log: _log);
    _p('Fertig', 1, out);
    _log('✅ Fertig: $out (${_mb(File(out).lengthSync())})');
    return BuildResult(out, r.partition, r.files);
  }

  Future<void> _download(String url, String dest) async {
    final f = File(dest);
    final sumUrl = '$url.sha256';
    String? want;
    try {
      final r = await http.get(Uri.parse(sumUrl)).timeout(const Duration(seconds: 20));
      if (r.statusCode == 200) want = RegExp(r'[0-9a-fA-F]{64}').firstMatch(r.body)?.group(0)?.toLowerCase();
    } catch (_) {}
    if (f.existsSync() && want != null) {
      _p('Vorhandenes Image prüfen', null, f.path);
      if (await _sha256(f) == want) {
        _log('Image schon geladen und Prüfsumme stimmt: ${f.path}');
        return;
      }
    }
    _log('Lade $url');
    final client = http.Client();
    try {
      final resp = await client.send(http.Request('GET', Uri.parse(url)));
      if (resp.statusCode != 200) throw HttpException('Download: HTTP ${resp.statusCode}');
      final total = resp.contentLength ?? 0;
      final part = File('$dest.part');
      final sink = part.openWrite();
      var got = 0;
      final sw = Stopwatch()..start();
      final hasher = AccumulatorSink<Digest>();
      final h = sha256.startChunkedConversion(hasher);
      try {
        await for (final chunk in resp.stream) {
          if (_cancel) throw BuildCancelled();
          sink.add(chunk);
          h.add(chunk);
          got += chunk.length;
          final speed = got / (sw.elapsedMilliseconds / 1000 + .001);
          _p('DietPi-Image laden', total > 0 ? got / total : null,
              '${_mb(got)}${total > 0 ? ' von ${_mb(total)}' : ''} · ${_mb(speed.round())}/s');
        }
      } finally {
        await sink.close();
      }
      h.close();
      final have = hasher.events.single.toString();
      if (want != null && have != want) {
        part.deleteSync();
        throw FatError('Prüfsumme falsch – Download bitte wiederholen');
      }
      _log(want != null ? 'Prüfsumme stimmt (sha256 ${have.substring(0, 16)}…)' : 'Keine Prüfsumme von dietpi.com erhalten');
      if (f.existsSync()) f.deleteSync();
      part.renameSync(dest);
    } finally {
      client.close();
    }
  }

  Future<String> _sha256(File f) async {
    final total = f.lengthSync();
    var n = 0;
    final hasher = AccumulatorSink<Digest>();
    final h = sha256.startChunkedConversion(hasher);
    await for (final c in f.openRead()) {
      h.add(c);
      n += c.length;
      _p('Vorhandenes Image prüfen', n / total, _mb(n));
    }
    h.close();
    return hasher.events.single.toString();
  }

  Future<void> _unxz(String src, String out) async {
    _log('Entpacke ${src.split(Platform.pathSeparator).last}');
    final expected = xzUncompressedSize(src);
    final o = File(out);
    if (o.existsSync()) o.deleteSync();
    final timer = Timer.periodic(const Duration(milliseconds: 400), (_) {
      final n = o.existsSync() ? o.lengthSync() : 0;
      _p('Entpacken', expected > 0 ? (n / expected).clamp(0, 1).toDouble() : null,
          '${_mb(n)}${expected > 0 ? ' von ${_mb(expected)}' : ''}');
    });
    try {
      await unxzFile(src, out);
    } finally {
      timer.cancel();
    }
  }
}

/// Entpackt [src] (.xz) nach [out] in einem eigenen Isolate.
///
/// Top-Level, damit der Isolate-Closure nur die beiden Pfade einfängt – ein
/// Closure in einer Methode nähme `this` samt Callbacks, Timer und Completer
/// mit, und Dart verweigert das Senden („object is unsendable“).
Future<void> unxzFile(String src, String out) => Isolate.run(() => _decodeXz(src, out));

void _decodeXz(String src, String out) {
  final input = InputFileStream(src);
  final output = OutputFileStream(out);
  try {
    final ok = XZDecoder().decodeStream(input, output, verify: true);
    if (!ok) throw FatError('xz: Image beschädigt');
  } finally {
    input.closeSync();
    output.closeSync();
  }
}

/// Größe nach dem Entpacken aus dem xz-Index (0 = unbekannt).
int xzUncompressedSize(String path) {
  try {
    final f = File(path).openSync();
    try {
      final len = f.lengthSync();
      f.setPositionSync(len - 12);
      final foot = f.readSync(12);
      if (foot[10] != 0x59 || foot[11] != 0x5A) return 0; // "YZ"
      final backward = ((foot[4] | foot[5] << 8 | foot[6] << 16 | foot[7] << 24) + 1) * 4;
      f.setPositionSync(len - 12 - backward);
      final idx = f.readSync(backward);
      var p = 1; // Index-Indikator 0x00
      int vli() {
        var v = 0, s = 0;
        while (true) {
          final b = idx[p++];
          v |= (b & 0x7f) << s;
          if (b & 0x80 == 0) return v;
          s += 7;
        }
      }

      final n = vli();
      var total = 0;
      for (var i = 0; i < n; i++) {
        vli();
        total += vli();
      }
      return total;
    } finally {
      f.closeSync();
    }
  } catch (_) {
    return 0;
  }
}

class PatchResult {
  PatchResult(this.partition, this.files);
  final String partition;
  final List<String> files;
}

/// Sucht die FAT-Partition mit dietpi.txt (DIETPISETUP bei den meisten Boards,
/// die Boot-Partition beim Raspberry Pi) und schreibt die Einstellungen hinein.
PatchResult patchImage(String path, BuildConfig cfg, String template, {Log? log}) {
  final f = File(path).openSync(mode: FileMode.append);
  try {
    final parts = readPartitions(f);
    FatVolume? vol;
    Partition? part;
    for (final p in parts) {
      final v = FatVolume.tryOpen(f, p.start);
      if (v == null) continue;
      if (v.label.toUpperCase() == 'DIETPISETUP' || v.find('dietpi.txt') != null) {
        vol = v;
        part = p;
        if (v.label.toUpperCase() == 'DIETPISETUP') break;
      }
    }
    if (vol == null || part == null) {
      throw FatError('Keine FAT-Partition mit dietpi.txt gefunden – ist das ein DietPi-Image? '
          '(${parts.join(', ')})');
    }
    final where = '${vol.type} "${vol.label}" (Partition ${part.index})';
    log?.call('Konfiguration auf $where, ${vol.freeBytes ~/ 1024} KiB frei');
    final files = <String>[];
    String text(String n) => utf8.decode(vol!.readFile(n) ?? const [], allowMalformed: true);
    void put(String n, String s) {
      vol!.writeFile(n, utf8.encode(s));
      files.add(n);
      log?.call('  ✓ $n');
    }

    put('dietpi.txt', patchDietpiTxt(text('dietpi.txt'), cfg));
    if (cfg.wifiSsid.isNotEmpty) put('dietpi-wifi.txt', patchWifiTxt(text('dietpi-wifi.txt'), cfg));
    final b = cfg.boardInfo;
    final gpio = cfg.modemInfo.link == Link.gpio;
    if (vol.find('config.txt') != null && b.isRpi && gpio) {
      put('config.txt', patchConfigTxt(text('config.txt'), b));
    }
    if (vol.find('cmdline.txt') != null && b.isRpi && gpio) {
      put('cmdline.txt', patchCmdline(text('cmdline.txt')));
    }
    put('Automation_Custom_Script.sh', customScript(template, cfg));

    // Gegenprobe: alles noch einmal lesen
    final again = FatVolume.tryOpen(f, part.start)!;
    for (final n in files) {
      if (again.readFile(n) == null) throw FatError('$n nach dem Schreiben nicht lesbar');
    }
    if (!text('dietpi.txt').contains('AUTO_SETUP_NET_HOSTNAME=${cfg.hostname}')) {
      throw FatError('dietpi.txt wurde nicht übernommen');
    }
    return PatchResult(where, files);
  } finally {
    f.closeSync();
  }
}
