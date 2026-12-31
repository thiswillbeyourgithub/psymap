# Architecture

How psymap is built, served and checked. The README (in French) says what the site does and how to run it; this file says how its parts fit together. Written with Claude Code.

## Overview

A static site with no JavaScript build step and no package manager. One Python command line (`parser/build_data.py`) turns the source PDFs and maps into two data files; the pages, the stylesheet and the scripts in `web/` are hand-written and served as is. A few files are generated at serve or deploy time and never written into `web/`.

```
data/psycom-guides-sante-mentale/*.pdf  (downloaded, not versioned, checked by SHA-256)
data/anap-zones.csv, data/ban-voies*.csv, data/geocoded-addresses.csv, data/geo-api-communes.json  (versioned extracts)
        |
        v
parser/build_data.py build ──> web/data.jsonl (Île-de-France), web/france.jsonl (rest of France), web/streets-idf.jsonl (IdF street names)   (gitignored)
        |
        v
parser/build_data.py serve           ──> web/ + generated files from memory (local)
parser/build_data.py generate --out D ──> generated files written into a copy of web/ (deploy)
        |
        v
deploy.sh (gitignored) ──> stage web/ + generate --out, rsync to the VPS site/ + docker/, compose up
        |
        v
docker/ (Caddy container, 127.0.0.1:8559) ──> behind the VPS's shared caddy (TLS, logs only)
```

The generated files (`generated_files()` in `parser/site_files.py`):

- `site-config.js`: `window.PSYMAP_CONFIG` (version, umami settings), from `__version__` and the `PSYMAP_UMAMI_*` variables;
- `changelog.json`: the release notes of `docs/changelog/<version>/fr.md`, newest first (`parser/changelog.py`);
- `llms.txt` and `md/...`: the Markdown pages for AI assistants (`parser/llm_pages.py`);
- with analytics on, the three HTML pages again, their CSP meta allowing the umami origin.

## In the browser

Every page (`index.html`, `print.html`, `status/index.html`) loads, in this order:

| file | kind | role |
| ---- | ---- | ---- |
| `style.css` | | the only stylesheet: palette tokens, layout, dialogs, banners |
| `theme.js` | classic, blocking | day / night theme before first paint (stored choice, else the system setting) |
| `logger.js` | classic, blocking | ring buffer of the console output, in memory only, for "Copier les journaux" |
| `error-banner.js` | classic, blocking | red dismissible banners for uncaught errors, rejected promises, failed scripts; `data-optional` elements are ignored. Also `showBanner()` for info banners |
| `debug.js` | classic, blocking | `?debug=1` loads the vendored eruda console (`vendor/eruda/`), otherwise does nothing |
| `site-config.js` | classic, optional | `window.PSYMAP_CONFIG`, generated (see above) |
| `app.js` / `print.js` / `status.js` | module | the page itself |

The modules share `common.js` (data loading, shared rendering, zone filter) and `page.js` (`initPage()`: umami tag, service worker, "new version online" check; Web Storage access, error banners, log formatting); the search page also imports `results.js` (HTML of the result cards, with `kind-filter.js` for the structure-type filter), `selection.js` (print selection), `autocomplete.js` (completion lists of the search fields), `changelog.js` (release notes), `searchbox.js` (typing debounce, recent searches, keyboard navigation) and `search.js` (search engine and autocompletion, pure functions, with `streets.js` for the street-name matching, `idf-streets.js` for the IdF street list (`streets-idf.jsonl`, fetched by app.js at the first keystroke: "did you mean" of a street typed without its commune, street completions) and `structure-search.js` for the sector and structure search). `sw.js` is the service worker (offline use, strategy explained at its top).

