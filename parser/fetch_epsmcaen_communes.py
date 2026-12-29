# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the search "Trouver une consultation dans le
Calvados" of the EPSM Caen into the repository.

The form of
https://epsm-caen.fr/trouver-une-consultation-dans-le-calvados/ posts a
profile ("ad" adults, "enf" children and teenagers) and a commune typed as
suggested by the site (about 535 strings like "14700 Falaise"), and answers
the structures of the EPSM (and of its partner hospitals), for example
« CMP Yves Guillou (Caen) » and « CMP Falaise » for the adults of Falaise.
Only the CMPs and the centres de santé mentale are kept, without the CMPA of
the Maison des Adolescents, listed for the communes of several child sectors.
The communes the search does not know answer nothing and are left out. Caen is split by
street (a second field): its answers without a street are kept only when
they name a single CMP, so none for now.

Usage::

    uv run parser/fetch_epsmcaen_communes.py   # about 30 min

It writes data/communes-epsmcaen.csv, in the format of the commune tools
(commune_documents.COMMUNE_TOOLS)::

    id,commune,age,cmp
    14700 Falaise,Falaise 14700,a,CMP Yves Guillou (Caen) / CMP Falaise

"id" is the suggestion of the site, "commune" the same with the postcode
moved last, as commune_documents.label_place reads it.

After a new download, update the "epsmcaen-communes" entry of data/commune-tools/14.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_documents import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from structure_names import is_cmp_name  # noqa: E402

SOURCE = COMMUNE_TOOLS["epsmcaen-communes"]
SUGGESTIONS = "https://epsm-caen.fr/wp/wp-admin/admin-ajax.php?action=get_ville_suggestions"
PROFILS = {"a": "ad", "c": "enf"}
# The commune whose answers depend on the street.
CAEN = "14000 Caen"


def answer_titles(page: str) -> list[str]:
    """
    The titles of the structures an answer lists, spaces normalized. A " / "
    inside a title loses its spaces, as " / " separates the CMPs of a row.

    >>> answer_titles("<div class='resultsConsultations'><div class='titres'> CMP / CCTEF &#8211; Caen </div>")
    ['CMP/CCTEF – Caen']
    """
    if "resultsConsultations" not in page:
        raise ValueError("no result block in the answer: the page changed")
    titles = re.findall(r"class='titres'>(.*?)</div>", page, re.DOTALL)
    return [" ".join(html.unescape(t).split()).replace(" / ", "/") for t in titles]


def is_cmp(title: str) -> bool:
    """
    Whether a structure is a CMP (CMP, CMPE, CMPA, CMPEA or spelled out) or a
    centre de santé mentale, the CMPA of the Maison des Adolescents aside: a
    service of several sectors, which would add its own to theirs.

    >>> [is_cmp(t) for t in ("CMPEA Falaise", "Centre Médico Psychologique (Dives sur Mer)", "Centre de Santé Mentale de Lisieux")]
    [True, True, True]
    >>> is_cmp("Unité d’aide au Domicile (UAAD) – Centre de Santé Mentale Lisieux")
    False
    >>> is_cmp("CMPA au sein de la Maison des Adolescents et des Jeunes Adultes")
    False
    """
    if "Maison des Adolescents" in title:
        return False
    return is_cmp_name(title) or re.match(r"Centre de Santé Mentale", title, re.IGNORECASE) is not None


def commune_label(suggestion: str) -> str:
    """
    The commune label of a suggestion, its postcode moved last.

    >>> commune_label("14700 Villy-lez-Falaise")
    'Villy-lez-Falaise 14700'
    """
    postcode, _, name = suggestion.partition(" ")
    return f"{name} {postcode}"


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSM Caen search into data/communes-epsmcaen.csv."""
    suggestions = sorted(set(json.loads(get(SUGGESTIONS, tries=4))))
    logger.info(f"{len(suggestions)} communes")
    rows, others = [], set()
    for n, commune in enumerate(suggestions, 1):
        for age, profil in PROFILS.items():
            time.sleep(delay)
            fields = {"p": profil, "v": commune, "r": "", "ctrl": "Yes", "submit": "Rechercher"}
            titles = answer_titles(get(SOURCE["url"], timeout=60, data=fields, tries=4).decode("utf-8"))
            others.update(t for t in titles if not is_cmp(t))
            cmps = [t for t in titles if is_cmp(t)]
            if not cmps or (commune == CAEN and len(cmps) > 1):
                logger.debug(f"{age} {commune!r}: {len(cmps)} CMP, skipped")
                continue
            rows.append({"id": commune, "commune": commune_label(commune), "age": age, "cmp": " / ".join(cmps)})
        if n % 50 == 0:
            logger.info(f"{n}/{len(suggestions)}, {len(rows)} rows")
    logger.info(f"structures left out, not sector CMPs: {sorted(others)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
