# SPDX-License-Identifier: GPL-3.0-or-later
"""Firmware update: image checks, variant guess and the AN3155 bootloader against a simulated STM32 (pty)."""
import json
import os
import struct
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from n8hotspot.radio import flash as fw  # noqa: E402

BIN = ROOT / "firmware" / "bin"


def _image(base=fw.FLASH_BASE, size=8192, desc=b"MMDVM_HS_Hat-v1.6.0-N8.1.2.3 20261129 14.7456MHz ADF7021 N8-DMR-Modem"):
    data = bytearray(os.urandom(size))
    struct.pack_into("<II", data, 0, 0x20005000, (base + 0x1234) | 1)
    data[512:512 + len(desc) + 1] = desc + b"\x00"
    return bytes(data)


def test_image_checks():
    info = fw.image_info(_image())
    assert info["n8_version"] == "1.2.3" and "N8-DMR-Modem" in info["description"]
    with pytest.raises(fw.FlashError, match="too small"):
        fw.image_info(b"\x00" * 100)
    with pytest.raises(fw.FlashError, match="too big"):
        fw.image_info(_image(size=200 * 1024))
    with pytest.raises(fw.FlashError, match="raw .bin"):
        fw.image_info(b"\x7fELF" + _image()[4:])
    with pytest.raises(fw.FlashError, match="vector table"):
        fw.image_info(b"\x00" * 8192)
    with pytest.raises(fw.FlashError, match="GPIO boards"):
        fw.image_info(_image(), fw.APP_BASE_USB)
    assert fw.image_info(_image(base=fw.APP_BASE_USB), fw.APP_BASE_USB)["base"] == fw.APP_BASE_USB


def test_bundle_and_guess():
    m = fw.load_manifest(BIN)
    assert m["license"].startswith("GPL") and m["variants"]
    for v in m["variants"]:
        data = (BIN / v["file"]).read_bytes()
        info = fw.image_info(data, fw.APP_BASE_USB if v.get("bootloader") else fw.FLASH_BASE)
        assert info["sha256"] == v["sha256"], v["id"]
        assert "N8-DMR-Modem" in info["description"], v["id"]
    vs = [dict(v, description=fw.image_info((BIN / v["file"]).read_bytes(), fw.APP_BASE_USB if v.get("bootloader") else fw.FLASH_BASE)["description"])
          for v in m["variants"]]
    assert fw.guess_variant("MMDVM_HS_Hat-v1.6.1 20230805 14.7456MHz ADF7021 FW by CA6JAU", False, vs) == "hs_hat"
    assert fw.guess_variant("MMDVM_HS_Dual_Hat-v1.6.1 20230805 14.7456MHz dual ADF7021 FW by CA6JAU", False, vs) == "hs_dual_hat"
    assert fw.guess_variant("MMDVM 20200101 (D-Star/DMR) 12.000MHz", False, vs) is None      # no hotspot board


class FakeSTM32(threading.Thread):
    """Just enough of the AN3155 ROM bootloader: sync, GET, GET ID, extended erase, write, read."""

    def __init__(self, protected=False, pid=0x410):
        super().__init__(daemon=True)
        self.pid = pid
        self.master, slave = os.openpty()
        self.path = os.ttyname(slave)
        self.slave = slave
        self.flash = bytearray(b"\xff" * (512 if pid != 0x410 else 128) * 1024)
        self.protected = protected
        self.stop = False
        self.commands = []

    def rd(self, n):
        out = b""
        while len(out) < n and not self.stop:
            try:
                out += os.read(self.master, n - len(out))
            except OSError:
                return out
        return out

    def ack(self, ok=True):
        os.write(self.master, bytes([fw.ACK if ok else fw.NACK]))

    def addr(self):
        a = self.rd(5)
        return int.from_bytes(a[:4], "big")

    def run(self):
        while not self.stop:
            b = self.rd(1)
            if not b:
                return
            if b == b"\x7f":
                self.ack()
                continue
            c = b[0]
            if self.rd(1)[0] != c ^ 0xFF:
                self.ack(False)
                continue
            self.commands.append(c)
            if c == 0x00:
                self.ack(); cmds = bytes([0x00, 0x02, 0x11, 0x31, 0x44, 0x92])
                os.write(self.master, bytes([len(cmds), 0x22]) + cmds); self.ack()
            elif c == 0x02:
                self.ack(); os.write(self.master, b"\x01" + self.pid.to_bytes(2, "big")); self.ack()
            elif c == 0x44:
                if self.protected:
                    self.ack(False); continue
                self.ack(); self.rd(3); self.flash[:] = b"\xff" * len(self.flash); self.ack()
            elif c == 0x92:
                self.ack(); self.protected = False; self.ack()
            elif c == 0x31:
                self.ack(); a = self.addr() - fw.FLASH_BASE; self.ack()
                n = self.rd(1)[0] + 1; data = self.rd(n); self.rd(1)
                self.flash[a:a + n] = data; self.ack()
            elif c == 0x11:
                self.ack(); a = self.addr() - fw.FLASH_BASE; self.ack()
                n = self.rd(2)[0] + 1; self.ack(); os.write(self.master, bytes(self.flash[a:a + n]))
            else:
                self.ack(False)


