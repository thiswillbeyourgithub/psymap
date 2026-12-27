# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf", "xlrd"]
# ///
"""
Download the street table of the EPSM du Loiret search tool into the
repository.

The tool, "Où consulter ?" on https://www.epsm-loiret.fr/ou-consulter/, asks
for a profile (adult or child), a town and, for Orléans, a street (a form
with one option per street, about 1200, some cut by house numbers). Its
result, a POST of the form, names the CMP of the street after "qui réside
à", for example for "ACACIAS (place des)", option 2060: "CMP Orléans Chanzy"
(profil=18, adult) and "CMP Orléans Bourgogne" (profil=19, child).

Usage::

    uv run parser/fetch_orleans_streets.py   # about 1 h: two requests per street

It writes data/streets-orleans.csv (paths.ORLEANS_STREETS_FILE), sorted by
street, read by the build (street_tables)::

    id,voie,adulte,enfant
    2060,ACACIAS (place des),CMP Orléans Chanzy,CMP Orléans Bourgogne

After a new download, update street_tables.STREET_SOURCES["epsm-loiret-orleans-rues"]
(edition, and the sha256 the build checks; a new CMP needs its sector).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import ORLEANS_STREETS_FILE  # noqa: E402
from street_tables import STREET_SOURCES, select_options, write_table  # noqa: E402
from transcribed_cmps import page_text  # noqa: E402

SOURCE = STREET_SOURCES["epsm-loiret-orleans-rues"]
# Profile option of the form per column, and the town option of Orléans.
PROFILES = {"adulte": "18", "enfant": "19"}
ORLEANS = "3287"


def street_cmp(page: str) -> str:
    """
    The CMP of a result page: the first line starting with "CMP " after
    "qui réside à" (a pole and its chiefs come before it), or "" when the
    tool has no result (no child CMP for a few streets).

    >>> street_cmp("<p>qui réside à</p><p>Orléans adresse : ACACIAS (place des)</p><p>Filière Ambulatoire</p>"
    ...            "<p>Chef de Pôle : Dr X</p><h3>CMP Orléans Chanzy</h3><p>Adresse :</p><p>4 rue Chanzy</p>")
    'CMP Orléans Chanzy'
    >>> street_cmp("<p>qui réside à</p><p>Orléans adresse : X</p><p>Nous sommes désolés mais aucun résultat n'a été trouvé !</p>")
    ''
    """
    lines = [line.strip() for line in page_text(page).split("\n")]
    lines = lines[lines.index("qui réside à") + 1:]
    if any("aucun résultat" in line for line in lines):
        return ""
    found = next((line for line in lines if line.startswith("CMP ")), None)
    if found is None:
        raise ValueError("no CMP in the page")
    return found


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the street table of the EPSM du Loiret tool into data/streets-orleans.csv."""
    # "00" is the "Votre rue" placeholder.
    options = [o for o in select_options(get(SOURCE["url"]).decode("utf-8"), 'name="rue"') if o[0] != "00"]
    logger.info(f"{len(options)} streets")
    rows = []
    for n, (sid, name) in enumerate(options, 1):
        row = {"id": sid, "voie": name}
        try:
            for col, profile in PROFILES.items():
                form = {"profil": profile, "ville": ORLEANS, "rue": sid, "cache": "valid"}
                row[col] = street_cmp(get(SOURCE["url"], timeout=60, data=form).decode("utf-8", "replace"))
                time.sleep(delay)
        except ValueError as e:
            logger.warning(f"{sid} {name!r}: {e}, skipped")
            continue
        rows.append(row)
        if n % 100 == 0:
            logger.info(f"{n}/{len(options)}")
    rows.sort(key=lambda r: (r["voie"], int(r["id"])))
    sha = write_table(ORLEANS_STREETS_FILE, rows)
    logger.info(f"wrote {ORLEANS_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
