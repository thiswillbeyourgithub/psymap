# 0.21.0 (2026-12-14)

## Nouveautés
- Une fenêtre « Nouveautés » présente les changements après chaque mise à jour. L'historique complet des versions est dans « À propos ».
- Un onglet resté ouvert sur une ancienne version propose de se recharger quand une nouvelle version est en ligne.
- « À propos » donne le lien vers le code source et un lien « Signaler un problème ».
- Le bouton « Copier les journaux » (dans « À propos ») copie la version, le navigateur et les messages techniques de la page, sans l'adresse cherchée, à joindre à un signalement. Avec ?debug=1 à la fin de l'adresse de la page, une console de débogage s'affiche.

## Améliorations
- Les erreurs (données impossibles à charger, service d'adresses injoignable...) s'affichent dans un bandeau rouge au lieu de passer inaperçues.
- Les thèmes clair et sombre utilisent le même violet, lisible sur les deux fonds, et l'icône de l'application aussi.
- Le défilement doux et les animations sont désactivés quand le système demande de réduire les animations.
- Chaque page déclare une politique de sécurité du contenu : seuls les scripts de psymap (et de la mesure d'audience) s'exécutent.

## Corrections
- Le message d'erreur de chargement de la page « état des sources » affichait des balises HTML en clair.
