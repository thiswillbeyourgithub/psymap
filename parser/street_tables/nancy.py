"""
Streets of Nancy (CPN, data/streets-nancy.csv).
"""

import re

from .common import mulhouse_qualifier, type_last



def nancy_label(raw: str) -> tuple[str, str]:
    """
    The label and qualifier of a street of the Nancy tool, which reads
    "Type article name", then " - " and its house numbers if the street is cut.

    >>> nancy_label("Rue de l'Abbé Didelot"), nancy_label("Place Stanislas"), nancy_label("Grande Rue")
    (('Abbé Didelot rue', ''), ('Stanislas place', ''), ('Grande Rue', ''))
    >>> nancy_label("Avenue de Boufflers - N° impairs du N°53 à 271"), nancy_label("Rue Sellier - N°2 à 14")
    (('Boufflers avenue', 'Impairs 53 > 271'), ('Sellier rue', '2 > 14'))
    >>> nancy_label("Cardinal Mathieu - n°27 (impasse)")
    ('Cardinal Mathieu', '27 > 27')
    """
    name, _, numbers = " ".join(raw.split()).partition(" - ")
    qualifier = mulhouse_qualifier(re.sub(r"\bdu\b", "", numbers)) if numbers else ""
    return type_last(name) or name, qualifier


def nancy_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """The rows of data/streets-nancy.csv as (label, qualifier, CMP page, "", CMP page)."""
    return [(*nancy_label(r["voie"]), r["cmp"], "", r["cmp"]) for r in rows]
