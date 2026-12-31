"""
CMPs of the sectors from regional documents: the Hauts-de-France arrêté
and annuaire (add_hdf), the sector documents of the other departments
(add_cmps) and the transcribed CMPs with their first/replace/append and
FINESS rules (add_sector_cmps).
"""

from __future__ import annotations

import re
from pathlib import Path

from loguru import logger

from anap_parser import SOURCE_KEYS
from departments import sector_dept
from pdf_fonts import open_pdf
from hdf_parser import ARRETE_INSEE, ARRETE_OBSOLETE, CMP_ONLY_DEPTS, HDF_DEPTS, PHONE_NUMBER, ArreteRow, Cmp, cmp_structures, parse_annuaire, parse_arrete
from pdf_sources import PDF_SOURCES, guide_entry, source_path
from regnier_parser import DEPT as REGNIER_DEPT, parse_regnier
from marchant_parser import DEPT as MARCHANT_DEPT, TOULOUSE_INSEE, parse_marchant
from structure_names import is_cmp_name
from finess_parser import FINESS_SOURCE, REPORTED, read_finess, read_note_table, read_notes, same_structure, unmatched_notes, attach as attach_finess
from transcribed_cmps import read_transcribed_cmps
from commune_checks import renumber_issues
from issues import area_overlaps, cmp_gaps
from paths import FINESS_FILE, FINESS_NOTES_FILE, STRUCTURE_NOTES_FILE
from source_files import check_pdf
from guide_entries import CommuneTable


def add_hdf(*, table: CommuneTable, sectors: dict[str, dict], guides: dict[str, dict]) -> None:
    """
    Add the Hauts-de-France departments of HDF_DEPTS to the data.

    The communes come from the arrêté (one adult and one child row each),
    the structures of a sector from the CMPs of the F2RSM annuaire. Unlike
    the Psycom guides there is no street index and no intersector unit.

    Parameters
    ----------
    table : CommuneTable
        Communes of the data file, whose HdF entries get their parts.
    sectors : dict[str, dict]
        Sector entries, completed in place, e.g. "60G02" ->
        ``{"d": "60", "g": "f2rsm-cmp", "page": 18, "att": "Établissement
        désigné : EPSM de l'Oise", "own": True, "shared": [], "st": [{"n":
        "CMP adultes Séraphine", "a": "34, rue Pierre Budin, 60240
        Chaumont-en-Vexin", "p": ["03 44 49 01 82"]}]}``.
    guides : dict[str, dict]
        Sources of the data file, completed with the arrêté and the
        annuaire.
    """
    for key in ("hdf-arrete", "f2rsm-cmp"):
        guides[key] = guide_entry(key)
    depts = set(HDF_DEPTS)
    rows = parse_arrete(open_pdf(source_path("hdf-arrete")), depts)
    cmps = parse_annuaire(open_pdf(source_path("f2rsm-cmp")), depts)
    logger.info(f"HdF {sorted(depts)}: {len(rows)} arrêté rows, {len(cmps)} CMPs")

    # Sectors: every code of the arrêté, with the CMPs of the annuaire. The
    # source page is the one of the first CMP (the "Fiche secteur" link of
    # the app); a sector without CMP points at the arrêté instead and fails
    # tests/test_data.py (no phone), as a Psycom sector without block would.
    by_code: dict[str, list] = {}
    for c in cmps:
        by_code.setdefault(c.code, []).append(c)
    for r in rows:
        if r.code in sectors:
            continue
        found = by_code.get(r.code, [])
        if not found:
            logger.warning(f"HdF: no CMP in the annuaire for sector {r.code}")
        sectors[r.code] = {
            "d": sector_dept(r.code),
            "g": "f2rsm-cmp" if found else "hdf-arrete",
            "page": found[0].page if found else r.page,
            "att": f"Établissement désigné : {r.etab}",
            "own": True,
            "shared": [],
            "st": cmp_structures(found),
        }
    unknown = sorted(set(by_code) - set(sectors))
    if unknown:
        logger.warning(f"HdF: CMPs of sectors absent from the arrêté: {unknown}")

    # Communes: the arrêté lists each one once per kind ("G" adult, "I"
    # child), on different pages. One part per commune, as for an unsplit
    # commune of a Psycom guide. The part label is the official name: the
    # arrêté sometimes prints an older one (see ARRETE_INSEE).
    by_insee: dict[str, dict[str, ArreteRow]] = {}
    for r in rows:
        by_insee.setdefault(r.insee, {})[r.code[2]] = r
    used: set[str] = set()
    for entry in table.entries:
        if entry["d"] not in depts:
            continue
        insee = ARRETE_INSEE.get(entry["insee"], entry["insee"])
        kinds = by_insee.get(insee, {})
        adult, child = kinds.get("G"), kinds.get("I")
        # Marked as used even when incomplete, so the warning below only
        # lists arrêté codes that match no official commune at all.
        used.add(insee)
        if adult is None or child is None:
            # A part needs both sectors (the UI shows them side by side), so
            # the commune stays without parts, like a commune missing from a
            # Psycom index (Hargicourt, 02370, has no adult row).
            logger.warning(f"HdF: {entry['name']} ({insee}) lacks an adult or a child row in the arrêté")
            continue
        entry["g"] = "hdf-arrete"
        entry["parts"].append({"label": entry["name"], "part": "", "a": adult.code, "c": child.code, "page": adult.page, "pc": child.page})
    unused = sorted(set(by_insee) - used - set(ARRETE_OBSOLETE))
    if unused:
        logger.warning(f"HdF: arrêté communes unknown to geo.api: {unused}")


