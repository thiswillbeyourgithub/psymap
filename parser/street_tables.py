"""
Street tables of the cities outside the Psycom guides whose sector depends
on the street, from the search tools of their hospitals.

Each table is a versioned CSV written by its fetch script, read by the build
into street rows of web/france.jsonl, the same rows as the street indexes of
data.jsonl (Paris, Saint-Denis, Montreuil). Its commune then has a street
index and no commune parts: the app asks for the street.

Tours (CHRU, parser/fetch_tours_streets.py): data/streets-tours.csv,
``id,voie,cmp``, the street option of the tool's form and the adult CMP of
its result, e.g.::

    9600,BELLE-ISLE (rue de),Centre Médico Psychologique (CMP) - Psychiatrie D

Toulouse (CH Gérard Marchant, parser/fetch_toulouse_streets.py):
data/streets-toulouse.csv, ``public,voie,de,a,cmp``, a segment (house
numbers "de" to "a", both sides) and the id of its CMP, adult and child
segments cut differently (toulouse_rows matches them)::

    adulte,ALL DE  BRIENNE,1,43,45
    enfant,RUE DE ZURICH ZURICH,1,9,39

Mulhouse, Strasbourg and Colmar (street search pages of the CH de
Rouffach, parser/fetch_rouffach_streets.py): data/streets-mulhouse.csv,
data/streets-strasbourg.csv and data/streets-colmar.csv, ``voie,service``,
the street of the search field (house numbers after "N°" or "numéros" when
cut) and the page of its adult service::

    RUE DE THANN - N° impairs 1 à 17,CH-MULHOUSE-7
    BD DU PRESIDENT WILSON (numéros impairs 1 à 3 et numéros pairs 2 à 26 ),EPSAN-BRUMATH-8

Rouen (CH du Rouvray, parser/fetch_rouen_streets.py): data/streets-rouen.csv,
``page,voie,enfant,adulte``, a street of the 2019 PDF list with its child
sector and adult sector number::

    2,Beauvoisine (rue) 1 à 67 et 2 à 68,I03,5

Grenoble (CH Alpes-Isère, parser/fetch_grenoble_streets.py):
data/streets-grenoble.csv, ``page,voie,cmp``, a street of the 2025 PDF list
with its adult CMP::

    3,Rue du 8 Mai 1945,CMP Lanteri-Laura

The tools give the CMP, not the sector: "cmps" of STREET_SOURCES maps each
CMP to the sector its own page names (sources "chu-tours-cmp-cpu", ...,
"sante-fr-cmp-adulte-toulouse-31g01", ...). A table without a child CMP
takes the child sector the ANAP map pairs with the adult one in the commune.
"""

import csv
import hashlib
import html
import re
import unicodedata
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

from loguru import logger

from communes import parse_qualifier
from geocode import ABBREVIATIONS
from paths import DIJON_STREETS_FILE, GRENOBLE_STREETS_FILE, LEMANS_STREETS_FILE, LILLE_STREETS_FILE, MULHOUSE_STREETS_FILE, COLMAR_STREETS_FILE, STRASBOURG_STREETS_FILE, NANCY_STREETS_FILE, ORLEANS_STREETS_FILE, REIMS_STREETS_FILE, ROUBAIX_STREETS_FILE, ROUEN_STREETS_FILE, TARBES_STREETS_FILE, TOULOUSE_STREETS_FILE, TOURS_STREETS_FILE

# Street type words of the Tours options, lower case, with their spelling in
# the labels ("Bd" and "boulevard" both give "boulevard").
TYPES = {
    "rue": "rue", "allée": "allée", "place": "place", "impasse": "impasse", "avenue": "avenue",
    "passage": "passage", "square": "square", "chemin": "chemin", "cour": "cour", "cours": "cours",
    "mail": "mail", "bd": "boulevard", "boulevard": "boulevard", "quai": "quai",
    "rond-point": "rond-point", "rond point": "rond-point", "promenade": "promenade", "route": "route",
    "carrefour": "carrefour", "jardin": "jardin", "galerie": "galerie", "pont": "pont",
    "esplanade": "esplanade", "carroi": "carroi", "caroi": "carroi", "chaussée": "chaussée",
    "groupe": "groupe", "ruelle": "ruelle", "parvis": "parvis", "galeries": "galeries",
    # Those of the Rouen list, and its abbreviations.
    "rampe": "rampe", "résidence": "résidence", "sente": "sente", "cité": "cité", "cavée": "cavée",
    "presqu’île": "presqu’île", "triège": "triège", "trémie": "trémie", "tour": "tour", "porte": "porte",
    "parc": "parc", "espace": "espace", "enclave": "enclave", "côte": "côte",
    "centre commercial": "centre commercial", "av.": "avenue", "pl.": "place", "imp.": "impasse",
    "pass.": "passage", "bvd": "boulevard", "rte": "route",
    # Those of the Le Mans tool, in capitals without accents.
    "allee": "allée", "cite": "cité", "lieu-dit": "lieu-dit", "escalier": "escalier", "passerelle": "passerelle",
    # Those of the Orléans tool, and its abbreviations.
    "venelle": "venelle", "sentier": "sentier", "ven": "venelle", "imp": "impasse", "pl": "place",
    "pass": "passage", "r": "rue", "all": "allée", "av": "avenue", "cloître": "cloître", "clos": "clos",
    # Those of the Tarbes list.
    "ch.": "chemin", "chem.": "chemin", "q.": "quai", "résid.": "résidence",
    # Those of the Grenoble list.
    "stade": "stade", "montée": "montée", "traverse": "traverse", "placette": "placette", "voie": "voie",
    "échangeur": "échangeur", "jardins": "jardins",
}

# Street type abbreviations of the Toulouse segments (those of the FANTOIR
# file), with their spelling in the labels.
TOULOUSE_TYPES = {
    "ALL": "allée", "AV": "avenue", "BD": "boulevard", "CHE": "chemin", "CHEM": "chemin", "CITE": "cité",
    "CRS": "cours", "ESP": "esplanade", "FG": "faubourg", "IMP": "impasse", "PASS": "passage", "PAS": "passage",
    "PL": "place", "PLE": "placette", "PONT": "pont", "PORT": "port", "PROM": "promenade", "QU": "quai",
    "QUAI": "quai", "RES": "résidence", "RPT": "rond-point", "RTE": "route", "RUE": "rue", "SQ": "square",
    "TRA": "traverse", "VOIE": "voie", "SEN": "sentier", "PARC": "parc", "PTR": "petite rue",
    "LOT": "lotissement", "HAM": "hameau", "MAIL": "mail", "CAR": "carrefour", "COUR": "cour",
    "BRE": "barrière", "DSC": "descente", "RAMPE": "rampe", "ESPA": "esplanade", "BOULEVARD": "boulevard",
    # Spellings of the child segments, and typos.
    "ALLEE": "allée", "ALLE": "allée", "ALLLEE": "allée", "AVENUE": "avenue", "CHEMIN": "chemin",
    "IMPASSE": "impasse", "PLACE": "place", "PASSAGE": "passage", "ROUTE": "route",
}

