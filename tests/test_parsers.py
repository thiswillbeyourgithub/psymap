"""
Unit tests of the PDF parsing helpers (no PDF needed).

Each regression test reproduces the text of a real guide page that was once
parsed wrongly, so the bug cannot come back silently.
"""

import doctest
import importlib

import pytest

from communes import match_commune, normalize_name, parse_qualifier, split_part
from index_parser import index_columns, is_qualifier, merge_star_codes
from pdf_layout import Word
from sector_parser import (
    HEADING_RE,
    Heading,
    HeadingScan,
    Line,
    Structure,
    block_lines,
    extract_phones,
    furniture_length,
    heading_codes,
    is_section_end,
    parse_block,
)


# ---------------------------------------------------------------- phones
@pytest.mark.parametrize(
    "line, expected",
    [
        ("01 46 74 31 09 / 31 11 / 31 12", ["01 46 74 31 09", "01 46 74 31 11", "01 46 74 31 12"]),
        ("01 45 65 77 75 / 01 45 65 80 05", ["01 45 65 77 75", "01 45 65 80 05"]),
        ("Tél. : 01.48.87.79.33", ["01 48 87 79 33"]),
        ("9, rue de l'Alliance, 94300 Vincennes", []),
        # 92 guide p25: toll-free numbers are printed in 4-3-3 groups.
        ("Tel public : 0800 835 790 (n°vert,", ["0800 835 790"]),
    ],
)
def test_extract_phones(line: str, expected: list[str]) -> None:
    assert extract_phones(line) == expected


# ---------------------------------------------------------------- sector headings
@pytest.mark.parametrize(
    "heading, codes",
    [
        ("Secteurs 75G14, 75G15, 75G16", ["75G14", "75G15", "75G16"]),
        # "Secteur 75I09 Sud" (7e) is a different service than 75I09 (17e).
        ("Secteur 75I09 Sud", ["75I09-Sud"]),
        ("Secteur 93G10", ["93G10"]),
    ],
)
def test_heading_codes(heading: str, codes: list[str]) -> None:
    assert heading_codes(HEADING_RE.match(heading)) == codes


# ---------------------------------------------------------------- sector blocks
def styled(rows: list[tuple[str, str]]) -> list[Line]:
    """Build the styled lines `page_lines` would return for ``rows``.

    Each row is ``(kind, text)`` with the kinds of `style_kind`: "name"
    (colored structure name), "strong" (other bold text), "body" (regular
    text) and "note" (italic). The rows below are copied from real pages.
    """
    return [Line(text, kind=kind) for kind, text in rows]


def test_parse_block_basic() -> None:
    att, st = parse_block(
        styled(
            [
                ("strong", "Rattaché au GHU Paris psychiatrie"),
                ("strong", "& neurosciences"),
                ("name", "CMP"),
                ("body", "40, rue Ordener, 75018 Paris"),
                ("body", "01 42 59 83 40"),
                ("name", "CATTP"),
                ("body", "8, rue Jean Dolfus, 75018 Paris"),
                ("body", "01 42 28 83 63"),
            ]
        ),
        code="75G23",
    )
    assert att == "Rattaché au GHU Paris psychiatrie & neurosciences"
    assert [(s.name, s.address, s.phones) for s in st] == [
        ("CMP", "40, rue Ordener, 75018 Paris", ["01 42 59 83 40"]),
        ("CATTP", "8, rue Jean Dolfus, 75018 Paris", ["01 42 28 83 63"]),
    ]


# Paris guide p162 (15e): one site name, then one CMP per sector, each with
# the phone of its own sector only.
P162 = styled(
    [
        ("name", "CMP Centre Eugène Millon"),
        ("body", "3-5, rue Eugène Millon"),
        ("body", "75015 Paris"),
        ("strong", "CMP Vaugirard"),
        ("body", "Secteur 75G14 : 01 45 65 61 19"),
        ("strong", "CMP Grenelle"),
        ("body", "Secteur 75G15 : 01 45 65 61 21"),
        ("strong", "CMP Javel"),
        ("body", "Secteur 75G16 : 01 45 65 61 11"),
    ]
)


@pytest.mark.parametrize(
    "code, name, phone",
    [
        ("75G14", "CMP Vaugirard", "01 45 65 61 19"),
        ("75G15", "CMP Grenelle", "01 45 65 61 21"),
        ("75G16", "CMP Javel", "01 45 65 61 11"),
    ],
)
def test_parse_block_per_sector_cmp_of_shared_block(code: str, name: str, phone: str) -> None:
    """"CMP Vaugirard" (75G14) used to be glued to "CMP Javel" and shown for
    75G16. Each unit keeps the address and the name of its site."""
    _, st = parse_block(P162, code=code)
    assert [(s.name, s.site, s.address, s.phones) for s in st] == [
        (name, "CMP Centre Eugène Millon", "3-5, rue Eugène Millon, 75015 Paris", [phone])
    ]


