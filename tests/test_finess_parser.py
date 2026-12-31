"""
Tests of the FINESS deduction (parser/finess_parser.py): its examples, then
the cases where a CMP must not be attached, then the built file.

Written with Claude Code.
"""

import csv
import doctest
from dataclasses import replace
from pathlib import Path

import pytest

import finess_parser
import sector_assembly
from finess_parser import REPORTED, attach, read_notes, same_structure, unmatched_notes
from hdf_parser import Cmp
from pdf_sources import PDF_SOURCES
from paths import FINESS_FILE, FINESS_NOTES_FILE, STRUCTURE_NOTES_FILE
from sector_assembly import read_structure_notes
from acronyms import expand_keys

ENTRIES = [
    {"insee": "01053", "name": "Bourg-en-Bresse", "parts": [{"a": "01G01", "c": "01I01"}]},
    # A city split between two adult sectors, like Nantes.
    {"insee": "44109", "name": "Nantes", "parts": [{"a": "44G01", "c": "44I01"}, {"a": "44G02", "c": "44I01"}]},
    {"insee": "69388", "name": "Lyon 8e Arrondissement", "parts": [{"a": "69G08", "c": "69I03"}]},
]
CODES = {"01G01", "01I01", "44G01", "44G02", "44I01", "69G08", "69I03"}


def row(name: str, dept: str = "01", commune: str = "053", cp: str = "01000 BOURG EN BRESSE") -> dict[str, str]:
    """A FINESS CMP row (fetch_finess.COLUMNS) with a given name."""
    return {
        "nofinesset": f"{dept}0000001", "categetab": "156", "rs": name, "rslongue": name, "departement": dept,
        "commune": commune, "numvoie": "1", "compvoie": "", "typvoie": "R", "voie": "DU PONT", "lieuditbp": "",
        "ligneacheminement": cp, "telephone": "",
    }  # fmt: skip


def codes(name: str, **kw: str) -> list[str]:
    return [c.code for c in attach([row(name, **kw)], ENTRIES, CODES)]


def test_doctests() -> None:
    assert doctest.testmod(finess_parser).failed == 0


def test_explicit_code_wins() -> None:
    # The code in the name beats the age and the commune; a code of a
    # sector that already has better CMPs (not in CODES) drops the CMP.
    assert codes("CATTP ENFANTS 01G01") == ["01G01"]
    assert codes("CMP SECTEUR 01G05") == []


