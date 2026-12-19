"""
Tests of the FINESS deduction (parser/finess_parser.py): its examples, then
the cases where a CMP must not be attached, then the built file.

Written with Claude Code.
"""

import doctest

import finess_parser
from finess_parser import attach
from paths import FINESS_FILE

ENTRIES = [
    {"insee": "01053", "name": "Bourg-en-Bresse", "parts": [{"a": "01G01", "c": "01I01"}]},
    # A city split between two adult sectors, like Nantes.
    {"insee": "44109", "name": "Nantes", "parts": [{"a": "44G01", "c": "44I01"}, {"a": "44G02", "c": "44I01"}]},
    {"insee": "69388", "name": "Lyon 8e Arrondissement", "parts": [{"a": "69G08", "c": "69I03"}]},
]
CODES = {"01G01", "01I01", "44G01", "44G02", "44I01", "69G08", "69I03"}


def row(name: str, dept: str = "01", commune: str = "053", cp: str = "01000 BOURG EN BRESSE") -> dict[str, str]:
    """A FINESS CMP row (fetch_finess.COLUMNS) with a given name."""
    return {
        "nofinesset": f"{dept}0000001", "categetab": "156", "rs": name, "rslongue": name, "departement": dept,
        "commune": commune, "numvoie": "1", "compvoie": "", "typvoie": "R", "voie": "DU PONT", "lieuditbp": "",
        "ligneacheminement": cp, "telephone": "",
    }  # fmt: skip


def codes(name: str, **kw: str) -> list[str]:
    return [c.code for c in attach([row(name, **kw)], ENTRIES, CODES)]


def test_doctests() -> None:
    assert doctest.testmod(finess_parser).failed == 0


def test_explicit_code_wins() -> None:
    # The code in the name beats the age and the commune; a code of a
    # sector that already has better CMPs (not in CODES) drops the CMP.
    assert codes("CATTP ENFANTS 01G01") == ["01G01"]
    assert codes("CMP SECTEUR 01G05") == []


def test_split_city() -> None:
    # Nantes has two adult sectors: an adult CMP is not attached, a child
    # one is (one child sector), an unknown one only to the child sector.
    nantes = {"dept": "44", "commune": "109", "cp": "44000 NANTES"}
    assert codes("CMP ADULTES NANTES NORD", **nantes) == []
    assert codes("CMP ENFANTS NANTES", **nantes) == ["44I01"]
    assert codes("CMP NANTES", **nantes) == ["44I01"]
    assert codes("CMP ADULTES 44G02", **nantes) == ["44G02"]


def test_left_out() -> None:
    # Prison units serve no commune; a commune unknown to the map gives
    # nothing.
    assert codes("USMP MAISON D'ARRET DE BOURG") == []
    assert codes("CMP ADULTES", dept="01", commune="999") == []


def test_lyon_arrondissement() -> None:
    # FINESS says Lyon (69123), the map its 8th arrondissement (69388).
    assert codes("CMP ENFANTS LYON 8", dept="69", commune="123", cp="69008 LYON") == ["69I03"]


def test_built_finess_sectors(france: dict) -> None:
    """Each sector with FINESS CMPs cites the FINESS number of its first
    CMP. (The regional documents keep their sectors: test_france.py.)"""
    fin = {k: s for k, s in france["sectors"].items() if s["g"] == "finess"}
    assert len(fin) > 400
    assert france["guides"]["finess"]["link"].startswith("https://www.data.gouv.fr/")
    for code, s in fin.items():
        assert s["st"] and s["st"][0]["note"].startswith(f"N° FINESS {s['page']}."), code


def test_no_c1_characters() -> None:
    """FINESS stores some apostrophes as U+0092 ("MONTS D\\x92OR"): fetch_finess must read them as Windows-1252."""
    text = FINESS_FILE.read_text(encoding="utf-8")
    assert not [c for c in text if "\x80" <= c <= "\x9f"]
    assert "MONTS D’OR" in text