# Paris guide p167 (17e): owner tags in regular font under the names, floors
# inside the address, fax lines, and one hospital site split per floor.
P167 = styled(
    [
        ("strong", "Rattachés au GHU Paris psychiatrie"),
        ("strong", "& neurosciences"),
        ("name", "Unité intersectorielle d’accueil (UIA)"),
        ("name", "Unité d’hospitalisation"),
        ("body", "Secteurs 75G19, 75G20-21"),
        ("name", "Site Henri Ey"),
        ("body", "15, avenue de la Porte de Choisy"),
        ("body", "1er étage"),
        ("body", "75013 Paris"),
        ("body", "01 69 25 43 87 / 01 69 25 43 86"),
        ("body", "fax : 01 69 25 43 88"),
        ("name", "CMP Rochefort"),
        ("body", "Secteur 75G19"),
        ("body", "31-33, rue Henri Rochefort"),
        ("body", "75017 Paris"),
        ("body", "01 47 66 04 50"),
        ("name", "CATTP"),
        ("body", "Secteurs 75G20-21"),
        ("body", "5, rue Lebouteux"),
        ("body", "75017 Paris"),
        ("body", "01 44 15 99 64"),
        ("body", "fax : 01 44 15 99 63"),
        ("name", "HJ"),
        ("note", "Troubles aigus, subaigus"),
        ("body", "17, rue Armaillé"),
        ("body", "75017 Paris"),
        ("body", "01 56 68 70 22"),
        ("name", "Unités d’hospitalisation"),
        ("name", "Site Henri Ey"),
        ("body", "15, avenue de la Porte de Choisy"),
        ("body", "1er étage"),
        ("body", "75013 Paris"),
        ("body", "Secteur 75G19"),
        ("body", "3e étage"),
        ("body", "01 69 25 44 00"),
        ("body", "Secteur 75G20"),
        ("body", "4e étage"),
        ("body", "01 69 25 44 11"),
        ("body", "Secteur 75G21"),
        ("body", "5e étage"),
        ("body", "01 69 25 44 21"),
    ]
)


def test_parse_block_owner_tags_and_floors() -> None:
    """The owner tags used to be ignored (CMP Rochefort shown for 75G20) and
    the floors used to become structure names ("3e étage")."""
    _, st = parse_block(P167, code="75G19")
    got = [(s.name, s.address, s.phones, s.fax, s.note) for s in st]
    assert got == [
        (
            "Unité intersectorielle d’accueil (UIA) Unité d’hospitalisation",
            "Site Henri Ey, 15, avenue de la Porte de Choisy, 1er étage, 75013 Paris",
            ["01 69 25 43 87", "01 69 25 43 86"],
            ["01 69 25 43 88"],
            "",
        ),
        ("CMP Rochefort", "31-33, rue Henri Rochefort, 75017 Paris", ["01 47 66 04 50"], [], ""),
        ("HJ", "17, rue Armaillé, 75017 Paris", ["01 56 68 70 22"], [], "Troubles aigus, subaigus"),
        (
            "Unités d’hospitalisation",
            "Site Henri Ey, 15, avenue de la Porte de Choisy, 3e étage, 75013 Paris",
            ["01 69 25 44 00"],
            [],
            "",
        ),
    ]
    _, st = parse_block(P167, code="75G20")
    assert [s.name for s in st] == [
        "Unité intersectorielle d’accueil (UIA) Unité d’hospitalisation",
        "CATTP",
        "HJ",
        "Unités d’hospitalisation",
    ]
    assert st[1].fax == ["01 44 15 99 63"]
    assert "4e étage" in st[3].address


def test_parse_block_names_sub_sector_units_of_merged_sector() -> None:
    """The 75G20-21 card used to show two "Unités d'hospitalisation" that only
    differed by their floor, then one merged row whose note repeated both
    phones: each unit is a row named after its sub-sector, its phone shown
    once."""
    _, st = parse_block(P167, code="75G20-21")
    units = [s for s in st if s.name.startswith("Unités d’hospitalisation")]
    assert [(s.name, s.address, s.phones, s.note) for s in units] == [
        (
            "Unités d’hospitalisation (secteur 75G20)",
            "Site Henri Ey, 15, avenue de la Porte de Choisy, 4e étage, 75013 Paris",
            ["01 69 25 44 11"],
            "",
        ),
        (
            "Unités d’hospitalisation (secteur 75G21)",
            "Site Henri Ey, 15, avenue de la Porte de Choisy, 5e étage, 75013 Paris",
            ["01 69 25 44 21"],
            "",
        ),
    ]


def test_parse_block_glues_a_word_cut_at_a_line_end() -> None:
    """92 guide p38 cuts "hospitali-" / "sation" in a name: the name used to
    keep the hyphen, so it differed from the same unit printed whole p27 (and
    the two copies were shown twice). A compound word keeps its hyphen."""
    lines = styled(
        [
            ("name", "EPS Erasme - Unité d'hospitali-"),
            ("name", "sation de psychiatrie générale"),
            ("body", "143 av. Armand Guillebaud"),
            ("body", "92160 ANTONY"),
            ("body", "01 46 74 31 09 / 31 11 / 31 12"),
            ("name", "Centre médico-"),
            ("name", "psychologique"),
            ("body", "143 av. Armand Guillebaud"),
            ("body", "92160 ANTONY"),
            ("body", "01 46 74 31 00"),
            # Further down the same block prints the word whole.
            ("name", "- Unité d'hospitalisation de"),
            ("name", "jour"),
            ("body", "145 av. Armand Guillebaud"),
            ("body", "92160 ANTONY"),
            ("body", "01 46 74 31 71"),
        ]
    )
    _, st = parse_block(lines)
    assert [s.name for s in st][:2] == [
        "EPS Erasme - Unité d'hospitalisation de psychiatrie générale",
        "Centre médico-psychologique",
    ]


