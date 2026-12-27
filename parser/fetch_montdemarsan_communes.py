# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf", "shapely"]
# ///
"""
Download the commune table of the sector maps of the CHI de Mont-de-Marsan
(Landes) into the repository.

The page https://www.ch-mt-marsan.fr/psychiatrie-qui-contacter/ embeds two
Google My Maps, "Carte psychiatrie enfant" (one polygon, the child sector)
and "Carte psychiatrie adulte" (three polygons, "Secteur EST", "Secteur SUD"
and "Secteur NORD"), each polygon with a description naming its sector, for
example « Vous dépendez du secteur extra hospitalier Adultes Landes Est ».
Their KML (https://www.google.com/maps/d/kml?mid=<mid>&forcekml=1, the mids
read from the page) is compared with the contours of the communes of the
Landes from geo.api.gouv.fr: a commune belongs to a polygon when at least
90 % of its area lies in it, for example Aire-sur-l'Adour (40001) in the
adult polygon "Secteur EST". A commune the map covers but none of its
polygons does at 90 % (crossed by a border drawn by hand) gets one row per
polygon covering at least 15 % of it: Mont-de-Marsan, 50 % Nord, 31 % Est
and 19 % Sud, gets the three adult sectors. A commune outside the map (the
west of the department, served by the CH de Dax) is left out of that age.

Usage::

    uv run parser/fetch_montdemarsan_communes.py   # under a minute

It writes data/communes-montdemarsan.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS), the id being
the INSEE code::

    id,commune,age,cmp
    40001,Aire-sur-l'Adour,a,Secteur extra hospitalier Adultes Landes Est

After a new download, update the "montdemarsan-communes" entry of data/commune-tools/40.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import click
from loguru import logger
from shapely import make_valid
from shapely.geometry import Polygon, shape
from shapely.geometry.base import BaseGeometry

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["montdemarsan-communes"]
KML = "https://www.google.com/maps/d/kml?mid={}&forcekml=1"
COMMUNES = "https://geo.api.gouv.fr/departements/{}/communes?fields=nom,code,contour&format=json&geometry=contour"
NS = {"k": "http://www.opengis.net/kml/2.2"}
# The age of a map, from the name of its KML document.
AGES = {"adulte": "a", "enfant": "c"}
# Share of the area of a commune a polygon must cover to give its sector.
INSIDE = 0.9
# Share of a commune split between polygons each of them must cover to
# give its sector (a smaller one is taken for the slack of the drawing).
SHARED = 0.15


def map_ids(page: str) -> list[str]:
    """
    The mids of the Google My Maps embedded in the page.

    >>> map_ids('<iframe src="https://www.google.com/maps/d/embed?mid=104tJ_c-o&amp;ehbc=2E312F"></iframe>')
    ['104tJ_c-o']
    """
    mids = list(dict.fromkeys(re.findall(r"google\.com/maps/d/embed\?mid=([\w-]+)", page)))
    if not mids:
        raise ValueError("no Google My Maps in the page: it changed")
    return mids


def sector_name(name: str, description: str) -> str:
    """
    The sector of a placemark, as its description names it (« Vous dépendez
    du secteur extra hospitalier Adultes Landes Est Pour prendre... »), else
    its name.

    >>> sector_name("Qui contacter ? ", "Secteur infanto-juvénile <br>Vous dépendez du secteur psychiatrique infanto-juvénile de Mont de Marsan Pour prendre un 1er rendez-vous ?")
    'Secteur psychiatrique infanto-juvénile de Mont de Marsan'
    >>> sector_name("Secteur NORD\\n", "")
    'Secteur NORD'
    """
    m = re.search(r"Vous dépendez du secteur (.+?)\s+Pour prendre", description)
    return f"Secteur {m.group(1)}" if m else " ".join(name.split())


def placemarks(kml: str) -> tuple[str, list[tuple[str, BaseGeometry]]]:
    """
    The age of a My Maps KML (by its document name) and its polygons, each
    with its sector (sector_name), made valid (a hand-drawn border may cross
    itself).

    >>> age, polys = placemarks('''<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Carte psychiatrie adulte</name>
    ... <Placemark><name>Secteur EST</name><description><![CDATA[Vous dépendez du secteur Adultes Landes Est Pour prendre]]></description>
    ... <Polygon><outerBoundaryIs><LinearRing><coordinates>0,0,0 1,0,0 1,1,0 0,0,0</coordinates></LinearRing></outerBoundaryIs></Polygon>
    ... </Placemark></Document></kml>''')
    >>> age, [(name, poly.area) for name, poly in polys]
    ('a', [('Secteur Adultes Landes Est', 0.5)])
    """
    root = ET.fromstring(kml)
    title = root.findtext("k:Document/k:name", "", NS)
    ages = [a for word, a in AGES.items() if word in title.lower()]
    if len(ages) != 1:
        raise ValueError(f"map {title!r}: no age")
    polys = []
    for mark in root.iter(f"{{{NS['k']}}}Placemark"):
        name = sector_name(mark.findtext("k:name", "", NS), mark.findtext("k:description", "", NS))
        for p in mark.iter(f"{{{NS['k']}}}Polygon"):
            if p.find("k:innerBoundaryIs", NS) is not None:
                raise ValueError(f"map {title!r}, {name}: a polygon with holes")
            coords = p.findtext("k:outerBoundaryIs/k:LinearRing/k:coordinates", "", NS).split()
            polys.append((name, make_valid(Polygon([tuple(map(float, c.split(",")[:2])) for c in coords]))))
    return ages[0], polys


def commune_sectors(contour: BaseGeometry, polys: list[tuple[str, BaseGeometry]]) -> tuple[list[str], float]:
    """
    The sector of the polygon covering at least INSIDE of a commune's area,
    else, the polygons covering INSIDE of it together, those covering at
    least SHARED of it, and the share of the commune all polygons cover.
    Areas in degrees: a ratio within a commune, the distortion cancels out.

    >>> polys = [("A", Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])), ("B", Polygon([(2, 0), (4, 0), (4, 2), (2, 2)]))]
    >>> commune_sectors(Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]), polys)
    (['A'], 1.0)
    >>> commune_sectors(Polygon([(1.5, 0), (2.5, 0), (2.5, 1), (1.5, 1)]), polys)
    (['A', 'B'], 1.0)
    >>> commune_sectors(Polygon([(1.1, 0), (2.1, 0), (2.1, 1), (1.1, 1)]), polys)
    (['A'], 1.0)
    >>> commune_sectors(Polygon([(1.5, 0), (2.5, 0), (2.5, 1), (1.5, 1)]), polys[:1])
    ([], 0.5)
    >>> commune_sectors(Polygon([(5, 0), (6, 0), (6, 1), (5, 1)]), polys)
    ([], 0.0)
    """
    shares = {name: contour.intersection(poly).area / contour.area for name, poly in polys}
    covered = sum(shares.values())
    best = max(shares, key=shares.get)
    if shares[best] >= INSIDE:
        return [best], covered
    return ([name for name, share in shares.items() if share >= SHARED] if covered >= INSIDE else []), covered


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Mont-de-Marsan sector maps into data/communes-montdemarsan.csv."""
    maps = []
    for mid in map_ids(get(SOURCE["url"]).decode("utf-8")):
        time.sleep(delay)
        maps.append(placemarks(get(KML.format(mid), tries=3).decode("utf-8")))
    communes = []
    for dept in SOURCE["depts"]:
        time.sleep(delay)
        communes += json.loads(get(COMMUNES.format(dept), tries=3))
    logger.info(f"{len(maps)} maps, {len(communes)} communes")
    rows = []
    for age, polys in maps:
        outside, border, shared = 0, [], []
        for c in communes:
            contour = make_valid(shape(c["contour"]))
            sectors, covered = commune_sectors(contour, polys)
            rows += [{"id": c["code"], "commune": c["nom"], "age": age, "cmp": sector} for sector in sectors]
            if len(sectors) > 1:
                shared.append(f"{c['nom']} ({', '.join(sectors)})")
            elif not sectors and covered < 1 - INSIDE:
                outside += 1
            elif not sectors:
                border.append(f"{c['nom']} ({covered:.0%})")
        logger.info(f"{age}: {outside} communes outside the map, {len(shared)} shared: {'; '.join(shared)}")
        logger.info(f"{age}: {len(border)} left out at the edge of the map: {', '.join(border)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
