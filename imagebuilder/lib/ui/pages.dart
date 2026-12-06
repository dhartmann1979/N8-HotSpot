// Die sechs Schritte des Assistenten.
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../core/boards.dart';
import '../core/config.dart';
import '../core/flasher.dart';
import '../main.dart';
import 'theme.dart';

// ── 1. Board ──────────────────────────────────────────────────────────────────
class BoardPage extends StatefulWidget {
  const BoardPage({super.key, required this.app});
  final AppState app;
  static String? demoFamily;
  @override
  State<BoardPage> createState() => _BoardPageState();
}

class _BoardPageState extends State<BoardPage> {
  String family = BoardPage.demoFamily ?? 'Raspberry Pi';
  String query = '';

  @override
  void initState() {
    super.initState();
    family = BoardPage.demoFamily ?? widget.app.cfg.boardInfo.family;
  }

  @override
  Widget build(BuildContext context) {
    final app = widget.app, c = app.cfg;
    final q = query.toLowerCase();
    final list = boards
        .where((b) => q.isNotEmpty
            ? '${b.name} ${b.models} ${b.id}'.toLowerCase().contains(q)
            : b.family == family)
        .toList();
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SectionTitle('Welches Board?',
          sub: 'Der Rechner, auf dem der Hotspot läuft. Die App lädt das passende DietPi-Image '
              'und richtet es für N8-Hotspot ein.'),
      Row(children: [
        Expanded(
          child: TextField(
            decoration: const InputDecoration(prefixIcon: Icon(Icons.search, size: 20), hintText: 'Board suchen, z. B. „Zero 2“'),
            onChanged: (v) => setState(() => query = v),
          ),
        ),
        const SizedBox(width: 12),
        SizedBox(
          width: 210,
          child: DropdownButtonFormField<String>(
            initialValue: c.distro,
            decoration: const InputDecoration(labelText: 'Debian-Version'),
            items: const [
              DropdownMenuItem(value: 'Trixie', child: Text('Trixie (Debian 13)')),
              DropdownMenuItem(value: 'Bookworm', child: Text('Bookworm (Debian 12)')),
            ],
            onChanged: (v) {
              c.distro = v!;
              app.changed();
            },
          ),
        ),
      ]),
      const SizedBox(height: 12),
      if (query.isEmpty)
        Wrap(spacing: 8, runSpacing: 8, children: [
          for (final f in families)
            ChoiceChip(
              label: Text('$f (${boards.where((b) => b.family == f).length})'),
              selected: family == f,
              showCheckmark: false,
              onSelected: (_) => setState(() => family = f),
            ),
        ]),
      if (family == 'Raspberry Pi' && query.isEmpty)
        const Hint('Wie bei WPSD: Raspberry Pi mit aufgestecktem Modem-Hat ist die Standardlösung. '
            'Alle anderen Boards laufen mit DietPi genauso, Modem-Hats brauchen dort aber eine freigeschaltete UART – '
            'mit einem USB-Modem geht es sofort.'),
      const SizedBox(height: 14),
      LayoutBuilder(builder: (ctx, box) {
        final cols = box.maxWidth > 900 ? 3 : (box.maxWidth > 560 ? 2 : 1);
        final w = (box.maxWidth - (cols - 1) * 12) / cols;
        return Wrap(spacing: 12, runSpacing: 12, children: [
          for (final b in list) SizedBox(width: w, child: _boardCard(b)),
        ]);
      }),
      const SizedBox(height: 20),
      _source(),
    ]);
  }

  Widget _boardCard(Board b) {
    final app = widget.app;
    final sel = app.cfg.board == b.id;
    final img = app.imageFor(b);
    final missing = app.available != null && img == null;
    return Glass(
      selected: sel,
      padding: const EdgeInsets.all(14),
      onTap: () {
        app.cfg.board = b.id;
        app.changed();
      },
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(b.isRpi ? Icons.memory : Icons.developer_board, color: sel ? N8.accent : N8.dim, size: 20),
          const SizedBox(width: 8),
          Expanded(child: Text(b.name, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15))),
          if (sel) const Icon(Icons.check_circle, color: N8.accent, size: 20),
        ]),
        const SizedBox(height: 8),
        Wrap(spacing: 6, runSpacing: 6, children: [
          if (b.recommended) const Badge2('Empfohlen', color: N8.moon, icon: Icons.star),
          if (b.wpsd) const Badge2('wie WPSD', color: N8.green),
          Badge2(b.arch.label, color: N8.dim),
          if (b.piHeader) const Badge2('40-Pin', color: N8.accent) else const Badge2('USB-Modem', color: N8.orange),
        ]),
        if (b.models.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text(b.models, style: const TextStyle(color: N8.dim, fontSize: 12.5)),
        ],
        if (b.note.isNotEmpty) ...[
          const SizedBox(height: 6),
          Text(b.note, style: const TextStyle(color: N8.text, fontSize: 12.5, height: 1.35)),
        ],
        const SizedBox(height: 8),
        Text(
          missing ? 'Kein DietPi-Image gefunden' : (img ?? b.fileName(app.cfg.distro)),
          style: TextStyle(fontFamily: N8.mono, fontSize: 11, color: missing ? N8.red : N8.dim),
        ),
      ]),
    );
  }

  Widget _source() {
    final app = widget.app, c = app.cfg;
    return Glass(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        const Text('Image-Quelle', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 6),
        Row(children: [
          Expanded(
            child: Text(
              c.localImage.isNotEmpty
                  ? 'Eigene Datei: ${c.localImage}'
                  : (app.available != null
                      ? 'Download von dietpi.com (${app.available!.length} Images verfügbar), mit Prüfsumme'
                      : (app.listError ?? 'Liste von dietpi.com wird geladen …')),
              style: const TextStyle(color: N8.dim, fontSize: 13),
            ),
          ),
          if (c.localImage.isNotEmpty)
            TextButton(
                onPressed: () {
                  c.localImage = '';
                  app.changed();
                },
                child: const Text('Download nutzen')),
          if (app.listError != null && c.localImage.isEmpty)
            TextButton(onPressed: app.loadList, child: const Text('Erneut versuchen')),
          const SizedBox(width: 8),
          OutlinedButton.icon(
            icon: const Icon(Icons.folder_open, size: 18),
            label: const Text('Eigene Image-Datei …'),
            onPressed: () async {
              final p = await pickImageFile();
              if (p != null) {
                c.localImage = p;
                app.changed();
              }
            },
          ),
        ]),
      ]),
    );
  }
}

