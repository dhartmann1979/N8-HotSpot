# SPDX-License-Identifier: GPL-3.0-or-later
"""
Firmware update of the modem from the web interface.

GPIO boards (MMDVM_HS_Hat, Dual Hat, ZUMspot RPi, NanoDV NPi, ...): the STM32 ROM bootloader
(ST application note AN3155) on the Pi UART, 57600 baud 8E1. BOOT0 and NRST of the STM32 are wired
to GPIO 20 and 21 of the Pi: BOOT0 high + reset pulse = bootloader, BOOT0 low + reset = firmware.

USB boards with the Maple DFU bootloader (ZUMspot USB, NanoDV USB, ...): reset into the bootloader
through the USB serial port, then ``dfu-util`` (device 1eaf:0003, alt setting 2).

Every image is checked before anything is erased (size, vector table) and verified after writing.
"""
from __future__ import annotations

import fcntl
import hashlib
import os
import re
import shutil
import struct
import subprocess
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .modem import SerialPort

FLASH_BASE = 0x08000000
APP_BASE_USB = 0x08002000            # images for the Maple bootloader start behind it
MAX_IMAGE = 128 * 1024
MIN_IMAGE = 4 * 1024
RAM_LO, RAM_HI = 0x20000000, 0x20010000
ACK, NACK = 0x79, 0x1F
KNOWN_PIDS = {0x410: "STM32F10x medium density", 0x412: "STM32F10x low density", 0x414: "STM32F10x high density",
              0x420: "STM32F10x value line", 0x430: "STM32F10x XL density"}

Progress = Callable[[str, float], None]


class FlashError(Exception):
    pass


# ---------------------------------------------------------------- image checks
def image_info(data: bytes, base: int = FLASH_BASE) -> Dict[str, object]:
    """Sanity checks of a raw STM32 image; raises FlashError with a readable reason."""
    if len(data) < MIN_IMAGE:
        raise FlashError(f"the file is too small for a modem firmware ({len(data)} bytes)")
    if len(data) > MAX_IMAGE:
        raise FlashError(f"the file is too big ({len(data) // 1024} KB, at most {MAX_IMAGE // 1024} KB)")
    if data[:4] in (b"\x7fELF", b"PK\x03\x04") or data[:1] == b":":
        raise FlashError("this is not a raw .bin image (ELF, ZIP or Intel HEX?)")
    sp, reset = struct.unpack_from("<II", data, 0)
    if not RAM_LO <= sp <= RAM_HI or sp & 3:
        raise FlashError(f"no STM32 vector table (stack pointer {sp:#010x})")
    if not (reset & 1) or not base <= (reset & ~1) < base + MAX_IMAGE:
        if base == FLASH_BASE and APP_BASE_USB <= (reset & ~1) < APP_BASE_USB + MAX_IMAGE:
            raise FlashError("this image is built for the USB bootloader (starts at 0x08002000)")
        if base == APP_BASE_USB and FLASH_BASE <= (reset & ~1) < APP_BASE_USB:
            raise FlashError("this image is built for GPIO boards (starts at 0x08000000)")
        raise FlashError(f"reset vector {reset:#010x} outside the firmware")
    text = data.decode("latin-1")
    m = re.search(r"[A-Za-z0-9_]+-v\d+\.\d+\.\d+[^\x00]{0,110}", text) or re.search(r"MMDVM_HS[^\x00]{0,100}", text)
    desc = m.group(0) if m else ""
    n8 = re.search(r"N8\.(\d+\.\d+\.\d+)", desc)
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "description": desc,
            "n8_version": n8.group(1) if n8 else None, "base": base}


# ---------------------------------------------------------------- GPIO
class GPIO:
    """Two output pins through whatever the system offers: pinctrl, raspi-gpio or sysfs."""

    def __init__(self, pins: List[int]):
        self.pins = pins
        self.backend = self._pick()
        self._exported: List[int] = []

    @staticmethod
    def _pick() -> str:
        if shutil.which("pinctrl"):
            return "pinctrl"
        if shutil.which("raspi-gpio"):
            return "raspi-gpio"
        if Path("/sys/class/gpio/export").exists():
            return "sysfs"
        raise FlashError("no GPIO access on this system (pinctrl, raspi-gpio or /sys/class/gpio)")

    @staticmethod
    def _sysfs_base() -> int:
        for chip in sorted(Path("/sys/class/gpio").glob("gpiochip*")):
            try:
                label = (chip / "label").read_text().strip()
            except OSError:
                continue
            if label.startswith(("pinctrl-bcm", "pinctrl-rp1", "raspberrypi")):
                return int((chip / "base").read_text())
        return 0

    def set(self, pin: int, value: bool) -> None:
        if self.backend == "pinctrl":
            r = subprocess.run(["pinctrl", "set", str(pin), "op", "dh" if value else "dl"], capture_output=True, timeout=5)
        elif self.backend == "raspi-gpio":
            r = subprocess.run(["raspi-gpio", "set", str(pin), "op", "dh" if value else "dl"], capture_output=True, timeout=5)
        else:
            n = self._sysfs_base() + pin
            g = Path(f"/sys/class/gpio/gpio{n}")
            if not g.exists():
                Path("/sys/class/gpio/export").write_text(str(n))
                self._exported.append(n)
                for _ in range(20):
                    if (g / "direction").exists():
                        break
                    time.sleep(0.05)
            (g / "direction").write_text("out")
            (g / "value").write_text("1" if value else "0")
            return
        if r.returncode != 0:
            raise FlashError(f"GPIO {pin}: {r.stderr.decode(errors='replace').strip() or 'no permission'}")

    def release(self) -> None:
        for n in self._exported:
            try:
                Path("/sys/class/gpio/unexport").write_text(str(n))
            except OSError:
                pass


