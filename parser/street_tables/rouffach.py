"""
Streets of Mulhouse, Strasbourg and Colmar (CH de Rouffach,
data/streets-mulhouse.csv, data/streets-strasbourg.csv, data/streets-colmar.csv).
"""

import re

from geocode import ABBREVIATIONS

from .common import ARTICLE_RE, _title, mulhouse_qualifier
from .toulouse import TOULOUSE_TYPES

# Street type words of the CH de Rouffach lists in front of the name, beyond
# those of the Toulouse segments, in full (Mulhouse, Colmar) or abbreviated
# (Strasbourg: "R", "PL", "QU", "PTE R"); other first words ("PORTE HAUTE",
# "QUARTIER BLANC") are names.
ROUFFACH_TYPES = {
    **TOULOUSE_TYPES, "SQUARE": "square", "SENTIER": "sentier", "BLD": "boulevard", "PASS.": "passage",
    "PASSAGES": "passage", "ROND POINT": "rond-point", "RONT POINT": "rond-point",
    "R": "rue", "PETITE R": "petite rue", "PTE R": "petite rue", "PETITE RUE": "petite rue", "RUELLE": "ruelle",
    "CH": "chemin", "PROMENADE": "promenade", "PISTE": "piste", "BERGE": "berge", "CLOS": "clos", "COURS": "cours",
    "PLACE.": "place", "PLS": "place",
}
# Where the house numbers start in a street of the CH de Rouffach lists:
# "N°" in Mulhouse, often glued to the name ("RUE DU NORDFELDN° 1 à 87"),
# "numéros" in Strasbourg and Colmar, or in Colmar a side ("Côté impair",
# "Impair et pair jusquau Numéros 39") or a start ("compter du Numéros 8").
ROUFFACH_NUMBERS_RE = re.compile(
    r"\s*(?:-\s*)?\(?\s*(?=n°|num[ée]ros\b|c[oô]t[ée] (?:im)?pairs?\b|tous\b|(?:à )?(?:compter|partir)\b|(?:im)?pairs?\b)",
    re.IGNORECASE,
)
# Streets of the lists cut short or past rewriting, in full: Mulhouse drops
# the start of one, Strasbourg gives the rest of the place Gutenberg as
# "autres Numéros" (the other row has impairs 1 to 5, pairs 2 to 6).
ROUFFACH_FIXES = {
    " KENNEDYN° PAIRS 2 à 78": "AVENUE DU PDT KENNEDYN° PAIRS 2 à 78",
    "PL GUTENBERG (autres Numéros)": "PL GUTENBERG (numéros impairs 7 à fin numéros pairs 8 à fin)",
    # The other odd numbers are those outside "Numéros impairs 15 à 27".
    "ROUTE D'INGERSHEIM Autres Numéros impairs et tous Numéros pairs": "ROUTE D'INGERSHEIM Numéros impairs 1 à 13 et 29 à fin et Numéros pairs",
}
# Abbreviated titles before a name in the CH de Rouffach lists ("R DU GAL
# DUCROT", "RUE DU LT JEAN ARMAGNAC"), written in full in the labels so that
# a search for "general ducrot" finds them and they match the BAN names
# ("Rue du Général Ducrot"). Those of the geocoder, without the street types
# and "St"/"Ste" (expanded by every name normalizer, kept short as in the
# other indexes).
ROUFFACH_TITLES = {
    k: v for k, v in ABBREVIATIONS.items() if v in ("docteur", "general", "marechal", "president", "professeur")
} | {"lt": "lieutenant"}


