// N8 Image-Builder – Partitionstabelle (MBR/GPT) und FAT12/16/32 lesen und
// schreiben, direkt in der Image-Datei. Kein Einhängen, keine Root- oder
// Administratorrechte, läuft gleich auf Linux, Windows und macOS.
//
// Unterstützt: Dateien im Wurzelverzeichnis lesen, ersetzen und neu anlegen
// (mit langen Dateinamen, VFAT-LFN). Mehr braucht die Vorkonfiguration von
// DietPi nicht (dietpi.txt, dietpi-wifi.txt, config.txt, cmdline.txt,
// Automation_Custom_Script.sh).
import 'dart:io';
import 'dart:typed_data';

class FatError implements Exception {
  FatError(this.message);
  final String message;
  @override
  String toString() => message;
}

class Partition {
  Partition(this.index, this.start, this.sectors, this.type);
  final int index; // 1-basiert
  final int start; // Byte-Offset
  final int sectors;
  final String type; // MBR-Typ als Hex oder GPT-GUID
  int get size => sectors * 512;
  @override
  String toString() => 'p$index @${start ~/ 512} (${size ~/ 1048576} MiB, $type)';
}

int _u16(Uint8List b, int o) => b[o] | (b[o + 1] << 8);
int _u32(Uint8List b, int o) => b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24);
int _u64(Uint8List b, int o) => _u32(b, o) + (_u32(b, o + 4) << 32);
void _w16(Uint8List b, int o, int v) {
  b[o] = v & 0xff;
  b[o + 1] = (v >> 8) & 0xff;
}

void _w32(Uint8List b, int o, int v) {
  for (var i = 0; i < 4; i++) {
    b[o + i] = (v >> (8 * i)) & 0xff;
  }
}

Uint8List _read(RandomAccessFile f, int pos, int len) {
  f.setPositionSync(pos);
  final d = f.readSync(len);
  if (d.length != len) throw FatError('Image zu kurz (Offset $pos)');
  return d;
}

String _guid(Uint8List b, int o) {
  String h(int i) => b[o + i].toRadixString(16).padLeft(2, '0');
  return [
    [3, 2, 1, 0].map(h).join(),
    [5, 4].map(h).join(),
    [7, 6].map(h).join(),
    [8, 9].map(h).join(),
    [10, 11, 12, 13, 14, 15].map(h).join()
  ].join('-').toUpperCase();
}

/// Partitionen aus MBR oder GPT (512-Byte-Sektoren, wie alle SD-Images).
List<Partition> readPartitions(RandomAccessFile f) {
  final mbr = _read(f, 0, 512);
  if (mbr[510] != 0x55 || mbr[511] != 0xAA) throw FatError('Keine Partitionstabelle im Image');
  final parts = <Partition>[];
  var gpt = false;
  for (var i = 0; i < 4; i++) {
    final e = 446 + i * 16;
    final type = mbr[e + 4];
    if (type == 0) continue;
    if (type == 0xEE) {
      gpt = true;
      break;
    }
    parts.add(Partition(i + 1, _u32(mbr, e + 8) * 512, _u32(mbr, e + 12),
        type.toRadixString(16).padLeft(2, '0')));
  }
  if (!gpt) return parts;
  final h = _read(f, 512, 512);
  if (String.fromCharCodes(h.sublist(0, 8)) != 'EFI PART') throw FatError('GPT-Kopf fehlt');
  final lba = _u64(h, 72), n = _u32(h, 80), size = _u32(h, 84);
  final table = _read(f, lba * 512, n * size);
  for (var i = 0; i < n; i++) {
    final o = i * size;
    if (table.sublist(o, o + 16).every((x) => x == 0)) continue;
    final first = _u64(table, o + 32), last = _u64(table, o + 40);
    parts.add(Partition(i + 1, first * 512, last - first + 1, _guid(table, o)));
  }
  return parts;
}

