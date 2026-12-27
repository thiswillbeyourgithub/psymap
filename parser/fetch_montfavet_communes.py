# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CH de Montfavet search ("Comment et où
consulter ?", Vaucluse and the north of the Bouches-du-Rhône) into the
repository.

The form of https://www.ch-montfavet.fr/votre-parcours/comment-et-ou-consulter/
(the CMS of the EPSM du Loiret, fetch_loiret_communes.py) posts a profile (18
adults, 19 children and teenagers) and a commune name of its select (about
160, the Vaucluse and 19 communes of the Bouches-du-Rhône), and answers a
pôle, a "blocPole" block headed by its name with all its structures, for
example « Pôle Grand Avignon Alpilles » for the adults of Barbentane (with the
CMP L'Acampado of Châteaurenard, the CMP of Saint-Rémy-de-Provence and those
of Avignon). The pôle being the answer, not one of its CMPs, it is stored
followed by the department of the commune: a pôle spans both departments,
whose sectors differ ("Pôle Grand Avignon Alpilles (13)"). The labels carry
no postcode: that of their commune is appended, to tell the department.

Usage::

    uv run parser/fetch_montfavet_communes.py   # about 11 min

It writes data/communes-montfavet.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    Barbentane,Barbentane 13570,a,Pôle Grand Avignon Alpilles (13)

After a new download, update the "montfavet-communes" entry of data/commune-tools/multi.json
(edition, and the sha256 the build checks; a new pôle needs its sectors).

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

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from communes import label_postcode, postcodes  # noqa: E402
from downloads import get  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["montfavet-communes"]
PROFILS = {"a": "18", "c": "19"}
# The "Sélectionner" option of the select.
NO_COMMUNE = "00"
# Entries of the select left out: a quarter of Avignon, which is listed too
# (it would give a part of the city for the whole).
SKIPPED = {"Montfavet"}


def page_poles(page: str) -> list[str]:
    """
    The pôles an answer gives: the headings of its "blocPole" blocks,
    unescaped, spaces normalized.

    >>> page_poles('<div id="blocPole293" class="blocPole consultation">\\n<div class="x"><div class="y">\\n<h1>Pôle de psychiatrie de l&rsquo;enfant  et de l&rsquo;adolescent</h1>')
    ['Pôle de psychiatrie de l’enfant et de l’adolescent']
    >>> page_poles('<h1 class="gauche">Comment et où consulter ?</h1>')
    []
    """
    heads = re.findall(r'class="blocPole[ "].*?<h1>(.*?)</h1>', page, re.S)
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", "", h)).split()) for h in heads]


@click.command()
@click.option("--delay", default=1.5, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Montfavet search into data/communes-montfavet.csv."""
    options = [o for o in select_options(get(SOURCE["url"]).decode("utf-8"), 'name="ville"', r'[^"]+') if o[0] != NO_COMMUNE]
    logger.info(f"{len(options)} communes")
    postcode = postcodes(json.loads(COMMUNES_FILE.read_text(encoding="utf-8")))
    rows = []
    for value, label in options:
        if label in SKIPPED:
            logger.info(f"{label!r}: left out")
            continue
        code = label_postcode(SOURCE["renames"].get(label, label), postcode, SOURCE["depts"])
        if code is None:
            logger.warning(f"{label!r}: no single commune in {SOURCE['depts']}, add it to renames; skipped")
            continue
        for age, profil in PROFILS.items():
            time.sleep(delay)
            fields = {"ville": value, "profil": profil, "cache": "valid"}
            poles = page_poles(get(SOURCE["url"], timeout=60, data=fields, tries=4).decode("utf-8"))
            if not poles:
                logger.warning(f"{age} {label!r}: no pôle, skipped")
                continue
            rows.append({"id": value, "commune": f"{label} {code}", "age": age, "cmp": " / ".join(f"{p} ({code[:2]})" for p in poles)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
