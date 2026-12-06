"""
📶 Funkbetrieb (3.6.0): Amateurfunk oder Jedermannfunk (PMR446), Band- und Frequenzpläne.

Was hier steht, richtet sich nach der Hardware, die N8-HotSpot ansteuert:

* Die Hotspot-Boards (MMDVM_HS_Hat, Dual Hat, ZUMspot, …) tragen einen ADF7021. Die Firmware N8-DMR-Modem
  (wie MMDVM_HS) nimmt nur Frequenzen in 144–148, 219–225, 420–475 und 842–950 MHz an und sperrt die
  Satelliten-Bereiche 145,8–146,0 und 435–438 MHz (firmware/N8-DMR-Modem/IO.h). Die meisten Boards sind
  ohnehin nur für 70 cm bestückt; 2 m geht nur mit Dual-Band-Boards.
* Die Firmware kann nur DMR – kein Analog-FM.
* Die Sendeleistung des ADF7021 reicht laut Datenblatt von etwa −16 bis +13 dBm (≈ 20 mW) bei
  Leistungsstufe 0…63; der Host schickt 0…100 % (Byte 0…255, die Firmware nimmt >> 2).

Daraus folgt:

* **AFU** – alles, was die Hardware kann (wie bisher).
* **PMR446** – nur DMR446 auf den 16 Kanälen 446,00625 … 446,19375 MHz (12,5 kHz), simplex, nur
  Hotspot-Boards (eine Repeater-Platine sendet über ein externes Funkgerät, dessen Leistung niemand kennt),
  Leistung höchstens 500 mW – das Board bleibt immer darunter.
* **Freenet** (149,0 MHz) und **Analog** (PMR446 und Freenet) bietet N8-HotSpot nicht an: 149 MHz liegt
  außerhalb dessen, was Firmware und Boards können, und analog sendet die Firmware nicht.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple

# --------------------------------------------------------------------------- hardware (N8-DMR-Modem, IO.h)
FW_BANDS: List[Tuple[int, int]] = [(144_000_000, 148_000_000), (219_000_000, 225_000_000),
                                   (420_000_000, 475_000_000), (842_000_000, 950_000_000)]
FW_BANNED: List[Tuple[int, int]] = [(145_800_000, 146_000_000), (435_000_000, 438_000_000)]
# Boards with an ADF7021 – the N8-DMR-Modem firmware runs on them and the power is known
ADF7021_PRESETS = ("hs_hat", "hs_dual", "hs_usb")
ADF7021_MIN_DBM, ADF7021_MAX_DBM = -16.0, 13.0

PMR446_BAND = (446_000_000, 446_200_000)
PMR446_CHANNELS: List[int] = [446_006_250 + i * 12_500 for i in range(16)]

MODES: Dict[str, Dict[str, Any]] = {
    "afu": {"label": "Amateur radio", "short": "AFU", "icon": "🎙️", "limit_mw": None, "simplex_only": False,
            "text": "Everything the hardware can do: all frequencies the modem accepts, simplex and duplex, full power."},
    "pmr446": {"label": "PMR446 (licence-free)", "short": "PMR446", "icon": "📻", "limit_mw": 500, "simplex_only": True,
               "text": "DMR446 only: channels 1–16 (446.00625–446.19375 MHz), simplex, at most 500 mW."},
}
# asked for, but not possible with this hardware – shown greyed out with the reason
UNSUPPORTED: List[Dict[str, str]] = [
    {"id": "freenet", "icon": "📡", "label": "Freenet (analog and DMR, max. 1 W)",
     "reason": "149 MHz is outside what the hotspot boards and the N8-DMR-Modem firmware can transmit "
               "(2 m only 144–148 MHz, most boards are 70 cm only)."},
    {"id": "analog", "icon": "🔊", "label": "Analog FM (PMR446 and Freenet)",
     "reason": "The modem firmware only does DMR – it cannot transmit or receive analog FM."},
]


class BandError(Exception):
    """Message is shown to the user."""


def mhz(hz: int) -> str:
    return f"{hz / 1e6:.5f}".rstrip("0").rstrip(".") if hz % 1000 else f"{hz / 1e6:.4f}"


def in_hardware(hz: int) -> bool:
    return any(a <= hz < b for a, b in FW_BANDS) and not any(a <= hz <= b for a, b in FW_BANNED)


def hardware_reason(hz: int) -> str:
    if any(a <= hz <= b for a, b in FW_BANNED):
        return f"{mhz(hz)} MHz is in a satellite segment – the modem firmware refuses it."
    if not any(a <= hz < b for a, b in FW_BANDS):
        return f"{mhz(hz)} MHz is outside the bands the modem can do (144–148, 219–225, 420–475, 842–950 MHz)."
    return ""


def est_mw(rf_level: float) -> float:
    """Output power of an ADF7021 board for the RF power in % (estimate from the data sheet, before the antenna)."""
    byte = max(0, min(255, int(float(rf_level) * 255 / 100 + 0.5)))
    pa = byte >> 2                                       # firmware: m_power = power >> 2 (0…63)
    if pa <= 0:
        return 0.0
    dbm = ADF7021_MIN_DBM + (ADF7021_MAX_DBM - ADF7021_MIN_DBM) * pa / 63
    return round(10 ** (dbm / 10), 2)


def pmr_channel(hz: int) -> int:
    return PMR446_CHANNELS.index(hz) + 1 if hz in PMR446_CHANNELS else 0


def check(v: Dict[str, Any]) -> List[str]:
    """Problems of a complete set of settings (empty = fine). Used on save, by the CPS import and the radio service."""
    mode = str(v.get("band.mode") or "afu")
    preset = str(v.get("modem.preset") or "")
    duplex = bool(v.get("modem.duplex"))
    rx = int(v.get("modem.rx_freq") or 0)
    tx = int(v.get("modem.tx_freq") or rx) if duplex else rx
    adf = preset in ADF7021_PRESETS
    out: List[str] = []
    if mode not in MODES:
        return [f"Unknown operating mode '{mode}'."]
    if adf:                                             # what the firmware would refuse anyway – say it before
        for f in {rx, tx}:
            r = hardware_reason(f)
            if r:
                out.append(r)
    if mode == "afu" and any(PMR446_BAND[0] <= f <= PMR446_BAND[1] for f in {rx, tx}):
        out.append("446.0–446.2 MHz is PMR446 – switch the operating mode to PMR446 (with its limits).")
    if mode == "pmr446":
        if not adf:
            out.append("PMR446 only with a hotspot board (MMDVM_HS/ZUMspot): a repeater board transmits through "
                       "an external radio whose power the hotspot cannot limit.")
        if duplex:
            out.append("PMR446 is simplex only – switch duplex off.")
        if not pmr_channel(rx) or (duplex and tx != rx):
            out.append(f"{mhz(rx)} MHz is not a DMR446 channel (446.00625–446.19375 MHz, 12.5 kHz).")
        if bool(v.get("dmr.slot1")) and duplex:
            out.append("PMR446: time slot 1 needs duplex – not allowed.")
        mw = est_mw(float(v.get("modem.rf_level", 100)))
        if adf and mw > MODES["pmr446"]["limit_mw"]:
            out.append(f"PMR446: at most 500 mW (set: about {mw:.0f} mW).")
        if int(v.get("station.power") or 0) > 0:
            out.append("PMR446: the power reported to the server must be 0 W (below 1 W).")
    return out


def state(v: Dict[str, Any]) -> Dict[str, Any]:
    """Everything the 📶 operating mode page shows."""
    mode = str(v.get("band.mode") or "afu")
    duplex = bool(v.get("modem.duplex"))
    rx = int(v.get("modem.rx_freq") or 0)
    adf = str(v.get("modem.preset") or "") in ADF7021_PRESETS
    return {"mode": mode, "modes": [{"id": k, **m} for k, m in MODES.items()], "unsupported": UNSUPPORTED,
            "rx_freq": rx, "tx_freq": int(v.get("modem.tx_freq") or rx) if duplex else rx, "duplex": duplex,
            "preset": v.get("modem.preset"), "adf7021": adf, "rf_level": v.get("modem.rf_level"),
            "power_mw": est_mw(float(v.get("modem.rf_level", 100))) if adf else None,
            "max_mw": est_mw(100), "pmr_channel": pmr_channel(rx), "problems": check(v),
            "afu_saved": {"rx": v.get("band.afu_rx"), "tx": v.get("band.afu_tx"), "duplex": v.get("band.afu_duplex")}}


def switch(v: Dict[str, Any], mode: str, channel: int = 0) -> Dict[str, Any]:
    """Changes for switching the operating mode. AFU frequencies are remembered and come back."""
    if mode not in MODES:
        raise BandError("Unknown operating mode.")
    cur = str(v.get("band.mode") or "afu")
    ch: Dict[str, Any] = {"band.mode": mode}
    if mode == "pmr446":
        if str(v.get("modem.preset") or "") not in ADF7021_PRESETS:
            raise BandError("PMR446 only with a hotspot board (MMDVM_HS/ZUMspot) – choose it under Settings → Modem first.")
        channel = int(channel or pmr_channel(int(v.get("modem.rx_freq") or 0)) or 1)
        if not 1 <= channel <= 16:
            raise BandError("PMR446 channel 1–16.")
        f = PMR446_CHANNELS[channel - 1]
        if cur == "afu":
            ch.update({"band.afu_rx": int(v["modem.rx_freq"]), "band.afu_tx": int(v["modem.tx_freq"]),
                       "band.afu_duplex": bool(v["modem.duplex"]), "band.afu_power": int(v.get("station.power") or 0)})
        ch.update({"modem.rx_freq": f, "modem.tx_freq": f, "modem.duplex": False, "dmr.slot1": False, "station.power": 0})
    else:
        if cur != "afu" and v.get("band.afu_rx"):
            dup = bool(v.get("band.afu_duplex"))
            ch.update({"modem.rx_freq": int(v["band.afu_rx"]), "modem.tx_freq": int(v.get("band.afu_tx") or v["band.afu_rx"]),
                       "modem.duplex": dup and str(v.get("modem.preset")) in ("hs_dual", "rpt_usb", "custom"),
                       "station.power": int(v.get("band.afu_power") or 1)})
    return ch


# --------------------------------------------------------------------------- frequency plans
def _plan(pid: str, name: str, source: str, note: str, rows: Iterable[Tuple[str, int, int, str]]) -> Dict[str, Any]:
    return {"id": pid, "name": name, "builtin": True, "source": source, "note": note,
            "channels": [{"name": n, "rx": rx, "tx": tx, "cc": 1, "slot": 2, "note": t} for n, rx, tx, t in rows]}


def builtin_plans() -> List[Dict[str, Any]]:
    """Plans shipped with N8-HotSpot. AFU: hotspot-suitable frequencies after the DARC band plans (check locally!)."""
    pmr = _plan("pmr446", "PMR446 – DMR446 channels 1–16", "ECC/DEC(15)05",
                "Licence-free, simplex, at most 500 mW ERP, 12.5 kHz.",
                [(f"DMR446 K{i + 1}", f, f, "") for i, f in enumerate(PMR446_CHANNELS)])
    afu70 = _plan("afu70", "AFU 70 cm – DV simplex / hotspot (DARC)", "DARC UHF band plan 70 cm (05/2025)",
                  "Frequencies the DARC band plan names for DV simplex, gateways and manned hotspots. Check what is "
                  "used near you – the RepeaterMap import warns about repeaters on the same frequency.",
                  [("430.350 DV simplex gateway", 430_350_000, 430_350_000, "DV simplex gateways"),
                   *[(f"U{u} {mhz(430_000_000 + u * 12_500)}", 430_000_000 + u * 12_500, 430_000_000 + u * 12_500,
                      "digital, e.g. manned DV hotspots / simplex") for u in range(289, 296)],
                   *[(f"{mhz(f)} digital simplex", f, f, "digital segment, even 25 kHz steps")
                     for f in range(438_200_000, 438_525_001, 25_000)],
                   ("438.800 N8-HotSpot default", 438_800_000, 438_800_000, "default of N8-HotSpot")])
    afu2 = _plan("afu2m", "AFU 2 m – DV simplex / access point (DARC)", "DARC band plan 2 m",
                 "Only for dual-band boards (most hotspot boards are 70 cm only).",
                 [(f"{mhz(f)} DV simplex/gateway", f, f, "DV simplex, access point and gateway")
                  for f in range(144_812_500, 144_862_501, 12_500)])
    return [pmr, afu70, afu2]


def segments() -> List[Dict[str, Any]]:
    """Band segments for the overview (DARC band plans, roughly) and what the hardware does there."""
    rows = [
        ("2 m", 144_000_000, 144_794_000, "CW, SSB, beacons, all modes without gateway", "no gateway"),
        ("2 m", 144_794_000, 144_969_000, "Digital modes, APRS 144.800, DV simplex/gateway 144.8125–144.8625", "hotspot"),
        ("2 m", 144_969_000, 145_194_000, "Repeater inputs (12.5 kHz)", "repeater"),
        ("2 m", 145_206_000, 145_569_000, "FM/DV simplex without gateway", "no gateway"),
        ("2 m", 145_569_000, 145_794_000, "Repeater outputs", "repeater"),
        ("2 m", 145_800_000, 146_000_000, "Satellites – the modem refuses it", "banned"),
        ("70 cm", 430_000_000, 432_000_000, "FM/DV simplex, 430.350 DV simplex gateways, repeater inputs", "hotspot"),
        ("70 cm", 432_000_000, 433_000_000, "CW, SSB, beacons", "no gateway"),
        ("70 cm", 433_000_000, 435_000_000, "FM simplex, U289–U295 digital (manned DV hotspots)", "hotspot"),
        ("70 cm", 435_000_000, 438_000_000, "Satellites & ATV – the modem refuses it", "banned"),
        ("70 cm", 438_000_000, 440_000_000, "Digital voice, 438.200–438.525 digital, repeater outputs", "hotspot"),
        ("PMR446", 446_000_000, 446_200_000, "Licence-free: DMR446 channels 1–16, max 500 mW, simplex", "pmr446"),
        ("Freenet", 149_000_000, 149_125_000, "Licence-free, not possible with this hardware", "unsupported"),
    ]
    return [{"band": b, "from": a, "to": z, "use": u, "kind": k} for b, a, z, u, k in rows]


def allowed_channel(v: Dict[str, Any], rx: int, tx: int) -> str:
    """'' if the hotspot may use this channel in the current mode, otherwise the reason."""
    duplex = rx != tx
    trial = {**v, "modem.rx_freq": rx, "modem.tx_freq": tx, "modem.duplex": duplex}
    if duplex and not v.get("modem.duplex"):
        return "Duplex channel – the board is simplex."
    probs = check(trial)
    return probs[0] if probs else ""


# --------------------------------------------------------------------------- import: own plans (CSV) and RepeaterMap
def parse_mhz(v: Any) -> int:
    s = str(v if v is not None else "").strip().replace(",", ".").lower().replace("mhz", "").strip()
    if not s:
        return 0
    try:
        n = float(s)
    except ValueError:
        return 0
    hz = int(round(n * 1_000_000)) if n < 10_000 else int(round(n))
    return hz if 30_000_000 <= hz <= 3_000_000_000 else 0


def _split(line: str, sep: str) -> List[str]:
    out, cur, q = [], "", False
    for c in line:
        if c == '"':
            q = not q
        elif c == sep and not q:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    out.append(cur.strip())
    return out


MAX_CHANNELS = 2000


def parse_csv(text: str) -> List[Dict[str, Any]]:
    """Own frequency plan: Name;RX MHz;TX MHz;CC;TS (header optional, separator ; , or tab) or a CHIRP export
    (Name, Frequency, Duplex, Offset). RX/TX as seen by the hotspot."""
    lines = [l for l in (text or "").replace("\r", "").split("\n") if l.strip() and not l.lstrip().startswith("#")]
    if not lines:
        raise BandError("The file is empty.")
    first = lines[0]
    sep = max(";,\t", key=first.count) if any(c in first for c in ";,\t") else ";"
    head = [h.lower() for h in _split(first, sep)]
    out: List[Dict[str, Any]] = []
    chirp = "frequency" in head and "duplex" in head
    has_head = chirp or any(h in ("name", "rx", "tx", "rx mhz", "tx mhz", "kanal", "channel") for h in head)
    idx = {h: i for i, h in enumerate(head)}

    def col(row: List[str], *names: str, pos: int = -1) -> str:
        for n in names:
            if n in idx and idx[n] < len(row):
                return row[idx[n]]
        return row[pos] if has_head is False and 0 <= pos < len(row) else ""

    for line in lines[1 if has_head else 0:]:
        row = _split(line, sep)
        if chirp:
            f = parse_mhz(col(row, "frequency"))
            dup = col(row, "duplex").strip()
            try:
                off_hz = int(round(float((col(row, "offset") or "0").replace(",", ".")) * 1e6))
            except ValueError:
                off_hz = 0
            tx_radio = f + off_hz if dup == "+" else f - off_hz if dup == "-" else f
            # CHIRP describes the radio: it receives f and transmits tx_radio – the hotspot is the other way round
            rx, tx, name = tx_radio, f, col(row, "name") or mhz(f)
        else:
            name = col(row, "name", "kanal", "channel", pos=0)
            rx = parse_mhz(col(row, "rx", "rx mhz", "rx (mhz)", pos=1))
            tx = parse_mhz(col(row, "tx", "tx mhz", "tx (mhz)", pos=2)) or rx
        if not rx:
            continue
        try:
            cc = int(col(row, "cc", "colorcode", "color code", "farbcode", pos=3) or 1)
        except ValueError:
            cc = 1
        try:
            slot = int(col(row, "ts", "slot", "zeitschlitz", pos=4) or 2)
        except ValueError:
            slot = 2
        out.append({"name": (name or mhz(rx))[:40], "rx": rx, "tx": tx, "cc": max(0, min(15, cc)),
                    "slot": 1 if slot == 1 else 2, "note": ""})
        if len(out) > MAX_CHANNELS:
            raise BandError(f"At most {MAX_CHANNELS} channels per plan.")
    if not out:
        raise BandError("No channel found – expected Name;RX MHz;TX MHz;CC;TS per line.")
    return out


def locator_to_latlon(loc: str) -> Optional[Tuple[float, float]]:
    loc = (loc or "").strip().upper()
    if not re.fullmatch(r"[A-R]{2}[0-9]{2}([A-X]{2})?", loc):
        return None
    lon = (ord(loc[0]) - 65) * 20 - 180 + int(loc[2]) * 2
    lat = (ord(loc[1]) - 65) * 10 - 90 + int(loc[3])
    if len(loc) == 6:
        lon += (ord(loc[4]) - 65) * (2 / 24) + 1 / 24
        lat += (ord(loc[5]) - 65) * (1 / 24) + 1 / 48
    else:
        lon += 1
        lat += 0.5
    return round(lat, 5), round(lon, 5)


def distance_km(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(h)))


MAX_REPEATERS = 30000


def parse_repeatermap(data: Any) -> List[Dict[str, Any]]:
    """repeatermap.de (api.php: {"relais": [{call, qth, locator, mode, rx, tx, lat, lon}, …]}) or a list of such
    entries. rx/tx are the repeater's own frequencies (it transmits on tx)."""
    rows = data.get("relais") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise BandError("Not a RepeaterMap file (expected a list “relais”).")
    out: List[Dict[str, Any]] = []
    for r in rows[:MAX_REPEATERS]:
        if not isinstance(r, dict):
            continue
        tx = parse_mhz(r.get("tx") or r.get("qrg") or r.get("frequency"))
        rx = parse_mhz(r.get("rx")) or tx
        if not tx:
            continue
        lat = lon = None
        try:
            if r.get("lat") not in (None, "") and r.get("lon") not in (None, ""):
                lat, lon = float(str(r["lat"]).replace(",", ".")), float(str(r["lon"]).replace(",", "."))
        except ValueError:
            lat = lon = None
        if lat is None:
            ll = locator_to_latlon(str(r.get("locator") or ""))
            if ll:
                lat, lon = ll
        out.append({"call": str(r.get("call") or r.get("callsign") or "")[:16], "qth": str(r.get("qth") or "")[:60],
                    "locator": str(r.get("locator") or "")[:8], "mode": str(r.get("mode") or "")[:40],
                    "rx": rx, "tx": tx, "lat": lat, "lon": lon})
    if not out:
        raise BandError("No repeater with a frequency in the file.")
    return out


