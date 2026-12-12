# psymap

Trouver en quelques secondes le **secteur de psychiatrie** (adulte et enfant) d'un patient à partir de son adresse, avec les numéros de téléphone du secteur, et imprimer une fiche pour le patient.

[![capture de psymap](docs/screenshot.webp)](https://psymap.olicorne.org)

> [!WARNING]
> Île-de-France (Paris, 77, 78, 91, 92, 93, 94, 95), plus l'Oise (60) et l'Aisne (02) en expérimental. Vérifiez toujours le résultat dans la source.
>
> L'extension au reste de la France est en cours : le choix « Toute la France » (marqué expérimental, jamais choisi par défaut) sous la barre de recherche ajoute les départements déjà couverts hors Île-de-France.

- **Démo en ligne** : <https://psymap.olicorne.org>
- **Source des données** : les [guides santé mentale du Psycom](https://www.psycom.org/sorienter/les-guides-sante-mentale/), un par département d'Île-de-France. Pour l'Oise et l'Aisne : l'[arrêté de sectorisation de l'ARS Hauts-de-France n°2023-76](https://www.hauts-de-france.gouv.fr/sites/default/files/contenu/telechargement/113554/849229/file/recueiln%20%C2%B0110%20du%205%20f%C3%A9vrier%202024.pdf) (secteur de chaque commune) et l'[annuaire des CMP de la F2RSM Psy](https://www.f2rsmpsy.fr/fichs/32486.pdf) (coordonnées). Chaque résultat renvoie à la bonne page du PDF.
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
| `75G16` | La fiche du secteur |
| `cmp javel`, `hdj` | Les structures dont le nom contient ces mots |

Quand la saisie est ambiguë, tous les résultats possibles sont affichés avec un avertissement. La requête est reprise dans l'URL (`#q=...`) : un résultat peut être mis en favori ou partagé.

Chaque structure a une icône d'impression qui ouvre une **fiche modifiable** pour le patient.

<details>
<summary>Plus d'exemples de recherche</summary>

- `rue hoche 51 93100` : numéro après la rue, code postal.
- `saint ou` : saisie partielle, avec des propositions de communes.
- `Paris 15e` : les secteurs de l'arrondissement (le secteur dépend alors de la rue).
- `75g02` : un secteur commun comme 75G01-02 est trouvé par chacun de ses codes. Sans département, `g18` ou `i05` donne ce secteur dans chaque département.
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

Par défaut, la recherche porte sur l'Île-de-France. Le choix « Toute la France » ajoute les départements lus dans d'autres sources (l'Oise et l'Aisne pour l'instant). Le choix est gardé d'une visite à l'autre.

Hors Île-de-France, une commune donne directement ses secteurs adulte et enfant, chacun avec le lien vers sa page de l'arrêté ; il n'y a pas d'index des rues. Les fiches secteur listent les CMP de l'annuaire F2RSM Psy. Le CPOA étant parisien, l'application rappelle d'appeler le 15 en cas d'urgence.

</details>

<details>
<summary>Recherche avancée</summary>

Le bouton « Recherche avancée » remplace la barre par trois champs avec autocomplétion : commune, puis voie, puis numéro. Les fautes de frappe sont tolérées. Flèches haut et bas pour choisir, Entrée pour valider.

Le champ voie n'est actif que pour les communes dont le guide donne un index des rues (Paris, Saint-Denis, Montreuil). Ailleurs, le secteur dépend de la commune ou du quartier.

</details>

<details>
<summary>Structures intersectorielles, non sectorisées et urgences</summary>

Les guides listent aussi des structures par zone de proximité et les services d'urgences. Elles sont cherchables par nom (« sau necker », « emapsy ») et par titre de liste (« urgences pédiatriques »).

Sur la fiche d'un secteur, elles apparaissent dans des groupes repliés :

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

« Rétablir le texte d'origine » annule les modifications. « Imprimer » ouvre la fenêtre d'impression, en noir sur blanc.

Pour plusieurs structures sur la même fiche : cochez leurs cases (ou Maj+clic sur la ligne), puis « Imprimer » dans la barre du bas. Le texte modifié n'est jamais enregistré ni envoyé.

</details>

<details>
<summary>Adresse introuvable, thème</summary>

- **Adresse ou secteur introuvable** : l'application affiche le numéro du **CPOA** (Centre Psychiatrique d'Orientation et d'Accueil, urgences psychiatriques régionales, à partir de 16 ans), tiré du guide de Paris.
- **Thème** : violet jour / nuit (bouton soleil / lune). Suit par défaut le réglage de l'appareil, puis garde le dernier choix.

</details>

<details>
<summary>Application installable, utilisation hors ligne</summary>

psymap est une application web installable (PWA) : « Ajouter à l'écran d'accueil » (Android, iPhone) ou l'icône d'installation de la barre d'adresse (Chrome, Edge) l'ouvre ensuite comme une application, sans barre de navigateur.

Une fois la page ouverte une première fois, elle marche **sans réseau** (sous-sol d'hôpital, pas de signal) : recherche et fiche d'impression utilisent la dernière copie des données vue en ligne. En ligne, chaque fichier est toujours redemandé au serveur, donc une mise à jour des données apparaît dès le chargement suivant. Hors ligne, « Vérifier l'adresse » ne fonctionne pas.

Cela demande `https` (ou `localhost`) : avec `serve --host 0.0.0.0` en `http` sur un réseau local, le site marche, mais seulement en ligne.

</details>

## Confidentialité

La recherche est **entièrement locale** : le navigateur charge `data.jsonl` (environ 220 Kio compressé) et cherche lui-même. Seul le bouton « Vérifier l'adresse » envoie la saisie à un service externe (la [Base Adresse Nationale](https://adresse.data.gouv.fr/)), et uniquement au clic.

<details>
<summary>Ce qui est gardé dans le navigateur, mesure d'audience</summary>

Gardé localement, jamais envoyé :

- le choix adulte / enfant ;
- les 5 dernières recherches, 72 heures au plus (elles peuvent contenir l'adresse d'un patient : sur un poste partagé, pensez à « Effacer ») ;
- le temps de l'onglet, les structures cochées pour l'impression ;
- une copie des fichiers du site et des données, pour l'utilisation hors ligne (jamais les recherches).

Mesure d'audience (désactivée par défaut) : si les variables `PSYMAP_UMAMI_*` sont définies, les pages chargent [umami](https://umami.is/), qui compte les visites sans cookie. L'adresse cherchée n'est jamais transmise : elle est dans la partie `#q=...` de l'URL, que le script ignore (`data-exclude-hash`). La démo en ligne utilise cette mesure.

</details>

## Assistants IA

Les résultats sont dessinés en JavaScript, donc un assistant IA (ChatGPT, Claude, Perplexity...) qui lit la page n'y voit rien. Les mêmes données existent en Markdown, en pages statiques reliées entre elles :

- `/llms.txt` : ce qu'est psymap, les précautions, la liste des départements (point d'entrée, au format [llms.txt](https://llmstxt.org/)) ;
- `/md/departement/75.md` : communes du département et structures non rattachées à un secteur ;
- `/md/commune/75115.md` : secteurs de la commune, et tableau des rues quand elle est découpée par rues ;
- `/md/secteur/75G16.md` : structures du secteur (CMP en premier), unités qui le desservent, communes concernées.

Donner l'adresse `https://psymap.olicorne.org/llms.txt` à un assistant suffit : il suit les liens tout seul. Chaque page renvoie à la page du PDF source, comme l'application.

<details>
<summary>Comment les assistants trouvent ces pages</summary>

Les pages HTML les signalent (`<link rel="alternate" type="text/markdown">`, une note cachée `#agent-note` lue par les extracteurs de texte, la meta description, un `<noscript>`). En ligne, Caddy ajoute un en-tête `Link`, répond le Markdown à une requête `Accept: text/markdown` ou d'un agent IA connu (et à `curl`), redirige les adresses devinées (`/.well-known/llms.txt`, `/index.md`...) et répond une 404 en Markdown. Ces règles sont dans `docs/caddy-agents.caddy`, à coller dans le bloc du site.

Les pages sont générées depuis `web/data.jsonl` par `parser/llm_pages.py`, jamais écrites dans `web/` : `serve` les sert depuis la mémoire, et `python parser/build_data.py markdown --out DOSSIER` les écrit à côté du dossier publié (`DOSSIER/llms.txt`, `DOSSIER/md/...`).

</details>

## Réutiliser les données

Toute la base structurée est un seul fichier, celui que lit l'application : <https://psymap.olicorne.org/data.jsonl> (environ 1,7 Mio, 220 Kio compressé), ou `web/data.jsonl` après `build`. Il contient toutes les zones (Île-de-France et départements expérimentaux) et se met à jour à chaque déploiement. Citez les sources : chaque fiche renvoie à une entrée de `guides` (lien du PDF, et page dans le champ `page`).

<details>
<summary>Format</summary>

[JSON Lines](https://jsonlines.org/) : un objet JSON par ligne, dont le champ `t` donne le type. Une ligne de chaque type :

```json
{"t":"meta","generated":"2026-12-11","guides":{"75":{"title":"Paris","edition":"2021","url":"https://...pdf"},"hdf-arrete":{"name":"arrêté ARS Hauts-de-France n°2023-76 du 26/12/2023",...}},"cpoa":{...}}
{"t":"sector","code":"60G01","d":"60","g":"f2rsm-cmp","page":18,"att":"Établissement désigné : EPSM de l'Oise","own":true,"shared":[],"st":[{"n":"CMP adultes","a":"26, rue du Pont Arcole, 60000 Beauvais","p":["03 44 02 53 85"]}]}
{"t":"unit","d":"75","page":29,"cat":"urg","sub":"Accueil des urgences psychiatriques pédiatriques","age":"c","st":[{"n":"SAU Hôpital Armand Trousseau",...}]}
{"t":"commune","d":"60","g":"hdf-arrete","name":"Beauvais","insee":"60057","cp":["60000"],"alias":[],"streets":false,"parts":[{"label":"Beauvais","part":"","a":"60G01","c":"60I02","page":38,"pc":122}]}
{"t":"street","r":["Lecourbe rue",14,"1-243",[[1,1,243]],"75G14","75I07",284]}
```

- `meta` (une seule ligne, la première) : date de construction, sources (`guides`, par département Psycom ou par nom de source), CPOA.
- `sector` : un secteur (`G` adulte, `I` enfant) et ses structures `st` (`n` nom, `a` adresse, `p` téléphones, et parfois `f` fax, `e` courriels, `note`, `site`).
- `unit` : une structure hors des fiches secteur (`cat` : `inter` intersectoriel, `nonsect` non sectorisé, `urg` urgences ; `s` secteurs desservis).
- `commune` : une commune (code INSEE) et ses secteurs `parts` (`a` adulte, `c` enfant ; plusieurs parts quand la commune est coupée en quartiers). `parts` vide et `streets` vrai : la commune est découpée par rues.
- `street` : une ligne d'index des rues, en tableau pour gagner de la place : `[nom, rang de la commune, numéros tels qu'imprimés, numéros lus, secteur adulte, secteur enfant, page]`. Le rang est celui de la commune parmi les lignes `commune` du fichier (la 15e ligne `commune` a le rang 14). Numéros lus : liste de `[parité, premier, dernier]` (parité 1 impair, 0 pair, `null` les deux ; dernier `null` jusqu'au bout de la rue), `[]` pour toute la rue, `null` si illisible.
- Source d'une fiche : son champ `g` s'il existe, sinon son département `d`, à chercher dans `meta.guides`.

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

Les données et les PDF ne sont **pas versionnés** : voir [Démarrage rapide](#démarrage-rapide). Le script se lance aussi sans installation grâce à son en-tête PEP 723 : `uv run parser/build_data.py serve`.

Pour mettre le site en ligne : lancez `build`, puis copiez le dossier `web/` sur n'importe quel hébergement statique, avec les pages Markdown de `markdown --out` (voir [Assistants IA](#assistants-ia)) dans le même dossier publié. Le site ne fonctionne pas ouvert en `file://`.

<details>
<summary>Commandes et options</summary>

```sh
python parser/build_data.py serve            # construit si besoin et lance le site
python parser/build_data.py download         # télécharge les 8 guides Psycom et le guide GHU Paris
python parser/build_data.py build            # PDF -> web/data.jsonl (environ 1 min)
python parser/build_data.py fetch-communes   # met à jour la copie locale des communes officielles
python parser/build_data.py site-config      # affiche site-config.js (mesure d'audience)
python parser/build_data.py markdown --out D # écrit llms.txt et md/ (pages pour assistants IA) dans D
```

Options de `serve` : `--host` (par exemple `0.0.0.0` pour le réseau local), `--port`, `--rebuild` pour reconstruire les données même si elles existent.

</details>

<details>
<summary>Variables d'environnement</summary>

Toutes sont désactivées par défaut, sauf `PSYMAP_UMAMI_DNT`. Activer avec `1`, `true`, `yes` ou `on`. Voir aussi `env.example`.

| Variable | Effet |
|---|---|
| `PSYMAP_DOWNLOAD_PDFS` | `build` et `serve` téléchargent les PDF manquants. Sinon la construction s'arrête et liste les guides Psycom manquants (le guide GHU Paris, facultatif, donne seulement un avertissement). |
| `PSYMAP_ALLOW_PDF_HASH_MISMATCH` | Accepte un PDF dont le SHA-256 diffère de celui attendu, avec un avertissement. |
| `PSYMAP_ALLOW_LOCAL_COMMUNES` | Utilise `data/geo-api-communes.json` si geo.api.gouv.fr est injoignable. |
| `PSYMAP_UMAMI_URL` | Adresse du script umami (par exemple `https://u.example.org/script.js`). Avec `PSYMAP_UMAMI_WEBSITE_ID`, active la mesure d'audience. |
| `PSYMAP_UMAMI_WEBSITE_ID` | Identifiant du site dans umami. |
| `PSYMAP_UMAMI_DNT` | Respecte « Do Not Track » (activé par défaut, `0` pour compter aussi ces visites). |

Les réglages umami sont lus par `serve`, qui sert `site-config.js`, et par `site-config`, qui affiche ce fichier. Pour un hébergement statique, enregistrez cette sortie sous `site-config.js` dans le dossier publié. Sans ce fichier, les pages fonctionnent sans mesure d'audience.

</details>

<details>
<summary>Vérification des PDF</summary>

Les extracteurs dépendent de la mise en page exacte de chaque édition. Le SHA-256 attendu de chaque PDF est écrit dans `GUIDES` (`parser/build_data.py`), à côté de son URL. Si le Psycom publie une nouvelle édition à la même adresse, la construction s'arrête avec un message explicite.

Pour forcer : `PSYMAP_ALLOW_PDF_HASH_MISMATCH=1`, puis lancer les tests pour voir ce qui a changé.

</details>

<details>
<summary>Noms du guide GHU Paris</summary>

Le guide Psycom de Paris nomme la plupart des structures par leur seul type (« CMP »). Le GHU Paris publie son propre « Guide des structures » (janvier 2024) où les mêmes lieux ont un nom propre. Exemple : le « CMP » du 7 rue de Bucarest (75G05-06) y est le « CMP Amsterdam ».

`parser/ghu_parser.py` rapproche les deux guides par adresse et type. Le nom GHU devient un alias : cherchable et affiché sous la structure, sans remplacer le nom Psycom.

Ce guide est facultatif. Il est téléchargé et vérifié (SHA-256) comme les autres. S'il manque ou si le site du GHU est injoignable, la construction continue sans alias, avec un avertissement. Un téléchargement coupé par le serveur est retenté.

</details>

<details>
<summary>Structures imprimées plusieurs fois</summary>

Une même structure apparaît souvent à plusieurs endroits, rarement écrite pareil. Exemple : le CPOA de Sainte-Anne est dans la liste des urgences de chaque guide, avec « Hôpital Sainte-Anne » tantôt dans l'adresse, tantôt dans le nom, tantôt absent.

`parser/identity.py` donne aux copies un même numéro de groupe (clé `k`) : mêmes téléphones, même adresse du numéro de rue au code postal, et les mots d'un nom tous présents dans l'autre. L'application affiche alors chaque groupe une seule fois, dans la recherche comme sur les fiches secteur. Les enregistrements ne sont pas fusionnés : chacun garde son guide, sa liste et sa page source. Le détail des règles est en tête du fichier.

</details>

<details>
<summary>Communes officielles</summary>

À chaque construction, la liste des communes d'Île-de-France, de l'Oise et de l'Aisne est téléchargée depuis [geo.api.gouv.fr](https://geo.api.gouv.fr/). Elle sert à vérifier qu'aucune commune ne manque et à corriger les noms mal extraits.

Chaque téléchargement met à jour `data/geo-api-communes.json`, versionné : un changement apparaît dans `git diff`. Si le service est injoignable, la construction échoue, sauf avec `PSYMAP_ALLOW_LOCAL_COMMUNES=1`.

</details>

<details>
<summary>Version et format des données</summary>

Le numéro de version, affiché dans la barre du haut, est défini à un seul endroit : `__version__` dans `parser/build_data.py`. Il passe par `site-config.js` (`window.PSYMAP_CONFIG.version`) : changer de version demande seulement de relancer `serve` ou de regénérer `site-config.js`.

Le format de `web/data.jsonl` (une ligne par secteur, structure hors secteur, commune ou rue) est décrit dans `parser/datafile.py`, et le contenu de chaque champ dans l'en-tête de `parser/build_data.py`.

</details>

## Tests

```sh
python parser/build_data.py build   # les tests lisent web/data.jsonl
python -m pytest tests
```

Les tests qui ont besoin des données ou des PDF sont ignorés tant qu'ils sont absents.

<details>
<summary>Contenu des tests</summary>

| Fichier | Ce qui est testé |
|---|---|
| `test_parsers.py` | Fonctions d'extraction (téléphones, en-têtes de secteur, structures, communes, tranches de numéros), avec un test de non-régression par bug corrigé. |
| `test_unit_parser.py` | Structures intersectorielles, non sectorisées et urgences, sur des pages simulées et sur le guide 95. |
| `test_data.py` | Invariants des données : chaque rue et commune a des secteurs adulte et enfant existants, chaque secteur a une page source et un téléphone, toutes les communes officielles sont présentes, etc. |
| `test_pdf_consistency.py` | Sur chaque page d'index, le nombre de lignes extraites vaut la moitié du nombre de codes secteur imprimés. |
| `test_ghu_parser.py` | Lecture du guide GHU Paris et rapprochement des noms. |
| `test_identity.py` | Regroupement des copies d'une structure (CPOA écrit de cinq façons) sans fusionner deux services d'un même standard (urgences pédiatriques et psychiatriques). |
| `test_build_env.py` | SHA-256, téléchargement (reprise, guide GHU facultatif), repli sur les communes locales, réglages umami, serveur local. |
| `test_pwa.py` | Application installable : chaque fichier de la liste de `sw.js` existe et chaque fichier chargé par les pages y figure, icônes du manifeste. |
| `test_search.mjs`, `test_common.mjs` | Moteur de recherche, autocomplétion et fonctions partagées (`node --test tests/*.mjs`, aussi lancé par pytest si `node` est installé). Retrouve une rue sur quatre de l'index à partir d'une saisie naturelle. |

</details>

## Organisation du code

<details>
<summary>Fichiers</summary>

| Fichier | Rôle |
|---|---|
| `parser/build_data.py` | Ligne de commande, vérification des PDF, assemblage des données |
| `parser/pdf_layout.py` | Mots et lignes d'une page PDF (PyMuPDF) |
| `parser/pdf_fonts.py` | Réparation des polices dont la table ToUnicode est incomplète (guide 93) |
| `parser/index_parser.py` | Index des rues (Paris, Saint-Denis, Montreuil) et des communes |
| `parser/sector_parser.py` | Fiches secteur (structures, adresses, téléphones) |
| `parser/unit_parser.py` | Structures intersectorielles, non sectorisées et urgences |
| `parser/ghu_parser.py` | Noms des structures parisiennes du guide GHU Paris |
| `parser/hdf_parser.py` | Hauts-de-France : secteur de chaque commune (arrêté ARS) et CMP de chaque secteur (annuaire F2RSM Psy) |
| `parser/identity.py` | Copies d'une même structure imprimée plusieurs fois (le CPOA dans chaque guide), affichées une seule fois |
| `parser/communes.py` | Rapprochement avec les communes officielles, tranches de numéros |
| `parser/datafile.py` | Lecture et écriture de `web/data.jsonl` |
| `parser/llm_pages.py` | Pages Markdown pour les assistants IA (`llms.txt`, `md/`) |
| `parser/paths.py` | Emplacements des fichiers, définis une seule fois |
| `web/search.js` | Moteur de recherche et autocomplétion (fonctions pures) |
| `web/common.js` | Lecture des données, rendu partagé (liens et noms des sources), filtre de zone, ajout du script umami |
| `web/app.js`, `web/index.html` | Page de recherche, pensée d'abord pour le téléphone |
| `web/print.js`, `web/print.html` | Fiche à imprimer |
| `web/theme.js`, `web/style.css` | Thème violet jour / nuit |
| `web/sw.js`, `web/manifest.webmanifest` | Application installable et hors ligne (stratégie expliquée en tête de `sw.js`) |
| `web/icons/` | Icône : `icon.svg` est la source, les PNG en sont tirés par `rsvg-convert -w 192 -h 192 icon.svg -o icon-192.png` (de même 512 et 180 pour `apple-touch-icon.png`) |

</details>

<details>
<summary>Logique en double Python / JavaScript</summary>

Deux morceaux de logique existent en Python (construction) et en JavaScript (navigateur), et doivent rester identiques :

- la normalisation des noms : `normalize_name` (`parser/communes.py`) et `norm` (`web/search.js`). Un test node compare `norm` aux doctests Python ;
- la lecture de `data.jsonl` : `read_data` (`parser/datafile.py`) et `parseDataJsonl` (`web/common.js`). Les tests Python et node chargent les données par ces deux fonctions ;
- les noms affichés, repris par les pages Markdown pour qu'un assistant lise les mêmes mots que l'application : noms des catégories de structures (`UNIT_LABELS` de `parser/llm_pages.py` et de `web/common.js`) et nom d'une source (`source_name` et `sourceName`).

</details>

## Limites connues

Vérifiez toujours dans le guide (lien « page du PDF » sous chaque résultat). En particulier, les guides 92 et 94 datent de 2018 : les sectorisations ont pu changer depuis.

<details>
<summary>Toutes les limites</summary>

- **Alias GHU Paris** : seules les structures dont l'adresse et le type concordent sans ambiguïté reçoivent un alias (5 pour l'édition de janvier 2024). Un même nom peut couvrir plusieurs adresses (« CMP Périnatalité et Petite Enfance » pour trois CMP du 75I03).
- **Paris** : quelques erreurs d'arrondissement dans le guide (par exemple « Lecourbe rue 245-FIN, 200-FIN » imprimée dans le 5e). Elles sont gardées telles quelles et l'application signale un résultat trouvé dans un autre arrondissement que celui saisi.
- **Seine-Saint-Denis** : certaines lettres du PDF sont cassées (« ondy » pour Bondy), corrigées par rapprochement avec les noms officiels. Certains noms de structures restent illisibles (« CMP et AFT ... ċesoins »).
- **Communes fusionnées** : Pierrefitte-sur-Seine est rattachée à Saint-Denis (2025). Gouzangrez est rattachée à Commeny (non vérifié). L'ancien nom reste cherchable.
- **Wy-dit-Joli-Village** (95) est absente de l'index du guide 95.
- **Oise et Aisne (expérimental)** : l'arrêté ARS date de décembre 2023 et l'annuaire F2RSM de février 2025. La commune des Hauts-Talican (60694, commune nouvelle) est lue sous le code 60054 de l'arrêté. Les CMP de l'annuaire portent souvent un nom générique (« CMP adultes ») : les chercher par ville (« cmp beauvais ») ne marche pas, tapez plutôt la commune ou le code secteur (`60G01`). Dans l'Aisne, Hargicourt (02370) n'a pas de ligne dans les tableaux adultes de l'arrêté (seulement 02I01, page 89) : elle est donc absente des résultats. L'arrêté liste aussi l'ancienne commune de Filain (02311), avec les mêmes secteurs que Pargny-et-Filain qui l'a absorbée : cette ligne est ignorée.
- **Secteurs sans fiche propre** : 95G05-A utilise la fiche 95G05. Les coordonnées de 77G09, 77G10, 95G01 et 95G02 viennent d'une liste intersectorielle (signalé dans l'application).
- **Tranches ambiguës** (« Pairs 2 > 24 Impairs ») : non interprétées, l'application demande de les lire.
- **Recherche avancée** : son état n'est pas repris dans l'URL.
- **Structures hors secteur** : seules les listes par zone et les pages d'urgences sont reprises, pas les pages par thème (médico-social, ressources, associations). Quelques noms d'urgences restent collés à la ligne suivante (le CPOA, le SAU de Trousseau).
- **Liens de la fiche à imprimer** : ils désignent les structures par leur position dans les données. Après une reconstruction à partir d'une nouvelle édition, un ancien lien peut désigner une autre structure.
- **Lecteurs PDF mobiles** : certains ignorent `#page=N`, d'où le numéro de page écrit dans le lien.

</details>
