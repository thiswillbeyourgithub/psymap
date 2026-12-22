# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the street list of Rouen of the CH du Rouvray into the repository.

The list, « Secteurs de psychiatrie : rues de Rouen » (12 pages, the PDF of
a spreadsheet made in 2010 and last modified in June 2019), is still online on
the site of the CH du Rouvray (PDF_URL) though no current page links it; the
Wayback Machine keeps identical copies since 2019. Each street gives its child sector (I01 to
I03) and its adult sector (3, 5 or 9), three text lines in the PDF::

    Beauvoisine (rue) 1 à 67 et 2 à 68
    I   03
    5

Usage::

    uv run parser/fetch_rouen_streets.py

It writes data/streets-rouen.csv (paths.ROUEN_STREETS_FILE), one row per
street in the order of the PDF, with its page::

    page,voie,enfant,adulte
    1,"Abbé Colas (impasse, rue)",I03,5

After a new download, update street_tables.STREET_SOURCES["rouvray-rouen-rues"]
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
from paths import ROUEN_STREETS_FILE  # noqa: E402
from street_tables import line_triples, write_table  # noqa: E402

PDF_URL = "https://www.ch-lerouvray.fr/sites/default/files/files/pages/2019-06/SECTEURS_rues.pdf"
CHILD_RE = re.compile(r"I\s*0\d")
ADULT_RE = re.compile(r"\d{1,2}")


@click.command()
def main() -> None:
    """Download the Rouen street list of the CH du Rouvray into data/streets-rouen.csv."""
    doc = fitz.open(stream=get(PDF_URL), filetype="pdf")
    rows = [
        {"page": n, "voie": " ".join(street.split()), "enfant": child.replace(" ", ""), "adulte": adult}
        for n, page in enumerate(doc, 1)
        for street, child, adult in line_triples(page.get_text(), CHILD_RE, ADULT_RE)
    ]
    sha = write_table(ROUEN_STREETS_FILE, rows)
    logger.info(f"wrote {ROUEN_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES sha256 {sha!r}")


if __name__ == "__main__":
    main()
