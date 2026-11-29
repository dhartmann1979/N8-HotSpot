// N8 Image-Builder – Board- und Modem-Liste.
//
// Boards: alle Einplatinenrechner, für die DietPi Images baut
// (Namen wie in DietPis .build/images/dietpi-build), sortiert nach Familie.
// Die Hotspot-Auswahl orientiert sich an WPSD: offiziell unterstützt sind dort
// die Raspberry-Pi-Modelle; die übrigen Boards laufen mit DietPi genauso,
// Modem-Hats brauchen dort aber eine freigeschaltete UART.
//
// Modems: wie die Modem-Auswahl von WPSD / Pi-Star (MMDVM-Boards), mit der
// passenden Voreinstellung von N8-Hotspot und – wo vorhanden – der Variante
// der eigenen Firmware N8-DMR-Modem (firmware/bin/manifest.json).

/// Prozessor-Architektur, wie sie im DietPi-Dateinamen steht.
enum Arch {
  armv6('ARMv6', '32 Bit ARMv6'),
  armv7('ARMv7', '32 Bit ARMv7'),
  armv8('ARMv8', '64 Bit ARMv8'),
  x86_64('x86_64', '64 Bit x86'),
  riscv('RISC-V', '64 Bit RISC-V');

  const Arch(this.tag, this.label);
  final String tag;
  final String label;
}

class Board {
  const Board(this.id, this.name, this.family, this.arch,
      {this.wpsd = false,
      this.piHeader = true,
      this.recommended = false,
      this.note = '',
      this.models = ''});

  /// DietPi-Name, z. B. "RPi234" → DietPi_RPi234-ARMv8-Trixie.img.xz
  final String id;
  final String name;
  final String family;
  final Arch arch;

  /// Von WPSD offiziell unterstützt.
  final bool wpsd;

  /// 40-poliger Pi-kompatibler Stecker (Modem-Hats passen mechanisch).
  final bool piHeader;
  final bool recommended;
  final String note;

  /// Weitere Modelle, die dasselbe Image nutzen.
  final String models;

  bool get isRpi => family == 'Raspberry Pi';
  bool get isRpi5 => id == 'RPi5';

  /// Basisname ohne Debian-Version, z. B. DietPi_RPi234-ARMv8
  String get baseName => 'DietPi_$id-${arch.tag}';

  String fileName(String distro) => '$baseName-$distro.img.xz';

  /// Gerät für ein Modem auf dem GPIO-Stecker.
  String get gpioPort => isRpi ? '/dev/ttyAMA0' : '/dev/ttyS1';
}

const String dietpiImages = 'https://dietpi.com/downloads/images/';

/// Debian-Versionen, neueste zuerst. Trixie ist Debian 13 (stabil).
const List<String> distros = ['Trixie', 'Bookworm'];

const List<String> families = [
  'Raspberry Pi',
  'Orange Pi',
  'NanoPi / FriendlyELEC',
  'Odroid',
  'Radxa / ROCK',
  'Pine64',
  'Weitere',
];

