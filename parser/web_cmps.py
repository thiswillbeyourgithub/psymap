"""
The CMPs that hospitals list on a web page instead of a PDF, e.g. the EPSAN
page of its Bas-Rhin sectors (pdf_sources.PDF_SOURCES["epsan-secteurs"]).

Each site has its own layout and changes it without notice, so there is no
parser per site: the CMPs are transcribed by hand into data/web-cmps.csv,
one row per structure, with the PDF_SOURCES key of the page. The tests
(tests/test_web_cmps.py) check every address and phone against the text of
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
from paths import WEB_CMPS_FILE


def read_web_cmps(path: Path = WEB_CMPS_FILE) -> dict[str, list[Cmp]]:
    """
    The transcribed CMPs, grouped by source page.

    Parameters
    ----------
    path : Path
        CSV with the columns source, code, name, address, phones (separated
        by " / ") and note.

    Returns
    -------
    dict[str, list[Cmp]]
        E.g. ``{"epsan-secteurs": [Cmp(code="67G01", name="Centre
        médico-psychologique", address="24, rue de la Laine, 67160
        Wissembourg", phones=["03 88 64 45 36"], page=0), ...]}``, in file
        order.
    """
    out: dict[str, list[Cmp]] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            phones = [p.strip() for p in row["phones"].split(" / ") if p.strip()]
            cmp = Cmp(code=row["code"], name=row["name"], address=row["address"], phones=phones, note=row["note"])
            out.setdefault(row["source"], []).append(cmp)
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
