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
