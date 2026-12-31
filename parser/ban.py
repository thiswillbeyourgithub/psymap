"""
Approximate sectors for the streets missing from the street indexes, from
the Base Adresse Nationale (BAN).

The problem: in Paris, Saint-Denis and Montreuil the sector depends on the
street, and the street indexes of the guides are frozen at their edition (the
Paris one is from 2021). A street created or renamed since (e.g. "Allée
Yvette Guilbert", Paris 17e) is in no index, so the app could only say "the
sector depends on the street".

The answer here: the sectors are contiguous areas, so the sector of the
nearest indexed streets is a good guess. The BAN gives the position of every
address of France; at build time, for each BAN street of those communes that
is absent from the index, the nearest index rows are computed and written to
the data file as "voie" records:

    ["Allée Yvette Guilbert", 1301, "75117_9987", [[5512, 40], [5530, 210]]]
    # BAN name, commune index, BAN street id, [[street row, distance in m]]

The app (web/search.js) shows them when a typed street is not in the index,
marked "approximatif", with the advice to check with the CMP. Only BAN
streets are offered: a name in neither the index nor the BAN stays "not
found".

The BAN files are large (6 MB for Paris, compressed) and change every week
at the same URL, so they are not read at build time: `build_data.py
fetch-ban` downloads them and writes a compact versioned extract (paths.
BAN_FILE, about 3 MB), one line per street of the communes of
STREET_COMMUNES with the position of each house number:

    id,insee,name,points
    75117_9987,75117,Allée Yvette Guilbert,1:2.3146:48.8887 2:2.3143:48.8889 8:2.3141:48.8885

(4 decimals: about 10 m, plenty to find the nearest street). The build
checks its SHA-256 (BAN_SOURCE) like the ANAP extract: a refresh is a
reviewed commit, and the build stays offline and reproducible.

Matching an index label ("Bayard rue", "Eugène Leblanc v.") to a BAN name
("Rue Bayard", "Villa Eugène Leblanc") is done on the significant words: the
BAN name minus its first word (the street type) and minus the articles must
equal the start of the label, and one of the remaining label words (the
abbreviated type) must start with the first letter of the BAN type ("v." for
"Villa"). This loose rule needs no table of abbreviations; it only decides
which BAN streets count as already indexed and where the index rows are,
and a miss only costs a row its position (about 800 of the 7100 rows,
mostly squares, bridges and promenades without house numbers).

The same department files also give the street list of the search
completion and suggestions (ban_streets.py).

Developed with Claude Code.
"""

from __future__ import annotations

import csv
import gzip
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator

from communes import normalize_name

# The source as cited by the app: "{}" of "link" is the BAN street id, so
# each approximate result links to the BAN page of its street, which shows
# it on a map. "sha256" is the hash of paths.BAN_FILE, checked by the build
# (the `fetch-ban` command prints the new one).
BAN_SOURCE: dict[str, str] = {
    "name": "Base Adresse Nationale (extrait du 28/12/2026)",
    "title": "Base Adresse Nationale",
    "edition": "2026-12-28",
    "url": "https://adresse.data.gouv.fr/donnees-nationales",
    "link": "https://adresse.data.gouv.fr/base-adresse-nationale/{}",
    "at": "voie {}",
    "sha256": "66992997a9c83d1bbe862a3a739b6ee7980821468579fdd6523ef1d991d9b591",
    # Hash of paths.BAN_STREETS_FILE, written by the same `fetch-ban`.
    "streets_sha256": "64a8e8ed52ad271cc013e07a738ea32d8fc74a6e3ac10dbbf80d06f6e4472ada",
}

# One file per department, refreshed weekly at the same URL (no dated
# archive is published, hence the versioned extract).
BAN_CSV_URL = "https://adresse.data.gouv.fr/data/ban/adresses/latest/csv/adresses-{dept}.csv.gz"

# The communes whose sector depends on the street (a street index exists in
# the guides): the 20 Paris arrondissements, Montreuil and Saint-Denis. The
# build checks that every commune with a street index is listed here.
STREET_COMMUNES: frozenset[str] = frozenset({f"751{i:02d}" for i in range(1, 21)} | {"93048", "93066"})

# Articles and prepositions, absent from the index labels ("Abbé Groult rue"
# for "Rue de l'Abbé Groult"), so ignored on both sides. Same words as
# STOPWORDS in web/streets.js, which ignores them in typed queries.
STOPWORDS = frozenset({"de", "du", "des", "la", "le", "les", "l", "d", "a", "au", "aux", "et"})

