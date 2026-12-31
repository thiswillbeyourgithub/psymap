"""
Invariants of the built web/data.jsonl.

These tests check what the app relies on: every index page gave a plausible
number of rows, every street and commune resolves to an adult and a child
sector, every sector has a source page and at least one phone number, and
every official commune of the covered departments is present (the eight
Île-de-France ones of the Psycom guides, and the Hauts-de-France ones read
from the ARS arrêté and the F2RSM annuaire, see parser/hdf_parser.py).

Street rows are lists: [label, commune index, qualifier, ranges, adult code,
child code, PDF page]. Commune parts are {"label", "part", "a", "c", "page"},
plus "pc" (page of the child sector) for the Hauts-de-France communes.
"""

import collections
import re

import pytest

from acronyms import expand_acronyms, glossary_meta
from commune_documents import COMMUNE_TOOLS, read_check_rows
from departments import sector_dept
from structure_names import STRUCTURE_KINDS, is_cmp_name, is_hospital_unit, kind_of
from pdf_sources import PDF_SOURCES
from sector_assembly import read_structure_notes
from transcribed_cmps import read_transcribed_cmps

STREET_LABEL, STREET_COMMUNE, STREET_QUAL, STREET_RANGES, STREET_ADULT, STREET_CHILD, STREET_PAGE = range(7)

# Official communes the guides do not list, checked by hand, that no other
# official document gives both sectors of (commune_checks.fill_absent).
# Hargicourt (02): missing from the adult tables of the HdF arrêté (see
# tests/test_hdf_parser.py ONE_KIND_ONLY).
ABSENT_FROM_GUIDES = {"02370"}
# Wy-dit-Joli-Village (95): missing from the commune index of the 95 guide,
# its adult sector from the adult ARS Île-de-France tool, its child one from
# the infanto-juvenile one.
FILLED = {"95690": ("ars-idf-adultes", "ars-idf-ij")}


def from_guide(c: dict) -> bool:
    """A commune of a Psycom guide (no "g") or of the HdF arrêté, not one
    the guides leave out given its sectors by other documents (FILLED)."""
    return c.get("g") in (None, "hdf-arrete")

# Minimum rows on every index page except the last one of each index. Real
# values (2026-12 build): Paris street index 78-95 rows per page, Saint-Denis
# / Montreuil street index 31-47, commune indexes 24-47. A page far below
# these means the table layout was misread and rows were dropped, as
# happened on Paris page 294 (2 rows instead of 87).
MIN_STREET_ROWS = {"75": 60, "93": 25}
MIN_COMMUNE_ROWS = 20
MAX_ROWS = 120  # two columns of ~50 lines

PSYCOM_DEPTS = {"75", "77", "78", "91", "92", "93", "94", "95"}
# Hauts-de-France departments and the sources they come from (keys of
# data["guides"], named by the "g" key of their records).
HDF_DEPTS = {"60", "02"}
HDF_SOURCES = {"hdf-arrete", "f2rsm-cmp"}
# Newer fiches of CMPs listed by an IDF guide, cited by their structures
# (pdf_sources.py "first"), and the pages replacing the guide in its sectors
# ("replace"), with the pages of the rows grouped under them (the Santé.fr
# fiche of the Bonneuil CMP after the 94I05 page).
FIRST_SOURCES = {key for key, v in PDF_SOURCES.items() if v.get("first") or v.get("replace")} | {
    c.source for cmps in read_transcribed_cmps().values() for c in cmps if c.source and sector_dept(c.code) in PSYCOM_DEPTS
}
# The documents cross-checking the communes of the Psycom guides
# (commune_checks.py, data/commune-checks.csv, and the commune tools that
# cover only these departments, the ARS Île-de-France layers).
# The Hauts-de-France sectors whose CMPs come from a newer page ("replace",
# the annuaire rows grouped under it), by sector code.
HDF_REPLACED = {c.code: key for key, cmps in read_transcribed_cmps().items() for c in cmps if not c.source and sector_dept(c.code) in HDF_DEPTS}
CHECK_SOURCES = {r.source for r in read_check_rows() if sector_dept(r.code) in PSYCOM_DEPTS} | {
    key for key, tool in COMMUNE_TOOLS.items() if set(tool["depts"]) <= PSYCOM_DEPTS
}


def source(record: dict) -> str:
    """Key of data["guides"] a record comes from (web/common.js src)."""
    return record.get("g", record["d"])


def street_rows_per_page(data: dict) -> dict[str, collections.Counter]:
    """{dept: Counter({pdf page: number of street rows})}."""
    out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for s in data["streets"]:
        out[data["communes"][s[STREET_COMMUNE]]["d"]][s[STREET_PAGE]] += 1
    return out


def commune_rows_per_page(data: dict) -> dict[str, collections.Counter]:
    """{dept: Counter({pdf page: number of commune index rows})}."""
    out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for c in filter(from_guide, data["communes"]):
        for p in c["parts"]:
            out[c["d"]][p["page"]] += 1
    return out


