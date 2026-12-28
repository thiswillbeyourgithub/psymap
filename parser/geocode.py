"""
GPS position of the structures (CMP, CATTP, hospital...), from their
address, with the geocoder of the Base Adresse Nationale (BAN).

The build stays offline and reproducible: the geocoder answers live in a
versioned extract, paths.GEOCODE_FILE, one row per (department, address)
as printed in the data file, or followed by the commune named by the
structure when it prints no town (`located_address`: "mairie 339 rue
Broustra, Sore" for the "CMP de Sore"):

    d,a,lat,lon,score,type,street,postcode,city,oldcity,citycode
    94,"1, allée Mozart, 94470 Boissy Saint Léger",48.75435,2.50444,0.96,housenumber,Allee Mozart,94470,Boissy-Saint-Léger,,94004

`build_data.py fetch-geocode` (run after a build) sends the addresses of the
data files that are not in the extract yet to the batch endpoint of the
geocoder (GEOCODE_URL, one CSV upload per GEOCODE_BATCH addresses) and
appends their rows (`--all` sends every address again), asking again
without the postcode when the answer is refused (`geocode`). The build then
gives each structure whose answer passes `accept` an "ll" key, `[lat, lon]`.

The extract keeps every answer, even refused ones, so that tuning `accept`
needs no new fetch, only a build. A wrong position is worse than none (it
would send a patient to the wrong street or town), so an answer is kept
only when:

- it is a house number, a street or a locality (never the mere centre of a
  commune, the geocoder's answer to an address it does not know), with a
  score of at least MIN_SCORE, or MIN_NAMED_SCORE when the address prints
  the street of the answer and its commune word for word
  (`named_street`: "30, rue Ampère Zone Industrielle St Joseph, MANOSQUE,
  04100", 0.44);
- it is in the right department: that of the postcode of the address, or,
  for an address printed without postcode ("146, rue Charles de Gaulle"),
  that of the sector (the geocoder puts this one in Bures-sur-Yvette, 91);
- it is in the right commune: the town printed with the postcode is the
  commune of the answer or its former commune ("Equeurdreville-Hainneville,
  50110 Cherbourg-en-Cotentin"), which drops "1049, route de Montélimar,
  26200 DIEULEFIT", placed on the route de Dieulefit of Montélimar (a typo
  in the town, "57340 MOHRANGE", is forgiven when the postcode agrees). A
  postcode printed alone must be that of the answer; an address with
  neither ("54 Allée Daret") must name the commune or get an exact house
  number (score 0.8 or more);
- it is on the right street: at least half of the distinctive words of the
  street of the answer (not "rue", "de", "saint"...) are in the address,
  give or take a typo, or its last one, the surname of a street named
  after someone ("rue Montaudié" for "Rue Jean Baptiste de Montaudié").
  This drops "3, rue Henri Dunant, 91700
  Fleury-Mérogis", answered "Rue Hannah Arendt" because the geocoder does
  not know the street.

Before sending, `query_text` drops what the geocoder cannot read: postal
boxes ("BP 65714", "Cedex 1") and the names of buildings or hospitals
printed before the street ("Hôpital Albert Chenevier, Pavillon Rist, 40, rue
de Mesly, 94010 Créteil Cedex" is sent as "40, rue de Mesly, 94010 Créteil"),
buildings, floors and doors ("Bâtiment P", "2e étage", "Porte P23"), the
brackets naming an entrance or another street ("(Entrée rue Auguste
Lefebvre)", `without_asides`, also ignored by `accept`) and what follows
the town.

A structure whose printed address the geocoder cannot place gets its query
from paths.GEOCODE_OVERRIDES_FILE, one row per structure with the columns
code (sector), name and address (its "n" and "a", as printed: one sector
may print one name at several addresses, and a new printed address must be
looked at again), query, evidence_url (the official page or file giving
that address) and note (for the maintainers: why, and when the answer is
only a street or a quarter). The query replaces the located
address everywhere, in the key of the extract and for `accept`, while the
data keeps the printed address: "13 Route de Vaux-sur-Aure, 14400 Bayeux"
for the "13 route de vaux, 14400 Bayeux" of the CMP adultes du CH de Bayeux
(14G05), which the geocoder sends to the Route de Vaux of Vaux-sur-Aure.

Written with Claude Code.
"""

from __future__ import annotations

import csv
import difflib
import io
import json
import re
import unicodedata
import urllib.request
import uuid
from dataclasses import astuple, dataclass, fields
from pathlib import Path
from typing import Iterable

from paths import COMMUNES_FILE, GEOCODE_FILE, GEOCODE_OVERRIDES_FILE

GEOCODE_URL = "https://data.geopf.fr/geocodage/search/csv"
GEOCODE_BATCH = 1000
MIN_SCORE = 0.5
# Floor for an answer whose street and commune are both printed word for
# word in the address (named_street): its score is low only because of the other words
# ("Espace Georges Canguilhem, Impasse Victoria, Vichy", 0.46).
MIN_NAMED_SCORE = 0.35
PRECISE_TYPES = {"housenumber", "street", "locality"}
# The geocoder refuses longer queries.
MAX_QUERY = 200

