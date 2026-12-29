"""
The commune lists transcribed by hand (data/commune-checks.csv,
commune_documents.read_check_rows): every name must be found on its page of the
pinned copy of its document (unless scanned), and resolve to one commune of
its department.
"""

import doctest
import importlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

from commune_checks import SHOWN, cross_check, fill_absent, spell_names  # noqa: E402
from commune_documents import COMMUNE_TOOLS, EXCLUDED, CheckRow, code_sectors, place, read_check_rows, read_commune_tools, transcribed_docs  # noqa: E402
from anap_parser import ANAP_SECTORS_YEAR  # noqa: E402
from commune_follow import decisive_keys, follow, follow_documents, follow_issues, reference_year  # noqa: E402
from communes import normalize_name  # noqa: E402
from coverage import edition_year  # noqa: E402
from guides import GUIDES  # noqa: E402
from paths import COMMUNE_TOOL_TABLES_FILE, COMMUNE_TOOLS_DIR, commune_tool_file  # noqa: E402
from pdf_sources import PDF_SOURCES, dump_sources, read_source_file, source_path  # noqa: E402
from street_tables import read_table  # noqa: E402
from transcribed_cmps import source_page_text  # noqa: E402

ROWS = read_check_rows()
# A scan has no text to search (pdf_sources.py, "scanned").
PAGES = sorted({(r.source, r.page) for r in ROWS if not PDF_SOURCES[r.source].get("scanned")})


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
        # The label of a commune, or the phrase of a whole department row
        # ("sur tout le département du Cantal=*"), without the department
        # of a commune over the border ("56:Allaire").
        norm = normalize_name(place("", name)[1].partition("=")[0])
        return f" {norm} " in text or norm.replace(" ", "") in squashed

    # An excluded commune ("!Ansouis") comes from the exception the phrase
    # states, not from the page.
    rows = [r for r in ROWS if (r.source, r.page) == (key, page)]
    missing = [(r.code, n) for r in rows for n in r.communes if not n.startswith(EXCLUDED) and not on_page(n)]
    assert not missing


def test_whole_department() -> None:
    """A "<phrase>=*" row stands for every commune of the code's department
    (Corsica's "2A" included), each then checked like a listed commune; it
    cannot be mixed with names."""
    entries = [
        {"insee": "15014", "name": "Aurillac", "d": "15", "alias": []},
        {"insee": "15120", "name": "Mauriac", "d": "15", "alias": []},
        {"insee": "2A004", "name": "Ajaccio", "d": "2A", "alias": []},
        {"insee": "19031", "name": "Brive-la-Gaillarde", "d": "19", "alias": []},
    ]
    doc = transcribed_docs([CheckRow("k", 0, "15I01", ["tout le Cantal=*"]), CheckRow("k", 2, "2AG01", ["la Corse-du-Sud=*"])], entries)
    assert doc == {"k": {"15014": {"c": [("15I01", 0)]}, "15120": {"c": [("15I01", 0)]}, "2A004": {"a": [("2AG01", 2)]}}}
    with pytest.raises(ValueError, match="only item"):
        transcribed_docs([CheckRow("k", 0, "15I01", ["tout le Cantal=*", "Aurillac"])], entries)
    # An exception of the phrase ("sauf Mauriac") leaves its communes out,
    # and only a whole department row has one.
    left = transcribed_docs([CheckRow("k", 0, "15I01", ["tout le Cantal sauf Mauriac=*", "!Mauriac"])], entries)
    assert left == {"k": {"15014": {"c": [("15I01", 0)]}}}
    with pytest.raises(ValueError, match="only follow"):
        transcribed_docs([CheckRow("k", 0, "15I01", ["Aurillac", "!Mauriac"])], entries)
    part = lambda c: {"label": "X", "part": "", "a": "15G01", "c": c, "page": "x"}  # noqa: E731
    anap = [{**e, "g": "anap", "parts": [part(c)]} for e, c in zip(entries[:2], ["15I01", "15I02"], strict=True)]
    issues = cross_check(entries=anap, key="k", doc=doc["k"], guides={"k": {"name": "page"}, "anap": {}}, partial=True)
    assert anap[0]["chk"] == [["c", "k", 0]] and "chk" not in anap[1]
    assert [i["insee"] for i in issues] == [["15120"]]


