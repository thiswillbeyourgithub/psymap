"""
Invariants of the built web/france.jsonl (the departments covered by the
ANAP map, see parser/anap_parser.py), skipped until it is built.

The point of these checks is that every record stays verifiable online like
the Psycom ones: a commune part or a sector of the ANAP source carries an
INSEE code as "page", which the "link" template of data["guides"]["anap"]
turns into a filtered view of the ANAP map.

Written with Claude Code.
"""

import re

from datafile import merge_data
from departments import DEPT_NAMES

PSYCOM_DEPTS = {"75", "77", "78", "91", "92", "93", "94", "95"}
HDF_DEPTS = {"60", "02"}
INSEE_RE = re.compile(r"\d[\dAB]\d{3}")
SECTOR_RE = re.compile(r"\d[\dAB][GI]\d\d")
# Official communes with no ANAP row, neither under their code nor under a
# former one: 37 in the 2026-12 build, scattered over 22 departments, some
# of them towns (Vitry-le-François 51649 and Bar-sur-Seine 10034 are simply
# absent from data/anap-zones.csv). The app says the commune is missing from
# the source. Far more would mean a broken merge between ANAP and
# geo.api.gouv.fr.
MAX_WITHOUT_SECTOR = 60


def test_departments(france: dict) -> None:
    assert {c["d"] for c in france["communes"]} == set(DEPT_NAMES) - PSYCOM_DEPTS - HDF_DEPTS
    assert set(france["guides"]) == {"anap"}
    assert france["units"] == [] and france["streets"] == []


def test_every_record_has_an_online_link(france: dict) -> None:
    """Each part and sector names an INSEE code the link template accepts."""
    g = france["guides"]["anap"]
    assert g["link"].startswith("https://") and "{}" in g["link"]
    for c in france["communes"]:
        for p in c["parts"]:
            assert INSEE_RE.fullmatch(p["page"]), (c["insee"], p)
    for code, s in france["sectors"].items():
        assert s["g"] == "anap" and INSEE_RE.fullmatch(s["page"]), code
        assert SECTOR_RE.fullmatch(code) and code.startswith(s["d"]), code
        assert s["att"].startswith("Établissement"), code


def test_parts_point_to_known_sectors(data: dict, france: dict) -> None:
    """A part may name a sector of data.jsonl (a Somme commune with an Oise
    sector), so the check runs on both files merged, as the app does."""
    merged = merge_data(data, france)
    for c in france["communes"]:
        for p in c["parts"]:
            assert p["a"][2] == "G" and p["c"][2] == "I", (c["insee"], p)
            assert p["a"] in merged["sectors"] and p["c"] in merged["sectors"], (c["insee"], p)


def test_few_communes_without_sector(france: dict) -> None:
    missing = [c["insee"] for c in france["communes"] if not c["parts"]]
    assert len(missing) <= MAX_WITHOUT_SECTOR, missing
    assert all("g" not in c for c in france["communes"] if not c["parts"])


def test_every_sector_is_used(france: dict) -> None:
    used = {x for c in france["communes"] for p in c["parts"] for x in (p["a"], p["c"])}
    assert set(france["sectors"]) - used == set()


def test_known_communes(france: dict) -> None:
    """Checked on the ANAP map: Nice is split between 6 adult sectors with
    no quartier given, Afa (Corse-du-Sud) is in 2AG01 / 2AI01, and Marseille
    1er (an arrondissement, like Paris ones) in 13G11 / 13I06."""
    by_insee = {c["insee"]: c for c in france["communes"]}
    nice = by_insee["06088"]["parts"]
    assert len(nice) == 6 and {p["label"] for p in nice} == {"Nice"}
    assert {(p["a"], p["c"]) for p in by_insee["2A001"]["parts"]} == {("2AG01", "2AI01")}
    assert {(p["a"], p["c"]) for p in by_insee["13201"]["parts"]} == {("13G11", "13I06")}


def test_multi_etablissement_sector(france: dict) -> None:
    assert france["sectors"]["63I01"]["att"].startswith("Établissements désignés (selon la commune) : ")
