"""
Invariants of the built web/france.jsonl (the departments covered by the
ANAP map, see parser/anap_parser.py), skipped until it is built.

The point of these checks is that every record stays verifiable online like
the Psycom ones: a commune part or a sector of the ANAP source carries an
INSEE code as "page", which the "link" template of data["guides"]["anap"]
turns into a filtered view of the ANAP map. The exception is the sectors
that have CMPs in a regional document (sector_assembly.add_cmps): the F2RSM
annuaire for the Nord, Pas-de-Calais and Somme, the CH Guillaume Régnier
leaflet for the Ille-et-Vilaine, the CH Gérard Marchant one for the Toulouse
adult sectors. They cite its PDF page, like the Oise ones.

Written with Claude Code.
"""

import csv
import doctest
import importlib
import pkgutil
import re

import pytest

from commune_documents import COMMUNE_TOOLS, read_check_rows
from communes import normalize_name
from datafile import merge_data
from departments import DEPT_NAMES, sector_dept
from dom_tables import TABLES as DOM_TABLES
from structure_names import is_hospital_unit
from paths import GHT_NPDC_TOWNS_FILE
from pdf_sources import PDF_SOURCES
import street_tables
from street_tables import STREET_SOURCES
from transcribed_cmps import read_transcribed_cmps

# {document key: department} of the overseas tables.
DOM_KEYS = {key: t.dept for t in DOM_TABLES for key in t.keys}

PSYCOM_DEPTS = {"75", "77", "78", "91", "92", "93", "94", "95"}
HDF_DEPTS = {"60", "02"}
INSEE_RE = re.compile(r"\d[\dAB]\d{3}")
SECTOR_RE = re.compile(r"\d[\dAB][GI]\d\d")
# Official communes with no ANAP row, neither under their code, nor under a
# former one, nor under the one they were split out of
# (data/anap-insee-restored.csv), that no official document gives both
# sectors of (commune_checks.fill_absent): under ten, some of them towns
# (Vitry-le-François 51649 and Bar-sur-Seine 10034 are simply absent from
# data/anap-zones.csv). The app says the commune is missing from the source.
# More would mean a broken merge between ANAP and geo.api.gouv.fr.
MAX_WITHOUT_SECTOR = 15
# Departments whose ANAP sectors take their CMPs from the F2RSM annuaire
# (hdf_parser.CMP_ONLY_DEPTS), the ones it has no CMP for (February 2025
# edition, checked by hand: none of these codes is in the PDF), and the ones
# a hospital document takes over (62G01: its CMP, shared with 62G02 in the
# annuaire, comes from the CH Calais page; the others: a hospital page or
# leaflet gives a CMP that moved or changed number since, e.g. 80G02: its
# Corbie CMP moved to the CH de Corbie per the EPSM de la Somme June 2026
# leaflet).
CMP_ONLY_DEPTS = {"59", "62", "80"}
NO_F2RSM_CMP = {"59G17", "80G08"}
F2RSM_OVERRIDDEN = {
    "59G05": "ghtpsy-cmp-hazebrouck-59g05-2026",
    "59G18": "epsm-lm-csm-trieste-59g18",
    "59G19": "ghtpsy-plaquette-59g19-2026",
    "59G22": "epsm-al-cmp-59g22",
    "59G30": "chvalenciennes-cmp-adultes-2026",
    "59G33": "chdenain-psychiatrie-adultes-2026",
    "59G34": "chdenain-psychiatrie-adultes-2026",
    "59I04": "epsm-al-cmp-59i04-nouveau-siecle",
    "59I09": "chvalenciennes-cmp-enfants-2026",
    "59I10": "chdenain-livret-2026",
    "62G01": "ch-calais-cmp-adultes",
    "62I02": "epsm-camiers-cmp-2026",
    "62I03": "ghtpsy-cmp-saint-omer-62i03-2026",
    "62I04": "ghtpsy-cmp-dolto-62i04-2025",
    "62I05": "ch-lens-pedopsychiatrie-2026",
    "62I06": "ch-henin-psychiatrie-infanto-juvenile-2026",
    "62I07": "ghat-structures-ville-pedopsychiatrie-2026",
    "62I08": "epsm-camiers-cmp-2026",
    "80G01": "epsm-somme-cmp-vivier",
    "80G02": "epsm-somme-cmp-capa-2026",
    "80I01": "epsm-somme-cmp-place-au-feurre-doullens",
    "80I02": "epsm-somme-cmp-jules-ferry-corbie",
    "80I03": "sante-fr-albert-cmp-enfant",
}
# Same for the CH Guillaume Régnier leaflet (regnier_parser.py, June 2025):
# the 35 sectors it runs, the others belong to the Saint-Malo and Redon
# hospitals.
REGNIER_SECTORS = {"35G03", "35G04", "35G05", "35G06", "35G07", "35G08", "35G09", "35G10", "35I02", "35I03", "35I04"}
# Same for the CH Gérard Marchant leaflet (marchant_parser.py, 2018): the 8
# Toulouse adult sectors, not the child ones (31I01-31I03).
MARCHANT_SECTORS = {f"31G0{n}" for n in range(1, 9)}
# Expected "g" of every sector that is not an ANAP one, and its department.
CMP_SOURCES = {"f2rsm-cmp": CMP_ONLY_DEPTS, "ghr-cmp": {"35"}, "chgm-cmp": {"31"}}
# The documents of transcribed_cmps.py with the departments of their sectors,
# e.g. {"epsan-secteurs": {"67"}}. A web page is cited as a whole (page 0).
# Not the "first" ones, which complete the IDF guides (web/data.jsonl), nor
# the "replace" ones of IDF sectors (the GHT Psy Sud Paris pages).
TRANSCRIBED = {key: cmps for key, cmps in read_transcribed_cmps().items() if not PDF_SOURCES[key].get("first") and not PDF_SOURCES[key].get("replace")}
TRANSCRIBED_SOURCES = {key: {sector_dept(c.code) for c in cmps} for key, cmps in TRANSCRIBED.items()}
# The pages of the CMPs grouped under another page (Cmp.source), cited by
# their structure only, e.g. "sante-fr-cmp-adulte-anduze-30g07".
GROUPED_SOURCES = {c.source for cmps in TRANSCRIBED.values() for c in cmps if c.source}
# The documents cross-checking the ANAP communes (commune_checks.py): the
# HdF arrêté and the hand-transcribed lists of data/commune-checks.csv,
# except those of Île-de-France communes (data.jsonl, see test_data.py).
CHECK_SOURCES = {"hdf-arrete", *(r.source for r in read_check_rows() if sector_dept(r.code) not in PSYCOM_DEPTS)}
# The commune search tools (COMMUNE_TOOLS), e.g. "pp33-communes", all outside
# Île-de-France.
TOOL_SOURCES = {key for key, tool in COMMUNE_TOOLS.items() if not set(tool["depts"]) <= PSYCOM_DEPTS}