def test_sector_given_by_a_document() -> None:
    # finess_parser.SECTORS beats the commune: the CMP Psy A of the CHRU de
    # Tours, in Chambray-lès-Tours (ANAP 37G04), goes to 37G01, so a sector
    # of 37G04 never lists it; Saint-Yrieix (no age) is the adult CPSM only.
    chambray = [{"insee": "37050", "name": "Chambray-lès-Tours", "parts": [{"a": "37G04", "c": "37I03"}]}]
    psy_a = {**row("CMP ADULTES PSY A", dept="37", commune="050", cp="37170 CHAMBRAY LES TOURS"), "nofinesset": "370017410"}
    assert [c.code for c in attach([psy_a], chambray, {"37G01", "37G04"})] == ["37G01"]
    assert [c.code for c in attach([psy_a], chambray, {"37G04"})] == []
    yrieix = [{"insee": "87187", "name": "Saint-Yrieix-la-Perche", "parts": [{"a": "87G04", "c": "87I02"}]}]
    cpsm = {**row("CMP SAINT YRIEIX LA PERCHE", dept="87", commune="187", cp="87500 ST YRIEIX LA PERCHE"), "nofinesset": "870016649"}
    assert [c.code for c in attach([cpsm], yrieix, {"87G04", "87I02"})] == ["87G04"]
    # The CMP of La Ferté-Bernard (no age) is the adult one (EPSM de la
    # Sarthe page, over 16), not a CMP of 72I02; the CATTG Paul Verlaine that
    # FINESS puts in Luçon (85G02) is the one of La Roche-sur-Yon, which the
    # EPSM de Vendée page lists in 85G03: dropped, not moved with Luçon.
    ferte = [{"insee": "72132", "name": "La Ferté-Bernard", "parts": [{"a": "72G07", "c": "72I02"}]}]
    unit = {**row("CMP LA FERTE BERNARD", dept="72", commune="132", cp="72400 LA FERTE BERNARD"), "nofinesset": "720014604"}
    assert [c.code for c in attach([unit], ferte, {"72G07", "72I02"})] == ["72G07"]
    lucon = [{"insee": "85128", "name": "Luçon", "parts": [{"a": "85G02", "c": "85I02"}]}]
    cattg = {**row("CATTG PAUL VERLAINE - ADULTES", dept="85", commune="128", cp="85400 LUCON"), "categetab": "425", "nofinesset": "850033002"}
    assert attach([cattg], lucon, {"85G02", "85G03"}) == []
    # The FINESS copies of the Luz antenna and of the Castelsarrasin CMP
    # repeat a structure the hospital page gives at another address.
    luz = [{"insee": "65295", "name": "Luz-Saint-Sauveur", "parts": [{"a": "65G02", "c": "65I01"}]}]
    antenna = {**row("CMP ADULTE ANTENNE CONSULTATION LUZ SAINT SAUVEUR", dept="65", commune="295", cp="65120 LUZ ST SAUVEUR"), "nofinesset": "650007776"}
    assert attach([antenna], luz, {"65G02"}) == []
    castel = [{"insee": "82033", "name": "Castelsarrasin", "parts": [{"a": "82G03", "c": "82I01"}]}]
    mouline = {**row("CMP CATTP ADULTES CH MONTAUBAN", dept="82", commune="033", cp="82100 CASTELSARRASIN"), "nofinesset": "820009181"}
    assert attach([mouline], castel, {"82G03"}) == []
    # The CMP Sainte Agnès (no age) is the adult CMP of 13G13 (ARS PACA 2017
    # inventory, Santé.fr), not a CMP of 13I01; the CMP of Charny closed
    # (Sirene, 2005).
    marseille_4 = [{"insee": "13204", "name": "Marseille 4e Arrondissement", "parts": [{"a": "13G13", "c": "13I01"}]}]
    agnes = {**row("CMP SAINTE AGNES", dept="13", commune="204", cp="13004 MARSEILLE"), "nofinesset": "130010358"}
    assert [c.code for c in attach([agnes], marseille_4, {"13G13", "13I01"})] == ["13G13"]
    assert attach([agnes], marseille_4, {"13I01"}) == []
    charny = [{"insee": "89086", "name": "Charny Orée de Puisaye", "parts": [{"a": "89G03", "c": "89I01"}]}]
    closed = {**row("CENTRE MEDICO-PSYCHOLOGIQUE CHARNY", dept="89", commune="086", cp="89120 CHARNY OREE DE PUISAYE"), "nofinesset": "890007800"}
    assert attach([closed], charny, {"89G03", "89I01"}) == []
    # The CMPEA Vizille moved (CH Alpes-Isère page, December 2026): its
    # FINESS copy keeps the former place Henri Barbusse.
    vizille = [{"insee": "38562", "name": "Vizille", "parts": [{"a": "38G05", "c": "38I03"}]}]
    moved = {**row("CMP ENFANTS VIZILLE", dept="38", commune="562", cp="38220 VIZILLE"), "nofinesset": "380016469"}
    assert attach([moved], vizille, {"38G05", "38I03"}) == []
    # The CMP of Faulquemont moved to 36 rue de la Gare; the Morhange child
    # antenna has its own phones (CH de Lorquin pages, 2026).
    faulquemont = [{"insee": "57209", "name": "Faulquemont", "parts": [{"a": "57G08", "c": "57I03"}]}]
    old_place = {**row("CMP ADULTES FAULQUEMONT", dept="57", commune="209", cp="57380 FAULQUEMONT"), "nofinesset": "570014456"}
    assert attach([old_place], faulquemont, {"57G08", "57I03"}) == []
    morhange = [{"insee": "57483", "name": "Morhange", "parts": [{"a": "57G08", "c": "57I03"}]}]
    both = {**row("CMP ENFANTS/CMP-CATTP ADULTES MORHANGE", dept="57", commune="483", cp="57340 MORHANGE"), "nofinesset": "570014464"}
    assert attach([both], morhange, {"57G08", "57I03"}) == []
    # The Carhaix CMP moved to 6 rue Duguesclin (CH de Morlaix leaflet, 2025).
    carhaix = [{"insee": "29024", "name": "Carhaix-Plouguer", "parts": [{"a": "29G07", "c": "29I03"}]}]
    menguy = {**row("CMP CATTP CARHAIX-PLOUGUER", dept="29", commune="024", cp="29270 CARHAIX PLOUGUER"), "nofinesset": "290024223"}
    assert attach([menguy], carhaix, {"29G07", "29I03"}) == []
    # The Évian CMP and the Bonneville CATTG moved (EPSM 74 pages, 2026).
    evian = [{"insee": "74119", "name": "Évian-les-Bains", "parts": [{"a": "74G07", "c": "74I03"}]}]
    escoubes = {**row("CMP ADULTES EVIAN-LES-BAINS", dept="74", commune="119", cp="74500 EVIAN LES BAINS"), "nofinesset": "740013289"}
    assert attach([escoubes], evian, {"74G07"}) == []
    bonneville = [{"insee": "74042", "name": "Bonneville", "parts": [{"a": "74G05", "c": "74I02"}]}]
    manet = {**row("CATTG ADULTES BONNEVILLE", dept="74", commune="042", cp="74130 BONNEVILLE"), "nofinesset": "740015110"}
    assert attach([manet], bonneville, {"74G05"}) == []
    # The Feurs CMPs are at 10 rue de Randan (CH du Forez pages, 2026).
    feurs = [{"insee": "42094", "name": "Feurs", "parts": [{"a": "42G04", "c": "42I02"}]}]
    adults = {**row("CMP ADULTES FEURS", dept="42", commune="094", cp="42110 FEURS"), "nofinesset": "420012486"}
    children = {**row("CMP - CATTP ENFANTS FEURS", dept="42", commune="094", cp="42110 FEURS"), "nofinesset": "420012494"}
    assert attach([adults, children], feurs, {"42G04", "42I02"}) == []
    # The Saint-Ambroix CMP is at 241 route d'Alès (CH Alès-Cévennes, 2026).
    ambroix = [{"insee": "30227", "name": "Saint-Ambroix", "parts": [{"a": "30G04", "c": "30I02"}]}]
    lot = {**row("CMP ADULT-SSC ST AMBROIX", dept="30", commune="227", cp="30500 ST AMBROIX"), "nofinesset": "300016979"}
    assert attach([lot], ambroix, {"30G04"}) == []
    # The EPSM Caen pages (2026) give new addresses to the Vire, Condé and
    # Chemin Vert CMP.
    vire = [{"insee": "14762", "name": "Vire Normandie", "parts": [{"a": "14G04", "c": "14I04"}]}]
    blon = {**row("CMP VIRE (14G04) - EPSM CAEN", dept="14", commune="762", cp="14500 VIRE NORMANDIE"), "nofinesset": "140033648"}
    assert attach([blon], vire, {"14G04"}) == []
    conde = [{"insee": "14174", "name": "Condé-en-Normandie", "parts": [{"a": "14G04", "c": "14I04"}]}]
    moliere = {**row("CMP CONDÉ EN NORMANDIE (14G04)", dept="14", commune="174", cp="14110 CONDE EN NORMANDIE"), "nofinesset": "140018870"}
    assert attach([moliere], conde, {"14G04"}) == []
    caen = [{"insee": "14118", "name": "Caen", "parts": [{"a": "14G09", "c": "14I02"}]}]
    tour = {**row("CMP CAEN PLAINE - CHEMIN VERT (14G09)", dept="14", commune="118", cp="14000 CAEN"), "nofinesset": "140033705"}
    assert attach([tour], caen, {"14G09"}) == []
    # The CMPEA of Lons moved to Pau (CH des Pyrénées news, April 2026).
    lons = [{"insee": "64348", "name": "Lons", "parts": [{"a": "64G01", "c": "64I01"}]}]
    vert_galant = {**row("CMPEA LONS", dept="64", commune="348", cp="64140 LONS"), "nofinesset": "640021226"}
    assert attach([vert_galant], lons, {"64I01"}) == []
    # The Sainte-Maure antenna takes the CH du Chinonais phones (2026).
    sainte_maure = [{"insee": "37226", "name": "Sainte-Maure-de-Touraine", "parts": [{"a": "37G05", "c": "37I03"}]}]
    antenne = {**row("CMP ADULTES ANTENNE STE MAURE", dept="37", commune="226", cp="37800 STE MAURE DE TOURAINE"), "nofinesset": "370017444"}
    assert attach([antenne], sainte_maure, {"37G05"}) == []
    # The Mamers adult CMP takes the EPSM de la Sarthe phones (2026).
    mamers = [{"insee": "72180", "name": "Mamers", "parts": [{"a": "72G03", "c": "72I03"}]}]
    epsm = {**row("CMP CATTP EPSM MAMERS", dept="72", commune="180", cp="72600 MAMERS"), "nofinesset": "720007749"}
    assert attach([epsm], mamers, {"72G03", "72I03"}) == []
    # The ESMJ of Vaison moved to 18 rue Ernest Renan; two CMPEA closed (2024).
    vaison = [{"insee": "84137", "name": "Vaison-la-Romaine", "parts": [{"a": "84G07", "c": "84I01"}]}]
    esmj = {**row("ESMJ VAISON", dept="84", commune="137", cp="84110 VAISON LA ROMAINE"), "nofinesset": "840011621"}
    assert attach([esmj], vaison, {"84G07", "84I01"}) == []
    chateaurenard = [{"insee": "13027", "name": "Châteaurenard", "parts": [{"a": "13G27", "c": "84I02"}]}]
    cmpea = {**row("CMPEA CHATEAURENARD", dept="13", commune="027", cp="13160 CHATEAURENARD"), "nofinesset": "130042823"}
    assert attach([cmpea], chateaurenard, {"84I02"}) == []
    isle = [{"insee": "84054", "name": "L'Isle-sur-la-Sorgue", "parts": [{"a": "84G05", "c": "84I02"}]}]
    cmpea = {**row("CMPEA ISLE SUR LA SORGUE", dept="84", commune="054", cp="84800 L ISLE SUR LA SORGUE"), "nofinesset": "840013213"}
    assert attach([cmpea], isle, {"84I02"}) == []
    # The CATTG Charcot moved to 3 rue d'Alsace (Bon Sauveur page, 2026).
    cherbourg = [{"insee": "50129", "name": "Cherbourg-en-Cotentin", "parts": [{"a": "50G02", "c": "50I01"}]}]
    macons = {**row("CATTP CHARCOT (50G02)- FBS PICAUVILLE", dept="50", commune="129", cp="50110 CHERBOURG EN COTENTIN"), "nofinesset": "500017249"}
    assert attach([macons], cherbourg, {"50G02"}) == []
    # The CH de l'Estran desks of Mortain and Villedieu (leaflets, 2026).
    mortain = [{"insee": "50359", "name": "Mortain-Bocage", "parts": [{"a": "50G06", "c": "50I03"}]}]
    rocher = {**row("PIASP MORTAIN (50G06) - CH DE L'ESTRAN", dept="50", commune="359", cp="50140 MORTAIN BOCAGE"), "nofinesset": "500015433"}
    assert attach([rocher], mortain, {"50G06"}) == []
    villedieu = [{"insee": "50639", "name": "Villedieu-les-Poêles-Rouffigny", "parts": [{"a": "50G06", "c": "50I03"}]}]
    cp = "50800 VILLEDIEU LES POELES ROUFFIGNY"
    bourg = {**row("PIASP VILLEDIEU (50G06) - CH ESTRAN", dept="50", commune="639", cp=cp), "nofinesset": "500015458"}
    paris = {**row("PASP VILLEDIEU (50I03) - CH ESTRAN", dept="50", commune="639", cp=cp), "nofinesset": "500015631"}
    assert attach([bourg, paris], villedieu, {"50G06", "50I03"}) == []
    # The CH Laborit antennas take their DAC 86 cards (2026).
    for name, finess, town, commune, codes in [
        ("CMP NEUVILLE DE POITOU", "860785757", "Neuville-de-Poitou", "177", {"a": "86G01", "c": "86I01"}),
        ("CMP CIVRAY", "860785765", "Civray", "078", {"a": "86G02", "c": "86I02"}),
        ("CMP LUSIGNAN", "860785773", "Lusignan", "139", {"a": "86G02", "c": "86I02"}),
        ("CMP CHAUVIGNY", "860785849", "Chauvigny", "070", {"a": "86G03", "c": "86I02"}),
        ("CMP MONTMORILLON", "860785856", "Montmorillon", "165", {"a": "86G03", "c": "86I02"}),
    ]:
        places = [{"insee": "86" + commune, "name": town, "parts": [codes]}]
        antenna = {**row(name, dept="86", commune=commune, cp="86000 " + town.upper()), "nofinesset": finess}
        assert attach([antenna], places, set(codes.values())) == []
    # The Parentis CMP and the Tyrosse CMPEA have moved (CH pages, 2024 and 2026).
    parentis = [{"insee": "40217", "name": "Parentis-en-Born", "parts": [{"a": "40G01", "c": "40I01"}]}]
    dalis = {**row("CMP ADULTES & ADOLESCENTS - PARENTIS", dept="40", commune="217", cp="40160 PARENTIS EN BORN"), "nofinesset": "400013470"}
    assert attach([dalis], parentis, {"40I01"}) == []
    tyrosse = [{"insee": "40284", "name": "Saint-Vincent-de-Tyrosse", "parts": [{"a": "40G04", "c": "40I02"}]}]
    dax = {**row("CMPEA - ST-VINCENT-DE-TYROSSE", dept="40", commune="284", cp="40230 ST VINCENT DE TYROSSE"), "nofinesset": "400013116"}
    assert attach([dax], tyrosse, {"40I02"}) == []
    # L'Antenne of Lavaur has moved (CH de Lavaur page, 2026).
    lavaur = [{"insee": "81140", "name": "Lavaur", "parts": [{"a": "81G04", "c": "81I02"}]}]
    gaulle = {**row("CMP EA GAULLE LAVAUR", dept="81", commune="140", cp="81500 LAVAUR"), "nofinesset": "810012401"}
    assert attach([gaulle], lavaur, {"81I02"}) == []
    # The Port-la-Nouvelle CMP has moved (CH de Narbonne page, 2026).
    port = [{"insee": "11266", "name": "Port-la-Nouvelle", "parts": [{"a": "11G05", "c": "11I02"}]}]
    mairie = {**row("CMP ADULT-SSC PORT LA NOUVELLE", dept="11", commune="266", cp="11210 PORT LA NOUVELLE"), "nofinesset": "110003308"}
    assert attach([mairie], port, {"11G05"}) == []
    # The Cosne-d'Allier child CMP takes its Santé.fr card (2026).
    cosne = [{"insee": "03084", "name": "Cosne-d'Allier", "parts": [{"a": "03G06", "c": "03I03"}]}]
    bois = {**row("CMP ENFANTS COSNE D'ALLIER", dept="03", commune="084", cp="03430 COSNE D ALLIER"), "nofinesset": "030008262"}
    assert attach([bois], cosne, {"03I03"}) == []
    # The Saint-Geniez-d'Olt adult CMP takes the CH Sainte-Marie list (2025).
    geniez = [{"insee": "12224", "name": "Saint-Geniez-d'Olt-et-d'Aubrac", "parts": [{"a": "12G02", "c": "12I01"}]}]
    tuiliere = {**row("CMP ADULTES ST GENIEZ OLT CH MARIE", dept="12", commune="224", cp="12130 ST GENIEZ D OLT ET D AUBRA"), "nofinesset": "120005764"}
    assert attach([tuiliere], geniez, {"12G02"}) == []
    # The Givet and Revin adult CMPs take their CH Bélair pages (2026).
    givet = [{"insee": "08190", "name": "Givet", "parts": [{"a": "08G01", "c": "08I01"}]}]
    thiers = {**row("CMP ADULTES DE GIVET", dept="08", commune="190", cp="08600 GIVET"), "nofinesset": "080001803"}
    assert attach([thiers], givet, {"08G01"}) == []
    revin = [{"insee": "08363", "name": "Revin", "parts": [{"a": "08G01", "c": "08I01"}]}]
    mai = {**row("CMP ADULTES DE REVIN", dept="08", commune="363", cp="08500 REVIN"), "nofinesset": "080001795"}
    assert attach([mai], revin, {"08G01"}) == []
    # The La Ferté-Macé adult CATTP and the L'Aigle child CMP take the CPO search (2026).
    ferte = [{"insee": "61168", "name": "La Ferté-Macé", "parts": [{"a": "61G02", "c": "61I02"}]}]
    alencon = {**row("CATTP LA FERTE MACE 61G02- CPO ALENCON", dept="61", commune="168", cp="61600 LA FERTE MACE"), "nofinesset": "610790545"}
    assert attach([alencon], ferte, {"61G02"}) == []
    aigle = [{"insee": "61214", "name": "L'Aigle", "parts": [{"a": "61G04", "c": "61I01"}]}]
    rabel = {**row("CMP L'AIGLE (61I01) - CPO ALENCON", dept="61", commune="214", cp="61300 L AIGLE"), "nofinesset": "610789901"}
    assert attach([rabel], aigle, {"61I01"}) == []
    # The Lannemezan child units Les Tilleuls and La Marelle take the CH page (2025).
    lannemezan = [{"insee": "65258", "name": "Lannemezan", "parts": [{"a": "65G03", "c": "65I01"}]}]
    tilleuls = {**row("CMP LES TILLEULS PIJ LANNEMEZAN", dept="65", commune="258", cp="65300 LANNEMEZAN"), "nofinesset": "650005374"}
    assert attach([tilleuls], lannemezan, {"65G03"}) == []
    bagneres = [{"insee": "65059", "name": "Bagnères-de-Bigorre", "parts": [{"a": "65G03", "c": "65I01"}]}]
    marelle = {**row("CENTRE MARELLE CMP CATTP PIJ BAGNERES", dept="65", commune="059", cp="65200 BAGNERES DE BIGORRE"), "nofinesset": "650788391"}
    assert attach([marelle], bagneres, {"65G03"}) == []