// ── 2. Modem ──────────────────────────────────────────────────────────────────
class ModemPage extends StatelessWidget {
  const ModemPage({super.key, required this.app});
  final AppState app;

  @override
  Widget build(BuildContext context) {
    final c = app.cfg, b = c.boardInfo;
    final groups = [
      ('Auf dem GPIO-Stecker · Simplex', Link.gpio, false),
      ('Auf dem GPIO-Stecker · Duplex', Link.gpio, true),
      ('Per USB · Simplex', Link.usb, false),
      ('Per USB · Duplex / Repeater', Link.usb, true),
    ];
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SectionTitle('Welches Modem?',
          sub: 'Die Modem-Liste wie bei WPSD und Pi-Star. Danach stellt N8-Hotspot Port, Simplex/Duplex '
              'und Zeitschlitze passend ein – ändern kannst du das später im Browser.'),
      if (!b.isRpi && c.modemInfo.link == Link.gpio)
        Hint(
            '${b.name}: Ein Modem auf dem GPIO-Stecker braucht dort eine freigeschaltete UART '
            '(dietpi-config → Advanced Options bzw. Overlay in dietpiEnv.txt). Die App trägt ${b.gpioPort} ein; '
            'nach dem Start unter Einstellungen → Modem → 🔍 Suchen den richtigen Port wählen. '
            'Ohne Bastelei: ein USB-Modem nehmen.',
            icon: Icons.warning_amber_rounded,
            color: N8.orange),
      for (final g in groups) ...[
        const SizedBox(height: 16),
        Text(g.$1, style: const TextStyle(fontWeight: FontWeight.w700, color: N8.dim, letterSpacing: .3)),
        const SizedBox(height: 8),
        LayoutBuilder(builder: (ctx, box) {
          final cols = box.maxWidth > 900 ? 3 : 2;
          final w = (box.maxWidth - (cols - 1) * 10) / cols;
          return Wrap(spacing: 10, runSpacing: 10, children: [
            for (final m in modems.where((m) => m.link == g.$2 && m.duplex == g.$3))
              SizedBox(width: w, child: _card(m)),
          ]);
        }),
      ],
    ]);
  }

  Widget _card(Modem m) {
    final sel = app.cfg.modem == m.id;
    return Glass(
      selected: sel,
      padding: const EdgeInsets.all(12),
      onTap: () {
        app.cfg.modem = m.id;
        app.changed();
      },
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(m.name, style: const TextStyle(fontWeight: FontWeight.w700))),
          if (sel) const Icon(Icons.check_circle, color: N8.accent, size: 18),
        ]),
        Text(m.maker, style: const TextStyle(color: N8.dim, fontSize: 12)),
        const SizedBox(height: 6),
        Wrap(spacing: 6, runSpacing: 6, children: [
          if (m.n8fw.isNotEmpty) const Badge2('N8-DMR-Modem', color: N8.moon, icon: Icons.bolt),
          Badge2(m.portFor(app.cfg.boardInfo), color: N8.dim),
        ]),
        if (m.note.isNotEmpty) ...[
          const SizedBox(height: 6),
          Text(m.note, style: const TextStyle(fontSize: 12, color: N8.text, height: 1.3)),
        ],
      ]),
    );
  }
}

