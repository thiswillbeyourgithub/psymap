# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Ask the "Trouver mon lieu de soin" tool of the Centre Psychothérapique de
Nancy (CPN, site epsytera.fr) the adult CMP of each street of Nancy.

The tool (TOOL_URL) offers the streets of Nancy only (54000), through a
search field (a substring of the name) whose answers are capped at 20
streets: the script searches the name of each street of the Base Adresse
Nationale (BAN_URL, without its type: "Rue Saint-Jean" -> "Saint-Jean",
lost among the "saint" answers otherwise), then every word of the streets
found until no new street comes, then asks the structures of each street.
The search also answers slug copies of some streets
("saint-julien-rue-"), dropped. The answer lists the CMP of the street (two for a few) and two
structures of the whole territory (the CSAPA and the CUMP), dropped. The
tool has no child answer by street.

Usage::

    uv run parser/fetch_nancy_streets.py

It writes data/streets-nancy.csv (paths.NANCY_STREETS_FILE), one row per
street and CMP sorted by name, with the page of the CMP::

    id,voie,cmp
    2738,Rue de l'Abbé Didelot,cmp-des-pres-adultes-centre-medico-psychologique

After a new download, update street_tables.STREET_SOURCES["cpn-nancy-rues"]
(the sha256 the build checks).
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import NANCY_STREETS_FILE  # noqa: E402
from street_tables import write_table  # noqa: E402

TOOL_URL = "https://epsytera.fr/cpn/trouver-mon-lieu-de-soin-en-psychiatrie-au-cpn/"
AJAX_URL = "https://epsytera.fr/wp-admin/admin-ajax.php"
# The streets of Nancy in the Base Adresse Nationale.
BAN_URL = "https://plateforme.adresse.data.gouv.fr/lookup/54395"
# The search answers at most this many streets.
SEARCH_CAP = 20


def asker(page: str, delay: float, **base: str) -> Callable[..., list]:
    """
    The request function of an Epsytera search page: ask(action, **fields)
    posts "epsytera_structures_<action>" with the nonce of the page and the
    `base` fields, after `delay` seconds. An error answer (expired nonce...)
    is a dict, never to be read as "nothing found": it raises.
    """
    nonce = re.search(r'"nonce":"(\w+)"', get(page, tries=4).decode("utf-8")).group(1)

    def ask(action: str, **fields: str) -> list:
        time.sleep(delay)
        data = {"action": f"epsytera_structures_{action}", "nonce": nonce, **base, **fields}
        answer = json.loads(get(AJAX_URL, timeout=60, data=data, headers={"X-Requested-With": "XMLHttpRequest"}, tries=4))
        if not isinstance(answer, list):
            raise TypeError(f"{action} {fields}: unexpected answer {answer}")
        return answer

    return ask


def words(name: str) -> set[str]:
    """
    The words of a street name worth a search (3 letters or more, lower case).

    >>> sorted(words("Abbé Didelot (rue de l')"))
    ['abbé', 'didelot', 'rue']
    """
    return {w.lower() for w in re.findall(r"\w{3,}", name)}


def is_slug(display: str) -> bool:
    """
    Whether a street of the search is a slug copy of another one.

    >>> is_slug("saint-julien-rue-"), is_slug("Rue Saint-Julien"), is_slug("bellevue-chemin-de-n-impairs-du-n1-à-21-")
    (True, False, True)
    """
    return " " not in display and display == display.lower()


def ban_query(name: str) -> str:
    """
    The search of a BAN street: its name without the street type.

    >>> ban_query("Rue Saint-Jean"), ban_query("Place Stanislas"), ban_query("Grande Rue")
    ('saint-jean', 'stanislas', 'rue')
    """
    return name.split(" ", 1)[-1].lower()


def cmp_slugs(structures: list[dict]) -> list[str]:
    """
    The page names of the CMPs among the structures the tool gives a street
    (two for a few streets shared between sectors).

    >>> cmp_slugs([{"title": "CSAPA", "post_url": "https://epsytera.fr/cpn/csapa/"}, {"title": "CMP Jacquard adultes", "post_url": "https://epsytera.fr/cpn/cmp-jacquard/"}])
    ['cmp-jacquard']
    """
    found = sorted({s["post_url"].rstrip("/").rsplit("/", 1)[1] for s in structures if "CMP" in html.unescape(s["title"])})
    if not found:
        raise ValueError(f"no CMP among {[s['title'] for s in structures]}")
    return found


@click.command()
@click.option("--delay", default=0.3, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Fetch the adult CMP of each street of Nancy into data/streets-nancy.csv."""
    ask = asker(TOOL_URL, delay)

    streets: dict[int, dict] = {}
    ban = json.loads(get(BAN_URL))["voies"]
    todo, done, capped = {"", *(ban_query(v["nomVoie"]) for v in ban)}, set(), []
    while todo:
        q = todo.pop()
        done.add(q)
        found = ask("search_rues", search=q)
        if len(found) >= SEARCH_CAP:
            capped.append(q)
        for s in found:
            if s["id"] not in streets and not is_slug(s["display"]):
                streets[s["id"]] = s
                todo |= words(s["name"]) - done
    logger.info(f"{len(streets)} streets ({len(ban)} in the BAN); searches capped at {SEARCH_CAP}: {sorted(capped)}")
    rows = []
    for n, s in enumerate(sorted(streets.values(), key=lambda s: s["name"]), 1):
        filters = {"type_public": "adulte", "code_postal": "54000", "ville": "NANCY", "adresse": s["display"]}
        for cmp in cmp_slugs(ask("get_structures", filters=json.dumps(filters), establishment="cpn")):
            rows.append({"id": s["id"], "voie": s["display"], "cmp": cmp})
        if n % 100 == 0:
            logger.info(f"{n}/{len(streets)}")
    sha = write_table(NANCY_STREETS_FILE, rows)
    logger.info(f"wrote {NANCY_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES sha256 {sha!r}")


if __name__ == "__main__":
    main()
