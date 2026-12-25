# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the street lists of Mulhouse, Strasbourg and Colmar of the CH de
Rouffach into the repository.

The search fields of https://www.ch-rouffach.fr/mulhouse/, /strasbourg/ and
/colmar/ send each street to the page of its adult service, from a map in
the script of the page (``var redirects = {...}``, about 930, 1800 and 660
streets), e.g.::

    "RUE DES ABEILLES":"CH-ROUFFACH-09"

goes to https://www.ch-rouffach.fr/ch-rouffach-09, the page of the sector
68G09 (child 68I03). Streets cut between services carry their house numbers
("RUE DE THANN - N° impairs 1 à 17", "R DE MULHOUSE (numéros impairs 1 17
numéros pairs 2 14)"). The three pages share their format, their script and
the parsing of their streets (street_tables.rouffach_rows).

Usage::

    uv run parser/fetch_rouffach_streets.py                             # the three cities
    uv run parser/fetch_rouffach_streets.py ch-rouffach-strasbourg-rues # one of them

Each city has its source in street_tables.STREET_SOURCES (ROUFFACH_KEYS),
whose "file" (paths.MULHOUSE_STREETS_FILE, STRASBOURG_STREETS_FILE,
COLMAR_STREETS_FILE) gets the map, sorted by street, read by the build::

    voie,service
    RUE DES ABEILLES,CH-ROUFFACH-09

After a new download, update the STREET_SOURCES entry of the city (edition,
the "modified" date of the page in
https://www.ch-rouffach.fr/wp-json/wp/v2/pages?slug=<city>, and the sha256
the build checks; a new service needs its sector).

Written with Claude Code.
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
from street_tables import STREET_SOURCES, write_table  # noqa: E402

# The street sources of the CH de Rouffach pages, one per city.
ROUFFACH_KEYS = [k for k in STREET_SOURCES if k.startswith("ch-rouffach-")]
REDIRECTS_RE = re.compile(r"var redirects\s*=\s*(\{.*?\});", re.S)


def redirects(page: str) -> dict[str, str]:
    """
    The street (or commune, on the sectorisation page of
    fetch_rouffach_communes.py) to service map of a page of the CH de Rouffach.

    >>> redirects('<script>var redirects = {"RUE DES ABEILLES":"CH-ROUFFACH-09"};</script>')
    {'RUE DES ABEILLES': 'CH-ROUFFACH-09'}
    """
    m = REDIRECTS_RE.search(page)
    if m is None:
        raise ValueError("no redirects map in the page: it changed")
    return json.loads(m.group(1))


@click.command()
@click.argument("keys", nargs=-1, type=click.Choice(ROUFFACH_KEYS))
def main(keys: tuple[str, ...]) -> None:
    """Download the street lists of the CH de Rouffach (all cities, or the KEYS given) into data/."""
    for key in keys or ROUFFACH_KEYS:
        src = STREET_SOURCES[key]
        streets = redirects(get(src["url"]).decode("utf-8"))
        rows = [{"voie": k, "service": v} for k, v in sorted(streets.items())]
        sha = write_table(src["file"], rows)
        logger.info(f"wrote {src['file']} ({len(rows)} rows): now update STREET_SOURCES[{key!r}] edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