// ── 3. Netzwerk & Zugang ──────────────────────────────────────────────────────
const timezones = [
  'Europe/Berlin', 'Europe/Vienna', 'Europe/Zurich', 'Europe/Amsterdam', 'Europe/Brussels', 'Europe/Luxembourg',
  'Europe/Paris', 'Europe/Rome', 'Europe/Madrid', 'Europe/Budapest', 'Europe/Stockholm', 'Europe/Copenhagen',
  'Europe/Warsaw', 'Europe/Prague', 'Europe/London', 'UTC',
];
const locales = {
  'de_DE.UTF-8': ('Deutsch (Deutschland)', 'de'),
  'de_AT.UTF-8': ('Deutsch (Österreich)', 'de'),
  'de_CH.UTF-8': ('Deutsch (Schweiz)', 'ch'),
  'en_GB.UTF-8': ('English (UK)', 'gb'),
  'en_US.UTF-8': ('English (US)', 'us'),
  'nl_NL.UTF-8': ('Nederlands', 'nl'),
  'fr_FR.UTF-8': ('Français', 'fr'),
  'it_IT.UTF-8': ('Italiano', 'it'),
  'es_ES.UTF-8': ('Español', 'es'),
  'hu_HU.UTF-8': ('Magyar', 'hu'),
  'sv_SE.UTF-8': ('Svenska', 'se'),
};

class NetworkPage extends StatefulWidget {
  const NetworkPage({super.key, required this.app});
  final AppState app;
  @override
  State<NetworkPage> createState() => _NetworkPageState();
}

class _NetworkPageState extends State<NetworkPage> {
  bool showWifi = false, showPw = false;

  @override
  Widget build(BuildContext context) {
    final app = widget.app, c = app.cfg;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SectionTitle('Netzwerk & Zugang',
          sub: 'Damit der Hotspot beim ersten Start ins Netz kommt. Alles bleibt in deinem Image, '
              'nichts wird irgendwohin geschickt.'),
      Glass(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          _field('Rechnername', c.hostname, (v) => c.hostname = v.trim(),
              helper: 'Im Browser dann http://${c.hostname}.local', icon: Icons.dns),
          const SizedBox(height: 14),
          Row(children: [
            Expanded(
              flex: 3,
              child: _field('WLAN-Name (SSID)', c.wifiSsid, (v) => c.wifiSsid = v,
                  helper: 'Leer lassen = nur Netzwerkkabel', icon: Icons.wifi),
            ),
            const SizedBox(width: 12),
            Expanded(
              flex: 3,
              child: _field('WLAN-Passwort', c.wifiPass, (v) => c.wifiPass = v,
                  secret: !showWifi,
                  enabled: c.wifiSsid.isNotEmpty,
                  icon: Icons.key,
                  suffix: IconButton(
                      icon: Icon(showWifi ? Icons.visibility_off : Icons.visibility, size: 18),
                      onPressed: () => setState(() => showWifi = !showWifi))),
            ),
            const SizedBox(width: 12),
            SizedBox(
              width: 110,
              child: _field('Land', c.wifiCountry, (v) => c.wifiCountry = v.toUpperCase().trim(),
                  enabled: c.wifiSsid.isNotEmpty, maxLength: 2),
            ),
          ]),
        ]),
      ),
      const SizedBox(height: 14),
      Glass(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          _field('Passwort für SSH (Benutzer root und dietpi)', c.password, (v) => c.password = v,
              secret: !showPw,
              icon: Icons.lock,
              helper: 'Leer = dietpi. Das Web-Login ist getrennt davon: n8schicht / n8schicht, beim ersten Login ändern.',
              suffix: IconButton(
                  icon: Icon(showPw ? Icons.visibility_off : Icons.visibility, size: 18),
                  onPressed: () => setState(() => showPw = !showPw))),
          const SizedBox(height: 14),
          Row(children: [
            Expanded(
              child: DropdownButtonFormField<String>(
                initialValue: timezones.contains(c.timezone) ? c.timezone : 'Europe/Berlin',
                decoration: const InputDecoration(labelText: 'Zeitzone', prefixIcon: Icon(Icons.schedule, size: 20)),
                items: [for (final t in timezones) DropdownMenuItem(value: t, child: Text(t))],
                onChanged: (v) {
                  c.timezone = v!;
                  app.changed();
                },
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: DropdownButtonFormField<String>(
                initialValue: locales.containsKey(c.locale) ? c.locale : 'de_DE.UTF-8',
                decoration: const InputDecoration(labelText: 'Sprache und Tastatur', prefixIcon: Icon(Icons.language, size: 20)),
                items: [for (final e in locales.entries) DropdownMenuItem(value: e.key, child: Text(e.value.$1))],
                onChanged: (v) {
                  c.locale = v!;
                  c.keyboard = locales[v]!.$2;
                  app.changed();
                },
              ),
            ),
          ]),
        ]),
      ),
      ..._errors(app, hotspot: false),
    ]);
  }

  Widget _field(String label, String value, void Function(String) set,
      {String? helper, bool secret = false, bool enabled = true, IconData? icon, Widget? suffix, int? maxLength}) {
    return TextFormField(
      key: ValueKey(label),
      initialValue: value,
      obscureText: secret,
      enabled: enabled,
      maxLength: maxLength,
      decoration: InputDecoration(
          labelText: label,
          helperText: helper,
          counterText: '',
          prefixIcon: icon == null ? null : Icon(icon, size: 20),
          suffixIcon: suffix),
      onChanged: (v) {
        set(v);
        widget.app.changed();
      },
    );
  }
}

