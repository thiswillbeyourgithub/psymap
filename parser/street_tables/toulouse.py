"""
Streets of Toulouse (CH Gérard Marchant, data/streets-toulouse.csv), the
adult and child segments matched.
"""

import re
import unicodedata
from collections import defaultdict

from .common import _title

# Street type abbreviations of the Toulouse segments (those of the FANTOIR
# file), with their spelling in the labels.
TOULOUSE_TYPES = {
    "ALL": "allée", "AV": "avenue", "BD": "boulevard", "CHE": "chemin", "CHEM": "chemin", "CITE": "cité",
    "CRS": "cours", "ESP": "esplanade", "FG": "faubourg", "IMP": "impasse", "PASS": "passage", "PAS": "passage",
    "PL": "place", "PLE": "placette", "PONT": "pont", "PORT": "port", "PROM": "promenade", "QU": "quai",
    "QUAI": "quai", "RES": "résidence", "RPT": "rond-point", "RTE": "route", "RUE": "rue", "SQ": "square",
    "TRA": "traverse", "VOIE": "voie", "SEN": "sentier", "PARC": "parc", "PTR": "petite rue",
    "LOT": "lotissement", "HAM": "hameau", "MAIL": "mail", "CAR": "carrefour", "COUR": "cour",
    "BRE": "barrière", "DSC": "descente", "RAMPE": "rampe", "ESPA": "esplanade", "BOULEVARD": "boulevard",
    # Spellings of the child segments, and typos.
    "ALLEE": "allée", "ALLE": "allée", "ALLLEE": "allée", "AVENUE": "avenue", "CHEMIN": "chemin",
    "IMPASSE": "impasse", "PLACE": "place", "PASSAGE": "passage", "ROUTE": "route",
}
# The same in the Toulouse segments, where the apostrophe is lost ("DE L  YSER").
TOULOUSE_ARTICLE_RE = re.compile(r"^(?:DE LA|DE L|DES|DU|DE|D|L|LA|LE|LES)(?: |$)")


def toulouse_label(raw: str) -> str:
    """
    The label of a street of the Toulouse segments.

    They read "TYPE ARTICLE GIVEN  NAME" (two spaces before the name, the
    word the tool searches); the label puts the type last, without the
    article, like the Psycom indexes.

    >>> toulouse_label("ALL DE  BRIENNE"), toulouse_label("RUE DE LOMENIE DE  BRIENNE")
    ('Brienne allée', 'Lomenie de Brienne rue')
    >>> toulouse_label("ALL DU DR LEJZER L  ZAMENHOF"), toulouse_label("RUE DE L  YSER")
    ('Dr Lejzer l Zamenhof allée', 'Yser rue')
    >>> toulouse_label("RUE  ZACHARIE"), toulouse_label("IMP DES  ZINNIAS")
    ('Zacharie rue', 'Zinnias impasse')
    """
    head, _, name = raw.partition("  ")
    if not name:
        head, name = "", head
    kind, _, given = head.partition(" ")
    if kind not in TOULOUSE_TYPES:
        kind, given = "", head
    given = TOULOUSE_ARTICLE_RE.sub("", given, count=1)
    full = " ".join(w for w in (_title(given), _title(" ".join(name.split()))) if w)
    # A word kept in lower case at the start ("DE LOMENIE": "de Lomenie") is capitalized.
    full = full[:1].upper() + full[1:]
    return f"{full} {TOULOUSE_TYPES[kind]}" if kind else full


