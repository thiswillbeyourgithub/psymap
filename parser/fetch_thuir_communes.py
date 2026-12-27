# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CH de Thuir search ("Prendre un 1er
contact", Pyrénées-Orientales) into the repository.

The form of
https://www.ch-thuir.fr/patient-es-et-aidant-es/pour-une-premiere-consultation/prendre-un-1er-contact/
posts a profile ("Adultes", "Enfants" for the under 12, two teenager
profiles left out) and a commune id of its select (about 230, "1131" for
ALENYA), and answers the CMP in a "blocStructure" heading, for example
« Centre médico-psychologique Argelès » for the adults of Argelès-sur-Mer.
The adults of Perpignan are split by street (a third select): left out.

Usage::

    uv run parser/fetch_thuir_communes.py   # about 30 min

It writes data/communes-thuir.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    1136,ARGELES-SUR-MER,a,Centre médico-psychologique Argelès

After a new download, update the "thuir-communes" entry of data/commune-tools/66.json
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

SOURCE = COMMUNE_TOOLS["thuir-communes"]
PROFILS = {"a": "Adultes", "c": "Enfants"}
# The commune whose adults the search splits by street.
PERPIGNAN = "1267"


def page_cmps(page: str) -> list[str]:
    """
    The structures an answer lists: the headings of its "blocStructure"
    blocks, spaces normalized.

    >>> page_cmps('<div class="blocStructure"><div><h2>Centre médico-psychologique  Argelès</h2>')
    ['Centre médico-psychologique Argelès']
    """
    heads = re.findall(r'class="blocStructure">\s*<div>\s*<h2>(.*?)</h2>', page, re.S)
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", "", h)).split()) for h in heads]


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Thuir search into data/communes-thuir.csv."""
    options = [o for o in select_options(get(SOURCE["url"]).decode("utf-8"), 'name="ville"') if o[0] != "00"]
    logger.info(f"{len(options)} communes")
    rows = []
    for cid, label in options:
        for age, profil in PROFILS.items():
            if cid == PERPIGNAN and age == "a":
                continue
            time.sleep(delay)
            fields = {"profil": profil, "ville": cid, "rue": "00", "cache": "valid"}
            cmps = page_cmps(get(SOURCE["url"], timeout=60, data=fields, tries=4).decode("utf-8"))
            if not cmps:
                logger.warning(f"{age} {cid} {label!r}: no CMP, skipped")
                continue
            rows.append({"id": cid, "commune": label, "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
