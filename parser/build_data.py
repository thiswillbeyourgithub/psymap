# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf", "fonttools", "click", "loguru"]
# ///
"""
Build the data files of the psymap web app from the Psycom guides
(Île-de-France), the Hauts-de-France documents (hdf_parser.py, Oise and
Aisne) and, for the other departments, the ANAP map (anap_parser.py).

Two files of the same format are written:

- web/data.jsonl: Île-de-France and Hauts-de-France, loaded by the app at
  startup (zone "Île-de-France");
- web/france.jsonl: the ANAP sectors and communes of the other metropolitan
  departments, with the CMPs of regional documents for some of them
  (add_cmps: F2RSM annuaire for the Nord, Pas-de-Calais and Somme, CH
  Guillaume Régnier leaflet for the Ille-et-Vilaine, CH Gérard Marchant
  leaflet for the Toulouse adult sectors; about 650 KB compressed), loaded
  only when the experimental zone "Toute la France" is chosen. Its communes follow
  those of data.jsonl (CommuneTable order), so the app simply appends them.

Commands::

    uv run parser/build_data.py serve             # build if needed, then serve web/
    uv run parser/build_data.py build             # parse sources -> web/data.jsonl, web/france.jsonl
    uv run parser/build_data.py download          # fetch the PDFs (Psycom, HdF, GHU)
    uv run parser/build_data.py fetch-communes    # refresh the local communes fallback
    uv run parser/build_data.py fetch-ban         # refresh the BAN extract (ban.py)
    uv run parser/build_data.py fetch-geocode     # geocode the new addresses of the last build (geocode.py)
    uv run parser/build_data.py check-sources     # every PDF still online (url and archive), same file
    uv run parser/build_data.py site-config       # print site-config.js (analytics)
    uv run parser/build_data.py generate --out D  # write site-config.js, changelog.json, llms.txt, md/ (and pages, see CSP) into D

The Markdown pages for AI assistants (llm_pages.py) are generated from
web/data.jsonl and web/france.jsonl: `serve` answers them from memory, deploy.sh writes them with
`generate --out` into a staging copy of web/, so neither they nor site-config.js are ever
files in web/. Same for changelog.json, the release notes of docs/changelog/
(changelog.py) shown in the "Nouveautés" window.

Content-Security-Policy: every page carries it in a <meta> (csp_policy).
The tracked pages allow no analytics server; with PSYMAP_UMAMI_URL set,
`serve` and `generate` give the pages with the umami origin added
(generated_files).

The data files (web/data.jsonl and web/france.jsonl, format in datafile.py)
are generated, never committed: they hold the phone numbers and addresses of
the guides. The ANAP extract they come from (data/anap-zones.csv) is
committed, see fetch_anap.py.

Environment variables (a flag is on when set to 1, true, yes or on):

PSYMAP_DOWNLOAD_PDFS
    `build` and `serve` download the missing PDFs from the hardcoded URLs
    of GUIDES and pdf_sources.PDF_SOURCES. Off by default: the build then stops and says which PDF is
    missing. The GHU Paris guide (also the source of the
    search aliases "al" of the Paris structures) is one of them.
PSYMAP_ALLOW_PDF_HASH_MISMATCH
    Accept PDFs whose SHA-256 differs from GUIDES or PDF_SOURCES, or an
    ANAP extract differing from anap_parser.ANAP_SOURCE (a new edition uploaded at
    the same URL), with a warning. Off by default: the parsers were written
    for the exact layout of each file, a new one must be checked by running
    the tests.
PSYMAP_ALLOW_LOCAL_COMMUNES
    The official commune list is fetched from geo.api.gouv.fr at each build.
    When that fails, use the last good copy, data/geo-api-communes.json
    (committed, refreshed by every successful fetch). Off by default, so a
    network problem is never silently papered over with an older list.

Analytics (optional, off unless both URL and website id are set): the pages
load `site-config.js`, which `serve` generates on the fly and deploy.sh
generates with the `generate` command (it is never a file in web/, so a
copy of web/ holds no analytics setting). web/common.js injectAnalytics then
adds the umami tracker tag.

PSYMAP_UMAMI_URL
    Full URL of the umami tracker script, e.g. https://u.example.org/script.js
PSYMAP_UMAMI_WEBSITE_ID
    Website id given by umami, e.g. 02fbf761-2e5a-43b7-999c-f6c078c39bd2
PSYMAP_UMAMI_DNT
    Whether the tracker respects the browser's Do Not Track setting
    (data-do-not-track). On by default; set to 0 (or false, no, off) to
    count those visits too.

Data, as read back by datafile.read_data (stored as JSON Lines), designed to
stay small because the whole file is loaded by the browser:

    {
      "generated": "2026-12-01",
      "guides": {"75": {"title": "Paris", "edition": "2021", "url": "..."},
                 # other sources, cited by "name" instead of "guide <title>
                 # <edition>" (see pdf_sources.PDF_SOURCES)
                 "hdf-arrete": {"name": "arrêté ARS ...", "title": ...,
                                "edition": "2023", "url": "..."},
                 # sources that are not PDFs: "link" replaces "<url>#page=N"
                 # ("{}" = the record's "page", here an INSEE code), "at"
                 # replaces "page N du PDF" in the link text
                 "anap": {"name": "carte ANAP ...", ..., "link":
                          "https://...?Code%20INSEE={}&...", "at":
                          "carte filtrée sur la commune {}"}},
    "cpoa": {"name": ..., "addr": ..., "phones": [...], "note": ..., "d": "75", "page": 157},
      "sectors": {
        "75G04": {
          "d": "75", "page": 135,            # physical PDF page of the block
          # optional "g": key of "guides" the record comes from, when it is
          # not the department's Psycom guide (Oise: "f2rsm-cmp" for the
          # sectors, "hdf-arrete" for the communes); the app reads the
          # source as g ?? d
          "att": "Rattaché au GHU ...",
          "own": true,                       # false: info from an intersector list
          # optional "w": website of the sector (websites.py), a list of
          # them for a sector shared by several établissements, "" when it
          # was searched and none was found
          "shared": [],                      # other codes of a shared block
          "st": [                            # structures, CMP first
            {"n": "CMP", "a": "39, rue de Varenne, 75007 Paris",
             "p": ["01 45 65 64 00"]},
            # optional keys, omitted when empty: "f" fax numbers, "e"
            # emails, "note" (opening hours, public...), "site" (site the
            # structure belongs to, whose address it shares), "al" other
            # names from the GHU Paris guide (["CMP Amsterdam"], see
            # ghu_parser.py), Paris sectors only
            # "w" website of the structure (websites.py)
            # "ll" [lat, lon] from the address, when the BAN geocoder
            # placed it precisely in the right department (geocode.py)
            # "k" group number shared by the copies of a structure printed
            # several times, in sectors and units alike (the CPOA of every
            # guide), which the app shows once (see identity.py)
            {"n": "CMP Javel", "site": "CMP Centre Eugène Millon",
             "a": "3-5, rue Eugène Millon, 75015 Paris",
             "p": ["01 45 65 61 11"], "f": ["01 45 65 61 10"]}
          ]
        }
      },
      "units": [                             # see unit_parser.py
        # intersector ("inter"), non-sectorized ("nonsect") and emergency
        # ("urg") units of the zone pages, deduplicated per guide
        {"d": "95", "page": 55, "cat": "inter",
         "st": [{"n": "CMP - HÔPITAL NOVO SITE DE PONTOISE", ...}],
                                             # one structure, same keys as
                                             # in sectors (a list so the app
                                             # reads both the same way)
         # optional keys, omitted when empty: "sub" sub-category as printed
         # ("Offre de soins"), "age" ("a" adults, "c" children, "y" 12-25
         # ans), "s" keys of the sectors served (from the "Secteurs ..."
         # tags), "z" keys of the sectors of the zone de proximité the unit
         # is listed in
         "s": ["95G01", "95G02"], "z": ["95G01", "95G02"]}
      ],
      "communes": [
        {"d": "93", "name": "Saint-Denis", "insee": "93066", "cp": ["93200"],
         "alias": ["Pierrefitte-sur-Seine"], # other names typed by users
         "streets": true,                    # a street index exists
         "parts": [{"label": "Saint-Denis (sud)", "part": "sud",
                    "a": "93G03", "c": "93I01", "page": 219}]},
        # Oise: the adult and child sectors are on different pages of the
        # arrêté, "pc" is the page of the child one
        {"d": "60", "g": "hdf-arrete", "name": "Beauvais", ...,
         "parts": [{"label": "Beauvais", "part": "", "a": "60G01",
                    "c": "60I01", "page": 38, "pc": 117}]}
      ],
      "streets": [
        # [label, commune index, qualifier, ranges, adult, child, index page]
        ["Abbé Groult rue", 14, "1-49", [[1, 1, 49]], "75G16", "75I07", 247]
      ],
      "voies": [                             # see ban.py
        # streets absent from the street indexes (BAN name, commune index,
        # BAN street id), with the nearest index rows of each sector pair
        # ([street row, distance in metres]): approximate sectors
        ["Allée Yvette Guilbert", 16, "75117_9987", [[983, 81]]]
      ],
      "issues": [                            # see issues.py
        # discrepancies found at build time, shown on the cards of their
        # communes (or of their sectors when they have no commune) and on
        # the status page; "src" items are [key of "guides", page, what]
        {"kind": "overlap", "d": "31", "insee": ["31555"],
         "codes": ["31G04", "31G08"], "text": "Le quartier « Guilheméry » ...",
         "src": [["chgm-cmp", 2, "Quartiers des CMP"]]}
      ],
      "coverage": {                          # see coverage.py
        # reliability tier of each department of the file
        "92": {"name": "Hauts-de-Seine", "tier": "fragile", "why": "...",
               "src": ["92"], "communes": 36, "missing": [],
               "sectors": 23, "cmp": 23}
      },
      "tiers": {"ok": ["Vérifié", "Source officielle récente ..."], ...},
      "kinds": {"overlap": "Quartier attribué à plusieurs secteurs", ...}
    }

Streets are arrays rather than objects because there are about 7000 of them
(mostly Paris) and repeating the keys would double the file size.
`ranges` is the parsed qualifier (see communes.parse_qualifier): a list of
`[parity, first, last]` (parity 1 odd, 0 even, null both; last null for the
end of the street), `[]` for a whole street, `null` when it could not be
parsed.
"""

from __future__ import annotations

import datetime as dt
import functools
import gzip
import hashlib
import http.client
import http.server
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import click
from loguru import logger

# Single source of truth of the app version. It is shown in the top bar of
# both pages through site-config.js (window.PSYMAP_CONFIG.version, see
# site_config_js), so bumping it only needs a restart of `serve` or a deploy,
# not a rebuild of web/data.jsonl. "bump" means +0.1.0.
__version__ = "0.548.0"