def test_parse_block_emails_units_and_slash_tags() -> None:
    """94 guide p66: "fax" lines without colon, emails, "- Unité" sub-units of
    a named group and owner tags separated by "/" over two lines."""
    lines = styled(
        [
            ("name", "Centre médico-psychologique CMP"),
            ("name", "Artemisia"),
            ("body", "70, rue de Fontenay"),
            ("body", "94300 Vincennes"),
            ("body", "01 43 28 96 18"),
            ("body", "fax 01 43 28 70 33"),
            ("body", "secretariat.cmpvincennes@ght94n.fr"),
            ("name", "Unités d’hospitalisation « Sarah Bernhardt »"),
            ("strong", "- Unité d’hospitalisation entrants protégée"),
            ("strong", "Centre hospitalier les Murets"),
            ("body", "17 rue du Général Leclerc"),
            ("body", "94510 La Queue-en-Brie"),
            ("body", "01 45 93 71 82"),
            ("body", "secretariat.1er-secteur@ght94n.fr"),
            ("strong", "- Unité d’entrants ouverte"),
            ("strong", "Centre hospitalier les Murets"),
            ("body", "17, rue du Général Leclerc"),
            ("body", "94510 La Queue-en-Brie"),
            ("body", "01 45 93 71 82"),
            ("strong", "Secteurs 94G01 / 94G02 / 94G03 / 94G04"),
            ("strong", "/ 94G05"),
            ("name", "Équipe Mobile Psychiatrie Précarité EMPP"),
            ("body", "17, rue du Général Leclerc"),
            ("body", "94510 La Queue-en-Brie"),
            ("body", "01 45 93 77 09"),
            ("body", "empp@ght94n.fr"),
        ]
    )
    _, st = parse_block(lines, code="94G01")
    assert [(s.name, s.phones, s.fax, s.emails) for s in st] == [
        (
            "Centre médico-psychologique CMP Artemisia",
            ["01 43 28 96 18"],
            ["01 43 28 70 33"],
            ["secretariat.cmpvincennes@ght94n.fr"],
        ),
        (
            "Unités d’hospitalisation « Sarah Bernhardt » - Unité d’hospitalisation entrants protégée",
            ["01 45 93 71 82"],
            [],
            ["secretariat.1er-secteur@ght94n.fr"],
        ),
        ("Unités d’hospitalisation « Sarah Bernhardt » - Unité d’entrants ouverte", ["01 45 93 71 82"], [], []),
        ("Équipe Mobile Psychiatrie Précarité EMPP", ["01 45 93 77 09"], [], ["empp@ght94n.fr"]),
    ]
    assert st[1].address.startswith("Centre hospitalier les Murets, 17 rue")
    assert st[3].owners == ["94G01", "94G02", "94G03", "94G04", "94G05"]
    _, st = parse_block(lines, code="94G06")
    assert [s.name for s in st] == [
        "Centre médico-psychologique CMP Artemisia",
        "Unités d’hospitalisation « Sarah Bernhardt » - Unité d’hospitalisation entrants protégée",
        "Unités d’hospitalisation « Sarah Bernhardt » - Unité d’entrants ouverte",
    ]


def test_parse_block_tag_continuation_in_same_style() -> None:
    """77 guide p60: a tag wrapped without separator continues on a line of
    the same style. Regression: "77G05 77G06 77G07" was read as the end of
    the address of the structure before the tag."""
    tag = ("NunitoSans-Bold", 0)
    lines = [
        Line("PSYCHIATRIE D'URGENCE ET DE LIAISON - GHSIF", kind="name"),
        Line("270, avenue Marc Jacquet", kind="body"),
        Line("77000 Melun", kind="body"),
        Line("01 81 74 19 23", kind="body"),
        Line("Secteurs 77G01 77G02 77G03 77G04", kind="strong", style=tag),
        Line("77G05 77G06 77G07", kind="strong", style=tag),
        Line("EMPP ÉQUIPE MOBILE PSYCHIATRIE PRÉCARITÉ EPSYLONE - GHSIF", kind="name"),
        Line("2, rue Fréteau de Pény", kind="body"),
        Line("77000 Melun", kind="body"),
        Line("01 64 71 69 45", kind="body"),
    ]
    _, st = parse_block(lines)
    assert [(s.address, s.owners) for s in st] == [
        ("270, avenue Marc Jacquet, 77000 Melun", []),
        ("2, rue Fréteau de Pény, 77000 Melun", ["77G01", "77G02", "77G03", "77G04", "77G05", "77G06", "77G07"]),
    ]


