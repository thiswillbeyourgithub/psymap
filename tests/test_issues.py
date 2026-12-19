"""
Unit tests of parser/issues.py on small hand-made inputs: the discrepancies
between the primary sources and the ANAP map (anap_mismatches) and between a
regional CMP document and the map (cmp_gaps), and the FINESS CMPs absent
from the sources (finess_unlisted). The built files are checked in
test_data.py and test_france.py.

Written with Claude Code.
"""

from anap_parser import AnapRow
from hdf_parser import Cmp
from issues import anap_mismatches, cmp_gaps, finess_unlisted

GUIDES = {
    "78": {"title": "Yvelines", "edition": "2026", "url": "u"},
    "f2rsm-cmp": {"name": "annuaire F2RSM", "url": "u"},
    "anap": {"name": "carte ANAP", "link": "l{}", "at": "{}"},
}


def row(insee: str, adult: str, child: str) -> AnapRow:
    """An ANAP row with dummy names."""
    return AnapRow(insee=insee, name="X", adult=adult, child=child, adult_etab="E", child_etab="E")


def commune(insee: str, a: str, c: str, page: int = 12) -> dict:
    """A commune entry with one part, as build_data writes it."""
    return {"insee": insee, "name": f"C{insee}", "d": insee[:2], "parts": [{"a": a, "c": c, "page": page}]}


def mismatches(entries: list[dict], rows: list[AnapRow], streets: list[list] | None = None, moves: dict | None = None):
    """anap_mismatches with the Yvelines checked."""
    return anap_mismatches(
        entries=entries, streets=streets or [], rows=rows, moves=moves or {}, depts={"78"}, guides=GUIDES
    )


def test_child_sector_mismatch() -> None:
    """Trappes: 78I05 in the guide, 78I04 on the map -> one child issue
    citing both sources."""
    [issue] = mismatches([commune("78621", "78G08", "78I05")], [row("78621", "78G08", "78I04")])
    assert issue["kind"] == "mismatch" and issue["insee"] == ["78621"]
    assert issue["codes"] == ["78I04", "78I05"]
    assert issue["src"] == [["78", 12, "Secteur enfant"], ["anap", "78621", "Carte ANAP"]]
    assert "78I05 selon « guide Yvelines 2026 », 78I04 selon la carte ANAP" in issue["text"]


def test_agreement_and_finer_source_are_not_issues() -> None:
    """Same sectors, merged or sub-sector codes, a source splitting the
    commune where the map has one sector, a department not checked, a
    commune absent from the map: no issue."""
    entries = [
        commune("78001", "78G01-02", "78I01"),
        commune("78002", "78G05-A", "78I01"),
        {**commune("78003", "78G01", "78I01"), "parts": [{"a": "78G01", "c": "78I01", "page": 3}, {"a": "78G02", "c": "78I02", "page": 3}]},
        commune("92004", "92G01", "92I01"),
        commune("78005", "78G01", "78I01"),
    ]
    rows = [row("78001", "78G02", "78I01"), row("78002", "78G05", "78I01"), row("78003", "78G02", "78I01"), row("92004", "92G09", "92I09")]
    assert mismatches(entries, rows) == []


def test_street_index_and_former_commune() -> None:
    """A commune with streets only is compared on its street sectors (the
    page is the first street page), and the map row of a former commune
    counts for the new one."""
    entry = {"insee": "78010", "name": "Neuve", "d": "78", "parts": []}
    streets = [["rue A", 0, "", None, "78G01", "78I01", 40], ["rue B", 0, "", None, "78G02", "78I01", 39]]
    [issue] = mismatches([entry], [row("78999", "78G03", "78I01")], streets, {"78010": [("78999", "Ancienne")]})
    assert issue["codes"] == ["78G01", "78G02", "78G03"]
    assert issue["src"] == [["78", 39, "Secteur adulte"], ["anap", "78999", "Carte ANAP"]]


def test_cmp_gaps() -> None:
    """A sector without CMP gets a "nocmp" issue linking the document and its
    map view; the CMPs of an unknown sector one "orphan" issue, their shared
    name once and their pages."""
    sectors = {"59G17": {"att": "Établissement désigné : EPSM", "page": "59350"}}
    orphans = [Cmp(code="62I08", name="CMP infanto-juvénile", address="a", phones=[], page=p) for p in (43, 43, 46)]
    nocmp, orphan = cmp_gaps(key="f2rsm-cmp", guides=GUIDES, sectors=sectors, without=["59G17"], orphans=orphans)
    assert nocmp["kind"] == "nocmp" and nocmp["codes"] == ["59G17"] and "insee" not in nocmp
    assert nocmp["src"] == [["f2rsm-cmp", 1, "Document consulté"], ["anap", "59350", "Carte ANAP"]]
    assert "« annuaire F2RSM » ne donne pas de CMP pour le secteur 59G17" in nocmp["text"]
    assert orphan["kind"] == "orphan" and orphan["d"] == "62" and orphan["src"] == [["f2rsm-cmp", 43, "CMP"]]
    assert "CMP infanto-juvénile (pages 43, 46)" in orphan["text"]


def test_finess_unlisted() -> None:
    """Only the FINESS CMP whose street and number no structure of its
    department has gets an issue: not the one the guide lists with another
    spelling, nor a CATTP, nor a department without records."""
    base = {"compvoie": "", "typvoie": "R", "lieuditbp": "", "departement": "94", "commune": "046"}
    rows = [
        base | {"nofinesset": "1", "categetab": "156", "rs": "CMP DE MAISONS ALFORT", "numvoie": "72", "voie": "GAMBETTA",
                "typvoie": "AV", "ligneacheminement": "94700 MAISONS ALFORT"},
        base | {"nofinesset": "2", "categetab": "156", "rs": "CMP", "numvoie": "9", "voie": "VICTOR HUGO",
                "ligneacheminement": "94700 MAISONS ALFORT"},
        base | {"nofinesset": "3", "categetab": "425", "rs": "CATTP", "numvoie": "1", "voie": "X",
                "ligneacheminement": "94700 MAISONS ALFORT"},
        base | {"nofinesset": "4", "categetab": "156", "rs": "CMP", "numvoie": "1", "voie": "X",
                "departement": "33", "ligneacheminement": "33000 BORDEAUX"},
    ]  # fmt: skip
    records = [{"d": "94", "st": [{"n": "CMP", "a": "9, rue Victor-Hugo, 94700 Maisons-Alfort"}]}]
    guides = {"94": {"title": "Val-de-Marne", "edition": "2018", "url": "u"}}
    [issue] = finess_unlisted(rows=rows, records=records, guides=guides, finess={"edition": "2026-05-04"})
    assert issue["kind"] == "unlisted" and issue["insee"] == ["94046"]
    assert issue["src"] == [["finess", "1", "Répertoire FINESS"]]
    assert "(extraction du 04/05/2026) liste « CMP de Maisons Alfort » au 72, avenue Gambetta" in issue["text"]
    assert "« guide Val-de-Marne 2018 »" in issue["text"]
