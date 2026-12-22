# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the street list of Mulhouse of the CH de Rouffach into the
repository.

The search field of https://www.ch-rouffach.fr/mulhouse/ sends each street
to the page of its adult service, from a map in the script of the page
(``var redirects = {...}``, about 930 streets), e.g.::

    "RUE DES ABEILLES":"CH-ROUFFACH-09"

goes to https://www.ch-rouffach.fr/ch-rouffach-09, the page of the sector
68G09 (child 68I03). Streets cut between services carry their house numbers
("RUE DE THANN - N° impairs 1 à 17").

Usage::

    uv run parser/fetch_mulhouse_streets.py

It writes data/streets-mulhouse.csv (paths.MULHOUSE_STREETS_FILE), sorted by
street, read by the build (street_tables.py)::

    voie,service
    RUE DES ABEILLES,CH-ROUFFACH-09

After a new download, update street_tables.STREET_SOURCES["ch-rouffach-mulhouse-rues"]
(edition, and the sha256 the build checks; a new service needs its sector).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import MULHOUSE_STREETS_FILE  # noqa: E402
from street_tables import STREET_SOURCES, write_table  # noqa: E402

SOURCE = STREET_SOURCES["ch-rouffach-mulhouse-rues"]
REDIRECTS_RE = re.compile(r"var redirects\s*=\s*(\{.*?\});", re.S)


def redirects(page: str) -> dict[str, str]:
    """
    The street to service map of the page.

    >>> redirects('<script>var redirects = {"RUE DES ABEILLES":"CH-ROUFFACH-09"};</script>')
    {'RUE DES ABEILLES': 'CH-ROUFFACH-09'}
    """
    m = REDIRECTS_RE.search(page)
    if m is None:
        raise ValueError("no redirects map in the page: it changed")
    return json.loads(m.group(1))


@click.command()
def main() -> None:
    """Download the Mulhouse street list of the CH de Rouffach into data/streets-mulhouse.csv."""
    streets = redirects(get(SOURCE["url"]).decode("utf-8"))
    rows = [{"voie": k, "service": v} for k, v in sorted(streets.items())]
    sha = write_table(MULHOUSE_STREETS_FILE, rows)
    logger.info(f"wrote {MULHOUSE_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