def test_parse_block_name_after_email_is_new_structure() -> None:
    """75 guide p154: a team with only notes and an email, then the next
    structure. Regression: "SAFT" was glued to the ELIAHS 13 name because
    no address had been read. A name after notes alone stays the site of
    the same structure ("Institut Paris Brune", 75G17)."""
    lines = styled(
        [
            ("name", "Équipe de Liaison Intersectorielle d’Accompagnement"),
            ("name", "entre Habitat et Soins ELIAHS 13"),
            ("note", "Sur orientation du service social."),
            ("body", "eliahs13@asm13.org"),
            ("name", "SAFT Accueil familial thérapeutique"),
            ("name", "Hôpital L’Eau vive"),
            ("body", "11 rue Albert Bayet"),
            ("body", "75013 Paris"),
            ("body", "01 40 77 43 00"),
            ("name", "Unité de soins psycho-sociaux HJ"),
            ("note", "Réservé aux patients du secteur."),
            ("name", "Institut Paris Brune"),
            ("body", "49 boulevard Brune"),
            ("body", "75014 Paris"),
            ("body", "01 40 52 66 66"),
        ]
    )
    _, st = parse_block(lines, code="75G12")
    assert [(s.name, s.phones, s.emails) for s in st] == [
        (
            "Équipe de Liaison Intersectorielle d’Accompagnement entre Habitat et Soins ELIAHS 13",
            [],
            ["eliahs13@asm13.org"],
        ),
        ("SAFT Accueil familial thérapeutique Hôpital L’Eau vive", ["01 40 77 43 00"], []),
        ("Unité de soins psycho-sociaux HJ Institut Paris Brune", ["01 40 52 66 66"], []),
    ]


def test_parse_block_acronym_name_after_notes_is_new_structure() -> None:
    """78 guide p60: the SAMU with its bold "15", the CUMP with a description
    and no address, then the CPOA. Regression: the three were one structure
    named "SAMU Cellule ... (CUMP 78) Centre hospitalier de Versailles Centre
    psychiatrique d'orientation et d'accueil (CPOA)" with the CPOA address,
    because a name after notes was read as a site of the same structure. The
    CPOA carries its own acronym, so it starts a new structure."""
    lines = styled(
        [
            ("name", "SAMU"),
            ("strong", "15"),
            ("name", "Cellule d’urgence médico-psychologique 78 (CUMP 78)"),
            ("name", "Centre hospitalier de Versailles"),
            ("body", "Rattachée au SAMU, elle intervient à l’occasion d’évènements"),
            ("body", "exceptionnels (attentats, accidents graves)."),
            ("name", "Centre psychiatrique d’orientation et d’accueil (CPOA)"),
            ("strong", "Service d’urgence psychiatrique régional"),
            ("strong", "(à partir de 16 ans)"),
            ("body", "1, rue Cabanis - 75014 Paris"),
            ("body", "01 45 65 81 09"),
        ]
    )
    _, st = parse_block(lines, code="78")
    assert [(s.name, s.address, s.phones) for s in st] == [
        ("SAMU", "", ["15"]),
        ("Cellule d’urgence médico-psychologique 78 (CUMP 78) Centre hospitalier de Versailles", "", []),
        ("Centre psychiatrique d’orientation et d’accueil (CPOA)", "1, rue Cabanis - 75014 Paris", ["01 45 65 81 09"]),
    ]


def test_parse_block_services_after_notes_stay_with_structure() -> None:
    """75 guide p159: the CPBB has notes but no address, then lists its
    services "Consultations / HJ ... / Équipe mobile ... (EMIP)". Only the
    first name of the run decides whether a new structure starts, so the
    "(EMIP)" acronym further down must not drop the CPBB name."""
    lines = styled(
        [
            ("name", "Centre de psychopathologie"),
            ("name", "périnatale (CPBB)"),
            ("note", "Femmes enceintes, enfants de moins de 3 ans"),
            ("name", "Consultations"),
            ("name", "HJ Centre jour Grain d’Aile"),
            ("name", "Équipe mobile d’intervention précoce (EMIP)"),
            ("body", "26, boulevard Brune, 75014 Paris"),
            ("body", "01 45 65 64 80"),
        ]
    )
    _, st = parse_block(lines, code="75")
    assert [s.name for s in st] == [
        "Centre de psychopathologie périnatale (CPBB) Consultations HJ Centre jour Grain d’Aile"
        " Équipe mobile d’intervention précoce (EMIP)"
    ]


def test_parse_block_description_bullets_and_hours() -> None:
    """93 guide p29 (and 75 p30): the CPOA description has opening hours and
    lower case bullets after "circonstances :". Regressions: "24 heures sur
    24, 7 jours sur 7" was read as an address, and each bullet became a unit
    named "CPOA - adressée par ..." with the rest of the sentence as its
    address. Lower case bullets right under an address are units though
    ("- unité de suicidologie,", 94 guide p85)."""
    cpoa = styled(
        [
            ("name", "Centre psychiatrique"),
            ("name", "d’orientation et d’accueil CPOA"),
            ("strong", "24 heures sur 24, 7 jours sur 7"),
            ("strong", "Situé au Centre hospitalier Sainte-Anne, le CPOA accueille toute"),
            ("strong", "personne quelles que soient les circonstances :"),
            ("strong", "- venant d’elle-même ou accompagnée par des proches ;"),
            ("strong", "- adressée par un médecin, un hôpital général ou conduite"),
            ("strong", "par des services sociaux."),
            ("body", "Hôpital Sainte-Anne, 1, rue Cabanis - 75014 Paris"),
            ("body", "01 45 65 81 09"),
        ]
    )
    _, st = parse_block(cpoa, code="93")
    assert [(s.name, s.address) for s in st] == [
        ("Centre psychiatrique d’orientation et d’accueil CPOA", "Hôpital Sainte-Anne, 1, rue Cabanis - 75014 Paris"),
    ]
    assert "- adressée par un médecin" in " ".join(st[0].note_lines)

    units = styled(
        [
            ("name", "Unités d’hospitalisation"),
            ("strong", "Hôpital du Kremlin-Bicêtre"),
            ("body", "78, rue du Général Leclerc"),
            ("body", "94275 Le Kremlin-Bicêtre Cedex"),
            ("body", "01 45 21 22 78"),
            ("body", "- unité de soins intensifs psychiatriques,"),
            ("body", "- unité de suicidologie,"),
            ("body", "- unité de pathologies complexes et"),
            ("body", "résistantes."),
        ]
    )
    _, st = parse_block(units, code="94")
    # The list punctuation is dropped, and the tail of a wrapped item
    # ("résistantes.") no longer ends the address.
    assert [s.name for s in st] == [
        "Unités d’hospitalisation",
        "Unités d’hospitalisation - unité de soins intensifs psychiatriques",
        "Unités d’hospitalisation - unité de suicidologie",
        "Unités d’hospitalisation - unité de pathologies complexes et résistantes",
    ]
    assert st[-1].address == "Hôpital du Kremlin-Bicêtre, 78, rue du Général Leclerc, 94275 Le Kremlin-Bicêtre Cedex"


