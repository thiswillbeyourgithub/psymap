"""
Streets of Dijon (PTSM 21, data/streets-dijon.csv).
"""

import re

from .common import mulhouse_qualifier
from .rouffach import ROUFFACH_TYPES, rouffach_label

# House numbers at the end of a street of the PTSM 21 site ("Pairs 44 à
# fin", "Impairs", "16 à 30", a lone "16"), but in the names ending in a
# number.
DIJON_NUMBERS_RE = re.compile(r" ((?:[Ii]mpairs|[Pp]airs)(?: \d+(?: à (?:\d+|fin))?)?|\d+(?: à (?:\d+|fin))?)$")
DIJON_NUMBERED_NAMES = ("MAI 1945", "DEPARTEMENTALE 905")
# Abbreviated and glued type words of the site ("R. ", "RUEMOREL RETZ",
# "PLACETRENTE OCTOBRE"), spelled out.
DIJON_FIXES = (
    (r"^R\. ", "RUE "), (r"^IMP\. ?", "IMPASSE "), (r"^(AVENUE|IMPASSE)\.", r"\1 "), (r"^RUE(?!LLE)(?=\S)", "RUE "),
    (r"^PLACE(?=TRENTE)", "PLACE "), (r"^ROND-POINT(?=\S)", "ROND-POINT "), (r"\bCARD\.", "CARDINAL "),
)
DIJON_TYPES = {
    **ROUFFACH_TYPES, "ROND-POINT": "rond-point", "PETITE RUE": "petite rue", "PROMENADE": "promenade", "COURS": "cours",
    "RUELLE": "ruelle", "ESPLANADE": "esplanade", "REMPART": "rempart", "MONTEE": "montée", "ECHANGEUR": "échangeur",
    "ESPACE": "espace",
}


def dijon_split(raw: str) -> tuple[str, str]:
    """
    The name and house numbers of a street of the PTSM 21 site, the name
    with its type spelled out and without the words the site repeats
    ("RUE LA LA FONTAINE").

    >>> dijon_split("RUE DES PERRIERES Pairs 44 à fin"), dijon_split("RUE LA LA FONTAINE")
    (('RUE DES PERRIERES', 'Pairs 44 à fin'), ('RUE LA FONTAINE', ''))
    >>> dijon_split("ROND-POINT DU HUIT MAI 1945"), dijon_split("RUEVANNERIE Pairs 2 à 78")
    (('ROND-POINT DU HUIT MAI 1945', ''), ('RUE VANNERIE', 'Pairs 2 à 78'))
    >>> dijon_split("IMPASSE.CARD.PETIT DE PETIT DE JULLEVILLE"), dijon_split("RUE DU PONT DES PONT DES TANNERIES")
    (('IMPASSE CARDINAL PETIT DE JULLEVILLE', ''), ('RUE DU PONT DES TANNERIES', ''))
    """
    m = None if raw.endswith(DIJON_NUMBERED_NAMES) else DIJON_NUMBERS_RE.search(raw)
    name, numbers = (raw[:m.start()], m.group(1)) if m else (raw, "")
    for pattern, spelled in DIJON_FIXES:
        name = re.sub(pattern, spelled, name)
    return re.sub(r"\b(.+) \1\b", r"\1", " ".join(name.split())), numbers


def dijon_label(raw: str) -> list[tuple[str, str]]:
    """
    The label and qualifier of a street of the PTSM 21 site (Dijon), in a
    list for street_rows.

    >>> dijon_label("RUE DES PERRIERES Pairs 44 à fin"), dijon_label("BOULEVARD DES CLOMIERS Impairs")
    ([('Perrieres rue', 'Pairs 44 > Fin')], [('Clomiers boulevard', 'IMPAIRS')])
    >>> dijon_label("RUE CHARLES OURSEL 16 à 30"), dijon_label("PETITE RUE DE LA MONNAIE")
    ([('Charles Oursel rue', '16 > 30')], [('Monnaie petite rue', '')])
    """
    name, numbers = dijon_split(raw)
    return [(rouffach_label(name, DIJON_TYPES)[0], mulhouse_qualifier(f" {numbers}") if numbers else "")]
