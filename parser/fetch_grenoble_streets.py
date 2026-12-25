# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the street list of Grenoble of the CH Alpes-Isère into the repository.

The list, « GRENOBLE Sectorisation Pôle Adultes (Janvier 2026) : Plan et
liste des rues de Grenoble » (74 pages headed "VOIES DE GRENOBLE MAJ
18/12/25", put online in May 2026), is linked from the pages of the four
adult CMPs of Grenoble on the site of the CH Alpes-Isère (PDF_URL). Page 1 is
a map; each street of the next pages gives its adult CMP, then the address
and phone of that CMP and the pole::

    Rue du 8 Mai 1945
    CMP Lanteri-Laura
    1 Rue Dubois Fontanelle
    38100 Grenoble
    04-56-58-82-30
    Grenoble Gresivaudan

The default text extraction of PyMuPDF clips the longest streets to the
page's media box, so the text is read unclipped.

Usage::

    uv run parser/fetch_grenoble_streets.py

It writes data/streets-grenoble.csv (paths.GRENOBLE_STREETS_FILE), one row
per street in the order of the PDF, with its page::

    page,voie,cmp
    3,Rue du 8 Mai 1945,CMP Lanteri-Laura

After a new download, update street_tables.STREET_SOURCES["chai-grenoble-rues"]
(the sha256 the build checks).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import click
import fitz
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import GRENOBLE_STREETS_FILE  # noqa: E402
from street_tables import line_triples, write_table  # noqa: E402

PDF_URL = "https://ch-alpes-isere.fr/wp-content/uploads/2026/05/GRENOBLE-Sectorisation-Pole-Adultes-Janvier-2026-Plan-et-liste-des-rues-de-Grenoble.pdf"
# The CMP of a street, not the column header "CMP de Rréférence".
CMP_RE = re.compile(r"CMP (?!de R).+")
# The first line of the CMP's address, a house number.
ADDRESS_RE = re.compile(r"\d.*")


@click.command()
def main() -> None:
    """Download the Grenoble street list of the CH Alpes-Isère into data/streets-grenoble.csv."""
    doc = fitz.open(stream=get(PDF_URL), filetype="pdf")
    flags = fitz.TEXTFLAGS_TEXT & ~fitz.TEXT_MEDIABOX_CLIP
    rows = [
        {"page": n, "voie": " ".join(street.split()), "cmp": cmp}
        # Page 1, the map, lists the CMPs.
        for n, page in enumerate(doc.pages(1), 2)
        for street, cmp, _ in line_triples(page.get_text(flags=flags), CMP_RE, ADDRESS_RE)
    ]
    sha = write_table(GRENOBLE_STREETS_FILE, rows)
    logger.info(f"wrote {GRENOBLE_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES sha256 {sha!r}")


if __name__ == "__main__":
    main()
