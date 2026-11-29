# SPDX-License-Identifier: GPL-3.0-or-later
"""2.0 web endpoints: calibration and firmware through n8radio, cleanup of the 1.x leftovers.

Demo mode runs the real radio service against the modem and master simulators, so these tests go through the
whole chain: web → Unix socket → n8radio → simulated modem."""
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
H = {"X-N8": "1"}


def _app(tmp_path, monkeypatch, demo: bool):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    if demo:
        monkeypatch.setenv("N8HS_DEMO", "1")
    else:
        monkeypatch.delenv("N8HS_DEMO", raising=False)
    import importlib
    import n8hotspot.app as appmod
    return importlib.reload(appmod)


def _admin(c):
    c.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
    c.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
    assert c.post("/api/auth/login", json={"username": "n8schicht", "password": "ein-eigenes-pw-1"}, headers=H).status_code == 200


def _until(fn, timeout=15.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        v = fn()
        if v:
            return v
        time.sleep(0.2)
    return None


@pytest.fixture
def demo(tmp_path, monkeypatch):
    appmod = _app(tmp_path, monkeypatch, True)
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        _admin(c)
        assert _until(lambda: c.get("/api/admin/firmware").json()["modem"].get("n8"), 15), "demo radio did not start"
        yield c


def test_calibration_live(demo):
    c = demo
    assert c.post("/api/admin/cal/start", json={"mode": "xx"}, headers=H).status_code == 400
    r = c.post("/api/admin/cal/start", json={"mode": "rx"}, headers=H)
    assert r.status_code == 200 and r.json()["cal"]["active"] and r.json()["cal"]["mode"] == "rx"
    # the demo keys a radio while the RX calibration runs: the BER appears within seconds
    st = _until(lambda: (lambda d: d if d["cal"].get("ber") is not None else None)(c.get("/api/admin/cal").json()))
    assert st and st["cal"]["signal"] and st["cal"]["bursts"] > 0
    assert c.post("/api/admin/cal/offset", json={"rx_offset": 20000}, headers=H).status_code == 400
    r = c.post("/api/admin/cal/offset", json={"rx_offset": 175, "tx_offset": 175}, headers=H)
    assert r.status_code == 200 and r.json()["cal"]["rx_offset"] == 175
    # a firmware update must wait for the calibration
    r = c.post("/api/admin/firmware/flash", json={"variant": "hs_hat", "confirm": True}, headers=H)
    assert r.status_code == 409 and "calibration" in r.json()["error"]
    for bad in ({"range": 3000, "step": 10}, {"range": 1000, "step": 7}, {"range": 500, "step": 1000}, {"range": "x"}):
        assert c.post("/api/admin/cal/sweep", json=bad, headers=H).status_code == 400, bad
    r = c.post("/api/admin/cal/stop", json={"save": True, "tx": True}, headers=H)
    assert r.status_code == 200 and r.json()["saved"] == {"rx_offset": 175, "tx_offset": 175}
    assert not r.json()["cal"]["active"]
    s = c.get("/api/admin/settings").json()
    vals = {f["key"]: f["value"] for sec in s["sections"] for f in sec["fields"]}
    assert vals["modem.rx_offset"] == 175 and vals["modem.tx_offset"] == 175
    # discard keeps the saved values
    c.post("/api/admin/cal/start", json={"mode": "rx"}, headers=H)
    c.post("/api/admin/cal/offset", json={"rx_offset": -300}, headers=H)
    r = c.post("/api/admin/cal/stop", json={"save": False}, headers=H)
    assert r.json()["saved"] == {} and r.json()["rx_offset"] == 175
    # the way back: the offsets from before the last saved calibration
    assert r.json()["previous"]["rx"] == 0 and r.json()["previous"]["tx"] == 0
    r = c.post("/api/admin/cal/previous", json={}, headers=H)
    assert r.status_code == 200 and r.json()["rx_offset"] == 0 and r.json()["tx_offset"] == 0
    assert r.json()["previous"] is None
    assert c.post("/api/admin/cal/previous", json={}, headers=H).status_code == 409


def test_firmware_demo(demo):
    c = demo
    d = c.get("/api/admin/firmware").json()
    assert d["is_n8"] and d["suitable"] and d["recommended"] == "hs_hat"
    assert all(v["ok"] for v in d["bundle"]["variants"]), [v for v in d["bundle"]["variants"] if not v["ok"]]
    # own file: garbage is refused before anything is written
    r = c.post("/api/admin/firmware/upload", content=b"\x00" * 4096, headers={**H, "Content-Type": "application/octet-stream"})
    assert r.status_code == 400
    img = (ROOT / "firmware" / "bin" / next(v["file"] for v in d["bundle"]["variants"] if v["id"] == "hs_hat")).read_bytes()
    r = c.post("/api/admin/firmware/upload", content=img, headers={**H, "Content-Type": "application/octet-stream"})
    assert r.status_code == 200 and "N8-DMR-Modem" in r.json()["upload"]["description"]
    assert c.post("/api/admin/firmware/flash", json={"variant": "nope", "confirm": True}, headers=H).status_code == 400
    assert c.post("/api/admin/firmware/flash", json={"variant": "upload"}, headers=H).status_code == 400   # not confirmed
    # way to the bootloader: checked before anything starts
    bad = [{"method": "x"}, {"method": "gpio", "port": "/etc/passwd"}, {"method": "gpio", "boot0": 14},
           {"method": "gpio", "boot0": 20, "nrst": 20}, {"method": "serial", "baud": 1234}]
    for how in bad:
        r = c.post("/api/admin/firmware/flash", json={"variant": "hs_hat", "confirm": True, "how": how}, headers=H)
        assert r.status_code == 400, how
    assert d["flash_cfg"]["method"] == "gpio" and d["flash_cfg"]["boot0"] == 20 and "/dev/ttyAMA0" in d["ports"]
    # a repeater board image (STM32F4, > 128 KB) only with the repeater option
    big = bytearray(img) + bytes(200 * 1024)
    assert c.post("/api/admin/firmware/upload", content=bytes(big), headers={**H, "Content-Type": "application/octet-stream"}).status_code == 400
    r = c.post("/api/admin/firmware/upload?big=1", content=bytes(big), headers={**H, "Content-Type": "application/octet-stream"})
    assert r.status_code == 200 and r.json()["upload"]["big"]
    assert c.get("/api/admin/firmware").json()["upload"]["big"]
    job = None
    for _ in range(40):      # the demo traffic may be on the air: wait for a pause
        r = c.post("/api/admin/firmware/flash", json={"variant": "hs_hat", "confirm": True,
                   "how": {"method": "manual", "port": "/dev/ttyUSB0", "baud": 115200}}, headers=H)
        if r.status_code == 200:
            job = r.json()["job"]
            break
        assert r.status_code == 409
        time.sleep(0.5)
    assert job and job["state"] == "running"
    done = _until(lambda: (lambda j: j if j["state"] in ("done", "warning", "failed") else None)(
        c.get("/api/admin/firmware").json()["job"]), 20)
    assert done and done["state"] == "done" and "N8-DMR-Modem" in done["result"]["modem"]
    cfg = c.get("/api/admin/firmware").json()["flash_cfg"]
    assert cfg["method"] == "manual" and cfg["port"] == "/dev/ttyUSB0" and cfg["baud"] == 115200    # remembered


def test_legacy_cleanup_demo(demo):
    c = demo
    d = c.get("/api/admin/legacy").json()
    assert d["present"] and d["possible"] and not d["legacy"]
    r = c.post("/api/admin/legacy/cleanup", json={"dry_run": True}, headers=H).json()
    assert r["job"]["state"] == "done" and r["present"]                      # dry run changes nothing
    assert c.post("/api/admin/legacy/cleanup", json={"dry_run": False}, headers=H).status_code == 400   # confirm
    r = c.post("/api/admin/legacy/cleanup", json={"dry_run": False, "confirm": True}, headers=H).json()
    assert r["job"]["state"] == "done" and r["present"] == [] and not r["possible"]


def test_radio_missing_and_legacy(tmp_path, monkeypatch):
    """Without the radio service the calibration says so clearly; on 1.x (backend=legacy) it asks for the update."""
    appmod = _app(tmp_path, monkeypatch, False)
    monkeypatch.setattr(appmod.Live, "start_radio", lambda self, *a, **k: None)
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        _admin(c)
        r = c.post("/api/admin/cal/start", json={"mode": "rx"}, headers=H)
        assert r.status_code == 503 and "n8radio" in r.json()["error"]
        d = c.get("/api/admin/legacy").json()
        assert not d["possible"]
        assert c.post("/api/admin/legacy/cleanup", json={"dry_run": False, "confirm": True}, headers=H).status_code == 409
    (tmp_path / "backend").write_text("legacy\n")
    appmod = _app(tmp_path, monkeypatch, False)
    monkeypatch.setattr(appmod.Live, "start_mqtt", lambda self, *a, **k: None)
    with TestClient(appmod.app) as c:
        _admin(c)
        r = c.post("/api/admin/cal/start", json={"mode": "rx"}, headers=H)
        assert r.status_code == 409 and "2.0" in r.json()["error"]
        assert c.get("/api/admin/cal").json()["legacy"] is True


def test_gpio_live_state_demo(demo):
    c = demo
    d = c.get("/api/admin/firmware/gpio").json()
    names = [p["name"] for p in d["pins"]]
    assert names == ["TX", "RX", "BOOT0", "RST"] and d["access"]["ok"] and d["fix"].endswith("fix-perms")
    pins = {p["name"]: p for p in d["pins"]}
    assert pins["TX"]["bcm"] == 14 and pins["TX"]["header"] == 8 and pins["BOOT0"]["bcm"] == 20 and pins["RST"]["header"] == 40
    assert pins["BOOT0"]["level"] is False                     # firmware runs: BOOT0 low
    d = c.get("/api/admin/firmware/gpio?boot0=5&nrst=6").json()
    assert [p["bcm"] for p in d["pins"]][2:] == [5, 6]
    assert c.get("/api/admin/firmware/gpio?boot0=40").status_code == 400
    assert c.get("/api/admin/firmware/gpio?boot0=x").status_code == 400


def test_flash_checks_gpio_permissions_first(tmp_path, monkeypatch):
    """Without access to the GPIO pins the update stops before the modem is released or anything is erased."""
    appmod = _app(tmp_path, monkeypatch, False)
    monkeypatch.setattr(appmod.Live, "start_radio", lambda self, *a, **k: None)
    monkeypatch.setattr(appmod.fw, "gpio_access", lambda *a: {"ok": False, "problems": ["the web interface is not in the group gpio"],
                                                               "tool": "pinctrl", "group": False, "devices": []})
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        _admin(c)
        r = c.post("/api/admin/firmware/flash", json={"variant": "hs_hat", "confirm": True,
                   "how": {"method": "gpio", "port": "/dev/ttyAMA0"}}, headers=H)
        assert r.status_code == 400 and "gpio" in r.json()["error"] and "fix-perms" in r.json()["error"]
        assert c.get("/api/admin/firmware").json()["job"].get("state") in (None, "", "idle")


def test_boot0_and_reset_by_hand_demo(demo):
    c = demo
    pins = lambda: {p["name"]: p for p in c.get("/api/admin/firmware/gpio").json()["pins"]}
    assert pins()["BOOT0"]["level"] is False
    assert c.post("/api/admin/firmware/gpio/boot0", json={"high": True}, headers=H).json()["boot0"] is True
    assert pins()["BOOT0"]["level"] is True
    assert c.post("/api/admin/firmware/gpio/boot0", json={"high": False}, headers=H).status_code == 200
    assert pins()["BOOT0"]["level"] is False
    r = None
    for _ in range(40):          # not while a call is on the air
        r = c.post("/api/admin/firmware/gpio/reset", json={}, headers=H)
        if r.status_code == 200:
            break
        time.sleep(0.5)
    assert r.status_code == 200 and pins()["RST"]["level"] is False      # the pulse is visible
    assert _until(lambda: pins()["RST"]["level"] is True, 3)
    audit = c.get("/api/admin/audit").json()
    text = str(audit)
    assert "gpio_boot0" in text and "gpio_reset" in text
    # not while the calibration owns the modem
    c.post("/api/admin/cal/start", json={"mode": "rx"}, headers=H)
    assert c.post("/api/admin/firmware/gpio/boot0", json={"high": True}, headers=H).status_code == 409
    c.post("/api/admin/cal/stop", json={"save": False}, headers=H)


def test_boot0_needs_admin_and_gpio(tmp_path, monkeypatch):
    appmod = _app(tmp_path, monkeypatch, False)
    monkeypatch.setattr(appmod.Live, "start_radio", lambda self, *a, **k: None)
    monkeypatch.setattr(appmod.fw, "gpio_access", lambda *a: {"ok": False, "problems": ["no GPIO tool"], "tool": "", "group": None, "devices": []})
    called = []
    monkeypatch.setattr(appmod.fw, "gpio_set", lambda *a: called.append(a))
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        assert c.post("/api/admin/firmware/gpio/boot0", json={"high": True}, headers=H).status_code in (401, 403)
        _admin(c)
        r = c.post("/api/admin/firmware/gpio/boot0", json={"high": True}, headers=H)
        assert r.status_code == 400 and "fix-perms" in r.json()["error"] and not called
        assert c.post("/api/admin/firmware/gpio/reset", json={}, headers=H).status_code == 400


def test_scan_knows_the_n8_modem_and_resets_it_demo(demo):
    c = demo
    d = c.post("/api/admin/serial/scan", json={}, headers=H).json()
    ports = {p["port"]: p for p in d["ports"]}
    ama = ports["/dev/ttyAMA0"]
    assert ama["modem"]["n8_version"] == "1.0.0" and ama["modem"]["via"] == "n8radio" and ama["reset"] == "gpio"
    assert ports["/dev/ttyACM0"]["modem"]["n8_version"] is None and ports["/dev/ttyACM0"]["reset"] == ""
    assert ports["/dev/serial0"]["reset"] == "" and d["reset_pin"] == 21
    d = c.post("/api/admin/serial/scan", json={"stop_mmdvmhost": True}, headers=H).json()
    ama = next(p for p in d["ports"] if p["port"] == "/dev/ttyAMA0")
    assert ama["modem"]["n8_version"] == "1.0.0" and ama["modem"]["n8"]["reset_cause"]
    assert c.post("/api/admin/serial/reset", json={"port": "/dev/ttyACM0"}, headers=H).status_code == 400
    assert c.post("/api/admin/serial/reset", json={"port": "/etc/passwd"}, headers=H).status_code == 400
    r = None
    for _ in range(40):
        r = c.post("/api/admin/serial/reset", json={"port": "/dev/ttyAMA0"}, headers=H)
        if r.status_code == 200:
            break
        time.sleep(0.5)
    m = r.json()["modem"]
    assert r.status_code == 200 and m["n8_version"] == "1.0.0" and m["n8"]["reset_cause"] == "reset pin" and m["n8"]["uptime"] < 10
    assert "gpio_reset" in str(c.get("/api/admin/audit").json())


def test_serialscan_marks_n8_firmware():
    from n8hotspot import serialscan
    assert serialscan.n8_mark({"description": "MMDVM_HS_Dual_Hat-v1.6.0-N8.1.2.3 20261129 12.2880MHz ADF7021 N8-DMR-Modem"})["n8_version"] == "1.2.3"
    assert serialscan.n8_mark({"description": "MMDVM_HS_Hat-v1.6.1 20231115 14.7456MHz ADF7021 FW by CA6JAU"})["n8_version"] is None
    assert serialscan.n8_mark(None) is None
