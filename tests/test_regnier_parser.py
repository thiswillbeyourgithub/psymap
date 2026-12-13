"""
Tests of parser/regnier_parser.py on the real CH Guillaume Régnier leaflet
("Les soins ambulatoires en psychiatrie", 02/06/2025).

The expected values were checked by hand in the PDF. Skipped when the PDF is
not downloaded (`python parser/build_data.py download`).

Written with Claude Code.
"""

import collections

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

from pdf_sources import source_path  # noqa: E402
from regnier_parser import parse_page, parse_regnier  # noqa: E402


@pytest.fixture(scope="module")
def structures() -> list:
    path = source_path("ghr-cmp")
    if not path.exists():
        pytest.skip(f"ghr-cmp not downloaded: {path}")
    return parse_regnier(fitz.open(path))


def test_counts(structures: list) -> None:
    # One structure per page after each sector map: a missed or doubled page
    # changes these counts.
    per_code = collections.Counter(c.code for c in structures)
    assert per_code == {
        "35G03": 2, "35G04": 1, "35G05": 1, "35G06": 2, "35G07": 2, "35G08": 2, "35G09": 3, "35G10": 1,
        "35I02": 6, "35I03": 6, "35I04": 5, "35I09": 3,
    }  # fmt: skip


def test_wrapped_name_and_en_dash(structures: list) -> None:
    # Page 15: the name wraps after "Saint Aubin"; page 14: an en dash
    # before the postcode.
    by_page = {c.page: c for c in structures}
    assert by_page[15].name == "Centre Médico-Psychologique - Saint Aubin d’Aubigné"
    assert by_page[15].address == "Espace Triskell - 14 rue de Chasné, 35250 SAINT AUBIN D’AUBIGNE"
    assert by_page[14].address == "4 avenue du Général Wood, 35520 LA MEZIERE"
    # Page 34: several lines of hours, the phone comes last.
    assert by_page[34].address == "47 rue Fagues, 35580 GUICHEN" and by_page[34].phones == ["02 99 33 39 18"]


def test_page_without_phone_is_skipped() -> None:
    assert parse_page(["ADULTES", "Secteur G04", "Secteur G05"], 2) is None


def test_page_without_sector_line_fails() -> None:
    with pytest.raises(ValueError, match="one sector line"):
        parse_page(["CMP X", "1 rue Y - 35000 RENNES", "02 99 00 00 00"], 3)


def test_sector_alias() -> None:
    lines = ["Centre Médico-Psychologique - St Exupéry", "5 square Saint-Exupéry - 35000 RENNES", "Horaires d’ouverture : 9h à 17h", "02 99 63 54 55", "Secteur G03-G12"]
    c = parse_page(lines, 4)
    assert (c.code, c.address) == ("35G03", "5 square Saint-Exupéry, 35000 RENNES")
