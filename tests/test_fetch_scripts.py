"""
Tests of the scripts run by hand with `uv run parser/<script>.py`
(build_data.py and the parser/fetch_*.py scripts): each declares in its
PEP 723 header exactly the packages its imports need, and the examples of
the fetch scripts hold.

The parser modules import each other as top-level modules, so a fetch
script needs the packages of every module it reaches: fetch_aube_communes
imports commune_checks, which reaches hdf_parser and PyMuPDF. Rather than
trusting each header, the test walks the imports (ast, function-level
imports included since they run too) and compares.

Written with Claude Code.
"""

import ast
import doctest
import importlib
import re
import sys
import tomllib
from pathlib import Path

import pytest

PARSER = Path(__file__).resolve().parent.parent / "parser"
SCRIPTS = sorted([PARSER / "build_data.py", *PARSER.glob("fetch_*.py")])
FETCH_SCRIPTS = [p for p in SCRIPTS if p.name.startswith("fetch_")]
# Distribution of an imported module whose name differs from it.
DISTRIBUTIONS = {"fitz": "pymupdf", "fontTools": "fonttools"}
# The inline metadata block of PEP 723.
HEADER_RE = re.compile(r"(?m)^# /// script\s*$\n((?:^#(?: .*)?$\n)+?)^# ///\s*$")


def header_dependencies(path: Path) -> set[str]:
    """The "dependencies" of the PEP 723 header of a script, lowercased."""
    m = HEADER_RE.search(path.read_text(encoding="utf-8"))
    assert m, f"{path.name}: no PEP 723 header"
    toml = "".join(line[2:] + "\n" for line in m.group(1).splitlines())
    return {d.lower() for d in tomllib.loads(toml).get("dependencies", [])}


def module_files(name: str) -> list[Path]:
    """The files of a parser module or package ("street_tables"), none for
    another module."""
    package = PARSER / name
    if package.is_dir():
        return sorted(package.glob("*.py"))
    return [PARSER / f"{name}.py"] if (PARSER / f"{name}.py").exists() else []


def imported_distributions(path: Path) -> set[str]:
    """
    The packages a script needs: the third-party modules imported by it and
    by every parser module it reaches, mapped to their distribution
    (DISTRIBUTIONS).
    """
    seen: set[Path] = set()
    todo, found = [path], set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module]
            else:
                continue
            for top in (n.split(".")[0] for n in names):
                local = module_files(top)
                if local:
                    todo += local
                elif top not in sys.stdlib_module_names and top != "__future__":
                    found.add(DISTRIBUTIONS.get(top, top).lower())
    return found


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_header_declares_imports(script: Path) -> None:
    """`uv run parser/<script>.py` installs what the script imports, and
    nothing else: a fetch script reaching hdf_parser declares pymupdf."""
    assert header_dependencies(script) == imported_distributions(script)


def test_imported_distributions_follows_parser_modules() -> None:
    """The walk goes through the parser modules: fetch_aube_communes.py
    imports no PDF module itself, but commune_checks reaches PyMuPDF."""
    assert "pymupdf" in imported_distributions(PARSER / "fetch_aube_communes.py")
    assert "fitz" not in imported_distributions(PARSER / "fetch_aube_communes.py")


@pytest.mark.parametrize("script", FETCH_SCRIPTS, ids=lambda p: p.name)
def test_fetch_doctests(script: Path) -> None:
    """The examples of each fetch script hold (no network: they parse
    strings or build shapes); importing a script runs nothing but its
    definitions."""
    assert doctest.testmod(importlib.import_module(script.stem)).failed == 0
