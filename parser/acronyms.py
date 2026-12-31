"""
Uniform acronyms in the structure names: « Centre Médico-Psychologique
Javel », « CMP Javel » and « Centre médico-psychologique (CMP) Javel » all
become « CMP (centre médico-psychologique) Javel », the acronym first, then
its lower case expansion in parentheses, once per name.

The glossary is data/acronyms.csv (acronym, expansion, other spellings,
whether a spelled form alone becomes the acronym, and for an acronym of one
establishment its official page giving the expansion). The build writes it into the meta record of the data files
("acronyms"), so the web search (web/structure-search.js) reads the same
glossary.

Light module (no PyMuPDF): the build applies it once at the end, after
every lookup keyed by the printed name (structure notes, websites, geocode
overrides...), so the transcribed CSVs keep the printed names.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from paths import ACRONYMS_FILE

T = TypeVar("T")

# Separators folded to a space: hyphens and apostrophes, so « médico
# psychologique » and « d’accueil » match « médico-psychologique » and
# « d'accueil ».
FOLDED_SPACE = "-‐’'`"
# The separators between an acronym and its spelled form printed next to it
# (« HAD - Hospitalisation à domicile », « Unité ... temps plein UHTP »).
NEXT_TO = r"(?:\s*[-–:]\s*|\s+)"


@dataclass(frozen=True)
class Acronym:
    """A row of data/acronyms.csv."""

    acronym: str
    expansion: str
    variants: tuple[str, ...]
    alone: bool
    source: str


def fold(text: str) -> str:
    """
    Lower case ASCII text of the same length, character by character, so a
    match on it is a span of the text.

    >>> fold("Centre Médico-Psychologique d’Orsay")
    'centre medico psychologique d orsay'
    """
    return "".join(" " if c in FOLDED_SPACE else unicodedata.normalize("NFKD", c)[0].lower()[0] for c in text)


def read_acronyms(path: Path = ACRONYMS_FILE) -> list[Acronym]:
    """
    The rows of data/acronyms.csv.

    Parameters
    ----------
    path : Path
        CSV with the columns acronym, expansion, variants (other spellings
        of the expansion, "|"-separated), alone ("yes" when a spelled form
        alone becomes the acronym: « Hôpital de jour Les Arbres » becomes
        « HDJ (hôpital de jour) Les Arbres »; "no" for HJ, whose spelled
        form is HDJ's, and for the CMPEA, CMPE and CMPIJ, which stay a
        « CMP (centre médico-psychologique) pour enfants » unless printed
        so) and source (official page giving the expansion of the acronym
        of one establishment, empty for the acronyms of a kind of
        structure).

    Returns
    -------
    list[Acronym]
        E.g. ``[Acronym("CMP", "centre médico-psychologique", (), True, ""), ...]``.

    Raises
    ------
    ValueError
        On an acronym listed twice, not in upper case, an expansion not
        starting in lower case, an alone value not "yes" nor "no", or a
        spelled form becoming two acronyms.
    """
    with path.open(encoding="utf-8", newline="") as f:
        raw = list(csv.DictReader(f))
    rows = [Acronym(r["acronym"], r["expansion"], tuple(v for v in r["variants"].split("|") if v), r["alone"] == "yes", r["source"]) for r in raw]
    seen, alone = set(), set()
    for r, a in zip(raw, rows):
        spelled = {fold(f) for f in (a.expansion, *a.variants)} if a.alone else set()
        if a.acronym in seen or not re.fullmatch(r"[A-Z]{2,}", a.acronym) or not a.expansion[:1].islower() or r["alone"] not in ("yes", "no") or spelled & alone:
            raise ValueError(f"{path.name}: bad or repeated row {a.acronym!r} {a.expansion!r}")
        seen.add(a.acronym)
        alone |= spelled
    return rows


GLOSSARY = read_acronyms()


def _spelled(forms: list[str]) -> str:
    """Pattern on fold() text of any of the spelled forms, whole words."""
    return "|".join(r"\s+".join(re.escape(w) for w in fold(f).split()) for f in forms)


def _patterns(glossary: list[Acronym]) -> list[tuple[Acronym, list[tuple[re.Pattern, bool, bool]], re.Pattern]]:
    """
    Per acronym: the patterns on fold() text of its forms with their own
    rule (expansion after the acronym, acronym in parentheses after the
    spelled form, both next to each other, spelled form alone), each with
    whether it ends inside the parentheses of the expansion and whether it
    holds the acronym, and the pattern of the bare acronym on the text
    itself (case-sensitive, not « CMP-EA », a CMPEA).
    """
    out = []
    for a in glossary:
        s, low = _spelled([a.expansion, *a.variants]), a.acronym.lower()
        pats = [
            # « CMP (centre médico-psychologique pour adultes) »: the
            # parenthesis stays open, its end is kept.
            (re.compile(rf"\b{low}\s*\(\s*(?:{s})\b"), True, True),
            (re.compile(rf"\b(?:{s})\s*\(\s*{low}\s*\)"), False, True),
            (re.compile(rf"\b{low}{NEXT_TO}(?:{s})\b|\b(?:{s}){NEXT_TO}{low}\b"), False, True),
        ]
        if a.alone:
            pats.append((re.compile(rf"\b(?:{s})\b"), False, False))
        out.append((a, pats, re.compile(rf"\b{a.acronym}\b(?!-(?:EA|E|A|IJ|I)\b)")))
    return out


PATTERNS = _patterns(GLOSSARY)


def depths(text: str) -> list[int]:
    """
    Parenthesis depth before each character.

    >>> depths("a (b) c")
    [0, 0, 0, 1, 1, 0, 0]
    """
    out, d = [], 0
    for c in text:
        out.append(d)
        d += (c == "(") - (c == ")" and d > 0)
    return out


def expand_acronyms(name: str) -> str:
    """
    A structure name with its acronyms written « CMP (centre
    médico-psychologique) », once per name: the first acronym or spelled
    form is rewritten, a later « (CMP) » dropped, other later copies kept.
    The words inside parentheses are left as they are, so no parenthesis
    is nested (« Centre de jour (HDJ et CATTP) »). Idempotent.

    Parameters
    ----------
    name : str
        A printed structure name.

    Returns
    -------
    str
        The name with uniform acronyms.

    Examples
    --------
    >>> expand_acronyms("Centre Médico-Psychologique Adultes Javel")
    'CMP (centre médico-psychologique) Adultes Javel'
    >>> expand_acronyms("CMP Javel")
    'CMP (centre médico-psychologique) Javel'
    >>> expand_acronyms("Centre médico-psychologique (CMP) de Laval")
    'CMP (centre médico-psychologique) de Laval'
    >>> expand_acronyms("Unité Médico-Psychologique pour Adolescents (UMPA), hospitalisation complète")
    'UMPA (unité médico-psychologique pour adolescents), hospitalisation complète'
    >>> expand_acronyms("CATTP Rochefort")
    "CATTP (centre d'accueil thérapeutique à temps partiel) Rochefort"
    >>> expand_acronyms("CMP-CATTP Javel")
    "CMP (centre médico-psychologique) - CATTP (centre d'accueil thérapeutique à temps partiel) Javel"
    >>> expand_acronyms("Hôpital de jour « La Pomme » (HDJ), centre de pédopsychiatrie")
    'HDJ (hôpital de jour) « La Pomme », centre de pédopsychiatrie'
    >>> expand_acronyms("HAD - Hospitalisation à Domicile")
    'HAD (hospitalisation à domicile)'
    >>> expand_acronyms("CMP (Centre Médico-Psychologique pour Adultes) du CH de Laval")
    'CMP (centre médico-psychologique pour Adultes) du CH (centre hospitalier) de Laval'
    >>> expand_acronyms("Centre de jour polaire (HDJ et CATTP)"), expand_acronyms("HJ Les Arbres")
    ('Centre de jour polaire (HDJ et CATTP)', 'HJ (hôpital de jour) Les Arbres')
    >>> expand_acronyms("CENTRE HOSPITALIER SUD FRANCILIEN - GHT ÎLE-DE-FRANCE SUD")
    'CHSF (centre hospitalier Sud francilien) - GHT (groupement hospitalier de territoire) ÎLE-DE-FRANCE SUD'
    >>> all(expand_acronyms(expand_acronyms(n)) == expand_acronyms(n) for n in ("CMP Javel", "CMP-CATTP Javel", "HAD - Hospitalisation à Domicile"))
    True
    """
    folded, depth = fold(name), depths(name)
    # Candidate rewrites (start, end, acronym, keeps the parenthesis open)
    # starting outside parentheses; the longest win, then the first.
    cands = []
    for a, pats, bare in PATTERNS:
        for pat, open_, holds in pats:
            for m in pat.finditer(folded):
                # The acronym printed in upper case, not a lower case word.
                if not holds or bare.search(name, m.start(), m.end()):
                    cands.append((m.start(), m.end(), a, open_))
        cands += [(m.start(), m.end(), a, False) for m in bare.finditer(name)]
    chosen, taken = {}, [False] * len(name)
    for start, end, a, open_ in sorted(cands, key=lambda c: (c[0] - c[1], c[0])):
        if depth[start] or any(taken[start:end]):
            continue
        taken[start:end] = [True] * (end - start)
        # Once per name: the first of each acronym.
        if a.acronym not in chosen or start < chosen[a.acronym][0]:
            chosen[a.acronym] = (start, end, f"{a.acronym} ({a.expansion}" + ("" if open_ else ")"))
    edits = list(chosen.values())
    for acro, (start, end, _) in chosen.items():
        # A later « (CMP) » repeats the acronym now spelled out.
        edits += [(m.start(), m.end(), "") for m in re.finditer(rf"\s*\(\s*{acro}\s*\)", name) if m.start() >= end]
    out, pos = [], 0
    for start, end, text in sorted(edits):
        if start < pos:
            continue
        out.append(name[pos:start] + text)
        pos = end
        # « CMP-CATTP », « CMP/CATTG »: spaced between two acronyms.
        if text.endswith(")") and (m := re.match(r"[-/](?=[A-Z])", name[pos:])):
            out.append(f" {m.group(0)} ")
            pos += 1
    return "".join(out) + name[pos:]


def expand_names(records: list[dict]) -> int:
    """
    Write uniform acronyms into the structure names (expand_acronyms).

    The name "n" and the "site" heading are shown as names; the aliases
    "al" stay as printed, they are quoted from the GHU Paris guide.

    Parameters
    ----------
    records : list[dict]
        Sectors and units, each with "st" structures, changed in place.

    Returns
    -------
    int
        Names changed.

    Examples
    --------
    >>> rec = {"st": [{"n": "CMP Javel", "site": "CMP Centre Eugène Millon"}, {"n": "Atelier thérapeutique"}]}
    >>> expand_names([rec]), [(s["n"], s.get("site")) for s in rec["st"]]
    (2, [('CMP (centre médico-psychologique) Javel', 'CMP (centre médico-psychologique) Centre Eugène Millon'), ('Atelier thérapeutique', None)])
    """
    changed = 0
    for rec in records:
        for s in rec.get("st", []):
            for key in ("n", "site"):
                if key in s:
                    new = expand_acronyms(s[key])
                    changed += new != s[key]
                    s[key] = new
    return changed


def expand_keys(table: dict[tuple[str, str, str], T]) -> dict[tuple[str, str, str], T]:
    """
    Key a data file by built names: its (code, printed name, address) keys
    (structure notes, geocoding overrides) are matched by the build before
    expand_names, and by the tests on the built data after it.

    Examples
    --------
    >>> expand_keys({("75G16", "CMP Javel", ""): 1})
    {('75G16', 'CMP (centre médico-psychologique) Javel', ''): 1}
    """
    return {(code, expand_acronyms(name), address): value for (code, name, address), value in table.items()}


def glossary_meta(glossary: list[Acronym] = GLOSSARY) -> dict[str, str]:
    """
    The glossary of the meta record ("acronyms"), for the web search.

    >>> glossary_meta()["CMP"]
    'centre médico-psychologique'
    """
    return {a.acronym: a.expansion for a in glossary}