List<Widget> _errors(AppState app, {required bool hotspot}) => [
      for (final e in app.cfg.validate().where((e) => _hotspotError(e) == hotspot))
        Hint(e, icon: Icons.error_outline, color: N8.red)
    ];

bool _hotspotError(String e) =>
    e.startsWith('Rufzeichen') || e.startsWith('DMR-ID') || e.startsWith('Hotspot-Suffix') || e.startsWith('Frequenz') ||
    e.startsWith('PMR446') || e.contains(' MHz liegt');

// ── 4. Hotspot ────────────────────────────────────────────────────────────────
class HotspotPage extends StatefulWidget {
  const HotspotPage({super.key, required this.app});
  final AppState app;
  @override
  State<HotspotPage> createState() => _HotspotPageState();
}

class _HotspotPageState extends State<HotspotPage> {
  bool showPw = false;
  @override
  Widget build(BuildContext context) {
    final app = widget.app, c = app.cfg, m = c.modemInfo;
    Widget f(String label, String v, void Function(String) set,
            {String? helper, bool secret = false, List<TextInputFormatter>? fmt, Widget? suffix, IconData? icon}) =>
        TextFormField(
          key: ValueKey(label),
          initialValue: v,
          obscureText: secret,
          enabled: c.hotspot,
          inputFormatters: fmt,
          decoration: InputDecoration(
              labelText: label,
              helperText: helper,
              suffixIcon: suffix,
              prefixIcon: icon == null ? null : Icon(icon, size: 20)),
          onChanged: (x) {
            set(x);
            app.changed();
          },
        );
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SectionTitle('Hotspot-Daten (optional)',
          sub: 'Normalerweise nicht nötig: Nach dem ersten Start fragt der Einrichtungs-Assistent im Browser nach Rufzeichen, '
              'DMR-ID, Modem und Frequenz. Wer mag, schreibt sie schon hier ins Image – dann funkt der Hotspot sofort.'),
      Glass(
        child: Row(children: [
          const Icon(Icons.cell_tower, color: N8.accent),
          const SizedBox(width: 12),
          const Expanded(
              child: Text('Rufzeichen, DMR-ID und Frequenz schon ins Image schreiben (sonst im Browser)',
                  style: TextStyle(fontWeight: FontWeight.w600))),
          Switch(
              value: c.hotspot,
              onChanged: (v) {
                c.hotspot = v;
                app.changed();
              }),
        ]),
      ),
      const SizedBox(height: 14),
      Opacity(
        opacity: c.hotspot ? 1 : .45,
        child: Glass(
          child: Column(children: [
            Row(children: [
              Expanded(
                  child: f('Rufzeichen', c.callsign, (v) => c.callsign = v.trim().toUpperCase(),
                      icon: Icons.badge,
                      fmt: [FilteringTextInputFormatter.allow(RegExp('[A-Za-z0-9]')), LengthLimitingTextInputFormatter(8)])),
              const SizedBox(width: 12),
              Expanded(
                  child: f('DMR-ID', c.dmrId, (v) => c.dmrId = v.trim(),
                      helper: '7 Ziffern, von radioid.net oder FreeRadioID',
                      fmt: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(7)])),
              const SizedBox(width: 12),
              SizedBox(
                  width: 120,
                  child: f('Suffix', c.suffix, (v) => c.suffix = v.trim(),
                      helper: 'ID ${c.dmrId.isEmpty ? '…' : c.dmrId}${c.suffix}',
                      fmt: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(2)])),
            ]),
            const SizedBox(height: 14),
            Row(children: [
              Expanded(
                  child: DropdownButtonFormField<String>(
                key: const ValueKey('band'),
                initialValue: c.band,
                decoration: const InputDecoration(labelText: 'Betriebsart', prefixIcon: Icon(Icons.swap_horiz, size: 20)),
                items: [for (final e in bands.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
                onChanged: c.hotspot
                    ? (v) {
                        c.band = v ?? 'afu';
                        app.changed();
                      }
                    : null,
              )),
              const SizedBox(width: 12),
              if (c.band == 'pmr446')
                Expanded(
                    child: DropdownButtonFormField<int>(
                  key: const ValueKey('pmr'),
                  initialValue: c.pmrChannel,
                  decoration: const InputDecoration(
                      labelText: 'PMR446-Kanal', helperText: 'DMR446, Simplex, höchstens 500 mW',
                      prefixIcon: Icon(Icons.graphic_eq, size: 20)),
                  items: [
                    for (var i = 1; i <= 16; i++)
                      DropdownMenuItem(value: i, child: Text('K$i · ${(pmrChannelHz(i) / 1e6).toStringAsFixed(5)} MHz'))
                  ],
                  onChanged: c.hotspot
                      ? (v) {
                          c.pmrChannel = v ?? 1;
                          app.changed();
                        }
                      : null,
                ))
              else
                Expanded(
                  child: f('Frequenz (MHz)', c.freq, (v) => c.freq = v.trim(),
                      icon: Icons.graphic_eq,
                      helper: m.duplex ? 'Duplex: RX/TX-Ablage danach im Browser' : 'Simplex, z. B. 438.8000 (70 cm)',
                      fmt: [FilteringTextInputFormatter.allow(RegExp(r'[0-9.,]'))])),
            ]),
            const SizedBox(height: 14),
            Row(children: [
              Expanded(
                  child: f('Passwort für dmr.die-n8schicht.de', c.netPassword, (v) => c.netPassword = v,
                      secret: !showPw,
                      icon: Icons.key,
                      helper: 'FreeRadioID-Passwort, leer = Gastzugang passw0rd',
                      suffix: IconButton(
                          icon: Icon(showPw ? Icons.visibility_off : Icons.visibility, size: 18),
                          onPressed: () => setState(() => showPw = !showPw)))),
            ]),
          ]),
        ),
      ),
      const Hint('Das DMR-Passwort steht nur im Image, wird beim ersten Start in die Einstellungen übernommen '
          'und dann von der SD-Karte gelöscht. Die App speichert es nicht.'),
      if (c.hotspot && c.band == 'pmr446')
        const Hint('PMR446: Der Hotspot nimmt dann nur die 16 DMR446-Kanäle an, sendet Simplex und meldet 0 W. Die '
            'Hotspot-Boards senden ohnehin nur etwa 20 mW. Freenet (149 MHz) und Analog-FM kann die Hardware nicht.',
            icon: Icons.info_outline),
      const SizedBox(height: 14),
      _CpsCard(app: app),
      if (c.hotspot || c.cps != null) ..._errors(app, hotspot: true),
    ]);
  }
}

