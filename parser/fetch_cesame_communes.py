# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the sector search of the CESAME (Centre de Santé
Mentale Angevin, Maine-et-Loire) into the repository.

The page https://www.ch-cesame-angers.fr/patiente-et-proches/sectorisation
is a Drupal AJAX form. A first post of a profile ("41" adults, "42" children;
the teenage profiles "47" and "54" are left out) answers a select of the
communes (about 325, "121623" for "Trélazé (49800)"); a second post of a
commune answers its « Secteur de référence », for example « Roi René » (the
name of a sector, not of a CMP). Children and adults share some names
("Segré"), so " (enfants)" follows those of the children. Angers is split by street: left out.

Usage::

    uv run parser/fetch_cesame_communes.py   # about 20 min

It writes data/communes-cesame.csv, in the format of the commune tools
(commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    121623,Trélazé (49800),a,Roi René

After a new download, update the "cesame-communes" entry of data/commune-tools/49.json
(edition, and the sha256 the build checks; a new sector name needs its
sector code).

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
from street_tables import form_build_id, select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["cesame-communes"]
PROFILS = {"a": "41", "c": "42"}
# Added to the sector names of the children, to tell them from the adult ones.
SUFFIXES = {"a": "", "c": " (enfants)"}


def inserted_html(commands: list[dict]) -> str:
    """
    The HTML the "insert" commands of a Drupal AJAX answer put in the page.

    >>> inserted_html([{"command": "settings"}, {"command": "insert", "data": "<p>"}, {"command": "insert", "data": "</p>"}])
    '<p></p>'
    """
    return "".join(c["data"] for c in commands if c.get("command") == "insert")


def answer_sectors(fragment: str) -> list[str]:
    """
    The « Secteur de référence » names of the answer to a commune, each once
    (some children answers link two pages of the same name, for example
    "Saint-Georges-sur-Loire").

    >>> answer_sectors('<a class="sectorisation-result-link"\\n href="/roi-rene">Roi  René</a>' * 2)
    ['Roi René']
    """
    links = re.findall(r'<a class="sectorisation-result-link"[^>]*>(.*?)</a>', fragment, re.DOTALL)
    return list(dict.fromkeys(" ".join(html.unescape(link).split()) for link in links))


class Form:
    """The sector search form, following its build id from one post to the next."""

    def __init__(self, profil: str, delay: float) -> None:
        self.delay = delay
        page = get(SOURCE["url"], tries=4).decode("utf-8")
        self.fields = {"form_build_id": form_build_id(page, 'class="silpc-sectorisation-search-form'), "form_id": "silpc_sectorisation_search_form", "profil": profil, "place": "address", "_drupal_ajax": "1"}

    def post(self, trigger: str, **fields: str) -> str:
        """Post the form as the change of the field `trigger`, return the inserted HTML."""
        time.sleep(self.delay)
        self.fields.update(fields)
        url = SOURCE["url"] + "?ajax_form=1&_wrapper_format=drupal_ajax"
        data = {**self.fields, "_triggering_element_name": trigger}
        commands = json.loads(get(url, timeout=60, data=data, headers={"X-Requested-With": "XMLHttpRequest"}, tries=4))
        for command in commands:
            if command.get("command") == "update_build_id":
                self.fields["form_build_id"] = command["new"]
        return inserted_html(commands)


@click.command()
@click.option("--delay", default=1.2, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CESAME search into data/communes-cesame.csv."""
    rows = []
    for age, profil in PROFILS.items():
        form = Form(profil, delay)
        options = select_options(form.post("place"), 'name="cities"')
        options = [(cid, label) for cid, label in options if not label.startswith("Angers (")]
        logger.info(f"{age}: {len(options)} communes, Angers left out")
        for n, (cid, label) in enumerate(options, 1):
            sectors = answer_sectors(form.post("cities", cities=cid, streets="", street_num=""))
            if sectors:
                rows.append({"id": cid, "commune": label, "age": age, "cmp": " / ".join(s + SUFFIXES[age] for s in sectors)})
            else:
                logger.warning(f"{age} {cid} {label!r}: no sector, skipped")
            if n % 50 == 0:
                logger.info(f"{age}: {n}/{len(options)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
