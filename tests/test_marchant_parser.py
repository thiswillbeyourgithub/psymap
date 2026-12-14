"""
Tests of parser/marchant_parser.py on the real CH Gérard Marchant leaflet
("Psychiatrie adulte : où consulter ?", 2018), and on made-up lines for the
layout checks.

The expected values were checked by hand in the PDF (page 2). Skipped when
the PDF is not downloaded (`python parser/build_data.py download`).

Written with Claude Code.
"""

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

from marchant_parser import parse_lines, parse_marchant, quartiers_by_sector  # noqa: E402
from pdf_sources import source_path  # noqa: E402


@pytest.fixture(scope="module")
def cmps() -> list:
    path = source_path("chgm-cmp")
    if not path.exists():
        pytest.skip(f"chgm-cmp not downloaded: {path}")
    return parse_marchant(fitz.open(path))


def test_one_cmp_per_sector(cmps: list) -> None:
    # parse_lines raises otherwise; the order is the leaflet one, with the
    # two-sector CMP des Arènes first.
    assert [c.code for c in cmps] == ["31G02", "31G06", "31G01", "31G08", "31G03", "31G04", "31G05", "31G07"]
    assert all(c.page == 2 and len(c.phones) == 1 for c in cmps)


def test_known_cmps(cmps: list) -> None:
    by_code = {c.code: c for c in cmps}
    # "Tél :" line, address with " - " before the postcode.
    assert (by_code["31G01"].name, by_code["31G01"].address, by_code["31G01"].phones) == (
        "CMP Villa Albert",
        "236, Route Seysses, 31100 Toulouse",
        ["05 61 43 45 15"],
    )
    # No dash before the postcode.
    assert by_code["31G03"].address == "57 bd de l’Embouchure (bat. A), 31200 Toulouse"
    # "Tel :" without accent, and the quartiers of sector 2 only.
    assert by_code["31G02"].phones == ["05 62 74 23 70"]
    assert "Le Mirail" in by_code["31G02"].note and "Purpan" not in by_code["31G02"].note


def test_line_end_hyphens_dropped(cmps: list) -> None:
    # "Bari-" / "goude", "Juncasse-Ar-" / "goulets", "Com-" / "pans-Caffarelli".
    notes = " ".join(c.note for c in cmps)
    assert "Barigoude" in notes and "Juncasse-Argoulets" in notes and "Compans-Caffarelli" in notes
    assert "Bari-goude" not in notes


def test_quartiers_split_mismatch_fails() -> None:
    with pytest.raises(ValueError, match="not split"):
        quartiers_by_sector("Secteur 2 : Mirail - Secteur 5 : Purpan", ["2", "6"])


def test_missing_sector_fails() -> None:
    lines = ["CMP X - Secteur 1", "1 rue Y - 31000 Toulouse", "Tél : 05 61 00 00 00", "Quartiers : A, B", "La psychiatrie publique est ..."]
    with pytest.raises(ValueError, match="sectors 1 to 8"):
        parse_lines(lines)


def test_block_without_quartiers_fails() -> None:
    lines = ["CMP X - Secteur 1", "1 rue Y - 31000 Toulouse", "Tél : 05 61 00 00 00", "La psychiatrie publique est ..."]
    with pytest.raises(ValueError, match="not understood"):
        parse_lines(lines)


def test_areas_are_the_quartiers(cmps: list) -> None:
    by_code = {c.code: c for c in cmps}
    assert by_code["31G06"].areas == ["Casselardit", "Purpan", "Lardenne", "Barigoude", "St-Martin du Touch", "La Cépière"]


def test_quartiers_listed_under_two_sectors(cmps: list) -> None:
    """The leaflet lists 5 quartiers under two sectors, checked by hand on
    page 2, some spelled differently ("Côte Pavée" / "Cote pavé",
    "Saint-Etienne" / "St Étienne"). "Ginestous" twice in sector 3 alone is
    not one of them."""
    from issues import area_overlaps

    found = area_overlaps(cmps=cmps, key="chgm-cmp", insee="31555")
    assert [(i["text"].split("»")[0], i["codes"]) for i in found] == [
        ("Le quartier « Fontaine Lestang ", ["31G01", "31G02"]),
        ("Le quartier « Guilheméry ", ["31G04", "31G08"]),
        ("Le quartier « Côte Pavée ", ["31G04", "31G08"]),
        ("Le quartier « Château de l’Hers ", ["31G04", "31G08"]),
        ("Le quartier « Saint-Etienne ", ["31G05", "31G07"]),
    ]
    assert all(i["kind"] == "overlap" and i["d"] == "31" and i["insee"] == ["31555"] for i in found)
    assert found[1]["src"] == [["chgm-cmp", 2, "Quartiers des CMP"]]
    # Each spelling is quoted with its CMP, for the reader to find it.
    assert "« Cote pavé » pour le secteur 31G04 (CMP Port Saint-Sauveur)" in found[2]["text"]