def test_parse_block_toll_free_phone_and_hyphen_wrapped_website() -> None:
    """93 guide p82: "0800 971 721" was not read as a phone and, with the
    pieces of a website wrapped after "-", ended up in the address."""
    lines = styled(
        [
            ("name", "Etap'ADO"),
            ("body", "23, rue Delizy"),
            ("body", "93500 Pantin"),
            ("body", "0800 971 721"),
            ("body", "etapado@sauvegarde93.fr"),
            ("body", "www.sauvegarde93.fr/etap-ado-"),
            ("body", "service-accueil-ecoute-adolescents-"),
            ("body", "difficulte"),
        ]
    )
    _, st = parse_block(lines, code="93")
    assert [(s.address, s.phones, s.note_lines) for s in st] == [("23, rue Delizy, 93500 Pantin", ["0800 971 721"], [])]


def test_parse_block_bold_label_after_city_is_a_note() -> None:
    """77 guide p23 and 75 guide p165: a bold line right after the city line
    is a description or phone label, it used to end the address
    ("..., 77300 Fontainebleau, En journée, pavillon")."""
    lines = styled(
        [
            ("name", "Centre hospitalier du Sud Seine-et-Marne"),
            ("strong", "Site de Fontainebleau"),
            ("body", "55, boulevard Maréchal Joffre - 77300 Fontainebleau"),
            ("strong", "En journée, pavillon"),
            ("note", "Mère-enfant"),
            ("body", "01 60 74 12 96"),
            ("strong", "La nuit, bâtiment"),
            ("note", "« Nouvel Hôpital »"),
            ("body", "01 60 74 32 10"),
            ("name", "Unité d’hospitalisation"),
            ("strong", "Site Sainte-Anne"),
            ("body", "1, rue Cabanis"),
            ("body", "75014 Paris"),
            ("strong", "Hospitalisations complètes"),
            ("body", "(pavillon Benjamin Ball) :"),
            ("body", "01 45 65 80 75"),
        ]
    )
    _, st = parse_block(lines)
    assert [(s.address, s.note_lines) for s in st] == [
        (
            "Site de Fontainebleau, 55, boulevard Maréchal Joffre - 77300 Fontainebleau",
            ["En journée, pavillon", "Mère-enfant", "La nuit, bâtiment", "« Nouvel Hôpital »"],
        ),
        (
            "Site Sainte-Anne, 1, rue Cabanis, 75014 Paris",
            ["Hospitalisations complètes", "(pavillon Benjamin Ball) :"],
        ),
    ]


def test_parse_block_italic_bullets_are_notes() -> None:
    """93 guide p152: italic bullets describe the structure, they used to
    make units, the last one ("CAIRE 93 ... - Participer à
    l'homogénéisation") taking the address. 94 guide p28: a name after an
    italic bullet list is the next structure, not a continuation of the
    name."""
    lines = styled(
        [
            ("name", "CAIRE 93 - Coordination d’actions"),
            ("name", "EPS Ville-Évrard"),
            ("note", "- Établir un réseau actif de RPS"),
            ("note", "- Participer à l’homogénéisation"),
            ("note", "des compétences"),
            ("note", "Pavillon Vendée - RDC"),
            ("body", "202, avenue Jean Jaurès"),
            ("body", "93330 Neuilly-sur-Marne"),
            ("body", "01 43 09 33 26"),
            ("name", "Hospitalisation à temps complet"),
            ("note", "- Unité de soins et d’observation Dolto (USO)"),
            ("note", "4-9 ans"),
            ("name", "Service d’accueil familial thérapeutique"),
            ("body", "7, rue Benserade"),
            ("body", "94250 Gentilly"),
            ("body", "01 41 24 37 83"),
        ]
    )
    _, st = parse_block(lines)
    assert [(s.name, s.address) for s in st if s.phones] == [
        ("CAIRE 93 - Coordination d’actions EPS Ville-Évrard", "202, avenue Jean Jaurès, 93330 Neuilly-sur-Marne"),
        ("Service d’accueil familial thérapeutique", "7, rue Benserade, 94250 Gentilly"),
    ]


