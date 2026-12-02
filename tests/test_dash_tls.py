"""3.0: live dashboard defaults (ui.dash) and 🔒 HTTPS (n8_tls, “HTTPS only”, admin API)."""
import shutil
import ssl
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from n8hotspot import n8_tls, uiconfig  # noqa: E402
from n8hotspot.settings import SettingsError  # noqa: E402

H = {"X-N8": "1"}
needs_openssl = pytest.mark.skipif(not shutil.which("openssl"), reason="openssl missing")


def test_clean_dash():
    assert uiconfig.clean_dash({}) == {"skin": "n8", "viz": "ber", "layout": "std"}
    assert uiconfig.clean_dash({"skin": "nixie", "viz": "fall", "layout": "desk"}) == {"skin": "nixie", "viz": "fall", "layout": "desk"}
    for bad in ({"skin": "<script>"}, {"viz": "x"}, {"layout": 3}):
        with pytest.raises(SettingsError):
            uiconfig.clean_dash(bad)
    with pytest.raises(SettingsError):
        uiconfig.clean_dash("std")


def test_tls_port(monkeypatch):
    monkeypatch.delenv("N8HS_TLS_PORT", raising=False)
    monkeypatch.setenv("N8HS_PORT", "80")
    assert n8_tls.tls_port() == 443
    monkeypatch.setenv("N8HS_PORT", "18082")
    assert n8_tls.tls_port() == 0                      # demo / development: off unless asked for
    for raw, want in (("8443", 8443), ("0", 0), ("abc", 0), ("70000", 0)):
        monkeypatch.setenv("N8HS_TLS_PORT", raw)
        assert n8_tls.tls_port() == want


@needs_openssl
def test_generate_install_status(tmp_path):
    st = n8_tls.generate(tmp_path, ["localhost", "127.0.0.1", "hotspot", "192.168.1.20"])
    assert st["present"] and st["self_signed"]
    assert len(st["fingerprint"].split(":")) == 32
    assert "192.168.1.20" in st["names"] and "hotspot" in st["names"]
    key = tmp_path / "tls" / "key.pem"
    assert key.stat().st_mode & 0o077 == 0              # private key only for the service
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(tmp_path / "tls" / "cert.pem"), str(key))
    files = n8_tls.ensure(tmp_path)
    assert files and files["ssl_certfile"].endswith("cert.pem")
    # an own certificate: must fit its key, no password-protected key, no garbage
    other = tmp_path / "other"
    n8_tls.generate(other, ["example.org"])
    cert = (other / "tls" / "cert.pem").read_text()
    k2 = (other / "tls" / "key.pem").read_text()
    with pytest.raises(n8_tls.TLSError):
        n8_tls.install(tmp_path, cert, key.read_text())                    # key of another certificate
    with pytest.raises(n8_tls.TLSError):
        n8_tls.install(tmp_path, "hello", "world")
    with pytest.raises(n8_tls.TLSError):
        n8_tls.install(tmp_path, cert, "-----BEGIN ENCRYPTED PRIVATE KEY-----\nx\n-----END ENCRYPTED PRIVATE KEY-----")
    st = n8_tls.install(tmp_path, cert, k2)
    assert not st["self_signed"] and "example.org" in st["names"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    import importlib
    import n8hotspot.app as appmod
    appmod = importlib.reload(appmod)
    monkeypatch.setattr(appmod.Live, "start_mqtt", lambda self, *a, **k: None)
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        c.appmod = appmod
        yield c
    n8_tls.ACTIVE["port"] = 0


def _admin(c):
    c.post("/api/auth/login", json={"username": "n8schicht", "password": "n8schicht"}, headers=H)
    c.post("/api/auth/password", json={"old": "n8schicht", "new": "ein-eigenes-pw-1"}, headers=H)
    c.post("/api/auth/login", json={"username": "n8schicht", "password": "ein-eigenes-pw-1"}, headers=H)


def test_dash_defaults_api(client):
    assert client.get("/api/info").json()["dash"] == {"skin": "n8", "viz": "ber", "layout": "std"}
    assert client.post("/api/admin/ui/dash", json={"skin": "amber"}, headers=H).status_code == 401
    _admin(client)
    r = client.post("/api/admin/ui/dash", json={"skin": "amber", "viz": "smeter", "layout": "cockpit"}, headers=H)
    assert r.status_code == 200 and r.json()["dash"]["skin"] == "amber"
    assert client.get("/api/info").json()["dash"]["layout"] == "cockpit"
    assert client.post("/api/admin/ui/dash", json={"skin": "evil"}, headers=H).status_code == 400


def test_https_only_redirect(client):
    _admin(client)
    # not active: the switch cannot lock anybody out
    assert client.post("/api/admin/tls", json={"https_only": True}, headers=H).status_code == 400
    n8_tls.ACTIVE["port"] = 8443
    # still refused from a plain http page
    assert client.post("/api/admin/tls", json={"https_only": True}, headers=H).status_code == 400
    r = client.post("/api/admin/tls", json={"https_only": True}, headers={**H, "X-Forwarded-Proto": "https"})
    assert r.status_code == 200 and r.json()["https_only"] is True
    # the test client counts as this machine (loopback is excepted) – check the rule itself
    from starlette.requests import Request
    def req(path, host="192.168.1.20", client_ip="192.168.1.50"):
        return Request({"type": "http", "method": "GET", "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": b"a=1",
                        "headers": [(b"host", host.encode())], "client": (client_ip, 5000), "server": (host, 80)})
    m = client.appmod
    r = m._https_redirect(req("/live"))
    assert r.status_code == 308 and r.headers["location"] == "https://192.168.1.20:8443/live?a=1"
    assert m._https_redirect(req("/api/n8/feed")) is None                       # portal feed: sealed anyway
    assert m._https_redirect(req("/live", client_ip="127.0.0.1")) is None        # this machine
    n8_tls.ACTIVE["port"] = 0
    assert m._https_redirect(req("/live")) is None                                # HTTPS not running → never redirect


def test_tg_url_https_only(client):
    _admin(client)
    r = client.post("/api/admin/settings", json={"changes": {"dashboard.tg_url": "file:///etc/passwd"}}, headers=H)
    assert r.status_code == 400
    r = client.post("/api/admin/settings", json={"changes": {"dashboard.tg_url": "http://example.org/tg.json"}}, headers=H)
    assert r.status_code == 400
    from n8hotspot.talkgroups import Talkgroups
    t = Talkgroups.__new__(Talkgroups)
    t._names, t.updated, t.error = {}, 0, ""
    with pytest.raises(ValueError):
        Talkgroups.refresh(t, "file:///etc/passwd")
    assert "https" in t.error
