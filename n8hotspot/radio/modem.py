# SPDX-License-Identifier: GPL-3.0-or-later
"""
Modem driver: opens the serial port (termios, no extra packages), talks the MMDVM protocol and keeps
the link alive.

Stability rules
* every command that expects an answer has a timeout; a modem that stops answering status polls for
  ``DEAD_AFTER`` seconds is closed and opened again with growing back-off (2 s .. 30 s)
* frames to the modem are only written while the modem reports buffer space, so its queue cannot
  overflow; a frame that cannot be written in time is dropped, never queued without bound
* all callbacks run in the asyncio loop; exceptions in a callback are logged and do not kill the link
"""
from __future__ import annotations

import asyncio
import errno
import logging
import os
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

from . import protocol as P
from .. import bandplan

log = logging.getLogger("n8radio.modem")

POLL_INTERVAL = 0.25        # status poll, like every MMDVM host
POLL_INTERVAL_TX = 0.06     # while frames are queued: one DMR slot period
DEAD_AFTER = 3.0
REPLY_TIMEOUT = 1.0
TX_QUEUE_MAX = 30           # frames per slot (1.8 s), older frames are dropped beyond that

try:
    import termios
except ImportError:         # pragma: no cover - Windows
    termios = None  # type: ignore

BAUD = {}
if termios is not None:
    for _b in (9600, 19200, 38400, 57600, 115200, 230400, 460800, 500000, 576000, 921600):
        _c = getattr(termios, f"B{_b}", None)
        if _c is not None:
            BAUD[_b] = _c


class SerialPort:
    """Minimal non-blocking serial port for asyncio (8N1 or 8E1, raw)."""

    def __init__(self, path: str, speed: int = 115200, parity: str = "N"):
        self.path, self.speed, self.parity = path, speed, parity
        self.fd: Optional[int] = None

    def open(self) -> None:
        if termios is None:
            raise OSError("termios not available on this system")
        fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            attrs = termios.tcgetattr(fd)
            iflag, oflag, cflag, lflag, ispeed, ospeed, cc = attrs
            iflag = 0
            oflag = 0
            lflag = 0
            # keep only the speed bits of the old state (some drivers refuse a parity change with speed bits B0)
            clear = termios.CSIZE | termios.PARENB | termios.PARODD | termios.CSTOPB | getattr(termios, "CRTSCTS", 0)
            cflag = (cflag & ~clear) | termios.CS8 | termios.CREAD | termios.CLOCAL
            if self.parity == "E":
                cflag |= termios.PARENB
            speed = BAUD.get(int(self.speed))
            if speed is None:
                raise OSError(f"unsupported speed {self.speed}")
            cc = list(cc)
            cc[termios.VMIN] = 0
            cc[termios.VTIME] = 0
            try:
                termios.tcsetattr(fd, termios.TCSANOW, [iflag, oflag, cflag, lflag, speed, speed, cc])
            except termios.error:
                if not os.ttyname(fd).startswith("/dev/pts/"):
                    raise
                # pseudo terminals (simulators, tests) know no parity: Linux drops it once and refuses it then
                termios.tcsetattr(fd, termios.TCSANOW, [iflag, oflag, cflag & ~termios.PARENB, lflag, speed, speed, cc])
            termios.tcflush(fd, termios.TCIOFLUSH)
        except Exception:
            os.close(fd)
            raise
        self.fd = fd

    def set_parity(self, parity: str) -> None:
        self.parity = parity
        if self.fd is None:
            return
        attrs = termios.tcgetattr(self.fd)
        if parity == "E":
            attrs[2] |= termios.PARENB
        else:
            attrs[2] &= ~termios.PARENB
        termios.tcsetattr(self.fd, termios.TCSADRAIN, attrs)

    def close(self) -> None:
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None

    def read(self) -> bytes:
        if self.fd is None:
            return b""
        try:
            return os.read(self.fd, 4096)
        except BlockingIOError:
            return b""

    def write(self, data: bytes) -> int:
        if self.fd is None:
            raise OSError(errno.EBADF, "port closed")
        try:
            return os.write(self.fd, data)
        except BlockingIOError:
            return 0

    def drain(self) -> None:
        if self.fd is not None and termios is not None:
            try:
                termios.tcdrain(self.fd)
            except termios.error:
                pass