def conflicts(v: Dict[str, Any], repeaters: List[Dict[str, Any]], radius_km: float = 100.0,
              spacing: int = 12_500) -> List[Dict[str, Any]]:
    """Repeaters near the hotspot whose input or output is within one channel of the hotspot frequency."""
    duplex = bool(v.get("modem.duplex"))
    rx = int(v.get("modem.rx_freq") or 0)
    tx = int(v.get("modem.tx_freq") or rx) if duplex else rx
    me = (float(v.get("station.latitude") or 0), float(v.get("station.longitude") or 0))
    have_pos = bool(me[0] or me[1])
    out = []
    for r in repeaters:
        d = distance_km(me, (r["lat"], r["lon"])) if have_pos and r.get("lat") is not None else None
        if have_pos and (d is None or d > radius_km):
            continue
        hits = [w for w, f in (("output", r["tx"]), ("input", r["rx"])) for mine in {rx, tx} if abs(f - mine) < spacing]
        if hits:
            out.append({**r, "distance_km": None if d is None else round(d, 1), "hit": sorted(set(hits))})
    out.sort(key=lambda x: (x["distance_km"] is None, x["distance_km"] or 0))
    return out[:50]


def nearby(v: Dict[str, Any], repeaters: List[Dict[str, Any]], radius_km: float = 50.0, only_dmr: bool = False,
           limit: int = 200) -> List[Dict[str, Any]]:
    me = (float(v.get("station.latitude") or 0), float(v.get("station.longitude") or 0))
    have_pos = bool(me[0] or me[1])
    out = []
    for r in repeaters:
        if only_dmr and "dmr" not in r["mode"].lower():
            continue
        d = distance_km(me, (r["lat"], r["lon"])) if have_pos and r.get("lat") is not None else None
        if have_pos and (d is None or d > radius_km):
            continue
        out.append({**r, "distance_km": None if d is None else round(d, 1), "hw": in_hardware(r["tx"]) and in_hardware(r["rx"])})
    out.sort(key=lambda x: (x["distance_km"] is None, x["distance_km"] or 0, x["call"]))
    return out[:limit]
