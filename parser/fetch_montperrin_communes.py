# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru"]
# ///
"""
Download the commune table of the CH Montperrin search (Aix-en-Provence,
part of the Bouches-du-Rhône and of the Vaucluse) into the repository.

The search, a block of https://www.ch-montperrin.fr/, reads static JSON
files: the list of communes of an age (type 1: adults, type 2: children),
then the CMPs of one commune id, the parameters written in the file name with
each other character than a letter or digit as "_" and its hexadecimal code,
for example
https://www.ch-montperrin.fr/_statique/secto/GetSectorisationInformation-_7btype_3a1_2c_20idSecteur_3a15_7d.json
(Alleins, adults) answers {"d": "<JSON>"}, the JSON being
{"Title": "Alleins", "Sector": "Territoire salon Miramas",
"CMP": [{"Title": "CMP Villa Blanche", "City": "Salon de Provence", ...}]}.

Aix-en-Provence is split by area and quarter (other files): it is left out,
with the entries naming only a quarter or a place. The labels carry no
postcode: that of their commune is appended, to tell the department.

Usage::

    uv run parser/fetch_montperrin_communes.py   # about 3 min

It writes data/communes-montperrin.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS)::

    id,commune,age,cmp
    15,Alleins 13980,a,CMP Villa Blanche

After a new download, update
commune_checks.COMMUNE_TOOLS["montperrin-communes"] (edition, and the sha256
the build checks; a new CMP needs its sector).

Written with Claude Code.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from communes import normalize_name, postcodes  # noqa: E402
from downloads import get  # noqa: E402
from paths import COMMUNES_FILE  # noqa: E402

SOURCE = COMMUNE_TOOLS["montperrin-communes"]
BASE = "https://www.ch-montperrin.fr/_statique/secto/"
TYPES = {"a": 1, "c": 2}
# Entries of the lists left out: the city split by quarter, its quarters and
# villages (they would give a part of it for the whole), a nuclear site
# (Cadarache), a plateau (Arbois) and a village whose commune is listed too.
SKIPPED = {"Aix-en-Provence", "Célony", "Les Milles", "Luynes", "Puyricard", "Cadarache", "Arbois", "Saint-Canadet"}


def file_url(method: str, params: str) -> str:
    """
    The URL of the static file of a method of the search and its parameters,
    as the chmStat function of its script writes it.

    >>> file_url("GetSectorisations", "{type:1}").rsplit("/", 1)[1]
    'GetSectorisations-_7btype_3a1_7d.json'
    """
    encoded = "".join(chr(b) if re.match("[A-Za-z0-9]", chr(b)) else f"_{b:02x}" for b in params.encode("utf-8"))
    return f"{BASE}{method}-{encoded}.json"


def payload(body: bytes) -> list | dict:
    """
    The content of a file of the search, JSON inside the "d" string of JSON.

    >>> payload(b'\\xef\\xbb\\xbf{"d": "[{\\\\"Id\\\\": 15}]"}')
    [{'Id': 15}]
    """
    return json.loads(json.loads(body.decode("utf-8-sig"))["d"])


def cmp_names(answer: dict) -> list[str]:
    """
    The CMPs of the answer for a commune, spaces normalized, each once.

    >>> cmp_names({"CMP": [{"Title": "CMP  Villa Blanche "}, {"Title": "CMP Villa Blanche"}]})
    ['CMP Villa Blanche']
    """
    return list(dict.fromkeys(" ".join(c["Title"].split()) for c in answer["CMP"] or []))


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the Montperrin search into data/communes-montperrin.csv."""
    communes = json.loads(COMMUNES_FILE.read_text(encoding="utf-8"))
    postcode = postcodes({d: communes[d] for d in SOURCE["depts"]})
    rows = []
    for age, number in TYPES.items():
        time.sleep(delay)
        entries = payload(get(file_url("GetSectorisations", f"{{type:{number}}}"), tries=4))
        logger.info(f"{age}: {len(entries)} entries")
        for entry in entries:
            label = entry["Title"].strip()
            if label in SKIPPED:
                logger.info(f"{age} {label!r}: left out")
                continue
            name = SOURCE["renames"].get(label, label)
            codes = [postcode[d, normalize_name(name)] for d in SOURCE["depts"] if (d, normalize_name(name)) in postcode]
            if len(codes) != 1:
                logger.warning(f"{age} {label!r}: {len(codes)} communes {name!r}, add it to renames; skipped")
                continue
            time.sleep(delay)
            answer = payload(get(file_url("GetSectorisationInformation", f"{{type:{number}, idSecteur:{entry['Id']}}}"), tries=4))
            cmps = cmp_names(answer)
            if not cmps:
                logger.warning(f"{age} {label!r}: no CMP, skipped")
                continue
            rows.append({"id": str(entry["Id"]), "commune": f"{label} {codes[0]}", "age": age, "cmp": " / ".join(cmps)})
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
