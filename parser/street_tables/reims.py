"""
Streets of Reims (EPSM de la Marne, data/streets-reims.csv).
"""

import re

from .tours import tours_label

# "impair(1-27)", "pair(2)" or a lone "pair" in a street of the Reims list,
# the range sometimes spelled "(1 7)" or cut short ("pair(196-3(rue").
REIMS_PARITY_RE = re.compile(r"\b(impair|pair)\s*(?:\((\d+)(?:[- ](\d+))?\)?)?")


def reims_label(raw: str) -> tuple[str, str]:
    """
    The label and qualifier of a street of the Reims list.

    The house numbers sit between the name and the type, as parities with
    an optional range; they become a Montreuil-style qualifier. A range
    ending below its start is cut short: it runs to the end of the street.

    Examples
    --------
    >>> reims_label("Augustins impair(1-27) pair(2-20) (rue des)")
    ('Augustins rue', 'Impairs 1 > 27 - Pairs 2 > 20')
    >>> reims_label("Belges impair(boulevard des)"), reims_label("Brébant  pair(2) (avenue)")
    (('Belges boulevard', 'IMPAIRS'), ('Brébant avenue', 'Pairs 2 > 2'))
    >>> reims_label("Abbé de L'Epée (rue)")
    ("Abbé de l'Epée rue", '')
    >>> reims_label("Louvois  pair(62-98)&(146-152) (rue de)")
    ('Louvois rue', 'Pairs 62 > 98 - Pairs 146 > 152')
    >>> reims_label("Gerbert impair(1 7) pair(2 30) (rue)")
    ('Gerbert rue', 'Impairs 1 > 7 - Pairs 2 > 30')
    >>> reims_label("Paul Vaillant Couturier impair(169-251) pair(196-3(rue)")
    ('Paul Vaillant Couturier rue', 'Impairs 169 > 251 - Pairs 196 > Fin')
    """
    raw = re.sub(r"\b(impair|pair)(\([^)]*\))&\(", r"\1\2 \1(", raw)
    parts = []
    for parity, first, last in REIMS_PARITY_RE.findall(raw):
        word = "Impairs" if parity == "impair" else "Pairs"
        end = "Fin" if last and int(last) < int(first) else last or first
        parts.append(f"{word} {first} > {end}" if first else word.upper())
    label, _ = tours_label(REIMS_PARITY_RE.sub(" ", raw))
    return label, " - ".join(parts)
