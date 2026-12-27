"""
Streets of Grenoble (CH Alpes-Isère, data/streets-grenoble.csv).
"""

import re

from .common import ARTICLE_RE, _kind, mulhouse_qualifier, type_last

# Grenoble streets grenoble_label misreads as written: typos, a name in
# capitals, and the house numbers it cannot rewrite, given after " N° ".
GRENOBLE_FIXES = {
    "Esplace Andry Farcy": "Esplanade Andry Farcy",
    "Ruee Joseph François Girot": "Rue Joseph François Girot",
    "Avenue ALBERT 1E DE BELGIQUE": "Avenue Albert 1er de Belgique",
    "Avenue d'Alsace Lorraine du 37 et plus côté impair ; 28 et plus côté pair": "Avenue d'Alsace Lorraine N° impairs 37 à fin pairs 28 à fin",
    "Avenue d'Alsace Lorraine du 1 au 35 côté impair ; du 1 au 26 côté pair": "Avenue d'Alsace Lorraine N° impairs 1 à 35 pairs 2 à 26",
    "Cours Jean Jaurès du 46 et plus côté pair, 29 et plus côté impair": "Cours Jean Jaurès N° pairs 46 à fin impairs 29 à fin",
    "Cours Jean Jaurès du 1 au 44 côté pair et du 1 au 27 côté impair": "Cours Jean Jaurès N° pairs 2 à 44 impairs 1 à 27",
    "Boulevard Joseph Vallier (numéros pairs)": "Boulevard Joseph Vallier N° pairs",
    "Boulevard Joseph Vallier ((numéros impairs)": "Boulevard Joseph Vallier N° impairs",
    "Boulevard Maréchal Foch côté impair 1 à 25": "Boulevard Maréchal Foch N° impairs 1 à 25",
    "Boulevard Maréchal Foch côté impair à partir du 26": "Boulevard Maréchal Foch N° impairs 26 à fin",
    "Boulevard Maréchal Foch coté pair": "Boulevard Maréchal Foch N° pairs",
    "Avenue Marie Reynoard du 1 à 16 Jusqu'au 16 et le 19": "Avenue Marie Reynoard N° 1 à 16 19",
    "Avenue Marie Reynoard du Marie Reynoard du 17 et plus (sauf le 19)": "Avenue Marie Reynoard N° 17 à 18 20 à fin",
}
# The house numbers ending the other Grenoble streets ("du 1 à 49", "66 et
# plus", "à partir du 25"), rewritten for mulhouse_qualifier.
GRENOBLE_NUMBERS = (
    (re.compile(r" (?:du )?(\d+) (?:à|au) (\d+)$"), r" N° \1 à \2"),
    (re.compile(r" (?:du |à partir du )(\d+)$| (?:du )?(\d+) et plus$"), r" N° \1\2 à fin"),
)


def grenoble_label(raw: str) -> list[tuple[str, str]]:
    """
    The (label, qualifier) of a street of the Grenoble list, in a list for
    unique_rows.

    The streets read "Type article name" like the Nancy ones (nancy_label),
    then their house numbers when cut. A name in parenthesis is another name
    of the street: it gives a second label. A street without type loses its
    article ("Du Pont du Sablon"); the list cuts one short to "De", which
    gives none.

    >>> grenoble_label("Rue de l'Arlequin 1 à 90"), grenoble_label("Avenue La Bruyère 66 et plus")
    ([('Arlequin rue', '1 > 90')], [('Bruyère avenue', '66 > Fin')])
    >>> grenoble_label("Avenue Félix Viallet à partir du 25"), grenoble_label("Avenue Edmond Esmonin du 1 à 49")
    ([('Félix Viallet avenue', '25 > Fin')], [('Edmond Esmonin avenue', '1 > 49')])
    >>> grenoble_label("Avenue d'Alsace Lorraine du 37 et plus côté impair ; 28 et plus côté pair")
    [('Alsace Lorraine avenue', 'Impairs 37 > Fin - Pairs 28 > Fin')]
    >>> grenoble_label("Avenue Marie Reynoard du 1 à 16 Jusqu'au 16 et le 19")
    [('Marie Reynoard avenue', '1 > 16 - 19 > 19')]
    >>> grenoble_label("Rue du 8 Mai 1945"), grenoble_label("Du Pont du Sablon"), grenoble_label("De")
    ([('8 Mai 1945 rue', '')], [('Pont du Sablon', '')], [])
    >>> grenoble_label("Place Paul Vallier (Paul Gariboldy)")
    [('Paul Vallier place', ''), ('Paul Gariboldy place', '')]
    """
    raw = GRENOBLE_FIXES.get(raw, raw)
    for pattern, repl in GRENOBLE_NUMBERS:
        raw = pattern.sub(repl, raw)
    name, _, numbers = raw.partition(" N° ")
    qualifier = mulhouse_qualifier(numbers) if numbers else ""
    name, _, other = name.partition(" (")
    kind, _ = _kind(name)
    names = [name, f"{kind} {other.rstrip(')')}"] if other else [name]
    labels = [type_last(n) or ARTICLE_RE.sub("", n, count=1) for n in names]
    return [(label[:1].upper() + label[1:], qualifier) for label in labels if label]
