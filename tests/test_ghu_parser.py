"""
Tests of parser/ghu_parser.py, the GHU Paris guide read for search aliases.

Unit tests use lines copied from the real PDF. The tests on the real PDF and
on web/data.jsonl are skipped when either is absent (neither is committed).
"""

import pytest

pytest.importorskip("fitz")

from ghu_parser import (  # noqa: E402
    GHU_GUIDE,
    GhuEntry,
    _clean_address,
    _title_continues,
    ghu_guide_path,
    make_alias,
    match_aliases,
    parse_ghu_guide,
    same_place,
    street_key,
)

AMSTERDAM = GhuEntry(
    name="Centre Médico-Psychologique (CMP) Amsterdam",
    address="7, rue de Bucarest, 75008 Paris",
    phones=["01 48 78 05 21"],
    page=23,
)


def sectors_with(*structures: dict, code: str = "75G05") -> dict:
    """A data["sectors"] dict with one sector holding the given structures."""
    return {code: {"st": list(structures)}}


def test_guide_constants() -> None:
    assert GHU_GUIDE["url"].startswith("https://www.ghu-paris.fr/")
    assert len(GHU_GUIDE["sha256"]) == 64
    assert GHU_GUIDE["edition"] == "janvier 2024"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Secteur 75G22 : 8, rue Jean Dollfus - 75018 Paris ", "8, rue Jean Dollfus, 75018 Paris"),
        ("7, rue de Bucarest - 75008 Paris", "7, rue de Bucarest, 75008 Paris"),
        ("18 rue Rémy de Gourmont 75019 Paris", "18 rue Rémy de Gourmont, 75019 Paris"),
        ("4 avenue de la Porte de Saint-Ouen - 75018 Paris (enceinte l'hôpital)", "4 avenue de la Porte de Saint-Ouen, 75018 Paris"),
    ],
)
def test_clean_address(raw: str, expected: str) -> None:
    assert _clean_address(raw) == expected


def test_title_continuation() -> None:
    assert _title_continues("Hospi-", "talisation")
    assert _title_continues("Centre d'Accueil Thérapeutique à Temps Partiel", "(CATTP)")
    assert _title_continues("Centre d'Accueil Thérapeutique à Temps Partiel personnes âgées Denise", "Grey (CATTP)")
    # Two separate titles: a closed title followed by a new one.
    assert not _title_continues("Centre d'Accueil Permanent (CAP)", "Centre Médico-Psychologique (CMP) Amsterdam")


def test_street_key() -> None:
    assert street_key("7, rue de Bucarest, 75008 Paris") == ({7}, {"bucarest"})
    assert street_key("24-26, rue d'Hauteville - 75010 Paris") == ({24, 26}, {"hauteville"})
    assert street_key("Site Sainte-Anne, 1, rue Cabanis, 75014 Paris, Hospitalisations") == ({1}, {"cabanis"})
    assert street_key("75018 Paris") is None


def test_same_place() -> None:
    assert same_place("7, rue de Bucarest, 75008 Paris", "7 rue de Bucarest - 75008 Paris")
    assert same_place("24-26, rue d'Hauteville, 75010 Paris", "26 rue d'Hauteville, 75010 Paris")
    assert not same_place("7, rue de Bucarest, 75008 Paris", "18/20, rue de la Tour d'Auvergne, 75009 Paris")
    assert not same_place("7, rue de Bucarest, 75008 Paris", "9, rue de Bucarest, 75008 Paris")
    assert not same_place("7, rue de Bucarest, 75008 Paris", "7, rue de Rome, 75008 Paris")
    # Nothing readable to contradict the phone: accepted.
    assert same_place("", "7, rue de Bucarest, 75008 Paris")


def test_make_alias() -> None:
    assert make_alias("Centre Médico-Psychologique (CMP) Amsterdam", "CMP") == "CMP Amsterdam"
    # Nothing new: generic words only, or words already in the name.
    assert make_alias("Centre Médico-Psychologique (CMP)", "CMP") is None
    assert make_alias("Hospitalisation", "Unité d’hospitalisation") is None
    assert make_alias("Centre d'Accueil Thérapeutique à Temps Partiel (CATTP) - Les Cariatides d'Abbeville", "CATTP Les Cariatides d’Abbeville") is None
    # Quotes are removed, an ordinal alone is not a new word.
    assert make_alias('Hôpital de jour " La Pomme" (HDJ) - Centre de pédopsychiatrie de 4 à 12 ans', "HJ La Pomme") is None
    assert make_alias("Équipe mobile du 19ème arr.", "Équipe mobile du 19e arrondissement") is None


def test_match_amsterdam() -> None:
    sectors = sectors_with({"n": "CMP", "a": "7, rue de Bucarest, 75008 Paris", "p": ["01 48 78 05 21"]})
    assert match_aliases([AMSTERDAM], sectors) == {("75G05", 0): ["CMP Amsterdam"]}


def test_no_alias_when_address_disagrees() -> None:
    sectors = sectors_with({"n": "CMP", "a": "18, rue de la Tour d'Auvergne, 75009 Paris", "p": ["01 48 78 05 21"]})
    assert match_aliases([AMSTERDAM], sectors) == {}


