"""
Shared pytest setup.

The parser modules import each other as top-level modules
("from pdf_layout import ...") because build_data.py is run as a plain
script (`python parser/build_data.py`), so the parser directory is put on
sys.path here instead of turning it into a package.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "parser"))

from paths import COMMUNES_FILE, FRANCE_FILE, OUT_FILE as DATA_FILE  # noqa: E402


@pytest.fixture(scope="session")
def data() -> dict:
    """The built web/data.jsonl, read back as a dict (see parser/datafile.py).

    The file is generated, not committed: tests that need it are skipped
    until `python parser/build_data.py build` has run.
    """
    if not DATA_FILE.exists():
        pytest.skip("web/data.jsonl not built, run `python parser/build_data.py build`")
    from datafile import read_data

    return read_data(DATA_FILE)


@pytest.fixture(scope="session")
def france() -> dict:
    """The built web/france.jsonl (the ANAP departments, loaded by the app
    only in the experimental "Toute la France" zone), skipped until built
    like data.jsonl."""
    if not FRANCE_FILE.exists():
        pytest.skip("web/france.jsonl not built, run `python parser/build_data.py build`")
    from datafile import read_data

    return read_data(FRANCE_FILE)


@pytest.fixture(scope="session")
def official() -> list[dict]:
    """Official communes (data/geo-api-communes.json)."""
    return json.loads(COMMUNES_FILE.read_text(encoding="utf-8"))