def test_split_city() -> None:
    # Nantes has two adult sectors: an adult CMP is not attached, a child
    # one is (one child sector), an unknown one only to the child sector.
    nantes = {"dept": "44", "commune": "109", "cp": "44000 NANTES"}
    assert codes("CMP ADULTES NANTES NORD", **nantes) == []
    assert codes("CMP ENFANTS NANTES", **nantes) == ["44I01"]
    assert codes("CMP NANTES", **nantes) == ["44I01"]
    assert codes("CMP ADULTES 44G02", **nantes) == ["44G02"]


def test_left_out() -> None:
    # Prison units serve no commune; a commune unknown to the map gives
    # nothing.
    assert codes("USMP MAISON D'ARRET DE BOURG") == []
    assert codes("CMP ADULTES", dept="01", commune="999") == []


def test_lyon_arrondissement() -> None:
    # FINESS says Lyon (69123), the map its 8th arrondissement (69388).
    assert codes("CMP ENFANTS LYON 8", dept="69", commune="123", cp="69008 LYON") == ["69I03"]


def test_built_finess_sectors(france: dict) -> None:
    """Each sector with FINESS CMPs cites the FINESS number of its first
    CMP. (The regional documents keep their sectors: test_france.py.)"""
    fin = {k: s for k, s in france["sectors"].items() if s["g"] == "finess"}
    # A floor against a broken FINESS stage, counted on every sector that
    # still lists a FINESS unit: keep_finess sources keep them, so it barely
    # falls as transcribed sources replace FINESS as the primary source.
    held = [s for s in france["sectors"].values() if any(st.get("note", "").startswith("N° FINESS") for st in s["st"])]
    assert len(held) > 200
    assert france["guides"]["finess"]["link"].startswith("https://www.data.gouv.fr/")
    for code, s in fin.items():
        assert s["st"] and s["st"][0]["note"].startswith(f"N° FINESS {s['page']}."), code


