"""
The psychiatric sectors of La Réunion (974), the only overseas department
listed: the ANAP map does not cover it.

Source: the regional health plan of the ARS La Réunion (PRS 2012-2016,
"Schéma d'organisation des soins", pdf_sources "ars-reunion-prs"), whose
pages 69-70 (as printed) list the communes of each sector in 2011 and at
the plan's target ("Echéance PRS (2016)"). The target column is used: it is
the one the EPSMR follows today (its 2024 activity report gives Saint-Denis
and Sainte-Marie to its North pole, as 99G01 here).

One exception: the plan marks Le Tampon "Rattachement à revoir" in both
adult sectors of the South, without deciding. It keeps its 2011 sector,
99G04 (CHU site Sud).

The child sector of Saint-Denis is printed "99G01" in the child table, a
typo for 99I01 (the code of the FHF sector directory).
"""

from __future__ import annotations

from loguru import logger

from departments import sector_dept

KEY = "ars-reunion-prs"
DEPT = "974"

# Physical PDF pages (1-based, as in "#page=" links) of the two tables.
ADULT_PAGE, CHILD_PAGE = 67, 68

EPSMR = "Établissement public de santé mentale de La Réunion"
CHU_SUD = "CHU de La Réunion (site Sud)"

# {sector code: (établissement, INSEE codes of its communes)}, in the order
# of the plan, e.g. 99G01: Saint-Denis 97411, Sainte-Marie 97418.
SECTORS: dict[str, tuple[str, tuple[str, ...]]] = {
    "99G01": (EPSMR, ("97411", "97418")),
    "99G02": (EPSMR, ("97420", "97409", "97402", "97421", "97410", "97406", "97419")),
    "99G03": (EPSMR, ("97408", "97407", "97415", "97423", "97413")),
    "99G04": (CHU_SUD, ("97401", "97404", "97414", "97424", "97403", "97422")),
    "99G05": (CHU_SUD, ("97416", "97405", "97412", "97417")),
    "99I01": (EPSMR, ("97411", "97418")),
    "99I02": (EPSMR, ("97420", "97409", "97402", "97421", "97410", "97406", "97419")),
    "99I05": (EPSMR, ("97408", "97407", "97415", "97423", "97413")),
    "99I04": (CHU_SUD, ("97401", "97404", "97414", "97424", "97403")),
    "99I03": (CHU_SUD, ("97422", "97416", "97405", "97412", "97417")),
}


def commune_sectors() -> dict[str, dict[str, str]]:
    """
    The adult ("G") and child ("I") sector of each commune of SECTORS.

    Raises ValueError when a commune is in two sectors of a kind.

    Examples
    --------
    >>> commune_sectors()["97422"]
    {'G': '99G04', 'I': '99I03'}
    >>> len(commune_sectors())
    24
    """
    out: dict[str, dict[str, str]] = {}
    for code, (_, communes) in SECTORS.items():
        for insee in communes:
            kinds = out.setdefault(insee, {})
            if code[2] in kinds:
                raise ValueError(f"La Réunion: {insee} in {kinds[code[2]]} and {code}")
            kinds[code[2]] = code
    return out


def add_reunion(*, entries: list[dict], sectors: dict[str, dict]) -> set[str]:
    """
    Add the sectors and commune parts of La Réunion.

    Parameters
    ----------
    entries : list[dict]
        Commune entries of the data file (build_data.CommuneTable.entries),
        whose 974 ones get one part each, e.g. ``{"label": "Le Tampon",
        "part": "", "a": "99G04", "c": "99I03", "page": 67, "pc": 68}``.
    sectors : dict[str, dict]
        Sector entries, completed in place, e.g. "99G04" -> ``{"d": "974",
        "g": "ars-reunion-prs", "page": 67, "att": "Établissement désigné :
        CHU de La Réunion (site Sud)", "own": True, "shared": [], "st":
        []}``. Their CMPs come later, like those of the ANAP sectors.

    Returns
    -------
    set[str]
        Codes of the sectors added, all of france.jsonl.
    """
    for code, (etab, _) in SECTORS.items():
        sectors[code] = {
            "d": sector_dept(code),
            "g": KEY,
            "page": ADULT_PAGE if code[2] == "G" else CHILD_PAGE,
            "att": f"Établissement désigné : {etab}",
            "own": True,
            "shared": [],
            "st": [],
        }
    by_insee = commune_sectors()
    used = set()
    for entry in entries:
        if entry["d"] != DEPT:
            continue
        kinds = by_insee.get(entry["insee"])
        if kinds is None:
            logger.warning(f"La Réunion: {entry['name']} ({entry['insee']}) in no sector")
            continue
        used.add(entry["insee"])
        entry["g"] = KEY
        entry["parts"].append(
            {"label": entry["name"], "part": "", "a": kinds["G"], "c": kinds["I"], "page": ADULT_PAGE, "pc": CHILD_PAGE}
        )
    unused = sorted(set(by_insee) - used)
    if unused:
        raise ValueError(f"La Réunion: INSEE codes unknown to geo.api: {unused}")
    return set(SECTORS)