def test_parse_block_joins_site_name_wrapped_after_function_word() -> None:
    """94 guide p77: "Centre hospitalier Intercommunal de" went to the notes
    and "Villeneuve-Saint-Georges" alone to the address. Regular text ending
    the same way is a description and stays out of the address (75 guide
    p174)."""
    lines = styled(
        [
            ("name", "Unité d’hospitalisation"),
            ("strong", "Centre hospitalier Intercommunal de"),
            ("strong", "Villeneuve-Saint-Georges"),
            ("body", "40, allée de la Source"),
            ("body", "94195 Villeneuve-Saint-Georges"),
            ("body", "01 43 86 24 83"),
            ("name", "Plateforme de réhabilitation"),
            ("body", "Dispositif d’évaluation et de soins de"),
            ("body", "réhabilitation psychosociale"),
            ("body", "18-20, rue d’Auvergne"),
            ("body", "75009 Paris"),
            ("body", "01 42 81 27 22"),
        ]
    )
    _, st = parse_block(lines)
    assert [(s.address, s.note_lines) for s in st] == [
        ("Centre hospitalier Intercommunal de Villeneuve-Saint-Georges, 40, allée de la Source, 94195 Villeneuve-Saint-Georges", []),
        ("18-20, rue d’Auvergne, 75009 Paris", ["Dispositif d’évaluation et de soins de", "réhabilitation psychosociale"]),
    ]


def test_parse_block_skips_repeated_name_line() -> None:
    """93 guide p39 prints "Unité de pédopsychiatrie périnatale" twice
    around "EPS Ville-Évrard": the name used to repeat it."""
    lines = styled(
        [
            ("name", "Unité de pédopsychiatrie périnatale"),
            ("name", "EPS Ville-Évrard"),
            ("name", "Unité de pédopsychiatrie périnatale"),
            ("note", "0 - 1 an et demi"),
            ("body", "53/55, boulevard de la Boissière"),
            ("body", "93130 Noisy-le-Sec"),
            ("body", "01 48 58 96 04"),
        ]
    )
    _, st = parse_block(lines)
    assert [s.name for s in st] == ["Unité de pédopsychiatrie périnatale EPS Ville-Évrard"]


def test_parse_block_description_before_phone_is_not_an_address() -> None:
    """92 guide p21 prints no address for the AJA apartments: the phone
    line used to count as an address, so the description line before it
    became one ("(4 places) et studio")."""
    lines = styled(
        [
            ("name", "Appartements à visée"),
            ("name", "thérapeutique (AJA)"),
            ("body", "appartement communautaire"),
            ("body", "(4 places) et studio"),
            ("body", "01 41 32 24 20"),
        ]
    )
    _, st = parse_block(lines)
    assert [(s.address, s.note, s.phones) for s in st] == [
        ("", "appartement communautaire (4 places) et studio", ["01 41 32 24 20"])
    ]


def test_parse_block_drops_wrapped_websites() -> None:
    """93 guide p34, p118 and p133: websites are dropped, and so must be
    their wrapped tails. Regression: "et-jacques-prevert/" and
    "residence-handicap/la-maison-du- pommier-pourpre/" ended up as notes."""
    lines = styled(
        [
            ("name", "CMPP Camille Claudel"),
            ("body", "35, rue Danielle Casanova"),
            ("body", "93200 Saint-Denis"),
            ("body", "01 42 43 90 51"),
            ("body", "www.eu-asso.fr/cmpp-camille-claudel-"),
            ("body", "et-jacques-prevert/"),
            ("name", "MAS Le Pommier pourpre"),
            ("body", "2, avenue Romain Rolland"),
            ("body", "93200 Saint-Denis"),
            ("body", "01 49 71 39 50"),
            ("body", "adef-residences.com/etablissement/"),
            ("body", "residence-handicap/la-maison-du-"),
            ("body", "pommier-pourpre/"),
            ("name", "GEM Les Envolées"),
            ("note", "Pavillon L3"),
            ("body", "Boulevard Robert Ballanger"),
            ("body", "93600 Aulnay-sous-Bois"),
            ("body", "gemlesenvolees.wordpress.com/"),
        ]
    )
    _, st = parse_block(lines, code="93")
    assert [(s.name, s.note_lines) for s in st] == [
        ("CMPP Camille Claudel", []),
        ("MAS Le Pommier pourpre", []),
        ("GEM Les Envolées", ["Pavillon L3"]),
    ]


def test_parse_block_drops_white_labels_from_notes() -> None:
    """93 guide p29: white text is printed on a coloured background (map
    labels, a commune above a sector tag), never part of a description.
    Regression: the CAC note was "NEUILLY-SUR-MARNE" and the CPOA note ended
    with "Bobigny Bondy Montreuil"."""
    white = ("NunitoSans-Bold", 0xFFFFFF)
    lines = [
        Line("Centre d’accueil et de crise CAC", kind="name"),
        Line("NEUILLY-SUR-MARNE", kind="strong", style=white),
        Line("202, avenue Jean Jaurès", kind="body"),
        Line("93330 Neuilly-sur-Marne", kind="body"),
        Line("01 43 09 35 30", kind="strong", style=white),
        Line("Centre psychiatrique d’orientation et d’accueil (CPOA)", kind="name"),
        Line("Urgences psychiatriques et accueils sans RDV", kind="note"),
        Line("1, rue Cabanis - 75014 Paris", kind="body"),
        Line("01 45 65 81 09", kind="strong", style=white),
        Line("Bobigny", kind="strong", style=white),
        Line("Bondy", kind="strong", style=white),
    ]
    _, st = parse_block(lines, code="93")
    assert [(s.name, s.phones, s.note_lines) for s in st] == [
        ("Centre d’accueil et de crise CAC", ["01 43 09 35 30"], []),
        (
            "Centre psychiatrique d’orientation et d’accueil (CPOA)",
            ["01 45 65 81 09"],
            ["Urgences psychiatriques et accueils sans RDV"],
        ),
    ]


