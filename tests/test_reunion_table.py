"""
Tests of parser/reunion_table.py against the ARS La Réunion plan (PRS
2012-2016, pages 69-70 as printed). Skipped when the PDF is not downloaded
(`python parser/build_data.py download`).
"""

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

from pdf_sources import source_path  # noqa: E402
from reunion_table import ADULT_PAGE, CHILD_PAGE, KEY, SECTORS, commune_sectors  # noqa: E402

# The communes as the plan prints them (no hyphens, some accents lost).
PRINTED = {
    "97401": "Les Avirons",
    "97402": "Bras Panon",
    "97403": "Entre Deux",
    "97404": "Etang Salé",
    "97405": "Petite Ile",
    "97406": "Plaine des Palmistes",
    "97407": "Le Port",
    "97408": "La Possession",
    "97409": "Saint André",
    "97410": "Saint Benoît",
    "97411": "Saint Denis",
    "97412": "Saint Joseph",
    "97413": "Saint Leu",
    "97414": "Saint Louis",
    "97415": "Saint Paul",
    "97416": "Saint Pierre",
    "97417": "Saint Philippe",
    "97418": "Sainte Marie",
    "97419": "Sainte Rose",
    "97420": "Sainte Suzanne",
    "97421": "Salazie",
    "97422": "Le Tampon",
    "97423": "Trois Bassins",
    "97424": "Cilaos",
}


@pytest.fixture(scope="module")
def pages() -> dict[str, str]:
    """Text of the adult ("G") and child ("I") tables, one line per cell."""
    path = source_path(KEY)
    if not path.exists():
        pytest.skip(f"{KEY} not downloaded: {path}")
    doc = fitz.open(path)
    return {"G": doc[ADULT_PAGE - 1].get_text(), "I": doc[CHILD_PAGE - 1].get_text()}


def test_every_commune_once_per_kind():
    """The 24 communes of the island, each with one adult and one child sector."""
    assert sorted(commune_sectors()) == sorted(PRINTED)
    assert all(set(kinds) == {"G", "I"} for kinds in commune_sectors().values())


def test_tables_list_sectors_and_communes(pages):
    for code in SECTORS:
        # 99I01 is printed "99G01" in the child table (a typo).
        printed = "99G01" if code == "99I01" else code
        assert f"\n{printed}\n" in pages[code[2]], code
    for kind, text in pages.items():
        lines = {line.strip() for line in text.splitlines()}
        missing = [name for name in PRINTED.values() if name not in lines]
        assert not missing, (kind, missing)


def test_sector_blocks(pages):
    """
    Each sector's communes are printed between its code and the next one
    (2011 column then the 2016 one, whose last commune may spill past the
    next code: Saint Leu, added to 99G03 in 2016, follows "99G04").
    """
    for kind, text in pages.items():
        codes = [c for c in SECTORS if c[2] == kind]
        printed = ["99G01" if c == "99I01" else c for c in codes]
        starts = [text.index(f"\n{p}\n") for p in printed]
        bounds = sorted(zip(starts, codes))
        for i, (start, code) in enumerate(bounds):
            end = bounds[i + 1][0] if i + 1 < len(bounds) else len(text)
            block = text[start:end]
            names = [PRINTED[insee] for insee in SECTORS[code][1]]
            missing = [n for n in names if n not in block and n != "Saint Leu"]
            assert not missing, (code, missing)