def test_departments(france: dict) -> None:
    assert {c["d"] for c in france["communes"]} == set(DEPT_NAMES) - PSYCOM_DEPTS - HDF_DEPTS
    assert set(france["guides"]) == {"anap", "finess", *DOM_KEYS, *CMP_SOURCES, *TRANSCRIBED_SOURCES, *GROUPED_SOURCES, *STREET_SOURCES, *CHECK_SOURCES, *TOOL_SOURCES}
    assert france["units"] == []
    # Only the street tables have street rows (street_tables), and their
    # communes no ANAP parts.
    assert {c["insee"] for c in france["communes"] if c["streets"]} == {s["insee"] for s in STREET_SOURCES.values()}


def test_every_record_has_an_online_link(france: dict) -> None:
    """Each part and ANAP sector names an INSEE code the link template
    accepts (a town part of a street tool, its options); each sector with regional CMPs a page of its document, each
    one with FINESS CMPs a FINESS number (test_finess_parser.py). The overseas
    departments (dom_tables.py) cite the pages of their documents instead."""
    g = france["guides"]["anap"]
    assert g["link"].startswith("https://") and "{}" in g["link"]
    for c in france["communes"]:
        for p in c["parts"]:
            if c.get("g") in DOM_KEYS:
                assert isinstance(p["page"], int) and isinstance(p["pc"], int), (c["insee"], p)
            elif p.get("g", c["g"]) in STREET_SOURCES:
                # A town of a street tool (Hellemmes): its options of the tool.
                assert p["page"].isdigit() and p["pc"].isdigit(), (c["insee"], p)
            elif c["g"] in CHECK_SOURCES | TOOL_SOURCES:
                # A commune absent from the map (commune_checks.fill_absent):
                # the page, row or name of the document giving its sectors,
                # and of the one giving its child sector if another ("gc");
                # page 0 for a web page (Arcey, 21018).
                assert p["page"] != "" and p.get("gc", c["g"]) in CHECK_SOURCES | TOOL_SOURCES, (c["insee"], p)
            else:
                assert INSEE_RE.fullmatch(p["page"]), (c["insee"], p)
    for code, s in france["sectors"].items():
        if s["g"] in CMP_SOURCES:
            assert s["d"] in CMP_SOURCES[s["g"]] and isinstance(s["page"], int) and s["page"] > 0 and s["st"], code
        elif s["g"] in TRANSCRIBED_SOURCES:
            assert s["d"] in TRANSCRIBED_SOURCES[s["g"]] and isinstance(s["page"], int) and s["st"], code
        elif s["g"] in DOM_KEYS:
            assert s["d"] == DOM_KEYS[s["g"]] and isinstance(s["page"], int), code
        elif s["g"] == "finess":
            assert re.fullmatch(r"\d[\dAB]\d{7}", s["page"]) and s["st"], code
        else:
            assert s["g"] == "anap" and INSEE_RE.fullmatch(s["page"]), code
        assert SECTOR_RE.fullmatch(code) and sector_dept(code) == s["d"], code
        assert s["att"].startswith("Établissement"), code


def test_parts_point_to_known_sectors(data: dict, france: dict) -> None:
    """A part may name a sector of data.jsonl (a Somme commune with an Oise
    sector), so the check runs on both files merged, as the app does."""
    merged = merge_data(data, france)
    for c in france["communes"]:
        for p in c["parts"]:
            assert p["a"][2] == "G" and p["c"][2] == "I", (c["insee"], p)
            assert p["a"] in merged["sectors"] and p["c"] in merged["sectors"], (c["insee"], p)


def test_few_communes_without_sector(france: dict) -> None:
    missing = [c["insee"] for c in france["communes"] if not c["parts"] and not c["streets"]]
    assert len(missing) <= MAX_WITHOUT_SECTOR, missing
    assert all("g" not in c for c in france["communes"] if c["insee"] in missing)


def test_absent_communes_take_official_sectors(france: dict) -> None:
    # Verquigneul (62847) has no ANAP row; the HdF arrêté gives both ages
    # on two pages, the CPA de l'Ain commune tool both on one.
    by_insee = {c["insee"]: c for c in france["communes"]}
    assert by_insee["62847"]["g"] == "hdf-arrete"
    assert by_insee["62847"]["parts"] == [{"label": "Verquigneul", "part": "", "a": "62G12", "c": "62I04", "page": 65, "pc": 142}]
    assert by_insee["01096"]["parts"][0]["page"] == "chaveyriat"
    assert "pc" not in by_insee["01096"]["parts"][0]
    # Arcey (21018): its adult sector on one PTSM 21 page, its child one on
    # another, cited in "gc".
    assert by_insee["21018"]["g"] == "ptsm21-quetigny-p1"
    assert by_insee["21018"]["parts"][0]["gc"] == "ptsm21-petits-pas-p1"
    assert {x[1] for x in by_insee["21018"]["chk"]} == {"ptsm21-quetigny-p1", "ptsm21-petits-pas-p1"}


def test_every_sector_is_used(france: dict) -> None:
    used = {x for c in france["communes"] for p in c["parts"] for x in (p["a"], p["c"])}
    used |= {x for s in france["streets"] for x in s[4:6]}
    assert set(france["sectors"]) - used == set()