# The parser modules live next to this script. Added explicitly so that the
# script also works when run with `python -I` (isolated mode drops the
# script directory from sys.path).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from datafile import merge_data, read_data, write_data  # noqa: E402
from downloads import BROWSER_UA  # noqa: E402
from street_tables import STREET_SOURCES, add_street_table, read_table  # noqa: E402
from anap_parser import ANAP_SOURCE, SOURCE_KEYS, add_anap, read_moves, read_restored, read_rows, renumber_rows  # noqa: E402
from departments import DEPT_NAMES, sector_dept  # noqa: E402
from llm_pages import render_pages  # noqa: E402
from changelog import load_changelog  # noqa: E402
from communes import match_commune, normalize_name, parse_qualifier, split_part  # noqa: E402
from index_parser import IndexRow, parse_index  # noqa: E402
from pdf_fonts import open_pdf  # noqa: E402
from pdf_layout import footer_page_offset  # noqa: E402
from sector_parser import SectorInfo, Structure, codes_overlap, parse_sector, scan_headings  # noqa: E402
from unit_parser import Unit, parse_units  # noqa: E402
from identity import assign_identities  # noqa: E402
from ghu_parser import ghu_guide_path, match_aliases, parse_ghu_guide  # noqa: E402
from hdf_parser import ARRETE_INSEE, ARRETE_OBSOLETE, CMP_ONLY_DEPTS, HDF_DEPTS, ArreteRow, Cmp, cmp_structures, parse_annuaire, parse_arrete  # noqa: E402
from pdf_sources import PDF_SOURCES, guide_entry, source_path  # noqa: E402
from archive import archive_pending, watch  # noqa: E402
from regnier_parser import DEPT as REGNIER_DEPT, parse_regnier  # noqa: E402
from dom_tables import TABLES as DOM_TABLES, add_dom  # noqa: E402
from marchant_parser import DEPT as MARCHANT_DEPT, TOULOUSE_INSEE, parse_marchant  # noqa: E402
from finess_parser import FINESS_SOURCE, read_finess, same_structure  # noqa: E402
from finess_parser import attach as attach_finess  # noqa: E402
from transcribed_cmps import read_transcribed_cmps  # noqa: E402
from websites import add_websites, read_websites, website_counts  # noqa: E402
from geocode import accept, add_positions, geocode, geocoded_addresses, read_positions, read_towns, write_positions  # noqa: E402
from commune_checks import COMMUNE_TOOLS, arrete_doc, cross_check, fill_absent, read_check_rows, renumber_issues, tool_doc, transcribed_docs  # noqa: E402
from coverage import TIERS, dept_coverage  # noqa: E402
from ban import BAN_CSV_URL, BAN_SOURCE, STREET_COMMUNES, approx_voies, read_ban_csv, read_extract, write_extract  # noqa: E402
from issues import KINDS, anap_mismatches, area_overlaps, cmp_gaps, finess_unlisted  # noqa: E402
# Module globals of build_data, so the tests can monkeypatch them here.
from paths import ANAP_FILE, ANAP_MOVES_FILE, ANAP_RESTORED_FILE, ARCHIVE_LOG_FILE, BAN_FILE, CHANGELOG_DIR, COMMUNES_FILE, FINESS_FILE, FRANCE_FILE, GEOCODE_FILE, OUT_FILE, PDF_DIR, ROOT, SOURCES_DIR, WEB_DIR, WEBSITES_FILE  # noqa: E402
# Served next to the pages (see site_config_js), never written to WEB_DIR.
SITE_CONFIG_NAME = "site-config.js"
CHANGELOG_NAME = "changelog.json"

# Accepted values of the umami variables (same rules as the author's other
# projects). The value ends up inside a <script> tag of every page, so
# anything outside these plain URL / id characters is refused rather than
# escaped: a typo then fails loudly at startup instead of shipping a broken tag.
UMAMI_URL_RE = re.compile(r"^https?://[a-z0-9._\-]+(:\d+)?(/[a-zA-Z0-9._~\-/]*)?$", re.IGNORECASE)
UMAMI_ID_RE = re.compile(r"^[a-zA-Z0-9\-]{1,64}$")

# Content-Security-Policy (see csp_policy): the pages holding the <meta>,
# relative to WEB_DIR, and the origin of the address search, also written
# in web/app.js (GEOCODER, checked by tests/test_pwa.py).
CSP_PAGES = ("index.html", "print.html", "status/index.html")
CSP_META_RE = re.compile(r'(<meta http-equiv="Content-Security-Policy" content=")([^"]*)(">)')
GEOCODER_ORIGIN = "https://data.geopf.fr"

# Psycom "Guide santé mentale" of each Île-de-France department.
# Listed on https://www.psycom.org/sorienter/les-guides-sante-mentale/
# "archive" is a Wayback Machine copy of the same file (same SHA-256, checked
# by the `check-sources` command), linked next to every source link so a
# result can still be checked if the publisher removes or replaces the PDF.
# The "id_" form serves the raw PDF, without the Wayback banner frame, so
# "#page=N" works on it like on the original.
# The 95 guide used to be at .../PSYCOM-GS95-WEB.pdf, which now redirects
# (301) to the same file under the name below.
# sha256 is the hash of the PDF the parsers were written and tested against:
# the parsers rely on the exact layout of each edition (see parser/*.py), so
# a different file (new edition uploaded at the same URL) is refused unless
# PSYMAP_ALLOW_PDF_HASH_MISMATCH is set, and then the tests tell what broke.
GUIDES: dict[str, dict[str, str]] = {
    "75": {
        "title": "Paris",
        "edition": "2021",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/Guide-75-PSYCOM_2021_WEB.pdf",
        "archive": "https://web.archive.org/web/20240831043950id_/https://www.psycom.org/wp-content/uploads/2024/04/Guide-75-PSYCOM_2021_WEB.pdf",
        "sha256": "5476a6714b61c1a2aa8dfacef9dc02358dc1f510f6b4734e677f56475680653b",
    },
    "77": {
        "title": "Seine-et-Marne",
        "edition": "2025",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide77_2025_WEB2.pdf",
        "archive": "https://web.archive.org/web/20261214113143id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide77_2025_WEB2.pdf",
        "sha256": "b57b3d64583f05c2c60b605fd5f1f3d2da56150130863c8edba6d1e82af9250b",
    },
    "78": {
        "title": "Yvelines",
        "edition": "2026",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide78_2026_WEB.pdf",
        "archive": "https://web.archive.org/web/20261214113216id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide78_2026_WEB.pdf",
        "sha256": "ad288a7ace7c7bd10e12996dfc3cf7c41c4fdf2a506b0e507551c7ba9119e770",
    },
    "91": {
        "title": "Essonne",
        "edition": "2026",
        "url": "https://www.psycom.org/wp-content/uploads/2026/10/PSYCOM_Guide91_WEB.pdf",
        "archive": "https://web.archive.org/web/20261214113230id_/https://www.psycom.org/wp-content/uploads/2026/10/PSYCOM_Guide91_WEB.pdf",
        "sha256": "71bcecdaeb44a39adffb1ca107e4c8fac1beb21e1c05a7fd4b0fa62b76eb77b3",
    },
    "92": {
        "title": "Hauts-de-Seine",
        "edition": "2018",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS92_2018_web.pdf",
        "archive": "https://web.archive.org/web/20261214113056id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS92_2018_web.pdf",
        "sha256": "35d21645b1cc546385f95d81af4bfce9641388016136d7d339c10d2b2be3e19b",
    },
    "93": {
        "title": "Seine-Saint-Denis",
        "edition": "2022",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide93_2022_WEB.pdf",
        "archive": "https://web.archive.org/web/20240830170044id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide93_2022_WEB.pdf",
        "sha256": "e6fdd1d7ab99e76c0a282297c322c8500da1550aa57e0a244919c9afbefa8dc5",
    },
    "94": {
        "title": "Val-de-Marne",
        "edition": "2018",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS94_2018_WEB.pdf",
        "archive": "https://web.archive.org/web/20240925211511id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS94_2018_WEB.pdf",
        "sha256": "a2678e38169e36e8f1a809ca92af2b3e899f0cadbb69f67618ffb237ae6ed7b4",
    },
    "95": {
        "title": "Val-d'Oise",
        "edition": "2025",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide95_WEB.pdf",
        "archive": "https://web.archive.org/web/20261214113132id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide95_WEB.pdf",
        "sha256": "49d0087190b620192c83514cda6034c13cca9476c4c3baa2dba000412ba81391",
    },
}

# Regional psychiatric emergency service, shown by the web app whenever an
# address or a sector cannot be found ("call the CPOA"). It is not a sector,
# so the sector parser never sees it; every guide prints the same block
# (e.g. Paris guide p. 157 of the PDF, 95 guide p. 49), the Paris one is used
# as the source. tests/test_pdf_consistency.py checks that this page still
# carries these phone numbers, so a new edition of the guide that changes them
# fails the tests instead of silently showing stale numbers.
CPOA: dict = {
    "name": "Centre psychiatrique d'orientation et d'accueil (CPOA)",
    "addr": "Hôpital Sainte-Anne, 1, rue Cabanis, 75014 Paris",
    "phones": ["01 45 65 81 09", "01 45 65 81 10"],
    "note": "Urgences psychiatriques régionales, à partir de 16 ans, 24 heures sur 24, 7 jours sur 7.",
    "d": "75",
    "page": 157,
}

# Communes printed in a guide that have since merged into another commune.
# They are kept as a part of the new commune (their sectors did not change).
# - Pierrefitte-sur-Seine merged into Saint-Denis on 2025-01-01 (its postcode
#   93380 is now listed under Saint-Denis by geo.api).
# - Gouzangrez no longer exists in geo.api and its postcode 95450 is now
#   listed under Commeny, which is in the same sectors (95G12 / 95I02).
MERGED_COMMUNES: dict[str, dict[str, str]] = {
    "93": {"pierrefitte sur seine": "Saint-Denis"},
    "95": {"gouzangrez": "Commeny"},
}


def guide_path(dept: str) -> Path:
    """
    Local path of the PDF of a department guide.

    Parameters
    ----------
    dept : str
        Department number.

    Returns
    -------
    Path
        Path in the data directory, named like the remote file.
    """
    return PDF_DIR / GUIDES[dept]["url"].rsplit("/", 1)[1]


@click.group()
def cli() -> None:
    """Build the psymap data from the Psycom mental health guides."""


def env_flag(name: str) -> bool:
    """
    Whether an environment variable is set to a true value.

    Parameters
    ----------
    name : str
        Variable name, e.g. "PSYMAP_DOWNLOAD_PDFS".

    Returns
    -------
    bool
        True for "1", "true", "yes", "on" (any case), False when unset or
        anything else, so that `VAR=0` really means off.
    """
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def umami_config() -> dict[str, str] | None:
    """
    The validated PSYMAP_UMAMI_* variables, or None when analytics is off.

    Returns
    -------
    dict[str, str] | None
        {"url": ..., "websiteId": ..., "dnt": "true" or "false"} when both
        URL and id are set, None when both are unset.

    Raises
    ------
    click.ClickException
        When only one of URL and id is set (half a setup is a mistake, not
        a way to disable analytics), or a value is malformed.
    """
    url = os.environ.get("PSYMAP_UMAMI_URL", "").strip()
    website_id = os.environ.get("PSYMAP_UMAMI_WEBSITE_ID", "").strip()
    dnt = os.environ.get("PSYMAP_UMAMI_DNT", "").strip().lower()
    if bool(url) != bool(website_id):
        raise click.ClickException("set both PSYMAP_UMAMI_URL and PSYMAP_UMAMI_WEBSITE_ID, or neither")
    if not url:
        return None
    if not UMAMI_URL_RE.match(url):
        raise click.ClickException(f"PSYMAP_UMAMI_URL is not a plain http(s) URL: {url!r}")
    if not UMAMI_ID_RE.match(website_id):
        raise click.ClickException(f"PSYMAP_UMAMI_WEBSITE_ID is not a umami id: {website_id!r}")
    # Same spellings as env_flag, but unset means on here: respecting
    # Do Not Track is the polite default, ignoring it must be asked.
    if dnt in {"", "1", "true", "yes", "on"}:
        dnt = "true"
    elif dnt in {"0", "false", "no", "off"}:
        dnt = "false"
    else:
        raise click.ClickException(f"PSYMAP_UMAMI_DNT must be true or false, not {dnt!r}")
    # The tag attribute data-do-not-track takes the strings "true" or "false".
    return {"url": url, "websiteId": website_id, "dnt": dnt}


