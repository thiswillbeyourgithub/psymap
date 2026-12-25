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

Usage::

    uv run -q --with-requirements requirements.txt parser/fetch_ars_communes.py ars-naq-adultes

It writes the tool's file (paths.commune_tool_file), in the format of the
commune tools (commune_checks.COMMUNE_TOOLS), the sector code standing as
the CMP of the "coded" tool::

    id,commune,age,cmp
    47132,Lalandusse (47132),a,47G04

A commune whose IRIS lie in several sectors is left out. After a new
download, update the tool's COMMUNE_TOOLS edition (the date of the layer)
and the sha256 the build checks.

Written with Claude Code.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402


def layer_features(url: str) -> list[dict]:
    """
    The properties of the features of a layer. An ArcGIS query (f=json)
    answers at most its layer's maxRecordCount features, flagging
    "exceededTransferLimit", so it is asked again from the next offset.
    """
    if "/query?" not in url:
        return [f["properties"] for f in json.loads(get(url, timeout=900, tries=3))["features"]]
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
    department.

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
    logger.info(f"{len(left)} communes left out, whose features give several sectors or none: {left}")
    return [{"id": i, "commune": f"{names[i]} ({i})", "age": age, "cmp": c} for i, c in single.items()]


@click.command()
@click.argument("key", type=click.Choice(sorted(k for k, t in COMMUNE_TOOLS.items() if "layer" in t)))
def main(key: str) -> None:
    """Download the ARS commune layer of the tool KEY into its file."""
    tool = COMMUNE_TOOLS[key]
    features = layer_features(tool["url"])
    logger.info(f"{len(features)} features")
    write_tool_table(tool, layer_rows(features, tool["layer"], tool["age"], tool["depts"]))


if __name__ == "__main__":
    main()
