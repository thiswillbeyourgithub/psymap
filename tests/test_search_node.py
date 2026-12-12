"""
Run the JavaScript tests (tests/*.mjs: search engine, shared page helpers)
from pytest, so that a single `pytest` runs everything. Skipped when node is
not installed or web/data.jsonl and web/france.jsonl are not built (the JS
tests load them).
"""

import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE.parent / "web" / "data.jsonl"
FRANCE_FILE = HERE.parent / "web" / "france.jsonl"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.skipif(not DATA_FILE.exists() or not FRANCE_FILE.exists(), reason="web/data.jsonl or web/france.jsonl not built")
def test_search_js() -> None:
    proc = subprocess.run(
        ["node", "--test", *map(str, sorted(HERE.glob("*.mjs")))],
        capture_output=True,
        text=True,
        timeout=600,
    )
    # TAP output: only the failing tests are worth showing.
    failures = [ln for ln in proc.stdout.splitlines() if ln.startswith("not ok") or "error:" in ln]
    assert proc.returncode == 0, "\n".join(failures) or proc.stdout[-3000:] + proc.stderr[-3000:]
