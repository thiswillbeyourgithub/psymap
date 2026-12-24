"""The site's own JS has no unbound name (scripts/check_js.py), so the suite fails as the pre-push hook does."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_js", ROOT / "scripts" / "check_js.py")
check_js = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_js)


def test_site_js_has_no_unbound_name():
    unbound = {p: check_js.analyse(Path(p).read_text(encoding="utf-8")) for p in check_js.targets()}
    assert {p: u for p, u in unbound.items() if u} == {}


def test_browser_globals_are_bound():
    # print.js calls the bare window.getSelection() to place the caret in the note.
    assert check_js.analyse("const s = getSelection(); s.removeAllRanges();") == []
