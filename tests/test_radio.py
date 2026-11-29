# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end tests of the radio service against the modem and master simulators (no hardware)."""
import asyncio
import json
import time

import pytest

from n8hotspot.radio import aprs, calibrate, dmr, gps
from n8hotspot.radio import protocol as P
from n8hotspot.radio.homebrew import DMRD, FT_DATA_SYNC, FT_VOICE, FT_VOICE_SYNC, build_config
from n8hotspot.radio.ipc import IPCClient
from n8hotspot.radio.service import RadioService
from n8hotspot.radio.sim import MasterSim, ModemSim, voice_call


def config(port: str, master_port: int, **over):
    c = {
        "station": {"callsign": "DL1ABC", "dmr_id": 2629999, "hotspot_id": 262999901, "latitude": 52.5,
                    "longitude": 13.4, "height": 30, "location": "Berlin", "description": "Test", "url": "",
                    "power": 1},
        "modem": {"port": port, "speed": 115200, "duplex": False, "rx_freq": 438800000, "tx_freq": 438800000,
                  "rx_offset": 0, "tx_offset": 0, "rx_level": 50, "tx_level": 50, "rf_level": 100,
                  "tx_invert": True, "rx_invert": False, "ptt_invert": False, "tx_delay": 100, "dmr_delay": 0},
        "network": {"enabled": True, "name": "Sim", "host": "127.0.0.1", "port": master_port,
                    "password": "passw0rd", "options": "TS2=26500", "jitter": 120},
        "dmr": {"color_code": 1, "slot1": False, "slot2": True, "self_only": False, "call_hang": 1,
                "tx_hang": 1, "timeout": 180, "cw_id": False},
        "gps": {"source": "off"},
        "aprs": {"enabled": False},
    }
    for k, v in over.items():
        c[k].update(v)
    return c


async def wait_for(cond, timeout=8.0, step=0.05):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if cond():
            return True
        await asyncio.sleep(step)
    return False


async def setup(tmp_path, **over):
    loop = asyncio.get_running_loop()
    master = MasterSim("passw0rd")
    transport, _ = await loop.create_datagram_endpoint(lambda: master, local_addr=("127.0.0.1", 0))
    mport = transport.get_extra_info("sockname")[1]
    sim = ModemSim(duplex=bool(over.get("modem", {}).get("duplex")))
    sim.start()
    cfgp = tmp_path / "n8radio.json"
    cfgp.write_text(json.dumps(config(sim.path, mport, **over)))
    svc = RadioService(cfgp, tmp_path / "radio.sock")
    events = []
    task = asyncio.ensure_future(svc.run())
    await wait_for(lambda: (tmp_path / "radio.sock").exists(), 3)
    client = IPCClient(str(tmp_path / "radio.sock"))
    ev_task = asyncio.ensure_future(client.events(lambda t, p: events.append((t, p)), lambda ok: None))
    assert await wait_for(lambda: svc.modem and svc.modem.is_open), "modem did not open"
    assert await wait_for(lambda: master.logged_in and svc.net.state == "connected"), "no login"
    return master, sim, svc, task, ev_task, events, client, transport


async def teardown(svc, task, ev_task, sim, transport):
    svc._stop.set()
    await asyncio.wait_for(task, 5)
    ev_task.cancel()
    sim.close()
    transport.close()


def dmr_events(events, action=None):
    out = []
    for t, p in events:
        if t == "mmdvm/json" and isinstance(p, dict) and "DMR" in p:
            if action is None or p["DMR"]["action"] == action:
                out.append(p["DMR"])
    return out


