"""
Cross-check of the ANAP and Psycom guide communes against official documents
("chk").

The communes of most departments come from the ANAP map alone (anap_parser),
an export nobody else checks; those of Île-de-France from the Psycom guide
of their department, a few years old. Some official documents list the sector of
each commune too, without being complete or recent enough to replace the map
(the Hauts-de-France arrêté in the Nord, Pas-de-Calais and Somme, see
hdf_parser.CMP_ONLY_DEPTS; the hospital leaflets and pages whose lists are
copied by hand into data/commune-checks.csv, each covering a few sectors
only). A document that numbers its sectors its own way (CH Daumézon's
"44G06" for the map's 44G07, EPSM Finistère Sud's "G89") is left out of
the CSV: every commune would disagree. This module compares them with the map, kind by
kind (adult "a", child "c"), and overrides it only when the documents
agree against it (follow_documents):

- same sectors: the commune entry gets a confirmation, ``"chk": [["a",
  "hdf-arrete", 25], ["c", "hdf-arrete", 61]]`` (kind, key of "guides",
  page), shown by the app next to the map link and counted by coverage.py;
- the map gives a sector the document does not: a "mismatch" issue
  (issues.py), one per department, kind and pair of sector sets, e.g. one
  issue for Dechy, Roucourt, Sin-le-Noble and Waziers, in 59G27 for one
  source and 59G28 for the other;
- one of them splits the commune into more sectors than the other gives
  (the arrêté for the child sectors of Valenciennes, the map for the adult
  ones of Cambrai, which the arrêté lists under one): more precise, neither
  confirmed nor in disagreement, as in issues.anap_mismatches;
- at least two documents (keys of "guides") give the same other sector at
  sector level, none gives the map's or a third one, the commune is in one
  part and the sector has a CMP: the commune takes that sector, the
  documents confirm it, and one "mismatch" issue per old and new sector
  says so (follow_issues; 112 child sectors of the Calvados re-zoned by
  the EPSM Caen in 2019, for instance).

A row of data/commune-checks.csv lists the communes as printed ("St Avé"),
"Theix=Theix-Noyalo" for a name the department no longer has (the left
label is the one on the page). A document giving a sector to its whole
department lists no commune: the row's communes are the single item
"<phrase of the page>=*" ("sur tout le département du Cantal=*" for
15I01), standing for every commune of the code's department, but those
of an exception the phrase states, listed as "!<name>" items. A document
listing the communes of a hospital, not of its sectors, gives them all in
the code: "34G01+34G02+...+34G07" (HOSPITAL_SEP). A commune whose map
sector is one of them gets a weaker check, ``["a", key, page, "h"]``
(llm_pages.HOSPITAL_CHECK), never counted as a confirmation; one whose map
sector is none of them is a mismatch. The hospital rows of a commune count
only when its sector rows in the same document neither confirm nor
contradict the map (none, or one sector of a commune the map splits). A
hospital of a single sector ends
with the separator, "61G03+": a document giving no code proves the
hospital, not the sector.

The reference of a commune (the "map" above) is the ANAP map or the Psycom
guide of its department ("78" for Ablis), whatever its parts cite. A commune
with a part from another source (the Lille streets, the arrêté of the Aisne)
is skipped: that source is already better than the map. A commune absent
from the map, given its sectors by these documents (fill_absent), is
confirmed by each of them.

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

from anap_parser import RENUMBERED, current_insee
from communes import normalize_name
from coverage import has_cmp
from departments import sector_dept
from dom_tables import TABLES as DOM_TABLES
from issues import base_codes, make_issue, mismatch_text, quoted
from llm_pages import HOSPITAL_CHECK, KIND_LABELS, is_sector_check, source_name
from paths import COMMUNE_CHECKS_FILE, COMMUNE_TOOL_TABLES_FILE, COMMUNE_TOOLS_DIR, commune_tool_file
from pdf_sources import read_sources
from street_tables import write_table
# How many commune names a grouped issue spells out before "et N autres".
SHOWN = 5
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
    "partial" whether it covers only part of them. The edition is the date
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


def spell_names(names: list[str]) -> str:
    """The communes of a grouped issue: the first SHOWN names, then "et N
    autres"; a single leftover name is spelled out rather than "et 1 autres":
    "A, B et C"."""
    if len(names) <= SHOWN + 1:
        return " et ".join(filter(None, [", ".join(names[:-1]), names[-1]]))
    return ", ".join(names[:SHOWN]) + f" et {len(names) - SHOWN} autres"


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
    The rows of each document, as the `doc` of cross_check.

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
    cross_check.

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


def retained_text(*, who: str, label: str, old: str, new: str, sources: list[dict], why: str = "") -> str:
    """
    Text of a "mismatch" issue for communes whose map sector gives way to
    the one of the official documents (renumber_issues, follow_issues).

    Examples
    --------
    >>> retained_text(who="Berck", label="enfant", old="62I02", new="62I08", sources=[{"name": "A"}, {"name": "B"}])[:80]
    'Pour Berck, la carte ANAP donne le secteur enfant 62I02, mais « A » et « B » don'

    Parameters
    ----------
    who : str
        The communes, spell_names.
    label : str
        "adulte" or "enfant" (KIND_LABELS).
    old, new : str
        The map's sector and the one retained.
    sources : list[dict]
        Entries of "guides" of the documents giving `new`.
    why : str
        Said after the new sector, e.g. ", secteur absent de la carte".

    Returns
    -------
    str
        The French text.
    """
    names = spell_names([quoted(source_name(g)) for g in sources])
    return (
        f"Pour {who}, la carte ANAP donne le secteur {label} {old}, mais {names} donnent {new}{why} : "
        "c'est celui retenu ici, avec ses CMP. En cas de doute, appelez le CMP indiqué, il vous orientera."
    )


def renumber_issues(
    *, moved: list, doc: dict[str, dict[str, list[tuple[str, int]]]], keys: list[str], sectors: dict[str, dict], guides: dict[str, dict], names: dict[str, str],
    moves: dict[str, list[tuple[str, str]]],
) -> list[dict]:
    """
    One "mismatch" issue per child sector of anap_parser.RENUMBERED: the
    communes the official documents move out of the map's sector.

    Examples
    --------
    >>> from anap_parser import AnapRow
    >>> guides = {"arr": {"name": "Arrêté"}, "ann": {"name": "Annuaire"}}
    >>> [i] = renumber_issues(moved=[AnapRow("62108", "BERCK", "62G01", "62I02", "x", "y")],
    ...     doc={"62108": {"c": [("62I08", 133)]}}, keys=["arr", "ann"], sectors={"62I08": {"page": 43}}, guides=guides,
    ...     names={"62108": "Berck"}, moves={})
    >>> i["codes"], i["src"][:2], i["text"][:62]
    (['62I02', '62I08'], [['arr', 133, 'Secteur enfant'], ['ann', 43, 'Secteur enfant']], 'Pour Berck, la carte ANAP donne le secteur enfant 62I02, mais ')

    Parameters
    ----------
    moved : list[anap_parser.AnapRow]
        The rows anap_parser.renumber_rows moved, before the move.
    doc : dict[str, dict[str, list[tuple[str, int]]]]
        arrete_doc of the official document that moved them.
    keys : list[str]
        Keys in "guides" of that document, then of the one with the CMPs of
        the new sector, e.g. ["hdf-arrete", "f2rsm-cmp"].
    sectors : dict[str, dict]
        Sector entries, for the page of the new sector in the second one.
    guides : dict[str, dict]
        Sources of the data file.
    names : dict[str, str]
        INSEE -> official commune name, e.g. {"62318": "Étaples"}.
    moves : dict[str, list[tuple[str, str]]]
        anap_parser.read_moves: the rows of merged communes count for the
        current one (Huby-Saint-Leu, 62461, for Hesdin-la-Forêt, 62447).

    Returns
    -------
    list[dict]
        The issues, e.g. for 257 communes of the Pas-de-Calais coast.
    """
    by_move: dict[tuple[str, str], list] = {}
    for r in moved:
        new = RENUMBERED[r.child][0]
        by_move.setdefault((r.child, new), []).append(r)
    current = current_insee(moves)
    out = []
    for (old, new), rows in sorted(by_move.items()):
        first = rows[0]
        insee = list(dict.fromkeys(current.get(r.insee, r.insee) for r in rows))
        out.append(
            make_issue(
                kind="mismatch",
                d=sector_dept(new),
                insee=insee,
                codes=[old, new],
                text=retained_text(
                    who=spell_names([names[i] for i in insee]),
                    label=KIND_LABELS["c"],
                    old=old,
                    new=new,
                    sources=[guides[k] for k in keys],
                    why=", secteur absent de la carte",
                ),
                src=[
                    [keys[0], (doc.get(first.insee) or doc[insee[0]])["c"][0][1], "Secteur enfant"],
                    [keys[1], sectors[new]["page"], "Secteur enfant"],
                    ["anap", insee[0], "Carte ANAP"],
                ],
            )
        )
    return out


def reference(entry: dict) -> str | None:
    """
    Key in "guides" of the source a commune entry is checked against: the
    ANAP map, the Psycom guide of its department (parts without "g"), or
    the document of an overseas department (dom_tables.py).

    Examples
    --------
    >>> reference({"d": "62", "g": "anap", "parts": [{"a": "62G01"}]})
    'anap'
    >>> reference({"d": "78", "parts": [{"a": "78G16", "page": 103}]})
    '78'
    >>> reference({"d": "02", "parts": [{"a": "02G01", "g": "hdf-arrete"}]}) is None
    True
    >>> reference({"d": "974", "g": "ars-reunion-prs", "parts": [{"a": "99G04"}]})
    'ars-reunion-prs'

    Parameters
    ----------
    entry : dict
        Commune entry, see cross_check.

    Returns
    -------
    str | None
        "anap", the department, the overseas document, or None when a part cites another source
        (or the entry has no part): the commune is not checked.
    """
    refs = {p.get("g") or entry.get("g") or entry["d"] for p in entry["parts"]}
    own = {"anap", entry["d"], *(t.key for t in DOM_TABLES if t.dept == entry["d"])}
    return next(iter(refs)) if len(refs) == 1 and refs <= own else None


def cross_check(
    *,
    entries: list[dict],
    key: str,
    doc: dict[str, dict[str, list[tuple[str, int]]]],
    guides: dict[str, dict],
    partial: bool = False,
) -> list[dict]:
    """
    Confirm the communes a document agrees with, report the others.

    The confirmations go to the entries ("chk", see the module docstring).

    Examples
    --------
    >>> guides = {"hdf-arrete": {"title": "Arrêté", "edition": "2023"}, "anap": {"title": "Carte ANAP"}}
    >>> part = lambda a, c: {"label": "X", "part": "", "a": a, "c": c, "page": "x"}
    >>> entries = [
    ...     {"insee": "62001", "name": "Berck", "d": "62", "g": "anap", "parts": [part("62G01", "62I02")]},
    ...     {"insee": "62002", "name": "Rang", "d": "62", "g": "anap", "parts": [part("62G01", "62I02")]},
    ...     {"insee": "62003", "name": "Arras", "d": "62", "g": "anap", "parts": [part("62G02", "62I07")]}]
    >>> doc = {i: {"a": [(a, 3)], "c": [(c, 9)]} for i, a, c in
    ...        [("62001", "62G01", "62I08"), ("62002", "62G01", "62I08"), ("62003", "62G02", "62I07")]}
    >>> [i["insee"] for i in cross_check(entries=entries, key="hdf-arrete", doc=doc, guides=guides)]
    [['62001', '62002']]
    >>> [e.get("chk") for e in entries]
    [[['a', 'hdf-arrete', 3]], [['a', 'hdf-arrete', 3]], [['a', 'hdf-arrete', 3], ['c', 'hdf-arrete', 9]]]

    A hospital-level row (HOSPITAL_SEP) checks the commune weakly when the
    map's sector is one of the hospital's, and disagrees when it is none:

    >>> hosp = {"62001": {"a": [("62G01+62G03", 4)]}, "62003": {"a": [("62G01+62G03", 4)]}}
    >>> [i["text"][:113] for i in cross_check(entries=entries[::2], key="hdf-arrete", doc=hosp, guides=guides)]
    ["Pour Arras, les sources ne donnent pas le même secteur adulte : un des secteurs de l'établissement (62G01, 62G03)"]
    >>> entries[0]["chk"]
    [['a', 'hdf-arrete', 3], ['a', 'hdf-arrete', 4, 'h']]

    A sector-level row inside the map's sectors (Douai, 59G28 on the page,
    59G27 and 59G28 on the map) gives no verdict: the hospital row decides.

    >>> douai = [{"insee": "59178", "name": "Douai", "d": "59", "g": "anap", "parts": [part("59G27", ""), part("59G28", "")]}]
    >>> cross_check(entries=douai, key="hdf-arrete", doc={"59178": {"a": [("59G28", 0), ("59G27+59G28", 0)]}}, guides=guides)
    []
    >>> douai[0]["chk"]
    [['a', 'hdf-arrete', 0, 'h']]

    An overseas department has a three-digit code:

    >>> reunion = [{"insee": "97411", "name": "Saint-Denis", "d": "974", "g": "anap", "parts": [part("99G01", "99I01")]}]
    >>> cross_check(entries=reunion, key="hdf-arrete", doc={"97411": {"a": [("99G01", 67)]}}, guides=guides), reunion[0]["chk"]
    ([], [['a', 'hdf-arrete', 67]])

    Parameters
    ----------
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries); only those of the
        ANAP map or of a Psycom guide (reference), in the document's
        departments, are checked.
    key : str
        Key of the document in `guides`, e.g. "hdf-arrete".
    doc : dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind -> [(sector code, page)], e.g. arrete_doc; a code of
        several sectors joined by HOSPITAL_SEP is a hospital-level row,
        used when the kind has no sector-level one or when those neither
        agree nor disagree with the map.
    guides : dict[str, dict]
        Sources of the data file, for the names in the texts.
    partial : bool
        The document lists some sectors of its departments only (a hospital
        leaflet): the communes it leaves out are not worth a warning.

    Returns
    -------
    list[dict]
        "mismatch" issues, one per (department, kind, document sectors, map
        sectors), communes in entry order.
    """
    # By the entries, not the INSEE prefix: "97411" is of the "974".
    depts = {e["d"] for e in entries if e["insee"] in doc}
    groups: dict[tuple, list[tuple[dict, int]]] = {}
    checked = confirmed = hospital_level = 0
    for e in entries:
        if e["d"] not in depts or reference(e) is None:
            continue
        rows = doc.get(e["insee"])
        if rows is None:
            if not partial:
                logger.warning(f"{key}: no row for {e['name']} ({e['insee']})")
            continue
        checked += 1
        chk = []
        for kind in KIND_LABELS:
            if not rows.get(kind):
                continue
            # The sector-level rows, else those of the hospital (one of its
            # sectors only is known): a map sector among them is a weaker
            # check, a commune split with another hospital's sector (an
            # overlap) neither. The hospital rows also decide when the
            # sector rows give no verdict, one set of sectors inside the
            # other: Douai, under 59G28 alone on the CH Douai page, split
            # 59G27/59G28 by the map, is in the hospital's 59G27+59G28.
            map_codes = base_codes([p[kind] for p in e["parts"] if p[kind]])
            sector_rows = [(c, pg) for c, pg in rows[kind] if HOSPITAL_SEP not in c]
            hospital_rows = [(c, pg) for c, pg in rows[kind] if HOSPITAL_SEP in c]
            for hospital, used in ((False, sector_rows), (True, hospital_rows)):
                if not used:
                    continue
                doc_codes = base_codes([c for code, _ in used for c in code_sectors(code)])
                page = used[0][1]
                if hospital:
                    agree, disagree = bool(map_codes) and map_codes <= doc_codes, bool(map_codes) and not map_codes & doc_codes
                else:
                    agree, disagree = map_codes == doc_codes, not (map_codes <= doc_codes or doc_codes <= map_codes)
                if agree or disagree:
                    break
            if agree:
                chk.append([kind, key, page, HOSPITAL_CHECK] if hospital else [kind, key, page])
            elif disagree:
                groups.setdefault((e["d"], kind, tuple(sorted(doc_codes)), tuple(sorted(map_codes)), hospital), []).append((e, page))
        if chk:
            e.setdefault("chk", []).extend(chk)
            confirmed += sum(map(is_sector_check, chk)) == sum(1 for kind in KIND_LABELS if rows.get(kind))
            hospital_level += not all(map(is_sector_check, chk))
    logger.info(f"{key}: {confirmed} of {checked} communes confirmed, {hospital_level} at hospital level, {len(groups)} disagreements")
    out = []
    for (d, kind, doc_codes, map_codes, hospital), found in groups.items():
        who = spell_names([e["name"] for e, _ in found])
        first, page = found[0]
        ref = reference(first)
        if ref == "anap":
            ref_name, ref_src = "la carte ANAP", ["anap", first["parts"][0]["page"], "Carte ANAP"]
        else:
            part = first["parts"][0]
            ref_name = quoted(source_name(guides[ref]))
            ref_src = [ref, part["page"] if kind == "a" else part.get("pc", part["page"]), f"Secteur {KIND_LABELS[kind]}"]
        out.append(
            make_issue(
                kind="mismatch",
                d=d,
                insee=[e["insee"] for e, _ in found],
                codes=sorted({*doc_codes, *map_codes}),
                text=mismatch_text(
                    who=who,
                    label=KIND_LABELS[kind],
                    mine=set(doc_codes),
                    source=guides[key],
                    theirs=set(map_codes),
                    theirs_name=ref_name,
                    hospital=hospital,
                ),
                src=[[key, page, f"Secteur {KIND_LABELS[kind]}"], ref_src],
            )
        )
    return out


def fill_absent(*, entries: list[dict], docs: dict[str, dict[str, dict[str, list[tuple[str, int]]]]], codes: set[str]) -> list[str]:
    """
    Give the communes absent from the map and the guides (no part, no
    street) the sectors of the official documents, when they all agree.

    About forty communes have no ANAP row (data/anap-zones.csv), e.g.
    Verquigneul (62847), which the Hauts-de-France arrêté puts in 62G12
    (page 65) and 62I04 (page 142). The part cites the first document giving
    both ages ("g", like an Oise commune of the arrêté), else the first
    giving the adult sector ("g", "page") and the first giving the child one
    ("gc", "pc"), e.g. Arcey (21018), on one PTSM 21 page as 21G04 and on
    another as 21I02. A commune whose documents give one age only, or two
    sectors of an age, stays without parts. Every document giving a sector of the commune confirms it
    ("chk", as in cross_check, hospital-level rows left out): the commune
    has no map to check, its department can still reach tier "ok"
    (coverage.py).

    Examples
    --------
    >>> entries = [{"insee": "62847", "name": "Verquigneul", "d": "62", "parts": [], "streets": False},
    ...            {"insee": "62848", "name": "Verquin", "d": "62", "parts": [], "streets": False}]
    >>> docs = {"tool": {"62848": {"a": [("62G12", "7")]}},
    ...         "hdf-arrete": {"62847": {"a": [("62G12", 65)], "c": [("62I04", 142)]}, "62848": {"c": [("62I04", 142)]}}}
    >>> fill_absent(entries=entries, docs=docs, codes={"62G12", "62I04"})
    ['62847', '62848']
    >>> entries[0]["g"], entries[0]["parts"]
    ('hdf-arrete', [{'label': 'Verquigneul', 'part': '', 'a': '62G12', 'c': '62I04', 'page': 65, 'pc': 142}])
    >>> entries[0]["chk"]
    [['a', 'hdf-arrete', 65], ['c', 'hdf-arrete', 142]]

    Verquin, its adult sector from the tool, its child one from the arrêté:

    >>> entries[1]["g"], entries[1]["parts"]
    ('tool', [{'label': 'Verquin', 'part': '', 'a': '62G12', 'c': '62I04', 'page': '7', 'pc': 142, 'gc': 'hdf-arrete'}])

    Parameters
    ----------
    entries : list[dict]
        Commune entries, completed in place.
    docs : dict[str, dict[str, dict[str, list[tuple[str, int]]]]]
        Key of the document in "guides" -> its cross_check `doc`.
    codes : set[str]
        Sectors of the data file: a code of another one is not used.

    Returns
    -------
    list[str]
        INSEE codes of the communes given sectors.
    """
    filled = []
    for e in entries:
        if e["parts"] or e["streets"]:
            continue
        # The sectors of all the documents, hospital-level rows left out.
        found: dict[str, set[str]] = {"a": set(), "c": set()}
        for doc in docs.values():
            for kind, rows in doc.get(e["insee"], {}).items():
                found[kind] |= {code for code, _ in rows if HOSPITAL_SEP not in code}
        if any(len(found[k]) != 1 or not found[k] <= codes for k in found):
            if any(found.values()):
                logger.info(f"no sectors for {e['name']} ({e['insee']}), absent from the map: documents give {found}")
            continue
        sector = {k: next(iter(v)) for k, v in found.items()}
        # The pages of the sectors in each document giving one.
        pages = [
            (key, {kind: [p for code, p in rows if code == sector[kind]] for kind, rows in doc[e["insee"]].items()})
            for key, doc in docs.items()
            if e["insee"] in doc
        ]
        # The first document giving both ages, else the first giving the
        # adult sector and the first giving the child one (Arcey 21018: one
        # PTSM page per sector), each age citing its own document.
        both = [(key, by_kind) for key, by_kind in pages if by_kind.get("a") and by_kind.get("c")]
        adult_key, adult = both[0] if both else next((key, by_kind) for key, by_kind in pages if by_kind.get("a"))
        child_key, child = both[0] if both else next((key, by_kind) for key, by_kind in pages if by_kind.get("c"))
        e["g"] = adult_key
        part = {"label": e["name"], "part": "", **sector, "page": adult["a"][0]}
        # "pc" only for two pages (an arrêté, two documents), else the app
        # shows one link; "gc" only for a child sector of another document.
        if child_key != adult_key:
            part |= {"pc": child["c"][0], "gc": child_key}
        elif child["c"][0] != part["page"]:
            part["pc"] = child["c"][0]
        e["parts"].append(part)
        # Its reference is no map but these documents: each confirms the
        # ages it gives (cross_check skipped the commune, without parts).
        e["chk"] = [[kind, key, at[0]] for key, by_kind in pages for kind, at in by_kind.items() if at]
        filled.append(e["insee"])
    return filled


@dataclass
class Followed:
    """
    An age of an ANAP commune whose map sector gives way to the one its
    official documents agree on (follow_documents).

    Attributes
    ----------
    insee, name, d : str
        The commune, e.g. "14009", "Amfreville", "14".
    kind : str
        "a" or "c".
    old, new : str
        The map's sector and the documents' one, e.g. "14G02", "14G08".
    page : str
        "page" of the commune's ANAP part (its INSEE code on the map).
    src : list[tuple[str, int | str]]
        (key in "guides", page) of each document giving `new`, in the order
        of the `docs` of follow_documents.
    """

    insee: str
    name: str
    d: str
    kind: str
    old: str
    new: str
    page: str
    src: list[tuple[str, int | str]]


def follow_documents(*, entries: list[dict], docs: dict[str, dict[str, dict[str, list[tuple]]]], sectors: dict[str, dict]) -> list[Followed]:
    """
    The ages of the ANAP communes whose official documents agree on another
    sector than the map's, which the commune then takes (follow).

    The map dates from about 2018 and some departments were re-zoned since
    (Calvados, ARS Normandie, April 2019): when at least two documents (keys
    of `docs`, two documents of one hospital count as two) give the same
    other sector at sector level, and none gives the map's one or a third
    one, the documents win, as anap_parser.RENUMBERED does for 62I02. Only a
    commune of one part (no street table, no former commune in another
    sector) is followed, to a sector with a CMP (coverage.has_cmp). A
    hospital-level row (HOSPITAL_SEP) never counts for the new sector, but
    one without it blocks the change.

    Examples
    --------
    >>> part = {"label": "Amfreville", "part": "", "a": "14G02", "c": "14I01", "page": "14009"}
    >>> entries = [{"insee": "14009", "name": "Amfreville", "d": "14", "g": "anap", "streets": False, "parts": [part]}]
    >>> sectors = {"14G08": {"st": [{"n": "CMP"}]}}
    >>> two = {"caen-2019": {"14009": {"a": [("14G08", 3)]}}, "caen-tool": {"14009": {"a": [("14G08", "77")], "c": [("14I01", "77")]}}}
    >>> follow_documents(entries=entries, docs=two, sectors=sectors)
    [Followed(insee='14009', name='Amfreville', d='14', kind='a', old='14G02', new='14G08', page='14009', src=[('caen-2019', 3), ('caen-tool', '77')])]

    One document is not enough, and one giving the map's sector blocks:

    >>> follow_documents(entries=entries, docs={"caen-2019": two["caen-2019"]}, sectors=sectors)
    []
    >>> follow_documents(entries=entries, docs=two | {"ars": {"14009": {"a": [("14G02", 0)]}}}, sectors=sectors)
    []

    Parameters
    ----------
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries), not changed.
    docs : dict[str, dict[str, dict[str, list[tuple]]]]
        Key in "guides" -> INSEE -> kind -> [(sector code, page)], the `doc`
        of cross_check of each document.
    sectors : dict[str, dict]
        Sector entries: the new sector must be one, with a CMP.

    Returns
    -------
    list[Followed]
        The changes, in entry order.
    """
    out = []
    for e in entries:
        if reference(e) != "anap" or e.get("streets") or len(e["parts"]) != 1:
            continue
        part = e["parts"][0]
        for kind in KIND_LABELS:
            old = part.get(kind)
            claims = [(key, doc[e["insee"]][kind]) for key, doc in docs.items() if doc.get(e["insee"], {}).get(kind)]
            # The sectors of each document at sector level, with their first
            # page; the sectors of the documents giving only a hospital.
            given = {key: (base_codes([c for c, _ in rows if HOSPITAL_SEP not in c]), next((pg for c, pg in rows if HOSPITAL_SEP not in c), None)) for key, rows in claims}
            hospitals = [base_codes([s for c, _ in rows for s in code_sectors(c)]) for key, rows in claims if not given[key][0]]
            agreeing = {key: at for key, at in given.items() if at[0]}
            codes = set().union(*(at[0] for at in agreeing.values()))
            if not old or len(agreeing) < 2 or len(codes) != 1:
                continue
            (new,) = codes
            if new == old or not has_cmp(sectors.get(new)) or any(new not in h for h in hospitals):
                continue
            out.append(Followed(e["insee"], e["name"], e["d"], kind, old, new, part["page"], [(key, pg) for key, (_, pg) in agreeing.items()]))
    return out


def follow(*, entries: list[dict], followed: list[Followed]) -> None:
    """
    Give the communes of follow_documents their new sectors, logging how many
    by department. Run before cross_check, which then confirms them with
    each document giving the new sector ("chk").

    >>> entries = [{"insee": "14009", "parts": [{"a": "14G02", "c": "14I01"}]}]
    >>> follow(entries=entries, followed=[Followed("14009", "Amfreville", "14", "a", "14G02", "14G08", "14009", [])])
    >>> entries[0]["parts"]
    [{'a': '14G08', 'c': '14I01'}]
    """
    by_insee = {e["insee"]: e for e in entries}
    by_dept: dict[str, int] = {}
    for f in followed:
        by_insee[f.insee]["parts"][0][f.kind] = f.new
        by_dept[f.d] = by_dept.get(f.d, 0) + 1
    for d, n in sorted(by_dept.items()):
        logger.info(f"official documents over the ANAP map in {d}: {n} commune sectors")
    logger.info(f"official documents over the ANAP map: {len(followed)} commune sectors in {len(by_dept)} departments")


def follow_issues(*, followed: list[Followed], guides: dict[str, dict]) -> list[dict]:
    """
    One "mismatch" issue per department, kind, map sector, new sector and
    documents of follow_documents, worded as renumber_issues.

    Examples
    --------
    >>> f = lambda i, n: Followed(i, n, "14", "a", "14G02", "14G08", i, [("caen-2019", 3), ("caen-tool", "77")])
    >>> guides = {"caen-2019": {"name": "sectorisation 2019"}, "caen-tool": {"name": "outil EPSM"}}
    >>> [i] = follow_issues(followed=[f("14009", "Amfreville"), f("14010", "Ranville")], guides=guides)
    >>> i["insee"], i["codes"], i["src"]
    (['14009', '14010'], ['14G02', '14G08'], [['caen-2019', 3, 'Secteur adulte'], ['caen-tool', '77', 'Secteur adulte'], ['anap', '14009', 'Carte ANAP']])
    >>> i["text"][:127]
    'Pour Amfreville et Ranville, la carte ANAP donne le secteur adulte 14G02, mais « sectorisation 2019 » et « outil EPSM » donnent'

    Parameters
    ----------
    followed : list[Followed]
        follow_documents.
    guides : dict[str, dict]
        Sources of the data file, for their names.

    Returns
    -------
    list[dict]
        The issues, sorted by department, kind and sectors.
    """
    groups: dict[tuple, list[Followed]] = {}
    for f in followed:
        groups.setdefault((f.d, f.kind, f.old, f.new, tuple(k for k, _ in f.src)), []).append(f)
    out = []
    for (d, kind, old, new, keys), found in sorted(groups.items()):
        label = KIND_LABELS[kind]
        out.append(
            make_issue(
                kind="mismatch",
                d=d,
                insee=[f.insee for f in found],
                codes=[old, new],
                text=retained_text(who=spell_names([f.name for f in found]), label=label, old=old, new=new, sources=[guides[k] for k in keys]),
                src=[*([k, pg, f"Secteur {label}"] for k, pg in found[0].src), ["anap", found[0].page, "Carte ANAP"]],
            )
        )
    return out
