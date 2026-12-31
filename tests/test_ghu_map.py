"""
Tests of parser/ghu_map.py: the adult sectors of the Paris 17e read from the
GHU Paris map instead of the 2021 Psycom street index. The rules on small
hand-made polygons first, then the committed polygons and the built
web/data.jsonl.

Written with Claude Code.
"""

import doctest
import hashlib

import ghu_map
from ban import Voie, in_ranges
from communes import parse_qualifier
from ghu_map import GHU_SHA256, MAP_KEY, map_row, read_polygons, sector_at
from paths import GHU_FILE

# Two squares side by side: N above S.
POLYS = {"N": [(0.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)], "S": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]}
PARIS_17 = 16  # commune index of 75117 in web/data.jsonl


def test_doctests():
    assert doctest.testmod(ghu_map).failed == 0


def test_a_point_outside_every_polygon_takes_the_nearest():
    # Just above N (y = 2.1) and just below S (y = -0.1).
    assert sector_at(POLYS, 0.5, 2.1) == ("N", False)
    assert sector_at(POLYS, 0.5, -0.1) == ("S", False)
    assert sector_at(POLYS, 0.5, 0.5) == ("S", True)


def test_a_row_inside_one_polygon_keeps_its_qualifier_with_a_note_when_it_moves():
    v = Voie(id="x", insee="75117", name="Rue X", points=[(1, 0.5, 1.5), (3, 0.5, 1.6)])
    rows, moved = map_row(["X rue", PARIS_17, "1-FIN", [[1, 1, None]], "S", "75I09", 9], v, POLYS)
    assert rows == [["X rue", PARIS_17, "1-FIN", [[1, 1, None]], "N", "75I09", 9, {"g": MAP_KEY, "n": "Le guide Psycom 2021 donnait S."}]]
    assert moved == {("S", "N"): 2}


def test_a_row_without_ban_street_or_numbers_stays_the_guides():
    row = ["Camille Pissaro rue", PARIS_17, "", [], "75G20-21", "75I09", 257]
    assert map_row(row, None, POLYS) == ([row], {})
    v = Voie(id="x", insee="75117", name="Rue X", points=[(1, 0.5, 1.5)])
    unparsed = ["X rue", PARIS_17, "TOUS SAUF LE 4", None, "S", "75I09", 9]
    assert map_row(unparsed, v, POLYS) == ([unparsed], {})
    # No BAN number in the row's ranges: not the street's other sector.
    start = ["X rue", PARIS_17, "3-11", [[1, 3, 11]], "S", "75I09", 9]
    assert map_row(start, v, POLYS) == ([start], {})


def test_rue_legendre_without_ban_number_keeps_the_guides_sector(data: dict):
    # BAN has no 1-11 nor 2-16 rue Legendre; its 13 and 18 are in 75G20-21.
    r = [s for s in rows_17(data, "Legendre rue") if s[2] == "1-11, 2-16"]
    assert r == [["Legendre rue", PARIS_17, "1-11, 2-16", [[1, 1, 11], [0, 2, 16]], "75G19", "75I09", 284]]


def test_the_polygons_are_the_pinned_ones():
    assert hashlib.sha256(GHU_FILE.read_bytes()).hexdigest() == GHU_SHA256
    assert {insee: sorted(p) for insee, p in read_polygons(GHU_FILE).items()} == {"75117": ["75G19", "75G20-21"]}


def rows_17(data: dict, label: str) -> list[list]:
    return [s for s in data["streets"] if s[1] == PARIS_17 and s[0] == label]


def test_boulevard_berthier_follows_the_map(data: dict):
    # The 2021 guide gave 75G20-21; the map puts it in 75G19.
    r = [s for s in rows_17(data, "Berthier bd") if in_ranges(s[3], 1)]
    assert [(s[2], s[4], s[5], s[7]) for s in r] == [("1-13", "75G19", "75I09", {"g": MAP_KEY, "n": "Le guide Psycom 2021 donnait 75G20-21."})]


def test_rue_brochant_stays_in_75g20_21_without_note(data: dict):
    r = [s for s in rows_17(data, "Brochant rue") if in_ranges(s[3], 10)]
    assert [(s[4], s[7]) for s in r] == [("75G20-21", {"g": MAP_KEY})]


def test_rue_cardinet_is_split_where_the_map_cuts_it(data: dict):
    # Guide row "61-147ter, 62-168" (75G20-21): its 61-73, 62-74 are in 75G19.
    r = [(s[2], s[4], s[7].get("n")) for s in rows_17(data, "Cardinet rue") if s[7].get("q") == "61-147ter, 62-168"]
    assert r == [
        ("61-73, 62-74", "75G19", "Le guide Psycom 2021 donnait 75G20-21 pour les n° 61-147ter, 62-168."),
        ("75-147, 76-168", "75G20-21", None),
    ]


def test_every_guide_row_of_the_17e_still_resolves(data: dict):
    rows = [s for s in data["streets"] if s[1] == PARIS_17]
    # 413 index rows on 389 streets, 12 of them split in two.
    assert len({s[0] for s in rows}) == 389
    assert len({(s[0], s[7]["q"]) if len(s) > 7 and "q" in s[7] else id(s) for s in rows}) == 413
    assert {s[5] for s in rows} == {"75I09"}
    # The pieces of a split row cover each number of the guide row exactly once.
    pieces: dict[tuple, list] = {}
    for s in rows:
        if len(s) > 7 and "q" in s[7]:
            pieces.setdefault((s[0], s[7]["q"]), []).append(s[3])
    assert len(pieces) == 12
    for (label, q), parts in pieces.items():
        for n in range(1, 400):
            assert sum(in_ranges(p, n) for p in parts) == in_ranges(parse_qualifier(q), n), (label, q, n)
