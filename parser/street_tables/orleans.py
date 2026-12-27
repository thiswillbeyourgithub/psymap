"""
Streets of Orléans (EPSM du Loiret, data/streets-orleans.csv), whose label
parser also reads those of Lille, Roubaix and Tarbes.
"""

import re

from .common import mulhouse_qualifier
from .rouen import rouen_label

# Orléans options misread by orleans_label as written: two sides in one.
ORLEANS_FIXES = {
    "FIL SOIE (du) à partir des n° 145 et 124": "FIL SOIE (du) IMPAIR à partir du n° 145 PAIR à partir du n° 124",
    "FIL SOIE (du) jusqu’aux n° 143 et 122": "FIL SOIE (du) IMPAIR jusqu’au n° 143 PAIR jusqu’au n° 122",
    "MARNE (Av, de la Marne)": "MARNE (Av de la)",
    "BERAULT (All, Nicole)": "BERAULT (All Nicole)",
    "BEREGOVOY (All, Pierre)": "BEREGOVOY (All Pierre)",
    "MASSE (et Cité, et Venelle)": "MASSE (rue, Cité et Venelle)",
    "MESSE (rue de la, et sentier de la)": "MESSE (rue et sentier de la)",
}
# The numbers of an Orléans option, rewritten for mulhouse_qualifier.
ORLEANS_NUMBERS = (
    (re.compile(r"\bn° ?0*", re.IGNORECASE), ""),
    (re.compile(r"à partir d(?:u|es) (\d+)"), r"\1 à fin"),
    (re.compile(r"jusqu[’']aux? (\d+)"), r"début à \1"),
    (re.compile(r"du (\d+) au (\d+)"), r"\1 à \2"),
)


def orleans_label(raw: str) -> list[tuple[str, str]]:
    """
    The (label, qualifier) of a street option of the Orléans tool, one per
    street type.

    The options read "NAME (type article first name) numbers" like the Tours
    ones, several types sharing a name like the Rouen ones (rouen_label);
    "(et place)" is the street and the place. A tail without numbers nor
    parity (the side of a towpath, "Sur Orléans") is kept as written.

    >>> orleans_label("ZAY (Avenue Jean) PAIR du n° 8 au 20"), orleans_label("BIGNON (du)PAIR")
    ([('Jean Zay avenue', 'Pairs 8 > 20')], [('Bignon', 'PAIRS')])
    >>> orleans_label("AMBERT (d’) IMPAIR à partir du n° 69"), orleans_label("BELLEBAT (de) PAIR du n°02 au n°26")
    ([('Ambert', 'Impairs 69 > Fin')], [('Bellebat', 'Pairs 2 > 26')])
    >>> orleans_label("BARRIERE SAINT MARC (de la) PAIR jusqu’aux n°46")
    [('Barriere Saint Marc', 'Pairs 1 > 46')]
    >>> orleans_label("FIL SOIE (du) à partir des n° 145 et 124")
    [('Fil Soie', 'Impairs 145 > Fin - Pairs 124 > Fin')]
    >>> orleans_label("ALBANAIS (et passage, des)"), orleans_label("CHAMP SAINT MARC (pl et ven, du)")
    ([('Albanais rue', ''), ('Albanais passage', '')], [('Champ Saint Marc place', ''), ('Champ Saint Marc venelle', '')])
    >>> orleans_label("CHATEAU GAILLARD (et imp, du) à partir du N°20"), orleans_label("HALAGE (Chemin de) Sur Orléans")
    ([('Chateau Gaillard rue', '20 > Fin'), ('Chateau Gaillard impasse', '20 > Fin')], [('Halage chemin', 'Sur Orléans')])
    >>> orleans_label("TROYAT (rue Henri)"), orleans_label("NOTRE DAME"), orleans_label("CURIE (Pierre et Marie)")
    ([('Henri Troyat rue', '')], [('Notre Dame', '')], [('Pierre et Marie Curie', '')])
    """
    name, _, rest = ORLEANS_FIXES.get(raw, raw).partition("(")
    inner, _, tail = rest.partition(")")
    # "(et passage, des)": "rue, passage des".
    inner = re.sub(r",\s*(?=(?:de la|de l’|des|du|de|d’)\s*$)", " ", re.sub(r"^\s*et\b", "rue,", inner))
    numbers = tail.strip()
    if re.search(r"\d|pair", numbers, re.IGNORECASE):
        for pattern, repl in ORLEANS_NUMBERS:
            numbers = pattern.sub(repl, numbers)
        numbers = mulhouse_qualifier(numbers)
    return [(label, numbers) for label, _ in rouen_label(f"{name}({inner})" if rest else name)]
