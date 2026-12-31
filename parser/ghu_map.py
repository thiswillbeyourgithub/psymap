"""
The sectors of the Paris streets from the map of the GHU Paris, where it
replaces the street index of the Psycom 2021 guide.

The problem: the Paris street index is frozen at 2021, and for the 17e the
CPOA (the Paris psychiatric emergency service) tells caregivers it is out of
date and to use the map of the GHU Paris instead
(https://www.ghu-paris.fr/fr/annuaire-des-structures-medicales/carte). That
map draws each adult sector as a polygon, one GeoJSON per sector
(GHU_URL), but gives no street list.

The answer here: every house number of the Base Adresse Nationale (the
versioned extract of ban.py) gets the sector whose polygon holds it, or the
nearest polygon when it falls in none (a few dozen numbers on the edge of
the arrondissement). Each index row of the arrondissement then takes the
sector of its numbers; a row whose numbers fall in several sectors is split
into one row per sector, the limit between two runs of numbers being put
just before the first number of the next run (map_row). The rows keep their
page of the guide, and get an 8th element citing the map, plus a note when
the guide gave another sector (and the qualifier of the guide row as "q" in
the pieces of a split row):

    ["Berthier bd", 16, "1-13", [[1, 1, 13]], "75G19", "75I09", 254,
     {"g": "ghu-carte-secteurs", "n": "Le guide Psycom 2021 donnait 75G20-21."}]

The child sector of the row is the guide's: the GHU map only draws the
adult sectors.

Which arrondissements follow the map is a maintainer decision, recorded in
APPLIED. Following another one is a data change: add the source entries of
its GeoJSON files (data/sources/75.json, keys geojson_key) and its code to
APPLIED, run `build_data.py ghu-map` (it writes paths.GHU_FILE from the
pinned files and prints its new hash for GHU_SHA256), then build. Before
deciding, `build_data.py ghu-compare <insee>` prints the rows of any
arrondissement of GHU_IDS the map would change (compare_rows).

Developed with Claude Code.
"""

from __future__ import annotations

import csv
import math
from collections import Counter
from pathlib import Path

from ban import Voie, _xy, in_ranges, match_label, voies_by_words
from communes import parse_qualifier

# The map page, cited by the rows that follow it, and the URL of the
# GeoJSON of a sector ("{}": its id on the map, GHU_IDS).
MAP_KEY = "ghu-carte-secteurs"
GHU_URL = "https://www.ghu-paris.fr/fr/stratis-common/get-sector-kml/{}"

# Ids of the adult sector polygons of the map (the <select id="edit-sector">
# of the map page), per arrondissement whose guide rows have several adult
# sectors. The names inside the GeoJSON files are too irregular to be read
# ("Secteurs adultes 75G22 – 18ème arrondissement", "Secteur 75G08/09"),
# hence this table. The map has no 75G29 in the 20e, and draws the 75G17
# and 75G18 of the 16e as one polygon (id 221), so the 16e is left out.
GHU_IDS: dict[str, dict[str, int]] = {
    "75115": {"75G14": 101, "75G15": 100, "75G16": 99},
    "75117": {"75G19": 105, "75G20-21": 104},
    "75118": {"75G22": 107, "75G23": 108, "75G24": 106},
    "75119": {"75G25": 110, "75G26": 109},
    "75120": {"75G27": 112, "75G28": 114},
}

# The arrondissements whose index rows follow the map (maintainer decision).
APPLIED = ("75117",)

# Hash of paths.GHU_FILE, checked by the build (`ghu-map` prints the new one).
GHU_SHA256 = "225613d591303cc028cff1231621c204fb6cb18a2c24ccf7a13ca07efb81b346"

PSYCOM_NOTE = "Le guide Psycom 2021 donnait {sector}{numbers}."

Ring = list[tuple[float, float]]


def geojson_key(ghu_id: int) -> str:
    """
    Key of data/sources/75.json of the GeoJSON of a sector.

    >>> geojson_key(105)
    'ghu-carte-secteur-105'
    """
    return f"ghu-carte-secteur-{ghu_id}"