def add_cmps(
    *,
    sectors: dict[str, dict],
    codes: set[str],
    guides: dict[str, dict],
    key: str,
    depts: set[str],
    cmps: list[Cmp],
    guide: dict[str, str] | None = None,
    gaps: bool = True,
) -> list[dict]:
    """
    Give the ANAP sectors of some departments the CMPs of a regional
    document: the F2RSM annuaire for the Nord, the Pas-de-Calais and the
    Somme (hdf_parser.CMP_ONLY_DEPTS), the CH Guillaume Régnier leaflet for
    the Ille-et-Vilaine (regnier_parser.py), the CH Gérard Marchant one for
    the Toulouse adult sectors (marchant_parser.py), the CMPs transcribed
    from hospital web pages and small PDFs (transcribed_cmps.py). Also FINESS
    (finess_parser.py), for the sectors none of these gives a CMP to.

    The communes stay those of the ANAP map (see hdf_parser.CMP_ONLY_DEPTS
    for why the arrêté is not used in the Nord); only the sectors change: a
    sector with CMPs gets them as structures and cites the document page of
    the first one ("g": key, "page": a PDF page), exactly like an Oise
    sector, so the app links its "Fiche secteur" to the PDF. Its "att" (the
    établissement named by ANAP) is kept. A sector without CMP stays an ANAP
    one (link to the map, no structure).

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries, completed in place, e.g. "59I13" -> ``{"d": "59",
        "g": "f2rsm-cmp", "page": 38, "att": "Établissement désigné : ...",
        "own": True, "shared": [], "st": [{"n": "CMP infanto-juvénile", "a":
        "304, avenue Alfred Motte, 59100 Roubaix", "p": ["03 20 75 09
        81"]}, ...]}``.
    codes : set[str]
        Codes of the ANAP sectors (add_anap's result): only those are
        changed, never a sector of the Oise or the Aisne.
    guides : dict[str, dict]
        Sources of the data file, completed with the document.
    key : str
        Key of the document in pdf_sources.PDF_SOURCES, e.g. "ghr-cmp".
    depts : set[str]
        Departments whose ANAP sectors take their CMPs from the document.
    cmps : list[Cmp]
        CMPs read from the document, in page order.
    guide : dict[str, str] | None
        Entry of the source in `guides`; by default the PDF_SOURCES one of
        `key` (pdf_sources.guide_entry).
    gaps : bool
        Whether to report the gaps: not for FINESS, which has no CMP for
        hundreds of sectors and does not claim to.

    Returns
    -------
    list[dict]
        Issues for the gaps between the document and the map
        (issues.cmp_gaps): sectors without CMP, CMPs of unknown sectors.
    """
    guides[key] = guide or guide_entry(key)
    by_code: dict[str, list[Cmp]] = {}
    for c in cmps:
        by_code.setdefault(c.code, []).append(c)
    targets = sorted(c for c in codes if sectors[c]["d"] in depts)
    for code in targets:
        found = by_code.get(code)
        if found:
            sectors[code].update(g=key, page=found[0].page, st=cmp_structures(found))
    # Expected (tests/test_france.py): the F2RSM annuaire of February 2025
    # has no CMP for 59G17
    # and 80G08; the Régnier leaflet has the adolescent
    # intersector I09 and none of the sectors of the Saint-Malo and Redon
    # hospitals (35G01, 35G02, 35G11, 35I01); the Marchant leaflet only has
    # the adult sectors (31I01-31I03 stay without CMP).
    without = [c for c in targets if c not in by_code]
    orphans = [c for c in cmps if c.code not in targets]
    logger.info(f"{key}: CMPs for {len(targets) - len(without)} of {len(targets)} ANAP sectors of {len(depts)} departments")
    if not gaps:
        return []
    if without or orphans:
        logger.warning(
            f"{key} {sorted(depts)}: ANAP sectors without CMP {without}, "
            f"CMPs of sectors unknown to ANAP {sorted({c.code for c in orphans})}"
        )
    return cmp_gaps(key=key, guides=guides, sectors=sectors, without=without, orphans=orphans)


# Note of a CMP whose source gives no phone, given the one of the FINESS
# unit at its address (append_structures).
FINESS_PHONE_NOTE = "Téléphone du répertoire FINESS, la source n’en donnant pas."