def site_config_js() -> str:
    """
    Content of site-config.js: app version and PSYMAP_UMAMI_* variables.

    Returns
    -------
    str
        A script that sets `window.PSYMAP_CONFIG`, read by web/common.js
        (showVersion and injectAnalytics). For example, with the three
        variables set::

            window.PSYMAP_CONFIG = {"version": "0.2.0",
                                    "umami": {"url": "https://u.example.org/script.js",
                                    "websiteId": "02fbf761-...", "dnt": "false"}};

        and `window.PSYMAP_CONFIG = {"version": "0.2.0"};` (no analytics)
        when both URL and id are unset. The version lives here rather than
        in data.jsonl so that a bump does not need a data rebuild.

    Raises
    ------
    click.ClickException
        From umami_config, for a malformed or half analytics setup.
    """
    config: dict = {"version": __version__}
    umami = umami_config()
    if umami:
        config["umami"] = umami
    return f"// Generated by parser/build_data.py (__version__, PSYMAP_UMAMI_* variables), do not edit.\nwindow.PSYMAP_CONFIG = {json.dumps(config)};\n"


def csp_policy(analytics_origin: str = "") -> str:
    """
    The Content-Security-Policy of the pages, as written in their <meta>.

    Parameters
    ----------
    analytics_origin : str
        Origin of the umami server ("https://u.example.org"), allowed to
        serve the tracker script and receive its beacons; "" without
        analytics.

    Returns
    -------
    str
        For example, with no analytics::

            default-src 'self'; script-src 'self'; connect-src 'self' https://data.geopf.fr; ...

        The tracked pages hold csp_policy("") (tests/test_pwa.py checks it);
        `serve` and `generate` rewrite it with the umami origin when
        analytics is on (see generated_files). Scripts are all files of
        the site: no inline script, no eval. Styles allow 'unsafe-inline'
        and fonts and images data: URLs only for the ?debug=1 console
        (eruda injects <style> tags and a data: icon font); the app itself
        sets no inline style. frame-ancestors is ignored in a <meta>: it
        belongs to the server headers (docker/Caddyfile).
    """
    extra = f" {analytics_origin}" if analytics_origin else ""
    return "; ".join(
        [
            "default-src 'self'",
            f"script-src 'self'{extra}",
            # The address search (web/app.js GEOCODER), then umami's beacons.
            f"connect-src 'self' {GEOCODER_ORIGIN}{extra}",
            "img-src 'self' data:",
            "style-src 'self' 'unsafe-inline'",
            "font-src 'self' data:",
            "object-src 'none'",
            "base-uri 'self'",
            # The search form never submits (app.js cancels it).
            "form-action 'none'",
        ]
    )


def analytics_origin() -> str:
    """
    Origin of the umami server from PSYMAP_UMAMI_URL, "" when analytics is off.

    Returns
    -------
    str
        "https://u.example.org" for "https://u.example.org/script.js".
    """
    umami = umami_config()
    if not umami:
        return ""
    parts = urllib.parse.urlsplit(umami["url"])
    return f"{parts.scheme}://{parts.netloc}"


def page_with_csp(html: str, policy: str) -> str:
    """
    A page with its Content-Security-Policy <meta> set to `policy`.

    Parameters
    ----------
    html : str
        Content of one of CSP_PAGES.
    policy : str
        From csp_policy.

    Returns
    -------
    str
        The same page, only the content of the CSP meta changed.

    Raises
    ------
    click.ClickException
        When the page has no CSP meta, or more than one.
    """
    new, count = CSP_META_RE.subn(lambda m: m.group(1) + policy + m.group(3), html)
    if count != 1:
        raise click.ClickException(f"expected one Content-Security-Policy meta, found {count}")
    return new


def sha256(path: Path) -> str:
    """Hex SHA-256 of a file, read by chunks (the PDFs weigh up to 7 MB)."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_bytes(*, url: str, attempts: int = 3) -> bytes:
    """
    Download a whole file into memory, retrying when the server cuts the
    response short.

    The GHU Paris server sometimes stops after ~4 MB of its 4.3 MB guide
    (http.client.IncompleteRead): each attempt reads the whole body, so the
    callers never see a truncated file (fetch_pdf writes only a complete
    body, check-sources hashes only a complete body). The Wayback Machine
    sometimes ends a body early without any error: a body shorter than its
    Content-Length counts as cut too. It also answers 429 when asked for
    several files in a row, hence the growing pause between attempts (2 s,
    then 4 s, ...). Some of its captures come gzip-encoded even unasked
    (Content-Encoding: gzip, which urllib keeps as is): the body is
    decompressed, so a local copy and its sha256 are the page itself.

    Parameters
    ----------
    url : str
        Address of the file.
    attempts : int
        Number of tries before giving up.

    Returns
    -------
    bytes
        The body.

    Raises
    ------
    OSError
        The last network error (http.client.IncompleteRead is one) when
        every attempt failed.
    """
    logger.info(f"downloading {url}")
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read()
                expected = resp.headers.get("Content-Length")
                encoding = resp.headers.get("Content-Encoding")
            if expected is not None and len(body) != int(expected):
                raise http.client.IncompleteRead(partial=body, expected=int(expected) - len(body))
            return gzip.decompress(body) if encoding == "gzip" else body
        except (OSError, http.client.HTTPException) as e:
            logger.warning(f"{url}: attempt {attempt}/{attempts} failed ({e!r})")
            if attempt == attempts:
                raise OSError(f"{url}: download failed: {e!r}") from e
            time.sleep(2 * attempt)
    raise AssertionError("unreachable: the last attempt returns or raises")


def fetch_pdf(*, url: str, path: Path, attempts: int = 3) -> None:
    """
    Download a PDF to a file (see fetch_bytes for the retries).

    Parameters
    ----------
    url : str
        Address of the PDF.
    path : Path
        Where to write it.
    attempts : int
        Number of tries before giving up.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fetch_bytes(url=url, attempts=attempts))


def check_pdf(*, path: Path, expected: str, label: str) -> None:
    """
    Check the SHA-256 of a downloaded PDF.

    Parameters
    ----------
    path : Path
        The PDF.
    expected : str
        Hex SHA-256 of the file the parsers were written against.
    label : str
        What the PDF is, for the messages ("75", "hdf-arrete").

    Raises
    ------
    click.ClickException
        On a mismatch, unless PSYMAP_ALLOW_PDF_HASH_MISMATCH is set (then
        only a warning is logged).
    """
    got = sha256(path)
    if got == expected:
        return
    msg = f"{label}: {path.name} has SHA-256 {got}, expected {expected} (new edition?)"
    if env_flag("PSYMAP_ALLOW_PDF_HASH_MISMATCH"):
        logger.warning(msg + ": used anyway (PSYMAP_ALLOW_PDF_HASH_MISMATCH), run the tests")
        return
    raise click.ClickException(msg + ". Set PSYMAP_ALLOW_PDF_HASH_MISMATCH=1 to use it anyway.")


def add_aliases(sectors: dict[str, dict], pdf: Path) -> int:
    """
    Add the GHU Paris names of the Paris structures as "al" (see
    ghu_parser.match_aliases for the matching rules).

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries of the data file, changed in place.
    pdf : Path
        The GHU Paris guide.

    Returns
    -------
    int
        Number of structures that got aliases.
    """
    aliases = match_aliases(parse_ghu_guide(pdf), sectors)
    for (code, i), names in aliases.items():
        sectors[code]["st"][i]["al"] = names
    return len(aliases)


def required_pdfs() -> dict[str, tuple[Path, dict[str, str]]]:
    """
    Every PDF the build cannot do without: the Psycom guides, then the
    regional documents (pdf_sources.PDF_SOURCES).

    Both tables share the "url" and "sha256" keys, so one download and check
    path serves them all (ensure_pdfs, `download`). The GHU Paris guide,
    source of the search aliases, is the "ghu-paris-guide-2024" entry.

    Returns
    -------
    dict[str, tuple[Path, dict[str, str]]]
        {label: (local path, entry with "url" and "sha256")}, e.g.
        ``{"75": (Path(".../Guide-75-PSYCOM_2021_WEB.pdf"), GUIDES["75"]),
        "hdf-arrete": (Path(".../raa-hdf-2024-110.pdf"), PDF_SOURCES["hdf-arrete"])}``.
    """
    out = {dept: (guide_path(dept), meta) for dept, meta in GUIDES.items()}
    out.update({key: (source_path(key), meta) for key, meta in PDF_SOURCES.items()})
    return out


def get_pdf(*, label: str, path: Path, meta: dict[str, str], force: bool = False) -> None:
    """
    Download a PDF unless it is already there (or `force`), then check it.

    Parameters
    ----------
    label : str
        What the PDF is, for the messages ("75", "hdf-arrete").
    path : Path
        Local path.
    meta : dict[str, str]
        Entry with the "url" and the expected "sha256".
    force : bool
        Download even when the file exists.
    """
    if path.exists() and not force:
        logger.info(f"{label}: {path.name} already there")
    elif meta.get("archive_pending"):
        logger.warning(f"{label}: {path.name} missing, and its live page cannot give the pinned file back "
                       "(pdf_sources archive_pending): kept without its copy until the Wayback capture is pinned")
        return
    else:
        fetch_pdf(url=meta[pinned_copy(meta)], path=path)
    check_pdf(path=path, expected=meta["sha256"], label=label)


def pinned_copy(meta: dict[str, str]) -> str:
    """
    Which copy of a source holds the pinned file: "url", or "archive" for a
    web page (pdf_sources.PDF_SOURCES "pinned"), whose live copy changes at
    every load (cookies banner, tokens) while its Wayback capture does not.

    Examples
    --------
    >>> pinned_copy({"url": "u"}), pinned_copy({"url": "u", "pinned": "archive"})
    ('url', 'archive')
    """
    return meta.get("pinned", "url")


def ensure_pdfs() -> None:
    """
    Make sure every required PDF (see required_pdfs) is present and is the
    expected file.

    Missing PDFs are downloaded when PSYMAP_DOWNLOAD_PDFS is set, else the
    build stops with the list of missing files (all of them at once, so one
    `download` fixes everything).
    """
    pdfs = required_pdfs()
    missing = [label for label, (path, meta) in pdfs.items() if not path.exists() and not meta.get("archive_pending")]
    if missing and not env_flag("PSYMAP_DOWNLOAD_PDFS"):
        raise click.ClickException(
            f"missing PDFs for {', '.join(missing)} in {PDF_DIR}: run the `download` command "
            "or set PSYMAP_DOWNLOAD_PDFS=1"
        )
    for label, (path, meta) in pdfs.items():
        get_pdf(label=label, path=path, meta=meta)


# Communes whose sectors are given per municipal arrondissement: Paris,
# Marseille, Lyon. The app lists their arrondissements instead.
SPLIT_COMMUNES = {"75056", "13055", "69123"}


def fetch_official_communes() -> dict[str, list[dict]]:
    """
    Official communes of the metropolitan departments from geo.api.gouv.fr.

    Île-de-France (GUIDES) comes first, then the Hauts-de-France departments
    (HDF_DEPTS), then the others (DEPT_NAMES order): the build numbers the
    communes in this order (CommuneTable), so the communes of data.jsonl are
    a prefix of the list and france.jsonl only appends to it (streets refer
    to their commune by index).

    Two requests (all communes, all municipal arrondissements) rather than
    one per department: about 3 MB in total either way, but 2 round trips
    instead of 96.

    Returns
    -------
    dict[str, list[dict]]
        {dept: [{"nom", "code", "codesPostaux"}, ...]} in the API order;
        for Paris, Marseille and Lyon, their arrondissements instead of the
        commune itself (the sectors are given per arrondissement).
    """
    base = "https://geo.api.gouv.fr/communes?fields=nom,code,codesPostaux,codeDepartement"
    with urllib.request.urlopen(base, timeout=60) as resp:
        communes = json.load(resp)
    with urllib.request.urlopen(f"{base}&type=arrondissement-municipal", timeout=60) as resp:
        arrondissements = json.load(resp)
    out: dict[str, list[dict]] = {d: [] for d in [*GUIDES, *HDF_DEPTS, *DEPT_NAMES]}
    for c in communes:
        dept = c.pop("codeDepartement")
        # Overseas departments not in dom_tables.py are not covered: not in DEPT_NAMES.
        if dept not in out:
            continue
        if c["code"] in SPLIT_COMMUNES:
            continue
        out[dept].append(c)
    for a in arrondissements:
        out[a.pop("codeDepartement")].append(a)
    logger.info(f"{sum(map(len, out.values()))} communes in {len(out)} departments")
    return out


