# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the EPSM de l'Aube search ("Votre structure de
soins", Aube) into the repository.

The search, https://www.epsm-aube.fr/patients-famille/psychiatrie-pour-adulte/soins-ambulatoires/votre-structure-de-soins/,
takes a public (6 adults, 7 children and teenagers), an age (3 for 3 to 11
years, "All" for the adults), a postcode and a commune name, both typed (no
list: every commune of the department in data/geo-api-communes.json is asked
with each of its postcodes), for example
https://www.epsm-aube.fr/recherche/structures?personne=6&age=All&cp=10100&ville=Romilly-sur-Seine
lists « Centre Médico Psychologique Ouest Adulte » (the day hospitals and
other structures listed are left out). Troyes, which the search splits by
street, is skipped. A commune it answers no CMP for is logged and left out.

Usage::

    uv run parser/fetch_aube_communes.py   # about 25 min

It writes data/communes-aube.csv (paths.commune_tool_file), in the format of
the commune tools (commune_checks.COMMUNE_TOOLS), the id being the INSEE
code::

    id,commune,age,cmp
    10323,Romilly-sur-Seine (10100),a,Centre Médico Psychologique Ouest Adulte

After a new download, update commune_checks.COMMUNE_TOOLS["aube-communes"]
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402

SOURCE = COMMUNE_TOOLS["aube-communes"]
SEARCH = "https://www.epsm-aube.fr/recherche/structures"
# The "personne" and "age" of the search.
PUBLICS = {"a": ("6", "All"), "c": ("7", "3")}
TROYES = "10387"


def page_cmps(page: str) -> list[str]:
    """
    The CMPs a result page lists: the titles of its results (after
    "ajax_search", the map markers before it listing every structure)
    starting with "CMP" or "Centre Médico Psychologique", spaces normalized,
    without repeats.

    >>> page_cmps('<div data-title="CMP hors résultats"></div><div class="ajax_search">'
    ...           '<div data-title=" CMP/CATTG &quot;Préludes&quot;"></div><div data-title="HDJ"></div></div>')
    ['CMP/CATTG "Préludes"']
    """
    start = page.find('class="ajax_search"')
    if start < 0:
        raise ValueError("no ajax_search in the page: it changed")
    titles = [" ".join(html.unescape(t).split()) for t in re.findall(r'data-title="([^"]*)"', page[start:])]
    return list(dict.fromkeys(t for t in titles if t.startswith(("CMP", "Centre Médico Psychologique"))))


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSM de l'Aube search into data/communes-aube.csv."""
    communes = [c for d in SOURCE["depts"] for c in json.loads(COMMUNES_FILE.read_text())[d] if c["code"] != TROYES]
    logger.info(f"{len(communes)} communes")
    rows = []
    for n, commune in enumerate(communes, 1):
        for cp in commune["codesPostaux"]:
            for age, (public, years) in PUBLICS.items():
                time.sleep(delay)
                query = urlencode({"personne": public, "age": years, "cp": cp, "ville": commune["nom"], "rue": ""})
                cmps = page_cmps(get(f"{SEARCH}?{query}", timeout=60, tries=4).decode("utf-8"))
                if not cmps:
                    logger.warning(f"{age} {commune['nom']} ({cp}): no CMP, skipped")
                    continue
                rows.append({"id": commune["code"], "commune": f"{commune['nom']} ({cp})", "age": age, "cmp": " / ".join(cmps)})
        if n % 50 == 0:
            logger.info(f"{n}/{len(communes)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
