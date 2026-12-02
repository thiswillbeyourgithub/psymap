"""
Tests of the build guards driven by environment variables (build_data.py):
PDF hash check, PDF download switch, local communes fallback.

They never touch the network nor the real PDFs: GUIDES paths and the fetch
function are monkeypatched onto temporary files.
"""

import json
import urllib.error

import click
import pytest

pytest.importorskip("fitz")  # build_data imports pymupdf at module level
import build_data  # noqa: E402


@pytest.mark.parametrize(
    "value,expected",
    [("1", True), ("TRUE", True), (" yes ", True), ("on", True), ("0", False), ("false", False), ("", False)],
)
def test_env_flag(monkeypatch: pytest.MonkeyPatch, value: str, expected: bool) -> None:
    monkeypatch.setenv("PSYMAP_TEST_FLAG", value)
    assert build_data.env_flag("PSYMAP_TEST_FLAG") is expected


def test_env_flag_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PSYMAP_TEST_FLAG", raising=False)
    assert build_data.env_flag("PSYMAP_TEST_FLAG") is False


@pytest.fixture
def fake_guide(tmp_path, monkeypatch: pytest.MonkeyPatch):
    """A single fake guide "75" whose expected hash is the one of b"good"."""
    pdf = tmp_path / "75.pdf"
    monkeypatch.setattr(build_data, "PDF_DIR", tmp_path)
    monkeypatch.setattr(build_data, "guide_path", lambda dept: tmp_path / f"{dept}.pdf")
    good = "770e607624d689265ca6c44884d0807d9b054d23c473c106c72be9de08b7376c"  # sha256(b"good")
    monkeypatch.setattr(build_data, "GUIDES", {"75": {"url": "http://example.invalid/75.pdf", "sha256": good}})
    for var in ("PSYMAP_DOWNLOAD_PDFS", "PSYMAP_ALLOW_PDF_HASH_MISMATCH"):
        monkeypatch.delenv(var, raising=False)
    return pdf


def test_hash_ok(fake_guide) -> None:
    fake_guide.write_bytes(b"good")
    build_data.ensure_guides()


def test_hash_mismatch_refused(fake_guide) -> None:
    fake_guide.write_bytes(b"new edition")
    with pytest.raises(click.ClickException, match="PSYMAP_ALLOW_PDF_HASH_MISMATCH"):
        build_data.ensure_guides()


def test_hash_mismatch_allowed(fake_guide, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_guide.write_bytes(b"new edition")
    monkeypatch.setenv("PSYMAP_ALLOW_PDF_HASH_MISMATCH", "1")
    build_data.ensure_guides()


def test_missing_pdf_without_download(fake_guide) -> None:
    with pytest.raises(click.ClickException, match="PSYMAP_DOWNLOAD_PDFS"):
        build_data.ensure_guides()


def test_missing_pdf_downloaded(fake_guide, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PSYMAP_DOWNLOAD_PDFS", "1")
    monkeypatch.setattr(build_data, "download_guide", lambda dept: fake_guide.write_bytes(b"good"))
    build_data.ensure_guides()
    assert fake_guide.read_bytes() == b"good"


@pytest.fixture
def local_communes(tmp_path, monkeypatch: pytest.MonkeyPatch):
    """Point COMMUNES_FILE to a temporary copy holding one commune."""
    path = tmp_path / "communes.json"
    path.write_text(json.dumps({"91": [{"nom": "Old", "code": "91001", "codesPostaux": []}]}), encoding="utf-8")
    monkeypatch.setattr(build_data, "COMMUNES_FILE", path)
    monkeypatch.setattr(build_data, "ROOT", tmp_path)
    monkeypatch.delenv("PSYMAP_ALLOW_LOCAL_COMMUNES", raising=False)
    return path


def offline() -> dict:
    raise urllib.error.URLError("offline")


def test_communes_fetch_refreshes_local_copy(local_communes, monkeypatch: pytest.MonkeyPatch) -> None:
    fresh = {"91": [{"nom": "New", "code": "91001", "codesPostaux": []}]}
    monkeypatch.setattr(build_data, "fetch_official_communes", lambda: fresh)
    assert build_data.load_communes() == fresh
    assert json.loads(local_communes.read_text(encoding="utf-8")) == fresh


def test_communes_offline_refused(local_communes, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(build_data, "fetch_official_communes", offline)
    with pytest.raises(click.ClickException, match="PSYMAP_ALLOW_LOCAL_COMMUNES"):
        build_data.load_communes()


def test_communes_offline_fallback(local_communes, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(build_data, "fetch_official_communes", offline)
    monkeypatch.setenv("PSYMAP_ALLOW_LOCAL_COMMUNES", "1")
    assert build_data.load_communes()["91"][0]["nom"] == "Old"


def test_serve_sends_no_cache(tmp_path) -> None:
    """Regression: without Cache-Control a phone kept an old style.css after
    an update (new HTML, old CSS: blue theme and a broken top bar)."""
    import functools
    import http.server
    import threading
    import urllib.request

    (tmp_path / "style.css").write_text("body{}", encoding="utf-8")
    handler = functools.partial(build_data.NoCacheHandler, directory=str(tmp_path))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{httpd.server_port}/style.css") as resp:
                assert resp.headers["Cache-Control"] == "no-cache"
        finally:
            httpd.shutdown()
