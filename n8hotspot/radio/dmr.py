"""
DMR air interface helpers (ETSI TS 102 361-1), written from the standard for N8-Hotspot.

Everything works on 33-byte bursts (264 bits) as they come from and go to the modem:

    bits   0 ..  97  first half of the payload (info)
    bits  98 .. 107  slot type, first half (data bursts)      | voice: payload
    bits 108 .. 155  sync (48 bits) or EMB + embedded signalling
    bits 156 .. 165  slot type, second half (data bursts)     | voice: payload
    bits 166 .. 263  second half of the payload

Codes used: Golay(20,8,7) slot type, QR(16,7,6) EMB, BPTC(196,96) with Hamming(15,11,3) and
Hamming(13,9,3) for full LC / CSBK / data headers, Reed-Solomon(12,9) LC checksum, BPTC with
Hamming(16,11,4) plus 5-bit checksum for the embedded LC, Golay(24,12)/(23,12) of the AMBE+2
vocoder frames (BER and regeneration).

The AMBE interleave schedule (rW/rX/rY/rZ) is taken from dmr_utils3 (Mike Zingman N4IRR, GPLv3).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

FRAME_BYTES = 33
FRAME_BITS = 264

# --------------------------------------------------------------------------- sync patterns
BS_VOICE_SYNC = 0x755FD7DF75F7
BS_DATA_SYNC = 0xDFF57D75DF5D
MS_VOICE_SYNC = 0x7F7D5DD57DFD
MS_DATA_SYNC = 0xD5D7F77FD757

# data types (slot type)
DT_PI_HEADER = 0x00
DT_VOICE_LC_HEADER = 0x01
DT_TERMINATOR_WITH_LC = 0x02
DT_CSBK = 0x03
DT_MBC_HEADER = 0x04
DT_MBC_CONT = 0x05
DT_DATA_HEADER = 0x06
DT_RATE_12_DATA = 0x07
DT_RATE_34_DATA = 0x08
DT_IDLE = 0x09
DT_RATE_1_DATA = 0x0A
DATA_TYPE_NAMES = {0: "PI header", 1: "voice LC header", 2: "terminator", 3: "CSBK", 4: "MBC header",
                   5: "MBC continuation", 6: "data header", 7: "rate 1/2 data", 8: "rate 3/4 data", 9: "idle",
                   10: "rate 1 data"}

# FLCO (full link control opcodes)
FLCO_GROUP = 0x00
FLCO_PRIVATE = 0x03
FLCO_TALKER_ALIAS_HEADER = 0x04
FLCO_TALKER_ALIAS_BLOCK1 = 0x05
FLCO_TALKER_ALIAS_BLOCK2 = 0x06
FLCO_TALKER_ALIAS_BLOCK3 = 0x07
FLCO_GPS_INFO = 0x08

# LCSS (link control start/stop) of the EMB
LCSS_SINGLE = 0
LCSS_FIRST = 1
LCSS_LAST = 2
LCSS_CONTINUATION = 3


# --------------------------------------------------------------------------- bit helpers
def to_bits(data: bytes) -> List[int]:
    out = []
    for b in data:
        out.extend(((b >> 7) & 1, (b >> 6) & 1, (b >> 5) & 1, (b >> 4) & 1, (b >> 3) & 1, (b >> 2) & 1, (b >> 1) & 1, b & 1))
    return out


def to_bytes(bits: Sequence[int]) -> bytes:
    out = bytearray((len(bits) + 7) // 8)
    for i, b in enumerate(bits):
        if b:
            out[i >> 3] |= 0x80 >> (i & 7)
    return bytes(out)


def bits_to_int(bits: Sequence[int]) -> int:
    v = 0
    for b in bits:
        v = (v << 1) | (b & 1)
    return v


def int_to_bits(v: int, n: int) -> List[int]:
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


def popcount(v: int) -> int:
    return bin(v).count("1")


# --------------------------------------------------------------------------- generic syndrome decoder
class _LinearCode:
    """Systematic binary block code given by the parity of each data bit (MSB first).
    Codewords are integers: data << p | parity. Decoding corrects every error pattern
    up to weight ``t`` through a syndrome table."""

    def __init__(self, k: int, p: int, rows: Sequence[int], t: int):
        self.k, self.p, self.n, self.rows = k, p, k + p, list(rows)   # rows[i]: parity of data bit i (LSB = 0)
        self._enc = [self._parity_slow(d) for d in range(1 << k)] if k <= 12 else None
        self.table: Dict[int, int] = {0: 0}
        from itertools import combinations
        for w in range(1, t + 1):
            for pos in combinations(range(self.n), w):
                e = 0
                for q in pos:
                    e |= 1 << q
                s = self.syndrome(e)
                self.table.setdefault(s, e)

    def _parity_slow(self, d: int) -> int:
        p = 0
        for i in range(self.k):
            if d >> i & 1:
                p ^= self.rows[i]
        return p

    def parity(self, d: int) -> int:
        return self._enc[d] if self._enc is not None else self._parity_slow(d)

    def encode(self, d: int) -> int:
        return (d << self.p) | self.parity(d)

    def syndrome(self, cw: int) -> int:
        return self.parity(cw >> self.p) ^ (cw & ((1 << self.p) - 1))

    def decode(self, cw: int) -> Tuple[int, int, bool]:
        """-> (data, corrected bit errors, ok). ok is False if the error is not correctable."""
        s = self.syndrome(cw)
        e = self.table.get(s)
        if e is None:
            return cw >> self.p, 0, False
        return (cw ^ e) >> self.p, popcount(e), True


# Golay(20,8,7) – slot type. Parity of each of the 8 data bits (bit 0 = LSB).
GOLAY_2087 = _LinearCode(8, 12, [0x8EB, 0x93E, 0xA97, 0xDC6, 0x367, 0x6CD, 0xD99, 0x3DA], 3)
# Quadratic residue (16,7,6) – EMB
QR_1676 = _LinearCode(7, 9, [0x073, 0x0E5, 0x1C9, 0x1E2, 0x1B7, 0x11E, 0x04F], 2)


def _golay23_rows() -> List[int]:
    # cyclic Golay(23,12) with g(x) = 0xC75 (x^11+x^10+x^6+x^5+x^4+x^2+1); systematic parity of x^(i+11) mod g(x)
    g = 0xC75
    rows = []
    for i in range(12):
        r = 1 << (i + 11)
        for b in range(22, 10, -1):
            if r >> b & 1:
                r ^= g << (b - 11)
        rows.append(r)
    return rows


GOLAY_2312 = _LinearCode(12, 11, _golay23_rows(), 3)


def golay24_decode(cw: int) -> Tuple[int, int, bool]:
    """Extended Golay(24,12): 23-bit Golay plus overall parity (lowest bit)."""
    d, errs, ok = GOLAY_2312.decode(cw >> 1)
    fixed = (GOLAY_2312.encode(d) << 1)
    fixed |= popcount(fixed) & 1
    errs = popcount(fixed ^ cw)
    return d, errs, ok and errs <= 3


def golay24_encode(d: int) -> int:
    cw = GOLAY_2312.encode(d) << 1
    return cw | (popcount(cw) & 1)


# Hamming codes (data bit indices that feed each parity bit, index 0 = first transmitted data bit)
_H15113 = [(0, 1, 2, 3, 5, 7, 8), (1, 2, 3, 4, 6, 8, 9), (2, 3, 4, 5, 7, 9, 10), (0, 1, 2, 4, 6, 7, 10)]
_H1393 = [(0, 1, 3, 5, 6), (0, 1, 2, 4, 6, 7), (0, 1, 2, 3, 5, 7, 8), (0, 2, 4, 5, 8)]
_H16114 = [(0, 1, 2, 3, 5, 7, 8), (1, 2, 3, 4, 6, 8, 9), (2, 3, 4, 5, 7, 9, 10), (0, 1, 2, 4, 6, 7, 10),
           (0, 2, 5, 6, 8, 9, 10)]


def _hamming_parity(data: Sequence[int], spec) -> List[int]:
    return [sum(data[i] for i in idx) & 1 for idx in spec]


def _hamming_fix(bits: List[int], k: int, spec) -> Tuple[int, bool]:
    """Correct one error in place (data k bits + parity). -> (errors corrected, ok)."""
    p = _hamming_parity(bits[:k], spec)
    syn = tuple(a ^ b for a, b in zip(p, bits[k:k + len(spec)]))
    if not any(syn):
        return 0, True
    for pos in range(k + len(spec)):          # single error: which position gives this syndrome
        if pos < k:
            col = tuple(1 if pos in idx else 0 for idx in spec)
        else:
            col = tuple(1 if j == pos - k else 0 for j in range(len(spec)))
        if col == syn:
            bits[pos] ^= 1
            return 1, True
    return 0, False


# --------------------------------------------------------------------------- BPTC(196,96)
_INTERLEAVE_181 = [(i * 181) % 196 for i in range(196)]


def _hamming_locate(bits: Sequence[int], k: int, spec) -> Optional[int]:
    """None = codeword valid, position of a single error, or -1 if no single error explains it."""
    p = _hamming_parity(bits[:k], spec)
    syn = tuple(a ^ b for a, b in zip(p, bits[k:k + len(spec)]))
    if not any(syn):
        return None
    return _SYNDROME_POS[id(spec)].get(syn, -1)


def _syndrome_table(k: int, spec) -> Dict[Tuple[int, ...], int]:
    t = {}
    for pos in range(k + len(spec)):
        if pos < k:
            t[tuple(1 if pos in idx else 0 for idx in spec)] = pos
        else:
            t[tuple(1 if j == pos - k else 0 for j in range(len(spec)))] = pos
    return t


_SYNDROME_POS = {id(_H15113): _syndrome_table(11, _H15113), id(_H1393): _syndrome_table(9, _H1393),
                 id(_H16114): _syndrome_table(11, _H16114)}


def bptc_decode(frame: bytes) -> Tuple[bytes, int, bool]:
    """96 payload bits (12 bytes) of a data burst. -> (data, corrected errors, ok).

    Iterative product-code decoding that avoids the miscorrections of a plain "columns, then
    rows" decoder when two errors share a line.
    ``ok`` means all nine data rows are valid Hamming(15,11) words; the RS(12,9) or CRC check of
    the caller has the final say.
    """
    bits = to_bits(frame)
    raw = bits[0:98] + bits[166:264]
    m = [raw[_INTERLEAVE_181[i]] for i in range(196)]   # deinterleaved: m[1 + r*15 + c]

    def row(r):
        return m[1 + r * 15: 1 + r * 15 + 15]

    def col(c):
        return [m[1 + c + r * 15] for r in range(13)]

    def row_pos(r):
        return _hamming_locate(row(r), 11, _H15113) if r < 9 else -1

    def col_pos(c):
        return _hamming_locate(col(c), 9, _H1393)

    def fix_rows(mutual: bool) -> int:
        n = 0
        for r in range(9):
            pos = row_pos(r)
            if pos is None or pos < 0:
                continue
            cp = col_pos(pos)
            if (cp == r) if mutual else (cp is not None):
                m[1 + r * 15 + pos] ^= 1
                n += 1
        return n

    def fix_cols(mutual: bool, parity_rows: bool = False) -> int:
        n = 0
        for c in range(15):
            pos = col_pos(c)
            if pos is None or pos < 0:
                continue
            if parity_rows:
                ok_ = pos >= 9            # data rows are all valid: the error sits in a column parity bit
            elif pos >= 9:
                continue
            else:
                rp = row_pos(pos)
                ok_ = (rp == c) if mutual else (rp is not None)
            if ok_:
                m[1 + c + pos * 15] ^= 1
                n += 1
        return n

    # Cheapest safe step first: bits where row and column agree, then columns into bad rows (a
    # column has 13 bits and covers the parity rows too), rows into bad columns only as last resort.
    errs = 0
    for _ in range(12):
        n = fix_rows(True) + fix_cols(True)
        if not n:
            n = fix_cols(False)
        if not n:
            n = fix_rows(False)
        if not n and all(row_pos(r) is None for r in range(9)):
            n = fix_cols(False, parity_rows=True)
        if not n:
            break
        errs += n
    ok = all(_hamming_locate(row(r), 11, _H15113) is None for r in range(9))
    data = m[4:12] + [b for r in range(1, 9) for b in m[1 + r * 15: 1 + r * 15 + 11]]
    return to_bytes(data), errs, ok


def bptc_encode(data: bytes, frame: bytes) -> bytes:
    """Put 12 bytes into the payload of a data burst (sync and slot type of ``frame`` stay)."""
    d = to_bits(data)
    assert len(d) == 96
    m = [0] * 196
    m[4:12] = d[0:8]
    for r in range(1, 9):
        m[1 + r * 15: 1 + r * 15 + 11] = d[8 + (r - 1) * 11: 8 + r * 11]
    for r in range(9):
        row = m[1 + r * 15: 1 + r * 15 + 11]
        m[1 + r * 15 + 11: 1 + r * 15 + 15] = _hamming_parity(row, _H15113)
    for c in range(15):
        col = [m[1 + c + r * 15] for r in range(9)]
        for j, p in enumerate(_hamming_parity(col, _H1393)):
            m[1 + c + (9 + j) * 15] = p
    raw = [0] * 196
    for i in range(196):
        raw[_INTERLEAVE_181[i]] = m[i]
    bits = to_bits(frame)
    bits[0:98] = raw[0:98]
    bits[166:264] = raw[98:196]
    return to_bytes(bits)


# --------------------------------------------------------------------------- Reed-Solomon(12,9) over GF(256)
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator() -> List[int]:
    g = [1]
    for i in range(1, 4):                 # roots alpha^1 .. alpha^3
        root = _GF_EXP[i]
        ng = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            ng[j] ^= c
            ng[j + 1] ^= _gf_mul(c, root)
        g = ng
    return g                              # [1, g2, g1, g0]


_RS_G = _rs_generator()

RS_MASK_HEADER = 0x96
RS_MASK_TERMINATOR = 0x99


def rs129_parity(data: bytes) -> bytes:
    reg = [0, 0, 0]
    for b in data[:9]:
        fb = b ^ reg[0]
        reg = [reg[1] ^ _gf_mul(fb, _RS_G[1]), reg[2] ^ _gf_mul(fb, _RS_G[2]), _gf_mul(fb, _RS_G[3])]
    return bytes(reg)


def lc_checksum(lc: bytes, mask: int) -> bytes:
    return bytes(p ^ mask for p in rs129_parity(lc))


# --------------------------------------------------------------------------- slot type, EMB, sync
def get_sync(frame: bytes) -> int:
    return int.from_bytes(frame[13:20], "big") >> 4 & 0xFFFFFFFFFFFF


def set_sync(frame: bytes, sync: int) -> bytes:
    f = bytearray(frame)
    v = int.from_bytes(f[13:20], "big")
    v = (v & ~(0xFFFFFFFFFFFF << 4)) | (sync << 4)
    f[13:20] = v.to_bytes(7, "big")
    return bytes(f)


def classify_sync(frame: bytes, max_errs: int = 4) -> Optional[Tuple[str, str, int]]:
    """-> ("voice"|"data", "bs"|"ms", bit errors) or None."""
    s = get_sync(frame)
    best = None
    for kind, src, pat in (("voice", "bs", BS_VOICE_SYNC), ("data", "bs", BS_DATA_SYNC),
                           ("voice", "ms", MS_VOICE_SYNC), ("data", "ms", MS_DATA_SYNC)):
        e = popcount(s ^ pat)
        if e <= max_errs and (best is None or e < best[2]):
            best = (kind, src, e)
    return best


def _slot_type_bits(frame: bytes) -> int:
    b = to_bits(frame)
    return bits_to_int(b[98:108] + b[156:166])


def decode_slot_type(frame: bytes) -> Tuple[int, int, int, bool]:
    """-> (color code, data type, corrected errors, ok)."""
    d, errs, ok = GOLAY_2087.decode(_slot_type_bits(frame))
    return d >> 4, d & 0x0F, errs, ok


def encode_slot_type(frame: bytes, cc: int, dt: int) -> bytes:
    cw = GOLAY_2087.encode(((cc & 0x0F) << 4) | (dt & 0x0F))
    bits = to_bits(frame)
    sb = int_to_bits(cw, 20)
    bits[98:108] = sb[0:10]
    bits[156:166] = sb[10:20]
    return to_bytes(bits)


def decode_emb(frame: bytes) -> Tuple[int, int, int, int, bool]:
    """EMB of voice bursts B-F -> (color code, PI, LCSS, errors, ok)."""
    b = to_bits(frame)
    cw = bits_to_int(b[108:116] + b[148:156])
    d, errs, ok = QR_1676.decode(cw)
    return d >> 3, (d >> 2) & 1, d & 3, errs, ok


def encode_emb(frame: bytes, cc: int, pi: int, lcss: int) -> bytes:
    cw = QR_1676.encode(((cc & 0x0F) << 3) | ((pi & 1) << 2) | (lcss & 3))
    bits = to_bits(frame)
    eb = int_to_bits(cw, 16)
    bits[108:116] = eb[0:8]
    bits[148:156] = eb[8:16]
    return to_bytes(bits)


def get_embedded(frame: bytes) -> List[int]:
    return to_bits(frame)[116:148]


def set_embedded(frame: bytes, frag: Sequence[int]) -> bytes:
    bits = to_bits(frame)
    bits[116:148] = list(frag)
    return to_bytes(bits)


# --------------------------------------------------------------------------- link control
class LC:
    """Full link control (9 bytes): PF, FLCO, FID, service options, destination, source."""

    __slots__ = ("pf", "res", "flco", "fid", "options", "dst", "src", "raw")

    def __init__(self, flco: int = FLCO_GROUP, dst: int = 0, src: int = 0, fid: int = 0, options: int = 0,
                 pf: int = 0, raw: Optional[bytes] = None, res: int = 0):
        self.pf, self.flco, self.fid, self.options, self.dst, self.src = pf, flco, fid, options, dst, src
        self.res = res                    # reserved bit after PF, passed through unchanged
        self.raw = raw

    @property
    def group(self) -> bool:
        return self.flco == FLCO_GROUP

    @classmethod
    def from_bytes(cls, b: bytes) -> "LC":
        return cls(flco=b[0] & 0x3F, pf=b[0] >> 7, res=(b[0] >> 6) & 1, fid=b[1], options=b[2], dst=int.from_bytes(b[3:6], "big"),
                   src=int.from_bytes(b[6:9], "big"), raw=bytes(b[:9]))

    def to_bytes(self) -> bytes:
        if self.raw is not None and self.flco not in (FLCO_GROUP, FLCO_PRIVATE):
            return self.raw
        return bytes([(self.pf << 7) | ((self.res & 1) << 6) | (self.flco & 0x3F), self.fid & 0xFF, self.options & 0xFF]) + \
            (self.dst & 0xFFFFFF).to_bytes(3, "big") + (self.src & 0xFFFFFF).to_bytes(3, "big")

    def __repr__(self) -> str:
        return f"LC(flco={self.flco}, src={self.src}, dst={self.dst}, fid={self.fid}, opt={self.options:#x})"


def decode_full_lc(frame: bytes, data_type: int) -> Optional[LC]:
    """LC of a voice LC header or terminator with LC (RS(12,9) checked)."""
    data, _errs, ok = bptc_decode(frame)
    mask = RS_MASK_HEADER if data_type == DT_VOICE_LC_HEADER else RS_MASK_TERMINATOR
    if lc_checksum(data[:9], mask) != data[9:12]:
        return None
    return LC.from_bytes(data[:9])


def encode_full_lc(frame: bytes, lc: LC, data_type: int) -> bytes:
    raw = lc.to_bytes()
    mask = RS_MASK_HEADER if data_type == DT_VOICE_LC_HEADER else RS_MASK_TERMINATOR
    return bptc_encode(raw + lc_checksum(raw, mask), frame)


def crc_ccitt(data: bytes, init: int = 0x0000) -> int:
    crc = init
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def data_header_ids(frame: bytes) -> Optional[Tuple[int, int, bool]]:
    """Data header (DT 6): -> (src, dst, group) or None if the CRC (mask 0xCCCC) fails."""
    data, _e, _ok = bptc_decode(frame)
    crc = crc_ccitt(data[:10]) ^ 0xCCCC
    if crc != int.from_bytes(data[10:12], "big"):
        return None
    group = bool(data[0] & 0x80)
    return int.from_bytes(data[5:8], "big"), int.from_bytes(data[2:5], "big"), group


def csbk_ids(frame: bytes) -> Optional[Tuple[int, int, int]]:
    """CSBK (DT 3): -> (opcode, src, dst) if the CRC (mask 0xA5A5) is right."""
    data, _e, _ok = bptc_decode(frame)
    crc = crc_ccitt(data[:10]) ^ 0xA5A5
    if crc != int.from_bytes(data[10:12], "big"):
        return None
    return data[0] & 0x3F, int.from_bytes(data[7:10], "big"), int.from_bytes(data[4:7], "big")


# --------------------------------------------------------------------------- embedded LC (voice bursts B-E)
def _emb_matrix(lc: bytes) -> List[List[int]]:
    bits = to_bits(lc[:9])
    cs = int_to_bits(sum(lc[:9]) % 31, 5)
    rows: List[List[int]] = []
    pos = 0
    for r in range(7):
        n = 11 if r < 2 else 10
        row = bits[pos:pos + n]
        pos += n
        if r >= 2:
            row = row + [cs[r - 2]]
        rows.append(row + _hamming_parity(row, _H16114))
    rows.append([sum(rows[r][c] for r in range(7)) & 1 for c in range(16)])
    return rows


def encode_embedded_lc(lc: LC) -> List[List[int]]:
    """Four 32-bit fragments for bursts B, C, D, E."""
    m = _emb_matrix(lc.to_bytes())
    stream = [m[r][c] for c in range(16) for r in range(8)]
    return [stream[i * 32:(i + 1) * 32] for i in range(4)]


def decode_embedded_lc(frags: Sequence[Sequence[int]]) -> Optional[LC]:
    stream = [b for f in frags for b in f]
    if len(stream) != 128:
        return None
    m = [[stream[c * 8 + r] for c in range(16)] for r in range(8)]
    for r in range(7):
        row = m[r]
        _e, ok = _hamming_fix(row, 11, _H16114)
        if not ok:
            return None
    for c in range(16):
        if sum(m[r][c] for r in range(8)) & 1:
            return None
    bits: List[int] = []
    cs: List[int] = []
    for r in range(7):
        if r < 2:
            bits += m[r][:11]
        else:
            bits += m[r][:10]
            cs.append(m[r][10])
    lc = to_bytes(bits)
    if sum(lc) % 31 != bits_to_int(cs):
        return None
    return LC.from_bytes(lc)


class EmbeddedCollector:
    """Assembles the embedded LC of a voice superframe from the LCSS sequence first, cont, cont, last."""

    def __init__(self):
        self.frags: List[List[int]] = []

    def reset(self) -> None:
        self.frags = []

    def add(self, lcss: int, frag: List[int]) -> Optional[LC]:
        if lcss == LCSS_FIRST:
            self.frags = [frag]
        elif lcss == LCSS_CONTINUATION and 1 <= len(self.frags) < 3:
            self.frags.append(frag)
        elif lcss == LCSS_LAST and len(self.frags) == 3:
            self.frags.append(frag)
            lc = decode_embedded_lc(self.frags)
            self.frags = []
            return lc
        else:
            self.frags = []
        return None


# --------------------------------------------------------------------------- GPS info LC (FLCO 8) and talker alias
def decode_gps_lc(lc: LC) -> Optional[Dict[str, float]]:
    """ETSI TS 102 361-2 7.2.16 GPS info: position error, longitude (25 bit), latitude (24 bit)."""
    if lc.flco != FLCO_GPS_INFO or lc.raw is None:
        return None
    v = int.from_bytes(lc.raw[2:9], "big")       # 56 bits: 4 reserved, 3 pos error, 25 lon, 24 lat
    pos_err = (v >> 49) & 0x7
    lon_raw = (v >> 24) & 0x1FFFFFF
    lat_raw = v & 0xFFFFFF
    if lon_raw & 0x1000000:
        lon_raw -= 1 << 25
    if lat_raw & 0x800000:
        lat_raw -= 1 << 24
    lon = lon_raw * 360.0 / (1 << 25)
    lat = lat_raw * 180.0 / (1 << 24)
    if pos_err == 7 or not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        return None
    return {"lat": round(lat, 6), "lon": round(lon, 6), "error_m": [2, 20, 200, 2000, 20000, 200000, 2000000, -1][pos_err]}


def encode_gps_lc(lat: float, lon: float, pos_err: int = 1) -> LC:
    lon_raw = int(round(lon * (1 << 25) / 360.0)) & 0x1FFFFFF
    lat_raw = int(round(lat * (1 << 24) / 180.0)) & 0xFFFFFF
    v = ((pos_err & 7) << 49) | (lon_raw << 24) | lat_raw
    raw = bytes([FLCO_GPS_INFO, 0]) + v.to_bytes(7, "big")
    return LC.from_bytes(raw)


class TalkerAlias:
    """Talker alias header + blocks 1-3 (FLCO 4-7), 7 bit, ISO 8 bit or UTF-8/UTF-16."""

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        self.fmt = None
        self.length = 0
        self.parts: Dict[int, bytes] = {}

    def add(self, lc: LC) -> Optional[str]:
        if lc.raw is None or not FLCO_TALKER_ALIAS_HEADER <= lc.flco <= FLCO_TALKER_ALIAS_BLOCK3:
            return None
        raw = lc.raw
        if lc.flco == FLCO_TALKER_ALIAS_HEADER:
            self.fmt = raw[2] >> 6
            self.length = (raw[2] >> 1) & 0x1F
            if self.fmt == 0:          # 7 bit: one bit of the header byte belongs to the text
                bits = [raw[2] & 1] + to_bits(raw[3:9])
                self.parts[0] = bytes(bits_to_int(bits[i:i + 7]) for i in range(0, 49, 7))
            else:
                self.parts[0] = raw[3:9]
        else:
            n = lc.flco - FLCO_TALKER_ALIAS_HEADER
            if self.fmt == 0:
                bits = to_bits(raw[2:9])
                self.parts[n] = bytes(bits_to_int(bits[i:i + 7]) for i in range(0, 56, 7))
            else:
                self.parts[n] = raw[2:9]
        return self.text()

    def text(self) -> Optional[str]:
        if self.fmt is None or 0 not in self.parts:
            return None
        data = b"".join(self.parts[i] for i in range(4) if i in self.parts)
        if self.fmt == 3:
            s = data.decode("utf-16-be", "ignore")
        elif self.fmt == 2:
            s = data.decode("utf-8", "ignore")
        else:
            s = data.decode("latin-1", "ignore")
        s = "".join(ch for ch in s[:self.length or None] if ch.isprintable()).strip()
        return s or None


# --------------------------------------------------------------------------- AMBE+2 vocoder frames
_RW = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 2, 0, 2, 0, 2, 0, 2, 0, 2, 0, 2, 0, 2]
_RX = [23, 10, 22, 9, 21, 8, 20, 7, 19, 6, 18, 5, 17, 4, 16, 3, 15, 2, 14, 1, 13, 0, 12, 10, 11, 9, 10, 8, 9, 7,
       8, 6, 7, 5, 6, 4]
_RY = [0, 2, 0, 2, 0, 2, 0, 2, 0, 3, 0, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3]
_RZ = [5, 3, 4, 2, 3, 1, 2, 0, 1, 13, 0, 12, 22, 11, 21, 10, 20, 9, 19, 8, 18, 7, 17, 6, 16, 5, 15, 4, 14, 3,
       13, 2, 12, 1, 11, 0]

AMBE_SILENCE = bytes.fromhex("B9E881526173002A6B")
BITS_PER_VOICE_BURST = 141          # FEC protected bits of the three AMBE frames (3 x (24 + 23))


def _deinterleave(b72: Sequence[int]) -> List[List[int]]:
    fr = [[0] * 24 for _ in range(4)]
    for i in range(36):
        fr[_RW[i]][_RX[i]] = b72[2 * i]
        fr[_RY[i]][_RZ[i]] = b72[2 * i + 1]
    return fr


def _interleave(fr: List[List[int]]) -> List[int]:
    out = []
    for i in range(36):
        out.append(fr[_RW[i]][_RX[i]])
        out.append(fr[_RY[i]][_RZ[i]])
    return out


def _prng(seed12: int) -> List[int]:
    pr = [16 * seed12]
    for _ in range(23):
        pr.append((173 * pr[-1] + 13849) % 65536)
    return [p // 32768 for p in pr]


def _ambe_fix(b72: List[int]) -> Tuple[List[int], int]:
    """Correct one 72-bit AMBE frame in place. -> (bits, corrected errors)."""
    fr = _deinterleave(b72)
    c0 = bits_to_int([fr[0][i] for i in range(23, -1, -1)])
    d0, e0, _ok0 = golay24_decode(c0)
    c0_fixed = golay24_encode(d0)
    fr[0] = [(c0_fixed >> i) & 1 for i in range(24)]
    pr = _prng(d0)
    c1 = [fr[1][j] ^ pr[23 - j] for j in range(23)]       # j = 22 .. 0 uses pr[1] .. pr[23]
    v1 = bits_to_int([c1[i] for i in range(22, -1, -1)])
    d1, e1, _ok1 = GOLAY_2312.decode(v1)
    c1_fixed = GOLAY_2312.encode(d1)
    fr[1] = [((c1_fixed >> j) & 1) ^ pr[23 - j] for j in range(23)] + [fr[1][23]]
    return _interleave(fr), e0 + e1


def ambe_frames(frame: bytes) -> List[List[int]]:
    b = to_bits(frame)
    return [b[0:72], b[72:108] + b[156:192], b[192:264]]


def voice_fec(frame: bytes) -> Tuple[bytes, int]:
    """Correct the three AMBE frames of a voice burst. -> (regenerated burst, bit errors of 141)."""
    b = to_bits(frame)
    errs = 0
    f1, e = _ambe_fix(b[0:72]); errs += e
    f2, e = _ambe_fix(b[72:108] + b[156:192]); errs += e
    f3, e = _ambe_fix(b[192:264]); errs += e
    b[0:72] = f1
    b[72:108] = f2[:36]
    b[156:192] = f2[36:]
    b[192:264] = f3
    return to_bytes(b), errs


def silence_burst(frame: Optional[bytes] = None) -> bytes:
    """A voice burst with three AMBE silence frames (centre 48 bits taken from ``frame``)."""
    sb = to_bits(AMBE_SILENCE)
    b = to_bits(frame or bytes(33))
    b[0:72] = sb
    b[72:108] = sb[:36]
    b[156:192] = sb[36:]
    b[192:264] = sb
    return to_bytes(b)
