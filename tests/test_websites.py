"""
The websites of the sectors and structures (data/websites.csv, websites.py):
the checks of the file on its own, how the rows land on the sector records,
and the real file against the built sectors.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from websites import Website, add_websites, read_websites, website_counts  # noqa: E402

HEADER = "code,structure,url,note\n"


def write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "websites.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_read_websites(tmp_path: Path) -> None:
    rows = read_websites(write(tmp_path, '29G10,CMP A,https://a.fr/,\n29G11,,,"searched, none"\n'))
    assert rows == [Website("29G10", "CMP A", "https://a.fr/", ""), Website("29G11", "", "", "searched, none")]


@pytest.mark.parametrize(
    ("body", "error"),
    [
        ("29G10,,ftp://a.fr/,\n", "not an http"),
        ("29G10,,javascript:alert(1),\n", "not an http"),
        ("29G10,CMP A,,\n", "needs a URL"),
        ("29G10,,https://a.fr/,\n29G10,,https://a.fr/,\n", "listed twice"),
        ("29G10,CMP A,https://a.fr/,\n29G10,CMP A,https://b.fr/,\n", "listed twice"),
        ("29G10,,https://a.fr/,\n29G10,,,\n", "empty sector row"),
    ],
)
def test_read_websites_refuses(tmp_path: Path, body: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        read_websites(write(tmp_path, body))


def sectors() -> dict[str, dict]:
    return {
        "29G10": {"st": [{"n": "CMP A"}, {"n": "CMP B"}]},
        "29G11": {"st": [{"n": "CMP C"}]},
        "29G12": {"st": []},
    }


def test_add_websites_and_counts() -> None:
    s = sectors()
    errors = add_websites(
        s,
        [
            Website("29G10", "CMP A", "https://a.fr/", ""),
            Website("29G11", "", "", ""),
        ],
    )
    assert errors == []
    assert s["29G10"]["st"] == [{"n": "CMP A", "w": "https://a.fr/"}, {"n": "CMP B"}]
    assert "w" not in s["29G10"]
    assert s["29G11"]["w"] == ""
    assert website_counts(s) == {"found": 1, "none": 1, "unsearched": 1}


def test_a_structure_url_beats_an_empty_sector_row() -> None:
    """A sector searched as a whole but with one CMP page counts as found."""
    s = sectors()
    add_websites(s, [Website("29G10", "", "", ""), Website("29G10", "CMP B", "https://b.fr/", "")])
    assert website_counts(s) == {"found": 1, "none": 0, "unsearched": 2}


def test_a_sector_of_several_etablissements_has_one_url_each(tmp_path: Path) -> None:
    """11G05 (CH de Limoux or CH de Narbonne, depending on the commune):
    one sector row per établissement, a list of URLs on the sector."""
    rows = read_websites(write(tmp_path, "29G10,,https://a.fr/,\n29G10,,https://b.fr/,\n29G10,,https://c.fr/,\n29G11,,https://d.fr/,\n"))
    s = sectors()
    assert add_websites(s, rows) == []
    assert s["29G10"]["w"] == ["https://a.fr/", "https://b.fr/", "https://c.fr/"]
    assert s["29G11"]["w"] == "https://d.fr/"
    assert website_counts(s) == {"found": 2, "none": 0, "unsearched": 1}


def test_add_websites_reports_rows_matching_nothing() -> None:
    errors = add_websites(
        sectors(),
        [Website("99G99", "", "https://a.fr/", ""), Website("29G10", "CMP Z", "https://z.fr/", "")],
    )
    assert errors == ["99G99: no such sector", "29G10 'CMP Z': no such structure"]


def test_the_real_file_reads() -> None:
    """The build checks the rows against the sectors; here only the file."""
    assert read_websites()