def test_known_communes(france: dict) -> None:
    """Checked on the ANAP map: Nice is split between 6 adult sectors with
    no quartier given, Afa (Corse-du-Sud) is in 2AG01 / 2AI01, and Marseille
    1er (an arrondissement, like Paris ones) in 13G11 / 13I06."""
    by_insee = {c["insee"]: c for c in france["communes"]}
    nice = by_insee["06088"]["parts"]
    assert len(nice) == 6 and {p["label"] for p in nice} == {"Nice"}
    assert {(p["a"], p["c"]) for p in by_insee["2A001"]["parts"]} == {("2AG01", "2AI01")}
    assert {(p["a"], p["c"]) for p in by_insee["13201"]["parts"]} == {("13G11", "13I06")}


def test_marseille_13g01_13g04_swap(france: dict) -> None:
    """ANAP swaps 13G01 and 13G04: the AP-HM page gives the 4e to Dr
    Chabannes, whose CMP Lafon fiche reads "secteur 13g04 4ème", and the
    10e to Pr Naudin (13G01, as in the 2017 ARS guide)."""
    by_insee = {c["insee"]: c for c in france["communes"]}
    assert {p["a"] for p in by_insee["13204"]["parts"]} == {"13G04"}
    assert {p["a"] for p in by_insee["13210"]["parts"]} == {"13G01"}
    assert "CMP (centre médico-psychologique) Lafon service Chabannes (AP-HM)" in [st["n"] for st in france["sectors"]["13G04"]["st"]]


def test_allier_child_swap(france: dict) -> None:
    """ANAP swaps 03I02 and 03I03 on their communes: Montluçon is in 03I03,
    the child sector of the CH de Montluçon (its Santé.fr fiches), Vichy in
    03I02, paired with the CH de Vichy."""
    by_insee = {c["insee"]: c for c in france["communes"]}
    assert {p["c"] for p in by_insee["03185"]["parts"]} == {"03I03"}
    assert {p["c"] for p in by_insee["03310"]["parts"]} == {"03I02"}
    assert "Montlucon" in france["sectors"]["03I03"]["att"]


def test_multi_etablissement_sector(france: dict) -> None:
    assert france["sectors"]["63I01"]["att"].startswith("Établissements désignés (selon la commune) : ")


def test_f2rsm_cmps(france: dict) -> None:
    """Every ANAP sector of the 59, 62 and 80 has its F2RSM CMPs, except the
    known gaps, and nowhere else. Checked by hand in the annuaire (page 38):
    59I13, the child sector of Wattrelos, has a CMP at Roubaix, with its
    phone. 62I08, absent from the map, is the sector of Berck (62108) for
    the arrêté and the annuaire (anap_parser.RENUMBERED): it has their CMPs
    at Auchy-lès-Hesdin, Berck and Étaples (pages 43, 46), and the EPSM de
    Camiers."""
    for code, s in france["sectors"].items():
        if code in F2RSM_OVERRIDDEN:
            assert s["g"] == F2RSM_OVERRIDDEN[code], code
            continue
        expected = s["d"] in CMP_ONLY_DEPTS and code not in NO_F2RSM_CMP
        assert (s["g"] == "f2rsm-cmp") == expected, code
    s = france["sectors"]["59I13"]
    assert s["page"] == 38
    # ">=": the structures also have their position ("ll", geocode.py).
    roubaix = {"n": "CMP (centre médico-psychologique) infanto-juvénile", "a": "304, avenue Alfred Motte, 59100 Roubaix", "p": ["03 20 75 09 81"]}
    assert any(st.items() >= roubaix.items() for st in s["st"])
    s = france["sectors"]["62I08"]
    assert s["g"] == "epsm-camiers-cmp-2026" and s["att"] == "Établissement désigné : EPSM IDAC de Camiers"
    assert {st["a"].rsplit(" ", 1)[-1] for st in s["st"] if not is_hospital_unit(st["n"])} == {"Auchy-les-Hesdin", "Berck", "Étaples"}
    berck = next(c for c in france["communes"] if c["insee"] == "62108")
    assert {p["c"] for p in berck["parts"]} == {"62I08"}


def test_regnier_cmps(france: dict) -> None:
    """The sectors of the CH Guillaume Régnier have the structures of its
    leaflet, and only those. Checked by hand in the PDF: "Secteur
    G03-G12" (page 4) is ANAP's 35G03, whose first structure is the CMP St
    Exupéry; 35G05 only lists its day centre (page 9). The full-time units
    of the CGLPL report come after the leaflet structures."""
    for code, s in france["sectors"].items():
        assert (s["g"] == "ghr-cmp") == (code in REGNIER_SECTORS), code
    s = france["sectors"]["35G03"]
    assert s["page"] == 4
    assert s["st"][0].items() >= {"n": "CMP (centre médico-psychologique) - St Exupéry", "a": "5 square Saint-Exupéry, 35000 RENNES", "p": ["02 99 63 54 55"]}.items()
    assert [st["n"] for st in france["sectors"]["35G05"]["st"] if not is_hospital_unit(st["n"])] == ["Centre Thérapeutique de Jour - Les Colombes"]
    assert "35G12" not in france["sectors"] and "35I09" not in france["sectors"]


def test_marchant_cmps(france: dict) -> None:
    """The Toulouse adult sectors have the CMP of the CH Gérard Marchant
    leaflet, with the quartiers it serves, and only those. Checked by hand
    in the PDF (page 2): the CMP des Arènes serves sectors 2 and 6, each
    with its own quartiers; sector 7 is the CHU one. The Santé.fr fiche of
    the CMP outside Toulouse ("append") comes after it, without taking the
    sector's citation (Colomiers for 31G06); the fiche of a leaflet CMP
    dates it, adding its own line (Arènes: 23 83 for sector 6). The
    full-time units of the CGLPL report come after the CMPs."""
    for code, s in france["sectors"].items():
        assert (s["g"] == "chgm-cmp") == (code in MARCHANT_SECTORS), code
    arenes = [st for st in france["sectors"]["31G06"]["st"] if not is_hospital_unit(st["n"])]
    assert len(arenes) == 2 and france["sectors"]["31G06"]["page"] == 2
    assert {k: arenes[1][k] for k in "nap"} == {"n": "CMP (centre médico-psychologique) adulte de Colomiers", "a": "45 Rue du Prat, 31770 Colomiers", "p": ["05 61 43 45 20"]}
    assert {k: arenes[0][k] for k in "napg"} == {"n": "CMP (centre médico-psychologique) des Arènes", "a": "2 et 4, rue de Négogousses, 31000 Toulouse",
                                                 "p": ["05 62 74 23 70", "05 62 74 23 83"], "g": "sante-fr-cmp-adulte-toulouse-31g06"}
    assert arenes[0]["note"].startswith("Quartiers de Toulouse : Casselardit, Purpan, Lardenne, Barigoude,")
    assert "Le Mirail" in france["sectors"]["31G02"]["st"][0]["note"]
    assert france["sectors"]["31G07"]["st"][0]["n"] == "CMP (centre médico-psychologique) La Grave - CHU (centre hospitalier universitaire)"


