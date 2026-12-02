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


DATA_FILE = ROOT / "web" / "data.jsonl"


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
def official() -> list[dict]:
    """Official IDF communes (data/geo-api-communes-idf.json)."""
    return json.loads((ROOT / "data" / "geo-api-communes-idf.json").read_text(encoding="utf-8"))