class FatEntry {
  FatEntry(this.name, this.shortName, this.attr, this.cluster, this.size, this.slot, this.lfnSlots);
  final String name; // lange Name (oder 8.3)
  final String shortName;
  final int attr;
  final int cluster;
  final int size;
  final int slot; // Index des 8.3-Eintrags im Wurzelverzeichnis
  final int lfnSlots;
  bool get isDir => attr & 0x10 != 0;
  bool get isLabel => attr & 0x08 != 0;
}

/// Ein FAT-Dateisystem innerhalb der Image-Datei ab [offset].
class FatVolume {
  FatVolume._(this.f, this.offset, this.bps, this.spc, this.reserved, this.nFats, this.rootEnts,
      this.fatSz, this.totSec, this.rootClus, this.fsInfo, this.bpbLabel) {
    rootDirSectors = (rootEnts * 32 + bps - 1) ~/ bps;
    firstData = reserved + nFats * fatSz + rootDirSectors;
    clusters = (totSec - firstData) ~/ spc;
    bits = clusters < 4085 ? 12 : (clusters < 65525 ? 16 : 32);
  }

  final RandomAccessFile f;
  final int offset, bps, spc, reserved, nFats, rootEnts, fatSz, totSec, rootClus, fsInfo;
  final String bpbLabel;
  late final int rootDirSectors, firstData, clusters, bits;
  Uint8List? _fat;

  int get clusterBytes => bps * spc;
  String get type => 'FAT$bits';

  static FatVolume? tryOpen(RandomAccessFile f, int offset) {
    final b = _read(f, offset, 512);
    if (b[510] != 0x55 || b[511] != 0xAA) return null;
    final bps = _u16(b, 11), spc = b[13];
    if (![512, 1024, 2048, 4096].contains(bps) || spc == 0 || (spc & (spc - 1)) != 0) return null;
    final reserved = _u16(b, 14), nFats = b[16], rootEnts = _u16(b, 17);
    final tot16 = _u16(b, 19), fat16 = _u16(b, 22);
    if (nFats == 0 || reserved == 0) return null;
    final fatSz = fat16 != 0 ? fat16 : _u32(b, 36);
    final tot = tot16 != 0 ? tot16 : _u32(b, 32);
    if (fatSz == 0 || tot == 0) return null;
    final fat32 = fat16 == 0;
    final label = String.fromCharCodes(b.sublist(fat32 ? 71 : 43, fat32 ? 82 : 54)).trim();
    return FatVolume._(f, offset, bps, spc, reserved, nFats, rootEnts, fatSz, tot,
        fat32 ? _u32(b, 44) : 0, fat32 ? _u16(b, 48) : 0, label);
  }

  // ── FAT-Tabelle ───────────────────────────────────────────────────────────
  Uint8List get fat => _fat ??= _read(f, offset + reserved * bps, fatSz * bps);

  int getEntry(int c) {
    switch (bits) {
      case 12:
        final o = c + (c >> 1);
        final v = fat[o] | (fat[o + 1] << 8);
        return c.isOdd ? v >> 4 : v & 0xfff;
      case 16:
        return _u16(fat, c * 2);
      default:
        return _u32(fat, c * 4) & 0x0fffffff;
    }
  }

  void setEntry(int c, int v) {
    switch (bits) {
      case 12:
        final o = c + (c >> 1);
        if (c.isOdd) {
          fat[o] = (fat[o] & 0x0f) | ((v << 4) & 0xf0);
          fat[o + 1] = (v >> 4) & 0xff;
        } else {
          fat[o] = v & 0xff;
          fat[o + 1] = (fat[o + 1] & 0xf0) | ((v >> 8) & 0x0f);
        }
      case 16:
        _w16(fat, c * 2, v);
      default:
        _w32(fat, c * 4, (_u32(fat, c * 4) & 0xf0000000) | (v & 0x0fffffff));
    }
  }

  int get eoc => bits == 12 ? 0xfff : (bits == 16 ? 0xffff : 0x0fffffff);
  bool isEnd(int v) => v >= (bits == 12 ? 0xff8 : (bits == 16 ? 0xfff8 : 0x0ffffff8));