# Search radius around a missing street, and how much farther than the
# nearest row another sector still counts as a candidate: at 40 m from one
# sector and 400 m from another, only the first is shown; at 40 m and 150 m,
# both are, since the boundary may run between them.
RADIUS_M = 600.0
MARGIN_M = 250.0
MAX_SECTORS = 3
# Grid cell size for the neighbour search (see nearest_rows).
CELL_M = 100.0
# Metres per degree around Paris (48.86° N), precise enough at this scale.
M_PER_DEG_LAT = 111_200.0
M_PER_DEG_LON = 111_320.0 * math.cos(math.radians(48.86))


@dataclass
class Voie:
    """
    One BAN street.

    Attributes
    ----------
    id : str
        BAN street id, e.g. "75117_9987" (the first two parts of the
        address ids "75117_9987_00012_bis"), the key of its page on adresse.data.gouv.fr.
    insee : str
        Commune (Paris: arrondissement) INSEE code, e.g. "75117".
    name : str
        Official name, type first, e.g. "Allée Yvette Guilbert".
    points : list[tuple[int, float, float]]
        (house number, longitude, latitude), one per number, sorted.
    """

    id: str
    insee: str
    name: str
    points: list[tuple[int, float, float]]


def ban_rows(path: Path) -> Iterator[dict[str, str]]:
    """
    The addresses of a downloaded BAN department file (`adresses-XX.csv.gz`,
    ";"-separated, columns id, numero, rep, nom_voie, code_insee, lon,
    lat...), minus the "Voie B/3"-like names (unnamed technical ways of
    Paris): nobody types them.
    """
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            if "/" not in r["nom_voie"]:
                yield r


def read_ban_csv(*, path: Path, insee: frozenset[str]) -> list[Voie]:
    """
    Streets of some communes from a BAN department file.

    Parameters
    ----------
    path : Path
        A downloaded `adresses-XX.csv.gz` (ban_rows).
    insee : frozenset[str]
        INSEE codes of the communes to keep.

    Returns
    -------
    list[Voie]
        Sorted by id. The addresses of former communes merged into a
        kept one are skipped. A number with several
        suffixes ("12", "12 bis") keeps its first position.
    """
    voies: dict[str, Voie] = {}
    seen: set[tuple[str, int]] = set()
    for r in ban_rows(path):
        if r["code_insee"] not in insee:
            continue
        # The addresses of a former commune merged into a kept one (e.g.
        # Pierrefitte-sur-Seine, code_insee_ancienne_commune 93059,
        # inside Saint-Denis 93066 since 2025) are not covered by the
        # street index of the current commune: the guide gives them
        # their own sector (93G03), so the nearest Saint-Denis streets
        # would give a wrong one. They are left out of the extract.
        old = r.get("code_insee_ancienne_commune") or r["code_insee"]
        if old != r["code_insee"]:
            continue
        # "75117_9987_00012_bis" -> "75117_9987": commune, street, then
        # the number and its suffix.
        vid = "_".join(r["id"].split("_")[:2])
        n = int(r["numero"])
        if (vid, n) in seen:
            continue
        seen.add((vid, n))
        v = voies.setdefault(vid, Voie(id=vid, insee=r["code_insee"], name=r["nom_voie"], points=[]))
        v.points.append((n, round(float(r["lon"]), 4), round(float(r["lat"]), 4)))
    for v in voies.values():
        v.points.sort()
    return [voies[k] for k in sorted(voies)]


def write_extract(*, voies: list[Voie], path: Path) -> None:
    """Write the versioned extract (format in the module docstring)."""
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "insee", "name", "points"])
        for v in voies:
            w.writerow([v.id, v.insee, v.name, " ".join(f"{n}:{lon:.4f}:{lat:.4f}" for n, lon, lat in v.points)])


def read_extract(path: Path) -> list[Voie]:
    """
    Read the versioned extract back.

    Examples
    --------
    >>> import tempfile
    >>> p = Path(tempfile.mkdtemp()) / "ban.csv"
    >>> v = [Voie(id="75117_9987", insee="75117", name="Allée Yvette Guilbert", points=[(1, 2.3146, 48.8887)])]
    >>> write_extract(voies=v, path=p)
    >>> read_extract(p) == v
    True
    """
    with path.open(encoding="utf-8", newline="") as f:
        return [
            Voie(
                id=r["id"],
                insee=r["insee"],
                name=r["name"],
                points=[(int(n), float(lon), float(lat)) for n, lon, lat in (p.split(":") for p in r["points"].split())],
            )
            for r in csv.DictReader(f)
        ]


