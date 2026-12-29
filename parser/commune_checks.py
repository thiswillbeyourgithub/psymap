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
only; read by commune_documents). A document that numbers its sectors its own way (CH Daumézon's
"44G06" for the map's 44G07, EPSM Finistère Sud's "G89") is left out of
the CSV: every commune would disagree. This module compares them with the map, kind by
kind (adult "a", child "c"), and overrides it only when the documents
agree against it (commune_follow):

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
- at least two documents, or one flagged "decisive" and newer than the
  reference, agree on another sector: the commune takes it beforehand
  (commune_follow), and they confirm it.

A row listing the communes of a hospital, not of its sectors
(commune_documents.HOSPITAL_SEP, "34G01+34G02"), checks weakly: a commune
whose map sector is one of them gets ``["a", key, page, "h"]``
(llm_pages.HOSPITAL_CHECK), never counted as a confirmation; one whose map
sector is none of them is a mismatch. The hospital rows of a commune count
only when its sector rows in the same document neither confirm nor
contradict the map (none, or one sector of a commune the map splits).

The reference of a commune (the "map" above) is the ANAP map or the Psycom
guide of its department ("78" for Ablis), whatever its parts cite. A commune
with a part from another source (the Lille streets, the arrêté of the Aisne)
is skipped: that source is already better than the map. A commune absent
from the map, given its sectors by these documents (fill_absent), is
confirmed by each of them.

Written with Claude Code.
"""

from __future__ import annotations

from loguru import logger

from anap_parser import RENUMBERED, current_insee
from commune_documents import HOSPITAL_SEP, code_sectors
from departments import sector_dept
from dom_tables import TABLES as DOM_TABLES
from issues import base_codes, make_issue, mismatch_text, quoted
from llm_pages import HOSPITAL_CHECK, KIND_LABELS, is_sector_check, source_name

# How many commune names a grouped issue spells out before "et N autres".
SHOWN = 5


def spell_names(names: list[str]) -> str:
    """The communes of a grouped issue: the first SHOWN names, then "et N
    autres"; a single leftover name is spelled out rather than "et 1 autres":
    "A, B et C"."""
    if len(names) <= SHOWN + 1:
        return " et ".join(filter(None, [", ".join(names[:-1]), names[-1]]))
    return ", ".join(names[:SHOWN]) + f" et {len(names) - SHOWN} autres"


def retained_text(*, who: str, label: str, old: str, new: str, sources: list[dict], why: str = "", ref_name: str = "la carte ANAP") -> str:
    """
    Text of a "mismatch" issue for communes whose map sector gives way to
    the one of the official documents (renumber_issues, commune_follow.follow_issues).

    Examples
    --------
    >>> retained_text(who="Berck", label="enfant", old="62I02", new="62I08", sources=[{"name": "A"}, {"name": "B"}])[:80]
    'Pour Berck, la carte ANAP donne le secteur enfant 62I02, mais « A » et « B » don'
    >>> retained_text(who="Berck", label="enfant", old="62I02", new="62I08", sources=[{"name": "A"}])[57:79]
    'mais « A » donne 62I08'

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
    ref_name : str
        The reference giving `old` (reference_source), the map by default.

    Returns
    -------
    str
        The French text.
    """
    names = spell_names([quoted(source_name(g)) for g in sources])
    verb = "donnent" if len(sources) > 1 else "donne"
    return (
        f"Pour {who}, {ref_name} donne le secteur {label} {old}, mais {names} {verb} {new}{why} : "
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
        commune_documents.arrete_doc of the official document that moved them.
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
    own = {"anap", entry["d"], *(k for t in DOM_TABLES if t.dept == entry["d"] for k in t.keys)}
    return next(iter(refs)) if len(refs) == 1 and refs <= own else None


def reference_page(part: dict, kind: str) -> int | str:
    """
    Page of a commune part in its reference for an age: the child sector of
    a guide may be on another page ("pc"), the map has the INSEE code.

    >>> reference_page({"a": "78G16", "c": "78I05", "page": 103, "pc": 104}, "c"), reference_page({"a": "62G01", "page": "62001"}, "c")
    (104, '62001')
    """
    return part["page"] if kind == "a" else part.get("pc", part["page"])


def reference_source(*, ref: str, page: int | str, kind: str, guides: dict[str, dict]) -> tuple[str, list]:
    """
    How an issue names the reference of a commune (reference), and its
    "src" item.

    >>> reference_source(ref="anap", page="62001", kind="a", guides={})
    ('la carte ANAP', ['anap', '62001', 'Carte ANAP'])
    >>> reference_source(ref="78", page=103, kind="c", guides={"78": {"name": "guide Yvelines 2026"}})
    ('« guide Yvelines 2026 »', ['78', 103, 'Secteur enfant'])
    """
    if ref == "anap":
        return "la carte ANAP", ["anap", page, "Carte ANAP"]
    return quoted(source_name(guides[ref])), [ref, page, f"Secteur {KIND_LABELS[kind]}"]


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
        INSEE -> kind -> [(sector code, page)], e.g. commune_documents.arrete_doc; a code of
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
        ref_name, ref_src = reference_source(ref=reference(first), page=reference_page(first["parts"][0], kind), kind=kind, guides=guides)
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
