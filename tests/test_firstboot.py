# SPDX-License-Identifier: GPL-3.0-or-later
"""3.3.0: Erststart ohne Handarbeit – Starter + Dienst im Image, scripts/firstboot.sh, Login-Hinweis (Konsole, SSH, Web)."""
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
H = {"X-N8": "1"}
AUTO = (ROOT / "image" / "Automation_Custom_Script.sh").read_text(encoding="utf-8")
FB = (ROOT / "scripts" / "firstboot.sh").read_text(encoding="utf-8")


def test_scripts_parse():
    for p in ("image/Automation_Custom_Script.sh", "scripts/firstboot.sh", "scripts/login-hint.sh"):
        r = subprocess.run(["bash", "-n", str(ROOT / p)], capture_output=True, text=True)
        assert r.returncode == 0, (p, r.stderr)


def test_image_installs_retrying_service():
    """Der Starter und der Dienst laufen bei jedem Start, bis die Einrichtung einmal geklappt hat."""
    assert "/etc/systemd/system/n8hotspot-firstboot.service" in AUTO
    assert "ConditionPathExists=!/var/lib/n8hotspot-firstboot/done" in AUTO
    assert "systemctl enable -q n8hotspot-firstboot.service" in AUTO
    assert 'exec bash "$DEST/scripts/firstboot.sh"' in AUTO


def test_imagebuilder_asset_is_identical():
    assert (ROOT / "imagebuilder" / "assets" / "Automation_Custom_Script.sh").read_text(encoding="utf-8") == AUTO


def test_firstboot_does_everything_that_needed_ssh():
    """Bis 3.2.2 per Hand: git pull, install.sh, n8-admin.sh fix-perms, Keep-Alive, sudo, Neustart."""
    for needle in ("git -C \"$N8_DIR\" fetch", "scripts/install.sh", "fix-perms", "check-perms", "setup-keepalive",
                   "/api/info", "login-hint.sh", "systemctl reboot", ".install_stage"):
        assert needle in FB, needle
    assert "set -uo pipefail" in FB and "set -euo pipefail" not in FB, "ohne -e: jeder Schritt prüft selbst"


def test_login_hint_texts(tmp_path):
    """Hinweis-Dateien enthalten Werks-Login und Adresse (in ein Test-Wurzelverzeichnis umgebogen)."""
    s = (ROOT / "scripts" / "login-hint.sh").read_text(encoding="utf-8").replace("/etc/", f"{tmp_path}/etc/")
    for mode in ("running", "failed", "done"):
        r = subprocess.run(["bash", "-c", s, "x", mode, "Schritt 3/7: Installation"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        issue = (tmp_path / "etc/issue.d/n8hotspot.issue").read_text(encoding="utf-8")
        assert "User: n8schicht" in issue and "Passwort: n8schicht" in issue and "http://\\4" in issue
    prof = (tmp_path / "etc/profile.d/n8hotspot.sh").read_text(encoding="utf-8")
    assert "n8schicht" in prof
    assert subprocess.run(["bash", "-n", str(tmp_path / "etc/profile.d/n8hotspot.sh")]).returncode == 0


def test_api_info_shows_factory_login_until_changed(tmp_path, monkeypatch):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    monkeypatch.delenv("N8HS_DEMO", raising=False)
    import importlib
    import n8hotspot.app as appmod
    appmod = importlib.reload(appmod)
    with TestClient(appmod.app) as c:
        assert c.get("/api/info").json()["factory_login"] is True
        c.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
        c.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
        assert c.get("/api/info").json()["factory_login"] is False


def test_setup_assistant_until_station_is_set(tmp_path, monkeypatch):
    """3.4.1: a fresh hotspot asks in the browser for callsign & co. – /api/info.setup_needed for the admin."""
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    monkeypatch.delenv("N8HS_DEMO", raising=False)
    import importlib
    import n8hotspot.app as appmod
    appmod = importlib.reload(appmod)
    with TestClient(appmod.app) as c:
        assert not c.get("/api/info").json().get("setup_needed")          # nobody logged in: nothing revealed
        c.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
        c.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
        c.post("/api/auth/login", json={"username": "n8schicht", "password": "ein-eigenes-pw-1"}, headers=H)
        assert c.get("/api/info").json()["setup_needed"] is True
        r = c.post("/api/admin/settings", headers=H, json={"changes": {
            "station.callsign": "DL1ABC", "station.dmr_id": "2621234", "modem.rx_freq": "438.8000", "modem.tx_freq": "438.8000"}})
        assert r.status_code == 200, r.text
        assert c.get("/api/info").json()["setup_needed"] is False
