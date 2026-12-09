"""
Tests of parser/unit_parser.py: the intersector, non-sectorized and
emergency units of the zone pages.

Most tests feed `parse_units` hand-made pages (rows copied from real guides)
through a fake document, so they run without the PDFs. The last test reads
the real 95 guide and is skipped when it is not downloaded.
"""

from __future__ import annotations

import pytest

import unit_parser
from sector_parser import Line, parse_block
from unit_parser import is_unit, merge_headers, parse_units


def styled(rows: list[tuple[str, str]]) -> list[Line]:
    """Styled lines as `page_lines` returns them, from (kind, text) rows."""
    return [Line(text, kind=kind) for kind, text in rows]


class FakeDoc:
    """
    Stand-in for a fitz.Document whose pages are lists of styled lines.

    `parse_units` only uses `page_count` and `doc[i]`, and hands the page to
    `page_lines`, which the `pages` fixture below replaces by an identity.
    """

    def __init__(self, pages: list[list[Line]]) -> None:
        self.pages = pages
        self.page_count = len(pages)

    def __getitem__(self, i: int) -> list[Line]:
        return self.pages[i]


@pytest.fixture
def fake_pages(monkeypatch: pytest.MonkeyPatch):
    """Make `parse_units` read FakeDoc pages as already styled lines."""
    monkeypatch.setattr(unit_parser, "page_lines", lambda page: page)

    def make(*pages: list[tuple[str, str]]) -> FakeDoc:
        return FakeDoc([styled(p) for p in pages])

    return make


# Zone page of the 95 guide (p55), shortened: sector blocks, then the
# intersector list whose tags give the sectors served.
PONTOISE = [
    ("strong", "OFFRE DE SOINS ET D’ACCOMPAGNEMENTS CLASSÉE PAR ZONE DE PROXIMITÉ • 18 ANS ET +"),
    ("strong", "PONTOISE ET COMMUNES À PROXIMITÉ"),
    ("strong", "SOINS SECTORISÉS"),
    ("strong", "Secteur 95G01"),
    ("name", "CMP ADULTES"),
    ("body", "1, rue de la Gare - 95000 Cergy"),
    ("body", "01 30 00 00 01"),
    ("strong", "Secteur 95G02"),
    ("name", "CMP ADULTES OSNY"),
    ("body", "2, rue de Pontoise - 95520 Osny"),
    ("body", "01 30 00 00 02"),
    ("strong", "INTERSECTORIEL"),
    ("strong", "Secteurs 95G01 95G02"),
    ("name", "CMP - HÔPITAL NOVO"),
    ("name", "SITE DE PONTOISE"),
    ("body", "10, rue de l'Éclipse - 95000 Cergy"),
    ("body", "01 30 75 42 86"),
    ("strong", "Secteurs 95G01 95G02 95G12"),
    ("name", "AFT - HÔPITAL NOVO"),
    ("body", "6, avenue de l’Ile-de-France - 95300 Pontoise"),
    ("body", "01 30 75 46 45"),
    ("strong", "SOINS ET ACCOMPAGNEMENTS"),
    ("strong", "NON SECTORISÉS"),
    ("strong", "OFFRE DE SOINS"),
    ("name", "CMPP DE CERGY"),
    ("body", "3, place des Arts - 95000 Cergy"),
    ("body", "01 30 00 00 03"),
]


def test_parse_units_sections_owners_and_zone(fake_pages) -> None:
    """Intersector units serve the sectors of their tag, non-sectorized
    ones none; all carry the zone of the sector blocks read before."""
    units = parse_units(fake_pages(PONTOISE))
    got = [(u.structure.name, u.section, u.sub, u.age, u.structure.owners, u.zone) for u in units]
    assert got == [
        ("CMP - HÔPITAL NOVO SITE DE PONTOISE", "inter", "", "a", ["95G01", "95G02"], ["95G01", "95G02"]),
        ("AFT - HÔPITAL NOVO", "inter", "", "a", ["95G01", "95G02", "95G12"], ["95G01", "95G02"]),
        ("CMPP DE CERGY", "nonsect", "Offre de soins", "a", [], ["95G01", "95G02"]),
    ]


def test_parse_units_carries_owners_to_next_page(fake_pages) -> None:
    """A list continuing on the next page keeps its section and the
    sectors of the last tag; a new zone resets the zone codes."""
    next_page = [
        ("strong", "OFFRE DE SOINS ET D’ACCOMPAGNEMENTS CLASSÉE PAR ZONE DE PROXIMITÉ • 18 ANS ET +"),
        ("name", "HDJ - HÔPITAL NOVO"),
        ("body", "7, rue Roger - 95300 Pontoise"),
        ("body", "01 30 00 00 04"),
        # Next zone.
        ("strong", "CERGY ET COMMUNES À PROXIMITÉ"),
        ("strong", "SOINS SECTORISÉS"),
        ("strong", "Secteur 95G03"),
        ("name", "CMP"),
        ("body", "8, rue Neuve - 95000 Cergy"),
        ("body", "01 30 00 00 05"),
        ("strong", "INTERSECTORIEL"),
        ("strong", "Secteurs 95G03 95G04"),
        ("name", "EQUIPE MOBILE"),
        ("body", "9, rue Neuve - 95000 Cergy"),
        ("body", "01 30 00 00 06"),
    ]
    units = parse_units(fake_pages(PONTOISE[:21], next_page))
    got = [(u.structure.name, u.page, u.structure.owners, u.zone) for u in units]
    assert got[2:] == [
        ("HDJ - HÔPITAL NOVO", 2, ["95G01", "95G02", "95G12"], ["95G01", "95G02"]),
        ("EQUIPE MOBILE", 2, ["95G03", "95G04"], ["95G03"]),
    ]
    # The zone heading before "SOINS SECTORISÉS" is not a note of HDJ.
    assert units[2].structure.note == ""


