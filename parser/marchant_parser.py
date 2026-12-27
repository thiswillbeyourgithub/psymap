# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf", "fonttools", "click", "loguru"]
# ///
"""
CMPs of the Toulouse adult sectors (Haute-Garonne, 31), from the leaflet
"Psychiatrie adulte : où consulter ?" of the CH Gérard Marchant (3 pages,
created 2018-08-28, pdf_sources.PDF_SOURCES["chgm-cmp"]). It is old, but it
is still the "où consulter" document the hospital links on its "Comment
consulter ?" page, and its site has no other list of CMPs (the sector maps
it links are images of August 2018).

The communes keep their sectors from the ANAP map (anap_parser.py): the
leaflet only gives the CMPs of the sectors (sector_assembly.add_cmps), like the
F2RSM annuaire for the Nord. Its sector numbers are the ANAP ones, checked
when the source was added: ANAP splits Toulouse into 31G01-31G08, and each
leaflet sector lies on the side of Toulouse where ANAP puts the suburbs of
the same code (sector 3, Minimes, north: 31G03 has Aucamville and
Bruguières; sector 6, Arènes, west: 31G06 has Colomiers and Cugnaux;
sector 8, Marengo, east: 31G08 has Balma), and sector 7, the only one of
the CHU, is 31G07, the only sector ANAP designates to the CHU.

Page 2 holds one block per CMP, text extracted with pymupdf one line each::

    CMP des Arènes - Secteurs 2 et 6             <- name and sectors
    2 et 4, rue de Négogousses - 31000 Toulouse  <- address
    Tel : 05 62 74 23 70                         <- phone ("Tél :" too)
    Quartiers : Secteur 2 : Les pradettes, Le Mirail, Fontaine
    Lestang, ... - Secteur 6 : Casselardit, ...  <- quartiers, wrapped

then a paragraph on public psychiatry, where the blocks end.

The leaflet only lists the CMPs of Toulouse itself: the other communes of
the sectors (31G02 reaches Boussens, 60 km away) have their own CMPs, not in
the leaflet. Each CMP therefore carries the Toulouse quartiers it serves as
its note, which also tells a Toulouse resident which of the 8 sectors ANAP
gives for the commune is theirs (ANAP has no quartier information). Five
quartiers are listed under two sectors (Guilheméry, Côte Pavée, Château de
l'Hers, Fontaine Lestang, Saint-Étienne): the build turns them into issues
shown on the Toulouse card (issues.area_overlaps, from Cmp.areas).
"""

from __future__ import annotations

import re

import click
import fitz

from hdf_parser import Cmp, postcode_comma
from pdf_sources import source_path

# Department covered: the leaflet numbers the sectors "1" to "8".
DEPT = "31"
# INSEE code of Toulouse, the commune whose quartiers the leaflet lists
# (issues.area_overlaps).
TOULOUSE_INSEE = "31555"
# Physical page of the CMP blocks.
PAGE = 2

# "CMP des Arènes - Secteurs 2 et 6", "CMP Villa Albert - Secteur 1".
HEADER_RE = re.compile(r"^(CMP .+?) - Secteurs? (\d)(?: et (\d))?$")
# "Tel : 05 62 74 23 70", "Tél : 05 61 43 45 15".
PHONE_RE = re.compile(r"^T[ée]l\s*:\s*(0\d(?: \d\d){4})$")
QUARTIERS_RE = re.compile(r"^Quartiers\s*:\s*")
# The paragraph after the last block.
END_RE = re.compile(r"^La psychiatrie publique")
# " - Secteur 6 : " inside the quartiers of a CMP serving two sectors.
SUB_SECTOR_RE = re.compile(r"\s*-?\s*Secteur (\d)\s*:\s*")