def append_structures(sectors: dict[str, dict], cmps: list[Cmp], key: str = "", first: bool = False) -> None:
    """
    Add CMPs to the structures a sector already has, matched with
    finess_parser.same_structure. Used for the FINESS units kept after a
    one-CMP page ("keep_finess"), for the documents that complete an older
    source rather than replace it ("append", the Santé.fr fiches of the
    Toulouse CMPs after the 2018 Marchant leaflet) and for the newer fiches
    of CMPs listed by an old Psycom guide ("first", the 92 and 94 guides of
    2018). The sector keeps its "g" and "page"; each added structure cites
    `key` in its own "g" (web/common.js structure) when given.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries, completed in place.
    cmps : list[Cmp]
        CMPs to add, each to the sector of its code, in document order.
    key : str
        Key in pdf_sources.PDF_SOURCES of their document, "" to cite none.
    first : bool
        Put the CMPs first, after those of the sources added before (a
        unit that is not a CMP, after the sector's CMPs when none precedes
        it), and
        drop the structures of the sector's own source they match, even at
        another number of the same street (the older copy of the same CMP;
        two fiches at one address both stay), keeping the "site" of the
        dropped copy (the 2021 Paris guide's « CMP Centre Eugène Millon »
        of CMP Javel, the GHU guide's « CMP Javel - Eugène Millon »);
        by default the others come last and a matched CMP stays where it
        is, citing `key` and gaining its phones (a newer page confirming
        a CMP of the older source).
        Without `key` (the FINESS units kept after a source), a FINESS CMP
        that moved (same_structure `moved`) and shares a phone is the
        source's CMP too: FINESS keeps the old address of many (CMP Ussel 8
        rue de Grammont, the CH page 28 avenue Jean Jaurès, same phone),
        while the CMP ados at 55 rue Michel Ange, Saint-Nazaire, another
        phone, is not the CMP enfants at 57.
        A source's CMP without a phone (a Santé.fr fiche that gives none)
        takes the phones of the FINESS unit at its address, said in its
        note (FINESS_PHONE_NOTE).
        The CMPs of one call are distinct structures: they only match the
        structures the sector had before it (the FINESS CMP Louis Becker and
        the perinatal CMP LAPS at 136 rue Louis Becker, Villeurbanne, both stay).

    Examples
    --------
    >>> sectors = {"69I04": {"st": [{"n": "CMP ITTAC", "a": "9 rue des Teinturiers 69100 Villeurbanne", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="69I04", name=n, address="136, rue Louis Becker, 69100 Villeurbanne", phones=[], page=0)
    ...                             for n in ("CMP Louis Becker", "CMP Laps")])
    >>> [s["n"] for s in sectors["69I04"]["st"]]
    ['CMP ITTAC', 'CMP Louis Becker', 'CMP Laps']
    >>> sectors = {"19G03": {"st": [{"n": "CMP adultes d'Ussel", "a": "28 Avenue Jean Jaurès 19200 Ussel", "p": ["05 55 72 46 00"]}]}}
    >>> append_structures(sectors, [Cmp(code="19G03", name="CMP Ussel", address="8, rue de Grammont, 19200 Ussel", phones=["05 55 72 46 00"], page=0)])
    >>> [s["n"] for s in sectors["19G03"]["st"]]
    ["CMP adultes d'Ussel"]
    >>> sectors = {"18G01": {"st": [{"n": "CMP adultes", "a": "7 route d'Amigny, 18300 Sancerre", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="18G01", name="CMP Sancerre", address="7, route d'Amigny, 18300 Sancerre", phones=["02 48 00 00 00"], page=0)])
    >>> sectors["18G01"]["st"]
    [{'n': 'CMP adultes', 'a': "7 route d'Amigny, 18300 Sancerre", 'p': ['02 48 00 00 00'], 'note': 'Téléphone du répertoire FINESS, la source n’en donnant pas.'}]
    >>> sectors = {"44I04": {"st": [{"n": "CMP enfants", "a": "57 rue Michel Ange 44606 Saint-Nazaire", "p": ["02 40 90 75 10"]}]}}
    >>> append_structures(sectors, [Cmp(code="44I04", name="CMP Ados", address="55, rue Michel Ange, 44606 Saint-Nazaire", phones=["02 40 22 05 90"], page=0)])
    >>> [s["n"] for s in sectors["44I04"]["st"]]
    ['CMP enfants', 'CMP Ados']
    >>> sectors = {"31G01": {"st": [{"n": "CMP Villa Albert", "a": "236 Route de Seysses, 31100 Toulouse", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="31G01", name="CMP de Muret", address="95 Rue de Louge, 31600 Muret", phones=[], page=0)],
    ...                   key="sante-fr-cmp-adulte-muret-31g01")
    >>> [(s["n"], s.get("g")) for s in sectors["31G01"]["st"]]
    [('CMP Villa Albert', None), ('CMP de Muret', 'sante-fr-cmp-adulte-muret-31g01')]
    >>> sectors = {"31G07": {"st": [{"n": "CMP La Grave - CHU", "a": "Place Lange, 31000 Toulouse", "p": ["05 61 77 79 00"]}]}}
    >>> append_structures(sectors, [Cmp(code="31G07", name="CMP La Grave", address="Pl lange, 31000 Toulouse",
    ...                                 phones=["05 61 77 79 00", "05 61 77 78 33"], page=0)], key="sante-fr-z")
    >>> sectors["31G07"]["st"]
    [{'n': 'CMP La Grave - CHU', 'a': 'Place Lange, 31000 Toulouse', 'p': ['05 61 77 79 00', '05 61 77 78 33'], 'g': 'sante-fr-z'}]
    >>> sectors = {"92G01": {"st": [{"n": "HDJ", "a": "7 rue Clara Zetkin, 92230 GENNEVILLIERS", "p": []},
    ...                             {"n": "CMP - Gennevilliers", "a": "29 rue Jean Jaurès, 92230 GENNEVILLIERS", "p": []}]}}
    >>> append_structures(sectors, [
    ...     Cmp(code="92G01", name="CMP de Gennevilliers", address="29 rue Jean Jaurès, 92230 Gennevilliers", phones=[], page=0),
    ...     Cmp(code="92G01", name="CMP de Villeneuve", address="1 rue X, 92390 Villeneuve-la-Garenne", phones=[], page=0),
    ... ], key="sante-fr-x", first=True)
    >>> [(s["n"], s.get("g")) for s in sectors["92G01"]["st"]]
    [('CMP de Gennevilliers', 'sante-fr-x'), ('CMP de Villeneuve', 'sante-fr-x'), ('HDJ', None)]
    >>> append_structures(sectors, [Cmp(code="92G01", name="CMP de Clichy", address="2 rue Y, 92110 Clichy", phones=[], page=0)], key="sante-fr-y", first=True)
    >>> [s["n"] for s in sectors["92G01"]["st"]]
    ['CMP de Gennevilliers', 'CMP de Villeneuve', 'CMP de Clichy', 'HDJ']
    >>> append_structures(sectors, [Cmp(code="92G01", name="CMP Unité du tout-petit", address="29 rue Jean Jaurès, 92230 Gennevilliers", phones=[], page=0)], key="sante-fr-z", first=True)
    >>> [s["n"] for s in sectors["92G01"]["st"]]
    ['CMP de Gennevilliers', 'CMP de Villeneuve', 'CMP de Clichy', 'CMP Unité du tout-petit', 'HDJ']
    >>> sectors = {"78G04": {"st": [{"n": "CMP Conflans", "a": "12 avenue Carnot, 78700 Conflans-Sainte-Honorine", "p": []},
    ...                             {"n": "HDJ Conflans", "a": "12 avenue Carnot, 78700 Conflans-Sainte-Honorine", "p": []}]}}
    >>> append_structures(sectors, [Cmp(code="78G04", name="UPS secteur IV", address="10 rue du Champ Gaillard, 78300 Poissy", phones=[], page=0)], key="sante-fr-u", first=True)
    >>> [s["n"] for s in sectors["78G04"]["st"]]
    ['CMP Conflans', 'UPS secteur IV', 'HDJ Conflans']
    >>> sectors = {"75G16": {"st": [{"n": "CMP Javel", "a": "3-5, rue Eugène Millon, 75015 Paris", "p": [], "site": "CMP Centre Eugène Millon"}]}}
    >>> append_structures(sectors, [Cmp(code="75G16", name="CMP Javel", address="3-5 rue Eugène Millon, 75015 Paris", phones=[], page=0)], key="ghu", first=True)
    >>> sectors["75G16"]["st"]
    [{'n': 'CMP Javel', 'a': '3-5 rue Eugène Millon, 75015 Paris', 'p': [], 'g': 'ghu', 'site': 'CMP Centre Eugène Millon'}]
    """
    added: set[int] = set()
    for cmp in cmps:
        st = sectors[cmp.code]["st"]
        same = [s for s in st if not (first and "g" in s) and id(s) not in added
                and any(same_structure(cmp, Cmp(code=cmp.code, name=s["n"], address=s["a"], phones=s.get("p", []), page=0), moved=m)
                        for m in {first, first or not (key or set(cmp.phones).isdisjoint(s.get("p", [])))})]
        new = [{**s, **({"g": key} if key else {})} for s in cmp_structures([cmp])]
        added.update(id(s) for s in new)
        if first:
            for site in [s["site"] for s in same if "site" in s][:1]:
                for s in new:
                    s.setdefault("site", site)
            kept = [s for s in st if s not in same]
            i = next((n for n, s in enumerate(kept) if "g" not in s), len(kept))
            if not any(is_cmp_name(s["n"]) for s in new + kept[:i]):
                # A unit that is not a CMP would come first (the UPS of
                # 78G04): it goes after the sector's CMPs, which stay its
                # first contact.
                i = next((n for n, s in enumerate(kept) if n >= i and "g" not in s and not is_cmp_name(s["n"])), len(kept))
            st[:] = kept[:i] + new + kept[i:]
        elif not same:
            st += new
        elif key:
            for s in same:
                s["g"] = key
                s["p"] = s["p"] + [p for p in cmp.phones if p not in s["p"]]
        else:
            for s in same:
                if not s["p"] and cmp.phones:
                    s["p"] = cmp.phones
                    s["note"] = " ".join(filter(None, [s.get("note"), FINESS_PHONE_NOTE]))