# Articles dropped in front of a name, as in the Psycom indexes ("Abeilles
# rue" for "rue des Abeilles"). Longest first.
ARTICLE_RE = re.compile(r"^(?:de la|de l[’'‘]|des|du|de|d[’'‘]|l[’'‘]|la|le|les|aux|au)(?:\s+|$|(?<=[’'‘]))", re.IGNORECASE)
# The same in the Toulouse segments, where the apostrophe is lost ("DE L  YSER").
TOULOUSE_ARTICLE_RE = re.compile(r"^(?:DE LA|DE L|DES|DU|DE|D|L|LA|LE|LES)(?: |$)")

# Words kept in lower case when a name in capitals is rewritten.
SMALL_WORDS = {"d", "l", "de", "du", "des", "la", "le", "les", "et", "sur", "sous", "en", "aux", "au"}

# "n° impairs" and the like, as the qualifiers of the Psycom indexes.
PARITY = {"n° impairs": "IMPAIRS", "n° pairs": "PAIRS", "côté pair": "PAIRS"}


def _title(name: str) -> str:
    """
    A name with its words in capitals in title case.

    >>> _title("GARE DU CANAL"), _title("SAINT-AVERTIN"), _title("ANCIENS D’AFRIQUE")
    ('Gare du Canal', 'Saint-Avertin', 'Anciens d’Afrique')
    >>> _title("ALBERT 1er"), _title("66ème régiment d’infanterie")
    ('Albert 1er', '66ème régiment d’infanterie')
    """
    tokens = re.split(r"([ \-’'‘])", name)
    return "".join(
        t if not t.isupper() else t.lower() if i and t.lower() in SMALL_WORDS else t[:1] + t[1:].lower()
        for i, t in enumerate(tokens)
    )


def _kind(inner: str) -> tuple[str | None, str]:
    """
    The street type starting the parenthesis of a street (None if none) and
    the rest of it.

    >>> _kind("rue Clément"), _kind("av. de"), _kind("Général")
    (('rue', 'Clément'), ('avenue', 'de'), (None, 'Général'))
    """
    for word in sorted(TYPES, key=len, reverse=True):
        if inner.lower() == word or inner.lower().startswith(word + " "):
            return TYPES[word], inner[len(word):].strip()
    return None, inner


def tours_label(raw: str) -> tuple[str, str]:
    """
    The label and qualifier of a street option of the Tours tool.

    The options read "NAME (type article first name) tail"; the label puts
    the type last, without the article, like the Psycom indexes. A tail
    other than a parity is kept as the qualifier, read by the user.

    Examples
    --------
    >>> tours_label("ABEILLES (rue des)")
    ('Abeilles rue', '')
    >>> tours_label("ADER (rue Clément)")
    ('Clément Ader rue', '')
    >>> tours_label("ARC (rue Jeanne d’)")
    ('Jeanne d’Arc rue', '')
    >>> tours_label("HEURTELOUP (Bd) n° pairs")
    ('Heurteloup boulevard', 'PAIRS')
    >>> tours_label("SAINT LAZARE (avenue) côté Sanitas")
    ('Saint Lazare avenue', 'côté Sanitas')
    >>> tours_label("PRESLE (impasse 57 rue de la)")
    ('57 rue de la Presle impasse', '')
    >>> tours_label("NOBEL (rond point Alfred)")
    ('Alfred Nobel rond-point', '')
    >>> tours_label("BOSC (rue du docteur)")
    ('Docteur Bosc rue', '')
    >>> tours_label("SINGE VERT (du)"), tours_label("CARPENTIER (Général)")
    (('Singe Vert', ''), ('Général Carpentier', ''))

    Options cut short by the source:

    >>> tours_label("DUBOURG (allée Charles"), tours_label("CHANTELOUP rue)"), tours_label("NATIONALE")
    (('Charles Dubourg allée', ''), ('Chanteloup rue', ''), ('Nationale', ''))
    """
    raw = " ".join(raw.split())
    if "(" not in raw and ")" in raw:
        # "CHANTELOUP rue)": the "(" is lost.
        head, tail = raw.split(")", 1)
        name, _, inner = head.rpartition(" ")
    else:
        name, _, rest = raw.partition("(")
        inner, _, tail = rest.partition(")")
    name, inner, tail = name.strip(), inner.strip(), tail.strip()
    kind, inner = _kind(inner)
    given = ARTICLE_RE.sub("", inner, count=1)
    # "rue du docteur": "Docteur Bosc rue", but "rue et voie": "et voie Narvik rue".
    if given.split(" ")[0] not in SMALL_WORDS:
        given = given[:1].upper() + given[1:]
    full = _title(name)
    if given:
        full = given + full if given.endswith(("’", "'", "‘")) else f"{given} {full}"
    label = f"{full} {kind}" if kind else full
    return label, PARITY.get(tail.lower(), tail)


def tours_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, int]]:
    """The rows of data/streets-tours.csv as (label, qualifier, adult CMP, child CMP, page)."""
    return [(*tours_label(r["voie"]), r["cmp"], "", int(r["id"])) for r in rows]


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


