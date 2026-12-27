# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the child sector search of the CH d'Erstein
(Bas-Rhin) into the repository.

The page https://www.ch-erstein.fr/je-suis-un-patient-un-resident/enfants-adolescents-16-ans/consultation/
holds a TYPO3 form (plugin tx_ameossectorisation_sectorisationsearch) with a
select of about 530 communes of the Bas-Rhin ("1" for Albé). Its post (the
hidden fields of the form, the commune id and the submit button) answers the
child structure of the commune in a "result-search" paragraph: « Pôle de
psychiatrie infanto-juvénile 67I01 » (or 67I02) of the EPSAN, its code
printed, or a centre de jour of the CH d'Erstein (Molsheim, Sélestat,
Erstein), whose only child sector is 67I04. Strasbourg answers nothing and
gets no row, like any commune without answer (logged).

Usage::

    uv run parser/fetch_erstein_communes.py   # about 10 min

It writes data/communes-erstein.csv (paths.commune_tool_file), in the format
of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    9,Aschbach,c,Pôle de psychiatrie infanto-juvénile 67I02

After a new download, update the "erstein-communes" entry of data/commune-tools/67.json
(edition, and the sha256 the build checks; a new structure needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import re
import sys
import time
import urllib.parse
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["erstein-communes"]
PLUGIN = "tx_ameossectorisation_sectorisationsearch"


def search_form(page: str, url: str) -> tuple[str, dict[str, str]]:
    """
    The action URL (unescaped, absolute, without its fragment) and the
    hidden fields of the form of the page holding the commune select.

    >>> search_form('<form action="/x"></form><form method="post" action="/c?a%5Bb%5D=1&amp;cHash=f#etab">'
    ...             '<input type="hidden" name="p[statut]" value="{&quot;s&quot;:1}" /><select id="commune"></select></form>',
    ...             "https://www.ch-erstein.fr/c/")
    ('https://www.ch-erstein.fr/c?a%5Bb%5D=1&cHash=f', {'p[statut]': '{"s":1}'})
    """
    form = next((f for f in re.findall(r"<form\b.*?</form>", page, re.S) if 'id="commune"' in f), None)
    if form is None:
        raise ValueError("no form with a commune select in the page: it changed")
    action = html.unescape(re.search(r'action="([^"]*)"', form).group(1)).split("#")[0]
    hidden = re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', form)
    return urllib.parse.urljoin(url, action), {html.unescape(n): html.unescape(v) for n, v in hidden}


def answer(page: str) -> str | None:
    """
    The structure an answer names: the link or first bold text of its
    "result-search" paragraph, unescaped, None without any.

    >>> answer('<p class="result-search">Résultat pour Aschbach :<br/><a href="i-02.html">Pôle de psychiatrie infanto-juvénile 67I02</a> de l&#39;établissement <b>EPSAN</b></p>')
    'Pôle de psychiatrie infanto-juvénile 67I02'
    >>> answer('<p class="result-search">Résultat pour Benfeld :<br/>(CMP) : <b>Centre de jour  d&#039;Erstein</b> de l&#39;établissement <b>CH ERSTEIN</b></p>')
    "Centre de jour d'Erstein"
    >>> answer('<form></form></div>') is None
    True
    """
    m = re.search(r'<p class="result-search">(.*?)</p>', page, re.S)
    head = m and re.search(r"<a\b[^>]*>(.*?)</a>|<b>(.*?)</b>", m.group(1), re.S)
    if not head:
        return None
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", head.group(1) or head.group(2))).split())


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CH d'Erstein child search into data/communes-erstein.csv."""
    page = get(SOURCE["url"], tries=4).decode("utf-8")
    action, hidden = search_form(page, SOURCE["url"])
    options = select_options(page, 'id="commune"')
    logger.info(f"{len(options)} communes")
    rows = []
    for cid, label in options:
        time.sleep(delay)
        fields = hidden | {f"{PLUGIN}[commune]": cid, f"{PLUGIN}[submit]": "Rechercher"}
        cmp = answer(get(action, timeout=60, data=fields, tries=4).decode("utf-8"))
        if cmp is None:
            logger.warning(f"{cid} {label!r}: no answer, skipped")
            continue
        rows.append({"id": cid, "commune": label, "age": "c", "cmp": cmp})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
