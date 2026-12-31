# /// script
# requires-python = ">=3.10"
# dependencies = ["click", "fonttools", "loguru", "pymupdf", "xlrd"]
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
    uv run parser/build_data.py build             # parse sources -> web/data.jsonl, web/france.jsonl, web/streets-idf.jsonl
    uv run parser/build_data.py download          # fetch the PDFs (Psycom, HdF, GHU)
    uv run parser/build_data.py fetch-communes    # refresh the local communes fallback
    uv run parser/build_data.py fetch-ban         # refresh the BAN extracts (ban.py, ban_streets.py)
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
copy of web/ holds no analytics setting). web/page.js injectAnalytics then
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
            # "kd" kind read from the name, a key of
            # structure_names.STRUCTURE_KINDS ("cmp", "hosp", "hdj",
            # "cattp"...): the app shows the CMP and full-time units first
            # (structure_names.tag_kinds)
            # "n" and "site" have uniform acronyms (acronyms.expand_names)
            {"n": "CMP (centre médico-psychologique) Javel",
             "site": "CMP (centre médico-psychologique) Centre Eugène Millon",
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
        # arrêté, "pc" is the page of the child one; "gc" the key in
        # "guides" of a child sector taken from another document
        # (commune_checks.fill_absent)
        {"d": "60", "g": "hdf-arrete", "name": "Beauvais", ...,
         "parts": [{"label": "Beauvais", "part": "", "a": "60G01",
                    "c": "60I01", "page": 38, "pc": 117}]}
      ],
      "streets": [
        # [label, commune index, qualifier, ranges, adult, child, index page]
        # plus, when the adult sector comes from another source (the GHU
        # Paris map, see ghu_map.py), {"g": its key, "n": the guide's
        # sector when it differs, "q": the guide's qualifier of a row split
        # in several sectors}
        ["Abbé Groult rue", 14, "1-49", [[1, 1, 49]], "75G16", "75I07", 247],
        ["Berthier bd", 16, "1-13", [[1, 1, 13]], "75G19", "75I09", 254,
         {"g": "ghu-carte-secteurs", "n": "Le guide Psycom 2021 donnait 75G20-21."}]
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
      "kinds": {"overlap": "Quartier attribué à plusieurs secteurs", ...},
      # labels of the structure kinds "kd" (structure_names.STRUCTURE_KINDS)
      "stkinds": {"cmp": "CMP", "hosp": "Hospitalisation complète", ...},
      # glossary of the acronyms of the names (acronyms.py), for the search
      "acronyms": {"CMP": "centre médico-psychologique", ...}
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
import http.server
import json
import sys
import tempfile
import time
from pathlib import Path

import click
from loguru import logger

# Single source of truth of the app version. It is shown in the top bar of
# both pages through site-config.js (window.PSYMAP_CONFIG.version, see
# site_config_js), so bumping it only needs a restart of `serve` or a deploy,
# not a rebuild of web/data.jsonl. "bump" means +0.1.0.
__version__ = "0.996.0"

# The parser modules live next to this script. Added explicitly so that the
# script also works when run with `python -I` (isolated mode drops the
# script directory from sys.path).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from datafile import merge_data, read_data, write_data  # noqa: E402
from street_tables import STREET_SOURCES, add_street_table, read_table  # noqa: E402
from anap_parser import ANAP_SOURCE, SOURCE_KEYS, add_anap, read_moves, read_restored, read_rows, renumber_rows  # noqa: E402
from departments import DEPT_NAMES  # noqa: E402
from pdf_fonts import open_pdf  # noqa: E402
from identity import assign_identities  # noqa: E402
from contact_details import dedupe_numbers  # noqa: E402
from structure_names import tag_kinds  # noqa: E402
from acronyms import expand_keys, expand_names  # noqa: E402
from ghu_parser import ghu_guide_path  # noqa: E402
from hdf_parser import ARRETE_INSEE, CMP_ONLY_DEPTS, HDF_DEPTS, parse_arrete  # noqa: E402
from pdf_sources import PDF_SOURCES, guide_entry, source_path  # noqa: E402
from archive import archive_pending, watch  # noqa: E402
from dom_tables import TABLES as DOM_TABLES, add_dom  # noqa: E402
from finess_parser import FINESS_SOURCE  # noqa: E402
from websites import add_websites, read_websites, website_counts  # noqa: E402
from geocode import accept, add_positions, geocode, geocoded_addresses, read_overrides, read_positions, read_towns, unmatched_overrides, write_positions  # noqa: E402
from commune_checks import cross_check, fill_absent  # noqa: E402
from commune_documents import COMMUNE_TOOLS, arrete_doc, read_check_rows, tool_doc, transcribed_docs  # noqa: E402
from commune_follow import decisive_keys, follow, follow_documents, follow_issues  # noqa: E402
from coverage import TIERS, dept_coverage  # noqa: E402
from ban import BAN_CSV_URL, BAN_SOURCE, STREET_COMMUNES, approx_voies, read_ban_csv, read_extract, write_extract  # noqa: E402
from ban_streets import read_streets, street_names, streets_jsonl, write_streets  # noqa: E402
from ghu_map import APPLIED, GHU_IDS, GHU_SHA256, GHU_URL, MAP_KEY, compare_rows, geojson_key, map_rows, read_geojson, read_polygons, write_polygons  # noqa: E402
from issues import anap_mismatches, finess_unlisted  # noqa: E402
# Module globals of build_data, so the tests can monkeypatch them here.
from paths import ANAP_FILE, ANAP_MOVES_FILE, ANAP_RESTORED_FILE, ARCHIVE_LOG_FILE, BAN_FILE, BAN_STREETS_FILE, FRANCE_FILE, GEOCODE_FILE, GHU_FILE, GEOCODE_OVERRIDES_FILE, OUT_FILE, SOURCES_DIR, STREETS_FILE, STRUCTURE_NOTES_FILE, WEB_DIR, WEBSITES_FILE  # noqa: E402
from site_files import umami_config, site_config_js, SiteHandler, generated_files, served_paths  # noqa: E402
# guide_path and FINESS_PHONE_NOTE are also imported from here by the tests.
from guides import GUIDES, guide_path  # noqa: E402, F401
from source_files import sha256, fetch_bytes, check_pdf, required_pdfs, get_pdf, ensure_pdfs, source_status  # noqa: E402
from official_communes import fetch_official_communes, save_communes, load_communes  # noqa: E402
from guide_entries import add_aliases, CommuneTable, read_guides  # noqa: E402
from sector_assembly import FINESS_PHONE_NOTE, add_hdf, add_sector_cmps, add_structure_notes, read_structure_notes  # noqa: E402, F401
from output_files import split_files  # noqa: E402


@click.group()
def cli() -> None:
    """Build the psymap data from the Psycom mental health guides."""


@cli.command()
@click.option("--force", is_flag=True, help="Download again even if the file exists.")
def download(force: bool) -> None:
    """Download the required PDFs (Psycom guides, GHU Paris guide, regional documents) into data/psycom-guides-sante-mentale."""
    for label, (path, meta) in required_pdfs().items():
        get_pdf(label=label, path=path, meta=meta, force=force)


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
    """Refresh data/ban-voies.csv and data/ban-voies-idf.csv from the Base Adresse Nationale (see ban.py, ban_streets.py)."""
    # The department files (6 to 30 MB each) are only needed to write the
    # extracts: kept in a temporary folder, never in the repository. Every
    # Île-de-France department for the street list, plus those of the
    # communes with a street index.
    voies, streets = [], set()
    with tempfile.TemporaryDirectory() as tmp:
        for dept in sorted(set(GUIDES) | {insee[:2] for insee in STREET_COMMUNES}):
            path = Path(tmp) / f"adresses-{dept}.csv.gz"
            path.write_bytes(fetch_bytes(url=BAN_CSV_URL.format(dept=dept)))
            voies += read_ban_csv(path=path, insee=STREET_COMMUNES)
            if dept in GUIDES:
                streets |= street_names(path)
            path.unlink()
    voies.sort(key=lambda v: v.id)
    write_extract(voies=voies, path=BAN_FILE)
    write_streets(rows=streets, path=BAN_STREETS_FILE)
    logger.info(
        f"wrote {BAN_FILE} ({len(voies)} streets, {sum(len(v.points) for v in voies)} house numbers), "
        f"SHA-256 {sha256(BAN_FILE)}, and {BAN_STREETS_FILE} ({len(streets)} streets), SHA-256 "
        f"{sha256(BAN_STREETS_FILE)}: review the diff, then update ban.BAN_SOURCE (name, edition, sha256, streets_sha256)"
    )


@cli.command("ghu-map")
def ghu_map_cmd() -> None:
    """Write data/ghu-secteurs.csv from the pinned GeoJSON files of the GHU Paris map (see ghu_map.py)."""
    polygons: dict[str, dict] = {}
    for insee in APPLIED:
        for sector, ghu_id in GHU_IDS[insee].items():
            key = geojson_key(ghu_id)
            get_pdf(label=key, path=source_path(key), meta=PDF_SOURCES[key])
            if not source_path(key).exists():
                raise click.ClickException(f"{key}: {source_path(key)} missing (archive_pending): copy the pinned file there")
            polygons.setdefault(insee, {})[sector] = read_geojson(json.loads(source_path(key).read_text(encoding="utf-8")))
    write_polygons(polygons=polygons, path=GHU_FILE)
    logger.info(f"wrote {GHU_FILE} ({sum(map(len, polygons.values()))} sectors), SHA-256 {sha256(GHU_FILE)}: review the diff, then update ghu_map.GHU_SHA256")


@cli.command("ghu-compare")
@click.argument("insee", type=click.Choice(sorted(GHU_IDS)))
@click.option("--dir", "folder", required=True, type=click.Path(file_okay=False, path_type=Path), help="Folder of the GeoJSON files (sector_<id>.json), the missing ones downloaded there 4 s apart.")
def ghu_compare(insee: str, folder: Path) -> None:
    """Print the street index rows of a Paris arrondissement (INSEE code) that the GHU Paris map would change, from web/data.jsonl (see ghu_map.py)."""
    folder.mkdir(parents=True, exist_ok=True)
    polygons = {}
    for sector, ghu_id in GHU_IDS[insee].items():
        path = folder / f"sector_{ghu_id}.json"
        if not path.exists():
            # Gentle with the GHU server: one file at a time.
            time.sleep(4)
            path.write_bytes(fetch_bytes(url=GHU_URL.format(ghu_id)))
        polygons[sector] = read_geojson(json.loads(path.read_text(encoding="utf-8")))
    data = read_data(OUT_FILE)
    print("\n".join(compare_rows(streets=data["streets"], entries=data["communes"], voies=read_extract(BAN_FILE), insee=insee, polygons=polygons)))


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
    # The overrides name the printed structures, the built data has uniform
    # acronyms (acronyms.expand_names).
    wanted = {key for key, _ in geocoded_addresses(data, read_towns(), expand_keys(read_overrides()))}
    # Addresses no longer printed are dropped, so the extract follows the data.
    known = {k: p for k, p in known.items() if k in wanted}
    todo = sorted(k for k in wanted if everything or k not in known)
    logger.info(f"{len(wanted)} addresses, {len(todo)} to geocode")
    for p in geocode(todo):
        known[(p.d, p.a)] = p
    write_positions(known.values())
    placed = sum(accept(p) for p in known.values())
    logger.info(f"wrote {GEOCODE_FILE} ({placed} accepted of {len(known)}): review the diff, then build")


@cli.command("build")
def build_cmd() -> None:
    """Check (or download) the guides, parse them, write web/data.jsonl."""
    build()


def build() -> None:
    """Build web/data.jsonl (see the `build` command)."""
    ensure_pdfs()
    official = load_communes()
    table = CommuneTable(official)
    sectors, units, streets, guides = read_guides(table, official)
    # The Paris arrondissements whose adult sectors follow the GHU Paris
    # map rather than the street index of the guide (ghu_map.py), from the
    # house numbers of the BAN extract (also used below for the streets
    # missing from the indexes). Both checked like the ANAP extract.
    check_pdf(path=BAN_FILE, expected=BAN_SOURCE["sha256"], label="BAN")
    ban_voies = read_extract(BAN_FILE)
    check_pdf(path=GHU_FILE, expected=GHU_SHA256, label="GHU map")
    streets, ghu_stats = map_rows(streets=streets, entries=table.entries, voies=ban_voies, polygons=read_polygons(GHU_FILE))
    guides[MAP_KEY] = guide_entry(MAP_KEY)
    for insee, st in ghu_stats.items():
        logger.info(
            f"GHU map, {insee}: {st['changed']} of {st['rows']} index rows change sector ({st['split']} split, "
            f"{st['kept']} kept without BAN number), BAN numbers moved: "
            f"{ {f'{a} -> {b}': n for (a, b), n in st['moved'].items() if a != b} }"
        )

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
        for key in sorted(dom.keys):
            guides[key] = guide_entry(key)
    france_codes |= add_dom(entries=table.entries, sectors=sectors)
    # The cities of these departments whose sector depends on the street,
    # from the tools of their hospitals (street_tables): street rows of
    # france.jsonl in place of the ANAP parts of the commune.
    france_streets = []
    for key, src in STREET_SOURCES.items():
        check_pdf(path=src["file"], expected=src["sha256"], label=key)
        france_streets += add_street_table(key=key, rows=read_table(src["file"]), entries=table.entries, sectors=sectors)
        guides[key] = {k: src[k] for k in SOURCE_KEYS}
    logger.info(f"street tables: {len(france_streets)} streets of {len(STREET_SOURCES)} cities")
    issues, finess_rows = add_sector_cmps(
        sectors=sectors, codes=france_codes, guides=guides, entries=table.entries, renumbered=renumbered, doc=hdf_doc, moves=anap_moves
    )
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
    # The official documents giving the sector of each commune
    # (commune_documents.py), as (key, doc, partial): the arrêté of the Nord,
    # Pas-de-Calais and Somme, whose ANAP communes do not come from it, the
    # lists of data/commune-checks.csv and the commune search tools
    # (COMMUNE_TOOLS, by key: their files are read in any order). A list,
    # not a dict: a key can be both a list and a tool (chu-montpellier-mpea:
    # a hospital row for Montpellier, the MPEA tool for the other communes),
    # each cross-checked on its own.
    checks = [("hdf-arrete", hdf_doc, False)]
    for key, doc in transcribed_docs(read_check_rows(), table.entries).items():
        guides.setdefault(key, guide_entry(key))
        checks.append((key, doc, True))
    for key, tool in sorted(COMMUNE_TOOLS.items()):
        check_pdf(path=tool["file"], expected=tool["sha256"], label=key)
        guides[key] = {k: tool[k] for k in SOURCE_KEYS}
        checks.append((key, tool_doc(read_table(tool["file"]), table.entries, tool), tool["partial"]))
    # The rows of each source, both docs of a key merged: one source.
    docs: dict[str, dict] = {}
    for key, doc, _ in checks:
        for insee, kinds in doc.items():
            for kind, rows in kinds.items():
                docs.setdefault(key, {}).setdefault(insee, {}).setdefault(kind, []).extend(rows)
    # Where two of them, or a decisive one newer than the reference, agree
    # on another sector than the reference's, the commune takes it, before
    # the cross-check, which then confirms it with them.
    followed = follow_documents(entries=table.entries, docs=docs, sectors=sectors, decisive=decisive_keys(PDF_SOURCES | COMMUNE_TOOLS), guides=guides)
    follow(entries=table.entries, followed=followed)
    issues += follow_issues(followed=followed, guides=guides)
    for key, doc, partial in checks:
        issues += cross_check(entries=table.entries, key=key, doc=doc, guides=guides, partial=partial)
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
    voies = approx_voies(voies=ban_voies, streets=streets, entries=table.entries)
    guides["ban"] = {k: BAN_SOURCE[k] for k in SOURCE_KEYS}
    logger.info(f"BAN: {len(voies)} streets absent from the indexes, with their nearest indexed streets")

    logger.info(f"GHU Paris: aliases for {add_aliases(sectors, ghu_guide_path())} Paris structures")

    # After the aliases, which do not count, and on the sorted sectors so the
    # group numbers follow the order of the data file.
    sectors = dict(sorted(sectors.items()))
    logger.info(f"{dedupe_numbers([*sectors.values(), *units])} phone or fax numbers listed twice in a structure, dropped")
    groups = assign_identities(sectors=sectors, units=units)
    logger.info(f"{groups} groups of structures printed several times (key \"k\")")
    # The notes of data/structure-notes.csv, after the identities: the
    # phones of a newer page replace the printed ones in every copy.
    structure_notes = read_structure_notes()
    if refused := add_structure_notes(sectors, units, structure_notes):
        raise click.ClickException(f"rows of {STRUCTURE_NOTES_FILE.name} naming no single structure or not quoting a replaced phone: {refused}")
    guides |= {n["source"]: guide_entry(n["source"]) for n in structure_notes.values() if n["source"]}

    # The websites of the sectors and of their structures (websites.py).
    wrong = add_websites(sectors, read_websites())
    if wrong:
        raise click.ClickException(f"rows of {WEBSITES_FILE.name} matching nothing: {wrong}")
    logger.info(f"websites: {website_counts(sectors)} sectors")

    # GPS positions of the structures, from the geocoded addresses (geocode.py).
    # read_towns reads the communes that load_communes just saved.
    overrides = read_overrides()
    wrong = unmatched_overrides({"sectors": sectors, "units": units}, overrides)
    if wrong:
        raise click.ClickException(f"rows of {GEOCODE_OVERRIDES_FILE.name} matching no structure: {wrong}")
    placed = add_positions({"sectors": sectors, "units": units}, read_positions(), read_towns(), overrides)
    logger.info(f"positions of the structures with an address: {placed}")
    if placed["missing"]:
        logger.warning(f"{placed['missing']} addresses missing from {GEOCODE_FILE.name}: run fetch-geocode, then build")

    # Uniform acronyms, « CMP (centre médico-psychologique) Javel », once
    # every lookup by printed name is done (notes, websites, overrides),
    # then the kinds, read from these names.
    logger.info(f"{expand_names([*sectors.values(), *units])} structure names with uniform acronyms")
    logger.info(f"{tag_kinds([*sectors.values(), *units])} structures tagged with a kind (key \"kd\")")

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

    files = split_files(
        entries=table.entries, sectors=sectors, units=units, streets=streets, france_streets=france_streets, voies=voies,
        issues=issues, coverage=coverage, guides=guides, local=local, france_codes=france_codes,
    )
    for path, data in files.items():
        write_data(data, path)
        logger.info(
            f"wrote {path} ({path.stat().st_size // 1024} KiB): {len(data['sectors'])} sectors, {len(data['units'])} units, "
            f"{len(data['communes'])} communes, {len(data['streets'])} streets, {len(data['issues'])} issues"
        )

    # Street list of the Île-de-France search (ban_streets.py), from the
    # second BAN extract, checked like the first.
    check_pdf(path=BAN_STREETS_FILE, expected=BAN_SOURCE["streets_sha256"], label="BAN streets")
    text = streets_jsonl(rows=read_streets(BAN_STREETS_FILE), communes=table.entries)
    STREETS_FILE.write_text(text, encoding="utf-8")
    logger.info(f"wrote {STREETS_FILE} ({STREETS_FILE.stat().st_size // 1024} KiB): {text.count(chr(10))} street names")


@cli.command("site-config")
def site_config_cmd() -> None:
    """Print site-config.js (umami analytics settings) to stdout."""
    click.echo(site_config_js(__version__), nl=False)


@cli.command("generate")
@click.option("--out", "out_dir", required=True, type=click.Path(file_okay=False, path_type=Path), help="Folder to write into (not web/), published together with web/.")
def generate_cmd(out_dir: Path) -> None:
    """Write site-config.js, changelog.json, llms.txt, md/ and, with analytics, the pages with their CSP into a folder."""
    if out_dir.resolve() == WEB_DIR.resolve():
        # Deploy-time output: written into web/ the files would show up as
        # untracked (or modified, for the pages) in git.
        raise click.ClickException("write the files outside web/ (deploy.sh uses a staging folder)")
    files = generated_files(__version__)
    for rel, (_, body) in files.items():
        path = out_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    logger.info(f"{len(files)} files written to {out_dir}")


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
    handler = functools.partial(SiteHandler, directory=str(WEB_DIR), generated=served_paths(generated_files(__version__)))
    with http.server.ThreadingHTTPServer((host, port), handler) as httpd:
        logger.info(f"serving {WEB_DIR} on http://{host}:{port}/")
        httpd.serve_forever()


if __name__ == "__main__":
    cli()
