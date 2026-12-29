"""
Tests of the Wayback capture queue (parser/archive.py): the pending log and
the rewriting of a data/sources/*.json entry once its capture is taken. No
network: the requests to the Wayback Machine are replaced by stubs.

Written with Claude Code.
"""

import hashlib

import pytest

import archive
from archive import pin, read_log, sync_log, write_log
from pdf_sources import dump_sources, read_sources

SHA0 = "0" * 64
ENTRIES = {
    key: {"url": f"https://x.fr/{key}", "archive_pending": True, "sha256": SHA0, "file": f"{key}.html"}
    for key in ("a", "b")
}


def sources_dir(tmp_path):
    """A data/sources directory holding ENTRIES in 75.json, and an other file."""
    directory = tmp_path / "sources"
    directory.mkdir()
    (directory / "75.json").write_text(dump_sources(ENTRIES), encoding="utf-8")
    (directory / "multi.json").write_text(dump_sources({"c": {"url": "https://x.fr/c"}}), encoding="utf-8")
    return directory


def test_log_round_trip(tmp_path):
    log = tmp_path / "pending.local.md"
    rows = sync_log([], {"a": "https://x.fr/a?p=1&q=2"}, {"a"}, "2026-12-23 00:40")
    write_log(log, rows)
    assert read_log(log) == rows == [
        {"key": "a", "url": "https://x.fr/a?p=1&q=2", "added": "2026-12-23 00:40", "last check": "-", "attempts": "0", "last result": "-"}
    ]



def test_write_log_keeps_a_symlink(tmp_path):
    target = tmp_path / "main" / "pending.local.md"
    target.parent.mkdir()
    write_log(target, [])
    link = tmp_path / "pending.local.md"
    link.symlink_to(target)
    rows = sync_log([], {"a": "https://x.fr/a"}, {"a"}, "2026-12-29 01:00")
    write_log(link, rows)
    assert link.is_symlink() and read_log(target) == rows

def test_pin_keeps_the_field_order():
    out = pin(ENTRIES["b"], "20261223004012", "b" * 64)
    assert list(out) == ["url", "archive", "pinned", "sha256", "file"]
    assert out["archive"] == "https://web.archive.org/web/20261223004012id_/https://x.fr/b" and out["sha256"] == "b" * 64


def test_pin_refuses_an_entry_already_pinned():
    once = pin(ENTRIES["a"], "20261223004012", "a" * 64)
    with pytest.raises(ValueError):
        pin(once, "20261223004012", "a" * 64)


def test_archive_pending_pins_captured_pages_and_logs_the_others(tmp_path, monkeypatch):
    directory = sources_dir(tmp_path)
    sources = read_sources(directory)[0]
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
        sources=sources, sources_dir=directory, log=log, local_path=lambda k: tmp_path / f"{k}.html", hours=1, pause=4000
    )
    assert pinned == 1
    assert (tmp_path / "a.html").read_bytes() == b"<html>a</html>"
    # Only "a" changed, rewritten in its own file with the same dump format.
    after = read_sources(directory)[0]
    assert after["a"] == pin(ENTRIES["a"], "20261223004012", hashlib.sha256(b"<html>a</html>").hexdigest())
    assert after["b"] == ENTRIES["b"] and after["c"] == {"url": "https://x.fr/c"}
    assert (directory / "75.json").read_text(encoding="utf-8") == dump_sources({"a": after["a"], "b": ENTRIES["b"]})
    [row] = read_log(log)
    assert (row["key"], row["attempts"], row["last result"]) == ("b", "2", "SPN failed")


def test_watch_rows_are_captured_but_not_pinned(tmp_path, monkeypatch):
    directory = sources_dir(tmp_path)
    before = {p.name: p.read_text(encoding="utf-8") for p in directory.iterdir()}
    log = tmp_path / "pending.local.md"
    archive.watch(log, "street-tool", "https://x.fr/tool")
    monkeypatch.setattr(archive, "capture_since", lambda url, since: None)
    monkeypatch.setattr(archive, "save_page_now", lambda url: "20261223004012")
    monkeypatch.setattr(archive.time, "sleep", lambda s: None)
    pinned = archive.archive_pending(
        sources={}, sources_dir=directory, log=log, local_path=lambda k: tmp_path / k, hours=1, pause=0
    )
    assert pinned == 0 and {p.name: p.read_text(encoding="utf-8") for p in directory.iterdir()} == before
    [row] = read_log(log)
    assert (row["key"], row["attempts"], row["last result"]) == ("street-tool", "1", "captured 20261223004012")


def test_form_answers_are_never_sent_to_save_page_now(tmp_path, monkeypatch):
    # A capture of the URL of a form answer would hold the empty form, and
    # pinning it would replace the transcribed rows' file.
    directory = tmp_path / "sources"
    directory.mkdir()
    entry = {**ENTRIES["a"], "form": True}
    (directory / "71.json").write_text(dump_sources({"a": entry}), encoding="utf-8")
    log = tmp_path / "pending.local.md"
    asked = []
    monkeypatch.setattr(archive, "capture_since", lambda url, since: asked.append(url))
    monkeypatch.setattr(archive, "save_page_now", lambda url: asked.append(url) or "20261223004012")
    pinned = archive.archive_pending(
        sources=read_sources(directory)[0], sources_dir=directory, log=log, local_path=lambda k: tmp_path / k, hours=1, pause=0
    )
    assert pinned == 0 and asked == [] and read_sources(directory)[0]["a"] == entry
