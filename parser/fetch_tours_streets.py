# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf", "xlrd"]
# ///
"""
Download the street table of the CHRU de Tours sectorisation tool into the
repository.

The tool, https://www.chu-tours.fr/sectorisation-psychiatrie/, asks for a
street of Tours (a form with one option per street, about 1500) and shows
the adult CMP of the street's sector, for example for "BELLE-ISLE (rue de)",
option 9600:
https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id=9600&sect_type=r&chtours_evol=sectorisation
gives "Centre Médico Psychologique (CMP) - Psychiatrie D".

Usage::

    uv run parser/fetch_tours_streets.py   # about 2 h: one request every few seconds

It writes data/streets-tours.csv (paths.TOURS_STREETS_FILE), sorted by
street, read by the build (street_tables)::

    id,voie,cmp
    9600,BELLE-ISLE (rue de),Centre Médico Psychologique (CMP) - Psychiatrie D

After a new download, update street_tables.STREET_SOURCES["chu-tours-rues"]
(edition, and the sha256 the build checks; a new CMP needs its sector).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import TOURS_STREETS_FILE  # noqa: E402
from street_tables import STREET_SOURCES, select_options, write_table  # noqa: E402
from transcribed_cmps import page_text  # noqa: E402

SOURCE = STREET_SOURCES["chu-tours-rues"]


def street_cmp(page: str) -> str:
    """
    The CMP of a result page: the line after its only "Voir le service".

    >>> street_cmp("<p>Mme X</p><a>Voir le service</a><h3>Psychiatrie A - CMP</h3><p>Localisation :</p>")
    'Psychiatrie A - CMP'
    """
    lines = page_text(page).split("\n")
    found = [i for i, line in enumerate(lines) if line.strip() == "Voir le service"]
    if len(found) != 1:
        raise ValueError(f"{len(found)} services in the page, expected 1")
    return lines[found[0] + 1].strip()


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the street table of the Tours tool into data/streets-tours.csv."""
    options = select_options(get(SOURCE["url"]).decode("utf-8"), "tours_form_sectorisation_sect_id_r")
    logger.info(f"{len(options)} streets")
    rows = []
    for n, (sid, name) in enumerate(options, 1):
        page = get(SOURCE["link"].format(sid), timeout=60).decode("utf-8", "replace")
        try:
            rows.append({"id": sid, "voie": name, "cmp": street_cmp(page)})
        except ValueError as e:
            logger.warning(f"{sid} {name!r}: {e}, skipped")
        if n % 100 == 0:
            logger.info(f"{n}/{len(options)}")
        time.sleep(delay)
    rows.sort(key=lambda r: (r["voie"], int(r["id"])))
    sha = write_table(TOURS_STREETS_FILE, rows)
    logger.info(f"wrote {TOURS_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