const List<Board> boards = [
  // ── Raspberry Pi (WPSD) ─────────────────────────────────────────────────
  Board('RPi234', 'Raspberry Pi 3 / 4 / Zero 2 W', 'Raspberry Pi', Arch.armv8,
      wpsd: true,
      recommended: true,
      models: 'Pi 2 v1.2, Pi 3 A+/B/B+, Pi 4, Pi 400, CM3/CM4, Zero 2 W',
      note: 'Die übliche Wahl für einen Hotspot. 64 Bit.'),
  Board('RPi5', 'Raspberry Pi 5 / 500', 'Raspberry Pi', Arch.armv8,
      wpsd: true,
      models: 'Pi 5, Pi 500, CM5',
      note: 'Modem auf GPIO 14/15: /dev/ttyAMA0 (uart0 wird eingeschaltet).'),
  Board('RPi2', 'Raspberry Pi 2', 'Raspberry Pi', Arch.armv7,
      wpsd: true, models: 'Pi 2 B, auch Pi 3 / Zero 2 W mit 32 Bit',
      note: '32 Bit für ältere Pi-Modelle.'),
  Board('RPi1', 'Raspberry Pi 1 / Zero / Zero W', 'Raspberry Pi', Arch.armv6,
      wpsd: true,
      models: 'Pi 1 A/A+/B/B+, Zero, Zero W, CM1',
      note: 'Langsam (ARMv6, 512 MB). Läuft, aber ein Zero 2 W ist deutlich besser.'),

  // ── Orange Pi ───────────────────────────────────────────────────────────
  Board('OrangePiZero3', 'Orange Pi Zero 3', 'Orange Pi', Arch.armv8,
      piHeader: false, note: '26-poliger Stecker: Hats nur mit Adapter, USB-Modems gehen direkt.'),
  Board('OrangePiZero2W', 'Orange Pi Zero 2W', 'Orange Pi', Arch.armv8),
  Board('OrangePiZero3W', 'Orange Pi Zero 3W', 'Orange Pi', Arch.armv8),
  Board('OrangePiZero4', 'Orange Pi Zero 4', 'Orange Pi', Arch.armv8),
  Board('OrangePi3B', 'Orange Pi 3B', 'Orange Pi', Arch.armv8),
  Board('OrangePi3LTS', 'Orange Pi 3 LTS', 'Orange Pi', Arch.armv8, piHeader: false),
  Board('OrangePi3', 'Orange Pi 3', 'Orange Pi', Arch.armv8, piHeader: false),
  Board('OrangePi4A', 'Orange Pi 4A', 'Orange Pi', Arch.armv8),
  Board('OrangePi4LTS', 'Orange Pi 4 LTS', 'Orange Pi', Arch.armv8),
  Board('OrangePi4Pro', 'Orange Pi 4 Pro', 'Orange Pi', Arch.armv8),
  Board('OrangePi5', 'Orange Pi 5', 'Orange Pi', Arch.armv8, piHeader: false),
  Board('OrangePi5B', 'Orange Pi 5B', 'Orange Pi', Arch.armv8, piHeader: false),
  Board('OrangePi5Plus', 'Orange Pi 5 Plus', 'Orange Pi', Arch.armv8),
  Board('OrangePi5Pro', 'Orange Pi 5 Pro', 'Orange Pi', Arch.armv8),
  Board('OrangePi5Max', 'Orange Pi 5 Max', 'Orange Pi', Arch.armv8),
  Board('OrangePi5Ultra', 'Orange Pi 5 Ultra', 'Orange Pi', Arch.armv8),
  Board('OrangePiCM5', 'Orange Pi CM5', 'Orange Pi', Arch.armv8),
  Board('OrangePi6', 'Orange Pi 6', 'Orange Pi', Arch.armv8),
  Board('OrangePiRV', 'Orange Pi RV', 'Orange Pi', Arch.riscv),
  Board('OrangePiRV2', 'Orange Pi RV2', 'Orange Pi', Arch.riscv),

  // ── NanoPi / FriendlyELEC ───────────────────────────────────────────────
  Board('NanoPiNEO', 'NanoPi NEO', 'NanoPi / FriendlyELEC', Arch.armv7,
      piHeader: false, note: 'Klein und günstig, für USB-Modems.'),
  Board('NanoPiNEOAir', 'NanoPi NEO Air', 'NanoPi / FriendlyELEC', Arch.armv7, piHeader: false),
  Board('NanoPiNEO2', 'NanoPi NEO2', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiNEO2Black', 'NanoPi NEO2 Black', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiNEOPlus2', 'NanoPi NEO Plus2', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiNEO3', 'NanoPi NEO3', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiNEO4', 'NanoPi NEO4', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiZero2', 'NanoPi Zero2', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiM1', 'NanoPi M1', 'NanoPi / FriendlyELEC', Arch.armv7),
  Board('NanoPiM1Plus', 'NanoPi M1 Plus', 'NanoPi / FriendlyELEC', Arch.armv7),
  Board('NanoPiK1Plus', 'NanoPi K1 Plus', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiK2', 'NanoPi K2', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiM4', 'NanoPi M4', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiM4V2', 'NanoPi M4V2', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiM5', 'NanoPi M5', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiM6', 'NanoPi M6', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPCT4', 'NanoPC-T4', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPCT6', 'NanoPC-T6', 'NanoPi / FriendlyELEC', Arch.armv8),
  Board('NanoPiR1', 'NanoPi R1', 'NanoPi / FriendlyELEC', Arch.armv7, piHeader: false),
  Board('NanoPiR2S', 'NanoPi R2S', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiR3S', 'NanoPi R3S', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiR4S', 'NanoPi R4S', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiR5S', 'NanoPi R5S', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiR5C', 'NanoPi R5C', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiR6S', 'NanoPi R6S', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('NanoPiR6C', 'NanoPi R6C', 'NanoPi / FriendlyELEC', Arch.armv8, piHeader: false),
  Board('ZeroPi', 'ZeroPi', 'NanoPi / FriendlyELEC', Arch.armv7, piHeader: false),

  // ── Odroid ──────────────────────────────────────────────────────────────
  Board('OdroidC4', 'Odroid C4', 'Odroid', Arch.armv8),
  Board('OdroidHC4', 'Odroid HC4', 'Odroid', Arch.armv8, piHeader: false),
  Board('OdroidN2', 'Odroid N2 / N2+', 'Odroid', Arch.armv8),
  Board('OdroidC2', 'Odroid C2', 'Odroid', Arch.armv8),
  Board('OdroidC5', 'Odroid C5', 'Odroid', Arch.armv8),
  Board('OdroidM1', 'Odroid M1', 'Odroid', Arch.armv8),
  Board('OdroidM1S', 'Odroid M1S', 'Odroid', Arch.armv8),
  Board('OdroidM2', 'Odroid M2', 'Odroid', Arch.armv8),
  Board('OdroidXU4', 'Odroid XU4', 'Odroid', Arch.armv7, piHeader: false),
  Board('OdroidC1', 'Odroid C1 / C1+', 'Odroid', Arch.armv7),

  // ── Radxa / ROCK ────────────────────────────────────────────────────────
  Board('RadxaZERO3', 'Radxa ZERO 3E / 3W', 'Radxa / ROCK', Arch.armv8),
  Board('RadxaZero', 'Radxa Zero', 'Radxa / ROCK', Arch.armv8),
  Board('ROCK3A', 'ROCK 3A', 'Radxa / ROCK', Arch.armv8),
  Board('ROCK4SE', 'ROCK 4 SE', 'Radxa / ROCK', Arch.armv8),
  Board('ROCK4CPlus', 'ROCK 4C+', 'Radxa / ROCK', Arch.armv8),
  Board('ROCKPi4', 'ROCK Pi 4', 'Radxa / ROCK', Arch.armv8),
  Board('ROCKPiS', 'ROCK Pi S', 'Radxa / ROCK', Arch.armv8, piHeader: false),
  Board('ROCK5A', 'ROCK 5A', 'Radxa / ROCK', Arch.armv8),
  Board('ROCK5B', 'ROCK 5B', 'Radxa / ROCK', Arch.armv8),

  // ── Pine64 ──────────────────────────────────────────────────────────────
  Board('PINEA64', 'PINE A64', 'Pine64', Arch.armv8),
  Board('PINEH64', 'PINE H64', 'Pine64', Arch.armv8),
  Board('ROCK64', 'ROCK64', 'Pine64', Arch.armv8),
  Board('ROCKPro64', 'ROCKPro64', 'Pine64', Arch.armv8),
  Board('Quartz64A', 'Quartz64 Model A', 'Pine64', Arch.armv8),
  Board('Quartz64B', 'Quartz64 Model B', 'Pine64', Arch.armv8),
  Board('SOQuartz', 'SOQuartz', 'Pine64', Arch.armv8),
  Board('Star64', 'Star64', 'Pine64', Arch.riscv),

  // ── Weitere ─────────────────────────────────────────────────────────────
  Board('ASUSTB', 'ASUS Tinker Board', 'Weitere', Arch.armv7),
  Board('ASUSTB2', 'ASUS Tinker Board 2/2S', 'Weitere', Arch.armv8),
  Board('LubanCat4', 'LubanCat 4', 'Weitere', Arch.armv8),
  Board('VisionFive2', 'StarFive VisionFive 2', 'Weitere', Arch.riscv),
];

Board boardById(String id) => boards.firstWhere((b) => b.id == id, orElse: () => boards.first);

/// Wie das Modem angeschlossen ist.
enum Link { gpio, usb }

class Modem {
  const Modem(this.id, this.name, this.maker, this.link, this.duplex,
      {this.n8fw = '', this.note = ''});

  final String id;
  final String name;
  final String maker;
  final Link link;
  final bool duplex;

  /// Variante der Firmware N8-DMR-Modem (leer = keine eigene Variante).
  final String n8fw;
  final String note;

  /// Voreinstellung in N8-Hotspot (n8hotspot/settings.py MODEM_PRESETS).
  String get preset => link == Link.gpio
      ? (duplex ? 'hs_dual' : 'hs_hat')
      : (duplex ? 'rpt_usb' : 'hs_usb');

  String portFor(Board b) => link == Link.gpio ? b.gpioPort : '/dev/ttyACM0';
}

const List<Modem> modems = [
  // GPIO, Simplex
  Modem('hs_hat', 'MMDVM_HS_Hat', 'DB9MAT & DF2ET', Link.gpio, false,
      n8fw: 'hs_hat', note: 'Der Klassiker, auch die meisten China-Klone (TCXO 14,7456 MHz).'),
  Modem('hs_hat_12', 'MMDVM_HS_Hat (12,288 MHz)', 'DB9MAT & DF2ET', Link.gpio, false,
      n8fw: 'hs_hat_12mhz'),
  Modem('zumspot_rpi', 'ZUMspot RPi', 'ZUM Radio', Link.gpio, false, n8fw: 'zumspot_rpi'),
  Modem('zumspot_dual', 'ZUMspot Dualband', 'ZUM Radio', Link.gpio, false, n8fw: 'zumspot_dualband'),
  Modem('nano_hotspot', 'Nano hotSPOT', 'BI7JTA', Link.gpio, false, n8fw: 'nano_hotspot'),
  Modem('nanodv_npi', 'NanoDV NPi', 'BG4TGO', Link.gpio, false, n8fw: 'nanodv_npi'),
  Modem('d2rg', 'D2RG MMDVM_HS', 'D2RG', Link.gpio, false, n8fw: 'd2rg_mmdvm_hs'),
  Modem('skybridge', 'SkyBridge', 'BridgeCom', Link.gpio, false, n8fw: 'skybridge_rpi'),
  Modem('mdo', 'MMDVM_HS_MDO', 'BG3MDO', Link.gpio, false, n8fw: 'generic_gpio'),
  Modem('vyehs', 'Vyehs', 'VR2VYE', Link.gpio, false, n8fw: 'generic_gpio'),
  Modem('generic_gpio', 'MMDVM_HS (generisch, GPIO)', 'diverse', Link.gpio, false, n8fw: 'generic_gpio'),
  Modem('dvmega', 'DVMega (GPIO)', 'PE1PLM', Link.gpio, false,
      note: 'Läuft mit seiner eigenen Firmware, keine N8-DMR-Modem-Variante.'),
  // GPIO, Duplex
  Modem('hs_dual', 'MMDVM_HS_Dual_Hat', 'DB9MAT, DF2ET & DO7EN', Link.gpio, true, n8fw: 'hs_dual_hat'),
  Modem('hs_dual_12', 'MMDVM_HS_Dual_Hat (12,288 MHz)', 'DB9MAT, DF2ET & DO7EN', Link.gpio, true,
      n8fw: 'hs_dual_hat_12mhz'),
  Modem('zumspot_duplex', 'ZUMspot Duplex', 'ZUM Radio', Link.gpio, true, n8fw: 'zumspot_duplex'),
  Modem('generic_duplex_gpio', 'MMDVM_HS Duplex (generisch, GPIO)', 'diverse', Link.gpio, true,
      n8fw: 'generic_duplex_gpio'),
  Modem('mmdvm_hat', 'MMDVM_HAT / Repeater-Hat (STM32F4)', 'F0DEI, ZUM, Repeater Builder', Link.gpio, true,
      note: 'Repeaterboard: MMDVM-Firmware für STM32F4/F7, über die Firmware-Seite schreibbar.'),
  // USB, Simplex
  Modem('zumspot_usb', 'ZUMspot USB', 'ZUM Radio', Link.usb, false, n8fw: 'zumspot_usb'),
  Modem('zumspot_libre', 'ZUMspot Libre Kit', 'ZUM Radio', Link.usb, false, n8fw: 'zumspot_libre'),
  Modem('nanodv_usb', 'NanoDV USB', 'BG4TGO', Link.usb, false, n8fw: 'nanodv_usb'),
  Modem('lonestar', 'LoneStar LS MMDVM USB', 'LoneStar', Link.usb, false, n8fw: 'lonestar_usb'),
  Modem('hs_usb', 'MMDVM_HS USB-Stick (generisch)', 'diverse', Link.usb, false),
  Modem('dvmega_usb', 'DVMega USB / BlueStack', 'PE1PLM', Link.usb, false,
      note: 'Läuft mit seiner eigenen Firmware.'),
  Modem('opengd77', 'OpenGD77 als Hotspot (USB)', 'OpenGD77', Link.usb, false,
      note: 'Funkgerät mit OpenGD77-Firmware im Hotspot-Modus.'),
  // USB, Duplex
  Modem('generic_duplex_usb', 'MMDVM_HS Duplex USB (generisch)', 'diverse', Link.usb, true,
      n8fw: 'generic_duplex_usb'),
  Modem('stm32dvm', 'STM32-DVM / Repeater Builder (USB)', 'Repeater Builder', Link.usb, true),
  Modem('mmdvm_usb', 'MMDVM-Repeaterboard (Arduino Due / Nucleo, USB)', 'diverse', Link.usb, true),
];

Modem modemById(String id) => modems.firstWhere((m) => m.id == id, orElse: () => modems.first);
