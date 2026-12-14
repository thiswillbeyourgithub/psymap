"""
Tests of the reliability tiers (parser/coverage.py): the rules on small
hand-made inputs, then the tiers of the built files, and their round trip
through the "meta" record (parser/datafile.py).

Written with Claude Code.
"""

import datetime as dt
from pathlib import Path

from coverage import TIERS, dept_coverage
from datafile import merge_data, read_data, write_data
from departments import DEPT_NAMES

GUIDES = {
    "92": {"title": "Hauts-de-Seine", "edition": "2018", "url": "u"},
    "75": {"title": "Paris", "edition": "2021", "url": "u"},
    "anap": {"name": "carte ANAP", "url": "u"},
    "f2rsm-cmp": {"name": "annuaire F2RSM", "edition": "février 2025", "url": "u"},
}
NAMES = {"75": "Paris", "92": "Hauts-de-Seine", "59": "Nord", "01": "Ain", "02": "Aisne"}


def entry(insee: str, g: str | None = None, covered: bool = True) -> dict:
    """A commune entry: one part when covered, none otherwise."""
    e = {"insee": insee, "name": f"C{insee}", "d": insee[:2], "parts": [{"a": "x"}] if covered else [], "streets": False}
    return e | ({"g": g} if g else {})


def coverage(today: dt.date = dt.date(2026, 12, 14)) -> dict[str, dict]:
    """dept_coverage on one department of each case."""
    entries = [
        entry("75101"),
        entry("92002"),
        entry("59001", g="anap"),
        entry("01001", g="anap"),
        entry("01002", g="anap", covered=False),
    ]
    sectors = {
        "75G01": {"d": "75", "st": [{"n": "CMP"}]},
        "92G01": {"d": "92", "st": [{"n": "CMP"}]},
        "59G01": {"d": "59", "g": "f2rsm-cmp", "st": [{"n": "CMP"}]},
        "59G17": {"d": "59", "g": "anap", "st": []},
        "01G01": {"d": "01", "g": "anap", "st": []},
    }
    return dept_coverage(entries=entries, sectors=sectors, guides=GUIDES, names=NAMES, today=today)


def test_tier_rules() -> None:
    """Paris 2021 ok, Hauts-de-Seine 2018 fragile (too old), Nord fragile
    (ANAP map plus CMP annuaire), Ain unchecked (ANAP alone), Aisne absent
    (no commune at all)."""
    cov = coverage()
    assert {d: c["tier"] for d, c in cov.items()} == {
        "75": "ok",
        "92": "fragile",
        "59": "fragile",
        "01": "unchecked",
        "02": "absent",
    }
    # Same order as the names, every tier is a known one.
    assert list(cov) == list(NAMES)
    assert {c["tier"] for c in cov.values()} <= set(TIERS)
    assert "Hauts-de-Seine 2018" in cov["92"]["why"]
    assert "CMP de 1 secteurs sur 2" in cov["59"]["why"]
    assert cov["59"]["src"] == ["anap", "f2rsm-cmp"]
    assert (cov["59"]["sectors"], cov["59"]["cmp"]) == (2, 1)


def test_missing_communes() -> None:
    """A commune with neither parts nor streets is counted and listed as
    missing."""
    ain = coverage()["01"]
    assert ain["communes"] == 2
    assert ain["missing"] == [["01002", "C01002"]]


def test_editions_age() -> None:
    """The age rule follows the build date: Paris 2021 turns fragile in
    2027."""
    assert coverage(today=dt.date(2027, 1, 1))["75"]["tier"] == "fragile"


def test_coverage_round_trip(tmp_path: Path) -> None:
    """coverage, tiers and kinds survive write_data/read_data, and
    merge_data joins the coverage of both files."""
    empty = {"sectors": {}, "communes": [], "streets": [], "units": [], "issues": [], "guides": {}, "cpoa": {}}
    base = empty | {"generated": "2026-12-14", "coverage": {"75": {"tier": "ok"}}, "tiers": TIERS, "kinds": {"k": "K"}}
    write_data(base, tmp_path / "a.jsonl")
    back = read_data(tmp_path / "a.jsonl")
    assert (back["coverage"], back["tiers"], back["kinds"]) == (base["coverage"], TIERS, {"k": "K"})
    merged = merge_data(back, empty | {"generated": "2026-12-14", "coverage": {"01": {"tier": "unchecked"}}})
    assert set(merged["coverage"]) == {"75", "01"}


def test_built_tiers(data: dict, france: dict) -> None:
    """Every metropolitan department has a tier, split between the files
    like the records: the Psycom and Hauts-de-France arrêté departments are
    in data.jsonl, the ANAP ones in france.jsonl."""
    cov = merge_data(data, france)["coverage"]
    assert set(cov) == set(DEPT_NAMES)
    tiers = {d: c["tier"] for d, c in cov.items()}
    assert tiers["75"] == tiers["60"] == "ok"
    assert tiers["92"] == tiers["94"] == "fragile"  # 2018 guides
    assert tiers["59"] == tiers["35"] == "fragile"  # ANAP map plus a CMP document
    assert tiers["01"] == "unchecked"
    assert "absent" not in tiers.values()
    assert set(data["coverage"]) == {"75", "77", "78", "91", "92", "93", "94", "95", "60", "02"}