class Modem:
    """One MMDVM modem. ``on_*`` callbacks are set by the service."""

    def __init__(self, port: str, speed: int, cfg: P.ModemConfig):
        self.port_path, self.speed, self.cfg = port, speed, cfg
        self.port: Optional[SerialPort] = None
        self.parser = P.FrameParser()
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.version: Dict[str, Any] = {}
        self.n8: Optional[Dict[str, Any]] = None
        self.status: Dict[str, Any] = {}
        self.state = P.STATE_IDLE
        self._idle_polls = 0
        self._quiet_until = 0.0        # no restart detection until then (CW-ID, mode changes in flight)
        self._reopen = False
        self.is_open = False
        self.error = ""
        self.last_rx = 0.0
        self.opened_at = 0.0
        self.reopen_count = 0
        self.tx_q: Dict[int, Deque[bytes]] = {1: deque(), 2: deque()}
        self.tx_dropped = 0
        self.space = {1: 0, 2: 0}
        self._out = bytearray()
        self._waiters: List[Tuple[Tuple[int, ...], int, asyncio.Future]] = []
        self._task: Optional[asyncio.Task] = None
        self._stop = False
        self._wake = asyncio.Event()
        self.on_dmr: Callable[[int, int, bytes, Optional[int]], None] = lambda slot, ctrl, data, rssi: None
        self.on_lost: Callable[[int], None] = lambda slot: None
        self.on_state: Callable[["Modem"], None] = lambda m: None
        self.on_debug: Callable[[str], None] = lambda text: None
        self.rssi_map: Optional[Callable[[int], int]] = None

    # ------------------------------------------------------------ lifecycle
    def start(self) -> None:
        self.loop = asyncio.get_running_loop()
        self._task = asyncio.ensure_future(self._run())

    async def stop(self) -> None:
        self._stop = True
        self._wake.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        if self.is_open:
            try:
                self._send(P.set_mode(P.STATE_IDLE))
                self._flush()
            except OSError:
                pass
        self._close()

    def release(self) -> None:
        """Give the port free (firmware update); ``resume`` opens it again."""
        self._stop = True
        self._wake.set()
        if self._task:
            self._task.cancel()
        self._close()

    def resume(self) -> None:
        self._stop = False
        self._task = asyncio.ensure_future(self._run())

    def _close(self) -> None:
        if self.port and self.port.fd is not None and self.loop:
            try:
                self.loop.remove_reader(self.port.fd)
                self.loop.remove_writer(self.port.fd)
            except Exception:
                pass
        if self.port:
            self.port.close()
        self.port = None
        was = self.is_open
        self.is_open = False
        for _e, _c, fut in self._waiters:
            if not fut.done():
                fut.set_exception(ConnectionError("modem closed"))
        self._waiters.clear()
        self._out.clear()
        for q in self.tx_q.values():
            q.clear()
        if was:
            self._notify()

    def _notify(self) -> None:
        try:
            self.on_state(self)
        except Exception:
            log.exception("on_state failed")

    async def _run(self) -> None:
        backoff = 2.0
        while not self._stop:
            try:
                await self._open()
                backoff = 2.0
                await self._serve()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                msg = str(e) or e.__class__.__name__
                if msg != self.error:
                    log.warning(f"modem {self.port_path}: {msg}")
                self.error = msg
                self._close()
                self._notify()
            if self._stop:
                break
            self.reopen_count += 1
            await asyncio.sleep(backoff)
            backoff = min(30.0, backoff * 1.6)

    async def _open(self) -> None:
        self.port = SerialPort(self.port_path, self.speed)
        self.port.open()
        self.parser = P.FrameParser()
        self.loop.add_reader(self.port.fd, self._readable)
        await asyncio.sleep(0.1)
        ver = None
        for _ in range(6):
            try:
                cmd, p = await self.request(P.frame(P.GET_VERSION), (P.GET_VERSION,), 1.5)
                ver = P.parse_version(p)
                break
            except asyncio.TimeoutError:
                continue
        if not ver:
            raise ConnectionError("the modem does not answer (no firmware version)")
        self.version = ver
        log.info(f"modem: protocol {ver['protocol']}, {ver['description']}")
        self.n8 = None
        if "N8-DMR-Modem" in ver["description"]:
            try:
                _c, p = await self.request(P.frame(P.N8_INFO), (P.N8_INFO,), 1.0)
                self.n8 = P.parse_n8_info(p)
            except (asyncio.TimeoutError, ModemError):
                pass
        await self.configure()
        self.is_open = True
        self.error = ""
        self.opened_at = time.time()
        self.last_rx = time.time()
        self._notify()

    async def configure(self, state: int = P.STATE_DMR) -> None:
        cfg = self.cfg
        if cfg.duplex:
            rx, tx = cfg.rx_freq + cfg.rx_offset, cfg.tx_freq + cfg.tx_offset
        else:
            rx, tx = cfg.rx_freq + cfg.rx_offset, cfg.rx_freq + cfg.tx_offset
        await self.command(P.set_freq(rx, tx, band_guard(cfg)), "frequency")
        await self.command(P.set_config(cfg, state), "configuration")
        self.state = state

    async def _serve(self) -> None:
        last_poll = 0.0
        last_n8 = time.time()
        while not self._stop:
            now = time.time()
            busy = any(self.tx_q.values())
            interval = POLL_INTERVAL_TX if busy else POLL_INTERVAL
            if now - last_poll >= interval:
                last_poll = now
                self._send(P.frame(P.GET_STATUS))
            if self.n8 is not None and now - last_n8 > 30:
                last_n8 = now
                self._send(P.frame(P.N8_INFO))
            if self._reopen:
                self._reopen = False
                raise ConnectionError(self.error or "the modem restarted")
            if now - self.last_rx > DEAD_AFTER:
                raise ConnectionError("the modem stopped answering")
            self._pump_tx()
            self._wake.clear()
            try:
                await asyncio.wait_for(self._wake.wait(), interval / 2)
            except asyncio.TimeoutError:
                pass

    # ------------------------------------------------------------ I/O
    def _readable(self) -> None:
        try:
            data = self.port.read() if self.port else b""
        except OSError as e:
            self.error = f"read error: {e}"
            self.last_rx = 0           # makes _serve reopen the port
            self._wake.set()
            return
        if not data:
            return
        for cmd, p in self.parser.feed(data):
            self.last_rx = time.time()
            try:
                self._dispatch(cmd, p)
            except Exception:
                log.exception(f"modem frame {cmd:#x} failed")

    def _send(self, data: bytes) -> None:
        if not self.port or self.port.fd is None:
            raise ConnectionError("modem closed")
        self._out += data
        self._flush()

    def _flush(self) -> None:
        if not self._out or not self.port or self.port.fd is None:
            return
        n = self.port.write(bytes(self._out))
        del self._out[:n]
        if self._out:
            try:
                self.loop.add_writer(self.port.fd, self._writable)
            except Exception:
                pass

    def _writable(self) -> None:
        try:
            self._flush()
        except OSError as e:
            self.error = f"write error: {e}"
            self.last_rx = 0
        if not self._out and self.port and self.port.fd is not None:
            self.loop.remove_writer(self.port.fd)

    def _restarted(self, why: str) -> None:
        log.warning(f"{why} – opening it again to send the configuration")
        self.error = why
        self._idle_polls = 0
        self.state = P.STATE_IDLE
        self._reopen = True            # makes _serve reopen and configure the modem
        self._wake.set()

    def _dispatch(self, cmd: int, p: bytes) -> None:
        for i, (expect, for_cmd, fut) in enumerate(self._waiters):
            if fut.done():
                continue
            if cmd in expect or (cmd in (P.ACK, P.NAK) and p and p[0] == for_cmd):
                self._waiters.pop(i)
                fut.set_result((cmd, p))
                break
        if cmd == P.GET_STATUS:
            st = P.parse_status(p)
            if st:
                # the modem restarted (reset pin, watchdog, power): it is idle again and has forgotten frequency and
                # configuration – open it again so everything is sent anew (else the hotspot stays deaf)
                if self.state == P.STATE_DMR and st.get("state") == P.STATE_IDLE and time.time() > self._quiet_until:
                    self._idle_polls += 1
                    if self._idle_polls >= 2:
                        self._restarted("the modem restarted (idle instead of DMR)")
                else:
                    self._idle_polls = 0
                changed = (st.get("state"), st.get("tx")) != (self.status.get("state"), self.status.get("tx"))
                self.status = st
                self.space = {1: st["space1"], 2: st["space2"]}
                if changed:
                    self._notify()
                self._pump_tx()
        elif cmd in (P.DMR_DATA1, P.DMR_DATA2):
            slot = 1 if cmd == P.DMR_DATA1 else 2
            if len(p) >= 34:
                rssi = None
                if len(p) >= 36:
                    raw = (p[34] << 8) | p[35]
                    rssi = self.rssi_map(raw) if self.rssi_map else None
                self.on_dmr(slot, p[0], bytes(p[1:34]), rssi)
        elif cmd in (P.DMR_LOST1, P.DMR_LOST2):
            self.on_lost(1 if cmd == P.DMR_LOST1 else 2)
        elif cmd == P.N8_INFO:
            info = P.parse_n8_info(p)
            if info:
                if self.n8 and info["uptime"] + 5 < self.n8.get("uptime", 0) and self.state == P.STATE_DMR:
                    self.n8 = info
                    self._restarted(f"the modem restarted ({info['reset_cause']})")
                self.n8 = info
        elif cmd in P.DEBUG_COMMANDS:
            self.on_debug(P.parse_debug(cmd, p))
        elif cmd == P.NAK:
            if p:
                what = P.COMMAND_NAMES.get(p[0], hex(p[0]))
                why = P.NAK_REASONS.get(p[1], str(p[1])) if len(p) > 1 else "?"
                if p[0] not in (P.DMR_DATA1, P.DMR_DATA2):
                    log.warning(f"modem rejected {what}: {why}")

    async def request(self, data: bytes, expect: Tuple[int, ...], timeout: float = REPLY_TIMEOUT) -> Tuple[int, bytes]:
        fut = self.loop.create_future()
        self._waiters.append((expect, data[2], fut))
        try:
            self._send(data)
            cmd, p = await asyncio.wait_for(fut, timeout)
        finally:
            self._waiters = [w for w in self._waiters if w[2] is not fut]
        if cmd == P.NAK and P.NAK not in expect:
            reason = P.NAK_REASONS.get(p[1], str(p[1])) if len(p) > 1 else "?"
            raise ModemError(reason)
        return cmd, p

    async def command(self, data: bytes, what: str) -> None:
        """Send a command that is answered with ACK/NAK."""
        try:
            await self.request(data, (), REPLY_TIMEOUT)
        except asyncio.TimeoutError:
            raise ConnectionError(f"no answer to the {what}")
        except ModemError as e:
            raise ModemError(f"the modem rejected the {what}: {e}")

    # ------------------------------------------------------------ DMR TX
    def write_dmr(self, slot: int, data33: bytes) -> bool:
        if not self.is_open:
            return False
        q = self.tx_q[2 if not self.cfg.duplex else slot]
        if len(q) >= TX_QUEUE_MAX:
            q.popleft()
            self.tx_dropped += 1
        q.append(data33)
        self._pump_tx()
        self._wake.set()
        return True

    def _pump_tx(self) -> None:
        if not self.is_open:
            return
        for slot in (1, 2):
            q = self.tx_q[slot]
            while q and self.space[slot] > 1:
                try:
                    self._send(P.dmr_data(slot, q.popleft()))
                except OSError:
                    return
                self.space[slot] -= 1

    def clear_tx(self, slot: int) -> None:
        self.tx_q[slot].clear()

    def tx_pending(self, slot: int) -> int:
        return len(self.tx_q[slot])

    async def set_duplex_tx(self, on: bool) -> None:
        if self.cfg.duplex and self.is_open:
            try:
                self._send(P.dmr_start(on))
            except OSError:
                pass

    async def set_state(self, state: int) -> None:
        await self.command(P.set_mode(state), "mode")
        self.state = state

    async def send_cwid(self, callsign: str) -> None:
        if not self.is_open:
            return
        self._quiet_until = time.time() + 30
        await self.set_state(P.STATE_IDLE)
        self._send(P.cwid(callsign))
        # the modem keys the ID itself; wait until it has finished (tx flag drops) or 15 s passed
        t0 = time.time()
        await asyncio.sleep(0.5)
        while time.time() - t0 < 15 and self.status.get("tx"):
            await asyncio.sleep(0.2)
        try:
            await self.set_state(P.STATE_DMR)
        finally:
            self._quiet_until = time.time() + 2.0      # status polls already in flight still say "idle"

    async def retune(self, rx_offset: Optional[int] = None, tx_offset: Optional[int] = None) -> None:
        """Change the offsets on the fly (calibration)."""
        if rx_offset is not None:
            self.cfg.rx_offset = int(rx_offset)
        if tx_offset is not None:
            self.cfg.tx_offset = int(tx_offset)
        cfg = self.cfg
        tx_base = cfg.tx_freq if cfg.duplex else cfg.rx_freq
        await self.command(P.set_freq(cfg.rx_freq + cfg.rx_offset, tx_base + cfg.tx_offset, band_guard(cfg)), "frequency")

    def snapshot(self) -> Dict[str, Any]:
        return {
            "open": self.is_open, "port": self.port_path, "speed": self.speed, "error": self.error,
            "protocol": self.version.get("protocol"), "description": self.version.get("description", ""),
            "n8": self.n8, "state": P.STATE_NAMES.get(self.state, str(self.state)), "tx": bool(self.status.get("tx")),
            "since": self.opened_at or None, "reopen_count": self.reopen_count, "tx_dropped": self.tx_dropped,
            "parser_garbage": self.parser.garbage, "duplex": self.cfg.duplex,
            "rx_overflow": bool(self.status.get("rx_overflow")), "tx_overflow": bool(self.status.get("tx_overflow")),
        }


def band_guard(cfg: P.ModemConfig) -> float:
    """Last check before the frequency goes to the firmware (3.6.0): in PMR446 only DMR446 channels, simplex and at
    most 500 mW – the web interface checks the same, this protects against a hand-edited n8radio.json.
    Returns the RF power in % that may be sent."""
    if cfg.band == "afu":
        return cfg.rf_level
    if cfg.band != "pmr446":
        raise ModemError(f"unknown operating mode {cfg.band!r} – not transmitting")
    if cfg.duplex or cfg.rx_freq not in bandplan.PMR446_CHANNELS:
        raise ModemError("PMR446: only DMR446 channels 1–16 in simplex – check the operating mode (Admin → CPS)")
    lvl = float(cfg.rf_level)
    while lvl > 0 and bandplan.est_mw(lvl) > bandplan.MODES["pmr446"]["limit_mw"]:
        lvl -= 1
    return lvl


class ModemError(Exception):
    pass