POSTCODE_RE = re.compile(r"\b(\d{5})\b")
BOX_RE = re.compile(r"\b(?:cedex(?:\s*\d+)?|(?:BP|CS|TSA)\s*\d+)\b", re.IGNORECASE)
# A postcode printed in two pieces ("25 110 Baume-Les-Dames"), not a house
# number ("12 100 rue ...").
SPACED_POSTCODE_RE = re.compile(r"(?<![\w.])(\d{2}) (\d{3})(?=\s+(?!(?:rue|av|avenue|bd|boulevard|bis|ter|place|chemin|route|all[ée]e|impasse|quai)\b)[^\W\d])", re.IGNORECASE)
# Segments naming a building, a floor or a door ("Bâtiment P", "2ème étage",
# "Porte P23"): never part of a street, they only blur the answer.
NOISE_RE = re.compile(
    r"(?:b[aâ]t(?:iment)?\b|porte\s+(?:n°\s*)?[a-z]?\d|entr[ée]e\b|[ée]tage\b|niveau\b|immeuble\b|pavillon\b|unit[ée]\b"
    r"|\d+\s*(?:er|e|[eè]me)\s+[ée]tage\b)",
    re.IGNORECASE,
)
# Words of a street name that do not tell streets apart ("Place de
# l'Ancienne Gare Routière" is not the "Rue de l'ancienne école").
# Words naming a kind of street.
STREET_TYPES = set(
    "rue avenue boulevard place chemin route impasse allee quai cours square residence cite lotissement "
    "voie passage faubourg sentier parvis esplanade promenade traverse montee".split()
)
# Named housing estates rather than streets.
ESTATES = {"residence", "lotissement", "cite"}
GENERIC = STREET_TYPES | set(
    "quartier zone zac za lieu dit hameau rond point le la les de du des d l et a au aux en sur sous ancien ancienne "
    "saint sainte docteur general marechal president professeur".split()
)
ABBREVIATIONS = {
    "r": "rue", "av": "avenue", "bd": "boulevard", "pl": "place", "res": "residence", "lot": "lotissement",
    "dr": "docteur", "st": "saint", "ste": "sainte", "gal": "general", "gen": "general",
    "mal": "marechal", "pdt": "president", "pr": "professeur",
}


@dataclass
class Position:
    """
    Geocoder answer for one address of the data file (a row of the extract).

    Parameters
    ----------
    d : str
        Department of the record the address is printed in ("94").
    a : str
        Address as printed in the data file.
    lat, lon : float | None
        Position of the answer, None when the geocoder found nothing.
    score : float
        Geocoder score, 0 to 1.
    type : str
        Geocoder result type ("housenumber", "street", "municipality"...).
    street : str
        Street of the answer ("Rue Docteur Charcot (Équeurdreville-Hainneville)").
    postcode, city, oldcity, citycode : str
        Postcode, commune, former commune ("" if none) and INSEE code of
        the answer.
    """

    d: str
    a: str
    lat: float | None
    lon: float | None
    score: float
    type: str
    street: str
    postcode: str
    city: str
    oldcity: str
    citycode: str


FIELDS = [f.name for f in fields(Position)]


def words(text: str) -> list[str]:
    """
    Lowercase words of a text, without accents, abbreviations expanded.

    Examples
    --------
    >>> words("56, rue du Dr V. Leplat, 59150 Wattrelos")
    ['56', 'rue', 'du', 'docteur', 'v', 'leplat', '59150', 'wattrelos']
    """
    # Apostrophes split words ("Boutons d’Or"), whatever their glyph.
    text = re.sub(r"['’]", " ", text.lower()).replace("œ", "oe").replace("æ", "ae")
    ascii_text = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode()
    return [ABBREVIATIONS.get(w, w) for w in re.findall(r"[a-z0-9]+", ascii_text)]


def compact(text: str) -> str:
    """
    Letters of a text, for comparing town names written differently.

    Examples
    --------
    >>> compact("Marseille 13e"), compact("L'Île-Rousse")
    ('marseille', 'lilerousse')
    """
    return "".join(w for w in words(text) if not re.search(r"\d", w))


