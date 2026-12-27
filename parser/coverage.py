"""
Reliability tier of each department ("coverage"), computed at build time
from the records of the data files and written to their "meta" record, so
the app and the status page (web/status.js) read it without knowing the
rules.

The rules use what the records cite (output_files.record_source):

- "ok" (Vérifié): every commune and sector comes from a primary source at
  most OLD_YEARS old: a Psycom guide (Paris, Yvelines...) or the ARS
  Hauts-de-France arrêté (Oise, Aisne). The sector of each commune, often
  of each street, and the CMPs of each sector.
- "fragile" (Fragile): a primary source older than OLD_YEARS (none today:
  the oldest, the 2018 Psycom guides of the Hauts-de-Seine and the
  Val-de-Marne, pass that age in 2029), unless the ANAP map
  confirms its communes and every sector has a structure from a recent
  source (reverified), or the ANAP map
  completed by a regional CMP document (Nord, Pas-de-Calais, Somme,
  Ille-et-Vilaine, Haute-Garonne): the communes are unchecked, or partly
  confirmed by an official document (commune_checks.py, "chk"; a commune
  whose sector two documents agree on against the map takes theirs,
  confirmed), but the sectors have CMPs. Once every commune is confirmed by a recent document
  (or has a recent street table giving both sectors of each street) and
  every sector has a CMP, the department is "ok".
- "probable" (Probable): the ANAP map whose sectors only got CMPs from
  FINESS (finess_parser.py): each CMP's sector is deduced from its name
  and commune, not read in a document.
- "unchecked" (Non vérifié): the ANAP map alone, i.e. a sector and its
  établissement désigné for each commune, no CMP, nothing cross-checked.
- "absent" (Absent): no commune of the department in any source.

An entry, e.g. for the Hauts-de-Seine once its guide is too old (2029)::

    "92": {"name": "Hauts-de-Seine", "tier": "fragile",
           "why": "guide Hauts-de-Seine 2018 : édition de plus de 10 ans, ...",
           "src": ["92"], "communes": 36, "missing": [],
           "sectors": 23, "cmp": 23, "complete": 36}

"missing" lists the official communes absent from the sources as [INSEE,
name] pairs (Vitry-le-François in the Marne, absent from the ANAP export).
"cmp" counts the sectors with at least one structure (has_cmp).
"complete" counts the communes that reached the goal of psymap: both the
adult and the child sector of every part (or street) of the commune known,
each with its CMP, whose structures carry their address and phone. A commune
of the ANAP map alone is never complete (sectors without CMP), nor one whose
CMP is only deduced from FINESS.

Overseas departments other than La Réunion are not listed: no source covers
them and DEPT_NAMES leaves them out (the status page says so).

Written with Claude Code.
"""

from __future__ import annotations

import datetime as dt
import re

from llm_pages import is_sector_check, source_name

# A primary source older than this (in years, from its edition to the
# build) may describe a sector map that changed since then.
OLD_YEARS = 10

# Tier key -> (label, explanation), in order from best to worst. Written to
# the meta record ("tiers") for the status page legend.
TIERS: dict[str, list[str]] = {
    "ok": ["Vérifié", "Source officielle récente : secteur de chaque commune (et souvent de chaque rue), CMP de chaque secteur."],
    "fragile": [
        "Fragile",
        f"Source officielle de plus de {OLD_YEARS} ans, ou carte ANAP complétée par un annuaire de CMP : à recouper avec le CMP.",
    ],
    "probable": [
        "Probable",
        "Carte ANAP, CMP du répertoire FINESS rattachés au secteur par déduction (nom et commune du CMP) : à vérifier auprès du CMP.",
    ],
    "unchecked": ["Non vérifié", "Carte ANAP seule : secteur et établissement désigné de chaque commune, sans CMP, non recoupés."],
    "absent": ["Absent", "Aucune donnée : aucune source trouvée pour ce département."],
}


def edition_year(guide: dict) -> int | None:
    """
    Year of a source's edition, if it says one.

    Examples
    --------
    >>> edition_year({"edition": "février 2025"}), edition_year({"edition": "2018"}), edition_year({})
    (2025, 2018, None)
    """
    m = re.search(r"\b(\d{4})\b", guide.get("edition", ""))
    return int(m.group(1)) if m else None


def has_cmp(sector: dict | None) -> bool:
    """
    Whether a sector lists its CMP (any structure: the sector pages and
    the CMP directories give each one with its address and phone).

    Examples
    --------
    >>> has_cmp({"st": [{"n": "CMP"}]}), has_cmp({"st": []}), has_cmp(None)
    (True, False, False)
    """
    return bool(sector and sector["st"])