def read_geojson(data: dict) -> Ring:
    """
    The outer ring of the only polygon of a sector GeoJSON, as (lon, lat).

    >>> read_geojson({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {},
    ...     "geometry": {"type": "Polygon", "coordinates": [[[2.0, 48.0], [2.1, 48.0], [2.0, 48.1], [2.0, 48.0]]]}}]})
    [(2.0, 48.0), (2.1, 48.0), (2.0, 48.1), (2.0, 48.0)]
    """
    geoms = [f["geometry"] for f in data["features"]]
    if len(geoms) != 1 or geoms[0]["type"] != "Polygon" or len(geoms[0]["coordinates"]) != 1:
        raise ValueError(f"expected one polygon without hole, got {[g['type'] for g in geoms]}")
    return [(float(lon), float(lat)) for lon, lat in geoms[0]["coordinates"][0]]


def write_polygons(*, polygons: dict[str, dict[str, Ring]], path: Path) -> None:
    """
    Write the versioned polygons: one line per sector, the points as
    "lon:lat" separated by spaces, as printed by the GeoJSON.

    >>> import tempfile
    >>> p = Path(tempfile.mkdtemp()) / "ghu.csv"
    >>> polys = {"75117": {"75G19": [(2.3, 48.8), (2.31, 48.8), (2.3, 48.81), (2.3, 48.8)]}}
    >>> write_polygons(polygons=polys, path=p)
    >>> read_polygons(p) == polys
    True
    """
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["insee", "sector", "points"])
        for insee, sectors in sorted(polygons.items()):
            for sector, ring in sorted(sectors.items()):
                w.writerow([insee, sector, " ".join(f"{lon!r}:{lat!r}" for lon, lat in ring)])


def read_polygons(path: Path) -> dict[str, dict[str, Ring]]:
    """The versioned polygons back: {insee: {sector: ring}} (write_polygons)."""
    out: dict[str, dict[str, Ring]] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            ring = [(float(lon), float(lat)) for lon, lat in (p.split(":") for p in r["points"].split())]
            out.setdefault(r["insee"], {})[r["sector"]] = ring
    return out


def inside(ring: Ring, lon: float, lat: float) -> bool:
    """
    Whether a point is inside a ring (ray casting, even-odd rule).

    >>> square = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)]
    >>> inside(square, 0.5, 0.5), inside(square, 1.5, 0.5)
    (True, False)
    """
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def distance_m(ring: Ring, lon: float, lat: float) -> float:
    """
    Distance in metres from a point to the edge of a ring (planar, ban._xy).

    >>> square = [(2.0, 48.0), (2.001, 48.0), (2.001, 48.001), (2.0, 48.001), (2.0, 48.0)]
    >>> round(distance_m(square, 2.0005, 48.002))
    111
    """
    px, py = _xy(lon, lat)
    best = math.inf
    pts = [_xy(x, y) for x, y in ring]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        dx, dy = bx - ax, by - ay
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


def sector_at(polygons: dict[str, Ring], lon: float, lat: float) -> tuple[str, bool]:
    """
    The sector of a point: the one whose polygon holds it (the first in code
    order if two overlap), else the nearest polygon.

    Returns
    -------
    tuple[str, bool]
        (sector code, whether a polygon holds the point).

    Examples
    --------
    >>> polys = {"A": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], "B": [(2.0, 0.0), (3.0, 0.0), (3.0, 1.0), (2.0, 1.0)]}
    >>> sector_at(polys, 2.5, 0.5), sector_at(polys, 1.2, 0.5)
    (('B', True), ('A', False))
    """
    for code in sorted(polygons):
        if inside(polygons[code], lon, lat):
            return code, True
    return min(sorted(polygons), key=lambda code: distance_m(polygons[code], lon, lat)), False


def qualifier_text(ranges: list[list[int | None]]) -> str:
    """
    The Paris notation of ranges (communes.parse_qualifier reads it back).

    >>> qualifier_text([[1, 1, 41], [0, 2, None]])
    '1-41, 2-FIN'
    >>> qualifier_text([[1, 43, 111], [0, 60, 60]])
    '43-111, 60'
    """
    return ", ".join(f"{a}" if a == b else f"{a}-{'FIN' if b is None else b}" for _, a, b in ranges)


