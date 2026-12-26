"""
Cross-check of the ANAP and Psycom guide communes against official documents
("chk").

The communes of most departments come from the ANAP map alone (anap_parser),
an export nobody else checks; those of Île-de-France from the Psycom guide
of their department, a few years old. Some official documents list the sector of
each commune too, without being complete or recent enough to replace the map
(the Hauts-de-France arrêté in the Nord, Pas-de-Calais and Somme, see
hdf_parser.CMP_ONLY_DEPTS; the hospital leaflets and pages whose lists are
copied by hand into data/commune-checks.csv, each covering a few sectors
only). A document that numbers its sectors its own way (CH Daumézon's
"44G06" for the map's 44G07, EPSM Finistère Sud's "G89") is left out of
the CSV: every commune would disagree. This module compares them with the map, kind by
kind (adult "a", child "c"), and never overrides it:

- same sectors: the commune entry gets a confirmation, ``"chk": [["a",
  "hdf-arrete", 25], ["c", "hdf-arrete", 61]]`` (kind, key of "guides",
  page), shown by the app next to the map link and counted by coverage.py;
- the map gives a sector the document does not: a "mismatch" issue
  (issues.py), one per department, kind and pair of sector sets, e.g. one
  issue for Dechy, Roucourt, Sin-le-Noble and Waziers, in 59G27 for one
  source and 59G28 for the other;
- one of them splits the commune into more sectors than the other gives
  (the arrêté for the child sectors of Valenciennes, the map for the adult
  ones of Cambrai, which the arrêté lists under one): more precise, neither
  confirmed nor in disagreement, as in issues.anap_mismatches.

A row of data/commune-checks.csv lists the communes as printed ("St Avé"),
"Theix=Theix-Noyalo" for a name the department no longer has (the left
label is the one on the page). A document giving a sector to its whole
department lists no commune: the row's communes are the single item
"<phrase of the page>=*" ("sur tout le département du Cantal=*" for
15I01), standing for every commune of the code's department, but those
of an exception the phrase states, listed as "!<name>" items. A document
listing the communes of a hospital, not of its sectors, gives them all in
the code: "34G01+34G02+...+34G07" (HOSPITAL_SEP). A commune whose map
sector is one of them gets a weaker check, ``["a", key, page, "h"]``
(llm_pages.HOSPITAL_CHECK), never counted as a confirmation; one whose map
sector is none of them is a mismatch. A hospital of a single sector ends
with the separator, "61G03+": a document giving no code proves the
hospital, not the sector.

The reference of a commune (the "map" above) is the ANAP map or the Psycom
guide of its department ("78" for Ablis), whatever its parts cite. A commune
with a part from another source (the Lille streets, the arrêté of the Aisne)
is skipped: that source is already better than the map.

Written with Claude Code.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from anap_parser import RENUMBERED, current_insee
from communes import normalize_name
from departments import sector_dept
from dom_tables import TABLES as DOM_TABLES
from issues import base_codes, make_issue, mismatch_text, quoted
from llm_pages import HOSPITAL_CHECK, KIND_LABELS, is_sector_check, source_name
from paths import COMMUNE_CHECKS_FILE, commune_tool_file
from street_tables import write_table
# How many commune names a grouped issue spells out before "et N autres".
SHOWN = 5
# The commune of a data/commune-checks.csv item "<phrase>=*": every commune
# of the code's department.
WHOLE_DEPT = "*"
# Prefix of a commune a whole department row leaves out, the page saying
# "sauf le canton de Pertuis": "!Ansouis". Derived from the exception, not
# printed, it only withdraws checks, never adds one.
EXCLUDED = "!"
# Separator of the department of a commune outside the code's department,
# a sector serving communes over the border: "56:Allaire" for 35G11.
DEPT_SEP = ":"
# Separator of the sectors of a data/commune-checks.csv row listing the
# communes of a hospital, not of one of its sectors: "34G01+34G02+34G03".
HOSPITAL_SEP = "+"


def code_sectors(code: str) -> list[str]:
    """
    The sectors of a data/commune-checks.csv code: one, or those of a
    hospital (HOSPITAL_SEP), a trailing separator marking a hospital of a
    single sector.

    >>> code_sectors("56G04"), code_sectors("34G09+34G10"), code_sectors("61G03+")
    (['56G04'], ['34G09', '34G10'], ['61G03'])
    """
    return [c for c in code.split(HOSPITAL_SEP) if c]

# The commune search tools of hospitals, each downloaded by its fetch script
# into a table of the answers (columns id, commune, age, cmp: the tool's
# commune id and label, "a" or "c", its CMPs separated by " / "), "cmps"
# giving the sector of each CMP (None for a CMP of several sectors, a dict
# by age for a hospital named as the CMP of both ages),
# "renames" the labels naming no commune of today (keyed with the postcode
# when the bare name is a commune elsewhere, None for one that left the
# departments), "depts" the departments
# of its communes and "partial" whether it covers only part of them. The
# edition is the date of the tool's page. A "coded" tool (an ARS GIS
# layer, fetch_ars_communes.py, whose "layer" names the INSEE, name
# and sector fields and "age" its age) gives sector codes as its CMPs, so
# "cmps" holds only the codes to merge or renumber. A layer of sector
# polygons ("polygons") names only its sector field, each commune taking the
# zone holding most of its area; "by_dept" suffixes the zone with the
# commune's department ("AIN (01)"), for zones crossing a border.
# The communes of the ARS Occitanie layer under a name of before a merger or
# a rename, keyed with their INSEE code since several are communes elsewhere
# in the region (Le Vigan, Quissac).
OCCITANIE_RENAMES = {"Caychax (09088)": "Caychax-et-Senconac", "Saint-Amans (09255)": "Bézac", "Senconac (09287)": "Caychax-et-Senconac", "Cransac (12083)": "Cransac-les-Thermes", "Corbès (30094)": "Thoiras-Corbès", "Peyrolles (30195)": "Peyrolles-en-Cévennes", "Thoiras (30329)": "Thoiras-Corbès", "Salerm (31522)": "Salherm", "Cabas-Loumassès (32067)": "Cap d'Astarac", "Monbardon (32260)": "Cap d'Astarac", "Montpézat (32289)": "Montpezat", "Saint-Blancard (32365)": "Cap d'Astarac", "Sarcos (32413)": "Cap d'Astarac", "Villefranche (32465)": "Villefranche-d'Astarac", "Dio-et-Valquières (34093)": "Lunas-les-Châteaux", "Lunas (34144)": "Lunas-les-Châteaux", "Castelnau Montratier-Sainte Alauzie (46063)": "Castelnau-Montratier", "Lhospitalet (46172)": "Pern-Lhospitalet", "Pern (46217)": "Pern-Lhospitalet", "Quissac (46233)": "Quissac-en-Quercy", "Le Vigan (46334)": "Le Vigan-en-Quercy", "Escroux (81085)": "Lacapelle-Escroux"}
# The zones of the ARS Auvergne-Rhône-Alpes layers in a department where their
# hospital holds no sector, for both ages (see "ars-aura-adultes").
AURA_DROPPED = {"AIN (74)": None, "ARDECHE-DROME PRIVAS (26)": None, "ARDECHE-DROME PRIVAS (42)": None, "DROME-VIVARAIS (07)": None, "HTE LOIRE (15)": None, "LOIRE ROANNE (03)": None}
# The sectors of the CH de Montfavet, all in the Vaucluse, for its pôles of
# several sectors.
MONTFAVET_ADULTS = "84G01+84G02+84G03+84G04+84G05+84G06+84G07"
MONTFAVET_CHILDREN = "84I01+84I02"
COMMUNE_TOOLS: dict[str, dict] = {
    "pp33-secteurs": {
        "name": "recherche de secteur du GCS Psychiatrie Publique 33",
        "title": "GCS Psychiatrie Publique 33",
        # "Modifié le 18/09/2024".
        "edition": "septembre 2024",
        "url": "https://www.psychiatriepublique33.fr/nos-secteurs",
        # A POST form: the link opens the search.
        "link": "https://www.psychiatriepublique33.fr/nos-secteurs",
        # "{}" is the commune id of the search, stored as the check's page.
        "at": "commune n° {} de la recherche",
        "sha256": "414119ddb8550f07534a0d90ae74a1d853ebd97f2a703e0b5887048dbb622cad",
        "file": commune_tool_file("pp33"),
        "depts": ["33"],
        # The GCS gathers the public psychiatry of the whole department.
        "partial": False,
        # Former communes, villages and spellings of the tool -> commune of
        # today (Lavagnac, Monbadon, Parsac... are villages of their commune).
        "renames": {
            "Aubie-Espessas": "Val de Virvée",
            "Bourg-sur-Gironde": "Bourg",
            "Cadillac": "Cadillac-sur-Garonne",
            "Camps": "Camps-sur-l'Isle",
            "Castets-en-Dorthe": "Castets et Castillon",
            "Gardegan": "Gardegan-et-Tourtirac",
            "L'Ile-du-Carnay": "Lugon-et-l'Île-du-Carnay",
            "L'île-du-Carnay": "Lugon-et-l'Île-du-Carnay",
            "Lugon": "Lugon-et-l'Île-du-Carnay",
            "Lalande-de-Fronsac": "La Lande-de-Fronsac",
            "Lavagnac": "Sainte-Terre",
            "Les Eglisottes": "Les Églisottes-et-Chalaures",
            "Marcillac": "Val-de-Livenne",
            "Monbadon": "Puisseguin",
            "Parsac": "Montagne",
            "Petit-Palais": "Petit-Palais-et-Cornemps",
            "Porte-de-Benauge (Arbis-et-Cantois)": "Porte-de-Benauge",
            "Saint-Antoine": "Saint-Antoine-sur-l'Isle",
            "Saint-Caprais-de-Blaye": "Val-de-Livenne",
            "Saint-Genis-du-Bois": "Porte-de-Benauge",
            "Saint-Georges-de-Montagne": "Montagne",
            "Saint-Germain-la-Riviere": "Saint-Germain-de-la-Rivière",
            "Saint-Palais-de-Blaye": "Saint-Palais",
            "Saint-Pardon-de-Vayres": "Vayres",
            "Saint-Paul-de-Blaye": "Saint-Paul",
            "Saint-Philippe-d'Aiguille": "Saint-Philippe-d'Aiguilhe",
            "Salleboeuf": "Sallebœuf",
            "Tizac-Lapouyade": "Tizac-de-Lapouyade",
        },
        # Sector of each CMP: the ANAP structures of the sector, else the sector
        # of most (85 %) of its communes (Bazas); None when the CMP's communes
        # split between two sectors (Libourne, Cadillac, Langon, Cestas,
        # Coutras, Bordeaux children) or none is known (Bastide, gare,
        # Entretemps).
        "cmps": {
            "CMP Bazas": "33G15",
            "CMP Biganos": "33G02",
            "CMP Blaye": "33G16",
            "CMP Bordeaux bastide": None,
            "CMP Bordeaux centre": "33G09",
            "CMP Bordeaux gare": None,
            "CMP Bordeaux nord": "33G08",
            "CMP Bègles": "33G12",
            "CMP Cadillac": None,
            "CMP Castelnau": "33G01",
            "CMP Castillon": "33G17",
            "CMP Cenon": "33G12",
            "CMP Cestas": None,
            "CMP Coutras": None,
            "CMP Créon": "33G10",
            "CMP Entretemps": None,
            "CMP La Réole": "33G15",
            "CMP Langon": None,
            "CMP Lesparre": "33G01",
            "CMP Libourne": None,
            "CMP Lormont": "33G11",
            "CMP Mérignac": "33G04",
            "CMP Pessac": "33G03",
            "CMP Saint-André-de-Cubzac": "33G16",
            "CMP Sainte-Foy-la-Grande": "33G17",
            "CMP Talence": "33G07",
            "CMP Villemeur": "33G05",
            "CMP Villenave d'Ornon": "33G13",
            "CMP Wilson - Cauderan": "33G06",
            "CMPEA Ambarès": "33I06",
            "CMPEA Andernos": "33I03",
            "CMPEA Bazas": "33I05",
            "CMPEA Belin Beliet": "33I05",
            "CMPEA Biganos": "33I03",
            "CMPEA Blanquefort": "33I01",
            "CMPEA Bordeaux": None,
            "CMPEA Bordeaux gare": None,
            "CMPEA Bordeaux Bastide": None,
            "CMPEA Bordeaux nord": None,
            "CMPEA Bègles": "33I05",
            "CMPEA Cadillac": "33I06",
            "CMPEA Cenon": "33I06",
            "CMPEA Cestas": "33I05",
            "CMPEA Créon": "33I06",
            "CMPEA Eysines - St Médard en Jalles": "33I01",
            "CMPEA La Réole": "33I06",
            "CMPEA Langon": "33I05",
            "CMPEA Libourne Villa Garderose": "33I07",
            "CMPEA Lormont - consultation Enfants ou Adolescents": "33I06",
            "CMPEA Mérignac": "33I02",
            "CMPEA Pessac": "33I02",
            "CMPEA Pugnac": "33I07",
            "CMPEA Pôle Medoc": "33I01",
            "CMPEA Talence": "33I04",
            "CMPEA Villenave d'Ornon": "33I05",
        },
    },
    "daumezon-communes": {
        "name": "recherche « Où consulter ? » du CH Georges Daumézon",
        "title": "CH Georges Daumézon",
        # WordPress modified date of the page.
        "edition": "novembre 2026",
        "url": "https://www.ch-gdaumezon.fr/ou-consulter/",
        # "{}" is the commune slug of the search, stored as the check's page.
        "link": "https://www.ch-gdaumezon.fr/ou-consulter/?_communes={}",
        "at": "commune « {} » de la recherche",
        "sha256": "726ddf5e264249c438038bf629d31ea23fd6d6f0c3a96a8006b2295472278ddb",
        "file": commune_tool_file("daumezon"),
        "depts": ["44"],
        # The hospital's own sectors only, the south of the department.
        "partial": True,
        # Labels naming no commune of today: former communes (Saint-Cyr is a
        # village of Bourgneuf) and a misspelling.
        "renames": {
            "BOURGNEUF-EN-RETZ": "Villeneuve-en-Retz",
            "SAINT-CYR-EN-RETZ": "Villeneuve-en-Retz",
            "SAINT-AIGNAN-DE-GRAND-LIEU": "Saint-Aignan-Grandlieu",
            "SAINT-AIGNAN-DE-GRANDLIEU": "Saint-Aignan-Grandlieu",
        },
        # The adult CMPs of the hospital's three sectors (Rezé, Vertou) and
        # its child CMPs, all of the 44I03 sector.
        "cmps": {
            "Centre Médico-Psychologique et Hôpital de jour « Le Bois Marinier »": "44G07",
            "Centre Médico-Psychologique et Hôpital de jour « Les Pibales »": "44G07",
            "Centre Médico-Psychologique et Hôpital de jour « Marie de Rais »": "44G07",
            "Centre Médico-Psychologique et Hôpital de jour « Le Bas Landreau »": "44G08",
            "Centre Médico-Psychologique « Le Champ Libre »": "44G08",
            "Centre Médico-Psychologique et Hôpital de jour « La Noë de l’Epinette »": "44G09",
            "Centre Médico-Psychologique « La Nouaison »": "44G09",
            "Centre Médico-Psychologique et Hôpital de jour « Frida Kahlo »": "44I03",
            "Centre Médico-Psychologique et Hôpital de jour « Joséphine Baker »": "44I03",
            "Centre Médico-Psychologique et Hôpital de jour « La Roche Blanche »": "44I03",
            "Centre Médico-Psychologique et Hôpital de jour « La Tannerie »": "44I03",
        },
    },
    "thuir-communes": {
        "name": "recherche « Prendre un 1er contact » du CH de Thuir",
        "title": "CH de Thuir",
        # WordPress modified date of the page.
        "edition": "mars 2022",
        "url": "https://www.ch-thuir.fr/patient-es-et-aidant-es/pour-une-premiere-consultation/prendre-un-1er-contact/",
        # A form posted: no link to a commune's answer.
        "link": "https://www.ch-thuir.fr/patient-es-et-aidant-es/pour-une-premiere-consultation/prendre-un-1er-contact/",
        "at": "commune n° {} de la recherche",
        "sha256": "73aad751392a031dbd202ed7de6deb174c1b60170a190a3c2afa4944def676e7",
        "file": commune_tool_file("thuir"),
        "depts": ["66"],
        "partial": False,
        # The children search splits Perpignan into districts, Nyls is a
        # village of Ponteilla.
        "renames": {
            "FELLUNS": "Feilluns",
            "NYLS": "Ponteilla",
            "TARGASSONNE": "Targasonne",
            **{f"PERPIGNAN {q}": "Perpignan" for q in ("PORTE D’ESPAGNE", "SAINT-CHARLES", "SAINT-GAUDERIQUE", "SAINT-JEAN", "SAINT-MARTIN", "SAINT-MATHIEU")},
        },
        # Sector of each CMP: ANAP structures of the sector, the child ones
        # by « secteur Nord » (66I01) or « Sud » (66I02).
        "cmps": {
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel « Sol I Ven »": "66G01",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel « Conflent-Ribéral »": "66G02",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel « La Vanera »": "66G02",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel Thuir": "66G03",
            "Centre médico-psychologique Argelès": "66G04",
            "Centre médico-psychologique Céret": "66G04",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel Canet": "66G05",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel Elne": "66G05",
            "Centre médico-psychologique enfants et adolescents Osséja ( secteur Nord )": "66I01",
            "Centre médico-psychologique enfants et adolescents Prades ( secteur Nord)": "66I01",
            "Centre médico-psychologique Saint-Paul-de-Fenouillet (Antenne du CMP Perpignan - secteur Nord)": "66I01",
            "Centre médico-psychologique Cabestany": "66I02",
            "Centre médico-psychologique Port-Vendres (Antenne du CMP de Céret - secteur Sud )": "66I02",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel Céret ( secteur Sud )": "66I02",
            "Centre médico-psychologique et centre d'accueil thérapeutiques à temps partiel Thuir ( secteur Sud )": "66I02",
        },
    },
    "stcyr-communes": {
        "name": "recherche « Consultation / hospitalisation » du CH de Saint-Cyr-au-Mont-d'Or",
        "title": "CH de Saint-Cyr-au-Mont-d'Or",
        # Sitemap lastmod of the page and Last-Modified of its data file.
        "edition": "décembre 2026",
        "url": "https://www.ch-st-cyr69.fr/consultation-hospitalisation/",
        # Filtered in the browser: no link to a commune's answer.
        "link": "https://www.ch-st-cyr69.fr/consultation-hospitalisation/",
        "at": "commune « {} » de la recherche",
        "sha256": "de2f95f9a21da0376b5ab90d49028e15c2f22184031711f42409ef86c7679209",
        "file": commune_tool_file("stcyr"),
        "depts": ["69"],
        # The Rhône is shared with Le Vinatier and Saint-Jean-de-Dieu.
        "partial": True,
        "renames": {
            "ARDILLATS (Les)": "Les Ardillats",
            "TOUR DE SALVAGNY (LA)": "La Tour-de-Salvagny",
            "Albiny-sur-Saône": "Albigny-sur-Saône",
            "Belleville": "Belleville-en-Beaujolais",
            "Châtillon-d'Azergues": "Châtillon",
            "Corcelle-en-Beaujolais": "Corcelles-en-Beaujolais",
            "Cours-la-Ville": "Cours",
            "DEUX GRONES": "Deux-Grosnes",
            "EMERINGUES": "Émeringes",
            "Le Bois-d'Oingt": "Val d'Oingt",
            "Liergues": "Porte des Pierres Dorées",
            "Monsols": "Deux-Grosnes",
            "PROPRIERES": "Propières",
            "Pontcharra-sur-Turdine": "Vindry-sur-Turdine",
            "Pouilly-le-Monial": "Porte des Pierres Dorées",
            "ST BONNET LES BRUYERES": "Saint-Bonnet-des-Bruyères",
            "Saint-George-de-Reneins": "Saint-Georges-de-Reneins",
            "Saint-Jacques-des-Arrêtes": "Deux-Grosnes",
            "Saint-Julien-Bibost": "Saint-Julien-sur-Bibost",
            # Quarters of the 9th arrondissement of Lyon.
            **{q: "Lyon 9e" for q in ("La Duchère", "Saint-Rambert", "Vaise")},
        },
        # Sector of each CMP: the ANAP sector whose structures include it (the
        # poles G34, G35 and I14 of the names are not sector codes).
        "cmps": {
            # Adults. The Gleizé CMP also serves Belleville and its neighbours, which
            # the map gives 69G20.
            'CMP - Pôle G34, 691 Rue des Echarmeaux, Beaujeu': '69G20',
            "CMP - Pôle G35, Centre Hospitalier Gériatrique des Monts D'or - Pavillon Les violettes, Albigny": '69G21',
            'CMP - Pôle G35, 49/51 Rue des Docks, Lyon': '69G21',
            'CMP - CATTP - Pôle G35, Centre Didier Anzieu, Lyon': '69G21',
            "CMP - Centre Thérapeutique de jour - Pôle G35, 1 Avenue de Montlouis, Champagne Au Mont d'Or": '69G22',
            'CMP - Pôle G34, Hôpital local, Thizy': '69G23',
            'CMP CATTP - Pôle : G34, 46 rue Gaston Salet, Tarare': '69G23',
            "CMP CATTP - Pôle : G35, rue Louis Foucre, L'Arbresle": '69G23',
            "CMP - CATJ - Pôle G34, 278 rue de l'Ancienne Distillerie, Gleize": '69G24',
            'CMP CATTP - Pôle G34, Hôpital Local, Grandris': '69G24',
            "CMP CATTP - Pôle G34, Mairie, Bois D'Oingt": '69G24',
            # Children. The CATTP of the CH Nord Ouest, the Lyon 9e addresses on Rue
            # Diebold and Centre Didier Anzieu: sector of their communes.
            'CATTP - Pôle I14, CH Nord Ouest, Gleizé': '69I06',
            "CMP - CATTP - Pôle I14, 278 rue de l'Ancienne Distillerie, Gleizé": '69I06',
            'CMP - CATTP - Pôle I14, 278 Rue de la Distellerie, Gleizé': '69I06',
            'CMP - CATTP - Pôle I14, Belleville': '69I06',
            'CMP - CATTP - Pôle I14, 31 Rue Diebold, Lyon': '69I06',
            'CMP - Pôle I14 - Petite enfance (0-3 ans), 2 quai du Commerce, Lyon': '69I06',
            'CMP CATTP - Pôle : I14, Centre Didier Anzieu, Lyon': '69I06',
            "CMP - CATTP - Pôle I14 val de Saône, CH - Bat Perce Neige, St Cyr Au Mont d'Or": '69I10',
            'CMP - CATTP - Pôle I14, 5 Avenue Edouard Payen, Ecully': '69I10',
            "CMP - CATTP - Pôle I14, rue Louis Foucre, L'Arbresle": '69I10',
            "CMP - CATTP - Pôle I14, Mairie, Le Bois D'Oingt": '69I10',
            'CMP - CATTP - Pôle I14, 46 rue Gaston Salet, Tarare': '69I10',
            'CMP - CATTP - Pôle I14, 41 rue Etienne Dolet, Tarare': '69I10',
        },
    },
    "vinatier-communes": {
        "name": "recherche « Où consulter » du CH Le Vinatier",
        "title": "CH Le Vinatier",
        # The page shows no date: the latest edit of a structure of its JSON
        # ("tstamp", 20/10/2026).
        "edition": "octobre 2026",
        "url": "https://www.ch-le-vinatier.fr/offre-de-soins/ou-consulter-162.html",
        "link": "https://www.ch-le-vinatier.fr/offre-de-soins/ou-consulter-162.html",
        "at": "commune n° {} de la recherche",
        "sha256": "70af5ab7e685d073d52e0f79930ab1e4c19f6c84372ec957a57e222f886a31b2",
        "file": commune_tool_file("vinatier"),
        "depts": ["69"],
        # Saint-Jean-de-Dieu, Saint-Cyr and others share the Rhône.
        "partial": True,
        # The tool writes "2ième" for the map's "2e".
        "renames": {f"Lyon {n}ième": f"Lyon {n}e" for n in (2, 3, 4, 5, 6, 8)},
        # Sector of each CMP: the ANAP structures of the sector, else the sector
        # of its communes. The sector codes of the JSON are not the map's (69G37
        # for Bron and Décines, 69G31 and 69G36 for Lyon 3/6/8, 69I01 for Maryse
        # Bastié). None for the CMPs of several adult sectors: Perrache (69G01,
        # 69G02), Quadrille and Villette (69G03 to 69G05), Rillieux (69G06,
        # 69G07).
        "cmps": {
            "CADEO Perrache": None,
            "CADEO Pôle Centre Rive Gauche": None,
            "CADEO Rillieux-La-Pape": None,
            "CADEO Vaulx-en-Velin": "69G12",
            "CMP - Adulte - Perrache": None,
            "CMP - Adultes - Le Quadrille": None,
            "CMP - Adultes - Persoz": "69G08",
            "CMP - Adultes - Rillieux-La-Pape": None,
            "CMP - Adultes - Vaulx-en-Velin": "69G12",
            "CMP - Adultes - Villette": None,
            "CMP/CADEO Bron": "69G09",
            "CMP/CADEO Décines": "69G10",
            "CMP/CADEO Villeurbanne": "69G08",
            # "CMP Enfant Prost" of Neuville; the tool also lists Genas and Jons
            # (69I05) for it.
            "Antenne de pédopsychiatrie - Neuville": "69I02",
            "CMP - Enfants et Adolescents - Caluire": "69I02",
            "CMP - Enfants et Adolescents - Chassieu": "69I05",
            "CMP - Enfants et Adolescents - Croix Rousse": "69I01",
            "CMP - Enfants et Adolescents - Les Verchères": "69I02",
            "CMP - Enfants et Adolescents - Maryse Bastié": "69I03",
            "CMP - Enfants et Adolescents - Meyzieu": "69I05",
            "CMP - Enfants et Adolescents - Monplaisir": "69I03",
            "CMP - Enfants et Adolescents - Perrache": "69I01",
            "CMP - Enfants et Adolescents - Rillieux-la-Pape": "69I02",
            "CMP - Enfants et Adolescents - Vaulx-en-Velin": "69I05",
            "ITTAC – CMP Enfants de Villeurbanne": "69I04",
            "Périnatalité - Petite Enfance - Seconde Enfance - Adolescents - Moyen et Grands Autistes - Villeurbanne": "69I04",
        },
    },
    "rouffach-communes": {
        "name": "recherche « Trouver mon secteur » du CH de Rouffach",
        "title": "CH de Rouffach",
        # WordPress modified date of the page.
        "edition": "septembre 2024",
        "url": "https://www.ch-rouffach.fr/offre-de-soins/sectorisation/",
        # A script of the page redirects: the link opens the search.
        "link": "https://www.ch-rouffach.fr/offre-de-soins/sectorisation/",
        "at": "commune {} de la recherche",
        "sha256": "8b003545a534ed237f27ae363c2e3640e329f3b40215202329b9e260a88f5a2f",
        "file": commune_tool_file("rouffach"),
        "depts": ["67", "68"],
        # The search gives the sectors of all the hospitals of Alsace; only
        # Colmar, Mulhouse and Strasbourg, split by street, are left out.
        "partial": False,
        # Former communes of communes nouvelles and other names -> commune of
        # today. "KIRRWILLER-BOSSELSHAUSEN" names two communes again: Kirrwiller.
        "renames": {
            "ALLENWILLER": "Sommerau",
            "AMMERZWILLER": "Bernwiller",
            "ASPACH-LE-HAUT": "Aspach-Michelbach",
            "AUENHEIM": "Rountzenheim-Auenheim",
            "BIRKENWALD": "Sommerau",
            "BRUNSTATT": "Brunstatt-Didenheim",
            "DIDENHEIM": "Brunstatt-Didenheim",
            "DINSHEIM": "Dinsheim-sur-Bruche",
            "GEISWILLER": "Geiswiller-Zœbersdorf",
            "GINGSHEIM": "Wingersheim les Quatre Bans",
            "GRENTZINGEN": "Illtal",
            "HENFLINGEN": "Illtal",
            "HOHATZENHEIM": "Wingersheim les Quatre Bans",
            "HOLTZWIHR": "Porte du Ried",
            "KAYSERSBERG": "Kaysersberg Vignoble",
            "KIENTZHEIM": "Kaysersberg Vignoble",
            "KIRRWILLER-BOSSELSHAUSEN": "Kirrwiller",
            "LA-WALCK": "Val-de-Moder",
            "MASEVAUX": "Masevaux-Niederbruck",
            "MICHELBACH": "Aspach-Michelbach",
            "MITTELHAUSEN": "Wingersheim les Quatre Bans",
            "MORTZWILLER": "Le Haut Soultzbach",
            "NIEDERBRUCK": "Masevaux-Niederbruck",
            "OBERDORF": "Illtal",
            "PFAFFENHOFFEN": "Val-de-Moder",
            "PFETTISHEIM": "Truchtersheim",
            "RIEDWIHR": "Porte du Ried",
            "RINGELDORF": "Val-de-Moder",
            "ROUNTZENHEIM": "Rountzenheim-Auenheim",
            "SALENTHAL": "Sommerau",
            "SCHAFFHOUSE-SUR-ZORN": "Hochfelden",
            "SIGOLSHEIM": "Kaysersberg Vignoble",
            "SINGRIST": "Sommerau",
            "SOPPE-LE-HAUT": "Le Haut Soultzbach",
            "SOULTZ": "Soultz-Haut-Rhin",
            "SPECHBACH-LE-BAS": "Spechbach",
            "SPECHBACH-LE-HAUT": "Spechbach",
            "UBERACH": "Val-de-Moder",
            "WALDIGHOFEN": "Waldighoffen",
            "WINGERSHEIM": "Wingersheim les Quatre Bans",
            "ZOEBERSDORF": "Geiswiller-Zœbersdorf",
        },
        # The answer is the page of a sector, named after its hospital and number
        # ("CH-ROUFFACH-N" is the sector 68G0N). A Haut-Rhin page also prints the
        # child intersector of its communes (« Si vous êtes un enfant ou un
        # adolescent : Vous relevez de l'intersecteur I0x »), hence a dict by age.
        "cmps": {
            "CH-ERSTEIN-G-10": "67G10",
            "CH-ERSTEIN-G-11": "67G11",
            "CH-ERSTEIN-G-12": "67G12",
            "EPSAN-BRUMATH-G-01": "67G01",
            "EPSAN-BRUMATH-G-02": "67G02",
            "EPSAN-BRUMATH-G-03": "67G03",
            "EPSAN-BRUMATH-G-04": "67G04",
            "EPSAN-BRUMATH-G-05": "67G05",
            "EPSAN-BRUMATH-G-06": "67G06",
            "EPSAN-BRUMATH-G-07": "67G07",
            "CH-ROUFFACH-1": {"a": "68G01", "c": "68I01"},
            "CH-ROUFFACH-2": {"a": "68G02", "c": "68I01"},
            "CH-ROUFFACH-3": {"a": "68G03", "c": "68I01"},
            "CH-ROUFFACH-4": {"a": "68G04", "c": "68I02"},
            "CH-ROUFFACH-5": {"a": "68G05", "c": "68I02"},
            "CH-ROUFFACH-8": {"a": "68G08", "c": "68I02"},
            "CH-ROUFFACH-9": {"a": "68G09", "c": "68I02"},
            "CH-MULHOUSE-6": {"a": "68G06", "c": "68I03"},
            "CH-MULHOUSE-7": {"a": "68G07", "c": "68I03"},
            "CM-ROGGENBERG-ALTKIRCH-10": {"a": "68G10", "c": "68I03"},
        },
    },
    "erstein-communes": {
        "name": "recherche de secteur enfants et adolescents du CH d'Erstein",
        "title": "CH d'Erstein",
        # The page shows no date: the month of the download.
        "edition": "consultée en décembre 2026",
        "url": "https://www.ch-erstein.fr/je-suis-un-patient-un-resident/enfants-adolescents-16-ans/consultation/",
        # A POST form: the link opens the search.
        "link": "https://www.ch-erstein.fr/je-suis-un-patient-un-resident/enfants-adolescents-16-ans/consultation/",
        "at": "commune n° {} de la recherche",
        "sha256": "5bbc7201b75c7aa46be106cc055ef6d56ddaf5dff66e8e71017b9926f3d324fa",
        "file": commune_tool_file("erstein"),
        "depts": ["67"],
        # Children only, and Strasbourg (the HUS's 67I03) answers nothing.
        "partial": True,
        # Former communes of communes nouvelles -> commune of today.
        "renames": {
            "Allenwiller": "Sommerau",
            "Auenheim": "Rountzenheim-Auenheim",
            "Birkenwald": "Sommerau",
            "Geiswiller": "Geiswiller-Zœbersdorf",
            "Gingsheim": "Wingersheim les Quatre Bans",
            "Hohatzenheim": "Wingersheim les Quatre Bans",
            "La Walck": "Val-de-Moder",
            "Mittelhausen": "Wingersheim les Quatre Bans",
            "Pfaffenhoffen": "Val-de-Moder",
            "Pfettisheim": "Truchtersheim",
            "Ringeldorf": "Val-de-Moder",
            "Rountzenheim": "Rountzenheim-Auenheim",
            "Salenthal": "Sommerau",
            "Schaffhouse-sur-Zorn": "Hochfelden",
            "Singrist": "Sommerau",
            "Uberach": "Val-de-Moder",
            "Wingersheim": "Wingersheim les Quatre Bans",
            "Zoebersdorf": "Geiswiller-Zœbersdorf",
        },
        # The EPSAN's poles print their code; the centres de jour are the CH
        # d'Erstein's, whose only child sector is 67I04.
        "cmps": {
            "Pôle de psychiatrie infanto-juvénile 67I01": "67I01",
            "Pôle de psychiatrie infanto-juvénile 67I02": "67I02",
            "Centre de jour pour l'enfant, l'adolescent et sa famille de Molsheim": "67I04",
            "Centre de Jour pour l’enfant, l'adolescent et sa famille de Sélestat": "67I04",
            "Centre de jour pour l'enfant, l'adolescent et sa famille d'Erstein": "67I04",
        },
    },
    "fsjd22-communes": {
        "name": "recherche « Où m'adresser » du CH Dinan / Saint-Brieuc",
        "title": "CH Dinan / Saint-Brieuc (Fondation Saint-Jean-de-Dieu)",
        # WordPress modified date of the page.
        "edition": "mai 2024",
        "url": "https://chdinansaintbrieuc-fsjd.fr/nous-connaitre/ou-m-adresser/",
        # A form posted: no link to a commune's answer.
        "link": "https://chdinansaintbrieuc-fsjd.fr/nous-connaitre/ou-m-adresser/",
        "at": "commune « {} » de la recherche",
        "sha256": "458f32fd9337a3089a2ecc6d4cd4d905fd44e9e7b85932f52f3ef999d9f112d6",
        "file": commune_tool_file("fsjd22"),
        "depts": ["22"],
        # Other hospitals (Bégard, Plouguernével) share the department.
        "partial": True,
        # Pluduno became Val-d'Arguenon.
        "renames": {"Pluduno": "Val-d'Arguenon"},
        # ANAP structures of the sector. "CMP Saint-Brieuc" is listed in both
        # 22G04 and 22G05: 22G04, the sector of the communes answering it alone
        # (those of 22G05 also answer "CMP Lamballe"). The child CMPs are all of
        # the 22I02 sector.
        "cmps": {
            "CMP Dinan": "22G06",
            "CMP Lamballe": "22G05",
            "CMP Saint-Brieuc": "22G04",
            "CMPEA Dinan": "22I02",
            "CMPEA Lamballe": "22I02",
            "CMPEA Saint-Brieuc": "22I02",
        },
    },
    "sjd-communes": {
        "name": "recherche de structure du CH Saint-Jean-de-Dieu (Fondation ARHM)",
        "title": "CH Saint-Jean-de-Dieu",
        # WordPress modified date of the page.
        "edition": "novembre 2025",
        "url": "https://sjd.fondationarhm.fr/nos-structures/",
        # "{}" is the commune slug of the search, stored as the check's page.
        "link": "https://sjd.fondationarhm.fr/?s=&commune={}&priseencharge=consultation",
        "at": "commune « {} » de la recherche",
        "sha256": "25a1feea8fbe0326525d9c3e73683a2a30ed44076ca89177dadd6020ae90be75",
        "file": commune_tool_file("sjd"),
        "depts": ["69"],
        # The hospital's own sectors only, the south and west of the Rhône.
        "partial": True,
        # Former communes (Beauvallon and Chabanière merged theirs), districts
        # listed apart and short names.
        "renames": {
            "Bel Air (Francheville)": "Francheville",
            "Grigny": "Grigny-sur-Rhône",
            "La Mulatière (le Bas)": "La Mulatière",
            "La Mulatière (le Haut)": "La Mulatière",
            "Lyon 07": "Lyon 7e",
            "Oullins": "Oullins-Pierre-Bénite",
            "St Andéol le Château": "Beauvallon",
            "St Maurice sur Dargoire": "Chabanière",
            "Tassin (le Bourg)": "Tassin-la-Demi-Lune",
        },
        # The "G25" to "G27" and "i11", "i12" of the names are the hospital's own
        # numbers: each CMP takes the sector of the ANAP structures listing it
        # (else of its communes). The crisis centre and the CMP « Simone de
        # Beauvoir » serve the whole "G27", which the map splits into 69G13 and
        # 69G16.
        "cmps": {
            "CAPC – G27": None,
            "CMP « Simone de Beauvoir »": None,
            "CSA Saint Priest – G27": "69G13",
            "CSA Saint Symphorien d’Ozon – G27": "69G13",
            "CSA de Vénissieux Saint Fons – G27": "69G16",
            "CSA de Thurins | CMP/CATTP – G26": "69G14",
            "CSA de Tassin la Demi Lune – G25": "69G14",
            "CMP Condrieu – G26": "69G15",
            "CMP « Les bords du Gier » – G26": "69G15",
            "CSA Lyon 7 | CMP/CATTP – G25": "69G17",
            "Centre de soins ambulatoires Oullins – G25": "69G18",
            "CSA d’Yvours | CMP/CATTP – G26": "69G19",
            "CMP – Centre de soins Esther Bick – I12": "69I07",
            "CMP de Saint Fons – i12": "69I07",
            "CMP Winnicott – Vénissieux – i12": "69I07",
            "CMP Les Bords du Gier – Givors – i12": "69I08",
            "CMP de Mions – i12": "69I08",
            "CSA Monts du Lyonnais | CMP/CATTP – i11": "69I08",
            "CMP Oullins – i11": "69I09",
            "CMP Pierre Bénite – i11": "69I09",
            "CMP de Francheville – i11": "69I09",
            "CMP de Sainte Foy – i11": "69I09",
        },
    },
    "pyrenees-communes": {
        "name": "recherche « Où consulter » du CH des Pyrénées",
        "title": "CH des Pyrénées (Pau)",
        # Latest wp-json "modified" of the structures (Orthez, 2026-12-22).
        "edition": "décembre 2026",
        # wp-json types "secteurs" and "secteurs_communes" behind the form.
        "url": "https://www.ch-pyrenees.fr/ou-consulter/",
        "link": "https://www.ch-pyrenees.fr/ou-consulter/",
        # "{}" is the commune slug of the search.
        "at": "commune « {} » de la recherche",
        "sha256": "73d368fe3c484441e9613ce695b45c20f2b9767113a42ab1e4d09e6361181ada",
        "file": commune_tool_file("pyrenees"),
        "depts": ["64"],
        # The CH de la Côte Basque serves the Basque coast (64G06 to 64G08, 64I03).
        "partial": True,
        # Spellings and short names of the tool -> commune of today ("Soubiron" is
        # half of "Louvie-Soubiron", split in two terms on the children's side).
        "renames": {
            "Arien": "Arrien",
            "Arras-Larrebieu": "Arrast-Larrebieu",
            "Arzacq": "Arzacq-Arraziguet",
            "Castillon de Lembeye": "Castillon (Canton de Lembeye)",
            "Caubios": "Caubios-Loos",
            "Estialesq": "Estialescq",
            "Féas": "Ance Féas",
            "Labastide-Villefrance": "Labastide-Villefranche",
            "Labatut": "Labatut-Figuières",
            "Laguingue-Restoue": "Laguinge-Restoue",
            "Moissens-Lanusse": "Miossens-Lanusse",
            "Méritien": "Méritein",
            "Odiarp": "Ordiarp",
            "Ouse": "Ousse",
            "Ozenx-Montestruc": "Ozenx-Montestrucq",
            "Préchacq-Navarrex": "Préchacq-Navarrenx",
            "Salles-Mongisard": "Salles-Mongiscard",
            "Soubiron": "Louvie-Soubiron",
            "Vialet": "Vialer",
            "Viodos-Abenses-de-Bas": "Viodos-Abense-de-Bas",
        },
        # Sector of each CMP: the one whose ANAP structures include it. None for
        # Arudy, Billère and the children's Nay, whose communes split between
        # sectors (Arudy: 18 in 64G03, 14 in 64G04). Henri Duchêne (Pau)
        # is in no ANAP sector: that of its communes outside Pau, 64G03. The
        # "Centre de jour Nord Est Béarn" is the CMP de Morlaàs.
        "cmps": {
            "C.M.P. Arudy": None,
            "C.M.P. Henri Duchêne": "64G03",
            "C.M.P. Mauléon": "64G05",
            "C.M.P. de Garlin": "64G02",
            "C.M.P.-C.A.T.T.P.- Billère": None,
            "C.M.P.-C.A.T.T.P.-H.J. Oloron": "64G04",
            "C.M.P.-CA.T.T.P.-H.J. Nay": "64G03",
            "C.M.P./C.A.T.T.P./H.J. Adultes Orthez": "64G01",
            "C.M.P./H.J. Mourenx": "64G05",
            "Centre de jour Nord Est Béarn": "64G02",
            "C.M.P.E.A. Arudy": "64I02",
            "C.M.P.E.A. Couronne Ouest": "64I01",
            "C.M.P.E.A. Mauléon": "64I02",
            "C.M.P.E.A.-H.J. Nay": None,
            "C.M.P.E.A.-H.J. Oloron": "64I02",
            "C.M.P.E.A./H.J. Orthez (enfants & adolescents)": "64I02",
        },
    },
    "jury-communes": {
        "name": "recherche « Où consulter ? » de l'EPSM de Metz-Jury",
        "title": "EPSM de Metz-Jury",
        # WordPress modified date of the home page, which holds the form.
        "edition": "août 2026",
        "url": "https://www.epsm-metz-jury.fr/",
        # A POST form: the link opens the search.
        "link": "https://www.epsm-metz-jury.fr/",
        # "{}" is the commune name of the search, stored as the check's page.
        "at": "commune « {} » de la recherche",
        "sha256": "05a7ae76cc681b904f7367ae5b24a0ef557c93b49bba0da0346bf9ec9e36c0eb",
        "file": commune_tool_file("jury"),
        "depts": ["57"],
        # CHR Metz-Thionville, Sarreguemines and Lorquin share the Moselle.
        "partial": True,
        # The search lists villages and former communes, and misspells Charly and
        # Pournoy.
        "renames": {
            "ALEMONT": "Vigny",
            "ANCY-SUR-MOSELLE": "Ancy-Dornot",
            "AVANCY": "Sainte-Barbe",
            "BERLIZE": "Bazoncourt",
            "BUDANGE-SOUS-JUSTEMONT": "Fameck",
            "CHARLY-OURADOUR": "Charly-Oradour",
            "CHEVILLON": "Maizeroy",
            "COLLIGNY": "Colligny-Maizery",
            "DAIN-EN-SAULNOIS": "Rémilly",
            "DOMANGEVILLE": "Pange",
            "FRECOURT": "Servigny-lès-Raville",
            "FROIDCUL": "Moyeuvre-Grande",
            "FRONTIGNY": "Mécleuves",
            "GONDREVILLE": "Vry",
            "JUSTEMONT": "Vitry-sur-Orne",
            "LA LOBE": "Arry",
            "LANDONVILLERS": "Courcelles-Chaussy",
            "LANDREMONT": "Silly-sur-Nied",
            "LE KONACKER": "Hayange",
            "MALANCOURT-LA-MONTAGNE": "Amnéville",
            "MARSPICH": "Hayange",
            "MECHY": "Sanry-lès-Vigy",
            "MONTOY-FLANVILLE": "Ogy-Montoy-Flanville",
            "MORLANGE": "Fameck",
            "OLGY": "Argancy",
            "POURNOY-LA-GRACE": "Pournoy-la-Grasse",
            "REZONVILLE": "Rezonville-Vionville",
            "RUGY": "Argancy",
            "SAINT-AGNAN-SUR-MOSELLE": "Ogy-Montoy-Flanville",
            "SAINT-NICOLAS-EN-FORET": "Hayange",
            "SAINT-REMY": "Woippy",
            "VALLEE DE MONTVAUX": "Châtel-Saint-Germain",
            "VAUCREMONT": "Bazoncourt",
            "VEZON": "Marieulles",
            "VREMY": "Failly",
        },
        # The ANAP structures of each sector carry the CMP's number or address
        # (CMP5: Clouange, rue des Roses). CMP2 also answers communes the map
        # gives to 57G05.
        "cmps": {
            "CMP1": "57G01",
            "CMP2": "57G02",
            "CMP3": "57G03",
            "CMP4": "57G04",
            "CMP5": "57G05",
            "CMP6": "57G06",
        },
    },
    "marchant-communes": {
        "name": "recherche « Où consulter ? » du CH Gérard Marchant",
        "title": "CH Gérard Marchant",
        # Sitemap lastmod of the search page, 2018-02-28.
        "edition": "février 2018",
        "url": "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php",
        # "{}" is the commune label of the search, a GET: the link opens the answer (adults).
        "link": "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php?search=1&rue=&commune={}&public=38",
        "at": "commune « {} » de la recherche",
        "sha256": "7f3fba4092da6c13b1ef02491718c5be84b15fe582dd343fc3efe402edf784e2",
        "file": commune_tool_file("marchant"),
        "depts": ["31"],
        # The CHU of Toulouse and the hospital of Lannemezan (65) share the department.
        "partial": True,
        "renames": {
            "ARGUT DESSUS": "Argut-Dessous",
            "BORN": "Le Born",
            "BOUOGNE SUR GESSE": "Boulogne-sur-Gesse",
            "BURGAUD": "Le Burgaud",
            "CABANAC CAZEAUX": "Cabanac-Cazaux",
            "CABANIAL": "Le Cabanial",
            "CASTERA": "Le Castéra",
            "CAZARIL LASPENES": "Cazarilh-Laspènes",
            "CAZARIL TAMBOURNES": "Cazaril-Tambourès",
            "CIERP": "Cierp-Gaud",
            "CIERP GAUD SIGNAC": "Cierp-Gaud",
            "CUING": "Le Cuing",
            "FAGET": "Le Faget",
            "FAUGA": "Le Fauga",
            "FOUSSERET": "Le Fousseret",
            "FRECHET": "Le Fréchet",
            "GAUD": "Cierp-Gaud",
            "GRENADE SUR GARONNE": "Grenade",
            "GRES": "Le Grès",
            "ISLE EN DODON": "L'Isle-en-Dodon",
            "LA MAGDELEINE SUR TARN": "La Magdelaine-sur-Tarn",
            "LAFFITE VIGORDANE": "Lafitte-Vigordane",
            "LALOURET LAFITTEAU": "Lalouret-Laffiteau",
            "LAPEYRIERE": "Lapeyrère",
            "LASSERRE": "Lasserre-Pradère",
            "LEZ": "Saint-Béat-Lez",
            "MAGDELEINE SUR TARN": "La Magdelaine-sur-Tarn",
            "PIN MURELET": "Le Pin-Murelet",
            "PLAN": "Le Plan",
            "QUINT": "Quint-Fonsegrives",
            "RIEUX": "Rieux-Volvestre",
            "SAINT-BEAT": "Saint-Béat-Lez",
            "SAINT-FERREOL": "Saint-Ferréol-de-Comminges",
            "SAINT-JEAN L'HERM": "Saint-Jean-Lherm",
            "SAINT-JULIEN": "Saint-Julien-sur-Garonne",
            "SALERM": "Salherm",
            "SALVETAT LAURAGAIS": "La Salvetat-Lauragais",
            "SALVETAT SAINT GILLES": "La Salvetat-Saint-Gilles",
            "ST BEAT": "Saint-Béat-Lez",
            "ST FERREOL": "Saint-Ferréol-de-Comminges",
            "ST JEAN L'HERM": "Saint-Jean-Lherm",
            "ST JULIEN": "Saint-Julien-sur-Garonne",
            "TOURREILLES": "Les Tourreilles",
            "UNION": "L'Union",
            "VIELLEVIGNE": "Vieillevigne",
        },
        "cmps": {
            "Centre médico-psychologique de Muret": "31G01",
            "Centre médico-psychologique Carbonne": "31G02",
            "Centre médico-psychologique de Bessières (S3)": "31G03",
            "Centre médico-psychologique du Pont des Minimes": "31G03",
            "Centre médico-psychologique du Lauragais - Nailloux": "31G04",
            "Centre médico-psychologique Saint-Michel": "31G05",
            "Centre médico-psychologique Arènes - S6": "31G06",
            "Centre médico-psychologique de Colomiers": "31G06",
            # The page refers to the CMP of La Grave (CHU), 31G07; the map puts
            # about half of these communes in the Gers sector 32G02.
            "CASSELARDIT": "31G07",
            "Centre médico-psychologique Marengo": "31G08",
            "Centre médico-psychologique de Bessières (S8)": "31G08",
            # "Vous devez vous adresser à l'hôpital de LANNEMEZAN": its sector of
            # the Comminges (CMP of Saint-Gaudens), numbered in the Hautes-Pyrénées.
            "LANNEMEZAN": "65G04",
            # Child pages: the four CMPs of one map, or the service to call.
            "Centre médico-psychologique de Auterive": "31I02",
            "Centre médico-psychologique de Fonsorbes": "31I02",
            "Centre médico-psychologique de Tournefeuille": "31I02",
            "Centre Médico-psychologique du Volvestre": "31I02",
            "Prise en charge CHU": "31I01",
            "Prise en charge Guidance Infantile": "31I03",
        },
    },
    "montperrin-communes": {
        "name": "recherche de secteur du CH Montperrin",
        "title": "CH Montperrin",
        # Last-Modified of the static files of the search, 24/12/2026.
        "edition": "décembre 2026",
        "url": "https://www.ch-montperrin.fr/",
        # A block of the home page, without a link per commune.
        "link": "https://www.ch-montperrin.fr/",
        # "{}" is the commune id of the search, stored as the check's page.
        "at": "commune n° {} de la recherche",
        "sha256": "550ddc2277b3ddad9ad51b1ed9c15a81fe63603da64c1c592d90359fdbd2aa23",
        "file": commune_tool_file("montperrin"),
        "depts": ["13", "84"],
        # Aix-en-Provence, split by quarter, is left out. Valvert, Édouard Toulouse, AP-HM and Montfavet share these departments.
        "partial": True,
        # Villages and short names of the tool -> commune of today.
        "renames": {
            "Berre": "Berre-l'Étang",
            "Bivers": "Gardanne",
            "Cabriès / Calas": "Cabriès",
            "La Barque": "Fuveau",
            "La-Fare-les-Oliviers": "La Fare-les-Oliviers",
            "Lançon": "Lançon-Provence",
            "Le Canet de Meyreuil": "Meyreuil",
            "Pelissane": "Pélissanne",
            "Peyrolles": "Peyrolles-en-Provence",
            "Saint-Antonin": "Saint-Antonin-sur-Bayon",
            "Salon": "Salon-de-Provence",
        },
        # Sector of each CMP: the ANAP structures of the sector, else the sector
        # of all its communes (Jean Sutter, Méjanes, Cézanne, Adolescents,
        # Tallagard); both sectors (checked at hospital level) when the
        # communes split between two and no structure tells (Carabelli: 13G20
        # for 6, 13G19 for 3; CMP de l'Arc: 13I07 and 13I09, 2 each). La Boétie is a structure of 13I07, though the
        # map gives 13I09 to 2 of its 4 communes.
        "cmps": {
            "CMP Carabelli": "13G19+13G20",
            "CMP Gardanne": "13G22",
            "CMP Jean Sutter": "13G17",
            "CMP La Villa Mélodie": "13G21",
            "CMP La rose des sables": "13G20",
            "CMP Les tournesols": "13G21",
            "CMP Méjanes": "13G18",
            "CMP REGAIN": "13G18",
            "CMP Sainte Victoire": "13G17",
            "CMP Villa Blanche": "13G19",
            "CMP Adolescents": "13I08",
            "CMP Cézanne": "13I08",
            "CMP La Boetie": "13I07",
            "CMP La garance": "13I08",
            "CMP Le Gauguin": "13I07",
            "CMP Le Liourat": "13I07",
            "CMP Le Tallagard": "13I09",
            "CMP Longarel": "13I08",
            "CMP de Lambec": "13I09",
            "CMP de l'Arc": "13I07+13I09",
            "CMP le Trident": "13I09",
        },
    },
    "montfavet-communes": {
        "name": "recherche « Comment et où consulter ? » du CH de Montfavet",
        "title": "CH de Montfavet",
        # dateModified of the page (JSON-LD): 2026-11-09.
        "edition": "novembre 2026",
        "url": "https://www.ch-montfavet.fr/votre-parcours/comment-et-ou-consulter/",
        # A POST form: the link opens the search.
        "link": "https://www.ch-montfavet.fr/votre-parcours/comment-et-ou-consulter/",
        # "{}" is the commune name of the search, stored as the check's page.
        "at": "commune « {} » de la recherche",
        "sha256": "5f3c595f4dab15d17cb6fd2405c49a9fd2e505c13ce7dfef762fb0d2ba08258f",
        "file": commune_tool_file("montfavet"),
        "depts": ["13", "84"],
        # The Bouches-du-Rhône is mostly other hospitals', Pertuis is not
        # listed and a few communes answer no pôle (Lapalud, Althen-des-Paluds).
        "partial": True,
        # Former names of the tool -> commune of today.
        "renames": {
            "Althen-les-Paluds": "Althen-des-Paluds",
            "Castellet": "Castellet-en-Luberon",
        },
        # The answer is a pôle, with all its structures, the child one for the
        # whole hospital. In the Bouches-du-Rhône, the adult communes of the
        # Grand Avignon Alpilles pôle are those of the CMP L'Acampado
        # (Châteaurenard) and the CMP of Saint-Rémy, the 13G27 of the map (see
        # the Santé.fr page of L'Acampado in pdf_sources.py); those of the
        # Luberon-Val de Durance pôle (Orgon, Plan-d'Orgon, Sénas, its CMPs in
        # the Vaucluse) are left out. The other pôles span several sectors of
        # the hospital: hospital level.
        "cmps": {
            "Pôle Grand Avignon Alpilles (13)": "13G27",
            "Pôle Luberon-Val de Durance (13)": None,
            "Pôle Grand Avignon Alpilles (84)": MONTFAVET_ADULTS,
            "Pôle Luberon-Val de Durance (84)": MONTFAVET_ADULTS,
            "Pôle des Aigues et du Ventoux (84)": MONTFAVET_ADULTS,
            "Pôle de psychiatrie de l’enfant et de l’adolescent (13)": MONTFAVET_CHILDREN,
            "Pôle de psychiatrie de l’enfant et de l’adolescent (84)": MONTFAVET_CHILDREN,
        },
    },
    "loiret-communes": {
        "name": "recherche « Où consulter ? » de l’EPSM du Loiret Georges Daumézon",
        "title": "EPSM du Loiret Georges Daumézon",
        # wp-json modified of the page: 2018-07-13.
        "edition": "juillet 2018",
        "url": "https://www.epsm-loiret.fr/ou-consulter/",
        # A POST form: the link opens the search.
        "link": "https://www.epsm-loiret.fr/ou-consulter/",
        "at": "commune n° {} de la recherche",
        "sha256": "b4b2bf85703a2dcb277500d62bc30ad8fc219e3545452a0611e344af660a7ddc",
        "file": commune_tool_file("loiret"),
        "depts": ["45"],
        # The Montargois (45G06, 45I03) and the children of the Giennois are not
        # answered, and Orléans is split by street (left out).
        "partial": True,
        # Former communes and misspellings of the tool -> commune of today.
        "renames": {
            "Boiscommun-Chemault": "Boiscommun",
            "Bougy-Lez-Neuvile": "Bougy-lez-Neuville",
            "Bray-en-Val": "Bray-Saint-Aignan",
            "Courcelles": "Courcelles-le-Roi",
            "Crottes-en-Pithiveraies": "Crottes-en-Pithiverais",
            "Malesherbes": "Le Malesherbois",
            "Neuville-sur-Essonne-(la)": "La Neuville-sur-Essonne",
            "Ouvrouer-des-Champs": "Ouvrouer-les-Champs",
            "Pouily-les-Gien": "Poilly-lez-Gien",
            "Rechebien": "Rebréchien",
            "Saint-Florent": "Saint-Florent-le-Jeune",
        },
        # Sector of each CMP: the ANAP structures of the sector, which all its
        # communes follow for the adults. The child search names "(enfants)" are
        # ours. None: the communes of the CMP split between 45I01 and 45I02 (Saran
        # and Châteauneuf are ANAP structures of 45I02, but the search also sends
        # them the west of 45I01 and the south bank of the Loire; Saint-Jean-de-la-
        # Ruelle is no ANAP structure). Fleury Emile Zola: 8 of its 9 communes.
        "cmps": {
            "CMP Saran Chêne Maillard": "45G01",
            "CMP Fleury Pablo Picasso": "45G01",
            "CMP Meung sur Loire": "45G02",
            "CMP Orléans Frantz Fanon": "45G02",
            "CMP Orléans Chanzy": "45G03",
            "CMP Châteauneuf sur Loire": "45G04",
            "CMP Saint Jean de Braye": "45G04",
            "CMP Orléans La Source": "45G05",
            "CMP Gien": "45G07",
            "CMP Sully sur Loire": "45G07",
            "CMP Pithiviers": "45G08",
            "CMP Meung Sur Loire (enfants)": "45I01",
            "CMP Orléans La Bascule (enfants)": "45I01",
            "CATTG Orléans Bourgogne (enfants)": "45I02",
            "CMP Fleury Emile Zola (enfants)": "45I02",
            "CMP Orléans Bourgogne (enfants)": "45I02",
            "CMP Pithiviers (enfants)": "45I02",
            "CMP Châteauneuf sur Loire (enfants)": None,
            "CMP Saint Jean de la Ruelle (enfants)": None,
            "CMP Saran (enfants)": None,
        },
    },
    "cesame-communes": {
        "name": "recherche de sectorisation du CESAME (Angers)",
        "title": "CESAME Angers",
        # "Modifié le 10/03/2026".
        "edition": "mars 2026",
        "url": "https://www.ch-cesame-angers.fr/patiente-et-proches/sectorisation",
        # An AJAX form: no link to a commune's answer.
        "link": "https://www.ch-cesame-angers.fr/patiente-et-proches/sectorisation",
        "at": "commune n° {} de la recherche",
        "sha256": "946af45c0d23416f60853fb8228c8ddf2569047dbf212e4928d3b96147cb82c1",
        "file": commune_tool_file("cesame"),
        "depts": ["49"],
        # The hospitals of Cholet and Saumur share the department.
        "partial": True,
        # A former commune of a commune nouvelle is printed "Commune (Former)",
        # with « é » for other accented letters ("Préviére") and a few typos.
        "renames": {
            **{
                f"{printed} ({former})": commune
                for printed, (commune, formers) in {
                    "Baugé-en-Anjou": ("Baugé-en-Anjou", ["Baugé", "Bocé", "Chartrené", "Cheviré-le-Rouge", "Clefs", "Cuon", "Fougeré", "Le Guédéniau", "Le Viel-Baugé", "Montpollin", "Pontigné", "Saint-Martin-d'Arcé", "Saint-Quentin-lés-Beaurepaire", "Vaulandry", "échemiré"]),
                    "Beaufort-en-Anjou": ("Beaufort-en-Anjou", ["Beaufort-en-Vallée", "Gée"]),
                    "Bellevigne-en-Layon": ("Bellevigne-en-Layon", ["Champ-sur-Layon", "Faveraye-Méchelles", "Faye-d'Anjou", "Rablay-sur-Layon", "Thouarcé"]),
                    "Blaison-Saint-Sulpice": ("Blaison-Saint-Sulpice", ["Blaison-Gohier", "Saint-Sulpice"]),
                    "Brissac-Loire-Aubance": ("Brissac Loire Aubance", ["Brissac-Quincé", "Charcé-Saint-Ellier-sur-Aubance", "Chemellier", "Coutures", "Les Alleuds", "Luigné", "Saint-Rémy-la-Varenne", "Saint-Saturnin-sur-Loire", "Saulgé-l'Hépital", "Vauchrétien"]),
                    "Chemillé-en-Anjou": ("Chemillé-en-Anjou", ["Chanzeaux", "La Salle-de-Vihiers", "Valanjou"]),
                    "Doué-en-Anjou": ("Doué-en-Anjou", ["Brigné", "Concourson-sur-Layon", "Doué-en-Anjou", "Doué-la-Fontaine", "Forges", "Les Verchers-sur-Layon", "Meigne", "Montfort", "Saint-Georges-sur-Layon"]),
                    "Erdre-en-Anjou": ("Erdre-en-Anjou", ["Brain-sur-Longuenée", "Erdre-en-Anjou", "Gené", "La Pouéze", "Vern-d'Anjou"]),
                    "Gennes-Val-de-Loire": ("Gennes-Val-de-Loire", ["Chénehutte-Tréves-Cunault", "Gennes", "Grézillé", "Le Thoureil", "Saint-Georges-des-Sept-Voies"]),
                    "Huillé-Lézigné": ("Huillé-Lézigné", ["Huillé", "Lézigné"]),
                    "Ingrandes-le-Fresne-sur-Loire": ("Ingrandes-le-Fresne-sur-Loire", ["Ingrandes", "Le Fresne-sur-Loire"]),
                    "Jarzé Villages": ("Jarzé Villages", ["Beauvau", "Chaumont-d'Anjou", "Jarzé", "Lué-en-Baugeois"]),
                    "Le Lion-d'Angers": ("Le Lion-d'Angers", ["Andigné"]),
                    "Le Plessis-Grammoire": ("Le Plessis-Grammoire", ["49124 "]),
                    "Les Bois-d'Anjou": ("Les Bois d'Anjou", ["Brion", "Fontaine-Guérin", "Saint-Georges-du-Bois"]),
                    "Les Garennes-sur-Loire": ("Les Garennes sur Loire", ["Juigné-sur-Loire", "Saint-Jean-des-Mauvrets"]),
                    "Les Hauts-d'Anjou": ("Les Hauts-d'Anjou", ["Brissarthe", "Champigné", "Cherré", "Chéteauneuf-sur-Sarthe", "Contigné", "Marigné", "Querré", "Séurdres"]),
                    "Loire-Authion": ("Loire-Authion", ["Andard", "Bauné", "Brain-sur-l'Authion", "Corné", "La Bohalle", "La Dagueniére", "Saint Mathurin-sur-Loire"]),
                    "Longuenée-en-Anjou": ("Longuenée-en-Anjou", ["La Meignanne", "La Membrolle-sur-Longuenée", "Le Plessis-Macé", "Pruillé"]),
                    "Lys-Haut-Layon": ("Lys-Haut-Layon", ["La Fosse-de-Tigné", "Les Cerqueux-sous-Passavant", "Nueil-sur-Layon", "Tancoigne", "Tigné", "Trémont", "Vihiers"]),
                    "Mauges-sur-Loire": ("Mauges-sur-Loire", ["Beausse", "Botz-en-Mauges", "Bourgneuf-en-Mauges", "La Chapelle-Saint-Florent", "La Pommeraye", "Le Marillais", "Le Mesnil-en-Vallée", "Montjean-sur-Loire", "Saint-Florent-le-Vieil", "Saint-Laurent-de-la-Plaine", "Saint-Laurent-du-Mottay"]),
                    "Mazé-Milon": ("Mazé-Milon", ["Fontaine-Milon", "Mazé"]),
                    "Morannes-sur-Sarthe-Daumeray": ("Morannes sur Sarthe-Daumeray", ["Chemiré-sur-Sarthe", "Daumeray", "Morannes"]),
                    "Noyant-Villages": ("Noyant-Villages", ["Auverse", "Breil", "Broc", "Chavaignes", "Chigné", "Dénezé-sous-le-Lude", "Genneteil", "Lasse", "Liniéres-Bouton", "Meigné-le-Vicomte", "Méon", "Noyant", "Paréay-les-Pins"]),
                    "Ombrée d'Anjou": ("Ombrée d'Anjou", ["Chazé-Henry", "Combrée", "Grugé-l'HépitAL", "La Chapelle-Hullin", "La Préviére", "Le Tremblay", "Noéllet", "Pouancé", "Saint-Michel-et-Chanveaux", "Vergonnes"]),
                    "Rives-du-Loir-en Anjou": ("Rives-du-Loir-en-Anjou", ["Soucelles", "Villevéque"]),
                    "Saint-Léger-de-Liniéres": ("Saint-Léger-de-Linières", ["Saint-Jean-de-Liniéres", "Saint-Léger-des-Bois"]),
                    "Segré-en-Anjou-Bleau": ("Segré-en-Anjou Bleu", ["Marans"]),
                    "Segré-en-Anjou-Bleu": ("Segré-en-Anjou Bleu", ["Aviré", "Chatelais", "L'Hétellerie-de-Flée", "La Chapelle-sur-Oudon", "La Ferriére-de-Flée", "Le Bourg-d'Iré", "Louvaines", "Montguillon", "Noyant-la-Gravoyére", "Nyoiseau", "Saint-Martin-du-Bois", "Saint-Sauveur-de-Flée", "Sainte-Gemmes-d'Andigné", "Segré"]),
                    "Terranjou": ("Terranjou", ["Chavagnes", "Martigné-Briand", "Notre-Dame-d'Alenéon"]),
                    "Tuffalun": ("Tuffalun", ["Ambillou-Chéteau", "Louerre", "Noyant-la-Plaine"]),
                    "Val-d'Erdre-Auxence": ("Val d'Erdre-Auxence", ["La Cornuaille", "Le Louroux-Beconnais", "Villemoisan"]),
                    "Val-du-Layon": ("Val-du-Layon", ["Saint-Aubin-de-Luigné", "Saint-Lambert-du-Lattay"]),
                    "Verriéres-en-Anjou": ("Verrières-en-Anjou", ["Pellouailles-les-Vignes", "Saint-Sylvain-d'Anjou"]),
                }.items()
                for former in formers
            },
            "Brissac-Loire-Aubance Charcé-Saint-Ellier-sur-Aubance)": "Brissac Loire Aubance",
            "Chenillé-Champteuse": "Chenillé-Champteussé",
            "Chenillé-Champteuse (Champteuse-sur-Baconne)": "Chenillé-Champteussé",
            "Chenillé-Champteuse (Chenillé-Changé)": "Chenillé-Champteussé",
            "Le Plessis-Grammoire (49124 )": "Le Plessis-Grammoire",
            "Noyant-Villages (Chalonnes-sous-le-Lude)-": "Noyant-Villages",
            "Vernoil": "Vernoil-le-Fourrier",
        },
        # The answers name a sector (after its CMP): the ANAP sector whose
        # structures include that CMP. The pole charts of September 2026 group
        # them differently (Loire 1 to 3, Maine A and B).
        "cmps": {
            "Buttes de Pigeon": "49G04",
            "Roi René": "49G01",
            "Orgemont": "49G02",
            "Doué-en-Anjou": "49G07",
            "Baugé": "49G06",
            "Saint-Georges-sur-Loire": "49G03",
            # The CMPs of Segré and Avrillé are both in 49G05.
            "Segré": "49G05",
            "Avrillé": "49G05",
            # No ANAP structure; its only commune (Bouchemaine) is of 49G03, and
            # the pole Maine chart puts it with Saint-Georges-sur-Loire.
            "Quémard Blandin": "49G03",
            # No ANAP structure, its communes split between 49G04, 49G06 and 49G03.
            "Daviers": None,
            "Segré (enfants)": "49I04",
            "Saint-Georges-sur-Loire (enfants)": "49I04",
            "Picasso (enfants)": "49I01",
            "Trélazé (enfants)": "49I01",
            "Chagall (enfants)": "49I01",
            "Tosquelles (enfants)": "49I04",
        },
    },
    "tours-communes": {
        "name": "recherche de sectorisation psychiatrie du CHRU de Tours",
        "title": "CHRU de Tours",
        # WordPress modified date of the page.
        "edition": "janvier 2025",
        "url": "https://www.chu-tours.fr/sectorisation-psychiatrie/",
        # "{}" is the commune id of the search, stored as the check's page.
        "link": "https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id={}&action=sectorisation&sect_type=c",
        "at": "commune n° {} de la recherche",
        "sha256": "e8b50df153322c145b0a15632ce28ca3cf52fc89b4e9086a775441a1537bcd27",
        "file": commune_tool_file("tours"),
        "depts": ["37"],
        # The search answers every commune of the department but Tours (split by
        # streets), those of the Amboise, Chinon and Loches hospitals too.
        "partial": False,
        # "Name (article)" labels, misspellings and the two former communes of
        # Tauxigny-Saint-Bauld.
        "renames": {
            "Boulay (le)": "Le Boulay",
            "Celle-Guenand (la)": "La Celle-Guenand",
            "Celle-Saint-Avant (la)": "La Celle-Saint-Avant",
            "Chapelle-Blanche-Saint-Martin (la)": "La Chapelle-Blanche-Saint-Martin",
            "Chapelle-aux-Naux (la)": "La Chapelle-aux-Naux",
            "Chapelle-sur-Loire": "La Chapelle-sur-Loire",
            "Civray-sur-Evres": "Civray-sur-Esves",
            "Croix-en-Touraine (la)": "La Croix-en-Touraine",
            "Côteau-sur-Loire": "Coteaux-sur-Loire",
            "Ferrière (la)": "La Ferrière",
            "Fondetttes": "Fondettes",
            "Grand-Pressigny (le)": "Le Grand-Pressigny",
            "Guerche (la)": "La Guerche",
            "Hermites (les)": "Les Hermites",
            "Ile-Bouchard (l’)": "L'Île-Bouchard",
            "Liège (le)": "Le Liège",
            "Louroux (le)": "Le Louroux",
            "Marcé-sur-Esvres": "Marcé-sur-Esves",
            "Membrolle-sur-Choisille (la)": "La Membrolle-sur-Choisille",
            "Perrrusson": "Perrusson",
            "Petit-Pressigny (le)": "Le Petit-Pressigny",
            "Riche (la)": "La Riche",
            "Roche-Clermault (la)": "La Roche-Clermault",
            "Saint-Bauld": "Tauxigny-Saint-Bauld",
            "Tauxigny": "Tauxigny-Saint-Bauld",
            "Tour-Saint-Gelin (la)": "La Tour-Saint-Gelin",
            "Ville-aux-Dames (la)": "La Ville-aux-Dames",
        },
        # The ANAP structures of each sector, else the sector of its communes
        # (Amboise, Loches, all of them). Psychiatrie D: its structure is the
        # 37G03 one, though a few communes of 37G02 and 37G05 are answered too.
        "cmps": {
            "Centre Médico Psychologique (CMP) - Centre Hospitalier Intercommunal Amboise - Château-Renault (CHIC)": "37G07",
            "Centre Médico Psychologique (CMP) - Clinique Psychiatrique Universitaire (CPU)": "37G02",
            "Centre Médico Psychologique (CMP) - Psychiatrie D": "37G03",
            "Centre Médico Psychologique (CMP) de Loches": "37G06",
            "Centre Médico Psychologique Saint Jean de Chinon (CMP Centre Saint Jean)": "37G05",
            "Psychiatrie A - CMP": "37G01",
            'Psychiatrie B - CPTS - Hospitalisation de jour CATTP - CMP "Espace de la Douzillère"': "37G04",
        },
    },
    "larochelle-communes": {
        "name": "Hôpitaux La Rochelle Ré Aunis",
        "title": "Annuaire CMP des Hôpitaux La Rochelle Ré Aunis",
        # og:updated_time of the page.
        "edition": "janvier 2024",
        "url": "https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/annuaire-cmp/",
        "link": "https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/annuaire-cmp/",
        # The select's option value.
        "at": "commune n° {} de la recherche",
        "sha256": "3048c1e2c7addefe294a8961a80997e0f5075269c608cc3fd508433ce7f883d1",
        "file": commune_tool_file("larochelle"),
        "depts": ["17"],
        # Sectors 1 to 3 only: Saint-Jean-d'Angely, Saintes, Royan and Jonzac
        # belong to other hospitals or are not in the select.
        "partial": True,
        # Former communes merged into a commune nouvelle, spelling variants.
        "renames": {
            "Cramchaban": "Cram-Chaban",
            "Marennes": "Marennes-Hiers-Brouage",
            "St. Germain de Marencennes": "Saint-Pierre-La-Noue",
            "Vandré": "La Devise",
        },
        # Sector of each CMP: ANAP structures of the sector, which all the
        # communes of the CMP confirm. La Rochelle's streets are split between
        # the Sémaphore (17G01) and the Caravelle (17G02).
        "cmps": {
            "Antenne CMP-CATTP Marans": "17G01",
            "Antenne CMP-CATTP St-Martin-de-Ré": "17G01",
            "Antenne CMP-CATTP Surgères": "17G01",
            "CMP Le Sémaphore": "17G01",
            "CMP - CATTP Le Belem": "17G02",
            "CMP La Caravelle": "17G02",
            "CMP L'Estran": "17G03",
            "CMP Le Cap": "17G03",
            "CMP Le Pavois": "17G03",
            "CMPE LA ROCHELLE": "17I01",
            "CMP-E Rochefort": "17I01",
            "CMPE MARENNES": "17I03",
            "CMPE Oléron": "17I03",
        },
    },
    "cpa01-communes": {
        "name": "annuaire cartographique du Centre Psychothérapique de l'Ain",
        "title": "Centre Psychothérapique de l'Ain",
        # article:modified_time 2023-09-07 of the search page.
        "edition": "septembre 2023",
        "url": "https://www.cpa01.fr/consultations/?cartographie",
        "link": "https://www.cpa01.fr/consultations/?cartographie",
        # "{}" is the commune id of the search, stored as the check's page.
        "at": "commune « {} » de la recherche",
        "sha256": "e1b2015dcb0a25710d3ca971383c8418b1611d949954c656d992f6f13a8fb39a",
        "file": commune_tool_file("cpa01"),
        "depts": ["01"],
        "partial": False,
        # Former communes merged since (the communes nouvelles take their
        # name), and two typos.
        "renames": {
            "Arbigneu": "Arboys en Bugey",
            "Bellegarde sur Valserine": "Valserhône",
            "Belmont-Luthézieu": "Valromey-sur-Séran",
            "Bâgé-la-Ville": "Bâgé-Dommartin",
            "Chavannes-sur-Suran": "Nivigne et Suran",
            "Cormoranche en Bugey": "Plateau d'Hauteville",
            "Cras-sur-Reyssouze": "Bresse Vallons",
            "Culoz": "Culoz-Béon",
            "Hautevlle-Lompnès": "Plateau d'Hauteville",
            "Hotonnes": "Haut Valromey",
            "Treffort": "Val-Revermont",
            "Virieu-le-Petit": "Arvière-en-Valromey",
        },
        # The ANAP sector of the CMP, the one of all its communes; the child
        # CMPs are all of 01I01.
        "cmps": {
            "CMP Ambérieu-en-Bugey": "01G04",
            "CMP Bellegarde-sur-Valserine": "01G03",
            "CMP Belley": "01G04",
            "CMP Bourg-en-Bresse": "01G01",
            "CMP Châtillon-sur-Chalaronne": "01G02",
            "CMP Ferney-Voltaire": "01G03",
            "CMP Montluel": "01G04",
            "CMP Montrevel-en-Bresse": "01G02",
            "CMP Oyonnax": "01G03",
            "CMPIJ Ambérieu-en-Bugey": "01I01",
            "CMPIJ Bellegarde-sur-Valserine": "01I01",
            "CMPIJ Belley": "01I01",
            "CMPIJ Bourg-en-Bresse": "01I01",
            "CMPIJ Châtillon-sur-Chalaronne": "01I01",
            "CMPIJ Ferney-Voltaire": "01I01",
            "CMPIJ Oyonnax": "01I01",
            "CMPIJ Saint-Maurice-de-Beynost": "01I01",
            "CMPIJ Trévoux": "01I01",
        },
    },
    "epsmcaen-communes": {
        "name": "recherche « Trouver une consultation dans le Calvados » de l'EPSM Caen",
        "title": "EPSM Caen",
        # The WordPress modified date of the page (2025-06-20).
        "edition": "juin 2025",
        "url": "https://epsm-caen.fr/trouver-une-consultation-dans-le-calvados/",
        # A form posted: no link to a commune's answer.
        "link": "https://epsm-caen.fr/trouver-une-consultation-dans-le-calvados/",
        "at": "commune « {} » de la recherche",
        "sha256": "00167e4c386317c588a2e3255de4860deb35dc1074458aff06886c8754120c10",
        "file": commune_tool_file("epsmcaen"),
        "depts": ["14"],
        # The CHU Caen and the CH of Aunay-Bayeux serve other sectors.
        "partial": True,
        # Former communes of communes nouvelles; Saline, the commune of Troarn
        # and Sannerville the courts undid, is read as Troarn (its postcode).
        "renames": {
            "Cesny-Bois-Halbout": "Cesny-les-Sources",
            "Le Hom": "Thury-Harcourt-le-Hom",
            "May-sur-Orne": "Saint-Martin-de-May",
            "Rocquancourt": "Castine-en-Plaine",
            "Saint-Aignan-de-Cramesnil": "Le Castelet",
            "Saline": "Troarn",
            "Trois-Monts": "Montillières-sur-Orne",
            "Victot-Pontfol": "Victot-en-Auge",
        },
        # ANAP structures of the sector. "CMPEA Aunay-sur-Odon" is an ANAP
        # structure of 14I04, but the tool answers it with those of Bayeux and
        # Hérouville for 153 communes of 14I01: read as 14I01. Folie Couvrechef and Calvaire Saint-Pierre are in no
        # ANAP structure and their communes split between 14G09 and 14G02.
        "cmps": {
            "CMP Yves Guillou (Caen)": "14G03",
            "CMP Falaise": "14G03",
            "CMP Carmélites": "14G02",
            "CMP Condé-en-Normandie": "14G04",
            "CMP Évrecy": "14G04",
            "CMP Vire Normandie": "14G04",
            "Centre de Santé Mentale de Lisieux": "14G07",
            "CMP Lisieux – Centre de Santé Mentale": "14G07",
            "CMP Saint Pierre-en-Auge (Antenne CMP Lisieux)": "14G07",
            "CMP Mézidon Vallée d’Auge (antenne CMP Lisieux)": "14G07",
            "Centre Médico Psychologique (Dives sur Mer)": "14G08",
            "CMP Équemauville": "14G08",
            "Centre Médico-Psychologique Folie Couvrechef": None,
            "Centre Médico-Psychologique du Calvaire Saint-Pierre": None,
            "CMPEA Hérouville-St-Clair": "14I01",
            "CMPEA Bayeux": "14I01",
            "Centre Médico-Psychologique/Centre de Consultation Thérapeutique de l’Enfant et de la Famille (CCTEF) – Caen": "14I02",
            "CMPE Colombelles": "14I02",
            "CMPEA Falaise": "14I02",
            "CMPEA Dives-sur-Mer": "14I03",
            "CMPEA Lisieux": "14I03",
            "CMPEA Saint Pierre-en-Auge": "14I03",
            "CMPEA Aunay-sur-Odon": "14I01",
            "CMPEA Vire Normandie": "14I04",
            "Centre Médico-Psychologique Enfants et Adolescents – Condé en Normandie": "14I04",
        },
    },
    "montdemarsan-communes": {
        "name": "cartes des secteurs de psychiatrie du CHI de Mont-de-Marsan",
        "title": "CHI de Mont-de-Marsan et du Pays des Sources",
        # wp-json "modified" 2025-01-17 of the page embedding the two Google My
        # Maps (their KML carries no date).
        "edition": "janvier 2025",
        "url": "https://www.ch-mt-marsan.fr/psychiatrie-qui-contacter/",
        "link": "https://www.ch-mt-marsan.fr/psychiatrie-qui-contacter/",
        # "{}" is the INSEE code of the commune, stored as the check's page.
        "at": "commune {} des cartes",
        "sha256": "8ddf99b4188820380ed2b420703e8788cae1d0c42fdee71009d70c3c6e03812e",
        "file": commune_tool_file("montdemarsan"),
        "depts": ["40"],
        # The CH de Dax serves the west of the Landes.
        "partial": True,
        # The communes are those of geo.api.gouv.fr: no rename.
        "renames": {},
        # The polygons of the maps, named by their descriptions: ANAP has no
        # structure of these names, each is the sector of 95 % or more of its
        # communes (Nord 57 of 60, Sud 87 of 90, the child one 172 of 173; the
        # others are communes next to Mont-de-Marsan, in 40G02 for the ANAP
        # map, and Bassercles, in 40I02).
        "cmps": {
            "Secteur extra hospitalier Adultes Landes Est": "40G02",
            "Secteur extra hospitalier Adultes Landes Nord": "40G01",
            "Secteur extra hospitalier adultes Landes Sud": "40G03",
            "Secteur psychiatrique infanto-juvénile de Mont de Marsan": "40I01",
        },
    },
    "chs73-communes": {
        "name": "recherche de CMP du CHS de la Savoie",
        "title": "CHS de la Savoie",
        # The page of the search, /structures-en-savoie/: dateModified 2026-04-27.
        "edition": "avril 2026",
        "url": "https://www.chs-savoie.fr/structures-en-savoie/",
        # AJAX searches: the link opens the page holding them.
        "link": "https://www.chs-savoie.fr/structures-en-savoie/",
        # The ids of the tool change at each request: "{}" is the commune label.
        "at": "commune « {} » de la recherche",
        "sha256": "94cad3aec327c633ee91872503d65bb96a738197636ab3b01b4574ddf7f4d82a",
        "file": commune_tool_file("chs73"),
        "depts": ["73"],
        # The CHS serves the six adult and three child sectors of the department.
        "partial": False,
        # Spellings, former communes (Aime, Bonneval), halves of a name (Arvey,
        # Trouet) and districts of Chambéry -> commune of today.
        "renames": {
            "AIME": "Aime-la-Plagne",
            "ARVEY": "Verrens-Arvey",
            "BELMONTTRAMONET": "Belmont-Tramonet",
            "BETTON-BETTONNET": "Betton-Bettonet",
            "BONNEVAL": "La Léchère",
            "CHAMBERY CHANTEMERLE": "Chambéry",
            "CHAMBERY LA CASSINE": "Chambéry",
            "CHAMBERY LE BIOLLAY": "Chambéry",
            "CHAMBERY LE HAUT DE MACHE": "Chambéry",
            "CHAMBERY LE PIOCHET": "Chambéry",
            "CHAMBERY LES HAUTS DE CHAMBERY": "Chambéry",
            "CHAMBÉRY LE VIEUX": "Chambéry",
            "CHAMBÉRY VILLE": "Chambéry",
            "CHAMPIGNY EN VANOISE": "Champagny-en-Vanoise",
            "COISE": "Coise-Saint-Jean-Pied-Gauthier",
            "CREST-VOLLAND": "Crest-Voland",
            "DU MONT DU CHAT": "La Chapelle-du-Mont-du-Chat",
            "ESSERT BLAY": "Esserts-Blay",
            "LA TOUR EN MAURIENNE (LE CHATEL, HERMILLON)": "La Tour-en-Maurienne",
            "LE BIOLLAY": "Chambéry",
            "LE MONTCEL": "Montcel",
            "LE PIOCHET": "Chambéry",
            "LE PONTHET": "Le Pontet",
            "LES AVANCHERS": "Les Avanchers-Valmorel",
            "LES BELLEVILLES": "Les Belleville",
            "LES HAUTS DE CHAMBÉRY": "Chambéry",
            "LES MOLETTES": "Les Mollettes",
            "MEYRIEUX": "Meyrieux-Trouet",
            "NOTRE DAME DES MILLERES": "Notre-Dame-des-Millières",
            "NOTRE DE DAME DU CRUET": "Notre-Dame-du-Cruet",
            "PRAGONDRAN": "Verel-Pragondran",
            "SAINT FRANÇOIS LONGCHAMP (SAINT FRANCOIS LONGCHAMP)": "Saint François Longchamp",
            "SAINT JEOIRE PIEURE": "Saint-Jeoire-Prieuré",
            "SAINT JULIEN MONTDENIS": "Saint-Julien-Mont-Denis",
            "SAINT MARTIN SUR CHAMBRE": "Saint-Martin-sur-la-Chambre",
            "SAINT PAUL": "Saint-Paul-sur-Yenne",
            "SAINT PIERRE DE GENOBROZ": "Saint-Pierre-de-Genebroz",
            "SAINT PIERRE D’ENTREMONT (Savoie)": "Saint-Pierre-d'Entremont",
            "SAINT RÉMY DE MAURIENNE VILLAREMBERT": "Saint-Rémy-de-Maurienne",
            "SAINT-ALBAN-DEMONTBEL": "Saint-Alban-de-Montbel",
            "SAINT-GENIX-SUR-GUIERS": "Saint-Genix-les-Villages",
            "SAINT-PAUL": "Saint-Paul-sur-Yenne",
            "SAINTE FOY EN TARENTAISE": "Sainte-Foy-Tarentaise",
            "SALINS LES THERMES": "Salins-Fontaine",
            "ST OURS ENTRELACS": "Saint-Ours",
            "ST-COLOMBAN-DESVILLARDS": "Saint-Colomban-des-Villards",
            "ST-JULIEN-MONTDENIS": "Saint-Julien-Mont-Denis",
            "ST-PIERRE-DEBELLEVILLE": "Saint-Pierre-de-Belleville",
            "TROUET": "Meyrieux-Trouet",
            "VAL D’ARC (AIGUEBELLE, RANDENS)": "Val-d'Arc",
            "VAL GELON LA ROCHETTE": "Valgelon-La Rochette",
            "VALMÉNIER": "Valmeinier",
            "VEREL": "Verel-Pragondran",
            "VERRENS": "Verrens-Arvey",
            "VILLARD DORON": "Villard-sur-Doron",
            "le Haut de MACHE": "Chambéry",
        },
        # Sector of each CMP: the ANAP structures of the sector, else the sector of
        # most (85 %) of its communes (39 Avenue de Mérande in Bassens, the CHS
        # itself). "(adultes)"/"(enfants)": a CMP both searches give.
        "cmps": {
            "C.M.P. de Yenne": "73G02",
            "CMP \"Jean Bergès\"": "73I01",
            "CMP \"Mélanie Klein\"": "73I01",
            "CMP 122 Rue de la Prairie, VOGLANS": "73G02",
            "CMP 139 Rue du Nantet, BOURG SAINT MAURICE": "73G06",
            "CMP 140 Rue Paul BERT, CHAMBERY": "73G01",
            "CMP 1425 Boulevard Lepic, AIX-LES-BAINS": "73G02",
            "CMP 1425, boulevard LEPIC, Aix les Bains (adultes)": "73G02",
            "CMP 1425, boulevard LEPIC, Aix les Bains (enfants)": "73I02",
            "CMP 183 Rue de Champagne, Chambéry": "73G01",
            "CMP 2 Rue Léontine VIBERT, ALBERTVILLE": "73G05",
            "CMP 39 Avenue de Mérande, Bassens": "73G03",
            "CMP 50 Rue Sainte Barbe, MODANE": "73G04",
            "CMP 94 Rue Antoine Borrel, MONTMELIAN": "73G03",
            "CMP Adolescents Albertville": "73I03",
            "CMP Bourg Saint Maurice": "73I03",
            "CMP CATTP LE GALIEN": "73I03",
            "CMP Centre Hospitalier, SAINT JEAN DE MAURIENNE": "73G04",
            "CMP Chambéry": "73I01",
            "CMP Immeuble « Maison GUICHON », COGNIN": "73I02",
            "CMP La Rochette": "73I01",
            "CMP Maison \"Les Vignes\", PONT DE BEAUVOISIN": "73G01",
            "CMP Montmélian": "73I01",
            "CMP Moutiers": "73I03",
            "CMP Résidence Les Acacias, AIGUEBELLE": "73G04",
            "CMP Villa Berger, MOUTIERS": "73G06",
            "CMP Yenne": "73I02",
            "CMP de la Rochette (adultes)": "73G03",
            "CMP de la Rochette (enfants)": "73I01",
            "CMP enfants Albertville": "73I03",
        },
    },
    "epsytera-communes": {
        "name": "recherche « Trouver mon lieu de soin » du CPN et du CH Ravenel (Epsytera)",
        "title": "epsytera",
        # WordPress modified date of both search pages (2026-01-01).
        "edition": "janvier 2026",
        # One search page per hospital: the link opens the site of both.
        "url": "https://epsytera.fr/",
        "link": "https://epsytera.fr/",
        "at": "commune {} de la recherche",
        "sha256": "8e6c487587273de0d5b4be3682fb49b9c20e5c035927f9d697b97950fccd726b",
        "file": commune_tool_file("epsytera"),
        "depts": ["54", "88"],
        # The CHU of Nancy, the CH of Briey and of Épinal share the departments.
        "partial": True,
        "renames": {"SAINT DIE": "Saint-Dié-des-Vosges"},
        # Sector of each CMP: the one whose ANAP structures include it, else that
        # of its communes (antennas, CMPs of la Madeleine and Maxéville). The
        # antenna of Bayon is listed with Lunéville (22 communes, 54G03) or Toul
        # (11, 54G06): None. The CMP for adolescents of Nancy serves only the city.
        # The adult CMP of Charmes and of Épinal take the sector of their ANAP
        # structures, though some of their communes are of another (12 of 47 and
        # 11 of 56).
        "cmps": {
            "CMP pour adolescents Nancy": None,
            "CMP – antenne de Bayon": None,
            "CMP – CATTG Riolles Pont-à-Mousson": "54G02",
            "CMP – CATTG – AFT Pompey": "54G02",
            "CMP adultes de Lunéville": "54G03",
            "CMP Jacquard adultes": "54G04",
            "CMP – CATTG des Prés adultes": "54G05",
            "CMP – CATTG de Toul et Equipe Mobile d’Intervention Psychiatrie Précarité (EMIPP)": "54G06",
            "La maison Antigone – CMP, CATTG et équipe de réhabilitation": "54G07",
            "La passerelle – CMP, CATTG et équipe de réhabilitation de Neuves-Maisons": "54G07",
            "CMP enfants et adolescents Essey-lès-Nancy": "54I01",
            "CMP enfants et adolescents Pont-à-Mousson": "54I01",
            "CMP enfants et adolescents Vandoeuvre-les-Nancy": "54I01",
            "CMP et hôpital de jour enfants adolescents Lunéville": "54I02",
            "CMP – CATTG enfants et adolescents Saint-Nicolas-de-Port": "54I02",
            "CMP – CATTG – Hôpital de jour enfants et adolescents La Madeleine Nancy": "54I02",
            "CMP – antenne de Blamont": "54I02",
            "CMP enfants et adolescents Neuves-Maisons": "54I04",
            "CMP enfants et adolescents Plateau de Haye Nancy": "54I04",
            "CMP – CATTG – Hôpital de jour enfants et adolescents de Toul": "54I04",
            "CMP – antenne de Champigneulles": "54I04",
            "CMP – antenne de Pompey": "54I04",
            "CMP – antenne de Vézelise": "54I04",
            "CMP, hôpital de jour et unité de soins des interactions précoces (USIP) de Maxéville": "54I04",
            "Antenne Centre Médico-Psychologique (CMP) Darney": "88G01",
            "Antenne Centre Médico-Psychologique (CMP) Neufchâteau": "88G01",
            "Antenne Centre Médico-Psychologique (CMP) Vittel": "88G01",
            "Antenne Centre Médico Psychologique (CMP) Gérardmer": "88G02",
            "Centre Médico-Psychologique (CMP) Remiremont": "88G02",
            "Antenne Centre Médico-Psychologique (CMP) CE.SA.ME à Bruyères": "88G03",
            "Antenne Centre Médico-Psychologique (CMP) Charmes": "88G03",
            "Antenne Centre Médico-Psychologique HORIZONS (CMP) Rambervillers": "88G03",
            "Centre Médico-Psychologique (CMP) La Source Mirecourt": "88G03",
            "Antenne Centre Médico-Psychologique Xertigny": "88G04",
            "Centre Médico-Psychologique (CMP) Epinal": "88G04",
            "Centre Médico-Psychologique Adolescent Epinal": "88I01",
            "Centre Médico-Psychologique (CMP) et le Centre Médico-Psychologique pour Personnes Âgées (CMPPA) Saint-Dié-des-Vosges": "88G05",
            "Antenne Centre Médico-Psychologique (CMP) Enfants et Adolescents Charmes": "88I01",
            "Antenne Centre Médico-Psychologique pour Enfants et Adolescents (CMP) Mirecourt": "88I01",
            "Centre Médico-Psychologique (CMP) Enfant Epinal": "88I01",
            "Centre Médico-Psychologique (CMP) Enfants et Adolescents Neufchâteau": "88I01",
            "Centre Médico-Psychologique (CMP) Enfants et Adolescents Rambervillers": "88I01",
            "Centre Médico-Psychologique (CMP) Enfants et Adolescents Vittel": "88I01",
            "Antenne Centre Médico-Psychologique Enfants et adolescents (CMP) Gérardmer": "88I02",
            "Centre Médico-Psychologique (CMP) Enfants et Adolescents Remiremont": "88I02",
            "Centre Médico-Psychologique (CMP) Enfants et Adolescents Saint-Dié-des-Vosges": "88I02",
        },
    },
    "ahsm-communes": {
        "name": "recherche « Où consulter ? » de l'Association Hospitalière Sainte-Marie",
        "title": "CH Sainte-Marie (AHSM)",
        # Modified date of the page.
        "edition": "décembre 2025",
        "url": "https://www.chsmrodez.ahsm.fr/ou-consulter/",
        # The answers come from an AJAX form: no link to a commune's answer.
        "link": "https://www.chsmrodez.ahsm.fr/ou-consulter/",
        "at": "commune n° {} de la recherche",
        "sha256": "41e38952ddf43380a0b168f8cf56f3c0494e5421184cf705dd9950611a346bdf",
        "file": commune_tool_file("ahsm"),
        # The association's hospitals: Nice and Privas serve part of the
        # Alpes-Maritimes and of the Drôme.
        "depts": ["06", "07", "12", "26", "43", "63"],
        "partial": True,
        # Spellings, merged communes (Conques-en-Rouergue, Belsentes, Argences
        # en Aubrac...), villages, ski resorts and districts (Auron, Super
        # Besse, Le Gua, Clermont-Ferrand Nord) -> commune of today; with the
        # postcode when the name is a commune of another department (Chazelles
        # 43, Saint-Hippolyte 12).
        "renames": {
            "CHAZELLES 63260": "Aubiat",
            "SAINT HIPPOLYTE 63140": "Châtel-Guyon",
            # Alpes-Maritimes
            "AURON": "Saint-Étienne-de-Tinée",
            "ROQUESTÉRON-GRASSE": "La Roque-en-Provence",
            # Ardèche
            "ANTRAIGUES SUR VOLANE": "Vallées-d'Antraigues-Asperjoc",
            "INTRES": "Saint-Julien-d'Intres",
            "NONIERES": "Belsentes",
            "SAINT GINEIS EN COIRON": "Saint-Gineys-en-Coiron",
            "SAINT LAURENT LES BAINS": "Saint-Laurent-les-Bains-Laval-d'Aurelle",
            # Aveyron
            "AMPIAC": "Druelle Balsac",
            "AUBRAC": "Saint-Chély-d'Aubrac",
            "BANHARS": "Campouriez",
            "CEIGNAC": "Calmont",
            "COMBES": "Aubin",
            "CONQUES": "Conques-en-Rouergue",
            "CRANSAC": "Cransac-les-Thermes",
            "DRUELLE": "Druelle Balsac",
            "ENGUIALES": "Le Fel",
            "GAGES": "Montrozier",
            "GELLE": "Causse-et-Diège",
            "LA BASTIDE L’EVEQUE": "Le Bas Ségala",
            # Lieux-dits of Quins and of Cabanès, both 12G03.
            "LA MOTHE": "Quins",
            "LA PRIMAUBE": "Luc-la-Primaube",
            "LAISSAC": "Laissac-Sévérac l'Église",
            "LE GUA": "Aubin",
            "LUC": "Luc-la-Primaube",
            "NUCES": "Valady",
            "PALMAS": "Palmas d'Aveyron",
            "PONS": "Saint-Hippolyte",
            "SAINT CYPRIEN SUR DOURDOU": "Conques-en-Rouergue",
            "SAINT GENIEZ D'OLT": "Saint Geniez d'Olt et d'Aubrac",
            "SAINT GERVAIS": "Saint-Symphorien-de-Thénières",
            "SAINT SYMPHORIEN DE THENIERE": "Saint-Symphorien-de-Thénières",
            "SAINTE GENEVIEVE SUR ARGENCE": "Argences en Aubrac",
            "VORS": "Baraqueville",
            # Haute-Loire
            "ARVANT": "Bournoncle-Saint-Pierre",
            "ESPLANTAS": "Esplantas-Vazeilles",
            "JAVAUGES": "Javaugues",
            "LA SAUVETAT": "Landos",
            "MAZEYRAT AUROUZE": "Mazerat-Aurouze",
            "REILHAC": "Mazeyrat-d'Allier",
            "SAINT CHRISTOPHE SUR DOLAISON": "Saint-Christophe-sur-Dolaizon",
            "SAINT ELBE": "Mazeyrat-d'Allier",
            "SAINT FERREOL D AURORE": "Saint-Ferréol-d'Auroure",
            "SAINT JULIEN MOLHEASABATE": "Saint-Julien-Molhesabate",
            "SAINT MARGUERITE": "Sainte-Marguerite",
            "SAINT PRIVAS D ALLIER": "Saint-Privat-d'Allier",
            "SAINTE MARIE DES CHAZES": "Siaugues-Sainte-Marie",
            "SANT VENERAND": "Saint-Vénérand",
            "VOREY SUR ARZON": "Vorey",
            # Puy-de-Dôme
            "AUZAT SUR ALLIER": "Auzat-la-Combelle",
            "CHARBONNIERES LES VARENNE": "Charbonnières-les-Varennes",
            "CHARBONNIERES LES VIEILLE": "Charbonnières-les-Vieilles",
            "CHATELGUYON": "Châtel-Guyon",
            "CHIDRAC": "Les Deux-Rives",
            "CLERMONT-FERRAND CENTRE": "Clermont-Ferrand",
            "CLERMONT-FERRAND NORD": "Clermont-Ferrand",
            "CLERMONT-FERRAND SUD": "Clermont-Ferrand",
            "CONDAT EN COMBRAILLES": "Condat-en-Combraille",
            "EGLISENEUVE D ENTRAIGUE": "Égliseneuve-d'Entraigues",
            "FLAT": "Aulhat-Flat",
            "JOSERAND": "Jozerand",
            "LA COMBELLE": "Auzat-la-Combelle",
            "LA MAYRAND": "Roche-Charles-la-Mayrand",
            "LA MOUTADE": "Chambaron sur Morge",
            "LE CHEIX": "Le Cheix-sur-Morge",
            "MONTAIGUT": "Montaigut-en-Combraille",
            "MONTJOIE": "Youx",
            "NONETTE": "Nonette-Orsonnette",
            "OPME": "Romagnat",
            "PAUGNAT": "Charbonnières-les-Varennes",
            "SAINT ANASTAISE": "Besse-et-Saint-Anastaise",
            "SAINT AVIT": "Saint-Avit-d'Auvergne",
            "SAINT QUENTIN SUR SAUXILLANG": "Saint-Quentin-sur-Sauxillanges",
            "SAULZET LE CHAUD": "Romagnat",
            "SUPER BESSE": "Besse-et-Saint-Anastaise",
            "VERNET LA VARENNE": "Le Vernet-Chaméane",
            "VILLOSANGES": "Villossanges",
        },
        # The CMP of the ANAP sector at its address. None: a CMP whose communes
        # are of several sectors (Bellagio: 06G08 and 06G10; Lamastre: 07G01 and
        # 07G02; Le Rembrandt and Les Carmes, two sectors in ANAP), the
        # Montélimar CMPs (none of the association in ANAP) and the
        # department-wide services of the Puy-de-Dôme (addictology, PASS,
        # CRIAVS...), listed for every commune: its adult answers are left out.
        "cmps": {
            # Alpes-Maritimes
            "Centre médico-psychologique Bellagio": None,
            "Centre médico-psychologique Cagnes-sur-Mer": "06G06",
            "Centre médico-psychologique Le Rembrandt": None,
            "Centre médico-psychologique Notre-Dame": "06G09",
            "Centre médico-psychologique Saint-Michel": "06G13",
            # Ardèche and Drôme
            "Centre médico-psychologique Adultes Bourg-Saint-Andéol": "07G05",
            "Centre médico-psychologique Montélimar": None,
            "Centre médico-psychologique de Lamastre": None,
            "Centre médico-psychologique de Largentière": "07G05",
            "Centre médico-psychologique de Privas": "07G03",
            "Centre médico-psychologique du Cheylard": "07G03",
            "Centre médico-psychologique d’Annonay": "07G01",
            "Centre médico-psychologique d’Aubenas": "07G04",
            "Centre médico-psychologique Infanto-Juvénile de Bourg-Saint-Andéol": "07I02",
            "Centre médico-psychologique Infanto-Juvénile de La Voulte": "07I01",
            "Centre médico-psychologique Infanto-Juvénile de Lamastre": "07I01",
            "Centre médico-psychologique Infanto-Juvénile de Montélimar": None,
            "Centre médico-psychologique Infanto-Juvénile de Privas": "07I02",
            "Centre médico-psychologique Infanto-Juvénile du Cheylard": "07I01",
            "Centre médico-psychologique Infanto-Juvénile d’Annonay": "07I01",
            "Centre médico-psychologique Infanto-Juvénile d’Aubenas": "07I02",
            "Centre médico-psychologique Infanto-Juvénile de Pierrelatte": "26I03",
            # Aveyron
            "Centre médico-psychologique Capdenac": "12G04",
            "Centre médico-psychologique Decazeville": "12G04",
            "Centre médico-psychologique Espalion": "12G02",
            "Centre médico-psychologique Naucelle": "12G03",
            "Centre médico-psychologique Rodez": "12G01",
            "Centre médico-psychologique Réquista": "12G03",
            "Centre médico-psychologique Saint-Geniez-d’Olt": "12G02",
            "Centre médico-psychologique Villefranche-de-Rouergue": "12G03",
            # Haute-Loire: the adult CMPs answer for communes of several
            # ANAP sectors (Brioude 85 of 43G04, 28 of 43G03, 13 others;
            # Monistrol 37 of 43G01, 10 others).
            "Centre médico-psychologique de Brioude": None,
            "Centre médico-psychologique de Monistrol-sur-Loire": None,
            "Centre médico-psychologique « Les Carmes » Adultes": None,
            "Centre médico-psychologique Enfants et Adolescents de Brioude": "43I01",
            "Centre médico-psychologique Enfants et Adolescents de Monistrol-sur-Loire": "43I01",
            "Centre médico-psychologique Enfants et Adolescents « Les Chenilles »": "43I01",
            # Puy-de-Dôme
            "Centre médico-psychologique Addictologie": None,
            "Centre médico-psychologique Addictologie – Equipe Liaison": None,
            "Centre médico-psychologique CRIAVS 63": None,
            "Centre médico-psychologique Clermont-Ferrand Centre": None,
            "Centre médico-psychologique Clermont-Ferrand Nord": None,
            "Centre médico-psychologique Clermont-Ferrand Sud": None,
            "Centre médico-psychologique Consultations Intersectorielles": None,
            "Centre médico-psychologique Consultations spécialisées": None,
            "Centre médico-psychologique Croix de Neyrat": None,
            "Centre médico-psychologique ETP & Aide au logement": None,
            "Centre médico-psychologique Equipe Intervention Précoce": None,
            "Centre médico-psychologique Equipe Mobile de Précarité": None,
            "Centre médico-psychologique Issoire Sud": "63G06",
            "Centre médico-psychologique PASS": None,
            "Centre médico-psychologique PFrAICS – Plateforme Référentiel Auteur Infraction à Caractère Sexuel": None,
            "Centre médico-psychologique Riom Nord": "63G05",
            "Centre médico-psychologique Réhabilitation": None,
            "Centre médico-psychologique SSAD Centre": None,
            "Centre médico-psychologique SSAD Clermont-Ferrand Nord": None,
            "Centre médico-psychologique SSAD Clermont-Ferrand Sud": None,
            "Centre médico-psychologique SSAD Issoire Sud": None,
            "Centre médico-psychologique SSAD Riom Nord": None,
            "Centre médico-psychologique SSAD Réhabilitation": None,
            "Centre médico-psychologique SSAD Youx nord": None,
            "Centre médico-psychologique Unité Sanitaire CS Pénitentiaires": None,
            "Centre médico-psychologique Youx Nord": "63G03",
            "Centre médico-psychologique « Rétablis Toit »": None,
            "Centre médico-psychologique Clermont-Ferrand – Pédo Psy": None,
            "Centre médico-psychologique Riom – Pédo Psy": "63I02",
            "Centre médico-psychologique SSAD – Pédo Psy": "63I02",
            "Centre médico-psychologique St Eloy – Pédo Psy": "63I02",
        },
    },
    "epsm72-communes": {
        "name": "recherche « Où consulter ? » de l'EPSM de la Sarthe",
        "title": "EPSM de la Sarthe",
        # Modified date of the page (wp-json).
        "edition": "mars 2026",
        "url": "https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/",
        # A GET form, but the link opens the search.
        "link": "https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/",
        "at": "commune n° {} de la recherche",
        "sha256": "f44c84f5284773989304162484a67d15c45fee8d1737429ca213429b6e6026ad",
        "file": commune_tool_file("epsm72"),
        "depts": ["72"],
        "partial": False,
        # Former communes of the tool -> commune nouvelle of today.
        "renames": {
            "BAZOUGES-CRE": "Bazouges Cré sur Loir",
            "LAIGNE-EN-BELIN": "Laigné-Saint-Gervais",
            "NEUVY-EN-CHAMPAGNE": "Bernay-Neuvy-en-Champagne",
            "TUFFE-VAL-DE-CHERONNE": "Tuffé Val de la Chéronne",
            "VOLNAY": "Val-de-la-Hune",
        },
        # Sector of each CMP: the ANAP sector whose structures include it. The
        # search answers every CMP of the EPSM's own sectors, numbered as the
        # map's but drawn differently (its sector 4, James Pradier and La
        # Flèche, answers communes the map gives 72G05 and 72G06 too), and it
        # has no sector 2: Conlie and Fresnay, the CMPs of 72G02, answer with
        # its sectors 3 and 5. Its two children's sectors (Nord, Sud) gather
        # the map's three: they answer CMPs of two sectors each.
        "cmps": {
            # Adults.
            "CMP Oyon +de 18 ans . Sect.1 . Le Mans": "72G01",
            "CMP +de 16 ans . Saint Calais": "72G01",
            "CMP +de 16 ans . Conlie": "72G02",
            "CMP +de 16 ans . Fresnay sur Sarthe": "72G02",
            "CMP Hélène Chaigneau +de 18 ans . Sect.3 . Le Mans": "72G03",
            "CMP +de 16 ans . Mamers": "72G03",
            "CMP James Pradier +de 18 ans . Le Mans": "72G04",
            "CMP +de 16 ans . La Flèche": "72G04",
            "CMP Frantz Fanon +de 18 ans . Allonnes": "72G05",
            "CMP +de 16 ans . Sablé sur Sarthe": "72G05",
            "CMP Oyon +de 18 ans . Sect.6 . Le Mans": "72G06",
            "CMP +de 16 ans . Montval sur Loir": "72G06",
            # The map lists the Hélène Chaigneau CMP under 72G03, but this one
            # is the tool's sector 7, whose other CMPs are those of 72G07.
            "CMP Hélène Chaigneau +de 18 ans . Sect.7 . Le Mans": "72G07",
            "CMP +de 16 ans . La Ferté Bernard": "72G07",
            "CMP +de 16 ans . Marolles les Braults": "72G07",
            # Children.
            "CMP/CATTG -de 16 ans . La Flèche": "72I01",
            "CMP/CATTG -de 16 ans . Sablé sur Sarthe": "72I01",
            "CMP/CATTG -de 16 ans . Montval sur Loir": "72I02",
            "CMP/CATTG -de 16 ans . La Ferté Bernard": "72I02",
            "CMP -de 16 ans . Mamers": "72I03",
            "CMP/CATTG -de 16 ans . Beaumont sur Sarthe": "72I03",
            "CMP/CATTG -de 16 ans . Sillé le Guillaume": "72I03",
            # The Le Mans CMPs of each children's sector, named by no ANAP
            # structure: Winnicott answers with the Sud (72I01 mostly), Joan
            # Miró with the Nord (72I03 mostly), each split between two sectors.
            "CMP DW Winnicott -de 12 ans . Le Mans": None,
            "CMP Joan Miró -de 12 ans . Le Mans": None,
        },
    },
    "aube-communes": {
        "name": "recherche « Votre structure de soins » de l'EPSM de l'Aube",
        "title": "EPSM de l'Aube",
        # The page shows no date: the month of the download.
        "edition": "consultée en décembre 2026",
        "url": "https://www.epsm-aube.fr/patients-famille/psychiatrie-pour-adulte/soins-ambulatoires/votre-structure-de-soins/",
        "link": "https://www.epsm-aube.fr/patients-famille/psychiatrie-pour-adulte/soins-ambulatoires/votre-structure-de-soins/",
        "at": "commune INSEE {} de la recherche",
        "sha256": "1376969eeeac008df9c122f1f52fa0cfc09a62951267f4af543e4e9dd922132d",
        "file": commune_tool_file("aube"),
        "depts": ["10"],
        # The EPSM serves the whole department; Troyes (split by street) is not
        # in the table.
        "partial": False,
        "renames": {},
        # Sector of each CMP: the ANAP structures of the sector at its address,
        # else the sector of its communes.
        "cmps": {
            "Centre Médico Psychologique Est Bar sur Aube": "10G01",
            "Centre Médico Psychologique Est Brienne le Château": "10G01",
            # Not an ANAP structure: all its communes of a known sector are 10G01.
            "Centre Médico Psychologique Est Bar sur Seine": "10G01",
            "Centre Médico Psychologique Adulte Nord": "10G02",
            "Centre Médico Psychologique Ouest Adulte": "10G03",
            "Centre Médico Psychologique Sud": "10G04",
            # Brienne-la-Vieille, 183 of its 193 communes of a known sector.
            'CMP/CATTG "La maison des mots"': "10I01",
            'CMP/CATTG/HDJ "Prémices"': "10I02",
            # 90 avenue Pasteur, Troyes, 66 of its 77 communes.
            'CMP/CATTG Pasteur Enfant - Troyes': "10I12",
            # Bar-sur-Seine only, with no sector in ANAP: nothing tells.
            'CMP/CATTG "Préludes"': None,
        },
    },
    "marne-communes": {
        "name": "recherche « L'EPSM vous accompagne » de l'EPSM de la Marne",
        "title": "EPSM de la Marne",
        # The page shows no date: the month of the download.
        "edition": "consultée en décembre 2026",
        "url": "https://www.epsm-marne.fr/letablissement-public-sante-mentale-la-marne-vous-accompagne",
        "link": "https://www.epsm-marne.fr/letablissement-public-sante-mentale-la-marne-vous-accompagne",
        "at": "commune INSEE {} de la recherche",
        "sha256": "e51555368b50fa9334e409b76e7819b507fe22de5969b53449b830138c523ea6",
        "file": commune_tool_file("marne"),
        "depts": ["51"],
        # The EPSM serves the whole department; Reims (split by street for the
        # adults) is in the table for the children only.
        "partial": False,
        "renames": {},
        # Sector of each adult structure: its e-mail (g03, G04, G09, g10), its
        # service (Reims 5, Reims 6, Chalonnais ZCH) or the ANAP sectors of
        # its communes. Of each child structure: the EPSM's child page
        # « Lieux de consultation » (pdf_sources
        # "epsm-marne-lieux-consultation-enfants"), and for the CHU de Reims
        # its only child sector.
        "cmps": {
            "Centre Médico-Psychologique (CMP) Bayen": "51G01+51G02",
            "Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) Foch": "51G03",
            "Centre de jour Antonin Artaud": "51G04",
            "Le Centre Camille Claudel - Fismes": "51G04",
            "Centre Médico-Psychologique (CMP) et Centre d’Accueil Thérapeutique à Temps Partiel (CATTP) Lucien Bonnafé": "51G05",
            "Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) Vincent Van Gogh": "51G06",
            # Service 51ZVI / ZSE (Vitry and Sézanne), no sector of its own.
            "Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) - Vitry-le-François": "51G08+51G09",
            "Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) - Sézanne": "51G09",
            "Centre Médico-Psychologique (CMP) Maupassant": "51G10",
            "Centre Médico Psychologique pour Enfants et Adolescent(e)s (CMPE) - Epernay": "51I01",
            "Centre Médico-Psychologique pour Enfants et Adolescent(e)s (CMPE) - Sézanne": "51I01",
            "Centre Médico Psychologique pour Enfants (CMPE) - Châlons-en-Champagne": "51I02",
            'Centre Médico-Psychologique (CMP) et Centre d’Activités Thérapeutiques et Temps de Groupe (CATTG) Adolescents "CAP’ADO" (Espace Dolto)': "51I02",
            "Centre Médico Psychologique pour Enfants et Adolescent(e)s (CMPE) - Vitry-le-François": "51I02",
            "Service de psychiatrie de l'enfant et de l'adolescent(e) Reims": "51I03",
        },
    },
    "chu-montpellier-mpea": {
        "name": "recherche de secteur de la MPEA du CHU de Montpellier",
        "title": "CHU de Montpellier, MPEA",
        # The page prints no date and sends no Last-Modified; its arrays are
        # byte-identical in the Wayback Machine since 27/03/2023. A live tool
        # without a date is cited with its consultation month.
        "edition": "consultée en décembre 2026",
        "url": "https://www.chu-montpellier.fr/fr/mpea-217",
        # A script of the page: the link opens the search.
        "link": "https://www.chu-montpellier.fr/fr/mpea-217",
        # "{}" is the commune label of the search, stored as the check's page.
        "at": "commune {} de la recherche",
        "sha256": "d3e4bd39880d201e74b548b7231669a02c380b65f2bd8ea2e00fc74143ba9fa4",
        "file": commune_tool_file("montpellier"),
        "depts": ["34", "30"],
        # The child sectors of the CHU, Béziers, Sète (CH du Bassin de Thau) and
        # Le Vigan (Mas Cavaillac) in the Hérault, and only the Gard communes of
        # Le Vigan's block; Montpellier, split by quarter, is left out.
        "partial": True,
        # "Name (article)" labels, misspellings, villages and former communes ->
        # commune of today (Carnon is a village of Mauguio, La Peyrade of
        # Frontignan, Boirargues of Lattes; Saint-Christol and Vérargues form
        # Entre-Vignes, Dio-et-Valquières is part of Lunas-les-Châteaux).
        "renames": {
            "AIRES (LES)": "Les Aires",
            "BOISSIERE (LA)": "La Boissière",
            "BOSC (LE)": "Le Bosc",
            "BOUSQUET D`ORB (LE)": "Le Bousquet-d'Orb",
            "CARNON": "Mauguio",
            "CAUNETTE (LA)": "La Caunette",
            "CAYLAR (LE)": "Le Caylar",
            "CROS (LE)": "Le Cros",
            "DIO ET VALQUIERES": "Lunas-les-Châteaux",
            "FRONTIGNAN LA PEYRADE": "Frontignan",
            "GALLARGUES": "Galargues",
            "LA PEYRADE": "Frontignan",
            "LA VACQUERIE": "La Vacquerie-et-Saint-Martin-de-Castries",
            "LATTES BOIRARGUES": "Lattes",
            "LE BOUSQUET DORB": "Le Bousquet-d'Orb",
            "LIVINIERE (LA)": "La Livinière",
            "LUNAS": "Lunas-les-Châteaux",
            "MATELLES (LES)": "Les Matelles",
            "NEFLIES": "Neffiès",
            "NISSAN LES ENSERUNE": "Nissan-lez-Enserune",
            "PLANS (LES)": "Les Plans",
            "POUGET (LE)": "Le Pouget",
            "POUJOL SUR ORB (LE)": "Le Poujol-sur-Orb",
            "PRADAL (LE)": "Le Pradal",
            "PUECH (LE)": "Le Puech",
            "RIVES (LES)": "Les Rives",
            "SAINT CHRISTOL": "Entre-Vignes",
            "SAINT HYPPOLITE DU FORT": "Saint-Hippolyte-du-Fort",
            "SAINT SATURNIN": "Saint-Saturnin-de-Lucian",
            "TRIADOU (LE)": "Le Triadou",
            "VACQUERIE ET ST MARTIN DE CASTRIES (LA)": "La Vacquerie-et-Saint-Martin-de-Castries",
            "VERARGUES": "Entre-Vignes",
        },
        # Sector of each block of the page (the cmp column keeps its id), the
        # sector of all its communes. The two "secteur1" blocks are MPEA 1
        # (Saint Eloi / Lunel), "secteur2mtp" (MPEA 2, Peyre Plantade) and the
        # CMPEA of Gignac share 34I02, the three "secteur3" ones are the CMPEA of
        # Sète, Frontignan and Mèze. "secteur4beziers" reads "CH Bassin de Thau"
        # but its phones are those of Béziers. Two communes of the Gignac block
        # disagree with the map: Fos (34I04) and Saint-Bauzille-de-Putois (30I02).
        "cmps": {
            "secteur1mtp": "34I01",
            "secteur1mtplunel": "34I01",
            "secteur2mtp": "34I02",
            "secteur3sete": "34I03",
            "secteur3setefrontignan": "34I03",
            "secteur3setemeze": "34I03",
            "secteur4beziers": "34I04",
            "secteurgignac": "34I02",
            "secteurlevigan": "30I02",
        },
    },
    "epsm-quimper-communes": {
        "name": "recherche de CMP de l'EPSM Finistère Sud",
        "title": "EPSM Finistère Sud (Quimper)",
        # WordPress date of the two CSV files of the search (13/04/2026), also
        # in their names.
        "edition": "avril 2026",
        "url": "https://www.epsm-quimper.fr/",
        # A search block of the home page, without a link per commune.
        "link": "https://www.epsm-quimper.fr/",
        # "{}" is the commune label of the search, stored as the check's page.
        "at": "commune {} de la recherche",
        "sha256": "79c46c0c4a1ae4e1d4bb465ef3011a4b72aee232b4577826ec00f165dbb80d82",
        "file": commune_tool_file("epsm-quimper"),
        "depts": ["29"],
        # The south of the Finistère only; Brest, Morlaix, Landerneau and
        # Quimperlé's adult sector are other hospitals'. Quimper, split by
        # street, is left out.
        "partial": True,
        # Former communes merged into their neighbour.
        "renames": {"Rosporden- Kernevel": "Rosporden", "Treffiagat Léchiagat": "Treffiagat"},
        # Sector of each CMP: the one whose ANAP structures include it, else that
        # of its communes. CMP Hippodrome is a structure of 29G08 and 29G09 (the
        # EPSM's "G89"): None. CMP Antonin Artaud is a 29G10 structure, though
        # it also serves Guengat and Plogonnec (29G09 in the map). The child ties follow the leaflet of the child pole:
        # CMPI Quimper 1 (whose ANAP structure "CMPI Quimper" is the 29I45 of
        # Quimper city alone) and Quimper 2 serve 29I04 communes, Quimper 3
        # 29I05 ones but Plomelin and Tourch (29I04 in the map). CMPI Châteaulin
        # also serves Saint-Ségal (29I01 in the map).
        "cmps": {
            "CMP Antonin Artaud": "29G10",
            "CMP Briec": "29G08",
            "CMP Douarnenez": "29G09",
            "CMP Hippodrome": None,
            "CMP Kerarthur": "29G10",
            "CMP Lidaps": "29G11",
            "CMP Roger Gentis": "29G11",
            "CMPI AUDIERNE": "29I04",
            "CMPI Chateaulin": "29I04",
            "CMPI Concarneau": "29I05",
            "CMPI DOUARNENEZ": "29I04",
            "CMPI QUIMPERLE": "29I05",
            "CMPI Quimper 1": "29I04",
            "CMPI Quimper 2": "29I04",
            "CMPI Quimper 3": "29I05",
            "CMPI SCAER": "29I05",
        },
    },
    "epsylan-communes": {
        "name": "recherche « Où consulter » de l'EPSYLAN",
        "title": "EPSYLAN",
        # dateModified of the page (JSON-LD, also its page-sitemap lastmod).
        "edition": "mars 2026",
        "url": "https://www.ch-epsylan.fr/ou-consulter/",
        # "{}" is the commune slug of the search, stored as the check's page.
        "link": "https://www.ch-epsylan.fr/ou-consulter/?ville={}",
        "at": "commune « {} » de la recherche",
        "sha256": "fee3b018ca81c60f4961dcd7fd0f25f8574176c0df8c05ca2a59db422c32dd42",
        "file": commune_tool_file("epsylan"),
        "depts": ["44"],
        "partial": True,
        "renames": {
            "Chaumes-en-Retz-Arthon-en-Retz": "Chaumes-en-Retz",
            "Chaumes-en-Retz-Chéméré": "Chaumes-en-Retz",
            "Divatte-sur-Loire-Barbechat": "Divatte-sur-Loire",
            "Divatte-sur-Loire-La-Chapelle-Basse-Mer": "Divatte-sur-Loire",
            "Saint-Aignan-de-Grandlieu": "Saint-Aignan-Grandlieu",
        },
        # The page names one CMP per commune and age. The other hospitals
        # (CHU, Daumézon, Saint-Nazaire) are named for both ages: their adult
        # communes span several sectors, so only Daumézon's and
        # Saint-Nazaire's children are checked; the Héric, Nort-sur-Erdre and
        # Savenay adult CMPs straddle sectors too.
        "cmps": {
            "CH Georges Daumézon, Bouguenais": {"a": None, "c": "44I03"},
            "CH de Saint Nazaire - Site d’Heinlex, Saint-Nazaire": {"a": None, "c": "44I04"},
            "CHU de Nantes – Hôpital Saint Jacques, Nantes": None,
            "CHI Redon-Carentoir, Redon": "35G11",
            "Centre Médico-Psychologique (CMP) pour adolescents (13 - 17 ans), Nantes": "44I05",
            "Centre Médico-Psychologique (CMP) pour enfants (0 - 5 ans), Nantes": "44I05",
            "Centre Médico-Psychologique (CMP) pour enfants et adolescents (6 - 12 ans), Nantes": "44I05",
            "Centre Médico-Psychologique (CMP) pour enfants et adolescents, Blain": "44I05",
            "Centre Médico-Psychologique (CMP) pour enfants et adolescents, Châteaubriant": "44I05",
            "Centre Médico-Psychologique (CMP) pour adultes, Châteaubriant": "44G12",
            "Centre médico-psychologique (CMP) pour adultes, Ancenis - Saint-Géréon": "44G13",
            "Centre médico-psychologique (CMP) pour adultes, Héric": None,
            "Centre médico-psychologique (CMP) pour adultes, Nort-sur-Erdre": None,
            "Centre médico-psychologique (CMP) pour adultes, Pontchâteau": "44G14",
            "Centre médico-psychologique (CMP) pour adultes, Savenay": None,
        },
    },
    "ars-naq-adultes": {
        "name": "sectorisation communale psychiatrique adulte de l'ARS Nouvelle-Aquitaine",
        "title": "ARS Nouvelle-Aquitaine (AtlaSanté)",
        # Catalogue record dates (2024-08-06 to 2024-08-20), « COG au 1er
        # janvier 2024 ».
        "edition": "août 2024",
        "url": "https://catalogue.atlasante.fr/api/data/3556668a-11cf-4c6b-9cf0-7b51c66ec7e9?srs=EPSG:4326",
        "link": "https://catalogue.atlasante.fr/geonetwork/srv/api/records/3556668a-11cf-4c6b-9cf0-7b51c66ec7e9",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "0d5357b420922100e84dea4f15ed238ce949fde33ce4e0bf2810f44ff92647fa",
        "file": commune_tool_file("ars-naq-adultes"),
        "depts": ["16", "17", "19", "23", "24", "33", "40", "47", "64", "79", "86", "87"],
        "partial": False,
        "renames": {"Saint-Philippe-d'Aiguille": "Saint-Philippe-d'Aiguilhe"},
        "coded": True,
        "layer": {"insee": "c_insee_com", "name": "c_nom", "code": "t1_code_psy_gen"},
        "age": "a",
        # The layer gives La Candelie's adult communes 47G02 to 47G04 only,
        # ANAP 47G01 to 47G05 (a reorganisation): hospital level.
        "cmps": {c: "47G01+47G02+47G03+47G04+47G05" for c in ["47G01", "47G02", "47G03", "47G04", "47G05"]},
    },
    "ars-naq-ij": {
        "name": "sectorisation communale psychiatrique infanto-juvénile de l'ARS Nouvelle-Aquitaine",
        "title": "ARS Nouvelle-Aquitaine (AtlaSanté)",
        # Catalogue record dates (2024-08-06 to 2024-08-20), « COG au 1er
        # janvier 2024 ».
        "edition": "août 2024",
        "url": "https://catalogue.atlasante.fr/api/data/374a0158-875b-43f9-9033-1a878386c14c?srs=EPSG:4326",
        "link": "https://catalogue.atlasante.fr/geonetwork/srv/api/records/374a0158-875b-43f9-9033-1a878386c14c",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "35d180b1dbef70c5bf185bd554e5f0addfcadf43de1272615992dc71db8b3dbb",
        "file": commune_tool_file("ars-naq-ij"),
        "depts": ["16", "17", "19", "23", "24", "33", "40", "47", "64", "79", "86", "87"],
        "partial": False,
        "renames": {"Saint-Philippe-d'Aiguille": "Saint-Philippe-d'Aiguilhe"},
        "coded": True,
        "layer": {"insee": "c_insee_com", "name": "c_nom", "code": "t1_code_psy_infanto"},
        "age": "c",
        # La Candelie's children are 47I01 where ANAP has 47I02, and ARS
        # « 86I03 » merges 86I01 and 86I02: hospital level. Bordeaux, which
        # ANAP splits between four sectors, is « 33I08 », a code of no sector.
        "cmps": {"47I01": "47I01+47I02", "47I02": "47I01+47I02", "86I03": "86I01+86I02", "33I08": None},
    },
    "ars-occitanie-adultes": {
        "name": "sectorisation psychiatrique adulte par IRIS de l'ARS Occitanie",
        "title": "ARS Occitanie (ArcGIS)",
        # Last edit of the layer's data (dataLastEditDate, 2024-02-20).
        "edition": "février 2024",
        "url": "https://services6.arcgis.com/GchPt65iKnkhPRYZ/arcgis/rest/services/Sectorisation_PSY_Occitanie/FeatureServer/0/query?where=1%3D1&outFields=INSEE_COM,NOM_COM,Secteur_ad,Secteur_In&returnGeometry=false&orderByFields=FID&f=json",
        "link": "https://www.arcgis.com/home/item.html?id=f739c5ceb74b4087a3f0c43e3eb310b0",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "8121c014b2c3c967b4c49567d120ad4d3b36d2603450b1457d4adce375ef2989",
        "file": commune_tool_file("ars-occitanie-adultes"),
        "depts": ["09", "11", "12", "30", "31", "32", "34", "46", "48", "65", "66", "81", "82"],
        "partial": False,
        "renames": OCCITANIE_RENAMES,
        "coded": True,
        "layer": {"insee": "INSEE_COM", "name": "NOM_COM", "code": "Secteur_ad"},
        "age": "a",
        # The layer numbers the CH de Béziers' sectors 34G09 to 34G11 and the
        # CHS de Thuir's 66G01, 66G03 and 66G05, ANAP 34G09 to 34G14 and
        # 66G01 to 66G05 with other limits: hospital level.
        "cmps": {c: "34G09+34G10+34G11+34G12+34G14" for c in ["34G09", "34G10", "34G11"]} | {c: "66G01+66G02+66G03+66G04+66G05" for c in ["66G01", "66G03", "66G05"]},
    },
    "ars-occitanie-ij": {
        "name": "sectorisation psychiatrique infanto-juvénile par IRIS de l'ARS Occitanie",
        "title": "ARS Occitanie (ArcGIS)",
        # Last edit of the layer's data (dataLastEditDate, 2024-02-20).
        "edition": "février 2024",
        "url": "https://services6.arcgis.com/GchPt65iKnkhPRYZ/arcgis/rest/services/Sectorisation_PSY_Occitanie/FeatureServer/0/query?where=1%3D1&outFields=INSEE_COM,NOM_COM,Secteur_ad,Secteur_In&returnGeometry=false&orderByFields=FID&f=json",
        "link": "https://www.arcgis.com/home/item.html?id=f739c5ceb74b4087a3f0c43e3eb310b0",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "44aa011a974623a86439583ec057b82b77a3f667b5dffe5d26f3f49feb798b9b",
        "file": commune_tool_file("ars-occitanie-ij"),
        "depts": ["09", "11", "12", "30", "31", "32", "34", "46", "48", "65", "66", "81", "82"],
        "partial": False,
        "renames": OCCITANIE_RENAMES,
        "coded": True,
        "layer": {"insee": "INSEE_COM", "name": "NOM_COM", "code": "Secteur_In"},
        "age": "c",
        # The layer swaps the numbers of the single child sectors of the CHU
        # de Nîmes and the CHS du Mas Careiron (30I01, 30I03), and of the CH
        # de Béziers and the Hôpitaux du Bassin de Thau (34I03, 34I04): mapped
        # by hospital, as a hospital-level check.
        "cmps": {"30I01": "30I03+", "30I03": "30I01+", "34I03": "34I04+", "34I04": "34I03+"},
    },
    "ars-idf-adultes": {
        "name": "sectorisation psychiatrique adulte de l'ARS Île-de-France",
        "title": "ARS Île-de-France (Santégraphie)",
        # « Source : ARS-IDF 2024 » (abstract of the layers in the WFS
        # GetCapabilities and attribution of the viewer).
        "edition": "2024",
        "url": "https://santegraphie.fr/geoserver/ars/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=ars:es_secteurspsy_adulte&outputFormat=application/json&srsName=EPSG:4326",
        "link": "https://santegraphie.fr/mviewer/?config=apps/sectorisations_psy.xml",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "9d6f466ed44579a1f6ae544dd02b25feba8bd3c44815472742fc7caa0b35de23",
        "file": commune_tool_file("ars-idf-adultes"),
        "depts": ["75", "77", "78", "91", "92", "93", "94", "95"],
        "partial": False,
        "renames": {},
        "coded": True,
        "layer": {"code": "SCT_ADULTE", "polygons": True},
        "age": "a",
        # « 93G10-A » is 93G10. No Paris code (« 75G01-02 », the paired sectors
        # of data.jsonl) reaches the file: Paris is one commune, split between
        # all of them.
        "cmps": {"93G10-A": "93G10"},
    },
    "ars-idf-ij": {
        "name": "sectorisation psychiatrique infanto-juvénile de l'ARS Île-de-France",
        "title": "ARS Île-de-France (Santégraphie)",
        # « Source : ARS-IDF 2024 » (abstract of the layers in the WFS
        # GetCapabilities and attribution of the viewer).
        "edition": "2024",
        "url": "https://santegraphie.fr/geoserver/ars/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=ars:es_secteurspsy_enfant&outputFormat=application/json&srsName=EPSG:4326",
        "link": "https://santegraphie.fr/mviewer/?config=apps/sectorisations_psy.xml",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "b425eb41febc408bc939b79da95ca6ce3b336d10e68c2f4e5ba556554989d9e1",
        "file": commune_tool_file("ars-idf-ij"),
        "depts": ["75", "77", "78", "91", "92", "93", "94", "95"],
        "partial": False,
        "renames": {},
        "coded": True,
        "layer": {"code": "SCT_ENF", "polygons": True},
        "age": "c",
        # The layer's codes are those of the guides.
        "cmps": {},
    },
    "ars-aura-adultes": {
        "name": "secteurs psychiatriques adultes de l'ARS Auvergne-Rhône-Alpes",
        "title": "ARS Auvergne-Rhône-Alpes (AtlaSanté)",
        # Date of the catalogue record (2026-01-06).
        "edition": "janvier 2026",
        "url": "https://datacarto.atlasante.fr/wfs/f26c73b6-2ed2-4fc3-9053-07fc8c66e0d9?service=WFS&version=1.0.0&request=GetFeature&typeName=ars_r84_psy_sect_adulte_z&outputFormat=application/json",
        "link": "https://catalogue.atlasante.fr/geonetwork/srv/46e76d17-b299-4b1f-90c3-94e8a32cc582",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "c6e05f763ced9f46442a725d0729fa50b9cd1d01f38af66238ef400c2311e205",
        "file": commune_tool_file("ars-aura-adultes"),
        "depts": ["01", "03", "07", "15", "26", "38", "42", "43", "63", "69", "73", "74"],
        # The zones "cmps" drops (None) leave hundreds of communes unchecked:
        # no warning for each.
        "partial": True,
        "renames": {},
        "coded": True,
        "layer": {"code": "psya", "polygons": True, "by_dept": True},
        "age": "a",
        # One zone per hospital territory, coded by department: all the
        # hospital's sectors there (hospital level). None for a department
        # where the hospital holds no sector (the AHSM de Privas and the CH
        # Drôme Vivarais exchange communes across the Ardèche and the Drôme;
        # « 42G06 » in the Loire is the CHU de Saint-Étienne's). « HTE SAVOIE
        # EPSM » joins the EPSM de La Roche-sur-Foron (74G04 to 74G06) and
        # the Hôpitaux du Léman (74G07).
        "cmps": AURA_DROPPED | {
            "AIN (01)": "01G01+01G02+01G03+01G04+01G05+01G06",
            "ALLIER AINAY (03)": "03G07+",
            "ALLIER MONTLUCON (03)": "03G05+03G06",
            "ALLIER MOULINS (03)": "03G01+03G02",
            "ALLIER VICHY (03)": "03G03+03G04",
            "ARDECHE-DROME PRIVAS (07)": "07G01+07G02+07G03+07G04+07G05",
            "CANTAL AURILLAC (15)": "15G01+15G02",
            "CANTAL STFLOUR (15)": "15G03+",
            "DROME-VIVARAIS (26)": "26G01+26G02+26G03+26G04+26G05+26G06",
            "HTE LOIRE (43)": "43G01+43G02+43G03+43G04",
            "HTE SAVOIE ANNECY (74)": "74G01+74G02+74G03",
            "HTE SAVOIE EPSM (74)": "74G04+74G05+74G06+74G07",
            "ISERE CHAI (38)": "38G01+38G02+38G03+38G04+38G05+38G06+38G07+38G08+38G09+38G10",
            "ISERE ESMPI (38)": "38G11+38G12+38G13+38G14+38G15",
            "LOIRE FOREZ (42)": "42G03+42G04",
            "LOIRE ROANNE (42)": "42G01+42G02",
            "LOIRE ST ETIENNE (42)": "42G05+42G06+42G07+42G08+42G10+42G11",
            "PUY DOME AMBERT (63)": "63G02+",
            "PUY DOME CHS (63)": "63G03+63G04+63G05+63G06+63G07",
            "PUY DOME CHU (63)": "63G08+63G09",
            "PUY DOME THIERS (63)": "63G01+",
            "RHONE STCYR (69)": "69G20+69G21+69G22+69G23+69G24",
            "RHONE STJEANDIEU (69)": "69G13+69G14+69G15+69G16+69G17+69G18+69G19",
            "RHONE VINATIER (69)": "69G01+69G02+69G03+69G04+69G05+69G06+69G07+69G08+69G09+69G10+69G12",
            "SAVOIE (73)": "73G01+73G02+73G03+73G04+73G05+73G06",
        },
    },
    "ars-aura-ij": {
        "name": "secteurs psychiatriques infanto-juvéniles de l'ARS Auvergne-Rhône-Alpes",
        "title": "ARS Auvergne-Rhône-Alpes (AtlaSanté)",
        # Date of the catalogue record (2026-02-17).
        "edition": "février 2026",
        "url": "https://datacarto.atlasante.fr/wfs/1aaacc26-80fe-4f49-a57d-ca520e4b8290?service=WFS&version=1.0.0&request=GetFeature&typeName=ars_r84_psy_sect_ij_z&outputFormat=application/json",
        "link": "https://catalogue.atlasante.fr/geonetwork/srv/749375c3-fde9-4d27-bbe6-bf26dbab8ef4",
        # "{}" is the commune's INSEE code, stored as the check's page.
        "at": "commune {} de la couche",
        "sha256": "510c67d3ef2aa5846a6f319ba9f2e94fd38e0ca34d9788403f73f59e6609d91b",
        "file": commune_tool_file("ars-aura-ij"),
        "depts": ["01", "03", "07", "15", "26", "38", "42", "43", "63", "69", "73", "74"],
        # The zones "cmps" drops (None) leave hundreds of communes unchecked:
        # no warning for each.
        "partial": True,
        "renames": {},
        "coded": True,
        "layer": {"code": "psy_secteu", "polygons": True, "by_dept": True},
        "age": "c",
        # As for the adults (« HTE SAVOIE EPSM »: EPSM de La Roche-sur-Foron
        # 74I02 and 74I04, CH de Thonon 74I03; the Allier's 03I02 and 03I03
        # as swapped by anap_parser.SECTOR_SWAPS). Dropped: « ISERE ESMPI »,
        # which copies the adult territory (117 of its 192 communes are the
        # CHAI's 38I04 to 38I06 for the map, 75 the ESMPI's 38I07), and the
        # CHU de Clermont-Ferrand and « THIERS-AMBERT » zones, the map giving
        # 63I01 to the CHU, the CH de Thiers and the CH d'Ambert alike.
        "cmps": AURA_DROPPED | {
            "AIN (01)": "01I01+",
            "ALLIER MONTLUCON (03)": "03I03+",
            "ALLIER MOULINS (03)": "03I01+",
            "ALLIER VICHY (03)": "03I02+",
            "ARDECHE-DROME PRIVAS (07)": "07I01+07I02",
            "CANTAL AURILLAC (15)": "15I01+",
            "DROME-VIVARAIS (26)": "26I01+26I02+26I03",
            "HTE LOIRE (43)": "43I01+",
            "HTE SAVOIE ANNECY (74)": "74I01+",
            "HTE SAVOIE EPSM (74)": "74I02+74I03+74I04",
            "ISERE CHAI (38)": "38I01+38I02+38I03+38I04+38I05+38I06",
            "LOIRE FOREZ (42)": "42I02+",
            "LOIRE ROANNE (42)": "42I01+",
            "LOIRE ST ETIENNE (42)": "42I03+42I04",
            "PUY DOME CHS (63)": "63I02+",
            "RHONE STCYR (69)": "69I06+69I10",
            "RHONE STJEANDIEU (69)": "69I07+69I08+69I09",
            "RHONE VINATIER (69)": "69I01+69I02+69I03+69I04+69I05",
            "SAVOIE (73)": "73I01+73I02+73I03",
            "ISERE ESMPI (38)": None,
            "PUY DOME CHU (63)": None,
            "PUY DOME THIERS-AMBERT (63)": None,
        },
    },
    "f2rsm-communes": {
        "name": "« L'annuaire des CMP » de la F2RSM Psy",
        "title": "F2RSM Psy Hauts-de-France",
        # The page shows no date and sends no Last-Modified, the sitemap no
        # lastmod: the month of the download.
        "edition": "consultée en décembre 2026",
        "url": "https://www.f2rsmpsy.fr/annuaire-des-CMP",
        # A POST form: the link opens the search.
        "link": "https://www.f2rsmpsy.fr/annuaire-des-CMP",
        "at": "commune INSEE {} de la recherche",
        "sha256": "f947fc1778e040ad0539ca893c2b2cfb37b4ca61a6220b7cd0f215be15fac25f",
        "file": commune_tool_file("f2rsm"),
        "depts": ["02", "59", "60", "62", "80"],
        # The regional federation lists the CMPs of every public hospital of the
        # five departments, but fetch_f2rsm_communes.py leaves out the sectors
        # last validated before December 2016.
        "partial": True,
        # The table's "cmp" is the sector code itself.
        "coded": True,
        "renames": {
            # Communes merged or renamed since F2RSM listed them, by INSEE code.
            "Aix (59004)": "Aix-en-Pévèle",
            "Anizy-le-Château (02018)": "Anizy-le-Grand",
            "Anserville (60018)": "Bornel",
            "Artonges (02026)": "Dhuys et Morin-en-Brie",
            "Bachivillers (60038)": "Montchevreuil",
            "Barisis (02049)": "Barisis-aux-Bois",
            "Barly-Ponthieu (80055)": "Barly",
            "Baulne-en-Brie (02053)": "Vallées en Champagne",
            "Bazoches-sur-Vesles (02054)": "Bazoches-et-Saint-Thibaut",
            "Berzy-le-Sec (02077)": "Bernoy-le-Château",
            "Boissy-le-Bois (60080)": "La Corne-en-Vexin",
            "Boutavent (60096)": "Formerie",
            "Braisnes (60099)": "Braisnes-sur-Aronde",
            "Bussus-Bussuel (80155)": "Bussus-lès-Yaucourt",
            "Canteleux (62210)": "Bonnières",
            "Carnoy (80175)": "Carnoy-Mametz",
            "Cessières (02153)": "Cessières-Suzy",
            "Clarques (62226)": "Saint-Augustin",
            "Contoire (80209)": "Trois-Rivières",
            "Enguinegatte (62294)": "Enquin-lez-Guinegatte",
            "Enquin-les-Mines (62295)": "Enquin-lez-Guinegatte",
            "Faucoucourt (02301)": "Anizy-le-Grand",
            "Filain (02311)": "Pargny-et-Filain",
            "Fontenelle-en-Brie (02325)": "Dhuys et Morin-en-Brie",
            "Fosseuse (60246)": "Bornel",
            "Fresneaux-Montchevreuil (60256)": "Montchevreuil",
            "Fresnes (02333)": "Fresnes-sous-Coucy",
            "Glennes (02348)": "Les Septvallons",
            "Grécourt (80389)": "Hombleux",
            "Guignicourt (02360)": "Villeneuve-sur-Aisne",
            "Hardivillers-en-Vexin (60300)": "La Corne-en-Vexin",
            "Hargicourt (80419)": "Trois-Rivières",
            "Herbelles (62431)": "Bellinghem",
            "Hesdin (62447)": "Hesdin-la-Forêt",
            "Huby-Saint-Leu (62461)": "Hesdin-la-Forêt",
            "Hyencourt-le-Grand (80447)": "Hypercourt",
            "Inghem (62471)": "Bellinghem",
            "Izel-les-Hameaux (62477)": "Izel-lès-Hameau",
            "La Celle-sous-Montmirail (02147)": "Dhuys et Morin-en-Brie",
            "La Chapelle-Monthodon (02161)": "Vallées en Champagne",
            "La Neuville-Garnier (60455)": "Beaumont-les-Nonains",
            "La Neuville-d'Aumont (60453)": "La Drenne",
            "Lambres (62486)": "Lambres-lez-Aire",
            "Le Déluge (60196)": "La Drenne",
            "Lizy (02434)": "Anizy-le-Grand",
            "Loeuilly (80485)": "Ô-de-Selle",
            "Longueval-Barbonval (02439)": "Les Septvallons",
            "Mametz (80505)": "Carnoy-Mametz",
            "Marchais-en-Brie (02458)": "Dhuys et Morin-en-Brie",
            "Marchélepot (80509)": "Marchélepot-Misery",
            "Marconne (62549)": "Hesdin-la-Forêt",
            "Menneville (02475)": "Villeneuve-sur-Aisne",
            "Merval (02479)": "Les Septvallons",
            "Misery (80551)": "Marchélepot-Misery",
            "Montherlant (60417)": "Saint-Crépin-Ibouvillers",
            "Montreuil (62588)": "Montreuil-sur-Mer",
            "Muncq-Nieurlet30 (62598)": "Muncq-Nieurlet",
            "Méricourt-sur-Somme (80532)": "Étinehem-Méricourt",
            "Neuville-lès-Loeuilly (80594)": "Ô-de-Selle",
            "Noyant-et-Aconin (02564)": "Bernoy-le-Château",
            "Ognon (60475)": "Villers-Saint-Frambourg-Ognon",
            "Omiécourt (80608)": "Hypercourt",
            "Pargny-Filain (02589)": "Pargny-et-Filain",
            "Perles (02597)": "Les Septvallons",
            "Pertain (80621)": "Hypercourt",
            "Pierrepont-sur-Avre (80625)": "Trois-Rivières",
            "Pronville (62671)": "Pronville-en-Artois",
            "Rebecques (62691)": "Saint-Augustin",
            "Ressons-l'Abbaye (60532)": "La Drenne",
            "Révillon (02646)": "Les Septvallons",
            "Saint-Agnan (02669)": "Vallées en Champagne",
            "Saint-Martin-au-Laërt (62757)": "Saint-Martin-lez-Tatinghem",
            "Saint-Pol-sur-Mer (59540)": "Dunkerque",
            "Saint-Thibaut (02695)": "Bazoches-et-Saint-Thibaut",
            "Sainte-Austreberthe (62743)": "Hesdin-la-Forêt",
            "Suzy (02733)": "Cessières-Suzy",
            "Tatinghem (62807)": "Saint-Martin-lez-Tatinghem",
            "Templeuve (59586)": "Templeuve-en-Pévèle",
            "Tilloy-lès-Conty (80761)": "Ô-de-Selle",
            "Troussures (60649)": "Auneuil",
            "Vauxcéré (02771)": "Les Septvallons",
            "Vers-sur-Selles (80791)": "Vers-sur-Selle",
            "Villers-Saint-Frambourg (60682)": "Villers-Saint-Frambourg-Ognon",
            "Villers-en-Prayères (02811)": "Les Septvallons",
            "Villers-sur-Trie (60690)": "Trie-Château",
            "Villotran (60694)": "Les Hauts-Talican",
            "Yaucourt-Bussus (80830)": "Bussus-lès-Yaucourt",
            "Énencourt-le-Sec (60209)": "La Corne-en-Vexin",
            "Étinehem (80295)": "Étinehem-Méricourt",
            # In the Marne since 2017.
            "Gernicourt (02344)": None,
        },
        "cmps": {
            # The F2RSM swaps the Boulonnais adult sectors: its 62G03 communes
            # (Alincthun, Wimille...) are 62G04 for the ARS (novembre 2023) and
            # ANAP, its 62G04 ones (Baincthun, Desvres...) 62G03.
            "62G03": "62G04",
            "62G04": "62G03",
            # One code for the EPSM de la Somme's three adult sectors around
            # Amiens: its 80G01 communes are exactly ANAP's 80G01, 80G02 and 80G08.
            "80G01": "80G01+80G02+80G08",
        },
    },
}


def spell_names(names: list[str]) -> str:
    """The communes of a grouped issue: the first SHOWN names, then "et N
    autres"; a single leftover name is spelled out rather than "et 1 autres":
    "A, B et C"."""
    if len(names) <= SHOWN + 1:
        return " et ".join(filter(None, [", ".join(names[:-1]), names[-1]]))
    return ", ".join(names[:SHOWN]) + f" et {len(names) - SHOWN} autres"


@dataclass
class CheckRow:
    """
    One row of data/commune-checks.csv: the communes a document lists for a
    sector on one of its pages.

    Attributes
    ----------
    source : str
        PDF_SOURCES key, e.g. "epsm56-pole-saint-ave".
    page : int
        Physical page of the PDF (1-based), 0 for a web page.
    code : str
        Sector code as the document gives it, e.g. "56G04", or the sectors
        of a hospital joined by HOSPITAL_SEP, "34G09+34G10".
    communes : list[str]
        Names as printed, e.g. ["Elven", "Saint-Avé"]. A name the
        department no longer has (a former commune, a misprint) is followed
        by the commune it stands for: "Theix=Theix-Noyalo". A single item
        "<phrase>=*" (WHOLE_DEPT) stands for every commune of the code's
        department, the phrase of the page saying so: "sur tout le
        département du Cantal=*". Items "!<name>" after it leave out the
        communes of an exception the phrase states ("!Ansouis"). A commune
        of another department than the code's is prefixed with its own
        (DEPT_SEP): "56:Allaire" for 35G11, "56:Elvin=Elven".
    """

    source: str
    page: int
    code: str
    communes: list[str]


def read_check_rows(path: Path = COMMUNE_CHECKS_FILE) -> list[CheckRow]:
    """
    The rows of data/commune-checks.csv (columns source, page, code and
    communes, the names separated by "; ", page 0 for a web page).
    """
    with path.open(encoding="utf-8", newline="") as f:
        return [CheckRow(r["source"], int(r["page"]), r["code"], r["communes"].split("; ")) for r in csv.DictReader(f)]


def place(d: str, name: str) -> tuple[str, str]:
    """
    The department and name of a commune item of a row whose code is of
    department `d`, another department prefixing it (DEPT_SEP).

    >>> place("35", "Redon"), place("35", "56:Allaire")
    (('35', 'Redon'), ('56', 'Allaire'))
    """
    dept, sep, rest = name.partition(DEPT_SEP)
    return (dept, rest) if sep else (d, name)


def transcribed_docs(rows: list[CheckRow], entries: list[dict]) -> dict[str, dict[str, dict[str, list[tuple[str, int]]]]]:
    """
    The rows of each document, as the `doc` of cross_check.

    A name is looked up among the communes of the sector's department
    (commune_finder), "<phrase>=*" stands for all of them but the "!<name>"
    items.

    Examples
    --------
    >>> entries = [{"insee": "56206", "name": "Saint-Avé", "d": "56", "alias": []},
    ...            {"insee": "56053", "name": "Elven", "d": "56", "alias": []}]
    >>> transcribed_docs([CheckRow("k", 3, "56G04", ["St Avé", "Elvin=Elven"]),
    ...                   CheckRow("k", 4, "56I02", ["Elven"])], entries)
    {'k': {'56206': {'a': [('56G04', 3)]}, '56053': {'a': [('56G04', 3)], 'c': [('56I02', 4)]}}}
    >>> transcribed_docs([CheckRow("k", 0, "56I01", ["tout le Morbihan=*"])], entries)
    {'k': {'56206': {'c': [('56I01', 0)]}, '56053': {'c': [('56I01', 0)]}}}
    >>> transcribed_docs([CheckRow("k", 0, "56I01", ["tout le Morbihan sauf Elven=*", "!Elven"])], entries)
    {'k': {'56206': {'c': [('56I01', 0)]}}}
    >>> transcribed_docs([CheckRow("k", 5, "56G01+56G02", ["Elven"])], entries)
    {'k': {'56053': {'a': [('56G01+56G02', 5)]}}}
    >>> transcribed_docs([CheckRow("k", 6, "35G11+", ["56:Elvin=Elven"])], entries)
    {'k': {'56053': {'a': [('35G11+', 6)]}}}

    Parameters
    ----------
    rows : list[CheckRow]
        read_check_rows.
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries).

    Returns
    -------
    dict[str, dict[str, dict[str, list[tuple[str, int]]]]]
        PDF_SOURCES key -> INSEE -> kind -> [(sector code, page)].

    Raises
    ------
    ValueError
        A name matching no commune, or several, of the department, a whole
        department item next to other names, an excluded name outside a
        whole department row, or hospital sectors of
        different departments or kinds.
    """
    find = commune_finder(entries)
    by_dept: dict[str, list[str]] = {}
    for e in entries:
        by_dept.setdefault(e["d"], []).append(e["insee"])
    out: dict[str, dict[str, dict[str, list[tuple[str, int]]]]] = {}
    for r in rows:
        sectors = code_sectors(r.code)
        kind = "a" if sectors[0][-3] == "G" else "c"
        d = sector_dept(r.code)
        if len({(sector_dept(c), c[-3]) for c in sectors}) > 1:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: sectors of different departments or kinds")
        targets = [(dept, name.rpartition("=")[2]) for dept, name in (place(d, n) for n in r.communes if not n.startswith(EXCLUDED))]
        if (d, WHOLE_DEPT) in targets and len(targets) > 1:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: '=*' must be the only item of its row")
        left_out = [name[len(EXCLUDED):] for name in r.communes if name.startswith(EXCLUDED)]
        if left_out and targets != [(d, WHOLE_DEPT)]:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: '{EXCLUDED}' items only follow '=*'")
        try:
            excluded = {find(*place(d, name)) for name in left_out}
        except ValueError as e:
            raise ValueError(f"{r.source} p.{r.page} {r.code}: {e}") from None
        for dept, target in targets:
            try:
                insees = by_dept.get(d, []) if target == WHOLE_DEPT else [find(dept, target)]
            except ValueError as e:
                raise ValueError(f"{r.source} p.{r.page} {r.code}: {e}") from None
            for insee in (i for i in insees if i not in excluded):
                out.setdefault(r.source, {}).setdefault(insee, {}).setdefault(kind, []).append((r.code, r.page))
    return out


def write_tool_table(tool: dict, rows: list[dict[str, str]]) -> None:
    """
    Write the answers of a commune search tool (rows id, commune, age, cmp)
    into its file, sorted, and log the sha256 to put in its COMMUNE_TOOLS
    entry. Shared by the fetch_*_communes.py scripts.
    """
    rows = sorted(rows, key=lambda r: (r["commune"], len(r["id"]), r["id"], r["age"]))
    sha = write_table(tool["file"], rows)
    logger.info(f"wrote {tool['file']} ({len(rows)} rows): now update its COMMUNE_TOOLS edition and sha256 {sha!r}")


def commune_finder(entries: list[dict]) -> Callable[[str, str], str]:
    """
    A function giving the INSEE code of a commune name in a department, by
    its normalized name or an alias (a former commune of a commune nouvelle,
    which the documents often still print).

    Examples
    --------
    >>> find = commune_finder([{"insee": "56206", "name": "Saint-Avé", "d": "56", "alias": ["Ancien"]}])
    >>> find("56", "St Avé"), find("56", "ancien")
    ('56206', '56206')
    >>> find("29", "St Avé")
    Traceback (most recent call last):
    ValueError: 'St Avé' matches no commune in 29

    Parameters
    ----------
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries).

    Returns
    -------
    Callable[[str, str], str]
        (department, name) -> INSEE, raising ValueError for a name matching
        no commune of the department, or several.
    """
    index: dict[tuple[str, str], set[str]] = {}
    for e in entries:
        for name in [e["name"], *e.get("alias", [])]:
            index.setdefault((e["d"], normalize_name(name)), set()).add(e["insee"])

    def find(d: str, name: str) -> str:
        found = index.get((d, normalize_name(name)), set())
        if len(found) != 1:
            raise ValueError(f"{name!r} matches {sorted(found) or 'no commune'} in {d}")
        return next(iter(found))

    return find


def label_place(label: str, depts: list[str]) -> tuple[str, str]:
    """
    The department and name of a commune label of a search tool, the
    department given by its postcodes ("NANTES (44200) (44120)": a commune
    served for some postcodes, "RODEZ 12000") or, without any, the only one
    of the tool.

    >>> label_place("NANTES (44200) (44120)", ["44"]), label_place("RODEZ 12000", ["07", "12"]), label_place("BAHO", ["66"])
    (('44', 'NANTES'), ('12', 'RODEZ'), ('66', 'BAHO'))
    >>> label_place("LYON 69001", ["07", "12"])
    Traceback (most recent call last):
    ValueError: 'LYON 69001' is not of the departments ['07', '12']
    """
    m = re.search(r"(\s*\(?\d{5}\)?)+$", label)
    if m:
        found, name = {c[:2] for c in re.findall(r"\d{5}", m.group(0))}, label[: m.start()]
    else:
        found, name = set(depts) if len(depts) == 1 else set(), label
    if len(found) != 1 or not found <= set(depts):
        raise ValueError(f"{label!r} is not of the departments {depts}")
    return found.pop(), name


def age_code(code: str | dict | None, age: str) -> str | None:
    """
    The sector of a COMMUNE_TOOLS "cmps" value for an age ("a" or "c").

    >>> age_code("33G17", "a"), age_code({"a": None, "c": "44I04"}, "c"), age_code({"c": "44I04"}, "a")
    ('33G17', '44I04', None)
    """
    return code.get(age) if isinstance(code, dict) else code


def tool_doc(rows: list[dict[str, str]], entries: list[dict], tool: dict) -> dict[str, dict[str, list[tuple[str, str]]]]:
    """
    The sectors of each commune of a search tool, as the `doc` of
    cross_check.

    A commune of several ids (Bordeaux, one per postcode) gets the sectors
    of all; a CMP serving several sectors (None in "cmps", e.g. "CMP
    Libourne" for 33G16 and 33G17) leaves the age of its communes out. A
    CMP named for both ages (a hospital) maps each age through a dict.

    Examples
    --------
    >>> entries = [{"insee": "33001", "name": "Abzac", "d": "33"}, {"insee": "33063", "name": "Bordeaux", "d": "33"}]
    >>> rows = [{"id": "896", "commune": "Abzac (33230)", "age": "a", "cmp": "CMP Coutras"},
    ...         {"id": "896", "commune": "Abzac (33230)", "age": "c", "cmp": "CMPEA X / CMP Libourne"},
    ...         {"id": "2569", "commune": "Bordeaux (33000)", "age": "a", "cmp": "CMP Bordeaux centre"},
    ...         {"id": "2247", "commune": "Bordeaux (33300)", "age": "a", "cmp": "CMP Bordeaux nord"}]
    >>> cmps = {"CMP Coutras": "33G17", "CMPEA X": "33I07", "CMP Libourne": None, "CMP Bordeaux centre": "33G09", "CMP Bordeaux nord": "33G08"}
    >>> tool_doc(rows, entries, {"depts": ["33"], "cmps": cmps, "renames": {}})
    {'33001': {'a': [('33G17', '896')]}, '33063': {'a': [('33G09', '2569'), ('33G08', '2247')]}}
    >>> cmps["CMP Libourne"] = {"a": None, "c": "33I08"}
    >>> tool_doc(rows[1:2], entries, {"depts": ["33"], "cmps": cmps, "renames": {}})
    {'33001': {'c': [('33I07', '896'), ('33I08', '896')]}}

    A rename keyed by the whole label applies to that postcode only, for a
    former commune whose name is a commune elsewhere (Chazelles 63260, now
    Aubiat, besides Chazelles 43300):

    >>> entries = [{"insee": "63014", "name": "Aubiat", "d": "63"}]
    >>> rows = [{"id": "18144", "commune": "CHAZELLES 63260", "age": "c", "cmp": "CMP Riom"}]
    >>> tool_doc(rows, entries, {"depts": ["63"], "cmps": {"CMP Riom": "63I02"}, "renames": {"CHAZELLES 63260": "Aubiat"}})
    {'63014': {'c': [('63I02', '18144')]}}

    A rename to None drops a former commune that left the departments
    (Gernicourt 02344, in the Marne since 2017):

    >>> tool_doc(rows, entries, {"depts": ["63"], "cmps": {"CMP Riom": "63I02"}, "renames": {"CHAZELLES": None}})
    {}

    A "coded" tool names sectors, not CMPs: "cmps" then maps only the codes
    to merge (sectors the hospital no longer splits by commune):

    >>> entries = [{"insee": "47132", "name": "Lalandusse", "d": "47"}]
    >>> rows = [{"id": "47132", "commune": "Lalandusse (47132)", "age": "a", "cmp": "47G04"}]
    >>> tool_doc(rows, entries, {"depts": ["47"], "cmps": {}, "renames": {}, "coded": True})
    {'47132': {'a': [('47G04', '47132')]}}
    >>> tool_doc(rows, entries, {"depts": ["47"], "cmps": {"47G04": "47G01+47G04"}, "renames": {}, "coded": True})
    {'47132': {'a': [('47G01+47G04', '47132')]}}

    Parameters
    ----------
    rows : list[dict[str, str]]
        street_tables.read_table of the tool's file.
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries).
    tool : dict
        A COMMUNE_TOOLS value ("depts", "cmps", "renames": label, with or
        without its postcode, -> commune name, for labels naming no commune
        of today).

    Returns
    -------
    dict[str, dict[str, list[tuple[str, str]]]]
        INSEE -> kind -> [(sector code, commune id of the tool)].

    Raises
    ------
    ValueError
        A CMP missing from "cmps" (a new download to review) or whose sector
        is not of the row's age, or a commune label matching no commune of
        the department, or several.
    """
    find = commune_finder(entries)
    out: dict[str, dict[str, list[tuple[str, str]]]] = {}
    for r in rows:
        where = f"commune {r['id']} {r['commune']!r}"
        names = r["cmp"].split(" / ")
        cmps = {n: n for n in names} | tool["cmps"] if tool.get("coded") else tool["cmps"]
        unknown = [n for n in names if n not in cmps]
        if unknown:
            raise ValueError(f"{where}: CMP {unknown} missing from its COMMUNE_TOOLS cmps")
        codes = [age_code(cmps[n], r["age"]) for n in names]
        if None in codes:
            continue
        if any((c[2] == "G") != (r["age"] == "a") for c in codes):
            raise ValueError(f"{where}: {codes} are not of age {r['age']!r}")
        dept, label = label_place(r["commune"], tool["depts"])
        place = tool["renames"].get(r["commune"], tool["renames"].get(label, label))
        if place is None:
            continue
        insee = find(dept, place)
        out.setdefault(insee, {}).setdefault(r["age"], []).extend((c, r["id"]) for c in codes)
    return out


def arrete_doc(rows: list, renamed: dict[str, str]) -> dict[str, dict[str, list[tuple[str, int]]]]:
    """
    The sectors of each commune of the Hauts-de-France arrêté.

    Examples
    --------
    >>> from hdf_parser import ArreteRow
    >>> rows = [ArreteRow("59350", "Lille", "59G20", "EPSM", 25), ArreteRow("59350", "Lille", "59G21", "EPSM", 25),
    ...         ArreteRow("60054", "Les Hauts Talican", "60I01", "CHI", 90)]
    >>> arrete_doc(rows, {"60694": "60054"})
    {'59350': {'a': [('59G20', 25), ('59G21', 25)]}, '60054': {'c': [('60I01', 90)]}, '60694': {'c': [('60I01', 90)]}}

    Parameters
    ----------
    rows : list[hdf_parser.ArreteRow]
        hdf_parser.parse_arrete for the departments to check.
    renamed : dict[str, str]
        hdf_parser.ARRETE_INSEE: official INSEE -> the one the arrêté
        prints, whose rows count for both.

    Returns
    -------
    dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind ("a" or "c") -> [(sector code, page)].
    """
    out: dict[str, dict[str, list[tuple[str, int]]]] = {}
    for r in rows:
        kind = "a" if r.code[2] == "G" else "c"
        out.setdefault(r.insee, {}).setdefault(kind, []).append((r.code, r.page))
    for official, printed in renamed.items():
        if printed in out:
            out[official] = out[printed]
    return out


def renumber_issues(
    *, moved: list, doc: dict[str, dict[str, list[tuple[str, int]]]], keys: list[str], sectors: dict[str, dict], guides: dict[str, dict], names: dict[str, str],
    moves: dict[str, list[tuple[str, str]]],
) -> list[dict]:
    """
    One "mismatch" issue per child sector of anap_parser.RENUMBERED: the
    communes the official documents move out of the map's sector.

    Examples
    --------
    >>> from anap_parser import AnapRow
    >>> guides = {"arr": {"name": "Arrêté"}, "ann": {"name": "Annuaire"}}
    >>> [i] = renumber_issues(moved=[AnapRow("62108", "BERCK", "62G01", "62I02", "x", "y")],
    ...     doc={"62108": {"c": [("62I08", 133)]}}, keys=["arr", "ann"], sectors={"62I08": {"page": 43}}, guides=guides,
    ...     names={"62108": "Berck"}, moves={})
    >>> i["codes"], i["src"][:2], i["text"][:62]
    (['62I02', '62I08'], [['arr', 133, 'Secteur enfant'], ['ann', 43, 'Secteur enfant']], 'Pour Berck, la carte ANAP donne le secteur enfant 62I02, mais ')

    Parameters
    ----------
    moved : list[anap_parser.AnapRow]
        The rows anap_parser.renumber_rows moved, before the move.
    doc : dict[str, dict[str, list[tuple[str, int]]]]
        arrete_doc of the official document that moved them.
    keys : list[str]
        Keys in "guides" of that document, then of the one with the CMPs of
        the new sector, e.g. ["hdf-arrete", "f2rsm-cmp"].
    sectors : dict[str, dict]
        Sector entries, for the page of the new sector in the second one.
    guides : dict[str, dict]
        Sources of the data file.
    names : dict[str, str]
        INSEE -> official commune name, e.g. {"62318": "Étaples"}.
    moves : dict[str, list[tuple[str, str]]]
        anap_parser.read_moves: the rows of merged communes count for the
        current one (Huby-Saint-Leu, 62461, for Hesdin-la-Forêt, 62447).

    Returns
    -------
    list[dict]
        The issues, e.g. for 257 communes of the Pas-de-Calais coast.
    """
    by_move: dict[tuple[str, str], list] = {}
    for r in moved:
        new = RENUMBERED[r.child][0]
        by_move.setdefault((r.child, new), []).append(r)
    current = current_insee(moves)
    out = []
    for (old, new), rows in sorted(by_move.items()):
        first = rows[0]
        insee = list(dict.fromkeys(current.get(r.insee, r.insee) for r in rows))
        who = spell_names([names[i] for i in insee])
        sources = " et ".join(quoted(source_name(guides[k])) for k in keys)
        out.append(
            make_issue(
                kind="mismatch",
                d=sector_dept(new),
                insee=insee,
                codes=[old, new],
                text=(
                    f"Pour {who}, la carte ANAP donne le secteur enfant {old}, mais {sources} donnent {new}, "
                    "secteur absent de la carte : c'est celui retenu ici, avec ses CMP. "
                    "En cas de doute, appelez le CMP indiqué, il vous orientera."
                ),
                src=[
                    [keys[0], (doc.get(first.insee) or doc[insee[0]])["c"][0][1], "Secteur enfant"],
                    [keys[1], sectors[new]["page"], "Secteur enfant"],
                    ["anap", insee[0], "Carte ANAP"],
                ],
            )
        )
    return out


def reference(entry: dict) -> str | None:
    """
    Key in "guides" of the source a commune entry is checked against: the
    ANAP map, the Psycom guide of its department (parts without "g"), or
    the document of an overseas department (dom_tables.py).

    Examples
    --------
    >>> reference({"d": "62", "g": "anap", "parts": [{"a": "62G01"}]})
    'anap'
    >>> reference({"d": "78", "parts": [{"a": "78G16", "page": 103}]})
    '78'
    >>> reference({"d": "02", "parts": [{"a": "02G01", "g": "hdf-arrete"}]}) is None
    True
    >>> reference({"d": "974", "g": "ars-reunion-prs", "parts": [{"a": "99G04"}]})
    'ars-reunion-prs'

    Parameters
    ----------
    entry : dict
        Commune entry, see cross_check.

    Returns
    -------
    str | None
        "anap", the department, the overseas document, or None when a part cites another source
        (or the entry has no part): the commune is not checked.
    """
    refs = {p.get("g") or entry.get("g") or entry["d"] for p in entry["parts"]}
    own = {"anap", entry["d"], *(t.key for t in DOM_TABLES if t.dept == entry["d"])}
    return next(iter(refs)) if len(refs) == 1 and refs <= own else None


def cross_check(
    *,
    entries: list[dict],
    key: str,
    doc: dict[str, dict[str, list[tuple[str, int]]]],
    guides: dict[str, dict],
    partial: bool = False,
) -> list[dict]:
    """
    Confirm the communes a document agrees with, report the others.

    The confirmations go to the entries ("chk", see the module docstring).

    Examples
    --------
    >>> guides = {"hdf-arrete": {"title": "Arrêté", "edition": "2023"}, "anap": {"title": "Carte ANAP"}}
    >>> part = lambda a, c: {"label": "X", "part": "", "a": a, "c": c, "page": "x"}
    >>> entries = [
    ...     {"insee": "62001", "name": "Berck", "d": "62", "g": "anap", "parts": [part("62G01", "62I02")]},
    ...     {"insee": "62002", "name": "Rang", "d": "62", "g": "anap", "parts": [part("62G01", "62I02")]},
    ...     {"insee": "62003", "name": "Arras", "d": "62", "g": "anap", "parts": [part("62G02", "62I07")]}]
    >>> doc = {i: {"a": [(a, 3)], "c": [(c, 9)]} for i, a, c in
    ...        [("62001", "62G01", "62I08"), ("62002", "62G01", "62I08"), ("62003", "62G02", "62I07")]}
    >>> [i["insee"] for i in cross_check(entries=entries, key="hdf-arrete", doc=doc, guides=guides)]
    [['62001', '62002']]
    >>> [e.get("chk") for e in entries]
    [[['a', 'hdf-arrete', 3]], [['a', 'hdf-arrete', 3]], [['a', 'hdf-arrete', 3], ['c', 'hdf-arrete', 9]]]

    A hospital-level row (HOSPITAL_SEP) checks the commune weakly when the
    map's sector is one of the hospital's, and disagrees when it is none:

    >>> hosp = {"62001": {"a": [("62G01+62G03", 4)]}, "62003": {"a": [("62G01+62G03", 4)]}}
    >>> [i["text"][:113] for i in cross_check(entries=entries[::2], key="hdf-arrete", doc=hosp, guides=guides)]
    ["Pour Arras, les sources ne donnent pas le même secteur adulte : un des secteurs de l'établissement (62G01, 62G03)"]
    >>> entries[0]["chk"]
    [['a', 'hdf-arrete', 3], ['a', 'hdf-arrete', 4, 'h']]

    An overseas department has a three-digit code:

    >>> reunion = [{"insee": "97411", "name": "Saint-Denis", "d": "974", "g": "anap", "parts": [part("99G01", "99I01")]}]
    >>> cross_check(entries=reunion, key="hdf-arrete", doc={"97411": {"a": [("99G01", 67)]}}, guides=guides), reunion[0]["chk"]
    ([], [['a', 'hdf-arrete', 67]])

    Parameters
    ----------
    entries : list[dict]
        Commune entries (build_data.CommuneTable.entries); only those of the
        ANAP map or of a Psycom guide (reference), in the document's
        departments, are checked.
    key : str
        Key of the document in `guides`, e.g. "hdf-arrete".
    doc : dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind -> [(sector code, page)], e.g. arrete_doc; a code of
        several sectors joined by HOSPITAL_SEP is a hospital-level row,
        used when the kind has no sector-level one.
    guides : dict[str, dict]
        Sources of the data file, for the names in the texts.
    partial : bool
        The document lists some sectors of its departments only (a hospital
        leaflet): the communes it leaves out are not worth a warning.

    Returns
    -------
    list[dict]
        "mismatch" issues, one per (department, kind, document sectors, map
        sectors), communes in entry order.
    """
    # By the entries, not the INSEE prefix: "97411" is of the "974".
    depts = {e["d"] for e in entries if e["insee"] in doc}
    groups: dict[tuple, list[tuple[dict, int]]] = {}
    checked = confirmed = hospital_level = 0
    for e in entries:
        if e["d"] not in depts or reference(e) is None:
            continue
        rows = doc.get(e["insee"])
        if rows is None:
            if not partial:
                logger.warning(f"{key}: no row for {e['name']} ({e['insee']})")
            continue
        checked += 1
        chk = []
        for kind in KIND_LABELS:
            if not rows.get(kind):
                continue
            # The sector-level rows, else those of the hospital (one of its
            # sectors only is known): a map sector among them is a weaker
            # check, a commune split with another hospital's sector (an
            # overlap) neither.
            used = [(c, pg) for c, pg in rows[kind] if HOSPITAL_SEP not in c] or rows[kind]
            hospital = HOSPITAL_SEP in used[0][0]
            doc_codes = base_codes([c for code, _ in used for c in code_sectors(code)])
            map_codes = base_codes([p[kind] for p in e["parts"] if p[kind]])
            page = used[0][1]
            if hospital:
                agree, disagree = bool(map_codes) and map_codes <= doc_codes, bool(map_codes) and not map_codes & doc_codes
            else:
                agree, disagree = map_codes == doc_codes, not (map_codes <= doc_codes or doc_codes <= map_codes)
            if agree:
                chk.append([kind, key, page, HOSPITAL_CHECK] if hospital else [kind, key, page])
            elif disagree:
                groups.setdefault((e["d"], kind, tuple(sorted(doc_codes)), tuple(sorted(map_codes)), hospital), []).append((e, page))
        if chk:
            e.setdefault("chk", []).extend(chk)
            confirmed += sum(map(is_sector_check, chk)) == sum(1 for kind in KIND_LABELS if rows.get(kind))
            hospital_level += not all(map(is_sector_check, chk))
    logger.info(f"{key}: {confirmed} of {checked} communes confirmed, {hospital_level} at hospital level, {len(groups)} disagreements")
    out = []
    for (d, kind, doc_codes, map_codes, hospital), found in groups.items():
        who = spell_names([e["name"] for e, _ in found])
        first, page = found[0]
        ref = reference(first)
        if ref == "anap":
            ref_name, ref_src = "la carte ANAP", ["anap", first["parts"][0]["page"], "Carte ANAP"]
        else:
            part = first["parts"][0]
            ref_name = quoted(source_name(guides[ref]))
            ref_src = [ref, part["page"] if kind == "a" else part.get("pc", part["page"]), f"Secteur {KIND_LABELS[kind]}"]
        out.append(
            make_issue(
                kind="mismatch",
                d=d,
                insee=[e["insee"] for e, _ in found],
                codes=sorted({*doc_codes, *map_codes}),
                text=mismatch_text(
                    who=who,
                    label=KIND_LABELS[kind],
                    mine=set(doc_codes),
                    source=guides[key],
                    theirs=set(map_codes),
                    theirs_name=ref_name,
                    hospital=hospital,
                ),
                src=[[key, page, f"Secteur {KIND_LABELS[kind]}"], ref_src],
            )
        )
    return out


def fill_absent(*, entries: list[dict], docs: dict[str, dict[str, dict[str, list[tuple[str, int]]]]], codes: set[str]) -> list[str]:
    """
    Give the communes absent from the map and the guides (no part, no
    street) the sectors of the official documents, when they all agree.

    About forty communes have no ANAP row (data/anap-zones.csv), e.g.
    Verquigneul (62847), which the Hauts-de-France arrêté puts in 62G12
    (page 65) and 62I04 (page 142). The part cites the first document giving
    both ages ("g", like an Oise commune of the arrêté); a commune whose
    documents give one age only, or two sectors of an age, stays without
    parts.

    Examples
    --------
    >>> entries = [{"insee": "62847", "name": "Verquigneul", "d": "62", "parts": [], "streets": False},
    ...            {"insee": "62848", "name": "Verquin", "d": "62", "parts": [], "streets": False}]
    >>> docs = {"tool": {"62848": {"a": [("62G12", "7")]}},
    ...         "hdf-arrete": {"62847": {"a": [("62G12", 65)], "c": [("62I04", 142)]}, "62848": {"c": [("62I04", 142)]}}}
    >>> fill_absent(entries=entries, docs=docs, codes={"62G12", "62I04"})
    ['62847']
    >>> entries[0]["g"], entries[0]["parts"], entries[1]["parts"]
    ('hdf-arrete', [{'label': 'Verquigneul', 'part': '', 'a': '62G12', 'c': '62I04', 'page': 65, 'pc': 142}], [])

    Parameters
    ----------
    entries : list[dict]
        Commune entries, completed in place.
    docs : dict[str, dict[str, dict[str, list[tuple[str, int]]]]]
        Key of the document in "guides" -> its cross_check `doc`.
    codes : set[str]
        Sectors of the data file: a code of another one is not used.

    Returns
    -------
    list[str]
        INSEE codes of the communes given sectors.
    """
    filled = []
    for e in entries:
        if e["parts"] or e["streets"]:
            continue
        # The sectors of all the documents, hospital-level rows left out.
        found: dict[str, set[str]] = {"a": set(), "c": set()}
        for doc in docs.values():
            for kind, rows in doc.get(e["insee"], {}).items():
                found[kind] |= {code for code, _ in rows if HOSPITAL_SEP not in code}
        if any(len(found[k]) != 1 or not found[k] <= codes for k in found):
            if any(found.values()):
                logger.info(f"no sectors for {e['name']} ({e['insee']}), absent from the map: documents give {found}")
            continue
        sector = {k: next(iter(v)) for k, v in found.items()}
        # The first document giving both ages, for one source link per part.
        pages = [
            (key, {kind: [p for code, p in rows if code == sector[kind]] for kind, rows in doc[e["insee"]].items()})
            for key, doc in docs.items()
            if e["insee"] in doc
        ]
        both = [(key, by_kind) for key, by_kind in pages if by_kind.get("a") and by_kind.get("c")]
        if not both:
            logger.info(f"no sectors for {e['name']} ({e['insee']}): {sector} come from different documents")
            continue
        key, by_kind = both[0]
        e["g"] = key
        part = {"label": e["name"], "part": "", **sector, "page": by_kind["a"][0]}
        # "pc" only for two pages (an arrêté), else the app shows one link.
        e["parts"].append(part | ({"pc": by_kind["c"][0]} if by_kind["c"][0] != part["page"] else {}))
        filled.append(e["insee"])
    return filled
