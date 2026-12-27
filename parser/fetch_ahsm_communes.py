# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search "Où consulter ?" of the
Association Hospitalière Sainte-Marie (CH Sainte-Marie of Rodez, Privas, Le
Puy-en-Velay, Clermont-Ferrand and Nice) into the repository.

The page https://www.chsmrodez.ahsm.fr/ou-consulter/ has a select of the
communes of all the association's hospitals (about 1 280, "18101" for
"RODEZ 12000") and of the publics ("19364" adults, "19365" children and
teenagers); its form posts both to /ajax/module/find-us, which answers the
structures of the commune in JSON, for example « Centre médico-psychologique
Rodez » (with a clinic, an ESAT... left out: only the CMPs are kept). The
communes outside the departments of COMMUNE_TOOLS["ahsm-communes"] are left
out.

Usage::

    uv run parser/fetch_ahsm_communes.py   # about 85 min

It writes data/communes-ahsm.csv (paths.commune_tool_file), in the format
of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    18101,RODEZ 12000,a,Centre médico-psychologique Rodez

After a new download, update the "ahsm-communes" entry of data/commune-tools/multi.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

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
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["ahsm-communes"]
AJAX = "https://www.chsmrodez.ahsm.fr/ajax/module/find-us"
PUBLICS = {"a": "19364", "c": "19365"}


def answer_cmps(answer: dict) -> list[str]:
    """
    The CMPs of an answer of the search: the titles of its places starting
    with "Centre médico-psychologique", spaces normalized.

    >>> answer_cmps({"data": {"htmlPois": '<div data-title="Clinique"></div><div data-title="Centre médico-psychologique «&nbsp;Les Carmes&nbsp;» Adultes"></div>'}})
    ['Centre médico-psychologique « Les Carmes » Adultes']
    """
    titles = [" ".join(html.unescape(t).split()) for t in re.findall(r'data-title="([^"]*)"', answer["data"]["htmlPois"])]
    return [t for t in titles if t.lower().startswith("centre médico-psychologique")]


def split_label(label: str) -> list[str]:
    """
    The communes of an option label: some options name two communes, each
    with its postcode, or one with two postcodes joined by "ET".

    >>> split_label("COUDES 63114 COURGOUL 63320")
    ['COUDES 63114', 'COURGOUL 63320']
    >>> split_label("VALLÉES D'ANTRAIGUES ASPERJOC 07560 ET 07600"), split_label("RODEZ 12000")
    (["VALLÉES D'ANTRAIGUES ASPERJOC 07560 07600"], ['RODEZ 12000'])
    """
    label = re.sub(r"(\d{5}) ET (\d{5})", r"\1 \2", label)
    return [m.strip() for m in re.findall(r"\D+(?:\d{5}\s*)+", label)]


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the AHSM search into data/communes-ahsm.csv."""
    options = select_options(get(SOURCE["url"]).decode("utf-8"), 'name="municipality"')
    options = [(cid, label) for cid, label in options if re.search(r"\d{5}$", label) and label[-5:-3] in SOURCE["depts"]]
    logger.info(f"{len(options)} communes of {SOURCE['depts']}")
    rows = []
    for n, (cid, label) in enumerate(options, 1):
        for age, public in PUBLICS.items():
            time.sleep(delay)
            answer = json.loads(get(AJAX, timeout=60, data={"municipality": cid, "public": public}, headers={"X-Requested-With": "XMLHttpRequest"}, tries=4))
            cmps = answer_cmps(answer)
            if cmps:
                rows.extend({"id": cid, "commune": commune, "age": age, "cmp": " / ".join(cmps)} for commune in split_label(label))
        if n % 100 == 0:
            logger.info(f"{n}/{len(options)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
