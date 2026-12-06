"""⚖️ 2.8: Impressum und Datenschutzerklärung (N8 Legal) – öffentlich lesbar, nur für Admins änderbar."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

H = {"X-N8": "1"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    import importlib
    import n8hotspot.app as appmod
    appmod = importlib.reload(appmod)
    monkeypatch.setattr(appmod.Live, "start_mqtt", lambda self, *a, **k: None)
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        yield c


def test_legal_pages_and_admin(client):
    r = client.get("/impressum")
    assert r.status_code == 200 and "Dennis Prohl" in r.text and "info(at)auf-der-nachtschicht.de" in r.text
    assert "FreeRadioID.net" in client.get("/datenschutz").text
    assert client.get("/api/admin/legal").status_code == 401
    client.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
    client.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
    client.post("/api/auth/login", json={"username": "n8schicht", "password": "ein-eigenes-pw-1"}, headers=H)
    assert client.get("/api/admin/legal").json()["warnings"]
    r = client.post("/api/admin/legal", json={"data": {"name": "Erika Muster", "street": "Weg 1", "zip_city": "12345 Ort"}}, headers=H)
    assert r.status_code == 200 and r.json()["warnings"] == [], r.text
    assert "Erika Muster" in client.get("/impressum").text
    assert client.post("/api/admin/legal", json={"data": {"email": "kaputt"}}, headers=H).status_code == 400
    client.post("/api/admin/legal/reset", json={}, headers=H)
    assert "Dennis Prohl" in client.get("/impressum").text


# N8 Legal 1.1 (2.9): vom Portal übernehmen, Export mit ETag · 📰 N8 Ticker über diesen Server
def _login(client):
    client.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
    client.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
    client.post("/api/auth/login", json={"username": "n8schicht", "password": "ein-eigenes-pw-1"}, headers=H)


def test_legal_takes_over_from_portal_and_exports_with_etag(client):
    import n8hotspot.app as appmod
    from n8hotspot import n8_legal
    r = client.get("/api/legal/export")
    assert r.status_code == 200 and r.headers["etag"].startswith('"n8l-')
    again = client.get("/api/legal/export", headers={"If-None-Match": r.headers["etag"]})
    assert again.status_code == 304 and again.content == b""
    assert client.post("/api/admin/legal/sync", json={}, headers=H).status_code == 401
    src = n8_legal.N8Legal(lambda: {"name": "Erika Muster", "street": "Weg 1", "zip_city": "12345 Ort", "email": "erika@example.org",
                                    "confirmed": True}, lambda d: None, system="Portal",
                           sync_load=lambda: {"instance": "p" * 32}, sync_save=lambda d: None)
    calls = []

    def fetch(url, headers):
        calls.append(dict(headers))
        exp = src.export()
        tag = src.etag(exp)
        if headers.get("If-None-Match") == tag:
            return 304, {"etag": tag}, b""
        return 200, {"etag": tag}, n8_legal.json.dumps(exp).encode()
    appmod.LEGAL._fetch = fetch
    _login(client)
    d = client.get("/api/admin/legal").json()
    assert d["sync"]["mode"] == "portal" and d["sync"]["url"] == n8_legal.DEFAULT_SOURCE
    r = client.post("/api/admin/legal/sync", json={}, headers=H).json()
    assert r["last"]["result"] == "updated" and "Erika Muster" in client.get("/impressum").text
    assert "N8-HotSpot" in client.get("/datenschutz").text            # Vorlage bleibt passend zum Hotspot
    assert client.post("/api/admin/legal/sync", json={}, headers=H).json()["last"]["result"] == "unchanged"
    assert calls[-1].get("If-None-Match")
    assert client.post("/api/admin/legal", json={"data": {"name": "X"}}, headers=H).status_code == 400
    r = client.post("/api/admin/legal/source", json={"mode": "local"}, headers=H).json()
    assert r["sync"]["mode"] == "local" and "Dennis Prohl" in client.get("/impressum").text
    assert client.post("/api/admin/legal/source", json={"mode": "x"}, headers=H).status_code == 400


def test_ticker_comes_through_this_server(client):
    import n8hotspot.app as appmod
    seen = []

    def fetch(url, headers):
        seen.append(url)
        return 200, {}, b'{"enabled": true, "items": [{"id": 1, "title": "Hallo"}]}'
    appmod.TICKER._fetch = fetch
    d = client.get("/api/n8/ticker").json()
    assert d["enabled"] and d["items"][0]["title"] == "Hallo" and seen == ["https://www.auf-der-nachtschicht.de/api/portal/ticker"]
    client.get("/api/n8/ticker")
    assert len(seen) == 1
    assert "/static/boot.js" in client.get("/").text and "N8Kit.ticker(" in client.get("/static/boot.js").text and "version: '1.7.0'" in client.get("/static/n8-kit.js").text