def test_grouped_cmps_cite_their_own_page(france: dict) -> None:
    """A sector cites the page of its first CMP; a CMP transcribed from
    another page cites that one ("g"), so the app links each CMP to its
    own source: 30G07 cites the Santé.fr fiche of its Anduze CMP (so that
    CMP carries no "g"), its Ganges and Le Vigan CMPs their own fiches."""
    s = france["sectors"]["30G07"]
    assert s["g"] == "sante-fr-cmp-adulte-anduze-30g07"
    by_name = {x["n"]: x.get("g") for x in s["st"]}
    assert by_name["CMP (centre médico-psychologique) adulte d'Anduze (CH Le Mas Careiron)"] is None
    assert by_name["CMP (centre médico-psychologique) adultes de Ganges"] == "sante-fr-cmp-adultes-ganges-30g07"
    assert by_name["CMP (centre médico-psychologique) adulte du Vigan (CH Le Mas Careiron)"] == "sante-fr-cmp-adulte-le-vigan"
    assert {x["g"] for v in france["sectors"].values() for x in v["st"] if "g" in x} <= set(france["guides"])


def test_toulouse_overlaps_are_issues(france: dict) -> None:
    """The quartiers the Marchant leaflet lists under two sectors are issues
    of france.jsonl, on Toulouse, citing the leaflet (shown on the Toulouse
    card by the app and on its Markdown page)."""
    overlaps = [i for i in france["issues"] if i["kind"] == "overlap"]
    assert len(overlaps) == 5
    assert all(i["insee"] == ["31555"] and i["src"][0][0] == "chgm-cmp" for i in overlaps)
    # Every cited source is in the file, so the app can link it.
    assert {key for i in france["issues"] for key, *_ in i["src"]} <= set(france["guides"])


def test_cmp_gaps_are_issues(france: dict) -> None:
    """The sectors a regional CMP document has no CMP for carry a "nocmp"
    issue (shown on their card), and the CMPs of the sectors the map does
    not know (the adolescent intersector 35I09 of the Régnier leaflet) an
    "orphan" one (status page)."""
    nocmp = {c for i in france["issues"] if i["kind"] == "nocmp" for c in i["codes"]}
    assert NO_F2RSM_CMP <= nocmp
    assert {"31I01", "31I02", "31I03"} <= nocmp
    orphans = {c for i in france["issues"] if i["kind"] == "orphan" for c in i["codes"]}
    assert orphans == {"35I09"}
    # A nocmp issue names a sector of the file, so the app shows it.
    assert nocmp <= set(france["sectors"])


def test_hdf_arrete_cross_check(france: dict) -> None:
    """The ANAP communes of the Nord, Pas-de-Calais and Somme are checked
    against the HdF arrêté (commune_checks.py): Amiens is confirmed for both
    kinds, the Pas-de-Calais child renumbering (62I08 in the arrêté, 62I02
    on the map) is one issue for all its communes, Berck among them, and
    Cambrai, split by the map but not by the arrêté, is neither for the
    adult sector. Berck is confirmed for both kinds, its child sector being
    renumbered (anap_parser.RENUMBERED), and the renumbering is one issue
    citing the arrêté, the annuaire and the map."""
    by_insee = {c["insee"]: c for c in france["communes"]}

    def hdf(insee: str) -> list[str]:
        # Kinds the arrêté confirms; F2RSM checks the same communes too.
        return [k for k, src, *_ in by_insee[insee].get("chk", []) if src == "hdf-arrete"]

    assert hdf("80021") == ["a", "c"]
    assert hdf("59122") == ["c"]
    checks = [i for i in france["issues"] if i["src"][0][0] == "hdf-arrete"]
    assert not [i for i in checks if "59122" in i["insee"]]
    assert hdf("62108") == ["a", "c"]
    (berck,) = [i for i in checks if "62108" in i["insee"]]
    assert berck["kind"] == "mismatch" and berck["codes"] == ["62I02", "62I08"] and len(berck["insee"]) > 250
    assert [k for k, *_ in berck["src"]] == ["hdf-arrete", "f2rsm-cmp", "anap"]
    # Nearly all of the Somme is confirmed for both kinds.
    somme = [c for c in france["communes"] if c["d"] == "80"]
    assert sum(len(hdf(c["insee"])) == 2 for c in somme) > 0.95 * len(somme)


def test_decisive_map_moves_communes(france: dict) -> None:
    """The CH de Dieppe sector map of 2023, flagged "decisive", moves
    Foucarmont (76278) alone from its ANAP sector 76G06 to 76G12, which it
    confirms, the map's sector staying shown in a mismatch issue."""
    (foucarmont,) = [c for c in france["communes"] if c["insee"] == "76278"]
    assert foucarmont["parts"][0]["a"] == "76G12"
    assert ["a", "ch-dieppe-empp-2023", 1] in foucarmont["chk"]
    (issue,) = [i for i in france["issues"] if "76278" in i.get("insee", []) and i["kind"] == "mismatch"]
    assert issue["codes"] == ["76G06", "76G12"] and [k for k, *_ in issue["src"]] == ["ch-dieppe-empp-2023", "anap"]


def test_decisive_table_dated_by_its_publication(france: dict) -> None:
    """The CH du Rouvray commune table, printed 09/02/2015 but put online in
    June 2019, after the ANAP data (about 2018), is decisive: Ry (76548)
    goes from its ANAP child sector 76I03 to 76I02, Pavilly (76495) from
    76I01 to 76I03."""
    parts = {c["insee"]: c["parts"][0] for c in france["communes"] if c["insee"] in ("76548", "76495")}
    assert (parts["76548"]["c"], parts["76495"]["c"]) == ("76I02", "76I03")
    (issue,) = [i for i in france["issues"] if "76548" in i.get("insee", []) and i["kind"] == "mismatch"]
    assert issue["codes"] == ["76I03", "76I02"] and [k for k, *_ in issue["src"]] == ["ch-rouvray-secteurs-communes-2019", "anap"]


