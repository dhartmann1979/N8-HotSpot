# SPDX-License-Identifier: GPL-3.0-or-later
"""
n8radio: the radio service of N8-Hotspot 2.0. Replaces MMDVMHost, DMRGateway and mosquitto.

    modem ──serial── n8radio ──HomeBrew/UDP── DMR server
                        │  └──TCP── APRS-IS (D-APRS)        gpsd / NMEA ──┘
                        └──Unix socket (data/radio.sock)── web interface

Configuration: ``data/n8radio.json``, written by the web interface from its settings
(``python -m n8hotspot write-config``). The command ``reload`` applies a new file without a
restart of the process; the modem stays open when its settings did not change.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

from . import protocol as P
from .aprs import APRSClient
from .calibrate import Calibration
from .core import CallPolicy, RadioCore
from .gps import GPS
from .homebrew import HomeBrewClient, NetConfig
from .ipc import IPCServer
from .modem import Modem
from .. import __version__ as VERSION

log = logging.getLogger("n8radio")

CWID_INTERVAL = 600.0
STATE_INTERVAL = 5.0


def _modem_config(c: Dict[str, Any]) -> P.ModemConfig:
    m = c.get("modem", {})
    d = c.get("dmr", {})
    return P.ModemConfig(
        duplex=bool(m.get("duplex", False)), rx_invert=bool(m.get("rx_invert", False)),
        tx_invert=bool(m.get("tx_invert", True)), ptt_invert=bool(m.get("ptt_invert", False)),
        tx_delay_ms=int(m.get("tx_delay", 100)), rx_level=float(m.get("rx_level", 50)),
        tx_level=float(m.get("tx_level", 50)), cwid_level=float(m.get("tx_level", 50)),
        rf_level=float(m.get("rf_level", 100)), color_code=int(d.get("color_code", 1)),
        dmr_delay=int(m.get("dmr_delay", 0)), rx_freq=int(m.get("rx_freq", 438800000)),
        tx_freq=int(m.get("tx_freq", m.get("rx_freq", 438800000))), rx_offset=int(m.get("rx_offset", 0)),
        tx_offset=int(m.get("tx_offset", 0)), band=str((c.get("band") or {}).get("mode", "afu")))


def _policy(c: Dict[str, Any]) -> CallPolicy:
    m, d, s, n = c.get("modem", {}), c.get("dmr", {}), c.get("station", {}), c.get("network", {})
    own = tuple(int(x) for x in (s.get("dmr_id"), s.get("hotspot_id")) if x)
    return CallPolicy(
        color_code=int(d.get("color_code", 1)), duplex=bool(m.get("duplex", False)),
        slot1=bool(d.get("slot1", False)), slot2=bool(d.get("slot2", True)), self_only=bool(d.get("self_only", False)),
        own_ids=own, call_hang=float(d.get("call_hang", 3)), tx_hang=float(d.get("tx_hang", 4)),
        timeout=float(d.get("timeout", 180)), jitter=max(0.0, min(2.0, float(n.get("jitter", 360)) / 1000.0)),
        talker_alias=bool(d.get("talker_alias", False)), callsign=str(s.get("callsign", "")),
        blocked_ids=tuple(int(x) for x in d.get("blocked_ids", []) if str(x).isdigit()))


def _net_config(c: Dict[str, Any]) -> Optional[NetConfig]:
    n, s, m, d = c.get("network", {}), c.get("station", {}), c.get("modem", {}), c.get("dmr", {})
    if not n.get("enabled") or not n.get("host"):
        return None
    duplex = bool(m.get("duplex", False))
    rx = int(m.get("rx_freq", 0))
    return NetConfig(
        host=str(n["host"]), port=int(n.get("port", 62031)), password=str(n.get("password", "")),
        repeater_id=int(s.get("hotspot_id") or s.get("dmr_id")), callsign=str(s.get("callsign", "")),
        rx_freq=rx, tx_freq=int(m.get("tx_freq", rx)) if duplex else rx, power=int(s.get("power", 1)),
        color_code=int(d.get("color_code", 1)), latitude=float(s.get("latitude", 0)),
        longitude=float(s.get("longitude", 0)), height=int(s.get("height", 0)), location=str(s.get("location", "")),
        description=str(s.get("description", "")), url=str(s.get("url", "")), duplex=duplex,
        slot1=bool(d.get("slot1", False)) and duplex, slot2=bool(d.get("slot2", True)),
        options=str(n.get("options", "")), software=f"N8-Hotspot {VERSION}", package="N8-DMR-Modem")


class IdLookup:
    """DMR ID -> callsign from DMRIds.dat (written by the web interface); reloaded when it changes."""

    def __init__(self, path: Path):
        self.path = path
        self.mtime = 0.0
        self.ids: Dict[int, str] = {}

    def __call__(self, rid: int) -> str:
        try:
            st = self.path.stat()
        except OSError:
            return ""
        if st.st_mtime != self.mtime:
            self.mtime = st.st_mtime
            ids: Dict[int, str] = {}
            with open(self.path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.split("\t")
                    if len(parts) >= 2 and parts[0].isdigit():
                        ids[int(parts[0])] = parts[1].strip()
            self.ids = ids
        return self.ids.get(int(rid), "")


class LogBridge(logging.Handler):
    """Log lines to the web interface in the MMDVMHost format ``M: 2026-11-29 12:00:00.000 text``."""

    LETTER = {logging.DEBUG: "D", logging.INFO: "M", logging.WARNING: "W", logging.ERROR: "E", logging.CRITICAL: "F"}

    def __init__(self, service: "RadioService"):
        super().__init__(logging.INFO)
        self.service = service

    def emit(self, record: logging.LogRecord) -> None:
        try:
            t = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(record.created)) + f".{int(record.msecs):03d}"
            line = f"{self.LETTER.get(record.levelno, 'M')}: {t} {record.getMessage()}"
            topic = "dmr-gateway/log" if record.name.startswith(("n8radio.net", "n8radio.aprs")) else "mmdvm/log"
            self.service.ipc.publish(topic, line)          # type: ignore[arg-type]
        except Exception:
            pass


class RadioService:
    def __init__(self, config_path: Path, socket_path: Path):
        self.config_path, self.socket_path = config_path, socket_path
        self.cfg: Dict[str, Any] = {}
        self.ipc = IPCServer(str(socket_path))
        self.modem: Optional[Modem] = None
        self.net: Optional[HomeBrewClient] = None
        self.core: Optional[RadioCore] = None
        self.cal: Optional[Calibration] = None
        self.gps: Optional[GPS] = None
        self.aprs: Optional[APRSClient] = None
        self.lookup = IdLookup(config_path.parent / "DMRIds.dat")
        self.started = time.time()
        self.last_cwid = 0.0
        self._stop = asyncio.Event()
        self._tasks = []

    # ------------------------------------------------------------ config
    def load(self) -> Dict[str, Any]:
        with open(self.config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        if not isinstance(cfg, dict) or "modem" not in cfg:
            raise ValueError(f"{self.config_path}: not a radio configuration")
        return cfg

    def publish(self, topic: str, payload: Any) -> None:
        key = None
        if topic == "mmdvm/json" and isinstance(payload, dict):
            if "MMDVM" in payload:
                key = "mode"
            elif "Modem" in payload:
                key = "modem"
        elif topic == "dmr-gateway/json":
            key = "gateway"
        elif topic in ("n8radio/state", "n8radio/cal"):
            key = topic
        self.ipc.publish(topic, payload, key)

    # ------------------------------------------------------------ parts
    async def _start_parts(self) -> None:
        c = self.cfg
        m = c["modem"]
        self.core = RadioCore(_policy(c))
        self.core.publish = self.publish
        self.modem = Modem(str(m.get("port", "/dev/ttyAMA0")), int(m.get("speed", 115200)), _modem_config(c))
        self.modem.rssi_map = lambda raw: -raw if 0 < raw < 200 else None
        self.modem.on_dmr = self.core.rf_frame
        self.modem.on_lost = self.core.rf_lost
        self.modem.on_state = self._modem_state
        self.modem.on_debug = lambda text: log.info(f"modem: {text}")
        self.core.modem = self.modem
        self.cal = Calibration(self.modem, self.core, self.publish)
        netcfg = _net_config(c)
        if netcfg:
            self.net = HomeBrewClient(netcfg)
            self.net.on_dmrd = self.core.net_frame
            self.net.on_state = self._net_state
            self.core.net = self.net
            self.net.start()
        else:
            self.net = None
            self.publish("dmr-gateway/json", {"link": {"action": "failed", "network": "", "reason": "disabled"}})
        g = c.get("gps", {})
        st = c.get("station", {})
        self.gps = GPS(source=str(g.get("source", "off")), device=str(g.get("device", "")),
                       speed=int(g.get("speed", 9600)), host=str(g.get("host", "127.0.0.1")),
                       port=int(g.get("port", 2947)),
                       fixed={"lat": float(st.get("latitude", 0)), "lon": float(st.get("longitude", 0)),
                              "alt": float(st.get("height", 0))})
        self.gps.start()
        a = c.get("aprs", {})
        self.aprs = None
        if a.get("enabled"):
            code = a.get("passcode")
            self.aprs = APRSClient(callsign=str(st.get("callsign", "")), ssid=str(a.get("ssid", "")),
                                   server=str(a.get("server", "euro.aprs2.net")), port=int(a.get("port", 14580)),
                                   code=int(code) if str(code or "").strip().lstrip("-").isdigit() else None,
                                   symbol=str(a.get("symbol", "/r")), comment=str(a.get("comment", "")),
                                   radio_ssid=str(a.get("radio_ssid", "7")),
                                   radio_positions=bool(a.get("radio_positions", True)),
                                   beacon=bool(a.get("beacon", True)))
            self.aprs.lookup = self.lookup
            self.aprs.position = self.gps.position
            self.core.on_position = self.aprs.radio_position
            self.aprs.start()
        self.core.start()
        self.modem.start()

    async def _stop_parts(self) -> None:
        if self.cal and self.cal.active:
            try:
                await self.cal.stop(save=False)
            except Exception:
                pass
        for part in (self.core, self.aprs, self.gps, self.net, self.modem):
            if part is not None:
                try:
                    await part.stop()
                except Exception:
                    log.exception("stop failed")

    def _modem_state(self, m: Modem) -> None:
        snap = m.snapshot()
        self.publish("mmdvm/json", {"Modem": {**snap, "open": m.is_open}})
        if m.is_open:
            log.info(f"MMDVM protocol version: {m.version.get('protocol')}, description: {m.version.get('description')}")

    def _net_state(self, n: HomeBrewClient) -> None:
        name = str(self.cfg.get("network", {}).get("name") or n.cfg.host)
        if n.state == "connected":
            self.publish("dmr-gateway/json", {"status": {"message": f"Logged into the master successfully: {name}"}})
        elif n.state in ("connecting", "login"):
            self.publish("dmr-gateway/json", {"status": {"message": f"Opening DMR Network: {name}"}})
        elif n.state == "failed":
            reason = "login" if "password" in n.reason or "rejected" in n.reason else (
                "timeout" if "answer" in n.reason else "network")
            self.publish("dmr-gateway/json", {"link": {"action": "failed", "network": name, "reason": reason,
                                                        "message": n.reason}})
        self._publish_state()

    def snapshot(self) -> Dict[str, Any]:
        return {
            "version": VERSION, "pid": os.getpid(), "started": self.started, "now": time.time(),
            "modem": self.modem.snapshot() if self.modem else None,
            "network": self.net.snapshot() if self.net else {"state": "disabled"},
            "core": self.core.snapshot() if self.core else None,
            "cal": self.cal.state() if self.cal else None,
            "gps": self.gps.snapshot() if self.gps else None,
            "aprs": self.aprs.snapshot() if self.aprs else {"state": "off"},
        }

    def _publish_state(self) -> None:
        self.publish("n8radio/state", self.snapshot())

    async def _housekeeping(self) -> None:
        while True:
            await asyncio.sleep(STATE_INTERVAL)
            self._publish_state()
            dmr_cfg = self.cfg.get("dmr", {})
            if dmr_cfg.get("cw_id") and self.modem and self.modem.is_open and self.core and not self.core.paused:
                now = time.time()
                idle = not any(self.core.calls.values()) and not self.core.tx_on
                if idle and now - self.last_cwid >= CWID_INTERVAL:
                    self.last_cwid = now
                    try:
                        await self.modem.send_cwid(str(self.cfg.get("station", {}).get("callsign", "")))
                    except Exception as e:
                        log.warning(f"CW ID failed: {e}")

    # ------------------------------------------------------------ commands from the web interface
    def _register(self) -> None:
        h = self.ipc.handle

        async def status(a):
            return self.snapshot()

        async def reload(a):
            new = self.load()
            self.cfg = new
            await self._stop_parts()
            await self._start_parts()
            return {"reloaded": True}

        async def cal_start(a):
            return await self.cal.start(str(a.get("mode", "rx")))

        async def cal_set(a):
            rx = a.get("rx_offset")
            tx = a.get("tx_offset")
            return await self.cal.set_offsets(None if rx is None else int(rx), None if tx is None else int(tx))

        async def cal_sweep(a):
            return await self.cal.start_sweep(a.get("range"), a.get("step"))

        async def cal_stop(a):
            return await self.cal.stop(save=bool(a.get("save", False)))

        async def modem_release(a):
            if self.cal and self.cal.active:
                await self.cal.stop(save=False)
            if self.core and any(self.core.calls.values()) and not a.get("force"):
                raise RuntimeError("a call is running, please wait until it ends")
            self.modem.release()
            self.publish("mmdvm/json", {"Modem": {**self.modem.snapshot(), "open": False, "error": "released for a firmware update"}})
            log.info("modem port released (firmware update)")
            return {"released": True, "port": self.modem.port_path}

        async def modem_resume(a):
            self.modem.resume()
            log.info("modem port taken back")
            return {"resumed": True}

        async def modem_info(a):
            return {"version": self.modem.version, "n8": self.modem.n8, "status": self.modem.status,
                    "open": self.modem.is_open}

        async def cwid(a):
            await self.modem.send_cwid(str(self.cfg.get("station", {}).get("callsign", "")))
            self.last_cwid = time.time()
            return {"sent": True}

        async def aprs_beacon(a):
            if not self.aprs:
                raise RuntimeError("D-APRS is switched off")
            if not self.aprs.beacon_now(force=True):
                raise RuntimeError("no position (GPS without fix?)")
            return self.aprs.snapshot()

        for name, fn in (("status", status), ("reload", reload), ("cal.start", cal_start), ("cal.set", cal_set),
                         ("cal.sweep", cal_sweep), ("cal.stop", cal_stop), ("modem.release", modem_release),
                         ("modem.resume", modem_resume), ("modem.info", modem_info), ("cwid", cwid),
                         ("aprs.beacon", aprs_beacon)):
            h(name, fn)

    # ------------------------------------------------------------ main
    async def run(self, handle_signals: bool = True) -> None:
        """Until SIGTERM/SIGINT (or ``_stop``). Inside another program (demo mode) that program keeps its signals."""
        self.cfg = self.load()
        await self.ipc.start()
        logging.getLogger("n8radio").addHandler(LogBridge(self))
        self._register()
        await self._start_parts()
        log.info(f"n8radio {VERSION} started")
        loop = asyncio.get_running_loop()
        for sig in ((signal.SIGTERM, signal.SIGINT) if handle_signals else ()):
            try:
                loop.add_signal_handler(sig, self._stop.set)
            except (NotImplementedError, RuntimeError):
                pass
        hk = asyncio.ensure_future(self._housekeeping())
        try:
            await self._stop.wait()
        finally:
            hk.cancel()
            log.info("n8radio stopping")
            await self._stop_parts()
            await self.ipc.stop()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="n8radio", description="N8-Hotspot radio service")
    data = Path(os.environ.get("N8HS_DATA", "data"))
    ap.add_argument("--config", type=Path, default=data / "n8radio.json")
    ap.add_argument("--socket", type=Path, default=data / "radio.sock")
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s", stream=sys.stdout)
    if not args.config.exists():
        log.error(f"{args.config} is missing: run 'python -m n8hotspot write-config' first")
        return 2
    svc = RadioService(args.config, args.socket)
    try:
        asyncio.run(svc.run())
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
