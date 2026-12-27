# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the EPSM du Loiret Georges Daumézon search
("Où consulter ?", Loiret) into the repository.

The form of https://www.epsm-loiret.fr/ou-consulter/ ("www" required) posts a
profile (18 adults, 19 children and teenagers) and a commune id of its select
(about 280, "3482" for Olivet), and answers the CMP in a "blocStructure"
heading, for example « CMP Orléans Frantz Fanon » for the adults of Olivet
and « CMP Orléans La Bascule » for its children. Orléans is split by street
(a second select): left out, like the entries of its select that are no
commune ("Canton de Beaugency", "Certaines rues ..."). A commune without answer (the four of the Loir-et-Cher
it lists, like Binas) gets no row, and Montargis is not even listed. The child
CMPs get " (enfants)" after their name, since the search names "CMP Pithiviers"
both the adult and the child one.

Usage::

    uv run parser/fetch_loiret_communes.py   # about 12 min

It writes data/communes-loiret.csv (paths.commune_tool_file), in the format
of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    3482,Olivet,a,CMP Orléans Frantz Fanon

After a new download, update the "loiret-communes" entry of data/commune-tools/45.json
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

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["loiret-communes"]
PROFILS = {"a": "18", "c": "19"}
# The commune the search splits by street.
ORLEANS = "3287"

def is_commune(cid: str, label: str) -> bool:
    """
    Whether an option of the select is a commune of the Loiret the search
    answers without a street.

    >>> is_commune("3482", "Olivet"), is_commune("1274", "Canton de Beaugency"), is_commune("3287", "Orléans")
    (True, False, False)
    """
    return cid not in ("00", ORLEANS) and not re.match(r"(canton|certaines rues)\b", label, re.I)


def page_cmps(page: str) -> list[str]:
    """
    The structures an answer lists: the headings of its "blocStructure"
    blocks, spaces normalized.

    >>> page_cmps('<div class="blocStructure">\\n<h4>CMP Orléans  Frantz Fanon</h4>')
    ['CMP Orléans Frantz Fanon']
    """
    heads = re.findall(r'class="blocStructure">\s*<h4>(.*?)</h4>', page, re.S)
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", "", h)).split()) for h in heads]


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Loiret search into data/communes-loiret.csv."""
    options = [o for o in select_options(get(SOURCE["url"]).decode("utf-8"), 'name="ville"') if is_commune(*o)]
    logger.info(f"{len(options)} communes")
    rows = []
    for cid, label in options:
        for age, profil in PROFILS.items():
            time.sleep(delay)
            fields = {"profil": profil, "ville": cid, "cache": "valid"}
            cmps = page_cmps(get(SOURCE["url"], timeout=60, data=fields, tries=4).decode("utf-8"))
            if not cmps:
                logger.warning(f"{age} {cid} {label!r}: no CMP, skipped")
                continue
            # "CMP Pithiviers" names both the adult and the child CMP of a
            # town, of different sectors: "cmps" needs them told apart.
            if age == "c":
                cmps = [f"{c} (enfants)" for c in cmps]
            rows.append({"id": cid, "commune": label, "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