def test_parse_units_stops_at_category_pages(fake_pages) -> None:
    """The "classée par catégorie" pages repeat the zone units: not read."""
    category = [
        ("strong", "OFFRE DE SOINS ET D’ACCOMPAGNEMENTS CLASSÉE PAR CATÉGORIE • 18 ANS ET +"),
        ("strong", "INTERSECTORIEL"),
        ("name", "CMP - HÔPITAL NOVO"),
        ("body", "10, rue de l'Éclipse - 95000 Cergy"),
        ("body", "01 30 75 42 86"),
    ]
    # The section header on the category page would restart the lists if
    # the title did not stop them, so expect only the zone page units.
    units = parse_units(fake_pages(PONTOISE, category[:1]))
    assert len(units) == 3
    assert all(u.page == 1 for u in units)


def test_parse_units_sectorized_emergencies(fake_pages) -> None:
    """75 p129: "SECTEURS 75G03, 75G04" in upper case gives the owners, and
    neither the arrondissement heading nor the "Rattachés au GHU" lines end
    up in a unit."""
    page = [
        ("strong", "URGENCES PSYCHIATRIQUES • 18 ANS ET +"),
        ("strong", "URGENCES PSYCHIATRIQUES"),
        ("strong", "1er, 2e, 3e, 4e ARRONDISSEMENTS"),
        ("strong", "SECTEUR 75G01-02"),
        ("strong", "Rattaché aux Hôpitaux de Saint-Maurice"),
        ("name", "Équipe mobile et d’accueil psychiatrique"),
        ("name", "(EMAPSY)"),
        ("body", "116 A, rue du Temple"),
        ("body", "75003 Paris"),
        ("body", "01 42 77 53 98"),
        ("strong", "5e, 6e, 7e ARRONDISSEMENTS"),
        ("strong", "SECTEURS 75G03, 75G04"),
        ("strong", "Rattachés au GHU Paris psychiatrie"),
        ("strong", "& neurosciences"),
        ("name", "Centre d’accueil et de crise (CAC)"),
        ("name", "Ginette Amado"),
        ("body", "1, rue Cabanis"),
        ("body", "75014 Paris"),
        ("body", "01 45 65 63 13"),
    ]
    units = parse_units(fake_pages(page))
    got = [(u.section, u.structure.name, u.structure.owners, u.structure.note) for u in units]
    assert got == [
        ("urg", "Équipe mobile et d’accueil psychiatrique (EMAPSY)", ["75G01-02"], ""),
        ("urg", "Centre d’accueil et de crise (CAC) Ginette Amado", ["75G03", "75G04"], ""),
    ]


def test_merge_headers() -> None:
    """Emergency headers become one "sub" line, introduction sentences and
    legends go away, upper case tags are normalized."""
    lines = styled(
        [
            ("name", "Structures répondant aux urgences psychiatriques"),
            ("name", "pour l’ensemble du Val-d’Oise"),
            ("name", "SAMU"),
            ("name", "Certains services sont implantés dans les hôpitaux généraux ; ils permettent la"),
            ("name", "près du domicile de la personne. (Carte 4)"),
            ("name", "Centre hospitalier du Sud Seine-et-Marne"),
            ("name", "Légende : En vert les structures sectorisées  /  En bleu les structures non sectorisées  /"),
            ("strong", "SECTEURS 75G03, 75G04"),
        ]
    )
    got = [(str(ln), ln.kind) for ln in merge_headers(lines)]
    assert got == [
        ("Structures répondant aux urgences psychiatriques pour l’ensemble du Val-d’Oise", "sub"),
        ("SAMU", "name"),
        ("Centre hospitalier du Sud Seine-et-Marne", "name"),
        ("Secteurs 75G03, 75G04", "strong"),
    ]


def test_is_unit_needs_name_and_postcode() -> None:
    """Map and table of contents text read as structures are dropped."""
    _, (real,) = parse_block(styled([("name", "CMPP"), ("body", "3, place des Arts - 95000 Cergy")]))
    _, (toc,) = parse_block(styled([("name", "Services d’urgences"), ("body", "3 POUR EN SAVOIR PLUS, 83")]))
    _, (nameless,) = parse_block(styled([("body", "1 inter-secteur : 95I01, Argenteuil"), ("body", "01 48 00 48 00")]))
    assert is_unit(real)
    assert not is_unit(toc)
    assert not is_unit(nameless)


def test_real_95_pontoise_intersector_units() -> None:
    """On the real 95 guide, the Pontoise intersector units serve 95G01
    and 95G02 and belong to the zone of 95G01 to 95G02."""
    pytest.importorskip("fitz")
    from build_data import guide_path
    from pdf_fonts import open_pdf

    path = guide_path("95")
    if not path.exists():
        pytest.skip("95 guide not downloaded")
    units = parse_units(open_pdf(path))
    cmp_novo = [u for u in units if u.section == "inter" and u.structure.name == "CMP - HÔPITAL NOVO SITE DE PONTOISE"]
    assert cmp_novo
    assert cmp_novo[0].structure.owners == ["95G01", "95G02"]
    assert cmp_novo[0].age == "a"
    assert not [u for u in units if not u.structure.name.strip()]