def quartiers_by_sector(text: str, sectors: list[str]) -> dict[str, str]:
    """
    Split the quartiers of a CMP between its sectors.

    Examples
    --------
    >>> quartiers_by_sector("Bonnefoy, Marengo", ["8"])
    {'8': 'Bonnefoy, Marengo'}
    >>> quartiers_by_sector("Secteur 2 : Mirail - Secteur 6 : Purpan", ["2", "6"])
    {'2': 'Mirail', '6': 'Purpan'}

    Parameters
    ----------
    text : str
        The quartiers, "Quartiers :" removed and lines joined.
    sectors : list[str]
        Sector numbers of the CMP header, e.g. ["2", "6"].

    Returns
    -------
    dict[str, str]
        Sector number -> quartiers.

    Raises
    ------
    ValueError
        A two-sector CMP whose quartiers are not labelled with exactly
        its sectors.
    """
    if len(sectors) == 1:
        return {sectors[0]: text}
    # re.split with a group gives ["", "2", "Mirail", "6", "Purpan"].
    parts = SUB_SECTOR_RE.split(text)
    out = dict(zip(parts[1::2], (p.strip() for p in parts[2::2])))
    if parts[0].strip() or sorted(out) != sorted(sectors):
        raise ValueError(f"quartiers of sectors {sectors} not split: {text!r}")
    return out


def parse_lines(lines: list[str]) -> list[Cmp]:
    """
    The CMPs of the page, one per sector.

    Parameters
    ----------
    lines : list[str]
        Stripped non-empty lines of page 2.

    Returns
    -------
    list[Cmp]
        In leaflet order, a two-sector CMP once per sector, each with the
        quartiers of its own sector. E.g. ``Cmp(code="31G01", name="CMP
        Villa Albert", address="236, Route Seysses, 31100 Toulouse",
        phones=["05 61 43 45 15"], page=2, note="Quartiers de Toulouse :
        Basso Cambo, St Simon, ...", areas=["Basso Cambo", "St Simon",
        ...])``.

    Raises
    ------
    ValueError
        A block without address, phone or quartiers, or sectors 1 to 8
        not each listed once: the layout changed.
    """
    out: list[Cmp] = []
    starts = [i for i, line in enumerate(lines) if HEADER_RE.match(line)]
    end = next(i for i, line in enumerate(lines) if END_RE.match(line))
    for start, stop in zip(starts, [*starts[1:], end]):
        head = HEADER_RE.match(lines[start])
        block = lines[start + 1 : stop]
        phone = next((i for i, line in enumerate(block) if PHONE_RE.match(line)), None)
        if not phone or not QUARTIERS_RE.match(block[phone + 1] if phone + 1 < len(block) else ""):
            raise ValueError(f"CMP block not understood: {lines[start:stop]}")
        address = postcode_comma(" ".join(block[:phone]))
        # Quartier names are hyphenated at line ends ("Bari-" / "goude" for
        # Barigoude, "Com-" / "pans-Caffarelli"): unlike the arrêté cells
        # (hdf_parser.join_wrapped), the hyphen is not part of the name and
        # goes. Every line-end hyphen of the page is one of these.
        text = re.sub(r"\s+", " ", re.sub(r"-\n", "", "\n".join(block[phone + 1 :])))
        text = QUARTIERS_RE.sub("", text)
        sectors = [s for s in head.groups()[1:] if s]
        for sector, quartiers in quartiers_by_sector(text, sectors).items():
            out.append(
                Cmp(
                    code=f"{DEPT}G{int(sector):02d}",
                    name=head.group(1),
                    address=address,
                    phones=[PHONE_RE.match(block[phone]).group(1)],
                    page=PAGE,
                    note=f"Quartiers de Toulouse : {quartiers}. Hors de Toulouse, l'établissement désigné indique le CMP du secteur.",
                    # The leaflet separates the quartiers with ", " (none
                    # has a comma in its name).
                    areas=quartiers.split(", "),
                )
            )
    codes = sorted(c.code for c in out)
    if codes != [f"{DEPT}G{n:02d}" for n in range(1, 9)]:
        raise ValueError(f"expected one CMP for each of the sectors 1 to 8, got {codes}")
    return out


def parse_marchant(doc: fitz.Document) -> list[Cmp]:
    """
    Read the CMPs of the leaflet.

    Parameters
    ----------
    doc : fitz.Document
        The leaflet (see the module docstring).

    Returns
    -------
    list[Cmp]
        See parse_lines.
    """
    lines = [line.strip() for line in doc[PAGE - 1].get_text().split("\n")]
    return parse_lines([line for line in lines if line])


@click.command()
def main() -> None:
    """Print the CMPs read from the downloaded leaflet."""
    for c in parse_marchant(fitz.open(source_path("chgm-cmp"))):
        print(c.code, c.name, "|", c.address, "|", ", ".join(c.phones), "|", c.note)


if __name__ == "__main__":
    main()
