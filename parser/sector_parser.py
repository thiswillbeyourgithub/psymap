"""
Parse the sector pages of the Psycom guides: for each sector code, find the
"SOINS SECTORISÉS / Secteur 75G04" block and extract its structures (CMP, HJ,
CATTP, hospitalisation...) with address and phone numbers.

We rely on the PDF content stream order (`page.get_text()` without sorting):
in these InDesign exports it follows the logical reading flow of each column,
e.g.::

    SOINS SECTORISÉS
    Secteur 75G04
    Rattaché au GHU Paris psychiatrie
    & neurosciences
    CMP
    39, rue de Varenne
    75007 Paris
    01 45 65 64 00
    HJ
    ...
    STRUCTURES
    INTERSECTORIELLES          <- end of the sector block

which is much more reliable than reconstructing columns geometrically.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import fitz

# A French phone number, with optional separators: "01 45 65 64 00",
# "01.45.65.64.00", "0145656400".
# The guides separate digit pairs with spaces, dots, no-break spaces, and in
# recent guides thin spaces (U+2009) or narrow no-break spaces (U+202F).
SEP = r"[ .\u00a0\u2009\u202f]"
PHONE_RE = re.compile(rf"(?<!\d)0\d(?:{SEP}?\d{{2}}){{4}}(?!\d)")
# After a full number the guides sometimes list siblings by their last digits:
# "01 46 74 31 09 / 31 11 / 31 12" or "01 41 44 38 87/38 88".
PHONE_SUFFIX_RE = re.compile(rf"^{SEP}*[/-]{SEP}*((?:\d{{2}}{SEP}?){{1,4}})(?!\d)")
POSTCODE_RE = re.compile(r"\b(7[5789]|9[1-5])\d{3}\b")
ADDRESS_START_RE = re.compile(
    r"^(\d+[\s,]|\d+\s?(bis|ter|[A-D])\b|\d+-\d+|(rue|avenue|av\.|bd|boulevard|place|allée|chemin|"
    r"route|quai|square|impasse|cours|esplanade|parvis|villa|cité|résidence|rond-point|"
    r"promenade|passage|sentier|mail)\b)",
    re.IGNORECASE,
)
# Section titles that end a sector block. Case-sensitive on purpose: titles
# are always upper case, while structure names can contain the same words in
# lower case ("CAC Unité d'accueil thérapeutique" / "intersectorielle").
STOP_RE = re.compile(
    r"^(INTERSECTORIEL|STRUCTURES\b|SOINS ET ACCOMPAGNEMENTS|NON SECTORIS|OFFRE D|"
    r"SOINS SECTORIS|URGENCES?\b|POUR EN SAVOIR)"
)


@dataclass
class Structure:
    """
    One care structure of a sector.

    Attributes
    ----------
    name : str
        Name lines joined ("CMP", "HJ", "CMP CHANTELOUP-LES-VIGNES - CHI...").
    address : str
        Address lines joined with ", ".
    phones : list[str]
        Normalized phone numbers ("01 45 65 64 00"), fax excluded.
    fax : list[str]
        Fax numbers when labelled as such.
    sector : str
        In a block shared by several sectors, the sector this structure
        belongs to when the guide says so ("CMP / Secteur 75G27"), else "".
    """

    name: str = ""
    address: str = ""
    phones: list[str] = field(default_factory=list)
    fax: list[str] = field(default_factory=list)
    sector: str = ""

    @property
    def is_cmp(self) -> bool:
        """True for "Centre médico-psychologique" style entries (the usual entry point)."""
        n = self.name.upper()
        return bool(re.search(r"\bCMP\b|CENTRE M[ÉE]DICO|CMPP|CMP-?EA|CMPEA", n))


@dataclass
class SectorInfo:
    """
    The parsed block of one sector.

    Attributes
    ----------
    code : str
        Sector code ("75G04").
    pdf_page : int
        1-based physical PDF page of the "Secteur XXX" heading.
    attachment : str
        "Rattaché à ..." line(s), i.e. the hospital running the sector.
    structures : list[Structure]
        Structures listed in the block.
    shared_with : list[str]
        Other codes of the heading when the block is shared
        ("Secteurs 75G14, 75G15, 75G16").
    own_block : bool
        False when the sector has no "SOINS SECTORISÉS" block and its info
        comes from an "INTERSECTORIEL" list (e.g. 95G01, 77G09) or from its
        base sector (95G05-A -> 95G05).
    """

    code: str
    pdf_page: int
    attachment: str = ""
    structures: list[Structure] = field(default_factory=list)
    shared_with: list[str] = field(default_factory=list)
    own_block: bool = True

    @property
    def phones(self) -> list[str]:
        """All distinct phone numbers of the sector, CMP first."""
        out: list[str] = []
        for s in sorted(self.structures, key=lambda s: not s.is_cmp):
            for p in s.phones:
                if p not in out:
                    out.append(p)
        return out


def normalize_phone(raw: str) -> str:
    """
    Normalize a phone number to "01 23 45 67 89".

    Parameters
    ----------
    raw : str
        Phone as found in the text.

    Returns
    -------
    str
        Normalized number.
    """
    digits = re.sub(r"\D", "", raw)
    return " ".join(digits[i : i + 2] for i in range(0, 10, 2))


def extract_phones(line: str) -> list[str]:
    """
    Extract all phone numbers of a text line, expanding shortened siblings.

    Examples
    --------
    >>> extract_phones("01 46 74 31 09 / 31 11 / 31 12")
    ['01 46 74 31 09', '01 46 74 31 11', '01 46 74 31 12']
    >>> extract_phones("01 45 65 77 75 / 01 45 65 80 05")
    ['01 45 65 77 75', '01 45 65 80 05']

    Parameters
    ----------
    line : str
        Text line.

    Returns
    -------
    list[str]
        Normalized numbers.
    """
    out: list[str] = []
    pos = 0
    while True:
        m = PHONE_RE.search(line, pos)
        if not m:
            break
        base = normalize_phone(m.group(0))
        out.append(base)
        pos = m.end()
        # Expand "/ 31 11" style suffixes that only give the last pairs.
        while True:
            rest = line[pos:].lstrip(" /-\u2009\u202f\u00a0")
            if PHONE_RE.match(rest):
                break  # a full number follows: the outer loop handles it
            sm = PHONE_SUFFIX_RE.match(line[pos:])
            if not sm:
                break
            suffix = re.sub(r"\D", "", sm.group(1))
            if len(suffix) % 2 or len(suffix) >= 10:
                break
            digits = base.replace(" ", "")
            sibling = normalize_phone(digits[: 10 - len(suffix)] + suffix)
            out.append(sibling)
            pos += sm.end()
    return out


def page_lines(page: fitz.Page) -> list[str]:
    """
    Text lines of a page in content-stream order, stripped, empty lines dropped.

    The BEL character (\\x07) that prefixes some InDesign paragraphs is
    removed as well.

    Parameters
    ----------
    page : fitz.Page
        Page to read.

    Returns
    -------
    list[str]
        Lines.
    """
    lines = (ln.replace("\x07", "").strip() for ln in page.get_text().splitlines())
    return [ln for ln in lines if ln]


# Sector code inside page text: "75G04", "75G01-02", "95G05-A", and the
# Paris child sub-sector "75I09-Sud" (written "Secteur 75I09 Sud" in headings,
# see `heading_codes`).
CODE_TOKEN = r"\d{2}[GI]\d{2}(?:-[0-9A-Za-z]+)?"
CODES_PART = rf"(?:{CODE_TOKEN}[,\s]*(?:et\s+)?)+"
# "Secteur 75G04", "Secteurs 75G14, 75G15, 75G16", "Secteur 75I09 Sud".
HEADING_RE = re.compile(rf"^Secteurs?\s+({CODES_PART})(Sud|Nord|Est|Ouest)?$")
# Second line of a long heading: "77G05 77G06 77G07 77G08 77G09".
CONTINUATION_RE = re.compile(rf"^{CODES_PART}$")
# Inside a shared block, a line can attribute what follows to one sector:
# "Secteur 75G14 : 01 45 65 61 19" (phone of that sector only), or a
# "Secteur 75G27" line alone right after "CMP" (that CMP is 75G27's).
INLINE_SECTOR_RE = re.compile(rf"^Secteurs?\s+({CODE_TOKEN})\s*:")
OWNER_TAG_RE = re.compile(rf"^Secteur\s+({CODE_TOKEN})$")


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
        m = HEADING_RE.match(ln)
        if m and enclosing and is_owner_tag(ln, enclosing):
            # "Secteur 75G27" under "Secteurs 75G27, 75G28, 75G29": not a new
            # heading, it tells which sector the CMP above belongs to.
            i += 1
            continue
        if m:
            codes = heading_codes(m)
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
        enclosing multi-sector heading.
    """
    m = OWNER_TAG_RE.match(line)
    return bool(m) and len(enclosing.codes) > 1 and m.group(1) in enclosing.codes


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


