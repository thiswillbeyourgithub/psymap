"""
Tests of parser/changelog.py, the release notes of docs/changelog/ shown in
the "Nouveautés" window, and of the real files.

Written with Claude Code.
"""

from pathlib import Path

import pytest

import build_data
from changelog import CATEGORIES, load_changelog, parse_changelog, version_key
from paths import CHANGELOG_DIR

GOOD = """# 0.21.0 (2026-12-14)

## Nouveautés
- Une fenêtre « Nouveautés ».
- Un deuxième point.

## Corrections
- Une correction.
"""


def test_current_version_has_release_notes() -> None:
    """Every bump needs its docs/changelog/<version>/fr.md, otherwise the
    window would open with nothing to say after the update."""
    versions = [r["version"] for r in load_changelog(CHANGELOG_DIR)]
    assert build_data.__version__ in versions
    assert versions[0] == build_data.__version__, "no release notes newer than __version__"


def test_parse_keeps_sections_in_order() -> None:
    assert parse_changelog(GOOD, "x") == {
        "version": "0.21.0",
        "date": "2026-12-14",
        "sections": [
            {"title": "Nouveautés", "items": ["Une fenêtre « Nouveautés ».", "Un deuxième point."]},
            {"title": "Corrections", "items": ["Une correction."]},
        ],
    }


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("", "no '# <version>"),
        ("## Nouveautés\n- a\n", "before the '# <version>"),
        ("# 0.21.0\n## Nouveautés\n- a\n", "title must read"),
        ("# 0.21.0 (2026-02-30)\n## Nouveautés\n- a\n", "not a real date"),
        ("# 0.21.0 (2026-12-14)\n# 0.21.0 (2026-12-14)\n", "second"),
        ("# 0.21.0 (2026-12-14)\n## Ajouts\n- a\n", "unknown section"),
        ("# 0.21.0 (2026-12-14)\n## Nouveautés\n- a\n## Nouveautés\n- b\n", "twice"),
        ("# 0.21.0 (2026-12-14)\n- a\n", "before any"),
        ("# 0.21.0 (2026-12-14)\n## Nouveautés\nprose\n", "not a title"),
        ("# 0.21.0 (2026-12-14)\n## Nouveautés\n", "empty"),
        ("# 0.21.0 (2026-12-14)\n", "empty"),
    ],
)
def test_parse_refuses_malformed_files(text: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        parse_changelog(text, "x")


def test_versions_sort_numerically() -> None:
    assert version_key("0.10.0") > version_key("0.9.0")
    with pytest.raises(ValueError):
        version_key("v1.0")


def test_load_checks_folder_names(tmp_path: Path) -> None:
    (tmp_path / "0.9.0").mkdir()
    (tmp_path / "0.9.0" / "fr.md").write_text(GOOD.replace("0.21.0", "0.9.0"), encoding="utf-8")
    (tmp_path / "0.10.0").mkdir()
    (tmp_path / "0.10.0" / "fr.md").write_text(GOOD.replace("0.21.0", "0.10.0"), encoding="utf-8")
    assert [r["version"] for r in load_changelog(tmp_path)] == ["0.10.0", "0.9.0"]
    (tmp_path / "0.11.0").mkdir()
    (tmp_path / "0.11.0" / "fr.md").write_text(GOOD, encoding="utf-8")
    with pytest.raises(ValueError, match="titled 0.21.0"):
        load_changelog(tmp_path)
    (tmp_path / "0.11.0" / "fr.md").unlink()
    with pytest.raises(ValueError, match="no fr.md"):
        load_changelog(tmp_path)
    assert load_changelog(tmp_path / "missing") == []


def test_categories_are_french() -> None:
    assert "Nouveautés" in CATEGORIES
