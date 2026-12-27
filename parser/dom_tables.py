"""
The psychiatric sectors of the overseas departments listed, which the ANAP
map does not cover: one DomTable each, transcribed from an official document
that gives the communes of each sector.

La Réunion (974): the three sectors of the EPSMR (Nord, Est, Ouest, each an
adult and a child sector with the same communes) come from its 2025 activity
report (pdf_sources "epsmr-ra2025", pages 14-15), those of the CHU site Sud
from the regional health plan of the ARS La Réunion (PRS 2012-2016, "Schéma
d'organisation des soins", pdf_sources "ars-reunion-prs"), whose pages 69-70
(as printed) list the communes of each sector in 2011 and at the plan's
target ("Echéance PRS (2016)"). The target column is used: the EPSMR report
gives the same communes for its sectors. One exception: the plan marks Le
Tampon "Rattachement à revoir" in both adult sectors of the South, without
deciding. It keeps its 2011 sector, 99G04 (CHU site Sud). The child sector
of Saint-Denis is printed "99G01" in the child table, a typo for 99I01 (the
code of the FHF sector directory).

Guadeloupe (971): the report of the Chambre régionale des comptes on the
EPSM de Guadeloupe (2026, pdf_sources "crc-epsm-guadeloupe"). Its graph 3
(page 31) lists the communes of the six adult sectors, 96G01-96G06; of Les
Saintes it names Terre-de-Haut only, and the EPSM gives "les Saintes" (both
islands) to 96G02, so Terre-de-Bas is there too. The two child sectors split
the archipelago by island (page 15, map of annex 3 page 106): 96I01 is
Basse-Terre with Les Saintes, the communes of 96G01-96G03, and 96I02
Grande-Terre with Marie-Galante and La Désirade, those of 96G04-96G06.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from loguru import logger

from departments import sector_dept


@dataclass(frozen=True)
class DomTable:
    """
    The sectors of one overseas department.

    Attributes
    ----------
    key : str
        Key of its document in PDF_SOURCES, e.g. "ars-reunion-prs".
    dept : str
        Department code, e.g. "974".
    adult_page, child_page : int
        Physical PDF pages (1-based, as in "#page=" links) of the adult and
        child sector lists.
    sectors : dict[str, tuple[str, tuple[str, ...]]]
        {sector code: (établissement, INSEE codes of its communes)}, e.g.
        "99G01": (EPSMR, ("97411", "97418")) for Saint-Denis and Sainte-Marie.
    cited : dict[str, tuple[str, int]]
        Sectors given by another document than "key": {sector code: (its
        key in PDF_SOURCES, physical page)}, e.g. "99G01": ("epsmr-ra2025", 14).
    """

    key: str
    dept: str
    adult_page: int
    child_page: int
    sectors: dict[str, tuple[str, tuple[str, ...]]]
    cited: dict[str, tuple[str, int]] = field(default_factory=dict)

    @property
    def keys(self) -> set[str]:
        """Keys of all its documents, e.g. {"ars-reunion-prs", "epsmr-ra2025"}."""
        return {self.key, *(key for key, _ in self.cited.values())}

    def source(self, code: str) -> tuple[str, int]:
        """
        Key and physical page of the document giving a sector.

        Examples
        --------
        >>> REUNION.source("99G04"), REUNION.source("99I02")
        (('ars-reunion-prs', 67), ('epsmr-ra2025', 15))
        """
        return self.cited.get(code) or (self.key, self.adult_page if code[2] == "G" else self.child_page)


EPSMR = "Établissement public de santé mentale de La Réunion"
CHU_SUD = "CHU de La Réunion (site Sud)"

# The three pôles of the EPSMR, each an adult and a child sector with the
# same communes, and their page in its 2025 activity report, e.g. Nord:
# Saint-Denis and Sainte-Marie, page 14.
_EPSMR_POLES = {
    ("99G01", "99I01"): (("97411", "97418"), 14),
    ("99G02", "99I02"): (("97420", "97409", "97402", "97421", "97410", "97406", "97419"), 15),
    ("99G03", "99I05"): (("97408", "97407", "97415", "97423", "97413"), 15),
}
REUNION = DomTable(
    key="ars-reunion-prs",
    dept="974",
    adult_page=67,
    child_page=68,
    sectors={
        **{code: (EPSMR, communes) for codes, (communes, _) in _EPSMR_POLES.items() for code in codes},
        "99G04": (CHU_SUD, ("97401", "97404", "97414", "97424", "97403", "97422")),
        "99G05": (CHU_SUD, ("97416", "97405", "97412", "97417")),
        "99I04": (CHU_SUD, ("97401", "97404", "97414", "97424", "97403")),
        "99I03": (CHU_SUD, ("97422", "97416", "97405", "97412", "97417")),
    },
    cited={code: ("epsmr-ra2025", page) for codes, (_, page) in _EPSMR_POLES.items() for code in codes},
)

EPSMG = "Établissement public de santé mentale de Guadeloupe"
# The adult sectors in the order of the report, e.g. 96G03: Deshaies,
# Sainte-Rose, Baie-Mahault, Lamentin.
_GUADELOUPE_ADULT = {
    "96G01": ("97121", "97106", "97134", "97104", "97105", "97124", "97109"),
    "96G02": ("97133", "97132", "97131", "97130", "97107", "97114", "97118"),
    "96G03": ("97111", "97129", "97103", "97115"),
    "96G04": ("97101", "97108", "97112", "97126"),
    "96G05": ("97120", "97113", "97128"),
    "96G06": ("97116", "97119", "97102", "97122", "97117", "97110", "97125"),
}
GUADELOUPE = DomTable(
    key="crc-epsm-guadeloupe",
    dept="971",
    adult_page=31,
    child_page=106,
    sectors={
        **{code: (EPSMG, communes) for code, communes in _GUADELOUPE_ADULT.items()},
        "96I01": (EPSMG, sum((_GUADELOUPE_ADULT[f"96G0{i}"] for i in (1, 2, 3)), ())),
        "96I02": (EPSMG, sum((_GUADELOUPE_ADULT[f"96G0{i}"] for i in (4, 5, 6)), ())),
    },
)

TABLES: tuple[DomTable, ...] = (REUNION, GUADELOUPE)


def commune_sectors(table: DomTable) -> dict[str, dict[str, str]]:
    """
    The adult ("G") and child ("I") sector of each commune of a table.

    Raises ValueError when a commune is in two sectors of a kind.

    Examples
    --------
    >>> commune_sectors(REUNION)["97422"]
    {'G': '99G04', 'I': '99I03'}
    >>> len(commune_sectors(REUNION)), len(commune_sectors(GUADELOUPE))
    (24, 32)
    >>> commune_sectors(GUADELOUPE)["97130"]
    {'G': '96G02', 'I': '96I01'}
    """
    out: dict[str, dict[str, str]] = {}
    for code, (_, communes) in table.sectors.items():
        for insee in communes:
            kinds = out.setdefault(insee, {})
            if code[2] in kinds:
                raise ValueError(f"{table.dept}: {insee} in {kinds[code[2]]} and {code}")
            kinds[code[2]] = code
    return out


def add_dom(*, entries: list[dict], sectors: dict[str, dict]) -> set[str]:
    """
    Add the sectors and commune parts of the overseas departments of TABLES.

    Parameters
    ----------
    entries : list[dict]
        Commune entries of the data file (guide_entries.CommuneTable.entries),
        whose overseas ones get one part each, e.g. ``{"label": "Le Tampon",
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
    added: set[str] = set()
    for table in TABLES:
        for code, (etab, _) in table.sectors.items():
            key, page = table.source(code)
            sectors[code] = {
                "d": sector_dept(code),
                "g": key,
                "page": page,
                "att": f"Établissement désigné : {etab}",
                "own": True,
                "shared": [],
                "st": [],
            }
        by_insee = commune_sectors(table)
        used = set()
        for entry in entries:
            if entry["d"] != table.dept:
                continue
            kinds = by_insee.get(entry["insee"])
            if kinds is None:
                logger.warning(f"{table.dept}: {entry['name']} ({entry['insee']}) in no sector")
                continue
            used.add(entry["insee"])
            (key, page), (child_key, child_page) = table.source(kinds["G"]), table.source(kinds["I"])
            if child_key != key:
                raise ValueError(f"{table.dept}: {entry['name']} cites {key} and {child_key}")
            entry["g"] = key
            entry["parts"].append(
                {
                    "label": entry["name"],
                    "part": "",
                    "a": kinds["G"],
                    "c": kinds["I"],
                    "page": page,
                    "pc": child_page,
                }
            )
        unused = sorted(set(by_insee) - used)
        if unused:
            raise ValueError(f"{table.dept}: INSEE codes unknown to geo.api: {unused}")
        added |= set(table.sectors)
    return added
