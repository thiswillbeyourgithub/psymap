# 0.348.0 (2026-12-23)

## Nouveautés
- Géocodage : l'envoi par lot commence par une marque d'ordre des octets, sans quoi le service lisait un petit lot en Latin-1 (« Fécamp » devenait « FÃ©camp » et l'adresse tombait dans une autre commune).
