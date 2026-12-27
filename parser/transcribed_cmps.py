"""
The CMPs of documents too small or too irregular to deserve a parser: a
hospital web page (the EPSAN page of its Bas-Rhin sectors,
pdf_sources.PDF_SOURCES["epsan-secteurs"]) or a few pages of a PDF (the
Passerelles 83 repertoire of the Var adult sectors).

Each document has its own layout, so the CMPs are transcribed by hand into
data/transcribed-cmps/<dept>.csv (the department of the sector code, e.g.
971.csv for 96G01), one row per structure, with the PDF_SOURCES key of the
document and its page. The tests (tests/test_transcribed_cmps.py)
check every address and phone against the text of that page of the pinned
copy, so a typo or a row from another page fails.

The rows become Cmp records like those of the PDF parsers (page 0 for a
web page, linked as a whole), and sector_assembly.add_cmps gives them to the
ANAP sectors.
"""

from __future__ import annotations

import csv
import html.parser
import json
import re
from pathlib import Path

from hdf_parser import Cmp
from paths import TRANSCRIBED_CMPS_DIR
from pdf_sources import PDF_SOURCES, source_path


def read_transcribed_rows(path: Path = TRANSCRIBED_CMPS_DIR) -> list[tuple[str, Cmp]]:
    """
    The transcribed CMPs, each with the page it comes from.

    Parameters
    ----------
    path : Path
        A directory of CSVs, read in file name order, or a single CSV, with
        the columns source (a PDF_SOURCES key), page (physical
        page of a PDF, 0 for a web page), code, name, address, phones (separated by " / ") and note. The note may give
        the communes a structure serves when the page lists several for a
        sector without saying which (CH d'Erstein: from the commune search
        of its site, whose results have no stable URL to archive).

    Returns
    -------
    list[tuple[str, Cmp]]
        E.g. ``[("epsan-secteurs", Cmp(code="67G01", name="Centre
        médico-psychologique", address="24, rue de la Laine, 67160
        Wissembourg", phones=["03 88 64 45 36"], page=0)), ...]``, in file
        order.
    """
    rows = []
    for file in sorted(path.glob("*.csv")) if path.is_dir() else [path]:
        with file.open(encoding="utf-8", newline="") as f:
            file_rows = list(csv.DictReader(f))
        # An unquoted comma in an address shifts every later column: DictReader
        # files the extra field under None, and a missing one becomes None.
        bad = [i + 2 for i, row in enumerate(file_rows) if None in row or None in row.values()]
        if bad:
            raise ValueError(f"{file}: wrong number of fields on lines {bad}")
        rows += file_rows
    return [
        (
            row["source"],
            Cmp(
                code=row["code"],
                name=row["name"],
                address=row["address"],
                phones=[p.strip() for p in row["phones"].split(" / ") if p.strip()],
                page=int(row["page"]),
                note=row["note"],
            ),
        )
        for row in rows
    ]


