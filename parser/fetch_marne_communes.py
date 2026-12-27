# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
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
Thérapeutiques et Temps de Groupe (CATTG) - Vitry-le-François ». The adults
and the children are asked. Each commune gets the one structure of its
sector, not always named CMP (« Centre de jour Antonin Artaud », « Le Centre
Camille Claudel - Fismes », « Service de psychiatrie de l'enfant et de
l'adolescent(e) Reims » of the CHU), so every result is kept. Reims, which
the adult search splits by street (fetch_reims_streets.py), is skipped for
the adults; the child search answers it one structure. A commune it answers
no CMP for is logged and left out.

The child search knows some communes by their name
(personne=23&cp=51160&ville=Avenay-Val-d'Or), others by their La Poste
spelling only (fetch_aube_communes.poste_name: ville=ST+VRAIN answers,
ville=Saint-Vrain answers nothing) or by an older name (OLD_NAMES): the
three are tried in turn. The adult search knows no La Poste spelling, but
some older names (Cœur-de-la-Vallée as Reuil): the name, then OLD_NAMES.

Usage::

    uv run parser/fetch_marne_communes.py   # about 25 min

It writes data/communes-marne.csv (paths.commune_tool_file), in the format of
the commune tools (commune_checks.COMMUNE_TOOLS), the id being the INSEE
code::

    id,commune,age,cmp
    51262,Frignicourt (51300),a,Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) - Vitry-le-François
    51262,Frignicourt (51300),c,Centre Médico Psychologique pour Enfants et Adolescent(e)s (CMPE) - Vitry-le-François

After a new download, update the "marne-communes" entry of data/commune-tools/51.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import sys
from pathlib import Path

import click

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS  # noqa: E402
from fetch_aube_communes import fetch_search, poste_name  # noqa: E402

SOURCE = COMMUNE_TOOLS["marne-communes"]
SEARCH = "https://www.epsm-marne.fr/recherche/structures"
PUBLICS = {"a": {"personne": "21"}, "c": {"personne": "23"}}
REIMS = "51454"
# The name the search knows a commune by when it is not its name or its La
# Poste spelling, found by hand: the commune it merged or renamed (for a merger,
# the one whose INSEE code it kept), or the search's own spelling.
OLD_NAMES = {
    "51030": "AY",  # Aÿ-Champagne
    "51075": "BOURGOGNE",  # Bourgogne-Fresne
    "51086": "BREUIL",  # Breuil-sur-Vesle
    "51457": "REUIL",  # Cœur-de-la-Vallée
    "51485": "ST HILAIRE AU TEMPLE",  # La Neuville-au-Temple
    "51513": "ST REMY EN BOUZEMONT ST GENEST",  # Saint-Remy-en-Bouzemont-Saint-Genest-et-Isson
    "51564": "TAUXIERES MUTRY",  # Val de Livre
    "51599": "VAUDEMANGES",  # Vaudemange
    "51612": "VERTUS",  # Blancs-Coteaux
    "51628": "VILLENEUVE ST VISTRE VILLEVOTTE",  # Villeneuve-Saint-Vistre-et-Villevotte
}


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSM de la Marne search into data/communes-marne.csv."""
    def old(commune: dict) -> list[str]:
        return list(filter(None, [OLD_NAMES.get(commune["code"])]))

    spellings = {"a": lambda commune: [commune["nom"], *old(commune)], "c": lambda commune: [commune["nom"], poste_name(commune["nom"]), *old(commune)]}
    fetch_search(SOURCE, SEARCH, PUBLICS, {"a": {REIMS}}, delay, prefixes=None, spellings=spellings)


if __name__ == "__main__":
    main()