def check_pages(per_page: collections.Counter, minimum: int) -> list[str]:
    """Problems of one index: missing pages inside its range, too few or too
    many rows on a page (the last page of an index may be short)."""
    pages = sorted(per_page)
    problems = [f"page {p} has no row" for p in range(pages[0], pages[-1] + 1) if p not in per_page]
    for p in pages[:-1]:
        if per_page[p] < minimum:
            problems.append(f"page {p}: only {per_page[p]} rows")
    problems += [f"page {p}: {n} rows" for p, n in per_page.items() if n > MAX_ROWS]
    return problems


# ---------------------------------------------------------------- index pages
def test_every_department_is_indexed(data: dict) -> None:
    depts = set(street_rows_per_page(data)) | set(commune_rows_per_page(data))
    assert depts == PSYCOM_DEPTS | HDF_DEPTS
    # "anap" and "finess": cited by the mismatch and unlisted issues only
    # (parser/issues.py); "ban": the source of the approximate streets
    # (parser/ban.py).
    # The pages giving only the phones of a structure (data/structure-notes.csv).
    phone_pages = {row["source"] for (code, *_), row in read_structure_notes().items() if row["source"] and sector_dept(code) in PSYCOM_DEPTS | HDF_DEPTS}
    # "ghu-carte-secteurs": the adult sectors of the 17e (parser/ghu_map.py).
    assert set(data["guides"]) == PSYCOM_DEPTS | HDF_SOURCES | FIRST_SOURCES | CHECK_SOURCES | phone_pages | {"anap", "ban", "finess", "ghu-carte-secteurs"}


def test_idf_communes_come_first(data: dict) -> None:
    """Streets point at communes by index: the Hauts-de-France communes are
    appended after the IDF ones, so extending the map never renumbers them."""
    depts = [c["d"] for c in data["communes"]]
    first_hdf = next(i for i, d in enumerate(depts) if d in HDF_DEPTS)
    assert set(depts[:first_hdf]) == PSYCOM_DEPTS
    assert set(depts[first_hdf:]) == HDF_DEPTS


def test_hdf_records_cite_their_source(data: dict) -> None:
    """Every Hauts-de-France commune part gives both arrêté pages, and every
    sector cites the CMP annuaire (or the newer page replacing it) with the
    établissement of the arrêté."""
    for c in data["communes"]:
        if c["d"] in HDF_DEPTS and c["insee"] not in ABSENT_FROM_GUIDES:
            assert c["g"] == "hdf-arrete" and len(c["parts"]) == 1, c
            p = c["parts"][0]
            assert p["a"][2] == "G" and p["c"][2] == "I" and p["page"] > 0 and p["pc"] > p["page"], c
    for code, s in data["sectors"].items():
        if s["d"] in HDF_DEPTS:
            assert s["g"] == HDF_REPLACED.get(code, "f2rsm-cmp") and s["att"].startswith("Établissement désigné : "), code


def test_known_hdf_communes(data: dict) -> None:
    """Checked by hand in the arrêté (pages 38, 122, 40 and 125) and in the
    CHI Isarien page of the Beauvais CMP. Les Hauts-Talican is listed under its former INSEE
    code 60054 (see hdf_parser.ARRETE_INSEE)."""
    by_insee = {c["insee"]: c for c in data["communes"]}
    assert {k: by_insee["60057"]["parts"][0][k] for k in ("a", "c", "page", "pc")} == {"a": "60G01", "c": "60I02", "page": 38, "pc": 122}
    for insee in ("60054", "60694"):
        assert {k: by_insee[insee]["parts"][0][k] for k in ("a", "c")} == {"a": "60G02", "c": "60I02"}, insee
    # Aisne: Pargny-et-Filain is printed "Pargny-Filain" (pages 10 and 95),
    # next to the obsolete Filain row (see hdf_parser.ARRETE_OBSOLETE).
    assert {k: by_insee["02589"]["parts"][0][k] for k in ("a", "c", "page", "pc")} == {"a": "02G02", "c": "02I02", "page": 10, "pc": 95}
    # ">=": the structure also has its position ("ll", geocode.py). Its
    # address comes from the newer page of the hospital (HDF_REPLACED).
    assert data["sectors"]["60G01"]["st"][0].items() >= {"n": "CMP (centre médico-psychologique) adultes", "a": "1 rue des Filatures, 60000 Beauvais", "p": ["03 44 02 53 85"]}.items()


@pytest.mark.parametrize("dept", sorted(MIN_STREET_ROWS))
def test_street_index_pages_have_enough_rows(data: dict, dept: str) -> None:
    per_page = street_rows_per_page(data)[dept]
    assert check_pages(per_page, MIN_STREET_ROWS[dept]) == []


def test_commune_index_pages_have_enough_rows(data: dict) -> None:
    for dept, per_page in commune_rows_per_page(data).items():
        assert check_pages(per_page, MIN_COMMUNE_ROWS) == [], dept


def test_only_paris_and_93_have_street_indexes(data: dict) -> None:
    assert set(street_rows_per_page(data)) == {"75", "93"}


# ---------------------------------------------------------------- streets
def test_every_street_has_both_sectors(data: dict) -> None:
    bad = [s for s in data["streets"] if not s[STREET_ADULT] or not s[STREET_CHILD]]
    assert bad == []


