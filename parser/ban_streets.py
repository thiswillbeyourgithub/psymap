"""
The street list of the Île-de-France search (web/streets-idf.jsonl), from
the Base Adresse Nationale (BAN).

The problem: the main search only knows the streets of the guide indexes
(Paris, Saint-Denis, Montreuil). "rue Albert-Dhalenne" alone finds nothing,
although the street is in Saint-Ouen-sur-Seine, and nothing helps the user
type a street or commune name.

The answer here: every street name of the Île-de-France departments with
its commune, so the app can complete a street as it is typed and, when a
query has no commune, suggest the communes that have the typed street
("Vouliez-vous dire : Rue Albert Dhalenne, Saint-Ouen-sur-Seine"). The app
loads the list lazily, in the Île-de-France zone only: nothing is sent
while typing.

Like the street positions of ban.py, the list comes from the department
files downloaded by `build_data.py fetch-ban`, written to a versioned
extract (paths.BAN_STREETS_FILE, hash "streets_sha256" of ban.BAN_SOURCE),
one line per commune and street:

    insee,name,old
    93070,Rue Albert Dhalenne,
    93066,Rue Marie-Claude Vaillant-Couturier,Pierrefitte-sur-Seine

`old` is the former commune of a street of a commune nouvelle (Pierrefitte-
sur-Seine, inside Saint-Denis since 2025), empty otherwise. The build turns
the extract into web/streets-idf.jsonl (streets_jsonl), one line per
street name, spellings that normalise alike merged, with the INSEE codes
of its communes:

    ["Rue Albert Dhalenne", "93070"]
    ["Rue de la République", "75111", "93066", "93070", ...]

A code followed by a place ("93066 Pierrefitte-sur-Seine") means that
place is what to type with the street to land on the right part of the
commune: the build only keeps a former commune name the data file knows
as an alias of the commune.

Developed with Claude Code.
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from ban import ban_rows
from communes import normalize_name


def street_names(path: Path) -> set[tuple[str, str, str]]:
    """
    The streets of a BAN department file, all communes.

    Parameters
    ----------
    path : Path
        A downloaded `adresses-XX.csv.gz` (ban.ban_rows).

    Returns
    -------
    set[tuple[str, str, str]]
        (INSEE code, street name, former commune name or "").
    """
    out: set[tuple[str, str, str]] = set()
    for r in ban_rows(path):
        old = r.get("code_insee_ancienne_commune") or r["code_insee"]
        out.add((r["code_insee"], r["nom_voie"], r.get("nom_ancienne_commune", "") if old != r["code_insee"] else ""))
    return out


def write_streets(*, rows: set[tuple[str, str, str]], path: Path) -> None:
    """Write the versioned extract (format in the module docstring), sorted."""
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["insee", "name", "old"])
        w.writerows(sorted(rows))


def read_streets(path: Path) -> list[tuple[str, str, str]]:
    """
    Read the versioned extract back.

    Examples
    --------
    >>> import tempfile
    >>> p = Path(tempfile.mkdtemp()) / "streets.csv"
    >>> rows = {("93070", "Rue Albert Dhalenne", ""), ("93066", "Rue Haute", "Pierrefitte-sur-Seine")}
    >>> write_streets(rows=rows, path=p)
    >>> read_streets(p)
    [('93066', 'Rue Haute', 'Pierrefitte-sur-Seine'), ('93070', 'Rue Albert Dhalenne', '')]
    """
    with path.open(encoding="utf-8", newline="") as f:
        return [(r["insee"], r["name"], r["old"]) for r in csv.DictReader(f)]


def streets_jsonl(*, rows: list[tuple[str, str, str]], communes: list[dict]) -> str:
    """
    The web/streets-idf.jsonl text (format in the module docstring).

    Parameters
    ----------
    rows : list[tuple[str, str, str]]
        The extract (read_streets).
    communes : list[dict]
        Commune records of the data file: a former commune name is kept
        only if it is an alias of its commune ("alias"), and the streets
        of communes absent from the data file are dropped.

    Returns
    -------
    str
        One JSON array per street name, sorted by normalised name.

    Examples
    --------
    >>> communes = [{"insee": "93070", "alias": []}, {"insee": "93066", "alias": ["Pierrefitte-sur-Seine"]}]
    >>> rows = [("93070", "Rue Albert Dhalenne", ""), ("93066", "Rue Albert-Dhalenne", ""),
    ...         ("93070", "Rue Albert Dhalenne", ""), ("93066", "Rue Haute", "Pierrefitte-sur-Seine"),
    ...         ("93066", "Rue Basse", "Ailleurs"), ("99999", "Rue Basse", "")]
    >>> print(streets_jsonl(rows=rows, communes=communes), end="")
    ["Rue Albert Dhalenne","93066","93070"]
    ["Rue Basse","93066"]
    ["Rue Haute","93066 Pierrefitte-sur-Seine"]
    """
    aliases = {c["insee"]: {normalize_name(a) for a in c.get("alias", [])} for c in communes if c.get("insee")}
    spellings: dict[str, Counter] = defaultdict(Counter)
    places: dict[str, set[str]] = defaultdict(set)
    for insee, name, old in rows:
        if insee not in aliases:
            continue
        key = normalize_name(name)
        spellings[key][name] += 1
        places[key].add(f"{insee} {old}" if old and normalize_name(old) in aliases[insee] else insee)
    lines = []
    for key in sorted(spellings):
        # Most frequent spelling, the first in alphabetical order on a tie.
        name = min(spellings[key], key=lambda s: (-spellings[key][s], s))
        lines.append(json.dumps([name, *sorted(places[key])], ensure_ascii=False, separators=(",", ":")) + "\n")
    return "".join(lines)