def test_built_keep_finess(france: dict) -> None:
    """The structures of a source with "keep_finess" (Santé.fr pages of one CMP
    each) come first in their sector, followed by the other FINESS units,
    without the FINESS copies of the structures they give (Saint-Affrique
    12G05: 69 boulevard de Verdun once; Veauche 42G04, the second page of its
    sector, once)."""
    kept = {k: s for k, s in france["sectors"].items() if PDF_SOURCES.get(s["g"], {}).get("keep_finess")}
    assert len(kept) >= 10
    for code, s in kept.items():
        cmps = [Cmp(code=code, name=t["n"], address=t["a"], phones=[], page=0) for t in s["st"]]
        fin = [t.get("note", "").startswith("N° FINESS") for t in s["st"]]
        n = fin.index(True) if True in fin else len(fin)
        assert n > 0 and all(fin[n:]), code
        assert not any(same_structure(a, b) for a in cmps[:n] for b in cmps[n:]), code
    assert [t["a"] for t in kept["42G04"]["st"]].count("5 Rue Nouvelle, 42340 Veauche") == 1
    assert not any(t["a"] == "5, rue Nouvelle, 42340 Veauche" and t["n"].startswith("CMP") for t in kept["42G04"]["st"])
    assert [t["a"] for t in kept["12G05"]["st"]].count("69 Boulevard de Verdun, 12400 Saint-Affrique") == 1
    assert not any("69, boulevard de Verdun" in t["a"] for t in kept["12G05"]["st"])


