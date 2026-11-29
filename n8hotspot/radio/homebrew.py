# SPDX-License-Identifier: GPL-3.0-or-later
"""
Client for DMR masters that speak the HomeBrew repeater protocol (BrandMeister, HBlink, FreeDMR,
DMR+ IPSC2 and the N8schicht server).

Login:  RPTL<id>  -> RPTACK<salt>   RPTK<id><sha256(salt+password)> -> RPTACK
        RPTC<id><config>  -> RPTACK      [RPTO<id><options> -> RPTACK]
Alive:  RPTPING<id> every 5 s, the master answers MSTPONG<id>
Voice:  DMRD packets in both directions (55 bytes: header, 33 bytes burst, BER, RSSI)
Close:  RPTCL<id>; the master may send MSTNAK (rejected) or MSTCL (closing)

Security: only packets from the master's address and port are accepted, every length is checked,
the password never leaves the process except as a salted hash.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import random
import socket
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple

log = logging.getLogger("n8radio.net")

PING_INTERVAL = 5.0
DEAD_AFTER = 30.0           # no pong for this long -> reconnect
LOGIN_STEP_TIMEOUT = 5.0
RETRY_MIN, RETRY_MAX = 5.0, 60.0

FT_VOICE = 0
FT_VOICE_SYNC = 1
FT_DATA_SYNC = 2


@dataclass
class NetConfig:
    host: str
    port: int
    password: str
    repeater_id: int
    callsign: str
    rx_freq: int
    tx_freq: int
    power: int = 1
    color_code: int = 1
    latitude: float = 0.0
    longitude: float = 0.0
    height: int = 0
    location: str = ""
    description: str = ""
    url: str = ""
    duplex: bool = False
    slot1: bool = False
    slot2: bool = True
    options: str = ""
    software: str = "N8-Hotspot"
    package: str = "N8-Hotspot"


@dataclass
class DMRD:
    seq: int
    src: int
    dst: int
    rptr: int
    slot: int
    private: bool
    frame_type: int
    dtype: int                  # data type (data sync) or voice sequence 0..5 (A..F)
    stream: int
    data: bytes
    ber: Optional[int] = None
    rssi: Optional[int] = None

    @classmethod
    def parse(cls, pkt: bytes) -> Optional["DMRD"]:
        if len(pkt) < 53 or pkt[:4] != b"DMRD":
            return None
        bits = pkt[15]
        return cls(seq=pkt[4], src=int.from_bytes(pkt[5:8], "big"), dst=int.from_bytes(pkt[8:11], "big"),
                   rptr=int.from_bytes(pkt[11:15], "big"), slot=2 if bits & 0x80 else 1, private=bool(bits & 0x40),
                   frame_type=(bits >> 4) & 0x03, dtype=bits & 0x0F, stream=int.from_bytes(pkt[16:20], "big"),
                   data=bytes(pkt[20:53]), ber=pkt[53] if len(pkt) > 53 else None,
                   rssi=pkt[54] if len(pkt) > 54 else None)

    def build(self) -> bytes:
        bits = (0x80 if self.slot == 2 else 0) | (0x40 if self.private else 0) | ((self.frame_type & 3) << 4) | (self.dtype & 0x0F)
        out = b"DMRD" + bytes([self.seq & 0xFF]) + (self.src & 0xFFFFFF).to_bytes(3, "big") + \
            (self.dst & 0xFFFFFF).to_bytes(3, "big") + (self.rptr & 0xFFFFFFFF).to_bytes(4, "big") + bytes([bits]) + \
            (self.stream & 0xFFFFFFFF).to_bytes(4, "big") + self.data
        out += bytes([min(255, max(0, self.ber or 0)), min(255, max(0, -(self.rssi or 0)))])
        return out


def _field(text: Any, n: int) -> bytes:
    return str(text).encode("ascii", "replace")[:n].ljust(n, b" ")


def build_config(cfg: NetConfig) -> bytes:
    if not cfg.duplex:
        slots = "4"
    elif cfg.slot1 and cfg.slot2:
        slots = "3"
    elif cfg.slot1:
        slots = "1"
    else:
        slots = "2"
    lat = max(-90.0, min(90.0, float(cfg.latitude)))
    lon = max(-180.0, min(180.0, float(cfg.longitude)))
    body = b"".join([
        _field(cfg.callsign.upper(), 8), _field(f"{int(cfg.rx_freq):09d}", 9), _field(f"{int(cfg.tx_freq):09d}", 9),
        _field(f"{max(0, min(99, int(cfg.power))):02d}", 2), _field(f"{max(0, min(15, int(cfg.color_code))):02d}", 2),
        _field(f"{lat:08.4f}", 8), _field(f"{lon:09.4f}", 9), _field(f"{max(0, min(999, int(cfg.height))):03d}", 3),
        _field(cfg.location or "Hotspot", 20), _field(cfg.description or "N8 Hotspot", 19), slots.encode(),
        _field(cfg.url, 124), _field(cfg.software, 40), _field(cfg.package, 40),
    ])
    assert len(body) == 294
    return b"RPTC" + cfg.repeater_id.to_bytes(4, "big") + body


class _Proto(asyncio.DatagramProtocol):
    def __init__(self, owner: "HomeBrewClient"):
        self.owner = owner

    def datagram_received(self, data: bytes, addr) -> None:
        self.owner._datagram(data, addr)

    def error_received(self, exc) -> None:
        self.owner._error(exc)


class HomeBrewClient:
    STATES = ("disabled", "connecting", "login", "auth", "config", "options", "connected", "failed")

    def __init__(self, cfg: NetConfig):
        self.cfg = cfg
        self.state = "disabled"
        self.reason = ""
        self.since = time.time()
        self.addr: Optional[Tuple[str, int]] = None
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.last_pong = 0.0
        self.salt: Optional[bytes] = None
        self.stats = {"rx": 0, "tx": 0, "bad": 0, "foreign": 0, "logins": 0}
        self._ack: Optional[asyncio.Future] = None
        self._task: Optional[asyncio.Task] = None
        self._stop = False
        self.on_dmrd: Callable[[DMRD], None] = lambda p: None
        self.on_state: Callable[["HomeBrewClient"], None] = lambda c: None

    @property
    def rid(self) -> bytes:
        return self.cfg.repeater_id.to_bytes(4, "big")

    def _set(self, state: str, reason: str = "") -> None:
        if state != self.state or reason != self.reason:
            if state != self.state:
                self.since = time.time()
            self.state, self.reason = state, reason
            try:
                self.on_state(self)
            except Exception:
                log.exception("on_state failed")

    def start(self) -> None:
        self._stop = False
        self._task = asyncio.ensure_future(self._run())

    async def stop(self) -> None:
        self._stop = True
        if self.transport and self.state == "connected":
            try:
                self.transport.sendto(b"RPTCL" + self.rid, self.addr)
            except Exception:
                pass
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._close()
        self._set("disabled")

    def _close(self) -> None:
        if self.transport:
            self.transport.close()
        self.transport = None

    async def _run(self) -> None:
        delay = RETRY_MIN
        while not self._stop:
            try:
                await self._session()
                delay = RETRY_MIN
            except asyncio.CancelledError:
                raise
            except Exception as e:
                reason = str(e) or e.__class__.__name__
                log.warning(f"DMR network {self.cfg.host}:{self.cfg.port}: {reason}")
                self._set("failed", reason)
            self._close()
            if self._stop:
                break
            await asyncio.sleep(delay + random.uniform(0, 2))
            delay = min(RETRY_MAX, delay * 1.5)

    async def _session(self) -> None:
        loop = asyncio.get_running_loop()
        self._set("connecting")
        infos = await loop.getaddrinfo(self.cfg.host, self.cfg.port, type=socket.SOCK_DGRAM)
        if not infos:
            raise ConnectionError("server address not found")
        family, _t, _p, _c, sockaddr = infos[0]
        self.addr = (sockaddr[0], sockaddr[1])
        self.transport, _ = await loop.create_datagram_endpoint(lambda: _Proto(self), family=family,
                                                                remote_addr=None, local_addr=None)
        self.stats["logins"] += 1
        self._set("login")
        self.salt = None
        await self._step(b"RPTL" + self.rid, "login")
        if not self.salt:
            raise ConnectionError("login: no salt from the server")
        self._set("auth")
        digest = hashlib.sha256(self.salt + self.cfg.password.encode("utf-8")).digest()
        await self._step(b"RPTK" + self.rid + digest, "password", wrong="password rejected")
        self._set("config")
        await self._step(build_config(self.cfg), "configuration")
        if self.cfg.options.strip():
            self._set("options")
            await self._step(b"RPTO" + self.rid + self.cfg.options.strip().encode("ascii", "ignore")[:300], "options")
        self.last_pong = time.time()
        self._set("connected")
        log.info(f"logged in to {self.cfg.host}:{self.cfg.port} as {self.cfg.repeater_id}")
        while not self._stop:
            self.transport.sendto(b"RPTPING" + self.rid, self.addr)
            await asyncio.sleep(PING_INTERVAL)
            if self.state != "connected":
                raise ConnectionError(self.reason or "connection closed")
            if time.time() - self.last_pong > DEAD_AFTER:
                raise ConnectionError("server stopped answering")

    async def _step(self, pkt: bytes, what: str, wrong: str = "") -> None:
        loop = asyncio.get_running_loop()
        for _attempt in range(3):
            self._ack = loop.create_future()
            self.transport.sendto(pkt, self.addr)
            try:
                ok = await asyncio.wait_for(self._ack, LOGIN_STEP_TIMEOUT)
            except asyncio.TimeoutError:
                continue
            if not ok:
                raise ConnectionError(wrong or f"{what} rejected (MSTNAK)")
            return
        raise ConnectionError(f"{what}: no answer from the server")

    def _datagram(self, data: bytes, addr) -> None:
        if not self.addr or (addr[0], addr[1]) != self.addr:
            self.stats["foreign"] += 1
            return
        if data.startswith(b"DMRD"):
            p = DMRD.parse(data)
            if p is None:
                self.stats["bad"] += 1
                return
            if self.state == "connected":
                self.stats["rx"] += 1
                try:
                    self.on_dmrd(p)
                except Exception:
                    log.exception("on_dmrd failed")
            return
        if data.startswith(b"MSTPONG"):
            self.last_pong = time.time()
        elif data.startswith(b"RPTACK"):
            if self.state == "login" and len(data) >= 10:
                self.salt = bytes(data[6:10])
            if self._ack and not self._ack.done():
                self._ack.set_result(True)
        elif data.startswith(b"MSTNAK"):
            if self._ack and not self._ack.done():
                self._ack.set_result(False)
            elif self.state == "connected":
                self._set("failed", "the server ended the session (MSTNAK)")
        elif data.startswith(b"MSTCL"):
            self._set("failed", "the server is closing")
        elif data.startswith(b"RPTSBKN"):
            pass                                    # beacon request: hotspots have no beacon
        else:
            self.stats["bad"] += 1

    def _error(self, exc) -> None:
        log.debug(f"UDP error: {exc}")

    def send(self, p: DMRD) -> bool:
        if self.state != "connected" or not self.transport:
            return False
        p.rptr = self.cfg.repeater_id
        self.transport.sendto(p.build(), self.addr)
        self.stats["tx"] += 1
        return True

    def snapshot(self) -> Dict[str, Any]:
        return {"state": self.state, "reason": self.reason, "since": self.since, "host": self.cfg.host,
                "port": self.cfg.port, "id": self.cfg.repeater_id, "stats": dict(self.stats),
                "last_pong": self.last_pong or None}
