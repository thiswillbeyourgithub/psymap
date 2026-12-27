# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download a layer of an ARS GIS portal giving the psychiatric sector of each
commune into the repository.

The ARS Nouvelle-Aquitaine publishes on AtlaSanté one layer per age, a
feature per commune with its INSEE code, name and sector code, for example
``{"c_insee_com": "47132", "c_nom": "Lalandusse", "t1_code_psy_gen": "47G04"}``.
The catalogue's data API answers the whole layer as GeoJSON (about 160 MB,
the commune contours included, which are dropped). The ARS Occitanie
publishes on ArcGIS a table by IRIS (a commune or a part of a city), both
ages in one feature, ``{"INSEE_COM": "81199", "NOM_COM": "Padiès",
"Secteur_ad": "81G02", "Secteur_In": "81I01", ...}``, which an ArcGIS query
answers 2000 features at a time.

The ARS Île-de-France (Santégraphie) and Auvergne-Rhône-Alpes (AtlaSanté)
publish polygons instead, one per sector or per hospital territory
(``{"SCT_ADULTE": "93G10-A"}``, ``{"psya": "HTE SAVOIE ANNECY"}``), whose
WFS answers GeoJSON. A "polygons" layer (polygon_features) gives each
commune of the tool's departments, its contour downloaded from
geo.api.gouv.fr, the zone holding at least LEAST_SHARE of its area, both
projected in Lambert 93 (EPSG:2154) to compare areas; a city split between
zones (Paris, Lyon) gets none and is left out. That step needs shapely and
pyproj, not in requirements.txt as no other step does.

Usage::

    uv run -q --with-requirements requirements.txt parser/fetch_ars_communes.py ars-naq-adultes
    uv run -q --with-requirements requirements.txt --with shapely --with pyproj parser/fetch_ars_communes.py ars-aura-adultes

It writes the tool's file (paths.commune_tool_file), in the format of the
commune tools (commune_checks.COMMUNE_TOOLS), the sector code standing as
the CMP of the "coded" tool::

    id,commune,age,cmp
    47132,Lalandusse (47132),a,47G04

A commune whose IRIS lie in several sectors, or split between polygons, is
left out. After a new download, update the edition (the date of the layer)
and the sha256 the build checks of the tool's entry in
data/commune-tools/multi.json.

Written with Claude Code.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402


# The commune contours of a department, GeoJSON in EPSG:4326, for the
# "polygons" layers: {"code": "74001", "nom": "Abondance"} and its contour.
CONTOURS_URL = "https://geo.api.gouv.fr/departements/{}/communes?format=geojson&geometry=contour&fields=code,nom"
# Share of its area a commune must have in one zone of a "polygons" layer to
# be given it: the zones follow the commune borders, with drawing slivers
# of a few percent along them.
LEAST_SHARE = 0.9
# Keys layer_features(geometry=True) adds to the properties of a feature:
# its GeoJSON geometry and the CRS of its coordinates (the WFS of AtlaSanté
# answers EPSG:2154 whatever srsName asks).
GEOMETRY, CRS = "geometry", "crs"
# The fields of the features of polygon_features, for layer_rows.
POLYGON_FIELDS = {"insee": "insee", "name": "name", "code": "code"}


def layer_features(url: str, geometry: bool = False) -> list[dict]:
    """
    The properties of the features of a layer, with their GEOMETRY and CRS
    if `geometry` (a GeoJSON answer only, its "crs" member or the GeoJSON
    default EPSG:4326). An ArcGIS query (f=json) answers at most its layer's
    maxRecordCount features, flagging "exceededTransferLimit", so it is
    asked again from the next offset.
    """
    if "/query?" not in url:
        collection = json.loads(get(url, timeout=900, tries=3))
        crs = collection.get("crs", {}).get("properties", {}).get("name", "EPSG:4326")
        return [f["properties"] | ({GEOMETRY: f["geometry"], CRS: crs} if geometry else {}) for f in collection["features"]]
    features: list[dict] = []
    while True:
        page = json.loads(get(f"{url}&resultOffset={len(features)}", timeout=300, tries=3))
        features += [f["attributes"] for f in page["features"]]
        if not page.get("exceededTransferLimit"):
            return features