def test_rf_call_reaches_the_network(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            assert master.options == b"TS2=26500"
            cfg = master.config
            assert cfg[8:16].strip() == b"DL1ABC" and cfg[4:8] == (262999901).to_bytes(4, "big")
            await sim.play(voice_call(2629999, 26500, 1, superframes=8, gps=(52.52, 13.405), alias="DL1ABC Tom"),
                           errors=False)
            assert await wait_for(lambda: dmr_events(events, "end"))
            pk = master.dmrd
            assert pk[0].frame_type == FT_DATA_SYNC and pk[0].dtype == dmr.DT_VOICE_LC_HEADER
            assert all(p.src == 2629999 and p.dst == 26500 and p.slot == 2 and not p.private for p in pk)
            assert pk[-1].dtype == dmr.DT_TERMINATOR_WITH_LC
            voice = [p for p in pk if p.frame_type in (FT_VOICE, FT_VOICE_SYNC)]
            assert len(voice) == 48
            assert [p.dtype for p in voice[:6]] == [0, 1, 2, 3, 4, 5]
            assert len({p.stream for p in pk}) == 1
            assert [p.seq for p in pk] == list(range(len(pk)))
            # the header on the network carries the right LC and a base station sync
            assert dmr.decode_full_lc(pk[0].data, 1).src == 2629999
            assert dmr.classify_sync(pk[0].data)[1] == "bs"
            end = dmr_events(events, "end")[-1]
            assert end["ber"] == 0.0 and end["rssi"]["ave"] == -72 and end["src_id"] == 2629999
            assert any(t == "mmdvm/json" and "GPS" in p for t, p in events)
            assert any(t == "mmdvm/json" and "TA" in p and p["TA"]["text"] == "DL1ABC Tom" for t, p in events)
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_network_call_is_transmitted(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            await master.send_call(2621234, 91, superframes=3)
            assert await wait_for(lambda: dmr_events(events, "end"), 6)
            frames = sim.tx_frames[2]
            assert len(frames) >= 20
            assert dmr.decode_slot_type(frames[0])[1] == dmr.DT_VOICE_LC_HEADER
            assert dmr.classify_sync(frames[0])[1] == "ms"            # simplex: MS sourced sync
            assert dmr.decode_full_lc(frames[0], 1).dst == 91
            assert dmr.decode_slot_type(frames[-1])[1] == dmr.DT_TERMINATOR_WITH_LC
            start = dmr_events(events, "start")[-1]
            assert start["source"] == "network" and start["dst_id"] == 91
            assert dmr_events(events, "end")[-1]["loss"] == 0.0
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_network_late_entry_and_lost_frames(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            await master.send_call(2621234, 91, superframes=3, header=False, drop=(7, 8))
            assert await wait_for(lambda: dmr_events(events, "end"), 6)
            frames = sim.tx_frames[2]
            # a header was synthesised for the radios
            assert dmr.decode_slot_type(frames[0])[1] == dmr.DT_VOICE_LC_HEADER
            assert dmr.decode_full_lc(frames[0], 1).src == 2621234
            assert dmr_events(events, "late_entry")
            # the two missing bursts were filled with silence
            assert svc.core.stats["silence"] >= 2
            assert dmr_events(events, "end")[-1]["loss"] > 0
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_rf_blocks_network_and_self_only(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path, dmr={"self_only": True})
        try:
            await sim.play(voice_call(2620001, 9, 1, superframes=1), errors=False)
            assert await wait_for(lambda: dmr_events(events, "rejected"))
            assert not master.dmrd
            await sim.play(voice_call(2629999, 9, 1, superframes=1), errors=False)
            assert await wait_for(lambda: dmr_events(events, "end"))
            assert master.dmrd
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_wrong_password_reports_login_failure(tmp_path):
    async def run():
        loop = asyncio.get_running_loop()
        master = MasterSim("other")
        tr, _ = await loop.create_datagram_endpoint(lambda: master, local_addr=("127.0.0.1", 0))
        sim = ModemSim()
        sim.start()
        cfgp = tmp_path / "n8radio.json"
        cfgp.write_text(json.dumps(config(sim.path, tr.get_extra_info("sockname")[1])))
        svc = RadioService(cfgp, tmp_path / "radio.sock")
        task = asyncio.ensure_future(svc.run())
        try:
            assert await wait_for(lambda: svc.net and svc.net.state == "failed")
            assert "password" in svc.net.reason
        finally:
            svc._stop.set()
            await asyncio.wait_for(task, 5)
            sim.close()
            tr.close()
    asyncio.run(run())


def test_modem_reopens_after_it_stops_answering(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            sim.mute = True
            assert await wait_for(lambda: not svc.modem.is_open, 6)
            sim.mute = False
            assert await wait_for(lambda: svc.modem.is_open, 10)
            assert svc.modem.reopen_count >= 1
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_calibration_sweep_finds_offset(tmp_path, monkeypatch):
    monkeypatch.setattr(calibrate, "SWEEP_BURSTS", 6)

    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        sim.true_offset = 150
        radio = None
        try:
            async def keep_talking():
                while True:
                    await sim.play(voice_call(2629999, 9, 1, superframes=4)[2:-1])
            radio = asyncio.ensure_future(keep_talking())
            st = await client.request("cal.start", {"mode": "rx"})
            assert st["active"] and st["mode"] == "rx"
            await client.request("cal.sweep", {"range": 500, "step": 100})
            assert await wait_for(lambda: svc.cal.sweep.get("done"), 30), svc.cal.sweep
            best = svc.cal.sweep["best"]
            assert abs(best - 150) <= 100 and best % 100 == 0, svc.cal.sweep
            assert svc.cal.sweep["range"] == 500 and svc.cal.sweep["plan"] == [100]
            assert not master.dmrd                           # nothing went to the network while calibrating
            res = await client.request("cal.stop", {"save": True})
            assert res["result"]["rx_offset"] == best and not svc.core.paused
        finally:
            if radio:
                radio.cancel()
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_calibration_sweep_wide_range_with_rssi(tmp_path):
    """±5 kHz in 50 Hz steps: far off nothing decodes (not even at offset 0), the sweep still finds the offset fast."""
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        sim.true_offset = 2350
        radio = None
        try:
            async def keep_talking():
                while True:
                    await sim.play(voice_call(2629999, 9, 1, superframes=20)[2:-1])
            radio = asyncio.ensure_future(keep_talking())
            await client.request("cal.start", {"mode": "rx"})
            await client.request("cal.sweep", {})
            assert await wait_for(lambda: svc.cal.sweep.get("done"), 90), svc.cal.sweep
            sw = svc.cal.sweep
            assert "error" not in sw, sw
            assert sw["range"] == 5000 and sw["plan"] == [500, 100, 50]
            assert abs(sw["best"] - 2350) <= 100, sw
            assert sw["best_rssi"] is not None and sw["best_rssi"] > -70
            pts = {p["offset"]: p for p in sw["points"]}
            assert not pts[0]["sync"] and pts[0]["rssi"] is None   # 2.35 kHz off: no decode at the start offset
            assert pts[2500]["sync"] and pts[2500]["rssi"] is not None
            assert sw["seconds"] < 45 and sw["measured"] < 40, sw
            await client.request("cal.stop", {"save": False})
        finally:
            if radio:
                radio.cancel()
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_calibration_sweep_detects_afc_firmware(tmp_path):
    """Firmware with AFC decodes over kilohertz with a flat BER: no RX offset is chosen, the old one stays."""
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        sim.true_offset, sim.afc = 1000, 4000
        radio = None
        try:
            async def keep_talking():
                while True:
                    await sim.play(voice_call(2629999, 9, 1, superframes=20)[2:-1])
            radio = asyncio.ensure_future(keep_talking())
            await client.request("cal.start", {"mode": "rx"})
            await client.request("cal.sweep", {"range": 5000, "step": 500})
            assert await wait_for(lambda: svc.cal.sweep.get("done"), 60), svc.cal.sweep
            sw = svc.cal.sweep
            assert sw.get("wide") and sw["best"] is None and "AFC" in sw["warning"], sw
            assert svc.modem.cfg.rx_offset == 0                     # back on the offset it had
            await client.request("cal.stop", {"save": False})
        finally:
            if radio:
                radio.cancel()
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_wide_window():
    narrow = [(o, 0.2 + (o / 400) ** 2) for o in range(-1000, 1001, 100)]
    assert calibrate.wide_window(narrow) is None
    afc = [(o, 1.6 + abs(o) / 2500) for o in range(-3000, 5001, 500)]
    assert calibrate.wide_window(afc) == (-3000, 5000)


def test_calibration_tx_sends_test_tone(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            await client.request("cal.start", {"mode": "tx"})
            assert sim.state == P.STATE_DMRDMO1K and sim.cal_tx       # CAL_DATA 01: the 1031 Hz pattern is on air
            sim.commands.clear()
            await client.request("cal.set", {"tx_offset": 100})
            assert P.CAL_DATA in sim.commands and sim.cal_tx           # still sending after retuning
            await client.request("cal.stop", {"save": False})
            assert not sim.cal_tx and sim.state == P.STATE_DMR
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_calibration_tx_mode_and_restore(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            await client.request("cal.start", {"mode": "tx"})
            assert sim.state == P.STATE_DMRDMO1K
            await client.request("cal.set", {"tx_offset": 250})
            assert sim.tx_freq == 438800250
            await client.request("cal.stop", {"save": False})
            assert sim.state == P.STATE_DMR and svc.modem.cfg.tx_offset == 0 and sim.tx_freq == 438800000
            with pytest.raises(RuntimeError):
                await client.request("cal.set", {"rx_offset": 99999})
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_release_and_resume_modem(tmp_path):
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            r = await client.request("modem.release")
            assert r["released"] and not svc.modem.is_open
            await client.request("modem.resume")
            assert await wait_for(lambda: svc.modem.is_open)
            st = await client.request("status")
            assert st["modem"]["n8"]["watchdog"] and st["network"]["state"] == "connected"
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


# --------------------------------------------------------------------------- units without I/O
def test_frame_parser_resyncs():
    p = P.FrameParser()
    good = P.frame(P.GET_STATUS, bytes(11))
    out = p.feed(b"\x00\x13garbage\xe0\x01" + good[:5])
    assert out == []
    out = p.feed(good[5:] + good)
    assert [c for c, _ in out] == [P.GET_STATUS, P.GET_STATUS]
    assert p.garbage > 0


def test_set_config_layout():
    f = P.set_config(P.ModemConfig(duplex=False, color_code=7, tx_level=50, tx_delay_ms=2000), P.STATE_DMR)
    assert f[0] == 0xE0 and f[1] == 26 and f[2] == P.SET_CONFIG
    d = f[3:]
    assert d[0] & P.FLAG_SIMPLEX and d[1] == P.MODE_DMR and d[2] == 50 and d[3] == P.STATE_DMR
    assert d[6] == 7 and d[10] == 128


def test_homebrew_config_length():
    from n8hotspot.radio.homebrew import NetConfig
    pkt = build_config(NetConfig(host="x", port=1, password="p", repeater_id=262999901, callsign="dl1abc",
                                 rx_freq=438800000, tx_freq=438800000, latitude=-33.5, longitude=-151.25))
    assert len(pkt) == 302 and pkt[8:14] == b"DL1ABC"
    assert pkt[38:46] == b"-33.5000" and pkt[46:55] == b"-151.2500"
    assert pkt[97:98] == b"4"                                  # simplex


def test_dmrd_roundtrip():
    p = DMRD(seq=5, src=1, dst=2, rptr=3, slot=2, private=True, frame_type=FT_VOICE, dtype=4, stream=99,
             data=bytes(range(33)), ber=3, rssi=-80)
    q = DMRD.parse(p.build())
    assert (q.seq, q.src, q.dst, q.slot, q.private, q.frame_type, q.dtype, q.stream, q.data, q.rssi) == \
        (5, 1, 2, 2, True, FT_VOICE, 4, 99, bytes(range(33)), 80)


def test_nmea_parser():
    rmc = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"
    fix = gps.parse_nmea(rmc)
    assert abs(fix["lat"] - 48.1173) < 1e-4 and abs(fix["lon"] - 11.5166667) < 1e-4
    assert abs(fix["speed_kmh"] - 41.48) < 0.01 and fix["course"] == 84.4
    assert gps.parse_nmea(rmc.replace("*6A", "*00")) is None
    gga = "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47"
    g = gps.parse_nmea(gga)
    assert g["sats"] == 8 and g["alt"] == 545.4 and g["fix"] == 3


def test_aprs_packets_and_passcode():
    assert aprs.passcode("N0CALL") == 13023
    assert aprs.passcode("dl1abc-7") == aprs.passcode("DL1ABC")
    pkt = aprs.position_packet("DL1ABC-15", 52.52, 13.405, "/r", "N8|Hotspot~", course=90, speed_kmh=50, alt_m=30)
    assert pkt.startswith("DL1ABC-15>APN8HS,TCPIP*:!5231.20N/01324.30Er090/027/A=000098")
    assert "|" not in pkt and "~" not in pkt
    assert aprs.position_packet("X1X", -0.5, -0.5).split(":")[1].startswith("!0030.00S/00030.00W")


def test_smart_beacon():
    sb = aprs.SmartBeacon()
    t = 1000.0
    p = {"lat": 52.0, "lon": 13.0, "speed_kmh": 0}
    assert sb.due(p, t)
    sb.sent(p, t)
    assert not sb.due(p, t + 600)
    assert sb.due(p, t + 1801)
    fast = {"lat": 52.01, "lon": 13.0, "speed_kmh": 100, "course": 0}
    sb.sent(fast, t)
    assert not sb.due(fast, t + 40)
    assert sb.due(fast, t + 61)
    turned = dict(fast, course=90)
    assert sb.due(turned, t + 31)


def test_pick_best_prefers_centre_of_good_range():
    pts = [(-300, 9.0), (-200, 3.0), (-100, 0.4), (0, 0.3), (100, 0.3), (200, 0.5), (300, 4.0)]
    assert calibrate.pick_best(pts) == 50



def test_pick_best_uses_rssi():
    # two equally wide good runs: the stronger signal wins
    pts = [(-400, 0.2, -80), (-300, 0.2, -80), (-200, 9.0, -90), (0, 50.0, None), (300, 0.2, -60), (400, 0.2, -61)]
    assert calibrate.pick_best(pts, 50) in (300, 350, 400)
    # inside one run the centre leans towards the stronger end
    assert calibrate.pick_best([(0, 1.0), (100, 0.2, -60), (200, 0.2, -55), (300, 0.3, -58), (400, 3.0)], 50) == 200


def test_sweep_plan_and_best():
    p = calibrate.sweep_plan
    assert p(1000, 50) == [100, 50]
    assert p(10000, 1) == [1000, 500, 100, 50, 10, 5, 1]
    assert p(2000, 10) == [500, 100, 50, 10]
    assert p(5000, 1000) == [1000]
    for rng in calibrate.SWEEP_RANGES:          # the coarse grid stays small, every plan ends at the chosen step
        for step in calibrate.SWEEP_STEPS:
            if step <= rng:
                plan = p(rng, step)
                assert plan[-1] == step and 2 * rng / plan[0] + 1 <= 21 and plan == sorted(plan, reverse=True)
    pts = [(o, 5.0) for o in range(-1000, 1001, 100)] + [(330, 0.2), (331, 0.1), (332, 0.2), (329, 0.3)]
    assert calibrate.pick_best(pts, 1) in (330, 331)
    assert calibrate.pick_best(pts, 50) in (300, 350)


def test_modem_restart_is_noticed_and_configured_again(tmp_path):
    """A reset of the modem (reset pin, watchdog) leaves it idle without frequency: n8radio opens it again."""
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            assert sim.state == P.STATE_DMR and sim.rx_freq
            n = svc.modem.reopen_count
            sim.restart()
            assert await wait_for(lambda: svc.modem.reopen_count > n, 10), "restart not noticed"
            assert await wait_for(lambda: svc.modem.is_open and sim.state == P.STATE_DMR and sim.rx_freq, 10)
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_no_false_restart_during_cw_id(tmp_path):
    """During and just after the CW-ID the modem says "idle": that is not a restart."""
    async def run():
        master, sim, svc, task, ev_task, events, client, tr = await setup(tmp_path)
        try:
            n = svc.modem.reopen_count
            await svc.modem.send_cwid("DL0ABC")
            assert svc.modem._quiet_until > time.time()
            sim.state = P.STATE_IDLE                     # a stale status poll right after the ID
            await asyncio.sleep(1.2)
            assert svc.modem.reopen_count == n
            assert await wait_for(lambda: svc.modem.reopen_count > n, 10)     # a real restart is still noticed
        finally:
            await teardown(svc, task, ev_task, sim, tr)
    asyncio.run(run())


def test_scan_probe_reads_n8_info_from_the_modem():
    from n8hotspot import serialscan
    from n8hotspot.radio.sim import ModemSim

    async def run():
        sim = ModemSim()
        sim.start()
        try:
            info = await asyncio.to_thread(serialscan.probe, sim.path)
        finally:
            sim.close()
        assert info and info["n8_version"] and info["n8"] and "reset_cause" in info["n8"]
    asyncio.run(run())