def query_text(address: str) -> str:
    """
    Text to send to the geocoder for an address of the data file.

    Parameters
    ----------
    address : str
        Address as printed.

    Returns
    -------
    str
        The address without postal boxes and without the leading segments
        that hold no number (building, hospital names), cut to MAX_QUERY.

    Examples
    --------
    >>> query_text("Hôpital Albert Chenevier, Pavillon Rist, 40, rue de Mesly, 94010 Créteil Cedex")
    '40, rue de Mesly, 94010 Créteil'
    >>> query_text("134, route d'Espagne, BP 65714 - 31057 Toulouse Cedex 1")
    "134, route d'Espagne, 31057 Toulouse"
    >>> query_text("Place Charles de Gaulle, 88150 Thaon-les-Vosges")
    'Place Charles de Gaulle, 88150 Thaon-les-Vosges'
    >>> query_text("30, rue Ampère, MANOSQUE, 04100")
    '30, rue Ampère, 04100 MANOSQUE'
    >>> query_text("12, rue du Val d’Osne, Bâtiment P, 94410 Saint-Maurice, Unité Louise Michel, Porte P23")
    '12, rue du Val d’Osne, 94410 Saint-Maurice'
    >>> query_text("45, porte de la ville 73330 PONT DE BEAUVOISIN")
    '45, porte de la ville 73330 PONT DE BEAUVOISIN'
    >>> query_text("21, rue Thiers, 88000, Epinal, Porte 2")
    '21, rue Thiers, 88000, Epinal'
    >>> query_text("Muzillac (56190), 3 rue du Stade")
    '3 rue du Stade, 56190 Muzillac'
    >>> query_text("Mairie d'Eauze - Place de la République -BP 20 - 32800 EAUZE")
    'Place de la République, 32800 EAUZE'
    >>> query_text("Rue de l'Eden, Le Manuesca, 3e étage, MANOSQUE, 04100")
    "Rue de l'Eden, Le Manuesca, 04100 MANOSQUE"
    >>> query_text("Service Lebovici - CH Lens - 99, route de la Bassée (Entrée rue Auguste Lefebvre), 62307 Lens")
    '99, route de la Bassée, 62307 Lens'
    """
    text = without_asides(bare(address))
    # "-BP 20 - 32800 EAUZE" leaves "- 32800 EAUZE".
    parts = [p.strip(" -–") for p in re.split(r",|\s[-–]\s", text)]
    parts = [p for p in parts if p]
    # A postcode printed after its town: put it back in front.
    if len(parts) > 1 and POSTCODE_RE.fullmatch(parts[-1]):
        parts[-2:] = [f"{parts[-1]} {parts[-2]}"]
    # A town printed first with its postcode in brackets: put it last, the
    # geocoder sent "Muzillac (56190), 3 rue du Stade" to Illzach.
    town_first = re.fullmatch(r"([^\d()]+?)\s*\((\d{5})\)", parts[0]) if len(parts) > 1 else None
    if town_first:
        parts = parts[1:] + [f"{town_first[2]} {town_first[1]}"]
    # Floors and buildings go first, so that the "3" of "3e étage" is not
    # taken for a house number below.
    parts = [q for q in map(_without_noise, parts) if q] or parts
    # The first segment with a digit holds the street number or the postcode:
    # what comes before is a name, unless it is the street itself ("Place
    # Charles de Gaulle" followed by the postcode).
    first = next((i for i, p in enumerate(parts) if re.search(r"\d", p)), 0)
    if first:
        names = [bool(set(words(p)) & STREET_TYPES) for p in parts]
        # The segments naming a street right before the last one before
        # `first` ("route d'Arca, Res. Sampiero").
        start = max((i for i in range(first) if names[i]), default=None)
        while start and names[start - 1]:
            start -= 1
        if not POSTCODE_RE.fullmatch(re.search(r"\d+", parts[first]).group()):
            parts = parts[first:]
        # A postcode with no street in its segment: the street has no number
        # and comes before it ("Mairie d'Eauze - Place de la République -
        # 32800 EAUZE", "avenue Jean Nicoli - Dispensaire 20250 Corte").
        elif start is not None and not names[first]:
            parts = parts[start:]
        elif not POSTCODE_RE.fullmatch(parts[first].split()[0]):
            parts = parts[first:]
    # What follows the town is a building or a door too, unless the postcode
    # stands alone before it ("21, rue Thiers, 88000, Epinal").
    town = max((i for i, p in enumerate(parts) if POSTCODE_RE.search(p)), default=0)
    if town:
        parts = parts[: town + 1 + bool(POSTCODE_RE.fullmatch(parts[town]))]
    return ", ".join(parts)[:MAX_QUERY]


def _without_noise(part: str) -> str:
    """
    A segment of an address without the building, floor or door it
    names: empty, or the street it also names ("Immeuble Futura rue
    Degenestais"), but not the street of an entrance ("Entrée rue X").
    A segment with the postcode stays whole.

    Examples
    --------
    >>> _without_noise("Immeuble Futura rue Degenestais"), _without_noise("2ème étage"), _without_noise("Entrée rue X")
    ('rue Degenestais', '', '')
    """
    if POSTCODE_RE.search(part) or not NOISE_RE.match(part):
        return part
    w = part.split()
    street = next((i for i, x in enumerate(w) if set(words(x)) & STREET_TYPES), None)
    return " ".join(w[street:]) if street and not words(part)[0].startswith("entr") else ""


