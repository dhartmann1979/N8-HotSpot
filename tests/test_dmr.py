# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the clean-room DMR library (n8hotspot.radio.dmr).

Self-contained tests run always. Where dmr_utils3 (GPLv3) is installed it is used as an independent
oracle; those tests are skipped otherwise (it is not a runtime dependency).
"""
import random

import pytest

from n8hotspot.radio import dmr

RNG = random.Random(20261129)

# known good voice LC header from dmr_utils3/bptc.py (validation vector)
VOICE_HEADER = bytes.fromhex("2b6004101f842dd00df07d41046dff57d75df5de30152e2070b20f803f88c695e2")
VOICE_HEADER_LC = bytes.fromhex("00102000" "0c302f9b" "e5")


def flip(frame: bytes, positions) -> bytes:
    b = bytearray(frame)
    for p in positions:
        b[p // 8] ^= 0x80 >> (p % 8)
    return bytes(b)


def info_positions():
    return list(range(0, 98)) + list(range(166, 264))


# --------------------------------------------------------------------------- self-contained
def test_bits_roundtrip():
    data = bytes(RNG.randrange(256) for _ in range(33))
    assert dmr.to_bytes(dmr.to_bits(data)) == data
    assert dmr.bits_to_int(dmr.int_to_bits(0x12A59, 20)) == 0x12A59


def test_golay2087_known_and_correction():
    assert dmr.GOLAY_2087.encode(0x12) == 0x12A59
    for d in range(256):
        cw = dmr.GOLAY_2087.encode(d)
        for _ in range(5):
            n = RNG.randint(0, 3)
            err = 0
            for p in RNG.sample(range(20), n):
                err |= 1 << p
            out, errs, ok = dmr.GOLAY_2087.decode(cw ^ err)
            assert ok and out == d and errs == n


def test_qr1676_correction():
    for d in range(128):
        cw = dmr.QR_1676.encode(d)
        for n in (0, 1, 2):
            err = 0
            for p in RNG.sample(range(16), n):
                err |= 1 << p
            out, errs, ok = dmr.QR_1676.decode(cw ^ err)
            assert ok and out == d and errs == n


def test_golay24_correction():
    for d in RNG.sample(range(4096), 300):
        cw = dmr.golay24_encode(d)
        n = RNG.randint(0, 3)
        err = 0
        for p in RNG.sample(range(24), n):
            err |= 1 << p
        out, errs, _ok = dmr.golay24_decode(cw ^ err)
        assert out == d and errs == n


def test_validation_vector_decodes():
    data, errs, ok = dmr.bptc_decode(VOICE_HEADER)
    assert ok and errs == 0
    assert data[:9] == VOICE_HEADER_LC
    lc = dmr.decode_full_lc(VOICE_HEADER, dmr.DT_VOICE_LC_HEADER)
    assert lc is not None and lc.group and lc.dst == 3120 and lc.src == 3120101
    cc, dt, e, ok = dmr.decode_slot_type(VOICE_HEADER)
    assert ok and dt == dmr.DT_VOICE_LC_HEADER and e == 0
    assert dmr.classify_sync(VOICE_HEADER)[:2] == ("data", "bs")


def test_bptc_roundtrip_and_reencode():
    lc = dmr.decode_full_lc(VOICE_HEADER, dmr.DT_VOICE_LC_HEADER)
    assert dmr.encode_full_lc(VOICE_HEADER, lc, dmr.DT_VOICE_LC_HEADER) == VOICE_HEADER


def test_bptc_corrects_scattered_errors():
    # every pattern of up to two bit errors is corrected
    for _ in range(300):
        pos = RNG.sample(info_positions(), RNG.randint(1, 2))
        data, errs, ok = dmr.bptc_decode(flip(VOICE_HEADER, pos))
        assert ok and data[:9] == VOICE_HEADER_LC and errs <= len(pos)   # bit 0 of the matrix is unused
    # three and four errors: nearly always (a plain columns-then-rows decoder fails ~2-4 %)
    for n, limit in ((3, 3), (4, 12)):
        fails = 0
        for _ in range(500):
            data, _e, _ok = dmr.bptc_decode(flip(VOICE_HEADER, RNG.sample(info_positions(), n)))
            fails += data[:9] != VOICE_HEADER_LC
        assert fails <= limit, (n, fails)


def test_bptc_random_payloads():
    base = bytes(33)
    for _ in range(50):
        payload = bytes(RNG.randrange(256) for _ in range(12))
        f = dmr.bptc_encode(payload, base)
        assert dmr.bptc_decode(f)[0] == payload


def test_terminator_mask_differs():
    lc = dmr.LC(dst=262, src=2620001)
    h = dmr.encode_full_lc(bytes(33), lc, dmr.DT_VOICE_LC_HEADER)
    t = dmr.encode_full_lc(bytes(33), lc, dmr.DT_TERMINATOR_WITH_LC)
    assert h != t
    assert dmr.decode_full_lc(t, dmr.DT_TERMINATOR_WITH_LC).dst == 262
    assert dmr.decode_full_lc(t, dmr.DT_VOICE_LC_HEADER) is None


def test_slot_type_and_emb_roundtrip():
    f = bytes(33)
    for cc in range(16):
        for dt in range(16):
            g = dmr.encode_slot_type(f, cc, dt)
            assert dmr.decode_slot_type(g)[:2] == (cc, dt)
        for pi in (0, 1):
            for lcss in range(4):
                g = dmr.encode_emb(f, cc, pi, lcss)
                assert dmr.decode_emb(g)[:3] == (cc, pi, lcss)


def test_sync_patterns():
    f = bytes(33)
    for pat, kind in ((dmr.BS_VOICE_SYNC, ("voice", "bs")), (dmr.BS_DATA_SYNC, ("data", "bs")),
                      (dmr.MS_VOICE_SYNC, ("voice", "ms")), (dmr.MS_DATA_SYNC, ("data", "ms"))):
        g = dmr.set_sync(f, pat)
        assert dmr.get_sync(g) == pat
        assert dmr.classify_sync(g)[:2] == kind
        g = flip(g, [110, 120, 130])
        assert dmr.classify_sync(g)[:2] == kind
    assert dmr.classify_sync(bytes(33)) is None


def test_embedded_lc_roundtrip_and_collector():
    lc = dmr.LC(dst=91, src=2629999, options=0x20)
    frags = dmr.encode_embedded_lc(lc)
    assert len(frags) == 4 and all(len(x) == 32 for x in frags)
    got = dmr.decode_embedded_lc(frags)
    assert (got.dst, got.src, got.options) == (91, 2629999, 0x20)
    col = dmr.EmbeddedCollector()
    seq = [dmr.LCSS_FIRST, dmr.LCSS_CONTINUATION, dmr.LCSS_CONTINUATION, dmr.LCSS_LAST]
    out = None
    for lcss, fr in zip(seq, frags):
        out = col.add(lcss, fr)
    assert out is not None and out.src == 2629999
    # a missing fragment must not produce a result
    col.reset()
    assert col.add(dmr.LCSS_FIRST, frags[0]) is None
    assert col.add(dmr.LCSS_LAST, frags[3]) is None


def test_embedded_lc_single_bit_error_corrected():
    lc = dmr.LC(dst=9, src=123456)
    frags = [list(x) for x in dmr.encode_embedded_lc(lc)]
    frags[1][5] ^= 1
    # column parity no longer matches -> rejected unless corrected by row Hamming first
    got = dmr.decode_embedded_lc(frags)
    assert got is not None and got.src == 123456


def test_gps_lc_roundtrip():
    lc = dmr.encode_gps_lc(52.520008, 13.404954)
    pos = dmr.decode_gps_lc(dmr.LC.from_bytes(lc.to_bytes()))
    assert abs(pos["lat"] - 52.520008) < 1e-4 and abs(pos["lon"] - 13.404954) < 1e-4
    lc = dmr.encode_gps_lc(-33.8688, -151.2093)
    pos = dmr.decode_gps_lc(lc)
    assert abs(pos["lat"] + 33.8688) < 1e-4 and abs(pos["lon"] + 151.2093) < 1e-4


def _ta_lcs(text: str):
    """Build talker alias LCs in 8 bit format (fmt 1) the way radios send them."""
    data = text.encode("latin-1").ljust(27, b"\0")
    out = [dmr.LC.from_bytes(bytes([dmr.FLCO_TALKER_ALIAS_HEADER, 0, (1 << 6) | (len(text) << 1)]) + data[0:6])]
    for i in range(3):
        out.append(dmr.LC.from_bytes(bytes([dmr.FLCO_TALKER_ALIAS_BLOCK1 + i, 0]) + data[6 + 7 * i: 13 + 7 * i]))
    return out


def test_talker_alias():
    ta = dmr.TalkerAlias()
    text = None
    for lc in _ta_lcs("DL1ABC Daniel"):
        text = ta.add(lc)
    assert text == "DL1ABC Daniel"


def test_ambe_silence_and_ber():
    f = dmr.silence_burst()
    regen, errs = dmr.voice_fec(f)
    assert errs == 0 and regen == f
    # errors in the Golay protected bits (C0, C1) are counted and removed
    b = dmr.to_bits(f)
    for sl, (word, bit) in ((slice(0, 72), (0, 5)), (slice(192, 264), (1, 7))):
        fr = dmr._deinterleave(b[sl])
        fr[word][bit] ^= 1
        b[sl] = dmr._interleave(fr)
    regen, errs = dmr.voice_fec(dmr.to_bytes(b))
    assert errs == 2 and regen == f


def test_ambe_random_errors():
    f = dmr.silence_burst()
    for _ in range(30):
        # one error per Golay(24,12) codeword is always correctable
        b = dmr.to_bits(f)
        fr = dmr._deinterleave(b[0:72])
        fr[0][RNG.randrange(24)] ^= 1
        b[0:72] = dmr._interleave(fr)
        regen, errs = dmr.voice_fec(dmr.to_bytes(b))
        assert errs == 1 and regen == f


# --------------------------------------------------------------------------- dmr_utils3 as oracle
du = pytest.importorskip("dmr_utils3", reason="dmr_utils3 not installed (optional test oracle)")


def test_oracle_golay2087():
    from dmr_utils3 import golay
    for d in range(256):
        # (only the encoder: dmr_utils3's syndrome loop does not terminate for some inputs)
        assert golay.encode_2087(chr(d)) == dmr.GOLAY_2087.encode(d)


def test_oracle_qr1676():
    from dmr_utils3 import qr
    for d in range(128):
        ref = qr.encode([d << 1, 0])
        assert (ref[0] << 8 | ref[1]) == dmr.QR_1676.encode(d)


def test_oracle_rs129():
    from dmr_utils3 import rs129
    for _ in range(200):
        msg = bytes(RNG.randrange(256) for _ in range(9))
        assert rs129.lc_header_encode(msg) == dmr.lc_checksum(msg, dmr.RS_MASK_HEADER)
        assert rs129.lc_terminator_encode(msg) == dmr.lc_checksum(msg, dmr.RS_MASK_TERMINATOR)


def test_oracle_bptc_encode():
    from dmr_utils3 import bptc
    for _ in range(50):
        msg = bytes(RNG.randrange(256) for _ in range(9))
        ref = bptc.encode_header_lc(msg)          # 196 bits
        ours = dmr.to_bits(dmr.encode_full_lc(bytes(33), dmr.LC.from_bytes(msg), dmr.DT_VOICE_LC_HEADER))
        assert list(ref) == ours[0:98] + ours[166:264]
        ref = bptc.encode_terminator_lc(msg)
        ours = dmr.to_bits(dmr.encode_full_lc(bytes(33), dmr.LC.from_bytes(msg), dmr.DT_TERMINATOR_WITH_LC))
        assert list(ref) == ours[0:98] + ours[166:264]


def test_oracle_embedded_lc():
    from dmr_utils3 import bptc
    for _ in range(50):
        msg = bytes(RNG.randrange(256) for _ in range(9))
        ref = bptc.encode_emblc(msg)              # dict 1..4 -> 32-bit bitarrays (B..E)
        ours = dmr.encode_embedded_lc(dmr.LC.from_bytes(msg))
        for i in range(4):
            r = list(ref[i + 1])
            o = list(ours[i])
            if i == 2:
                # dmr_utils3 copies _binlc[24] where _binlc[25] belongs (fragment D, bit 9): skip that bit
                r[9] = o[9]
            assert r == o


def test_oracle_ambe_49_to_72():
    """dmr_utils3 builds 72-bit frames from 49 vocoder bits; ours must see them as error free."""
    from dmr_utils3 import ambe_utils
    from bitarray import bitarray
    for _ in range(100):
        a49 = bitarray([RNG.randrange(2) for _ in range(49)])
        a72 = dmr.to_bits(bytes(ambe_utils.convert49BitTo72BitAMBE(a49)))
        fixed, errs = dmr._ambe_fix(list(a72))
        assert errs == 0 and fixed == a72
        bad = list(a72)
        bad[RNG.randrange(72)] ^= 1
        fixed, errs = dmr._ambe_fix(bad)
        # an error in the unprotected C2/C3 bits cannot be seen, all others are corrected
        assert errs in (0, 1)
        if errs:
            assert fixed == a72
