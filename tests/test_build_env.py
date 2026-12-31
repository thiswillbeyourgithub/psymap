"""
Tests of the build guards driven by environment variables (build_data.py,
source_files.py, official_communes.py, site_files.py):
PDF hash check, PDF download switch (and its retries), optional GHU Paris
guide, local communes fallback, umami
analytics settings (site-config.js), and the local web server.

They never touch the network nor the real PDFs: GUIDES paths and the fetch
function are monkeypatched onto temporary files (and PDF_SOURCES emptied).
"""

import gzip
import hashlib
import http.client
import json
import urllib.error
import urllib.request

import click
import pytest

pytest.importorskip("fitz")  # build_data imports pymupdf at module level
import build_data  # noqa: E402
import downloads  # noqa: E402
import guides  # noqa: E402
import official_communes  # noqa: E402
import site_files  # noqa: E402
import source_files  # noqa: E402


@pytest.fixture(autouse=True)
def no_retry_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip the pause of downloads.get between attempts, so retries cost no test time."""
    monkeypatch.setattr(downloads.time, "sleep", lambda seconds: None)


@pytest.mark.parametrize(
    "value,expected",
    [("1", True), ("TRUE", True), (" yes ", True), ("on", True), ("0", False), ("false", False), ("", False)],
)
def test_env_flag(monkeypatch: pytest.MonkeyPatch, value: str, expected: bool) -> None:
    monkeypatch.setenv("PSYMAP_TEST_FLAG", value)
    assert source_files.env_flag("PSYMAP_TEST_FLAG") is expected


def test_env_flag_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PSYMAP_TEST_FLAG", raising=False)
    assert source_files.env_flag("PSYMAP_TEST_FLAG") is False


@pytest.fixture
def fake_guide(tmp_path, monkeypatch: pytest.MonkeyPatch):
    """A single fake guide "75" whose expected hash is the one of b"good"."""
    pdf = tmp_path / "75.pdf"
    monkeypatch.setattr(source_files, "PDF_DIR", tmp_path)
    monkeypatch.setattr(source_files, "guide_path", lambda dept: tmp_path / f"{dept}.pdf")
    good = "770e607624d689265ca6c44884d0807d9b054d23c473c106c72be9de08b7376c"  # sha256(b"good")
    monkeypatch.setattr(source_files, "GUIDES", {"75": {"url": "http://example.invalid/75.pdf", "sha256": good}})
    monkeypatch.setattr(source_files, "PDF_SOURCES", {})
    for var in ("PSYMAP_DOWNLOAD_PDFS", "PSYMAP_ALLOW_PDF_HASH_MISMATCH"):
        monkeypatch.delenv(var, raising=False)
    return pdf


def test_hash_ok(fake_guide) -> None:
    fake_guide.write_bytes(b"good")
    source_files.ensure_pdfs()


def test_hash_mismatch_refused(fake_guide) -> None:
    fake_guide.write_bytes(b"new edition")
    with pytest.raises(click.ClickException, match="PSYMAP_ALLOW_PDF_HASH_MISMATCH"):
        source_files.ensure_pdfs()


def test_hash_mismatch_allowed(fake_guide, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_guide.write_bytes(b"new edition")
    monkeypatch.setenv("PSYMAP_ALLOW_PDF_HASH_MISMATCH", "1")
    source_files.ensure_pdfs()


def test_missing_pdf_without_download(fake_guide) -> None:
    with pytest.raises(click.ClickException, match="PSYMAP_DOWNLOAD_PDFS"):
        source_files.ensure_pdfs()


def test_missing_pdf_downloaded(fake_guide, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PSYMAP_DOWNLOAD_PDFS", "1")
    monkeypatch.setattr(source_files, "fetch_pdf", lambda *, url, path: path.write_bytes(b"good"))
    source_files.ensure_pdfs()
    assert fake_guide.read_bytes() == b"good"


class FakeResponse:
    """Minimal urlopen() result: a context manager whose read() gives a body."""

    def __init__(self, body: bytes, length: int | None = None, encoding: str | None = None) -> None:
        self.body = body
        # Content-Length header, absent unless given (the case of servers
        # that stream without announcing a size).
        self.headers = {} if length is None else {"Content-Length": str(length)}
        if encoding is not None:
            self.headers["Content-Encoding"] = encoding

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def test_fetch_pdf_retries_a_cut_download(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The GHU server sometimes stops mid-body (IncompleteRead): the next
    # attempt must succeed and the cut body must never be written.
    calls = []

    def urlopen(req, timeout):
        calls.append(req.get_header("User-agent"))
        if len(calls) == 1:
            raise http.client.IncompleteRead(b"partial", 10)
        return FakeResponse(b"full")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    path = tmp_path / "sub" / "g.pdf"
    source_files.fetch_pdf(url="http://example.invalid/g.pdf", path=path)
    assert path.read_bytes() == b"full"
    assert calls == [downloads.BROWSER_UA] * 2


def test_fetch_bytes_retries_a_silently_short_body(monkeypatch: pytest.MonkeyPatch) -> None:
    # The Wayback Machine sometimes ends a body early without an error: a
    # body shorter than its Content-Length must be retried, not hashed.
    bodies = [FakeResponse(b"fu", length=4), FakeResponse(b"full", length=4)]
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout: bodies.pop(0))
    assert source_files.fetch_bytes(url="http://example.invalid/g.pdf") == b"full"
    assert bodies == []


def test_fetch_bytes_decompresses_a_gzip_encoded_body(monkeypatch: pytest.MonkeyPatch) -> None:
    # Wayback serves some captures gzip-encoded even unasked: the local copy
    # (and its sha256) must be the page, not the transport encoding.
    packed = gzip.compress(b"<html>CMP</html>")
    reply = FakeResponse(packed, length=len(packed), encoding="gzip")
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout: reply)
    assert source_files.fetch_bytes(url="http://example.invalid/p.html") == b"<html>CMP</html>"


def test_fetch_pdf_gives_up(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    def urlopen(req, timeout):
        raise urllib.error.URLError("down")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    path = tmp_path / "g.pdf"
    with pytest.raises(OSError, match="download failed"):
        source_files.fetch_pdf(url="http://example.invalid/g.pdf", path=path, attempts=2)
    assert not path.exists()


@pytest.fixture
def local_communes(tmp_path, monkeypatch: pytest.MonkeyPatch):
    """Point COMMUNES_FILE to a temporary copy holding one commune."""
    path = tmp_path / "communes.json"
    path.write_text(json.dumps({"91": [{"nom": "Old", "code": "91001", "codesPostaux": []}]}), encoding="utf-8")
    monkeypatch.setattr(official_communes, "COMMUNES_FILE", path)
    monkeypatch.setattr(official_communes, "ROOT", tmp_path)
    monkeypatch.delenv("PSYMAP_ALLOW_LOCAL_COMMUNES", raising=False)
    return path


def offline() -> dict:
    raise urllib.error.URLError("offline")


def test_communes_fetch_refreshes_local_copy(local_communes, monkeypatch: pytest.MonkeyPatch) -> None:
    fresh = {"91": [{"nom": "New", "code": "91001", "codesPostaux": []}]}
    monkeypatch.setattr(official_communes, "fetch_official_communes", lambda: fresh)
    assert official_communes.load_communes() == fresh
    assert json.loads(local_communes.read_text(encoding="utf-8")) == fresh


def test_communes_offline_refused(local_communes, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(official_communes, "fetch_official_communes", offline)
    with pytest.raises(click.ClickException, match="PSYMAP_ALLOW_LOCAL_COMMUNES"):
        official_communes.load_communes()


def test_communes_offline_fallback(local_communes, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(official_communes, "fetch_official_communes", offline)
    monkeypatch.setenv("PSYMAP_ALLOW_LOCAL_COMMUNES", "1")
    assert official_communes.load_communes()["91"][0]["nom"] == "Old"


def fetch_from_site_handler(directory, path: str, generated: dict | None = None) -> tuple[dict, bytes]:
    """GET `path` from a SiteHandler serving `directory`; (headers, body)."""
    import functools
    import http.server
    import threading
    import urllib.request

    handler = functools.partial(site_files.SiteHandler, directory=str(directory), generated=generated)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{httpd.server_port}{path}") as resp:
                return dict(resp.headers), resp.read()
        finally:
            httpd.shutdown()


def test_serve_sends_no_cache(tmp_path) -> None:
    """Regression: without Cache-Control a phone kept an old style.css after
    an update (new HTML, old CSS: blue theme and a broken top bar)."""
    (tmp_path / "style.css").write_text("body{}", encoding="utf-8")
    headers, _ = fetch_from_site_handler(tmp_path, "/style.css")
    assert headers["Cache-Control"] == "no-cache"


def test_serve_site_config_from_memory(tmp_path) -> None:
    """site-config.js comes from the environment, not from a file in web/."""
    generated = {"/site-config.js": ("text/javascript; charset=utf-8", b"window.X = 1;\n")}
    headers, body = fetch_from_site_handler(tmp_path, "/site-config.js?v=1", generated=generated)
    assert body == b"window.X = 1;\n"
    assert headers["Content-Type"].startswith("text/javascript")
    assert headers["Cache-Control"] == "no-cache"


def test_generate_refuses_web_dir(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The generated files are deploy-time output: never written into web/,
    where git would see them as untracked or modified files."""
    from click.testing import CliRunner

    monkeypatch.setattr(build_data, "WEB_DIR", tmp_path)
    result = CliRunner().invoke(build_data.cli, ["generate", "--out", str(tmp_path)])
    assert result.exit_code != 0 and "outside web/" in result.output


