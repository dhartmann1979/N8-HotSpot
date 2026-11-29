# SPDX-License-Identifier: GPL-3.0-or-later
"""
Call control between the modem (RF) and the DMR network, per time slot.

RF -> network: voice LC header or late entry (embedded LC), AMBE frames are FEC corrected
               (bit error rate measured), sync and EMB rebuilt, terminator ends the call.
network -> RF: jitter buffer, paced play-out (one burst per 60 ms), lost frames replaced by AMBE
               silence, a voice LC header is synthesised for late entry, terminator ends the call.

Rules: one call per slot. RF has the slot until its call ends; after that, during ``call_hang``,
only network traffic to the same destination may use the slot. Calls longer than ``timeout`` are
cut. With ``self_only`` only the station's own DMR ID may transmit via RF.
"""
from __future__ import annotations

import asyncio
import logging
import random
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Deque, Dict, List, Optional

from . import dmr
from . import protocol as P
from .homebrew import DMRD, FT_DATA_SYNC, FT_VOICE, FT_VOICE_SYNC

log = logging.getLogger("n8radio.core")

TICK = 0.060                 # one DMR burst per slot
RF_LOST_AFTER = 0.5          # no burst from the modem for this long -> RF call lost
NET_LOST_AFTER = 1.2         # no packet from the network for this long -> network call lost
MODEM_PREFILL = 3            # bursts handed to the modem at once when a network call starts
CONCEAL_AFTER = 0.18         # network late by three bursts -> fill with silence
BURSTS_PER_SUPERFRAME = 6


@dataclass
class CallPolicy:
    color_code: int = 1
    duplex: bool = False
    slot1: bool = False
    slot2: bool = True
    self_only: bool = False
    own_ids: tuple = ()
    call_hang: float = 3.0
    tx_hang: float = 4.0
    timeout: float = 180.0
    jitter: float = 0.36
    talker_alias: bool = False
    callsign: str = ""
    blocked_ids: tuple = ()


@dataclass
class Call:
    slot: int
    source: str                    # "rf" | "network"
    src: int
    dst: int
    group: bool
    stream: int
    start: float = field(default_factory=time.time)
    last: float = field(default_factory=time.time)
    lc: Optional[dmr.LC] = None
    is_data: bool = False
    late: bool = False
    frames: int = 0
    bits: int = 0
    errs: int = 0
    rssi: List[int] = field(default_factory=list)
    lost: int = 0
    seq: int = 0
    vseq: int = 0                  # next voice position 0..5 (A..F)
    timed_out: bool = False
    ending: bool = False
    data_blocks: int = 0
    talker_alias: str = ""
    gps: Optional[Dict[str, float]] = None

    @property
    def ber(self) -> Optional[float]:
        return round(100.0 * self.errs / self.bits, 2) if self.bits else None

    @property
    def duration(self) -> float:
        return max(0.0, self.last - self.start)


class NetPlayout:
    """Jitter buffer of one network stream."""

    def __init__(self, jitter: float):
        self.q: Deque[DMRD] = deque()
        self.jitter = jitter
        self.first = time.time()
        self.started = False
        self.last_seq: Optional[int] = None
        self.dupes = 0
        self.primed = False

    def add(self, p: DMRD) -> None:
        if self.last_seq is not None:
            d = (p.seq - self.last_seq) & 0xFF
            if d == 0 or d > 200:          # duplicate or too old
                self.dupes += 1
                return
        if self.q and ((p.seq - self.q[-1].seq) & 0xFF) > 200:
            self.dupes += 1
            return
        self.q.append(p)

    def ready(self, now: float) -> bool:
        if self.started:
            return True
        if now - self.first >= self.jitter or len(self.q) >= max(2, int(self.jitter / TICK)):
            self.started = True
        return self.started

    def pop(self) -> Optional[DMRD]:
        if not self.q:
            return None
        p = self.q.popleft()
        self.last_seq = p.seq
        return p


