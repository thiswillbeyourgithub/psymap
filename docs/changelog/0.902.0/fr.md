# 0.902.0 (2026-12-29)

## Améliorations

- Une unité FINESS qu'une page officielle place dans un autre secteur (une unité adultes rangée sous un code enfants, ou l'inverse) peut désormais porter une note visible qui le dit, sans être retirée : les notes sont dans `data/finess-notes.csv`, par numéro FINESS et code de secteur, avec l'adresse de la page officielle, et la construction refuse une note dont l'unité n'est plus affichée.
