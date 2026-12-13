# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf", "fonttools", "click", "loguru"]
# ///
"""
Sectors of the Hauts-de-France departments, outside the Psycom guides.

Psycom only covers Île-de-France. For the departments around it, psymap reads
two regional documents instead (the Oise, 60, then the Aisne, 02):

1. The arrêté of the ARS Hauts-de-France DOS-SDES-AUT n°2023-76 of
   2023-12-26 ("portant désignation des établissements de santé assurant la
   mission de psychiatrie de secteur"), published in the recueil des actes
   administratifs (RAA) n°110 of 2024-02-05. It is the legal source: one
   table row per commune and per sector kind, for the 5 departments of the
   region. Text extracted with pymupdf, one cell per line::

       EPSM de l'Oise        <- établissement désigné
       60057                 <- INSEE code of the commune
       Beauvais              <- commune (may wrap: "Monceau-le-Neuf-et-" /
                                "Faucouzy")
       60 G 01               <- sector, spaces optional ("59G01")

   The adult tables (G) come first (PDF pages 7-87), then the child ones (I,
   pages 88-165). In the 60 and 02 tables every commune appears once per
   kind; in the 59, 62 and 80 tables some big cities are split into parts
   ("ROUBAIX CENTRE, EST et NORD"), not handled: those three departments
   take their communes from the ANAP map instead (see CMP_ONLY_DEPTS).

2. The "Annuaire des CMP des Hauts-de-France" of the F2RSM Psy (février
   2025, 55 pages), which gives the CMP of every sector, one block each::

       § CMP adultes Séraphine                 <- name
       34, rue Pierre Budin - 60240 Chaumont-en-Vexin
       03 44 49 01 82                          <- phone, sometimes ") 03 ..."
       Secteur 60G02 (Fitz-James 10) [60G02.1] <- sector, then old name
       Etablissement : CHI/EPSM de Clermont - Territoire ... : Oise

   The upper-case lines between blocks are the zone and the commune of the
   CMP ("BEAUVAIS"), and every page starts with a running title, the
   "Annuaire des CMP | ..." banner and the page number: all are skipped. A
   block can start at the bottom of a page and end on the next one (60G03.2
   on pages 19-20), so the pages are read as one stream of lines.

The annuaire also covers the Nord, the Pas-de-Calais and the Somme (59, 62,
80): there it only gives the CMPs of the ANAP sectors (CMP_ONLY_DEPTS,
build_data.add_f2rsm_cmps).

Both PDFs are downloaded at build time and checked by SHA-256 like the
Psycom guides (see build_data.py, HDF_SOURCES).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz

from paths import PDF_DIR
from departments import DEPT_NAMES

# Downloaded documents. "name" is how the web app cites them in its source
# links and footers (web/common.js pdfLink, sourcesText), where the Psycom
# guides are cited as "guide <title> <edition>". The keys are the "g" value
# of the data file records that come from them (see build_data.py).
HDF_SOURCES: dict[str, dict[str, str]] = {
    "hdf-arrete": {
        "name": "arrêté ARS Hauts-de-France n°2023-76 du 26/12/2023",
        "title": "Hauts-de-France",
        "edition": "2023",
        "url": "https://www.hauts-de-france.gouv.fr/sites/default/files/contenu/telechargement/113554/849229/file/"
        "recueiln%20%C2%B0110%20du%205%20f%C3%A9vrier%202024.pdf",
        "sha256": "330ef4759ac14274fb93cb8d0eb930109d8db70dd46318ebd78383dd091f9929",
        "file": "raa-hdf-2024-110.pdf",
    },
    "f2rsm-cmp": {
        "name": "annuaire des CMP des Hauts-de-France, F2RSM Psy, février 2025",
        "title": "Annuaire des CMP F2RSM Psy",
        "edition": "février 2025",
        "url": "https://www.f2rsmpsy.fr/fichs/32486.pdf",
        "sha256": "89ec7c8f373edc569d6508faac6cab7fb6efaa78cfa7b03413b658968564081e",
        "file": "f2rsm-annuaire-cmp-2025.pdf",
    },
}

# Departments read from these documents, with their name. Only the ones whose
# tables were checked are listed: adding one is a matter of adding it here
# and checking the tests (tests/test_hdf_parser.py).
# Names from departments.py, the single list of department names.
HDF_DEPTS: dict[str, str] = {d: DEPT_NAMES[d] for d in ("60", "02")}

# Departments whose communes come from the ANAP map (france.jsonl, see
# anap_parser.py) but whose sectors get their CMPs from the F2RSM annuaire.
# The arrêté is not used there: besides its unhandled city splits, it is
# older than the ANAP map and disagrees with it on 267 commune rows of these
# departments (258 of them child sectors of the 62, e.g. Berck, 62108: 62I08
# in the arrêté, 62I02 for ANAP), while the 2025 annuaire agrees with ANAP
# where the arrêté is outdated (59I13, Wattrelos, absent from the arrêté).
CMP_ONLY_DEPTS: dict[str, str] = {d: DEPT_NAMES[d] for d in ("59", "62", "80")}

# Official communes (geo.api.gouv.fr) whose INSEE code is not the one of
# their arrêté row, mapped to the row to read. The arrêté (December 2023)
# lists "Les Hauts Talican", the commune nouvelle of Beaumont-les-Nonains,
# La Neuville-Garnier and Villotran, under 60054; geo.api now gives 60054
# to Beaumont-les-Nonains and 60694 to Les Hauts-Talican. That territory was
# one row of the arrêté, so both communes take its sectors.
ARRETE_INSEE: dict[str, str] = {"60694": "60054"}

# Arrêté rows of communes that no longer exist, mapped to the official
# commune that absorbed them. Their sectors must be those of that commune
# (tests/test_hdf_parser.py checks it), so the row is simply not used: the
# arrêté lists Filain (02311) next to Pargny-Filain (02589), merged into
# Pargny-et-Filain, both 02G02 / 02I02.
ARRETE_OBSOLETE: dict[str, str] = {"02311": "02589"}

# A sector code as printed in the arrêté ("60 G 01", "59G01"), with the
# department, the kind and the number captured.
SECTOR_RE = re.compile(r"^(\d\d) ?([GI]) ?(\d\d)$")
INSEE_RE = re.compile(r"^\d{5}$")
# An arrêté commune name never takes more than 2 lines (checked on the whole
# RAA): a longer gap means the line pattern was misread.
MAX_NAME_LINES = 2

# F2RSM annuaire: block start, sector line, phone line, address line.
BLOCK_RE = re.compile(r"^§\s*(.+)$")
ANNUAIRE_SECTOR_RE = re.compile(r"^Secteur\s+(\d\d[GI]\d\d)\b")
# ")" is the phone pictogram of the PDF, extracted as a glyph.
PHONE_RE = re.compile(r"^\)?\s*(0\d(?: \d\d){4})$")
POSTCODE_RE = re.compile(r"\b\d{5}\b")
# Lines repeated on every page of the annuaire (running title and banner).
ANNUAIRE_NOISE_RE = re.compile(r"^(CENTRES MEDICO-PSYCHOLOGIQUES POUR|Annuaire des CMP \|)")


@dataclass
class ArreteRow:
    """
    One row of an arrêté table.

    Attributes
    ----------
    insee : str
        INSEE code of the commune, e.g. "60057".
    commune : str
        Name as printed, e.g. "Beauvais".
    code : str
        Sector code without spaces, e.g. "60G01".
    etab : str
        Établissement designated for the sector, e.g. "EPSM de l'Oise".
    page : int
        Physical page of the PDF (1-based, as in "#page=" links).
    """

    insee: str
    commune: str
    code: str
    etab: str
    page: int


@dataclass
class Cmp:
    """
    One CMP block of the F2RSM annuaire.

    Attributes
    ----------
    code : str
        Sector served, e.g. "60G02".
    name : str
        Name as printed after the "§", e.g. "CMP adultes Séraphine".
    address : str
        One line, written like the Psycom addresses ("34, rue Pierre Budin,
        60240 Chaumont-en-Vexin": the " - " before the postcode becomes ", ").
    phones : list[str]
        Phone numbers, e.g. ["03 44 49 01 82"].
    page : int
        Physical PDF page of the "§" line.
    """

    code: str
    name: str
    address: str
    phones: list[str] = field(default_factory=list)
    page: int = 0


def cmp_structures(cmps: list[Cmp]) -> list[dict]:
    """
    The "st" list of a sector entry (datafile.py) from its CMPs.

    Shared by the Oise / Aisne sectors (build_data.add_hdf) and the ANAP
    sectors of CMP_ONLY_DEPTS (build_data.add_f2rsm_cmps), so both write the
    same structure fields.

    Parameters
    ----------
    cmps : list[Cmp]
        CMPs of one sector, in annuaire order.

    Returns
    -------
    list[dict]
        E.g. ``[{"n": "CMP adultes Séraphine", "a": "34, rue Pierre Budin,
        60240 Chaumont-en-Vexin", "p": ["03 44 49 01 82"]}]``.
    """
    return [{"n": c.name, "a": c.address, "p": c.phones} for c in cmps]


def source_path(key: str) -> Path:
    """
    Local path of a document of HDF_SOURCES.

    Parameters
    ----------
    key : str
        Key of HDF_SOURCES, e.g. "hdf-arrete".

    Returns
    -------
    Path
        Path in the git-ignored PDF directory (next to the Psycom guides).
    """
    return PDF_DIR / HDF_SOURCES[key]["file"]


def join_wrapped(lines: list[str]) -> str:
    """
    Join the lines of a wrapped cell.

    A line ending with "-" was cut at a hyphen of the name, so the next line
    is glued without a space.

    Examples
    --------
    >>> join_wrapped(["Monceau-le-Neuf-et-", "Faucouzy"])
    'Monceau-le-Neuf-et-Faucouzy'
    >>> join_wrapped(["ROUBAIX CENTRE, EST et", "NORD"])
    'ROUBAIX CENTRE, EST et NORD'
    """
    out = ""
    for line in lines:
        out += line if not out or out.endswith("-") else " " + line
    return out


def parse_arrete(doc: fitz.Document, depts: set[str] | None = None) -> list[ArreteRow]:
    """
    Read the commune tables of the arrêté.

    Parameters
    ----------
    doc : fitz.Document
        The RAA n°110 (see the module docstring).
    depts : set[str] | None
        Keep only the rows of these departments (by sector code). None keeps
        them all.

    Returns
    -------
    list[ArreteRow]
        Rows in PDF order, adult tables first.

    Raises
    ------
    ValueError
        When an INSEE code is not followed by a sector code within
        MAX_NAME_LINES lines (layout changed).
    """
    rows: list[ArreteRow] = []
    for page in doc:
        lines = [line.strip() for line in page.get_text().split("\n")]
        for j, line in enumerate(lines):
            # The INSEE code is the anchor: the établissement is the line
            # before it, the name runs until the sector code. Other 5-digit
            # lines (none seen) would fail the sector check below.
            if not INSEE_RE.match(line) or j == 0:
                continue
            end = next((k for k in range(j + 2, min(j + 2 + MAX_NAME_LINES, len(lines))) if SECTOR_RE.match(lines[k])), None)
            if end is None:
                raise ValueError(f"arrêté page {page.number + 1}: no sector code after INSEE {line}: {lines[j:j + 4]}")
            d, kind, num = SECTOR_RE.match(lines[end]).groups()
            if depts is not None and d not in depts:
                continue
            rows.append(
                ArreteRow(
                    insee=line,
                    commune=join_wrapped(lines[j + 1 : end]),
                    code=f"{d}{kind}{num}",
                    etab=lines[j - 1],
                    page=page.number + 1,
                )
            )
    return rows


def annuaire_lines(doc: fitz.Document) -> list[tuple[str, int]]:
    """
    The text lines of the annuaire as one stream, without the page furniture.

    Parameters
    ----------
    doc : fitz.Document
        The F2RSM annuaire.

    Returns
    -------
    list[tuple[str, int]]
        (line, physical page) pairs. The running title, the banner and the
        page number (the first digit-only line of a page) are dropped.
    """
    out: list[tuple[str, int]] = []
    for page in doc:
        number_seen = False
        for line in page.get_text().split("\n"):
            line = line.strip()
            if not line or ANNUAIRE_NOISE_RE.match(line):
                continue
            if not number_seen and line.isdigit():
                number_seen = True
                continue
            out.append((line, page.number + 1))
    return out


def parse_annuaire(doc: fitz.Document, depts: set[str] | None = None) -> list[Cmp]:
    """
    Read the CMP blocks of the F2RSM annuaire.

    A block runs from its "§" line to its "Secteur" line. In between, phone
    lines are phones and the other lines are the address (the name never
    wraps in the 2025 edition; a block whose address has no postcode is an
    error, which would catch a wrapped name).

    Parameters
    ----------
    doc : fitz.Document
        The annuaire (see the module docstring).
    depts : set[str] | None
        Keep only the CMPs of these departments (by sector code).

    Returns
    -------
    list[Cmp]
        CMPs in PDF order.

    Raises
    ------
    ValueError
        When a block has no postcode in its address.
    """
    cmps: list[Cmp] = []
    lines = annuaire_lines(doc)
    j = 0
    while j < len(lines):
        start = BLOCK_RE.match(lines[j][0])
        if not start:
            j += 1
            continue
        page = lines[j][1]
        body: list[str] = []
        j += 1
        # The table of contents also has "§" lines (department dividers),
        # followed by "Secteur ... ..... 18" entries: a block body is a few
        # lines, so a "§" followed by another "§" first is not a block.
        while j < len(lines) and not ANNUAIRE_SECTOR_RE.match(lines[j][0]) and not BLOCK_RE.match(lines[j][0]):
            body.append(lines[j][0])
            j += 1
        if j >= len(lines) or BLOCK_RE.match(lines[j][0]):
            continue
        code = ANNUAIRE_SECTOR_RE.match(lines[j][0]).group(1)
        if "...." in lines[j][0]:
            # Index entry "Secteur 60G01 ....... 18" of the last pages.
            continue
        phones = [m.group(1) for m in (PHONE_RE.match(b) for b in body) if m]
        address = " ".join(b for b in body if not PHONE_RE.match(b))
        if not POSTCODE_RE.search(address):
            raise ValueError(f"annuaire page {page}: no postcode in the address of {start.group(1)!r}: {body}")
        if depts is None or code[:2] in depts:
            cmps.append(Cmp(code=code, name=start.group(1).strip(), address=re.sub(r" - (\d{5} )", r", \1", address), phones=phones, page=page))
    return cmps


if __name__ == "__main__":
    # Quick look at what the parsers read: `uv run parser/hdf_parser.py`.
    import collections

    arrete = parse_arrete(fitz.open(source_path("hdf-arrete")), set(HDF_DEPTS))
    print(f"arrêté: {len(arrete)} rows", collections.Counter(r.code for r in arrete))
    for c in parse_annuaire(fitz.open(source_path("f2rsm-cmp")), set(HDF_DEPTS)):
        print(c)