def is_complete(pairs: list[tuple[str, str]], sectors: dict[str, dict]) -> bool:
    """
    Whether a commune reached the goal: at least one (adult, child) sector
    pair, and every sector of every pair has its CMP (has_cmp) from a
    document, not deduced from FINESS.

    Parameters
    ----------
    pairs : list[tuple[str, str]]
        (adult, child) sector codes of each part and street of the commune,
        e.g. ``[("92G01", "92I01")]``; a code is "" when unknown.
    sectors : dict[str, dict]
        All sector entries, by code.

    Examples
    --------
    >>> secs = {"92G01": {"st": [{"n": "CMP"}]}, "92I01": {"st": [{"n": "CMP"}]}, "01I01": {"st": []}}
    >>> is_complete([("92G01", "92I01")], secs), is_complete([("92G01", "01I01")], secs)
    (True, False)
    >>> is_complete([("92G01", "")], secs), is_complete([], secs)
    (False, False)
    >>> is_complete([("92G01", "92I01")], {**secs, "92I01": {"g": "finess", "st": [{"n": "CMP"}]}})
    False
    """
    return bool(pairs) and all(
        has_cmp(s := sectors.get(code)) and s.get("g") != "finess" for pair in pairs for code in pair
    )


def reverified(sector: dict, guides: dict[str, dict], today: dt.date) -> bool:
    """
    Whether the sector or one of its structures cites a source at most
    OLD_YEARS old ("g" of the sector, e.g. a hospital page replacing the
    2018 Psycom guide, or of a structure, e.g. a Santé.fr fiche in front of
    the guide's CMPs).

    Examples
    --------
    >>> guides = {"92": {"edition": "2018"}, "fiche": {"edition": "décembre 2026"}}
    >>> day = dt.date(2026, 12, 14)
    >>> reverified({"st": [{"n": "CMP", "g": "fiche"}, {"n": "HJ"}]}, guides, day), reverified({"st": [{"n": "CMP"}]}, guides, day)
    (True, False)
    >>> reverified({"g": "fiche", "st": [{"n": "CMP"}]}, guides, day)
    True
    """
    keys = {sector.get("g")} | {st.get("g") for st in sector["st"]}
    return any(k and (y := edition_year(guides[k])) and y >= today.year - OLD_YEARS for k in keys)


def names_text(guides: dict[str, dict], keys: list[str]) -> str:
    """The names of some sources, joined by " ; " (source_name)."""
    return " ; ".join(source_name(guides[k]) for k in keys)


