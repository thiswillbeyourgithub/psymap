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

Where the app shows one (web/common.js placeIssues): an issue with
communes on the card of each of these communes, one without communes on the
card of each of its sectors. A Toulouse quartier listed by two CMPs is thus
shown once on the Toulouse card, not on each of its 8 sector cards.
"""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING

# For the type hints only: llm_pages.py imports place_issues and must not
# need pymupdf (which hdf_parser imports).
if TYPE_CHECKING:
    from hdf_parser import Cmp

# Kinds of issues, with the French heading the status page groups them under
# (web/status.js reads the same keys).
KINDS = {
    "overlap": "Quartier attribué à plusieurs secteurs",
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


def place_issues(*, issues: list[dict], insee: str | None = None, code: str | None = None) -> list[dict]:
    """
    The issues shown on the card or page of a commune or of a sector.

    Mirror of placeIssues in web/common.js: an issue with communes goes to
    them, one without communes to its sectors (see the module docstring).

    Examples
    --------
    >>> a = {"insee": ["31555"], "codes": ["31G04"]}
    >>> b = {"codes": ["31G04"]}
    >>> place_issues(issues=[a, b], insee="31555") == [a], place_issues(issues=[a, b], code="31G04") == [b]
    (True, True)

    Parameters
    ----------
    issues : list[dict]
        data["issues"].
    insee : str | None
        Commune of the page.
    code : str | None
        Sector of the page.

    Returns
    -------
    list[dict]
        The matching issues, in file order.
    """
    if insee is not None:
        return [i for i in issues if insee in i.get("insee", [])]
    return [i for i in issues if not i.get("insee") and code in i.get("codes", [])]
