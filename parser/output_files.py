"""
Split of the built data into web/data.jsonl (Île-de-France guides) and
web/france.jsonl (the rest of France).
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from coverage import TIERS
from finess_parser import NOTE_PREFIX as FINESS_NOTE
from issues import KINDS
from paths import FRANCE_FILE, OUT_FILE
from structure_names import STRUCTURE_KINDS
from acronyms import expand_acronyms, glossary_meta
from guides import CPOA

# The labels of the structure kinds ("kd"), for the web app.
STKINDS = {k: label for k, (label, _) in STRUCTURE_KINDS.items()}


def record_source(record: dict) -> str:
    """
    Key in "guides" of the source a record cites, the way the app reads it
    (web/common.js: ``g ?? d``).

    Parameters
    ----------
    record : dict
        A sector, unit or commune entry, e.g. ``{"d": "60", "g":
        "hdf-arrete", ...}`` or ``{"d": "75", "page": 135, ...}``.

    Returns
    -------
    str
        E.g. "hdf-arrete", or "75" for a record of the Paris Psycom guide.
    """
    return record.get("g") or record["d"]


def split_files(
    *, entries: list[dict], sectors: dict[str, dict], units: list[dict], streets: list[list], france_streets: list[list], voies: list,
    issues: list[dict], coverage: dict[str, dict], guides: dict[str, dict], local: set[str], france_codes: set[str]
) -> dict[Path, dict]:
    """
    The content of web/data.jsonl (Île-de-France and Hauts-de-France, the
    `local` departments) and web/france.jsonl (the others), each citing
    only the sources its records cite.

    Parameters
    ----------
    entries : list[dict]
        Commune entries (CommuneTable.entries), those of `local` first.
    sectors, units, streets, france_streets, voies, issues, coverage, guides
        The records of the build: sectors by code, units, street rows of
        the guides and of the street tables, approximate streets (BAN),
        issues, coverage by department, every source by key.
    local : set[str]
        The departments of data.jsonl, e.g. {"75", ..., "60", "02"}.
    france_codes : set[str]
        The codes of the ANAP sectors, which go to france.jsonl.

    Returns
    -------
    dict[Path, dict]
        {OUT_FILE: data, FRANCE_FILE: data}, for datafile.write_data.
    """
    # Split: the ANAP records go to france.jsonl. Its communes are the end of
    # entries (see fetch_official_communes), so the street indexes of
    # data.jsonl stay valid once the app appends them (datafile.merge_data).
    today = dt.date.today().isoformat()
    n_local = sum(1 for e in entries if e["d"] in local)
    assert all(e["d"] in local for e in entries[:n_local]), "IDF/HdF communes must come first"
    # Each file lists the sources its own records cite (record_source), so a
    # source of one region only is not dragged into the other file:
    # "f2rsm-cmp" is in both (Oise sectors, Nord sectors), "ghr-cmp" and
    # "chgm-cmp" only in france.jsonl.
    local_sectors = {k: v for k, v in sectors.items() if k not in france_codes}
    # A commune absent from every source (the "uncovered" ones above) cites
    # nothing: its department may have no guide ("01" in france.jsonl).
    cited = [e for e in entries if e["parts"] or e["streets"]]
    local_guides = {record_source(r) for r in [*local_sectors.values(), *units, *cited] if r["d"] in local}
    local_guides |= {s["g"] for v in local_sectors.values() for s in v["st"] if "g" in s}
    france_sectors = {k: v for k, v in sectors.items() if k in france_codes}
    france_guides = {record_source(r) for r in [*france_sectors.values(), *cited] if r["d"] not in local}
    # Plus the sources of single structures (append_structures).
    france_guides |= {s["g"] for v in france_sectors.values() for s in v["st"] if "g" in s}
    # And FINESS, cited by the note of the units a "keep_finess" sector keeps
    # after its source (sector_assembly.append_structures), also once no
    # sector takes FINESS as its first source.
    france_guides |= {"finess" for v in france_sectors.values() for s in v["st"] if s.get("note", "").startswith(FINESS_NOTE)}
    # An issue goes to the file of its department, with the sources it cites
    # (an IDF commune may cite the ANAP map, which data.jsonl lacks otherwise).
    local_issues = [i for i in issues if i["d"] in local]
    france_issues = [i for i in issues if i["d"] not in local]
    local_guides |= {key for i in local_issues for key, *_ in i["src"]}
    # The approximate streets cite the BAN (all in Paris and the 93).
    if voies:
        local_guides.add("ban")
    # The street rows whose adult sector comes from a map (ghu_map.py).
    local_guides |= {s[7]["g"] for s in streets if len(s) > 7}
    france_guides |= {key for i in france_issues for key, *_ in i["src"]}
    # And the documents confirming communes of the map (commune_checks.py).
    for e in cited:
        for _, key, *_ in e.get("chk", []):
            (local_guides if e["d"] in local else france_guides).add(key)
    files = {
        OUT_FILE: {
            "generated": today,
            # Sorted, so the files do not depend on the order the sources are read in.
            "guides": {k: guides[k] for k in sorted(local_guides)},
            # Named like the structures, « CPOA (centre psychiatrique ...) ».
            "cpoa": CPOA | {"name": expand_acronyms(CPOA["name"])},
            "sectors": local_sectors,
            "units": units,
            "communes": entries[:n_local],
            "streets": streets,
            "voies": voies,
            "issues": local_issues,
            "coverage": {d: c for d, c in coverage.items() if d in local},
            "tiers": TIERS,
            "kinds": KINDS,
            "stkinds": STKINDS,
            "acronyms": glossary_meta(),
        },
        FRANCE_FILE: {
            "generated": today,
            "guides": {k: guides[k] for k in sorted(france_guides)},
            # The CPOA is the Paris psychiatric emergency desk: not repeated
            # here, the app keeps the one of data.jsonl.
            "cpoa": None,
            "sectors": france_sectors,
            "units": [],
            "communes": entries[n_local:],
            "streets": france_streets,
            "voies": [],
            "issues": france_issues,
            "coverage": {d: c for d, c in coverage.items() if d not in local},
            "tiers": TIERS,
            "kinds": KINDS,
            "stkinds": STKINDS,
            "acronyms": glossary_meta(),
        },
    }
    return files