def test_decisive_tool_in_its_departments_only(france: dict) -> None:
    """The commune search of the Association Hospitalière Sainte-Marie is
    decisive in the Ardèche and the Drôme only: it moves Livron-sur-Drôme
    (26165) from the 26G04 of the CH Drôme Vivarais to the Privas sector
    07G03, but not Saint-Cézaire-sur-Siagne (06118), which it gives the
    Cagnes-sur-Mer CMP of 06G06 amid the 06G01 of the CH de Grasse."""
    parts = {c["insee"]: c["parts"][0] for c in france["communes"] if c["insee"] in ("26165", "06118")}
    assert (parts["26165"]["a"], parts["26165"]["c"]) == ("07G03", "07I01")
    assert parts["06118"]["a"] == "06G01"


def test_transcribed_page_keeps_all_cmps(france: dict) -> None:
    """A transcribed page replaces the FINESS CMPs of its sector, so it must
    list them all: the GH Rance Émeraude CMPEA page gives 35I01 its two
    antennas, which FINESS had, besides Saint-Malo."""
    names = {s["n"] for s in france["sectors"]["35I01"]["st"]}
    assert {"CMPEA (centre médico-psychologique pour enfants et adolescents) de Saint-Malo", "CMPEA (centre médico-psychologique pour enfants et adolescents) de Baguer-Pican", "CMPEA (centre médico-psychologique pour enfants et adolescents) de Dinard"} <= names


def test_rows_without_postcode_drop_their_finess_copy(france: dict) -> None:
    """A source row without postcode (the CH Châteauroux-Le Blanc page gives
    "9 bis Bd Chanzy" under the heading of its town) drops the FINESS copy at
    the same address, while a FINESS unit sharing only the central phone of
    another site stays (the Mer antenna of 41G02, phone of the Blois CMP)."""
    names = lambda code: [x["n"] for x in france["sectors"][code]["st"]]  # noqa: E731
    assert "Centre Medico Psychologiques Enfants le Blanc" not in names("36I01")
    assert "CMP (centre médico-psychologique) enfants du Blanc (CH Châteauroux-Le Blanc)" in names("36I01")
    assert "CMP (centre médico-psychologique) Adultes Antenne de Mer" in names("41G02")


def test_finess_units_at_one_address_stay_after_a_page(france: dict) -> None:
    """In a sector led by a page of its own (here the Vinatier directory,
    "keep_finess"), two FINESS units at one address are two structures:
    the CMP Louis Becker and the perinatal CMP LAPS, 136 rue Louis Becker."""
    names = [x["n"] for x in france["sectors"]["69I04"]["st"]]
    assert "CMP (centre médico-psychologique) Louis Becker" in names
    assert any(n.startswith("CMP (centre médico-psychologique) Laps") for n in names)


def test_moved_finess_cmp_with_same_phone_is_dropped(france: dict) -> None:
    """A FINESS CMP with the phone of a transcribed CMP is that CMP, so no
    FINESS copy is shown (Ussel: 8 rue de Grammont at FINESS and on the
    Santé.fr fiche, newer than the DAC 19 card at 28 avenue Jean Jaurès);
    a neighbour with its own phone stays."""
    ussel = [x for x in france["sectors"]["19G03"]["st"] if "Grammont" in x["a"]]
    assert [x.get("g") for x in ussel] == ["sante-fr-cmp-adultes-ussel"]
    assert any(x["n"] == "CMP (centre médico-psychologique) Ados CH (centre hospitalier) St Nazaire" for x in france["sectors"]["44I04"]["st"])


def test_tours_streets(data: dict, france: dict) -> None:
    """Tours has the street table of the CHRU tool instead of its 2 ANAP
    parts (37G01, 37G02): the tool also gives 37G03 (Psychiatrie D, whose
    page names the sector). Each row links the tool's result for the street
    ("page" is its id), e.g. rue de Belle-Isle, option 9600: Psychiatrie D."""
    merged = merge_data(data, france)
    tours = next(c for c in merged["communes"] if c["insee"] == "37261")
    assert tours["streets"] and tours["parts"] == [] and tours["g"] == "chu-tours-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is tours]
    assert {s[4] for s in rows} == {"37G01", "37G02", "37G03"} and {s[5] for s in rows} == {"37I02"}
    assert ["Belle-Isle rue", "", [], "37G03", "37I02", 9600] in [[s[0], *s[2:]] for s in rows]
    assert all(isinstance(s[6], int) and "(" not in s[0] and ")" not in s[0] for s in rows)
    assert "{}" in france["guides"]["chu-tours-rues"]["link"]


def test_lemans_streets(data: dict, france: dict) -> None:
    """Le Mans has the street table of the EPSM de la Sarthe tool instead of
    its 3 ANAP parts (72G04, 72G06, 72G07): the tool also gives 72G01, 72G03
    and 72G05 (Frantz Fanon, Allonnes), and no child sector (its child CMPs
    have no code). A parenthesis naming several types gives a row for each,
    e.g. "LUXEMBOURG (ALLEE, PLACE et RUE DU)"."""
    merged = merge_data(data, france)
    lemans = next(c for c in merged["communes"] if c["insee"] == "72181")
    assert lemans["streets"] and lemans["parts"] == [] and lemans["g"] == "epsm-sarthe-le-mans-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is lemans]
    assert {s[4] for s in rows} == {f"72G0{n}" for n in (1, 3, 4, 5, 6, 7)} and {s[5] for s in rows} == {""}
    assert ["11 Novembre rue", "", [], "72G06", "", 1] in [[s[0], *s[2:]] for s in rows]
    assert {s[0] for s in rows} >= {"Luxembourg allée", "Luxembourg place", "Luxembourg rue"}


