"""
Parse the sector pages of the Psycom guides: for each sector code, find the
"SOINS SECTORISÉS / Secteur 75G04" block and extract its structures (CMP, HJ,
CATTP, hospitalisation...) with address, phone and fax numbers, emails and
descriptive notes.

We rely on the PDF content stream order (`page.get_text("dict")` without
sorting): in these InDesign exports it follows the logical reading flow of
each column, e.g.::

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

Text alone is ambiguous ("6e étage" or "Site Henri Ey" look like structure
names, "2 - 18 ans" looks like a street number), so every line also carries
the font style of its text (see `style_kind`). All the guides share the same
typographic conventions:

- structure names are colored and extra bold ("CMP Rochefort"),
- descriptions are italic ("Troubles aigus, subaigus", "2 - 18 ans"),
- addresses, phones, emails and in-block sector tags ("Secteur 75G19") are in
  a regular or light font,
- headings, attachments ("Rattaché au ...") and site names are bold.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import fitz

# A French phone number, with optional separators: "01 45 65 64 00",
# "01.45.65.64.00", "0145656400".
# The guides separate digit pairs with spaces, dots, no-break spaces, and in
# recent guides thin spaces (U+2009) or narrow no-break spaces (U+202F).
SEP = r"[ .   ]"
# Toll-free numbers are printed in 4-3-3 groups: "0800 971 721" (93 guide
# p82), "Tel public : 0800 835 790" (92 guide p25).
PHONE_RE = re.compile(rf"(?<!\d)(?:0\d(?:{SEP}?\d{{2}}){{4}}|08\d\d{SEP}?\d{{3}}{SEP}?\d{{3}})(?!\d)")
# After a full number the guides sometimes list siblings by their last digits:
# "01 46 74 31 09 / 31 11 / 31 12" or "01 41 44 38 87/38 88".
PHONE_SUFFIX_RE = re.compile(rf"^{SEP}*[/-]{SEP}*((?:\d{{2}}{SEP}?){{1,4}})(?!\d)")
# "01 45 65 64 00 fax 01 45 65 64 01", "fax : 01 69 25 43 88": everything
# after the label is a fax number.
FAX_RE = re.compile(r"\bfax\b\s*:?", re.IGNORECASE)
# The SAMU is listed with its short number alone on a bold line ("SAMU" /
# "15", 77, 78, 91 and 95 guides). Bare numbers on regular lines are index
# references and page numbers, hence the bold-only rule in parse_block.
SHORT_PHONES = {"15"}
# A structure name carrying its own acronym: in parentheses ("(CPOA)",
# "(CUMP 91)"), opening the name ("SAU Hôpital Armand Trousseau") or closing
# it ("Centre d'accueil et de crise CAC"). Site names have none, or only
# inside ("Siège social du CROUS de Paris"), which parse_block uses to tell a
# site from the next structure after a description.
OWN_ACRONYM_RE = re.compile(r"\([A-Z]{2,}[A-Z0-9 ]*\)|^[A-Z]{3,}\b|\b[A-Z]{3,}$")
# A line ending with a function word wraps a phrase onto the next line:
# "Centre hospitalier Intercommunal de" / "Villeneuve-Saint-Georges".
MID_PHRASE_RE = re.compile(r"(?:^|\s)(?:de|du|des|d’|d'|la|le|les|l’|l'|et|à|au|aux|en|sur)$", re.IGNORECASE)

POSTCODE_RE = re.compile(r"\b(7[5789]|9[1-5])\d{3}\b")
# "31-33, rue Henri Rochefort" is an address, but "2 - 18 ans" is an age range
# (see `AGE_RE`), hence the comma or space required after "\d+-\d+".
ADDRESS_START_RE = re.compile(
    r"^(\d+[\s,]|\d+\s?(bis|ter|[A-D])\b|\d+-\d+[\s,]|(rue|avenue|av\.|bd|boulevard|place|allée|chemin|"
    r"route|quai|square|impasse|cours|esplanade|parvis|villa|cité|résidence|rond-point|"
    r"promenade|passage|sentier|mail)\b)",
    re.IGNORECASE,
)
# Age ranges of child structures ("2 - 18 ans", "0 à 3 ans"): a note, never an
# address.
AGE_RE = re.compile(r"\d+\s*ans\b", re.IGNORECASE)
# Opening hours ("24 heures sur 24, 7 jours sur 7", "8 h 30-18 h 30"): a note,
# never an address, although they start with a number like "13, rue ...".
HOURS_RE = re.compile(r"^\d+\s*(h|heures?|jours?)\b", re.IGNORECASE)
# Location inside a site ("6e étage", "Bâtiment Jean Delay"): part of the
# address, never a structure name.
FLOOR_RE = re.compile(
    r"^(\d+\s*(er|re|e|ème|ème)\s+étage|rez-de-|bâtiment|bat\.|pavillon|niveau|aile|escalier)",
    re.IGNORECASE,
)
# "mail 92g01-thoretton@eps-" (92 guide) or a plain "x@y.fr" line. Some
# guides have a broken "@" glyph extracted as "ʧ".
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*")
# "Site Henri Ey", "Site Sainte-Anne": a hospital site, written like a name.
SITE_RE = re.compile(r"^Site\s+\S")
# Second half of an email cut at a hyphen or a dot: "rogerprevot.fr".
EMAIL_TAIL_RE = re.compile(r"^[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}$")
# Section titles that end a sector block. Case-sensitive on purpose: titles
# are always upper case, while structure names can contain the same words in
# lower case ("CAC Unité d'accueil thérapeutique" / "intersectorielle").
# Running page header of the guides ("Offre de soins, d'accompagnements et
# d'entraide classée par zone de proximité · Adultes (18 ans et +)"). It is
# stored at the end of the content stream of some pages, so without this filter
# it is glued to the last structure of the page as a name.
RUNNING_HEADER_RE = re.compile(r"^Offre de soins, d.accompagnements et d.entraide")
# Page number, which is the last line of the content stream.
PAGE_NUMBER_RE = re.compile(r"^\d{1,3}$")
# Announcement box ("Projet 2023 / Ouverture d'une structure de soins située
# ... / Cette structure accueillera ..."), printed in the structure name style
# inside a sector block (93I03). Its lines would otherwise make one long
# structure name. The box is dropped from its title to the first larger
# vertical gap (see `page_lines`).
ANNOUNCE_RE = re.compile(r"^Projet \d{4}$")
# Section headers that end a sector block (see `is_section_end`).
STOP_RE = re.compile(
    r"^(INTERSECTORIEL|STRUCTURES\b|SOINS ET ACCOMPAGNEMENTS|NON SECTORIS|OFFRE D|"
    r"SOINS SECTORIS|URGENCES?\b|POUR EN SAVOIR)"
)


# Page titles: "OFFRE DE SOINS ET D’ACCOMPAGNEMENTS CLASSÉE PAR ZONE DE
# PROXIMITÉ • 0-18 ANS", "... CLASSÉE PAR CATÉGORIE • 18 ANS ET +", and the
# 92 variant "OFFRE DE SOINS, D’ACCOMPAGNEMENTS ET D’ENTRAIDE, CLASSÉE PAR
# ZONE DE PROXIMITÉ" (styled like a structure name there).
TITLE_RE = re.compile(r"class[ée]e par (zone|cat[ée]gorie)", re.IGNORECASE)

# Introduction sentences styled like names on the emergency pages: "Certains
# services sont implantés dans les hôpitaux généraux ; ... (Carte 4)",
# "D’autres services font partie de l’offre de soins ...", and the 92 legend
# "Sur fond vert : les structures de soins sectorisées." (or "Sur fond rose"
# on the child pages). Dropped up to the line that ends the sentence (see
# `furniture_length`).
PROSE_RE = re.compile(r"^(Certains services|D.autres services|Sur fond)")

# Legend lines of the 94 guide, one per line under a bold "Légende" or all
# on one "Légende : En vert ... / En bleu ..." line: "En vert
# les structures sectorisées", "Légende : En rouge les structures
# sectorisées" (child pages).
LEGEND_RE = re.compile(r"^(Légende\s*:\s*)?En (vert|bleu|rose|orange|rouge) les structures")

# Resource footer of the zone pages, wrapped on lines starting in lower
# case or with "www.": "Coordonnées des professionnels de santé exerçant" /
# "en libéral dans la commune : ameli-direct.ameli.fr" (92, 94),
# "Professionnels de santé exerçant en libéral : ameli-direct.ameli.fr •
# Ressources en addictologie : www.addictaide.fr –" / "www.drogues-infos-
# service.fr • Ressources pour l’autisme : ..." (75, 77, 78, 91, 93, 95),
# "Ressources en addictologie : www.addictaide.fr - ..." (94).
RESOURCE_RE = re.compile(r"^(Coordonnées des professionnels de santé|Professionnels de santé exerçant|Ressources en addictologie)")
# Box of the "adolescents et jeunes adultes" pages of the 75 guide (p82,
# p86, p100), in the body style of structure data: "Cette partie recense
# uniquement les dispositifs ..." / ... / "dans les structures « enfants »
# ou « adultes » recensées dans ce guide." It used to end the notes of the
# structure printed before it (BAPU Luxembourg).
SCOPE_BOX_RE = re.compile(r"^Cette partie recense uniquement")
# The box is at most this many lines long; past that the end was not found
# and only its first line is skipped.
SCOPE_BOX_LINES = 6


def furniture_length(lines: list[Line], i: int) -> int:
    """
    Number of lines of page furniture (legend, introduction sentence or
    resource footer) starting at `lines[i]`, 0 when `lines[i]` is a regular
    line.

    Used by unit_parser on every page and by `block_lines` at the top of the
    page a sector block continues on, so that "Sur fond vert : les
    structures de soins sectorisées." or "Légende : En vert les structures
    sectorisées / ..." (both styled like structure names) are not read as
    the name of the next structure.

    Parameters
    ----------
    lines : list[Line]
        Page lines from `page_lines`.
    i : int
        Index of the line to look at.

    Returns
    -------
    int
        How many lines to skip.

    Examples
    --------
    >>> page = [Line("Sur fond vert : les structures", kind="name"),
    ...         Line("de soins sectorisées.", kind="name"),
    ...         Line("CMP Centre Jean Wier", kind="name")]
    >>> [furniture_length(page, i) for i in range(3)]
    [2, 0, 0]
    >>> furniture_length([Line("Légende", kind="strong")], 0)
    1
    >>> box = [Line("Cette partie recense uniquement les dispositifs", kind="body"),
    ...        Line("spécialement dédiés aux adolescents et jeunes adultes.", kind="body"),
    ...        Line("recensées dans ce guide.", kind="body"),
    ...        Line("01 43 29 65 72", kind="body")]
    >>> furniture_length(box, 0)
    3
    """
    ln = lines[i]
    if ln.kind == "name" and PROSE_RE.match(ln):
        # The sentence runs on lines of the same style up to its final
        # "." or ")".
        j = i
        while j < len(lines) and lines[j].kind == ln.kind:
            j += 1
            if lines[j - 1].rstrip().endswith((".", ")")):
                break
        return j - i
    if LEGEND_RE.match(ln) or (ln.kind == "strong" and ln.strip() == "Légende"):
        return 1
    if SCOPE_BOX_RE.match(ln):
        box = lines[i : i + SCOPE_BOX_LINES]
        ends = [k for k, x in enumerate(box) if x.style == ln.style and x.rstrip().endswith("ce guide.")]
        return ends[0] + 1 if ends else 1
    if RESOURCE_RE.match(ln):
        j = i + 1
        while j < len(lines) and lines[j].kind == ln.kind and (lines[j][:1].islower() or lines[j].startswith("www.")):
            j += 1
        return j - i
    return 0


def is_section_end(line: Line) -> bool:
    """
    Whether a line is a section header that ends the current sector block.

    Section headers ("INTERSECTORIEL", "URGENCES"...) are bold. A colored
    structure name can start with the same word, e.g. "URGENCES
    PSYCHIATRIQUES - CENTRE HOSPITALIER D'ARGENTEUIL" inside the 95I01
    block: it used to end the block, dropping that structure and the next
    ones.

    Parameters
    ----------
    line : Line
        Styled line.

    Returns
    -------
    bool
        True for a section header.
    """
    return line.kind != "name" and bool(STOP_RE.match(line))


# White text is printed on a coloured background: sector tags and phones in
# coloured boxes, but also labels that are not part of any description (map
# labels "Bobigny" / "Bondy", the commune "NEUILLY-SUR-MARNE" above a tag, page
# furniture, cross-reference banners). See `parse_block`.
WHITE = 0xFFFFFF


class Line(str):
    """
    A page text line that also knows the font style of its text.

    Subclassing `str` keeps every regex and string method working on lines,
    while the parser can still ask `line.kind`.

    Attributes
    ----------
    kind : str
        "name", "note", "body" or "strong", see `style_kind`.
    style : tuple[str, int]
        Raw (font name, color) of the line, used to group continuation lines
        written in the very same style (attachment on two lines).
    """

    kind: str
    style: tuple[str, int]

    def __new__(cls, text: str, kind: str = "body", style: tuple[str, int] = ("", 0)) -> "Line":
        obj = super().__new__(cls, text)
        obj.kind = kind
        obj.style = style
        return obj


def style_kind(font: str, color: int) -> str:
    """
    Classify a font style into the role it plays in the guides.

    Examples of fonts found in the guides: "HelveticaNeueLTStd-LtIt" (note),
    "HelveticaNeueLTPro-Lt" or "Helvetica-Regular" (body),
    "HelveticaNeueLTPro-Md" in color (name), "HelveticaNeueLTPro-Bd" or
    black "HelveticaNeueLTPro-Md" (strong: attachments, site names).

    Parameters
    ----------
    font : str
        PDF font name of the span.
    color : int
        sRGB color of the span as an integer (0 is black).

    Returns
    -------
    str
        "note" for italic descriptions, "body" for regular text (addresses,
        phones, in-block sector tags), "name" for colored structure names and
        "strong" for any other bold text (headings, attachments, site names,
        sub-unit names).
    """
    if "Italic" in font or font.endswith("It"):
        return "note"
    if "Regular" in font or font.endswith("-Lt") or "Light" in font:
        return "body"
    if color not in (0, WHITE) and ("ExtraBold" in font or font.endswith("-Md")):
        return "name"
    return "strong"


def words_of(text: str) -> set[str]:
    """
    Lower case words of a text, split at anything that is not a letter.

    Examples
    --------
    >>> sorted(words_of("Unité d'hospitalisation de jour"))
    ['d', 'de', 'hospitalisation', 'jour', 'unité']
    """
    return set(re.findall(r"[^\W\d_]+", text.lower()))


def join_lines(parts: list[str], sep: str = " ", vocabulary: set[str] = frozenset()) -> str:
    """
    Join wrapped text lines with `sep`, except after a hyphenated line end.

    A hyphen at a line end is usually part of the text ("Villeneuve-" +
    "la-Garenne", "médico-" + "psychologique") and is kept. It is a
    typographic cut when the two halves glued together make a word of
    `vocabulary` (the words printed around, see parse_block): the 92 guide
    p38 cuts "EPS Erasme - Unité d'hospitali-" + "sation de psychiatrie
    générale", and the same block prints "Unité d'hospitalisation" whole.
    Then the hyphen is dropped. A word of the text that is never printed
    whole nearby cannot be told from a compound and keeps its hyphen.

    Examples
    --------
    >>> join_lines(["Patients avec des troubles", "pharmaco résistants"])
    'Patients avec des troubles pharmaco résistants'
    >>> join_lines(["Villeneuve-", "la-Garenne"])
    'Villeneuve-la-Garenne'
    >>> join_lines(["41 rue de Saint Denis", "92100 BOULOGNE-", "BILLANCOURT"], sep=", ")
    '41 rue de Saint Denis, 92100 BOULOGNE-BILLANCOURT'
    >>> join_lines(["Unité d'hospitali-", "sation"], vocabulary={"hospitalisation"})
    "Unité d'hospitalisation"
    >>> join_lines(["Centre médico-", "psychologique"], vocabulary={"hospitalisation"})
    'Centre médico-psychologique'

    Parameters
    ----------
    parts : list[str]
        Lines.
    sep : str
        Separator between lines that do not end with a hyphen: " " for
        wrapped text, ", " for address lines.
    vocabulary : set[str], optional
        Lower case words (see `words_of`) that a word cut by a line end
        hyphen may be. Empty: every hyphen is kept.

    Returns
    -------
    str
        Joined text with whitespace collapsed.
    """
    out = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if not out:
            out = p
        elif out.endswith("-") and not out.endswith(" -"):
            # Last letters before the hyphen and first letters after it:
            # "hospitali" and "sation".
            head = re.search(r"([^\W\d_]*)-$", out).group(1)
            tail = re.match(r"[^\W\d_]*", p).group(0)
            if head and tail[:1].islower() and (head + tail).lower() in vocabulary:
                out = out[:-1] + p
            else:
                out += p
        else:
            out += sep + p
    return re.sub(r"\s+", " ", out)


@dataclass
class Structure:
    """
    One care structure of a sector.

    Attributes
    ----------
    name : str
        Name lines joined ("CMP", "HJ", "Unités d'hospitalisation Site Henri
        Ey", "Unités d'hospitalisation « Sarah Bernhardt » - Unité d'entrants
        ouverte").
    address_lines : list[str]
        Address lines in reading order ("15, avenue de la Porte de Choisy",
        "3e étage", "75013 Paris"). See the `address` property.
    phones : list[str]
        Normalized phone numbers ("01 45 65 64 00"), fax excluded.
    fax : list[str]
        Fax numbers when labelled as such.
    emails : list[str]
        Email addresses.
    note_lines : list[str]
        Descriptive lines ("Troubles aigus, subaigus", "2 - 18 ans"). See the
        `note` property.
    owners : list[str]
        In a block shared by several sectors, the sectors this structure
        belongs to when the guide says so ("CMP Rochefort / Secteur 75G19"),
        else empty (it belongs to every sector of the block).
    site : str
        For a unit listed under a site header, the name of that site ("CMP
        Vaugirard" under "CMP Centre Eugène Millon", whose address it
        shares), else "".
    parent : Structure | None
        Site header this structure was split from, if any. Internal: lets the
        parser drop headers that only exist to give their address to units.
    """

    name: str = ""
    address_lines: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    fax: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    note_lines: list[str] = field(default_factory=list)
    owners: list[str] = field(default_factory=list)
    site: str = ""
    parent: "Structure | None" = field(default=None, repr=False, compare=False)

    @property
    def address(self) -> str:
        """
        Address lines joined with ", ", except a city wrapped after a hyphen
        ("92100 BOULOGNE-" + "BILLANCOURT"), which is joined back.
        """
        return join_lines(self.address_lines, sep=", ")

    @property
    def note(self) -> str:
        """Note lines joined into one text."""
        return join_lines(self.note_lines)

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
    Normalize a phone number to "01 23 45 67 89", or "0800 971 721" for the
    toll-free numbers, which are always printed that way.

    Examples
    --------
    >>> normalize_phone("01.45.65.64.00")
    '01 45 65 64 00'
    >>> normalize_phone("0800971721")
    '0800 971 721'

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
    if digits.startswith("080"):
        return f"{digits[:4]} {digits[4:7]} {digits[7:]}"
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
            rest = line[pos:].lstrip(" /-   ")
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


def split_fax(line: str) -> tuple[list[str], list[str]]:
    """
    Split the numbers of a line into phones and fax numbers.

    Examples
    --------
    >>> split_fax("01 45 65 64 00 fax 01 45 65 64 01")
    (['01 45 65 64 00'], ['01 45 65 64 01'])
    >>> split_fax("fax : 01 69 25 43 88")
    ([], ['01 69 25 43 88'])

    Parameters
    ----------
    line : str
        Text line.

    Returns
    -------
    tuple[list[str], list[str]]
        Phones found before the "fax" label, numbers found after it.
    """
    m = FAX_RE.search(line)
    if not m:
        return extract_phones(line), []
    return extract_phones(line[: m.start()]), extract_phones(line[m.end() :])


def page_lines(page: fitz.Page) -> list[Line]:
    """
    Text lines of a page in content-stream order, with their style kind.

    Lines are stripped and empty lines dropped. The BEL character (\\x07)
    that prefixes some InDesign paragraphs is removed as well. The style of a
    line is the one of its longest non-blank span, so that a bold "Secteur
    75G14 :" label does not hide the regular phone that follows... and a
    stray bullet does not decide the style of a whole line.

    The running page header and the trailing page number are dropped (see
    `RUNNING_HEADER_RE` and `PAGE_NUMBER_RE`), and so are announcement boxes
    (`ANNOUNCE_RE`): from their title down to the first vertical gap larger
    than 1.6 line heights, the gap that separates the box from the next
    structure. In 93I03 the box lines are 10 pt apart and the next "CMP"
    comes 20 pt below the last box line.

    Parameters
    ----------
    page : fitz.Page
        Page to read.

    Returns
    -------
    list[Line]
        Lines.
    """
    out: list[Line] = []
    # Top y of the last line of the announcement box being skipped, None
    # outside a box.
    box_y: float | None = None
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):  # image blocks have no "lines"
            text = "".join(s["text"] for s in line["spans"]).replace("\x07", "").strip()
            if not text:
                continue
            spans = [s for s in line["spans"] if s["text"].strip()]
            main = max(spans, key=lambda s: len(s["text"].strip()))
            style = (main["font"], main["color"])
            if RUNNING_HEADER_RE.match(text):
                continue
            y = line["bbox"][1]
            if box_y is not None and 0 <= y - box_y <= 1.6 * main["size"]:
                box_y = y
                continue
            box_y = y if ANNOUNCE_RE.match(text) else None
            if box_y is not None:
                continue
            out.append(Line(text, kind=style_kind(*style), style=style))
    if out and PAGE_NUMBER_RE.match(out[-1]):
        out.pop()
    return out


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


def is_address(line: str) -> bool:
    """
    Tell whether a line looks like a street address or a postcode line.

    Parameters
    ----------
    line : str
        Text line.

    Returns
    -------
    bool
        True for "31-33, rue Henri Rochefort" or "75017 Paris", False for an
        age range like "2 - 18 ans", opening hours like "24 heures sur 24"
        or a phone line ("01 41 32 24 20" starts with a number too).

    Examples
    --------
    >>> is_address("13, rue du Sahel"), is_address("24 heures sur 24, 7 jours sur 7")
    (True, False)
    >>> is_address("01 41 32 24 20")
    False
    """
    if AGE_RE.search(line) or HOURS_RE.match(line) or PHONE_RE.match(line):
        return False
    return bool(POSTCODE_RE.search(line)) or bool(ADDRESS_START_RE.match(line))


def set_floor(address_lines: list[str], floor: str) -> list[str]:
    """
    Put a floor into a site address, replacing the floor of the site.

    Example: the site "15, avenue de la Porte de Choisy / 1er étage / 75013
    Paris" has a unit "Secteur 75G19 / 3e étage", whose address must read
    "15, avenue de la Porte de Choisy, 3e étage, 75013 Paris".

    Parameters
    ----------
    address_lines : list[str]
        Address lines of the site.
    floor : str
        Floor or building line of the unit.

    Returns
    -------
    list[str]
        New address lines: the floor goes before the postcode line.
    """
    out = [a for a in address_lines if not FLOOR_RE.match(a)]
    at = next((i for i, a in enumerate(out) if POSTCODE_RE.search(a)), len(out))
    return out[:at] + [floor] + out[at:]


def extract_email(lines: list[str], i: int) -> tuple[str, int]:
    """
    Read the email address starting at line `i`, joining a wrapped one.

    Examples of wrapped emails: "mail 92g01-thoretton@eps-" / "rogerprevot.fr"
    gives "92g01-thoretton@eps-rogerprevot.fr" (the hyphen is part of the
    domain, the break comes after it).

    Parameters
    ----------
    lines : list[str]
        Block lines.
    i : int
        Index of the line holding the "@" (or its broken "ʧ" glyph).

    Returns
    -------
    tuple[str, int]
        The email ("" if none could be read) and the number of lines used.
    """
    text = lines[i].replace("ʧ", "@")
    m = EMAIL_RE.search(text)
    if not m:
        return "", 1
    email = m.group(0)
    nxt = lines[i + 1] if i + 1 < len(lines) else ""
    # The address continues on the next line when it stops right after a
    # hyphen or a dot, or has no dot after the "@" yet ("x@eps-").
    cut = email.endswith(("-", ".")) or "." not in email.split("@")[1]
    if cut and EMAIL_TAIL_RE.match(nxt):
        return email + nxt, 2
    return email.rstrip("."), 1


def is_url_piece(line: str, continues: bool = False) -> bool:
    """
    Tell whether a line is a website or a piece of a wrapped one.

    Websites are not kept, but their wrapped tails used to end up in the
    notes: "www.eu-asso.fr/cmpp-camille-claudel-" / "et-jacques-prevert/" (93
    guide p34), "adef-residences.com/etablissement/" /
    "residence-handicap/la-maison-du-" / "pommier-pourpre/" (p118), or a
    website without "www." ("esatmetierstl.com/", p132). A piece is a single
    lower case token with a slash: addresses, names and notes have spaces or
    start in upper case or with a digit ("64/66, rue Robespierre").

    A website wrapped after a hyphen can go on with pieces without a slash:
    "www.sauvegarde93.fr/etap-ado-" / "service-accueil-ecoute-adolescents-"
    / "difficulte" (93 guide p82). These are only pieces when the caller
    says the line before was an unfinished website (`continues`): on its
    own a lower case token can be the wrapped end of a city ("Villeneuve-"
    / "la-Garenne").

    Parameters
    ----------
    line : str
        One line of a sector block.
    continues : bool
        Whether the line before was a website piece ending with "-" or "/".

    Returns
    -------
    bool
        True when the line is (part of) a website.

    Examples
    --------
    >>> [is_url_piece(x) for x in ["www.psycom.org", "marsoulan/", "64/66, rue Robespierre", "et/ou des proches"]]
    [True, True, False, False]
    >>> [is_url_piece("difficulte", continues=c) for c in (False, True)]
    [False, True]
    """
    text = line.strip()
    if text.lower().startswith(("www.", "http")):
        return True
    return " " not in text and "@" not in text and ("/" in text or continues) and text[:1].islower()


def merge_sub_sector_units(structures: list[Structure]) -> list[Structure]:
    """
    Merge the per-sub-sector units of one site that a merged sector keeps.

    The Paris guide p167 lists one site with a floor and a phone per sector:
    "Unités d'hospitalisation / Site Henri Ey / Secteur 75G19 / 3e étage /
    01 69 25 44 00 / Secteur 75G20 / 4e étage / 01 69 25 44 11 / Secteur
    75G21 / 5e étage / 01 69 25 44 21". parse_block makes one unit per tag,
    so the card of the merged sector 75G20-21 (both tags overlap its code)
    showed two "Unités d'hospitalisation" that only differed by their floor:
    the tag saying which sub-sector each one serves was lost, and users read
    them as duplicates. They become one structure whose note says which
    floor and phone serve which sub-sector:

        name  "Unités d'hospitalisation"
        addr  "Site Henri Ey, 15, avenue de la Porte de Choisy, 75013 Paris"
        p     ["01 69 25 44 11", "01 69 25 44 21"]
        note  "Secteur 75G20 : 4e étage, 01 69 25 44 11 ; Secteur 75G21 :
               5e étage, 01 69 25 44 21"

    Only units of the same site (same `parent`) with owner tags are merged,
    and only when their addresses agree once the floors are removed: a site
    whose units sit in different streets keeps them apart.

    Parameters
    ----------
    structures : list[Structure]
        Structures of a block, already filtered to one sector code.

    Returns
    -------
    list[Structure]
        Same list, each group of units replaced by one structure at the
        place of its first unit.
    """

    def street(s: Structure) -> tuple[str, ...]:
        """Address lines without the floor or building lines."""
        return tuple(a for a in s.address_lines if not FLOOR_RE.match(a))

    groups: dict[tuple, list[Structure]] = {}
    for s in structures:
        if s.parent is not None and s.owners:
            groups.setdefault((id(s.parent), street(s)), []).append(s)
    out: list[Structure] = []
    for s in structures:
        group = groups.get((id(s.parent), street(s))) if s.parent is not None and s.owners else None
        if group is None or len(group) < 2:
            out.append(s)
            continue
        if s is not group[0]:
            continue
        labels = []
        for u in group:
            floors = [a for a in u.address_lines if FLOOR_RE.match(a)]
            labels.append(f"Secteur {', '.join(u.owners)} : {', '.join([*floors, ' / '.join(u.phones)])}")
        merged = Structure(
            name=s.name,
            address_lines=list(street(s)),
            note_lines=[" ; ".join(labels)],
            owners=sorted({c for u in group for c in u.owners}),
            site=s.site,
            parent=s.parent,
        )
        for u in group:
            for attr in ("phones", "fax", "emails", "note_lines"):
                target = getattr(merged, attr)
                target += [v for v in getattr(u, attr) if v not in target]
        out.append(merged)
    return out


def parse_block(lines: list[str], code: str = "") -> tuple[str, list[Structure]]:
    """
    Turn the lines of a sector block into structures.

    A structure is: one or more name lines (colored bold), optional italic
    note lines, address lines, then phone, fax and email lines. Around that
    simple shape the guides have a few recurring layouts, all handled here:

    - Owner tags ("Secteur 75G19", "Secteurs 94G01 / 94G02") after a name
      give the sectors owning that structure; before a name, the sectors of
      every following structure.
    - A site header followed by units: "Site Henri Ey / address / Secteur
      75G19 / 3e étage / phone / Secteur 75G20 / 4e étage / phone", or
      "CMP Centre Eugène Millon / address / CMP Vaugirard / Secteur 75G14 :
      phone", or "Unités Sarah Bernhardt / - Unité d'entrants ouverte /
      address / phone". Each unit becomes a structure that copies the site
      address, and the header is dropped when it has no phone of its own.
    - After a phone, a new street address is a second site of the same
      structure, and a parenthesized text ("(déménagement prévu en 2019 :
      ...)") is a note.

    Parameters
    ----------
    lines : list[str]
        Lines after the "Secteur XXX" heading, up to the next stop line.
        `Line` objects; plain strings are read as "body" lines.
    code : str, optional
        Sector code. In shared blocks, structures owned by other sectors
        only are dropped.

    Returns
    -------
    tuple[str, list[Structure]]
        The "Rattaché à ..." attachment text and the structures.
    """
    lines = [ln if isinstance(ln, Line) else Line(ln) for ln in lines]
    n = len(lines)
    # Words printed in the block, to tell a word cut at a line end from a
    # compound word (see join_lines).
    vocabulary = words_of(" ".join(lines))
    i = 0

    # "Rattaché au GHU Paris psychiatrie" + "& neurosciences", or "Rattaché au
    # Centre hospitalier" + "les Murets": continuation lines share the exact
    # style of the first line. The 92 guide then lists the communes of the
    # sector in another font ("Gennevilliers", "Villeneuve-"), skipped below.
    attachment_parts: list[str] = []
    if i < n and lines[i].lower().startswith("rattach"):
        attachment_parts.append(lines[i])
        i += 1
        while (
            i < n
            and lines[i].style == lines[i - 1].style
            and lines[i].kind != "name"
            and not (TAG_RE.match(lines[i]) or extract_phones(lines[i]) or is_address(lines[i]))
        ):
            attachment_parts.append(lines[i])
            i += 1

    structures: list[Structure] = []
    cur: Structure | None = None
    # Last structure opened by a name line: the site whose name and address
    # units copy.
    base: Structure | None = None
    # name -> address -> phone. "name": reading the name and notes,
    # "address": reading address lines, "phone": numbers/emails seen.
    state = "name"
    # Index of the line that would go on with a website wrapped after "-"
    # or "/", see is_url_piece.
    url_next = -1
    # Owners announced before any name ("Secteurs 94G01 / ... / 94G05" then
    # "Équipe Mobile ..."): they apply to every following structure.
    block_owners: list[str] = []
    in_paren = False

    def start(name: str, *, parent: Structure | None = None, site: str = "", address: list[str] | None = None) -> Structure:
        """Open a new structure and make it current."""
        nonlocal cur, state
        cur = Structure(
            name=name,
            address_lines=list(address or []),
            owners=list(block_owners),
            site=site,
            parent=parent,
        )
        structures.append(cur)
        state = "address" if address else "name"
        return cur

    def unit(*, name: str = "", site: str = "", owners: list[str] | None = None) -> None:
        """Open a unit of the current site `base`, copying its address."""
        start(name or base.name, parent=base, site=site, address=base.address_lines)
        if owners:
            cur.owners = owners

    def read_tag(j: int) -> tuple[list[str], int]:
        """
        Codes of the tag at line j and the number of lines it spans.

        A codes-only line continues the tag when a separator joins the two
        ("Secteurs 94G01 / 94G02 / 94G03 / 94G04" + "/ 94G05") or when it
        has the same style as the tag ("Secteurs 77G01 77G02 77G03 77G04" +
        "77G05 77G06 77G07", 77 guide). The 77 continuations used to land in
        the address of the structure before the tag.
        """
        codes = tag_codes(lines[j])
        used = 1
        while j + used < n and TAG_CONTINUATION_RE.match(lines[j + used]) and (
            lines[j + used - 1].rstrip().endswith((",", "/"))
            or lines[j + used].startswith(("/", ",", "et "))
            or (lines[j].style[0] != "" and lines[j + used].style == lines[j].style)
        ):
            codes += tag_codes(lines[j + used])
            used += 1
        return codes, used

    while i < n:
        ln = lines[i]
        nxt = lines[i + 1] if i + 1 < n else Line("")

        # Before the first name, only tags matter: the 92 commune lists and
        # other preamble lines are not structures.
        if cur is None and ln.kind != "name":
            if TAG_RE.match(ln):
                block_owners, used = read_tag(i)
                i += used
                continue
            if not (extract_phones(ln) or is_address(ln)):
                i += 1
                continue
            # A structure without a styled name (unknown layout): keep its
            # data rather than losing phones.
            start("")

        if in_paren:
            cur.note_lines.append(ln)
            in_paren = ")" not in ln
            i += 1
            continue

        # Emails: "x@y.fr", "mail x@y.fr", possibly wrapped on two lines.
        if "@" in ln or "ʧ" in ln:
            email, used = extract_email(lines, i)
            if email and cur is not None and email not in cur.emails:
                cur.emails.append(email)
            i += used
            continue
        if is_url_piece(ln, continues=url_next == i):
            # The next line may go on with this website (see is_url_piece).
            if ln.rstrip().endswith(("-", "/")):
                url_next = i + 1
            i += 1
            continue

        # Owner tags: "Secteur 75G19", "Secteurs 94G01 / 94G02".
        if TAG_RE.match(ln):
            codes, used = read_tag(i)
            after = lines[i + used] if i + used < n else Line("")
            if state == "name" and cur is not None and cur.name and not cur.address_lines:
                cur.owners = codes
            elif after.kind == "name" or not after or base is None:
                # Introduces the next structures. Also when no named
                # structure came before (base is None): there is no site to
                # open a unit of, as on a continuation page of the 94 guide.
                block_owners = codes
            else:
                # "Site Henri Ey / address / Secteur 75G19 / 3e étage / phone":
                # a unit of the site.
                unit(owners=codes)
            i += used
            continue

        # "Secteur 75G14 : 01 45 65 61 19": a phone of one sector only.
        m = INLINE_SECTOR_RE.match(ln)
        if m:
            if state != "name" and base is not None and (cur.phones or cur is base):
                # "Site Sainte-Anne / address / Secteur 75G14 : 01 ... /
                # Secteur 75G15 : 01 ...": one unit of the site per sector.
                unit(owners=[m.group(1)])
            else:
                cur.owners = [m.group(1)]
            phones, fax = split_fax(ln[m.end() :])
            cur.phones += phones
            cur.fax += fax
            state = "phone"
            i += 1
            continue

        phones, fax = split_fax(ln)
        if not phones and ln.kind == "strong" and ln.strip() in SHORT_PHONES and cur is not None:
            phones = [ln.strip()]
        if phones or fax:
            cur.phones += [p for p in phones if p not in cur.phones]
            cur.fax += [p for p in fax if p not in cur.fax]
            state = "phone"
            i += 1
            continue

        if ln.kind == "name" and cur is not None and cur.name and state == "name" and SITE_RE.match(ln):
            # "Unités d'hospitalisation" / "Site Henri Ey": the site is where
            # the structure is, part of its address rather than of its name.
            cur.address_lines.append(ln)
            state = "address"
            i += 1
            continue
        if ln.kind == "name":
            # A name after an email is the next structure: "Équipe de
            # Liaison ... ELIAHS 13" / notes "Sur orientation du service
            # social..." / "eliahs13@asm13.org" (no address of its own) /
            # "SAFT Accueil familial thérapeutique" (75 guide p154) used to
            # make one structure. A name after notes is usually the site of
            # the same structure: "Unité de soins psycho-sociaux HJ" / notes
            # / "Institut Paris Brune" (75G17), "Consultations d'orientation
            # pédopsychiatrique (COP)" / notes / "Hôpital de la
            # Pitié-Salpêtrière" / notes / address (75 guide p29). But a
            # name with an acronym of its own is the next structure:
            # "Cellule d'urgence médico-psychologique 78 (CUMP 78)" / notes /
            # "Centre psychiatrique d'orientation et d'accueil (CPOA)" (78
            # guide p60) used to make one structure (see `OWN_ACRONYM_RE`).
            # Only the first name of a run of name lines counts: the first
            # line plus its lower case continuations ("Centre psychiatrique /
            # d'orientation et d'accueil CPOA", 93 guide p29). The run
            # "Consultations / HJ Centre jour Grain d'Aile / Équipe mobile
            # d'intervention précoce (EMIP)" after the notes of the
            # "Centre de psychopathologie périnatale (CPBB)" (75 guide p159)
            # lists services of the CPBB, which has no address of its own:
            # splitting at "(EMIP)" would drop the CPBB name. A name after
            # an italic bullet list is the next structure too: "Hospitalisation
            # à temps partiel :" / "- UTPA" / "12-16 ans" / "Hospitalisation
            # à temps complet" / "- Unité de soins ..." / "Service d'accueil
            # familial thérapeutique" (94 guide p28) used to make one name.
            new_after_notes = False
            if cur is not None and cur.note_lines and lines[i - 1].kind != "name":
                first_end = i + 1
                while (
                    first_end < n
                    and lines[first_end].kind == "name"
                    and lines[first_end][:1].islower()
                ):
                    first_end += 1
                first_name = " ".join(lines[i:first_end])
                new_after_notes = bool(OWN_ACRONYM_RE.search(first_name)) or any(
                    re.match(r"^[-–]\s+\S", x) for x in cur.note_lines
                )
            if (
                cur is None
                or state != "name"
                or cur.parent is not None
                or cur.emails
                or new_after_notes
            ):
                start(ln)
                base = cur
            elif not (len(ln.split()) >= 3 and cur.name.startswith(" ".join(ln.split()))):
                # A name line repeating the start of the name is a layout
                # slip of the guide: "Unité de pédopsychiatrie périnatale" /
                # "EPS Ville-Évrard" / "Unité de pédopsychiatrie périnatale"
                # (93 guide p39). Short lines ("CMP") are never dropped.
                cur.name = join_lines([cur.name, ln], vocabulary=vocabulary)
            i += 1
            continue

        # "- Unité d'entrants ouverte" under "Unités d'hospitalisation « Sarah
        # Bernhardt »": a named unit of that site. A bullet starting in lower
        # case right after a line ending with ":" or ";" is an item of a
        # sentence instead: "soient les circonstances :" / "- venant
        # d'elle-même ou accompagnée par des proches ;" / "- adressée par un
        # médecin, ..." under the CPOA (75 guide p30) used to make units named
        # "CPOA - adressée par ...", with the end of the sentence as their
        # address. It falls through to the note lines below. Lower case alone
        # is not enough: "Unités d'hospitalisation / address / phone / - unité
        # de suicidologie," (94 guide p85) lists real units. Italic bullets
        # are a description instead: "CAIRE 93 ... EPS Ville-Évrard" / "-
        # Favoriser le développement de" / ... / "- Participer à
        # l'homogénéisation" (93 guide p152) used to name the structure after
        # its last bullet.
        in_sentence = (
            ln[1:].strip()[:1].islower()
            and i > 0
            and lines[i - 1].rstrip().endswith((":", ";"))
        )
        if re.match(r"^[-–]\s+\S", ln) and not in_sentence and ln.kind != "note" and base is not None:
            item = ln[1:].strip()
            if MID_PHRASE_RE.search(item) and nxt[:1].islower():
                # An item wrapped after a function word: "- unité de
                # pathologies complexes et" / "résistantes." (94 guide p85),
                # whose tail ended the address.
                item = join_lines([item, nxt])
                i += 1
            # List punctuation is not part of the name ("- unité de
            # suicidologie," / ... / "résistantes.").
            unit(name=f"{base.name} - {item.rstrip(',;. ')}")
            i += 1
            continue

        # A unit named right before its phone, under a site header:
        # "CMP Centre Eugène Millon / address / CMP Vaugirard / Secteur
        # 75G14 : 01 ...", "Site des Hôpitaux de Saint-Maurice / address /
        # Unité d'hospitalisation Averroès / 01 ...", or a phone label "CMP /
        # address / Petite et jeune enfance : 2-6 ans : / 01 ...".
        if (
            base is not None
            and (state == "phone" or (state == "address" and cur is base))
            and not (is_address(ln) or FLOOR_RE.match(ln) or ln.startswith("("))
            and (INLINE_SECTOR_RE.match(nxt) or (ln.kind == "strong" and any(split_fax(nxt))))
        ):
            if ln.rstrip().endswith(":"):
                # French typography puts a no-break space before the colon.
                label = re.sub(r"[\s:]+$", "", ln)
                unit(name=f"{base.name} - {label}")
            else:
                unit(name=ln, site=base.name)
            i += 1
            continue

        # Descriptions: italic text, age ranges and bullet lists.
        if ln.startswith("•"):
            cur.note_lines.append(ln)
            i += 1
            continue
        if ln.kind == "note" or AGE_RE.search(ln):
            cur.note_lines.append(ln)
            i += 1
            continue

        if state == "phone":
            if ln.startswith("("):
                # "(déménagement prévu en 2019 :" ... "94360 Bry-sur-Marne)".
                cur.note_lines.append(ln)
                in_paren = ")" not in ln
            elif is_address(ln) and base is not None:
                # A second site of the same structure.
                start(base.name, address=[ln])
            elif FLOOR_RE.match(ln) and base is not None:
                start(base.name, parent=base, address=set_floor(base.address_lines, ln))
            elif is_address(nxt) and base is not None:
                # Site name line ("Centre hospitalier les Murets") before the
                # street address of a second site.
                start(base.name, address=[ln])
            else:
                cur.note_lines.append(ln)
            i += 1
            continue

        # state "name" or "address", a regular or bold line.
        wraps_site = bool(
            ln.kind == "strong" and MID_PHRASE_RE.search(ln) and i + 2 < n and is_address(lines[i + 2])
        )
        if is_address(ln) or FLOOR_RE.match(ln):
            if cur.parent is not None and FLOOR_RE.match(ln):
                cur.address_lines = set_floor(cur.address_lines, ln)
            else:
                cur.address_lines.append(ln)
            state = "address"
        elif state == "name" and cur.note_lines and ln[:1].islower():
            # Bold note running on a second line right before the address:
            # "Conventionnement avec" / "le secteur 75I04" / "13, rue du
            # Sahel" (75 guide p39). A site name never starts in lower case.
            cur.note_lines.append(ln)
        elif (
            state == "address"
            and ln.kind == "strong"
            and POSTCODE_RE.search(lines[i - 1])
            and getattr(nxt, "kind", "") != "strong"
        ):
            # Bold text right after the city line is a description or a
            # phone label, not part of the address: "55, boulevard Maréchal
            # Joffre - 77300 Fontainebleau" / "En journée, pavillon" /
            # "Mère-enfant" / phone (77 guide p23), "75014 Paris" /
            # "Hospitalisations complètes" / "(pavillon Benjamin Ball) :" /
            # phone (75 guide p165). The state moves to "phone" so that the
            # rest of the label ("(pavillon ...)") also goes to the notes.
            # Two bold lines in a row are a sub-unit header instead
            # ("94410 Saint-Maurice" / "Unité d'hospitalisation Louise
            # Michel" / "Porte P23", 75 guide p150), left to the unit rules.
            # Buildings printed there are regular text ("Pavillon 14 et 15")
            # and stay in the address.
            cur.note_lines.append(ln)
            state = "phone"
        elif (
            state == "address"
            or is_address(nxt)
            or FLOOR_RE.match(nxt)
            or wraps_site
        ):
            # Site or building name inside an address ("Centre hospitalier
            # les Murets" before "17 rue du Général Leclerc").
            if wraps_site and not is_address(nxt):
                # A bold site name wrapped after a function word is one
                # address line: "Centre hospitalier Intercommunal de" /
                # "Villeneuve-Saint-Georges" / "40, allée de la Source" (94
                # guide p77) put its first half in the notes, or would
                # read "... Intercommunal de, Villeneuve-Saint-Georges".
                # Regular text there is a description instead ("Dispositif
                # d'évaluation et de soins de" / "réhabilitation
                # psychosociale", 75 guide p174; "(Structure d'accueil
                # d'enfants en", 92 guide p38).
                ln = Line(join_lines([ln, nxt]), kind=ln.kind, style=ln.style)
                i += 1
            if cur.parent is not None and state == "address" and not cur.phones:
                cur.address_lines.append(ln)
            elif cur.parent is not None:
                cur.address_lines = [ln]
                state = "address"
            else:
                cur.address_lines.append(ln)
                state = "address"
        elif not cur.name:
            cur.name = ln
        else:
            cur.note_lines.append(ln)
        i += 1

    # A site header whose units carry the phones is not a structure of its
    # own ("Unités d'hospitalisation Site Henri Ey", "CMP Centre Eugène
    # Millon"): its name and address live on in its units.
    parents = {id(s.parent) for s in structures if s.parent is not None}
    structures = [
        s for s in structures if not (id(s) in parents and not (s.phones or s.fax or s.emails))
    ]
    if code:
        structures = [s for s in structures if not s.owners or codes_overlap(s.owners, [code])]
        structures = merge_sub_sector_units(structures)
    for s in structures:
        s.name = re.sub(r"\s+", " ", s.name).strip()
        # White lines are labels on a coloured background, never a
        # description: the map labels "Bobigny" / "Bondy" / ... after the CPOA
        # and the commune "NEUILLY-SUR-MARNE" above the CAC tag (93 guide p29),
        # or the banner "Pour les services d'urgences psychiatriques, se
        # reporter à la page 27..." (75 guide) used to end the notes.
        s.note_lines = [ln for ln in s.note_lines if getattr(ln, "style", ("", 0))[1] != WHITE]
    return join_lines(attachment_parts), structures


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
    are caught too. Used by unit_parser on its lists and by `block_lines` on
    sector blocks (single commune zone labels "LEVALLOIS-PERRET" and the
    "ADULTES" page tab of the 92 guide).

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
    >>> is_label(Line("BILLANCOURT", kind="body"), Line("92100 BOULOGNE-", kind="body"))
    False
    """
    if line.kind not in ("strong", "body") or TAG_CONTINUATION_RE.match(line):
        # "77G05 77G06 77G07": second line of an owner tag, see
        # sector_parser.parse_block.
        return False
    if prev is not None and prev.rstrip().endswith("-"):
        # Wrapped end of an upper case word of the 92 guide: "92100
        # BOULOGNE-" + "BILLANCOURT" is one city, never a label.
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


def block_lines(scan: HeadingScan, pno: int, lines: list[Line], heading: Heading) -> list[Line]:
    """
    Lines of a sector block, from its heading to the next section title or
    heading, continued on the next page when the page ends first.

    A long block runs over to the next page, e.g. 93I04 (93 guide p40-41):
    the content stream of p40 ends inside the block, and the stream of p41
    starts with the running title, the page number and the zone heading,
    then "CMP Enfants Tremblay-en-France" and six more 93I04 structures,
    then the next section title. A block ended by a title on its own page
    does not look at the next page.

    The top of the next page is page furniture, which must neither end the
    block nor stick to the last structure: the running title (bold on the
    93 and 77 guides, where it would match `STOP_RE`, name styled on the 92
    guide), the page number, the age group, the zone label ("ANTONY /
    BOURG-LA-REINE"), resource lines ("Ressources en addictologie : ..."),
    "Sur fond vert : ..." and "Légende : ..." lines (`furniture_length`).
    So on that page everything up to the first other structure name is
    dropped, unless a section title or heading comes first, which still
    ends the block (the structures of the new section are not ours).

    Every continuation found this way was checked against the PDFs: 92G05
    p23-24 ("EPS Roger Prévot au CASH de Nanterre", then the next section),
    92I03 p77-78, 94G03 p68-69, 94G10 p78-79, 93I04 p40-41, 77I02 p30-31...

    Parameters
    ----------
    scan : HeadingScan
        Output of `scan_headings` for the guide.
    pno : int
        Physical page of the heading.
    lines : list[Line]
        Lines of that page after the heading.
    heading : Heading
        Heading of the block.

    Returns
    -------
    list[Line]
        Block lines, without the closing title.
    """
    block: list[Line] = []
    pages = [lines] + ([scan.pages[pno]] if pno < len(scan.pages) else [])
    for k, page in enumerate(pages):
        # On the heading page every line after the heading is ours; on the
        # next page only from the first structure name on.
        started = k == 0
        i = 0
        while i < len(page):
            ln = page[i]
            # Furniture is dropped on both pages: the 92 guide stores its
            # title, page number and "Sur fond vert" legend at the end of
            # the content stream of the heading page, after the block.
            # The zone label printed at the page bottom ("NANTERRE /
            # NEUILLY-SUR-SEINE /" + "PUTEAU / SURESNES", bold upper case)
            # is furniture too here (whatever line came before it). Not in
            # `furniture_length`, because
            # unit_parser reads bold "LOGEMENT / HÉBERGEMENT" as a header.
            # Place names have no digit, unlike the wrapped end of a sector
            # tag ("Secteurs 94G01 / 94G02 / 94G03 / 94G04" + "/ 94G05"),
            # which is upper case too and must reach parse_block.
            zone_label = ln.kind == "strong" and ln.isupper() and "/" in ln and not re.search(r"\d", ln)
            skip = furniture_length(page, i) or (1 if TITLE_RE.search(ln) or zone_label else 0)
            if skip:
                i += skip
                continue
            if is_section_end(ln) or is_heading(ln, heading):
                return block
            # A single zone ("LEVALLOIS-PERRET") and the "ADULTES" page tab
            # of the 92 guide, after the data of the last structure, are
            # labels too (see `is_label`). This test comes after the section
            # end one because section titles ("OFFRE DE SOINS") look like
            # labels as well but must close the block.
            if block and not re.search(r"\d", ln) and is_label(ln, block[-1]):
                i += 1
                continue
            started = started or ln.kind == "name"
            if started:
                block.append(ln)
            i += 1
    return block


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
    block = block_lines(scan, pno, lines[heading.body_start :], heading)
    attachment, structures = parse_block(block, code=lookup)
    return SectorInfo(
        code=code,
        pdf_page=pno,
        attachment=attachment,
        structures=structures,
        shared_with=[c for c in heading.codes if c != lookup],
        own_block=heading.sectorised and lookup == code,
    )
