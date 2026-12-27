# 0.569.0 (2026-12-27)

## Améliorations

- Le module de vérification des communes par les documents officiels (`parser/commune_checks.py`) est découpé en trois fichiers : `parser/commune_documents.py` lit les documents, `parser/commune_checks.py` les compare à la carte et `parser/commune_follow.py` fait suivre aux communes le secteur sur lequel au moins deux documents s'accordent. Aucun changement sur les données.
