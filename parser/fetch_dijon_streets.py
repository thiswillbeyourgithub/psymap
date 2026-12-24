# /// script
# requires-python = ">=3.10"
# dependencies = ["loguru"]
# ///
"""
Download the streets of Dijon of the site « Ma santé mentale en Côte-d'Or »
of the PTSM 21 into the repository.

The site tags the page of each CMP with the streets of Dijon it serves
(WordPress taxonomy "rues": https://www.ptsm21.fr/rues/allee-albert-colombet/
lists "CMP CATTP HDJ CARNOT – CHLC"). Two adult CMPs share Dijon, Carnot and
Les Coteaux du Suzon, and two child ones, Is-sur-Tille and Petits Pas (Les
Rondeaux, the same sector, has the same streets). The terms of a page come
from the site's API, e.g.
https://www.ptsm21.fr/wp-json/wp/v2/rues?post=4569&per_page=100&page=1.

The adult and child pages spell some streets differently ("AVENUE
JEANJAURES" and "AVENUE JEAN JAURES", "RUE DU ONZE NOVEMBRE" and "RUE DU 11
NOVEMBRE") and cut some differently ("RUE DE LA LIBERTE Pairs 2 à 52"): each
adult street takes the child CMP of the same street (child_cmp), else none.

Usage::

    uv run parser/fetch_dijon_streets.py   # a few seconds

It writes data/streets-dijon.csv (paths.DIJON_STREETS_FILE), the adult
streets sorted by name, read by the build (street_tables.py), "id" being the
slug of the street's page on the site::

    id,voie,adulte,enfant
    allee-albert-colombet,ALLEE ALBERT COLOMBET,CMP CATTP HDJ CARNOT – CHLC,

After a new download, update street_tables.STREET_SOURCES["ptsm21-dijon-rues"]
(edition, and the sha256 the build checks; a new CMP needs its sector).
"""

from __future__ import annotations

import html
import json
import sys
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from communes import normalize_name  # noqa: E402
from downloads import get  # noqa: E402
from paths import DIJON_STREETS_FILE  # noqa: E402
from street_tables import dijon_split, write_table  # noqa: E402

API = "https://www.ptsm21.fr/wp-json/wp/v2"
# Post ids of the CMP pages serving Dijon, adult then child.
ADULT_POSTS = (4569, 4573)  # Carnot, Les Coteaux du Suzon
CHILD_POSTS = (5886, 5710)  # Is-sur-Tille, Petits Pas


def street_keys(raw: str) -> tuple[str, str, str, tuple[str, str]]:
    """
    The keys a street is matched on, from the strictest: its name with its
    house numbers, without them, its letters and digits only, and its type
    and last word (hyphenated names kept whole).

    >>> street_keys("AVENUE JEANJAURES Pairs 2 à 8")
    ('AVENUE JEANJAURES Pairs 2 à 8', 'AVENUE JEANJAURES', 'avenuejeanjaures', ('avenue', 'jeanjaures'))
    >>> street_keys("RUE DE FONTAINE-LES-DIJON")[3]
    ('rue', 'fontainelesdijon')
    """
    name = dijon_split(raw)[0]
    return raw, name, normalize_name(name).replace(" ", ""), (normalize_name(name).split()[0], normalize_name(name.split()[-1]).replace(" ", ""))


def child_cmp(child: dict[str, str]) -> Callable[[str], str]:
    """
    The child CMP of an adult street: that of the child streets sharing its
    first key of street_keys when they all have the same, the last key
    (type and last word) also needing a single child street name. "" when
    none matches.

    >>> cmp = child_cmp({"RUE DU 11 NOVEMBRE": "A", "RUE DE LA LIBERTE Pairs 2 à 40": "A",
    ...                  "RUE DE LA LIBERTE Pairs 42 à fin": "B", "AVENUE JEAN JAURES": "B"})
    >>> cmp("RUE DU ONZE NOVEMBRE"), cmp("AVENUE JEANJAURES"), cmp("RUE DE LA LIBERTE Pairs 2 à 52")
    ('A', 'B', '')
    """
    cmps: list[dict] = [defaultdict(set) for _ in range(4)]
    names: dict[tuple[str, str], set[str]] = defaultdict(set)
    for street, c in child.items():
        keys = street_keys(street)
        for level, k in enumerate(keys):
            cmps[level][k].add(c)
        names[keys[3]].add(keys[1])

    def match(street: str) -> str:
        keys = street_keys(street)
        for level, k in enumerate(keys):
            if k in cmps[level]:
                found = cmps[level][k]
                if len(found) == 1 and (level < 3 or len(names[k]) == 1):
                    return next(iter(found))
                if level >= 1:
                    # The same street cut differently: no guess from a looser key.
                    return ""
        return ""

    return match


def streets(post: int) -> dict[str, str]:
    """The streets of a CMP page, as {name: slug}, all pages of the API."""
    out, page = {}, 1
    while True:
        terms = json.loads(get(f"{API}/rues?post={post}&per_page=100&page={page}&_fields=name,slug", timeout=30))
        out |= {html.unescape(t["name"]): t["slug"] for t in terms}
        if len(terms) < 100:
            return out
        page += 1


def title(post: int) -> str:
    """The title of a CMP page, e.g. "CMP CATTP HDJ CARNOT – CHLC"."""
    return html.unescape(json.loads(get(f"{API}/pages/{post}?_fields=title", timeout=30))["title"]["rendered"])


def main() -> None:
    """Download the streets of Dijon of the PTSM 21 site into data/streets-dijon.csv."""
    titles = {post: title(post) for post in ADULT_POSTS + CHILD_POSTS}
    adult = {name: (slug, titles[post]) for post in ADULT_POSTS for name, slug in streets(post).items()}
    child = {name: titles[post] for post in CHILD_POSTS for name in streets(post)}
    match = child_cmp(child)
    rows = [{"id": slug, "voie": name, "adulte": cmp, "enfant": match(name)} for name, (slug, cmp) in adult.items()]
    rows.sort(key=lambda r: (r["voie"], r["id"]))
    blank = sum(not r["enfant"] for r in rows)
    sha = write_table(DIJON_STREETS_FILE, rows)
    logger.info(f"wrote {DIJON_STREETS_FILE} ({len(rows)} adult streets of {len(child)} child ones, {blank} without child CMP): "
                f"now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