# ---------------------------------------------------------------- AN3155 UART bootloader
class STM32Bootloader:
    def __init__(self, port: str, baud: int = 57600):
        self.sp = SerialPort(port, baud, parity="E")
        self.cmds: List[int] = []
        self.pid = 0

    def open(self) -> None:
        self.sp.open()
        os.set_blocking(self.sp.fd, True)
        import termios
        attrs = termios.tcgetattr(self.sp.fd)
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 5          # reads time out after 0.5 s
        termios.tcsetattr(self.sp.fd, termios.TCSANOW, attrs)

    def close(self) -> None:
        self.sp.close()

    def _write(self, data: bytes) -> None:
        view = memoryview(data)
        while view:
            n = os.write(self.sp.fd, view)
            view = view[n:]

    def _read(self, n: int, timeout: float = 2.0) -> bytes:
        out = b""
        t0 = time.time()
        while len(out) < n and time.time() - t0 < timeout:
            out += os.read(self.sp.fd, n - len(out))
        return out

    def _ack(self, what: str, timeout: float = 2.0) -> None:
        b = self._read(1, timeout)
        if not b:
            raise FlashError(f"{what}: no answer from the bootloader")
        if b[0] == NACK:
            raise FlashError(f"{what}: rejected by the bootloader")
        if b[0] != ACK:
            raise FlashError(f"{what}: unexpected answer {b[0]:#04x}")

    def _cmd(self, c: int, what: str) -> None:
        self._write(bytes([c, c ^ 0xFF]))
        self._ack(what)

    def sync(self) -> None:
        import termios
        for _ in range(5):
            termios.tcflush(self.sp.fd, termios.TCIOFLUSH)
            self._write(b"\x7f")
            b = self._read(1, 0.6)
            if b and b[0] in (ACK, NACK):        # NACK: the bootloader was already synchronised
                return
            time.sleep(0.1)
        raise FlashError("the STM32 bootloader does not answer (BOOT0/NRST wiring, UART switched on?)")

    def get(self) -> None:
        self._cmd(0x00, "GET")
        n = self._read(1)[0]
        data = self._read(n + 1)
        self._ack("GET")
        self.cmds = list(data[1:])

    def get_id(self) -> int:
        self._cmd(0x02, "GET ID")
        n = self._read(1)[0]
        pid = self._read(n + 1)
        self._ack("GET ID")
        self.pid = int.from_bytes(pid, "big")
        return self.pid

    def _addr(self, addr: int, what: str) -> None:
        a = addr.to_bytes(4, "big")
        self._write(a + bytes([a[0] ^ a[1] ^ a[2] ^ a[3]]))
        self._ack(what)

    def erase_all(self) -> None:
        if 0x44 in self.cmds:                    # extended erase: mass erase
            self._cmd(0x44, "erase")
            self._write(b"\xff\xff\x00")
            self._ack("erase", 30)
        else:
            self._cmd(0x43, "erase")
            self._write(b"\xff\x00")
            self._ack("erase", 30)

    def write(self, addr: int, data: bytes) -> None:
        if len(data) % 4:
            data += b"\xff" * (4 - len(data) % 4)
        self._cmd(0x31, "write")
        self._addr(addr, "write address")
        n = len(data) - 1
        cs = n
        for b in data:
            cs ^= b
        self._write(bytes([n]) + data + bytes([cs]))
        self._ack("write data", 3)

    def read(self, addr: int, n: int) -> bytes:
        self._cmd(0x11, "read")
        self._addr(addr, "read address")
        self._write(bytes([n - 1, (n - 1) ^ 0xFF]))
        self._ack("read length")
        return self._read(n, 3)

    def unprotect_read(self) -> None:
        self._cmd(0x92, "readout unprotect")
        self._ack("readout unprotect", 30)


