"""
Streets of Le Mans (EPSM de la Sarthe, data/streets-lemans.csv).
"""

import re

from .rouen import rouen_label

# Le Mans streets misread by lemans_label as written.
LEMANS_FIXES = {"COCHEREAUX (IMPASSE et DES)": "COCHEREAUX (IMPASSE DES)"}
# The road number some Le Mans streets end with ("TOURS (ROUTE DE) (D338)").
LEMANS_ROAD_RE = re.compile(r"\s*\([A-Z]+\d+\w*\)$")


def lemans_label(raw: str) -> list[tuple[str, str]]:
    """
    The (label, qualifier) of a street option of the Le Mans tool, one per
    street type.

    The options read "NAME (TYPE ARTICLE)" in capitals, like the Rouen list
    (rouen_label), several types sharing a name, some followed by their
    road number.

    >>> lemans_label("11 NOVEMBRE (RUE DU)"), lemans_label("ARGONNE (RUE DE L')")
    ([('11 Novembre rue', '')], [('Argonne rue', '')])
    >>> lemans_label("TOURS (ROUTE DE) (D338)"), lemans_label("FANIERE (ROUTE DE  LA)")
    ([('Tours route', '')], [('Faniere route', '')])
    >>> lemans_label("LUXEMBOURG (ALLEE, PLACE et RUE DU)")
    [('Luxembourg allée', ''), ('Luxembourg place', ''), ('Luxembourg rue', '')]
    >>> lemans_label("COCHEREAUX (IMPASSE et DES)"), lemans_label("FRANCOIS DE MALHERBE (RUE)")
    ([('Cochereaux impasse', '')], [('Francois de Malherbe rue', '')])
    """
    return rouen_label(LEMANS_ROAD_RE.sub("", LEMANS_FIXES.get(raw, raw)))
