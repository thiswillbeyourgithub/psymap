# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the GCS Psychiatrie Publique 33 sector search
into the repository.

The search, https://www.psychiatriepublique33.fr/nos-secteurs, asks for an
age ("profil": 8 adult, 9 child) and a commune of the Gironde (a select of
about 550 options, "Abzac (33230)" is 896), then answers through a Drupal
AJAX form "Secteur de référence :" with a list of CMPs, e.g. "CMP Coutras"
for an adult of Abzac and "CMPEA Libourne Villa Garderose" for a child.

Usage::

    uv run parser/fetch_pp33_communes.py   # about 30 min: one request every 1.5 s

It writes data/communes-pp33.csv (paths.commune_tool_file), sorted by
commune then age, read by the build (commune_checks.py)::

    id,commune,age,cmp
    896,Abzac (33230),a,CMP Coutras

with the CMPs of a commune separated by " / ". After a new download, update
commune_checks.COMMUNE_TOOLS["pp33-secteurs"] (edition, and the sha256 the build checks; a new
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
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["pp33-secteurs"]
AJAX = SOURCE["url"] + "?ajax_form=1&_wrapper_format=drupal_ajax"
# Without the AJAX headers the server answers the form with an empty result.
AJAX_HEADERS = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
FORM = {"form_id": "silpc_sectorisation_search_form", "_drupal_ajax": "1", "place": "address"}
PROFILS = {"a": "8", "c": "9"}


def build_id(page: str) -> str:
    """
    The form_build_id of a page or AJAX answer, which the next request sends.

    >>> build_id('<input type="hidden" name="form_build_id" value="form-x1" />')
    'form-x1'
    """
    m = re.search(r'name="form_build_id" value="([^"]*)"', page)
    if m is None:
        raise ValueError("no form_build_id in the page: it changed")
    return m.group(1)


def ajax(fields: dict[str, str]) -> str:
    """The HTML inserted by the AJAX answer to a POST of the form `fields`."""
    cmds = json.loads(get(AJAX, timeout=60, data={**FORM, **fields}, headers=AJAX_HEADERS, tries=4))
    return "\n".join(c["data"] for c in cmds if isinstance(c.get("data"), str))


def result_cmps(answer: str) -> list[str]:
    """
    The CMPs of an answer, listed after "Secteur de référence".

    >>> result_cmps('<p>Secteur de référence : </p><ul><li><a href="/cmp-coutras">CMP Coutras</a></li></ul>')
    ['CMP Coutras']
    """
    m = re.search(r"Secteur de référence\s*:\s*</p>(.*?)</ul>", answer, re.S)
    if m is None:
        raise ValueError("no result in the answer")
    return [html.unescape(name).strip() for name in re.findall(r"<a[^>]*>([^<]*)</a>", m.group(1))]


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the PP33 search into data/communes-pp33.csv."""
    rows = []
    for age, profil in PROFILS.items():
        # The commune select comes with the "address" choice; its build id
        # serves every commune.
        answer = ajax({"profil": profil, "form_build_id": build_id(get(SOURCE["url"]).decode("utf-8")), "_triggering_element_name": "place"})
        fid = build_id(answer)
        options = select_options(answer, 'name="cities"')
        logger.info(f"{age}: {len(options)} communes")
        for n, (cid, label) in enumerate(options, 1):
            time.sleep(delay)
            fields = {"profil": profil, "cities": cid, "form_build_id": fid, "_triggering_element_name": "cities"}
            try:
                cmps = result_cmps(ajax(fields))
            except ValueError as e:
                logger.warning(f"{age} {cid} {label!r}: {e}, skipped")
                continue
            rows.append({"id": cid, "commune": label, "age": age, "cmp": " / ".join(cmps)})
            if n % 100 == 0:
                logger.info(f"{age}: {n}/{len(options)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