def drop_structures(sectors: dict[str, dict], drops: dict[str, list[str]]) -> None:
    """
    Remove the structures a newer page shows closed or merged (the "drops"
    of a source, pdf_sources.py) from their sector: the 2018 92 guide's
    « CMP Petit Nanterre », gone from the CH de Nanterre page that lists
    one CMP for 92G10. A name that matches no structure fails the build,
    so an entry cannot go stale unseen.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries, changed in place.
    drops : dict[str, list[str]]
        Names of the structures to remove, by sector code.

    Examples
    --------
    >>> sectors = {"92G10": {"st": [{"n": "CMP Vieux Pont"}, {"n": "CMP Petit Nanterre"}]}}
    >>> drop_structures(sectors, {"92G10": ["CMP Petit Nanterre"]})
    >>> sectors["92G10"]["st"]
    [{'n': 'CMP Vieux Pont'}]
    >>> drop_structures(sectors, {"92G10": ["CMP Petit Nanterre"]})
    Traceback (most recent call last):
    ...
    ValueError: 92G10 has no structure 'CMP Petit Nanterre' to drop
    """
    for code, names in drops.items():
        st = sectors[code]["st"]
        for name in names:
            if not any(s["n"] == name for s in st):
                raise ValueError(f"{code} has no structure {name!r} to drop")
            st[:] = [s for s in st if s["n"] != name]


