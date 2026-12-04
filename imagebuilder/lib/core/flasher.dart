// N8 Image-Builder – das fertige Image direkt auf eine SD-Karte (oder einen USB-Stick) schreiben und prüfen.
//
// Laufwerke suchen geht ohne Admin-Rechte (lsblk, diskutil, Get-Disk). Zum Schreiben erzeugt die App ein kleines
// Skript und startet es mit Admin-Rechten (Linux: pkexec, macOS: Passwortabfrage über osascript, Windows: UAC).
// Das Skript meldet seinen Fortschritt in eine Statusdatei, die App liest sie alle halbe Sekunde:
//
//   W <bytes>   geschrieben          V <bytes>   geprüft (zurückgelesen und verglichen)
//   OK          fertig               ERR <text>  Fehler          CANCEL  abgebrochen
//
// Abbrechen: die App legt <status>.cancel an, das Skript hört nach dem aktuellen Block (64 MiB) auf.
// Nur Wechseldatenträger (USB, SD/MMC, als entfernbar gemeldet) werden angeboten – nie das Systemlaufwerk.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

/// Ein beschreibbares Laufwerk.
class Drive {
  Drive({required this.device, required this.name, required this.size, this.bus = '', this.mounts = const []});

  /// Linux /dev/sdX bzw. /dev/mmcblkN, macOS /dev/diskN, Windows die Nummer der Festplatte (PhysicalDriveN).
  final String device;
  final String name;
  final int size;
  final String bus;
  final List<String> mounts;

  String get sizeText => fmtSize(size);
  String get label => '${name.isEmpty ? 'Laufwerk' : name} · $sizeText${bus.isEmpty ? '' : ' · $bus'}';
  @override
  String toString() => '$device ($label)';
}

String fmtSize(int b) {
  if (b >= 1000 * 1000 * 1000) return '${(b / 1e9).toStringAsFixed(b >= 100e9 ? 0 : 1)} GB';
  return '${(b / 1e6).toStringAsFixed(0)} MB';
}

/// Mountpunkte, die nie auf einem Wechseldatenträger liegen dürfen – sonst ist es das laufende System.
const _systemMounts = {'/', '/boot', '/boot/efi', '/boot/firmware', '/usr', '/var', '/home', '[SWAP]'};

bool _truthy(Object? v) => v == true || v == 1 || v == '1' || v == 'true';

// ── Laufwerke suchen ────────────────────────────────────────────────────────────────────────────
/// Linux: `lsblk -J -b -o NAME,PATH,SIZE,RM,HOTPLUG,TRAN,VENDOR,MODEL,TYPE,MOUNTPOINT`
List<Drive> parseLsblk(String json) {
  final out = <Drive>[];
  final devs = (jsonDecode(json) as Map<String, dynamic>)['blockdevices'] as List? ?? const [];
  void mounts(Map<String, dynamic> d, List<String> acc) {
    for (final k in ['mountpoint', 'mountpoints']) {
      final m = d[k];
      if (m is String && m.isNotEmpty) acc.add(m);
      if (m is List) acc.addAll(m.whereType<String>().where((s) => s.isNotEmpty));
    }
    for (final c in (d['children'] as List? ?? const [])) {
      mounts(c as Map<String, dynamic>, acc);
    }
  }

  for (final raw in devs) {
    final d = raw as Map<String, dynamic>;
    if (d['type'] != 'disk') continue;
    final size = int.tryParse('${d['size']}') ?? 0;
    final tran = '${d['tran'] ?? ''}'.toLowerCase();
    final name = '${d['name'] ?? ''}';
    final removable = _truthy(d['rm']) || _truthy(d['hotplug']) || tran == 'usb' || tran == 'mmc' || name.startsWith('mmcblk');
    if (!removable || size <= 0 || name.startsWith('loop') || name.startsWith('zram') || name.startsWith('sr')) continue;
    final m = <String>[];
    mounts(d, m);
    if (m.any(_systemMounts.contains)) continue;
    final model = [d['vendor'], d['model']].where((s) => s != null && '$s'.trim().isNotEmpty).map((s) => '$s'.trim()).join(' ');
    out.add(Drive(
      device: '${d['path'] ?? '/dev/$name'}',
      name: model.isEmpty ? (name.startsWith('mmcblk') ? 'SD-Karte' : name) : model,
      size: size,
      bus: tran == 'mmc' || name.startsWith('mmcblk') ? 'SD' : tran.toUpperCase(),
      mounts: m,
    ));
  }
  return out;
}

