"""
The commune lists transcribed by hand (data/commune-checks.csv,
commune_checks.read_check_rows): every name must be found on its page of the
pinned copy of its document, and resolve to one commune of its department.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from commune_checks import SHOWN, read_check_rows, spell_names  # noqa: E402
from communes import normalize_name  # noqa: E402
from pdf_sources import PDF_SOURCES, source_path  # noqa: E402
from transcribed_cmps import source_page_text  # noqa: E402

ROWS = read_check_rows()
PAGES = sorted({(r.source, r.page) for r in ROWS})


def test_sources_are_known() -> None:
    assert not {r.source for r in ROWS} - set(PDF_SOURCES)


@pytest.mark.parametrize(("key", "page"), PAGES)
def test_names_are_on_their_page(key: str, page: int) -> None:
    if not source_path(key).exists():
        pytest.skip(f"{key} not downloaded")
    raw = source_page_text(key, page)
    # A name cut at a line end ("Tré-" then "dion") is read both ways, and so
    # is the "tt" ligature some fonts extract as "Ʃ" ("SoƩeville").
    joined = raw.replace(chr(173), '').replace('-' + chr(10), '').replace('\u01a9', 'tt')
    text = f" {normalize_name(raw)} {normalize_name(joined)} "
    missing = [(r.code, n) for r in ROWS if (r.source, r.page) == (key, page) for n in r.communes if f" {normalize_name(n.partition('=')[0])} " not in text]
    assert not missing


def test_spell_names() -> None:
    names = [f"C{i}" for i in range(SHOWN + 2)]
    assert spell_names(names[:1]) == "C0"
    assert spell_names(names[:3]) == "C0, C1 et C2"
    assert spell_names(names[:SHOWN + 1]).endswith(f" et C{SHOWN}")
    assert spell_names(names).endswith(" et 2 autres")