def without_asides(address: str) -> str:
    """
    Address without the brackets that name another street, an entrance,
    a building or a floor: the geocoder answers the street of "(Entrée rue
    Auguste Lefebvre)" instead of the route de la Bassée, and that street,
    printed word for word, would pass `named_street`. Other brackets (a
    postcode, a town) stay.

    Examples
    --------
    >>> without_asides("20 rue des Bordes (Entrée Place de la Charité) 71500 LOUHANS")
    '20 rue des Bordes 71500 LOUHANS'
    >>> without_asides("7, rue des Chanoines (2e étage), 80200 Péronne")
    '7, rue des Chanoines, 80200 Péronne'
    >>> without_asides("87 avenue d’Altkirch Hôpital du Hasenrain (Mulhouse)")
    '87 avenue d’Altkirch Hôpital du Hasenrain (Mulhouse)'
    """

    def aside(m: re.Match) -> str:
        inner = m.group(1)
        return "" if set(words(inner)) & STREET_TYPES or NOISE_RE.search(inner) else m.group(0)

    return re.sub(r"\s*\(([^()]*)\)", aside, address)


def bare(address: str) -> str:
    """
    Address without its post box nor Cedex, its postcode in one piece.

    Examples
    --------
    >>> bare("4 Rue de Provence – 25 110 Baume-Les-Dames")
    '4 Rue de Provence – 25110 Baume-Les-Dames'
    >>> bare("Bâtiment 12 100 rue de Paris, BP 11 69 000 Lyon cedex 03")
    'Bâtiment 12 100 rue de Paris,  69000 Lyon '
    """
    return SPACED_POSTCODE_RE.sub(r"\1\2", BOX_RE.sub("", address))


def printed_town(address: str) -> tuple[str, str]:
    """
    Last postcode of an address and the town printed with it.

    Examples
    --------
    >>> printed_town("1049, route de Montélimar, 26200 DIEULEFIT Cedex")
    ('26200', 'DIEULEFIT')
    >>> printed_town("30, rue Ampère, MANOSQUE, 04100")
    ('04100', 'MANOSQUE')
    >>> printed_town("7, Rue Nicolas Colbert, 58210")
    ('58210', '')
    >>> printed_town("Avenue du Président Kennedy, Le Grand Quevilly (76120)")
    ('76120', 'Le Grand Quevilly')
    >>> printed_town("Muzillac (56190), 3 rue du Stade")
    ('56190', 'Muzillac')
    >>> printed_town("146, rue Charles de Gaulle")
    ('', '')
    """
    text = bare(address)
    found = list(POSTCODE_RE.finditer(text))
    if not found:
        return "", ""
    m = found[-1]
    after = re.split(r"[,(]|\s[-–]\s", text[m.end() :])
    town = after[0].strip(" )")
    if not town:
        # "88000, Epinal", "MANOSQUE, 04100" or "Le Grand Quevilly (76120)",
        # not "7, Rue Nicolas Colbert, 58210".
        before = [p.strip(" (") for p in re.split(r",|\s[-–]\s", text[: m.start()]) if p.strip(" (")]
        around = [p.strip() for p in after[1:2]] + before[-1:]
        if text[: m.start()].rstrip().endswith("("):
            around.reverse()
        town = next((p for p in around if p and not re.search(r"\d", p) and not set(words(p)) & STREET_TYPES), "")
    return m.group(1), town


def same_street(address: str, street: str, last: bool = False) -> bool:
    """
    Whether at least half of the distinctive words of the street of an
    answer are in the address, give or take a typo, or its last one: the
    name of a street named after someone, whose first names the address
    often leaves out. With `last`, the last one is needed.

    Examples
    --------
    >>> same_street("3, rue Henri Dunant, 91700 Fleury-Mérogis", "Rue Hannah Arendt")
    False
    >>> same_street("1B, avenue Flemming, 64400 OLORON", "Avenue Alexander Fleming")
    True
    >>> same_street("73, avenue Saint Marcel, 13011 Marseille 11e", "Avenue de saint menet")
    False
    >>> same_street("80, rue des Maçons", "Rue Docteur Charcot (Équeurdreville-Hainneville)")
    False
    >>> same_street("173, rue Montaudié – 46000 CAHORS", "Rue Jean Baptiste de Montaudié")
    True
    >>> same_street("49 Rue Henri Groues Dit Abbe Pierre", "Rue Henri Amédée Bellivier")
    False

    A typo needs two words of five letters or more: "Anne" is not a typo
    of "Jeanne" (the geocoder does not know the rue Sainte-Anne of Nîmes).

    >>> same_street("1, rue Sainte-Anne, 30000 Nîmes", "Rue Jeanne d'Arc")
    False

    A housing estate is not the street the address names (the geocoder
    does not know the place Micheli of Ghisonaccia).

    >>> same_street("Place Micheli, 20240 Ghisonaccia", "Résidence San Michele")
    False
    >>> same_street("25 les Hautes Plaines, 91940 Les Ulis", "Residence les Hautes Plaines")
    True
    >>> same_street("rue Jacques Gavini, 20090 Ajaccio", "Rue Jacques Dominati", last=True)
    False
    """
    distinctive = distinctive_words(street)
    printed = words(address)
    kind = words(street)[:1]
    if kind and kind[0] in ESTATES and kind[0] not in printed and set(printed) & (STREET_TYPES - ESTATES):
        return False

    def found(word: str) -> bool:
        return any(
            w == word or (min(len(w), len(word)) >= 5 and difflib.SequenceMatcher(None, w, word).ratio() >= 0.8) for w in printed
        )

    if last:
        return bool(distinctive) and found(distinctive[-1])
    return 2 * sum(map(found, distinctive)) >= len(distinctive) or bool(distinctive) and found(distinctive[-1])


