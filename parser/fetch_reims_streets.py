# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the street list of Reims of the EPSM de la Marne into the repository.

The list, « Sectorisation psychiatrique du département de la Marne : liste
alphabétique des voies de Reims » (Service d'Information Médicale, juin 2013,
46 pages), was online at http://epsm-marne.fr/IMG/pdf/SectorisationpsychiatrieREIMSv2013.pdf
until 2024; the Wayback Machine keeps it (PDF_URL). Each street gives its
canton of Reims (the cantons before 2015, numbered 1 to 10) and its adult
sector, three text lines in the PDF::

    Augustins impair(1-27) pair(2-20) (rue des)
    1
    51G05

A street on several cantons reads "8&10". The current EPSM pages of the
services Reims 5 and Reims 6 still give the same cantons (I, II, VI and IV,
VIII, X).

Usage::

    uv run parser/fetch_reims_streets.py

It writes data/streets-reims.csv (paths.REIMS_STREETS_FILE), one row per
street in the order of the PDF, with its page::

    page,voie,canton,secteur
    1,Abbé de L'Epée (rue),1,51G05

After a new download, update street_tables.STREET_SOURCES["epsm-marne-reims-rues"]
(the sha256 the build checks).
"""

from __future__ import annotations

import csv
import hashlib
import re
import sys
from pathlib import Path

import click
import fitz
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import REIMS_STREETS_FILE  # noqa: E402

PDF_URL = "https://web.archive.org/web/20200919142306id_/http://epsm-marne.fr/IMG/pdf/SectorisationpsychiatrieREIMSv2013.pdf"
CANTON_RE = re.compile(r"\d{1,2}(?:&\d{1,2})*")
SECTOR_RE = re.compile(r"51G\d\d")


def streets(text: str) -> list[tuple[str, str, str]]:
    """
    The (street, canton, sector) of the text of a page.

    Examples
    --------
    >>> streets("NOM de VOIE\\nA\\nAbbé Miroy (rue)\\n4\\n51G06\\nDanemark (place du)\\n8&10\\n51G06\\njuin 2013\\n")
    [('Abbé Miroy (rue)', '4', '51G06'), ('Danemark (place du)', '8&10', '51G06')]
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return [
        (lines[i], lines[i + 1], lines[i + 2])
        for i in range(len(lines) - 2)
        if CANTON_RE.fullmatch(lines[i + 1]) and SECTOR_RE.fullmatch(lines[i + 2])
    ]


@click.command()
def main() -> None:
    """Download the Reims street list of the EPSM de la Marne into data/streets-reims.csv."""
    doc = fitz.open(stream=get(PDF_URL), filetype="pdf")
    rows = [(n, *s) for n, page in enumerate(doc, 1) for s in streets(page.get_text())]
    with REIMS_STREETS_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["page", "voie", "canton", "secteur"])
        w.writerows(rows)
    sha = hashlib.sha256(REIMS_STREETS_FILE.read_bytes()).hexdigest()
    logger.info(f"wrote {REIMS_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES sha256 {sha!r}")


if __name__ == "__main__":
    main()