def layer_rows(features: list[dict], fields: dict[str, str], age: str, depts: list[str]) -> list[dict[str, str]]:
    """
    The tool rows of the features of a layer: one per commune of `depts`
    whose features all give it the same sector code, labelled with its
    INSEE code as postcode so commune_checks.label_place finds its
    department. The features are those of the layer (an IRIS table) or of
    polygon_features (with POLYGON_FIELDS).

    >>> f = {"insee": "INSEE_COM", "name": "NOM_COM", "code": "Secteur_ad"}
    >>> features = [{"INSEE_COM": "47132", "NOM_COM": "Lalandusse", "Secteur_ad": "47G04"},
    ...             {"INSEE_COM": "47001", "NOM_COM": "Agen", "Secteur_ad": None},
    ...             {"INSEE_COM": "47001", "NOM_COM": "Agen", "Secteur_ad": "47G01"},
    ...             {"INSEE_COM": "31555", "NOM_COM": "Toulouse", "Secteur_ad": "31G01"},
    ...             {"INSEE_COM": "31555", "NOM_COM": "Toulouse", "Secteur_ad": "31G02"},
    ...             {"INSEE_COM": "33063", "NOM_COM": "Bordeaux", "Secteur_ad": "33G08"}]
    >>> layer_rows(features, f, "a", ["47", "31"])
    [{'id': '47132', 'commune': 'Lalandusse (47132)', 'age': 'a', 'cmp': '47G04'}]
    """
    codes: dict[str, set[str]] = defaultdict(set)
    names = {}
    for p in features:
        insee = p[fields["insee"]]
        if insee[:2] in depts:
            codes[insee].add((p[fields["code"]] or "").strip())
            names[insee] = p[fields["name"]]
    single = {i: c.pop() for i, c in codes.items() if len(c) == 1 and "" not in c}
    left = sorted(names[i] for i in codes.keys() - single.keys())
    logger.info(f"{len(left)} communes left out, whose features give several sectors or none (split between polygons): {left}")
    return [{"id": i, "commune": f"{names[i]} ({i})", "age": age, "cmp": c} for i, c in single.items()]


def best_zone(shares: dict[str, float], least: float = LEAST_SHARE) -> str | None:
    """
    The zone holding at least `least` of a commune's area, given the share
    of each zone it intersects.

    >>> best_zone({"74G01": 0.97, "74G02": 0.03}), best_zone({"69G01": 0.65, "69G13": 0.2, "69G20": 0.15}), best_zone({})
    ('74G01', None, None)
    """
    zone = max(shares, key=shares.get, default=None)
    return zone if zone is not None and shares[zone] >= least else None


def polygon_features(*, zones: list[dict], field: str, communes: dict[str, list[dict]], by_dept: bool = False) -> list[dict]:
    """
    The zone of each commune of a "polygons" layer (best_zone), as features
    of POLYGON_FIELDS, None for a commune split between zones or outside
    them, which layer_rows leaves out.

    The zones of one code are merged, and every geometry is repaired
    (make_valid: the drawn polygons cross themselves here and there) and
    projected in Lambert 93, whose areas are true. Needs shapely and pyproj.

    Parameters
    ----------
    zones : list[dict]
        layer_features(geometry=True) of the layer.
    field : str
        Property of the zone code, e.g. "SCT_ADULTE".
    communes : dict[str, list[dict]]
        Department -> layer_features(geometry=True) of CONTOURS_URL.
    by_dept : bool
        Code a commune "<zone> (<department>)": a zone that is a hospital's
        territory crosses department borders, where the hospital may hold
        no sector (commune_checks.COMMUNE_TOOLS "by_dept").

    Returns
    -------
    list[dict]
        {"insee": "74001", "name": "Abondance", "code": "HTE SAVOIE EPSM (74)"}
        per commune, "code" None for those left out.
    """
    from functools import cache

    import pyproj
    import shapely
    from shapely.geometry import shape
    from shapely.ops import unary_union

    @cache
    def to_lambert(crs: str) -> Callable:
        return pyproj.Transformer.from_crs(crs, "EPSG:2154", always_xy=True).transform

    def lambert(f: dict) -> shapely.Geometry:
        return shapely.make_valid(shapely.transform(shape(f[GEOMETRY]), to_lambert(f[CRS]), interleaved=False))

    parts: dict[str, list] = defaultdict(list)
    for f in zones:
        code = (f[field] or "").strip()
        if code and f[GEOMETRY]:
            parts[code].append(lambert(f))
    codes = sorted(parts)
    merged = [shapely.make_valid(unary_union(parts[c])) for c in codes]
    tree = shapely.STRtree(merged)
    out = []
    for d, features in communes.items():
        for f in features:
            g = lambert(f)
            shares = {codes[i]: g.intersection(merged[i]).area / g.area for i in tree.query(g, predicate="intersects")}
            zone = best_zone(shares)
            if zone is None:
                top = sorted(((round(a, 2), z) for z, a in shares.items() if a >= 0.01), reverse=True)
                logger.info(f"{f['nom']} ({f['code']}): no zone holds {LEAST_SHARE} of its area: {top}")
            elif by_dept:
                zone = f"{zone} ({d})"
            out.append({"insee": f["code"], "name": f["nom"], "code": zone})
    return out


@click.command()
@click.argument("key", type=click.Choice(sorted(k for k, t in COMMUNE_TOOLS.items() if "layer" in t)))
def main(key: str) -> None:
    """Download the ARS commune layer of the tool KEY into its file."""
    tool = COMMUNE_TOOLS[key]
    layer = tool["layer"]
    features = layer_features(tool["url"], geometry=layer.get("polygons", False))
    logger.info(f"{len(features)} features")
    if layer.get("polygons"):
        communes = {d: layer_features(CONTOURS_URL.format(d), geometry=True) for d in tool["depts"]}
        features, layer = polygon_features(zones=features, field=layer["code"], communes=communes, by_dept=layer.get("by_dept", False)), POLYGON_FIELDS
    write_tool_table(tool, layer_rows(features, layer, tool["age"], tool["depts"]))


if __name__ == "__main__":
    main()
