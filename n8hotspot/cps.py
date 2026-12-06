"""
📟 CPS (3.6.0) – Programmier- und Konfigurationsfunktion des Hotspots.

* Profil sichern: alle Einstellungen (Passwörter nur auf Wunsch) plus die eigenen Frequenzpläne als
  ``.n8cps``-Datei (JSON). Dasselbe Format liest der Image-Builder und schreibt es ins Image.
* Profil laden: zuerst eine Vorschau (was ändert sich, passt es zur Betriebsart und Hardware), dann übernehmen.
* Grundeinstellungen voreinstellen: benannte Profile auf dem Hotspot speichern und mit einem Klick laden.
* Eigene Frequenzpläne (CSV/CHIRP) und RepeaterMap-Daten liegen in der Datenbank.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional

from . import bandplan
from .db import DB
from .settings import BY_KEY, FIELDS, Settings, SettingsError, validate

FORMAT = "n8-cps"
FORMAT_VERSION = 1
MAX_PROFILES = 30

SCHEMA = """
CREATE TABLE IF NOT EXISTS cps_profiles (
    name       TEXT PRIMARY KEY COLLATE NOCASE,
    data       TEXT NOT NULL,              -- JSON in the .n8cps format
    created_at REAL NOT NULL,
    created_by TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS cps_plans (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    source     TEXT NOT NULL DEFAULT '',
    channels   TEXT NOT NULL,              -- JSON list
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS cps_repeaters (
    id      INTEGER PRIMARY KEY CHECK (id = 1),
    source  TEXT NOT NULL,
    data    TEXT NOT NULL,                 -- JSON list (bandplan.parse_repeatermap)
    updated REAL NOT NULL
);
"""

# never in a profile: what belongs to this one device or is only bookkeeping of the mode switch
NOT_IN_PROFILE = {"band.afu_rx", "band.afu_tx", "band.afu_duplex", "band.afu_power"}


class CPSError(Exception):
    """Message is shown to the user."""


def _name(v: Any, what: str = "Name") -> str:
    s = str(v or "").strip()
    if not re.fullmatch(r"[\w .,()+&#/-]{1,40}", s):
        raise CPSError(f"{what}: 1–40 letters, digits, spaces or . , ( ) + - / & #.")
    return s


class CPS:
    def __init__(self, db: DB, settings: Settings, version: str = ""):
        self.db, self.settings, self.version = db, settings, version
        db.conn.executescript(SCHEMA)

    # ------------------------------------------------------------------ profiles
    def export(self, secrets: bool = False, name: str = "", plans: bool = True) -> Dict[str, Any]:
        v = self.settings.all()
        out: Dict[str, Any] = {}
        for f in FIELDS:
            if f.key in NOT_IN_PROFILE:
                continue
            if f.kind == "password" and not secrets:
                continue
            out[f.key] = v[f.key]
        return {"format": FORMAT, "version": FORMAT_VERSION, "app": f"N8-HotSpot {self.version}".strip(),
                "name": name or f"{v.get('station.callsign') or 'Hotspot'} {time.strftime('%Y-%m-%d')}",
                "created": int(time.time()), "band_mode": v.get("band.mode", "afu"), "secrets": bool(secrets),
                "settings": out, "plans": self.own_plans() if plans else []}

    @staticmethod
    def read(data: Any) -> Dict[str, Any]:
        """Check a .n8cps file (dict or JSON text)."""
        if isinstance(data, (str, bytes)):
            try:
                data = json.loads(data)
            except ValueError:
                raise CPSError("This is not a CPS profile (no JSON).")
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise CPSError("This is not an N8-HotSpot CPS profile (.n8cps).")
        if int(data.get("version") or 0) > FORMAT_VERSION:
            raise CPSError("The profile is from a newer N8-HotSpot – please update first.")
        if not isinstance(data.get("settings"), dict):
            raise CPSError("The profile has no settings.")
        return data

    def preview(self, data: Any) -> Dict[str, Any]:
        p = self.read(data)
        cur = self.settings.all()
        changes, unknown, skipped = self._changes(p)
        rows = []
        for k, new in changes.items():
            f = BY_KEY[k]
            old = cur.get(k)
            try:
                new_v = validate(f, new)
            except SettingsError as e:
                rows.append({"key": k, "label": f.label, "section": f.section, "old": old, "new": new, "error": str(e)})
                continue
            if new_v == old:
                continue
            if f.kind == "password":
                old, new_v = ("••••••••" if old else ""), "••••••••"
            rows.append({"key": k, "label": f.label, "section": f.section, "old": old, "new": new_v, "kind": f.kind})
        merged = {**cur, **{r["key"]: r["new"] for r in rows if "error" not in r and BY_KEY[r["key"]].kind != "password"}}
        return {"name": p.get("name", ""), "app": p.get("app", ""), "created": p.get("created"),
                "band_mode": p.get("band_mode", "afu"), "secrets": bool(p.get("secrets")), "changes": rows,
                "unknown": unknown, "skipped": skipped, "plans": [{"name": x.get("name"), "channels": len(x.get("channels") or [])}
                                                                 for x in p.get("plans") or [] if isinstance(x, dict)],
                "problems": bandplan.check(merged)}

    @staticmethod
    def _changes(p: Dict[str, Any]):
        changes, unknown, skipped = {}, [], []
        for k, v in p["settings"].items():
            if k in NOT_IN_PROFILE:
                continue
            f = BY_KEY.get(k)
            if not f:
                unknown.append(k)
                continue
            if f.kind == "password" and v in (None, "", "••••••••"):
                skipped.append(k)
                continue
            changes[k] = v
        return changes, unknown, skipped

    def apply(self, data: Any, who: str = "", with_plans: bool = True) -> Dict[str, Any]:
        p = self.read(data)
        changes, unknown, _ = self._changes(p)
        cur = self.settings.all()
        mode = str(changes.get("band.mode", cur.get("band.mode", "afu")))
        if mode != "afu" and cur.get("band.mode", "afu") == "afu":
            # remember the AFU frequencies like the mode switch does
            changes.update({"band.afu_rx": cur["modem.rx_freq"], "band.afu_tx": cur["modem.tx_freq"],
                            "band.afu_duplex": cur["modem.duplex"], "band.afu_power": cur.get("station.power") or 0})
        changed = self.settings.update(changes, who or "cps")          # validates everything incl. bandplan.check
        n_plans = 0
        if with_plans:
            for pl in p.get("plans") or []:
                if isinstance(pl, dict) and pl.get("channels"):
                    self.save_plan(str(pl.get("name") or "Plan"), pl["channels"], str(pl.get("source") or "CPS profile"))
                    n_plans += 1
        return {"changed": [f.key for f in changed], "restart": any(f.restart for f in changed), "plans": n_plans,
                "unknown": unknown}

    def profiles(self) -> List[Dict[str, Any]]:
        out = []
        for r in self.db.q("SELECT name, data, created_at, created_by FROM cps_profiles ORDER BY name COLLATE NOCASE"):
            try:
                d = json.loads(r["data"])
            except ValueError:
                continue
            out.append({"name": r["name"], "created": r["created_at"], "by": r["created_by"], "band_mode": d.get("band_mode", "afu"),
                        "secrets": bool(d.get("secrets")), "callsign": d.get("settings", {}).get("station.callsign", ""),
                        "rx_freq": d.get("settings", {}).get("modem.rx_freq"), "plans": len(d.get("plans") or [])})
        return out

    def profile(self, name: str) -> Dict[str, Any]:
        r = self.db.q("SELECT data FROM cps_profiles WHERE name = ?", (name,))
        if not r:
            raise CPSError("Profile not found.")
        return json.loads(r[0]["data"])

    def save_profile(self, name: str, data: Optional[Dict[str, Any]] = None, who: str = "", secrets: bool = True) -> str:
        name = _name(name, "Profile name")
        if data is None:
            data = self.export(secrets=secrets, name=name)
        else:
            data = self.read(data)
            data["name"] = name
        exists = self.db.q("SELECT 1 FROM cps_profiles WHERE name = ?", (name,))
        if not exists and len(self.db.q("SELECT name FROM cps_profiles")) >= MAX_PROFILES:
            raise CPSError(f"At most {MAX_PROFILES} profiles – delete one first.")
        self.db.x("INSERT INTO cps_profiles (name, data, created_at, created_by) VALUES (?,?,?,?) ON CONFLICT(name) DO UPDATE "
                  "SET data=excluded.data, created_at=excluded.created_at, created_by=excluded.created_by",
                  (name, json.dumps(data, ensure_ascii=False), time.time(), who))
        return name

    def delete_profile(self, name: str) -> bool:
        return self.db.x("DELETE FROM cps_profiles WHERE name = ?", (name,)).rowcount > 0

    # ------------------------------------------------------------------ frequency plans
    def own_plans(self) -> List[Dict[str, Any]]:
        return [{"id": r["id"], "name": r["name"], "source": r["source"], "builtin": False, "note": "",
                 "channels": json.loads(r["channels"]), "created": r["created_at"]}
                for r in self.db.q("SELECT * FROM cps_plans ORDER BY name COLLATE NOCASE")]

    def plans(self) -> List[Dict[str, Any]]:
        v = self.settings.all()
        out = []
        for pl in bandplan.builtin_plans() + self.own_plans():
            chans = []
            for c in pl["channels"]:
                chans.append({**c, "why_not": bandplan.allowed_channel(v, int(c["rx"]), int(c["tx"])),
                              "active": int(c["rx"]) == int(v["modem.rx_freq"]) and
                              int(c["tx"]) == int(v["modem.tx_freq"] if v["modem.duplex"] else v["modem.rx_freq"])})
            out.append({**pl, "channels": chans})
        return out

    def save_plan(self, name: str, channels: List[Dict[str, Any]], source: str = "") -> str:
        name = _name(name, "Plan name")
        clean = []
        for c in channels[:bandplan.MAX_CHANNELS]:
            if not isinstance(c, dict):
                continue
            rx = bandplan.parse_mhz(c.get("rx")) if not isinstance(c.get("rx"), int) else int(c["rx"])
            tx = bandplan.parse_mhz(c.get("tx")) if not isinstance(c.get("tx"), int) else int(c["tx"])
            if not rx:
                continue
            try:
                cc = max(0, min(15, int(c.get("cc", 1))))
            except (TypeError, ValueError):
                cc = 1
            clean.append({"name": str(c.get("name") or bandplan.mhz(rx))[:40], "rx": rx, "tx": tx or rx, "cc": cc,
                          "slot": 1 if str(c.get("slot")) == "1" else 2, "note": str(c.get("note") or "")[:80]})
        if not clean:
            raise CPSError("The plan has no channel.")
        pid = "own-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]
        self.db.x("INSERT INTO cps_plans (id, name, source, channels, created_at) VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE "
                  "SET name=excluded.name, source=excluded.source, channels=excluded.channels, created_at=excluded.created_at",
                  (pid, name, source[:60], json.dumps(clean), time.time()))
        return pid

    def delete_plan(self, pid: str) -> bool:
        return self.db.x("DELETE FROM cps_plans WHERE id = ?", (pid,)).rowcount > 0

    def use_channel(self, plan_id: str, index: int, who: str = ""):
        pl = next((p for p in bandplan.builtin_plans() + self.own_plans() if p["id"] == plan_id), None)
        if not pl or not 0 <= index < len(pl["channels"]):
            raise CPSError("Channel not found.")
        c = pl["channels"][index]
        v = self.settings.all()
        rx, tx = int(c["rx"]), int(c["tx"])
        why = bandplan.allowed_channel(v, rx, tx)
        if why:
            raise CPSError(why)
        changes = {"modem.rx_freq": rx, "modem.tx_freq": tx, "dmr.color_code": int(c.get("cc", 1))}
        if rx == tx:
            changes["modem.duplex"] = False
            changes["dmr.slot1"] = False
        return self.settings.update(changes, who), c

    # ------------------------------------------------------------------ RepeaterMap
    def save_repeaters(self, rows: List[Dict[str, Any]], source: str) -> int:
        self.db.x("INSERT INTO cps_repeaters (id, source, data, updated) VALUES (1,?,?,?) ON CONFLICT(id) DO UPDATE "
                  "SET source=excluded.source, data=excluded.data, updated=excluded.updated",
                  (source[:120], json.dumps(rows, ensure_ascii=False), time.time()))
        return len(rows)

    def repeaters(self) -> Dict[str, Any]:
        r = self.db.q("SELECT * FROM cps_repeaters WHERE id = 1")
        if not r:
            return {"source": "", "updated": None, "rows": []}
        return {"source": r[0]["source"], "updated": r[0]["updated"], "rows": json.loads(r[0]["data"])}

    def clear_repeaters(self) -> None:
        self.db.x("DELETE FROM cps_repeaters")
