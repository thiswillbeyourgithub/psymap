"""
The GPS positions of the structures (data/geocoded-addresses.csv,
geocode.py): the acceptance rules on real geocoder mistakes, the round trip
of the extract, and the "ll" keys of the built data.
"""

import doctest
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "parser"))

import geocode  # noqa: E402
from acronyms import expand_keys  # noqa: E402
from geocode import Position, accept, add_positions, geocoded_addresses, query_text, read_overrides, read_positions, read_towns, unmatched_overrides, write_positions  # noqa: E402

MOZART = Position(
    d="94", a="1, allée Mozart, 94470 Boissy Saint Léger", lat=48.75435, lon=2.50444, score=0.96,
    type="housenumber", street="Allee Mozart", postcode="94470", city="Boissy-Saint-Léger", oldcity="",
    citycode="94004",
)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"type": "municipality"}, "only the centre of the commune"),
        ({"score": 0.3}, "score too low"),
        ({"score": 0.4, "a": "1, Mozart, 94470 Boissy Saint Léger"}, "score too low for a street not printed as is"),
        ({"lat": None, "lon": None}, "nothing found"),
        # Answers the geocoder gave for addresses of the data file.
        ({"a": "146, rue Charles de Gaulle", "d": "53", "postcode": "91440", "citycode": "91122",
          "city": "Bures-sur-Yvette", "street": "Rue Charles de Gaulle"}, "other department"),
        ({"a": "1049, route de Montélimar, 26200 DIEULEFIT", "d": "26", "postcode": "26200",
          "city": "Montélimar", "street": "Route de Dieulefit"}, "other commune"),
        ({"a": "3, rue Henri Dunant, 91700 Fleury-Mérogis", "d": "91", "postcode": "91700",
          "city": "Fleury-Mérogis", "street": "Rue Hannah Arendt"}, "other street"),
        ({"a": "64 rue verte, à Calais", "d": "62", "postcode": "62136", "city": "La Couture",
          "street": "La Verte Rue", "score": 0.55, "type": "street"}, "other commune, no postcode"),
        ({"a": "Place de l'Ancienne Gare Routière, 85210 Sainte-Hermine", "d": "85", "postcode": "85210",
          "city": "Saint-Jean-d'Hermine", "oldcity": "St Jean de Beugné", "citycode": "85223",
          "street": "Rue de l'ancienne école", "score": 0.5, "type": "street"}, "other street, same 'ancienne'"),
        ({"a": "1, rue Sainte-Anne, 30000 Nîmes", "d": "30", "postcode": "30000", "city": "Nîmes",
          "citycode": "30189", "street": "Rue Jeanne d'Arc", "score": 0.59}, "other street, 'Anne' in 'Jeanne'"),
        # The street of a bracket naming an entrance, printed word for word.
        ({"a": "Service Lebovici - CH Lens - 99, route de la Bassée (Entrée rue Auguste Lefebvre), 62307 Lens cedex",
          "d": "62", "postcode": "62300", "city": "Lens", "citycode": "62498", "street": "Rue Auguste Lefebvre",
          "score": 0.48, "type": "street"}, "street of the entrance"),
        ({"a": "4 impasse du chemin de Fer, (par la rue Maurice Thorez), 92000 NANTERRE", "d": "92",
          "postcode": "92000", "city": "Nanterre", "citycode": "92050", "street": "Rue Maurice Thorez",
          "score": 0.53, "type": "street"}, "street of the access"),
        # The town printed before a bracketed postcode.
        ({"a": "Avenue du Président Kennedy, Le Grand Quevilly (76120)", "d": "76", "postcode": "76140",
          "city": "Le Petit-Quevilly", "citycode": "76498", "street": "Rue du President Kennedy",
          "score": 0.63, "type": "street"}, "other commune, bracketed postcode"),
        ({"a": "Locminé (56500), zone artisanale de Kerjean", "d": "56", "postcode": "56500",
          "city": "Évellys", "citycode": "56144", "street": "Zone artisanale de Kerivan",
          "score": 0.61, "type": "street"}, "other commune, town before its postcode"),
        ({"a": "Place Micheli - Centre ville 20240 Ghisonaccia", "d": "2B", "postcode": "20240",
          "city": "Ghisonaccia", "citycode": "2B123", "street": "Résidence San Michele", "score": 0.54,
          "type": "street"}, "housing estate for a square"),
    ],
)
def test_accept_refuses(change: dict, why: str) -> None:
    assert accept(MOZART)
    assert not accept(replace(MOZART, **change)), why


