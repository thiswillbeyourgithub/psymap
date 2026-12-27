"""
Tests of parser/dom_tables.py against its documents: the ARS La Réunion plan
(PRS 2012-2016, pages 69-70 as printed), the EPSMR 2025 activity report
(pages 14-15) and the CRC report on the EPSM de Guadeloupe (page 31). Skipped when a PDF is not downloaded (`python
parser/build_data.py download`).
"""

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

from pdf_sources import source_path  # noqa: E402
from dom_tables import GUADELOUPE, REUNION, commune_sectors  # noqa: E402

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


# The communes of the EPSMR pôles as its 2025 report prints them ("du Port",
# "Piton Sainte Rose").
EPSMR_PRINTED = {
    "97402": "Bras-Panon",
    "97406": "Plaine des Palmistes",
    "97407": "Port",
    "97408": "Possession",
    "97409": "Saint-André",
    "97410": "Saint-Benoît",
    "97411": "Saint-Denis",
    "97413": "Saint-Leu",
    "97415": "Saint-Paul",
    "97418": "Sainte-Marie",
    "97419": "Piton Sainte Rose",
    "97420": "Sainte-Suzanne",
    "97421": "Salazie",
    "97423": "Trois Bassins",
}


# Guadeloupe: the communes as graph 3 prints them ("Ans-Bertrand", and
# "Capesterre" for Capesterre-de-Marie-Galante). Terre-de-Bas (97130) is not
# printed: the EPSM gives it to 96G02 with Terre-de-Haut ("les Saintes").
GUADELOUPE_PRINTED = {
    "97101": "Les Abymes",
    "97102": "Ans-Bertrand",
    "97103": "Baie-Mahault",
    "97104": "Baillif",
    "97105": "Basse-Terre",
    "97106": "Bouillante",
    "97107": "Capesterre-Belle-Eau",
    "97108": "Capesterre",
    "97109": "Gourbeyre",
    "97110": "La Désirade",
    "97111": "Deshaies",
    "97112": "Grand-Bourg",
    "97113": "Le Gosier",
    "97114": "Goyave",
    "97115": "Lamentin",
    "97116": "Morne-A-l’Eau",
    "97117": "Le Moule",
    "97118": "Petit-Bourg",
    "97119": "Petit-Canal",
    "97120": "Pointe-A-Pitre",
    "97121": "Pointe Noire",
    "97122": "Port-Louis",
    "97124": "Saint-Claude",
    "97125": "Saint-François",
    "97126": "Saint-Louis",
    "97128": "Sainte-Anne",
    "97129": "Sainte-Rose",
    "97131": "Terre-de-Haut",
    "97132": "Trois-Rivières",
    "97133": "Vieux-Fort",
    "97134": "Vieux-Habitants",
}


def page_text(key: str, page: int) -> str:
    """Text of a physical page (1-based) of a document of PDF_SOURCES."""
    path = source_path(key)
    if not path.exists():
        pytest.skip(f"{key} not downloaded: {path}")
    return fitz.open(path)[page - 1].get_text()


@pytest.fixture(scope="module")
def pages() -> dict[str, str]:
    """Text of the adult ("G") and child ("I") tables of La Réunion, one line per cell."""
    return {"G": page_text(REUNION.key, REUNION.adult_page), "I": page_text(REUNION.key, REUNION.child_page)}


@pytest.mark.parametrize(
    ("table", "communes"), [(REUNION, set(PRINTED)), (GUADELOUPE, {*GUADELOUPE_PRINTED, "97130"})]
)
def test_every_commune_once_per_kind(table, communes):
    """Every commune of the department (24 of La Réunion, 32 of Guadeloupe),
    each with one adult and one child sector."""
    assert set(commune_sectors(table)) == communes
    assert all(set(kinds) == {"G", "I"} for kinds in commune_sectors(table).values())


def test_cited_sectors_on_their_page():
    """
    The EPSMR report gives each pôle's communes in one sentence, "Le Pôle Nord
    accueille les patients [...] des communes de Saint-Denis et de
    Sainte-Marie.", for the adult and the child sector alike.
    """
    poles = {"99G01": "Nord", "99I01": "Nord", "99G02": "Est", "99I02": "Est", "99G03": "Ouest", "99I05": "Ouest"}
    assert set(REUNION.cited) == set(poles)
    for code, (key, page) in REUNION.cited.items():
        text = " ".join(page_text(key, page).split()).replace("- ", "-")
        start = text.index(f"Le Pôle {poles[code]} accueille")
        sentence = text[start : text.index(".", start)]
        names = [EPSMR_PRINTED[insee] for insee in REUNION.sectors[code][1]]
        assert not [n for n in names if n not in sentence], code
        # No commune of another pôle.
        others = [n for i, n in EPSMR_PRINTED.items() if i not in REUNION.sectors[code][1] and n in sentence]
        assert not others, (code, others)


def test_guadeloupe_child_sectors_by_island():
    """96I01 is Basse-Terre (with Les Saintes), the communes of 96G01-96G03;
    96I02 the rest."""
    for insee, kinds in commune_sectors(GUADELOUPE).items():
        assert kinds["I"] == ("96I01" if kinds["G"] <= "96G03" else "96I02"), insee


def test_guadeloupe_graph_lists_adult_sectors():
    """
    Graph 3 prints "SECTEUR G0n" then its communes, wrapped with hyphens at
    line ends ("Vieux-\nHabitants"). Each sector's communes are in its block.
    """
    text = " ".join(page_text(GUADELOUPE.key, GUADELOUPE.adult_page).split()).replace("- ", "-")
    codes = [c for c in GUADELOUPE.sectors if c[2] == "G"]
    starts = [text.index(f"SECTEUR {c[2:]} ") for c in codes]
    assert starts == sorted(starts)
    for i, code in enumerate(codes):
        block = text[starts[i] : starts[i + 1] if i + 1 < len(codes) else text.index("SECTEUR I01")]
        names = [GUADELOUPE_PRINTED[insee] for insee in GUADELOUPE.sectors[code][1] if insee != "97130"]
        missing = [n for n in names if n not in block]
        assert not missing, (code, missing)


def test_tables_list_sectors_and_communes(pages):
    for code in REUNION.sectors:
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
        codes = [c for c in REUNION.sectors if c[2] == kind]
        printed = ["99G01" if c == "99I01" else c for c in codes]
        starts = [text.index(f"\n{p}\n") for p in printed]
        bounds = sorted(zip(starts, codes))
        for i, (start, code) in enumerate(bounds):
            end = bounds[i + 1][0] if i + 1 < len(bounds) else len(text)
            block = text[start:end]
            names = [PRINTED[insee] for insee in REUNION.sectors[code][1]]
            missing = [n for n in names if n not in block and n != "Saint Leu"]
            assert not missing, (code, missing)
