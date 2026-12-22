# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the street list of Tarbes of the Hôpitaux de Lannemezan into the
repository.

The page https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/secteur-de-rattachement/
posts the text typed in its street field (``rue=...``) to
ajax.secteurs-rattachement.php, which lists the streets of Tarbes containing
it with their pole, e.g.::

    <li><strong>Nansouty (de)</strong> : Secteur de Tarbes Sud - Lourdes</li>

It matches the text anywhere in the name, case-insensitively, and shows at
most 200 streets: a search reaching that cap is split into the longer
searches made of it and a character of those names before or after it
(``a`` into ``ab``, ``ba``...). Spaces are left out: the search treats
them apart (``a a a`` matches 200 streets).

Usage::

    uv run parser/fetch_tarbes_streets.py

It writes data/streets-tarbes.csv (paths.TARBES_STREETS_FILE), sorted by
street, read by the build (street_tables.py)::

    voie,secteur
    Nansouty (de),Secteur de Tarbes Sud - Lourdes

After a new download, update street_tables.STREET_SOURCES["ch-lannemezan-tarbes-rues"]
(edition, and the sha256 the build checks; a new pole needs its sector).
"""

from __future__ import annotations

import html
import re
import string
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import TARBES_STREETS_FILE  # noqa: E402
from street_tables import write_table  # noqa: E402

SEARCH = "https://www.ch-lannemezan.fr/ajax.secteurs-rattachement.php"
CAP = 200
ITEM_RE = re.compile(r"<li><strong>(.*?)</strong>\s*:\s*(.*?)</li>", re.S)


def streets(page: str) -> dict[str, str]:
    """
    The streets of an answer, with their pole.

    >>> streets("<ul><li><strong>Adour (ch. de l&#039;)</strong> : Secteur de Tarbes Nord - Bagnères</li></ul>")
    {"Adour (ch. de l')": 'Secteur de Tarbes Nord - Bagnères'}
    >>> streets('<p class="alert alert-warning">Votre recherche n\\'a donné aucun résultat.</p>')
    {}
    """
    return {html.unescape(k).strip(): html.unescape(v).strip() for k, v in ITEM_RE.findall(page)}


def search(text: str, found: dict[str, str], done: set[str]) -> None:
    """Add to `found` the streets containing `text`, splitting the searches reaching the cap (`done`: the searches made)."""
    if text in done:
        return
    done.add(text)
    got = streets(get(SEARCH, data={"rue": text}).decode("utf-8"))
    for k, v in got.items():
        if found.setdefault(k, v) != v:
            raise ValueError(f"{k!r}: two poles {found[k]!r} and {v!r}")
    if len(got) >= CAP:
        chars = sorted({c for k in got for c in k.lower()} - {" "})
        logger.info(f"{text!r}: {len(got)} streets, splitting on {len(chars)} characters")
        for c in chars:
            search(text + c, found, done)
            search(c + text, found, done)


@click.command()
def main() -> None:
    """Download the Tarbes street list of the Hôpitaux de Lannemezan into data/streets-tarbes.csv."""
    found: dict[str, str] = {}
    done: set[str] = set()
    for c in string.ascii_lowercase + string.digits:
        search(c, found, done)
    rows = [{"voie": k, "secteur": v} for k, v in sorted(found.items())]
    sha = write_table(TARBES_STREETS_FILE, rows)
    logger.info(f"wrote {TARBES_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
