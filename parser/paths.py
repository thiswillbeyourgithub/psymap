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
    Versioned local copy of the official IDF communes (geo.api.gouv.fr).
WEB_DIR : Path
    The static web app, served or published as is.
OUT_FILE : Path
    The generated data file of the web app (see datafile.py).
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "psycom-guides-sante-mentale"
COMMUNES_FILE = ROOT / "data" / "geo-api-communes-idf.json"
WEB_DIR = ROOT / "web"
OUT_FILE = WEB_DIR / "data.jsonl"