def test_serve_manifest_mime_type(tmp_path) -> None:
    """The PWA manifest gets its own MIME type, not application/octet-stream."""
    (tmp_path / "manifest.webmanifest").write_text("{}", encoding="utf-8")
    headers, _ = fetch_from_site_handler(tmp_path, "/manifest.webmanifest")
    # SimpleHTTPRequestHandler spells it "Content-type", and the dict of
    # fetch_from_site_handler is case sensitive.
    assert headers["Content-type"] == "application/manifest+json"


URL = "https://u.example.org/getinfo"
ID = "02fbf761-2e5a-43b7-999c-f6c078c39bd2"


def site_config(monkeypatch: pytest.MonkeyPatch, **env: str) -> dict:
    """PSYMAP_CONFIG produced by site_config_js with only `env` set."""
    for name in ("PSYMAP_UMAMI_URL", "PSYMAP_UMAMI_WEBSITE_ID", "PSYMAP_UMAMI_DNT"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    js = site_files.site_config_js(build_data.__version__)
    prefix = "window.PSYMAP_CONFIG = "
    line = next(l for l in js.splitlines() if l.startswith(prefix))
    return json.loads(line[len(prefix) : -1])


def test_site_config_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    assert site_config(monkeypatch) == {"version": build_data.__version__}


def test_site_config_version_format() -> None:
    """The top bar shows __version__ as is: keep it a plain X.Y.Z."""
    import re

    assert re.fullmatch(r"\d+\.\d+\.\d+", build_data.__version__)


@pytest.mark.parametrize("dnt,expected", [(None, "true"), ("1", "true"), ("false", "false"), ("0", "false")])
def test_site_config_enabled(monkeypatch: pytest.MonkeyPatch, dnt, expected: str) -> None:
    env = {"PSYMAP_UMAMI_URL": URL, "PSYMAP_UMAMI_WEBSITE_ID": ID}
    if dnt is not None:
        env["PSYMAP_UMAMI_DNT"] = dnt
    assert site_config(monkeypatch, **env) == {
        "version": build_data.__version__,
        "umami": {"url": URL, "websiteId": ID, "dnt": expected},
    }


@pytest.mark.parametrize(
    "env",
    [
        {"PSYMAP_UMAMI_URL": URL},  # id missing
        {"PSYMAP_UMAMI_WEBSITE_ID": ID},  # URL missing
        {"PSYMAP_UMAMI_URL": "javascript:alert(1)", "PSYMAP_UMAMI_WEBSITE_ID": ID},
        {"PSYMAP_UMAMI_URL": 'https://u.example.org/x"><script>', "PSYMAP_UMAMI_WEBSITE_ID": ID},
        {"PSYMAP_UMAMI_URL": URL, "PSYMAP_UMAMI_WEBSITE_ID": "id with spaces"},
        {"PSYMAP_UMAMI_URL": URL, "PSYMAP_UMAMI_WEBSITE_ID": ID, "PSYMAP_UMAMI_DNT": "maybe"},
    ],
)
def test_site_config_refuses_bad_values(monkeypatch: pytest.MonkeyPatch, env: dict) -> None:
    with pytest.raises(click.ClickException):
        site_config(monkeypatch, **env)


def csp_meta(html: str) -> str:
    """Content of the Content-Security-Policy <meta> of a page."""
    m = site_files.CSP_META_RE.search(html)
    assert m, "no Content-Security-Policy meta"
    return m.group(2)


def test_pages_hold_the_csp() -> None:
    """The tracked pages carry csp_policy() without analytics, the single
    source of the policy: edit csp_policy, then the three metas."""
    for rel in site_files.CSP_PAGES:
        assert csp_meta((build_data.WEB_DIR / rel).read_text(encoding="utf-8")) == site_files.csp_policy(), rel


def test_csp_allows_the_geocoder() -> None:
    """GEOCODER_ORIGIN (connect-src) is the origin of web/app.js GEOCODER:
    a new geocoder address must also change the policy."""
    import re

    app = (build_data.WEB_DIR / "app.js").read_text(encoding="utf-8")
    geocoder = re.search(r'const GEOCODER = "([^"]+)"', app).group(1)
    assert geocoder.startswith(site_files.GEOCODER_ORIGIN + "/")
    assert f"connect-src 'self' {site_files.GEOCODER_ORIGIN}" in site_files.csp_policy()


def test_csp_policy_with_analytics() -> None:
    policy = site_files.csp_policy("https://u.example.org")
    assert "script-src 'self' https://u.example.org;" in policy
    assert "connect-src 'self' https://data.geopf.fr https://u.example.org;" in policy
    # Never inline scripts nor eval.
    assert "unsafe-eval" not in policy and "script-src 'self' 'unsafe-inline'" not in policy


def test_page_with_csp_needs_one_meta() -> None:
    page = '<head><meta http-equiv="Content-Security-Policy" content="old"></head>'
    assert csp_meta(site_files.page_with_csp(page, "new")) == "new"
    with pytest.raises(click.ClickException):
        site_files.page_with_csp("<head></head>", "new")
    with pytest.raises(click.ClickException):
        site_files.page_with_csp(page + page, "new")


@pytest.fixture
def no_markdown(monkeypatch: pytest.MonkeyPatch) -> None:
    """generated_files without the Markdown pages (they need web/data.jsonl)."""
    monkeypatch.setattr(site_files, "markdown_pages", lambda: {"llms.txt": "# psymap\n"})


def test_generated_files_without_analytics(monkeypatch: pytest.MonkeyPatch, no_markdown) -> None:
    """No analytics: the pages of web/ are served as they are."""
    site_config(monkeypatch)
    files = site_files.generated_files(build_data.__version__)
    assert set(files) == {"site-config.js", "changelog.json", "llms.txt"}
    # The release notes of the "Nouveautés" window, newest first.
    ctype, body = files["changelog.json"]
    assert ctype == "application/json"
    assert json.loads(body)[0]["version"] == build_data.__version__


def test_generated_files_add_the_umami_origin(monkeypatch: pytest.MonkeyPatch, no_markdown) -> None:
    """With analytics, every page gets the umami origin in its policy,
    otherwise the browser would block the tracker script."""
    site_config(monkeypatch, PSYMAP_UMAMI_URL=URL, PSYMAP_UMAMI_WEBSITE_ID=ID)
    files = site_files.generated_files(build_data.__version__)
    for rel in site_files.CSP_PAGES:
        ctype, body = files[rel]
        assert ctype.startswith("text/html")
        assert csp_meta(body.decode("utf-8")) == site_files.csp_policy("https://u.example.org"), rel
    paths = site_files.served_paths(files)
    assert paths["/"] is paths["/index.html"] and paths["/status/"] is paths["/status/index.html"]
    assert paths["/llms.txt"] is files["llms.txt"]


def test_required_pdfs_cover_every_source() -> None:
    # The Psycom guides and the Hauts-de-France documents go through the same
    # download and hash check: none may be left out of required_pdfs.
    labels = set(source_files.required_pdfs())
    assert labels == set(guides.GUIDES) | set(source_files.PDF_SOURCES)
    for path, meta in source_files.required_pdfs().values():
        assert meta["url"].startswith("https://") and len(meta["sha256"]) == 64, path


def test_every_cited_source_has_an_archive() -> None:
    # Every document cited by the app must have a Wayback Machine copy of the
    # pinned file ("id_" form, the raw PDF), in case the publisher removes
    # A page Save Page Now could not capture yet is "archive_pending" and
    # has no archive (pdf_sources docstring) until its capture is pinned.
    for label, (_, meta) in source_files.required_pdfs().items():
        if meta.get("archive_pending"):
            assert "archive" not in meta and "pinned" not in meta, label
            continue
        assert meta["archive"].startswith("https://web.archive.org/web/"), label
        assert meta["archive"].endswith("id_/" + meta["url"]), label


def test_pending_archive_source_without_its_file_is_skipped(tmp_path, monkeypatch) -> None:
    # Its live page cannot give the pinned file back: no download, no error.
    monkeypatch.setattr(source_files, "fetch_pdf", lambda **kw: pytest.fail("fetched"))
    source_files.get_pdf(label="p", path=tmp_path / "p.html", meta={"url": "u", "sha256": "0" * 64, "archive_pending": True})


def test_source_status(tmp_path) -> None:
    # One copy per verdict: the local file and the URL are the pinned file,
    # the archive is another file.
    meta = {"url": "u", "archive": "a", "sha256": hashlib.sha256(b"good").hexdigest()}
    path = tmp_path / "g.pdf"
    path.write_bytes(b"good")
    bodies = {"u": b"good", "a": b"cut"}
    status = source_files.source_status(meta=meta, path=path, fetch=lambda url: bodies[url])
    assert status == {"local": "ok", "url": "ok", "archive": f"different ({hashlib.sha256(b'cut').hexdigest()[:8]}...)"}


def test_source_status_web_page(tmp_path) -> None:
    # A web page is pinned to its Wayback capture: its live copy (another
    # body at every load) only has to answer, the capture must match.
    meta = {"url": "u", "archive": "a", "pinned": "archive", "sha256": hashlib.sha256(b"capture").hexdigest()}
    path = tmp_path / "p.html"
    path.write_bytes(b"capture")
    bodies = {"u": b"live, with today's cookies banner", "a": b"capture"}
    status = source_files.source_status(meta=meta, path=path, fetch=lambda url: bodies[url])
    assert status == {"local": "ok", "url": "ok", "archive": "ok"}
    bodies["a"] = b"other capture"
    assert source_files.source_status(meta=meta, path=path, fetch=lambda url: bodies[url])["archive"].startswith("different")


def test_source_status_unreachable_and_missing(tmp_path) -> None:
    # A dead URL is reported, not raised, so one check covers every source;
    # no local copy and no "archive" entry are both "missing".
    def fetch(url):
        raise OSError("HTTP Error 404")

    meta = {"url": "u", "sha256": "0" * 64}
    status = source_files.source_status(meta=meta, path=tmp_path / "none.pdf", fetch=fetch)
    assert status == {"local": "missing", "url": "unreachable (HTTP Error 404)", "archive": "missing"}


def test_official_communes_order(monkeypatch: pytest.MonkeyPatch) -> None:
    # Appending a department must not renumber the IDF communes (streets
    # refer to them by index, data.jsonl must be a prefix of the list for
    # france.jsonl to be appended): IDF first, then Hauts-de-France, then the
    # rest, whatever the API order. Paris, Marseille and Lyon are replaced by
    # their arrondissements, overseas departments are left out except those of
    # dom_tables.py (974 then 971, last).
    def c(code: str, nom: str) -> dict:
        return {"nom": nom, "code": code, "codesPostaux": [], "codeDepartement": code[:2]}

    communes = [c("01001", "A"), c("13055", "Marseille"), c("60057", "B"), c("75056", "Paris"), c("77001", "C"), {**c("97101", "D"), "codeDepartement": "971"}, {**c("97209", "M"), "codeDepartement": "972"}, {**c("97411", "E"), "codeDepartement": "974"}]
    arrondissements = [c("13201", "Marseille 1er Arrondissement"), c("75101", "Paris 1er Arrondissement")]

    def urlopen(url: str, timeout: int) -> FakeResponse:
        body = arrondissements if "arrondissement-municipal" in url else communes
        return FakeResponse(json.dumps(body).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    out = official_communes.fetch_official_communes()
    order = [x["code"] for d in out.values() for x in d]
    assert order == ["75101", "77001", "60057", "01001", "13201", "97411", "97101"]
    assert list(out)[: len(guides.GUIDES) + len(official_communes.HDF_DEPTS)] == [*guides.GUIDES, *official_communes.HDF_DEPTS]
    assert "972" not in out and all("codeDepartement" not in x for d in out.values() for x in d)


def test_fetch_geocode_uses_overrides_of_expanded_names(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """data/geocode-overrides.csv names the printed structures ("CMP Javel")
    while the built data has uniform acronyms ("CMP (centre
    médico-psychologique) Javel"): fetch-geocode must still send the
    override query, else it rewrites data/geocoded-addresses.csv without it."""
    from click.testing import CliRunner

    out = tmp_path / "data.jsonl"
    out.write_text("", encoding="utf-8")
    address = "1, rue du 23eme Ri, 75015 Paris"
    built = {"sectors": {"75G16": {"d": "75", "st": [{"n": "CMP (centre médico-psychologique) Javel", "a": address}]}}, "units": []}
    sent = []
    monkeypatch.setattr(build_data, "OUT_FILE", out)
    monkeypatch.setattr(build_data, "FRANCE_FILE", tmp_path / "missing.jsonl")
    monkeypatch.setattr(build_data, "read_data", lambda path: built)
    monkeypatch.setattr(build_data, "read_positions", dict)
    monkeypatch.setattr(build_data, "read_towns", dict)
    monkeypatch.setattr(build_data, "read_overrides", lambda: {("75G16", "CMP Javel", address): "1 rue du 23e RI 75015 Paris"})
    monkeypatch.setattr(build_data, "geocode", lambda todo: sent.extend(todo) or [])
    monkeypatch.setattr(build_data, "write_positions", lambda positions: None)
    result = CliRunner().invoke(build_data.cli, ["fetch-geocode"])
    assert result.exit_code == 0, result.output
    assert sent == [("75", "1 rue du 23e RI 75015 Paris")]
