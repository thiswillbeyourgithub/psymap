# psymap

> Fonctionne uniquement pour l'**Île-de-France** pour l'instant (Paris, 77, 78, 91, 92, 93, 94, 95). Vérifiez toujours le résultat dans le guide source.

Trouver en quelques secondes le **secteur de psychiatrie** (adulte et infanto-juvénile) d'un patient à partir de son adresse, avec le ou les numéros de téléphone du secteur (CMP en premier), et imprimer une fiche pour le patient.

Les données sont extraites automatiquement des [guides santé mentale du Psycom](https://www.psycom.org/sorienter/les-guides-sante-mentale/) (un guide par département). Chaque résultat cite sa source : un lien vers le PDF du guide à la bonne page (`#page=N`).

Démo en ligne : <https://psymap.olicorne.org>.

Par [Olivier Cornelis](https://olicorne.org). Projet développé avec [Claude Code](https://claude.com/claude-code). Licence AGPLv3 (voir `LICENSE`).

## Utilisation

### Recherche simple

Tapez une adresse, une rue ou une commune, par exemple :

- `40 rue de l'abbé groult paris 15` : la tranche de numéros qui contient le 40, et ses secteurs ;
- `rue hoche 51 93100` : numéro après la rue, code postal ;
- `Étampes` : commune partagée entre plusieurs secteurs, avec chaque quartier ;
- `saint ou` : saisie partielle, avec des propositions de communes ;
- `vincenes` : faute de frappe, avec « Vouliez-vous dire : Vincennes » ;
- `Paris 15e` : les secteurs de l'arrondissement (le secteur dépend alors de la rue) ;
- `75G16` ou `75g02` : la fiche du secteur (un secteur commun comme 75G01-02 est trouvé par chacun de ses codes). Sans département, `g18` ou `i05` donne ce secteur dans chaque département ;
- `cmp javel`, `cattp rochefort`, `hopital de jour` : les structures dont le nom contient ces mots. Les sigles courants sont reconnus dans les deux sens : `centre medico psychologique artemisia` trouve « CMP Artemisia », et `hdj` trouve les « Hôpital de jour ».
- `cmp amsterdam` : à Paris, le nom donné à une structure par le guide du GHU Paris, quand le guide Psycom l'appelle seulement « CMP » (voir « Noms du guide GHU Paris »).

Quand la saisie est ambiguë (rue sans ville, rue partagée sans numéro, numéro hors des tranches listées, parité douteuse), tous les résultats possibles sont affichés avec un avertissement.

La requête est reprise dans l'URL (`#q=...`), un résultat peut donc être mis en favori ou partagé.

### Recherches récentes

Quand la barre de recherche est vide, les 5 dernières recherches qui ont donné un résultat sont proposées sous forme de boutons. Une recherche est retenue après une pause de 2 secondes dans la frappe, ou tout de suite avec Entrée (les lettres tapées en chemin, comme « 12 rue l », ne sont pas gardées). Chacune est effacée 72 heures après avoir été cherchée pour la dernière fois, et le lien « Effacer » les supprime toutes. Elles restent dans le stockage local de ce navigateur et ne sont jamais envoyées.

### Adulte, enfant ou les deux

Les boutons « Adulte et enfant », « Adulte » et « Enfant / ado » sous la barre de recherche restreignent les secteurs et les structures affichés. Le choix est gardé d'une visite à l'autre (stockage local du navigateur). Un code secteur tapé (`75I07`) est toujours affiché.

### Recherche avancée

Le bouton « Recherche avancée » remplace la barre de recherche par trois champs avec autocomplétion : d'abord la commune (nom, code postal, ou « Paris (tous les arrondissements) »), puis la voie, puis le numéro. Les fautes de frappe sont tolérées et signalées par « Vouliez-vous dire ». Flèches haut et bas pour choisir, Entrée pour valider.

Le champ voie n'est actif que pour les communes dont le guide donne un index des rues (Paris, Saint-Denis, Montreuil). Pour les autres communes, le secteur dépend de la commune ou du quartier, affiché directement.

### Structures intersectorielles, non sectorisées et urgences

En plus des fiches secteur, les guides listent des structures par zone de proximité (intersectorielles, non sectorisées) et les services d'urgences. Elles sont cherchables par leur nom (« sau necker », « emapsy ») et par le titre de leur liste (« urgences pédiatriques »).

Sur la fiche d'un secteur, elles apparaissent dans des groupes repliés dont le titre dit le lien avec le secteur :

- structures intersectorielles, non sectorisées ou urgences **desservant ce secteur** (le guide cite le secteur) ;
- autres structures de la **zone de proximité**, non rattachées à ce secteur ;
- services d'urgences et structures **pour tout le département**.

Chacune porte une étiquette encadrée avec sa catégorie (« Intersectoriel », « Non sectorisé », « Urgences »), les secteurs qu'elle dessert et le titre de sa liste dans le guide, pour ne jamais la confondre avec une structure propre au secteur. Seules celles de l'âge de la fiche (adulte ou enfant) sont montrées. Une structure déjà imprimée dans la fiche secteur n'est pas répétée.

### Fiche à imprimer pour le patient

Chaque structure (CMP, CATTP, hôpital de jour...) a une icône d'impression. Elle ouvre une page avec les coordonnées de la structure. Toute la fiche est modifiable sur place : cliquez dans le texte pour changer le titre, ajouter un message sous le titre (par exemple « Vous avez rendez-vous le 12/01 à 14 h dans ce CMP sectorisé. »), corriger un horaire ou rayer une ligne. « Rétablir le texte d'origine » annule toutes ces modifications. Le bouton « Imprimer » ouvre la fenêtre d'impression du navigateur, avec une mise en page noir sur blanc.

Pour mettre plusieurs structures sur la même fiche, cochez leurs cases (ou Maj+clic sur la ligne d'une structure), puis « Imprimer » dans la barre de sélection qui apparaît en bas. Le texte modifié n'est jamais enregistré ni envoyé : il disparaît en rechargeant la page.

### Adresse ou secteur introuvable

Quand l'adresse ou le secteur ne peut pas être trouvé, l'application affiche le numéro du **CPOA** (Centre Psychiatrique d'Orientation et d'Accueil, urgences psychiatriques régionales, à partir de 16 ans), tiré du guide de Paris.

### Thème

Thème violet jour / nuit (bouton soleil / lune dans la barre du haut). Par défaut, il suit le réglage du téléphone ou de l'ordinateur, puis garde le dernier choix.

### Confidentialité

La recherche est entièrement locale : le navigateur charge `data.jsonl` (environ 1,4 Mio, 220 Kio une fois compressé par le serveur) et cherche lui-même. Seul le bouton « Vérifier l'adresse » de la recherche simple envoie la saisie à un service externe, la [Base Adresse Nationale](https://adresse.data.gouv.fr/) (géocodeur `data.geopf.fr`), et uniquement au clic.

Ce qui est gardé dans le navigateur : le choix adulte/enfant, les 5 dernières recherches pendant 72 heures au plus (elles peuvent contenir l'adresse d'un patient, d'où la durée courte et le lien « Effacer ») et, le temps de l'onglet, les structures cochées pour l'impression. Rien de cela n'est envoyé. Sur un poste partagé, pensez à « Effacer ».

Mesure d'audience (optionnelle, désactivée par défaut) : si les variables `PSYMAP_UMAMI_*` sont définies, les pages chargent le script [umami](https://umami.is/), qui compte les visites sans cookie. L'adresse cherchée n'est jamais transmise : elle est dans la partie `#q=...` de l'URL, que le script ignore (`data-exclude-hash`). La démo en ligne utilise cette mesure.

## Installation et lancement

Les données (numéros de téléphone, adresses des structures) ne sont **pas versionnées** : elles sont générées à partir des PDF du Psycom, eux non plus pas versionnés. Une seule commande télécharge les PDF, construit les données et lance le site :

```sh
uv pip install -r requirements.txt   # pymupdf, fonttools, click, loguru, pytest

PSYMAP_DOWNLOAD_PDFS=1 python parser/build_data.py serve
```

puis ouvrir <http://127.0.0.1:8000>. Options de `serve` : `--host` (par exemple `0.0.0.0` pour le réseau local), `--port`, et `--rebuild` pour reconstruire les données même si elles existent déjà.

Le script est aussi lançable sans installation grâce à son en-tête PEP 723 : `uv run parser/build_data.py serve`.

Autres commandes :

```sh
python parser/build_data.py download         # télécharge les 8 guides Psycom et le guide GHU Paris dans data/psycom-guides-sante-mentale/
python parser/build_data.py build            # PDF -> web/data.jsonl (environ 1 min)
python parser/build_data.py fetch-communes   # met à jour la copie locale des communes officielles
python parser/build_data.py site-config      # affiche site-config.js (mesure d'audience, voir plus bas)
```

Pour mettre le site en ligne, lancez `build` puis copiez le dossier `web/` (avec `data.jsonl`) sur n'importe quel hébergement statique. Le site ne fonctionne pas ouvert en `file://`.

### Vérification des PDF

Les extracteurs dépendent de la mise en page exacte de chaque édition des guides. Le SHA-256 attendu de chaque PDF est donc écrit dans `GUIDES` (`parser/build_data.py`), à côté de son URL. Si le Psycom publie une nouvelle édition à la même adresse, la construction s'arrête avec un message explicite. On peut forcer la construction avec `PSYMAP_ALLOW_PDF_HASH_MISMATCH=1`, puis lancer les tests pour voir ce qui a changé.

### Noms du guide GHU Paris

Le guide Psycom de Paris nomme la plupart des structures par leur seul type (« CMP », « CATTP »). Le GHU Paris, qui gère l'essentiel de la psychiatrie parisienne, publie son propre « Guide des structures » (édition de janvier 2024) où les mêmes lieux ont un nom propre : le « CMP » du 7 rue de Bucarest (75G05-06) y est le « CMP Amsterdam ». `parser/ghu_parser.py` lit ce guide et rapproche ses structures de celles du guide Psycom par l'adresse et le type. Le nom GHU devient un alias : il est cherchable et affiché sous la structure (« Aussi appelé « CMP Amsterdam » (guide GHU Paris) »), sans remplacer le nom du guide Psycom.

Ce guide est facultatif : `download` le télécharge, comme `build` et `serve` avec `PSYMAP_DOWNLOAD_PDFS=1`, et son SHA-256 est vérifié comme celui des guides Psycom. S'il manque, ou si le site du GHU est injoignable, la construction continue sans alias, avec un avertissement. Le serveur du GHU coupe parfois le téléchargement en cours de route : il est alors retenté.

### Communes officielles

À chaque construction, la liste des communes d'Île-de-France est téléchargée depuis [geo.api.gouv.fr](https://geo.api.gouv.fr/). Elle sert à vérifier qu'aucune commune ne manque et à corriger les noms mal extraits. Chaque téléchargement réussi met à jour `data/geo-api-communes-idf.json`, qui est versionné : un changement apparaît dans `git diff`. Si le service est injoignable, la construction échoue, sauf avec `PSYMAP_ALLOW_LOCAL_COMMUNES=1` qui utilise cette copie locale.

### Variables d'environnement

Toutes sont désactivées par défaut, sauf `PSYMAP_UMAMI_DNT`. Une variable est activée avec `1`, `true`, `yes` ou `on`. Voir aussi `env.example`.

| Variable | Effet |
|---|---|
| `PSYMAP_DOWNLOAD_PDFS` | `build` et `serve` téléchargent les PDF manquants (URL écrites dans `GUIDES`, et `GHU_GUIDE` dans `parser/ghu_parser.py`). Sinon la construction s'arrête et indique les guides Psycom manquants (le guide GHU Paris, facultatif, donne seulement un avertissement). |
| `PSYMAP_ALLOW_PDF_HASH_MISMATCH` | Accepte un PDF dont le SHA-256 diffère de celui attendu, avec un avertissement. |
| `PSYMAP_ALLOW_LOCAL_COMMUNES` | Utilise `data/geo-api-communes-idf.json` si geo.api.gouv.fr est injoignable. |
| `PSYMAP_UMAMI_URL` | Adresse du script umami (par exemple `https://u.example.org/script.js`). Avec `PSYMAP_UMAMI_WEBSITE_ID`, active la mesure d'audience. |
| `PSYMAP_UMAMI_WEBSITE_ID` | Identifiant du site dans umami. |
| `PSYMAP_UMAMI_DNT` | Respecte le réglage « Do Not Track » du navigateur (activé par défaut, `0` pour compter aussi ces visites). |

Les réglages umami sont lus par `serve`, qui sert `site-config.js` à partir d'eux, et par la commande `python parser/build_data.py site-config`, qui affiche ce fichier. Pour un hébergement statique, enregistrez sa sortie dans le dossier publié sous le nom `site-config.js`. Sans ce fichier, les pages fonctionnent, sans mesure d'audience.

### Version

Le numéro de version, affiché dans la barre du haut à côté de « psymap », est défini à un seul endroit : `__version__` dans `parser/build_data.py`. Il passe par `site-config.js` (`window.PSYMAP_CONFIG.version`), si bien qu'un changement de version demande seulement de relancer `serve` ou de regénérer `site-config.js`, pas de reconstruire les données.

Le format de `web/data.jsonl` (JSON Lines, une ligne par secteur, structure hors secteur, commune ou rue) est décrit dans `parser/datafile.py`, et le contenu de chaque champ dans l'en-tête de `parser/build_data.py`.

## Tests

```sh
python parser/build_data.py build   # les tests lisent web/data.jsonl
python -m pytest tests
```

Les tests qui ont besoin des données ou des PDF sont ignorés tant qu'ils ne sont pas présents.

- `tests/test_parsers.py` : tests unitaires des fonctions d'extraction (téléphones, en-têtes de secteur, blocs de structures, communes, tranches de numéros dont la notation de Montreuil), avec un test de non-régression pour chaque bug corrigé.
- `tests/test_unit_parser.py` : extraction des structures intersectorielles, non sectorisées et des urgences (catégorie de page, secteurs desservis, zone de proximité, titres de listes), sur des pages simulées et sur le guide 95 s'il est présent.
- `tests/test_data.py` : invariants des données. Chaque page d'index a un nombre plausible de lignes, sans page manquante. Chaque rue et chaque commune a un secteur adulte et un secteur enfant qui existent. Chaque secteur a une page source et au moins un numéro de téléphone. Toutes les communes officielles d'Île-de-France sont présentes. Les structures hors secteur ont une catégorie, une adresse avec code postal et ne citent que des secteurs existants. Le test vérifie aussi quelques rues et structures connues.
- `tests/test_pdf_consistency.py` : sur chaque page d'index, le nombre de lignes extraites doit valoir exactement la moitié du nombre de codes secteur imprimés dans le PDF (chaque ligne a un code adulte et un code enfant).
- `tests/test_ghu_parser.py` : lecture du guide GHU Paris et rapprochement de ses noms avec les structures du guide Psycom (« CMP Amsterdam »), sur des lignes simulées et sur le PDF s'il est présent.
- `tests/test_build_env.py` : vérification des SHA-256, téléchargement des PDF (avec reprise d'un téléchargement coupé, guide GHU Paris facultatif), repli sur les communes locales et réglages umami, selon les variables d'environnement.
- `tests/test_search.mjs`, `tests/test_common.mjs` : moteur de recherche, autocomplétion et fonctions partagées des pages (`node --test tests/*.mjs`, aussi lancé par pytest si `node` est installé). Le test retrouve une rue sur quatre de l'index à partir d'une saisie naturelle (« rue Chemin Vert 75011 »).

## Organisation

- `parser/pdf_layout.py` : mots et lignes d'une page PDF (PyMuPDF).
- `parser/pdf_fonts.py` : ouverture des PDF avec réparation des polices sous-ensembles dont la table ToUnicode est incomplète (guide 93 : chiffres et lettres sinon remplacés par des numéros de glyphes).
- `parser/index_parser.py` : index des rues (Paris, Saint-Denis, Montreuil) et index des communes.
- `parser/sector_parser.py` : fiches secteur (structures, adresses, téléphones).
- `parser/unit_parser.py` : structures intersectorielles, non sectorisées et urgences.
- `parser/ghu_parser.py` : noms des structures parisiennes dans le guide GHU Paris (alias de recherche).
- `parser/communes.py` : rapprochement avec les communes officielles, lecture des tranches de numéros.
- `parser/datafile.py` : lecture et écriture de `web/data.jsonl`.
- `parser/paths.py` : emplacements des PDF, des communes officielles et de `web/data.jsonl`, définis une seule fois.
- `parser/build_data.py` : ligne de commande (`serve`, `build`, `download`, `fetch-communes`, `site-config`), vérification des PDF, assemblage des données.
- `web/search.js` : moteur de recherche et autocomplétion (fonctions pures, testées avec node).
- `web/common.js` : lecture de `data.jsonl`, rendu partagé par les deux pages (téléphones, liens vers les guides, CPOA, structures) et ajout du script umami.
- `web/app.js`, `web/index.html` : page de recherche, pensée d'abord pour le téléphone.
- `web/print.js`, `web/print.html` : fiche à imprimer.
- `web/theme.js`, `web/style.css` : thème violet jour / nuit.

Deux morceaux de logique existent en double, une fois en Python (construction) et une fois en JavaScript (navigateur), et doivent rester identiques :

- la normalisation des noms : `normalize_name` dans `parser/communes.py` et `norm` dans `web/search.js`. Un test node vérifie que `norm` donne les mêmes résultats que les doctests Python ;
- la lecture de `data.jsonl` : `read_data` dans `parser/datafile.py` et `parseDataJsonl` dans `web/common.js`. Les tests Python et node chargent les données par ces deux fonctions.

## Limites connues

Vérifiez toujours dans le guide (lien « page du PDF » sous chaque résultat).

- Les guides 92 et 94 datent de 2018, les sectorisations ont pu changer depuis.
- Alias GHU Paris : seules les structures dont l'adresse et le type concordent sans ambiguïté reçoivent un alias (5 pour l'édition de janvier 2024). Un même nom peut couvrir plusieurs adresses (« CMP Périnatalité et Petite Enfance » pour trois CMP du 75I03).
- Paris : le guide contient quelques erreurs d'arrondissement (par exemple une ligne « Lecourbe rue 245-FIN, 200-FIN » imprimée dans le 5e). Elles sont gardées telles quelles et l'application signale un résultat trouvé dans un autre arrondissement que celui saisi.
- Seine-Saint-Denis : certaines lettres du PDF sont cassées (« ondy » pour Bondy), corrigées par rapprochement approximatif avec les noms officiels. Certains noms de structures du guide 93 restent illisibles (par exemple « CMP et AFT ... ċesoins »).
- Communes fusionnées depuis l'édition du guide : Pierrefitte-sur-Seine est rattachée à Saint-Denis (2025). Gouzangrez est rattachée à Commeny, ce rattachement n'a pas été vérifié. L'ancien nom reste cherchable.
- Wy-dit-Joli-Village (95) est absente de l'index du guide 95.
- 95G05-A n'a pas de fiche propre, la fiche 95G05 est utilisée. Les secteurs 77G09, 77G10, 95G01 et 95G02 n'ont pas de fiche propre : leurs coordonnées viennent d'une liste intersectorielle (signalé dans l'application).
- Quelques tranches de numéros ambiguës (par exemple « Pairs 2 > 24 Impairs ») ne sont pas interprétées : l'application demande de les lire.
- L'état de la recherche avancée n'est pas repris dans l'URL (contrairement à la recherche simple).
- Les structures intersectorielles, non sectorisées et les urgences sont reprises des listes par zone et des pages d'urgences. Les pages par thème (médico-social, ressources, associations) ne le sont pas. Quelques noms de services d'urgences restent collés à la ligne suivante dans le PDF (par exemple le CPOA ou le SAU de l'hôpital Trousseau à Paris).
- Les liens de la page à imprimer désignent les structures par leur position dans les données : après une reconstruction des données à partir d'une nouvelle édition d'un guide, un ancien lien peut désigner une autre structure.
- Certains lecteurs PDF sur mobile ignorent `#page=N`, d'où le numéro de page écrit dans le lien.
