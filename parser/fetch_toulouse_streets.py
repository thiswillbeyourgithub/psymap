# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the street table of the CH Gérard Marchant "Où consulter ?" tool
(Toulouse) into the repository.

The tool, https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php,
searches the street segments of Toulouse by name (an SQL LIKE: "%" matches
them all, about 4000, 20 per page) for adults (public=38) or children
(public=37). Each result is a segment and a link to its CMP, for example
``<a href="https://www.ch-marchant.fr/centre-medico-psychologique/?id=45">1 à 43 ALL DE  BRIENNE à Toulouse</a>``
for adults (CMP 45, the CMP adultes of the Hôpital La Grave) and
``<a href="https://www.ch-marchant.fr/centre-medico-psychologique/?id=39">Du numéro 1 au 9 RUE DE ZURICH ZURICH à Toulouse</a>``
for children (the searched name repeated at the end). The two publics cut
the streets into different segments: street_tables matches them.

Usage::

    uv run parser/fetch_toulouse_streets.py   # about 400 requests, 8 min

It writes data/streets-toulouse.csv (paths.TOULOUSE_STREETS_FILE), one row
per segment of either public, as the tool spells it, sorted::

    public,voie,de,a,cmp
    adulte,ALL DE  BRIENNE,1,43,45
    enfant,RUE DE ZURICH ZURICH,1,9,39

After a new download, update street_tables.STREET_SOURCES["chgm-toulouse-rues"]
(edition, and the sha256 the build checks; a new CMP id needs its sector).
"""

from __future__ import annotations

import csv
import hashlib
import html
import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import TOULOUSE_STREETS_FILE  # noqa: E402

SEARCH = "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php?page={page}&search=1&commune=&rue=%25&public={public}"
PUBLICS = {"adulte": 38, "enfant": 37}
TOTAL_RE = re.compile(r"Nous avons trouvé (\d+) résultat")
RESULT_RE = re.compile(r'centre-medico-psychologique/\?id=(\d+)">(?:Du numéro )?(\d+) (?:à|au) (\d+) (.+?) à Toulouse</a>')


def segments(page: str) -> list[tuple[str, int, int, int]]:
    """
    The segments of a result page, as (street, first, last, CMP id).

    >>> segments('<a href="https://www.ch-marchant.fr/centre-medico-psychologique/?id=45">1 à 43 ALL DE  BRIENNE à Toulouse</a>')
    [('ALL DE  BRIENNE', 1, 43, 45)]
    >>> segments('<a href="https://www.ch-marchant.fr/centre-medico-psychologique/?id=39">Du numéro 1 au 9 RUE DE ZURICH ZURICH à Toulouse</a>')
    [('RUE DE ZURICH ZURICH', 1, 9, 39)]
    """
    return [(html.unescape(v), int(de), int(a), int(cmp)) for cmp, de, a, v in RESULT_RE.findall(page)]


def fetch(public: int, delay: float) -> set[tuple[str, int, int, int]]:
    """Every segment of the tool for one public, as segments() gives them."""
    first = get(SEARCH.format(page=1, public=public), timeout=60).decode("utf-8", "replace")
    total = int(TOTAL_RE.search(first).group(1))
    pages = -(-total // 20)
    logger.info(f"public {public}: {total} segments, {pages} pages")
    out: set[tuple[str, int, int, int]] = set()
    for n in range(1, pages + 1):
        page = first if n == 1 else get(SEARCH.format(page=n, public=public), timeout=60).decode("utf-8", "replace")
        found = segments(page)
        if not found:
            raise click.ClickException(f"public {public}: no segment on page {n}, has the format changed?")
        out.update(found)
        if n % 50 == 0:
            logger.info(f"{n}/{pages}")
        time.sleep(delay)
    if len(out) != total:
        # Seen for adults: 3952 of 3991, the paging repeating some segments.
        logger.warning(f"public {public}: {len(out)} distinct segments for {total} announced")
    return out


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the Toulouse segments of the CH Gérard Marchant tool into data/streets-toulouse.csv."""
    rows = sorted((name, *seg) for name, public in PUBLICS.items() for seg in fetch(public, delay))
    with TOULOUSE_STREETS_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["public", "voie", "de", "a", "cmp"])
        w.writerows(rows)
    sha = hashlib.sha256(TOULOUSE_STREETS_FILE.read_bytes()).hexdigest()
    logger.info(f"wrote {TOULOUSE_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