def test_hospital_rows() -> None:
    """A "34G01+34G02" row lists the communes of a hospital: a commune of
    one of its sectors gets an "h" check, one of another sector a mismatch
    saying so, one split between a sector of it and another neither; its
    sectors must share a department and a kind."""
    entries = [
        {"insee": "34172", "name": "Montpellier", "d": "34", "alias": []},
        {"insee": "34301", "name": "Sète", "d": "34", "alias": []},
        {"insee": "34157", "name": "Mèze", "d": "34", "alias": []},
    ]
    doc = transcribed_docs([CheckRow("k", 37, "34G01+34G02", ["Montpellier", "Sète", "Mèze"])], entries)
    assert doc["k"]["34301"] == {"a": [("34G01+34G02", 37)]}
    with pytest.raises(ValueError):
        transcribed_docs([CheckRow("k", 37, "34G01+34I01", ["Sète"])], entries)
    part = lambda a: {"label": "X", "part": "", "a": a, "c": "", "page": "x"}  # noqa: E731
    sectors = [["34G02"], ["34G08"], ["34G02", "34G08"]]
    anap = [{**e, "g": "anap", "parts": [part(a) for a in s]} for e, s in zip(entries, sectors, strict=True)]
    issues = cross_check(entries=anap, key="k", doc=doc["k"], guides={"k": {"name": "fiches"}, "anap": {}}, partial=True)
    assert anap[0]["chk"] == [["a", "k", 37, "h"]] and "chk" not in anap[1] and "chk" not in anap[2]
    assert [i["insee"] for i in issues] == [["34301"]]
    assert "un des secteurs de l'établissement (34G01, 34G02)" in issues[0]["text"]
    # A hospital of a single sector ("61G03+") stays at hospital level.
    single = transcribed_docs([CheckRow("k", 3, "34G02+", ["Montpellier"])], entries)
    assert single == {"k": {"34172": {"a": [("34G02+", 3)]}}}
    anap = anap[:1]
    del anap[0]["chk"]
    cross_check(entries=anap, key="k", doc=single["k"], guides={"k": {"name": "arrêté"}, "anap": {}}, partial=True)
    assert anap[0]["chk"] == [["a", "k", 3, "h"]]



def test_cross_check_reduces_map_sub_sectors() -> None:
    """A guide's sub-sector (Argenteuil in 95G05-A) agrees with a document
    giving its sector, 95G05."""
    part = {"label": "X", "part": "", "a": "95G05-A", "c": "", "page": "x"}
    entries = [{"insee": "95018", "name": "Argenteuil", "d": "95", "g": "anap", "parts": [part]}]
    issues = cross_check(entries=entries, key="k", doc={"95018": {"a": [("95G05", 0)]}}, guides={"k": {"name": "couche"}, "anap": {}})
    assert issues == [] and entries[0]["chk"] == [["a", "k", 0]]

def test_hospital_row_decides_partial_sector_rows() -> None:
    """The CH Douai page puts Douai (59178) under 59G28 alone, the map splits
    it between 59G27 and 59G28: the sector row neither confirms nor
    contradicts the map, so the hospital row 59G27+59G28 of the same page
    gives Douai its weak check. A commune its sector row confirms keeps
    that confirmation only."""
    part = lambda a: {"label": "X", "part": "", "a": a, "c": "", "page": "x"}
    entries = [
        {"insee": "59178", "name": "Douai", "d": "59", "g": "anap", "parts": [part("59G27"), part("59G28")]},
        {"insee": "59028", "name": "Auby", "d": "59", "g": "anap", "parts": [part("59G27")]},
    ]
    doc = {i: {"a": [(code, 0), ("59G27+59G28", 0)]} for i, code in [("59178", "59G28"), ("59028", "59G27")]}
    issues = cross_check(entries=entries, key="chdouai-cmp-cattp-2025", doc=doc, guides={"chdouai-cmp-cattp-2025": {"name": "page"}, "anap": {}}, partial=True)
    assert issues == []
    assert entries[0]["chk"] == [["a", "chdouai-cmp-cattp-2025", 0, "h"]]
    assert entries[1]["chk"] == [["a", "chdouai-cmp-cattp-2025", 0]]


