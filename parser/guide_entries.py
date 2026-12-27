"""
Records of the Psycom guides: sector, structure and unit entries of the
data file, the communes of their index (CommuneTable) and the reading of
every guide (read_guides).
"""

from __future__ import annotations

from pathlib import Path

from loguru import logger

from communes import match_commune, normalize_name, parse_qualifier, split_part
from index_parser import IndexRow, parse_index
from pdf_fonts import open_pdf
from pdf_layout import footer_page_offset
from sector_headings import codes_overlap, scan_headings
from sector_parser import SectorInfo, Structure, parse_sector
from unit_parser import Unit, parse_units
from ghu_parser import match_aliases, parse_ghu_guide
from guides import GUIDES, MERGED_COMMUNES, guide_path


def add_aliases(sectors: dict[str, dict], pdf: Path) -> int:
    """
    Add the GHU Paris names of the Paris structures as "al" (see
    ghu_parser.match_aliases for the matching rules).

    Parameters
    ----------
    sectors : dict[str, dict]
        Sector entries of the data file, changed in place.
    pdf : Path
        The GHU Paris guide.

    Returns
    -------
    int
        Number of structures that got aliases.
    """
    aliases = match_aliases(parse_ghu_guide(pdf), sectors)
    for (code, i), names in aliases.items():
        sectors[code]["st"][i]["al"] = names
    return len(aliases)


def structure_entry(s: Structure) -> dict:
    """
    Serialize a parsed structure for the data file.

    Name, address and phones are always present (the app reads them without
    checks). The other fields are only written when not empty, as most
    structures have neither fax nor email: this keeps the data file small.

    Parameters
    ----------
    s : Structure
        Parsed structure.

    Returns
    -------
    dict
        e.g. ``{"n": "CMP", "a": "1, rue X, 75001 Paris", "p": ["01 .."],
        "f": ["01 .."]}`` (see the module docstring).
    """
    entry: dict = {"n": s.name, "a": s.address, "p": s.phones}
    for key, value in (("f", s.fax), ("e", s.emails), ("note", s.note), ("site", s.site)):
        if value:
            entry[key] = value
    return entry


def sector_entry(info: SectorInfo, dept: str) -> dict:
    """
    Serialize a parsed sector for the data file.

    Parameters
    ----------
    info : SectorInfo
        Parsed sector.
    dept : str
        Department of the guide.

    Returns
    -------
    dict
        Compact sector entry (see the module docstring).
    """
    # CMP first: it is the entry point a clinician usually calls.
    # Text without address nor phone is layout noise caught at the end of a
    # block (e.g. the "Sur fond vert : les structures de soins sectorisées"
    # legend of the 92 guide), not a structure.
    # An email alone is enough: the ELIAHS teams of the 75 guide only give
    # one ("eliahs13@asm13.org") and must stay searchable.
    structures = [s for s in info.structures if s.address or s.phones or s.emails]
    structures.sort(key=lambda s: not s.is_cmp)
    return {
        "d": dept,
        "page": info.pdf_page,
        "att": info.attachment,
        "own": info.own_block,
        "shared": info.shared_with,
        "st": [structure_entry(s) for s in structures],
    }


def sector_keys(codes: list[str], keys: list[str]) -> list[str]:
    """
    Data file keys of the sectors a list of guide codes stands for.

    The guides write "75G05" in an intersector tag where the data file key
    is the merged sector "75G05-06" (and the other way round), so codes are
    matched by overlap, not equality.

    Parameters
    ----------
    codes : list[str]
        Codes read in the guide, e.g. ["75G05", "75G07"].
    keys : list[str]
        Keys of the data file sectors of the same department.

    Returns
    -------
    list[str]
        Matching keys, sorted, e.g. ["75G05-06", "75G07"].

    Examples
    --------
    >>> sector_keys(["75G05", "75G07"], ["75G05-06", "75G07", "75G08-09"])
    ['75G05-06', '75G07']
    """
    return sorted(k for k in keys if codes_overlap([k], codes))