/// 📟 CPS-Profil aus der Weboberfläche (Admin → CPS & Funkbetrieb → Profil als Datei sichern) ins Image schreiben.
class _CpsCard extends StatelessWidget {
  const _CpsCard({required this.app});
  final AppState app;

  @override
  Widget build(BuildContext context) {
    final c = app.cfg, p = c.cps;
    final s = (p?['settings'] as Map?) ?? const {};
    final freq = s['modem.rx_freq'] is num ? '${((s['modem.rx_freq'] as num) / 1e6).toStringAsFixed(5)} MHz' : '';
    return Glass(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          const Icon(Icons.settings_suggest, color: N8.accent),
          const SizedBox(width: 12),
          const Expanded(
              child: Text('CPS-Profil voreinstellen (optional)', style: TextStyle(fontWeight: FontWeight.w600))),
          if (p != null)
            TextButton.icon(icon: const Icon(Icons.close, size: 18), label: const Text('Entfernen'), onPressed: app.clearCps),
          FilledButton.tonalIcon(
            icon: const Icon(Icons.file_open, size: 18),
            label: Text(p == null ? 'Profil laden …' : 'Anderes Profil …'),
            onPressed: () async {
              final path = await pickCpsFile();
              if (path != null) app.loadCps(path);
            },
          ),
        ]),
        const SizedBox(height: 8),
        Text(
            p == null
                ? 'Eine .n8cps-Datei aus der Weboberfläche eines Hotspots (Admin → CPS & Funkbetrieb → Profil als Datei '
                    'sichern). Der neue Hotspot startet dann mit denselben Grundeinstellungen und Frequenzplänen. '
                    'Board und Modem aus diesem Assistenten und die Hotspot-Daten oben gehen vor.'
                : '„${p['name'] ?? ''}“ · ${bands[c.cpsBand] ?? c.cpsBand}'
                    '${s['station.callsign'] is String ? ' · ${s['station.callsign']}' : ''}${freq.isEmpty ? '' : ' · $freq'}'
                    ' · ${s.length} Einstellungen · ${(p['plans'] as List?)?.length ?? 0} Frequenzpläne'
                    '${p['secrets'] == true ? ' · mit Passwörtern' : ''}',
            style: const TextStyle(color: N8.dim, fontSize: 13)),
        if (app.cpsError != null) Hint(app.cpsError!, icon: Icons.error_outline, color: N8.red),
      ]),
    );
  }
}

// ── 5. Bauen ──────────────────────────────────────────────────────────────────
class BuildPage extends StatelessWidget {
  const BuildPage({super.key, required this.app});
  final AppState app;

