"""📶 WLAN im Demo-Modus (N8HS_DEMO=1): ein ausgedachter Hotspot mit zwei WLAN-Profilen und Nachbarnetzen.

Gleiche Antworten wie der root-Helfer (n8hotspot/wifi.py), damit Weboberfläche, Tests und Screenshots ohne echtes WLAN laufen.
Änderungen gelten sofort (ohne Rückfall) und nur bis zum Neustart.
"""
from __future__ import annotations

import copy
import time
from typing import Any, Dict, List

from . import wifi

_SCAN = [
    {"ssid": "Heimnetz", "bssid": "3c:a6:2f:11:22:33", "dbm": -48, "freq": 2437, "security": "wpa2", "aps": 2, "bands": ["2,4 GHz", "5 GHz"]},
    {"ssid": "Shack-WLAN", "bssid": "c8:0e:14:aa:bb:cc", "dbm": -63, "freq": 2462, "security": "wpa2/wpa3", "aps": 1, "bands": ["2,4 GHz"]},
    {"ssid": "FRITZ!Box 7530 KL", "bssid": "dc:39:6f:01:02:03", "dbm": -71, "freq": 2412, "security": "wpa2", "aps": 1, "bands": ["2,4 GHz"]},
    {"ssid": "Vodafone-A3F2", "bssid": "f0:b0:14:04:05:06", "dbm": -78, "freq": 5180, "security": "wpa3", "aps": 1, "bands": ["5 GHz"]},
    {"ssid": "Gast", "bssid": "3c:a6:2f:11:22:34", "dbm": -50, "freq": 2437, "security": "open", "aps": 1, "bands": ["2,4 GHz"]},
    {"ssid": "Firma-802.1X", "bssid": "00:1a:1e:07:08:09", "dbm": -84, "freq": 5500, "security": "enterprise", "aps": 1, "bands": ["5 GHz"]},
]


