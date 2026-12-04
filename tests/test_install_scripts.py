"""Installations- und Admin-Skripte: kein stiller Abbruch unter set -euo pipefail (Bug bis 3.2.0, Abbruch bei „5/6 Dienste“)."""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = [ROOT / "scripts" / n for n in ("install.sh", "n8-admin.sh", "n8-admin.conf", "cleanup-legacy.sh", "update.sh", "setup.sh", "firstboot.sh", "login-hint.sh")]
# VAR="$(… | head …)" – scheitert der erste Befehl (Datei fehlt) oder bekommt er SIGPIPE, beendet pipefail+set -e das Skript ohne Meldung
RISKY = re.compile(r'=\s*"?\$\((?P<cmd>[^()]*\|\s*head\b[^()]*)\)')


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_no_silent_pipefail_head(path):
    bad = [f"{path.name}:{i}: {line.strip()}" for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
           for m in RISKY.finditer(line) if "|| true" not in m.group("cmd") and "|| echo" not in m.group("cmd")]
    assert not bad, "Pipe in head ohne „|| true“ (bricht bei fehlender Datei still ab):\n" + "\n".join(bad)


def test_install_has_err_trap():
    s = (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
    assert re.search(r"^trap '.*Abbruch.*' ERR$", s, re.M), "install.sh muss jeden Abbruch mit Zeile und Befehl melden"


def test_port_lookup_without_unit_survives(tmp_path):
    """Der Ausschnitt aus Schritt 5/6 läuft auch, wenn es /etc/systemd/system/n8hotspot.service noch nicht gibt."""
    line = next(l for l in (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8").splitlines() if l.startswith("PORT_OLD="))
    line = line.replace("/etc/systemd/system/n8hotspot.service", str(tmp_path / "fehlt.service"))
    r = subprocess.run(["bash", "-c", f"set -euo pipefail\n{line}\necho weiter:${{PORT_OLD:-leer}}"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "weiter:leer", r


@pytest.mark.skipif(os.geteuid() != 0 or os.path.exists("/etc/systemd/system/n8hotspot.service") or not shutil.which("sudo"),
                    reason="nur als root auf einem System ohne installierten Hotspot")
def test_admin_check_perms_without_units():
    r = subprocess.run(["bash", str(ROOT / "scripts" / "n8-admin.sh"), "check-perms"], capture_output=True, text=True)
    assert "Fehler" in r.stdout or "alles" in r.stdout.lower(), (r.returncode, r.stdout, r.stderr)


def test_fix_perms_on_fresh_install_does_not_stop_silently():
    """Bis 3.2.1: svc_own chownte die noch fehlende crashwatch.json, set -e beendete fix-perms nach „Update jetzt“ –
    Keep-Alive und sudo-Freigaben wurden auf frischen Images nie eingerichtet."""
    s = (ROOT / "scripts" / "n8-admin.sh").read_text(encoding="utf-8")
    line = next(l for l in s.splitlines() if l.startswith("svc_own()"))
    assert "|| true" in line, line
    fn = line.split("#")[0].replace('id "$SVC_USER" &>/dev/null || return 0; ', "")
    r = subprocess.run(["bash", "-c", f'set -euo pipefail\nSVC_USER=nobody\n{fn}\nsvc_own /gibt/es/nicht\necho weiter'],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "weiter", r
