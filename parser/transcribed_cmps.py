"""
The CMPs that hospitals list on a web page instead of a PDF, e.g. the EPSAN
page of its Bas-Rhin sectors (pdf_sources.PDF_SOURCES["epsan-secteurs"]).

Each site has its own layout and changes it without notice, so there is no
parser per site: the CMPs are transcribed by hand into data/transcribed-cmps.csv,
one row per structure, with the PDF_SOURCES key of the page. The tests
(tests/test_transcribed_cmps.py) check every address and phone against the text of
the pinned capture, so a typo or a row from another page fails.

The rows become Cmp records like those of the PDF parsers, with page 0 (a
web page, linked as a whole), and build_data.add_cmps gives them to the
ANAP sectors.
"""

from __future__ import annotations

import csv
import html.parser
from pathlib import Path

from hdf_parser import Cmp
from paths import TRANSCRIBED_CMPS_FILE


def read_transcribed_rows(path: Path = TRANSCRIBED_CMPS_FILE) -> list[tuple[str, Cmp]]:
    """
    The transcribed CMPs, each with the page it comes from.

    Parameters
    ----------
    path : Path
        CSV with the columns source (a PDF_SOURCES key), code, name,
        address, phones (separated by " / ") and note. The note may give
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
    with path.open(encoding="utf-8", newline="") as f:
        return [
            (
                row["source"],
                Cmp(
                    code=row["code"],
                    name=row["name"],
                    address=row["address"],
                    phones=[p.strip() for p in row["phones"].split(" / ") if p.strip()],
                    note=row["note"],
                ),
            )
            for row in csv.DictReader(f)
        ]


def read_transcribed_cmps(path: Path = TRANSCRIBED_CMPS_FILE) -> dict[str, list[Cmp]]:
    """
    The transcribed CMPs grouped by the page their sector cites: the page of
    its first row. A sector cites one source, but its CMPs can come from two
    pages (67G11, between two pôles of the CH d'Erstein); each row is still
    checked against its own page (tests/test_transcribed_cmps.py).

    >>> import tempfile
    >>> csv_text = "source,code,name,address,phones,note\\n" \\
    ...     "a,67G11,X,1 rue A,01,\\nb,67G10,Y,2 rue B,02,\\nb,67G11,Z,3 rue C,03,\\n"
    >>> with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
    ...     _ = f.write(csv_text)
    >>> {k: [c.name for c in v] for k, v in read_transcribed_cmps(Path(f.name)).items()}
    {'a': ['X', 'Z'], 'b': ['Y']}

    Parameters
    ----------
    path : Path
        See read_transcribed_rows.

    Returns
    -------
    dict[str, list[Cmp]]
        {PDF_SOURCES key: CMPs of the sectors citing it, in file order}.
    """
    rows = read_transcribed_rows(path)
    first: dict[str, str] = {}
    for key, c in rows:
        first.setdefault(c.code, key)
    out: dict[str, list[Cmp]] = {}
    for _, c in rows:
        out.setdefault(first[c.code], []).append(c)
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


def page_text(html_text: str) -> str:
    """
    The visible text of a web page, one chunk per line.

    >>> page_text("<p>CMP<br>24, rue de la Laine - 67160 <b>WISSEMBOURG</b></p><script>x=1</script>")
    'CMP\\n24, rue de la Laine - 67160 \\nWISSEMBOURG'
    """
    parser = _Text()
    parser.feed(html_text)
    return "\n".join(p for p in parser.parts if p.strip())