def placed_elsewhere(sectors: dict[str, dict], cmps: list[Cmp]) -> list[Cmp]:
    """
    The FINESS CMPs (attach_finess) a document does not already list in
    another sector of the same department and age: the document's sector
    beats the one psymap deduces from the commune of the unit, which is the
    ANAP sector before the documents followed over the map
    (commune_follow.follow). The CH de Novillars guides put the CMP of
    Maîche in its Pôle B (25G02), while the ANAP map gives the commune
    to 25G07: FINESS must not list it again in 25G07.

    Examples
    --------
    >>> sectors = {"25G02": {"d": "25", "st": [{"n": "CMP Maîche", "a": "5, rue des Boutons d'Or - 25120 MAICHE", "p": []}]},
    ...            "25G07": {"d": "25", "st": []}, "25I01": {"d": "25", "st": []}}
    >>> unit = lambda code: Cmp(code=code, name="CMP Adultes Maiche", address="5, rue des Boutons d'Or, 25120 Maîche", phones=[], page=0)
    >>> [c.code for c in placed_elsewhere(sectors, [unit("25G07"), unit("25I01")])]
    ['25I01']
    """
    def listed(cmp: Cmp) -> bool:
        return any(
            same_structure(cmp, Cmp(code=code, name=s["n"], address=s["a"], phones=s.get("p", []), page=0))
            for code, sector in sectors.items()
            if code != cmp.code and code[2] == cmp.code[2] and sector["d"] == sectors[cmp.code]["d"]
            for s in sector["st"]
        )

    return [c for c in cmps if not listed(c)]


def transcribed_targets(key: str, cmps: list[Cmp], sectors: dict[str, dict], codes: set[str]) -> set[str]:
    """
    The sectors the transcribed CMPs grouped under `key`
    (read_transcribed_cmps) go to in add_sector_cmps: those of the build
    outside the ANAP ones for a "first" source (a newer page put ahead of
    a Psycom guide line), every sector of the build for a "replace" one,
    only the ANAP sectors otherwise.

    Parameters
    ----------
    key : str
        PDF_SOURCES key of the group.
    cmps : list[Cmp]
        Its CMPs.
    sectors : dict[str, dict]
        Sectors of the build by code.
    codes : set[str]
        The codes of the ANAP sectors.

    Returns
    -------
    set[str]
        Sector codes, e.g. ``{"62I03"}``.
    """
    listed = {c.code for c in cmps} & set(sectors)
    if PDF_SOURCES[key].get("first"):
        return listed - codes
    return listed if PDF_SOURCES[key].get("replace") else listed & codes


