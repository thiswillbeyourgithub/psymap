"""
Tests of parser/hdf_parser.py on the real Hauts-de-France documents (the
ARS arrêté of the RAA n°110 and the F2RSM CMP annuaire).

The expected values were checked by hand in the PDFs. Skipped when the PDFs
are not downloaded (`python parser/build_data.py download`).
"""

import collections
import doctest
import re

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

import hdf_parser  # noqa: E402
from hdf_parser import ARRETE_OBSOLETE, HDF_DEPTS, join_wrapped, parse_annuaire, parse_arrete  # noqa: E402
from pdf_sources import source_path  # noqa: E402


def open_source(key: str) -> fitz.Document:
    path = source_path(key)
    if not path.exists():
        pytest.skip(f"{key} not downloaded: {path}")
    return fitz.open(path)


@pytest.fixture(scope="module")
def arrete() -> list:
    """Rows of every department: the whole document must parse."""
    return parse_arrete(open_source("hdf-arrete"))


@pytest.fixture(scope="module")
def annuaire() -> list:
    return parse_annuaire(open_source("f2rsm-cmp"))


def test_join_wrapped() -> None:
    assert join_wrapped(["Saint-Erme-Outre-et-", "Ramecourt"]) == "Saint-Erme-Outre-et-Ramecourt"
    assert join_wrapped(["Beauvais"]) == "Beauvais"


def test_postcode_comma_doctests() -> None:
    # The examples of postcode_comma: dash, en dash and no separator.
    finder = doctest.DocTestFinder()
    runner = doctest.DocTestRunner()
    for test in finder.find(hdf_parser.postcode_comma, "postcode_comma", globs={"postcode_comma": hdf_parser.postcode_comma}):
        runner.run(test)
    assert runner.failures == 0 and runner.tries == 3


def test_annuaire_dash_glued_to_street(annuaire: list) -> None:
    # "Route de Cambrai- 59580 Aniche": the dash has no space before it,
    # which the first address rule of the F2RSM parser missed.
    assert any(c.address == "Site CH Dechy Route de Cambrai, 59580 Aniche" for c in annuaire)


def test_annuaire_line_with_two_phones(annuaire: list) -> None:
    # ") 03 21 24 40 40 ou 03 21 24 40 42": both are phones, not the end of
    # the address.
    arras = next(c for c in annuaire if c.code == "62I07" and "Bossuet" in c.address)
    assert (arras.address, arras.phones) == (
        "6, voie Bossuet, résidence Saint-Pol, 62000 Arras",
        ["03 21 24 40 40", "03 21 24 40 42"],
    )


def test_annuaire_block_with_two_sectors(annuaire: list) -> None:
    # A CMP shared by two sectors has two "Secteur" lines: each sector gets it.
    arras = {c.code for c in annuaire if c.address.startswith("36, rue d'Achicourt")}
    assert {"62G18", "62G19"} <= arras
    calais = {c.code for c in annuaire if c.code in ("62G01", "62G02") and "Calais" in c.address}
    assert calais == {"62G01", "62G02"}


def test_arrete_row_counts(arrete: list) -> None:
    # Rows per department, both kinds: a dropped or doubled row changes them.
    per_dept = collections.Counter(r.code[:2] for r in arrete)
    assert per_dept == {"62": 1780, "02": 1595, "80": 1549, "60": 1358, "59": 1305}


# Communes the arrêté lists in one table only, checked by hand: Hargicourt
# (02370) has its child row (02I01, page 89) but no adult row. The build
# leaves it without sectors (tests/test_data.py ABSENT_FROM_GUIDES).
ONE_KIND_ONLY = {"02370": "I"}


@pytest.mark.parametrize("dept", sorted(HDF_DEPTS))
def test_arrete_one_row_per_commune_and_kind(arrete: list, dept: str) -> None:
    rows = [r for r in arrete if r.code[:2] == dept]
    kinds = collections.Counter((r.insee, r.code[2]) for r in rows)
    assert max(kinds.values()) == 1
    assert {k for _, k in kinds} == {"G", "I"}
    by_insee = collections.defaultdict(set)
    for insee, kind in kinds:
        by_insee[insee].add(kind)
    partial = {i: "".join(k) for i, k in by_insee.items() if len(k) == 1}
    assert partial == {i: k for i, k in ONE_KIND_ONLY.items() if i[:2] == dept}


def test_obsolete_rows_match_their_successor(arrete: list) -> None:
    codes = collections.defaultdict(set)
    for r in arrete:
        codes[r.insee].add(r.code)
    for old, new in ARRETE_OBSOLETE.items():
        assert codes[old] and codes[old] == codes[new], (old, new)


def test_arrete_known_rows(arrete: list) -> None:
    by_key = {(r.insee, r.code[2]): r for r in arrete}
    beauvais = by_key[("60057", "G")]
    assert (beauvais.commune, beauvais.code, beauvais.etab, beauvais.page) == ("Beauvais", "60G01", "EPSM de l'Oise", 38)
    assert by_key[("60057", "I")].code == "60I02"
    # A name wrapped on two lines at a hyphen (Aisne).
    assert any(r.commune == "Monceau-le-Neuf-et-Faucouzy" for r in arrete)


@pytest.mark.parametrize("dept", sorted(HDF_DEPTS))
def test_every_sector_has_a_cmp(arrete: list, annuaire: list, dept: str) -> None:
    sectors = {r.code for r in arrete if r.code[:2] == dept}
    with_cmp = {c.code for c in annuaire if c.code[:2] == dept}
    assert sectors == with_cmp
    for c in annuaire:
        if c.code[:2] == dept:
            # Written like a Psycom address: "..., 60000 Beauvais".
            assert c.phones and re.search(rf", {dept}\d{{3}} \S", c.address), c


def test_annuaire_known_cmp(annuaire: list) -> None:
    oise = [c for c in annuaire if c.code[:2] == "60"]
    assert len(oise) == 28
    first = next(c for c in oise if c.code == "60G01")
    assert (first.name, first.address, first.phones, first.page) == (
        "CMP adultes",
        "26, rue du Pont Arcole, 60000 Beauvais",
        ["03 44 02 53 85"],
        18,
    )
    # A block cut by a page break (60G03.2 on pages 19-20) keeps its address.
    clermont = [c for c in oise if c.code == "60G03"]
    assert len(clermont) == 4 and all(c.phones for c in clermont)
    # Aisne, the first block of the annuaire (page 7).
    aisne = [c for c in annuaire if c.code[:2] == "02"]
    assert len(aisne) == 16
    assert (aisne[0].code, aisne[0].address, aisne[0].page) == ("02G04", "22, rue Saint-Martin, 02000 Laon", 7)
