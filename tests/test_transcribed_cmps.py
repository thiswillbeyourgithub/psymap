"""
The CMPs transcribed by hand (data/transcribed-cmps.csv, transcribed_cmps.py):
each row must be found on its page of the pinned copy of its document, so a
typo, a row of another page or a copy replaced without review fails here.
"""

import collections
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from build_data import FINESS_PHONE_NOTE  # noqa: E402
from finess_parser import norm  # noqa: E402
from pdf_sources import PDF_SOURCES, source_path  # noqa: E402
from transcribed_cmps import read_transcribed_rows, source_page_text  # noqa: E402

ROWS = read_transcribed_rows()
# "+33 (0)5 61 77 78 46" normalizes to "33 0 5 61 77 78 46": read it as the
# national "05 61 77 78 46" the rows use.
_INTERNATIONAL = re.compile(r"(?<= )33 (?:0 )?([1-9])(?=(?: \d\d){4} )")
# "0563368909" (bonsauveuralby.fr) likewise reads as "05 63 36 89 09".
_COMPACT = re.compile(r"(?<= )(0[1-9])(\d\d)(\d\d)(\d\d)(\d\d)(?= )")
PAGES = sorted({(key, c.page) for key, c in ROWS})


def test_web_pages_are_pinned_to_their_capture() -> None:
    """A web page changes at every load: only its Wayback capture can be
    checked, or the local download of a page still "archive_pending". A PDF
    may be pinned to either copy."""
    for key, page in PAGES:
        assert page > 0 or PDF_SOURCES[key].get("pinned") == "archive" or PDF_SOURCES[key].get("archive_pending"), key


@pytest.mark.parametrize(("key", "page"), PAGES)
def test_rows_are_on_their_page(key: str, page: int) -> None:
    path = source_path(key)
    if not path.exists():
        pytest.skip(f"{key} not downloaded: {path}")
    raw = source_page_text(key, page)
    # Padded with spaces so a match is always whole words ("1, rue" must
    # not match "11, rue").
    text = _COMPACT.sub(r"\1 \2 \3 \4 \5", _INTERNATIONAL.sub(r"0\1", f" {norm(raw)} "))
    rows = [c for k, c in ROWS if (k, c.page) == (key, page)]
    missing = [(c.code, what) for c in rows for what in [c.address, *c.phones] if f" {norm(what)} " not in text]
    assert not missing
    # Without a phone only when the FINESS unit at its address lends one
    # (test_phoneless_rows_take_the_finess_phone).
    assert all(c.phones for c in rows) or PDF_SOURCES[key].get("keep_finess")


def test_phoneless_rows_take_the_finess_phone(france: dict) -> None:
    """A row without a phone (a Santé.fr fiche that gives none, Sancerre
    18G01) gets the phones of the FINESS unit at its address, and its note
    says so: a CMP the app shows without any phone is useless."""
    phoneless = [c for _, c in ROWS if not c.phones]
    assert phoneless
    for c in phoneless:
        st = [s for s in france["sectors"][c.code]["st"] if (s["n"], s["a"]) == (c.name, c.address)]
        assert st and all(s["p"] and FINESS_PHONE_NOTE in s["note"] for s in st), c


def test_source_keys_are_unique() -> None:
    """A key written twice in PDF_SOURCES is silently overridden by the last
    one, so the first entry, its capture and its rows' document are lost."""
    import ast

    path = Path(__file__).resolve().parent.parent / "parser" / "pdf_sources.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    table = next(
        n.value
        for n in ast.walk(tree)
        if isinstance(n, (ast.Assign, ast.AnnAssign))
        and any(getattr(t, "id", None) == "PDF_SOURCES" for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))
    )
    keys = [k.value for k in table.keys]
    assert not [k for k, n in collections.Counter(keys).items() if n > 1]


def test_source_files_are_unique() -> None:
    """Two sources sharing a local file overwrite each other's copy (the
    CESAME adult page "cesame-cmp-segre" and the child one): the hash check of
    the first then fails, or worse, both read the same document."""
    files = [s["file"] for s in PDF_SOURCES.values() if "file" in s]
    assert not [f for f, n in collections.Counter(files).items() if n > 1]


def test_shifted_row_is_rejected(tmp_path: Path) -> None:
    """An unquoted comma in an address ("24 rue Bintot, Vichy") shifts the
    phones into the note: the row must fail to load, not pass with "Vichy"
    as its phone."""
    path = tmp_path / "rows.csv"
    path.write_text("source,page,code,name,address,phones,note\na,0,03G04,X,24 rue Bintot, Vichy,04 70 97 13 73,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="lines \\[2\\]"):
        read_transcribed_rows(path)