def test_street_sectors_exist(data: dict) -> None:
    codes = {c for s in data["streets"] for c in (s[STREET_ADULT], s[STREET_CHILD])}
    assert codes - set(data["sectors"]) == set()


def test_street_rows_are_well_formed(data: dict) -> None:
    n_communes = len(data["communes"])
    for s in data["streets"]:
        # An 8th element when the adult sector comes from another source
        # than the index (the GHU Paris map, parser/ghu_map.py): its key,
        # the guide's sector in a note when it differs, the guide's
        # qualifier of a split row.
        assert len(s) == 7 or (len(s) == 8 and s[7]["g"] in data["guides"] and set(s[7]) <= {"g", "n", "q"}), s
        assert s[STREET_LABEL].strip() and not re.match(r"^\d+-", s[STREET_LABEL]), s
        assert 0 <= s[STREET_COMMUNE] < n_communes, s
        assert data["communes"][s[STREET_COMMUNE]]["streets"], s
        assert isinstance(s[STREET_PAGE], int) and s[STREET_PAGE] > 0, s
        # Ranges: None when the qualifier could not be parsed, else
        # [parity (1 odd, 0 even, None both), first, last (None = FIN)].
        if s[STREET_RANGES] is not None:
            assert bool(s[STREET_RANGES]) == bool(s[STREET_QUAL]), s
            for parity, first, last in s[STREET_RANGES]:
                assert parity in (0, 1, None), s
                assert last is None or first <= last, s


def test_few_unparsed_qualifiers(data: dict) -> None:
    unparsed = [s for s in data["streets"] if s[STREET_RANGES] is None]
    assert len(unparsed) < 0.01 * len(data["streets"])


def find_street(data: dict, label: str, commune: str) -> list[list]:
    return [s for s in data["streets"] if s[STREET_LABEL] == label and data["communes"][s[STREET_COMMUNE]]["name"] == commune]


def test_known_streets(data: dict) -> None:
    """Spot checks against the PDFs (page numbers are physical PDF pages)."""
    rows = {s[STREET_QUAL]: s for s in find_street(data, "Abbé Groult rue", "Paris 15e")}
    assert {q: (s[STREET_ADULT], s[STREET_CHILD]) for q, s in rows.items()} == {
        "1-49": ("75G16", "75I07"),
        "2-46": ("75G16", "75I07"),
        "51-FIN, 48-FIN": ("75G14", "75I07"),
    }
    assert rows["51-FIN, 48-FIN"][STREET_RANGES] == [[1, 51, None], [0, 48, None]]
    assert rows["1-49"][STREET_PAGE] == 247
    hoche = {s[STREET_QUAL]: s[STREET_ADULT] for s in find_street(data, "Hoche rue", "Montreuil")}
    assert hoche == {"Impairs 1 > Fin": "93G10", "Pairs 2 > 134": "93G11"}
    # Rows of Paris index page 294, once dropped (street named "Nom de ...").
    assert find_street(data, "Nom de Jésus c.", "Paris 11e")
    assert find_street(data, "Néva rue", "Paris 8e")


def test_known_guide_typos_are_kept(data: dict) -> None:
    """The Paris guide has a few wrong arrondissements; they are kept as
    printed (the app warns when the row is found in another arrondissement)
    so that a source check gives the same thing as the app."""
    assert find_street(data, "Lecourbe rue", "Paris 5e")[0][STREET_QUAL] == "245-FIN, 200-FIN"
    assert find_street(data, "Asseline rue", "Paris 4e")
    assert find_street(data, "Lucien Sampaix rue", "Paris 10e")[0][STREET_ADULT] == "75G27"


# ---------------------------------------------------------------- communes
def test_every_official_commune_is_present(data: dict, france: dict, official: dict) -> None:
    """data/geo-api-communes.json lists every metropolitan commune: those of
    the Psycom and Hauts-de-France departments are in data.jsonl, the others
    in france.jsonl (see tests/test_france.py)."""
    ours = {c["insee"] for c in data["communes"] + france["communes"]}
    theirs = {c["code"] for communes in official.values() for c in communes}
    assert theirs - ours == set()


def test_every_commune_resolves_to_sectors(data: dict) -> None:
    """Each commune has a street index or commune index rows, all of them
    with an adult and a child sector that exist."""
    missing = []
    for c in data["communes"]:
        if not c["streets"] and not c["parts"]:
            missing.append(c["insee"])
        for p in c["parts"]:
            assert p["a"] in data["sectors"] and p["c"] in data["sectors"], (c["name"], p)
            if from_guide(c):
                assert isinstance(p["page"], int) and p["page"] > 0, (c["name"], p)
            else:
                assert (c["g"], p["gc"]) == FILLED[c["insee"]], (c["name"], p)
    assert set(missing) == ABSENT_FROM_GUIDES


def test_split_communes_label_their_parts(data: dict) -> None:
    for c in data["communes"]:
        if len(c["parts"]) > 1:
            labels = [p["label"] for p in c["parts"]]
            assert len(set(labels)) == len(labels), (c["name"], labels)