def test_newer_cmp_cattp_keeps_the_guide_cattp_with_its_own_phone() -> None:
    """A newer CMP-CATTP fiche ("first") does not drop the guide's CATTP at
    its address when they share no phone: the GHU lists the CATTG Saint
    Jacques of 75G03 (01 45 65 62 79) apart from its CMP-CATTP. With the
    phone of the fiche, it is the fiche's copy."""
    fiche = Cmp(code="75G03", name="CMP CATTP adultes Saint-Jacques", address="24 Rue des Fossés Saint-Jacques, 75005 Paris",
                phones=["01 44 41 41 20"], page=0)  # fmt: skip
    guide = Cmp(code="75G03", name="CATTP", address="24 A rue des Fossés Saint-Jacques, 75005 Paris", phones=["01 45 65 62 79"], page=0)
    assert not same_structure(fiche, guide, moved=True)
    assert same_structure(fiche, replace(guide, phones=["01 44 41 41 20"]), moved=True)


def test_glued_bis_is_a_house_number() -> None:
    """The "4bis avenue du Stade" of Lurcy-Lévis (03G07, printed without
    town) is not the FINESS "1, rue du Stade" of Gannat: their numbers
    differ."""
    lurcy = Cmp(code="03G07", name="CMP adultes Lurcy-Lévis", address="Maison Médicale, 4bis avenue du Stade", phones=["04 70 02 26 33"], page=0)
    gannat = Cmp(code="03G03", name="CMP Adultes Gannat", address="1, rue du Stade, 03800 Gannat", phones=[], page=0)
    assert not same_structure(lurcy, gannat)
    assert same_structure(lurcy, replace(gannat, address="4 bis, avenue du Stade, 03320 Lurcy-Lévis"))