def save_communes(official: dict[str, list[dict]]) -> None:
    """Write the local communes fallback (data/geo-api-communes.json)."""
    COMMUNES_FILE.parent.mkdir(parents=True, exist_ok=True)
    # One commune per line: compact (about 35000 communes) yet readable in
    # `git diff` when geo.api changes a commune.
    lines = []
    for i, (dept, communes) in enumerate(official.items()):
        body = ",\n".join(json.dumps(c, ensure_ascii=False) for c in communes)
        sep = "," if i < len(official) - 1 else ""
        lines.append(f"{json.dumps(dept)}: [\n{body}\n]{sep}")
    COMMUNES_FILE.write_text("{\n" + "\n".join(lines) + "\n}\n", encoding="utf-8")
    logger.info(f"wrote {COMMUNES_FILE}")


def load_communes() -> dict[str, list[dict]]:
    """
    Official communes for the build: online first, local copy as fallback.

    A successful fetch also refreshes the local copy, so the fallback is the
    last list that worked (a change shows up in `git diff`). When the fetch
    fails, the local copy is used only if PSYMAP_ALLOW_LOCAL_COMMUNES is set.
    """
    try:
        official = fetch_official_communes()
    except OSError as e:  # urllib errors (URLError, timeouts) are OSErrors
        if not env_flag("PSYMAP_ALLOW_LOCAL_COMMUNES") or not COMMUNES_FILE.exists():
            raise click.ClickException(
                f"cannot fetch the communes from geo.api.gouv.fr ({e}). Set PSYMAP_ALLOW_LOCAL_COMMUNES=1 "
                f"to use the local copy {COMMUNES_FILE.relative_to(ROOT)}."
            ) from e
        logger.warning(f"geo.api.gouv.fr unreachable ({e}): using {COMMUNES_FILE} (PSYMAP_ALLOW_LOCAL_COMMUNES)")
        return json.loads(COMMUNES_FILE.read_text(encoding="utf-8"))
    save_communes(official)
    return official


@cli.command()
@click.option("--force", is_flag=True, help="Download again even if the file exists.")
def download(force: bool) -> None:
    """Download the required PDFs (Psycom guides, GHU Paris guide, regional documents) into data/psycom-guides-sante-mentale."""
    for label, (path, meta) in required_pdfs().items():
        get_pdf(label=label, path=path, meta=meta, force=force)


def source_status(*, meta: dict[str, str], path: Path, fetch=fetch_bytes) -> dict[str, str]:
    """
    Whether the online copies of a source still serve the pinned file.

    The pinned file is the one of "sha256", the parsers were written against
    it. Three copies are compared with it: the local one (data/, kept in
    case the publisher removes the PDF), the publisher's "url" and the
    Wayback Machine "archive". Each comes out as one word, e.g.
    ``{"local": "ok", "url": "ok", "archive": "different (b04efdad...)"}``:

    - "ok": same SHA-256;
    - "different (<first hash chars>)": another file (new edition, or a
      truncated copy, as the GHU guide snapshot);
    - "unreachable (<error>)": network or HTTP error (a 404 means the
      publisher moved or removed it: update "url", the archive still works);
    - "missing": no local copy (run `download`), or no "archive" entry.

    For a web page pinned to its archive (pinned_copy), the live "url" is
    only checked to answer: "ok" when reachable.

    Parameters
    ----------
    meta : dict[str, str]
        Source entry with "url", "sha256" and possibly "archive".
    path : Path
        Local copy.
    fetch : callable
        fetch_bytes, replaced by a fake in the tests (no network).

    Returns
    -------
    dict[str, str]
        {"local": ..., "url": ..., "archive": ...}.
    """
    def verdict(digest: str) -> str:
        return "ok" if digest == meta["sha256"] else f"different ({digest[:8]}...)"

    out = {"local": verdict(sha256(path)) if path.exists() else "missing"}
    for key in ("url", "archive"):
        if not meta.get(key):
            out[key] = "missing"
            continue
        try:
            body = fetch(url=meta[key])
            live_page = key == "url" and pinned_copy(meta) == "archive"
            out[key] = "ok" if live_page else verdict(hashlib.sha256(body).hexdigest())
        except OSError as e:
            out[key] = f"unreachable ({e})"
    return out


@cli.command("check-sources")
def check_sources() -> None:
    """Check that every source PDF is still online, at its URL and in the Wayback Machine, and is the pinned file."""
    bad = 0
    for label, (path, meta) in required_pdfs().items():
        status = source_status(meta=meta, path=path)
        line = ", ".join(f"{k} {v}" for k, v in status.items())
        if all(v == "ok" for v in status.values()):
            logger.info(f"{label}: {line}")
        else:
            bad += 1
            logger.warning(f"{label}: {line}")
    if bad:
        raise click.ClickException(f"{bad} source(s) with a problem, see the warnings above")


@cli.command("archive")
@click.option("--hours", default=12.0, show_default=True, help="Stop after this many hours.")
@click.option("--pause", default=900, show_default=True, help="Seconds between two rounds over the pending pages.")
@click.option("--watch", "watched", nargs=2, multiple=True, metavar="KEY URL",
              help="Add a page to capture that is no PDF_SOURCES entry, then run.")
def archive(hours: float, pause: int, watched: tuple[tuple[str, str], ...]) -> None:
    """Take the Wayback captures of the archive_pending web pages and pin them (see archive.py)."""
    for key, url in watched:
        watch(ARCHIVE_LOG_FILE, key, url)
    pinned = archive_pending(
        sources=PDF_SOURCES, sources_dir=SOURCES_DIR, log=ARCHIVE_LOG_FILE,
        local_path=source_path, hours=hours, pause=pause,
    )
    if pinned:
        logger.info(f"{pinned} page(s) pinned in data/sources/: build, run the tests, commit")


@cli.command("fetch-communes")
def fetch_communes() -> None:
    """Refresh the local communes fallback from geo.api.gouv.fr."""
    save_communes(fetch_official_communes())


@cli.command("fetch-ban")
def fetch_ban() -> None:
    """Refresh data/ban-voies.csv from the Base Adresse Nationale (see ban.py)."""
    # The department files (6 to 8 MB each) are only needed to write the
    # extract: kept in a temporary folder, never in the repository.
    with tempfile.TemporaryDirectory() as tmp:
        voies = []
        for dept in sorted({insee[:2] for insee in STREET_COMMUNES}):
            path = Path(tmp) / f"adresses-{dept}.csv.gz"
            path.write_bytes(fetch_bytes(url=BAN_CSV_URL.format(dept=dept)))
            voies += read_ban_csv(path=path, insee=STREET_COMMUNES)
    voies.sort(key=lambda v: v.id)
    write_extract(voies=voies, path=BAN_FILE)
    logger.info(
        f"wrote {BAN_FILE} ({len(voies)} streets, {sum(len(v.points) for v in voies)} house numbers), "
        f"SHA-256 {sha256(BAN_FILE)}: review the diff, then update ban.BAN_SOURCE (name, edition, sha256)"
    )


@cli.command("fetch-geocode")
@click.option("--all", "everything", is_flag=True, help="Send every address again (after a change of geocode.query_text).")
def fetch_geocode(everything: bool) -> None:
    """Geocode the addresses of the last build missing from data/geocoded-addresses.csv (see geocode.py)."""
    if not OUT_FILE.exists():
        raise click.ClickException(f"{OUT_FILE} missing: run `build` first")
    data = read_data(OUT_FILE)
    if FRANCE_FILE.exists():
        data = merge_data(data, read_data(FRANCE_FILE))
    known = read_positions()
    wanted = {key for key, _ in geocoded_addresses(data, read_towns())}
    # Addresses no longer printed are dropped, so the extract follows the data.
    known = {k: p for k, p in known.items() if k in wanted}
    todo = sorted(k for k in wanted if everything or k not in known)
    logger.info(f"{len(wanted)} addresses, {len(todo)} to geocode")
    for p in geocode(todo):
        known[(p.d, p.a)] = p
    write_positions(known.values())
    placed = sum(accept(p) for p in known.values())
    logger.info(f"wrote {GEOCODE_FILE} ({placed} accepted of {len(known)}): review the diff, then build")


def structure_entry(s: Structure) -> dict:
    """
    Serialize a parsed structure for the data file.

    Name, address and phones are always present (the app reads them without
    checks). The other fields are only written when not empty, as most
    structures have neither fax nor email: this keeps the data file small.

    Parameters
    ----------
    s : Structure
        Parsed structure.

    Returns
    -------
    dict
        e.g. ``{"n": "CMP", "a": "1, rue X, 75001 Paris", "p": ["01 .."],
        "f": ["01 .."]}`` (see the module docstring).
    """
    entry: dict = {"n": s.name, "a": s.address, "p": s.phones}
    for key, value in (("f", s.fax), ("e", s.emails), ("note", s.note), ("site", s.site)):
        if value:
            entry[key] = value
    return entry


def sector_entry(info: SectorInfo, dept: str) -> dict:
    """
    Serialize a parsed sector for the data file.

    Parameters
    ----------
    info : SectorInfo
        Parsed sector.
    dept : str
        Department of the guide.

    Returns
    -------
    dict
        Compact sector entry (see the module docstring).
    """
    # CMP first: it is the entry point a clinician usually calls.
    # Text without address nor phone is layout noise caught at the end of a
    # block (e.g. the "Sur fond vert : les structures de soins sectorisées"
    # legend of the 92 guide), not a structure.
    # An email alone is enough: the ELIAHS teams of the 75 guide only give
    # one ("eliahs13@asm13.org") and must stay searchable.
    structures = [s for s in info.structures if s.address or s.phones or s.emails]
    structures.sort(key=lambda s: not s.is_cmp)
    return {
        "d": dept,
        "page": info.pdf_page,
        "att": info.attachment,
        "own": info.own_block,
        "shared": info.shared_with,
        "st": [structure_entry(s) for s in structures],
    }


def sector_keys(codes: list[str], keys: list[str]) -> list[str]:
    """
    Data file keys of the sectors a list of guide codes stands for.

    The guides write "75G05" in an intersector tag where the data file key
    is the merged sector "75G05-06" (and the other way round), so codes are
    matched by overlap, not equality.

    Parameters
    ----------
    codes : list[str]
        Codes read in the guide, e.g. ["75G05", "75G07"].
    keys : list[str]
        Keys of the data file sectors of the same department.

    Returns
    -------
    list[str]
        Matching keys, sorted, e.g. ["75G05-06", "75G07"].

    Examples
    --------
    >>> sector_keys(["75G05", "75G07"], ["75G05-06", "75G07", "75G08-09"])
    ['75G05-06', '75G07']
    """
    return sorted(k for k in keys if codes_overlap([k], codes))