/// macOS: Wert eines Schlüssels aus einem plist (diskutil … -plist).
String? plistValue(String xml, String key) {
  final m = RegExp('<key>${RegExp.escape(key)}</key>\\s*<(string|integer|true|false)\\s*/?>([^<]*)').firstMatch(xml);
  if (m == null) return null;
  if (m.group(1) == 'true' || m.group(1) == 'false') return m.group(1);
  return m.group(2);
}

/// macOS: `diskutil list -plist external physical` → WholeDisks.
List<String> parseWholeDisks(String xml) {
  final m = RegExp(r'<key>WholeDisks</key>\s*<array>(.*?)</array>', dotAll: true).firstMatch(xml);
  if (m == null) return const [];
  return RegExp(r'<string>([^<]+)</string>').allMatches(m.group(1)!).map((x) => x.group(1)!).toList();
}

/// macOS: `diskutil info -plist diskN` → Drive (null = intern oder virtuell).
Drive? parseDiskutilInfo(String disk, String xml) {
  if (plistValue(xml, 'Internal') == 'true' && plistValue(xml, 'RemovableMedia') != 'true') return null;
  if (plistValue(xml, 'VirtualOrPhysical') == 'Virtual') return null;
  final size = int.tryParse(plistValue(xml, 'TotalSize') ?? plistValue(xml, 'Size') ?? '') ?? 0;
  if (size <= 0) return null;
  return Drive(
    device: '/dev/$disk',
    name: (plistValue(xml, 'MediaName') ?? plistValue(xml, 'IORegistryEntryName') ?? disk).trim(),
    size: size,
    bus: plistValue(xml, 'BusProtocol') ?? '',
  );
}

/// Windows: `Get-Disk | … | ConvertTo-Json` (ein Objekt oder eine Liste).
List<Drive> parseGetDisk(String json) {
  if (json.trim().isEmpty) return const [];
  final v = jsonDecode(json);
  final list = v is List ? v : [v];
  final out = <Drive>[];
  for (final raw in list) {
    final d = raw as Map<String, dynamic>;
    if (_truthy(d['IsBoot']) || _truthy(d['IsSystem'])) continue;
    final size = int.tryParse('${d['Size']}') ?? 0;
    if (size <= 0) continue;
    out.add(Drive(
        device: '${d['Number']}',
        name: '${d['FriendlyName'] ?? 'Laufwerk'}'.trim(),
        size: size,
        bus: '${d['BusType'] ?? ''}'));
  }
  return out;
}

const _winList = r"""Get-Disk | Where-Object { ([string]$_.BusType -in 'USB','SD','MMC','7','12','13') -and -not $_.IsBoot -and -not $_.IsSystem } | Select-Object Number,FriendlyName,Size,@{n='BusType';e={[string]$_.BusType}},IsBoot,IsSystem | ConvertTo-Json -Compress""";

/// PowerShell-Befehl ohne Ärger mit Anführungszeichen übergeben (-EncodedCommand = Base64 von UTF-16LE).
List<String> psArgs(String command) {
  final u16 = <int>[];
  for (final c in command.codeUnits) {
    u16..add(c & 0xff)..add(c >> 8);
  }
  return ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', base64.encode(u16)];
}

/// Wechseldatenträger dieses Rechners.
Future<List<Drive>> listDrives() async {
  if (Platform.isLinux) {
    final r = await Process.run('lsblk', ['-J', '-b', '-o', 'NAME,PATH,SIZE,RM,HOTPLUG,TRAN,VENDOR,MODEL,TYPE,MOUNTPOINT']);
    if (r.exitCode != 0) throw ProcessException('lsblk', const [], '${r.stderr}', r.exitCode);
    return parseLsblk('${r.stdout}');
  }
  if (Platform.isMacOS) {
    final r = await Process.run('diskutil', ['list', '-plist', 'external', 'physical']);
    final out = <Drive>[];
    for (final disk in parseWholeDisks('${r.stdout}')) {
      final i = await Process.run('diskutil', ['info', '-plist', disk]);
      final d = parseDiskutilInfo(disk, '${i.stdout}');
      if (d != null) out.add(d);
    }
    return out;
  }
  if (Platform.isWindows) {
    final r = await Process.run('powershell', psArgs(_winList));
    if (r.exitCode != 0) throw ProcessException('powershell Get-Disk', const [], '${r.stderr}', r.exitCode);
    return parseGetDisk('${r.stdout}');
  }
  return const [];
}

