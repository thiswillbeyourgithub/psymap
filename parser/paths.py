"""
Locations of the files psymap reads and writes, defined once for every
parser module and the tests.

The parser modules are run as plain scripts (`python parser/build_data.py`,
`uv run parser/ghu_parser.py`), so this is a top-level module imported as
`from paths import ...`, like the other parser modules.

Constants
---------
ROOT : Path
    Repository root (the parent of parser/).
PDF_DIR : Path
    Git-ignored directory holding the downloaded PDFs: the Psycom guides and
    the optional GHU Paris guide.
COMMUNES_FILE : Path
    Versioned local copy of the official communes (geo.api.gouv.fr).
ANAP_FILE : Path
    Versioned extract of the ANAP map of the psychiatric sectors of France
    (one row per commune, written by fetch_anap.py, read by anap_parser.py).
ANAP_MOVES_FILE : Path
    Versioned table of the INSEE codes of ANAP_FILE that are no longer
    communes, with the current commune(s) they became part of (fetch_anap.py).
ANAP_RESTORED_FILE : Path
    Versioned table of the current communes absent from ANAP_FILE because
    they were split back out of a commune the map still lists (fetch_anap.py).
BAN_FILE : Path
    Versioned extract of the Base Adresse Nationale: the house numbers of
    the communes with a street index, for the approximate sectors of the
    streets missing from the index (ban.py, written by `build_data.py
    fetch-ban`).
BAN_STREETS_FILE : Path
    Versioned extract of the Base Adresse Nationale: every street of the
    Île-de-France departments with its commune, for the completion and
    suggestions of the search (ban_streets.py, written by `build_data.py
    fetch-ban`).
GHU_FILE : Path
    Versioned polygons of the adult sectors of the Paris arrondissements
    that follow the map of the GHU Paris rather than the street index
    (ghu_map.py, written by `build_data.py ghu-map`).
GEOCODE_FILE : Path
    Versioned table of the addresses of the structures with their GPS
    position from the BAN geocoder (geocode.py, written by `build_data.py
    fetch-geocode`).
GEOCODE_OVERRIDES_FILE : Path
    Versioned table of the geocoder queries that replace the printed
    address of a few structures (geocode.py).
FINESS_FILE : Path
    Versioned extract of the FINESS directory: its CMPs and CATTPs with
    address and phone (written by fetch_finess.py, read by finess_parser.py).
FINESS_NOTES_FILE : Path
    Versioned table of the notes on a FINESS unit that an official page
    places in another sector or age, or gives another address or phone
    (finess_parser.read_notes).
STRUCTURE_NOTES_FILE : Path
    Versioned table of the notes on a structure of a Psycom guide or of the
    F2RSM annuaire that an older or same-dated official page gives another
    address or phone, or whose phones a newer page giving only phones
    replaces, or phones reported by someone working there
    (sector_assembly.read_structure_notes), keyed by sector code,
    name and, for one of several structures of that name, address.
ACRONYMS_FILE : Path
    Versioned glossary of the acronyms written « CMP (centre
    médico-psychologique) » in the structure names (acronyms.read_acronyms).
SOURCES_DIR : Path
    Versioned directory of the downloaded documents other than the Psycom
    guides, one JSON file per department (read by pdf_sources.py).
TRANSCRIBED_CMPS_DIR : Path
    Versioned tables of the CMPs transcribed by hand from hospital web pages
    and small PDFs, one CSV per department of the sector codes (read by
    transcribed_cmps.py, each row checked against its page by the tests).
COMMUNE_CHECKS_FILE : Path
    Versioned table of the communes of a sector transcribed by hand from
    official documents, to cross-check the ANAP map (commune_documents.py, each
    name checked against its page by the tests).
COMMUNE_TOOLS_DIR : Path
    Versioned directory of the commune search tools of hospitals, one JSON
    file per department, multi.json for those of several (read by
    commune_documents.read_commune_tools).
COMMUNE_TOOL_TABLES_FILE : Path
    Versioned JSON of the tables several commune tools share, named by the
    "include" field of their entries (read by commune_documents.py).
WEBSITES_FILE : Path
    Versioned table of the websites of the sectors and of their structures
    (read by websites.py).
TOURS_STREETS_FILE : Path
    Versioned table of the streets of Tours with the CMP the CHRU sectorization
    tool gives for each (written by fetch_tours_streets.py, read by
    street_tables).
TOULOUSE_STREETS_FILE : Path
    Versioned table of the street segments of Toulouse, adult and child,
    with their CMP id in the CH Gérard Marchant tool (written by
    fetch_toulouse_streets.py, read by street_tables).
LEMANS_STREETS_FILE : Path
    Versioned table of the streets of Le Mans with the adult and child CMPs
    the EPSM de la Sarthe search tool gives for each (written by
    fetch_lemans_streets.py, read by street_tables).
ORLEANS_STREETS_FILE : Path
    Versioned table of the streets of Orléans with the adult and child CMPs
    the EPSM du Loiret search tool gives for each (written by
    fetch_orleans_streets.py, read by street_tables).
LILLE_STREETS_FILE, ROUBAIX_STREETS_FILE : Path
    Versioned tables of the streets of Lille and of Roubaix with the adult
    and child CMPs the GHT Psychiatrie Nord - Pas-de-Calais search tool
    gives for each (written by fetch_lille_streets.py, read by
    street_tables).
GHT_NPDC_TOWNS_FILE : Path
    Versioned table of the towns of the GHT Psychiatrie Nord - Pas-de-Calais
    search tool with their adult and child CMPs (written by
    fetch_lille_streets.py --towns).
TARBES_STREETS_FILE : Path
    Versioned table of the streets of Tarbes with the pole the Hôpitaux de
    Lannemezan search field gives for each (written by
    fetch_tarbes_streets.py, read by street_tables).
MULHOUSE_STREETS_FILE, STRASBOURG_STREETS_FILE, COLMAR_STREETS_FILE : Path
    Versioned tables of the streets of Mulhouse, Strasbourg and Colmar with
    the adult service the CH de Rouffach search fields send each to
    (written by fetch_rouffach_streets.py, read by street_tables).
REIMS_STREETS_FILE : Path
    Versioned table of the streets of Reims with their canton and adult
    sector in the EPSM de la Marne list (written by fetch_reims_streets.py,
    read by street_tables).
NANCY_STREETS_FILE : Path
    Versioned table of the streets of Nancy with the adult CMP the CPN
    search tool gives for each (written by fetch_nancy_streets.py, read by
    street_tables).
ROUEN_STREETS_FILE : Path
    Versioned table of the streets of Rouen with their child and adult
    sectors in the CH du Rouvray list (written by fetch_rouen_streets.py,
    read by street_tables).
DIJON_STREETS_FILE : Path
    Versioned table of the streets of Dijon with the adult and child CMPs
    whose pages on the PTSM 21 site list them (written by
    fetch_dijon_streets.py, read by street_tables).
GRENOBLE_STREETS_FILE : Path
    Versioned table of the streets of Grenoble with their adult CMP in the
    CH Alpes-Isère list (written by fetch_grenoble_streets.py, read by
    street_tables).
ARCHIVE_LOG_FILE : Path
    Git-ignored markdown log of the web pages of SOURCES_DIR still waiting
    for their Wayback capture (written by `build_data.py archive`, see
    archive.py).
WEB_DIR : Path
    The static web app, served or published as is.
CHANGELOG_DIR : Path
    Release notes, one docs/changelog/<version>/fr.md per version
    (changelog.py), served as changelog.json.
OUT_FILE : Path
    The generated data file of the web app (see datafile.py).
FRANCE_FILE : Path
    The generated data file of the other departments (ANAP map), same
    format, loaded by the app only in the zone "Toute la France".
STREETS_FILE : Path
    The generated street list of the Île-de-France search (ban_streets.py),
    loaded by the app on the first search that needs it.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "psycom-guides-sante-mentale"
COMMUNES_FILE = ROOT / "data" / "geo-api-communes.json"
ANAP_FILE = ROOT / "data" / "anap-zones.csv"
ANAP_MOVES_FILE = ROOT / "data" / "anap-insee-moves.csv"
ANAP_RESTORED_FILE = ROOT / "data" / "anap-insee-restored.csv"
BAN_FILE = ROOT / "data" / "ban-voies.csv"
BAN_STREETS_FILE = ROOT / "data" / "ban-voies-idf.csv"
GHU_FILE = ROOT / "data" / "ghu-secteurs.csv"
GEOCODE_FILE = ROOT / "data" / "geocoded-addresses.csv"
GEOCODE_OVERRIDES_FILE = ROOT / "data" / "geocode-overrides.csv"
FINESS_FILE = ROOT / "data" / "finess-cmp.csv"
FINESS_NOTES_FILE = ROOT / "data" / "finess-notes.csv"
STRUCTURE_NOTES_FILE = ROOT / "data" / "structure-notes.csv"
ACRONYMS_FILE = ROOT / "data" / "acronyms.csv"
SOURCES_DIR = ROOT / "data" / "sources"
TRANSCRIBED_CMPS_DIR = ROOT / "data" / "transcribed-cmps"
COMMUNE_CHECKS_FILE = ROOT / "data" / "commune-checks.csv"
COMMUNE_TOOLS_DIR = ROOT / "data" / "commune-tools"
COMMUNE_TOOL_TABLES_FILE = ROOT / "data" / "commune-tool-tables.json"
WEBSITES_FILE = ROOT / "data" / "websites.csv"
TOURS_STREETS_FILE = ROOT / "data" / "streets-tours.csv"
TOULOUSE_STREETS_FILE = ROOT / "data" / "streets-toulouse.csv"
LEMANS_STREETS_FILE = ROOT / "data" / "streets-lemans.csv"
ORLEANS_STREETS_FILE = ROOT / "data" / "streets-orleans.csv"
LILLE_STREETS_FILE = ROOT / "data" / "streets-lille.csv"
ROUBAIX_STREETS_FILE = ROOT / "data" / "streets-roubaix.csv"
GHT_NPDC_TOWNS_FILE = ROOT / "data" / "towns-ght-npdc.csv"
TARBES_STREETS_FILE = ROOT / "data" / "streets-tarbes.csv"
MULHOUSE_STREETS_FILE = ROOT / "data" / "streets-mulhouse.csv"
STRASBOURG_STREETS_FILE = ROOT / "data" / "streets-strasbourg.csv"
COLMAR_STREETS_FILE = ROOT / "data" / "streets-colmar.csv"
REIMS_STREETS_FILE = ROOT / "data" / "streets-reims.csv"
NANCY_STREETS_FILE = ROOT / "data" / "streets-nancy.csv"
DIJON_STREETS_FILE = ROOT / "data" / "streets-dijon.csv"
ROUEN_STREETS_FILE = ROOT / "data" / "streets-rouen.csv"
GRENOBLE_STREETS_FILE = ROOT / "data" / "streets-grenoble.csv"
ARCHIVE_LOG_FILE = ROOT / "pending-archive.local.md"
WEB_DIR = ROOT / "web"
CHANGELOG_DIR = ROOT / "docs" / "changelog"
OUT_FILE = WEB_DIR / "data.jsonl"
FRANCE_FILE = WEB_DIR / "france.jsonl"
STREETS_FILE = WEB_DIR / "streets-idf.jsonl"


def commune_tool_file(name: str) -> Path:
    """
    Versioned table data/communes-<name>.csv of the communes with the CMPs a
    hospital search tool gives for each age, written by
    parser/fetch_<name>_communes.py and read through commune_documents.COMMUNE_TOOLS.

    >>> commune_tool_file("pp33").relative_to(ROOT).as_posix()
    'data/communes-pp33.csv'
    """
    return ROOT / "data" / f"communes-{name}.csv"
