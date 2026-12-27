# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search of the Centre Psychothérapique de
l'Ain (CPA, Bourg-en-Bresse) into the repository.

The directory map of https://www.cpa01.fr/consultations/?cartographie filters
the structures of the CPA by public ("adultes-18-65ans", or
"enfants-adolescents-moins-18ans"; the over 65 left out) and commune (a slug
of its select, about 430, from "amberieu-en-bugey"), for example
https://www.cpa01.fr/consultations/?cartographie&publics=adultes-18-65ans&communes=oyonnax
lists « CMP Oyonnax ». Only the CMP and CMPIJ of the answer are kept (not
the day hospitals, CATTP or hospital units).

Usage::

    uv run parser/fetch_cpa01_communes.py   # about 30 min

It writes data/communes-cpa01.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    oyonnax,Oyonnax,a,CMP Oyonnax

After a new download, update the "cpa01-communes" entry of data/commune-tools/01.json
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

SOURCE = COMMUNE_TOOLS["cpa01-communes"]
PUBLICS = {"a": "adultes-18-65ans", "c": "enfants-adolescents-moins-18ans"}


def page_titles(page: str) -> list[str]:
    """
    The titles of the structures a result page lists, spaces normalized.

    >>> page_titles('<ul class="map-search-results__list"><span class="map-search-results__title">CMP  Oyonnax</span>')
    ['CMP Oyonnax']
    """
    if "map-search-results__list" not in page:
        raise ValueError("no result list in the page: it changed")
    titles = re.findall(r'class="map-search-results__title">(.*?)</span>', page, re.DOTALL)
    return [" ".join(html.unescape(t).split()) for t in titles]


def is_cmp(title: str) -> bool:
    """
    Whether a structure is a consultation place, a CMP or CMPIJ.

    >>> is_cmp("CMPIJ Oyonnax"), is_cmp("CMP Belley"), is_cmp("Hôpital de jour Oyonnax")
    (True, True, False)
    """
    return re.match(r"CMP(IJ)?\b", title) is not None


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CPA search into data/communes-cpa01.csv."""
    options = select_options(get(SOURCE["url"], tries=4).decode("utf-8"), 'id="communes"', r'[^"]+')
    logger.info(f"{len(options)} communes")
    rows = []
    dropped: set[str] = set()
    for n, (slug, label) in enumerate(options, 1):
        for age, public in PUBLICS.items():
            time.sleep(delay)
            titles = page_titles(get(f"{SOURCE['url']}&publics={public}&communes={slug}", timeout=60, tries=4).decode("utf-8"))
            dropped.update(t for t in titles if not is_cmp(t))
            cmps = [t for t in titles if is_cmp(t)]
            if not cmps:
                logger.warning(f"{age} {slug}: no CMP among {titles}, skipped")
                continue
            rows.append({"id": slug, "commune": label, "age": age, "cmp": " / ".join(dict.fromkeys(cmps))})
        if n % 50 == 0:
            logger.info(f"{n}/{len(options)}")
    logger.info(f"structures left out: {sorted(dropped)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