  @override
  Widget build(BuildContext context) {
    final c = app.cfg, b = c.boardInfo, m = c.modemInfo;
    final errs = c.validate();
    final running = app.state == BuildState.running;
    Widget kv(String k, String v) => Padding(
          padding: const EdgeInsets.only(bottom: 6),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            SizedBox(width: 150, child: Text(k, style: const TextStyle(color: N8.dim))),
            Expanded(child: Text(v, style: const TextStyle(fontWeight: FontWeight.w600))),
          ]),
        );
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      SectionTitle(app.state == BuildState.done ? 'Image fertig ✅' : 'Image bauen',
          sub: app.state == BuildState.done
              ? 'Jetzt nur noch auf eine microSD-Karte schreiben.'
              : 'Die App lädt DietPi, prüft die Prüfsumme, entpackt und schreibt deine Einstellungen hinein. '
                  'Keine Administratorrechte nötig.'),
      if (app.state != BuildState.done)
        Glass(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            kv('Board', '${b.name} · ${b.arch.label}'),
            kv('Image', c.localImage.isNotEmpty ? c.localImage : (app.imageFor(b) ?? b.fileName(c.distro))),
            kv('Modem', '${m.name} → ${m.portFor(b)}${m.duplex ? ' (Duplex)' : ''}'),
            kv('Rechner', 'http://${c.hostname}.local'),
            kv('Netzwerk', c.wifiSsid.isEmpty ? 'Netzwerkkabel' : 'WLAN „${c.wifiSsid}“ (${c.wifiCountry}) und Kabel'),
            kv('Hotspot',
                c.hotspot
                    ? '${c.callsign.toUpperCase()} · ${c.dmrId}${c.suffix} · '
                        '${c.band == 'pmr446' ? 'PMR446 K${c.pmrChannel} · ${(c.pmrHz / 1e6).toStringAsFixed(5)}' : c.freq} MHz'
                    : 'danach im Browser einrichten'),
            if (c.cps != null) kv('CPS-Profil', '„${c.cps!['name'] ?? ''}“ (${bands[c.cpsBand] ?? c.cpsBand})'),
            const SizedBox(height: 8),
            Row(children: [
              const SizedBox(width: 150, child: Text('Speichern in', style: TextStyle(color: N8.dim))),
              Expanded(child: Text(c.outDir, style: const TextStyle(fontFamily: N8.mono, fontSize: 12.5))),
              TextButton.icon(
                icon: const Icon(Icons.folder, size: 18),
                label: const Text('Ändern'),
                onPressed: running
                    ? null
                    : () async {
                        final p = await pickFolder(c.outDir);
                        if (p != null) {
                          c.outDir = p;
                          app.changed();
                        }
                      },
              ),
            ]),
          ]),
        ),
      for (final e in errs) Hint(e, icon: Icons.error_outline, color: N8.red),
      const SizedBox(height: 16),
      if (app.state == BuildState.idle || app.state == BuildState.failed)
        Row(children: [
          GradientButton(
            label: app.state == BuildState.failed ? 'Noch einmal bauen' : 'Image bauen',
            icon: Icons.build_circle,
            gradient: N8.pill,
            onPressed: errs.isEmpty ? app.build : null,
          ),
          const SizedBox(width: 14),
          const Expanded(
              child: Text('Download etwa 200–400 MB, das fertige Image 1–3 GB.',
                  style: TextStyle(color: N8.dim, fontSize: 13))),
        ]),
      if (running) _progress(),
      if (app.state == BuildState.done) _done(context),
      if (app.state == BuildState.failed && app.error != null)
        Hint(app.error!, icon: Icons.error_outline, color: N8.red),
      if (app.log.isNotEmpty) ...[
        const SizedBox(height: 14),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
              color: const Color(0x66070A1C), borderRadius: BorderRadius.circular(12), border: Border.all(color: N8.border)),
          child: SelectableText(app.log.join('\n'),
              style: const TextStyle(fontFamily: N8.mono, fontSize: 12, height: 1.5, color: Color(0xFFC9DCFF))),
        ),
      ],
    ]);
  }

  Widget _progress() => Glass(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.4)),
            const SizedBox(width: 12),
            Expanded(child: Text(app.stepName, style: const TextStyle(fontWeight: FontWeight.w700))),
            if (app.fraction != null)
              Text('${(app.fraction! * 100).round()} %',
                  style: const TextStyle(fontFamily: N8.mono, color: N8.accent, fontWeight: FontWeight.w700)),
          ]),
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(99),
            child: LinearProgressIndicator(value: app.fraction, minHeight: 8, backgroundColor: N8.glass),
          ),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(child: Text(app.detail, style: const TextStyle(color: N8.dim, fontSize: 12.5))),
            TextButton(onPressed: app.cancel, child: const Text('Abbrechen')),
          ]),
        ]),
      );

  Widget _done(BuildContext context) {
    final c = app.cfg;
    Widget step(String n, String t, String s) => Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Container(
              width: 28,
              height: 28,
              alignment: Alignment.center,
              decoration: const BoxDecoration(shape: BoxShape.circle, gradient: N8.pill),
              child: Text(n, style: const TextStyle(fontWeight: FontWeight.w700, color: Colors.white)),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(t, style: const TextStyle(fontWeight: FontWeight.w700)),
                Text(s, style: const TextStyle(color: N8.dim, fontSize: 13, height: 1.35)),
              ]),
            ),
          ]),
        );
    return Glass(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          const Icon(Icons.check_circle, color: N8.green, size: 26),
          const SizedBox(width: 10),
          Expanded(
              child: SelectableText(app.result ?? '',
                  style: const TextStyle(fontFamily: N8.mono, fontWeight: FontWeight.w600, fontSize: 13))),
          OutlinedButton.icon(
              icon: const Icon(Icons.folder_open, size: 18),
              label: const Text('Ordner öffnen'),
              onPressed: () => openFolder(app.result!)),
        ]),
        const SizedBox(height: 16),
        step('1', 'Auf eine microSD schreiben', 'Gleich hier im nächsten Schritt – Karte einstecken, auswählen, schreiben und prüfen. Mindestens 8 GB.'),
        step('2', 'Karte ins Board, Modem dran, Strom an',
            'Der erste Start richtet alles selbst ein (DietPi, N8-Hotspot, Rechte, Keep-Alive, ein Neustart) – 10–20 Minuten, ohne SSH.'),
        step('3', 'Im Browser weiter einrichten', 'http://${c.hostname}.local – Login n8schicht / n8schicht, dann eigenes Passwort setzen.'),
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: GradientButton(label: 'Weiter: auf SD-Karte schreiben', icon: Icons.sd_card, onPressed: () {
            app.go(5);
            app.loadDrives();
          }),
        ),
        Row(children: [
          TextButton.icon(
              icon: const Icon(Icons.copy, size: 16),
              label: const Text('Adresse kopieren'),
              onPressed: () => Clipboard.setData(ClipboardData(text: 'http://${c.hostname}.local'))),
          const Spacer(),
          TextButton(
              onPressed: () {
                app.state = BuildState.idle;
                app.log.clear();
                app.go(0);
              },
              child: const Text('Weiteres Image bauen')),
        ]),
      ]),
    );
  }
}