def unit_entries(units: list[Unit], dept: str, keys: list[str]) -> list[dict]:
    """
    Serialize the units of a guide for the data file, deduplicated.

    A guide lists the same unit in several places: an intersector CMP in
    each zone it serves, an emergency service on the adult and the child
    pages. Units with the same category, name, address and phones become
    one entry whose served sectors and zones are the union of all, and
    whose age is dropped when the copies disagree (it serves both).

    Parameters
    ----------
    units : list[Unit]
        Units of one guide, from parse_units.
    dept : str
        Department of the guide.
    keys : list[str]
        Keys of the data file sectors of that department (see sector_keys).

    Returns
    -------
    list[dict]
        Unit entries (see the module docstring), in page order.
    """
    merged: dict[tuple, dict] = {}
    for u in units:
        s = u.structure
        key = (u.section, s.name, s.address, tuple(s.phones))
        served = sector_keys(s.owners, keys)
        zone = sector_keys(u.zone, keys)
        entry = merged.get(key)
        if entry is None:
            merged[key] = {
                "d": dept,
                "page": u.page,
                "cat": u.section,
                "sub": u.sub,
                "age": u.age,
                "s": served,
                "z": zone,
                "st": [structure_entry(s)],
            }
            continue
        if entry["age"] != u.age:
            entry["age"] = ""
        entry["s"] = sorted(set(entry["s"]) | set(served))
        entry["z"] = sorted(set(entry["z"]) | set(zone))
    # Empty optional keys are dropped, as in structure_entry, to keep the
    # file small.
    return [{k: v for k, v in e.items() if v or k in ("d", "page", "cat", "st")} for e in merged.values()]


class CommuneTable:
    """
    The list of communes of the data file, with lookups by INSEE code.

    Every official commune gets an entry, even the ones the guide index does
    not cover, so the app can say "commune found but not in the guide index"
    instead of "unknown commune".
    """

    def __init__(self, official: dict[str, list[dict]]) -> None:
        self.entries: list[dict] = []
        self.by_insee: dict[str, int] = {}
        for dept, communes in official.items():
            for c in communes:
                # "Paris 15e Arrondissement" -> "Paris 15e", as in the app
                # (also "Marseille 1er", "Lyon 3e").
                name = c["nom"].replace(" Arrondissement", "")
                self.by_insee[c["code"]] = len(self.entries)
                self.entries.append(
                    {"d": dept, "name": name, "insee": c["code"], "cp": c["codesPostaux"], "alias": [], "streets": False, "parts": []}
                )

    def index(self, insee: str) -> int:
        """Position of a commune in `entries`."""
        return self.by_insee[insee]


def resolve_commune(label: str, dept: str, official: list[dict]) -> tuple[dict | None, str]:
    """
    Find the official commune of a guide label, handling merged communes.

    Parameters
    ----------
    label : str
        Commune label from the guide.
    dept : str
        Department.
    official : list[dict]
        Official communes of the department.

    Returns
    -------
    tuple[dict | None, str]
        Official commune and part label (for a merged commune the part is its
        former name, e.g. "ancienne commune Pierrefitte-sur-Seine").
    """
    merged = MERGED_COMMUNES.get(dept, {}).get(normalize_name(label))
    if merged:
        target = next(c for c in official if c["nom"] == merged)
        return target, f"ancienne commune {label}"
    return match_commune(label, official)


def commune_alias(label: str, official_name: str, merged: bool) -> str | None:
    """
    Name under which users may know a commune, taken from a guide label.

    The app finds communes by name, so the old or longer names printed in the
    guides are worth keeping: "Montreuil-sous-Bois" (Montreuil), "Saint-Ouen"
    (Saint-Ouen-sur-Seine), "Pierrefitte-sur-Seine" (merged into Saint-Denis).

    Parameters
    ----------
    label : str
        Commune label from the guide index.
    official_name : str
        Official name of the matched commune.
    merged : bool
        True when the label is a former commune merged into `official_name`.

    Returns
    -------
    str | None
        The alias, or None when the label adds nothing. Labels whose first
        word differs from the official name are dropped unless merged: they
        are glyph-damaged text from the 93 guide ("ondy" for Bondy) that
        nobody would type.
    """
    base = split_part(label)[0]
    if normalize_name(base) == normalize_name(official_name):
        return None
    if merged or normalize_name(base).split()[0] == normalize_name(official_name).split()[0]:
        return base
    return None


def paris_insee(row: IndexRow) -> str:
    """INSEE code of the arrondissement of a Paris street row (75101-75120)."""
    return f"751{row.arrondissement:02d}"


def add_hdf(*, table: CommuneTable, sectors: dict[str, dict], guides: dict[str, dict]) -> None:
    """
    Add the Hauts-de-France departments of HDF_DEPTS to the data.

    The communes come from the arrêté (one adult and one child row each),
    the structures of a sector from the CMPs of the F2RSM annuaire. Unlike
    the Psycom guides there is no street index and no intersector unit.

    Parameters
    ----------
    table : CommuneTable
        Communes of the data file, whose HdF entries get their parts.
    sectors : dict[str, dict]
        Sector entries, completed in place, e.g. "60G02" ->
        ``{"d": "60", "g": "f2rsm-cmp", "page": 18, "att": "Établissement
        désigné : EPSM de l'Oise", "own": True, "shared": [], "st": [{"n":
        "CMP adultes Séraphine", "a": "34, rue Pierre Budin, 60240
        Chaumont-en-Vexin", "p": ["03 44 49 01 82"]}]}``.
    guides : dict[str, dict]
        Sources of the data file, completed with the arrêté and the
        annuaire.
    """
    for key in ("hdf-arrete", "f2rsm-cmp"):
        guides[key] = guide_entry(key)
    depts = set(HDF_DEPTS)
    rows = parse_arrete(open_pdf(source_path("hdf-arrete")), depts)
    cmps = parse_annuaire(open_pdf(source_path("f2rsm-cmp")), depts)
    logger.info(f"HdF {sorted(depts)}: {len(rows)} arrêté rows, {len(cmps)} CMPs")

    # Sectors: every code of the arrêté, with the CMPs of the annuaire. The
    # source page is the one of the first CMP (the "Fiche secteur" link of
    # the app); a sector without CMP points at the arrêté instead and fails
    # tests/test_data.py (no phone), as a Psycom sector without block would.
    by_code: dict[str, list] = {}
    for c in cmps:
        by_code.setdefault(c.code, []).append(c)
    for r in rows:
        if r.code in sectors:
            continue
        found = by_code.get(r.code, [])
        if not found:
            logger.warning(f"HdF: no CMP in the annuaire for sector {r.code}")
        sectors[r.code] = {
            "d": sector_dept(r.code),
            "g": "f2rsm-cmp" if found else "hdf-arrete",
            "page": found[0].page if found else r.page,
            "att": f"Établissement désigné : {r.etab}",
            "own": True,
            "shared": [],
            "st": cmp_structures(found),
        }
    unknown = sorted(set(by_code) - set(sectors))
    if unknown:
        logger.warning(f"HdF: CMPs of sectors absent from the arrêté: {unknown}")

    # Communes: the arrêté lists each one once per kind ("G" adult, "I"
    # child), on different pages. One part per commune, as for an unsplit
    # commune of a Psycom guide. The part label is the official name: the
    # arrêté sometimes prints an older one (see ARRETE_INSEE).
    by_insee: dict[str, dict[str, ArreteRow]] = {}
    for r in rows:
        by_insee.setdefault(r.insee, {})[r.code[2]] = r
    used: set[str] = set()
    for entry in table.entries:
        if entry["d"] not in depts:
            continue
        insee = ARRETE_INSEE.get(entry["insee"], entry["insee"])
        kinds = by_insee.get(insee, {})
        adult, child = kinds.get("G"), kinds.get("I")
        # Marked as used even when incomplete, so the warning below only
        # lists arrêté codes that match no official commune at all.
        used.add(insee)
        if adult is None or child is None:
            # A part needs both sectors (the UI shows them side by side), so
            # the commune stays without parts, like a commune missing from a
            # Psycom index (Hargicourt, 02370, has no adult row).
            logger.warning(f"HdF: {entry['name']} ({insee}) lacks an adult or a child row in the arrêté")
            continue
        entry["g"] = "hdf-arrete"
        entry["parts"].append({"label": entry["name"], "part": "", "a": adult.code, "c": child.code, "page": adult.page, "pc": child.page})
    unused = sorted(set(by_insee) - used - set(ARRETE_OBSOLETE))
    if unused:
        logger.warning(f"HdF: arrêté communes unknown to geo.api: {unused}")


def add_cmps(
    *,
    sectors: dict[str, dict],
    codes: set[str],
    guides: dict[str, dict],
    key: str,
    depts: set[str],
    cmps: list[Cmp],
    guide: dict[str, str] | None = None,
    gaps: bool = True,
) -> list[dict]:
    """
    Give the ANAP sectors of some departments the CMPs of a regional
    document: the F2RSM annuaire for the Nord, the Pas-de-Calais and the
    Somme (hdf_parser.CMP_ONLY_DEPTS), the CH Guillaume Régnier leaflet for
    the Ille-et-Vilaine (regnier_parser.py), the CH Gérard Marchant one for
    the Toulouse adult sectors (marchant_parser.py), the CMPs transcribed
    from hospital web pages and small PDFs (transcribed_cmps.py). Also FINESS
    (finess_parser.py), for the sectors none of these gives a CMP to.

    The communes stay those of the ANAP map (see hdf_parser.CMP_ONLY_DEPTS
    for why the arrêté is not used in the Nord); only the sectors change: a
    sector with CMPs gets them as structures and cites the document page of
    the first one ("g": key, "page": a PDF page), exactly like an Oise
    sector, so the app links its "Fiche secteur" to the PDF. Its "att" (the
    établissement named by ANAP) is kept. A sector without CMP stays an ANAP
    one (link to the map, no structure).

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries, completed in place, e.g. "59I13" -> ``{"d": "59",
        "g": "f2rsm-cmp", "page": 38, "att": "Établissement désigné : ...",
        "own": True, "shared": [], "st": [{"n": "CMP infanto-juvénile", "a":
        "304, avenue Alfred Motte, 59100 Roubaix", "p": ["03 20 75 09
        81"]}, ...]}``.
    codes : set[str]
        Codes of the ANAP sectors (add_anap's result): only those are
        changed, never a sector of the Oise or the Aisne.
    guides : dict[str, dict]
        Sources of the data file, completed with the document.
    key : str
        Key of the document in pdf_sources.PDF_SOURCES, e.g. "ghr-cmp".
    depts : set[str]
        Departments whose ANAP sectors take their CMPs from the document.
    cmps : list[Cmp]
        CMPs read from the document, in page order.
    guide : dict[str, str] | None
        Entry of the source in `guides`; by default the PDF_SOURCES one of
        `key` (pdf_sources.guide_entry).
    gaps : bool
        Whether to report the gaps: not for FINESS, which has no CMP for
        hundreds of sectors and does not claim to.

    Returns
    -------
    list[dict]
        Issues for the gaps between the document and the map
        (issues.cmp_gaps): sectors without CMP, CMPs of unknown sectors.
    """
    guides[key] = guide or guide_entry(key)
    by_code: dict[str, list[Cmp]] = {}
    for c in cmps:
        by_code.setdefault(c.code, []).append(c)
    targets = sorted(c for c in codes if sectors[c]["d"] in depts)
    for code in targets:
        found = by_code.get(code)
        if found:
            sectors[code].update(g=key, page=found[0].page, st=cmp_structures(found))
    # Expected (tests/test_france.py): the F2RSM annuaire of February 2025
    # has no CMP for 59G17
    # and 80G08; the Régnier leaflet has the adolescent
    # intersector I09 and none of the sectors of the Saint-Malo and Redon
    # hospitals (35G01, 35G02, 35G11, 35I01); the Marchant leaflet only has
    # the adult sectors (31I01-31I03 stay without CMP).
    without = [c for c in targets if c not in by_code]
    orphans = [c for c in cmps if c.code not in targets]
    logger.info(f"{key}: CMPs for {len(targets) - len(without)} of {len(targets)} ANAP sectors of {len(depts)} departments")
    if not gaps:
        return []
    if without or orphans:
        logger.warning(
            f"{key} {sorted(depts)}: ANAP sectors without CMP {without}, "
            f"CMPs of sectors unknown to ANAP {sorted({c.code for c in orphans})}"
        )
    return cmp_gaps(key=key, guides=guides, sectors=sectors, without=without, orphans=orphans)


