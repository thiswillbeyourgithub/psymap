# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CH des Pyrénées search ("Où consulter",
Pau, Pyrénées-Atlantiques) into the repository.

The form of https://www.ch-pyrenees.fr/ou-consulter/ (adults or children, a
commune of about 350) leads to a structure page. It is built on two
WordPress types the site's API lists: the structures ("secteurs", about 20,
each with an age type and its communes) and the communes
("secteurs_communes" terms), for example
https://www.ch-pyrenees.fr/wp-json/wp/v2/secteurs?per_page=100 answers::

    {"id": 1230, "modified": "2026-11-09T12:53:35", "title": {"rendered": "C.M.P./H.J. Mourenx"},
     "secteurs_types": [55], "secteurs_communes": [368, ...], ...}

Left out: the structures of no adult or child type (the form does not list
them), the old empty page "C.M.P. de Mauléon" doubling "C.M.P. Mauléon", and
the terms that are no commune (among them "Tout le territoire Béarn Soule",
the only one of the teenagers' CMP). Also the adults of Pau: the tool names
one CMP for the whole town, which the ANAP splits between four sectors.

Usage::

    uv run parser/fetch_pyrenees_communes.py   # about 10 s

It writes data/communes-pyrenees.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    mourenx,Mourenx,a,C.M.P./H.J. Mourenx

After a new download, update the "pyrenees-communes" entry of data/commune-tools/64.json
(edition: the month of the latest "modified" the run logs, and the sha256
the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["pyrenees-communes"]
API = "https://www.ch-pyrenees.fr/wp-json/wp/v2/"
# The "secteurs_types" terms of the form's two lists.
AGES = {55: "a", 403: "c"}
# The old page "C.M.P. de Mauléon", of a single commune.
STUBS = {900}
# The commune whose adults the ANAP splits between sectors.
PAU = "pau"
# Terms that are no commune ("Louvie-" is half of "Louvie-Soubiron", whose
# other half, the term "Soubiron", is renamed in COMMUNE_TOOLS).
NOT_COMMUNES = {"Commune", "Louvie-", "Tout le territoire Béarn Soule"}


def title(record: dict) -> str:
    """
    The name of a structure record, entities decoded and spaces normalized.

    >>> title({"title": {"rendered": "C.M.P.E.A./H.J. Orthez (enfants &amp;  adolescents)"}})
    'C.M.P.E.A./H.J. Orthez (enfants & adolescents)'
    """
    return " ".join(html.unescape(record["title"]["rendered"]).split())


def table(records: list[dict], terms: list[dict]) -> list[dict[str, str]]:
    """
    The rows of the tool: for each commune term and age, the structures
    listing it.

    Parameters
    ----------
    records : list[dict]
        The "secteurs" records of the API.
    terms : list[dict]
        The "secteurs_communes" terms of the API.

    Returns
    -------
    list[dict[str, str]]
        Rows id (term slug), commune, age, cmp (names joined by " / ").

    Examples
    --------
    >>> records = [{"id": 1, "title": {"rendered": "CMP X"}, "secteurs_types": [55], "secteurs_communes": [7, 8]}]
    >>> terms = [{"id": 7, "slug": "mourenx", "name": "Mourenx"}, {"id": 8, "slug": "commune", "name": "Commune"}]
    >>> table(records, terms)
    [{'id': 'mourenx', 'commune': 'Mourenx', 'age': 'a', 'cmp': 'CMP X'}]
    """
    communes = {t["id"]: (t["slug"], html.unescape(t["name"])) for t in terms}
    cmps: dict[tuple[str, str, str], set[str]] = {}
    for record in records:
        if record["id"] in STUBS:
            continue
        for age in (AGES[t] for t in record["secteurs_types"] if t in AGES):
            for term in record["secteurs_communes"]:
                slug, name = communes[term]
                if name not in NOT_COMMUNES and (slug, age) != (PAU, "a"):
                    cmps.setdefault((slug, name, age), set()).add(title(record))
    return [{"id": s, "commune": n, "age": a, "cmp": " / ".join(sorted(c))} for (s, n, a), c in cmps.items()]


def listing(kind: str, delay: float) -> list[dict]:
    """All the items of an API collection, 100 per page."""
    items: list[dict] = []
    page = 1
    while True:
        time.sleep(delay)
        batch = json.loads(get(f"{API}{kind}?per_page=100&page={page}", tries=4))
        items += batch
        # A short page is the last one.
        if len(batch) < 100:
            return items
        page += 1


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CH des Pyrénées search into data/communes-pyrenees.csv."""
    records = listing("secteurs", delay)
    terms = listing("secteurs_communes", delay)
    logger.info(f"{len(records)} structures, {len(terms)} commune terms")
    used = [r["modified"] for r in records if r["id"] not in STUBS and set(r["secteurs_types"]) & set(AGES) and r["secteurs_communes"]]
    logger.info(f"latest modification of a structure: {max(used)}")
    write_tool_table(SOURCE, table(records, terms))


if __name__ == "__main__":
    main()
