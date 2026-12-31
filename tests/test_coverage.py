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
    "92": {"title": "Hauts-de-Seine", "edition": "2014", "url": "u"},
    "fiche-92": {"name": "fiche Santé.fr", "edition": "décembre 2026", "url": "u"},
    "75": {"title": "Paris", "edition": "2021", "url": "u"},
    "anap": {"name": "carte ANAP", "url": "u"},
    "f2rsm-cmp": {"name": "annuaire F2RSM", "edition": "février 2025", "url": "u"},
    "finess": {"name": "répertoire FINESS", "edition": "2026-05-04", "url": "u"},
}
NAMES = {"75": "Paris", "92": "Hauts-de-Seine", "59": "Nord", "33": "Gironde", "01": "Ain", "02": "Aisne"}


def entry(insee: str, g: str | None = None, covered: bool = True, streets: bool = False) -> dict:
    """A commune entry: when covered, one part with the sectors "<d>G01"
    and "<d>I01" of its department, or none and a street index."""
    d = insee[:2]
    parts = [{"a": f"{d}G01", "c": f"{d}I01"}] if covered and not streets else []
    e = {"insee": insee, "name": f"C{insee}", "d": d, "parts": parts, "streets": streets}
    return e | ({"g": g} if g else {})


def coverage(
    today: dt.date = dt.date(2026, 12, 14), mismatched: frozenset[str] = frozenset(), fiches: tuple[str, ...] = ()
) -> dict[str, dict]:
    """dept_coverage on one department of each case."""
    entries = [
        entry("75101", streets=True),
        entry("92002"),
        entry("59001", g="anap"),
        entry("33001", g="anap"),
        entry("01001", g="anap"),
        entry("01002", g="anap", covered=False),
    ]
    sectors = {
        "75G01": {"d": "75", "st": [{"n": "CMP"}]},
        "75I01": {"d": "75", "st": [{"n": "CMP"}]},
        "92G01": {"d": "92", "st": [{"n": "CMP"}]},
        "92I01": {"d": "92", "st": [{"n": "CMP"}]},
        "59G01": {"d": "59", "g": "f2rsm-cmp", "st": [{"n": "CMP"}]},
        "59I01": {"d": "59", "g": "anap", "st": []},
        "59G17": {"d": "59", "g": "anap", "st": []},
        "33G01": {"d": "33", "g": "finess", "st": [{"n": "CMP"}]},
        "33I01": {"d": "33", "g": "finess", "st": [{"n": "CMP"}]},
        "01G01": {"d": "01", "g": "anap", "st": []},
    }
    # A recent source in front of the old guide's CMPs (`fiches`).
    for code in fiches:
        sectors[code]["st"].insert(0, {"n": "CMP", "g": "fiche-92"})
    # Paris (rank 0) has its sectors on its street rows only.
    streets = [["A rue", 0, "", [], "75G01", "75I01", 3]]
    return dept_coverage(entries=entries, streets=streets, sectors=sectors, guides=GUIDES, names=NAMES, today=today, mismatched=set(mismatched))


