"""
Low-level helpers to turn a PyMuPDF page into positioned lines of words.

The Psycom guides are laid out in several columns, and the street/commune
indexes are tables. `pdftotext -layout` mixes columns together, so instead we
work from PyMuPDF word boxes: words are grouped into visual lines by their
vertical position, and lines are split into columns by x position.

Everything here is layout-only (no knowledge of sectors or streets) so that
the index parser and the sector-page parser can share it.
"""

from __future__ import annotations

from dataclasses import dataclass

import fitz  # PyMuPDF


@dataclass(frozen=True)
class Word:
    """A single word with its bounding box (PDF points, origin top-left)."""

    x0: float
    y0: float
    x1: float
    y1: float
    text: str

    @property
    def yc(self) -> float:
        """Vertical center, used to group words on the same visual line."""
        return (self.y0 + self.y1) / 2


def horizontal_words(page: fitz.Page) -> list[Word]:
    """
    Return the horizontal words of a page.

    Vertical text (the "POUR EN SAVOIR PLUS" margin tab, the rotated
    "RUES DE SAINT-DENIS" table labels, the rotated "Adultes"/"Enfants"
    column headers of Paris) is dropped because it would otherwise be
    interleaved with table rows. Word boxes alone cannot tell the direction
    (a short word like "al." is taller than wide), so we drop the words whose
    center falls inside the box of a rotated text line.

    Parameters
    ----------
    page : fitz.Page
        Page to read.

    Returns
    -------
    list[Word]
        Words in reading order as returned by PyMuPDF.
    """
    vertical = [rect for rect, _ in vertical_texts(page)]
    out = []
    for x0, y0, x1, y1, text, *_ in page.get_text("words"):
        xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
        if any(r.x0 <= xc <= r.x1 and r.y0 <= yc <= r.y1 for r in vertical):
            continue
        out.append(Word(x0=x0, y0=y0, x1=x1, y1=y1, text=text))
    return out


def vertical_texts(page: fitz.Page) -> list[tuple[fitz.Rect, str]]:
    """
    Return the rotated text lines of a page with their bounding box.

    Used to read the rotated table titles like "RUES DE SAINT-DENIS" which tell
    which commune a street index page belongs to.

    Parameters
    ----------
    page : fitz.Page
        Page to read.

    Returns
    -------
    list[tuple[fitz.Rect, str]]
        One entry per rotated line.
    """
    out = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            if abs(line["dir"][0]) < 0.5:
                text = "".join(s["text"] for s in line["spans"]).strip()
                if text:
                    out.append((fitz.Rect(line["bbox"]), text))
    return out


def group_lines(words: list[Word], tol: float = 3.0) -> list[list[Word]]:
    """
    Group words into visual lines.

    Words are sorted by vertical center and a new line starts whenever the
    center jumps by more than `tol` points. Within a line words are sorted
    left to right.

    Parameters
    ----------
    words : list[Word]
        Words to group (typically a single column).
    tol : float, optional
        Maximum vertical distance between centers of words on the same line.

    Returns
    -------
    list[list[Word]]
        Lines from top to bottom.
    """
    lines: list[list[Word]] = []
    for w in sorted(words, key=lambda w: w.yc):
        if lines and abs(w.yc - lines[-1][-1].yc) <= tol:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(line, key=lambda w: w.x0) for line in lines]


def split_columns(
    words: list[Word], col_starts: list[float], slack: float = 8.0
) -> list[list[Word]]:
    """
    Assign each word to a column given the left x of each column.

    A word belongs to the right-most column whose start is left of the word
    (with a little slack because cells are not perfectly aligned with the
    header). Words left of the first column are dropped: in the indexes this
    is where the rotated margin labels live.

    Parameters
    ----------
    words : list[Word]
        Words of the page.
    col_starts : list[float]
        Left x coordinate of each column.
    slack : float, optional
        Tolerance in points.

    Returns
    -------
    list[list[Word]]
        One list of words per column, in the same order as `col_starts`.
    """
    starts = sorted(col_starts)
    cols: list[list[Word]] = [[] for _ in starts]
    for w in words:
        idx = None
        for i, s in enumerate(starts):
            if w.x0 + slack >= s:
                idx = i
        if idx is not None:
            cols[idx].append(w)
    return cols


def footer_page_offset(doc: fitz.Document) -> int:
    """
    Compute the offset between printed page numbers and PDF page numbers.

    The indexes refer to the page number printed in the page footer, which is
    not the physical PDF page (covers, unnumbered pages...). The URL fragment
    `#page=N` uses the physical page, so we need `pdf_page = printed - offset`.

    The printed number is the purely numeric word in the bottom 8% of the page.
    The offset is the most common `printed - physical` value over all pages,
    which is robust to the odd page where another number sits at the bottom.

    Parameters
    ----------
    doc : fitz.Document
        Opened guide.

    Returns
    -------
    int
        `printed - physical` where physical is 1-based.
    """
    counts: dict[int, int] = {}
    for i, page in enumerate(doc):
        h = page.rect.height
        for w in horizontal_words(page):
            if w.y0 > 0.92 * h and w.text.isdigit() and len(w.text) <= 3:
                off = int(w.text) - (i + 1)
                counts[off] = counts.get(off, 0) + 1
    if not counts:
        return 0
    return max(counts, key=counts.get)
