"""
Official documents over the ANAP map: a commune takes the sector its
documents agree on against the map, or against the Psycom guide of its
department in Île-de-France (its reference, commune_checks.reference).

The map dates from about 2018 (anap_parser.ANAP_SECTORS_YEAR) and some
departments were re-zoned since. When at least two documents (keys of
"guides") give the same other sector at sector level, or one "decisive"
document newer than the reference does (a recent sectorisation of the
designated hospital or the ARS, flagged "decisive": true in its
data/sources or data/commune-tools entry), none gives the reference's or
a third one, the commune is in one part and the sector has a CMP, the
commune takes that sector
(follow_documents, follow), the documents confirm it (commune_checks.cross_check,
run after), and one "mismatch" issue per old and new sector says so
(follow_issues; 112 child sectors of the Calvados re-zoned by the EPSM
Caen in 2019, for instance).

Written with Claude Code.
"""

from __future__ import annotations

from dataclasses import dataclass

from loguru import logger

from anap_parser import ANAP_SECTORS_YEAR
from commune_checks import reference, reference_page, reference_source, retained_text, spell_names
from commune_documents import HOSPITAL_SEP, code_sectors
from coverage import edition_year, has_cmp
from issues import base_codes, make_issue
from llm_pages import KIND_LABELS


@dataclass
class Followed:
    """
    An age of a commune whose reference sector (the ANAP map's, or the
    Psycom guide's in Île-de-France) gives way to the one its official
    documents agree on (follow_documents).

    Attributes
    ----------
    insee, name, d : str
        The commune, e.g. "14009", "Amfreville", "14".
    kind : str
        "a" or "c".
    old, new : str
        The reference's sector and the documents' one, e.g. "14G02", "14G08".
    page : int | str
        Page of the commune's part in its reference for `kind`
        (commune_checks.reference_page: its INSEE code on the map).
    src : list[tuple[str, int | str]]
        (key in "guides", page) of each document giving `new`, in the order
        of the `docs` of follow_documents.
    ref : str
        The reference, "anap" or the department of the guide, e.g. "78".
    """

    insee: str
    name: str
    d: str
    kind: str
    old: str
    new: str
    page: int | str
    src: list[tuple[str, int | str]]
    ref: str = "anap"