def unreached_cmps(transcribed: dict[str, list[Cmp]], sectors: dict[str, dict], codes: set[str]) -> list[str]:
    """
    The transcribed CMPs add_sector_cmps leaves out because their group
    targets no sector of theirs (transcribed_targets): an f2rsm-cmp row of
    an Aisne or Oise sector, which only a "replace" page of the sector
    brings in, or a row of a sector unknown to the build. The build warns
    about them.

    >>> cmp = Cmp(code="02I03", name="CMP infanto-juvénile", address="2 route de Besny, 02000 Laon", phones=[])
    >>> sectors = {"02I03": {}, "62I03": {}}
    >>> unreached_cmps({"f2rsm-cmp": [cmp, Cmp(code="62I03", name="CMP", address="", phones=[])]}, sectors, {"62I03"})
    ["f2rsm-cmp 02I03 'CMP infanto-juvénile'"]

    Parameters
    ----------
    transcribed : dict[str, list[Cmp]]
        read_transcribed_cmps.
    sectors : dict[str, dict]
        Sectors of the build by code.
    codes : set[str]
        The codes of the ANAP sectors.

    Returns
    -------
    list[str]
        "key code 'name'" of each CMP left out.
    """
    return [
        f"{key} {c.code} {c.name!r}"
        for key, cmps in transcribed.items()
        for c in cmps
        if c.code not in transcribed_targets(key, cmps, sectors, codes)
    ]


def add_sector_cmps(
    *, sectors: dict[str, dict], codes: set[str], guides: dict[str, dict], entries: list[dict], renumbered: list, doc: dict, moves: dict
) -> tuple[list[dict], list]:
    """
    Give the ANAP sectors their CMPs, document by document, from the most
    precise down to FINESS, and list the gaps between each document and the
    map as issues.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sectors of the build by code, their "st" (structures) and "g"
        (source) changed in place.
    codes : set[str]
        The codes of the ANAP sectors (add_anap, add_dom).
    guides : dict[str, dict]
        "guides" of the data file, given the documents used.
    entries : list[dict]
        Commune entries (CommuneTable.entries).
    renumbered : list
        The ANAP rows anap_parser.renumber_rows moved, for their issues.
    doc : dict
        The arrêté of the Nord, Pas-de-Calais and Somme (arrete_doc).
    moves : dict
        anap_parser.read_moves.

    Returns
    -------
    tuple[list[dict], list]
        The issues (issues.py), e.g. ``[{"kind": "cmp-gap", "d": "59",
        ...}]``, and the FINESS rows (read_finess), also used by
        finess_unlisted.
    """
    # The CMPs of some ANAP sectors, from regional documents (add_cmps),
    # whose gaps with the map are the first issues: discrepancies shown with
    # the results and on the status page (issues.py).
    issues = add_cmps(
        sectors=sectors,
        codes=codes,
        guides=guides,
        key="f2rsm-cmp",
        depts=set(CMP_ONLY_DEPTS),
        cmps=parse_annuaire(open_pdf(source_path("f2rsm-cmp")), set(CMP_ONLY_DEPTS)),
    )
    issues += renumber_issues(
        moved=renumbered,
        doc=doc,
        keys=["hdf-arrete", "f2rsm-cmp"],
        sectors=sectors,
        guides=guides,
        names={e["insee"]: e["name"] for e in entries},
        moves=moves,
    )
    issues += add_cmps(
        sectors=sectors,
        codes=codes,
        guides=guides,
        key="ghr-cmp",
        depts={REGNIER_DEPT},
        cmps=parse_regnier(open_pdf(source_path("ghr-cmp"))),
    )
    marchant = parse_marchant(open_pdf(source_path("chgm-cmp")))
    issues += add_cmps(
        sectors=sectors,
        codes=codes,
        guides=guides,
        key="chgm-cmp",
        depts={MARCHANT_DEPT},
        cmps=marchant,
    )
    # The 5 Toulouse quartiers the Marchant leaflet lists under two sectors.
    issues += area_overlaps(cmps=marchant, key="chgm-cmp", insee=TOULOUSE_INSEE)
    # The CMPs transcribed by hand (transcribed_cmps.py): only the sectors a
    # document lists are its targets, the others of the department
    # keep FINESS (EPSAN: 67G01-67G08, not the HUS and Erstein sectors).
    # A document marked "append" (pdf_sources.py) completes the structures
    # of an older source instead: the sector keeps citing that one. One
    # marked "first" puts its CMP ahead of the older copy in a Psycom guide
    # sector (the 92 and 94 guides of 2018). One marked "replace" is the
    # sector's source even in Île-de-France: the sector pages of the GHT Psy
    # Sud Paris (2025-2026) supersede the 2018 guides and Santé.fr fiches.
    # A page showing a guide structure closed or merged names it under
    # "drops" (pdf_sources.py). No record cites it, so it stays out of the
    # data file: its entry in data/sources is the evidence.
    for source in [s for s in PDF_SOURCES.values() if "drops" in s]:
        drop_structures(sectors, source["drops"])
    # The "append" documents go last: a key first met in another
    # department's file (the CH Esquirol guide, cited in 23.csv before
    # 87.csv) would otherwise be wiped from a sector whose own source comes
    # later (87I01 and its ITARD page).
    transcribed = read_transcribed_cmps()
    if ignored := unreached_cmps(transcribed, sectors, codes):
        logger.warning(f"transcribed CMPs reaching no sector of their source, left out: {ignored}")
    for key in sorted(transcribed, key=lambda k: bool(PDF_SOURCES[k].get("append"))):
        cmps = transcribed[key]
        listed = transcribed_targets(key, cmps, sectors, codes)
        if PDF_SOURCES[key].get("first"):
            guides[key] = guide_entry(key)
            append_structures(sectors, [c for c in cmps if c.code in listed], key, first=True)
            continue
        if PDF_SOURCES[key].get("append"):
            guides[key] = guide_entry(key)
            append_structures(sectors, [c for c in cmps if c.code in listed], key)
            continue
        issues += add_cmps(
            sectors=sectors,
            codes=listed,
            guides=guides,
            key=key,
            depts={sectors[c]["d"] for c in listed},
            cmps=cmps,
        )
        # The CMPs of other pages grouped under this one cite their own.
        guides |= {c.source: guide_entry(c.source) for c in cmps if c.source}
    # Last, the CMPs FINESS gives the ANAP sectors still without one: a
    # deduction (finess_parser.py), below every document above. The
    # extract is checked like the ANAP one.
    check_pdf(path=FINESS_FILE, expected=FINESS_SOURCE["sha256"], label="FINESS")
    finess_rows = read_finess(FINESS_FILE)
    notes = read_notes(FINESS_NOTES_FILE)
    open_codes = {c for c in codes if not sectors[c]["st"]}
    add_cmps(
        sectors=sectors,
        codes=open_codes,
        guides=guides,
        key="finess",
        depts={sectors[c]["d"] for c in open_codes},
        cmps=placed_elsewhere(sectors, attach_finess(finess_rows, entries, open_codes, notes)),
        guide={k: FINESS_SOURCE[k] for k in SOURCE_KEYS},
        gaps=False,
    )
    # The sectors whose source gives one structure only ("keep_finess", a
    # Santé.fr page of one CMP) keep their other FINESS units after it.
    kept = {c for c in codes if PDF_SOURCES.get(sectors[c]["g"], {}).get("keep_finess")}
    append_structures(sectors, placed_elsewhere(sectors, attach_finess(finess_rows, entries, kept, notes)))
    if lost := unmatched_notes(sectors, notes):
        raise ValueError(f"{FINESS_NOTES_FILE.name}: no unit shown for {', '.join(lost)}")
    return issues, finess_rows