def test_merged_communes(data: dict) -> None:
    """Pierrefitte-sur-Seine merged into Saint-Denis in 2025: searching the
    old name must still work through the alias."""
    sd = [c for c in data["communes"] if c["insee"] == "93066"][0]
    assert "Pierrefitte-sur-Seine" in sd["alias"]
    assert any("Pierrefitte" in p["label"] for p in sd["parts"])


# ---------------------------------------------------------------- sectors
def test_every_sector_has_a_phone(data: dict) -> None:
    no_phone = [code for code, s in data["sectors"].items() if not any(st["p"] for st in s["st"])]
    assert no_phone == []


def test_phones_are_normalized(data: dict) -> None:
    for code, s in data["sectors"].items():
        for st in s["st"]:
            for p in st["p"] + st.get("f", []):
                assert re.fullmatch(r"0\d( \d\d){4}", p), (code, st["n"], p)


def test_no_number_listed_twice_in_a_structure(data: dict) -> None:
    """The Antoine Béclère emergency department showed 01 45 37 42 16 twice
    (contact_details.dedupe_numbers)."""
    for rec in [*data["sectors"].values(), *data["units"]]:
        for st in rec["st"]:
            for key in ("p", "f"):
                assert len(st.get(key, [])) == len(set(st.get(key, []))), (st["n"], st[key])


def test_structure_names_are_names(data: dict) -> None:
    """Regression: the 93I03 "Projet 2023" announcement box, printed in the
    name style, was read as a 442-character structure name. The longest real
    names are about 120 characters ("UNITÉ DE PSYCHIATRIE DE LIAISON
    INFANTO-JUVÉNILE - CENTRE HOSPITALIER ..."), counted without the
    meanings of the acronyms (acronyms.expand_acronyms)."""
    meanings = re.compile(" \\((?:" + "|".join(map(re.escape, data["acronyms"].values())) + ")\\)")
    for code, s in data["sectors"].items():
        for st in s["st"]:
            assert len(meanings.sub("", st["n"])) < 150 and not st["n"].startswith("Projet "), (code, st["n"][:60])


@pytest.mark.parametrize(
    "code, name",
    [
        # Blocks that run over to the next page (sector_parser.block_lines).
        ("93I04", "Unité thérapeutique d’accueil familial (UTAF)"),
        ("75G12", "ELIAHS (équipe de liaison intersectorielle"),
        ("75G12", "SAFT (service d'accueil familial thérapeutique)"),
    ],
)
def test_sector_continuation_pages_are_read(data: dict, code: str, name: str) -> None:
    """Regression: a sector block ended with its page, losing the structures
    printed on the next page (93I04 had 5 structures out of 15)."""
    names = [st["n"] for st in data["sectors"][code]["st"]]
    assert any(n.startswith(name) for n in names), (code, names)


def test_no_page_furniture_in_sectors(data: dict) -> None:
    """Regression: page titles, legends, resource footers and zone labels
    ("ANTONY / BOURG-LA-REINE") were read as structure names, addresses or
    notes, e.g. a "OFFRE DE SOINS, D’ACCOMPAGNEMENTS ET D’ENTRAIDE, CLASSÉE
    PAR ZONE DE PROXIMITÉ Sur fond vert : ... HDJ François Rabelais" name."""
    furniture = re.compile(
        r"CLASSÉE PAR|Sur fond (vert|rose)|Légende|ameli-direct|Ressources en addictologie|[A-Z]{3,} / [A-Z]{3,}"
    )
    for code, s in data["sectors"].items():
        for st in s["st"]:
            for key in ("n", "a", "note"):
                assert not furniture.search(st.get(key, "")), (code, key, st.get(key, "")[:100])


def test_cpoa_fallback_present(data: dict) -> None:
    """The app tells users to call the CPOA when nothing is found."""
    cpoa = data["cpoa"]
    assert cpoa["phones"]
    for p in cpoa["phones"]:
        assert re.fullmatch(r"0\d( \d\d){4}", p), p
    assert cpoa["d"] in data["guides"] and cpoa["page"] > 0


def test_every_sector_has_a_source_page(data: dict) -> None:
    for code, s in data["sectors"].items():
        assert source(s) in data["guides"], code
        assert code.startswith(s["d"]), code
        # A web page has page 0 (pdf_sources.py "replace").
        assert isinstance(s["page"], int) and (s["page"] > 0 or PDF_SOURCES.get(source(s), {}).get("replace")), code
        assert s["st"], code


def test_dropped_structures_are_gone(data: dict) -> None:
    """A structure a page shows closed or merged (pdf_sources.py "drops",
    « CMP Petit Nanterre » in 92G10) is listed no more."""
    drops = [s["drops"] for s in PDF_SOURCES.values() if "drops" in s]
    assert drops
    for by_code in drops:
        for code, names in by_code.items():
            assert not set(names) & {st["n"] for st in data["sectors"][code]["st"]}, code


