"""
Read the ANAP map of the psychiatric sectors of France (commune -> sectors).

The ANAP (Agence nationale de la performance sanitaire et médico-sociale)
publishes a Tableau map, "Zones d'intervention en psychiatrie", giving for
each commune of France its adult ("G") and child ("I") sector and the
établissement désigné of each. fetch_anap.py extracts it once into
data/anap-zones.csv (versioned), so a build needs neither Tableau nor the
network for it; this module reads that CSV.

Every record built from it can be checked online, like the "#page=N" links
of the PDFs: the map accepts a commune filter in its URL, e.g.

    https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention?Code%20INSEE=01001&:showVizHome=no

shows L'Abergement-Clémenciat with its sectors 01G02 / 01I01. The source
entry ANAP_SOURCE therefore carries a "link" template ("{}" replaced by the
INSEE code) and an "at" text template, used by the app (web/common.js
sourceLink) and the Markdown pages (llm_pages.py source_link) instead of
"<url>#page=N". The "page" of an ANAP record is that INSEE code:

- a commune part: the INSEE code of its ANAP row (the commune itself, or the
  former commune it comes from);
- a sector: the INSEE code of the first commune of the sector, whose map
  shows the sector code and its établissement. A filter on the sector code
  itself could not be checked (the Tableau server answered automated
  requests with a captcha), so the commune filter, which was checked, is
  used everywhere.

What the map does not give, and the app therefore cannot show for these
departments: the CMPs and their phone numbers (a sector has no structure,
only its établissement désigné) and the streets or quartiers of the communes
split between several sectors (Nice has 6 adult sectors: the app lists them
all and says the quartier decides).

Quirks of the data, handled here:

- names are upper case without apostrophes ("L ABERGEMENT-CLEMENCIAT") and
  a few have a broken "É" (U+0090, "NI\\x90VROZ"): the official name
  (geo.api.gouv.fr) is shown, the ANAP name only labels the parts of a
  commune split between sectors (clean_name);
- 1837 rows use the code of a commune merged since then: data/anap-insee-moves.csv
  (fetch_anap.py, from the INSEE moves file) gives the current commune, whose
  part is then labelled "ancienne commune X";
- the Ain adult sectors are sometimes written "01G04-Secteur Sud": only the
  code is kept (sector_code), so they merge with the rows written "01G04";
- code errors are corrected by CODE_FIXES (Saumur in 44G10 for 49G10,
  Marseille 4e and 10e with 13G01 and 13G04 swapped, Saint-Ségal) and
  SECTOR_SWAPS (Allier child sectors 03I02 and 03I03 swapped on all their
  communes); RESTORED_FIXES corrects the sectors a restored commune takes
  from its parent (Sendets).
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, replace
from pathlib import Path

from loguru import logger

from communes import normalize_name
from departments import sector_dept

# Source of the ANAP records, as stored in data["guides"]["anap"] (see
# build_data.py). "edition" is the publication date of the Tableau workbook
# the CSV was extracted from (fetch_anap.py logs it with the sha256 below):
# data.anap.fr calls that release "Version Novembre 2025", the workbook was
# republished on 2026-09-30.
ANAP_SOURCE: dict[str, str] = {
    "name": "carte ANAP des zones d'intervention en psychiatrie (mise à jour du 30/09/2026)",
    "title": "ANAP",
    "edition": "2026-09-30",
    "url": "https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention?:showVizHome=no",
    # "{}" is the INSEE code stored as the record's "page".
    "link": "https://public.tableau.com/views/CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention"
    "?Code%20INSEE={}&:showVizHome=no",
    "at": "carte filtrée sur la commune {}",
    # Wayback Machine copy of the unfiltered map ("archive" watch row of
    # pending-archive.local.md), linked whole: a filter cannot be applied to it.
    "archive": "https://web.archive.org/web/20261223015841/https://public.tableau.com/views/"
    "CarteZonesInterventionsPsychiatriquesANAP/Zonesintervention?:showVizHome=no",
    # SHA-256 of data/anap-zones.csv, checked by the build like the PDFs (a
    # new extraction must be reviewed: fetch_anap.py prints the new value).
    "sha256": "d5bc0ee0ae5cab5553a797d7500005a8436aa8cf492545f6d63d33c59e3f5517",
}

# Year of the sectorisation the map shows, older than its "edition": the
# sectors the hospitals reported around 2018, the Calvados re-zoned in 2019
# still on the old ones. A decisive document wins over the map only when
# newer (commune_follow.follow_documents).
ANAP_SECTORS_YEAR = 2018

# Keys of ANAP_SOURCE copied into the data file (the hash is build-only).
# The other sources with a link template (FINESS, BAN, street and commune
# tools) share them; "archive" is the ANAP map's own.
SOURCE_KEYS = ("name", "title", "edition", "url", "link", "at")

# "01G04", "2AI01", also at the start of "01G04-Secteur Sud".
SECTOR_CODE_RE = re.compile(r"^(\d[\dAB][GI]\d\d)\b")

# Sector codes the map gets wrong, as {(INSEE, code as written): code}.
# Saumur (49328) is given 44G10, a CH St Nazaire sector everywhere else,
# with CH Saumur as its établissement, whose sector is 49G10 for the other
# 34 communes. Marseille 4e (13204) and 10e (13210) have 13G01 and 13G04
# swapped: the AP-HM secteur centre page gives the 4e to sector 4 (Dr
# Chabannes) and the 10e to sector 1 (Pr Naudin), the Santé.fr fiche of
# the CMP Lafon of Dr Chabannes reads "secteur 13g04 4ème arrondissement"
# and the 2017 ARS guide puts the 10e in 13G01.
# Saint-Ségal (29263) has the child sector 29I01 of CHU Brest, while the
# EPSM Quimper leaflet of its child pole (December 2022, p. 4) maps it to
# the CMPI of Châteaulin, sector 29I04 (FHF directory), as do the EPSM
# commune search tool and the ARS Bretagne arrêté of April 2019 (EPSM
# sectors only). read_rows fails when a fix no longer matches the source.
CODE_FIXES: dict[tuple[str, str], str] = {
    ("49328", "44G10"): "49G10",
    ("13204", "13G01"): "13G04",
    ("13210", "13G04"): "13G01",
    ("29263", "29I01"): "29I04",
}

# Sector codes a restored commune (data/anap-insee-restored.csv) takes from
# its parent's rows that are wrong for it, as {(INSEE, parent code): code}.
# Sendets (64518) was part of Idron-Ousse-Sendets (64269, 64G03 on the
# map), but the DAC 64 page of the CMP of Garlin, the commune search tool
# of the CH des Pyrénées and the ARS Nouvelle-Aquitaine layer all give it
# 64G02, and the CH des Pyrénées page of the CMP Henri Duchêne lists Idron
# and Ousse without Sendets. add_anap fails when the parent's code of a
# restored commune no longer matches its fix.
RESTORED_FIXES: dict[tuple[str, str], str] = {("64518", "64G03"): "64G02"}

# Sector codes the map swaps on every commune, as {code as written: code}.
# The établissement column pairs each code with the right hospital (03I02
# CH de Vichy, 03I03 CH de Montluçon) but the communes around Montluçon get
# 03I02 and those around Vichy 03I03, while the seven Santé.fr fiches of the
# CH de Montluçon child units (CMP Montluçon, Commentry, Cosne-d'Allier...)
# all read 03i03. read_rows swaps the code and gives the row the
# établissement the map pairs with the new code.
SECTOR_SWAPS: dict[str, str] = {"03I02": "03I03", "03I03": "03I02"}

# Child sectors the map gives to communes that the newer official documents
# give to a sector absent from the map, as {map code: (official code,
# établissement)}. The Pas-de-Calais coast (Berck, Étaples, Montreuil): the
# map has 62I02 (Boulogne), while the ARS arrêté (December 2023) and the
# F2RSM CMP annuaire (February 2025) both have 62I08, with its CMPs at Berck
# and Étaples, all of the EPSM de Camiers. renumber_rows moves the rows the
# arrêté gives to the new code; the établissement is named as on the map
# (7 of the rows name CH Arras or EPSM St Venant, the arrêté IDAC de Camiers).
RENUMBERED: dict[str, tuple[str, str]] = {"62I02": ("62I08", "EPSM IDAC de Camiers")}

# Words kept in lower case by clean_name, unless first.
SMALL_WORDS = {"sur", "sous", "en", "le", "la", "les", "de", "du", "des", "aux", "au", "et", "lès", "lez", "d", "l"}


@dataclass
class AnapRow:
    """
    One row of data/anap-zones.csv.

    Attributes
    ----------
    insee : str
        INSEE code as written by ANAP, e.g. "01001" (may be a former commune).
    name : str
        Raw ANAP name, e.g. "L ABERGEMENT-CLEMENCIAT".
    adult, child : str
        Sector codes, e.g. "01G02", "01I01" (sector_code applied).
    adult_etab, child_etab : str
        Établissement désigné of each sector, e.g. "Centre Psychotherapeutique de l Ain".
    """

    insee: str
    name: str
    adult: str
    child: str
    adult_etab: str
    child_etab: str


def sector_code(raw: str) -> str | None:
    """
    The sector code of an ANAP cell, None when it is not a single code.

    Examples
    --------
    >>> sector_code("01G04-Secteur Sud")
    '01G04'
    >>> sector_code("2AI01")
    '2AI01'
    >>> sector_code("75G17 - 75G18") is None
    True
    """
    m = SECTOR_CODE_RE.match(raw)
    # "75G17 - 75G18" (Paris only, a group of sectors) matches its first
    # code: refused, since the commune would then miss the other ones.
    if m is None or " - " in raw:
        return None
    return m.group(1)


def clean_name(raw: str) -> str:
    """
    A readable form of an ANAP commune name.

    The apostrophes and most accents are lost in the source and cannot be
    restored, so this is only used when no official name fits (the parts of
    a commune split between sectors).

    Examples
    --------
    >>> clean_name("CHAVANNES-SUR-SURAN")
    'Chavannes-sur-Suran'
    >>> clean_name("NI\\x90VROZ")
    'Niévroz'
    >>> clean_name("LE PONT DE LA ROCHE")
    'Le Pont de la Roche'
    """
    name = raw.replace("\x90", "É").strip()
    # Split on spaces and hyphens, keeping them, to rebuild the same string.
    tokens = re.split(r"([ \-])", name)
    out = []
    for i, tok in enumerate(tokens):
        low = tok.lower()
        if i > 0 and low in SMALL_WORDS:
            out.append(low)
        else:
            out.append(tok[:1].upper() + tok[1:].lower())
    return "".join(out)


def swap_sectors(row: AnapRow, etabs: dict[str, str]) -> AnapRow:
    """
    Apply SECTOR_SWAPS to row, the établissement following the code.

    >>> r = AnapRow("03185", "MONTLUCON", "03G05", "03I02", "CH de Montlucon", "CH de Vichy")
    >>> swap_sectors(r, {"03I03": "CH de Montlucon"}).child_etab
    'CH de Montlucon'
    """

    def swap(code: str, etab: str) -> tuple[str, str]:
        return (SECTOR_SWAPS[code], etabs[SECTOR_SWAPS[code]]) if code in SECTOR_SWAPS else (code, etab)

    (adult, adult_etab), (child, child_etab) = swap(row.adult, row.adult_etab), swap(row.child, row.child_etab)
    return replace(row, adult=adult, child=child, adult_etab=adult_etab, child_etab=child_etab)


def renumber_rows(
    rows: list[AnapRow], official: dict[str, dict[str, list[tuple[str, int]]]], moves: dict[str, list[tuple[str, str]]]
) -> tuple[list[AnapRow], list[AnapRow]]:
    """
    Apply RENUMBERED: the child code of a row becomes the official one when
    the official document gives it to that commune, or to the commune it
    merged into (Canteleux, 62210, follows Bonnières, 62154).

    >>> rows = [AnapRow("62108", "BERCK", "62G01", "62I02", "x", "CH Arras"), AnapRow("62160", "BOULOGNE", "62G02", "62I02", "x", "y")]
    >>> out, moved = renumber_rows(rows, {"62108": {"c": [("62I08", 133)]}, "62160": {"c": [("62I02", 134)]}}, {})
    >>> [(r.child, r.child_etab) for r in out], [r.name for r in moved]
    ([('62I08', 'EPSM IDAC de Camiers'), ('62I02', 'y')], ['BERCK'])

    Parameters
    ----------
    rows : list[AnapRow]
        read_rows(ANAP_FILE).
    official : dict[str, dict[str, list[tuple[str, int]]]]
        INSEE -> kind -> [(sector code, page)], commune_documents.arrete_doc.
    moves : dict[str, list[tuple[str, str]]]
        read_moves(ANAP_MOVES_FILE).

    Returns
    -------
    tuple[list[AnapRow], list[AnapRow]]
        The rows, renumbered, and the original rows that were.
    """
    current = current_insee(moves)
    out, moved = [], []
    for r in rows:
        new = RENUMBERED.get(r.child)
        given = official.get(r.insee) or official.get(current.get(r.insee, ""), {})
        if new and new[0] in {code for code, _ in given.get("c", [])}:
            moved.append(r)
            r = replace(r, child=new[0], child_etab=new[1])
        out.append(r)
    return out, moved


def read_rows(path: Path) -> list[AnapRow]:
    """
    Read data/anap-zones.csv.

    Rows whose sector cell is not a single code are dropped with a warning
    (only Paris has such groups, and Paris comes from its Psycom guide).
    CODE_FIXES are applied; one matching no row raises ValueError. Then
    SECTOR_SWAPS, with the établissement of the new code.
    """
    out: list[AnapRow] = []
    unused = set(CODE_FIXES)
    etabs: dict[str, str] = {}  # établissement the map pairs with each code
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            adult, child = sector_code(r["Code Secteur Adulte"]), sector_code(r["Code Secteur Mineur"])
            if adult is None or child is None:
                if not r["Code INSEE"].startswith("75"):
                    logger.warning(f"ANAP: row {r['Code INSEE']} skipped, sectors {r['Code Secteur Adulte']!r} / {r['Code Secteur Mineur']!r}")
                continue
            fixed = []
            for code in (adult, child):
                key = (r["Code INSEE"], code)
                unused.discard(key)
                fixed.append(CODE_FIXES.get(key, code))
            adult, child = fixed
            etabs.setdefault(adult, r["Établissement Adulte"].strip())
            etabs.setdefault(child, r["Établissement Mineur"].strip())
            out.append(
                AnapRow(
                    insee=r["Code INSEE"],
                    name=r["Libellé Commune"],
                    adult=adult,
                    child=child,
                    adult_etab=r["Établissement Adulte"].strip(),
                    child_etab=r["Établissement Mineur"].strip(),
                )
            )
    if unused:
        raise ValueError(f"ANAP: CODE_FIXES matching no row of {path}: {sorted(unused)}")
    return [swap_sectors(r, etabs) for r in out]


def read_moves(path: Path) -> dict[str, list[tuple[str, str]]]:
    """
    Read data/anap-insee-moves.csv as {current INSEE: [(old INSEE, old name)]}.

    Examples
    --------
    The row "01039,01138,Béon" (Béon merged into Culoz-Béon) gives
    ``{"01138": [("01039", "Béon")], ...}``.
    """
    out: dict[str, list[tuple[str, str]]] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["new"], []).append((r["old"], r["name"]))
    return out


def read_restored(path: Path) -> dict[str, tuple[str, str]]:
    """
    Read data/anap-insee-restored.csv as {restored INSEE: (parent INSEE, parent name)}.

    Examples
    --------
    The row "31300,31483,Saint-Gaudens" (Lieoux, split back out of
    Saint-Gaudens in 2008) gives ``{"31300": ("31483", "Saint-Gaudens"), ...}``.
    """
    with path.open(encoding="utf-8", newline="") as f:
        return {r["restored"]: (r["parent"], r["name"]) for r in csv.DictReader(f)}


def current_insee(moves: dict[str, list[tuple[str, str]]]) -> dict[str, str]:
    """
    Invert read_moves: {old INSEE: current INSEE}.

    >>> current_insee({"01138": [("01039", "Béon")]})
    {'01039': '01138'}
    """
    return {old: new for new, olds in moves.items() for old, _ in olds}


def same_name(a: str, b: str) -> bool:
    """
    Whether two names are the same once the ANAP losses are ignored.

    Spaces are dropped too, because ANAP drops the apostrophes:
    "PONT DAIN" and "Pont-d'Ain" are the same name.

    Examples
    --------
    >>> same_name("PONT-DAIN", "Pont-d'Ain")
    True
    >>> same_name("CHAVANNES-SUR-SURAN", "Nivigne et Suran")
    False
    """
    return normalize_name(a.replace("\x90", "É")).replace(" ", "") == normalize_name(b).replace(" ", "")


def etab_text(etabs: list[str]) -> str:
    """
    The "att" line of a sector, from the établissements of its rows.

    A few codes have several établissements depending on the commune (63I01:
    CH Ambert, CH Thiers, CHU Clermont-Ferrand), all listed then.
    """
    uniq = sorted(set(etabs))
    if len(uniq) == 1:
        return f"Établissement désigné : {uniq[0]}"
    return f"Établissements désignés (selon la commune) : {', '.join(uniq)}"


def commune_parts(entry: dict, own: list[AnapRow], former: list[tuple[str, AnapRow]]) -> list[dict]:
    """
    The parts of an official commune from its ANAP rows.

    Parameters
    ----------
    entry : dict
        Commune entry of the data file (guide_entries.CommuneTable), for its
        official "name".
    own : list[AnapRow]
        Rows with the commune's own INSEE code. Several rows mean either
        communes déléguées sharing the code (named differently), or a city
        split between sectors (same name, e.g. 6 rows "NICE").
    former : list[tuple[str, AnapRow]]
        Rows of former communes merged into this one, with the INSEE name of
        the former commune, e.g. ("Béon", <row 01039>).

    Returns
    -------
    list[dict]
        Parts as in the data file, "page" being the INSEE code of the row,
        e.g. ``[{"label": "Culoz-Béon", "part": "", "a": "01G04", "c":
        "01I01", "page": "01138"}]``. One part per distinct sector pair, so
        a commune whose rows all agree is one plain part, like an unsplit
        commune of a Psycom guide.
    """
    official = entry["name"]
    parts: list[dict] = []
    # Own rows first, grouped by sector pair, in row order.
    groups: dict[tuple[str, str], list[AnapRow]] = {}
    for r in own:
        groups.setdefault((r.adult, r.child), []).append(r)
    for (a, c), rows in groups.items():
        # The only part, or a part with a row named like the commune itself,
        # is the commune proper (Nice: its 6 parts are all "Nice", ANAP does
        # not say which quartier goes where). The others are communes
        # déléguées, labelled with their ANAP names.
        if len(groups) == 1 or any(same_name(r.name, official) for r in rows):
            part, label = "", official
        else:
            part = ", ".join(sorted({clean_name(r.name) for r in rows}))
            label = f"{official} ({part})"
        parts.append({"label": label, "part": part, "a": a, "c": c, "page": rows[0].insee})
    # Former communes, unless their sectors are already those of a part.
    seen = set(groups)
    extra: list[dict] = []
    for old_name, r in former:
        if (r.adult, r.child) in seen:
            continue
        seen.add((r.adult, r.child))
        part = f"ancienne commune {old_name}"
        extra.append({"label": f"{official} ({part})", "part": part, "a": r.adult, "c": r.child, "page": r.insee})
    if not parts and len(extra) == 1:
        # The commune only exists in ANAP through one former code (or
        # several with the same sectors): it is a plain commune.
        extra[0].update(label=official, part="")
    return parts + extra


def add_anap(
    *,
    entries: list[dict],
    sectors: dict[str, dict],
    guides: dict[str, dict],
    skip: set[str],
    rows: list[AnapRow],
    moves: dict[str, list[tuple[str, str]]],
    restored: dict[str, tuple[str, str]],
) -> set[str]:
    """
    Add the ANAP sectors and commune parts of the departments not in `skip`.

    Parameters
    ----------
    entries : list[dict]
        Commune entries of the data file (guide_entries.CommuneTable.entries),
        whose entries outside `skip` get their parts, "g": "anap" and the
        names of their former communes as aliases.
    sectors : dict[str, dict]
        Sector entries, completed in place with the ANAP sectors not already
        there, e.g. "01G02" -> ``{"d": "01", "g": "anap", "page": "01001",
        "att": "Établissement désigné : Centre Psychotherapeutique de l Ain",
        "own": True, "shared": [], "st": []}``.
    guides : dict[str, dict]
        Sources of the data file, completed with "anap" (SOURCE_KEYS of
        ANAP_SOURCE).
    skip : set[str]
        Departments covered by better sources (the Psycom guides, the
        Hauts-de-France arrêté), whose ANAP rows are ignored.
    rows : list[AnapRow]
        read_rows(ANAP_FILE).
    moves : dict[str, list[tuple[str, str]]]
        read_moves(ANAP_MOVES_FILE).
    restored : dict[str, tuple[str, str]]
        read_restored(ANAP_RESTORED_FILE): a commune absent from the map
        takes the sectors of the commune it was split out of, when all the
        rows of that one agree (Lieoux those of Saint-Gaudens), its part
        linking to the parent's row.

    Returns
    -------
    set[str]
        Codes of the sectors added here, e.g. {"01G02", "59G01", ...}: the
        sectors of france.jsonl. Not the ones whose "g" is "anap", since
        sector_assembly.add_cmps changes it for those with a CMP.
    """
    guides["anap"] = {k: ANAP_SOURCE[k] for k in (*SOURCE_KEYS, "archive")}
    rows = [r for r in rows if r.insee[:2] not in skip]
    by_insee: dict[str, list[AnapRow]] = {}
    for r in rows:
        by_insee.setdefault(r.insee, []).append(r)

    # Sectors: the établissements of all their rows, the INSEE code of the
    # first row as link. A sector's department is its code's, which is not
    # always the commune's (Arles area communes, 13, have the child sector
    # 84I02 of Vaucluse).
    etabs: dict[str, list[str]] = {}
    first: dict[str, str] = {}
    for r in rows:
        for code, etab in ((r.adult, r.adult_etab), (r.child, r.child_etab)):
            etabs.setdefault(code, []).append(etab)
            first.setdefault(code, r.insee)
    added: set[str] = set()
    for code in sorted(etabs):
        if code in sectors:
            continue
        added.add(code)
        sectors[code] = {
            "d": sector_dept(code),
            "g": "anap",
            "page": first[code],
            "att": etab_text(etabs[code]),
            "own": True,
            "shared": [],
            "st": [],
        }

    used: set[str] = set()
    unused_fixes = {k for k in RESTORED_FIXES if k[0] in restored and k[0][:2] not in skip}
    for entry in entries:
        if entry["d"] in skip:
            continue
        own = by_insee.get(entry["insee"], [])
        former = [(name, r) for old, name in moves.get(entry["insee"], []) for r in by_insee.get(old, [])]
        used.add(entry["insee"])
        used.update(r.insee for _, r in former)
        for name, _ in former:
            if not same_name(name, entry["name"]) and name not in entry["alias"]:
                entry["alias"].append(name)
        parts = commune_parts(entry, own, former)
        parent, parent_name = restored.get(entry["insee"], ("", ""))
        if not parts and parent in by_insee:
            pairs = {(r.adult, r.child) for r in by_insee[parent]}
            if len(pairs) == 1:
                (pair,) = pairs
                a, c = (RESTORED_FIXES.get((entry["insee"], code), code) for code in pair)
                unused_fixes -= {(entry["insee"], code) for code in pair}
                parts = [{"label": entry["name"], "part": "", "a": a, "c": c, "page": parent}]
            else:
                logger.info(f"ANAP: {entry['name']} {entry['insee']} absent, its parent {parent_name} {parent} is split: {sorted(pairs)}")
        if parts:
            # Only with parts: the app reads "g" of a commune without parts
            # as "absent from the index of that guide".
            entry["g"] = "anap"
            entry["parts"] = parts
    if unused_fixes:
        raise ValueError(f"ANAP: RESTORED_FIXES matching no restored part: {sorted(unused_fixes)}")
    unused = sorted(set(by_insee) - used)
    if unused:
        logger.warning(f"ANAP: {len(unused)} INSEE codes match no official commune: {unused[:20]}")
    return added
