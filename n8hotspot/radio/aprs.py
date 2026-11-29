# SPDX-License-Identifier: GPL-3.0-or-later
"""
D-APRS: positions to APRS-IS.

* the hotspot itself (GPS or fixed position) with SmartBeaconing: fast when moving, slow when
  standing, extra beacons in curves
* positions that radios send over DMR (GPS info LC) are gated with the radio's callsign

The APRS-IS passcode is computed from the callsign unless one is configured. Packets are built
from validated numbers only (no free text from the air ends up in the path).
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, Optional

from .gps import distance_m

log = logging.getLogger("n8radio.aprs")

TOCALL = "APN8HS"
VERSION = "N8-Hotspot 2.0"
CALL_RE = re.compile(r"^[A-Z0-9]{3,7}(-([0-9]|1[0-5]))?$")


def passcode(callsign: str) -> int:
    """Standard APRS-IS passcode of the base callsign (without SSID)."""
    call = callsign.upper().split("-")[0][:10]
    h = 0x73E2
    for i in range(0, len(call), 2):
        h ^= ord(call[i]) << 8
        if i + 1 < len(call):
            h ^= ord(call[i + 1])
    return h & 0x7FFF


def _lat(v: float) -> str:
    hemi = "N" if v >= 0 else "S"
    v = abs(v)
    d = int(v)
    m = (v - d) * 60
    if round(m, 2) >= 60:
        d, m = d + 1, 0.0
    return f"{d:02d}{m:05.2f}{hemi}"


def _lon(v: float) -> str:
    hemi = "E" if v >= 0 else "W"
    v = abs(v)
    d = int(v)
    m = (v - d) * 60
    if round(m, 2) >= 60:
        d, m = d + 1, 0.0
    return f"{d:03d}{m:05.2f}{hemi}"


def clean_comment(text: str, n: int = 43) -> str:
    return "".join(ch for ch in str(text) if 32 <= ord(ch) < 127 and ch not in "|~")[:n]


def position_packet(src: str, lat: float, lon: float, symbol: str = "/r", comment: str = "",
                    course: Optional[float] = None, speed_kmh: Optional[float] = None, alt_m: Optional[float] = None,
                    via: str = "TCPIP*") -> str:
    table, code = (symbol + "/r")[:2] if len(symbol) >= 2 else ("/", "r")
    body = f"!{_lat(lat)}{table}{_lon(lon)}{code}"
    if course is not None and speed_kmh is not None and speed_kmh >= 2:
        body += f"{int(round(course)) % 360 or 360:03d}/{min(999, int(round(speed_kmh / 1.852))):03d}"
    if alt_m is not None:
        body += f"/A={max(-99999, min(999999, int(round(alt_m * 3.28084)))):06d}"
    body += clean_comment(comment)
    return f"{src}>{TOCALL},{via}:{body}"


class SmartBeacon:
    """SmartBeaconing (HamHUD): rate follows speed, corner pegging on turns."""

    def __init__(self, fast_rate: float = 60, slow_rate: float = 1800, fast_speed: float = 90,
                 slow_speed: float = 5, min_turn: float = 28, turn_slope: float = 26, min_interval: float = 30):
        self.fast_rate, self.slow_rate = fast_rate, slow_rate
        self.fast_speed, self.slow_speed = fast_speed, slow_speed
        self.min_turn, self.turn_slope, self.min_interval = min_turn, turn_slope, min_interval
        self.last_time = 0.0
        self.last_course: Optional[float] = None
        self.last_pos: Optional[Dict[str, float]] = None

    def due(self, pos: Dict[str, Any], now: float) -> bool:
        since = now - self.last_time
        if not self.last_time:
            return True
        if since < self.min_interval:
            return False
        speed = float(pos.get("speed_kmh") or 0)
        if speed <= self.slow_speed:
            # standing still: slow rate, or right away if we were moved a lot without speed info
            if self.last_pos and distance_m(self.last_pos, pos) > 500:
                return True
            return since >= self.slow_rate
        if speed >= self.fast_speed:
            rate = self.fast_rate
        else:
            rate = self.fast_rate * self.fast_speed / speed
        if since >= min(rate, self.slow_rate):
            return True
        course = pos.get("course")
        if course is not None and self.last_course is not None:
            turn = abs((course - self.last_course + 180) % 360 - 180)
            threshold = self.min_turn + self.turn_slope / max(speed, 1)
            if turn > threshold and since >= 15:
                return True
        return False

    def sent(self, pos: Dict[str, Any], now: float) -> None:
        self.last_time = now
        self.last_course = pos.get("course")
        self.last_pos = {"lat": pos["lat"], "lon": pos["lon"]}


class APRSClient:
    def __init__(self, callsign: str, ssid: str = "", server: str = "euro.aprs2.net", port: int = 14580,
                 code: Optional[int] = None, symbol: str = "/r", comment: str = "", radio_ssid: str = "7",
                 radio_positions: bool = True, beacon: bool = True):
        base = callsign.upper().strip()
        self.call = f"{base}-{ssid}" if ssid and ssid != "0" else base
        self.server, self.port = server, port
        self.code = code if code is not None else passcode(base)
        self.symbol, self.comment = symbol, comment
        self.radio_ssid = radio_ssid
        self.radio_positions = radio_positions
        self.beacon = beacon
        self.beaconer = SmartBeacon()
        self.state = "off"
        self.error = ""
        self.sent = 0
        self.last_packet = ""
        self.recent: Deque[Dict[str, Any]] = deque(maxlen=30)
        self.radio_last: Dict[int, float] = {}
        self.lookup: Callable[[int], str] = lambda rid: ""
        self.position: Callable[[], Optional[Dict[str, Any]]] = lambda: None
        self._q: asyncio.Queue = asyncio.Queue(maxsize=50)
        self._task: Optional[asyncio.Task] = None
        self._timer: Optional[asyncio.Task] = None

    def valid(self) -> bool:
        return bool(CALL_RE.match(self.call)) and not self.call.startswith("N0CALL")

    def start(self) -> None:
        if not self.valid():
            self.state, self.error = "off", "no valid callsign"
            return
        self._task = asyncio.ensure_future(self._run())
        self._timer = asyncio.ensure_future(self._beacon_loop())

    async def stop(self) -> None:
        for t in (self._task, self._timer):
            if t:
                t.cancel()
                try:
                    await t
                except (asyncio.CancelledError, Exception):
                    pass

    def _queue(self, line: str, what: Dict[str, Any]) -> None:
        if self._q.full():
            try:
                self._q.get_nowait()
            except asyncio.QueueEmpty:
                pass
        self._q.put_nowait(line)
        self.recent.appendleft({**what, "time": time.time(), "packet": line})

    def beacon_now(self, force: bool = False) -> bool:
        pos = self.position()
        if not pos or not self.beacon:
            return False
        now = time.time()
        if not force and not self.beaconer.due(pos, now):
            return False
        self.beaconer.sent(pos, now)
        line = position_packet(self.call, pos["lat"], pos["lon"], self.symbol, self.comment or VERSION,
                               pos.get("course"), pos.get("speed_kmh"), pos.get("alt"))
        self._queue(line, {"kind": "hotspot", "call": self.call, "lat": pos["lat"], "lon": pos["lon"]})
        return True

    def radio_position(self, ev: Dict[str, Any]) -> bool:
        """GPS info from a radio (decoded from the DMR stream)."""
        if not self.radio_positions:
            return False
        rid = int(ev.get("src_id") or 0)
        now = time.time()
        if now - self.radio_last.get(rid, 0) < 30:
            return False
        call = (self.lookup(rid) or "").upper()
        if not re.fullmatch(r"[A-Z0-9]{3,7}", call):
            return False
        src = f"{call}-{self.radio_ssid}" if self.radio_ssid and self.radio_ssid != "0" else call
        if not CALL_RE.match(src):
            return False
        self.radio_last[rid] = now
        line = position_packet(src, float(ev["lat"]), float(ev["lon"]), "/[", f"DMR {rid} via {self.call}",
                               via=f"qAR,{self.call}")
        self._queue(line, {"kind": "radio", "call": src, "id": rid, "lat": ev["lat"], "lon": ev["lon"]})
        return True

    async def _beacon_loop(self) -> None:
        while True:
            await asyncio.sleep(10)
            try:
                self.beacon_now()
            except Exception:
                log.exception("beacon failed")

    async def _run(self) -> None:
        backoff = 5.0
        while True:
            try:
                self.state = "connecting"
                reader, writer = await asyncio.wait_for(asyncio.open_connection(self.server, self.port), 15)
                try:
                    greeting = await asyncio.wait_for(reader.readline(), 15)
                    if not greeting.startswith(b"#"):
                        raise ConnectionError("not an APRS-IS server")
                    writer.write(f"user {self.call} pass {self.code} vers N8-Hotspot 2.0\r\n"
                                 .encode("ascii"))
                    await writer.drain()
                    resp = await asyncio.wait_for(reader.readline(), 15)
                    text = resp.decode("ascii", "replace")
                    if "unverified" in text:
                        raise ConnectionError("APRS-IS: passcode not accepted (unverified)")
                    if "verified" not in text:
                        raise ConnectionError(f"APRS-IS: no login answer ({text.strip()[:60]})")
                    self.state, self.error = "connected", ""
                    backoff = 5.0
                    log.info(f"APRS-IS {self.server}:{self.port} logged in as {self.call}")
                    await self._pump(reader, writer)
                finally:
                    writer.close()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                msg = str(e) or e.__class__.__name__
                if msg != self.error:
                    log.warning(f"APRS-IS: {msg}")
                self.state, self.error = "failed", msg
            await asyncio.sleep(backoff)
            backoff = min(300.0, backoff * 2)

    async def _pump(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        async def drain_input():
            while True:
                line = await reader.readline()      # server comments / keep-alives
                if not line:
                    raise ConnectionError("server closed the connection")

        rx = asyncio.ensure_future(drain_input())
        try:
            while True:
                get = asyncio.ensure_future(self._q.get())
                done, _ = await asyncio.wait({get, rx}, timeout=120, return_when=asyncio.FIRST_COMPLETED)
                if rx in done:
                    get.cancel()
                    rx.result()
                if get in done:
                    line = get.result()
                    writer.write((line + "\r\n").encode("ascii", "replace"))
                    await writer.drain()
                    self.sent += 1
                    self.last_packet = line
                else:
                    get.cancel()
                    writer.write(b"# keepalive\r\n")
                    await writer.drain()
        finally:
            rx.cancel()

    def snapshot(self) -> Dict[str, Any]:
        return {"state": self.state, "error": self.error, "call": self.call, "server": f"{self.server}:{self.port}",
                "sent": self.sent, "recent": list(self.recent)[:10]}
