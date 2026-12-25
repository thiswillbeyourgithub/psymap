# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the "Trouver mon secteur" search of the CH de
Rouffach (the adult sectors of Alsace) into the repository.

The search field of https://www.ch-rouffach.fr/offre-de-soins/sectorisation/
sends each commune or village to the page of its adult sector, from a map in
the script of the page (``var redirects = {...}``, about 900 names, all the
sectors of the Bas-Rhin and Haut-Rhin, of all their hospitals), e.g.::

    "ACHENHEIM":"EPSAN-BRUMATH-G-05"

for the sector 67G05. The answer is a sector, not a CMP: the cmp column keeps
the page of the sector. Colmar, Mulhouse and Strasbourg, split by street,
lead to a page of their own and are left out. The page prints no postcode:
the fetcher adds the one of the commune (data/geo-api-communes.json), in the
department of its sector, to tell the Bas-Rhin from the Haut-Rhin.

Usage::

    uv run parser/fetch_rouffach_communes.py   # one request, a few seconds

It writes data/communes-rouffach.csv (paths.commune_tool_file), in the format
of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    ACHENHEIM,ACHENHEIM 67204,a,EPSAN-BRUMATH-G-05

After a new download, update commune_checks.COMMUNE_TOOLS["rouffach-communes"]
(edition, and the sha256 the build checks; a new sector page needs its code).

Written with Claude Code.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from communes import normalize_name  # noqa: E402
from downloads import get  # noqa: E402
from fetch_mulhouse_streets import redirects  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402

SOURCE = COMMUNE_TOOLS["rouffach-communes"]
# The start of a sector page -> the department of the sector.
PAGE_DEPTS = {
    "CH-ERSTEIN-": "67",
    "EPSAN-BRUMATH-": "67",
    "CH-MULHOUSE-": "68",
    "CH-ROUFFACH-": "68",
    "CM-ROGGENBERG-": "68",
}


def page_dept(page: str) -> str | None:
    """
    The department of a sector page, None for the page of a city split by
    street.

    >>> page_dept("EPSAN-BRUMATH-G-05"), page_dept("CM-ROGGENBERG-ALTKIRCH-10"), page_dept("COLMAR")
    ('67', '68', None)
    """
    return next((d for start, d in PAGE_DEPTS.items() if page.startswith(start)), None)


def postcodes(communes: dict[str, list[dict]]) -> dict[tuple[str, str], str]:
    """
    (department, normalized commune name) -> first postcode of the commune.

    >>> postcodes({"67": [{"nom": "Val-de-Moder", "codesPostaux": ["67350", "67590"]}]})
    {('67', 'val de moder'): '67350'}
    """
    return {(d, normalize_name(c["nom"])): c["codesPostaux"][0] for d, found in communes.items() for c in found}


@click.command()
def main() -> None:
    """Download the commune table of the Rouffach search into data/communes-rouffach.csv."""
    found = redirects(get(SOURCE["url"], tries=4).decode("utf-8"))
    postcode = postcodes(json.loads(COMMUNES_FILE.read_text(encoding="utf-8")))
    rows = []
    for name, page in found.items():
        dept = page_dept(page)
        if dept is None:
            logger.info(f"{name!r} -> {page!r}: not a sector page, skipped")
            continue
        commune = SOURCE["renames"].get(name, name)
        code = postcode.get((dept, normalize_name(commune)))
        if code is None:
            logger.warning(f"{name!r} ({page}): no commune {commune!r} in {dept}, add it to renames; skipped")
            continue
        rows.append({"id": name, "commune": f"{name} {code}", "age": "a", "cmp": page})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