def ban_key(name: str) -> tuple[str, tuple[str, ...]]:
    """
    Type word and significant words of a BAN street name.

    Examples
    --------
    >>> ban_key("Rue de la Légion d'Honneur")
    ('rue', ('legion', 'honneur'))
    """
    toks = normalize_name(name).split()
    return toks[0], tuple(t for t in toks[1:] if t not in STOPWORDS)


def match_label(label: str, voies: dict[tuple[str, ...], list[Voie]]) -> Voie | None:
    """
    The BAN street of an index label, among the streets of its commune.

    Parameters
    ----------
    label : str
        Index label, type last and abbreviated: "Légion d'honneur place, rue".
    voies : dict[tuple[str, ...], list[Voie]]
        Streets of the commune by significant words (ban_key).

    Returns
    -------
    Voie | None
        The longest label start that is a BAN street whose type is one of
        the remaining words, by full prefix ("pass." for "Passage") before
        first letter ("bd" for "Boulevard"). A label without type (the
        Montreuil index: "Pierre Curie") takes the street when only one
        has those words.

    Examples
    --------
    >>> v = [Voie(id=i, insee="75101", name=n, points=[])
    ...      for i, n in enumerate(["Rue Bayard", "Villa Bayard", "Place Bayard", "Passage Bayard"])]
    >>> by = {}
    >>> for x in v: by.setdefault(ban_key(x.name)[1], []).append(x)
    >>> [match_label(lab, by).name for lab in ("Bayard rue", "Bayard v.", "Bayard pass.", "Bayard pl.")]
    ['Rue Bayard', 'Villa Bayard', 'Passage Bayard', 'Place Bayard']
    >>> match_label("Bayard", by) is None
    True
    """
    toks = normalize_name(label).split()
    for k in range(len(toks), 0, -1):
        cands = voies.get(tuple(t for t in toks[:k] if t not in STOPWORDS))
        if not cands:
            continue
        tail = toks[k:]
        if not tail:
            if len(cands) == 1:
                return cands[0]
            continue
        types = [(ban_key(v.name)[0], v) for v in cands]
        for ok in (lambda typ, w: typ.startswith(w), lambda typ, w: typ[0] == w[0]):
            hits = [v for typ, v in types if any(ok(typ, w) for w in tail)]
            if hits:
                return hits[0]
    return None


def voies_by_words(
    voies: list[Voie], place: Callable[[Voie], str] = lambda v: v.insee
) -> dict[str, dict[tuple[str, ...], list[Voie]]]:
    """
    The streets of each place (by default the commune) by significant
    words (ban_key), the lookup of match_label.

    Examples
    --------
    >>> v = [Voie(id="a", insee="75117", name="Rue Bayard", points=[]), Voie(id="b", insee="75108", name="Rue Bayard", points=[])]
    >>> {k: {w: [x.id for x in xs] for w, xs in d.items()} for k, d in voies_by_words(v).items()}
    {'75117': {('bayard',): ['a']}, '75108': {('bayard',): ['b']}}
    >>> [x.id for x in voies_by_words(v, place=lambda x: x.insee[:2])["75"][("bayard",)]]
    ['a', 'b']
    """
    out: dict[str, dict[tuple[str, ...], list[Voie]]] = {}
    for v in voies:
        out.setdefault(place(v), {}).setdefault(ban_key(v.name)[1], []).append(v)
    return out


def in_ranges(ranges: list[list[int | None]] | None, n: int) -> bool:
    """
    Whether a house number is in the ranges of an index row.

    Same rule as numberStatus in web/streets.js (strict parity), for the
    positions of the rows; an unparsed qualifier (None) or a whole street
    ([]) takes every number.

    Examples
    --------
    >>> in_ranges([[1, 1, 49]], 7), in_ranges([[1, 1, 49]], 8), in_ranges([[0, 50, None]], 120)
    (True, False, True)
    """
    if not ranges:
        return True
    return any((p is None or n % 2 == p) and n >= a and (b is None or n <= b) for p, a, b in ranges)


def _xy(lon: float, lat: float) -> tuple[float, float]:
    """Planar metres (equirectangular around Paris), for distances."""
    return lon * M_PER_DEG_LON, lat * M_PER_DEG_LAT