def test_orleans_streets(data: dict, france: dict) -> None:
    """Orléans has the street table of the EPSM du Loiret tool instead of its
    4 ANAP parts: CMP Chanzy (45G03), Frantz Fanon (45G02), La Source (45G05),
    Nord-Est (45G01, deduced), a few streets to the CMPs of Fleury (45G01) or
    Saint-Jean-de-Braye (45G04); child CMP La Bascule (45I01) or Bourgogne
    (45I02). Each row links the tool, its page being the street id."""
    merged = merge_data(data, france)
    orleans = next(c for c in merged["communes"] if c["insee"] == "45234")
    assert orleans["streets"] and orleans["parts"] == [] and orleans["g"] == "epsm-loiret-orleans-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is orleans]
    assert {s[4] for s in rows} >= {"45G01", "45G02", "45G03", "45G04", "45G05"} and {s[5] for s in rows} >= {"45I01", "45I02"}
    assert ["Acacias place", "", [], "45G03", "45I02", 2060] in [[s[0], *s[2:]] for s in rows]
    assert ["Acadiens", "", [], "45G01", "45I01", 2061] in [[s[0], *s[2:]] for s in rows]
    # Streets the tool has no adult CMP for are left out, e.g. its "NOM DES RUES" heading.
    assert not any(s[6] in (2837, 2908) for s in rows)
    # The CMPs of the tool give 45G03 and 45G05 their page structures, e.g. Chanzy,
    # next to the full-time units of the EPSM's intra-crisis pathway.
    for code, cmp in (("45G03", "CMP (centre médico-psychologique) adultes Orléans Chanzy"), ("45G05", "CMP (centre médico-psychologique) adultes Orléans La Source")):
        assert [st["n"] for st in france["sectors"][code]["st"] if not is_hospital_unit(st["n"])] == [cmp]


def test_dijon_streets(data: dict, france: dict) -> None:
    """Dijon has the streets of the CMP pages of the PTSM 21 site instead of
    its 2 ANAP parts: CMP Carnot (21G05) or Les Coteaux du Suzon (21G02);
    child CMP Is-sur-Tille (21I01) or Petits Pas (21I02), none for the
    streets the child pages spell or cut differently. Each row links the
    page of its street on the site."""
    merged = merge_data(data, france)
    dijon = next(c for c in merged["communes"] if c["insee"] == "21231")
    assert dijon["streets"] and dijon["parts"] == [] and dijon["g"] == "ptsm21-dijon-rues"
    rows = [[s[0], *s[2:]] for s in merged["streets"] if merged["communes"][s[1]] is dijon]
    assert {s[3] for s in rows} == {"21G02", "21G05"} and {s[4] for s in rows} == {"21I01", "21I02", ""}
    assert ["Brosses boulevard", "Impairs 7 > Fin", [[1, 7, None]], "21G02", "21I01", "boulevard-de-brosses-impairs-7-a-fin"] in rows
    # "AVENUE JEANJAURES" of the adult page is "AVENUE JEAN JAURES" on the child ones.
    assert ["Jeanjaures avenue", "", [], "21G05", "21I01", "avenue-jeanjaures"] in rows
    assert sum(not s[4] for s in rows) < 0.1 * len(rows)


def test_tarbes_streets(data: dict, france: dict) -> None:
    """Tarbes has the street table of the Hôpitaux de Lannemezan search
    instead of its 3 ANAP parts: pole Tarbes Nord (65G01) or Tarbes Sud
    (65G02), child 65I01 (the only one the ANAP map gives there). Its two
    ranges without parity are the two sides, e.g. "Duparc (Henri)du 1 au 19
    et du 2 au 14"."""
    merged = merge_data(data, france)
    tarbes = next(c for c in merged["communes"] if c["insee"] == "65440")
    assert tarbes["streets"] and tarbes["parts"] == [] and tarbes["g"] == "ch-lannemezan-tarbes-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is tarbes]
    assert {s[4] for s in rows} == {"65G01", "65G02"} and {s[5] for s in rows} == {"65I01"}
    assert ["Nansouty", "", [], "65G02", "65I01", "Nansouty (de)"] in [[s[0], *s[2:]] for s in rows]
    assert ["Henri Duparc", "Impairs 1 > 19 - Pairs 2 > 14"] in [s[0:1] + s[2:3] for s in rows]


def test_lille_streets(data: dict, france: dict) -> None:
    """Lille has the street table of the GHT Psychiatrie NPDC tool instead
    of its ANAP parts: adult CMPs 59G22, 59G23, 59G24, child CMP 59I04, the
    child of the 59G23 streets (an error of the tool) the 59I05 the ANAP map
    pairs with it. The former commune of Lomme, absent from the tool, keeps
    its ANAP part (59G20 / 59I04) with its own source; Hellemmes, a town of
    the tool absent from the ANAP map, gets the tool's part (SMPP Antonin
    Artaud, 59G21 / CMP 59I06), its town options as pages, and is an alias."""
    merged = merge_data(data, france)
    lille = next(c for c in merged["communes"] if c["insee"] == "59350")
    assert lille["streets"] and lille["g"] == "ght-psy-npdc-lille-rues"
    assert [(p["part"], p["a"], p["c"], p.get("g")) for p in lille["parts"]] == [("ancienne commune Lomme", "59G20", "59I04", "anap"), ("commune associée Hellemmes", "59G21", "59I06", None)]
    assert (lille["parts"][1]["page"], lille["parts"][1]["pc"]) == ("7663", "247") and "Hellemmes" in lille["alias"]
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is lille]
    assert {s[4] for s in rows} == {"59G22", "59G23", "59G24"} and {s[5] for s in rows} == {"59I04", "59I05"}
    assert ["Abélard rue", "", [], "59G24", "59I04", 5347] in [[s[0], *s[2:]] for s in rows]
    assert ["Adonides rue", "", [], "59G23", "59I05", 5351] in [[s[0], *s[2:]] for s in rows]