# Note of a CMP whose source gives no phone, given the one of the FINESS
# unit at its address (append_structures).
FINESS_PHONE_NOTE = "Téléphone du répertoire FINESS, la source n’en donnant pas."


def append_structures(sectors: dict[str, dict], cmps: list[Cmp], key: str = "", first: bool = False) -> None:
    """
    Add CMPs to the structures a sector already has, matched with
    finess_parser.same_structure. Used for the FINESS units kept after a
    one-CMP page ("keep_finess"), for the documents that complete an older
    source rather than replace it ("append", the Santé.fr fiches of the
    Toulouse CMPs after the 2018 Marchant leaflet) and for the newer fiches
    of CMPs listed by an old Psycom guide ("first", the 92 and 94 guides of
    2018). The sector keeps its "g" and "page"; each added structure cites
    `key` in its own "g" (web/common.js structure) when given.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries, completed in place.
    cmps : list[Cmp]
        CMPs to add, each to the sector of its code, in document order.
    key : str
        Key in pdf_sources.PDF_SOURCES of their document, "" to cite none.
    first : bool
        Put the CMPs first, after those of the sources added before, and
        drop the structures of the sector's own source they match, even at
        another number of the same street (the older copy of the same CMP;
        two fiches at one address both stay), keeping the "site" of the
        dropped copy (the 2021 Paris guide's « CMP Centre Eugène Millon »
        of CMP Javel, the GHU guide's « CMP Javel - Eugène Millon »);
        by default the others come last and a matched CMP stays where it
        is, citing `key` and gaining its phones (a newer page confirming
        a CMP of the older source).
        Without `key` (the FINESS units kept after a source), a FINESS CMP
        that moved (same_structure `moved`) and shares a phone is the
        source's CMP too: FINESS keeps the old address of many (CMP Ussel 8
        rue de Grammont, the CH page 28 avenue Jean Jaurès, same phone),
        while the CMP ados at 55 rue Michel Ange, Saint-Nazaire, another
        phone, is not the CMP enfants at 57.
        A source's CMP without a phone (a Santé.fr fiche that gives none)
        takes the phones of the FINESS unit at its address, said in its
        note (FINESS_PHONE_NOTE).
        The CMPs of one call are distinct structures: they only match the
        structures the sector had before it (the FINESS CMP Louis Becker and
        the perinatal CMP LAPS at 136 rue Louis Becker, Villeurbanne, both stay).

    Examples
    --------
    >>> sectors = {"69I04": {"st": [{"n": "CMP ITTAC", "a": "9 rue des Teinturiers 69100 Villeurbanne", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="69I04", name=n, address="136, rue Louis Becker, 69100 Villeurbanne", phones=[], page=0)
    ...                             for n in ("CMP Louis Becker", "CMP Laps")])
    >>> [s["n"] for s in sectors["69I04"]["st"]]
    ['CMP ITTAC', 'CMP Louis Becker', 'CMP Laps']
    >>> sectors = {"19G03": {"st": [{"n": "CMP adultes d'Ussel", "a": "28 Avenue Jean Jaurès 19200 Ussel", "p": ["05 55 72 46 00"]}]}}
    >>> append_structures(sectors, [Cmp(code="19G03", name="CMP Ussel", address="8, rue de Grammont, 19200 Ussel", phones=["05 55 72 46 00"], page=0)])
    >>> [s["n"] for s in sectors["19G03"]["st"]]
    ["CMP adultes d'Ussel"]
    >>> sectors = {"18G01": {"st": [{"n": "CMP adultes", "a": "7 route d'Amigny, 18300 Sancerre", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="18G01", name="CMP Sancerre", address="7, route d'Amigny, 18300 Sancerre", phones=["02 48 00 00 00"], page=0)])
    >>> sectors["18G01"]["st"]
    [{'n': 'CMP adultes', 'a': "7 route d'Amigny, 18300 Sancerre", 'p': ['02 48 00 00 00'], 'note': 'Téléphone du répertoire FINESS, la source n’en donnant pas.'}]
    >>> sectors = {"44I04": {"st": [{"n": "CMP enfants", "a": "57 rue Michel Ange 44606 Saint-Nazaire", "p": ["02 40 90 75 10"]}]}}
    >>> append_structures(sectors, [Cmp(code="44I04", name="CMP Ados", address="55, rue Michel Ange, 44606 Saint-Nazaire", phones=["02 40 22 05 90"], page=0)])
    >>> [s["n"] for s in sectors["44I04"]["st"]]
    ['CMP enfants', 'CMP Ados']
    >>> sectors = {"31G01": {"st": [{"n": "CMP Villa Albert", "a": "236 Route de Seysses, 31100 Toulouse", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="31G01", name="CMP de Muret", address="95 Rue de Louge, 31600 Muret", phones=[], page=0)],
    ...                   key="sante-fr-cmp-adulte-muret-31g01")
    >>> [(s["n"], s.get("g")) for s in sectors["31G01"]["st"]]
    [('CMP Villa Albert', None), ('CMP de Muret', 'sante-fr-cmp-adulte-muret-31g01')]
    >>> sectors = {"31G07": {"st": [{"n": "CMP La Grave - CHU", "a": "Place Lange, 31000 Toulouse", "p": ["05 61 77 79 00"]}]}}
    >>> append_structures(sectors, [Cmp(code="31G07", name="CMP La Grave", address="Pl lange, 31000 Toulouse",
    ...                                 phones=["05 61 77 79 00", "05 61 77 78 33"], page=0)], key="sante-fr-z")
    >>> sectors["31G07"]["st"]
    [{'n': 'CMP La Grave - CHU', 'a': 'Place Lange, 31000 Toulouse', 'p': ['05 61 77 79 00', '05 61 77 78 33'], 'g': 'sante-fr-z'}]
    >>> sectors = {"92G01": {"st": [{"n": "HDJ", "a": "7 rue Clara Zetkin, 92230 GENNEVILLIERS", "p": []},
    ...                             {"n": "CMP - Gennevilliers", "a": "29 rue Jean Jaurès, 92230 GENNEVILLIERS", "p": []}]}}
    >>> append_structures(sectors, [
    ...     Cmp(code="92G01", name="CMP de Gennevilliers", address="29 rue Jean Jaurès, 92230 Gennevilliers", phones=[], page=0),
    ...     Cmp(code="92G01", name="CMP de Villeneuve", address="1 rue X, 92390 Villeneuve-la-Garenne", phones=[], page=0),
    ... ], key="sante-fr-x", first=True)
    >>> [(s["n"], s.get("g")) for s in sectors["92G01"]["st"]]
    [('CMP de Gennevilliers', 'sante-fr-x'), ('CMP de Villeneuve', 'sante-fr-x'), ('HDJ', None)]
    >>> append_structures(sectors, [Cmp(code="92G01", name="CMP de Clichy", address="2 rue Y, 92110 Clichy", phones=[], page=0)], key="sante-fr-y", first=True)
    >>> [s["n"] for s in sectors["92G01"]["st"]]
    ['CMP de Gennevilliers', 'CMP de Villeneuve', 'CMP de Clichy', 'HDJ']
    >>> append_structures(sectors, [Cmp(code="92G01", name="CMP Unité du tout-petit", address="29 rue Jean Jaurès, 92230 Gennevilliers", phones=[], page=0)], key="sante-fr-z", first=True)
    >>> [s["n"] for s in sectors["92G01"]["st"]]
    ['CMP de Gennevilliers', 'CMP de Villeneuve', 'CMP de Clichy', 'CMP Unité du tout-petit', 'HDJ']
    >>> sectors = {"75G16": {"st": [{"n": "CMP Javel", "a": "3-5, rue Eugène Millon, 75015 Paris", "p": [], "site": "CMP Centre Eugène Millon"}]}}
    >>> append_structures(sectors, [Cmp(code="75G16", name="CMP Javel", address="3-5 rue Eugène Millon, 75015 Paris", phones=[], page=0)], key="ghu", first=True)
    >>> sectors["75G16"]["st"]
    [{'n': 'CMP Javel', 'a': '3-5 rue Eugène Millon, 75015 Paris', 'p': [], 'g': 'ghu', 'site': 'CMP Centre Eugène Millon'}]
    """
    added: set[int] = set()
    for cmp in cmps:
        st = sectors[cmp.code]["st"]
        same = [s for s in st if not (first and "g" in s) and id(s) not in added
                and any(same_structure(cmp, Cmp(code=cmp.code, name=s["n"], address=s["a"], phones=s.get("p", []), page=0), moved=m)
                        for m in {first, first or not (key or set(cmp.phones).isdisjoint(s.get("p", [])))})]
        new = [{**s, **({"g": key} if key else {})} for s in cmp_structures([cmp])]
        added.update(id(s) for s in new)
        if first:
            for site in [s["site"] for s in same if "site" in s][:1]:
                for s in new:
                    s.setdefault("site", site)
            kept = [s for s in st if s not in same]
            i = next((n for n, s in enumerate(kept) if "g" not in s), len(kept))
            st[:] = kept[:i] + new + kept[i:]
        elif not same:
            st += new
        elif key:
            for s in same:
                s["g"] = key
                s["p"] = s["p"] + [p for p in cmp.phones if p not in s["p"]]
        else:
            for s in same:
                if not s["p"] and cmp.phones:
                    s["p"] = cmp.phones
                    s["note"] = " ".join(filter(None, [s.get("note"), FINESS_PHONE_NOTE]))


def record_source(record: dict) -> str:
    """
    Key in "guides" of the source a record cites, the way the app reads it
    (web/common.js: ``g ?? d``).

    Parameters
    ----------
    record : dict
        A sector, unit or commune entry, e.g. ``{"d": "60", "g":
        "hdf-arrete", ...}`` or ``{"d": "75", "page": 135, ...}``.

    Returns
    -------
    str
        E.g. "hdf-arrete", or "75" for a record of the Paris Psycom guide.
    """
    return record.get("g") or record["d"]


@cli.command("build")
def build_cmd() -> None:
    """Check (or download) the guides, parse them, write web/data.jsonl."""
    build()


