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
SWEEP_BURSTS = 12              # bursts measured per offset during a sweep
SWEEP_WAIT = 8.0               # no signal for this long -> sweep pauses with a hint
SWEEP_STEPS = (1, 5, 10, 50, 100, 500, 1000)       # Hz – the final resolution is chosen on the calibration page
SWEEP_RANGES = (500, 1000, 2000, 5000, 10000)      # ± Hz – at most the offset limit of ±10 kHz
SWEEP_DEFAULT = (1000, 50)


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
            self._acc.append(errs)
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

    async def _measure(self, offset: int) -> Optional[float]:
        await self.modem.retune(rx_offset=offset)
        self._reset_stats()
        await asyncio.sleep(0.15)                  # let the PLL settle, drop bursts in flight
        loop = asyncio.get_running_loop()
        self._acc, self._need = [], SWEEP_BURSTS
        self._counter = loop.create_future()
        t0 = time.time()
        while True:
            try:
                errs = await asyncio.wait_for(asyncio.shield(self._counter), 1.0)
                break
            except asyncio.TimeoutError:
                if time.time() - max(t0, self.last_burst) > SWEEP_WAIT:
                    self._counter = None
                    return None
                self.sweep["hint"] = "Waiting for a signal: key the radio (DMR, hotspot frequency)"
                self._pub(True)
        self._counter = None
        self.sweep.pop("hint", None)
        return round(100.0 * sum(errs) / (len(errs) * dmr.BITS_PER_VOICE_BURST), 2)

    async def _sweep(self, rng: int = SWEEP_DEFAULT[0], step: int = SWEEP_DEFAULT[1]) -> None:
        plan = sweep_plan(rng, step)
        self.sweep = {"phase": "coarse", "points": [], "best": None, "done": False, "range": rng, "step": step,
                      "plan": plan, "level": plan[0], "measured": 0}
        try:
            pts: Dict[int, float] = {}

            async def measure_all(offsets: List[int]) -> bool:
                for off in offsets:
                    if off in pts or not -rng <= off <= rng:
                        continue
                    ber = await self._measure(off)
                    if ber is None:
                        return False
                    pts[off] = ber
                    self.sweep["points"] = [{"offset": o, "ber": b} for o, b in sorted(pts.items())]
                    self.sweep["measured"] = len(pts)
                    self._pub(True)
                return True

            if not await measure_all(list(range(-rng, rng + 1, plan[0]))):
                self.sweep.update({"done": True, "error": "no signal – sweep stopped"})
                await self.modem.retune(rx_offset=self.orig[0])
                self._pub(True)
                return
            prev = plan[0]
            for lvl in plan[1:]:
                centre = min(pts.items(), key=lambda p: (p[1], abs(p[0])))[0]
                self.sweep.update({"phase": "fine", "level": lvl})
                if not await measure_all(list(range(centre - prev + lvl, centre + prev, lvl))):
                    break
                prev = lvl
            best = pick_best(list(pts.items()), step)
            await self.modem.retune(rx_offset=best)
            self._reset_stats()
            nearest = min(pts.items(), key=lambda p: abs(p[0] - best))
            self.sweep.update({"phase": "done", "best": best, "done": True, "best_ber": nearest[1]})
            log.info(f"calibration sweep ±{rng} Hz, {step} Hz steps: best RX offset {best} Hz ({len(pts)} points)")
            self._pub(True)
        except asyncio.CancelledError:
            self.sweep.update({"done": True, "error": "cancelled"})
            raise
        except Exception as e:
            log.exception("calibration sweep failed")
            self.sweep.update({"done": True, "error": str(e) or e.__class__.__name__})
            self._pub(True)


def pick_best(points: List[Tuple[int, float]], step: int = 5) -> int:
    """Centre of the widest run of offsets whose BER is close to the minimum (robust to drift)."""
    pts = sorted(points)
    lo = min(b for _o, b in pts)
    limit = max(lo + 0.5, lo * 1.5)
    best_run: List[int] = []
    run: List[int] = []
    for o, b in pts:
        if b <= limit:
            run.append(o)
            if len(run) > len(best_run) or (len(run) == len(best_run) and
                                            abs(sum(run) / len(run)) < abs(sum(best_run) / len(best_run))):
                best_run = list(run)
        else:
            run = []
    centre = sum(best_run) / len(best_run)
    step = max(1, int(step))
    return int(round(centre / step) * step)
