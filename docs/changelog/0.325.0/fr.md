# 0.325.0 (2026-12-23)

## Nouveautés
- Nouvelle commande `python parser/build_data.py archive` : capture sur la Wayback Machine les pages web en attente (`archive_pending`), télécharge la capture et l'épingle dans parser/pdf_sources.py (URL Wayback et SHA-256) ; l'état de chaque page (ajout, dernier essai, nombre d'essais) est suivi dans pending-archive.local.md pour qu'aucune ne reste oubliée. `--watch CLÉ URL` suit aussi une page hors table.
