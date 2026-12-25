"""
The commune lists transcribed by hand (data/commune-checks.csv,
commune_checks.read_check_rows): every name must be found on its page of the
pinned copy of its document, and resolve to one commune of its department.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from commune_checks import COMMUNE_TOOLS, SHOWN, cross_check, read_check_rows, spell_names  # noqa: E402
from communes import normalize_name  # noqa: E402
from pdf_sources import PDF_SOURCES, source_path  # noqa: E402
from transcribed_cmps import source_page_text  # noqa: E402

ROWS = read_check_rows()
PAGES = sorted({(r.source, r.page) for r in ROWS})


def test_sources_are_known() -> None:
    assert not {r.source for r in ROWS} - set(PDF_SOURCES)


@pytest.mark.parametrize(("key", "page"), PAGES)
def test_names_are_on_their_page(key: str, page: int) -> None:
    if not source_path(key).exists():
        pytest.skip(f"{key} not downloaded")
    raw = source_page_text(key, page)
    # A name cut at a line end ("Tré-" then "dion") is read both ways, and so
    # is the "tt" ligature some fonts extract as "Ʃ" ("SoƩeville").
    joined = raw.replace(chr(173), '').replace('-' + chr(10), '').replace('\u01a9', 'tt')
    text = f" {normalize_name(raw)} {normalize_name(joined)} "
    # Some text layers break words with stray spaces ("Chiss ey en Morv an"):
    # a name is also found when its letters follow each other, spaces ignored.
    squashed = text.replace(" ", "")

    def on_page(name: str) -> bool:
        norm = normalize_name(name.partition("=")[0])
        return f" {norm} " in text or norm.replace(" ", "") in squashed

    missing = [(r.code, n) for r in ROWS if (r.source, r.page) == (key, page) for n in r.communes if not on_page(n)]
    assert not missing


def test_spell_names() -> None:
    names = [f"C{i}" for i in range(SHOWN + 2)]
    assert spell_names(names[:1]) == "C0"
    assert spell_names(names[:3]) == "C0, C1 et C2"
    assert spell_names(names[:SHOWN + 1]).endswith(f" et C{SHOWN}")
    assert spell_names(names).endswith(" et 2 autres")


def test_guide_communes_are_checked() -> None:
    """An Île-de-France commune (parts of its Psycom guide, no "g") is checked
    against the guide, not skipped, and its disagreement names the guide."""
    guides = {"doc": {"name": "page du CH"}, "78": {"title": "Yvelines", "edition": "2026"}}
    part = {"label": "Ablis", "part": "", "a": "78G16", "c": "78I05", "page": 103, "pc": 140}
    entries = [{"insee": "78003", "name": "Ablis", "d": "78", "parts": [part]}]
    doc = {"78003": {"a": [("78G16", 2)], "c": [("78I04", 2)]}}
    issues = cross_check(entries=entries, key="doc", doc=doc, guides=guides, partial=True)
    assert entries[0]["chk"] == [["a", "doc", 2]]
    assert len(issues) == 1
    assert "78I05 selon « guide Yvelines 2026 »" in issues[0]["text"]
    assert issues[0]["src"][1] == ["78", 140, "Secteur enfant"]


@pytest.mark.parametrize("key", sorted(COMMUNE_TOOLS))
def test_tool_cmps_are_sectors_of_their_department(key: str, france: dict) -> None:
    """Every sector a CMP of a commune search tool stands for exists, in the
    tool's department or given by the map to communes of it (the CH de
    Lannemezan's 65G04 to the Comminges, in the Haute-Garonne)."""
    tool = COMMUNE_TOOLS[key]
    near = {p[k] for e in france["communes"] if e["d"] in tool["depts"] for p in e["parts"] for k in "ac" if p.get(k)}
    assert not {
        n: c
        for n, c in tool["cmps"].items()
        if c is not None and (c not in france["sectors"] or (france["sectors"][c]["d"] not in tool["depts"] and c not in near))
    }
