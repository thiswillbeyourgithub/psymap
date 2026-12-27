"""
Streets of Tarbes (CH de Lannemezan, data/streets-tarbes.csv).
"""

from .orleans import orleans_label

# Options of the Tarbes list orleans_label misreads: types glued to the
# article, numbers without parenthesis or without parity whose two ranges
# are the two sides.
TARBES_FIXES = {
    "12è-Régiment-d'inf.(pl.du)": "12è-Régiment-d'Infanterie (place du)",
    "Carnot du 2 au 30": "Carnot (de) du 2 au 30",
    "Droits-de-l'Homme (pl.des)": "Droits-de-l'Homme (place des)",
    "Duparc (Henri)du 1 au 19 et du 2 au 14": "Duparc (Henri) IMPAIR du 1 au 19 PAIR du 2 au 14",
    "Fauré (av. Gabriel) du 23 au 31 et du 30 au 38": "Fauré (av. Gabriel) IMPAIR du 23 au 31 PAIR du 30 au 38",
    "Graves (des) rue et chemin": "Graves (rue et chemin des)",
    "Hôpital (petite-de-l')": "Petite rue de l'Hôpital",
    "Lacome d'Estalenx (impasse privée)": "Lacome d'Estalenx (impasse)",
    "Lattre-de-Tassigny (bd Maréchal de) du 1 au 15bis et du 2 au 18": "Lattre-de-Tassigny (bd Maréchal de) IMPAIR du 1 au 15 PAIR du 2 au 18",
    "Pradeau (promenade, résidence et porte rue du)": "Pradeau (promenade, résidence, porte et rue du)",
    "Régiment de Bigorre (avenue du)  Impair + Pair  du 20 au 146": "Régiment de Bigorre (avenue du) du 20 au 146",
}


def tarbes_label(raw: str) -> list[tuple[str, str]]:
    """
    The (label, qualifier) of a street of the Tarbes list of the Hôpitaux de
    Lannemezan, one per street type: it reads like the Orléans options
    (orleans_label), with its own abbreviations ("ch.", "q.", "résid.").

    >>> tarbes_label("Adour (et q. de l')"), tarbes_label("Aiglon (résid. L')")
    ([('Adour rue', ''), ('Adour quai', '')], [('Aiglon résidence', '')])
    >>> tarbes_label("Duparc (Henri)du 1 au 19 et du 2 au 14"), tarbes_label("Carnot du 2 au 30")
    ([('Henri Duparc', 'Impairs 1 > 19 - Pairs 2 > 14')], [('Carnot', '2 > 30')])
    """
    return orleans_label(TARBES_FIXES.get(raw, raw))


def tarbes_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """The rows of data/streets-tarbes.csv as (label, qualifier, pole, "", street as listed)."""
    return [(lab, q, r["secteur"], "", r["voie"]) for r in rows for lab, q in tarbes_label(r["voie"])]
