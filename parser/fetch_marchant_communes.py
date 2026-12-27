# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search "Où consulter ?" of the CH Gérard
Marchant (Haute-Garonne) into the repository.

The form of
https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php
is a GET of a street of Toulouse or of a free text commune, and of a public
("38" adults, "37" children and teenagers). It has no list of communes, but
an empty commune answers every line of the table, 20 per page (about 4 500
per public, mostly streets of Toulouse, which fetch_toulouse_streets.py
covers: left out). A line links to a page, for example "à MURET" to
?id=56, « Centre médico-psychologique de Muret »; a child page may map
several CMPs. Some pages name another service instead of a CMP
(« Prise en charge CHU », « LANNEMEZAN » for the Comminges). The id of a
commune is its label in the tool ("ST GAUDENS"), which the form accepts.

Usage::

    uv run parser/fetch_marchant_communes.py   # about 10 min

It writes data/communes-marchant.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    MURET,MURET,a,Centre médico-psychologique de Muret

After a new download, update the "marchant-communes" entry of data/commune-tools/31.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import math
import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["marchant-communes"]
CMP_PAGE = "https://www.ch-marchant.fr/centre-medico-psychologique/?id={}"
PUBLICS = {"a": "38", "c": "37"}
PER_PAGE = 20


def result_total(page: str) -> int:
    """
    The number of lines a search found, all pages together.

    >>> result_total("Nous avons trouvé 4577 résultat(s) pour votre recherche.")
    4577
    """
    m = re.search(r"Nous avons trouvé (\d+) résultat", page)
    if not m:
        raise ValueError("the page gives no number of results")
    return int(m.group(1))


def result_lines(page: str) -> list[tuple[str, str]]:
    """
    The lines of a result page: (id of the linked page, text), spaces
    normalized.

    >>> result_lines('<h2 class="secto"><a href="https://x/?id=54">   à ST PE D&#039;ARDET</a></h2>')
    [('54', "à ST PE D'ARDET")]
    """
    found = re.findall(r'class="secto"><a href="[^"]*\?id=(\d+)">(.*?)</a>', page, re.S)
    return [(pid, " ".join(html.unescape(text).split())) for pid, text in found]


def line_commune(text: str) -> str | None:
    """
    The commune of a result line, None for a street of Toulouse.

    >>> line_commune("à MURET"), line_commune("1 à 24 RUE D ABOUKIR à Toulouse")
    ('MURET', None)
    """
    return text[2:] if text.startswith("à ") and text != "à Toulouse" else None


def page_cmps(page: str) -> list[str]:
    """
    The structures of a linked page: the places of its map (one per address,
    a child page lists some twice), else its heading.

    >>> page_cmps('<i data-title="CMP de Volvestre" data-address="13 che 31390 Carbonne"></i>'
    ...           '<i data-title="CMP du Volvestre" data-address="13 che 31390 CARBONNE"></i>')
    ['CMP de Volvestre']
    >>> page_cmps('susceptibles <h2 class="png-bg"> <span>Prise en charge  CHU</span>')
    ['Prise en charge CHU']
    """
    places: dict[str, str] = {}
    for title, address in re.findall(r'data-title="([^"]*)" data-address="([^"]*)"', page):
        places.setdefault(" ".join(address.lower().split()), title)
    titles = list(places.values()) or re.findall(r"susceptibles.*?<h2[^>]*>\s*<span>(.*?)</span>", page, re.S)[:1]
    return [" ".join(html.unescape(t).split()) for t in titles]


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Marchant search into data/communes-marchant.csv."""

    def fetch(url: str) -> str:
        time.sleep(delay)
        return get(url, timeout=60, tries=4).decode("utf-8")

    answers: dict[tuple[str, str], list[str]] = {}
    for age, public in PUBLICS.items():
        url = f"{SOURCE['url']}?search=1&rue=&commune=&public={public}"
        page = fetch(url)
        total = result_total(page)
        lines = result_lines(page)
        pages = math.ceil(total / PER_PAGE)
        for n in range(2, pages + 1):
            lines += result_lines(fetch(f"{url}&page={n}"))
            if n % 50 == 0:
                logger.info(f"public {public}: page {n}/{pages}")
        if len(lines) != total:
            raise ValueError(f"public {public}: {len(lines)} lines read, {total} announced")
        for pid, text in lines:
            commune = line_commune(text)
            if commune:
                ids = answers.setdefault((commune, age), [])
                if pid not in ids:
                    ids.append(pid)
        logger.info(f"public {public}: {total} lines, {sum(a == age for _, a in answers)} communes")

    cmps = {pid: page_cmps(fetch(CMP_PAGE.format(pid))) for pid in sorted({p for ids in answers.values() for p in ids})}
    for pid, names in cmps.items():
        logger.info(f"page {pid}: {names}")
    rows = []
    for (commune, age), ids in answers.items():
        names = list(dict.fromkeys(name for pid in ids for name in cmps[pid]))
        if not names:
            raise ValueError(f"{commune} ({age}): no structure on the pages {ids}")
        rows.append({"id": commune, "commune": commune, "age": age, "cmp": " / ".join(names)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
