"""
Read and write web/data.jsonl, the data file of the psymap web app.

The file is generated (by `build_data.py build` or `serve`) and never
committed: it holds the phone numbers and addresses extracted from the
Psycom PDFs. It is JSON Lines, one record per line, each with a type `t`:

    {"t": "meta", "generated": "2026-12-02", "guides": {...}, "cpoa": {...},
     "coverage": {"75": {"tier": "ok", ...}}, "tiers": {...}, "kinds": {...},
     "stkinds": {...}, "acronyms": {...}}
    {"t": "sector", "code": "75G04", "d": "75", "page": 135, "att": ..., ...}
    {"t": "unit", "d": "95", "page": 55, "cat": "inter", "s": [...], "st": [...]}
    {"t": "commune", "d": "93", "name": "Saint-Denis", ...}
    {"t": "street", "r": ["Abbé Groult rue", 14, "1-49", [[1, 1, 49]], "75G16", "75I07", 247]}
    {"t": "voie", "r": ["Allée Yvette Guilbert", 16, "75117_9987", [[983, 81]]]}
    {"t": "issue", "kind": "overlap", "d": "31", "insee": ["31555"], "text": "...", "src": [...]}

Voies are the streets missing from the street indexes, with their nearest
indexed rows (see ban.py). Issues are the discrepancies found at build time (see issues.py), last in
the file; place_issues says on which commune or sector they are shown.

web/france.jsonl (the departments from the ANAP map) has the same format;
merge_data appends it to web/data.jsonl.

Reading it back gives the dict documented in the header of build_data.py
(`{"generated", "guides", "cpoa", "sectors", "units", "communes",
"streets", "voies", "issues"}`), which
is what the parsers' tests and the web app work with. Line order matters for
one thing only: a street refers to its commune by index, i.e. by the rank of
its line among the commune lines.

The browser reads the same format with `parseDataJsonl` in web/common.js:
the two readers must stay in sync (tests/test_data.py and the node tests
both load the file through them).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

# Meta fields written only when the data dict has them: the reliability
# tier of each department of the file and the legends of the tiers
# (coverage.py), the headings of the issue kinds (issues.KINDS), the labels
# of the structure kinds (structure_names.STRUCTURE_KINDS). They are data
# rather than JavaScript constants so the status page (web/status.js) and
# the sector cards (web/results.js) have no copy of them.
OPTIONAL_META = ("coverage", "tiers", "kinds", "stkinds", "acronyms")


def _records(data: dict) -> Iterator[dict]:
    """Yield the JSONL records of a data dict, in file order."""
    meta = {"generated": data["generated"], "guides": data["guides"], "cpoa": data["cpoa"]}
    # Optional: a data dict built by a test may lack them.
    meta |= {k: data[k] for k in OPTIONAL_META if k in data}
    yield {"t": "meta", **meta}
    for code, sector in data["sectors"].items():
        yield {"t": "sector", "code": code, **sector}
    for unit in data["units"]:
        yield {"t": "unit", **unit}
    for commune in data["communes"]:
        yield {"t": "commune", **commune}
    for street in data["streets"]:
        # Streets stay arrays (about 7000 of them, mostly Paris): repeating
        # their 7 or 8 keys on every line would double the file size.
        yield {"t": "street", "r": street}
    # .get: a data dict built by a test may have no voies nor issues.
    for voie in data.get("voies", []):
        yield {"t": "voie", "r": voie}
    for issue in data.get("issues", []):
        yield {"t": "issue", **issue}


def write_data(data: dict, path: Path) -> None:
    """
    Write a data dict as JSON Lines.

    Parameters
    ----------
    data : dict
        Dict with the keys generated, guides, cpoa, sectors, units,
        communes, streets and optionally voies and issues (see
        build_data.py).
    path : Path
        Output file, usually web/data.jsonl.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    # Compact separators: the file is downloaded by the browser.
    lines = (json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in _records(data))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_data(path: Path) -> dict:
    """
    Read web/data.jsonl back into a data dict.

    Parameters
    ----------
    path : Path
        File written by write_data.

    Returns
    -------
    dict
        Same dict as given to write_data, with "voies" and "issues" ([]
        when the file has none).

    Examples
    --------
    >>> import tempfile
    >>> d = {"generated": "2026-12-02", "guides": {}, "cpoa": {},
    ...      "sectors": {"75G01": {"d": "75"}}, "units": [{"d": "75", "cat": "urg"}],
    ...      "communes": [{"name": "X"}],
    ...      "streets": [["A rue", 0, "", [], "75G01", "75I01", 3]],
    ...      "voies": [["Rue B", 0, "75101_0001", [[0, 40]]]],
    ...      "issues": [{"kind": "overlap", "d": "75", "text": "t", "src": [["75", 3, "x"]]}]}
    >>> p = Path(tempfile.mkdtemp()) / "d.jsonl"
    >>> write_data(d, p)
    >>> read_data(p) == d
    True
    """
    data: dict = {"sectors": {}, "units": [], "communes": [], "streets": [], "voies": [], "issues": []}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        rec = json.loads(line)
        kind = rec.pop("t")
        if kind == "meta":
            data.update(rec)
        elif kind == "sector":
            data["sectors"][rec.pop("code")] = rec
        elif kind == "unit":
            data["units"].append(rec)
        elif kind == "commune":
            data["communes"].append(rec)
        elif kind == "street":
            data["streets"].append(rec["r"])
        elif kind == "voie":
            data["voies"].append(rec["r"])
        elif kind == "issue":
            data["issues"].append(rec)
        else:
            raise ValueError(f"unknown record type {kind!r} in {path}")
    return data


