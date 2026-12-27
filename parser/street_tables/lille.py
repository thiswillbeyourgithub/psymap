"""
Streets of Lille and Roubaix (GHT Psychiatrie Nord-Pas-de-Calais,
data/streets-lille.csv, data/streets-roubaix.csv).
"""

from .orleans import orleans_label

# Options of the GHT Psychiatrie NPDC tool whose numbers orleans_label misreads.
GHT_FIXES = {
    "Bonpain (rue de l'abbé) n° 138-142 à 174": "Bonpain (rue de l'abbé) n° 138 à 174",
    "Brandt Willy (avenue) - Euralille": "Brandt Willy (avenue) Euralille",
    "Delory Gustave (avenue) du n° 1 à 107 - côté pair de 2 à 250": "Delory Gustave (avenue) du n° 1 à 107 et du n° 2 au n° 250",
    "Delory Gustave (avenue) du n° 109 à 319 - côté pair de 252 et +": "Delory Gustave (avenue) du n° 109 à 319 et à partir du n° 252",
    "Jouffroy (rue de) partir du n° 188": "Jouffroy (rue de) à partir du n° 188",
}


def ght_label(raw: str) -> list[tuple[str, str]]:
    """
    The (label, qualifier) of a street option of the GHT Psychiatrie NPDC
    tool (Lille, Roubaix), one per street type.

    The options read like the Orléans ones (orleans_label), but the sides of
    a cut street come without parity: "n° 1 à 67 et n° 2 à 88" is the odd
    side to 67 and the even one to 88, "à partir du n° 252 et à partir du
    n° 109" the even side from 252 and the odd one from 109. So two ranges
    starting with numbers of different parities take those parities, and a
    lone range whose two ends share a parity takes it (not one from the
    start of the street, "jusqu'au n° 187" being both sides).

    >>> ght_label("Colbert (rue) n° 1 à 67 et n° 2 à 88"), ght_label("Lannoy (rue de) à partir du n° 338 et à partir du n° 279")
    ([('Colbert rue', 'Impairs 1 > 67 - Pairs 2 > 88')], [('Lannoy rue', 'Pairs 338 > Fin - Impairs 279 > Fin')])
    >>> ght_label("Gantois (rue) n° 2 à 64"), ght_label("Jouffroy (rue de) jusqu'au n° 187"), ght_label("Moselle (boulevard de la) n° 1001 à 6042")
    ([('Gantois rue', 'Pairs 2 > 64')], [('Jouffroy rue', '1 > 187')], [('Moselle boulevard', '1001 > 6042')])
    >>> ght_label("Travail (place du) du n° 1 au n° 19 et à partir du n° 30"), ght_label("Reims (boulevard de) côté pair")
    ([('Travail place', 'Impairs 1 > 19 - Pairs 30 > Fin')], [('Reims boulevard', 'PAIRS')])
    """
    raw = GHT_FIXES.get(raw, raw)

    def sides(qualifier: str) -> str:
        ranges = [r.split(" > ") for r in qualifier.split(" - ")] if qualifier else []
        if not ranges or not all(r[0].isdigit() for r in ranges):
            return qualifier
        parity = {0: "Pairs", 1: "Impairs"}
        if len(ranges) == 2 and int(ranges[0][0]) % 2 != int(ranges[1][0]) % 2:
            return " - ".join(f"{parity[int(a) % 2]} {a} > {b}" for a, b in ranges)
        [(a, b)] = ranges if len(ranges) == 1 else [("", "")]
        if b.isdigit() and a != b and int(a) % 2 == int(b) % 2 and "jusqu" not in raw:
            return f"{parity[int(a) % 2]} {a} > {b}"
        return qualifier

    return [(label, sides(q)) for label, q in orleans_label(raw)]
