"""
Discrepancies between or inside the sources ("issues"), found at build time
and written to the data files so the app shows them next to the result they
concern, and the status page lists them all.

An issue is a plain dict, one "issue" record of the data file (datafile.py)::

    {"kind": "overlap",                  # see KINDS
     "d": "31",                          # department, decides the data file
     "insee": ["31555"],                 # communes concerned, may be absent
     "codes": ["31G04", "31G08"],        # sectors concerned, may be absent
     "text": "Quartier « Guilheméry » listé par deux CMP ...",
     "src": [["chgm-cmp", 2, "Quartiers des CMP"]]}
                                         # [key of "guides", page, what]: the
                                         # arguments of sourceLink, so every
                                         # issue can be checked in its sources

Where the app shows one is a rule of the data format (datafile.place_issues
and web/common.js placeIssues). This module only finds them, at build time
(it needs pymupdf through sector_parser, unlike llm_pages.py and the app).

Kinds found (KINDS):

- "overlap" (area_overlaps): a quartier of a city listed under two sectors by
  the CMP document, e.g. Guilheméry in Toulouse under 31G04 and 31G08.
- "mismatch" (anap_mismatches): the primary source of a commune (Psycom
  guide, ARS arrêté) and the ANAP map give different sectors, e.g. Trappes
  (78) in 78I05 for the Psycom guide and 78I04 for ANAP.
- "nocmp" and "orphan" (cmp_gaps): an ANAP sector the regional CMP document
  has no CMP for (59G17), or a CMP of a sector the map does not know (35I09).
- "unlisted" (finess_unlisted): a CMP of the FINESS repertory whose address
  no structure of the primary source has, e.g. the CMP of Maisons-Alfort at
  72 avenue Gambetta, absent from the 2018 guide of the Val-de-Marne: an
  antenna the source leaves out, or a CMP opened, moved or closed since.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from difflib import SequenceMatcher
from typing import TYPE_CHECKING

from anap_parser import current_insee
from departments import sector_dept
from finess_parser import CMP_CATEGORY, SMALL, address, commune_code, nice
from structure_names import norm
from llm_pages import source_name
from sector_headings import expand_code

# For the type hints only.
if TYPE_CHECKING:
    from anap_parser import AnapRow
    from hdf_parser import Cmp

# Kinds of issues, with the French heading the status page groups them under
# (web/status.js reads the same keys).
KINDS = {
    "overlap": "Quartier attribué à plusieurs secteurs",
    "mismatch": "Sources en désaccord sur le secteur",
    "nocmp": "Secteur sans CMP dans la source",
    "orphan": "CMP d'un secteur inconnu de la carte ANAP",
    "unlisted": "CMP du répertoire FINESS absent de la source",
}


def make_issue(
    *, kind: str, d: str, text: str, src: list[list], insee: list[str] | None = None, codes: list[str] | None = None
) -> dict:
    """
    Build an issue record (see the module docstring), omitting empty keys.

    Examples
    --------
    >>> make_issue(kind="overlap", d="31", text="t", src=[["chgm-cmp", 2, "x"]], codes=["31G04"])
    {'kind': 'overlap', 'd': '31', 'codes': ['31G04'], 'text': 't', 'src': [['chgm-cmp', 2, 'x']]}

    Parameters
    ----------
    kind : str
        Key of KINDS.
    d : str
        Department, e.g. "31".
    text : str
        French explanation shown to the user.
    src : list[list]
        Sources, each [key of "guides", page, what].
    insee, codes : list[str] | None
        Communes and sectors concerned.

    Returns
    -------
    dict
        The record, keys in file order.

    Raises
    ------
    ValueError
        Unknown kind, or no source: an issue must be checkable.
    """
    if kind not in KINDS:
        raise ValueError(f"unknown issue kind {kind!r}")
    if not src:
        raise ValueError(f"issue without source: {text!r}")
    out: dict = {"kind": kind, "d": d}
    if insee:
        out["insee"] = insee
    if codes:
        out["codes"] = codes
    return {**out, "text": text, "src": src}


def area_key(name: str) -> str:
    """
    Compare key of a quartier name, so the spellings of one leaflet match.

    The CH Gérard Marchant leaflet writes the same quartier differently in
    two blocks ("Côte Pavée" and "Cote pavé", "Saint-Etienne" and "St
    Étienne"): accents, case, hyphens, apostrophes, the "St" abbreviation
    and the final "e"s of each word are ignored.

    Examples
    --------
    >>> area_key("Côte Pavée") == area_key("Cote pavé")
    True
    >>> area_key("Saint-Etienne") == area_key("St Étienne")
    True
    >>> area_key("Château de l’Hers")
    'chateau d l hers'

    Parameters
    ----------
    name : str
        Quartier as printed.

    Returns
    -------
    str
        Lowercase ASCII words separated by one space.
    """
    # Punctuation first: the ASCII encoding below would drop "’" and glue
    # "l’Hers" into "lhers".
    text = re.sub(r"[-'’\s]+", " ", name).strip()
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"\bst\b", "saint", text)
    # Each word without its final "e"s: "pavee" and "pave" both give "pav"
    # (a word of "e"s only, none in practice, is kept).
    return " ".join(w.rstrip("e") or w for w in text.split())


def area_overlaps(*, cmps: list[Cmp], key: str, insee: str, what: str = "Quartiers des CMP") -> list[dict]:
    """
    Issues for the quartiers of a city that the CMPs of a document give to
    two sectors or more.

    The Marchant leaflet lists the Toulouse quartiers of each sector
    (Cmp.areas); a quartier under two sectors means an address there may
    belong to either, and only the CMPs can tell.

    Parameters
    ----------
    cmps : list[Cmp]
        CMPs of the document, one per sector, with their areas.
    key : str
        Key of the document in "guides", e.g. "chgm-cmp".
    insee : str
        Commune the areas are quartiers of, e.g. "31555" (Toulouse).
    what : str
        Text of the source link.

    Returns
    -------
    list[dict]
        One "overlap" issue per quartier, in the order of first mention,
        e.g. for "Guilheméry" (sectors 31G08 and 31G04)::

            {"kind": "overlap", "d": "31", "insee": ["31555"],
             "codes": ["31G04", "31G08"],
             "text": "Le quartier « Guilheméry » est listé pour deux secteurs : ...",
             "src": [["chgm-cmp", 2, "Quartiers des CMP"]]}

        A quartier repeated inside one sector ("Ginestous" twice in 31G03)
        is not an overlap.
    """
    # key -> (first spelling, {code: (spelling, cmp)}), dicts keep the order.
    seen: dict[str, tuple[str, dict[str, tuple[str, Cmp]]]] = {}
    for c in cmps:
        for area in c.areas:
            entry = seen.setdefault(area_key(area), (area, {}))
            entry[1].setdefault(c.code, (area, c))
    out = []
    for first, by_code in seen.values():
        if len(by_code) < 2:
            continue
        codes = sorted(by_code)
        listed = " ; ".join(f"« {area} » pour le secteur {code} ({c.name})" for code, (area, c) in sorted(by_code.items()))
        pages = sorted({c.page for _, c in by_code.values()})
        out.append(
            make_issue(
                kind="overlap",
                d=codes[0][:-3],
                insee=[insee],
                codes=codes,
                text=(
                    f"Le quartier « {first} » est listé pour {len(codes)} secteurs : {listed}. "
                    "Une adresse de ce quartier peut dépendre de l'un ou de l'autre : appelez l'un de ces CMP, il vous orientera."
                ),
                src=[[key, p, what] for p in pages],
            )
        )
    return out


def quoted(name: str) -> str:
    """
    A source name between French quotes, unless it already has them.

    Examples
    --------
    >>> quoted("guide Yvelines 2026")
    '« guide Yvelines 2026 »'
    >>> quoted("« Les soins ambulatoires en psychiatrie », CH Guillaume Régnier")
    '« Les soins ambulatoires en psychiatrie », CH Guillaume Régnier'
    """
    return name if name.startswith("«") else f"« {name} »"


def base_codes(codes: list[str]) -> set[str]:
    """
    The plain sectors some codes stand for, to compare two sources.

    A merged code is expanded and a sub-sector reduced to its sector, since
    the ANAP map knows neither.

    Examples
    --------
    >>> sorted(base_codes(["75G20-21", "95G05-A", "78I04"]))
    ['75G20', '75G21', '78I04', '95G05']

    Parameters
    ----------
    codes : list[str]
        Sector codes as written by a source.

    Returns
    -------
    set[str]
        Five-character codes.
    """
    return {c[:5] for code in codes for c in expand_code(code)}


def mismatch_text(
    *, who: str, label: str, mine: set[str], source: dict, theirs: set[str], theirs_name: str = "la carte ANAP", hospital: bool = False
) -> str:
    """
    Text of a "mismatch" issue: a source and its reference (the ANAP map, or
    the Psycom guide of an Île-de-France commune) disagree.

    Examples
    --------
    >>> mismatch_text(who="Trappes", label="enfant", mine={"78I05"}, source={"name": "guide"}, theirs={"78I04"})[:110]
    'Pour Trappes, les sources ne donnent pas le même secteur enfant : 78I05 selon « guide », 78I04 selon la carte '

    Parameters
    ----------
    who : str
        The commune, or a list of them ("Berck, Rang et 3 autres").
    label : str
        "adulte" or "enfant".
    mine : set[str]
        Sectors of the source.
    source : dict
        Its entry of "guides".
    theirs : set[str]
        Sectors of the reference.
    theirs_name : str
        Name of the reference, e.g. '« guide Yvelines 2026 »'.
    hospital : bool
        The source lists the communes of a hospital, `mine` being all its
        sectors (commune_documents.HOSPITAL_SEP).

    Returns
    -------
    str
        The French text, with the advice to call the CMP.
    """
    codes = ", ".join(sorted(mine))
    if hospital:
        codes = f"un des secteurs de l'établissement ({codes})"
    return (
        f"Pour {who}, les sources ne donnent pas le même secteur {label} : "
        f"{codes} selon {quoted(source_name(source))}, "
        f"{', '.join(sorted(theirs))} selon {theirs_name}. "
        "Le découpage a pu changer entre leurs éditions, ou l'une d'elles se tromper : "
        "en cas de doute, appelez le CMP indiqué, il vous orientera."
    )


def anap_mismatches(
    *,
    entries: list[dict],
    streets: list[list],
    rows: list[AnapRow],
    moves: dict[str, list[tuple[str, str]]],
    depts: set[str],
    guides: dict[str, dict],
) -> list[dict]:
    """
    Issues for the communes whose primary source and the ANAP map disagree.

    The departments with a Psycom guide or the Hauts-de-France arrêté ignore
    the ANAP map (anap_parser.add_anap), but the map still has their rows:
    comparing both catches an outdated guide, a split the guide makes and the
    map does not, or a parsing error. Only a sector the map gives and the
    source never gives for the commune counts: a source splitting a commune
    into 2 sectors (streets of Montreuil) where the map has 1 of them is
    more precise, not in disagreement.

    Parameters
    ----------
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries), e.g. ``{"insee":
        "78621", "name": "Trappes", "d": "78", "parts": [{"label":
        "Trappes", "part": "", "a": "78G08", "c": "78I05", "page": 12}],
        "streets": False, ...}``.
    streets : list[list]
        Street rows [label, commune index, qualifier, parsed, adult, child,
        page] of the street indexes (Paris, Montreuil, Saint-Denis...).
    rows : list[AnapRow]
        anap_parser.read_rows(ANAP_FILE), all departments.
    moves : dict[str, list[tuple[str, str]]]
        anap_parser.read_moves: {current INSEE: [(former INSEE, name)]}, so a
        row of a merged commune counts for the new one.
    depts : set[str]
        Departments to check (the ones add_anap skipped).
    guides : dict[str, dict]
        Sources of the data file, for their names in the texts.

    Returns
    -------
    list[dict]
        "mismatch" issues, adult before child for each commune, e.g.::

            {"kind": "mismatch", "d": "78", "insee": ["78621"],
             "codes": ["78I04", "78I05"],
             "text": "Pour Trappes, les sources ne donnent pas le même secteur enfant : 78I05 selon « guide Yvelines 2023 », 78I04 selon la carte ANAP. ...",
             "src": [["78", 12, "Secteur enfant"], ["anap", "78621", "Carte ANAP"]]}

        A commune absent from the map (Paris, whose rows are groups of
        arrondissements) or from its source is skipped.
    """
    old2new = current_insee(moves)
    anap: dict[str, list[AnapRow]] = {}
    for r in rows:
        anap.setdefault(old2new.get(r.insee, r.insee), []).append(r)
    by_commune: dict[int, list[list]] = {}
    for s in streets:
        by_commune.setdefault(s[1], []).append(s)

    out = []
    for idx, e in enumerate(entries):
        theirs_rows = anap.get(e["insee"])
        if e["d"] not in depts or not theirs_rows:
            continue
        key = e.get("g") or e["d"]
        own_streets = by_commune.get(idx, [])
        # (label, part key, street column, page of the part, ANAP attribute)
        for label, part_key, col, part_page, attr in (
            ("adulte", "a", 4, lambda p: p["page"], "adult"),
            ("enfant", "c", 5, lambda p: p.get("pc", p["page"]), "child"),
        ):
            mine = base_codes([p[part_key] for p in e["parts"] if p[part_key]] + [s[col] for s in own_streets if s[col]])
            theirs = {getattr(r, attr) for r in theirs_rows}
            if not mine or theirs <= mine:
                continue
            page = part_page(e["parts"][0]) if e["parts"] else min(s[6] for s in own_streets)
            out.append(
                make_issue(
                    kind="mismatch",
                    d=e["d"],
                    insee=[e["insee"]],
                    codes=sorted(mine | theirs),
                    text=mismatch_text(who=e["name"], label=label, mine=mine, source=guides[key], theirs=theirs),
                    src=[[key, page, f"Secteur {label}"], ["anap", theirs_rows[0].insee, "Carte ANAP"]],
                )
            )
    return out


def cmp_gaps(
    *, key: str, guides: dict[str, dict], sectors: dict[str, dict], without: list[str], orphans: list[Cmp]
) -> list[dict]:
    """
    Issues for the gaps between a regional CMP document and the ANAP map
    (sector_assembly.add_cmps).

    Parameters
    ----------
    key : str
        Key of the document in "guides", e.g. "f2rsm-cmp".
    guides : dict[str, dict]
        Sources of the data file, with the document and "anap".
    sectors : dict[str, dict]
        Sector entries, for the établissement and map link of a sector.
    without : list[str]
        ANAP sectors the document has no CMP for, e.g. ["59G17"].
    orphans : list[Cmp]
        CMPs of sectors the map does not know, e.g. the 35I09 ones.

    Returns
    -------
    list[dict]
        A "nocmp" issue per sector of `without` (shown on its card), e.g.::

            {"kind": "nocmp", "d": "59", "codes": ["59G17"],
             "text": "L'annuaire ... ne donne pas de CMP pour le secteur 59G17 : ...",
             "src": [["f2rsm-cmp", 1, "Document consulté"], ["anap", "59350", "Carte ANAP"]]}

        and an "orphan" issue per sector of `orphans` (status page only, as
        no card shows that sector).
    """
    name = quoted(source_name(guides[key]))
    out = []
    for code in without:
        out.append(
            make_issue(
                kind="nocmp",
                d=sector_dept(code),
                codes=[code],
                text=(
                    f"Le document {name} ne donne pas de CMP pour le secteur {code} : "
                    f"contactez l'établissement que la carte ANAP désigne ({sectors[code]['att']})."
                ),
                src=[[key, 1, "Document consulté"], ["anap", sectors[code]["page"], "Carte ANAP"]],
            )
        )
    by_code: dict[str, list[Cmp]] = {}
    for c in orphans:
        by_code.setdefault(c.code, []).append(c)
    for code, cmps in sorted(by_code.items()):
        # "CMP infanto-juvénile (pages 43, 46)": the CMPs of a sector can share a name.
        names = ", ".join(dict.fromkeys(c.name for c in cmps))
        pages = sorted({c.page for c in cmps})
        listed = f"{names} (page{'s' if len(pages) > 1 else ''} {', '.join(map(str, pages))})"
        out.append(
            make_issue(
                kind="orphan",
                d=sector_dept(code),
                codes=[code],
                text=(
                    f"Le document {name} donne des CMP pour un secteur {code} que la carte ANAP ne connaît pas : "
                    f"{listed}. Ses communes y sont rattachées à un autre secteur, ou ce service n'est pas sectorisé "
                    "(intersecteur adolescents par exemple)."
                ),
                src=[[key, cmps[0].page, "CMP"]],
            )
        )
    return out


def street_tokens(text: str) -> list[str]:
    """
    Words of an address or a FINESS street, without the small words.

    >>> street_tokens("36 quai d’Asnières, 92390 VILLENEUVE-LA-GARENNE")
    ['36', 'QUAI', 'ASNIERES', '92390', 'VILLENEUVE', 'GARENNE']
    """
    small = {w.upper() for w in SMALL}
    return [w for w in norm(text).split() if w not in small]


def has_address(row: dict[str, str], addresses: list[list[str]]) -> bool:
    """
    Whether one of the addresses (street_tokens of each) has the street of
    a FINESS row: its words close to some run of the address's words, to
    pass FINESS spellings like "CAMILLE DESMOULIN", and its number among
    the address's words.

    >>> row = {"numvoie": "7", "voie": "CAMILLE DESMOULIN"}
    >>> has_address(row, [street_tokens("7 rue Camille Desmoulins, 92300 LEVALLOIS-PERRET")])
    True
    >>> has_address(row | {"numvoie": "9"}, [street_tokens("7 rue Camille Desmoulins, 92300 LEVALLOIS-PERRET")])
    False
    """
    street = street_tokens(row["voie"])
    if not street:
        return False
    text = " ".join(street)
    for words in addresses:
        if row["numvoie"] and row["numvoie"] not in words:
            continue
        runs = (" ".join(words[i : i + len(street)]) for i in range(len(words) - len(street) + 1))
        if any(SequenceMatcher(None, text, run).ratio() >= 0.85 for run in runs):
            return True
    return False


def finess_unlisted(
    *, rows: list[dict[str, str]], records: list[dict], guides: dict[str, dict], finess: dict[str, str]
) -> list[dict]:
    """
    Issues for the CMPs of FINESS whose address no structure of
    the primary source of their department has (a FINESS row with the same
    number and nearly the same street name is listed). The FINESS
    repertory misses many CMPs, so the reverse (a structure of the source
    absent from FINESS) says nothing.

    Parameters
    ----------
    rows : list[dict[str, str]]
        finess_parser.read_finess rows, all departments.
    records : list[dict]
        Sector and unit entries of the departments to check, e.g.
        ``{"d": "94", "st": [{"n": "CMP", "a": "9, rue Victor Hugo, 94700
        Maisons-Alfort"}], ...}``, citing their source like the app
        (``g``, else the department).
    guides : dict[str, dict]
        Sources of the data file, for the name of the primary source.
    finess : dict[str, str]
        finess_parser.FINESS_SOURCE, cited by every issue.

    Returns
    -------
    list[dict]
        One "unlisted" issue per FINESS row, on its commune, e.g.::

            {"kind": "unlisted", "d": "94", "insee": ["94046"],
             "text": "Le répertoire FINESS (extraction du 04/05/2026) liste « CMP de Maisons Alfort » ...",
             "src": [["finess", "940810872", "Répertoire FINESS"]]}
    """
    addresses: dict[str, list[list[str]]] = {}
    keys: dict[str, set[str]] = {}
    for r in records:
        keys.setdefault(r["d"], set()).add(r.get("g") or r["d"])
        addresses.setdefault(r["d"], []).extend(street_tokens(s.get("a", "")) for s in r["st"])
    edition = dt.date.fromisoformat(finess["edition"]).strftime("%d/%m/%Y")
    out = []
    for row in rows:
        d = row["departement"]
        # CMPs only: the sources often leave the CATTPs out.
        if row["categetab"] != CMP_CATEGORY or d not in addresses or has_address(row, addresses[d]):
            continue
        city = nice(row["ligneacheminement"][6:].removesuffix(" CEDEX"))
        names = ", ".join(quoted(source_name(guides[k])) for k in sorted(keys[d]))
        out.append(
            make_issue(
                kind="unlisted",
                d=d,
                insee=[commune_code(row)],
                text=(
                    f"Le répertoire FINESS (extraction du {edition}) liste « {nice(row['rs'])} » au "
                    f"{address(row, city)}, adresse absente de {names} : antenne que la source ne liste pas, "
                    "ou CMP ouvert, déplacé ou fermé depuis l'une des deux. À vérifier auprès de l'établissement."
                ),
                src=[["finess", row["nofinesset"], "Répertoire FINESS"]],
            )
        )
    return out
