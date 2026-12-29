"""
The official documents listing the sector of each commune, read into the
`doc` of commune_checks.cross_check (INSEE -> kind -> [(sector code,
page or id)]): the Hauts-de-France arrêté (arrete_doc), the lists copied
by hand into data/commune-checks.csv (transcribed_docs) and the commune
search tools of hospitals (COMMUNE_TOOLS, tool_doc), whose fetch scripts
write their tables with write_tool_table.

A row of data/commune-checks.csv lists the communes as printed ("St Avé"),
"Theix=Theix-Noyalo" for a name the department no longer has (the left
label is the one on the page). A document giving a sector to its whole
department lists no commune: the row's communes are the single item
"<phrase of the page>=*" ("sur tout le département du Cantal=*" for
15I01), standing for every commune of the code's department, but those
of an exception the phrase states, listed as "!<name>" items. A document
listing the communes of a hospital, not of its sectors, gives them all in
the code: "34G01+34G02+...+34G07" (HOSPITAL_SEP). A hospital of a single
sector ends with the separator, "61G03+": a document giving no code proves
the hospital, not the sector.

Written with Claude Code.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from communes import normalize_name
from departments import sector_dept
from paths import COMMUNE_CHECKS_FILE, COMMUNE_TOOL_TABLES_FILE, COMMUNE_TOOLS_DIR, commune_tool_file
from pdf_sources import read_sources
from street_tables import write_table

# The commune of a data/commune-checks.csv item "<phrase>=*": every commune
# of the code's department.
WHOLE_DEPT = "*"
# Prefix of a commune a whole department row leaves out, the page saying
# "sauf le canton de Pertuis": "!Ansouis". Derived from the exception, not
# printed, it only withdraws checks, never adds one.
EXCLUDED = "!"
# Separator of the department of a commune outside the code's department,
# a sector serving communes over the border: "56:Allaire" for 35G11.
DEPT_SEP = ":"
# Separator of the sectors of a data/commune-checks.csv row listing the
# communes of a hospital, not of one of its sectors: "34G01+34G02+34G03".
HOSPITAL_SEP = "+"


def code_sectors(code: str) -> list[str]:
    """
    The sectors of a data/commune-checks.csv code: one, or those of a
    hospital (HOSPITAL_SEP), a trailing separator marking a hospital of a
    single sector.

    >>> code_sectors("56G04"), code_sectors("34G09+34G10"), code_sectors("61G03+")
    (['56G04'], ['34G09', '34G10'], ['61G03'])
    """
    return [c for c in code.split(HOSPITAL_SEP) if c]

def read_commune_tools(directory: Path = COMMUNE_TOOLS_DIR, tables: Path = COMMUNE_TOOL_TABLES_FILE) -> dict[str, dict]:
    """
    The commune search tools of hospitals, from the JSON files of
    `directory` (data/commune-tools/<department>.json, multi.json for the
    tools of several departments; a key in one file only, as for
    pdf_sources.read_sources, which reads them).

    Each tool is downloaded by its fetch script into a table of the answers
    (columns id, commune, age, cmp: the tool's commune id and label, "a" or
    "c", its CMPs separated by " / "), whose "file" is the name of
    paths.commune_tool_file ("pp33" for data/communes-pp33.csv, the Path the
    loader puts back). "cmps" gives the sector of each CMP (None for a CMP
    of several sectors, a dict by age for a hospital named as the CMP of
    both ages), "renames" the labels naming no commune of today (keyed with
    the postcode when the bare name is a commune elsewhere, None for one
    that left the departments), "depts" the departments of its communes and
    "partial" whether it covers only part of them, "decisive" whether it
    alone moves a commune off the sector of an older reference (true, or
    the departments where it does: pdf_sources, commune_follow).
    The edition is the date
    of the tool's page. A "coded" tool (an ARS GIS layer,
    fetch_ars_communes.py, whose "layer" names the INSEE, name and sector
    fields and "age" its age) gives sector codes as its CMPs, so "cmps"
    holds only the codes to merge or renumber. A layer of sector polygons
    ("polygons") names only its sector field, each commune taking the zone
    holding most of its area; "by_dept" suffixes the zone with the commune's
    department ("AIN (01)"), for zones crossing a border.

    "note" holds the remarks on the entry ("cmps, CMP Bazas: ..." for one
    of its items), for the people and agents editing the files. "include"
    names, for a field, a table of `tables` (data/commune-tool-tables.json)
    that several tools share, merged before the entry's own items:
    ``"include": {"renames": "occitanie-renames"}``.
    """
    shared = json.loads(tables.read_text(encoding="utf-8"))
    tools = read_sources(directory)[0]
    for tool in tools.values():
        for field, name in tool.pop("include", {}).items():
            tool[field] = shared[name]["table"] | tool.get(field, {})
        tool["file"] = commune_tool_file(tool["file"])
    return tools


COMMUNE_TOOLS: dict[str, dict] = read_commune_tools()


@dataclass
class CheckRow:
    """
    One row of data/commune-checks.csv: the communes a document lists for a
    sector on one of its pages.

    Attributes
    ----------
    source : str
        PDF_SOURCES key, e.g. "epsm56-pole-saint-ave".
    page : int
        Physical page of the PDF (1-based), 0 for a web page.
    code : str
        Sector code as the document gives it, e.g. "56G04", or the sectors
        of a hospital joined by HOSPITAL_SEP, "34G09+34G10".
    communes : list[str]
        Names as printed, e.g. ["Elven", "Saint-Avé"]. A name the
        department no longer has (a former commune, a misprint) is followed
        by the commune it stands for: "Theix=Theix-Noyalo". A single item
        "<phrase>=*" (WHOLE_DEPT) stands for every commune of the code's
        department, the phrase of the page saying so: "sur tout le
        département du Cantal=*". Items "!<name>" after it leave out the
        communes of an exception the phrase states ("!Ansouis"). A commune
        of another department than the code's is prefixed with its own
        (DEPT_SEP): "56:Allaire" for 35G11, "56:Elvin=Elven".
    """

    source: str
    page: int
    code: str
    communes: list[str]


def read_check_rows(path: Path = COMMUNE_CHECKS_FILE) -> list[CheckRow]:
    """
    The rows of data/commune-checks.csv (columns source, page, code and
    communes, the names separated by "; ", page 0 for a web page).
    """
    with path.open(encoding="utf-8", newline="") as f:
        return [CheckRow(r["source"], int(r["page"]), r["code"], r["communes"].split("; ")) for r in csv.DictReader(f)]


def place(d: str, name: str) -> tuple[str, str]:
    """
    The department and name of a commune item of a row whose code is of
    department `d`, another department prefixing it (DEPT_SEP).

    >>> place("35", "Redon"), place("35", "56:Allaire")
    (('35', 'Redon'), ('56', 'Allaire'))
    """
    dept, sep, rest = name.partition(DEPT_SEP)
    return (dept, rest) if sep else (d, name)


def transcribed_docs(rows: list[CheckRow], entries: list[dict]) -> dict[str, dict[str, dict[str, list[tuple[str, int]]]]]:
    """
    The rows of each document, as the `doc` of commune_checks.cross_check.

    A name is looked up among the communes of the sector's department
    (commune_finder), "<phrase>=*" stands for all of them but the "!<name>"
    items.

    Examples
    --------
    >>> entries = [{"insee": "56206", "name": "Saint-Avé", "d": "56", "alias": []},
    ...            {"insee": "56053", "name": "Elven", "d": "56", "alias": []}]
    >>> transcribed_docs([CheckRow("k", 3, "56G04", ["St Avé", "Elvin=Elven"]),
    ...                   CheckRow("k", 4, "56I02", ["Elven"])], entries)
    {'k': {'56206': {'a': [('56G04', 3)]}, '56053': {'a': [('56G04', 3)], 'c': [('56I02', 4)]}}}
    >>> transcribed_docs([CheckRow("k", 0, "56I01", ["tout le Morbihan=*"])], entries)
    {'k': {'56206': {'c': [('56I01', 0)]}, '56053': {'c': [('56I01', 0)]}}}
    >>> transcribed_docs([CheckRow("k", 0, "56I01", ["tout le Morbihan sauf Elven=*", "!Elven"])], entries)
    {'k': {'56206': {'c': [('56I01', 0)]}}}
    >>> transcribed_docs([CheckRow("k", 5, "56G01+56G02", ["Elven"])], entries)
    {'k': {'56053': {'a': [('56G01+56G02', 5)]}}}
    >>> transcribed_docs([CheckRow("k", 6, "35G11+", ["56:Elvin=Elven"])], entries)
    {'k': {'56053': {'a': [('35G11+', 6)]}}}

    Parameters
    ----------
    rows : list[CheckRow]
        read_check_rows.
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries).

    Returns
    -------
    dict[str, dict[str, dict[str, list[tuple[str, int]]]]]
        PDF_SOURCES key -> INSEE -> kind -> [(sector code, page)].

    Raises
    ------
    ValueError
        A name matching no commune, or several, of the department, a whole
        department item next to other names, an excluded name outside a
        whole department row, or hospital sectors of
        different departments or kinds.
    """
    find = commune_finder(entries)
    by_dept: dict[str, list[str]] = {}
    for e in entries:
        by_dept.setdefault(e["d"], []).append(e["insee"])
    out: dict[str, dict[str, dict[str, list[tuple[str, int]]]]] = {}
    for r in rows:
        sectors = code_sectors(r.code)
        kind = "a" if sectors[0][-3] == "G" else "c"
        d = sector_dept(r.code)
        if len({(sector_dept(c), c[-3]) for c in sectors}) > 1:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: sectors of different departments or kinds")
        targets = [(dept, name.rpartition("=")[2]) for dept, name in (place(d, n) for n in r.communes if not n.startswith(EXCLUDED))]
        if (d, WHOLE_DEPT) in targets and len(targets) > 1:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: '=*' must be the only item of its row")
        left_out = [name[len(EXCLUDED):] for name in r.communes if name.startswith(EXCLUDED)]
        if left_out and targets != [(d, WHOLE_DEPT)]:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: '{EXCLUDED}' items only follow '=*'")
        try:
            excluded = {find(*place(d, name)) for name in left_out}
        except ValueError as e:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: {e}") from None
        for dept, target in targets:
            try:
                insees = by_dept.get(d, []) if target == WHOLE_DEPT else [find(dept, target)]
            except ValueError as e:
                raise ValueError(f"{r.source} p.{r.page} {r.code}: {e}") from None
            for insee in (i for i in insees if i not in excluded):
                out.setdefault(r.source, {}).setdefault(insee, {}).setdefault(kind, []).append((r.code, r.page))
    return out


def write_tool_table(tool: dict, rows: list[dict[str, str]]) -> None:
    """
    Write the answers of a commune search tool (rows id, commune, age, cmp)
    into its file, sorted, and log the sha256 to put in its entry of
    data/commune-tools/. Shared by the fetch_*_communes.py scripts.
    """
    rows = sorted(rows, key=lambda r: (r["commune"], len(r["id"]), r["id"], r["age"]))
    sha = write_table(tool["file"], rows)
    logger.info(f"wrote {tool['file']} ({len(rows)} rows): now update its data/commune-tools/ edition and sha256 {sha!r}")


def commune_finder(entries: list[dict]) -> Callable[[str, str], str]:
    """
    A function giving the INSEE code of a commune name in a department, by
    its normalized name or an alias (a former commune of a commune nouvelle,
    which the documents often still print).

    Examples
    --------
    >>> find = commune_finder([{"insee": "56206", "name": "Saint-Avé", "d": "56", "alias": ["Ancien"]}])
    >>> find("56", "St Avé"), find("56", "ancien")
    ('56206', '56206')
    >>> find("29", "St Avé")
    Traceback (most recent call last):
    ValueError: 'St Avé' matches no commune in 29

    Parameters
    ----------
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries).

    Returns
    -------
    Callable[[str, str], str]
        (department, name) -> INSEE, raising ValueError for a name matching
        no commune of the department, or several.
    """
    index: dict[tuple[str, str], set[str]] = {}
    for e in entries:
        for name in [e["name"], *e.get("alias", [])]:
            index.setdefault((e["d"], normalize_name(name)), set()).add(e["insee"])

    def find(d: str, name: str) -> str:
        found = index.get((d, normalize_name(name)), set())
        if len(found) != 1:
            raise ValueError(f"{name!r} matches {sorted(found) or 'no commune'} in {d}")
        return next(iter(found))

    return find


def label_place(label: str, depts: list[str]) -> tuple[str, str]:
    """
    The department and name of a commune label of a search tool, the
    department given by its postcodes ("NANTES (44200) (44120)": a commune
    served for some postcodes, "RODEZ 12000") or, without any, the only one
    of the tool.

    >>> label_place("NANTES (44200) (44120)", ["44"]), label_place("RODEZ 12000", ["07", "12"]), label_place("BAHO", ["66"])
    (('44', 'NANTES'), ('12', 'RODEZ'), ('66', 'BAHO'))
    >>> label_place("LYON 69001", ["07", "12"])
    Traceback (most recent call last):
    ValueError: 'LYON 69001' is not of the departments ['07', '12']
    """
    m = re.search(r"(\s*\(?\d{5}\)?)+$", label)
    if m:
        found, name = {c[:2] for c in re.findall(r"\d{5}", m.group(0))}, label[: m.start()]
    else:
        found, name = set(depts) if len(depts) == 1 else set(), label
    if len(found) != 1 or not found <= set(depts):
        raise ValueError(f"{label!r} is not of the departments {depts}")
    return found.pop(), name


def age_code(code: str | dict | None, age: str) -> str | None:
    """
    The sector of a COMMUNE_TOOLS "cmps" value for an age ("a" or "c").

    >>> age_code("33G17", "a"), age_code({"a": None, "c": "44I04"}, "c"), age_code({"c": "44I04"}, "a")
    ('33G17', '44I04', None)
    """
    return code.get(age) if isinstance(code, dict) else code


def tool_doc(rows: list[dict[str, str]], entries: list[dict], tool: dict) -> dict[str, dict[str, list[tuple[str, str]]]]:
    """
    The sectors of each commune of a search tool, as the `doc` of
    commune_checks.cross_check.

    A commune of several ids (Bordeaux, one per postcode) gets the sectors
    of all; a CMP serving several sectors (None in "cmps", e.g. "CMP
    Libourne" for 33G16 and 33G17) leaves the age of its communes out. A
    CMP named for both ages (a hospital) maps each age through a dict.

    Examples
    --------
    >>> entries = [{"insee": "33001", "name": "Abzac", "d": "33"}, {"insee": "33063", "name": "Bordeaux", "d": "33"}]
    >>> rows = [{"id": "896", "commune": "Abzac (33230)", "age": "a", "cmp": "CMP Coutras"},
    ...         {"id": "896", "commune": "Abzac (33230)", "age": "c", "cmp": "CMPEA X / CMP Libourne"},
    ...         {"id": "2569", "commune": "Bordeaux (33000)", "age": "a", "cmp": "CMP Bordeaux centre"},
    ...         {"id": "2247", "commune": "Bordeaux (33300)", "age": "a", "cmp": "CMP Bordeaux nord"}]
    >>> cmps = {"CMP Coutras": "33G17", "CMPEA X": "33I07", "CMP Libourne": None, "CMP Bordeaux centre": "33G09", "CMP Bordeaux nord": "33G08"}
    >>> tool_doc(rows, entries, {"depts": ["33"], "cmps": cmps, "renames": {}})
    {'33001': {'a': [('33G17', '896')]}, '33063': {'a': [('33G09', '2569'), ('33G08', '2247')]}}
    >>> cmps["CMP Libourne"] = {"a": None, "c": "33I08"}
    >>> tool_doc(rows[1:2], entries, {"depts": ["33"], "cmps": cmps, "renames": {}})
    {'33001': {'c': [('33I07', '896'), ('33I08', '896')]}}

    A rename keyed by the whole label applies to that postcode only, for a
    former commune whose name is a commune elsewhere (Chazelles 63260, now
    Aubiat, besides Chazelles 43300):

    >>> entries = [{"insee": "63014", "name": "Aubiat", "d": "63"}]
    >>> rows = [{"id": "18144", "commune": "CHAZELLES 63260", "age": "c", "cmp": "CMP Riom"}]
    >>> tool_doc(rows, entries, {"depts": ["63"], "cmps": {"CMP Riom": "63I02"}, "renames": {"CHAZELLES 63260": "Aubiat"}})
    {'63014': {'c': [('63I02', '18144')]}}

    A rename to None drops a former commune that left the departments
    (Gernicourt 02344, in the Marne since 2017):

    >>> tool_doc(rows, entries, {"depts": ["63"], "cmps": {"CMP Riom": "63I02"}, "renames": {"CHAZELLES": None}})
    {}

    A "coded" tool names sectors, not CMPs: "cmps" then maps only the codes
    to merge (sectors the hospital no longer splits by commune):

    >>> entries = [{"insee": "47132", "name": "Lalandusse", "d": "47"}]
    >>> rows = [{"id": "47132", "commune": "Lalandusse (47132)", "age": "a", "cmp": "47G04"}]
    >>> tool_doc(rows, entries, {"depts": ["47"], "cmps": {}, "renames": {}, "coded": True})
    {'47132': {'a': [('47G04', '47132')]}}
    >>> tool_doc(rows, entries, {"depts": ["47"], "cmps": {"47G04": "47G01+47G04"}, "renames": {}, "coded": True})
    {'47132': {'a': [('47G01+47G04', '47132')]}}

    Parameters
    ----------
    rows : list[dict[str, str]]
        street_tables.read_table of the tool's file.
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries).
    tool : dict
        A COMMUNE_TOOLS value ("depts", "cmps", "renames": label, with or
        without its postcode, -> commune name, for labels naming no commune
        of today).

    Returns
    -------
    dict[str, dict[str, list[tuple[str, str]]]]
        INSEE -> kind -> [(sector code, commune id of the tool)].

    Raises
    ------
    ValueError
        A CMP missing from "cmps" (a new download to review) or whose sector
        is not of the row's age, or a commune label matching no commune of
        the department, or several.
    """
    find = commune_finder(entries)
    out: dict[str, dict[str, list[tuple[str, str]]]] = {}
    for r in rows:
        where = f"commune {r['id']} {r['commune']!r}"
        names = r["cmp"].split(" / ")
        cmps = {n: n for n in names} | tool["cmps"] if tool.get("coded") else tool["cmps"]
        unknown = [n for n in names if n not in cmps]
        if unknown:
            raise ValueError(f"{where}: CMP {unknown} missing from its COMMUNE_TOOLS cmps")
        codes = [age_code(cmps[n], r["age"]) for n in names]
        if None in codes:
            continue
        if any((c[2] == "G") != (r["age"] == "a") for c in codes):
            raise ValueError(f"{where}: {codes} are not of age {r['age']!r}")
        dept, label = label_place(r["commune"], tool["depts"])
        place = tool["renames"].get(r["commune"], tool["renames"].get(label, label))
        if place is None:
            continue
        insee = find(dept, place)
        out.setdefault(insee, {}).setdefault(r["age"], []).extend((c, r["id"]) for c in codes)
    return out


def arrete_doc(rows: list, renamed: dict[str, str]) -> dict[str, dict[str, list[tuple[str, int]]]]:
    """
    The sectors of each commune of the Hauts-de-France arrêté.

    Examples
    --------
    >>> from hdf_parser import ArreteRow
    >>> rows = [ArreteRow("59350", "Lille", "59G20", "EPSM", 25), ArreteRow("59350", "Lille", "59G21", "EPSM", 25),
    ...         ArreteRow("60054", "Les Hauts Talican", "60I01", "CHI", 90)]
    >>> arrete_doc(rows, {"60694": "60054"})
    {'59350': {'a': [('59G20', 25), ('59G21', 25)]}, '60054': {'c': [('60I01', 90)]}, '60694': {'c': [('60I01', 90)]}}

    Parameters
    ----------
    rows : list[hdf_parser.ArreteRow]
        hdf_parser.parse_arrete for the departments to check.
    renamed : dict[str, str]
        hdf_parser.ARRETE_INSEE: official INSEE -> the one the arrêté
        prints, whose rows count for both.

    Returns
    -------
    dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind ("a" or "c") -> [(sector code, page)].
    """
    out: dict[str, dict[str, list[tuple[str, int]]]] = {}
    for r in rows:
        kind = "a" if r.code[2] == "G" else "c"
        out.setdefault(r.insee, {}).setdefault(kind, []).append((r.code, r.page))
    for official, printed in renamed.items():
        if printed in out:
            out[official] = out[printed]
    return out
