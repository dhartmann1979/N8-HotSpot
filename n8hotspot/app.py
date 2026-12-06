"""
N8-Hotspot web application (FastAPI).

Environment:
  N8HS_DATA      data directory (database, generated ini files, DMRIds.dat); default <repo>/data
  N8HS_BIND      listen address, default 0.0.0.0
  N8HS_PORT      web port, default 80
  N8HS_DEMO      1 = demo mode (no modem: simulated traffic, modem and DMR server simulators)
  N8HS_BOOT0 / N8HS_NRST  GPIO pins of the modem's STM32 for firmware updates (default 20 / 21)
"""
from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import logging
import json
import os
import re
import secrets
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import n8_security as _sec
from . import __version__, configgen, demo, n8feed, permcheck, siteicons, stats, updater
from .auth import Auth, AuthError, DEFAULT_PASSWORD, DEFAULT_USER, hash_password
from .db import DB
from .freeradioid import FreeRadioID
from .idlist import IdList
from .talkgroups import Talkgroups
from .uiconfig import UIConfig
from .live import Live
from .radio import flash as fw
from .radio.ipc import IPCClient
from .n8_admin import N8Admin
from . import bandplan
from .cps import CPS, CPSError
from .settings import BY_KEY, MASTER_PRESETS, MODEM_PRESETS, Settings, SettingsError, hotspot_id, tg_names
from .system import SERVICES, System

log = logging.getLogger("n8hotspot")
ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
DATA = Path(os.environ.get("N8HS_DATA", ROOT / "data"))
DEMO = os.environ.get("N8HS_DEMO", "") not in ("", "0")
COOKIE = "n8hs_session"
FIRMWARE_DIR = ROOT / "firmware" / "bin"
MAX_UPLOAD = fw.MAX_IMAGE_BIG


class Ctx:
    def __init__(self):
        DATA.mkdir(parents=True, exist_ok=True)
        self.db = DB(DATA / "n8hotspot.db")
        self.auth = Auth(self.db)
        self.settings = Settings(self.db)
        self.cps = CPS(self.db, self.settings, __version__)
        self.ids = IdList(self.db, DATA)
        self.frid = FreeRadioID(self.db)
        self.tgs = Talkgroups(self.db)
        self.live = Live(self.db, self.lookup)
        self.system = System(demo=DEMO)
        # the radio service n8radio (2.0) – or MMDVMHost/DMRGateway until the update finished (legacy)
        self.radio = IPCClient(str(DATA / "radio.sock"))
        self.legacy = configgen.legacy_active(DATA) and not DEMO
        self.flash: Dict[str, Any] = {"state": "idle"}
        self.cleanup: Dict[str, Any] = {"state": "idle"}
        self.demo_radio: Any = None
        self.sockets: Dict[WebSocket, Dict[str, Any]] = {}
        self.services: Dict[str, str] = {}
        self.restart_needed = False
        self.ui = UIConfig(self.db)
        self.icons = siteicons.IconCache(DATA / "n8hotspot.db")
        self.update_lock = asyncio.Lock()
        self.update_last_try = 0.0
        # Dienste, Berechtigungen und „Update jetzt“ – gemeinsames N8 Admin-Kit (scripts/n8-admin.sh, läuft als root per sudo)
        self.n8 = N8Admin(DATA, demo=DEMO)
        if DEMO and not (DATA / "n8-admin.json").exists():      # Demo: was n8-admin.sh sudo-setup schreiben würde
            import json as _json
            units = [("n8radio.service", "Funkdienst n8radio (Modem, DMR-Server, GPS, D-APRS)", ["start", "stop", "restart", "enable", "disable"]),
                     ("n8hotspot.service", "Weboberfläche", ["restart", "enable"]),
                     ("n8hotspot-update.path", "Update-Auslöser („Update jetzt“)", ["start", "stop", "restart", "enable", "disable"])]
            (DATA / "n8-admin.json").write_text(_json.dumps({
                "version": 1, "name": "N8-Hotspot", "id": "n8hotspot", "systemctl": "/usr/bin/systemctl",
                "self": "/opt/n8hotspot/scripts/n8-admin.sh", "update_unit": "n8hotspot-update.service",
                "request": str(DATA / "update.request"), "log": str(DATA / "update.log"), "result": str(DATA / "update.result"),
                "units": [{"unit": u, "label": label, "actions": a} for u, label, a in units]}), "utf-8")

    def lookup(self, rid: int) -> Dict[str, Any]:
        """Callsign/name/place from the ID list, completed by FreeRadioID; 'frid' = registered there."""
        d = dict(self.ids.lookup(rid))
        if rid and self.frid.is_registered(rid):
            info = self.frid.info(self.frid.avatar_id(rid)) or {}
            for k in ("callsign", "name", "city", "country"):
                if not d.get(k) and info.get(k):
                    d[k] = info[k]
            d["frid"] = True
        return d

    def tg_names(self) -> Dict[int, str]:
        """Talkgroup names: the N8schicht list, overridden/completed by the own names."""
        names = dict(self.tgs.names()) if self.settings.get("dashboard.tg_list") else {}
        names.update(tg_names(self.settings.get("dashboard.tg_names")))
        return names

    def refresh_ids(self) -> Dict[str, Any]:
        """ID list (CSV) and the FreeRadioID registered IDs (blocking; runs in a thread)."""
        out: Dict[str, Any] = {}
        if self.settings.get("dashboard.tg_list"):
            try:
                out["talkgroups"] = self.tgs.refresh(self.settings.get("dashboard.tg_url"))
            except Exception as e:
                out["tg_error"] = str(e)
        out["ids"] = self.ids.refresh(self.settings.get("dashboard.idlist_url"))
        if self.settings.get("frid.ids"):
            try:
                out["frid"] = self.frid.refresh_registered()
                rows = [(r["id"], r["callsign"], r["name"], r["city"], r["country"])
                        for r in self.db.q("SELECT * FROM frid_ids")]
                out["frid_added"] = self.ids.merge(rows)
            except Exception as e:
                out["frid_error"] = str(e)
        return out

    def cal_running(self) -> bool:
        return bool(self.live.cal.get("active"))

    async def radio_req(self, cmd: str, args: Optional[Dict[str, Any]] = None, timeout: float = 10.0) -> Any:
        """A request to the radio service; its errors become readable HTTP errors."""
        if self.legacy:
            raise HTTPError(409, "This needs the radio service of N8-Hotspot 2.0 – the update has not switched over yet "
                                 "(Admin → System → Update, or: sudo /opt/n8hotspot/scripts/n8-admin.sh update).")
        try:
            return await self.radio.request(cmd, args or {}, timeout)
        except (OSError, ConnectionError, asyncio.TimeoutError):
            raise HTTPError(503, "The radio service n8radio does not answer (Admin → System → Services).")
        except RuntimeError as e:
            raise HTTPError(409, str(e))


ctx: Optional[Ctx] = None
# 🛡️ 3.5: scripts only from this server – the pages have no inline scripts or handlers any more (static/app.js: data-click …).
# n8_security.py is the same file in every N8 system and still allows 'unsafe-inline'; the hotspot tightens it here.
CSP = _sec.CSP.replace("script-src 'self' 'unsafe-inline'", "script-src 'self'")
assert "unsafe-inline" not in CSP.split("style-src")[0]
app = FastAPI(title="N8-Hotspot", **{"docs_url": None, "redoc_url": None, "openapi_url": None, **_sec.FASTAPI_KWARGS})


class HTTPError(Exception):
    def __init__(self, status: int, msg: str):
        self.status, self.msg = status, msg


@app.exception_handler(HTTPError)
async def _http_error(request: Request, exc: HTTPError):
    return JSONResponse({"error": exc.msg}, status_code=exc.status)


