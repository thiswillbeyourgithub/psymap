# psymap

Trouver en quelques secondes le **secteur de psychiatrie** (adulte et enfant) d'un patient à partir de son adresse, avec les numéros de téléphone du secteur, et imprimer une fiche pour le patient.

[![capture de psymap](docs/screenshot.webp)](https://psymap.olicorne.org)

> [!WARNING]
> Île-de-France (Paris, 77, 78, 91, 92, 93, 94, 95). Le reste de la France métropolitaine est en expérimental. Vérifiez toujours le résultat dans la source.
>
> Le choix « Toute la France » (marqué expérimental, jamais choisi par défaut) sous la barre de recherche ajoute l'Oise (60) et l'Aisne (02), avec les coordonnées des CMP, et les autres départements de métropole d'après la carte de l'ANAP, qui donne les secteurs de chaque commune et l'établissement désigné, mais pas les CMP ni leurs téléphones (sauf dans le Nord, le Pas-de-Calais et la Somme, où les CMP viennent de l'annuaire F2RSM Psy, pour la plupart des secteurs d'Ille-et-Vilaine, d'après le CH Guillaume Régnier, et pour les secteurs adultes de Toulouse, d'après le CH Gérard Marchant).

- **Démo en ligne** : <https://psymap.olicorne.org>
- **Source des données** : les [guides santé mentale du Psycom](https://www.psycom.org/sorienter/les-guides-sante-mentale/), un par département d'Île-de-France. Pour l'Oise et l'Aisne : l'[arrêté de sectorisation de l'ARS Hauts-de-France n°2023-76](https://www.hauts-de-france.gouv.fr/sites/default/files/contenu/telechargement/113554/849229/file/recueiln%20%C2%B0110%20du%205%20f%C3%A9vrier%202024.pdf) (secteur de chaque commune) et l'[annuaire des CMP de la F2RSM Psy](https://www.f2rsmpsy.fr/fichs/32486.pdf) (coordonnées). Pour les autres départements de métropole : la [carte des zones d'intervention en psychiatrie de l'ANAP](https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention) (mise à jour du 30/09/2026), avec les CMP de l'annuaire F2RSM Psy pour le Nord, le Pas-de-Calais et la Somme, et ceux du [livret « Les soins ambulatoires en psychiatrie » du CH Guillaume Régnier](https://www.ch-guillaumeregnier.fr/data/Les_soins_ambulatoire_en_psychiatrie.pdf) (juin 2025) pour les secteurs rennais d'Ille-et-Vilaine, et ceux de la [plaquette « Psychiatrie adulte : où consulter ? » du CH Gérard Marchant](https://www.ch-marchant.fr/automne_modules_files/pmedia/public/r36556_9_plaquette_ouconsulter_web.pdf) (2018) pour les secteurs adultes de Toulouse. Pour La Réunion (974), absente de la carte ANAP : le [schéma d'organisation des soins du PRS 2012-2016 de l'ARS La Réunion](https://www.lareunion.ars.sante.fr/sites/default/files/2016-12/PRS_schemas_org_des_soins_24_07.pdf) (secteurs de chaque commune, colonne « Échéance PRS 2016 » ; Le Tampon, dont le rattachement y est « à revoir », garde son secteur adulte de 2011), avec les CMP du [livret d'accueil 2026 de l'EPSM de La Réunion](https://www.epsmr.org/media/documents/Livretdaccueil-EPSMR-2026-BD.pdf) (Nord, Est, Ouest) et des pages [CMP adultes](https://www.chu-reunion.fr/service/cmp-adultes/) et [CMPEA](https://www.chu-reunion.fr/service/cmpea/) du CHU (Sud). Pour la Guadeloupe (971) : le [rapport d'observations définitives de la Chambre régionale des comptes sur l'EPSM de Guadeloupe](https://www.ccomptes.fr/sites/default/files/2026-03/RAN2026-0006.pdf) (2026), dont le graphique 3 donne les communes des six secteurs adultes (Terre-de-Bas, absente, rejoint Terre-de-Haut, l'EPSM donnant « les Saintes » au secteur 96G02) et l'annexe 3 la carte des deux secteurs enfants (Basse-Terre et Grande-Terre), avec les CMP des pages [psychiatrie adulte](https://epsm-guadeloupe.fr/loffre-de-soins-en-psychiatrie-adulte/) et [psychiatrie infanto-juvénile](https://epsm-guadeloupe.fr/loffre-de-soins-en-psychiatrie-infanto-juvenile/) de l'EPSM. Chaque résultat renvoie à la bonne page du PDF, ou à la carte ANAP filtrée sur la commune concernée. Chaque PDF a aussi une copie archivée sur la [Wayback Machine](https://web.archive.org/) (même fichier, même empreinte SHA-256), liée à côté de la source, au cas où l'éditeur le retirerait.
- **Auteur** : [Olivier Cornelis](https://olicorne.org). Développé avec [Claude Code](https://claude.com/claude-code). Licence AGPLv3 (voir `LICENSE`).

## Sommaire

- [Démarrage rapide](#démarrage-rapide)
- [Utilisation](#utilisation)
- [Confidentialité](#confidentialité)
- [Assistants IA](#assistants-ia)
- [Réutiliser les données](#réutiliser-les-données)
- [Installation et mise en ligne](#installation-et-mise-en-ligne)
- [Tests](#tests)
- [Organisation du code](#organisation-du-code)
- [Limites connues](#limites-connues)

## Démarrage rapide

```sh
uv pip install -r requirements.txt
PSYMAP_DOWNLOAD_PDFS=1 python parser/build_data.py serve
```

Puis ouvrir <http://127.0.0.1:8000>. Cette commande télécharge les PDF, construit les données et lance le site.

## Utilisation

Tapez une adresse, une rue, une commune, un code secteur ou un nom de structure :

| Saisie | Résultat |
|---|---|
| `40 rue de l'abbé groult paris 15` | La tranche de numéros qui contient le 40, et ses secteurs |
| `Étampes` | Commune partagée : chaque quartier et son secteur |
| `vincenes` | Faute de frappe : « Vouliez-vous dire : Vincennes » |
| `allée yvette guilbert 75017` | Voie absente de l'index du guide (plus récente que lui) : secteur **approximatif**, celui des voies indexées les plus proches (rue Cardinet, à 81 m), à confirmer auprès du CMP |
| `rue Albert-Dhalenne` | Rue tapée sans sa commune et absente des index des guides : « Vouliez-vous dire : Rue Albert Dhalenne, Saint-Ouen-sur-Seine (93400) », d'après la liste des rues d'Île-de-France de la Base Adresse Nationale, fautes de frappe comprises (`rue albert dalenne`) |
| `75G16` | La fiche du secteur |
| `cmp javel`, `hdj` | Les structures dont le nom contient ces mots |
| `cmp g14`, `hdj 13g01` | Les CMP des secteurs G14 de chaque département (75G14, 77G14...), les hôpitaux de jour du secteur 13G01 |

Quand la saisie est ambiguë, tous les résultats possibles sont affichés avec un avertissement. La requête est reprise dans l'URL (`#q=...`) : un résultat peut être mis en favori ou partagé.

Chaque structure a une icône d'impression qui ouvre une **fiche modifiable** pour le patient.

<details>
<summary>Plus d'exemples de recherche</summary>

- `rue hoche 51 93100` : numéro après la rue, code postal.
- `saint ou` : saisie partielle, avec des propositions de communes.
- `rue albert dh` : pendant la saisie, une liste propose les communes puis les rues d'Île-de-France avec leur commune. Flèches haut et bas pour choisir, Entrée pour valider ; sans choix, Entrée cherche ce qui est tapé.
- `Paris 15e` : les secteurs de l'arrondissement (le secteur dépend alors de la rue).
- `75g02` : un secteur commun comme 75G01-02 est trouvé par chacun de ses codes. Sans département, `g18` ou `i05` donne ce secteur dans chaque département.
- `cmp g14`, `urgences 93g05`, `g16 javel` : un code de secteur parmi d'autres mots filtre ces secteurs. Les mots de type (`cmp`, `hdj`, `hospitalisation`, `addicto`, `cattp`, `ado`... : les types de structures et quelques variantes, liste dans `web/kind-filter.js`) ne gardent que ce type sur les cartes, à la place du filtre des « Réglages avancés » pour cette recherche ; les autres mots cherchent le nom parmi les structures de ces secteurs. Sans code de secteur, les mots de type restent une recherche par nom (`cmp javel`) et le filtre des Réglages avancés est ignoré.
- Réglages avancés (sous la barre de recherche) : une case par type de structure et une pour les structures non catégorisées ; le choix est gardé sur l'appareil.
- `cattp rochefort`, `hopital de jour` : recherche par nom de structure. Les sigles sont reconnus dans les deux sens : `centre medico psychologique artemisia` trouve « CMP Artemisia ».
- `cmp amsterdam` : à Paris, le nom donné par le guide du GHU Paris quand le guide Psycom dit seulement « CMP » (voir [Noms du guide GHU Paris](#installation-et-mise-en-ligne)).

Cas ambigus signalés : rue sans ville, rue partagée sans numéro, numéro hors des tranches listées, parité douteuse.

</details>

<details>
<summary>Recherches récentes</summary>

Quand la barre de recherche est vide, les 5 dernières recherches qui ont donné un résultat sont proposées en boutons.

- Une recherche est retenue après 2 secondes sans frappe, ou tout de suite avec Entrée. Les saisies intermédiaires (« 12 rue l ») ne sont pas gardées.
- Chacune est effacée 72 heures après sa dernière utilisation. Le lien « Effacer » les supprime toutes.
- Elles restent dans le stockage local du navigateur et ne sont jamais envoyées.

</details>

<details>
<summary>Filtre adulte / enfant</summary>

Les boutons « Adulte et enfant », « Adulte » et « Enfant / ado » restreignent les secteurs et structures affichés. Le choix est gardé d'une visite à l'autre. Un code secteur tapé (`75I07`) est toujours affiché.

</details>

<details>
<summary>Zone : Île-de-France ou toute la France (expérimental)</summary>

Par défaut, la recherche porte sur l'Île-de-France. Le choix « Toute la France » ajoute les départements lus dans d'autres sources ; à chaque fois qu'on le choisit, une fenêtre rappelle que ces données sont incomplètes et renvoie à la page « état des sources » (`/status/`), qui commence par des jauges (départements couverts et vérifiés, communes couvertes, secteurs dont le CMP est connu). Le choix est gardé d'une visite à l'autre.

Hors Île-de-France, une commune donne directement ses secteurs adulte et enfant ; il n'y a pas d'index des rues. Le CPOA étant parisien, l'application rappelle d'appeler le 15 en cas d'urgence.

- **Oise et Aisne** : chaque secteur renvoie à sa page de l'arrêté ARS, et les fiches secteur listent les CMP de l'annuaire F2RSM Psy.
- **Nord, Pas-de-Calais et Somme** : les secteurs des communes viennent de la carte ANAP (comme ci-dessous), mais les fiches secteur listent les CMP de l'annuaire F2RSM Psy et renvoient à sa page. L'arrêté ARS n'est pas utilisé pour ces trois départements : plus ancien que la carte, il la contredit sur 267 lignes de communes (surtout les secteurs enfants du Pas-de-Calais), alors que l'annuaire de 2025 suit l'ANAP là où l'arrêté a vieilli (59I13). Seule exception : le secteur enfant 62I08 de l'EPSM de Camiers (Berck, Étaples, Montreuil), absent de la carte, qui donne ces communes à 62I02 ; l'arrêté et l'annuaire s'accordent sur 62I08, que l'application retient.
- **Ille-et-Vilaine** : même principe, les fiches des 11 secteurs du CH Guillaume Régnier (Rennes) listent les CMP et centres de jour de son livret et renvoient à sa page.
- **Haute-Garonne** : même principe pour les 8 secteurs adultes de Toulouse (31G01 à 31G08), avec les CMP toulousains de la plaquette du CH Gérard Marchant et, pour chacun, les quartiers de Toulouse qu'il dessert.
- **Autres départements** (carte ANAP) : chaque résultat renvoie à la carte ANAP filtrée sur la commune, par exemple <https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention?Code%20INSEE=06088&:showVizHome=no> pour Nice. Une fiche secteur donne seulement l'établissement désigné : contactez-le pour connaître le CMP. Une commune coupée entre plusieurs secteurs (Nice en a 6) les liste tous, la carte ne disant pas quel quartier va où.

Ces départements sont dans un second fichier, `france.jsonl` (environ 650 Kio compressé), chargé seulement quand « Toute la France » est choisi : la page d'Île-de-France reste aussi légère qu'avant.

</details>

<details>
<summary>Recherche avancée</summary>

Le bouton « Recherche avancée » remplace la barre par trois champs avec autocomplétion : commune, puis voie, puis numéro. Les fautes de frappe sont tolérées. Flèches haut et bas pour choisir, Entrée pour valider.

Le champ voie n'est actif que pour les communes dont le guide donne un index des rues (Paris, Saint-Denis, Montreuil). Ailleurs, le secteur dépend de la commune ou du quartier.

</details>

<details>
<summary>Structures intersectorielles, non sectorisées et urgences</summary>

Les guides listent aussi des structures par zone de proximité et les services d'urgences. Elles sont cherchables par nom (« sau necker », « emapsy ») et par titre de liste (« urgences pédiatriques »).

La fiche d'un secteur montre d'abord ses CMP et ses unités d'hospitalisation (temps plein, pas l'hôpital de jour ni l'hospitalisation à domicile), ses autres structures étant repliées. Les structures intersectorielles apparaissent dans des groupes repliés :

- celles qui **desservent ce secteur** (le guide cite le secteur) ;
- les autres de la **zone de proximité** ;
- celles **pour tout le département**.

Chacune porte une étiquette (« Intersectoriel », « Non sectorisé », « Urgences ») avec les secteurs desservis et le titre de sa liste, pour ne pas la confondre avec une structure du secteur. Seules celles de l'âge de la fiche sont montrées, sans répéter une structure déjà présente.

</details>

<details>
<summary>Fiche à imprimer</summary>

L'icône d'impression d'une structure ouvre une page avec ses coordonnées. Tout le texte est modifiable sur place, par exemple pour :

- changer le titre ;
- ajouter un message (« Vous avez rendez-vous le 12/01 à 14 h dans ce CMP sectorisé. ») ;
- corriger un horaire ou rayer une ligne.

Le curseur arrive dans le message pour le patient : la flèche droite y insère le texte proposé (« Veuillez prendre rendez-vous dès que possible dans ce CMP, si possible en venant avec vos comptes rendus. »). La case des urgences psychiatriques (CPOA) garde le choix de la fois précédente.

« Rétablir le texte d'origine » annule les modifications. « Imprimer » ouvre la fenêtre d'impression, en noir sur blanc.

Pour plusieurs structures sur la même fiche : cochez leurs cases (ou Maj+clic sur la ligne), puis « Imprimer » dans la barre du bas. Au clavier : `Tab` depuis la recherche va aux résultats (directement aux structures s'il n'y en a qu'un), les flèches haut et bas s'y déplacent, droite et gauche passent d'un résultat à ses structures, `Espace` coche la structure, `p` imprime, `c` vide la sélection, `f` ou `/` ramène le curseur dans la recherche et `?` affiche la liste des raccourcis. Le texte modifié n'est jamais enregistré ni envoyé.

</details>

<details>
<summary>Adresse introuvable, thème</summary>

- **Adresse ou secteur introuvable** : l'application affiche le numéro du **CPOA** (Centre Psychiatrique d'Orientation et d'Accueil, urgences psychiatriques régionales, à partir de 16 ans), tiré du guide de Paris.
- **Thème** : violet jour / nuit (bouton soleil / lune). Suit par défaut le réglage de l'appareil, puis garde le dernier choix.

</details>

<details>
<summary>Erreurs, nouvelles versions, mode débogage</summary>

- **Erreurs** : une erreur s'affiche dans un bandeau rouge en haut de la page (avec son message réel), jamais seulement dans la console. Le bouton « Copier les journaux » de « À propos » copie les derniers messages de la console, à joindre à un signalement.
- **Nouvelle version** : un onglet resté ouvert sur une ancienne version propose un bouton « Recharger » quand il revient au premier plan.
- **Nouveautés** : après une mise à jour, une fenêtre montre les nouveautés depuis votre dernière visite. L'historique complet est dans « À propos ».
- **Mode débogage** : ajouter `?debug=1` à l'adresse (par exemple `https://psymap.olicorne.org/?debug=1`) ouvre une console à l'écran ([eruda](https://github.com/liriliri/eruda)), pratique sur téléphone.

</details>

<details>
<summary>Application installable, utilisation hors ligne</summary>

psymap est une application web installable (PWA) : « Ajouter à l'écran d'accueil » (Android, iPhone) ou l'icône d'installation de la barre d'adresse (Chrome, Edge) l'ouvre ensuite comme une application, sans barre de navigateur.

Une fois la page ouverte une première fois, elle marche **sans réseau** (sous-sol d'hôpital, pas de signal) : recherche et fiche d'impression utilisent la dernière copie des données vue en ligne. En ligne, chaque fichier est toujours redemandé au serveur, donc une mise à jour des données apparaît dès le chargement suivant. Hors ligne, « Vérifier l'adresse » ne fonctionne pas.

Cela demande `https` (ou `localhost`) : avec `serve --host 0.0.0.0` en `http` sur un réseau local, le site marche, mais seulement en ligne.

</details>

## Confidentialité

La recherche est **entièrement locale** : le navigateur charge `data.jsonl` (environ 220 Kio compressé), puis en arrière-plan `streets-idf.jsonl` (la liste des rues d'Île-de-France des suggestions, environ 650 Kio) à la première frappe, plus `france.jsonl` (environ 650 Kio) dans la zone « Toute la France », et cherche lui-même. Rien n'est envoyé pendant la saisie. Seul le bouton « Vérifier l'adresse » envoie la saisie à un service externe (la [Base Adresse Nationale](https://adresse.data.gouv.fr/)), et uniquement au clic.

<details>
<summary>Ce qui est gardé dans le navigateur, mesure d'audience</summary>

Gardé localement, jamais envoyé :

- le choix adulte / enfant ;
- les 5 dernières recherches, 72 heures au plus (elles peuvent contenir l'adresse d'un patient : sur un poste partagé, pensez à « Effacer ») ;
- le temps de l'onglet, les structures cochées pour l'impression ;
- la dernière version dont les nouveautés ont été vues ;
- une copie des fichiers du site et des données, pour l'utilisation hors ligne (jamais les recherches).

Mesure d'audience (désactivée par défaut) : si les variables `PSYMAP_UMAMI_*` sont définies, les pages chargent [umami](https://umami.is/), qui compte les visites sans cookie. L'adresse cherchée n'est jamais transmise : elle est dans la partie `#q=...` de l'URL, que le script ignore (`data-exclude-hash`). La démo en ligne utilise cette mesure.

</details>

## Assistants IA

Les résultats sont dessinés en JavaScript, donc un assistant IA (ChatGPT, Claude, Perplexity...) qui lit la page n'y voit rien. Les mêmes données existent en Markdown, en pages statiques reliées entre elles :

- `/llms.txt` : ce qu'est psymap, les précautions, la liste des départements (point d'entrée, au format [llms.txt](https://llmstxt.org/)) ;
- `/md/departement/75.md` : communes du département et structures non rattachées à un secteur ;
- `/md/commune/75115.md` : secteurs de la commune, et tableau des rues quand elle est découpée par rues ;
- `/md/secteur/75G16.md` : structures du secteur (CMP en premier), unités qui le desservent, communes concernées.

Donner l'adresse `https://psymap.olicorne.org/llms.txt` à un assistant suffit : il suit les liens tout seul. Chaque page renvoie à la page du PDF source ou à la carte ANAP filtrée, comme l'application.

<details>
<summary>Comment les assistants trouvent ces pages</summary>

Les pages HTML les signalent (`<link rel="alternate" type="text/markdown">`, une note cachée `#agent-note` lue par les extracteurs de texte, la meta description, un `<noscript>`). En ligne, Caddy ajoute un en-tête `Link`, répond le Markdown à une requête `Accept: text/markdown` ou d'un agent IA connu (et à `curl`), redirige les adresses devinées (`/.well-known/llms.txt`, `/index.md`...) et répond une 404 en Markdown. Ces règles sont dans `docker/Caddyfile` (voir [Installation et mise en ligne](#installation-et-mise-en-ligne)).

Les pages sont générées depuis `web/data.jsonl` et `web/france.jsonl` par `parser/llm_pages.py`, jamais écrites dans `web/` : `serve` les sert depuis la mémoire, et `python parser/build_data.py generate --out DOSSIER` les écrit à côté du dossier publié (`DOSSIER/llms.txt`, `DOSSIER/md/...`).

</details>

## Réutiliser les données

Toute la base structurée tient en deux fichiers, ceux que lit l'application, mis à jour à chaque déploiement (ou `web/*.jsonl` après `build`) :

- <https://psymap.olicorne.org/data.jsonl> (environ 1,7 Mio, 220 Kio compressé) : l'Île-de-France, l'Oise et l'Aisne ;
- <https://psymap.olicorne.org/france.jsonl> (environ 6,4 Mio, 650 Kio compressé) : les autres départements de métropole, d'après la carte ANAP, La Réunion et la Guadeloupe.

Citez les sources : chaque fiche renvoie à une entrée de `guides`. Pour un PDF, c'est le lien `url` et la page dans le champ `page`, avec `archive`, une copie du même fichier sur la Wayback Machine (absente pour une page web dont la capture est encore en attente). Pour la carte ANAP, `page` est un code INSEE à mettre à la place de `{}` dans le modèle de lien `link` ; pour la Base Adresse Nationale (`ban`), c'est l'identifiant de la voie.

<details>
<summary>Format</summary>

[JSON Lines](https://jsonlines.org/) : un objet JSON par ligne, dont le champ `t` donne le type. Une ligne de chaque type :

```json
{"t":"meta","generated":"2026-12-11","guides":{"75":{"title":"Paris","edition":"2021","url":"https://...pdf"},"hdf-arrete":{"name":"arrêté ARS Hauts-de-France n°2023-76 du 26/12/2023",...}},"cpoa":{...}}
{"t":"sector","code":"60G01","d":"60","g":"f2rsm-cmp","page":18,"att":"Établissement désigné : EPSM de l'Oise","own":true,"shared":[],"st":[{"n":"CMP adultes","a":"26, rue du Pont Arcole, 60000 Beauvais","p":["03 44 02 53 85"]}]}
{"t":"sector","code":"01G02","d":"01","g":"anap","page":"01001","att":"Établissement désigné : Centre Psychotherapeutique de l Ain","own":true,"shared":[],"st":[]}
{"t":"unit","d":"75","page":29,"cat":"urg","sub":"Accueil des urgences psychiatriques pédiatriques","age":"c","st":[{"n":"SAU Hôpital Armand Trousseau",...}]}
{"t":"commune","d":"60","g":"hdf-arrete","name":"Beauvais","insee":"60057","cp":["60000"],"alias":[],"streets":false,"parts":[{"label":"Beauvais","part":"","a":"60G01","c":"60I02","page":38,"pc":122}]}
{"t":"street","r":["Lecourbe rue",14,"1-243",[[1,1,243]],"75G14","75I07",284]}
{"t":"voie","r":["Allée Yvette Guilbert",16,"75117_9987",[[983,81]]]}
{"t":"issue","kind":"overlap","d":"31","insee":["31555"],"codes":["31G04","31G08"],"text":"Le quartier « Guilheméry » est listé pour 2 secteurs : ...","src":[["chgm-cmp",2,"Quartiers des CMP"]]}
```

- `meta` (une seule ligne, la première) : date de construction, sources (`guides`, par département Psycom ou par nom de source), CPOA. Dans `france.jsonl`, les sources sont `anap`, `f2rsm-cmp` (secteurs du Nord, du Pas-de-Calais et de la Somme) `ghr-cmp` (secteurs du CH Guillaume Régnier en Ille-et-Vilaine) et `chgm-cmp` (secteurs adultes du CH Gérard Marchant en Haute-Garonne), et `cpoa` vaut `null`. Le `meta` porte aussi `coverage`, la fiabilité de chaque département du fichier (`parser/coverage.py`), par exemple `"92": {"name": "Hauts-de-Seine", "tier": "ok", "why": "...", "src": ["92", "chtr-plaquette-2026", ...], "communes": 36, "missing": [], "sectors": 27, "cmp": 27, "complete": 36}` (`cmp` : secteurs dont le CMP est connu ; `complete` : communes dont les secteurs adulte et enfant ont tous leur CMP, l'objectif de psymap), ainsi que `tiers` (libellé et explication de chaque niveau) et `kinds` (titre de chaque type d'incohérence).
- `sector` : un secteur (`G` adulte, `I` enfant) et ses structures `st` (`n` nom, `a` adresse, `p` téléphones, et parfois `f` fax, `e` courriels, `note`, `site`, `ll` position GPS `[latitude, longitude]` de l'adresse).
- `unit` : une structure hors des fiches secteur (`cat` : `inter` intersectoriel, `nonsect` non sectorisé, `urg` urgences ; `s` secteurs desservis).
- `commune` : une commune (code INSEE) et ses secteurs `parts` (`a` adulte, `c` enfant ; plusieurs parts quand la commune est coupée en quartiers ; `page` la page de la source, `pc` celle du secteur enfant quand elle diffère, `gc` la source du secteur enfant quand un autre document le donne, pour une commune absente de la carte ANAP). `parts` vide et `streets` vrai : la commune est découpée par rues. `chk` (communes de la carte ANAP seulement) : les documents officiels qui confirment ses secteurs, chacun `[type, source, page]`, par exemple `["a", "hdf-arrete", 25]` pour le secteur adulte confirmé par l'arrêté ARS Hauts-de-France (`parser/commune_checks.py`, Nord, Pas-de-Calais et Somme) ou par une liste de communes recopiée d'un document d'hôpital dans `data/commune-checks.csv` (colonnes `source`, `page`, `code`, `communes` séparées par « ; », telles qu'imprimées, `Theix=Theix-Noyalo` pour une ancienne commune, ou la phrase de la page suivie de `=*` comme seul élément, `sur tout le département du Cantal=*`, pour un secteur qui couvre tout le département de son code ; un `code` fait de secteurs joints par `+`, `34G01+34G02`, pour une liste des communes d'un établissement sans leur secteur (`61G03+` pour un établissement d'un seul secteur) : une commune d'un de ces secteurs reçoit alors `[type, source, page, "h"]`, établissement confirmé mais pas le secteur, et une commune d'un autre secteur une incohérence, sauf quand les lignes par secteur du même document tranchent déjà (Douai, seule en 59G28 sur la page du CH de Douai et partagée entre 59G27 et 59G28 par la carte, garde ainsi la confirmation de son établissement) ; `tests/test_commune_checks.py` retrouve chaque nom sur sa page, sauf dans un document scanné, sans texte, où chaque nom a été contrôlé une fois par le code INSEE imprimé à côté), ou par la recherche par commune d'un hôpital (`data/commune-tools/<département>.json`, `multi.json` pour plusieurs départements, lus dans `COMMUNE_TOOLS` par `parser/commune_documents.py`, une table `data/communes-<nom>.csv` par recherche, par exemple celle du GCS Psychiatrie Publique 33 pour la Gironde ; la page est alors l'identifiant de la commune dans la recherche) ; une commune où le document et la carte diffèrent a une incohérence `mismatch` à la place, sauf quand au moins deux documents donnent le même autre secteur et qu'aucun ne donne celui de la carte ou un troisième (commune d'un seul tenant, secteur avec un CMP) : elle prend alors leur secteur, qu'ils confirment, et une incohérence `mismatch` l'explique.
- `street` : une ligne d'index des rues, en tableau pour gagner de la place : `[nom, rang de la commune, numéros tels qu'imprimés, numéros lus, secteur adulte, secteur enfant, page]`. Le rang est celui de la commune parmi les lignes `commune` du fichier (la 15e ligne `commune` a le rang 14). Numéros lus : liste de `[parité, premier, dernier]` (parité 1 impair, 0 pair, `null` les deux ; dernier `null` jusqu'au bout de la rue), `[]` pour toute la rue, `null` si illisible.
- `voie` (seulement dans `data.jsonl`) : une voie de Paris, Saint-Denis ou Montreuil absente de l'index des rues mais connue de la Base Adresse Nationale (voie récente ou renommée, `parser/ban.py`) : `[nom BAN, rang de la commune, identifiant BAN, voisines]`. `voisines` : les lignes `street` les plus proches, une par paire de secteurs, chacune `[rang de la ligne street parmi les lignes street du fichier, distance en mètres]`. Ses secteurs sont donc approximatifs.
- `issue` (en fin de fichier) : une incohérence trouvée à la construction (`parser/issues.py`), de type (`kind`) : `overlap`, un quartier de Toulouse que la plaquette du CH Gérard Marchant donne à deux secteurs ; `mismatch`, une commune dont le guide Psycom ou l'arrêté ARS et la carte ANAP ne donnent pas le même secteur (Trappes : 78I05 selon le guide des Yvelines, 78I04 selon l'ANAP) ; `nocmp`, un secteur ANAP sans CMP dans le document régional qui fournit les CMP (59G17) ; `orphan`, un CMP d'un secteur que la carte ANAP ne connaît pas (62I08) ; `unlisted`, un CMP du répertoire FINESS à une adresse que la source du département ne donne pas (le CMP de Maisons-Alfort au 72 avenue Gambetta, absent du guide Val-de-Marne 2018), antenne non listée ou CMP ouvert, déplacé ou fermé depuis l'une des deux sources. `insee` : communes concernées, `codes` : secteurs concernés, `src` : sources à consulter, chacune `[source, page, libellé]`. L'application l'affiche sur la fiche de ses communes (ou de ses secteurs s'il n'a pas de commune).
- Source d'une fiche : son champ `g` s'il existe, sinon son département `d`, à chercher dans `meta.guides`.
- Pour tout charger d'un coup, concaténez les lignes des deux fichiers en sautant la ligne `meta` du second : les rangs de commune des lignes `street` restent justes, `france.jsonl` n'ayant pas de rues (c'est ce que font `merge_data` et `mergeData`).

Pour Python, `read_data` de `parser/datafile.py` relit le fichier en dictionnaire ; le détail de chaque champ est en tête de `parser/build_data.py`. Exemple sans dépendance :

```python
import json, urllib.request

lines = urllib.request.urlopen("https://psymap.olicorne.org/data.jsonl").read().decode().splitlines()
records = [json.loads(line) for line in lines]
communes = [r for r in records if r["t"] == "commune"]
beauvais = next(c for c in communes if c["insee"] == "60057")
print(beauvais["parts"][0]["a"], beauvais["parts"][0]["c"])  # 60G01 60I02
```

</details>

## Installation et mise en ligne

Les données et les PDF ne sont **pas versionnés** (les PDF appartiennent à leurs éditeurs) : voir [Démarrage rapide](#démarrage-rapide). `download` les met dans `data/psycom-guides-sante-mentale/`, qui sert de copie locale. Si un éditeur retire un PDF, sa copie archivée (clé `archive` de `GUIDES` dans `parser/build_data.py` et des fichiers `data/sources/*.json`) est le même fichier : il suffit de la mettre comme `url`. Le script se lance aussi sans installation grâce à son en-tête PEP 723 : `uv run parser/build_data.py serve`.

Pour mettre le site en ligne : lancez `build`, puis copiez le dossier `web/` sur n'importe quel hébergement statique, puis lancez `generate --out` sur ce dossier publié : il y ajoute `site-config.js`, `changelog.json` (notes de version), les pages Markdown (voir [Assistants IA](#assistants-ia)) et, avec la mesure d'audience, les pages HTML dont la politique de sécurité autorise le serveur umami. `generate` refuse d'écrire dans `web/`. Le site ne fonctionne pas ouvert en `file://`.

Le dossier `docker/` sert ce dossier publié avec Docker : un conteneur Caddy (`docker/Caddyfile`) qui écoute sur `127.0.0.1:8559`, en lecture seule, sans journal d'accès, avec les en-têtes de sécurité et les règles pour les assistants IA. Il attend le site dans un dossier `site/` voisin de `docker/` (`docker-compose.yml` monte `../site`), et se place derrière un proxy qui gère le HTTPS (par exemple `reverse_proxy localhost:8559` dans un Caddy) :

```sh
mkdir site && cp -r web/. site/
uv run parser/build_data.py generate --out site
cd docker && docker compose up -d --build
```

Une mise à jour des données ou des pages ne demande que de remplacer les fichiers de `site/` ; seule une modification de `docker/` demande de relancer `docker compose up -d --build`. C'est ce que fait `deploy.sh` pour psymap.olicorne.org (script local, hors du dépôt).

Chaque page HTML porte sa politique de sécurité du contenu (CSP) dans une balise `<meta http-equiv="Content-Security-Policy">` : seuls les scripts du site (et celui d'umami s'il est activé) s'exécutent, aucun code JavaScript n'est écrit dans le HTML, et les seules requêtes vers l'extérieur vont au géocodeur de l'IGN (`https://data.geopf.fr`) et à umami. Les en-têtes HTTP qu'une balise `<meta>` ne peut pas poser (`frame-ancestors`, `nosniff`...) sont dans `docker/Caddyfile`.

<details>
<summary>Commandes et options</summary>

```sh
python parser/build_data.py serve            # construit si besoin et lance le site
python parser/build_data.py download         # télécharge les guides Psycom, le guide GHU Paris et les documents régionaux
python parser/build_data.py build            # PDF -> web/data.jsonl (environ 1 min)
python parser/build_data.py fetch-communes   # met à jour la copie locale des communes officielles
python parser/build_data.py fetch-ban        # extrait de la Base Adresse Nationale les voies de Paris, Saint-Denis et Montreuil (data/ban-voies.csv) et les noms de rue d'Île-de-France (data/ban-voies-idf.csv)
python parser/build_data.py fetch-geocode   # géocode avec la BAN les adresses de la dernière construction absentes de data/geocoded-addresses.csv (`--all` : toutes)
python parser/build_data.py check-sources    # vérifie que chaque PDF est toujours en ligne, à son adresse et dans la Wayback Machine, et que c'est le même fichier
python parser/build_data.py archive          # capture sur la Wayback Machine les pages web en attente (archive_pending) et les épingle dans data/sources/*.json ; suivi dans pending-archive.local.md, `--watch CLÉ URL` y ajoute une page hors table à capturer
python parser/build_data.py site-config      # affiche site-config.js (mesure d'audience)
python parser/build_data.py generate --out D # écrit site-config.js, changelog.json, llms.txt, md/ et, avec umami, les pages avec leur CSP dans D
uv run parser/fetch_anap.py                  # extrait la carte ANAP dans data/anap-zones.csv (à lancer à chaque mise à jour de la carte)
uv run parser/fetch_finess.py                # extrait les CMP et CATTP du répertoire FINESS dans data/finess-cmp.csv (à chaque nouvelle extraction)
uv run parser/fetch_tours_streets.py        # interroge l'outil de sectorisation du CHRU de Tours, rue par rue, dans data/streets-tours.csv (environ 2 h)
uv run parser/fetch_lemans_streets.py       # interroge l'outil « Où consulter ? » de l'EPSM de la Sarthe, rue par rue (adulte et enfant), dans data/streets-lemans.csv (environ 1 h)
uv run parser/fetch_orleans_streets.py      # interroge l'outil « Où consulter ? » de l'EPSM du Loiret, rue par rue (adulte et enfant), dans data/streets-orleans.csv (environ 1 h)
uv run parser/fetch_lille_streets.py        # interroge l'outil « Trouver un CMP » du GHT Psychiatrie Nord - Pas-de-Calais, rue par rue (adulte et enfant), dans data/streets-lille.csv puis data/streets-roubaix.csv (environ 2 h)
uv run parser/fetch_lille_streets.py --towns  # la même, ville par ville (secteurs adulte et enfant), dans data/towns-ght-npdc.csv que les tests comparent à la carte ANAP (environ 40 min)
uv run parser/fetch_tarbes_streets.py       # interroge la recherche par rue des Hôpitaux de Lannemezan (pôle de chaque rue de Tarbes) dans data/streets-tarbes.csv (environ 2 min)
uv run parser/fetch_rouffach_streets.py     # extrait le service adulte de chaque rue de Mulhouse, Strasbourg et Colmar des recherches du CH de Rouffach dans data/streets-{mulhouse,strasbourg,colmar}.csv
uv run parser/fetch_nancy_streets.py        # interroge l'outil « Trouver mon lieu de soin » du Centre Psychothérapique de Nancy, rue par rue, dans data/streets-nancy.csv (environ 8 min)
uv run parser/fetch_reims_streets.py        # extrait la liste des voies de Reims de l'EPSM de la Marne (PDF de 2013, copie Wayback) dans data/streets-reims.csv
uv run parser/fetch_dijon_streets.py        # extrait les rues de Dijon des pages CMP (adulte et enfant) du site du PTSM 21 « Ma santé mentale en Côte-d'Or » dans data/streets-dijon.csv (quelques secondes)
uv run parser/fetch_rouen_streets.py        # extrait la liste des rues de Rouen du CH du Rouvray (PDF de 2019) dans data/streets-rouen.csv
uv run parser/fetch_pp33_communes.py        # et chaque parser/fetch_<nom>_communes.py : interroge la recherche par commune d'un hôpital (COMMUNE_TOOLS), commune par commune et pour chaque âge, dans data/communes-<nom>.csv (de quelques minutes à 1 h 30, durée dans la docstring du script)
uv run parser/fetch_toulouse_streets.py     # interroge l'outil « Où consulter ? » du CH Gérard Marchant, tronçons adultes et enfants de Toulouse, dans data/streets-toulouse.csv (environ 8 min)
```

Chaque script `parser/fetch_*.py` déclare dans son en-tête PEP 723 les paquets qu'il importe, y compris ceux des modules de `parser/` qu'il utilise : `uv run parser/fetch_<nom>.py` suffit, sans `--with-requirements`.

Options de `serve` : `--host` (par exemple `0.0.0.0` pour le réseau local), `--port`, `--rebuild` pour reconstruire les données même si elles existent.

</details>

<details>
<summary>Variables d'environnement</summary>

Toutes sont désactivées par défaut, sauf `PSYMAP_UMAMI_DNT`. Activer avec `1`, `true`, `yes` ou `on`. Voir aussi `env.example`.

| Variable | Effet |
|---|---|
| `PSYMAP_DOWNLOAD_PDFS` | `build` et `serve` téléchargent les PDF manquants. Sinon la construction s'arrête et liste les PDF manquants. |
| `PSYMAP_ALLOW_PDF_HASH_MISMATCH` | Accepte un PDF dont le SHA-256 diffère de celui attendu, avec un avertissement. |
| `PSYMAP_ALLOW_LOCAL_COMMUNES` | Utilise `data/geo-api-communes.json` si geo.api.gouv.fr est injoignable. |
| `PSYMAP_UMAMI_URL` | Adresse du script umami (par exemple `https://u.example.org/script.js`). Avec `PSYMAP_UMAMI_WEBSITE_ID`, active la mesure d'audience. |
| `PSYMAP_UMAMI_WEBSITE_ID` | Identifiant du site dans umami. |
| `PSYMAP_UMAMI_DNT` | Respecte « Do Not Track » (activé par défaut, `0` pour compter aussi ces visites). |

Les réglages umami sont lus par `serve`, qui sert `site-config.js`, et par `site-config`, qui affiche ce fichier. Ils ajoutent aussi l'origine d'umami à la CSP des pages HTML. Pour un hébergement statique, utilisez `generate --out` (voir plus haut), qui écrit `site-config.js` et ces pages dans le dossier publié. Sans ce fichier, les pages fonctionnent sans mesure d'audience.

</details>

<details>
<summary>Vérification des PDF et de la carte ANAP</summary>

Les extracteurs dépendent de la mise en page exacte de chaque édition. Le SHA-256 attendu de chaque PDF est écrit dans `GUIDES` (`parser/guides.py`), à côté de son URL. Si le Psycom publie une nouvelle édition à la même adresse, la construction s'arrête avec un message explicite.

La carte ANAP n'a pas de PDF : `parser/fetch_anap.py` l'extrait du classeur Tableau (le module `tableauhyperapi` pèse 90 Mo, d'où un script séparé, lancé à la main) dans `data/anap-zones.csv`, versionné, avec les anciens codes INSEE des communes fusionnées dans `data/anap-insee-moves.csv`, et les communes rétablies depuis une commune que la carte liste encore seule (Lieoux, sortie de Saint-Gaudens en 2008, prend sa ligne) dans `data/anap-insee-restored.csv`. La construction n'a donc besoin ni de Tableau ni du réseau pour l'ANAP, et vérifie le SHA-256 du CSV (`ANAP_SOURCE` de `parser/anap_parser.py`) comme celui d'un PDF.

La Base Adresse Nationale (BAN) n'a pas d'édition datée : son fichier `latest` change chaque semaine à la même adresse. `fetch-ban` en garde deux extraits versionnés, dont la construction vérifie le SHA-256 (`BAN_SOURCE` de `parser/ban.py`) : `data/ban-voies.csv` (les voies de Paris, Saint-Denis et Montreuil avec la position de chaque numéro, environ 3 Mo) et `data/ban-voies-idf.csv` (chaque nom de rue d'Île-de-France avec sa commune et son ancienne commune, environ 3 Mo, `parser/ban_streets.py`), d'où la construction tire `web/streets-idf.jsonl`, non versionné, pour les suggestions de la recherche. Pour les rafraîchir : `fetch-ban`, relire le `git diff`, puis reporter la date et les deux empreintes affichées dans `BAN_SOURCE`. Les données de la BAN sont sous [Licence Ouverte / Etalab 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).

La position GPS des structures (`ll`) vient du géocodeur de la BAN, dont les réponses sont gardées dans un extrait versionné, `data/geocoded-addresses.csv` (une ligne par adresse, réponses refusées comprises). Après l'ajout d'une source, `fetch-geocode` envoie les nouvelles adresses, puis `build` relit l'extrait sans réseau. Une position fausse étant pire que pas de position, `parser/geocode.py` ne garde une réponse que si elle est au numéro ou à la rue, dans le bon département, la bonne commune et la bonne rue : par exemple « 3, rue Henri Dunant, 91700 Fleury-Mérogis », que le géocodeur ne connaît pas et place rue Hannah Arendt, est refusée. Une adresse imprimée sans commune est envoyée avec celle que nomme la structure (« 146, rue Charles de Gaulle » du « CMP adultes de Mayenne » devient « 146, rue Charles de Gaulle, Mayenne », que le géocodeur plaçait sinon à Bures-sur-Yvette, dans l'Essonne). Environ 97 % des structures sont placées.

Pour forcer : `PSYMAP_ALLOW_PDF_HASH_MISMATCH=1`, puis lancer les tests pour voir ce qui a changé.

</details>

<details>
<summary>Noms du guide GHU Paris</summary>

Le guide Psycom de Paris nomme la plupart des structures par leur seul type (« CMP »). Le GHU Paris publie son propre « Guide des structures » (janvier 2024) où les mêmes lieux ont un nom propre. Exemple : le « CMP » du 7 rue de Bucarest (75G05-06) y est le « CMP Amsterdam ».

`parser/ghu_parser.py` rapproche les deux guides par adresse et type. Le nom GHU devient un alias : cherchable et affiché sous la structure, sans remplacer le nom Psycom.

Ce guide est aussi la source datée (janvier 2024) des CMP de 12 secteurs parisiens que seul le guide Psycom 2021 listait : il est donc obligatoire, téléchargé et vérifié (SHA-256) comme les autres. Un téléchargement coupé par le serveur est retenté.

</details>

<details>
<summary>Structures imprimées plusieurs fois</summary>

Une même structure apparaît souvent à plusieurs endroits, rarement écrite pareil. Exemple : le CPOA de Sainte-Anne est dans la liste des urgences de chaque guide, avec « Hôpital Sainte-Anne » tantôt dans l'adresse, tantôt dans le nom, tantôt absent.

`parser/identity.py` donne aux copies un même numéro de groupe (clé `k`) : mêmes téléphones, même adresse du numéro de rue au code postal, et les mots d'un nom tous présents dans l'autre. L'application affiche alors chaque groupe une seule fois, dans la recherche comme sur les fiches secteur. Les enregistrements ne sont pas fusionnés : chacun garde son guide, sa liste et sa page source. Le détail des règles est en tête du fichier.

</details>

<details>
<summary>Communes officielles</summary>

À chaque construction, la liste des communes de France métropolitaine, de La Réunion et de la Guadeloupe est téléchargée depuis [geo.api.gouv.fr](https://geo.api.gouv.fr/). Elle sert à vérifier qu'aucune commune ne manque et à corriger les noms mal extraits.

Chaque téléchargement met à jour `data/geo-api-communes.json`, versionné : un changement apparaît dans `git diff`. Si le service est injoignable, la construction échoue, sauf avec `PSYMAP_ALLOW_LOCAL_COMMUNES=1`.

</details>

<details>
<summary>Version et format des données</summary>

Le numéro de version, affiché dans la barre du haut, est défini à un seul endroit : `__version__` dans `parser/build_data.py`. Il passe par `site-config.js` (`window.PSYMAP_CONFIG.version`) : changer de version demande seulement de relancer `serve` ou de regénérer `site-config.js`.

Chaque version a ses notes de version en français dans `docs/changelog/<version>/fr.md` (format décrit dans `parser/changelog.py`), et `tests/test_changelog.py` échoue si la version courante n'en a pas. `serve` et `generate` les servent sous `changelog.json` : après une mise à jour, la fenêtre « Nouveautés » montre les versions que ce navigateur n'a pas encore vues (la dernière version vue est gardée dans le `localStorage`, rien n'est montré à la première visite), et « À propos » donne l'historique complet.

Le format de `web/data.jsonl` (une ligne par secteur, structure hors secteur, commune ou rue) est décrit dans `parser/datafile.py`, et le contenu de chaque champ dans l'en-tête de `parser/build_data.py`.

</details>

## Tests

```sh
python parser/build_data.py build   # les tests lisent web/data.jsonl
python -m pytest tests
```

Les tests qui ont besoin des données ou des PDF sont ignorés tant qu'ils sont absents.

Un hook `pre-push` versionné (`.githooks/pre-push`) refuse de pousser autre chose que la branche `main` vers `main` (la branche `old` contient des données des guides dans son historique), puis lance `scripts/check_js.py` (noms utilisés sans être définis dans `web/*.js`, erreur que le navigateur ne montre qu'à l'exécution de la ligne) et les tests. À activer une fois par clone :

```sh
git config core.hooksPath .githooks
```

<details>
<summary>Contenu des tests</summary>

| Fichier | Ce qui est testé |
|---|---|
| `test_parsers.py` | Fonctions d'extraction (téléphones, en-têtes de secteur, structures, communes, tranches de numéros), avec un test de non-régression par bug corrigé. |
| `test_unit_parser.py` | Structures intersectorielles, non sectorisées et urgences, sur des pages simulées et sur le guide 95. |
| `test_data.py` | Invariants des données : chaque rue et commune a des secteurs adulte et enfant existants, chaque secteur a une page source et un téléphone, toutes les communes officielles sont présentes, etc. |
| `test_anap_parser.py` | Lecture de la carte ANAP sur des lignes simulées : codes secteur (Corse comprise), communes coupées, communes déléguées et anciennes communes. |
| `test_france.py` | Invariants de `web/france.jsonl` : chaque fiche a un lien vers la carte ANAP (ou vers la page de l'annuaire F2RSM pour les secteurs du 59, 62 et 80 qui y ont des CMP, ou du livret du CH Guillaume Régnier pour ses secteurs du 35, ou de la plaquette du CH Gérard Marchant pour les secteurs adultes du 31), chaque secteur cité existe, communes connues (Nice, Afa, Marseille 1er), CMP connus (59I13, 35G03, 31G06). |
| `test_dom_tables.py` | Secteurs de La Réunion (rapport d'activité 2025 de l'EPSMR et PRS de l'ARS) et de la Guadeloupe (rapport de la CRC) : les 24 et 32 communes ont chacune un secteur adulte et un secteur enfant, et chaque secteur figure sur sa page du PDF avec ses communes. |
| `test_finess_parser.py` | Rattachement des CMP FINESS aux secteurs : code dans le nom, âge, villes coupées entre plusieurs secteurs (Nantes), unités pénitentiaires écartées, arrondissements de Lyon, et numéro FINESS cité par chaque secteur de `web/france.jsonl`. |
| `test_regnier_parser.py` | Lecture du livret du CH Guillaume Régnier : nombre de structures par secteur, noms sur deux lignes, secteur « G03-G12 » lu comme 35G03. |
| `test_marchant_parser.py` | Lecture de la plaquette du CH Gérard Marchant : un CMP par secteur adulte de Toulouse, CMP des Arènes partagé entre les secteurs 2 et 6 avec leurs propres quartiers, césures de fin de ligne retirées (« Bari- / goude »). |
| `test_pdf_consistency.py` | Sur chaque page d'index, le nombre de lignes extraites vaut la moitié du nombre de codes secteur imprimés. |
| `test_ghu_parser.py` | Lecture du guide GHU Paris et rapprochement des noms. |
| `test_fetch_scripts.py` | En-têtes PEP 723 de `build_data.py` et des scripts `fetch_*.py` (chacun déclare exactement les paquets que ses imports demandent) et exemples (doctests) des scripts `fetch_*.py`, sans réseau. |
| `test_identity.py` | Regroupement des copies d'une structure (CPOA écrit de cinq façons) sans fusionner deux services d'un même standard (urgences pédiatriques et psychiatriques). |
| `test_build_env.py` | SHA-256, téléchargement (reprise), repli sur les communes locales, réglages umami, serveur local. |
| `test_pwa.py` | Application installable : chaque fichier de la liste de `sw.js` existe et chaque fichier chargé par les pages y figure, icônes du manifeste. |
| `test_search.mjs`, `test_idf_streets.mjs`, `test_common.mjs` | Moteur de recherche, autocomplétion (dont les rues d'Île-de-France de `streets-idf.jsonl`) et fonctions partagées (`node --test tests/*.mjs`, aussi lancé par pytest si `node` est installé). Retrouve une rue sur quatre de l'index à partir d'une saisie naturelle. |

</details>

## Organisation du code

Le rôle de chaque fichier, l'ordre de chargement des scripts, ce qui est gardé dans le navigateur et la logique écrite à la fois en Python et en JavaScript sont décrits dans [ARCHITECTURE.md](ARCHITECTURE.md) (en anglais).

## Limites connues

Vérifiez toujours dans le guide (lien « page du PDF » sous chaque résultat). En particulier, les guides 92 et 94 datent de 2018 : les sectorisations ont pu changer depuis.

<details>
<summary>Toutes les limites</summary>

- **Alias GHU Paris** : seules les structures dont l'adresse et le type concordent sans ambiguïté reçoivent un alias (5 pour l'édition de janvier 2024). Un même nom peut couvrir plusieurs adresses (« CMP Périnatalité et Petite Enfance » pour trois CMP du 75I03).
- **Paris** : quelques erreurs d'arrondissement dans le guide (par exemple « Lecourbe rue 245-FIN, 200-FIN » imprimée dans le 5e). Elles sont gardées telles quelles et l'application signale un résultat trouvé dans un autre arrondissement que celui saisi.
- **Voies absentes de l'index des rues** (Paris, Saint-Denis, Montreuil) : une voie plus récente que le guide (l'index de Paris date de 2021) reçoit le secteur des voies indexées les plus proches d'après la Base Adresse Nationale, marqué « approximatif » : une limite de secteur peut passer entre elles. Les places, ponts et promenades, que l'index nomme souvent autrement, ne sont pas tous rapprochés. Les voies de l'ancienne commune de Pierrefitte-sur-Seine ne sont pas concernées (secteur propre, sans index des rues). La recherche avancée ne propose pas ces voies dans sa liste, mais les trouve quand on tape leur nom.
- **Seine-Saint-Denis** : certaines lettres du PDF sont cassées (« ondy » pour Bondy), corrigées par rapprochement avec les noms officiels. Certains noms de structures restent illisibles (« CMP et AFT ... ċesoins »).
- **Communes fusionnées** : Pierrefitte-sur-Seine est rattachée à Saint-Denis (2025). Gouzangrez est rattachée à Commeny (non vérifié). L'ancien nom reste cherchable.
- **Wy-dit-Joli-Village** (95) est absente de l'index du guide 95 : ses secteurs viennent des outils de sectorisation adulte et infanto-juvénile de l'ARS Île-de-France.
- **Oise et Aisne (expérimental)** : l'arrêté ARS date de décembre 2023 et l'annuaire F2RSM de février 2025. La commune des Hauts-Talican (60694, commune nouvelle) est lue sous le code 60054 de l'arrêté. Les CMP de l'annuaire portent souvent un nom générique (« CMP adultes ») : les chercher par ville (« cmp beauvais ») ne marche pas, tapez plutôt la commune ou le code secteur (`60G01`). Dans l'Aisne, Hargicourt (02370) n'a pas de ligne dans les tableaux adultes de l'arrêté (seulement 02I01, page 89) : elle est donc absente des résultats. L'arrêté liste aussi l'ancienne commune de Filain (02311), avec les mêmes secteurs que Pargny-et-Filain qui l'a absorbée : cette ligne est ignorée.
- **Nord, Pas-de-Calais et Somme (expérimental)** : les secteurs ont leurs CMP dans l'annuaire F2RSM (un CMP partagé par deux secteurs, comme celui d'Arras pour 62G18 et 62G19, est listé dans les deux). 59G17 et 80G08, absents de l'annuaire, prennent les leurs sur les sites de l'EPSM Lille Métropole et de l'EPSM de la Somme. Le secteur enfant 62I08 (CMP de Berck, Étaples et Auchy-lès-Hesdin) n'existe pas sur la carte ANAP : ses communes y sont en 62I02, et l'application les remet en 62I08 comme l'arrêté et l'annuaire.
- **Ille-et-Vilaine (expérimental)** : le livret du CH Guillaume Régnier (juin 2025) couvre 11 des 15 secteurs ANAP. 35G01, 35G02, 35G11 et 35I01 dépendent des hôpitaux de Saint-Malo et de Redon (fiche sans CMP). Le livret regroupe 35G03 et un ancien 35G12 (« Secteur G03-G12 ») : ses structures vont à 35G03, seul connu de l'ANAP. Le secteur adolescents I09 (CASSAJA, points santé universitaires) n'a pas de communes sur la carte ANAP : il n'est pas affiché. Pour 35G05, le livret ne donne que le centre de jour Les Colombes. Rennes est coupée entre 7 secteurs adultes, sans dire quel quartier va où.
- **Haute-Garonne (expérimental)** : la plaquette du CH Gérard Marchant date de 2018 (date du PDF, c'est encore celle que l'hôpital met en lien) : adresses et téléphones peuvent avoir changé. Elle ne donne que les CMP de Toulouse même : une commune de banlieue ou de campagne du même secteur (31G02 va jusqu'à Boussens) a son propre CMP, absent, ce que rappelle la note de chaque CMP. Les secteurs enfants (31I01 à 31I03) restent sans CMP. Toulouse est coupée entre 8 secteurs adultes par l'ANAP, sans quartiers : la note de chaque CMP liste les quartiers qu'il dessert, certains dans deux secteurs à la fois (Guilheméry en 4 et 8, Fontaine Lestang en 1 et 2).
- **Autres départements (carte ANAP, expérimental)** : la carte ne donne que l'établissement désigné de chaque secteur, sans CMP ni téléphone. 87 communes, surtout des grandes villes, sont coupées entre plusieurs secteurs sans que la carte dise quel quartier va où (Nantes en a 11, Toulouse 8, Nice 6). 37 communes n'y figurent pas du tout, dont Vitry-le-François (51) et Bar-sur-Seine (10) : l'application les dit absentes des sources. Les noms de la carte sont en majuscules sans apostrophes : l'application affiche les noms officiels. Le lien d'un secteur ouvre la carte filtrée sur la première commune du secteur (un filtre sur le code secteur n'a pas pu être vérifié). La licence de réutilisation des données ANAP n'est pas indiquée sur la carte.
- **CMP du répertoire FINESS (niveau « Probable »)** : FINESS donne l'adresse et le téléphone de chaque CMP et CATTP, pas son secteur. psymap le déduit : code de secteur écrit dans le nom (« CATTP NORD ENFANTS 80I01 »), sinon secteur adulte ou enfant de sa commune selon que le nom dit « adultes » ou « enfants », sinon les deux (le CMP le signale). Vérifié sur les départements à guide Psycom ou arrêté : 114 CMP sur 117 dont l'âge est connu tombent dans le secteur du guide. Un CMP d'une ville coupée entre plusieurs secteurs n'est rattaché que si son nom donne le code. Un secteur ne reçoit ces CMP que si aucune autre source ne lui en donne, et ces communes ne comptent pas dans l'objectif de la page « état des sources ». FINESS n'a pas de page publique par établissement : le lien mène au jeu de données, et chaque lieu donne son numéro FINESS. Les noms et adresses sont en majuscules sans accents dans FINESS : psymap n'en remet que la casse (« rue de l'Ecole »).
- **Secteurs sans fiche propre** : 95G05-A utilise la fiche 95G05. Les coordonnées de 77G09, 77G10, 95G01 et 95G02 viennent d'une liste intersectorielle (signalé dans l'application).
- **Tranches ambiguës** (« Pairs 2 > 24 Impairs ») : non interprétées, l'application demande de les lire.
- **Recherche avancée** : son état n'est pas repris dans l'URL.
- **Structures hors secteur** : seules les listes par zone et les pages d'urgences sont reprises, pas les pages par thème (médico-social, ressources, associations). Quelques noms d'urgences restent collés à la ligne suivante (le CPOA, le SAU de Trousseau).
- **Liens de la fiche à imprimer** : ils désignent les structures par leur position dans les données. Après une reconstruction à partir d'une nouvelle édition, un ancien lien peut désigner une autre structure.
- **Lecteurs PDF mobiles** : certains ignorent `#page=N`, d'où le numéro de page écrit dans le lien.

</details>
