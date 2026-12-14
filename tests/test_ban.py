"""
Tests of the approximate streets (parser/ban.py): streets missing from the
street indexes but known to the Base Adresse Nationale get the sectors of
their nearest indexed streets. The rules on small hand-made inputs first,
then the built web/data.jsonl and the committed extract.

Written with Claude Code.
"""

import hashlib
import gzip
import csv

from ban import BAN_SOURCE, MAX_SECTORS, Voie, approx_voies, ban_key, in_ranges, match_label, read_ban_csv
from paths import BAN_FILE


def by_core(voies: list[Voie]) -> dict:
    """Streets by significant words, as approx_voies gives match_label."""
    out: dict = {}
    for v in voies:
        out.setdefault(ban_key(v.name)[1], []).append(v)
    return out


def test_match_label_reads_the_type_last():
    v = [Voie(id=str(i), insee="75101", name=n, points=[]) for i, n in enumerate(["Rue de la Légion d'Honneur", "Boulevard Saint-Germain", "Allée Yvette Guilbert"])]
    by = by_core(v)
    # Abbreviated type: full prefix ("all." for "allée"), else first letter
    # ("bd" for "boulevard").
    assert match_label("Légion d'honneur rue de la", by).name == "Rue de la Légion d'Honneur"
    assert match_label("Saint-Germain bd", by).name == "Boulevard Saint-Germain"
    assert match_label("Yvette Guilbert all.", by).name == "Allée Yvette Guilbert"
    assert match_label("Cardinet rue", by) is None


def test_in_ranges_keeps_parity_and_open_ends():
    # [parity, first, last]: parity 1 odd, 0 even, None both; last None open.
    assert in_ranges([[1, 61, 147]], 61)
    assert not in_ranges([[1, 61, 147]], 62)
    assert in_ranges([[0, 62, None]], 300)
    assert in_ranges([], 5) and in_ranges(None, 5)


def test_approx_voies_takes_the_nearest_row_of_each_sector():
    # One commune, three indexed streets along a line (about 75 m per 0.001
    # degree of longitude at Paris latitude), the missing street at x=0.
    entries = [{"insee": "75117"}]
    voies = [
        Voie(id="75117_a", insee="75117", name="Rue Proche", points=[(1, 2.3010, 48.88)]),
        Voie(id="75117_b", insee="75117", name="Rue Moyenne", points=[(1, 2.3020, 48.88)]),
        Voie(id="75117_c", insee="75117", name="Rue Lointaine", points=[(1, 2.3080, 48.88)]),
        Voie(id="75117_new", insee="75117", name="Allée Nouvelle", points=[(1, 2.3000, 48.88)]),
    ]
    streets = [
        ["Proche rue", 0, "", [], "75G20-21", "75I09", 1],
        ["Moyenne rue", 0, "", [], "75G20-21", "75I09", 1],
        ["Lointaine rue", 0, "", [], "75G19", "75I09", 1],
    ]
    out = approx_voies(voies=voies, streets=streets, entries=entries)
    # Only the missing street; "Rue Moyenne" has the same sectors as the
    # nearer "Rue Proche"; "Rue Lointaine" (about 590 m) is more than
    # MARGIN_M farther than the nearest.
    assert len(out) == 1
    name, commune, vid, near = out[0]
    assert (name, commune, vid) == ("Allée Nouvelle", 0, "75117_new")
    assert [row for row, _m in near] == [0]
    assert 70 <= near[0][1] <= 80


def test_approx_voies_skips_streets_indexed_in_another_paris_arrondissement():
    # The Paris guide puts a few streets in the wrong arrondissement: such
    # a street is found by the app anyway, so it gets no approximation.
    entries = [{"insee": "75105"}, {"insee": "75115"}]
    voies = [
        Voie(id="75115_l", insee="75115", name="Rue Lecourbe", points=[(1, 2.30, 48.84)]),
        Voie(id="75115_v", insee="75115", name="Rue Voisine", points=[(1, 2.3001, 48.84)]),
    ]
    streets = [["Lecourbe rue", 0, "", [], "75G05", "75I03", 1], ["Voisine rue", 1, "", [], "75G16", "75I07", 1]]
    assert approx_voies(voies=voies, streets=streets, entries=entries) == []


def test_read_ban_csv_skips_former_communes(tmp_path):
    # Pierrefitte-sur-Seine (93059) is inside Saint-Denis (93066) since
    # 2025 but has its own sector and no street index: its addresses are
    # left out, else they would take the sector of Saint-Denis streets.
    cols = ["id", "numero", "nom_voie", "code_insee", "code_insee_ancienne_commune", "lon", "lat"]
    rows = [
        ["93066_0001_00002", "2", "Rue de Paris", "93066", "93066", "2.35", "48.93"],
        ["93066_0001_00001", "1", "Rue de Paris", "93066", "", "2.35", "48.93"],
        ["93066_0002_00001", "1", "Rue Gaëtan Bruyère", "93066", "93059", "2.36", "48.96"],
        ["75117_0003_00001", "1", "Voie B/17", "75117", "", "2.31", "48.88"],
    ]
    path = tmp_path / "adresses-93.csv.gz"
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cols)
        w.writerows(rows)
    out = read_ban_csv(path=path, insee=frozenset({"93066", "75117"}))
    assert [(v.id, v.name, [n for n, *_ in v.points]) for v in out] == [("93066_0001", "Rue de Paris", [1, 2])]


def test_extract_matches_its_recorded_hash():
    # The build checks it too; a refreshed extract must come with its new
    # BAN_SOURCE (fetch-ban prints the hash).
    assert hashlib.sha256(BAN_FILE.read_bytes()).hexdigest() == BAN_SOURCE["sha256"]


def test_built_data_approximates_yvette_guilbert(data):
    # Allée Yvette Guilbert (Paris 17e) is newer than the 2021 Paris index:
    # its nearest indexed street is Rue Cardinet, 75G20-21 / 75I09.
    voies = {v[0]: v for v in data["voies"]}
    name, commune, vid, near = voies["Allée Yvette Guilbert"]
    assert data["communes"][commune]["insee"] == "75117"
    assert vid == "75117_9987"
    row = data["streets"][near[0][0]]
    assert (row[0], row[4], row[5]) == ("Cardinet rue", "75G20-21", "75I09")
    assert near[0][1] < 150
    # An indexed street never gets an approximation.
    assert not {"Rue Bayard", "Rue de Rivoli", "Rue Cardinet"} & voies.keys()
    assert all(1 <= len(v[3]) <= MAX_SECTORS for v in data["voies"])
    assert "ban" in data["guides"]
