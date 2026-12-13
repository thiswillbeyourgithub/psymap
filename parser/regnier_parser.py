# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf", "fonttools", "click", "loguru"]
# ///
"""
CMPs of the Ille-et-Vilaine (35) sectors run by the CH Guillaume Régnier
(Rennes), from its leaflet "Les soins ambulatoires en psychiatrie"
(02/06/2025, 49 pages, pdf_sources.PDF_SOURCES["ghr-cmp"]).

The communes of the department keep their sectors from the ANAP map
(anap_parser.py): the leaflet only gives the structures of the sectors
(build_data.add_cmps), like the F2RSM annuaire for the Nord. Its sector
numbers are the ANAP ones: the commune names printed on each sector map are
those ANAP gives to the same code (35G04: Fougères, Louvigné-du-Désert...;
35I02: Vitré, Fougères, Betton...), checked when the source was added.

Layout: for each sector, a map page (commune names, or a Rennes street map),
then one page per structure, text extracted with pymupdf one line each::

    Centre Médico-Psychologique - St Exupéry     <- name, may wrap on 2 lines
    5 square Saint-Exupéry - 35000 RENNES        <- address, one line
    Horaires d'ouverture : 9h à 17h              <- hours, optional
    02 99 63 54 55                               <- phone
    Secteur G03-G12                              <- sector, before or after

Every page also has a running title, the date, two banner lines and the
page number, all skipped. A structure page is a page with a phone line; the
address is the line just before the first hours or phone line, the name is
everything above it. The structures are the CMPs but also the day centres
(CTJ, the only structure listed for 35G05) and the student health points of
the adolescent sector I09: all are kept, as the leaflet lists them as the
places to call.

Two sector labels are not ANAP codes:

- "G03-G12": one team for two former sectors; ANAP only has 35G03, which
  takes its structures (SECTOR_ALIASES).
- "I09": an intersector adolescent service (CASSAJA, Point santé Beaulieu
  and Villejean) with no commune of its own on the ANAP map. Its structures
  are parsed but have no sector to go to: the build reports them as orphans.

The CH Guillaume Régnier does not run 35G01, 35G02, 35G11 and 35I01 (Saint-Malo
and Redon hospitals): those stay without structures.
"""

from __future__ import annotations

import re

import click
import fitz

from hdf_parser import PHONE_RE, Cmp
from pdf_sources import source_path

# Department covered, the sector codes of the leaflet lack it ("G04").
DEPT = "35"

# Leaflet sector label -> ANAP code, where the plain "35" + label is not an
# ANAP code (see the module docstring).
SECTOR_ALIASES: dict[str, str] = {"G03-G12": "35G03"}

# "Secteur G04", "Secteur G03-G12" (a whole line).
SECTOR_RE = re.compile(r"^Secteur\s+([GI]\d\d(?:-[GI]\d\d)?)$")
# A line of opening hours: "9h à 17h", "9h-16h45 (...)", "Horaires
# d'ouverture : ...", "Ouvert :".
HOURS_RE = re.compile(r"^(\d{1,2}h|Horaires|Ouvert\b)")
# Lines of every page: running title, date, banner, page update stamps
# ("12/04/2021" on page 30).
NOISE_RE = re.compile(
    r"^(Les soins ambulatoires en psychiatrie|\d\d/\d\d/\d{4}|Retrouvez votre secteur|En cas de difficulté)"
)


def page_lines(page: fitz.Page) -> list[str]:
    """
    The text lines of a leaflet page, without the page furniture.

    Parameters
    ----------
    page : fitz.Page
        One page of the leaflet.

    Returns
    -------
    list[str]
        Stripped non-empty lines; the running title, the date, the banner
        and the page number (a line equal to the page number) are dropped.
    """
    number = str(page.number + 1)
    out = []
    for line in page.get_text().split("\n"):
        line = line.strip()
        if line and line != number and not NOISE_RE.match(line):
            out.append(line)
    return out


def sector_code(label: str) -> str:
    """
    ANAP code of a leaflet sector label.

    Parameters
    ----------
    label : str
        As printed after "Secteur", e.g. "G04" or "G03-G12".

    Returns
    -------
    str
        E.g. "35G04", or "35G03" for "G03-G12" (SECTOR_ALIASES).
    """
    return SECTOR_ALIASES.get(label, DEPT + label)


def parse_page(lines: list[str], page: int) -> Cmp | None:
    """
    The structure of one page, if it is a structure page.

    Parameters
    ----------
    lines : list[str]
        Lines of the page (page_lines).
    page : int
        Physical page (1-based), kept for the source link.

    Returns
    -------
    Cmp | None
        None for a page without phone (cover, sector maps, lists of
        sectors). E.g. page 4: ``Cmp(code="35G03", name="Centre
        Médico-Psychologique - St Exupéry", address="5 square
        Saint-Exupéry, 35000 RENNES", phones=["02 99 63 54 55"], page=4)``.

    Raises
    ------
    ValueError
        A structure page without exactly one "Secteur" line, or without
        a name above its address: the layout changed.
    """
    phones = [m.group(1) for line in lines if (m := PHONE_RE.match(line))]
    if not phones:
        return None
    labels = [m.group(1) for line in lines if (m := SECTOR_RE.match(line))]
    if len(labels) != 1:
        raise ValueError(f"page {page}: expected one sector line, got {labels}")
    body = [line for line in lines if not SECTOR_RE.match(line)]
    first = next(i for i, line in enumerate(body) if HOURS_RE.match(line) or PHONE_RE.match(line))
    if first < 2:
        raise ValueError(f"page {page}: no name above the address in {body[:3]}")
    # Wrapped names end with a dash or a word, either way a space joins them
    # ("Centre Médico-Psychologique -" + "Saint-Aubin d'Aubigné").
    name = " ".join(body[: first - 1])
    # " - " before the postcode becomes ", ", like the Psycom and F2RSM
    # addresses ("5 square Saint-Exupéry, 35000 RENNES"); the en dash of
    # some pages too.
    address = re.sub(r"\s+[-–]\s+(\d{5}\b)", r", \1", body[first - 1])
    return Cmp(code=sector_code(labels[0]), name=name, address=address, phones=phones, page=page)


def parse_regnier(doc: fitz.Document) -> list[Cmp]:
    """
    Read the structures of the leaflet.

    Parameters
    ----------
    doc : fitz.Document
        The leaflet (see the module docstring).

    Returns
    -------
    list[Cmp]
        In page order, so the first structure of a sector is the page its
        "Fiche secteur" link opens.
    """
    out = []
    for page in doc:
        cmp = parse_page(page_lines(page), page.number + 1)
        if cmp is not None:
            out.append(cmp)
    return out


@click.command()
def main() -> None:
    """Print the structures read from the downloaded leaflet."""
    for c in parse_regnier(fitz.open(source_path("ghr-cmp"))):
        print(c.code, c.page, c.name, "|", c.address, "|", ", ".join(c.phones))


if __name__ == "__main__":
    main()
