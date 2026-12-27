# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search "Où m'adresser" of the CH Dinan /
Saint-Brieuc (Fondation Saint-Jean-de-Dieu, Côtes-d'Armor) into the
repository.

The form of
https://chdinansaintbrieuc-fsjd.fr/nous-connaitre/ou-m-adresser/ posts a
commune name ("tags", one of about 120 names of the page's autocomplete) and a
public ("adulte" or "enfant") and answers a list of CMPs, for example
« CMP Lamballe » and « CMP Saint-Brieuc » for the adults of Erquy.

The name is searched as a substring: the answer for "Pléven" also lists the
rows of "Plévenon", which are subtracted from it.

Usage::

    uv run parser/fetch_fsjd22_communes.py   # about 7 min

It writes data/communes-fsjd22.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    Erquy,Erquy,a,CMP Lamballe / CMP Saint-Brieuc

After a new download, update the "fsjd22-communes" entry of data/commune-tools/22.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["fsjd22-communes"]
PUBLICS = {"a": "adulte", "c": "enfant"}


def communes(page: str) -> list[str]:
    """
    The commune names of the autocomplete array of the search page, without
    its "postcode name" entries.

    >>> communes('var availableTags = [ "Ruca","22550 Ruca","Ruca","22550 Ruca" ];')
    ['Ruca']
    """
    m = re.search(r"var availableTags = \[(.*?)\]\s*;", page, re.S)
    if m is None:
        raise ValueError("no availableTags in the page: it changed")
    return list(dict.fromkeys(t for t in json.loads(f"[{m.group(1)}]") if not re.match(r"\d{5} ", t)))


def page_cmps(page: str) -> list[str]:
    """
    The structures an answer lists, one per row of the tool's table (so a CMP
    may be repeated), spaces normalized.

    >>> page_cmps('<ul class="liste_etab"><li><strong>CMP  Dinan</strong><br/></li></ul>')
    ['CMP Dinan']
    """
    m = re.search(r'<ul class="liste_etab">(.*?)</ul>', page, re.S)
    if m is None:
        raise ValueError("no liste_etab in the answer: the page changed")
    return [" ".join(html.unescape(h).split()) for h in re.findall(r"<li><strong>(.*?)</strong>", m.group(1), re.S)]


def own_cmps(name: str, answers: dict[str, list[str]]) -> list[str]:
    """
    The CMPs of a commune among the answers of all the names: the rows of its
    answer less those of the longer names containing it, which the substring
    search lists too.

    >>> own_cmps("Pléven", {"Pléven": ["CMP A", "CMP B"], "Plévenon": ["CMP B"]})
    ['CMP A']
    """
    rows = Counter(answers[name])
    for other, cmps in answers.items():
        if other != name and name.casefold() in other.casefold():
            rows -= Counter(cmps)
    return list(rows)


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CH Dinan / Saint-Brieuc search into data/communes-fsjd22.csv."""
    names = communes(get(SOURCE["url"], tries=4).decode("utf-8"))
    logger.info(f"{len(names)} communes")
    rows = []
    for age, public in PUBLICS.items():
        answers = {}
        for name in names:
            time.sleep(delay)
            fields = {"tags": name, "public": public}
            answers[name] = page_cmps(get(SOURCE["url"], timeout=60, data=fields, tries=4).decode("utf-8"))
        for name in names:
            cmps = own_cmps(name, answers)
            if not cmps:
                logger.warning(f"{age} {name!r}: no CMP, skipped")
                continue
            rows.append({"id": name, "commune": name, "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
