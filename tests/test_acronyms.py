"""
Tests of parser/acronyms.py, the uniform acronyms of the structure names
(« CMP (centre médico-psychologique) Javel »), and of the kinds read from
these names (structure_names.kind_of).

Written with Claude Code.
"""

import doctest
from pathlib import Path

import pytest

import acronyms
from acronyms import GLOSSARY, expand_acronyms, read_acronyms
from structure_names import kind_of

HEADER = "acronym,expansion,variants,alone,source\n"


def test_doctests() -> None:
    assert doctest.testmod(acronyms).failed == 0


@pytest.mark.parametrize(
    "printed, kind",
    [
        ("CMP Javel", "cmp"),
        ("Centre Médico-Psychologique Adultes Javel", "cmp"),
        ("CATTP Rochefort", "cattp"),
        ("Hôpital de jour Les Arbres", "hdj"),
        ("UMPA Royan", "cmp"),
        ("HAD - Hospitalisation à domicile", "had"),
        ("SAFT Accueil familial thérapeutique Hôpital L’Eau vive", "aft"),
        # A crisis cell, not a CMP, though « médico-psychologique ».
        ("CUMP 75", "urgence"),
    ],
)
def test_kinds_of_uniform_names(printed: str, kind: str) -> None:
    """tag_kinds runs after expand_names: the uniform name has the kind of
    the structure."""
    assert kind_of(expand_acronyms(printed)) == kind


def test_every_glossary_form_is_a_fixed_point() -> None:
    """The acronym followed by its expansion, as written in the built data,
    stays as is."""
    for a in GLOSSARY:
        name = f"{a.acronym} ({a.expansion}) Javel"
        assert expand_acronyms(name) == name


def test_built_cpoa_card_is_named_like_the_structures(data: dict) -> None:
    assert data["cpoa"]["name"] == "CPOA (centre psychiatrique d'orientation et d'accueil)"


@pytest.mark.parametrize(
    "row",
    [
        "CMP,centre médico-psychologique,,yes,\nCMP,centre médico-psychologique,,yes,\n",
        "cmp,centre médico-psychologique,,yes,\n",
        "CMP,Centre médico-psychologique,,yes,\n",
        "CMP,centre médico-psychologique,,maybe,\n",
        "CMP,centre médico-psychologique,,yes,\nCMPX,centre médico-psychologique,,yes,\n",
    ],
)
def test_read_acronyms_refuses(tmp_path: Path, row: str) -> None:
    path = tmp_path / "acronyms.csv"
    path.write_text(HEADER + row, encoding="utf-8")
    with pytest.raises(ValueError):
        read_acronyms(path)