@pytest.mark.parametrize(
    "change",
    [
        # Cedex postcode, former commune, typo in the street, postcode alone.
        {"a": "Hôpital Albert Chenevier, 40, rue de Mesly, 94010 Créteil Cedex", "postcode": "94000",
         "city": "Créteil", "street": "Rue de Mesly"},
        {"a": "80, rue des Maçons, Equeurdreville-Hainneville, 50110 Cherbourg-en-Cotentin", "d": "50",
         "postcode": "50110", "city": "Cherbourg-en-Cotentin", "oldcity": "Équeurdreville-Hainneville",
         "street": "Rue des Maçons (Équeurdreville-Hainneville)"},
        {"a": "1B, avenue Flemming, 64400 OLORON", "d": "64", "postcode": "64400",
         "city": "Oloron-Sainte-Marie", "street": "Avenue Alexander Fleming", "type": "street"},
        {"a": "7, Rue Nicolas Colbert, 58210", "d": "58", "postcode": "58210", "city": "Varzy",
         "street": "Rue Nicolas Colbert"},
        {"a": "Mairie - 11 place de la Mairie 16310 MONTEMBOEUF", "d": "16", "postcode": "16310",
         "city": "Montembœuf", "street": "Place de la Mairie"},
        # No postcode, "au Havre" for Le Havre, house number below 0.8.
        {"a": "26 rue Jean Charcot au Havre", "d": "76", "score": 0.79, "postcode": "76600",
         "city": "Le Havre", "street": "Rue Jean Charcot", "citycode": "76351"},
        # Low score, but the street and the commune are printed word for word.
        {"a": "Centre de soins Parc Gentilly, Rue de la Coquille, 84700 Sorgues", "d": "84", "score": 0.41,
         "postcode": "84700", "city": "Sorgues", "street": "Rue de la Coquille", "citycode": "84129"},
        # The town after the postcode, and before a bracketed one.
        {"a": "18, rue, de la Préfecture, 88000, Epinal", "d": "88", "postcode": "88000", "city": "Épinal",
         "street": "Rue de la Préfecture", "citycode": "88160"},
        {"a": "Questembert (56230), Espace de santé Ségalen, 3 rue du Pont à Tan", "d": "56", "score": 0.54,
         "postcode": "56230", "city": "Questembert", "street": "Rue du Pont à Tan", "citycode": "56184"},
    ],
)
def test_accept_keeps(change: dict) -> None:
    assert accept(replace(MOZART, **change))


@pytest.mark.parametrize(
    ("address", "query"),
    [
        # A bracket naming the entrance: the geocoder answered its street.
        ("Service Lebovici - CH Lens - 99, route de la Bassée (Entrée rue Auguste Lefebvre), 62307 Lens cedex",
         "99, route de la Bassée, 62307 Lens"),
        # A street with no number, before the postcode.
        ("Mairie d'Eauze - Place de la République -BP 20 - 32800 EAUZE", "Place de la République, 32800 EAUZE"),
        ("avenue Jean Nicoli - Dispensaire 20250 Corte", "avenue Jean Nicoli, Dispensaire 20250 Corte"),
        ("Avenue du Président Kennedy, Le Grand Quevilly (76120)",
         "Avenue du Président Kennedy, Le Grand Quevilly (76120)"),
        ("Rue de l'Eden, Le Manuesca, 3e étage, MANOSQUE, 04100", "Rue de l'Eden, Le Manuesca, 04100 MANOSQUE"),
        ("Immeuble Futura rue Degenestais - 76170 Lillebonne", "rue Degenestais, 76170 Lillebonne"),
        # The name before the street goes.
        ("Château Prost, Place du Château, 21130 Auxonne", "Place du Château, 21130 Auxonne"),
        # The town first, its postcode in brackets: the geocoder went to Illzach.
        ("Muzillac (56190), 32 rue du Hinly, centre Les Bruyères", "32 rue du Hinly, centre Les Bruyères, 56190 Muzillac"),
        # A postcode in two pieces: the geocoder answered the rue de Gonde.
        ("4 Rue de Provence – 25 110 Baume-Les-Dames", "4 Rue de Provence, 25110 Baume-Les-Dames"),
    ],
)
def test_query_text(address: str, query: str) -> None:
    """Addresses of the data file whose query lost or blurred the street."""
    assert query_text(address) == query


