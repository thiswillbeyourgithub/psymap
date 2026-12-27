# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CHRU de Tours search ("Sectorisation
psychiatrie", Indre-et-Loire) into the repository.

The search, https://www.chu-tours.fr/sectorisation-psychiatrie/, takes a
commune id of its select (about 270, "8375" for Abilly) in a GET request, for
example
https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id=8375&action=sectorisation&sect_type=c
answers « Centre Médico Psychologique (CMP) de Loches » with its address. It
only answers adult CMPs (no age choice). The city of Tours is split by
streets (a second select) and is not in the commune select: left out.

Usage::

    uv run parser/fetch_tours_communes.py   # about 25 min

It writes data/communes-tours.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    8375,Abilly,a,Centre Médico Psychologique (CMP) de Loches

After a new download, update the "tours-communes" entry of data/commune-tools/37.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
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

SOURCE = COMMUNE_TOOLS["tours-communes"]


def page_cmps(page: str) -> list[str]:
    """
    The structures an answer lists: the result headings followed by a
    "Localisation" line (the other headings name the pole of the structure),
    spaces normalized.

    >>> page_cmps('<h2 class="tours_widget_sectorisation_resultat_sstitre">Pôle</h2><div><a>Voir le service</a></div>'
    ...           '<h2 class="tours_widget_sectorisation_resultat_sstitre">CMP de  Loches</h2>\\n'
    ...           '<div class="tours_widget_sectorisation_info"><strong>Localisation : </strong>Loches</div>')
    ['CMP de Loches']
    """
    heads = re.findall(
        r'resultat_sstitre">([^<]*)</h2>\s*<div class="tours_widget_sectorisation_info"><strong>Localisation', page
    )
    return [" ".join(html.unescape(h).split()) for h in heads]


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Tours search into data/communes-tours.csv."""
    options = select_options(get(SOURCE["url"]).decode("utf-8"), 'id="tours_form_sectorisation_sect_id_c"')
    logger.info(f"{len(options)} communes")
    rows = []
    for cid, label in options:
        time.sleep(delay)
        url = f"{SOURCE['url']}?sect_id={cid}&action=sectorisation&sect_type=c"
        cmps = page_cmps(get(url, timeout=60, tries=4).decode("utf-8"))
        if not cmps:
            logger.warning(f"{cid} {label!r}: no CMP, skipped")
            continue
        rows.append({"id": cid, "commune": label, "age": "a", "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
