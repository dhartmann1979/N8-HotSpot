# 💿 N8 Image-Builder

Desktop-App (Flutter/Dart) für Linux, Windows und macOS, die ein fertiges **N8-Hotspot-Image auf DietPi-Basis** baut –
für den Raspberry Pi und gut 80 weitere Boards, mit Modem-Liste wie bei WPSD – und es ab 3.3.0 gleich **auf die SD-Karte
schreibt und prüft**.

➡️ **Anleitung mit Bildern:** [docs/de/imagebuilder.md](../docs/de/imagebuilder.md)

| Ordner | Inhalt |
|---|---|
| `lib/core/` | ohne Flutter: Board-/Modem-Liste, Einstellungen → Dateien, Download/xz/Prüfsumme, FAT12/16/32 + MBR/GPT direkt im Image, `flasher.dart` (Laufwerke finden, mit Admin-Rechten schreiben und prüfen) |
| `lib/ui/` | Oberfläche (Assistent in sechs Schritten, N8-Look) |
| `assets/` | Kopie von `image/Automation_Custom_Script.sh`, Logo, Schriften (IBM Plex Sans, JetBrains Mono, SIL OFL) |
| `test/` | Tests mit echten FAT-Dateisystemen (`mkfs.fat`, `fsck.fat`, `mtools`), Schreib-Skript gegen eine Datei als Laufwerk |

```bash
flutter pub get && flutter test && flutter run -d linux
```

GPLv3, wie N8-Hotspot.