// ── Schreib-Skripte ─────────────────────────────────────────────────────────────────────────────
String _sq(String s) => "'${s.replaceAll("'", r"'\''")}'";

/// Bash-Skript für Linux und macOS (bash 3.2 genügt). [rawDevice] = Ziel zum Schreiben (macOS /dev/rdiskN – schneller),
/// [device] = zum Aushängen und Zurücklesen.
String posixScript({
  required String image,
  required String device,
  required String rawDevice,
  required String status,
  required bool mac,
  bool verify = true,
}) =>
    '''#!/bin/bash
# N8 Image-Builder: Image auf Laufwerk schreiben und prüfen (läuft mit Admin-Rechten)
IMG=${_sq(image)}; DEV=${_sq(device)}; RAW=${_sq(rawDevice)}; ST=${_sq(status)}; VERIFY=${verify ? 1 : 0}
BS=4194304; N=16; CH=\$((BS * N))
st() { echo "\$*" > "\$ST.tmp" && mv -f "\$ST.tmp" "\$ST"; chmod 666 "\$ST" 2>/dev/null; }
die() { st "ERR \$*"; exit 1; }
[ -f "\$IMG" ] || die "Image nicht gefunden: \$IMG"
[ -e "\$DEV" ] || die "Laufwerk nicht gefunden: \$DEV"
SIZE=\$(wc -c < "\$IMG" | tr -d ' ')
st "W 0"
${mac ? 'diskutil unmountDisk force "\$DEV" >/dev/null 2>&1 || die "Laufwerk ließ sich nicht aushängen (diskutil unmountDisk)"' : '''for p in \$(lsblk -ln -o PATH "\$DEV" 2>/dev/null | tac); do umount "\$p" 2>/dev/null || umount -l "\$p" 2>/dev/null; done
if lsblk -ln -o MOUNTPOINT "\$DEV" 2>/dev/null | grep -q .; then die "Laufwerk ist noch eingehängt – bitte im Dateimanager auswerfen"; fi'''}
i=0; DONE=0
while [ \$DONE -lt \$SIZE ]; do
  [ -f "\$ST.cancel" ] && { st "CANCEL"; exit 2; }
  dd if="\$IMG" of="\$RAW" bs=\$BS skip=\$((i * N)) seek=\$((i * N)) count=\$N conv=notrunc${mac ? '' : ',fsync'} 2>"\$ST.dd" || die "Schreiben fehlgeschlagen: \$(tail -1 "\$ST.dd")"
  i=\$((i + 1)); DONE=\$((i * CH)); [ \$DONE -gt \$SIZE ] && DONE=\$SIZE
  st "W \$DONE"
done
sync
${mac ? '' : 'blockdev --flushbufs "\$DEV" 2>/dev/null; echo 1 > /proc/sys/vm/drop_caches 2>/dev/null'}
if [ \$VERIFY = 1 ]; then
  DIRECT=""${mac ? '' : '; [ -b "\$RAW" ] && DIRECT="iflag=direct"'}
  i=0; OFF=0
  while [ \$OFF -lt \$SIZE ]; do
    [ -f "\$ST.cancel" ] && { st "CANCEL"; exit 2; }
    LEN=\$CH; [ \$((OFF + LEN)) -gt \$SIZE ] && LEN=\$((SIZE - OFF))
    A=\$(dd if="\$IMG" bs=\$BS skip=\$((i * N)) count=\$N 2>/dev/null | cksum)
    B=\$(dd if="\$RAW" bs=\$BS skip=\$((i * N)) count=\$N \$DIRECT 2>/dev/null | head -c \$LEN | cksum)
    [ "\$A" = "\$B" ] || die "Prüfung fehlgeschlagen bei \$((OFF / 1048576)) MiB – Karte defekt oder gefälscht? Bitte eine andere Karte nehmen"
    i=\$((i + 1)); OFF=\$((OFF + LEN)); st "V \$OFF"
  done
fi
rm -f "\$ST.dd"
${mac ? 'diskutil eject "\$DEV" >/dev/null 2>&1' : 'command -v partprobe >/dev/null 2>&1 && partprobe "\$DEV" 2>/dev/null'}
st "OK"
exit 0
''';

