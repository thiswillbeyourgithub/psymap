"""
Release notes of psymap: the "Nouveautés" window shown once after an update.

One French file per released version, ``docs/changelog/<version>/fr.md``
(psymap is French only, so there is no English twin). ``build_data.py``
turns them into ``changelog.json`` (served by `serve`, written by
`generate`), and web/changelog.js picks which releases to show.

The format, kept small so writing one is a two-minute job::

    # 0.21.0 (2026-12-14)

    ## Nouveautés
    - Une fenêtre « Nouveautés » s'ouvre après une mise à jour.

    ## Corrections
    - Le texte d'erreur de la page d'état n'affiche plus « &lt;code&gt; ».

* The ``# <version> (<date>)`` title is required and must name the folder's
  own version: it carries the release date and catches a copy-paste slip.
* ``## <Catégorie>`` opens a section, one of :data:`CATEGORIES` (a closed
  set, so a typo in a heading fails instead of creating a new label).
* ``- texte`` is one bullet, plain text (escaped when shown).

Every malformed line raises a ValueError naming the file and line: a
changelog that silently ate a bullet would be worse than none, since nobody
re-reads the generated JSON.

Adapted from catatogif's scripts/changelog.py (itself from neurarium),
without the ``fr:`` lines and commit references. Written with Claude Code.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

# The section headings a bullet can sit under, in display order.
CATEGORIES = ("Nouveautés", "Améliorations", "Corrections", "Données")

FILE_NAME = "fr.md"

_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
_TITLE_RE = re.compile(r"^#\s+(\d+\.\d+\.\d+)\s+\((\d{4}-\d{2}-\d{2})\)$")
_HEADING_RE = re.compile(r"^##\s+(.+?)$")
_BULLET_RE = re.compile(r"^-\s+(.+?)$")


def version_key(version: str) -> tuple[int, int, int]:
    """
    Sort key of a version: "0.10.0" -> (0, 10, 0), after (0, 9, 0).

    Raises
    ------
    ValueError
        If the string is not major.minor.patch.
    """
    if not _VERSION_RE.match(version):
        raise ValueError(f"changelog: {version!r} is not a major.minor.patch version")
    major, minor, patch = (int(p) for p in version.split("."))
    return major, minor, patch


def parse_changelog(text: str, where: str) -> dict:
    """
    Parse one fr.md into {"version", "date", "sections"}.

    Parameters
    ----------
    text : str
        The file body.
    where : str
        The file path, for the error messages.

    Returns
    -------
    dict
        For example {"version": "0.21.0", "date": "2026-12-14",
        "sections": [{"title": "Nouveautés", "items": ["Une fenêtre..."]}]},
        sections in the authored order.

    Raises
    ------
    ValueError
        On any malformed line, an unknown or repeated category, a missing
        title or an empty release.
    """
    version = date = None
    sections: list[dict] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            title = _TITLE_RE.match(line)
            if not title:
                raise ValueError(f"{where}:{lineno}: the title must read '# <version> (YYYY-MM-DD)', got {line!r}")
            if version is not None:
                raise ValueError(f"{where}:{lineno}: a second '# <version>' title")
            version, date = title.groups()
            try:
                dt.date.fromisoformat(date)
            except ValueError:
                raise ValueError(f"{where}:{lineno}: {date!r} is not a real date") from None
            continue
        if version is None:
            raise ValueError(f"{where}:{lineno}: content before the '# <version> (YYYY-MM-DD)' title")
        heading = _HEADING_RE.match(line)
        if heading:
            name = heading.group(1)
            if name not in CATEGORIES:
                raise ValueError(f"{where}:{lineno}: unknown section {name!r} (expected one of {', '.join(CATEGORIES)})")
            if any(s["title"] == name for s in sections):
                raise ValueError(f"{where}:{lineno}: section {name!r} appears twice")
            sections.append({"title": name, "items": []})
            continue
        bullet = _BULLET_RE.match(line)
        if not bullet:
            raise ValueError(f"{where}:{lineno}: not a title, a '## section' or a '- bullet': {line!r}")
        if not sections:
            raise ValueError(f"{where}:{lineno}: bullet before any '## section'")
        sections[-1]["items"].append(bullet.group(1))
    if version is None:
        raise ValueError(f"{where}: no '# <version> (YYYY-MM-DD)' title")
    empty = [s["title"] for s in sections if not s["items"]]
    if not sections or empty:
        raise ValueError(f"{where}: empty release or section {empty}")
    return {"version": version, "date": date, "sections": sections}


def load_changelog(root: Path) -> list[dict]:
    """
    Every docs/changelog/<version>/fr.md, newest version first.

    Parameters
    ----------
    root : Path
        The docs/changelog folder.

    Returns
    -------
    list[dict]
        parse_changelog results, e.g. [{"version": "0.21.0", ...},
        {"version": "0.18.0", ...}]. [] when the folder does not exist.

    Raises
    ------
    ValueError
        For a folder that is not a version, a missing fr.md, a malformed
        file, or a title naming another version than its folder.
    """
    if not root.is_dir():
        return []
    releases = []
    for entry in root.iterdir():
        if not entry.is_dir():
            continue
        key = version_key(entry.name)
        md = entry / FILE_NAME
        if not md.is_file():
            raise ValueError(f"changelog: {entry.name}/ has no {FILE_NAME}")
        parsed = parse_changelog(md.read_text(encoding="utf-8"), f"{root.name}/{entry.name}/{FILE_NAME}")
        if parsed["version"] != entry.name:
            raise ValueError(f"changelog: {entry.name}/{FILE_NAME} is titled {parsed['version']}")
        releases.append((key, parsed))
    return [r for _, r in sorted(releases, key=lambda pair: pair[0], reverse=True)]
