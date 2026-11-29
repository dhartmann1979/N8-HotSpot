// N8-Look für den Image-Builder: Nachthimmel, Glas-Karten, Akzent Blau/Violett,
// Mond-Gelb – wie Weboberfläche und Logo-Set von N8-Hotspot.
import 'package:material_ui/material_ui.dart';

class N8 {
  static const sky1 = Color(0xFF14204A);
  static const sky2 = Color(0xFF0C1230);
  static const sky3 = Color(0xFF251055);
  static const accent = Color(0xFF5AC8FA);
  static const accent2 = Color(0xFFBF5AF2);
  static const blue = Color(0xFF0A84FF);
  static const moon = Color(0xFFFFD60A);
  static const green = Color(0xFF30D158);
  static const orange = Color(0xFFFF9F0A);
  static const red = Color(0xFFFF453A);
  static const text = Color(0xFFF2F5FF);
  static const dim = Color(0xFF9FB0D8);
  static const glass = Color(0x14FFFFFF);
  static const border = Color(0x26C9DCFF);

  static const font = 'IBMPlexSans';
  static const mono = 'JetBrainsMono';

  static const gradient = LinearGradient(
      begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [sky1, sky2, sky3], stops: [0, .55, 1]);
  static const button = LinearGradient(colors: [accent, blue]);
  static const pill = LinearGradient(colors: [green, blue]);

  static ThemeData theme() {
    final base = ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      fontFamily: font,
      colorScheme: const ColorScheme.dark(
          primary: accent, secondary: accent2, surface: sky2, error: red, onPrimary: Color(0xFF04101F)),
      scaffoldBackgroundColor: sky2,
    );
    return base.copyWith(
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: const Color(0x1AFFFFFF),
        isDense: true,
        labelStyle: const TextStyle(color: dim),
        helperStyle: const TextStyle(color: dim, fontSize: 12),
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: border)),
        enabledBorder:
            OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: border)),
        focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: accent, width: 1.6)),
      ),
      chipTheme: base.chipTheme.copyWith(
          backgroundColor: glass,
          selectedColor: accent.withValues(alpha: .22),
          side: const BorderSide(color: border),
          labelStyle: const TextStyle(color: text, fontSize: 13),
          shape: const StadiumBorder()),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? Colors.white : dim),
        trackColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? accent : glass),
      ),
      tooltipTheme: const TooltipThemeData(
          decoration: BoxDecoration(color: sky1, borderRadius: BorderRadius.all(Radius.circular(8))),
          textStyle: TextStyle(color: text, fontSize: 12)),
    );
  }
}

/// Glas-Karte wie .n8-card in der Weboberfläche.
class Glass extends StatelessWidget {
  const Glass({super.key, required this.child, this.padding = const EdgeInsets.all(18), this.selected = false, this.onTap});
  final Widget child;
  final EdgeInsets padding;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final box = AnimatedContainer(
      duration: const Duration(milliseconds: 160),
      padding: padding,
      decoration: BoxDecoration(
        color: selected ? N8.accent.withValues(alpha: .14) : N8.glass,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: selected ? N8.accent : N8.border, width: selected ? 1.6 : 1),
        boxShadow: selected ? [BoxShadow(color: N8.accent.withValues(alpha: .18), blurRadius: 18)] : null,
      ),
      child: child,
    );
    if (onTap == null) return box;
    return MouseRegion(cursor: SystemMouseCursors.click, child: GestureDetector(onTap: onTap, child: box));
  }
}

class Badge2 extends StatelessWidget {
  const Badge2(this.text, {super.key, this.color = N8.accent, this.icon});
  final String text;
  final Color color;
  final IconData? icon;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
        decoration: BoxDecoration(
            color: color.withValues(alpha: .16),
            borderRadius: BorderRadius.circular(99),
            border: Border.all(color: color.withValues(alpha: .45))),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          if (icon != null) ...[Icon(icon, size: 12, color: color), const SizedBox(width: 4)],
          Text(text, style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w700)),
        ]),
      );
}

class GradientButton extends StatelessWidget {
  const GradientButton({super.key, required this.label, this.icon, this.onPressed, this.gradient = N8.button});
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final Gradient gradient;
  @override
  Widget build(BuildContext context) {
    final on = onPressed != null;
    return Opacity(
      opacity: on ? 1 : .45,
      child: MouseRegion(
        cursor: on ? SystemMouseCursors.click : SystemMouseCursors.basic,
        child: GestureDetector(
          onTap: onPressed,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 12),
            decoration: BoxDecoration(gradient: gradient, borderRadius: BorderRadius.circular(99)),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              if (icon != null) ...[Icon(icon, size: 18, color: Colors.white), const SizedBox(width: 8)],
              Text(label, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 14.5)),
            ]),
          ),
        ),
      ),
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.title, {super.key, this.sub});
  final String title;
  final String? sub;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          ShaderMask(
            shaderCallback: (r) => const LinearGradient(colors: [N8.text, Color(0xFFC9DCFF)]).createShader(r),
            child: Text(title,
                style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700, color: Colors.white, height: 1.15)),
          ),
          if (sub != null) ...[
            const SizedBox(height: 4),
            Text(sub!, style: const TextStyle(color: N8.dim, fontSize: 14, height: 1.35)),
          ],
        ]),
      );
}

class Hint extends StatelessWidget {
  const Hint(this.text, {super.key, this.icon = Icons.info_outline, this.color = N8.accent});
  final String text;
  final IconData icon;
  final Color color;
  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.only(top: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
            color: color.withValues(alpha: .10),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: color.withValues(alpha: .35))),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, size: 18, color: color),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: const TextStyle(color: N8.text, fontSize: 13, height: 1.4))),
        ]),
      );
}