/// PowerShell-Skript für Windows (Windows PowerShell 5.1): Partitionen entfernen, damit Windows das Laufwerk freigibt,
/// dann roh auf \\.\PhysicalDriveN schreiben (C#-Hilfsklasse, CreateFile) und zurücklesen.
String windowsScript({required String image, required int disk, required String status, bool verify = true}) {
  String q(String s) => "'${s.replaceAll("'", "''")}'";
  return '''# N8 Image-Builder: Image auf Laufwerk schreiben und prüfen (läuft mit Admin-Rechten)
\$ErrorActionPreference = 'Stop'
\$img = ${q(image)}; \$disk = $disk; \$st = ${q(status)}; \$verify = \$${verify ? 'true' : 'false'}
function St(\$s) { [IO.File]::WriteAllText(\$st, \$s) }
try {
  \$d = Get-Disk -Number \$disk
  if (\$d.IsBoot -or \$d.IsSystem) { throw 'Das ist das Systemlaufwerk – Abbruch.' }
  if ([string]\$d.BusType -notin 'USB','SD','MMC','7','12','13') { throw "Kein Wechseldatenträger (\$(\$d.BusType)) – Abbruch." }
  St 'W 0'
  if (\$d.PartitionStyle -ne 'RAW') { Clear-Disk -Number \$disk -RemoveData -RemoveOEM -Confirm:\$false }
  Update-Disk -Number \$disk -ErrorAction SilentlyContinue
  Add-Type -TypeDefinition @'
using System; using System.IO; using System.Runtime.InteropServices; using Microsoft.Win32.SafeHandles;
public static class N8Flash {
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern SafeFileHandle CreateFile(string name, uint access, uint share, IntPtr sec, uint disp, uint flags, IntPtr tmpl);
  static void St(string p, string s) { File.WriteAllText(p, s); }
  public static void Run(string img, int disk, string st, bool verify) {
    const int BS = 4 * 1024 * 1024;
    var h = CreateFile(@"\\\\.\\PhysicalDrive" + disk, 0xC0000000, 3, IntPtr.Zero, 3, 0x80000000, IntPtr.Zero);
    if (h.IsInvalid) throw new IOException("Laufwerk lässt sich nicht öffnen (Fehler " + Marshal.GetLastWin32Error() + ")");
    using (var dev = new FileStream(h, FileAccess.ReadWrite, 4096))
    using (var src = new FileStream(img, FileMode.Open, FileAccess.Read, FileShare.Read, BS)) {
      long size = src.Length, done = 0; var buf = new byte[BS];
      while (done < size) {
        if (File.Exists(st + ".cancel")) { St(st, "CANCEL"); return; }
        int n = 0, r; while (n < BS && (r = src.Read(buf, n, BS - n)) > 0) n += r;
        int w = (n + 511) / 512 * 512; if (w > n) Array.Clear(buf, n, w - n);
        dev.Write(buf, 0, w); dev.Flush(); done += n; St(st, "W " + done);
      }
      if (verify) {
        dev.Seek(0, SeekOrigin.Begin); src.Seek(0, SeekOrigin.Begin); var b2 = new byte[BS]; done = 0;
        while (done < size) {
          if (File.Exists(st + ".cancel")) { St(st, "CANCEL"); return; }
          int n = 0, r; while (n < BS && (r = src.Read(buf, n, BS - n)) > 0) n += r;
          int w = (n + 511) / 512 * 512, m = 0; while (m < w && (r = dev.Read(b2, m, w - m)) > 0) m += r;
          for (int k = 0; k < n; k++) if (buf[k] != b2[k])
            throw new IOException("Prüfung fehlgeschlagen bei " + ((done + k) / 1048576) + " MiB – Karte defekt oder gefälscht? Bitte eine andere Karte nehmen");
          done += n; St(st, "V " + done);
        }
      }
    }
    St(st, "OK");
  }
}
'@
  [N8Flash]::Run(\$img, \$disk, \$st, \$verify)
} catch {
  St ("ERR " + \$_.Exception.Message)
  exit 1
}
''';
}

// ── Schreiben ───────────────────────────────────────────────────────────────────────────────────
enum FlashPhase { write, verify, done, cancelled, failed }

class FlashStatus {
  FlashStatus(this.phase, this.bytes, [this.message = '']);
  final FlashPhase phase;
  final int bytes;
  final String message;
}