def toulouse_label(raw: str) -> str:
    """
    The label of a street of the Toulouse segments.

    They read "TYPE ARTICLE GIVEN  NAME" (two spaces before the name, the
    word the tool searches); the label puts the type last, without the
    article, like the Psycom indexes.

    >>> toulouse_label("ALL DE  BRIENNE"), toulouse_label("RUE DE LOMENIE DE  BRIENNE")
    ('Brienne allée', 'Lomenie de Brienne rue')
    >>> toulouse_label("ALL DU DR LEJZER L  ZAMENHOF"), toulouse_label("RUE DE L  YSER")
    ('Dr Lejzer l Zamenhof allée', 'Yser rue')
    >>> toulouse_label("RUE  ZACHARIE"), toulouse_label("IMP DES  ZINNIAS")
    ('Zacharie rue', 'Zinnias impasse')
    """
    head, _, name = raw.partition("  ")
    if not name:
        head, name = "", head
    kind, _, given = head.partition(" ")
    if kind not in TOULOUSE_TYPES:
        kind, given = "", head
    given = TOULOUSE_ARTICLE_RE.sub("", given, count=1)
    full = " ".join(w for w in (_title(given), _title(" ".join(name.split()))) if w)
    # A word kept in lower case at the start ("DE LOMENIE": "de Lomenie") is capitalized.
    full = full[:1].upper() + full[1:]
    return f"{full} {TOULOUSE_TYPES[kind]}" if kind else full