// ── 6. SD-Karte schreiben ─────────────────────────────────────────────────────
class FlashPage extends StatefulWidget {
  const FlashPage({super.key, required this.app});
  final AppState app;
  static int? demoImageSize; // nur für die Screenshots
  @override
  State<FlashPage> createState() => _FlashPageState();
}

class _FlashPageState extends State<FlashPage> {
  @override
  void initState() {
    super.initState();
    final app = widget.app;
    if (app.flashImage.isEmpty && app.result != null) app.flashImage = app.result!;
    if (app.drives == null) WidgetsBinding.instance.addPostFrameCallback((_) => app.loadDrives());
  }

  String _mb(int b) => '${(b / 1048576).round()} MB';

  @override
  Widget build(BuildContext context) {
    final app = widget.app, c = app.cfg, busy = app.flashing;
    final demo = FlashPage.demoImageSize;
    final imgOk = demo != null || (app.flashImage.isNotEmpty && File(app.flashImage).existsSync());
    final imgSize = demo ?? (imgOk ? File(app.flashImage).lengthSync() : 0);
    final d = app.selectedDrive;
    final tooSmall = d != null && imgSize > d.size;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SectionTitle('Auf SD-Karte schreiben',
          sub: 'Das Image direkt auf eine microSD-Karte (oder einen USB-Stick) schreiben und danach zurücklesen und prüfen. '
              'Zum Schreiben fragt das System einmal nach dem Admin-Passwort.'),
      Glass(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            const SizedBox(width: 110, child: Text('Image', style: TextStyle(color: N8.dim))),
            Expanded(
                child: Text(app.flashImage.isEmpty ? 'noch keins – erst im Schritt „Image bauen“ bauen oder eine .img-Datei wählen' : app.flashImage,
                    style: const TextStyle(fontFamily: N8.mono, fontSize: 12.5))),
            if (imgOk) Text(fmtSize(imgSize), style: const TextStyle(color: N8.dim, fontSize: 12.5)),
            TextButton.icon(
              icon: const Icon(Icons.folder_open, size: 18),
              label: const Text('Andere Datei'),
              onPressed: busy
                  ? null
                  : () async {
                      final p = await pickRawImage(app.flashImage.isEmpty ? c.outDir : app.flashImage);
                      if (p != null) {
                        app.flashImage = p;
                        app.flashPhase = null;
                        app.changed();
                      }
                    },
            ),
          ]),
        ]),
      ),
      const SizedBox(height: 16),
      Row(children: [
        const Expanded(child: Text('Laufwerk', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16))),
        TextButton.icon(
            icon: const Icon(Icons.refresh, size: 18), label: const Text('Aktualisieren'), onPressed: busy ? null : app.loadDrives),
      ]),
      const SizedBox(height: 6),
      if (app.drives == null)
        const Padding(padding: EdgeInsets.all(12), child: LinearProgressIndicator())
      else if (app.drives!.isEmpty)
        Hint(app.driveError ?? 'Keine SD-Karte und kein USB-Stick gefunden. Karte einstecken und „Aktualisieren“ drücken. '
            'Angeboten werden nur Wechseldatenträger – nie die Festplatte des Rechners.',
            icon: Icons.sd_card_alert, color: app.driveError == null ? N8.accent : N8.red)
      else
        for (final dr in app.drives!) _driveCard(dr, busy),
      if (tooSmall) Hint('Das Image (${fmtSize(imgSize)}) passt nicht auf ${d.label}.', icon: Icons.error_outline, color: N8.red),
      if (d != null && d.size > 128e9)
        Hint('${d.label}: ungewöhnlich groß für eine SD-Karte – bitte genau prüfen, ob es das richtige Laufwerk ist.',
            icon: Icons.warning_amber, color: N8.orange),
      const SizedBox(height: 12),
      Row(children: [
        Checkbox(value: app.verify, onChanged: busy ? null : (v) => setState(() => app.verify = v ?? true)),
        const Text('Nach dem Schreiben prüfen (empfohlen – findet defekte und gefälschte Karten)'),
      ]),
      const SizedBox(height: 10),
      if (!busy)
        GradientButton(
          label: app.flashPhase == FlashPhase.done ? 'Noch eine Karte schreiben' : 'Auf SD-Karte schreiben',
          icon: Icons.sd_card,
          gradient: N8.pill,
          onPressed: imgOk && d != null && !tooSmall ? () => _confirm(context, d) : null,
        ),
      if (busy) _progress(),
      if (!busy && app.flashPhase == FlashPhase.done) _done(c.hostname),
      if (!busy && app.flashPhase == FlashPhase.cancelled)
        const Hint('Abgebrochen – die Karte ist unvollständig beschrieben. Einfach noch einmal schreiben.', icon: Icons.info_outline),
      if (!busy && app.flashPhase == FlashPhase.failed) Hint(app.flashError ?? 'Fehler', icon: Icons.error_outline, color: N8.red),
    ]);
  }

  Widget _driveCard(Drive dr, bool busy) {
    final app = widget.app, on = app.drive == dr.device;
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Glass(
        selected: on,
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        onTap: busy
            ? null
            : () {
                app.drive = dr.device;
                app.flashPhase = null;
                app.changed();
              },
        child: Row(children: [
          Icon(dr.bus == 'USB' ? Icons.usb : Icons.sd_card, color: on ? N8.accent : N8.dim),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(dr.name, style: const TextStyle(fontWeight: FontWeight.w700)),
              Text(
                  '${Platform.isWindows ? 'Datenträger ${dr.device}' : dr.device}'
                  '${dr.mounts.isEmpty ? '' : ' · eingehängt: ${dr.mounts.join(', ')}'}',
                  style: const TextStyle(color: N8.dim, fontSize: 12.5, fontFamily: N8.mono)),
            ]),
          ),
          Badge2(dr.sizeText),
          if (dr.bus.isNotEmpty) ...[const SizedBox(width: 6), Badge2(dr.bus, color: N8.dim)],
        ]),
      ),
    );
  }

  Future<void> _confirm(BuildContext context, Drive d) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Laufwerk löschen und beschreiben?'),
        content: Text('Alle Daten auf\n\n${d.name} · ${d.sizeText} (${Platform.isWindows ? 'Datenträger ${d.device}' : d.device})\n\n'
            'werden gelöscht und durch das N8-Hotspot-Image ersetzt. Das lässt sich nicht rückgängig machen.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Abbrechen')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Ja, löschen und schreiben')),
        ],
      ),
    );
    if (ok == true) widget.app.flash();
  }

  Widget _progress() {
    final app = widget.app;
    final total = app.flashTotal == 0 ? 1 : app.flashTotal;
    final f = (app.flashBytes / total).clamp(0.0, 1.0);
    final verify = app.flashPhase == FlashPhase.verify;
    return Glass(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.4)),
          const SizedBox(width: 12),
          Expanded(
              child: Text(verify ? 'Prüfen (zurücklesen und vergleichen)' : 'Schreiben',
                  style: const TextStyle(fontWeight: FontWeight.w700))),
          Text('${(f * 100).round()} %',
              style: const TextStyle(fontFamily: N8.mono, color: N8.accent, fontWeight: FontWeight.w700)),
        ]),
        const SizedBox(height: 10),
        ClipRRect(
          borderRadius: BorderRadius.circular(99),
          child: LinearProgressIndicator(
              value: f, minHeight: 8, backgroundColor: N8.glass, color: verify ? N8.green : null),
        ),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(
              child: Text('${_mb(app.flashBytes)} von ${_mb(app.flashTotal)}${app.verify && !verify ? ' · danach Prüfen' : ''}',
                  style: const TextStyle(color: N8.dim, fontSize: 12.5))),
          TextButton(onPressed: app.cancelFlash, child: const Text('Abbrechen')),
        ]),
      ]),
    );
  }

  Widget _done(String host) => Glass(
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Icon(Icons.check_circle, color: N8.green, size: 28),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(widget.app.verify ? 'Geschrieben und geprüft – die Karte ist fertig.' : 'Geschrieben – die Karte ist fertig.',
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
              const SizedBox(height: 6),
              Text(
                  'Karte ins Board, Modem dran, Strom an. Der erste Start richtet alles selbst ein (10–20 Minuten, ein Neustart). '
                  'Danach im Browser: http://$host.local – Login n8schicht / n8schicht.',
                  style: const TextStyle(color: N8.dim, fontSize: 13, height: 1.4)),
            ]),
          ),
        ]),
      );
}
