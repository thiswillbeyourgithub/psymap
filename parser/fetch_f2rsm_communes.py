# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "loguru", "pymupdf"]
# ///
"""
Download the commune table of « L'annuaire des CMP » of the F2RSM Psy
(Fédération régionale de recherche en psychiatrie et santé mentale
Hauts-de-France) into the repository.

The page https://www.f2rsmpsy.fr/annuaire-des-CMP has a select of the
communes of the five departments of the region (about 3 850, valued by
their INSEE code: "59009" for « Villeneuve-d'Ascq (59) »). Its script
posts the commune to /api_cmp.php (action "getCMPAndStruct", with an
empty street and structure type), which answers in JSON the places to
show on the map: the CMPs of the commune carry the sector they serve,
adult and child, the clinics and emergency rooms none. For example for
59009 ``[{"secteur": "59G11", "code": "59G11.1", "validite":
"03/30/2012", ...}, {"secteur": "59I06", "code": "59I06.4", ...}]``.

The tool names the sector itself, so the table's "cmp" is the sector code
(several joined by " / ", the two adult sectors of Arras). Each CMP has a
"validite" date (month first, or an Excel serial day "44621" for
2022-03-01): a CMP validated before December 2016 (MIN_VALIDITY) is left
out, psymap citing only sources of the last ten years; one without a date
is kept. The large communes (Lille, Roubaix, Amiens) answer nothing
without a street: their street select (the page posted with the commune)
is read and every street asked, the commune taking the sectors of all its
streets.

Usage::

    uv run parser/fetch_f2rsm_communes.py   # about 2 h 30

It writes data/communes-f2rsm.csv (paths.commune_tool_file), in the
format of the commune tools (commune_checks.COMMUNE_TOOLS), the commune
labelled with its INSEE code instead of its department, as the ARS
layers::

    id,commune,age,cmp
    59009,Villeneuve-d'Ascq (59009),c,59I06

After a new download, update the "f2rsm-communes" entry of data/commune-tools/multi.json
(edition, and the sha256 the build checks; a new sector code needs its
"cmps" entry).

Written with Claude Code.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import click
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commune_checks import COMMUNE_TOOLS, write_tool_table  # noqa: E402
from downloads import get  # noqa: E402
from street_tables import select_options  # noqa: E402

SOURCE = COMMUNE_TOOLS["f2rsm-communes"]
API = "https://www.f2rsmpsy.fr/api_cmp.php"
# The oldest validation date of a CMP kept: ten years before the download.
MIN_VALIDITY = date(2016, 12, 1)
# Day 0 of the Excel serial dates some "validite" hold.
EXCEL_EPOCH = date(1899, 12, 30)
# Age of the letter of a sector code.
AGES = {"G": "a", "I": "c"}
# A commune with more streets than this is not walked: the run stops.
MAX_STREETS = 3000


def quoted_options(page: str, select: str, value: str = r"\d+") -> list[tuple[str, str]]:
    """
    The options of a select of the page (street_tables.select_options),
    whose values the site quotes with apostrophes.

    >>> quoted_options("<select name=\\"rue\\"><option></option> <option value=''  > </option> <option value='3027'  >Abbé Aerts (rue de l') </option></select>", 'name="rue"')
    [('3027', "Abbé Aerts (rue de l')")]
    """
    return select_options(re.sub(r"value='([^']*)'", r'value="\1"', page), select, value)


def commune_label(insee: str, label: str) -> str:
    """
    The label of a commune option with its INSEE code instead of its
    department, so that commune_checks.label_place finds the department.

    >>> commune_label("59009", "Villeneuve-d'Ascq (59)")
    "Villeneuve-d'Ascq (59009)"
    """
    name = re.sub(r"\s*\(\d\d\)$", "", label)
    return f"{name} ({insee})"


def validity(value: str) -> date | None:
    """
    The validation date of a CMP of an answer, month first or an Excel
    serial day, None when it has none.

    >>> validity("04/19/2018"), validity("44621"), validity("")
    (datetime.date(2018, 4, 19), datetime.date(2022, 3, 1), None)
    """
    value = value.strip()
    if not value:
        return None
    if value.isdigit():
        return EXCEL_EPOCH + timedelta(days=int(value))
    return datetime.strptime(value, "%m/%d/%Y").date()


def sector_places(answer: list[dict]) -> list[tuple[str, str]]:
    """
    The (sector, validite) of the places of an answer serving a sector, the
    clinics and emergency rooms (no "secteur") left out.

    >>> sector_places([{"secteur": "59G11", "validite": "03/30/2012"}, {"secteur": "", "validite": ""}, {"secteur": None}])
    [('59G11', '03/30/2012')]

    A CMP of two sectors writes them "02G06/07" (Saint-Quentin):

    >>> sector_places([{"secteur": "02G06/07", "validite": ""}])
    [('02G06', ''), ('02G07', '')]
    """
    places = []
    for place in answer:
        sector = (place.get("secteur") or "").strip()
        if not sector:
            continue
        valid = place.get("validite") or ""
        if pair := re.fullmatch(r"(\d{2}[GI])(\d{2})/(\d{2})", sector):
            places += [(pair[1] + pair[2], valid), (pair[1] + pair[3], valid)]
        else:
            places.append((sector, valid))
    return places


class Search:
    """The search of the tool, counting its requests and the CMPs it leaves out."""

    def __init__(self, delay: float) -> None:
        self.delay = delay
        self.queries = 0
        # Communes per sector code.
        self.old: Counter[str] = Counter()
        self.undated: Counter[str] = Counter()

    def ask(self, insee: str, street: str = "") -> list[tuple[str, str]]:
        """The (sector, validite) of the CMPs of a commune, or of one of its streets."""
        time.sleep(self.delay)
        self.queries += 1
        fields = {"action": "getCMPAndStruct", "commune": insee, "rue": street, "type_structure": ""}
        return sector_places(json.loads(get(API, timeout=60, data=fields, tries=4)))

    def streets(self, insee: str) -> list[tuple[str, str]]:
        """The (id, name) of the streets of a commune, none when the tool does not split it."""
        time.sleep(self.delay)
        page = get(SOURCE["url"], timeout=60, data={"commune": insee}, tries=4).decode("utf-8")
        return quoted_options(page, 'name="rue"') if 'name="rue"' in page else []

    def kept(self, places: list[tuple[str, str]]) -> dict[str, list[str]]:
        """
        The sectors of the places of a commune by age, those validated
        before MIN_VALIDITY left out; the communes of each sector left out
        or kept without a date are counted.
        """
        ages: dict[str, set[str]] = {}
        old, undated = set(), set()
        for sector, valid in places:
            try:
                day = validity(valid)
            except ValueError:
                logger.warning(f"{sector}: unreadable validite {valid!r}, kept as undated")
                day = None
            if day is None:
                undated.add(sector)
            elif day < MIN_VALIDITY:
                old.add(sector)
                continue
            if sector[2:3] not in AGES:
                logger.warning(f"{sector}: not an adult or child sector, skipped")
                continue
            ages.setdefault(AGES[sector[2]], set()).add(sector)
        self.old.update(old)
        self.undated.update(undated)
        return {age: sorted(sectors) for age, sectors in ages.items()}


@click.command()
@click.option("--delay", default=1.0, show_default=True, help="Seconds between two requests.")
def main(delay: float) -> None:
    """Download the commune table of the F2RSM Psy annuaire des CMP into data/communes-f2rsm.csv."""
    options = quoted_options(get(SOURCE["url"]).decode("utf-8"), 'name="commune"', r"\d{5}")
    options = [(insee, label) for insee, label in options if insee[:2] in SOURCE["depts"]]
    logger.info(f"{len(options)} communes of {SOURCE['depts']}")
    search = Search(delay)
    rows = []
    split = 0
    for n, (insee, label) in enumerate(options, 1):
        places = search.ask(insee)
        if not places:
            streets = search.streets(insee)
            if len(streets) > MAX_STREETS:
                raise click.ClickException(f"{insee} {label!r}: {len(streets)} streets, more than {MAX_STREETS}")
            if streets:
                split += 1
                logger.info(f"{insee} {label!r}: no sector without a street, asking its {len(streets)} streets")
                places = [p for sid, _ in streets for p in search.ask(insee, sid)]
        ages = search.kept(places)
        if not places:
            logger.warning(f"{insee} {label!r}: no sector, skipped")
        elif len(ages) < 2:
            logger.info(f"{insee} {label!r}: only {sorted(ages)} kept of {sorted({s for s, _ in places})}")
        rows.extend({"id": insee, "commune": commune_label(insee, label), "age": age, "cmp": " / ".join(sectors)} for age, sectors in ages.items())
        if n % 100 == 0:
            logger.info(f"{n}/{len(options)}, {search.queries} requests")
    logger.info(f"{search.queries} requests, {split} communes asked by street")
    logger.info(f"left out, validated before {MIN_VALIDITY}: {sum(search.old.values())} commune sectors, sectors {dict(sorted(search.old.items()))}")
    logger.info(f"kept without a validite: {sum(search.undated.values())} commune sectors, sectors {dict(sorted(search.undated.items()))}")
    write_tool_table(SOURCE, rows)


if __name__ == "__main__":
    main()
