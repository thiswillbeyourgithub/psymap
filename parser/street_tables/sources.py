"""
The street tables by source key (STREET_SOURCES) and their addition to the
build (add_street_table).
"""

from loguru import logger

from communes import parse_qualifier
from paths import DIJON_STREETS_FILE, GRENOBLE_STREETS_FILE, LEMANS_STREETS_FILE, LILLE_STREETS_FILE, MULHOUSE_STREETS_FILE, COLMAR_STREETS_FILE, STRASBOURG_STREETS_FILE, NANCY_STREETS_FILE, ORLEANS_STREETS_FILE, REIMS_STREETS_FILE, ROUBAIX_STREETS_FILE, ROUEN_STREETS_FILE, TARBES_STREETS_FILE, TOULOUSE_STREETS_FILE, TOURS_STREETS_FILE

from .common import street_rows, unique_rows
from .dijon import dijon_label
from .grenoble import grenoble_label
from .lemans import lemans_label
from .lille import ght_label
from .nancy import nancy_rows
from .orleans import orleans_label
from .reims import reims_label
from .rouen import rouen_rows
from .rouffach import rouffach_rows
from .tarbes import tarbes_rows
from .toulouse import toulouse_rows
from .tours import tours_rows

# Street tables, by source key (its key in the data file's "guides"). The
# hash pins the CSV like the PDFs (source_files.check_pdf): a new download is
# reviewed before use. "rows" reads the CSV rows, "cmps" maps the CMPs of
# the tool to their sectors. A street without child CMP takes the child
# sector the ANAP map pairs with its adult one if "anap_child", else none;
# "anap_child": "unique" leaves it blank when the map pairs several.
STREET_SOURCES: dict[str, dict] = {
    "chu-tours-rues": {
        "name": "outil de sectorisation psychiatrique du CHRU de Tours (rues de Tours)",
        "title": "CHRU de Tours",
        "edition": "2026-12-22",
        "url": "https://www.chu-tours.fr/sectorisation-psychiatrie/",
        # "{}" is the street id of the tool, stored as the row's page.
        "link": "https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id={}&sect_type=r&chtours_evol=sectorisation",
        "at": "voie n° {} de l'outil",
        "sha256": "3bdd0c5bcee545757a4c1a271bd9cd40e6ca9899590978febc2ca30b5f31e250",
        "file": TOURS_STREETS_FILE,
        "insee": "37261",
        "rows": tours_rows,
        "anap_child": True,
        "cmps": {
            "Psychiatrie A - CMP": "37G01",
            "Centre Médico Psychologique (CMP) - Clinique Psychiatrique Universitaire (CPU)": "37G02",
            "Centre Médico Psychologique (CMP) - Psychiatrie D": "37G03",
        },
    },
    "chgm-toulouse-rues": {
        "name": "outil « Où consulter ? » du CH Gérard Marchant (rues de Toulouse)",
        "title": "CH Gérard Marchant",
        "edition": "2026-12-22",
        "url": "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php",
        # "{}" is the name the tool searches, stored as the row's page; the
        # link shows the adult CMPs (public=37 for the child ones).
        "link": "https://www.ch-marchant.fr/web/Gerard_Marchant/117-ou-consulter-en-haute-garonne.php?search=1&commune=&rue={}&public=38",
        "at": "rue « {} » de l'outil",
        "sha256": "0f3ae698d92a43dd7ded5d796128fcd2f9276ccfad053a23fc1ed6a37d33e964",
        "file": TOULOUSE_STREETS_FILE,
        "insee": "31555",
        "rows": toulouse_rows,
        # Ids of https://www.ch-marchant.fr/centre-medico-psychologique/?id=N,
        # to the sector of the same CMP on Santé.fr (address and phone).
        "cmps": {
            "53": "31G01",  # Villa Albert
            "52": "31G02",  # Arènes, secteur 2
            "51": "31G03",  # Pont des Minimes
            "50": "31G04",  # Port Saint-Sauveur
            "49": "31G05", "60": "31G05",  # Saint-Michel
            "48": "31G06",  # Arènes, secteur 6
            "45": "31G07", "64": "31G07",  # Casselardit, CMP adultes de l'Hôpital La Grave
            "47": "31G08",  # Marengo
            "39": "31I01", "42": "31I01",  # prise en charge CHU
            # Empty page: the only child sector of the CH Gérard Marchant,
            # which the ANAP map pairs with 31G01 and 31G02 in Toulouse.
            "40": "31I02",
            "41": "31I03", "44": "31I03",  # guidance infantile ARSEAA
        },
    },
    "epsm-sarthe-le-mans-rues": {
        "name": "outil « Où consulter ? » de l'EPSM de la Sarthe (rues du Mans)",
        "title": "EPSM de la Sarthe",
        "edition": "2026-12-22",
        "url": "https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/",
        # "{}" is the street id of the tool, stored as the row's page; the
        # link shows the adult CMP (patient=23 for the child one).
        "link": "https://epsm-sarthe.fr/professionnels-et-partenaires/consultations-ambulatoires/?patient=26&ville=1&rue={}&s_favorites=1",
        "at": "voie n° {} de l'outil",
        "sha256": "67c13914a5b7b167a7a6e705f9bc4d0e48b22e9e1a6cefd814d190f31e93ad35",
        "file": LEMANS_STREETS_FILE,
        "insee": "72181",
        "rows": street_rows(lemans_label),
        # "Sect.N" is 72G0N; Pradier is 72G04 and Frantz Fanon (Allonnes)
        # 72G05 in the ARS directory. No source ties the child CMPs to
        # 72I01-72I03 (the ARS directory says "Nord" and "Sud"): blank.
        "cmps": {
            "CMP Oyon +de 18 ans . Sect.1 . Le Mans": "72G01",
            "CMP Hélène Chaigneau +de 18 ans . Sect.3 . Le Mans": "72G03",
            "CMP James Pradier +de 18 ans . Le Mans": "72G04",
            "CMP Frantz Fanon +de 18 ans . Allonnes": "72G05",
            "CMP Oyon +de 18 ans . Sect.6 . Le Mans": "72G06",
            "CMP Hélène Chaigneau +de 18 ans . Sect.7 . Le Mans": "72G07",
            "CMP DW Winnicott -de 12 ans . Le Mans": "",
            "CMP Joan Miró -de 12 ans . Le Mans": "",
        },
    },
    "epsm-loiret-orleans-rues": {
        "name": "outil « Où consulter ? » de l'EPSM du Loiret (rues d'Orléans)",
        "title": "EPSM du Loiret",
        "edition": "2026-12-22",
        "url": "https://www.epsm-loiret.fr/ou-consulter/",
        # The tool answers a POST form only: the link is the tool, the row's
        # page its street id.
        "link": "https://www.epsm-loiret.fr/ou-consulter/",
        "at": "voie n° {} de l'outil",
        "sha256": "b6b0780804c2de80b8d5c408382677c28ba7bb53113f0781e9c63a024ca99837",
        "file": ORLEANS_STREETS_FILE,
        "insee": "45234",
        "rows": street_rows(orleans_label),
        # The sector of a CMP is the ANAP one of the towns the tool sends to
        # it (e.g. Olivet: Frantz Fanon, 45G02; Ardon: La Source, 45G05, a
        # sector the ANAP map does not give Orléans). Nord-Est serves no
        # other town: 45G01, the Orléans sector left once Chanzy (45G03) and
        # Frantz Fanon (45G02) are placed, the one of Fleury, where the tool
        # sends "certaines rues" of the canton of Saint-Marc/Argonne.
        "anap_child": "unique",
        "cmps": {
            "CMP Orléans Chanzy": "45G03",
            "CMP Orléans Frantz Fanon": "45G02",
            "CMP Orléans La Source": "45G05",
            "CMP Orléans Nord-Est": "45G01",
            "CMP Fleury Pablo Picasso": "45G01",
            "CMP Saint Jean de Braye": "45G04",
            "CMP Orléans La Bascule": "45I01",
            "CMP Orléans Bourgogne": "45I02",
        },
    },
    "ght-psy-npdc-lille-rues": {
        "name": "outil « Trouver un CMP » du GHT Psychiatrie Nord - Pas-de-Calais (rues de Lille)",
        "title": "GHT Psychiatrie Nord - Pas-de-Calais",
        "edition": "2026-12-22",
        "url": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        # The tool answers a POST form only: the link is the tool, the row's
        # page its street id.
        "link": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        "at": "option n° {} de l'outil",
        "sha256": "e7cfdf60f8831a90b35577c662b1cd312b13fc20733fa94690da87934807c18c",
        "file": LILLE_STREETS_FILE,
        "insee": "59350",
        # Lomme is a town of the tool, without streets: its ANAP part (59G20,
        # 59I04) is the tool's "CMP de l'Hippodrome" (59G20) and "CMP 59I04 Lomme".
        "keep_parts": ("ancienne commune Lomme",),
        # Hellemmes, a town of the tool without streets, is absent from the
        # ANAP map: its part comes from the tool (its town options).
        "town_parts": {"Hellemmes": {"part": "commune associée Hellemmes", "a": "59G21", "c": "59I06", "page": "7663", "pc": "247"}},
        "rows": street_rows(ght_label),
        # The child CMP of the 59G23 streets answers an error (HTTP 500):
        # the ANAP map pairs 59G23 with 59I05.
        "anap_child": True,
        "cmps": {"CMP et CATTP 59G22": "59G22", "CMP 59G23": "59G23", "CMP et CATTP 59G24 Franco Basaglia": "59G24", "CMP 59I04 Lomme": "59I04"},
    },
    "ght-psy-npdc-roubaix-rues": {
        "name": "outil « Trouver un CMP » du GHT Psychiatrie Nord - Pas-de-Calais (rues de Roubaix)",
        "title": "GHT Psychiatrie Nord - Pas-de-Calais",
        "edition": "2026-12-22",
        "url": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        "link": "https://www.ghtpsy-npdc.fr/trouver-cmp",
        "at": "option n° {} de l'outil",
        "sha256": "5b5235bf8b102baa4419a2a4d15b2f5b73c8d20b13ddab9beb32466c313a8138",
        "file": ROUBAIX_STREETS_FILE,
        "insee": "59512",
        "rows": street_rows(ght_label),
        # The child CMP of 132 streets (of all three adult sectors) answers an
        # error (HTTP 500): left blank, since the ANAP pairs 59G13 with 59I13
        # while the tool gives 59I07 to most 59G13 streets.
        # "CMP et CATTP Philippe Paumelle" is 59G12 (its page in the tool:
        # "Secteur 59G12", mail 59g12-cmp@epsm-al.fr).
        "cmps": {"CMP et CATTP Philippe Paumelle": "59G12", "CMP 59G13 Camille Claudel": "59G13", "CMP 59G14 Erasme": "59G14", "CMP 59I07 Roubaix-Centre": "59I07"},
    },
    "ch-lannemezan-tarbes-rues": {
        "name": "recherche par rue des Hôpitaux de Lannemezan (rues de Tarbes)",
        "title": "Hôpitaux de Lannemezan",
        "edition": "2026-12-22",
        "url": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/secteur-de-rattachement/",
        "link": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/secteur-de-rattachement/",
        "at": "rue « {} » de la recherche",
        "sha256": "d70de88c6c4f1f6f1023eb05c3158ace233e0b8dbd72b62145e2d721a6e74eaf",
        "file": TARBES_STREETS_FILE,
        "insee": "65440",
        "rows": tarbes_rows,
        # The search names the pole; the ANAP map pairs both with 65I01.
        "anap_child": True,
        # Pole A1 (Tarbes Nord, Bagnères), whose CMP Camille Claudel has the
        # code 65G01 on Santé.fr, and pole A2 (Tarbes Sud, Lourdes), 65G02 by
        # its antennas. The ANAP map also gives 65G03 in Tarbes, a sector the
        # search never names.
        "cmps": {"Secteur de Tarbes Nord - Bagnères": "65G01", "Secteur de Tarbes Sud - Lourdes": "65G02"},
    },
    "ch-rouffach-mulhouse-rues": {
        "name": "recherche par rue du CH de Rouffach (rues de Mulhouse)",
        "title": "CH de Rouffach",
        # The page's WordPress "modified" date.
        "edition": "2024-05-31",
        "url": "https://www.ch-rouffach.fr/mulhouse/",
        # "{}" is the page of the service the street goes to, stored as the row's page.
        "link": "https://www.ch-rouffach.fr/{}",
        "at": "page {} du CH",
        "sha256": "638eda449eb3d37b522187eb2d882fc34235370279d03f82b47e927c8efe8f1f",
        "file": MULHOUSE_STREETS_FILE,
        "insee": "68224",
        "rows": rouffach_rows,
        "anap_child": True,
        # Each service page names its adult and child sectors (child 68I02
        # or 68I03, as the ANAP map pairs them).
        "cmps": {"CH-MULHOUSE-6": "68G06", "CH-MULHOUSE-7": "68G07", "CH-ROUFFACH-8": "68G08", "CH-ROUFFACH-09": "68G09"},
    },
    "ch-rouffach-strasbourg-rues": {
        "name": "recherche par rue du CH de Rouffach (rues de Strasbourg)",
        "title": "CH de Rouffach",
        "edition": "2024-05-31",
        "url": "https://www.ch-rouffach.fr/strasbourg/",
        # "{}" is the page of the service the street goes to, stored as the
        # row's page. The hus-9 page is a 404 on the CH site.
        "link": "https://www.ch-rouffach.fr/{}",
        "at": "page {} du CH",
        "sha256": "92f0333667a18e36bb4d7a0885d9ddb71d237e22bed07f1923df112b93b0f776",
        "file": STRASBOURG_STREETS_FILE,
        "insee": "67482",
        # The ANAP map pairs 67G04 with both 67I01 and 67I03 in Strasbourg, so
        # its streets get no child sector, the others get 67I03.
        "anap_child": "unique",
        "rows": rouffach_rows,
        # epsan-brumath-4 and -8 redirect to the pages "EPSAN-BRUMATH - G-04"
        # and "G-08", ch-erstein-g-10 is "CH-ERSTEIN - G-10". HUS-9 has no page:
        # HUS (Hopitaux universitaires de Strasbourg) holds a single adult
        # sector in the ANAP map, 67G09, found only in Strasbourg.
        "cmps": {"EPSAN-BRUMATH-4": "67G04", "EPSAN-BRUMATH-8": "67G08", "HUS-9": "67G09", "CH-ERSTEIN-G-10": "67G10"},
    },
    "ch-rouffach-colmar-rues": {
        "name": "recherche par rue du CH de Rouffach (rues de Colmar)",
        "title": "CH de Rouffach",
        "edition": "2024-05-31",
        "url": "https://www.ch-rouffach.fr/colmar/",
        "link": "https://www.ch-rouffach.fr/{}",
        "at": "page {} du CH",
        "sha256": "ebe4f0a8607198b298d13222652de22a532e00e6a4bb68160dc4f1b22fdbb75e",
        "file": COLMAR_STREETS_FILE,
        "insee": "68066",
        "rows": rouffach_rows,
        "anap_child": True,
        # Each service page names its adult sector ("secteur G01 de
        # psychiatrie générale adulte") and the child intersector I01. Three
        # streets go to the services "I-I" and "-", left out with a warning.
        "cmps": {"CH-ROUFFACH-1": "68G01", "CH-ROUFFACH-2": "68G02", "CH-ROUFFACH-3": "68G03"},
    },
    "epsm-marne-reims-rues": {
        "name": "liste alphabétique des voies de Reims de l'EPSM de la Marne (sectorisation psychiatrique)",
        "title": "EPSM de la Marne",
        "edition": "juin 2013",
        # Offline since 2024: the Wayback copy. Its cantons of Reims match
        # the current pages of the services Reims 5 and Reims 6.
        "url": "https://web.archive.org/web/20200919142306/http://epsm-marne.fr/IMG/pdf/SectorisationpsychiatrieREIMSv2013.pdf",
        # "{}" is the page of the PDF, stored as the row's page.
        "link": "https://web.archive.org/web/20200919142306/http://epsm-marne.fr/IMG/pdf/SectorisationpsychiatrieREIMSv2013.pdf#page={}",
        "at": "page {} de la liste",
        "sha256": "4516e99e2da17155d7395844ca9e0f57172c9e5643c7ba1154d030b63a8eb280",
        "file": REIMS_STREETS_FILE,
        "insee": "51454",
        "rows": unique_rows(lambda voie: [reims_label(voie)], "secteur"),
        "anap_child": True,
        # The list gives the sector codes themselves.
        "cmps": {c: c for c in ("51G04", "51G05", "51G06", "51G10")},
    },
    "cpn-nancy-rues": {
        "name": "outil « Trouver mon lieu de soin » du Centre Psychothérapique de Nancy (rues de Nancy)",
        "title": "Centre Psychothérapique de Nancy",
        "edition": "2026-12-22",
        "url": "https://epsytera.fr/cpn/trouver-mon-lieu-de-soin-en-psychiatrie-au-cpn/",
        # "{}" is the page of the CMP the street goes to, stored as the row's page.
        "link": "https://epsytera.fr/cpn/{}/",
        "at": "page {} du CPN",
        "sha256": "b0de50c5f9a6566f1b227986704666da2efc665f8132f5e73d33a6039ab97ab5",
        "file": NANCY_STREETS_FILE,
        "insee": "54395",
        "rows": nancy_rows,
        # The tool has no child answer: 54G04 takes 54I04, the only child
        # sector the ANAP map pairs with it in Nancy; 54G05 (54I02 or 54I04)
        # none.
        "anap_child": "unique",
        # The two CMPs of the pole of the Grand Nancy, the CMPs of the sectors
        # 54G04 and 54G05 on its pages. The ANAP map also gives 54G01 in
        # Nancy, a sector without CMP of its own there.
        "cmps": {"cmp-jacquard": "54G04", "cmp-des-pres-adultes-centre-medico-psychologique": "54G05"},
    },
    "rouvray-rouen-rues": {
        "name": "liste des rues de Rouen du CH du Rouvray (secteurs de psychiatrie)",
        "title": "CH du Rouvray",
        "edition": "juin 2019",
        # Unlinked from the current pages but still online, and kept by the
        # Wayback Machine since 2019.
        "url": "https://www.ch-lerouvray.fr/sites/default/files/files/pages/2019-06/SECTEURS_rues.pdf",
        # "{}" is the page of the PDF, stored as the row's page.
        "link": "https://www.ch-lerouvray.fr/sites/default/files/files/pages/2019-06/SECTEURS_rues.pdf#page={}",
        "at": "page {} de la liste",
        "sha256": "be4874e08190a2de859034f23b76afbffb509f8afc601f66c7bd027e4783e3c7",
        "file": ROUEN_STREETS_FILE,
        "insee": "76540",
        "rows": rouen_rows,
        # The list gives the adult sector numbers and the child sector codes.
        "cmps": {"3": "76G03", "5": "76G05", "9": "76G09", "I01": "76I01", "I02": "76I02", "I03": "76I03"},
    },
    "chai-grenoble-rues": {
        "name": "liste des rues de Grenoble du CH Alpes-Isère (sectorisation du pôle adultes)",
        "title": "CH Alpes-Isère",
        # "VOIES DE GRENOBLE MAJ 18/12/25", put online in May 2026.
        "edition": "décembre 2025",
        "url": "https://ch-alpes-isere.fr/wp-content/uploads/2026/05/GRENOBLE-Sectorisation-Pole-Adultes-Janvier-2026-Plan-et-liste-des-rues-de-Grenoble.pdf",
        # "{}" is the page of the PDF, stored as the row's page.
        "link": "https://ch-alpes-isere.fr/wp-content/uploads/2026/05/GRENOBLE-Sectorisation-Pole-Adultes-Janvier-2026-Plan-et-liste-des-rues-de-Grenoble.pdf#page={}",
        "at": "page {} de la liste",
        "sha256": "25e00f03ae54f8ff626150d34c7cd81387401eda5a173f4566f0d009e3c9c6cf",
        "file": GRENOBLE_STREETS_FILE,
        "insee": "38185",
        "rows": unique_rows(grenoble_label, "cmp"),
        # The list has no child CMP: each adult sector takes the only child
        # sector the ANAP map pairs with it in Grenoble (38G01 and 38G03:
        # 38I01, 38G08: 38I02).
        "anap_child": True,
        # The sectors of the four CMPs in the RéHPsy directory (source
        # "repsy-repertoire-isere-2020", pages 10 and 11). The ANAP map also
        # gives 38G04 in Grenoble, a sector without CMP there.
        "cmps": {"CMP St Eynard": "38G01", "CMP Lanteri-Laura": "38G03", "CMP les Marronniers": "38G08", "CMP Lucien Bonnafé": "38G08"},
    },
    "ptsm21-dijon-rues": {
        "name": "pages des CMP du site « Ma santé mentale en Côte-d'Or » du PTSM 21 (rues de Dijon)",
        "title": "PTSM 21",
        # The CMP pages were last updated in December 2022 (child) and
        # January 2024 (adult).
        "edition": "2026-12-24",
        "url": "https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/",
        # "{}" is the slug of the street's page on the site, listing its
        # CMPs, stored as the row's page.
        "link": "https://www.ptsm21.fr/rues/{}/",
        "at": "page « {} » du site",
        "sha256": "065f43516e0cc1cc9d96f58a70bdf23867c070b73d246d02e07dae264ac62122",
        "file": DIJON_STREETS_FILE,
        "insee": "21231",
        "rows": street_rows(dijon_label, str),
        # The CMPs of the sectors on the pages of the CH La Chartreuse and of
        # the CHU (sources "ptsm21-*" of data/sources/21.json). The 120 adult
        # streets spelled or cut differently on the child pages have no
        # child CMP: the ANAP map pairs each adult sector of Dijon with both
        # child ones (373 and 163 streets for Carnot).
        "cmps": {
            "CMP CATTP HDJ CARNOT – CHLC": "21G05",
            "CMP CATTP LES COTEAUX DU SUZON -CHLC": "21G02",
            "CMP – CATTP Is-Sur-Tille – CHU DIJON": "21I01",
            "CMP CATTP HDJ Unité de Soins Petits Pas (de la naissance à 6 ans) – CHLC": "21I02",
        },
    },
}


