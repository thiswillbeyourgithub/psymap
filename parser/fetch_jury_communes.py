# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search "Où consulter ?" of the EPSM de
Metz-Jury (Moselle, adults only) into the repository.

The form of https://www.epsm-metz-jury.fr/ posts a commune name of its
select (about 192, "WOIPPY") and a street, and answers a script redirecting
to the page of the CMP, for example
``window.location.href='https://www.epsm-metz-jury.fr/centre-medico-psychologique-cmp2/'``
(the CMP « CMP2 »). Metz and Marly are split by street (no answer without
one): left out.

Usage::

    uv run parser/fetch_jury_communes.py   # about 7 min

It writes data/communes-jury.csv (paths.commune_tool_file), in the format
of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    WOIPPY,WOIPPY,a,CMP2

After a new download, update the "jury-communes" entry of data/commune-tools/57.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["jury-communes"]
# The communes the search splits by street.
BY_STREET = {"METZ", "MARLY"}


def page_cmp(page: str) -> str | None:
    """
    The CMP of an answer, from the page its script redirects to; None
    without a redirect.

    >>> page_cmp("window.location.href='https://www.epsm-metz-jury.fr/centre-medico-psychologique-cmp2/';")
    'CMP2'
    >>> page_cmp("<html></html>") is None
    True
    """
    m = re.search(r"window\.location\.href='[^']*/centre-medico-psychologique-(cmp\d+)/'", page)
    return m.group(1).upper() if m else None


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Metz-Jury search into data/communes-jury.csv."""
    communes = [v for v, _ in select_options(get(SOURCE["url"], tries=4).decode("utf-8"), 'name="ville"', r'[^"]+')]
    logger.info(f"{len(communes)} communes")
    rows = []
    for n, commune in enumerate(communes, 1):
        if commune in BY_STREET:
            continue
        time.sleep(delay)
        cmp = page_cmp(get(SOURCE["url"], timeout=60, data={"ville": commune, "rue": ""}, tries=4).decode("utf-8"))
        if cmp is None:
            logger.warning(f"{commune!r}: no CMP, skipped")
            continue
        rows.append({"id": commune, "commune": commune, "age": "a", "cmp": cmp})
        if n % 50 == 0:
            logger.info(f"{n}/{len(communes)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