/// Eine Zeile der Statusdatei lesen.
FlashStatus? parseStatus(String s) {
  final t = s.trim();
  if (t.isEmpty) return null;
  if (t == 'OK') return FlashStatus(FlashPhase.done, 0);
  if (t == 'CANCEL') return FlashStatus(FlashPhase.cancelled, 0);
  if (t.startsWith('ERR')) return FlashStatus(FlashPhase.failed, 0, t.substring(3).trim());
  final m = RegExp(r'^([WV]) (\d+)$').firstMatch(t);
  if (m == null) return null;
  return FlashStatus(m.group(1) == 'W' ? FlashPhase.write : FlashPhase.verify, int.parse(m.group(2)!));
}

class FlashError implements Exception {
  FlashError(this.message);
  final String message;
  @override
  String toString() => message;
}

class Flasher {
  Flasher({required this.image, required this.drive, this.verify = true, this.onStatus, this.workDir});
  final String image;
  final Drive drive;
  final bool verify;
  final void Function(FlashStatus s)? onStatus;
  final String? workDir;
  String? _status;

  /// Abbrechen nach dem aktuellen Block.
  void cancel() {
    if (_status != null) File('$_status.cancel').writeAsStringSync('1');
  }

  Future<FlashStatus> run() async {
    final img = File(image);
    if (!img.existsSync()) throw FlashError('Image nicht gefunden: $image');
    final size = img.lengthSync();
    if (size > drive.size) throw FlashError('Das Image (${fmtSize(size)}) ist größer als das Laufwerk (${drive.sizeText}).');
    final dir = Directory(workDir ?? Directory.systemTemp.path).createTempSync('n8ib-flash-');
    final st = '${dir.path}${Platform.pathSeparator}status';
    _status = st;
    File(st).writeAsStringSync('W 0');
    final proc = _start(dir.path, st);
    FlashStatus last = FlashStatus(FlashPhase.write, 0);
    var finished = false;
    void poll() {
      try {
        final s = parseStatus(File(st).readAsStringSync());
        if (s != null) {
          last = s;
          onStatus?.call(s);
        }
      } catch (_) {}
    }

    final timer = Timer.periodic(const Duration(milliseconds: 500), (_) {
      if (!finished) poll();
    });
    late ProcessResult r;
    try {
      r = await proc;
    } finally {
      finished = true;
      timer.cancel();
    }
    poll();
    try {
      dir.deleteSync(recursive: true);
    } catch (_) {}
    if (last.phase == FlashPhase.done || last.phase == FlashPhase.cancelled) return last;
    if (last.phase == FlashPhase.failed) throw FlashError(last.message);
    final err = '${r.stderr}'.trim();
    if (r.exitCode == 126 || r.exitCode == 127 || err.contains('-128') || err.contains('canceled') || err.contains('abgebrochen')) {
      throw FlashError('Keine Admin-Rechte erteilt – das Schreiben wurde nicht gestartet.');
    }
    throw FlashError('Schreiben unterbrochen (Exit ${r.exitCode})${err.isEmpty ? '' : ': $err'}');
  }

  Future<ProcessResult> _start(String dir, String st) async {
    if (Platform.isWindows) {
      final ps = '$dir\\flash.ps1';
      // UTF-8 mit BOM, sonst liest Windows PowerShell 5.1 die Umlaute falsch
      File(ps).writeAsBytesSync([0xEF, 0xBB, 0xBF, ...utf8.encode(windowsScript(image: image, disk: int.parse(drive.device), status: st, verify: verify))]);
      final cmd = "\$p = Start-Process -FilePath powershell -Verb RunAs -WindowStyle Hidden -Wait -PassThru "
          "-ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','\"${ps.replaceAll("'", "''")}\"'; exit \$p.ExitCode";
      return Process.run('powershell', psArgs(cmd));
    }
    final mac = Platform.isMacOS;
    final raw = mac ? drive.device.replaceFirst('/dev/disk', '/dev/rdisk') : drive.device;
    final sh = '$dir/flash.sh';
    File(sh).writeAsStringSync(posixScript(image: image, device: drive.device, rawDevice: raw, status: st, mac: mac, verify: verify));
    if (mac) {
      final inner = '/bin/bash ${_sq(sh)}'.replaceAll(r'\', r'\\').replaceAll('"', r'\"');
      return Process.run('osascript', [
        '-e',
        'do shell script "$inner" with administrator privileges with prompt "N8 Image-Builder möchte das Image auf ${drive.name.replaceAll('"', '')} schreiben."'
      ]);
    }
    final isRoot = (await Process.run('id', ['-u'])).stdout.toString().trim() == '0';
    if (isRoot) return Process.run('bash', [sh]);
    return Process.run('pkexec', ['/bin/bash', sh]);
  }
}
