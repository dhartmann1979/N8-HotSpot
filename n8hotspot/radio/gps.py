# SPDX-License-Identifier: GPL-3.0-or-later
"""
Position of the hotspot: gpsd (TCP, JSON), an NMEA receiver on a serial port, or fixed coordinates.

Everything is validated: NMEA checksums, coordinate ranges, fix quality. A receiver that stops
talking is reopened with back-off; the last fix ages out after ``STALE_AFTER`` seconds.
"""
from __future__ import annotations

import asyncio
import json
import logging
import math
import time
from typing import Any, Callable, Dict, Optional

from .modem import SerialPort

log = logging.getLogger("n8radio.gps")

STALE_AFTER = 30.0


def nmea_checksum_ok(line: str) -> bool:
    if not line.startswith("$") or "*" not in line:
        return False
    body, _, cs = line[1:].partition("*")
    try:
        want = int(cs[:2], 16)
    except ValueError:
        return False
    got = 0
    for ch in body:
        got ^= ord(ch)
    return got == want


def _coord(value: str, hemi: str, deg_digits: int) -> Optional[float]:
    if not value or len(value) < deg_digits + 2:
        return None
    try:
        deg = int(value[:deg_digits])
        minutes = float(value[deg_digits:])
    except ValueError:
        return None
    if minutes >= 60:
        return None
    v = deg + minutes / 60.0
    if hemi in ("S", "W"):
        v = -v
    elif hemi not in ("N", "E"):
        return None
    return v


def parse_nmea(line: str) -> Optional[Dict[str, Any]]:
    """RMC (position, speed, course) and GGA (fix quality, satellites, altitude). -> partial fix."""
    line = line.strip()
    if not nmea_checksum_ok(line):
        return None
    f = line[1:line.index("*")].split(",")
    kind = f[0][2:]
    try:
        if kind == "RMC" and len(f) >= 10:
            if f[2] != "A":
                return {"fix": 0}
            lat, lon = _coord(f[3], f[4], 2), _coord(f[5], f[6], 3)
            if lat is None or lon is None:
                return None
            out: Dict[str, Any] = {"lat": lat, "lon": lon, "fix": 2}
            if f[7]:
                out["speed_kmh"] = float(f[7]) * 1.852
            if f[8]:
                out["course"] = float(f[8]) % 360
            return out
        if kind == "GGA" and len(f) >= 10:
            q = int(f[6] or 0)
            out = {"fix": 3 if q else 0, "sats": int(f[7] or 0)}
            if q:
                lat, lon = _coord(f[2], f[3], 2), _coord(f[4], f[5], 3)
                if lat is None or lon is None:
                    return None
                out.update({"lat": lat, "lon": lon})
                if f[9]:
                    out["alt"] = float(f[9])
            return out
    except ValueError:
        return None
    return None


def distance_m(a: Dict[str, float], b: Dict[str, float]) -> float:
    r = 6371000.0
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp, dl = p2 - p1, math.radians(b["lon"] - a["lon"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


class GPS:
    def __init__(self, source: str = "off", device: str = "", speed: int = 9600, host: str = "127.0.0.1",
                 port: int = 2947, fixed: Optional[Dict[str, float]] = None):
        self.source, self.device, self.speed, self.host, self.port = source, device, speed, host, port
        self.fixed = fixed or {}
        self.fix: Dict[str, Any] = {}
        self.updated = 0.0
        self.error = ""
        self.sentences = 0
        self.bad = 0
        self.on_fix: Callable[[Dict[str, Any]], None] = lambda fix: None
        self._task: Optional[asyncio.Task] = None

    def position(self) -> Optional[Dict[str, Any]]:
        if self.source == "fixed":
            if self.fixed.get("lat") or self.fixed.get("lon"):
                return {**self.fixed, "fix": 3, "source": "fixed", "time": time.time()}
            return None
        if self.fix.get("fix", 0) >= 2 and "lat" in self.fix and time.time() - self.updated < STALE_AFTER:
            return {**self.fix, "source": self.source, "time": self.updated}
        return None

    def start(self) -> None:
        if self.source in ("gpsd", "nmea"):
            self._task = asyncio.ensure_future(self._run())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass

    def _merge(self, part: Dict[str, Any]) -> None:
        lat, lon = part.get("lat"), part.get("lon")
        if lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180):
            self.bad += 1
            return
        if part.get("fix") == 0:
            self.fix["fix"] = 0
            return
        self.fix.update(part)
        if lat is not None:
            self.updated = time.time()
            try:
                self.on_fix(self.position() or {})
            except Exception:
                log.exception("on_fix failed")

    async def _run(self) -> None:
        backoff = 2.0
        while True:
            try:
                if self.source == "gpsd":
                    await self._gpsd()
                else:
                    await self._nmea()
                backoff = 2.0
            except asyncio.CancelledError:
                raise
            except Exception as e:
                msg = str(e) or e.__class__.__name__
                if msg != self.error:
                    log.warning(f"GPS ({self.source}): {msg}")
                self.error = msg
            await asyncio.sleep(backoff)
            backoff = min(60.0, backoff * 2)

    async def _gpsd(self) -> None:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(self.host, self.port), 5)
        try:
            writer.write(b'?WATCH={"enable":true,"json":true}\n')
            await writer.drain()
            self.error = ""
            while True:
                line = await asyncio.wait_for(reader.readline(), STALE_AFTER)
                if not line:
                    raise ConnectionError("gpsd closed the connection")
                if len(line) > 8192:
                    continue
                try:
                    msg = json.loads(line)
                except ValueError:
                    self.bad += 1
                    continue
                self.sentences += 1
                if msg.get("class") != "TPV":
                    if msg.get("class") == "SKY":
                        used = [s for s in msg.get("satellites", []) if s.get("used")]
                        self.fix["sats"] = len(used)
                    continue
                mode = int(msg.get("mode", 0) or 0)
                if mode < 2 or "lat" not in msg:
                    self._merge({"fix": 0})
                    continue
                part = {"lat": float(msg["lat"]), "lon": float(msg["lon"]), "fix": mode}
                if "altMSL" in msg or "alt" in msg:
                    part["alt"] = float(msg.get("altMSL", msg.get("alt")))
                if "speed" in msg:
                    part["speed_kmh"] = float(msg["speed"]) * 3.6
                if "track" in msg:
                    part["course"] = float(msg["track"]) % 360
                self._merge(part)
        finally:
            writer.close()

    async def _nmea(self) -> None:
        port = SerialPort(self.device, self.speed)
        port.open()
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue(maxsize=200)

        def readable():
            try:
                data = port.read()
            except OSError as e:
                data = b""
                q.put_nowait(e)
            if data and not q.full():
                q.put_nowait(data)
        loop.add_reader(port.fd, readable)
        buf = b""
        try:
            self.error = ""
            while True:
                item = await asyncio.wait_for(q.get(), STALE_AFTER)
                if isinstance(item, Exception):
                    raise item
                buf += item
                if len(buf) > 4096:
                    buf = buf[-1024:]
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    line = raw.decode("ascii", "replace").strip()
                    if not line.startswith("$"):
                        continue
                    part = parse_nmea(line)
                    if part is None:
                        self.bad += 1
                        continue
                    self.sentences += 1
                    self._merge(part)
        finally:
            loop.remove_reader(port.fd)
            port.close()

    def snapshot(self) -> Dict[str, Any]:
        return {"source": self.source, "position": self.position(), "error": self.error,
                "sentences": self.sentences, "bad": self.bad, "sats": self.fix.get("sats")}
