# SPDX-License-Identifier: GPL-3.0-or-later
"""
Test doubles for development without hardware:

* ``ModemSim``  a pseudo terminal that behaves like an N8-DMR-Modem (protocol 1 + N8_INFO). It can
  play a voice call "from a radio"; the bit errors of that call follow the distance between the
  configured RX offset and a hidden true offset, so the calibration can be tested end to end.
* ``MasterSim`` a HomeBrew master on UDP (login with salt and password, ping, DMRD in and out).

    python -m n8hotspot.radio.sim --pty-link /tmp/n8modem --master 127.0.0.1:62031
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import os
import random
import time
from typing import Any, Dict, List, Optional, Tuple

from . import dmr
from . import protocol as P
from .homebrew import DMRD, FT_DATA_SYNC, FT_VOICE, FT_VOICE_SYNC

DESCRIPTION = "MMDVM_HS_Hat-v1.6.0-N8.1.0.0 20261129 14.7456MHz ADF7021 N8-DMR-Modem (simulator)"


def voice_call(src: int, dst: int, cc: int, superframes: int = 3, group: bool = True, ms: bool = True,
               gps: Optional[Tuple[float, float]] = None, alias: str = "") -> List[Tuple[int, bytes]]:
    """(control byte, 33-byte burst) of a complete call as a radio sends it."""
    lc = dmr.LC(src=src, dst=dst, flco=dmr.FLCO_GROUP if group else dmr.FLCO_PRIVATE)
    dsync = dmr.MS_DATA_SYNC if ms else dmr.BS_DATA_SYNC
    vsync = dmr.MS_VOICE_SYNC if ms else dmr.BS_VOICE_SYNC
    out: List[Tuple[int, bytes]] = []
    hdr = dmr.encode_slot_type(dmr.set_sync(bytes(33), dsync), cc, dmr.DT_VOICE_LC_HEADER)
    hdr = dmr.encode_full_lc(hdr, lc, dmr.DT_VOICE_LC_HEADER)
    for _ in range(2):
        out.append((P.CTRL_SYNC_DATA | dmr.DT_VOICE_LC_HEADER, hdr))
    extra: List[dmr.LC] = []
    if gps:
        extra.append(dmr.encode_gps_lc(*gps))
    if alias:
        data = alias.encode("latin-1")[:27].ljust(27, b"\0")
        extra.append(dmr.LC.from_bytes(bytes([dmr.FLCO_TALKER_ALIAS_HEADER, 0, (1 << 6) | (len(alias) << 1)]) + data[:6]))
        for i in range(3):
            extra.append(dmr.LC.from_bytes(bytes([dmr.FLCO_TALKER_ALIAS_BLOCK1 + i, 0]) + data[6 + 7 * i:13 + 7 * i]))
    for sf in range(superframes):
        emb_lc = lc if sf % 2 == 0 or not extra else extra[(sf // 2) % len(extra)]
        frags = dmr.encode_embedded_lc(emb_lc)
        for n in range(6):
            f = dmr.silence_burst()
            if n == 0:
                out.append((P.CTRL_SYNC_VOICE, dmr.set_sync(f, vsync)))
                continue
            lcss = [0, dmr.LCSS_FIRST, dmr.LCSS_CONTINUATION, dmr.LCSS_CONTINUATION, dmr.LCSS_LAST, 0][n]
            f = dmr.encode_emb(f, cc, 0, lcss)
            f = dmr.set_embedded(f, frags[n - 1] if n <= 4 else [0] * 32)
            out.append((n, f))
    term = dmr.encode_slot_type(dmr.set_sync(bytes(33), dsync), cc, dmr.DT_TERMINATOR_WITH_LC)
    term = dmr.encode_full_lc(term, lc, dmr.DT_TERMINATOR_WITH_LC)
    out.append((P.CTRL_SYNC_DATA | dmr.DT_TERMINATOR_WITH_LC, term))
    return out


def add_bit_errors(burst: bytes, ber: float, rng: random.Random) -> bytes:
    if ber <= 0:
        return burst
    b = bytearray(burst)
    for i in range(264):
        if 108 <= i < 156:              # keep sync/EMB readable, like a real demodulator mostly does
            continue
        if rng.random() < ber:
            b[i // 8] ^= 0x80 >> (i % 8)
    return bytes(b)


class ModemSim:
    def __init__(self, duplex: bool = False, true_offset: int = 150, link: str = ""):
        self.duplex = duplex
        self.true_offset = true_offset
        self.link = link
        self.master_fd, self.slave_fd = os.openpty()
        self.path = os.ttyname(self.slave_fd)
        if link:
            try:
                os.unlink(link)
            except FileNotFoundError:
                pass
            os.symlink(self.path, link)
        self.parser = P.FrameParser()
        self.state = P.STATE_IDLE
        self.config: bytes = b""
        self.rx_freq = self.tx_freq = 0
        self.rx_offset_hz = 0           # derived from SET_FREQ against the nominal frequency
        self.nominal = 0
        self.tx_frames: Dict[int, List[bytes]] = {1: [], 2: []}
        self.fifo = {1: 0, 2: 0}
        self.capacity = 10
        self.tx = False
        self.cal_tx = False
        self.afc = 0                    # Hz: >0 imitates firmware with AFC that decodes over this tuning error
        self.mute = False               # simulate a dead modem
        self.uptime0 = time.time()
        self.commands: List[int] = []
        self.rng = random.Random(1)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._drain_task: Optional[asyncio.Task] = None
        os.set_blocking(self.master_fd, False)

    def restart(self) -> None:
        """Like a reset pulse: the firmware starts again, idle, without frequency and configuration."""
        self.state = P.STATE_IDLE
        self.config = b""
        self.rx_freq = self.tx_freq = 0
        self.tx = False
        self.uptime0 = time.time()

    def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._loop.add_reader(self.master_fd, self._readable)
        self._drain_task = asyncio.ensure_future(self._drain())

    def close(self) -> None:
        if self._loop:
            self._loop.remove_reader(self.master_fd)
        if self._drain_task:
            self._drain_task.cancel()
        for fd in (self.master_fd, self.slave_fd):
            try:
                os.close(fd)
            except OSError:
                pass
        if self.link:
            try:
                os.unlink(self.link)
            except OSError:
                pass

    async def _drain(self) -> None:
        """The simulated air interface sends one burst per 60 ms from the TX FIFO."""
        while True:
            await asyncio.sleep(0.06)
            for s in (1, 2):
                if self.fifo[s]:
                    self.fifo[s] -= 1
            self.tx = any(self.fifo.values())

    def _write(self, data: bytes) -> None:
        if self.mute:
            return
        try:
            os.write(self.master_fd, data)
        except OSError:
            pass

    def _readable(self) -> None:
        try:
            data = os.read(self.master_fd, 4096)
        except OSError:
            return
        for cmd, p in self.parser.feed(data):
            self.commands.append(cmd)
            self._handle(cmd, p)

    def _ack(self, cmd: int) -> None:
        self._write(P.frame(P.ACK, bytes([cmd])))

    def _nak(self, cmd: int, err: int) -> None:
        self._write(P.frame(P.NAK, bytes([cmd, err])))

    def _handle(self, cmd: int, p: bytes) -> None:
        if self.mute:
            return
        if cmd == P.GET_VERSION:
            self._write(P.frame(P.GET_VERSION, bytes([1]) + DESCRIPTION.encode()))
        elif cmd == P.GET_STATUS:
            flags = 0x01 if self.tx else 0
            sp1 = max(0, self.capacity - self.fifo[1]) if self.duplex else 10
            sp2 = max(0, self.capacity - self.fifo[2])
            self._write(P.frame(P.GET_STATUS, bytes([P.MODE_DMR, self.state, flags, 0, sp1, sp2, 0, 0, 0, 0, 0])))
        elif cmd == P.N8_INFO:
            up = int(time.time() - self.uptime0)
            self._write(P.frame(P.N8_INFO, bytes([1]) + up.to_bytes(4, "big") + bytes(6) + bytes([0, 0x02 | (1 if self.duplex else 0), 0])))
        elif cmd == P.SET_FREQ:
            if len(p) < 9:
                return self._nak(cmd, 4)
            self.rx_freq = int.from_bytes(p[1:5], "little")
            self.tx_freq = int.from_bytes(p[5:9], "little")
            if not self.nominal:
                self.nominal = self.rx_freq
            self._ack(cmd)
        elif cmd == P.SET_CONFIG:
            if len(p) < 23:
                return self._nak(cmd, 4)
            simplex = bool(p[0] & P.FLAG_SIMPLEX)
            if not simplex and not self.duplex and p[3] == P.STATE_DMR:
                return self._nak(cmd, 6)
            self.config = p
            self.state = p[3]
            self._ack(cmd)
        elif cmd == P.SET_MODE:
            self.state = p[0] if p else 0
            self._ack(cmd)
        elif cmd in (P.DMR_DATA1, P.DMR_DATA2):
            slot = 1 if cmd == P.DMR_DATA1 else 2
            if len(p) != 34:
                return self._nak(cmd, 4)
            if self.fifo[slot] >= self.capacity:
                return self._nak(cmd, 5)
            self.fifo[slot] += 1
            self.tx = True
            self.tx_frames[slot].append(bytes(p[1:]))
        elif cmd == P.SEND_CWID:
            self.tx = True
        elif cmd == P.DMR_START:
            self._ack(cmd) if self.duplex else self._nak(cmd, 1)
        elif cmd == P.CAL_DATA:
            # in DMR calibration mode: 01 starts the test signal (1031 Hz pattern), 00 stops it
            self.cal_tx = bool(p) and p[0] == 1
            self.tx = self.cal_tx
            self._ack(cmd)

    DECODE_LIMIT = 1500                 # Hz tuning error beyond which the demodulator finds no sync any more

    def tuning_error(self) -> int:
        if not self.nominal:
            return 0
        return abs((self.rx_freq - self.nominal) - self.true_offset)

    def ber_for_offset(self) -> float:
        """Bit error probability from the tuning error (a smooth bowl, 0.2 % at the right offset)."""
        if not self.nominal:
            return 0.0
        err = self.tuning_error()
        if self.afc and err <= self.afc:
            return 0.016 + 0.024 * err / self.afc       # flat 1.6–4 %, as seen with an MMDVM_HS_Hat on WPSD firmware
        return min(0.2, 0.002 + (err / 1800.0) ** 2)

    def rssi_for_offset(self) -> int:
        """Raw RSSI (= -dBm) from the tuning error: the IF filter attenuates a mistuned signal."""
        return min(130, 62 + self.tuning_error() // 60)

    async def play(self, bursts: List[Tuple[int, bytes]], slot: int = 2, rssi_raw: Optional[int] = None,
                   errors: bool = True) -> None:
        cmd = P.DMR_DATA2 if slot == 2 else P.DMR_DATA1
        for ctrl, data in bursts:
            if errors and self.tuning_error() > max(self.DECODE_LIMIT, self.afc):
                await asyncio.sleep(0.06)       # on air, but too far off: nothing decoded
                continue
            if errors and not ctrl & P.CTRL_SYNC_DATA:
                data = add_bit_errors(data, self.ber_for_offset(), self.rng)
            raw = rssi_raw if rssi_raw is not None else (self.rssi_for_offset() if errors else 72)
            self._write(P.frame(cmd, bytes([ctrl]) + data + raw.to_bytes(2, "big")))
            await asyncio.sleep(0.06)


class MasterSim(asyncio.DatagramProtocol):
    def __init__(self, password: str = "passw0rd"):
        self.password = password
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.peer: Optional[Tuple[str, int]] = None
        self.salt = os.urandom(4)
        self.logged_in = False
        self.config: bytes = b""
        self.options = b""
        self.dmrd: List[DMRD] = []
        self.pings = 0
        self.reject = False

    def connection_made(self, transport) -> None:
        self.transport = transport

    def datagram_received(self, data: bytes, addr) -> None:
        t = self.transport
        if data.startswith(b"RPTL"):
            self.peer = addr
            self.salt = os.urandom(4)
            t.sendto(b"RPTACK" + self.salt, addr)
        elif data.startswith(b"RPTK"):
            want = hashlib.sha256(self.salt + self.password.encode()).digest()
            if data[8:40] == want and not self.reject:
                t.sendto(b"RPTACK" + data[4:8], addr)
            else:
                t.sendto(b"MSTNAK" + data[4:8], addr)
        elif data.startswith(b"RPTC") and len(data) == 302:
            self.config = data
            self.logged_in = True
            t.sendto(b"RPTACK" + data[4:8], addr)
        elif data.startswith(b"RPTO"):
            self.options = data[8:]
            t.sendto(b"RPTACK" + data[4:8], addr)
        elif data.startswith(b"RPTPING"):
            self.pings += 1
            t.sendto(b"MSTPONG" + data[7:11], addr)
        elif data.startswith(b"RPTCL"):
            self.logged_in = False
        elif data.startswith(b"DMRD"):
            p = DMRD.parse(data)
            if p:
                self.dmrd.append(p)

    async def send_call(self, src: int, dst: int, slot: int = 2, superframes: int = 3, header: bool = True,
                        drop: Tuple[int, ...] = ()) -> None:
        if not self.peer:
            return
        stream = random.getrandbits(32)
        lc = dmr.LC(src=src, dst=dst)
        seq = 0
        pkts: List[DMRD] = []
        if header:
            h = dmr.encode_full_lc(dmr.encode_slot_type(dmr.set_sync(bytes(33), dmr.BS_DATA_SYNC), 1, 1), lc, 1)
            pkts.append(DMRD(0, src, dst, 0, slot, False, FT_DATA_SYNC, dmr.DT_VOICE_LC_HEADER, stream, h))
        frags = dmr.encode_embedded_lc(lc)
        for _sf in range(superframes):
            for n in range(6):
                f = dmr.silence_burst()
                if n == 0:
                    pkts.append(DMRD(0, src, dst, 0, slot, False, FT_VOICE_SYNC, 0, stream,
                                     dmr.set_sync(f, dmr.BS_VOICE_SYNC)))
                else:
                    lcss = [0, 1, 3, 3, 2, 0][n]
                    f = dmr.set_embedded(dmr.encode_emb(f, 1, 0, lcss), frags[n - 1] if n <= 4 else [0] * 32)
                    pkts.append(DMRD(0, src, dst, 0, slot, False, FT_VOICE, n, stream, f))
        t = dmr.encode_full_lc(dmr.encode_slot_type(dmr.set_sync(bytes(33), dmr.BS_DATA_SYNC), 1, 2), lc, 2)
        pkts.append(DMRD(0, src, dst, 0, slot, False, FT_DATA_SYNC, dmr.DT_TERMINATOR_WITH_LC, stream, t))
        for i, p in enumerate(pkts):
            p.seq = seq
            seq = (seq + 1) & 0xFF
            if i not in drop:
                self.transport.sendto(p.build(), self.peer)
            await asyncio.sleep(0.06)


async def _main(args) -> None:
    loop = asyncio.get_running_loop()
    sim = ModemSim(duplex=args.duplex, true_offset=args.true_offset, link=args.pty_link)
    sim.start()
    print(f"modem simulator on {sim.path}" + (f" (link {args.pty_link})" if args.pty_link else ""), flush=True)
    master = None
    if args.master:
        host, port = args.master.rsplit(":", 1)
        master = MasterSim(args.password)
        await loop.create_datagram_endpoint(lambda: master, local_addr=(host, int(port)))
        print(f"HomeBrew master simulator on {host}:{port}", flush=True)
    n = 0
    while True:
        await asyncio.sleep(args.every)
        if args.every <= 0:
            continue
        n += 1
        if n % 2 and sim.state == P.STATE_DMR:
            await sim.play(voice_call(2629999, 26500, args.cc, superframes=8, gps=(52.52, 13.405), alias="DL0SIM Sim"))
        elif master and master.peer:
            await master.send_call(2621234, 91, superframes=8)


def main() -> None:
    ap = argparse.ArgumentParser(description="N8 modem and HomeBrew master simulator")
    ap.add_argument("--pty-link", default="")
    ap.add_argument("--duplex", action="store_true")
    ap.add_argument("--true-offset", type=int, default=150)
    ap.add_argument("--master", default="")
    ap.add_argument("--password", default="passw0rd")
    ap.add_argument("--cc", type=int, default=1)
    ap.add_argument("--every", type=float, default=0, help="play a call every N seconds (0 = never)")
    asyncio.run(_main(ap.parse_args()))


if __name__ == "__main__":
    main()