# One entry per heading of the guide: (physical page, page lines, heading).
HeadingScan = list[tuple[int, list[str], Heading]]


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
        Headings with their page number and page lines.
    """
    out: HeadingScan = []
    for pno in range(1, doc.page_count + 1):
        lines = page_lines(doc[pno - 1])
        for h in find_headings(lines):
            out.append((pno, lines, h))
    return out


def find_block(scan: HeadingScan, code: str, hint_page: int | None) -> tuple[int, list[str], Heading] | None:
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
    tuple[int, list[str], Heading] | None
        Physical page number, the page lines and the chosen heading.
    """
    best = None
    for pno, lines, h in scan:
        rank = heading_rank(h, code)
        if rank is None:
            continue
        dist = abs(pno - hint_page) if hint_page else 0
        key = (rank, len(h.codes), dist if dist <= 2 else 3, pno)
        if best is None or key < best[0]:
            best = (key, pno, lines, h)
    if best is None:
        return None
    return best[1], best[2], best[3]


def parse_block(lines: list[str], code: str = "") -> tuple[str, list[Structure]]:
    """
    Turn the lines of a sector block into structures.

    A structure is: one or more name lines, then address lines, then phone
    lines. A text line appearing after an address or a phone starts the next
    structure.

    Parameters
    ----------
    lines : list[str]
        Lines after the "Secteur XXX" heading, up to the next stop line.
    code : str, optional
        Sector code. In shared blocks lines like "Secteur 75G15 : 01 45..."
        belong to one sector only, so the ones of other sectors are skipped.

    Returns
    -------
    tuple[str, list[Structure]]
        The "Rattaché à ..." attachment text and the structures.
    """
    attachment_parts: list[str] = []
    structures: list[Structure] = []
    cur = Structure()
    state = "name"  # name -> address -> phone
    i = 0
    # "Rattaché au GHU Paris psychiatrie" + continuation line "& neurosciences".
    while i < len(lines) and (lines[i].lower().startswith("rattach") or (attachment_parts and lines[i].startswith("&"))):
        attachment_parts.append(lines[i])
        i += 1
    skip_next = False
    for ln in lines[i:]:
        if skip_next:
            skip_next = False
            if PHONE_RE.match(ln):
                continue
        tag = OWNER_TAG_RE.match(ln)
        if tag:
            cur.sector = tag.group(1)
            continue
        m = INLINE_SECTOR_RE.match(ln)
        if m and code and m.group(1) != code:
            # "Secteur 75G16 : 01 45 65 80 99 /" may continue on the next line.
            skip_next = ln.rstrip().endswith("/")
            if state == "name" and cur.name:
                # The structure named just above has no address: it is one of
                # the per-sector CMPs of a shared block, owned by that other
                # sector ("CMP Vaugirard" / "Secteur 75G14 : 01 ..." /
                # "CMP Javel" / "Secteur 75G16 : 01 ..."). Without this its
                # name would be glued to the next structure's name.
                cur.sector = m.group(1)
                structures.append(cur)
                cur = Structure()
            continue
        phones = extract_phones(ln)
        is_fax = ln.lower().startswith("fax")
        if phones:
            if is_fax:
                cur.fax += phones
            else:
                cur.phones += phones
            state = "phone"
            continue
        if "@" in ln or ln.lower().startswith(("www.", "http")):
            continue
        is_addr = bool(POSTCODE_RE.search(ln)) or bool(ADDRESS_START_RE.match(ln))
        if is_addr and state in ("name", "address") and cur.name:
            cur.address = f"{cur.address}, {ln}" if cur.address else ln
            state = "address"
            continue
        # Plain text: new structure if the current one is complete.
        if state in ("address", "phone"):
            structures.append(cur)
            cur = Structure()
            state = "name"
        cur.name = f"{cur.name} {ln}".strip() if cur.name else ln
    if cur.name or cur.phones:
        structures.append(cur)
    if code:
        structures = [s for s in structures if not s.sector or s.sector == code]
    # Fix "NAME -\nREST" line breaks: "CMP ACHÈRES - CHI POISSY –" style
    # names are kept as is; only collapse double spaces.
    for s in structures:
        s.name = re.sub(r"\s+", " ", s.name)
    return " ".join(attachment_parts), structures


