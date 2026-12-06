"""📟 CPS & Funkbetrieb (3.6.0): AFU/PMR446-Regeln nach der Hardware, Frequenzpläne, RepeaterMap, Profile, Funkdienst-Sperre."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from n8hotspot import bandplan as B  # noqa: E402
from n8hotspot.cps import CPS, CPSError  # noqa: E402
from n8hotspot.db import DB  # noqa: E402
from n8hotspot.radio import protocol as P  # noqa: E402
from n8hotspot.radio.modem import ModemError, band_guard  # noqa: E402
from n8hotspot.settings import Settings, SettingsError  # noqa: E402

H = {"X-N8": "1"}


@pytest.fixture
def st(tmp_path):
    db = DB(tmp_path / "t.db")
    s = Settings(db)
    return s, CPS(db, s, "3.6.0")


# ------------------------------------------------------------------ hardware and modes
def test_pmr446_channels_and_power():
    assert len(B.PMR446_CHANNELS) == 16
    assert B.PMR446_CHANNELS[0] == 446_006_250 and B.PMR446_CHANNELS[-1] == 446_193_750
    assert B.est_mw(100) == pytest.approx(20, rel=0.05)             # ADF7021: +13 dBm
    assert B.est_mw(0) == 0 and B.est_mw(50) < B.est_mw(100)
    assert B.est_mw(100) < B.MODES["pmr446"]["limit_mw"]               # a hotspot board can never exceed 500 mW


def test_hardware_bands_like_the_firmware():
    assert B.in_hardware(438_800_000) and B.in_hardware(144_850_000) and B.in_hardware(446_006_250)
    assert not B.in_hardware(149_025_000)                               # Freenet – outside what the hardware can
    assert not B.in_hardware(436_000_000) and not B.in_hardware(145_900_000)   # satellite segments
    ids = {u["id"] for u in B.UNSUPPORTED}
    assert ids == {"freenet", "analog"} and "freenet" not in B.MODES


def test_check_pmr_rules():
    base = {"band.mode": "pmr446", "modem.preset": "hs_hat", "modem.duplex": False, "modem.rx_freq": 446_031_250,
            "modem.tx_freq": 446_031_250, "modem.rf_level": 100, "station.power": 0, "dmr.slot1": False}
    assert B.check(base) == []
    assert "not a DMR446 channel" in B.check({**base, "modem.rx_freq": 438_800_000})[0]
    assert any("simplex only" in p for p in B.check({**base, "modem.duplex": True}))
    assert any("repeater board" in p for p in B.check({**base, "modem.preset": "rpt_usb"}))
    assert any("0 W" in p for p in B.check({**base, "station.power": 1}))
    afu = {**base, "band.mode": "afu", "modem.rx_freq": 436_500_000}
    assert "satellite" in B.check(afu)[0]
    assert B.check({**afu, "modem.preset": "rpt_usb"}) == []           # external radio: the firmware check is not ours
    assert "PMR446" in B.check({**base, "band.mode": "afu"})[0]          # no PMR446 without its limits


def test_switch_remembers_afu(st):
    s, _ = st
    s.update({"modem.rx_freq": "439.9750", "station.power": 2}, "t")
    ch = B.switch(s.all(), "pmr446", 5)
    s.update(ch, "t")
    v = s.all()
    assert v["band.mode"] == "pmr446" and v["modem.rx_freq"] == B.PMR446_CHANNELS[4] and v["station.power"] == 0
    with pytest.raises(SettingsError):
        s.update({"modem.rx_freq": "438.8"}, "t")                      # not a PMR446 channel
    with pytest.raises(SettingsError):
        s.update({"station.power": 1}, "t")
    s.update(B.switch(s.all(), "afu"), "t")
    v = s.all()
    assert v["band.mode"] == "afu" and v["modem.rx_freq"] == 439_975_000 and v["station.power"] == 2
    with pytest.raises(B.BandError):
        B.switch(v, "freenet")
    s.update({"modem.preset": "rpt_usb"}, "t")
    with pytest.raises(B.BandError):
        B.switch(s.all(), "pmr446")


def test_radio_service_refuses_wrong_pmr(tmp_path):
    cfg = P.ModemConfig(band="pmr446", rx_freq=446_006_250, tx_freq=446_006_250, rf_level=100)
    assert band_guard(cfg) == 100
    with pytest.raises(ModemError):
        band_guard(P.ModemConfig(band="pmr446", rx_freq=438_800_000))
    with pytest.raises(ModemError):
        band_guard(P.ModemConfig(band="pmr446", rx_freq=446_006_250, duplex=True))
    with pytest.raises(ModemError):
        band_guard(P.ModemConfig(band="freenet", rx_freq=149_025_000))
    assert band_guard(P.ModemConfig(band="afu", rf_level=80)) == 80
    from n8hotspot import configgen
    from n8hotspot.radio.service import _modem_config
    db = DB(tmp_path / "x.db")
    s = Settings(db)
    s.update(B.switch(s.all(), "pmr446", 2), "t")
    assert _modem_config(configgen.radio_config(s.all())).band == "pmr446"


# ------------------------------------------------------------------ plans and RepeaterMap
def test_csv_and_chirp_import():
    own = B.parse_csv("Name;RX MHz;TX MHz;CC;TS\nOV 1;433,6125;433.6125;3;1\n# Kommentar\nRelais;439.4125;431.8125;1;2\n")
    assert own[0] == {"name": "OV 1", "rx": 433_612_500, "tx": 433_612_500, "cc": 3, "slot": 1, "note": ""}
    assert own[1]["rx"] == 439_412_500 and own[1]["tx"] == 431_812_500
    chirp = B.parse_csv("Location,Name,Frequency,Duplex,Offset,Tone\n1,DB0XX,439.412500,-,7.600000,\n2,S20,145.500000,,0.000000,\n")
    assert chirp[0]["tx"] == 439_412_500 and chirp[0]["rx"] == 431_812_500   # hotspot view: radio sends on rx
    assert chirp[1]["rx"] == chirp[1]["tx"] == 145_500_000
    with pytest.raises(B.BandError):
        B.parse_csv("")
    with pytest.raises(B.BandError):
        B.parse_csv("nur;text\nohne;frequenz\n")


def test_repeatermap_parse_and_conflicts():
    rows = B.parse_repeatermap({"relais": [
        {"call": "DB0AA", "qth": "Nah", "locator": "JO40HC", "mode": "DMR", "tx": "438.800", "rx": "431.200"},
        {"call": "DB0BB", "qth": "Fern", "lat": "53.5", "lon": "10.0", "mode": "FM", "tx": "438.800", "rx": "431.200"},
        {"call": "DB0CC", "mode": "DMR", "tx": "439.000", "rx": "431.400", "lat": 50.1, "lon": 8.7},
        {"call": "kaputt"}]})
    assert len(rows) == 3 and rows[0]["lat"] == pytest.approx(50.1, abs=0.1)
    v = {"modem.rx_freq": 438_800_000, "modem.duplex": False, "station.latitude": 50.11, "station.longitude": 8.68}
    c = B.conflicts(v, rows)
    assert [x["call"] for x in c] == ["DB0AA"] and c[0]["hit"] == ["output"]
    near = B.nearby(v, rows, 50, only_dmr=True)
    assert sorted(x["call"] for x in near) == ["DB0AA", "DB0CC"]
    assert B.locator_to_latlon("JO40") == (50.5, 9.0) and B.locator_to_latlon("xx") is None
    with pytest.raises(B.BandError):
        B.parse_repeatermap({"foo": 1})


def test_plans_mark_what_is_allowed(st):
    s, cps = st
    plans = {p["id"]: p for p in cps.plans()}
    assert set(plans) >= {"pmr446", "afu70", "afu2m"}
    assert all(c["why_not"] for c in plans["pmr446"]["channels"])        # in AFU mode PMR446 needs the mode switch
    s.update(B.switch(s.all(), "pmr446", 1), "t")
    plans = {p["id"]: p for p in cps.plans()}
    assert not any(c["why_not"] for c in plans["pmr446"]["channels"])
    assert all(c["why_not"] for c in plans["afu70"]["channels"])
    changed, c = cps.use_channel("pmr446", 7, "t")
    assert s.get("modem.rx_freq") == B.PMR446_CHANNELS[7]
    with pytest.raises(CPSError):
        cps.use_channel("afu70", 0, "t")


# ------------------------------------------------------------------ profiles
def test_profile_roundtrip(st, tmp_path):
    s, cps = st
    s.update({"station.callsign": "DL0ABC", "network.password": "geheim123", "modem.rx_freq": "433.6125"}, "t")
    cps.save_plan("OV Plan", B.parse_csv("A;433.6125;433.6125;1;2\n"), "csv")
    p = cps.export()
    assert p["format"] == "n8-cps" and "network.password" not in p["settings"] and p["plans"][0]["name"] == "OV Plan"
    assert cps.export(secrets=True)["settings"]["network.password"] == "geheim123"
    json.dumps(p)
    # second hotspot
    db2 = DB(tmp_path / "b.db")
    s2 = Settings(db2)
    c2 = CPS(db2, s2)
    prev = c2.preview(json.dumps(p))
    keys = {r["key"] for r in prev["changes"]}
    assert {"station.callsign", "modem.rx_freq"} <= keys and prev["problems"] == []
    r = c2.apply(p, "t")
    assert s2.get("station.callsign") == "DL0ABC" and s2.get("network.password") == "passw0rd"   # without secrets: unchanged
    assert r["plans"] == 1 and c2.own_plans()[0]["channels"][0]["rx"] == 433_612_500
    with pytest.raises(CPSError):
        c2.read({"format": "x"})
    with pytest.raises(CPSError):
        c2.read({"format": "n8-cps", "version": 99, "settings": {}})
    # PMR profile onto an AFU hotspot: AFU values are remembered
    s.update(B.switch(s.all(), "pmr446", 2), "t")
    pmr = cps.export(name="PMR")
    s2.update({"modem.rx_freq": "439.9750"}, "t")
    c2.apply(pmr, "t")
    assert s2.get("band.mode") == "pmr446" and s2.get("band.afu_rx") == 439_975_000
    # a broken profile changes nothing
    bad = {**pmr, "settings": {**pmr["settings"], "modem.rx_freq": 438_800_000}}
    before = s2.all()
    with pytest.raises(SettingsError):
        c2.apply(bad, "t")
    assert s2.all() == before


def test_stored_profiles(st):
    s, cps = st
    cps.save_profile("Zuhause AFU", who="t")
    assert [p["name"] for p in cps.profiles()] == ["Zuhause AFU"]
    with pytest.raises(CPSError):
        cps.save_profile("<script>")
    assert cps.profile("Zuhause AFU")["settings"]["band.mode"] == "afu"
    assert cps.delete_profile("Zuhause AFU") and not cps.profiles()


# ------------------------------------------------------------------ web
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    import importlib
    import n8hotspot.app as appmod
    appmod = importlib.reload(appmod)
    monkeypatch.setattr(appmod.Live, "start_mqtt", lambda self, *a, **k: None)
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        c.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
        c.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
        c.post("/api/auth/login", json={"username": "n8schicht", "password": "ein-eigenes-pw-1"}, headers=H)
        c.appmod = appmod
        yield c


def test_web_cps(client, monkeypatch):
    d = client.get("/api/admin/cps").json()
    assert d["band"]["mode"] == "afu" and {m["id"] for m in d["band"]["modes"]} == {"afu", "pmr446"}
    assert {u["id"] for u in d["band"]["unsupported"]} == {"freenet", "analog"}
    r = client.post("/api/admin/cps/mode", json={"mode": "pmr446", "channel": 3}, headers=H)
    assert r.status_code == 200 and r.json()["band"]["pmr_channel"] == 3
    files = client.get("/api/admin/config-files").json()
    assert '"mode": "pmr446"' in files["n8radio.json"] and '"rx_freq": 446031250' in files["n8radio.json"]
    assert client.post("/api/admin/cps/mode", json={"mode": "freenet"}, headers=H).status_code == 400
    assert client.post("/api/admin/settings", json={"changes": {"modem.rx_freq": "438.8"}}, headers=H).status_code == 400
    r = client.post("/api/admin/cps/plan/import", json={"name": "OV", "text": "A;446.05625;446.05625;1;2\n"}, headers=H)
    assert r.status_code == 200
    r = client.post("/api/admin/cps/channel", json={"plan": r.json()["id"], "index": 0}, headers=H)
    assert r.status_code == 200 and r.json()["band"]["pmr_channel"] == 5
    # RepeaterMap: file import (online fetch replaced)
    monkeypatch.setattr(client.appmod, "_fetch_repeatermap",
                        lambda: B.parse_repeatermap([{"call": "DB0X", "tx": "446.05625", "rx": "446.05625", "lat": 0, "lon": 0}]))
    r = client.post("/api/admin/cps/repeaters/fetch", json={}, headers=H)
    assert r.status_code == 200 and r.json()["repeaters"]["count"] == 1 and r.json()["repeaters"]["conflicts"]
    r = client.post("/api/admin/cps/repeaters/import", json={"data": {"relais": [{"call": "A", "tx": "439.0"}]}, "file": "x.json"}, headers=H)
    assert r.json()["repeaters"]["count"] == 1
    assert client.get("/api/admin/cps/repeaters?radius=10").json()["total"] == 1
    # profiles
    ex = client.get("/api/admin/cps/export")
    assert ex.status_code == 200 and ".n8cps" in ex.headers["content-disposition"]
    prof = ex.json()
    assert "network.password" not in prof["settings"]
    assert client.post("/api/admin/cps/mode", json={"mode": "afu"}, headers=H).json()["band"]["mode"] == "afu"
    pv = client.post("/api/admin/cps/preview", json={"profile": prof}, headers=H).json()
    assert any(c["key"] == "band.mode" for c in pv["changes"]) and pv["problems"] == []
    r = client.post("/api/admin/cps/apply", json={"profile": prof}, headers=H)
    assert r.status_code == 200 and r.json()["band"]["mode"] == "pmr446"
    assert client.post("/api/admin/cps/profiles/save", json={"name": "Fieldday"}, headers=H).status_code == 200
    assert client.get("/api/admin/cps/profiles/download?name=Fieldday").json()["name"] == "Fieldday"
    assert client.post("/api/admin/cps/profiles/apply", json={"name": "Fieldday"}, headers=H).status_code == 200
    assert client.post("/api/admin/cps/profiles/delete", json={"name": "Fieldday"}, headers=H).json()["profiles"] == []
    assert client.post("/api/admin/cps/apply", json={"profile": {"format": "nope"}}, headers=H).status_code == 400


def test_apply_setup_with_cps(tmp_path, monkeypatch):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    import importlib
    import n8hotspot.app as appmod
    importlib.reload(appmod)
    from n8hotspot import __main__ as m
    prof = {"format": "n8-cps", "version": 1, "name": "PMR", "settings": {
        "band.mode": "pmr446", "modem.rx_freq": 446_018_750, "modem.tx_freq": 446_018_750, "station.power": 0,
        "station.callsign": "DL0CPS"}, "plans": [{"name": "OV", "channels": [{"name": "A", "rx": 446_018_750, "tx": 446_018_750}]}]}
    f = tmp_path / "setup.json"
    f.write_text(json.dumps({"settings": {"modem.preset": "hs_hat", "modem.port": "/dev/ttyAMA0", "modem.duplex": False},
                             "cps": prof}))
    assert m.apply_setup(str(f)) == 0
    v = appmod.ctx.settings.all()
    assert v["band.mode"] == "pmr446" and v["station.callsign"] == "DL0CPS" and v["modem.rx_freq"] == 446_018_750
    assert appmod.ctx.cps.own_plans()[0]["name"] == "OV"