def test_roubaix_streets(data: dict, france: dict) -> None:
    """Roubaix has the street table of the GHT Psychiatrie NPDC tool instead
    of its ANAP parts: adult CMPs 59G12 (Philippe Paumelle), 59G13, 59G14,
    child CMP 59I07, the child of the streets where the tool errs left
    blank (the ANAP pairing 59G13 / 59I13 contradicts the tool)."""
    merged = merge_data(data, france)
    roubaix = next(c for c in merged["communes"] if c["insee"] == "59512")
    assert roubaix["streets"] and roubaix["parts"] == [] and roubaix["g"] == "ght-psy-npdc-roubaix-rues"
    rows = [[s[0], *s[2:]] for s in merged["streets"] if merged["communes"][s[1]] is roubaix]
    assert {s[3] for s in rows} == {"59G12", "59G13", "59G14"} and {s[4] for s in rows} == {"59I07", ""}
    assert next(s for s in rows if s[-1] == 6625)[3:5] == ["59G13", "59I07"]
    assert next(s for s in rows if s[-1] == 6640)[3:5] == ["59G12", ""]


# (INSEE, "a" or "c") whose sector in the GHT Psychiatrie NPDC tool differs
# from the ANAP one: the child sector 59I07 the tool gives east of Roubaix
# where the ANAP map has 59I13 (the contradiction of test_roubaix_streets),
# Lesquin 59I06 against 59I05, Mouvaux sent to the crisis unit of 59G16 (not
# a CMP), Calonne-Ricouart and Gosnay to the CMP of Saint-Omer 62I03, far
# from the Béthune area of their ANAP sector 62I04.
GHT_NPDC_TOWN_DIFFS = {
    ("59299", "c"), ("59332", "c"), ("59339", "c"), ("59367", "c"), ("59522", "c"), ("59598", "c"), ("59650", "c"),
    ("59343", "c"), ("59421", "a"), ("62194", "c"), ("62377", "c"),
}


def test_ght_npdc_towns_agree_with_anap(france: dict) -> None:
    """The adult and child sectors of the towns of the GHT Psychiatrie NPDC
    tool (data/towns-ght-npdc.csv, parser/fetch_lille_streets.py --towns)
    are those of the ANAP map, or one of them for a town split between
    several, but for GHT_NPDC_TOWN_DIFFS. The tool also lists hamlets and
    former communes (Malo-les-Bains, Petite-Synthe), skipped, and leaves a
    sector blank where its search fails."""
    communes: dict[str, list[dict]] = {}
    for c in france["communes"]:
        if c["d"] in ("59", "62"):
            for name in {normalize_name(n) for n in [c["name"], *c.get("alias", [])]}:
                communes.setdefault(name, []).append(c)
    checked, diffs = 0, set()
    with GHT_NPDC_TOWNS_FILE.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            match = communes.get(normalize_name(row["ville"]), [])
            if len(match) != 1:
                continue
            c = match[0]
            for age, k in (("adulte", "a"), ("enfant", "c")):
                tool = set(row[f"secteur_{age}"].split())
                anap = {p[k] for p in c["parts"] if p.get(k)} or ({c[k]} if c.get(k) else set())
                if tool and anap:
                    checked += 1
                    if not tool & anap:
                        diffs.add((c["insee"], k))
    assert checked > 900 and diffs == GHT_NPDC_TOWN_DIFFS

def test_toulouse_streets(data: dict, france: dict) -> None:
    """Toulouse has the street table of the CH Gérard Marchant tool instead
    of its ANAP parts: its 8 adult sectors and 3 child ones, the child
    segments cutting the adult ones (street_tables.toulouse_rows), the
    numbers without child segment with an empty child sector. Each row
    links the tool's search for the street name ("page"), e.g. allée de
    Brienne 1 à 43: CMP 45 (La Grave, 31G07), child CMP 39 (CHU, 31I01)."""
    merged = merge_data(data, france)
    toulouse = next(c for c in merged["communes"] if c["insee"] == "31555")
    assert toulouse["streets"] and toulouse["parts"] == [] and toulouse["g"] == "chgm-toulouse-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is toulouse]
    assert {s[4] for s in rows} == MARCHANT_SECTORS and {s[5] for s in rows} == {"31I01", "31I02", "31I03", ""}
    # Few blanks (224 of 4330 in 2026-12): streets missing from the child
    # segments, numbers between two segments of different child CMPs.
    assert sum(not s[5] for s in rows) < len(rows) / 10
    assert ["Brienne allée", "1 > 43", [[None, 1, 43]], "31G07", "31I01", "BRIENNE"] in [[s[0], *s[2:]] for s in rows]
    assert all(isinstance(s[6], str) and s[6] and s[3] for s in rows)


@pytest.mark.parametrize(
    ("insee", "pairs", "row"),
    [
        # Mulhouse: "RUE DE THANN - N° impairs 1 à 17", CH-MULHOUSE-7.
        (
            "68224",
            {("68G06", "68I03"), ("68G07", "68I03"), ("68G08", "68I02"), ("68G09", "68I03")},
            ["Thann rue", "Impairs 1 > 17", [[1, 1, 17]], "68G07", "68I03", "ch-mulhouse-7"],
        ),
        # Strasbourg: "BD DU PRESIDENT WILSON (numéros impairs 1 à 3 et
        # numéros pairs 2 à 26 )", EPSAN-BRUMATH-8. The ANAP map pairs 67G04
        # with 67I01 and 67I03: its streets get no child sector.
        (
            "67482",
            {("67G04", ""), ("67G08", "67I03"), ("67G09", "67I03"), ("67G10", "67I03")},
            ["President Wilson boulevard", "Impairs 1 > 3 - Pairs 2 > 26", [[1, 1, 3], [0, 2, 26]], "67G08", "67I03", "epsan-brumath-8"],
        ),
        # Colmar: "RUE SCHWENDI coté impair +Numéros pairs 2 à 12", CH-ROUFFACH-3.
        (
            "68066",
            {("68G01", "68I01"), ("68G02", "68I01"), ("68G03", "68I01")},
            ["Schwendi rue", "Impairs 1 > Fin - Pairs 2 > 12", [[1, 1, None], [0, 2, 12]], "68G03", "68I01", "ch-rouffach-3"],
        ),
    ],
)
def test_rouffach_streets(data: dict, france: dict, insee: str, pairs: set, row: list) -> None:
    """Mulhouse, Strasbourg and Colmar have the street lists of the CH de
    Rouffach search pages instead of their ANAP parts, the child sector being
    the one the ANAP map pairs with the adult one. Streets cut between
    services carry their house numbers, parsed whatever their spelling ("N°",
    "numéros", "coté impair"), none left in the labels. Each row links the
    page of its service."""
    merged = merge_data(data, france)
    commune = next(c for c in merged["communes"] if c["insee"] == insee)
    key = next(k for k, src in STREET_SOURCES.items() if src["insee"] == insee)
    assert key.startswith("ch-rouffach-") and commune["streets"] and commune["parts"] == [] and commune["g"] == key
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is commune]
    assert {(s[4], s[5]) for s in rows} == pairs
    assert row in [[s[0], *s[2:]] for s in rows]
    assert all(s[3] is not None and not re.search(r"N°|num[ée]ros|[()]", s[0], re.IGNORECASE) for s in rows)


