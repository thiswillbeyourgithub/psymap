"""
Sector codes ("75G04", "75G01-02") and the sector headings of the guide
pages ("Secteur 75G04"): where each sector block starts and ends.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import fitz

from guide_lines import Line, page_lines

# Sector code inside page text: "75G04", "75G01-02", "95G05-A", and the
# Paris child sub-sector "75I09-Sud" (written "Secteur 75I09 Sud" in headings,
# see `heading_codes`).
CODE_TOKEN = r"\d{2}[GI]\d{2}(?:-[0-9A-Za-z]+)?"
CODES_PART = rf"(?:{CODE_TOKEN}[,\s]*(?:et\s+)?)+"
# "Secteur 75G04", "Secteurs 75G14, 75G15, 75G16", "Secteur 75I09 Sud".
HEADING_RE = re.compile(rf"^Secteurs?\s+({CODES_PART})(Sud|Nord|Est|Ouest)?$")
# Second line of a long heading: "77G05 77G06 77G07 77G08 77G09".
CONTINUATION_RE = re.compile(rf"^{CODES_PART}$")
# Codes of an in-block owner tag, which also use "/" as separator:
# "Secteurs 94G01 / 94G02 / 94G03 / 94G04".
TAG_CODES = rf"(?:{CODE_TOKEN}\s*(?:[,/]|\bet\b)?\s*)+"
# In-block owner tags: "Secteur 75G19", "Secteurs 75G20-21",
# "Structure intersectorielle : 92G01, 92G02,".
TAG_RE = re.compile(rf"^(?:Secteurs?\s+|Structures?\s+intersectorielles?\s*:\s*)({TAG_CODES})$")
# Second line of a tag: "/ 94G05", "92G03, 92G04" or "et 75G20-21".
TAG_CONTINUATION_RE = re.compile(rf"^(?:[,/]|et\b)?\s*({TAG_CODES})$")
# A line can attribute a phone to one sector: "Secteur 75G14 : 01 45 65 61 19".
INLINE_SECTOR_RE = re.compile(rf"^Secteurs?\s+({CODE_TOKEN})\s*:")
OWNER_TAG_RE = re.compile(rf"^Secteur\s+({CODE_TOKEN})$")


def expand_code(code: str) -> list[str]:
    """
    Expand a combined sector code into the sectors it stands for.

    Examples
    --------
    >>> expand_code("75G20-21")
    ['75G20', '75G21']
    >>> expand_code("75G05-G06")
    ['75G05', '75G06']
    >>> expand_code("95G05-A")
    ['95G05-A']

    Parameters
    ----------
    code : str
        Sector code. A numeric suffix is a range of merged sectors, any other
        suffix ("-A", "-Sud") is a sub-sector and is kept as is.

    Returns
    -------
    list[str]
        Individual sector codes.
    """
    m = re.match(r"^(\d{2}[GI])(\d{2})-[GI]?(\d{2})$", code)
    if not m:
        return [code]
    prefix, first, last = m.group(1), int(m.group(2)), int(m.group(3))
    if last < first:
        return [code]
    return [f"{prefix}{n:02d}" for n in range(first, last + 1)]


def codes_overlap(a: list[str], b: list[str]) -> bool:
    """
    Tell whether two lists of sector codes share a sector once expanded.

    "75G20" and "75G20-21" overlap, so a "Secteur 75G20" tag inside the block
    of the merged sector "75G20-21" is kept for it.

    Parameters
    ----------
    a, b : list[str]
        Sector codes.

    Returns
    -------
    bool
        True if at least one individual sector is in both.
    """
    ea = {c for code in a for c in expand_code(code)}
    return any(c in ea for code in b for c in expand_code(code))


def tag_codes(text: str) -> list[str]:
    """
    Codes listed in an owner tag line.

    Parameters
    ----------
    text : str
        Tag line or tag continuation line.

    Returns
    -------
    list[str]
        Sector codes in order.
    """
    return re.findall(CODE_TOKEN, text)


def heading_codes(match: re.Match) -> list[str]:
    """
    Turn a `HEADING_RE` match into the list of codes it announces.

    Examples
    --------
    >>> heading_codes(HEADING_RE.match("Secteurs 75G14, 75G15, 75G16"))
    ['75G14', '75G15', '75G16']
    >>> heading_codes(HEADING_RE.match("Secteur 75I09 Sud"))
    ['75I09-Sud']

    Parameters
    ----------
    match : re.Match
        Match of `HEADING_RE`.

    Returns
    -------
    list[str]
        Sector codes. A cardinal suffix ("Sud") makes a distinct sub-sector
        code, because "Secteur 75I09" (17e) and "Secteur 75I09 Sud" (7e) are
        different services with different phones.
    """
    codes = re.findall(CODE_TOKEN, match.group(1))
    if match.group(2) and len(codes) == 1:
        codes = [f"{codes[0]}-{match.group(2)}"]
    return codes


@dataclass
class Heading:
    """
    A "Secteur(s) ..." heading found on a page.

    Attributes
    ----------
    codes : list[str]
        Sector codes listed in the heading (headings can span several lines:
        "Secteurs 77G01 77G02 77G03 77G04" / "77G05 77G06").
    body_start : int
        Index of the first line after the heading.
    sectorised : bool
        True when the heading is in the "SOINS SECTORISÉS" part of the page
        (the sector's own structures), False for "INTERSECTORIEL" lists.
    """

    codes: list[str]
    body_start: int
    sectorised: bool


def is_heading(line: str, enclosing: Heading | None) -> bool:
    """
    Tell whether a line is a sector heading, as opposed to an in-block tag.

    Real headings are bold. The same "Secteurs 75G19, 75G20-21" text in a
    regular font inside a block is an owner tag of the structure around it
    (Paris p. 167), and must neither start a new block nor end the current
    one.

    Parameters
    ----------
    line : str
        Page line (a `Line` when read from a page; plain strings are judged
        on their text only).
    enclosing : Heading | None
        The heading whose block we are in, if any.

    Returns
    -------
    bool
        True for a heading.
    """
    if not HEADING_RE.match(line):
        return False
    if getattr(line, "kind", "") == "body":
        return False
    return not (enclosing and is_owner_tag(line, enclosing))


def find_headings(lines: list[str]) -> list[Heading]:
    """
    Find all sector headings of a page.

    Parameters
    ----------
    lines : list[str]
        Page lines in stream order.

    Returns
    -------
    list[Heading]
        Headings in page order.
    """
    out: list[Heading] = []
    mode = ""
    # Heading whose block we are in, reset at every section title so that a
    # "Secteur 77G08" heading following a 17-sector intersector list and a
    # "SOINS SECTORISÉS" title is not mistaken for an owner tag of that list.
    enclosing: Heading | None = None
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("SOINS SECTORIS"):
            mode = "sectorised"
            enclosing = None
        elif re.match(r"^(INTERSECTORIEL|STRUCTURES|SOINS ET ACCOMPAGNEMENTS|NON SECTORIS)", ln):
            mode = "inter"
            enclosing = None
        if is_heading(ln, enclosing):
            codes = heading_codes(HEADING_RE.match(ln))
            j = i + 1
            while j < len(lines) and CONTINUATION_RE.match(lines[j]):
                codes += re.findall(CODE_TOKEN, lines[j])
                j += 1
            out.append(Heading(codes=codes, body_start=j, sectorised=mode == "sectorised"))
            enclosing = out[-1]
            i = j
            continue
        i += 1
    return out


def is_owner_tag(line: str, enclosing: Heading) -> bool:
    """
    Tell whether a "Secteur X" line is an owner tag inside a shared block.

    Fallback of `is_heading` for lines whose style is unknown or bold: a tag
    naming a sector of the multi-sector heading above cannot be a heading of
    its own.

    Parameters
    ----------
    line : str
        Page line.
    enclosing : Heading
        The last heading seen before this line.

    Returns
    -------
    bool
        True if `line` names a single sector that is one of the codes of the
        enclosing multi-sector heading (expanded: "Secteur 75G20" is in
        "Secteurs 75G19, 75G20-21").
    """
    m = OWNER_TAG_RE.match(line)
    return bool(m) and len(enclosing.codes) > 1 and codes_overlap([m.group(1)], enclosing.codes)


def heading_rank(h: Heading, code: str) -> int | None:
    """
    Rank how good a heading is as the source of a sector's structures.

    0: own heading in SOINS SECTORISÉS ("Secteur 75G04").
    1: shared heading in SOINS SECTORISÉS ("Secteurs 75G14, 75G15, 75G16").
    2: intersector list containing the code ("Secteurs 95G01 95G02"), used
       when a sector has no block of its own.

    Parameters
    ----------
    h : Heading
        Candidate heading.
    code : str
        Sector code.

    Returns
    -------
    int | None
        Rank (lower is better) or None if the heading does not list the code.
    """
    if code not in h.codes:
        return None
    if h.sectorised:
        return 0 if len(h.codes) == 1 else 1
    return 2


@dataclass
class HeadingScan:
    """
    Every sector heading of a guide, with the lines of every page.

    Attributes
    ----------
    pages : list[list[Line]]
        Lines of each page, `pages[pno - 1]` for physical page `pno`. All
        pages are kept, not only those with a heading: a sector block cut by
        the page end continues on the next page (see `block_lines`), which
        usually has no heading of its own.
    headings : list[tuple[int, Heading]]
        (physical page, heading), in guide order.
    """

    pages: list[list[Line]]
    headings: list[tuple[int, Heading]]


def scan_headings(doc: fitz.Document) -> HeadingScan:
    """
    Collect every sector heading of a guide.

    Done once per guide because extracting the text of all pages is the slow
    part (about 0.1 s per page), and every sector lookup needs it.

    Parameters
    ----------
    doc : fitz.Document
        Opened guide.

    Returns
    -------
    HeadingScan
        Headings with their page number, and the lines of every page.
    """
    pages = [page_lines(page) for page in doc]
    headings = [(pno, h) for pno, lines in enumerate(pages, start=1) for h in find_headings(lines)]
    return HeadingScan(pages=pages, headings=headings)


def find_block(scan: HeadingScan, code: str, hint_page: int | None) -> tuple[int, list[Line], Heading] | None:
    """
    Find the best heading for a sector in the whole guide.

    The best rank wins (see `heading_rank`); on ties the heading listing the
    fewest sectors wins (in the 77, 77G09 is in a 17-sector list of crisis
    teams but also in "Secteurs 77G09 77G10" which holds its CMPs), then the
    page the index points to (`hint_page`, within 2 pages), then the first
    page.

    Parameters
    ----------
    scan : HeadingScan
        Output of `scan_headings`.
    code : str
        Sector code.
    hint_page : int | None
        Expected physical page from the index, if any.

    Returns
    -------
    tuple[int, list[Line], Heading] | None
        Physical page number, the page lines and the chosen heading.
    """
    best = None
    for pno, h in scan.headings:
        rank = heading_rank(h, code)
        if rank is None:
            continue
        dist = abs(pno - hint_page) if hint_page else 0
        key = (rank, len(h.codes), dist if dist <= 2 else 3, pno)
        if best is None or key < best[0]:
            best = (key, pno, h)
    if best is None:
        return None
    return best[1], scan.pages[best[1] - 1], best[2]