Stored in `localStorage`: `psymap.theme`, `psymap.ages` (adult / child filter), `psymap.kinds.v1` (structure types unticked in « Réglages avancés », `kind-filter.js`; versioned key, absent when everything is shown), `psymap.zone`, `psymap.recent` (last searches, 72 hours at most) and `psymap.changelogSeen` (last version whose notes were seen). In `sessionStorage`: `psymap.selection` (structures ticked for printing). Every access goes through `storageGet`/`storageSet` of `page.js`, which never throw (with cookies blocked, even reading `window.localStorage` throws): the page then works without remembering anything. `theme.js`, a classic script run before the modules, wraps its own accesses; a test in `tests/test_common.mjs` keeps the other scripts off direct Web Storage access.

## Serving

Each HTML page carries its Content-Security-Policy in a `<meta http-equiv>` tag, equal to `csp_policy()` (a test checks it): only same-origin scripts, no inline script nor `on*` attribute, connections only to the IGN geocoder and umami. The headers a meta cannot set (`frame-ancestors`, `nosniff`, ...) are in `docker/Caddyfile`, with the rules that serve the Markdown pages to AI agents. That Caddyfile is baked into the image of `docker/docker-compose.yml`, which serves the published folder `../site` read-only on `127.0.0.1:8559` with no access log; TLS, the public log and the maintenance page belong to the reverse proxy in front.

Analytics settings live in `.env` (see `env.example`), never in the repository.

## Versioning

`__version__` in `parser/build_data.py` is the only version source. Each version has French release notes in `docs/changelog/<version>/fr.md` (format in `parser/changelog.py`); `tests/test_changelog.py` fails when the current version has none. The page shows the versions this browser has not seen yet in a "Nouveautés" dialog, and the full history from "À propos".

## Checks

- `python -m pytest tests`: the whole suite, node tests (`tests/*.mjs`) included through `tests/test_search_node.py`. The README lists what each test file covers.
- `.githooks/pre-push` (activate with `git config core.hooksPath .githooks`): refuses any push but `main` to `main` (`.githooks/refuse_branch.sh`: the branch `old` holds data from the guides in its history), then runs `scripts/check_js.py` and pytest.

## Files