def follow_documents(
    *, entries: list[dict], docs: dict[str, dict[str, dict[str, list[tuple]]]], sectors: dict[str, dict],
    decisive: dict[str, frozenset[str] | None] | None = None, guides: dict[str, dict] | None = None,
) -> list[Followed]:
    """
    The ages of the communes whose official documents agree on another
    sector than their reference's, the ANAP map or, in Île-de-France, the
    Psycom guide of the department, which the commune then takes (follow).

    The map dates from about 2018 and some departments were re-zoned since
    (Calvados, ARS Normandie, April 2019): when at least two documents (keys
    of `docs`, two documents of one hospital count as two) give the same
    other sector at sector level, and none gives the map's one or a third
    one, the documents win, as anap_parser.RENUMBERED does for 62I02. One
    document of `decisive` is enough, in the departments it is decisive for,
    against a reference of an older year (reference_year: a 2024 ARS layer
    wins over the 2021 Paris guide, not over the 2026 Yvelines one). Only a
    commune of one part (no street table, no former commune in another
    sector) is followed, to a sector with a CMP (coverage.has_cmp). A
    hospital-level row (HOSPITAL_SEP) never counts for the new sector, but
    one without it blocks the change.

    Examples
    --------
    >>> part = {"label": "Amfreville", "part": "", "a": "14G02", "c": "14I01", "page": "14009"}
    >>> entries = [{"insee": "14009", "name": "Amfreville", "d": "14", "g": "anap", "streets": False, "parts": [part]}]
    >>> sectors = {"14G08": {"st": [{"n": "CMP"}]}}
    >>> two = {"caen-2019": {"14009": {"a": [("14G08", 3)]}}, "caen-tool": {"14009": {"a": [("14G08", "77")], "c": [("14I01", "77")]}}}
    >>> follow_documents(entries=entries, docs=two, sectors=sectors)
    [Followed(insee='14009', name='Amfreville', d='14', kind='a', old='14G02', new='14G08', page='14009', src=[('caen-2019', 3), ('caen-tool', '77')], ref='anap')]

    One document is not enough, and one giving the map's sector blocks:

    >>> caen = {"caen-2019": two["caen-2019"]}
    >>> follow_documents(entries=entries, docs=caen, sectors=sectors)
    []
    >>> len(follow_documents(entries=entries, docs=caen, sectors=sectors, decisive={"caen-2019": None}, guides={"caen-2019": {"edition": "2019"}}))
    1
    >>> follow_documents(entries=entries, docs=caen, sectors=sectors, decisive={"caen-2019": frozenset({"50"})}, guides={"caen-2019": {"edition": "2019"}})
    []
    >>> follow_documents(entries=entries, docs=caen, sectors=sectors, decisive={"caen-2019": None}, guides={"caen-2019": {"edition": "2015"}})
    []
    >>> follow_documents(entries=entries, docs=two | {"ars": {"14009": {"a": [("14G02", 0)]}}}, sectors=sectors)
    []

    A commune of a Psycom guide (Île-de-France) is followed too, one of an
    overseas document is not:

    >>> guide = [{"insee": "14009", "name": "Amfreville", "d": "14", "streets": False, "parts": [part | {"page": 12}]}]
    >>> [(f.ref, f.page) for f in follow_documents(entries=guide, docs=two, sectors=sectors)]
    [('14', 12)]
    >>> follow_documents(entries=[guide[0] | {"g": "ars-reunion-prs"}], docs=two, sectors=sectors)
    []

    Parameters
    ----------
    entries : list[dict]
        Commune entries (guide_entries.CommuneTable.entries), not changed.
    docs : dict[str, dict[str, dict[str, list[tuple]]]]
        Key in "guides" -> INSEE -> kind -> [(sector code, page)], the `doc`
        of commune_checks.cross_check of each document.
    sectors : dict[str, dict]
        Sector entries: the new sector must be one, with a CMP.
    decisive : dict[str, frozenset[str] | None] | None
        Keys of `docs` that win alone -> their departments, None for all
        (decisive_keys).
    guides : dict[str, dict] | None
        Sources of the data file, for the editions of the decisive
        documents and of the Psycom guides (reference_year).

    Returns
    -------
    list[Followed]
        The changes, in entry order.
    """
    out = []
    decisive, guides = decisive or {}, guides or {}
    years = {key: edition_year(guides.get(key, {})) for key in decisive}
    for e in entries:
        ref = reference(e)
        if ref not in ("anap", e["d"]) or e.get("streets") or len(e["parts"]) != 1:
            continue
        older = reference_year(ref, guides)
        alone = {key for key, depts in decisive.items() if (depts is None or e["d"] in depts) and years[key] and older and years[key] > older}
        part = e["parts"][0]
        for kind in KIND_LABELS:
            old = part.get(kind)
            claims = [(key, doc[e["insee"]][kind]) for key, doc in docs.items() if doc.get(e["insee"], {}).get(kind)]
            # The sectors of each document at sector level, with their first
            # page; the sectors of the documents giving only a hospital.
            given = {key: (base_codes([c for c, _ in rows if HOSPITAL_SEP not in c]), next((pg for c, pg in rows if HOSPITAL_SEP not in c), None)) for key, rows in claims}
            hospitals = [base_codes([s for c, _ in rows for s in code_sectors(c)]) for key, rows in claims if not given[key][0]]
            agreeing = {key: at for key, at in given.items() if at[0]}
            codes = set().union(*(at[0] for at in agreeing.values()))
            if not old or len(codes) != 1 or (len(agreeing) < 2 and not agreeing.keys() & alone):
                continue
            (new,) = codes
            if new == old or not has_cmp(sectors.get(new)) or any(new not in h for h in hospitals):
                continue
            out.append(Followed(e["insee"], e["name"], e["d"], kind, old, new, reference_page(part, kind), [(key, pg) for key, (_, pg) in agreeing.items()], ref))
    return out


def reference_year(ref: str, guides: dict[str, dict]) -> int | None:
    """
    Year of a commune's reference (commune_checks.reference), which only a
    newer decisive document overrides: the sectorisation the ANAP map shows
    (anap_parser.ANAP_SECTORS_YEAR, not its edition), the edition of a
    Psycom guide.

    >>> reference_year("anap", {}), reference_year("75", {"75": {"edition": "2021"}})
    (2018, 2021)
    """
    return ANAP_SECTORS_YEAR if ref == "anap" else edition_year(guides.get(ref, {}))


