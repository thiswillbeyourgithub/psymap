# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the search « Où consulter ? » of the Centre
psychothérapique de l'Orne (CPO, Alençon) into the repository.

The page https://chs-orne.fr/index.php/menuouconsulter asks a commune and
POSTs its INSEE code to https://chs-orne.fr/cpo/search.php?codevalue=<INSEE>,
which answers the CPO structures serving it, under the headings
« ADULTES » and « ENFANTS et ADOLESCENTS », each structure name in bold, for
example for Almenêches (61002)::

    <DIV ...><b>ADULTES </b></DIV><DIV><b>CMP/CATTP Pivot - ARGENTAN</b></DIV>...
    <DIV ...><b>ENFANTS et ADOLESCENTS</b></DIV><DIV><b>CMP Pivot - ARGENTAN</b></DIV>...

Every commune of the Orne in data/geo-api-communes.json is asked. The
CH de Flers serves the adults of the west of the department (61G03): the
search gives them no adult structure, logged and left out, as is a commune
it answers nothing for.

Usage::

    uv run --with-requirements requirements.txt python parser/fetch_cpo_communes.py   # about 10 min

It writes data/communes-cpo.csv (paths.commune_tool_file), in the format of
the commune tools (commune_checks.COMMUNE_TOOLS), the id being the INSEE
code::

    id,commune,age,cmp
    61002,Almenêches (61002),a,CMP/CATTP Pivot - ARGENTAN

After a new download, update the "cpo-communes" entry of
data/commune-tools/61.json (edition, and the sha256 the build checks; a new
CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402

SOURCE = COMMUNE_TOOLS["cpo-communes"]
SEARCH = "https://chs-orne.fr/cpo/search.php?codevalue={}"
# The headings of the answer, by age.
HEADINGS = {"ADULTES": "a", "ENFANTS et ADOLESCENTS": "c"}


def answer_cmps(page: str) -> dict[str, list[str]]:
    """
    The structures an answer lists, by age: the bold texts under each
    heading of HEADINGS, spaces normalized, without repeats.

    >>> answer_cmps("<H5>Résultats</H5><DIV><b>ADULTES </b></DIV><DIV><b>CMP/CATTP Pivot - ARGENTAN</b></DIV><DIV>45 bis rue</DIV>"
    ...             "<DIV><b>ENFANTS et ADOLESCENTS</b></DIV><DIV><b>CMP  Pivot - L&#039;AIGLE</b></DIV>")
    {'a': ['CMP/CATTP Pivot - ARGENTAN'], 'c': ["CMP Pivot - L'AIGLE"]}
    >>> answer_cmps("<DIV><b>ENFANTS et ADOLESCENTS</b></DIV><DIV><b>CMP Pivot - FLERS</b></DIV>")
    {'c': ['CMP Pivot - FLERS']}
    >>> answer_cmps("<DIV><b>CMP Pivot - FLERS</b></DIV>")
    Traceback (most recent call last):
    ...
    ValueError: 'CMP Pivot - FLERS' under no heading: the answer changed
    """
    out: dict[str, list[str]] = {}
    age = None
    for bold in re.findall(r"<b>(.*?)</b>", page, flags=re.I | re.S):
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", bold)).split())
        if text in HEADINGS:
            age = HEADINGS[text]
        elif age is None:
            raise ValueError(f"{text!r} under no heading: the answer changed")
        elif text not in out.setdefault(age, []):
            out[age].append(text)
    return out


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CPO search into data/communes-cpo.csv."""
    communes = [c for d in SOURCE["depts"] for c in json.loads(COMMUNES_FILE.read_text())[d]]
    logger.info(f"{len(communes)} communes")
    rows, missing = [], {age: [] for age in HEADINGS.values()}
    for n, commune in enumerate(communes, 1):
        time.sleep(delay)
        cmps = answer_cmps(get(SEARCH.format(commune["code"]), timeout=60, data={}, tries=4).decode("utf-8", "replace"))
        for age in HEADINGS.values():
            if cmps.get(age):
                rows.append({"id": commune["code"], "commune": f"{commune['nom']} ({commune['code']})", "age": age, "cmp": " / ".join(cmps[age])})
            else:
                missing[age].append(commune["nom"])
        if n % 50 == 0:
            logger.info(f"{n}/{len(communes)}")
    for age, names in missing.items():
        logger.info(f"{age}: no structure for {len(names)} communes: {', '.join(names)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
