# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search of the CHS de la Savoie (Bassens,
Savoie) into the repository.

The page https://www.chs-savoie.fr/structures-en-savoie/ has two searches
(adults "A", children "E") of a commune by its first two letters or more, on
/wp-admin/admin-ajax.php?action=search_city&type=A&search=YENNE, answering::

    {"success": true, "data": "[{\"id\":\"11798158384\",\"attached_id\":729,\"text\":\"YENNE\"}]"}

then ?action=search_city_parent&parent_id=729 answers the CMP, its name (or
only its address) on the first line, or on the second one after a generic
"Centre Médico-Psychologique"::

    {"success": true, "data": "C.M.P. de Yenne<br />\n111 Route de Chambuet<br />\n73170 Yenne<br />\n04 79 60 51 85"}

The "id" of a commune is its rank followed by the time of the request, so the
table takes the label of the commune as its id. All the pairs of first
letters are searched, which also finds the villages, former communes and
districts of Chambéry that the names of today's communes would miss. The
communes of data/geo-api-communes.json the search does not know are logged.

Usage::

    uv run parser/fetch_chs73_communes.py   # about 35 min

It writes data/communes-chs73.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    YENNE,YENNE,a,C.M.P. de Yenne

After a new download, update the "chs73-communes" entry of data/commune-tools/73.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import string
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from communes import normalize_name  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["chs73-communes"]
AJAX = "https://www.chs-savoie.fr/wp-admin/admin-ajax.php"
TYPES = {"a": "A", "c": "E"}
SUFFIXES = {"a": "adultes", "c": "enfants"}
# The search matches the start of a label: every pair of letters, and the
# elided articles ("L’...", "D’...").
PREFIXES = [a + b for a in string.ascii_uppercase for b in string.ascii_uppercase] + ["D'", "D’", "L'", "L’"]
COMMUNES_FILE = Path(__file__).resolve().parent.parent / "data" / "geo-api-communes.json"


def search_communes(answer: dict) -> list[tuple[str, int]]:
    """
    The communes of an answer of the search: (label, id of its CMP).

    >>> search_communes({"data": '[{"id": "11798158384", "attached_id": 729, "text": "YENNE "}]'})
    [('YENNE', 729)]
    """
    return [(" ".join(html.unescape(c["text"]).split()), c["attached_id"]) for c in json.loads(answer["data"])]


def cmp_name(answer: dict) -> str:
    """
    The name of the CMP of an answer: the line naming it ("CMP Yenne"), else,
    for the answers giving only an address after a generic heading, "CMP",
    the first line of the address and the town.

    >>> cmp_name({"data": "Centre Médico-Psychologique<br />\\nCMP Moutiers<br />\\n61 rue Grenette<br />\\n73600 Moutiers"})
    'CMP Moutiers'
    >>> cmp_name({"data": "Centre Médico-Psychologique<br />\\nVilla Berger<br />\\n44 Rue du Chemin de Fer<br />\\n73600 MOUTIERS"})
    'CMP Villa Berger, MOUTIERS'
    """
    text = html.unescape(re.sub(r"<br\s*/?>", "\n", answer["data"]))
    lines = [" ".join(line.split()) for line in text.split("\n")]
    lines = [line for line in lines if line and not re.fullmatch(r"Centre Médico-Psychologique( \(CMP\))?", line, re.IGNORECASE)]
    for line in lines[:2]:
        if re.search(r"\bC\.?M\.?P\b", line):
            return line
    town = next(m.group(1) for line in lines if (m := re.match(r"73\d{3} (.+?)(?: \(SAVOIE\))?$", line)))
    return f"CMP {lines[0]}, {town}"


def ask(params: dict[str, str], delay: float) -> dict:
    """The JSON answer of the search to params, after delay seconds."""
    time.sleep(delay)
    return json.loads(get(f"{AJAX}?{urlencode(params)}", timeout=60, tries=4))


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CHS de la Savoie search into data/communes-chs73.csv."""
    found: dict[tuple[str, str], set[int]] = {}
    for n, prefix in enumerate(PREFIXES, 1):
        for age, kind in TYPES.items():
            for label, parent in search_communes(ask({"action": "search_city", "type": kind, "search": prefix}, delay)):
                # « CANTON D’UGINE » is a canton, not a commune.
                if not label.startswith("CANTON "):
                    found.setdefault((label, age), set()).add(parent)
        if n % 50 == 0:
            logger.info(f"{n}/{len(PREFIXES)} prefixes, {len(found)} (commune, age) found")
    names = {}
    for parent in sorted(set().union(*found.values())):
        answer = ask({"action": "search_city_parent", "parent_id": str(parent)}, delay)
        names[parent] = cmp_name(answer)
        logger.info(f"CMP {parent} {names[parent]!r}: {answer['data']!r}")
    # A CMP one of the two searches gives for the other age too (the building
    # of both): its name gets the age, one name having one sector.
    ages = {p: {age for (_, age), parents in found.items() if p in parents} for p in names}
    rows = []
    for (label, age), parents in found.items():
        cmps = sorted({f"{names[p]} ({SUFFIXES[age]})" if len(ages[p]) > 1 else names[p] for p in parents})
        rows.append({"id": label, "commune": label, "age": age, "cmp": " / ".join(cmps)})
    known = {normalize_name(label) for label, _ in found}
    unknown = [c["nom"] for d in SOURCE["depts"] for c in json.loads(COMMUNES_FILE.read_text())[d] if normalize_name(c["nom"]) not in known]
    logger.info(f"{len(unknown)} communes of {SOURCE['depts']} unknown to the search: {unknown}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
