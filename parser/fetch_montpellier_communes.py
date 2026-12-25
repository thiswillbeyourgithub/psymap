# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the child psychiatry search of the CHU de
Montpellier (Médecine psychologique de l'enfant et de l'adolescent, MPEA)
into the repository.

The search field of https://www.chu-montpellier.fr/fr/mpea-217 shows the
contact block of a commune's child sector, from two arrays of the script of
the page: ``var base=[...]`` (323 commune labels, "ABEILHAN", "AIRES (LES)")
and ``var corresp=[...]`` (the id of the block of each, "secteur4beziers",
"secteur1mtplunel", "secteurlevigan"...). For example "LUNEL" gives the block
"secteur1mtplunel" (MPEA secteur 1, Saint Eloi / Lunel). There is no request
per commune: the page is the whole tool, and the cmp column keeps the block
id. Montpellier, split by quarter, leads to a page of its own and is left out,
like the labels naming no single commune (see SKIPPED). The page prints no
postcode: the fetcher adds the one of the commune (data/geo-api-communes.json),
in the Hérault, or in the Hérault or the Gard for the Le Vigan block (Ganges,
Sauve), to tell them apart.

Usage::

    uv run parser/fetch_montpellier_communes.py   # one request, a few seconds

It writes data/communes-montpellier.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    LUNEL,LUNEL 34400,c,secteur1mtplunel

After a new download, update commune_checks.COMMUNE_TOOLS["chu-montpellier-mpea"]
(edition, and the sha256 the build checks; a new block needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from communes import normalize_name, postcodes  # noqa: E402
from downloads import get  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402

SOURCE = COMMUNE_TOOLS["chu-montpellier-mpea"]
# The block of Montpellier, which redirects to a page splitting the city by
# quarter.
SPLIT_BLOCK = "montpellier"
# Labels naming no single commune. "BALARUC" stands for both Balaruc-les-Bains
# and Balaruc-le-Vieux. "MONTAULT" (Le Vigan block) is no commune of the
# Hérault or the Gard: Montoulieu (34) or Montdardier (30), both near Ganges
# and both 30I02 in the ANAP map, could be meant. "LES MAZES" is a place of
# Saint-Aunès or Le Crès (streets of the BAN), both of the same block.
SKIPPED = {"BALARUC", "LES MAZES", "MONTAULT"}
# The block whose communes are of the Gard too (Monoblet, Sauve); the others
# are of the Hérault only, which tells "MONS" or "SAINT BRES" from the
# communes of the same name in the Gard.
GARD_BLOCK = "secteurlevigan"


def js_array(page: str, name: str) -> list[str]:
    """
    The strings of the inline javascript array `name` of the page.

    >>> js_array("var base= ['AGDE','AIRES (LES)'];\\nvar corresp=['secteur4beziers'];", "base")
    ['AGDE', 'AIRES (LES)']
    """
    m = re.search(rf"var {name}\s*=\s*\[(.*?)\];", page, re.DOTALL)
    if m is None:
        raise ValueError(f"no array {name!r} in the page")
    return re.findall(r"'([^']*)'", m.group(1))


def commune_blocks(page: str) -> list[tuple[str, str]]:
    """
    The (commune label, block id) pairs of the search page.

    >>> commune_blocks("var base= ['AGDE','LUNEL'];\\nvar corresp=['secteur4beziers','secteur1mtplunel'];")
    [('AGDE', 'secteur4beziers'), ('LUNEL', 'secteur1mtplunel')]
    """
    labels, blocks = js_array(page, "base"), js_array(page, "corresp")
    if len(labels) != len(blocks):
        raise ValueError(f"{len(labels)} communes but {len(blocks)} blocks")
    return list(zip(labels, blocks))


def label_postcode(name: str, postcode: dict[tuple[str, str], str], depts: list[str]) -> str | None:
    """
    The postcode of a commune name in the only one of `depts` having it,
    None if none or several do.

    >>> codes = {("34", "ganges"): "34190", ("30", "sauve"): "30610", ("34", "fos"): "34320", ("30", "fos"): "30000"}
    >>> [label_postcode(n, codes, ["34", "30"]) for n in ("GANGES", "SAUVE", "FOS", "NULLE PART")]
    ['34190', '30610', None, None]
    """
    found = [postcode[d, normalize_name(name)] for d in depts if (d, normalize_name(name)) in postcode]
    return found[0] if len(found) == 1 else None


@click.command()
def main() -> None:
    """Download the commune table of the MPEA search into data/communes-montpellier.csv."""
    pairs = commune_blocks(get(SOURCE["url"], tries=4).decode("utf-8"))
    logger.info(f"{len(pairs)} communes")
    postcode = postcodes(json.loads(COMMUNES_FILE.read_text(encoding="utf-8")))
    rows = []
    for label, block in pairs:
        if block == SPLIT_BLOCK or label in SKIPPED:
            logger.info(f"{label!r} -> {block!r}: no single commune or sector, skipped")
            continue
        commune = SOURCE["renames"].get(label, label)
        depts = SOURCE["depts"] if block == GARD_BLOCK else ["34"]
        code = label_postcode(commune, postcode, depts)
        if code is None:
            logger.warning(f"{label!r} ({block}): no single commune {commune!r} in {depts}, add it to renames; skipped")
            continue
        rows.append({"id": label, "commune": f"{label} {code}", "age": "c", "cmp": block})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
