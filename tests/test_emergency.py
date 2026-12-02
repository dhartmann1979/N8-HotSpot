"""🆘 N8 Notzugang 1.0 (2.11): Admin-Zugang für den Notfall vom Portal – kommt im verschlüsselten Portal-Feed, nur als Hash."""
import secrets
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from n8hotspot import n8_emergency as n8em, n8feed  # noqa: E402
from tests.test_api import client  # noqa: E402,F401  (fixture)

KEY = "h" * 32
H = {"X-N8": "1"}
HF = {"X-N8": "1", "Content-Type": n8feed.CTYPE}
PW = "Notfall-Passphrase-2026"


def send(c, data, key=KEY):
    blob = n8feed.seal({"path": n8feed.PATH, "ts": time.time(), "id": secrets.token_hex(8), "data": data}, key)
    r = c.post(n8feed.PATH, content=blob, headers=HF)
    return r, (n8feed.unseal(r.content, key)["data"] if r.status_code == 200 else None)


def em(rev, active=True):
    return n8em.payload({"rev": rev, "active": active, "user": "n8-notzugang", "hash": n8em.make_hash(PW) if active else "", "by": "chef"})


def test_emergency_from_portal(client, monkeypatch):  # noqa: F811
    import n8hotspot.app as A
    A.ctx.settings.update({"dashboard.portal_feed": True, "dashboard.portal_key": KEY}, "t")
    monkeypatch.setattr(A, "ip_of", lambda conn: "192.168.79.150")
    assert client.post("/api/auth/login", json={"username": "n8-notzugang", "password": PW}, headers=H).status_code in (400, 401)
    r, _ = send(client, {"emergency": em(10)}, "x" * 32)
    assert r.status_code == 403
    r, d = send(client, {"emergency": em(10)})
    assert r.status_code == 200 and d["emergency"]["rev"] == 10
    assert client.post("/api/auth/login", json={"username": "n8-notzugang", "password": "falsch"}, headers=H).status_code in (400, 401)
    r = client.post("/api/auth/login", json={"username": "n8-notzugang", "password": PW}, headers=H)
    assert r.status_code == 200, r.text
    s = client.get("/api/admin/emergency").json()
    assert s["active"] and s["events"][0]["kind"] == "login"
    assert client.get("/api/admin/settings").status_code == 200          # Admin
    _, d = send(client, {})
    assert d["emergency"]["events"][-1]["kind"] == "login"
    send(client, {"emergency": em(11, active=False)})
    assert client.get("/api/admin/emergency").status_code == 401         # Konto und Sitzung weg
    assert not A.ctx.db.q("SELECT 1 FROM users WHERE username = 'n8-notzugang'")
    send(client, {"emergency": em(10)})                                  # alter Stand: bleibt widerrufen
    assert client.post("/api/auth/login", json={"username": "n8-notzugang", "password": PW}, headers=H).status_code in (400, 401)