def decisive_keys(sources: dict[str, dict]) -> dict[str, frozenset[str] | None]:
    """
    The keys of the sources (data/sources and data/commune-tools entries)
    flagged "decisive", which follow_documents follows alone: true for all
    their communes, or a list of departments (a tool of several hospitals,
    decisive only where its hospital is the designated one). Each needs the
    year it was published, compared with the reference's (reference_year):
    the date an undated page was read (« consultée en ... ») is none.

    >>> decisive_keys({"epsm72-2026": {"decisive": True, "edition": "2026"}, "ahsm": {"decisive": ["07"], "edition": "2025"}, "ars": {}})
    {'epsm72-2026': None, 'ahsm': frozenset({'07'})}
    >>> decisive_keys({"tool": {"decisive": True, "edition": "consultée en décembre 2026"}, "map": {"decisive": True}})
    Traceback (most recent call last):
    ...
    ValueError: decisive sources without a publication year: ['tool', 'map']
    """
    flagged = {k: v for k, v in sources.items() if v.get("decisive")}
    undated = [k for k, v in flagged.items() if not edition_year(v) or v["edition"].startswith("consultée")]
    if undated:
        raise ValueError(f"decisive sources without a publication year: {undated}")
    return {k: None if v["decisive"] is True else frozenset(v["decisive"]) for k, v in flagged.items()}


def follow(*, entries: list[dict], followed: list[Followed]) -> None:
    """
    Give the communes of follow_documents their new sectors, logging how many
    by department. Run before commune_checks.cross_check, which then confirms them with
    each document giving the new sector ("chk").

    >>> entries = [{"insee": "14009", "parts": [{"a": "14G02", "c": "14I01"}]}]
    >>> follow(entries=entries, followed=[Followed("14009", "Amfreville", "14", "a", "14G02", "14G08", "14009", [])])
    >>> entries[0]["parts"]
    [{'a': '14G08', 'c': '14I01'}]
    """
    by_insee = {e["insee"]: e for e in entries}
    by_dept: dict[str, int] = {}
    for f in followed:
        by_insee[f.insee]["parts"][0][f.kind] = f.new
        by_dept[f.d] = by_dept.get(f.d, 0) + 1
    for d, n in sorted(by_dept.items()):
        logger.info(f"official documents over the ANAP map or guide in {d}: {n} commune sectors")
    logger.info(f"official documents over the ANAP map or guide: {len(followed)} commune sectors in {len(by_dept)} departments")


def follow_issues(*, followed: list[Followed], guides: dict[str, dict]) -> list[dict]:
    """
    One "mismatch" issue per department, kind, map sector, new sector and
    documents of follow_documents, worded as commune_checks.renumber_issues.

    Examples
    --------
    >>> f = lambda i, n: Followed(i, n, "14", "a", "14G02", "14G08", i, [("caen-2019", 3), ("caen-tool", "77")])
    >>> guides = {"caen-2019": {"name": "sectorisation 2019"}, "caen-tool": {"name": "outil EPSM"}}
    >>> [i] = follow_issues(followed=[f("14009", "Amfreville"), f("14010", "Ranville")], guides=guides)
    >>> i["insee"], i["codes"], i["src"]
    (['14009', '14010'], ['14G02', '14G08'], [['caen-2019', 3, 'Secteur adulte'], ['caen-tool', '77', 'Secteur adulte'], ['anap', '14009', 'Carte ANAP']])
    >>> i["text"][:127]
    'Pour Amfreville et Ranville, la carte ANAP donne le secteur adulte 14G02, mais « sectorisation 2019 » et « outil EPSM » donnent'

    Parameters
    ----------
    followed : list[Followed]
        follow_documents.
    guides : dict[str, dict]
        Sources of the data file, for their names.

    Returns
    -------
    list[dict]
        The issues, sorted by department, kind and sectors.
    """
    groups: dict[tuple, list[Followed]] = {}
    for f in followed:
        groups.setdefault((f.d, f.kind, f.old, f.new, tuple(k for k, _ in f.src), f.ref), []).append(f)
    out = []
    for (d, kind, old, new, keys, ref), found in sorted(groups.items()):
        label = KIND_LABELS[kind]
        ref_name, ref_src = reference_source(ref=ref, page=found[0].page, kind=kind, guides=guides)
        out.append(
            make_issue(
                kind="mismatch",
                d=d,
                insee=[f.insee for f in found],
                codes=[old, new],
                text=retained_text(who=spell_names([f.name for f in found]), label=label, old=old, new=new, sources=[guides[k] for k in keys], ref_name=ref_name),
                src=[*([k, pg, f"Secteur {label}"] for k, pg in found[0].src), ref_src],
            )
        )
    return out