def read_transcribed_cmps(path: Path = TRANSCRIBED_CMPS_DIR, own: set[str] | None = None) -> dict[str, list[Cmp]]:
    """
    The transcribed CMPs grouped by the page their sector cites: the page of
    its first row. A sector cites one source, but its CMPs can come from two
    documents (67G11, between two pôles of the CH d'Erstein); each row is still
    checked against its own page (tests/test_transcribed_cmps.py), and a CMP
    grouped under another page than its own cites it (Cmp.source: Z below,
    shown with a "Fiche de la structure" link). The rows of a source that
    completes its sectors instead of being cited by them ("append" or "first"
    in pdf_sources.py) keep their own key: each of their structures cites its
    page (sector_assembly.append_structures).

    >>> import tempfile
    >>> csv_text = "source,page,code,name,address,phones,note\\n" \\
    ...     "a,0,67G11,X,1 rue A,01,\\nb,0,67G10,Y,2 rue B,02,\\nb,0,67G11,Z,3 rue C,03,\\n"
    >>> with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
    ...     _ = f.write(csv_text)
    >>> {k: [(c.name, c.source) for c in v] for k, v in read_transcribed_cmps(Path(f.name), own=set()).items()}
    {'a': [('X', ''), ('Z', 'b')], 'b': [('Y', '')]}
    >>> {k: [(c.name, c.source) for c in v] for k, v in read_transcribed_cmps(Path(f.name), own={"b"}).items()}
    {'a': [('X', '')], 'b': [('Y', ''), ('Z', '')]}

    Parameters
    ----------
    path : Path
        See read_transcribed_rows.
    own : set[str] | None
        Keys whose rows keep their key; by default the PDF_SOURCES keys
        with "append" or "first".

    Returns
    -------
    dict[str, list[Cmp]]
        {PDF_SOURCES key: CMPs of the sectors citing it, in file order}.
    """
    if own is None:
        own = {k for k, s in PDF_SOURCES.items() if s.get("append") or s.get("first")}
    rows = read_transcribed_rows(path)
    first: dict[str, str] = {}
    for key, c in rows:
        if key not in own:
            first.setdefault(c.code, key)
    out: dict[str, list[Cmp]] = {}
    for key, c in rows:
        group = key if key in own else first[c.code]
        if group != key:
            c.source = key
        out.setdefault(group, []).append(c)
    return out


class _Text(html.parser.HTMLParser):
    """Collects the text of an HTML page, outside the scripts and styles."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        self.hidden += tag in ("script", "style")

    def handle_endtag(self, tag: str) -> None:
        self.hidden -= tag in ("script", "style") and self.hidden > 0

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


# A chunk that is only a form label ("Adresse : ", "C.P. : "), dropped so the
# fields it introduces read as one contiguous address.
_LABEL = re.compile(r"\s*[^\W\d][\w. ]{0,20}:\s*")


def source_page_text(key: str, page: int) -> str:
    """
    The text of a page of a pinned document of PDF_SOURCES, as the tests
    check transcribed rows against it: the page of a PDF, or the visible
    text of a web page (page 0), or the cells of a spreadsheet (page 0).

    Parameters
    ----------
    key : str
        PDF_SOURCES key, e.g. "epsan-secteurs".
    page : int
        Physical page of the PDF (1-based), 0 for a web page.

    Returns
    -------
    str
        Raw text, line breaks kept.
    """
    path = source_path(key)
    if path.suffix == ".xls":
        # A spreadsheet (the ARS Bretagne list of communes): one cell per line.
        import xlrd  # Only the spreadsheets need xlrd.

        book = xlrd.open_workbook(path)
        return "\n".join(str(v) for sheet in book.sheets() for r in range(sheet.nrows) for v in sheet.row_values(r) if v != "")
    if page:
        import fitz  # Only the PDFs need pymupdf.

        return fitz.open(path)[page - 1].get_text()
    # errors="replace": some sites cut a character in half in their truncated
    # news titles (ch-mazurelle.fr); the CMP text itself is intact.
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".json":
        # A JSON document (the WordPress API of cpa01.fr) escapes its
        # accents, "Ambl\u00e9on": decoded, one value per line.
        return json.dumps(json.loads(text), ensure_ascii=False, indent=0)
    return page_text(text)


def page_text(html_text: str) -> str:
    """
    The visible text of a web page, one chunk per line, without the chunks
    that are only form labels.

    >>> page_text("<p>CMP<br>24, rue de la Laine - 67160 <b>WISSEMBOURG</b></p><script>x=1</script>")
    'CMP\\n24, rue de la Laine - 67160 \\nWISSEMBOURG'
    >>> page_text("<p><strong>Adresse : </strong>32 rond point<br><strong>C.P. : </strong>84200<br><strong>Ville : </strong>CARPENTRAS</p>")
    '32 rond point\\n84200\\nCARPENTRAS'
    """
    parser = _Text()
    parser.feed(html_text)
    return "\n".join(p for p in parser.parts if p.strip() and not _LABEL.fullmatch(p))