def merge_data(base: dict, extra: dict) -> dict:
    """
    Add a second data file (web/france.jsonl) to a first one (web/data.jsonl).

    Mirrors `mergeData` of web/common.js (the app does the same in the
    browser). The communes of `extra` are appended, so the street indexes
    of `base` stay valid: build_data.py writes the two files from one commune
    list, base first. Meta fields (generated, cpoa, tiers, kinds, stkinds, acronyms) are those
    of `base`, except "coverage" which joins both.

    Parameters
    ----------
    base, extra : dict
        Data dicts as returned by read_data.

    Returns
    -------
    dict
        A new dict; the inputs are not modified.

    Examples
    --------
    >>> a = {"generated": "d", "guides": {"75": {}}, "cpoa": {}, "sectors": {"75G01": {}},
    ...      "units": [], "communes": [{"name": "A"}], "streets": [["r", 0]], "issues": [{"d": "75"}]}
    >>> b = {"generated": "d", "guides": {"anap": {}}, "cpoa": None, "sectors": {"01G01": {}},
    ...      "units": [], "communes": [{"name": "B"}], "streets": [], "issues": [{"d": "31"}]}
    >>> m = merge_data(a, b)
    >>> sorted(m["guides"]), [c["name"] for c in m["communes"]], m["streets"], m["issues"]
    (['75', 'anap'], ['A', 'B'], [['r', 0]], [{'d': '75'}, {'d': '31'}])
    """
    return {
        **base,
        "guides": {**base["guides"], **extra["guides"]},
        "sectors": {**base["sectors"], **extra["sectors"]},
        "units": base["units"] + extra["units"],
        "communes": base["communes"] + extra["communes"],
        "streets": base["streets"] + extra["streets"],
        # Voies refer to street rows by index: valid since the streets of
        # `extra` come after those of `base` (france.jsonl has none anyway).
        "voies": base.get("voies", []) + extra.get("voies", []),
        "issues": base.get("issues", []) + extra.get("issues", []),
        # Each file has the tiers of its own departments.
        "coverage": {**base.get("coverage", {}), **extra.get("coverage", {})},
    }


def place_issues(*, issues: list[dict], insee: str | None = None, code: str | None = None) -> list[dict]:
    """
    The issues shown on the card or page of a commune or of a sector.

    Mirror of placeIssues in web/common.js: an issue with communes goes to
    them, one without communes to its sectors. A Toulouse quartier listed by
    two CMPs is thus shown once on the Toulouse card, not on each of its 8
    sector cards.

    Examples
    --------
    >>> a = {"insee": ["31555"], "codes": ["31G04"]}
    >>> b = {"codes": ["31G04"]}
    >>> place_issues(issues=[a, b], insee="31555") == [a], place_issues(issues=[a, b], code="31G04") == [b]
    (True, True)

    Parameters
    ----------
    issues : list[dict]
        data["issues"].
    insee : str | None
        Commune of the page.
    code : str | None
        Sector of the page.

    Returns
    -------
    list[dict]
        The matching issues, in file order.
    """
    if insee is not None:
        return [i for i in issues if insee in i.get("insee", [])]
    return [i for i in issues if not i.get("insee") and code in i.get("codes", [])]