def distinctive_words(street: str) -> list[str]:
    """
    Words of a street name that tell streets apart.

    Examples
    --------
    >>> distinctive_words("Rue Docteur Charcot (Équeurdreville-Hainneville)")
    ['charcot']
    """
    return [w for w in words(re.sub(r"\(.*?\)", "", street)) if w not in GENERIC]


def named_street(p: Position) -> bool:
    """
    Whether the address prints, word for word, the street of the answer (one
    with a distinctive word, not "Place de l'Église") and its commune.

    Examples
    --------
    >>> p = Position(d="03", a="Espace Georges Canguilhem, Impasse Victoria, Vichy", lat=46.1, lon=3.4,
    ...              score=0.46, type="street", street="Impasse Victoria", postcode="03200", city="Vichy",
    ...              oldcity="", citycode="03310")
    >>> named_street(p)
    True
    >>> from dataclasses import replace
    >>> named_street(replace(p, a="Hôpital de Vichy", street="Rue de l'Hôpital"))
    False
    >>> named_street(replace(p, a="Centre La Cordelière, Vichy", street="Place des Cordeliers"))
    False
    >>> named_street(replace(p, a="Impasse Victoria"))
    False
    """
    distinctive = distinctive_words(p.street)
    printed = tuple(words(without_asides(p.a)))
    return (
        bool(distinctive)
        and _contains(printed, tuple(words(p.street)))
        and _contains(printed, tuple(words(p.city)))
    )


def same_town(address: str, p: Position) -> bool:
    """
    Whether the answer is in the town of the address (or its former one).

    Examples
    --------
    >>> p = Position(d="26", a="", lat=0, lon=0, score=0.5, type="street", street="Route de Dieulefit",
    ...              postcode="26200", city="Montélimar", oldcity="", citycode="26198")
    >>> same_town("1049, route de Montélimar, 26200 DIEULEFIT", p)
    False
    >>> same_town("Quartier Beausseret, 26200 Montélimar Cedex", p)
    True
    >>> same_town("64 rue verte, à Calais", p)
    False
    >>> same_town("12, rue Pierre Julien, 26200", p)
    True
    >>> same_town("4 rue Pierre Julien, 26200 Montélirma", p)
    True
    >>> same_town("4 rue Pierre Julien, 26300 Montélirma", p)
    False
    >>> from dataclasses import replace
    >>> same_town("26 rue Jean Charcot au Havre", replace(p, city="Le Havre"))
    True
    """
    towns = [compact(t) for t in (p.city, p.oldcity) if t]
    postcode, town = printed_town(address)
    if town:
        town = compact(town)
        # "57340 MOHRANGE" for Morhange: a typo is forgiven when the
        # postcode agrees, which keeps "76120 Le grand quevilly" away
        # from Le Petit-Quevilly (76140).
        typo = postcode == p.postcode and any(difflib.SequenceMatcher(None, t, town).ratio() >= 0.8 for t in towns)
        return typo or any(t in town or town in t for t in towns)
    if postcode:
        # "7, Rue Nicolas Colbert, 58210": the postcode names the commune.
        return postcode == p.postcode
    printed = compact(address)
    # "26 rue Jean Charcot au Havre": "au" is "à le", "aux" is "à les".
    towns += [f"au{t[2:]}" for t in towns if t.startswith("le")] + [f"aux{t[3:]}" for t in towns if t.startswith("les")]
    # "54 Allée Daret", in a sector of the Landes: no town to check, only
    # an exact house number is trusted (the department is checked apart).
    return any(t in printed for t in towns) or (p.type == "housenumber" and p.score >= 0.8)


def accept(p: Position) -> bool:
    """
    Whether a geocoder answer is precise and in the right place (see the
    module docstring).

    Parameters
    ----------
    p : Position
        Answer for one address.

    Returns
    -------
    bool
        True when the position can be shown.

    Examples
    --------
    >>> p = Position(d="53", a="146, rue Charles de Gaulle", lat=48.7, lon=2.2, score=0.97,
    ...              type="housenumber", street="Rue Charles de Gaulle", postcode="91440",
    ...              city="Bures-sur-Yvette", oldcity="", citycode="91122")
    >>> accept(p)
    False
    >>> from dataclasses import replace
    >>> accept(replace(p, d="91"))  # no town printed: the department is checked
    True
    >>> accept(replace(p, a="146, rue Charles de Gaulle, 91440 Bures-sur-Yvette"))
    True

    A lieu-dit named after its commune is not the bare town a page prints:
    « Ussel » alone went to the hamlet Ussel, 3 km from the town.

    >>> accept(replace(p, d="19", a="Ussel", type="street", street="Ussel", city="Ussel", postcode="19200", citycode="19275"))
    False
    """
    if p.lat is None or p.type not in PRECISE_TYPES:
        return False
    if p.street and words(p.street) == words(p.city):
        return False
    if p.score < MIN_SCORE and not (p.score >= MIN_NAMED_SCORE and named_street(p)):
        return False
    postcode, _ = printed_town(p.a)
    if postcode:
        # Cedex postcodes (94010 for 94000) share the department digits, 3
        # of them overseas (97411 Saint-Pierre de La Réunion).
        n = 3 if postcode.startswith("97") else 2
        if postcode[:n] != p.postcode[:n]:
            return False
    elif not p.citycode.startswith(p.d):
        return False
    return same_town(p.a, p) and same_street(without_asides(p.a), p.street)


