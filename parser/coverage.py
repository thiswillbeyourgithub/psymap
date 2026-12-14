"""
Reliability tier of each department ("coverage"), computed at build time
from the records of the data files and written to their "meta" record, so
the app and the status page (web/status.js) read it without knowing the
rules.

The rules use what the records cite (build_data.record_source):

- "ok" (Vérifié): every commune and sector comes from a primary source at
  most OLD_YEARS old: a Psycom guide (Paris, Yvelines...) or the ARS
  Hauts-de-France arrêté (Oise, Aisne). The sector of each commune, often
  of each street, and the CMPs of each sector.
- "fragile" (Fragile): a primary source older than OLD_YEARS (Psycom guides
  of 2018 for the Hauts-de-Seine and the Val-de-Marne), or the ANAP map
  completed by a regional CMP document (Nord, Pas-de-Calais, Somme,
  Ille-et-Vilaine, Haute-Garonne): the communes are unchecked but the
  sectors have CMPs.
- "unchecked" (Non vérifié): the ANAP map alone, i.e. a sector and its
  établissement désigné for each commune, no CMP, nothing cross-checked.
- "absent" (Absent): no commune of the department in any source.

An entry, e.g. for the Hauts-de-Seine::

    "92": {"name": "Hauts-de-Seine", "tier": "fragile",
           "why": "guide Hauts-de-Seine 2018 : édition de plus de 5 ans, ...",
           "src": ["92"], "communes": 36, "missing": [],
           "sectors": 23, "cmp": 23}

"missing" lists the official communes absent from the sources as [INSEE,
name] pairs (Vitry-le-François in the Marne, absent from the ANAP export).

Overseas departments are not listed: no source covers them and DEPT_NAMES
leaves them out (the status page says so).

Written with Claude Code.
"""

from __future__ import annotations

import datetime as dt
import re

from llm_pages import source_name

# A primary source older than this (in years, from its edition to the
# build) may describe a sector map that changed since then.
OLD_YEARS = 5

# Tier key -> (label, explanation), in order from best to worst. Written to
# the meta record ("tiers") for the status page legend.
TIERS: dict[str, list[str]] = {
    "ok": ["Vérifié", "Source officielle récente : secteur de chaque commune (et souvent de chaque rue), CMP de chaque secteur."],
    "fragile": [
        "Fragile",
        f"Source officielle de plus de {OLD_YEARS} ans, ou carte ANAP complétée par un annuaire de CMP : à recouper avec le CMP.",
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


def names_text(guides: dict[str, dict], keys: list[str]) -> str:
    """The names of some sources, joined by " ; " (source_name)."""
    return " ; ".join(source_name(guides[k]) for k in keys)


def dept_coverage(
    *,
    entries: list[dict],
    sectors: dict[str, dict],
    guides: dict[str, dict],
    names: dict[str, str],
    today: dt.date,
) -> dict[str, dict]:
    """
    The coverage entry of every department (see the module docstring).

    Parameters
    ----------
    entries : list[dict]
        All commune entries (build_data.CommuneTable.entries), e.g.
        ``{"insee": "92002", "name": "Antony", "d": "92", "parts": [...],
        "streets": False, ...}``.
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

    Returns
    -------
    dict[str, dict]
        Department code -> entry, in the order of `names`.
    """
    by_dept: dict[str, list[dict]] = {}
    for e in entries:
        by_dept.setdefault(e["d"], []).append(e)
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
        src = sorted(commune_src | sector_src)
        with_cmp = sum(1 for s in secs if s["st"])
        if not covered:
            tier, why = "absent", "Aucune commune de ce département dans les sources."
        elif "anap" in commune_src:
            docs = sorted(sector_src - {"anap"})
            if docs:
                tier = "fragile"
                why = (
                    f"Communes et secteurs de la carte ANAP, non recoupés ; CMP de {with_cmp} secteurs sur {len(secs)} "
                    f"d'après : {names_text(guides, docs)}."
                )
            else:
                tier = "unchecked"
                why = f"Carte ANAP seule : {len(secs)} secteurs et leurs établissements désignés, sans CMP ni recoupement."
        else:
            old = [k for k in src if (y := edition_year(guides[k])) and y < today.year - OLD_YEARS]
            if old:
                tier = "fragile"
                why = f"{names_text(guides, old)} : édition de plus de {OLD_YEARS} ans, le découpage a pu changer depuis."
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
        }
    return out