def test_filled_communes_are_confirmed() -> None:
    """A commune absent from the map (Chesley, 10098) given its sectors by an
    official document is confirmed by every document giving them, so its
    department can reach tier "ok"; one giving another sector fills nothing."""
    entries = [{"insee": "10098", "name": "Chesley", "d": "10", "parts": [], "streets": False}]
    docs = {
        "tool": {"10098": {"a": [("10G01", "10098")], "c": [("10I01", "10098")]}},
        "page": {"10098": {"a": [("10G01", 3)]}},
        "hosp": {"10098": {"c": [("10I01+10I02", 5)]}},
    }
    assert fill_absent(entries=entries, docs=docs, codes={"10G01", "10I01"}) == ["10098"]
    assert entries[0]["chk"] == [["a", "tool", "10098"], ["c", "tool", "10098"], ["a", "page", 3]]
    other = [{"insee": "10098", "name": "Chesley", "d": "10", "parts": [], "streets": False}]
    docs["page"]["10098"]["a"] = [("10G02", 3)]
    assert fill_absent(entries=other, docs=docs, codes={"10G01", "10G02", "10I01"}) == []
    assert "chk" not in other[0]


def test_filled_from_two_documents() -> None:
    """A commune absent from the map whose adult sector is on one document
    and its child sector on another (Arcey, 21018: two PTSM 21 pages) takes
    each age from its document, the child one cited in "gc", and both
    documents confirm it."""
    entries = [{"insee": "21018", "name": "Arcey", "d": "21", "parts": [], "streets": False}]
    docs = {
        "ptsm21-quetigny-p1": {"21018": {"a": [("21G04", 0)]}},
        "ptsm21-petits-pas-p1": {"21018": {"c": [("21I02", 0)]}},
    }
    assert fill_absent(entries=entries, docs=docs, codes={"21G04", "21I02"}) == ["21018"]
    assert entries[0]["g"] == "ptsm21-quetigny-p1"
    assert entries[0]["parts"] == [{"label": "Arcey", "part": "", "a": "21G04", "c": "21I02", "page": 0, "pc": 0, "gc": "ptsm21-petits-pas-p1"}]
    assert entries[0]["chk"] == [["a", "ptsm21-quetigny-p1", 0], ["c", "ptsm21-petits-pas-p1", 0]]


def test_follow_documents() -> None:
    """Two documents agreeing on another sector than the map's (Amfreville,
    14G02 on the map, 14G08 in the EPSM Caen documents after the 2019
    re-zoning) win; one alone does not, nor hospital rows, a document
    giving the map's sector or a third one blocks, and a commune split
    between parts is left to its map."""
    sectors = {"14G08": {"st": [{"n": "CMP"}]}, "14G03": {"st": [{"n": "CMP"}]}}

    def commune(*parts: str) -> list[dict]:
        return [{"insee": "14009", "name": "Amfreville", "d": "14", "g": "anap", "streets": False,
                 "parts": [{"label": "Amfreville", "part": "", "a": a, "c": "14I01", "page": "14009"} for a in parts]}]

    two = {"sectorisation": {"14009": {"a": [("14G08", 3)]}}, "tool": {"14009": {"a": [("14G08", "77")]}}}
    entries = commune("14G02")
    [f] = follow_documents(entries=entries, docs=two, sectors=sectors)
    assert (f.kind, f.old, f.new, f.src) == ("a", "14G02", "14G08", [("sectorisation", 3), ("tool", "77")])
    follow(entries=entries, followed=[f])
    assert entries[0]["parts"][0]["a"] == "14G08"
    # Then each document confirms the commune at sector level.
    for key, doc in two.items():
        assert cross_check(entries=entries, key=key, doc=doc, guides={}, partial=True) == []
    assert entries[0]["chk"] == [["a", "sectorisation", 3], ["a", "tool", "77"]]

    assert follow_documents(entries=commune("14G02"), docs={"tool": two["tool"]}, sectors=sectors) == []
    for dissent in ("14G02", "14G03", "14G08/14G03"):
        rows = [(c, 5) for c in dissent.split("/")]
        assert follow_documents(entries=commune("14G02"), docs=two | {"ars": {"14009": {"a": rows}}}, sectors=sectors) == []
    hospitals = {"h1": {"14009": {"a": [("14G08+14G09", 1)]}}, "h2": {"14009": {"a": [("14G08+14G03", 2)]}}}
    assert follow_documents(entries=commune("14G02"), docs=hospitals, sectors=sectors) == []
    # A hospital row without the new sector blocks, one with it does not.
    assert follow_documents(entries=commune("14G02"), docs=two | {"h": {"14009": {"a": [("14G02+14G03", 1)]}}}, sectors=sectors) == []
    assert len(follow_documents(entries=commune("14G02"), docs=two | hospitals, sectors=sectors)) == 1
    assert follow_documents(entries=commune("14G02", "14G05"), docs=two, sectors=sectors) == []
    # A new sector without CMP is not followed.
    assert follow_documents(entries=commune("14G02"), docs=two, sectors={"14G08": {"st": []}}) == []