def flash_gpio(port: str, image: bytes, progress: Progress, boot0: int = 20, nrst: int = 21) -> Dict[str, object]:
    info = image_info(image, FLASH_BASE)
    gpio = GPIO([boot0, nrst])
    bl = STM32Bootloader(port)
    try:
        progress("Bootloader: BOOT0 high, reset", 0.02)
        gpio.set(boot0, True)
        gpio.set(nrst, False)
        time.sleep(0.1)
        gpio.set(nrst, True)
        time.sleep(0.3)
        bl.open()
        bl.sync()
        bl.get()
        pid = bl.get_id()
        progress(f"Bootloader found: {KNOWN_PIDS.get(pid, hex(pid))}", 0.06)
        if pid not in KNOWN_PIDS:
            raise FlashError(f"unknown chip {pid:#x} – no STM32F1 modem")
        progress("Erasing the flash", 0.08)
        try:
            bl.erase_all()
        except FlashError:
            progress("Flash is read protected – removing the protection (erases the chip)", 0.08)
            bl.unprotect_read()
            time.sleep(0.5)
            bl.close()
            bl.open()
            bl.sync()
            bl.get()
            bl.erase_all()
        total = len(image)
        for off in range(0, total, 256):
            bl.write(FLASH_BASE + off, image[off:off + 256])
            progress("Writing", 0.1 + 0.6 * (off + 256) / total)
        for off in range(0, total, 256):
            chunk = image[off:off + 256]
            got = bl.read(FLASH_BASE + off, len(chunk))
            if got != chunk:
                raise FlashError(f"verify failed at {FLASH_BASE + off:#010x}")
            progress("Verifying", 0.7 + 0.25 * (off + 256) / total)
        progress("Starting the new firmware", 0.97)
    finally:
        bl.close()
        try:
            gpio.set(boot0, False)
            gpio.set(nrst, False)
            time.sleep(0.1)
            gpio.set(nrst, True)
        finally:
            gpio.release()
    time.sleep(0.5)
    progress("Done", 1.0)
    return info


def _maple_reset(port: str) -> None:
    """Ask a Maple based board to jump into its DFU bootloader: DTR pulse, then the magic '1EAF'."""
    import termios
    TIOCMBIS, TIOCMBIC = 0x5416, 0x5417
    TIOCM_DTR, TIOCM_RTS = 0x002, 0x004
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        fcntl.ioctl(fd, TIOCMBIS, struct.pack("I", TIOCM_RTS))
        fcntl.ioctl(fd, TIOCMBIS, struct.pack("I", TIOCM_DTR))
        time.sleep(0.05)
        fcntl.ioctl(fd, TIOCMBIC, struct.pack("I", TIOCM_DTR))
        time.sleep(0.05)
        os.write(fd, b"1EAF")
        termios.tcdrain(fd)
    finally:
        os.close(fd)


def flash_usb(port: str, image: bytes, progress: Progress) -> Dict[str, object]:
    info = image_info(image, APP_BASE_USB)
    dfu = shutil.which("dfu-util")
    if not dfu:
        raise FlashError("dfu-util is not installed (sudo apt install dfu-util)")
    progress("Resetting the board into the USB bootloader", 0.05)
    if os.path.exists(port):
        try:
            _maple_reset(port)
        except OSError as e:
            progress(f"Reset via {port} failed ({e}) – press the reset button of the board now", 0.05)
    time.sleep(0.75)
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"n8fw-{os.getpid()}.bin"
    tmp.write_bytes(image)
    try:
        progress("Writing with dfu-util", 0.2)
        r = subprocess.run([dfu, "-d", "1eaf:0003", "-a", "2", "-D", str(tmp), "-R"], capture_output=True,
                           text=True, timeout=120)
        out = (r.stdout + r.stderr).strip()
        if r.returncode != 0 and "Done!" not in out:
            raise FlashError("dfu-util: " + (out.splitlines()[-1] if out else f"exit {r.returncode}"))
    finally:
        tmp.unlink(missing_ok=True)
    time.sleep(2.0)
    progress("Done", 1.0)
    return info


def load_manifest(bin_dir: Path) -> Dict[str, object]:
    p = bin_dir / "manifest.json"
    if not p.exists():
        return {"variants": []}
    import json
    m = json.loads(p.read_text(encoding="utf-8"))
    return m


def _hw_key(description: str) -> Dict[str, object]:
    d = description.strip()
    prefix = d.split("-v", 1)[0] if "-v" in d else d.split(" ", 1)[0]
    m = re.search(r"(\d+\.\d+)MHz", d)
    return {"prefix": prefix.lower(), "tcxo": m.group(1) if m else "", "dual": " dual " in f" {d.lower()} "}


def guess_variant(description: str, usb: bool, variants: List[Dict[str, object]]) -> Optional[str]:
    """Which bundled firmware fits the modem that is connected now: same board name (the part of
    the firmware text before ``-v``), same TCXO, same single/dual ADF7021, same connection (GPIO/USB).
    ``variants`` need a ``description`` (read from their images)."""
    if not description or "adf7021" not in description.lower():
        return None                         # not an MMDVM_HS type board: never suggest this firmware
    k = _hw_key(description)
    scored = []
    for v in variants:
        vk = _hw_key(str(v.get("description", "")))
        if (v.get("host") == "usb") != usb or vk["dual"] != k["dual"]:
            continue
        if k["tcxo"] and vk["tcxo"] and vk["tcxo"] != k["tcxo"]:
            continue
        score = 2 if vk["prefix"] == k["prefix"] else 0
        if str(v.get("id", "")).startswith("generic"):
            score += 1
        if score:
            scored.append((score, str(v["id"])))
    if not scored:
        return None
    return max(scored)[1]
