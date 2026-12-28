"""
Tests of the loader of the downloaded documents (parser/pdf_sources.py,
data/sources/*.json): a key in two files is refused, and every file is in
the format `build_data.py archive` writes back.

Written with Claude Code.
"""

import re

import pytest

from departments import DEPT_NAMES
from paths import SOURCES_DIR
from pdf_sources import PDF_SOURCES, dump_sources, read_source_file, read_sources, update_source

# Fields every entry has, and the only other ones it may have.
REQUIRED = {"name", "title", "edition", "url", "sha256", "file"}
OPTIONAL = {"doc", "note", "archive", "pinned", "archive_pending", "keep_finess", "append", "first", "replace", "scanned", "drops", "form", "decisive"}
FILES = sorted(SOURCES_DIR.glob("*.json"))


def write(directory, name, entries):
    directory.mkdir(exist_ok=True)
    (directory / name).write_text(dump_sources(entries), encoding="utf-8")


def test_a_key_in_two_files_is_refused(tmp_path):
    write(tmp_path, "13.json", {"k": {"url": "a"}})
    write(tmp_path, "84.json", {"k": {"url": "b"}})
    with pytest.raises(ValueError, match="k is in both 13.json and 84.json"):
        read_sources(tmp_path)


def test_a_key_twice_in_one_file_is_refused(tmp_path):
    (tmp_path / "13.json").write_text('{"k": {"url": "a"}, "k": {"url": "b"}}', encoding="utf-8")
    with pytest.raises(ValueError, match="written twice"):
        read_sources(tmp_path)


def test_update_source_rewrites_only_its_file(tmp_path):
    write(tmp_path, "13.json", {"a": {"url": "a"}, "b": {"url": "b"}})
    write(tmp_path, "84.json", {"c": {"url": "c"}})
    before = (tmp_path / "84.json").read_text(encoding="utf-8")
    update_source("a", lambda e: e | {"keep_finess": True}, tmp_path)
    assert read_source_file(tmp_path / "13.json") == {"a": {"url": "a", "keep_finess": True}, "b": {"url": "b"}}
    assert (tmp_path / "84.json").read_text(encoding="utf-8") == before


def test_the_table_is_every_file():
    assert FILES and sum(len(read_source_file(p)) for p in FILES) == len(PDF_SOURCES)


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_source_file_is_valid(path):
    """Named after a department (or multi.json), written as dump_sources
    writes it (so a pin rewrites nothing else), with the known fields."""
    assert path.stem in DEPT_NAMES or path.stem == "multi"
    text = path.read_text(encoding="utf-8")
    entries = read_source_file(path)
    assert text == dump_sources(entries)
    for key, entry in entries.items():
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]*", key), key
        assert REQUIRED <= set(entry) <= REQUIRED | OPTIONAL, (key, set(entry) - REQUIRED - OPTIONAL)
        assert all(isinstance(entry[f], str) for f in REQUIRED | {"doc", "note", "archive", "pinned"} if f in entry), key
        assert all(entry[f] is True for f in OPTIONAL - {"doc", "note", "archive", "pinned", "drops"} if f in entry), key
        # Names of structures by sector code (sector_assembly.drop_structures).
        assert all(isinstance(names, list) and all(isinstance(n, str) for n in names) for names in entry.get("drops", {}).values()), key
        # A pending page has no capture yet, a captured one is not pending.
        assert ("archive_pending" in entry) != ("archive" in entry) or "pinned" not in entry, key
        # A form answer is never captured (archive.pending_sources), so it stays pending.
        assert "form" not in entry or "archive_pending" in entry, key