class RadioCore:
    def __init__(self, policy: CallPolicy):
        self.pol = policy
        self.modem = None               # set by the service: write_dmr(slot, data33), set_duplex_tx(on)
        self.net = None                 # send(DMRD) -> bool
        self.publish: Callable[[str, Dict[str, Any]], None] = lambda topic, payload: None
        self.calls: Dict[int, Optional[Call]] = {1: None, 2: None}
        self.playout: Dict[int, Optional[NetPlayout]] = {1: None, 2: None}
        self.hang: Dict[int, Dict[str, Any]] = {1: {}, 2: {}}
        self.embedded: Dict[int, dmr.EmbeddedCollector] = {1: dmr.EmbeddedCollector(), 2: dmr.EmbeddedCollector()}
        self.ta: Dict[int, dmr.TalkerAlias] = {1: dmr.TalkerAlias(), 2: dmr.TalkerAlias()}
        self.late_lc: Dict[int, Optional[dmr.LC]] = {1: None, 2: None}
        self.tx_on_until = 0.0
        self.tx_on = False
        self.paused = False             # calibration owns the modem
        self.cal_sink: Optional[Callable[[int, int, bytes, Optional[int]], None]] = None
        self.on_position: Callable[[Dict[str, Any]], None] = lambda pos: None
        self.stats = {"rf_calls": 0, "net_calls": 0, "rejected": 0, "net_dropped": 0, "silence": 0}
        self._task: Optional[asyncio.Task] = None
        self.mode = "idle"

    # ------------------------------------------------------------ helpers
    def _rf_slot(self, modem_slot: int) -> int:
        return modem_slot if self.pol.duplex else 2

    def _slot_enabled(self, slot: int) -> bool:
        if not self.pol.duplex:
            return slot == 2 and self.pol.slot2
        return self.pol.slot1 if slot == 1 else self.pol.slot2

    def _event(self, call: Call, action: str, **extra) -> None:
        body: Dict[str, Any] = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": "DMR", "action": action, "slot": call.slot,
            "source": "rf" if call.source == "rf" else "network", "src_id": call.src, "dst_id": call.dst,
            "group": "yes" if call.group else "no",
        }
        if call.talker_alias:
            body["src_info"] = call.talker_alias
        if call.is_data:
            body["frames"] = call.frames
        if action in ("end", "lost", "timeout"):
            body["duration"] = round(call.duration, 1)
            if call.ber is not None:
                body["ber"] = call.ber
            if call.rssi:
                body["rssi"] = {"min": min(call.rssi), "max": max(call.rssi), "ave": int(sum(call.rssi) / len(call.rssi))}
            if call.source == "network" and call.frames:
                body["loss"] = round(100.0 * call.lost / (call.frames + call.lost), 1)
        body.update(extra)
        self.publish("mmdvm/json", {"DMR": body})

    def _set_mode(self, mode: str) -> None:
        if mode != self.mode:
            self.mode = mode
            self.publish("mmdvm/json", {"MMDVM": {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": mode}})

    def _update_mode(self) -> None:
        busy = any(self.calls.values()) or self.tx_on
        self._set_mode("dmr" if busy else "idle")

    def _sync_for_net(self, voice: bool) -> int:
        return dmr.BS_VOICE_SYNC if voice else dmr.BS_DATA_SYNC

    def _sync_for_rf(self, voice: bool) -> int:
        if self.pol.duplex:
            return dmr.BS_VOICE_SYNC if voice else dmr.BS_DATA_SYNC
        return dmr.MS_VOICE_SYNC if voice else dmr.MS_DATA_SYNC

    # ------------------------------------------------------------ RF -> network
    def rf_frame(self, modem_slot: int, ctrl: int, data: bytes, rssi: Optional[int]) -> None:
        if self.paused:
            if self.cal_sink:
                self.cal_sink(modem_slot, ctrl, data, rssi)
            return
        slot = self._rf_slot(modem_slot)
        if not self._slot_enabled(slot):
            return
        if ctrl & P.CTRL_SYNC_DATA:
            self._rf_data(slot, ctrl & 0x0F, data, rssi)
        elif ctrl & P.CTRL_SYNC_VOICE:
            self._rf_voice(slot, 0, data, rssi)
        else:
            self._rf_voice(slot, ctrl & 0x0F, data, rssi)

    def _allowed_rf(self, src: int) -> Optional[str]:
        if src in self.pol.blocked_ids:
            return "blocked ID"
        if self.pol.self_only and self.pol.own_ids and src not in self.pol.own_ids:
            return "only the station's own ID may transmit"
        return None

    def _rf_data(self, slot: int, dt: int, data: bytes, rssi: Optional[int]) -> None:
        cc, dt_dec, _e, ok = dmr.decode_slot_type(data)
        if not ok or cc != self.pol.color_code:
            return                                  # other colour code or unreadable: not for us
        dt = dt_dec
        call = self.calls[slot]
        now = time.time()
        if dt == dmr.DT_IDLE:
            return
        if dt == dmr.DT_VOICE_LC_HEADER:
            lc = dmr.decode_full_lc(data, dt)
            if lc is None:
                return
            if call and call.source == "rf" and call.src == lc.src and call.dst == lc.dst:
                call.last = now                    # header repeated
                self._rf_send(call, data, FT_DATA_SYNC, dt, rssi)
                return
            if call and call.source == "rf":
                self._rf_end(slot, "end")
                call = None
            if call and call.source == "network":
                self.stats["rejected"] += 1
                return
            why = self._allowed_rf(lc.src)
            if why:
                self._reject(slot, lc, why)
                return
            call = Call(slot=slot, source="rf", src=lc.src, dst=lc.dst, group=lc.group, lc=lc,
                        stream=random.getrandbits(32))
            self.calls[slot] = call
            self.embedded[slot].reset()
            self.ta[slot].reset()
            self.stats["rf_calls"] += 1
            self._event(call, "start")
            self._update_mode()
            self._rf_send(call, data, FT_DATA_SYNC, dt, rssi)
            return
        if dt == dmr.DT_TERMINATOR_WITH_LC:
            if call and call.source == "rf":
                call.last = now
                self._rf_send(call, data, FT_DATA_SYNC, dt, rssi)
                self._rf_end(slot, "end")
            return
        if dt in (dmr.DT_CSBK, dmr.DT_DATA_HEADER, dmr.DT_PI_HEADER, dmr.DT_MBC_HEADER):
            ids = None
            if dt == dmr.DT_DATA_HEADER:
                ids = dmr.data_header_ids(data)
            elif dt == dmr.DT_CSBK:
                c = dmr.csbk_ids(data)
                ids = (c[1], c[2], True) if c else None
            if dt == dmr.DT_PI_HEADER:
                if call and call.source == "rf":
                    self._rf_send(call, data, FT_DATA_SYNC, dt, rssi)
                return
            if ids is None:
                return
            src, dst, group = ids
            if dt == dmr.DT_CSBK and not (dst or src):
                return
            if call and call.source == "network":
                self.stats["rejected"] += 1
                return
            if call and call.source == "rf" and not call.is_data:
                return
            if not call:
                why = self._allowed_rf(src)
                if why:
                    self._reject(slot, dmr.LC(src=src, dst=dst, flco=dmr.FLCO_GROUP if group else dmr.FLCO_PRIVATE), why)
                    return
                call = Call(slot=slot, source="rf", src=src, dst=dst, group=group, is_data=True,
                            stream=random.getrandbits(32))
                self.calls[slot] = call
                self.stats["rf_calls"] += 1
                self._event(call, "start")
                self._update_mode()
            if dt == dmr.DT_DATA_HEADER:
                payload, _e, _ok = dmr.bptc_decode(data)
                call.data_blocks = payload[8] & 0x7F
            call.last = now
            self._rf_send(call, data, FT_DATA_SYNC, dt, rssi)
            if dt == dmr.DT_CSBK or (dt == dmr.DT_DATA_HEADER and call.data_blocks == 0):
                self._rf_end(slot, "end")
            return
        if dt in (dmr.DT_RATE_12_DATA, dmr.DT_RATE_34_DATA, dmr.DT_RATE_1_DATA, dmr.DT_MBC_CONT):
            if call and call.source == "rf" and call.is_data:
                call.last = now
                self._rf_send(call, data, FT_DATA_SYNC, dt, rssi)
                if call.data_blocks:
                    call.data_blocks -= 1
                    if call.data_blocks == 0:
                        self._rf_end(slot, "end")

    def _reject(self, slot: int, lc: dmr.LC, why: str) -> None:
        self.stats["rejected"] += 1
        c = Call(slot=slot, source="rf", src=lc.src, dst=lc.dst, group=lc.group, stream=0)
        self._event(c, "rejected", reason=why)

    def _rf_voice(self, slot: int, vseq: int, data: bytes, rssi: Optional[int]) -> None:
        call = self.calls[slot]
        now = time.time()
        pi, lcss = 0, [0, dmr.LCSS_FIRST, dmr.LCSS_CONTINUATION, dmr.LCSS_CONTINUATION, dmr.LCSS_LAST, 0][vseq % 6]
        if vseq:                                   # B..F carry the EMB
            cc, pi_, lcss_, _e, ok = dmr.decode_emb(data)
            if ok and cc != self.pol.color_code:
                return                              # another colour code: not for us
            if not ok and call is None:
                return
            if ok:
                pi, lcss = pi_, lcss_
                if 1 <= vseq <= 4:
                    lc = self.embedded[slot].add(lcss, dmr.get_embedded(data))
                    if lc is not None:
                        self._embedded_lc(slot, lc)
            else:
                self.embedded[slot].reset()
        if call is None:
            lc = self.late_lc[slot]
            if lc is None or lc.flco not in (dmr.FLCO_GROUP, dmr.FLCO_PRIVATE):
                return
            why = self._allowed_rf(lc.src)
            if why:
                self.late_lc[slot] = None
                self._reject(slot, lc, why)
                return
            call = Call(slot=slot, source="rf", src=lc.src, dst=lc.dst, group=lc.group, lc=lc, late=True,
                        stream=random.getrandbits(32))
            self.calls[slot] = call
            self.stats["rf_calls"] += 1
            self._event(call, "late_entry")
            self._update_mode()
            # the network needs a header to start the stream
            hdr = dmr.encode_full_lc(dmr.encode_slot_type(dmr.set_sync(bytes(33), self._sync_for_net(False)),
                                                          self.pol.color_code, dmr.DT_VOICE_LC_HEADER),
                                     lc, dmr.DT_VOICE_LC_HEADER)
            self._rf_send(call, hdr, FT_DATA_SYNC, dmr.DT_VOICE_LC_HEADER, None, count=False)
        if call.source != "rf" or call.is_data:
            return
        call.last = now
        regen, errs = dmr.voice_fec(data)
        call.errs += errs
        call.bits += dmr.BITS_PER_VOICE_BURST
        if vseq == 0:
            regen = dmr.set_sync(regen, self._sync_for_net(True))
            self._rf_send(call, regen, FT_VOICE_SYNC, 0, rssi)
        else:
            regen = dmr.encode_emb(regen, self.pol.color_code, pi, lcss)
            self._rf_send(call, regen, FT_VOICE, vseq, rssi)
        if vseq == 5:
            self.publish("mmdvm/json", {"BER": {"mode": "DMR", "slot": slot, "value": call.ber}})
            if call.rssi:
                self.publish("mmdvm/json", {"RSSI": {"mode": "DMR", "slot": slot, "value": call.rssi[-1]}})

    def _embedded_lc(self, slot: int, lc: dmr.LC) -> None:
        call = self.calls[slot]
        if lc.flco in (dmr.FLCO_GROUP, dmr.FLCO_PRIVATE):
            self.late_lc[slot] = lc
            return
        if dmr.FLCO_TALKER_ALIAS_HEADER <= lc.flco <= dmr.FLCO_TALKER_ALIAS_BLOCK3:
            text = self.ta[slot].add(lc)
            if text and call and text != call.talker_alias:
                call.talker_alias = text
                self.publish("mmdvm/json", {"TA": {"slot": slot, "src_id": call.src, "text": text,
                                                   "source": call.source}})
        elif lc.flco == dmr.FLCO_GPS_INFO:
            pos = dmr.decode_gps_lc(lc)
            if pos and call:
                call.gps = pos
                ev = {"slot": slot, "src_id": call.src, "source": call.source, **pos,
                      "callsign": call.talker_alias}
                self.publish("mmdvm/json", {"GPS": ev})
                try:
                    self.on_position(ev)
                except Exception:
                    log.exception("position handler failed")

    def _rf_send(self, call: Call, data: bytes, ft: int, dtype: int, rssi: Optional[int], count: bool = True) -> None:
        if rssi is not None:
            call.rssi.append(rssi)
        if count:
            call.frames += 1
        if call.timed_out:
            return
        if self.pol.timeout and time.time() - call.start > self.pol.timeout:
            call.timed_out = True
            self._event(call, "timeout")
            self._net_terminator(call)
            return
        if self.net is None:
            return
        if ft == FT_DATA_SYNC:
            data = dmr.set_sync(data, self._sync_for_net(False))
        p = DMRD(seq=call.seq, src=call.src, dst=call.dst, rptr=0, slot=call.slot, private=not call.group,
                 frame_type=ft, dtype=dtype, stream=call.stream, data=data,
                 ber=None, rssi=rssi)
        call.seq = (call.seq + 1) & 0xFF
        self.net.send(p)

    def _net_terminator(self, call: Call) -> None:
        lc = call.lc or dmr.LC(src=call.src, dst=call.dst, flco=dmr.FLCO_GROUP if call.group else dmr.FLCO_PRIVATE)
        f = dmr.encode_slot_type(dmr.set_sync(bytes(33), self._sync_for_net(False)), self.pol.color_code,
                                 dmr.DT_TERMINATOR_WITH_LC)
        f = dmr.encode_full_lc(f, lc, dmr.DT_TERMINATOR_WITH_LC)
        if self.net is not None:
            p = DMRD(seq=call.seq, src=call.src, dst=call.dst, rptr=0, slot=call.slot, private=not call.group,
                     frame_type=FT_DATA_SYNC, dtype=dmr.DT_TERMINATOR_WITH_LC, stream=call.stream, data=f)
            call.seq = (call.seq + 1) & 0xFF
            self.net.send(p)

    def _rf_end(self, slot: int, action: str) -> None:
        call = self.calls[slot]
        if not call or call.source != "rf":
            return
        if action != "end" and not call.timed_out and not call.is_data:
            self._net_terminator(call)
        self.calls[slot] = None
        self.late_lc[slot] = None
        self.embedded[slot].reset()
        self.hang[slot] = {"until": time.time() + self.pol.call_hang, "dst": call.dst}
        if not call.timed_out:                      # a timeout was reported when it happened
            self._event(call, action)
        self._update_mode()

    def rf_lost(self, modem_slot: int) -> None:
        if self.paused:
            return
        slot = self._rf_slot(modem_slot)
        call = self.calls[slot]
        if call and call.source == "rf":
            self._rf_end(slot, "lost")

    # ------------------------------------------------------------ network -> RF
    def net_frame(self, p: DMRD) -> None:
        if self.paused:
            return
        slot = p.slot if self.pol.duplex else 2
        if self.pol.duplex and not self._slot_enabled(slot):
            return
        if not self.pol.duplex and (p.slot != 2 or not self.pol.slot2):
            self.stats["net_dropped"] += 1
            return
        now = time.time()
        call = self.calls[slot]
        if call and call.source == "rf":
            self.stats["net_dropped"] += 1
            return
        h = self.hang[slot]
        if h and now < h.get("until", 0) and p.dst != h.get("dst") and not (call and call.stream == p.stream):
            self.stats["net_dropped"] += 1
            return
        if call and call.stream != p.stream:
            if now - call.last < NET_LOST_AFTER:
                self.stats["net_dropped"] += 1
                return
            self._net_end(slot, "lost")
            call = None
        if call is None:
            if p.frame_type == FT_DATA_SYNC and p.dtype == dmr.DT_TERMINATOR_WITH_LC:
                return                              # tail of a call we never saw
            if p.frame_type == FT_DATA_SYNC and p.dtype == dmr.DT_IDLE:
                return
            is_data = p.frame_type == FT_DATA_SYNC and p.dtype not in (dmr.DT_VOICE_LC_HEADER, dmr.DT_PI_HEADER)
            call = Call(slot=slot, source="network", src=p.src, dst=p.dst, group=not p.private, stream=p.stream,
                        is_data=is_data)
            if p.frame_type == FT_DATA_SYNC and p.dtype == dmr.DT_VOICE_LC_HEADER:
                call.lc = dmr.decode_full_lc(p.data, dmr.DT_VOICE_LC_HEADER)
            if call.lc is None:
                call.lc = dmr.LC(src=p.src, dst=p.dst, flco=dmr.FLCO_PRIVATE if p.private else dmr.FLCO_GROUP)
            self.calls[slot] = call
            self.playout[slot] = NetPlayout(0.0 if is_data else self.pol.jitter)
            self.stats["net_calls"] += 1
            self._event(call, "start" if p.frame_type == FT_DATA_SYNC else "late_entry")
            self._start_tx()
            self._update_mode()
            if not (p.frame_type == FT_DATA_SYNC and p.dtype == dmr.DT_VOICE_LC_HEADER) and not is_data:
                # late entry from the network: give the radios a header first
                self._to_modem(slot, self._header_burst(call.lc))
        call.last = now
        if p.frame_type == FT_DATA_SYNC and p.dtype == dmr.DT_TERMINATOR_WITH_LC:
            call.ending = True
        self.playout[slot].add(p)

    def _header_burst(self, lc: dmr.LC, dt: int = dmr.DT_VOICE_LC_HEADER) -> bytes:
        f = dmr.encode_slot_type(dmr.set_sync(bytes(33), self._sync_for_rf(False)), self.pol.color_code, dt)
        return dmr.encode_full_lc(f, lc, dt)

    def _start_tx(self) -> None:
        if self.pol.duplex and not self.tx_on and self.modem is not None:
            self.tx_on = True
            asyncio.ensure_future(self.modem.set_duplex_tx(True))
        self.tx_on_until = 0.0

    def _for_rf(self, call: Call, p: DMRD) -> Optional[bytes]:
        d = p.data
        if p.frame_type == FT_DATA_SYNC:
            if p.dtype in (dmr.DT_VOICE_LC_HEADER, dmr.DT_TERMINATOR_WITH_LC):
                return self._header_burst(call.lc, p.dtype)
            d = dmr.encode_slot_type(d, self.pol.color_code, p.dtype)
            return dmr.set_sync(d, self._sync_for_rf(False))
        if p.frame_type == FT_VOICE_SYNC:
            call.vseq = 1
            return dmr.set_sync(d, self._sync_for_rf(True))
        # voice B..F: keep embedded signalling, refresh the EMB with our colour code
        _cc, pi, lcss, _e, ok = dmr.decode_emb(d)
        if not ok:
            lcss = [0, dmr.LCSS_FIRST, dmr.LCSS_CONTINUATION, dmr.LCSS_CONTINUATION, dmr.LCSS_LAST, 0][p.dtype % 6]
            pi = 0
        call.vseq = (p.dtype + 1) % 6
        return dmr.encode_emb(d, self.pol.color_code, pi, lcss)

    def _silence(self, call: Call) -> bytes:
        """A replacement for a lost voice burst at position ``call.vseq``."""
        n = call.vseq
        f = dmr.silence_burst()
        if n == 0:
            f = dmr.set_sync(f, self._sync_for_rf(True))
        else:
            frags = dmr.encode_embedded_lc(call.lc)
            lcss = [0, dmr.LCSS_FIRST, dmr.LCSS_CONTINUATION, dmr.LCSS_CONTINUATION, dmr.LCSS_LAST, dmr.LCSS_SINGLE][n]
            f = dmr.encode_emb(f, self.pol.color_code, 0, lcss)
            f = dmr.set_embedded(f, frags[n - 1] if n <= 4 else [0] * 32)
        call.vseq = (n + 1) % 6
        return f

    def _to_modem(self, slot: int, burst: bytes) -> None:
        if self.modem is not None:
            self.modem.write_dmr(slot, burst)

    def _net_end(self, slot: int, action: str) -> None:
        call = self.calls[slot]
        if not call or call.source != "network":
            return
        if action != "end" and not call.is_data:
            self._to_modem(slot, self._header_burst(call.lc, dmr.DT_TERMINATOR_WITH_LC))
        self.calls[slot] = None
        self.playout[slot] = None
        self._event(call, action)
        if self.pol.duplex:
            self.tx_on_until = time.time() + self.pol.tx_hang
        self._update_mode()

    def _playout(self, slot: int, now: float) -> None:
        call, po = self.calls[slot], self.playout[slot]
        if not call or call.source != "network" or po is None:
            return
        if not po.ready(now):
            return
        n = 1
        if not po.primed:
            po.primed = True
            n = max(1, min(MODEM_PREFILL, len(po.q)))
        for _ in range(n):
            prev = po.last_seq
            p = po.pop()
            if p is None:
                if call.ending or call.is_data:
                    self._net_end(slot, "end")
                    return
                if now - call.last > NET_LOST_AFTER:
                    self._net_end(slot, "lost")
                    return
                # the stream is late: wait a little, then conceal one burst per tick
                if now - call.last > CONCEAL_AFTER and not call.timed_out:
                    self._conceal(slot, call)
                return
            if prev is not None and p.frame_type in (FT_VOICE, FT_VOICE_SYNC):
                gap = ((p.seq - prev) & 0xFF) - 1
                for _ in range(min(gap, BURSTS_PER_SUPERFRAME)):
                    self._conceal(slot, call)        # packets missing in the sequence
                # keep the voice position in step with the network after a gap
                call.vseq = 0 if p.frame_type == FT_VOICE_SYNC else p.dtype
            if p.frame_type == FT_DATA_SYNC and p.dtype == dmr.DT_TERMINATOR_WITH_LC:
                self._to_modem(slot, self._for_rf(call, p))
                self._net_end(slot, "end")
                return
            call.frames += 1
            if self.pol.timeout and now - call.start > self.pol.timeout:
                if not call.timed_out:
                    call.timed_out = True
                    self._to_modem(slot, self._header_burst(call.lc, dmr.DT_TERMINATOR_WITH_LC))
                    self._event(call, "timeout")
                continue
            burst = self._for_rf(call, p)
            if burst:
                self._to_modem(slot, burst)

    def _conceal(self, slot: int, call: Call) -> None:
        call.lost += 1
        self.stats["silence"] += 1
        self._to_modem(slot, self._silence(call))

    # ------------------------------------------------------------ clock
    def start(self) -> None:
        self._task = asyncio.ensure_future(self._clock())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass

    async def _clock(self) -> None:
        loop = asyncio.get_running_loop()
        nxt = loop.time()
        while True:
            nxt += TICK
            delay = nxt - loop.time()
            if delay < -1.0:                     # we were suspended: do not try to catch up
                nxt = loop.time()
                delay = 0
            await asyncio.sleep(max(0.0, delay))
            try:
                self.tick(time.time())
            except Exception:
                log.exception("tick failed")

    def tick(self, now: float) -> None:
        for slot in (1, 2):
            call = self.calls[slot]
            if call and call.source == "rf" and now - call.last > RF_LOST_AFTER:
                self._rf_end(slot, "lost" if not call.is_data else "end")
            elif call and call.source == "network":
                self._playout(slot, now)
            h = self.hang[slot]
            if h and now >= h.get("until", 0):
                self.hang[slot] = {}
        if self.tx_on and self.tx_on_until and now >= self.tx_on_until and not any(self.calls.values()):
            self.tx_on = False
            self.tx_on_until = 0.0
            if self.modem is not None:
                asyncio.ensure_future(self.modem.set_duplex_tx(False))
            self._update_mode()

    def snapshot(self) -> Dict[str, Any]:
        out = {}
        for slot in (1, 2):
            c = self.calls[slot]
            out[str(slot)] = None if not c else {
                "source": c.source, "src_id": c.src, "dst_id": c.dst, "group": c.group, "start": c.start,
                "ber": c.ber, "rssi": c.rssi[-1] if c.rssi else None, "data": c.is_data,
                "talker_alias": c.talker_alias, "gps": c.gps}
        return {"slots": out, "mode": self.mode, "stats": dict(self.stats), "paused": self.paused}
