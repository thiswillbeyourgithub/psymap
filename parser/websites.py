"""
The websites of the sectors and of their structures (data/websites.csv),
for the "Site web" links of the app.

One row per website, with the columns code, structure, url and note:

- code: a sector code of the data files ("29G10", "75G16").
- structure: empty for the website of the whole sector (the page of its
  pôle or service), else the name of one of its structures, as in the data
  ("st" key "n"), for the page of that structure only.
- url: the live page (http or https). Empty on a sector row: its website
  was searched and none was found, which the app says.
  A sector split between several établissements désignés (11G05: CH de
  Limoux and CH de Narbonne, depending on the commune) has one sector row
  per établissement, each with its URL.
- note: where the URL was found or why there is none, for the maintainers
  only.

The sources themselves stay in data/sources/ (pdf_sources.py): a website is the page a
patient may open (its live URL), not a pinned copy, and it may be the page
the CMPs were transcribed from.

``add_websites`` puts the URLs on the sector records: key "w" on the
sector (its URL, a list of URLs for a sector with several sector rows, an
empty string for "searched, none found") and on each structure of that
name. ``website_counts`` sums up the coverage the build logs, every
sector having to end up either found or searched.
"""

from __future__ import annotations

import collections
import csv
from dataclasses import dataclass
from pathlib import Path

from paths import WEBSITES_FILE


@dataclass(frozen=True)
class Website:
    code: str
    structure: str
    url: str
    note: str


def read_websites(path: Path = WEBSITES_FILE) -> list[Website]:
    """
    The rows of data/websites.csv, checked on their own.

    Parameters
    ----------
    path : Path
        CSV with the columns code, structure, url, note.

    Returns
    -------
    list[Website]
        E.g. ``[Website(code="29G10", structure="CMP Kerarthur",
        url="https://www.epsm-quimper.fr/etablissement/cmp-kerarthur/",
        note=""), ...]``, in file order.

    Raises
    ------
    ValueError
        On a URL that is not http(s), an empty URL on a structure row (a
        structure without website just has no row), a structure listed
        twice, a sector URL listed twice, or an empty sector row next to
        other sector rows of its code (searched without result, yet found).
    """
    with path.open(encoding="utf-8", newline="") as f:
        rows = [Website(r["code"], r["structure"], r["url"], r["note"]) for r in csv.DictReader(f)]
    seen = set()
    for r in rows:
        where = f"{path.name}: {r.code} {r.structure!r}"
        if r.url and not r.url.startswith(("https://", "http://")):
            raise ValueError(f"{where}: not an http(s) URL: {r.url!r}")
        if not r.url and r.structure:
            raise ValueError(f"{where}: a structure row needs a URL")
        # A sector row is told apart by its URL, a structure row by its name.
        key = (r.code, r.structure or r.url)
        if key in seen:
            raise ValueError(f"{where}: listed twice")
        seen.add(key)
    sector_rows = collections.Counter(r.code for r in rows if not r.structure)
    for r in rows:
        if not r.structure and not r.url and sector_rows[r.code] > 1:
            raise ValueError(f"{path.name}: {r.code}: an empty sector row next to other sector rows")
    return rows


def add_websites(sectors: dict[str, dict], rows: list[Website]) -> list[str]:
    """
    Put the websites on the sector records, in place.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector records by code (see datafile.py), e.g. ``{"29G10": {"d":
        "29", ..., "st": [{"n": "CMP Kerarthur", ...}]}}``.
    rows : list[Website]
        From ``read_websites``.

    Returns
    -------
    list[str]
        The rows that match nothing, e.g. ``["29G10 'CMP Kerartur': no
        such structure"]``, for the build to refuse: a renamed structure
        must not lose its website silently.
    """
    errors = []
    for r in rows:
        sector = sectors.get(r.code)
        if sector is None:
            errors.append(f"{r.code}: no such sector")
        elif not r.structure:
            # The second sector row of a code (one per établissement) turns
            # its URL into a list (read_websites: never next to an empty row).
            w = sector.get("w")
            sector["w"] = [*([w] if isinstance(w, str) else w), r.url] if w else r.url
        else:
            hits = [x for x in sector["st"] if x["n"] == r.structure]
            if not hits:
                errors.append(f"{r.code} {r.structure!r}: no such structure")
            for x in hits:
                x["w"] = r.url
    return errors


def website_counts(sectors: dict[str, dict]) -> dict[str, int]:
    """
    How many sectors have a website, were searched without result, or were
    not searched yet.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector records after ``add_websites``.

    Returns
    -------
    dict[str, int]
        E.g. ``{"found": 11, "none": 2, "unsearched": 850}``. A sector
        counts as found when it or one of its structures has a URL.
    """
    found = sum(1 for s in sectors.values() if s.get("w") or any(x.get("w") for x in s["st"]))
    none = sum(1 for s in sectors.values() if s.get("w") == "" and not any(x.get("w") for x in s["st"]))
    return {"found": found, "none": none, "unsearched": len(sectors) - found - none}
