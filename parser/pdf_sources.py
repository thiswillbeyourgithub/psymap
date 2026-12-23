"""
The downloaded PDFs other than the Psycom guides: regional documents that
give the sectors of a commune or the CMPs of a sector outside Île-de-France.

They are downloaded at build time and checked by SHA-256 like the Psycom
guides (build_data.required_pdfs), so a new edition is never used before
being reviewed. Each one is parsed by its own module:

- "hdf-arrete" and "f2rsm-cmp": hdf_parser.py (Hauts-de-France);
- "ghr-cmp": regnier_parser.py (Ille-et-Vilaine);
- "chgm-cmp": marchant_parser.py (Toulouse, Haute-Garonne);
- "epsan-secteurs", "erstein-ppac", "erstein-pemss", "erstein-ppea",
  "hus-psy-adulte", "hus-psy-enfant": transcribed_cmps.py (Bas-Rhin, web pages);
- "passerelles83-adulte", "passerelles83-enfant": transcribed_cmps.py (Var);
- "chi-fsr-psychiatrie", "chi-fsr-femme-mere-enfant",
  "passerelles83-cmp-dracenie": transcribed_cmps.py (Var, web pages).
- "epsm56-pole-saint-ave", "epsm56-pole-vannes", "epsm56-pole-enfant":
  transcribed_cmps.py (Morbihan).
- "ch-charcot-adulte", "ch-charcot-enfant": transcribed_cmps.py (Morbihan,
  web pages).
- "ahb-cmp-pontivy", "ahb-cmp-gourin": transcribed_cmps.py (Morbihan, web
  pages).
- "ars-reunion-prs", "crc-epsm-guadeloupe": dom_tables.py (La Réunion, Guadeloupe).
- "epsm-guadeloupe-adulte", "epsm-guadeloupe-infanto": transcribed_cmps.py (Guadeloupe, web pages).
- "epsmr-livret-accueil", "chu-reunion-cmp-adultes", "chu-reunion-cmpea":
  transcribed_cmps.py (La Réunion, a PDF and web pages).
- "rouvray-consultations-2", "rouvray-consultations-3",
  "rouvray-consultations-4": transcribed_cmps.py (Seine-Maritime, web pages).
- "epsm29-*", "chu-brest-cmp", "chu-brest-psychiatrie-adulte",
  "ch-landerneau-psychiatrie": transcribed_cmps.py (Finistère, web pages).
- "epsm-metz-jury-adulte", "hem-*", "chr-cmp-*": transcribed_cmps.py (Moselle, web pages);
  "epsm-metz-jury-winnicott": same, a leaflet.
- "ch-macon-psychiatrie": transcribed_cmps.py (Saône-et-Loire, web page).
- "chartreuse-cmp-*": same, leaflets (Côte-d'Or).
- "epsm71-cmp-*", "grand-chalon-guide-sante-mentale": same (Saône-et-Loire).
- "ch-rouffach-*": same (Haut-Rhin, leaflets and a web page).
- "cpn-cmp-*", "msm-psychiatrie": same (Meurthe-et-Moselle, web pages).
- "chu-clermont-*", "sante-fr-ambert-cmp-63g02": same (Puy-de-Dôme, web pages).
- "fsjd-*", "ahb-plaquette-cmp", "bon-sauveur-cmp-*": same (Côtes-d'Armor, a web page and leaflets).
- "epsm-marne-*": same (Marne, web pages).
- "ch-montfavet-offre-adulte": same (Vaucluse, a web page).
- "chu-montpellier-secteurs": same (Hérault, a web page).
- "chu-nantes-*": same (Loire-Atlantique, web pages).
- "ch-perrens-cmp", "ch-cadillac-cmp-adultes": same (Gironde, web pages).
- "ch-belair-*": same (Ardennes, web pages).
- "ch-esquirol-consultations": same (Haute-Vienne, a web page).
- "chs-jura-cmp-*": same (Jura, web pages).
- "chu-tours-cmp-*": same (Indre-et-Loire, web pages).
- "ch-novillars-guide-partenaires": same (Doubs).
- "ch-cannes-cmp": same (Alpes-Maritimes, a web page).
- "chpl-cartes-adresses-secteurs": same (Nièvre).
- "ch-pyrenees-*": same (Pyrénées-Atlantiques, web pages).
- "ch-roanne-psychiatrie-adulte": same (Loire, a web page).
- "ch-candelie-livret-psy": same (Lot-et-Garonne, a PDF).
- "ch-saumur-psychiatrie-adulte": same (Maine-et-Loire, a web page).
- "ght-coeurgrandest-cmp-adulte": same (Haute-Marne, a web page).
- "ahbfc-annuaire-sante-mentale": same (Haute-Saône, a web page).
- "ahbfc-annuaire-aire-urbaine": same (Haute-Saône, a web page).
- "henri-ey-offre-2024": transcribed_cmps.py (Eure-et-Loir).
- "chu-nice-psychiatrie-consultation": transcribed_cmps.py (Alpes-Maritimes,
  web page).
- "ghre-cmp-adultes", "ghre-cmpea": transcribed_cmps.py (Ille-et-Vilaine,
  web pages).
- "ch-calais-cmp-adultes": transcribed_cmps.py (Pas-de-Calais, web page).
- "epsm-lm-cmp-arthur-rimbaud": transcribed_cmps.py (Nord, web page).
- "epsm-somme-cmp-vivier": transcribed_cmps.py (Somme, web page).
- "chu-dijon-cmp-beauregard": transcribed_cmps.py (Côte-d'Or, web page).
- "epsm71-annuaire": transcribed_cmps.py (Saône-et-Loire, web page).
- "chlaval-psychiatrie-adulte": transcribed_cmps.py (Mayenne, web page).
- "ch-annecy-psychiatrie-adulte": transcribed_cmps.py (Haute-Savoie, web page).
- "sante-fr-*": transcribed_cmps.py (Santé.fr fiches of one CMP each, web pages;
  keep_finess, append or first, see below).
- "ch-drome-vivarais-consultations": transcribed_cmps.py (Drôme, web page).
- "ch-mont-de-marsan-secteur-landes-sud": transcribed_cmps.py (Landes, web page, capture of a removed page).
- "arseaa-cmp-31i03": transcribed_cmps.py (Haute-Garonne, web page).
- "chgm-livret-enfants": transcribed_cmps.py (Haute-Garonne, PDF).
- "chu-toulouse-cmp-enfants": transcribed_cmps.py (Haute-Garonne, web page).
- "epsan-plaquette-i01": transcribed_cmps.py (Bas-Rhin).
- "ch-rouffach-enfants": transcribed_cmps.py (Haut-Rhin, web page).
- "chu-dijon-pedopsy", "chu-dijon-cmp-is-sur-tille": transcribed_cmps.py (Côte-d'Or, web pages).
- "ptsm21-chrm-*": transcribed_cmps.py (Côte-d'Or, web pages of the PTSM21 directory).
- "ch-nevers-psychiatrie": transcribed_cmps.py (Nièvre, web page).
- "ch-esquirol-consultations-mineurs": same (Haute-Vienne, a web page).
- "ght-coeurgrandest-cmp-enfant": same (Meuse, a web page).
- "ars-paca-esper-guide-04": guide of the ARS PACA (PDF), adult CMPs of 04G01 and 04G02 and child units of 04I01 (CH de Digne).
- "ch-ravenel-*": transcribed_cmps.py (Vosges, web pages of epsytera.fr).
- "ahb-cmpea-*": same (Côtes-d'Armor, web pages).
- "chsm-le-puy-ou-consulter": same (Haute-Loire, a web page).
- "ch-laborit-secteur-4-chatellerault": transcribed_cmps.py (Vienne, web page).
- "ch-la-valette-repertoire": transcribed_cmps.py (Creuse).
- "ch-niort-cmp-saint-maixent": transcribed_cmps.py (Deux-Sèvres, web page).
- "chu-saint-etienne-psy-gier": transcribed_cmps.py (Loire, web page).
- "unafam-herault-sectorisation": transcribed_cmps.py (Hérault, web page).
- "epsm-aube-cmp-sud": transcribed_cmps.py (Aube, web page).
- "epsm-aube-cattg-sud": transcribed_cmps.py (Aube, web page).
- "dac24-cmp-adulte-perigueux": transcribed_cmps.py (Dordogne, web page).
- "ahb-cmpea-rostrenen": transcribed_cmps.py (Côtes-d'Armor, web page).
- "ch-laborit-secteur-1-poitiers-loudun": transcribed_cmps.py (Vienne, web page, keep_finess).
- "ch-laborit-secteur-2-poitiers-civray": transcribed_cmps.py (Vienne, web page, keep_finess).
- "ch-laborit-secteur-3-poitiers-montmorillon": transcribed_cmps.py (Vienne, web page, keep_finess).
- "ptsm-doubs-annuaire-2023": transcribed_cmps.py (Doubs, CHU consultation of 25G04, p. 76).
- "vinatier-offre-de-soins-2023": transcribed_cmps.py (Rhône, adult CMPs of 69G01-G10 and G12, p. 6, keep_finess).
- "ch-beziers-livret-consultations-2025": transcribed_cmps.py (Hérault, CMP Béziers of 34G12 and 34G14, p. 14).
- "ptsm21-chrm-adultes": transcribed_cmps.py (Côte-d'Or, main adult CMP of 21G03 in Semur-en-Auxois, web page).
- "ch-redon-cmp-2021": transcribed_cmps.py (Ille-et-Vilaine, adult CMP of 35G11, web page).
- "chs-savoie-structures-2026": transcribed_cmps.py (Savoie, adult sectors and child intersecteurs, web page).
- "mazurelle-cmp-cattg-pasteur": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-cattg-hopital-de-jour-val-fleuri": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-hopital-de-jour-georges-millandy": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-cattg-toulouse-lautrec": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-cattg-hopital-de-jour-cytises": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-cattg-paul-verlaine": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-hopital-de-jour-gaston-chaissac": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-cattg-camille-claudel": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-adultes-melusine-la-chataigneraie": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-hdj-cmp-cattg-adultes-bleu-chevolleau": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-et-cattg-montaigu": transcribed_cmps.py (Vendée, web page, keep_finess).
- "mazurelle-cmp-cattg-de-chantonnay": transcribed_cmps.py (Vendée, web page, keep_finess).
- "ch-lvo-sante-mentale-2025": transcribed_cmps.py (Vendée, 85G05, web page).
- "ch-st-cyr-annuaire-2025": transcribed_cmps.py (Rhône, CH Saint-Cyr pôles G34, G35, I14, web page).
- "ch-larochelle-psychiatrie-adulte-2026", "ch-larochelle-pedopsychiatrie-2025": transcribed_cmps.py (Charente-Maritime, web pages).
- "ch-jonzac-espas": transcribed_cmps.py (Charente-Maritime, web page).
- "ch-jonzac-passerelle": transcribed_cmps.py (Charente-Maritime, web page).
- "ch-jonzac-umpe-royan": transcribed_cmps.py (Charente-Maritime, web page).
- "ch-jonzac-umpe-jonzac": transcribed_cmps.py (Charente-Maritime, web page).
- "gh-saintes-cmp-secteur-5": transcribed_cmps.py (Charente-Maritime).
- "gh-saintesangely-plaquette-secteur-4": transcribed_cmps.py (Charente-Maritime).
- "gh-saintes-pedopsychiatrie": transcribed_cmps.py (Charente-Maritime).
- "ch-ales-psychiatrie-adulte-2026", "ch-ales-psychiatrie-enfant-2026" (keep_finess): transcribed_cmps.py (Gard, web pages).
- "ch-cannes-pedopsychiatrie": transcribed_cmps.py (Alpes-Maritimes, web page).
- "ch-antibes-cmp-antibes-adulte": transcribed_cmps.py (Alpes-Maritimes, web page, keep_finess).
- "ch-antibes-cmp-vence-adulte": transcribed_cmps.py (Alpes-Maritimes, web page, keep_finess).
- "ch-antibes-cmp-valbonne-enfant": transcribed_cmps.py (Alpes-Maritimes, web page, keep_finess).
- "ch-antibes-cmp-vallauris-enfant": transcribed_cmps.py (Alpes-Maritimes, web page, keep_finess).
- "lenval-consultations-nice-ouest": transcribed_cmps.py (Alpes-Maritimes, web page).
- "lenval-consultations-nice-centre-nord": transcribed_cmps.py (Alpes-Maritimes, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp-le-vieux-village": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp-2": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-medico-psychologique": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-medico-psychologique-les-bords-du-gier": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-venissieux-st-fons": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-daction-medico-sociale-precoce-troubles-du-developpem": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-oullins": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-dyvours": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-cattp-csa-pour-adolescents-arthur-rimbaud": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-centre-de-soins-esther-bick": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-saint-fons": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-winnicott-venissieux": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-de-soins-ambulatoires-monts-du-lyonnais": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-condrieu": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-feyzin": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-cmp-les-bords-du-gier-givors": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-csa-pour-adolescents-givors": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-medico-psychologique-2": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-medico-psychologique-3": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-medico-psychologique-4": transcribed_cmps.py (Rhône, web page).
- "arhm-sjd-centre-medico-psychologique-5": transcribed_cmps.py (Rhône, web page).
- "sante-mentale-ain-nous-orienter": transcribed_cmps.py (Ain, web page, keep_finess).
- "chsm-privas-ou-consulter": transcribed_cmps.py (Ardèche, web page).
- "chsm-privas-cmp-enfants-montelimar": transcribed_cmps.py (Drôme, PDF, keep_finess).
- "ch-camille-claudel-cmp-adultes": transcribed_cmps.py (Charente, web page).
- "ch-camille-claudel-cmp-enfants": transcribed_cmps.py (Charente, web page).
- "ch-sarlat-cmp": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "cpts-viveval-parcours-sante-mentale": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "epsm74-cmp-bonneville": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-laroche": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-stjulien": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-vetraz": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-thonon": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-evian": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-cluses": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmp-sallanches": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-stjulien": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-vetraz": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-laroche": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-thonon": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-evian": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-cluses": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "epsm74-cmpi-sallanches": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "ch-annecy-pedopsychiatrie": transcribed_cmps.py (Haute-Savoie, web page, keep_finess).
- "chs-yonne-sens": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-joigny": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-st-florentin": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-toucy": transcribed_cmps.py (Yonne, web page, keep_finess: Bléneau and Charny stay in 89G03).
- "chs-yonne-avallon": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-tonnerre": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-enf-sens": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-enf-joigny": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-enf-stflorentin": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-enf-avallon": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-enf-toucy": transcribed_cmps.py (Yonne, web page).
- "chs-yonne-enf-tonnerre": transcribed_cmps.py (Yonne, web page).
- "ch-george-sand-vierzon": transcribed_cmps.py (Cher, web page, keep_finess).
- "ch-george-sand-issoudun": transcribed_cmps.py (Cher, web page, keep_finess).
- "ch-george-sand-vierzon-enf": transcribed_cmps.py (Cher, web page, keep_finess).
- "ch-george-sand-carolus": transcribed_cmps.py (Cher, web page, keep_finess).
- "nh-navarre-trouver-un-etablissement": transcribed_cmps.py (Eure, web page).
- "epsm-sarthe-cmp-saint-calais": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-conlie": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-fresnay-sur-sarthe": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-mamers": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-la-fleche": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-sable-sur-sarthe": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-frantz-fanon-allonnes": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-montval-sur-loir": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-la-ferte-bernard": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-marolles-les-braults": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-cattg-beaumont-sur-sarthe": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "chcb-cambo": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-saint-jean-pied-de-port": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-saint-jean-de-luz": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-hendaye": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-saint-palais": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "chcb-anglet": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-biarritz": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-hasparren": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-orok-bat": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "chcb-orok-bat-hdj": transcribed_cmps.py (Pyrénées-Atlantiques, web page).
- "epsylan-ou-consulter": transcribed_cmps.py (Loire-Atlantique, web page, keep_finess).
- "ch-thuir-annuaire-structures": transcribed_cmps.py (Pyrénées-Orientales, web page).
- "cesame-cmp-roi-rene": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "cesame-cmp-orgemont": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "cesame-cmp-bauge": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "cesame-cmp-saint-georges-sur-loire": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "cesame-cmp-segre": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "cesame-cmp-avrille": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "cesame-cmp-doue-en-anjou": transcribed_cmps.py (Maine-et-Loire, web page, keep_finess).
- "ch-cholet-sante-mentale-adulte": transcribed_cmps.py (Maine-et-Loire, web page).
- "ch-saumur-pedopsychiatrie": transcribed_cmps.py (Maine-et-Loire, web page).
- "ch-gdaumezon-pole-44g06", "-44g07", "-44g08": transcribed_cmps.py (Loire-Atlantique, web pages).
- "epsm-caen-annuaire-structures", "epsm-caen-pole-pedopsychiatrie": transcribed_cmps.py (Calvados, web pages).
- "bon-sauveur-alby-*", "ch-lavaur-*": transcribed_cmps.py (Tarn, web pages, one per CMP).
- "epsm-loiret-filiere-ambulatoire", "epsm-loiret-pedopsychiatrie", "ch-montargis-services": transcribed_cmps.py (Loiret, web pages).
- "fbs-manche-cmp-adultes", "fbs-manche-temps-partiel-adultes", "fbs-manche-cmp-enfants", "ch-estran-cmp-adultes-2023": transcribed_cmps.py (Manche, web pages and PDF).
- "chu-tours-cmp-psychiatrie-b", "chu-tours-cmp-chinon", "chu-tours-cmp-chic", "chu-tours-cmp-clocheville", "chic-amboise-psychiatrie-adultes": transcribed_cmps.py (Indre-et-Loire, web pages).
- "ptsm79-parcours-soin", "chnds-pedopsychiatrie": transcribed_cmps.py (Deux-Sèvres, web pages).
- "chsm-clermont-ou-consulter": transcribed_cmps.py (Puy-de-Dôme, web page).
- "ch-mont-de-marsan-secteur-landes-nord": transcribed_cmps.py (Landes, web page).
- "ch-mont-de-marsan-secteur-landes-est": transcribed_cmps.py (Landes, web page).
- "ch-mont-de-marsan-cmp-infanto-juvenile": transcribed_cmps.py (Landes, web page).
- "ch-mont-de-marsan-cmp-enfants-parentis": transcribed_cmps.py (Landes, web page).
- "ch-dax-centre-sante-mentale": transcribed_cmps.py (Landes, web page).
- "ch-dax-cmp-adultes-tyrosse": transcribed_cmps.py (Landes, web page).
- "ch-dax-cmpea-tyrosse": transcribed_cmps.py (Landes, web page).
- "unafam-gard-guide": transcribed_cmps.py (Gard, PDF guide).
- "chu-nimes-psychiatrie-enfant": transcribed_cmps.py (Gard, web page).
- "cigalieres-cmpea-le-bosquet": transcribed_cmps.py (Gard, web page).
- "ars-pdl-annuaire-acteurs-49": transcribed_cmps.py (Maine-et-Loire, PDF guide).
- "ch-moulins-yzeure-cmp-adulte-moulins": transcribed_cmps.py (Allier, web page).
- "ch-moulins-yzeure-cmp-adulte-bourbon": transcribed_cmps.py (Allier, web page).
- "ch-moulins-yzeure-cmp-adulte-saint-pourcain": transcribed_cmps.py (Allier, web page).
- "ch-vichy-cmp-vichy-ouest": transcribed_cmps.py (Allier, web page).
- "ch-vichy-cmp-vichy-est": transcribed_cmps.py (Allier, web page).
- "ch-lannemezan-ppa1-tarbes-nord-bagneres-cmp": transcribed_cmps.py (Hautes-Pyrénées, web page).
- "ch-lannemezan-ppa2-tarbes-sud-lourdes-cmp": transcribed_cmps.py (Hautes-Pyrénées, web page).
- "ch-lannemezan-ppa3-lannemezan-saint-gaudens-cmp": transcribed_cmps.py (Hautes-Pyrénées, web page).
- "ch-lannemezan-pedopsychiatrie-unites-exterieures": transcribed_cmps.py (Hautes-Pyrénées, web page).
- "ch-romorantin-cmp-adulte": transcribed_cmps.py (Loir-et-Cher, web page).
- "ch-romorantin-cmp-adolescent": transcribed_cmps.py (Loir-et-Cher, web page).
- "unafam-corse-lieux-de-soins-adultes": transcribed_cmps.py (Corse, web page).
- "unafam-corse-lieux-de-soins-jeunes": transcribed_cmps.py (Corse, web page).
- "institut-camille-miret-cmp": transcribed_cmps.py (Occitanie, web page).
- "institut-camille-miret-psychiatrie-enfant": transcribed_cmps.py (Occitanie, web page).
- "ght09-cmp-enfants-saint-girons": transcribed_cmps.py (Occitanie, web page).
- "ch-montauban-pedopsychiatrie-cmp": transcribed_cmps.py (Occitanie, web page).
- "correze-fr-cmp-tulle": transcribed_cmps.py (Corrèze, Indre, web page).
- "ch-brive-cmp-adultes": transcribed_cmps.py (Corrèze, Indre, web page).
- "mdph36-cmp-departemental-pivot-chateauroux": transcribed_cmps.py (Corrèze, Indre, web page).
- "ch-chateauroux-le-blanc-psychiatrie-infanto-juvenile": transcribed_cmps.py (Corrèze, Indre, web page).
- "ch-aurillac-cmp-intersecteur": transcribed_cmps.py (Cantal, web page).
- "ch-aurillac-psychiatrie-enfant-adolescent": transcribed_cmps.py (Cantal, web page).
- "chai-pontcharra-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-dolto-saint-martin-d-heres": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-la-mure-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-vizille-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-vif-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-saint-marcellin-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-lemperiere-fontanil-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-voiron-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-saint-laurent-du-pont-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-la-cote-saint-andre-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-tullins-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-pontcharra": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-pont-de-claix": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-tullins": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-rives": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-saint-laurent-du-pont": transcribed_cmps.py (Isère, web page, keep_finess).
- "ch-perrens-cmpea", "ch-cadillac-cmpea": transcribed_cmps.py (Gironde, web pages, keep_finess).
- "chai-crolles-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-saint-eynard-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-esclangon-fontaine-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-boris-cyrulnik-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-meylan": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-saint-ismier": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-saint-martin-d-heres": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-fontaine": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-seyssinet-pariset": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-villard-de-lans": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-echirolles": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-vizille": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-la-mure": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-bourg-d-oisans": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-saint-marcellin": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-la-cote-saint-andre": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-saint-egreve": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-cmpea-voiron": transcribed_cmps.py (Isère, web page, keep_finess).
- "chai-bourg-d-oisans-adultes": transcribed_cmps.py (Isère, web page, keep_finess).
- "epsm-sarthe-cmp-cattg-francoise-dolto-la-fleche": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-cattg-sable-sur-sarthe": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-cattg-francoise-dolto-montval-sur-loir": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-sarthe-cmp-enfants-mamers": transcribed_cmps.py (Sarthe, web page, keep_finess).
- "epsm-aube-cmp-est-bar-sur-aube": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-est-brienne-le-chateau": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-nord-adulte": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-ouest": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-la-maison-des-mots": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-pasteur-troyes": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-le-temps-du-devenir": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-aube-cmp-decouverte-du-bebe": transcribed_cmps.py (Aube, web page, keep_finess).
- "epsm-metz-jury-cmp6": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-accueil-sarrebourg": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-dieuze": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-faulquemont": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-morhange": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-boulay": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-saint-avold": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-creutzwald": transcribed_cmps.py (Moselle, web page, keep_finess).
- "epsm-metz-jury-pedopsychiatrie": transcribed_cmps.py (Moselle, web page, keep_finess).
- "lorquin-cmp-enfants-dieuze": transcribed_cmps.py (Moselle, web page, keep_finess).
- "chr-metz-thionville-cmpi": transcribed_cmps.py (Moselle, web page, keep_finess).
- "rouvray-cmp-carnot-elbeuf": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-neufchatel-adultes": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-maromme": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-elbeuf-enfants": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-oissel-enfants": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-charles-perrault": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-mosaique": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-montville-enfants": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-saint-saens-enfants": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-neufchatel-enfants": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "rouvray-cmp-plateau-enfants": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "ch-pyrenees-billere": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-mourenx": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-garlin": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-couronne-ouest": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-arudy": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-oloron": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-orthez": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-mauleon": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "montperrin-arcade": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-sainte-victoire": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-rose-des-sables": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-longarel": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-garance": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-trident": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-canourgues": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-lambesc": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-liourat": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-boetie": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "montperrin-gauguin": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "ch-arles-i11": transcribed_cmps.py (Bouches-du-Rhône, web page, keep_finess).
- "chsm-nice-ou-consulter": transcribed_cmps.py (Alpes-Maritimes, web page, keep_finess).
- "ch-montfavet-offre-enfant": transcribed_cmps.py (Vaucluse, web page, keep_finess).
- "ch-narbonne-cmp-adultes": transcribed_cmps.py (Aude, web page, keep_finess).
- "ch-narbonne-cmp-enfants": transcribed_cmps.py (Aude, web page, keep_finess).
- "ch-narbonne-cmp-adolescents": transcribed_cmps.py (Aude, web page, keep_finess).
- "chbd-cmp-chaigneau-gap": transcribed_cmps.py (Hautes-Alpes, web page, keep_finess).
- "chbd-cmp-le-club-laragne": transcribed_cmps.py (Hautes-Alpes, web page, keep_finess).
- "chbd-cmp-veynes": transcribed_cmps.py (Hautes-Alpes, web page, keep_finess).
- "chbd-cmp-petit-nice-embrun": transcribed_cmps.py (Hautes-Alpes, web page, keep_finess).
- "chbd-cmp-corto-maltese-gap": transcribed_cmps.py (Hautes-Alpes, web page.
- "chbd-cmp-doucette-gap": transcribed_cmps.py (Hautes-Alpes, web page.
- "chbd-cmp-les-isles-laragne": transcribed_cmps.py (Hautes-Alpes, web page.
- "chbd-cmp-enfants-embrun": transcribed_cmps.py (Hautes-Alpes, web page.
- "chbd-cmp-preambulle-briancon": transcribed_cmps.py (Hautes-Alpes, web page.
- "ch-beziers-pedopsychiatrie-anne-frank": transcribed_cmps.py (Hérault, web page, keep_finess).
- "ch-beziers-cmp-bedarieux": transcribed_cmps.py (Hérault, web page, keep_finess).
- "ch-pyrenees-orthez": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-mauleon": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "ch-pyrenees-cmpea-nay": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "dac24-cmp-adultes-montpon": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-mussidan": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adultes-saint-astier": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-riberac": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adultes-saint-aulaye": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adultes-brantome": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adultes-nontron": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adultes-thiviers": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adultes-excideuil": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-terrasson": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-enfants-perigueux": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adolescents-perigueux": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-enfants-nontron": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-enfants-montignac": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-enfants-excideuil": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-enfants-saint-cyprien": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adolescents-le-bugue": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac24-cmp-adolescents-thiviers": transcribed_cmps.py (Dordogne, web page, keep_finess).
- "dac33-cmp-blaye": transcribed_cmps.py (Gironde, web page, keep_finess).
- "dac33-cmp-saint-andre-de-cubzac": transcribed_cmps.py (Gironde, web page, keep_finess).
- "dac33-cmp-castillon-la-bataille": transcribed_cmps.py (Gironde, web page, keep_finess).
- "dac33-cmp-sainte-foy-la-grande": transcribed_cmps.py (Gironde, web page, keep_finess).
- "dac33-cmp-coutras": transcribed_cmps.py (Gironde, web page, keep_finess).
- "dac33-cmp-libourne": transcribed_cmps.py (Gironde, web page, keep_finess).
- "dac19-cmp-bort-les-orgues": transcribed_cmps.py (Corrèze, web page, keep_finess).
- "dac19-cmp-adultes-ussel": transcribed_cmps.py (Corrèze, web page, keep_finess).
- "dac19-cmp-adultes-merlines": transcribed_cmps.py (Corrèze, web page, keep_finess).
- "dac19-cmp-enfants-brive": transcribed_cmps.py (Corrèze, web page, keep_finess).
- "dac87-centre-proximite-saint-yrieix": transcribed_cmps.py (Haute-Vienne, web page, keep_finess).
- "dac64-cmpea-bayonne": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "dac64-cmpea-saint-jean-pied-de-port": transcribed_cmps.py (Pyrénées-Atlantiques, web page, keep_finess).
- "dac86-cmp-enfants-chatellerault": transcribed_cmps.py (Vienne, web page, keep_finess).
- "dac86-cmpea-martin-luther-king": transcribed_cmps.py (Vienne, web page, keep_finess).
- "dac86-cmpea-pre-medard": transcribed_cmps.py (Vienne, web page, keep_finess).
- "dac47-cmp-hdj-jardins-de-capel": transcribed_cmps.py (Lot-et-Garonne, web page, keep_finess).
- "fhf-*": transcribed_cmps.py (fiches of the FHF annuaire des établissements, web pages, keep_finess).
- "ghh-cmp-fecamp": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "ght-caux-psychiatrie-adulte": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "ght-caux-psychiatrie-enfant": transcribed_cmps.py (Seine-Maritime, web page, keep_finess).
- "epsm-sarthe-cmp-oyon-le-mans", "epsm-sarthe-cmp-james-pradier-le-mans", "epsm-sarthe-cmp-helene-chaigneau-le-mans": transcribed_cmps.py (Sarthe, web pages, keep_finess).
- "esmpi-psychiatrie-adulte": transcribed_cmps.py (Isère, web page, keep_finess).
- "esmpi-enfants-adolescents": transcribed_cmps.py (Isère, web page, keep_finess).
- "chu-tours-sectorisation-saint-pierre-des-corps": transcribed_cmps.py (Indre-et-Loire, web page).
- "ch-estran-psmea": transcribed_cmps.py (Manche, a leaflet, keep_finess).
- "ghrmsa-psychiatrie-adulte-extra": transcribed_cmps.py (Haut-Rhin, web page, keep_finess).
- "ghrmsa-cmp-enfants-3-11": transcribed_cmps.py (Haut-Rhin, web page, keep_finess).
- "vinatier-structures-enfants-p1", "vinatier-structures-enfants-p2": transcribed_cmps.py (Rhône, web pages, keep_finess).
- "ch-mayenne-livret-sante-mentale": transcribed_cmps.py (Mayenne, PDF).
- "ch-haut-anjou-psychiatrie": transcribed_cmps.py (Mayenne, web page, keep_finess).
- "ptsm53-*": transcribed_cmps.py (Mayenne, web pages, keep_finess for the adult ones).
- "ch-gers-carte": transcribed_cmps.py (Gers).
- "eps-roger-prevot-cmp-*": transcribed_cmps.py (Hauts-de-Seine, web pages, first).

Keeping them in one table, apart from their parsers, lets the build, the
`download` command and the tests treat every PDF the same way.

An entry can also be a web page (an hospital page listing its CMPs, see
transcribed_cmps.py). Its live copy changes at every load, so its "pinned" key is
"archive": the build downloads and checks its Wayback Machine capture, and
`check-sources` only checks that the live page still answers. The app
links it without page number (its records have page 0).

A web page giving only one structure of a sector its FINESS units list too
(a Santé.fr page of one CMP) has "keep_finess": True: the build keeps the
other FINESS units of the sector after it (build_data.py,
finess_parser.same_structure). Santé.fr fiches with the sector code in their
title or URL use this mode unless their comment says otherwise, and the
first phone of each fiche (a second one is usually the hospital
switchboard).

A web page that completes an older source of its sectors rather than
replacing it has "append": True: its CMPs come after those of the older
source, which the sector keeps citing (build_data.append_structures; the
Santé.fr fiches of the Toulouse CMPs after the 2018 Marchant leaflet). One
with "first": True puts its CMP first in a Psycom guide sector and drops
the guide's copy of it, the other structures of the guide staying listed
(the 92 and 94 guides of 2018). One with "replace": True gives all the
structures of its sectors, Île-de-France ones included, like a page outside
it (the sector pages of the GHT Psy Sud Paris replace the 2018 guides).

A web page Save Page Now could not capture yet (its rate limit, an outage)
has "archive_pending": True and no "archive" nor "pinned": its "sha256" and
local file are a direct download of the live page, its rows are checked
against that file, and the app cites it without archived copy. The live
page cannot give that file back, so a machine without it builds without it
(build_data.get_pdf). Once captured, the entry gets its "archive" and
"pinned", and the capture replaces the file and the hash: `build_data.py
archive` does both (archive.py).
"""

from __future__ import annotations

from pathlib import Path

from paths import PDF_DIR

# Downloaded documents. "archive" is a Wayback Machine copy of the same file
# (see build_data.GUIDES, checked by `check-sources`). "name" is how the web
# app cites them in its source links and footers (web/common.js pdfLink, sourcesText), where the Psycom
# guides are cited as "guide <title> <edition>". The keys are the "g" value
# of the data file records that come from them (see build_data.py).
PDF_SOURCES: dict[str, dict[str, str | bool]] = {
    "hdf-arrete": {
        "name": "arrêté ARS Hauts-de-France n°2023-76 du 26/12/2023",
        "title": "Hauts-de-France",
        "edition": "2023",
        "url": "https://www.hauts-de-france.gouv.fr/sites/default/files/contenu/telechargement/113554/849229/file/"
        "recueiln%20%C2%B0110%20du%205%20f%C3%A9vrier%202024.pdf",
        "archive": "https://web.archive.org/web/20261214113253id_/https://www.hauts-de-france.gouv.fr/sites/default/files/"
        "contenu/telechargement/113554/849229/file/recueiln%20%C2%B0110%20du%205%20f%C3%A9vrier%202024.pdf",
        "sha256": "330ef4759ac14274fb93cb8d0eb930109d8db70dd46318ebd78383dd091f9929",
        "file": "raa-hdf-2024-110.pdf",
    },
    "f2rsm-cmp": {
        "name": "annuaire des CMP des Hauts-de-France, F2RSM Psy, février 2025",
        "title": "Annuaire des CMP F2RSM Psy",
        "edition": "février 2025",
        "url": "https://www.f2rsmpsy.fr/fichs/32486.pdf",
        "archive": "https://web.archive.org/web/20251226061000id_/https://www.f2rsmpsy.fr/fichs/32486.pdf",
        "sha256": "89ec7c8f373edc569d6508faac6cab7fb6efaa78cfa7b03413b658968564081e",
        "file": "f2rsm-annuaire-cmp-2025.pdf",
    },
    "ghr-cmp": {
        "name": "« Les soins ambulatoires en psychiatrie », CH Guillaume Régnier, 02/06/2025",
        "title": "Soins ambulatoires CH Guillaume Régnier",
        "edition": "juin 2025",
        "url": "https://www.ch-guillaumeregnier.fr/data/Les_soins_ambulatoire_en_psychiatrie.pdf",
        "archive": "https://web.archive.org/web/20260306113453id_/https://www.ch-guillaumeregnier.fr/data/Les_soins_ambulatoire_en_psychiatrie.pdf",
        "sha256": "10c3480e0bd830fd3b4212821e97c00a031d000e15f5370076d68f91b351edde",
        "file": "ch-guillaume-regnier-soins-ambulatoires-2025.pdf",
    },
    # Undated leaflet: "2018" is its PDF creation date (2018-08-28), the
    # date of the sector maps published with it.
    "chgm-cmp": {
        "name": "« Psychiatrie adulte : où consulter ? », CH Gérard Marchant, 2018",
        "title": "Où consulter CH Gérard Marchant",
        "edition": "2018",
        "url": "https://www.ch-marchant.fr/automne_modules_files/pmedia/public/r36556_9_plaquette_ouconsulter_web.pdf",
        "archive": "https://web.archive.org/web/20260513104224id_/https://www.ch-marchant.fr/automne_modules_files/pmedia/public/r36556_9_plaquette_ouconsulter_web.pdf",
        "sha256": "e85c7998e2ff1fc89ed1d069142b5f65c2985da5b6f0ac6c7a9722c00bcf4082",
        "file": "ch-gerard-marchant-ou-consulter-2018.pdf",
    },
    # Web page (transcribed_cmps.py): the CMPs of the EPSAN sectors (Bas-Rhin
    # 67G01-67G08), as captured in January 2026.
    "epsan-secteurs": {
        "name": "« Les secteurs », site de l'EPSAN, janvier 2026",
        "title": "Secteurs EPSAN",
        "edition": "janvier 2026",
        "url": "https://www.ch-epsan.fr/secteurspsy.html",
        "archive": "https://web.archive.org/web/20260122095406id_/https://www.ch-epsan.fr/secteurspsy.html",
        "pinned": "archive",
        "sha256": "5d30da13c34df58339235bd5906788bcd39116ca44004faf6cacc2026ba3db1a",
        "file": "epsan-secteurs-2026.html",
    },
    "erstein-ppac": {
        "name": "« Pôle du Pays d'Alsace Centrale (PPAC) », site du CH d'Erstein, mai 2026",
        "title": "CH d'Erstein, PPAC",
        "edition": "mai 2026",
        "url": "https://www.ch-erstein.fr/le-ch-erstein/la-presentation-de-lhopital/lorganigramme-des-poles/pole-du-pays-dalsace-centrale-ppac",
        "archive": "https://web.archive.org/web/20260518071350id_/https://www.ch-erstein.fr/le-ch-erstein/la-presentation-de-lhopital/lorganigramme-des-poles/pole-du-pays-dalsace-centrale-ppac",
        "pinned": "archive",
        "sha256": "b5e71c81e86020c6301b2f085d5d8481be50f382ec9dc7f766b08cbc106fae57",
        "file": "erstein-ppac-2026.html",
    },
    "erstein-pemss": {
        "name": "« Pôle Strasbourg Eurométropole Sud (PEMSS) », site du CH d'Erstein, septembre 2026",
        "title": "CH d'Erstein, PEMSS",
        "edition": "septembre 2026",
        "url": "https://www.ch-erstein.fr/le-ch-erstein/la-presentation-de-lhopital/lorganigramme-des-poles/pole-strasbourg-eurometropole-sud-pemss",
        "archive": "https://web.archive.org/web/20260905085440id_/https://www.ch-erstein.fr/le-ch-erstein/la-presentation-de-lhopital/lorganigramme-des-poles/pole-strasbourg-eurometropole-sud-pemss",
        "pinned": "archive",
        "sha256": "44b04a1ac3230298fbb4a6e6c4d224243b28caa5b997a1b35f33226f50a8586c",
        "file": "erstein-pemss-2026.html",
    },
    "erstein-ppea": {
        "name": "« Pôle Périnatalité Enfance Adolescence (PPEA) », site du CH d'Erstein, août 2026",
        "title": "CH d'Erstein, PPEA",
        "edition": "août 2026",
        "url": "https://www.ch-erstein.fr/le-ch-erstein/la-presentation-de-lhopital/lorganigramme-des-poles/pole-perinatalite-enfance-et-adolescence-ppea",
        "archive": "https://web.archive.org/web/20260809094615id_/https://www.ch-erstein.fr/le-ch-erstein/la-presentation-de-lhopital/lorganigramme-des-poles/pole-perinatalite-enfance-et-adolescence-ppea",
        "pinned": "archive",
        "sha256": "470c0c49975aaa7fb62bff9a6d45a8dc6d9dbd8af77e702ab04a954f430a8f58",
        "file": "erstein-ppea-2026.html",
    },
    "hus-psy-adulte": {
        "name": "« Psychiatrie adulte », site des Hôpitaux universitaires de Strasbourg, août 2026",
        "title": "HUS, psychiatrie adulte",
        "edition": "août 2026",
        "url": "https://www.chru-strasbourg.fr/service/psychiatrie-pour-adulte/",
        "archive": "https://web.archive.org/web/20260807220336id_/https://www.chru-strasbourg.fr/service/psychiatrie-pour-adulte/",
        "pinned": "archive",
        "sha256": "d696b2e10f634da4328af71d4c3bdb478003cc458e6ce1df0d7de432afc30c44",
        "file": "hus-psy-adulte-2026.html",
    },
    "hus-psy-enfant": {
        "name": "« Psychiatrie de l'enfant et de l'adolescent », site des Hôpitaux universitaires de Strasbourg, septembre 2026",
        "title": "HUS, psychiatrie de l'enfant",
        "edition": "septembre 2026",
        "url": "https://www.chru-strasbourg.fr/service/psychiatrie-de-lenfant-et-de-ladolescent/",
        "archive": "https://web.archive.org/web/20260905173023id_/https://www.chru-strasbourg.fr/service/psychiatrie-de-lenfant-et-de-ladolescent/",
        "pinned": "archive",
        "sha256": "01d9d192fd94361180d00ed48797958a80e9fe5f2d9b1e6a3fbb4638bcb7fe43",
        "file": "hus-psy-enfant-2026.html",
    },
    # Repertoire of the Var mental health services (transcribed_cmps.py):
    # the CMPs of the CHITS and CHHG adult sectors (83G01-83G09), pages 52-54.
    "passerelles83-adulte": {
        "name": "« Cartographie et répertoire, secteur adulte » (V6), GCSMS Passerelles 83, août 2023",
        "title": "Répertoire adulte Passerelles 83",
        "edition": "août 2023",
        "url": "https://www.passerelles83.fr/wp-content/uploads/2023/08/CARTOGRAPHIEetREPERTOIRE-Adulte-GCSMSPASSERELLES83-V6.pdf",
        "archive": "https://web.archive.org/web/20261219033622id_/https://www.passerelles83.fr/wp-content/uploads/2023/08/CARTOGRAPHIEetREPERTOIRE-Adulte-GCSMSPASSERELLES83-V6.pdf",
        "sha256": "c326d046b4b4decc56c2cff53c4009cc1e541f17226c6b019ad4e09b45e6b3e8",
        "file": "passerelles83-adulte-2023.pdf",
    },
    # Its child and adolescent counterpart: the CMPs of the CHITS and CHHG
    # child sectors (83I01-83I03), pages 29-31.
    "passerelles83-enfant": {
        "name": "« Cartographie et répertoire, secteur enfant-adolescent » (V1), GCSMS Passerelles 83, août 2023",
        "title": "Répertoire enfant-adolescent Passerelles 83",
        "edition": "août 2023",
        "url": "https://www.passerelles83.fr/wp-content/uploads/2023/08/CARTOGRAPHIEetREPERTOIRE-EnfAdo-GCSMSPASSERELLES83-V1.pdf",
        "archive": "https://web.archive.org/web/20261219034247id_/https://www.passerelles83.fr/wp-content/uploads/2023/08/CARTOGRAPHIEetREPERTOIRE-EnfAdo-GCSMSPASSERELLES83-V1.pdf",
        "sha256": "1d3ee953cfcf14bb32fea28de317ecfb0c286b552525a2df25d01acfa9fcb6bc",
        "file": "passerelles83-enfant-2023.pdf",
    },
    # Web pages of the CHI de Fréjus Saint-Raphaël (Var 83G10, 83G11, 83I04).
    # The adult one names no sector: its CMPs are given to the sector of
    # their commune (Sainte-Maxime 83G10, Fréjus 83G11).
    "chi-fsr-psychiatrie": {
        "name": "« Psychiatrie », site du CHI de Fréjus Saint-Raphaël, juin 2026",
        "title": "CHI Fréjus Saint-Raphaël, psychiatrie",
        "edition": "juin 2026",
        "url": "https://www.chi-fsr.fr/services-de-soins/pole-psychiatrie/",
        "archive": "https://web.archive.org/web/20260607041644id_/https://www.chi-fsr.fr/services-de-soins/pole-psychiatrie/",
        "pinned": "archive",
        "sha256": "610501d90f17cabc08360ab194063c8cada2a1acc1088abbd489c8eb7dd1188e",
        "file": "chi-fsr-psychiatrie-2026.html",
    },
    "chi-fsr-femme-mere-enfant": {
        "name": "« Femme Mère Enfant » (pédopsychiatrie), site du CHI de Fréjus Saint-Raphaël, juillet 2026",
        "title": "CHI Fréjus Saint-Raphaël, pédopsychiatrie",
        "edition": "juillet 2026",
        "url": "https://www.chi-fsr.fr/services-de-soins/pole-femme-mere-enfant/",
        "archive": "https://web.archive.org/web/20260713154935id_/https://www.chi-fsr.fr/services-de-soins/pole-femme-mere-enfant/",
        "pinned": "archive",
        "sha256": "2d2562ddcd34c7f134af3dd51626cfb91dc3165174b13c518b7568ba4b81a757",
        "file": "chi-fsr-femme-mere-enfant-2026.html",
    },
    # Single adult CMP of CH de la Dracénie, given to the sector of
    # its commune (Draguignan, 83G13); 83G12 keeps its FINESS CMP at Le Luc.
    "passerelles83-cmp-dracenie": {
        "name": "« CMP Centre hospitalier de la Dracénie », site de Passerelles 83, septembre 2026",
        "title": "Passerelles 83, CMP du CH de la Dracénie",
        "edition": "septembre 2026",
        "url": "https://www.passerelles83.fr/cmp-centre-hospitalier-de-la-dracenie-2/",
        "archive": "https://web.archive.org/web/20260905140658id_/https://www.passerelles83.fr/cmp-centre-hospitalier-de-la-dracenie-2/",
        "pinned": "archive",
        "sha256": "38cf9fa6283511338eeb96d51fc43f4601facc3ff2c3aa95d8cf75e9d99857c1",
        "file": "passerelles83-cmp-dracenie-2026.html",
    },
    # EPSM Morbihan numbers its sectors apart from ANAP (Saint-Avé "G10"
    # covers communes ANAP puts in 56G05-56G07): each CMPS goes to every ANAP
    # sector holding communes it serves, with a note naming them.
    "epsm56-pole-saint-ave": {
        "name": "« Pôle Saint-Avé - Ploërmel - Locminé », fiche de pôle, EPSM Morbihan, octobre 2025",
        "title": "EPSM Morbihan, pôle Saint-Avé Ploërmel Locminé",
        "edition": "octobre 2025",
        "url": "https://www.epsm-morbihan.fr/sites/epsm-morbihan.fr/files/2025-10/03.%20Fiche%20de%20p%C3%B4le%20%20SAINT%20AVE%20PLOERMEL%20LOCMINE%20VF.pdf",
        "archive": "https://web.archive.org/web/20260217185048id_/https://www.epsm-morbihan.fr/sites/epsm-morbihan.fr/files/2025-10/03.%20Fiche%20de%20p%C3%B4le%20%20SAINT%20AVE%20PLOERMEL%20LOCMINE%20VF.pdf",
        "sha256": "f7fd2f1ebbb90df77bb4599162e127c4a46626127a3fa07c8920b5d662531351",
        "file": "epsm-morbihan-pole-saint-ave-2025.pdf",
    },
    "epsm56-pole-vannes": {
        "name": "« Pôle Vannes - Muzillac - Auray », fiche de pôle, EPSM Morbihan, juillet 2026",
        "title": "EPSM Morbihan, pôle Vannes Muzillac Auray",
        "edition": "juillet 2026",
        "url": "https://www.epsm-morbihan.fr/sites/epsm-morbihan.fr/files/2026-07/02.%20Fiche%20de%20p%C3%B4le%20%20VANNES%20MUZILLAC%20AURAY.pdf",
        "archive": "https://web.archive.org/web/20261219035259id_/https://www.epsm-morbihan.fr/sites/epsm-morbihan.fr/files/2026-07/02.%20Fiche%20de%20p%C3%B4le%20%20VANNES%20MUZILLAC%20AURAY.pdf",
        "sha256": "6219951a074b52701963944e233ddd3055966cff0691f3090cddbc78ad991dbd",
        "file": "epsm-morbihan-pole-vannes-2026.pdf",
    },
    "epsm56-pole-enfant": {
        "name": "« Pôle de psychiatrie de l'enfant et de l'adolescent », fiche de pôle, EPSM Morbihan, octobre 2025",
        "title": "EPSM Morbihan, pédopsychiatrie",
        "edition": "octobre 2025",
        "url": "https://www.epsm-morbihan.fr/sites/epsm-morbihan.fr/files/2026-07/07.%20Fiche%20de%20p%C3%B4le%20%20DE%20PSYCHIATRIE%20DE%20L%27ENFANT%20ET%20DE%20L%27ADOLESCENT%20VF-2.pdf",
        "archive": "https://web.archive.org/web/20261219035257id_/https://www.epsm-morbihan.fr/sites/epsm-morbihan.fr/files/2026-07/07.%20Fiche%20de%20p%C3%B4le%20%20DE%20PSYCHIATRIE%20DE%20L%27ENFANT%20ET%20DE%20L%27ADOLESCENT%20VF-2.pdf",
        "sha256": "85761a651b2add0d40996b9bb5dfda597673c9eb58ddb1d5e82ae518c61e3d3b",
        "file": "epsm-morbihan-pole-enfant-2025.pdf",
    },
    "ch-charcot-adulte": {
        "name": "« CMP/CATTP/HDJ », site du CH Charcot (EPSM Sud Bretagne), juin 2026",
        "title": "CH Charcot, CMP adultes",
        "edition": "juin 2026",
        "url": "https://www.ch-charcot56.fr/offre-de-soins/pole-de-psychiatrie-adulte/cmp-hdj-cattp/",
        "archive": "https://web.archive.org/web/20260608115000id_/https://www.ch-charcot56.fr/offre-de-soins/pole-de-psychiatrie-adulte/cmp-hdj-cattp/",
        "pinned": "archive",
        "sha256": "c1176afc98a9ba06940d9407030ea24517677603cfff9bffe0c8c03f01c85b5a",
        "file": "ch-charcot-adulte-2026.html",
    },
    "ch-charcot-enfant": {
        "name": "« Pôle de psychiatrie pour l'enfant et l'adolescent », site du CH Charcot (EPSM Sud Bretagne), juillet 2026",
        "title": "CH Charcot, pédopsychiatrie",
        "edition": "juillet 2026",
        "url": "https://www.ch-charcot56.fr/offre-de-soins/pole-de-psychiatrie-pour-lenfant-et-ladolescent/",
        "archive": "https://web.archive.org/web/20260713160530id_/https://www.ch-charcot56.fr/offre-de-soins/pole-de-psychiatrie-pour-lenfant-et-ladolescent/",
        "pinned": "archive",
        "sha256": "17399b3a334c31f77c79a3a3d92bdbd82779d0d0066ceaef2fb299233564a4fd",
        "file": "ch-charcot-enfant-2026.html",
    },
    "ahb-cmp-pontivy": {
        "name": "« Centre médico-psychologique Pontivy », site de l'Association hospitalière de Bretagne, avril 2024",
        "title": "AHB, CMP de Pontivy",
        "edition": "avril 2024",
        "url": "https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-adultes/centre-medico-psychologique-pontivy/",
        "archive": "https://web.archive.org/web/20240424101212id_/https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-adultes/centre-medico-psychologique-pontivy/",
        "pinned": "archive",
        "sha256": "c18c8b909857cc09a7413b47d6959d62319da08f20f0351311b07f044ee54c7f",
        "file": "ahb-cmp-pontivy-2024.html",
    },
    "ahb-cmp-gourin": {
        "name": "« Centre médico-psychologique Gourin », site de l'Association hospitalière de Bretagne, octobre 2025",
        "title": "AHB, CMP de Gourin",
        "edition": "octobre 2025",
        "url": "https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-adultes/centre-medico-psychologique-gourin/",
        "archive": "https://web.archive.org/web/20251028045857id_/https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-adultes/centre-medico-psychologique-gourin/",
        "pinned": "archive",
        "sha256": "3874df34506f1cd799eb1036cd966596054a992ba93e892a966a9bed2895acce",
        "file": "ahb-cmp-gourin-2025.html",
    },
    # The CH du Rouvray lists its CMPs over 5 pages (?page=0 to 4, shown as
    # pages 1 to 5); each CMP's own page names its sector, but splits its
    # address in fields, so the rows cite the list. Its sectors mostly follow
    # the ANAP numbering, with other boundaries: Gournay-en-Bray is G06 for
    # the CH, 76G03 on the ANAP map, so rows go by the commune of the CMP.
    "rouvray-consultations-2": {
        "name": "« Consultations de proximité » (page 2 sur 5), site du Centre hospitalier du Rouvray, décembre 2026",
        "title": "CH du Rouvray, consultations de proximité (page 2)",
        "edition": "décembre 2026",
        "url": "https://www.ch-lerouvray.fr/usagers-familles/consultations-de-proximite?page=1",
        "archive": "https://web.archive.org/web/20261219040917id_/https://www.ch-lerouvray.fr/usagers-familles/consultations-de-proximite?page=1",
        "pinned": "archive",
        "sha256": "4e736f2390b3e99649925b262b897baf2a30238e0e66ff26848c2fb59b7b5fb0",
        "file": "rouvray-consultations-2-2026.html",
    },
    "rouvray-consultations-3": {
        "name": "« Consultations de proximité » (page 3 sur 5), site du Centre hospitalier du Rouvray, décembre 2026",
        "title": "CH du Rouvray, consultations de proximité (page 3)",
        "edition": "décembre 2026",
        "url": "https://www.ch-lerouvray.fr/usagers-familles/consultations-de-proximite?page=2",
        "archive": "https://web.archive.org/web/20261219040916id_/https://www.ch-lerouvray.fr/usagers-familles/consultations-de-proximite?page=2",
        "pinned": "archive",
        "sha256": "8c742e133b3933190208251f4b188b09bbdb7c80c70624fafafb0ec2c73e0f1b",
        "file": "rouvray-consultations-3-2026.html",
    },
    "rouvray-consultations-4": {
        "name": "« Consultations de proximité » (page 4 sur 5), site du Centre hospitalier du Rouvray, décembre 2026",
        "title": "CH du Rouvray, consultations de proximité (page 4)",
        "edition": "décembre 2026",
        "url": "https://www.ch-lerouvray.fr/usagers-familles/consultations-de-proximite?page=3",
        "archive": "https://web.archive.org/web/20261219040917id_/https://www.ch-lerouvray.fr/usagers-familles/consultations-de-proximite?page=3",
        "pinned": "archive",
        "sha256": "3b7bb42be2c13f693b2b6a9a85c1d418876bdbcc87c1269f6a6f38b08c2033c0",
        "file": "rouvray-consultations-4-2026.html",
    },
    # Finistère: the EPSM du Finistère Sud has one page per CMP, the CHU de
    # Brest one list of its adult CMPs plus a page of its sectors, the CH de
    # Landerneau one page for its sector 13. The EPSM numbers its adult
    # sectors G89 (pôle 1, the 29G08 and 29G09 of the ANAP map merged), G10
    # and G11, so rows go by the commune of the CMP; Quimper is split between
    # the four of them.
    "epsm29-cmp-douarnenez": {
        "name": "Page « CMP Douarnenez », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Douarnenez",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-douarnenez/",
        "archive": "https://web.archive.org/web/20261219042047id_/https://www.epsm-quimper.fr/etablissement/cmp-douarnenez/",
        "pinned": "archive",
        "sha256": "e0fe8a85acdb9f3c2e80406428a6bc3ecc636aee6211bdf5e8cdee8bc311bfe0",
        "file": "epsm29-cmp-douarnenez-2026.html",
    },
    "epsm29-cmp-audierne": {
        "name": "Page « CMP Audierne », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Audierne",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-audierne-antenne/",
        "archive": "https://web.archive.org/web/20261219042115id_/https://www.epsm-quimper.fr/etablissement/cmp-audierne-antenne/",
        "pinned": "archive",
        "sha256": "b09df2cf1d8e50237e2367622cb3ded08e30c2d0a3fc62f8ef3edbf1e0a72ff8",
        "file": "epsm29-cmp-audierne-2026.html",
    },
    "epsm29-cmp-briec-chateaulin": {
        "name": "Page « CMP Briec - Châteaulin », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Briec - Châteaulin",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/camp-briec-chateaulin/",
        "archive": "https://web.archive.org/web/20261219042113id_/https://www.epsm-quimper.fr/etablissement/camp-briec-chateaulin/",
        "pinned": "archive",
        "sha256": "c7864c804a5bf127a8bcbf18cfbe816a4ecd27c78903672b90121c0d46666d10",
        "file": "epsm29-cmp-briec-chateaulin-2026.html",
    },
    "epsm29-cmp-kerarthur": {
        "name": "Page « CMP Kerarthur - Pont-l'Abbé », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Kerarthur - Pont-l'Abbé",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-kerarthur/",
        "archive": "https://web.archive.org/web/20261219042113id_/https://www.epsm-quimper.fr/etablissement/cmp-kerarthur/",
        "pinned": "archive",
        "sha256": "502806dd69c56aa99306ed85d39c818f909841da0a6cd36761bddc5a094f5ac3",
        "file": "epsm29-cmp-kerarthur-2026.html",
    },
    "epsm29-cmp-lidaps": {
        "name": "Page « CMP Le Lidaps - Concarneau », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Le Lidaps - Concarneau",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/lidaps-concarneau/",
        "archive": "https://web.archive.org/web/20261219042208id_/https://www.epsm-quimper.fr/etablissement/lidaps-concarneau/",
        "pinned": "archive",
        "sha256": "84667992f229e2c4d74caa591dd2ff14a52ed74fa8911d1999b40b8802e9ac57",
        "file": "epsm29-cmp-lidaps-2026.html",
    },
    "epsm29-cmp-hippodrome": {
        "name": "Page « CMP de l'Hippodrome - Quimper », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP de l'Hippodrome - Quimper",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-de-lhippodrome/",
        "archive": "https://web.archive.org/web/20261219042209id_/https://www.epsm-quimper.fr/etablissement/cmp-de-lhippodrome/",
        "pinned": "archive",
        "sha256": "420783fbb4f25932b4875c38a856f99ce7e5e9f0ec8ea17b81948e22b43e4802",
        "file": "epsm29-cmp-hippodrome-2026.html",
    },
    "epsm29-cmp-antonin-artaud": {
        "name": "Page « CMP Antonin Artaud - Quimper », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Antonin Artaud - Quimper",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-antonin-artaud/",
        "archive": "https://web.archive.org/web/20261219042207id_/https://www.epsm-quimper.fr/etablissement/cmp-antonin-artaud/",
        "pinned": "archive",
        "sha256": "831cbc49824d84f4ab357a2c1febbfbbd6b5a7f68ca073e65b9a90372879c467",
        "file": "epsm29-cmp-antonin-artaud-2026.html",
    },
    "epsm29-cmp-roger-gentis": {
        "name": "Page « CMP Roger Gentis - Quimper », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMP Roger Gentis - Quimper",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-roger-gentis/",
        "archive": "https://web.archive.org/web/20261219042437id_/https://www.epsm-quimper.fr/etablissement/cmp-roger-gentis/",
        "pinned": "archive",
        "sha256": "96c2e2ab283af3c96e089899b28dd962f8c2d28b798a0eb5d8fd2fcea899ed56",
        "file": "epsm29-cmp-roger-gentis-2026.html",
    },
    "epsm29-cmpi-audierne": {
        "name": "Page « CMPI Audierne », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMPI Audierne",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmpi-audierne/",
        "archive": "https://web.archive.org/web/20261219042311id_/https://www.epsm-quimper.fr/etablissement/cmpi-audierne/",
        "pinned": "archive",
        "sha256": "da608ac192de700758eef40ea415b7486ce0a513a9f0588ddab1f8f8e83ec579",
        "file": "epsm29-cmpi-audierne-2026.html",
    },
    "epsm29-cmpi-ty-carre": {
        "name": "Page « CMPI Ty Carré Châteaulin », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMPI Ty Carré Châteaulin",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-ty-carre/",
        "archive": "https://web.archive.org/web/20261219042413id_/https://www.epsm-quimper.fr/etablissement/cmp-ty-carre/",
        "pinned": "archive",
        "sha256": "d1b105372bb3b0512706f9b4a12fee89f9b48276ced4ca284043787c221d8749",
        "file": "epsm29-cmpi-ty-carre-2026.html",
    },
    "epsm29-cmpi-quimper": {
        "name": "Page « CMPI Quimper », site de l'EPSM du Finistère Sud, décembre 2026",
        "title": "EPSM du Finistère Sud, CMPI Quimper",
        "edition": "décembre 2026",
        "url": "https://www.epsm-quimper.fr/etablissement/cmp-quimper-1/",
        "archive": "https://web.archive.org/web/20261219042310id_/https://www.epsm-quimper.fr/etablissement/cmp-quimper-1/",
        "pinned": "archive",
        "sha256": "81437b57cb54bf846a611962b19fa3673d21b60923bab46452bdbf4ecbcca408",
        "file": "epsm29-cmpi-quimper-2026.html",
    },
    "chu-brest-cmp": {
        "name": "Page « Centre Médico Psychologique (CMP) », site du CHU de Brest, décembre 2026",
        "title": "CHU de Brest, Centre Médico Psychologique (CMP)",
        "edition": "décembre 2026",
        "url": "https://www.chu-brest.fr/notre-offre-de-soin/centre-medico-psychologique-cmp",
        "archive": "https://web.archive.org/web/20261219042309id_/https://www.chu-brest.fr/notre-offre-de-soin/centre-medico-psychologique-cmp",
        "pinned": "archive",
        "sha256": "b2b3c1314db092cfbbdce43fa3b5494bd0c4c49bdaad5844c695ce7803d1147f",
        "file": "chu-brest-cmp-2026.html",
    },
    "chu-brest-psychiatrie-adulte": {
        "name": "Page « Psychiatrie de l'adulte », site du CHU de Brest, décembre 2026",
        "title": "CHU de Brest, Psychiatrie de l'adulte",
        "edition": "décembre 2026",
        "url": "https://www.chu-brest.fr/notre-offre-de-soin/psychiatrie-de-ladulte",
        "archive": "https://web.archive.org/web/20261219042501id_/https://www.chu-brest.fr/notre-offre-de-soin/psychiatrie-de-ladulte",
        "pinned": "archive",
        "sha256": "47ea945c4d84b1dc7eab54a709418d737cee878c978d70cd8e66829da1e81afd",
        "file": "chu-brest-psychiatrie-adulte-2026.html",
    },
    "ch-landerneau-psychiatrie": {
        "name": "Page « Psychiatrie », site du Centre hospitalier de Landerneau, décembre 2026",
        "title": "Centre hospitalier de Landerneau, Psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.hopital-landerneau.fr/notre-offre-de-soin/psychiatrie",
        "archive": "https://web.archive.org/web/20261219042519id_/https://www.hopital-landerneau.fr/notre-offre-de-soin/psychiatrie",
        "pinned": "archive",
        "sha256": "07d341ce0cca73fa6b275c4e258e1ca4931bb4b502959c76b4e21cbfa66e662f",
        "file": "ch-landerneau-psychiatrie-2026.html",
    },
    # Its CMP1 to CMP4 serve the sectors 57G01 to 57G04 and Fameck and
    # Clouange 57G05: the EPSM's commune-to-CMP table (www.epsm-metz-jury.fr
    # /wp-content/uploads/2023/10/recherche_CMP_v1_042020.xlsx, a 2020
    # working document) puts 54 of the 55 communes of its "CMP 1" in the
    # ANAP 57G01, 9 of 15 of "CMP 2" in 57G02 (the others in 57G05, since
    # given their own CMPs), 19 of 24 of "CMP 3" in 57G03, 34 of 35 of
    # "CMP 4" in 57G04 and all of "CMP 5" in 57G05. Its CMP Hayange serves
    # 57G06, which the ANAP gives to the CHR Metz-Thionville: left out.
    "epsm-metz-jury-adulte": {
        "name": "Page « Psychiatrie adulte », site de l'EPSM Metz-Jury, juin 2026",
        "title": "EPSM Metz-Jury, Psychiatrie adulte",
        "edition": "juin 2026",
        "url": "https://www.epsm-metz-jury.fr/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20260612014831id_/https://www.epsm-metz-jury.fr/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "75f129517787f7c1a39f60ac446a09ec27642f37bb0544e6f5508ee1d1e5d8eb",
        "file": "epsm-metz-jury-psychiatrie-adulte-2026.html",
    },
    # The Hôpitaux de l'Est Mosellan (CHS de Sarreguemines) name their adult
    # CMPs by town: Bitche 57G10, Freyming 57G11, Forbach 57G12 and
    # Sarreguemines 57G13, the main town of each ANAP sector. None names
    # 57G14 (Sarralbe, Puttelange). Their 3 child CMPs serve 57I04.
    "hem-cmp-sarreguemines": {
        "name": "Page « CMP Sarreguemines », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP Sarreguemines",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-sarreguemines/",
        "archive": "https://web.archive.org/web/20261219044357id_/https://hopitaux-est-mosellan.fr/service/cmp-sarreguemines/",
        "pinned": "archive",
        "sha256": "bd29dedae947e7e8a644ff02874ef1df5c2cf31b5c8736b224b6c69cec8f8566",
        "file": "hem-cmp-sarreguemines-2026.html",
    },
    "hem-cmp-bitche": {
        "name": "Page « CMP Bitche », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP Bitche",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-bitche-2/",
        "archive": "https://web.archive.org/web/20261219044357id_/https://hopitaux-est-mosellan.fr/service/cmp-bitche-2/",
        "pinned": "archive",
        "sha256": "f9a665f134ea3fd1bd89988c6a4d7895617a0eb52f317580794410b240259047",
        "file": "hem-cmp-bitche-2026.html",
    },
    "hem-cmp-forbach": {
        "name": "Page « CMP de Forbach », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP de Forbach",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-de-forbach/",
        "archive": "https://web.archive.org/web/20261219044357id_/https://hopitaux-est-mosellan.fr/service/cmp-de-forbach/",
        "pinned": "archive",
        "sha256": "fb48fb9de7e069382b580a617bc6d7d4424651d3b18a0605ae029abf4b2daefc",
        "file": "hem-cmp-forbach-2026.html",
    },
    "hem-cmp-freyming": {
        "name": "Page « CMP de Freyming », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP de Freyming",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-de-freyming/",
        "archive": "https://web.archive.org/web/20261219044415id_/https://hopitaux-est-mosellan.fr/service/cmp-de-freyming/",
        "pinned": "archive",
        "sha256": "b882efbcf18a594e9fec09a5b9ab477fa9097b5539b8ed1cc32f946ee03df7fc",
        "file": "hem-cmp-freyming-2026.html",
    },
    "hem-cmpi-sarreguemines": {
        "name": "Page « CMP Sarreguemines La Canopée », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP Sarreguemines La Canopée",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-sarreguemines-la-canopee/",
        "archive": "https://web.archive.org/web/20261219044512id_/https://hopitaux-est-mosellan.fr/service/cmp-sarreguemines-la-canopee/",
        "pinned": "archive",
        "sha256": "1cf4c844eca21b2db1c95ab9a3d23af1a46fda4e6bac76bda166f289a8ad9df9",
        "file": "hem-cmpi-sarreguemines-2026.html",
    },
    "hem-cmpi-bitche": {
        "name": "Page « CMP Bitche- Infanto-Juvénile », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP Bitche- Infanto-Juvénile",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-bitche/",
        "archive": "https://web.archive.org/web/20261219044415id_/https://hopitaux-est-mosellan.fr/service/cmp-bitche/",
        "pinned": "archive",
        "sha256": "bdc749488d3a7b00b2edc736d7f35995fb224710b48e857b2c738cdf119b7f20",
        "file": "hem-cmpi-bitche-2026.html",
    },
    "hem-cmpi-forbach-freyming": {
        "name": "Page « CMP Inter secteur Forbach/ Freyming », site des Hôpitaux de l'Est Mosellan, décembre 2026",
        "title": "Hôpitaux de l'Est Mosellan, CMP Inter secteur Forbach/ Freyming",
        "edition": "décembre 2026",
        "url": "https://hopitaux-est-mosellan.fr/service/cmp-inter-secteur-forbach-freyming/",
        "archive": "https://web.archive.org/web/20261219044415id_/https://hopitaux-est-mosellan.fr/service/cmp-inter-secteur-forbach-freyming/",
        "pinned": "archive",
        "sha256": "e90c098780daf4ae9794b90d2188bac3d32906a9421df7543de226f095b18fd9",
        "file": "hem-cmpi-forbach-freyming-2026.html",
    },
    # Its commune list (Thionville, Terville, Audun-le-Tiche...) is ANAP 57G16.
    "chr-cmp-1er-secteur-thionville": {
        "name": "Page « Centre médico-psychologique 1er secteur Thionville », site du CHR Metz-Thionville, décembre 2026",
        "title": "CHR Metz-Thionville, Centre médico-psychologique 1er secteur Thionville",
        "edition": "décembre 2026",
        "url": "https://chr-metz-thionville.fr/offre-de-soins/pole-psychiatrie-psychotherapie-sante-mentale/centre-medico-psychologique-1er-secteur-thionville/",
        "archive": "https://web.archive.org/web/20261219044911id_/https://chr-metz-thionville.fr/offre-de-soins/pole-psychiatrie-psychotherapie-sante-mentale/centre-medico-psychologique-1er-secteur-thionville/",
        "pinned": "archive",
        "sha256": "dc5b7682a44fcd39ead380e42e2b90acb9b1838429e8b3a9cd9a2f4d12c09b41",
        "file": "chr-cmp-1er-secteur-thionville-2026.html",
    },
    # Its commune list (Yutz, Guénange, Bouzonville, Cattenom...) is ANAP 57G17; FINESS put this CMP under 57G16.
    "chr-cmp-2e-secteur-thionville": {
        "name": "Page « Centre médico-psychologique 2e secteur Thionville », site du CHR Metz-Thionville, décembre 2026",
        "title": "CHR Metz-Thionville, Centre médico-psychologique 2e secteur Thionville",
        "edition": "décembre 2026",
        "url": "https://chr-metz-thionville.fr/offre-de-soins/pole-psychiatrie-psychotherapie-sante-mentale/centre-medico-psychologique-2e-secteur-thionville/",
        "archive": "https://web.archive.org/web/20261219044909id_/https://chr-metz-thionville.fr/offre-de-soins/pole-psychiatrie-psychotherapie-sante-mentale/centre-medico-psychologique-2e-secteur-thionville/",
        "pinned": "archive",
        "sha256": "0b335a82482f3d3f6ca5cb474bdff574c93a6e8a1e0bdac4b265ce7dde40264c",
        "file": "chr-cmp-2e-secteur-thionville-2026.html",
    },
    # "Le CMP est sectorisé sur une zone centrée sur Metz et les 110
    # communes aux environs": ANAP 57I01 (Metz and 115 communes), not 57I02
    # (33 communes, CMP of Hagondange).
    "epsm-metz-jury-winnicott": {
        "name": "Plaquette « Centre psychothérapique Winnicott », EPSM Metz-Jury, août 2023",
        "title": "EPSM Metz-Jury, Centre psychothérapique Winnicott",
        "edition": "août 2023",
        "url": "https://www.epsm-metz-jury.fr/wp-content/uploads/Copie-de-Centre-psychotherapie-Winnicott.pdf",
        "archive": "https://web.archive.org/web/20261219045247id_/https://www.epsm-metz-jury.fr/wp-content/uploads/Copie-de-Centre-psychotherapie-Winnicott.pdf",
        "sha256": "dc61ee7f60bd0ab8d5cdc35f7ed9e04b32369179349b79e5e315740de51c8a06",
        "file": "epsm-metz-jury-winnicott-2023.pdf",
    },
    # The page names no sector; the CH's job profile of August 2022
    # (https://www.ch-macon.fr/wp-content/uploads/2023/03/Psychiatrie-CMP-Hotel-Dieu.pdf,
    # archived web.archive.org/web/20240703175849id_/...) does: "2 Centres de
    # Santé Mentale (CMP et CATTP), l'un à Mâcon (71G06 et 71G07), l'autre à
    # Paray-le-Monial (71G08)".
    "ch-macon-psychiatrie": {
        "name": "Page « Psychiatrie », site du Centre hospitalier de Mâcon, décembre 2026",
        "title": "CH de Mâcon, Psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.ch-macon.fr/patients-usagers/services/psychiatrie/",
        "archive": "https://web.archive.org/web/20261219045813id_/https://www.ch-macon.fr/patients-usagers/services/psychiatrie/",
        "pinned": "archive",
        "sha256": "acfe2ae4702537f4af412bde8ada9c3410dd36e90f242143b16abc44439e45c0",
        "file": "ch-macon-psychiatrie-2026.html",
    },
    # The leaflets of the CH La Chartreuse name no sector code (Auxonne
    # says "secteur 7"); the PTSM21 map of May 2022
    # (https://www.ptsm21.fr/wp-content/uploads/2022/10/Cartographie-offre-de-soins-en-Psychiatrie-Adultes-GHT_Mai-2022.pdf)
    # gives each CMP its sector: Coteaux du Suzon 2, Chenôve and Quetigny
    # 4, Carnot 5, Beaune 6, Seurre, Auxonne and Longvic 7.
    "chartreuse-cmp-coteaux-suzon": {
        "name": "Plaquette « CMP/CATTG/HDJ Coteaux du Suzon », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG/HDJ Coteaux du Suzon",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/07/Plaquette_CMP_CATTG_HDJ_Coteaux_Suzon_2026.pdf",
        "archive": "https://web.archive.org/web/20260812030532id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/07/Plaquette_CMP_CATTG_HDJ_Coteaux_Suzon_2026.pdf",
        "sha256": "aa0d21e4eedc3c61eeeb8e1339b0a514a10601333f1a006fc8dcdde258bcfd06",
        "file": "chartreuse-cmp-coteaux-suzon-2026.pdf",
    },
    "chartreuse-cmp-quetigny": {
        "name": "Plaquette « CMP de Quetigny », CH La Chartreuse (Dijon), 2023",
        "title": "CH La Chartreuse, CMP de Quetigny",
        "edition": "2023",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2022/11/Plaquette_CMP_Quetigny_2023.pdf",
        "archive": "https://web.archive.org/web/20261219050210id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2022/11/Plaquette_CMP_Quetigny_2023.pdf",
        "sha256": "8f1d2a05a19185bcce360d07340727263d76d3f6971c0538d8fe5db8c091371c",
        "file": "chartreuse-cmp-quetigny-2023.pdf",
    },
    "chartreuse-cmp-chenove": {
        "name": "Plaquette « CMP/CATTG/HDJ de Chenôve », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG/HDJ de Chenôve",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Chenove_2026.pdf",
        "archive": "https://web.archive.org/web/20260414034324id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Chenove_2026.pdf",
        "sha256": "c952eb52b625a18639adad7c226403d8b7e945abfbc49c4f861a74c94eacb1f9",
        "file": "chartreuse-cmp-chenove-2026.pdf",
    },
    "chartreuse-cmp-carnot": {
        "name": "Plaquette « CMP/CATTG Carnot », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG Carnot",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Carnot_2026.pdf",
        "archive": "https://web.archive.org/web/20260414021535id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Carnot_2026.pdf",
        "sha256": "e511f3aace805d58c9a27b9b5dae153bf24032a969d2fffa1d339fa98e37a528",
        "file": "chartreuse-cmp-carnot-2026.pdf",
    },
    "chartreuse-cmp-beaune": {
        "name": "Plaquette « CMP/CATTG Beaune Madeleine », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG Beaune Madeleine",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Beaune_2026.pdf",
        "archive": "https://web.archive.org/web/20260414021032id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Beaune_2026.pdf",
        "sha256": "bd908b68a323251035a1da4c539d4980f1d026fe0773d1d6cc11740ec76bd6a0",
        "file": "chartreuse-cmp-beaune-2026.pdf",
    },
    "chartreuse-cmp-auxonne": {
        "name": "Plaquette « CMP/CATTG/HDJ d'Auxonne », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG/HDJ d'Auxonne",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Auxonne_2026.pdf",
        "archive": "https://web.archive.org/web/20260414021335id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Auxonne_2026.pdf",
        "sha256": "b4d9471d829bcf55bfec2485d0453ec44fa3c45a41f79b351b846f498c86a75d",
        "file": "chartreuse-cmp-auxonne-2026.pdf",
    },
    "chartreuse-cmp-seurre": {
        "name": "Plaquette « CMP/CATTG de Seurre », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG de Seurre",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Seurre_2026.pdf",
        "archive": "https://web.archive.org/web/20260414030514id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Seurre_2026.pdf",
        "sha256": "f8f9ddba3f3a4400481c3d8c1e15294391adfed179c3325111ce5d3ca2af20e4",
        "file": "chartreuse-cmp-seurre-2026.pdf",
    },
    "chartreuse-cmp-longvic": {
        "name": "Plaquette « CMP/CATTG/HDJ Marco Cavallo de Longvic », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG/HDJ Marco Cavallo de Longvic",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Longvic_Marco_Cavallo_2026.pdf",
        "archive": "https://web.archive.org/web/20260414032949id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Longvic_Marco_Cavallo_2026.pdf",
        "sha256": "68a47ae42f27789a1b2dbd8ca3c55613f434e94336886b8dd261eec6122ffa03",
        "file": "chartreuse-cmp-longvic-2026.pdf",
    },
    # epsm71.fr answers 403 to scripts: both leaflets are pinned to their
    # capture. Their commune lists match ANAP 71G05 (Autun) and 71G04 plus
    # the Bresse communes of 71G01 (Louhans).
    "epsm71-cmp-autun": {
        "name": "Plaquette « CMP Adultes et CATTP La Nacelle, Autun », EPSM de Saône-et-Loire, février 2024",
        "title": "EPSM 71, CMP et CATTP d'Autun",
        "edition": "février 2024",
        "url": "https://www.epsm71.fr/wp-content/uploads/2019/09/Plaquette_Autun-CMP-CATTP_Fevrier2024.pdf",
        "archive": "https://web.archive.org/web/20250623005251id_/https://www.epsm71.fr/wp-content/uploads/2019/09/Plaquette_Autun-CMP-CATTP_Fevrier2024.pdf",
        "pinned": "archive",
        "sha256": "cd4a8afa05e4dec311623ca323bb47fa63a0a79d89736ffb7f00e7e1dfb1864f",
        "file": "epsm71-cmp-autun-2024.pdf",
    },
    "epsm71-cmp-louhans": {
        "name": "Plaquette « CMP et CATTP de Louhans », EPSM de Saône-et-Loire, janvier 2024",
        "title": "EPSM 71, CMP et CATTP de Louhans",
        "edition": "janvier 2024",
        "url": "https://www.epsm71.fr/wp-content/uploads/2022/06/Plaquette_Louhans-CMP-CATTP_Louhans2024.pdf",
        "archive": "https://web.archive.org/web/20250623005351id_/https://www.epsm71.fr/wp-content/uploads/2022/06/Plaquette_Louhans-CMP-CATTP_Louhans2024.pdf",
        "pinned": "archive",
        "sha256": "f6f1820404e3268a5a174009ddf6acc20f414c7b920acdc8c139a6633171cfdc",
        "file": "epsm71-cmp-louhans-2024.pdf",
    },
    # The CMP du Chalonnais serves "Grand Chalon, cantons de Buxy, Givry,
    # Saint-Gengoux-le-National...": Chalon-sur-Saône is split between ANAP
    # 71G01 and 71G02, so it is listed under both.
    "grand-chalon-guide-sante-mentale": {
        "name": "Guide pratique de la santé mentale du Grand Chalon, 2026",
        "title": "Grand Chalon, Guide pratique de la santé mentale",
        "edition": "2026",
        "url": "https://www.legrandchalon.fr/app/uploads/1/2026/09/Guide-Pratique-Sante-Mentale-Grand-chalon-2026.pdf",
        "archive": "https://web.archive.org/web/20261219051050id_/https://www.legrandchalon.fr/app/uploads/1/2026/09/Guide-Pratique-Sante-Mentale-Grand-chalon-2026.pdf",
        "sha256": "8e6b806532fee19635f600c25b4d07289e3adadd517936e1ae001ba1a2c54156",
        "file": "grand-chalon-guide-sante-mentale-2026.pdf",
    },
    # Each leaflet of the CH de Rouffach covers a pole of two sectors. A
    # CMP goes to the sector of its town in the ANAP map (Munster and
    # Rouffach 68G02, Ensisheim 68G03, Guebwiller and Pfastatt 68G04,
    # Thann and Masevaux 68G05, Kingersheim 68G09), the CMP of Colmar to
    # both 68G02 and 68G03 (Colmar is split). In Mulhouse, the mail
    # addresses "ctj.mulhouse.s9" and "kingersheim.s9" put the quai
    # d'Isly centre in 68G09, which leaves the Terrasses du Miroir to 68G08.
    "ch-rouffach-pole-2-3": {
        "name": "Plaquette « Pôle d'activité clinique 2/3 », CH de Rouffach, juin 2023",
        "title": "CH de Rouffach, pôle 2/3",
        "edition": "juin 2023",
        "url": "https://www.ch-rouffach.fr/wp-content/uploads/2024/01/PL-COM-35-pole-2_3.pdf",
        "archive": "https://web.archive.org/web/20261219051429id_/https://www.ch-rouffach.fr/wp-content/uploads/2024/01/PL-COM-35-pole-2_3.pdf",
        "sha256": "29a8323e8000c6a53f380efa8b8ab5b005bdd0de6b0449df4a962261a3ab681a",
        "file": "ch-rouffach-pole-2-3-2023.pdf",
    },
    # Pole 4/5: "Centre médico-psychologique (CMP) [...] Localisation :
    # Rouffach (Centre hospitalier), Guebwiller, Pfastatt, Thann, Masevaux"
    # (page 1); the addresses on page 2 are those of the day centres.
    "ch-rouffach-pole-4-5": {
        "name": "Plaquette « Pôle Lauch-Thur-Doller », CH de Rouffach, juillet 2024",
        "title": "CH de Rouffach, pôle Lauch-Thur-Doller",
        "edition": "juillet 2024",
        "url": "https://www.ch-rouffach.fr/wp-content/uploads/2024/07/2024_0731_carteo_poleLTD.pdf",
        "archive": "https://web.archive.org/web/20261219051430id_/https://www.ch-rouffach.fr/wp-content/uploads/2024/07/2024_0731_carteo_poleLTD.pdf",
        "sha256": "4066d7d6eb7c52189f02fafc24bca076da482749d85f63275c853d86af8789c9",
        "file": "ch-rouffach-pole-4-5-2024.pdf",
    },
    "ch-rouffach-pole-8-9": {
        "name": "Plaquette « Pôle d'activité clinique 8/9 », CH de Rouffach, août 2025",
        "title": "CH de Rouffach, pôle 8/9",
        "edition": "août 2025",
        "url": "https://www.ch-rouffach.fr/wp-content/uploads/2025/12/CH_Rouffach-pole-8-9_2025.pdf",
        "archive": "https://web.archive.org/web/20261219051430id_/https://www.ch-rouffach.fr/wp-content/uploads/2025/12/CH_Rouffach-pole-8-9_2025.pdf",
        "sha256": "5d8a18b712bc5750c2839738d8cb719396bee43d7a487e2478d6e89f824e973a",
        "file": "ch-rouffach-pole-8-9-2025.pdf",
    },
    "ch-rouffach-secteur-g10": {
        "name": "Page « CM Roggenberg Altkirch 10 », site du CH de Rouffach, décembre 2026",
        "title": "CH de Rouffach, secteur G10",
        "edition": "décembre 2026",
        "url": "https://www.ch-rouffach.fr/cm-roggenberg-altkirch-10/",
        "archive": "https://web.archive.org/web/20261219051433id_/https://www.ch-rouffach.fr/cm-roggenberg-altkirch-10/",
        "pinned": "archive",
        "sha256": "8b66df8524f345b8422f7cf5c59cbfc9191588e618832934b0d31438f32902d6",
        "file": "ch-rouffach-secteur-g10-2026.html",
    },
    # Meurthe-et-Moselle, Centre Psychothérapique de Nancy (epsytera.fr). The
    # CMP pages name their territory but not the sector code; the CPN
    # "Chiffres clés 2025" (pp. 19-23,
    # https://epsytera.fr/wp-content/uploads/2026/07/Chiffres-cles-2025-CPN-BD.pdf,
    # archived https://web.archive.org/web/20261219052202/https://epsytera.fr/wp-content/uploads/2026/07/Chiffres-cles-2025-CPN-BD.pdf)
    # gives the territory of each sector: G01 Nancy Ouest, Malzéville,
    # Maxéville; G02 Champigneulles, Pompey, Pont-à-Mousson; G03
    # arrondissement de Lunéville; G04 Laxou, Vandœuvre, Villers; G05 Nancy
    # Est, Saint-Max, Tomblaine; G06 Terres de Lorraine (Toul); G07
    # Saint-Nicolas-de-Port. Neuves-Maisons is in 54G07 on the ANAP map.
    "cpn-cmp-pompey": {
        "name": "Page « CMP – CATTG – AFT Pompey », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, CMP – CATTG – AFT Pompey",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-pompey/",
        "archive": "https://web.archive.org/web/20261219052117id_/https://epsytera.fr/cpn/cmp-pompey/",
        "pinned": "archive",
        "sha256": "c8edd708f64d3d0cf93de7846ead24324db62f373162fd4d9a28c843589e2eaa",
        "file": "cpn-cmp-pompey-2026.html",
    },
    "cpn-cmp-riolles": {
        "name": "Page « CMP – CATTG Riolles Pont-à-Mousson », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, CMP – CATTG Riolles Pont-à-Mousson",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-riolles/",
        "archive": "https://web.archive.org/web/20261219052119id_/https://epsytera.fr/cpn/cmp-riolles/",
        "pinned": "archive",
        "sha256": "6b3ad20c9d15a462f50d30353cfe8a5ee70f0e2a14c8b2d47e737fdeb0efcdbd",
        "file": "cpn-cmp-riolles-2026.html",
    },
    "cpn-cmp-toul": {
        "name": "Page « CMP – CATTG de Toul et EMIPP », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, CMP – CATTG de Toul et EMIPP",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-toul/",
        "archive": "https://web.archive.org/web/20261219052122id_/https://epsytera.fr/cpn/cmp-toul/",
        "pinned": "archive",
        "sha256": "973d1d20d908a53df25646bb4c6de869da4369d79d63e37d8509a26f48bf05f2",
        "file": "cpn-cmp-toul-2026.html",
    },
    "cpn-cmp-luneville": {
        "name": "Page « CMP adultes de Lunéville », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, CMP adultes de Lunéville",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-adultes-de-luneville/",
        "archive": "https://web.archive.org/web/20261219052216id_/https://epsytera.fr/cpn/cmp-adultes-de-luneville/",
        "pinned": "archive",
        "sha256": "e0591996edba67a9a49b85150aef48ce027298cf8fa99d6007bf99ad51d9ee0d",
        "file": "cpn-cmp-luneville-2026.html",
    },
    "cpn-cmp-passerelle": {
        "name": "Page « La passerelle (Neuves-Maisons) », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, La passerelle (Neuves-Maisons)",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/la-paserelle/",
        "archive": "https://web.archive.org/web/20261219052241id_/https://epsytera.fr/cpn/la-paserelle/",
        "pinned": "archive",
        "sha256": "33902985b31fa304f12ccfcb593bdd8470c2a2c73788c28b8480d300f5b9dd42",
        "file": "cpn-cmp-passerelle-2026.html",
    },
    "cpn-cmp-antigone": {
        "name": "Page « La maison Antigone (Saint-Nicolas-de-Port) », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, La maison Antigone (Saint-Nicolas-de-Port)",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/la-maison-antigone/",
        "archive": "https://web.archive.org/web/20261219052305id_/https://epsytera.fr/cpn/la-maison-antigone/",
        "pinned": "archive",
        "sha256": "3543c32cf4d583945429636e14c81575bb543f31e1839bfca7ed95d98ad2afff",
        "file": "cpn-cmp-antigone-2026.html",
    },
    "cpn-cmp-jacquard": {
        "name": "Page « CMP Jacquard adultes (Vandœuvre-lès-Nancy) », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, CMP Jacquard adultes (Vandœuvre-lès-Nancy)",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-jacquard/",
        "archive": "https://web.archive.org/web/20261219052330id_/https://epsytera.fr/cpn/cmp-jacquard/",
        "pinned": "archive",
        "sha256": "c609c46d7cba66c06d4f029d949184256be1550747fd119b36af3147c9f25f95",
        "file": "cpn-cmp-jacquard-2026.html",
    },
    "cpn-cmp-des-pres": {
        "name": "Page « CMP – CATTG des Prés adultes (Essey-lès-Nancy) », site du Centre Psychothérapique de Nancy, décembre 2026",
        "title": "CPN, CMP – CATTG des Prés adultes (Essey-lès-Nancy)",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-des-pres-adultes-centre-medico-psychologique/",
        "archive": "https://web.archive.org/web/20261203194711id_/https://epsytera.fr/cpn/cmp-des-pres-adultes-centre-medico-psychologique/",
        "pinned": "archive",
        "sha256": "dd9fd8d4991181541dd843095fab9374456ddecad7cfadff0041ffe2c73e11b8",
        "file": "cpn-cmp-des-pres-2026.html",
    },
    # The page says "Il s'agit du 9ème secteur de psychiatrie du Département de
    # Meurthe-et-Moselle" (54G09).
    "msm-psychiatrie": {
        "name": "Page « Psychiatrie », site de l'Hôpital de Mont-Saint-Martin, décembre 2026",
        "title": "Hôpital de Mont-Saint-Martin, psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.hopital-montsaintmartin.com/offres-de-soins/psychiatrie/",
        "archive": "https://web.archive.org/web/20261219052422id_/https://www.hopital-montsaintmartin.com/offres-de-soins/psychiatrie/",
        "pinned": "archive",
        "sha256": "16e02ebf3a526652179734a14103dbc2dea7c9e1a29a1b13f5ae0dc06c78d9e1",
        "file": "msm-psychiatrie-2026.html",
    },
    # Puy-de-Dôme. The CHU page names its CMP "Cournon 63G09"; the sante.fr
    # entry of the CH Ambert is titled "Cmp adulte (63g02)". The Gerzat CMP
    # page gives no sector: Gerzat is in 63G08 alone among the adult sectors
    # of the ANAP map, which the CHU (Psychiatrie A) serves.
    "chu-clermont-psychiatrie-b": {
        "name": "Page « Psychiatrie adulte B », site du CHU de Clermont-Ferrand, décembre 2026",
        "title": "CHU de Clermont-Ferrand, psychiatrie adulte B",
        "edition": "décembre 2026",
        "url": "https://www.chu-clermontferrand.fr/liste-services/psychiatrie-adulte/psychiatrie-adulte-b",
        "archive": "https://web.archive.org/web/20261219053119id_/https://www.chu-clermontferrand.fr/liste-services/psychiatrie-adulte/psychiatrie-adulte-b",
        "pinned": "archive",
        "sha256": "9a2b170984c40dcd8880cf4f5994aaff50d6818854dddbe9da31a4c270c2b6df",
        "file": "chu-clermont-psychiatrie-b-2026.html",
    },
    "chu-clermont-cmp-gerzat": {
        "name": "Page « Ouverture d'un CMP à Gerzat », site du CHU de Clermont-Ferrand, juillet 2024",
        "title": "CHU de Clermont-Ferrand, CMP de Gerzat",
        "edition": "juillet 2024",
        "url": "https://www.chu-clermontferrand.fr/ouverture-dun-cmp-gerzat",
        "archive": "https://web.archive.org/web/20261219053155id_/https://www.chu-clermontferrand.fr/ouverture-dun-cmp-gerzat",
        "pinned": "archive",
        "sha256": "0438a066ca00c6681d85df715ef485b1d1e08c46291afc646917909311dc9260",
        "file": "chu-clermont-cmp-gerzat-2024.html",
    },
    "sante-fr-ambert-cmp-63g02": {
        "name": "Fiche « Cmp adulte (63g02) » du CH d'Ambert, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte du CH d'Ambert",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/ambert/ch-ambert/cmp-adulte-63g02",
        "archive": "https://web.archive.org/web/20261219053221id_/https://www.sante.fr/centre-hospitalier-ch/ambert/ch-ambert/cmp-adulte-63g02",
        "pinned": "archive",
        "sha256": "a5f6879307ccdec8d9306ae71e90039f5cc13d0c14f626e87b41ad410d98933e",
        "file": "sante-fr-ambert-cmp-63g02-2026.html",
    },
    # Côtes-d'Armor, CH Dinan/Saint-Brieuc (Fondation Saint Jean de Dieu) and
    # AHB (Plouguernével). No sector codes: the Saint-Brieuc leaflet lists on
    # p. 2 communes of both 22G04 (Plérin, Ploufragan...) and 22G05
    # (Langueux, Hillion...); Lamballe-Armor is in 22G05 alone, Dinan and
    # Plancoët in 22G06, Loudéac and Rostrenen in 22G07 on the ANAP map.
    "fsjd-trouver-une-unite": {
        "name": "Page « Trouver une unité », site du CH Dinan/Saint-Brieuc (Fondation Saint Jean de Dieu), décembre 2026",
        "title": "CH Dinan/Saint-Brieuc, trouver une unité",
        "edition": "décembre 2026",
        "url": "https://chdinansaintbrieuc-fsjd.fr/offre-de-soins/trouver-une-unite/",
        "archive": "https://web.archive.org/web/20261219054853id_/https://chdinansaintbrieuc-fsjd.fr/offre-de-soins/trouver-une-unite/",
        "pinned": "archive",
        "sha256": "63f6f1260dd37755704b58243308b8647aaa8fc5e4abd9e03fc6b6d611458bbd",
        "file": "fsjd-trouver-une-unite-2026.html",
    },
    "fsjd-cmp-saint-brieuc": {
        "name": "Plaquette « Centre médico-psychologique Saint-Brieuc », CH Dinan/Saint-Brieuc, décembre 2024",
        "title": "CH Dinan/Saint-Brieuc, CMP de Saint-Brieuc",
        "edition": "décembre 2024",
        "url": "https://chdinansaintbrieuc-fsjd.fr/wp-content/uploads/2025/01/QUAL-DREF-523-001-CMP-Saint-Brieuc-01.2025.pdf",
        "archive": "https://web.archive.org/web/20250912121724id_/https://chdinansaintbrieuc-fsjd.fr/wp-content/uploads/2025/01/QUAL-DREF-523-001-CMP-Saint-Brieuc-01.2025.pdf",
        "sha256": "5b46acdad0e067a199bdea4473d9ff321c8544103e76e257754dafee2f21ef11",
        "file": "fsjd-cmp-saint-brieuc-2024.pdf",
    },
    "ahb-plaquette-cmp": {
        "name": "Plaquette commune CMP-CMPS-CMPEA, Association Hospitalière de Bretagne, avril 2022",
        "title": "AHB, CMP, CMPS et CMPEA",
        "edition": "avril 2022",
        "url": "https://www.bretagne.paps.sante.fr/system/files/2022-04/Plaquette%20commune%20CMP-CMPS-CMPEA%20V2.pdf",
        "archive": "https://web.archive.org/web/20261219054927id_/https://www.bretagne.paps.sante.fr/system/files/2022-04/Plaquette%20commune%20CMP-CMPS-CMPEA%20V2.pdf",
        "sha256": "cc1d9164d58276b8dfa6884a94a5e7609ab49a5f3509f114bcbb87241aa8db97",
        "file": "ahb-plaquette-cmp-2022.pdf",
    },
    # Marne, EPSM de la Marne. The pages tie a CMP to a sector by the
    # G0x code of the service e-mails (G03, G04, G05, G06, G08, G09, g10) or
    # by name ("Service Reims 5"). The châlonnais service covers Châlons
    # and Sainte-Menehould, i.e. 51G01 and 51G02 on the ANAP map.
    "epsm-marne-reims-5": {
        "name": "Page « Service Reims 5 », site de l'EPSM de la Marne, décembre 2026",
        "title": "EPSM de la Marne, service Reims 5",
        "edition": "décembre 2026",
        "url": "https://epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/service-reims-5",
        "archive": "https://web.archive.org/web/20260512191033id_/https://epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/service-reims-5",
        "pinned": "archive",
        "sha256": "a72213c780f6f6fed729b205ea986e425d18cec2a3b44c42d1965b2e652af0e3",
        "file": "epsm-marne-reims-5-2026.html",
    },
    "epsm-marne-reims-6": {
        "name": "Page « Service Reims 6 », site de l'EPSM de la Marne, décembre 2026",
        "title": "EPSM de la Marne, service Reims 6",
        "edition": "décembre 2026",
        "url": "https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/service-reims-6",
        "archive": "https://web.archive.org/web/20261219055512id_/https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/service-reims-6",
        "pinned": "archive",
        "sha256": "aaaa91548358bf4b5ddb8eb41fe2b429c2f439b95343696d59c02ba47b0202c9",
        "file": "epsm-marne-reims-6-2026.html",
    },
    "epsm-marne-lieux-consultation": {
        "name": "Page « Lieux de consultation », site de l'EPSM de la Marne, décembre 2026",
        "title": "EPSM de la Marne, lieux de consultation",
        "edition": "décembre 2026",
        "url": "https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/lieux-consultation",
        "archive": "https://web.archive.org/web/20261219055536id_/https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/lieux-consultation",
        "pinned": "archive",
        "sha256": "c3890ecedecf47c8e940c37e4e67da435ea012bb3cf7df1703c0cc388de8525b",
        "file": "epsm-marne-lieux-consultation-2026.html",
    },
    "epsm-marne-epernay": {
        "name": "Page « Le service d'Épernay (secteur ZEP) », site de l'EPSM de la Marne, décembre 2026",
        "title": "EPSM de la Marne, service d'Épernay",
        "edition": "décembre 2026",
        "url": "https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/le-service-depernay-secteur-zep",
        "archive": "https://web.archive.org/web/20261219055612id_/https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/le-service-depernay-secteur-zep",
        "pinned": "archive",
        "sha256": "e711ade0c031fba243053645bfdb67cee1d68f36498ab87dc3addcfbce1b36f7",
        "file": "epsm-marne-epernay-2026.html",
    },
    "epsm-marne-chalons": {
        "name": "Page « Le service châlonnais (secteur ZCH) », site de l'EPSM de la Marne, décembre 2026",
        "title": "EPSM de la Marne, service châlonnais",
        "edition": "décembre 2026",
        "url": "https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/le-service-chalonnais-secteur-zch",
        "archive": "https://web.archive.org/web/20261219055637id_/https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/le-service-chalonnais-secteur-zch",
        "pinned": "archive",
        "sha256": "95639123a10f85e1b6c9cc023f60aa46175f5cab74dcd241c5161dd7e3a2f3ce",
        "file": "epsm-marne-chalons-2026.html",
    },
    "epsm-marne-vitry-sezanne": {
        "name": "Page « Le service de Vitry-le-François et de Sézanne (secteur ZVI/ZSE) », site de l'EPSM de la Marne, décembre 2026",
        "title": "EPSM de la Marne, service de Vitry-le-François et de Sézanne",
        "edition": "décembre 2026",
        "url": "https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/le-service-vitry-le-francois-et-sezanne-secteur-zvizse",
        "archive": "https://web.archive.org/web/20261219055701id_/https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-adulte/le-service-vitry-le-francois-et-sezanne-secteur-zvizse",
        "pinned": "archive",
        "sha256": "6f755a79754f3c34b166ccb433e4aa54892b17191e125532b6dcbd2276948911",
        "file": "epsm-marne-vitry-sezanne-2026.html",
    },
    # Côtes-d'Armor, Fondation Bon Sauveur (Bégard). The leaflets (still
    # online, byte-identical to their 2023 Wayback copies) name no sector;
    # Bégard and Guingamp/Pabu are in 22G02, Paimpol and Saint-Quay-Portrieux
    # in 22G03 on the ANAP map. The CMP page, whose Lannion address differs
    # from the 2020 leaflet, cannot be archived (Save Page Now fails).
    "bon-sauveur-cmp-begard": {
        "name": "Plaquette « Centre médico-psychologique de Bégard », Fondation Bon Sauveur, janvier 2020",
        "title": "Fondation Bon Sauveur, CMP de Bégard",
        "edition": "janvier 2020",
        "url": "https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Begard_CMP_Plaquette.pdf",
        "archive": "https://web.archive.org/web/20230609104449id_/https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Begard_CMP_Plaquette.pdf",
        "sha256": "1cd3aa28d4fcd60d96f78b1b2ae57a3410ce3fdfcf20043febdf91c0383a8506",
        "file": "bon-sauveur-cmp-begard-2020.pdf",
    },
    "bon-sauveur-cmp-guingamp": {
        "name": "Plaquette « Centre médico-psychologique de Guingamp », Fondation Bon Sauveur, janvier 2020",
        "title": "Fondation Bon Sauveur, CMP de Guingamp",
        "edition": "janvier 2020",
        "url": "https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Guingamp_CMP_Plaquette.pdf",
        "archive": "https://web.archive.org/web/20230609104511id_/https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Guingamp_CMP_Plaquette.pdf",
        "sha256": "ce2fa8a6ca31ef6d4ba3dc6729ac4df3587b7f3c04081e766e3db9238b5200dc",
        "file": "bon-sauveur-cmp-guingamp-2020.pdf",
    },
    "bon-sauveur-cmp-paimpol": {
        "name": "Plaquette « Centre médico-psychologique de Paimpol », Fondation Bon Sauveur, janvier 2020",
        "title": "Fondation Bon Sauveur, CMP de Paimpol",
        "edition": "janvier 2020",
        "url": "https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Paimpol_CMP_Plaquette.pdf",
        "archive": "https://web.archive.org/web/20230609104409id_/https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Paimpol_CMP_Plaquette.pdf",
        "sha256": "24f46389778ddebe74bf714e36944925d4c5c6f83562a1d7e7bdc730eb3da7ce",
        "file": "bon-sauveur-cmp-paimpol-2020.pdf",
    },
    "bon-sauveur-cmp-saint-quay": {
        "name": "Plaquette « Centre médico-psychologique de Saint-Quay-Portrieux », Fondation Bon Sauveur, janvier 2020",
        "title": "Fondation Bon Sauveur, CMP de Saint-Quay-Portrieux",
        "edition": "janvier 2020",
        "url": "https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Saint-Quay_CMP_Plaquette.pdf",
        "archive": "https://web.archive.org/web/20230609104411id_/https://www.fondationbonsauveur.com/fileadmin/DOCUMENTS/1-Patient-Usager/Offre_de_soins/Saint-Quay_CMP_Plaquette.pdf",
        "sha256": "3d33fa4aa8c56b18ec1912f760cac90a10678f299bdd9e4f736a21000c2c3390",
        "file": "bon-sauveur-cmp-saint-quay-2020.pdf",
    },
    # Vaucluse, CH de Montfavet. The page lists the CMPs by town and pôle,
    # with no sector: Carpentras is in 84G01, Orange in 84G02, Sorgues in
    # 84G03, L'Isle-sur-la-Sorgue in 84G05, Cavaillon and Apt in 84G06 on
    # the ANAP map, Bollène, Vaison-la-Romaine and Valréas in 84G07. The
    # Avignon CMPs are left out (Avignon is split between
    # 84G03, 84G04 and 84G05).
    "ch-montfavet-offre-adulte": {
        "name": "Page « L'offre de soins adulte », site du CH de Montfavet, décembre 2026",
        "title": "CH de Montfavet, offre de soins adulte",
        "edition": "décembre 2026",
        "url": "https://www.ch-montfavet.fr/nos-activites/loffre-de-soins-adulte/",
        "archive": "https://web.archive.org/web/20261219060804id_/https://www.ch-montfavet.fr/nos-activites/loffre-de-soins-adulte/",
        "pinned": "archive",
        "sha256": "90c6da8b10dec753d7ad95f5c12e1f09696fe84587c24735bad6136ab4fce39a",
        "file": "ch-montfavet-offre-adulte-2026.html",
    },
    # Hérault, CHU de Montpellier. The page names its seven sectors
    # (Montpellier Ville I, Littoral...) without code. Only "Montpellier
    # Littoral" is tied to a code: its towns (cantons of Mauguio and Lattes,
    # Mireval, Villeneuve-lès-Maguelone) are those of 34G05 on the ANAP map.
    "chu-montpellier-secteurs": {
        "name": "Page « Votre secteur géodémographique », site du CHU de Montpellier, décembre 2026",
        "title": "CHU de Montpellier, secteurs de psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.chu-montpellier.fr/fr/patients-visiteurs/hospitalisation/prise-en-charge/types-de-prise-en-charge/tout-savoir-sur-lhospitalisation-en-psychiatrie/votre-secteur-geodemographique",
        "archive": "https://web.archive.org/web/20261219061128id_/https://www.chu-montpellier.fr/fr/patients-visiteurs/hospitalisation/prise-en-charge/types-de-prise-en-charge/tout-savoir-sur-lhospitalisation-en-psychiatrie/votre-secteur-geodemographique",
        "pinned": "archive",
        "sha256": "664f88b876268f3cca39bf3188bf8c9ef719b9cdb1af6652ab8549eb40493497",
        "file": "chu-montpellier-secteurs-2026.html",
    },
    # Loire-Atlantique, CHU de Nantes. Its sectors are numbered 1 to 5, not
    # coded: sector 1 (Saint-Herblain, Indre, Couëron) is 44G01 on the ANAP
    # map (which puts Couëron in 44G02), and the towns of sector 2 are those
    # of 44G03 and 44G04 together. Sectors 3 to 5 are parts of Nantes, left out.
    "chu-nantes-psychiatrie-secteur-1": {
        "name": "Page « Psychiatrie adulte - Secteur 1 », site du CHU de Nantes, décembre 2026",
        "title": "CHU de Nantes, psychiatrie secteur 1",
        "edition": "décembre 2026",
        "url": "https://www.chu-nantes.fr/psychiatrie-secteur-1",
        "archive": "https://web.archive.org/web/20261219061605id_/https://www.chu-nantes.fr/psychiatrie-secteur-1",
        "pinned": "archive",
        "sha256": "b069071999364fff0889db824ae4fd1442423619e51e046069df92798bae62ae",
        "file": "chu-nantes-psychiatrie-secteur-1-2026.html",
    },
    "chu-nantes-cmp-jules-verne": {
        "name": "Page « Centre médico-psychologique Jules Verne (CMP) », site du CHU de Nantes, décembre 2026",
        "title": "CHU de Nantes, CMP Jules Verne",
        "edition": "décembre 2026",
        "url": "https://www.chu-nantes.fr/centre-medico-psychologique-la-perouse-cmp",
        "archive": "https://web.archive.org/web/20261219061634id_/https://www.chu-nantes.fr/centre-medico-psychologique-la-perouse-cmp",
        "pinned": "archive",
        "sha256": "b5031138329d04106358838b74601b15a749dbef4189f939e493dfc359d08131",
        "file": "chu-nantes-cmp-jules-verne-2026.html",
    },
    # Gironde, CH Charles Perrens and CH de Cadillac. Both pages list the
    # CMPs by pôle, without sector: Biganos is in 33G02, Mérignac in 33G04
    # and Lormont in 33G11 on the ANAP map. Bordeaux is not split on the
    # ANAP map: Caudéran is in 33G06 through its pôle (UNIVA, with Le
    # Bouscat), Bordeaux Nord 33G08 and Bordeaux Centre 33G09 per retab.fr.
    # The other sectors keep their FINESS units after the page's CMP at the
    # same town (keep_finess): the pages give no code, so the sector of those
    # CMPs is FINESS's (33G01 33G03 33G05 33G07, 33G10 33G12-G15).
    "ch-perrens-cmp": {
        "name": "Page « Centres Médico-Psychologiques (CMP) », site du CH Charles Perrens, juin 2026",
        "title": "CH Charles Perrens, centres médico-psychologiques",
        "edition": "juin 2026",
        "url": "https://www.ch-perrens.fr/centres-medico-psychologiques-cmp",
        "archive": "https://web.archive.org/web/20261219062135id_/https://www.ch-perrens.fr/centres-medico-psychologiques-cmp",
        "pinned": "archive",
        "sha256": "1b666bfeb7898f421bd565d288016d57d4448c9bd5836d1efa226bb8d1c11996",
        "file": "ch-perrens-cmp-2026.html",
        "keep_finess": True,
    },
    "ch-cadillac-cmp-adultes": {
        "name": "Page « Centres médico-psychologiques adultes et personnes âgées », site du CH de Cadillac, décembre 2026",
        "title": "CH de Cadillac, CMP adultes",
        "edition": "décembre 2026",
        "url": "https://www.ch-cadillac.fr/adultes/centres-medico-psychologiques-adultes-et-personnes-agees",
        "archive": "https://web.archive.org/web/20261219062207id_/https://www.ch-cadillac.fr/adultes/centres-medico-psychologiques-adultes-et-personnes-agees",
        "pinned": "archive",
        "sha256": "9e7edc5b62ec1a74c057720bdf96adbf540b95f753b210c16905b194021fff00",
        "file": "ch-cadillac-cmp-adultes-2026.html",
        "keep_finess": True,
    },
    # Ardennes, CH Bélair. One page per CMP, named by sector (Vallée de la
    # Meuse, Rethélois, Sedanais, Vouzinois) without code. The towns tie them:
    # Rethel is in 08G02, Sedan and Nouzonville in 08G03, Vouziers in 08G04 on
    # the ANAP map (Charleville-Mézières is split between 08G02 and 08G04).
    "ch-belair-les-charmettes-charleville-mezieres": {
        "name": "Page « CMP Les Charmettes », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP Les Charmettes",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/secteur-rethelois-cmp-cattp-hdj-les-charmettes-charleville-mezieres/",
        "archive": "https://web.archive.org/web/20261219062633id_/https://www.ch-belair.fr/secteur-rethelois-cmp-cattp-hdj-les-charmettes-charleville-mezieres/",
        "pinned": "archive",
        "sha256": "d9b8bdc8ccc8adfe3ab30acbd6d6c5722fad2567aa92a772fab728e68dba18a6",
        "file": "ch-belair-les-charmettes-charleville-mezieres-2026.html",
    },
    "ch-belair-louis-hachette-rethel": {
        "name": "Page « CMP Louis Hachette », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP Louis Hachette",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/secteur-rethelois-cmp-cattp-louis-hachette-rethel/",
        "archive": "https://web.archive.org/web/20261219062657id_/https://www.ch-belair.fr/secteur-rethelois-cmp-cattp-louis-hachette-rethel/",
        "pinned": "archive",
        "sha256": "bf2b2baee42267b5b6b43ba97d1bb7b79e5a504f5b03a41fb3cba5b4e6c0f633",
        "file": "ch-belair-louis-hachette-rethel-2026.html",
    },
    "ch-belair-la-prairie-sedan": {
        "name": "Page « CMP La Prairie », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP La Prairie",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/secteur-sedanais-cmp-cattp-la-prairie-sedan/",
        "archive": "https://web.archive.org/web/20261219062756id_/https://www.ch-belair.fr/secteur-sedanais-cmp-cattp-la-prairie-sedan/",
        "pinned": "archive",
        "sha256": "11e11093a4280ebcb33132ef1f93965ea23871df3c37fb219a722fdb462e1899",
        "file": "ch-belair-la-prairie-sedan-2026.html",
    },
    "ch-belair-aquarelle-nouzonville": {
        "name": "Page « CMP Aquarelle », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP Aquarelle",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/secteur-sedanais-cmp-cattp-aquarelle-nouzonville/",
        "archive": "https://web.archive.org/web/20261219062823id_/https://www.ch-belair.fr/secteur-sedanais-cmp-cattp-aquarelle-nouzonville/",
        "pinned": "archive",
        "sha256": "e9fb1e878bb0e0bec08dbad36238a2cc056ad56e2285d06237554e90c6593699",
        "file": "ch-belair-aquarelle-nouzonville-2026.html",
    },
    "ch-belair-camille-claudel-charleville-mezieres": {
        "name": "Page « CMP Camille Claudel », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP Camille Claudel",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/secteur-vouzinois-cmp-cattp-camille-claudel-charleville-mezieres/",
        "archive": "https://web.archive.org/web/20261219062847id_/https://www.ch-belair.fr/secteur-vouzinois-cmp-cattp-camille-claudel-charleville-mezieres/",
        "pinned": "archive",
        "sha256": "3a8263feea305bce24f28446814b9f00fcd7436b623ea80bc7c9f9cd235b5892",
        "file": "ch-belair-camille-claudel-charleville-mezieres-2026.html",
    },
    "ch-belair-heliotrope-vouziers": {
        "name": "Page « CMP Héliotrope », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP Héliotrope",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/secteur-vouzinois-cmp-cattp-hdj-heliotrope-vouziers/",
        "archive": "https://web.archive.org/web/20261219062912id_/https://www.ch-belair.fr/secteur-vouzinois-cmp-cattp-hdj-heliotrope-vouziers/",
        "pinned": "archive",
        "sha256": "e2b00a9c2319258895a4cb9f66c48bfbd27a8354604333fb0fb3dff1d14fa7fc",
        "file": "ch-belair-heliotrope-vouziers-2026.html",
    },
    # Haute-Vienne, CH Esquirol. The page lists the adult CMPs by town
    # ("bassin"), without sector: Magnac-Laval is in 87G02, Saint-Léonard-de-
    # Noblat in 87G03, Saint-Junien in 87G05 on the ANAP map. The Limoges CMPs
    # are left out (Limoges is split between the five sectors).
    "ch-esquirol-consultations": {
        "name": "Page « Consultations » (adultes), site du CH Esquirol, décembre 2026",
        "title": "CH Esquirol, consultations adultes",
        "edition": "décembre 2026",
        "url": "https://www.ch-esquirol-limoges.fr/offres-de-soin/consultation/?public=major",
        "archive": "https://web.archive.org/web/20261219063033id_/https://www.ch-esquirol-limoges.fr/offres-de-soin/consultation/?public=major",
        "pinned": "archive",
        "sha256": "7e3941460ae51c3dd6814956b94dc6bf77619e9e2405df0fa06a6a1a0fb5fd39",
        "file": "ch-esquirol-consultations-2026.html",
    },
    # Jura, CHS Saint-Ylie Jura. One page per CMP, without sector code. The
    # towns tie them: Dole is in 39G01, Arbois, Champagnole and Tavaux in
    # 39G02, Lons-le-Saunier in 39G03, Saint-Claude and Morez (Hauts de Bienne)
    # in 39G04 on the ANAP map.
    "chs-jura-cmp-dole": {
        "name": "Page « Centre médico-psychologique (CMP) Dole », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Dole",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-adultes-dole/",
        "archive": "https://web.archive.org/web/20261219063116id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-adultes-dole/",
        "pinned": "archive",
        "sha256": "5b04b7e825e24c95e942c650d913fd5f6a9aceeb8f5669f717f4246e98bbc074",
        "file": "chs-jura-cmp-dole-2026.html",
    },
    "chs-jura-cmp-arbois": {
        "name": "Page « Centre médico-psychologique (CMP) Arbois », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Arbois",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-adultes-arbois/",
        "archive": "https://web.archive.org/web/20261219063141id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-adultes-arbois/",
        "pinned": "archive",
        "sha256": "551c4c22c07f51b185b4341b699758e82f09a46b19f6b88b4f7be7e6cf7ac178",
        "file": "chs-jura-cmp-arbois-2026.html",
    },
    "chs-jura-cmp-champagnole": {
        "name": "Page « Centre médico-psychologique (CMP) Champagnole », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Champagnole",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-champagnole/",
        "archive": "https://web.archive.org/web/20261219063206id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-champagnole/",
        "pinned": "archive",
        "sha256": "70a08ffbad4d350610c3f32ccc8341ed2534802358e03dcde4b63c3b84465293",
        "file": "chs-jura-cmp-champagnole-2026.html",
    },
    "chs-jura-cmp-tavaux": {
        "name": "Page « Centre médico-psychologique (CMP) Tavaux », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Tavaux",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-tavaux/",
        "archive": "https://web.archive.org/web/20261219063300id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-tavaux/",
        "pinned": "archive",
        "sha256": "0b169c151c850f389290749fb5a37946463d3d427048265e761538146d9dc423",
        "file": "chs-jura-cmp-tavaux-2026.html",
    },
    "chs-jura-cmp-lons-le-saunier": {
        "name": "Page « Centre médico-psychologique (CMP) Lons-le-Saunier », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Lons-le-Saunier",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-lons-le-saunier/",
        "archive": "https://web.archive.org/web/20261219063325id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-lons-le-saunier/",
        "pinned": "archive",
        "sha256": "246be290cfd3a02b35edf73da23c8b88e48a49e60f9ee6b1abe995bafd3e04de",
        "file": "chs-jura-cmp-lons-le-saunier-2026.html",
    },
    "chs-jura-cmp-saint-claude": {
        "name": "Page « Centre médico-psychologique (CMP) Saint-Claude », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Saint-Claude",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-cattp-saint-claude/",
        "archive": "https://web.archive.org/web/20261219063350id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-cattp-saint-claude/",
        "pinned": "archive",
        "sha256": "c685222ccd50be9e9400e425400b3c2cdf7564e937699e3ac5ae98d23c7c6a8c",
        "file": "chs-jura-cmp-saint-claude-2026.html",
    },
    "chs-jura-cmp-morez": {
        "name": "Page « Centre médico-psychologique (CMP) Morez », site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP Morez",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-morez-morez/",
        "archive": "https://web.archive.org/web/20261219063414id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-adultes/structures/centre-medico-psychologique-cmp-morez-morez/",
        "pinned": "archive",
        "sha256": "ea3d9d921bf2532f74dbc8d3076c5afc9a8b0e68be5bbe677a883cd9e3fd7238",
        "file": "chs-jura-cmp-morez-2026.html",
    },
    # Indre-et-Loire, CHRU de Tours. One page per CMP. The CPU and Psychiatrie D
    # pages name their sector (37G02, 37G03); the Loches page does not, but
    # Loches is only in 37G06 on the ANAP map.
    "chu-tours-cmp-cpu": {
        "name": "Page « CMP de la Clinique psychiatrique universitaire », site du CHRU de Tours, décembre 2026",
        "title": "CHRU de Tours, CMP de la Clinique psychiatrique universitaire",
        "edition": "décembre 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-clinique-psychiatrique-universitaire-cpu/",
        "archive": "https://web.archive.org/web/20261219064034id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-clinique-psychiatrique-universitaire-cpu/",
        "pinned": "archive",
        "sha256": "ab614cc923246adeab870a0822d67ce26dadd9b2a5e3e9c020125aa90ae1c9f5",
        "file": "chu-tours-cmp-cpu-2026.html",
    },
    "chu-tours-cmp-psychiatrie-d": {
        "name": "Page « CMP Psychiatrie D », site du CHRU de Tours, décembre 2026",
        "title": "CHRU de Tours, CMP Psychiatrie D",
        "edition": "décembre 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-psychiatrie-d/",
        "archive": "https://web.archive.org/web/20261219064103id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-psychiatrie-d/",
        "pinned": "archive",
        "sha256": "bdb275ebb0db12becca96ec6286f4a226ee1d927b214bf8166165cea840a91be",
        "file": "chu-tours-cmp-psychiatrie-d-2026.html",
    },
    "chu-tours-cmp-loches": {
        "name": "Page « CMP de Loches », site du CHRU de Tours, décembre 2026",
        "title": "CHRU de Tours, CMP de Loches",
        "edition": "décembre 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-de-loches/",
        "archive": "https://web.archive.org/web/20261219064127id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-de-loches/",
        "pinned": "archive",
        "sha256": "7f137ab6372eb714af933209452c3c60424b622ef93140770efd94b845d2fe7f",
        "file": "chu-tours-cmp-loches-2026.html",
    },
    # Doubs, CH de Novillars. Its 2024 guide gives the CMPs per pôle (A, B,
    # C), not per sector. Valdahon is only in 25G02 on the ANAP map (page 94).
    # The Besançon CMPs are left out: the city is split between sectors.
    "ch-novillars-guide-partenaires": {
        "name": "« Guide des partenaires en santé mentale du Doubs », CH de Novillars, 2024",
        "title": "Guide des partenaires en santé mentale du Doubs",
        "edition": "2024",
        "url": "https://www.ch-novillars.fr/wp-content/uploads/2024/09/GUIDE-DES-PARTENAIRES-EN-SANTE-MENTALE-2024.pdf",
        "archive": "https://web.archive.org/web/20261219064633id_/https://www.ch-novillars.fr/wp-content/uploads/2024/09/GUIDE-DES-PARTENAIRES-EN-SANTE-MENTALE-2024.pdf",
        "sha256": "eb5dbf703d1e6ca0ed67f049a5f61d92d1d4e4df083455b7ceb875942d6c537d",
        "file": "ch-novillars-guide-partenaires-2024.pdf",
        # The guide gives no sector code: each CMP takes the sector of the
        # FINESS CMP at its address or of its commune (ANAP), and the other
        # FINESS units of the sector stay listed.
        "keep_finess": True,
    },
    # Alpes-Maritimes, CH de Cannes. Its CMP page gives the CMP of its
    # "secteur 2" (06G02); its "secteur 3" CMP, the Saint Germain, is the one
    # the ANAP map lists in 06G03.
    "ch-cannes-cmp": {
        "name": "Page « CMP », site du CH de Cannes Simone Veil, décembre 2026",
        "title": "CH de Cannes, CMP",
        "edition": "décembre 2026",
        "url": "https://www.ch-cannes.fr/offre-de-soin/cmp/",
        "archive": "https://web.archive.org/web/20261219065133id_/https://www.ch-cannes.fr/offre-de-soin/cmp/",
        "pinned": "archive",
        "sha256": "d14b7a9c51e2c5d2109b7515311e822a32b4799fa1865feff73e53ae7907ade2",
        "file": "ch-cannes-cmp-2026.html",
    },
    # Nièvre, CH Pierre Lôo. Its map of the north sector (page 5) gives the
    # CMPs of Cosne, Clamecy, Varzy, Corbigny and La Charité, all towns of
    # 58G01 only on the ANAP map. The addresses have a postcode but no town,
    # which the CMP names give. Nevers is split between 58G01 and 58G04.
    # Page 6, the "secteur Nevers", gives the CMP of Nevers, tied to 58G04,
    # the ANAP sector made of the commune of Nevers alone.
    # Its map draws that sector over the Nevers suburbs too, the communes of
    # 58G02 on the ANAP map, so the same CMP serves 58G02.
    # Page 7, the "secteur Sud", gives the CMPs and antennas of Guérigny,
    # Châtillon-en-Bazois, Château-Chinon, Imphy, Luzy, Saint-Pierre-le-Moûtier
    # and Decize, all towns of 58G03 on the ANAP map.
    "chpl-cartes-adresses-secteurs": {
        "name": "« Cartes et adresses des secteurs », CH Pierre Lôo (La Charité-sur-Loire), mai 2024",
        "title": "CH Pierre Lôo, cartes et adresses des secteurs",
        "edition": "mai 2024",
        "url": "https://ghtnievre.fr/sites/default/files/media/2024-05/CHPL-Cartes&adressesSecteurs-013(X).pdf",
        "archive": "https://web.archive.org/web/20261219065542id_/https://ghtnievre.fr/sites/default/files/media/2024-05/CHPL-Cartes&adressesSecteurs-013(X).pdf",
        "sha256": "dbddeda402ea98d5d59596890e032fa49814126685a3e23043283f3ca15fa9af",
        "file": "chpl-cartes-adresses-secteurs-2024.pdf",
    },
    # Pyrénées-Atlantiques, CH des Pyrénées. One page per CMP. The towns tie
    # them: Morlaàs and Garlin are in 64G02, Nay and Arudy in 64G03,
    # Oloron-Sainte-Marie in 64G04 on the ANAP map. The Garlin and Nay pages
    # say G02 and G03 too; the Arudy and Oloron pages both say G01 with the
    # same wording, which looks copied.
    "ch-pyrenees-morlaas": {
        "name": "Page « Centres de jour Nord Est Béarn », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, Centres de jour Nord Est Béarn",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/centres-de-jour-nord-est-bearn/",
        "archive": "https://web.archive.org/web/20261219070543id_/https://www.ch-pyrenees.fr/secteurs/centres-de-jour-nord-est-bearn/",
        "pinned": "archive",
        "sha256": "bdb98785f18d2b8f570f3cc93669b33fe3a17a20270ec0be194fd2ce23cb8fe5",
        "file": "ch-pyrenees-morlaas-2026.html",
    },
    "ch-pyrenees-garlin": {
        "name": "Page « C.M.P. de Garlin », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, C.M.P. de Garlin",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-de-garlin/",
        "archive": "https://web.archive.org/web/20261219070602id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-de-garlin/",
        "pinned": "archive",
        "sha256": "5380709cc6c8ae151964857653cc1d2dbeb0a95241dea82a682497fdc6ad47dd",
        "file": "ch-pyrenees-garlin-2026.html",
    },
    "ch-pyrenees-nay": {
        "name": "Page « C.M.P.-CA.T.T.P.-H.J. Nay », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, C.M.P.-CA.T.T.P.-H.J. Nay",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-ca-t-t-p-h-j-nay/",
        "archive": "https://web.archive.org/web/20261219070649id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-ca-t-t-p-h-j-nay/",
        "pinned": "archive",
        "sha256": "5d2782c2b47ca7b614c21914441ddb2d2454c6d1669c38e09f4875525e0e1d03",
        "file": "ch-pyrenees-nay-2026.html",
    },
    "ch-pyrenees-arudy": {
        "name": "Page « C.M.P. Arudy », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, C.M.P. Arudy",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-arudy/",
        "archive": "https://web.archive.org/web/20261219070813id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-arudy/",
        "pinned": "archive",
        "sha256": "6c68221a19a12e3c8663f05480ff52211f67de0a936e735b24f78d521037f246",
        "file": "ch-pyrenees-arudy-2026.html",
    },
    "ch-pyrenees-oloron": {
        "name": "Page « C.M.P.-C.A.T.T.P.-H.J. Oloron », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, C.M.P.-C.A.T.T.P.-H.J. Oloron",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-c-a-t-t-p-h-j-oloron/",
        "archive": "https://web.archive.org/web/20261219070835id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-c-a-t-t-p-h-j-oloron/",
        "pinned": "archive",
        "sha256": "919929d3430b3adc3d4239d272302615097b3af0078bf7103d1c01e484bede67",
        "file": "ch-pyrenees-oloron-2026.html",
    },
    # Loire, CH de Roanne. Its adult psychiatry page gives one CMP, with a
    # phone for its "secteur 1" and "secteur 2": its two adult sectors, 42G01
    # and 42G02, on the ANAP map. The page gives the CMP entrance without
    # postcode; the hospital is in Roanne.
    "ch-roanne-psychiatrie-adulte": {
        "name": "Page « Psychiatrie adulte », site du CH de Roanne, décembre 2026",
        "title": "CH de Roanne, psychiatrie adulte",
        "edition": "décembre 2026",
        "url": "https://www.ch-roanne.fr/annuaire/annuaire-des-services/service-30-psychiatrie-adulte.html",
        "archive": "https://web.archive.org/web/20261219071312id_/https://www.ch-roanne.fr/annuaire/annuaire-des-services/service-30-psychiatrie-adulte.html",
        "pinned": "archive",
        "sha256": "d1d9e7d17dbbb66ff420fa09fa0356602b4f7b1e03c58892169aeda7ff6b3885",
        "file": "ch-roanne-psychiatrie-adulte-2026.html",
    },
    # Lot-et-Garonne, CHD La Candélie. Its 2024 patient booklet lists the adult
    # CMPs. Nérac is only in 47G02 and Fumel only in 47G05 on the ANAP map.
    # Its pôle Garonne et Confluent page gives the FINESS CMPs of 47G01
    # (Tonneins) and 47G03 (Marmande, Casteljaloux, Miramont) at the same
    # addresses, without code: they take FINESS's sector (keep_finess).
    "ch-candelie-livret-psy": {
        "name": "Livret d'accueil en psychiatrie du CHD La Candélie, mars 2024",
        "title": "CHD La Candélie, livret psychiatrie",
        "edition": "2024",
        "url": "https://ch-candelie.fr/images/docs/Livret_Psy_CHD_Candelie_1_compressed.pdf",
        "archive": "https://web.archive.org/web/20240519125440id_/https://ch-candelie.fr/images/docs/Livret_Psy_CHD_Candelie_1_compressed.pdf",
        "sha256": "b336305fdd6e3bc9f2913bf3a8bc38c318e3bb6b26a019e3e33aba6c35b271ef",
        "file": "ch-candelie-livret-psy-2024.pdf",
        "keep_finess": True,
    },
    # Maine-et-Loire, CH de Saumur. Its adult psychiatry page names sector
    # 49G10 and gives its CMP.
    "ch-saumur-psychiatrie-adulte": {
        "name": "Page « Psychiatrie adulte », site du CH de Saumur, décembre 2026",
        "title": "CH de Saumur, psychiatrie adulte",
        "edition": "décembre 2026",
        "url": "https://www.ch-saumur.fr/services/psychiatrie-adulte-jai-18-ans-plus",
        "archive": "https://web.archive.org/web/20261219071919id_/https://www.ch-saumur.fr/services/psychiatrie-adulte-jai-18-ans-plus",
        "pinned": "archive",
        "sha256": "33c7913a590f0df2f82e0051cea37cd2d59a48ea4f80f02b6c8197a2ba6658cb",
        "file": "ch-saumur-psychiatrie-adulte-2026.html",
    },
    # Haute-Marne, CH de la Haute-Marne. The GHT Coeur Grand Est page lists
    # its adult CMPs. Joinville is only in 52G04 on the ANAP map; the CMP of
    # Saint-Dizier is left out, the town being split between 52G03 and 52G04.
    "ght-coeurgrandest-cmp-adulte": {
        "name": "Page « CMP-CATTP adulte », site du GHT Coeur Grand Est, décembre 2026",
        "title": "GHT Coeur Grand Est, CMP-CATTP adulte",
        "edition": "décembre 2026",
        "url": "https://ght-coeurgrandest.fr/specialites/consultation-medico-psycholique-cmp-cattp-adulte/",
        "archive": "https://web.archive.org/web/20261219072032id_/https://ght-coeurgrandest.fr/specialites/consultation-medico-psycholique-cmp-cattp-adulte/",
        "pinned": "archive",
        "sha256": "02f12124c2cbf9cd616c3df7b5ec679fc17a1d3570e582ef8f400827353058b7",
        "file": "ght-coeurgrandest-cmp-adulte-2026.html",
    },
    # Haute-Saône, AHBFC (CHS de Saint-Rémy). The directory of its mental health
    # coordination platform lists its CMPs. Lure and Luxeuil-les-Bains are only
    # in 70G03, Vesoul only in 70G04, Arc-lès-Gray and Jussey only in 70G01 on
    # the ANAP map; the child CMPs are named 70I01 by the page itself.
    "ahbfc-annuaire-sante-mentale": {
        "name": "Annuaire de la plateforme de coordination en santé mentale de l'AHBFC, décembre 2026",
        "title": "AHBFC, annuaire santé mentale",
        "edition": "décembre 2026",
        "url": "https://coordination-sante-mentale.fr/annuaire--1638955100.html",
        "archive": "https://web.archive.org/web/20261219073332id_/https://coordination-sante-mentale.fr/annuaire--1638955100.html",
        "pinned": "archive",
        "sha256": "11bf578e4104eead21903a0939f29bf94b3eba0b4b5ae88c25a57df4a10af75c",
        "file": "ahbfc-annuaire-sante-mentale-2026.html",
    },
    # Haute-Saône, AHBFC. The directory of its mental health coordination
    # platform of the Aire Urbaine (Belfort, Montbéliard, Héricourt) names the
    # CMP of Héricourt as "service 70G02". Its CMP of Belfort serves a local
    # "secteur 90G03" absent from the ANAP map, so it is left out.
    "ahbfc-annuaire-aire-urbaine": {
        "name": "Annuaire de la plateforme de coordination en santé mentale Aire Urbaine de l'AHBFC, décembre 2026",
        "title": "AHBFC, annuaire santé mentale Aire Urbaine",
        "edition": "décembre 2026",
        "url": "https://coordination-sante-mentale.fr/annuaire--1643810185.html",
        "archive": "https://web.archive.org/web/20261219073624id_/https://coordination-sante-mentale.fr/annuaire--1643810185.html",
        "pinned": "archive",
        "sha256": "3c6f6899cdbf5d7bf63faf741574a2002d715dd85ed44e370f448102ee1c9c68",
        "file": "ahbfc-annuaire-aire-urbaine-2026.html",
    },
    # Eure-et-Loir, 2024 booklet of the CH Henri Ey, coded by sector: the CMP of Chartres
    # shared by 28G01, 28G02 and 28G06 (pages 13 and 15; not given to 28G02, whose FINESS
    # units in Morancez and Janville it would hide), the 28G03 CMPs (page 17) and the
    # 28I01 child CMPs (page 22).
    "henri-ey-offre-2024": {
        "name": "« Offre de soins et hébergement 2024 », CH Henri Ey (Bonneval), 2024",
        "title": "CH Henri Ey, offre de soins 2024",
        "edition": "2024",
        "url": "https://www.ch-henriey.fr/Contenu/telechargement/Offre%20de%20soins%20et%20hebergement%202024.pdf",
        "archive": "https://web.archive.org/web/20261219141530id_/https://www.ch-henriey.fr/Contenu/telechargement/Offre%20de%20soins%20et%20hebergement%202024.pdf",
        "pinned": "archive",
        "sha256": "a4bf66fc4ff8bb2879e875f74a05e8f393d1302a56574b96d4983fa0931f721f",
        "file": "ch-henri-ey-offre-de-soins-2024.pdf",
    },
    # Alpes-Maritimes: the adult CMP of the CHU de Nice (06G07, its only
    # adult sector; the page does not name it), web page.
    "chu-nice-psychiatrie-consultation": {
        "name": "« Psychiatrie : consultations », site du CHU de Nice, décembre 2026",
        "title": "CHU de Nice, consultations de psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.chu-nice.fr/offre-de-soins/sante-mentale-addictologie-sante-publique-medecine-legale/psychiatrie/psychiatrie-consultation/",
        "archive": "https://web.archive.org/web/20261219141804id_/https://www.chu-nice.fr/offre-de-soins/sante-mentale-addictologie-sante-publique-medecine-legale/psychiatrie/psychiatrie-consultation/",
        "pinned": "archive",
        "sha256": "e291f2e1f5ce9a4a8077fe59df5c5dd71cad1db960cb5dc9a79d55151adc805f",
        "file": "chu-nice-psychiatrie-consultation-2026.html",
    },
    # Ille-et-Vilaine: the CMPs of the GH Rance Émeraude (Saint-Malo), web
    # pages. The adult page lists the communes of each CMP: Dinard and Combourg
    # are in 35G01, Dol-de-Bretagne in 35G02, Saint-Malo serves both.
    "ghre-cmp-adultes": {
        "name": "« CMP adultes », site du GH Rance Émeraude, décembre 2026",
        "title": "GH Rance Émeraude, CMP adultes",
        "edition": "décembre 2026",
        "url": "https://www.gh-re.fr/cmp-st-malo/5/43/156",
        "archive": "https://web.archive.org/web/20261219142126id_/https://www.gh-re.fr/cmp-st-malo/5/43/156",
        "pinned": "archive",
        "sha256": "615f72dc6e71e539aeacf8d7766e40bc8afd6f478f5af1a05bafb065b603f49a",
        "file": "ghre-cmp-adultes-2026.html",
    },
    "ghre-cmpea": {
        "name": "« CMPEA », site du GH Rance Émeraude, décembre 2026",
        "title": "GH Rance Émeraude, CMPEA",
        "edition": "décembre 2026",
        "url": "https://www.gh-re.fr/CMPEA/5/43/31",
        "archive": "https://web.archive.org/web/20261219142150id_/https://www.gh-re.fr/CMPEA/5/43/31",
        "pinned": "archive",
        "sha256": "0611d29a5af8dba443be584228420366b1600d74547f9371d4d2886fac10c864",
        "file": "ghre-cmpea-2026.html",
    },
    # Pas-de-Calais: the single adult CMP of the CH de Calais, shared by its
    # two adult sectors 62G01 and 62G02 (the page names no sector), web page.
    "ch-calais-cmp-adultes": {
        "name": "« CMP Adultes », site du CH de Calais, décembre 2026",
        "title": "CH de Calais, CMP adultes",
        "edition": "décembre 2026",
        "url": "https://www.ch-calais.fr/pole-sante-mentale-et-addictologie/cmp-adultes/",
        "archive": "https://web.archive.org/web/20261219142453id_/https://www.ch-calais.fr/pole-sante-mentale-et-addictologie/cmp-adultes/",
        "pinned": "archive",
        "sha256": "02a97fa9e850313a1f857ccfadaf2f00a2063c9092ef3b4cf70f713405ef709e",
        "file": "ch-calais-cmp-adultes-2026.html",
    },
    # Nord: the CMP Arthur Rimbaud of the EPSM Lille Métropole, shared by
    # 59G16 and 59G17 (bi-sectoral, per its URL), web page.
    "epsm-lm-cmp-arthur-rimbaud": {
        "name": "« Centre médico-psychologique bi-sectoriel Arthur Rimbaud », site de l'EPSM Lille Métropole, décembre 2026",
        "title": "EPSM Lille Métropole, CMP Arthur Rimbaud",
        "edition": "décembre 2026",
        "url": "https://www.epsm-lille-metropole.fr/structures/59g16-17/centre-medico-psychologique-bi-sectoriel-arthur-rimbaud",
        "archive": "https://web.archive.org/web/20261219142435id_/https://www.epsm-lille-metropole.fr/structures/59g16-17/centre-medico-psychologique-bi-sectoriel-arthur-rimbaud",
        "pinned": "archive",
        "sha256": "d674f6253d70089f4b4ff9b9f3efcfd40de3e31cbecb6cb0f1dc3b9f85c9de14",
        "file": "epsm-lm-cmp-arthur-rimbaud-2026.html",
    },
    # Somme: the CMP Vivier (CAPA), the only adult CMP of the EPSM de la Somme
    # in Amiens, for 80G08 (west of Amiens, no other CMP); the page names no
    # sector, web page.
    "epsm-somme-cmp-vivier": {
        "name": "« Centre Médico-Psychologique Vivier », site de l'EPSM de la Somme, décembre 2026",
        "title": "EPSM de la Somme, CMP Vivier",
        "edition": "décembre 2026",
        "url": "https://www.epsm-somme.fr/structure/centre-medico-psychologique-vivier/",
        "archive": "https://web.archive.org/web/20261219142936id_/https://www.epsm-somme.fr/structure/centre-medico-psychologique-vivier/",
        "pinned": "archive",
        "sha256": "9d668aca1cd206c181a2397597e2f0e0a67182c992122041620810ca3cf089c4",
        "file": "epsm-somme-cmp-vivier-2026.html",
    },
    # Côte-d'Or: the CMP/CATTP Beauregard, the CMP of the CHU Dijon (designated for
    # 21G01); the page names no sector, web page.
    "chu-dijon-cmp-beauregard": {
        "name": "« CMP / CATTP Beauregard », site du CHU Dijon Bourgogne, décembre 2026",
        "title": "CHU Dijon Bourgogne, CMP / CATTP Beauregard",
        "edition": "décembre 2026",
        "url": "https://www.chu-dijon.fr/service/psychiatrie-adultes/cmp-cattp-beauregard",
        "archive": "https://web.archive.org/web/20261219171942id_/https://www.chu-dijon.fr/service/psychiatrie-adultes/cmp-cattp-beauregard",
        "pinned": "archive",
        "sha256": "6b7eab53011701dd15e9765e3061189dc7077599308cf9ec5c6fd73d1286e541",
        "file": "chu-dijon-cmp-beauregard-2026.html",
    },
    # Saône-et-Loire: the EPSM 71 directory gives the CATTP and the day hospital of
    # Montceau for 71G03 (its CMP brochure is an image); no sector named. The site
    # blocks Save Page Now, so the July 2026 Wayback capture is pinned. Web page.
    "epsm71-annuaire": {
        "name": "« Annuaire des établissements », site de l'EPSM de Saône-et-Loire, juillet 2026",
        "title": "EPSM 71, annuaire des établissements",
        "edition": "juillet 2026",
        "url": "https://www.epsm71.fr/annuaire-etablissements/",
        "archive": "https://web.archive.org/web/20260717024437id_/https://www.epsm71.fr/annuaire-etablissements/",
        "pinned": "archive",
        "sha256": "c0f88484bf90a48810b0a87b86c47b530cefd248d622a7c10f1e4da97d1ec091",
        "file": "epsm71-annuaire-2026.html",
    },
    # Page « Psychiatrie adulte » du CH de Laval : CMP Laval Est, Laval Ouest et
    # Evron, sans code de secteur. Est = 53G03 (Évron, Bonchamp), Ouest = 53G02
    # (Saint-Berthevin, Loiron-Ruillé) d'après les communes ANAP. Web page.
    "chlaval-psychiatrie-adulte": {
        "name": "CH de Laval",
        "title": "Psychiatrie adulte (Service de Psychiatrie Adulte Lavallois)",
        "edition": "décembre 2026",
        "url": "https://www.chlaval.fr/services/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20261219180408id_/https://www.chlaval.fr/services/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "a2ce27f7a0e3034bd24aaa7c9dc5044364c2e630effc77a825a146ccf9f8584b",
        "file": "chlaval-psychiatrie-adulte-2026.html",
    },
    # Page « Psychiatrie adulte » du CH Annecy Genevois : secteurs 74G01-74G03 avec
    # leurs communes, CMPA avec adresse et téléphone. Utilisée pour 74G03 seulement
    # (74G01, 74G02 ont leurs CMP FINESS, que la page ne liste pas tous). Web page.
    "ch-annecy-psychiatrie-adulte": {
        "name": "CH Annecy Genevois",
        "title": "Psychiatrie adulte",
        "edition": "décembre 2026",
        "url": "https://www.ch-annecygenevois.fr/liste-des-services/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20261219180647id_/https://www.ch-annecygenevois.fr/liste-des-services/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "12cc7415590c06fcd79a818aa2cd4bd437e574dd31e970299c7bed1e470af250",
        "file": "ch-annecy-psychiatrie-adulte-2026.html",
    },
    # Gard, CHU de Nîmes. La fiche Santé.fr (ROR) du CMP adulte de la rue Hoche porte
    # le code 30G01, seul CMP connu de ce secteur (Nîmes est partagé entre secteurs sans
    # données de rue). Web page.
    "sante-fr-nimes-cmp-hoche-30g01": {
        "name": "Santé.fr",
        "title": "CMP adulte - Nîmes rue Hoche - 30G01 (CHU de Nîmes)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/nimes/chu-nimes-psychiatrie-adulte-cmpa-rue-hoche-nimes/cmp-adulte-nimes-rue-hoche-30g01",
        "archive": "https://web.archive.org/web/20261219181040id_/https://www.sante.fr/centre-medico-psychologique-cmp/nimes/chu-nimes-psychiatrie-adulte-cmpa-rue-hoche-nimes/cmp-adulte-nimes-rue-hoche-30g01",
        "pinned": "archive",
        "sha256": "85dbc695f0699ebc0359ead8cd6a7e0ca623d0c70433b563497dad7acfc899e4",
        "file": "sante-fr-nimes-cmp-hoche-30g01-2026.html",
    },
    # Hérault. Fiche Santé.fr (ROR) dont le titre porte le code de secteur :
    # consultation de psychiatrie adulte « Montpellier 1 - 34G01 » (CHU, hôpital La
    # Colombière). Montpellier est partagé entre secteurs sans données de rue. Les
    # codes du ROR ne suivent pas toujours ceux de l'ANAP (« 13G04 4ème
    # arrondissement » y est le 13G01 de l'ANAP, « 44G06 » du CH Daumezon ses
    # 44G07/44G08) : vérifier les communes ANAP du code avant de reprendre une fiche.
    # Web page.
    "sante-fr-montpellier-psy-adulte-34g01": {
        "name": "Santé.fr",
        "title": "Consultation psychiatrie adulte - Montpellier 1 - 34G01 (CHU de Montpellier)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-regional-chr/montpellier/chu-montpellier-hopital-la-colombiere/consultation-psychiatrie-adulte-montpellier-1-34g01",
        "archive": "https://web.archive.org/web/20261219181324id_/https://www.sante.fr/centre-hospitalier-regional-chr/montpellier/chu-montpellier-hopital-la-colombiere/consultation-psychiatrie-adulte-montpellier-1-34g01",
        "pinned": "archive",
        "sha256": "4c5d40d7bee85a214b16169d492d87e6b942354309cea08c23dc768c5acc2767",
        "file": "sante-fr-montpellier-psy-adulte-34g01-2026.html",
    },
    # Drôme, CH Drôme Vivarais. La page « Venir en consultation » range ses structures
    # par secteur Nord / Centre / Sud, sans code : le code vient de la commune de chaque
    # CMP. Valence étant partagée entre 26G03 (avec le Diois) et 26G04, le CMP Hugo va en
    # 26G04, qui n'avait rien. 26G02 (Santé.fr) et 26I03 (CMP de Montélimar d'un autre
    # établissement, gardé par FINESS) ne sont pas repris. Ses CMP ardéchois de Tournon et
    # Guilherand-Granges vont en 07G02 et 07I01, comme leurs unités FINESS. Web page.
    "ch-drome-vivarais-consultations": {
        "name": "CH Drôme Vivarais",
        "title": "Venir en consultation",
        "edition": "décembre 2026",
        "url": "https://www.ch-dromevivarais.fr/venir-en-consultation/",
        "archive": "https://web.archive.org/web/20261219182314id_/https://www.ch-dromevivarais.fr/venir-en-consultation/",
        "pinned": "archive",
        "sha256": "bf968cc5da88d3a219a4410cc3f6066d7872eafc27ead4cc5a031e8552d7e328",
        "file": "ch-drome-vivarais-venir-en-consultation-2026.html",
    },
    # Landes, CH de Mont-de-Marsan. La page « Secteur Landes Sud » liste les lieux de
    # consultation du secteur adulte sud ; toutes leurs communes sont en 40G03 sur l'ANAP.
    # Le site du CH a été refait depuis et la page n'existe plus (404) : seule la capture
    # de mai 2024 la garde. Repris : les lieux avec consultations médicales. Web page.
    "ch-mont-de-marsan-secteur-landes-sud": {
        "name": "CH de Mont-de-Marsan",
        "title": "Secteur Landes Sud",
        "edition": "mai 2024 (capture)",
        "url": "https://www.ch-mt-marsan.fr/psychiatrie-adulte/secteur-landes-sud-461.html",
        "archive": "https://web.archive.org/web/20240521110342id_/https://www.ch-mt-marsan.fr/psychiatrie-adulte/secteur-landes-sud-461.html",
        "pinned": "archive",
        "sha256": "2344946c04808639ce992a457363b04523505703a788cc78bc2fd296aa690942",
        "file": "ch-mont-de-marsan-secteur-landes-sud-2024.html",
    },
    # Page « Centres Médico-Psychologiques - Aide Educative à Domicile » de l'ARSEAA
    # (Pôle Guidance Infantile, secteur n°III de psychiatrie infanto-juvénile de la
    # Haute-Garonne, 31I03 sur l'ANAP) : ses 9 CMP avec adresse et téléphone. FINESS
    # n'en connaissait que les 4 hors de Toulouse. Web page.
    "arseaa-cmp-31i03": {
        "name": "ARSEAA, Pôle Guidance Infantile",
        "title": "Centres Médico-Psychologiques - Aide Educative à Domicile",
        "edition": "décembre 2026",
        "url": "https://www.arseaa.org/etablissement/centres-medico-psychologiques-aide-educative-domicile",
        "archive": "https://web.archive.org/web/20261219184422id_/https://www.arseaa.org/etablissement/centres-medico-psychologiques-aide-educative-domicile",
        "pinned": "archive",
        "sha256": "bd715e9d51cd4a0ea4f150ab6d2a9da38ef126acad95149d245a2144e5344a71",
        "file": "arseaa-cmp-31i03-2026.html",
    },
    # Haute-Garonne, CH Gérard Marchant, livret d'accueil enfants et adolescents
    # 2025 : page 32, adresses des CMP, CATTP et hôpitaux de jour du secteur enfants
    # 31I02. Repris : les CMP et le CATTP du Comminges (seul lieu du livret à
    # Saint-Gaudens, sans CMP). Les hôpitaux de jour vont en note.
    "chgm-livret-enfants": {
        "name": "CH Gérard Marchant",
        "title": "Livret d'accueil enfants et adolescents",
        "edition": "2025",
        "url": "https://www.ch-marchant.fr/automne_modules_files/pmedia/public/r36512_9_livret_accueil_enfants-adolescents_2025.pdf",
        "archive": "https://web.archive.org/web/20261219184739id_/https://www.ch-marchant.fr/automne_modules_files/pmedia/public/r36512_9_livret_accueil_enfants-adolescents_2025.pdf",
        "pinned": "archive",
        "sha256": "73c89249658d52cb3c368710eeac97b1bd905a0e642143a35801d1904901b775",
        "file": "chgm-livret-enfants-2025.pdf",
    },
    # Haute-Garonne, CHU de Toulouse, page « Consultations et soins ambulatoires
    # psychiatriques de proximité pour enfants et adolescent·es (CMP) » : les 5 CMP
    # du secteur enfants 31I01 (le service couvre le secteur 1 : une partie de
    # Toulouse et le nord du département). Web page.
    "chu-toulouse-cmp-enfants": {
        "name": "CHU de Toulouse",
        "title": "Consultations et soins ambulatoires psychiatriques de proximité pour enfants et adolescent·es (CMP)",
        "edition": "décembre 2026",
        "url": "https://www.chu-toulouse.fr/consultations-et-soins-ambulatoires-psychiatriques-de-proximite-pour-enfants-et",
        "archive": "https://web.archive.org/web/20261219185137id_/https://www.chu-toulouse.fr/consultations-et-soins-ambulatoires-psychiatriques-de-proximite-pour-enfants-et",
        "pinned": "archive",
        "sha256": "128bf5f767ee3d01166e230c7d507fd8a101ab78a1d0d7c4e60673dd725d6134",
        "file": "chu-toulouse-cmp-enfants-2026.html",
    },
    # Bas-Rhin, EPSAN, plaquette du secteur enfants 67I01 (2025) : les CPEA
    # de Schiltigheim, Bischwiller et Wissembourg (page 3).
    "epsan-plaquette-i01": {
        "name": "EPSAN",
        "title": "Plaquette du pôle de psychiatrie infanto-juvénile 67I01",
        "edition": "2025",
        "url": "https://www.ch-epsan.fr/media/websites/epsan/plaquettes-de-secteur/plaquette-i01-2025.pdf",
        "archive": "https://web.archive.org/web/20261219185512id_/https://www.ch-epsan.fr/media/websites/epsan/plaquettes-de-secteur/plaquette-i01-2025.pdf",
        "pinned": "archive",
        "sha256": "e0ffb1a9ac56d49c65c3185a97d12f5d815495fc52e78a4a86cfb4655e26dcd4",
        "file": "epsan-plaquette-i01-2025.pdf",
    },
    # Haut-Rhin, CH de Rouffach, page du pôle de psychiatrie enfants et
    # adolescents (secteur 68I02) : centres psychothérapeutiques de jour de
    # Rouffach, Cernay et Mulhouse. Web page.
    "ch-rouffach-enfants": {
        "name": "CH de Rouffach",
        "title": "Psychiatrie enfants et ados",
        "edition": "décembre 2026",
        "url": "https://www.ch-rouffach.fr/offre-de-soins/psychiatrie-enfants-et-ados/",
        "archive": "https://web.archive.org/web/20261219185835id_/https://www.ch-rouffach.fr/offre-de-soins/psychiatrie-enfants-et-ados/",
        "pinned": "archive",
        "sha256": "718d267eb5ba7e951360688b9237d1edd083092a48a987d6b105b378f932a6fa",
        "file": "ch-rouffach-enfants-2026.html",
    },
    # Child sector 21I02: the units of the child and adolescent pole of the
    # CH La Chartreuse, the only one of its designated establishments with
    # CMPs on this sector's leaflets (Dijon and the south of the Côte-d'Or).
    "chartreuse-cmp-arpege": {
        "name": "Plaquette « CMP/CATTG/HDJ Arpège », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG/HDJ Arpège",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_ARPEGE_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190158id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_ARPEGE_2026.pdf",
        "pinned": "archive",
        "sha256": "18daff87b24e15efe44f627728a590e46fa7e64641a4a6a3a09fc3c61039ab8f",
        "file": "chartreuse-cmp-arpege-2026.pdf",
    },
    "chartreuse-cmp-ombrelle": {
        "name": "Plaquette « Centre de Guidance Infantile L'Ombrelle », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, Centre de Guidance Infantile L'Ombrelle",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/plaquette_CMP_CATTG_HDJ_CGI_Ombrelle_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190218id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/plaquette_CMP_CATTG_HDJ_CGI_Ombrelle_2026.pdf",
        "pinned": "archive",
        "sha256": "5feada1358547eb9def0ac0643735380bea08439cfec446aec58465d9ef23b2c",
        "file": "chartreuse-cmp-ombrelle-2026.pdf",
    },
    "chartreuse-cmp-arlequin": {
        "name": "Plaquette « Équipe Enfance Arlequin », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, Équipe Enfance Arlequin",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Equipe_Enfance_Arlequin_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190230id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Equipe_Enfance_Arlequin_2026.pdf",
        "pinned": "archive",
        "sha256": "eef8644042889b214dd18592ecca27d0270cdb0b20d069d0a3c83546354d8e1c",
        "file": "chartreuse-cmp-arlequin-2026.pdf",
    },
    "chartreuse-cmp-esper-ado": {
        "name": "Plaquette « Esper'Ado », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, Esper'Ado",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_ESPER-ADO_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190247id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_ESPER-ADO_2026.pdf",
        "pinned": "archive",
        "sha256": "41bebed44fc7e7c69d6930aaf7366b3a6ec6343c99dfef67f313f485ed7aeeea",
        "file": "chartreuse-cmp-esper-ado-2026.pdf",
    },
    "chartreuse-cmp-rondeaux": {
        "name": "Plaquette « CMP/CATTG/HDJ Les Rondeaux », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG/HDJ Les Rondeaux",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Les_Rondeaux_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190306id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Les_Rondeaux_2026.pdf",
        "pinned": "archive",
        "sha256": "6011e13663e190bce0f663658eee17bccd0454c54cbdb45f32f9d549dbd51a40",
        "file": "chartreuse-cmp-rondeaux-2026.pdf",
    },
    "chartreuse-cmp-uspp": {
        "name": "Plaquette « Unité de Soins Petits Pas », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, Unité de Soins Petits Pas",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_USPP_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190327id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_USPP_2026.pdf",
        "pinned": "archive",
        "sha256": "020b1bc0e08c4cecd55fdd83896c1144742de7110038a496182aa6e4f312be5e",
        "file": "chartreuse-cmp-uspp-2026.pdf",
    },
    "chartreuse-cmp-upsilon": {
        "name": "Plaquette « CMP/CATTG Upsilon », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, CMP/CATTG Upsilon",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Upsilon_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190351id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_Upsilon_2026.pdf",
        "pinned": "archive",
        "sha256": "f26e4db175d150213db9082eaadaa99226bf2acb9d96352fed52f3c225445630",
        "file": "chartreuse-cmp-upsilon-2026.pdf",
    },
    "chartreuse-cmp-upmb": {
        "name": "Plaquette « Unité Père-Mère-Bébé », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, Unité Père-Mère-Bébé",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/03/Plaquette_CMP_CATTG_HDJ_Equipe_Mobile_Pere_Mere_Bebe_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190409id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/03/Plaquette_CMP_CATTG_HDJ_Equipe_Mobile_Pere_Mere_Bebe_2026.pdf",
        "pinned": "archive",
        "sha256": "a43b365588eaed67b5a3c3aae57a002c7934366154dfc6003aec81107b3b2bca",
        "file": "chartreuse-cmp-upmb-2026.pdf",
    },
    "chartreuse-cmp-simone-veil": {
        "name": "Plaquette « Centre de jour Simone Veil (Genlis) », CH La Chartreuse (Dijon), 2026",
        "title": "CH La Chartreuse, Centre de jour Simone Veil (Genlis)",
        "edition": "2026",
        "url": "https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Simone_Veil_Genlis_2026.pdf",
        "archive": "https://web.archive.org/web/20261219190421id_/https://www.ch-lachartreuse-dijon-cotedor.fr/wp-content/uploads/2026/01/Plaquette_CMP_CATTG_HDJ_Simone_Veil_Genlis_2026.pdf",
        "pinned": "archive",
        "sha256": "ed9603d0e0bbad2f5590fa4b1e7344dd2ad8dcbc656942a65d44a7e562fd6f96",
        "file": "chartreuse-cmp-simone-veil-2026.pdf",
    },
    # Côte-d'Or, CHU Dijon Bourgogne, pages du service de psychiatrie de
    # l'enfant et de l'adolescent (secteur 21I01) : consultations à l'Hôpital
    # d'enfants et CMP/CATTP d'Is-sur-Tille. Web pages.
    "chu-dijon-pedopsy": {
        "name": "CHU Dijon Bourgogne",
        "title": "Psychiatrie de l'enfant et de l'adolescent",
        "edition": "décembre 2026",
        "url": "https://www.chu-dijon.fr/service/psychiatrie-enfant-adolescent",
        "archive": "https://web.archive.org/web/20261219191118id_/https://www.chu-dijon.fr/service/psychiatrie-enfant-adolescent",
        "pinned": "archive",
        "sha256": "38dfe75fb3e4754085b5d431da2bd98ec87abb5d3159571ecc178b3dee79299f",
        "file": "chu-dijon-pedopsy-2026.html",
    },
    "chu-dijon-cmp-is-sur-tille": {
        "name": "CHU Dijon Bourgogne",
        "title": "CMP Is-sur-Tille",
        "edition": "décembre 2026",
        "url": "https://www.chu-dijon.fr/service/psychiatrie-enfant-adolescent/cmp-sur-tille",
        "archive": "https://web.archive.org/web/20261219191144id_/https://www.chu-dijon.fr/service/psychiatrie-enfant-adolescent/cmp-sur-tille",
        "pinned": "archive",
        "sha256": "c27c3098686cb7aef86911f84bfa2063f6c9a63054742ade0dec7df50d43056b",
        "file": "chu-dijon-cmp-is-sur-tille-2026.html",
    },
    # Côte-d'Or, PTSM21 « Vous souhaitez un rendez-vous », fiches du CH Robert
    # Morlevat de Semur-en-Auxois : CMP/CATTP/HDJ enfants (secteur 21I03),
    # antennes adultes de Saulieu et Montbard (secteur 21G03). Web pages.
    "ptsm21-chrm-enfants": {
        "name": "PTSM21",
        "title": "CMP CATTP HDJ Psychiatrie de l'enfant (CHRM)",
        "edition": "décembre 2026",
        "url": "https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/cmp-cattp-hdj-psychiatrie-de-lenfant-chrm/",
        "archive": "https://web.archive.org/web/20261219191655id_/https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/cmp-cattp-hdj-psychiatrie-de-lenfant-chrm/",
        "pinned": "archive",
        "sha256": "e86b19eaea010d8d4fd86c270a91d72e6c80617e943769e03a4df25d3d2385eb",
        "file": "ptsm21-chrm-enfants-2026.html",
    },
    "ptsm21-chrm-saulieu": {
        "name": "PTSM21",
        "title": "Antenne du CMP délocalisée à Saulieu (CHRM)",
        "edition": "décembre 2026",
        "url": "https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/antenne-du-cmp-delocalisee-a-saulieu-chrm/",
        "archive": "https://web.archive.org/web/20261219191801id_/https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/antenne-du-cmp-delocalisee-a-saulieu-chrm/",
        "pinned": "archive",
        "sha256": "8c26a3d4c2f7e140ecaf702bf43aa50631e1d81fde6a63146f58473202f4e32a",
        "file": "ptsm21-chrm-saulieu-2026.html",
    },
    "ptsm21-chrm-montbard": {
        "name": "PTSM21",
        "title": "Antenne du CMP délocalisée à Montbard (CHRM)",
        "edition": "décembre 2026",
        "url": "https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/antenne-du-cmp-delocalisee-a-montbard-chrm/",
        "archive": "https://web.archive.org/web/20261219191833id_/https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/antenne-du-cmp-delocalisee-a-montbard-chrm/",
        "pinned": "archive",
        "sha256": "bb5b1913b82df77c53e63cf3ceb2a003e7136d357f0fd02fb2fdd47f22f7a522",
        "file": "ptsm21-chrm-montbard-2026.html",
    },
    # Marne, EPSM de la Marne, page « Lieux de consultation » de la psychiatrie
    # de l'enfant et de l'adolescent : CMP de Châlons et Vitry (secteur 51I02),
    # d'Épernay et Sézanne (secteur 51I01). Web page.
    "epsm-marne-lieux-consultation-enfants": {
        "name": "EPSM de la Marne",
        "title": "Psychiatrie de l'enfant et de l'adolescent, lieux de consultation",
        "edition": "décembre 2026",
        "url": "https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-lenfant-et-ladolescent/lieux-consultation",
        "archive": "https://web.archive.org/web/20261219192149id_/https://www.epsm-marne.fr/nos-offres-de-soins/psychiatrie-lenfant-et-ladolescent/lieux-consultation",
        "pinned": "archive",
        "sha256": "b676d8b2db24b0d9a8d7b6af4288f4587ead0fdcd3c45c53fb24fbc7fa200299",
        "file": "epsm-marne-lieux-consultation-enfants-2026.html",
    },
    # Nièvre, CH de Nevers (GHT Nièvre), page psychiatrie : CMPEA du secteur
    # enfants 58I01 (Decize, Moulins-Engilbert, Nevers, Clamecy,
    # Cosne-sur-Loire). Web page.
    "ch-nevers-psychiatrie": {
        "name": "CH de Nevers",
        "title": "Psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.ch-nevers.fr/fr/psychiatrie",
        "archive": "https://web.archive.org/web/20261219192357id_/https://www.ch-nevers.fr/fr/psychiatrie",
        "pinned": "archive",
        "sha256": "b34a938625530c828c1049da8f65ca245b1c82ebad7a17c2398593cddd193567",
        "file": "ch-nevers-psychiatrie-2026.html",
    },
    # Meurthe-et-Moselle, Centre Psychothérapique de Nancy (site Epsytera),
    # fiches des CMP enfants et adolescents du PUPEA (secteurs 54I01, 54I02,
    # 54I04). Web pages.
    "cpn-cmp-enfants-saint-nicolas-de-port": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP – CATTG enfants et adolescents Saint-Nicolas-de-Port",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-adolescents-saint-nicolas-de-port/",
        "archive": "https://web.archive.org/web/20261219192649id_/https://epsytera.fr/cpn/cmp-enfants-adolescents-saint-nicolas-de-port/",
        "pinned": "archive",
        "sha256": "57342808a2dd27b9fa2250b48135206702b7f24db82f533fda40cb49b03d0c20",
        "file": "cpn-cmp-enfants-saint-nicolas-de-port-2026.html",
    },
    "cpn-cmp-enfants-vandoeuvre": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP enfants et adolescents Vandoeuvre-les-Nancy",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-et-adolescents-cattp-vandoeuvre/",
        "archive": "https://web.archive.org/web/20261219192721id_/https://epsytera.fr/cpn/cmp-enfants-et-adolescents-cattp-vandoeuvre/",
        "pinned": "archive",
        "sha256": "523be4263aef207927e7ff9db63efe14deb052faa350800ba44a5b586fd907ad",
        "file": "cpn-cmp-enfants-vandoeuvre-2026.html",
    },
    "cpn-cmp-enfants-essey": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP enfants et adolescents Essey-lès-Nancy",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-et-adolescents-essey/",
        "archive": "https://web.archive.org/web/20261219192752id_/https://epsytera.fr/cpn/cmp-enfants-et-adolescents-essey/",
        "pinned": "archive",
        "sha256": "416c125191b34ea5b3383816a21c79e51a1609922827ed6c5b51d544ac241334",
        "file": "cpn-cmp-enfants-essey-2026.html",
    },
    "cpn-cmp-enfants-neuves-maisons": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP enfants et adolescents Neuves-Maisons",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-et-adolescents-neuves-maisons/",
        "archive": "https://web.archive.org/web/20261219192824id_/https://epsytera.fr/cpn/cmp-enfants-et-adolescents-neuves-maisons/",
        "pinned": "archive",
        "sha256": "0bee1f405d514491781d8b7e861977e46ad608847794a8dda78ec0916add542b",
        "file": "cpn-cmp-enfants-neuves-maisons-2026.html",
    },
    "cpn-cmp-enfants-plateau-haye": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP enfants et adolescents Plateau de Haye Nancy",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-et-adolescents-plateau-haye/",
        "archive": "https://web.archive.org/web/20261219192855id_/https://epsytera.fr/cpn/cmp-enfants-et-adolescents-plateau-haye/",
        "pinned": "archive",
        "sha256": "0b82dd08b6799f7a70099f869d4693bca47b0d61e5f4ce8dfcff8bc6aa511615",
        "file": "cpn-cmp-enfants-plateau-haye-2026.html",
    },
    "cpn-cmp-enfants-pont-a-mousson": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP enfants et adolescents Pont-à-Mousson",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-et-adolescents-pont-a-mousson/",
        "archive": "https://web.archive.org/web/20261219192927id_/https://epsytera.fr/cpn/cmp-enfants-et-adolescents-pont-a-mousson/",
        "pinned": "archive",
        "sha256": "1e29316c6222b2ee6226076ee18d10cde33de8ec604db28645382f1633f1efc3",
        "file": "cpn-cmp-enfants-pont-a-mousson-2026.html",
    },
    "cpn-cmp-enfants-toul": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP – CATTG – Hôpital de jour enfants et adolescents de Toul",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-enfants-et-adolescents-toul/",
        "archive": "https://web.archive.org/web/20261219192957id_/https://epsytera.fr/cpn/cmp-enfants-et-adolescents-toul/",
        "pinned": "archive",
        "sha256": "3a1f4743ddebe030f51b22b89f976e1632c5dbf3f14e2c7060563f8d5f34bebb",
        "file": "cpn-cmp-enfants-toul-2026.html",
    },
    "cpn-cmp-enfants-luneville": {
        "name": "Centre Psychothérapique de Nancy",
        "title": "CPN, CMP et hôpital de jour enfants adolescents Lunéville",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/cpn/cmp-petite-enfance-cattp-luneville/",
        "archive": "https://web.archive.org/web/20261219193029id_/https://epsytera.fr/cpn/cmp-petite-enfance-cattp-luneville/",
        "pinned": "archive",
        "sha256": "a157e885f557b66348368943fbf816512a7ab89b3eaa7c40952300dda807f21f",
        "file": "cpn-cmp-enfants-luneville-2026.html",
    },
    # Puy-de-Dôme, CHU de Clermont-Ferrand, page de la psychiatrie de l'enfant
    # et de l'adolescent (secteur 63I03) : consultations du site Gabriel-Montpied
    # et CMP d'Issoire. Web page.
    "chu-clermont-pedopsy": {
        "name": "CHU de Clermont-Ferrand",
        "title": "Psychiatrie de l'enfant et de l'adolescent",
        "edition": "décembre 2026",
        "url": "https://www.chu-clermontferrand.fr/liste-services/psychiatrie-de-lenfant-et-de-ladolescent",
        "archive": "https://web.archive.org/web/20261219193335id_/https://www.chu-clermontferrand.fr/liste-services/psychiatrie-de-lenfant-et-de-ladolescent",
        "pinned": "archive",
        "sha256": "65b36f6481e67474ed97e94537adeb4f1cc3538d7be85852db35372a9fc57ce4",
        "file": "chu-clermont-pedopsy-2026.html",
    },
    # Haute-Vienne: the ITARD child consultation centre of the CH Esquirol
    # (Limoges), whose leaflet lists outreach consultations in Bellac, Beaubreuil
    # and Eymoutiers, all in 87I01; web page.
    "ch-esquirol-consultations-mineurs": {
        "name": "« Consultation » (public mineur), site du CH Esquirol, décembre 2026",
        "title": "CH Esquirol, consultations pour mineurs",
        "edition": "décembre 2026",
        "url": "https://www.ch-esquirol-limoges.fr/offres-de-soin/consultation/?public=minor",
        "archive": "https://web.archive.org/web/20261219193659id_/https://www.ch-esquirol-limoges.fr/offres-de-soin/consultation/?public=minor",
        "pinned": "archive",
        "sha256": "300eda63ddf03ffc5e047d3c27e9f449e451a427f60d0359786d97bb2350fa71",
        "file": "ch-esquirol-consultations-mineurs-2026.html",
    },
    # Ardennes: child CMP and CASPEA (child day centres) of the CH Bélair, assigned
    # by the ANAP sector of their commune, web pages.
    "ch-belair-la-citadelle": {
        "name": "« CMP enfants et adolescents La Citadelle », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CMP enfants et adolescents La Citadelle",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/cmp-pour-enfants-et-adolescents-et-de-perinatalite-la-citadelle/",
        "archive": "https://web.archive.org/web/20261219193915id_/https://www.ch-belair.fr/cmp-pour-enfants-et-adolescents-et-de-perinatalite-la-citadelle/",
        "pinned": "archive",
        "sha256": "f3e4d08385e36683aba5aa732b4b81936c4512047a4c9f85ceaf5fb18a10c26f",
        "file": "ch-belair-la-citadelle-2026.html",
    },
    "ch-belair-la-farandole": {
        "name": "« CASPEA La Farandole », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CASPEA La Farandole",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/caspea-la-farandole/",
        "archive": "https://web.archive.org/web/20261219193946id_/https://www.ch-belair.fr/caspea-la-farandole/",
        "pinned": "archive",
        "sha256": "8b4f097b1f92a8fe1950f6e2b2822aed68509c3b57c93b3ffdee5b7cfc0380f1",
        "file": "ch-belair-la-farandole-2026.html",
    },
    "ch-belair-l-arc-en-ciel": {
        "name": "« CASPEA L'Arc en Ciel », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CASPEA L'Arc en Ciel",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/caspea-larc-en-ciel/",
        "archive": "https://web.archive.org/web/20261219194017id_/https://www.ch-belair.fr/caspea-larc-en-ciel/",
        "pinned": "archive",
        "sha256": "9d2b655b9b7039c7d85ff865a532d07429b16f096fc6abc58fdf2c3c9171b9e1",
        "file": "ch-belair-l-arc-en-ciel-2026.html",
    },
    "ch-belair-les-libellules": {
        "name": "« CASPEA Les Libellules », site du CH Bélair, décembre 2026",
        "title": "CH Bélair, CASPEA Les Libellules",
        "edition": "décembre 2026",
        "url": "https://www.ch-belair.fr/caspea-les-libellules/",
        "archive": "https://web.archive.org/web/20261219194050id_/https://www.ch-belair.fr/caspea-les-libellules/",
        "pinned": "archive",
        "sha256": "bd01666c2f2be660c5d76bc68bb250c8126f655f9d92de129f345d1c7ea68d2d",
        "file": "ch-belair-les-libellules-2026.html",
    },
    # Meuse and Haute-Marne: child CMP directory of the GHT Coeur Grand Est
    # (CH Bar-le-Duc Fains-Véel 55I01, CH Verdun Saint-Mihiel 55I02), web page.
    "ght-coeurgrandest-cmp-enfant": {
        "name": "Page « CMP-CATTP enfant », site du GHT Coeur Grand Est, décembre 2026",
        "title": "GHT Coeur Grand Est, CMP-CATTP enfant",
        "edition": "décembre 2026",
        "url": "https://ght-coeurgrandest.fr/specialites/consultation-medico-psychologique-cmp-cattp-enfant/",
        "archive": "https://web.archive.org/web/20261219195354id_/https://ght-coeurgrandest.fr/specialites/consultation-medico-psychologique-cmp-cattp-enfant/",
        "pinned": "archive",
        "sha256": "89613ae2bd1eb3d413c575ec2314f45c3b5c068be026bdbe0f128608690e5803",
        "file": "ght-coeurgrandest-cmp-enfant-2026.html",
    },
    # Jura: child day hospital, CMP and CATTP of the CHS Saint-Ylie in Lons-le-Saunier
    # and Saint-Claude (39I02), Santé.fr pages (chsjura.fr has no child structure page).
    "sante-fr-lons-cmp-enfants-39i02": {
        "name": "« HJ CMP CATTP enfants ados Lons », Santé.fr, décembre 2026",
        "title": "Santé.fr, HJ CMP CATTP enfants ados Lons-le-Saunier",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/lons-le-saunier/hj-cmp-cattp-enfants-ados-lons",
        "archive": "https://web.archive.org/web/20261219195651id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/lons-le-saunier/hj-cmp-cattp-enfants-ados-lons",
        "pinned": "archive",
        "sha256": "0ce3600c2aad15d19f0d7a1882bc4f6019bc0fb5ccfd1542abdb0611ebdd7f14",
        "file": "sante-fr-lons-cmp-enfants-39i02-2026.html",
    },
    "sante-fr-saint-claude-cmp-enfants-39i02": {
        "name": "« HJ-CMP-CATTP enfants site CH St Claude », Santé.fr, décembre 2026",
        "title": "Santé.fr, HJ-CMP-CATTP enfants Saint-Claude",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/saint-claude/hj-cmp-cattp-enfants-site-ch-st-claude",
        "archive": "https://web.archive.org/web/20261219195715id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/saint-claude/hj-cmp-cattp-enfants-site-ch-st-claude",
        "pinned": "archive",
        "sha256": "ecb7154a113f27dd86e08ef3bc7fb1048255790864a88f265a4fd5583bc5a1a7",
        "file": "sante-fr-saint-claude-cmp-enfants-39i02-2026.html",
    },
    # Alpes-de-Haute-Provence (04): CMP and child units of the CH de Digne.
    "ars-paca-esper-guide-04": {
        "name": "Guide de santé mentale des Alpes-de-Haute-Provence (Esper Pro), ARS PACA, septembre 2025",
        "title": "ARS PACA, guide Esper Pro des Alpes-de-Haute-Provence",
        "edition": "2025-09",
        "url": "https://www.paca.ars.sante.fr/system/files/2025-09/Esper%20Pro%20Guide%20-%20inte%CC%81rieur%20V15.pdf",
        "archive": "https://web.archive.org/web/20261219200316id_/https://www.paca.ars.sante.fr/system/files/2025-09/Esper%20Pro%20Guide%20-%20inte%CC%81rieur%20V15.pdf",
        "pinned": "archive",
        "sha256": "f3a4b8cafa9429bdb31c0ca02b91f0fedff409d166ca9140291e01964030f357",
        "file": "ars-paca-esper-guide-04-2025.pdf",
    },
    # Vosges (88): adult CMPs of sector 88G03 of the CH Ravenel, one page each on epsytera.fr.
    "ch-ravenel-cmp-la-source-mirecourt": {
        "name": "Page « CMP « La Source » Mirecourt », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, CMP « La Source » Mirecourt",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-la-source-mirecourt/",
        "archive": "https://web.archive.org/web/20261219200642id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-la-source-mirecourt/",
        "pinned": "archive",
        "sha256": "06a82911f6891b1a5d727a6a3e31239b59a7dd84348a27aafb1dfce9bf5740de",
        "file": "ch-ravenel-cmp-la-source-mirecourt-2026.html",
    },
    "ch-ravenel-cattg-mirecourt": {
        "name": "Page « CATTP Mirecourt », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, CATTP Mirecourt",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-daccueil-therapeutique-a-temps-partiel-cattp-mirecourt/",
        "archive": "https://web.archive.org/web/20261219200713id_/https://epsytera.fr/ch-ravenel/centre-daccueil-therapeutique-a-temps-partiel-cattp-mirecourt/",
        "pinned": "archive",
        "sha256": "4ecc435ab7d9c606be5b90b60ec8d9f20f8b930a17b60937e1ad60367e54fd97",
        "file": "ch-ravenel-cattg-mirecourt-2026.html",
    },
    "ch-ravenel-cmp-charmes": {
        "name": "Page « Antenne CMP de Charmes », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne CMP de Charmes",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-cmp-charmes/",
        "archive": "https://web.archive.org/web/20261219200744id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-cmp-charmes/",
        "pinned": "archive",
        "sha256": "beee10d3eb0d30d93b3b6b28175a4f06790a4c390b08434f51204f783f51b6f6",
        "file": "ch-ravenel-cmp-charmes-2026.html",
    },
    "ch-ravenel-cmp-horizons-rambervillers": {
        "name": "Page « Antenne CMP « Horizons » de Rambervillers », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne CMP « Horizons » de Rambervillers",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-horizons-cmp-rambervillers/",
        "archive": "https://web.archive.org/web/20261219200815id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-horizons-cmp-rambervillers/",
        "pinned": "archive",
        "sha256": "965606caf683889a7422dbae49b02a42aa4fc1eb35f13a045d349ffe97ec8a15",
        "file": "ch-ravenel-cmp-horizons-rambervillers-2026.html",
    },
    "ch-ravenel-cmp-thaon": {
        "name": "Page « Permanence CMP de Thaon-les-Vosges », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Permanence CMP de Thaon-les-Vosges",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/permanence-centre-medico-psychologique-cmp/",
        "archive": "https://web.archive.org/web/20261219200847id_/https://epsytera.fr/ch-ravenel/permanence-centre-medico-psychologique-cmp/",
        "pinned": "archive",
        "sha256": "56ec13b5f1fe841aaa9e6dac06b0197056ecf510fa7eb2b7205635ea6310a72d",
        "file": "ch-ravenel-cmp-thaon-2026.html",
    },
    # AHB (Plouguernével), page of its child CMP of Loudéac (22I03).
    "ahb-cmpea-loudeac": {
        "name": "« Centre Médico-psychologique Enfants & Adolescents Loudéac », site de l'Association hospitalière de Bretagne, octobre 2025",
        "title": "AHB, CMPEA de Loudéac",
        "edition": "octobre 2025",
        "url": "https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-enfants-adolescents/centre-medico-psychologique-enfants-adolescents-loudeac/",
        "archive": "https://web.archive.org/web/20251028051538id_/https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-enfants-adolescents/centre-medico-psychologique-enfants-adolescents-loudeac/",
        "pinned": "archive",
        "sha256": "4d6279e5a93f16b2e601573da0fded13ad8ca2dccfc3320ac38202528214ab5f",
        "file": "ahb-cmpea-loudeac-2025.html",
    },
    # CH Sainte-Marie du Puy-en-Velay (AHSM), page « Où consulter ? » (Haute-Loire).
    "chsm-le-puy-ou-consulter": {
        "name": "« Où consulter ? », site du Centre hospitalier Sainte-Marie du Puy-en-Velay (AHSM), janvier 2025",
        "title": "CH Sainte-Marie Le Puy, où consulter",
        "edition": "janvier 2025",
        "url": "https://www.chsmlepuyenvelay.ahsm.fr/ou-consulter/",
        "archive": "https://web.archive.org/web/20250121223431id_/https://www.chsmlepuyenvelay.ahsm.fr/ou-consulter/",
        "pinned": "archive",
        "sha256": "9e3c14d9171a3b840b7a28e4b7f38f95416bae3654193d9b71a183d5b66518fe",
        "file": "chsm-le-puy-ou-consulter-2025.html",
    },
    # Santé.fr (ROR) pages with the sector code in their title: Marseille 13G15 and Cherbourg 50G01.
    "sante-fr-marseille-cmp-la-viste-13g15": {
        "name": "Fiche « CMP La Viste secteur 13g15 » du CHS Édouard Toulouse, Santé.fr, août 2026",
        "title": "Santé.fr, CMP La Viste (13G15)",
        "edition": "août 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-de-la-viste-chs-edouard-toulouse/cmp-la-viste-secteur-13g15",
        "archive": "https://web.archive.org/web/20260811200545id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-de-la-viste-chs-edouard-toulouse/cmp-la-viste-secteur-13g15",
        "pinned": "archive",
        "sha256": "7312d574866b350bb830be8f16d3698d109eee6e3a1bab960972fdbb8600d697",
        "file": "sante-fr-marseille-cmp-la-viste-13g15-2026.html",
    },
    "sante-fr-cherbourg-cattp-la-glacerie-50g01": {
        "name": "Fiche « CATTP La Glacerie 50g01 FBS » de la Fondation Bon Sauveur de la Manche, Santé.fr, juillet 2026",
        "title": "Santé.fr, CATTP La Glacerie (50G01)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/cherbourg-en-cotentin/cattp-la-glacerie-50g01-fbs",
        "archive": "https://web.archive.org/web/20260711122844id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/cherbourg-en-cotentin/cattp-la-glacerie-50g01-fbs",
        "pinned": "archive",
        "sha256": "91f1f65e4998c72456663e390427262f6d6e83ba8baf40501dc2e7be56747bdf",
        "file": "sante-fr-cherbourg-cattp-la-glacerie-50g01-2026.html",
    },
    # Santé.fr (ROR) pages of the CH des Escartons de Briançon, the designated establishment of sector 05G02 (north of the Hautes-Alpes).
    "sante-fr-briancon-cmp-lescale": {
        "name": "Fiche « CMP L'Escale - secteur nord » du CH des Escartons de Briançon, Santé.fr, avril 2026",
        "title": "Santé.fr, CMP L'Escale (Briançon)",
        "edition": "avril 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/briancon/ch-des-escartons-de-briancon/cmp-lescale-secteur-nord",
        "archive": "https://web.archive.org/web/20260421163459id_/https://www.sante.fr/centre-hospitalier-ch/briancon/ch-des-escartons-de-briancon/cmp-lescale-secteur-nord",
        "pinned": "archive",
        "sha256": "cf14b3c0b4d6891c735a1d03177804eeced371bdfe106201c67fd2af4ef1536b",
        "file": "sante-fr-briancon-cmp-lescale-2026.html",
    },
    "sante-fr-briancon-cattp": {
        "name": "Fiche « Psychiatrie CATTP » du CH des Escartons de Briançon, Santé.fr, juin 2026",
        "title": "Santé.fr, CATTP psychiatrie adulte (Briançon)",
        "edition": "juin 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/briancon/ch-des-escartons-de-briancon/psychiatrie-cattp",
        "archive": "https://web.archive.org/web/20260609020705id_/https://www.sante.fr/centre-hospitalier-ch/briancon/ch-des-escartons-de-briancon/psychiatrie-cattp",
        "pinned": "archive",
        "sha256": "fd782c1f230895999e5568042982b50dee2100a67614505b4848733a0062ce46",
        "file": "sante-fr-briancon-cattp-2026.html",
    },
    # CH Laborit page of its adult sector 4 (Châtellerault) = ANAP 86G04.
    "ch-laborit-secteur-4-chatellerault": {
        "name": "Page « Le secteur 4 : Châtellerault » du CH Henri Laborit, août 2026",
        "title": "CH Laborit, secteur 4 (Châtellerault)",
        "edition": "août 2026",
        "url": "https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-4-chatellerault/",
        "archive": "https://web.archive.org/web/20260817050444id_/https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-4-chatellerault/",
        "pinned": "archive",
        "sha256": "559ecca36a167283250aa28e68c0db2b63d4cc6d9804d2d21d92edc0fb776a29",
        "file": "ch-laborit-secteur-4-chatellerault-2026.html",
    },
    # Santé.fr (ROR) page of the adult psychiatry consultation of the CH de Thiers, designated establishment of 63G01.
    "sante-fr-thiers-consultation-psychiatrie": {
        "name": "Fiche « Consultation psychiatrie » du CH de Thiers, Santé.fr, juin 2026",
        "title": "Santé.fr, consultation psychiatrie adulte (CH Thiers)",
        "edition": "juin 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/thiers/ch-de-thiers/consultation-psychiatrie",
        "archive": "https://web.archive.org/web/20260616093033id_/https://www.sante.fr/centre-hospitalier-ch/thiers/ch-de-thiers/consultation-psychiatrie",
        "pinned": "archive",
        "sha256": "6c07591570ecda80d235500b6f2fe9e547f621b9db58ef4153c90724a25e4ec4",
        "file": "sante-fr-thiers-consultation-psychiatrie-2026.html",
    },
    # Santé.fr (ROR) pages with the sector code in their title: CHU Montpellier sector 34G03 (Lunel and Montpellier Pompignane).
    "sante-fr-lunel-cmp-pagnol-34g03": {
        "name": "Fiche « CMP adulte Pagnol - Lunel - 34g03 » du CHU de Montpellier, Santé.fr, juin 2026",
        "title": "Santé.fr, CMP Pagnol Lunel (34G03)",
        "edition": "juin 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lunel/chu-montpellier-psychiatrie-adulte-cmp-pagnol-lunel/cmp-adulte-pagnol-lunel-34g03",
        "archive": "https://web.archive.org/web/20260618071924id_/https://www.sante.fr/centre-medico-psychologique-cmp/lunel/chu-montpellier-psychiatrie-adulte-cmp-pagnol-lunel/cmp-adulte-pagnol-lunel-34g03",
        "pinned": "archive",
        "sha256": "73e18a82f870644109b2da810a05e56b973d6e86da297df5fdeaf427840f41e1",
        "file": "sante-fr-lunel-cmp-pagnol-34g03-2026.html",
    },
    "sante-fr-montpellier-cmp-pompignane-34g03": {
        "name": "Fiche « CMP adulte - Montpellier Pompignane - 34g03 » du CHU de Montpellier, Santé.fr, octobre 2023",
        "title": "Santé.fr, CMP Pompignane Montpellier (34G03)",
        "edition": "octobre 2023",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/montpellier/chu-montpellier-psychiatrie-adulte-cmp-cattp-michel-pompignane-montpellier/cmp-adulte-montpellier-pompignane-34g03",
        "archive": "https://web.archive.org/web/20231031131922id_/https://www.sante.fr/centre-medico-psychologique-cmp/montpellier/chu-montpellier-psychiatrie-adulte-cmp-cattp-michel-pompignane-montpellier/cmp-adulte-montpellier-pompignane-34g03",
        "pinned": "archive",
        "sha256": "55bc66a643553a31c5a443d9363c850a73978d0fee6302e32978387999d97d90",
        "file": "sante-fr-montpellier-cmp-pompignane-34g03-2023.html",
    },
    # Santé.fr (ROR) page of the adult CMP of Rioz (AHBFC), sector 70G04.
    "sante-fr-rioz-cmpa": {
        "name": "Fiche « CMPA Rioz » de l'AHBFC, Santé.fr, juillet 2026",
        "title": "Santé.fr, CMP adultes de Rioz (AHBFC)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/rioz/cmpa-rioz/chs-st-remy-et-nfc-cmpa-rioz",
        "archive": "https://web.archive.org/web/20260717210939id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/rioz/cmpa-rioz/chs-st-remy-et-nfc-cmpa-rioz",
        "pinned": "archive",
        "sha256": "92cb4b7bf28c522125ff7a417c988258576566ac097827e56ff1415fc465fd76",
        "file": "sante-fr-rioz-cmpa-2026.html",
    },
    # Santé.fr (ROR) pages of the adult and child CMP of Montceau-les-Mines (EPSM 71), sectors 71G03 and 71I02.
    "sante-fr-montceau-cmp-adulte": {
        "name": "Fiche « CMP adulte Montceau » de l'EPSM 71, Santé.fr, août 2026",
        "title": "Santé.fr, CMP adulte de Montceau-les-Mines (EPSM 71)",
        "edition": "août 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montceau-les-mines/hopital-de-jour-saint-exupery/cmp-adulte-montceau",
        "archive": "https://web.archive.org/web/20260809080237id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montceau-les-mines/hopital-de-jour-saint-exupery/cmp-adulte-montceau",
        "pinned": "archive",
        "sha256": "5a676ede92a94836fac66b5659d1a4838bbfb8c41fb98bc486252beb6d3285c7",
        "file": "sante-fr-montceau-cmp-adulte-2026.html",
    },
    "sante-fr-montceau-cmp-enfant": {
        "name": "Fiche « CMP enfant Montceau » de l'EPSM 71, Santé.fr, août 2026",
        "title": "Santé.fr, CMP enfant de Montceau-les-Mines (EPSM 71)",
        "edition": "août 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montceau-les-mines/hopital-de-jour-saint-exupery/cmp-enfant-montceau",
        "archive": "https://web.archive.org/web/20260811134918id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montceau-les-mines/hopital-de-jour-saint-exupery/cmp-enfant-montceau",
        "pinned": "archive",
        "sha256": "e23496653d68537680eab83503403e34122eb17a8df46877e34f943841f5c7b8",
        "file": "sante-fr-montceau-cmp-enfant-2026.html",
    },
    # Santé.fr (ROR) pages of CH du Rouvray units in Le Petit-Quevilly (76G09) and Le Grand-Quevilly (76G04).
    "sante-fr-petit-quevilly-cmp": {
        "name": "Fiche « CMP du CH de Petit-Quevilly » du CH du Rouvray, Santé.fr, juillet 2026",
        "title": "Santé.fr, CMP adultes du Petit-Quevilly (CH du Rouvray)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/le-petit-quevilly/cmp-cattp-adultes-petit-quevilly/cmp-du-ch-de-petit-quevilly",
        "archive": "https://web.archive.org/web/20260716074825id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/le-petit-quevilly/cmp-cattp-adultes-petit-quevilly/cmp-du-ch-de-petit-quevilly",
        "pinned": "archive",
        "sha256": "32b0c9d935f93d95e43116721dbb238613dbed90622b57976a6334abdd605575",
        "file": "sante-fr-petit-quevilly-cmp-2026.html",
    },
    "sante-fr-grand-quevilly-cattp-arcades": {
        "name": "Fiche « CATTP de Grand-Quevilly Arcades » du CH du Rouvray, Santé.fr, juillet 2026",
        "title": "Santé.fr, CATTP adultes Les Arcades, Grand-Quevilly (CH du Rouvray)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/le-grand-quevilly/cmp-cattp-adultes-enfants-gd-quevilly/cattp-de-grand-quevilly-arcades",
        "archive": "https://web.archive.org/web/20260722140655id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/le-grand-quevilly/cmp-cattp-adultes-enfants-gd-quevilly/cattp-de-grand-quevilly-arcades",
        "pinned": "archive",
        "sha256": "8171dc3a8c3e623b7d1f996a11a3832b35d932eb4586ea98a7d7808fd0ee563b",
        "file": "sante-fr-grand-quevilly-cattp-arcades-2026.html",
    },
    # Santé.fr (ROR) pages of the adult CMP and CATTP of Brioude (CH Sainte-Marie Le Puy), sector 43G04.
    "sante-fr-brioude-cmp-adultes": {
        "name": "Fiche « CHSM43 CMP adultes Brioude », Santé.fr, mai 2026",
        "title": "Santé.fr, CMP adultes de Brioude (CH Sainte-Marie)",
        "edition": "mai 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/brioude/chsm43-cmp-adultes-brioude",
        "archive": "https://web.archive.org/web/20260510043548id_/https://www.sante.fr/centre-medico-psychologique-cmp/brioude/chsm43-cmp-adultes-brioude",
        "pinned": "archive",
        "sha256": "6f631461eb7afc97e023abdd212df578907bf17ea4322ba6456e8118d338b707",
        "file": "sante-fr-brioude-cmp-adultes-2026.html",
    },
    "sante-fr-brioude-cattp-adultes": {
        "name": "Fiche « CHSM 43 CATTP adultes Brioude », Santé.fr, mai 2026",
        "title": "Santé.fr, CATTP adultes de Brioude (CH Sainte-Marie)",
        "edition": "mai 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/brioude/chsm-43-cattp-adultes-brioude",
        "archive": "https://web.archive.org/web/20260508144450id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/brioude/chsm-43-cattp-adultes-brioude",
        "pinned": "archive",
        "sha256": "f13d83ae5e60f37e79032e68931a56c098d63d5631449b334485c0a1723a21ba",
        "file": "sante-fr-brioude-cattp-adultes-2026.html",
    },
    # Santé.fr (ROR) page of the adolescent CMP Basquiat in Belfort, sector 90I01.
    "sante-fr-belfort-cmp-basquiat": {
        "name": "Fiche « Cmp adolescent basquiat », Santé.fr, juillet 2026",
        "title": "Santé.fr, CMP adolescent Basquiat (Belfort)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/belfort/centre-medico-psychologique-adolescent-basquiat/cmp-adolescent-basquiat",
        "archive": "https://web.archive.org/web/20260717050813id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/belfort/centre-medico-psychologique-adolescent-basquiat/cmp-adolescent-basquiat",
        "pinned": "archive",
        "sha256": "6c05e2b5a0860274ba3ebbcf2ef0967a753d9706bf5d7dc035a967f940e3becf",
        "file": "sante-fr-belfort-cmp-basquiat-2026.html",
    },
    # Santé.fr (ROR) page of the adult CMP of Montbéliard (AHBFC), sector 25G06.
    "sante-fr-montbeliard-cmpa": {
        "name": "Fiche « Cmpa montbeliard », Santé.fr, juillet 2026",
        "title": "Santé.fr, CMP adultes de Montbéliard (AHBFC)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montbeliard/cmpa-montbeliard",
        "archive": "https://web.archive.org/web/20260715144239id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montbeliard/cmpa-montbeliard",
        "pinned": "archive",
        "sha256": "6a1d45e76f28c4612e08b884807a625bb57f5db5ced6387a9976689994905ee1",
        "file": "sante-fr-montbeliard-cmpa-2026.html",
    },
    # Creuse, CH La Valette (Saint-Vaury). Its care directory (version V0923, online
    # in 2025) gives every adult and child centre with address and phone. Creuse
    # has two adult sectors (ANAP): the centres of Bourganeuf, Blessac, La
    # Souterraine and Saint-Vaury are in communes of 23G01, those of Guéret,
    # Évaux-les-Bains and Boussac in 23G02; the child units all go to 23I01.
    "ch-la-valette-repertoire": {
        "name": "« Répertoire de l'offre de soins », CH La Valette, version de septembre 2023 (en ligne en 2025)",
        "title": "CH La Valette, répertoire de l'offre de soins",
        "edition": "2023",
        "url": "https://www.ch-st-vaury.fr/uploads/2025/04/Repertoire-de-loffre-de-soins.pdf",
        "archive": "https://web.archive.org/web/20261220001147id_/https://www.ch-st-vaury.fr/uploads/2025/04/Repertoire-de-loffre-de-soins.pdf",
        "pinned": "archive",
        "sha256": "80cd7e3618027f85491d295a0fe11a18e48dae9506f62be65e84101334a7f75f",
        "file": "ch-la-valette-repertoire-2023.pdf",
    },
    # Deux-Sèvres, CH de Niort: page of its CMP of Saint-Maixent-l'École, sector 79G03.
    "ch-niort-cmp-saint-maixent": {
        "name": "Page « Centre médico-psychologique de Saint-Maixent », CH de Niort, février 2026",
        "title": "CH de Niort, CMP de Saint-Maixent",
        "edition": "février 2026",
        "url": "https://www.ch-niort.fr/patients-residents-et-accompagnants/nos-services/centre-medico-psychologique-de-saint-maixent",
        "archive": "https://web.archive.org/web/20260215015854id_/https://www.ch-niort.fr/patients-residents-et-accompagnants/nos-services/centre-medico-psychologique-de-saint-maixent",
        "pinned": "archive",
        "sha256": "c2ecacfba2b50f4cbabb3e9c5c44410266ebc227c25a304014d4a2433dff8570",
        "file": "ch-niort-cmp-saint-maixent-2026.html",
    },
    # Loire, CHU de Saint-Étienne: page of its psychiatry sector GIER. Its CMP is in
    # Saint-Chamond (42G11 on the ANAP map, and FINESS codes it 42g11); its CATTP
    # and mobile team are in Rive-de-Gier, a commune of 42G08.
    "chu-saint-etienne-psy-gier": {
        "name": "Page « Psychiatrie Secteur GIER, pour une consultation », CHU de Saint-Étienne, mars 2025",
        "title": "CHU de Saint-Étienne, psychiatrie secteur Gier",
        "edition": "mars 2025",
        "url": "https://www.chu-st-etienne.fr/Offre_De_Soins/Psy_GIER/Consultation",
        "archive": "https://web.archive.org/web/20251014230034id_/https://www.chu-st-etienne.fr/Offre_De_Soins/Psy_GIER/Consultation",
        "pinned": "archive",
        "sha256": "5489e69f0efcc3d37ce760b31a430b55a77ddce0ac3c9d85c711a1f974387050",
        "file": "chu-saint-etienne-psy-gier-2025.html",
    },
    # Hérault, UNAFAM Hérault: page describing the seven CHU de Montpellier sectors
    # with their extra-muros units, without code. "Nord-Est" is 34G07: its towns
    # (Prades-le-Lez, Grabels, Montferrier, Clapiers, cantons of Claret,
    # Saint-Martin-de-Londres, Les Matelles) are those of 34G07 on the ANAP map.
    # "Mèze" covers the canton of Mèze (34G08 on the ANAP map, filled by FINESS)
    # plus Saint-Jean-de-Védas, Fabrègues and part of Montpellier, which are
    # exactly 34G06: its Montpellier unit (CATTP Le Grand Chemin) goes there.
    # "Ville II" is 34G02: the Santé.fr URLs of its Clinique Le Guilhem end in
    # "montpellier-2-34g02", and those of the CATTP Le Grand Chemin in
    # "34g02-34g06", so that CATTP serves both sectors.
    "unafam-herault-sectorisation": {
        "name": "Page « La sectorisation », UNAFAM Hérault, avril 2025",
        "title": "UNAFAM Hérault, la sectorisation",
        "edition": "avril 2025",
        "url": "https://www.unafam.org/herault/la-sectorisation",
        "archive": "https://web.archive.org/web/20260720224247id_/https://www.unafam.org/herault/la-sectorisation",
        "pinned": "archive",
        "sha256": "457d77cc062a8cb5f6a9d61417b27be41780cbc422380af4bacf5ef7f172eef4",
        "file": "unafam-herault-sectorisation-2025.html",
    },
    # Vosges (88): CMP, CATTP and day hospitals of the other sectors of the CH Ravenel, one page each on epsytera.fr.
    "ch-ravenel-cmp-cmp-neufchateau": {
        "name": "Page « Antenne Centre Médico-Psychologique (CMP) Neufchâteau », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique (CMP) Neufchâteau",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-neufchateau/",
        "archive": "https://web.archive.org/web/20261219201136id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-neufchateau/",
        "pinned": "archive",
        "sha256": "6065018e416e2a7200c47d10c680d742b47a10768819c58742fe3ba9acc1dae5",
        "file": "ch-ravenel-cmp-cmp-neufchateau-2026.html",
    },
    "ch-ravenel-cmp-cmp-vittel": {
        "name": "Page « Antenne Centre Médico-Psychologique (CMP) Vittel », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique (CMP) Vittel",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-vittel/",
        "archive": "https://web.archive.org/web/20261220001156id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-vittel/",
        "pinned": "archive",
        "sha256": "2f12ab1c01bdeca3d9111b1b4a243b8c6f59ecca9b9a507fd80e3ccf9e90a619",
        "file": "ch-ravenel-cmp-cmp-vittel-2026.html",
    },
    "ch-ravenel-cmp-cmp-de-darney": {
        "name": "Page « Antenne Centre Médico-Psychologique (CMP) Darney », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique (CMP) Darney",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-cmp-de-darney/",
        "archive": "https://web.archive.org/web/20261220001250id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-cmp-de-darney/",
        "pinned": "archive",
        "sha256": "b2223c303ef9d095280abe7db7629f450a235fb0292eee7e58a74da52d617f17",
        "file": "ch-ravenel-cmp-cmp-de-darney-2026.html",
    },
    "ch-ravenel-hj-hj-vittel": {
        "name": "Page « Hôpital de jour (HJ) Vittel », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de jour (HJ) Vittel",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-hj-vittel/",
        "archive": "https://web.archive.org/web/20261220001343id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-hj-vittel/",
        "pinned": "archive",
        "sha256": "b0505d6251b2d13c5609f55f19d335713c515a8b9e0807e058cd7ab05ce3bc85",
        "file": "ch-ravenel-hj-hj-vittel-2026.html",
    },
    "ch-ravenel-cmp-remiremont": {
        "name": "Page « Centre Médico-Psychologique (CMP) Remiremont », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Remiremont",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-remiremont-2/",
        "archive": "https://web.archive.org/web/20261220001435id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-remiremont-2/",
        "pinned": "archive",
        "sha256": "1c47e62c3cf03c78bfc7a4a2a428f78c9c8934286a3b51da36d248ed274f4351",
        "file": "ch-ravenel-cmp-remiremont-2026.html",
    },
    "ch-ravenel-cmp-cmppa-remiremont": {
        "name": "Page « Centre Médico Psychologique pour Personnes Âgées (CMPPA) Remiremont », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico Psychologique pour Personnes Âgées (CMPPA) Remiremont",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-pour-personnes-agees-cmppa-remiremont/",
        "archive": "https://web.archive.org/web/20261220001529id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-pour-personnes-agees-cmppa-remiremont/",
        "pinned": "archive",
        "sha256": "a507d98c0ccd1e9e35298a0f5160e0cbdf4441884eb8e21402688e37873eb238",
        "file": "ch-ravenel-cmp-cmppa-remiremont-2026.html",
    },
    "ch-ravenel-cattp-cattp-remiremont": {
        "name": "Page « Centre d’Accueil Thérapeutique et de Temps de Groupe (CATTG) Remiremont », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre d’Accueil Thérapeutique et de Temps de Groupe (CATTG) Remiremont",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-daccueil-therapeutique-a-temps-partiel-cattp-remiremont/",
        "archive": "https://web.archive.org/web/20261220001718id_/https://epsytera.fr/ch-ravenel/centre-daccueil-therapeutique-a-temps-partiel-cattp-remiremont/",
        "pinned": "archive",
        "sha256": "0d5dd167de8eb8e2d7ec3bfdda2012a9fdd4bf57709f0b4aab9912a8d1a0b08f",
        "file": "ch-ravenel-cattp-cattp-remiremont-2026.html",
    },
    "ch-ravenel-cmp-cmp-gerardmer": {
        "name": "Page « Antenne Centre Médico Psychologique (CMP) Gérardmer », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico Psychologique (CMP) Gérardmer",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-cmp-gerardmer/",
        "archive": "https://web.archive.org/web/20261220001809id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-cmp-gerardmer/",
        "pinned": "archive",
        "sha256": "30bff667536eadd05c42001d2ce5ba02588f5b2f0e04febb773720184de9b362",
        "file": "ch-ravenel-cmp-cmp-gerardmer-2026.html",
    },
    "ch-ravenel-hj-la-roche-darma-remiremont": {
        "name": "Page « Hôpital de Jour La Roche d’Arma – Remiremont », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de Jour La Roche d’Arma – Remiremont",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-la-roche-darma-remiremont/",
        "archive": "https://web.archive.org/web/20261220001902id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-la-roche-darma-remiremont/",
        "pinned": "archive",
        "sha256": "409182a0f17a96850f61334f3dc78ac44112cc3b731a3534d446ce10005b2aff",
        "file": "ch-ravenel-hj-la-roche-darma-remiremont-2026.html",
    },
    "ch-ravenel-cmp-epinal": {
        "name": "Page « Centre Médico-Psychologique (CMP) Epinal », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Epinal",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-epinal/",
        "archive": "https://web.archive.org/web/20261220002042id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-epinal/",
        "pinned": "archive",
        "sha256": "e2a0fe05b5dd3af9ba434c6f9309eee0e2374d7a72a02549a5dbe49dc978836f",
        "file": "ch-ravenel-cmp-epinal-2026.html",
    },
    "ch-ravenel-cmp-xertigny": {
        "name": "Page « Antenne Centre Médico-Psychologique Xertigny », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique Xertigny",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-2/",
        "archive": "https://web.archive.org/web/20261220002139id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-2/",
        "pinned": "archive",
        "sha256": "7478660b45d397153b4d9bda8811eb40881fe2e4fae8cc4992dd7edcafea9185",
        "file": "ch-ravenel-cmp-xertigny-2026.html",
    },
    "ch-ravenel-cattg-epinal": {
        "name": "Page « Centre d’Accueil Thérapeutique et de Temps de Groupe (CATTG) Epinal », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre d’Accueil Thérapeutique et de Temps de Groupe (CATTG) Epinal",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique/",
        "archive": "https://web.archive.org/web/20261220002234id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique/",
        "pinned": "archive",
        "sha256": "767b7e14f1a96f31a33a9585595a03a05f037d0c6fd63f2ba48f63b9c10f736f",
        "file": "ch-ravenel-cattg-epinal-2026.html",
    },
    "ch-ravenel-hj-epinal": {
        "name": "Page « Hôpital de Jour Épinal », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de Jour Épinal",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-epinal/",
        "archive": "https://web.archive.org/web/20261220002326id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-epinal/",
        "pinned": "archive",
        "sha256": "ea69087709ceddfbeacddf20e095405a4bf3f200354402173b98da50492e1d84",
        "file": "ch-ravenel-hj-epinal-2026.html",
    },
    "ch-ravenel-cmp-cmp-saint-die-des-vosges": {
        "name": "Page « Centre Médico-Psychologique (CMP) et le Centre Médico-Psychologique pour Personnes Âgées (CMPPA) Saint-Dié-des-Vosges », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) et le Centre Médico-Psychologique pour Personnes Âgées (CMPPA) Saint-Dié-des-Vosges",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-saint-die-des-vosges/",
        "archive": "https://web.archive.org/web/20261220002420id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-saint-die-des-vosges/",
        "pinned": "archive",
        "sha256": "e0dc20aa887a0f46a7e635bb2503ac78d509ea07e70522c94c7e8de790167ffd",
        "file": "ch-ravenel-cmp-cmp-saint-die-des-vosges-2026.html",
    },
    "ch-ravenel-cattp-saint-die-des-vosges": {
        "name": "Page « Centre d’Accueil Thérapeutique à Temps Partiel à Saint-Dié-des-Vosges », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre d’Accueil Thérapeutique à Temps Partiel à Saint-Dié-des-Vosges",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-dacceuil-therapeutique-a-temps-partiel-a-saint-die-des-vosges/",
        "archive": "https://web.archive.org/web/20261220002514id_/https://epsytera.fr/ch-ravenel/centre-dacceuil-therapeutique-a-temps-partiel-a-saint-die-des-vosges/",
        "pinned": "archive",
        "sha256": "8a37fa0988f9d3577bc267624a2f5c54eb97bdd872ca0ba9751acbbf217adc7c",
        "file": "ch-ravenel-cattp-saint-die-des-vosges-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-neufchateau": {
        "name": "Page « Centre Médico-Psychologique (CMP) Enfants et Adolescents Neufchâteau », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Enfants et Adolescents Neufchâteau",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-neufchateau/",
        "archive": "https://web.archive.org/web/20261220002606id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-neufchateau/",
        "pinned": "archive",
        "sha256": "8c81c19a5e9341aef215e5456a83844ba7200f137776396bc84afc5401ceb551",
        "file": "ch-ravenel-cmp-cmp-enfants-neufchateau-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-rambervillers": {
        "name": "Page « Centre Médico-Psychologique (CMP) Enfants et Adolescents Rambervillers », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Enfants et Adolescents Rambervillers",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-rambervillers/",
        "archive": "https://web.archive.org/web/20261220002658id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-rambervillers/",
        "pinned": "archive",
        "sha256": "04f5e796ca637857d59b910c122798e07a2503db49491a17cf5c55fa501902b2",
        "file": "ch-ravenel-cmp-cmp-enfants-rambervillers-2026.html",
    },
    "ch-ravenel-cmp-enfants-cmp-mirecourt": {
        "name": "Page « Antenne Centre Médico-Psychologique pour Enfants et Adolescents (CMP) Mirecourt », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique pour Enfants et Adolescents (CMP) Mirecourt",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-pour-enfants-et-adolescents-cmp-mirecourt/",
        "archive": "https://web.archive.org/web/20261220002750id_/https://epsytera.fr/ch-ravenel/antenne-centre-medico-psychologique-pour-enfants-et-adolescents-cmp-mirecourt/",
        "pinned": "archive",
        "sha256": "2e7295f66eb79d55c3092f156bdf64e788779fd33ebc7dc24ded171265d6c5c2",
        "file": "ch-ravenel-cmp-enfants-cmp-mirecourt-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-bruyeres": {
        "name": "Page « Dispositif d’accueil et d’orientation de Bruyères (Enfants et Adolescents) », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Dispositif d’accueil et d’orientation de Bruyères (Enfants et Adolescents)",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-bruyeres/",
        "archive": "https://web.archive.org/web/20261220002949id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-bruyeres/",
        "pinned": "archive",
        "sha256": "862a5ca8d0694c93c61eaf9204ffe6c529c6f3b95246e260ed02f2eb64f5b4f8",
        "file": "ch-ravenel-cmp-cmp-enfants-bruyeres-2026.html",
    },
    "ch-ravenel-cmp-adolescent-epinal": {
        "name": "Page « Centre Médico-Psychologique Adolescent Epinal », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique Adolescent Epinal",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-adolescent-epinal/",
        "archive": "https://web.archive.org/web/20261220003042id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-adolescent-epinal/",
        "pinned": "archive",
        "sha256": "3885f4e4e61655afec3a7587ea3d037701fef01ae4646d647e49fb51cc990844",
        "file": "ch-ravenel-cmp-adolescent-epinal-2026.html",
    },
    "ch-ravenel-cmp-enfantepinal": {
        "name": "Page « Centre Médico-Psychologique (CMP) Enfant Epinal », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Enfant Epinal",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-enfantepinal/",
        "archive": "https://web.archive.org/web/20261220003139id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-enfantepinal/",
        "pinned": "archive",
        "sha256": "5eae982a4186c55af396c53731a7debfcbbefcb30c02c13936c3be47848db032",
        "file": "ch-ravenel-cmp-enfantepinal-2026.html",
    },
    "ch-ravenel-hj-enfant-hj-mirecourt": {
        "name": "Page « Hôpital de Jour Enfant (HJ) Mirecourt », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de Jour Enfant (HJ) Mirecourt",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-mirecourt/",
        "archive": "https://web.archive.org/web/20261220003228id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-mirecourt/",
        "pinned": "archive",
        "sha256": "dba728a8e2d7e1d8ed36234ca2b3206118130a9dadb652ecc0b5d80b11e9d54a",
        "file": "ch-ravenel-hj-enfant-hj-mirecourt-2026.html",
    },
    "ch-ravenel-hj-enfant-hj-epinal": {
        "name": "Page « Hôpital de Jour Enfant (HJ) Epinal », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de Jour Enfant (HJ) Epinal",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-epinal/",
        "archive": "https://web.archive.org/web/20261220003411id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-epinal/",
        "pinned": "archive",
        "sha256": "03c73dacc631c0f2407c46097a0236db91c8a52af087d97111e1b5495d1050be",
        "file": "ch-ravenel-hj-enfant-hj-epinal-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-charmes": {
        "name": "Page « Antenne Centre Médico-Psychologique (CMP) Enfants et Adolescents Charmes », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique (CMP) Enfants et Adolescents Charmes",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-charmes/",
        "archive": "https://web.archive.org/web/20261220003507id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-charmes/",
        "pinned": "archive",
        "sha256": "91520992eb80b6d53c8505dcd3a5caad4de6e626ad4f4c46693fcc09685c15aa",
        "file": "ch-ravenel-cmp-cmp-enfants-charmes-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-vittel-2": {
        "name": "Page « Centre Médico-Psychologique (CMP) Enfants et Adolescents Vittel », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Enfants et Adolescents Vittel",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-vittel-2/",
        "archive": "https://web.archive.org/web/20261220003559id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-vittel-2/",
        "pinned": "archive",
        "sha256": "63c4a96d9bbad916e5ad83dfd93e5445ed60a1d35e92002a4f7fc9746ca2128f",
        "file": "ch-ravenel-cmp-cmp-enfants-vittel-2-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-remiremont": {
        "name": "Page « Centre Médico-Psychologique (CMP) Enfants et Adolescents Remiremont », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Enfants et Adolescents Remiremont",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-remiremont/",
        "archive": "https://web.archive.org/web/20261220003651id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-remiremont/",
        "pinned": "archive",
        "sha256": "9ecf9ab235b1c0a4d0e5b98f11540fd88ca817e23d3057bb1aaafb63af839ea4",
        "file": "ch-ravenel-cmp-cmp-enfants-remiremont-2026.html",
    },
    "ch-ravenel-hj-enfant-hj-remiremont": {
        "name": "Page « Hôpital de Jour Enfant (HJ) Remiremont », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de Jour Enfant (HJ) Remiremont",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-remiremont/",
        "archive": "https://web.archive.org/web/20261220003743id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-remiremont/",
        "pinned": "archive",
        "sha256": "dbed603296289fc06b07be96025b5c75f4fa51ad934ec28054348956dc2238ec",
        "file": "ch-ravenel-hj-enfant-hj-remiremont-2026.html",
    },
    "ch-ravenel-cmp-cmp-enfants-saint-die-des-vosges": {
        "name": "Page « Centre Médico-Psychologique (CMP) Enfants et Adolescents Saint-Dié-des-Vosges », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Centre Médico-Psychologique (CMP) Enfants et Adolescents Saint-Dié-des-Vosges",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-saint-die-des-vosges/",
        "archive": "https://web.archive.org/web/20261220003835id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-enfants-et-adolescents-saint-die-des-vosges/",
        "pinned": "archive",
        "sha256": "843cb1c4019d21e324accfe227542482598f72c203464ead75f99083f2029295",
        "file": "ch-ravenel-cmp-cmp-enfants-saint-die-des-vosges-2026.html",
    },
    "ch-ravenel-hj-enfant-hj-saint-die-des-vosges": {
        "name": "Page « Hôpital de Jour Enfant (HJ) Saint-Dié-des-Vosges », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Hôpital de Jour Enfant (HJ) Saint-Dié-des-Vosges",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-saint-die-des-vosges/",
        "archive": "https://web.archive.org/web/20261220003927id_/https://epsytera.fr/ch-ravenel/hopital-de-jour-enfant-hj-saint-die-des-vosges/",
        "pinned": "archive",
        "sha256": "0a5bdcac421e0056a8c2a3d467b07e3cf5a713edf3fb73bd60151067de1024bc",
        "file": "ch-ravenel-hj-enfant-hj-saint-die-des-vosges-2026.html",
    },
    "ch-ravenel-cmp-enfants-gerardmer": {
        "name": "Page « Antenne Centre Médico-Psychologique Enfants et adolescents (CMP) Gérardmer », site Epsytera du CH Ravenel, décembre 2026",
        "title": "CH Ravenel, Antenne Centre Médico-Psychologique Enfants et adolescents (CMP) Gérardmer",
        "edition": "décembre 2026",
        "url": "https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-remiremont/",
        "archive": "https://web.archive.org/web/20261220004018id_/https://epsytera.fr/ch-ravenel/centre-medico-psychologique-cmp-remiremont/",
        "pinned": "archive",
        "sha256": "da12514e41c9afd9064e536367cc653df09100cf8d3e9d59bdd0d4c909894e18",
        "file": "ch-ravenel-cmp-enfants-gerardmer-2026.html",
    },
    # Santé.fr (ROR) page with the sector code in its title: USSAP, adult CMP Marcou 3
    # of Carcassonne (11G03). Carcassonne is split between 11G02 and 11G03 on the ANAP map.
    "sante-fr-carcassonne-cmp-adulte-11g03": {
        "name": "Fiche « Cmp adulte - carcassonne - 11g03 » de l'USSAP, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Carcassonne (11G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/carcassonne/ussap-chs-psychiatrie-adulte-cmp-cattp-marcou-3-carcassonne/cmp-adulte-carcassonne-11g03",
        "archive": "https://web.archive.org/web/20261220101924id_/https://www.sante.fr/centre-medico-psychologique-cmp/carcassonne/ussap-chs-psychiatrie-adulte-cmp-cattp-marcou-3-carcassonne/cmp-adulte-carcassonne-11g03",
        "pinned": "archive",
        "sha256": "d8a9634392cd6109f1f801c1de385e9bd587d4c1edc5a9c0fb46b35c622f741b",
        "file": "sante-fr-carcassonne-cmp-adulte-11g03-2026.html",
    },
    # Santé.fr (ROR) pages with the sector code in their title, for sectors
    # without any structure: USSAP CMP Marcou 2 of Carcassonne (11G02), AP-HM
    # CMP Lafon (13G02, Marseille 5e and 6e) and CMP Michelet (13G06), CATTP
    # of Vienne (38G14, ESMPI). 04 91 38 00 00 is the AP-HM switchboard.
    "sante-fr-carcassonne-cmp-adulte-11g02": {
        "name": "Fiche « Cmp adulte - 11g02 - carcassonne » de l'USSAP, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Carcassonne (11G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/carcassonne/ussap-chs-psychiatrie-adulte-cmp-citfa-emgp-empp-marcou-2-carcassonne/cmp-adulte-11g02-carcassonne",
        "archive": "https://web.archive.org/web/20261220102140id_/https://www.sante.fr/centre-medico-psychologique-cmp/carcassonne/ussap-chs-psychiatrie-adulte-cmp-citfa-emgp-empp-marcou-2-carcassonne/cmp-adulte-11g02-carcassonne",
        "pinned": "archive",
        "sha256": "b13e79f2a0284a4f611227f49c3103c3958b433ef6dc730f12c85a50ab557a39",
        "file": "sante-fr-carcassonne-cmp-adulte-11g02-2026.html",
    },
    "sante-fr-marseille-cmp-lafon-13g02": {
        "name": "Fiche « Cmp lafon - secteur 13g02 » de l'AP-HM, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Lafon Marseille (13G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-regional-chr/marseille-5e-arrondissement/ap-hm-hopital-de-la-conception-marseille/cmp-lafon-service-dassa-secteur-13g02-5eme-et-6eme-arrondissement",
        "archive": "https://web.archive.org/web/20261220102314id_/https://www.sante.fr/centre-hospitalier-regional-chr/marseille-5e-arrondissement/ap-hm-hopital-de-la-conception-marseille/cmp-lafon-service-dassa-secteur-13g02-5eme-et-6eme-arrondissement",
        "pinned": "archive",
        "sha256": "65fb341085da118bd26744bc4cf528a50b1ec1103a9dbc7e0291911d7959def5",
        "file": "sante-fr-marseille-cmp-lafon-13g02-2026.html",
    },
    "sante-fr-marseille-cmp-lafon-13g04": {
        "name": "Fiche « Cmp lafon - service chabannes - secteur 13g04 4ème arrondissement » de l'AP-HM, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Lafon Marseille (13G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-regional-chr/marseille-5e-arrondissement/ap-hm-hopital-de-la-conception-marseille/cmp-lafon-service-chabannes-secteur-13g04-4eme-arrondissement",
        "archive": "https://web.archive.org/web/20261219181400id_/https://www.sante.fr/centre-hospitalier-regional-chr/marseille-5e-arrondissement/ap-hm-hopital-de-la-conception-marseille/cmp-lafon-service-chabannes-secteur-13g04-4eme-arrondissement",
        "pinned": "archive",
        "sha256": "b17bae35d5b8d2ab0a1a9bf2bd5f8005ca7eb31b2d5e264215ac8f9d1be74e75",
        "file": "sante-fr-marseille-cmp-lafon-13g04-2026.html",
    },
    "sante-fr-marseille-cmp-michelet-13g06": {
        "name": "Fiche « Cmp michelet - secteur 13g06 » de l'AP-HM, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Michelet Marseille (13G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-michelet-ap-hm/cmp-michelet-rehabilitation-psychosociale-secteur-13g06",
        "archive": "https://web.archive.org/web/20261220102354id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-michelet-ap-hm/cmp-michelet-rehabilitation-psychosociale-secteur-13g06",
        "pinned": "archive",
        "sha256": "23d2c3d9631e00176857f59fdf125bffa1a5411393dbbfc597fa4976f6f65a16",
        "file": "sante-fr-marseille-cmp-michelet-13g06-2026.html",
    },
    "sante-fr-vienne-cattp-38g14": {
        "name": "Fiche « Cattp vienne (38g14) », Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP Vienne (38G14)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/vienne/cattp-adultes-vienne/cattp-vienne-38g14",
        "archive": "https://web.archive.org/web/20261220102600id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/vienne/cattp-adultes-vienne/cattp-vienne-38g14",
        "pinned": "archive",
        "sha256": "e1266825c0faad8462c23dc3503610e3acbd864ac6bf0fe43f5fb9f9317b77be",
        "file": "sante-fr-vienne-cattp-38g14-2026.html",
    },
    # Santé.fr (ROR) pages with the sector code in their title, each confirming one
    # structure of a sector FINESS alone gave so far: the other FINESS units of
    # the sector stay listed after it (keep_finess). First phone of each page
    # (the second one is the hospital switchboard).
    "sante-fr-saint-affrique-cmp-adultes-12g05": {
        "name": "Fiche « CMP adultes de Saint-Affrique (CH Millau) » (12G05), Santé.fr, septembre 2026",
        "title": "Santé.fr, CMP adultes de Saint-Affrique (CH Millau) (12G05)",
        "edition": "septembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saint-affrique/ch-millau-psychiatrie-adulte-cmp-st-affrique/cmp-adultes-saint-affrique-12g05",
        "archive": "https://web.archive.org/web/20260905085551id_/https://www.sante.fr/centre-medico-psychologique-cmp/saint-affrique/ch-millau-psychiatrie-adulte-cmp-st-affrique/cmp-adultes-saint-affrique-12g05",
        "pinned": "archive",
        "sha256": "aeb41e0759ecb1797e8ce5bcf284c4f636f8d25435e472e8087f50914150e228",
        "file": "sante-fr-saint-affrique-cmp-adultes-12g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-rodez-cmp-adolescents-12i01": {
        "name": "Fiche « CMP adolescents de Rodez (CH Rodez) » (12I01), Santé.fr, juillet 2026",
        "title": "Santé.fr, CMP adolescents de Rodez (CH Rodez) (12I01)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/rodez/ch-rodez-psychiatrie-adolescents-cmp-rodez/cmp-adolescents-rodez-12i01",
        "archive": "https://web.archive.org/web/20260710145410id_/https://www.sante.fr/centre-medico-psychologique-cmp/rodez/ch-rodez-psychiatrie-adolescents-cmp-rodez/cmp-adolescents-rodez-12i01",
        "pinned": "archive",
        "sha256": "19cdd446624ced691fc196f41df15d377cbe2475a8c082ebb45505e64a892878",
        "file": "sante-fr-rodez-cmp-adolescents-12i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-marseille-cmp-pressense-13g11": {
        "name": "Fiche « CMP Pressensé (CHS Édouard Toulouse) » (13G11), Santé.fr, août 2026",
        "title": "Santé.fr, CMP Pressensé (CHS Édouard Toulouse) (13G11)",
        "edition": "août 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-pressense-chs-edouard-toulouse/cmp-pressense-secteur-13g11",
        "archive": "https://web.archive.org/web/20260814121257id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-pressense-chs-edouard-toulouse/cmp-pressense-secteur-13g11",
        "pinned": "archive",
        "sha256": "aae3b484e7fd5fe8236c1acf0167b92840412027b05ee6216f3fe4d364e558e1",
        "file": "sante-fr-marseille-cmp-pressense-13g11-2026.html",
        "keep_finess": True,
    },
    "sante-fr-marseille-cmp-marine-blanche-13g14": {
        "name": "Fiche « CMP La Marine Blanche (CHS Édouard Toulouse) » (13G14), Santé.fr, août 2026",
        "title": "Santé.fr, CMP La Marine Blanche (CHS Édouard Toulouse) (13G14)",
        "edition": "août 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-la-marine-blanche-chs-edouard-toulouse/cmp-marine-blanche-secteur-13g14",
        "archive": "https://web.archive.org/web/20260809192438id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-la-marine-blanche-chs-edouard-toulouse/cmp-marine-blanche-secteur-13g14",
        "pinned": "archive",
        "sha256": "30cc4a02a93b99a642e4c384d2a31871a6c66bf849fd10319db006f35b1d6c83",
        "file": "sante-fr-marseille-cmp-marine-blanche-13g14-2026.html",
        "keep_finess": True,
    },
    "sante-fr-marseille-cmp-hugues-enfants-13i03": {
        "name": "Fiche « CMP Hugues enfants » (13I03), Santé.fr, août 2026",
        "title": "Santé.fr, CMP Hugues enfants (13I03)",
        "edition": "août 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-hugues-enfants/cmp-hugues-enfants-secteur-13i03",
        "archive": "https://web.archive.org/web/20260811201625id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-hugues-enfants/cmp-hugues-enfants-secteur-13i03",
        "pinned": "archive",
        "sha256": "0196071e3569ae163c8123a2c96c2e526cc98aa08d2355e5e8006695400008d3",
        "file": "sante-fr-marseille-cmp-hugues-enfants-13i03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-lodeve-cmp-adulte-34g04": {
        "name": "Fiche « CMP adulte de Lodève (CHU Montpellier) » (34G04), Santé.fr, juin 2026",
        "title": "Santé.fr, CMP adulte de Lodève (CHU Montpellier) (34G04)",
        "edition": "juin 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lodeve/chu-montpellier-psychiatrie-adulte-cmp-cattp-lodeve/cmp-adulte-lodeve-34g04",
        "archive": "https://web.archive.org/web/20260616063105id_/https://www.sante.fr/centre-medico-psychologique-cmp/lodeve/chu-montpellier-psychiatrie-adulte-cmp-cattp-lodeve/cmp-adulte-lodeve-34g04",
        "pinned": "archive",
        "sha256": "ba6d07bee4803b7d4004e2047f2c6189e8fc0abc718ac882037e1eb8e9db9f86",
        "file": "sante-fr-lodeve-cmp-adulte-34g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-mende-cmp-enfants-48i01": {
        "name": "Fiche « CMP infanto-juvénile enfants de Mende (CH François Tosquelles) » (48I01), Santé.fr, septembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile enfants de Mende (CH François Tosquelles) (48I01)",
        "edition": "septembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/mende/ch-francois-tosquelles-psychiatrie-infanto-juvenile-cmp-enfants-mende/cmp-infanto-juvenile-enfants-mende-48i01",
        "archive": "https://web.archive.org/web/20260905170122id_/https://www.sante.fr/centre-medico-psychologique-cmp/mende/ch-francois-tosquelles-psychiatrie-infanto-juvenile-cmp-enfants-mende/cmp-infanto-juvenile-enfants-mende-48i01",
        "pinned": "archive",
        "sha256": "c2d3ae71f5e878a50f1226486ce2a9c103a6a7a03a95a262a77343f550ef944f",
        "file": "sante-fr-mende-cmp-enfants-48i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-ceret-cmp-adulte-66g04": {
        "name": "Fiche « CMP adulte de Céret (CH Thuir) » (66G04), Santé.fr, juin 2026",
        "title": "Santé.fr, CMP adulte de Céret (CH Thuir) (66G04)",
        "edition": "juin 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/ceret/ch-thuir-psychiatrie-adulte-cmp-ceret/cmp-adulte-ceret-66g04",
        "archive": "https://web.archive.org/web/20260605215658id_/https://www.sante.fr/centre-medico-psychologique-cmp/ceret/ch-thuir-psychiatrie-adulte-cmp-ceret/cmp-adulte-ceret-66g04",
        "pinned": "archive",
        "sha256": "7ed22b9e7fd843bc9c10ad5f62b2ced9729e655a6ac30aacc1c20db26b20102e",
        "file": "sante-fr-ceret-cmp-adulte-66g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-graulhet-consultations-adolescent-81i02": {
        "name": "Fiche « Consultations psychiatrie adolescent de Graulhet (CH Lavaur) » (81I02), Santé.fr, juin 2026",
        "title": "Santé.fr, Consultations psychiatrie adolescent de Graulhet (CH Lavaur) (81I02)",
        "edition": "juin 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/graulhet/ch-lavaur-psychiatrie-adolescent-lieu-consult-graulhet/consultations-psychiatrie-adolescent-graulhet-81i02",
        "archive": "https://web.archive.org/web/20260605223829id_/https://www.sante.fr/centre-medico-psychologique-cmp/graulhet/ch-lavaur-psychiatrie-adolescent-lieu-consult-graulhet/consultations-psychiatrie-adolescent-graulhet-81i02",
        "pinned": "archive",
        "sha256": "6f84506c542efe09ddd4396d07b1ba6027fe03ec0b5368f239c34d6e60047142",
        "file": "sante-fr-graulhet-consultations-adolescent-81i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-moissac-cmp-adulte-82g03": {
        "name": "Fiche « CMP adulte de Moissac (CH Montauban) » (82G03), Santé.fr, juillet 2026",
        "title": "Santé.fr, CMP adulte de Moissac (CH Montauban) (82G03)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/moissac/ch-montauban-psychiatrie-adulte-cmp-moissac/cmp-adulte-moissac-82g03",
        "archive": "https://web.archive.org/web/20260711210433id_/https://www.sante.fr/centre-medico-psychologique-cmp/moissac/ch-montauban-psychiatrie-adulte-cmp-moissac/cmp-adulte-moissac-82g03",
        "pinned": "archive",
        "sha256": "88af90c7697b8ebbd6ef531ecf5ae3c2a44f4b7bddb9c15ad418515e99045f93",
        "file": "sante-fr-moissac-cmp-adulte-82g03-2026.html",
        "keep_finess": True,
    },
    # Pages archived through Save Page Now: CMP and CATTG Sud of the EPSM de l'Aube
    # (10G04, moved to 36 avenue Pasteur), adult CMP of the CH de Périgueux (24G04,
    # DAC 24 directory), Le Discus (25I02), CATTP Dupuytren (42G06), child consultation
    # of the CH de Thiers (63I01), and more units for 63G01, 22I03, 25G06 and 90I01.
    # 03 84 68 25 00 is the AHBFC switchboard. 03G05 and 15I01 keep their other FINESS units.
    "epsm-aube-cmp-sud": {
        "name": "Page « Centre Médico Psychologique Sud » de l'EPSM de l'Aube, décembre 2026",
        "title": "EPSM Aube, CMP Sud",
        "edition": "décembre 2026",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-sud/",
        "archive": "https://web.archive.org/web/20261220102725id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-sud/",
        "pinned": "archive",
        "sha256": "9451b7fdf7b95e8e0d1699aa57d612b15f2bde7f0982d20e1834d6bd0404c441",
        "file": "epsm-aube-cmp-sud-2026.html",
    },
    "epsm-aube-cattg-sud": {
        "name": "Page « CATTG Sud » de l'EPSM de l'Aube, décembre 2026",
        "title": "EPSM Aube, CATTG Sud",
        "edition": "décembre 2026",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-daccueil-therapeutique-temps-groupe-sud-cattg/",
        "archive": "https://web.archive.org/web/20261220102805id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-daccueil-therapeutique-temps-groupe-sud-cattg/",
        "pinned": "archive",
        "sha256": "097c5e5b7c22308b2e2232f749bc54771391e30cb2b46f7b858f9d66b083312a",
        "file": "epsm-aube-cattg-sud-2026.html",
    },
    "dac24-cmp-adulte-perigueux": {
        "name": "Fiche « CMP - Centre Médico-Psychologique Adulte, CH Périgueux » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adulte CH Périgueux",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21033",
        "archive": "https://web.archive.org/web/20261220102849id_/https://annuaire.dac-24.fr/node/21033",
        "pinned": "archive",
        "sha256": "a205de0e8ac18bfb01b6a6098c884f85db1102405f2313bb3922f9ad98501180",
        "file": "dac24-cmp-adulte-perigueux-2026.html",
    },
    "sante-fr-montbeliard-le-discus-cmp-ado": {
        "name": "Fiche « Le discus - cmp ado » du Centre Jean Messagier, Santé.fr, décembre 2026",
        "title": "Santé.fr, Le Discus CMP ado Montbéliard",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montbeliard/centre-jean-messagier/le-discus-cmp-ado",
        "archive": "https://web.archive.org/web/20261220103208id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montbeliard/centre-jean-messagier/le-discus-cmp-ado",
        "pinned": "archive",
        "sha256": "54ce34d75cc2baf2be384d6f2a5f54b2504a5ea785985e680d6995e3b71ebf57",
        "file": "sante-fr-montbeliard-le-discus-cmp-ado-2026.html",
    },
    "sante-fr-saint-etienne-cattp-dupuytren-42g06": {
        "name": "Fiche « Cattp dupuytren (42g06) », Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP Dupuytren Saint-Étienne (42G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/saint-etienne/cattp-adultes-saint-etienne/cattp-dupuytren-42g06",
        "archive": "https://web.archive.org/web/20261220103302id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/saint-etienne/cattp-adultes-saint-etienne/cattp-dupuytren-42g06",
        "pinned": "archive",
        "sha256": "fcf7d27663850f1a5edf99339068e4da659914d20445d09ae7dc775a33df2c69",
        "file": "sante-fr-saint-etienne-cattp-dupuytren-42g06-2026.html",
    },
    "sante-fr-thiers-consultation-pedopsychiatrie": {
        "name": "Fiche « Consultation pédopsychiatrie » du CH de Thiers, Santé.fr, décembre 2026",
        "title": "Santé.fr, consultation pédopsychiatrie CH Thiers",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/thiers/ch-de-thiers/consultation-pedopsychiatrie",
        "archive": "https://web.archive.org/web/20261220103008id_/https://www.sante.fr/centre-hospitalier-ch/thiers/ch-de-thiers/consultation-pedopsychiatrie",
        "pinned": "archive",
        "sha256": "47e839e8dbf462a35bfee62a38fb2f9ba4301cb54b77cc60e2a7d534b79eb943",
        "file": "sante-fr-thiers-consultation-pedopsychiatrie-2026.html",
    },
    "sante-fr-thiers-hopital-de-jour": {
        "name": "Fiche « Hôpital de jour psychiatrie » du CH de Thiers, Santé.fr, décembre 2026",
        "title": "Santé.fr, hôpital de jour psychiatrie CH Thiers",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/thiers/ch-de-thiers/hopital-de-jour-psychiatrie",
        "archive": "https://web.archive.org/web/20261220102926id_/https://www.sante.fr/centre-hospitalier-ch/thiers/ch-de-thiers/hopital-de-jour-psychiatrie",
        "pinned": "archive",
        "sha256": "f1b501622c2159a13cc33c3dc9f33dc67ee16462cc1b305a6ad547fabcac8380",
        "file": "sante-fr-thiers-hopital-de-jour-2026.html",
    },
    "ahb-cmpea-rostrenen": {
        "name": "« Centre Médico-psychologique Enfants & Adolescents Rostrenen », AHB, décembre 2026",
        "title": "AHB, CMPEA Rostrenen",
        "edition": "décembre 2026",
        "url": "https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-enfants-adolescents/centre-medico-psychologique-enfants-adolescents-rostrenen/",
        "archive": "https://web.archive.org/web/20261220102231id_/https://www.ahbretagne.com/usagers-proches/consultations/souffrance-psychique-enfants-adolescents/centre-medico-psychologique-enfants-adolescents-rostrenen/",
        "pinned": "archive",
        "sha256": "9b549f60fd662af3c65eb52ffe452b4439f088663286fc1d2cf858d3611b75e5",
        "file": "ahb-cmpea-rostrenen-2026.html",
    },
    "sante-fr-montbeliard-cattp-hdj-blum": {
        "name": "Fiche « Cattp hdj l blum ahfc montbeliard », Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP HDJ Léon Blum Montbéliard",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montbeliard/chs-st-remy-et-nfc-cmpa-montbeliard/cattp-hdj-l-blum-ahfc-montbeliard",
        "archive": "https://web.archive.org/web/20261220103127id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/montbeliard/chs-st-remy-et-nfc-cmpa-montbeliard/cattp-hdj-l-blum-ahfc-montbeliard",
        "pinned": "archive",
        "sha256": "890be768027b9f864e9d30dc825c2eac9a5c6c89276a5cb500b81cfcfcdbe1a2",
        "file": "sante-fr-montbeliard-cattp-hdj-blum-2026.html",
    },
    "sante-fr-bavilliers-cmp-enfants-90i01": {
        "name": "Fiche « Cmp enfants aire urbaine - 90i01 » du Centre Pierre Engel, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Aire urbaine (90I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bavilliers/centre-pierre-engel/cmp-enfants-aire-urbaine-90i01",
        "archive": "https://web.archive.org/web/20261220102436id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bavilliers/centre-pierre-engel/cmp-enfants-aire-urbaine-90i01",
        "pinned": "archive",
        "sha256": "d54643e2186b4c3957278bc3205ca14429b60c8b787da2470f73323b30374a64",
        "file": "sante-fr-bavilliers-cmp-enfants-90i01-2026.html",
    },
    "sante-fr-bavilliers-hdj-enfants-90i01": {
        "name": "Fiche « Hopital de jour enfants aire urbaine - 90i01 » du Centre Pierre Engel, Santé.fr, décembre 2026",
        "title": "Santé.fr, HDJ enfants Aire urbaine (90I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bavilliers/centre-pierre-engel/hopital-de-jour-enfants-aire-urbaine-90i01",
        "archive": "https://web.archive.org/web/20261220102518id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bavilliers/centre-pierre-engel/hopital-de-jour-enfants-aire-urbaine-90i01",
        "pinned": "archive",
        "sha256": "5d57ae533ca0051e4c2d999fcd40fdd0ded0506e80440faf9901ec52ae444e09",
        "file": "sante-fr-bavilliers-hdj-enfants-90i01-2026.html",
    },
    "sante-fr-montlucon-cmp-est-03g05": {
        "name": "Fiche « Cmp montluçon est adultes (03g05) », Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Montluçon Est adultes (03G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/montlucon/cmp-adultes-montlucon-est/cmp-montlucon-est-adultes-03g05",
        "archive": "https://web.archive.org/web/20261220103421id_/https://www.sante.fr/centre-medico-psychologique-cmp/montlucon/cmp-adultes-montlucon-est/cmp-montlucon-est-adultes-03g05",
        "pinned": "archive",
        "sha256": "fb9f3bf64c38bf7434d26d458d5a86e17ce86d7b18e3f25751bb3166f45eb763",
        "file": "sante-fr-montlucon-cmp-est-03g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-saint-flour-cmp-enfant-15i01": {
        "name": "Fiche « Cmp enfant saint flour (15i01) », Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfant Saint-Flour (15I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saint-flour/cmp-saint-flour/cmp-enfant-saint-flour-15i01",
        "archive": "https://web.archive.org/web/20261220103502id_/https://www.sante.fr/centre-medico-psychologique-cmp/saint-flour/cmp-saint-flour/cmp-enfant-saint-flour-15i01",
        "pinned": "archive",
        "sha256": "3d587ea08c588102c346de7192b4fe29d5f54b1a3f98a3261e7e88378b206bcf",
        "file": "sante-fr-saint-flour-cmp-enfant-15i01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages, each confirming one structure of a sector FINESS alone
    # gave so far: the other FINESS units of the sector stay listed after it
    # (keep_finess). First phone of each page (the second one, when there is
    # one, is the hospital switchboard).
    "sante-fr-boen-cmp-adultes-42g03": {
        "name": "Fiche « CMP adultes de Boën-sur-Lignon (CH Forez) » (42G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Boën-sur-Lignon (CH Forez) (42G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/boen-sur-lignon/cmp-adultes-boen-sur-lignon/cmp-boen-42g03",
        "archive": "https://web.archive.org/web/20261220103542id_/https://www.sante.fr/centre-medico-psychologique-cmp/boen-sur-lignon/cmp-adultes-boen-sur-lignon/cmp-boen-42g03",
        "pinned": "archive",
        "sha256": "b7ba52f0f988975bfefd6a6513416a3e97c9b528315e15371c995c4cd73767c0",
        "file": "sante-fr-boen-cmp-adultes-42g03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-feurs-cmp-adultes-42g04": {
        "name": "Fiche « CMP adultes de Feurs (CH Forez) » (42G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Feurs (CH Forez) (42G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/feurs/cmp-adultes-feurs/cmp-adulte-feurs-42g04",
        "archive": "https://web.archive.org/web/20261220103706id_/https://www.sante.fr/centre-medico-psychologique-cmp/feurs/cmp-adultes-feurs/cmp-adulte-feurs-42g04",
        "pinned": "archive",
        "sha256": "cb172a67bc814d17d3f28b874370bd4332e4ff1d35c5592e6761e9197aaa59ae",
        "file": "sante-fr-feurs-cmp-adultes-42g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-veauche-cmp-adultes-42g04": {
        "name": "Fiche « CMP adultes de Veauche (CH Forez) » (42G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Veauche (CH Forez) (42G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/veauche/cmp-adultes-veauche/cmp-veauche-42g04",
        "archive": "https://web.archive.org/web/20261220103625id_/https://www.sante.fr/centre-medico-psychologique-cmp/veauche/cmp-adultes-veauche/cmp-veauche-42g04",
        "pinned": "archive",
        "sha256": "2ded36309547e36b434bf028d19d9a7b830e70c96289258d80aaf4a03310421d",
        "file": "sante-fr-veauche-cmp-adultes-42g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-montauban-cmp-adulte-gambetta-82g01-82g02": {
        "name": "Fiche « CMP adulte Gambetta de Montauban (CH Montauban) » (82G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Gambetta de Montauban (CH Montauban) (82G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/montauban/ch-montauban-psychiatrie-adulte-cmp-cattp-montauban/cmp-adulte-gambetta-montauban-82g01-82g02",
        "archive": "https://web.archive.org/web/20261220103747id_/https://www.sante.fr/centre-medico-psychologique-cmp/montauban/ch-montauban-psychiatrie-adulte-cmp-cattp-montauban/cmp-adulte-gambetta-montauban-82g01-82g02",
        "pinned": "archive",
        "sha256": "6aa7cc3869662279bb0a8462179c3fb0e19d4b7adcac550fea880ad5e421932a",
        "file": "sante-fr-montauban-cmp-adulte-gambetta-82g01-82g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-caussade-cmp-adulte-82g02": {
        "name": "Fiche « CMP adulte de Caussade (CH Montauban) » (82G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Caussade (CH Montauban) (82G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/negrepelisse/ch-montauban-psychiatrie-adulte-cmp-cattp-caussade/cmp-adulte-caussade-82g02",
        "archive": "https://web.archive.org/web/20261220103827id_/https://www.sante.fr/centre-medico-psychologique-cmp/negrepelisse/ch-montauban-psychiatrie-adulte-cmp-cattp-caussade/cmp-adulte-caussade-82g02",
        "pinned": "archive",
        "sha256": "0e86c93e66e0acb8ff26169afdf879edafca00b7d3aec84dad3dbe8e8dc916c4",
        "file": "sante-fr-caussade-cmp-adulte-82g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-monistrol-cattp-adultes-43g01": {
        "name": "Fiche « CATTP adultes de Monistrol-sur-Loire (CH Sainte-Marie) » (43G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP adultes de Monistrol-sur-Loire (CH Sainte-Marie) (43G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/monistrol-sur-loire/chsm43-cattp-adultes-monistrol-sur-loire/cattp-adultes-monistrol",
        "archive": "https://web.archive.org/web/20261220103909id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/monistrol-sur-loire/chsm43-cattp-adultes-monistrol-sur-loire/cattp-adultes-monistrol",
        "pinned": "archive",
        "sha256": "2f1f5c91e3afdc1765b71ec6edf94931e82c15828498d5d09e9fe6c98d2134df",
        "file": "sante-fr-monistrol-cattp-adultes-43g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-saint-jean-en-royans-antenne-26g02": {
        "name": "Fiche « Antenne de Saint-Jean-en-Royans (CH Drôme Vivarais) » (26G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, Antenne de Saint-Jean-en-Royans (CH Drôme Vivarais) (26G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saint-jean-en-royans/ch-drome-vivarais-antenne-st-jean-en-royans/antenne-saint-jean-en-royans",
        "archive": "https://web.archive.org/web/20261220103949id_/https://www.sante.fr/centre-medico-psychologique-cmp/saint-jean-en-royans/ch-drome-vivarais-antenne-st-jean-en-royans/antenne-saint-jean-en-royans",
        "pinned": "archive",
        "sha256": "59340502e8662385a8e56d5e63156970f1b6bb75978d2b334975babe24c08f37",
        "file": "sante-fr-saint-jean-en-royans-antenne-26g02-2026.html",
        "keep_finess": True,
    },
    # CH Laborit pages of its adult sectors 1 to 3 (Poitiers) = ANAP 86G01 to 86G03:
    # the Poitiers CMP (one entrance per sector) comes first, the antennas the
    # pages only name stay listed from FINESS (keep_finess).
    "ch-laborit-secteur-1-poitiers-loudun": {
        "name": "Page « Le secteur 1 : Poitiers-Loudun » du CH Henri Laborit, août 2026",
        "title": "CH Laborit, secteur 1 (Poitiers-Loudun)",
        "edition": "août 2026",
        "url": "https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-1-poitiers-loudun/",
        "archive": "https://web.archive.org/web/20260817043433id_/https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-1-poitiers-loudun/",
        "pinned": "archive",
        "sha256": "b5361abaa3658be625fc62acfb64dcf04a8005eab67e2c2b358020a0784a3f17",
        "file": "ch-laborit-secteur-1-poitiers-loudun-2026.html",
        "keep_finess": True,
    },
    "ch-laborit-secteur-2-poitiers-civray": {
        "name": "Page « Le secteur 2 : Poitiers-Civray » du CH Henri Laborit, juin 2026",
        "title": "CH Laborit, secteur 2 (Poitiers-Civray)",
        "edition": "juin 2026",
        "url": "https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-2-poitiers-civray/",
        "archive": "https://web.archive.org/web/20260614043407id_/https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-2-poitiers-civray/",
        "pinned": "archive",
        "sha256": "14b70f3aa1c3f2db1a8610001982b6c3becfb59d9e71f081ea9da8a275cfbf90",
        "file": "ch-laborit-secteur-2-poitiers-civray-2026.html",
        "keep_finess": True,
    },
    "ch-laborit-secteur-3-poitiers-montmorillon": {
        "name": "Page « Le secteur 3 : Poitiers-Montmorillon » du CH Henri Laborit, août 2026",
        "title": "CH Laborit, secteur 3 (Poitiers-Montmorillon)",
        "edition": "août 2026",
        "url": "https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-3-poitiers-montmorillon/",
        "archive": "https://web.archive.org/web/20260817040922id_/https://ch-laborit.fr/presentation-du-chl/sectorisation-soins-adultes/secteur-3-poitiers-montmorillon/",
        "pinned": "archive",
        "sha256": "ab68285c84d4be86f9250e807e9e2ff0f316984f17da74df724cb31377122e55",
        "file": "ch-laborit-secteur-3-poitiers-montmorillon-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages, each confirming one structure of a sector FINESS alone
    # gave so far, or a second structure of a sector they already confirm: the
    # other FINESS units of the sector stay listed after them (keep_finess).
    "sante-fr-brioude-cmp-enfants-43i01": {
        "name": "Fiche « CMP enfants de Brioude (CH Sainte-Marie) » (43I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Brioude (CH Sainte-Marie) (43I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/brioude/chsm43-cmp-enfants-brioude/cmp-enfants-brioude",
        "archive": "https://web.archive.org/web/20261220104354id_/https://www.sante.fr/centre-medico-psychologique-cmp/brioude/chsm43-cmp-enfants-brioude/cmp-enfants-brioude",
        "pinned": "archive",
        "sha256": "52b4dbba7f3d0ad7dd100c992b342e77b28baae010c51158815ea30cf2888d7d",
        "file": "sante-fr-brioude-cmp-enfants-43i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-brioude-cattp-enfants-43i01": {
        "name": "Fiche « CATTP enfants de Brioude (CH Sainte-Marie) » (43I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP enfants de Brioude (CH Sainte-Marie) (43I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/brioude/chsm-43-cattp-enfants-brioude/cattp-enfants-brioude",
        "archive": "https://web.archive.org/web/20261220104505id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/brioude/chsm-43-cattp-enfants-brioude/cattp-enfants-brioude",
        "pinned": "archive",
        "sha256": "e0a514d4bc871ea2608e829b8dbba3f3f4cddc105245ff5296cb0bc6d5e290dc",
        "file": "sante-fr-brioude-cattp-enfants-43i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-le-puy-cmp-enfants-43i01": {
        "name": "Fiche « CMP enfants du Puy-en-Velay (CH Sainte-Marie) » (43I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants du Puy-en-Velay (CH Sainte-Marie) (43I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/le-puy-en-velay/chsm43-cmp-enfants-le-puy/cmp-enfants-le-puy",
        "archive": "https://web.archive.org/web/20261220104635id_/https://www.sante.fr/centre-medico-psychologique-cmp/le-puy-en-velay/chsm43-cmp-enfants-le-puy/cmp-enfants-le-puy",
        "pinned": "archive",
        "sha256": "54d06b59fa769fb395f98a7a0531d1c27df31a6afba615a3bf9bc29acf1f79d7",
        "file": "sante-fr-le-puy-cmp-enfants-43i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-romans-cattg-adulte-zola-26g02": {
        "name": "Fiche « CATTG adulte Romans Zola (CH Drôme Vivarais) » (26G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTG adulte Romans Zola (CH Drôme Vivarais) (26G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/romans-sur-isere/cattg-adulte-romans-zola/cattg-adulte-romans-zola",
        "archive": "https://web.archive.org/web/20261220104031id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/romans-sur-isere/cattg-adulte-romans-zola/cattg-adulte-romans-zola",
        "pinned": "archive",
        "sha256": "12e05ff0c20077a584c25fde0def9d880ee9143a2b31552ca462f18db74b02ec",
        "file": "sante-fr-romans-cattg-adulte-zola-26g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adultes-dompierre-sur-besbre-secteur-03g01": {
        "name": "Fiche « CMP adultes de Dompierre-sur-Besbre » (03G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Dompierre-sur-Besbre (03G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/dompierre-sur-besbre/cmp-adultes-dompierre-sur-besbre/cmp-adultes-dompierre-sur-besbre-secteur-03g01",
        "archive": "https://web.archive.org/web/20261220104915id_/https://www.sante.fr/centre-medico-psychologique-cmp/dompierre-sur-besbre/cmp-adultes-dompierre-sur-besbre/cmp-adultes-dompierre-sur-besbre-secteur-03g01",
        "pinned": "archive",
        "sha256": "053c383e80787a9af8730ac40e03a86d63f53ce4677e878e095362d7af69079e",
        "file": "sante-fr-cmp-adultes-dompierre-sur-besbre-secteur-03g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-dompierre-sur-besbre-secteur-03i01": {
        "name": "Fiche « CMP enfants de Dompierre-sur-Besbre » (03I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Dompierre-sur-Besbre (03I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/dompierre-sur-besbre/cmp-enfants-dompierre/cmp-enfants-dompierre-sur-besbre-secteur-03i01",
        "archive": "https://web.archive.org/web/20261220105203id_/https://www.sante.fr/centre-medico-psychologique-cmp/dompierre-sur-besbre/cmp-enfants-dompierre/cmp-enfants-dompierre-sur-besbre-secteur-03i01",
        "pinned": "archive",
        "sha256": "5a5cd9a19762031674b69abeda15782851858b83f93f076d863ef766f2d56d74",
        "file": "sante-fr-cmp-enfants-dompierre-sur-besbre-secteur-03i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-costanzo-06i05": {
        "name": "Fiche « CMP Costanzo de Nice » (06I05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Costanzo de Nice (06I05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/nice/cmp-costanzo-06i05",
        "archive": "https://web.archive.org/web/20261220105331id_/https://www.sante.fr/centre-medico-psychologique-cmp/nice/cmp-costanzo-06i05",
        "pinned": "archive",
        "sha256": "26507a5f5a191c2b47a0e0225a97e8099f79a89c0c2ad8141c36f2f7fe5d7e29",
        "file": "sante-fr-cmp-costanzo-06i05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adultes-lavelanet-09g01": {
        "name": "Fiche « CMP adultes de Lavelanet » (09G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Lavelanet (09G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lavelanet/ch-ariege-couserans-psychiatrie-cmp-lavelanet/cmp-adultes-lavelanet-09g01",
        "archive": "https://web.archive.org/web/20261220105410id_/https://www.sante.fr/centre-medico-psychologique-cmp/lavelanet/ch-ariege-couserans-psychiatrie-cmp-lavelanet/cmp-adultes-lavelanet-09g01",
        "pinned": "archive",
        "sha256": "8b832031a1beca1bcf41d1575cbdd12b0bf2f4f8370af77463fa998c9387c3b8",
        "file": "sante-fr-cmp-adultes-lavelanet-09g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-foix-adultes-09g02": {
        "name": "Fiche « CMP adultes de Foix » (09G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Foix (09G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/foix/ch-ariege-couserans-psychiatrie-adulte-cmp-foix/cmp-foix-adultes-09g02",
        "archive": "https://web.archive.org/web/20261220105450id_/https://www.sante.fr/centre-medico-psychologique-cmp/foix/ch-ariege-couserans-psychiatrie-adulte-cmp-foix/cmp-foix-adultes-09g02",
        "pinned": "archive",
        "sha256": "33235941ac0f6006a3898a6d4e16dda859364f58c402492851dfe781fdc0f23a",
        "file": "sante-fr-cmp-foix-adultes-09g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-limoux-11g01": {
        "name": "Fiche « CMP adulte de Limoux » (11G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Limoux (11G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/limoux/ussap-chs-psychiatrie-adulte-cmp-limoux/cmp-adulte-limoux-11g01",
        "archive": "https://web.archive.org/web/20261220105603id_/https://www.sante.fr/centre-medico-psychologique-cmp/limoux/ussap-chs-psychiatrie-adulte-cmp-limoux/cmp-adulte-limoux-11g01",
        "pinned": "archive",
        "sha256": "34bd7e87eb568bb8fc48666a82812962de302f0bef7707bcfd0545cbe631b609",
        "file": "sante-fr-cmp-adulte-limoux-11g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-lezignan-corbieres-11g04": {
        "name": "Fiche « CMP adulte de Lézignan-Corbières » (11G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Lézignan-Corbières (11G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lezignan-corbieres/ussap-chs-psychiatrie-adulte-infanto-juvenile-cmp-cattp-emilia-lezignan/cmp-adulte-lezignan-corbieres-11g04",
        "archive": "https://web.archive.org/web/20261220105643id_/https://www.sante.fr/centre-medico-psychologique-cmp/lezignan-corbieres/ussap-chs-psychiatrie-adulte-infanto-juvenile-cmp-cattp-emilia-lezignan/cmp-adulte-lezignan-corbieres-11g04",
        "pinned": "archive",
        "sha256": "fa8c3c33c9ec2c1081398fb91200987abf35551ff4adc2e7a41a6e36ebc001f1",
        "file": "sante-fr-cmp-adulte-lezignan-corbieres-11g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-carcassonne-11i01": {
        "name": "Fiche « CMP infanto-juvénile de Carcassonne » (11I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile de Carcassonne (11I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/carcassonne/ussap-chs-psychiatrie-infanto-juvenile-cmp-hj-carcassonne/cmp-infanto-juvenile-carcassonne-11i01",
        "archive": "https://web.archive.org/web/20261220105726id_/https://www.sante.fr/centre-medico-psychologique-cmp/carcassonne/ussap-chs-psychiatrie-infanto-juvenile-cmp-hj-carcassonne/cmp-infanto-juvenile-carcassonne-11i01",
        "pinned": "archive",
        "sha256": "6e7bd86e76709f51f54c767cec6870d4c8da89dc0bc612477a02fedfcaa5fda5",
        "file": "sante-fr-cmp-infanto-juvenile-carcassonne-11i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-rodez-12g01": {
        "name": "Fiche « CMP adulte Bourran de Rodez » (12G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Bourran de Rodez (12G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/rodez/ch-ste-marie-psychiatrie-adulte-cmp-bourran-rodez/cmp-adulte-rodez-12g01",
        "archive": "https://web.archive.org/web/20261220105806id_/https://www.sante.fr/centre-medico-psychologique-cmp/rodez/ch-ste-marie-psychiatrie-adulte-cmp-bourran-rodez/cmp-adulte-rodez-12g01",
        "pinned": "archive",
        "sha256": "b973cde7ba635a77d32ec236bfd137a3ef471d7c28a0c87693a17c484ffa78bc",
        "file": "sante-fr-cmp-adulte-rodez-12g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-espalion-12g02": {
        "name": "Fiche « CMP adulte d'Espalion » (12G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte d'Espalion (12G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/espalion/ch-ste-marie-psychiatrie-adulte-cmp-espalion/cmp-adulte-espalion-12g02",
        "archive": "https://web.archive.org/web/20261220105846id_/https://www.sante.fr/centre-medico-psychologique-cmp/espalion/ch-ste-marie-psychiatrie-adulte-cmp-espalion/cmp-adulte-espalion-12g02",
        "pinned": "archive",
        "sha256": "5075249e940f076d64a6671227f735363fbbdc82e8bc3ebc01f477c54c37e05a",
        "file": "sante-fr-cmp-adulte-espalion-12g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-requista-12g03": {
        "name": "Fiche « CMP adulte de Réquista » (12G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Réquista (12G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/requista/ch-ste-marie-psychiatrie-adulte-cmp-requista/cmp-adulte-requista-12g03",
        "archive": "https://web.archive.org/web/20261220110026id_/https://www.sante.fr/centre-medico-psychologique-cmp/requista/ch-ste-marie-psychiatrie-adulte-cmp-requista/cmp-adulte-requista-12g03",
        "pinned": "archive",
        "sha256": "91c6b30858a492ddd5833dd26b25af795f965e417a1c306299843786a607d3ea",
        "file": "sante-fr-cmp-adulte-requista-12g03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-capdenac-gare-12g04": {
        "name": "Fiche « CMP adulte de Capdenac-Gare » (12G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Capdenac-Gare (12G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/capdenac-gare/ch-ste-marie-psychiatrie-adulte-cmp-capdenac-gare/cmp-adulte-capdenac-gare-12g04",
        "archive": "https://web.archive.org/web/20261220110109id_/https://www.sante.fr/centre-medico-psychologique-cmp/capdenac-gare/ch-ste-marie-psychiatrie-adulte-cmp-capdenac-gare/cmp-adulte-capdenac-gare-12g04",
        "pinned": "archive",
        "sha256": "6e02859ee36b17d21e5fb58cf88794f3e75530972e54f110e353fb9cfa936993",
        "file": "sante-fr-cmp-adulte-capdenac-gare-12g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-saint-affrique-12i02": {
        "name": "Fiche « CMP infanto-juvénile de Saint-Affrique » (12I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile de Saint-Affrique (12I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saint-affrique/ch-millau-psychiatrie-infanto-juvenile-cmp-st-affrique/cmp-infanto-juvenile-saint-affrique-12i02",
        "archive": "https://web.archive.org/web/20261220110150id_/https://www.sante.fr/centre-medico-psychologique-cmp/saint-affrique/ch-millau-psychiatrie-infanto-juvenile-cmp-st-affrique/cmp-infanto-juvenile-saint-affrique-12i02",
        "pinned": "archive",
        "sha256": "80a1f700d681a251778adc11b0e0717475a2673a31fcfdf7471883607ae75899",
        "file": "sante-fr-cmp-infanto-juvenile-saint-affrique-12i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-michelet-rehabilitation-psychosociale-secteur-13g05-et-13g06-13g05": {
        "name": "Fiche « CMP Michelet (AP-HM) » (13G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Michelet (AP-HM) (13G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-michelet-ap-hm/cmp-michelet-rehabilitation-psychosociale-secteur-13g05-et-13g06",
        "archive": "https://web.archive.org/web/20261220110339id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-michelet-ap-hm/cmp-michelet-rehabilitation-psychosociale-secteur-13g05-et-13g06",
        "pinned": "archive",
        "sha256": "60587ec598ba873a861fa7b211e8a6903178c7650a2c64972dd10a57c5a17a7a",
        "file": "sante-fr-cmp-michelet-rehabilitation-psychosociale-secteur-13g05-et-13g06-13g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-saint-marcel-secteur-13g07": {
        "name": "Fiche « CMP Saint-Marcel » (13G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Saint-Marcel (13G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-saint-marcel/cmp-saint-marcel-secteur-13g07",
        "archive": "https://web.archive.org/web/20261220110417id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-saint-marcel/cmp-saint-marcel-secteur-13g07",
        "pinned": "archive",
        "sha256": "5a52e3730ecfdc2166b685b00177154cbe49a69ec43dc1027ef91d75c8a91056",
        "file": "sante-fr-cmp-saint-marcel-secteur-13g07-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-saint-barnabe-secteur-13g08": {
        "name": "Fiche « CMP CATTP Saint-Barnabé » (13G08), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP CATTP Saint-Barnabé (13G08)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-cattp-saint-barnabe/cmp-saint-barnabe-secteur-13g08",
        "archive": "https://web.archive.org/web/20261220110459id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-cattp-saint-barnabe/cmp-saint-barnabe-secteur-13g08",
        "pinned": "archive",
        "sha256": "4332574ab059e41383d12d561e6e491dcb9c2acb75fefc5f40164f3e5bed3f6f",
        "file": "sante-fr-cmp-saint-barnabe-secteur-13g08-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) page of the CHU Montpellier adult consultation of sector 34G07
    # (Nord-Est), listed after the UNAFAM Hérault structure of the sector.
    "sante-fr-consultation-psychiatrie-adulte-la-traversiere-montpellier-nord-est-34g07": {
        "name": "Fiche « Consultation adultes La Traversière (CHU Montpellier) » (34G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, Consultation adultes La Traversière (CHU Montpellier) (34G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-regional-chr/montpellier/chu-montpellier-hopital-la-colombiere/consultation-psychiatrie-adulte-la-traversiere-montpellier-nord-est-34g07",
        "archive": "https://web.archive.org/web/20261220102641id_/https://www.sante.fr/centre-hospitalier-regional-chr/montpellier/chu-montpellier-hopital-la-colombiere/consultation-psychiatrie-adulte-la-traversiere-montpellier-nord-est-34g07",
        "pinned": "archive",
        "sha256": "3bd3c06dff1444e647a8945cd62fddb9fe4c14dff00b6300ebe6d5b16ff48c64",
        "file": "sante-fr-consultation-psychiatrie-adulte-la-traversiere-montpellier-nord-est-34g07-2026.html",
    },
    "sante-fr-cmp-ch-ainay-03g07": {
        "name": "Fiche « CMP adultes d'Ainay-le-Château » (03G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes d'Ainay-le-Château (03G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/ainay-le-chateau/cmp-adultes-du-ch-dainay-le-chateau/cmp-ch-ainay-03g07",
        "archive": "https://web.archive.org/web/20261220104153id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/ainay-le-chateau/cmp-adultes-du-ch-dainay-le-chateau/cmp-ch-ainay-03g07",
        "pinned": "archive",
        "sha256": "8c837fc8c924fa4b420a568d5c943775393723a148c2f76917193db485c60cca",
        "file": "sante-fr-cmp-ch-ainay-03g07-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cattg-03g07": {
        "name": "Fiche « CATTG d'Ainay-le-Château » (03G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTG d'Ainay-le-Château (03G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/ainay-le-chateau/cattg-du-ch-dainay-le-chateau/cattg-03g07",
        "archive": "https://web.archive.org/web/20261220104112id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/ainay-le-chateau/cattg-du-ch-dainay-le-chateau/cattg-03g07",
        "pinned": "archive",
        "sha256": "e26c805dd6c774ef6fefd25888ef7d94826044bcb084490ac4b404a234b35073",
        "file": "sante-fr-cattg-03g07-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-lile-verte-secteur-13g10": {
        "name": "Fiche « CMP L'Île Verte de La Ciotat » (13G10), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP L'Île Verte de La Ciotat (13G10)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/la-ciotat/cmp-cattp-lile-verte/cmp-lile-verte-secteur-13g10",
        "archive": "https://web.archive.org/web/20261220110622id_/https://www.sante.fr/centre-medico-psychologique-cmp/la-ciotat/cmp-cattp-lile-verte/cmp-lile-verte-secteur-13g10",
        "pinned": "archive",
        "sha256": "1d28524dd7e204c261684f4dd09bdcc14122ccc22bff93356c20d6feabe0ec32",
        "file": "sante-fr-cmp-lile-verte-secteur-13g10-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-belle-de-mai-secteur-13g12": {
        "name": "Fiche « CMP Belle de Mai » (13G12), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Belle de Mai (13G12)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-belle-de-mai-chs-edouard-toulouse/cmp-belle-de-mai-secteur-13g12",
        "archive": "https://web.archive.org/web/20261220110702id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-belle-de-mai-chs-edouard-toulouse/cmp-belle-de-mai-secteur-13g12",
        "pinned": "archive",
        "sha256": "8463225ae5161b49a354d160d803278f5acd1f3cec1d04059ff427a24a3fb28b",
        "file": "sante-fr-cmp-belle-de-mai-secteur-13g12-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-villa-blanche-13g19": {
        "name": "Fiche « CMP Villa Blanche de Salon-de-Provence » (13G19), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Villa Blanche de Salon-de-Provence (13G19)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/salon-de-provence/cmp-villa-blanche/cmp-villa-blanche-13g19",
        "archive": "https://web.archive.org/web/20261220110915id_/https://www.sante.fr/centre-medico-psychologique-cmp/salon-de-provence/cmp-villa-blanche/cmp-villa-blanche-13g19",
        "pinned": "archive",
        "sha256": "79842a13822caa2947b42e4dfbca27069092bec7f8b2ddde391b0c847408ca65",
        "file": "sante-fr-cmp-villa-blanche-13g19-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-villa-melodie-13g21": {
        "name": "Fiche « CMP Villa Mélodie de Vitrolles » (13G21), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Villa Mélodie de Vitrolles (13G21)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/vitrolles/cmp-villa-melodie/cmp-villa-melodie-13g21",
        "archive": "https://web.archive.org/web/20261220111014id_/https://www.sante.fr/centre-medico-psychologique-cmp/vitrolles/cmp-villa-melodie/cmp-villa-melodie-13g21",
        "pinned": "archive",
        "sha256": "3b8cb674a6abe36d7e118bd8334ab13237204bcbb56202944a90ec0afbe967a7",
        "file": "sante-fr-cmp-villa-melodie-13g21-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-pigonnet-13g22": {
        "name": "Fiche « CMP Le Pigonnet d'Aix-en-Provence » (13G22), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Le Pigonnet d'Aix-en-Provence (13G22)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/aix-en-provence/cmp-le-pigonnet-aix/cmp-pigonnet-13g22",
        "archive": "https://web.archive.org/web/20261220111145id_/https://www.sante.fr/centre-medico-psychologique-cmp/aix-en-provence/cmp-le-pigonnet-aix/cmp-pigonnet-13g22",
        "pinned": "archive",
        "sha256": "8314b8b61d5e0c1a52cbee271484e495f1b88142c4caf7e78caf23f4a7fa01cb",
        "file": "sante-fr-cmp-pigonnet-13g22-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-trinquetaille-secteur-13g26-adultes-13g26": {
        "name": "Fiche « CMP Trinquetaille d'Arles » (13G26), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Trinquetaille d'Arles (13G26)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/arles/cmp-trinquetaille-secteur-13g26-adultes/cmp-trinquetaille-secteur-13g26-adultes",
        "archive": "https://web.archive.org/web/20261220111226id_/https://www.sante.fr/centre-medico-psychologique-cmp/arles/cmp-trinquetaille-secteur-13g26-adultes/cmp-trinquetaille-secteur-13g26-adultes",
        "pinned": "archive",
        "sha256": "a1aaea84839f289e7032a15ab62eb85666528b95a46e27af88ce724e0b5ee036",
        "file": "sante-fr-cmp-trinquetaille-secteur-13g26-adultes-13g26-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-intersecteur-13i05-saint-louis-13i05": {
        "name": "Fiche « CMP enfants Saint-Louis » (13I05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Saint-Louis (13I05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-saint-louis-chs-edouard-toulouse/cmp-intersecteur-13i05-saint-louis",
        "archive": "https://web.archive.org/web/20261220111418id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-saint-louis-chs-edouard-toulouse/cmp-intersecteur-13i05-saint-louis",
        "pinned": "archive",
        "sha256": "2cb86dc107c218549bddf505320440af9d48fa8c8ffb522508ad006214917911",
        "file": "sante-fr-cmp-intersecteur-13i05-saint-louis-13i05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-herouville-14g01-chu-caen-14g01": {
        "name": "Fiche « CMP d'Hérouville-Saint-Clair (CHU Caen) » (14G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP d'Hérouville-Saint-Clair (CHU Caen) (14G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/herouville-saint-clair/cmp-herouville-14g01-chu-caen",
        "archive": "https://web.archive.org/web/20261220111622id_/https://www.sante.fr/centre-medico-psychologique-cmp/herouville-saint-clair/cmp-herouville-14g01-chu-caen",
        "pinned": "archive",
        "sha256": "757e0cb32f903ce756dd5a6d04380dfd7e1c12eec9daadbbb7bf8e26a4fe1f98",
        "file": "sante-fr-cmp-herouville-14g01-chu-caen-14g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-caen-sud-14g03-cmp-y-guillou-psychiatrie-consultation-14g03": {
        "name": "Fiche « CMP Caen Sud Yves Guillou » (14G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Caen Sud Yves Guillou (14G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/caen/caen-sud-14g03-cmp-yguillou-psychiatrie-consultation/caen-sud-14g03-cmp-y-guillou-psychiatrie-consultation",
        "archive": "https://web.archive.org/web/20261220111831id_/https://www.sante.fr/centre-medico-psychologique-cmp/caen/caen-sud-14g03-cmp-yguillou-psychiatrie-consultation/caen-sud-14g03-cmp-y-guillou-psychiatrie-consultation",
        "pinned": "archive",
        "sha256": "375c9bc7da2136da07596f87303c9d5eeee7e92e8001c086a4f1a452737b917a",
        "file": "sante-fr-caen-sud-14g03-cmp-y-guillou-psychiatrie-consultation-14g03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-vire-evrecy-14g04-cmp-evrecy-psychiatrie-consultation-14g04": {
        "name": "Fiche « CMP d'Évrecy » (14G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP d'Évrecy (14G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/evrecy/vire-evrecy-14g04-cmp-evrecy-psychiatrie-consultation/vire-evrecy-14g04-cmp-evrecy-psychiatrie-consultation",
        "archive": "https://web.archive.org/web/20261220111912id_/https://www.sante.fr/centre-medico-psychologique-cmp/evrecy/vire-evrecy-14g04-cmp-evrecy-psychiatrie-consultation/vire-evrecy-14g04-cmp-evrecy-psychiatrie-consultation",
        "pinned": "archive",
        "sha256": "7d175999e7b4da36e3fd379fe16a905008ccc2afadc80b4b4463e82555005c89",
        "file": "sante-fr-vire-evrecy-14g04-cmp-evrecy-psychiatrie-consultation-14g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cote-fleurie-14g08-cmp-dives-sur-mer-psychiatrie-consultation-14g08": {
        "name": "Fiche « CMP de Dives-sur-Mer » (14G08), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP de Dives-sur-Mer (14G08)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/dives-sur-mer/cote-fleurie-14g08-cmp-dives-sur-mer-psychiatrie-consultation/cote-fleurie-14g08-cmp-dives-sur-mer-psychiatrie-consultation",
        "archive": "https://web.archive.org/web/20261220112033id_/https://www.sante.fr/centre-medico-psychologique-cmp/dives-sur-mer/cote-fleurie-14g08-cmp-dives-sur-mer-psychiatrie-consultation/cote-fleurie-14g08-cmp-dives-sur-mer-psychiatrie-consultation",
        "pinned": "archive",
        "sha256": "11aca650f93c7e8928c685f3d644acc1014165e175630324a2f4b3ed7d63b05b",
        "file": "sante-fr-cote-fleurie-14g08-cmp-dives-sur-mer-psychiatrie-consultation-14g08-2026.html",
        "keep_finess": True,
    },
    "sante-fr-caen-plaine-14g09-cmp-chemin-vert-psychiatrie-consultation-14g09": {
        "name": "Fiche « CMP Caen Plaine Chemin Vert » (14G09), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Caen Plaine Chemin Vert (14G09)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/caen/caen-plaine-14g09-cmp-chemin-vert-psychiatrie-consultation/caen-plaine-14g09-cmp-chemin-vert-psychiatrie-consultation",
        "archive": "https://web.archive.org/web/20261220112115id_/https://www.sante.fr/centre-medico-psychologique-cmp/caen/caen-plaine-14g09-cmp-chemin-vert-psychiatrie-consultation/caen-plaine-14g09-cmp-chemin-vert-psychiatrie-consultation",
        "pinned": "archive",
        "sha256": "eb87ad79ae89bddf9d5c57caeef4c8f333c4b1f0c5eba7ff7c5293f90a09ca47",
        "file": "sante-fr-caen-plaine-14g09-cmp-chemin-vert-psychiatrie-consultation-14g09-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmpea-14i01-ch-bayeux-14i01": {
        "name": "Fiche « CMP enfants et adolescents de Bayeux » (14I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants et adolescents de Bayeux (14I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/bayeux/cmpea-14i01-ch-bayeux",
        "archive": "https://web.archive.org/web/20261220112155id_/https://www.sante.fr/centre-medico-psychologique-cmp/bayeux/cmpea-14i01-ch-bayeux",
        "pinned": "archive",
        "sha256": "6b9865ece2e0667f49128061ab1666e87e3a51fb42a8a102ec34f2691991e54d",
        "file": "sante-fr-cmpea-14i01-ch-bayeux-14i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-lesneven-29g05": {
        "name": "Fiche « CMP CATTP adultes de Lesneven » (29G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP CATTP adultes de Lesneven (29G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lesneven/chpm-cmp-cattp-valy-nevez-adultes-lesneven/cmp-adulte-lesneven-29g05",
        "archive": "https://web.archive.org/web/20261220112346id_/https://www.sante.fr/centre-medico-psychologique-cmp/lesneven/chpm-cmp-cattp-valy-nevez-adultes-lesneven/cmp-adulte-lesneven-29g05",
        "pinned": "archive",
        "sha256": "2dbfb66fe12aab6cbbab14c21f47ffc11bea2df0e80a5c783dc90fdee6931804",
        "file": "sante-fr-cmp-adulte-lesneven-29g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-saint-martin-des-champs-29g06": {
        "name": "Fiche « CMP CATTP adultes de Saint-Martin-des-Champs » (29G06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP CATTP adultes de Saint-Martin-des-Champs (29G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saint-martin-des-champs/chpm-cmp-cattp-adultes-st-martin-des-champs/cmp-adulte-saint-martin-des-champs-29g06",
        "archive": "https://web.archive.org/web/20261220112426id_/https://www.sante.fr/centre-medico-psychologique-cmp/saint-martin-des-champs/chpm-cmp-cattp-adultes-st-martin-des-champs/cmp-adulte-saint-martin-des-champs-29g06",
        "pinned": "archive",
        "sha256": "33908794b90127a711291bee0be4af5355a442807561218de0cc2b1fa3684f08",
        "file": "sante-fr-cmp-adulte-saint-martin-des-champs-29g06-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-huelgoat-29g07": {
        "name": "Fiche « CMP CATTP adultes de Huelgoat » (29G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP CATTP adultes de Huelgoat (29G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/huelgoat/chpm-cmp-cattp-adultes-huelgoat/cmp-adulte-huelgoat-29g07",
        "archive": "https://web.archive.org/web/20261220112545id_/https://www.sante.fr/centre-medico-psychologique-cmp/huelgoat/chpm-cmp-cattp-adultes-huelgoat/cmp-adulte-huelgoat-29g07",
        "pinned": "archive",
        "sha256": "d4b9e94e7845b62b74d669f4819bf3cbaf9c4018b886825920f10e8998dacd12",
        "file": "sante-fr-cmp-adulte-huelgoat-29g07-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-nimes-les-tilleus-30g02": {
        "name": "Fiche « CMP adultes Les Tilleuls de Nîmes » (30G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Les Tilleuls de Nîmes (30G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/nimes/chu-nimes-psychiatrie-adulte-cmpa-les-tilleuls-nimes/cmp-adulte-nimes-les-tilleus-30g02",
        "archive": "https://web.archive.org/web/20261220112623id_/https://www.sante.fr/centre-medico-psychologique-cmp/nimes/chu-nimes-psychiatrie-adulte-cmpa-les-tilleuls-nimes/cmp-adulte-nimes-les-tilleus-30g02",
        "pinned": "archive",
        "sha256": "84b0f1edef548a41ec02451bf38d25cfee1a46cbec7a41f694ad130bc9ceb976",
        "file": "sante-fr-cmp-adulte-nimes-les-tilleus-30g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-auch-32g01": {
        "name": "Fiche « CMP CATTP adultes d'Auch » (32G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP CATTP adultes d'Auch (32G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/auch/ch-gers-psychiatrie-adulte-cmp-cattp-auch/cmp-adulte-auch-32g01",
        "archive": "https://web.archive.org/web/20261220112703id_/https://www.sante.fr/centre-medico-psychologique-cmp/auch/ch-gers-psychiatrie-adulte-cmp-cattp-auch/cmp-adulte-auch-32g01",
        "pinned": "archive",
        "sha256": "7d21b8254911149d06483b570afa0557a67f0b420dd2829c3baa5c399558457a",
        "file": "sante-fr-cmp-adulte-auch-32g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-centre-medico-psychologique-cmp-sete-34g08": {
        "name": "Fiche « CMP CATTP La Palanca de Sète » (34G08), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP CATTP La Palanca de Sète (34G08)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/sete/ch-hopitaux-bassin-de-thau-psychiatrie-adulte-cmpcattp-la-palanca-sete/centre-medico-psychologique-cmp-sete-34g08",
        "archive": "https://web.archive.org/web/20261220112915id_/https://www.sante.fr/centre-medico-psychologique-cmp/sete/ch-hopitaux-bassin-de-thau-psychiatrie-adulte-cmpcattp-la-palanca-sete/centre-medico-psychologique-cmp-sete-34g08",
        "pinned": "archive",
        "sha256": "7db9840d18abef2c1c0135e154d84f780b480280f703197502a16a0e8772ac22",
        "file": "sante-fr-centre-medico-psychologique-cmp-sete-34g08-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cattp-pezenas-34g09": {
        "name": "Fiche « CATTP adultes de Pézenas » (34G09), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP adultes de Pézenas (34G09)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/pezenas/ch-beziers-psychiatrie-adulte-cmpcattphdj-pezenas/cattp-pezenas-34g09",
        "archive": "https://web.archive.org/web/20261220112955id_/https://www.sante.fr/centre-medico-psychologique-cmp/pezenas/ch-beziers-psychiatrie-adulte-cmpcattphdj-pezenas/cattp-pezenas-34g09",
        "pinned": "archive",
        "sha256": "31ac85daf5861f2a74c71bc5dd8a229b1208d69a1eee517a2f23cd47537bfd0f",
        "file": "sante-fr-cattp-pezenas-34g09-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-saint-pons-de-thomieres-34g11": {
        "name": "Fiche « CMP adultes de Saint-Pons-de-Thomières » (34G11), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Saint-Pons-de-Thomières (34G11)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saint-pons-de-thomieres/ch-beziers-psychiatrie-adulte-cmp-saint-pons-de-thomieres/cmp-adulte-saint-pons-de-thomieres-34g11",
        "archive": "https://web.archive.org/web/20261220113117id_/https://www.sante.fr/centre-medico-psychologique-cmp/saint-pons-de-thomieres/ch-beziers-psychiatrie-adulte-cmp-saint-pons-de-thomieres/cmp-adulte-saint-pons-de-thomieres-34g11",
        "pinned": "archive",
        "sha256": "aab3e9ebfe7e83bb0479db9bb4b1f7f2eb27ec69a686684a9d582c3cb68ed872",
        "file": "sante-fr-cmp-adulte-saint-pons-de-thomieres-34g11-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-lunel-34i01": {
        "name": "Fiche « CMP enfants de Lunel » (34I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Lunel (34I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lunel/chu-montpellier-psychiatrie-infanto-juvenile-hj-cmp-lunel/cmp-enfants-lunel-34i01",
        "archive": "https://web.archive.org/web/20261220113159id_/https://www.sante.fr/centre-medico-psychologique-cmp/lunel/chu-montpellier-psychiatrie-infanto-juvenile-hj-cmp-lunel/cmp-enfants-lunel-34i01",
        "pinned": "archive",
        "sha256": "744c2298ec918575df5390b26d146f585380d17cfc1995df5570cd94df2ff6d1",
        "file": "sante-fr-cmp-enfants-lunel-34i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfant-et-adolescent-gignac-34i02": {
        "name": "Fiche « CMP enfants et adolescents de Gignac » (34I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants et adolescents de Gignac (34I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/gignac/chu-montpellier-psychiatrie-infanto-juvenile-hj-cmp-cattp-gignac/cmp-enfant-et-adolescent-gignac-34i02",
        "archive": "https://web.archive.org/web/20261220113239id_/https://www.sante.fr/centre-medico-psychologique-cmp/gignac/chu-montpellier-psychiatrie-infanto-juvenile-hj-cmp-cattp-gignac/cmp-enfant-et-adolescent-gignac-34i02",
        "pinned": "archive",
        "sha256": "52bad0152bc7b6c5c576476685ecd8aba8add7c3c20a8101427d67dd1300389b",
        "file": "sante-fr-cmp-enfant-et-adolescent-gignac-34i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cattp-adultes-redon-secteur-35g11": {
        "name": "Fiche « CATTP adultes de Redon » (35G11), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP adultes de Redon (35G11)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/redon/chirc-cattp-redon/cattp-adultes-redon-secteur-35g11",
        "archive": "https://web.archive.org/web/20261220113321id_/https://www.sante.fr/centre-medico-psychologique-cmp/redon/chirc-cattp-redon/cattp-adultes-redon-secteur-35g11",
        "pinned": "archive",
        "sha256": "e652a77b2f2d9933a45971f4bc08ceeb32d4c6fb7c5f703d1e3a9f61c1fd8a94",
        "file": "sante-fr-cattp-adultes-redon-secteur-35g11-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-la-tour-du-pin-pont-de-beauvoisin-passins-secteur-38g11": {
        "name": "Fiche « CMP adultes de La Tour-du-Pin » (38G11), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de La Tour-du-Pin (38G11)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/la-tour-du-pin/cmp-adultes-la-tour-du-pin-esmpi/cmp-adulte-la-tour-du-pin-pont-de-beauvoisin-passins-secteur-38g11",
        "archive": "https://web.archive.org/web/20261220113402id_/https://www.sante.fr/centre-medico-psychologique-cmp/la-tour-du-pin/cmp-adultes-la-tour-du-pin-esmpi/cmp-adulte-la-tour-du-pin-pont-de-beauvoisin-passins-secteur-38g11",
        "pinned": "archive",
        "sha256": "194057de404f9245647bcd64b90f52a15a4be2e202d77af8b69028469d934d10",
        "file": "sante-fr-cmp-adulte-la-tour-du-pin-pont-de-beauvoisin-passins-secteur-38g11-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-de-bourgoin-secteur-38g12": {
        "name": "Fiche « CMP adultes de Bourgoin-Jallieu » (38G12), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Bourgoin-Jallieu (38G12)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/bourgoin-jallieu/cmp-adultes-bourgoin-jallieu/cmp-de-bourgoin-secteur-38g12",
        "archive": "https://web.archive.org/web/20261220113541id_/https://www.sante.fr/centre-medico-psychologique-cmp/bourgoin-jallieu/cmp-adultes-bourgoin-jallieu/cmp-de-bourgoin-secteur-38g12",
        "pinned": "archive",
        "sha256": "ac1e4682937f2de960b8cbc52a74bb76b04f451496720183b42729b7006732df",
        "file": "sante-fr-cmp-de-bourgoin-secteur-38g12-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adultes-pont-de-cheruy-secteur-38g13": {
        "name": "Fiche « CMP adultes de Pont-de-Chéruy » (38G13), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Pont-de-Chéruy (38G13)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/pont-de-cheruy/cmp-adultes-pont-de-cheruy/cmp-adultes-pont-de-cheruy-secteur-38g13",
        "archive": "https://web.archive.org/web/20261220113625id_/https://www.sante.fr/centre-medico-psychologique-cmp/pont-de-cheruy/cmp-adultes-pont-de-cheruy/cmp-adultes-pont-de-cheruy-secteur-38g13",
        "pinned": "archive",
        "sha256": "7683dce00a7d98c289430f2636ddbc747a244e3f528df2e015b54fc339217b0b",
        "file": "sante-fr-cmp-adultes-pont-de-cheruy-secteur-38g13-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-charvieu-secteur-38i06": {
        "name": "Fiche « CMP enfants de Charvieu » (38I06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Charvieu (38I06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/charvieu-chavagneux/cmp-infanto-juvenile-charvieu/cmp-charvieu-secteur-38i06",
        "archive": "https://web.archive.org/web/20261220113734id_/https://www.sante.fr/centre-medico-psychologique-cmp/charvieu-chavagneux/cmp-infanto-juvenile-charvieu/cmp-charvieu-secteur-38i06",
        "pinned": "archive",
        "sha256": "168e052db193cea747aad6ec878b88a8934ecfb679c4cf643c448964ab85176f",
        "file": "sante-fr-cmp-charvieu-secteur-38i06-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-consult-42g05": {
        "name": "Fiche « CMP adultes de Firminy » (42G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Firminy (42G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/firminy/cmp-adultes-firminy/cmp-consult-42g05",
        "archive": "https://web.archive.org/web/20261220113957id_/https://www.sante.fr/centre-medico-psychologique-cmp/firminy/cmp-adultes-firminy/cmp-consult-42g05",
        "pinned": "archive",
        "sha256": "d7419c207440ddedeb40de4ed118efe600a6448088e8ae768acd3360761ee8d1",
        "file": "sante-fr-cmp-consult-42g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-42g07": {
        "name": "Fiche « CMP d'Andrézieux-Bouthéon » (42G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP d'Andrézieux-Bouthéon (42G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/andrezieux-boutheon/psy-plaine-cmp-andrezieux/cmp-42g07",
        "archive": "https://web.archive.org/web/20261220114042id_/https://www.sante.fr/centre-medico-psychologique-cmp/andrezieux-boutheon/psy-plaine-cmp-andrezieux/cmp-42g07",
        "pinned": "archive",
        "sha256": "56b028448b906e442afdbdee04be278a3618cf64ecaf80abc590351503280ca0",
        "file": "sante-fr-cmp-42g07-2026.html",
        "keep_finess": True,
    },
    "sante-fr-centre-medico-psychologique-cmp-les-iris-42i01": {
        "name": "Fiche « CMP enfants et adolescents Les Iris (Roanne) » (42I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants et adolescents Les Iris (Roanne) (42I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/roanne/cmp-infanto-juvenile-les-iris-roanne/centre-medico-psychologique-cmp-les-iris-42i01",
        "archive": "https://web.archive.org/web/20261220114124id_/https://www.sante.fr/centre-medico-psychologique-cmp/roanne/cmp-infanto-juvenile-les-iris-roanne/centre-medico-psychologique-cmp-les-iris-42i01",
        "pinned": "archive",
        "sha256": "34209227fd16757a4814b700c52b5eb2271d9a93e4e10a2b7a9e1bd6580fedaf",
        "file": "sante-fr-centre-medico-psychologique-cmp-les-iris-42i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-42i02": {
        "name": "Fiche « CMP-CATTP infanto-juvénile de Montbrison » (42I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP-CATTP infanto-juvénile de Montbrison (42I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/montbrison/cmpcattp-infanto-juvenile-montbrison/cmp-42i02",
        "archive": "https://web.archive.org/web/20261220114204id_/https://www.sante.fr/centre-medico-psychologique-cmp/montbrison/cmpcattp-infanto-juvenile-montbrison/cmp-42i02",
        "pinned": "archive",
        "sha256": "50fda52802ca82523c93000abeb5ea517bee51e1048dfeada4cdfa6516cb3d58",
        "file": "sante-fr-cmp-42i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-centre-medico-psychologique-du-loroux-bottereau-44i03": {
        "name": "Fiche « CMPEA La Tannerie (Le Loroux-Bottereau) » (44I03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMPEA La Tannerie (Le Loroux-Bottereau) (44I03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/le-loroux-bottereau/ch-georges-daumezon-cmpea-la-tannerie/centre-medico-psychologique-du-loroux-bottereau-44i03",
        "archive": "https://web.archive.org/web/20261220114249id_/https://www.sante.fr/centre-medico-psychologique-cmp/le-loroux-bottereau/ch-georges-daumezon-cmpea-la-tannerie/centre-medico-psychologique-du-loroux-bottereau-44i03",
        "pinned": "archive",
        "sha256": "64f938fe4128173abf2c66939b8bf8a05bcefe1c678824ad82c8d5143146308a",
        "file": "sante-fr-centre-medico-psychologique-du-loroux-bottereau-44i03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-psychiatrie-enfant-et-adolescent-cmp-chateaubriant-44i05": {
        "name": "Fiche « CMPEA de Châteaubriant » (44I05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMPEA de Châteaubriant (44I05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/chateaubriant/epsylan-psychiatrie-de-lenfant-et-de-ladolescent-cmpea-chateaubriant/psychiatrie-enfant-et-adolescent-cmp-chateaubriant-44i05",
        "archive": "https://web.archive.org/web/20261220114352id_/https://www.sante.fr/centre-medico-psychologique-cmp/chateaubriant/epsylan-psychiatrie-de-lenfant-et-de-ladolescent-cmpea-chateaubriant/psychiatrie-enfant-et-adolescent-cmp-chateaubriant-44i05",
        "pinned": "archive",
        "sha256": "d413476d34fae02414a519df5da69d43de051c396a73af87fa74e861134dba23",
        "file": "sante-fr-psychiatrie-enfant-et-adolescent-cmp-chateaubriant-44i05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-geronto-psychiatrie-cahors-46g01": {
        "name": "Fiche « CMP de gérontopsychiatrie de Cahors » (46G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP de gérontopsychiatrie de Cahors (46G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/cahors/ch-jp-falret-psychiatrie-adulte-et-infanto-juvenile-cmp-cattp-cahors/cmp-geronto-psychiatrie-cahors-46g01",
        "archive": "https://web.archive.org/web/20261220114436id_/https://www.sante.fr/centre-medico-psychologique-cmp/cahors/ch-jp-falret-psychiatrie-adulte-et-infanto-juvenile-cmp-cattp-cahors/cmp-geronto-psychiatrie-cahors-46g01",
        "pinned": "archive",
        "sha256": "db8878c9edab95c5a9bf6064a4cda8294cdea30886a4bdec01c0b57e5ef8d5c1",
        "file": "sante-fr-cmp-geronto-psychiatrie-cahors-46g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-la-clairiere-marvejols-48g01": {
        "name": "Fiche « CMP adulte La Clairière (Marvejols) » (48G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte La Clairière (Marvejols) (48G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marvejols/ch-francois-tosquelles-psychiatrie-adulte-cmp-la-clairiere-marvejols/cmp-adulte-la-clairiere-marvejols-48g01",
        "archive": "https://web.archive.org/web/20261220114702id_/https://www.sante.fr/centre-medico-psychologique-cmp/marvejols/ch-francois-tosquelles-psychiatrie-adulte-cmp-la-clairiere-marvejols/cmp-adulte-la-clairiere-marvejols-48g01",
        "pinned": "archive",
        "sha256": "590b57c01cae93926757fde36f7485228320e43d738220f46df49789286b5239",
        "file": "sante-fr-cmp-adulte-la-clairiere-marvejols-48g01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr page of the CATTP enfants du Puy-en-Velay, sister of the CMP page
    # above (no sector code on the page, only children's sector of Haute-Loire).
    "sante-fr-le-puy-cattp-enfants-43i01": {
        "name": "Fiche « CATTP enfants du Puy-en-Velay (CH Sainte-Marie) » (43I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CATTP enfants du Puy-en-Velay (CH Sainte-Marie) (43I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/le-puy-en-velay/chsm43-cattp-enfants-le-puy/cattp-enfants-le-puy",
        "archive": "https://web.archive.org/web/20261220104806id_/https://www.sante.fr/centre-daccueil-therapeutique-temps-partiel-cattp/le-puy-en-velay/chsm43-cattp-enfants-le-puy/cattp-enfants-le-puy",
        "pinned": "archive",
        "sha256": "cdd562bf8be2195f7066bb4ca925ac9e73b6e82d454440444c707c2703c1f4a7",
        "file": "sante-fr-le-puy-cattp-enfants-43i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-lessay-50g02-fbs-picauville-50g02": {
        "name": "Fiche « CMP de Lessay (Fondation Bon Sauveur de Picauville) » (50G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP de Lessay (Fondation Bon Sauveur de Picauville) (50G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/lessay/cmp-lessay-50g02-fbs-picauville",
        "archive": "https://web.archive.org/web/20261220114742id_/https://www.sante.fr/centre-medico-psychologique-cmp/lessay/cmp-lessay-50g02-fbs-picauville",
        "pinned": "archive",
        "sha256": "0d0bc89e5ed825dd3414a8d72d0a1739c1e98651c540c8564d9ddd581572c7e8",
        "file": "sante-fr-cmp-lessay-50g02-fbs-picauville-50g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-l-de-ferjol-50g05-fbs-manche-50g05": {
        "name": "Fiche « CMP Lasthénie de Ferjol de Coutances (Fondation Bon Sauveur de la Manche) » (50G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Lasthénie de Ferjol de Coutances (Fondation Bon Sauveur de la Manche) (50G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/coutances/cmp-l-de-ferjol-50g05-fbs-manche",
        "archive": "https://web.archive.org/web/20261220114822id_/https://www.sante.fr/centre-medico-psychologique-cmp/coutances/cmp-l-de-ferjol-50g05-fbs-manche",
        "pinned": "archive",
        "sha256": "96a24359009a2bae542cb8c130a6a4890a57d9046a5080d356575edcfd65dfef",
        "file": "sante-fr-cmp-l-de-ferjol-50g05-fbs-manche-50g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-inters-50g06-07-ch-de-lestran-50g06": {
        "name": "Fiche « CMP intersectoriel de Pontorson (CH de l'Estran) » (50G06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP intersectoriel de Pontorson (CH de l'Estran) (50G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/pontorson/cmp-inters-50g06-07-ch-de-lestran",
        "archive": "https://web.archive.org/web/20261220114903id_/https://www.sante.fr/centre-medico-psychologique-cmp/pontorson/cmp-inters-50g06-07-ch-de-lestran",
        "pinned": "archive",
        "sha256": "6fbfcaf5fcbb3be05d277b8dcb5e87b3a692a82bbf75e6528a989c327de68508",
        "file": "sante-fr-cmp-inters-50g06-07-ch-de-lestran-50g06-2026.html",
        "keep_finess": True,
    },
    # Sources for three sectors with no structure so far: a Santé.fr page with the
    # sector code in its title (22G01), the Doubs PTSM directory (25G04) and the
    # Vinatier care offer (69G06). The PDFs are existing Wayback captures,
    # byte-identical to the live files.
    "sante-fr-cmp-adulte-lannion-22g01": {
        "name": "Fiche « CMP adultes de Lannion (Fondation Bon Sauveur de Bégard) » (22G01), Santé.fr, septembre 2026",
        "title": "Santé.fr, CMP adultes de Lannion (Fondation Bon Sauveur de Bégard) (22G01)",
        "edition": "septembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/lannion/ch-bon-sauveur-hj-cmp-cattg-adultes-lannion/cmp-adulte-lannion-22g01",
        "archive": "https://web.archive.org/web/20260905080821id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/lannion/ch-bon-sauveur-hj-cmp-cattg-adultes-lannion/cmp-adulte-lannion-22g01",
        "pinned": "archive",
        "sha256": "f1fe59682c34276c90720fdc32ebb30d90069f890485b3320cac7c76db2d85c9",
        "file": "sante-fr-cmp-adulte-lannion-22g01-2026.html",
    },
    "ptsm-doubs-annuaire-2023": {
        "name": "annuaire thématique du PTSM du Doubs, juin 2023",
        "title": "PTSM du Doubs, annuaire thématique",
        "edition": "juin 2023",
        "url": "https://www.ch-novillars.fr/wp-content/uploads/2023/06/PTSM-ANNUAIRE-THEMATIQUE-2023-1.pdf",
        "archive": "https://web.archive.org/web/20230803034131id_/https://www.ch-novillars.fr/wp-content/uploads/2023/06/PTSM-ANNUAIRE-THEMATIQUE-2023-1.pdf",
        "sha256": "691635446f64b028c1eeaf6882de1a20c242c1b1811c11d7af19063b57d04f95",
        "file": "ptsm-doubs-annuaire-2023.pdf",
    },
    "vinatier-offre-de-soins-2023": {
        "name": "« Nouvelle offre de soins », CH Le Vinatier, janvier 2023",
        "title": "CH Le Vinatier, nouvelle offre de soins",
        "edition": "janvier 2023",
        "url": "https://www.ch-le-vinatier.fr/documents/Nouvelle_offre_de_soins_-_format_numerique_JANVIER_2023.pdf",
        "archive": "https://web.archive.org/web/20240602033535id_/https://www.ch-le-vinatier.fr/documents/Nouvelle_offre_de_soins_-_format_numerique_JANVIER_2023.pdf",
        "sha256": "a199320ab2bdf2d357d1b3982d2434f7492b2f0760488a698a4f5cd18c3ab62b",
        "file": "vinatier-offre-de-soins-2023.pdf",
        # Its adult CMPs are named after the communes or Lyon arrondissements
        # they serve, each a whole ANAP sector (69G01-G10, G12); the other
        # FINESS units of those sectors stay listed.
        "keep_finess": True,
    },
    # Patient booklet of the CH de Béziers (June 2025): its one Béziers CMP serves
    # the CH sectors 10 and 11, the two city sectors 34G12 and 34G14. The site
    # blocks scripted downloads, so the copy is the Wayback capture.
    "ch-beziers-livret-consultations-2025": {
        "name": "livret « Consultations externes et examens », CH de Béziers, juin 2025",
        "title": "CH de Béziers, livret consultations externes et examens",
        "edition": "juin 2025",
        "url": "https://ch-beziers.fr/app/uploads/2025/06/Livret-Patients-Consultations-examens.pdf",
        "archive": "https://web.archive.org/web/20251214142607id_/https://ch-beziers.fr/app/uploads/2025/06/Livret-Patients-Consultations-examens.pdf",
        "sha256": "6eb569452d31e14b68aacee09ca7fc628b3f65e816f6ecbddf91f308c05ce91f",
        "file": "ch-beziers-livret-consultations-2025.pdf",
    },
    # Côte-d'Or, CH Robert Morlevat (Semur-en-Auxois), PTSM21 page of the main
    # adult CMP of 21G03 (the Saulieu and Montbard antennas have their own pages).
    # The page slug is "__trashed-2" but it is live and listed by PTSM21. Web page.
    "ptsm21-chrm-adultes": {
        "name": "PTSM21",
        "title": "CMP Adulte (CHRM)",
        "edition": "juin 2026",
        "url": "https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/__trashed-2/",
        "archive": "https://web.archive.org/web/20260612204812id_/https://www.ptsm21.fr/a-qui-s-adresser/vous-souhaitez-un-rdv/__trashed-2/",
        "pinned": "archive",
        "sha256": "11db4ddfe8524ce7e431973fef7bf4e928bae411bab81934744163f0d32f1659",
        "file": "ptsm21-chrm-adultes-2026.html",
    },
    # Ille-et-Vilaine, CHI Redon-Carentoir, page of its adult CMP, which serves
    # "le secteur géographique 35G11". The site has been in maintenance (503) since
    # at least late 2026, so the last capture of the page (2021) is the copy. Web page.
    "ch-redon-cmp-2021": {
        "name": "CHI Redon-Carentoir",
        "title": "Centre médico-psychologique (CMP)",
        "edition": "septembre 2021",
        "url": "https://www.ch-redon-carentoir.fr/patients/je-decouvre-les-services-1945.html?tx_stratishospital_services%5Bservice%5D=34&tx_stratishospital_services%5Baction%5D=show&tx_stratishospital_services%5Bcontroller%5D=Service&cHash=5a869f784653c7dfc66d8c2c652f5664",
        "archive": "https://web.archive.org/web/20210918155849id_/https://www.ch-redon-carentoir.fr/patients/je-decouvre-les-services-1945.html?tx_stratishospital_services%5Bservice%5D=34&tx_stratishospital_services%5Baction%5D=show&tx_stratishospital_services%5Bcontroller%5D=Service&cHash=5a869f784653c7dfc66d8c2c652f5664",
        "pinned": "archive",
        "sha256": "bb31d749b924358013410879b4fbb98eafd4fff86a3ef159dc01019a8c5a1bcf",
        "file": "ch-redon-cmp-2021.html",
    },
    # Savoie, CHS de la Savoie, page "Structures en Savoie": every CMP with address and
    # phone under its named sector (Aix-les-Bains, Tarentaise, Chambéry, La Combe-Maurienne)
    # or numbered intersecteur. The codes come from the FINESS units at the same addresses;
    # the two Chambéry adult CMPs have no FINESS unit, so no code. Web page.
    "chs-savoie-structures-2026": {
        "name": "CHS de la Savoie",
        "title": "Structures en Savoie",
        "edition": "juillet 2026",
        "url": "https://www.chs-savoie.fr/structures-en-savoie/",
        "archive": "https://web.archive.org/web/20260713221957id_/https://www.chs-savoie.fr/structures-en-savoie/",
        "pinned": "archive",
        "sha256": "fc42b7f0a8f9c5f683c9d4ef666a833072d377a3ae7ee6a7bc14ca364450a5c3",
        "file": "chs-savoie-structures-2026.html",
    },
    # Vendée, EPSM Georges Mazurelle: one page per CMP with address and phone; its sector
    # (Littoral 1/2, Bocage 1/2) is only the page's breadcrumb, the code comes from the
    # FINESS units of that sector. One CMP per page, so the other FINESS units stay
    # ("keep_finess"). Web pages.
    "mazurelle-cmp-cattg-pasteur": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG Pasteur",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-pasteur/",
        "archive": "https://web.archive.org/web/20260217181026id_/https://www.ch-mazurelle.fr/cmp-cattg-pasteur/",
        "pinned": "archive",
        "sha256": "09cd90bec362975c313e6fb2d6115561ba08e93ec5f9d47f3072ea0b74b1a553",
        "file": "mazurelle-cmp-cattg-pasteur.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-cattg-hopital-de-jour-val-fleuri": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG et Hôpital de Jour Le Val Fleuri",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-hopital-de-jour-val-fleuri/",
        "archive": "https://web.archive.org/web/20260217183106id_/https://www.ch-mazurelle.fr/cmp-cattg-hopital-de-jour-val-fleuri/",
        "pinned": "archive",
        "sha256": "ba991a2b84f19a0087868bb3de4c98cc7bc909f453b7b4dc40091e31aa287375",
        "file": "mazurelle-cmp-cattg-hopital-de-jour-val-fleuri.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-hopital-de-jour-georges-millandy": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP et Hôpital de Jour Georges Millandy",
        "edition": "janvier 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-hopital-de-jour-georges-millandy/",
        "archive": "https://web.archive.org/web/20260118230907id_/https://www.ch-mazurelle.fr/cmp-hopital-de-jour-georges-millandy/",
        "pinned": "archive",
        "sha256": "f4094b34aab16899f8e9daf4c75e0327eb6c5fde39d792c31352fb2010a9bcdd",
        "file": "mazurelle-cmp-hopital-de-jour-georges-millandy.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-cattg-toulouse-lautrec": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG Toulouse Lautrec",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-toulouse-lautrec/",
        "archive": "https://web.archive.org/web/20260217173830id_/https://www.ch-mazurelle.fr/cmp-cattg-toulouse-lautrec/",
        "pinned": "archive",
        "sha256": "ff6b33c8c242ef857955d7c27223ad95e6b2016ad7ecb320606c140a9a0b5c77",
        "file": "mazurelle-cmp-cattg-toulouse-lautrec.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-cattg-hopital-de-jour-cytises": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG et Hôpital de Jour Les Cytises",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-hopital-de-jour-cytises/",
        "archive": "https://web.archive.org/web/20260217174348id_/https://www.ch-mazurelle.fr/cmp-cattg-hopital-de-jour-cytises/",
        "pinned": "archive",
        "sha256": "3e34efc748baebfedd1be18248a5bf95e0d8ae98ed6d4501faa6cc7b672d12c8",
        "file": "mazurelle-cmp-cattg-hopital-de-jour-cytises.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-cattg-paul-verlaine": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG Paul Verlaine",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-paul-verlaine/",
        "archive": "https://web.archive.org/web/20260217185223id_/https://www.ch-mazurelle.fr/cmp-cattg-paul-verlaine/",
        "pinned": "archive",
        "sha256": "1e6bcac536dcf0e0ff3ca6d1df4ce970fa1a294a704f7f9492477326de256159",
        "file": "mazurelle-cmp-cattg-paul-verlaine.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-hopital-de-jour-gaston-chaissac": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP et Hôpital de Jour Gaston Chaissac",
        "edition": "avril 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-hopital-de-jour-gaston-chaissac/",
        "archive": "https://web.archive.org/web/20260410130732id_/https://www.ch-mazurelle.fr/cmp-hopital-de-jour-gaston-chaissac/",
        "pinned": "archive",
        "sha256": "ecd918426c9d911332315e22bb3de697c83719e8ad6658d4968ce15e25fa50ec",
        "file": "mazurelle-cmp-hopital-de-jour-gaston-chaissac.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-cattg-camille-claudel": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG Camille Claudel",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-camille-claudel/",
        "archive": "https://web.archive.org/web/20260217180328id_/https://www.ch-mazurelle.fr/cmp-cattg-camille-claudel/",
        "pinned": "archive",
        "sha256": "ba007f22195459ee63d8dd4804d234fbfc3dcd9f4bcfce93b3cd46cb4cd653b2",
        "file": "mazurelle-cmp-cattg-camille-claudel.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-adultes-melusine-la-chataigneraie": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP adultes Mélusine La Chataigneraie",
        "edition": "avril 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-adultes-melusine-la-chataigneraie/",
        "archive": "https://web.archive.org/web/20260410131559id_/https://www.ch-mazurelle.fr/cmp-adultes-melusine-la-chataigneraie/",
        "pinned": "archive",
        "sha256": "e7bcd4b19a4f4d3af2d9f3a350c4f9c8296df448f334788e47f4b46e33e885df",
        "file": "mazurelle-cmp-adultes-melusine-la-chataigneraie.html",
        "keep_finess": True,
    },
    "mazurelle-hdj-cmp-cattg-adultes-bleu-chevolleau": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "Hôpital de jour, CMP et CATTG adultes Bleu Chevolleau",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/hdj-cmp-cattg-adultes-bleu-chevolleau/",
        "archive": "https://web.archive.org/web/20260217175710id_/https://www.ch-mazurelle.fr/hdj-cmp-cattg-adultes-bleu-chevolleau/",
        "pinned": "archive",
        "sha256": "53116a95e247277ed843ab8b756ac022982293e6f77449aee15c5871072eae01",
        "file": "mazurelle-hdj-cmp-cattg-adultes-bleu-chevolleau.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-et-cattg-montaigu": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "HDJ, CMP et CATTG Les P’tits K You",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-et-cattg-montaigu/",
        "archive": "https://web.archive.org/web/20260217174412id_/https://www.ch-mazurelle.fr/cmp-et-cattg-montaigu/",
        "pinned": "archive",
        "sha256": "6a3ae3261727a19075d2f526c0fc7898d66142279d8ea64676fdbeadc5d57fbb",
        "file": "mazurelle-cmp-et-cattg-montaigu.html",
        "keep_finess": True,
    },
    "mazurelle-cmp-cattg-de-chantonnay": {
        "name": "EPSM de Vendée Georges Mazurelle",
        "title": "CMP-CATTG de Chantonnay",
        "edition": "février 2026",
        "url": "https://www.ch-mazurelle.fr/cmp-cattg-de-chantonnay/",
        "archive": "https://web.archive.org/web/20260217172403id_/https://www.ch-mazurelle.fr/cmp-cattg-de-chantonnay/",
        "pinned": "archive",
        "sha256": "ecfdb335c604e92826f46d9c91bb44b9a706b11e0d4816694af1c331b226ad0e",
        "file": "mazurelle-cmp-cattg-de-chantonnay.html",
        "keep_finess": True,
    },
    # Vendée, CH Loire Vendée Océan, page "Santé Mentale": its three adult CMPs
    # with address and phone; the CH is the only establishment of 85G05. Web page.
    "ch-lvo-sante-mentale-2025": {
        "name": "CH Loire Vendée Océan",
        "title": "Santé Mentale",
        "edition": "décembre 2025",
        "url": "https://www.ch-lvo.fr/service/hospitalisation-et-consultations/",
        "archive": "https://web.archive.org/web/20251220084555id_/https://www.ch-lvo.fr/service/hospitalisation-et-consultations/",
        "pinned": "archive",
        "sha256": "f3e344f19cec0b1b2d4ac41a3e8b59a69ee25604ddb985fc3def9a13fc5779e8",
        "file": "ch-lvo-sante-mentale-2025.html",
    },
    # Rhône, CH de Saint-Cyr-au-Mont-d'Or, page "Annuaires": the outpatient structures of its
    # pôles G34, G35 (adults) and I14 (children) with address and phone. The page uses pôle names,
    # not ANAP codes, so each code comes from the FINESS unit at the same address. The FINESS
    # Villefranche adult CMP (69G20, no street address) is absent from the page. Web page.
    "ch-st-cyr-annuaire-2025": {
        "name": "CH de Saint-Cyr-au-Mont-d'Or",
        "title": "Annuaires",
        "edition": "janvier 2025",
        "url": "https://www.ch-st-cyr69.fr/annuaires-2/",
        "archive": "https://web.archive.org/web/20250125025514id_/https://www.ch-st-cyr69.fr/annuaires-2/",
        "pinned": "archive",
        "sha256": "b578a027e4f75e2b539d8a2530b977ec87e0df4e00216f3323774f79e21a19e1",
        "file": "ch-st-cyr-annuaire-2025.html",
    },
    # Charente-Maritime, CH La Rochelle: the adult psychiatry page lists the CMP of its numbered
    # sectors 1 to 3 (17G01 to 17G03) and the child page those of intersecteur I. The child
    # CMPs of Marennes and Oléron go to 17I03, the code of those communes. Web pages.
    "ch-larochelle-psychiatrie-adulte-2026": {
        "name": "CH de La Rochelle",
        "title": "Psychiatrie adulte",
        "edition": "janvier 2026",
        "url": "https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20260122154448id_/https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "0191bfab2f6e2f59ecd41aec3085bc61baf21f81ab5aee73e81acaf3f110a348",
        "file": "ch-larochelle-psychiatrie-adulte-2026.html",
    },
    "ch-larochelle-pedopsychiatrie-2025": {
        "name": "CH de La Rochelle",
        "title": "Intersecteur de pédopsychiatrie de l'enfant (0-12 ans)",
        "edition": "novembre 2025",
        "url": "https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/intersecteur-de-pedopsychiatrie-de-lenfant-0-12-ans/",
        "archive": "https://web.archive.org/web/20251117001736id_/https://www.ch-larochelle.fr/service/les-services-de-soins/psychiatrie/intersecteur-de-pedopsychiatrie-de-lenfant-0-12-ans/",
        "pinned": "archive",
        "sha256": "2369ae4ef24f393b951e60ec1d44b99a4505777312f80bc53d66c73dcc859cd6",
        "file": "ch-larochelle-pedopsychiatrie-2025.html",
    },
    # Charente-Maritime, CH Jonzac: the ambulatory pages of its adult sectors of Royan and
    # Jonzac (secteurs 6 and 7 of the pôle page, 17G06 and 17G07 in FINESS) with their
    # antennas, and the child UMPE pages of Royan and Jonzac (17I02). Web pages.
    "ch-jonzac-espas": {
        "name": "CH de Jonzac",
        "title": "ESPAS / ESPRIT (secteur de Royan)",
        "edition": "juin 2026",
        "url": "https://www.ch-jonzac.fr/psychiatrie-adulte/secteur-de-royan/equipe-de-secteur-psychiatrique-daide-et-de-soins-espas-equipe",
        "archive": "https://web.archive.org/web/20260618074620id_/https://www.ch-jonzac.fr/psychiatrie-adulte/secteur-de-royan/equipe-de-secteur-psychiatrique-daide-et-de-soins-espas-equipe",
        "pinned": "archive",
        "sha256": "e4d6134114ecc2f13a2aa8a9cea717a99cdc1da8723d3a0d58f766bb9fe3b8b3",
        "file": "ch-jonzac-espas.html",
    },
    "ch-jonzac-passerelle": {
        "name": "CH de Jonzac",
        "title": "Centre ambulatoire La Passerelle (secteur de Jonzac)",
        "edition": "juillet 2026",
        "url": "https://www.ch-jonzac.fr/psychiatrie-adulte/secteur-de-jonzac/centre-ambulatoire-la-passerelle",
        "archive": "https://web.archive.org/web/20260714071313id_/https://www.ch-jonzac.fr/psychiatrie-adulte/secteur-de-jonzac/centre-ambulatoire-la-passerelle",
        "pinned": "archive",
        "sha256": "c7a4175205cab435f86dc5fa479a21915385d78df04caa035c165da52ca58a05",
        "file": "ch-jonzac-passerelle.html",
    },
    "ch-jonzac-umpe-royan": {
        "name": "CH de Jonzac",
        "title": "UMPE Royan",
        "edition": "mars 2026",
        "url": "https://www.ch-jonzac.fr/pedopsychiatrie/umpe-royan",
        "archive": "https://web.archive.org/web/20260808132017id_/https://www.ch-jonzac.fr/pedopsychiatrie/umpe-royan",
        "pinned": "archive",
        "sha256": "ec3e9f45bdda78c5a227972669fd7f26bf66b5d6d5be857ff898b84568ad4122",
        "file": "ch-jonzac-umpe-royan.html",
    },
    "ch-jonzac-umpe-jonzac": {
        "name": "CH de Jonzac",
        "title": "UMPE Jonzac",
        "edition": "juillet 2026",
        "url": "https://www.ch-jonzac.fr/pedopsychiatrie/umpe-jonzac",
        "archive": "https://web.archive.org/web/20260808135824id_/https://www.ch-jonzac.fr/pedopsychiatrie/umpe-jonzac",
        "pinned": "archive",
        "sha256": "b08a415b38bed39f4fe143ff45d9654f017bd9019a7b8c9dcf292843815355f0",
        "file": "ch-jonzac-umpe-jonzac.html",
    },
    # Charente-Maritime, GH Saintes / Saint-Jean-d'Angély: its adult sector 4 brochure
    # (Saint-Jean-d'Angély, 17G04), the CMP page of its sector 5 (Saintes, 17G05) and its child
    # psychiatry page (17I03). The secteur 4 web page has no capture, hence the brochure.
    "gh-saintes-cmp-secteur-5": {
        "name": "GH Saintes / Saint-Jean-d'Angély",
        "title": "CMP : Centre médico psychologique (secteur 5)",
        "edition": "avril 2026",
        "url": "https://saintes.gh-saintesangely.fr/service/cmp-centre-medico-psychologique-secteur-5/",
        "archive": "https://web.archive.org/web/20260416015927id_/https://saintes.gh-saintesangely.fr/service/cmp-centre-medico-psychologique-secteur-5/",
        "pinned": "archive",
        "sha256": "341b7b54e1d8d02bb30aed6dee4085bb960e2f0269bae574222267b5b9221768",
        "file": "gh-saintes-cmp-secteur-5.html",
    },
    "gh-saintesangely-plaquette-secteur-4": {
        "name": "GH Saintes / Saint-Jean-d'Angély",
        "title": "Structures extra hospitalières, psychiatrie adulte secteur 4",
        "edition": "février 2025",
        "url": "https://gh-saintesangely.fr/app/uploads/2023/09/9344-PLAQUETTE-SECTEUR-4-DE-PSYCHIATRIE-DE-LADULTE-EXT.pdf",
        "archive": "https://web.archive.org/web/20250429112200id_/https://gh-saintesangely.fr/app/uploads/2023/09/9344-PLAQUETTE-SECTEUR-4-DE-PSYCHIATRIE-DE-LADULTE-EXT.pdf",
        "pinned": "archive",
        "sha256": "596bd874a0c26fce7432d47bdaf970807f2c7c8eb607b2b754fb2cae2d18a329",
        "file": "gh-saintesangely-plaquette-secteur-4.pdf",
    },
    "gh-saintes-pedopsychiatrie": {
        "name": "GH Saintes / Saint-Jean-d'Angély",
        "title": "Psychiatrie infanto-juvénile",
        "edition": "juin 2026",
        "url": "https://saintes.gh-saintesangely.fr/specialite/psychiatrie-infanto-juvenile/",
        "archive": "https://web.archive.org/web/20260616144506id_/https://saintes.gh-saintesangely.fr/specialite/psychiatrie-infanto-juvenile/",
        "pinned": "archive",
        "sha256": "4789b915c2232577ca33bb205d18ec4314876bcafe20921d01297d7363f5dd8a",
        "file": "gh-saintes-pedopsychiatrie.html",
    },
    # Gard, CH Alès-Cévennes: the adult psychiatry page lists its three CMP and the child page
    # its two Alès CMP, without sector names; codes from the FINESS units at the same
    # addresses. The child page lacks the Anduze, Saint-Hippolyte and Le Vigan CMP of FINESS,
    # so those stay ("keep_finess"). Web pages.
    "ch-ales-psychiatrie-adulte-2026": {
        "name": "CH Alès-Cévennes",
        "title": "Psychiatrie adulte",
        "edition": "mai 2026",
        "url": "https://www.ch-ales.fr/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20260511045907id_/https://www.ch-ales.fr/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "4282acc0364f9ab6c547bdd9f947b27e278d3dce8182cc59f6bd48b5736f772e",
        "file": "ch-ales-psychiatrie-adulte-2026.html",
    },
    "ch-ales-psychiatrie-enfant-2026": {
        "name": "CH Alès-Cévennes",
        "title": "Psychiatrie enfant et adolescent",
        "edition": "juillet 2026",
        "url": "https://www.ch-ales.fr/psychiatrie-enfant-et-adolescent/",
        "archive": "https://web.archive.org/web/20260715141230id_/https://www.ch-ales.fr/psychiatrie-enfant-et-adolescent/",
        "pinned": "archive",
        "sha256": "bec1f79303e0bfa6c5a550fa0682317d0106dbdeaeb2644480df5b120076c764",
        "file": "ch-ales-psychiatrie-enfant-2026.html",
        "keep_finess": True,
    },
    # Alpes-Maritimes: Santé.fr page of the 06G01 CMP (2022, phone still on the CH Grasse site
    # in 2026), CH Cannes child psychiatry page (06I01), CH Antibes one-CMP pages (keep_finess;
    # the Antibes adult CMP serves both 06G04 and 06G05, which share the town), and the Lenval
    # consultation pages of child sectors 06I03 and 06I04. Web pages.
    "sante-fr-cmp-consultation-hopital-du-petit-paris-06g01": {
        "name": "Santé.fr",
        "title": "CMP consultation hôpital du Petit Paris (06G01)",
        "edition": "août 2022",
        "url": "https://www.sante.fr/centre-hospitalier-ch/grasse/hopital-du-petit-paris/cmp-consultation-hopital-du-petit-paris-06g01",
        "archive": "https://web.archive.org/web/20220819202235id_/https://www.sante.fr/centre-hospitalier-ch/grasse/hopital-du-petit-paris/cmp-consultation-hopital-du-petit-paris-06g01",
        "pinned": "archive",
        "sha256": "a0151961ce2e3aae9f8f82182626d95fce067b93dd8d2736e3051ff2aa40cae8",
        "file": "sante-fr-cmp-consultation-hopital-du-petit-paris-06g01.html",
    },
    "ch-cannes-pedopsychiatrie": {
        "name": "CH de Cannes Simone Veil",
        "title": "Pédopsychiatrie",
        "edition": "mai 2026",
        "url": "https://www.ch-cannes.fr/offre-de-soin/pedopsychiatrie/",
        "archive": "https://web.archive.org/web/20260518125912id_/https://www.ch-cannes.fr/offre-de-soin/pedopsychiatrie/",
        "pinned": "archive",
        "sha256": "35191353c03c20923e9ccd9cbf694a003598bb8ec081f4e68c6d077bafe5e3d8",
        "file": "ch-cannes-pedopsychiatrie.html",
    },
    "ch-antibes-cmp-antibes-adulte": {
        "name": "CH d'Antibes Juan-les-Pins",
        "title": "CMP Antibes - Adulte",
        "edition": "mai 2026",
        "url": "https://www.ch-antibes.fr/fr/cmp-antibes-adulte/5/7/51",
        "archive": "https://web.archive.org/web/20260510225905id_/https://www.ch-antibes.fr/fr/cmp-antibes-adulte/5/7/51",
        "pinned": "archive",
        "sha256": "8f1774032aee8b8f2fb8913827ab640f3210e3c0a86bdd0dcfc298b170e25097",
        "file": "ch-antibes-cmp-antibes-adulte.html",
        "keep_finess": True,
    },
    "ch-antibes-cmp-vence-adulte": {
        "name": "CH d'Antibes Juan-les-Pins",
        "title": "CMP Vence - Adulte",
        "edition": "mai 2026",
        "url": "https://www.ch-antibes.fr/fr/cmp-vence-adulte/5/7/48",
        "archive": "https://web.archive.org/web/20260510235419id_/https://www.ch-antibes.fr/fr/cmp-vence-adulte/5/7/48",
        "pinned": "archive",
        "sha256": "27ce19396d93909a27d373fd330120e305f6ae58605c196d83f9369e9fb7625c",
        "file": "ch-antibes-cmp-vence-adulte.html",
        "keep_finess": True,
    },
    "ch-antibes-cmp-valbonne-enfant": {
        "name": "CH d'Antibes Juan-les-Pins",
        "title": "CMP Valbonne - Enfant",
        "edition": "mai 2026",
        "url": "https://www.ch-antibes.fr/fr/cmp-valbonne-enfant/5/7/65",
        "archive": "https://web.archive.org/web/20260519001131id_/https://www.ch-antibes.fr/fr/cmp-valbonne-enfant/5/7/65",
        "pinned": "archive",
        "sha256": "9a18aa9e4eab6080c3bde4c6faa590ed11b97d72097c97d4253a6c24062fcc08",
        "file": "ch-antibes-cmp-valbonne-enfant.html",
        "keep_finess": True,
    },
    "ch-antibes-cmp-vallauris-enfant": {
        "name": "CH d'Antibes Juan-les-Pins",
        "title": "CMP Vallauris - Enfant",
        "edition": "mai 2026",
        "url": "https://www.ch-antibes.fr/fr/cmp-vallauris-enfant/5/7/41",
        "archive": "https://web.archive.org/web/20260511004104id_/https://www.ch-antibes.fr/fr/cmp-vallauris-enfant/5/7/41",
        "pinned": "archive",
        "sha256": "16002528f1bab43bd7880521a1a7381110443e9f7caac370fffdb40073bcbf01",
        "file": "ch-antibes-cmp-vallauris-enfant.html",
        "keep_finess": True,
    },
    "lenval-consultations-nice-ouest": {
        "name": "Fondation Lenval",
        "title": "Pédopsychiatrie, consultations Nice Ouest",
        "edition": "juillet 2026",
        "url": "https://lenval.org/pedopsychiatrie/consultations_nice_ouest/",
        "archive": "https://web.archive.org/web/20260722101109id_/https://lenval.org/pedopsychiatrie/consultations_nice_ouest/",
        "pinned": "archive",
        "sha256": "04122291b6c8d7fb39b4fc985bfd683f184b3d48459c401463606aeb5cce6e00",
        "file": "lenval-consultations-nice-ouest.html",
    },
    "lenval-consultations-nice-centre-nord": {
        "name": "Fondation Lenval",
        "title": "Pédopsychiatrie, consultations Nice Centre/Nord et Vallées",
        "edition": "juillet 2026",
        "url": "https://lenval.org/pedopsychiatrie/consultations_nice_centre_nord_vesubie_var/",
        "archive": "https://web.archive.org/web/20260722113316id_/https://lenval.org/pedopsychiatrie/consultations_nice_centre_nord_vesubie_var/",
        "pinned": "archive",
        "sha256": "e839415fe575aacc546699a8da05abfbe606c5e5a6db7f11b7f5742b4eda2285",
        "file": "lenval-consultations-nice-centre-nord.html",
    },
    # Rhône: structure pages of the CH Saint Jean de Dieu (Fondation ARHM). Its own pole
    # numbers (G25-G27, i11, i12) do not match ANAP codes, so each CMP goes to the ANAP sector
    # of its commune (adult code for adult poles, child code for i11/i12). No keep_finess: FINESS
    # files several of these child CMPs (Winnicott, Esther Bick, Francheville) under adult sectors.
    # Web pages.
    "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA Saint-Symphorien-d'Ozon",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-cmp-cattp/",
        "archive": "https://web.archive.org/web/20251205152413id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-cmp-cattp/",
        "pinned": "archive",
        "sha256": "43f9b5b3910773c778359830bb0fb687863f77d2e9909bcade8e6c18bd64a9e8",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp.html",
    },
    "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp-le-vieux-village": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA Saint-Priest « Le Vieux Village »",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-cmp-cattp-le-vieux-village/",
        "archive": "https://web.archive.org/web/20251205154804id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-cmp-cattp-le-vieux-village/",
        "pinned": "archive",
        "sha256": "05cd3347369f8add06144948945f1c3cef6b6e24124bb16eaaf8e6eac17d9b6f",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp-le-vieux-village.html",
    },
    "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp-2": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA de Thurins",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-cmp-cattp-2/",
        "archive": "https://web.archive.org/web/20251205150137id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-cmp-cattp-2/",
        "pinned": "archive",
        "sha256": "4b4e0c7bec5aff580e1c877191ee15d927ae07546132670f1bded0e7eae4578f",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-cmp-cattp-2.html",
    },
    "arhm-sjd-centre-medico-psychologique": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP Condrieu",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-medico-psychologique/",
        "archive": "https://web.archive.org/web/20251205140025id_/https://sjd.fondationarhm.fr/structures/centre-medico-psychologique/",
        "pinned": "archive",
        "sha256": "151653276ba7760fa10c6506b13b2f6aa974a711439291a2b65ceb10020ad3f8",
        "file": "arhm-sjd-centre-medico-psychologique.html",
    },
    "arhm-sjd-centre-medico-psychologique-les-bords-du-gier": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP « Les bords du Gier »",
        "edition": "avril 2026",
        "url": "https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-les-bords-du-gier/",
        "archive": "https://web.archive.org/web/20260418031007id_/https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-les-bords-du-gier/",
        "pinned": "archive",
        "sha256": "ca2f51b09e462438bcf265b3c60b34de689699ccc7b9aa1cc12c9411541b4b9c",
        "file": "arhm-sjd-centre-medico-psychologique-les-bords-du-gier.html",
    },
    "arhm-sjd-centre-de-soins-ambulatoires-venissieux-st-fons": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA de Vénissieux Saint-Fons",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-venissieux-st-fons/",
        "archive": "https://web.archive.org/web/20251205155300id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-venissieux-st-fons/",
        "pinned": "archive",
        "sha256": "426c127bd63d60eb51ce66cfa624e9411702ff8ee2e2835f3aaacc523ca9f174",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-venissieux-st-fons.html",
    },
    "arhm-sjd-centre-daction-medico-sociale-precoce-troubles-du-developpem": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA Lyon 7",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-daction-medico-sociale-precoce-troubles-du-developpement/",
        "archive": "https://web.archive.org/web/20251205155850id_/https://sjd.fondationarhm.fr/structures/centre-daction-medico-sociale-precoce-troubles-du-developpement/",
        "pinned": "archive",
        "sha256": "193e5d3ae7079f367c35b696c70b5cb9e1ab04c543568deb2095f2b75960be2e",
        "file": "arhm-sjd-centre-daction-medico-sociale-precoce-troubles-du-developpem.html",
    },
    "arhm-sjd-centre-de-soins-ambulatoires-oullins": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA Oullins",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-oullins/",
        "archive": "https://web.archive.org/web/20251205141027id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-oullins/",
        "pinned": "archive",
        "sha256": "3ef62cf75555776341c943e9d444b954e06514f6265cf5236b3adf64d666d010",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-oullins.html",
    },
    "arhm-sjd-centre-de-soins-ambulatoires-dyvours": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA d'Yvours",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-dyvours/",
        "archive": "https://web.archive.org/web/20251205152851id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-dyvours/",
        "pinned": "archive",
        "sha256": "3a7c0634b14eaad6dde829c6b74392e874a233b879c373510ec1f37dbcb6214b",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-dyvours.html",
    },
    "arhm-sjd-cmp-cattp-csa-pour-adolescents-arthur-rimbaud": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA pour adolescents Arthur Rimbaud",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-cattp-csa-pour-adolescents-arthur-rimbaud-i12/",
        "archive": "https://web.archive.org/web/20251205151821id_/https://sjd.fondationarhm.fr/structures/cmp-cattp-csa-pour-adolescents-arthur-rimbaud-i12/",
        "pinned": "archive",
        "sha256": "e5a72ee22df4949878c4df647fff7e7aaf4b8ae2ca5fb9ebaff95846edf43f02",
        "file": "arhm-sjd-cmp-cattp-csa-pour-adolescents-arthur-rimbaud.html",
    },
    "arhm-sjd-cmp-centre-de-soins-esther-bick": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP Centre de soins Esther Bick",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-centre-de-soins-esther-bick-i12/",
        "archive": "https://web.archive.org/web/20251205151743id_/https://sjd.fondationarhm.fr/structures/cmp-centre-de-soins-esther-bick-i12/",
        "pinned": "archive",
        "sha256": "4d7bcd197d97d5675eff5f22435b7a2b430a06d0c7546e2d044ef7d5f6a147de",
        "file": "arhm-sjd-cmp-centre-de-soins-esther-bick.html",
    },
    "arhm-sjd-cmp-saint-fons": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP de Saint-Fons",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-saint-fons-i12/",
        "archive": "https://web.archive.org/web/20251205154348id_/https://sjd.fondationarhm.fr/structures/cmp-saint-fons-i12/",
        "pinned": "archive",
        "sha256": "e865ace60d7b1560aa1f832d0acb4ddc10ac14e6653df37d63e3c9962a2efe24",
        "file": "arhm-sjd-cmp-saint-fons.html",
    },
    "arhm-sjd-cmp-winnicott-venissieux": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP Winnicott",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-winnicott-venissieux-i12/",
        "archive": "https://web.archive.org/web/20251205153629id_/https://sjd.fondationarhm.fr/structures/cmp-winnicott-venissieux-i12/",
        "pinned": "archive",
        "sha256": "b58052e3951b2298af300ac791df5bbe005ca9c2a8d3985e85bcf878a5b2320e",
        "file": "arhm-sjd-cmp-winnicott-venissieux.html",
    },
    "arhm-sjd-centre-de-soins-ambulatoires-monts-du-lyonnais": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA Monts du Lyonnais",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-monts-du-lyonnais/",
        "archive": "https://web.archive.org/web/20251205140431id_/https://sjd.fondationarhm.fr/structures/centre-de-soins-ambulatoires-monts-du-lyonnais/",
        "pinned": "archive",
        "sha256": "1fc163d7ddbb639b0242f88f8f3b5bd787494131b673a49c21c6b9624a6d41a0",
        "file": "arhm-sjd-centre-de-soins-ambulatoires-monts-du-lyonnais.html",
    },
    "arhm-sjd-cmp-condrieu": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP de Condrieu",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-condrieu-i12/",
        "archive": "https://web.archive.org/web/20251205155718id_/https://sjd.fondationarhm.fr/structures/cmp-condrieu-i12/",
        "pinned": "archive",
        "sha256": "39c52576b05f1f407aacb5cfc5ebd544ac772b103e23669b26afb8626c4cb8ff",
        "file": "arhm-sjd-cmp-condrieu.html",
    },
    "arhm-sjd-cmp-feyzin": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP de Feyzin",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-feyzin-i12/",
        "archive": "https://web.archive.org/web/20251205155537id_/https://sjd.fondationarhm.fr/structures/cmp-feyzin-i12/",
        "pinned": "archive",
        "sha256": "a6933a7c325d03bff590006070eb01ec095b77732fe76b76974afd57ddac461d",
        "file": "arhm-sjd-cmp-feyzin.html",
    },
    "arhm-sjd-cmp-les-bords-du-gier-givors": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP Les Bords du Gier",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/cmp-les-bords-du-gier-givors-i12/",
        "archive": "https://web.archive.org/web/20251205150057id_/https://sjd.fondationarhm.fr/structures/cmp-les-bords-du-gier-givors-i12/",
        "pinned": "archive",
        "sha256": "4277e826b32fda19445dfe99a89351be4848e07fb81b7e2f1e782af7830cbaf0",
        "file": "arhm-sjd-cmp-les-bords-du-gier-givors.html",
    },
    "arhm-sjd-csa-pour-adolescents-givors": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CSA pour adolescents Givors",
        "edition": "février 2026",
        "url": "https://sjd.fondationarhm.fr/structures/csa-pour-adolescents-givors-i12/",
        "archive": "https://web.archive.org/web/20260219060831id_/https://sjd.fondationarhm.fr/structures/csa-pour-adolescents-givors-i12/",
        "pinned": "archive",
        "sha256": "d5a887208bfeecd9e178792a1074618951049f44b3ac9b7a917791fcc2adef8c",
        "file": "arhm-sjd-csa-pour-adolescents-givors.html",
    },
    "arhm-sjd-centre-medico-psychologique-2": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP Pierre-Bénite",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-2/",
        "archive": "https://web.archive.org/web/20251205145024id_/https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-2/",
        "pinned": "archive",
        "sha256": "dca92bd581571a45fb80d4a7fdef4755c78e07c3c4bded4a7658f3c29631b011",
        "file": "arhm-sjd-centre-medico-psychologique-2.html",
    },
    "arhm-sjd-centre-medico-psychologique-3": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP Oullins",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-3/",
        "archive": "https://web.archive.org/web/20251205144032id_/https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-3/",
        "pinned": "archive",
        "sha256": "5d28aa319bba4dec6a791a1a94adc5336454adef0e09016a9ef19bce81452975",
        "file": "arhm-sjd-centre-medico-psychologique-3.html",
    },
    "arhm-sjd-centre-medico-psychologique-4": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP de Sainte-Foy-lès-Lyon",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-4/",
        "archive": "https://web.archive.org/web/20251205143204id_/https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-4/",
        "pinned": "archive",
        "sha256": "ae2ba2f0e1a4b7f6bf799458a08e1b5053cc12ac1cee58a1e81210667b80ddc7",
        "file": "arhm-sjd-centre-medico-psychologique-4.html",
    },
    "arhm-sjd-centre-medico-psychologique-5": {
        "name": "CH Saint Jean de Dieu (Fondation ARHM)",
        "title": "CMP de Francheville",
        "edition": "décembre 2025",
        "url": "https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-5/",
        "archive": "https://web.archive.org/web/20251205142048id_/https://sjd.fondationarhm.fr/structures/centre-medico-psychologique-5/",
        "pinned": "archive",
        "sha256": "17b9fed3214ba5ede50da0bda2f2deeb7967bfe12f6e4994e392be0393a714b6",
        "file": "arhm-sjd-centre-medico-psychologique-5.html",
    },
    # Ain, Centre psychothérapique de l'Ain. La page « Nous orienter » liste les CMP par
    # territoire, sans code : chaque CMP prend le secteur de l'unité FINESS à la même adresse.
    # Les CMP de Ferney-Voltaire, Bellegarde et Oyonnax (enfants) n'y figurent pas, d'où
    # keep_finess. Ardèche, CHSM de Privas : la page « Où consulter ? » liste ses CMP adultes
    # et infanto-juvéniles, sectorisés comme les unités FINESS. Web pages.
    "sante-mentale-ain-nous-orienter": {
        "name": "Centre psychothérapique de l'Ain (Santé mentale Ain)",
        "title": "Nous orienter",
        "edition": "juillet 2026",
        "url": "https://www.sante-mentale-ain.fr/prendre-soin/nous-orienter/",
        "archive": "https://web.archive.org/web/20260717211742id_/https://www.sante-mentale-ain.fr/prendre-soin/nous-orienter/",
        "pinned": "archive",
        "sha256": "ae7f90db819a6e64325dca5d07aeb6edf8e57e73bc5195a30a45ac13197cf5ad",
        "file": "sante-mentale-ain-nous-orienter-2026.html",
        "keep_finess": True,
    },
    "chsm-privas-ou-consulter": {
        "name": "CHSM Sainte-Marie de Privas",
        "title": "Où consulter ?",
        "edition": "janvier 2026",
        "url": "https://www.chsmprivas.ahsm.fr/ou-consulter/",
        "archive": "https://web.archive.org/web/20260126212238id_/https://www.chsmprivas.ahsm.fr/ou-consulter/",
        "pinned": "archive",
        "sha256": "83267d6324d6481a2d5468b01aac78c6840cc179e9db6068ec173c4b65fad216",
        "file": "chsm-privas-ou-consulter-2026.html",
    },
    # Drôme, CHSM Sainte-Marie de Privas : plaquette du CMP et de l'hôpital de jour pour
    # enfants de Montélimar (« intersecteur de pédopsychiatrie Sud », sans code). Montélimar
    # est entière en 26I03 sur l'ANAP ; les autres CMP FINESS du secteur restent (keep_finess). PDF.
    "chsm-privas-cmp-enfants-montelimar": {
        "name": "CHSM Sainte-Marie de Privas",
        "title": "Centre médico-psychologique et hôpital de jour pour enfants et adolescents, Montélimar",
        "edition": "juin 2024",
        "url": "https://www.chsmprivas.ahsm.fr/app/uploads/sites/7/2024/06/CMPHDJIJMONTELIMAR.pub_.pdf",
        "archive": "https://web.archive.org/web/20261223020500id_/https://www.chsmprivas.ahsm.fr/app/uploads/sites/7/2024/06/CMPHDJIJMONTELIMAR.pub_.pdf",
        "pinned": "archive",
        "sha256": "f78bc46f190b83a947fb61dccebcc72c2a3f254e756a78a5976fe8f222de3027",
        "file": "chsm-privas-cmp-enfants-montelimar-2024.pdf",
        "keep_finess": True,
    },
    # Charente, CH Camille Claudel. Ses pages listent les CMP adultes et enfants sans code ;
    # ses six secteurs internes (Cognac, Angoulême, Soyaux, Barbezieux, La Rochefoucauld,
    # Ruffec) ne recoupent pas les quatre secteurs ANAP, donc chaque CMP va au secteur ANAP de
    # sa commune. Les CMP d'Angoulême, commune partagée, sont repris dans chacun de ses
    # secteurs. FINESS classe des unités adultes en 16I01/16I02, d'où pas de keep_finess. Web pages.
    "ch-camille-claudel-cmp-adultes": {
        "name": "CH Camille Claudel",
        "title": "Troubles psychiques chez l'adulte",
        "edition": "mai 2026",
        "url": "https://ch-claudel.fr/offre-de-soins/soins-pour-adultes/troubles-psychiques-chez-ladulte/",
        "archive": "https://web.archive.org/web/20260510205953id_/https://ch-claudel.fr/offre-de-soins/soins-pour-adultes/troubles-psychiques-chez-ladulte/",
        "pinned": "archive",
        "sha256": "3aef4f39089edf6f8155d3560a4a76b958050700b272252ce842cb702b0bf6c1",
        "file": "ch-camille-claudel-cmp-adultes-2026.html",
    },
    "ch-camille-claudel-cmp-enfants": {
        "name": "CH Camille Claudel",
        "title": "Enfance (3-8 ans)",
        "edition": "août 2026",
        "url": "https://ch-claudel.fr/offre-de-soins/soins-enfants-adolescents-sante-mentale/enfance-3-8-ans/",
        "archive": "https://web.archive.org/web/20260810040946id_/https://ch-claudel.fr/offre-de-soins/soins-enfants-adolescents-sante-mentale/enfance-3-8-ans/",
        "pinned": "archive",
        "sha256": "3ee51495946127247725929290953571ae54cd91a37dc0231491d8190e3a6ef4",
        "file": "ch-camille-claudel-cmp-enfants-2026.html",
    },
    # Dordogne. La page CMP du CH de Sarlat cite le secteur 24G05 mais pas l'adresse de ses
    # antennes (Le Bugue, Belvès, Montignac), gardées de FINESS (keep_finess). La page santé
    # mentale de la CPTS Viveval (réseau de soignants du Bergeracois) donne le CMP adulte de
    # Bergerac (24G01) et les CMP enfants du 24I01, sans code ; les autres unités FINESS de ces
    # secteurs sont gardées (keep_finess). Web pages.
    "ch-sarlat-cmp": {
        "name": "Centre hospitalier de Sarlat",
        "title": "CMP",
        "edition": "août 2025",
        "url": "https://ch-sarlat.wixsite.com/monsite/cmp",
        "archive": "https://web.archive.org/web/20250825063404id_/https://ch-sarlat.wixsite.com/monsite/cmp",
        "pinned": "archive",
        "sha256": "c13dd897552baf16fdf2eace2153477943738e5b15533198972f3174daeb0720",
        "file": "ch-sarlat-cmp-2025.html",
        "keep_finess": True,
    },
    "cpts-viveval-parcours-sante-mentale": {
        "name": "CPTS Viveval",
        "title": "Parcours santé mentale",
        "edition": "juillet 2026",
        "url": "https://cpts-viveval.fr/parcours-sante-mentale/",
        "archive": "https://web.archive.org/web/20260715073737id_/https://cpts-viveval.fr/parcours-sante-mentale/",
        "pinned": "archive",
        "sha256": "29256a511af930d28bc8acc858b2ddda0a1f9948adc3466e696f701811c756d3",
        "file": "cpts-viveval-parcours-sante-mentale-2026.html",
        "keep_finess": True,
    },
    # Haute-Savoie. L'EPSM 74 publie une page par CMP (adresse, téléphone) sans code de
    # secteur ; le code vient de l'unité FINESS à la même adresse, et les autres unités FINESS
    # sont gardées (keep_finess). La page pédopsychiatrie du CH Annecy Genevois donne les CMPI
    # du seul intersecteur 74I01. Web pages.
    "epsm74-cmp-bonneville": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP de Bonneville",
        "edition": "janvier 2026",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-bonneville-7",
        "archive": "https://web.archive.org/web/20260124171920id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-bonneville-7",
        "pinned": "archive",
        "sha256": "55f0f143da2472fc3f6a6e61bd9861d53d0fc0094ac33b7e0994672faaf2afd7",
        "file": "epsm74-cmp-bonneville-2026.html",
        "keep_finess": True,
    },
    "epsm74-cmp-laroche": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP de La Roche-sur-Foron",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-la-roche-sur-foron-14",
        "archive": "https://web.archive.org/web/20251006083640id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-la-roche-sur-foron-14",
        "pinned": "archive",
        "sha256": "53859fb1cd280887623dd22ec2ba38ecdd843b3f030f05162aa05820712cb04b",
        "file": "epsm74-cmp-laroche-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmp-stjulien": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP de Saint-Julien-en-Genevois",
        "edition": "mars 2026",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-saint-julien-en-genevois-2",
        "archive": "https://web.archive.org/web/20260303112738id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-saint-julien-en-genevois-2",
        "pinned": "archive",
        "sha256": "ffc6749b877cbb94f844703d03917a81472ccdeed0cbd1529703c46b26b07dba",
        "file": "epsm74-cmp-stjulien-2026.html",
        "keep_finess": True,
    },
    "epsm74-cmp-vetraz": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP Centre Daquin",
        "edition": "février 2026",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-centre-daquin-vetraz-monthoux-3",
        "archive": "https://web.archive.org/web/20260219140510id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-centre-daquin-vetraz-monthoux-3",
        "pinned": "archive",
        "sha256": "5396fe1ca5eef14705ed50d80de91a810b68a26bcf89d31259a15f0f706e34ae",
        "file": "epsm74-cmp-vetraz-2026.html",
        "keep_finess": True,
    },
    "epsm74-cmp-thonon": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP de Thonon-les-Bains",
        "edition": "février 2026",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-thonon-les-bains-25",
        "archive": "https://web.archive.org/web/20260221122126id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-thonon-les-bains-25",
        "pinned": "archive",
        "sha256": "0f194a19511f9475c240f296dd3f468eb036b1bf9b84e55508cf7070d5ead251",
        "file": "epsm74-cmp-thonon-2026.html",
        "keep_finess": True,
    },
    "epsm74-cmp-evian": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP d'Évian-les-Bains",
        "edition": "juin 2026",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-evian-les-bains-24",
        "archive": "https://web.archive.org/web/20260609205917id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-evian-les-bains-24",
        "pinned": "archive",
        "sha256": "892bbfda929c6ea47ee2da8af3ebce7d16e7ef4c0a91c19544a657ad3a46eb0c",
        "file": "epsm74-cmp-evian-2026.html",
        "keep_finess": True,
    },
    "epsm74-cmp-cluses": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP de Cluses",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-cluses-18",
        "archive": "https://web.archive.org/web/20251006080428id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-cluses-18",
        "pinned": "archive",
        "sha256": "34a08723719fd8cf3752b990b909c15b9626943087c5dafc8814375488bf009d",
        "file": "epsm74-cmp-cluses-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmp-sallanches": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMP de Sallanches",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-sallanches-20",
        "archive": "https://web.archive.org/web/20251006063801id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-sallanches-20",
        "pinned": "archive",
        "sha256": "e915311c92ffd1cbedce7aa3361f897d2b0748dab442a95322e8840a82c77451",
        "file": "epsm74-cmp-sallanches-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-stjulien": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI de Saint-Julien-en-Genevois",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-saint-julien-en-genevois-31",
        "archive": "https://web.archive.org/web/20251006073335id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-saint-julien-en-genevois-31",
        "pinned": "archive",
        "sha256": "4d5a63677d55c4bb6fc63ca85ca387bbb2718a99617512760354377ebe403521",
        "file": "epsm74-cmpi-stjulien-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-vetraz": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI de Vétraz-Monthoux",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-vetraz-monthoux-32",
        "archive": "https://web.archive.org/web/20251006075838id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-vetraz-monthoux-32",
        "pinned": "archive",
        "sha256": "dcfc0877222d28c2e853f5d91af936617f379f5155d45650f4900515108fc08f",
        "file": "epsm74-cmpi-vetraz-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-laroche": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI de La Roche-sur-Foron",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-la-roche-sur-foron-37",
        "archive": "https://web.archive.org/web/20251006070023id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-la-roche-sur-foron-37",
        "pinned": "archive",
        "sha256": "f938f196b2bf416a7e8b7fef2283a3b2fc47d347a851e36cd43476a667799584",
        "file": "epsm74-cmpi-laroche-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-thonon": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI de Thonon-les-Bains",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-thonon-les-bains-48",
        "archive": "https://web.archive.org/web/20251006073201id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-thonon-les-bains-48",
        "pinned": "archive",
        "sha256": "50f6cabd8f18030778cae32c8f36191b3fd4a4a47ceb7c8caeffbc3f3b035276",
        "file": "epsm74-cmpi-thonon-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-evian": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI d'Évian-les-Bains",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-evian-les-bains-46",
        "archive": "https://web.archive.org/web/20251006080321id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-evian-les-bains-46",
        "pinned": "archive",
        "sha256": "5597fa2bfb54792a0cfe1fa36bb9d4c25e6a2f5c343346b0dc4fcb3734cb5c12",
        "file": "epsm74-cmpi-evian-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-cluses": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI de Cluses",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-cluses-38",
        "archive": "https://web.archive.org/web/20251006072842id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-cluses-38",
        "pinned": "archive",
        "sha256": "51861cbd4049eb80bfaa8ef99ccdaece0870157cc490cc0889d0b26722190e63",
        "file": "epsm74-cmpi-cluses-2025.html",
        "keep_finess": True,
    },
    "epsm74-cmpi-sallanches": {
        "name": "EPSM de la Haute-Savoie",
        "title": "CMPI de Sallanches",
        "edition": "juillet 2025",
        "url": "https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-sallanches-41",
        "archive": "https://web.archive.org/web/20250711015254id_/https://www.ch-epsm74.org/etablissements/centre-medico-psychologique-infanto-juvenile-sallanches-41",
        "pinned": "archive",
        "sha256": "0189027cd1670832abcdf8bae24297ff023f633765ac18e36dc4510774a32aeb",
        "file": "epsm74-cmpi-sallanches-2025.html",
        "keep_finess": True,
    },
    "ch-annecy-pedopsychiatrie": {
        "name": "Centre hospitalier Annecy Genevois",
        "title": "Pédopsychiatrie",
        "edition": "mai 2026",
        "url": "https://www.ch-annecygenevois.fr/liste-des-services/pedopsychiatrie-unite-de-liason-ulpp/",
        "archive": "https://web.archive.org/web/20260512190906id_/https://www.ch-annecygenevois.fr/liste-des-services/pedopsychiatrie-unite-de-liason-ulpp/",
        "pinned": "archive",
        "sha256": "d5a9153e4da35a8feb99de2587f7bd48e050209f35a436bd04518b5972919558",
        "file": "ch-annecy-pedopsychiatrie-2026.html",
        "keep_finess": True,
    },
    # Yonne. Le CHS de l'Yonne publie une page par CMP. Le secteur adulte vient de l'adresse
    # électronique secteurN@ de chaque page ; l'intersecteur enfant de la commune. Sans
    # keep_finess : FINESS range les CMP adultes aussi dans les intersecteurs enfants. Web pages.
    "chs-yonne-sens": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP de Sens",
        "edition": "juin 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/sens/",
        "archive": "https://web.archive.org/web/20260624150037id_/https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/sens/",
        "pinned": "archive",
        "sha256": "12382676f86f9672b43e708980db318540636b70125104b91ad5e906d5c43230",
        "file": "chs-yonne-sens-2026.html",
    },
    "chs-yonne-joigny": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP de Joigny",
        "edition": "juillet 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/joigny/",
        "archive": "https://web.archive.org/web/20260712151102id_/https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/joigny/",
        "pinned": "archive",
        "sha256": "366f1cb7d39419793dcbdd4a210b624b7089681732de399c966ae81f119ce88d",
        "file": "chs-yonne-joigny-2026.html",
    },
    "chs-yonne-st-florentin": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP de Saint-Florentin",
        "edition": "juin 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/st-florentin/",
        "archive": "https://web.archive.org/web/20260607162552id_/https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/st-florentin/",
        "pinned": "archive",
        "sha256": "3f4b54a3e9cce83aaae804b34dc6a8604783d0902de494a100d4db3935585a3e",
        "file": "chs-yonne-st-florentin-2026.html",
    },
    "chs-yonne-toucy": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP de Toucy",
        "edition": "juin 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/toucy/",
        "archive": "https://web.archive.org/web/20260607170418id_/https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/toucy/",
        "pinned": "archive",
        "sha256": "5813fad8b4783e7abe18ca07629993ec7dacd34cee6a9205a073bfeb99698cbb",
        "file": "chs-yonne-toucy-2026.html",
        "keep_finess": True,
    },
    "chs-yonne-avallon": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP d'Avallon",
        "edition": "septembre 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/avallon/",
        "archive": "https://web.archive.org/web/20260905140431id_/https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/avallon/",
        "pinned": "archive",
        "sha256": "6c6488ba9df3f03cb0ceab42ec7ee21f25b1a859801564c386b320fad319b086",
        "file": "chs-yonne-avallon-2026.html",
    },
    "chs-yonne-tonnerre": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP de Tonnerre",
        "edition": "avril 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/tonnerre/",
        "archive": "https://web.archive.org/web/20260411182406id_/https://www.chs-yonne.fr/ou-consulter/plus-de-18-ans/tonnerre/",
        "pinned": "archive",
        "sha256": "838f7619dc01d97aed9eca527ea8a598b95d06b14be740a55f980ae2e4b45926",
        "file": "chs-yonne-tonnerre-2026.html",
    },
    "chs-yonne-enf-sens": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP enfants de Sens",
        "edition": "mai 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/sens/",
        "archive": "https://web.archive.org/web/20260510113717id_/https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/sens/",
        "pinned": "archive",
        "sha256": "3137ba01a3c95f4e13a8722001146485f808755b86e836aadf8aafb2be93b698",
        "file": "chs-yonne-enf-sens-2026.html",
    },
    "chs-yonne-enf-joigny": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP enfants de Joigny",
        "edition": "août 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/joigny/",
        "archive": "https://web.archive.org/web/20260814220501id_/https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/joigny/",
        "pinned": "archive",
        "sha256": "56bba46dc9797a348519cf1d8221afbdafe61ca85d4f30536c1f731f94a412c7",
        "file": "chs-yonne-enf-joigny-2026.html",
    },
    "chs-yonne-enf-stflorentin": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP enfants de Saint-Florentin",
        "edition": "juin 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/st-florentin/",
        "archive": "https://web.archive.org/web/20260607170943id_/https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/st-florentin/",
        "pinned": "archive",
        "sha256": "a68dcae798735e2c98e1768c7253789f958f1c60649b5bc38e4375a64672512b",
        "file": "chs-yonne-enf-stflorentin-2026.html",
    },
    "chs-yonne-enf-avallon": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP enfants d'Avallon",
        "edition": "juillet 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/avallon/",
        "archive": "https://web.archive.org/web/20260712154635id_/https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/avallon/",
        "pinned": "archive",
        "sha256": "7465347a346e8ebf0d08af05b4dd67a9bb94562cd859e422fe7c53bc26c0948b",
        "file": "chs-yonne-enf-avallon-2026.html",
    },
    "chs-yonne-enf-toucy": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP enfants de Toucy",
        "edition": "décembre 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/toucy/",
        "archive": "https://web.archive.org/web/20261223020129id_/https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/toucy/",
        "pinned": "archive",
        "sha256": "f37420589cdf64c2e30d7571b995c6120b2beaab4800e4a80757dbec64e1dd19",
        "file": "chs-yonne-enf-toucy-2026.html",
    },
    "chs-yonne-enf-tonnerre": {
        "name": "Centre hospitalier spécialisé de l'Yonne",
        "title": "CMP enfants de Tonnerre",
        "edition": "décembre 2026",
        "url": "https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/tonnerre/",
        "archive": "https://web.archive.org/web/20261223020217id_/https://www.chs-yonne.fr/ou-consulter/moins-de-18-ans/tonnerre/",
        "pinned": "archive",
        "sha256": "f9152f926f81e5ac9ca9e56ea29ad497a5c0f941abc601f7bacdd8d8ea0a575b",
        "file": "chs-yonne-enf-tonnerre-2026.html",
    },
    # Cher. Le CH George Sand publie une fiche par service (adresse, téléphone) sans code de
    # secteur ; le code vient de l'unité FINESS à la même adresse, et les autres unités FINESS
    # sont gardées (keep_finess). Web pages.
    "ch-george-sand-vierzon": {
        "name": "Centre hospitalier George Sand",
        "title": "CMP Vierzon Mehun",
        "edition": "décembre 2025",
        "url": "https://www.ch-george-sand.fr/fiche-service.php?SID=21",
        "archive": "https://web.archive.org/web/20251209194001id_/https://www.ch-george-sand.fr/fiche-service.php?SID=21",
        "pinned": "archive",
        "sha256": "27c95d856d23d86ff497e48db11547105d4ed2bc1dfdbd343b98854262655d18",
        "file": "ch-george-sand-vierzon-2025.html",
        "keep_finess": True,
    },
    "ch-george-sand-issoudun": {
        "name": "Centre hospitalier George Sand",
        "title": "CMP Issoudun Lignières",
        "edition": "décembre 2024",
        "url": "https://www.ch-george-sand.fr/fiche-service.php?SID=15",
        "archive": "https://web.archive.org/web/20241213174250id_/https://www.ch-george-sand.fr/fiche-service.php?SID=15",
        "pinned": "archive",
        "sha256": "601b8007657f6e6257ce6cb842aadf477f721bac5c7b3e01619da3c8cbf3a8e1",
        "file": "ch-george-sand-issoudun-2024.html",
        "keep_finess": True,
    },
    "ch-george-sand-vierzon-enf": {
        "name": "Centre hospitalier George Sand",
        "title": "CMPEA / CATTP / HJ - Vierzon",
        "edition": "décembre 2024",
        "url": "https://www.ch-george-sand.fr/fiche-service.php?SID=42",
        "archive": "https://web.archive.org/web/20241216123907id_/https://www.ch-george-sand.fr/fiche-service.php?SID=42",
        "pinned": "archive",
        "sha256": "7df0b1120ac72e3ba3e066e1799c1f5b56b8d05ccb291d8e6bc5d7036f245c35",
        "file": "ch-george-sand-vierzon-enf-2024.html",
        "keep_finess": True,
    },
    "ch-george-sand-carolus": {
        "name": "Centre hospitalier George Sand",
        "title": "CMP / CATTP / HJ enfants - Carolus",
        "edition": "août 2026",
        "url": "https://www.ch-george-sand.fr/fiche-service.php?SID=34",
        "archive": "https://web.archive.org/web/20260811130517id_/https://www.ch-george-sand.fr/fiche-service.php?SID=34",
        "pinned": "archive",
        "sha256": "c0186c1af589e69576369809af8d114c41931651d064f3fd9af3b3877e1203e9",
        "file": "ch-george-sand-carolus-2026.html",
        "keep_finess": True,
    },
    # Eure. Le NH Navarre liste ses CMP et CATTP (adresse, téléphone) sans code de secteur ;
    # le code vient de la commune. Le CMP adultes d'Évreux (15 rue Lépouzé) et le CATTP St Taurin
    # sont omis : Évreux est partagée entre 27G01 et 27G02. Web page.
    "nh-navarre-trouver-un-etablissement": {
        "name": "Nouvel Hôpital de Navarre",
        "title": "Trouver un établissement",
        "edition": "novembre 2025",
        "url": "https://www.nh-navarre.fr/le-nouvel-hopital-de-navarre/connaitre-le-nouvel-hopital-de-navarre/trouver-un-etablissement/",
        "archive": "https://web.archive.org/web/20251110232231id_/https://www.nh-navarre.fr/le-nouvel-hopital-de-navarre/connaitre-le-nouvel-hopital-de-navarre/trouver-un-etablissement/",
        "pinned": "archive",
        "sha256": "84d3ec8977790d1bf10e613caaf13c2cc6b6205a4a936027e382b9b1533ea828",
        "file": "nh-navarre-trouver-un-etablissement-2025.html",
    },
    # Sarthe. L'EPSM de la Sarthe publie une page par CMP (adresse, téléphone) sans code de
    # secteur ; le code vient de la commune, et les autres unités FINESS sont gardées
    # (keep_finess). Web pages.
    "epsm-sarthe-cmp-saint-calais": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Saint Calais",
        "edition": "mai 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-saint-calais/",
        "archive": "https://web.archive.org/web/20260509172557id_/https://epsm-sarthe.fr/structures/cmp-saint-calais/",
        "pinned": "archive",
        "sha256": "54be0e169531907526c08298dfe2a2dd4213acd2bdca0ae3aa1f673da99ee32f",
        "file": "epsm-sarthe-cmp-saint-calais-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-conlie": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Conlie",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-conlie/",
        "archive": "https://web.archive.org/web/20260816082704id_/https://epsm-sarthe.fr/structures/cmp-conlie/",
        "pinned": "archive",
        "sha256": "bfbf204f40a5cc7e169ed1b17e01ac03a0d5cc2f86e406acec5dce8f8007b441",
        "file": "epsm-sarthe-cmp-conlie-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-fresnay-sur-sarthe": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Fresnay sur Sarthe",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-fresnay-sur-sarthe/",
        "archive": "https://web.archive.org/web/20260816065244id_/https://epsm-sarthe.fr/structures/cmp-fresnay-sur-sarthe/",
        "pinned": "archive",
        "sha256": "97362c5d58e49dcfc36513f2197c68378a717d0d454e5e02845ef0e753cc9fa9",
        "file": "epsm-sarthe-cmp-fresnay-sur-sarthe-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-mamers": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Mamers",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-mamers/",
        "archive": "https://web.archive.org/web/20260816063800id_/https://epsm-sarthe.fr/structures/cmp-mamers/",
        "pinned": "archive",
        "sha256": "0ca0a54e7bedbff5a802a2f6b07f2c03b6dc8fedea58b153c087ca304f87d4f3",
        "file": "epsm-sarthe-cmp-mamers-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-la-fleche": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . La Flèche",
        "edition": "mai 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-la-fleche/",
        "archive": "https://web.archive.org/web/20260509162752id_/https://epsm-sarthe.fr/structures/cmp-la-fleche/",
        "pinned": "archive",
        "sha256": "43af4effa8002d509ac2bfdcbdec8524a51e0b46a61ad733e246212d60702a06",
        "file": "epsm-sarthe-cmp-la-fleche-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-sable-sur-sarthe": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Sablé sur Sarthe",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-sable-sur-sarthe/",
        "archive": "https://web.archive.org/web/20260816063631id_/https://epsm-sarthe.fr/structures/cmp-sable-sur-sarthe/",
        "pinned": "archive",
        "sha256": "f6780f2c997b6ae9245063094043a4b359701514eebc664756a8536db586b2fc",
        "file": "epsm-sarthe-cmp-sable-sur-sarthe-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-frantz-fanon-allonnes": {
        "name": "EPSM de la Sarthe",
        "title": "CMP Frantz Fanon +de 18 ans . Allonnes",
        "edition": "juillet 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-frantz-fanon-allonnes/",
        "archive": "https://web.archive.org/web/20260715132633id_/https://epsm-sarthe.fr/structures/cmp-frantz-fanon-allonnes/",
        "pinned": "archive",
        "sha256": "e243f6953f332ea1155316ca4bc5a40f362355ca2cd0f41d3ea517a2879a8352",
        "file": "epsm-sarthe-cmp-frantz-fanon-allonnes-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-montval-sur-loir": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Montval sur Loir",
        "edition": "mai 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-montval-sur-loir/",
        "archive": "https://web.archive.org/web/20260509165435id_/https://epsm-sarthe.fr/structures/cmp-montval-sur-loir/",
        "pinned": "archive",
        "sha256": "0cb108246cf1d9cf6e70801d9704851dfc5787d79ff4b608ce849dd063ffbb5a",
        "file": "epsm-sarthe-cmp-montval-sur-loir-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-la-ferte-bernard": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . La Ferté Bernard",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-la-ferte-bernard/",
        "archive": "https://web.archive.org/web/20260816064401id_/https://epsm-sarthe.fr/structures/cmp-la-ferte-bernard/",
        "pinned": "archive",
        "sha256": "2299da64df963a16c7fd24911f59d757e1be30de38f77123d9e6e8ebdbe6b68d",
        "file": "epsm-sarthe-cmp-la-ferte-bernard-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-marolles-les-braults": {
        "name": "EPSM de la Sarthe",
        "title": "CMP +de 16 ans . Marolles les Braults",
        "edition": "mai 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-marolles-les-braults/",
        "archive": "https://web.archive.org/web/20260509161220id_/https://epsm-sarthe.fr/structures/cmp-marolles-les-braults/",
        "pinned": "archive",
        "sha256": "7e4a37741d5e9a79b395aee94b2d482e737436fb525b19c5ddf553226e972232",
        "file": "epsm-sarthe-cmp-marolles-les-braults-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-cattg-beaumont-sur-sarthe": {
        "name": "EPSM de la Sarthe",
        "title": "CMP/CATTG -de 16 ans . Beaumont sur Sarthe",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-cattg-beaumont-sur-sarthe/",
        "archive": "https://web.archive.org/web/20260816064036id_/https://epsm-sarthe.fr/structures/cmp-cattg-beaumont-sur-sarthe/",
        "pinned": "archive",
        "sha256": "39deb8e829726a43354828f32bba551c908119084da72bd9cc5110ae047487c9",
        "file": "epsm-sarthe-cmp-cattg-beaumont-sur-sarthe-2026.html",
        "keep_finess": True,
    },
    # Pyrénées-Atlantiques, CH de la Côte Basque. Une page par structure, rangée sous « Secteur 6 »,
    # « Secteur 7 » ou « Secteur 8 », qui sont 64G06, 64G07 et 64G08 (les communes concordent).
    # Saint-Palais est sous « Secteur 6 » mais en 64G05 sur la carte ANAP : keep_finess garde le CMP
    # de Mourenx (CH des Pyrénées) dans 64G05. Web pages.
    "chcb-cambo": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) de Cambo les Bains",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1737-centre-medico-psychologique-cmp-de-cambo-les-bains",
        "archive": "https://web.archive.org/web/20250206152624id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1737-centre-medico-psychologique-cmp-de-cambo-les-bains",
        "pinned": "archive",
        "sha256": "b8ae48e79e8486abcc0face3704c6c0bffdd3f3751fa5ec70d23c002e7e7128e",
        "file": "chcb-cambo-2025.html",
    },
    "chcb-saint-jean-pied-de-port": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) de Saint Jean Pied de Port",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1745-centre-medico-psychologique-cmp-de-saint-jean-pied-de-port",
        "archive": "https://web.archive.org/web/20250206160921id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1745-centre-medico-psychologique-cmp-de-saint-jean-pied-de-port",
        "pinned": "archive",
        "sha256": "de1244fde483dff718d3c1daba10cd8bfb51133cf7c1ba22d5b3cf2ae451c5da",
        "file": "chcb-saint-jean-pied-de-port-2025.html",
    },
    "chcb-saint-jean-de-luz": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) Centre d'Accueil Thérapeutique à Temps Partiel (CATTP) de Saint Jean de Luz",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1747-centre-medico-psychologique-cmp-centre-d-accueil-therapeutique-a-temps-partiel-cattp-de-saint-jean-de-luz",
        "archive": "https://web.archive.org/web/20250206171208id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1747-centre-medico-psychologique-cmp-centre-d-accueil-therapeutique-a-temps-partiel-cattp-de-saint-jean-de-luz",
        "pinned": "archive",
        "sha256": "92687d2a9701884beb6a5516d653798fbb2d9c006c4fe06622123286a596ab04",
        "file": "chcb-saint-jean-de-luz-2025.html",
    },
    "chcb-hendaye": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) Hendaye",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1748-centre-medico-psychologique-cmp-hendaye",
        "archive": "https://web.archive.org/web/20250206151521id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1748-centre-medico-psychologique-cmp-hendaye",
        "pinned": "archive",
        "sha256": "d0c165415133c26b490d0bb8b8a7144f9cf2c908680880e401af0364fb2e4fdf",
        "file": "chcb-hendaye-2025.html",
    },
    "chcb-saint-palais": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) de Saint-Palais",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1746-centre-medico-psychologique-cmp-de-saint-palais",
        "archive": "https://web.archive.org/web/20250206162539id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1398-secteur-6/1746-centre-medico-psychologique-cmp-de-saint-palais",
        "pinned": "archive",
        "sha256": "a0721199c75011303faa2388dd59ed86b6eedb9748af494a65000dce469c3a64",
        "file": "chcb-saint-palais-2025.html",
        "keep_finess": True,
    },
    "chcb-anglet": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) Anglet",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1399-secteur-7/1738-centre-medico-psychologique-cmp-de-cambo-les-bains-2",
        "archive": "https://web.archive.org/web/20250206165714id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1399-secteur-7/1738-centre-medico-psychologique-cmp-de-cambo-les-bains-2",
        "pinned": "archive",
        "sha256": "1f3d1311ad635166b54841752b2166917852df226e990ffb803e5a8d7cce5d77",
        "file": "chcb-anglet-2025.html",
    },
    "chcb-biarritz": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) - Centre d' Accueil Thérapeutique à Temps partiel (CATTP) Biarritz",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1399-secteur-7/1739-centre-medico-psychologique-cmp-de-cambo-les-bains-3",
        "archive": "https://web.archive.org/web/20250206150435id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1399-secteur-7/1739-centre-medico-psychologique-cmp-de-cambo-les-bains-3",
        "pinned": "archive",
        "sha256": "54b4884c7c0fbae10975f9465356c3ef635b4e48ecb2829a2f6d254895c7281d",
        "file": "chcb-biarritz-2025.html",
    },
    "chcb-hasparren": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) Hasparren",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1399-secteur-7/1740-centre-medico-psychologique-cmp-de-cambo-les-bains-4",
        "archive": "https://web.archive.org/web/20250206153138id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1399-secteur-7/1740-centre-medico-psychologique-cmp-de-cambo-les-bains-4",
        "pinned": "archive",
        "sha256": "fae64e87459a66382e343738c97e3e78afdaef1d7530acb930f3e6aa1a254024",
        "file": "chcb-hasparren-2025.html",
    },
    "chcb-orok-bat": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Centre Médico-Psychologique (CMP) Orok Bat",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1403-secteur-8/1749-centre-medico-psychologique-cmp-orok-bat",
        "archive": "https://web.archive.org/web/20250206154629id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1403-secteur-8/1749-centre-medico-psychologique-cmp-orok-bat",
        "pinned": "archive",
        "sha256": "c972c4959d98895ffdc85cde32464e4ed181d8d49869fbaf3aef938b43b62701",
        "file": "chcb-orok-bat-2025.html",
    },
    "chcb-orok-bat-hdj": {
        "name": "Centre hospitalier de la Côte Basque",
        "title": "Hopital de Jour Orok Bat (HDJ) Centre d'Accueil Thérapeutique à Temps Partiel (CATTP)",
        "edition": "février 2025",
        "url": "https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1403-secteur-8/1750-hopital-de-jour-orok-bat-hdj-centre-d-accueil-therapeutique-a-temps-partiel-cattp",
        "archive": "https://web.archive.org/web/20250206162948id_/https://www.ch-cotebasque.fr/offre-de-soins/psychiatrie/1403-secteur-8/1750-hopital-de-jour-orok-bat-hdj-centre-d-accueil-therapeutique-a-temps-partiel-cattp",
        "pinned": "archive",
        "sha256": "7fd2bc627767be1ee8d9c7b2fdc9ba5c3ae2445eeb2e6e326600a1294bfa79d2",
        "file": "chcb-orok-bat-hdj-2025.html",
    },
    # Loire-Atlantique. EPSYLAN (Blain) liste ses CMP adultes sans code de secteur ;
    # le code vient de la commune. keep_finess garde les CATTG FINESS. Web page.
    "epsylan-ou-consulter": {
        "name": "EPSYLAN (Établissement psychiatrique de Loire-Atlantique Nord)",
        "title": "Où consulter",
        "edition": "octobre 2025",
        "url": "https://www.ch-epsylan.fr/votre-parcours-de-soins/ou-consulter/",
        "archive": "https://web.archive.org/web/20251016031457id_/https://www.ch-epsylan.fr/votre-parcours-de-soins/ou-consulter/",
        "pinned": "archive",
        "sha256": "27be02fefbe8b41187193e0e1b87c938168deaef4cbcbc7865567a900e1863de",
        "file": "epsylan-ou-consulter-2025.html",
        "keep_finess": True,
    },
    # Pyrénées-Orientales. Le CH de Thuir liste ses structures par pôle, sans code de secteur ;
    # adultes : code de la commune, enfants : mention « secteur Nord/Sud ». CMP du pôle Perpignan
    # (Moulin à Vent, Wilson : 66G03 ou 66G05) et CMP intersectoriel de Perpignan omis. Pas de keep_finess : les unités FINESS
    # restantes ont d'anciennes adresses (St-Paul rue Arago, Thuir enfants) ou ne sont plus listées (Saillagouse). Web page.
    "ch-thuir-annuaire-structures": {
        "name": "Centre hospitalier de Thuir",
        "title": "Annuaire : une structure",
        "edition": "juin 2026",
        "url": "https://www.ch-thuir.fr/annuaire/une-structure/",
        "archive": "https://web.archive.org/web/20260610154946id_/https://www.ch-thuir.fr/annuaire/une-structure/",
        "pinned": "archive",
        "sha256": "59a7d36fd471c48e979e55612911a7b1721fdc12f073d605b10aa4f831f2bd93",
        "file": "ch-thuir-annuaire-structures-2026.html",
    },
    # Maine-et-Loire. Pages du CESAME (une par structure), du CH de Cholet et du CH de Saumur, sans
    # code de secteur : code de la commune, ou de l'annuaire ARS 2023 pour Angers et Cholet. CMP
    # d'Angers des anciens secteurs Maine A/B (Daviers, Quémard Blandin) et CMP enfants d'Angers omis.
    # keep_finess sur les pages CESAME (garde Trélazé). Web pages.
    "cesame-cmp-roi-rene": {
        "name": "CESAME",
        "title": "CMP / VAD / HDJ Roi René",
        "edition": "décembre 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-vad-hdj-roi-rene",
        "archive": "https://web.archive.org/web/20261218225410id_/https://www.ch-cesame-angers.fr/structures/cmp-vad-hdj-roi-rene",
        "pinned": "archive",
        "sha256": "ff23bb73aa970477314c902e6cd4f46f29e3806291794651e4b1348928f80553",
        "file": "cesame-cmp-roi-rene-2026.html",
        "keep_finess": True,
    },
    "cesame-cmp-orgemont": {
        "name": "CESAME",
        "title": "CMP / CATTP Orgemont",
        "edition": "avril 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-cattp-orgemont",
        "archive": "https://web.archive.org/web/20260415170455id_/https://www.ch-cesame-angers.fr/structures/cmp-cattp-orgemont",
        "pinned": "archive",
        "sha256": "28d04ef95b1fd490885f5f7154e4d7abce5ebe9760b55625f29d6d9834d86987",
        "file": "cesame-cmp-orgemont-2026.html",
        "keep_finess": True,
    },
    "cesame-cmp-bauge": {
        "name": "CESAME",
        "title": "CMP / CATTP / HDJ Baugé",
        "edition": "avril 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-bauge",
        "archive": "https://web.archive.org/web/20260415162912id_/https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-bauge",
        "pinned": "archive",
        "sha256": "da2e6311f7230d3fd3587e6503cb63639f81a700e4b6e3db168b0a4dfcb13386",
        "file": "cesame-cmp-bauge-2026.html",
        "keep_finess": True,
    },
    "cesame-cmp-saint-georges-sur-loire": {
        "name": "CESAME",
        "title": "CMP / CATTP / HDJ Saint-Georges-sur-Loire",
        "edition": "avril 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-saint-georges-sur-loire",
        "archive": "https://web.archive.org/web/20260415164430id_/https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-saint-georges-sur-loire",
        "pinned": "archive",
        "sha256": "3b2f52d31fe16e79bf7e6da27085e522a9b2b36a5e8e7172a9c9504d3c101173",
        "file": "cesame-cmp-saint-georges-sur-loire-2026.html",
        "keep_finess": True,
    },
    "cesame-cmp-segre": {
        "name": "CESAME",
        "title": "CMP / CATTP / HDJ Segré",
        "edition": "avril 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-segre",
        "archive": "https://web.archive.org/web/20260415165700id_/https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-segre",
        "pinned": "archive",
        "sha256": "365a5bb0a4932102ba7e0b491382cc050a6f3ca31af060f3c59368f7b9dba88f",
        "file": "cesame-cmp-segre-2026.html",
        "keep_finess": True,
    },
    "cesame-cmp-avrille": {
        "name": "CESAME",
        "title": "CMP / CATTP / HDJ Avrillé",
        "edition": "avril 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-avrille",
        "archive": "https://web.archive.org/web/20260415160423id_/https://www.ch-cesame-angers.fr/structures/cmp-cattp-hdj-avrille",
        "pinned": "archive",
        "sha256": "aa31d31a31a31c16d01748dc76430de2fef98b3d56dacb1b7ef062e7bd76b357",
        "file": "cesame-cmp-avrille-2026.html",
        "keep_finess": True,
    },
    "cesame-cmp-doue-en-anjou": {
        "name": "CESAME",
        "title": "CMP / CATTP Doué-en-Anjou",
        "edition": "avril 2026",
        "url": "https://www.ch-cesame-angers.fr/structures/cmp-cattp-doue-en-anjou",
        "archive": "https://web.archive.org/web/20260415171538id_/https://www.ch-cesame-angers.fr/structures/cmp-cattp-doue-en-anjou",
        "pinned": "archive",
        "sha256": "c4e16aadc038b5741e39e2e93d7738c5e289748a7712ae6e06141b70c1f4b710",
        "file": "cesame-cmp-doue-en-anjou-2026.html",
        "keep_finess": True,
    },
    "ch-cholet-sante-mentale-adulte": {
        "name": "Centre hospitalier de Cholet",
        "title": "Pôle santé mentale adulte",
        "edition": "septembre 2026",
        "url": "https://www.ch-cholet.fr/pole-sante-mentale-adulte",
        "archive": "https://web.archive.org/web/20260905144455id_/https://www.ch-cholet.fr/pole-sante-mentale-adulte",
        "pinned": "archive",
        "sha256": "865f2a51c861d8b8176260bada20ffc9bb9a16b8c21d3e5708c19030809ef797",
        "file": "ch-cholet-sante-mentale-adulte-2026.html",
    },
    "ch-saumur-pedopsychiatrie": {
        "name": "Centre hospitalier de Saumur",
        "title": "Pédopsychiatrie : j'ai moins de 18 ans",
        "edition": "août 2026",
        "url": "https://www.ch-saumur.fr/services/pedopsychiatrie-jai-moins-18-ans",
        "archive": "https://web.archive.org/web/20260816012054id_/https://www.ch-saumur.fr/services/pedopsychiatrie-jai-moins-18-ans",
        "pinned": "archive",
        "sha256": "c84d72b0f38be31baf1dff26e2530d9f90d10640c12ce9b0b53fcc2a76ce3b5c",
        "file": "ch-saumur-pedopsychiatrie-2026.html",
    },
    # Loire-Atlantique. Pages des pôles du CH Georges Daumézon : chacune nomme un
    # « pôle 44 G 0N » dont la liste de communes est celle du 44G0(N+1) de l'ANAP ;
    # le code ANAP est retenu. Web pages.
    "ch-gdaumezon-pole-44g06": {
        "name": "CH Georges Daumézon",
        "title": "Pôle 44 G 06",
        "edition": "janvier 2026",
        "url": "https://www.ch-gdaumezon.fr/pole-44g06",
        "archive": "https://web.archive.org/web/20260119203552id_/https://www.ch-gdaumezon.fr/pole-44g06",
        "pinned": "archive",
        "sha256": "9f033e2780928bff309227e70aa4e879d237c7ee945690c85a33c6a4d590fefd",
        "file": "ch-gdaumezon-pole-44g06-2026.html",
    },
    "ch-gdaumezon-pole-44g07": {
        "name": "CH Georges Daumézon",
        "title": "Pôle 44 G 07",
        "edition": "avril 2026",
        "url": "https://www.ch-gdaumezon.fr/pole-44g07",
        "archive": "https://web.archive.org/web/20260411090806id_/https://www.ch-gdaumezon.fr/pole-44g07",
        "pinned": "archive",
        "sha256": "a5792e1e5cb7f4c51b3508dcb54f401f6af3648fa3d4cd7b476d7ec63f72b953",
        "file": "ch-gdaumezon-pole-44g07-2026.html",
    },
    "ch-gdaumezon-pole-44g08": {
        "name": "CH Georges Daumézon",
        "title": "Pôle 44 G 08",
        "edition": "décembre 2025",
        "url": "https://www.ch-gdaumezon.fr/pole-44g08",
        "archive": "https://web.archive.org/web/20251227164236id_/https://www.ch-gdaumezon.fr/pole-44g08",
        "pinned": "archive",
        "sha256": "23a51a266cb8b16db0fa4974834746971311d158d82816fad86cf4ead56e4654",
        "file": "ch-gdaumezon-pole-44g08-2025.html",
    },
    # Calvados. EPSM Caen : annuaire des structures (adultes, sans code ; secteurs
    # nommés par la page du pôle adulte) et page du pôle de pédopsychiatrie (services
    # sans code, code par commune ; keep_finess garde les CATTP). Web pages.
    "epsm-caen-annuaire-structures": {
        "name": "EPSM Caen",
        "title": "Annuaire des structures",
        "edition": "juillet 2026",
        "url": "https://epsm-caen.fr/annuaire-des-structures/",
        "archive": "https://web.archive.org/web/20260716201457id_/https://epsm-caen.fr/annuaire-des-structures/",
        "pinned": "archive",
        "sha256": "6669348c6580040a83190fca2c01a9ce7714bc8d7af3496ccd69a18d1f7d67cb",
        "file": "epsm-caen-annuaire-structures-2026.html",
    },
    "epsm-caen-pole-pedopsychiatrie": {
        "name": "EPSM Caen",
        "title": "Le pôle de psychiatrie de l'enfant et de l'adolescent",
        "edition": "avril 2026",
        "url": "https://epsm-caen.fr/lepsm-caen/les-poles-dactivites/le-pole-de-psychiatrie-de-lenfant-et-de-ladolescent/",
        "archive": "https://web.archive.org/web/20260411183222id_/https://epsm-caen.fr/lepsm-caen/les-poles-dactivites/le-pole-de-psychiatrie-de-lenfant-et-de-ladolescent/",
        "pinned": "archive",
        "sha256": "a8c82481bf56cd9cd6bbff1c339738a14602383eba19b9ff2b27f80994b0ccb3",
        "file": "epsm-caen-pole-pedopsychiatrie-2026.html",
        "keep_finess": True,
    },
    # Tarn. Pages CMP de la Fondation Bon Sauveur d'Alby (« Secteur N » sans code,
    # qui ne suit pas les communes de l'ANAP) et du CH de Lavaur (sans secteur) :
    # code du secteur de la commune. Web pages.
    "bon-sauveur-alby-cmp-gaillac": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Gaillac",
        "edition": "juin 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-gaillac/",
        "archive": "https://web.archive.org/web/20260612171044id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-gaillac/",
        "pinned": "archive",
        "sha256": "3a281b843522760b1c0b17b4057e985aa3bc996164b151ff8d6ea544f1853015",
        "file": "bon-sauveur-alby-cmp-gaillac-2026.html",
    },
    "bon-sauveur-alby-cmp-graulhet": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Graulhet",
        "edition": "mai 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-graulhet/",
        "archive": "https://web.archive.org/web/20260520102239id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-graulhet/",
        "pinned": "archive",
        "sha256": "417b7471d24c2023c6aec00d2bb0e99296e3c7f4a75f24e6df17f66d96263a0b",
        "file": "bon-sauveur-alby-cmp-graulhet-2026.html",
    },
    "bon-sauveur-alby-cmp-rabastens": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Rabastens",
        "edition": "mai 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-rabastens/",
        "archive": "https://web.archive.org/web/20260520101912id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-rabastens/",
        "pinned": "archive",
        "sha256": "16db7da36e82a39ac1e83baf470dd6f9661aceef43119493dcbcf7e5fb419884",
        "file": "bon-sauveur-alby-cmp-rabastens-2026.html",
    },
    "bon-sauveur-alby-cmp-carmaux": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Carmaux",
        "edition": "juin 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-carmaux/",
        "archive": "https://web.archive.org/web/20260612171643id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-carmaux/",
        "pinned": "archive",
        "sha256": "5d704a5f764230df4847e8f5ae39f978c27f4d8cd592e757037058a5409dc6ec",
        "file": "bon-sauveur-alby-cmp-carmaux-2026.html",
    },
    "bon-sauveur-alby-cmp-cordes": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Cordes-sur-Ciel",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-cordes-sur-ciel/",
        "archive": "https://web.archive.org/web/20260807104800id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-cordes-sur-ciel/",
        "pinned": "archive",
        "sha256": "edf385cf301bf03266f835fd0e0e1259d9d0c36776d894fe362ed2f492b1ced6",
        "file": "bon-sauveur-alby-cmp-cordes-2026.html",
    },
    "bon-sauveur-alby-cmp-valence": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Valence d'Albigeois",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-valence-dalbigeois/",
        "archive": "https://web.archive.org/web/20260807112822id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-valence-dalbigeois/",
        "pinned": "archive",
        "sha256": "7731a6bf17a946f6ff5b648be67977b855b77daf1a56a0c394a53f4e4cf15a0d",
        "file": "bon-sauveur-alby-cmp-valence-2026.html",
    },
    "bon-sauveur-alby-cmp-alban": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP et Hôpital de jour d'Alban",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-et-hopital-de-jour-dalban/",
        "archive": "https://web.archive.org/web/20260807122042id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-et-hopital-de-jour-dalban/",
        "pinned": "archive",
        "sha256": "79e5d0d41a40e90555e7d6685a69206c0afafbb7922988b3a63511727f27a47b",
        "file": "bon-sauveur-alby-cmp-alban-2026.html",
    },
    "bon-sauveur-alby-cmp-lacaune": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Lacaune",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-lacaune/",
        "archive": "https://web.archive.org/web/20260807120351id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-lacaune/",
        "pinned": "archive",
        "sha256": "4ea80f6a3097aa985da2d821fdd082da9d96b8023ab34c6d24241b2af79cbd55",
        "file": "bon-sauveur-alby-cmp-lacaune-2026.html",
    },
    "bon-sauveur-alby-cmp-realmont": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP de Réalmont",
        "edition": "avril 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-realmont/",
        "archive": "https://web.archive.org/web/20260422210125id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-de-realmont/",
        "pinned": "archive",
        "sha256": "3e1fdf78fabe26131adc1c66be8cb115204422449eb29d3ab5e5cef27e4ab8dc",
        "file": "bon-sauveur-alby-cmp-realmont-2026.html",
    },
    "bon-sauveur-alby-cmp-albi": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP d'Albi",
        "edition": "juillet 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-albi/",
        "archive": "https://web.archive.org/web/20260717025948id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-albi/",
        "pinned": "archive",
        "sha256": "ca428760408db3826e53e20e5cc67aa19d57f39d533f36feb1f822e20b39b424",
        "file": "bon-sauveur-alby-cmp-albi-2026.html",
    },
    "bon-sauveur-alby-cmp-cantepau": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP, antenne Cantepau",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-antenne-cantepau/",
        "archive": "https://web.archive.org/web/20260807120806id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-cmp-antenne-cantepau/",
        "pinned": "archive",
        "sha256": "981521ff45f5bc0091f48b7e0ad3c1e63488f32c069eb7bb71e7aef2a2b9941c",
        "file": "bon-sauveur-alby-cmp-cantepau-2026.html",
    },
    "bon-sauveur-alby-cmpea-albi": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMP Enfants d'Albi",
        "edition": "avril 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-cmpea-albi/",
        "archive": "https://web.archive.org/web/20260422202106id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-cmpea-albi/",
        "pinned": "archive",
        "sha256": "2a3d9195b1c62c06c246dd1f7d3645da41308c1cfa6ca7a8c0184bcc5fff7022",
        "file": "bon-sauveur-alby-cmpea-albi-2026.html",
    },
    "bon-sauveur-alby-cmp-adolescents": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "Équipe mobile et de crise, CMP adolescents",
        "edition": "mai 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/equipe-mobile-et-de-crise-cmp-adolescents/",
        "archive": "https://web.archive.org/web/20260520094704id_/https://www.bonsauveuralby.fr/etablissement/equipe-mobile-et-de-crise-cmp-adolescents/",
        "pinned": "archive",
        "sha256": "fcb0f7368c56939c90fac8763288a4ff426cd6ca62eac7ad8deb837c33f8dc94",
        "file": "bon-sauveur-alby-cmp-adolescents-2026.html",
    },
    "bon-sauveur-alby-cmpea-carmaux": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMPEA La Maison Blanche de Carmaux",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-adolescents-cmpea-carmaux/",
        "archive": "https://web.archive.org/web/20260807114732id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-adolescents-cmpea-carmaux/",
        "pinned": "archive",
        "sha256": "13cd1723d8831134e5cb6d0c10c53f89c998494d4c9a83d9f1c7cd621f1ddba2",
        "file": "bon-sauveur-alby-cmpea-carmaux-2026.html",
    },
    "bon-sauveur-alby-cmpea-gaillac": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMPEA de Gaillac",
        "edition": "août 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-adolescents-cmpea-gaillac/",
        "archive": "https://web.archive.org/web/20260807120419id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-adolescents-cmpea-gaillac/",
        "pinned": "archive",
        "sha256": "f3b966ed40a93a188bd366ce36f58c335f39c3a3966ec71411dcb309bb143337",
        "file": "bon-sauveur-alby-cmpea-gaillac-2026.html",
    },
    "bon-sauveur-alby-cmpea-lacaune": {
        "name": "Fondation Bon Sauveur d'Alby",
        "title": "CMPEA de Lacaune",
        "edition": "juillet 2026",
        "url": "https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-etadolescents-cmpea-de-lacaune/",
        "archive": "https://web.archive.org/web/20260717025351id_/https://www.bonsauveuralby.fr/etablissement/centre-medico-psychologique-enfants-etadolescents-cmpea-de-lacaune/",
        "pinned": "archive",
        "sha256": "0e3d830044255bec1a144aa0b327981f398e6ddadc78bb44efbb24e8575e9c16",
        "file": "bon-sauveur-alby-cmpea-lacaune-2026.html",
    },
    "ch-lavaur-cmp-adultes-lavaur": {
        "name": "CH de Lavaur",
        "title": "CMP adultes Lavaur",
        "edition": "novembre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-adultes-lavaur",
        "archive": "https://web.archive.org/web/20241108071949id_/https://ch-lavaur.fr/psychiatrie/cmp-adultes-lavaur",
        "pinned": "archive",
        "sha256": "17c286bff33fd0eb92f0d598c6273ae61d875b967764d115e07735edeb191530",
        "file": "ch-lavaur-cmp-adultes-lavaur-2024.html",
    },
    "ch-lavaur-cmp-adultes-saint-sulpice": {
        "name": "CH de Lavaur",
        "title": "CMP adultes Saint-Sulpice",
        "edition": "septembre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-adultes-saint-sulpice",
        "archive": "https://web.archive.org/web/20240920112347id_/https://ch-lavaur.fr/psychiatrie/cmp-adultes-saint-sulpice",
        "pinned": "archive",
        "sha256": "691e29d19b9563de896e24b67c0a2e7d5a5861d7805762fc8781dcd17801a40e",
        "file": "ch-lavaur-cmp-adultes-saint-sulpice-2024.html",
    },
    "ch-lavaur-cmp-adultes-castres": {
        "name": "CH de Lavaur",
        "title": "CMP adultes Castres",
        "edition": "octobre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-adultes-castres",
        "archive": "https://web.archive.org/web/20241011115243id_/https://ch-lavaur.fr/psychiatrie/cmp-adultes-castres",
        "pinned": "archive",
        "sha256": "23bfb0fd6d04c0589968cbbb9db6fbc92b75ee1dfb759fe28f3c33f18a4c0a50",
        "file": "ch-lavaur-cmp-adultes-castres-2024.html",
    },
    "ch-lavaur-cmp-adultes-mazamet": {
        "name": "CH de Lavaur",
        "title": "CMP adultes Mazamet",
        "edition": "novembre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-adultes-mazamet",
        "archive": "https://web.archive.org/web/20241108091441id_/https://ch-lavaur.fr/psychiatrie/cmp-adultes-mazamet",
        "pinned": "archive",
        "sha256": "a0ef6c43ead33d9295ccc57a9645cf2192836ecf38478c7af10d3c38090645fb",
        "file": "ch-lavaur-cmp-adultes-mazamet-2024.html",
    },
    "ch-lavaur-cmp-enfants-lavaur": {
        "name": "CH de Lavaur",
        "title": "CMP enfants Lavaur",
        "edition": "septembre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-enfants-lavaur",
        "archive": "https://web.archive.org/web/20240920105129id_/https://ch-lavaur.fr/psychiatrie/cmp-enfants-lavaur",
        "pinned": "archive",
        "sha256": "ab92338caed3c65fd061f69c62c58cf85788f2ff9d039691f15252820b9a04a4",
        "file": "ch-lavaur-cmp-enfants-lavaur-2024.html",
    },
    "ch-lavaur-cmp-enfants-graulhet": {
        "name": "CH de Lavaur",
        "title": "CMP enfants Graulhet",
        "edition": "octobre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-enfants-graulhet",
        "archive": "https://web.archive.org/web/20241011123607id_/https://ch-lavaur.fr/psychiatrie/cmp-enfants-graulhet",
        "pinned": "archive",
        "sha256": "d5248296380f4c95e3754be41d7e6432b30001739be572e08801e3333341cf84",
        "file": "ch-lavaur-cmp-enfants-graulhet-2024.html",
    },
    "ch-lavaur-cmp-enfants-castres": {
        "name": "CH de Lavaur",
        "title": "CMP enfants Castres",
        "edition": "octobre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-enfants-castres",
        "archive": "https://web.archive.org/web/20241011103732id_/https://ch-lavaur.fr/psychiatrie/cmp-enfants-castres",
        "pinned": "archive",
        "sha256": "a645cb2178120a6dc94389b776ecb710f95a64328e7b32be13fe488678af5daa",
        "file": "ch-lavaur-cmp-enfants-castres-2024.html",
    },
    "ch-lavaur-cmp-adolescents-castres": {
        "name": "CH de Lavaur",
        "title": "CMP adolescents Castres",
        "edition": "octobre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-adolescents-castres",
        "archive": "https://web.archive.org/web/20241011124533id_/https://ch-lavaur.fr/psychiatrie/cmp-adolescents-castres",
        "pinned": "archive",
        "sha256": "f215caf99583fc917d452f35dd808f08a6e1ca6834b9bde17bae7c8134c77f98",
        "file": "ch-lavaur-cmp-adolescents-castres-2024.html",
    },
    "ch-lavaur-cmp-enfants-mazamet": {
        "name": "CH de Lavaur",
        "title": "CMP enfants Mazamet",
        "edition": "septembre 2024",
        "url": "https://ch-lavaur.fr/psychiatrie/cmp-enfants-mazamet",
        "archive": "https://web.archive.org/web/20240920101641id_/https://ch-lavaur.fr/psychiatrie/cmp-enfants-mazamet",
        "pinned": "archive",
        "sha256": "47e7533d252264ad3e7e3cbf7c8d50b48f5ad2e7934434e2a49468db3014e81b",
        "file": "ch-lavaur-cmp-enfants-mazamet-2024.html",
    },
    # Loiret. EPSM du Loiret (pages des filières adulte et enfant, CMP sans
    # secteur) et CH de l'agglomération montargoise : code du secteur de la
    # commune ; les CMP d'Orléans (ville partagée) ne sont pas repris. Web pages.
    "epsm-loiret-filiere-ambulatoire": {
        "name": "EPSM du Loiret",
        "title": "Filière ambulatoire (psychiatrie de l'adulte)",
        "edition": "juin 2026",
        "url": "https://www.epsm-loiret.fr/nos-activites/psychiatrie-de-ladulte/filiere-ambulatoire/",
        "archive": "https://web.archive.org/web/20260616221347id_/https://www.epsm-loiret.fr/nos-activites/psychiatrie-de-ladulte/filiere-ambulatoire/",
        "pinned": "archive",
        "sha256": "0ad71920518325434b32e7a6ee67a2ffc0f765ccd4b0a541b85eaebe57619535",
        "file": "epsm-loiret-filiere-ambulatoire-2026.html",
    },
    "epsm-loiret-pedopsychiatrie": {
        "name": "EPSM du Loiret",
        "title": "Psychiatrie de l'enfant et de l'adolescent",
        "edition": "décembre 2026",
        "url": "https://www.epsm-loiret.fr/nos-activites/psychiatrie-de-lenfant-et-de-ladolescent/",
        "archive": "https://web.archive.org/web/20261215181445id_/https://www.epsm-loiret.fr/nos-activites/psychiatrie-de-lenfant-et-de-ladolescent/",
        "pinned": "archive",
        "sha256": "ffcdc3389f40a45e49d34dc60de1f5dd1958c381f63d5e3f4608f6237090ccf6",
        "file": "epsm-loiret-pedopsychiatrie-2026.html",
    },
    "ch-montargis-services": {
        "name": "CH de l'agglomération montargoise",
        "title": "Services par ordre alphabétique",
        "edition": "février 2025",
        "url": "https://www.ch-montargis.fr/services/services-par-ordre-alphabetique",
        "archive": "https://web.archive.org/web/20250208181555id_/https://www.ch-montargis.fr/services/services-par-ordre-alphabetique",
        "pinned": "archive",
        "sha256": "c505f488d3d062953b1843a241e8c6c2be12ddf3a0d7916425bff043dec15ef0",
        "file": "ch-montargis-services-2025.html",
    },
    # Manche. Fondation Bon Sauveur (pages CMP et temps partiel adultes, CMP
    # enfants) et CH de l'Estran (plaquette des CMP adultes, avril 2023), sans
    # secteur : code du secteur de la commune. Carentan, partagée en adultes, n'est
    # reprise qu'en enfants (50I01) ; la plaquette enfants de l'Estran (2021) est
    # trop ancienne. Web pages and PDF.
    "fbs-manche-cmp-adultes": {
        "name": "Fondation Bon Sauveur de la Manche",
        "title": "Centres médico-psychologiques (psychiatrie adulte)",
        "edition": "avril 2026",
        "url": "https://www.fbs50.fr/psychiatrie-adulte/centres-medico-psychologiques/",
        "archive": "https://web.archive.org/web/20260411084723id_/https://www.fbs50.fr/psychiatrie-adulte/centres-medico-psychologiques/",
        "pinned": "archive",
        "sha256": "01b6f1a77b3b4445ed67f501c9e22284facf94170839d6ae496d18c395a62524",
        "file": "fbs-manche-cmp-adultes-2026.html",
    },
    "fbs-manche-temps-partiel-adultes": {
        "name": "Fondation Bon Sauveur de la Manche",
        "title": "Activités et soins à temps partiel (psychiatrie adulte)",
        "edition": "avril 2026",
        "url": "https://www.fbs50.fr/psychiatrie-adulte/activites-et-soins-a-temps-partiel/",
        "archive": "https://web.archive.org/web/20260411083141id_/https://www.fbs50.fr/psychiatrie-adulte/activites-et-soins-a-temps-partiel/",
        "pinned": "archive",
        "sha256": "e7b3fdae8b47be4935d9c89984caead86451381bbea248d643254bafbb6ec512",
        "file": "fbs-manche-temps-partiel-adultes-2026.html",
    },
    "fbs-manche-cmp-enfants": {
        "name": "Fondation Bon Sauveur de la Manche",
        "title": "Centres médico-psychologiques (pédopsychiatrie)",
        "edition": "mars 2026",
        "url": "https://www.fbs50.fr/pedopsychiatrie/centres-medico-psychologiques/",
        "archive": "https://web.archive.org/web/20260309154739id_/https://www.fbs50.fr/pedopsychiatrie/centres-medico-psychologiques/",
        "pinned": "archive",
        "sha256": "fc6a79867d6ed378df8eea2615dcdd04df6b3d0ce70c61575bc6fec6fa24355e",
        "file": "fbs-manche-cmp-enfants-2026.html",
    },
    "ch-estran-cmp-adultes-2023": {
        "name": "CH de l'Estran",
        "title": "Les CMP adultes (plaquette)",
        "edition": "avril 2023",
        "url": "https://www.ch-estran.fr/wp-content/uploads/2023/05/plaquette-CMP-PSMA-avril-2023-V2-internet.pdf",
        "archive": "https://web.archive.org/web/20240715034909id_/https://www.ch-estran.fr/wp-content/uploads/2023/05/plaquette-CMP-PSMA-avril-2023-V2-internet.pdf",
        "pinned": "archive",
        "sha256": "62b9116d60b8f0b8d0591ddb7ac932b18b5c693a2ab6b9dcf1e7c52b23e73a23",
        "file": "ch-estran-cmp-adultes-2023.pdf",
    },
    # Indre-et-Loire. Pages CMP du CHRU de Tours (Psychiatrie B, Chinon, CHIC,
    # Clocheville) et page psychiatrie adultes du CH intercommunal Amboise
    # Château-Renault. Seule Clocheville nomme son intersecteur (II) ; ailleurs code
    # du secteur de la commune. Psychiatrie B, Chinon et Clocheville gardent FINESS
    # (CMP Psychiatrie A de Chambray, antenne de Sainte-Maure, autres CMP enfants).
    # Web pages.
    "chu-tours-cmp-psychiatrie-b": {
        "name": "CHRU de Tours",
        "title": "Psychiatrie B, CMP, CATTP et hôpital de jour Espace de la Douzillère",
        "edition": "juillet 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/psychiatrie-b-cpts-hospitalisation-de-jour-cattp-cmp-espace-de-la-douzillere/",
        "archive": "https://web.archive.org/web/20260718053724id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/psychiatrie-b-cpts-hospitalisation-de-jour-cattp-cmp-espace-de-la-douzillere/",
        "pinned": "archive",
        "sha256": "91162260f748d0ae9281a35a010295c4576425eb27395467fedd5f2eab895aca",
        "file": "chu-tours-cmp-psychiatrie-b-2026.html",
        "keep_finess": True,
    },
    "chu-tours-cmp-chinon": {
        "name": "CHRU de Tours",
        "title": "Centre médico-psychologique Saint Jean de Chinon",
        "edition": "juin 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-saint-jean-de-chinon/",
        "archive": "https://web.archive.org/web/20260609053531id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-saint-jean-de-chinon/",
        "pinned": "archive",
        "sha256": "43636e59546862bcdea7305beb0cb2ea67d0586570c42d5fb39dc7a9d6703098",
        "file": "chu-tours-cmp-chinon-2026.html",
        "keep_finess": True,
    },
    "chic-amboise-psychiatrie-adultes": {
        "name": "CH intercommunal Amboise Château-Renault",
        "title": "Psychiatrie adultes",
        "edition": "février 2025",
        "url": "https://ch-amboise-chateaurenault.fr/psychiatrie/",
        "archive": "https://web.archive.org/web/20250217131728id_/https://ch-amboise-chateaurenault.fr/psychiatrie/",
        "pinned": "archive",
        "sha256": "f14ae677d620dd810053766617ecf714296ca59ed80fe0367f900385503fc2b9",
        "file": "chic-amboise-psychiatrie-adultes-2025.html",
    },
    "chu-tours-cmp-chic": {
        "name": "CHRU de Tours",
        "title": "Centre médico-psychologique du CH intercommunal Amboise Château-Renault",
        "edition": "mai 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-centre-hospitalier-intercommunal-amboise-chateau-renault-chic/",
        "archive": "https://web.archive.org/web/20260519062741id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-centre-hospitalier-intercommunal-amboise-chateau-renault-chic/",
        "pinned": "archive",
        "sha256": "9649c787bab257bfc2e1958bfb7001b5c7e7c148d4ea92892d9375785226977d",
        "file": "chu-tours-cmp-chic-2026.html",
    },
    "chu-tours-cmp-clocheville": {
        "name": "CHRU de Tours",
        "title": "Centre médico-psychologique pédiatrique Clocheville",
        "edition": "août 2026",
        "url": "https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-clocheville/",
        "archive": "https://web.archive.org/web/20260813151345id_/https://www.chu-tours.fr/etre-soigne-et-rendre-visite-a-un-patient/joindre-le-chru/liste-des-services/centre-medico-psychologique-cmp-clocheville/",
        "pinned": "archive",
        "sha256": "216319f37ed1dc2efcafb4091123698a6750ee7e860b1a42611587faf22210d9",
        "file": "chu-tours-cmp-clocheville-2026.html",
        "keep_finess": True,
    },
    # Deux-Sèvres. Page « parcours de soin » du PTSM 79 (santementale79.fr), qui
    # numérote les secteurs adultes 1 à 5 : 4 Thouarsais, 5 Bressuirais ; ailleurs
    # code du secteur de la commune. Elle met Parthenay (CMP adulte et enfants du CH
    # de Niort) en secteur 3, l'ANAP en 79G04 et 79I02 : non repris. Page
    # pédopsychiatrie du CH Nord Deux-Sèvres pour l'UMPEA de Thouars. Web pages.
    "ptsm79-parcours-soin": {
        "name": "PTSM des Deux-Sèvres (santementale79.fr)",
        "title": "Parcours de soin",
        "edition": "juillet 2026",
        "url": "https://santementale79.fr/parcours-soin/",
        "archive": "https://web.archive.org/web/20260716071603id_/https://santementale79.fr/parcours-soin/",
        "pinned": "archive",
        "sha256": "b7c6a50419de4c64c56fb82c57ee07014b37d3c40bf9a4d01a860cf434c6b87f",
        "file": "ptsm79-parcours-soin-2026.html",
    },
    "chnds-pedopsychiatrie": {
        "name": "CH Nord Deux-Sèvres",
        "title": "Pédopsychiatrie",
        "edition": "février 2026",
        "url": "https://www.chnds.fr/Pedo-psychiatrie/5/13/5",
        "archive": "https://web.archive.org/web/20260210063441id_/https://www.chnds.fr/Pedo-psychiatrie/5/13/5",
        "pinned": "archive",
        "sha256": "33c5da165ad58f21d0bb88fd2867ec11096618fd4730ae4131ffac258fc53862",
        "file": "chnds-pedopsychiatrie-2026.html",
    },
    # Puy-de-Dôme, CH Sainte-Marie de Clermont-Ferrand, page « où consulter »,
    # sans code de secteur. Seuls les CMP hors de Clermont-Ferrand (ville partagée
    # entre cinq secteurs) sont repris, avec le code du secteur de leur commune :
    # Youx (63G03), Riom (63G05, 63I02), Issoire (63G06), Saint-Éloy (63I02). Web page.
    "chsm-clermont-ou-consulter": {
        "name": "CH Sainte-Marie de Clermont-Ferrand",
        "title": "Où consulter ?",
        "edition": "janvier 2026",
        "url": "https://www.chsmclermontferrand.ahsm.fr/ou-consulter/",
        "archive": "https://web.archive.org/web/20260105211939id_/https://www.chsmclermontferrand.ahsm.fr/ou-consulter/",
        "pinned": "archive",
        "sha256": "9ce430159caac6d87ef99e55ef1f9c8531c322507894c999d184cd518fd6daf6",
        "file": "chsm-clermont-ou-consulter-2026.html",
    },
    # Landes. CH de Mont-de-Marsan : pages « Secteur Landes Nord » (40G01) et « Secteur Landes Est »
    # (40G02), comme Landes Sud ; le site a été refait et seules les captures de mai 2024 les gardent.
    # Tous les lieux marqués CMP sont repris, y compris ceux à consultations infirmières seules.
    # Pages enfants (40I01, code de la commune) et CH de Dax (40G04, 40I02, code de la commune). Web pages.
    "ch-mont-de-marsan-secteur-landes-nord": {
        "name": "CH de Mont-de-Marsan",
        "title": "Secteur Landes Nord",
        "edition": "mai 2024 (capture)",
        "url": "https://www.ch-mt-marsan.fr/psychiatrie-adulte/secteur-landes-nord-460.html",
        "archive": "https://web.archive.org/web/20240521111620id_/https://www.ch-mt-marsan.fr/psychiatrie-adulte/secteur-landes-nord-460.html",
        "pinned": "archive",
        "sha256": "5bbf3e254dbd4aca6982f6eb70c9a102de8ef87699f29ea9911add831f898cbc",
        "file": "ch-mont-de-marsan-secteur-landes-nord-2024.html",
    },
    "ch-mont-de-marsan-secteur-landes-est": {
        "name": "CH de Mont-de-Marsan",
        "title": "Secteur Landes Est",
        "edition": "mai 2024 (capture)",
        "url": "https://www.ch-mt-marsan.fr/psychiatrie-adulte/secteur-landes-est-462.html",
        "archive": "https://web.archive.org/web/20240523120732id_/https://www.ch-mt-marsan.fr/psychiatrie-adulte/secteur-landes-est-462.html",
        "pinned": "archive",
        "sha256": "2fb4ede1986c363ff23ee5878751bc7f00b746406f3ee5e1bdefb83593268831",
        "file": "ch-mont-de-marsan-secteur-landes-est-2024.html",
    },
    "ch-mont-de-marsan-cmp-infanto-juvenile": {
        "name": "CH de Mont-de-Marsan",
        "title": "CMP infanto-juvénile",
        "edition": "mai 2024 (capture)",
        "url": "https://www.ch-mt-marsan.fr/annuaire-des-structures/annuaire-des-structures-401/cmp-infanto-juvenile-60.html?cHash=d1247dfe3d9addec0e0113f4ed761b3a",
        "archive": "https://web.archive.org/web/20240518070145id_/https://www.ch-mt-marsan.fr/annuaire-des-structures/annuaire-des-structures-401/cmp-infanto-juvenile-60.html?cHash=d1247dfe3d9addec0e0113f4ed761b3a",
        "pinned": "archive",
        "sha256": "0672ff92c3816bb468f7982e03f109ed7f7ea71ee59d498493e69a8dbfe75219",
        "file": "ch-mont-de-marsan-cmp-infanto-juvenile-2024.html",
        "keep_finess": True,
    },
    "ch-mont-de-marsan-cmp-enfants-parentis": {
        "name": "CH de Mont-de-Marsan",
        "title": "CMP/CATTP Enfants Parentis en Born",
        "edition": "mai 2024 (capture)",
        "url": "https://www.ch-mt-marsan.fr/annuaire-des-structures/annuaire-des-structures-401/cmpcattp-enfants-parentis-en-born-27.html?cHash=de6e6cba6db42479b6c1b5f31122782a",
        "archive": "https://web.archive.org/web/20240518072702id_/https://www.ch-mt-marsan.fr/annuaire-des-structures/annuaire-des-structures-401/cmpcattp-enfants-parentis-en-born-27.html?cHash=de6e6cba6db42479b6c1b5f31122782a",
        "pinned": "archive",
        "sha256": "e7e03811167d95e81c84dbf8efdb9da56f5230f88f0d75dd7ee49994cc10dc5b",
        "file": "ch-mont-de-marsan-cmp-enfants-parentis-2024.html",
        "keep_finess": True,
    },
    "ch-dax-centre-sante-mentale": {
        "name": "CH de Dax",
        "title": "Centre de Santé Mentale",
        "edition": "juin 2026",
        "url": "https://www.ch-dax.fr/l-offre-de-soins/les-services-de-l-hopital/centre-de-sante-mentale",
        "archive": "https://web.archive.org/web/20260618141240id_/https://www.ch-dax.fr/l-offre-de-soins/les-services-de-l-hopital/centre-de-sante-mentale",
        "pinned": "archive",
        "sha256": "194191b18a8a67427748c72a262ad90230622e967469b6ade99cab6696acdfd8",
        "file": "ch-dax-centre-sante-mentale-2026.html",
    },
    "ch-dax-cmp-adultes-tyrosse": {
        "name": "CH de Dax",
        "title": "CMP Adultes - Tyrosse",
        "edition": "juin 2026",
        "url": "https://www.ch-dax.fr/l-offre-de-soins/les-consultations/cmp-adultes-tyrosse",
        "archive": "https://web.archive.org/web/20260618140837id_/https://www.ch-dax.fr/l-offre-de-soins/les-consultations/cmp-adultes-tyrosse",
        "pinned": "archive",
        "sha256": "2910af22874c0a5f431dd3da9ed1cb779a9b63fa1acd3386a01d1891df24f8c1",
        "file": "ch-dax-cmp-adultes-tyrosse-2026.html",
    },
    "ch-dax-cmpea-tyrosse": {
        "name": "CH de Dax",
        "title": "Centre Médico Psychologique Enfants et Adolescents (CMPEA) - Tyrosse",
        "edition": "juillet 2026",
        "url": "https://www.ch-dax.fr/l-offre-de-soins/les-services-de-l-hopital/centre-medico-psychologique-enfants-et-adolescents-cmpea-tyrosse",
        "archive": "https://web.archive.org/web/20260715225706id_/https://www.ch-dax.fr/l-offre-de-soins/les-services-de-l-hopital/centre-medico-psychologique-enfants-et-adolescents-cmpea-tyrosse",
        "pinned": "archive",
        "sha256": "6791aab0bdafb9cc9302b69294acd0d2e5a737ad21b7bd4363cb09bc555751ac",
        "file": "ch-dax-cmpea-tyrosse-2026.html",
        "keep_finess": True,
    },
    # Gard, CH Le Mas Careiron (30G05-30G07) et psychiatrie de l'enfant (30I03). Le site du Mas
    # Careiron n'a pas de capture : CMP d'Uzès, Beaucaire, Remoulins, Bagnols et Ganges depuis le
    # guide UNAFAM 2018 (sans codes, secteur de la commune), Anduze et Le Vigan depuis Santé.fr.
    # Enfants : CMPEA Unité Sud du CHU de Nîmes (Vauvert, Saint-Gilles) et Le Bosquet (Cigalières).
    # FINESS est gardé à côté. Guide PDF et web pages.
    "unafam-gard-guide": {
        "name": "Guide des services de soins et d'aides à la vie sociale du Gard, UNAFAM, édition 2018",
        "title": "UNAFAM Gard, guide 2018",
        "edition": "2018",
        "url": "https://www.unafam.org/sites/default/files/fichiers-joints/09-2019/Guide%20du%20Gard%202018.pdf",
        "archive": "https://web.archive.org/web/20240715172717id_/https://www.unafam.org/sites/default/files/fichiers-joints/09-2019/Guide%20du%20Gard%202018.pdf",
        "pinned": "archive",
        "sha256": "a1fdb2375e54a5fc55c317726ba09015515ce3d6928944cce7266bcb12d1afdf",
        "file": "unafam-gard-guide-2018.pdf",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-anduze-30g07": {
        "name": "Santé.fr",
        "title": "CMP adulte - Anduze - 30G07 (CH Le Mas Careiron)",
        "edition": "septembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/anduze/ch-le-mas-careiron-psychiatrie-adulte-cmp-anduze/cmp-adulte-anduze-30g07",
        "archive": "https://web.archive.org/web/20260906050829id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/anduze/ch-le-mas-careiron-psychiatrie-adulte-cmp-anduze/cmp-adulte-anduze-30g07",
        "pinned": "archive",
        "sha256": "633f43a5e29c945c2556bae0fa4260b3d05e6ccb5ef4e6614f903a98745788a3",
        "file": "sante-fr-cmp-adulte-anduze-30g07-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-le-vigan": {
        "name": "Santé.fr",
        "title": "CMP adulte - Le Vigan (CH Le Mas Careiron)",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/le-vigan/ch-le-mas-careiron-psychiatrie-adulte-cmp-le-vigan",
        "archive": "https://web.archive.org/web/20260717212508id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/le-vigan/ch-le-mas-careiron-psychiatrie-adulte-cmp-le-vigan",
        "pinned": "archive",
        "sha256": "036e9455d1f7cb269139b7b79ba97b983298515d34e0b2af146f80c50cb754ab",
        "file": "sante-fr-cmp-adulte-le-vigan-2026.html",
        "keep_finess": True,
    },
    "chu-nimes-psychiatrie-enfant": {
        "name": "CHU de Nîmes",
        "title": "Psychiatrie de l'enfant et de l'adolescent",
        "edition": "mars 2026",
        "url": "https://www.chu-nimes.fr/poles/pole-psychiatrie/psychiatrie-lenfant-ladolescent",
        "archive": "https://web.archive.org/web/20260306234257id_/https://www.chu-nimes.fr/poles/pole-psychiatrie/psychiatrie-lenfant-ladolescent",
        "pinned": "archive",
        "sha256": "db90abe3d9f4f8dd63247a02650fac924e2bba5455102b0b7064a894cb0e1c58",
        "file": "chu-nimes-psychiatrie-enfant-2026.html",
        "keep_finess": True,
    },
    "cigalieres-cmpea-le-bosquet": {
        "name": "Association Cigalières",
        "title": "C.M.P.E.A. Le Bosquet",
        "edition": "avril 2025",
        "url": "https://www.cigalieres.fr/etablissement/c-m-p-e-a-le-bosquet/",
        "archive": "https://web.archive.org/web/20250420090915id_/https://www.cigalieres.fr/etablissement/c-m-p-e-a-le-bosquet/",
        "pinned": "archive",
        "sha256": "cfdfb8fd47f74dd72962e3ee7d36648c2537ec3c89eda4795a73a678cc43facd",
        "file": "cigalieres-cmpea-le-bosquet-2025.html",
        "keep_finess": True,
    },
    # Maine-et-Loire. Annuaire des acteurs ressources ARS 2023 : seule source du CMP Buttes de Pigeon (ancien secteur
    # Loire E du CESAME = communes du 49G04, sans autre CMP) et des téléphones des CSMP enfants du
    # CH de Cholet (49I03). Ni adresse ni code national : commune seule, FINESS gardé. PDF.
    "ars-pdl-annuaire-acteurs-49": {
        "name": "« Agir ensemble contre le suicide en Pays de la Loire », annuaire des acteurs ressources du Maine-et-Loire, ARS Pays de la Loire, 2023",
        "title": "ARS Pays de la Loire, annuaire des acteurs ressources, Maine-et-Loire",
        "edition": "2023",
        "url": "https://www.pays-de-la-loire.ars.sante.fr/media/13730/download",
        "archive": "https://web.archive.org/web/20230711111938id_/https://www.pays-de-la-loire.ars.sante.fr/media/13730/download",
        "pinned": "archive",
        "sha256": "9006bafd9d2fa58b71c3b93057e8a998bcb4b29a3cf4debd0d5736bd72e61e0c",
        "file": "ars-pdl-annuaire-acteurs-49-2023.pdf",
        "keep_finess": True,
    },
    # Allier. CMP adultes du CH Moulins-Yzeure (03G02 : fiche Santé.fr codée, pages du CH sans code,
    # secteur de la commune) et du CH de Vichy (03G03 Vichy-Ouest, 03G04 Vichy-Est : code déduit des
    # antennes). FINESS gardé à côté. Web pages.
    "sante-fr-cmp-adultes-moulins-03g02": {
        "name": "Santé.fr",
        "title": "CMP adultes Moulins (secteur 03G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/moulins/cmp-adultes-moulins/cmp-adultes-moulins-secteur-03g02",
        "archive": "https://web.archive.org/web/20261220104955id_/https://www.sante.fr/centre-medico-psychologique-cmp/moulins/cmp-adultes-moulins/cmp-adultes-moulins-secteur-03g02",
        "pinned": "archive",
        "sha256": "fb495a7a10a800681c519282b7abfbb9abb56980f2cb0fc30d4a54d43f411993",
        "file": "sante-fr-cmp-adultes-moulins-03g02-2026.html",
        "keep_finess": True,
    },
    "ch-moulins-yzeure-cmp-adulte-moulins": {
        "name": "CH Moulins-Yzeure",
        "title": "CMP Adulte, Moulins",
        "edition": "septembre 2025",
        "url": "https://www.ch-moulins-yzeure.fr/specialite/cmp-adulte-moulins/",
        "archive": "https://web.archive.org/web/20250908003019id_/https://www.ch-moulins-yzeure.fr/specialite/cmp-adulte-moulins/",
        "pinned": "archive",
        "sha256": "4b4e6edbb61d19238cf0d7167a023e646280ac860f0fadae95d81641b0040704",
        "file": "ch-moulins-yzeure-cmp-adulte-moulins-2025.html",
        "keep_finess": True,
    },
    "ch-moulins-yzeure-cmp-adulte-bourbon": {
        "name": "CH Moulins-Yzeure",
        "title": "CMP adulte, Bourbon-L'Archambault",
        "edition": "juillet 2026",
        "url": "https://www.ch-moulins-yzeure.fr/specialite/cmp-adulte-bourbon-larchambault/",
        "archive": "https://web.archive.org/web/20260722172446id_/https://www.ch-moulins-yzeure.fr/specialite/cmp-adulte-bourbon-larchambault/",
        "pinned": "archive",
        "sha256": "22fcf158301b250fd454dad3018b6d1d95e3e19bb1bce5f1e5e6f3a13c06390b",
        "file": "ch-moulins-yzeure-cmp-adulte-bourbon-2026.html",
        "keep_finess": True,
    },
    "ch-moulins-yzeure-cmp-adulte-saint-pourcain": {
        "name": "CH Moulins-Yzeure",
        "title": "CMP Adulte, Saint-Pourçain-sur-Sioule",
        "edition": "août 2026",
        "url": "https://www.ch-moulins-yzeure.fr/specialite/cmp-adulte-saint-pourcain-sur-sioule/",
        "archive": "https://web.archive.org/web/20260818050816id_/https://www.ch-moulins-yzeure.fr/specialite/cmp-adulte-saint-pourcain-sur-sioule/",
        "pinned": "archive",
        "sha256": "8e925e34edb671796ac34b809e3cf52c4eb3377a19789931bf882cce2fb355d5",
        "file": "ch-moulins-yzeure-cmp-adulte-saint-pourcain-2026.html",
        "keep_finess": True,
    },
    "ch-vichy-cmp-vichy-ouest": {
        "name": "CH de Vichy",
        "title": "Centre médico-psychologique (CMP) psychiatrie Vichy Ouest",
        "edition": "octobre 2025",
        "url": "https://www.ch-vichy.fr/mdepartment/centre-medico-psychologique-cmp-psychiatrie-vichy-ouest/",
        "archive": "https://web.archive.org/web/20251003031049id_/https://www.ch-vichy.fr/mdepartment/centre-medico-psychologique-cmp-psychiatrie-vichy-ouest/",
        "pinned": "archive",
        "sha256": "1425e38bb78e519580f692ab9ba7d547bcab1ff9bab455708ada1c1ce7fc1e66",
        "file": "ch-vichy-cmp-vichy-ouest-2025.html",
        "keep_finess": True,
    },
    "ch-vichy-cmp-vichy-est": {
        "name": "CH de Vichy",
        "title": "Centre médico-psychologique (CMP) psychiatrie Vichy Est",
        "edition": "octobre 2025",
        "url": "https://www.ch-vichy.fr/mdepartment/centre-medico-psychologique-cmp-psychiatrie-vichy-est/",
        "archive": "https://web.archive.org/web/20251003043414id_/https://www.ch-vichy.fr/mdepartment/centre-medico-psychologique-cmp-psychiatrie-vichy-est/",
        "pinned": "archive",
        "sha256": "9e2af6be363ccaf16a1a42c6773bdf33d371cc78f3e4d404e0640497b7c8536b",
        "file": "ch-vichy-cmp-vichy-est-2025.html",
        "keep_finess": True,
    },
    # Hautes-Pyrénées. CMP des Hôpitaux de Lannemezan : fiche Santé.fr codée 65G01, pages des pôles
    # adultes A1, A2, A3 et de pédopsychiatrie sans code (secteur de la commune, carte ANAP).
    # FINESS gardé à côté. Web pages.
    "sante-fr-cmp-adultes-camille-claudel-tarbes-65g01": {
        "name": "Santé.fr",
        "title": "CMP adultes Camille Claudel, Tarbes (secteur 65G01)",
        "edition": "février 2024",
        "url": "https://www.sante.fr/centre-postcure-pour-malades-mentaux/tarbes/hopitaux-de-lannemezan-psychiatrie-adulte-ctre-post-cure-camille-claudel-tarbes/cmp-adultes-camille-claudel-tarbes-65g01",
        "archive": "https://web.archive.org/web/20240201181230id_/https://www.sante.fr/centre-postcure-pour-malades-mentaux/tarbes/hopitaux-de-lannemezan-psychiatrie-adulte-ctre-post-cure-camille-claudel-tarbes/cmp-adultes-camille-claudel-tarbes-65g01",
        "pinned": "archive",
        "sha256": "a47f7c931855286b6029f587063838351a6fd65390655bdffe9c336134127fac",
        "file": "sante-fr-cmp-adultes-camille-claudel-tarbes-65g01-2024.html",
        "keep_finess": True,
    },
    "ch-lannemezan-ppa1-tarbes-nord-bagneres-cmp": {
        "name": "Hôpitaux de Lannemezan",
        "title": "PPA1 Tarbes Nord Bagnères : centres médico-psychologiques",
        "edition": "août 2026",
        "url": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-psychiatrie-adulte-a1/ppa1-tarbes-nord-bagneres-centres-medico-psychologiques/",
        "archive": "https://web.archive.org/web/20260819174316id_/https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-psychiatrie-adulte-a1/ppa1-tarbes-nord-bagneres-centres-medico-psychologiques/",
        "pinned": "archive",
        "sha256": "cc1e5529048ecfaaf5a537081f311f0fe603d1a9fac92b714e90cd652a69a5bf",
        "file": "ch-lannemezan-ppa1-tarbes-nord-bagneres-cmp-2026.html",
        "keep_finess": True,
    },
    "ch-lannemezan-ppa2-tarbes-sud-lourdes-cmp": {
        "name": "Hôpitaux de Lannemezan",
        "title": "PPA2 Tarbes Sud Lourdes : centres médico-psychologiques",
        "edition": "août 2026",
        "url": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-psychiatrie-adulte-a2/ppa2-tarbes-sud-lourdes-centres-medico-psychologiques/",
        "archive": "https://web.archive.org/web/20260819184622id_/https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-psychiatrie-adulte-a2/ppa2-tarbes-sud-lourdes-centres-medico-psychologiques/",
        "pinned": "archive",
        "sha256": "cfe5312981551bdfbcfc496eed07994cfe2d51cea5a7b948d3bd653836da8d36",
        "file": "ch-lannemezan-ppa2-tarbes-sud-lourdes-cmp-2026.html",
        "keep_finess": True,
    },
    "ch-lannemezan-ppa3-lannemezan-saint-gaudens-cmp": {
        "name": "Hôpitaux de Lannemezan",
        "title": "PPA3 Lannemezan Saint-Gaudens : centres médico-psychologiques",
        "edition": "août 2026",
        "url": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-psychiatrie-adulte-a3/ppa3-lannemezan-saint-gaudens-centres-medico-psychologiques/",
        "archive": "https://web.archive.org/web/20260819170706id_/https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-psychiatrie-adulte-a3/ppa3-lannemezan-saint-gaudens-centres-medico-psychologiques/",
        "pinned": "archive",
        "sha256": "22f267b34539f8b9bd20a51dfa436340fbf9379e3dc52912fa7a016b8a84818b",
        "file": "ch-lannemezan-ppa3-lannemezan-saint-gaudens-cmp-2026.html",
        "keep_finess": True,
    },
    "ch-lannemezan-pedopsychiatrie-unites-exterieures": {
        "name": "Hôpitaux de Lannemezan",
        "title": "Pédopsychiatrie : unités de soins extérieures au site de Lannemezan",
        "edition": "août 2026",
        "url": "https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-de-pedopsychiatrie/pedopsychiatrie-unites-de-soins-exterieures-au-site-de-lannemezan/",
        "archive": "https://web.archive.org/web/20260819170037id_/https://www.ch-lannemezan.fr/offre-de-soins/sante-mentale/pole-de-pedopsychiatrie/pedopsychiatrie-unites-de-soins-exterieures-au-site-de-lannemezan/",
        "pinned": "archive",
        "sha256": "139f9722ff8d4d5c033d58b4881e2c99312c72298375a069ca53fe568b452407",
        "file": "ch-lannemezan-pedopsychiatrie-unites-exterieures-2026.html",
        "keep_finess": True,
    },
    # Loir-et-Cher. Fiche Santé.fr du CMP adultes de Blois et pages du CH Romorantin-Lanthenay
    # (CMP adulte et adolescent), sans code : secteur de la commune (carte ANAP). FINESS gardé à côté. Web pages.
    "sante-fr-cmp-adultes-blois": {
        "name": "Santé.fr",
        "title": "Cmp adultes blois",
        "edition": "juillet 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/blois/cmp-adultes-blois",
        "archive": "https://web.archive.org/web/20260706140617id_/https://www.sante.fr/centre-medico-psychologique-cmp/blois/cmp-adultes-blois",
        "pinned": "archive",
        "sha256": "87f709a6244a963fab867295ee218a896ed8c671f68450f99479512edf577e2e",
        "file": "sante-fr-cmp-adultes-blois-2026.html",
        "keep_finess": True,
    },
    "ch-romorantin-cmp-adulte": {
        "name": "CH Romorantin-Lanthenay",
        "title": "Le centre médico-psychologique adulte",
        "edition": "juillet 2024",
        "url": "https://www.ch-romorantin.fr/offre-de-soins/pole-sante-mentale/sante-mentale-adulte/le-centre-medico-psychologique-adulte/",
        "archive": "https://web.archive.org/web/20240714133918id_/https://www.ch-romorantin.fr/offre-de-soins/pole-sante-mentale/sante-mentale-adulte/le-centre-medico-psychologique-adulte/",
        "pinned": "archive",
        "sha256": "e8e94dbe318072ca9cffcaecc0e0dca0a48b6f304d242d80e0c2ad3f3c7804c0",
        "file": "ch-romorantin-cmp-adulte-2024.html",
        "keep_finess": True,
    },
    "ch-romorantin-cmp-adolescent": {
        "name": "CH Romorantin-Lanthenay",
        "title": "Le Centre Médico-psychologique Adolescent 13-18 ans",
        "edition": "juillet 2024",
        "url": "https://www.ch-romorantin.fr/offre-de-soins/pole-sante-mentale/sante-mentale-enfant-adolescent/le-centre-medico-psychologique-adolescent-13-18-ans/",
        "archive": "https://web.archive.org/web/20240714145349id_/https://www.ch-romorantin.fr/offre-de-soins/pole-sante-mentale/sante-mentale-enfant-adolescent/le-centre-medico-psychologique-adolescent-13-18-ans/",
        "pinned": "archive",
        "sha256": "b64436cf3dcaf7a7d933e3f2f07ff9dbfc0017211db02b8eada2ae8f58c90566",
        "file": "ch-romorantin-cmp-adolescent-2024.html",
        "keep_finess": True,
    },
    # Corse. Listes des lieux de soins adultes et jeunes de l'UNAFAM Corse (octobre 2022) et fiches
    # Santé.fr d'Ajaccio, sans code sauf Toga (G01) : secteur de la commune (carte ANAP), nord et sud
    # d'Ajaccio d'après le CH de Castelluccio. FINESS gardé à côté. Web pages.
    "unafam-corse-lieux-de-soins-adultes": {
        "name": "UNAFAM Corse",
        "title": "Liste des lieux de soins adultes en Corse",
        "edition": "octobre 2022",
        "url": "https://www.unafam.org/corse/liste-des-lieux-de-soins-adultes-en-corse",
        "archive": "https://web.archive.org/web/20260720214434id_/https://www.unafam.org/corse/liste-des-lieux-de-soins-adultes-en-corse",
        "pinned": "archive",
        "sha256": "424b15a9456ac46a7d2be063c333f0fd1dd82b56044a06d47629908fa9fbc8d7",
        "file": "unafam-corse-lieux-de-soins-adultes-2022.html",
        "keep_finess": True,
    },
    "unafam-corse-lieux-de-soins-jeunes": {
        "name": "UNAFAM Corse",
        "title": "Liste des lieux de soins jeunes",
        "edition": "octobre 2022",
        "url": "https://www.unafam.org/corse/liste-des-lieux-de-soins-jeunes",
        "archive": "https://web.archive.org/web/20260307174628id_/https://www.unafam.org/corse/liste-des-lieux-de-soins-jeunes",
        "pinned": "archive",
        "sha256": "7d1bae5e62130065ac8930ba743285a87d1147a5f3df194ede1d85d04e5a2e5d",
        "file": "unafam-corse-lieux-de-soins-jeunes-2022.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-nord-adultes-ajaccio": {
        "name": "Santé.fr",
        "title": "Cmp nord adultes, Ajaccio",
        "edition": "avril 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/ajaccio/cmp-nord-adultes/cmp-nord-adultes",
        "archive": "https://web.archive.org/web/20260412051207id_/https://www.sante.fr/centre-medico-psychologique-cmp/ajaccio/cmp-nord-adultes/cmp-nord-adultes",
        "pinned": "archive",
        "sha256": "cc5e55a26c7519d6a6f3b4f6e1ef3b313af455bf3c68057cd92a83b8a6514853",
        "file": "sante-fr-cmp-nord-adultes-ajaccio-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-rundinella-ajaccio": {
        "name": "Santé.fr",
        "title": "Cmp enfants Rundinella, Ajaccio",
        "edition": "avril 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/ajaccio/cmp-enfants-rundinella/cmp-enfants-rundinella",
        "archive": "https://web.archive.org/web/20260412070920id_/https://www.sante.fr/centre-medico-psychologique-cmp/ajaccio/cmp-enfants-rundinella/cmp-enfants-rundinella",
        "pinned": "archive",
        "sha256": "8b84954ea7cac478ad3297958fc4ddbf4ba7ad0fccacb374641810c47c89b1af",
        "file": "sante-fr-cmp-enfants-rundinella-ajaccio-2026.html",
        "keep_finess": True,
    },
    # Lot, Ariège, Tarn-et-Garonne. Pages des CMP de l'Institut Camille Miret (46G02, 46I01), du GHT
    # de l'Ariège (09I01) et du CH de Montauban (82I01), sans code : secteur de la commune (carte ANAP).
    # FINESS gardé à côté. Web pages.
    "institut-camille-miret-cmp": {
        "name": "Institut Camille Miret",
        "title": "Centres médico-psychologiques (CMP)",
        "edition": "juillet 2026",
        "url": "https://www.institut-camille-miret.fr/centres-medico-psychologiques-cmp/",
        "archive": "https://web.archive.org/web/20260712183558id_/https://www.institut-camille-miret.fr/centres-medico-psychologiques-cmp/",
        "pinned": "archive",
        "sha256": "53a30db05e142a7ac6de32bd0c6e1143f0dc433a86e73dd84333f1873b54ef8f",
        "file": "institut-camille-miret-cmp-2026.html",
        "keep_finess": True,
    },
    "institut-camille-miret-psychiatrie-enfant": {
        "name": "Institut Camille Miret",
        "title": "Psychiatrie enfant",
        "edition": "juillet 2026",
        "url": "https://www.institut-camille-miret.fr/offre-de-soins/psychiatrie/psychiatrie-enfant/",
        "archive": "https://web.archive.org/web/20260711044307id_/https://www.institut-camille-miret.fr/offre-de-soins/psychiatrie/psychiatrie-enfant/",
        "pinned": "archive",
        "sha256": "03987c3eed9f0729b440481e17b105cb7e8f164d676ce0830bec1c66593d228b",
        "file": "institut-camille-miret-psychiatrie-enfant-2026.html",
        "keep_finess": True,
    },
    "ght09-cmp-enfants-saint-girons": {
        "name": "GHT de l'Ariège",
        "title": "CMP enfants Saint-Girons, CATTP Lorry (CHAC)",
        "edition": "juillet 2026",
        "url": "https://www.ght09.fr/cmp-enfants-saint-girons-cattp-lorry-chac/",
        "archive": "https://web.archive.org/web/20260718180122id_/https://www.ght09.fr/cmp-enfants-saint-girons-cattp-lorry-chac/",
        "pinned": "archive",
        "sha256": "b468718c1a75c435a2faed06a60bda67fb3279e1d6141bd73a54941af68b580e",
        "file": "ght09-cmp-enfants-saint-girons-2026.html",
        "keep_finess": True,
    },
    "ch-montauban-pedopsychiatrie-cmp": {
        "name": "CH de Montauban",
        "title": "Psychiatrie enfant adolescent : centres médico-psychologiques",
        "edition": "avril 2026",
        "url": "https://www.ch-montauban.fr/pole/pole-psychiatrie-adulte/psychiatrie-enfant-adolescent/page/centres-medicaux-psychologiques/",
        "archive": "https://web.archive.org/web/20260415132240id_/https://www.ch-montauban.fr/pole/pole-psychiatrie-adulte/psychiatrie-enfant-adolescent/page/centres-medicaux-psychologiques/",
        "pinned": "archive",
        "sha256": "ff7e54a269caff09ef53f7c09084d4e9824645528225c5650e5f8ad1b78085b0",
        "file": "ch-montauban-pedopsychiatrie-cmp-2026.html",
        "keep_finess": True,
    },
    # Corrèze, Indre. Pages du département de la Corrèze (CMP Tulle), du CH de Brive, de la MDPH de
    # l'Indre (CMP pivot de Châteauroux) et du service de psychiatrie infanto-juvénile du CH
    # Châteauroux-Le Blanc, sans code : secteur de la commune (carte ANAP). FINESS gardé à côté. Web pages.
    "correze-fr-cmp-tulle": {
        "name": "Département de la Corrèze",
        "title": "CMP (Centre médico psychologique) Tulle",
        "edition": "avril 2025",
        "url": "https://www.correze.fr/cmp-centre-medico-psychologique-tulle",
        "archive": "https://web.archive.org/web/20250421183233id_/https://www.correze.fr/cmp-centre-medico-psychologique-tulle",
        "pinned": "archive",
        "sha256": "9b1d523c21db65ef687f56c93e5225b9c3d569938fdbf768cb260b4faac7e1cb",
        "file": "correze-fr-cmp-tulle-2025.html",
        "keep_finess": True,
    },
    "ch-brive-cmp-adultes": {
        "name": "CH de Brive",
        "title": "Centre médico-psychologique (CMP)",
        "edition": "mai 2026",
        "url": "https://ch-brive.fr/service/centre-medico-psychologique-cmp/",
        "archive": "https://web.archive.org/web/20260512215811id_/https://ch-brive.fr/service/centre-medico-psychologique-cmp/",
        "pinned": "archive",
        "sha256": "8b055df2d9889e7bd4ba67cb50cfc84cf977e7fc85cc77d78b936eb01f1f00b8",
        "file": "ch-brive-cmp-adultes-2026.html",
        "keep_finess": True,
    },
    "mdph36-cmp-departemental-pivot-chateauroux": {
        "name": "MDPH de l'Indre",
        "title": "Centre médico-psychologique départemental pivot de Châteauroux (CMPDP)",
        "edition": "septembre 2025",
        "url": "https://www.mdph36.fr/partenaire/centre-medico-psychologique-departemental-pivot-de-chateauroux-cmpdp/",
        "archive": "https://web.archive.org/web/20250914142224id_/https://www.mdph36.fr/partenaire/centre-medico-psychologique-departemental-pivot-de-chateauroux-cmpdp/",
        "pinned": "archive",
        "sha256": "aca797c6070ef07b405f5457000161c7725cc75512e7bbb116711d18d7edb4a2",
        "file": "mdph36-cmp-departemental-pivot-chateauroux-2025.html",
        "keep_finess": True,
    },
    "ch-chateauroux-le-blanc-psychiatrie-infanto-juvenile": {
        "name": "CH Châteauroux-Le Blanc",
        "title": "Psychiatrie infanto-juvénile (S.P.I.J)",
        "edition": "juin 2025",
        "url": "https://www.ch-chateauroux-leblanc.fr/offresoinsch/16/psychiatrie-infanto-juvenile-s-p-i-j-",
        "archive": "https://web.archive.org/web/20250621105328id_/https://www.ch-chateauroux-leblanc.fr/offresoinsch/16/psychiatrie-infanto-juvenile-s-p-i-j-",
        "pinned": "archive",
        "sha256": "72caabdf7b1c0d757a017606cc24ee5bbad93c277497f1d1a543528a2965a98c",
        "file": "ch-chateauroux-le-blanc-psychiatrie-infanto-juvenile-2025.html",
        "keep_finess": True,
    },
    # Cantal. Fiche Santé.fr du CMP intersectoriel d'Aurillac et pages du CH Henri Mondor
    # (CMP adultes intersecteur, psychiatrie de l'enfant), sans code : secteur de la commune
    # (carte ANAP). FINESS gardé à côté. Web pages.
    "sante-fr-cmp-intersectoriel-aurillac": {
        "name": "Santé.fr",
        "title": "CMP intersectoriel Aurillac (15Z01)",
        "edition": "avril 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/aurillac/ch-henri-mondor/cmp-intersectoriel-aurillac-15z01",
        "archive": "https://web.archive.org/web/20260421200949id_/https://www.sante.fr/centre-hospitalier-ch/aurillac/ch-henri-mondor/cmp-intersectoriel-aurillac-15z01",
        "pinned": "archive",
        "sha256": "b128fa468f70f3b0f0cb59d30f9d13d2d62bacf57044e1bb9c4cdcfa5e9bfa14",
        "file": "sante-fr-cmp-intersectoriel-aurillac-2026.html",
        "keep_finess": True,
    },
    "ch-aurillac-cmp-intersecteur": {
        "name": "CH Henri Mondor d'Aurillac",
        "title": "Centres médico-psychologiques (CMPs) intersecteur",
        "edition": "août 2026",
        "url": "https://www.ch-aurillac.fr/service/centres-medico-psychologiques-cmps-intersecteur/",
        "archive": "https://web.archive.org/web/20260809230250id_/https://www.ch-aurillac.fr/service/centres-medico-psychologiques-cmps-intersecteur/",
        "pinned": "archive",
        "sha256": "d97c5b001ac1e3f370ebb1485bbcfe0cf34d254be1d485c12bdfa930d935a9c2",
        "file": "ch-aurillac-cmp-intersecteur-2026.html",
        "keep_finess": True,
    },
    "ch-aurillac-psychiatrie-enfant-adolescent": {
        "name": "CH Henri Mondor d'Aurillac",
        "title": "Service de psychiatrie de l'enfant et de l'adolescent",
        "edition": "août 2026",
        "url": "https://www.ch-aurillac.fr/service/service-de-psychiatrie-de-lenfant-et-de-ladolescent/",
        "archive": "https://web.archive.org/web/20260809035022id_/https://www.ch-aurillac.fr/service/service-de-psychiatrie-de-lenfant-et-de-ladolescent/",
        "pinned": "archive",
        "sha256": "5b4a2585adc15b3b39f56bbcad7f2a46d60230a55e5f8d8160a438ae987e6fe7",
        "file": "ch-aurillac-psychiatrie-enfant-adolescent-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-moulin-vent-perpignan-66g03": {
        "name": "Fiche « CMP adultes Moulin à Vent Perpignan (CH de Thuir) » (66G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Moulin à Vent Perpignan (CH de Thuir) (66G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/perpignan/ch-thuir-psychiatrie-adulte-cmp-perpignan/cmp-adulte-moulin-vent-perpignan-66g03",
        "archive": "https://web.archive.org/web/20261221093406id_/https://www.sante.fr/centre-medico-psychologique-cmp/perpignan/ch-thuir-psychiatrie-adulte-cmp-perpignan/cmp-adulte-moulin-vent-perpignan-66g03",
        "pinned": "archive",
        "sha256": "2aed57f62d09f50c4c01cd223d4f1e785fde4dec2565a06e5e687d92aac235e4",
        "file": "sante-fr-cmp-adulte-moulin-vent-perpignan-66g03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adultes-chambery-champagne-secteur-chambery-73g01": {
        "name": "Fiche « CMP-CATTG adultes Champagne Chambéry (CHS de la Savoie) » (73G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP-CATTG adultes Champagne Chambéry (CHS de la Savoie) (73G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/chambery/cmpcattg-adultes-champagne-chambery/cmp-adultes-chambery-champagne-secteur-chambery-73g01",
        "archive": "https://web.archive.org/web/20261221093744id_/https://www.sante.fr/centre-medico-psychologique-cmp/chambery/cmpcattg-adultes-champagne-chambery/cmp-adultes-chambery-champagne-secteur-chambery-73g01",
        "pinned": "archive",
        "sha256": "9b6221ad49d0686b6f2ee5d7fb48da9ad85988117642843bb5ec7142f6ad6e7e",
        "file": "sante-fr-cmp-adultes-chambery-champagne-secteur-chambery-73g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-chassieu-69i05": {
        "name": "Fiche « CMP infanto-juvénile de Chassieu (CH Le Vinatier) » (69I05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile de Chassieu (CH Le Vinatier) (69I05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/chassieu/cmp-infanto-juvenile-chassieu/cmp-infanto-juvenile-chassieu-69i05",
        "archive": "https://web.archive.org/web/20261221093706id_/https://www.sante.fr/centre-medico-psychologique-cmp/chassieu/cmp-infanto-juvenile-chassieu/cmp-infanto-juvenile-chassieu-69i05",
        "pinned": "archive",
        "sha256": "642b274548148a5bfba13e6874199bb6135021518decc448e6eaf9a7d23c5246",
        "file": "sante-fr-cmp-infanto-juvenile-chassieu-69i05-2026.html",
        "keep_finess": True,
    },
    # Unit pages of the CH Alpes-Isère site (2026): each lists the communes its CMP
    # serves, so a sector gets the CMP(s) serving most of its communes; Grenoble,
    # split by streets, is left to FINESS. The other FINESS units of the sector
    # stay listed (keep_finess).
    "chai-pontcharra-adultes": {
        "name": "Page « CMP / CATTG adultes Pontcharra » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Pontcharra",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-pontcharra/",
        "archive": "https://web.archive.org/web/20260810105900id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-pontcharra/",
        "pinned": "archive",
        "sha256": "93e89d6a34a6a4b93d265553e1edf1c41484aa344546e7014488cd61a0b14f19",
        "file": "chai-pontcharra-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-dolto-saint-martin-d-heres": {
        "name": "Page « CMP adultes Dolto Saint-Martin-d’Hères » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP adultes Dolto Saint-Martin-d’Hères",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/8891/",
        "archive": "https://web.archive.org/web/20260719154451id_/https://ch-alpes-isere.fr/unite-de-soins/8891/",
        "pinned": "archive",
        "sha256": "b955b8467ca06f3851e065f0baff73c61944f9b917977f4d9f5a5efce292954f",
        "file": "chai-dolto-saint-martin-d-heres-2026.html",
        "keep_finess": True,
    },
    "chai-la-mure-adultes": {
        "name": "Page « CMP / CATTG adultes La Mure » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes La Mure",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-la-mure/",
        "archive": "https://web.archive.org/web/20260719154315id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-la-mure/",
        "pinned": "archive",
        "sha256": "b8ddd470e2420a141d126537d167fcb824f468652b5032b7d5b8cdf625deb6d3",
        "file": "chai-la-mure-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-vizille-adultes": {
        "name": "Page « CMP / CATTG adultes Vizille » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Vizille",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-vizille/",
        "archive": "https://web.archive.org/web/20260719160142id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-vizille/",
        "pinned": "archive",
        "sha256": "1b6f358b674c8989b8b0dd88545b1a495b3da5c271e6d8018fce23402c95ad2d",
        "file": "chai-vizille-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-vif-adultes": {
        "name": "Page « CMP / CATTG adultes Vif » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Vif",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-vif/",
        "archive": "https://web.archive.org/web/20260719154916id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-vif/",
        "pinned": "archive",
        "sha256": "2b8f8c6ed2e35ba4f35e9d7713350a5080fb08ca3e24ad9ce2a9408186ac8534",
        "file": "chai-vif-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-saint-marcellin-adultes": {
        "name": "Page « CMP / CATTG adultes Saint-Marcellin » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Saint-Marcellin",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-saint-marcellin/",
        "archive": "https://web.archive.org/web/20260810102115id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-saint-marcellin/",
        "pinned": "archive",
        "sha256": "249d5b49e7ab43293c2abdc55ad1ec4168f06fa41b54251bfa2c5c3a91d03350",
        "file": "chai-saint-marcellin-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-lemperiere-fontanil-adultes": {
        "name": "Page « CMP / CATTG adultes Thérèse Lempérière – Le Fontanil-Cournillon » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Thérèse Lempérière – Le Fontanil-Cournillon",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-therese-lemperiere-le-fontanil-cournillon/",
        "archive": "https://web.archive.org/web/20260810113924id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-therese-lemperiere-le-fontanil-cournillon/",
        "pinned": "archive",
        "sha256": "a3b797b67a073de91dfeafde797b201af93b087fb5faaec63cfa68022663f111",
        "file": "chai-lemperiere-fontanil-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-voiron-adultes": {
        "name": "Page « CMP / CATTG adultes Voiron » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Voiron",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-voiron/",
        "archive": "https://web.archive.org/web/20260810105135id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-voiron/",
        "pinned": "archive",
        "sha256": "8838403171516ba414cf2ad35bc08151ad436c1a1b303dace59fd921003db855",
        "file": "chai-voiron-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-saint-laurent-du-pont-adultes": {
        "name": "Page « CMP / CATTG adultes Saint-Laurent-du-Pont » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Saint-Laurent-du-Pont",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-saint-laurent-du-pont/",
        "archive": "https://web.archive.org/web/20260810111128id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-saint-laurent-du-pont/",
        "pinned": "archive",
        "sha256": "cce441039fc37b3bb465e943ff9593fd5beadda70bd71726d65a7cd227eaea7b",
        "file": "chai-saint-laurent-du-pont-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-la-cote-saint-andre-adultes": {
        "name": "Page « CMP / CATTG adultes La Côte Saint-André » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes La Côte Saint-André",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-la-cote-saint-andre/",
        "archive": "https://web.archive.org/web/20260810101215id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-la-cote-saint-andre/",
        "pinned": "archive",
        "sha256": "10b8f9e927bdd2b5bd8537516d97ff929f4bf9bc299e84895897c737db6bae4e",
        "file": "chai-la-cote-saint-andre-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-tullins-adultes": {
        "name": "Page « CMP / CATTG adultes Tullins » (unités de soins), CH Alpes-Isère, août 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Tullins",
        "edition": "août 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-tullins/",
        "archive": "https://web.archive.org/web/20260810101441id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-adultes-tullins/",
        "pinned": "archive",
        "sha256": "c3f871faeb8e1c959e68c8a592556e14bc1984fb54035f655ae5a4a005719cd3",
        "file": "chai-tullins-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-pontcharra": {
        "name": "Page « CMPEA Pontcharra » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Pontcharra",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-pontcharra/",
        "archive": "https://web.archive.org/web/20260719155028id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-pontcharra/",
        "pinned": "archive",
        "sha256": "7b6d3f1ecacc931d25f3c61c06da8ebb9288630e4fc344c50e4884d6e479cd1d",
        "file": "chai-cmpea-pontcharra-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-pont-de-claix": {
        "name": "Page « CMPEA Pont-de-Claix » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Pont-de-Claix",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-pont-de-claix/",
        "archive": "https://web.archive.org/web/20260719153507id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-pont-de-claix/",
        "pinned": "archive",
        "sha256": "30e1bf7c185c041fef62cbd0e013df9b8072f65ebeb2a4be8abdd8d4a2ccdbc1",
        "file": "chai-cmpea-pont-de-claix-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-tullins": {
        "name": "Page « CMPEA Tullins » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Tullins",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-tullins/",
        "archive": "https://web.archive.org/web/20260719151232id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-tullins/",
        "pinned": "archive",
        "sha256": "4583fb7ab8e723aa91a36d36c53f3b7c9ff54ffa6a4d3308435e8f4f8dde471c",
        "file": "chai-cmpea-tullins-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-rives": {
        "name": "Page « CMPEA Rives » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Rives",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-rives/",
        "archive": "https://web.archive.org/web/20260719151106id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-rives/",
        "pinned": "archive",
        "sha256": "88b013a474c4e768e4eafd33b9b0266fff9fab17260908b9d205a9a3c05fde17",
        "file": "chai-cmpea-rives-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-saint-laurent-du-pont": {
        "name": "Page « CMPEA Saint-Laurent-du-Pont » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Saint-Laurent-du-Pont",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-saint-laurent-du-pont/",
        "archive": "https://web.archive.org/web/20260719145619id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-saint-laurent-du-pont/",
        "pinned": "archive",
        "sha256": "8880b3c510f629f334212f1c37d6a83f031941c132f0cdde2e9b8dc398f039e7",
        "file": "chai-cmpea-saint-laurent-du-pont-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-site-annecy-le-vieux-74g01": {
        "name": "Fiche « CMP/CATTP adultes Annecy-le-Vieux » (74G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP/CATTP adultes Annecy-le-Vieux (74G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/annecy/cmpcattp-adultes-annecy-le-vieux/cmp-site-annecy-le-vieux-74g01",
        "archive": "https://web.archive.org/web/20261221094255id_/https://www.sante.fr/centre-medico-psychologique-cmp/annecy/cmpcattp-adultes-annecy-le-vieux/cmp-site-annecy-le-vieux-74g01",
        "pinned": "archive",
        "sha256": "d08afd336a3457563a61bfc2622cd2a6345c44536bb815e59cfc30c3ae04b45b",
        "file": "sante-fr-cmp-site-annecy-le-vieux-74g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-cantepau-81i01": {
        "name": "Fiche « CMP infanto-juvénile Cantepau Albi » (81I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile Cantepau Albi (81I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/albi/chs-pierre-jamet-psychiatrie-infanto-juvenile-cmp-cantepau-albi/cmp-infanto-juvenile-cantepau-81i01",
        "archive": "https://web.archive.org/web/20261221095109id_/https://www.sante.fr/centre-medico-psychologique-cmp/albi/chs-pierre-jamet-psychiatrie-infanto-juvenile-cmp-cantepau-albi/cmp-infanto-juvenile-cantepau-81i01",
        "pinned": "archive",
        "sha256": "95299b5d670c58c5d7409e76eb686f813bd11a9c946053c52b6ea46c86b6c352",
        "file": "sante-fr-cmp-infanto-juvenile-cantepau-81i01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) page with the sector code in its title, adding a CMP the
    # sector's other fiches lack.
    "sante-fr-cmp-lurcy-levis-03g07": {
        "name": "Fiche « CMP adultes Lurcy-Lévis » (03G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Lurcy-Lévis (03G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/lurcy-levis/cmp-adultes-lurcy-levis/cmp-lurcy-levis-03g07",
        "archive": "https://web.archive.org/web/20261221095239id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/lurcy-levis/cmp-adultes-lurcy-levis/cmp-lurcy-levis-03g07",
        "pinned": "archive",
        "sha256": "592b8816b22d017d598e2d6ddadb169bbc92039cf64f61c09a2339cc9e39c2de",
        "file": "sante-fr-cmp-lurcy-levis-03g07-2026.html",
        "keep_finess": True,
    },
    # Gironde child CMPs, hospital pages without sector code: each CMP goes to the
    # sector of the FINESS CMPEA at the same address (keep_finess).
    "ch-perrens-cmpea": {
        "name": "Page « Centres Médico-Psychologiques de l'Enfant et Adolescent (CMPEA) », site du CH Charles Perrens, mai 2025",
        "title": "CH Charles Perrens, CMPEA",
        "edition": "mai 2025",
        "url": "https://www.ch-perrens.fr/pedopsychiatrie/centres-medico-psychologiques-de-lenfant-et-adolescent-cmpea",
        "archive": "https://web.archive.org/web/20260812054916id_/https://www.ch-perrens.fr/pedopsychiatrie/centres-medico-psychologiques-de-lenfant-et-adolescent-cmpea",
        "pinned": "archive",
        "sha256": "43edea4ed3b533b151e8735c6dfdd5523e5b6844629eab06de3250d42bba4b8d",
        "file": "ch-perrens-cmpea-2026.html",
        "keep_finess": True,
    },
    "ch-cadillac-cmpea": {
        "name": "Page « Centres Médico-Psychologiques » de la petite enfance à l'adolescence, site du CH de Cadillac, 2025",
        "title": "CH de Cadillac, CMP enfants et adolescents",
        "edition": "2025",
        "url": "https://www.ch-cadillac.fr/petite-enfance-et-adolescence/cmp",
        "archive": "https://web.archive.org/web/20261219171125id_/https://www.ch-cadillac.fr/petite-enfance-et-adolescence/cmp",
        "pinned": "archive",
        "sha256": "bf1a03c2126d5ad7754be3d2ca8a6e507e79b8133d39ec8349ba5bfe5a4c2d16",
        "file": "ch-cadillac-cmpea-2026.html",
        "keep_finess": True,
    },
    # Unit pages of the CH Alpes-Isère site (2026): each lists the communes its CMP
    # serves, so a sector gets the CMP(s) serving most of its communes; Grenoble,
    # split by streets, is left to FINESS. The other FINESS units of the sector
    # stay listed (keep_finess).
    "chai-crolles-adultes": {
        "name": "Page « CMP / CATTG adultes Crolles » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Crolles",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-crolles/",
        "archive": "https://web.archive.org/web/20260719155358id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-crolles/",
        "pinned": "archive",
        "sha256": "3d1ad1fac1ebc266a7e95ad48f4374d18b3c821e956c638a30b18233e90188c4",
        "file": "chai-crolles-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-saint-eynard-adultes": {
        "name": "Page « CMP adultes Saint-Eynard – La Tronche » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP adultes Saint-Eynard – La Tronche",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-saint-eynard/",
        "archive": "https://web.archive.org/web/20260719160114id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-saint-eynard/",
        "pinned": "archive",
        "sha256": "7362d0502b967cb3fec9d37b290ab4efd63141ca8aed1f7c6ce9144574790311",
        "file": "chai-saint-eynard-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-esclangon-fontaine-adultes": {
        "name": "Page « CMP / CATTG adultes Esclangon Fontaine » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Esclangon Fontaine",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-esclangon-fontaine/",
        "archive": "https://web.archive.org/web/20260719160301id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-esclangon-fontaine/",
        "pinned": "archive",
        "sha256": "84ab453a8ba5ca67c015ed4129d2e5e8bbd389c97fcdeedb8f076cb2f3143ced",
        "file": "chai-esclangon-fontaine-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-boris-cyrulnik-adultes": {
        "name": "Page « CMP/CATTG adultes Boris Cyrulnik – Villard-de-Lans » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMP/CATTG adultes Boris Cyrulnik – Villard-de-Lans",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-boris-cyrulnik/",
        "archive": "https://web.archive.org/web/20260719151446id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-boris-cyrulnik/",
        "pinned": "archive",
        "sha256": "4e4103e34c7e411d8a7d9077faf956abfd80c7ab53a052a218d88c4f3ecce176",
        "file": "chai-boris-cyrulnik-adultes-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-meylan": {
        "name": "Page « CMPEA Meylan » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Meylan",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-meylan/",
        "archive": "https://web.archive.org/web/20260719150403id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-meylan/",
        "pinned": "archive",
        "sha256": "43e71c35d6926e6b9cc045369c468d043c8c96e5760c73d783085924ee9b4792",
        "file": "chai-cmpea-meylan-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-saint-ismier": {
        "name": "Page « CMPEA Espace Victor Saint-Ismier » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Espace Victor Saint-Ismier",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-espace-victor-saint-ismier/",
        "archive": "https://web.archive.org/web/20260719153343id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-espace-victor-saint-ismier/",
        "pinned": "archive",
        "sha256": "9ec75afb54326110f0408ba568784658af031c043617e86688806274a3c92b3a",
        "file": "chai-cmpea-saint-ismier-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-saint-martin-d-heres": {
        "name": "Page « CMPEA Saint-Martin-d’Hères » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Saint-Martin-d’Hères",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/8883/",
        "archive": "https://web.archive.org/web/20260719161708id_/https://ch-alpes-isere.fr/unite-de-soins/8883/",
        "pinned": "archive",
        "sha256": "ec72eedc3555c3dddb3b7a8f03464c3988d49fc1c51c80c06caa58d5e7b6a0ed",
        "file": "chai-cmpea-saint-martin-d-heres-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-fontaine": {
        "name": "Page « CMPEA Fontaine » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Fontaine",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-fontaine/",
        "archive": "https://web.archive.org/web/20260719152825id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-fontaine/",
        "pinned": "archive",
        "sha256": "20ffd10650c5295c64598f629ef695b0ed3e5ca3be89ef2a44926ed6a671adef",
        "file": "chai-cmpea-fontaine-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-seyssinet-pariset": {
        "name": "Page « CMPEA Seyssinet-Pariset » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Seyssinet-Pariset",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-seyssinet-pariset/",
        "archive": "https://web.archive.org/web/20260719151858id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-seyssinet-pariset/",
        "pinned": "archive",
        "sha256": "1c66a0de428297809031a3cc75d58aaa9619c5deab881c4626affd30f37fb1b2",
        "file": "chai-cmpea-seyssinet-pariset-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-villard-de-lans": {
        "name": "Page « CMPEA Boris Cyrulnik Villard-de-Lans » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Boris Cyrulnik Villard-de-Lans",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-boris-cyrulnik-villard-de-lans/",
        "archive": "https://web.archive.org/web/20260719151259id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-boris-cyrulnik-villard-de-lans/",
        "pinned": "archive",
        "sha256": "285c2dfcdc57e692f41686a632c4cacdd336aa83fa9c809ab68f2040783321bd",
        "file": "chai-cmpea-villard-de-lans-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-echirolles": {
        "name": "Page « CMPEA Échirolles » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Échirolles",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/8870/",
        "archive": "https://web.archive.org/web/20260719152936id_/https://ch-alpes-isere.fr/unite-de-soins/8870/",
        "pinned": "archive",
        "sha256": "aeadd7ccd5f1983cba9525e5c9ce30c672aa5b29408629e2698a98311866e5c9",
        "file": "chai-cmpea-echirolles-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-vizille": {
        "name": "Page « CMPEA Vizille » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Vizille",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-vizille/",
        "archive": "https://web.archive.org/web/20260719150145id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-vizille/",
        "pinned": "archive",
        "sha256": "26d7d9ef7d17c0a3c41187edd4761849af1f44f978377b14baccf8c610df9f12",
        "file": "chai-cmpea-vizille-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-la-mure": {
        "name": "Page « CMPEA La Mure » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA La Mure",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-la-mure/",
        "archive": "https://web.archive.org/web/20260719150712id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-la-mure/",
        "pinned": "archive",
        "sha256": "894da823983673d820b8d1eb5ca52a245b07806d260f7247f1c2a101ccfc55f9",
        "file": "chai-cmpea-la-mure-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-bourg-d-oisans": {
        "name": "Page « CMPEA Le Bourg-d’Oisans » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Le Bourg-d’Oisans",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-bourg-doisans/",
        "archive": "https://web.archive.org/web/20260719151834id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-bourg-doisans/",
        "pinned": "archive",
        "sha256": "578e54e1251572a3e064894d506c1bcdeb56980aa2f87fa5a2a5bf487047824e",
        "file": "chai-cmpea-bourg-d-oisans-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-saint-marcellin": {
        "name": "Page « CMPEA Saint-Marcellin » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Saint-Marcellin",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-saint-marcellin/",
        "archive": "https://web.archive.org/web/20260719160920id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-saint-marcellin/",
        "pinned": "archive",
        "sha256": "61906e7ca3aa7ea27483ad56a19c2ea3955f3dd2ccecf1841906fb2efdbd2950",
        "file": "chai-cmpea-saint-marcellin-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-la-cote-saint-andre": {
        "name": "Page « CMPEA La Côte-Saint-André » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA La Côte-Saint-André",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/8874/",
        "archive": "https://web.archive.org/web/20260719160353id_/https://ch-alpes-isere.fr/unite-de-soins/8874/",
        "pinned": "archive",
        "sha256": "4674e26a1d9321f5b54e51e3c6351a490f58156dbf9c72af208909d4f09bfdb4",
        "file": "chai-cmpea-la-cote-saint-andre-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-saint-egreve": {
        "name": "Page « CMPEA Saint-Égrève » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Saint-Égrève",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/8880/",
        "archive": "https://web.archive.org/web/20260719151205id_/https://ch-alpes-isere.fr/unite-de-soins/8880/",
        "pinned": "archive",
        "sha256": "a15a250f03e5bbc6cc61be6f960bf2dbbdde1400928d461b4a315b2038a899a9",
        "file": "chai-cmpea-saint-egreve-2026.html",
        "keep_finess": True,
    },
    "chai-cmpea-voiron": {
        "name": "Page « CMPEA Voiron » (unités de soins), CH Alpes-Isère, juillet 2026",
        "title": "CH Alpes-Isère, CMPEA Voiron",
        "edition": "juillet 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmpea-voiron/",
        "archive": "https://web.archive.org/web/20260719150438id_/https://ch-alpes-isere.fr/unite-de-soins/cmpea-voiron/",
        "pinned": "archive",
        "sha256": "8055f7d931578f4a73ada4f641c9661413f5a922713282d5f96e0f3fe0e8fb32",
        "file": "chai-cmpea-voiron-2026.html",
        "keep_finess": True,
    },
    "chai-bourg-d-oisans-adultes": {
        "name": "Page « CMP / CATTG adultes Bourg-d’Oisans » (unités de soins), CH Alpes-Isère, décembre 2026",
        "title": "CH Alpes-Isère, CMP / CATTG adultes Bourg-d’Oisans",
        "edition": "décembre 2026",
        "url": "https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-bourg-doisans/",
        "archive": "https://web.archive.org/web/20261223010924id_/https://ch-alpes-isere.fr/unite-de-soins/cmp-cattg-bourg-doisans/",
        "pinned": "archive",
        "sha256": "b208cc4c5c761e819bb79a09b43df7efc3eff5f36a6170a87b073e815120b076",
        "file": "chai-bourg-d-oisans-adultes-2026.html",
        "keep_finess": True,
    },
    # EPSM de la Sarthe child CMP pages (2026): no sector code, so each CMP takes the
    # child sector of the FINESS unit at the same address or, failing that, the only
    # child sector with FINESS units in its commune (keep_finess).
    "epsm-sarthe-cmp-cattg-francoise-dolto-la-fleche": {
        "name": "EPSM de la Sarthe",
        "title": "EPSM de la Sarthe, CMP / CATTG enfants Françoise Dolto La Flèche",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-cattg-francoise-dolto-la-fleche/",
        "archive": "https://web.archive.org/web/20260816071258id_/https://epsm-sarthe.fr/structures/cmp-cattg-francoise-dolto-la-fleche/",
        "pinned": "archive",
        "sha256": "3d6860abaac98bd48aa17c4823af9f971489b35421caa63675ed09ca268665dc",
        "file": "epsm-sarthe-cmp-cattg-francoise-dolto-la-fleche-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-cattg-sable-sur-sarthe": {
        "name": "EPSM de la Sarthe",
        "title": "EPSM de la Sarthe, CMP / CATTG enfants Sablé-sur-Sarthe",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-cattg-sable-sur-sarthe/",
        "archive": "https://web.archive.org/web/20260816081235id_/https://epsm-sarthe.fr/structures/cmp-cattg-sable-sur-sarthe/",
        "pinned": "archive",
        "sha256": "96eddb453c96f11641af58566f5a6d2a1dce9554daccb9df7b7a23fc0b3267cd",
        "file": "epsm-sarthe-cmp-cattg-sable-sur-sarthe-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-cattg-francoise-dolto-montval-sur-loir": {
        "name": "EPSM de la Sarthe",
        "title": "EPSM de la Sarthe, CMP / CATTG enfants Françoise Dolto Montval-sur-Loir",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-cattg-francoise-dolto-montval-sur-loir/",
        "archive": "https://web.archive.org/web/20260816065759id_/https://epsm-sarthe.fr/structures/cmp-cattg-francoise-dolto-montval-sur-loir/",
        "pinned": "archive",
        "sha256": "22fa07928044305bb5ae19b77f4892068ed91225f6fe7f70b0954c8ea9d5e234",
        "file": "epsm-sarthe-cmp-cattg-francoise-dolto-montval-sur-loir-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-enfants-mamers": {
        "name": "EPSM de la Sarthe",
        "title": "EPSM de la Sarthe, CMP enfants Mamers",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-mamers-2/",
        "archive": "https://web.archive.org/web/20260816064238id_/https://epsm-sarthe.fr/structures/cmp-mamers-2/",
        "pinned": "archive",
        "sha256": "e46fe000648e9e35c3ba6065202b7fb85ebb51fdf0c3a8e00bd2b43225d17755",
        "file": "epsm-sarthe-cmp-enfants-mamers-2026.html",
        "keep_finess": True,
    },
    # EPSM de l'Aube structure pages (2025-2026): no sector code, each CMP takes the
    # ANAP sector of its commune (Troyes is a single sector pair, G02 and I12).
    # The other FINESS units of the sector stay listed (keep_finess).
    "epsm-aube-cmp-est-bar-sur-aube": {
        "name": "Page « Centre Médico Psychologique Est Bar sur Aube » de l'EPSM de l'Aube, avril 2025",
        "title": "EPSM Aube, Centre Médico Psychologique Est Bar sur Aube",
        "edition": "avril 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-est-bar-sur-aube/",
        "archive": "https://web.archive.org/web/20250429233124id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-est-bar-sur-aube/",
        "pinned": "archive",
        "sha256": "0c570b7d7d80d983d36bf0212a02b46c2c876568b23c999e5a14b1880acfe057",
        "file": "epsm-aube-cmp-est-bar-sur-aube-2025.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-est-brienne-le-chateau": {
        "name": "Page « Centre Médico Psychologique Est Brienne le Château » de l'EPSM de l'Aube, mai 2025",
        "title": "EPSM Aube, Centre Médico Psychologique Est Brienne le Château",
        "edition": "mai 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-est-brienne-le-chateau/",
        "archive": "https://web.archive.org/web/20250523012049id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-est-brienne-le-chateau/",
        "pinned": "archive",
        "sha256": "3b6e0c61cb5715fbb4abffd6d2e0067ccf18065ef1568d05b5199fa004a3047d",
        "file": "epsm-aube-cmp-est-brienne-le-chateau-2025.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-nord-adulte": {
        "name": "Page « Centre Médico Psychologique Adulte Nord » de l'EPSM de l'Aube, octobre 2026",
        "title": "EPSM Aube, Centre Médico Psychologique Adulte Nord",
        "edition": "octobre 2026",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-nord-adulte/",
        "archive": "https://web.archive.org/web/20261002232035id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-nord-adulte/",
        "pinned": "archive",
        "sha256": "94d132780e1661fafeee549748b7b4da48317000ca33548d1d733fb1526942d0",
        "file": "epsm-aube-cmp-nord-adulte-2026.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-ouest": {
        "name": "Page « Centre Médico Psychologique Ouest » de l'EPSM de l'Aube, avril 2025",
        "title": "EPSM Aube, Centre Médico Psychologique Ouest",
        "edition": "avril 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-ouest/",
        "archive": "https://web.archive.org/web/20250430012214id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/centre-medico-psychologique-ouest/",
        "pinned": "archive",
        "sha256": "08fc515dc97efc8b9e24c70651955a009340632685e47e3cb809c984be8efe92",
        "file": "epsm-aube-cmp-ouest-2025.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-la-maison-des-mots": {
        "name": "Page « CMP/CATTP « La maison des mots » » de l'EPSM de l'Aube, mai 2025",
        "title": "EPSM Aube, CMP/CATTP « La maison des mots »",
        "edition": "mai 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-la-maison-des-mots/",
        "archive": "https://web.archive.org/web/20250523011828id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-la-maison-des-mots/",
        "pinned": "archive",
        "sha256": "94966bebad1cc4fd6f6e5556983d18c6abfbed38901cef957c33913273fe60d2",
        "file": "epsm-aube-cmp-la-maison-des-mots-2025.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-pasteur-troyes": {
        "name": "Page « CMP/CATTP Pasteur - Troyes » de l'EPSM de l'Aube, avril 2025",
        "title": "EPSM Aube, CMP/CATTP Pasteur - Troyes",
        "edition": "avril 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-pasteur-troyes/",
        "archive": "https://web.archive.org/web/20250430010432id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-pasteur-troyes/",
        "pinned": "archive",
        "sha256": "a1a6f30d15c1884b696b9e2df6e7b62e44900220bb976bea060668b8f8953494",
        "file": "epsm-aube-cmp-pasteur-troyes-2025.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-le-temps-du-devenir": {
        "name": "Page « CMP/CATTP « Le temps du devenir » » de l'EPSM de l'Aube, avril 2025",
        "title": "EPSM Aube, CMP/CATTP « Le temps du devenir »",
        "edition": "avril 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-le-temps-du-devenir/",
        "archive": "https://web.archive.org/web/20250430002231id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-le-temps-du-devenir/",
        "pinned": "archive",
        "sha256": "397cc35101d8e01b7a003ccd3abf6ea9dc37778c6c0370fb13c8a4fb7b29e429",
        "file": "epsm-aube-cmp-le-temps-du-devenir-2025.html",
        "keep_finess": True,
    },
    "epsm-aube-cmp-decouverte-du-bebe": {
        "name": "Page « CMP/CATTP « Découverte du bébé » » de l'EPSM de l'Aube, mars 2025",
        "title": "EPSM Aube, CMP/CATTP « Découverte du bébé »",
        "edition": "mars 2025",
        "url": "https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-decouverte-du-bebe/",
        "archive": "https://web.archive.org/web/20250323001312id_/https://www.epsm-aube.fr/patients-famille/toutes-nos-structures/cmpcattp-decouverte-du-bebe/",
        "pinned": "archive",
        "sha256": "ad875b7fe629264c71845cdcda1f8ad4260a3314bd24c0c968fe78f134b422bd",
        "file": "epsm-aube-cmp-decouverte-du-bebe-2025.html",
        "keep_finess": True,
    },
    # Moselle CMP pages of the CH de Lorquin, the EPSM de Metz-Jury and the CHR
    # Metz-Thionville (2026): no sector code, each CMP takes the sector of the
    # FINESS CMP at the same address, or else the ANAP sector of its commune.
    # The other FINESS units of the sector stay listed (keep_finess).
    "epsm-metz-jury-cmp6": {
        "name": "Page « CMP 6 de Hayange », EPSM de Metz-Jury, août 2026",
        "title": "EPSM de Metz-Jury, CMP 6 de Hayange",
        "edition": "août 2026",
        "url": "https://www.epsm-metz-jury.fr/centre-medico-psychologique-cmp6/",
        "archive": "https://web.archive.org/web/20260814095730id_/https://www.epsm-metz-jury.fr/centre-medico-psychologique-cmp6/",
        "pinned": "archive",
        "sha256": "fada2870232dba18218d2b09c7858323c0da408158222e6d37556516621ef883",
        "file": "epsm-metz-jury-cmp6-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-accueil-sarrebourg": {
        "name": "Page « CMP Accueil de Sarrebourg », CH de Lorquin, juillet 2026",
        "title": "CH de Lorquin, CMP Accueil de Sarrebourg",
        "edition": "juillet 2026",
        "url": "https://www.ch-lorquin.fr/cmp-accueil-de-sarrebourg/",
        "archive": "https://web.archive.org/web/20260715105711id_/https://www.ch-lorquin.fr/cmp-accueil-de-sarrebourg/",
        "pinned": "archive",
        "sha256": "14a9186a14718fc50b39250485903b9d5b85292eee4c3556fbbffc868a91bfd0",
        "file": "lorquin-cmp-accueil-sarrebourg-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-dieuze": {
        "name": "Page « CMP et CATTP de Dieuze », CH de Lorquin, juillet 2026",
        "title": "CH de Lorquin, CMP et CATTP de Dieuze",
        "edition": "juillet 2026",
        "url": "https://www.ch-lorquin.fr/cmp-dieuze/",
        "archive": "https://web.archive.org/web/20260715095337id_/https://www.ch-lorquin.fr/cmp-dieuze/",
        "pinned": "archive",
        "sha256": "74570d12d1c787b9e447d15ee7a8cce68580d3ce37f04a62e2489e934669e2e2",
        "file": "lorquin-cmp-dieuze-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-faulquemont": {
        "name": "Page « CMP et CATTP de Faulquemont », CH de Lorquin, juillet 2026",
        "title": "CH de Lorquin, CMP et CATTP de Faulquemont",
        "edition": "juillet 2026",
        "url": "https://www.ch-lorquin.fr/cmp-centre-de-sante-de-faulquemont/",
        "archive": "https://web.archive.org/web/20260715095502id_/https://www.ch-lorquin.fr/cmp-centre-de-sante-de-faulquemont/",
        "pinned": "archive",
        "sha256": "b0fa5c1146439e17c2d84466aea6c58fd7147328d113754cf236f7d1beef693b",
        "file": "lorquin-cmp-faulquemont-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-morhange": {
        "name": "Page « CMP et CATTP de Morhange », CH de Lorquin, juin 2026",
        "title": "CH de Lorquin, CMP et CATTP de Morhange",
        "edition": "juin 2026",
        "url": "https://www.ch-lorquin.fr/cmp-morhange-2/",
        "archive": "https://web.archive.org/web/20260613125535id_/https://www.ch-lorquin.fr/cmp-morhange-2/",
        "pinned": "archive",
        "sha256": "fa5980a73a835a58189197714404e4d544a74b6c385b71ab140f57464cbc2ebd",
        "file": "lorquin-cmp-morhange-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-boulay": {
        "name": "Page « CMP et CATTP de Boulay-Moselle (Centre Liébault) », CH de Lorquin, juin 2026",
        "title": "CH de Lorquin, CMP et CATTP de Boulay-Moselle (Centre Liébault)",
        "edition": "juin 2026",
        "url": "https://www.ch-lorquin.fr/cmp-centre-liebault-de-boulay/",
        "archive": "https://web.archive.org/web/20260613115829id_/https://www.ch-lorquin.fr/cmp-centre-liebault-de-boulay/",
        "pinned": "archive",
        "sha256": "4634174f88e9bd69c8c4138c5f4e5aecd299ee997aedc3d34d3806d5f531e60d",
        "file": "lorquin-cmp-boulay-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-saint-avold": {
        "name": "Page « CMP et CATTP de Saint-Avold », CH de Lorquin, août 2026",
        "title": "CH de Lorquin, CMP et CATTP de Saint-Avold",
        "edition": "août 2026",
        "url": "https://www.ch-lorquin.fr/cmp-de-saint-avold/",
        "archive": "https://web.archive.org/web/20260815041845id_/https://www.ch-lorquin.fr/cmp-de-saint-avold/",
        "pinned": "archive",
        "sha256": "cbce6be7cd29af74b0b68a2deef15f18bfe288984b8ed6ed04893b75a7f705ca",
        "file": "lorquin-cmp-saint-avold-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-creutzwald": {
        "name": "Page « CMP et CATTP de Creutzwald », CH de Lorquin, août 2026",
        "title": "CH de Lorquin, CMP et CATTP de Creutzwald",
        "edition": "août 2026",
        "url": "https://www.ch-lorquin.fr/cmp-de-creutzwald/",
        "archive": "https://web.archive.org/web/20260815042135id_/https://www.ch-lorquin.fr/cmp-de-creutzwald/",
        "pinned": "archive",
        "sha256": "e782d47738fe76879dcbe70746b886b1804cd87456026152705ecd31182af11c",
        "file": "lorquin-cmp-creutzwald-2026.html",
        "keep_finess": True,
    },
    "epsm-metz-jury-pedopsychiatrie": {
        "name": "Page « CMP enfants de Hagondange », EPSM de Metz-Jury, décembre 2026",
        "title": "EPSM de Metz-Jury, CMP enfants de Hagondange",
        "edition": "décembre 2026",
        "url": "https://www.epsm-metz-jury.fr/psychiatrie-enfants-et-adolescents/",
        "archive": "https://web.archive.org/web/20261219045258id_/https://www.epsm-metz-jury.fr/psychiatrie-enfants-et-adolescents/",
        "pinned": "archive",
        "sha256": "15ef81bdd60af92c174d1a5ca6a4bb3bb922455131f5a990cb67d8294b30a27a",
        "file": "epsm-metz-jury-pedopsychiatrie-2026.html",
        "keep_finess": True,
    },
    "lorquin-cmp-enfants-dieuze": {
        "name": "Page « CMP Enfants et Adolescents de Dieuze », CH de Lorquin, août 2026",
        "title": "CH de Lorquin, CMP Enfants et Adolescents de Dieuze",
        "edition": "août 2026",
        "url": "https://www.ch-lorquin.fr/cmp-de-dieuze/",
        "archive": "https://web.archive.org/web/20260815043213id_/https://www.ch-lorquin.fr/cmp-de-dieuze/",
        "pinned": "archive",
        "sha256": "a29381e3b9591cd47a5b4bacf14be5186bcb661432ad12bd0628e606953c3925",
        "file": "lorquin-cmp-enfants-dieuze-2026.html",
        "keep_finess": True,
    },
    "chr-metz-thionville-cmpi": {
        "name": "Page « CMPI de Thionville », CHR Metz-Thionville, mai 2026",
        "title": "CHR Metz-Thionville, CMPI de Thionville",
        "edition": "mai 2026",
        "url": "https://chr-metz-thionville.fr/offre-de-soins/pole-psychiatrie-psychotherapie-sante-mentale/centre-medico-psychologique-et-infantile-de-thionville-cmpi/",
        "archive": "https://web.archive.org/web/20260517152824id_/https://chr-metz-thionville.fr/offre-de-soins/pole-psychiatrie-psychotherapie-sante-mentale/centre-medico-psychologique-et-infantile-de-thionville-cmpi/",
        "pinned": "archive",
        "sha256": "b0cb6ffd103a309330606988d030b059e51277f3c5656b3b204c7cd53d7c1c90",
        "file": "chr-metz-thionville-cmpi-2026.html",
        "keep_finess": True,
    },
    # CH du Rouvray unit pages (2023-2025): pages that name the service
    # (« Service de psychiatrie G08 ») give the sector, the CH's numbering
    # matching the ANAP map for these units; the others take the ANAP sector of
    # their commune. The other FINESS units of the sector stay listed
    # (keep_finess).
    "rouvray-cmp-carnot-elbeuf": {
        "name": "Page « CMP Centre de soins Carnot (Elbeuf) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP Centre de soins Carnot (Elbeuf)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-centre-de-soins-carnot-pour-adultes",
        "archive": "https://web.archive.org/web/20251204164915id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-centre-de-soins-carnot-pour-adultes",
        "pinned": "archive",
        "sha256": "ff113f51b5e3ecaa367b92ba18e8f8f669b16e8364dbb4b30af2d34e6f1b0515",
        "file": "rouvray-cmp-carnot-elbeuf-2025.html",
        "keep_finess": True,
    },
    "rouvray-cmp-neufchatel-adultes": {
        "name": "Page « CMP et CATTP de Neufchâtel-en-Bray (adultes) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP et CATTP de Neufchâtel-en-Bray (adultes)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-de-neufchatel-en-bray",
        "archive": "https://web.archive.org/web/20251204161930id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-de-neufchatel-en-bray",
        "pinned": "archive",
        "sha256": "f25401739ef3704541dc74b7a592727fe88f1914f0471b97000c0c6a7ec40949",
        "file": "rouvray-cmp-neufchatel-adultes-2025.html",
        "keep_finess": True,
    },
    "rouvray-cmp-maromme": {
        "name": "Page « CMP de Maromme (adultes) », CH du Rouvray, mai 2024",
        "title": "CH du Rouvray, CMP de Maromme (adultes)",
        "edition": "mai 2024",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-de-maromme-pour-adultes",
        "archive": "https://web.archive.org/web/20240530120752id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-de-maromme-pour-adultes",
        "pinned": "archive",
        "sha256": "fa80ab0799185ad08b1f2665ab17dc4d11c968cf94bf39248f4c07d9760a9570",
        "file": "rouvray-cmp-maromme-2024.html",
        "keep_finess": True,
    },
    "rouvray-cmp-elbeuf-enfants": {
        "name": "Page « CMP et CATTP d'Elbeuf (enfants et adolescents) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP et CATTP d'Elbeuf (enfants et adolescents)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-delbeuf-pour-enfants-et",
        "archive": "https://web.archive.org/web/20251204161923id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-delbeuf-pour-enfants-et",
        "pinned": "archive",
        "sha256": "fc6be77bede438d16a82bdb92757742537f4d6a4fcde97b702563d9c38bc220f",
        "file": "rouvray-cmp-elbeuf-enfants-2025.html",
        "keep_finess": True,
    },
    "rouvray-cmp-oissel-enfants": {
        "name": "Page « CMP d'Oissel (enfants et adolescents) », CH du Rouvray, mai 2024",
        "title": "CH du Rouvray, CMP d'Oissel (enfants et adolescents)",
        "edition": "mai 2024",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-de-oissel-pour-enfants-et-adolescents",
        "archive": "https://web.archive.org/web/20240530123639id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-de-oissel-pour-enfants-et-adolescents",
        "pinned": "archive",
        "sha256": "2d4d0351a1f7180c0ee08445ebaa42ef60c5a4c3e5319c5af511dbf1501cbc4c",
        "file": "rouvray-cmp-oissel-enfants-2024.html",
        "keep_finess": True,
    },
    "rouvray-cmp-charles-perrault": {
        "name": "Page « CMP et CATTP Charles Perrault (enfants et adolescents) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP et CATTP Charles Perrault (enfants et adolescents)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-charles-perrault-pour",
        "archive": "https://web.archive.org/web/20251204161703id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-charles-perrault-pour",
        "pinned": "archive",
        "sha256": "02b8b639d72c50253bb54e4c101b0c7866578ea63ea59e046145ce4d6de1e99d",
        "file": "rouvray-cmp-charles-perrault-2025.html",
        "keep_finess": True,
    },
    "rouvray-cmp-mosaique": {
        "name": "Page « CMP Mosaïque à Rouen (enfants et adolescents) », CH du Rouvray, janvier 2023",
        "title": "CH du Rouvray, CMP Mosaïque à Rouen (enfants et adolescents)",
        "edition": "janvier 2023",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-mosaique-pour-enfants-et-adolescents",
        "archive": "https://web.archive.org/web/20230127105815id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-mosaique-pour-enfants-et-adolescents",
        "pinned": "archive",
        "sha256": "06e064f4e883e3f4cc1d568434c449d8695584bfa43f8e3d34d64d80f78c5ef5",
        "file": "rouvray-cmp-mosaique-2023.html",
        "keep_finess": True,
    },
    "rouvray-cmp-montville-enfants": {
        "name": "Page « CMP antenne de Montville (enfants et adolescents) », CH du Rouvray, mai 2024",
        "title": "CH du Rouvray, CMP antenne de Montville (enfants et adolescents)",
        "edition": "mai 2024",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-antenne-de-montville-pour-enfants-et-adolescents",
        "archive": "https://web.archive.org/web/20240530123515id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-antenne-de-montville-pour-enfants-et-adolescents",
        "pinned": "archive",
        "sha256": "e47a81af493c5ee0e92226a8fb9df23ac12019dcd0be9c567d90263824de3436",
        "file": "rouvray-cmp-montville-enfants-2024.html",
        "keep_finess": True,
    },
    "rouvray-cmp-saint-saens-enfants": {
        "name": "Page « CMP de Saint-Saëns (enfants et adolescents) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP de Saint-Saëns (enfants et adolescents)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-de-saint-saens-pour-enfants-et-adolescents",
        "archive": "https://web.archive.org/web/20251204161853id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-de-saint-saens-pour-enfants-et-adolescents",
        "pinned": "archive",
        "sha256": "f20ff90fee84908441e31b5a3be3601235d978aecb26b057bcdb534af624a49d",
        "file": "rouvray-cmp-saint-saens-enfants-2025.html",
        "keep_finess": True,
    },
    "rouvray-cmp-neufchatel-enfants": {
        "name": "Page « CMP de Neufchâtel-en-Bray (enfants et adolescents) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP de Neufchâtel-en-Bray (enfants et adolescents)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-de-neufchatel-en-bray-enfants-et-adolescents",
        "archive": "https://web.archive.org/web/20251204171510id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-de-neufchatel-en-bray-enfants-et-adolescents",
        "pinned": "archive",
        "sha256": "5c94cb5be48a450e0dc6314a7acc08a39bff65a05700c91027b5e218461deb11",
        "file": "rouvray-cmp-neufchatel-enfants-2025.html",
        "keep_finess": True,
    },
    "rouvray-cmp-plateau-enfants": {
        "name": "Page « CMP et CATTP du Plateau à Bois-Guillaume (enfants et adolescents) », CH du Rouvray, décembre 2025",
        "title": "CH du Rouvray, CMP et CATTP du Plateau à Bois-Guillaume (enfants et adolescents)",
        "edition": "décembre 2025",
        "url": "https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-du-plateau-pour-enfants",
        "archive": "https://web.archive.org/web/20251204162826id_/https://www.ch-lerouvray.fr/centre-medico-psychologique-et-centre-daccueil-therapeutique-temps-partiel-du-plateau-pour-enfants",
        "pinned": "archive",
        "sha256": "a766abd10dc4755a90709a8c45f64f5bf8301f0ded747897186166a50c54e86d",
        "file": "rouvray-cmp-plateau-enfants-2025.html",
        "keep_finess": True,
    },
    # CH des Pyrénées unit pages, second batch: adult CMPs of Billère and Mourenx,
    # child CMPs (pôle 4) of Garlin, Pau, Arudy, Oloron, Orthez and Mauléon. The
    # hospital's own sector numbers differ from the ANAP ones, so the code comes
    # from the ANAP commune. The other FINESS units stay listed (keep_finess).
    "ch-pyrenees-billere": {
        "name": "Page « CMP-CATTP de Billère », site du CH des Pyrénées, avril 2026",
        "title": "CH des Pyrénées, CMP-CATTP de Billère",
        "edition": "avril 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-c-a-t-t-p-billere/",
        "archive": "https://web.archive.org/web/20260418155719id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-c-a-t-t-p-billere/",
        "pinned": "archive",
        "sha256": "6ccd8577f278082e635a667bd0acadebbddd7d5c69b78247657283ce88b96539",
        "file": "ch-pyrenees-billere-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-mourenx": {
        "name": "Page « CMP et HJ de Mourenx », site du CH des Pyrénées, avril 2026",
        "title": "CH des Pyrénées, CMP et HJ de Mourenx",
        "edition": "avril 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-h-j-mourenx/",
        "archive": "https://web.archive.org/web/20260418172631id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-h-j-mourenx/",
        "pinned": "archive",
        "sha256": "6f54f374db2eccf5c17bcc861d0323cc946335758b6eaaa15176ad2b33514b99",
        "file": "ch-pyrenees-mourenx-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-garlin": {
        "name": "Page « CMPEA-CATTP de Garlin », site du CH des Pyrénées, août 2026",
        "title": "CH des Pyrénées, CMPEA-CATTP de Garlin",
        "edition": "août 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-c-a-t-t-p-garlin/",
        "archive": "https://web.archive.org/web/20260809100034id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-c-a-t-t-p-garlin/",
        "pinned": "archive",
        "sha256": "7ce03cc424be5944301ecfe033ea8c23a543039908f1f3f04fac9e87a75e57a3",
        "file": "ch-pyrenees-cmpea-garlin-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-couronne-ouest": {
        "name": "Page « CMPEA Couronne Ouest (Pau) », site du CH des Pyrénées, juin 2026",
        "title": "CH des Pyrénées, CMPEA Couronne Ouest (Pau)",
        "edition": "juin 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-couronne-ouest/",
        "archive": "https://web.archive.org/web/20260614223502id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-couronne-ouest/",
        "pinned": "archive",
        "sha256": "f829a980388c2c559ad7629a88ec41891e6331f9c08d26b6ee42080bb8cfda08",
        "file": "ch-pyrenees-cmpea-couronne-ouest-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-arudy": {
        "name": "Page « CMPEA d'Arudy », site du CH des Pyrénées, juillet 2026",
        "title": "CH des Pyrénées, CMPEA d'Arudy",
        "edition": "juillet 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-arudy/",
        "archive": "https://web.archive.org/web/20260716102810id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-arudy/",
        "pinned": "archive",
        "sha256": "88302a0b0ab9bebf63807c142223a3b50a77ceffb0ee9d1ac76eb578c1a9e4bb",
        "file": "ch-pyrenees-cmpea-arudy-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-oloron": {
        "name": "Page « CMPEA-HJ d'Oloron », site du CH des Pyrénées, août 2026",
        "title": "CH des Pyrénées, CMPEA-HJ d'Oloron",
        "edition": "août 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-h-j-oloron/",
        "archive": "https://web.archive.org/web/20260809101940id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-h-j-oloron/",
        "pinned": "archive",
        "sha256": "e19e46948b8c220a4c08a3160d481cf596d6d86435209e261c9d2e9cf2f67605",
        "file": "ch-pyrenees-cmpea-oloron-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-orthez": {
        "name": "Page « CMPEA-HJ d'Orthez », site du CH des Pyrénées, août 2026",
        "title": "CH des Pyrénées, CMPEA-HJ d'Orthez",
        "edition": "août 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-h-j-orthez/",
        "archive": "https://web.archive.org/web/20260809104621id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-h-j-orthez/",
        "pinned": "archive",
        "sha256": "6ca1e35b2915b8e41a75f25850080bf604355486fbbf179534f35552eab46831",
        "file": "ch-pyrenees-cmpea-orthez-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-mauleon": {
        "name": "Page « CMPEA de Mauléon », site du CH des Pyrénées, juin 2026",
        "title": "CH des Pyrénées, CMPEA de Mauléon",
        "edition": "juin 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-mauleon/",
        "archive": "https://web.archive.org/web/20260614230349id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-mauleon/",
        "pinned": "archive",
        "sha256": "43a57dc95e12df87680c93291d7279ee6f783a623dd25822ef535c9aa1641a49",
        "file": "ch-pyrenees-cmpea-mauleon-2026.html",
        "keep_finess": True,
    },
    # CH Montperrin CMP pages (2021-2026 captures) and the CH d'Arles child sector
    # page (2024). Montperrin's recent pages say « Aix Gardanne Trets » or
    # « Pédopsychiatrie Est/Ouest » instead of a code, so the code comes from the
    # ANAP commune; La Rose des Sables and the Arles page give theirs. The other
    # FINESS units stay listed (keep_finess).
    "montperrin-arcade": {
        "name": "Page « CMP Arcade de Trets », site du CH Montperrin, mai 2024",
        "title": "CH Montperrin, CMP Arcade de Trets",
        "edition": "mai 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Arcade.aspx",
        "archive": "https://web.archive.org/web/20240520190016id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Arcade.aspx",
        "pinned": "archive",
        "sha256": "bc0140e1fc27037645283c6a7978b2d0703cb932ad65480c983249b951ea69e4",
        "file": "montperrin-arcade-2024.html",
        "keep_finess": True,
    },
    "montperrin-sainte-victoire": {
        "name": "Page « CMP Sainte-Victoire de Rousset », site du CH Montperrin, août 2026",
        "title": "CH Montperrin, CMP Sainte-Victoire de Rousset",
        "edition": "août 2026",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Sainte-Victoire.aspx",
        "archive": "https://web.archive.org/web/20260817144746id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Sainte-Victoire.aspx",
        "pinned": "archive",
        "sha256": "0aa05cdb03858231dbbae07ca16a4bd107a5130fe4d6917c1c3a7a8f48ee20b5",
        "file": "montperrin-sainte-victoire-2026.html",
        "keep_finess": True,
    },
    "montperrin-rose-des-sables": {
        "name": "Page « CMP La Rose des Sables de Miramas », site du CH Montperrin, février 2024",
        "title": "CH Montperrin, CMP La Rose des Sables de Miramas",
        "edition": "février 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Rose-des-Sables.aspx",
        "archive": "https://web.archive.org/web/20240214082637id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Rose-des-Sables.aspx",
        "pinned": "archive",
        "sha256": "5933a5e96c7b95e7d8a7db72e8d7753f0c856ebe43be56648ef57e06274a74c5",
        "file": "montperrin-rose-des-sables-2024.html",
        "keep_finess": True,
    },
    "montperrin-longarel": {
        "name": "Page « CMP-CATTP Longarel de Trets », site du CH Montperrin, février 2024",
        "title": "CH Montperrin, CMP-CATTP Longarel de Trets",
        "edition": "février 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Fontaine.aspx",
        "archive": "https://web.archive.org/web/20240214082631id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Fontaine.aspx",
        "pinned": "archive",
        "sha256": "8ca56c845d452fb91902da811845a2594cdb97fa71e5465a83c435089ca37c51",
        "file": "montperrin-longarel-2024.html",
        "keep_finess": True,
    },
    "montperrin-garance": {
        "name": "Page « CMP La Garance de Pertuis », site du CH Montperrin, février 2021",
        "title": "CH Montperrin, CMP La Garance de Pertuis",
        "edition": "février 2021",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Garance.aspx",
        "archive": "https://web.archive.org/web/20210227063539id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Garance.aspx",
        "pinned": "archive",
        "sha256": "0d767c79c5ea56549d6f39e7cd1c299f358dd9be0e497f7700ba56d923043a7b",
        "file": "montperrin-garance-2021.html",
        "keep_finess": True,
    },
    "montperrin-trident": {
        "name": "Page « CMP Le Trident (enfants) de Miramas », site du CH Montperrin, août 2024",
        "title": "CH Montperrin, CMP Le Trident (enfants) de Miramas",
        "edition": "août 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Le-Trident---Miramas.aspx",
        "archive": "https://web.archive.org/web/20240807181434id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Le-Trident---Miramas.aspx",
        "pinned": "archive",
        "sha256": "cf6caafdb338cad5c412ef0771ee3b1b11a44851ba85d25e6e6d8dd71fd81c09",
        "file": "montperrin-trident-2024.html",
        "keep_finess": True,
    },
    "montperrin-canourgues": {
        "name": "Page « CMP enfants de Salon-de-Provence (Les Canourgues) », site du CH Montperrin, février 2024",
        "title": "CH Montperrin, CMP enfants de Salon-de-Provence (Les Canourgues)",
        "edition": "février 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Les-Canourgues---Salon-de-Provence.aspx",
        "archive": "https://web.archive.org/web/20240214082631id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Les-Canourgues---Salon-de-Provence.aspx",
        "pinned": "archive",
        "sha256": "bbc3d647f84fb3d780875242e59e879eba793d98e4a8a99a0266babebc12b5ee",
        "file": "montperrin-canourgues-2024.html",
        "keep_finess": True,
    },
    "montperrin-lambesc": {
        "name": "Page « CMP enfants de Lambesc », site du CH Montperrin, juin 2024",
        "title": "CH Montperrin, CMP enfants de Lambesc",
        "edition": "juin 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Lambesc.aspx",
        "archive": "https://web.archive.org/web/20240622081927id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Lambesc.aspx",
        "pinned": "archive",
        "sha256": "693ddad436f572ec7245cedf61c4b3304fe58d357cb4be9f8e28a38ed7d4cc51",
        "file": "montperrin-lambesc-2024.html",
        "keep_finess": True,
    },
    "montperrin-liourat": {
        "name": "Page « CMP Le Liourat de Vitrolles », site du CH Montperrin, septembre 2024",
        "title": "CH Montperrin, CMP Le Liourat de Vitrolles",
        "edition": "septembre 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Le-Liourat.aspx",
        "archive": "https://web.archive.org/web/20240912231853id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Le-Liourat.aspx",
        "pinned": "archive",
        "sha256": "0bb3fe0a6f0f7f628276ec8ce231b83e65c709efd31058912c62c188bd634cda",
        "file": "montperrin-liourat-2024.html",
        "keep_finess": True,
    },
    "montperrin-boetie": {
        "name": "Page « CMP-CATTP La Boétie de Berre-l'Étang », site du CH Montperrin, février 2024",
        "title": "CH Montperrin, CMP-CATTP La Boétie de Berre-l'Étang",
        "edition": "février 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Boetie.aspx",
        "archive": "https://web.archive.org/web/20240214082632id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-La-Boetie.aspx",
        "pinned": "archive",
        "sha256": "8ab934d432b85330bc9d43a7dd012e85d6333060e65aca845645625f15b7884d",
        "file": "montperrin-boetie-2024.html",
        "keep_finess": True,
    },
    "montperrin-gauguin": {
        "name": "Page « CMP Le Gauguin de Gardanne », site du CH Montperrin, août 2024",
        "title": "CH Montperrin, CMP Le Gauguin de Gardanne",
        "edition": "août 2024",
        "url": "https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Le-Gauguin.aspx",
        "archive": "https://web.archive.org/web/20240807185118id_/https://www.ch-montperrin.fr/Pages/Page%20de%20contenu%20publique/CMP-Le-Gauguin.aspx",
        "pinned": "archive",
        "sha256": "76308b7db65f62846585378c95c917ac723bcb25a515d9e23779950a885d119a",
        "file": "montperrin-gauguin-2024.html",
        "keep_finess": True,
    },
    "ch-arles-i11": {
        "name": "Page « Secteur 11 - Psychiatrie infanto-juvénile », site du CH d'Arles, décembre 2024",
        "title": "CH d'Arles, secteur 11 de psychiatrie infanto-juvénile",
        "edition": "décembre 2024",
        "url": "https://www.ch-arles.fr/index.php?option=com_content&view=article&id=68:secteur-11-psychiatrie-infanto-juvenile&catid=42&Itemid=322",
        "archive": "https://web.archive.org/web/20241214235425id_/https://www.ch-arles.fr/index.php?option=com_content&view=article&id=68:secteur-11-psychiatrie-infanto-juvenile&catid=42&Itemid=322",
        "pinned": "archive",
        "sha256": "934d3c46e8b88ab45ca64b93f07da043ccdcc43a2e028021d2297c81632aaf10",
        "file": "ch-arles-i11-2024.html",
        "keep_finess": True,
    },
    # CHS Sainte-Marie Nice (AHSM) "Où consulter ?" page: lists the AHSM CMPs
    # without sector codes. Cagnes-sur-Mer and Menton are single-sector communes,
    # so their CMPs give 06G06 and 06G13 from the ANAP commune; the Nice CMPs
    # (city split over six sectors) are left out. FINESS units kept (keep_finess).
    "chsm-nice-ou-consulter": {
        "name": "Page « Où consulter ? », site du CH Sainte-Marie Nice (AHSM), janvier 2026",
        "title": "CH Sainte-Marie Nice, CMP Cagnes-sur-Mer",
        "edition": "janvier 2026",
        "url": "https://www.chsmnice.ahsm.fr/ou-consulter/",
        "archive": "https://web.archive.org/web/20260115055607id_/https://www.chsmnice.ahsm.fr/ou-consulter/",
        "pinned": "archive",
        "sha256": "630650ce0a14f5470bf13ffacbda7c2a3e67f506997edb6511bb289f8bd220fd",
        "file": "chsm-nice-ou-consulter-2026.html",
        "keep_finess": True,
    },
    # CH de Montfavet child and adolescent offer page: CMP without sector code.
    # Bollène, Carpentras, Orange, Sorgues, Valréas and Vaison-la-Romaine are in
    # 84I01, Apt and Cavaillon in 84I02 on the ANAP map. The Avignon CMP (Joly
    # Jean) is left out (Avignon is split between 84I01 and 84I02). FINESS units
    # kept (keep_finess).
    "ch-montfavet-offre-enfant": {
        "name": "Page « L'offre de soins enfant et adolescent », site du CH de Montfavet, juillet 2026",
        "title": "CH de Montfavet, CMP Enfants-Adolescents Carpentras",
        "edition": "juillet 2026",
        "url": "https://www.ch-montfavet.fr/nos-activites/loffre-de-soins-enfant-et-adolescent/",
        "archive": "https://web.archive.org/web/20260715105249id_/https://www.ch-montfavet.fr/nos-activites/loffre-de-soins-enfant-et-adolescent/",
        "pinned": "archive",
        "sha256": "8617c39a7c05f52beaf2b802fd712bda7988be82ead7879453b3709fef57d380",
        "file": "ch-montfavet-offre-enfant-2026.html",
        "keep_finess": True,
    },
    # CH de Narbonne CMP pages. The adult page is titled "secteur V" (11G05:
    # Narbonne CMP and Port-la-Nouvelle). The child and adolescent pages give no
    # code: Narbonne and Lézignan-Corbières are both in 11I02 on the ANAP map.
    # FINESS units kept (keep_finess).
    "ch-narbonne-cmp-adultes": {
        "name": "Page « Centre Médico Psychologique secteur V », site du CH de Narbonne, juin 2026",
        "title": "CH de Narbonne, CMP de Narbonne (secteur V)",
        "edition": "juin 2026",
        "url": "https://www.ch-narbonne.fr/centre-medico-psychologique-pour-adultes/",
        "archive": "https://web.archive.org/web/20260608082640id_/https://www.ch-narbonne.fr/centre-medico-psychologique-pour-adultes/",
        "pinned": "archive",
        "sha256": "f0c484939a322dffb144310e8fb8794fe6326cd6d40b1ca1b2aaec47943ec631",
        "file": "ch-narbonne-cmp-adultes-2026.html",
        "keep_finess": True,
    },
    "ch-narbonne-cmp-enfants": {
        "name": "Page « Centre médico-psychologique pour enfant et adolescent », site du CH de Narbonne, février 2026",
        "title": "CH de Narbonne, CMP Brossolette (Dispositif de soins pour enfants)",
        "edition": "février 2026",
        "url": "https://www.ch-narbonne.fr/centre-medico-psychologique-pour-enfant-et-adolescent/",
        "archive": "https://web.archive.org/web/20260212014751id_/https://www.ch-narbonne.fr/centre-medico-psychologique-pour-enfant-et-adolescent/",
        "pinned": "archive",
        "sha256": "ca34afc6a078f531ecfaf4ea60c7315e560f29f8fbd595df392c9c490425e059",
        "file": "ch-narbonne-cmp-enfants-2026.html",
        "keep_finess": True,
    },
    "ch-narbonne-cmp-adolescents": {
        "name": "Page « Centre médico-psychologique pour adolescent », site du CH de Narbonne, juillet 2026",
        "title": "CH de Narbonne, CMP Dunant (Dispositif de soins pour adolescents)",
        "edition": "juillet 2026",
        "url": "https://www.ch-narbonne.fr/centre-medico-psychologique-pour-adolescent/",
        "archive": "https://web.archive.org/web/20260718233639id_/https://www.ch-narbonne.fr/centre-medico-psychologique-pour-adolescent/",
        "pinned": "archive",
        "sha256": "f63d38a72f08f01e856f98efb92f3201e9e04423c99a0e61b720781e8e156e75",
        "file": "ch-narbonne-cmp-adolescents-2026.html",
        "keep_finess": True,
    },
    # CH Buëch-Durance (Laragne-Montéglin) unit pages. No sector code on the
    # pages: Gap, Laragne, Veynes and Embrun are in 05G01 on the ANAP map, and
    # 05I01 covers the whole department.
    # Adult pages keep the other FINESS units (keep_finess); child pages do not,
    # since FINESS lists the adult CMPs under 05I01 too.
    "chbd-cmp-chaigneau-gap": {
        "name": "Page « Centre de santé mentale Hélène Chaigneau » (unités de soins), CH Buëch-Durance, juin 2024",
        "title": "CH Buëch-Durance, Centre de santé mentale Hélène Chaigneau",
        "edition": "juin 2024",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/centre-sante-mentale-helene-chaigneau",
        "archive": "https://web.archive.org/web/20240612152910id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/centre-sante-mentale-helene-chaigneau",
        "pinned": "archive",
        "sha256": "41198f73d11dfbb4c6f8da31c744132eac0f4b7ea2ced955e8081a8d2a14592b",
        "file": "chbd-cmp-chaigneau-gap-2024.html",
        "keep_finess": True,
    },
    "chbd-cmp-le-club-laragne": {
        "name": "Page « CMP Le Club » (unités de soins), CH Buëch-Durance, juin 2023",
        "title": "CH Buëch-Durance, CMP Le Club",
        "edition": "juin 2023",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/club-laragne",
        "archive": "https://web.archive.org/web/20230606064748id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/club-laragne",
        "pinned": "archive",
        "sha256": "2c2977560e945c3f60b2e7bab551496a14113988431b988dde4ec51d88dd1b6b",
        "file": "chbd-cmp-le-club-laragne-2023.html",
        "keep_finess": True,
    },
    "chbd-cmp-veynes": {
        "name": "Page « CMP de Veynes » (unités de soins), CH Buëch-Durance, septembre 2023",
        "title": "CH Buëch-Durance, CMP de Veynes",
        "edition": "septembre 2023",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/centre-medico-psychologie-centre-accueil-therapeutique-temps-partiel",
        "archive": "https://web.archive.org/web/20230923233247id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/centre-medico-psychologie-centre-accueil-therapeutique-temps-partiel",
        "pinned": "archive",
        "sha256": "7323a8ade4ef66fb070651864a276828fb6aeb212c7ddc2ae421f86e52621565",
        "file": "chbd-cmp-veynes-2023.html",
        "keep_finess": True,
    },
    "chbd-cmp-petit-nice-embrun": {
        "name": "Page « CMP Petit Nice » (unités de soins), CH Buëch-Durance, septembre 2023",
        "title": "CH Buëch-Durance, CMP Petit Nice",
        "edition": "septembre 2023",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/centre-medico-psychologique-cmp-petit-nice-psychiatrie-liaison-centre",
        "archive": "https://web.archive.org/web/20230923232721id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-adulte/centre-medico-psychologique-cmp-petit-nice-psychiatrie-liaison-centre",
        "pinned": "archive",
        "sha256": "c37709570c81910fb85e7845797fcaa7e4f10d0388bd57403812b88768a3d0da",
        "file": "chbd-cmp-petit-nice-embrun-2023.html",
        "keep_finess": True,
    },
    "chbd-cmp-corto-maltese-gap": {
        "name": "Page « CMP Corto Maltèse » (unités de soins), CH Buëch-Durance, septembre 2023",
        "title": "CH Buëch-Durance, CMP Corto Maltèse",
        "edition": "septembre 2023",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/corto-maltese-gap",
        "archive": "https://web.archive.org/web/20230924013954id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/corto-maltese-gap",
        "pinned": "archive",
        "sha256": "422f2b9d6ffe92549b8cbfaec66559e6f64ed33aca1208a79bea64887fa3d986",
        "file": "chbd-cmp-corto-maltese-gap-2023.html",
    },
    "chbd-cmp-doucette-gap": {
        "name": "Page « Unité pour adolescents La Doucette » (unités de soins), CH Buëch-Durance, juillet 2024",
        "title": "CH Buëch-Durance, Unité pour adolescents La Doucette",
        "edition": "juillet 2024",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/doucette-gap",
        "archive": "https://web.archive.org/web/20240720224151id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/doucette-gap",
        "pinned": "archive",
        "sha256": "cffa889a1e3bc923cb600b61ffa701a07a6ae1a649d8f84429f46af00453ec05",
        "file": "chbd-cmp-doucette-gap-2024.html",
    },
    "chbd-cmp-les-isles-laragne": {
        "name": "Page « CMP Les Isles » (unités de soins), CH Buëch-Durance, juillet 2024",
        "title": "CH Buëch-Durance, CMP Les Isles",
        "edition": "juillet 2024",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/isles-laragne",
        "archive": "https://web.archive.org/web/20240720225028id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/isles-laragne",
        "pinned": "archive",
        "sha256": "e208cf7cbcb42c02b8fef9acdc4298b2f8724d7c8628fd0a9e8635afdb9416cf",
        "file": "chbd-cmp-les-isles-laragne-2024.html",
    },
    "chbd-cmp-enfants-embrun": {
        "name": "Page « CMP et CATTP enfants d'Embrun » (unités de soins), CH Buëch-Durance, juin 2023",
        "title": "CH Buëch-Durance, CMP et CATTP enfants d'Embrun",
        "edition": "juin 2023",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/unite-soins-embrun",
        "archive": "https://web.archive.org/web/20230606053640id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/unite-soins-embrun",
        "pinned": "archive",
        "sha256": "da12d550cae0f92c99ee9cb8ff025b355c04e023a8665e31bfef53be40f771c4",
        "file": "chbd-cmp-enfants-embrun-2023.html",
    },
    "chbd-cmp-preambulle-briancon": {
        "name": "Page « CMP Préambulle » (unités de soins), CH Buëch-Durance, février 2025",
        "title": "CH Buëch-Durance, CMP Préambulle",
        "edition": "février 2025",
        "url": "https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/preambulle-funambulle-briancon",
        "archive": "https://web.archive.org/web/20250212175340id_/https://www.chbd-laragne.fr/offre-soin-laragne/psychiatrie-infanto-juvenile/preambulle-funambulle-briancon",
        "pinned": "archive",
        "sha256": "918bd6111a052d91e702face8d0f975cfd62eb04d303a1bf5919e250913ee5e8",
        "file": "chbd-cmp-preambulle-briancon-2025.html",
    },
    # CH de Béziers service pages. Child psychiatry: Centre Anne Frank in Béziers
    # (34I04). Adult: CMP of Bédarieux, "Secteur 9" in the hospital numbering,
    # 34G10 on the ANAP map. FINESS units kept (keep_finess).
    "ch-beziers-pedopsychiatrie-anne-frank": {
        "name": "Page « Centre de pédopsychiatrie Anne Frank » (unités de soins), CH de Béziers, août 2026",
        "title": "CH de Béziers, Centre de pédopsychiatrie Anne Frank",
        "edition": "août 2026",
        "url": "https://ch-beziers.fr/services/femme-mere-enfant-medical-center/pedo-psychiatrie/",
        "archive": "https://web.archive.org/web/20260810203530id_/https://ch-beziers.fr/services/femme-mere-enfant-medical-center/pedo-psychiatrie/",
        "pinned": "archive",
        "sha256": "d5d1285b1bd03227517819bd583885531a1a2d0de1b9f345bd898548896d5460",
        "file": "ch-beziers-pedopsychiatrie-anne-frank-2026.html",
        "keep_finess": True,
    },
    "ch-beziers-cmp-bedarieux": {
        "name": "Page « CMP et hôpital de jour de Bédarieux » (unités de soins), CH de Béziers, mai 2026",
        "title": "CH de Béziers, CMP et hôpital de jour de Bédarieux",
        "edition": "mai 2026",
        "url": "https://ch-beziers.fr/services/sante-mentale-psychiatrie-adulte-enfant-medical-center/centre-medico-psychologique-hopital-de-jour-bedarieux/",
        "archive": "https://web.archive.org/web/20260517171804id_/https://ch-beziers.fr/services/sante-mentale-psychiatrie-adulte-enfant-medical-center/centre-medico-psychologique-hopital-de-jour-bedarieux/",
        "pinned": "archive",
        "sha256": "14d19377cef87f5f2b05ebe6e2a98ded4e3b2f7c3bdb90f165aff0094b3bcf07",
        "file": "ch-beziers-cmp-bedarieux-2026.html",
        "keep_finess": True,
    },
    # CH des Pyrénées unit pages archived by Save Page Now: adult CMP of Orthez
    # ("Secteur G02" in the hospital numbering, 64G01 on the ANAP map), adult CMP
    # of Mauléon (64G05) and child CMP-HJ of Nay (64I02), sector from the ANAP
    # commune. FINESS units kept (keep_finess).
    "ch-pyrenees-orthez": {
        "name": "Page « CMP-CATTP-HJ d'Orthez », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, CMP-CATTP-HJ d'Orthez",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-c-a-t-t-p-h-j-orthez/",
        "archive": "https://web.archive.org/web/20261221112050id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-c-a-t-t-p-h-j-orthez/",
        "pinned": "archive",
        "sha256": "af6fa68751f3cbffaa0013e7770f8d5c9915cfc33a26cf0ba6834bd75ba23fc2",
        "file": "ch-pyrenees-orthez-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-mauleon": {
        "name": "Page « CMP de Mauléon », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, CMP de Mauléon",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-mauleon/",
        "archive": "https://web.archive.org/web/20261221112129id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-mauleon/",
        "pinned": "archive",
        "sha256": "a2403694ea325137b755236da3f3365e31478c293335a0d6d8138689c36d34ed",
        "file": "ch-pyrenees-mauleon-2026.html",
        "keep_finess": True,
    },
    "ch-pyrenees-cmpea-nay": {
        "name": "Page « CMPEA-HJ de Nay », site du CH des Pyrénées, décembre 2026",
        "title": "CH des Pyrénées, CMPEA-HJ de Nay",
        "edition": "décembre 2026",
        "url": "https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-h-j-nay/",
        "archive": "https://web.archive.org/web/20261221112204id_/https://www.ch-pyrenees.fr/secteurs/c-m-p-e-a-h-j-nay/",
        "pinned": "archive",
        "sha256": "52895e1dc3fb5c6f0de2ff53acd13e250116b08584c6c50bbb1737c53d80c61c",
        "file": "ch-pyrenees-cmpea-nay-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 24 (Dispositif d'appui à la coordination de la Dordogne),
    # one card per CMP, archived by Save Page Now. No sector code: each CMP gets
    # the ANAP sector of its commune (CH Vauclaire 24G02, 24G03; CH Périgueux 24G07
    # and child sector 24I02). FINESS units kept (keep_finess).
    "dac24-cmp-adultes-montpon": {
        "name": "Fiche « CMP adultes de Montpon » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes de Montpon",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19645",
        "archive": "https://web.archive.org/web/20261221113421id_/https://annuaire.dac-24.fr/node/19645",
        "pinned": "archive",
        "sha256": "58170a7f07498c30ee9f2ffb803da12cc1a0bcb1724936bf5314a0ab015e644b",
        "file": "dac24-cmp-adultes-montpon-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-mussidan": {
        "name": "Fiche « CMP de Mussidan » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP de Mussidan",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19646",
        "archive": "https://web.archive.org/web/20261221113500id_/https://annuaire.dac-24.fr/node/19646",
        "pinned": "archive",
        "sha256": "56acdc833f9dd7c01cf70349a1da482b61b074ecc2c1352d4abbbcbd3542dcd7",
        "file": "dac24-cmp-mussidan-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adultes-saint-astier": {
        "name": "Fiche « CMP adultes de Saint-Astier » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes de Saint-Astier",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21052",
        "archive": "https://web.archive.org/web/20261221113613id_/https://annuaire.dac-24.fr/node/21052",
        "pinned": "archive",
        "sha256": "8ccf0a9c5bd4cc3cc6e1d2cb9deca03005bbedd2faf2c5c39415e7f6b05ad047",
        "file": "dac24-cmp-adultes-saint-astier-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-riberac": {
        "name": "Fiche « CMP de Ribérac » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP de Ribérac",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19648",
        "archive": "https://web.archive.org/web/20261221113652id_/https://annuaire.dac-24.fr/node/19648",
        "pinned": "archive",
        "sha256": "727f74dbc4428aba29faf3c26919f0acb85a98b1f65e716e7e29507b56f7de02",
        "file": "dac24-cmp-riberac-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adultes-saint-aulaye": {
        "name": "Fiche « CMP adultes de Saint-Aulaye » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes de Saint-Aulaye",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19649",
        "archive": "https://web.archive.org/web/20261221113727id_/https://annuaire.dac-24.fr/node/19649",
        "pinned": "archive",
        "sha256": "f8a25bcf495d709f8cdc2dbd4d82a0ba57b9ff790e8e35ee89ba0f5e21708f13",
        "file": "dac24-cmp-adultes-saint-aulaye-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adultes-brantome": {
        "name": "Fiche « CMP adultes de Brantôme » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes de Brantôme",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19644",
        "archive": "https://web.archive.org/web/20261221113802id_/https://annuaire.dac-24.fr/node/19644",
        "pinned": "archive",
        "sha256": "9ebe7b602b2dff500f2bb0565aabeeda3ee295b3f8236fd8433a4be380eed85f",
        "file": "dac24-cmp-adultes-brantome-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adultes-nontron": {
        "name": "Fiche « CMP adultes de Nontron » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes de Nontron",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19647",
        "archive": "https://web.archive.org/web/20261221113837id_/https://annuaire.dac-24.fr/node/19647",
        "pinned": "archive",
        "sha256": "2c28f1e3e1aebb1d45033c0e1ed2b11eb18a563f1f485cc3dea30dfb944699e3",
        "file": "dac24-cmp-adultes-nontron-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adultes-thiviers": {
        "name": "Fiche « CMP adultes de Thiviers » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes de Thiviers",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21053",
        "archive": "https://web.archive.org/web/20261221113945id_/https://annuaire.dac-24.fr/node/21053",
        "pinned": "archive",
        "sha256": "1ee99c53f0f57c0515ec9163cc56b00f21ed35f2f1fb86df86a6f2a365fcde4a",
        "file": "dac24-cmp-adultes-thiviers-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adultes-excideuil": {
        "name": "Fiche « CMP adultes d'Excideuil » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adultes d'Excideuil",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21046",
        "archive": "https://web.archive.org/web/20261221114022id_/https://annuaire.dac-24.fr/node/21046",
        "pinned": "archive",
        "sha256": "a4590ad87fd0d6a926520132b01e23936b7177248c30dc6e8c3c9e2a1206df62",
        "file": "dac24-cmp-adultes-excideuil-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-terrasson": {
        "name": "Fiche « CMP de Terrasson » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP de Terrasson",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/19636",
        "archive": "https://web.archive.org/web/20261221114117id_/https://annuaire.dac-24.fr/node/19636",
        "pinned": "archive",
        "sha256": "53bd4a5da901597b3e5e2d7f65b8c3e29fd2d6305162ca687b8a10ba43a8888f",
        "file": "dac24-cmp-terrasson-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-enfants-perigueux": {
        "name": "Fiche « CMP enfants et adolescents du CH de Périgueux » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP enfants et adolescents du CH de Périgueux",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21030",
        "archive": "https://web.archive.org/web/20261221114214id_/https://annuaire.dac-24.fr/node/21030",
        "pinned": "archive",
        "sha256": "d0133d45dab59f003dba754022b268137acca8acf6dcef285f10ca8c49ccfa78",
        "file": "dac24-cmp-enfants-perigueux-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adolescents-perigueux": {
        "name": "Fiche « CMP adolescents 12-18 ans du CH de Périgueux » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adolescents 12-18 ans du CH de Périgueux",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21032",
        "archive": "https://web.archive.org/web/20261221114248id_/https://annuaire.dac-24.fr/node/21032",
        "pinned": "archive",
        "sha256": "76cc027520984a7ea8ce1999453df3d0b9af580b3172e730477a5d6fd39211b5",
        "file": "dac24-cmp-adolescents-perigueux-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-enfants-nontron": {
        "name": "Fiche « CMP enfants et adolescents de Nontron » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP enfants et adolescents de Nontron",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21175",
        "archive": "https://web.archive.org/web/20261221114323id_/https://annuaire.dac-24.fr/node/21175",
        "pinned": "archive",
        "sha256": "203ca814b18132c5578a5e3e8a9c7f8363d221674fd2111871700b540632b39d",
        "file": "dac24-cmp-enfants-nontron-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-enfants-montignac": {
        "name": "Fiche « CMP enfants et adolescents de Montignac » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP enfants et adolescents de Montignac",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21177",
        "archive": "https://web.archive.org/web/20261221114357id_/https://annuaire.dac-24.fr/node/21177",
        "pinned": "archive",
        "sha256": "8b9399233e421ad3f1827679e3855ed21e21390d9f47c83165839d7cebfb8ed4",
        "file": "dac24-cmp-enfants-montignac-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-enfants-excideuil": {
        "name": "Fiche « CMP enfants et adolescents d'Excideuil » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP enfants et adolescents d'Excideuil",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21178",
        "archive": "https://web.archive.org/web/20261221114516id_/https://annuaire.dac-24.fr/node/21178",
        "pinned": "archive",
        "sha256": "f6faf70ea514fc218ea08ed8dba7d2f3ee6264beeedad86559d3304c7a3a53d0",
        "file": "dac24-cmp-enfants-excideuil-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-enfants-saint-cyprien": {
        "name": "Fiche « CMP enfants et adolescents de Saint-Cyprien » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP enfants et adolescents de Saint-Cyprien",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21179",
        "archive": "https://web.archive.org/web/20261221114553id_/https://annuaire.dac-24.fr/node/21179",
        "pinned": "archive",
        "sha256": "fe59c511a00cdbef700133b3cdcc88ee593b694e6c37d7828e0503bf0effc967",
        "file": "dac24-cmp-enfants-saint-cyprien-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adolescents-le-bugue": {
        "name": "Fiche « CMP adolescents du Bugue » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adolescents du Bugue",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21044",
        "archive": "https://web.archive.org/web/20261221114628id_/https://annuaire.dac-24.fr/node/21044",
        "pinned": "archive",
        "sha256": "d8fb90e3e73cf5e47501e93f43fc8685d0ce8ba0f5c641c47fe8b62e15b85370",
        "file": "dac24-cmp-adolescents-le-bugue-2026.html",
        "keep_finess": True,
    },
    "dac24-cmp-adolescents-thiviers": {
        "name": "Fiche « CMP adolescents de Thiviers » de l'annuaire du DAC 24, décembre 2026",
        "title": "Annuaire DAC 24, CMP adolescents de Thiviers",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-24.fr/node/21047",
        "archive": "https://web.archive.org/web/20261221114702id_/https://annuaire.dac-24.fr/node/21047",
        "pinned": "archive",
        "sha256": "8f91596a4eb9b3e09d09635343900f8894f9f1dc605a3cd20bdb4156834a5193",
        "file": "dac24-cmp-adolescents-thiviers-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 33 (Dispositif d'appui à la coordination de la Gironde),
    # one card per CMP of the CH de Libourne adult psychiatry, archived by Save Page Now.
    # No sector code: each CMP gets the ANAP sector of its commune (33G16, 33G17);
    # the Libourne card lists communes of both. FINESS units kept (keep_finess).
    "dac33-cmp-blaye": {
        "name": "Fiche « CMP de Blaye » de l'annuaire du DAC 33, décembre 2026",
        "title": "Annuaire DAC 33, CMP de Blaye",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-33.fr/node/27394",
        "archive": "https://web.archive.org/web/20261221114743id_/https://annuaire.dac-33.fr/node/27394",
        "pinned": "archive",
        "sha256": "01dbe5b455e25b9647f095a7a335c494d7ecfd43270469c4508d3f35b9416161",
        "file": "dac33-cmp-blaye-2026.html",
        "keep_finess": True,
    },
    "dac33-cmp-saint-andre-de-cubzac": {
        "name": "Fiche « CMP de Saint-André-de-Cubzac » de l'annuaire du DAC 33, décembre 2026",
        "title": "Annuaire DAC 33, CMP de Saint-André-de-Cubzac",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-33.fr/node/28362",
        "archive": "https://web.archive.org/web/20261221114823id_/https://annuaire.dac-33.fr/node/28362",
        "pinned": "archive",
        "sha256": "a29373900522182322b56f9874ffb75fc795b86a7b8fd7cfa7a2db0c7254f11f",
        "file": "dac33-cmp-saint-andre-de-cubzac-2026.html",
        "keep_finess": True,
    },
    "dac33-cmp-castillon-la-bataille": {
        "name": "Fiche « CMP de Castillon-la-Bataille » de l'annuaire du DAC 33, décembre 2026",
        "title": "Annuaire DAC 33, CMP de Castillon-la-Bataille",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-33.fr/node/27389",
        "archive": "https://web.archive.org/web/20261221114903id_/https://annuaire.dac-33.fr/node/27389",
        "pinned": "archive",
        "sha256": "a2f128c10272f0fe31c55e5060ac8ec6e35fbdf18aba9cdd1ceefb2868575208",
        "file": "dac33-cmp-castillon-la-bataille-2026.html",
        "keep_finess": True,
    },
    "dac33-cmp-sainte-foy-la-grande": {
        "name": "Fiche « CMP de Sainte-Foy-la-Grande » de l'annuaire du DAC 33, décembre 2026",
        "title": "Annuaire DAC 33, CMP de Sainte-Foy-la-Grande",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-33.fr/node/28446",
        "archive": "https://web.archive.org/web/20261221114943id_/https://annuaire.dac-33.fr/node/28446",
        "pinned": "archive",
        "sha256": "5046515b5993d7dd54107f1c0ddc77a5822edcc63ec1415f76b44385a664fa08",
        "file": "dac33-cmp-sainte-foy-la-grande-2026.html",
        "keep_finess": True,
    },
    "dac33-cmp-coutras": {
        "name": "Fiche « CMP de Coutras » de l'annuaire du DAC 33, décembre 2026",
        "title": "Annuaire DAC 33, CMP de Coutras",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-33.fr/node/28079",
        "archive": "https://web.archive.org/web/20261221115028id_/https://annuaire.dac-33.fr/node/28079",
        "pinned": "archive",
        "sha256": "73d5bfb9e309b9fa22f781c456fc48c8a3f1d72ec8c7c7d629ba4574629e736c",
        "file": "dac33-cmp-coutras-2026.html",
        "keep_finess": True,
    },
    "dac33-cmp-libourne": {
        "name": "Fiche « CMP de Libourne » de l'annuaire du DAC 33, décembre 2026",
        "title": "Annuaire DAC 33, CMP de Libourne",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-33.fr/node/27423",
        "archive": "https://web.archive.org/web/20261221115109id_/https://annuaire.dac-33.fr/node/27423",
        "pinned": "archive",
        "sha256": "07c2d97a77db91c969a153b017ee81e9dc48a0d73bec4d7482f00be35b63cd03",
        "file": "dac33-cmp-libourne-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 19 (Dispositif d'appui à la coordination de la Corrèze),
    # one card per CMP, archived by Save Page Now. No sector code: each CMP gets
    # the ANAP sector of its commune (Ussel, Bort-les-Orgues, Merlines 19G03;
    # Brive child CMP 19I01). FINESS units kept (keep_finess).
    "dac19-cmp-bort-les-orgues": {
        "name": "Fiche « CMP de Bort-les-Orgues » de l'annuaire du DAC 19, décembre 2026",
        "title": "Annuaire DAC 19, CMP de Bort-les-Orgues",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-19.fr/node/22233",
        "archive": "https://web.archive.org/web/20261221115227id_/https://annuaire.dac-19.fr/node/22233",
        "pinned": "archive",
        "sha256": "026f858de1e428c20eb52122f77e643bc3c81a42b41c1d097127ce1023256fe7",
        "file": "dac19-cmp-bort-les-orgues-2026.html",
        "keep_finess": True,
    },
    "dac19-cmp-adultes-ussel": {
        "name": "Fiche « CMP adultes d'Ussel » de l'annuaire du DAC 19, décembre 2026",
        "title": "Annuaire DAC 19, CMP adultes d'Ussel",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-19.fr/node/21677",
        "archive": "https://web.archive.org/web/20261221115300id_/https://annuaire.dac-19.fr/node/21677",
        "pinned": "archive",
        "sha256": "a04ac22475b3a523e0fe3d6a00567dac4ba86e92dace35dce42b98e935cfb8bf",
        "file": "dac19-cmp-adultes-ussel-2026.html",
        "keep_finess": True,
    },
    "dac19-cmp-adultes-merlines": {
        "name": "Fiche « CMP adultes de Merlines » de l'annuaire du DAC 19, décembre 2026",
        "title": "Annuaire DAC 19, CMP adultes de Merlines",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-19.fr/node/21676",
        "archive": "https://web.archive.org/web/20261221115420id_/https://annuaire.dac-19.fr/node/21676",
        "pinned": "archive",
        "sha256": "98112263818076303c92c6007f3fa0ebb0a2663963811ae524d1e3b859bb6376",
        "file": "dac19-cmp-adultes-merlines-2026.html",
        "keep_finess": True,
    },
    "dac19-cmp-enfants-brive": {
        "name": "Fiche « CMP enfants et adolescents de Brive » de l'annuaire du DAC 19, décembre 2026",
        "title": "Annuaire DAC 19, CMP enfants et adolescents de Brive",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-19.fr/node/21681",
        "archive": "https://web.archive.org/web/20261221115457id_/https://annuaire.dac-19.fr/node/21681",
        "pinned": "archive",
        "sha256": "da0f5c473b474cbbb6926c8e3e87191fc333ac3a9a51b1123581b3bbb5a20f42",
        "file": "dac19-cmp-enfants-brive-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 87 (Dispositif d'appui à la coordination de la Haute-Vienne),
    # CH Jacques Boutard CMP card, archived by Save Page Now. No sector code:
    # the CMP gets the ANAP sector of its commune (87G04). FINESS units kept (keep_finess).
    "dac87-centre-proximite-saint-yrieix": {
        "name": "Fiche « Centre de proximité en santé mentale (CMP) de Saint-Yrieix-la-Perche » de l'annuaire du DAC 87, décembre 2026",
        "title": "Annuaire DAC 87, Centre de proximité en santé mentale (CMP) de Saint-Yrieix-la-Perche",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-87.fr/node/19757",
        "archive": "https://web.archive.org/web/20261221115534id_/https://annuaire.dac-87.fr/node/19757",
        "pinned": "archive",
        "sha256": "e286298457bcf5fb143bd451d5456324688edfbf167db0d77d1e5b000e638972",
        "file": "dac87-centre-proximite-saint-yrieix-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 64 (Dispositif d'appui à la coordination des Pyrénées-Atlantiques),
    # CH de la Côte Basque child CMP cards, archived by Save Page Now. No sector
    # code: each CMPEA gets the ANAP sector of its commune (64I03). FINESS units kept (keep_finess).
    "dac64-cmpea-bayonne": {
        "name": "Fiche « CMPEA de Bayonne » de l'annuaire du DAC 64, décembre 2026",
        "title": "Annuaire DAC 64, CMPEA de Bayonne",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-64.fr/node/30675",
        "archive": "https://web.archive.org/web/20261221115610id_/https://annuaire.dac-64.fr/node/30675",
        "pinned": "archive",
        "sha256": "290bf65723992d039b288b044e6a2c0a069349d1a0beda74adeaf6abac8b59e1",
        "file": "dac64-cmpea-bayonne-2026.html",
        "keep_finess": True,
    },
    "dac64-cmpea-saint-jean-pied-de-port": {
        "name": "Fiche « CMPEA de Saint-Jean-Pied-de-Port / Garazi » de l'annuaire du DAC 64, décembre 2026",
        "title": "Annuaire DAC 64, CMPEA de Saint-Jean-Pied-de-Port / Garazi",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-64.fr/node/30674",
        "archive": "https://web.archive.org/web/20261221115644id_/https://annuaire.dac-64.fr/node/30674",
        "pinned": "archive",
        "sha256": "1396c9fcae389099e41def548e6029859fc90da7b05a38647901165d65fc6845",
        "file": "dac64-cmpea-saint-jean-pied-de-port-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 86 (Dispositif d'appui à la coordination de la Vienne),
    # CH Henri Laborit child CMP cards, archived by Save Page Now. No sector code:
    # Châtellerault gets the ANAP sector of its commune (86I01); the two Poitiers
    # CMPEA list communes of 86I01 and 86I02. FINESS units kept (keep_finess).
    "dac86-cmp-enfants-chatellerault": {
        "name": "Fiche « CMP pour enfants de Châtellerault » de l'annuaire du DAC 86, décembre 2026",
        "title": "Annuaire DAC 86, CMP pour enfants de Châtellerault",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-86.fr/node/12722",
        "archive": "https://web.archive.org/web/20261221115800id_/https://annuaire.dac-86.fr/node/12722",
        "pinned": "archive",
        "sha256": "30aace683dad93b2bc95814e290648ffd606db234cb715cd0c3b79762be5ad72",
        "file": "dac86-cmp-enfants-chatellerault-2026.html",
        "keep_finess": True,
    },
    "dac86-cmpea-martin-luther-king": {
        "name": "Fiche « CMPEA Martin Luther King » de l'annuaire du DAC 86, décembre 2026",
        "title": "Annuaire DAC 86, CMPEA Martin Luther King",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-86.fr/node/12635",
        "archive": "https://web.archive.org/web/20261221115840id_/https://annuaire.dac-86.fr/node/12635",
        "pinned": "archive",
        "sha256": "d30917a5fddc6f5ab3ea49d8a792264057ed73477ea4b70c146d9f3c416a7d15",
        "file": "dac86-cmpea-martin-luther-king-2026.html",
        "keep_finess": True,
    },
    "dac86-cmpea-pre-medard": {
        "name": "Fiche « CMPEA Pré Médard » de l'annuaire du DAC 86, décembre 2026",
        "title": "Annuaire DAC 86, CMPEA Pré Médard",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-86.fr/node/12633",
        "archive": "https://web.archive.org/web/20261221115921id_/https://annuaire.dac-86.fr/node/12633",
        "pinned": "archive",
        "sha256": "c32b9aa60f99a8499f288f49f34bb3bf907a83ac17fd8fb771218d1093e5eed9",
        "file": "dac86-cmpea-pre-medard-2026.html",
        "keep_finess": True,
    },
    # Annuaire of the DAC 47 (Dispositif d'appui à la coordination du Lot-et-Garonne),
    # CHD La Candélie card of the Les Jardins de Capel CMP and day hospital in Bias,
    # archived by Save Page Now. No sector code: ANAP sector of its commune (47G04).
    # FINESS units kept (keep_finess).
    "dac47-cmp-hdj-jardins-de-capel": {
        "name": "Fiche « CMP hôpital de jour Les Jardins de Capel » de l'annuaire du DAC 47, décembre 2026",
        "title": "Annuaire DAC 47, CMP hôpital de jour Les Jardins de Capel",
        "edition": "décembre 2026",
        "url": "https://annuaire.dac-47.fr/node/19919",
        "archive": "https://web.archive.org/web/20261221120204id_/https://annuaire.dac-47.fr/node/19919",
        "pinned": "archive",
        "sha256": "ba2096c298681e9e6fb1330995d123bd970fb6c3d1d303724c0d9d7b8b09530f",
        "file": "dac47-cmp-hdj-jardins-de-capel-2026.html",
        "keep_finess": True,
    },
    # Annuaire des établissements of the Fédération hospitalière de France (fiches updated
    # November 2026), CH de Saint-Nazaire structures, archived by Save Page Now. The CH
    # numbers its adult sectors 1 to 3 (Brière, Presqu'île, Estuaire Côte de Jade):
    # ANAP sector of each structure's commune. FINESS units kept (keep_finess).
    "fhf-ch-st-nazaire-cattp-secteur-1": {
        "name": "Fiche « CATTP adultes Secteur 1 Saint-Nazaire La Brière » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CATTP adultes Secteur 1 Saint-Nazaire La Brière",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment2662",
        "archive": "https://web.archive.org/web/20261221120800id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment2662",
        "pinned": "archive",
        "sha256": "90f2a80c01d8719d9f278e710cb5dc45cdc0cd53ca6845e41d2fcf5dfd7a131a",
        "file": "fhf-ch-st-nazaire-cattp-secteur-1-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cmp-secteur-2": {
        "name": "Fiche « CMP adultes Secteur 2 Saint-Nazaire Presqu'île » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP adultes Secteur 2 Saint-Nazaire Presqu'île",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment1207",
        "archive": "https://web.archive.org/web/20261221120824id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment1207",
        "pinned": "archive",
        "sha256": "9bac246b230c2ea52f7411e6ef16999c67cac97a664c24d7be9e1458651ca0d9",
        "file": "fhf-ch-st-nazaire-cmp-secteur-2-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cattp-secteur-2": {
        "name": "Fiche « CATTP adultes Secteur 2 Saint-Nazaire Presqu'île » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CATTP adultes Secteur 2 Saint-Nazaire Presqu'île",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment10840",
        "archive": "https://web.archive.org/web/20261221120852id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment10840",
        "pinned": "archive",
        "sha256": "f1b63149883694c5cf96290a0cc19711e90a5db33bfdc4525692ee0a8417ac9c",
        "file": "fhf-ch-st-nazaire-cattp-secteur-2-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cmp-secteur-3": {
        "name": "Fiche « CMP adultes Secteur 3 Estuaire Côte de Jade » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP adultes Secteur 3 Estuaire Côte de Jade",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment2661",
        "archive": "https://web.archive.org/web/20261221120937id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment2661",
        "pinned": "archive",
        "sha256": "ef5b6bc79f011b9a8763f84654db94febcd9d62208945107f01ea9441b207ce6",
        "file": "fhf-ch-st-nazaire-cmp-secteur-3-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cattp-secteur-3": {
        "name": "Fiche « CATTP adultes Secteur 3 Estuaire Côte de Jade » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CATTP adultes Secteur 3 Estuaire Côte de Jade",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment10841",
        "archive": "https://web.archive.org/web/20261221121007id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment10841",
        "pinned": "archive",
        "sha256": "2a5180624ffb3bbc7bd0030d730f8cae2b97ffc457841be22657460766f40759",
        "file": "fhf-ch-st-nazaire-cattp-secteur-3-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cmp-enfants-pays-blanc": {
        "name": "Fiche « CMP enfants du Pays Blanc » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP enfants du Pays Blanc",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment1208",
        "archive": "https://web.archive.org/web/20261221121035id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment1208",
        "pinned": "archive",
        "sha256": "fd31d29f54a75f94c98400e6ea8ba8e85638730f77f70ea70d3d967bbf0bdb75",
        "file": "fhf-ch-st-nazaire-cmp-enfants-pays-blanc-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cmp-enfants-pays-de-retz": {
        "name": "Fiche « CMP enfants du Pays de Retz » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP enfants du Pays de Retz",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment10842",
        "archive": "https://web.archive.org/web/20261221121108id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment10842",
        "pinned": "archive",
        "sha256": "b17b950362914ffa37446a2363eac609b8c2738af7ae81f15b517f9c36ae48ea",
        "file": "fhf-ch-st-nazaire-cmp-enfants-pays-de-retz-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-st-nazaire-cmp-enfants-saint-nazaire": {
        "name": "Fiche « CMP enfants de Saint-Nazaire » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP enfants de Saint-Nazaire",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment8622",
        "archive": "https://web.archive.org/web/20261221121146id_/https://etablissements.fhf.fr/annuaire/establishment/structure1118-establishment8622",
        "pinned": "archive",
        "sha256": "fc3ba06ea564a8ed198de651301acd7e661e3cd2a81303d2baeb859a3bb34c67",
        "file": "fhf-ch-st-nazaire-cmp-enfants-saint-nazaire-2026.html",
        "keep_finess": True,
    },
    # Annuaire des établissements of the Fédération hospitalière de France (fiches updated
    # July 2026), CH Valvert structures, archived by Save Page Now. ANAP sector of each
    # structure's commune. FINESS units kept (keep_finess).
    "fhf-ch-valvert-cmp-aubagne": {
        "name": "Fiche « CMP adultes d'Aubagne » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP adultes d'Aubagne",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure283-establishment7407",
        "archive": "https://web.archive.org/web/20261221121400id_/https://etablissements.fhf.fr/annuaire/establishment/structure283-establishment7407",
        "pinned": "archive",
        "sha256": "343e7924f924802c27f7791e783149fc651f34eb2afbdfdcfef6c7529ea4eb58",
        "file": "fhf-ch-valvert-cmp-aubagne-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-valvert-cmp-enfants-la-ciotat": {
        "name": "Fiche « CMP enfants de La Ciotat » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP enfants de La Ciotat",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure283-establishment7410",
        "archive": "https://web.archive.org/web/20261221121425id_/https://etablissements.fhf.fr/annuaire/establishment/structure283-establishment7410",
        "pinned": "archive",
        "sha256": "7561927d24df3d2d53ceaa76e71876b533961a6baebe579e91db1dbc6095b378",
        "file": "fhf-ch-valvert-cmp-enfants-la-ciotat-2026.html",
        "keep_finess": True,
    },
    # Annuaire des établissements of the Fédération hospitalière de France (fiches updated
    # December 2026), CH de Martigues CMPs, archived by Save Page Now. The fiches do not say
    # adults or children: each CMP goes to the ANAP adult sector of its commune and to 13I10,
    # like FINESS. FINESS units kept (keep_finess).
    "fhf-ch-martigues-cmp-marignane": {
        "name": "Fiche « CMP de Marignane » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP de Marignane",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment422",
        "archive": "https://web.archive.org/web/20261221121814id_/https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment422",
        "pinned": "archive",
        "sha256": "bcf71699ef6253b6dd05fd3611338452a1295315a3bf0d3f72a74add83e019be",
        "file": "fhf-ch-martigues-cmp-marignane-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-martigues-cmp-martigues-ziem": {
        "name": "Fiche « CMP Ziem de Martigues » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP Ziem de Martigues",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment426",
        "archive": "https://web.archive.org/web/20261221121837id_/https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment426",
        "pinned": "archive",
        "sha256": "c03f18a9ff68c20e2e5d2f7de6107ca1976b78a822d241b7b9f8f688b2fb3e70",
        "file": "fhf-ch-martigues-cmp-martigues-ziem-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-martigues-cmp-istres": {
        "name": "Fiche « CMP Les Heures Claires d'Istres » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP Les Heures Claires d'Istres",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment421",
        "archive": "https://web.archive.org/web/20261221121741id_/https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment421",
        "pinned": "archive",
        "sha256": "789da59b966e74b01a900e5ee90f486a80dc98753a52b35cf1583fee4f85ef5d",
        "file": "fhf-ch-martigues-cmp-istres-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-martigues-cmp-fos": {
        "name": "Fiche « CMP de Fos-sur-Mer » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP de Fos-sur-Mer",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment420",
        "archive": "https://web.archive.org/web/20261221121715id_/https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment420",
        "pinned": "archive",
        "sha256": "21786fcfa42003caf3668ebde07ae8a90868b4d0042f1a25a43b17774fa278b8",
        "file": "fhf-ch-martigues-cmp-fos-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-martigues-cmp-port-de-bouc": {
        "name": "Fiche « CMP de Port-de-Bouc » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP de Port-de-Bouc",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment428",
        "archive": "https://web.archive.org/web/20261221121903id_/https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment428",
        "pinned": "archive",
        "sha256": "b1b53d6efe50f597380e27264d5a5ee4698d6e2572ac798a2eefa84ea7e04170",
        "file": "fhf-ch-martigues-cmp-port-de-bouc-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-martigues-cmp-port-saint-louis": {
        "name": "Fiche « CMP de Port-Saint-Louis-du-Rhône » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP de Port-Saint-Louis-du-Rhône",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment8117",
        "archive": "https://web.archive.org/web/20261221121927id_/https://etablissements.fhf.fr/annuaire/establishment/structure299-establishment8117",
        "pinned": "archive",
        "sha256": "b9d815d5bcd4d5b30d2833906799ddd490c9f2936fe0c628eea1bc192cfb9937",
        "file": "fhf-ch-martigues-cmp-port-saint-louis-2026.html",
        "keep_finess": True,
    },
    # CMP Fécamp page of the Groupe Hospitalier du Havre child psychiatry service (page
    # updated April 2021, Wayback capture August 2026). It gives no sector code: Fécamp is
    # in child sector 76I07 at the ANAP. FINESS units kept (keep_finess).
    "ghh-cmp-fecamp": {
        "name": "Page « CMP Fécamp », Groupe Hospitalier du Havre, avril 2021",
        "title": "Groupe Hospitalier du Havre, CMP Fécamp",
        "edition": "avril 2021",
        "url": "https://www.ch-havre.fr/notre-offre-de-soins/service/pedopsychiatrie-universitaire/cmp-fecamp/",
        "archive": "https://web.archive.org/web/20260807211832id_/https://www.ch-havre.fr/notre-offre-de-soins/service/pedopsychiatrie-universitaire/cmp-fecamp/",
        "pinned": "archive",
        "sha256": "3f9b250b467c55cd1153f2627f4ddfc12d817b3dcc14d4b54bf7dc786dd1bc47",
        "file": "ghh-cmp-fecamp-2026.html",
        "keep_finess": True,
    },
    # Adult and child psychiatry pages of the GHT Caux Maritime (CH de Dieppe), Wayback
    # captures of June 2026 and October 2025. The adult page names sectors 11 and 12 without
    # their codes, so each CMP gets the ANAP sector of its commune (Dieppe and
    # Saint-Valery-en-Caux 76G11, Eu 76G12, all 76I04 for children). The Dieppe adult CMP team
    # sits at the Pollet day centre. FINESS units kept (keep_finess).
    "ght-caux-psychiatrie-adulte": {
        "name": "Page « Psychiatrie adulte », GHT Caux Maritime (CH de Dieppe), juin 2026",
        "title": "GHT Caux Maritime, psychiatrie adulte",
        "edition": "juin 2026",
        "url": "https://ght-caux-maritime.fr/offre-de-soins/sante-mentale/psychiatrie-adulte-secteur-11/",
        "archive": "https://web.archive.org/web/20260613085049id_/https://ght-caux-maritime.fr/offre-de-soins/sante-mentale/psychiatrie-adulte-secteur-11/",
        "pinned": "archive",
        "sha256": "bfab53bb44939625a98f0fe8e1551dafcbc9861eee9af4ef88e4fca137311d31",
        "file": "ght-caux-psychiatrie-adulte-2026.html",
        "keep_finess": True,
    },
    "ght-caux-psychiatrie-enfant": {
        "name": "Page « Psychiatrie enfant et adolescent », GHT Caux Maritime (CH de Dieppe), octobre 2025",
        "title": "GHT Caux Maritime, psychiatrie enfant et adolescent",
        "edition": "octobre 2025",
        "url": "https://ght-caux-maritime.fr/offre-de-soins/sante-mentale/psychiatrie-enfant-adolescent/",
        "archive": "https://web.archive.org/web/20251028032601id_/https://ght-caux-maritime.fr/offre-de-soins/sante-mentale/psychiatrie-enfant-adolescent/",
        "pinned": "archive",
        "sha256": "e6b5bf45940b2dcbb8fa612de39e4c21e6158c781e88abf1bd6f69888c5f215b",
        "file": "ght-caux-psychiatrie-enfant-2025.html",
        "keep_finess": True,
    },
    # Sarthe, Le Mans. EPSM de la Sarthe CMP pages for the three adult CMPs of Le
    # Mans. Oyon and Helene Chaigneau name their sector (Sect.1, Sect.3); Pradier and
    # the second sector of Oyon (6) come from the 2023 ARS mental health directory of
    # the Sarthe, which numbers sectors like the ANAP map. Web pages.
    "epsm-sarthe-cmp-oyon-le-mans": {
        "name": "EPSM de la Sarthe",
        "title": "CMP Oyon +de 18 ans . Sect.1 . Le Mans",
        "edition": "mai 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-oyon-le-mans/",
        "archive": "https://web.archive.org/web/20260509165520id_/https://epsm-sarthe.fr/structures/cmp-oyon-le-mans/",
        "pinned": "archive",
        "sha256": "ddd88d3adfc70294c82f4d39907e20f5fbd094e3b9ac1a0cc297e92ab132b73a",
        "file": "epsm-sarthe-cmp-oyon-le-mans-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-james-pradier-le-mans": {
        "name": "EPSM de la Sarthe",
        "title": "CMP James Pradier +de 18 ans . Le Mans",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-james-pradier-le-mans/",
        "archive": "https://web.archive.org/web/20260816072839id_/https://epsm-sarthe.fr/structures/cmp-james-pradier-le-mans/",
        "pinned": "archive",
        "sha256": "b97a88597f57c2993889bfa1db3fac42806f385fc0de150b768adc9210ec23c9",
        "file": "epsm-sarthe-cmp-james-pradier-le-mans-2026.html",
        "keep_finess": True,
    },
    "epsm-sarthe-cmp-helene-chaigneau-le-mans": {
        "name": "EPSM de la Sarthe",
        "title": "CMP Hélène Chaigneau +de 18 ans . Sect.3 . Le Mans",
        "edition": "août 2026",
        "url": "https://epsm-sarthe.fr/structures/cmp-helene-chaigneau-le-mans/",
        "archive": "https://web.archive.org/web/20260816071032id_/https://epsm-sarthe.fr/structures/cmp-helene-chaigneau-le-mans/",
        "pinned": "archive",
        "sha256": "852b3eb835c8daa3bc97a6da72d8e3c9c4ce68d795c7460f64f87968823969d5",
        "file": "epsm-sarthe-cmp-helene-chaigneau-le-mans-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-le-parc-secteur-13g16": {
        "name": "Fiche « CMP Le Parc » (13G16), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Le Parc (13G16)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-le-parc-chs-edouard-toulouse/cmp-le-parc-secteur-13g16",
        "archive": "https://web.archive.org/web/20261220110834id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-le-parc-chs-edouard-toulouse/cmp-le-parc-secteur-13g16",
        "pinned": "archive",
        "sha256": "77050ba97fa7ff8b77b55097fb68c1573c3a7d938140f673df774885b15bf7d6",
        "file": "sante-fr-cmp-le-parc-secteur-13g16-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-fleurance-32i01": {
        "name": "Fiche « CMP infanto-juvénile de Fleurance » (32I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile de Fleurance (32I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/fleurance/ch-gers-psychiatrie-infanto-juvenile-cmp-fleurance/cmp-infanto-juvenile-fleurance-32i01",
        "archive": "https://web.archive.org/web/20261220112832id_/https://www.sante.fr/centre-medico-psychologique-cmp/fleurance/ch-gers-psychiatrie-infanto-juvenile-cmp-fleurance/cmp-infanto-juvenile-fleurance-32i01",
        "pinned": "archive",
        "sha256": "373d0bf5ac7e2b28848689c02e21e1663bd6e56443f1e3b570278885e1cde235",
        "file": "sante-fr-cmp-infanto-juvenile-fleurance-32i01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages of the CH Gérard Marchant CMPs outside Toulouse, with the
    # sector code in their title: they come after the Toulouse CMP of the 2018
    # leaflet, which the sector keeps citing (append). First phone of each page.
    "sante-fr-cmp-adulte-muret-31g01": {
        "name": "Fiche « CMP adulte de Muret » (31G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Muret (31G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/muret/ch-marchant-psychiatrie-adulte-cmp-cattp-muret/cmp-adulte-muret-31g01",
        "archive": "https://web.archive.org/web/20261221095609id_/https://www.sante.fr/centre-medico-psychologique-cmp/muret/ch-marchant-psychiatrie-adulte-cmp-cattp-muret/cmp-adulte-muret-31g01",
        "pinned": "archive",
        "sha256": "8aea1a86dde26c1babd61b16c1d97491b2468e585a7dc07150c71eb4fd222cea",
        "file": "sante-fr-cmp-adulte-muret-31g01-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-carbonne-31g02": {
        "name": "Fiche « CMP adulte de Carbonne » (31G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Carbonne (31G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/carbonne/ch-marchant-psychiatrie-adulte-cmp-cattp-carbonne/cmp-adulte-carbonne-31g02",
        "archive": "https://web.archive.org/web/20261221095454id_/https://www.sante.fr/centre-medico-psychologique-cmp/carbonne/ch-marchant-psychiatrie-adulte-cmp-cattp-carbonne/cmp-adulte-carbonne-31g02",
        "pinned": "archive",
        "sha256": "d4e3e5049253518830cf4c8109717d2c3dcd09152eae32f74a1d16bae1def271",
        "file": "sante-fr-cmp-adulte-carbonne-31g02-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-nailloux-31g04": {
        "name": "Fiche « CMP adulte de Nailloux » (31G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Nailloux (31G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/nailloux/ch-marchant-psychiatrie-adulte-cmp-cattp-nailloux/cmp-adulte-nailloux-31g04",
        "archive": "https://web.archive.org/web/20261221095647id_/https://www.sante.fr/centre-medico-psychologique-cmp/nailloux/ch-marchant-psychiatrie-adulte-cmp-cattp-nailloux/cmp-adulte-nailloux-31g04",
        "pinned": "archive",
        "sha256": "45668e3f14d34640555f40070521a816065d89d2bb985df6654f4a3fc0670d81",
        "file": "sante-fr-cmp-adulte-nailloux-31g04-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-colomiers-31g06": {
        "name": "Fiche « CMP adulte de Colomiers » (31G06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Colomiers (31G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/colomiers/ch-marchant-psychiatrie-adulte-cmp-cattp-colomiers/cmp-adulte-colomiers-31g06",
        "archive": "https://web.archive.org/web/20261221095531id_/https://www.sante.fr/centre-medico-psychologique-cmp/colomiers/ch-marchant-psychiatrie-adulte-cmp-cattp-colomiers/cmp-adulte-colomiers-31g06",
        "pinned": "archive",
        "sha256": "acce6f04c6544addaac1a3474e61eabdaff78af76d5a5f170e9905a42bb0f722",
        "file": "sante-fr-cmp-adulte-colomiers-31g06-2026.html",
        "append": True,
    },
    # Santé.fr (ROR) pages of CMPs of the Hauts-de-Seine, with the sector code in
    # their URL, archived in 2026: each goes first in its sector of the 2018
    # Psycom guide and replaces the guide's copy of the same CMP, the other
    # structures of the guide staying listed (first). First phone of each page.
    "sante-fr-cmp-adultes-jean-jaures-92g01": {
        "name": "Fiche « CMP adultes Jean-Jaurès » (92G01), Santé.fr, mai 2026",
        "title": "Santé.fr, CMP adultes Jean-Jaurès (92G01)",
        "edition": "mai 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-cattp-adultes-jean-jaures-92g01/cmp-adultes-jean-jaures-92g01",
        "archive": "https://web.archive.org/web/20260521211121id_/https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-cattp-adultes-jean-jaures-92g01/cmp-adultes-jean-jaures-92g01",
        "pinned": "archive",
        "sha256": "0b44a03447404c98ced6f35af497b484b51d1f84d5685ea2dc482744c28488f5",
        "file": "sante-fr-cmp-adultes-jean-jaures-92g01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-adultes-la-croix-rouge-92g01": {
        "name": "Fiche « CMP adultes La Croix Rouge » (92G01), Santé.fr, mai 2026",
        "title": "Santé.fr, CMP adultes La Croix Rouge (92G01)",
        "edition": "mai 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/villeneuve-la-garenne/cmp-adultes-la-croix-rouge-92g01/cmp-adultes-la-croix-rouge-92g01",
        "archive": "https://web.archive.org/web/20260510060306id_/https://www.sante.fr/centre-medico-psychologique-cmp/villeneuve-la-garenne/cmp-adultes-la-croix-rouge-92g01/cmp-adultes-la-croix-rouge-92g01",
        "pinned": "archive",
        "sha256": "981184e4b91b7fb24fd8bc1770a691893518d789d9951c1eed572344f6faa754",
        "file": "sante-fr-cmp-adultes-la-croix-rouge-92g01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-adultes-jacinthe-92g02": {
        "name": "Fiche « CMP adultes Jacinthe » (92G02), Santé.fr, mai 2026",
        "title": "Santé.fr, CMP adultes Jacinthe (92G02)",
        "edition": "mai 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/asnieres-sur-seine/cmp-adultes-jacinthe-92g02/cmp-adultes-jacinthe-92g02",
        "archive": "https://web.archive.org/web/20260510173725id_/https://www.sante.fr/centre-medico-psychologique-cmp/asnieres-sur-seine/cmp-adultes-jacinthe-92g02/cmp-adultes-jacinthe-92g02",
        "pinned": "archive",
        "sha256": "65f3a01555f94d718695aad6f289412824a131732aea4efe8c09083355397828",
        "file": "sante-fr-cmp-adultes-jacinthe-92g02-2026.html",
        "first": True,
    },
    "sante-fr-cmp-61g03-ch-flers-61g03": {
        "name": "Fiche « CMP de Flers » (61G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP de Flers (61G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/flers/cmp-61g03-ch-flers",
        "archive": "https://web.archive.org/web/20261221092903id_/https://www.sante.fr/centre-medico-psychologique-cmp/flers/cmp-61g03-ch-flers",
        "pinned": "archive",
        "sha256": "e431afa8e3f74ae20a684d8a14ba039ae31eead0dfdd13c37f09fb1e905fcae4",
        "file": "sante-fr-cmp-61g03-ch-flers-61g03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-mortagne-61g04-cpo-alencon-61g04": {
        "name": "Fiche « CMP de Mortagne-au-Perche » (61G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP de Mortagne-au-Perche (61G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/mortagne-au-perche/cmp-mortagne-61g04-cpo-alencon",
        "archive": "https://web.archive.org/web/20261221092937id_/https://www.sante.fr/centre-medico-psychologique-cmp/mortagne-au-perche/cmp-mortagne-61g04-cpo-alencon",
        "pinned": "archive",
        "sha256": "97e41828126c74ca6bb9c636e27cb08d42a10a6fbcc4ebd6f82e35bf7737c3cc",
        "file": "sante-fr-cmp-mortagne-61g04-cpo-alencon-61g04-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-61i01-cpo-alencon-61i01": {
        "name": "Fiche « CMP enfants d'Alençon » (61I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants d'Alençon (61I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/alencon/cmp-61i01-cpo-alencon",
        "archive": "https://web.archive.org/web/20261221093012id_/https://www.sante.fr/centre-medico-psychologique-cmp/alencon/cmp-61i01-cpo-alencon",
        "pinned": "archive",
        "sha256": "c44654cb447444c4d62dec169c825b95a8e4e16d0e770da998a1516f7add7da5",
        "file": "sante-fr-cmp-61i01-cpo-alencon-61i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-argentan-61i02-cpo-alencon-61i02": {
        "name": "Fiche « CMP enfants d'Argentan » (61I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants d'Argentan (61I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/argentan/cmp-argentan-61i02-cpo-alencon",
        "archive": "https://web.archive.org/web/20261221093048id_/https://www.sante.fr/centre-medico-psychologique-cmp/argentan/cmp-argentan-61i02-cpo-alencon",
        "pinned": "archive",
        "sha256": "1b106885a6fc944277120531db3a98fd0304046b77e41f5e33001c4d5efd6393",
        "file": "sante-fr-cmp-argentan-61i02-cpo-alencon-61i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-regain-secteur-13g18": {
        "name": "Fiche « CMP Regain » (13G18), Santé.fr, avril 2026",
        "title": "Santé.fr, CMP Regain (13G18)",
        "edition": "avril 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/aix-en-provence/chs-montperrin-aix-en-pce/cmp-regain-secteur-13g18",
        "archive": "https://web.archive.org/web/20260410151400id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/aix-en-provence/chs-montperrin-aix-en-pce/cmp-regain-secteur-13g18",
        "pinned": "archive",
        "sha256": "332fd74d8d48dc9aa734d6ed3ff1b1d624b0ace199398a3ca4434de71b6be581",
        "file": "sante-fr-cmp-regain-secteur-13g18-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) page of the CHU Toulouse CMP La Grave, sector code in its title: it confirms the CMP of the 2018 leaflet, which stays listed and now cites the fiche (append).
    "sante-fr-cmp-adultes-la-grave-31g07": {
        "name": "Fiche « CMP adultes La Grave » (31G07), Santé.fr, septembre 2026",
        "title": "Santé.fr, CMP adultes La Grave (31G07)",
        "edition": "septembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-regional-chr/toulouse/chu-toulouse-hopital-la-grave/cmp-adultes-la-grave-31g07",
        "archive": "https://web.archive.org/web/20260906000726id_/https://www.sante.fr/centre-hospitalier-regional-chr/toulouse/chu-toulouse-hopital-la-grave/cmp-adultes-la-grave-31g07",
        "pinned": "archive",
        "sha256": "ce9113b9a3f9a1719935adaf59bf175847ce39d8168b46c972cad6ea090aa5a7",
        "file": "sante-fr-cmp-adultes-la-grave-31g07-2026.html",
        "append": True,
    },
    # Santé.fr (ROR) pages of the CH Gérard Marchant CMPs in Toulouse, sector code in their title: each confirms the CMP the 2018 leaflet gives its sector, which stays listed, cites the fiche and gains its phone (append). First phone of each page (the second is the switchboard).
    "sante-fr-cmp-adulte-toulouse-31g02": {
        "name": "Fiche « CMP adulte Arènes (secteur 2) » (31G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Arènes (secteur 2) (31G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-s2-arenes-toulouse/cmp-adulte-toulouse-31g02",
        "archive": "https://web.archive.org/web/20261221100109id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-s2-arenes-toulouse/cmp-adulte-toulouse-31g02",
        "pinned": "archive",
        "sha256": "4e851480c5573f3a3af5348250458d722412d8c8ce3d2d8694b3b3d70239bf6e",
        "file": "sante-fr-cmp-adulte-toulouse-31g02-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-toulouse-31g03": {
        "name": "Fiche « CMP adulte Pont des Minimes » (31G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Pont des Minimes (31G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-pont-minimes-toulouse/cmp-adulte-toulouse-31g03",
        "archive": "https://web.archive.org/web/20261221095915id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-pont-minimes-toulouse/cmp-adulte-toulouse-31g03",
        "pinned": "archive",
        "sha256": "51492ab4497a3d867eccb5e4b5e8b10ae801a62bcd5f04f7f1e13020901e8f87",
        "file": "sante-fr-cmp-adulte-toulouse-31g03-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-toulouse-31g04": {
        "name": "Fiche « CMP adulte Port Saint-Sauveur » (31G04), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Port Saint-Sauveur (31G04)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-equipe-mobile-port-saint-sauveur-toulouse/cmp-adulte-toulouse-31g04",
        "archive": "https://web.archive.org/web/20261221095757id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-equipe-mobile-port-saint-sauveur-toulouse/cmp-adulte-toulouse-31g04",
        "pinned": "archive",
        "sha256": "560c6c683fa3ac232874b82be1024c34fdfd847aded9e96151b46bf2cfb3bf38",
        "file": "sante-fr-cmp-adulte-toulouse-31g04-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-toulouse-31g05": {
        "name": "Fiche « CMP adulte Saint-Michel » (31G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Saint-Michel (31G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-st-michel-toulouse/cmp-adulte-toulouse-31g05",
        "archive": "https://web.archive.org/web/20261221100031id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-st-michel-toulouse/cmp-adulte-toulouse-31g05",
        "pinned": "archive",
        "sha256": "3eb4528621e08beb0a6a811e6536b80371fb09810ebfea11cbacebc2841db124",
        "file": "sante-fr-cmp-adulte-toulouse-31g05-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-toulouse-31g06": {
        "name": "Fiche « CMP adulte Arènes (secteur 6) » (31G06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Arènes (secteur 6) (31G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-s6-arenes-toulouse/cmp-adulte-toulouse-31g06",
        "archive": "https://web.archive.org/web/20261221095953id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-s6-arenes-toulouse/cmp-adulte-toulouse-31g06",
        "pinned": "archive",
        "sha256": "45cb1c483659703652f9174488887e4b358c0b35a1202480c0444fabce0d1034",
        "file": "sante-fr-cmp-adulte-toulouse-31g06-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-toulouse-31g08": {
        "name": "Fiche « CMP adulte Marengo » (31G08), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Marengo (31G08)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-marengo-toulouse/cmp-adulte-toulouse-31g08",
        "archive": "https://web.archive.org/web/20261221095837id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-marengo-toulouse/cmp-adulte-toulouse-31g08",
        "pinned": "archive",
        "sha256": "d6d525c5df7cd7d0482fe185ed511f4521a63240550d2a5ba68f99faf5058004",
        "file": "sante-fr-cmp-adulte-toulouse-31g08-2026.html",
        "append": True,
    },
    # Santé.fr (ROR) page of CH Gérard Marchant CMP Villa Albert, sector code 31G01 in title: confirms the 2018 leaflet CMP, which stays listed and cites the fiche (append). Second phone on the page (05 61 43 77 77) is the Marchant switchboard, left out.
    "sante-fr-cmp-adulte-toulouse-31g01": {
        "name": "Fiche « CMP adulte Villa Albert » (31G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte Villa Albert (31G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-villa-albert-toulouse/cmp-adulte-toulouse-31g01",
        "archive": "https://web.archive.org/web/20261221092400id_/https://www.sante.fr/centre-medico-psychologique-cmp/toulouse/ch-marchant-psychiatrie-adulte-cmp-cattp-villa-albert-toulouse/cmp-adulte-toulouse-31g01",
        "pinned": "archive",
        "sha256": "0e6d19e20cdb52f55f38b475125a18bf7815bf1f9d3bf1eb55516de0da3e64f0",
        "file": "sante-fr-cmp-adulte-toulouse-31g01-2026.html",
        "append": True,
    },
    # Santé.fr (ROR) page of CH Bon Sauveur CMP Bégard, sector code 22G02 in title: confirms the 2020 Bon Sauveur page CMP, which stays listed and cites the fiche (append). Second phone (02 96 45 20 10) is the hospital switchboard, left out.
    "sante-fr-cmp-adulte-begard-22g02": {
        "name": "Fiche « CMP adulte Bégard » (22G02), Santé.fr, septembre 2026",
        "title": "Santé.fr, CMP adulte Bégard (22G02)",
        "edition": "septembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/begard/ch-bon-sauveur-begard/cmp-adulte-begard-22g02",
        "archive": "https://web.archive.org/web/20260904141037id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/begard/ch-bon-sauveur-begard/cmp-adulte-begard-22g02",
        "pinned": "archive",
        "sha256": "71120a74bab5e9715770ebf1e0131b82d83316a9d189c27420233024c4ab1ff0",
        "file": "sante-fr-cmp-adulte-begard-22g02-2026.html",
        "append": True,
    },
    # Santé.fr (ROR) page of the CMP of sector 94G12 (Ivry-sur-Seine, Hôpital Paul Brousse), sector code in its URL, archived December 2026: goes first in its sector of the 2018 Psycom guide and replaces the guide's copy of the same CMP, the other structures of the guide staying listed (first).
    "sante-fr-cmp-94g12": {
        "name": "Fiche « CMP 94G12 » (Ivry-sur-Seine), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP 94G12 (Ivry-sur-Seine)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/ivry-sur-seine/cmp-cattp-94g12/cmp-94g12",
        "archive": "https://web.archive.org/web/20261222121204id_/https://www.sante.fr/centre-medico-psychologique-cmp/ivry-sur-seine/cmp-cattp-94g12/cmp-94g12",
        "pinned": "archive",
        "sha256": "72de987382b32f64ff88a4f746dc09cfe1765cf87452c8063a7f9d8268d7e5d4",
        "file": "sante-fr-cmp-94g12-2026.html",
        "first": True,
    },
    # Santé.fr (ROR) page of the CHS de la Savoie CMP adultes Paul Bert, sector code 73G01 in title: adds the second Chambéry CMP of the sector next to Champagne.
    "sante-fr-cmp-adultes-chambery-paul-bert-secteur-chambery-73g01": {
        "name": "Fiche « CMP adultes Chambéry Paul Bert » (73G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Chambéry Paul Bert (73G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/chambery/cmp-adultes-paul-bert-chambery/cmp-adultes-chambery-paul-bert-secteur-chambery-73g01",
        "archive": "https://web.archive.org/web/20261222124121id_/https://www.sante.fr/centre-medico-psychologique-cmp/chambery/cmp-adultes-paul-bert-chambery/cmp-adultes-chambery-paul-bert-secteur-chambery-73g01",
        "pinned": "archive",
        "sha256": "bddd72df08a84291f2bcaa2d180602f8dbb7d212ae2bef3eb8139379de0e57c5",
        "file": "sante-fr-cmp-adultes-chambery-paul-bert-secteur-chambery-73g01-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire pages (updated 08/04/2026) of the CH de la Haute-Marne psychiatry units: no sector code, sector from the ANAP commune. First phone kept (second is the fax).
    "fhf-ch-haute-marne-jeanne-mance": {
        "name": "Fiche « Centre médical Jeanne Mance » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre médical Jeanne Mance (CH de la Haute-Marne)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1985",
        "archive": "https://web.archive.org/web/20261221122356id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1985",
        "pinned": "archive",
        "sha256": "f361bf41bb31e8256bcb2e406c23c2d65fe4e07ff115f22f69576175e9fbfb82",
        "file": "fhf-ch-haute-marne-jeanne-mance-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-maine-de-biran": {
        "name": "Fiche « Centre médical Maine de Biran » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre médical Maine de Biran (CH de la Haute-Marne)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1982",
        "archive": "https://web.archive.org/web/20261221122420id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1982",
        "pinned": "archive",
        "sha256": "8244594b8f5b7e80f2033a5f249a7060b53ccf9a732d31211be5038cd11960ab",
        "file": "fhf-ch-haute-marne-maine-de-biran-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-abbes-durand": {
        "name": "Fiche « Les Abbés Durand » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Les Abbés Durand (CH de la Haute-Marne)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment8748",
        "archive": "https://web.archive.org/web/20261221122510id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment8748",
        "pinned": "archive",
        "sha256": "fd9c329a5075fc0a99dc7836d4991ba562f37f16dbbcc21221acb6a821138286",
        "file": "fhf-ch-haute-marne-abbes-durand-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-point-du-jour": {
        "name": "Fiche « CMP Point du jour » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP Point du jour (CH de la Haute-Marne)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment7705",
        "archive": "https://web.archive.org/web/20261222124645id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment7705",
        "pinned": "archive",
        "sha256": "7b199b081bb45d5ceebcacd67cfcf785d7aa0cbb33a14963a3dcd86a680eeb55",
        "file": "fhf-ch-haute-marne-point-du-jour-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire pages (updated 08/04/2026) of the CH de la Haute-Marne child psychiatry units: 52I01 is the only child sector. First phone kept (second is the fax). FINESS units stay (keep_finess).
    "fhf-ch-haute-marne-alexis-juvet": {
        "name": "Fiche « Alexis Juvet, pédopsychiatrie (CMP, CATTP, HDJ), Chaumont » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Alexis Juvet, pédopsychiatrie (CMP, CATTP, HDJ), Chaumont",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1983",
        "archive": "https://web.archive.org/web/20261222124721id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1983",
        "pinned": "archive",
        "sha256": "27a06a8ad9815758407a1422fad3ece51e3b0183c6abfda0b3173d706f7b093b",
        "file": "fhf-ch-haute-marne-alexis-juvet-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-georges-heuyer": {
        "name": "Fiche « Georges Heuyer, pédopsychiatrie (CMP, HDJ, CATTP), Langres » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Georges Heuyer, pédopsychiatrie (CMP, HDJ, CATTP), Langres",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1986",
        "archive": "https://web.archive.org/web/20261222124756id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment1986",
        "pinned": "archive",
        "sha256": "214d8ca108943442f673c4c5c80f9613b221043aefc7777050efdaef54130c15",
        "file": "fhf-ch-haute-marne-georges-heuyer-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-la-recreation": {
        "name": "Fiche « La Récréation, pédopsychiatrie (CATTP, CMP, HDJ), Saint-Dizier » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, La Récréation, pédopsychiatrie (CATTP, CMP, HDJ), Saint-Dizier",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment7708",
        "archive": "https://web.archive.org/web/20261222124913id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment7708",
        "pinned": "archive",
        "sha256": "3d7fe50539ef2f6b44a082131ebe4092f11e4ccf66e11cfb4b926e2fcce8f464",
        "file": "fhf-ch-haute-marne-la-recreation-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-gabriel-pertat": {
        "name": "Fiche « Gabriel Pertat, pédopsychiatrie (CATTP, CMP, HDJ), Joinville » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Gabriel Pertat, pédopsychiatrie (CATTP, CMP, HDJ), Joinville",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment2003",
        "archive": "https://web.archive.org/web/20261222124833id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment2003",
        "pinned": "archive",
        "sha256": "d48290470ac46975fa32de0286ae4c57a0cc63706a7376232c25bc23b6efa042",
        "file": "fhf-ch-haute-marne-gabriel-pertat-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-haute-marne-jehanne-madame": {
        "name": "Fiche « Jehanne Madame, pédopsychiatrie (CATTP, CMP), Wassy » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Jehanne Madame, pédopsychiatrie (CATTP, CMP), Wassy",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment7710",
        "archive": "https://web.archive.org/web/20261222124950id_/https://etablissements.fhf.fr/annuaire/establishment/structure1327-establishment7710",
        "pinned": "archive",
        "sha256": "d8724a36d148f93de8d09fe4e50b18fb65ce629099fd21f6e0e91a9c0bd5a300",
        "file": "fhf-ch-haute-marne-jehanne-madame-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire pages (updated 08/04/2026) of the CH de Bar-le-Duc Fains-Véel adult CMPs: no sector code, sector from the ANAP commune (55G01). Ligny-en-Barrois left out: the page gives 22 place du Tripot where FINESS has 26 rue des Marronniers. FINESS units stay (keep_finess).
    "fhf-ch-bar-le-duc-cmp-cattp-adulte": {
        "name": "Fiche « CMP CATTP adulte Bar-le-Duc » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP CATTP adulte Bar-le-Duc",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1410-establishment12228",
        "archive": "https://web.archive.org/web/20261222125454id_/https://etablissements.fhf.fr/annuaire/establishment/structure1410-establishment12228",
        "pinned": "archive",
        "sha256": "555c208ac457fde53073c1cbc5a87677af6e2387930fe669237b2935ef89c11e",
        "file": "fhf-ch-bar-le-duc-cmp-cattp-adulte-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-bar-le-duc-cmp-adulte-saint-mihiel": {
        "name": "Fiche « CMP adulte Saint-Mihiel » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP adulte Saint-Mihiel",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1410-establishment12227",
        "archive": "https://web.archive.org/web/20261222125529id_/https://etablissements.fhf.fr/annuaire/establishment/structure1410-establishment12227",
        "pinned": "archive",
        "sha256": "80aa0223cc6eb8e5a76a8f00ea97ec9839824068ebf0a874900421320bf7352a",
        "file": "fhf-ch-bar-le-duc-cmp-adulte-saint-mihiel-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire pages (updated 10/06/2026) of the CH de Briey CMPs: no sector code, sector from the ANAP commune (Jarny 54G08, Longwy 54I03). First phone kept (second is the fax). FINESS units stay (keep_finess).
    "fhf-ch-briey-cmp-adultes-jarny": {
        "name": "Fiche « Centre médico-psychologique pour adultes de Jarny » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre médico-psychologique pour adultes de Jarny",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1387-establishment2522",
        "archive": "https://web.archive.org/web/20261222125641id_/https://etablissements.fhf.fr/annuaire/establishment/structure1387-establishment2522",
        "pinned": "archive",
        "sha256": "4dbd635d250c8dae1b57a0d398560d60d95e98a9d5424fd82b38c16d2353a25f",
        "file": "fhf-ch-briey-cmp-adultes-jarny-2026.html",
        "keep_finess": True,
    },
    "fhf-ch-briey-cmp-infantile-longwy": {
        "name": "Fiche « Centre médico-psychologique infantile de Longwy » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre médico-psychologique infantile de Longwy",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure1387-establishment3487",
        "archive": "https://web.archive.org/web/20261222125716id_/https://etablissements.fhf.fr/annuaire/establishment/structure1387-establishment3487",
        "pinned": "archive",
        "sha256": "aa4f90757fc283e45c6053a1ef1ff23d6fa6ce489e8c500effea98663f47c4f7",
        "file": "fhf-ch-briey-cmp-infantile-longwy-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire pages (updated October-November 2026) with the sector code in the unit name: CH des Pays de Morlaix CMPI of Le Folgoët (29I03), EPSM Finistère Sud child units of Quimperlé and Scaër (29I05). FINESS units stay (keep_finess).
    "fhf-ch-morlaix-cmpi-29i03": {
        "name": "Fiche « Centre médico-psychologique infantile, secteur 29I03, Le Folgoët » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre médico-psychologique infantile, secteur 29I03, Le Folgoët",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure667-establishment10986",
        "archive": "https://web.archive.org/web/20261222125030id_/https://etablissements.fhf.fr/annuaire/establishment/structure667-establishment10986",
        "pinned": "archive",
        "sha256": "f68905333c6c417e6a1d23c21626e295493cdf20ee1234d1116638e4911534b6",
        "file": "fhf-ch-morlaix-cmpi-29i03-2026.html",
        "keep_finess": True,
    },
    "fhf-epsm-finistere-sud-camp-quimperle": {
        "name": "Fiche « CAMP Quimperlé (pôle de psychiatrie de l'enfant et de l'adolescent, secteur 29I05) » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CAMP Quimperlé (pôle de psychiatrie de l'enfant et de l'adolescent, secteur 29I05)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure657-establishment2050",
        "archive": "https://web.archive.org/web/20261222125829id_/https://etablissements.fhf.fr/annuaire/establishment/structure657-establishment2050",
        "pinned": "archive",
        "sha256": "9297ebe42782d7af14d31fa0d61b4dcdfe6967011f98646ca3272ae6fac16afb",
        "file": "fhf-epsm-finistere-sud-camp-quimperle-2026.html",
        "keep_finess": True,
    },
    "fhf-epsm-finistere-sud-consultations-scaer": {
        "name": "Fiche « Centre de consultations de Scaër (pôle PEA, secteur 29I05) » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre de consultations de Scaër (pôle PEA, secteur 29I05)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure657-establishment7427",
        "archive": "https://web.archive.org/web/20261222125904id_/https://etablissements.fhf.fr/annuaire/establishment/structure657-establishment7427",
        "pinned": "archive",
        "sha256": "e005abe800846d59ae855a5d24826e1ffd370bd697428a91568096ebb729ba33",
        "file": "fhf-epsm-finistere-sud-consultations-scaer-2026.html",
        "keep_finess": True,
    },
    "fhf-epsm-finistere-sud-hj-quimperle": {
        "name": "Fiche « Hôpital de jour Tamm-Ha-Tamm Quimperlé (secteur 29I05) » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Hôpital de jour Tamm-Ha-Tamm Quimperlé (secteur 29I05)",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure657-establishment2058",
        "archive": "https://web.archive.org/web/20261222125939id_/https://etablissements.fhf.fr/annuaire/establishment/structure657-establishment2058",
        "pinned": "archive",
        "sha256": "61b35a66d316d045cb93331663f09b08e453b6b1429e65184a9dcb05c7d48918",
        "file": "fhf-epsm-finistere-sud-hj-quimperle-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire pages (updated 24/11/2026) of the EPSM de Vendée child units of Challans, Noirmoutier and L'Île-d'Yeu: no sector code, all three are FINESS units of 85I01, which they date. FINESS units stay (keep_finess).
    "fhf-epsm-vendee-cmp-cattp-hdj-challans": {
        "name": "Fiche « CMP CATTP Hôpital de jour Challans » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP CATTP Hôpital de jour Challans",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure2351-establishment11537",
        "archive": "https://web.archive.org/web/20261222125106id_/https://etablissements.fhf.fr/annuaire/establishment/structure2351-establishment11537",
        "pinned": "archive",
        "sha256": "103569e447a735469010d450c829ff348159a7020139fbf598b7c437fa7468a2",
        "file": "fhf-epsm-vendee-cmp-cattp-hdj-challans-2026.html",
        "keep_finess": True,
    },
    "fhf-epsm-vendee-cmp-noirmoutier": {
        "name": "Fiche « CMP Noirmoutier » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP Noirmoutier",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure2351-establishment11538",
        "archive": "https://web.archive.org/web/20261222125146id_/https://etablissements.fhf.fr/annuaire/establishment/structure2351-establishment11538",
        "pinned": "archive",
        "sha256": "7a268e3cc10b3c3f76428176555be186f2799b17288a8a61cb411d4ed752450b",
        "file": "fhf-epsm-vendee-cmp-noirmoutier-2026.html",
        "keep_finess": True,
    },
    "fhf-epsm-vendee-cmp-ile-d-yeu": {
        "name": "Fiche « CMP Île d'Yeu » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP Île d'Yeu",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure2351-establishment11539",
        "archive": "https://web.archive.org/web/20261222125227id_/https://etablissements.fhf.fr/annuaire/establishment/structure2351-establishment11539",
        "pinned": "archive",
        "sha256": "8618a56aa23c5f2bc4f59458dc2fa3a27d9fabefcd35b9413a40b2112a3c8c01",
        "file": "fhf-epsm-vendee-cmp-ile-d-yeu-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire page (updated 17/09/2026) of the CH Bélair CMP Millepertuis in Givet: no sector code, Givet is in 08G01 at the ANAP. First phone kept (second is the fax); it differs from the FINESS one. FINESS units stay (keep_finess).
    "fhf-ch-belair-millepertuis-givet": {
        "name": "Fiche « Centre médico-psychologique Millepertuis » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, Centre médico-psychologique Millepertuis",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure189-establishment247",
        "archive": "https://web.archive.org/web/20261222125303id_/https://etablissements.fhf.fr/annuaire/establishment/structure189-establishment247",
        "pinned": "archive",
        "sha256": "dc6016ef595a791b063403a3520917b501b8578d99da9c485d8fac3c7cac6b72",
        "file": "fhf-ch-belair-millepertuis-givet-2026.html",
        "keep_finess": True,
    },
    # Adult and child pages of the ESM Portes de l'Isère (Fondation Georges Boissel), updated
    # October 2026, archived by Save Page Now. Each unit card gives its sector code. Only the
    # Isère rhodanienne sectors (38G14, 38G15, 38I07) are taken, the Nord-Isère ones already
    # have Santé.fr pages. FINESS units kept (keep_finess).
    "esmpi-psychiatrie-adulte": {
        "name": "Page « Psychiatrie adulte », ESM Portes de l'Isère (Fondation Georges Boissel), octobre 2026",
        "title": "ESM Portes de l'Isère, psychiatrie adulte",
        "edition": "octobre 2026",
        "url": "https://esm.fondation-boissel.fr/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20261222131137id_/https://esm.fondation-boissel.fr/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "294a10c495702a38aa3bd68dcac911cfeb506cf4c7c5a643030cb338d05029b3",
        "file": "esmpi-psychiatrie-adulte-2026.html",
        "keep_finess": True,
    },
    "esmpi-enfants-adolescents": {
        "name": "Page « Périnatalité, enfants et adolescents », ESM Portes de l'Isère (Fondation Georges Boissel), octobre 2026",
        "title": "ESM Portes de l'Isère, périnatalité, enfants et adolescents",
        "edition": "octobre 2026",
        "url": "https://esm.fondation-boissel.fr/perinatalite-enfants-adolescents/",
        "archive": "https://web.archive.org/web/20261222131213id_/https://esm.fondation-boissel.fr/perinatalite-enfants-adolescents/",
        "pinned": "archive",
        "sha256": "752db936397266f03c0b7c65d9ddbeca93107831ac2987ccd738f2415bee8903",
        "file": "esmpi-enfants-adolescents-2026.html",
        "keep_finess": True,
    },
    # FHF annuaire page (updated 17/12/2026) of the CHI Haute-Comté adult CMP of Morteau: no sector code, Morteau is in 25G05 at the ANAP; the Santé.fr page of the day hospital at the same address says adults 18 to 65. FINESS units stay (keep_finess).
    "fhf-chi-hc-cmp-morteau": {
        "name": "Fiche « CMP Morteau » de l'annuaire des établissements de la FHF, décembre 2026",
        "title": "Annuaire FHF, CMP Morteau",
        "edition": "décembre 2026",
        "url": "https://etablissements.fhf.fr/annuaire/establishment/structure573-establishment12207",
        "archive": "https://web.archive.org/web/20261222133606id_/https://etablissements.fhf.fr/annuaire/establishment/structure573-establishment12207",
        "pinned": "archive",
        "sha256": "c3fc0937f44254646325155f80597676729cf6cd585a74ab3e98b35e1e3be15a",
        "file": "fhf-chi-hc-cmp-morteau-2026.html",
        "keep_finess": True,
    },
    # Indre-et-Loire. Result of the CHRU de Tours psychiatric sectorisation lookup
    # for the commune of Saint-Pierre-des-Corps (a commune of 37G01 only in the ANAP
    # map): Psychiatrie A, CMP in Chambray-les-Tours. Saint-Avertin and Montlouis give
    # the same answer; Chambray and Joue go to Psychiatrie B (37G04). Web page.
    "chu-tours-sectorisation-saint-pierre-des-corps": {
        "name": "Sectorisation psychiatrie du CHRU de Tours, résultat pour Saint-Pierre-des-Corps, décembre 2026",
        "title": "CHRU de Tours, sectorisation psychiatrie (Saint-Pierre-des-Corps)",
        "edition": "décembre 2026",
        "url": "https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id=8599&sect_type=c&chtours_evol=sectorisation",
        "archive": "https://web.archive.org/web/20261222133425id_/https://www.chu-tours.fr/sectorisation-psychiatrie/?sect_id=8599&sect_type=c&chtours_evol=sectorisation",
        "pinned": "archive",
        "sha256": "0ae553047f67a0b185f0d48a92db0cccfd4825d4a448a3e7fb64884e7585d0ed",
        "file": "chu-tours-sectorisation-saint-pierre-des-corps-2026.html",
    },
    # Santé.fr (ROR) pages of six CMPs of sectors 92G02, 92G03 and 92I01 (Asnières, Clichy, Gennevilliers), sector code in their URL, archived in December 2026: each goes first in its sector of the 2018 Psycom guide and replaces the guide's copy of the same CMP, the other structures of the guide staying listed (first). First phone of each page.
    "sante-fr-cmp-adultes-la-chaise-bleue-92g03": {
        "name": "Fiche « CMP adultes La Chaise Bleue » (92G03, Clichy), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes La Chaise Bleue (92G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/clichy/cmp-adultes-92g03/cmp-adultes-la-chaise-bleue-92g03",
        "archive": "https://web.archive.org/web/20261222134025id_/https://www.sante.fr/centre-medico-psychologique-cmp/clichy/cmp-adultes-92g03/cmp-adultes-la-chaise-bleue-92g03",
        "pinned": "archive",
        "sha256": "428873f4ac4243e02705b3abec18176c8e06e9bac98ecb099d3806714508c18c",
        "file": "sante-fr-cmp-adultes-la-chaise-bleue-92g03-2026.html",
        "first": True,
    },
    "sante-fr-cmp-adultes-rabelais-92g02": {
        "name": "Fiche « CMP adultes Rabelais » (92G02, Asnières-sur-Seine), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Rabelais (92G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/asnieres-sur-seine/cmp-adultes-rabelais-92g02/cmp-adultes-rabelais-92g02",
        "archive": "https://web.archive.org/web/20261222133759id_/https://www.sante.fr/centre-medico-psychologique-cmp/asnieres-sur-seine/cmp-adultes-rabelais-92g02/cmp-adultes-rabelais-92g02",
        "pinned": "archive",
        "sha256": "3134462a5e65e052ba7e31ac1cbe87f2f8aeb5738c6fabf33f6f1ed842bafefa",
        "file": "sante-fr-cmp-adultes-rabelais-92g02-2026.html",
        "first": True,
    },
    "sante-fr-cmp-enfants-centre-maurice-pariente-asnieres-92i01": {
        "name": "Fiche « CMP enfants Centre Maurice Pariente » (92I01, Asnières-sur-Seine), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Centre Maurice Pariente (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/asnieres-sur-seine/cmp-enfants-centre-maurice-pariente-asnieres-92i01/cmp-enfants-centre-maurice-pariente-asnieres-92i01",
        "archive": "https://web.archive.org/web/20261222133521id_/https://www.sante.fr/centre-medico-psychologique-cmp/asnieres-sur-seine/cmp-enfants-centre-maurice-pariente-asnieres-92i01/cmp-enfants-centre-maurice-pariente-asnieres-92i01",
        "pinned": "archive",
        "sha256": "096199db2441dd74ead5a449e3df6d720577d4751f53d2b1e0b0f758c9aad9c8",
        "file": "sante-fr-cmp-enfants-centre-maurice-pariente-asnieres-92i01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-enfants-clichy-92i01": {
        "name": "Fiche « CMP enfants de Clichy » (92I01, Clichy), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Clichy (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/clichy/cmp-enfants-clichy-92i01/cmp-enfants-clichy-92i01",
        "archive": "https://web.archive.org/web/20261222133851id_/https://www.sante.fr/centre-medico-psychologique-cmp/clichy/cmp-enfants-clichy-92i01/cmp-enfants-clichy-92i01",
        "pinned": "archive",
        "sha256": "0281db26a1e3ba1f8e0ff90681874599e428366f95cf7da805cf7a49862aa208",
        "file": "sante-fr-cmp-enfants-clichy-92i01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-enfants-danton-92i01": {
        "name": "Fiche « CMP enfants Danton » (92I01, Gennevilliers), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Danton (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-et-cattp-enfants-danton-92i01/cmp-enfants-danton-92i01",
        "archive": "https://web.archive.org/web/20261222133559id_/https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-et-cattp-enfants-danton-92i01/cmp-enfants-danton-92i01",
        "pinned": "archive",
        "sha256": "896cb92a56d4f441adfe8b84e85b0d8bef9e93a296e6823f526c05b58a2c4f0b",
        "file": "sante-fr-cmp-enfants-danton-92i01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-unite-du-tout-petit-danton-92i01": {
        "name": "Fiche « CMP Unité du tout-petit Danton » (92I01, Gennevilliers), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Unité du tout-petit Danton (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-et-cattp-enfants-danton-92i01/cmp-unite-du-tout-petit-danton-92i01",
        "archive": "https://web.archive.org/web/20261222133948id_/https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-et-cattp-enfants-danton-92i01/cmp-unite-du-tout-petit-danton-92i01",
        "pinned": "archive",
        "sha256": "4647aa8982222818c3d4604eb43fcd9f595a46d48830ae69fb478b8424b88b20",
        "file": "sante-fr-cmp-unite-du-tout-petit-danton-92i01-2026.html",
        "first": True,
    },
    # Santé.fr (ROR) pages of CMPs of the Hauts-de-Seine and Val-de-Marne, sector code in their URL, archived in December 2026: each goes first in its sector of the 2018 Psycom guide and replaces the guide's copy of the same CMP, the other structures of the guide staying listed (first). First phone of each page.
    "sante-fr-cmp-enfants-gennevilliers-92i01": {
        "name": "Fiche « CMP enfants des Petites Murailles » (92I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants gennevilliers 92I01 (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-enfants-gennevilliers-92i01/cmp-enfants-gennevilliers-92i01",
        "archive": "https://web.archive.org/web/20261222134310id_/https://www.sante.fr/centre-medico-psychologique-cmp/gennevilliers/cmp-enfants-gennevilliers-92i01/cmp-enfants-gennevilliers-92i01",
        "pinned": "archive",
        "sha256": "8c062ef767c28192eaab5000c3f25598705348c51e729ea801da11f5ec53bf58",
        "file": "sante-fr-cmp-enfants-gennevilliers-92i01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-enfants-levallois-92i01": {
        "name": "Fiche « CMP enfants de Levallois » (92I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants levallois 92I01 (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/levallois-perret/cmp-enfants-levallois-92i01/cmp-enfants-levallois-92i01",
        "archive": "https://web.archive.org/web/20261222134553id_/https://www.sante.fr/centre-medico-psychologique-cmp/levallois-perret/cmp-enfants-levallois-92i01/cmp-enfants-levallois-92i01",
        "pinned": "archive",
        "sha256": "af16651eb853c43a2c1dee7620bacbf7a77c05df2141b21aae062605f5ece49b",
        "file": "sante-fr-cmp-enfants-levallois-92i01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-enfants-villeneuve-92i01": {
        "name": "Fiche « CMP enfants de Villeneuve » (92I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants villeneuve 92I01 (92I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/villeneuve-la-garenne/cmp-enfants-villeneuve-92i01/cmp-enfants-villeneuve-92i01",
        "archive": "https://web.archive.org/web/20261222134225id_/https://www.sante.fr/centre-medico-psychologique-cmp/villeneuve-la-garenne/cmp-enfants-villeneuve-92i01/cmp-enfants-villeneuve-92i01",
        "pinned": "archive",
        "sha256": "28e591bda76c5cde95d05420405877d34dc42f8fabf598f06f750016e20ee21c",
        "file": "sante-fr-cmp-enfants-villeneuve-92i01-2026.html",
        "first": True,
    },
    "sante-fr-cmp-montlucon-ouest-03g06": {
        "name": "Fiche « CMP adultes Lakanal de Montluçon » (03G06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Lakanal de Montluçon (03G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/montlucon/cmp-adultes-lakanal-montlucon-ouest/cmp-montlucon-ouest-03g06",
        "archive": "https://web.archive.org/web/20261223020417id_/https://www.sante.fr/centre-medico-psychologique-cmp/montlucon/cmp-adultes-lakanal-montlucon-ouest/cmp-montlucon-ouest-03g06",
        "pinned": "archive",
        "sha256": "1202f6aaa5d6348779fb71ee511ea5317a787abd24c9579494bdbf89a1f9d86d",
        "file": "sante-fr-cmp-montlucon-ouest-03g06-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-sainte-agnes-secteur-13g13": {
        "name": "Fiche « CMP Sainte-Agnès » (13G13), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Sainte-Agnès (13G13)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-sainte-agnes-chs-edouard-toulouse/cmp-sainte-agnes-secteur-13g13",
        "archive": "https://web.archive.org/web/20261223020330id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-sainte-agnes-chs-edouard-toulouse/cmp-sainte-agnes-secteur-13g13",
        "pinned": "archive",
        "sha256": "f3d8948cb1581b1bf6f86abc8726018e49210539dcb910df085c17a018f0ca52",
        "file": "sante-fr-cmp-sainte-agnes-secteur-13g13-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfant-plougastel-29i01": {
        "name": "Fiche « CMP enfants de Plougastel-Daoulas » (29I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Plougastel-Daoulas (29I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-regional-chr/plougastel-daoulas/chu-brest-cmp-enfants-plougastel-daoulas/cmp-enfant-plougastel-29i01",
        "archive": "https://web.archive.org/web/20261223020533id_/https://www.sante.fr/centre-hospitalier-regional-chr/plougastel-daoulas/chu-brest-cmp-enfants-plougastel-daoulas/cmp-enfant-plougastel-29i01",
        "pinned": "archive",
        "sha256": "6ba788cf2c41dc1cf4d0ce9f04e0c4e2b6c068cf112e325a4dc93d9907c50aa4",
        "file": "sante-fr-cmp-enfant-plougastel-29i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfant-concarneau-29i05": {
        "name": "Fiche « CMP enfants de Concarneau » (29I05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants de Concarneau (29I05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/concarneau/epsm-finistere-sud-site-porzou-concarneau/cmp-enfant-concarneau-29i05",
        "archive": "https://web.archive.org/web/20261223005524id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/concarneau/epsm-finistere-sud-site-porzou-concarneau/cmp-enfant-concarneau-29i05",
        "pinned": "archive",
        "sha256": "bd65ce14a8809058b397aa81432203997e8a97acacc05725ee44967fec456317",
        "file": "sante-fr-cmp-enfant-concarneau-29i05-2026.html",
        "append": True,
    },
    # Santé.fr (ROR) pages of CH Le Mas Careiron (Gard), CH Bon Sauveur (Côtes-d'Armor) and CH
    # Marchant (Haute-Garonne) CMPs, appended after the structures of their sector. First phone of each page.
    "sante-fr-cmp-adultes-bagnols-sur-ceze-30g06": {
        "name": "Fiche « CMP adultes de Bagnols-sur-Cèze » (30G06), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Bagnols-sur-Cèze (30G06)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bagnols-sur-ceze/ch-le-mas-careiron-psychiatrie-adulte-cmp-bagnols-sur-ceze/cmp-adultes-bagnols-sur-ceze-30g06",
        "archive": "https://web.archive.org/web/20261223005605id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bagnols-sur-ceze/ch-le-mas-careiron-psychiatrie-adulte-cmp-bagnols-sur-ceze/cmp-adultes-bagnols-sur-ceze-30g06",
        "pinned": "archive",
        "sha256": "eaea5bfe7c721d335e82af4f1725e66d093c66536ed4847c171eaa376e8a7cff",
        "file": "sante-fr-cmp-adultes-bagnols-sur-ceze-30g06-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-beaucaire-30g05": {
        "name": "Fiche « CMP adulte de Beaucaire » (30G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Beaucaire (30G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/beaucaire/ch-le-mas-careiron-psychiatrie-adulte-cmp-beaucaire/cmp-adulte-beaucaire-30g05",
        "archive": "https://web.archive.org/web/20261223005647id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/beaucaire/ch-le-mas-careiron-psychiatrie-adulte-cmp-beaucaire/cmp-adulte-beaucaire-30g05",
        "pinned": "archive",
        "sha256": "87cd8db565c21b2f0c4795293b3f853ad1713b34396511e4b9c4e3dc3114970f",
        "file": "sante-fr-cmp-adulte-beaucaire-30g05-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adultes-remoulins-30g05": {
        "name": "Fiche « CMP adultes de Remoulins » (30G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Remoulins (30G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/remoulins/ch-le-mas-careiron-psychiatrie-adulte-cmp-remoulins/cmp-adultes-remoulins-30g05",
        "archive": "https://web.archive.org/web/20261223005727id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/remoulins/ch-le-mas-careiron-psychiatrie-adulte-cmp-remoulins/cmp-adultes-remoulins-30g05",
        "pinned": "archive",
        "sha256": "a564ea2b305d0deaeaea1ad78a2a843e7d0e7abd046c2eed59696a0146a30217",
        "file": "sante-fr-cmp-adultes-remoulins-30g05-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adultes-uzes-30g05": {
        "name": "Fiche « CMP adultes d'Uzès » (30G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes d'Uzès (30G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/uzes/ch-le-mas-careiron-psychiatrie-adulte-cmp-uzes/cmp-adultes-uzes-30g05",
        "archive": "https://web.archive.org/web/20261223005810id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/uzes/ch-le-mas-careiron-psychiatrie-adulte-cmp-uzes/cmp-adultes-uzes-30g05",
        "pinned": "archive",
        "sha256": "eac023428641d19a2241483cb1ff9b6de1a2554a735bc58626e697120344c437",
        "file": "sante-fr-cmp-adultes-uzes-30g05-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adultes-ganges-30g07": {
        "name": "Fiche « CMP adultes de Ganges » (30G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes de Ganges (30G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/ganges/ch-le-mas-careiron-psychiatrie-adulte-cmp-ganges/cmp-adultes-ganges-30g07",
        "archive": "https://web.archive.org/web/20261223005850id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/ganges/ch-le-mas-careiron-psychiatrie-adulte-cmp-ganges/cmp-adultes-ganges-30g07",
        "pinned": "archive",
        "sha256": "db88344f446e62bfe0693c20dfaf4b98c743e979db35455f630be29f3ce34060",
        "file": "sante-fr-cmp-adultes-ganges-30g07-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-st-hippolyte-du-fort-30g07": {
        "name": "Fiche « CMP adulte de Saint-Hippolyte-du-Fort » (30G07), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Saint-Hippolyte-du-Fort (30G07)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/saint-hippolyte-du-fort/ch-le-mas-careiron-psychiatrie-adulte-cmp-st-hippolyte-du-fort/cmp-adulte-st-hippolyte-du-fort-30g07",
        "archive": "https://web.archive.org/web/20261223005932id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/saint-hippolyte-du-fort/ch-le-mas-careiron-psychiatrie-adulte-cmp-st-hippolyte-du-fort/cmp-adulte-st-hippolyte-du-fort-30g07",
        "pinned": "archive",
        "sha256": "f9f63d93fb3acee1f2985e17a5e75e8f6ca8a07828746b16aaf7b639f601a1e5",
        "file": "sante-fr-cmp-adulte-st-hippolyte-du-fort-30g07-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-quintin-22g02": {
        "name": "Fiche « CMP adulte de Quintin » (22G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Quintin (22G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/quintin/ch-bon-sauveur-cmp-cattg-adultes-quintin/cmp-adulte-quintin-22g02",
        "archive": "https://web.archive.org/web/20261223010018id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/quintin/ch-bon-sauveur-cmp-cattg-adultes-quintin/cmp-adulte-quintin-22g02",
        "pinned": "archive",
        "sha256": "aba628fb5ffef2853ad7292951346326e356e8e0a73ec85820c616922a6cf20e",
        "file": "sante-fr-cmp-adulte-quintin-22g02-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-callac-22g02": {
        "name": "Fiche « CMP adulte de Callac » (22G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Callac (22G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/callac/ch-bon-sauveur-cmp-adulte-callac/cmp-adulte-callac-22g02",
        "archive": "https://web.archive.org/web/20261223010118id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/callac/ch-bon-sauveur-cmp-adulte-callac/cmp-adulte-callac-22g02",
        "pinned": "archive",
        "sha256": "615e73468fc57a0a24627a9a59685044d1296e934873343482c96a0ea5aa4f09",
        "file": "sante-fr-cmp-adulte-callac-22g02-2026.html",
        "append": True,
    },
    "sante-fr-cmp-adulte-bessieres-31g08": {
        "name": "Fiche « CMP adulte de Bessières » (31G08), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adulte de Bessières (31G08)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bessieres/ch-marchant-psychiatrie-adulte-cmp-cattp-bessieres/cmp-adulte-bessieres-31g08",
        "archive": "https://web.archive.org/web/20261223010207id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/bessieres/ch-marchant-psychiatrie-adulte-cmp-cattp-bessieres/cmp-adulte-bessieres-31g08",
        "pinned": "archive",
        "sha256": "52536748074e98bdc160366898aedc4fe404bbcce03aaa0063ab74a28039009e",
        "file": "sante-fr-cmp-adulte-bessieres-31g08-2026.html",
        "append": True,
    },
    # Leaflet of the child and adolescent mental health pole (PSMEA) of the CH de l'Estran,
    # July 2026 (Wayback capture pending). It gives no sector code: the CH de l'Estran runs the
    # single child sector 50I03, which the ANAP gives to all these communes. FINESS units kept
    # (keep_finess), FINESS also lists the CATTPs.
    "ch-estran-psmea": {
        "name": "Plaquette « Pôle santé mentale enfants et adolescents », CH de l'Estran, juillet 2026",
        "title": "CH de l'Estran, pôle santé mentale enfants et adolescents",
        "edition": "juillet 2026",
        "url": "https://www.ch-estran.fr/wp-content/uploads/2026/09/plaquette-pole-psmea-juillet-2026-VF.pdf",
        "archive_pending": True,
        "sha256": "ce3b98467df233404044802f9351d6f096baeb6860a97224192a5b96afa16339",
        "file": "ch-estran-psmea-2026.pdf",
        "keep_finess": True,
    },
    # GHRMSA service page « Psychiatrie adulte - Prise en charge extra hospitalière »
    # (December 2026). The Saint-Louis CMP/CATTP moved to 8 rue Saint-Damien (hospital site),
    # the page says it serves sector 6 (68G06, also the ANAP sector of Saint-Louis). The Sierentz
    # CATTP hosts CMP consultations, sector from the ANAP commune (68G07). FINESS units kept.
    # The child CMP/CATTP 3-11 of the Hasenrain hospital page goes to 68I03, the ANAP child
    # sector of the CH de Mulhouse (68I02 is the CH de Rouffach). Wayback capture pending (archive_pending).
    "ghrmsa-psychiatrie-adulte-extra": {
        "name": "Page « Psychiatrie adulte, prise en charge extra hospitalière », GHR Mulhouse Sud Alsace, décembre 2026",
        "title": "GHRMSA, psychiatrie adulte extra hospitalière",
        "edition": "décembre 2026",
        "url": "https://www.ghrmsa.fr/fonctionnel/annuaire-des-services/detail-des-services-483.html?tx_stratishospital_services%5Bservice%5D=126&tx_stratishospital_services%5Baction%5D=show&tx_stratishospital_services%5Bcontroller%5D=Service&cHash=f3699c8948911b1e375397d1f45bf172",
        "archive_pending": True,
        "sha256": "8fc4fb02e8a7e16103733860c3d8920bef7105e539857a45c756a1a09469e1e8",
        "file": "ghrmsa-psychiatrie-adulte-extra-2026.html",
        "keep_finess": True,
    },
    "ghrmsa-cmp-enfants-3-11": {
        "name": "Page « CMP - CATTP 3/11 ans », GHR Mulhouse Sud Alsace, décembre 2026",
        "title": "GHRMSA, CMP-CATTP enfants 3/11 ans",
        "edition": "décembre 2026",
        "url": "https://www.ghrmsa.fr/fonctionnel/annuaire-des-services/detail-des-services-483.html?tx_stratishospital_services%5Bservice%5D=168&tx_stratishospital_services%5Baction%5D=show&tx_stratishospital_services%5Bcontroller%5D=Service&cHash=ae5db618c1f684a1b3e37f899c90c27a",
        "archive_pending": True,
        "sha256": "8d9507920e4f0f1e9c706bc207ede7cad460f9c6033a6d3c78d12e16c68158a7",
        "file": "ghrmsa-cmp-enfants-3-11-2026.html",
        "keep_finess": True,
    },
    # CH Le Vinatier directory of child and adolescent structures (publicType=3), list pages
    # 1 and 2 (December 2026). Each card lists the communes it serves; every CMP gets the ANAP
    # child sector of its address commune, which is also the sector of all the communes it serves
    # except Monplaisir and Maryse Bastie (Lyon 8e, serving Bron, Lyon 3e, 6e, 8e). FINESS kept. Wayback capture pending (archive_pending).
    "vinatier-structures-enfants-p1": {
        "name": "Annuaire des structures enfants et adolescents du CH Le Vinatier, page 1, décembre 2026",
        "title": "CH Le Vinatier, structures enfants et adolescents (page 1)",
        "edition": "décembre 2026",
        "url": "https://www.ch-le-vinatier.fr/annuaires/structures-539/list/Structure.html?publicType=3&zoneId=&structureType=0&tx_stratishospitalpsycho_structures%5B__widget_0%5D%5BcurrentPage%5D=1&cHash=8882f4d77a32d98642c8ffa53ae30e25",
        "archive_pending": True,
        "sha256": "b8c98f221e8d9ce79b2d54bfbcefebb4c6968587a3dea8639f8b70512d543708",
        "file": "vinatier-structures-enfants-p1-2026.html",
        "keep_finess": True,
    },
    "vinatier-structures-enfants-p2": {
        "name": "Annuaire des structures enfants et adolescents du CH Le Vinatier, page 2, décembre 2026",
        "title": "CH Le Vinatier, structures enfants et adolescents (page 2)",
        "edition": "décembre 2026",
        "url": "https://www.ch-le-vinatier.fr/annuaires/structures-539/list/Structure.html?publicType=3&zoneId=&structureType=0&tx_stratishospitalpsycho_structures%5B__widget_0%5D%5BcurrentPage%5D=2&cHash=7df30a1de5aa228df013fda94a34907c",
        "archive_pending": True,
        "sha256": "974b7ffe035ab57fb26e3fd95d538c80a0746d519a985ebe7fe347f988bd7899",
        "file": "vinatier-structures-enfants-p2-2026.html",
        "keep_finess": True,
    },
    # ARS La Réunion, PRS 2012-2016, schéma d'organisation des soins: the sector tables of
    # pages 69-70 (dom_tables.py). Older than the other sources, but the only one giving
    # the communes of each sector of the island.
    "ars-reunion-prs": {
        "name": "Schéma d'organisation des soins du PRS 2012-2016, ARS La Réunion",
        "title": "PRS La Réunion 2012-2016",
        "edition": "juillet 2012",
        "url": "https://www.lareunion.ars.sante.fr/sites/default/files/2016-12/PRS_schemas_org_des_soins_24_07.pdf",
        "archive": "https://web.archive.org/web/20261030140807id_/https://www.lareunion.ars.sante.fr/sites/default/files/"
        "2016-12/PRS_schemas_org_des_soins_24_07.pdf",
        "sha256": "da95de618129d8832d0047e94a2499f19e348b5217b0294f11c862efe39770ea",
        "file": "ars-reunion-prs-2012.pdf",
    },
    # Chambre régionale des comptes, report on the EPSM de Guadeloupe: the communes of each
    # adult sector (graph 3, page 31) and the child sectors (page 15, map page 106).
    # Wayback capture pending.
    "crc-epsm-guadeloupe": {
        "name": "Rapport d'observations définitives de la Chambre régionale des comptes sur l'EPSM de Guadeloupe",
        "title": "CRC Guadeloupe, EPSM de Guadeloupe",
        "edition": "délibéré le 17 octobre 2025, publié en mars 2026",
        "url": "https://www.ccomptes.fr/sites/default/files/2026-03/RAN2026-0006.pdf",
        "archive": "https://web.archive.org/web/20261223011253id_/https://www.ccomptes.fr/sites/default/files/2026-03/RAN2026-0006.pdf",
        "pinned": "archive",
        "sha256": "9b690befd75ada8d802c1cff16226fd56fba0e399b61056c2a0b3fdc76b2a760",
        "file": "crc-epsm-guadeloupe-2026.pdf",
    },
    # EPSM de Guadeloupe, adult and child care pages: the CMPs of its six adult sectors
    # (96G01-96G06) and two child ones (96I01, 96I02). The Port-Louis health centre and the
    # Désirade dispensary of 96G06 are not CMPs.
    "epsm-guadeloupe-adulte": {
        "name": "« L'offre de soins en psychiatrie adulte », site de l'EPSM de Guadeloupe, décembre 2026",
        "title": "EPSM de Guadeloupe, psychiatrie adulte",
        "edition": "décembre 2026",
        "url": "https://epsm-guadeloupe.fr/loffre-de-soins-en-psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20261205174618id_/https://epsm-guadeloupe.fr/loffre-de-soins-en-psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "7303cacd0715d2667cb53cb51471663571b82e72906aaef3c5fb9c78e1dd2e2a",
        "file": "epsm-guadeloupe-adulte-2026.html",
    },
    "epsm-guadeloupe-infanto": {
        "name": "« L'offre de soins en psychiatrie infanto-juvénile », site de l'EPSM de Guadeloupe, novembre 2026",
        "title": "EPSM de Guadeloupe, psychiatrie infanto-juvénile",
        "edition": "novembre 2026",
        "url": "https://epsm-guadeloupe.fr/loffre-de-soins-en-psychiatrie-infanto-juvenile/",
        "archive": "https://web.archive.org/web/20261130150713id_/https://epsm-guadeloupe.fr/loffre-de-soins-en-psychiatrie-infanto-juvenile/",
        "pinned": "archive",
        "sha256": "45e8b4c2e67fbd28caea3a19d01d35773015cc56dfd47ba39bc2a767c0e8df97",
        "file": "epsm-guadeloupe-infanto-2026.html",
    },
    # EPSM de La Réunion, livret d'accueil 2026, pages 30-31: the CMPs of the North, East
    # and West sectors (99G01-99G03, 99I01, 99I02, 99I05). Wayback capture pending.
    "epsmr-livret-accueil": {
        "name": "Livret d'accueil de l'EPSM de La Réunion, 2026",
        "title": "EPSM de La Réunion, livret d'accueil",
        "edition": "2026",
        "url": "https://www.epsmr.org/media/documents/Livretdaccueil-EPSMR-2026-BD.pdf",
        "archive": "https://web.archive.org/web/20261223010814id_/https://www.epsmr.org/media/documents/Livretdaccueil-EPSMR-2026-BD.pdf",
        "pinned": "archive",
        "sha256": "d70a5d3afeaad4658646800625c628e6577182104d4b1176bf78e213b4176dcc",
        "file": "epsmr-livret-accueil-2026.pdf",
    },
    # CHU de La Réunion, adult and child CMP pages of its South site (99G04, 99G05, 99I03,
    # 99I04): no adult CMP is listed for the Saint-Louis area of 99G04.
    "chu-reunion-cmp-adultes": {
        "name": "« CMP adultes », site du CHU de La Réunion, juillet 2026",
        "title": "CHU de La Réunion, CMP adultes",
        "edition": "juillet 2026",
        "url": "https://www.chu-reunion.fr/service/cmp-adultes/",
        "archive": "https://web.archive.org/web/20260712184006id_/https://www.chu-reunion.fr/service/cmp-adultes/",
        "pinned": "archive",
        "sha256": "15655b3eb3362840e4bcf84d5ae545c0708f686a7ef794b046d5998630a12781",
        "file": "chu-reunion-cmp-adultes-2026.html",
    },
    "chu-reunion-cmpea": {
        "name": "« CMPEA », site du CHU de La Réunion, avril 2026",
        "title": "CHU de La Réunion, CMP enfants et adolescents",
        "edition": "avril 2026",
        "url": "https://www.chu-reunion.fr/service/cmpea/",
        "archive": "https://web.archive.org/web/20260416231649id_/https://www.chu-reunion.fr/service/cmpea/",
        "pinned": "archive",
        "sha256": "3ce890615bca9ef3762ea980123e50c75345e39f6a7634858056e6d830af6f20",
        "file": "chu-reunion-cmpea-2026.html",
    },
    "sante-fr-cmp-montlucon-03i03": {
        "name": "Fiche « CMP enfants et adolescents de Montluçon » (03I03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants et adolescents de Montluçon (03I03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/montlucon/cmp-enfants-et-adolescents-montlucon/cmp-montlucon-03i03",
        "archive": "https://web.archive.org/web/20261223014450id_/https://www.sante.fr/centre-medico-psychologique-cmp/montlucon/cmp-enfants-et-adolescents-montlucon/cmp-montlucon-03i03",
        "pinned": "archive",
        "sha256": "d411787aa49f8fd4e64aa0b6b0a193fd0c27d1943ab251bfe6c2246786cf1fd6",
        "file": "sante-fr-cmp-montlucon-03i03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adulte-saint-michel-29g12": {
        "name": "Fiche « CMP adultes Saint-Michel de Quimperlé » (29G12), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Saint-Michel de Quimperlé (29G12)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/quimperle/ghbs-cmp-cattp-st-michel/cmp-adulte-saint-michel-29g12",
        "archive": "https://web.archive.org/web/20261223014623id_/https://www.sante.fr/centre-hospitalier-ch/quimperle/ghbs-cmp-cattp-st-michel/cmp-adulte-saint-michel-29g12",
        "pinned": "archive",
        "sha256": "d1cb3ceeb44324f044bf5e289a3269fb6bb2b52b49398ef608e7983d534bf2e6",
        "file": "sante-fr-cmp-adulte-saint-michel-29g12-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages with the sector code in their title, each confirming one
    # structure of a sector FINESS alone gave so far: the other FINESS units of
    # the sector stay listed after it (keep_finess). First phone of each page.
    "sante-fr-cmp-adultes-bayeux-14g05": {
        "name": "Fiche « CMP adultes du CH de Bayeux » (14G05), Santé.fr, mai 2026",
        "title": "Santé.fr, CMP adultes du CH de Bayeux (14G05)",
        "edition": "mai 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/bayeux/cmp-adultes-14g05-ch-bayeux",
        "archive": "https://web.archive.org/web/20260510090940id_/https://www.sante.fr/centre-medico-psychologique-cmp/bayeux/cmp-adultes-14g05-ch-bayeux",
        "pinned": "archive",
        "sha256": "ee16ad9a44059fad71bb6f075181d59e05dc10435a07508d46ba2d5a95e8972e",
        "file": "sante-fr-cmp-adultes-bayeux-14g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-isigny-sur-mer-14g05": {
        "name": "Fiche « CMP d'Isigny-sur-Mer du CH de Bayeux » (14G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP d'Isigny-sur-Mer du CH de Bayeux (14G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/isigny-sur-mer/cmp-isignymer-14g05-ch-bayeux",
        "archive": "https://web.archive.org/web/20261223020612id_/https://www.sante.fr/centre-medico-psychologique-cmp/isigny-sur-mer/cmp-isignymer-14g05-ch-bayeux",
        "pinned": "archive",
        "sha256": "77f163d0c8dd870540c7a6da85d09ae7447934aad2b6eab3264bd171839ad954",
        "file": "sante-fr-cmp-isigny-sur-mer-14g05-2026.html",
        "keep_finess": True,
    },
    # Jura, CHS Saint-Ylie Jura, child CMP of Dole: no sector code on the page,
    # FINESS puts it in 39I01 (with Poligny, which has no page and stays listed).
    "chs-jura-cmp-enfants-dole": {
        "name": "Page « Centre Médico-Psychologique - CMP Enfants » (Dole), site du CHS du Jura, décembre 2026",
        "title": "CHS du Jura, CMP enfants Dole",
        "edition": "décembre 2026",
        "url": "https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-enfants-et-adolescents/structures/centre-medico-psychologique-cmp-enfants-dole/",
        "archive": "https://web.archive.org/web/20261223020652id_/https://www.chsjura.fr/offre-de-soins/poles-et-structures/poles-enfants-et-adolescents/structures/centre-medico-psychologique-cmp-enfants-dole/",
        "pinned": "archive",
        "sha256": "76215992877788eec95e0c1689853e67adbe7a9c0814844ebb0ac3aa58f16894",
        "file": "chs-jura-cmp-enfants-dole-2026.html",
        "keep_finess": True,
    },
    # Mayenne, CH du Nord-Mayenne. Livret d'accueil santé mentale : le pôle assure le
    # secteur « Nord-Mayenne (53 G 01) » (p.2) ; p.4 donne ses trois CMP adultes avec
    # adresse et téléphone (p.5 les répète avec deux numéros erronés). Ils remplacent
    # les unités FINESS du secteur, aux adresses périmées. PDF.
    "ch-mayenne-livret-sante-mentale": {
        "name": "CH du Nord-Mayenne, livret d'accueil santé mentale",
        "title": "Votre livret d'accueil santé mentale, site La Plaine",
        "edition": "novembre 2024",
        "url": "https://www.ch-mayenne.fr/document/livret-daccueil-sante-mentale.pdf",
        "archive": "https://web.archive.org/web/20261223020748id_/https://www.ch-mayenne.fr/document/livret-daccueil-sante-mentale.pdf",
        "pinned": "archive",
        "sha256": "c97e15c74db8e85645ed725129a9cd2e7f569be3b0f491f38caa4a3982e14386",
        "file": "ch-mayenne-livret-sante-mentale-2024.pdf",
    },
    # Mayenne, CH du Haut-Anjou, établissement désigné du 53G04. Sa page psychiatrie
    # donne l'adresse de l'hôpital Saint-Julien et le téléphone du CMP, sans code ;
    # Château-Gontier-sur-Mayenne est entière en 53G04 sur l'ANAP. Les autres CMP FINESS
    # du secteur restent (keep_finess).
    "ch-haut-anjou-psychiatrie": {
        "name": "Page « Psychiatrie », site du CH du Haut-Anjou, décembre 2026",
        "title": "CH du Haut-Anjou, psychiatrie",
        "edition": "décembre 2026",
        "url": "https://www.ch-hautanjou.fr/specialite/psychiatrie/",
        "archive": "https://web.archive.org/web/20261223020833id_/https://www.ch-hautanjou.fr/specialite/psychiatrie/",
        "pinned": "archive",
        "sha256": "ec4c7d7501047712d4c1ebe4fcf369e847d8e7d172b9a51e9b9ba202b306df1d",
        "file": "ch-haut-anjou-psychiatrie-2026.html",
        "keep_finess": True,
    },
    # Mayenne, annuaire du Projet territorial de santé mentale (ptsm53.fr), fiches
    # mises à jour en avril 2026 : une page par CMP, sans code de secteur, rattachée
    # par sa commune (carte ANAP). Laval, partagée entre 53I01 et 53I02, n'est pas
    # reprise. Les fiches enfants remplacent les unités FINESS, aux adresses périmées
    # (et qui mettent en 53I02 les CMP adultes du Haut-Anjou) ; en 53G04 les autres
    # CMP FINESS restent (keep_finess).
    "ptsm53-cmp-infanto-juvenile-mayenne": {
        "name": "Fiche « CMP infanto-juvénile de Mayenne », annuaire du PTSM 53, avril 2026",
        "title": "PTSM 53, CMP infanto-juvénile de Mayenne",
        "edition": "avril 2026",
        "url": "https://ptsm53.fr/annuaire/centre-hospitalier-nord-mayenne-mayenne/cmp-infanto-juvenile-mayenne/",
        "archive": "https://web.archive.org/web/20261223020917id_/https://ptsm53.fr/annuaire/centre-hospitalier-nord-mayenne-mayenne/cmp-infanto-juvenile-mayenne/",
        "pinned": "archive",
        "sha256": "eb037f7efda3ba84a1d5c0d32064d1a8d3171a355dfaa445483469d17618317b",
        "file": "ptsm53-cmp-infanto-juvenile-mayenne-2026.html",
    },
    "ptsm53-cmp-infanto-juvenile-ernee": {
        "name": "Fiche « CMP infanto-juvénile d'Ernée », annuaire du PTSM 53, avril 2026",
        "title": "PTSM 53, CMP infanto-juvénile d'Ernée",
        "edition": "avril 2026",
        "url": "https://ptsm53.fr/annuaire/centre-hospitalier-de-laval/cmp-infanto-juvenile-ernee/",
        "archive": "https://web.archive.org/web/20261223021004id_/https://ptsm53.fr/annuaire/centre-hospitalier-de-laval/cmp-infanto-juvenile-ernee/",
        "pinned": "archive",
        "sha256": "2bf626ec9e7aed2d5a9f1a1529d975a4f2dcbee120df7532c30d4f1fb96a81b8",
        "file": "ptsm53-cmp-infanto-juvenile-ernee-2026.html",
    },
    "ptsm53-cmp-infanto-juvenile-evron": {
        "name": "Fiche « CMP infanto-juvénile d'Évron », annuaire du PTSM 53, avril 2026",
        "title": "PTSM 53, CMP infanto-juvénile d'Évron",
        "edition": "avril 2026",
        "url": "https://ptsm53.fr/annuaire/centre-hospitalier-de-laval/cmp-infanto-juvenile-evron/",
        "archive": "https://web.archive.org/web/20261223021048id_/https://ptsm53.fr/annuaire/centre-hospitalier-de-laval/cmp-infanto-juvenile-evron/",
        "pinned": "archive",
        "sha256": "76ecf93eed52cda13060455ac929a905ea4638eeb11aad9fb2e53dfe35997305",
        "file": "ptsm53-cmp-infanto-juvenile-evron-2026.html",
    },
    "ptsm53-cmp-chateau-gontier-sur-mayenne": {
        "name": "Fiche « CMP infanto-juvénile de Château-Gontier », annuaire du PTSM 53, avril 2026",
        "title": "PTSM 53, CMP infanto-juvénile de Château-Gontier",
        "edition": "avril 2026",
        "url": "https://ptsm53.fr/annuaire/centre-hospitalier-du-haut-anjou-chateau-gontier-sur-mayenne/cmp-chateau-gontier-sur-mayenne/",
        "archive": "https://web.archive.org/web/20261223021207id_/https://ptsm53.fr/annuaire/centre-hospitalier-du-haut-anjou-chateau-gontier-sur-mayenne/cmp-chateau-gontier-sur-mayenne/",
        "pinned": "archive",
        "sha256": "c7439ade6c7fca0c32314c88c55458be45b36d0c1ce93f140a47632c438ef889",
        "file": "ptsm53-cmp-chateau-gontier-sur-mayenne-2026.html",
    },
    "ptsm53-cmp-adultes-cosse-le-vivien": {
        "name": "Fiche « CMP adultes de Cossé-le-Vivien », annuaire du PTSM 53, avril 2026",
        "title": "PTSM 53, CMP adultes de Cossé-le-Vivien",
        "edition": "avril 2026",
        "url": "https://ptsm53.fr/annuaire/centre-hospitalier-du-haut-anjou-chateau-gontier-sur-mayenne/cmp-adultes-cosse-le-vivien/",
        "archive": "https://web.archive.org/web/20261223021252id_/https://ptsm53.fr/annuaire/centre-hospitalier-du-haut-anjou-chateau-gontier-sur-mayenne/cmp-adultes-cosse-le-vivien/",
        "pinned": "archive",
        "sha256": "d7c4b0ae48a08c0096cf2836447f889cca1f8a25352a9eae98f0fd5bf76d76db",
        "file": "ptsm53-cmp-adultes-cosse-le-vivien-2026.html",
        "keep_finess": True,
    },
    "ptsm53-cmp-adulte-renaze": {
        "name": "Fiche « CMP adultes de Renazé », annuaire du PTSM 53, avril 2026",
        "title": "PTSM 53, CMP adultes de Renazé",
        "edition": "avril 2026",
        "url": "https://ptsm53.fr/annuaire/centre-hospitalier-du-haut-anjou-chateau-gontier-sur-mayenne/cmp-adulte-renaze/",
        "archive": "https://web.archive.org/web/20261223021339id_/https://ptsm53.fr/annuaire/centre-hospitalier-du-haut-anjou-chateau-gontier-sur-mayenne/cmp-adulte-renaze/",
        "pinned": "archive",
        "sha256": "2dce5004cb7488033319963ae5230f6868e069a19640077af554b4b22cb04787",
        "file": "ptsm53-cmp-adulte-renaze-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages of the CPO Alençon CMPs, coded 61G05 there for both Alençon
    # and Argentan, which the ANAP map and FINESS put in 61G01 and 61G02: attached by
    # commune. The other FINESS units of the sector stay listed (keep_finess).
    "sante-fr-cmp-alencon-61g01": {
        "name": "Fiche « CMP adultes d'Alençon » (61G01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes d'Alençon (61G01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/alencon/cmp-alencon61g05-cpo-alencon/cmp-alencon",
        "archive": "https://web.archive.org/web/20261223021425id_/https://www.sante.fr/centre-medico-psychologique-cmp/alencon/cmp-alencon61g05-cpo-alencon/cmp-alencon",
        "pinned": "archive",
        "sha256": "026d138f3e4ea070fd17d16822a481aaf2c18d1a2b41f634d8f8826f52f83e47",
        "file": "sante-fr-cmp-alencon-61g01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-argentan-61g02": {
        "name": "Fiche « CMP adultes d'Argentan » (61G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes d'Argentan (61G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/argentan/cmp-argentan-61g05-cpo-alencon/cmp-argentan",
        "archive": "https://web.archive.org/web/20261223021505id_/https://www.sante.fr/centre-medico-psychologique-cmp/argentan/cmp-argentan-61g05-cpo-alencon/cmp-argentan",
        "pinned": "archive",
        "sha256": "6cb7d3efe468f4767283111d0c72f3dfe4d8e2db902b4ba95e397bceba08365d",
        "file": "sante-fr-cmp-argentan-61g02-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) fiche of the CHD La Candélie child CMP in Nérac, a 47I01 commune
    # by the ANAP sector map (the fiche names no sector). The other FINESS units of
    # the sector stay listed after it (keep_finess).
    "sante-fr-cmp-enfants-nerac-47i01": {
        "name": "Fiche « CMP enfants Nérac » (47I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Nérac (47I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/nerac/hdj-hopital-de-jour-cattp-cmp-de-lalbret-chd-la-candelie/cmp-enfants-centre-medico-psychologique-nerac",
        "archive": "https://web.archive.org/web/20261223021548id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/nerac/hdj-hopital-de-jour-cattp-cmp-de-lalbret-chd-la-candelie/cmp-enfants-centre-medico-psychologique-nerac",
        "pinned": "archive",
        "sha256": "e9c69bd63e800fbdf0bc132164e636156d86d341e26d15d803d0df7cc4626a9f",
        "file": "sante-fr-cmp-enfants-nerac-47i01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) fiche of the AP-HM child CMP Raphaël, « secteur 2 (enfants) »:
    # the AP-HM child psychiatry page (Hôpitaux Sud) gives it as the only CMP of the
    # 8th and 9th arrondissements, the 13I02 communes, so FINESS's CMP Michelet
    # (adult rehabilitation, 13G05 and 13G06 on Santé.fr) is dropped.
    "sante-fr-cmp-raphael-13i02": {
        "name": "Fiche « CMP secteur 2 (enfants) », CMP Raphaël, AP-HM, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Raphaël, secteur 2 enfants (13I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-raphael-ap-hm/cmp-secteur-2-enfants-intersecteur-pedopsychiatrie-enfants",
        "archive": "https://web.archive.org/web/20261223021629id_/https://www.sante.fr/centre-medico-psychologique-cmp/marseille/cmp-raphael-ap-hm/cmp-secteur-2-enfants-intersecteur-pedopsychiatrie-enfants",
        "pinned": "archive",
        "sha256": "b8f38ab7e409219345ebd3e9cedc35d3a30b356b384868ffc63f814eb2fd46fd",
        "file": "sante-fr-cmp-raphael-13i02-2026.html",
    },
    # Santé.fr (ROR) fiche of the EPSAN child CMP in Saverne, coded I02 in its title,
    # confirming the only 67I02 structure FINESS gave (the EPSAN site, with its
    # sector brochures, did not answer).
    "sante-fr-cmp-saverne-67i02": {
        "name": "Fiche « CMP Saverne (I02) », EPSAN, Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP Saverne (67I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/saverne/cmp-saverne-i02",
        "archive": "https://web.archive.org/web/20261223021801id_/https://www.sante.fr/centre-medico-psychologique-cmp/saverne/cmp-saverne-i02",
        "pinned": "archive",
        "sha256": "620f22cc41ec7f833112e5b5cf286953b38e8c8bb4e2bee5b0ef1d59946469d3",
        "file": "sante-fr-cmp-saverne-67i02-2026.html",
        "keep_finess": True,
    },
    # Gers, CH du Gers. Its site map lists every CMP of the department without sector
    # codes: the adult ones are attached by their commune, each in a single adult
    # sector on the ANAP map (Auch, split, is left to its Santé.fr fiche); the
    # child ones all go to 32I01, the only child sector.
    "ch-gers-carte": {
        "name": "Page « Carte des sites dans le Gers », site du CH du Gers, décembre 2026",
        "title": "CH du Gers, carte des sites",
        "edition": "décembre 2026",
        "url": "https://www.ch-gers.fr/carte",
        "archive": "https://web.archive.org/web/20261223021844id_/https://www.ch-gers.fr/carte",
        "pinned": "archive",
        "sha256": "b2e0368bdc413d7f0d8c183df6fa645dc1074404ba691a365eac7470d8fac7ad",
        "file": "ch-gers-carte-2026.html",
    },
    # Santé.fr (ROR) fiches of the GHH (Le Havre) adult CMPs in Bolbec and Lillebonne,
    # both 76G17 communes by the ANAP sector map (the fiches name no sector). The
    # other FINESS units of the sector stay listed after them (keep_finess).
    "sante-fr-cmp-adultes-bolbec-76g17": {
        "name": "Fiche « CMP adultes Bolbec » (76G17), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Bolbec (76G17)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/bolbec/psychiatrie-adultes-bolbec-ghh/cmp-bolbec-consultations",
        "archive": "https://web.archive.org/web/20261223021926id_/https://www.sante.fr/centre-hospitalier-ch/bolbec/psychiatrie-adultes-bolbec-ghh/cmp-bolbec-consultations",
        "pinned": "archive",
        "sha256": "33b551b378c0792ec388581db0e4251361b5d3390277986fd5b5c58fb41ab1a7",
        "file": "sante-fr-cmp-adultes-bolbec-76g17-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adultes-lillebonne-76g17": {
        "name": "Fiche « CMP adultes Lillebonne » (76G17), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Lillebonne (76G17)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/lillebonne/cmp-adultes-lillebonne-ghh/cmp-lillebonne-consultations",
        "archive": "https://web.archive.org/web/20261223022009id_/https://www.sante.fr/centre-hospitalier-ch/lillebonne/cmp-adultes-lillebonne-ghh/cmp-lillebonne-consultations",
        "pinned": "archive",
        "sha256": "e1b115743c5cada2991cec2ef654dcc117bfd259343cd327117ba695ec0a04cd",
        "file": "sante-fr-cmp-adultes-lillebonne-76g17-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) fiche of the EPSM de la Marne adult CMP in Sainte-Menehould, a
    # 51G02 commune by the ANAP sector map, listed after the Châlons CMP of the
    # service page (the fiche names no sector).
    "sante-fr-cmp-adultes-sainte-menehould-51g02": {
        "name": "Fiche « CMP adultes Sainte-Menehould » (51G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Sainte-Menehould (51G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/sainte-menehould/cmp-adultes-sainte-menehould-epsm-marne",
        "archive": "https://web.archive.org/web/20261223022052id_/https://www.sante.fr/centre-medico-psychologique-cmp/sainte-menehould/cmp-adultes-sainte-menehould-epsm-marne",
        "pinned": "archive",
        "sha256": "c546d2b66d92dffbb557098a5ae48cce49293cd984bfe4cd0217680de14d382d",
        "file": "sante-fr-cmp-adultes-sainte-menehould-51g02-2026.html",
    },
    # Adult psychiatry page of the Hôpitaux Civils de Colmar, which names its sector
    # 68G01 and places its CMPs avenue de Rome in Colmar and rue Wilson in
    # Sainte-Marie-aux-Mines, without street numbers. Its only phone is the
    # hospital switchboard.
    "hcc-psychiatrie-adulte": {
        "name": "Page « Présentation du service de psychiatrie adulte », Hôpitaux Civils de Colmar, mai 2024",
        "title": "Hôpitaux Civils de Colmar, psychiatrie adulte (68G01)",
        "edition": "mai 2024",
        "url": "https://ch-colmar.fr/pole/psychiatrie-adulte/psychiatrie-adulte/",
        "archive": "https://web.archive.org/web/20261223022139id_/https://ch-colmar.fr/pole/psychiatrie-adulte/psychiatrie-adulte/",
        "pinned": "archive",
        "sha256": "5eb3cfe244a812e762ac876afc353528f8206a6d48fa562e93112947cfeb5622",
        "file": "hcc-psychiatrie-adulte-2024.html",
    },
    # Santé.fr (ROR) pages of the CHD La Candélie child CMPs (patients aged 0 or 2
    # to 12) in Marmande, Villeneuve-sur-Lot, Fumel and Miramont-de-Guyenne. The pages
    # give no sector code: they are attached to 47I02, the child sector of these four
    # communes. The FINESS units stay listed after them (keep_finess), for the Réséda
    # teen CMPs. First phone of each page.
    "sante-fr-cmp-enfants-marmande-47i02": {
        "name": "Fiche « CMP enfants Marmande Les Oyats » (47I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Marmande Les Oyats (47I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/marmande/hdj-hopital-de-jour-cmpe-cattp-les-oyats-chd-la-candelie/cmp-centre-medico-psychologique-marmande",
        "archive": "https://web.archive.org/web/20261223022227id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/marmande/hdj-hopital-de-jour-cmpe-cattp-les-oyats-chd-la-candelie/cmp-centre-medico-psychologique-marmande",
        "pinned": "archive",
        "sha256": "644c8e8b43e976f27a730f5fa100fbd0733eb23f00774a34997e43fd40e91992",
        "file": "sante-fr-cmp-enfants-marmande-47i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-villeneuve-sur-lot-47i02": {
        "name": "Fiche « CMP enfants Villeneuve-sur-Lot L'Araucaria » (47I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Villeneuve-sur-Lot L'Araucaria (47I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/villeneuve-sur-lot/hdj-hopital-de-jour-cmp-cattp-lauraucaria-chd-la-candelie/cmp-centre-medico-psychologiquevilleneuvelot",
        "archive": "https://web.archive.org/web/20261223022311id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/villeneuve-sur-lot/hdj-hopital-de-jour-cmp-cattp-lauraucaria-chd-la-candelie/cmp-centre-medico-psychologiquevilleneuvelot",
        "pinned": "archive",
        "sha256": "79ca93930c143ef342fb95cb35f5399b5a71923ef5b450bead3359d57ffb265c",
        "file": "sante-fr-cmp-enfants-villeneuve-sur-lot-47i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-fumel-47i02": {
        "name": "Fiche « CMP enfants Fumel Las Limousines » (47I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Fumel Las Limousines (47I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/fumel/hdj-hopital-de-jour-cmp-cattp-fumel-chd-la-candelie/cmp-centre-medico-psychologique-las-limousines-fumel",
        "archive": "https://web.archive.org/web/20261223022353id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/fumel/hdj-hopital-de-jour-cmp-cattp-fumel-chd-la-candelie/cmp-centre-medico-psychologique-las-limousines-fumel",
        "pinned": "archive",
        "sha256": "8d56c579acb3e9cbc3e06086b5095f4dd8ba77ae37857095b494ceb5e99ffe27",
        "file": "sante-fr-cmp-enfants-fumel-47i02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-miramont-47i02": {
        "name": "Fiche « CMPI Miramont-de-Guyenne » (47I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMPI Miramont-de-Guyenne (47I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/miramont-de-guyenne/cmpe-soussial-chd-la-candelie/cmpi-centre-medico-psychologique-infantile-de-miramont",
        "archive": "https://web.archive.org/web/20261223000124id_/https://www.sante.fr/centre-medico-psychologique-cmp/miramont-de-guyenne/cmpe-soussial-chd-la-candelie/cmpi-centre-medico-psychologique-infantile-de-miramont",
        "pinned": "archive",
        "sha256": "ea90d96df083129277c6cdaea099952a3f0dc49840873145e82e93998abe9f27",
        "file": "sante-fr-cmp-enfants-miramont-47i02-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages of CMPs in the Cher (Aubigny-sur-Nère, Orval), the Indre
    # (La Châtre) and the Indre-et-Loire (CHIC Amboise-Château-Renault child CMPs).
    # The pages give no sector code: each is attached to the sector of its commune.
    # The other FINESS units of the sector stay listed after it (keep_finess). First
    # phone of each page (the CHIC switchboard for the two child CMPs).
    "sante-fr-cmp-aubigny-18g02": {
        "name": "Fiche « CMP adultes Aubigny-sur-Nère » (18G02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Aubigny-sur-Nère (18G02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/aubigny-sur-nere/cmp-adultes-aubigny/cmp-aubigny",
        "archive": "https://web.archive.org/web/20261223000205id_/https://www.sante.fr/centre-medico-psychologique-cmp/aubigny-sur-nere/cmp-adultes-aubigny/cmp-aubigny",
        "pinned": "archive",
        "sha256": "490b235e01fdd6fbf68fef886cf5987879ac5fb988e36fda22e164151487ca34",
        "file": "sante-fr-cmp-aubigny-18g02-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-orval-18g05": {
        "name": "Fiche « CMP adultes Orval » (18G05), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes Orval (18G05)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/orval/cmp-adultes-orval/cmp-orval",
        "archive": "https://web.archive.org/web/20261223000248id_/https://www.sante.fr/centre-medico-psychologique-cmp/orval/cmp-adultes-orval/cmp-orval",
        "pinned": "archive",
        "sha256": "2d4df7578b66511795d9ab8c8b0bd8c592a2854d11cd5b2f2505794c3f475389",
        "file": "sante-fr-cmp-orval-18g05-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-la-chatre-36g03": {
        "name": "Fiche « CMP adultes La Châtre » (36G03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adultes La Châtre (36G03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/la-chatre/ch-chateauroux-site-de-la-chatre/cmp-la-chatre",
        "archive": "https://web.archive.org/web/20261223000329id_/https://www.sante.fr/centre-hospitalier-ch/la-chatre/ch-chateauroux-site-de-la-chatre/cmp-la-chatre",
        "pinned": "archive",
        "sha256": "04aecd101c9dfa6bc8da2a21cc1ee74e728bbb8e01ec30d83670d36e61567832",
        "file": "sante-fr-cmp-la-chatre-36g03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-amboise-37i01": {
        "name": "Fiche « CMP infanto-juvénile Amboise » (37I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile Amboise (37I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/amboise/chic-amboise-hopital-robert-debre/cmp-infanto-juvenile-amboise",
        "archive": "https://web.archive.org/web/20261223000439id_/https://www.sante.fr/centre-hospitalier-ch/amboise/chic-amboise-hopital-robert-debre/cmp-infanto-juvenile-amboise",
        "pinned": "archive",
        "sha256": "75bdce2797142ead35b8426e23114982adc7fa4242239510757b717165f2e8ff",
        "file": "sante-fr-cmp-infanto-juvenile-amboise-37i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-infanto-juvenile-chateau-renault-37i01": {
        "name": "Fiche « CMP infanto-juvénile Château-Renault » (37I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP infanto-juvénile Château-Renault (37I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-ch/chateau-renault/chic-chateau-renault-hop-dr-j-delaneau/cmp-infanto-juvenile-chateau-renault",
        "archive": "https://web.archive.org/web/20261223000524id_/https://www.sante.fr/centre-hospitalier-ch/chateau-renault/chic-chateau-renault-hop-dr-j-delaneau/cmp-infanto-juvenile-chateau-renault",
        "pinned": "archive",
        "sha256": "69b0dc418fc0fd7d690bc7f038d4335d5c73ef8089c2a08c0dc45e0a17ea3517",
        "file": "sante-fr-cmp-infanto-juvenile-chateau-renault-37i01-2026.html",
        "keep_finess": True,
    },
    # Pages of the Fondation Bon Sauveur (Bégard) directory for its child and
    # adolescent CMPs (CMPEA) of Guingamp (in Pabu), Lannion and Paimpol, pôle
    # infanto-juvénile. The pages give no sector code: each is attached to 22I01, the
    # child sector of its commune. The FINESS units stay listed after them
    # (keep_finess).
    "fbs-cmpea-guingamp-22i01": {
        "name": "Annuaire des structures, « CMPEA de Guingamp », Fondation Bon Sauveur, décembre 2026",
        "title": "Fondation Bon Sauveur, CMPEA de Guingamp (22I01)",
        "edition": "décembre 2026",
        "url": "https://www.fondationbonsauveur.com/annuaire-des-structures-192/cmpea-de-guingamp-107.html",
        "archive_pending": True,
        "sha256": "330669c68a60ca3d40810d1a25bef6447462167a063f80411f687b85f042e93a",
        "file": "fbs-cmpea-guingamp-22i01-2026.html",
        "keep_finess": True,
    },
    "fbs-cmpea-lannion-22i01": {
        "name": "Annuaire des structures, « CMPEA de Lannion », Fondation Bon Sauveur, décembre 2026",
        "title": "Fondation Bon Sauveur, CMPEA de Lannion (22I01)",
        "edition": "décembre 2026",
        "url": "https://www.fondationbonsauveur.com/annuaire-des-structures-192/cmpea-de-lannion-63.html",
        "archive_pending": True,
        "sha256": "9dfe9fa0f38503d3cdb6b716d2c71b232bcdcccc9eb976b9987af6e1168914a4",
        "file": "fbs-cmpea-lannion-22i01-2026.html",
        "keep_finess": True,
    },
    "fbs-cmpea-paimpol-22i01": {
        "name": "Annuaire des structures, « CMPEA de Paimpol », Fondation Bon Sauveur, décembre 2026",
        "title": "Fondation Bon Sauveur, CMPEA de Paimpol (22I01)",
        "edition": "décembre 2026",
        "url": "https://www.fondationbonsauveur.com/annuaire-des-structures-192/cmpea-de-paimpol-113.html",
        "archive_pending": True,
        "sha256": "5f64c610fa3447a4981b94f8870ab8bc38b119df7ffb03e8fe76780db6265ba5",
        "file": "fbs-cmpea-paimpol-22i01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) page of the CH Vichy child CMP (patients aged 3 to 16). The
    # page gives no sector code: it is attached to 03I02, the child sector of Vichy.
    # The other FINESS units of the sector stay listed after it (keep_finess). First
    # phone of the page.
    "sante-fr-cmp-enfants-vichy-03i02": {
        "name": "Fiche « CMP enfants Vichy » (03I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Vichy (03I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/vichy/cmp-enfants-vichy/cmp-enfants-vichy",
        "archive_pending": True,
        "sha256": "daf1dd07afd57d2a5b4985034cb0e70aae8c67a9fba775191a62b4dc38f031c2",
        "file": "sante-fr-cmp-enfants-vichy-03i02-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) pages of child and teen CMPs in Blois (41I01), Dreux (28I03) and
    # Chartres (28I02). The pages give no sector code: each is attached to the child
    # sector of its commune. The other FINESS units of the sector stay listed after
    # it (keep_finess). First phone of each page (the hospital switchboard for
    # Chartres).
    "sante-fr-cmp-enfant-blois-41i01": {
        "name": "Fiche « CMP enfants Blois » (41I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Blois (41I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/blois/cmp-enfants-blois/cmp-enfant-blois",
        "archive": "https://web.archive.org/web/20261223001306id_/https://www.sante.fr/centre-medico-psychologique-cmp/blois/cmp-enfants-blois/cmp-enfant-blois",
        "pinned": "archive",
        "sha256": "0702a99fe0936c3e9dc36d8ff539e00a6ad1f81d56d8ddd31d3e9fa048d3cfbc",
        "file": "sante-fr-cmp-enfant-blois-41i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-adolescents-blois-41i01": {
        "name": "Fiche « CMP adolescents Blois » (41I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP adolescents Blois (41I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/blois/cmp-adolescents-blois",
        "archive": "https://web.archive.org/web/20261223001347id_/https://www.sante.fr/centre-medico-psychologique-cmp/blois/cmp-adolescents-blois",
        "pinned": "archive",
        "sha256": "661796f699f0cb41e139a6e5754ef5867e7b7d80a3bacdb5a39e7a81245fc287",
        "file": "sante-fr-cmp-adolescents-blois-41i01-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-ados-perinat-dreux-28i03": {
        "name": "Fiche « CMP enfants et adolescents Dreux » (28I03), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants et adolescents Dreux (28I03)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/dreux/cmp-enfants-ados-perinat-dreux",
        "archive": "https://web.archive.org/web/20261223001929id_/https://www.sante.fr/centre-medico-psychologique-cmp/dreux/cmp-enfants-ados-perinat-dreux",
        "pinned": "archive",
        "sha256": "92d7cec86a7af112dcf46c1939dc203341ebf8e4cb5c4c1f6d2d36a7abe11599",
        "file": "sante-fr-cmp-enfants-ados-perinat-dreux-28i03-2026.html",
        "keep_finess": True,
    },
    "sante-fr-cmp-enfants-ados-perinat-chartres-28i02": {
        "name": "Fiche « CMP enfants et adolescents Chartres » (28I02), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants et adolescents Chartres (28I02)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/chartres/cmp-enfants-ados-perinat-chartres",
        "archive": "https://web.archive.org/web/20261223002008id_/https://www.sante.fr/centre-medico-psychologique-cmp/chartres/cmp-enfants-ados-perinat-chartres",
        "pinned": "archive",
        "sha256": "328cea7a83c32ef17b3fa91f22f898da8bf604b5b1bb87f2f8c6fcb111eb6e0b",
        "file": "sante-fr-cmp-enfants-ados-perinat-chartres-28i02-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) page of the CHD La Candélie child CMP La Goulfie in Agen (patients
    # aged 0 to 12). The page gives no sector code: it is attached to 47I01, the
    # child sector of Agen. The FINESS units stay listed after it (keep_finess).
    "sante-fr-cmp-enfants-agen-47i01": {
        "name": "Fiche « CMP enfants Agen La Goulfie » (47I01), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP enfants Agen La Goulfie (47I01)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/agen/hdj-hopital-de-jour-les-3-rosiers-cmpe-cattp-chd-la-candelie/cmp-centre-medico-psychologique-la-goulfie-agen",
        "archive": "https://web.archive.org/web/20261223002048id_/https://www.sante.fr/centre-hospitalier-specialise-de-lutte-contre-les-maladies-mentales/agen/hdj-hopital-de-jour-les-3-rosiers-cmpe-cattp-chd-la-candelie/cmp-centre-medico-psychologique-la-goulfie-agen",
        "pinned": "archive",
        "sha256": "805cf95b65a0a36fceb66547b20aefa4c4c55ca71ccb02eafbdc6c51051d3b4a",
        "file": "sante-fr-cmp-enfants-agen-47i01-2026.html",
        "keep_finess": True,
    },
    # Santé.fr (ROR) page of the adult CMP L'Acampado in Châteaurenard (patients
    # aged 18 to 65, "secteur PASD" of the CH Montfavet). The page gives no ANAP
    # code: it is attached to 13G27, the adult sector of Châteaurenard. It confirms
    # the address and phone FINESS gave.
    "sante-fr-cmp-acampado-chateaurenard-13g27": {
        "name": "Fiche « CMP L'Acampado, Châteaurenard, secteur PASD » (13G27), Santé.fr, décembre 2026",
        "title": "Santé.fr, CMP L'Acampado, Châteaurenard (13G27)",
        "edition": "décembre 2026",
        "url": "https://www.sante.fr/centre-medico-psychologique-cmp/chateaurenard/cmp-l-acampado-chateaurenard-secteur-pasd/cmp-l-acampado-chateaurenard-secteur-pasd",
        "archive": "https://web.archive.org/web/20261223002133id_/https://www.sante.fr/centre-medico-psychologique-cmp/chateaurenard/cmp-l-acampado-chateaurenard-secteur-pasd/cmp-l-acampado-chateaurenard-secteur-pasd",
        "pinned": "archive",
        "sha256": "a203cc2c78ae6b6c7ccb5b5c343ac55d96a573f166d9e8fac0e712256cf92bf9",
        "file": "sante-fr-cmp-acampado-chateaurenard-13g27-2026.html",
    },
    # Sector pages of the GHT Psy Sud Paris (GH Paul Guiraud and EPS Erasme), the hospitals of these
    # sectors: communes and structures of each sector, site updated in 2025-2026. They replace the 2018
    # Psycom guides of the 92 and 94 and the Santé.fr fiches of these sectors (replace), several of which
    # gave old addresses (CMP of Choisy-le-Roi at 1 avenue Pablo Picasso, moved to the ZAC du port).
    # Rows: CMP, CATTG, day hospitals and CASA; not the mobile teams, wards and flats. Not the CATTG of
    # Boulogne-Billancourt (postcode 91200 on the page, the CMP's address) nor the day hospital of
    # Villejuif (no address).
    "psysudparis-92g09": {
        "name": "Secteur 92G09 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G09",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g09",
        "archive": "https://web.archive.org/web/20261223002223id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g09",
        "pinned": "archive",
        "sha256": "b9193ff2d603c62d6a5cf7c6197f1a1dcad2c4f5e8b467ae7c1b2220d4c3ab64",
        "file": "psysudparis-92g09-2026.html",
        "replace": True,
    },
    "psysudparis-92g13": {
        "name": "Secteur 92G13 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G13",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g13",
        "archive": "https://web.archive.org/web/20261223002311id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g13",
        "pinned": "archive",
        "sha256": "26d449b5d8b35a1daf0df222ff12d05fabccddc3af5de45c2105199063483cb1",
        "file": "psysudparis-92g13-2026.html",
        "replace": True,
    },
    "psysudparis-92g16": {
        "name": "Secteur 92G16 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G16",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g16",
        "archive": "https://web.archive.org/web/20261223002341id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g16",
        "pinned": "archive",
        "sha256": "974a2266cae8748fd78f8ae677c81c485a6908831257e8d145658c5858ff0a2a",
        "file": "psysudparis-92g16-2026.html",
        "replace": True,
    },
    "psysudparis-92g17": {
        "name": "Secteur 92G17 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G17",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g17",
        "archive": "https://web.archive.org/web/20261223003553id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g17",
        "pinned": "archive",
        "sha256": "948eddd36bffc11aa08ba0ec346d281359125bac9fb75e6867c3e433345c8002",
        "file": "psysudparis-92g17-2026.html",
        "replace": True,
    },
    "psysudparis-92g18": {
        "name": "Secteur 92G18 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G18",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g18",
        "archive": "https://web.archive.org/web/20261223003633id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g18",
        "pinned": "archive",
        "sha256": "486f6f23352182426c8843d9f204e9dc180ff7f7ed6779ded80d10b438cbe3c1",
        "file": "psysudparis-92g18-2026.html",
        "replace": True,
    },
    "psysudparis-92g19": {
        "name": "Secteur 92G19 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G19",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g19",
        "archive": "https://web.archive.org/web/20261223003717id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g19",
        "pinned": "archive",
        "sha256": "6ae5acfdd01c50d9cd4d5e5b292683d1cf649b399611e00a67895ac332d560e4",
        "file": "psysudparis-92g19-2026.html",
        "replace": True,
    },
    "psysudparis-92g20": {
        "name": "Secteur 92G20 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G20",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g20",
        "archive": "https://web.archive.org/web/20261223003759id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g20",
        "pinned": "archive",
        "sha256": "237bf6c2a4a4b646b61d234aa44c709954b81857c9588f4d85f6117b181d9107",
        "file": "psysudparis-92g20-2026.html",
        "replace": True,
    },
    "psysudparis-92g21": {
        "name": "Secteur 92G21 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G21",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g21",
        "archive": "https://web.archive.org/web/20261223003840id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g21",
        "pinned": "archive",
        "sha256": "14191c91464e719cd80e7014ea7c6253eae26fd063dea2d1d5ea37dc54f9b5d1",
        "file": "psysudparis-92g21-2026.html",
        "replace": True,
    },
    "psysudparis-92g29": {
        "name": "Secteur 92G29 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92G29",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/92g29",
        "archive": "https://web.archive.org/web/20261223003922id_/https://www.psysudparis.fr/secteurs-soins/adulte/92g29",
        "pinned": "archive",
        "sha256": "f959154e665ec5a3866b1ffd17fea328423d05b1d9790e84f13afaf3644af852",
        "file": "psysudparis-92g29-2026.html",
        "replace": True,
    },
    "psysudparis-94g10": {
        "name": "Secteur 94G10 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 94G10",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/94g10",
        "archive": "https://web.archive.org/web/20261223004003id_/https://www.psysudparis.fr/secteurs-soins/adulte/94g10",
        "pinned": "archive",
        "sha256": "699113fcd711388c8ea0af33d6051e2b23bae42cd1ca28139296fcf31ac065d8",
        "file": "psysudparis-94g10-2026.html",
        "replace": True,
    },
    "psysudparis-94g11": {
        "name": "Secteur 94G11 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 94G11",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/94g11",
        "archive": "https://web.archive.org/web/20261223004049id_/https://www.psysudparis.fr/secteurs-soins/adulte/94g11",
        "pinned": "archive",
        "sha256": "fcde24c9350712b5aa5eb826d37031ee3adcb846c94f879bcdcc0651e2450aa0",
        "file": "psysudparis-94g11-2026.html",
        "replace": True,
    },
    "psysudparis-94g13": {
        "name": "Secteur 94G13 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 94G13",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/94g13",
        "archive": "https://web.archive.org/web/20261223004131id_/https://www.psysudparis.fr/secteurs-soins/adulte/94g13",
        "pinned": "archive",
        "sha256": "cf303b9ceac31f52ab5b0e09f869680a3afaa286cb31191d3d30ce0b4f2f9e7f",
        "file": "psysudparis-94g13-2026.html",
        "replace": True,
    },
    "psysudparis-94g15": {
        "name": "Secteur 94G15 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 94G15",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/94g15",
        "archive": "https://web.archive.org/web/20261223004250id_/https://www.psysudparis.fr/secteurs-soins/adulte/94g15",
        "pinned": "archive",
        "sha256": "3d0a62225f02d8b90c8fecb96cf515ea5fe578dd119902aef2a6da7ce70140f0",
        "file": "psysudparis-94g15-2026.html",
        "replace": True,
    },
    "psysudparis-94g17": {
        "name": "Secteur 94G17 (adultes), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 94G17",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/adulte/94g17",
        "archive": "https://web.archive.org/web/20261223004409id_/https://www.psysudparis.fr/secteurs-soins/adulte/94g17",
        "pinned": "archive",
        "sha256": "2a4f621e956befe84696ff7e9da0f94a90b33f7db317603a07ac916790d67544",
        "file": "psysudparis-94g17-2026.html",
        "replace": True,
    },
    "psysudparis-92i05": {
        "name": "Secteur 92I05 (enfants et adolescents), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92I05",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/92i05",
        "archive": "https://web.archive.org/web/20261223004452id_/https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/92i05",
        "pinned": "archive",
        "sha256": "6065815b62866b0305151a6fc2f620860278f7a8db68e80a30af2466d133c0a7",
        "file": "psysudparis-92i05-2026.html",
        "replace": True,
    },
    "psysudparis-92i06": {
        "name": "Secteur 92I06 (enfants et adolescents), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92I06",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/92i06",
        "archive": "https://web.archive.org/web/20261223004532id_/https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/92i06",
        "pinned": "archive",
        "sha256": "2c046dc0469fee8717fbcea26b4983d8e08db82c84c7c409639701b0ef05e05e",
        "file": "psysudparis-92i06-2026.html",
        "replace": True,
    },
    "psysudparis-92i07": {
        "name": "Secteur 92I07 (enfants et adolescents), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 92I07",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/92i07",
        "archive": "https://web.archive.org/web/20261223004615id_/https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/92i07",
        "pinned": "archive",
        "sha256": "ac08cd9038a1b9e72ec3db9e526303a1343f4a5fe287efd7a7aea1d3fa367bdc",
        "file": "psysudparis-92i07-2026.html",
        "replace": True,
    },
    "psysudparis-94i06": {
        "name": "Secteur 94I06 (enfants et adolescents), GHT Psy Sud Paris, décembre 2026",
        "title": "GHT Psy Sud Paris, secteur 94I06",
        "edition": "décembre 2026",
        "url": "https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/94i06",
        "archive": "https://web.archive.org/web/20261223004736id_/https://www.psysudparis.fr/secteurs-soins/enfant-adolescent/94i06",
        "pinned": "archive",
        "sha256": "5d259493fdf6a0eb84747876620bd3600d9d582b8f8626f17f28d40d490ad2f4",
        "file": "psysudparis-94i06-2026.html",
        "replace": True,
    },
    # Pole leaflets of the Hôpitaux Paris Est Val-de-Marne (ex Hôpitaux de Saint-Maurice and CH Les
    # Murets), the hospital of these sectors, 2024-2026: communes and structures of each pole. They
    # replace the 2018 Psycom guide of the 94 and the Santé.fr fiches of these sectors (replace). The
    # 94I03/04 leaflet covers two sectors: its structures go to 94I03 (Alfortville, Charenton-le-Pont,
    # Maisons-Alfort) or 94I04 (Choisy-le-Roi) by commune. Rows: CMP, CATTP, day hospitals, CASA and
    # crisis reception; not the wards, mobile teams, home care, post-cure homes and flats.
    "hpevm-94g01": {
        "name": "Plaquette du pôle 94G01 (adultes), Hôpitaux Paris Est Val-de-Marne, janvier 2026",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94G01",
        "edition": "janvier 2026",
        "url": "https://hpevm.fr/Ressources/FCK/plaquette_P%C3%B4le_94G01.pdf",
        "archive": "https://web.archive.org/web/20261223004823id_/https://hpevm.fr/Ressources/FCK/plaquette_P%C3%B4le_94G01.pdf",
        "pinned": "archive",
        "sha256": "59caac12060c6e78431e95fd9a2668720de71c070856c4c6009db01cc7660975",
        "file": "hpevm-94g01-2026.pdf",
        "replace": True,
    },
    "hpevm-94g02": {
        "name": "Plaquette du pôle 94G02 (adultes), Hôpitaux Paris Est Val-de-Marne, mars 2024",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94G02",
        "edition": "mars 2024",
        "url": "https://hpevm.fr/Ressources/FCK/plaquetteP%C3%B4le94G02_2024_web.pdf",
        "archive": "https://web.archive.org/web/20261223004854id_/https://hpevm.fr/Ressources/FCK/plaquetteP%C3%B4le94G02_2024_web.pdf",
        "pinned": "archive",
        "sha256": "9dfbee7082f1b854c95376fffc68dec68702b00d05ad9252c82288af29d04efa",
        "file": "hpevm-94g02-2024.pdf",
        "replace": True,
    },
    "hpevm-94g03": {
        "name": "Plaquette du pôle 94G03 (adultes), Hôpitaux Paris Est Val-de-Marne, mars 2024",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94G03",
        "edition": "mars 2024",
        "url": "https://hpevm.fr/Ressources/FCK/plaquetteP%C3%B4le94G03_2024_web.pdf",
        "archive": "https://web.archive.org/web/20261223004926id_/https://hpevm.fr/Ressources/FCK/plaquetteP%C3%B4le94G03_2024_web.pdf",
        "pinned": "archive",
        "sha256": "8100a38cec076d75965343cc814bbb247be342c7566625f1213f2fed7bcee4ea",
        "file": "hpevm-94g03-2024.pdf",
        "replace": True,
    },
    "hpevm-94g04": {
        "name": "Plaquette du pôle 94G04 (adultes), Hôpitaux Paris Est Val-de-Marne, mai 2024",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94G04",
        "edition": "mai 2024",
        "url": "https://hpevm.fr/Ressources/FCK/plaquette_P%C3%B4le94G04_Mai_2024.pdf",
        "archive": "https://web.archive.org/web/20261223004959id_/https://hpevm.fr/Ressources/FCK/plaquette_P%C3%B4le94G04_Mai_2024.pdf",
        "pinned": "archive",
        "sha256": "29d88931c10f748c7a532d60a13f3e838c0ad208932b7b3534d56bb087aee459",
        "file": "hpevm-94g04-2024.pdf",
        "replace": True,
    },
    "hpevm-94g05": {
        "name": "Plaquette du pôle 94G05 (adultes), Hôpitaux Paris Est Val-de-Marne, mars 2024",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94G05",
        "edition": "mars 2024",
        "url": "https://hpevm.fr/Ressources/FCK/plaquetteP%C3%B4le94G05_2024_web.pdf",
        "archive": "https://web.archive.org/web/20261223005031id_/https://hpevm.fr/Ressources/FCK/plaquetteP%C3%B4le94G05_2024_web.pdf",
        "pinned": "archive",
        "sha256": "c6f5ac7c50fe512f915634b4165ac242284c4d0abd7c3cbb2398ae0f028e9c6d",
        "file": "hpevm-94g05-2024.pdf",
        "replace": True,
    },
    "hpevm-94g16": {
        "name": "Plaquette du pôle 94G16 (adultes), Hôpitaux Paris Est Val-de-Marne, février 2026",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94G16",
        "edition": "février 2026",
        "url": "https://hpevm.fr/Ressources/FCK/plaquette_P%C3%B4le_94G16_2026.pdf",
        "archive": "https://web.archive.org/web/20261223005100id_/https://hpevm.fr/Ressources/FCK/plaquette_P%C3%B4le_94G16_2026.pdf",
        "pinned": "archive",
        "sha256": "5f59e5424d03eaf6146b5cf504cd92973cea86cf96628f204cdff4c45bf63dd5",
        "file": "hpevm-94g16-2026.pdf",
        "replace": True,
    },
    "hpevm-94i02": {
        "name": "Plaquette du pôle 94I02 (enfants et adolescents), Hôpitaux Paris Est Val-de-Marne, mars 2024",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94I02",
        "edition": "mars 2024",
        "url": "https://hpevm.fr/Ressources/FCK/plaquette-P%C3%B4le-94I02CCASA_2024.pdf",
        "archive_pending": True,
        "sha256": "00acd587241ff778bdfb31a89c5ff79f5c4d3ab88e1b238db585254afe160449",
        "file": "hpevm-94i02-2024.pdf",
        "replace": True,
    },
    "hpevm-94i0304": {
        "name": "Plaquette du pôle 94I03/94I04 (enfants et adolescents), Hôpitaux Paris Est Val-de-Marne, mai 2024",
        "title": "Hôpitaux Paris Est Val-de-Marne, plaquette du pôle 94I03/94I04",
        "edition": "mai 2024",
        "url": "https://hpevm.fr/Ressources/FCK/plaquette-Pole-94i03-04.pdf",
        "archive": "https://web.archive.org/web/20261223005204id_/https://hpevm.fr/Ressources/FCK/plaquette-Pole-94i03-04.pdf",
        "pinned": "archive",
        "sha256": "183e7856972e59982aa785ebfe2b7d9f2229846381b30929b2fea24e010531e7",
        "file": "hpevm-94i0304-2024.pdf",
        "replace": True,
    },
    # Leaflet of the CH Théophile Roussel (Montesson), the hospital of the child sectors 92I02-I04
    # (and 78I03, already covered by the 2026 Psycom guide of the 78), May 2026: communes and structures
    # of each sector, sector code in the headings. It replaces the 2018 Psycom guide of the 92 and the
    # Santé.fr fiche of 92I04 (replace). Rows: CMP, CATTG, CMPP, day hospitals and the Galileo
    # adolescent centre; not the Montesson wards and mobile teams.
    "chtr-plaquette-2026": {
        "name": "Plaquette de présentation du CH Théophile Roussel, pôle de psychiatrie de l'enfant et de l'adolescent, mai 2026",
        "title": "CH Théophile Roussel, plaquette de présentation 2026",
        "edition": "mai 2026",
        "url": "https://www.th-roussel.fr/wp-content/uploads/2026/05/Plaquette_presentation_CHTR_2026.pdf",
        "archive": "https://web.archive.org/web/20261223005239id_/https://www.th-roussel.fr/wp-content/uploads/2026/05/Plaquette_presentation_CHTR_2026.pdf",
        "pinned": "archive",
        "sha256": "96e9a03462cbdf76eeeac92518cf7cad257bc1e53822db43242302d343c0cb1f",
        "file": "chtr-plaquette-2026.pdf",
        "replace": True,
    },
    # Child psychiatry pages of the CHI de Créteil (WordPress, modified March and November 2026).
    # 94I01 (secteur 94/01, CMP run by the UDSM) lists all the sector's structures: it replaces the 2018
    # Psycom guide (replace); the Plessis-Trévise CMP is moving and its communes go to Villiers and
    # Champigny. The 94I05 page describes the university service, not all its CMP: its Créteil CMP
    # (moved to the Maison de l'Enfant et de la Famille) and ESCAPAD go first, the other CMP of the
    # guide staying listed (first).
    "chic-pedopsy-secteur-1": {
        "name": "Page « Psychiatrie de l’Enfant et de l’Adolescent / Secteur 1 », Centre hospitalier intercommunal de Créteil, mars 2026",
        "title": "CHI de Créteil, pédopsychiatrie secteur 1",
        "edition": "mars 2026",
        "url": "https://www.chicreteil.fr/offre-de-soin/pedopsychiatrie-secteur-1/",
        "archive": "https://web.archive.org/web/20261223005313id_/https://www.chicreteil.fr/offre-de-soin/pedopsychiatrie-secteur-1/",
        "pinned": "archive",
        "sha256": "a1b6a5e596795cc67c5358a1aaf145db8cf23cc5b6d7ae68f2a3afcfebe56b48",
        "file": "chic-pedopsy-secteur-1-2026.html",
        "replace": True,
    },
    "chic-pedopsy-secteur-5": {
        "name": "Page « Psychiatrie de l’Enfant et de l’Adolescent / 5ème intersecteur », Centre hospitalier intercommunal de Créteil, novembre 2026",
        "title": "CHI de Créteil, pédopsychiatrie 5ème intersecteur",
        "edition": "novembre 2026",
        "url": "https://www.chicreteil.fr/offre-de-soin/pedopsychiatrie-secteur-5/",
        "archive": "https://web.archive.org/web/20261223005359id_/https://www.chicreteil.fr/offre-de-soin/pedopsychiatrie-secteur-5/",
        "pinned": "archive",
        "sha256": "637374aa0786e21c02ffaa6666c1957d2592b72ef7fc1ca9c95482fe1ceff613",
        "file": "chic-pedopsy-secteur-5-2026.html",
        "first": True,
    },
    # Contacts page of the psychiatry service of the Hôpitaux universitaires Henri Mondor (psy-mondor.fr,
    # updated 21 November 2024), the hospital of 94G06-G08: its two CMP and the shared-care consultation
    # (DSP) at Albert-Chenevier. No sector codes: as in the 2018 Psycom guide (and the 2019 CMP Aristote
    # leaflet of the AP-HP), Aristote serves 94G06 (Maisons-Alfort) and 94G07 (Créteil), Mozart 94G08
    # (Boissy-Saint-Léger). It replaces the guide (replace), whose 94G08 CMP still had its pre-2019
    # address; not the wards and therapeutic flats.
    "psy-mondor-contacts-2024": {
        "name": "Page « Adresses et contacts téléphoniques », psychiatrie des hôpitaux universitaires Henri Mondor, novembre 2024",
        "title": "Psychiatrie Henri Mondor, adresses et contacts",
        "edition": "novembre 2024",
        "url": "https://www.psy-mondor.fr/_md_psy.php?id=contacts",
        "archive": "https://web.archive.org/web/20261223005452id_/https://www.psy-mondor.fr/_md_psy.php?id=contacts",
        "pinned": "archive",
        "sha256": "4bd98aeaa766f68e2ee3857dd982b6590817f651cc2eef12c5fa12f386c1fc68",
        "file": "psy-mondor-contacts-2024.html",
        "replace": True,
    },
    # Pages of the CMPs of the EPS Roger Prévot for 92G04 (Levallois-Perret) and 92G05 (La Garenne-Colombes),
    # the two north Hauts-de-Seine sectors without Santé.fr fiche: undated, consulted in December 2026, first in
    # their sector before the 2018 Psycom guide, which stays cited with its own date. Wayback capture pending.
    "eps-roger-prevot-cmp-92g04-levallois-perret": {
        "name": "Page « CMP adultes de Levallois-Perret » (92G04), site de l'EPS Roger Prévot, consultée en décembre 2026",
        "title": "EPS Roger Prévot, CMP adultes de Levallois-Perret (92G04)",
        "edition": "consultée en décembre 2026",
        "url": "https://www.eps-rogerprevot.fr/0/9/6/21",
        "archive_pending": True,
        "sha256": "cc0ab20677e1033b3b8eae43fef5154f8bc62cccd2dfc1ce50547fe25124253f",
        "file": "eps-roger-prevot-cmp-92g04-levallois-perret-2026.html",
        "first": True,
    },
    "eps-roger-prevot-cmp-92g05-la-garenne-colombes": {
        "name": "Page « CMP adultes de La Garenne-Colombes » (92G05), site de l'EPS Roger Prévot, consultée en décembre 2026",
        "title": "EPS Roger Prévot, CMP adultes de La Garenne-Colombes (92G05)",
        "edition": "consultée en décembre 2026",
        "url": "https://www.eps-rogerprevot.fr/92G05-CMP/9/6/25",
        "archive_pending": True,
        "sha256": "6a1b5ff55dc46c3d3a26f10792a2ac5b9a25ff7ea1cd383cb03c7fdac1905c9b",
        "file": "eps-roger-prevot-cmp-92g05-la-garenne-colombes-2026.html",
        "first": True,
    },
}


def source_path(key: str) -> Path:
    """
    Local path of a document of PDF_SOURCES.

    Parameters
    ----------
    key : str
        Key of PDF_SOURCES, e.g. "hdf-arrete".

    Returns
    -------
    Path
        Path in the git-ignored PDF directory (next to the Psycom guides).
    """
    return PDF_DIR / PDF_SOURCES[key]["file"]


def guide_entry(key: str) -> dict[str, str]:
    """
    The "guides" entry of the data file for a document of PDF_SOURCES: the
    fields the web app needs to cite it (the hash and the local file name
    only matter to the build).

    Parameters
    ----------
    key : str
        Key of PDF_SOURCES, e.g. "ghr-cmp".

    Returns
    -------
    dict[str, str]
        E.g. ``{"name": "annuaire des CMP ...", "title": "...", "edition":
        "février 2025", "url": "https://www.f2rsmpsy.fr/fichs/32486.pdf",
        "archive": "https://web.archive.org/web/20251226061000id_/https://..."}``,
        without "archive" while it is pending ("archive_pending").
    """
    return {k: PDF_SOURCES[key][k] for k in ("name", "title", "edition", "url", "archive") if k in PDF_SOURCES[key]}
