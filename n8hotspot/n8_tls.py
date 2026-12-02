"""🔒 N8 TLS – HTTPS for the web interface of the hotspot (3.0).

The hotspot lives in the home network and has no domain, so it makes its own certificate on the first start
(self-signed, EC P-256, 10 years, names: host name, host name.local, localhost and the local IP addresses).
The browser asks once whether to trust it; the SHA-256 fingerprint in Admin → Ports lets you check that it is
really your hotspot. An own certificate (e.g. Let's Encrypt for a domain) can be uploaded instead.

    data/tls/cert.pem, data/tls/key.pem          the certificate in use (key 0600, owner n8hotspot)
    N8HS_TLS_PORT                                HTTPS port (default 443 when the web port is 80, else off; 0 = off)

The HTTP port stays open – with “HTTPS only” it only redirects to HTTPS (localhost and the portal feed excepted:
the feed is end-to-end encrypted with the sync key anyway, and the portal must not trip over a self-signed certificate).
"""
from __future__ import annotations

import hashlib
import ipaddress
import logging
import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

log = logging.getLogger("n8hotspot.tls")

CERT, KEY = "cert.pem", "key.pem"
ACTIVE: Dict[str, int] = {"port": 0}       # set by __main__ as soon as the HTTPS server listens
DAYS = 3650
MAX_PEM = 64 * 1024


class TLSError(Exception):
    """Text is shown to the admin."""


def tls_dir(data: Path) -> Path:
    return Path(data) / "tls"


def tls_port() -> int:
    """HTTPS port from N8HS_TLS_PORT; without it 443 on a normal install (web port 80), off in demo/development."""
    raw = os.environ.get("N8HS_TLS_PORT")
    if raw is not None and raw.strip() != "":
        try:
            p = int(raw)
        except ValueError:
            return 0
        return p if 0 < p < 65536 else 0
    return 443 if os.environ.get("N8HS_PORT", "80") == "80" else 0


def local_names() -> List[str]:
    """Names and addresses the browser may use to reach this hotspot."""
    out: List[str] = ["localhost", "127.0.0.1", "::1"]
    host = socket.gethostname() or ""
    if host and host != "localhost":
        out += [host, host + ".local"]
    try:
        for fam, *_rest, addr in socket.getaddrinfo(host or None, None):
            ip = addr[0].split("%")[0]
            if ip not in out:
                out.append(ip)
    except OSError:
        pass
    try:                                         # the address of the default route (DHCP) – without sending anything
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("192.0.2.1", 9))
            ip = s.getsockname()[0]
            if ip not in out:
                out.append(ip)
        finally:
            s.close()
    except OSError:
        pass
    return out


def _san(names: List[str]) -> str:
    parts = []
    for n in names:
        try:
            ipaddress.ip_address(n)
            parts.append("IP:" + n)
        except ValueError:
            if n and all(c.isalnum() or c in "-." for c in n):
                parts.append("DNS:" + n)
    return ",".join(dict.fromkeys(parts))


def fingerprint(cert_pem: bytes) -> str:
    der = ssl.PEM_cert_to_DER_cert(cert_pem.decode("ascii", "replace"))
    h = hashlib.sha256(der).hexdigest().upper()
    return ":".join(h[i:i + 2] for i in range(0, len(h), 2))


def _not_after(cert_path: Path) -> Optional[float]:
    try:
        info = ssl._ssl._test_decode_cert(str(cert_path))          # noqa: SLF001 – stdlib, no extra package
        return ssl.cert_time_to_seconds(info["notAfter"])
    except Exception:                                              # noqa: BLE001
        return None


def _openssl() -> str:
    exe = shutil.which("openssl")
    if not exe:
        raise TLSError("openssl is missing – install it with: apt install openssl")
    return exe


