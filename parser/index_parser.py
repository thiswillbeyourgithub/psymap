"""
Parse the "INDEX DES RUES / DES VILLES / DES COMMUNES" tables of the Psycom
"Guide santé mentale" PDFs.

Every index row has the same tail: an adult sector code, the guide page of
that sector, a child sector code and its page, e.g.::

    Abbaye rue          6   75G03   137   75I02   37      (Paris, street + arrondissement)
    Alan Sheppard rue       93G01   117   93I01   33      (93, "RUES DE SAINT-DENIS")
    Aubervilliers           93G06   129   93I02   35      (93, commune index)

Paris also has split streets where the street name is alone on a line and the
following lines hold a house-number qualifier instead of a name::

    Abbé Groult rue
        1-49            15  75G16   163   75I07   46
    Abbé Groult rue
        51-FIN, 48-FIN  15  75G14   163   75I07   46

So rows are parsed with a small state machine that remembers the last
name-only line of the column (the "pending" name).

The output is a list of `IndexRow` with the physical PDF page the row was read
on, so the web app can link straight to it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import fitz

from pdf_layout import Word, group_lines, horizontal_words, split_columns, vertical_texts

# Sector codes: 75G03, 93I01, Paris joint sectors "75G01-02", Val-d'Oise
# sub-sector "95G05-A". Paris also uses "*A" in the child column (with a page
# number) for arrondissements served by a non-numbered child service.
CODE_RE = re.compile(r"^(\d{2}[GI]\d{2}(?:-[0-9A-Z]+)?|\*[A-Z])$")
# Footnote codes, resolved to the sector code used in the sector pages.
# Paris index footnote: "* A : Rattachement au pôle adultes 5e, 6e et 7e
# arrondissements : Secteur 75I09 Sud" (7e arrondissement child sector), whose
# block is titled "Secteur 75I09 Sud" (see sector_headings.heading_codes).
FOOTNOTE_CODES = {("75", "*A"): "75I09-Sud"}
PAGE_RE = re.compile(r"^\d{1,3}$")

# A house-number qualifier is made only of these tokens, e.g.
# "1-49", "51-FIN,", "48-FIN", "IMPAIRS", "2-46", "1", "bis" (Paris) or
# "Pairs 2 > 84 - Impairs 1 > 105", "21 - 23- 25" (Montreuil, where some ">"
# come out as "ʑ" because of a broken font). Street names that start with a
# number ("4 Septembre rue") always contain a word that is not in this
# vocabulary, so they are not mistaken for qualifiers.
QUALIFIER_TOKEN_RE = re.compile(
    r"^(?:[\d]+(?:bis|ter|quater|b|t)?(?:-(?:[\d]+(?:bis|ter|quater|b|t)?|FIN))?[,;-]?|"
    r"FIN[,;]?|IMPAIRS[,;]?|PAIRS[,;]?|IMPAIR[,;]?|PAIR[,;]?|et|à|au|-|,|&|>|ʑ|bis|ter|quater|N°|n°)$",
    re.IGNORECASE,
)

# Header words that mark the label column of an index table.
LABEL_HEADERS = {"Nom", "villes"}


@dataclass
class IndexRow:
    """
    One assignment row of an index.

    Attributes
    ----------
    dept : str
        Department number ("75", "93"...).
    kind : str
        "street" or "commune".
    label : str
        Street name as written in the guide ("Abbé Groult rue") or commune
        name ("Saint-Denis (sud)").
    commune : str
        For streets: the commune the street index belongs to ("Saint-Denis",
        or "Paris 15e"). For communes: same as `label`.
    qualifier : str
        House-number qualifier for split streets ("1-49", "IMPAIRS"...),
        empty when the whole street is in the sector.
    arrondissement : int | None
        Paris arrondissement (1-20) for Paris streets.
    adult : str | None
        Adult sector code (e.g. "75G16").
    adult_page : int | None
        Printed guide page of the adult sector as written in the index
        (0 or missing in a few guides).
    child : str | None
        Child/adolescent sector code (e.g. "75I07").
    child_page : int | None
        Printed guide page of the child sector.
    pdf_page : int
        1-based physical PDF page where this row was read.
    raw : str
        The raw text of the row, for debugging and tests.
    """

    dept: str
    kind: str
    label: str
    commune: str
    qualifier: str = ""
    arrondissement: int | None = None
    adult: str | None = None
    adult_page: int | None = None
    child: str | None = None
    child_page: int | None = None
    pdf_page: int = 0
    raw: str = field(default="", repr=False)


def is_qualifier(tokens: list[str]) -> bool:
    """
    Tell whether label tokens are a house-number qualifier rather than a name.

    Parameters
    ----------
    tokens : list[str]
        Label tokens (arrondissement already removed).

    Returns
    -------
    bool
        True for things like ["51-FIN,", "48-FIN"] or ["IMPAIRS"].
    """
    if not tokens:
        return False
    return all(QUALIFIER_TOKEN_RE.match(t) for t in tokens)


def merge_star_codes(tokens: list[str]) -> list[str]:
    """
    Join the Paris "*" footnote marker with its letter ("*", "A" -> "*A").

    PyMuPDF returns them as two words because they use different fonts.

    Parameters
    ----------
    tokens : list[str]
        Row tokens.

    Returns
    -------
    list[str]
        Tokens with "*A"-style codes merged.
    """
    out: list[str] = []
    for t in tokens:
        if out and out[-1] == "*" and re.fullmatch(r"[A-Z]", t):
            out[-1] = "*" + t
        else:
            out.append(t)
    return out


def split_row(tokens: list[str]) -> tuple[list[str], list[tuple[str, int | None]]]:
    """
    Split a row into its label tokens and its (code, page) pairs.

    Parameters
    ----------
    tokens : list[str]
        All tokens of the row, left to right.

    Returns
    -------
    tuple[list[str], list[tuple[str, int | None]]]
        Label tokens (everything before the first sector code) and the list
        of codes with the page number that follows each of them (None if
        absent). Codes list is empty for name-only lines.
    """
    first = next((i for i, t in enumerate(tokens) if CODE_RE.match(t)), None)
    if first is None:
        return tokens, []
    pairs: list[tuple[str, int | None]] = []
    for t in tokens[first:]:
        if CODE_RE.match(t):
            pairs.append((t, None))
        elif PAGE_RE.match(t) and pairs and pairs[-1][1] is None:
            pairs[-1] = (pairs[-1][0], int(t))
    return tokens[:first], pairs


def index_columns(words: list[Word]) -> tuple[list[float], float] | None:
    """
    Detect whether a page is an index table and find its columns.

    A page is an index page when it has a label header ("Nom" / "villes")
    with at least a few sector codes below it.

    Parameters
    ----------
    words : list[Word]
        Horizontal words of the page.

    Returns
    -------
    tuple[list[float], float] | None
        Left x of each label column and the y below which rows start, or
        None if this is not an index page.
    """
    # Only the label header is required: Paris prints "Adultes"/"Enfants"
    # rotated, so they are not in the horizontal words.
    label_hdr = [w for w in words if w.text in LABEL_HEADERS]
    if not label_hdr:
        return None
    # Header rows of the table are near the top: ignore "Nom" occurrences that
    # are inside the body. Paris index page 294 has a street row starting
    # with "Nom" near the bottom; taking it as a header made the body start
    # below it, which silently dropped the ~95 rows of that page.
    top = min(w.y0 for w in label_hdr)
    label_hdr = [w for w in label_hdr if w.y0 < top + 20]
    header_bottom = max(w.y1 for w in label_hdr)
    codes = [w for w in words if CODE_RE.match(w.text) and w.y0 > header_bottom - 2]
    if len(codes) < 6:
        return None
    starts = sorted({round(w.x0) for w in label_hdr})
    # 92/94 put "adultes Guide infanto Guide" on a second header line: it has
    # no sector code so the row parser ignores it (it only becomes a pending
    # name, immediately replaced by the first real row).
    return [float(s) for s in starts], header_bottom + 1


def street_commune_label(page: fitz.Page) -> str | None:
    """
    Read the rotated "RUES DE <COMMUNE>" / "VILLES DE ..." title of a page.

    Parameters
    ----------
    page : fitz.Page
        Index page.

    Returns
    -------
    str | None
        "street:<COMMUNE>" when the page starts a street index of a commune,
        "commune" when it starts a commune index, None if no title is present
        (the page continues the previous table).
    """
    for _rect, text in vertical_texts(page):
        m = re.match(r"^RUES\s+D[E’']\s*(.+)$", text.strip(), flags=re.IGNORECASE)
        if m:
            return "street:" + m.group(1).strip()
        if re.match(r"^(VILLES|COMMUNES)\s+D", text.strip(), flags=re.IGNORECASE):
            return "commune"
    return None


def parse_index(doc: fitz.Document, dept: str) -> list[IndexRow]:
    """
    Parse all index pages of a guide.

    Parameters
    ----------
    doc : fitz.Document
        Opened guide.
    dept : str
        Department number of the guide ("75", "93"...). Paris is the only
        guide whose whole index is a street index with an arrondissement
        column.

    Returns
    -------
    list[IndexRow]
        Rows in reading order.
    """
    rows: list[IndexRow] = []
    # The current table kind/commune carries over pages: only the first page
    # of each 93 street table has the rotated title.
    current = "street:Paris" if dept == "75" else "commune"
    pending_name: str | None = None
    for pno, page in enumerate(doc):
        words = horizontal_words(page)
        layout = index_columns(words)
        if layout is None:
            continue
        col_starts, body_top = layout
        if dept != "75":
            title = street_commune_label(page)
            if title is not None:
                current = title
        body = [w for w in words if w.y0 >= body_top]
        # Drop the page number in the footer.
        body = [w for w in body if w.y0 < 0.95 * page.rect.height]
        for col in split_columns(body, col_starts):
            for line in group_lines(col):
                tokens = merge_star_codes([w.text for w in line])
                label_tokens, pairs = split_row(tokens)
                if not pairs:
                    # Name-only line: either a section letter ("A") or the
                    # first half of a split Paris street.
                    if len(label_tokens) == 1 and len(label_tokens[0]) == 1:
                        continue
                    pending_name = " ".join(label_tokens)
                    continue
                arr = None
                if dept == "75" and label_tokens:
                    # The arrondissement is the last label token. When the
                    # street name is long it touches the arrondissement and
                    # PyMuPDF returns a single word like "chem.16".
                    m = re.fullmatch(r"(.*?\D)?(\d{1,2})", label_tokens[-1])
                    if m and 1 <= int(m.group(2)) <= 20:
                        arr = int(m.group(2))
                        label_tokens = label_tokens[:-1] + ([m.group(1)] if m.group(1) else [])
                qualifier = ""
                if current.startswith("street:") and is_qualifier(label_tokens):
                    qualifier = " ".join(label_tokens)
                    label = pending_name or ""
                else:
                    label = " ".join(label_tokens)
                    pending_name = label
                if not label:
                    # Sector lists like "Secteurs 93G01 93G02" on a non-index
                    # page that happens to have a "Nom" header: not a row.
                    continue
                adult = next(((c, p) for c, p in pairs if "G" in c), (None, None))
                child = next(((c, p) for c, p in pairs if "I" in c or c.startswith("*")), (None, None))
                child = (FOOTNOTE_CODES.get((dept, child[0]), child[0]), child[1])
                if current.startswith("street:"):
                    kind = "street"
                    commune = current.split(":", 1)[1]
                    if dept == "75" and arr is not None:
                        commune = f"Paris {arr}e" if arr > 1 else "Paris 1er"
                else:
                    kind = "commune"
                    commune = label
                rows.append(
                    IndexRow(
                        dept=dept,
                        kind=kind,
                        label=label,
                        commune=commune,
                        qualifier=qualifier,
                        arrondissement=arr,
                        adult=adult[0],
                        adult_page=adult[1],
                        child=child[0],
                        child_page=child[1],
                        pdf_page=pno + 1,
                        raw=" ".join(tokens),
                    )
                )
    return rows
