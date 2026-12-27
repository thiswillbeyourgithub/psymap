# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the EPSM de l'Aube search ("Votre structure de
soins", Aube) into the repository.

The search, https://www.epsm-aube.fr/patients-famille/psychiatrie-pour-adulte/soins-ambulatoires/votre-structure-de-soins/,
takes a public (6 adults, 7 children and teenagers), an age (3 for 3 to 11
years, "All" for the adults), a postcode and a commune name, both typed (no
list: every commune of the department in data/geo-api-communes.json is asked
with each of its postcodes), for example
https://www.epsm-aube.fr/recherche/structures?personne=6&age=All&cp=10100&ville=Romilly-sur-Seine
lists « Centre Médico Psychologique Ouest Adulte » (the day hospitals and
other structures listed are left out). Troyes, which the search splits by
street, is skipped. A commune it answers no CMP for is logged and left out.

Usage::

    uv run parser/fetch_aube_communes.py   # about 25 min

It writes data/communes-aube.csv (paths.commune_tool_file), in the format of
the commune tools (commune_checks.COMMUNE_TOOLS), the id being the INSEE
code::

    id,commune,age,cmp
    10323,Romilly-sur-Seine (10100),a,Centre Médico Psychologique Ouest Adulte

After a new download, update the "aube-communes" entry of data/commune-tools/10.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import unicodedata
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlencode

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402

SOURCE = COMMUNE_TOOLS["aube-communes"]
SEARCH = "https://www.epsm-aube.fr/recherche/structures"
# The "personne" and "age" of the search, by age.
PUBLICS = {"a": {"personne": "6", "age": "All"}, "c": {"personne": "7", "age": "3"}}
TROYES = "10387"
# The result titles kept as CMPs.
CMP_PREFIXES = ("CMP", "Centre Médico Psychologique")


def page_cmps(page: str, prefixes: tuple[str, ...] | None = CMP_PREFIXES) -> list[str]:
    """
    The CMPs a result page lists: the titles of its results (after
    "ajax_search", the map markers before it listing every structure)
    starting with one of prefixes (all of them for None), spaces normalized,
    composed to NFC (the Marne writes "Médico" of the CMPE d'Épernay with a
    combining accent), without repeats.

    >>> page = ('<div data-title="CMP hors résultats"></div><div class="ajax_search">'
    ...         '<div data-title=" CMP/CATTG &quot;Préludes&quot;"></div><div data-title="HDJ"></div></div>')
    >>> page_cmps(page), page_cmps(page, None)
    (['CMP/CATTG "Préludes"'], ['CMP/CATTG "Préludes"', 'HDJ'])
    >>> page_cmps('<div class="ajax_search"><div data-title="CMPE Me\\u0301dico"></div></div>') == ["CMPE Médico"]
    True
    """
    start = page.find('class="ajax_search"')
    if start < 0:
        raise ValueError("no ajax_search in the page: it changed")
    titles = [unicodedata.normalize("NFC", " ".join(html.unescape(t).split())) for t in re.findall(r'data-title="([^"]*)"', page[start:])]
    return list(dict.fromkeys(t for t in titles if prefixes is None or t.startswith(prefixes)))


def poste_name(name: str) -> str:
    """
    A commune name spelt as in the La Poste tables: upper case, without
    accents, "oe" for "œ", spaces for hyphens and apostrophes, "ST" and "STE"
    for "Saint" and "Sainte".

    >>> poste_name("Sainte-Gemme"), poste_name("Cœur-de-la-Vallée"), poste_name("Saint-Martin-d’Ablois")
    ('STE GEMME', 'COEUR DE LA VALLEE', 'ST MARTIN D ABLOIS')
    """
    name = re.sub(r"[-'’]", " ", name.replace("œ", "oe").replace("Œ", "Oe"))
    name = " ".join(unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode().upper().split())
    return re.sub(r"\bSAINT(E?)\b", r"ST\1", name)


def fetch_search(source: dict, search: str, publics: dict[str, dict[str, str]], skip: dict[str, set[str]], delay: float, prefixes: tuple[str, ...] | None = CMP_PREFIXES, spellings: dict[str, Callable[[dict], list[str]]] | None = None) -> None:
    """
    Ask an EPSM structure search (the Drupal search of the EPSM de l'Aube and
    of the EPSM de la Marne) the CMPs of every commune of the tool's
    departments with each of its postcodes and each age, and write them into
    the tool's file. Shared by fetch_aube_communes.py and
    fetch_marne_communes.py.

    Parameters
    ----------
    source : dict
        The COMMUNE_TOOLS entry.
    search : str
        URL of the search.
    publics : dict[str, dict[str, str]]
        Age ("a" or "c") -> its query parameters ("personne", "age"...).
    skip : dict[str, set[str]]
        Age -> the INSEE codes not asked (the communes the search splits by
        street).
    delay : float
        Seconds between two requests.
    prefixes : tuple[str, ...] | None
        The result titles kept as CMPs (page_cmps).
    spellings : dict[str, Callable[[dict], list[str]]] | None
        Age -> the names to type for a commune of data/geo-api-communes.json,
        tried in turn until one answers, for a search that knows other
        spellings (poste_name); its name alone for an age not given.
    """
    communes = [(d, c) for d in source["depts"] for c in json.loads(COMMUNES_FILE.read_text())[d]]
    logger.info(f"{len(communes)} communes")
    rows = []
    for n, (dept, commune) in enumerate(communes, 1):
        for cp in commune["codesPostaux"]:
            # A postcode of another department (Saint-Eulien, 51, has 52100)
            # would place the commune there for commune_checks.label_place:
            # the label gives its INSEE code instead, as fetch_ars_communes.
            place = cp if cp.startswith(dept) else commune["code"]
            for age, params in publics.items():
                if commune["code"] in skip.get(age, ()):
                    continue
                villes = list(dict.fromkeys((spellings or {}).get(age, lambda c: [c["nom"]])(commune)))
                for ville in villes:
                    time.sleep(delay)
                    query = urlencode({**params, "cp": cp, "ville": ville, "rue": ""})
                    cmps = page_cmps(get(f"{search}?{query}", timeout=60, tries=4).decode("utf-8"), prefixes)
                    if cmps:
                        break
                else:
                    logger.warning(f"{age} {commune['nom']} ({cp}, asked as {' / '.join(villes)}): no CMP, skipped")
                    continue
                rows.append({"id": commune["code"], "commune": f"{commune['nom']} ({place})", "age": age, "cmp": " / ".join(cmps)})
        if n % 50 == 0:
            logger.info(f"{n}/{len(communes)}")
    write_tool_table(source, rows)


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSM de l'Aube search into data/communes-aube.csv."""
    fetch_search(SOURCE, SEARCH, PUBLICS, {age: {TROYES} for age in PUBLICS}, delay)


if __name__ == "__main__":
    main()
