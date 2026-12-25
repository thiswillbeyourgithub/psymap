# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the EPSM de la Marne search ("L'EPSM vous
accompagne", Marne) into the repository.

The search, on https://www.epsm-marne.fr/letablissement-public-sante-mentale-la-marne-vous-accompagne
("En fonction de votre lieu d'habitation, vous pouvez connaitre le service
chargé de votre prise en charge"), is the same Drupal search as the EPSM de
l'Aube's (fetch_aube_communes.fetch_search): it takes a public (21 adults,
23 children and teenagers, 22 elderly), a postcode and a commune name, both
typed, every commune of the department in data/geo-api-communes.json being
asked with each of its postcodes, for example
https://www.epsm-marne.fr/recherche/structures?personne=21&cp=51300&ville=Frignicourt
lists « Centre Médico-Psychologique (CMP) et Centre d’Activités
Thérapeutiques et Temps de Groupe (CATTG) - Vitry-le-François ». Only the
adults are asked. Each commune gets the one structure of its sector, not
always named CMP (« Centre de jour Antonin Artaud », « Le Centre Camille
Claudel - Fismes »), so every result is kept. Reims, which the search splits
by street (fetch_reims_streets.py), is skipped. A commune it answers no CMP
for is logged and left out.

Usage::

    uv run parser/fetch_marne_communes.py   # about 15 min

It writes data/communes-marne.csv (paths.commune_tool_file), in the format of
the commune tools (commune_checks.COMMUNE_TOOLS), the id being the INSEE
code::

    id,commune,age,cmp
    51262,Frignicourt (51300),a,Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) - Vitry-le-François

After a new download, update commune_checks.COMMUNE_TOOLS["marne-communes"]
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import sys
from pathlib import Path

import click

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS  # noqa: E402
from fetch_aube_communes import fetch_search  # noqa: E402

SOURCE = COMMUNE_TOOLS["marne-communes"]
SEARCH = "https://www.epsm-marne.fr/recherche/structures"
PUBLICS = {"a": {"personne": "21"}}
REIMS = "51454"


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSM de la Marne search into data/communes-marne.csv."""
    fetch_search(SOURCE, SEARCH, PUBLICS, {REIMS}, delay, prefixes=None)


if __name__ == "__main__":
    main()
