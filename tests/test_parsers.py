"""
Unit tests of the PDF parsing helpers (no PDF needed).

Each regression test reproduces the text of a real guide page that was once
parsed wrongly, so the bug cannot come back silently.
"""

import pytest

from communes import match_commune, normalize_name, parse_qualifier, split_part
from index_parser import index_columns, is_qualifier, merge_star_codes
from pdf_layout import Word
from sector_parser import HEADING_RE, extract_phones, heading_codes, parse_block


# ---------------------------------------------------------------- phones
@pytest.mark.parametrize(
    "line, expected",
    [
        ("01 46 74 31 09 / 31 11 / 31 12", ["01 46 74 31 09", "01 46 74 31 11", "01 46 74 31 12"]),
        ("01 45 65 77 75 / 01 45 65 80 05", ["01 45 65 77 75", "01 45 65 80 05"]),
        ("Tél. : 01.48.87.79.33", ["01 48 87 79 33"]),
        ("9, rue de l'Alliance, 94300 Vincennes", []),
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
def test_parse_block_basic() -> None:
    att, st = parse_block(
        [
            "Rattaché au GHU Paris psychiatrie",
            "& neurosciences",
            "CMP",
            "40, rue Ordener, 75018 Paris",
            "01 42 59 83 40",
            "CATTP",
            "8, rue Jean Dolfus, 75018 Paris",
            "01 42 28 83 63",
        ],
        code="75G23",
    )
    assert att == "Rattaché au GHU Paris psychiatrie & neurosciences"
    assert [(s.name, s.address, s.phones) for s in st] == [
        ("CMP", "40, rue Ordener, 75018 Paris", ["01 42 59 83 40"]),
        ("CATTP", "8, rue Jean Dolfus, 75018 Paris", ["01 42 28 83 63"]),
    ]


def test_parse_block_per_sector_cmp_of_shared_block() -> None:
    """Shared Paris 15e block: each "CMP X" line is followed by the phone of
    its own sector only. "CMP Vaugirard" (75G14) used to be glued to "CMP
    Javel" and shown for 75G16."""
    lines = [
        "CMP Vaugirard",
        "Secteur 75G14 : 01 45 65 61 19",
        "CMP Javel",
        "Secteur 75G16 : 01 45 65 61 11",
    ]
    _, st = parse_block(lines, code="75G16")
    assert [(s.name, s.phones) for s in st] == [("CMP Javel", ["01 45 65 61 11"])]
    _, st = parse_block(lines, code="75G14")
    assert [(s.name, s.phones) for s in st] == [("CMP Vaugirard", ["01 45 65 61 19"])]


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
