# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the structure search of the CH Saint-Jean-de-Dieu
(Fondation ARHM, part of the Rhône) into the repository.

The search of https://sjd.fondationarhm.fr/nos-structures/ filters the
structures by commune (a datalist of about 100 slugs, from "ampuis"), age
and kind of care, for example
https://sjd.fondationarhm.fr/?s=&commune=montrottier&age=&priseencharge=consultation
lists « CSA de Tassin la Demi Lune – G25 » under « Adultes et personnes
âgées » and « CSA Monts du Lyonnais | CMP/CATTP – i11 » under « Enfants et
adolescents ». The age filter of the search misses some of them (nothing
for the adults of Montrottier), so every age is asked at once and each
structure sorted by the heading of its card. The consultations kept are the
CMPs, the ambulatory care centres ("CSA") and the crisis centre ("CAPC"):
the specialised ones (memory, pain, perinatal, early psychosis, teenagers)
are left out.

Usage::

    uv run parser/fetch_sjd_communes.py   # about 3 min

It writes data/communes-sjd.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    montrottier,Montrottier,a,CSA de Tassin la Demi Lune – G25

with the CMPs of a commune separated by " / ". After a new download, update
the "sjd-communes" entry of data/commune-tools/69.json (edition, and the sha256 the
build checks; a new CMP needs its sector).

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

SOURCE = COMMUNE_TOOLS["sjd-communes"]
SEARCH = "https://sjd.fondationarhm.fr/?s=&commune={}&age=&priseencharge=consultation"
# The start of the age heading of a result card.
AGES = {"a": "Adultes", "c": "Enfants"}


def communes(page: str) -> list[tuple[str, str]]:
    """
    The (slug, label) of the commune datalist of the search page.

    >>> communes('<datalist id="communes-list"> <option value="Marcy l&#039;Etoile" data-value="marcy-l-etoile"></option></datalist>')
    [('marcy-l-etoile', "Marcy l'Etoile")]
    """
    m = re.search(r'<datalist[^>]*id="communes-list".*?</datalist>', page, re.S)
    if m is None:
        raise ValueError("no commune datalist in the page: it changed")
    return [(slug, html.unescape(label).strip()) for label, slug in re.findall(r'<option value="([^"]*)" data-value="([^"]+)"', m.group(0))]


def is_consultation(name: str) -> bool:
    """
    Whether a structure is a consultation of the sector, by its name.

    >>> [is_consultation(n) for n in ("CMP Oullins – i11", "CSA pour adolescents – Givors – i12", "Centre PEP Vénissieux – G27")]
    [True, False, False]
    """
    return name.startswith(("CMP", "CSA", "CAPC", "Centre de soins ambulatoires")) and "adolescents" not in name


def page_cmps(page: str) -> dict[str, list[str]]:
    """
    The consultations a result page lists for each age, spaces normalized.

    >>> page_cmps('<p>/ Enfants et adolescents&nbsp;</p><h3 class="l-news-new-title"><a href="/x/">CSA  Lyon 7 &#8211; i11</a></h3>')
    {'a': [], 'c': ['CSA Lyon 7 – i11']}
    """
    cards = re.findall(r'<p>\s*/\s*([^<]*)</p>\s*<h3 class="l-news-new-title">\s*<a [^>]*>(.*?)</a>', page, re.S)
    named = [(heading, " ".join(html.unescape(name).split())) for heading, name in cards]
    return {age: [n for h, n in named if h.startswith(word) and is_consultation(n)] for age, word in AGES.items()}


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Saint-Jean-de-Dieu search into data/communes-sjd.csv."""
    options = communes(get(SOURCE["url"]).decode("utf-8"))
    logger.info(f"{len(options)} communes")
    rows = []
    for slug, label in options:
        time.sleep(delay)
        found = page_cmps(get(SEARCH.format(slug), timeout=60, tries=4).decode("utf-8"))
        for age, cmps in found.items():
            if not cmps:
                logger.warning(f"{age} {slug}: no consultation, skipped")
                continue
            rows.append({"id": slug, "commune": label, "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
