"""
Tests of parser/anap_parser.py on hand-made rows (no build needed).

The real-data invariants of the ANAP records are in tests/test_france.py.

Written with Claude Code.
"""

import doctest

import pytest

from anap_parser import CODE_FIXES, ANAP_SOURCE, SOURCE_KEYS, AnapRow, add_anap, clean_name, commune_parts, read_rows, renumber_rows, sector_code


def row(insee: str, name: str, adult: str, child: str, etab: str = "CH X") -> AnapRow:
    """An AnapRow with the same établissement for both sectors."""
    return AnapRow(insee=insee, name=name, adult=adult, child=child, adult_etab=etab, child_etab=etab)


def entry(insee: str, name: str) -> dict:
    """A commune entry as guide_entries.CommuneTable makes them."""
    return {"insee": insee, "name": name, "d": insee[:2], "alias": [], "parts": [], "streets": []}


@pytest.mark.parametrize(
    "raw,code",
    [
        ("01G04", "01G04"),
        ("01G04-Secteur Sud", "01G04"),
        ("2AG01", "2AG01"),
        ("2BI01", "2BI01"),
        ("75G17 - 75G18", None),
        ("", None),
        ("Non sectorisé", None),
    ],
)
def test_sector_code(raw: str, code: str | None) -> None:
    assert sector_code(raw) == code


def write_csv(path, rows: list[tuple[str, str, str]]) -> None:
    """An ANAP CSV of (INSEE, adult code, child code) rows."""
    head = "Code INSEE,Libellé Commune,Département,Région,Code Secteur Adulte,Établissement Adulte,Code Secteur Mineur,Établissement Mineur\n"
    path.write_text(head + "".join(f"{i},X,D,R,{a},CH X,{c},CH X\n" for i, a, c in rows), encoding="utf-8")


def test_read_rows_fixes_code_typo(tmp_path) -> None:
    # The map gives Saumur (49328) the adult sector 44G10 of CH St Nazaire,
    # with CH Saumur as its établissement: it is 49G10. Marseille 4e and
    # 10e have 13G01 and 13G04 swapped.
    p = tmp_path / "anap.csv"
    write_csv(p, [("49328", "44G10", "49I02"), ("44184", "44G10", "44I04"), ("13204", "13G01", "13I02"), ("13210", "13G04", "13I03"), ("29263", "29G08", "29I01")])
    rows = read_rows(p)
    assert [(r.insee, r.adult) for r in rows] == [("49328", "49G10"), ("44184", "44G10"), ("13204", "13G04"), ("13210", "13G01"), ("29263", "29G08")]
    # Saint-Ségal's child sector, 29I04 for the EPSM Quimper documents.
    assert rows[-1].child == "29I04"


def test_read_rows_swaps_allier_child_sectors(tmp_path) -> None:
    # The map gives the Montluçon communes 03I02 (paired with CH de Vichy)
    # and the Vichy ones 03I03 (paired with CH de Montluçon): swapped.
    p = tmp_path / "anap.csv"
    head = "Code INSEE,Libellé Commune,Département,Région,Code Secteur Adulte,Établissement Adulte,Code Secteur Mineur,Établissement Mineur\n"
    rows = [(i, "X", "D", "R", a, "CH X", c, e) for i, a, c, e in [*((i, code, code[:2] + "I01", "CH X") for i, code in CODE_FIXES), ("03185", "03G05", "03I02", "CH de Vichy"), ("03310", "03G03", "03I03", "CH de Montlucon")]]
    p.write_text(head + "".join(",".join(r) + "\n" for r in rows), encoding="utf-8")
    out = {r.insee: (r.child, r.child_etab) for r in read_rows(p)}
    assert out["03185"] == ("03I03", "CH de Montlucon") and out["03310"] == ("03I02", "CH de Vichy")


def test_read_rows_fails_on_stale_code_fix(tmp_path) -> None:
    # A new extraction without the typo must fail, so the fix gets removed.
    assert ("49328", "44G10") in CODE_FIXES
    p = tmp_path / "anap.csv"
    write_csv(p, [("49328", "49G10", "49I02")])
    with pytest.raises(ValueError, match="49328"):
        read_rows(p)