def nearest_rows(
    *, points: list[tuple[float, float]], grid: dict[tuple[int, int], list[tuple[float, float, int]]]
) -> dict[int, float]:
    """
    Distance from a street to each index row around it.

    The rows' house numbers are bucketed in CELL_M squares (`grid`), so
    only the cells within RADIUS_M of a point are scanned: a Paris
    arrondissement has about 8000 numbers, and comparing each of the 1200
    missing streets with all of them would take minutes in pure Python.

    Parameters
    ----------
    points : list[tuple[float, float]]
        Planar positions (_xy) of the house numbers of the street.
    grid : dict
        Cell -> [(x, y, street row index)] of the indexed numbers.

    Returns
    -------
    dict[int, float]
        Street row index -> smallest distance in metres, rows within
        RADIUS_M only.
    """
    reach = math.ceil(RADIUS_M / CELL_M)
    best: dict[int, float] = {}
    for x, y in points:
        cx, cy = int(x // CELL_M), int(y // CELL_M)
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                for px, py, row in grid.get((cx + dx, cy + dy), ()):
                    d = math.hypot(px - x, py - y)
                    if d <= RADIUS_M and d < best.get(row, math.inf):
                        best[row] = d
    return best


def sample(points: list, k: int = 8) -> list:
    """
    At most k evenly spaced items, first and last included: a long street
    is followed along its length without scanning every number.

    Examples
    --------
    >>> sample(list(range(100)), 4)
    [0, 33, 66, 99]
    >>> sample([1, 2], 4)
    [1, 2]
    """
    if len(points) <= k:
        return points
    return [points[round(i * (len(points) - 1) / (k - 1))] for i in range(k)]


def approx_voies(*, voies: list[Voie], streets: list[list], entries: list[dict]) -> list[list]:
    """
    The "voie" records: BAN streets absent from the index, with their
    nearest index rows.

    Parameters
    ----------
    voies : list[Voie]
        The extract (read_extract).
    streets : list[list]
        Street rows of the data file ([label, commune index, qualifier,
        ranges, adult, child, page]).
    entries : list[dict]
        Communes of the data file (CommuneTable.entries).

    Returns
    -------
    list[list]
        [BAN name, commune index, BAN id, [[row, metres], ...]] for each
        missing street that has index rows within RADIUS_M: the nearest row
        of each sector pair (adult, child), nearest first, at most
        MAX_SECTORS pairs, within MARGIN_M of the nearest.

    Notes
    -----
    A BAN street counts as indexed when its name matches a row of its own
    commune or, in Paris, of any arrondissement: the Paris guide puts a few
    streets in the wrong arrondissement, and the app finds them anyway (its
    street search ranks the arrondissement without filtering on it).
    """
    # Streets by significant words, per commune and per city ("75" for all
    # of Paris, else the commune itself).
    city = lambda insee: "75" if insee.startswith("75") else insee  # noqa: E731
    by_insee = voies_by_words(voies)
    by_city = voies_by_words(voies, place=lambda v: city(v.insee))
    # The significant words of every indexed street per city, and the house
    # numbers of the rows placed on the map (grids, per commune).
    indexed: set[tuple[str, tuple[str, ...]]] = set()
    grids: dict[str, dict[tuple[int, int], list[tuple[float, float, int]]]] = {}
    for row, (label, ci, _q, ranges, *_rest) in enumerate(streets):
        insee = entries[ci]["insee"]
        v = match_label(label, by_insee.get(insee, {}))
        if v is None:
            # A row in the wrong arrondissement ("Lecourbe rue" printed in
            # the 5e) still marks its street as indexed, but gets no
            # position: its numbers are not where the row says.
            other = match_label(label, by_city.get(city(insee), {}))
            if other is not None:
                indexed.add((city(insee), ban_key(other.name)[1]))
            continue
        indexed.add((city(insee), ban_key(v.name)[1]))
        # A row split by house numbers is placed at its own numbers; when
        # none of them is in the BAN (a range ending before the first
        # number), at the whole street.
        pts = [p for p in v.points if in_ranges(ranges, p[0])] or v.points
        grid = grids.setdefault(insee, {})
        for _n, lon, lat in pts:
            x, y = _xy(lon, lat)
            grid.setdefault((int(x // CELL_M), int(y // CELL_M)), []).append((x, y, row))
    index_of = {e["insee"]: i for i, e in enumerate(entries)}
    out = []
    for v in voies:
        if (city(v.insee), ban_key(v.name)[1]) in indexed or v.insee not in grids:
            continue
        near = nearest_rows(points=[_xy(lon, lat) for _n, lon, lat in sample(v.points)], grid=grids[v.insee])
        picked: list[list] = []
        pairs: set[tuple[str, str]] = set()
        for row, d in sorted(near.items(), key=lambda x: (x[1], x[0])):
            pair = (streets[row][4], streets[row][5])
            if pair in pairs:
                continue
            if picked and (d > picked[0][1] + MARGIN_M or len(picked) == MAX_SECTORS):
                break
            pairs.add(pair)
            picked.append([row, round(d)])
        if picked:
            out.append([v.name, index_of[v.insee], v.id, picked])
    return out
