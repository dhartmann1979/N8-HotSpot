# SPDX-License-Identifier: GPL-3.0-or-later
"""
Firmware update of the modem from the web interface.

Serial boards: the STM32 ROM bootloader (ST application note AN3155) on a UART, 8E1, the same way
WPSD and Pi-Star do it with stm32flash. How the STM32 gets into its bootloader (BOOT0 high + reset):

* ``gpio``    hats on the Pi (MMDVM_HS_Hat, Dual Hat, ZUMspot RPi, NanoDV NPi, MMDVM repeater hats):
              BOOT0 and NRST on GPIO 20 and 21 of the Pi (other pins configurable), UART /dev/ttyAMA0
* ``serial``  a board behind a USB-serial adapter: RTS and DTR of the adapter drive BOOT0 and NRST
* ``manual``  any board: set the BOOT0 jumper and press reset, the hotspot waits for the bootloader

STM32F1 (MMDVM_HS, up to 128 KB) and STM32F4/F7 (MMDVM repeater boards, own file up to 2 MB) are accepted.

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
MAX_IMAGE = 128 * 1024              # MMDVM_HS boards (STM32F103)
MAX_IMAGE_BIG = 2048 * 1024         # MMDVM repeater boards (STM32F4/F7), own files only
MIN_IMAGE = 4 * 1024
RAM_LO, RAM_HI = 0x20000000, 0x20080000
ACK, NACK = 0x79, 0x1F
# product id -> (name, flash size in KB)
CHIPS = {0x410: ("STM32F10x medium density", 128), 0x412: ("STM32F10x low density", 32),
         0x414: ("STM32F10x high density", 512), 0x420: ("STM32F10x value line", 128), 0x430: ("STM32F10x XL density", 1024),
         0x413: ("STM32F405/407/415/417", 1024), 0x419: ("STM32F42x/43x", 2048), 0x421: ("STM32F446", 512),
         0x423: ("STM32F401xB/C", 256), 0x433: ("STM32F401xD/E", 512), 0x431: ("STM32F411", 512), 0x441: ("STM32F412", 1024),
         0x458: ("STM32F410", 128), 0x463: ("STM32F413/423", 1536),
         0x449: ("STM32F74x/75x", 1024), 0x451: ("STM32F76x/77x", 2048), 0x452: ("STM32F72x/73x", 512)}
KNOWN_PIDS = {k: v[0] for k, v in CHIPS.items()}
BAUDS = (19200, 38400, 57600, 115200)

Progress = Callable[[str, float], None]


class FlashError(Exception):
    pass


# ---------------------------------------------------------------- image checks
def image_info(data: bytes, base: int = FLASH_BASE, max_size: int = MAX_IMAGE) -> Dict[str, object]:
    """Sanity checks of a raw STM32 image; raises FlashError with a readable reason."""
    if len(data) < MIN_IMAGE:
        raise FlashError(f"the file is too small for a modem firmware ({len(data)} bytes)")
    if len(data) > max_size:
        raise FlashError(f"the file is too big ({len(data) // 1024} KB, at most {max_size // 1024} KB)")
    if data[:4] in (b"\x7fELF", b"PK\x03\x04") or data[:1] == b":":
        raise FlashError("this is not a raw .bin image (ELF, ZIP or Intel HEX?)")
    sp, reset = struct.unpack_from("<II", data, 0)
    if not RAM_LO <= sp <= RAM_HI or sp & 3:
        raise FlashError(f"no STM32 vector table (stack pointer {sp:#010x})")
    if not (reset & 1) or not base <= (reset & ~1) < base + max_size:
        if base == FLASH_BASE and APP_BASE_USB <= (reset & ~1) < APP_BASE_USB + max_size:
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


# ---------------------------------------------------------------- GPIO access and live pin state
# BCM number → pin on the 40-pin header (for the wiring hints in the web interface)
HEADER_PIN = {2: 3, 3: 5, 4: 7, 5: 29, 6: 31, 7: 26, 8: 24, 9: 21, 10: 19, 11: 23, 12: 32, 13: 33, 14: 8, 15: 10,
              16: 36, 17: 11, 18: 12, 19: 35, 20: 38, 21: 40, 22: 15, 23: 16, 24: 18, 25: 22, 26: 37, 27: 13}
UART_TX, UART_RX = 14, 15
GPIO_DEV_GLOBS = ("gpiomem*", "gpiochip*")


def _in_group(name: str) -> Optional[bool]:
    """Is the running process in this group? None if the group does not exist."""
    import grp
    try:
        gid = grp.getgrnam(name).gr_gid
    except KeyError:
        return None
    return os.geteuid() == 0 or gid in os.getgroups() or os.getegid() == gid


def gpio_access(dev: str = "/dev") -> Dict[str, object]:
    """Can this process drive BOOT0/RESET? Checks the tool, the group gpio and the GPIO devices.
    Only reads; the repair is scripts/n8-admin.sh fix-perms."""
    import grp
    tool = "pinctrl" if shutil.which("pinctrl") else "raspi-gpio" if shutil.which("raspi-gpio") else \
        "sysfs" if Path("/sys/class/gpio/export").exists() else ""
    devices = []
    for pat in GPIO_DEV_GLOBS:
        for d in sorted(Path(dev).glob(pat)):
            try:
                st = d.stat()
                group = grp.getgrgid(st.st_gid).gr_name
            except (OSError, KeyError):
                group, st = "?", None
            devices.append({"path": str(d), "group": group, "mode": oct(st.st_mode & 0o777)[2:] if st else "",
                            "ok": os.access(d, os.R_OK | os.W_OK)})
    member = _in_group("gpio")
    problems: List[str] = []
    if not tool:
        problems.append("no GPIO tool (pinctrl or raspi-gpio) and no /sys/class/gpio")
    if member is False:
        problems.append("the web interface is not in the group gpio (restart it after fix-perms)")
    if not devices and tool in ("pinctrl", "raspi-gpio"):
        problems.append("no GPIO device (/dev/gpiomem, /dev/gpiochip*) – not a Raspberry Pi?")
    elif devices and not any(d["ok"] for d in devices):
        problems.append("no GPIO device can be opened: " + ", ".join(f"{d['path']} ({d['group']} {d['mode']})" for d in devices))
    return {"tool": tool, "group": member, "devices": devices, "ok": not problems, "problems": problems}


# pinctrl prints "<pin>: <func> [<drive>] <pull> | <level> // <name> = <function>", e.g.
#   "20: op -- -- | lo // GPIO20 = output"   "14: a0    -- | hi // GPIO14 = TXD0"   "21: op dh pu | hi // GPIO21 = output"
_PINCTRL = re.compile(r"^\s*(\d+):\s*([^|]*?)\s*\|\s*(hi|lo)\s*(?://\s*(?:\S+)\s*=\s*(\S+))?")
_RASPI = re.compile(r"GPIO\s+(\d+):\s*level=(\d).*?(?:fsel=(\d+))?.*?func=(\S+)(?:.*?pull=(\S+))?")


def _mode_of(code: str, func: str) -> str:
    """pinctrl function code (ip, op, a0 … a8, no) or raspi-gpio func → input / output / alt / off"""
    c = (code or "").lower()
    if c == "op" or func.upper() == "OUTPUT":
        return "output"
    if c == "ip" or func.upper() == "INPUT":
        return "input"
    if c == "no":
        return "off"
    return "alt"


def gpio_read(pin: int, tool: str) -> Dict[str, object]:
    """Level and function of one BCM pin, without changing it."""
    out: Dict[str, object] = {"bcm": pin, "header": HEADER_PIN.get(pin), "level": None, "mode": "", "func": "", "pull": ""}
    try:
        if tool in ("pinctrl", "raspi-gpio"):
            r = subprocess.run([tool, "get", str(pin)], capture_output=True, timeout=3, text=True)
            line = (r.stdout or "").strip().splitlines()[-1:] or [""]
            if tool == "pinctrl":
                m = _PINCTRL.match(line[0])
                if m:
                    fields = m.group(2).split() or [""]
                    pull = fields[-1] if len(fields) > 1 else ""
                    out.update(level=m.group(3) == "hi", func=m.group(4) or fields[0], pull="" if pull == "--" else pull,
                               mode=_mode_of(fields[0], m.group(4) or ""))
            else:
                m = _RASPI.search(line[0])
                if m:
                    out.update(level=m.group(2) == "1", func=m.group(4), pull=(m.group(5) or "").lower(),
                               mode=_mode_of("", m.group(4)) if m.group(4).upper() in ("INPUT", "OUTPUT") else "alt")
            if out["level"] is None:
                out["error"] = (r.stderr or r.stdout or "no answer").strip()[:160] or "no answer"
        elif tool == "sysfs":
            g = Path(f"/sys/class/gpio/gpio{GPIO._sysfs_base() + pin}")
            if g.exists():
                d = (g / "direction").read_text().strip()
                out.update(level=(g / "value").read_text().strip() == "1", mode="output" if d == "out" else "input", func=d)
            else:
                out["error"] = "not exported (readable while the firmware is written)"
        else:
            out["error"] = "no GPIO access"
    except (OSError, subprocess.SubprocessError) as e:
        out["error"] = str(e)[:160]
    return out


def gpio_state(boot0: int, nrst: int) -> Dict[str, object]:
    """Live state of the four pins that matter for a hat on the GPIO header: TX, RX, BOOT0, RESET."""
    acc = gpio_access()
    tool = str(acc["tool"])
    pins = []
    for name, pin in (("TX", UART_TX), ("RX", UART_RX), ("BOOT0", boot0), ("RST", nrst)):
        p = gpio_read(pin, tool) if acc["devices"] or tool == "sysfs" else {"bcm": pin, "header": HEADER_PIN.get(pin), "level": None,
                                                                             "mode": "", "func": "", "pull": "", "error": "no GPIO device"}
        p["name"] = name
        pins.append(p)
    return {"access": acc, "pins": pins, "time": time.time()}


def gpio_set(pin: int, high: bool) -> None:
    """Drive one pin by hand (BOOT0 from the firmware page). The pin stays an output at that level."""
    if not 2 <= pin <= 27 or pin in (UART_TX, UART_RX):
        raise FlashError(f"GPIO {pin} cannot be switched here")
    GPIO([pin]).set(pin, high)


def gpio_pulse(pin: int, low_ms: int = 100) -> None:
    """Reset pulse: low for a moment, then high again (RST from the firmware page)."""
    if not 2 <= pin <= 27 or pin in (UART_TX, UART_RX):
        raise FlashError(f"GPIO {pin} cannot be switched here")
    g = GPIO([pin])
    g.set(pin, False)
    time.sleep(low_ms / 1000)
    g.set(pin, True)


def mmdvm_answers(port: str, wait: float = 1.5, speed: int = 115200) -> bool:
    """Does the normal MMDVM firmware answer GET_VERSION (frame E0 03 00) on this port?"""
    sp = SerialPort(port, speed, parity="N")
    try:
        sp.open()
    except OSError:
        return False
    try:
        t0, buf, sent = time.time(), b"", 0.0
        while time.time() - t0 < wait:
            if time.time() - sent > 0.4:          # the firmware may still be booting: ask again
                try:
                    os.write(sp.fd, b"\xe0\x03\x00")
                except OSError:
                    return False
                sent = time.time()
            time.sleep(0.05)
            buf += sp.read()
            i = buf.find(b"\xe0")
            if i >= 0 and len(buf) >= i + 3 and buf[i + 2] == 0x00:
                return True
        return False
    finally:
        sp.close()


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
            self._ack("erase", 90)            # STM32F7 with 2 MB: up to 32 s
        else:
            self._cmd(0x43, "erase")
            self._write(b"\xff\x00")
            self._ack("erase", 90)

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


TIOCMBIS, TIOCMBIC = 0x5416, 0x5417
TIOCM_DTR, TIOCM_RTS = 0x002, 0x004


class GpioReset:
    """BOOT0 and NRST on two GPIO pins of the Pi (like stm32flash -i 20,-21,21:-20,21)."""

    def __init__(self, boot0: int = 20, nrst: int = 21):
        self.boot0, self.nrst = boot0, nrst
        self.gpio = GPIO([boot0, nrst])

    def bootloader(self, bl: "STM32Bootloader", progress: Progress) -> None:
        progress(f"Bootloader: BOOT0 (GPIO {self.boot0}) high, reset (GPIO {self.nrst})", 0.02)
        self.gpio.set(self.boot0, True)
        if getattr(self.gpio, "backend", "") in ("pinctrl", "raspi-gpio"):
            st = gpio_read(self.boot0, self.gpio.backend)
            if st.get("level") is False:
                raise FlashError(f"GPIO {self.boot0} (BOOT0) stays low – wrong pin, or something else drives it")
        self.gpio.set(self.nrst, False)
        time.sleep(0.1)
        self.gpio.set(self.nrst, True)
        time.sleep(0.3)
        bl.open()
        try:
            bl.sync()
        except FlashError:
            bl.close()
            progress("The bootloader does not answer – checking the wiring", 0.03)
            raise FlashError(self.diagnose(bl.sp.path))

    def diagnose(self, port: str) -> str:
        """Why no bootloader? Ask the normal modem firmware (MMDVM GET_VERSION, 115200 8N1) once with BOOT0 still high
        and once while RESET is held low: if the firmware answers after a reset with BOOT0 high, BOOT0 is not wired
        to this pin; if it even answers while RESET is held, RESET is not wired either."""
        running = mmdvm_answers(port)
        self.gpio.set(self.nrst, False)
        try:
            time.sleep(0.05)
            in_reset = mmdvm_answers(port, 0.6)
        finally:
            self.gpio.set(self.nrst, True)
        if running and in_reset:
            return (f"the modem firmware still answers while GPIO {self.nrst} (RST) is held low – RESET is probably not "
                    f"connected to GPIO {self.nrst} on this board (and BOOT0 not to GPIO {self.boot0}). Use "
                    f"\"By hand (BOOT0 jumper)\" or check the pins")
        if running:
            return (f"after a reset with GPIO {self.boot0} high the modem started its normal firmware: BOOT0 is probably "
                    f"not connected to GPIO {self.boot0} on this board (reset on GPIO {self.nrst} works). Use "
                    f"\"By hand (BOOT0 jumper)\" or check the pins")
        return ("the STM32 bootloader does not answer, and neither does the modem firmware – check the UART "
                "(enable_uart=1, Bluetooth off, no login console), the port and the BOOT0/RST pins, or use \"By hand (BOOT0 jumper)\"")

    def firmware(self, progress: Progress) -> None:
        try:
            self.gpio.set(self.boot0, False)
            self.gpio.set(self.nrst, False)
            time.sleep(0.1)
            self.gpio.set(self.nrst, True)
        finally:
            self.gpio.release()


class SerialLineReset:
    """A board behind a USB-serial adapter: one control line drives BOOT0, the other NRST.
    An asserted line is a low level at a TTL adapter, so by default BOOT0 is high while its line
    is released and the reset is active while its line is asserted. ``invert`` swaps that for
    adapters with an inverting transistor stage."""

    def __init__(self, boot0_line: str = "rts", invert: bool = False):
        self.b0 = TIOCM_RTS if boot0_line == "rts" else TIOCM_DTR
        self.rst = TIOCM_DTR if boot0_line == "rts" else TIOCM_RTS
        self.invert = invert
        self.fd: Optional[int] = None
        self.names = ("RTS", "DTR") if boot0_line == "rts" else ("DTR", "RTS")

    def _line(self, bit: int, level_high: bool) -> None:
        assert self.fd is not None
        assert_it = level_high if self.invert else not level_high       # asserted = low level at TTL
        fcntl.ioctl(self.fd, TIOCMBIS if assert_it else TIOCMBIC, struct.pack("I", bit))

    def bootloader(self, bl: "STM32Bootloader", progress: Progress) -> None:
        progress(f"Bootloader: BOOT0 ({self.names[0]}) high, reset ({self.names[1]})", 0.02)
        bl.open()
        self.fd = bl.sp.fd
        self._line(self.b0, True)
        self._line(self.rst, False)
        time.sleep(0.1)
        self._line(self.rst, True)
        time.sleep(0.3)
        bl.sync()

    def firmware(self, progress: Progress) -> None:
        if self.fd is None:
            return
        try:
            self._line(self.b0, False)
            self._line(self.rst, False)
            time.sleep(0.1)
            self._line(self.rst, True)
        except OSError:
            pass


class ManualReset:
    """No wiring: the user sets the BOOT0 jumper and presses reset; we keep knocking for a while."""

    def __init__(self, wait: float = 90.0):
        self.wait = wait

    def bootloader(self, bl: "STM32Bootloader", progress: Progress) -> None:
        progress("Set BOOT0 to 1 (jumper) and press the reset button of the board – waiting for the bootloader", 0.02)
        bl.open()
        t0 = time.time()
        while True:
            try:
                bl.sync()
                return
            except FlashError:
                if time.time() - t0 > self.wait:
                    raise FlashError(f"no bootloader within {int(self.wait)} s – BOOT0 set and reset pressed?")

    def firmware(self, progress: Progress) -> None:
        progress("Set BOOT0 back to 0 and press the reset button of the board", 0.98)


def make_reset(method: str, boot0: int = 20, nrst: int = 21, lines: str = "rts", invert: bool = False):
    if method == "gpio":
        return GpioReset(boot0, nrst)
    if method == "serial":
        return SerialLineReset(lines, invert)
    if method == "manual":
        return ManualReset()
    raise FlashError(f"unknown way to the bootloader: {method}")


def flash_uart(port: str, image: bytes, progress: Progress, reset=None, baud: int = 57600,
               max_size: int = MAX_IMAGE) -> Dict[str, object]:
    """Write ``image`` from 0x08000000 through the AN3155 bootloader on ``port``."""
    info = image_info(image, FLASH_BASE, max_size)
    if baud not in BAUDS:
        raise FlashError(f"speed {baud} not supported")
    reset = reset or GpioReset()
    bl = STM32Bootloader(port, baud)
    try:
        reset.bootloader(bl, progress)
        bl.get()
        pid = bl.get_id()
        chip = CHIPS.get(pid)
        if not chip:
            raise FlashError(f"unknown chip {pid:#x} – no STM32F1/F4/F7 modem")
        progress(f"Bootloader found: {chip[0]}, {chip[1]} KB flash", 0.06)
        if len(image) > chip[1] * 1024:
            raise FlashError(f"the file ({len(image) // 1024} KB) is bigger than the flash of the {chip[0]} ({chip[1]} KB)")
        if max_size == MAX_IMAGE and pid not in (0x410, 0x412, 0x414, 0x420, 0x430):
            raise FlashError(f"{chip[0]}: this is a repeater board, N8-DMR-Modem is only for STM32F1 hotspot boards")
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
            progress("Writing", 0.1 + 0.6 * min(off + 256, total) / total)
        for off in range(0, total, 256):
            chunk = image[off:off + 256]
            got = bl.read(FLASH_BASE + off, len(chunk))
            if got != chunk:
                raise FlashError(f"verify failed at {FLASH_BASE + off:#010x}")
            progress("Verifying", 0.7 + 0.25 * min(off + 256, total) / total)
        progress("Starting the new firmware", 0.97)
    finally:
        try:
            reset.firmware(progress)
        finally:
            bl.close()
    time.sleep(0.5)
    progress("Done", 1.0)
    return info


def flash_gpio(port: str, image: bytes, progress: Progress, boot0: int = 20, nrst: int = 21) -> Dict[str, object]:
    """Hats on the Pi: BOOT0/NRST on GPIO pins, UART of the Pi (what 2.0.0 shipped first)."""
    image_info(image, FLASH_BASE)
    return flash_uart(port, image, progress, GpioReset(boot0, nrst))


def _maple_reset(port: str) -> None:
    """Ask a Maple based board to jump into its DFU bootloader: DTR pulse, then the magic '1EAF'."""
    import termios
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
