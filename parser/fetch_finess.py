# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Extract the CMPs and CATTPs of the FINESS directory into the repository.

FINESS (Fichier national des établissements sanitaires et sociaux) lists
every health establishment of France with its address and phone. Its
"établissements géolocalisés" extraction is published on data.gouv.fr
under the Licence Ouverte:
https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements/
It is a 45 MB ';' separated file of two record types, "structureet" (the
establishment) and "geolocalisation" (its Lambert-93 coordinates).

Usage::

    uv run parser/fetch_finess.py

It keeps the CMPs (category 156) and CATTPs (425) and writes their
columns, unchanged, joined with their coordinates, sorted by FINESS
number for readable diffs, to paths.FINESS_FILE (versioned)::

    nofinesset,nofinessej,categetab,rs,rslongue,complrs,compldistrib,numvoie,typvoie,voie,compvoie,lieuditbp,departement,commune,ligneacheminement,telephone,x,y
    010002699,010780054,156,CMP ADULTES BOURG,CMP ADULTES DE BOURG EN BRESSE,,,22,AV,DE BAGNEUX,,,01,053,01000 BOURG EN BRESSE,0474520000,870000.1,6570000.2

FINESS does not say which psychiatric sector a CMP serves:
finess_parser.py deduces it. Each row can be checked by its FINESS number
on https://finess.esante.gouv.fr (search "Établissement").

After a new extraction, update finess_parser.FINESS_SOURCE (edition, and
the sha256 the build checks, printed here) and run the tests.

Written with Claude Code.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import FINESS_FILE  # noqa: E402

DATASET_API = "https://www.data.gouv.fr/api/1/datasets/finess-extraction-du-fichier-des-etablissements/"
# Title of the geolocated extraction among the resources of the dataset,
# e.g. "Extraction Finess des Etablissements géolocalisés au 04/05/2026."
RESOURCE_TITLE = re.compile(r"Etablissements géolocalisés au (\d\d/\d\d/\d{4})")
# Categories kept: CMP, CATTP (libcategetab of FINESS).
CATEGORIES = {"156": "Centre Médico-Psychologique (C.M.P.)", "425": "Centre Accueil Thérapeutique à temps partiel (C.A.T.T.P.)"}
# Columns of a "structureet" record (after its type), as named by the
# dataset description (etalab_cs1100507.pdf); those kept are COLUMNS.
STRUCTURE = (
    "nofinesset nofinessej rs rslongue complrs compldistrib numvoie typvoie voie compvoie lieuditbp commune "
    "departement libdepartement ligneacheminement telephone telecopie categetab"
).split()
COLUMNS = (
    "nofinesset nofinessej categetab rs rslongue complrs compldistrib numvoie typvoie voie compvoie lieuditbp "
    "departement commune ligneacheminement telephone x y"
).split()


def get(url: str) -> bytes:
    """The body of a GET request."""
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "psymap"}), timeout=120) as r:
        return r.read()


def latest_resource() -> tuple[str, str]:
    """(url, extraction date) of the geolocated extraction on data.gouv.fr."""
    for res in json.loads(get(DATASET_API))["resources"]:
        if m := RESOURCE_TITLE.search(res["title"]):
            return res["url"], m.group(1)
    raise click.ClickException(f"no resource titled like {RESOURCE_TITLE.pattern!r} in {DATASET_API}")


def fix_c1(text: str) -> str:
    """
    The text with its C1 control characters read as Windows-1252, as FINESS
    stores some apostrophes as U+0092.

    Examples
    --------
    >>> fix_c1("CMP ENFANT MONTS D\x92OR")
    'CMP ENFANT MONTS D’OR'
    """
    return re.sub("[\x80-\x9f]", lambda m: m[0].encode("latin-1").decode("cp1252", "replace"), text)


def extract(text: str) -> list[dict[str, str]]:
    """
    The CMP and CATTP rows of the extraction, with their coordinates.

    Examples
    --------
    >>> text = '''finess;etalab;98;2026-05-12
    ... structureet;010002699;010780054;CMP;CMP DE BOURG;;;22;AV;DE BAGNEUX;;;053;01;AIN;01000 BOURG;0474520000;;156;x
    ... structureet;010000001;010780054;CH;CH;;;1;R;DU PONT;;;053;01;AIN;01000 BOURG;;;355;x
    ... geolocalisation;010002699;870000.1;6570000.2;1,ATLASANTE,100,IGN,BD_ADRESSE,V2.2,LAMBERT_93;2026-05-01'''
    >>> [(r["nofinesset"], r["voie"], r["x"]) for r in extract(text)]
    [('010002699', 'DE BAGNEUX', '870000.1')]
    """
    rows: dict[str, dict[str, str]] = {}
    xy: dict[str, tuple[str, str]] = {}
    for rec in csv.reader(io.StringIO(text), delimiter=";"):
        if rec[0] == "structureet":
            row = dict(zip(STRUCTURE, rec[1:]))
            if row["categetab"] in CATEGORIES:
                rows[row["nofinesset"]] = row
        elif rec[0] == "geolocalisation":
            xy[rec[1]] = (rec[2], rec[3])
    for k, row in rows.items():
        row["x"], row["y"] = xy.get(k, ("", ""))
    return [{c: rows[k][c] for c in COLUMNS} for k in sorted(rows)]


@click.command()
@click.option("--csv", "local", type=click.Path(exists=True, dir_okay=False, path_type=Path), help="Extraction already downloaded.")
def main(local: Path | None) -> None:
    """Extract the CMPs and CATTPs of FINESS into data/finess-cmp.csv."""
    if local is None:
        url, date = latest_resource()
        logger.info(f"downloading the extraction of {date}: {url}")
        raw = get(url)
    else:
        raw = local.read_bytes()
    rows = extract(fix_c1(raw.decode("utf-8")))
    FINESS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with FINESS_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    sha = hashlib.sha256(FINESS_FILE.read_bytes()).hexdigest()
    logger.info(f"wrote {FINESS_FILE} ({len(rows)} rows); now update finess_parser.FINESS_SOURCE: edition and sha256 {sha!r}")


if __name__ == "__main__":
    main()