def rouffach_numbers(numbers: str) -> str:
    """
    The house numbers of a street of the CH de Rouffach lists, rewritten for
    mulhouse_qualifier.

    Strasbourg and Colmar write "numéros" for "N°", often drop the "à" of a
    range ("impairs 1 17"), spell "jusqu'à la fin" and "à compter du" without
    apostrophe or "à" ("jusquà fin", "jusqu fin", "compter du Numéros 8"),
    and name both sides ("Impair et pair jusquau Numéros 39") or a side
    ("coté impair"), the whole side when no number follows, and write "a fin"
    or "Numéros14".

    >>> rouffach_numbers("(numéros impairs 1 17 numéros pairs 2 14)")
    'impairs 1 à 17 pairs 2 à 14'
    >>> rouffach_numbers("numéros 562-635"), rouffach_numbers("Numéros pairs 14 fin et coté impair")
    ('562 à 635', 'pairs 14 à fin et impair')
    >>> rouffach_numbers("(numéros 7 jusquà fin numéros 6 jusqu fin"), rouffach_numbers("Numéros 20 et plus")
    ('7 à fin 6 à fin', '20 à fin')
    >>> rouffach_numbers("Impair et pair jusquau Numéros 39"), rouffach_numbers("Pair partir du numéros 20 jusqu fin et coté impair")
    ("jusqu'au 39", 'pair 20 à fin et impair')
    >>> rouffach_numbers("Tous Numéros impairs + Numéros pairs compter du Numéros 6")
    'impairs + pairs 6 à fin'
    >>> rouffach_numbers("Coté pair jusquau Numéros14"), rouffach_numbers("Numéros pairs 6 a fin")
    ("pair jusqu'au 14", 'pairs 6 à fin')
    >>> rouffach_numbers(" - N° IMPAIRS 1 À 19 - + N° PAIRS")
    '- impairs 1 à 19 - + pairs'
    """
    s = re.sub(r"n°|\bnum[ée]ros|[()]|\bc[oô]t[ée]\b|\btous\b", " ", numbers.lower())
    s = re.sub(r"\b(?:im)?pairs? et (?:im)?pairs?\b", " ", s)
    s = re.sub(r"jusqu['’]?\s*(?:à )?(?:la )?fin|\bet plus\b|\ba fin\b", " à fin", s)
    s = re.sub(r"jusqu['’]?\s*au\b", "jusqu'au", s)
    s = re.sub(r"(?:\bà )?\b(?:compter|partir)(?: du)? +(\d+)(?: +à fin)?", r"\1 à fin", s)
    s = re.sub(r"(\d+) *(?:-|(?= \d| fin)) *(\d+|fin)\b", r"\1 à \2", s)
    return " ".join(s.split())