def test_clean_name_keeps_first_small_word_capitalized() -> None:
    assert clean_name("LA ROCHE-SUR-YON") == "La Roche-sur-Yon"
    assert clean_name("SAINT-JEAN-DE-LUZ") == "Saint-Jean-de-Luz"


def test_city_split_without_quartiers() -> None:
    """Nice: several rows with the commune's own name and different sectors
    are all plain parts, since ANAP does not say which quartier is where."""
    rows = [row("06088", "NICE", f"06G0{i}", "06I01") for i in range(1, 4)]
    parts = commune_parts(entry("06088", "Nice"), rows, [])
    assert [(p["label"], p["part"], p["a"]) for p in parts] == [("Nice", "", "06G01"), ("Nice", "", "06G02"), ("Nice", "", "06G03")]
    assert {p["page"] for p in parts} == {"06088"}


def test_same_sectors_merge_into_one_plain_part() -> None:
    rows = [row("01001", "L ABERGEMENT-CLEMENCIAT", "01G02", "01I01")] * 2
    assert commune_parts(entry("01001", "L'Abergement-Clémenciat"), rows, []) == [
        {"label": "L'Abergement-Clémenciat", "part": "", "a": "01G02", "c": "01I01", "page": "01001"}
    ]


def test_communes_deleguees_are_labelled() -> None:
    """Two rows sharing a code with other names and other sectors: the one
    not named like the commune is labelled with its ANAP name."""
    rows = [row("01095", "NIVIGNE ET SURAN", "01G02", "01I01"), row("01095", "CHAVANNES-SUR-SURAN", "01G05", "01I02")]
    parts = commune_parts(entry("01095", "Nivigne et Suran"), rows, [])
    assert [(p["label"], p["part"]) for p in parts] == [("Nivigne et Suran", ""), ("Nivigne et Suran (Chavannes-sur-Suran)", "Chavannes-sur-Suran")]


def test_former_commune_with_other_sectors() -> None:
    """A former commune (INSEE moves file) adds a part only when its sectors
    differ, and its page is the former INSEE code, the one the map knows."""
    own = [row("01138", "CULOZ", "01G04", "01I01")]
    former = [("Béon", row("01039", "BEON", "01G03", "01I01")), ("Same", row("01999", "SAME", "01G04", "01I01"))]
    parts = commune_parts(entry("01138", "Culoz-Béon"), own, former)
    assert parts[1] == {"label": "Culoz-Béon (ancienne commune Béon)", "part": "ancienne commune Béon", "a": "01G03", "c": "01I01", "page": "01039"}
    assert len(parts) == 2


def test_only_former_commune_is_plain() -> None:
    parts = commune_parts(entry("01138", "Culoz-Béon"), [], [("Béon", row("01039", "BEON", "01G03", "01I01"))])
    assert [(p["label"], p["part"], p["page"]) for p in parts] == [("Culoz-Béon", "", "01039")]


def test_add_anap() -> None:
    """Sectors get the department of their code and every établissement;
    existing sectors and skipped departments are left alone; former names
    become aliases; a commune without rows keeps no "g"."""
    entries = [entry("13004", "Arles"), entry("01138", "Culoz-Béon"), entry("01999", "Nowhere"), entry("60057", "Beauvais")]
    sectors = {"60G01": {"g": "f2rsm-cmp"}}
    guides: dict = {}
    rows = [
        row("13004", "ARLES", "13G01", "84I02", "CH Arles"),
        row("01039", "BEON", "01G03", "01I01", "CH A"),
        row("01002", "X", "01G03", "01I01", "CH B"),
        row("60057", "BEAUVAIS", "60G01", "60I02"),
    ]
    add_anap(entries=entries, sectors=sectors, guides=guides, skip={"60"}, rows=rows, moves={"01138": [("01039", "Béon")]}, restored={})
    assert guides["anap"] == {k: ANAP_SOURCE[k] for k in (*SOURCE_KEYS, "archive")}
    assert guides["anap"]["archive"].startswith("https://web.archive.org/web/2026")
    assert sectors["60G01"] == {"g": "f2rsm-cmp"} and "60I02" not in sectors
    assert sectors["84I02"]["d"] == "84" and sectors["84I02"]["page"] == "13004"
    assert sectors["01G03"]["att"] == "Établissements désignés (selon la commune) : CH A, CH B"
    assert sectors["01G03"]["st"] == [] and sectors["01G03"]["g"] == "anap"
    culoz = entries[1]
    assert culoz["g"] == "anap" and culoz["alias"] == ["Béon"] and culoz["parts"][0]["page"] == "01039"
    assert "g" not in entries[2] and entries[2]["parts"] == []
    assert "g" not in entries[3]


