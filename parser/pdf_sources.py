"""
The downloaded documents other than the Psycom guides: regional PDFs and
web pages that give the sectors of a commune or the CMPs of a sector
outside Île-de-France.

They are downloaded at build time and checked by SHA-256 like the Psycom
guides (source_files.required_pdfs), so a new edition is never used before
being reviewed. Each one is parsed by its own module, named in the "doc"
field of its entry (or of the first entry of its group).

The entries live in data/sources/<department>.json (01.json ... 2A.json,
974.json), plus data/sources/multi.json for the documents of several
departments or of none, so that adding a source never means editing one
huge file. A source goes to the department of the sector codes that use it
(its rows of transcribed-cmps.csv and commune-checks.csv, the sectors
citing it). Each file is a JSON object, key -> entry, written as
``json.dumps(entries, indent=2, ensure_ascii=False) + "\\n"`` (dump_sources),
which is also how `build_data.py archive` rewrites it. A key may appear in
one file only (read_sources refuses a second one).

Keeping them in data files, apart from their parsers, lets the build, the
`download` command and the tests treat every document the same way.

Fields of an entry: "name" is how the web app cites it in its source links
and footers (web/common.js pdfLink, sourcesText), where the Psycom guides
are cited as "guide <title> <edition>"; "title" and "edition" its short
label; "url" the live document; "archive" a Wayback Machine copy of the
same file (see guides.GUIDES, checked by `check-sources`); "sha256"
and "file" the reviewed copy and its local name. The keys are the "g"
value of the data file records that come from them (see build_data.py).
"doc" (which module reads the document, and for what) and "note" (any
other remark on the entry or the group of entries it starts) are for the
people and agents editing the files; the build ignores them.

An entry can also be a web page (an hospital page listing its CMPs, see
transcribed_cmps.py). Its live copy changes at every load, so its "pinned" key is
"archive": the build downloads and checks its Wayback Machine capture, and
`check-sources` only checks that the live page still answers. The app
links it without page number (its records have page 0).

A web page giving only one structure of a sector its FINESS units list too
(a Santé.fr page of one CMP) has "keep_finess": true: the build keeps the
other FINESS units of the sector after it (build_data.py,
finess_parser.same_structure). Santé.fr fiches with the sector code in their
title or URL use this mode unless their note says otherwise, and the
first phone of each fiche (a second one is usually the hospital
switchboard).

A web page that completes an older source of its sectors rather than
replacing it has "append": true: its CMPs come after those of the older
source, which the sector keeps citing (sector_assembly.append_structures; the
Santé.fr fiches of the Toulouse CMPs after the 2018 Marchant leaflet). One
with "first": true puts its CMP first in a Psycom guide sector and drops
the guide's copy of it, the other structures of the guide staying listed
(the 92 and 94 guides of 2018). One with "replace": true gives all the
structures of its sectors, Île-de-France ones included, like a page outside
it (the sector pages of the GHT Psy Sud Paris replace the 2018 guides).
A page showing that a structure of an older source closed or merged into
another lists it under "drops", names by sector code (`{"92G10": ["CMP
Petit Nanterre"]}`, sector_assembly.drop_structures), with or without
rows of its own.

A web page Save Page Now could not capture yet (its rate limit, an outage)
has "archive_pending": true and no "archive" nor "pinned": its "sha256" and
local file are a direct download of the live page, its rows are checked
against that file, and the app cites it without archived copy. The live
page cannot give that file back, so a machine without it builds without it
(source_files.get_pdf). Once captured, the entry gets its "archive" and
"pinned", and the capture replaces the file and the hash: `build_data.py
archive` does both (archive.py). A page whose rows are the answer to a form
sent by POST has "form": true besides "archive_pending": its URL alone gives
the empty form, so `archive` never captures it and it stays pending (the
EPSM 71 « Où consulter ? » answers, one entry per territory).

A scan with no text layer has "scanned": true: the names of its
commune-checks.csv rows cannot be found on the page by the tests, so they
were checked once when transcribed, each against the INSEE code the scan
prints next to it (the Normandie and Bretagne arrêtés of 2019). A map
read by eye (names placed by their coloured sector) has it too, its note
saying « lu sur la carte ».

A recent sectorisation of the designated hospital or the ARS (under ten
years old) has "decisive": true: its commune-checks.csv rows alone move a
commune away from the sector of its reference, the ANAP map or the Psycom
guide, when it was published in a later year (commune_follow.follow_documents:
its "edition" is the date it was put online when later than the printed
one), the reference's sector staying shown in a "mismatch" issue. A commune tool
(commune_documents.read_commune_tools) takes the same flag, or the list of
the departments where its hospital is the designated one.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from paths import PDF_DIR, SOURCES_DIR


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """object_pairs_hook of json.loads refusing a key written twice in an object."""
    out = dict(pairs)
    if len(out) != len(pairs):
        seen = [k for k, _ in pairs]
        raise ValueError(f"key written twice: {sorted({k for k in seen if seen.count(k) > 1})}")
    return out


def read_source_file(path: Path) -> dict[str, dict]:
    """The entries of one data/sources/*.json file, in file order."""
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs)
    except ValueError as e:
        raise ValueError(f"{path}: {e}") from e


def read_sources(directory: Path = SOURCES_DIR) -> tuple[dict[str, dict], dict[str, Path]]:
    """
    The entries of every JSON file of `directory` (files sorted by name),
    and the file holding each key.

    A key in two files (or twice in one) raises ValueError: a dict would
    silently keep the last one, losing the first entry, its capture and the
    document of its rows.

    Returns
    -------
    tuple[dict[str, dict], dict[str, Path]]
        E.g. ``({"hdf-arrete": {"name": "arrêté ...", ...}, ...},
        {"hdf-arrete": Path(".../data/sources/multi.json"), ...})``.
    """
    entries: dict[str, dict] = {}
    files: dict[str, Path] = {}
    for path in sorted(directory.glob("*.json")):
        for key, entry in read_source_file(path).items():
            if key in files:
                raise ValueError(f"{key} is in both {files[key].name} and {path.name}")
            entries[key], files[key] = entry, path
    return entries, files


def dump_sources(entries: dict[str, dict]) -> str:
    """
    The text of a data/sources/*.json file.

    >>> print(dump_sources({"k": {"url": "https://x.fr/é", "keep_finess": True}}), end="")
    {
      "k": {
        "url": "https://x.fr/é",
        "keep_finess": true
      }
    }
    """
    return json.dumps(entries, indent=2, ensure_ascii=False) + "\n"


def update_source(key: str, change: Callable[[dict], dict], directory: Path = SOURCES_DIR) -> None:
    """
    Rewrite the entry `key` as `change(entry)` in the file of `directory`
    holding it, the other entries and their order untouched. The file is
    read again first, so entries added since the import are kept.
    """
    path = read_sources(directory)[1][key]
    entries = read_source_file(path)
    entries[key] = change(entries[key])
    path.write_text(dump_sources(entries), encoding="utf-8")


PDF_SOURCES: dict[str, dict[str, str | bool]] = read_sources()[0]


def source_path(key: str) -> Path:
    """
    Local path of a document of PDF_SOURCES.

    Parameters
    ----------
    key : str
        Key of PDF_SOURCES, e.g. "hdf-arrete".

    Returns
    -------
    Path
        Path in the git-ignored PDF directory (next to the Psycom guides).
    """
    return PDF_DIR / PDF_SOURCES[key]["file"]


def guide_entry(key: str) -> dict[str, str]:
    """
    The "guides" entry of the data file for a document of PDF_SOURCES: the
    fields the web app needs to cite it (the hash and the local file name
    only matter to the build).

    Parameters
    ----------
    key : str
        Key of PDF_SOURCES, e.g. "ghr-cmp".

    Returns
    -------
    dict[str, str]
        E.g. ``{"name": "annuaire des CMP ...", "title": "...", "edition":
        "février 2025", "url": "https://www.f2rsmpsy.fr/fichs/32486.pdf",
        "archive": "https://web.archive.org/web/20251226061000id_/https://..."}``,
        without "archive" while it is pending ("archive_pending").
    """
    return {k: PDF_SOURCES[key][k] for k in ("name", "title", "edition", "url", "archive") if k in PDF_SOURCES[key]}