def test_follow_decisive_document() -> None:
    """A decisive document (a recent sectorisation of the hospital, the EPSM
    de la Sarthe booklet of 2026 for instance) moves a commune alone, with a
    singular wording; a non-decisive one alone does not, and a dissenting
    document still blocks."""
    sectors = {"72G05": {"st": [{"n": "CMP"}]}}
    entries = [{"insee": "72003", "name": "Aillières-Beauvoir", "d": "72", "g": "anap", "streets": False,
                "parts": [{"label": "Aillières-Beauvoir", "part": "", "a": "72G02", "c": "72I01", "page": "72003"}]}]
    sarthe = {"epsm72": {"72003": {"a": [("72G05", 8)]}}}
    guides = {"epsm72": {"name": "livret EPSM", "edition": "2026"}}
    decisive = decisive_keys({"epsm72": guides["epsm72"] | {"decisive": True}, "ars": {}})
    assert follow_documents(entries=entries, docs=sarthe, sectors=sectors) == []
    assert follow_documents(entries=entries, docs=sarthe | {"ars": {"72003": {"a": [("72G02", 1)]}}}, sectors=sectors, decisive=decisive, guides=guides) == []
    [f] = follow_documents(entries=entries, docs=sarthe, sectors=sectors, decisive=decisive, guides=guides)
    assert (f.old, f.new, f.src) == ("72G02", "72G05", [("epsm72", 8)])
    # Decisive for other departments only, it does not move a commune of the 72.
    assert follow_documents(entries=entries, docs=sarthe, sectors=sectors, decisive=decisive_keys({"epsm72": guides["epsm72"] | {"decisive": ["07", "26"]}}), guides=guides) == []
    [i] = follow_issues(followed=[f], guides=guides)
    assert "mais « livret EPSM » donne 72G05" in i["text"]


def test_follow_guide_commune() -> None:
    """An Île-de-France commune, whose reference is the Psycom guide of its
    department, follows its documents too: Guyancourt, 78I05 in the guide
    (page 105), 78I04 on the CH de Plaisir map and CMPE page, takes 78I04;
    the issue names the guide, and the documents then confirm it."""
    sectors = {"78I04": {"st": [{"n": "CMP"}]}}
    entries = [{"insee": "78297", "name": "Guyancourt", "d": "78", "streets": False,
                "parts": [{"label": "Guyancourt", "part": "", "a": "78G18", "c": "78I05", "page": 105}]}]
    docs = {"ch-plaisir-carte-ij-2025": {"78297": {"c": [("78I04", 1)]}}, "ch-plaisir-cmpe-guyancourt": {"78297": {"c": [("78I04", 0)]}}}
    [f] = follow_documents(entries=entries, docs=docs, sectors=sectors)
    assert (f.kind, f.old, f.new, f.ref, f.page) == ("c", "78I05", "78I04", "78", 105)
    # The ARS polygons giving the guide's sector block the change.
    assert follow_documents(entries=entries, docs=docs | {"ars-idf-ij": {"78297": {"c": [("78I05", "78297")]}}}, sectors=sectors) == []
    guides = {"78": {"title": "Yvelines", "edition": "2026"}, "ch-plaisir-carte-ij-2025": {"name": "carte IJ"}, "ch-plaisir-cmpe-guyancourt": {"name": "CMPE"}}
    [i] = follow_issues(followed=[f], guides=guides)
    assert i["text"].startswith("Pour Guyancourt, « guide Yvelines 2026 » donne le secteur enfant 78I05, mais « carte IJ » et « CMPE » donnent 78I04")
    assert i["src"][-1] == ["78", 105, "Secteur enfant"]
    follow(entries=entries, followed=[f])
    for key, doc in docs.items():
        assert cross_check(entries=entries, key=key, doc=doc, guides=guides, partial=True) == []
    assert entries[0]["chk"] == [["c", "ch-plaisir-carte-ij-2025", 1], ["c", "ch-plaisir-cmpe-guyancourt", 0]]


