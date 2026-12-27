"""
Tests of the installable app files (PWA): web/manifest.webmanifest, the
icons and the precache list of web/sw.js.

The service worker installs only if every PRECACHE entry downloads
(cache.addAll is all or nothing), so a renamed or removed file would
silently break offline use: these tests catch that before deployment.
"""

import json
import re
import struct
from pathlib import Path

import pytest

from paths import OUT_FILE, WEB_DIR


def precache_entries() -> list[str]:
    """The quoted strings of the PRECACHE array in web/sw.js."""
    src = (WEB_DIR / "sw.js").read_text(encoding="utf-8")
    m = re.search(r"const PRECACHE = \[(.*?)\];", src, flags=re.S)
    assert m, "PRECACHE array not found in web/sw.js"
    return re.findall(r'"([^"]+)"', m.group(1))


def png_size(path: Path) -> tuple[int, int]:
    """(width, height) read from the IHDR chunk of a PNG file."""
    head = path.read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG"
    return struct.unpack(">II", head[16:24])


def test_precache_files_exist() -> None:
    entries = precache_entries()
    # "./" is the folder itself (index.html), data.jsonl is generated.
    assert "./" in entries and "data.jsonl" in entries
    if not OUT_FILE.exists():
        pytest.skip("web/data.jsonl not built, run `python parser/build_data.py build`")
    missing = [e for e in entries if e != "./" and not (WEB_DIR / e).is_file()]
    assert missing == []


def test_precache_covers_page_assets() -> None:
    """Every local script, stylesheet, icon and font the two pages load is
    precached, otherwise the offline page would start without it."""
    entries = set(precache_entries())
    # site-config.js is optional (OPTIONAL in sw.js); sw.js is the worker;
    # llms.txt is a link for AI assistants (<link rel="alternate">,
    # <noscript>), never loaded by the page; france.jsonl is a download link
    # of the "À propos" dialog, fetched by app.js only in the "Toute la
    # France" zone and left out of the precache on purpose (see sw.js);
    # status/ is the "État des sources" page, a link of the footer that needs
    # france.jsonl too, so it is online only.
    skip = {"site-config.js", "sw.js", "llms.txt", "france.jsonl", "status/"}
    for page in ("index.html", "print.html"):
        html = (WEB_DIR / page).read_text(encoding="utf-8")
        refs = set(re.findall(r'(?:src|href)="([^"#:]+)"', html)) - skip - {"./"}
        assert refs - entries == set(), page
    css = (WEB_DIR / "style.css").read_text(encoding="utf-8")
    assert set(re.findall(r"url\(([^)]+)\)", css)) - entries == set()


def test_precache_covers_imported_modules() -> None:
    """Every module a precached script imports (`from "./page.js"`) is
    precached too: the pages only name app.js and print.js, and an offline
    page whose import fails stays blank."""
    entries = set(precache_entries())
    for name in [e for e in entries if e.endswith(".js")]:
        code = (WEB_DIR / name).read_text(encoding="utf-8")
        imported = set(re.findall(r'(?:from|import)\s+"\./([^"]+\.js)"', code))
        assert imported - entries == set(), name


def test_pages_load_error_banner_first() -> None:
    """Every page loads error-banner.js as a classic script before its
    module, so a module that fails to load still gets a red banner."""
    for page in ("index.html", "print.html", "status/index.html"):
        html = (WEB_DIR / page).read_text(encoding="utf-8")
        banner = re.search(r'<script src="(?:\.\./)?error-banner\.js"></script>', html)
        module = html.find('<script type="module"')
        assert banner and 0 <= banner.start() < module, page


def test_pages_have_no_inline_code() -> None:
    """The Content-Security-Policy allows no inline script: an inline
    handler (onsubmit="...") or <script> body would be blocked silently.
    Regression: the search form had onsubmit="return false"."""
    for page in ("index.html", "print.html", "status/index.html"):
        html = (WEB_DIR / page).read_text(encoding="utf-8")
        assert not re.search(r"\son[a-z]+\s*=", html), page
        assert not re.search(r"javascript:", html, flags=re.I), page
        # Every <script> tag loads a file and has an empty body.
        assert re.findall(r"<script\b[^>]*>([^<]*)</script>", html) == [""] * html.count("<script"), page


def test_manifest_icons() -> None:
    manifest = json.loads((WEB_DIR / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["start_url"] == "./" and manifest["display"] == "standalone"
    sizes = set()
    for icon in manifest["icons"]:
        path = WEB_DIR / icon["src"]
        assert path.is_file(), icon["src"]
        if icon["type"] == "image/png":
            w, h = png_size(path)
            assert icon["sizes"] == f"{w}x{h}", icon["src"]
            sizes.add(icon["sizes"])
    # Chrome asks for both to offer installation.
    assert {"192x192", "512x512"} <= sizes
    assert any(i.get("purpose") == "maskable" for i in manifest["icons"])