def read_towns(path: Path = COMMUNES_FILE) -> dict[str, list[str]]:
    """
    Names of the communes of each department, from the local copy of the
    official list (official_communes.load_communes keeps it fresh).
    """
    return {d: [c["nom"] for c in communes] for d, communes in json.loads(path.read_text(encoding="utf-8")).items()}


def town_hint(texts: Iterable[str], towns: Iterable[str]) -> str:
    """
    The one commune named by the first text that names exactly one (a
    shorter name inside a longer one, "Saint-André" in "Saint-André-de-Cubzac",
    does not count; nor do names of less than 4 letters).

    Examples
    --------
    >>> towns = ["Lourdes", "Lannemezan", "Bagnères-de-Bigorre", "Bourg", "Bourg-de-Bigorre", "Ger"]
    >>> town_hint(["CMP Sweet Home, Lourdes", "CMP Sweet Home, Lourdes (Hôpitaux de Lannemezan)"], towns)
    'Lourdes'
    >>> town_hint(["CMP Gambetta, Bagnères-de-Bigorre", "Pour Bourg-de-Bigorre et Lannemezan"], towns)
    'Bagnères-de-Bigorre'
    >>> town_hint(["CMP Les Tilleuls", "Pour Bourg-de-Bigorre et Lannemezan", "À Lourdes"], towns)
    'Lourdes'
    >>> town_hint(["CMP de Ger"], towns)
    ''
    """
    names = [(tuple(words(t)), t) for t in towns if len(compact(t)) >= 4]
    for text in texts:
        w = tuple(words(text))
        spans = [
            (i, i + len(n), t) for n, t in names for i in range(len(w) - len(n) + 1) if w[i : i + len(n)] == n
        ]
        # Keep a match only if no longer one covers it.
        found = {t for i, j, t in spans if not any(a <= i and j <= b and b - a > j - i for a, b, _ in spans)}
        if len(found) == 1:
            return found.pop()
    return ""


def located_address(s: dict, towns: Iterable[str]) -> str:
    """
    Address of a structure as sent to the geocoder: with the commune named
    by its name, or by an "À ..." of its note, when it prints a street but
    no town ("CMP de Sore", "mairie 339 rue Broustra"); otherwise the
    geocoder places the street in any town of France. A bare place
    ("Beaupréau", "Mairie") gets no hint: "Beaupréau, Cholet" would be
    placed on the avenue de Beaupréau of Cholet.

    Examples
    --------
    >>> located_address({"n": "CMP de Sore", "a": "mairie 339 rue Broustra"}, ["Sore", "Pissos"])
    'mairie 339 rue Broustra, Sore'
    >>> located_address({"n": "CMP de Sore", "a": "339 rue Broustra, 40430 Sore"}, ["Sore"])
    '339 rue Broustra, 40430 Sore'
    >>> located_address({"n": "CMP", "a": "200 avenue de la Gare", "note": "Au Bourg-d'Oisans (38520) ; "
    ...                  "la page imprime 38250, celui de Villard-de-Lans."}, ["Le Bourg-d'Oisans", "Villard-de-Lans"])
    "200 avenue de la Gare, Le Bourg-d'Oisans"
    >>> located_address({"n": "CATTP", "a": "1881 avenue du Père Soulas", "note": "Son CMP est à Mèze."}, ["Mèze"])
    '1881 avenue du Père Soulas'
    >>> located_address({"n": "CSMP de Beaupréau (CH de Cholet)", "a": "Beaupréau"}, ["Cholet"])
    'Beaupréau'
    >>> located_address({"n": "CSM de Dax", "a": "1 rue labadie - Dax", "note": "Antenne à Soustons."},
    ...                 ["Dax", "Soustons"])
    '1 rue labadie - Dax'
    """
    a = s["a"]
    if any(printed_town(a)) or not (re.search(r"\d", a) or set(words(a)) & GENERIC):
        return a
    printed = tuple(words(a))
    if any(_contains(printed, tuple(words(t))) for t in towns):
        return a
    # "À Mayenne (53100)", "Au Bourg-d'Oisans", opening a sentence of the
    # note: where the structure is, not the other towns the note names
    # ("son CMP du Clos du Moulin est à Mèze").
    places = [
        {"Au": "le ", "Aux": "les "}.get(article, "") + place
        for article, place in re.findall(r"(?:^|[.;]\s+)(À|Au|Aux)\s+([^;,.()]+)", s.get("note") or "")
    ]
    # Name without its brackets first: "CPEA (Hennebont)" is a fallback,
    # "CMP Sweet Home, Lourdes (Hôpitaux de Lannemezan)" is not ambiguous.
    town = town_hint([re.sub(r"\(.*?\)", "", s["n"]), s["n"], *places], towns)
    return f"{a}, {town}" if town else a