def test_cmp_listed_first(data: dict) -> None:
    """The app shows the CMP (the usual first contact) first."""
    for code, s in data["sectors"].items():
        names = [st["n"] for st in s["st"]]
        has_cmp = [is_cmp_name(n) for n in names]
        if any(has_cmp):
            assert has_cmp[0], (code, names[:3])


def test_built_kinds(data: dict, france: dict) -> None:
    """Every structure of both files has the kind of its name (tag_kinds
    ran on the final names), and both meta records carry the labels of all
    the kinds, which the app shows on the sector cards."""
    labels = {k: label for k, (label, _) in STRUCTURE_KINDS.items()}
    kinds = set()
    for d in (data, france):
        assert d["stkinds"] == labels
        for rec in [*d["sectors"].values(), *d["units"]]:
            for s in rec["st"]:
                assert s.get("kd") == kind_of(s["n"]), s["n"]
                kinds.add(s.get("kd"))
    assert kinds == {*labels, None}


def test_built_names_have_uniform_acronyms(data: dict, france: dict) -> None:
    """Both files carry the glossary of data/acronyms.csv (the app searches
    "cmp javel" with it), every structure name and site already has its
    acronyms in the uniform form « CMP (centre médico-psychologique) Javel »,
    and the kinds read from these names still tag the CMPs."""
    for d in (data, france):
        assert d["acronyms"] == glossary_meta()
        for rec in [*d["sectors"].values(), *d["units"]]:
            for s in rec["st"]:
                for name in (s["n"], s.get("site", "")):
                    assert expand_acronyms(name) == name, name
    (javel,) = [s for s in data["sectors"]["75G16"]["st"] if s["n"] == "CMP (centre médico-psychologique) Javel"]
    assert javel["kd"] == "cmp" and javel["site"] == "CMP (centre médico-psychologique) Centre Eugène Millon"


def test_every_sector_is_used(data: dict) -> None:
    used = {c for s in data["streets"] for c in (s[STREET_ADULT], s[STREET_CHILD])}
    used |= {x for c in data["communes"] for p in c["parts"] for x in (p["a"], p["c"])}
    assert set(data["sectors"]) - used == set()


def find_units(data: dict, dept: str, name: str) -> list[dict]:
    """Units of a department whose (single) structure has this exact name."""
    return [u for u in data["units"] if u["d"] == dept and u["st"][0]["n"] == name]


def test_units_are_well_formed(data: dict) -> None:
    """Every unit (intersector, non-sectorized or emergency structure) has a
    category, a source page, one named structure with a postcode in its
    address, and only references sectors that exist (the app looks them up
    to list the unit on the matching sector cards)."""
    assert data["units"]
    for u in data["units"]:
        assert u["cat"] in {"inter", "nonsect", "urg"}, u
        assert u["d"] in data["guides"] and isinstance(u["page"], int) and u["page"] > 0, u
        assert len(u["st"]) == 1 and u["st"][0]["n"], u
        assert re.search(r"\b\d{5}\b", u["st"][0]["a"]), u
        assert u.get("age", "") in {"", "a", "c", "y"}, u
        for code in u.get("s", []) + u.get("z", []):
            assert code in data["sectors"], (code, u["st"][0]["n"])


def test_no_labels_in_unit_notes(data: dict) -> None:
    """Regression: zone, page and sub-category labels printed after a unit
    ended its note ("6-14 ans AUTRES", "... POUR LES ÉTUDIANTS", "CLICHY 22
    ADULTES", "PALAISEAU ET COMMUNES À PROXIMITÉ", 93 commune lists), and the
    second line of a "Secteurs 77G01 77G02 77G03 77G04" / "77G05 77G06
    77G07" tag ended the address of the unit before it."""
    label = re.compile(
        r"(\bAUTRES|LOGEMENT / HÉBERGEMENT|POUR LES ÉTUDIANTS|SCOLARITÉ, FORMATION|À PROXIMITÉ|\d+ ADULTES|"
        r"ACCÈS DIRECT SUR PROCÉDURE|(?:^|, )\d+e arrondissement|VILLETANEUSE)$"
    )
    # The arrondissement label is a line of its own, so it follows the start
    # of the note or a ", " join: "... enfants du 13e arrondissement" (75 p42)
    # is prose.
    for u in data["units"]:
        st = u["st"][0]
        assert not label.search(st.get("note", "")), (u["d"], u["page"], st["n"], st["note"][-60:])
        assert not re.search(r"\b\d\d[GI]\d\d\b", st["a"]), (u["d"], u["page"], st["n"], st["a"])
    (epsylone,) = find_units(data, "77", "EMPP (équipe mobile psychiatrie précarité) EPSYLONE - GHSIF (groupe hospitalier Sud Île-de-France)")
    assert epsylone["s"] == ["77G01", "77G02", "77G03", "77G04", "77G05", "77G06", "77G07"]


