"""
The CMPs transcribed by hand (data/transcribed-cmps/<dept>.csv, transcribed_cmps.py):
each row must be found on its page of the pinned copy of its document, so a
typo, a row of another page or a copy replaced without review fails here.
"""

import collections
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from acronyms import expand_acronyms  # noqa: E402
from build_data import FINESS_PHONE_NOTE  # noqa: E402
from departments import sector_dept  # noqa: E402
from structure_names import is_hospital_unit, norm  # noqa: E402
from paths import TRANSCRIBED_CMPS_DIR  # noqa: E402
from pdf_sources import PDF_SOURCES, source_path  # noqa: E402
from sector_assembly import unreached_cmps  # noqa: E402
from transcribed_cmps import read_transcribed_cmps, read_transcribed_rows, source_page_text  # noqa: E402

ROWS = read_transcribed_rows()
# "+33 (0)5 61 77 78 46" normalizes to "33 0 5 61 77 78 46": read it as the
# national "05 61 77 78 46" the rows use.
_INTERNATIONAL = re.compile(r"(?<= )33 (?:0 )?([1-9])(?=(?: \d\d){4} )")
# "0563368909" (bonsauveuralby.fr) likewise reads as "05 63 36 89 09".
_COMPACT = re.compile(r"(?<= )(0[1-9])(\d\d)(\d\d)(\d\d)(\d\d)(?= )")
# A phone and its extensions ("01 60 54 30 81 / 31 06"), before normalization
# (which would make "/ 31 06" look like a street number).
_PHONE = re.compile(r"\b0[1-9](?:[ .]?\d\d){4}(?: */ *\d\d(?: ?\d\d)*)?")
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
    # A table may print its phone column between the street and the postcode
    # of a row (the GHEF leaflets of October 2026: "4 allée Jean-Paul SARTRE",
    # "01 60 05 65 65", "77186 Noisiel"): an address may also be found with
    # the phones of the page taken out.
    text_without_phones = f" {norm(_PHONE.sub('', raw))} "
    rows = [c for k, c in ROWS if (k, c.page) == (key, page)]
    missing = [(c.code, c.address) for c in rows if f" {norm(c.address)} " not in text and f" {norm(c.address)} " not in text_without_phones]
    missing += [(c.code, phone) for c in rows for phone in c.phones if f" {norm(phone)} " not in text]
    assert not missing
    # Without a phone only when the FINESS unit at its address lends one
    # (test_phoneless_rows_take_the_finess_phone), or for a hospitalisation
    # unit whose page gives none (reached through the hospital).
    assert all(c.phones or is_hospital_unit(c.name) for c in rows) or PDF_SOURCES[key].get("keep_finess")


def test_phoneless_rows_take_the_finess_phone(france: dict) -> None:
    """A row without a phone (a Santé.fr fiche that gives none, Sancerre
    18G01) gets the phones of the FINESS unit at its address, and its note
    says so: a CMP the app shows without any phone is useless."""
    phoneless = [c for _, c in ROWS if not c.phones and not is_hospital_unit(c.name)]
    assert phoneless
    for c in phoneless:
        st = [s for s in france["sectors"][c.code]["st"] if (s["n"], s["a"]) == (expand_acronyms(c.name), c.address)]
        assert st and all(s["p"] and FINESS_PHONE_NOTE in s["note"] for s in st), c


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


def test_rows_are_filed_by_department() -> None:
    """Each file holds the rows of its department (971.csv for 96G01) under
    the same header, so a row is found where its sector code says."""
    files = sorted(TRANSCRIBED_CMPS_DIR.glob("*.csv"))
    assert files
    for path in files:
        header = path.read_text(encoding="utf-8").splitlines()[0]
        assert header == "source,page,code,name,address,phones,note", path
        assert {sector_dept(c.code) for _, c in read_transcribed_rows(path)} == {path.stem}, path


def test_files_are_read_in_name_order(tmp_path: Path) -> None:
    header = "source,page,code,name,address,phones,note\n"
    (tmp_path / "75.csv").write_text(header + "b,0,75G01,Y,2 rue B,02,\n", encoding="utf-8")
    (tmp_path / "2A.csv").write_text(header + "a,0,2AG01,X,1 rue A,01,\n", encoding="utf-8")
    assert [c.name for _, c in read_transcribed_rows(tmp_path)] == ["X", "Y"]


def test_no_row_is_left_out(data: dict, france: dict) -> None:
    """Every transcribed row reaches its sector: an f2rsm-cmp row of an Aisne
    or Oise sector (data.jsonl, not an ANAP sector of france.jsonl) without
    a "replace" page would be left out (the build warns,
    sector_assembly.unreached_cmps); a note on a displayed annuaire CMP goes
    to data/structure-notes.csv instead."""
    sectors = {**data["sectors"], **france["sectors"]}
    assert unreached_cmps(read_transcribed_cmps(), sectors, set(france["sectors"])) == []
