"""
Parse the units of the Psycom guides that are not a sector's own structures:
the "INTERSECTORIEL" lists (units shared by several sectors, e.g. the crisis
team of 95G01 and 95G02) and the "SOINS ET ACCOMPAGNEMENTS NON SECTORISÉS"
lists (CMPP, CAMSP, SESSAD, associations, entraide... open to anyone of the
zone).

Both live on the "zone de proximité" pages, after the "SOINS SECTORISÉS"
blocks parsed by sector_parser.py, e.g. in the 95 guide::

    PONTOISE ET COMMUNES À PROXIMITÉ       <- zone heading (skipped)
    INTERSECTORIEL                         <- section header
    Secteurs 95G01 95G02                   <- the sectors served
    CMP - HÔPITAL NOVO                     <- a unit (parse_block)
    SITE DE PONTOISE
    10, rue de l'Éclipse
    ...
    Secteurs 95G01 95G02 95G12             <- the next units serve 3 sectors
    AFT - HÔPITAL NOVO
    ...
    SOINS ET ACCOMPAGNEMENTS               <- section header
    NON SECTORISÉS
    Offre de soins                         <- sub-category
    Centre médico-psycho-pédagogique CMPP
    ...

The structures themselves are read by `sector_parser.parse_block`, the same
code as the sector blocks: a "Secteurs ..." tag before names gives the
owners of the following structures, which is exactly the list of sectors an
intersector unit serves.

Pages are read one at a time (a page's lines go to parse_block on their own)
but the current section, sub-category and served sectors carry over to the
next page, whose first units continue the lists of the previous one. The
page title, legend and zone heading at the top of a continuation page come
before any structure name, where parse_block skips them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import fitz

from sector_parser import (
    HEADING_RE,
    TAG_CONTINUATION_RE,
    TAG_RE,
    TITLE_RE,
    Line,
    Structure,
    furniture_length,
    heading_codes,
    is_heading,
    page_lines,
    parse_block,
)

# Section headers, matched on bold lines that are not structure names (see
# `section_of`). Upper case only: "Urgences" in mixed case is a legend line
# of the 94 guide, at the top of pages whose lists continue.
SECTION_RES: list[tuple[re.Pattern, str | None]] = [
    (re.compile(r"^SOINS SECTORIS"), "sect"),
    # "INTERSECTORIEL", or "STRUCTURES" / "INTERSECTORIELLES" on two lines.
    (re.compile(r"^(INTERSECTORI|STRUCTURES$)"), "inter"),
    # "SOINS ET ACCOMPAGNEMENTS" / "NON SECTORISÉS": both lines map to the
    # same section so the order of the two does not matter.
    (re.compile(r"^(SOINS ET ACCOMPAGNEMENTS|NON SECTORIS)"), "nonsect"),
    (re.compile(r"^URGENCES\b"), "urg"),
    # End of the zone pages of a part.
    (re.compile(r"^POUR EN SAVOIR"), None),
]

# Sections whose structures become units. "sect" blocks are sector_parser's.
KEPT_SECTIONS = ("inter", "nonsect", "urg")

# Sub-category headers of the non-sectorized lists: "OFFRE DE SOINS",
# "Offre d’accompagnements", "ENTRAIDE", and the 94 guide bullets
# "••services d’accompagnements", "••scolarité, formation".
SUB_RE = re.compile(r"^(OFFRE D|Offre d|ENTRAIDE$|Entraide$|••)")

# Headers of the emergency pages, read as sub-categories: "SERVICES
# D’URGENCES NON SECTORISÉS À PARIS", "ACCUEIL DES URGENCES PSYCHIATRIQUES" /
# "PÉDIATRIQUES À PARIS", "Structures répondant aux urgences psychiatriques" /
# "pour l’ensemble du Val-d’Oise". They are styled like structure names and
# parse_block would glue them to the name of the next structure.
URG_SUB_RE = re.compile(r"^(SERVICES D.URGENCES|ACCUEIL DES URGENCES|STRUCTURES RÉPONDANT|Structures répondant)")

# Upper case owner tag of the sectorized emergency pages of the 75 guide:
# "SECTEURS 75G03, 75G04" (TAG_RE wants "Secteurs").
UPPER_TAG_RE = re.compile(r"^SECTEURS?(?=\s)")

# Real units have a postcode: what parse_block finds on table of contents,
# maps ("1 inter-secteur : 95I01, Argenteuil, ...") or introduction pages
# ("QU’EST-CE QU’UN SECTEUR DE PSYCHIATRIE ?") has none.
POSTCODE_RE = re.compile(r"\b\d{5}\b")

# Age group announced by a page title: "... ZONE DE PROXIMITÉ • 0-18 ANS",
# "Enfants (0-18 ans)", "• 18 ANS ET +", "• 12-25 ANS".
AGE_RES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"0\s*-\s*18 ans|^enfants\b", re.IGNORECASE), "c"),
    (re.compile(r"12\s*-\s*25 ans", re.IGNORECASE), "y"),
    (re.compile(r"18 ans et \+|^adultes\b", re.IGNORECASE), "a"),
]


@dataclass
class Unit:
    """
    One unit of an intersector or non-sectorized list.

    Attributes
    ----------
    structure : Structure
        Name, address, phones... as parsed by `parse_block`. Its `owners`
        are the sectors the unit serves, empty when the guide lists none
        (non-sectorized units).
    page : int
        1-based physical PDF page.
    section : str
        "inter", "nonsect" or "urg" (labels in web/common.js UNIT_LABELS).
    sub : str
        Sub-category as printed ("Offre de soins"), or "".
    age : str
        "c" for children (0-18), "a" for adults, "y" for the 12-25 pages,
        "" when the page does not say.
    zone : list[str]
        Codes of the sectors of the same "zone de proximité" (the "SOINS
        SECTORISÉS" headings read before the unit since the zone started),
        e.g. the 4 Paris sectors of "1er, 2e, 3e, 4e, 11e ARRONDISSEMENTS".
        A non-sectorized unit is open to anyone, but it is listed with the
        zone it is located in.
    """

    structure: Structure
    page: int
    section: str
    sub: str = ""
    age: str = ""
    zone: list[str] = field(default_factory=list)


def section_of(line: Line) -> tuple[bool, str | None]:
    """
    Tell whether a line is a section header and which section it opens.

    Parameters
    ----------
    line : Line
        Styled page line.

    Returns
    -------
    tuple[bool, str | None]
        (False, None) for an ordinary line, else (True, section) with
        section one of "sect", "inter", "nonsect", "urg" or None (end of the
        lists).
    """
    if line.kind not in ("strong",):
        return False, None
    for pattern, section in SECTION_RES:
        if pattern.match(line):
            return True, section
    return False, None


def page_age(lines: list[Line]) -> str:
    """
    Age group of a page, from its title.

    Parameters
    ----------
    lines : list[Line]
        Page lines.

    Returns
    -------
    str
        "c", "a", "y", or "" when no title line says.
    """
    for ln in lines:
        if ln.kind == "body" or len(ln) > 120:
            continue
        # Titles only: "OFFRE DE SOINS ... • 0-18 ANS", "ENFANTS (0-18 ANS)",
        # never a description such as "Enfants de moins de 2 ans".
        if not ("ZONE DE PROXIMIT" in ln.upper() or ln.isupper()):
            continue
        for pattern, age in AGE_RES:
            if pattern.search(ln):
                return age
    return ""


def is_sub(line: str) -> bool:
    """
    Whether a bold line is a sub-category header (see `SUB_RE`).

    "OFFRE DE SOINS ET D’ACCOMPAGNEMENTS" and "Offre de soins,
    d’accompagnements" alone are first lines of a part title, not
    sub-categories.
    """
    return bool(SUB_RE.match(line)) and not re.search(r",|\bet d", line, re.IGNORECASE)


def clean_sub(line: str) -> str:
    """
    Sub-category label as shown.

    Bullets are dropped and upper case is lowered: "••services
    d’accompagnements" -> "Services d’accompagnements", "OFFRE DE SOINS" ->
    "Offre de soins". The place that ends the emergency headers is dropped
    too, since lowering "À PARIS" would lose the capital and the department
    is known anyway: "SERVICES D’URGENCES NON SECTORISÉS À PARIS" ->
    "Services d’urgences non sectorisés", "Structures répondant aux urgences
    psychiatriques pour l’ensemble du Val-d’Oise" -> "Structures répondant
    aux urgences psychiatriques pour tout le département".

    Examples
    --------
    >>> clean_sub("ACCUEIL DES URGENCES PSYCHIATRIQUES PÉDIATRIQUES EN SEINE-ET-MARNE")
    'Accueil des urgences psychiatriques pédiatriques'
    >>> clean_sub("STRUCTURES RÉPONDANT AUX URGENCES POUR L’ENSEMBLE DU DÉPARTEMENT DE PARIS")
    'Structures répondant aux urgences pour tout le département'
    >>> clean_sub("Structures répondant aux urgences pour l’ensemble du Val-d’Oise")
    'Structures répondant aux urgences pour tout le département'
    """
    text = line.lstrip("•").strip()
    if text.isupper():
        text = text.lower()
    # Case-insensitive here only: the text may have been lowered above.
    if re.match(URG_SUB_RE.pattern, text, re.IGNORECASE):
        whole = re.search(r"\s+pour l.ensemble\b", text, re.IGNORECASE)
        text = re.sub(r"\s+(pour l.ensemble|à|en|dans l[ea’']?)\s.*$", "", text, flags=re.IGNORECASE)
        if whole:
            text += " pour tout le département"
    return text[:1].upper() + text[1:]


def merge_headers(lines: list[Line]) -> list[Line]:
    """
    Prepare the lines of a page: join emergency headers, drop introduction
    sentences and normalize upper case owner tags.

    Parameters
    ----------
    lines : list[Line]
        Page lines from `page_lines`.

    Returns
    -------
    list[Line]
        Same lines, except that a multi-line `URG_SUB_RE` header becomes one
        Line of kind "sub", a legend or introduction sentence
        (`furniture_length`) is removed and "SECTEURS
        75G03, 75G04" reads "Secteurs 75G03, 75G04".

    Examples
    --------
    >>> out = merge_headers([Line("ACCUEIL DES URGENCES PSYCHIATRIQUES", kind="name"),
    ...                      Line("PÉDIATRIQUES À PARIS", kind="name"),
    ...                      Line("SAU Hôpital Necker", kind="name")])
    >>> [(str(x), x.kind) for x in out]
    [('ACCUEIL DES URGENCES PSYCHIATRIQUES PÉDIATRIQUES À PARIS', 'sub'), ('SAU Hôpital Necker', 'name')]
    """
    out: list[Line] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.kind in ("name", "strong") and URG_SUB_RE.match(ln):
            # Continuation lines: same style, and upper case after an upper
            # case first line ("PÉDIATRIQUES À PARIS") or starting in lower
            # case after a mixed case one ("pour l’ensemble du Val-d’Oise").
            parts = [str(ln)]
            i += 1
            while (
                i < len(lines)
                and lines[i].kind == ln.kind
                and (lines[i].isupper() if ln.isupper() else lines[i][:1].islower())
            ):
                parts.append(str(lines[i]))
                i += 1
            out.append(Line(" ".join(parts), kind="sub", style=ln.style))
            continue
        skip = furniture_length(lines, i)
        if skip:
            # Introduction sentence or legend (see sector_parser.PROSE_RE
            # and LEGEND_RE).
            i += skip
            continue
        if ln.kind == "strong" and UPPER_TAG_RE.match(ln):
            fixed = UPPER_TAG_RE.sub("Secteurs" if ln.startswith("SECTEURS") else "Secteur", ln)
            if TAG_RE.match(fixed):
                ln = Line(fixed, kind=ln.kind, style=ln.style)
        out.append(ln)
        i += 1
    return out


# Arrondissement label of the 75 lists: "3e arrondissement", "1er arrondissement".
ARRONDISSEMENT_RE = re.compile(r"^\d+(e|er) arrondissement$")


def is_label(line: Line, prev: Line | None) -> bool:
    """
    Whether a line is a zone, page or sub-category label, not text of the
    structure read before it.

    Labels have no lower case letter and come after the contact data of a
    structure: "SCOLARITÉ, FORMATION", "AUTRES", "POUR LES ÉTUDIANTS" (75
    guide), "PALAISEAU ET COMMUNES À PROXIMITÉ" (91), commune lists
    "ÉPINAY-SUR-SEINE, L’ÎLE SAINT-DENIS, ..." (93), "ACCÈS DIRECT" / "SUR
    PROCÉDURE" after a bold sentence (75 p126), the "CLICHY" / "22" /
    "ADULTES" page header of the 92 guide. They used to end up at the end of
    the notes of that structure. "3e arrondissement" labels of the 75 lists
    are caught too.

    Upper case bold lines right after a name, or after another upper case
    bold line, are subtitles of the structure ("CMP - HÔPITAL NOVO" / "SITE
    DE PONTOISE", 95 guide) and stay. Names are never labels: the 78 and 91
    guides print them in upper case. A lone number is only a label in bold
    (page number): the regular "15" of a SAMU is its phone.

    Parameters
    ----------
    line : Line
        Line to test.
    prev : Line | None
        Last line kept before it, None at the start of a chunk.

    Examples
    --------
    >>> is_label(Line("AUTRES", kind="body"), Line("01 43 71 60 57", kind="body"))
    True
    >>> is_label(Line("SITE DE PONTOISE", kind="strong"), Line("CMP - HÔPITAL NOVO", kind="name"))
    False
    >>> is_label(Line("ACCÈS DIRECT", kind="strong"), Line("du 27 septembre 2013.", kind="strong"))
    True
    >>> is_label(Line("22", kind="strong"), Line("01 41 61 22 84", kind="body"))
    True
    >>> is_label(Line("15", kind="body"), Line("CUMP 77", kind="name"))
    False
    >>> is_label(Line("92230 GENNEVILLIERS", kind="body"), Line("37 rue Deslandes", kind="body"))
    False
    >>> is_label(Line("3e arrondissement", kind="strong"), None)
    True
    """
    if line.kind not in ("strong", "body") or TAG_CONTINUATION_RE.match(line):
        # "77G05 77G06 77G07": second line of an owner tag, see
        # sector_parser.parse_block.
        return False
    if ARRONDISSEMENT_RE.match(line):
        return True
    if any(c.islower() for c in line):
        return False
    if line.kind == "body" and any(c.isdigit() for c in line):
        # Address or phone of the 92 guide, whose cities are in upper case:
        # "92230 GENNEVILLIERS". Regular labels never hold a digit.
        return False
    if not any(c.isalpha() for c in line) and not (line.kind == "strong" and line.strip().isdigit()):
        return False
    return prev is None or prev.kind in ("body", "note") or (prev.kind == "strong" and not prev.isupper())


def is_unit(structure: Structure) -> bool:
    """
    Whether a structure read by parse_block is a real unit, not text of a
    table of contents, map or introduction page (see `POSTCODE_RE`).
    """
    return bool(structure.name.strip()) and bool(POSTCODE_RE.search(structure.address))


def parse_units(doc: fitz.Document) -> list[Unit]:
    """
    Read every intersector, non-sectorized and emergency unit of a guide.

    Parameters
    ----------
    doc : fitz.Document
        Opened guide.

    Returns
    -------
    list[Unit]
        Units in page order. The same unit can appear twice when the guide
        lists it in two zones; callers deduplicate.
    """
    units: list[Unit] = []
    section: str | None = None
    sub = ""
    # Sectors served by the last units read, carried to the next page.
    owners: list[str] = []
    age = ""
    # Sector codes of the current zone de proximité (see Unit.zone).
    zone: list[str] = []

    for pno in range(1, doc.page_count + 1):
        lines = merge_headers(page_lines(doc[pno - 1]))
        age = page_age(lines) or age
        chunk: list[Line] = []
        # Style of the "Rattachés au GHU Paris psychiatrie" / "& neurosciences"
        # attachment that follows an owner tag on the 75 emergency pages,
        # while its lines are being skipped (None otherwise). It is about the
        # sectors, not a structure, and parse_block would take it for one.
        attachment: tuple[str, int] | None = None
        after_tag = False

        def flush(*, trailing_strong: bool) -> None:
            """Turn the lines read so far into units of the current section."""
            nonlocal owners
            if trailing_strong:
                # A new zone starting mid-page: its heading ("PONTOISE ET
                # COMMUNES À PROXIMITÉ", commune list) is bold and comes
                # right before the "SOINS SECTORISÉS" header that triggered
                # this flush. It is not a note of the last unit.
                while chunk and chunk[-1].kind == "strong":
                    chunk.pop()
            if section in KEPT_SECTIONS and chunk:
                head = [Line("Secteurs " + " ".join(owners), kind="strong")] if owners else []
                _, structures = parse_block(head + chunk)
                for s in structures:
                    if is_unit(s):
                        units.append(Unit(structure=s, page=pno, section=section, sub=sub, age=age, zone=list(zone)))
                if structures:
                    owners = list(structures[-1].owners)
            chunk.clear()

        for ln in lines:
            if TITLE_RE.search(ln):
                # Page title. The category pages list the zone units again,
                # sorted by type: stop there instead of reading duplicates.
                if "CAT" in ln.upper():
                    flush(trailing_strong=True)
                    section, sub, owners = None, "", []
                continue
            is_header, new = section_of(ln)
            if is_header:
                flush(trailing_strong=True)
                if (new == "sect" and section != "sect") or new == "urg":
                    # Sector blocks after the lists of the previous zone:
                    # a new zone starts. The emergency pages are about the
                    # whole department: no zone.
                    zone = []
                if new != section or new is None:
                    sub = ""
                    owners = []
                section = new
                continue
            if section == "sect" and is_heading(ln, None):
                zone += [c for c in heading_codes(HEADING_RE.match(ln)) if c not in zone]
                continue
            if section in KEPT_SECTIONS and (ln.kind == "sub" or (ln.kind in ("strong", "name") and is_sub(ln))):
                flush(trailing_strong=False)
                sub = clean_sub(ln)
                owners = []
                continue
            if section in KEPT_SECTIONS and TAG_RE.match(ln):
                if not chunk:
                    # A tag opening the page replaces the carried owners.
                    owners = []
                # Bold lines right before a tag, after the data of the last
                # unit, are a heading of the tagged sectors ("5e, 6e, 7e
                # ARRONDISSEMENTS"), not a note of that unit. A bold run
                # right after a name is a subtitle and stays.
                end = len(chunk)
                while end and chunk[end - 1].kind == "strong":
                    end -= 1
                if end < len(chunk) and end and chunk[end - 1].kind != "name":
                    del chunk[end:]
                after_tag = True
                chunk.append(ln)
                continue
            if after_tag and TAG_CONTINUATION_RE.match(ln):
                # Second line of the tag ("et 75G20-21"): parse_block joins
                # it, and the attachment can still follow.
                chunk.append(ln)
                continue
            if (after_tag and ln.lower().startswith("rattach")) or (attachment is not None and ln.kind == "strong" and ln.style == attachment):
                attachment = ln.style
                after_tag = False
                continue
            after_tag, attachment = False, None
            if section in KEPT_SECTIONS and is_label(ln, chunk[-1] if chunk else None):
                continue
            chunk.append(ln)
        flush(trailing_strong=False)
    return units