def test_follow_decisive_newer_than_reference() -> None:
    """A decisive document only wins over an older reference: the 2024 ARS
    Île-de-France polygons move Gagny (93G16 in the 2022 Seine-Saint-Denis
    guide) to 93G09, not Mantes-la-Jolie (78G01 in the 2026 Yvelines guide)
    to 78G02; the 2019 CH du Rouvray table wins over the ANAP map (about
    2018), every decisive source being newer than it."""
    sectors = {"93G09": {"st": [{"n": "CMP"}]}, "78G02": {"st": [{"n": "CMP"}]}}
    commune = lambda insee, name, a, page: {"insee": insee, "name": name, "d": insee[:2], "streets": False, "parts": [{"label": name, "part": "", "a": a, "c": "", "page": page}]}  # noqa: E731
    entries = [commune("93032", "Gagny", "93G16", 219), commune("78361", "Mantes-la-Jolie", "78G01", 106)]
    docs = {"ars-idf-adultes": {"93032": {"a": [("93G09", "93032")]}, "78361": {"a": [("78G02", "78361")]}}}
    guides = {"93": GUIDES["93"], "78": GUIDES["78"], "ars-idf-adultes": COMMUNE_TOOLS["ars-idf-adultes"]}
    decisive = decisive_keys({k: COMMUNE_TOOLS[k] for k in ("ars-idf-adultes", "ars-idf-ij")})
    [f] = follow_documents(entries=entries, docs=docs, sectors=sectors, decisive=decisive, guides=guides)
    assert (f.name, f.old, f.new, f.ref) == ("Gagny", "93G16", "93G09", "93")
    flagged = decisive_keys(PDF_SOURCES | COMMUNE_TOOLS)
    assert "ch-rouvray-secteurs-communes-2019" in flagged and {"ars-idf-adultes", "ars-idf-ij"} <= flagged.keys()
    assert reference_year("anap", {}) == ANAP_SECTORS_YEAR == 2018
    assert all(edition_year((PDF_SOURCES | COMMUNE_TOOLS)[k]) > ANAP_SECTORS_YEAR for k in flagged)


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
def test_tool_cmps_are_sectors_of_their_department(key: str, france: dict, data: dict) -> None:
    """Every sector a CMP of a commune search tool stands for exists, in the
    tool's department or given by the map to communes of it (the CH de
    Lannemezan's 65G04 to the Comminges, in the Haute-Garonne). A "coded"
    tool's file names sectors itself ("62G03 / 62G04" for a CMP of two):
    those not mapped by "cmps" count too.
    The sectors and communes of Île-de-France are those of data.jsonl (the
    ARS Île-de-France layers)."""
    tool = COMMUNE_TOOLS[key]
    sectors = france["sectors"] | data["sectors"]
    near = {p[k] for e in [*france["communes"], *data["communes"]] if e["d"] in tool["depts"] for p in e["parts"] for k in "ac" if p.get(k)}
    cmps = dict(tool["cmps"])
    if tool.get("coded"):
        cmps = {n: n for r in read_table(tool["file"]) for n in r["cmp"].split(" / ")} | cmps
    assert not {
        n: c
        for n, v in cmps.items()
        for code in (v.values() if isinstance(v, dict) else [v])
        if code is not None
        for c in code_sectors(code)
        if c not in sectors or (sectors[c]["d"] not in tool["depts"] and c not in near)
    }


