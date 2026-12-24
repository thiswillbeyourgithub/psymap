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
kind (adult "a", child "c"), and never overrides it:

- same sectors: the commune entry gets a confirmation, ``"chk": [["a",
  "hdf-arrete", 25], ["c", "hdf-arrete", 61]]`` (kind, key of "guides",
  page), shown by the app next to the map link and counted by coverage.py;
- the map gives a sector the document does not: a "mismatch" issue
  (issues.py), one per department, kind and pair of sector sets, e.g. one
  issue for the 257 communes of the Pas-de-Calais in 62I08 for the arrêté
  and 62I02 for the map;
- one of them splits the commune into more sectors than the other gives
  (the arrêté for the child sectors of Valenciennes, the map for the adult
  ones of Cambrai, which the arrêté lists under one): more precise, neither
  confirmed nor in disagreement, as in issues.anap_mismatches.

The reference of a commune (the "map" above) is the ANAP map or the Psycom
guide of its department ("78" for Ablis), whatever its parts cite. A commune
with a part from another source (the Lille streets, the arrêté of the Aisne)
is skipped: that source is already better than the map.

Written with Claude Code.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from communes import normalize_name
from departments import sector_dept
from issues import base_codes, make_issue, mismatch_text, quoted
from llm_pages import KIND_LABELS, source_name
from paths import COMMUNE_CHECKS_FILE
# How many commune names a grouped issue spells out before "et N autres".
SHOWN = 5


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
        Sector code as the document gives it, e.g. "56G04".
    communes : list[str]
        Names as printed, e.g. ["Elven", "Saint-Avé"]. A name the
        department no longer has (a former commune, a misprint) is followed
        by the commune it stands for: "Theix=Theix-Noyalo".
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


def transcribed_docs(rows: list[CheckRow], entries: list[dict]) -> dict[str, dict[str, dict[str, list[tuple[str, int]]]]]:
    """
    The rows of each document, as the `doc` of cross_check.

    A name is looked up among the communes of the sector's department, by
    its normalized name or an alias (a former commune of a commune
    nouvelle, which the documents often still print).

    Examples
    --------
    >>> entries = [{"insee": "56206", "name": "Saint-Avé", "d": "56", "alias": []},
    ...            {"insee": "56053", "name": "Elven", "d": "56", "alias": []}]
    >>> transcribed_docs([CheckRow("k", 3, "56G04", ["St Avé", "Elvin=Elven"]),
    ...                   CheckRow("k", 4, "56I02", ["Elven"])], entries)
    {'k': {'56206': {'a': [('56G04', 3)]}, '56053': {'a': [('56G04', 3)], 'c': [('56I02', 4)]}}}

    Parameters
    ----------
    rows : list[CheckRow]
        read_check_rows.
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries).

    Returns
    -------
    dict[str, dict[str, dict[str, list[tuple[str, int]]]]]
        PDF_SOURCES key -> INSEE -> kind -> [(sector code, page)].

    Raises
    ------
    ValueError
        A name matching no commune, or several, of the department.
    """
    index: dict[tuple[str, str], set[str]] = {}
    for e in entries:
        for name in [e["name"], *e.get("alias", [])]:
            index.setdefault((e["d"], normalize_name(name)), set()).add(e["insee"])
    out: dict[str, dict[str, dict[str, list[tuple[str, int]]]]] = {}
    for r in rows:
        d = sector_dept(r.code)
        kind = "a" if r.code[-3] == "G" else "c"
        for name in r.communes:
            found = index.get((d, normalize_name(name.rpartition("=")[2])), set())
            if len(found) != 1:
                raise ValueError(f"{r.source} p.{r.page} {r.code}: {name!r} matches {sorted(found) or 'no commune'} in {d}")
            out.setdefault(r.source, {}).setdefault(next(iter(found)), {}).setdefault(kind, []).append((r.code, r.page))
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


def reference(entry: dict) -> str | None:
    """
    Key in "guides" of the source a commune entry is checked against: the
    ANAP map, or the Psycom guide of its department (parts without "g").

    Examples
    --------
    >>> reference({"d": "62", "g": "anap", "parts": [{"a": "62G01"}]})
    'anap'
    >>> reference({"d": "78", "parts": [{"a": "78G16", "page": 103}]})
    '78'
    >>> reference({"d": "02", "parts": [{"a": "02G01", "g": "hdf-arrete"}]}) is None
    True

    Parameters
    ----------
    entry : dict
        Commune entry, see cross_check.

    Returns
    -------
    str | None
        "anap", the department, or None when a part cites another source
        (or the entry has no part): the commune is not checked.
    """
    refs = {p.get("g") or entry.get("g") or entry["d"] for p in entry["parts"]}
    return next(iter(refs)) if len(refs) == 1 and refs <= {"anap", entry["d"]} else None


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

    Parameters
    ----------
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries); only those of the
        ANAP map or of a Psycom guide (reference), in the document's
        departments, are checked.
    key : str
        Key of the document in `guides`, e.g. "hdf-arrete".
    doc : dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind -> [(sector code, page)], e.g. arrete_doc.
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
    depts = {i[:2] for i in doc}
    groups: dict[tuple, list[tuple[dict, int]]] = {}
    checked = confirmed = 0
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
            doc_codes = base_codes([code for code, _ in rows[kind]])
            map_codes = {p[kind] for p in e["parts"] if p[kind]}
            page = rows[kind][0][1]
            if map_codes == doc_codes:
                chk.append([kind, key, page])
            elif not (map_codes <= doc_codes or doc_codes <= map_codes):
                groups.setdefault((e["d"], kind, tuple(sorted(doc_codes)), tuple(sorted(map_codes))), []).append((e, page))
        if chk:
            e.setdefault("chk", []).extend(chk)
            confirmed += len(chk) == sum(1 for kind in KIND_LABELS if rows.get(kind))
    logger.info(f"{key}: {confirmed} of {checked} communes confirmed, {len(groups)} disagreements")
    out = []
    for (d, kind, doc_codes, map_codes), found in groups.items():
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
                    who=who, label=KIND_LABELS[kind], mine=set(doc_codes), source=guides[key], theirs=set(map_codes), theirs_name=ref_name
                ),
                src=[[key, page, f"Secteur {KIND_LABELS[kind]}"], ref_src],
            )
        )
    return out
