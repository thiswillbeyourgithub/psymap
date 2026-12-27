# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search "Où consulter ?" of the CH Le
Vinatier (Lyon, Rhône) into the repository.

The page https://www.ch-le-vinatier.fr/offre-de-soins/ou-consulter-162.html
filters by commune or Lyon arrondissement, in the browser, the 110
structures of one JSON file whose URL it gives ("dataControllerUrl"), for
example « CMP/CADEO Bron » (type "1", public "2" adults, zone "8" Bron).
Kept are the structures of type "1", the type of the site's CMPs (also
"CMP/CADEO", "CMP/CATTP" and the children's structures of Villeurbanne),
the only one its map puts a marker on, and the CADEOs (intake consultation
centres) of the other types: Fontaines-sur-Saône has no other adult
consultation. The CATTPs, day hospitals, mobile teams and others are left
out, as are the structures for the elderly.

Usage::

    uv run parser/fetch_vinatier_communes.py   # about 5 s

It writes data/communes-vinatier.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    8,Bron,a,CMP/CADEO Bron

After a new download, update the "vinatier-communes" entry of data/commune-tools/69.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["vinatier-communes"]
# "public_type" of the structures: "1" is for the elderly.
AGES = {"2": "a", "3": "c"}
CMP_TYPE = "1"
# A zone of the search naming no commune.
NOT_A_COMMUNE = "Autres communes"


def data_url(page: str) -> str:
    """
    The URL of the JSON of the structures, relative to the root of the site
    (its "cHash" changes with the site).

    >>> data_url('x.map.dataControllerUrl = "offre-de-soins/json/Structure.html?cHash=ab12";')
    '/offre-de-soins/json/Structure.html?cHash=ab12'
    """
    m = re.search(r'dataControllerUrl\s*=\s*"([^"]+)"', page)
    if m is None:
        raise ValueError("no dataControllerUrl in the page: it changed")
    return "/" + m.group(1).lstrip("/")


def commune_rows(structures: list[dict]) -> list[dict[str, str]]:
    """
    The rows of the table: for each zone and age, the CMPs serving it. A
    structure without zones has the string "0" for "zone".

    >>> s = {"type": "1", "public_type": {"uid": "2"}, "name": "CMP  A", "zone": [{"uid": "8", "name": "Bron"}]}
    >>> commune_rows([s, {**s, "name": "CMP B"}, {**s, "type": "3"}, {**s, "type": "7", "name": "CADEO C"}, {**s, "zone": "0"}])
    [{'id': '8', 'commune': 'Bron', 'age': 'a', 'cmp': 'CADEO C / CMP A / CMP B'}]
    """
    cmps: dict[tuple[str, str, str], set[str]] = {}
    for s in structures:
        age = AGES.get(s["public_type"]["uid"])
        if not (s["type"] == CMP_TYPE or s["name"].startswith("CADEO")) or age is None or not isinstance(s["zone"], list):
            continue
        for zone in s["zone"]:
            if zone["name"] != NOT_A_COMMUNE:
                cmps.setdefault((zone["uid"], " ".join(zone["name"].split()), age), set()).add(" ".join(s["name"].split()))
    return [{"id": i, "commune": c, "age": a, "cmp": " / ".join(sorted(names))} for (i, c, a), names in cmps.items()]


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between the two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Vinatier search into data/communes-vinatier.csv."""
    url = urllib.parse.urljoin(SOURCE["url"], data_url(get(SOURCE["url"], tries=4).decode("utf-8")))
    time.sleep(delay)
    answer = json.loads(get(url + "&structuresRequest=", tries=4))
    structures = list(answer["results"].values())
    logger.info(f"{len(structures)} structures")
    write_tool_table(SOURCE, commune_rows(structures))


if __name__ == "__main__":
    main()