def map_row(row: list, voie: Voie | None, polygons: dict[str, Ring]) -> tuple[list[list], Counter]:
    """
    The rows an index row becomes on the map, and its moved numbers.

    Each range of the row (both sides for a whole street) is cut into runs
    of consecutive BAN numbers of the same sector; a run reaches up to the
    number before the next run (2 less, same side), the last one up to the
    end of the range. A range without BAN number takes the sector of most
    numbers of the row.

    Parameters
    ----------
    row : list
        Street row [label, commune index, qualifier, ranges, adult, child,
        page] of the guide.
    voie : Voie | None
        Its BAN street (ban.match_label), None when unmatched.
    polygons : dict[str, Ring]
        Adult sectors of the arrondissement on the map.

    Returns
    -------
    tuple[list[list], Counter]
        The new rows, each with the 8th element {"g": MAP_KEY, "n": note}
        (note only when the guide gave another sector), one per sector,
        keeping the qualifier when the row is not split, else with the
        guide's one as "q"; and the numbers per (guide sector, map sector).
        A row without BAN street (no numbered address, or spelled otherwise:
        "Camille Pissaro rue"), without parsed numbers or without BAN number
        in its ranges ("Legendre rue" 1-11, 2-16) stays the guide's, the
        map having nothing to say about it.

    Examples
    --------
    >>> polys = {"N": [(0.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)], "S": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]}
    >>> v = Voie(id="x", insee="75117", name="Rue X", points=[(1, 0.5, 0.2), (3, 0.5, 0.6), (5, 0.5, 1.4), (2, 0.6, 0.3)])
    >>> rows, moved = map_row(["X rue", 16, "", [], "S", "75I09", 9], v, polys)
    >>> [r[2:5] + r[7:] for r in rows]
    [['1-3, 2-FIN', [[1, 1, 3], [0, 2, None]], 'S', {'g': 'ghu-carte-secteurs', 'q': ''}], ['5-FIN', [[1, 5, None]], 'N', {'g': 'ghu-carte-secteurs', 'n': 'Le guide Psycom 2021 donnait S pour toute la voie.', 'q': ''}]]
    >>> moved
    Counter({('S', 'S'): 3, ('S', 'N'): 1})
    """
    label, ci, qual, ranges, adult, child, page = row[:7]
    if ranges is None or voie is None:
        return [list(row)], Counter()
    where = {n: sector_at(polygons, lon, lat)[0] for n, lon, lat in voie.points}
    mine = [n for n in where if in_ranges(ranges, n)]
    if not mine:
        return [list(row)], Counter()
    moved = Counter((adult, where[n]) for n in mine)
    # The fallback sector of a range without BAN number.
    common = Counter(where[n] for n in mine).most_common(1)
    runs: list[tuple[str, list]] = []
    # A whole street is both sides; a side starts at its first number
    # ("PAIRS" reads [0, 0, None]: from 2).
    for p, a, b in ranges or [[1, 1, None], [0, 2, None]]:
        if p is None:
            raise ValueError(f"{label}: a range without parity is not a Paris one: {qual!r}")
        nums = sorted(n for n in where if in_ranges([[p, a, b]], n))
        start = max(a, 2 - p)
        if not nums:
            runs.append((common[0][0], [p, start, b]))
            continue
        cuts = [0] + [i for i in range(1, len(nums)) if where[nums[i]] != where[nums[i - 1]]]
        for k, i in enumerate(cuts):
            last = cuts[k + 1] if k + 1 < len(cuts) else None
            runs.append((where[nums[i]], [p, start if k == 0 else nums[i], b if last is None else nums[last] - 2]))
    sectors = list(dict.fromkeys(s for s, _ in runs))

    def extra(sector: str, numbers: str) -> dict:
        if sector == adult:
            return {"g": MAP_KEY}
        return {"g": MAP_KEY, "n": PSYCOM_NOTE.format(sector=adult, numbers=numbers)}

    if len(sectors) == 1:
        return [[label, ci, qual, ranges, sectors[0], child, page, extra(sectors[0], "")]], moved
    numbers = f" pour les n° {qual}" if qual else " pour toute la voie"
    out = []
    for s in sectors:
        own = [r for x, r in runs if x == s]
        text = qualifier_text(own)
        if parse_qualifier(text) != own:
            raise ValueError(f"{label}: {own} written {text!r} reads back {parse_qualifier(text)}")
        # "q": the qualifier of the guide row, which the pieces share.
        out.append([label, ci, text, own, s, child, page, extra(s, numbers) | {"q": qual}])
    return out, moved


Mapped = tuple[str, list, "list[list] | None", Counter]