def build() -> None:
    """Build web/data.jsonl (see the `build` command)."""
    ensure_pdfs()
    official = load_communes()
    table = CommuneTable(official)
    sectors: dict[str, dict] = {}
    units: list[dict] = []
    streets: list[list] = []
    guides: dict[str, dict] = {}
    for dept, meta in GUIDES.items():
        doc = open_pdf(guide_path(dept))
        offset = footer_page_offset(doc)
        rows = parse_index(doc, dept)
        scan = scan_headings(doc)
        guides[dept] = {k: meta[k] for k in ("title", "edition", "url", "archive")}
        logger.info(f"{dept}: {len(rows)} index rows, page offset {offset}")

        # Sectors referenced by the index, with the page the index gives
        # (printed page -> physical page) as a hint to find the block.
        hints: dict[str, int | None] = {}
        for r in rows:
            for code, page in ((r.adult, r.adult_page), (r.child, r.child_page)):
                if code and code not in hints:
                    hints[code] = page - offset if page else None
        for code, hint in hints.items():
            info = parse_sector(scan, code, hint)
            if info is None:
                logger.warning(f"{dept}: no block found for sector {code}")
                continue
            sectors[code] = sector_entry(info, dept)

        # After the sectors: units refer to them by data file key.
        dept_keys = [k for k, v in sectors.items() if v["d"] == dept]
        dept_units = unit_entries(parse_units(doc), dept, dept_keys)
        units += dept_units
        logger.info(f"{dept}: {len(dept_units)} intersector, non-sectorized and emergency units")

        for r in rows:
            if r.kind == "commune":
                commune, part = resolve_commune(r.label, dept, official[dept])
                if commune is None:
                    logger.warning(f"{dept}: commune {r.label!r} not matched")
                    continue
                entry = table.entries[table.index(commune["code"])]
                entry["parts"].append(
                    {"label": r.label, "part": part, "a": r.adult, "c": r.child, "page": r.pdf_page}
                )
                alias = commune_alias(r.label, commune["nom"], merged=part.startswith("ancienne commune"))
                if alias and alias not in entry["alias"]:
                    entry["alias"].append(alias)
                continue
            # Street row: Paris arrondissement, or a 93 commune street index.
            if dept == "75":
                insee = paris_insee(r)
            else:
                commune, _ = match_commune(r.commune, official[dept])
                if commune is None:
                    logger.warning(f"{dept}: street index commune {r.commune!r} not matched")
                    continue
                insee = commune["code"]
            idx = table.index(insee)
            table.entries[idx]["streets"] = True
            # "ʑ" is a ">" with a broken glyph in the Montreuil index: shown
            # as ">" so the user reads what the PDF displays.
            qualifier = r.qualifier.replace("ʑ", ">")
            streets.append([r.label, idx, qualifier, parse_qualifier(qualifier), r.adult, r.child, r.pdf_page])

    # After the Psycom guides: the Hauts-de-France communes come after the
    # IDF ones in `table` anyway (see fetch_official_communes).
    add_hdf(table=table, sectors=sectors, guides=guides)

    # Last: every other department from the ANAP map, whose rows of the
    # departments above are ignored (their sources are more precise: CMPs,
    # streets). The CSV is checked like a PDF: a new extraction must be
    # reviewed before use.
    check_pdf(path=ANAP_FILE, expected=ANAP_SOURCE["sha256"], label="ANAP")
    local = {*GUIDES, *HDF_DEPTS}
    # The arrêté of the Nord, Pas-de-Calais and Somme, whose communes come
    # from the map: it moves the communes of a sector absent from the map
    # (anap_parser.RENUMBERED), and checks all the others (cross_check).
    hdf_doc = arrete_doc(parse_arrete(open_pdf(source_path("hdf-arrete")), set(CMP_ONLY_DEPTS)), ARRETE_INSEE)
    anap_moves = read_moves(ANAP_MOVES_FILE)
    anap_rows, renumbered = renumber_rows(read_rows(ANAP_FILE), hdf_doc, anap_moves)
    france_codes = add_anap(
        entries=table.entries,
        sectors=sectors,
        guides=guides,
        skip=local,
        rows=anap_rows,
        moves=anap_moves,
        restored=read_restored(ANAP_RESTORED_FILE),
    )
    # The overseas departments, absent from the map: the sectors of their
    # documents (dom_tables.py), then handled like the ANAP ones (CMPs of
    # documents, FINESS).
    for dom in DOM_TABLES:
        guides[dom.key] = guide_entry(dom.key)
    france_codes |= add_dom(entries=table.entries, sectors=sectors)
    # The cities of these departments whose sector depends on the street,
    # from the tools of their hospitals (street_tables.py): street rows of
    # france.jsonl in place of the ANAP parts of the commune.
    france_streets = []
    for key, src in STREET_SOURCES.items():
        check_pdf(path=src["file"], expected=src["sha256"], label=key)
        france_streets += add_street_table(key=key, rows=read_table(src["file"]), entries=table.entries, sectors=sectors)
        guides[key] = {k: src[k] for k in SOURCE_KEYS}
    logger.info(f"street tables: {len(france_streets)} streets of {len(STREET_SOURCES)} cities")
    # The CMPs of some ANAP sectors, from regional documents (add_cmps),
    # whose gaps with the map are the first issues: discrepancies shown with
    # the results and on the status page (issues.py).
    issues = add_cmps(
        sectors=sectors,
        codes=france_codes,
        guides=guides,
        key="f2rsm-cmp",
        depts=set(CMP_ONLY_DEPTS),
        cmps=parse_annuaire(open_pdf(source_path("f2rsm-cmp")), set(CMP_ONLY_DEPTS)),
    )
    issues += renumber_issues(
        moved=renumbered,
        doc=hdf_doc,
        keys=["hdf-arrete", "f2rsm-cmp"],
        sectors=sectors,
        guides=guides,
        names={e["insee"]: e["name"] for e in table.entries},
        moves=anap_moves,
    )
    issues += add_cmps(
        sectors=sectors,
        codes=france_codes,
        guides=guides,
        key="ghr-cmp",
        depts={REGNIER_DEPT},
        cmps=parse_regnier(open_pdf(source_path("ghr-cmp"))),
    )
    marchant = parse_marchant(open_pdf(source_path("chgm-cmp")))
    issues += add_cmps(
        sectors=sectors,
        codes=france_codes,
        guides=guides,
        key="chgm-cmp",
        depts={MARCHANT_DEPT},
        cmps=marchant,
    )
    # The 5 Toulouse quartiers the Marchant leaflet lists under two sectors.
    issues += area_overlaps(cmps=marchant, key="chgm-cmp", insee=TOULOUSE_INSEE)
    # The CMPs transcribed by hand (transcribed_cmps.py): only the sectors a
    # document lists are its targets, the others of the department
    # keep FINESS (EPSAN: 67G01-67G08, not the HUS and Erstein sectors).
    # A document marked "append" (pdf_sources.py) completes the structures
    # of an older source instead: the sector keeps citing that one. One
    # marked "first" puts its CMP ahead of the older copy in a Psycom guide
    # sector (the 92 and 94 guides of 2018). One marked "replace" is the
    # sector's source even in Île-de-France: the sector pages of the GHT Psy
    # Sud Paris (2025-2026) supersede the 2018 guides and Santé.fr fiches.
    for key, cmps in read_transcribed_cmps().items():
        if PDF_SOURCES[key].get("first"):
            guides[key] = guide_entry(key)
            append_structures(sectors, [c for c in cmps if c.code in sectors and c.code not in france_codes], key, first=True)
            continue
        listed = {c.code for c in cmps} & (set(sectors) if PDF_SOURCES[key].get("replace") else france_codes)
        if PDF_SOURCES[key].get("append"):
            guides[key] = guide_entry(key)
            append_structures(sectors, [c for c in cmps if c.code in listed], key)
            continue
        issues += add_cmps(
            sectors=sectors,
            codes=listed,
            guides=guides,
            key=key,
            depts={sectors[c]["d"] for c in listed},
            cmps=cmps,
        )
        # The CMPs of other pages grouped under this one cite their own.
        guides |= {c.source: guide_entry(c.source) for c in cmps if c.source}
    # Last, the CMPs FINESS gives the ANAP sectors still without one: a
    # deduction (finess_parser.py), below every document above. The
    # extract is checked like the ANAP one.
    check_pdf(path=FINESS_FILE, expected=FINESS_SOURCE["sha256"], label="FINESS")
    finess_rows = read_finess(FINESS_FILE)
    open_codes = {c for c in france_codes if not sectors[c]["st"]}
    add_cmps(
        sectors=sectors,
        codes=open_codes,
        guides=guides,
        key="finess",
        depts={sectors[c]["d"] for c in open_codes},
        cmps=attach_finess(finess_rows, table.entries, open_codes),
        guide={k: FINESS_SOURCE[k] for k in SOURCE_KEYS},
        gaps=False,
    )
    # The sectors whose source gives one structure only ("keep_finess", a
    # Santé.fr page of one CMP) keep their other FINESS units after it.
    kept = {c for c in france_codes if PDF_SOURCES.get(sectors[c]["g"], {}).get("keep_finess")}
    append_structures(sectors, attach_finess(finess_rows, table.entries, kept))
    # The communes of the departments with a better source whose ANAP rows
    # disagree with it (a few dozen in the Yvelines, Essonne...).
    issues += anap_mismatches(
        entries=table.entries, streets=streets, rows=anap_rows, moves=anap_moves, depts=local, guides=guides
    )
    # And the street tables: a sector the map gives that the tool never does.
    issues += anap_mismatches(
        entries=table.entries,
        streets=france_streets,
        rows=anap_rows,
        moves=anap_moves,
        depts={table.entries[s[1]]["d"] for s in france_streets},
        guides=guides,
    )
    # The CMPs FINESS lists in these departments at an address their source
    # lacks (opened or moved since an old guide, in the 92 and 94 above all).
    issues += finess_unlisted(
        rows=finess_rows,
        records=[r for r in [*sectors.values(), *units] if r["d"] in local],
        guides=guides,
        finess=FINESS_SOURCE,
    )
    # The ANAP communes of the Nord, Pas-de-Calais and Somme, cross-checked
    # with the arrêté their communes do not come from (commune_checks.py).
    issues += cross_check(
        entries=table.entries,
        key="hdf-arrete",
        doc=hdf_doc,
        guides=guides,
    )
    docs = {"hdf-arrete": hdf_doc}
    for key, doc in transcribed_docs(read_check_rows(), table.entries).items():
        guides.setdefault(key, guide_entry(key))
        issues += cross_check(entries=table.entries, key=key, doc=doc, guides=guides, partial=True)
        docs[key] = doc
    # And those of the commune search tools (COMMUNE_TOOLS), by key: their
    # files are read in any order.
    for key, tool in sorted(COMMUNE_TOOLS.items()):
        check_pdf(path=tool["file"], expected=tool["sha256"], label=key)
        guides[key] = {k: tool[k] for k in SOURCE_KEYS}
        doc = tool_doc(read_table(tool["file"]), table.entries, tool)
        issues += cross_check(entries=table.entries, key=key, doc=doc, guides=guides, partial=tool["partial"])
        docs[key] = doc
    # The communes absent from the map, from these documents when they agree.
    filled = fill_absent(entries=table.entries, docs=docs, codes=set(sectors))
    logger.info(f"{len(filled)} communes absent from the map given the sectors of official documents: {filled}")
    counts = {k: sum(1 for i in issues if i["kind"] == k) for k in sorted({i["kind"] for i in issues})}
    logger.info(f"{len(issues)} issues: {counts}")

    # Streets missing from the street indexes (created or renamed since the
    # guide), with the nearest indexed rows, from the BAN extract (ban.py).
    # Checked like the ANAP extract: a refresh must be reviewed.
    unlisted = sorted({table.entries[s[1]]["insee"] for s in streets} - STREET_COMMUNES)
    if unlisted:
        raise click.ClickException(f"communes with a street index missing from ban.STREET_COMMUNES: {unlisted}")
    check_pdf(path=BAN_FILE, expected=BAN_SOURCE["sha256"], label="BAN")
    voies = approx_voies(voies=read_extract(BAN_FILE), streets=streets, entries=table.entries)
    guides["ban"] = {k: BAN_SOURCE[k] for k in SOURCE_KEYS}
    logger.info(f"BAN: {len(voies)} streets absent from the indexes, with their nearest indexed streets")

    logger.info(f"GHU Paris: aliases for {add_aliases(sectors, ghu_guide_path())} Paris structures")

    # After the aliases, which do not count, and on the sorted sectors so the
    # group numbers follow the order of the data file.
    sectors = dict(sorted(sectors.items()))
    groups = assign_identities(sectors=sectors, units=units)
    logger.info(f"{groups} groups of structures printed several times (key \"k\")")

    # The websites of the sectors and of their structures (websites.py).
    wrong = add_websites(sectors, read_websites())
    if wrong:
        raise click.ClickException(f"rows of {WEBSITES_FILE.name} matching nothing: {wrong}")
    logger.info(f"websites: {website_counts(sectors)} sectors")

    # GPS positions of the structures, from the geocoded addresses (geocode.py).
    # read_towns reads the communes that load_communes just saved.
    placed = add_positions({"sectors": sectors, "units": units}, read_positions(), read_towns())
    logger.info(f"positions of the structures with an address: {placed}")
    if placed["missing"]:
        logger.warning(f"{placed['missing']} addresses missing from {GEOCODE_FILE.name}: run fetch-geocode, then build")

    uncovered = [f"{e['name']} ({e['insee']})" for e in table.entries if not e["parts"] and not e["streets"]]
    if uncovered:
        logger.warning(f"{len(uncovered)} official communes absent from the sources: {uncovered}")

    # Reliability tier of each department, for the app and the status page.
    coverage = dept_coverage(
        entries=table.entries, streets=streets + france_streets, sectors=sectors, guides=guides,
        names=DEPT_NAMES,
        today=dt.date.today(),
        mismatched={i["d"] for i in issues if i["kind"] == "mismatch"},
    )
    tiers = {t: [d for d, c in coverage.items() if c["tier"] == t] for t in TIERS}
    logger.info(f"tiers: { {t: len(ds) for t, ds in tiers.items()} }, absent: {tiers['absent']}")

    # Split: the ANAP records go to france.jsonl. Its communes are the end of
    # table.entries (see fetch_official_communes), so the street indexes of
    # data.jsonl stay valid once the app appends them (datafile.merge_data).
    today = dt.date.today().isoformat()
    n_local = sum(1 for e in table.entries if e["d"] in local)
    assert all(e["d"] in local for e in table.entries[:n_local]), "IDF/HdF communes must come first"
    # Each file lists the sources its own records cite (record_source), so a
    # source of one region only is not dragged into the other file:
    # "f2rsm-cmp" is in both (Oise sectors, Nord sectors), "ghr-cmp" and
    # "chgm-cmp" only in france.jsonl.
    local_sectors = {k: v for k, v in sectors.items() if k not in france_codes}
    # A commune absent from every source (the "uncovered" ones above) cites
    # nothing: its department may have no guide ("01" in france.jsonl).
    cited = [e for e in table.entries if e["parts"] or e["streets"]]
    local_guides = {record_source(r) for r in [*local_sectors.values(), *units, *cited] if r["d"] in local}
    local_guides |= {s["g"] for v in local_sectors.values() for s in v["st"] if "g" in s}
    france_sectors = {k: v for k, v in sectors.items() if k in france_codes}
    france_guides = {record_source(r) for r in [*france_sectors.values(), *cited] if r["d"] not in local}
    # Plus the sources of single structures (append_structures).
    france_guides |= {s["g"] for v in france_sectors.values() for s in v["st"] if "g" in s}
    # An issue goes to the file of its department, with the sources it cites
    # (an IDF commune may cite the ANAP map, which data.jsonl lacks otherwise).
    local_issues = [i for i in issues if i["d"] in local]
    france_issues = [i for i in issues if i["d"] not in local]
    local_guides |= {key for i in local_issues for key, *_ in i["src"]}
    # The approximate streets cite the BAN (all in Paris and the 93).
    if voies:
        local_guides.add("ban")
    france_guides |= {key for i in france_issues for key, *_ in i["src"]}
    # And the documents confirming communes of the map (commune_checks.py).
    for e in cited:
        for _, key, *_ in e.get("chk", []):
            (local_guides if e["d"] in local else france_guides).add(key)
    files = {
        OUT_FILE: {
            "generated": today,
            # Sorted, so the files do not depend on the order the sources are read in.
            "guides": {k: guides[k] for k in sorted(local_guides)},
            "cpoa": CPOA,
            "sectors": local_sectors,
            "units": units,
            "communes": table.entries[:n_local],
            "streets": streets,
            "voies": voies,
            "issues": local_issues,
            "coverage": {d: c for d, c in coverage.items() if d in local},
            "tiers": TIERS,
            "kinds": KINDS,
        },
        FRANCE_FILE: {
            "generated": today,
            "guides": {k: guides[k] for k in sorted(france_guides)},
            # The CPOA is the Paris psychiatric emergency desk: not repeated
            # here, the app keeps the one of data.jsonl.
            "cpoa": None,
            "sectors": france_sectors,
            "units": [],
            "communes": table.entries[n_local:],
            "streets": france_streets,
            "voies": [],
            "issues": france_issues,
            "coverage": {d: c for d, c in coverage.items() if d not in local},
            "tiers": TIERS,
            "kinds": KINDS,
        },
    }
    for path, data in files.items():
        write_data(data, path)
        logger.info(
            f"wrote {path} ({path.stat().st_size // 1024} KiB): {len(data['sectors'])} sectors, {len(data['units'])} units, "
            f"{len(data['communes'])} communes, {len(data['streets'])} streets, {len(data['issues'])} issues"
        )


