# SPDX-License-Identifier: GPL-3.0-or-later
"""
Serial protocol of MMDVM modems (protocol version 1, as spoken by MMDVM_HS and N8-DMR-Modem).

Every frame is ``E0 <length> <command> <payload...>``; the length counts the whole frame.
Only the DMR part is implemented; the N8-DMR-Modem firmware adds ``N8_INFO`` (0xA0).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

FRAME_START = 0xE0

GET_VERSION = 0x00
GET_STATUS = 0x01
SET_CONFIG = 0x02
SET_MODE = 0x03
SET_FREQ = 0x04
CAL_DATA = 0x08
RSSI_DATA = 0x09
SEND_CWID = 0x0A
DMR_DATA1 = 0x18
DMR_LOST1 = 0x19
DMR_DATA2 = 0x1A
DMR_LOST2 = 0x1B
DMR_SHORTLC = 0x1C
DMR_START = 0x1D
DMR_ABORT = 0x1E
ACK = 0x70
NAK = 0x7F
SERIAL_DATA = 0x80
TRANSPARENT = 0x90
QSO_INFO = 0x91
N8_INFO = 0xA0
DEBUG1, DEBUG2, DEBUG3, DEBUG4, DEBUG5, DEBUG_DUMP = 0xF1, 0xF2, 0xF3, 0xF4, 0xF5, 0xFA
DEBUG_COMMANDS = (DEBUG1, DEBUG2, DEBUG3, DEBUG4, DEBUG5)

COMMAND_NAMES = {GET_VERSION: "GET_VERSION", GET_STATUS: "GET_STATUS", SET_CONFIG: "SET_CONFIG",
                 SET_MODE: "SET_MODE", SET_FREQ: "SET_FREQ", CAL_DATA: "CAL_DATA", SEND_CWID: "SEND_CWID",
                 DMR_DATA1: "DMR_DATA1", DMR_DATA2: "DMR_DATA2", DMR_START: "DMR_START", N8_INFO: "N8_INFO"}

NAK_REASONS = {1: "invalid command", 2: "wrong mode", 3: "command too long", 4: "invalid data",
               5: "not enough buffer space", 6: "not supported by this firmware (duplex?)"}

# modem states
STATE_IDLE = 0
STATE_DMR = 2
STATE_DMRDMO1K = 92       # DMR 1031 Hz test pattern, simplex (TX calibration)
STATE_RSSICAL = 96
STATE_CWID = 97
STATE_DMRCAL = 98         # DMR 1031 Hz test pattern, duplex / base station
STATE_INTCAL = 100
STATE_NAMES = {STATE_IDLE: "idle", STATE_DMR: "dmr", STATE_DMRDMO1K: "dmr-cal-1k", STATE_RSSICAL: "rssi-cal",
               STATE_CWID: "cw-id", STATE_DMRCAL: "dmr-cal", STATE_INTCAL: "int-cal"}

# control byte of DMR frames from the modem
CTRL_SYNC_DATA = 0x40
CTRL_SYNC_VOICE = 0x20

MODE_DMR = 0x02

FLAG_RX_INVERT = 0x01
FLAG_TX_INVERT = 0x02
FLAG_PTT_INVERT = 0x04
FLAG_DEBUG = 0x10
FLAG_SIMPLEX = 0x80

MAX_FRAME = 255


def frame(cmd: int, payload: bytes = b"") -> bytes:
    n = len(payload) + 3
    if n > MAX_FRAME:
        raise ValueError("frame too long")
    return bytes([FRAME_START, n, cmd]) + bytes(payload)


class FrameParser:
    """Turns a byte stream into (command, payload). Resynchronises on garbage and bounds memory."""

    def __init__(self):
        self.buf = bytearray()
        self.garbage = 0          # bytes thrown away while hunting for the start byte
        self.frames = 0

    def feed(self, data: bytes) -> List[Tuple[int, bytes]]:
        self.buf += data
        out: List[Tuple[int, bytes]] = []
        while True:
            i = self.buf.find(FRAME_START)
            if i < 0:
                self.garbage += len(self.buf)
                self.buf.clear()
                break
            if i:
                self.garbage += i
                del self.buf[:i]
            if len(self.buf) < 2:
                break
            n = self.buf[1]
            if n < 3:                      # impossible length: skip this start byte
                self.garbage += 1
                del self.buf[:1]
                continue
            if len(self.buf) < n:
                break
            out.append((self.buf[2], bytes(self.buf[3:n])))
            self.frames += 1
            del self.buf[:n]
        return out


def level(pct: float) -> int:
    """0..100 % -> 0..255 like every MMDVM host does."""
    return max(0, min(255, int(float(pct) * 255 / 100 + 0.5)))


@dataclass
class ModemConfig:
    duplex: bool = False
    rx_invert: bool = False
    tx_invert: bool = True
    ptt_invert: bool = False
    debug: bool = False
    tx_delay_ms: int = 100
    rx_level: float = 50
    tx_level: float = 50
    cwid_level: float = 50
    rf_level: float = 100
    color_code: int = 1
    dmr_delay: int = 0
    rx_freq: int = 438800000
    tx_freq: int = 438800000
    rx_offset: int = 0
    tx_offset: int = 0
    band: str = "afu"                                        # 3.6.0: afu | pmr446 (bandplan.py)


def set_config(cfg: ModemConfig, state: int = STATE_DMR) -> bytes:
    flags = 0
    if cfg.rx_invert:
        flags |= FLAG_RX_INVERT
    if cfg.tx_invert:
        flags |= FLAG_TX_INVERT
    if cfg.ptt_invert:
        flags |= FLAG_PTT_INVERT
    if cfg.debug:
        flags |= FLAG_DEBUG
    if not cfg.duplex:
        flags |= FLAG_SIMPLEX
    p = bytearray(23)
    p[0] = flags
    p[1] = MODE_DMR
    p[2] = max(0, min(50, int(cfg.tx_delay_ms) // 10))      # firmware accepts 0..500 ms
    p[3] = state
    p[4] = level(cfg.rx_level)
    p[5] = level(cfg.cwid_level)
    p[6] = max(0, min(15, int(cfg.color_code)))
    p[7] = max(0, min(255, int(cfg.dmr_delay)))
    p[8] = 128                                               # oscillator offset (unused by HS boards)
    p[9] = 0                                                 # D-Star level
    p[10] = level(cfg.tx_level)                              # DMR TX level
    p[13] = 128                                              # TX DC offset
    p[14] = 128                                              # RX DC offset
    return frame(SET_CONFIG, bytes(p))


def set_freq(rx_hz: int, tx_hz: int, rf_level_pct: float) -> bytes:
    p = bytes([0]) + int(rx_hz).to_bytes(4, "little") + int(tx_hz).to_bytes(4, "little") + bytes([level(rf_level_pct)])
    return frame(SET_FREQ, p)


def set_mode(state: int) -> bytes:
    return frame(SET_MODE, bytes([state]))


def dmr_data(slot: int, data33: bytes) -> bytes:
    if len(data33) != 33:
        raise ValueError("DMR frame must be 33 bytes")
    return frame(DMR_DATA1 if slot == 1 else DMR_DATA2, b"\x00" + data33)


def dmr_start(on: bool) -> bytes:
    return frame(DMR_START, b"\x01" if on else b"\x00")


def dmr_abort(slot: int) -> bytes:
    return frame(DMR_ABORT, bytes([slot]))


# morse table for the CW ID (the modem keys the symbols itself)
def cwid(callsign: str) -> bytes:
    text = "".join(ch for ch in callsign.upper() if ch.isalnum() or ch in "/-")[:20]
    return frame(SEND_CWID, text.encode("ascii"))


def parse_version(p: bytes) -> Dict[str, Any]:
    if not p:
        return {"protocol": 0, "description": ""}
    proto = p[0]
    if proto == 2 and len(p) >= 23:              # protocol 2: capabilities, CPU type, UDID, then text
        desc = p[22:]
    else:
        desc = p[1:]
    text = desc.split(b"\x00", 1)[0].decode("ascii", "replace").strip()
    return {"protocol": proto, "description": text}


def parse_status(p: bytes) -> Dict[str, Any]:
    if len(p) < 6:
        return {}
    flags = p[2]
    return {
        "modes": p[0], "state": p[1], "state_name": STATE_NAMES.get(p[1], str(p[1])),
        "tx": bool(flags & 0x01), "adc_overflow": bool(flags & 0x02), "rx_overflow": bool(flags & 0x04),
        "tx_overflow": bool(flags & 0x08), "lockout": bool(flags & 0x10), "dac_overflow": bool(flags & 0x20),
        "cd": bool(flags & 0x40),
        "space1": p[4], "space2": p[5],
    }


def parse_n8_info(p: bytes) -> Optional[Dict[str, Any]]:
    if len(p) < 13:
        return None
    flags = p[12]
    return {
        "version": p[0], "uptime": int.from_bytes(p[1:5], "big"),
        "rx_overflows": int.from_bytes(p[5:7], "big"), "tx_overflows": int.from_bytes(p[7:9], "big"),
        "frame_errors": int.from_bytes(p[9:11], "big"),
        "reset_cause": ["power-on", "reset pin", "watchdog", "software", "low power", "window watchdog"][p[11]]
        if p[11] < 6 else str(p[11]),
        "duplex": bool(flags & 1), "watchdog": bool(flags & 2), "usb": bool(flags & 4),
    }


def parse_debug(cmd: int, p: bytes) -> str:
    """DEBUG1..5: text followed by 0..4 signed 16-bit values."""
    nvals = cmd - DEBUG1
    if nvals < 0 or len(p) < nvals * 2:
        return p.decode("ascii", "replace")
    text = p[:len(p) - nvals * 2].decode("ascii", "replace")
    vals = []
    for i in range(nvals):
        v = int.from_bytes(p[len(p) - (nvals - i) * 2: len(p) - (nvals - i) * 2 + 2], "big", signed=True)
        vals.append(str(v))
    return " ".join([text.strip()] + vals)