@pytest.mark.parametrize("path", sorted(COMMUNE_TOOLS_DIR.glob("*.json")), ids=lambda p: p.name)
def test_tool_file_is_valid(path: Path) -> None:
    """A tool is in the file of its single department, multi.json for
    several, written as pdf_sources.dump_sources writes it, and its
    "include" names known shared tables."""
    tables = json.loads(COMMUNE_TOOL_TABLES_FILE.read_text(encoding="utf-8"))
    entries = read_source_file(path)
    assert path.read_text(encoding="utf-8") == dump_sources(entries)
    for key, entry in entries.items():
        depts = entry["depts"]
        assert path.stem == (depts[0] if len(depts) == 1 else "multi"), key
        assert set(entry.get("include", {}).values()) <= set(tables), key


def test_tools_merge_their_shared_tables(tmp_path: Path) -> None:
    """The loader puts back the Path of "file" and merges an "include" table
    before the entry's own items; a key in two files is refused."""
    tables = tmp_path / "tables.json"
    tables.write_text(json.dumps({"t": {"note": "", "table": {"A": None, "B": "1"}}}), encoding="utf-8")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "13.json").write_text(dump_sources({"k": {"file": "k", "include": {"cmps": "t"}, "cmps": {"B": "2", "C": "3"}}}), encoding="utf-8")
    tools = read_commune_tools(tmp_path / "tools", tables)
    assert tools == {"k": {"file": commune_tool_file("k"), "cmps": {"A": None, "B": "2", "C": "3"}}}
    (tmp_path / "tools" / "84.json").write_text(dump_sources({"k": {"file": "k"}}), encoding="utf-8")
    with pytest.raises(ValueError, match="k is in both 13.json and 84.json"):
        read_commune_tools(tmp_path / "tools", tables)


@pytest.mark.parametrize("module", ["commune_checks", "commune_documents", "commune_follow"])
def test_doctests(module: str) -> None:
    """The examples of the cross-check modules hold
    (commune_checks.renumber_issues, commune_documents.transcribed_docs,
    commune_follow.follow_documents...)."""
    assert doctest.testmod(importlib.import_module(module)).failed == 0


def test_polygon_features() -> None:
    """A commune of a "polygons" layer gets the zone holding at least
    LEAST_SHARE of its area (zones of one code merged), none when split, and
    its department with "by_dept". Squares of 0.1 degree near Lyon, the
    zones in Lambert 93 like the AtlaSanté WFS, the communes in EPSG:4326
    like geo.api.gouv.fr."""
    import pyproj
    from fetch_ars_communes import CRS, GEOMETRY, polygon_features

    def square(x0: float, x1: float, crs: str = "EPSG:4326") -> dict:
        ring = [(x0, 45.7), (x1, 45.7), (x1, 45.8), (x0, 45.8), (x0, 45.7)]
        if crs != "EPSG:4326":
            to = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
            ring = [to(x, y) for x, y in ring]
        return {GEOMETRY: {"type": "Polygon", "coordinates": [ring]}, CRS: crs}

    lambert = "urn:ogc:def:crs:EPSG::2154"
    zones = [{"psya": "A"} | square(4.0, 4.5, lambert), {"psya": "B "} | square(4.5, 4.7, lambert), {"psya": "B"} | square(4.7, 5.0, lambert)]
    communes = {"69": [{"code": "69001", "nom": "Inside"} | square(4.1, 4.2), {"code": "69002", "nom": "Split"} | square(4.4, 4.6)],
                "01": [{"code": "01001", "nom": "Across"} | square(4.6, 4.8)]}
    assert polygon_features(zones=zones, field="psya", communes=communes, by_dept=True) == [
        {"insee": "69001", "name": "Inside", "code": "A (69)"},
        {"insee": "69002", "name": "Split", "code": None},
        {"insee": "01001", "name": "Across", "code": "B (01)"},
    ]