def toulouse_key(voie: str) -> str:
    """
    The key matching the adult and child spellings of a Toulouse street.

    Upper case without accents nor punctuation, the type word in full, a
    repeated end once (the child segments repeat the searched name).

    >>> toulouse_key("ALL DU PERE RENE DE  NAUROIS"), toulouse_key("ALL DU PÈRE RENE DE NAUROIS NAUROIS")
    ('allée DU PERE RENE DE NAUROIS', 'allée DU PERE RENE DE NAUROIS')
    >>> toulouse_key("ALLEE NICOLE CASTAN CASTAN "), toulouse_key("RUE D'AUBUISSON D'AUBUISSON")
    ('allée NICOLE CASTAN', 'rue D AUBUISSON')
    """
    plain = "".join(c for c in unicodedata.normalize("NFD", voie.upper()) if unicodedata.category(c) != "Mn")
    words = re.sub(r"[^A-Z0-9 ]", " ", plain).split()
    if words:
        words[0] = TOULOUSE_TYPES.get(words[0], words[0])
    while True:
        k = next((k for k in range(len(words) // 2, 0, -1) if words[-k:] == words[-2 * k : -k]), 0)
        if not k:
            return " ".join(words)
        words = words[:-k]


def split_range(first: int, last: int, segments: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """
    The house numbers first to last cut along other segments of the street,
    as (first, last, their CMP).

    The numbers no segment covers take the CMP of the street when all its
    segments have the same, or of the segments on both sides when they have
    the same, else "".

    >>> split_range(1, 43, [(25, 60, "41"), (1, 20, "39")])
    [(1, 20, '39'), (21, 24, ''), (25, 43, '41')]
    >>> split_range(1, 43, [(25, 60, "39"), (1, 20, "39"), (61, 99, "41")])
    [(1, 20, '39'), (21, 24, '39'), (25, 43, '39')]
    >>> split_range(1, 50, [(1, 20, "39")]), split_range(5, 9, [])
    ([(1, 20, '39'), (21, 50, '39')], [(5, 9, '')])
    """
    out, pos = [], first
    for de, a, cmp in sorted(segments):
        x, y = max(first, de), min(last, a)
        if x > y:
            continue
        if x > pos:
            out.append((pos, x - 1, ""))
        out.append((x, y, cmp))
        pos = max(pos, y + 1)
    if pos <= last:
        out.append((pos, last, ""))
    street = {cmp for *_, cmp in segments}
    for i, (de, a, cmp) in enumerate(out):
        if cmp:
            continue
        sides = {out[j][2] for j in (i - 1, i + 1) if 0 <= j < len(out)}
        if len(street) == 1:
            out[i] = (de, a, next(iter(street)))
        elif len(sides) == 1 and "" not in sides and i not in (0, len(out) - 1):
            out[i] = (de, a, sides.pop())
    return out


def _numbers(r: dict[str, str]) -> tuple[int, int]:
    """The house numbers of a Toulouse segment in order (11 adult ones read "34 à 2")."""
    de, a = sorted((int(r["de"]), int(r["a"])))
    return de, a


def toulouse_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """
    The rows of data/streets-toulouse.csv as (label, qualifier, adult CMP,
    child CMP, page), the page being the name the tool searches.

    The adult segments are cut along the child segments of the same street
    (toulouse_key, else the only child street with the same type and last
    word). The numbers without child segment take the CMP of the street's
    child segments when they agree (split_range), else an empty child CMP.

    >>> toulouse_rows([
    ...     {"public": "adulte", "voie": "ALL DE  BRIENNE", "de": "1", "a": "43", "cmp": "45"},
    ...     {"public": "enfant", "voie": "ALLEE DE BRIENNE BRIENNE", "de": "1", "a": "20", "cmp": "39"},
    ...     {"public": "enfant", "voie": "ALLEE DE BRIENNE BRIENNE", "de": "30", "a": "60", "cmp": "41"},
    ... ])  # doctest: +NORMALIZE_WHITESPACE
    [('Brienne allée', '1 > 20', '45', '39', 'BRIENNE'), ('Brienne allée', '21 > 29', '45', '', 'BRIENNE'),
     ('Brienne allée', '30 > 43', '45', '41', 'BRIENNE')]
    """
    child: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
    for r in rows:
        if r["public"] == "enfant":
            child[toulouse_key(r["voie"])].append((*_numbers(r), r["cmp"]))
    ends: dict[tuple[str, str], set[str]] = defaultdict(set)
    for k in child:
        ends[k.split()[0], k.split()[-1]].add(k)
    out = []
    for r in rows:
        if r["public"] != "adulte":
            continue
        voie = r["voie"].strip()
        k = toulouse_key(voie)
        if k not in child and len(near := ends.get((k.split()[0], k.split()[-1]), ())) == 1:
            k = next(iter(near))
        label, name = toulouse_label(voie), " ".join((voie.partition("  ")[2] or voie).split())
        for de, a, cmp in split_range(*_numbers(r), child.get(k, [])):
            out.append((label, f"{de} > {a}", r["cmp"], cmp, name))
    return out