def unit_entries(units: list[Unit], dept: str, keys: list[str]) -> list[dict]:
    """
    Serialize the units of a guide for the data file, deduplicated.

    A guide lists the same unit in several places: an intersector CMP in
    each zone it serves, an emergency service on the adult and the child
    pages. Units with the same category, name, address and phones become
    one entry whose served sectors and zones are the union of all, and
    whose age is dropped when the copies disagree (it serves both).

    Parameters
    ----------
    units : list[Unit]
        Units of one guide, from parse_units.
    dept : str
        Department of the guide.
    keys : list[str]
        Keys of the data file sectors of that department (see sector_keys).

    Returns
    -------
    list[dict]
        Unit entries (see the module docstring), in page order.
    """
    merged: dict[tuple, dict] = {}
    for u in units:
        s = u.structure
        key = (u.section, s.name, s.address, tuple(s.phones))
        served = sector_keys(s.owners, keys)
        zone = sector_keys(u.zone, keys)
        entry = merged.get(key)
        if entry is None:
            merged[key] = {
                "d": dept,
                "page": u.page,
                "cat": u.section,
                "sub": u.sub,
                "age": u.age,
                "s": served,
                "z": zone,
                "st": [structure_entry(s)],
            }
            continue
        if entry["age"] != u.age:
            entry["age"] = ""
        entry["s"] = sorted(set(entry["s"]) | set(served))
        entry["z"] = sorted(set(entry["z"]) | set(zone))
    # Empty optional keys are dropped, as in structure_entry, to keep the
    # file small.
    return [{k: v for k, v in e.items() if v or k in ("d", "page", "cat", "st")} for e in merged.values()]


class CommuneTable:
    """
    The list of communes of the data file, with lookups by INSEE code.

    Every official commune gets an entry, even the ones the guide index does
    not cover, so the app can say "commune found but not in the guide index"
    instead of "unknown commune".
    """

    def __init__(self, official: dict[str, list[dict]]) -> None:
        self.entries: list[dict] = []
        self.by_insee: dict[str, int] = {}
        for dept, communes in official.items():
            for c in communes:
                # "Paris 15e Arrondissement" -> "Paris 15e", as in the app
                # (also "Marseille 1er", "Lyon 3e").
                name = c["nom"].replace(" Arrondissement", "")
                self.by_insee[c["code"]] = len(self.entries)
                self.entries.append(
                    {"d": dept, "name": name, "insee": c["code"], "cp": c["codesPostaux"], "alias": [], "streets": False, "parts": []}
                )

    def index(self, insee: str) -> int:
        """Position of a commune in `entries`."""
        return self.by_insee[insee]


def resolve_commune(label: str, dept: str, official: list[dict]) -> tuple[dict | None, str]:
    """
    Find the official commune of a guide label, handling merged communes.

    Parameters
    ----------
    label : str
        Commune label from the guide.
    dept : str
        Department.
    official : list[dict]
        Official communes of the department.

    Returns
    -------
    tuple[dict | None, str]
        Official commune and part label (for a merged commune the part is its
        former name, e.g. "ancienne commune Pierrefitte-sur-Seine").
    """
    merged = MERGED_COMMUNES.get(dept, {}).get(normalize_name(label))
    if merged:
        target = next(c for c in official if c["nom"] == merged)
        return target, f"ancienne commune {label}"
    return match_commune(label, official)


def commune_alias(label: str, official_name: str, merged: bool) -> str | None:
    """
    Name under which users may know a commune, taken from a guide label.

    The app finds communes by name, so the old or longer names printed in the
    guides are worth keeping: "Montreuil-sous-Bois" (Montreuil), "Saint-Ouen"
    (Saint-Ouen-sur-Seine), "Pierrefitte-sur-Seine" (merged into Saint-Denis).

    Parameters
    ----------
    label : str
        Commune label from the guide index.
    official_name : str
        Official name of the matched commune.
    merged : bool
        True when the label is a former commune merged into `official_name`.

    Returns
    -------
    str | None
        The alias, or None when the label adds nothing. Labels whose first
        word differs from the official name are dropped unless merged: they
        are glyph-damaged text from the 93 guide ("ondy" for Bondy) that
        nobody would type.
    """
    base = split_part(label)[0]
    if normalize_name(base) == normalize_name(official_name):
        return None
    if merged or normalize_name(base).split()[0] == normalize_name(official_name).split()[0]:
        return base
    return None