def parse_sector(scan: HeadingScan, code: str, hint_page: int | None) -> SectorInfo | None:
    """
    Locate and parse the block of one sector.

    Sub-sectors that have no heading of their own (the index of the 95 lists
    "Argenteuil 95G05-A" but the guide only describes "Secteur 95G05") fall
    back to the block of their base code, with `own_block` set to False.

    Parameters
    ----------
    scan : HeadingScan
        Output of `scan_headings` for the guide.
    code : str
        Sector code ("75G04", "93I01"...).
    hint_page : int | None
        Expected physical page (from the index printed page and the footer
        offset).

    Returns
    -------
    SectorInfo | None
        Parsed info, None if no heading lists this code.
    """
    found = find_block(scan, code, hint_page)
    lookup = code
    if found is None and "-" in code:
        lookup = code.split("-")[0]
        found = find_block(scan, lookup, hint_page)
    if found is None:
        return None
    pno, lines, heading = found
    block: list[str] = []
    for ln in lines[heading.body_start :]:
        if STOP_RE.match(ln) or (HEADING_RE.match(ln) and not is_owner_tag(ln, heading)):
            break
        block.append(ln)
    attachment, structures = parse_block(block, code=lookup)
    return SectorInfo(
        code=code,
        pdf_page=pno,
        attachment=attachment,
        structures=structures,
        shared_with=[c for c in heading.codes if c != lookup],
        own_block=heading.sectorised and lookup == code,
    )