def dept_coverage(
    *,
    entries: list[dict],
    streets: list[list],
    sectors: dict[str, dict],
    guides: dict[str, dict],
    names: dict[str, str],
    today: dt.date,
    mismatched: set[str],
) -> dict[str, dict]:
    """
    The coverage entry of every department (see the module docstring).

    Parameters
    ----------
    entries : list[dict]
        All commune entries (guide_entries.CommuneTable.entries), e.g.
        ``{"insee": "92002", "name": "Antony", "d": "92", "parts": [...],
        "streets": False, ...}``.
    streets : list[list]
        Street index rows, ``[name, rank of the commune in entries,
        numbers, ranges, adult sector, child sector, page]``: the sectors
        of the communes with ``"streets": True`` (Paris, Saint-Denis,
        Montreuil).
    sectors : dict[str, dict]
        All sector entries, e.g. "92G01" -> ``{"d": "92", "st": [...]}``.
    guides : dict[str, dict]
        All sources ("guides" of the data files), for their names and
        editions.
    names : dict[str, str]
        Department names, e.g. {"92": "Hauts-de-Seine", ...}: their order is
        the order of the result.
    today : dt.date
        Build date, to age the editions.
    mismatched : set[str]
        Departments with a commune whose primary source and the ANAP map
        disagree (issues.anap_mismatches), e.g. {"78", "91"}: an old guide
        of another department has its communes confirmed by the map.

    Returns
    -------
    dict[str, dict]
        Department code -> entry, in the order of `names`.
    """
    by_dept: dict[str, list[dict]] = {}
    for e in entries:
        by_dept.setdefault(e["d"], []).append(e)
    # (adult, child) sectors of each commune rank, from its street rows.
    street_pairs: dict[int, list[tuple[str, str]]] = {}
    for s in streets:
        street_pairs.setdefault(s[1], []).append((s[4], s[5]))
    rank = {id(e): i for i, e in enumerate(entries)}
    secs_by_dept: dict[str, list[dict]] = {}
    for s in sectors.values():
        secs_by_dept.setdefault(s["d"], []).append(s)

    out = {}
    for d, name in names.items():
        own = by_dept.get(d, [])
        covered = [e for e in own if e["parts"] or e["streets"]]
        secs = secs_by_dept.get(d, [])
        # Same key as the app's `src`: "g", else the department (Psycom).
        commune_src = {e.get("g") or d for e in covered}
        sector_src = {s.get("g") or d for s in secs}
        # The documents confirming the communes of the map (commune_checks),
        # and the street tables (Lille, Dijon...): a document giving the
        # sectors of each street, i.e. confirming its commune once every
        # street has both sectors. A document listing the communes of a
        # hospital (commune_documents.HOSPITAL_SEP) confirms none: cited, and
        # counted apart.
        street_src = {e["g"] for e in covered if e["streets"] and e.get("g", "anap") != "anap"}
        chk_src = {x[1] for e in covered for x in e.get("chk", []) if is_sector_check(x)} | street_src
        hospital_level = [e for e in covered if not all(map(is_sector_check, e.get("chk", [])))]
        hospital_src = {x[1] for e in hospital_level for x in e["chk"] if not is_sector_check(x)}
        src = sorted(commune_src | sector_src | chk_src | hospital_src)
        with_cmp = sum(1 for s in secs if has_cmp(s))
        complete = sum(
            1
            for e in covered
            if is_complete(
                [(p.get("a", ""), p.get("c", "")) for p in e["parts"]] + street_pairs.get(rank[id(e)], []), sectors
            )
        )
        if not covered:
            tier, why = "absent", "Aucune commune de ce département dans les sources."
        elif "anap" in commune_src:
            docs = sorted(sector_src - {"anap"})
            confirmed = sum(
                1
                for e in covered
                if len({x[0] for x in e.get("chk", []) if is_sector_check(x)}) == 2
                or (
                    e.get("g") in street_src
                    and (pairs := street_pairs.get(rank[id(e)]))
                    and all(a and c for a, c in pairs)
                )
            )
            checked = (
                f"recoupés pour {confirmed} communes sur {len(covered)} (adulte et enfant) avec : {names_text(guides, sorted(chk_src))}"
                if chk_src
                else "non recoupés"
            )
            if hospital_level:
                checked += f", établissement confirmé (sans le secteur) pour {len(hospital_level)} communes avec : {names_text(guides, sorted(hospital_src))}"
            recent = not [k for k in [*docs, *chk_src] if (y := edition_year(guides[k])) and y < today.year - OLD_YEARS]
            if docs == ["finess"]:
                tier = "probable"
                why = (
                    f"Communes et secteurs de la carte ANAP, {checked} ; CMP de {with_cmp} secteurs sur {len(secs)} "
                    f"rattachés par déduction : {names_text(guides, docs)}."
                )
            elif docs:
                # Every commune confirmed by a recent document and every
                # sector with a CMP from one: as good as a primary source.
                tier = "ok" if confirmed == len(covered) and with_cmp == len(secs) and recent else "fragile"
                why = (
                    f"Communes et secteurs de la carte ANAP, {checked} ; CMP de {with_cmp} secteurs sur {len(secs)} "
                    f"d'après : {names_text(guides, docs)}."
                )
            else:
                tier = "unchecked"
                why = f"Carte ANAP seule : {len(secs)} secteurs et leurs établissements désignés, sans CMP ni recoupement."
        else:
            old = [k for k in src if (y := edition_year(guides[k])) and y < today.year - OLD_YEARS]
            if old:
                tier = "fragile"
                why = f"{names_text(guides, old)} : édition de plus de {OLD_YEARS} ans"
                if d in mismatched or "anap" not in guides:
                    why += ", le découpage a pu changer depuis."
                else:
                    why += f". Secteur de chaque commune confirmé par la {names_text(guides, ['anap'])}"
                    stale = [c for c, s in sectors.items() if s["d"] == d and not reverified(s, guides, today)]
                    if not stale:
                        tier = "ok"
                        why += ", CMP de chaque secteur revérifiés dans des sources plus récentes."
                    elif len(stale) < len(secs):
                        why += f", CMP revérifiés dans {len(secs) - len(stale)} secteurs sur {len(secs)} (reste : {', '.join(stale)})."
                    else:
                        why += ", mais les CMP n'ont pas été revérifiés."
            else:
                tier = "ok"
                why = f"{names_text(guides, src)} : secteur de chaque commune, CMP de chaque secteur."
        out[d] = {
            "name": name,
            "tier": tier,
            "why": why,
            "src": src,
            "communes": len(own),
            "missing": [[e["insee"], e["name"]] for e in own if not (e["parts"] or e["streets"])],
            "sectors": len(secs),
            "cmp": with_cmp,
            "complete": complete,
        }
    return out