def test_tier_rules() -> None:
    """Paris 2021 ok, Hauts-de-Seine 2014 fragile (too old), Nord fragile
    (ANAP map plus CMP annuaire), Gironde probable (ANAP map plus CMPs
    deduced from FINESS), Ain unchecked (ANAP alone), Aisne absent (no
    commune at all)."""
    cov = coverage()
    assert {d: c["tier"] for d, c in cov.items()} == {
        "75": "ok",
        "92": "fragile",
        "59": "fragile",
        "33": "probable",
        "01": "unchecked",
        "02": "absent",
    }
    # Same order as the names, every tier is a known one.
    assert list(cov) == list(NAMES)
    assert {c["tier"] for c in cov.values()} <= set(TIERS)
    assert "Hauts-de-Seine 2014" in cov["92"]["why"]
    # No ANAP mismatch in the 92: its communes are confirmed, not its CMPs.
    assert "confirmé par la carte ANAP" in cov["92"]["why"]
    assert "a pu changer" in coverage(mismatched=frozenset({"92"}))["92"]["why"]
    assert "pas été revérifiés" in cov["92"]["why"]
    # Its CMPs reverified by newer sources: sector by sector, then all of them.
    part = coverage(fiches=("92G01",))["92"]
    assert part["tier"] == "fragile" and "revérifiés dans 1 secteurs sur 2 (reste : 92I01)" in part["why"]
    assert coverage(fiches=("92G01", "92I01"))["92"]["tier"] == "ok"
    assert coverage(fiches=("92G01", "92I01"), mismatched=frozenset({"92"}))["92"]["tier"] == "fragile"
    assert "CMP de 1 secteurs sur 3" in cov["59"]["why"]
    assert cov["59"]["src"] == ["anap", "f2rsm-cmp"]
    assert (cov["59"]["sectors"], cov["59"]["cmp"]) == (3, 1)


def test_checked_communes() -> None:
    """ANAP communes confirmed by a document (commune_checks.py "chk"):
    counted in the text, and the department is "ok" once every commune is
    confirmed for both kinds by a recent document and every sector has a
    CMP; an old document or one unconfirmed kind keeps it fragile."""
    guides = GUIDES | {"hdf-arrete": {"name": "arrêté ARS", "edition": "2023", "url": "u"}}

    def nord(chk: list[list], edition: str = "2023") -> dict:
        sectors = {c: {"d": "59", "g": "f2rsm-cmp", "st": [{"n": "CMP"}]} for c in ("59G01", "59I01")}
        entries = [entry("59001", g="anap") | {"chk": chk}, entry("59002", g="anap") | {"chk": [["a", "hdf-arrete", 3], ["c", "hdf-arrete", 9]]}]
        g = guides | {"hdf-arrete": guides["hdf-arrete"] | {"edition": edition}}
        return dept_coverage(entries=entries, streets=[], sectors=sectors, guides=g, names={"59": "Nord"}, today=dt.date(2026, 12, 14), mismatched=set())["59"]

    both = [["a", "hdf-arrete", 3], ["c", "hdf-arrete", 9]]
    assert nord(both)["tier"] == "ok"
    assert nord(both)["src"] == ["anap", "f2rsm-cmp", "hdf-arrete"]
    half = nord(both[:1])
    assert half["tier"] == "fragile" and "recoupés pour 1 communes sur 2 (adulte et enfant) avec : arrêté ARS" in half["why"]
    assert nord(both, edition="2014")["tier"] == "fragile"
    # A hospital-level check (commune_documents.HOSPITAL_SEP) confirms no sector.
    hospital = nord([both[0], ["c", "hdf-arrete", 9, "h"]])
    assert hospital["tier"] == "fragile" and "recoupés pour 1 communes sur 2" in hospital["why"]
    assert "établissement confirmé (sans le secteur) pour 1 communes avec : arrêté ARS" in hospital["why"]



def test_street_table_confirms() -> None:
    """A commune split by a recent street table (Lille, Dijon...) counts as
    confirmed once every street has both sectors: the table is the document
    giving them. A street without its child sector, or an old table, keeps
    the department fragile."""
    guides = GUIDES | {
        "hdf-arrete": {"name": "arrêté ARS", "edition": "2023", "url": "u"},
        "lille-rues": {"name": "outil des rues", "edition": "2025", "url": "u"},
    }

    def nord(child: str = "59I01", edition: str = "2025") -> dict:
        sectors = {c: {"d": "59", "g": "f2rsm-cmp", "st": [{"n": "CMP"}]} for c in ("59G01", "59I01")}
        entries = [
            entry("59001", g="anap") | {"chk": [["a", "hdf-arrete", 3], ["c", "hdf-arrete", 9]]},
            entry("59350", g="lille-rues", streets=True),
        ]
        streets = [["A rue", 1, "", [], "59G01", "59I01", 1], ["B rue", 1, "", [], "59G01", child, 2]]
        g = guides | {"lille-rues": guides["lille-rues"] | {"edition": edition}}
        return dept_coverage(entries=entries, streets=streets, sectors=sectors, guides=g, names={"59": "Nord"}, today=dt.date(2026, 12, 14), mismatched=set())["59"]

    assert nord()["tier"] == "ok" and nord()["src"] == ["anap", "f2rsm-cmp", "hdf-arrete", "lille-rues"]
    assert nord(child="")["tier"] == "fragile" and "recoupés pour 1 communes sur 2" in nord(child="")["why"]
    assert nord(edition="2014")["tier"] == "fragile"


