# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download a commune layer of the AtlaSanté catalogue (the GIS portal of the
ARS) giving the psychiatric sector of each commune into the repository.

The ARS Nouvelle-Aquitaine publishes one layer per age, a feature per
commune with its INSEE code, name and sector code, for example
``{"c_insee_com": "47132", "c_nom": "Lalandusse", "t1_code_psy_gen": "47G04"}``.
The catalogue's data API answers the whole layer as GeoJSON (about 160 MB,
the commune contours included, which are dropped).

Usage::

    uv run parser/fetch_atlasante_communes.py ars-naq-adultes

It writes the tool's file (paths.commune_tool_file), in the format of the
commune tools (commune_checks.COMMUNE_TOOLS), the sector code standing as
the CMP of the "coded" tool::

    id,commune,age,cmp
    47132,Lalandusse (47132),a,47G04

After a new download, update the tool's COMMUNE_TOOLS edition (the date of
the catalogue record) and the sha256 the build checks.

Written with Claude Code.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402


def layer_rows(layer: dict, fields: dict[str, str], age: str, depts: list[str]) -> list[dict[str, str]]:
    """
    The tool rows of the features of a layer: one per commune of `depts`
    with a sector code, labelled with its INSEE code as postcode so
    commune_checks.label_place finds its department.

    >>> f = {"insee": "c_insee_com", "name": "c_nom", "code": "t1_code_psy_gen"}
    >>> layer = {"features": [{"properties": {"c_insee_com": "47132", "c_nom": "Lalandusse", "t1_code_psy_gen": "47G04"}},
    ...                       {"properties": {"c_insee_com": "47001", "c_nom": "Agen", "t1_code_psy_gen": None}},
    ...                       {"properties": {"c_insee_com": "33063", "c_nom": "Bordeaux", "t1_code_psy_gen": "33G08"}}]}
    >>> layer_rows(layer, f, "a", ["47"])
    [{'id': '47132', 'commune': 'Lalandusse (47132)', 'age': 'a', 'cmp': '47G04'}]
    """
    rows = []
    for feature in layer["features"]:
        p = feature["properties"]
        insee, code = p[fields["insee"]], p[fields["code"]]
        if insee[:2] in depts and code:
            rows.append({"id": insee, "commune": f"{p[fields['name']]} ({insee})", "age": age, "cmp": code})
    return rows


@click.command()
@click.argument("key", type=click.Choice(sorted(k for k, t in COMMUNE_TOOLS.items() if "layer" in t)))
def main(key: str) -> None:
    """Download the AtlaSanté commune layer of the tool KEY into its file."""
    tool = COMMUNE_TOOLS[key]
    layer = json.loads(get(tool["url"], timeout=900, tries=3))
    logger.info(f"{len(layer['features'])} features")
    write_tool_table(tool, layer_rows(layer, tool["layer"], tool["age"], tool["depts"]))


if __name__ == "__main__":
    main()