def test_known_units(data: dict) -> None:
    """Units checked by hand in the guides."""
    # 95 guide p55: the CMP of the Pontoise intersector serves 95G01 and 95G02.
    (cmp,) = find_units(data, "95", "CMP (centre médico-psychologique) - HÔPITAL NOVO SITE DE PONTOISE")
    assert cmp["cat"] == "inter" and cmp["s"] == ["95G01", "95G02"]
    # 75 guide p129: a sectorized emergency service, about the whole
    # department, so without the zone of the previous page.
    (emapsy,) = find_units(data, "75", "Équipe mobile et d’accueil psychiatrique (EMAPSY)")
    assert emapsy["cat"] == "urg" and emapsy["s"] == ["75G01-02"] and "z" not in emapsy


def test_anap_mismatches_are_issues(data: dict) -> None:
    """The communes of the Psycom departments whose guide and ANAP row
    disagree carry a "mismatch" issue citing both (Trappes: 78I05 in the
    Yvelines guide, 78I04 on the map), and data.jsonl then lists the ANAP
    source so the app can link it. The other mismatches oppose a commune
    cross-check document to the guide (parser/commune_checks.py: Les
    Alluets-le-Roi, 78G03 in the CTSM 78 Nord table, 78G10 in the guide)."""
    mismatches = {i["insee"][0]: i for i in data["issues"] if i["kind"] == "mismatch"}
    anap = {k: i for k, i in mismatches.items() if i["src"][1][0] == "anap"}
    assert anap["78621"]["codes"] == ["78I04", "78I05"]
    assert all(i["src"][0][0] in CHECK_SOURCES and i["src"][1][0] == i["d"] for k, i in mismatches.items() if k not in anap)
    assert "anap" in data["guides"]
    # Few: dozens would mean a broken comparison (codes, merged communes).
    assert 5 <= len(anap) <= 40


def test_finess_unlisted_are_issues(data: dict) -> None:
    """A FINESS CMP at an address its department's source lacks carries an
    "unlisted" issue on its commune, citing its FINESS number (the CMP of
    Maisons-Alfort, avenue Gambetta, absent from the 2018 Val-de-Marne
    guide), while a CMP the guide lists at a FINESS-misspelled street does
    not (7 rue Camille Desmoulins in Levallois, "DESMOULIN" in FINESS)."""
    unlisted = [i for i in data["issues"] if i["kind"] == "unlisted"]
    [alfort] = [i for i in unlisted if i["src"] == [["finess", "940810872", "Répertoire FINESS"]]]
    assert alfort["insee"] == ["94046"] and "72, avenue Gambetta" in alfort["text"]
    assert not [i for i in unlisted if "Desmoulin" in i["text"]]
    # Not a flood: the sources list most FINESS CMPs.
    assert 30 <= len(unlisted) <= 200


def test_replace_pages_supersede_the_guide(data: dict) -> None:
    """A page marked "replace" gives all the structures of its IDF sector
    (build_data, pdf_sources.py "replace"): 94G10 shows the GHT Psy Sud Paris
    CMP of Choisy-le-Roi at the ZAC du port, neither the guide's copy nor the
    Santé.fr fiche at its old address, 1 avenue Pablo Picasso."""
    g10 = data["sectors"]["94G10"]
    assert g10["g"] == "psysudparis-94g10" and g10["st"][0]["n"] == "CMP (centre médico-psychologique) de Choisy-le-Roi"
    assert g10["st"][0]["a"] == "2, ZAC du port, 41, avenue Louis Luc, 94600 Choisy-le-Roi"
    assert not any("Picasso" in s["a"] for s in g10["st"])
    assert "psysudparis-94g10" in data["guides"]


def test_replace_leaflet_splits_its_sectors(data: dict) -> None:
    """The leaflet of the 94I03/04 pole (hpevm-94i0304, "replace") feeds two
    sectors by commune: the adolescent CMP of Choisy-le-Roi (CAMPA) is in
    94I04 at avenue Louis Luc, no longer at 3 avenue Pablo Picasso (Santé.fr
    fiche), and none of 94I03's Alfortville structures leaks into it."""
    i03, i04 = data["sectors"]["94I03"], data["sectors"]["94I04"]
    assert i03["g"] == i04["g"] == "hpevm-94i0304"
    assert "CMP (centre médico-psychologique) adolescents CAMPA" in [s["n"] for s in i04["st"]]
    assert not any("Picasso" in s["a"] or "Alfortville" in s["a"] for s in i04["st"])
    assert any("Alfortville" in s["a"] for s in i03["st"])


def test_replace_leaflet_moves_moved_structures(data: dict) -> None:
    """The 2026 leaflet of the CH Théophile Roussel (chtr-plaquette-2026,
    "replace") gives the Saint-Cloud child CMP at 3/5 rue Tahère: the 2018
    guide's 18 rue Gounod no longer shows up in 92I04."""
    i04 = data["sectors"]["92I04"]
    assert i04["g"] == "chtr-plaquette-2026"
    assert any("Tahère" in s["a"] for s in i04["st"] if s["n"] == "CMP (centre médico-psychologique) de Saint-Cloud")
    assert not any("Gounod" in s["a"] for s in i04["st"])


