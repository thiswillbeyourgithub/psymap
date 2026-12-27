# 0.548.0 (2026-12-27)

## Données

- Les recherches par commune des hôpitaux (`COMMUNE_TOOLS`) quittent `parser/commune_checks.py` pour des fichiers JSON par département, `data/commune-tools/<département>.json` (`multi.json` pour celles de plusieurs départements), au format de `data/sources/` : les commentaires deviennent un champ `note`, les tables partagées (renommages d'Occitanie, CMP disparus d'Auvergne-Rhône-Alpes) sont dans `data/commune-tool-tables.json`. Aucun changement sur la carte : seul l'ordre des confirmations `chk` des communes suit désormais le nom de la recherche.