  List<int> chain(int start) {
    final out = <int>[];
    var c = start;
    while (c >= 2 && c < clusters + 2 && !isEnd(c)) {
      if (out.length > clusters) throw FatError('Kaputte Cluster-Kette');
      out.add(c);
      c = getEntry(c);
      if (c == 0) break;
    }
    return out;
  }

  void freeChain(int start) {
    for (final c in chain(start)) {
      setEntry(c, 0);
    }
  }

  List<int> allocate(int n) {
    final out = <int>[];
    for (var c = 2; c < clusters + 2 && out.length < n; c++) {
      if (getEntry(c) == 0) out.add(c);
    }
    if (out.length < n) throw FatError('Partition voll ($type, ${freeBytes ~/ 1024} KiB frei)');
    for (var i = 0; i < out.length; i++) {
      setEntry(out[i], i + 1 < out.length ? out[i + 1] : eoc);
    }
    return out;
  }

  int get freeBytes {
    var n = 0;
    for (var c = 2; c < clusters + 2; c++) {
      if (getEntry(c) == 0) n++;
    }
    return n * clusterBytes;
  }

  int clusterPos(int c) => offset + (firstData + (c - 2) * spc) * bps;

  void _flushFat() {
    for (var i = 0; i < nFats; i++) {
      f.setPositionSync(offset + (reserved + i * fatSz) * bps);
      f.writeFromSync(fat);
    }
    if (bits == 32 && fsInfo != 0 && fsInfo != 0xffff) {
      // freie Cluster: "unbekannt", das Betriebssystem zählt neu
      final p = offset + fsInfo * bps;
      final fi = _read(f, p, 512);
      if (_u32(fi, 0) == 0x41615252) {
        _w32(fi, 488, 0xffffffff);
        _w32(fi, 492, 0xffffffff);
        f.setPositionSync(p);
        f.writeFromSync(fi);
      }
    }
  }

  // ── Wurzelverzeichnis ─────────────────────────────────────────────────────
  List<int> get _rootClusters => bits == 32 ? chain(rootClus) : const [];

  Uint8List _readRoot() {
    if (bits != 32) return _read(f, offset + (reserved + nFats * fatSz) * bps, rootEnts * 32);
    final bb = BytesBuilder();
    for (final c in _rootClusters) {
      bb.add(_read(f, clusterPos(c), clusterBytes));
    }
    return bb.toBytes();
  }

  void _writeRoot(Uint8List d) {
    if (bits != 32) {
      f.setPositionSync(offset + (reserved + nFats * fatSz) * bps);
      f.writeFromSync(d);
      return;
    }
    var cl = _rootClusters;
    final need = (d.length + clusterBytes - 1) ~/ clusterBytes;
    if (need > cl.length) {
      final add = allocate(need - cl.length);
      setEntry(cl.last, add.first);
      for (final c in add) {
        f.setPositionSync(clusterPos(c));
        f.writeFromSync(Uint8List(clusterBytes));
      }
      cl = [...cl, ...add];
    }
    for (var i = 0; i < need; i++) {
      f.setPositionSync(clusterPos(cl[i]));
      final end = (i + 1) * clusterBytes;
      f.writeFromSync(d.sublist(i * clusterBytes, end > d.length ? d.length : end));
    }
  }

