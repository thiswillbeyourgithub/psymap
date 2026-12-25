# /// script
# requires-python = ">=3.10"
# dependencies = ["tableauhyperapi", "click", "loguru"]
# ///
"""
Extract the ANAP map of the psychiatric sectors of France into the repository.

The ANAP (Agence nationale de la performance sanitaire et médico-sociale)
publishes the adult ("G") and child ("I") sector of every commune of
metropolitan France as an interactive Tableau map:
https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention
(article: https://anap.fr/s/article/cartographie-interactive-zones-intervention-psychiatrie).
There is no CSV download. The data is inside the workbook file (.twb), which
is a zip holding a Tableau "hyper" database, read here with Tableau's own
reader (tableauhyperapi, a 90 MB wheel: this is why the extraction is a
separate script, run by hand when ANAP updates the map, and its output is
committed, so the build needs neither the wheel nor the Tableau server).

Usage::

    uv run parser/fetch_anap.py              # download the workbook and extract
    uv run parser/fetch_anap.py --twb F.twb  # extract a workbook downloaded by hand

It writes three versioned files (paths.ANAP_FILE, ANAP_MOVES_FILE, ANAP_RESTORED_FILE):

data/anap-zones.csv
    The table of the map as is (same columns, same text, including the
    source's own typos), sorted by INSEE code for readable diffs:

        Code INSEE,Libellé Commune,Département,Région,Code Secteur Adulte,Établissement Adulte,Code Secteur Mineur,Établissement Mineur
        60057,BEAUVAIS,OISE -60,HAUTS-DE-FRANCE,60G01,CH Isarien,60I02,CH Isarien

    Every row can be checked online: the map filtered on its INSEE code,
    https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention?Code%20INSEE=60057
    (anap_parser.ANAP_SOURCE "link", the source link of the app).

data/anap-insee-moves.csv
    The INSEE codes of the map that are no longer communes (about 1800:
    communes merged into "communes nouvelles" since the map was made), with
    the current commune(s) each became part of and its former name:

        old,new,name
        14376,14336,Le Mesnil-Durand
        14376,14581,Le Mesnil-Durand

    Computed from the official list of communes (geo.api.gouv.fr) and the
    INSEE file of commune changes since 1943 (code officiel géographique,
    "mouvements des communes"), following merges until a current commune.
    A former commune split between two new ones maps to both (one row each).
    Each row can be checked on https://www.insee.fr/fr/metadonnees/cog/commune/COM<old>.

data/anap-insee-restored.csv
    The current communes absent from the map because they were split back
    out of a commune that the map still lists alone ("rétablissement", about
    twenty, 2000 to 2017): their territory is in the parent's row.

        restored,parent,name
        31300,31483,Saint-Gaudens

    From the same INSEE file (MOD 21 rows); each can be checked on
    https://www.insee.fr/fr/metadonnees/cog/commune/COM<restored>.

After a new extraction, update anap_parser.ANAP_SOURCE (edition, and the
sha256 the build checks) and run the tests: the parser was written for this
layout.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads import get  # noqa: E402
from paths import ANAP_FILE, ANAP_MOVES_FILE, ANAP_RESTORED_FILE  # noqa: E402

WORKBOOK = "CarteZonesInterventionsPsychiatriquesANAP"
TWB_URL = f"https://public.tableau.com/workbooks/{WORKBOOK}.twb"
# Gives the publication date of the workbook ("lastUpdateDate", in ms), the
# edition of anap_parser.ANAP_SOURCE.
INFO_URL = f"https://public.tableau.com/profile/api/workbook/{WORKBOOK}"
GEO_COMMUNES_URL = "https://geo.api.gouv.fr/communes?fields=code&format=json"
GEO_ARRONDISSEMENTS_URL = "https://geo.api.gouv.fr/communes?type=arrondissement-municipal&fields=code&format=json"
# INSEE publishes one file per year, at a new address each time: update it
# when the communes of geo.api.gouv.fr move to the next year.
# TODO: check for v_mvt_commune_2027.csv in January 2027.
INSEE_MOVES_URL = "https://www.insee.fr/fr/statistiques/fichier/8740222/v_mvt_commune_2026.csv"

# Column order of data/anap-zones.csv: the one of the map table.
COLUMNS = [
    "Code INSEE",
    "Libellé Commune",
    "Département",
    "Région",
    "Code Secteur Adulte",
    "Établissement Adulte",
    "Code Secteur Mineur",
    "Établissement Mineur",
]


def read_hyper(twb: Path) -> list[dict[str, str]]:
    """
    Rows of the "Zones" table of the hyper database inside a workbook.

    Parameters
    ----------
    twb : Path
        Workbook file (a zip, despite the .twb name).

    Returns
    -------
    list[dict[str, str]]
        One dict per row, keyed by COLUMNS, e.g. {"Code INSEE": "60057",
        "Libellé Commune": "BEAUVAIS", ...}.
    """
    # Imported here: only this function needs the 90 MB wheel.
    from tableauhyperapi import Connection, HyperProcess, Telemetry

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(twb) as z:
        hyper = next(n for n in z.namelist() if n.endswith(".hyper"))
        path = z.extract(hyper, tmp)
        # The hyper server writes its logs into the working directory by
        # default: sent to the temporary folder instead.
        with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": tmp}) as hp:
            with Connection(hp.endpoint, path) as conn:
                tables = [t for s in conn.catalog.get_schema_names() for t in conn.catalog.get_table_names(s)]
                table = next(t for t in tables if "Zones" in str(t))
                names = [col.name.unescaped for col in conn.catalog.get_table_definition(table).columns]
                missing = set(COLUMNS) - set(names)
                if missing:
                    raise click.ClickException(f"columns {sorted(missing)} not in {table} ({names}): the map changed")
                rows = conn.execute_list_query(f"SELECT * FROM {table}")
    return [{name: "" if v is None else str(v) for name, v in zip(names, row)} for row in rows]


def stale_moves(codes: set[str], current: set[str], moves_csv: str) -> list[tuple[str, str, str]]:
    """
    Current commune(s) of the INSEE codes that are no longer communes.

    Parameters
    ----------
    codes : set[str]
        INSEE codes of the map.
    current : set[str]
        Codes of the current communes and municipal arrondissements.
    moves_csv : str
        INSEE file of commune changes (columns MOD, DATE_EFF, TYPECOM_AV,
        COM_AV, ..., LIBELLE_AV, TYPECOM_AP, COM_AP, ...).

    Returns
    -------
    list[tuple[str, str, str]]
        Sorted (old code, current code, former name) rows, e.g.
        ("14376", "14581", "Le Mesnil-Durand"). A code with no current
        commune is logged and left out.
    """
    # Edge old -> new for every change between two communes ("COM"), merges
    # and splits alike; a change that keeps the code (renaming) is a loop and
    # is dropped.
    edges: dict[str, set[str]] = {}
    names: dict[str, tuple[str, str]] = {}
    for r in csv.DictReader(io.StringIO(moves_csv)):
        if r["TYPECOM_AV"] != "COM" or r["TYPECOM_AP"] not in ("COM", "ARM"):
            continue
        old, new = r["COM_AV"], r["COM_AP"]
        # Latest name of the former commune, for the part labels of the app.
        if old not in names or r["DATE_EFF"] > names[old][0]:
            names[old] = (r["DATE_EFF"], r["LIBELLE_AV"])
        if old != new:
            edges.setdefault(old, set()).add(new)
    out = []
    for code in sorted(codes - current):
        # Follow the changes until current communes. A current commune is not
        # expanded: a commune restored later from it (an edge from the new
        # commune) is another territory.
        found, todo, seen = set(), [code], {code}
        while todo:
            for nxt in edges.get(todo.pop(), ()):
                if nxt in seen:
                    continue
                seen.add(nxt)
                if nxt in current:
                    found.add(nxt)
                else:
                    todo.append(nxt)
        if not found:
            logger.warning(f"{code}: no current commune found in the INSEE changes")
        out += [(code, new, names.get(code, ("", ""))[1]) for new in sorted(found)]
    return out


def restorations(codes: set[str], current: set[str], moves_csv: str) -> list[tuple[str, str, str]]:
    """
    Current communes absent from the map, split back out of a map commune.

    Parameters
    ----------
    codes, current, moves_csv
        As in stale_moves.

    Returns
    -------
    list[tuple[str, str, str]]
        Sorted (restored code, parent code, parent name) rows: a commune
        restored (MOD 21) from a commune of the map, absent from the map
        itself, so the parent's row covers its territory.

    Examples
    --------
    >>> moves = "MOD,DATE_EFF,TYPECOM_AV,COM_AV,LIBELLE_AV,TYPECOM_AP,COM_AP\\n"
    >>> moves += "21,2008-02-13,COMA,31300,Lieoux,COM,31300\\n"
    >>> moves += "21,2008-02-13,COM,31483,Saint-Gaudens,COM,31300\\n"
    >>> restorations({"31483"}, {"31483", "31300"}, moves)
    [('31300', '31483', 'Saint-Gaudens')]
    """
    out = set()
    for r in csv.DictReader(io.StringIO(moves_csv)):
        new, old = r["COM_AP"], r["COM_AV"]
        if r["MOD"] == "21" and r["TYPECOM_AV"] == "COM" and old != new and old in codes and new in current - codes:
            out.add((new, old, r["LIBELLE_AV"]))
    return sorted(out)


@click.command()
@click.option("--twb", type=click.Path(exists=True, dir_okay=False, path_type=Path), help="Workbook already downloaded (by a browser, if the Tableau server blocks scripts).")
def main(twb: Path | None) -> None:
    """Extract the ANAP map into data/anap-zones.csv, anap-insee-moves.csv and anap-insee-restored.csv."""
    try:
        info = json.loads(get(INFO_URL))
        published = dt.datetime.fromtimestamp(info["lastUpdateDate"] / 1000, dt.timezone.utc).date()
        logger.info(f"workbook {info.get('title')!r}, published {published}: the edition of anap_parser.ANAP_SOURCE")
    except (OSError, ValueError, KeyError) as e:
        logger.warning(f"publication date unknown ({e}): see {INFO_URL}")
    with tempfile.TemporaryDirectory() as tmp:
        if twb is None:
            twb = Path(tmp) / "anap.twb"
            twb.write_bytes(get(TWB_URL))
            logger.info(f"downloaded {TWB_URL} ({twb.stat().st_size // 1024} KiB)")
        rows = read_hyper(twb)
    rows.sort(key=lambda r: [r[c] for c in COLUMNS])
    ANAP_FILE.parent.mkdir(parents=True, exist_ok=True)
    with ANAP_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    logger.info(f"wrote {ANAP_FILE} ({len(rows)} rows)")

    current = {c["code"] for c in json.loads(get(GEO_COMMUNES_URL))}
    current |= {c["code"] for c in json.loads(get(GEO_ARRONDISSEMENTS_URL))}
    codes = {r["Code INSEE"] for r in rows}
    changes = get(INSEE_MOVES_URL).decode("utf-8")
    for path, header, table in (
        (ANAP_MOVES_FILE, ["old", "new", "name"], stale_moves(codes, current, changes)),
        (ANAP_RESTORED_FILE, ["restored", "parent", "name"], restorations(codes, current, changes)),
    ):
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(table)
        logger.info(f"wrote {path} ({len(table)} rows)")
    sha = hashlib.sha256(ANAP_FILE.read_bytes()).hexdigest()
    logger.info(f"now update anap_parser.ANAP_SOURCE: edition (publication date above) and sha256 {sha!r}")


if __name__ == "__main__":
    main()
