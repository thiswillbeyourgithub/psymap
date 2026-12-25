# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the CH Georges Daumézon search ("Où
consulter ?", south of the Loire-Atlantique) into the repository.

The search, https://www.ch-gdaumezon.fr/ou-consulter/, filters its
structures by commune and age (a FacetWP page: one commune slug of about 90,
from "aigrefeuille-sur-maine", and an age from 0 to 20, "20 ans et plus"),
for example
https://www.ch-gdaumezon.fr/ou-consulter/?_communes=bouaye&_age=20 lists
« Centre Médico-Psychologique et Hôpital de jour « Les Pibales » ». The
adult CMP is the one of age 20, the child CMP the one of age 10 (the
teenagers have their own CMPs, left out).

Usage::

    uv run parser/fetch_daumezon_communes.py   # about 5 min

It writes data/communes-daumezon.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    bouaye,BOUAYE (44340),a,Centre Médico-Psychologique et Hôpital de jour « Les Pibales »

After a new download, update commune_checks.COMMUNE_TOOLS["daumezon-communes"]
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

SOURCE = COMMUNE_TOOLS["daumezon-communes"]
AGES = {"a": "20", "c": "10"}


def communes(page: str) -> list[tuple[str, str]]:
    """
    The (slug, label) of the commune facet of the search page, from its
    FacetWP data.

    >>> communes('<script>window.FWP_JSON = {"preload_data": {"facets": {"communes": "<option value=\\\\"bouaye\\\\">BOUAYE (44340)</option>"}}};</script>')
    [('bouaye', 'BOUAYE (44340)')]
    """
    m = re.search(r"window\.FWP_JSON\s*=\s*(\{.*?\});", page, re.S)
    if m is None:
        raise ValueError("no FWP_JSON in the page: it changed")
    facet = json.loads(m.group(1))["preload_data"]["facets"]["communes"]
    return [(v, html.unescape(label).strip()) for v, label in re.findall(r'value="([^"]+)"[^>]*>([^<]*)', facet)]


def page_cmps(page: str) -> list[str]:
    """
    The CMPs a result page lists: its headings starting with "Centre
    Médico-Psychologique", spaces normalized.

    >>> page_cmps("<h2>Interm’Aide</h2><h2>Centre Médico-Psychologique et Hôpital de jour «&nbsp;Les Pibales&nbsp;»</h2>")
    ['Centre Médico-Psychologique et Hôpital de jour « Les Pibales »']
    """
    heads = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", h)).split()) for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", page, re.S)]
    return [h for h in heads if h.startswith("Centre Médico-Psychologique")]


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Daumézon search into data/communes-daumezon.csv."""
    options = communes(get(SOURCE["url"]).decode("utf-8"))
    logger.info(f"{len(options)} communes")
    rows = []
    for slug, label in options:
        for age, years in AGES.items():
            time.sleep(delay)
            cmps = page_cmps(get(f"{SOURCE['url']}?_communes={slug}&_age={years}", timeout=60, tries=4).decode("utf-8"))
            if not cmps:
                logger.warning(f"{age} {slug}: no CMP, skipped")
                continue
            rows.append({"id": slug, "commune": label, "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