  List<FatEntry> list() {
    final d = _readRoot();
    final out = <FatEntry>[];
    final lfn = <int, String>{};
    var lfnCount = 0;
    for (var i = 0; i * 32 < d.length; i++) {
      final o = i * 32;
      if (d[o] == 0) break;
      if (d[o] == 0xE5) {
        lfn.clear();
        lfnCount = 0;
        continue;
      }
      final attr = d[o + 11];
      if (attr == 0x0f) {
        final seq = d[o] & 0x1f;
        final cs = <int>[];
        for (final p in [1, 3, 5, 7, 9, 14, 16, 18, 20, 22, 24, 28, 30]) {
          cs.add(_u16(d, o + p));
        }
        final end = cs.indexWhere((x) => x == 0 || x == 0xffff);
        lfn[seq] = String.fromCharCodes(end < 0 ? cs : cs.sublist(0, end));
        lfnCount++;
        continue;
      }
      final base = String.fromCharCodes(d.sublist(o, o + 8)).trimRight();
      final ext = String.fromCharCodes(d.sublist(o + 8, o + 11)).trimRight();
      final nt = d[o + 12];
      final b = nt & 0x08 != 0 ? base.toLowerCase() : base;
      final e = nt & 0x10 != 0 ? ext.toLowerCase() : ext;
      final short = ext.isEmpty ? b : '$b.$e';
      var name = short;
      if (lfn.isNotEmpty) {
        final keys = lfn.keys.toList()..sort();
        name = keys.map((k) => lfn[k]).join();
      }
      final cluster = _u16(d, o + 26) | (bits == 32 ? _u16(d, o + 20) << 16 : 0);
      out.add(FatEntry(name, short, attr, cluster, _u32(d, o + 28), i, lfnCount));
      lfn.clear();
      lfnCount = 0;
    }
    return out;
  }

  String get label {
    final l = list().where((e) => e.isLabel && e.attr != 0x0f);
    if (l.isNotEmpty) {
      final d = _readRoot();
      final o = l.first.slot * 32;
      return String.fromCharCodes(d.sublist(o, o + 11)).trim();
    }
    return bpbLabel == 'NO NAME' ? '' : bpbLabel;
  }

  FatEntry? find(String name) {
    final n = name.toLowerCase();
    for (final e in list()) {
      if (e.isLabel) continue;
      if (e.name.toLowerCase() == n || e.shortName.toLowerCase() == n) return e;
    }
    return null;
  }

  Uint8List? readFile(String name) {
    final e = find(name);
    if (e == null || e.isDir) return null;
    final bb = BytesBuilder();
    var left = e.size;
    for (final c in chain(e.cluster)) {
      final n = left < clusterBytes ? left : clusterBytes;
      bb.add(_read(f, clusterPos(c), n));
      left -= n;
      if (left <= 0) break;
    }
    return bb.toBytes();
  }

  /// Datei im Wurzelverzeichnis anlegen oder ersetzen; Zeitstempel = jetzt
  /// (DietPi übernimmt Dateien der DIETPISETUP-Partition nur, wenn sie neuer sind).
  void writeFile(String name, List<int> data, {DateTime? time}) {
    final t = time ?? DateTime.now();
    final old = find(name);
    if (old != null && old.isDir) throw FatError('$name ist ein Ordner');
    if (old != null && old.cluster >= 2) freeChain(old.cluster);
    final n = (data.length + clusterBytes - 1) ~/ clusterBytes;
    final cl = n == 0 ? <int>[] : allocate(n);
    for (var i = 0; i < cl.length; i++) {
      final buf = Uint8List(clusterBytes);
      final end = (i + 1) * clusterBytes;
      buf.setRange(0, (end > data.length ? data.length : end) - i * clusterBytes, data, i * clusterBytes);
      f.setPositionSync(clusterPos(cl[i]));
      f.writeFromSync(buf);
    }
    final first = cl.isEmpty ? 0 : cl.first;
    var root = _readRoot();
    int slot;
    if (old != null) {
      slot = old.slot;
    } else {
      final entries = _makeEntries(name, root);
      final need = entries.length ~/ 32;
      var start = _freeRun(root, need);
      if (start < 0) {
        if (bits != 32) throw FatError('Wurzelverzeichnis voll');
        final grown = Uint8List(root.length + clusterBytes)..setRange(0, root.length, root);
        root = grown;
        start = _freeRun(root, need);
      }
      root.setRange(start * 32, start * 32 + entries.length, entries);
      slot = start + need - 1;
    }
    final o = slot * 32;
    root[o + 11] = 0x20; // Archiv
    final time16 = (t.hour << 11) | (t.minute << 5) | (t.second ~/ 2);
    final date16 = (((t.year - 1980).clamp(0, 127)) << 9) | (t.month << 5) | t.day;
    _w16(root, o + 14, time16);
    _w16(root, o + 16, date16);
    _w16(root, o + 18, date16);
    _w16(root, o + 22, time16);
    _w16(root, o + 24, date16);
    _w16(root, o + 20, bits == 32 ? (first >> 16) & 0xffff : 0);
    _w16(root, o + 26, first & 0xffff);
    _w32(root, o + 28, data.length);
    _writeRoot(root);
    _flushFat();
  }