def _contains(text: tuple[str, ...], part: tuple[str, ...]) -> bool:
    """Whether a sequence of words is inside another."""
    return any(text[i : i + len(part)] == part for i in range(len(text) - len(part) + 1)) if part else False


def read_positions(path: Path = GEOCODE_FILE) -> dict[tuple[str, str], Position]:
    """
    Read the versioned extract.

    Parameters
    ----------
    path : Path
        CSV file (FIELDS columns).

    Returns
    -------
    dict[tuple[str, str], Position]
        Rows by (department, address); empty when the file does not exist.
    """
    if not path.exists():
        return {}
    out = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            row["lat"] = float(row["lat"]) if row["lat"] else None
            row["lon"] = float(row["lon"]) if row["lon"] else None
            row["score"] = float(row["score"] or 0)
            out[(row["d"], row["a"])] = Position(**row)
    return out


def write_positions(positions: Iterable[Position], path: Path = GEOCODE_FILE) -> None:
    """
    Write the extract, sorted by department and address so a refresh is a
    readable diff.

    Parameters
    ----------
    positions : Iterable[Position]
        Rows to write.
    path : Path
        CSV file.
    """
    rows = sorted(positions, key=lambda p: (p.d, p.a))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        for p in rows:
            coords = ["", ""] if p.lat is None else [f"{p.lat:.5f}", f"{p.lon:.5f}"]
            w.writerow([p.d, p.a, *coords, f"{p.score:.2f}", *astuple(p)[5:]])


def _multipart(fields: list[tuple[str, str]], file_name: str, content: bytes) -> tuple[bytes, str]:
    """Body and Content-Type of a multipart/form-data upload of one CSV file."""
    boundary = uuid.uuid4().hex
    out = io.BytesIO()
    for name, value in fields:
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    out.write(
        f'--{boundary}\r\nContent-Disposition: form-data; name="data"; filename="{file_name}"\r\n'
        "Content-Type: text/csv\r\n\r\n".encode()
    )
    out.write(content)
    out.write(f"\r\n--{boundary}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={boundary}"


def geocode(addresses: list[tuple[str, str]], url: str = GEOCODE_URL) -> list[Position]:
    """
    Geocode addresses with the BAN batch endpoint, one upload per
    GEOCODE_BATCH addresses.

    A refused answer for an address printing its town is asked again
    without the postcode, which the data file sometimes gets wrong ("61 r
    des tilleuls, 30000 Nîmes" for 30900 went to the rue des Piboules); the
    second answer replaces the first one when it passes `accept` and names
    the last word of the printed street (not the "Rue Jacques Dominati"
    for the "rue Jacques Gavini" of Ajaccio, 20090).

    Parameters
    ----------
    addresses : list[tuple[str, str]]
        (department, address as printed) pairs.
    url : str
        Batch endpoint.

    Returns
    -------
    list[Position]
        One per address, accepted or not (see `accept`).
    """
    out = _ask([(d, a, query_text(a)) for d, a in addresses], url)
    again = [i for i, p in enumerate(out) if not accept(p) and printed_town(p.a)[1]]
    retry = _ask([(out[i].d, out[i].a, without_postcode(query_text(out[i].a))) for i in again], url)
    for i, p in zip(again, retry):
        if accept(p) and same_street(without_asides(p.a), p.street, last=True):
            out[i] = p
    return out


def without_postcode(query: str) -> str:
    """
    Query without its postcode.

    Examples
    --------
    >>> without_postcode("61 r des tilleuls, 30000 Nîmes")
    '61 r des tilleuls, Nîmes'
    >>> without_postcode("Avenue du Président Kennedy, Le Grand Quevilly (76120)")
    'Avenue du Président Kennedy, Le Grand Quevilly'
    """
    return re.sub(r"\s*\(?\b\d{5}\b\)?", "", query).replace(", ,", ",").strip(" ,")


def _ask(queries: list[tuple[str, str, str]], url: str) -> list[Position]:
    """
    Answers of the batch endpoint to (department, address as printed,
    query) triples, in the same order.
    """
    out = []
    for start in range(0, len(queries), GEOCODE_BATCH):
        batch = queries[start : start + GEOCODE_BATCH]
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["i", "q"])
        for i, (_, _, q) in enumerate(batch):
            w.writerow([i, q])
        # Without a byte order mark the endpoint guesses the encoding, and
        # reads a small batch as Latin-1: "Rue des Pres, 76400 Fécamp" became
        # "FÃ©camp", answered "Chemin des Hauts Camps 76400 Saint-Léonard".
        body, ctype = _multipart([("columns", "q")], "addresses.csv", buf.getvalue().encode("utf-8-sig"))
        req = urllib.request.Request(url, data=body, headers={"Content-Type": ctype}, method="POST")
        with urllib.request.urlopen(req, timeout=300) as resp:
            answer = resp.read().decode("utf-8-sig")
        for row in csv.DictReader(io.StringIO(answer)):
            d, a, _ = batch[int(row["i"])]
            out.append(
                Position(
                    d=d,
                    a=a,
                    lat=float(row["latitude"]) if row["latitude"] else None,
                    lon=float(row["longitude"]) if row["longitude"] else None,
                    score=float(row["result_score"] or 0),
                    type=row["result_type"],
                    street=row["result_street"],
                    postcode=row["result_postcode"],
                    city=row["result_city"],
                    oldcity=row["result_oldcity"],
                    citycode=row["result_citycode"],
                )
            )
    return out