def read_structure_notes(path: Path = STRUCTURE_NOTES_FILE) -> dict[tuple[str, str, str], dict]:
    """
    The notes on structures with no row of their own to carry one (a
    Psycom guide or the F2RSM annuaire is their source,
    paths.STRUCTURE_NOTES_FILE): another official page gives an address or
    phone that the more recent displayed source does not. A row with phones
    is the other way round (the most recent official source wins): its page,
    newer than the displayed source, gives only the phones, no address, so
    it cannot be transcribed as a row of its own (data/transcribed-cmps);
    its phones replace those of the structure, which cites the page, and the
    note keeps the older ones (add_structure_notes). Phones reported to the
    maintainer by someone working there, with no public page, have the
    evidence_url finess_parser.REPORTED (« signalement »): they replace
    those of the structure, which keeps citing its source, and the note
    says who reported them and when (75G14, closed unit of Sainte-Anne).

    Parameters
    ----------
    path : Path
        CSV with the columns code, name, address (empty unless the sector
        has several structures of that name, e.g. the three « CMP
        infanto-juvénile » of 02I03), phones (separated by " / ", empty for
        a note alone), note, evidence_url (finess_parser.read_note_table);
        with phones, the evidence_url is the url of their source entry, or
        REPORTED.

    Returns
    -------
    dict[tuple[str, str, str], dict]
        Note, phones and source key (PDF_SOURCES, "" without phones or for
        reported ones) by
        (sector code, structure name, displayed address or ""), e.g.
        ``{("60G02", "CMP Mary Cassatt", ""): {"note": "La page du CHI Isarien (2023) donne le 2 bis rue
        du 8 mai 1945.", "phones": [], "source": ""}, ("77G09", "CATTG
        COULOMMIERS - GHEF", ""): {"note": "Le guide (2025) donne le 01 64 65 73
        35.", "phones": ["01 64 65 38 74"], "source":
        "ghef-psychiatrie-adulte-page-77g09"}}``.

    Raises
    ------
    ValueError
        As read_note_table, and on a phone not written like 01 23 45 67 89
        or one whose evidence_url is not the url of a single source entry,
        and on a REPORTED row without phones (a note alone needs a page).
    """
    out: dict[tuple[str, str, str], dict] = {}
    for key, row in read_note_table(path, ("code", "name"), optional=("address",), reported=True).items():
        phones = [p.strip() for p in row["phones"].split(" / ") if p.strip()]
        if row["evidence_url"] == REPORTED:
            sources = [""] if phones else []
        else:
            sources = [k for k, s in PDF_SOURCES.items() if s.get("url") == row["evidence_url"]] if phones else [""]
        if not all(re.fullmatch(PHONE_NUMBER, p) for p in phones) or len(sources) != 1:
            raise ValueError(f"{path.name}: {key} needs phones like 01 23 45 67 89 and an evidence_url of one source entry (or {REPORTED!r} with phones)")
        out[key] = {"note": row["note"], "phones": phones, "source": sources[0]}  # type: ignore[index]
    return out


