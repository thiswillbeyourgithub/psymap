"""
Cross-check of the ANAP communes against official documents ("chk").

The communes of most departments come from the ANAP map alone (anap_parser),
an export nobody else checks. Some official documents list the sector of
each commune too, without being complete or recent enough to replace the map
(the Hauts-de-France arrêté in the Nord, Pas-de-Calais and Somme, see
hdf_parser.CMP_ONLY_DEPTS). This module compares them with the map, kind by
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

A commune with a part from another source than the map (the Lille streets)
is skipped: that source is already better than the map.

Written with Claude Code.
"""

from __future__ import annotations

from loguru import logger

from issues import base_codes, make_issue, mismatch_text

# Kind of sector -> its French adjective and the key of a commune part.
LABELS = {"a": "adulte", "c": "enfant"}

# How many commune names a grouped issue spells out before "et N autres".
SHOWN = 5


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


def cross_check(
    *, entries: list[dict], key: str, doc: dict[str, dict[str, list[tuple[str, int]]]], guides: dict[str, dict]
) -> list[dict]:
    """
    Confirm the ANAP communes a document agrees with, report the others.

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
        ANAP map, in the document's departments, are checked.
    key : str
        Key of the document in `guides`, e.g. "hdf-arrete".
    doc : dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind -> [(sector code, page)], e.g. arrete_doc.
    guides : dict[str, dict]
        Sources of the data file, for the names in the texts.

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
        if e["d"] not in depts or not e["parts"] or any((p.get("g") or e.get("g")) != "anap" for p in e["parts"]):
            continue
        rows = doc.get(e["insee"])
        if rows is None:
            logger.warning(f"{key}: no row for {e['name']} ({e['insee']})")
            continue
        checked += 1
        chk = []
        for kind in LABELS:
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
            e["chk"] = chk
            confirmed += len(chk) == len(LABELS)
    logger.info(f"{key}: {confirmed} of {checked} ANAP communes confirmed, {len(groups)} disagreements")
    out = []
    for (d, kind, doc_codes, map_codes), found in groups.items():
        names = [e["name"] for e, _ in found]
        who = ", ".join(names[:SHOWN]) + (f" et {len(names) - SHOWN} autres" if len(names) > SHOWN else "")
        first, page = found[0]
        out.append(
            make_issue(
                kind="mismatch",
                d=d,
                insee=[e["insee"] for e, _ in found],
                codes=sorted({*doc_codes, *map_codes}),
                text=mismatch_text(who=who, label=LABELS[kind], mine=set(doc_codes), source=guides[key], theirs=set(map_codes)),
                src=[[key, page, f"Secteur {LABELS[kind]}"], ["anap", first["parts"][0]["page"], "Carte ANAP"]],
            )
        )
    return out
