"""📰 Portal feed for the adn-frn-server: only into the local network, encrypted with the sync key (n8hotspot/n8feed.py)."""
import secrets
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from n8hotspot import n8feed  # noqa: E402
from tests.test_api import client  # noqa: E402,F401  (fixture)

KEY = "h" * 32
H = {"X-N8": "1", "Content-Type": n8feed.CTYPE}


def req(key=KEY):
    return n8feed.seal({"path": n8feed.PATH, "ts": time.time(), "id": secrets.token_hex(8), "data": {}}, key)


def test_feed(client, monkeypatch):  # noqa: F811
    import n8hotspot.app as A
    assert client.post(n8feed.PATH, content=req(), headers=H).status_code == 404            # off
    A.ctx.settings.update({"dashboard.portal_feed": True, "dashboard.portal_key": KEY}, "t")
    monkeypatch.setattr(A, "ip_of", lambda conn: "192.168.79.150")                            # the portal in the LAN
    assert client.post(n8feed.PATH, content=req("x" * 32), headers=H).status_code == 403
    r = client.post(n8feed.PATH, content=req(), headers=H)
    assert r.status_code == 200, r.text
    d = n8feed.unseal(r.content, KEY)["data"]
    assert d["system"] == "hotspot" and [k["label"] for k in d["kpis"]][1] == "Calls today"
    monkeypatch.setattr(A, "ip_of", lambda conn: "8.8.8.8")                                   # from the internet: never
    r = client.post(n8feed.PATH, content=req(), headers=H)
    assert r.status_code == 403 and "local network" in r.json()["error"]


@pytest.mark.parametrize("ip,ok", [("192.168.1.2", True), ("10.0.0.1", True), ("127.0.0.1", True), ("::1", True),
                                   ("fd00::1", True), ("::ffff:192.168.1.5", True), ("8.8.8.8", False), ("2a00:1450::1", False), ("x", False)])
def test_is_local(ip, ok):
    assert n8feed.is_local(ip) is ok


def test_network_links_across(client, monkeypatch):  # noqa: F811
    """🔗 The portal sends the links of the N8 network – the hotspot shows them on top of its link menu, with the N8schicht logo."""
    import n8hotspot.app as A
    A.ctx.settings.update({"dashboard.portal_feed": True, "dashboard.portal_key": KEY}, "t")
    monkeypatch.setattr(A, "ip_of", lambda conn: "192.168.79.150")
    links = {"links": [{"system": "frn", "title": "Auf der NachtSchicht", "url": "https://www.example.org"},
                       {"system": "hblink4", "title": "DMR Die N8schicht", "url": "https://dmr.example.org"},
                       {"system": "crosslink", "title": "Crosslink LAN", "url": "http://192.168.79.20:8080", "local": True}]}
    body = n8feed.seal({"path": n8feed.PATH, "ts": time.time(), "id": secrets.token_hex(8), "data": links}, KEY)
    assert client.post(n8feed.PATH, content=body, headers=H).status_code == 200
    items = client.get("/api/info").json()["links"]["items"]
    assert [i["system"] for i in items if i.get("auto") == "n8net"] == ["frn", "hblink4", "crosslink"]   # viewer in the LAN
    assert items[0]["logo"] == "/static/n8logos/frn-mini.svg" and client.get("/static/n8logos/frn.svg").status_code == 200
    monkeypatch.setattr(A, "ip_of", lambda conn: "8.8.8.8")
    items = client.get("/api/info").json()["links"]["items"]
    assert [i["system"] for i in items if i.get("auto") == "n8net"] == ["frn", "hblink4"]              # outside: no LAN address


class _Answer:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return b"{}"


def _check_push(post, pusher, system, key, sent):
    """⚡ Push: das Portal schickt sein Ziel mit, danach meldet sich das System selbst – nur bei Änderung, sonst alle 5 min."""
    target = {"url": "https://www.portal.example/api/n8/feed/push", "id": 3, "min": 1, "beat": 300}
    ok = n8feed.seal({"path": n8feed.PATH, "ts": time.time(), "id": secrets.token_hex(8), "data": {"push": target}}, key)
    assert post(ok).status_code == 200
    pusher.stop()                                             # im Test von Hand ticken
    assert pusher.target["url"] == target["url"] and pusher.target["id"] == 3
    now = time.time() + 5
    pusher.tick(now)
    assert len(sent) >= 1
    rq = sent[-1]
    assert rq.full_url == target["url"] and rq.get_header("X-n8-feed-widget") == "3"
    msg = n8feed.unseal(rq.data, key)
    assert msg["path"] == n8feed.PUSH_PATH and msg["data"]["system"] == system
    n = len(sent)
    assert pusher.tick(now + 2) is False and len(sent) == n   # nichts geändert → nichts gesendet
    assert pusher.tick(now + 301) is True                     # Lebenszeichen nach 5 min


def test_push_to_the_portal_on_change(client, monkeypatch):  # noqa: F811
    import n8hotspot.app as A
    A.ctx.settings.update({"dashboard.portal_feed": True, "dashboard.portal_key": KEY}, "t")
    monkeypatch.setattr(A, "ip_of", lambda conn: "192.168.79.150")
    sent = []
    monkeypatch.setattr(n8feed.urllib.request, "urlopen", lambda rq, timeout=None, context=None: (sent.append(rq), _Answer())[1])
    _check_push(lambda b: client.post(n8feed.PATH, content=b, headers=H), A._feed_pusher, "hotspot", KEY, sent)
