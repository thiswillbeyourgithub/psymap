"""
The official communes of every covered department (geo.api.gouv.fr),
with the local copy data/geo-api-communes.json used when the API is unreachable.
"""

from __future__ import annotations

import json
import urllib.request

import click
from loguru import logger

from departments import DEPT_NAMES
from hdf_parser import HDF_DEPTS
from paths import COMMUNES_FILE, ROOT
from guides import GUIDES
from source_files import env_flag

# Communes whose sectors are given per municipal arrondissement: Paris,
# Marseille, Lyon. The app lists their arrondissements instead.
SPLIT_COMMUNES = {"75056", "13055", "69123"}


def fetch_official_communes() -> dict[str, list[dict]]:
    """
    Official communes of the metropolitan departments from geo.api.gouv.fr.

    Île-de-France (GUIDES) comes first, then the Hauts-de-France departments
    (HDF_DEPTS), then the others (DEPT_NAMES order): the build numbers the
    communes in this order (CommuneTable), so the communes of data.jsonl are
    a prefix of the list and france.jsonl only appends to it (streets refer
    to their commune by index).

    Two requests (all communes, all municipal arrondissements) rather than
    one per department: about 3 MB in total either way, but 2 round trips
    instead of 96.

    Returns
    -------
    dict[str, list[dict]]
        {dept: [{"nom", "code", "codesPostaux"}, ...]} in the API order;
        for Paris, Marseille and Lyon, their arrondissements instead of the
        commune itself (the sectors are given per arrondissement).
    """
    base = "https://geo.api.gouv.fr/communes?fields=nom,code,codesPostaux,codeDepartement"
    with urllib.request.urlopen(base, timeout=60) as resp:
        communes = json.load(resp)
    with urllib.request.urlopen(f"{base}&type=arrondissement-municipal", timeout=60) as resp:
        arrondissements = json.load(resp)
    out: dict[str, list[dict]] = {d: [] for d in [*GUIDES, *HDF_DEPTS, *DEPT_NAMES]}
    for c in communes:
        dept = c.pop("codeDepartement")
        # Overseas departments not in dom_tables.py are not covered: not in DEPT_NAMES.
        if dept not in out:
            continue
        if c["code"] in SPLIT_COMMUNES:
            continue
        out[dept].append(c)
    for a in arrondissements:
        out[a.pop("codeDepartement")].append(a)
    logger.info(f"{sum(map(len, out.values()))} communes in {len(out)} departments")
    return out


def save_communes(official: dict[str, list[dict]]) -> None:
    """Write the local communes fallback (data/geo-api-communes.json)."""
    COMMUNES_FILE.parent.mkdir(parents=True, exist_ok=True)
    # One commune per line: compact (about 35000 communes) yet readable in
    # `git diff` when geo.api changes a commune.
    lines = []
    for i, (dept, communes) in enumerate(official.items()):
        body = ",\n".join(json.dumps(c, ensure_ascii=False) for c in communes)
        sep = "," if i < len(official) - 1 else ""
        lines.append(f"{json.dumps(dept)}: [\n{body}\n]{sep}")
    COMMUNES_FILE.write_text("{\n" + "\n".join(lines) + "\n}\n", encoding="utf-8")
    logger.info(f"wrote {COMMUNES_FILE}")


def load_communes() -> dict[str, list[dict]]:
    """
    Official communes for the build: online first, local copy as fallback.

    A successful fetch also refreshes the local copy, so the fallback is the
    last list that worked (a change shows up in `git diff`). When the fetch
    fails, the local copy is used only if PSYMAP_ALLOW_LOCAL_COMMUNES is set.
    """
    try:
        official = fetch_official_communes()
    except OSError as e:  # urllib errors (URLError, timeouts) are OSErrors
        if not env_flag("PSYMAP_ALLOW_LOCAL_COMMUNES") or not COMMUNES_FILE.exists():
            raise click.ClickException(
                f"cannot fetch the communes from geo.api.gouv.fr ({e}). Set PSYMAP_ALLOW_LOCAL_COMMUNES=1 "
                f"to use the local copy {COMMUNES_FILE.relative_to(ROOT)}."
            ) from e
        logger.warning(f"geo.api.gouv.fr unreachable ({e}): using {COMMUNES_FILE} (PSYMAP_ALLOW_LOCAL_COMMUNES)")
        return json.loads(COMMUNES_FILE.read_text(encoding="utf-8"))
    save_communes(official)
    return official
