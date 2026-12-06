"""3.5: Content-Security-Policy without 'unsafe-inline' for scripts – no inline scripts or event handlers in the pages."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

APP_FILES = ["static/index.html", "static/app.js", "static/n8-admin.js", "static/dash.js", "static/wifi.js", "static/boot.js"]
INLINE = re.compile(r"""\son(click|change|submit|input|keydown|keyup|error|load|mouse\w+|focus|blur)\s*=\s*["']""", re.I)


def test_no_inline_handlers():
    for f in APP_FILES:
        text = (ROOT / f).read_text(encoding="utf-8")
        assert not INLINE.search(text), f"inline event handler in {f}: {INLINE.search(text).group(0)}"
    html = (ROOT / "static/index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "inline <script> in index.html"


def test_handlers_exist():
    js = "\n".join((ROOT / f).read_text(encoding="utf-8") for f in APP_FILES if f.endswith(".js"))
    names = set(re.findall(r'data-(?:click|change|submit)="([A-Za-z_]\w*)"', js + (ROOT / "static/index.html").read_text()))
    for n in names:
        assert re.search(rf"^(async )?function {n}\(", js, re.M), f"handler {n} is not a global function"


def test_csp_header(tmp_path, monkeypatch):
    monkeypatch.setenv("N8HS_DATA", str(tmp_path))
    import importlib
    import n8hotspot.app as appmod
    appmod = importlib.reload(appmod)
    monkeypatch.setattr(appmod.Live, "start_mqtt", lambda self, *a, **k: None)
    from fastapi.testclient import TestClient
    with TestClient(appmod.app) as c:
        csp = c.get("/").headers["content-security-policy"]
    script = next(p for p in csp.split(";") if p.strip().startswith("script-src"))
    assert script.strip() == "script-src 'self'"
    assert "object-src 'none'" in csp and "frame-ancestors 'self'" in csp