def markdown_pages() -> dict[str, str]:
    """
    The Markdown pages for AI assistants, from web/data.jsonl and web/france.jsonl.

    Returns
    -------
    dict[str, str]
        Path relative to the site root -> content, e.g. {"llms.txt": ...,
        "md/commune/75115.md": ...} (see llm_pages.render_pages).
    """
    data = read_data(OUT_FILE)
    # france.jsonl is optional here (an older build may lack it): the pages
    # then cover Île-de-France and Hauts-de-France only.
    if FRANCE_FILE.exists():
        data = merge_data(data, read_data(FRANCE_FILE))
    # Department names: the Psycom guide titles, then every other one. All
    # but Île-de-France are flagged experimental, as in the app's zone
    # selector.
    names = DEPT_NAMES | {d: g["title"] for d, g in GUIDES.items()}
    return render_pages(data=data, dept_names=names, experimental=set(DEPT_NAMES) - set(GUIDES))


class SiteHandler(http.server.SimpleHTTPRequestHandler):
    """
    Static file handler that serves generated files from memory and makes
    browsers revalidate every file.

    site-config.js (see site_config_js) and the Markdown pages for AI
    assistants (see markdown_pages) are answered from the `generated` dict
    given at startup instead of files in web/, so that the analytics
    settings live in environment variables only and web/ holds no generated
    page besides data.jsonl.

    SimpleHTTPRequestHandler sends Last-Modified but no Cache-Control, so
    browsers cache by heuristic (about 10 % of the file's age): a phone kept
    an old style.css for hours after an update, showing the new HTML with
    the old CSS. "no-cache" means "store, but ask before reuse": each reload
    costs a 304 Not Modified per file, not a full download.
    """

    # The web app manifest (PWA, see web/sw.js): mimetypes does not know the
    # .webmanifest extension on every Python version, and would answer
    # application/octet-stream.
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".webmanifest": "application/manifest+json",
    }

    def __init__(self, *args, generated: dict[str, tuple[str, bytes]] | None = None, **kwargs) -> None:
        # Set before super().__init__, which handles the request right away.
        # Path ("/site-config.js") -> (Content-Type, body).
        self.generated = generated or {}
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        found = self.generated.get(urllib.parse.unquote(urllib.parse.urlsplit(self.path).path))
        if found is None:
            super().do_GET()
            return
        ctype, body = found
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


@cli.command("site-config")
def site_config_cmd() -> None:
    """Print site-config.js (umami analytics settings) to stdout."""
    click.echo(site_config_js(), nl=False)


def generated_files() -> dict[str, tuple[str, bytes]]:
    """
    Every file the site needs besides web/: what `serve` answers from
    memory and `generate` writes for a deploy.

    Returns
    -------
    dict[str, tuple[str, bytes]]
        Path relative to the site root -> (Content-Type, body), e.g.
        {"site-config.js": ("text/javascript; charset=utf-8", b"..."),
        "changelog.json": ("application/json", b"[...]"),
        "llms.txt": ("text/markdown; charset=utf-8", b"..."), ...}. With
        analytics on, also the CSP_PAGES with the umami origin added to
        their Content-Security-Policy, replacing the copies of web/.

    Raises
    ------
    click.ClickException
        From umami_config, for a malformed or half analytics setup, or for
        a malformed docs/changelog/ file.
    """
    files = {SITE_CONFIG_NAME: ("text/javascript; charset=utf-8", site_config_js().encode("utf-8"))}
    try:
        releases = load_changelog(CHANGELOG_DIR)
    except ValueError as e:
        raise click.ClickException(str(e)) from None
    files[CHANGELOG_NAME] = ("application/json", json.dumps(releases, ensure_ascii=False).encode("utf-8"))
    origin = analytics_origin()
    if origin:
        policy = csp_policy(origin)
        for rel in CSP_PAGES:
            page = page_with_csp((WEB_DIR / rel).read_text(encoding="utf-8"), policy)
            files[rel] = ("text/html; charset=utf-8", page.encode("utf-8"))
    md = "text/markdown; charset=utf-8"
    files |= {rel: (md, text.encode("utf-8")) for rel, text in markdown_pages().items()}
    return files


@cli.command("generate")
@click.option("--out", "out_dir", required=True, type=click.Path(file_okay=False, path_type=Path), help="Folder to write into (not web/), published together with web/.")
def generate_cmd(out_dir: Path) -> None:
    """Write site-config.js, changelog.json, llms.txt, md/ and, with analytics, the pages with their CSP into a folder."""
    if out_dir.resolve() == WEB_DIR.resolve():
        # Deploy-time output: written into web/ the files would show up as
        # untracked (or modified, for the pages) in git.
        raise click.ClickException("write the files outside web/ (deploy.sh uses a staging folder)")
    files = generated_files()
    for rel, (_, body) in files.items():
        path = out_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    logger.info(f"{len(files)} files written to {out_dir}")


def served_paths(files: dict[str, tuple[str, bytes]]) -> dict[str, tuple[str, bytes]]:
    """
    The URL paths of generated_files for SiteHandler.

    Parameters
    ----------
    files : dict[str, tuple[str, bytes]]
        From generated_files.

    Returns
    -------
    dict[str, tuple[str, bytes]]
        {"/llms.txt": ..., "/status/index.html": ..., "/status/": ...}: a
        folder's index.html also answers the folder address, as the file
        server does for the files of web/.
    """
    paths = {}
    for rel, value in files.items():
        paths[f"/{rel}"] = value
        if rel == "index.html" or rel.endswith("/index.html"):
            paths["/" + rel.removesuffix("index.html")] = value
    return paths


@cli.command()
@click.option("--host", default="127.0.0.1", show_default=True, help="Address to bind (0.0.0.0 for every interface).")
@click.option("--port", default=8000, show_default=True, help="TCP port.")
@click.option("--rebuild", is_flag=True, help="Build the data again even if web/data.jsonl exists.")
def serve(host: str, port: int, rebuild: bool) -> None:
    """Build web/data.jsonl if missing, then serve the web app."""
    # First, so that a malformed PSYMAP_UMAMI_* stops before a long build.
    umami_config()
    if rebuild or not OUT_FILE.exists():
        build()
    # The site is static: the standard library server is enough for a small
    # team; for a public deployment copy web/ (with data.jsonl) to any
    # static host instead, plus the output of `generate`.
    handler = functools.partial(SiteHandler, directory=str(WEB_DIR), generated=served_paths(generated_files()))
    with http.server.ThreadingHTTPServer((host, port), handler) as httpd:
        logger.info(f"serving {WEB_DIR} on http://{host}:{port}/")
        httpd.serve_forever()


if __name__ == "__main__":
    cli()