def test_chi_creteil_pages_replace_the_guide(data: dict) -> None:
    """The CHI de Créteil page of 94I05 (chic-pedopsy-secteur-5, "replace")
    lists the whole intersector: the Créteil child CMP at 23 avenue
    Sainte-Marie first, the Boissy CMP from the page, the guide's 19 bis rue
    du Buisson CMP and 9 rue du Moulin units gone; the Bonneuil CMP, absent
    from the page, comes last and cites its Santé.fr fiche. In 94I01 the
    moving Plessis-Trévise CMP of the guide is gone."""
    i05 = data["sectors"]["94I05"]["st"]
    assert "Sainte-Marie" in i05[0]["a"]
    assert any("Boissy" in s["a"] for s in i05)
    assert not any("Buisson" in s["a"] or "Moulin" in s["a"] for s in i05)
    assert "Chemin Vert" in i05[-1]["a"] and i05[-1]["g"] == "sante-fr-cmp-enfants-bonneuil-94i05"
    assert not any("Ambalais" in s["a"] for s in data["sectors"]["94I01"]["st"])


def test_roger_prevot_pages_replace_the_guide(data: dict) -> None:
    """The EPS Roger Prévot pages (one per structure, "replace" on the first
    of each sector) are all that 92G01 to 92G05 and 92I01 list: no 2018 guide
    or Santé.fr row left, the stale 29 rue Jean-Jaurès CMP of 92G01 is gone,
    and the full-time hospitalisation in Moisselles (95) stays in its sector."""
    for code, first in (("92G01", "eps-roger-prevot-cmp-92g01-gennevilliers"), ("92G02", "eps-roger-prevot-11"), ("92G03", "eps-roger-prevot-16"),
                        ("92G04", "eps-roger-prevot-cmp-92g04-levallois-perret"), ("92G05", "eps-roger-prevot-cmp-92g05-la-garenne-colombes"),
                        ("92I01", "eps-roger-prevot-28")):
        sec = data["sectors"][code]
        assert sec["g"] == first and "g" not in sec["st"][0], code
        assert all(s["g"].startswith("eps-roger-prevot-") for s in sec["st"][1:]), code
        assert len({s["g"] for s in sec["st"][1:]}) == len(sec["st"]) - 1, code
    g01 = data["sectors"]["92G01"]["st"]
    assert not any("Jean" in s["a"] for s in g01)
    assert any("Moisselles" in s["a"] and s["p"] == ["01 39 35 63 04"] for s in g01)


def test_ghu_guide_dates_the_2021_paris_guide(data: dict) -> None:
    sec = data["sectors"]
    ghu = "ghu-paris-guide-2024"
    for code in ("75G04", "75G13", "75G14", "75G15", "75G16", "75G17", "75G22", "75G27", "75I03", "75I06", "75I08", "75I11"):
        assert sec[code]["st"][0]["g"] == ghu, code
    # the 2021 guide's CMP gave way to the same one, not listed twice
    assert sum(s["n"] == "CMP (centre médico-psychologique)" and "Varenne" in s["a"] for s in sec["75G04"]["st"]) == 1
    assert any(s["n"] == "CMP (centre médico-psychologique) Ridder Adolescents" for s in sec["75I06"]["st"])
    # the CMP keeps the site the 2021 guide groups it under
    assert sec["75G16"]["st"][0]["site"] == "CMP (centre médico-psychologique) Centre Eugène Millon"
    # the 2021 guide's 35 rue Lespagnol is the GHU's 3-5
    assert [s["a"] for s in sec["75G27"]["st"] if s["n"] == "CMP (centre médico-psychologique)"] == ["3-5, rue Lespagnol, 75020 Paris"]
    # 75G18 shows its newer Santé.fr fiche, which notes the guide's older phone for the same CMP;
    # the guide still gives the sector's other units
    st = sec["75G18"]["st"]
    assert st[0]["g"] == "sante-fr-cmp-saint-didier-75g18" and "01 45 65 61 23" in st[0]["note"]
    assert not any(s.get("g") == ghu and s["n"].startswith("CMP") for s in st)
    assert any(s.get("g") == ghu and s["n"] == "CATTP (centre d'accueil thérapeutique à temps partiel)" for s in st)


def test_sante_fr_fiches_date_the_2021_paris_guide(data: dict) -> None:
    sec = data["sectors"]
    first = sec["75G03"]["st"][0]
    assert first["g"] == "sante-fr-cmp-cattp-adultes-saint-jacques-75g03" and "01 44 41 41 20" in first["p"]
    assert {"sante-fr-cmp-armaille-75g20-21", "sante-fr-cmp-salneuve-75g20-21"} <= {s.get("g") for s in sec["75G20-21"]["st"]}
    # the Rébeval fiche reuses the guide's Goubet phone, so it is left out and Goubet stays listed
    assert any("Goubet" in s["a"] for s in sec["75I11"]["st"])
    assert not any(s.get("g", "").startswith("sante-fr-") for s in sec["75I10"]["st"] + sec["75I11"]["st"])
    # the Robert Debré fiche's 15 square des Cardeurs (like FINESS) replaces the guide's 13
    assert sec["75I12"]["st"][0]["g"] == "sante-fr-cmp-enfants-robert-debre-75i12"
    assert not any("13, square des Cardeurs" in s["a"] for s in sec["75I12"]["st"])


