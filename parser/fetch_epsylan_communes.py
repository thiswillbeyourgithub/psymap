# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the EPSYLAN search ("Où consulter",
Loire-Atlantique) into the repository.

The search, https://www.ch-epsylan.fr/ou-consulter/, answers by GET a
commune slug of its "ville" select (about 220, from "abbaretz") and an age
("un-enfant-ou-adolescent" for 0 to 17, "adulte" for 18 to 64; the over 65
are left out), for example
https://www.ch-epsylan.fr/ou-consulter/?ville=blain&cible=un-enfant-ou-adolescent
lists « Centre Médico-Psychologique (CMP) pour enfants et adolescents » at
15, rue Pierre Morin, 44130 Blain. It answers for the whole department, often
with another hospital ("CH Georges Daumézon", "CHU de Nantes – Hôpital
Saint Jacques"). The EPSYLAN CMPs share a few generic names, so a CMP is
its name followed by the town of its address: "Centre Médico-Psychologique
(CMP) pour enfants et adolescents, Blain". Nantes is split into quarter
options, which the ANAP map splits by street: left out.

Usage::

    uv run parser/fetch_epsylan_communes.py   # about 10 min

It writes data/communes-epsylan.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    blain,Blain,c,"Centre Médico-Psychologique (CMP) pour enfants et adolescents, Blain"

After a new download, update the "epsylan-communes" entry of data/commune-tools/44.json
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

from commune_checks import COMMUNE_TOOLS, write_tool_table
from downloads import get
from street_tables import select_options

SOURCE = COMMUNE_TOOLS["epsylan-communes"]
CIBLES = {"a": "adulte", "c": "un-enfant-ou-adolescent"}
# Slug prefix of the Nantes quarters, which the map splits by street.
NANTES_QUARTER = "nantes-quartier-"


def clean(markup: str) -> str:
    """
    The text of an HTML fragment, tags removed and spaces normalized.

    >>> clean(" CH Georges Daum&eacute;zon <b>x</b>&nbsp;")
    'CH Georges Daumézon x'
    """
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def town(address: str) -> str:
    """
    The town of an address of the search: its last line, without the
    postcode and the "cedex".

    >>> town("55, rue Georges Clémenceau</br>BP 34216</br>44342 Bouguenais cedex")
    'Bouguenais'
    >>> town("85, rue Saint-Jacques</br>44093 Nantes cedex 1"), town("540 boulevard du Docteur Moutel</br>44150 Ancenis - Saint-Géréon")
    ('Nantes', 'Ancenis - Saint-Géréon')
    """
    last = clean(re.split(r"</?br\s*/?>", address)[-1])
    return re.sub(r"\s+cedex\b.*$", "", re.sub(r"^\d{5}\s+", "", last), flags=re.IGNORECASE)


def page_cmps(page: str) -> list[str]:
    """
    The structures an answer lists: the "single" blocks of its result list,
    each as "<name>, <town of its address>" (none for "Aucun résultat").

    >>> page_cmps('<div class="centers__list" id="filters" ><div class = "single"><h2 class="single__center__name"> CH Georges Daumézon </h2>'
    ...           '<a class="single__center__address" href="x">55, rue G.</br>44342 Bouguenais cedex </a></div>')
    ['CH Georges Daumézon, Bouguenais']
    >>> page_cmps('<div class="centers__list"  ><div class="centers__noresult">Aucun résultat</div></div>')
    []
    """
    start = page.find('class="centers__list"')
    if start < 0:
        raise ValueError("no result list in the page: it changed")
    cmps = []
    for block in re.split(r'<div class\s*=\s*"single">', page[start:])[1:]:
        name = re.search(r'class="single__center__name">(.*?)</h2>', block, re.DOTALL)
        address = re.search(r'class="single__center__address"[^>]*>(.*?)</(?:a|div)>', block, re.DOTALL)
        if name is None or address is None:
            raise ValueError(f"a result without name or address: {block[:200]!r}")
        cmps.append(f"{clean(name.group(1))}, {town(address.group(1))}")
    return cmps


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSYLAN search into data/communes-epsylan.csv."""
    options = select_options(get(SOURCE["url"]).decode("utf-8"), 'name="ville"', r'[^"]+')
    communes = [(slug, label) for slug, label in options if not slug.startswith(NANTES_QUARTER)]
    logger.info(f"{len(communes)} communes ({len(options) - len(communes)} Nantes quarters left out)")
    rows = []
    for slug, label in communes:
        for age, cible in CIBLES.items():
            time.sleep(delay)
            cmps = page_cmps(get(f"{SOURCE['url']}?ville={slug}&cible={cible}", timeout=60, tries=4).decode("utf-8"))
            if not cmps:
                logger.warning(f"{age} {slug}: no CMP, skipped")
                continue
            rows.append({"id": slug, "commune": label, "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
