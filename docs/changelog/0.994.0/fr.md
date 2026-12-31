# 0.994.0 (2026-12-31)

## Corrections

- La commande `fetch-geocode` retrouve de nouveau les adresses corrigées à la main (data/geocode-overrides.csv). Depuis l'écriture uniforme des acronymes (0.992.0), elle comparait les noms imprimés des corrections (« CMP Javel ») aux noms développés des données construites (« CMP (centre médico-psychologique) Javel ») et réécrivait data/geocoded-addresses.csv sans ces corrections. La construction elle-même n'était pas touchée.