def add_structure_notes(sectors: dict[str, dict], units: list[dict], notes: dict[tuple[str, str, str], dict]) -> list[str]:
    """
    Add each note of read_structure_notes to the one structure of its
    sector with its name (and address, when given), after the note it has. A note with phones also
    gives them to that structure and to its copies (its "k",
    identity.assign_identities: the 77G09 CATTG Coulommiers is printed in
    77G10 and in an intersector list too), each citing their page ("g",
    unchanged for reported phones, whose note is the source) and given the
    note, which must quote every phone they replace: the older value stays
    visible. Run after assign_identities, which groups the
    copies by their printed phones.

    Parameters
    ----------
    sectors : dict[str, dict]
        Sectors of the build by code, their structures changed in place.
    units : list[dict]
        Units of the build, the copies of their structures changed in place.
    notes : dict[tuple[str, str, str], dict]
        read_structure_notes.

    Returns
    -------
    list[str]
        The notes naming no structure or several, or not quoting a phone
        they replace, for the build to refuse: a renamed structure must not
        lose its note silently.

    Examples
    --------
    >>> sectors = {"78I02": {"st": [{"n": "HDJ", "p": [], "note": "Ados."}, {"n": "CMP", "a": "1 rue A", "p": []}, {"n": "CMP", "a": "2 rue B", "p": []}]}}
    >>> note = {"note": "x", "phones": [], "source": ""}
    >>> add_structure_notes(sectors, [], {("78I02", "HDJ", ""): {**note, "note": "Le livret donne le 37."}, ("78I02", "CMP", ""): note, ("78I03", "HDJ", ""): note})
    ["78I02 'CMP'", "78I03 'HDJ'"]
    >>> sectors["78I02"]["st"][0]["note"]
    'Ados. Le livret donne le 37.'
    >>> add_structure_notes(sectors, [], {("78I02", "CMP", "2 rue B"): {**note, "note": "La page donne le 3 rue C."}, ("78I02", "CMP", "9 rue Z"): note})
    ["78I02 'CMP' at '9 rue Z'"]
    >>> sectors["78I02"]["st"][2]["note"]
    'La page donne le 3 rue C.'
    >>> sectors = {"77G09": {"st": [{"n": "CATTG", "p": ["01 64 65 73 35"], "k": 3}]}}
    >>> units = [{"st": [{"n": "CATTG", "p": ["01 64 65 73 35"], "k": 3}]}]
    >>> newer = {"phones": ["01 64 65 38 74"], "source": "ghef-page"}
    >>> add_structure_notes(sectors, units, {("77G09", "CATTG", ""): {**newer, "note": "Le guide donne le 01 64 75 38 74."}})
    ["77G09 'CATTG' (note without 01 64 65 73 35)"]
    >>> add_structure_notes(sectors, units, {("77G09", "CATTG", ""): {**newer, "note": "Le guide donne le 01 64 65 73 35."}})
    []
    >>> units[0]["st"][0]
    {'n': 'CATTG', 'p': ['01 64 65 38 74'], 'k': 3, 'g': 'ghef-page', 'note': 'Le guide donne le 01 64 65 73 35.'}
    >>> sectors = {"75G14": {"st": [{"n": "Unité protégée", "p": ["01 45 65 97 98"], "g": "ghu-guide"}]}}
    >>> add_structure_notes(sectors, [], {("75G14", "Unité protégée", ""): {"phones": ["01 45 65 88 66"], "source": "", "note": "Numéro signalé ; le guide donne le 01 45 65 97 98."}})
    []
    >>> sectors["75G14"]["st"][0]
    {'n': 'Unité protégée', 'p': ['01 45 65 88 66'], 'g': 'ghu-guide', 'note': 'Numéro signalé ; le guide donne le 01 45 65 97 98.'}
    """
    copies: dict[int, list[dict]] = {}
    for record in [*sectors.values(), *units]:
        for s in record.get("st", []):
            if "k" in s:
                copies.setdefault(s["k"], []).append(s)
    refused = []
    for (code, name, address), row in notes.items():
        found = [s for s in sectors.get(code, {}).get("st", []) if s["n"] == name and address in ("", s.get("a"))]
        if len(found) != 1:
            refused.append(f"{code} {name!r}" + (f" at {address!r}" if address else ""))
            continue
        targets = copies.get(found[0].get("k"), found) if row["phones"] else found
        replaced = {p for s in targets for p in s["p"]} - set(row["phones"]) if row["phones"] else set()
        if unquoted := sorted(p for p in replaced if p not in row["note"]):
            refused.append(f"{code} {name!r} (note without {', '.join(unquoted)})")
            continue
        for s in targets:
            if row["phones"]:
                s["p"] = list(row["phones"])
            if row["source"]:
                s["g"] = row["source"]
            s["note"] = f"{s.get('note', '')} {row['note']}".strip()
    return refused
