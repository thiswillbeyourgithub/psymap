# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of the search "Où consulter ?" of the EPSM de la
Sarthe (Allonnes, Le Mans) into the repository.

The form of the home page and of
https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/
has a select of the communes of the Sarthe (about 355, "1729" for AIGNE) and
of the ages of the patient ("26" for 16 and over, "23" for 0 to 12, the
13 to 16 left out), and GETs that page with both, which lists the structures
of the commune as cards, for example « CMP +de 16 ans . Conlie » among the
CMPs of the adults of Aigné (the department-wide addiction centre and
teenager centre are left out: only the cards titled "CMP" or "CMP/CATTG"
are kept). The answer lists every CMP of the commune's sector, joined by
" / ". Le Mans, split by street (a third select), is left out.

Usage::

    uv run parser/fetch_epsm72_communes.py   # about 30 min

It writes data/communes-epsm72.csv (paths.commune_tool_file), in the format
of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    1729,AIGNE,a,CMP Hélène Chaigneau +de 18 ans . Sect.3 . Le Mans / CMP +de 16 ans . Conlie / ...

After a new download, update the "epsm72-communes" entry of data/commune-tools/72.json
(edition, and the sha256 the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import html
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["epsm72-communes"]
PATIENTS = {"a": "26", "c": "23"}
# The commune the search splits by street.
LE_MANS = "1"


def page_cmps(page: str) -> list[str]:
    """
    The CMPs an answer lists: the titles starting with "CMP" (or
    "CMP/CATTG") of its cards tagged "Centre médico-psychologique (CMP)",
    spaces normalized.

    >>> page_cmps('<span class="card-structure__tag">Centre médico-psychologique (CMP)</span>'
    ...           '<div class="card-structure__content"><a href="x" class="card-structure__titre">CMP/CATTG -de 16 ans  . Sablé</a>'
    ...           '<span class="card-structure__tag">Centre médico-psychologique (CMP), Dispositif spécialisé</span>'
    ...           '<div class="card-structure__content"><a href="y" class="card-structure__titre">Centre de Consultations en Addictologie</a>')
    ['CMP/CATTG -de 16 ans . Sablé']
    """
    cards = re.findall(r'card-structure__tag">([^<]*)</span>.*?class="card-structure__titre">([^<]*)</a>', page, re.DOTALL)
    titles = [" ".join(html.unescape(title).split()) for tag, title in cards if "(CMP)" in tag]
    return [t for t in titles if re.match(r"CMP\b", t)]


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the EPSM de la Sarthe search into data/communes-epsm72.csv."""
    options = [o for o in select_options(get(SOURCE["url"]).decode("utf-8"), 'name="ville"') if o[0] != LE_MANS]
    logger.info(f"{len(options)} communes")
    rows = []
    for n, (cid, label) in enumerate(options, 1):
        for age, patient in PATIENTS.items():
            time.sleep(delay)
            page = get(f"{SOURCE['url']}?{urlencode({'patient': patient, 'ville': cid})}", timeout=60, tries=4).decode("utf-8")
            cmps = page_cmps(page)
            if not cmps:
                logger.warning(f"{age} {cid} {label!r}: no CMP, skipped")
                continue
            rows.append({"id": cid, "commune": label, "age": age, "cmp": " / ".join(cmps)})
        if n % 50 == 0:
            logger.info(f"{n}/{len(options)}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