def test_doctests() -> None:
    assert doctest.testmod(geocode).failed == 0


def test_extract_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "geocoded.csv"
    refused = replace(MOZART, a="Viriat", d="01", lat=None, lon=None, type="municipality")
    write_positions([MOZART, refused], path)
    assert read_positions(path) == {("01", "Viriat"): refused, ("94", MOZART.a): MOZART}


def test_add_positions() -> None:
    data = {
        "sectors": {"94G08": {"d": "94", "st": [{"n": "CMP", "a": MOZART.a}, {"n": "CATTP", "a": "x"}, {"n": "y", "a": ""}]}},
        "units": [{"d": "94", "st": [{"n": "HDJ", "a": MOZART.a}]}],
    }
    positions = {("94", MOZART.a): MOZART}
    assert add_positions(data, positions, {}) == {"placed": 2, "refused": 0, "missing": 1}
    assert data["sectors"]["94G08"]["st"][0]["ll"] == [48.75435, 2.50444]
    assert "ll" not in data["sectors"]["94G08"]["st"][1]


def test_add_positions_names_the_town_of_a_bare_street() -> None:
    """An address without town is looked up with the commune of the CMP's
    name, the key the extract keeps for it."""
    sore = replace(MOZART, d="40", a="mairie 339 rue Broustra, Sore", city="Sore", postcode="40430",
                   street="Rue Broustra", citycode="40304")
    data = {"sectors": {"40G01": {"d": "40", "st": [{"n": "CMP de Sore", "a": "mairie 339 rue Broustra"}]}}, "units": []}
    assert add_positions(data, {("40", sore.a): sore}, {"40": ["Sore", "Pissos"]})["placed"] == 1


BAYEUX = "CMP adultes du CH de Bayeux"
BAYEUX_PRINTED = Position(
    d="14", a="13 route de vaux, 14400 Bayeux", lat=49.29881, lon=-0.70307, score=0.78, type="housenumber",
    street="Route de Bayeux", postcode="14400", city="Vaux-sur-Aure", oldcity="", citycode="14732",
)
BAYEUX_QUERY = replace(
    BAYEUX_PRINTED, a="13 Route de Vaux-sur-Aure, 14400 Bayeux", lat=49.28685, lon=-0.70399, score=0.96,
    street="Route de Vaux-sur-Aure", city="Bayeux", citycode="14047",
)


def test_add_positions_reads_the_override_query() -> None:
    """The geocoder sends the printed "route de vaux" to Vaux-sur-Aure,
    refused; the override query places the CMP in Bayeux and the data
    keeps the printed address."""
    positions = {("14", p.a): p for p in (BAYEUX_PRINTED, BAYEUX_QUERY)}

    def run(overrides: dict | None) -> dict:
        data = {"sectors": {"14G05": {"d": "14", "st": [{"n": BAYEUX, "a": BAYEUX_PRINTED.a}]}}, "units": []}
        assert add_positions(data, positions, {}, overrides)["placed"] == (overrides is not None)
        return data["sectors"]["14G05"]["st"][0]

    assert "ll" not in run(None)
    s = run({("14G05", BAYEUX, BAYEUX_PRINTED.a): BAYEUX_QUERY.a})
    assert s == {"n": BAYEUX, "a": BAYEUX_PRINTED.a, "ll": [49.28685, -0.70399]}