def test_doctests_sector_assembly() -> None:
    assert doctest.testmod(sector_assembly).failed == 0


def test_built_finess_placed_elsewhere(france: dict) -> None:
    """A FINESS CMP a document lists in another sector is not deduced again
    (sector_assembly.placed_elsewhere): the CMP of Maîche is in the Pôle B
    (25G02) of the CH de Novillars guides, not in the ANAP sector 25G07 of
    the commune, and the Montluçon Ouest CMP of 10 rue Lakanal is in 03G06 (its CATTP
    stays in 03G05: another kind of structure)."""
    sectors = france["sectors"]
    assert "CMP (centre médico-psychologique) Maîche" in [t["n"] for t in sectors["25G02"]["st"]]
    assert not any("Maîche" in t["a"] for t in sectors["25G07"]["st"])
    assert not any("Lakanal" in t["a"] and t["n"].startswith("CMP") for t in sectors["03G05"]["st"])
    assert any("Lakanal" in t["a"] for t in sectors["03G06"]["st"])


def test_no_c1_characters() -> None:
    """FINESS stores some apostrophes as U+0092 ("MONTS D\\x92OR"): fetch_finess must read them as Windows-1252."""
    text = FINESS_FILE.read_text(encoding="utf-8")
    assert not [c for c in text if "\x80" <= c <= "\x9f"]
    assert "MONTS D’OR" in text


