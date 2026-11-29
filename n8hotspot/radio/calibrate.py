# SPDX-License-Identifier: GPL-3.0-or-later
"""
Calibration inside the radio service, so the web page gets live numbers without stopping anything.

Modes
* ``rx``  the modem stays in DMR receive, the normal call routing pauses. A radio transmits on the
          hotspot frequency; every voice burst is FEC decoded and the bit error rate shown live.
          The RX offset can be changed while measuring, or found automatically (``sweep``).
* ``tx``  the modem sends the DMR 1031 Hz test pattern (DMR "BER test" signal) so a radio or a
          receiver can check the TX offset. Limited to ``TX_LIMIT`` seconds for the hardware.

``stop`` restores the normal configuration; offsets are only kept when the caller saves them.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

from . import dmr
from . import protocol as P

log = logging.getLogger("n8radio.cal")

TX_LIMIT = 120.0
WINDOW = 12                    # bursts in the live window (~0.7 s)
SWEEP_BURSTS = 12              # bursts measured per offset at the finest step of a sweep
SWEEP_BURSTS_COARSE = 4        # … and on the coarse grid: only "is it decodable, roughly how good"
SWEEP_SETTLE = 0.08            # after SET_FREQ: PLL settles, bursts in flight are dropped
NO_DECODE = 0.55               # no burst for this long after retuning (voice sync comes every 360 ms): offset not decodable
NO_DECODE_BER = 50.0           # BER value of a point without decoding (shown as "no sync")
SWEEP_WAIT = 8.0               # fine search: nothing decoded anywhere for this long -> radio released, stop
SIGNAL_WAIT = 3.0              # before the sweep: time to key the radio (hint shown meanwhile)
SWEEP_STEPS = (1, 5, 10, 50, 100, 500, 1000)       # Hz – the final resolution is chosen on the calibration page
SWEEP_RANGES = (500, 1000, 2000, 5000, 10000)      # ± Hz – at most the offset limit of ±10 kHz
SWEEP_DEFAULT = (5000, 50)


def sweep_plan(rng: int, step: int) -> List[int]:
    """Step sizes from coarse to fine: the coarse grid has at most ~21 points over ±rng, then every smaller
    allowed step down to the chosen one, each only around the best offset so far."""
    coarse = next((s for s in SWEEP_STEPS if rng / s <= 10), SWEEP_STEPS[-1])
    coarse = max(coarse, step)
    return [coarse] + [s for s in sorted(SWEEP_STEPS, reverse=True) if step <= s < coarse]


class Calibration:
    def __init__(self, modem, core, publish: Callable[[str, Dict[str, Any]], None]):
        self.modem, self.core, self.publish = modem, core, publish
        self.mode = ""
        self.started = 0.0
        self.orig: Tuple[int, int] = (0, 0)
        self.window: Deque[Tuple[int, Optional[int], float]] = deque(maxlen=WINDOW)
        self.total_bits = 0
        self.total_errs = 0
        self.bursts = 0
        self.last_burst = 0.0
        self.last_pub = 0.0
        self.sweep: Dict[str, Any] = {}
        self._sweep_task: Optional[asyncio.Task] = None
        self._tx_task: Optional[asyncio.Task] = None
        self._counter: Optional[asyncio.Future] = None
        self._need = 0
        self._acc: List[int] = []

    @property
    def active(self) -> bool:
        return bool(self.mode)

    def state(self) -> Dict[str, Any]:
        ber = None
        if self.window:
            bits = len(self.window) * dmr.BITS_PER_VOICE_BURST
            ber = round(100.0 * sum(e for e, _r, _t in self.window) / bits, 2)
        rssi = [r for _e, r, _t in self.window if r is not None]
        return {
            "active": self.active, "mode": self.mode, "since": self.started or None,
            "rx_offset": self.modem.cfg.rx_offset, "tx_offset": self.modem.cfg.tx_offset,
            "saved_rx_offset": self.orig[0], "saved_tx_offset": self.orig[1],
            "ber": ber, "ber_total": round(100.0 * self.total_errs / self.total_bits, 2) if self.total_bits else None,
            "bursts": self.bursts, "rssi": int(sum(rssi) / len(rssi)) if rssi else None,
            "signal": bool(self.last_burst and time.time() - self.last_burst < 1.0),
            "tx_left": max(0, int(TX_LIMIT - (time.time() - self.started))) if self.mode == "tx" else None,
            "sweep": self.sweep or None, "rx_freq": self.modem.cfg.rx_freq,
        }

    def _pub(self, force: bool = False) -> None:
        now = time.time()
        if force or now - self.last_pub > 0.25:
            self.last_pub = now
            self.publish("n8radio/cal", self.state())

    def _reset_stats(self) -> None:
        self.window.clear()
        self.total_bits = self.total_errs = self.bursts = 0

    # ------------------------------------------------------------ frames while calibrating
    def frame(self, slot: int, ctrl: int, data: bytes, rssi: Optional[int]) -> None:
        if self.mode != "rx":
            return
        if ctrl & P.CTRL_SYNC_DATA:
            return
        _regen, errs = dmr.voice_fec(data)
        self.window.append((errs, rssi, time.time()))
        self.total_bits += dmr.BITS_PER_VOICE_BURST
        self.total_errs += errs
        self.bursts += 1
        self.last_burst = time.time()
        if self._counter is not None and not self._counter.done():
            self._acc.append((errs, rssi))
            if len(self._acc) >= self._need:
                self._counter.set_result(list(self._acc))
        self._pub()

    # ------------------------------------------------------------ commands
    async def start(self, mode: str) -> Dict[str, Any]:
        if mode not in ("rx", "tx"):
            raise ValueError("mode must be rx or tx")
        if not self.modem.is_open:
            raise RuntimeError("the modem is not open")
        if any(self.core.calls.values()):
            raise RuntimeError("a call is running, please wait until it ends")
        if self.active:
            await self.stop(save=True)
        self.orig = (self.modem.cfg.rx_offset, self.modem.cfg.tx_offset)
        self.core.paused = True
        self.core.cal_sink = self.frame
        self._reset_stats()
        self.mode = mode
        self.started = time.time()
        if mode == "tx":
            state = P.STATE_DMRCAL if self.modem.cfg.duplex else P.STATE_DMRDMO1K
            await self.modem.configure(state)
            # the 1031 Hz test pattern only goes on the air after CAL_DATA 01 (as MMDVMCal does) – without it the
            # modem sat in the test mode and sent nothing
            await self.modem.command(P.frame(P.CAL_DATA, b"\x01"), "start of the test signal")
            self._tx_task = asyncio.ensure_future(self._tx_guard())
        log.info(f"calibration started ({mode})")
        self._pub(True)
        return self.state()

    async def _tx_guard(self) -> None:
        try:
            while self.mode == "tx" and time.time() - self.started < TX_LIMIT:
                await asyncio.sleep(1)
                self._pub(True)
            if self.mode == "tx":
                log.info("calibration: TX time limit reached")
                await self.stop(save=True, reason="TX time limit reached")
        except asyncio.CancelledError:
            pass

    async def set_offsets(self, rx: Optional[int] = None, tx: Optional[int] = None) -> Dict[str, Any]:
        for v in (rx, tx):
            if v is not None and not -10000 <= int(v) <= 10000:
                raise ValueError("offset out of range (±10 kHz)")
        await self.modem.retune(rx, tx)
        if self.mode == "tx":                    # keep the test signal on the air after the new frequency
            await self.modem.command(P.frame(P.CAL_DATA, b"\x01"), "test signal")
        self._reset_stats()
        self._pub(True)
        return self.state()

    async def stop(self, save: bool = False, reason: str = "") -> Dict[str, Any]:
        if self._sweep_task and not self._sweep_task.done():
            self._sweep_task.cancel()
        if self._tx_task and not self._tx_task.done() and asyncio.current_task() is not self._tx_task:
            self._tx_task.cancel()
        result = {"rx_offset": self.modem.cfg.rx_offset, "tx_offset": self.modem.cfg.tx_offset, "saved": save}
        was = self.mode
        self.mode = ""
        try:
            if was == "tx" and self.modem.is_open:
                try:
                    await self.modem.command(P.frame(P.CAL_DATA, b"\x00"), "end of the test signal")
                except Exception as e:                  # configure() below ends the test mode anyway
                    log.warning(f"calibration: stopping the test signal: {e}")
            if not save:
                self.modem.cfg.rx_offset, self.modem.cfg.tx_offset = self.orig
            if self.modem.is_open:
                await self.modem.configure(P.STATE_DMR)
        finally:
            self.core.paused = False
            self.core.cal_sink = None
        if was:
            log.info(f"calibration ended ({'kept' if save else 'restored'} offsets){': ' + reason if reason else ''}")
        st = self.state()
        st["result"] = result
        st["reason"] = reason
        self.publish("n8radio/cal", st)
        return st

    # ------------------------------------------------------------ automatic RX offset search
    async def start_sweep(self, rng: Optional[int] = None, step: Optional[int] = None) -> Dict[str, Any]:
        rng = int(rng if rng is not None else SWEEP_DEFAULT[0])
        step = int(step if step is not None else SWEEP_DEFAULT[1])
        if rng not in SWEEP_RANGES or step not in SWEEP_STEPS:
            raise RuntimeError("search range or step not supported")
        if self.mode != "rx":
            await self.start("rx")
        if self._sweep_task and not self._sweep_task.done():
            return self.state()
        self._sweep_task = asyncio.ensure_future(self._sweep(rng, step))
        return self.state()

    async def _wait_signal(self) -> bool:
        """Before the sweep: give the operator a moment to key the radio. When nothing is decoded at the current
        offset the sweep runs anyway, the hotspot may simply be too far off (more than about ±1.5 kHz)."""
        t0 = time.time()
        while time.time() - t0 < SIGNAL_WAIT:
            if self.last_burst and time.time() - self.last_burst < 1.0:
                self.sweep.pop("hint", None)
                return True
            self.sweep["hint"] = "Waiting for a signal: key the radio (DMR, hotspot frequency)"
            self._pub(True)
            await asyncio.sleep(0.25)
        self.sweep.pop("hint", None)
        return False

    async def _measure(self, offset: int, bursts: int = SWEEP_BURSTS, may_lose: bool = True) -> Optional[Dict[str, Any]]:
        """BER and RSSI at one offset. A point where nothing is decoded within NO_DECODE counts as "no sync"
        at once (that is what makes ±5 kHz fast); None only when the radio is gone altogether."""
        await self.modem.retune(rx_offset=offset)
        self._reset_stats()
        await asyncio.sleep(SWEEP_SETTLE)
        loop = asyncio.get_running_loop()
        self._acc, self._need = [], bursts
        self._counter = loop.create_future()
        t0 = time.time()
        got: List[Tuple[int, Optional[int]]] = []
        try:
            while True:
                try:
                    got = await asyncio.wait_for(asyncio.shield(self._counter), 0.2)
                    break
                except asyncio.TimeoutError:
                    if not self._acc and time.time() - t0 > NO_DECODE:
                        if may_lose and time.time() - self.sweep.get("seen", 0) > SWEEP_WAIT:
                            return None                       # nothing decoded anywhere for a while: radio released
                        return {"offset": offset, "ber": NO_DECODE_BER, "rssi": None, "sync": False}
                    if self._acc and time.time() - t0 > NO_DECODE + bursts * 0.12:
                        got = list(self._acc)                 # bursts got lost: use what came
                        break
        finally:
            self._counter = None
        self.sweep["seen"] = time.time()
        errs = [e for e, _r in got]
        rssi = [r for _e, r in got if r is not None]
        return {"offset": offset, "ber": round(100.0 * sum(errs) / (len(errs) * dmr.BITS_PER_VOICE_BURST), 2),
                "rssi": round(sum(rssi) / len(rssi)) if rssi else None, "sync": True}

    async def _sweep(self, rng: int = SWEEP_DEFAULT[0], step: int = SWEEP_DEFAULT[1]) -> None:
        plan = sweep_plan(rng, step)
        self.sweep = {"phase": "coarse", "points": [], "best": None, "done": False, "range": rng, "step": step,
                      "plan": plan, "level": plan[0], "measured": 0, "started": time.time()}
        try:
            pts: Dict[int, Dict[str, Any]] = {}
            await self._wait_signal()
            self.sweep["seen"] = time.time()

            async def measure_all(offsets: List[int], bursts: int, may_lose: bool = True) -> bool:
                for off in offsets:
                    if off in pts or not -rng <= off <= rng:
                        continue
                    pt = await self._measure(off, bursts, may_lose)
                    if pt is None:
                        return False
                    pts[off] = pt
                    self.sweep["points"] = [pts[o] for o in sorted(pts)]
                    self.sweep["measured"] = len(pts)
                    self._pub(True)
                return True

            def best_so_far() -> int:
                ok = [p for p in pts.values() if p["sync"]]
                return min(ok, key=lambda p: (p["ber"], -(p["rssi"] if p["rssi"] is not None else -999), abs(p["offset"])))["offset"]

            # the coarse grid always runs to the end: far off the right offset nothing decodes, that is expected
            await measure_all(list(range(-rng, rng + 1, plan[0])), SWEEP_BURSTS_COARSE if len(plan) > 1 else SWEEP_BURSTS,
                              may_lose=False)
            if not any(p["sync"] for p in pts.values()):
                self.sweep.update({"done": True, "error": "no offset decodable – key the radio, check frequency and color code"})
                await self.modem.retune(rx_offset=self.orig[0])
                self._pub(True)
                return
            prev = plan[0]
            for i, lvl in enumerate(plan[1:], 1):
                centre = best_so_far()
                self.sweep.update({"phase": "fine", "level": lvl})
                bursts = SWEEP_BURSTS if i == len(plan) - 1 else max(SWEEP_BURSTS_COARSE, SWEEP_BURSTS // 2)
                if not await measure_all(list(range(centre - prev + lvl, centre + prev, lvl)), bursts):
                    break
                prev = lvl
            ok = [(o, p["ber"], p["rssi"]) for o, p in pts.items() if p["sync"]]
            wide = wide_window(ok)
            if wide:
                # firmware with AFC (e.g. MMDVM_HS with WPSD firmware) decodes over kilohertz: the BER curve is flat and
                # its "best" point is arbitrary – keep the offset the hotspot had and say so instead of guessing
                await self.modem.retune(rx_offset=self.orig[0])
                self._reset_stats()
                self.sweep.update({"phase": "done", "best": None, "done": True, "wide": wide,
                                   "warning": "decodes over a wide range – the modem evens out frequency errors (AFC); "
                                              "the RX offset cannot be found this way, keep the previous one and "
                                              "calibrate TX with the test tone",
                                   "seconds": round(time.time() - self.sweep["started"], 1)})
                log.warning(f"calibration sweep: decodable from {wide[0]} to {wide[1]} Hz – AFC firmware, "
                            f"no RX offset chosen, kept {self.orig[0]} Hz")
                self._pub(True)
                return
            best = pick_best(ok, step)
            await self.modem.retune(rx_offset=best)
            self._reset_stats()
            nearest = min((p for p in pts.values() if p["sync"]), key=lambda p: abs(p["offset"] - best))
            self.sweep.update({"phase": "done", "best": best, "done": True, "best_ber": nearest["ber"],
                               "best_rssi": nearest["rssi"], "seconds": round(time.time() - self.sweep["started"], 1)})
            log.info(f"calibration sweep ±{rng} Hz, {step} Hz steps: best RX offset {best} Hz "
                     f"({len(pts)} points, {self.sweep['seconds']} s)")
            self._pub(True)
        except asyncio.CancelledError:
            self.sweep.update({"done": True, "error": "cancelled"})
            raise
        except Exception as e:
            log.exception("calibration sweep failed")
            self.sweep.update({"done": True, "error": str(e) or e.__class__.__name__})
            self._pub(True)

    async def _sweep_lost(self) -> None:
        self.sweep.update({"done": True, "error": "no signal – sweep stopped"})
        await self.modem.retune(rx_offset=self.orig[0])
        self._pub(True)


WIDE_SPAN = 4000      # Hz: decodable over at least this span …
WIDE_GOOD = 1500      # … or BER near the minimum over at least this width -> the modem has AFC


def wide_window(points: List[Tuple]) -> Optional[Tuple[int, int]]:
    """(lowest, highest) decodable offset when the modem decodes far too widely for an RX calibration, else None.
    A plain ADF7021 loses sync about 1–1.5 kHz off; firmware with AFC follows the signal over kilohertz."""
    if len(points) < 2:
        return None
    offs = sorted(p[0] for p in points)
    lo = min(p[1] for p in points)
    limit = max(lo + 0.5, lo * 1.5)
    good = sorted(p[0] for p in points if p[1] <= limit)
    if offs[-1] - offs[0] >= WIDE_SPAN or (good and good[-1] - good[0] >= WIDE_GOOD):
        return offs[0], offs[-1]
    return None


def pick_best(points: List[Tuple], step: int = 5) -> int:
    """Centre of the widest run of offsets whose BER is close to the minimum (robust to drift). Points may carry
    an RSSI as third value: between runs of the same width the one with the stronger signal wins, and inside the
    run the centre is weighted towards the stronger end."""
    pts = sorted((p[0], p[1], p[2] if len(p) > 2 else None) for p in points)
    lo = min(b for _o, b, _r in pts)
    limit = max(lo + 0.5, lo * 1.5)
    runs: List[List[Tuple[int, float, Optional[int]]]] = []
    run: List[Tuple[int, float, Optional[int]]] = []
    for p in pts:
        if p[1] <= limit:
            run.append(p)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)

    def mean_rssi(r):
        v = [x[2] for x in r if x[2] is not None]
        return sum(v) / len(v) if v else -999.0
    best_run = max(runs, key=lambda r: (len(r), mean_rssi(r), -abs(sum(x[0] for x in r) / len(r))))
    rs = [x[2] for x in best_run if x[2] is not None]
    if len(rs) == len(best_run) and len(best_run) > 2 and max(rs) > min(rs):
        w = [x[2] - min(rs) + 1 for x in best_run]                 # stronger signal, more weight
        centre = (sum(x[0] for x in best_run) / len(best_run) + sum(x[0] * wi for x, wi in zip(best_run, w)) / sum(w)) / 2
    else:
        centre = sum(x[0] for x in best_run) / len(best_run)
    step = max(1, int(step))
    return int(round(centre / step) * step)