def test_block_lines_drops_single_zone_labels() -> None:
    # 92 guide p23: the "ADULTES" page tab and the "LEVALLOIS-PERRET" zone
    # label at the page bottom follow the phone of the last structure and
    # used to end its notes. The wrapped "BILLANCOURT" of "BOULOGNE-" is
    # address text, and "URGENCES" still closes the block.
    page = [
        Line(text, kind=kind)
        for kind, text in [
            ("name", "HDJ"),
            ("body", "23 rue de Plaisance, 92250 LA GARENNE-COLOMBES"),
            ("body", "01 41 19 75 20"),
            ("strong", "ADULTES"),
            ("strong", "LEVALLOIS-PERRET"),
            ("name", "CMP"),
            ("body", "41 rue de Saint Denis, 92100 BOULOGNE-"),
            ("body", "BILLANCOURT"),
            ("strong", "URGENCES"),
            ("name", "SAU"),
        ]
    ]
    heading = Heading(codes=["92G01"], body_start=0, sectorised=True)
    block = block_lines(HeadingScan(pages=[page], headings=[]), pno=1, lines=page, heading=heading)
    assert [str(ln) for ln in block] == [
        "HDJ",
        "23 rue de Plaisance, 92250 LA GARENNE-COLOMBES",
        "01 41 19 75 20",
        "CMP",
        "41 rue de Saint Denis, 92100 BOULOGNE-",
        "BILLANCOURT",
    ]


def test_structure_address_joins_hyphenated_city() -> None:
    # 92 guide p80: "92100 BOULOGNE-" / "BILLANCOURT" read as
    # "BOULOGNE-, BILLANCOURT"; Unicode spaces ("85\u2005bis") kept the
    # p80 copy of a p30 unit from being merged with it.
    st = Structure(name="CMP", address_lines=["41\u2005rue de Saint Denis", "92100 BOULOGNE-", "BILLANCOURT"])
    assert st.address == "41 rue de Saint Denis, 92100 BOULOGNE-BILLANCOURT"


def test_furniture_length_scope_box() -> None:
    # 75 guide p86: the box of the "adolescents et jeunes adultes" pages
    # followed the email of BAPU Luxembourg and ended up in its notes.
    page = [
        Line(text, kind="body", style=("NunitoSans-Regular", 0))
        for text in [
            "bapu.paris@croix-rouge.fr",
            "Cette partie recense uniquement les dispositifs de soins et d’accompagnements",
            "spécialement dédiés aux adolescents et jeunes adultes.",
            "En fonction de son âge, la personne concernée peut également être accueillie",
            "dans les structures « enfants » ou « adultes » recensées dans ce guide.",
            "01 43 29 65 72",
        ]
    ]
    assert [furniture_length(page, i) for i in range(len(page))] == [0, 4, 0, 0, 0, 0]


def test_parse_block_labelled_phones() -> None:
    """Paris guide p43 (75I06): bold "label :" lines before a phone are units
    of the CMP. The age range used to be eaten as a note, and the fax glued
    on the phone line was read as a phone."""
    _, st = parse_block(
        styled(
            [
                ("name", "CMP"),
                ("body", "26, boulevard Brune"),
                ("body", "75014 Paris"),
                ("strong", "Petite et jeune enfance : 2-6 ans :"),
                ("body", "01 45 65 81 25"),
                ("strong", "Grande enfance : 6-12 ans :"),
                ("body", "01 45 65 61 15 / fax : 01 43 20 48 99"),
            ]
        ),
        code="75I06",
    )
    assert [(s.name, s.address, s.phones, s.fax) for s in st] == [
        ("CMP - Petite et jeune enfance : 2-6 ans", "26, boulevard Brune, 75014 Paris", ["01 45 65 81 25"], []),
        ("CMP - Grande enfance : 6-12 ans", "26, boulevard Brune, 75014 Paris", ["01 45 65 61 15"], ["01 43 20 48 99"]),
    ]


@pytest.mark.parametrize(
    "rows, email",
    [
        # "mail" prefix and email wrapped after a "-" of the domain (92 guide).
        ([("body", "mail 92g01-thoretton@eps-"), ("body", "rogerprevot.fr")], "92g01-thoretton@eps-rogerprevot.fr"),
        # "ʧ" is how some guides encode the "@" glyph.
        ([("body", "cmp.pierrefitteʧch-stdenis.fr")], "cmp.pierrefitte@ch-stdenis.fr"),
        ([("body", "Mail : cmp@exemple.fr")], "cmp@exemple.fr"),
    ],
)
def test_parse_block_emails(rows: list[tuple[str, str]], email: str) -> None:
    head = [("name", "CMP"), ("body", "1, rue de Paris"), ("body", "75001 Paris"), ("body", "01 00 00 00 00")]
    _, st = parse_block(styled(head + rows), code="75G01")
    assert st[0].emails == [email]


