# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CH Saint-Cyr-au-Mont-d'Or search (Rhône)
into the repository.

The page https://www.ch-st-cyr69.fr/consultation-hospitalisation/ filters, in
the browser, the records of one static file,
https://www.ch-st-cyr69.fr/carte/js/etablissements.js: a structure with its
public ("typecharge": "adultes" or "enfants"), its kind ("hospitconsult":
"consultation" or "hospitalisation") and the comma separated communes it
serves ("villes"), the strings HTML-escaped several times. Sample record::

    { nom: "CMP - Pôle G34", complement: "Hôpital local", ville: "Thizy",
      hospitconsult: "consultation", typecharge: "adultes",
      villes: "Cours-la-Ville, La Chapelle-de-Mardore, ...", ... },

The consultation records are kept. A commune the file does not list belongs to
another hospital (Saint-Jean-de-Dieu, Le Vinatier).

Usage::

    uv run parser/fetch_stcyr_communes.py   # a few seconds: one request

It writes data/communes-stcyr.csv, sorted by commune then age, read by the
build (commune_checks.py), the id being a slug of the commune label::

    id,commune,age,cmp
    thizy-les-bourgs,Thizy-les-Bourgs,a,"CMP - Pôle G34, Hôpital local, Thizy"

with the CMPs of a commune separated by " / ". After a new download, update
the "stcyr-communes" entry of data/commune-tools/69.json (edition, and the sha256 the
build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from communes import normalize_name  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["stcyr-communes"]
DATA_URL = "https://www.ch-st-cyr69.fr/carte/js/etablissements.js"
AGES = {"adultes": "a", "enfants": "c"}


def unescape(text: str) -> str:
    """
    A string of the file, its repeated HTML escaping undone and its spaces
    normalized.

    >>> unescape("rue de l&amp;amp;#039;Ancienne  Distillerie ")
    "rue de l'Ancienne Distillerie"
    """
    while (plain := html.unescape(text)) != text:
        text = plain
    return " ".join(text.split())


def records(script: str) -> list[dict[str, str]]:
    """
    The structures of the file, each with its quoted fields unescaped.

    >>> records('var etablissements = [\\n\\t{\\n\\t\\tnom: "CMP",\\n\\t\\tcp: 69400,\\n\\t\\tville: "Gleiz&amp;eacute;",\\n\\t},\\n];')
    [{'nom': 'CMP', 'ville': 'Gleizé'}]
    """
    blocks = re.findall(r"\{(.*?)\n\s*\}", script, re.S)
    return [{key: unescape(value) for key, value in re.findall(r'(\w+):\s*"(.*?)",', b)} for b in blocks]


def cmp_name(record: dict[str, str]) -> str:
    """
    The name of a structure: its title alone is shared by several addresses.

    >>> cmp_name({"nom": "CMP - Pôle G34", "complement": "Mairie", "ville": "Bois D'Oingt"})
    "CMP - Pôle G34, Mairie, Bois D'Oingt"
    >>> cmp_name({"nom": "CMP - CATTP - Pôle I14", "complement": "", "ville": "Belleville"})
    'CMP - CATTP - Pôle I14, Belleville'
    """
    return ", ".join(record[key] for key in ("nom", "complement", "ville") if record[key])


def communes(villes: str) -> list[str]:
    """
    The commune labels of a comma separated list, empty items left out.

    >>> communes("CERCIE, , ST LAGER,ST NIZIER")
    ['CERCIE', 'ST LAGER', 'ST NIZIER']
    """
    return [label for label in (part.strip() for part in villes.split(",")) if label]


@click.command()
def main() -> None:
    """Download the commune table of the Saint-Cyr search into data/communes-stcyr.csv."""
    found = records(get(DATA_URL, timeout=60, tries=4).decode("utf-8"))
    kept = [r for r in found if r["hospitconsult"] == "consultation"]
    logger.info(f"{len(found)} structures, {len(kept)} of consultation")
    # (slug, age) -> [first label met, CMPs]: the lists spell some communes
    # several ways ("ST LAGER", "Saint-Lager"), which share a slug or not.
    answers: dict[tuple[str, str], tuple[str, list[str]]] = {}
    for r in kept:
        for label in communes(r["villes"]):
            slug = normalize_name(label).replace(" ", "-")
            cmps = answers.setdefault((slug, AGES[r["typecharge"]]), (label, []))[1]
            if cmp_name(r) not in cmps:
                cmps.append(cmp_name(r))
    rows = [{"id": slug, "commune": label, "age": age, "cmp": " / ".join(cmps)} for (slug, age), (label, cmps) in answers.items()]
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
