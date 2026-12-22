"""
Tests of the Wayback capture queue (parser/archive.py): the pending log and
the rewriting of a pdf_sources.py entry once its capture is taken. No
network: the requests to the Wayback Machine are replaced by stubs.

Written with Claude Code.
"""

import hashlib

import archive
from archive import pin, read_log, sync_log, write_log
from pdf_sources import PDF_SOURCES

SHA0 = "0" * 64
ENTRY = f'''PDF_SOURCES = {{
    "a": {{
        "url": "https://x.fr/a",
        "archive_pending": True,
        "sha256": "{SHA0}",
        "file": "a.html",
    }},
    "b": {{
        "url": "https://x.fr/b",
        "archive_pending": True,
        "sha256": "{SHA0}",
        "file": "b.html",
    }},
}}
'''


def test_log_round_trip(tmp_path):
    log = tmp_path / "pending.local.md"
    rows = sync_log([], {"a": "https://x.fr/a?p=1&q=2"}, {"a"}, "2026-12-23 00:40")
    write_log(log, rows)
    assert read_log(log) == rows == [
        {"key": "a", "url": "https://x.fr/a?p=1&q=2", "added": "2026-12-23 00:40", "last check": "-", "attempts": "0", "last result": "-"}
    ]


def test_pin_only_touches_its_entry():
    out = pin(ENTRY, "b", "20261223004012", "b" * 64)
    assert out.count('"archive_pending": True,') == 1
    assert '"archive": "https://web.archive.org/web/20261223004012id_/https://x.fr/b",\n        "pinned": "archive",' in out
    assert out.count(SHA0) == 1 and "b" * 64 in out


def test_pin_refuses_an_entry_already_pinned():
    once = pin(ENTRY, "a", "20261223004012", "a" * 64)
    try:
        pin(once, "a", "20261223004012", "a" * 64)
    except ValueError:
        return
    raise AssertionError("pinning twice should fail")


def test_pin_matches_the_real_table():
    # The regex of pin must find the entries as pdf_sources.py writes them.
    text = (archive.Path(archive.__file__).parent / "pdf_sources.py").read_text(encoding="utf-8")
    key = next(k for k, m in PDF_SOURCES.items() if m.get("archive_pending"))
    assert f'"{key}"' in pin(text, key, "20261223004012", "c" * 64).split('"archive": "https://web.archive.org/web/20261223004012id_/')[0]


def test_archive_pending_pins_captured_pages_and_logs_the_others(tmp_path, monkeypatch):
    sources_file = tmp_path / "pdf_sources.py"
    sources_file.write_text(ENTRY, encoding="utf-8")
    sources = {"a": {"url": "https://x.fr/a", "archive_pending": True}, "b": {"url": "https://x.fr/b", "archive_pending": True}}
    log = tmp_path / "pending.local.md"
    monkeypatch.setattr(archive, "capture_since", lambda url, since: None)
    monkeypatch.setattr(archive, "save_page_now", lambda url: "20261223004012" if url.endswith("/a") else None)
    monkeypatch.setattr(archive, "get", lambda url, timeout=120: b"<html>a</html>")
    # A fake clock: each sleep moves it on. One hour of run, rounds an hour
    # and a bit apart, so the second round is the last one.
    clock = [0.0]
    monkeypatch.setattr(archive.time, "time", lambda: clock[0])
    monkeypatch.setattr(archive.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))
    pinned = archive.archive_pending(
        sources=sources, sources_file=sources_file, log=log, local_path=lambda k: tmp_path / f"{k}.html", hours=1, pause=4000
    )
    assert pinned == 1
    assert (tmp_path / "a.html").read_bytes() == b"<html>a</html>"
    text = sources_file.read_text(encoding="utf-8")
    assert hashlib.sha256(b"<html>a</html>").hexdigest() in text and text.count('"archive_pending": True,') == 1
    [row] = read_log(log)
    assert (row["key"], row["attempts"], row["last result"]) == ("b", "2", "SPN failed")


def test_watch_rows_are_captured_but_not_pinned(tmp_path, monkeypatch):
    sources_file = tmp_path / "pdf_sources.py"
    sources_file.write_text(ENTRY, encoding="utf-8")
    log = tmp_path / "pending.local.md"
    archive.watch(log, "street-tool", "https://x.fr/tool")
    monkeypatch.setattr(archive, "capture_since", lambda url, since: None)
    monkeypatch.setattr(archive, "save_page_now", lambda url: "20261223004012")
    monkeypatch.setattr(archive.time, "sleep", lambda s: None)
    pinned = archive.archive_pending(
        sources={}, sources_file=sources_file, log=log, local_path=lambda k: tmp_path / k, hours=1, pause=0
    )
    assert pinned == 0 and sources_file.read_text(encoding="utf-8") == ENTRY
    [row] = read_log(log)
    assert (row["key"], row["attempts"], row["last result"]) == ("street-tool", "1", "captured 20261223004012")
