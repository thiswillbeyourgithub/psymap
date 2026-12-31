"""
Tests of parser/llm_pages.py, the Markdown pages for AI assistants, built
from the real web/data.jsonl (skipped until it is built, see conftest.py).

Written with Claude Code.
"""

import re

import pytest

from llm_pages import esc_cell, render_pages, source_link

# Links between the pages are root-relative; any other target is external.
LOCAL_LINK_RE = re.compile(r"\]\((/[^)\s]*)\)")


@pytest.fixture(scope="module")
def pages(data: dict) -> dict[str, str]:
    names = {"75": "Paris", "60": "Oise", "02": "Aisne"}
    return render_pages(data=data, dept_names=names, experimental={"60", "02"})


def test_every_commune_and_sector_has_a_page(pages: dict, data: dict) -> None:
    assert {f"md/commune/{c['insee']}.md" for c in data["communes"]} <= set(pages)
    assert {f"md/secteur/{code}.md" for code in data["sectors"]} <= set(pages)


def test_local_links_resolve(pages: dict) -> None:
    """An agent following a link never lands on a 404: every root-relative
    link names a generated page, the data dump or the app itself."""
    targets = set(pages) | {"data.jsonl", "france.jsonl", ""}
    broken = {(path, link) for path, text in pages.items() for link in LOCAL_LINK_RE.findall(text) if link[1:] not in targets}
    assert not broken, sorted(broken)[:5]


def test_llms_txt_lists_departments(pages: dict) -> None:
    text = pages["llms.txt"]
    assert text.startswith("# psymap\n")
    assert "[60 Oise](/md/departement/60.md) (expérimental)" in text
    assert "[75 Paris](/md/departement/75.md)\n" in text
    assert "[data.jsonl](/data.jsonl)" in text


def test_paris_street_table(pages: dict) -> None:
    """Paris 15e is split by street only: its page is a street table whose
    sector cells link to the sector pages (index of the 75 guide, p. 284)."""
    text = pages["md/commune/75115.md"]
    assert "| Lecourbe rue | 1-243 | [75G14](/md/secteur/75G14.md) | [75I07](/md/secteur/75I07.md) | [284](" in text


def test_hdf_commune_cites_both_pages(pages: dict) -> None:
    """The arrêté gives the adult and child sectors of Beauvais on pages 38
    and 122 (see tests/test_data.py test_known_hdf_communes)."""
    text = pages["md/commune/60057.md"]
    assert "adulte [60G01](/md/secteur/60G01.md), enfant [60I02](/md/secteur/60I02.md)" in text
    assert "#page=38)" in text and "#page=122)" in text


def test_sector_page_lists_its_communes(pages: dict) -> None:
    text = pages["md/secteur/60G01.md"]
    assert "1 rue des Filatures, 60000 Beauvais" in text
    assert "- [Beauvais](/md/commune/60057.md)" in text


def test_sector_page_names_like_the_app(pages: dict) -> None:
    """The pages read the built names, so they show the same uniform
    acronyms as the app (acronyms.expand_names)."""
    text = pages["md/secteur/75G16.md"]
    assert "CMP (centre médico-psychologique) Javel" in text and "CMP Javel" not in text


def test_commune_without_sector(pages: dict) -> None:
    """Hargicourt has no adult row in the arrêté (tests/test_data.py
    ABSENT_FROM_GUIDES): its page says so instead of being empty."""
    assert "Commune absente des sources" in pages["md/commune/02370.md"]


def test_esc_cell() -> None:
    assert esc_cell("1-49 | 2-50\nbis") == "1-49 \\| 2-50 bis"


def test_source_link_adds_the_archived_copy() -> None:
    # Mirror of the sourceLink test of tests/test_common.mjs: a PDF with an
    # "archive" (Wayback Machine copy) gets the same page of that copy.
    data = {"guides": {"75": {"title": "Paris", "edition": "2021", "url": "https://x.test/g.pdf", "archive": "https://web.archive.org/web/1id_/https://x.test/g.pdf"}}}
    assert source_link(data, "75", 12) == (
        "[source : guide Paris 2021, page 12](https://x.test/g.pdf#page=12)"
        " ([copie archivée](https://web.archive.org/web/1id_/https://x.test/g.pdf#page=12))"
    )
    del data["guides"]["75"]["archive"]
    assert source_link(data, "75", 12) == "[source : guide Paris 2021, page 12](https://x.test/g.pdf#page=12)"


def test_source_link_web_page() -> None:
    # Mirror of the web page sourceLink test of tests/test_common.mjs: page 0, no "#page=".
    data = {"guides": {"p": {"name": "page EPSAN", "url": "https://a.fr/s.html", "archive": "https://web.archive.org/web/1id_/https://a.fr/s.html"}}}
    assert source_link(data, "p", 0) == (
        "[source : page EPSAN](https://a.fr/s.html) ([copie archivée](https://web.archive.org/web/1id_/https://a.fr/s.html))"
    )


def test_issues_section() -> None:
    """An issue is listed on the page of its commune with its source, and
    not on the pages of its sectors (issues.place_issues)."""
    from llm_pages import render_commune, render_secteur

    data = {
        "guides": {"chgm-cmp": {"name": "dépliant", "url": "https://x/d.pdf"}},
        "sectors": {"31G04": {"d": "31", "g": "chgm-cmp", "page": 2, "att": "", "own": True, "shared": [], "st": []}},
        "issues": [{"kind": "overlap", "d": "31", "insee": ["31555"], "codes": ["31G04"], "text": "Quartier X.", "src": [["chgm-cmp", 2, "Quartiers"]]}],
    }
    commune = {"d": "31", "name": "Toulouse", "insee": "31555", "cp": ["31000"], "parts": [], "streets": False}
    assert "- Quartier X. [Quartiers : dépliant, page 2](https://x/d.pdf#page=2)" in render_commune(commune, [], data)
    assert "Quartier X." not in render_secteur("31G04", data, [], [])


def test_commune_cites_its_cross_check(france: dict) -> None:
    """An ANAP commune confirmed by the HdF arrêté (commune_checks.py "chk")
    links the arrêté pages next to the map: Amiens."""
    from llm_pages import render_commune

    amiens = next(c for c in france["communes"] if c["insee"] == "80021")
    text = render_commune(amiens, [], france)
    (line,) = [x for x in text.splitlines() if x.startswith("- Recoupement : ")]
    assert "[secteur adulte confirmé par : arrêté ARS Hauts-de-France" in line and "[secteur enfant confirmé par : " in line


def test_part_cites_its_own_source() -> None:
    """A part with its own "g" cites that source, not the commune's, as
    partSources of web/results.js does: Lomme, an ANAP part of Lille, whose
    commune cites the street tool (street_tables)."""
    from llm_pages import render_commune

    data = {
        "guides": {
            "anap": {"name": "carte ANAP", "link": "https://anap.test/?c={}", "at": "commune {}"},
            "rues": {"name": "outil rues", "link": "https://rues.test/?r={}", "at": "rue {}"},
        },
        "sectors": {},
    }
    lille = {
        "d": "59", "name": "Lille", "insee": "59350", "cp": ["59000"], "streets": True, "g": "rues",
        "parts": [{"label": "Lille (ancienne commune Lomme)", "part": "ancienne commune Lomme", "a": "59G20", "c": "59I04", "page": "59355", "g": "anap"}],
    }
    text = render_commune(lille, [], data)
    assert "[source : carte ANAP, commune 59355](https://anap.test/?c=59355)" in text
    assert "rues.test" not in text