def paris_insee(row: IndexRow) -> str:
    """INSEE code of the arrondissement of a Paris street row (75101-75120)."""
    return f"751{row.arrondissement:02d}"


def read_guides(table: CommuneTable, official: dict[str, list[dict]]) -> tuple[dict[str, dict], list[dict], list[list], dict[str, dict]]:
    """
    Parse the Psycom guides of Île-de-France (GUIDES): their sectors, units,
    communes (added to `table`) and street indexes.

    Parameters
    ----------
    table : CommuneTable
        The commune entries, whose communes of the guides get their parts
        ({"label", "part", "a", "c", "page"}), aliases and "streets".
    official : dict[str, list[dict]]
        load_communes: the official communes of each department.

    Returns
    -------
    tuple[dict[str, dict], list[dict], list[list], dict[str, dict]]
        Sectors by code ({"75G01": {...}}), units, street rows [label,
        commune index, qualifier, parsed qualifier, adult, child, page] and
        the "guides" entries of the departments ({"75": {"title": "Paris",
        ...}}).
    """
    sectors: dict[str, dict] = {}
    units: list[dict] = []
    streets: list[list] = []
    guides: dict[str, dict] = {}
    for dept, meta in GUIDES.items():
        doc = open_pdf(guide_path(dept))
        offset = footer_page_offset(doc)
        rows = parse_index(doc, dept)
        scan = scan_headings(doc)
        guides[dept] = {k: meta[k] for k in ("title", "edition", "url", "archive")}
        logger.info(f"{dept}: {len(rows)} index rows, page offset {offset}")

        # Sectors referenced by the index, with the page the index gives
        # (printed page -> physical page) as a hint to find the block.
        hints: dict[str, int | None] = {}
        for r in rows:
            for code, page in ((r.adult, r.adult_page), (r.child, r.child_page)):
                if code and code not in hints:
                    hints[code] = page - offset if page else None
        for code, hint in hints.items():
            info = parse_sector(scan, code, hint)
            if info is None:
                logger.warning(f"{dept}: no block found for sector {code}")
                continue
            sectors[code] = sector_entry(info, dept)

        # After the sectors: units refer to them by data file key.
        dept_keys = [k for k, v in sectors.items() if v["d"] == dept]
        dept_units = unit_entries(parse_units(doc), dept, dept_keys)
        units += dept_units
        logger.info(f"{dept}: {len(dept_units)} intersector, non-sectorized and emergency units")

        for r in rows:
            if r.kind == "commune":
                commune, part = resolve_commune(r.label, dept, official[dept])
                if commune is None:
                    logger.warning(f"{dept}: commune {r.label!r} not matched")
                    continue
                entry = table.entries[table.index(commune["code"])]
                entry["parts"].append(
                    {"label": r.label, "part": part, "a": r.adult, "c": r.child, "page": r.pdf_page}
                )
                alias = commune_alias(r.label, commune["nom"], merged=part.startswith("ancienne commune"))
                if alias and alias not in entry["alias"]:
                    entry["alias"].append(alias)
                continue
            # Street row: Paris arrondissement, or a 93 commune street index.
            if dept == "75":
                insee = paris_insee(r)
            else:
                commune, _ = match_commune(r.commune, official[dept])
                if commune is None:
                    logger.warning(f"{dept}: street index commune {r.commune!r} not matched")
                    continue
                insee = commune["code"]
            idx = table.index(insee)
            table.entries[idx]["streets"] = True
            # "ʑ" is a ">" with a broken glyph in the Montreuil index: shown
            # as ">" so the user reads what the PDF displays.
            qualifier = r.qualifier.replace("ʑ", ">")
            streets.append([r.label, idx, qualifier, parse_qualifier(qualifier), r.adult, r.child, r.pdf_page])
    return sectors, units, streets, guides