def test_nancy_streets(data: dict, france: dict) -> None:
    """Nancy has the street table of the CPN tool instead of its 5 ANAP
    parts: the CMP Jacquard (54G04, child 54I04, the only one the ANAP map
    pairs with it) or the CMP des Prés (54G05, which the map pairs with 54I02
    and 54I04: no child sector). Streets cut between CMPs carry their house
    numbers, e.g. "Avenue de Boufflers - N° impairs du N°53 à 271": 54G04.
    Each row links the page of its CMP."""
    merged = merge_data(data, france)
    nancy = next(c for c in merged["communes"] if c["insee"] == "54395")
    assert nancy["streets"] and nancy["parts"] == [] and nancy["g"] == "cpn-nancy-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is nancy]
    assert {(s[4], s[5]) for s in rows} == {("54G04", "54I04"), ("54G05", "")}
    assert ["Boufflers avenue", "Impairs 53 > 271", [[1, 53, 271]], "54G04", "54I04", "cmp-jacquard"] in [[s[0], *s[2:]] for s in rows]
    assert all(s[3] is not None and "N°" not in s[0] and " - " not in s[0] for s in rows)


def test_reims_streets(data: dict, france: dict) -> None:
    """Reims has the street list of the EPSM de la Marne (2013) instead of
    its 4 ANAP parts, the child sector being the only one the ANAP map gives
    there (51I03). Ranges are parities between the name and the type, e.g.
    "Louvois  pair(62-98)&(146-152) (rue de)", page 28: 51G10. Each row
    links its page of the PDF."""
    merged = merge_data(data, france)
    reims = next(c for c in merged["communes"] if c["insee"] == "51454")
    assert reims["streets"] and reims["parts"] == [] and reims["g"] == "epsm-marne-reims-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is reims]
    assert {s[4] for s in rows} == {"51G04", "51G05", "51G06", "51G10"} and {s[5] for s in rows} == {"51I03"}
    assert ["Louvois rue", "Pairs 62 > 98 - Pairs 146 > 152", [[0, 62, 98], [0, 146, 152]], "51G10", "51I03", 28] in [[s[0], *s[2:]] for s in rows]
    assert all(isinstance(s[6], int) and s[3] is not None and "(" not in s[0] for s in rows)


def test_rouen_streets(data: dict, france: dict) -> None:
    """Rouen has the street list of the CH du Rouvray (2019) instead of its
    3 ANAP parts, each street with its adult sector number and child sector,
    e.g. "Beauvoisine (rue) 1 à 67 et 2 à 68", page 2: 76G05 and 76I03. A
    street of several types gives a row for each ("Abbé Colas (impasse,
    rue)"). Each row links its page of the PDF."""
    merged = merge_data(data, france)
    rouen = next(c for c in merged["communes"] if c["insee"] == "76540")
    assert rouen["streets"] and rouen["parts"] == [] and rouen["g"] == "rouvray-rouen-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is rouen]
    assert {(s[4], s[5]) for s in rows} == {("76G03", "76I02"), ("76G05", "76I03"), ("76G09", "76I01")}
    labels = [[s[0], *s[2:]] for s in rows]
    assert ["Beauvoisine rue", "Impairs 1 > 67 - Pairs 2 > 68", [[1, 1, 67], [0, 2, 68]], "76G05", "76I03", 2] in labels
    assert {"Abbé Colas impasse", "Abbé Colas rue"} <= {s[0] for s in rows}
    assert all(isinstance(s[6], int) and s[3] is not None and "(" not in s[0] for s in rows)


def test_grenoble_streets(data: dict, france: dict) -> None:
    """Grenoble has the street list of the CH Alpes-Isère (2025) instead of
    its 4 ANAP parts, each street with its adult CMP's sector and the only
    child sector the ANAP map pairs with it, e.g. "Avenue d'Alsace Lorraine
    du 37 et plus côté impair ; 28 et plus côté pair", page 6: CMP Lucien
    Bonnafé, 38G08 and 38I02. A second name in parenthesis gives a second
    row. Each row links its page of the PDF, and the sectors list the
    Grenoble CMPs of their unit pages."""
    merged = merge_data(data, france)
    grenoble = next(c for c in merged["communes"] if c["insee"] == "38185")
    assert grenoble["streets"] and grenoble["parts"] == [] and grenoble["g"] == "chai-grenoble-rues"
    rows = [s for s in merged["streets"] if merged["communes"][s[1]] is grenoble]
    assert {(s[4], s[5]) for s in rows} == {("38G01", "38I01"), ("38G03", "38I01"), ("38G08", "38I02")}
    labels = [[s[0], *s[2:]] for s in rows]
    assert ["Alsace Lorraine avenue", "Impairs 37 > Fin - Pairs 28 > Fin", [[1, 37, None], [0, 28, None]], "38G08", "38I02", 6] in labels
    assert {"Paul Vallier place", "Paul Gariboldy place"} <= {s[0] for s in rows}
    assert all(isinstance(s[6], int) and s[3] is not None and "(" not in s[0] for s in rows)
    assert "37 rue de Turenne, 38000 Grenoble" in {s["a"] for s in france["sectors"]["38G08"]["st"]}


@pytest.mark.parametrize("module", [m.name for m in pkgutil.iter_modules(street_tables.__path__)])
def test_street_tables_doctests(module: str) -> None:
    """The label parsers of each city module of street_tables, e.g. tours_label("BELLE-ISLE (rue de)")."""
    assert doctest.testmod(importlib.import_module(f"street_tables.{module}")).failed == 0