class DemoWifi:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.ssid = "Heimnetz"
        self.country = "DE"
        self.ip: Dict[str, Any] = {"mode": "dhcp", "configured": True}
        self.saved: List[Dict[str, Any]] = [
            {"ssid": "Heimnetz", "security": "wpa", "hidden": False, "disabled": False},
            {"ssid": "Shack-WLAN", "security": "wpa", "hidden": False, "disabled": False},
            {"ssid": "Handy-Hotspot", "security": "sae", "hidden": False, "disabled": True},
        ]
        self.last: Dict[str, Any] = {}

    # ---------------------------------------------------------------- Antworten wie wifi.py
    def _networks(self) -> List[Dict[str, Any]]:
        n = len(self.saved)
        return [{**s, "priority": n - i, "current": s["ssid"] == self.ssid} for i, s in enumerate(self.saved)]

    def status(self) -> Dict[str, Any]:
        cur = next((b for b in _SCAN if b["ssid"] == self.ssid), None)
        dbm = cur["dbm"] if cur else None
        ch, band = wifi.freq_channel(cur["freq"] if cur else None)
        addr = self.ip.get("address") if self.ip.get("mode") == "static" else "192.168.178.57"
        prefix = self.ip.get("prefix", 24) if self.ip.get("mode") == "static" else 24
        return {"ok": True, "backend": "ifupdown", "iface": "wlan0", "present": True, "ifaces": ["wlan0"], "rfkill": False,
                "lan": [{"iface": "eth0", "up": False, "ipv4": []}], "uplink": "wlan0" if cur else "", "router": "192.168.178.1",
                "dietpi_disabled": False, "apply": None, "last": self.last or None, "wpa_state": "COMPLETED" if cur else "DISCONNECTED",
                "networks": self._networks(), "country": self.country, "ip": dict(self.ip), "ssid": self.ssid if cur else "",
                "config_file": "/etc/wpa_supplicant/wpa_supplicant.conf", "wpa_running": True,
                "connected": bool(cur), "ipv4": [f"{addr}/{prefix}"] if cur else [], "bssid": cur["bssid"] if cur else "",
                "freq": cur["freq"] if cur else None, "channel": ch, "band": band, "dbm": dbm, "pct": wifi.dbm_pct(dbm),
                "rate": "72.2 MBit/s" if cur else "", "mac": "b8:27:eb:5a:c8:fa", "state": "connected" if cur else "disconnected"}

    def scan(self) -> Dict[str, Any]:
        nets: List[Dict[str, Any]] = []
        known = {s["ssid"] for s in self.saved}
        for b in _SCAN:
            ch, band = wifi.freq_channel(b["freq"])
            nets.append({**copy.deepcopy(b), "pct": wifi.dbm_pct(b["dbm"]), "channel": ch, "band": band, "known": b["ssid"] in known,
                         "current": b["ssid"] == self.ssid, "supported": b["security"] not in ("enterprise", "wep")})
        nets.sort(key=lambda n: (not n["current"], -n["dbm"]))
        return {"ok": True, "iface": "wlan0", "networks": nets, "hidden": 1, "time": time.time()}

    def _done(self, kind: str, desc: str, target: str = "", **extra: Any) -> Dict[str, Any]:
        st = self.status()
        self.last = {"ok": True, "kind": kind, "desc": desc, "target": target, "time": time.time(), "ssid": st["ssid"],
                     "ipv4": st["ipv4"], "message": f"{desc}: übernommen (Demo)", **extra}
        return {"ok": True, "started": False, **self.last}

    def call(self, cmd: str, d: Dict[str, Any]) -> Dict[str, Any]:
        if cmd == "status":
            return self.status()
        if cmd == "scan":
            return self.scan()
        ssid = d.get("ssid")
        if cmd == "connect":
            if not wifi.valid_ssid(ssid):
                return {"ok": False, "message": "Ungültiger Netzname (1–32 Byte)"}
            old = next((s for s in self.saved if s["ssid"] == ssid), None)
            if old is None and d.get("security") != "open" and not wifi.valid_password(d.get("password") or "", d.get("security") or "wpa"):
                return {"ok": False, "message": "Passwort: 8–63 Zeichen (Buchstaben, Ziffern, Satzzeichen)"}
            self.saved = [s for s in self.saved if s["ssid"] != ssid]
            self.saved.insert(0, {"ssid": ssid, "security": d.get("security") or "wpa", "hidden": bool(d.get("hidden")), "disabled": False})
            if any(b["ssid"] == ssid for b in _SCAN):
                self.ssid = ssid
                return self._done("connect", f"Verbinden mit „{ssid}“", ssid)
            self.last = {"ok": False, "kind": "connect", "desc": f"Verbinden mit „{ssid}“", "target": ssid, "time": time.time(),
                         "rolled_back": True, "reason_code": "none", "back": True, "ssid": self.ssid, "ipv4": self.status()["ipv4"],
                         "message": f"Verbinden mit „{ssid}“: keine Verbindung – alte Einstellung wiederhergestellt"}
            self.saved = self.saved[1:]
            return {"ok": True, "started": False, **self.last}
        if cmd == "save":
            old_ssid = d.get("old_ssid") or ssid
            old = next((s for s in self.saved if s["ssid"] == old_ssid), None)
            entry = {"ssid": ssid, "security": d.get("security") or "wpa", "hidden": bool(d.get("hidden")), "disabled": d.get("auto", True) is False}
            if old is not None:
                self.saved[self.saved.index(old)] = entry
                if self.ssid == old_ssid:
                    self.ssid = ssid
            else:
                self.saved.append(entry)
            return self._done("save", f"Profil „{ssid}“ gespeichert", ssid)
        if cmd == "forget":
            if not any(s["ssid"] == ssid for s in self.saved):
                return {"ok": False, "message": f"„{ssid}“ ist nicht gespeichert"}
            if ssid == self.ssid and len(self.saved) == 1:
                return {"ok": False, "message": "Das ist das einzige Netz und kein LAN ist verbunden – der Hotspot wäre danach nicht mehr erreichbar."}
            self.saved = [s for s in self.saved if s["ssid"] != ssid]
            if ssid == self.ssid:
                self.ssid = next((s["ssid"] for s in self.saved if not s["disabled"] and any(b["ssid"] == s["ssid"] for b in _SCAN)), "")
            return self._done("forget", f"„{ssid}“ löschen")
        if cmd == "priority":
            order = [s for s in d.get("order") or [] if any(x["ssid"] == s for x in self.saved)]
            order += [x["ssid"] for x in self.saved if x["ssid"] not in order]
            self.saved = [next(x for x in self.saved if x["ssid"] == s) for s in order]
            return self._done("priority", "Reihenfolge der Netze")
        if cmd == "ip":
            ip, err = wifi.check_ip_config(d)
            if ip is None:
                return {"ok": False, "message": err}
            self.ip = {**ip, "configured": True}
            return self._done("ip", "IP-Adresse: automatisch (DHCP)" if ip["mode"] == "dhcp" else f"IP-Adresse: {ip['address']}/{ip['prefix']}")
        if cmd == "country":
            self.country = str(d.get("country") or "DE").upper()
            return self._done("country", f"Ländercode {self.country}")
        return {"ok": False, "message": "unbekannter Befehl"}


DEMO_WIFI = DemoWifi()