def structure_records(data: dict) -> Iterable[tuple[str, str, dict]]:
    """
    Yield (sector code, department, structure) for every structure of a
    data dict, in the sectors and in the units (code "").

    Parameters
    ----------
    data : dict
        Data dict, or any dict with "sectors" and "units".
    """
    for code, sector in data["sectors"].items():
        for s in sector["st"]:
            yield code, sector["d"], s
    for unit in data["units"]:
        for s in unit["st"]:
            yield "", unit["d"], s


def read_overrides(path: Path = GEOCODE_OVERRIDES_FILE) -> dict[tuple[str, str, str], str]:
    """
    The geocoder queries replacing the address of a few structures (see
    the module docstring).

    Parameters
    ----------
    path : Path
        CSV with the columns code, name, address, query, evidence_url, note.

    Returns
    -------
    dict[tuple[str, str, str], str]
        Query by (sector code, structure name, printed address), e.g.
        ``{("14G05", "CMP adultes du CH de Bayeux", "13 route de vaux, 14400
        Bayeux"): "13 Route de Vaux-sur-Aure, 14400 Bayeux"}``.

    Raises
    ------
    ValueError
        On a structure listed twice, an empty query or an evidence_url that
        is not http(s).
    """
    out = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["code"], r["name"], r["address"])
            if key in out:
                raise ValueError(f"{path.name}: {key} listed twice")
            if not r["query"].strip() or not r["evidence_url"].startswith(("https://", "http://")):
                raise ValueError(f"{path.name}: {key} needs a query and an http(s) evidence_url")
            out[key] = r["query"]
    return out


def unmatched_overrides(data: dict, overrides: dict[tuple[str, str, str], str]) -> list[str]:
    """
    The overrides naming no structure, e.g. ``["14G05 'CMP adultes du CH de
    Bayeu' '13 route de vaux, 14400 Bayeux'"]``, for the build to refuse: a
    renamed or moved structure must not lose its position silently.
    """
    known = {(code, s["n"], s["a"]) for code, _, s in structure_records(data) if s.get("a")}
    return [f"{code} {name!r} {a!r}" for code, name, a in overrides if (code, name, a) not in known]


def geocoded_addresses(
    data: dict, towns: dict[str, list[str]], overrides: dict[tuple[str, str, str], str] | None = None
) -> Iterable[tuple[tuple[str, str], dict]]:
    """
    Yield ((department, located_address or query of `read_overrides`),
    structure) for every structure of a data dict with an address: the keys
    of the extract.
    """
    overrides = overrides or {}
    for code, d, s in structure_records(data):
        if s.get("a"):
            yield (d, overrides.get((code, s["n"], s["a"])) or located_address(s, towns.get(d, []))), s


def add_positions(
    data: dict,
    positions: dict[tuple[str, str], Position],
    towns: dict[str, list[str]],
    overrides: dict[tuple[str, str, str], str] | None = None,
) -> dict[str, int]:
    """
    Give each structure with a known position its "ll" key, [lat, lon].

    Parameters
    ----------
    data : dict
        Data dict with "sectors" and "units"; modified in place.
    positions : dict[tuple[str, str], Position]
        The extract (read_positions).
    towns : dict[str, list[str]]
        Communes of each department (read_towns), for `located_address`.
    overrides : dict[tuple[str, str, str], str] | None
        Queries replacing some addresses (read_overrides).

    Returns
    -------
    dict[str, int]
        Structures with an address: "placed", "refused" (answer refused by
        `accept`), "missing" (address not in the extract yet: run
        `fetch-geocode`).
    """
    counts = {"placed": 0, "refused": 0, "missing": 0}
    for key, s in geocoded_addresses(data, towns, overrides):
        p = positions.get(key)
        if p is None:
            counts["missing"] += 1
        elif not accept(p):
            counts["refused"] += 1
        else:
            s["ll"] = [p.lat, p.lon]
            counts["placed"] += 1
    return counts