def generate(data: Path, names: Optional[List[str]] = None) -> Dict[str, Any]:
    """Make a new self-signed certificate (replaces the old one)."""
    d = tls_dir(data)
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    names = names or local_names()
    cn = next((n for n in names if n not in ("localhost", "127.0.0.1", "::1")), "n8hotspot")
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        k, c = Path(tmp) / KEY, Path(tmp) / CERT
        cmd = [_openssl(), "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-sha256", "-nodes",
               "-days", str(DAYS), "-keyout", str(k), "-out", str(c), "-subj", f"/O=N8-Hotspot/CN={cn[:60]}",
               "-addext", f"subjectAltName={_san(names)}", "-addext", "basicConstraints=critical,CA:FALSE",
               "-addext", "extendedKeyUsage=serverAuth"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if r.returncode != 0 or not c.exists():
            raise TLSError("could not make a certificate: " + (r.stderr.strip().splitlines() or ["openssl failed"])[-1])
        os.chmod(k, 0o600)
        os.replace(k, d / KEY)
        os.replace(c, d / CERT)
    (d / "self-signed").write_text(str(int(time.time())))
    log.info("🔒 new self-signed certificate for %s", ", ".join(names))
    return status(data)


def install(data: Path, cert_pem: str, key_pem: str) -> Dict[str, Any]:
    """Take an own certificate (PEM chain + key) – checked by loading it like the server will."""
    cert_b, key_b = (cert_pem or "").encode(), (key_pem or "").encode()
    if not cert_b.strip() or not key_b.strip():
        raise TLSError("certificate and key are both needed (PEM)")
    if len(cert_b) > MAX_PEM or len(key_b) > MAX_PEM:
        raise TLSError("too large for a certificate")
    if b"-----BEGIN CERTIFICATE-----" not in cert_b or b"PRIVATE KEY-----" not in key_b:
        raise TLSError("not a PEM certificate / private key")
    if b"ENCRYPTED" in key_b:
        raise TLSError("the private key must not be protected by a password")
    d = tls_dir(data)
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        c, k = Path(tmp) / CERT, Path(tmp) / KEY
        c.write_bytes(cert_b)
        k.write_bytes(key_b)
        os.chmod(k, 0o600)
        try:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(str(c), str(k))
        except (ssl.SSLError, OSError) as e:
            raise TLSError(f"certificate and key do not fit together ({getattr(e, 'reason', None) or e})") from None
        os.replace(k, d / KEY)
        os.replace(c, d / CERT)
    try:
        (d / "self-signed").unlink()
    except FileNotFoundError:
        pass
    return status(data)


def ensure(data: Path) -> Optional[Dict[str, str]]:
    """Certificate files for uvicorn – made on the first start, renewed 30 days before a self-signed one runs out."""
    d = tls_dir(data)
    c, k = d / CERT, d / KEY
    try:
        if not (c.exists() and k.exists()):
            generate(data)
        elif (d / "self-signed").exists():
            na = _not_after(c)
            if na is not None and na - time.time() < 30 * 86400:
                generate(data)
    except (TLSError, OSError, subprocess.SubprocessError) as e:
        log.warning("🔒 HTTPS off: %s", e)
        return None
    return {"ssl_certfile": str(c), "ssl_keyfile": str(k)}


def status(data: Path) -> Dict[str, Any]:
    d = tls_dir(data)
    c = d / CERT
    out: Dict[str, Any] = {"port": tls_port(), "present": c.exists(), "self_signed": (d / "self-signed").exists()}
    if c.exists():
        try:
            pem = c.read_bytes()
            out["fingerprint"] = fingerprint(pem)
            info = ssl._ssl._test_decode_cert(str(c))                # noqa: SLF001
            out["subject"] = ", ".join("=".join(x) for rdn in info.get("subject", ()) for x in rdn)
            out["names"] = [v for _k, v in info.get("subjectAltName", ())]
            out["not_after"] = ssl.cert_time_to_seconds(info["notAfter"])
        except Exception as e:                                       # noqa: BLE001
            out["error"] = str(e)
    return out