@pytest.mark.parametrize("protected", [False, True])
def test_flash_gpio_against_fake_bootloader(monkeypatch, protected):
    pins = []

    class FakeGPIO:
        def __init__(self, p): pass
        def set(self, pin, v): pins.append((pin, v))
        def release(self): pass
    monkeypatch.setattr(fw, "GPIO", FakeGPIO)
    chip = FakeSTM32(protected)
    chip.start()
    img = _image(size=5000)                         # not a multiple of 256 or 4: the last block is padded
    steps = []
    try:
        info = fw.flash_gpio(chip.path, img, lambda s, f: steps.append((s, f)))
    finally:
        chip.stop = True
    assert info["sha256"] and bytes(chip.flash[:len(img)]) == img
    assert (20, True) in pins and pins[-3:] == [(20, False), (21, False), (21, True)]    # back to the firmware
    assert steps[-1] == ("Done", 1.0) and all(0 <= f <= 1 for _s, f in steps)
    assert (0x92 in chip.commands) == protected


def test_flash_refuses_bad_image(monkeypatch):
    monkeypatch.setattr(fw, "GPIO", lambda p: (_ for _ in ()).throw(AssertionError("must not touch GPIO")))
    with pytest.raises(fw.FlashError):
        fw.flash_gpio("/dev/null", b"\x00" * 8192, lambda s, f: None)


def _run(chip, fn):
    chip.start()
    steps = []
    try:
        return fn(lambda s, f: steps.append((s, f))), steps
    finally:
        chip.stop = True


def test_flash_serial_adapter_lines(monkeypatch):
    """USB-serial adapter: RTS = BOOT0, DTR = reset; asserted line = low level."""
    calls = []
    real = fw.fcntl.ioctl

    def ioctl(fd, req, arg=0, *a):
        if req in (fw.TIOCMBIS, fw.TIOCMBIC):
            calls.append(("set" if req == fw.TIOCMBIS else "clr", struct.unpack("I", arg)[0]))
            return arg
        return real(fd, req, arg, *a)
    monkeypatch.setattr(fw.fcntl, "ioctl", ioctl)
    chip = FakeSTM32()
    img = _image(size=6000)
    info, steps = _run(chip, lambda p: fw.flash_uart(chip.path, img, p, fw.make_reset("serial", lines="rts")))
    assert bytes(chip.flash[:len(img)]) == img and steps[-1] == ("Done", 1.0)
    # into the bootloader: RTS released (BOOT0 high), DTR asserted then released (reset pulse)
    assert calls[:3] == [("clr", fw.TIOCM_RTS), ("set", fw.TIOCM_DTR), ("clr", fw.TIOCM_DTR)]
    # back to the firmware: RTS asserted (BOOT0 low), reset pulse
    assert calls[-3:] == [("set", fw.TIOCM_RTS), ("set", fw.TIOCM_DTR), ("clr", fw.TIOCM_DTR)]


def test_flash_manual_and_repeater_board():
    """By hand (BOOT0 jumper) onto an STM32F446 repeater board with a bigger own image."""
    chip = FakeSTM32(pid=0x421)
    img = _image(size=200 * 1024)
    info, steps = _run(chip, lambda p: fw.flash_uart(chip.path, img, p, fw.make_reset("manual"), 115200, fw.MAX_IMAGE_BIG))
    assert bytes(chip.flash[:len(img)]) == img
    assert any("BOOT0 to 1" in s for s, _f in steps) and any("BOOT0 back to 0" in s for s, _f in steps)
    assert any("STM32F446" in s for s, _f in steps)


def test_n8_firmware_refuses_repeater_board():
    chip = FakeSTM32(pid=0x421)
    with pytest.raises(fw.FlashError, match="repeater board"):
        _run(chip, lambda p: fw.flash_uart(chip.path, _image(size=8192), p, fw.make_reset("manual")))
    assert 0x44 not in chip.commands                  # nothing erased


def test_flash_options_checked():
    with pytest.raises(fw.FlashError, match="unknown way"):
        fw.make_reset("telepathy")
    with pytest.raises(fw.FlashError, match="speed"):
        fw.flash_uart("/dev/null", _image(), lambda s, f: None, fw.ManualReset(), 12345)
    with pytest.raises(fw.FlashError, match="too big"):
        fw.image_info(_image(size=300 * 1024))
    assert fw.image_info(_image(size=300 * 1024), max_size=fw.MAX_IMAGE_BIG)["size"] == 300 * 1024