def test_parse_block_tag_without_previous_name() -> None:
    """A tag after a structure without a styled name used to crash
    (`base` was None when opening a unit of the current site), as on a
    continuation page of the 94 guide."""
    _, st = parse_block(
        styled(
            [
                ("body", "12, rue Pasteur - 94000 Créteil"),
                ("body", "01 45 00 00 01"),
                ("strong", "Secteurs 94G01 / 94G02"),
                ("strong", "Unité mobile"),
                ("body", "01 45 00 00 02"),
            ]
        )
    )
    # No crash, and no phone lost.
    assert sorted(p for s in st for p in s.phones) == ["01 45 00 00 01", "01 45 00 00 02"]


@pytest.mark.parametrize(
    "kind, text, expected",
    [
        ("strong", "INTERSECTORIEL", True),
        ("strong", "URGENCES", True),
        # 95 guide p26: a structure name, inside the 95I01 block.
        ("name", "URGENCES PSYCHIATRIQUES -", False),
        ("name", "CMP Rochefort", False),
    ],
)
def test_is_section_end(kind: str, text: str, expected: bool) -> None:
    assert is_section_end(Line(text, kind=kind)) is expected


# ---------------------------------------------------------------- communes
def test_normalize_and_split() -> None:
    assert normalize_name("L’Île Saint-Denis") == "l ile saint denis"
    assert normalize_name("St-Ouen") == "saint ouen"
    assert split_part("Saint-Denis (sud)") == ("Saint-Denis", "sud")
    assert split_part("Étampes Est") == ("Étampes", "Est")


OFFICIAL = [
    {"nom": "Saint-Ouen-sur-Seine", "code": "93070", "codesPostaux": ["93400"]},
    {"nom": "Saint-Denis", "code": "93066", "codesPostaux": ["93200"]},
    {"nom": "Bondy", "code": "93010", "codesPostaux": ["93140"]},
]


@pytest.mark.parametrize(
    "label, insee, part",
    [
        ("Saint-Denis (sud)", "93066", "sud"),
        ("St-Ouen", "93070", ""),  # old name, unique word prefix
        ("ondy", "93010", ""),  # broken "B" glyph of the 93 guide
        ("Saint", None, ""),  # ambiguous prefix: no guess
    ],
)
def test_match_commune(label: str, insee: str | None, part: str) -> None:
    c, p = match_commune(label, OFFICIAL)
    assert (c["code"] if c else None) == insee
    if c:
        assert p == part


# ---------------------------------------------------------------- qualifiers
@pytest.mark.parametrize(
    "qualifier, ranges",
    [
        ("1-111, 2-132", [[1, 1, 111], [0, 2, 132]]),
        ("51-FIN, 48-FIN", [[1, 51, None], [0, 48, None]]),
        ("IMPAIRS, 26-FIN", [[1, 1, None], [0, 26, None]]),
        ("", []),
        # Montreuil arrow notation (">" sometimes comes out as "ʑ").
        ("Pairs 2 > 84 - Impairs 1 > 105", [[0, 2, 84], [1, 1, 105]]),
        ("Pairs 86 ʑ 354 - Impairs 109 ʑ Fin", [[0, 86, 354], [1, 109, None]]),
        ("38 > 84 Impairs 85 > 93", [[None, 38, 84], [1, 85, 93]]),
        ("21 - 23- 25", [[None, 21, 21], [None, 23, 23], [None, 25, 25]]),
        # Ambiguous trailing parity word: left for the user to read.
        ("Pairs 2 > 24 Impairs", None),
    ],
)
def test_parse_qualifier(qualifier: str, ranges: list | None) -> None:
    assert parse_qualifier(qualifier) == ranges


@pytest.mark.parametrize(
    "tokens, expected",
    [
        (["51-FIN,", "48-FIN"], True),
        (["IMPAIRS"], True),
        (["2-26QUATER"], True),
        (["Pairs", "2", ">", "84", "-", "Impairs", "1", ">", "105"], True),
        (["4", "Septembre", "rue"], False),
        ([], False),
    ],
)
def test_is_qualifier(tokens: list[str], expected: bool) -> None:
    assert is_qualifier(tokens) is expected


def test_merge_star_codes() -> None:
    assert merge_star_codes(["Abc", "rue", "7", "75G05-06", "141", "*", "A", "38"]) == [
        "Abc", "rue", "7", "75G05-06", "141", "*A", "38",
    ]


# ---------------------------------------------------------------- index layout
def test_index_columns_ignores_street_named_nom() -> None:
    """Paris index page 294: the street "Nom de Jésus cour" starts with the
    column header word "Nom". It used to be taken for a header, so the table
    body started under it and the ~95 rows above were dropped."""
    words = [Word(16, 41, 30, 49, "Nom"), Word(203, 41, 217, 49, "Nom")]
    for i in range(10):
        y = 60 + 10 * i
        words.append(Word(100, y, 125, y + 8, "75G03"))
        words.append(Word(290, y, 315, y + 8, "75G03"))
    words.append(Word(16, 528, 30, 536, "Nom"))  # the street, low on the page
    cols, body_top = index_columns(words)
    assert cols == [16.0, 203.0]
    assert body_top < 60


@pytest.mark.parametrize("module", ["contact_details", "guide_lines", "sector_headings", "sector_parser", "structure_names"])
def test_guide_parser_doctests(module: str) -> None:
    """The examples in the docstrings of the guide parser modules, e.g. extract_phones("01 46 74 31 09 / 31 11 / 31 12")."""
    assert doctest.testmod(importlib.import_module(module)).failed == 0
