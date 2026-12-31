"""
Tests of parser/identity.py: which copies of a structure share a group "k".

The cases are real entries of the guides (names, addresses and phones as
printed), shortened to what the rules look at.
"""

import doctest

import identity
from identity import assign_identities

CPOA_PHONES = ["01 45 65 81 09", "01 45 65 81 10"]


def entry(name: str, address: str, phones: list[str]) -> dict:
    """A data file structure entry (see build_data.py)."""
    return {"n": name, "a": address, "p": phones}


def groups(*entries: dict) -> list[int | None]:
    """The "k" given to `entries` (None when they get none), all as units."""
    assign_identities(sectors={}, units=[{"st": [e]} for e in entries])
    return [e.get("k") for e in entries]


def test_doctests() -> None:
    assert doctest.testmod(identity).failed == 0


def test_cpoa_copies_are_one_group() -> None:
    # The site is in the address (75 p30), in the name (75 p157), or absent
    # (77, 78, 91, 95), with "(CPOA)" or "CPOA".
    copies = [
        entry("Centre psychiatrique d’orientation et d’accueil (CPOA)", "Hôpital Sainte-Anne : 1, rue Cabanis - 75014 Paris", CPOA_PHONES),
        entry("Centre psychiatrique d’orientation et d’accueil (CPOA) Hôpital Sainte-Anne", "1, rue Cabanis, 75014 Paris", CPOA_PHONES[::-1]),
        entry("Centre psychiatrique d’orientation et d’accueil (CPOA)", "1, rue Cabanis - 75014 Paris", CPOA_PHONES),
        entry("Centre psychiatrique d’orientation et d’accueil CPOA", "Hôpital Sainte-Anne, 1, rue Cabanis - 75014 Paris", CPOA_PHONES),
    ]
    # Its family consultation has more phones: another structure.
    family = entry(
        "Consultations famille sans patient Centre psychiatrique d’orientation et d’accueil (CPOA) Hôpital Sainte-Anne",
        "1, rue Cabanis, 75014 Paris",
        [*CPOA_PHONES, "01 45 65 81 08"],
    )
    assert groups(*copies, family) == [0, 0, 0, 0, None]


def test_service_in_the_address_keeps_services_apart() -> None:
    # Same hospital name and switchboard, the service is in the address.
    phones = ["01 64 65 39 98"]
    assert groups(
        entry("Grand Hôpital de l’Est Francilien", "Site de Coulommiers, Urgences pédiatriques, 4, rue Gabriel Péri - 77120 Coulommiers", phones),
        entry("Grand Hôpital de l’Est Francilien", "Site de Coulommiers, Urgences psychiatriques, 4, rue Gabriel Péri - 77120 Coulommiers", phones),
    ) == [None, None]


def test_age_words_keep_services_apart() -> None:
    phones = ["01 34 83 78 78"]
    assert groups(
        entry("Centre hospitalier de Rambouillet", "Urgences pédiatriques, 5-7, rue Pierre et Marie Curie - 78120 Rambouillet", phones),
        entry("Centre hospitalier de Rambouillet", "Urgences, 5-7, rue Pierre et Marie Curie - 78120 Rambouillet", phones),
    ) == [None, None]
    # Other extra words do not.
    phones = ["01 42 78 19 87"]
    assert groups(
        entry("Centre de prévention du suicide (CPS)", "3, rue Jean-Baptiste Dumay, 75020 Paris", phones),
        entry("Centre de prévention du suicide (CPS) Pôle de psychogérontologie", "3, rue Jean-Baptiste Dumay, 75020 Paris", phones),
    ) == [0, 0]


def test_bare_hospital_name_does_not_chain_two_services() -> None:
    # The hospital name is in both service names (same switchboard).
    phones = ["01 64 60 41 60"]
    address = "Chemin des Grattons, 77160 Provins"
    assert groups(
        entry("CENTRE HOSPITALIER LÉON BINET", address, phones),
        entry("HOSPITALISATION COMPLÈTE - CENTRE HOSPITALIER LÉON BINET", address, phones),
        entry("UNITÉ D'HOSPITALISATION PSYCHIATRIQUE - CENTRE HOSPITALIER LÉON BINET", address, phones),
    ) == [None, None, None]


def test_site_in_the_address_is_not_the_site_itself() -> None:
    # The family therapy unit is hosted by the CMP and uses its phone.
    phones = ["01 43 55 39 07"]
    assert groups(
        entry("CMP République", "39, avenue de la République, 75011 Paris", phones),
        entry("Unité intersectorielle 11e et 12e arrondissements de thérapie familiale", "CMP République, 39, avenue de la République, 75011 Paris", phones),
    ) == [None, None]


def test_another_place_or_no_phone_is_no_group() -> None:
    phones = ["01 47 81 81 72"]
    assert groups(
        entry("CMP", "95 rue Youri Gagarine, 92700 COLOMBES", phones),
        entry("CMP", "95 rue Augustine, 92700 COLOMBES", phones),
        # Without a phone the app compares the exact strings instead.
        entry("CMP", "95 rue Youri Gagarine, 92700 COLOMBES", []),
    ) == [None, None, None]


def test_built_cpoa_units_share_one_group(data: dict) -> None:
    ks = {u["st"][0].get("k") for u in data["units"] if u["st"][0]["n"].startswith("CPOA (centre psychiatrique d'orientation et d'accueil)")}
    assert len(ks) == 1 and None not in ks