def each_mapped(
    *, streets: list[list], entries: list[dict], voies: list[Voie], polygons: dict[str, dict[str, Ring]]
) -> list[Mapped]:
    """
    Every street row with its rows on the map (map_row) when its
    arrondissement is in `polygons`.

    Parameters
    ----------
    streets : list[list]
        Street rows of the guides.
    entries : list[dict]
        Communes of the data file (CommuneTable.entries).
    voies : list[Voie]
        The BAN extract (ban.read_extract).
    polygons : dict[str, dict[str, Ring]]
        {insee: {sector: ring}} (read_polygons).

    Returns
    -------
    list[Mapped]
        (insee, guide row, its rows on the map or None, BAN numbers per
        (guide sector, map sector)) per street row, in order.
    """
    by_insee = voies_by_words(voies)
    out: list[Mapped] = []
    for row in streets:
        insee = entries[row[1]]["insee"]
        if insee not in polygons:
            out.append((insee, row, None, Counter()))
            continue
        voie = match_label(row[0], by_insee.get(insee, {}))
        out.append((insee, row, *map_row(row, voie, polygons[insee])))
    return out


def tally(items: list[Mapped]) -> dict[str, dict]:
    """
    The counts of each mapped arrondissement (each_mapped): "rows" (guide
    rows), "changed" (guide rows with a number in another sector), "split",
    "kept" (guide rows the map says nothing about, kept as they are), "moved"
    (Counter of BAN numbers per (guide sector, map sector)) and "streets"
    (Counter of guide rows with a moved number, per direction).
    """
    stats: dict[str, dict] = {}
    for insee, row, new, moved in items:
        if new is None:
            continue
        st = stats.setdefault(insee, {"rows": 0, "changed": 0, "split": 0, "kept": 0, "moved": Counter(), "streets": Counter()})
        st["rows"] += 1
        st["kept"] += new == [list(row)]
        st["split"] += len(new) > 1
        st["changed"] += any(a != b for a, b in moved)
        st["moved"] += moved
        st["streets"] += Counter({(a, b): 1 for a, b in moved if a != b})
    return stats


def map_rows(
    *, streets: list[list], entries: list[dict], voies: list[Voie], polygons: dict[str, dict[str, Ring]]
) -> tuple[list[list], dict[str, dict]]:
    """
    The street rows with those of the arrondissements of `polygons` on the
    map in place of the guide's, in the same order, and their counts
    (tally). Parameters of each_mapped.
    """
    items = each_mapped(streets=streets, entries=entries, voies=voies, polygons=polygons)
    return [r for _, row, new, _ in items for r in (new if new is not None else [row])], tally(items)


def compare_rows(*, streets: list[list], entries: list[dict], voies: list[Voie], insee: str, polygons: dict[str, Ring]) -> list[str]:
    """
    The disagreement table of an arrondissement: its guide rows the map
    would change, as markdown lines, then the counts per direction.

    Examples
    --------
    >>> polys = {"N": [(0.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)], "S": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]}
    >>> v = [Voie(id="x", insee="75117", name="Rue X", points=[(1, 0.5, 0.2), (3, 0.5, 1.6)])]
    >>> print("\\n".join(compare_rows(streets=[["X rue", 0, "", [], "S", "75I09", 9]], entries=[{"insee": "75117"}], voies=v, insee="75117", polygons=polys)))
    | Voie | Guide | Carte GHU | n° BAN déplacés |
    |---|---|---|---|
    | X rue | toute la voie : S | 1, 2-FIN : S ; 3-FIN : N | 1 |
    <BLANKLINE>
    1 index rows of 1 change (1 split, 0 kept without BAN number).
    S -> N: 1 index rows, 1 BAN numbers
    """
    items = each_mapped(streets=streets, entries=entries, voies=voies, polygons={insee: polygons})
    st = tally(items).get(insee)
    if st is None:
        return ["no index row in this arrondissement"]
    lines = ["| Voie | Guide | Carte GHU | n° BAN déplacés |", "|---|---|---|---|"]
    for _, row, new, moved in items:
        n = sum(c for (a, b), c in moved.items() if a != b)
        if n:
            mapped = " ; ".join(f"{m[2] or 'toute la voie'} : {m[4]}" for m in new)
            lines.append(f"| {row[0]} | {row[2] or 'toute la voie'} : {row[4]} | {mapped} | {n} |")
    lines += ["", f"{st['changed']} index rows of {st['rows']} change ({st['split']} split, {st['kept']} kept without BAN number)."]
    lines += [f"{a} -> {b}: {n} index rows, {st['moved'][(a, b)]} BAN numbers" for (a, b), n in sorted(st["streets"].items())]
    return lines
