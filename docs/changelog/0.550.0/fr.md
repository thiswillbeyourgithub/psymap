# 0.550.0 (2026-12-27)

## Données

- Le script de construction `parser/build_data.py` ne garde que la ligne de commande et l'assemblage général : les guides Psycom (`guides.py`), le téléchargement et la vérification des sources (`source_files.py`), les communes officielles (`official_communes.py`), les fiches des guides (`guide_entries.py`), l'assemblage des CMP de chaque secteur (`sector_assembly.py`), la répartition entre `data.jsonl` et `france.jsonl` (`output_files.py`) et les fichiers générés du site (`site_files.py`) ont chacun leur module. La lecture des pages secteur des guides (`parser/sector_parser.py`) est découpée de même : lignes et styles de la page (`guide_lines.py`), codes et titres de secteur (`sector_headings.py`), téléphones, adresses et courriels (`contact_details.py`). Aucun changement dans les données affichées.