@app.exception_handler(AuthError)
async def _auth_error(request: Request, exc: AuthError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(SettingsError)
async def _settings_error(request: Request, exc: SettingsError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(CPSError)
async def _cps_error(request: Request, exc: CPSError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(bandplan.BandError)
async def _band_error(request: Request, exc: bandplan.BandError):
    return JSONResponse({"error": str(exc)}, status_code=400)


from .n8_guard import Guard, LoginGuard  # noqa: E402
app.add_middleware(Guard, api_per_min=1200, page_per_min=600, auth_per_min=30, max_body=4 * 1024 * 1024)   # 3.0: largest body = firmware (2 MB)
LOGIN_GUARD = LoginGuard()


from . import n8_tls  # noqa: E402
_TLS_ONLY = {"on": None}          # cache of ui.tls.https_only (None = not read yet)
_HOST_RE = re.compile(r"^[A-Za-z0-9.\-]{1,253}$|^\[[0-9A-Fa-f:.]{2,45}\]$")


def _is_loopback(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def _https_redirect(request: Request) -> Optional[Response]:
    """🔒 “HTTPS only”: plain HTTP is redirected to the HTTPS port – except from this machine and for the portal feed
    (end-to-end encrypted with the sync key; the portal must not trip over the self-signed certificate)."""
    if request.url.scheme != "http" or not n8_tls.ACTIVE["port"] or ctx is None:
        return None
    if _TLS_ONLY["on"] is None:
        _TLS_ONLY["on"] = bool(ctx.ui.get("tls")["https_only"])
    if not _TLS_ONLY["on"] or request.url.path.startswith("/api/n8/feed") or _is_loopback(ip_of(request)):
        return None
    host = (request.url.hostname or "").strip()
    host = f"[{host}]" if ":" in host and not host.startswith("[") else host
    if not _HOST_RE.match(host):
        return None
    port = n8_tls.ACTIVE["port"]
    url = f"https://{host}{'' if port == 443 else ':' + str(port)}{request.url.path}" + (f"?{request.url.query}" if request.url.query else "")
    return RedirectResponse(url, status_code=308)


@app.middleware("http")
async def _mw(request: Request, call_next):
    redirect = _https_redirect(request)
    if redirect is not None:
        return redirect
    if request.url.path.startswith("/api/") and request.method in ("POST", "PUT", "PATCH", "DELETE") \
            and request.headers.get("x-n8") != "1":
        return JSONResponse({"error": "Missing X-N8 header."}, status_code=403)
    if request.url.path.startswith("/api/admin/") and request.method in ("POST", "PUT", "PATCH", "DELETE"):
        u = user_of(request)
        if u and u.get("default_pw"):             # factory login: first an own password (👤 → My account)
            return JSONResponse({"error": "Please set your own password first (👤 → My account)."}, status_code=403)
    resp = await call_next(request)
    _sec.headers(resp, https=_sec.is_https(request), csp=CSP)
    if request.url.path.startswith("/api/"):
        resp.headers.setdefault("Cache-Control", "no-store")
    return resp


# ---------------------------------------------------------------- helpers
def ip_of(conn) -> str:
    return conn.client.host if conn.client else ""


def user_of(conn) -> Optional[Dict[str, Any]]:
    return ctx.auth.session_user(conn.cookies.get(COOKIE))


def public() -> bool:
    return bool(ctx.settings.get("dashboard.public"))


def need_view(request: Request) -> Optional[Dict[str, Any]]:
    u = user_of(request)
    if not u and not public():
        raise HTTPError(401, "Please log in.")
    return u


def need_admin(request: Request) -> Dict[str, Any]:
    u = user_of(request)
    if not u:
        raise HTTPError(401, "Please log in.")
    if u["role"] != "admin":
        raise HTTPError(403, "Admins only.")
    return u


MAX_JSON = 2 * 1024 * 1024


async def body(request: Request) -> Dict[str, Any]:
    """JSON body of a request – read with a cap (3.0: also chunked requests without Content-Length stay small)."""
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_JSON:
            raise HTTPError(413, "Request too large.")
    try:
        b = json.loads(bytes(raw) or b"null")
    except Exception:
        raise HTTPError(400, "Invalid request.")
    if not isinstance(b, dict):
        raise HTTPError(400, "Invalid request.")
    return b


async def broadcast(ev: Dict[str, Any], admin_only: bool = False) -> None:
    """Send an event to all live sockets – serialised once, sent in parallel; a socket that does not take it within
    5 s (stuck phone, bad Wi-Fi) is dropped instead of holding up everybody else (3.0)."""
    is_log = ev.get("type") == "log"
    targets = [ws for ws, meta in list(ctx.sockets.items()) if not ((admin_only or is_log) and not meta.get("admin"))]
    if not targets:
        return
    text = json.dumps(ev, ensure_ascii=False, default=str)

    async def one(ws):
        try:
            await asyncio.wait_for(ws.send_text(text), 5)
            return None
        except Exception:
            return ws
    for ws in await asyncio.gather(*(one(w) for w in targets)):
        if ws is not None:
            ctx.sockets.pop(ws, None)
            try:
                await ws.close()
            except Exception:
                pass


async def close_anonymous_sockets() -> None:
    """Dashboard switched to private: visitors without login lose the live feed at once."""
    for ws, meta in list(ctx.sockets.items()):
        if not meta.get("user"):
            ctx.sockets.pop(ws, None)
            try:
                await ws.close(code=4401)
            except Exception:
                pass


def write_config() -> Dict[str, bool]:
    return configgen.write_all(ctx.settings.all(), DATA)


async def apply_radio() -> bool:
    """New settings for the radio service: n8radio reloads its file without a restart (the modem stays open
    when nothing of it changed); legacy: restart MMDVMHost and DMRGateway."""
    if DEMO:
        return True
    if ctx.legacy:
        ok = True
        for svc in ("dmrgateway", "mmdvmhost"):
            ok = (await svc_ctl(svc, "restart"))["rc"] == 0 and ok
        return ok
    try:
        await ctx.radio.request("reload", {}, 20)
        return True
    except Exception as e:
        log.warning(f"radio reload failed: {e}")
        return (await svc_ctl("n8radio", "restart"))["rc"] == 0


def station_info() -> Dict[str, Any]:
    s = ctx.settings.all()
    duplex = bool(s["modem.duplex"])
    return {
        "title": s["dashboard.title"], "callsign": s["station.callsign"], "dmr_id": s["station.dmr_id"],
        "hotspot_id": hotspot_id(s), "location": s["station.location"], "rx_freq": s["modem.rx_freq"],
        "tx_freq": s["modem.tx_freq"] if duplex else s["modem.rx_freq"], "duplex": duplex,
        "color_code": s["dmr.color_code"], "slot1": duplex and s["dmr.slot1"], "slot2": s["dmr.slot2"],
        "network": s["network.name"] if s["network.enabled"] else "", "network_host": s["network.host"],
        "modem": MODEM_PRESETS.get(s["modem.preset"], ("",))[0], "public": s["dashboard.public"],
        "tg_names": {str(k): v for k, v in ctx.tg_names().items()},
        "version": __version__, "demo": DEMO, "avatars": bool(s["frid.avatars"]),
    }


# ---------------------------------------------------------------- pages & public API
_BG_TASKS: Set[asyncio.Task] = set()


def _keep(task: asyncio.Task) -> asyncio.Task:
    """asyncio holds tasks only weakly: background loops need a reference or the garbage collector ends them."""
    _BG_TASKS.add(task)
    task.add_done_callback(_BG_TASKS.discard)
    return task


_STATIC_V = re.compile(r'(/static/[\w.-]+\.(?:js|css))\?v=[\w.-]+')


@app.get("/")
async def index():
    # every own script and stylesheet with the program version as cache key: after an update the browser
    # loads the new files instead of mixing old cached scripts with the new server (was a fixed ?v=1.12.1)
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    html = _STATIC_V.sub(lambda m: f"{m.group(1)}?v={__version__}", html)
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})


# ⚖️ 2.8: Impressum und Datenschutzerklärung (N8 Legal, gleich in allen N8-Systemen) – gepflegt unter 🎨 Darstellung
from . import n8_legal as _n8legal  # noqa: E402


def _kv_load(key):
    ctx.db.x("CREATE TABLE IF NOT EXISTS n8_kv (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    rows = ctx.db.q("SELECT value FROM n8_kv WHERE key = ?", (key,))
    return json.loads(rows[0]["value"]) if rows else None


def _kv_save(key, d):
    ctx.db.x("CREATE TABLE IF NOT EXISTS n8_kv (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    ctx.db.x("INSERT INTO n8_kv (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
             (key, json.dumps(d, ensure_ascii=False)))


def _legal_load():
    return _kv_load("n8.legal")


def _legal_save(d):
    _kv_save("n8.legal", d)


# N8 Legal 1.1 (2.9): Angaben standardmäßig vom N8-Portal übernehmen (abschaltbar mit „Eigene Angaben“), Zustand in n8_kv
LEGAL = _n8legal.N8Legal(_legal_load, _legal_save, system="N8-HotSpot", features={"accounts", "radio", "avatars", "stats"},
                         sync_load=lambda: _kv_load("n8.legal.sync"), sync_save=lambda d: _kv_save("n8.legal.sync", d))

# 📰 N8 Ticker (2.9): Schlagzeilen des N8-Portals (gleiche Adresse wie die Quelle von Impressum & Datenschutz) über diesen Server
from . import n8_ticker as _n8ticker  # noqa: E402
TICKER = _n8ticker.N8Ticker(lambda: LEGAL.sync_state().get("url") or _n8legal.DEFAULT_SOURCE)


@app.get("/api/n8/ticker")
async def n8_ticker_get():
    return JSONResponse(await asyncio.to_thread(TICKER.get), headers={"Cache-Control": "public, max-age=60"})


@app.get("/api/legal/export")
async def legal_export(request: Request):
    """N8 Legal 1.1: Angaben für andere N8-Systeme – mit ETag; unverändert → 304 ohne Inhalt."""
    exp = LEGAL.export()
    tag = LEGAL.etag(exp)
    hdr = {"ETag": tag, "Cache-Control": "no-cache"}
    if tag in [x.strip() for x in (request.headers.get("if-none-match") or "").split(",")]:
        return Response(status_code=304, headers=hdr)
    return Response(json.dumps(exp, ensure_ascii=False), media_type="application/json", headers=hdr)


@app.post("/api/admin/legal/source")
async def admin_legal_source(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        r = LEGAL.sync_set(b.get("mode"), b.get("url"))
    except _n8legal.LegalError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("legal_changed", u["username"], "Impressum & Datenschutz: " + (
        "vom Portal übernehmen" if r["sync"]["mode"] == "portal" else "eigene Angaben") + f" ({r['sync']['url']})", ip_of(request))
    if r["sync"]["mode"] == "portal":
        res = await asyncio.to_thread(LEGAL.sync)
        r = dict(LEGAL.admin_get(), last=res)
    return r


@app.post("/api/admin/legal/sync")
async def admin_legal_sync(request: Request):
    need_admin(request)
    res = await asyncio.to_thread(LEGAL.sync)
    return dict(LEGAL.admin_get(), last=res)


async def _legal_sync_loop():
    """Stündlich beim Portal nachsehen – bedingter Abruf, ohne Änderung wird nichts übertragen (304)."""
    import random
    await asyncio.sleep(90 + random.randint(0, 240))
    while True:
        try:
            res = await asyncio.to_thread(LEGAL.sync)
            if res.get("result") in ("updated", "kept_local"):
                log.info("Impressum & Datenschutz vom Portal: %s", res["result"])
            elif res.get("result") == "error":
                log.warning("Impressum & Datenschutz: %s", res.get("error"))
        except Exception as e:  # noqa: BLE001
            log.warning("Impressum & Datenschutz: Abgleich fehlgeschlagen: %s", e)
        await asyncio.sleep(3600 + random.randint(0, 300))


@app.on_event("startup")
async def _start_legal_sync():
    if not DEMO and "pytest" not in sys.modules:
        asyncio.create_task(_legal_sync_loop())     # ⚖️ Impressum & Datenschutz vom Portal (stündlich)


def _legal_page(kind: str) -> Response:
    html = LEGAL.page(kind, css=[f"/static/{x}?v={__version__}" for x in ("app.css", "n8-theme.css", "n8-light.css", "n8-kit.css")],
                      js=[f"/static/n8-theme.js?v={__version__}"], title="N8-HotSpot", icon="/static/n8schicht-icon.svg")
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})


@app.get("/impressum")
async def impressum_page():
    return _legal_page("impressum")


@app.get("/datenschutz")
async def datenschutz_page():
    return _legal_page("datenschutz")


@app.get("/api/legal")
async def legal_public():
    return LEGAL.public()


# ---------------------------------------------------------------- 🆘 N8 Notzugang 1.0 (2.11, gleich in allen N8-Systemen)
# Admin-Zugang für den Notfall, festgelegt im N8-Portal und mit dem Portal-Feed verteilt (verschlüsselt und signiert mit dem
# Sync-Schlüssel, nur der Hash). Beim ersten Gebrauch entsteht ein Admin-Konto mit seinem Namen; der Widerruf löscht es.
from . import n8_emergency as _n8em  # noqa: E402


def _em_ensure(name: str) -> bool:
    rows = ctx.db.q("SELECT id FROM users WHERE username = ?", (name,))
    if rows:
        ctx.db.x("UPDATE users SET role = 'admin', disabled = 0 WHERE id = ?", (rows[0]["id"],))
        return False
    ctx.db.x("INSERT INTO users (username, password_hash, role, display_name, created_at) VALUES (?,?,?,?,?)",
             (name, hash_password(secrets.token_urlsafe(24)), "admin", "🆘 Notzugang", time.time()))
    return True


def _em_drop(name: str) -> None:
    rows = ctx.db.q("SELECT id FROM users WHERE username = ?", (name,))
    if rows:
        ctx.db.x("DELETE FROM sessions WHERE user_id = ?", (rows[0]["id"],))
        ctx.db.x("DELETE FROM users WHERE id = ?", (rows[0]["id"],))


EMERGENCY = _n8em.N8Emergency(lambda: _kv_load("n8.emergency"), lambda d: _kv_save("n8.emergency", d), system="N8-HotSpot",
                              ensure_user=_em_ensure, drop_user=_em_drop,
                              log=lambda lv, t: ctx.auth.audit("emergency", "", t[:400], ""))


@app.get("/api/admin/emergency")
async def admin_emergency(request: Request):
    need_admin(request)
    return EMERGENCY.status()


@app.post("/api/admin/emergency")
async def admin_emergency_set(request: Request):
    u = need_admin(request)
    b = await body(request)
    out = await asyncio.to_thread(EMERGENCY.set_accept, bool(b.get("accept", True)))
    ctx.auth.audit("emergency_accept" if out["accept"] else "emergency_refused", u["username"], "", ip_of(request))
    return out


@app.get("/api/admin/legal")
async def admin_legal_get(request: Request):
    need_admin(request)
    return LEGAL.admin_get()


@app.post("/api/admin/legal")
async def admin_legal_set(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        r = LEGAL.admin_set(b.get("data") or {})
    except _n8legal.LegalError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("legal_changed", u["username"], "Impressum & Datenschutz gespeichert", ip_of(request))
    return r


@app.post("/api/admin/legal/reset")
async def admin_legal_reset(request: Request):
    u = need_admin(request)
    r = LEGAL.admin_reset()
    ctx.auth.audit("legal_changed", u["username"], "Impressum & Datenschutz auf Vorgaben zurückgesetzt", ip_of(request))
    return r


@app.get("/api/info")
async def api_info(request: Request):
    u = user_of(request)
    info = station_info()
    # 🔑 factory login n8schicht / n8schicht still active → the login window shows it (fresh image: setup goes on in the browser)
    factory = factory_login_active()
    if not u and not info["public"]:
        return {"title": info["title"], "public": False, "user": None, "login_required": True, "factory_login": factory,
                **ui_public(n8feed.is_local(ip_of(request)))}
    return {**info, "user": u, "default_login": bool(u and u.get("default_pw")), "factory_login": factory,
            "setup_needed": bool(u and u["role"] == "admin" and setup_needed()),
            **ui_public(n8feed.is_local(ip_of(request)))}


def setup_needed() -> bool:
    """🚀 Fresh hotspot: callsign and DMR ID are still the defaults → the web interface opens the setup assistant."""
    s = ctx.settings.all()
    return str(s["station.callsign"]).upper() == "N0CALL" or int(s["station.dmr_id"]) == 1234567


def factory_login_active() -> bool:
    """True while the factory user n8schicht still has the factory password (it is shown on the login screen then)."""
    try:
        return bool(ctx.db.q("SELECT 1 FROM users WHERE default_pw = 1 AND disabled = 0"))
    except Exception:
        return False


# ---------------------------------------------------------------- appearance, links, updates
_netlinks = n8feed.NetLinks(DATA / "n8net.json")     # 🔗 links of the N8 network – the portal of the adn-frn-server sends them


def ui_public(viewer_local: bool = False) -> Dict[str, Any]:
    """Colour scheme, link menu and version: needed before login (the login page uses the theme too).
    On top of the link menu, across like Master & Backup: the other systems of the N8 network with their N8schicht logo."""
    links = ctx.ui.get("links")
    def key(i):
        k = siteicons.key_for(i["url"]) if i.get("site_icon") else None
        return k if k and (not DEMO or ctx.icons.cached(k)) else None
    items = [{**i, "icon_key": key(i)} for i in links["items"]]
    net = _netlinks.items(viewer_local)
    if net:
        have = {n["url"].rstrip("/") for n in net}
        items = net + [i for i in items if i["url"].rstrip("/") not in have]
        links = {**links, "enabled": True}
    v = updater.local_version()
    return {"theme": ctx.ui.get("theme"), "links": {**links, "items": items}, "dash": ctx.ui.get("dash"),
            "build": {"version": v["version"] or __version__, "commit": v["short"], "date": v["date"]}}


def link_icon_urls() -> list:
    return [i["url"] for i in ctx.ui.get("links")["items"] if i.get("site_icon")]


async def refresh_link_icons(force: bool = False) -> None:
    if DEMO and not os.environ.get("N8HS_FETCH_ICONS"):
        # demo without internet: the N8schicht logo stands in for the site icon of dmr.die-n8schicht.de
        ctx.icons.store("https://dmr.die-n8schicht.de", (STATIC / "n8schicht-icon-192.png").read_bytes(), "image/png")
        return
    try:
        await asyncio.to_thread(ctx.icons.refresh_many, link_icon_urls(), force)
    except Exception as e:      # never fatal
        log.debug(f"link icons: {e}")


@app.get("/api/link-icon/{key}")
async def link_icon(key: str):
    """Site icon of a configured link (from the SQLite cache; fetched once when missing)."""
    urls = {siteicons.key_for(u): u for u in link_icon_urls()}
    if key not in urls:
        raise HTTPError(404, "unknown link")
    hit = ctx.icons.cached(key)
    if hit is None and not DEMO:
        await asyncio.to_thread(ctx.icons.refresh_one, urls[key])
        hit = ctx.icons.cached(key)
    if not hit:
        raise HTTPError(404, "no icon")
    return Response(hit["data"], media_type=hit["content_type"],
                    headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff",
                             "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})


@app.get("/api/admin/ui")
async def get_ui(request: Request):
    need_admin(request)
    links = ctx.ui.get("links")
    return {"theme": ctx.ui.get("theme"), "links": links, "update": ctx.ui.get("update"), "dash": ctx.ui.get("dash"),
            "icons": {i["url"]: ctx.icons.status(siteicons.key_for(i["url"]) or "") for i in links["items"]
                      if i.get("site_icon")}}


@app.post("/api/admin/ui/{name}")
async def set_ui(name: str, request: Request):
    u = need_admin(request)
    if name not in ("theme", "links", "update", "dash"):
        raise HTTPError(404, "unknown")
    v = ctx.ui.set(name, await body(request), u["username"])
    ctx.auth.audit("ui_changed", u["username"], name, ip_of(request))
    if name == "links":
        asyncio.ensure_future(refresh_link_icons(force=True))
    await broadcast({"type": "ui", **ui_public()})
    return {"ok": True, name: v}


@app.post("/api/admin/site-icons/refresh")
async def admin_refresh_site_icons(request: Request):
    u = need_admin(request)
    await refresh_link_icons(force=True)
    links = ctx.ui.get("links")["items"]
    statuses = [ctx.icons.status(siteicons.key_for(item["url"]) or "") for item in links if item.get("site_icon")]
    cached = sum(bool(status and status["ok"]) for status in statuses)
    unavailable = len(statuses) - cached
    ctx.auth.audit("site_icons_refresh", u["username"], f"{cached} cached, {unavailable} unavailable", ip_of(request))
    return {"ok": True, "total": len(statuses), "cached": cached, "unavailable": unavailable}


def _update_cfg() -> Dict[str, Any]:
    return ctx.ui.get("update")


async def update_check(force: bool = False) -> Dict[str, Any]:
    c = _update_cfg()
    return await asyncio.to_thread(updater.check, c["repo"], c["branch"], c["interval_hours"] * 3600, force)


@app.get("/api/admin/update")
async def admin_update(request: Request, force: bool = False):
    need_admin(request)
    c = _update_cfg()
    if not c["enabled"] and not force:
        return {"enabled": False, "available": False, "local": updater.local_version(), "config": c}
    res = await update_check(force)
    try:
        import pwd
        owner = pwd.getpwuid(updater.REPO_ROOT.stat().st_uid).pw_name
    except Exception:
        owner = ""
    return {"enabled": c["enabled"], **res, "config": c, "can_install": bool(res["local"].get("commit")),
            "result": ctx.n8.update_state().get("result"), "kit": ctx.n8.ready,
            "permissions": await permissions(),
            "systemd": bool(os.environ.get("INVOCATION_ID")), "origin": await asyncio.to_thread(updater.origin_url),
            "path": str(updater.REPO_ROOT), "owner": owner, "demo": DEMO}


async def run_update(expected: str, who: str, ip: str) -> Dict[str, Any]:
    """Shared by "Update now" and auto mode.

    Ab 1.5.0 (N8 Admin-Kit eingerichtet): nur die Anforderung schreiben – n8hotspot-update.path startet als root
    scripts/n8-admin.sh update --auto (vorspulen, Pakete, Dienste, ini-Dateien, Rechte, Neustart, Prüfung, sonst zurück).
    Ohne Kit (Update von 1.4.x, bevor fix-perms lief): der alte Weg als Dienst-Benutzer."""
    async with ctx.update_lock:
        ctx.update_last_try = time.time()
        c = _update_cfg()
        if ctx.n8.ready or DEMO:
            ok, msg = ctx.n8.request_update()
            if not ok:
                raise HTTPError(409, msg)
            ctx.auth.audit("update", who, f"angefordert ({(expected or '')[:7]})", ip)
            log.info(f"⬆️ Update requested by {who} (n8-admin.sh)")
            return {"changed": True, "files": [], "steps": [], "restart": "n8", "message": msg}
        try:
            res = await asyncio.to_thread(updater.install, c["branch"], expected)
        except updater.UpdateError as e:
            ctx.auth.audit("update_failed", who, str(e)[:200], ip)
            raise HTTPError(409, str(e))
        if not res["changed"]:
            return {**res, "steps": [], "restart": "none"}
        steps = []
        if res["requirements_changed"]:
            err = await asyncio.to_thread(updater.pip_install)
            steps.append({"step": "Python packages", "ok": not err, "detail": err})
        if res.get("config_changed") or c["restart_radio"]:
            try:
                write_config()
                steps.append({"step": "Configuration written", "ok": True, "detail": ""})
            except Exception as e:
                steps.append({"step": "Configuration written", "ok": False, "detail": str(e)[:200]})
            if c["restart_radio"] and not DEMO:
                ok = await apply_radio()
                steps.append({"step": "radio part restarted", "ok": ok, "detail": "" if ok else "sudo rule missing?"})
        perms = await permissions()
        if not perms["ok"]:
            steps.append({"step": "Permissions", "ok": False,
                          "detail": f"{perms['problems']} problem(s) – run once on the console: {perms['fix']}"})
        if any(f.startswith(("systemd/", "scripts/")) for f in res["files"]):
            steps.append({"step": "Service files changed", "ok": False,
                          "detail": f"they need root – run once on the console: {perms['fix']}"})
        ctx.auth.audit("update", who, f"{res['old'][:7]} → {res['new'][:7]}", ip)
        log.info(f"⬆️ Updated by {who}: {res['old'][:7]} → {res['new'][:7]} ({len(res['files'])} files)")
        how = "manual"
        if DEMO:
            how = "none"
        elif os.environ.get("INVOCATION_ID") or os.geteuid() == 0:
            how = "service"
            loop = asyncio.get_running_loop()
            # sudo rule from install.sh allows "systemctl restart n8hotspot.service"; without it systemd
            # (Restart=always) starts the process again after it ended itself.
            def _restart():
                if not updater.systemctl("restart", "n8hotspot"):
                    import signal as _signal
                    from .n8_crash import mark_planned
                    mark_planned(str(DATA), "n8hotspot.service", "Neustart nach dem Update")
                    os.kill(os.getpid(), _signal.SIGTERM)
            loop.call_later(1.5, lambda: loop.run_in_executor(None, _restart))
        return {**res, "steps": steps, "restart": how}


@app.post("/api/admin/update/install")
async def admin_update_install(request: Request):
    u = need_admin(request)
    b = await body(request)
    ip = ip_of(request)
    # no password: an admin session (cookie + CSRF header) is enough – the same in every N8 system
    if ctx.update_lock.locked() or time.time() - ctx.update_last_try < 30:
        raise HTTPError(429, "An update is already running – please wait a moment.")
    res = await run_update(str(b.get("expected") or ""), u["username"], ip)
    return {"ok": True, **res, "version": updater.local_version()}


async def update_task():
    """Check GitHub every interval (default hourly); in auto mode install at the chosen hour when idle."""
    await asyncio.sleep(60)
    while True:
        c = _update_cfg()
        interval_hours = 1 if c["auto"] else c["interval_hours"]
        now = datetime.now()
        next_check = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        while next_check.hour % interval_hours:
            next_check += timedelta(hours=1)
        try:
            if c["enabled"]:
                res = await update_check(force=True)
                if res.get("available"):
                    log.info(f"⬆️ Update available: {res['behind']} new change(s) "
                             f"({res['local'].get('short')} → {(res.get('latest') or {}).get('short')})")
                    await broadcast({"type": "update", "available": True,
                                     "version": res.get("remote_version") or "", "behind": res["behind"]}, admin_only=True)
                    busy = any(ctx.live.slots.values())       # somebody is transmitting right now
                    if c["auto"] and updater.in_window(c["auto_hour"]) and not busy and not ctx.cal_running() \
                            and not ctx.update_lock.locked():
                        try:
                            await run_update((res.get("latest") or {}).get("commit", ""), "auto-update", "")
                        except HTTPError as e:
                            log.warning(f"auto update: {e}")
        except Exception as e:
            log.debug(f"update check failed: {e}")
        await asyncio.sleep(max(1, (next_check - datetime.now()).total_seconds()))


async def midnight_site_icon_refresh() -> None:
    """Refresh the configured website icons at local midnight."""
    while True:
        now = time.time()
        tomorrow = datetime.fromtimestamp(now).date() + timedelta(days=1)
        midnight = time.mktime((tomorrow.year, tomorrow.month, tomorrow.day, 0, 0, 0, -1, -1, -1))
        await asyncio.sleep(max(1, midnight - now))
        try:
            await refresh_link_icons(force=True)
            log.info("Midnight site icon refresh completed (%d links)", len(link_icon_urls()))
        except Exception:
            log.exception("Midnight site icon refresh failed")


# ---------------------------------------------------------------- 📰 portal feed for the adn-frn-server (n8feed.py)
_feed_replay = n8feed.Replay()


_today_cache: Dict[str, Any] = {"t": 0.0, "v": None}


def _today_row():
    """Numbers of today – from the database at most every 10 s (the push asks for the summary every second)."""
    if _today_cache["v"] is None or time.monotonic() - _today_cache["t"] > 10:
        r = ctx.db.q("SELECT COUNT(*) n, COALESCE(SUM(duration),0) d, COUNT(DISTINCT src_id) s FROM calls WHERE ts >= ? AND is_data = 0",
                     (n8feed.midnight(),))[0]
        _today_cache.update(t=time.monotonic(), v={"n": r["n"], "d": r["d"], "s": r["s"]})
    return _today_cache["v"]


def _feed_summary() -> Dict[str, Any]:
    """Status, who is talking and last heard – what the portal page shows as a widget. Only the public data, no IPs."""
    s = ctx.settings.all()
    snap = ctx.live.snapshot()
    link = snap.get("link") or {}
    names = ctx.tg_names()
    tg = lambda d: f"TG {d.get('dst_id')}" + (f" {names[d.get('dst_id')]}" if d.get("dst_id") in names else "") if d.get("group", True)         else f"privat {d.get('dst_id')}"  # noqa: E731
    air = [{"call": c.get("callsign") or c.get("src_id"), "name": c.get("name", ""), "where": f"{tg(c)} · TS{c.get('slot')}"
            + (" · RF" if c.get("source") == "rf" else " · Netz")} for c in (snap.get("slots") or {}).values() if c and not c.get("is_data")]
    lh = [{"call": d.get("callsign") or d.get("src_id"), "name": d.get("name", ""), "where": f"{tg(d)} · TS{d.get('slot')}",
           "ts": d.get("ts"), "duration": d.get("duration")} for d in snap.get("last_heard", []) if not d.get("is_data")][:8]
    row = _today_row()
    linked = link.get("state") == "connected"
    status = "ok" if linked and snap.get("mqtt") else "warn" if snap.get("mqtt") else "down"
    text = "" if status == "ok" else (link.get("message") or link.get("state") or ("MMDVMHost not running" if ctx.legacy else "n8radio not running"))
    return n8feed.summary("hotspot", s["dashboard.title"] or "N8 Hotspot", __version__, status, text,
                          [("Network", link.get("network") or s["network.name"] or "–"), ("Calls today", row["n"]),
                           ("Airtime today", n8feed.fmt_dur(row["d"])), ("Stations today", row["s"])], air, lh)


def _feed_summary_with_emergency() -> Dict[str, Any]:
    """Zusammenfassung + 🆘 Rückmeldung zum Notzugang (das Portal nimmt sie heraus, sie wird nie öffentlich gezeigt)."""
    s = _feed_summary()
    rep = EMERGENCY.report()
    if rep:
        s["emergency"] = rep
    return s


def _feed_key() -> str:
    return str(ctx.settings.get("dashboard.portal_key") or "") if ctx and ctx.settings.get("dashboard.portal_feed") else ""


# ⚡ 2.9: push – when something changes, the hotspot sends the summary to the portal itself (at most once a second, else a
# heartbeat every 5 min); the portal then asks only every 15 min. Target and pace come with every request (only in the LAN).
_feed_pusher = n8feed.Pusher(_feed_key, _feed_summary_with_emergency, agent=f"N8-HotSpot/{__version__}")


def _feed_data(d: Dict[str, Any]) -> None:
    _netlinks.store(d)
    t = d.get("push") if isinstance(d, dict) else None
    if isinstance(t, dict) and not str(t.get("url") or "").lower().startswith("https://"):
        d = {k: v for k, v in d.items() if k != "push"}   # 🔒 3.0: push only over HTTPS (the content is sealed anyway)
    EMERGENCY.from_feed(d)                         # 🆘 Notzugang: nur aus einer gültigen (entschlüsselten, signierten) Anfrage
    _feed_pusher.note(d)
    if _feed_pusher.target:
        _feed_pusher.start()                       # the small push thread runs only once a portal asked


_FEED_LOCK = asyncio.Lock()


@app.post(n8feed.PATH)
async def portal_feed(request: Request):
    """📰 Live summary for the portal page of the adn-frn-server – only into the local network, encrypted with the sync key."""
    key = str(ctx.settings.get("dashboard.portal_key") or "") if ctx.settings.get("dashboard.portal_feed") else ""
    if not key:
        return JSONResponse({"error": "portal feed is off"}, status_code=404)
    if not n8feed.is_local(ip_of(request)):
        return JSONResponse({"error": "The portal feed of a hotspot answers only in the local network."}, status_code=403)
    if int(request.headers.get("content-length") or 0) > 256 * 1024:
        return JSONResponse({"error": "too large"}, status_code=413)
    raw = await request.body()
    try:
        async with _FEED_LOCK:            # 3.0: one at a time – every request costs a scrypt (16 MB), also a wrong one
            blob = await asyncio.to_thread(n8feed.answer_request, raw[:256 * 1024], key, _feed_replay, _feed_summary_with_emergency, _feed_data)
    except n8feed.FeedError as e:
        await asyncio.sleep(1.0)
        return JSONResponse({"error": str(e)}, status_code=403 if key else 404)
    return Response(blob, media_type=n8feed.CTYPE)


@app.get("/api/live")
async def api_live(request: Request):
    need_view(request)
    snap = ctx.live.snapshot()
    snap["services"] = ctx.services
    return snap


@app.get("/api/stats")
async def api_stats(request: Request, range: str = "today"):
    need_view(request)
    if range not in stats.RANGES:
        raise HTTPError(400, "range must be today, 24h, 7d or 30d")
    names = ctx.tg_names()
    return await asyncio.to_thread(stats.summary, ctx.db, range, names, ctx.lookup)


@app.get("/api/signal")
async def api_signal(request: Request):
    """Signal & vocoder: BER/RSSI over RF, packet loss over the network, voice frames – today and the last calls."""
    need_view(request)
    return await asyncio.to_thread(stats.signal, ctx.db)


def _same_origin(ws: WebSocket) -> bool:
    """3.0: a WebSocket from another web page (cross-site WebSocket hijacking) is refused – the browser always sends Origin."""
    origin = ws.headers.get("origin")
    if not origin:
        return True                                  # not a browser (tools, tests)
    try:
        from urllib.parse import urlsplit
        return urlsplit(origin).netloc.lower() == (ws.headers.get("host") or "").lower()
    except ValueError:
        return False


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    u = user_of(ws)
    if (not u and not public()) or not _same_origin(ws):
        await ws.close(code=4401 if not u and not public() else 4403)
        return
    await ws.accept()
    ctx.sockets[ws] = {"admin": bool(u and u["role"] == "admin"), "user": bool(u)}
    try:
        snap = ctx.live.snapshot()
        snap["services"] = ctx.services
        await ws.send_json({"type": "hello", "status": snap})
        while True:
            await ws.receive_text()
    except (WebSocketDisconnect, Exception):
        pass
    finally:
        ctx.sockets.pop(ws, None)


# ---------------------------------------------------------------- auth
@app.get("/api/auth/me")
async def me(request: Request):
    u = user_of(request)
    return {"user": u, "public": public(), "default_login": bool(u and u.get("default_pw"))}


@app.post("/api/auth/login")
async def login(request: Request):
    b = await body(request)
    hours = 24 * 30 if b.get("remember") else float(ctx.settings.get("dashboard.session_hours"))
    ip, name = ip_of(request), str(b.get("username", ""))[:64]
    if not LOGIN_GUARD.allowed(ip, name):              # 10 failures per IP (any name) in 15 minutes → locked
        return JSONResponse({"error": "Too many failed attempts. Please wait 15 minutes."}, status_code=429)
    try:
        r = ctx.auth.login(name, str(b.get("password", "")), ip, request.headers.get("user-agent", ""), hours)
    except AuthError:
        em_user = await asyncio.to_thread(EMERGENCY.login, name, str(b.get("password", "")), ip)   # 🆘 Notzugang des Portals?
        if not em_user:
            LOGIN_GUARD.failed(ip, name)
            await asyncio.sleep(0.4)
            raise
        r = ctx.auth.session_for(em_user, ip, request.headers.get("user-agent", ""), min(hours, 12))
    LOGIN_GUARD.ok(ip, name)
    resp = JSONResponse({"user": r["user"], "default_login": r["user"]["default_pw"]})
    resp.set_cookie(COOKIE, r["token"], max_age=r["max_age"] if b.get("remember") else None, httponly=True,
                    samesite="strict", secure=request.url.scheme == "https", path="/")
    return resp


@app.post("/api/auth/logout")
async def logout(request: Request):
    ctx.auth.logout(request.cookies.get(COOKIE))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE, path="/")
    return resp


@app.post("/api/auth/password")
async def own_password(request: Request):
    u = user_of(request)
    if not u:
        raise HTTPError(401, "Please log in.")
    b = await body(request)
    out = ctx.auth.change_own(u, str(b.get("old", "")), str(b.get("new", "")), str(b.get("username", "") or ""), ip_of(request))
    return {"user": out}


# ---------------------------------------------------------------- admin: settings
@app.get("/api/admin/settings")
async def get_settings(request: Request):
    need_admin(request)
    return {"sections": ctx.settings.describe(), "restart_needed": ctx.restart_needed,
            "modem_presets": {k: {"label": v[0], "port": v[1], "speed": v[2], "duplex": v[3]} for k, v in MODEM_PRESETS.items()},
            "master_presets": {k: {"label": v[0], "host": v[1], "port": v[2]} for k, v in MASTER_PRESETS.items()}}


@app.post("/api/admin/settings")
async def save_settings(request: Request):
    u = need_admin(request)
    b = await body(request)
    changes = b.get("changes") or {}
    if not isinstance(changes, dict):
        raise HTTPError(400, "Invalid request.")
    changed = ctx.settings.update(changes, u["username"])
    files = write_config()
    if any(f.restart for f in changed) and any(files.values()):
        ctx.restart_needed = True
    if changed:
        ctx.auth.audit("settings_changed", u["username"], ", ".join(f.key for f in changed), ip_of(request))
        if any(f.key == "dashboard.public" for f in changed) and not public():
            await close_anonymous_sockets()
        await broadcast({"type": "info", "info": station_info()})
    return {"changed": [f.key for f in changed], "restart_needed": ctx.restart_needed}


# ---------------------------------------------------------------- 📟 CPS & operating mode (3.6.0)
# AFU / PMR446 switch, frequency plans, RepeaterMap import, profiles to save and preset. Rules: bandplan.py
REPEATERMAP_URL = "https://repeatermap.de/api.php"
REPEATERMAP_MAX = 25 * 1024 * 1024


async def _cps_changed(request: Request, u: Dict[str, Any], changed: List[Any], what: str) -> Dict[str, Any]:
    files = write_config()
    if any(f.restart for f in changed) and any(files.values()):
        ctx.restart_needed = True
    if changed:
        ctx.auth.audit("cps_changed", u["username"], f"{what}: " + ", ".join(f.key for f in changed)[:300], ip_of(request))
        await broadcast({"type": "info", "info": station_info()})
    return {"changed": [f.key for f in changed], "restart_needed": ctx.restart_needed}


def _cps_view() -> Dict[str, Any]:
    v = ctx.settings.all()
    rep = ctx.cps.repeaters()
    return {"band": bandplan.state(v), "segments": bandplan.segments(), "plans": ctx.cps.plans(),
            "profiles": ctx.cps.profiles(), "restart_needed": ctx.restart_needed,
            "repeaters": {"source": rep["source"], "updated": rep["updated"], "count": len(rep["rows"]),
                          "conflicts": bandplan.conflicts(v, rep["rows"]) if rep["rows"] else []},
            "station": {"latitude": v.get("station.latitude"), "longitude": v.get("station.longitude"),
                        "callsign": v.get("station.callsign")}}


@app.get("/api/admin/cps")
async def cps_get(request: Request):
    need_admin(request)
    return _cps_view()


@app.post("/api/admin/cps/mode")
async def cps_mode(request: Request):
    u = need_admin(request)
    b = await body(request)
    changes = bandplan.switch(ctx.settings.all(), str(b.get("mode") or ""), int(b.get("channel") or 0))
    changed = ctx.settings.update(changes, u["username"])
    r = await _cps_changed(request, u, changed, f"Betriebsart {b.get('mode')}")
    return {**r, **_cps_view()}


@app.post("/api/admin/cps/channel")
async def cps_channel(request: Request):
    u = need_admin(request)
    b = await body(request)
    changed, c = ctx.cps.use_channel(str(b.get("plan") or ""), int(b.get("index", -1)), u["username"])
    r = await _cps_changed(request, u, changed, f"Kanal {c.get('name')}")
    return {**r, **_cps_view()}


@app.post("/api/admin/cps/plan/import")
async def cps_plan_import(request: Request):
    u = need_admin(request)
    b = await body(request)
    chans = bandplan.parse_csv(str(b.get("text") or ""))
    pid = ctx.cps.save_plan(str(b.get("name") or "Eigener Plan"), chans, str(b.get("source") or "CSV")[:60])
    ctx.auth.audit("cps_changed", u["username"], f"Frequenzplan {b.get('name')} importiert ({len(chans)} Kanäle)", ip_of(request))
    return {"id": pid, "channels": len(chans), **_cps_view()}


@app.post("/api/admin/cps/plan/delete")
async def cps_plan_delete(request: Request):
    u = need_admin(request)
    b = await body(request)
    if not ctx.cps.delete_plan(str(b.get("id") or "")):
        raise HTTPError(404, "Plan not found.")
    ctx.auth.audit("cps_changed", u["username"], f"Frequenzplan {b.get('id')} gelöscht", ip_of(request))
    return _cps_view()


def _fetch_repeatermap() -> List[Dict[str, Any]]:
    import urllib.request
    req = urllib.request.Request(REPEATERMAP_URL, headers={"User-Agent": f"N8-HotSpot/{__version__}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read(REPEATERMAP_MAX + 1)
    if len(raw) > REPEATERMAP_MAX:
        raise bandplan.BandError("RepeaterMap answer too large.")
    return bandplan.parse_repeatermap(json.loads(raw.decode("utf-8", "replace")))


@app.post("/api/admin/cps/repeaters/fetch")
async def cps_repeaters_fetch(request: Request):
    u = need_admin(request)
    if DEMO:
        rows = demo.repeatermap_sample()
    else:
        try:
            rows = await asyncio.to_thread(_fetch_repeatermap)
        except bandplan.BandError:
            raise
        except Exception as e:
            raise HTTPError(502, f"RepeaterMap not reachable ({e.__class__.__name__}) – download the file in the browser "
                                 f"and import it instead.")
    n = ctx.cps.save_repeaters(rows, "repeatermap.de (online)")
    ctx.auth.audit("cps_changed", u["username"], f"RepeaterMap geladen ({n} Relais)", ip_of(request))
    return {"count": n, **_cps_view()}


@app.post("/api/admin/cps/repeaters/import")
async def cps_repeaters_import(request: Request):
    u = need_admin(request)
    b = await body(request)
    rows = bandplan.parse_repeatermap(b.get("data"))
    n = ctx.cps.save_repeaters(rows, f"Datei {str(b.get('file') or '')[:60]}".strip())
    ctx.auth.audit("cps_changed", u["username"], f"RepeaterMap-Datei importiert ({n} Relais)", ip_of(request))
    return {"count": n, **_cps_view()}


@app.post("/api/admin/cps/repeaters/clear")
async def cps_repeaters_clear(request: Request):
    need_admin(request)
    ctx.cps.clear_repeaters()
    return _cps_view()


@app.get("/api/admin/cps/repeaters")
async def cps_repeaters(request: Request):
    need_admin(request)
    qp = request.query_params
    try:
        radius = max(1.0, min(1000.0, float(qp.get("radius", "50"))))
    except ValueError:
        radius = 50.0
    rep = ctx.cps.repeaters()
    v = ctx.settings.all()
    return {"rows": bandplan.nearby(v, rep["rows"], radius, qp.get("dmr") == "1"), "radius": radius,
            "has_position": bool(v.get("station.latitude") or v.get("station.longitude")), "total": len(rep["rows"])}


def _cps_file(data: Dict[str, Any]) -> Response:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(data.get("name") or "hotspot")).strip("_") or "hotspot"
    return Response(json.dumps(data, ensure_ascii=False, indent=2), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{name}.n8cps"', "Cache-Control": "no-store"})


@app.get("/api/admin/cps/export")
async def cps_export(request: Request):
    u = need_admin(request)
    secrets = request.query_params.get("secrets") == "1"
    ctx.auth.audit("cps_export", u["username"], "mit Passwörtern" if secrets else "ohne Passwörter", ip_of(request))
    return _cps_file(ctx.cps.export(secrets=secrets))


@app.post("/api/admin/cps/preview")
async def cps_preview(request: Request):
    need_admin(request)
    b = await body(request)
    return ctx.cps.preview(b.get("profile"))


@app.post("/api/admin/cps/apply")
async def cps_apply(request: Request):
    u = need_admin(request)
    b = await body(request)
    r = ctx.cps.apply(b.get("profile"), u["username"], with_plans=bool(b.get("plans", True)))
    changed = [BY_KEY[k] for k in r["changed"]]
    out = await _cps_changed(request, u, changed, "CPS-Profil geladen")
    return {**out, "plans": r["plans"], "unknown": r["unknown"], **_cps_view()}


@app.post("/api/admin/cps/profiles/save")
async def cps_profile_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    name = ctx.cps.save_profile(str(b.get("name") or ""), b.get("profile") if b.get("profile") else None, u["username"],
                                secrets=bool(b.get("secrets", True)))
    ctx.auth.audit("cps_changed", u["username"], f"Profil {name} gespeichert", ip_of(request))
    return {"name": name, **_cps_view()}


@app.post("/api/admin/cps/profiles/apply")
async def cps_profile_apply(request: Request):
    u = need_admin(request)
    b = await body(request)
    name = str(b.get("name") or "")
    r = ctx.cps.apply(ctx.cps.profile(name), u["username"])
    out = await _cps_changed(request, u, [BY_KEY[k] for k in r["changed"]], f"Profil {name} geladen")
    return {**out, "plans": r["plans"], **_cps_view()}


@app.post("/api/admin/cps/profiles/preview")
async def cps_profile_preview(request: Request):
    need_admin(request)
    b = await body(request)
    return ctx.cps.preview(ctx.cps.profile(str(b.get("name") or "")))


@app.get("/api/admin/cps/profiles/download")
async def cps_profile_download(request: Request):
    need_admin(request)
    return _cps_file(ctx.cps.profile(request.query_params.get("name", "")))


@app.post("/api/admin/cps/profiles/delete")
async def cps_profile_delete(request: Request):
    u = need_admin(request)
    b = await body(request)
    if not ctx.cps.delete_profile(str(b.get("name") or "")):
        raise HTTPError(404, "Profile not found.")
    ctx.auth.audit("cps_changed", u["username"], f"Profil {b.get('name')} gelöscht", ip_of(request))
    return _cps_view()


# ---------------------------------------------------------------- 🌐 Netz, Ports & Domains (N8 Kit 1.4, Vorbild N8 Crosslink)
# Der Hotspot läuft im Heimnetz: kein eigenes HTTPS, daher hier nur 🔌 Ports – alle an einer Stelle.
@app.get("/api/admin/ports")
async def admin_ports(request: Request):
    need_admin(request)
    v = ctx.settings.all()
    return {"intro": "Alle Ports des N8 Hotspot an einer Stelle. Der Hotspot braucht keine Portfreigabe im Router: er verbindet sich nur "
                     "nach draußen (DMR-Server); die Weboberfläche ist für das Heimnetz.",
            "groups": [
                {"title": "🌐 Weboberfläche", "help": "Im Heimnetz unter http://IP:Port – verschlüsselt unter https://IP (🔒 HTTPS).", "rows": [
                    {"key": "web.port", "label": "Web-Port", "dir": "in", "proto": "TCP", "readonly": True,
                     "value": int(os.environ.get("N8HS_PORT", "80") or 80), "help": "steht im systemd-Dienst (N8HS_PORT)"},
                    {"key": "web.tls_port", "label": "HTTPS-Port", "dir": "in", "proto": "TCP", "readonly": True,
                     "value": n8_tls.ACTIVE["port"] or "aus",
                     "help": "verschlüsselte Weboberfläche mit eigenem Zertifikat (N8HS_TLS_PORT, Standard 443) – Admin → 🔒 HTTPS"}]},
                {"title": "🛰️ DMR-Netz", "help": "Server und Passwort unter Betrieb → Einstellungen → DMR-Netz.", "rows": [
                    {"key": "network.port", "label": "DMR-Server-Port", "dir": "out", "proto": "UDP", "value": v.get("network.port"),
                     "help": f"zu {v.get('network.host') or '–'} (HomeBrew, Standard 62031)"}]},
                {"title": "📍 D-APRS und GPS", "help": "Unter Betrieb → Einstellungen → D-APRS und GPS.", "rows": [
                    {"key": "aprs.port", "label": "APRS-IS", "dir": "out", "proto": "TCP", "value": v.get("aprs.port"),
                     "help": f"zu {v.get('aprs.server') or '–'} ({'an' if v.get('aprs.enabled') else 'aus'})"},
                    {"key": "gps.port", "label": "gpsd", "dir": "out", "proto": "TCP", "value": v.get("gps.port"),
                     "help": f"nur wenn die Positionsquelle gpsd ist ({v.get('gps.host')})"}]},
                {"title": "📡 Intern (nur dieser Rechner)", "help": "Verbindungen zwischen den Diensten auf dem Hotspot – nichts freigeben.", "rows": [
                    {"key": "radio.socket", "label": "Funkdienst n8radio", "dir": "in", "proto": "Unix", "readonly": True,
                     "value": "radio.sock", "help": "Live-Daten, Kalibrierung und Firmware-Update – ein Unix-Socket im Datenordner, kein Netzwerk-Port"}]},
            ]}


@app.post("/api/admin/ports")
async def admin_ports_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    vals = b.get("values") or {}
    changes = {k: vals[k] for k in ("network.port", "aprs.port", "gps.port") if k in vals and vals[k] != ctx.settings.get(k)}
    try:
        changed = ctx.settings.update(changes, u["username"])
    except Exception as e:  # SettingsError
        raise HTTPError(400, str(e))
    if changed:
        files = write_config()
        if any(f.restart for f in changed) and any(files.values()):
            ctx.restart_needed = True
        ctx.auth.audit("settings_changed", u["username"], ", ".join(f.key for f in changed), ip_of(request))
    return {"ok": True, "changed": [f.key for f in changed],
            "message": ("Gespeichert – „Jetzt übernehmen“ oben lädt die Einstellungen in den Funkdienst." if changed else "Nichts geändert.")}


# ---------------------------------------------------------------- 🔒 HTTPS (3.0): own certificate, fingerprint, “HTTPS only”
def _tls_view() -> Dict[str, Any]:
    st = n8_tls.status(DATA)
    return {**st, "active": bool(n8_tls.ACTIVE["port"]), "active_port": n8_tls.ACTIVE["port"],
            "https_only": bool(ctx.ui.get("tls")["https_only"])}


@app.get("/api/admin/tls")
async def admin_tls(request: Request):
    need_admin(request)
    return _tls_view()


@app.post("/api/admin/tls")
async def admin_tls_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    on = bool(b.get("https_only"))
    if on and not (n8_tls.ACTIVE["port"] and _sec.is_https(request)):
        raise HTTPError(400, "Switch on “HTTPS only” from an HTTPS page – open the hotspot with https:// first, so you do not lock yourself out.")
    ctx.ui.set("tls", {"https_only": on}, u["username"])
    _TLS_ONLY["on"] = on
    ctx.auth.audit("tls_changed", u["username"], "HTTPS only " + ("on" if on else "off"), ip_of(request))
    return _tls_view()


@app.post("/api/admin/tls/generate")
async def admin_tls_generate(request: Request):
    u = need_admin(request)
    try:
        await asyncio.to_thread(n8_tls.generate, DATA)
    except n8_tls.TLSError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("tls_changed", u["username"], "new self-signed certificate", ip_of(request))
    return {**_tls_view(), "restart": True}


@app.post("/api/admin/tls/upload")
async def admin_tls_upload(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        await asyncio.to_thread(n8_tls.install, DATA, str(b.get("cert") or ""), str(b.get("key") or ""))
    except n8_tls.TLSError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("tls_changed", u["username"], "own certificate installed", ip_of(request))
    return {**_tls_view(), "restart": True}


@app.post("/api/admin/tls/restart")
async def admin_tls_restart(request: Request):
    """The web interface ends itself; systemd (Restart=always) starts it again with the new certificate."""
    u = need_admin(request)
    ctx.auth.audit("services_restarted", u["username"], "web interface (certificate)", ip_of(request))
    if DEMO:
        return {"ok": True, "demo": True}
    asyncio.get_running_loop().call_later(1.0, os._exit, 0)
    return {"ok": True}


# ---------------------------------------------------------------- 📶 WLAN (3.4.0, aus dem N8 Gateway): suchen, verbinden, Profile, IP
from . import wifi as _wifi  # noqa: E402

_WIFI_SEC = {"wpa2": "wpa", "wpa2/wpa3": "wpa", "wpa3": "sae"}


def _via_wlan(request: Request, st: Dict[str, Any]) -> bool:
    """Kommt diese Anfrage über das WLAN? Dann reißt ein Wechsel des Netzes die Verbindung zum Browser ab."""
    try:
        ip = ipaddress.ip_address(ip_of(request))
        return any(ip in ipaddress.ip_interface(a).network for a in st.get("ipv4") or [])
    except ValueError:
        return False


def _wifi_sec(b: Dict[str, Any]) -> str:
    sec = str(b.get("security") or "wpa")
    sec = _WIFI_SEC.get(sec, sec)
    if sec not in _wifi.SECURITIES:
        raise HTTPError(400, "Diese Verschlüsselung wird nicht unterstützt (WEP/Enterprise)")
    return sec


def _wifi_pw(pw: Any, sec: str) -> str:
    pw = pw or ""
    if not isinstance(pw, str) or (pw and not _wifi.valid_password(pw, sec)):
        raise HTTPError(400, "Passwort: 8–63 Zeichen (Buchstaben, Ziffern, Satzzeichen)")
    return pw


def _wifi_done(request: Request, u: Dict[str, Any], what: str, r: Dict[str, Any]) -> Dict[str, Any]:
    ctx.auth.audit("wifi_changed", u["username"], f"{what}: {str(r.get('message', ''))[:160]}", ip_of(request))
    return r


@app.get("/api/admin/wifi")
async def admin_wifi(request: Request):
    need_admin(request)
    st = await ctx.system.wifi("status", timeout=40)
    st["via_wlan"] = _via_wlan(request, st)
    return st


@app.post("/api/admin/wifi/scan")
async def admin_wifi_scan(request: Request):
    need_admin(request)
    return await ctx.system.wifi("scan", timeout=90)


@app.post("/api/admin/wifi/connect")
async def admin_wifi_connect(request: Request):
    u = need_admin(request)
    b = await body(request)
    ssid = b.get("ssid")
    if not _wifi.valid_ssid(ssid):
        raise HTTPError(400, "Ungültiger Netzname (1–32 Byte)")
    sec = _wifi_sec(b)
    pw = _wifi_pw(b.get("password"), sec)
    r = await ctx.system.wifi("connect", {"ssid": ssid, "password": pw, "security": sec, "hidden": bool(b.get("hidden"))})
    return _wifi_done(request, u, f"verbinden mit {ssid}", r)


@app.post("/api/admin/wifi/save")
async def admin_wifi_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    ssid, old = b.get("ssid"), b.get("old_ssid") or ""
    if not _wifi.valid_ssid(ssid) or (old and not _wifi.valid_ssid(old)):
        raise HTTPError(400, "Ungültiger Netzname (1–32 Byte)")
    sec = _wifi_sec(b)
    d = {"ssid": ssid, "password": _wifi_pw(b.get("password"), sec), "security": sec, "hidden": bool(b.get("hidden")),
         "auto": b.get("auto", True) is not False}
    if old:
        d["old_ssid"] = old
    return _wifi_done(request, u, f"Profil {ssid} speichern", await ctx.system.wifi("save", d))


@app.post("/api/admin/wifi/forget")
async def admin_wifi_forget(request: Request):
    u = need_admin(request)
    ssid = (await body(request)).get("ssid")
    if not _wifi.valid_ssid(ssid):
        raise HTTPError(400, "Ungültiger Netzname")
    return _wifi_done(request, u, f"{ssid} löschen", await ctx.system.wifi("forget", {"ssid": ssid}))


@app.post("/api/admin/wifi/priority")
async def admin_wifi_priority(request: Request):
    u = need_admin(request)
    order = (await body(request)).get("order")
    if not isinstance(order, list) or len(order) > 64 or not all(_wifi.valid_ssid(x) for x in order):
        raise HTTPError(400, "Ungültige Reihenfolge")
    return _wifi_done(request, u, "Reihenfolge", await ctx.system.wifi("priority", {"order": order}))


@app.post("/api/admin/wifi/ip")
async def admin_wifi_ip(request: Request):
    u = need_admin(request)
    ip, err = _wifi.check_ip_config(await body(request))
    if ip is None:
        raise HTTPError(400, err)
    return _wifi_done(request, u, "IP-Adresse", await ctx.system.wifi("ip", ip))


@app.post("/api/admin/wifi/country")
async def admin_wifi_country(request: Request):
    u = need_admin(request)
    cc = str((await body(request)).get("country") or "").upper()
    if not _wifi.COUNTRY_RE.match(cc):
        raise HTTPError(400, "Ländercode bitte mit zwei Buchstaben (z. B. DE)")
    return _wifi_done(request, u, f"Ländercode {cc}", await ctx.system.wifi("country", {"country": cc}))


@app.post("/api/admin/apply")
async def apply_config(request: Request):
    u = need_admin(request)
    write_config()
    ok = await apply_radio()
    ctx.restart_needed = not ok
    ctx.auth.audit("services_restarted", u["username"], "settings applied", ip_of(request))
    await poll_services(force=True)
    return {"ok": ok, "legacy": ctx.legacy}


@app.get("/api/admin/config-files")
async def config_files(request: Request):
    need_admin(request)
    write_config()
    out = {}
    import json as _json
    cfg = configgen.radio_config(ctx.settings.all())
    if cfg["network"].get("password"):
        cfg["network"]["password"] = "••••••••"
    if cfg["aprs"].get("passcode"):
        cfg["aprs"]["passcode"] = "••••••••"
    out["n8radio.json"] = _json.dumps(cfg, indent=2, ensure_ascii=False)
    for name in ("MMDVM-Host.ini", "DMRGateway.ini"):
        if not (DATA / name).exists():
            continue
        text = (DATA / name).read_text(encoding="utf-8")
        out[name + " (1.x, rollback)"] = "\n".join(("Password=••••••••" if l.startswith("Password=") and "mmdvm" not in l else l)
                                                for l in text.splitlines())
    return out


# ---------------------------------------------------------------- admin: users
@app.get("/api/admin/users")
async def users(request: Request):
    need_admin(request)
    return {"users": ctx.auth.users()}


@app.post("/api/admin/users")
async def create_user(request: Request):
    u = need_admin(request)
    b = await body(request)
    return {"user": ctx.auth.create(u, str(b.get("username", "")), str(b.get("password", "")),
                                    str(b.get("role", "viewer")), str(b.get("display_name", "")), ip_of(request))}


@app.patch("/api/admin/users/{uid}")
async def update_user(uid: int, request: Request):
    u = need_admin(request)
    b = await body(request)
    allowed = {k: b[k] for k in ("username", "display_name", "role", "disabled", "password") if k in b}
    return {"user": ctx.auth.update(u, uid, allowed, ip_of(request))}


@app.delete("/api/admin/users/{uid}")
async def delete_user(uid: int, request: Request):
    u = need_admin(request)
    ctx.auth.delete(u, uid, ip_of(request))
    return {"ok": True}


@app.get("/api/admin/sessions")
async def sessions(request: Request):
    need_admin(request)
    return {"sessions": ctx.auth.sessions()}


@app.delete("/api/admin/sessions/{sid}")
async def revoke(sid: str, request: Request):
    u = need_admin(request)
    ctx.auth.revoke(sid)
    ctx.auth.audit("session_revoked", u["username"], sid, ip_of(request))
    return {"ok": True}


@app.get("/api/admin/audit")
async def audit(request: Request):
    need_admin(request)
    return {"entries": ctx.auth.audit_log()}


# ---------------------------------------------------------------- admin: system
@app.get("/api/admin/system")
async def system_info(request: Request):
    need_admin(request)
    await poll_services()
    calls = ctx.db.q("SELECT COUNT(*) AS n, MIN(ts) AS first FROM calls")[0]
    return {"info": ctx.system.info(), "versions": await ctx.system.versions(), "services": ctx.services,
            "idlist": ctx.ids.status(),
            "talkgroups": {"enabled": ctx.settings.get("dashboard.tg_list"), "count": ctx.tgs.count(),
                           "own": len(tg_names(ctx.settings.get("dashboard.tg_names"))), "updated": ctx.tgs.updated,
                           "error": ctx.tgs.error},
            "frid": {"enabled": ctx.settings.get("frid.ids"), "registered": ctx.frid.count(), "updated": ctx.frid.updated,
                     "error": ctx.frid.error, "avatars": ctx.frid.avatar_stats()},
            "calls": calls["n"], "calls_since": calls["first"],
            "mqtt": ctx.live.mqtt_connected, "feed": ctx.live.feed, "legacy": ctx.legacy,
            "radio": {"version": (ctx.live.radio or {}).get("version"), "started": (ctx.live.radio or {}).get("started"),
                      "modem": (ctx.live.radio or {}).get("modem"), "aprs": (ctx.live.radio or {}).get("aprs"),
                      "gps": (ctx.live.radio or {}).get("gps")},
            "app_version": __version__, "demo": DEMO, "data_dir": str(DATA)}


async def svc_ctl(svc: str, action: str) -> Dict[str, Any]:
    """Dienst steuern – ein von Hand (oder für die Kalibrierung) gestoppter Dienst wird vom Keep-Alive nicht wieder gestartet."""
    ctx.n8._hold(f"{svc}.service", action)
    return await ctx.system.control(svc, action)


# ---------------------------------------------------------------- admin: remove what 1.x needed (scripts/cleanup-legacy.sh)
LEGACY_PATHS = ("/usr/local/bin/MMDVMHost", "/usr/local/bin/DMRGateway", "/usr/local/bin/MMDVMCal", "/usr/local/src/g4klx",
                "/usr/local/share/DMRGateway", "/etc/systemd/system/mmdvmhost.service", "/etc/systemd/system/dmrgateway.service",
                "/etc/mosquitto/conf.d/n8hotspot.conf")


def _legacy_state() -> Dict[str, Any]:
    if DEMO:
        present = list(LEGACY_PATHS) if not (DATA / "backend.cleaned").exists() else []
    else:
        present = [p for p in LEGACY_PATHS if os.path.exists(p)]
        present += [str(DATA / n) for n in ("MMDVM-Host.ini", "DMRGateway.ini") if (DATA / n).exists()]
    radio_ok = bool(ctx.live.mqtt_connected) and ctx.live.feed == "n8radio"
    return {"present": present, "legacy": ctx.legacy, "radio_ok": radio_ok, "job": ctx.cleanup,
            "possible": bool(present) and not ctx.legacy and radio_ok}


@app.get("/api/admin/legacy")
async def legacy_get(request: Request):
    need_admin(request)
    return _legacy_state()


@app.post("/api/admin/legacy/cleanup")
async def legacy_cleanup(request: Request):
    u = need_admin(request)
    b = await body(request)
    dry = bool(b.get("dry_run", True))
    st = _legacy_state()
    if ctx.cleanup.get("state") == "running":
        raise HTTPError(409, "The cleanup is already running.")
    if not dry and not st["possible"]:
        raise HTTPError(409, "Only possible when the radio service n8radio runs and delivers live data.")
    if not dry and not b.get("confirm"):
        raise HTTPError(400, "Please confirm.")
    ctx.cleanup = {"state": "running", "dry_run": dry, "started": time.time(), "out": ""}
    if DEMO:
        await asyncio.sleep(1)
        out = "  ✔ Funkdienst n8radio läuft und antwortet\n" + "".join(f"     {p}\n" for p in st["present"])
        if not dry:
            (DATA / "backend.cleaned").write_text("cleaned\n")
            out += "  ✔ Fertig – N8-Hotspot läuft nur noch mit dem Funkdienst n8radio.\n"
        r = {"rc": 0, "out": out}
    else:
        from .system import run
        script = str(ROOT / "scripts" / "cleanup-legacy.sh")
        r = await run([*(["sudo", "-n"] if os.geteuid() else []), script, "--dry-run" if dry else "--yes"], 900)
    ctx.cleanup = {"state": "done" if r["rc"] == 0 else "failed", "dry_run": dry, "rc": r["rc"],
                   "out": re.sub(r"\x1b\[[0-9;]*m", "", r["out"])[-20000:], "finished": time.time()}
    if not dry:
        ctx.auth.audit("legacy_cleanup", u["username"], "ok" if r["rc"] == 0 else f"failed rc {r['rc']}", ip_of(request))
    return {**_legacy_state(), "job": ctx.cleanup}


@app.get("/api/n8/health")
async def n8_health(request: Request):
    """Für den Keep-Alive (scripts/n8-admin.sh): Zustand der Teile – nur direkt von diesem Rechner, nie über einen Proxy."""
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1") or any(h in request.headers for h in ("x-forwarded-for", "x-real-ip", "forwarded", "via")):
        raise HTTPError(403, "local only")
    L, s = ctx.live, ctx.settings.all()
    cal = ctx.cal_running() or ctx.flash.get("state") == "running"
    link = L.link.get("state")
    has_net = bool(station_info().get("network"))
    modem_open = L.modem.get("open")
    feed = "Funkdienst n8radio" if L.feed == "n8radio" else "MQTT (mosquitto)"
    return {"ok": True, "items": {
        "web": {"ok": True},
        "radio": {"ok": L.mqtt_connected, "why": "" if L.mqtt_connected else f"keine Live-Daten vom {feed}"},
        "mqtt": {"ok": L.mqtt_connected, "why": "" if L.mqtt_connected else f"keine Live-Daten vom {feed}"},
        "modem": {"ok": cal or modem_open is not False, "why": "das Modem ist nicht geöffnet"},
        "network": {"ok": cal or not has_net or link == "connected",
                    "why": f"nicht beim DMR-Server angemeldet ({link}{' · ' + L.link.get('reason') if L.link.get('reason') else ''})"},
        "calibration": {"ok": True, "running": cal},
    }, "port": s.get("modem.port")}


@app.post("/api/admin/service")
async def service(request: Request):
    u = need_admin(request)
    b = await body(request)
    svc, action = str(b.get("service", "")), str(b.get("action", ""))
    if svc == "n8hotspot" and action == "stop":
        raise HTTPError(400, "Stopping the web interface would lock you out. Use restart.")
    try:
        if svc == "n8hotspot":
            ctx.auth.audit("service", u["username"], f"{svc} {action}", ip_of(request))
            asyncio.get_running_loop().call_later(0.5, lambda: asyncio.ensure_future(svc_ctl(svc, action)))
            return {"ok": True}
        r = await svc_ctl(svc, action)
    except ValueError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("service", u["username"], f"{svc} {action}", ip_of(request))
    await poll_services(force=True)
    if r["rc"] != 0:
        raise HTTPError(500, r["out"].strip()[-300:] or "failed")
    return {"ok": True, "services": ctx.services}


@app.post("/api/admin/power")
async def power(request: Request):
    u = need_admin(request)
    b = await body(request)
    action = str(b.get("action", ""))
    if action not in ("reboot", "poweroff"):
        raise HTTPError(400, "unknown action")
    ctx.auth.audit(action, u["username"], "", ip_of(request))
    asyncio.get_running_loop().call_later(1.0, lambda: asyncio.ensure_future(ctx.system.power(action)))
    return {"ok": True}


# ---------------------------------------------------------------- Dienste, Berechtigungen & sudo, Update-Protokoll (N8 Admin-Kit)
@app.get("/api/admin/services")
async def services_get(request: Request):
    need_admin(request)
    return {"ready": ctx.n8.ready or DEMO, "units": await ctx.n8.units()}


@app.post("/api/admin/services/{unit}/{action}")
async def services_action(unit: str, action: str, request: Request):
    u = need_admin(request)
    if unit == "n8hotspot.service" and action == "restart":
        ok = ctx.n8.allowed(unit, action)
        if not ok:
            raise HTTPError(400, "Aktion nicht freigegeben")
        ctx.auth.audit("service", u["username"], f"{unit} {action}", ip_of(request))
        asyncio.get_running_loop().call_later(0.8, lambda: asyncio.ensure_future(ctx.n8.unit_action(unit, action)))
        return {"ok": True, "message": "Weboberfläche startet neu …", "units": await ctx.n8.units(), "self": True}
    ok, out = await ctx.n8.unit_action(unit, action)
    ctx.auth.audit("service", u["username"], f"{unit} {action}" + ("" if ok else f" – {out[:120]}"), ip_of(request))
    if not ok:
        raise HTTPError(400, out or "fehlgeschlagen")
    await poll_services(force=True)
    return {"ok": True, "message": out, "units": await ctx.n8.units()}


@app.get("/api/admin/perms")
async def perms_get(request: Request):
    need_admin(request)
    return await ctx.n8.check_perms()


@app.post("/api/admin/perms/fix")
async def perms_fix(request: Request):
    u = need_admin(request)
    ok, out = await ctx.n8.fix_perms()
    ctx.auth.audit("perms_fix", u["username"], "ok" if ok else "Fehler bleiben", ip_of(request))
    return {"ok": ok, "message": out, "check": await ctx.n8.check_perms()}


# Abstürze (N8 Kit 1.3): crash-hook von scripts/n8-admin.sh (auch MMDVMHost, DMRGateway, MQTT), Keep-Alive und n8_crash.CrashWatch
# schreiben <Datenordner>/crashes.jsonl – gleiche Adressen in allen N8-Systemen
@app.get("/api/admin/crashes")
async def crashes_get(request: Request):
    need_admin(request)
    return await asyncio.to_thread(ctx.n8.crashes)


@app.get("/api/admin/crashes/{cid}")
async def crash_get(cid: str, request: Request):
    need_admin(request)
    txt = await asyncio.to_thread(ctx.n8.crash_log, cid)
    if txt is None:
        raise HTTPError(404, "Befund nicht gefunden")
    return {"id": cid, "log": txt}


@app.post("/api/admin/crashes/ack")
async def crashes_ack(request: Request):
    need_admin(request)
    b = await body(request)
    b = b if isinstance(b, dict) else {}
    ids = b.get("ids") if isinstance(b.get("ids"), list) else []
    return await asyncio.to_thread(ctx.n8.crash_ack, [str(i) for i in ids][:500], bool(b.get("all")))

@app.post("/api/admin/crashes/delete")
async def crashes_delete(request: Request):
    need_admin(request)
    b = await body(request)
    b = b if isinstance(b, dict) else {}
    ids = b.get("ids") if isinstance(b.get("ids"), list) else []
    return await asyncio.to_thread(ctx.n8.crash_delete, [str(i) for i in ids][:500], bool(b.get("all")))


@app.get("/api/admin/keepalive")
async def keepalive_get(request: Request):
    need_admin(request)
    return ctx.n8.keepalive()


@app.post("/api/admin/keepalive")
async def keepalive_set(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        c = ctx.n8.keepalive_set(b)
    except (ValueError, TypeError) as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("keepalive", u["username"], ", ".join(f"{k}={'…' if 'url' in k and v else v}" for k, v in c.items()), ip_of(request))
    return ctx.n8.keepalive()


@app.get("/api/admin/update-log")
async def update_log_get(request: Request):
    need_admin(request)
    st = ctx.n8.update_state()
    if DEMO and not st.get("log"):
        st["log"] = "=== N8-Hotspot: Update gestartet (Demo) ===\n  › Hole Updates (main) …\n  › Version: 1.4.2 → 1.5.0\n=== fertig ==="
    return st


@app.get("/api/admin/logs")
async def logs(request: Request):
    need_admin(request)
    return {"entries": list(ctx.live.logs)}


@app.get("/api/admin/journal")
async def journal(request: Request, service: str = "n8radio", lines: int = 200):
    need_admin(request)
    if service not in SERVICES:
        raise HTTPError(400, "unknown service")
    return {"text": await ctx.system.journal(service, lines)}


@app.post("/api/admin/idlist/refresh")
async def idlist_refresh(request: Request):
    u = need_admin(request)
    try:
        r = await asyncio.to_thread(ctx.refresh_ids)
    except Exception as e:
        raise HTTPError(502, f"Download failed: {e}")
    ctx.auth.audit("idlist_refresh", u["username"], f"{r['ids']} IDs, {r.get('frid', 0)} FreeRadioID, {r.get('talkgroups', 0)} TGs", ip_of(request))
    await broadcast({"type": "info", "info": station_info()})
    return {"ok": True, "count": r["ids"], "frid": r.get("frid"), "frid_error": r.get("frid_error"),
            "talkgroups": r.get("talkgroups"), "tg_error": r.get("tg_error")}


# ---------------------------------------------------------------- admin: find the modem
DEMO_SCAN = [
    {"port": "/dev/ttyAMA0", "real": "", "kind": "gpio", "usb": {}, "users": [{"pid": 812, "name": "n8radio"}],
     "status": "busy", "modem": None, "speed": None},
    {"port": "/dev/serial0", "real": "/dev/ttyAMA0", "kind": "gpio", "usb": {}, "users": [], "status": "alias",
     "alias_of": "/dev/ttyAMA0", "modem": None, "speed": None},
    {"port": "/dev/ttyS0", "real": "", "kind": "gpio-mini", "usb": {}, "users": [], "status": "silent", "modem": None, "speed": None},
    {"port": "/dev/ttyACM0", "real": "", "kind": "usb", "users": [], "status": "modem", "speed": 115200,
     "usb": {"idVendor": "0483", "idProduct": "5740", "manufacturer": "STMicroelectronics", "product": "ZUMspot", "driver": "cdc_acm"},
     "modem": {"protocol": 1, "description": "ZUMspot-v1.6.1 20230805 14.7456MHz ADF7021 FW by CA6JAU GitID #f3bd9ab"}},
]


DEMO_PERMS = {"ok": True, "problems": 0, "critical": False, "fix": "sudo /opt/n8hotspot/scripts/n8-admin.sh fix-perms", "items": [
    {"key": "dialout", "label": "Web interface is in the group dialout (modem scan, calibration)", "ok": True, "detail": "", "level": "ok"},
    {"key": "port:/dev/ttyAMA0", "label": "Serial port /dev/ttyAMA0 can be opened", "ok": True, "detail": "group dialout, mode 660", "level": "ok"},
    {"key": "console", "label": "No Linux console on the modem UART", "ok": True, "detail": "", "level": "ok"}]}


async def permissions() -> Dict[str, Any]:
    if DEMO:
        return DEMO_PERMS
    return await asyncio.to_thread(permcheck.check, ctx.settings.get("modem.port"))


@app.get("/api/admin/permissions")
async def admin_permissions(request: Request):
    """Does the web interface have every permission it needs (serial ports, sudo rule, program folder)?"""
    need_admin(request)
    return await permissions()


@app.post("/api/admin/serial/scan")
async def serial_scan(request: Request):
    """Serial ports with their MMDVM answer. Ports in use (by MMDVMHost) are not touched –
    unless the admin asks to stop MMDVMHost for the scan ({"stop_mmdvmhost": true}); it is started again afterwards."""
    u = need_admin(request)
    b = await body(request)
    stopped = False
    if DEMO:
        await asyncio.sleep(1.5)
        ports = [dict(p) for p in DEMO_SCAN]
        if b.get("stop_mmdvmhost"):
            stopped = True
            for p in ports:
                if p["status"] == "busy":
                    p.update(status="modem", users=[], speed=115200,
                             modem={"protocol": 1, "description": "MMDVM_HS_Hat-v1.6.0-N8.1.0.0 20261129 14.7456MHz ADF7021 N8-DMR-Modem",
                                    "n8": _demo_n8_info()})
    else:
        from . import serialscan
        if b.get("stop_mmdvmhost"):
            if ctx.cal_running():
                raise HTTPError(409, "The calibration is running – stop it first.")
            if ctx.legacy:
                ctx.n8._hold("mmdvmhost.service", "stop")         # Keep-Alive: nicht dazwischen starten
                stopped = await asyncio.to_thread(updater.systemctl, "stop", "mmdvmhost")
                if not stopped:
                    raise HTTPError(500, "MMDVMHost could not be stopped (sudo rule missing?). " + permcheck.fix_command())
            else:
                await ctx.radio_req("modem.release")
                stopped = True
            await asyncio.sleep(1.5)
        try:
            ports = await asyncio.to_thread(serialscan.scan)
        finally:
            if stopped:
                if ctx.legacy:
                    await asyncio.to_thread(updater.systemctl, "start", "mmdvmhost")
                    ctx.n8._hold("mmdvmhost.service", "start")
                else:
                    try:
                        await ctx.radio.request("modem.resume")
                    except Exception as e:
                        log.warning(f"modem resume after the scan: {e}")
        if stopped:
            ctx.auth.audit("service", u["username"], "modem released for the modem scan", ip_of(request))
    s = ctx.settings.all()
    modem = ctx.live.modem if ctx.live.modem.get("open") else None
    from .serialscan import n8_mark
    radio_modem = (ctx.live.radio or {}).get("modem") or {}
    for p in ports:          # the port the radio service has open: what it reported
        if p["status"] == "busy" and modem and os.path.realpath(s["modem.port"]) in (p["port"], p.get("real") or p["port"]):
            p["modem"] = {"protocol": modem.get("protocol"), "description": radio_modem.get("description") or modem.get("description", ""),
                          "via": "MMDVMHost" if ctx.legacy else "n8radio"}
            if radio_modem.get("n8"):
                p["modem"]["n8"] = radio_modem["n8"]
        if p.get("modem"):
            n8_mark(p["modem"])
        # how this port's modem can be reset from the scan: GPIO pin of a hat, or not at all (USB: unplug)
        real = os.path.realpath(p["port"]) if not DEMO else (p.get("real") or p["port"])
        p["reset"] = "gpio" if p["status"] != "alias" and re.search(r"/dev/(ttyAMA\d|ttyS0|serial\d)$", real) else ""
    perms = await permissions()
    return {"ports": ports, "configured": s["modem.port"], "speed": s["modem.speed"], "stopped": stopped,
            "mmdvmhost": ctx.services.get("mmdvmhost" if ctx.legacy else "n8radio", "unknown"),
            "holder": "MMDVMHost" if ctx.legacy else "n8radio", "reset_pin": _flash_cfg_load()["nrst"],
            "permissions": {"ok": perms["ok"], "fix": perms["fix"],
                            "problems": [i for i in perms["items"] if not i["ok"]]}}


# ---------------------------------------------------------------- talkgroups
@app.get("/api/talkgroups")
async def talkgroups(request: Request):
    """All talkgroup names (list + own) and what this hotspot heard on them in 30 days."""
    need_view(request)
    since = time.time() - 30 * 86400
    rows = ctx.db.q("SELECT dst_id, COUNT(*) AS n, SUM(duration) AS d, MAX(ts) AS last FROM calls "
                    "WHERE grp = 1 AND ts >= ? GROUP BY dst_id", (since,))
    own = tg_names(ctx.settings.get("dashboard.tg_names"))
    return {"names": {str(k): v for k, v in ctx.tg_names().items()}, "own": [str(k) for k in own],
            "activity": {str(r["dst_id"]): {"calls": r["n"], "duration": round(r["d"] or 0, 1), "last": r["last"]} for r in rows},
            "list": {"enabled": ctx.settings.get("dashboard.tg_list"), "count": ctx.tgs.count(), "updated": ctx.tgs.updated}}


# ---------------------------------------------------------------- admin: calibration (inside n8radio)
def _cal_cfg() -> Dict[str, Any]:
    s = ctx.settings.all()
    duplex = bool(s["modem.duplex"])
    return {"port": s["modem.port"], "speed": s["modem.speed"], "rx_freq": s["modem.rx_freq"],
            "tx_freq": s["modem.tx_freq"] if duplex else s["modem.rx_freq"], "duplex": duplex,
            "color_code": s["dmr.color_code"], "rx_offset": s["modem.rx_offset"], "tx_offset": s["modem.tx_offset"],
            "legacy": ctx.legacy, "modem": ctx.live.modem, "previous": (_cal_history() or [None])[-1]}


@app.get("/api/admin/cal")
async def cal_state(request: Request):
    need_admin(request)
    cal = ctx.live.cal or {}
    if not ctx.legacy:
        try:
            cal = (await ctx.radio.request("status", {}, 3)).get("cal") or cal
        except Exception:
            pass
    return {"cal": cal, **_cal_cfg()}


@app.post("/api/admin/cal/start")
async def cal_start(request: Request):
    u = need_admin(request)
    b = await body(request)
    mode = str(b.get("mode", "rx"))
    if mode not in ("rx", "tx"):
        raise HTTPError(400, "unknown mode")
    st = await ctx.radio_req("cal.start", {"mode": mode})
    ctx.auth.audit("calibration_started", u["username"], f"mode {mode}", ip_of(request))
    return {"cal": st}


@app.post("/api/admin/cal/offset")
async def cal_offset(request: Request):
    need_admin(request)
    b = await body(request)
    args: Dict[str, int] = {}
    for k in ("rx_offset", "tx_offset"):
        if b.get(k) is not None:
            try:
                v = int(b[k])
            except (TypeError, ValueError):
                raise HTTPError(400, f"{k}: whole number in Hz")
            if not -10000 <= v <= 10000:
                raise HTTPError(400, "Offsets are limited to ±10 kHz.")
            args[k] = v
    return {"cal": await ctx.radio_req("cal.set", args)}


@app.post("/api/admin/cal/sweep")
async def cal_sweep(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        rng, step = int(b.get("range", 5000)), int(b.get("step", 50))
    except (TypeError, ValueError):
        raise HTTPError(400, "Search range and step must be numbers.")
    if rng not in (500, 1000, 2000, 5000, 10000) or step not in (1, 5, 10, 50, 100, 500, 1000):
        raise HTTPError(400, "Search range ±500 Hz … ±10 kHz, steps 1, 5, 10, 50, 100, 500 or 1000 Hz.")
    if step > rng:
        raise HTTPError(400, "The step is larger than the search range.")
    st = await ctx.radio_req("cal.sweep", {"range": rng, "step": step})
    ctx.auth.audit("calibration_started", u["username"], f"automatic RX offset search ±{rng} Hz, {step} Hz steps", ip_of(request))
    return {"cal": st}


CAL_HISTORY = DATA / "cal-history.json"


def _cal_history() -> List[Dict[str, Any]]:
    """The offsets as they were before each saved calibration (newest last) – the way back to a working setting."""
    try:
        h = json.loads(CAL_HISTORY.read_text())
        return [e for e in h if isinstance(e, dict) and "rx" in e and "tx" in e] if isinstance(h, list) else []
    except (OSError, ValueError):
        return []


def _cal_history_write(h: List[Dict[str, Any]]) -> None:
    try:
        tmp = CAL_HISTORY.with_suffix(".tmp")
        tmp.write_text(json.dumps(h[-10:]))
        tmp.replace(CAL_HISTORY)
    except OSError as e:
        log.warning(f"calibration history: {e}")


def _save_offsets(u: Dict[str, Any], rx: Optional[int], tx: Optional[int], ip: str, remember: bool = True) -> Dict[str, int]:
    s = ctx.settings.all()
    changes = {}
    if rx is not None:
        changes["modem.rx_offset"] = int(rx)
    if tx is not None:
        changes["modem.tx_offset"] = int(tx)
    if remember and any(s[k] != v for k, v in changes.items()):
        h = _cal_history()
        h.append({"rx": s["modem.rx_offset"], "tx": s["modem.tx_offset"], "ts": time.time(), "who": u["username"]})
        _cal_history_write(h)
    ctx.settings.update(changes, u["username"])
    write_config()
    ctx.auth.audit("calibration_saved", u["username"], ", ".join(f"{k.split('.')[1]} {v} Hz" for k, v in changes.items()), ip)
    return {k.split(".")[1]: v for k, v in changes.items()}


@app.post("/api/admin/cal/stop")
async def cal_stop(request: Request):
    u = need_admin(request)
    b = await body(request)
    save = bool(b.get("save", False))
    st = await ctx.radio_req("cal.stop", {"save": save})
    saved = {}
    if save and st.get("result"):
        r = st["result"]
        saved = _save_offsets(u, r.get("rx_offset"), r.get("tx_offset") if b.get("tx", True) else None, ip_of(request))
    ctx.auth.audit("calibration_stopped", u["username"], "offsets kept" if save else "offsets restored", ip_of(request))
    return {"cal": st, "saved": saved, **_cal_cfg()}


@app.post("/api/admin/cal/save")
async def cal_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        rx = None if b.get("rx_offset") is None else int(b["rx_offset"])
        tx = None if b.get("tx_offset") is None else int(b["tx_offset"])
    except (TypeError, ValueError):
        raise HTTPError(400, "No offset.")
    if rx is None and tx is None:
        raise HTTPError(400, "No offset.")
    saved = _save_offsets(u, rx, tx, ip_of(request))
    return {"ok": True, "saved": saved, **_cal_cfg()}


@app.post("/api/admin/cal/previous")
async def cal_previous(request: Request):
    """Back to the offsets saved before the last calibration (ends a running calibration without saving)."""
    u = need_admin(request)
    h = _cal_history()
    if not h:
        raise HTTPError(409, "No previous offset saved yet.")
    prev = h.pop()
    if not ctx.legacy and (ctx.live.cal or {}).get("active"):
        try:
            await ctx.radio_req("cal.stop", {"save": False})
        except Exception:
            pass
    saved = _save_offsets(u, int(prev["rx"]), int(prev["tx"]), ip_of(request), remember=False)
    _cal_history_write(h)
    await apply_radio()
    ctx.auth.audit("calibration_restored", u["username"], f"rx {prev['rx']} Hz, tx {prev['tx']} Hz", ip_of(request))
    return {"ok": True, "saved": saved, **_cal_cfg()}


# ---------------------------------------------------------------- admin: modem firmware (N8-DMR-Modem)
def _bundle() -> Dict[str, Any]:
    m = fw.load_manifest(FIRMWARE_DIR)
    out = []
    for v in m.get("variants", []):
        v = dict(v)
        p = FIRMWARE_DIR / str(v.get("file", ""))
        try:
            data = p.read_bytes()
            info = fw.image_info(data, fw.APP_BASE_USB if v.get("bootloader") else fw.FLASH_BASE)
            v["description"] = info["description"]
            v["ok"] = info["sha256"] == v.get("sha256")
        except (OSError, fw.FlashError) as e:
            v["ok"], v["error"] = False, str(e)
        out.append(v)
    return {"name": m.get("name", "N8-DMR-Modem"), "version": m.get("version", ""), "license": m.get("license", ""),
            "source": m.get("source", ""), "variants": out}


def _flash_upload_path() -> Path:
    return DATA / "firmware" / "upload.bin"


# how the STM32 gets into its bootloader – stored in data/firmware/flash.json, chosen on the firmware page
FLASH_METHODS = ("gpio", "serial", "manual")
PORT_RE = re.compile(r"^/dev/(ttyAMA\d|serial\d|ttyS\d|ttyUSB\d{1,2}|ttyACM\d{1,2}|ttyTHS\d|ttyO\d)$")


def _flash_cfg_default() -> Dict[str, Any]:
    port = str(ctx.settings.get("modem.port") or "/dev/ttyAMA0")
    return {"method": "gpio", "port": port if PORT_RE.match(port) else "/dev/ttyAMA0",
            "boot0": int(os.environ.get("N8HS_BOOT0", "20")), "nrst": int(os.environ.get("N8HS_NRST", "21")),
            "baud": 57600, "lines": "rts", "invert": False}


def _flash_cfg_check(c: Dict[str, Any]) -> Dict[str, Any]:
    """Validate a flash configuration from the browser; raises HTTPError with a readable reason."""
    out = _flash_cfg_default()
    if not isinstance(c, dict):
        return out
    m = str(c.get("method", out["method"]))
    if m not in FLASH_METHODS:
        raise HTTPError(400, "Unknown way to the bootloader.")
    port = str(c.get("port", out["port"]))
    if not PORT_RE.match(port):
        raise HTTPError(400, "Not a serial port (e.g. /dev/ttyAMA0 or /dev/ttyUSB0).")
    try:
        b0, rst, baud = int(c.get("boot0", out["boot0"])), int(c.get("nrst", out["nrst"])), int(c.get("baud", out["baud"]))
    except (TypeError, ValueError):
        raise HTTPError(400, "GPIO pins and speed must be numbers.")
    if not (2 <= b0 <= 27 and 2 <= rst <= 27) or b0 == rst or {b0, rst} & {14, 15}:
        raise HTTPError(400, "GPIO pins: two different BCM numbers from 2 to 27, not 14/15 (that is the UART).")
    if baud not in fw.BAUDS:
        raise HTTPError(400, "Speed not supported.")
    lines = "dtr" if c.get("lines") == "dtr" else "rts"
    return {"method": m, "port": port, "boot0": b0, "nrst": rst, "baud": baud, "lines": lines, "invert": bool(c.get("invert"))}


def _flash_cfg_load() -> Dict[str, Any]:
    p = DATA / "firmware" / "flash.json"
    try:
        return _flash_cfg_check(json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ValueError, HTTPError):
        return _flash_cfg_default()


def _flash_cfg_save(c: Dict[str, Any]) -> None:
    p = DATA / "firmware" / "flash.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(c, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _serial_ports() -> List[str]:
    found = []
    for pat in ("ttyAMA*", "serial*", "ttyS*", "ttyUSB*", "ttyACM*", "ttyTHS*"):
        found += sorted(str(x) for x in Path("/dev").glob(pat) if PORT_RE.match(str(x)))
    if DEMO:
        found = ["/dev/ttyAMA0", "/dev/serial0", "/dev/ttyS0", "/dev/ttyUSB0"]
    return found


@app.get("/api/admin/firmware")
async def firmware_get(request: Request):
    need_admin(request)
    s = ctx.settings.all()
    modem = dict(ctx.live.modem or {})
    radio_modem = (ctx.live.radio or {}).get("modem") or {}
    if radio_modem:
        modem.update({k: radio_modem.get(k) for k in ("description", "protocol", "n8", "port", "open", "duplex")})
    desc = str(modem.get("description") or "")
    usb = "ACM" in s["modem.port"] or "USB" in s["modem.port"]
    bundle = await asyncio.to_thread(_bundle)
    upload = None
    up = _flash_upload_path()
    if up.exists():
        meta = _upload_meta()
        try:
            upload = fw.image_info(up.read_bytes(), fw.APP_BASE_USB if meta.get("usb") else fw.FLASH_BASE,
                                   fw.MAX_IMAGE_BIG if meta.get("big") else fw.MAX_IMAGE)
            upload.update(usb=bool(meta.get("usb")), big=bool(meta.get("big")))
        except fw.FlashError as e:
            upload = {"error": str(e)}
    n8 = re.search(r"N8\.(\d+\.\d+\.\d+)", desc)
    return {"modem": modem, "port": s["modem.port"], "usb": usb, "duplex": bool(s["modem.duplex"]),
            "installed": n8.group(1) if n8 else None, "is_n8": "N8-DMR-Modem" in desc,
            "suitable": "adf7021" in desc.lower(),
            "recommended": fw.guess_variant(desc, usb, bundle["variants"]), "bundle": bundle, "upload": upload,
            "job": ctx.flash, "legacy": ctx.legacy, "demo": DEMO, "flash_cfg": _flash_cfg_load(),
            "ports": _serial_ports(), "bauds": list(fw.BAUDS)}


DEMO_PINS: Dict[str, Any] = {"boot0": False, "reset_until": 0.0}


def _demo_gpio(boot0: int, nrst: int) -> Dict[str, Any]:
    """Demo: the pins of a hat as a real Pi shows them; BOOT0 high and a reset pulse while the firmware is written."""
    t = time.time()
    busy = (ctx.flash.get("state") == "running" and (ctx.flash.get("how") or {}).get("method") == "gpio") or DEMO_PINS["boot0"]
    in_reset = t < DEMO_PINS["reset_until"]
    pin = lambda name, bcm, mode, func, level, pull="": {"name": name, "bcm": bcm, "header": fw.HEADER_PIN.get(bcm),
                                                         "mode": mode, "func": func, "level": level, "pull": pull}
    return {"access": {"tool": "pinctrl", "group": True, "ok": True, "problems": [],
                       "devices": [{"path": "/dev/gpiomem0", "group": "gpio", "mode": "660", "ok": True},
                                   {"path": "/dev/gpiochip0", "group": "gpio", "mode": "660", "ok": True}]},
            "pins": [pin("TX", fw.UART_TX, "alt", "TXD0", int(t * 7) % 5 != 0, "pn"),
                     pin("RX", fw.UART_RX, "alt", "RXD0", int(t * 5) % 4 != 0, "pu"),
                     pin("BOOT0", boot0, "output", "output", busy, "pd"),
                     pin("RST", nrst, "output", "output", not in_reset and not (ctx.flash.get("state") == "running"
                                                                            and (ctx.flash.get("progress") or 0) < 0.03), "pu")],
            "time": t}


@app.get("/api/admin/firmware/gpio")
async def firmware_gpio(request: Request):
    """Live state of TX, RX, BOOT0 and RESET plus the GPIO permissions (polled by the firmware page)."""
    need_admin(request)
    cfg = _flash_cfg_load()
    try:
        b0 = int(request.query_params.get("boot0", cfg["boot0"]))
        rst = int(request.query_params.get("nrst", cfg["nrst"]))
    except ValueError:
        raise HTTPError(400, "GPIO pins must be numbers.")
    if not (2 <= b0 <= 27 and 2 <= rst <= 27):
        raise HTTPError(400, "GPIO pins: BCM numbers from 2 to 27.")
    d = _demo_gpio(b0, rst) if DEMO else await asyncio.to_thread(fw.gpio_state, b0, rst)
    d["fix"] = permcheck.fix_command()
    return d


def _gpio_manual_check() -> Dict[str, Any]:
    """BOOT0/RESET by hand: only on the GPIO way and not while something else uses the modem."""
    cfg = _flash_cfg_load()
    if ctx.flash.get("state") in ("running", "checking"):
        raise HTTPError(409, "The firmware is being written – the pins belong to the update now.")
    if ctx.cal_running():
        raise HTTPError(409, "The calibration is running – stop it first.")
    return cfg


@app.post("/api/admin/firmware/gpio/boot0")
async def firmware_gpio_boot0(request: Request):
    """Set BOOT0 by hand: high = the modem starts its bootloader after the next reset, low = its firmware."""
    u = need_admin(request)
    b = await body(request)
    cfg = _gpio_manual_check()
    high = bool(b.get("high"))
    if DEMO:
        DEMO_PINS["boot0"] = high
    else:
        acc = await asyncio.to_thread(fw.gpio_access)
        if not acc["ok"]:
            raise HTTPError(400, "No access to the GPIO pins: " + "; ".join(acc["problems"]) + ". Repair: " + permcheck.fix_command())
        try:
            await asyncio.to_thread(fw.gpio_set, cfg["boot0"], high)
        except fw.FlashError as e:
            raise HTTPError(500, str(e))
    ctx.auth.audit("gpio_boot0", u["username"], f"GPIO {cfg['boot0']} (BOOT0) {'high' if high else 'low'}", ip_of(request))
    log.info(f"BOOT0 (GPIO {cfg['boot0']}) set {'high' if high else 'low'} by {u['username']}")
    return {"ok": True, "boot0": high}


def _demo_n8_info() -> Dict[str, Any]:
    since = DEMO_PINS.get("reset_at") or (time.time() - 3 * 3600 - 1234)
    return {"version": 1, "uptime": int(time.time() - since), "rx_overflows": 0, "tx_overflows": 0, "frame_errors": 0,
            "reset_cause": "reset pin" if DEMO_PINS.get("reset_at") else "power-on", "duplex": False, "watchdog": True, "usb": False}


@app.post("/api/admin/serial/reset")
async def serial_reset(request: Request):
    """Reset the modem on a port from the modem scan (hats on the GPIO header: RESET pin) and ask it again."""
    u = need_admin(request)
    b = await body(request)
    port = str(b.get("port", ""))
    if not PORT_RE.match(port):
        raise HTTPError(400, "Not a serial port.")
    real = port if DEMO else os.path.realpath(port)
    if not re.search(r"/dev/(ttyAMA\d|ttyS0|serial\d)$", real):
        raise HTTPError(400, "This modem is not on the GPIO header – a USB board is reset by unplugging it once.")
    await _gpio_reset(u, ip_of(request))
    s = ctx.settings.all()
    ours = os.path.realpath(s["modem.port"]) == real or s["modem.port"] == port
    await asyncio.sleep(2.5 if not DEMO else 1.5)            # the firmware starts, n8radio connects again
    info: Optional[Dict[str, Any]] = None
    if DEMO:
        info = {"protocol": 1, "description": "MMDVM_HS_Hat-v1.6.0-N8.1.0.0 20261129 14.7456MHz ADF7021 N8-DMR-Modem",
                "n8": _demo_n8_info()}
    elif ours and not ctx.legacy:
        for _ in range(10):
            try:
                m = (await ctx.radio.request("modem.info", {}, 3)) or {}
            except Exception:
                m = {}
            if m.get("open"):
                info = {"protocol": (m.get("version") or {}).get("protocol"),
                        "description": (m.get("version") or {}).get("description", ""), "n8": m.get("n8"), "via": "n8radio"}
                break
            await asyncio.sleep(1)
    elif not ours:
        from . import serialscan
        try:
            info = await asyncio.to_thread(serialscan.probe, port)
        except (OSError, Exception):
            info = None
    from .serialscan import n8_mark
    return {"ok": True, "port": port, "modem": n8_mark(info)}


async def _gpio_reset(u: Dict[str, Any], ip: str) -> None:
    cfg = _gpio_manual_check()
    if any(ctx.live.slots.values()):
        raise HTTPError(409, "Somebody is transmitting right now – please try again when the call has ended.")
    if DEMO:
        DEMO_PINS["reset_until"] = time.time() + 1.2
        DEMO_PINS["reset_at"] = time.time()
    else:
        acc = await asyncio.to_thread(fw.gpio_access)
        if not acc["ok"]:
            raise HTTPError(400, "No access to the GPIO pins: " + "; ".join(acc["problems"]) + ". Repair: " + permcheck.fix_command())
        try:
            await asyncio.to_thread(fw.gpio_pulse, cfg["nrst"])
        except fw.FlashError as e:
            raise HTTPError(500, str(e))
    ctx.auth.audit("gpio_reset", u["username"], f"GPIO {cfg['nrst']} (RST) pulse", ip)
    log.info(f"modem reset (GPIO {cfg['nrst']}) by {u['username']}")


@app.post("/api/admin/firmware/gpio/reset")
async def firmware_gpio_reset(request: Request):
    """Pulse RESET (100 ms low). With BOOT0 low the modem restarts its firmware and n8radio connects again."""
    u = need_admin(request)
    await _gpio_reset(u, ip_of(request))
    return {"ok": True}


@app.post("/api/admin/firmware/upload")
async def firmware_upload(request: Request):
    """Own firmware file (raw .bin, sent as the request body)."""
    need_admin(request)
    if int(request.headers.get("content-length") or 0) > MAX_UPLOAD + 4096:
        raise HTTPError(413, f"The file is too big (at most {MAX_UPLOAD // 1024} KB).")
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_UPLOAD:
            raise HTTPError(413, f"The file is too big (at most {MAX_UPLOAD // 1024} KB).")
    data = bytes(data)
    usb = request.query_params.get("usb") == "1"
    big = request.query_params.get("big") == "1" and not usb
    try:
        info = fw.image_info(data, fw.APP_BASE_USB if usb else fw.FLASH_BASE, fw.MAX_IMAGE_BIG if big else fw.MAX_IMAGE)
    except fw.FlashError as e:
        raise HTTPError(400, f"Not accepted: {e}")
    up = _flash_upload_path()
    up.parent.mkdir(parents=True, exist_ok=True)
    tmp = up.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, up)
    up.with_suffix(".json").write_text(json.dumps({"usb": usb, "big": big}), encoding="utf-8")
    info.update(usb=usb, big=big)
    return {"ok": True, "upload": info}


def _upload_meta() -> Dict[str, Any]:
    try:
        return json.loads(_flash_upload_path().with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _flash_event(**kw) -> None:
    ctx.flash.update(kw)
    ctx.flash["updated"] = time.time()
    asyncio.ensure_future(broadcast({"type": "flash", "job": dict(ctx.flash)}, admin_only=True))


async def _flash_job(image: bytes, method: str, label: str, who: str, ip: str,
                     how: Optional[Dict[str, Any]] = None, big: bool = False) -> None:
    loop = asyncio.get_running_loop()
    last = {"t": 0.0}
    s = ctx.settings.all()
    port = s["modem.port"]
    how = how or _flash_cfg_default()

    def progress(step: str, frac: float) -> None:
        now = time.time()
        if frac >= 1 or now - last["t"] > 0.25 or step != ctx.flash.get("step"):
            last["t"] = now
            ctx.flash.setdefault("log", []).append(f"{time.strftime('%H:%M:%S')} {step}") if step != ctx.flash.get("step") else None
            loop.call_soon_threadsafe(lambda: _flash_event(step=step, progress=round(frac, 3)))

    released = radio_down = False
    try:
        progress("Releasing the modem port", 0.01)
        if DEMO:
            await asyncio.sleep(0.5)
        elif ctx.legacy:
            ctx.n8._hold("mmdvmhost.service", "stop")
            await svc_ctl("mmdvmhost", "stop")
        else:
            try:
                await ctx.radio.request("modem.release", {}, 10)
            except (FileNotFoundError, ConnectionRefusedError):
                # n8radio is stopped (no socket): nobody holds the port, write anyway
                # (was "[Errno 2] No such file or directory" and nothing written)
                radio_down = True
                progress("The radio service n8radio is not running – the port is free", 0.01)
        released = not radio_down
        await asyncio.sleep(0.5)
        if DEMO:
            for i in range(41):
                progress("Writing" if i < 28 else "Verifying", 0.05 + 0.93 * i / 40)
                await asyncio.sleep(0.08)
            info = fw.image_info(image, fw.APP_BASE_USB if method == "usb" else fw.FLASH_BASE)
            progress("Done", 1.0)
        elif method == "usb":
            info = await asyncio.to_thread(fw.flash_usb, port, image, progress)
        else:
            reset = fw.make_reset(how["method"], how["boot0"], how["nrst"], how["lines"], how["invert"])
            info = await asyncio.to_thread(fw.flash_uart, how["port"], image, progress, reset, how["baud"],
                                           fw.MAX_IMAGE_BIG if big else fw.MAX_IMAGE)
        result = {"description": info.get("description"), "sha256": info.get("sha256")}
        _flash_event(state="checking", step="Waiting for the modem with the new firmware", progress=1.0)
        if released and not DEMO:
            released = False
            if ctx.legacy:
                await svc_ctl("mmdvmhost", "start")
            else:
                await ctx.radio.request("modem.resume", {}, 10)
        seen = ""
        for _ in range(0 if radio_down else 180 if how["method"] == "manual" and method != "usb" else 30):
            await asyncio.sleep(0.5)
            if DEMO:
                seen = info.get("description") or ""
                break
            m = (ctx.live.radio or {}).get("modem") or {}
            if not ctx.legacy:
                try:
                    m = (await ctx.radio.request("modem.info", {}, 3)) or {}
                    m = {"open": m.get("open"), "description": (m.get("version") or {}).get("description", "")}
                except Exception:
                    m = {}
            if m.get("open") and m.get("description"):
                seen = m["description"]
                break
        result["modem"] = seen
        if radio_down:
            _flash_event(state="warning", result=result,
                         step="Written and verified. The radio service n8radio is stopped – start it (System → Services) "
                              "so the modem is used again.")
        elif not seen:
            _flash_event(state="warning", result=result,
                         step="Written and verified, but the modem does not answer yet – check the settings (port, speed) "
                              "or power the hotspot off and on once.")
        else:
            _flash_event(state="done", result=result, step=f"Modem answers: {seen}")
        ctx.auth.audit("firmware_flashed", who, f"{label} → {seen or 'no answer'}", ip)
        log.info(f"modem firmware written ({label}) by {who}: {seen or 'no answer yet'}")
    except Exception as e:
        msg = str(e) or e.__class__.__name__
        _flash_event(state="failed", error=msg, step=f"Failed: {msg}")
        ctx.auth.audit("firmware_failed", who, f"{label}: {msg[:160]}", ip)
        log.warning(f"firmware update failed: {msg}")
    finally:
        if released and not DEMO:
            try:
                if ctx.legacy:
                    await svc_ctl("mmdvmhost", "start")
                else:
                    await ctx.radio.request("modem.resume", {}, 10)
            except Exception:
                pass


@app.post("/api/admin/firmware/flash")
async def firmware_flash(request: Request):
    u = need_admin(request)
    b = await body(request)
    src = str(b.get("variant", ""))
    if src == "upload":
        up = _flash_upload_path()
        if not up.exists():
            raise HTTPError(400, "No uploaded file.")
        image = up.read_bytes()
        meta = _upload_meta()
        method = "usb" if meta.get("usb") else "uart"
        big = bool(meta.get("big"))
        label = f"own file {hashlib.sha256(image).hexdigest()[:12]}"
    else:
        v = next((x for x in fw.load_manifest(FIRMWARE_DIR).get("variants", []) if x.get("id") == src), None)
        if not v:
            raise HTTPError(400, "Unknown firmware variant.")
        image = (FIRMWARE_DIR / v["file"]).read_bytes()
        if hashlib.sha256(image).hexdigest() != v.get("sha256"):
            raise HTTPError(500, "The bundled file does not match its checksum – update N8-Hotspot again.")
        method = "usb" if v.get("host") == "usb" else "uart"
        big = False
        label = f"{v['id']} {fw.load_manifest(FIRMWARE_DIR).get('version', '')}"
    try:
        fw.image_info(image, fw.APP_BASE_USB if method == "usb" else fw.FLASH_BASE, fw.MAX_IMAGE_BIG if big else fw.MAX_IMAGE)
    except fw.FlashError as e:
        raise HTTPError(400, str(e))
    how = _flash_cfg_check(b["how"]) if isinstance(b.get("how"), dict) else _flash_cfg_load()
    if not b.get("confirm"):
        raise HTTPError(400, "Please confirm.")
    if ctx.flash.get("state") in ("running", "checking"):
        raise HTTPError(409, "A firmware update is already running.")
    if ctx.cal_running():
        raise HTTPError(409, "The calibration is running – stop it first.")
    if any(ctx.live.slots.values()):
        raise HTTPError(409, "Somebody is transmitting right now – please try again when the call has ended.")
    if method != "usb" and how["method"] == "gpio" and not DEMO:
        acc = await asyncio.to_thread(fw.gpio_access)
        if not acc["ok"]:
            raise HTTPError(400, "No access to the GPIO pins: " + "; ".join(acc["problems"]) + ". Repair: "
                            + permcheck.fix_command())
    if method != "usb":
        _flash_cfg_save(how)
    via = "usb" if method == "usb" else f"{how['method']} {how['port']}"
    ctx.flash = {"state": "running", "step": "Starting", "progress": 0.0, "variant": src, "method": method,
                 "how": how if method != "usb" else None, "label": label, "started": time.time(), "by": u["username"], "log": []}
    ctx.auth.audit("firmware_started", u["username"], f"{label} via {via}", ip_of(request))
    asyncio.ensure_future(_flash_job(image, method, label, u["username"], ip_of(request), how, big))
    return {"job": ctx.flash}


# ---------------------------------------------------------------- FreeRadioID: avatars and station view
def prefetch_avatar(ev: Dict[str, Any]) -> None:
    """When a FreeRadioID member starts talking, fetch the avatar in the background."""
    call = ev.get("call") if ev.get("type") == "slot" else None
    if not call or not call.get("frid") or DEMO or not ctx.settings.get("frid.avatars"):
        return
    aid = ctx.frid.avatar_id(call["src_id"])
    if ctx.frid.avatar_due(aid):
        asyncio.get_running_loop().run_in_executor(None, ctx.frid.fetch_avatar, aid)


@app.get("/api/avatar/{rid}")
async def avatar(rid: int, request: Request):
    need_view(request)
    none = Response(status_code=404, headers={"Cache-Control": "public, max-age=3600"})
    if not ctx.settings.get("frid.avatars") or not ctx.frid.is_registered(rid):
        return none
    aid = ctx.frid.avatar_id(rid)
    if ctx.frid.avatar_due(aid) and not DEMO:
        try:
            await asyncio.wait_for(asyncio.to_thread(ctx.frid.fetch_avatar, aid), 12)
        except asyncio.TimeoutError:
            pass
    a = ctx.frid.avatar(aid)
    if not a or not a[0]:
        return none
    return Response(a[2], media_type=a[1] or "image/webp", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/api/station/{rid}")
async def station(rid: int, request: Request):
    """Station view: FreeRadioID profile plus what this hotspot heard from the station."""
    need_view(request)
    info = ctx.lookup(rid)
    prof = None
    if ctx.settings.get("frid.profiles") and not DEMO:
        prof = await asyncio.to_thread(ctx.frid.profile, rid)
    if prof is None and info:
        prof = {"callsign": info.get("callsign", ""), "name": info.get("name", ""), "city": info.get("city", ""),
                "country": info.get("country", ""), "registered": bool(info.get("frid")), "remarks": ""}
    since = time.time() - 30 * 86400
    agg = ctx.db.q("SELECT COUNT(*) AS n, COALESCE(SUM(duration),0) AS d, MIN(ts) AS first, MAX(ts) AS last, "
                   "SUM(source='rf') AS rf, AVG(CASE WHEN source='rf' THEN ber END) AS ber "
                   "FROM calls WHERE src_id = ? AND ts >= ?", (rid, since))[0]
    tgs = ctx.db.q("SELECT dst_id, COUNT(*) AS n, SUM(duration) AS d FROM calls WHERE src_id = ? AND ts >= ? AND grp = 1 "
                   "GROUP BY dst_id ORDER BY d DESC LIMIT 5", (rid, since))
    recent = ctx.db.q("SELECT ts, source, slot, dst_id, grp, duration, ber, loss, rssi FROM calls WHERE src_id = ? "
                      "ORDER BY ts DESC LIMIT 8", (rid,))
    names = ctx.tg_names()
    return {
        "id": rid, "callsign": (prof or {}).get("callsign") or info.get("callsign", ""),
        "frid": bool(info.get("frid")) or bool(prof and prof.get("registered")),
        "avatar": f"/api/avatar/{rid}" if ctx.settings.get("frid.avatars") and info.get("frid") else None,
        "profile": prof,
        "heard": {"calls": agg["n"], "duration": round(agg["d"], 1), "first": agg["first"], "last": agg["last"],
                  "rf_calls": agg["rf"] or 0, "rf_ber": None if agg["ber"] is None else round(agg["ber"], 2)},
        "talkgroups": [{"tg": r["dst_id"], "name": names.get(r["dst_id"], ""), "calls": r["n"], "duration": round(r["d"], 1)} for r in tgs],
        "recent": [{**dict(r), "group": bool(r["grp"])} for r in recent],
    }


# ---------------------------------------------------------------- background
_modem_probe = {"pid": "", "at": 0.0}


async def probe_modem(states: Dict[str, str]) -> None:
    if not ctx.legacy:
        return
    """MMDVMHost meldet „Modem geöffnet“ nur einmal beim Start. Lief er schon, als die Weboberfläche neu startete
    (z. B. nach einem Update), fehlt die Meldung – dann aus dem Journal des laufenden MMDVMHost-Prozesses nachholen."""
    if DEMO or ctx.live.modem.get("open") is not None or states.get("mmdvmhost") != "active":
        return
    now = time.time()
    if now - _modem_probe["at"] < 15:
        return
    _modem_probe["at"] = now
    from .system import run
    r = await run(["systemctl", "show", "-p", "MainPID", "--value", "mmdvmhost.service"], 5)
    pid = r["out"].strip()
    if r["rc"] != 0 or not pid.isdigit() or pid == "0":
        return
    r = await run(["journalctl", "_SYSTEMD_UNIT=mmdvmhost.service", f"_PID={pid}", "-o", "cat", "--no-pager", "-n", "400"], 10)
    if r["rc"] == 0 and ctx.live.modem_from_journal(r["out"].splitlines()):
        log.info(f"Modem-Zustand aus dem Journal von MMDVMHost (PID {pid}): {ctx.live.modem}")


async def poll_services(force: bool = False) -> None:
    states = await ctx.system.service_states()
    try:
        await probe_modem(states)
    except Exception:
        log.exception("modem probe")
    if force or states != ctx.services:
        ctx.services = states
        snap = ctx.live.snapshot()
        snap["services"] = states
        await broadcast({"type": "status", "status": snap})


async def services_task():
    while True:
        try:
            await poll_services()
        except Exception:
            log.exception("service poll")
        await asyncio.sleep(5)


def _next(hhmm: str) -> float:
    h, m = (int(x) for x in hhmm.split(":"))
    now = datetime.now()
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if t <= now:
        t += timedelta(days=1)
    return (t - now).total_seconds()


async def daily_task():
    if (ctx.ids.count == 0 or (ctx.settings.get("frid.ids") and ctx.frid.count() == 0)) and not DEMO:
        try:
            await asyncio.to_thread(ctx.refresh_ids)
        except Exception:
            pass
    while True:
        try:
            ctx.live.purge(int(ctx.settings.get("dashboard.keep_days")))
        except Exception:
            log.exception("purge")
        await asyncio.sleep(_next(ctx.settings.get("dashboard.idlist_time")))
        if not DEMO:
            try:
                await asyncio.to_thread(ctx.refresh_ids)
            except Exception:
                pass


CRASH_SERVICES = [   # welcher Teil der Weboberfläche steckt in einem Stack (Absturz-Befunde, auch für den crash-hook)
    (r"/n8hotspot/live\.py$", "Live-Daten"), (r"/n8hotspot/radio/calibrate\.py$", "Kalibrierung"), (r"/n8hotspot/radio/", "Funkdienst n8radio"), (r"/n8hotspot/configgen\.py$", "Konfiguration (ini)"),
    (r"/n8hotspot/(freeradioid|idlist|talkgroups)\.py$", "ID-Listen"), (r"/n8hotspot/stats\.py$", "Statistik"), (r"/n8hotspot/db\.py$", "Datenbank"),
    (r"/n8hotspot/updater\.py$", "Update"), (r"/n8hotspot/serialscan\.py$", "Modem-Suche"), (r"/n8hotspot/(system|permcheck)\.py$", "System"),
    (r"/n8hotspot/auth\.py$", "Anmeldung"), (r"/n8hotspot/(settings|uiconfig)\.py$", "Einstellungen"), (r"/n8hotspot/siteicons\.py$", "Site-Icons"),
    (r"/n8hotspot/app\.py$", "Weboberfläche"), (r"/(uvicorn|starlette|fastapi|websockets|paho)/", "Webinterface"),
]


@app.on_event("startup")
async def startup_crashwatch():
    """Absturz-Melder (N8 Kit): Hänger der Event-Loop, abgestürzte Tasks, harter Absturz → Admin → System → 💥 Abstürze."""
    if DEMO:
        return
    try:
        from .n8_crash import CrashWatch
        CrashWatch(str(DATA), app="N8-Hotspot", unit="n8hotspot.service", services=CRASH_SERVICES).install()
    except Exception as e:  # noqa: BLE001
        log.warning("Absturz-Melder nicht aktiv: %s", e)


@app.on_event("startup")
async def startup():
    global ctx
    if ctx is None:
        ctx = Ctx()
    loop = asyncio.get_running_loop()
    ctx.live.listeners.append(lambda ev: broadcast(ev))
    ctx.live.listeners.append(prefetch_avatar)
    write_config()
    if DEMO:
        demo.seed_ids(ctx.db, ctx.frid)
        ctx.ids.count = int(ctx.db.q("SELECT COUNT(*) AS n FROM dmrids")[0]["n"])
        ctx.ids.updated = time.time() - 3 * 3600
        demo.seed_history(ctx.db)
        ctx.live._load_last_heard()
        ctx.live.mqtt_connected = True
        ctx.live.loop = loop
        ctx.live.feed = "n8radio"
        _keep(asyncio.ensure_future(demo.run(ctx.live)))
        try:
            ctx.demo_radio = await demo.start_radio(DATA, ctx.settings.all(), ctx.live)
        except Exception as e:
            log.warning(f"demo radio simulator not started: {e}")
    elif ctx.legacy:
        ctx.live.start_mqtt(loop, os.environ.get("N8HS_MQTT_HOST", "127.0.0.1"), int(os.environ.get("N8HS_MQTT_PORT", "1883")))
    else:
        ctx.live.start_radio(loop, ctx.radio)
    _keep(asyncio.ensure_future(services_task()))
    _keep(asyncio.ensure_future(daily_task()))
    _keep(asyncio.ensure_future(update_task()))
    _keep(asyncio.ensure_future(refresh_link_icons()))
    _keep(asyncio.ensure_future(midnight_site_icon_refresh()))
    if not DEMO:                         # 🧹 2.10: Datenbank 1× pro Woche prüfen, verkleinern, optimieren (So 04:00)
        from . import n8_dbmaint
        ctx.dbmaint = n8_dbmaint.Weekly(lambda: [(ctx.db.path, ctx.db.conn, ctx.db.lock)], DATA / "dbmaint.json", log=log.warning)
        ctx.dbmaint.start()
    log.info(f"🌙 N8-Hotspot {__version__} started{' (demo mode)' if DEMO else ''}; data in {DATA}")


@app.on_event("shutdown")
async def shutdown():
    if ctx and ctx.demo_radio:
        await demo.stop_radio(ctx.demo_radio)


app.mount("/static", StaticFiles(directory=STATIC), name="static")