@pytest.mark.parametrize(
    "rows",
    [
        ["640019303,64I03,a,https://x", "640019303,64I03,b,https://x"],
        ["64001930,64I03,a,https://x"],
        ["640019303,64X03,a,https://x"],
        ["640019303,64I03, ,https://x"],
        ["640019303,64I03,a,www.x.fr"],
        [" ,64I03,a,https://x"],
        # a direct report is only for the phones of data/structure-notes.csv
        ["640019303,64I03,a,signalement"],
    ],
)
def test_read_notes_refuses(tmp_path: Path, rows: list[str]) -> None:
    path = tmp_path / "notes.csv"
    path.write_text("\n".join(["finess,code,note,evidence_url", *rows]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_notes(path)


def test_read_notes_keys_by_unit_and_sector(tmp_path: Path) -> None:
    """A unit of unknown age shows in two sectors: the note goes to the one named."""
    path = tmp_path / "notes.csv"
    path.write_text("finess,code,note,evidence_url\n010000001,01I01,Unité adultes selon le CH.,https://x\n", encoding="utf-8")
    notes = read_notes(path)
    assert notes == {("010000001", "01I01"): "Unité adultes selon le CH."}
    got = {c.code: c.note for c in attach([row("CMP BOURG")], ENTRIES, CODES, notes)}
    assert got["01I01"].endswith(" Unité adultes selon le CH.")
    assert "Unité adultes" not in got["01G01"]


def test_built_finess_notes_shown(data: dict, france: dict) -> None:
    """Every note of data/finess-notes.csv reaches its unit (the build refuses otherwise)."""
    assert unmatched_notes({**data["sectors"], **france["sectors"]}, read_notes(FINESS_NOTES_FILE)) == []


@pytest.mark.parametrize(
    "rows",
    [
        ["60G02,CMP,,,a,https://x", "60G02,CMP,,,b,https://x"],
        ["60G02,CMP,1 rue A,,a,https://x", "60G02,CMP,1 rue A,,b,https://x"],
        ["60G02, ,,,a,https://x"],
        ["60X02,CMP,,,a,https://x"],
        ["60G02,CMP,,, ,https://x"],
        ["60G02,CMP,,,a,www.x.fr"],
        # phones replacing the structure's: well formed, and cited by the
        # url of one source entry (here none)
        ["60G02,CMP,,0123,a,https://x"],
        ["60G02,CMP,,01 23 45 67 89,a,https://x"],
        # a direct report gives phones, never a note alone
        ["60G02,CMP,,,a,signalement"],
        ["60G02,CMP,,01 23 45 67 89,a,Signalement"],
    ],
)
def test_read_structure_notes_refuses(tmp_path: Path, rows: list[str]) -> None:
    path = tmp_path / "notes.csv"
    path.write_text("\n".join(["code,name,address,phones,note,evidence_url", *rows]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_structure_notes(path)


def test_read_structure_notes_reported(tmp_path: Path) -> None:
    """Phones reported by someone working at the structure, with no public
    page (75G14 closed unit of Sainte-Anne), have the evidence_url
    « signalement »: no source key, so the structure keeps citing its own."""
    path = tmp_path / "notes.csv"
    path.write_text("code,name,address,phones,note,evidence_url\n75G14,Unité,,01 45 65 88 66,Numéro signalé par un soignant.,signalement\n", encoding="utf-8")
    assert read_structure_notes(path) == {("75G14", "Unité", ""): {"note": "Numéro signalé par un soignant.", "phones": ["01 45 65 88 66"], "source": ""}}


def test_structure_notes_cite_sources() -> None:
    """Every evidence_url of data/structure-notes.csv is the url of a source
    entry (data/sources), or « signalement » for reported phones."""
    urls = {s.get("url") for s in PDF_SOURCES.values()} | {REPORTED}
    with STRUCTURE_NOTES_FILE.open(encoding="utf-8", newline="") as f:
        assert [r["evidence_url"] for r in csv.DictReader(f) if r["evidence_url"] not in urls] == []


def test_built_structure_notes_shown(data: dict, france: dict) -> None:
    """Every note of data/structure-notes.csv reaches its structure (the build
    refuses otherwise), the address telling apart structures of one name
    (02I03: three « CMP infanto-juvénile » of the F2RSM annuaire)."""
    sectors = {**data["sectors"], **france["sectors"]}
    lost = [
        f"{code} {name}"
        for (code, name, address), row in expand_keys(read_structure_notes()).items()
        if not any(
            s["n"] == name and address in ("", s["a"]) and row["note"] in s.get("note", "") for s in sectors.get(code, {}).get("st", [])
        )
    ]
    assert lost == []


def test_built_structure_phones_replaced(data: dict, france: dict) -> None:
    """A row of data/structure-notes.csv with phones (77G09 CATTG Coulommiers:
    01 64 65 38 74 from the GHEF page) replaces the phones of its structure
    and of its copies in other sectors and units (same identity "k"), which
    then cite the page (reported phones: their own source stays)."""
    sectors = {**data["sectors"], **france["sectors"]}
    every = [s for sector in sectors.values() for s in sector["st"]] + [s for u in data["units"] + france["units"] for s in u["st"]]
    wrong = []
    for (code, name, address), row in expand_keys(read_structure_notes()).items():
        if row["phones"]:
            (named,) = [s for s in sectors[code]["st"] if s["n"] == name and address in ("", s["a"])]
            copies = [s for s in every if s is named or ("k" in named and s.get("k") == named["k"])]
            wrong += [f"{code} {s['n']} {s['p']} {s.get('g')}" for s in copies if (s["p"], s.get("g") if row["source"] else "") != (row["phones"], row["source"])]
    assert wrong == []