def add_street_table(*, key: str, rows: list[dict[str, str]], entries: list[dict], sectors: dict[str, dict]) -> list[list]:
    """
    Turn the commune of a street table into a street index.

    Parameters
    ----------
    key : str
        Key of STREET_SOURCES, e.g. "chu-tours-rues".
    rows : list[dict[str, str]]
        read_table of its file.
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries). The commune's
        entry gets ``"streets": True``, the source as "g" and no parts but
        those of "keep_parts" (former communes the tool leaves out, e.g.
        "ancienne commune Lomme"), each with its former source as "g", and
        those of "town_parts" (towns of the tool absent from the ANAP map,
        e.g. Hellemmes, also a search alias), from the tool.
    sectors : dict[str, dict]
        Sectors of the build, for a check: every sector must exist.

    Returns
    -------
    list[list]
        Street rows [label, commune index, qualifier, parsed qualifier,
        adult, child, page], e.g. ``["Belle-Isle rue", 2104, "", [],
        "37G03", "37I02", 9600]``.
        Streets without adult CMP (in Orléans "MARTROI (Place du)", for
        which the tool has no result) are left out.

    Raises
    ------
    ValueError
        For a CMP missing from "cmps", a sector missing from `sectors`, or
        a street without child CMP whose adult sector the ANAP map pairs
        with several child sectors in the commune (the child sector would be
        a guess) unless its "anap_child" is "unique".
    """
    src = STREET_SOURCES[key]
    idx = next(i for i, e in enumerate(entries) if e["insee"] == src["insee"])
    entry = entries[idx]
    parsed = src["rows"](rows)
    unknown = sorted({c for p in parsed for c in p[2:4] if c} - src["cmps"].keys())
    if unknown:
        raise ValueError(f"{key}: CMPs without a sector in STREET_SOURCES: {unknown}")

    def anap_child(adult: str) -> str:
        # The child sectors paired with the adult one, else all those of the commune.
        children = {p["c"] for p in entry["parts"] if p["a"] == adult} or {p["c"] for p in entry["parts"]}
        if len(children) != 1:
            if src["anap_child"] == "unique":
                return ""
            raise ValueError(f"{key}: {entry['name']} pairs {adult} with child sectors {sorted(children)}, expected one")
        return children.pop()

    out = []
    for label, qualifier, adult, child, page in parsed:
        if not adult:
            # A street the tool has no adult CMP for: no sector to show.
            logger.warning(f"{key}: no adult CMP for {label!r} ({page}), left out")
            continue
        a = src["cmps"][adult]
        out.append([label, idx, qualifier, parse_qualifier(qualifier), a, src["cmps"][child] if child else anap_child(a) if src.get("anap_child") else "", page])
    towns = src.get("town_parts", {})
    absent = sorted(({c for r in out for c in r[4:6] if c} | {p[k] for p in towns.values() for k in "ac"}) - sectors.keys())
    if absent:
        raise ValueError(f"{key}: sectors absent from the build: {absent}")
    # The former communes the tool leaves out keep their part and its source.
    kept = [p | {"g": entry.get("g", entry["d"])} for p in entry["parts"] if p["part"] in src.get("keep_parts", ())]
    entry.update(streets=True, parts=kept + [p | {"label": f"{entry['name']} ({p['part']})"} for p in towns.values()], g=key)
    entry["alias"] += [t for t in towns if t not in entry["alias"]]
    return out
