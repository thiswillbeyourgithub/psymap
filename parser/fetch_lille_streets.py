# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the street tables of Lille and Roubaix from the GHT Psychiatrie
Nord - Pas-de-Calais search tool into the repository.

The tool, "Trouver un CMP" on https://www.ghtpsy-npdc.fr/trouver-cmp, asks
for the age (adult or child), a town and, for Lille and Roubaix, a street (a
select per city, about 1270 and 970 options, shared by both ages). The form
redirects to a result page whose URL ends with the node of the CMP, for
example for "Abélard (rue)" in Lille, option 5347:
/trouver-cmp/cmp/0/219/5347/65 titled "CMP et CATTP 59G24 Franco Basaglia",
and for a child /trouver-cmp/cmp/1/221/5347/80 "CMP 59I04 Nouveau Siècle".
The sector is in the title. Many streets share a node, so each node page is
read once.

Usage::

    uv run parser/fetch_lille_streets.py   # about 1 h 30: two requests per street

It writes data/streets-lille.csv and data/streets-roubaix.csv
(paths.LILLE_STREETS_FILE, paths.ROUBAIX_STREETS_FILE), sorted by street,
read by the build (street_tables.py)::

    id,voie,adulte,enfant
    5347,Abélard (rue),CMP et CATTP 59G24 Franco Basaglia,CMP 59I04 Nouveau Siècle

After a new download, update street_tables.STREET_SOURCES["ght-psy-npdc-lille-rues"]
and ["ght-psy-npdc-roubaix-rues"] (edition, and the sha256 the build checks;
a new CMP needs its sector).
"""

from __future__ import annotations

import html
import re
import sys
import time
import urllib.error
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get, redirect_target  # noqa: E402
from street_tables import STREET_SOURCES, select_options, write_table  # noqa: E402

URL = STREET_SOURCES["ght-psy-npdc-lille-rues"]["url"]
# Per source: its town option per age (adult form "villes0", child "villes1") and its street select.
CITIES = {
    "ght-psy-npdc-lille-rues": ({"adulte": "219", "enfant": "221"}, "rues_lille"),
    "ght-psy-npdc-roubaix-rues": ({"adulte": "220", "enfant": "222"}, "rues_roubaix"),
}
AGES = {"adulte": "0", "enfant": "1"}
# Towns merged into Lille that the tool lists as towns, logged for the ANAP comparison.
ASSOCIATED = {"Lomme": {"adulte": "7658", "enfant": "223"}, "Hellemmes": {"adulte": "7663", "enfant": "247"}}


def structure_title(page: str) -> str:
    """
    The title of the CMP of a result page.

    >>> structure_title('<h2 class="structure-title"><span>CMP 59I04 Nouveau Si&egrave;cle</span></h2>')
    'CMP 59I04 Nouveau Siècle'
    """
    m = re.search(r'class="structure-title"><span>([^<]+)', page)
    if m is None:
        raise ValueError("no structure title in the page: it changed")
    return html.unescape(m.group(1)).strip()


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the street tables of the GHT Psychiatrie NPDC tool into data/streets-lille.csv and data/streets-roubaix.csv."""
    page = get(URL).decode("utf-8")
    build_id = re.search(r'name="form_build_id" value="([^"]+)"', page).group(1)
    titles: dict[str, str] = {}

    def cmp(age: str, town: str, street: tuple[str, str] | None) -> str:
        form = {"age": AGES[age], f"villes{AGES[age]}": town, "op": "Chercher", "form_id": "ght_rdv_form", "form_build_id": build_id}
        if street:
            form[street[0]] = street[1]
        for attempt in range(2):
            try:
                target = redirect_target(URL, form)
                break
            except urllib.error.HTTPError as e:
                # Some streets answer 500 (a child street without CMP), retried once in case it is transient.
                logger.warning(f"{age} {town} {street}: {e}, attempt {attempt + 1}")
                time.sleep(3)
        else:
            return ""
        time.sleep(delay)
        if "/cmp/" not in target:
            return ""
        node = target.rsplit("/", 1)[1]
        if node not in titles:
            titles[node] = structure_title(get(target).decode("utf-8"))
            logger.info(f"node {node}: {titles[node]}")
            time.sleep(delay)
        return titles[node]

    for name, towns in ASSOCIATED.items():
        logger.info(f"{name}: " + ", ".join(f"{age} {cmp(age, town, None)!r}" for age, town in towns.items()))
    for key, (towns, select) in CITIES.items():
        options = select_options(page, f'name="{select}"')
        logger.info(f"{key}: {len(options)} streets")
        rows = []
        for n, (sid, name) in enumerate(options, 1):
            rows.append({"id": sid, "voie": name} | {age: cmp(age, town, (select, sid)) for age, town in towns.items()})
            if n % 100 == 0:
                logger.info(f"{n}/{len(options)}")
        rows.sort(key=lambda r: (r["voie"], int(r["id"])))
        file = STREET_SOURCES[key]["file"]
        sha = write_table(file, rows)
        logger.info(f"wrote {file} ({len(rows)} rows): now update STREET_SOURCES[{key!r}] edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
