# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CMP search of the EPSM Finistère Sud
(Quimper) into the repository.

The search of the home page https://www.epsm-quimper.fr/ (POST
/wp-admin/admin-ajax.php, action=fhf_espm_quimper_autocomplete_search, a
place "hors Quimper" or Quimper by street, an age under 16 or adult) answers
from two CSV files of the media library of the site, dated 13/04/2026, one
per age, "Ville ;CMPI" in latin-1, for example::

    Plomodiern;CMPI Chateaulin

for the children, "Briec;CMP Briec" for the adults. The fetcher downloads
both files instead of asking the search commune by commune. Quimper, split by
street in other files of the site, is left out ("Quimper" in the child file,
"Quimper G10" and the like in the adult one).

Usage::

    uv run parser/fetch_epsm_quimper_communes.py   # two requests, a few seconds

It writes data/communes-epsm-quimper.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    Plomodiern,Plomodiern,c,CMPI Chateaulin

After a new download (the files are renamed after their date, see
/wp-json/wp/v2/media?search=hors-quimper), update CSV_FILES and
the "epsm-quimper-communes" entry of data/commune-tools/29.json (edition, and the
sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import csv
import io
import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["epsm-quimper-communes"]
UPLOADS = "https://www.epsm-quimper.fr/wp-content/uploads/sites/3/2026/04/"
# The file of each age.
CSV_FILES = {"c": UPLOADS + "260413-enfants-hors-quimper.csv", "a": UPLOADS + "260413-adultes-hors-quimper.csv"}


def csv_rows(text: str) -> list[tuple[str, str]]:
    """
    The (commune, CMP) rows of a file of the search, header left out, spaces
    trimmed.

    >>> csv_rows("Ville ;CMPI\\r\\nArzano;CMPI QUIMPERLE\\r\\nConcarneau;CMP Lidaps \\r\\n")
    [('Arzano', 'CMPI QUIMPERLE'), ('Concarneau', 'CMP Lidaps')]
    """
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    return [(commune.strip(), cmp.strip()) for commune, cmp in rows[1:]]


def is_quimper(label: str) -> bool:
    """
    Whether a label names Quimper, whole or one of its sectors.

    >>> is_quimper("Quimper"), is_quimper("Quimper G10"), is_quimper("Quimperle")
    (True, True, False)
    """
    return re.fullmatch(r"Quimper( G\d+)?", label) is not None


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune tables of the EPSM Quimper search into data/communes-epsm-quimper.csv."""
    rows = []
    for age, url in CSV_FILES.items():
        time.sleep(delay)
        found = csv_rows(get(url, tries=4).decode("latin-1"))
        logger.info(f"{age}: {len(found)} communes")
        for commune, cmp in found:
            if is_quimper(commune):
                logger.info(f"{age} {commune!r} -> {cmp!r}: Quimper, split by street, skipped")
                continue
            rows.append({"id": commune, "commune": commune, "age": age, "cmp": cmp})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
