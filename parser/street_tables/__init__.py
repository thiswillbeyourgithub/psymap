"""
Street tables of the cities outside the Psycom guides whose sector depends
on the street, from the search tools of their hospitals.

Each table is a versioned CSV written by its fetch script, read by the build
into street rows of web/france.jsonl, the same rows as the street indexes of
data.jsonl (Paris, Saint-Denis, Montreuil). Its commune then has a street
index and no commune parts: the app asks for the street.

Tours (CHRU, parser/fetch_tours_streets.py): data/streets-tours.csv,
``id,voie,cmp``, the street option of the tool's form and the adult CMP of
its result, e.g.::

    9600,BELLE-ISLE (rue de),Centre Médico Psychologique (CMP) - Psychiatrie D

Toulouse (CH Gérard Marchant, parser/fetch_toulouse_streets.py):
data/streets-toulouse.csv, ``public,voie,de,a,cmp``, a segment (house
numbers "de" to "a", both sides) and the id of its CMP, adult and child
segments cut differently (toulouse_rows matches them)::

    adulte,ALL DE  BRIENNE,1,43,45
    enfant,RUE DE ZURICH ZURICH,1,9,39

Mulhouse, Strasbourg and Colmar (street search pages of the CH de
Rouffach, parser/fetch_rouffach_streets.py): data/streets-mulhouse.csv,
data/streets-strasbourg.csv and data/streets-colmar.csv, ``voie,service``,
the street of the search field (house numbers after "N°" or "numéros" when
cut) and the page of its adult service::

    RUE DE THANN - N° impairs 1 à 17,CH-MULHOUSE-7
    BD DU PRESIDENT WILSON (numéros impairs 1 à 3 et numéros pairs 2 à 26 ),EPSAN-BRUMATH-8

Rouen (CH du Rouvray, parser/fetch_rouen_streets.py): data/streets-rouen.csv,
``page,voie,enfant,adulte``, a street of the 2019 PDF list with its child
sector and adult sector number::

    2,Beauvoisine (rue) 1 à 67 et 2 à 68,I03,5

Grenoble (CH Alpes-Isère, parser/fetch_grenoble_streets.py):
data/streets-grenoble.csv, ``page,voie,cmp``, a street of the 2025 PDF list
with its adult CMP::

    3,Rue du 8 Mai 1945,CMP Lanteri-Laura

The tools give the CMP, not the sector: "cmps" of STREET_SOURCES maps each
CMP to the sector its own page names (sources "chu-tours-cmp-cpu", ...,
"sante-fr-cmp-adulte-toulouse-31g01", ...). A table without a child CMP
takes the child sector the ANAP map pairs with the adult one in the commune.

The package holds a module per city (tours, toulouse, rouffach for
Mulhouse, Strasbourg and Colmar, ...), the helpers they share in common and
STREET_SOURCES with add_street_table in sources.
"""

from .common import form_build_id, line_triples, options, read_table, select_options, write_table  # noqa: F401
from .dijon import dijon_split  # noqa: F401
from .sources import STREET_SOURCES, add_street_table  # noqa: F401