def test_restored_commune_takes_parent_rows() -> None:
    """A commune split back out of one the map still lists alone (Lieoux out
    of Saint-Gaudens in 2008) takes the parent's sectors, linking to its
    row; not when the parent's rows disagree (which part would it be?)."""
    entries = [entry("31300", "Lieoux"), entry("47227", "Ruffiac")]
    rows = [
        row("31483", "SAINT-GAUDENS", "31G08", "31I04"),
        row("47010", "ANTAGNAC", "47G01", "47I01"),
        row("47010", "ANTAGNAC", "47G02", "47I01"),
    ]
    restored = {"31300": ("31483", "Saint-Gaudens"), "47227": ("47010", "Antagnac")}
    add_anap(entries=entries, sectors={}, guides={}, skip=set(), rows=rows, moves={}, restored=restored)
    assert entries[0]["g"] == "anap"
    assert entries[0]["parts"] == [{"label": "Lieoux", "part": "", "a": "31G08", "c": "31I04", "page": "31483"}]
    assert "g" not in entries[1] and entries[1]["parts"] == []


def test_restored_commune_fix() -> None:
    """Sendets, split out of Idron-Ousse-Sendets (64G03 on the map), is in
    64G02 for three recent documents (RESTORED_FIXES); a fix the parent's
    rows no longer match fails."""
    restored = {"64518": ("64269", "Idron-Ousse-Sendets")}
    entries = [entry("64518", "Sendets")]
    rows = [row("64269", "IDRON-OUSSE-SENDETS", "64G03", "64I02")]
    add_anap(entries=entries, sectors={}, guides={}, skip=set(), rows=rows, moves={}, restored=restored)
    assert entries[0]["parts"] == [{"label": "Sendets", "part": "", "a": "64G02", "c": "64I02", "page": "64269"}]
    with pytest.raises(ValueError, match="64518"):
        rows = [row("64269", "IDRON-OUSSE-SENDETS", "64G02", "64I02")]
        add_anap(entries=[entry("64518", "Sendets")], sectors={}, guides={}, skip=set(), rows=rows, moves={}, restored=restored)


def test_source_link_template() -> None:
    """The ANAP source gives a link template with one "{}" for the INSEE
    code, used instead of "#page=N" (web/common.js sourceLink)."""
    assert ANAP_SOURCE["link"].count("{}") == 1 and ANAP_SOURCE["at"].count("{}") == 1
    assert ANAP_SOURCE["link"].format("01001").startswith("https://public.tableau.com/")
    assert "Code%20INSEE=01001" in ANAP_SOURCE["link"].format("01001")


def test_doctests() -> None:
    """The examples of anap_parser.py hold (anap_parser.renumber_rows,
    commune_checks.renumber_issues...), and those of fetch_anap.py
    (fetch_anap.restorations)."""
    import anap_parser
    import fetch_anap

    assert doctest.testmod(anap_parser).failed == 0
    assert doctest.testmod(fetch_anap).failed == 0


def test_renumber_follows_merged_commune() -> None:
    """The row of a former commune follows the arrêté row of the commune it
    merged into: Canteleux (62210, merged into Bonnières, 62154) was left in
    62I02 when the arrêté gave Bonnières 62I08."""
    rows = [AnapRow("62154", "BONNIERES", "62G08", "62I02", "x", "y"), AnapRow("62210", "CANTELEUX", "62G08", "62I02", "x", "y")]
    out, moved = renumber_rows(rows, {"62154": {"c": [("62I08", 136)]}}, {"62154": [("62210", "Canteleux")]})
    assert [r.child for r in out] == ["62I08", "62I08"] and len(moved) == 2
