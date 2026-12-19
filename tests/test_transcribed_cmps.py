"""
The CMPs transcribed from web pages (data/transcribed-cmps.csv, transcribed_cmps.py): each
row must be found in the pinned capture of its page, so a typo, a row of
another page or a capture replaced without review fails here.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from finess_parser import norm  # noqa: E402
from pdf_sources import PDF_SOURCES, source_path  # noqa: E402
from transcribed_cmps import page_text, read_transcribed_rows  # noqa: E402

ROWS = read_transcribed_rows()
SOURCES = sorted({key for key, _ in ROWS})


def test_sources_are_pinned_web_pages() -> None:
    for key in SOURCES:
        assert PDF_SOURCES[key].get("pinned") == "archive", key


@pytest.mark.parametrize("key", SOURCES)
def test_rows_are_on_the_page(key: str) -> None:
    path = source_path(key)
    if not path.exists():
        pytest.skip(f"{key} not downloaded: {path}")
    # Padded with spaces so a match is always whole words ("1, rue" must
    # not match "11, rue").
    text = f" {norm(page_text(path.read_text(encoding='utf-8')))} "
    missing = [
        (c.code, what)
        for k, c in ROWS
        if k == key
        for what in [c.address, *c.phones]
        if f" {norm(what)} " not in text
    ]
    assert not missing
    assert all(c.phones for k, c in ROWS if k == key)