def toulouse_key(voie: str) -> str:
    """
    The key matching the adult and child spellings of a Toulouse street.

    Upper case without accents nor punctuation, the type word in full, a
    repeated end once (the child segments repeat the searched name).

    >>> toulouse_key("ALL DU PERE RENE DE  NAUROIS"), toulouse_key("ALL DU PÈRE RENE DE NAUROIS NAUROIS")
    ('allée DU PERE RENE DE NAUROIS', 'allée DU PERE RENE DE NAUROIS')
    >>> toulouse_key("ALLEE NICOLE CASTAN CASTAN "), toulouse_key("RUE D'AUBUISSON D'AUBUISSON")
    ('allée NICOLE CASTAN', 'rue D AUBUISSON')
    """
    plain = "".join(c for c in unicodedata.normalize("NFD", voie.upper()) if unicodedata.category(c) != "Mn")
    words = re.sub(r"[^A-Z0-9 ]", " ", plain).split()
    if words:
        words[0] = TOULOUSE_TYPES.get(words[0], words[0])
    while True:
        k = next((k for k in range(len(words) // 2, 0, -1) if words[-k:] == words[-2 * k : -k]), 0)
        if not k:
            return " ".join(words)
        words = words[:-k]


def split_range(first: int, last: int, segments: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """
    The house numbers first to last cut along other segments of the street,
    as (first, last, their CMP).

    The numbers no segment covers take the CMP of the street when all its
    segments have the same, or of the segments on both sides when they have
    the same, else "".

    >>> split_range(1, 43, [(25, 60, "41"), (1, 20, "39")])
    [(1, 20, '39'), (21, 24, ''), (25, 43, '41')]
    >>> split_range(1, 43, [(25, 60, "39"), (1, 20, "39"), (61, 99, "41")])
    [(1, 20, '39'), (21, 24, '39'), (25, 43, '39')]
    >>> split_range(1, 50, [(1, 20, "39")]), split_range(5, 9, [])
    ([(1, 20, '39'), (21, 50, '39')], [(5, 9, '')])
    """
    out, pos = [], first
    for de, a, cmp in sorted(segments):
        x, y = max(first, de), min(last, a)
        if x > y:
            continue
        if x > pos:
            out.append((pos, x - 1, ""))
        out.append((x, y, cmp))
        pos = max(pos, y + 1)
    if pos <= last:
        out.append((pos, last, ""))
    street = {cmp for *_, cmp in segments}
    for i, (de, a, cmp) in enumerate(out):
        if cmp:
            continue
        sides = {out[j][2] for j in (i - 1, i + 1) if 0 <= j < len(out)}
        if len(street) == 1:
            out[i] = (de, a, next(iter(street)))
        elif len(sides) == 1 and "" not in sides and i not in (0, len(out) - 1):
            out[i] = (de, a, sides.pop())
    return out


def _numbers(r: dict[str, str]) -> tuple[int, int]:
    """The house numbers of a Toulouse segment in order (11 adult ones read "34 à 2")."""
    de, a = sorted((int(r["de"]), int(r["a"])))
    return de, a


def toulouse_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """
    The rows of data/streets-toulouse.csv as (label, qualifier, adult CMP,
    child CMP, page), the page being the name the tool searches.

    The adult segments are cut along the child segments of the same street
    (toulouse_key, else the only child street with the same type and last
    word). The numbers without child segment take the CMP of the street's
    child segments when they agree (split_range), else an empty child CMP.

    >>> toulouse_rows([
    ...     {"public": "adulte", "voie": "ALL DE  BRIENNE", "de": "1", "a": "43", "cmp": "45"},
    ...     {"public": "enfant", "voie": "ALLEE DE BRIENNE BRIENNE", "de": "1", "a": "20", "cmp": "39"},
    ...     {"public": "enfant", "voie": "ALLEE DE BRIENNE BRIENNE", "de": "30", "a": "60", "cmp": "41"},
    ... ])  # doctest: +NORMALIZE_WHITESPACE
    [('Brienne allée', '1 > 20', '45', '39', 'BRIENNE'), ('Brienne allée', '21 > 29', '45', '', 'BRIENNE'),
     ('Brienne allée', '30 > 43', '45', '41', 'BRIENNE')]
    """
    child: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
    for r in rows:
        if r["public"] == "enfant":
            child[toulouse_key(r["voie"])].append((*_numbers(r), r["cmp"]))
    ends: dict[tuple[str, str], set[str]] = defaultdict(set)
    for k in child:
        ends[k.split()[0], k.split()[-1]].add(k)
    out = []
    for r in rows:
        if r["public"] != "adulte":
            continue
        voie = r["voie"].strip()
        k = toulouse_key(voie)
        if k not in child and len(near := ends.get((k.split()[0], k.split()[-1]), ())) == 1:
            k = next(iter(near))
        label, name = toulouse_label(voie), " ".join((voie.partition("  ")[2] or voie).split())
        for de, a, cmp in split_range(*_numbers(r), child.get(k, [])):
            out.append((label, f"{de} > {a}", r["cmp"], cmp, name))
    return out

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


def unique_rows(label: Callable[[str], list[tuple[str, str]]], adult: str) -> Callable[[list[dict[str, str]]], list[tuple[str, str, str, str, int]]]:
    """
    The "rows" of a PDF list with columns page, voie and `adult` (the adult
    sector or CMP of the street), as (label, qualifier, adult, "", page), a
    row per label of `label(voie)`.

    The lists repeat some streets (Reims: "André Gide (rue)" twice, "Gerbert
    impair(1-7)" and "impair(1 7)"): a repeated label, qualifier and adult
    is kept once, at its first page.
    """

    def rows_of(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, int]]:
        out = {}
        for r in rows:
            for lab, q in label(r["voie"]):
                out.setdefault((lab, q, r[adult]), (lab, q, r[adult], "", int(r["page"])))
        return list(out.values())

    return rows_of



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


def mulhouse_qualifier(numbers: str) -> str:
    """
    The Montreuil-style qualifier of the house numbers of a Mulhouse street.

    A parity followed by no number is a whole side ("PAIRS"), written as a
    range when other ranges follow or precede it (a lone parity word at the
    end is ambiguous to parse_qualifier).

    >>> mulhouse_qualifier(" IMPAIRS 1 À 19 - + N° PAIRS"), mulhouse_qualifier(" PAIRS")
    ('Impairs 1 > 19 - Pairs 2 > Fin', 'PAIRS')
    >>> mulhouse_qualifier(" impairs 3 à 73 et 119 à 143N° pairs 10 à la fin")
    'Impairs 3 > 73 - Impairs 119 > 143 - Pairs 10 > Fin'
    >>> mulhouse_qualifier("impairs début à 27 -  N° pairs 4 à 18"), mulhouse_qualifier(" 45"), mulhouse_qualifier("9 à 47)")
    ('Impairs 1 > 27 - Pairs 4 > 18', '45 > 45', '9 > 47')
    >>> mulhouse_qualifier(" pairs et impairs jusqu'au N° 65"), mulhouse_qualifier(" pairs et impairs à compter du  N° 65")
    ('1 > 65', '65 > Fin')
    """
    s = re.sub(r"\s+", " ", numbers.lower().replace("n°", " ").replace(".", " ").replace(")", " "))
    s = s.replace("pairs et impairs", "").replace("à la fin", "à fin")
    s = re.sub(r"jusqu'au (\d+)", r"1 à \1", s)
    s = re.sub(r"à compter du (\d+)", r"\1 à fin", s)
    parts, parity = [], ""
    for m in re.finditer(r"(impairs?|pairs?)|(\d+|début)(?: ?à ?(\d+|fin))?", s):
        if m.group(1):
            parity = "Impairs" if m.group(1).startswith("i") else "Pairs"
            if not re.match(r" ?(?:\d|début)", s[m.end():]):
                parts.append(parity)
                parity = ""
            continue
        first = "1" if m.group(2) == "début" else m.group(2)
        parts.append(f"{parity} {first} > {(m.group(3) or first).capitalize()}".lstrip())
    if len(parts) == 1 and parts[0] in ("Pairs", "Impairs"):
        return parts[0].upper()
    return " - ".join({"Pairs": "Pairs 2 > Fin", "Impairs": "Impairs 1 > Fin"}.get(p, p) for p in parts)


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


def type_last(name: str) -> str | None:
    """
    The label of a street reading "Type article name", the type put last
    without the article like the Psycom indexes; None if no type word starts
    it or nothing follows the type.

    >>> type_last("Rue de l'Abbé Didelot"), type_last("Grande Rue"), type_last("Place")
    ('Abbé Didelot rue', None, None)
    """
    kind, given = _kind(name)
    if not kind or not given:
        return None
    given = ARTICLE_RE.sub("", given, count=1)
    return f"{given[:1].upper()}{given[1:]} {kind}"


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


def street_rows(label: Callable[[str], list[tuple[str, str]]], page: Callable[[str], int | str] = int) -> Callable[[list[dict[str, str]]], list[tuple[str, str, str, str, int | str]]]:
    """
    The "rows" of a table with columns id, voie, adulte and enfant (the CMPs
    of the tool), as (label, qualifier, adult CMP, child CMP, page), a row
    per label of `label(voie)`, the page being `page(id)`.
    """
    return lambda rows: [(lab, q, r["adulte"], r["enfant"], page(r["id"])) for r in rows for lab, q in label(r["voie"])]


def nancy_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """The rows of data/streets-nancy.csv as (label, qualifier, CMP page, "", CMP page)."""
    return [(*nancy_label(r["voie"]), r["cmp"], "", r["cmp"]) for r in rows]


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

# Street tables, by source key (its key in the data file's "guides"). The
# hash pins the CSV like the PDFs (build_data.check_pdf): a new download is
# reviewed before use. "rows" reads the CSV rows, "cmps" maps the CMPs of
# the tool to their sectors. A street without child CMP takes the child
# sector the ANAP map pairs with its adult one if "anap_child", else none;
# "anap_child": "unique" leaves it blank when the map pairs several.
STREET_SOURCES: dict[str, dict] = {
    "chu-tours-rues": {
        "name": "outil de sectorisation psychiatrique du CHRU de Tours (rues de Tours)",
        "title": "CHRU de Tours",
        "edition": "2026-12-22",
        "url": "https://www.chu-tours.fr/sectorisation-psychiatrie/",
        # "{}" is the street id of the tool, stored as the row's page.
        "link": "https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id={}&sect_type=r&chtours_evol=sectorisation",
        "at": "voie n° {} de l'outil",
        "sha256": "3bdd0c5bcee545757a4c1a271bd9cd40e6ca9899590978febc2ca30b5f31e250",
        "file": TOURS_STREETS_FILE,
        "insee": "37261",
        "rows": tours_rows,
        "anap_child": True,
        "cmps": {
            "Psychiatrie A - CMP": "37G01",
            "Centre Médico Psychologique (CMP) - Clinique Psychiatrique Universitaire (CPU)": "37G02",
            "Centre Médico Psychologique (CMP) - Psychiatrie D": "37G03",
        },
    },
    "chgm-toulouse-rues": {
        "name": "outil « Où consulter ? » du CH Gérard Marchant (rues de Toulouse)",
        "title": "CH Gérard Marchant",
        "edition": "2026-12-22",
        "url": "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php",
        # "{}" is the name the tool searches, stored as the row's page; the
        # link shows the adult CMPs (public=37 for the child ones).
        "link": "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php?search=1&commune=&rue={}&public=38",
        "at": "rue « {} » de l'outil",
        "sha256": "0f3ae698d92a43dd7ded5d796128fcd2f9276ccfad053a23fc1ed6a37d33e964",
        "file": TOULOUSE_STREETS_FILE,
        "insee": "31555",
        "rows": toulouse_rows,
        # Ids of https://www.ch-marchant.fr/centre-medico-psychologique/?id=N,
        # to the sector of the same CMP on Santé.fr (address and phone).
        "cmps": {
            "53": "31G01",  # Villa Albert
            "52": "31G02",  # Arènes, secteur 2
            "51": "31G03",  # Pont des Minimes
            "50": "31G04",  # Port Saint-Sauveur
            "49": "31G05", "60": "31G05",  # Saint-Michel
            "48": "31G06",  # Arènes, secteur 6
            "45": "31G07", "64": "31G07",  # Casselardit, CMP adultes de l'Hôpital La Grave
            "47": "31G08",  # Marengo
            "39": "31I01", "42": "31I01",  # prise en charge CHU
            # Empty page: the only child sector of the CH Gérard Marchant,
            # which the ANAP map pairs with 31G01 and 31G02 in Toulouse.
            "40": "31I02",
            "41": "31I03", "44": "31I03",  # guidance infantile ARSEAA
        },
    },
    "epsm-sarthe-le-mans-rues": {
        "name": "outil « Où consulter ? » de l'EPSM de la Sarthe (rues du Mans)",
        "title": "EPSM de la Sarthe",
        "edition": "2026-12-22",
        "url": "https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/",
        # "{}" is the street id of the tool, stored as the row's page; the
        # link shows the adult CMP (patient=23 for the child one).
        "link": "https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/?patient=26&ville=1&rue={}&s_favorites=1",
        "at": "voie n° {} de l'outil",
        "sha256": "67c13914a5b7b167a7a6e705f9bc4d0e48b22e9e1a6cefd814d190f31e93ad35",
        "file": LEMANS_STREETS_FILE,
        "insee": "72181",
        "rows": street_rows(lemans_label),
        # "Sect.N" is 72G0N; Pradier is 72G04 and Frantz Fanon (Allonnes)
        # 72G05 in the ARS directory. No source ties the child CMPs to
        # 72I01-72I03 (the ARS directory says "Nord" and "Sud"): blank.
        "cmps": {
            "CMP Oyon +de 18 ans . Sect.1 . Le Mans": "72G01",
            "CMP Hélène Chaigneau +de 18 ans . Sect.3 . Le Mans": "72G03",
            "CMP James Pradier +de 18 ans . Le Mans": "72G04",
            "CMP Frantz Fanon +de 18 ans . Allonnes": "72G05",
            "CMP Oyon +de 18 ans . Sect.6 . Le Mans": "72G06",
            "CMP Hélène Chaigneau +de 18 ans . Sect.7 . Le Mans": "72G07",
            "CMP DW Winnicott -de 12 ans . Le Mans": "",
            "CMP Joan Miró -de 12 ans . Le Mans": "",
        },
    },
    "epsm-loiret-orleans-rues": {
        "name": "outil « Où consulter ? » de l'EPSM du Loiret (rues d'Orléans)",
        "title": "EPSM du Loiret",
        "edition": "2026-12-22",
        "url": "https://www.epsm-loiret.fr/ou-consulter/",
        # The tool answers a POST form only: the link is the tool, the row's
        # page its street id.
        "link": "https://www.epsm-loiret.fr/ou-consulter/",
        "at": "voie n° {} de l'outil",
        "sha256": "b6b0780804c2de80b8d5c408382677c28ba7bb53113f0781e9c63a024ca99837",
        "file": ORLEANS_STREETS_FILE,
        "insee": "45234",
        "rows": street_rows(orleans_label),
        # The sector of a CMP is the ANAP one of the towns the tool sends to
        # it (e.g. Olivet: Frantz Fanon, 45G02; Ardon: La Source, 45G05, a
        # sector the ANAP map does not give Orléans). Nord-Est serves no
        # other town: 45G01, the Orléans sector left once Chanzy (45G03) and
        # Frantz Fanon (45G02) are placed, the one of Fleury, where the tool
        # sends "certaines rues" of the canton of Saint-Marc/Argonne.
        "anap_child": "unique",
        "cmps": {
            "CMP Orléans Chanzy": "45G03",
            "CMP Orléans Frantz Fanon": "45G02",
            "CMP Orléans La Source": "45G05",
            "CMP Orléans Nord-Est": "45G01",
            "CMP Fleury Pablo Picasso": "45G01",
            "CMP Saint Jean de Braye": "45G04",
            "CMP Orléans La Bascule": "45I01",
            "CMP Orléans Bourgogne": "45I02",
        },
    },
    "ght-psy-npdc-lille-rues": {
        "name": "outil « Trouver un CMP » du GHT Psychiatrie Nord - Pas-de-Calais (rues de Lille)",
        "title": "GHT Psychiatrie Nord - Pas-de-Calais",
        "edition": "2026-12-22",
        "url": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        # The tool answers a POST form only: the link is the tool, the row's
        # page its street id.
        "link": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        "at": "option n° {} de l'outil",
        "sha256": "e7cfdf60f8831a90b35577c662b1cd312b13fc20733fa94690da87934807c18c",
        "file": LILLE_STREETS_FILE,
        "insee": "59350",
        # Lomme is a town of the tool, without streets: its ANAP part (59G20,
        # 59I04) is the tool's "CMP de l'Hippodrome" (59G20) and "CMP 59I04 Lomme".
        "keep_parts": ("ancienne commune Lomme",),
        # Hellemmes, a town of the tool without streets, is absent from the
        # ANAP map: its part comes from the tool (its town options).
        "town_parts": {"Hellemmes": {"part": "commune associée Hellemmes", "a": "59G21", "c": "59I06", "page": "7663", "pc": "247"}},
        "rows": street_rows(ght_label),
        # The child CMP of the 59G23 streets answers an error (HTTP 500):
        # the ANAP map pairs 59G23 with 59I05.
        "anap_child": True,
        "cmps": {"CMP et CATTP 59G22": "59G22", "CMP 59G23": "59G23", "CMP et CATTP 59G24 Franco Basaglia": "59G24", "CMP 59I04 Lomme": "59I04"},
    },
    "ght-psy-npdc-roubaix-rues": {
        "name": "outil « Trouver un CMP » du GHT Psychiatrie Nord - Pas-de-Calais (rues de Roubaix)",
        "title": "GHT Psychiatrie Nord - Pas-de-Calais",
        "edition": "2026-12-22",
        "url": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        "link": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        "at": "option n° {} de l'outil",
        "sha256": "5b5235bf8b102baa4419a2a4d15b2f5b73c8d20b13ddab9beb32466c313a8138",
        "file": ROUBAIX_STREETS_FILE,
        "insee": "59512",
        "rows": street_rows(ght_label),
        # The child CMP of 132 streets (of all three adult sectors) answers an
        # error (HTTP 500): left blank, since the ANAP pairs 59G13 with 59I13
        # while the tool gives 59I07 to most 59G13 streets.
        # "CMP et CATTP Philippe Paumelle" is 59G12 (its page in the tool:
        # "Secteur 59G12", mail 59g12-cmp@epsm-al.fr).
        "cmps": {"CMP et CATTP Philippe Paumelle": "59G12", "CMP 59G13 Camille Claudel": "59G13", "CMP 59G14 Erasme": "59G14", "CMP 59I07 Roubaix-Centre": "59I07"},
    },
    "ch-lannemezan-tarbes-rues": {
        "name": "recherche par rue des Hôpitaux de Lannemezan (rues de Tarbes)",
        "title": "Hôpitaux de Lannemezan",
        "edition": "2026-12-22",
        "url": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/secteur-de-rattachement/",
        "link": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/secteur-de-rattachement/",
        "at": "rue « {} » de la recherche",
        "sha256": "d70de88c6c4f1f6f1023eb05c3158ace233e0b8dbd72b62145e2d721a6e74eaf",
        "file": TARBES_STREETS_FILE,
        "insee": "65440",
        "rows": tarbes_rows,
        # The search names the pole; the ANAP map pairs both with 65I01.
        "anap_child": True,
        # Pole A1 (Tarbes Nord, Bagnères), whose CMP Camille Claudel has the
        # code 65G01 on Santé.fr, and pole A2 (Tarbes Sud, Lourdes), 65G02 by
        # its antennas. The ANAP map also gives 65G03 in Tarbes, a sector the
        # search never names.
        "cmps": {"Secteur de Tarbes Nord - Bagnères": "65G01", "Secteur de Tarbes Sud - Lourdes": "65G02"},
    },
    "ch-rouffach-mulhouse-rues": {
        "name": "recherche par rue du CH de Rouffach (rues de Mulhouse)",
        "title": "CH de Rouffach",
        # The page's WordPress "modified" date.
        "edition": "2024-05-31",
        "url": "https://www.ch-rouffach.fr/mulhouse/",
        # "{}" is the page of the service the street goes to, stored as the row's page.
        "link": "https://www.ch-rouffach.fr/{}",
        "at": "page {} du CH",
        "sha256": "638eda449eb3d37b522187eb2d882fc34235370279d03f82b47e927c8efe8f1f",
        "file": MULHOUSE_STREETS_FILE,
        "insee": "68224",
        "rows": rouffach_rows,
        "anap_child": True,
        # Each service page names its adult and child sectors (child 68I02
        # or 68I03, as the ANAP map pairs them).
        "cmps": {"CH-MULHOUSE-6": "68G06", "CH-MULHOUSE-7": "68G07", "CH-ROUFFACH-8": "68G08", "CH-ROUFFACH-09": "68G09"},
    },
    "ch-rouffach-strasbourg-rues": {
        "name": "recherche par rue du CH de Rouffach (rues de Strasbourg)",
        "title": "CH de Rouffach",
        "edition": "2024-05-31",
        "url": "https://www.ch-rouffach.fr/strasbourg/",
        # "{}" is the page of the service the street goes to, stored as the
        # row's page. The hus-9 page is a 404 on the CH site.
        "link": "https://www.ch-rouffach.fr/{}",
        "at": "page {} du CH",
        "sha256": "92f0333667a18e36bb4d7a0885d9ddb71d237e22bed07f1923df112b93b0f776",
        "file": STRASBOURG_STREETS_FILE,
        "insee": "67482",
        # The ANAP map pairs 67G04 with both 67I01 and 67I03 in Strasbourg, so
        # its streets get no child sector, the others get 67I03.
        "anap_child": "unique",
        "rows": rouffach_rows,
        # epsan-brumath-4 and -8 redirect to the pages "EPSAN-BRUMATH - G-04"
        # and "G-08", ch-erstein-g-10 is "CH-ERSTEIN - G-10". HUS-9 has no page:
        # HUS (Hopitaux universitaires de Strasbourg) holds a single adult
        # sector in the ANAP map, 67G09, found only in Strasbourg.
        "cmps": {"EPSAN-BRUMATH-4": "67G04", "EPSAN-BRUMATH-8": "67G08", "HUS-9": "67G09", "CH-ERSTEIN-G-10": "67G10"},
    },
    "ch-rouffach-colmar-rues": {
        "name": "recherche par rue du CH de Rouffach (rues de Colmar)",
        "title": "CH de Rouffach",
        "edition": "2024-05-31",
        "url": "https://www.ch-rouffach.fr/colmar/",
        "link": "https://www.ch-rouffach.fr/{}",
        "at": "page {} du CH",
        "sha256": "ebe4f0a8607198b298d13222652de22a532e00e6a4bb68160dc4f1b22fdbb75e",
        "file": COLMAR_STREETS_FILE,
        "insee": "68066",
        "rows": rouffach_rows,
        "anap_child": True,
        # Each service page names its adult sector ("secteur G01 de
        # psychiatrie générale adulte") and the child intersector I01. Three
        # streets go to the services "I-I" and "-", left out with a warning.
        "cmps": {"CH-ROUFFACH-1": "68G01", "CH-ROUFFACH-2": "68G02", "CH-ROUFFACH-3": "68G03"},
    },
    "epsm-marne-reims-rues": {
        "name": "liste alphabétique des voies de Reims de l'EPSM de la Marne (sectorisation psychiatrique)",
        "title": "EPSM de la Marne",
        "edition": "juin 2013",
        # Offline since 2024: the Wayback copy. Its cantons of Reims match
        # the current pages of the services Reims 5 and Reims 6.
        "url": "https://web.archive.org/web/20200919142306/http://epsm-marne.fr/IMG/pdf/SectorisationpsychiatrieREIMSv2013.pdf",
        # "{}" is the page of the PDF, stored as the row's page.
        "link": "https://web.archive.org/web/20200919142306/http://epsm-marne.fr/IMG/pdf/SectorisationpsychiatrieREIMSv2013.pdf#page={}",
        "at": "page {} de la liste",
        "sha256": "4516e99e2da17155d7395844ca9e0f57172c9e5643c7ba1154d030b63a8eb280",
        "file": REIMS_STREETS_FILE,
        "insee": "51454",
        "rows": unique_rows(lambda voie: [reims_label(voie)], "secteur"),
        "anap_child": True,
        # The list gives the sector codes themselves.
        "cmps": {c: c for c in ("51G04", "51G05", "51G06", "51G10")},
    },
    "cpn-nancy-rues": {
        "name": "outil « Trouver mon lieu de soin » du Centre Psychothérapique de Nancy (rues de Nancy)",
        "title": "Centre Psychothérapique de Nancy",
        "edition": "2026-12-22",
        "url": "https://epsytera.fr/cpn/trouver-mon-lieu-de-soin-en-psychiatrie-au-cpn/",
        # "{}" is the page of the CMP the street goes to, stored as the row's page.
        "link": "https://epsytera.fr/cpn/{}/",
        "at": "page {} du CPN",
        "sha256": "b0de50c5f9a6566f1b227986704666da2efc665f8132f5e73d33a6039ab97ab5",
        "file": NANCY_STREETS_FILE,
        "insee": "54395",
        "rows": nancy_rows,
        # The tool has no child answer: 54G04 takes 54I04, the only child
        # sector the ANAP map pairs with it in Nancy; 54G05 (54I02 or 54I04)
        # none.
        "anap_child": "unique",
        # The two CMPs of the pole of the Grand Nancy, the CMPs of the sectors
        # 54G04 and 54G05 on its pages. The ANAP map also gives 54G01 in
        # Nancy, a sector without CMP of its own there.
        "cmps": {"cmp-jacquard": "54G04", "cmp-des-pres-adultes-centre-medico-psychologique": "54G05"},
    },
    "rouvray-rouen-rues": {
        "name": "liste des rues de Rouen du CH du Rouvray (secteurs de psychiatrie)",
        "title": "CH du Rouvray",
        "edition": "juin 2019",
        # Unlinked from the current pages but still online, and kept by the
        # Wayback Machine since 2019.
        "url": "https://www.ch-lerouvray.fr/sites/default/files/files/pages/2019-06/SECTEURS_rues.pdf",
        # "{}" is the page of the PDF, stored as the row's page.
        "link": "https://www.ch-lerouvray.fr/sites/default/files/files/pages/2019-06/SECTEURS_rues.pdf#page={}",
        "at": "page {} de la liste",
        "sha256": "be4874e08190a2de859034f23b76afbffb509f8afc601f66c7bd027e4783e3c7",
        "file": ROUEN_STREETS_FILE,
        "insee": "76540",
        "rows": rouen_rows,
        # The list gives the adult sector numbers and the child sector codes.
        "cmps": {"3": "76G03", "5": "76G05", "9": "76G09", "I01": "76I01", "I02": "76I02", "I03": "76I03"},
    },
    "chai-grenoble-rues": {
        "name": "liste des rues de Grenoble du CH Alpes-Isère (sectorisation du pôle adultes)",
        "title": "CH Alpes-Isère",
        # "VOIES DE GRENOBLE MAJ 18/12/25", put online in May 2026.
        "edition": "décembre 2025",
        "url": "https://ch-alpes-isere.fr/wp-content/uploads/2026/05/GRENOBLE-Sectorisation-Pole-Adultes-Janvier-2026-Plan-et-liste-des-rues-de-Grenoble.pdf",
        # "{}" is the page of the PDF, stored as the row's page.
        "link": "https://ch-alpes-isere.fr/wp-content/uploads/2026/05/GRENOBLE-Sectorisation-Pole-Adultes-Janvier-2026-Plan-et-liste-des-rues-de-Grenoble.pdf#page={}",
        "at": "page {} de la liste",
        "sha256": "25e00f03ae54f8ff626150d34c7cd81387401eda5a173f4566f0d009e3c9c6cf",
        "file": GRENOBLE_STREETS_FILE,
        "insee": "38185",
        "rows": unique_rows(grenoble_label, "cmp"),
        # The list has no child CMP: each adult sector takes the only child
        # sector the ANAP map pairs with it in Grenoble (38G01 and 38G03:
        # 38I01, 38G08: 38I02).
        "anap_child": True,
        # The sectors of the four CMPs in the RéHPsy directory (source
        # "repsy-repertoire-isere-2020", pages 10 and 11). The ANAP map also
        # gives 38G04 in Grenoble, a sector without CMP there.
        "cmps": {"CMP St Eynard": "38G01", "CMP Lanteri-Laura": "38G03", "CMP les Marronniers": "38G08", "CMP Lucien Bonnafé": "38G08"},
    },
    "ptsm21-dijon-rues": {
        "name": "pages des CMP du site « Ma santé mentale en Côte-d'Or » du PTSM 21 (rues de Dijon)",
        "title": "PTSM 21",
        # The CMP pages were last updated in December 2022 (child) and
        # January 2024 (adult).
        "edition": "2026-12-24",
        "url": "https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/",
        # "{}" is the slug of the street's page on the site, listing its
        # CMPs, stored as the row's page.
        "link": "https://www.ptsm21.fr/rues/{}/",
        "at": "page « {} » du site",
        "sha256": "065f43516e0cc1cc9d96f58a70bdf23867c070b73d246d02e07dae264ac62122",
        "file": DIJON_STREETS_FILE,
        "insee": "21231",
        "rows": street_rows(dijon_label, str),
        # The CMPs of the sectors on the pages of the CH La Chartreuse and of
        # the CHU (sources "ptsm21-*" of data/sources/21.json). The 120 adult
        # streets spelled or cut differently on the child pages have no
        # child CMP: the ANAP map pairs each adult sector of Dijon with both
        # child ones (373 and 163 streets for Carnot).
        "cmps": {
            "CMP CATTP HDJ CARNOT – CHLC": "21G05",
            "CMP CATTP LES COTEAUX DU SUZON -CHLC": "21G02",
            "CMP – CATTP Is-Sur-Tille – CHU DIJON": "21I01",
            "CMP CATTP HDJ Unité de Soins Petits Pas (de la naissance à 6 ans) – CHLC": "21I02",
        },
    },
}


def select_options(page: str, select: str, value: str = r"\d+") -> list[tuple[str, str]]:
    """
    The (value, label) options of the select of a search form whose opening
    tag contains `select` (its id or name), without the empty option. `value`
    is the pattern of the option values (numeric ids by default; r'[^"]+' for
    forms whose values are slugs or names).

    >>> select_options('<select name="rue"><option value="">Toutes</option><option value="1" >11 NOVEMBRE (RUE DU)</option></select>', 'name="rue"')
    [('1', '11 NOVEMBRE (RUE DU)')]
    >>> select_options('<select id="communes" data-choices><option value="">-</option><option value="l-abergement"\\n >L&#039;Abergement</option></select>', 'id="communes"', r'[^"]+')
    [('l-abergement', "L'Abergement")]
    """
    m = re.search(r"<select[^>]*" + re.escape(select) + r".*?</select>", page, re.S)
    if m is None:
        raise ValueError(f"no select {select!r} in the page: it changed")
    return options(m.group(0), value)


def options(markup: str, value: str = r"\d+") -> list[tuple[str, str]]:
    """
    The (value, label) of the `<option>` tags of `markup` whose value matches
    the pattern `value`, unescaped: the body of select_options, also used on
    option lists that come without their select (FacetWP facets).

    >>> options('<option value="bouaye">BOUAYE (44340)</option><option value="">-</option>', r'[^"]+')
    [('bouaye', 'BOUAYE (44340)')]
    """
    return [
        (html.unescape(v), html.unescape(label).strip())
        for v, label in re.findall(r'<option value="(' + value + r')"[^>]*>([^<]*)', markup)
    ]


def form_build_id(page: str, form: str = "") -> str:
    """
    The "form_build_id" of a Drupal form, which the next post of the form
    sends: the first of the page, or of the first form whose opening tag
    contains `form` (a page can hold several forms).

    >>> form_build_id('<input type="hidden" name="form_build_id" value="form-x1" />')
    'form-x1'
    >>> form_build_id('<form id="a"><input name="form_build_id" value="form-a" /></form><form class="b"><input name="form_build_id" value="form-b" />', 'class="b"')
    'form-b'
    """
    m = re.search("<form[^>]*" + re.escape(form) + '.*?name="form_build_id" value="([^"]+)"' if form else 'name="form_build_id" value="([^"]+)"', page, re.DOTALL)
    if m is None:
        raise ValueError("no form_build_id in the page: it changed")
    return m.group(1)

def line_triples(text: str, second: re.Pattern, third: re.Pattern) -> list[tuple[str, str, str]]:
    """
    The (line, next line, line after) of a PDF page text whose two next lines
    match `second` and `third`, the layout of the street lists (a street,
    then its codes, each on its own line).

    >>> line_triples("NOM\\nAbbé Miroy (rue)\\n4\\n51G06\\njuin 2013\\n", re.compile(r"\\d+"), re.compile(r"51G\\d\\d"))
    [('Abbé Miroy (rue)', '4', '51G06')]
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return [
        (lines[i], lines[i + 1], lines[i + 2])
        for i in range(len(lines) - 2)
        if second.fullmatch(lines[i + 1]) and third.fullmatch(lines[i + 2])
    ]


def write_table(path: Path, rows: list[dict[str, str]]) -> str:
    """Write a street table CSV (columns: the keys of the first row) and return its SHA-256."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_table(path: Path) -> list[dict[str, str]]:
    """The rows of a street table CSV, e.g. ``[{"id": "9600", "voie": "BELLE-ISLE (rue de)", "cmp": "..."}]``."""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def add_street_table(*, key: str, rows: list[dict[str, str]], entries: list[dict], sectors: dict[str, dict]) -> list[list]:
    """
    Turn the commune of a street table into a street index.

    Parameters
    ----------
    key : str
        Key of STREET_SOURCES, e.g. "chu-tours-rues".
    rows : list[dict[str, str]]
        read_table of its file.
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries). The commune's
        entry gets ``"streets": True``, the source as "g" and no parts but
        those of "keep_parts" (former communes the tool leaves out, e.g.
        "ancienne commune Lomme"), each with its former source as "g", and
        those of "town_parts" (towns of the tool absent from the ANAP map,
        e.g. Hellemmes, also a search alias), from the tool.
    sectors : dict[str, dict]
        Sectors of the build, for a check: every sector must exist.

    Returns
    -------
    list[list]
        Street rows [label, commune index, qualifier, parsed qualifier,
        adult, child, page], e.g. ``["Belle-Isle rue", 2104, "", [],
        "37G03", "37I02", 9600]``.
        Streets without adult CMP (in Orléans "MARTROI (Place du)", for
        which the tool has no result) are left out.

    Raises
    ------
    ValueError
        For a CMP missing from "cmps", a sector missing from `sectors`, or
        a street without child CMP whose adult sector the ANAP map pairs
        with several child sectors in the commune (the child sector would be
        a guess) unless its "anap_child" is "unique".
    """
    src = STREET_SOURCES[key]
    idx = next(i for i, e in enumerate(entries) if e["insee"] == src["insee"])
    entry = entries[idx]
    parsed = src["rows"](rows)
    unknown = sorted({c for p in parsed for c in p[2:4] if c} - src["cmps"].keys())
    if unknown:
        raise ValueError(f"{key}: CMPs without a sector in STREET_SOURCES: {unknown}")

    def anap_child(adult: str) -> str:
        # The child sectors paired with the adult one, else all those of the commune.
        children = {p["c"] for p in entry["parts"] if p["a"] == adult} or {p["c"] for p in entry["parts"]}
        if len(children) != 1:
            if src["anap_child"] == "unique":
                return ""
            raise ValueError(f"{key}: {entry['name']} pairs {adult} with child sectors {sorted(children)}, expected one")
        return children.pop()

    out = []
    for label, qualifier, adult, child, page in parsed:
        if not adult:
            # A street the tool has no adult CMP for: no sector to show.
            logger.warning(f"{key}: no adult CMP for {label!r} ({page}), left out")
            continue
        a = src["cmps"][adult]
        out.append([label, idx, qualifier, parse_qualifier(qualifier), a, src["cmps"][child] if child else anap_child(a) if src.get("anap_child") else "", page])
    towns = src.get("town_parts", {})
    absent = sorted(({c for r in out for c in r[4:6] if c} | {p[k] for p in towns.values() for k in "ac"}) - sectors.keys())
    if absent:
        raise ValueError(f"{key}: sectors absent from the build: {absent}")
    # The former communes the tool leaves out keep their part and its source.
    kept = [p | {"g": entry.get("g", entry["d"])} for p in entry["parts"] if p["part"] in src.get("keep_parts", ())]
    entry.update(streets=True, parts=kept + [p | {"label": f"{entry['name']} ({p['part']})"} for p in towns.values()], g=key)
    entry["alias"] += [t for t in towns if t not in entry["alias"]]
    return out
