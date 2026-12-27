# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the CMP search of the Hôpitaux La Rochelle Ré
Aunis (Charente-Maritime) into the repository.

The page
https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/annuaire-cmp/
has a select of 123 places of the department, most options carrying the
tool's id of their sector (data-cmp-secteur). Its script posts action=get_cmp,
commune, rue and secteur to /wp/wp-admin/admin-ajax.php, which answers JSON:
the CMPs as WordPress posts, for Anais "cmp_adultes": "CMP - CATTP Le
Belem", "cmp_enfants": "CMPE LA ROCHELLE". For a commune split between
sectors (La Rochelle) it first answers "affich_rues" and the streets
("rues_options", each with its sector): one street of each sector is then
asked, and their CMPs are joined. The "cmp_adolescents" structures are left
out: the child answer is "cmp_enfants". A place the search answers nothing
for (Les Boucholeurs, L'Ile d'Aix) has no row.

Usage::

    uv run parser/fetch_larochelle_communes.py   # about 3 min

It writes data/communes-larochelle.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    20533,Anais,a,CMP - CATTP Le Belem

After a new download, update
the "larochelle-communes" entry of data/commune-tools/17.json (edition, and the sha256
the build checks; a new CMP needs its sector).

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
from downloads import get  # noqa: E402

SOURCE = COMMUNE_TOOLS["larochelle-communes"]
AJAX = "https://www.ch-larochelle.fr/wp/wp-admin/admin-ajax.php"
ANSWERS = {"a": "cmp_adultes", "c": "cmp_enfants"}


def sector_options(page: str) -> list[tuple[str, str, str]]:
    """
    The (value, sector id, label) of the options of the communes of the page
    or of the streets of an answer, the sector "" for those without (La
    Rochelle), the empty option left out.

    >>> sector_options('<option value="">-</option><option value="20533"  data-cmp-secteur="20515" >Anais</option><option value="20609" >La Rochelle</option>')
    [('20533', '20515', 'Anais'), ('20609', '', 'La Rochelle')]
    >>> sector_options("<option value='Allée du Mail' data-cmp-secteur='20515' >Allée du Mail</option>")
    [('Allée du Mail', '20515', 'Allée du Mail')]
    """
    found = re.findall(r"""<option value=(["'])((?:(?!\1).)+)\1(?:\s+data-cmp-secteur=["'](\d+)["'])?\s*>([^<]*)<""", page)
    return [(html.unescape(value), sector, html.unescape(label).strip()) for _, value, sector, label in found]


def answer_cmps(answer: dict, key: str) -> list[str]:
    """
    The titles of the posts of a list of an answer, spaces normalized.

    >>> answer_cmps({"cmp_adultes": [{"post_title": "CMP &#8211; CATTP  Le Belem"}]}, "cmp_adultes")
    ['CMP – CATTP Le Belem']
    >>> answer_cmps({"cmp_enfants": False}, "cmp_enfants")
    []
    """
    return [" ".join(html.unescape(post["post_title"]).split()) for post in answer.get(key) or []]


def ask(commune: str, sector: str, street: str, delay: float) -> dict:
    """The JSON answer of the search for a commune id, sector id and street ("" for none), {} for the empty list of a place without any."""
    time.sleep(delay)
    fields = {"action": "get_cmp", "commune": commune, "rue": street, "secteur": sector}
    return json.loads(get(AJAX, timeout=60, data=fields, headers={"X-Requested-With": "XMLHttpRequest"}, tries=4)) or {}


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the La Rochelle search into data/communes-larochelle.csv."""
    page = get(SOURCE["url"], tries=4).decode("utf-8")
    select = re.search(r'<select[^>]*id="commune".*?</select>', page, re.DOTALL)
    communes = sector_options(select.group(0)) if select else []
    if not communes:
        raise ValueError("no commune in the page: it changed")
    logger.info(f"{len(communes)} communes")
    rows = []
    for n, (cid, sector, label) in enumerate(communes, 1):
        answers = [ask(cid, sector, "", delay)]
        if answers[0].get("affich_rues"):
            streets = {s: value for value, s, _ in sector_options(answers[0]["rues_options"]) if s}
            logger.info(f"{label}: split by street between the sectors {sorted(streets)}")
            answers = [ask(cid, s, street, delay) for s, street in sorted(streets.items())]
        for age, key in ANSWERS.items():
            cmps = list(dict.fromkeys(c for answer in answers for c in answer_cmps(answer, key)))
            if cmps:
                rows.append({"id": cid, "commune": label, "age": age, "cmp": " / ".join(cmps)})
            else:
                logger.warning(f"{age} {cid} {label!r}: no CMP, skipped")
        if n % 25 == 0:
            logger.info(f"{n}/{len(communes)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