@pytest.mark.parametrize(
    "rows",
    [
        [f"14G05,{BAYEUX},x,a,https://x,", f"14G05,{BAYEUX},x,b,https://x,"],
        [f"14G05,{BAYEUX},x, ,https://x,"],
        [f"14G05,{BAYEUX},x,a,www.x.fr,"],
    ],
)
def test_read_overrides_refuses(tmp_path: Path, rows: list[str]) -> None:
    path = tmp_path / "overrides.csv"
    path.write_text("\n".join(["code,name,address,query,evidence_url,note", *rows]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_overrides(path)


def test_read_overrides_of_the_repo_name_existing_structures(data: dict, france: dict) -> None:
    """A renamed or moved structure would lose its override silently: the
    build refuses. The build matches the printed names, the built data has
    uniform acronyms (acronyms.expand_names)."""
    overrides = read_overrides()
    assert ("14G05", BAYEUX, "Route de Vaux-sur-Aure, 14400 Bayeux") in overrides
    sectors = {"sectors": {**data["sectors"], **france["sectors"]}, "units": []}
    assert unmatched_overrides(sectors, expand_keys(overrides)) == []
    moved = {("14G05", BAYEUX, "x"): BAYEUX_QUERY.a}
    assert unmatched_overrides(sectors, moved) == [f"14G05 {BAYEUX!r} 'x'"]


def test_override_leaves_the_namesakes_alone() -> None:
    """59I08 prints three "CMP infanto-juvénile": the override of the one of
    Aniche must not move the ones of Douai and Orchies."""
    name, aniche, douai = "CMP infanto-juvénile", "Site CH Dechy Route de Cambrai, 59580 Aniche", "201, rue d'Arras, 59500 Douai"
    data = {"sectors": {"59I08": {"d": "59", "st": [{"n": name, "a": aniche}, {"n": name, "a": douai}]}}, "units": []}
    keys = [key for key, _ in geocoded_addresses(data, {}, {("59I08", name, aniche): "Route de Cambrai 59187 Dechy"})]
    assert keys == [("59", "Route de Cambrai 59187 Dechy"), ("59", douai)]


def test_extract_covers_the_data(data: dict, france: dict) -> None:
    """Every address of the built data is in the extract (else run
    `build_data.py fetch-geocode`), and almost all of them are placed."""
    counts = {"placed": 0, "refused": 0, "missing": 0}
    towns, overrides = read_towns(), expand_keys(read_overrides())
    for d in (data, france):
        for k, v in add_positions(d, read_positions(), towns, overrides).items():
            counts[k] += v
    assert counts["missing"] == 0
    assert counts["placed"] > 0.9 * sum(counts.values())


def test_built_structure_has_position(data: dict) -> None:
    cmp = next(s for s in data["sectors"]["94G08"]["st"] if "allée Mozart" in s["a"])
    lat, lon = cmp["ll"]
    assert abs(lat - 48.7543) < 0.001 and abs(lon - 2.5044) < 0.001


ANSWER_HEADER = "i,q,latitude,longitude,result_score,result_type,result_street,result_postcode,result_city,result_oldcity,result_citycode\n"


def fake_endpoint(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> list[bytes]:
    """Make the batch endpoint answer `answers` (CSV rows after the header) in turn; return the uploads."""
    sent = []

    class Answer:
        def __init__(self, rows: str):
            self.rows = rows

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self) -> bytes:
            return (ANSWER_HEADER + self.rows).encode()

    def urlopen(req, timeout):
        sent.append(req.data)
        return Answer(answers[len(sent) - 1])

    monkeypatch.setattr(geocode.urllib.request, "urlopen", urlopen)
    return sent


def test_geocode_upload_starts_with_a_byte_order_mark(monkeypatch: pytest.MonkeyPatch) -> None:
    """The batch endpoint reads a small upload without BOM as Latin-1."""
    sent = fake_endpoint(monkeypatch, [""])
    geocode.geocode([("76", "Rue des Pres, 76400 Fécamp")])
    csv_part = sent[0].split(b"Content-Type: text/csv\r\n\r\n", 1)[1]
    assert csv_part.startswith(b"\xef\xbb\xbfi,q\n")
    assert "Fécamp".encode() in csv_part


def test_geocode_asks_again_without_a_wrong_postcode(monkeypatch: pytest.MonkeyPatch) -> None:
    """The data file prints 30000 for the rue des Tilleuls of Nîmes (30900)."""
    sent = fake_endpoint(monkeypatch, [
        "0,q,43.82861,4.38619,0.51,street,Rue des Piboules,30000,Nîmes,,30189\n",
        "0,q,43.83224,4.35074,0.83,housenumber,Rue des Tilleuls,30900,Nîmes,,30189\n",
    ])
    [p] = geocode.geocode([("30", "61 r des tilleuls, 30000 Nîmes")])
    assert "61 r des tilleuls, Nîmes".encode() in sent[1]
    assert (p.street, p.postcode) == ("Rue des Tilleuls", "30900")
    assert accept(p)