| File | Role |
|---|---|
| `parser/build_data.py` | Command line (`build` and the other commands), `__version__` |
| `parser/guides.py` | Psycom guides of Île-de-France (`GUIDES`: URL, archive, SHA-256), the CPOA, merged communes |
| `parser/source_files.py` | Download and SHA-256 check of the source files, `check-sources` status of each |
| `parser/official_communes.py` | Official communes from geo.api.gouv.fr, local copy `data/geo-api-communes.json` |
| `parser/guide_entries.py` | Sector, structure and unit entries of the guides, their commune index (`CommuneTable`), `read_guides` |
| `parser/sector_assembly.py` | CMPs of the sectors from regional documents and transcribed CMPs (`first`, `replace`, `append`, `keep_finess`), FINESS fallback; warns about transcribed CMPs reaching no sector of their source (`unreached_cmps`, e.g. an `f2rsm-cmp` row of an Aisne or Oise sector without a `replace` page) |
| `parser/output_files.py` | Split of the built data into `web/data.jsonl` and `web/france.jsonl` |
| `parser/site_files.py` | Generated files (`site-config.js`, `changelog.json`, Markdown pages), CSP, handler of `serve` |
| `parser/pdf_layout.py` | Words and lines of a PDF page (PyMuPDF) |
| `parser/pdf_fonts.py` | Repair of fonts whose ToUnicode table is incomplete (guide 93) |
| `parser/index_parser.py` | Street index (Paris, Saint-Denis, Montreuil) and commune index |
| `parser/sector_parser.py` | Sector blocks of the guide pages (structures and their details) |
| `parser/guide_lines.py` | Text lines of a guide page with their font style, page furniture |
| `parser/sector_headings.py` | Sector codes and the sector headings that start and end each block |
| `parser/contact_details.py` | Phone and fax numbers, addresses, floors and emails of the guide lines |
| `parser/unit_parser.py` | Inter-sector and non-sectorised structures, emergencies |
| `parser/ghu_parser.py` | Names of the Paris structures from the GHU Paris guide |
| `parser/hdf_parser.py` | Hauts-de-France: sector of each commune of the Oise and Aisne (ARS decree) and CMPs of each sector of the five departments (F2RSM Psy directory) |
| `parser/regnier_parser.py` | Ille-et-Vilaine: CMPs of the CH Guillaume Régnier sectors |
| `parser/marchant_parser.py` | Haute-Garonne: CMPs of the Toulouse adult sectors (CH Gérard Marchant leaflet), with the districts of each |
| `parser/pdf_sources.py` | Loader of `data/sources/*.json`: the regional PDFs and web pages downloaded (URL, SHA-256, archive), one file per department (`multi.json` for several), a key in a single file; meaning of the fields in its docstring |
| `parser/ban.py` | Streets missing from the street indexes: position of the house numbers from the Base Adresse Nationale (`data/ban-voies.csv`), nearest indexed streets |
| `parser/ghu_map.py` | Paris arrondissements whose adult sectors follow GHU Paris map rather than Psycom 2021 street index (`APPLIED`, maintainer decision; 17e): sector polygons (`data/ghu-secteurs.csv`, written by `ghu-map` from pinned GeoJSON sources) applied to BAN house numbers, index rows split per sector (rows without BAN number in range keep guide's), 8th element `{"g", "n", "q"}` cites map, guide's sector and qualifier of split row; `ghu-compare <insee> --dir DIR` prints disagreement table of any other arrondissement |
| `parser/ban_streets.py` | Every IdF street name of the BAN with its communes (`data/ban-voies-idf.csv`, written by `fetch-ban`) into `web/streets-idf.jsonl` |
| `parser/geocode.py` | GPS position (`ll`) of the structures: BAN geocoder answers kept in `data/geocoded-addresses.csv` (`fetch-geocode`), accepted only in the right department, commune and street; per-structure queries in `data/geocode-overrides.csv` |
| `parser/anap_parser.py` | Rest of France: sectors of each commune from the ANAP map (`data/anap-zones.csv`, `data/anap-insee-moves.csv`, `data/anap-insee-restored.csv`) |
| `parser/dom_tables.py` | Overseas departments, absent from the ANAP map, one `DomTable` each: La Réunion (974) from the EPSMR 2025 activity report for its Nord, Est and Ouest sectors and the ARS regional health plan 2012-2016 (target column) for the CHU Sud ones (`cited` gives the document of each sector not from `key`), Guadeloupe (971) from the 2026 CRC report on its EPSM; sector codes `99G..`/`96G..` mapped to their department by `departments.sector_dept` |
| `parser/fetch_anap.py` | Extraction of the ANAP map into `data/` (run by hand) |
| `parser/structure_names.py` | The kinds of structure read from their names (`STRUCTURE_KINDS`: CMP, full-time unit, day hospital, CATTP, emergency, mobile team..., in order of precedence; `is_cmp_name`, `is_hospital_unit`), written by `tag_kinds` into each structure (`"kd"`) and their French labels into the meta record (`"stkinds"`), so the web app, which shows the CMP and full-time units first on a sector card and sums up the folded ones by kind, has no copy of the rules |
| `parser/acronyms.py` | Uniform acronyms in the structure names, « CMP (centre médico-psychologique) Javel » for « Centre Médico-Psychologique Javel », « CMP Javel » or « Centre médico-psychologique (CMP) Javel »: the acronym, then its lower-case expansion once per name (`expand_acronyms`, idempotent), from the glossary `data/acronyms.csv`. `expand_names` runs once at the end of the build, after every lookup keyed by printed name (structure notes, geocoding overrides, websites) and before `tag_kinds`; the transcribed CSVs keep the printed names. The glossary goes into the meta record (`"acronyms"`), which `structure-search.js` reads to find a structure by acronym or meaning |
| `parser/finess_parser.py` | CMPs of the ANAP sectors without one, deduced from FINESS (`data/finess-cmp.csv`): sector from the name and commune of each CMP |
| `parser/fetch_finess.py` | Extraction of the FINESS CMPs and CATTPs into `data/` (run by hand) |
| `parser/fetch_tours_streets.py` | Extraction of the CMP of each street of the CHRU de Tours tool into `data/` (run by hand) |
| `parser/fetch_lemans_streets.py` | Extraction of the adult and child CMPs of each street of the EPSM de la Sarthe tool (Le Mans) into `data/` (run by hand) |
| `parser/fetch_orleans_streets.py` | Extraction of the adult and child CMPs of each street of the EPSM du Loiret tool (Orléans) into `data/` (run by hand) |
| `parser/fetch_lille_streets.py` | Extraction of the adult and child CMPs of each street of the GHT Psychiatrie NPDC tool (Lille, Roubaix), and with `--towns` of each other town (cross-check of the ANAP sectors in tests/test_france.py), into `data/` (run by hand) |
| `parser/fetch_tarbes_streets.py` | Extraction of the adult pole of each street of the Hôpitaux de Lannemezan search (Tarbes) into `data/` (run by hand) |
| `parser/fetch_rouffach_streets.py` | Extraction of the adult service of each street of the CH de Rouffach search pages (Mulhouse, Strasbourg, Colmar) into `data/` (run by hand) |
| `parser/fetch_nancy_streets.py` | Extraction of the adult CMP of each street of the Centre Psychothérapique de Nancy tool into `data/` (run by hand) |
| `parser/fetch_reims_streets.py` | Extraction of the canton and adult sector of each street of the EPSM de la Marne list (Reims, 2013 PDF from the Wayback Machine) into `data/` (run by hand) |
| `parser/fetch_dijon_streets.py` | Extraction of the adult and child CMPs of each street of Dijon from the CMP pages of the PTSM 21 site into `data/` (run by hand) |
| `parser/fetch_<name>_communes.py` | One script per commune search tool of `commune_documents.COMMUNE_TOOLS`: asks the hospital's tool the adult and child CMPs of each commune and writes them into `data/communes-<name>.csv` (run by hand), cross-checked with the ANAP map by `commune_checks.py`. `fetch_ars_communes.py` instead downloads an ARS layer (AtlaSanté, ArcGIS, Santégraphie) giving the sector code of each commune or IRIS, or sector polygons where a commune takes the zone holding 90 % of its area (geo.api.gouv.fr contours, shapely and pyproj) ("coded" tools) |
| `parser/fetch_rouen_streets.py` | Extraction of the child and adult sectors of each street of the CH du Rouvray list (Rouen, 2019 PDF) into `data/` (run by hand) |
| `parser/fetch_toulouse_streets.py` | Extraction of the adult and child CMP of each street segment of the CH Gérard Marchant tool (Toulouse) into `data/` (run by hand) |
| `parser/departments.py` | Names of the metropolitan departments |
| `parser/identity.py` | Copies of one structure printed several times (the CPOA in every guide), shown once |
| `parser/communes.py` | Matching with the official communes (`data/geo-api-communes.json`), house number ranges |
| `parser/issues.py` | Inconsistencies between sources, shown with the results |
| `parser/commune_documents.py` | Readers of the official documents giving the sector of each commune, as `doc` INSEE -> age -> [(sector, page)]: HdF arrêté (`arrete_doc`), hand-transcribed lists of `data/commune-checks.csv` (`read_check_rows`, `transcribed_docs`; `34G01+34G02` codes for a hospital's communes, `HOSPITAL_SEP`), commune search tools of hospitals in `COMMUNE_TOOLS` (`tool_doc`), such as the GCS Psychiatrie Publique 33 for the Gironde, loaded from `data/commune-tools/*.json`, one file per department, `multi.json` for several, with the tables several tools share in `data/commune-tool-tables.json` (fields and syntax in `read_commune_tools`); `write_tool_table` for the fetch scripts |
| `parser/commune_checks.py` | Cross-check of the ANAP communes against those documents (`cross_check`): `chk` confirmations (a 4th element `"h"` when a `34G01+34G02` row only gives the hospital, never counted as a sector confirmation), `mismatch` issues; sectors of communes absent from the map (`fill_absent`), issues of the child sectors of `anap_parser.RENUMBERED` (`renumber_issues`) |
| `parser/commune_follow.py` | A single-part commune takes the sector two or more documents, or one flagged `"decisive"` (a recent sectorisation, `decisive_keys`) published in a later year than the reference (`reference_year`: `anap_parser.ANAP_SECTORS_YEAR` for the map, the edition of the guide), agree on against its reference (the ANAP map, or the Psycom guide in Île-de-France) when none dissents and it has a CMP (`follow_documents`, `follow`, run before `cross_check`), with a `mismatch` issue saying so (`follow_issues`) |
| `parser/coverage.py` | Reliability tier of each department (`ok`, `fragile`, `unchecked`, `absent`) |
| `parser/datafile.py` | Reading, writing and merging `web/data.jsonl` and `web/france.jsonl` |
| `parser/llm_pages.py` | Markdown pages for AI assistants (`llms.txt`, `md/`) |
| `parser/changelog.py` | Parser of the release notes (`docs/changelog/`) |
| `parser/paths.py` | File locations, defined once |
| `parser/street_tables/` | City street tables (CMP by street or house-number range) of `france.jsonl`, replacing the ANAP sectors of their commune: a module per city, shared helpers in `common.py`, `STREET_SOURCES` and `add_street_table` in `sources.py` |
| `parser/downloads.py` | Browser user agent and GET helper of the build and the fetch scripts |
| `web/search.js` | Search engine and autocompletion (pure functions) |
| `web/streets.js` | Street-name matching of the search engine: normalization, typo-tolerant scoring, house-number ranges |
| `web/idf-streets.js` | IdF street list of the search (`streets-idf.jsonl`): communes of a street typed without its commune, street completions of the main field |
| `web/structure-search.js` | Search of sectors by code and structures by name or acronym (glossary from the `"acronyms"` meta record); in a query, sector words ("g14" = every code ending in G14, "75g14" = that sector) and kind words (`kindWords` of `kind-filter.js`) act as filters: « cmp g14 » lists the CMP of the G14 sectors |
| `web/common.js` | Data loading, shared rendering, zone filter |
| `web/page.js` | Start-up of every page (umami tag, service worker, update check), Web Storage access, error banners, log formatting |
| `web/changelog.js` | Release notes helpers ("Nouveautés") |
| `web/searchbox.js` | Search box helpers: typing debounce, recent searches, keyboard navigation (pure functions) |
| `web/app.js`, `web/index.html` | Search page, phone first |
| `web/results.js` | HTML of the search results: commune, street and sector cards, structures found by name |
| `web/kind-filter.js` | Structure-type filter of « Réglages avancés » (kinds of `meta.stkinds`, plus the uncategorised ones), its storage and the summary above the results; kind words of a query (labels of `meta.stkinds` plus the `KIND_ALIASES` table) and `queryKindFilter`, by which they override the saved filter (pure functions) |
| `web/selection.js` | Print selection of the search page and its bottom bar |
| `web/autocomplete.js` | Accessible autocomplete list of the main and advanced search fields |
| `web/status.js`, `web/status/index.html` | "État des sources" page (`/status/`): gauges of the totals, reliability of each department (best tier first), all inconsistencies, communes missing from the sources. Not cached offline |
| `web/print.js`, `web/print.html` | Printable sheet |
| `web/theme.js`, `web/style.css` | Purple day / night theme |
| `web/logger.js`, `web/error-banner.js`, `web/debug.js` | Console ring buffer, error banners, `?debug=1` (see the table above) |
| `web/sw.js`, `web/manifest.webmanifest` | Installable and offline app |
| `web/icons/` | Icon: `icon.svg` is the source, the PNGs come from `rsvg-convert -w 192 -h 192 icon.svg -o icon-192.png` (same for 512, and 180 for `apple-touch-icon.png`) |
| `web/vendor/` | Third-party files served same-origin: eruda (debug console) and the Atkinson Hyperlegible Next font, each with its license |
| `data/*.csv`, `data/geo-api-communes.json` | Versioned extracts of the ANAP map, the BAN and the official communes, checked by SHA-256 (except `geocoded-addresses.csv`, which grows with each new source) |
| `data/acronyms.csv` | Glossary of the acronyms written in the uniform form (`acronyms.py`): acronym, lower-case expansion, other printed spellings (`|`-separated), whether the spelled form alone becomes the acronym (`no` when it also spells another, e.g. HJ beside HDJ), and for an acronym of one establishment the official page that spells it out. Ambiguous acronyms (CAP, CMPI, MAS...) are left out |
| `data/geocode-overrides.csv` | Hand-written geocoder query (with its official evidence URL and a note) replacing the printed address of the few structures, keyed by sector, name and printed address, the BAN cannot place from it; the data keeps the printed address, the build refuses a row naming no structure |
| `data/finess-notes.csv` | Hand-written note (with its official evidence URL) on a FINESS unit an official page places in another sector or age, or gives another address or phone (the most recent official source wins, the older value is the note), keyed by FINESS number and the sector code where FINESS shows it: the unit stays displayed with the note (`finess_parser.read_notes`), the build refuses a row whose unit is not shown |
| `data/structure-notes.csv` | Same for a structure of a Psycom guide or of the F2RSM annuaire, which has no row of its own: keyed by sector code, printed name (before `acronyms.expand_names`) and, when the sector has several structures of that name (02I03: three « CMP infanto-juvénile » of the F2RSM annuaire), displayed address, the note gives the other address or phone of an older or same-dated official page, whose source entry url is the evidence_url (`sector_assembly.read_structure_notes`). A row with phones comes from a newer page giving only phones: they replace those of the structure and of its copies in other sectors and units (same identity `k`, so applied after `identity.assign_identities`), which then cite the page, and the note must quote every replaced phone. Phones reported to the maintainer by someone working there, with no public page, have the evidence_url `signalement` (`finess_parser.REPORTED`): the structure keeps citing its source and the note says who reported them and when (75G14 closed unit). The build refuses a row naming no single structure or not quoting a replaced phone |
| `docs/changelog/` | Release notes, one `fr.md` per version |
| `docker/` | `docker-compose.yml`, `Dockerfile`, `Caddyfile` (security headers, rules for AI agents, Markdown 404): the container that serves the published site |
| `docs/screenshot.webp` | README screenshot |
| `tests/` | pytest and node tests (table in the README) |
| `scripts/check_js.py` | Unbound names in `web/*.js` (copied from catatogif) |
| `.githooks/` | Versioned `pre-push` hook and its branch guard |
| `.github/dependabot.yml` | Weekly updates of `requirements.txt` |
| `env.example` | Environment variables (umami, downloads) |
| `requirements.txt` | Python dependencies |

## Logic duplicated in Python and JavaScript

Some logic exists in Python (build) and in JavaScript (browser) and must stay identical:

- name normalisation: `normalize_name` (`parser/communes.py`) and `norm` (`web/streets.js`). A node test compares `norm` to the Python doctests;
- reading `data.jsonl`: `read_data` (`parser/datafile.py`) and `parseDataJsonl` (`web/common.js`). The Python and node tests load the data through these two functions;
- merging with `france.jsonl`: `merge_data` (`parser/datafile.py`) and `mergeData` (`web/common.js`);
- the link to a source: `source_link` (`parser/llm_pages.py`) and `sourceLink` (`web/common.js`), page of a PDF or ANAP map link template;
- the inconsistencies of a commune or sector and their rendering: `place_issues` (`parser/datafile.py`) and `placeIssues` (`web/common.js`), `issues_md` (`parser/llm_pages.py`) and `issuesHtml` (`web/common.js`);
- the displayed names, reused by the Markdown pages so an assistant reads the same words as the app: structure category names (`UNIT_LABELS` in `parser/llm_pages.py` and `web/common.js`) and source names (`source_name` and `sourceName`);
- the geocoder origin: `GEOCODER_ORIGIN` (`parser/site_files.py`, for the CSP) and `GEOCODER` (`web/app.js`), checked by a test.
