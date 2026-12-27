# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf", "xlrd"]
# ///
"""
Download the street table of the EPSM de la Sarthe search tool into the
repository.

The tool, "Où consulter ? Trouvez votre centre de soins" on
https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/,
asks for the age of the patient, a town and, for Le Mans, a street (a form
with one option per street, about 1700). Its results start with the CMP of
the street, whose title names the adult sector, for example for
"11 NOVEMBRE (RUE DU)", option 1:
https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/?patient=26&ville=1&rue=1&s_favorites=1
gives "CMP Oyon +de 18 ans . Sect.6 . Le Mans", and with patient=23
(0 to 12 years) "CMP DW Winnicott -de 12 ans . Le Mans".

Usage::

    uv run parser/fetch_lemans_streets.py   # about 1 h: two requests per street

It writes data/streets-lemans.csv (paths.LEMANS_STREETS_FILE), sorted by
street, read by the build (street_tables)::

    id,voie,adulte,enfant
    1,11 NOVEMBRE (RUE DU),CMP Oyon +de 18 ans . Sect.6 . Le Mans,CMP DW Winnicott -de 12 ans . Le Mans

After a new download, update street_tables.STREET_SOURCES["epsm-sarthe-le-mans-rues"]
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
from paths import LEMANS_STREETS_FILE  # noqa: E402
from street_tables import STREET_SOURCES, select_options, write_table  # noqa: E402
from transcribed_cmps import page_text  # noqa: E402

SOURCE = STREET_SOURCES["epsm-sarthe-le-mans-rues"]
# Age option of the form per column: 16 and more, 0 to 12.
PATIENTS = {"adulte": "26", "enfant": "23"}
# The CMP title of each column ends its age band like this.
AGES = {"adulte": "+de 18 ans", "enfant": "-de 12 ans"}


def street_cmp(page: str, age: str) -> str:
    """
    The title of the only CMP of a page whose title has `age`.

    The results are blocks ending with "Voir la fiche", the title second
    (after the types of the structure). A day unit of the same age (a CATTG
    such as "CATTG Gazonfier -de 12 ans . Le Mans") can follow the CMP.

    >>> street_cmp("<a>Effacer les filtres</a><p>Centre médico-psychologique (CMP)</p><h3>CMP Oyon +de 18 ans . Sect.6 . Le Mans</h3><p>2 bis Bv</p><a>Voir la fiche</a>"
    ...            "<p>CMP</p><h3>CMP +de 16 ans . Montval sur Loir</h3><a>Voir la fiche</a>"
    ...            "<p>CATTG</p><h3>CATTG Oyon +de 18 ans . Le Mans</h3><a>Voir la fiche</a>", "+de 18 ans")
    'CMP Oyon +de 18 ans . Sect.6 . Le Mans'
    """
    lines = page_text(page).split("\n")
    lines = lines[lines.index("Effacer les filtres") + 1:]
    blocks, block = [], []
    for line in map(str.strip, lines):
        if line == "Voir la fiche":
            blocks.append(block)
            block = []
        else:
            block.append(line)
    found = [b[1] for b in blocks if len(b) > 1 and b[1].startswith("CMP ") and age in b[1]]
    if len(found) != 1:
        raise ValueError(f"{len(found)} CMP {age!r} in the page, expected 1: {found}")
    return found[0]


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the street table of the EPSM de la Sarthe tool into data/streets-lemans.csv."""
    options = select_options(get(SOURCE["url"]).decode("utf-8"), 'name="rue"')
    logger.info(f"{len(options)} streets")
    rows = []
    for n, (sid, name) in enumerate(options, 1):
        row = {"id": sid, "voie": name}
        try:
            for col, patient in PATIENTS.items():
                page = get(SOURCE["link"].format(sid).replace("patient=26", f"patient={patient}"), timeout=60)
                row[col] = street_cmp(page.decode("utf-8", "replace"), AGES[col])
                time.sleep(delay)
        except ValueError as e:
            logger.warning(f"{sid} {name!r}: {e}, skipped")
            continue
        rows.append(row)
        if n % 100 == 0:
            logger.info(f"{n}/{len(options)}")
    rows.sort(key=lambda r: (r["voie"], int(r["id"])))
    sha = write_table(LEMANS_STREETS_FILE, rows)
    logger.info(f"wrote {LEMANS_STREETS_FILE} ({len(rows)} rows): now update STREET_SOURCES edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
