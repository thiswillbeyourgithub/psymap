"""
Text lines of a guide page with their font style (Line, page_lines, see
sector_parser.py for the typographic conventions), and the page furniture
that is not part of a sector block.
"""

from __future__ import annotations

import re

import fitz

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
