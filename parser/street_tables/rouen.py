"""
Streets of Rouen (CH du Rouvray, data/streets-rouen.csv), whose label parser
also reads those of Le Mans and Orléans.
"""

import re

from .common import _kind
from .tours import tours_label

# Rouen streets misread by rouen_label as written.
ROUEN_FIXES = {"Enfer d’) Impasse": "Enfer (impasse d’)", "Verdi (Guiseppe) (rue)": "Verdi (rue Guiseppe)"}
# The separator of the street types of a Rouen street ("Abbé Colas (impasse, rue)").
ROUEN_TYPES_RE = re.compile(r",\s*|\s+et\s+")


def rouen_qualifier(tail: str) -> str:
    """
    The Montreuil-style qualifier of the house numbers after a Rouen street.

    A range alone covers both sides; ranges together have the parity of
    their first number, the side they give. "et suivants" is up to the end.

    >>> rouen_qualifier(""), rouen_qualifier("Impairs"), rouen_qualifier("1 à 5"), rouen_qualifier("70 et suivants")
    ('', 'IMPAIRS', '1 > 5', '70 > Fin')
    >>> rouen_qualifier("1 à 67 et 2 à 68"), rouen_qualifier("1 à 35 2 à 60")
    ('Impairs 1 > 67 - Pairs 2 > 68', 'Impairs 1 > 35 - Pairs 2 > 60')
    >>> rouen_qualifier("101, 106 et suiv")
    'Impairs 101 > Fin - Pairs 106 > Fin'
    """
    t = " ".join(tail.lower().split())
    if t in ("pairs", "impairs"):
        return t.upper()
    ranges, end = [], ""
    # Read backwards: "101, 106 et suiv" is 101 to the end too.
    for first, last in reversed(re.findall(r"(\d+)(?: ?à ?(\d+|fin))?", re.sub(r" et suiv\w*", " à fin", t))):
        end = last or end or first
        ranges.insert(0, (first, end.capitalize()))
    if len(ranges) == 1:
        return f"{ranges[0][0]} > {ranges[0][1]}"
    return " - ".join(f"{'Impairs' if int(a) % 2 else 'Pairs'} {a} > {b}" for a, b in ranges)


def rouen_label(raw: str) -> list[tuple[str, str]]:
    """
    The (label, qualifier) of a street of the Rouen list, one per street type.

    The streets read "Name (type article)" then the house numbers when cut,
    like the Tours options; a parenthesis naming several types gives a
    label for each.

    >>> rouen_label("Abbé Colas (impasse, rue)")
    [('Abbé Colas impasse', ''), ('Abbé Colas rue', '')]
    >>> rouen_label("Tilleuls (imp., sente, rue des)"), rouen_label("Grande Mesure (passage et rue de la,)")
    ([('Tilleuls impasse', ''), ('Tilleuls sente', ''), ('Tilleuls rue', '')], [('Grande Mesure passage', ''), ('Grande Mesure rue', '')])
    >>> rouen_label("Beauvoisine (rue) 1 à 67 et 2 à 68"), rouen_label("Alsace Lorraine")
    ([('Beauvoisine rue', 'Impairs 1 > 67 - Pairs 2 > 68')], [('Alsace Lorraine', '')])
    >>> rouen_label("Enfer d’) Impasse"), rouen_label("Jules Massenet (rue"), rouen_label("Aître St Maclou (pl. de l’)")
    ([('Enfer impasse', '')], [('Jules Massenet rue', '')], [('Aître St Maclou place', '')])
    >>> rouen_label("Bataille (Allée et place Georges)")
    [('Georges Bataille allée', ''), ('Georges Bataille place', '')]
    >>> rouen_label("Porte des Champs (avenue,"), rouen_label("Ours (rue aux)")
    ([('Porte des Champs avenue', '')], [('Ours rue', '')])
    """
    name, _, rest = ROUEN_FIXES.get(raw, raw).partition("(")
    inner, _, tail = rest.partition(")")
    inner = inner.strip(" ,")
    parts = [p for p in ROUEN_TYPES_RE.split(inner) if p]
    if len(parts) < 2 or not all(_kind(p)[0] for p in parts):
        parts = [inner]
    else:
        # The first name after the last type is that of all ("Allée et place Georges").
        given = _kind(parts[-1])[1]
        parts = [p if _kind(p)[1] else f"{p} {given}" for p in parts]
    numbers = rouen_qualifier(tail)
    return [(tours_label(f"{name}({p})" if rest else name)[0], numbers) for p in parts]


def rouen_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, int]]:
    """
    The rows of data/streets-rouen.csv as (label, qualifier, adult sector,
    child sector, page), without the repeats of a street ("Tilleuls (rue
    des)" and "Tilleuls (imp., sente, rue des)" both give "Tilleuls rue").
    """
    streets = {
        (*street, r["adulte"], r["enfant"]): int(r["page"]) for r in reversed(rows) for street in rouen_label(r["voie"])
    }
    return [(*street, page) for street, page in reversed(streets.items())]