def test_only_paris_sectors() -> None:
    sectors = sectors_with({"n": "CMP", "a": "7, rue de Bucarest, 75008 Paris", "p": ["01 48 78 05 21"]}, code="92G01")
    assert match_aliases([AMSTERDAM], sectors) == {}


def test_no_alias_across_structure_types() -> None:
    # A CATTP sharing the phone of a CMP must not rename the CMP.
    cattp = GhuEntry("Centre d'Accueil Thérapeutique à Temps Partiel (CATTP) Les Lilas", "7, rue de Bucarest, 75008 Paris", ["01 48 78 05 21"], 1)
    sectors = sectors_with({"n": "CMP", "a": "7, rue de Bucarest, 75008 Paris", "p": ["01 48 78 05 21"]})
    assert match_aliases([cattp], sectors) == {}


def test_no_alias_from_untyped_title() -> None:
    nineteen = GhuEntry("NineTeen", "14 rue de Thionville, 75019 Paris", ["01 87 89 45 80"], 1)
    sectors = sectors_with({"n": "CATTP", "a": "14, rue de Thionville, 75019 Paris", "p": ["01 87 89 45 80"]})
    assert match_aliases([nineteen], sectors) == {}


def test_switchboard_phone_ignored() -> None:
    # The same phone on three different streets of the Psycom data.
    phone = ["01 40 22 12 69"]
    sectors = sectors_with(
        {"n": "CMP", "a": "1, rue Alpha, 75001 Paris", "p": phone},
        {"n": "CMP", "a": "2, rue Beta, 75002 Paris", "p": phone},
        {"n": "CMP", "a": "3, rue Gamma, 75003 Paris", "p": phone},
    )
    ghu = GhuEntry("Centre Médico-Psychologique (CMP) Alpha", "1, rue Alpha, 75001 Paris", phone, 1)
    assert match_aliases([ghu], sectors) == {}


def test_ambiguous_names_skipped() -> None:
    phone = ["01 48 78 05 21"]
    other = GhuEntry("Centre Médico-Psychologique (CMP) Sofia", "7, rue de Bucarest, 75008 Paris", phone, 1)
    sectors = sectors_with({"n": "CMP", "a": "7, rue de Bucarest, 75008 Paris", "p": phone})
    assert match_aliases([AMSTERDAM, other], sectors) == {}


def test_same_alias_deduplicated() -> None:
    # The CMP Amsterdam is printed on two pages (75G05 and 75G06).
    twice = [AMSTERDAM, GhuEntry(AMSTERDAM.name, AMSTERDAM.address, AMSTERDAM.phones, 24)]
    sectors = sectors_with({"n": "CMP", "a": "7, rue de Bucarest, 75008 Paris", "p": ["01 48 78 05 21"]})
    assert match_aliases(twice, sectors) == {("75G05", 0): ["CMP Amsterdam"]}


# ---------------------------------------------------------------------------
# Real PDF and data
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def ghu_entries() -> list[GhuEntry]:
    if not ghu_guide_path().exists():
        pytest.skip(f"GHU guide not downloaded: {ghu_guide_path()}")
    return parse_ghu_guide(ghu_guide_path())


def test_pdf_amsterdam_entry(ghu_entries: list[GhuEntry]) -> None:
    found = [e for e in ghu_entries if e.name == "Centre Médico-Psychologique (CMP) Amsterdam"]
    assert found
    assert found[0].address == "7, rue de Bucarest, 75008 Paris"
    assert found[0].phones == ["01 48 78 05 21"]
    assert found[0].page == 23


def test_pdf_entries_are_clean(ghu_entries: list[GhuEntry]) -> None:
    assert len(ghu_entries) > 60
    for e in ghu_entries:
        assert e.phones and all(len(p) == 14 for p in e.phones), e
        first = e.name.split()[0].lower()
        # No category heading and no body line taken for a title.
        assert first not in {"horaires", "médecin", "chef", "cadre", "centres", "hôpitaux"}, e
        assert "Tél" not in e.name and "étage" not in e.name, e
        assert chr(0x2014) not in e.name


def test_real_aliases(ghu_entries: list[GhuEntry], data: dict) -> None:
    aliases = match_aliases(ghu_entries, data["sectors"])
    assert aliases
    uhpb = [
        names
        for (code, i), names in aliases.items()
        if code == "75I03" and data["sectors"][code]["st"][i]["a"].startswith("4, avenue de la Porte de Saint-Ouen")
    ]
    assert uhpb and any("Mère-Bébé" in n for n in uhpb[0])

    for (code, i), names in aliases.items():
        structure = data["sectors"][code]["st"][i]
        assert code.startswith("75")
        # Every alias comes from a GHU entry of the same phone and place.
        sources = [
            e
            for e in ghu_entries
            if set(e.phones) & set(structure["p"]) and (not structure["a"] or same_place(structure["a"], e.address))
        ]
        assert sources, (code, structure["n"], names)
        for alias in names:
            assert alias.strip() and alias.lower() != structure["n"].lower()