def test_complete_communes() -> None:
    """A commune is complete when its adult and child sectors (from its
    parts, or its street rows for Paris) all have a CMP: Paris and the
    Hauts-de-Seine are, the Nord commune is not (its ANAP child sector has
    no CMP), nor the Gironde (CMPs only deduced from FINESS), the Ain (ANAP
    alone) or an absent department."""
    assert {d: c["complete"] for d, c in coverage().items()} == {"75": 1, "92": 1, "59": 0, "33": 0, "01": 0, "02": 0}


def test_missing_communes() -> None:
    """A commune with neither parts nor streets is counted and listed as
    missing."""
    ain = coverage()["01"]
    assert ain["communes"] == 2
    assert ain["missing"] == [["01002", "C01002"]]


def test_editions_age() -> None:
    """The age rule follows the build date: Paris 2021 stays ok in 2031
    and turns fragile in 2032 (OLD_YEARS)."""
    assert coverage(today=dt.date(2031, 12, 31))["75"]["tier"] == "ok"
    assert coverage(today=dt.date(2032, 1, 1))["75"]["tier"] == "fragile"


def test_coverage_round_trip(tmp_path: Path) -> None:
    """coverage, tiers, kinds, stkinds and acronyms survive write_data/read_data, and
    merge_data joins the coverage of both files."""
    empty = {"sectors": {}, "communes": [], "streets": [], "units": [], "issues": [], "guides": {}, "cpoa": {}}
    base = empty | {"generated": "2026-12-14", "coverage": {"75": {"tier": "ok"}}, "tiers": TIERS, "kinds": {"k": "K"}, "stkinds": {"cmp": "CMP"}, "acronyms": {"CMP": "centre médico-psychologique"}}
    write_data(base, tmp_path / "a.jsonl")
    back = read_data(tmp_path / "a.jsonl")
    assert (back["coverage"], back["tiers"], back["kinds"], back["stkinds"], back["acronyms"]) == (base["coverage"], TIERS, {"k": "K"}, {"cmp": "CMP"}, base["acronyms"])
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
    # 2018 guides, younger than OLD_YEARS (their CMPs were also found again
    # in newer sources, which keeps them ok once the guides are too old)
    assert tiers["92"] == tiers["94"] == "ok"
    assert tiers["59"] == tiers["35"] == "fragile"  # ANAP map plus a CMP document
    assert tiers["2B"] == "fragile"  # ANAP map plus the UNAFAM Corse list
    # The Orne was the last department whose CMPs came from FINESS alone,
    # until the Santé.fr fiches of 4 of its 6 sectors.
    assert tiers["61"] == "fragile" and "probable" not in tiers.values()
    assert "unchecked" not in tiers.values()  # every department has a CMP source (90 the last)
    assert "absent" not in tiers.values()
    # Every Paris arrondissement has its sectors and CMPs; the ANAP map
    # alone has none. In the 31, the communes of the child sector 31I03
    # (ARSEAA page) are complete, the rest (31I01, 31I02 from FINESS) not.
    assert cov["75"]["complete"] == cov["75"]["communes"] == 20
    assert 0 < cov["31"]["complete"] < cov["31"]["communes"]
    assert set(data["coverage"]) == {"75", "77", "78", "91", "92", "93", "94", "95", "60", "02"}