def rouffach_label(raw: str, types: dict[str, str] = ROUFFACH_TYPES) -> tuple[str, str]:
    """
    The label and qualifier of a street of the CH de Rouffach lists
    (Mulhouse, Strasbourg, Colmar).

    The streets read "TYPE ARTICLE NAME", in capitals (the type sometimes in
    lower case: "r D'OTTROTT"), then their house numbers if the street is
    cut; the label puts the type last, without the article, like the Psycom
    indexes. `types` maps the type words to their spelling in the label.

    >>> rouffach_label("RUE DE L' ARSENAL - N° IMPAIRS 1 À 19 - + N° PAIRS")
    ('Arsenal rue', 'Impairs 1 > 19 - Pairs 2 > Fin')
    >>> rouffach_label("RUE D' ADOLSHEIM"), rouffach_label("ROND POINT M. ET K. KRAFFT")
    (('Adolsheim rue', ''), ('M. et K. Krafft rond-point', ''))
    >>> rouffach_label("PORTE HAUTE"), rouffach_label("RUE DU NORDFELDN° 1 à 87")
    (('Porte Haute', ''), ('Nordfeld rue', '1 > 87'))
    >>> rouffach_label(" KENNEDYN° PAIRS 2 à 78"), rouffach_label("QUAI DE L'ALMA ALMA")
    (('President Kennedy avenue', 'Pairs 2 > 78'), ('Alma quai', ''))
    >>> rouffach_label("R DE MULHOUSE (numéros 19 jusquà fin et numéros 16 jusquà fin)"), rouffach_label("PTE R DE LA COURSE")
    (('Mulhouse rue', '19 > Fin - 16 > Fin'), ('Course petite rue', ''))
    >>> rouffach_label("r D'OTTROTT"), rouffach_label("RUE DU 4uméros BATAILLON DE CHASSEURSA PIED")
    (('Ottrott rue', ''), ('4e Bataillon de Chasseursa Pied rue', ''))
    >>> rouffach_label("RUE SCHWENDI coté impair +Numéros pairs 2 12"), rouffach_label("RUE DU PONT-ROUGE Côté pair")
    (('Schwendi rue', 'Impairs 1 > Fin - Pairs 2 > 12'), ('Pont-Rouge rue', 'PAIRS'))
    >>> rouffach_label("AVENUE CLEMENCEAU Impair et pair jusquau Numéros 39"), rouffach_label("RUE DES TROIS EPIS Numéros 20 et plus")
    (('Clemenceau avenue', '1 > 39'), ('Trois Epis rue', '20 > Fin'))
    >>> rouffach_label("R DU GAL DE CASTELNAU"), rouffach_label("RUE DU LT. PAUL NOEL DINET"), rouffach_label("PLACE DU GAL GAULLE")
    (('General de Castelnau rue', ''), ('Lieutenant Paul Noel Dinet rue', ''), ('General Gaulle place', ''))
    >>> rouffach_label("R DE LABBE HANAUER"), rouffach_label("R EDMOND LABBE")
    (('Abbe Hanauer rue', ''), ('Edmond Labbe rue', ''))
    """
    raw = ROUFFACH_FIXES.get(raw, raw)
    # "R DE LABBE HANAUER": the apostrophe of "DE L'ABBE" is lost.
    raw = re.sub(r"\bDE LABBE\b", "DE L'ABBE", raw)
    # "RUE DU 4uméros BATAILLON": "N°" replaced by "numéros" in "4E" (4e).
    raw = re.sub(r"(\d)uméros\b", r"\1E", raw)
    raw = re.sub(r"^\s*[a-z]+\b", lambda m: m.group(0).upper(), raw)
    name, _, numbers = ROUFFACH_NUMBERS_RE.sub("\0", raw, count=1).partition("\0")
    # The tool repeats the searched word of a few streets ("SCHAEFFER SCHAEFFER").
    name = re.sub(r"\b(\w+) \1$", r"\1", " ".join(name.replace("' ", "'").split()).rstrip(" -"))
    words, kind = name.split(" "), ""
    for n in (2, 1):
        if " ".join(words[:n]) in types and len(words) > n:
            kind, words = types[" ".join(words[:n])], words[n:]
            break
    given = _title(ARTICLE_RE.sub("", " ".join(words), count=1) if kind else " ".join(words))
    # A title is expanded only before another word: "Dr" alone would be a name.
    given = re.sub(r"\b([A-Za-z]+)\.? (?=\w)", lambda m: f"{ROUFFACH_TITLES[m.group(1).lower()].capitalize()} " if m.group(1).lower() in ROUFFACH_TITLES else m.group(0), given)
    given = given[:1].upper() + given[1:]
    return (f"{given} {kind}" if kind else given), mulhouse_qualifier(rouffach_numbers(numbers)) if numbers else ""


def rouffach_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """
    The rows of a street table of the CH de Rouffach (data/streets-mulhouse.csv,
    -strasbourg.csv, -colmar.csv) as (label, qualifier, service, "", service
    page).

    A street spelled twice ("PETITE R DE LA COURSE", "PTE R DE LA COURSE") is
    kept once. The services are pages ending in their number
    ("CH-ROUFFACH-09", "EPSAN-BRUMATH-4"): the Colmar list sends three
    streets to junk ("I-I", "-"), read as no service (left out by
    add_street_table, with a warning).

    >>> rouffach_rows([{"voie": "PETITE R DE LA COURSE", "service": "HUS-9"}, {"voie": "PTE R DE LA COURSE", "service": "HUS-9"}, {"voie": "RUE DES POTIERS", "service": "I-I"}])
    [('Course petite rue', '', 'HUS-9', '', 'hus-9'), ('Potiers rue', '', '', '', 'i-i')]
    """
    out = {}
    for r in rows:
        label, qualifier = rouffach_label(r["voie"])
        service = r["service"] if re.search(r"\d$", r["service"]) else ""
        out.setdefault((label, qualifier, service), (label, qualifier, service, "", r["service"].lower()))
    return list(out.values())
