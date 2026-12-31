"""
Deduce the CMPs of the ANAP sectors from the FINESS directory.

The ANAP map (anap_parser.py) gives each commune its sectors but no CMP.
FINESS (fetch_finess.py, paths.FINESS_FILE) lists every CMP and CATTP of
France with its address and phone, but not the sector it serves. This
module attaches each one to a sector, in this order:

0. a document gives its sector (SECTORS): that sector, or none when the
   document already lists the unit at its right address ("");
1. its name carries the sector code ("CATTP NORD ENFANTS 80I01", "SECTEUR
   54G09", "68 G03"), or the code without its department ("CMP ADULTES
   LUNEVILLE (CPN-G03)", "CMP G17 TOURCOING"): that sector;
2. its name says the age ("CMP ADULTES ...", "CMP ENFANTS-ADO ..."): the
   adult or child sector of its commune, when the commune has only one
   (a city split between sectors, like Nantes, is skipped);
3. its name does not say the age: both sectors of its commune, with a note.

Checked against the departments with a Psycom guide or the arrêté (Seine-
et-Marne, Yvelines, Essonne, Val-d'Oise, Seine-Saint-Denis, Aisne, Oise):
of the CMPs whose age is known, 114 of 117 land in the sector the guide
gives them (the 3 others are CMPs the guide does not list). It stays a
deduction, which the app says (coverage tier "probable", the note of the
source): the build only uses it for the ANAP sectors no better source
gives a CMP to (sector_assembly.add_cmps).

Prison units (SMPR, USMP) are left out: they serve no commune.

Written with Claude Code.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from hdf_parser import Cmp
from structure_names import CMP_NAME, is_hospital_unit, norm

# Same keys as anap_parser.ANAP_SOURCE (SOURCE_KEYS + sha256). FINESS has no
# public page per establishment that could be checked to work without a
# login, so the link is the dataset and the citation names the FINESS
# number (the "page" of the sector and of each CMP).
FINESS_SOURCE: dict[str, str] = {
    "name": "répertoire FINESS, extraction du 04/05/2026 (secteur du CMP déduit de son nom et de sa commune)",
    "title": "FINESS",
    "edition": "2026-05-04",
    "url": "https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements/",
    "link": "https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements/",
    "at": "établissement n° FINESS {}",
    # SHA-256 of data/finess-cmp.csv, checked by the build (fetch_finess.py
    # prints the new value).
    "sha256": "4041bb772499e16df5bae1041a437711a85d6b32816a95efacbd2a4d51339ed7",
}

# FINESS units whose sector a document gives, where name and commune would
# mislead. The "CMP ADULTES PSY A" of the CHRU de Tours, in Chambray-lès-Tours
# (ANAP 37G04), is the CMP Psychiatrie A that the CHRU street tool gives to
# 37G01 (data/communes-tours.csv, street_tables). The "CMP SAINT YRIEIX LA
# PERCHE", without an age, is the adult CPSM of the Bassin Arédien (87G04): the
# 2026 guide de l'offre de soins of the CH Esquirol puts 4 rue Paul Bert and
# 05 55 43 11 20 under its adult pole (PIPA) and lists no child CMP outside
# Limoges, so it is not a CMP of 87I02. The "CMP LA FERTE BERNARD", without an
# age, is the adult CMP of 72G07: the EPSM de la Sarthe page of 56 avenue Pierre
# Brûlé says it receives patients over 16, the children going to 20 place
# Saint-Julien (72I02). The "CATTG PAUL VERLAINE - ADULTES", that FINESS puts
# in Luçon (85G02) with another phone, is the CMP-CATTG Paul Verlaine of La
# Roche-sur-Yon that the EPSM de Vendée page lists in its sector Vendée Bocage
# 1 (85G03): "" drops it, as no FINESS address of that sector would match
# the page's one (finess_parser.same_structure). The Lannemezan page lists the
# Luz-Saint-Sauveur antenna at the Maison de la Vallée (65G02) and the CH de
# Montauban page the Castelsarrasin CMP at 83 rue de la Mouline (82G03): ""
# drops their FINESS copies (2 rue d'Ossun, 84 rue de la Mouline), which no
# address rule can merge. The "CMP SAINTE AGNES" (Marseille 4e), without an
# age, is the adult CMP of 13G13, not one of 13I01: the 2017 ARS PACA
# inventory (ars-paca-inventaire-83-2017, p. 28) lists 1A rue Sainte Agnès,
# 04 91 70 90 72, under « Psychiatrie générale », and the Santé.fr fiche of
# the CMP Sainte-Agnès gives 13G13. The "CENTRE MEDICO-PSYCHOLOGIQUE
# CHARNY" (89G03) closed: Sirene gives its site, SIRET 26890002400145, 45
# rue Lamothe, closed since 2005-12-25
# (https://recherche-entreprises.api.gouv.fr/search?q=chs+yonne&code_commune=89086),
# so "" drops it. The CH Alpes-Isère page of the CMPEA Vizille (December
# 2026) moved it to 217 rue Elsa Triolet with a new phone: "" drops the
# "CMP ENFANTS VIZILLE" (38I03), its former place Henri Barbusse and phone.
# The CH de Lorquin pages (2026) put the Faulquemont adult CMP at 36 rue de
# la Gare, where FINESS keeps 1 rue de l'Hôtel de Ville, and give the
# Morhange child antenna its own phones, where FINESS gives the adult CMP's:
# "" drops both FINESS copies (57G08, 57I03).
# The September 2025 leaflet of the CH des Pays de Morlaix says the Carhaix
# CMP moved to 6 rue Duguesclin: "" drops the "CMP CATTP CARHAIX-PLOUGUER"
# (29G07, 29I03), its former 14 ter rue du Dr Menguy.
# The EPSM de la Haute-Savoie pages (December 2026) put the Évian adult CMP
# at 16 avenue Jean Léger and the Bonneville adult CATTG at 12 rue du Manet:
# "" drops the "CMP ADULTES EVIAN-LES-BAINS" (74G07, place du Docteur Jean
# Escoubès) and the "CATTG ADULTES BONNEVILLE" (74G05, 10 rue du Manet).
# The CH du Forez pages (2026) put the adult CMP and the child CMP/CATTG of
# Feurs at 10 rue de Randan: "" drops their FINESS copies "CMP ADULTES
# FEURS" (42G04) and "CMP - CATTP ENFANTS FEURS" (42I02), rue Camille
# Pariat, the hospital's address.
# The CH Alès-Cévennes adult page (December 2026) puts the Saint-Ambroix CMP
# at 241 route d'Alès: "" drops the "CMP ADULT-SSC ST AMBROIX" (30G04), its
# former 7 lotissement Fabiargues.
# The EPSM Caen pages (2026) put the adult CMP of Vire at 93 rue Trainerie,
# the one of Condé-en-Normandie at 3 rue Molière and the Chemin Vert CMP of
# Caen at 8-10 rue Bailey (moved on 31 August 2026): "" drops their FINESS
# copies (14G04, 3 rue de Blon and 2 rue Molière; 14G09, 10 rue Molière).
# The CMPEA of Lons moved in April 2026 to 15 bis rue du Traquet in Pau, as
# CMPEA « Couronne Ouest » (https://www.ch-pyrenees.fr/actualites/le-c-m-p-e-a-de-lons-sinstalle-rue-du-traquet/):
# "" drops the "CMPEA LONS" (64I01), 3 impasse du Vert Galant.
# The CH du Chinonais page (December 2026) gives the Sainte-Maure-de-Touraine
# antenna of the Chinon CMP its secretariat, 02 47 93 75 53: "" drops the
# "CMP ADULTES ANTENNE STE MAURE" (37G05) and its 02 47 65 42 25.
# The EPSM de la Sarthe page of the Mamers CMP (over 16, December 2026)
# gives it 02 43 78 57 59 / 02 43 31 31 58: "" drops the "CMP CATTP EPSM
# MAMERS" (72I03) and its 02 43 50 21 60.
# The CH de Montfavet directory (December 2026) puts the Espace santé mentale
# des jeunes of Vaison-la-Romaine at 18 rue Ernest Renan: "" drops the "ESMJ
# VAISON" (84I01), allée du 26 Août 1944, same phone. The CMPEA of
# Châteaurenard and of L'Isle-sur-la-Sorgue closed in October 2024
# (written question n° 2294, JO of 26 November 2024,
# https://www.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE2294.pdf)
# and are missing from that directory: "" drops them (84I02).
# The Fondation Bon Sauveur de la Manche page of the CATTG Charcot (October
# 2026) puts it at 3 rue d'Alsace in Cherbourg-en-Cotentin: "" drops the
# "CATTP CHARCOT (50G02)- FBS PICAUVILLE" (50G02), its former 80 rue des Maçons.
# The CH de l'Estran booklet (August 2026) and child leaflet (July 2026) hold
# the nurse access desks of Mortain (Hôpital de Mortain) and Villedieu (PSLA, 24
# rue du Général de Gaulle): "" drops the FINESS copies "PIASP MORTAIN (50G06)"
# (48 rue du Rocher), "PIASP VILLEDIEU (50G06)" (40 rue du Bourg l'Abbesse) and
# "PASP VILLEDIEU (50I03)" (11 rue Pierre Paris), with their former phones.
# The DAC 86 directory (December 2026) holds the CH Laborit adult CMP antennas
# of Neuville-de-Poitou (Impasse Jules Ferry), Civray (11 rue Salvador
# Allendé), Lusignan (rue de Chypre), Chauvigny (7 rue des Entrepreneurs) and
# Montmorillon (4 rue des Récollets), with the sector phones: "" drops their
# FINESS copies "CMP NEUVILLE DE POITOU", "CMP CIVRAY", "CMP LUSIGNAN", "CMP
# CHAUVIGNY" and "CMP MONTMORILLON" (former addresses and phones), which FINESS
# also put in the child sectors 86I01 and 86I02.
# The CH de Mont-de-Marsan Landes Nord page (2024 capture) puts the Parentis
# CMP at 239 rue Guy Boniface and the CH de Dax page of the Tyrosse CMPEA
# (April 2026) at 65 allée des Camélias: "" drops the FINESS copies "CMP
# ADULTES & ADOLESCENTS - PARENTIS" (40I01, 1 rue Dalis) and "CMPEA -
# ST-VINCENT-DE-TYROSSE" (40I02, 49 route de Dax).
# The CH de Lavaur page of L'Antenne, its adolescent consultations (May 2026),
# puts it at 16 place du Vieux Marché, same phone: "" drops the "CMP EA GAULLE
# LAVAUR" (81I02, 64 avenue Charles de Gaulle).
# The CH de Narbonne adult CMP page (2026) puts the Port-la-Nouvelle CMP at
# 150 rue Frédéric de Girard: "" drops the "CMP ADULT-SSC PORT LA NOUVELLE"
# (11G05), its former 129 rue de la Mairie.
# The Santé.fr card of the child CMP of Cosne-d'Allier (December 2026) puts it
# at 4 place du Coq Chantant: "" drops the "CMP ENFANTS COSNE D'ALLIER"
# (03I03), "cht du Petit Bois".
# The CH Sainte-Marie list of its sites (December 2025) puts the Saint-Geniez-
# d'Olt adult CMP at Lotissement Vidal, avenue d'Espalion: "" drops the "CMP
# ADULTES ST GENIEZ OLT CH MARIE" (12G02, 19 rue de la Tuilière).
# The CH Bélair pages of the Vallée de la Meuse CMPs (November 2026) put Givet
# at 4 avenue Pasteur and Revin at 10 rue du Colonel Vaulet: "" drops the "CMP
# ADULTES DE GIVET" (29 rue Thiers) and "CMP ADULTES DE REVIN" (330 allée du
# 8 Mai 45), both 08G01.
# The « Où consulter » search of the CPO Alençon (December 2026) puts the La
# Ferté-Macé adult CMP/CATTP rue Soeur Marie Boitier and the L'Aigle child CMP at
# 1 rue du Docteur Rouyer: "" drops the "CATTP LA FERTE MACE 61G02- CPO
# ALENCON" (20 rue d'Alençon) and the "CMP L'AIGLE (61I01) - CPO ALENCON" (11
# rue Porte Rabel).
# The same search (December 2026, more recent than FINESS) gives other phones
# for the adult CMPs of Bellême, L'Aigle, Vimoutiers and Sées, the child CMP
# of Bellême, and puts the Vimoutiers adult CATTP with its CMP, 60 rue Pont
# Vautier: "" drops "CMP BELLEME (61G01)", "CMP BELLEME (61I01)", "CMP (61G04)
# - CPO ALENCON" (L'Aigle), "CMP VIMOUTIERS (61G04)", the "CATTP ADULTES" of
# Vimoutiers (3 rue Abbé Crestey) and the "CMP - SÉES - CPO" and "CATTP
# ADULTES" of Sées, kept as notes of the transcribed rows.
# The Lannemezan child psychiatry page lists the CMP Les Tilleuls (34 boulevard
# des Tilleuls, 05 31 04 00 14) and the CMP/CATTP La Marelle (05 31 04 00 18),
# transcribed under 65I01: "" drops their FINESS copies deduced as 65G03, "CMP
# LES TILLEULS PIJ LANNEMEZAN" and "CENTRE LA MARELLE CMP CATTP PIJ BAGNERES"
# (05 62 91 01 02).
# The GHT Coeur Grand Est adult CMP page (December 2026) puts the CMP-CATTP of
# Ligny-en-Barrois at 22 place du Tripot, same phone: "" drops the "CATTP/CMP
# ADULTES LIGNY-EN-BARROIS" (55G01, 26 rue des Marronniers).
# The Institut Camille Miret page of the Lacapelle-Marival adult CATTG (July
# 2026) gives Grand'rue and its own phone: "" drops the "CMP CATTG ADULTE-SSC
# LACAPELLE MARIVAL" (46G02), switchboard phone only.
# CH Buëch-Durance page CMP - CATTP Veynes (December 2026) puts both at 7
# rue de la Tuilerie, 04 92 20 14 29: "" drops "CATTP VEYNES" (05G01, 7 bis,
# 04 92 20 14 30).
# CH Aurillac child psychiatry page (December 2026) puts the Maurs child CMP
# at 27 place de l'Europe, 04 71 49 03 64: "" drops "CMP ENFANT MAURS"
# (15I01, 7 avenue de Bagnac, no phone). The same page (August 2026) puts the
# Aurillac child CMP on boulevard Louis Dauzier, 04 71 46 47 34: "" drops "CMP
# ENFANT - AURILLAC" (15I01, 50 avenue de la République, the hospital's
# address, no phone).
# CH Montauban child psychiatry page (April 2026) and the Sante.fr 82I01
# fiche (December 2026) put the Montauban child CMP at 23 rue du Docteur
# Alibert, 05 63 92 86 93: "" drops "CMP PIJ CH MONTAUBAN" (82I01, 100 rue
# Leon Cladel, no phone).
# The Santé.fr fiche « Cmp adulte - narbonne - 11g04 » (November 2026) puts the
# USSAP adult CMP (16 and over) at 2 boulevard du Docteur Lacroix: its FINESS
# CMP and CATTP "POLE NARBONNE LEZIGNAN SECTEUR 4", deduced as 11I02 from
# their commune, go to 11G04. The USSAP page of the Quillan adult CMP writes
# « rue du Dr Rouyelou »: "" drops the "CMP ADULT-SSC QUILLAN" (11G01, « rue Dr
# Roueylou », no phone), which no address rule can merge.
# The CH de Rodez child psychiatry page (June 2026) gives the Rodez child CMP
# its new address, 89 avenue de la Gineste: "" drops the "CMP PIJ SITE RODEZ
# CENTRE" (9 rue Maurice Bompard, no phone). The same page puts the
# adolescents (11 to 16) at avenue de l'Hôpital and the children of 3 to 6 at
# Olemps: their "CMP PIJ", deduced as 12G01 and 12I01, go to 12I01 only.
# The CH de Vichy page of the Vichy Est CMP (October 2025) puts it at 24 rue
# Bintot, 04 70 97 13 73, transcribed under 03G04: "" drops "CMP ADULTES VICHY
# EST" (deduced as 03G03, 2 avenue de l'Europe).
# The CH de Lannemezan page of its pole A3 (August 2026) holds the Luchon
# consultations at the Maison de Retraite Gabriel Rouy: "" drops "CMP ADULTE
# ANTENNE BAGNERES DE LUCHON" (65G04, 4 avenue Alexandre Dumas, no phone).
# The MDPH 36 card of the CMP/CATTP of Buzançais (published December 2023)
# gives 33 rue Aristide Briand and its own phone, 02 54 84 29 71: "" drops
# "CENTRE MEDICO PSYCHOLOGIQUES ADULTES BUZANCAIS" (36G02, 37, no phone).
# The EPSYLAN adolescent CMP leaflet (January 2026) serves Orvault from 407 rue
# Louis de Broglie in Nantes, with the phone the MDPH 44 gave for the Orvault
# CMPEA, and the EPSYLAN "Où consulter" page lists no Orvault site: "" drops
# "CMPEA ORVAULT" (44I05, 36 rue Jules Verne, no phone).
# The FHF directory card of FINESS 190009944 (November 2026) puts the
# "Hôpital de jour séquentiel (Corrèze)", a CATTP of the CH de Brive (19I01),
# at 2 rue des Charrons, transcribed under 19I01: "" drops "CATTP DE
# CORREZE" (deduced 19G01 and 19I01, lieu-dit la Queyrie).
# The CH Moulins-Yzeure child CMP page (July 2026 capture, unchanged in
# December 2026) gives the Saint-Pourçain CMP only the shared secretariat,
# 04 15 14 84 95, transcribed under 03I01: "" drops "CMP ENFANTS POURCAIN
# SUR SIOULE" (same address, older local number 04 70 45 35 75).
# The CH d'Ainay-le-Château outpatient leaflet (January 2025) holds its CATTP,
# 6 bis rue du Pavé, for the patients of its adult sector, already listed by
# the Santé.fr card of its CATTG under 03G07: "" drops "CATTP DU CH D'AINAY LE
# CHATEAU" (deduced as 03I03, no phone).
# The Santé.fr fiche of the USSAP child CMP-CATTP and day hospital IPIJ of
# Limoux (November 2026, newer than the USSAP page at 21 chemin de Ronde) puts
# them place du 22 Septembre, 04 68 74 64 49, transcribed under 11I01: ""
# drops "CMP ENF ADO LIMOUX" and "CATTG AMBU ENF ADO LIMOUX" (25 chemin de
# Ronde, the USSAP head office, no phone), which the house number keeps apart.
# The CH Buëch-Durance page of its CAC « Le Relais » (December 2026) puts it
# at 69 rue Carnot in Gap, 06 83 84 75 83, transcribed under 05G01: "" drops
# "CMP LE RELAIS GAP" (5 rue du Capitaine de Bresson, 04 92 56 05 12).
# The CH de Libourne child psychiatry page (December 2026) gives its CMP
# Foch the 05 24 50 17 20, transcribed under 33I07 without street: "" drops
# "CMP ENFANTS LIBOURNE" (189 avenue du Maréchal Foch, older 05 57 74 07 48).
# The Santé.fr fiche of the Médoc adolescent mobile team (July 2026) puts it
# rue de la République in Blanquefort, transcribed under 33I01: "" drops
# "CMP EQUIPE MOBILE ADOLESCENT MEDOC" (20 rue du Palais de Justice, Lesparre).
# The Santé.fr fiche of the Lormont CMPEA (October 2026) and the CH de
# Cadillac page put it 31 rue des Cavaillès, transcribed under 33I06 as
# "Consultation Enfant Lormont": "" drops "CMPEA LORMONT" (5 avenue de la
# Résistance, same phone).
# The CHU de Montpellier sector page (December 2026) puts the Mèze CMP Le
# Clos du Moulin impasse lou Mézou, transcribed under 34G08: "" drops "CMP
# ADULTES LE CLOS DU MOULIN MEZE" (avenue du Maréchal Leclerc, same phone).
# The Santé.fr fiche of the USSAP child CMP-CATTP of Castelnaudary (November
# 2026) gives allée des Lilas, 04 11 69 07 95, transcribed under 11I01: ""
# drops "CATTG EA CASTELNAUDARY" (deduced 11G01, 2 allée des Lilas, older
# 04 68 74 64 18).
# The CH Georges Daumézon « Où consulter ? » page (December 2026) puts its
# Espoir psychosocial rehabilitation unit 472 route de Clisson in Vertou,
# 06 80 94 37 66, transcribed under 44G09 (pôle 44 G 08): "" drops "CATTG
# ESPOIR UNITE DE REHABILITATION" (deduced 44I03, 7 rue Galilée, Bouguenais,
# 06 08 94 37 66).
# The Santé.fr fiche of the CMP Saint-Michel of Quimperlé (November 30,
# 2026) puts it place Saint-Michel, 02 98 96 63 51, more recent than the FHF
# annuaire and FINESS: "" drops "GHBS CMP CATTP ST MICHEL" (29G12, 4 rue
# Henri Dunant, 02 98 96 60 00), kept as a note of the fiche row.
# The Santé.fr fiche of the EMPP du Genevois (December 2026) makes it an adult
# team of 74G04 at 17 rue du Jura, Ambilly, 04 50 84 53 93, transcribed under
# 74G04: "" drops "EMPP DU GENEVOIS" (deduced 74I02, 10 rue du Manet,
# Bonneville, 04 50 95 43 40), kept as a note of the fiche row.
# The GHRMSA adult psychiatry page (December 2026, more recent than FINESS and
# Santé.fr) puts the Saint-Louis CATTP with its CMP at 8 rue Saint-Damien (68G06)
# and the Sierentz CATTP at 35 rue Rogg-Haas (68G07): "" drops "CATTP SAINT-LOUIS
# - GHRMSA" (19 rue des Fleurs) and "CATTP SIERENTZ - GHRMSA" (28 rue
# Rogg-Haas), kept as notes of the transcribed rows.
# The CH de la Côte Basque page of its Saint-Palais adult CMP (consulted
# December 2026, newer than FINESS and its Santé.fr fiche of July 2026) gives
# 05 33 78 81 81, shown under 64G05: "" drops "CMP SAINT PALAIS" (same
# address, deduced 64I02, 05 59 38 71 77), kept as a note of the 64G05 row.
# The Santé.fr fiche of the CPA's UAE CATTP at Bourg-en-Bresse (December 2026)
# gives 04 74 52 28 14 and the CPA page of the Ferney-Voltaire adult CATTG
# (October 2026) 04 74 52 27 17, both newer than FINESS: "" drops "CATTG UAE
# PSYCHIATRIE GENERALE" (04 74 52 28 13, deduced 01G01 and 01I01) and "CATTG
# ADULTES FERNEY-VOLTAIRE" (04 74 52 27 81), kept as notes of the transcribed
# rows (01G01 and 01G03).
# FINESS "CMPI ENFANTS PERICLES" (4 allée de la Mandallaz, Epagny Metz-Tessy,
# no phone, 74I01) is the CMPI Le Périclès of the CH Annecy Genevois page
# (May 2026, 04 85 52 29 00), transcribed under 74I01 without a house number:
# "" drops it, its address kept as a note of the page row.
# FINESS "CENTRE MEDICO PSYCHOLOGIQUE D'HASPARREN" (Centre Elgar, no street,
# no phone, 64I03) is the CMP Hasparren of the CH de la Côte Basque page
# (05 59 29 12 90), transcribed under 64I03 like FINESS: "" drops the copy
# the page row cannot absorb without a street.
SECTORS: dict[str, str] = {
    "370017410": "37G01",
    "870016649": "87G04",
    "720014604": "72G07",
    "850033002": "",
    "650007776": "",
    "820009181": "",
    "130010358": "13G13",
    "890007800": "",
    "380016469": "",
    "570014456": "",
    "570014464": "",
    "290024223": "",
    "740013289": "",
    "740015110": "",
    "740017256": "",
    "680011178": "",
    "680020526": "",
    "640790903": "",
    "010009942": "",
    "010008050": "",
    "420012486": "",
    "420012494": "",
    "300016979": "",
    "140033648": "",
    "140018870": "",
    "140033705": "",
    "640021226": "",
    "370017444": "",
    "720007749": "",
    "840011621": "",
    "130042823": "",
    "840013213": "",
    "500017249": "",
    "500015433": "",
    "500015458": "",
    "500015631": "",
    "860785757": "",
    "860785765": "",
    "860785773": "",
    "860785849": "",
    "860785856": "",
    "400013470": "",
    "400013116": "",
    "810012401": "",
    "110003308": "",
    "030008262": "",
    "120005764": "",
    "080001803": "",
    "080001795": "",
    "610790545": "",
    "610789901": "",
    "610787491": "",
    "610790305": "",
    "610784084": "",
    "610787525": "",
    "610008864": "",
    "610007965": "",
    "610008856": "",
    "650005374": "",
    "650788391": "",
    "550004964": "",
    "460005606": "",
 "050007269": "",
 "150004174": "",
 "820010288": "",
    "110007390": "11G04",
    "110007408": "11G04",
    "110007374": "",
    "120006986": "",
    "120008933": "12I01",
    "120008925": "12I01",
    "150004158": "",
    "030008338": "",
    "310038039": "",
    "360009773": "",
    "440064103": "",
    "190009944": "",
    "030008189": "",
    "030009005": "",
    "110011095": "",
    "110011061": "",
    "050007277": "",
    "330062191": "",
    "330783275": "",
    "330064718": "",
    "340021658": "",
    "110002995": "",
    "440063949": "",
    "290034792": "",
    "740019666": "",
    "640019329": "",
}

# Start of the note of every FINESS unit, before its number (attach).
NOTE_PREFIX = "N° FINESS"
NOTE_AGE = "Secteur déduit par psymap : FINESS ne dit pas si ce lieu reçoit les adultes, les enfants ou les deux."

CODE = re.compile(r"\b(\d{2}|2[AB]) ?([GI]) ?0?(\d{1,2})\b")
# The code without its department, read as one of the department of the row.
BARE_CODE = re.compile(r"(?<![0-9A-Z])([GI]) ?0?(\d{1,2})\b")
CHILD = re.compile(
    r"\b(ENFANTS?|INFANT|INFANTO|JUVENILE|ADOS?|ADOLESCENTS?|CMPEA|CMPE|CMPI|CMPIJ|PEDOPSY\w*|PETITE ENFANCE|BEBES?|PERINAT\w*)\b"
)
ADULT = re.compile(r"\b(ADULTES?|AD|ADU|ADULT|PERSONNES? AGEES?|GERONTO\w*|GERIAT\w*|PSYCHOGERIAT\w*)\b")
PRISON = re.compile(r"\b(PENITENT\w*|DETENTION|MAISON D ARRET|USMP|SMPR)\b")

STREET_TYPES = {
    "R": "rue", "AV": "avenue", "BD": "boulevard", "PL": "place", "RTE": "route", "CHE": "chemin", "ALL": "allée",
    "IMP": "impasse", "QU": "quai", "QUA": "quartier", "CRS": "cours", "GR": "grande rue", "SQ": "square",
    "RES": "résidence", "FG": "faubourg", "CITE": "cité", "PAS": "passage", "COUR": "cour", "PARC": "parc",
    "LOT": "lotissement", "ESP": "esplanade", "ZAC": "ZAC", "VOI": "voie", "VLA": "villa", "TRA": "traverse",
    "RPT": "rond-point", "RLE": "ruelle", "PTE": "porte", "PROM": "promenade", "HLM": "HLM", "GAL": "galerie",
}  # fmt: skip
# FINESS category of the CMPs (the CATTPs are "425", see fetch_finess.py).
CMP_CATEGORY = "156"
REPEATS = {"B": "bis", "T": "ter", "Q": "quater"}
SMALL = {"de", "du", "des", "la", "le", "les", "et", "a", "au", "aux", "en", "sur", "sous", "l", "d"}
ACRONYMS = {"CMP", "CATTP", "CATTG", "CMPEA", "CMPE", "CMPI", "CMPIJ", "CH", "CHU", "CHS", "CHI", "CHG", "EPSM", "EPS", "GHU", "HDJ", "II", "III", "IV"}
# Cities whose FINESS commune is the whole city while the ANAP map, like
# the app, lists its arrondissements: INSEE code of the 1st arrondissement
# minus 1, the arrondissement being the last 2 digits of the postcode.
ARRONDISSEMENTS = {"69123": 69380, "13055": 13200, "75056": 75100}


def nice(text: str) -> str:
    """
    A FINESS upper case text in sentence-like case, acronyms kept.

    >>> nice("CMP ENFANTS-ADO DE BOURG-EN-BRESSE"), nice("DE L'ECOLE"), nice("DU 23EME RI")
    ('CMP Enfants-Ado de Bourg-en-Bresse', "de l'Ecole", 'du 23eme Ri')
    """

    def word(m: re.Match) -> str:
        w = m.group(0)
        if w[0].isdigit():
            return w.lower()
        if w in ACRONYMS:
            return w
        return w.lower() if w.lower() in SMALL else w.capitalize()

    return re.sub(r"[0-9A-ZÀ-Ü]+", word, text.upper())


def phone(raw: str) -> list[str]:
    """
    >>> phone("0474454647"), phone("")
    (['04 74 45 46 47'], [])
    """
    return [" ".join(raw[i : i + 2] for i in range(0, 10, 2))] if len(raw) == 10 else ([raw] if raw else [])


def address(row: dict[str, str], city: str) -> str:
    """
    One line address, written like the Psycom ones.

    >>> row = {"numvoie": "14", "compvoie": "B", "typvoie": "R", "voie": "DE L'ECOLE", "lieuditbp": "",
    ...        "ligneacheminement": "01000 BOURG EN BRESSE CEDEX"}
    >>> address(row, "Bourg-en-Bresse")
    "14 bis, rue de l'Ecole, 01000 Bourg-en-Bresse"
    """
    num = " ".join(x for x in (row["numvoie"], REPEATS.get(row["compvoie"], row["compvoie"].lower())) if x)
    street = " ".join(x for x in (STREET_TYPES.get(row["typvoie"], row["typvoie"].lower()), nice(row["voie"])) if x)
    cp = row["ligneacheminement"][:5]
    return ", ".join(x for x in (num, street, nice(row["lieuditbp"]), f"{cp} {city}") if x)


def commune_code(row: dict[str, str]) -> str:
    """
    INSEE code of a FINESS row, as the commune entries have it.

    >>> commune_code({"departement": "2A", "commune": "004", "ligneacheminement": "20000 AJACCIO"})
    '2A004'
    >>> commune_code({"departement": "69", "commune": "123", "ligneacheminement": "69008 LYON"})
    '69388'
    >>> commune_code({"departement": "75", "commune": "056", "ligneacheminement": "75016 PARIS"})
    '75116'
    """
    code = row["departement"] + row["commune"]
    if code in ARRONDISSEMENTS:
        return str(ARRONDISSEMENTS[code] + int(row["ligneacheminement"][3:5]))
    return code


def age(name: str) -> str:
    """
    "G" (adults), "I" (children) or "" (unknown or both) from a name.

    >>> age("CMP ADULTES DE BOURG"), age("CMP ENFANTS-ADO BOURG"), age("CMP DE BOURG"), age("CMP ENFANTS ADULTES")
    ('G', 'I', '', '')
    >>> age("CMP PERSONNES AGEES BOURG")
    'G'
    """
    n = norm(name)
    child, adult = bool(CHILD.search(n)), bool(ADULT.search(n))
    return "I" if child and not adult else "G" if adult and not child else ""


def explicit_code(name: str, dept: str) -> str:
    """
    Sector code written in a name, if it is one of the department.

    >>> explicit_code("CATTP NORD ENFANTS 80I01", "80"), explicit_code("SECTEUR 68 G3", "68"), explicit_code("CMP 75G01", "93")
    ('80I01', '68G03', '')
    >>> explicit_code("CMP ENFANTS HAUT DU LIEVRE (CPN-I04)", "54"), explicit_code("CATTP ADULTES DELTA ( CPN-G01 )", "54")
    ('54I04', '54G01')
    >>> explicit_code("CMP G18 COMINES", "59"), explicit_code("CMP 75G01 G02", "93"), explicit_code("CMP BIG2", "59")
    ('59G18', '', '')
    """
    n = norm(name)
    for m in CODE.finditer(n):
        if m.group(1) == dept:
            return f"{dept}{m.group(2)}{int(m.group(3)):02d}"
    if CODE.search(n):
        return ""
    if m := BARE_CODE.search(n):
        return f"{dept}{m.group(1)}{int(m.group(2)):02d}"
    return ""


def kinds(name: str) -> set[str]:
    """
    Kinds of a structure from its name: "hosp" (full-time hospitalisation
    unit, is_hospital_unit, only that kind), "cattp" (CATTP, CATTG, or spelled
    out as FINESS often does, even cut to "Accueil Therapeut" or misspelt
    "Acceuil"), "hj" (day hospital), "cmp" (structure_names.CMP_NAME, or
    anything else), for same_structure. A FINESS "CMP CATTG" unit
    is both a CMP and a CATTG; a hospitalisation unit at the address of the
    CMP of its hospital is another structure.

    >>> kinds("CATTG Adult Castelnaudary"), kinds("Hôpital de jour Les Arceaux"), kinds("CMP adultes Pagnol")
    ({'cattp'}, {'hj'}, {'cmp'})
    >>> sorted(kinds("CMP CATTG Adult-Ssc Lavelanet")), sorted(kinds("Hj Pij CMPEA Gignac"))
    (['cattp', 'cmp'], ['cmp', 'hj'])
    >>> kinds("Centre Activites Therapeutiques et Temps en Groupe"), kinds("Centre d'Accueil Therapeutique a Temps Partiel Lafon")
    ({'cattp'}, {'cattp'})
    >>> kinds("Centre Accueil Therapeut Temps Partiel Adultes 61g04 - l'Aig"), kinds("Centre Acceuil Therapeut Tps Partiel Pers Agee")
    ({'cattp'}, {'cattp'})
    >>> sorted(kinds("Ctre Medico-Psychologique/Ctre d'Accueil Therapeutique")), sorted(kinds("Centre Medico Psycho Centre Accueil Therapeutique Tps Partie"))
    (['cattp', 'cmp'], ['cattp', 'cmp'])
    >>> kinds("Unité d’hospitalisation complète Le Cantou"), kinds("Unité d’hospitalisation de jour")
    ({'hosp'}, {'cmp'})
    """
    if is_hospital_unit(name):
        return {"hosp"}
    n = norm(name)
    found = {
        k
        for k, r in (
            ("cattp", r"\bCATT|\bACC[UE]{2}IL THERAPEUT|\bACTIVITES THERAPEUTIQUES ET TEMPS"),
            ("hj", r"\b(HJ|HDJ|HOPITAL DE JOUR)\b"),
            ("cmp", CMP_NAME),
        )
        if re.search(r, n)
    }
    return found or {"cmp"}


# Street words too common to tell two places apart on their own: the
# "Sainte" of ZAC Sainte Barbe (13002) and of 40 rue Sainte-Baume (13010).
GENERIC_WORDS = {"SAINT", "SAINTE", "HOPITAL", "CENTRE", "MAISON", "ESPACE"}

# The house numbers opening a normalized address: norm() turns "75-81",
# "2, 4" and "2 & 4" into numbers separated by a space, and keeps "2 ET 4";
# a "4bis" printed in one word stays a number.
NUMBERS = r"\b\d+(?:BIS|TER|QUATER)?(?:\s+(?:ET\s+)?\d+)*\b"


def same_structure(a: Cmp, b: Cmp, moved: bool = False) -> bool:
    """
    Whether two structures of a sector are the same one: a kind in common (`kinds`),
    same postcode and same house number (one of them for "2 et 4", or the
    same street words when either has no number). Drops the FINESS copy of a structure a source
    gives (build_data: sources with "keep_finess"), while the CATTP at the
    address of a CMP stays. FINESS often gives a CEDEX postcode (43009 for
    43000 Le Puy-en-Velay), and guides mistype some (92230 Asnières): another
    postcode of the same town (or a town named by its first words) also matches,
    but then the street words (street types aside) must match too (35 boulevard Hugues 13012 and
    35 rue Paradis 13001 are two places of Marseille). With `moved`, for a
    newer fiche of a CMP against a guide that lists every kind of unit
    (build_data: sources with "first"), both must be named CMP (or both a
    CATTP, or both a day hospital; a CMP-CATTP is the CATTP of the other
    only when they share a phone, if both have one: the CATTG Saint Jacques
    of 75G03 has its own line beside the CMP-CATTP fiche), and the
    street words (street types aside) must match while the house numbers
    may differ (a CMP that moved along its street), or, in the same
    postcode, they share a phone (a CMP that moved to another street).
    An address without postcode (a leaflet giving the town as a heading,
    transcribed_cmps note "À Avranches.") matches on its street words or a
    shared phone, the sector standing for the town (words like Saint or
    Hôpital aside), unless the house numbers
    (anywhere in the street: "Hôpital Clocheville 49 Bd Béranger") differ.
    Two hospitalisation units are the same only under the same name: the
    CAC, De Clérambault and Deniker units of the Hôpital Fontan (59G08) share
    an address and a phone.

    >>> c = lambda n, a: Cmp(code="03G01", name=n, address=a, phones=[], page=0)
    >>> s = c("CMP adultes", "107 Rue Jean de Lingendes, 03290 Dompierre-sur-Besbre")
    >>> same_structure(s, c("CMP Adult Dompierre", "107, rue Jean de Lingendes, 03290 Dompierre-sur-Besbre"))
    True
    >>> same_structure(s, c("CATTG Adult Dompierre", "107, rue Jean de Lingendes, 03290 Dompierre-sur-Besbre"))
    False
    >>> same_structure(s, c("CMP CATTG Adult Dompierre", "107, rue Jean de Lingendes, 03290 Dompierre-sur-Besbre"))
    True
    >>> same_structure(s, c("CMP Adult Lapalisse", "2, rue de la Gare, 03120 Lapalisse"))
    False
    >>> p = c("CMP enfants", "50 Route de Montredon, 43000 Le Puy-en-Velay")
    >>> same_structure(p, c("CMP Enfants le Puy", "50, route de Montredon, 43009 Le Puy-en-Velay Cedex"))
    True
    >>> m = c("CMP", "35 Boulevard Hugues, 13012 Marseille")
    >>> same_structure(m, c("CMP", "35, rue Paradis, 13001 Marseille")), same_structure(m, c("CMP", "35, rue Paradis, 13012 Marseille"))
    (False, True)
    >>> same_structure(c("CMP les Carmes", "ZAC de Sainte Barbe, 13002 Marseille 2e"), c("CMP Sainte-Baume", "40 rue Sainte-Baume, 13010 Marseille"))
    False
    >>> j = c("CMP de psychiatrie générale Jean Wier", "4 Rue Michelet, 92150 Suresnes")
    >>> same_structure(j, c("CMP Jean Wier", "5 rue Michelet, 92150 SURESNES")), same_structure(j, c("CMP Jean Wier", "5 rue Michelet, 92150 SURESNES"), moved=True)
    (False, True)
    >>> same_structure(j, c("Appartements Thérapeutiques", "5 rue Michelet, 92150 SURESNES"), moved=True)
    False
    >>> same_structure(c("CMP Meaux Pierre Collinet", "30, avenue de la Marne, La Pierre Collinet, 77100 Meaux"), c("CMP Meaux Beauval", "4, square Pierre et Marie Curie, 77100 Meaux"), moved=True)
    False
    >>> t = c("Cattp adultes courbevoie", "11 Rue Du Commandant Lamy, 92400 Courbevoie")
    >>> same_structure(t, c("CATTP Adultes", "11 rue du Commandant Lamy, 92400 COURBEVOIE"), moved=True), same_structure(t, c("CMP", "11 rue du Commandant Lamy, 92400 COURBEVOIE"), moved=True)
    (True, False)
    >>> f = c("CMP adultes Jacinthe", "5 Avenue du Docteur Fleming, 92600 Asnières-sur-Seine")
    >>> same_structure(f, c("CMP - Rabelais", "5 rue Rabelais, 92600 ASNIÈRES-SUR-SEINE"), moved=True), same_structure(f, c("CMP - Rabelais", "5 avenue Rabelais, 92600 ASNIÈRES-SUR-SEINE"), moved=True)
    (False, False)
    >>> same_structure(c("CMP", "259 Avenue Roger Salengro, 92370 Chaville"), c("Centre Médico-Psychologique", "259 av. Roger Salengro, 92370 CHAVILLE"), moved=True)
    True
    >>> v = Cmp(code="92I06", name="CMP enfants de Vanves", address="1 Rue Aristide Briand, 92170 Vanves", phones=["01 46 44 10 53"], page=0)
    >>> same_structure(v, Cmp(code="92I06", name="CMP Vanves", address="36 rue Jean Bleuzen, 92170 VANVES", phones=["01 46 44 10 53"], page=0), moved=True)
    True
    >>> g = c("CMP enfants", "12 Grande Rue Charles de Gaulle, 92600 Asnières-sur-Seine")
    >>> same_structure(g, c("CMP", "12 bis Grande rue Charles de Gaulle, 92230 ASNIÈRES"), moved=True), same_structure(g, c("CMP", "12 rue Charles de Gaulle, 92230 ASNI"), moved=True)
    (True, False)
    >>> same_structure(c("CMP enfants", "Avenue de saint louis, 13015 Marseille"), c("CMP le Parc", "50, avenue Andre Roussin, 13016 Marseille 16e"))
    False
    >>> e = Cmp(code="50I03", name="CMP enfants de Granville", address="12 boulevard d'Hauteserve", phones=["02 33 50 25 39"], page=1)
    >>> same_structure(e, Cmp(code="50I03", name="CMP de Granville", address="12, bd d'Hauteserve, 50400 Granville", phones=[], page=0))
    True
    >>> same_structure(e, Cmp(code="50I03", name="CMP de Granville", address="29, rue Saint Paul, 50400 Granville", phones=["02 33 50 25 39"], page=0))
    False
    >>> same_structure(c("CMP enfants", "22 rue du Docteur Eugène Béchet"), c("CMP d'Avranches", "22, boulevard du Dr Eugene Bechet, 50300 Avranches")), same_structure(e, c("CMP", "4 rue du Champ de Course"))
    (True, False)
    >>> same_structure(c("CMP", "Hôpital Clocheville 49 Bd Béranger"), c("CMP Oreste", "66, boulevard Beranger, 37000 Tours"))
    False
    >>> same_structure(c("CMP annexe", "Hôpital de Saint James"), c("CMP de Granville", "29, rue Saint Paul, 50400 Granville"))
    False
    >>> same_structure(Cmp(code="41G02", name="CMP adultes de Blois", address="50 Rue Florimond Robertet", phones=["02 54 74 05 21"], page=0),
    ...                Cmp(code="41G02", name="CMP Antenne de Mer", address="7, impasse Saint Hilaire, 41500 Mer", phones=["02 54 74 05 21"], page=0))
    False
    >>> a = c("CMP des Arènes", "2 et 4, rue de Négogousses, 31000 Toulouse")
    >>> same_structure(a, c("CMP adulte", "4 Rue de Negogousses, 31100 Toulouse")), same_structure(a, c("CMP adulte", "6 Rue de Negogousses, 31100 Toulouse"))
    (True, False)
    >>> r = c("CATTP Le Patio", "75-81 boulevard Jean-Baptiste Clément, 42300 Roanne")
    >>> same_structure(r, c("CATTP Enfant", "81, boulevard Jean-Baptiste Clement, 42300 Roanne")), same_structure(r, c("CATTP", "79 bd Jean-Baptiste Clément, 42300 Roanne"))
    (True, False)
    >>> h = c("Unité Deniker, hospitalisation complète", "R andre verhaeghe, 59037 Lille")
    >>> same_structure(h, c("Unité Deniker, hospitalisation complète", "R andre verhaeghe, 59037 Lille")), same_structure(h, c("Centre d’accueil et de crise, hospitalisation complète", "R andre verhaeghe, 59037 Lille"))
    (True, False)
    """
    shared = kinds(a.name) & kinds(b.name)
    if not shared or (shared == {"hosp"} and norm(a.name) != norm(b.name)):
        return False
    if moved and shared == {"cmp"} and not all(re.search(r"\bCMP|\bCENTRE MEDICO.?PSYCHOLOGIQUE", norm(x.name)) for x in (a, b)):
        return False
    if moved and "cmp" not in shared and kinds(a.name) != kinds(b.name) and a.phones and b.phones and set(a.phones).isdisjoint(b.phones):
        return False
    place = [re.fullmatch(r"(.*)\b(\d{5})\b(.*)", norm(x.address)) for x in (a, b)]
    if not any(place):
        return False
    street, cp, town = zip(*(p.groups() if p else (norm(x.address), "", "") for p, x in zip(place, (a, b))))
    words = [set(re.findall(r"[A-Z]{4,}", x)) for x in street]
    types = {w for v in STREET_TYPES.values() for w in norm(v).split()}
    named = (words[0] & words[1]) - types
    proper = named - GENERIC_WORDS
    if not all(place):
        num = [set(re.findall(r"\d+", m.group())) if (m := re.search(NUMBERS, x)) else set() for x in street]
        if num[0] and num[1] and not num[0] & num[1]:
            return False
        return bool(proper) or bool(set(a.phones) & set(b.phones))
    num = [set(re.findall(r"\d+", m.group())) if (m := re.match(NUMBERS, x)) else set() for x in street]
    towns = sorted(re.sub(r" ?CEDEX.*", "", t).strip() for t in town)
    if cp[0] != cp[1] and (not (towns[1] + " ").startswith(towns[0] + " ") or not proper):
        return False
    if moved:
        # The street words of one address all in the other ("rue du Docteur
        # Nicole Mangin", "rue Nicole Mangin"): a single shared word is no
        # street ("30 avenue de la Marne, La Pierre Collinet" and "4 square
        # Pierre et Marie Curie", two CMPs of Meaux).
        street_kept = bool(named) and any(named == w - types for w in words)
        return street_kept or (cp[0] == cp[1] and bool(set(a.phones) & set(b.phones)))
    if num[0] and num[1]:
        return bool(num[0] & num[1])
    return bool(words[0] & words[1])


def read_finess(path: Path) -> list[dict[str, str]]:
    """The rows of paths.FINESS_FILE (fetch_finess.COLUMNS)."""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


SECTOR_CODE = r"(\d{2}|2[AB])[GI]\d{2}"


# The evidence_url of a note whose value was reported to the maintainer by
# someone working at the structure, with no public page to cite: accepted
# only where read_note_table is told so (sector_assembly.read_structure_notes,
# for phones), the note saying who reported it and when.
REPORTED = "signalement"


def read_note_table(path: Path, key_fields: tuple[str, ...], optional: tuple[str, ...] = (), reported: bool = False) -> dict[tuple[str, ...], dict[str, str]]:
    """
    The rows of a hand-written note table, each a note on one displayed
    structure with the official page behind it: data/finess-notes.csv
    (read_notes) and data/structure-notes.csv
    (sector_assembly.read_structure_notes).

    Parameters
    ----------
    path : Path
        CSV with the columns `key_fields`, note and evidence_url (and any
        other); its "code" column is a sector code.
    key_fields : tuple[str, ...]
        Columns naming the structure, e.g. ``("finess", "code")``.
    optional : tuple[str, ...]
        Columns ending the key that may be empty, e.g. ``("address",)`` to
        tell apart structures of one name only when needed.
    reported : bool
        Whether REPORTED (« signalement ») is accepted in place of an
        evidence_url.

    Returns
    -------
    dict[tuple[str, ...], dict[str, str]]
        Row by key, its note stripped, e.g. ``{("640019303", "64I03"):
        {"finess": "640019303", "code": "64I03", "note": "Unité adultes selon
        le CH de la Côte Basque (secteur 7), aussi affichée en 64G07.",
        "evidence_url": "https://..."}}``.

    Raises
    ------
    ValueError
        On a key listed twice, an empty key field, a malformed sector code,
        an empty note or an evidence_url that is not http(s) (nor REPORTED,
        when accepted).
    """
    out: dict[tuple[str, ...], dict[str, str]] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in key_fields + optional)
            if key in out:
                raise ValueError(f"{path.name}: {key} listed twice")
            if not all(r[k].strip() for k in key_fields) or not re.fullmatch(SECTOR_CODE, r["code"]):
                raise ValueError(f"{path.name}: {key} needs every key field and a sector code like 64I03")
            if not r["note"].strip() or not (r["evidence_url"].startswith(("https://", "http://")) or reported and r["evidence_url"] == REPORTED):
                raise ValueError(f"{path.name}: {key} needs a note and an http(s) evidence_url")
            out[key] = {**r, "note": r["note"].strip()}
    return out


def read_notes(path: Path) -> dict[tuple[str, str], str]:
    """
    The notes on a FINESS unit (paths.FINESS_NOTES_FILE): an official page
    places it in another sector or age, or gives another address or phone
    (the most recent official source wins: older, the page's value is the
    note; newer, see data/transcribed-cmps). The unit stays where FINESS
    puts it, with the note.

    Parameters
    ----------
    path : Path
        CSV with the columns finess, code, note, evidence_url
        (read_note_table).

    Returns
    -------
    dict[tuple[str, str], str]
        Note by (FINESS number, sector code), e.g. ``{("640019303",
        "64I03"): "Unité adultes selon le CH de la Côte Basque (secteur 7),
        aussi affichée en 64G07."}``.

    Raises
    ------
    ValueError
        As read_note_table, and on a malformed FINESS number.
    """
    out = read_note_table(path, ("finess", "code"))
    if bad := [key for key in out if not re.fullmatch(r"(\d{2}|2[AB])\d{7}", key[0])]:
        raise ValueError(f"{path.name}: {bad[0]} needs a 9-character FINESS number")
    return {key: row["note"] for key, row in out.items()}  # type: ignore[misc]


def unmatched_notes(sectors: dict[str, dict], notes: dict[tuple[str, str], str]) -> list[str]:
    """
    The notes of read_notes whose unit the build does not show in their
    sector, e.g. ``["640019303 64I03"]``, for the build to refuse: a note
    must not vanish silently when FINESS or a document changes.

    Examples
    --------
    >>> sectors = {"64I03": {"st": [{"n": "CMP d'Anglet", "note": "N° FINESS 640019303. Unité adultes."}]}}
    >>> unmatched_notes(sectors, {("640019303", "64I03"): "Unité adultes.", ("640019311", "64I03"): "Unité adultes."})
    ['640019311 64I03']
    """
    return [
        f"{finess} {code}"
        for (finess, code), note in notes.items()
        if not any(
            s.get("note", "").startswith(f"{NOTE_PREFIX} {finess}.") and note in s["note"]
            for s in sectors.get(code, {}).get("st", [])
        )
    ]


def attach(
    rows: list[dict[str, str]], entries: list[dict], codes: set[str], notes: dict[tuple[str, str], str] | None = None
) -> list[Cmp]:
    """
    The CMPs of FINESS, each with its deduced sector (module docstring).

    Parameters
    ----------
    rows : list[dict[str, str]]
        FINESS rows (read_finess).
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries), for the sectors
        of each commune ("parts" with "a" and "c") and its official name.
    codes : set[str]
        Sectors that may receive a FINESS CMP: the ANAP sectors no better
        source gives one to. A CMP of another sector is dropped.
    notes : dict[tuple[str, str], str] or None
        read_notes, added to the note of the unit in that sector.

    Returns
    -------
    list[Cmp]
        CMPs first then CATTPs, by FINESS number; "page" is the FINESS
        number, also written in the note of each CMP so that every one can be
        checked. A CMP of unknown age appears twice (adult and child sector).

    Examples
    --------
    >>> entries = [{"insee": "01053", "name": "Bourg-en-Bresse", "parts": [{"a": "01G01", "c": "01I01"}]}]
    >>> row = {"nofinesset": "010002236", "categetab": "156", "rslongue": "CMP ENFANTS-ADO BOURG", "departement": "01",
    ...        "commune": "053", "numvoie": "14", "compvoie": "", "typvoie": "R", "voie": "DE L'ECOLE", "lieuditbp": "",
    ...        "ligneacheminement": "01000 BOURG EN BRESSE", "telephone": "0474522708"}
    >>> [(c.code, c.name, c.address, c.phones) for c in attach([row], entries, {"01G01", "01I01"})]
    [('01I01', 'CMP Enfants-Ado Bourg', "14, rue de l'Ecole, 01000 Bourg-en-Bresse", ['04 74 52 27 08'])]
    >>> [(c.code, c.note) for c in attach([{**row, "rslongue": "CMP BOURG"}], entries, {"01G01", "01I01"})][0]
    ('01G01', 'N° FINESS 010002236. Secteur déduit par psymap : FINESS ne dit pas si ce lieu reçoit les adultes, les enfants ou les deux.')
    >>> [c.note for c in attach([row], entries, {"01I01"}, {("010002236", "01I01"): "Unité adultes selon le CH."})]
    ['N° FINESS 010002236. Unité adultes selon le CH.']
    """
    by_insee = {e["insee"]: e for e in entries}
    out: list[Cmp] = []
    for row in sorted(rows, key=lambda r: (r["categetab"] != CMP_CATEGORY, r["nofinesset"])):
        name = row["rslongue"] or row["rs"]
        given = SECTORS.get(row["nofinesset"])
        if PRISON.search(norm(name)) or given == "":
            continue
        commune = by_insee.get(commune_code(row))
        if code := given or explicit_code(name, row["departement"]):
            targets, note = [code], ""
        elif commune:
            kinds = [age(name)] if age(name) else ["G", "I"]
            secs = {k: {p.get("a" if k == "G" else "c") for p in commune["parts"]} - {"", None} for k in kinds}
            targets = [next(iter(s)) for s in secs.values() if len(s) == 1]
            note = "" if age(name) else NOTE_AGE
        else:
            continue
        city = commune["name"] if commune else nice(row["ligneacheminement"][6:])
        for code in targets:
            if code in codes:
                out.append(
                    Cmp(
                        code=code,
                        name=nice(name),
                        address=address(row, city),
                        phones=phone(row["telephone"]),
                        page=row["nofinesset"],
                        note=" ".join(
                            x for x in (f"{NOTE_PREFIX} {row['nofinesset']}.", note, (notes or {}).get((row["nofinesset"], code))) if x
                        ),
                        areas=[],
                    )
                )
    return out
