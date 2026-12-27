# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the searches "Trouver mon lieu de soin" of the
Centre Psychothérapique de Nancy (CPN, Meurthe-et-Moselle) and of the CH
Ravenel of Mirecourt (Vosges), both on the site epsytera.fr, into the
repository.

The pages (PAGE, one per hospital of HOSPITALS) post to the same WordPress
AJAX address, with the nonce of the page and the hospital: the list of
postcodes, then the communes of a postcode, then the structures of a commune
for a public ("adulte" or "enfant-et-ados"), answered as a JSON list, for
example for the adults of TOUL (54200) « CMP – CATTG de Toul et Equipe
Mobile d’Intervention Psychiatrie Précarité (EMIPP) ». Only the CMPs are
kept (not the CSAPA, the CUMP...). The adults of Nancy are split by street
(fetch_nancy_streets.py): left out.

Usage::

    uv run parser/fetch_epsytera_communes.py   # about 55 min

It writes data/communes-epsytera.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS), the id being the
postcode and commune the search is asked with::

    id,commune,age,cmp
    54200-TOUL,TOUL (54200),a,CMP – CATTG de Toul et Equipe Mobile d’Intervention Psychiatrie Précarité (EMIPP)

After a new download, update
the "epsytera-communes" entry of data/commune-tools/multi.json (edition, and the sha256
the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from fetch_nancy_streets import asker  # noqa: E402

SOURCE = COMMUNE_TOOLS["epsytera-communes"]
# The search page of a hospital, by its path on the site.
PAGE = "https://epsytera.fr/{path}/trouver-mon-lieu-de-soin-en-psychiatrie-au-{path}/"
# "establishment" of the requests -> path of the hospital on the site.
HOSPITALS = {"cpn": "cpn", "ravenel": "ch-ravenel"}
PUBLICS = {"a": "adulte", "c": "enfant-et-ados"}
# The commune whose adults the search splits by street.
NANCY = "NANCY"


def answer_cmps(structures: list[dict]) -> list[str]:
    """
    The CMPs among the structures of an answer: the titles naming one,
    entities decoded and spaces normalized ("/" separates two CMPs in the
    table, so a title cannot keep its own).

    >>> answer_cmps([{"title": "CSAPA &#8211; Maison des addictions"}, {"title": "CMP\\xa0Jacquard adultes"}])
    ['CMP Jacquard adultes']
    >>> answer_cmps([{"title": "Centre Médico-Psychologique (CMP) Epinal"}, {"title": "Hôpital de jour"}])
    ['Centre Médico-Psychologique (CMP) Epinal']
    """
    titles = [" ".join(html.unescape(s["title"]).replace(" / ", " - ").split()) for s in structures]
    return sorted({t for t in titles if re.search(r"\bCMP|m[ée]dico[- ]psychologique", t, re.IGNORECASE)})


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the CPN and Ravenel searches into data/communes-epsytera.csv."""
    rows = []
    for hospital, path in HOSPITALS.items():
        ask = asker(PAGE.format(path=path), delay, establishment=hospital)

        communes = [(code, ville) for code in ask("get_codes_postaux") for ville in ask("get_villes_by_code_postal", code_postal=code)]
        logger.info(f"{hospital}: {len(communes)} communes and postcodes")
        for n, (code, ville) in enumerate(communes, 1):
            for age, public in PUBLICS.items():
                if ville == NANCY and age == "a":
                    continue
                filters = {"type_public": public, "code_postal": code, "ville": ville, "adresse": ""}
                cmps = answer_cmps(ask("get_structures", filters=json.dumps(filters)))
                if not cmps:
                    logger.warning(f"{age} {code} {ville!r}: no CMP, skipped")
                    continue
                rows.append({"id": f"{code}-{ville}", "commune": f"{ville} ({code})", "age": age, "cmp": " / ".join(cmps)})
            if n % 100 == 0:
                logger.info(f"{hospital}: {n}/{len(communes)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