def test_establishment_pages_date_the_2021_paris_guide(data: dict) -> None:
    sec = data["sectors"]
    assert sec["75I02"]["st"][0]["g"] == "imm-psychiatrie-75i02"
    assert sec["75G12"]["st"][0]["g"] == "asm13-cmp-paumelle-75g12"


def test_sante_fr_fiches_date_the_2018_guide_sectors(data: dict) -> None:
    """The Santé.fr fiches ("first", December 2026) lead the 92 and 94 sectors
    that only had the 2018 Psycom guide: Colombes keeps one CMP with the
    fiche's new phone, and the sector still cites its guide. The Courbevoie
    CATTP fiche supersedes the guide's CATTP with the wrong phone."""
    for code, addr, phone in (("92G06", "17 Rue Moslard", "01 47 81 60 61"), ("92G07", "1 Avenue Jeanne", "01 47 90 60 99"),
                              ("92G10", "1 Rue du Vieux-Pont", "01 47 21 40 00"), ("94G09", "18 Place Pierre Semard", "01 43 89 26 93")):
        sec = data["sectors"][code]
        first = sec["st"][0]
        assert first["g"].startswith("sante-fr-") and first["a"].startswith(addr) and phone in first["p"], code
        assert first["g"] in data["guides"] and sec["d"] == code[:2], code
    cattp = [s["p"] for s in data["sectors"]["92G07"]["st"] if "Commandant Lamy" in s["a"]]
    assert cattp == [["01 41 16 97 27"]]


def test_mgen_pages_replace_the_guide(data: dict) -> None:
    """The MGEN centre pages ("replace") are the sources of 92G08 and 92G11:
    each lists its ambulatory centre, then the ESM hospitalisation site they
    share, and the 2018 guide units (2 rue du Lac CMP, Neuilly CATTP) are gone."""
    for code, addr, phone in (("92G08", "40 rue du Pont", "01 83 75 75 50"), ("92G11", "18 bd de l’Hôpital Stell", "01 85 01 64 00")):
        sec = data["sectors"][code]
        assert sec["g"].startswith("mgen-centre-ambulatoire-"), code
        assert [(s["a"].split(",")[0], s["p"], s.get("g")) for s in sec["st"]] == [
            (addr, [phone], None), ("2", ["01 41 39 29 00"], "mgen-esm-rueil-neuilly")], code


def test_sante_fr_fiche_confirms_the_paimpol_leaflet(france: dict) -> None:
    """The appended Santé.fr fiche of 22G03 matches the CMP of the 2020 Bon
    Sauveur leaflet, which stays single and cites it, while Saint-Quay keeps
    its own leaflet (the full-time units appended after them are left out)."""
    st = [s for s in france["sectors"]["22G03"]["st"] if not is_hospital_unit(s["n"])]
    assert [(s["n"], s.get("g")) for s in st] == [("CMP (centre médico-psychologique) de Paimpol", "sante-fr-ch-bon-sauveur-cmp-adultes-paimpol-22g03"),
                                                 ("CMP (centre médico-psychologique) de Saint-Quay-Portrieux", "bon-sauveur-cmp-saint-quay")]


def test_replace_contacts_page_drops_old_guide_address(data: dict) -> None:
    """The psy-mondor contacts page (psy-mondor-contacts-2024, "replace") gives
    the 94G08 CMP at 1 allée Mozart with its phone, which the 2018 guide only
    mentioned as a 2019 move: the old avenue Charles de Gaulle CMP is gone."""
    g08 = data["sectors"]["94G08"]
    assert g08["g"] == "psy-mondor-contacts-2024"
    assert any("allée Mozart" in s["a"] and "01 49 81 38 70" in s["p"] for s in g08["st"])
    assert not any("Charles de Gaulle" in s["a"] for s in g08["st"])


def test_nantes_cmp_beaumanoir_covers_44g02(france: dict) -> None:
    """The CHU's CMP Jules Verne page sends Orvault and Couëron, the 44G02 towns
    outside Nantes, to CMP Beaumanoir, whose address is on the sector 1 page."""
    st = france["sectors"]["44G02"]["st"]
    assert st and st[0]["n"] == "CMP (centre médico-psychologique) Beaumanoir"
    assert "16 rue Lamoricière" in st[0]["a"] and "02 51 84 38 75" in st[0]["p"]


def test_sante_fr_fiche_heads_the_fecamp_sector(france: dict) -> None:
    """76G10 was FINESS alone: the Fécamp CMP fiche (same phone as FINESS)
    comes first and is placed on its street."""
    sec = france["sectors"]["76G10"]
    st = sec["st"]
    assert sec["g"] == "sante-fr-cmp-adultes-fecamp-76g10" and "g" not in st[0]
    assert st[0]["p"] == ["02 35 28 64 40"]
    assert st[0]["ll"]


def test_guides_are_sorted(data: dict, france: dict) -> None:
    """The sources are written sorted by key: the files must not change with
    the order the source tables (data/sources/, data/transcribed-cmps/) are
    read in."""
    for d in (data, france):
        assert list(d["guides"]) == sorted(d["guides"])