  int _freeRun(Uint8List root, int need) {
    var run = 0;
    for (var i = 0; i * 32 < root.length; i++) {
      final b = root[i * 32];
      if (b == 0 || b == 0xE5) {
        run++;
        if (run == need) return i - need + 1;
      } else {
        run = 0;
      }
    }
    return -1;
  }

  static const _bad = r'"*+,/:;<=>?[\]|';

  /// 8.3-Eintrag (+ LFN-Einträge davor, falls nötig) für einen neuen Namen.
  Uint8List _makeEntries(String name, Uint8List root) {
    final dot = name.lastIndexOf('.');
    final base = dot > 0 ? name.substring(0, dot) : name;
    final ext = dot > 0 ? name.substring(dot + 1) : '';
    bool plain(String s) => s.runes.every((r) => r > 0x20 && r < 0x7f && !_bad.contains(String.fromCharCode(r)) && r != 0x2e);
    bool oneCase(String s) => s == s.toUpperCase() || s == s.toLowerCase();
    final fits = base.isNotEmpty && base.length <= 8 && ext.length <= 3 && plain(base) && plain(ext) &&
        oneCase(base) && oneCase(ext);
    final sfn = Uint8List(32);
    if (fits) {
      final s = base.toUpperCase().padRight(8) + ext.toUpperCase().padRight(3);
      sfn.setRange(0, 11, s.codeUnits);
      sfn[12] = (base != base.toUpperCase() ? 0x08 : 0) | (ext.isNotEmpty && ext != ext.toUpperCase() ? 0x10 : 0);
      return sfn;
    }
    String clean(String s) => s.toUpperCase().runes.map((r) {
          final c = String.fromCharCode(r);
          if (r == 0x20 || r == 0x2e) return '';
          return (r < 0x20 || r > 0x7e || _bad.contains(c)) ? '_' : c;
        }).join();
    final b = clean(base), e = clean(ext);
    final existing = list().map((x) => x.shortName.toUpperCase()).toSet();
    var k = 1;
    String short;
    do {
      final tail = '~$k';
      final bb = b.length > 8 - tail.length ? b.substring(0, 8 - tail.length) : b;
      short = '$bb$tail'.padRight(8) + (e.length > 3 ? e.substring(0, 3) : e).padRight(3);
      k++;
    } while (existing.contains(short.substring(0, 8).trim() + (e.isEmpty ? '' : '.${short.substring(8).trim()}')));
    sfn.setRange(0, 11, short.codeUnits);
    var sum = 0;
    for (var i = 0; i < 11; i++) {
      sum = (((sum & 1) << 7) + (sum >> 1) + sfn[i]) & 0xff;
    }
    final units = name.codeUnits;
    final count = (units.length + 12) ~/ 13;
    final out = Uint8List(32 * (count + 1));
    for (var n = 1; n <= count; n++) {
      final o = (count - n) * 32;
      out[o] = n | (n == count ? 0x40 : 0);
      out[o + 11] = 0x0f;
      out[o + 13] = sum;
      final pos = [1, 3, 5, 7, 9, 14, 16, 18, 20, 22, 24, 28, 30];
      for (var j = 0; j < 13; j++) {
        final idx = (n - 1) * 13 + j;
        final v = idx < units.length ? units[idx] : (idx == units.length ? 0 : 0xffff);
        _w16(out, o + pos[j], v);
      }
    }
    out.setRange(count * 32, count * 32 + 32, sfn);
    return out;
  }
}
