"""
The psymap data as Markdown pages, for AI assistants and agents.

The web app draws every result with JavaScript from web/data.jsonl, so an
agent fetching https://<site>/ reads an empty shell and cannot run the
search. These pages give it the same data as plain, linked Markdown it can
browse on its own, without any server-side code (they are static files)::

    /llms.txt                       what psymap is, caveats, how to read it
    /md/departement/<d>.md          communes of a department (links), its
                                    emergency, intersector and
                                    non-sectorized structures
    /md/commune/<insee>.md          sectors of a commune, street table
                                    when the guide splits it by street
    /md/secteur/<code>.md           structures of a sector (CMP first),
                                    the units serving it, its communes

An agent answering "which sector for 12 rue Lecourbe, Paris?" goes
llms.txt -> departement/75.md -> commune/75115.md (street table) ->
secteur/75G16.md. Every page cites its source with a link to check it, as
the app does: a "#page=" link into a PDF, or for the departments from the
ANAP map, that map filtered on the commune (source_link).

Links are root-relative ("/md/commune/75115.md"): the pages work on any
host (the public site, `build_data.py serve`) without hardcoding the domain.

The pages are never written into web/: `build_data.py serve` answers them
from memory, and deploy.sh writes them with `build_data.py generate --out`
into the staging copy of web/ it sends (like site-config.js), so
the repo holds no generated file and .gitignore needs no new entry. How the
public site points agents at them (Accept: text/markdown, agent
User-Agents, Markdown 404) is in docker/Caddyfile.

Written with Claude Code.
"""

from __future__ import annotations

from collections import defaultdict
from urllib.parse import quote

from datafile import place_issues

# Departments whose data does not come from a Psycom guide (see
# hdf_parser.HDF_DEPTS), flagged as experimental like in the app's zone
# selector. Passed in by the caller rather than imported, so this module
# only depends on the data dict.

UNIT_LABELS: dict[str, str] = {
    # Same labels as web/common.js UNIT_LABELS (the app's names of the unit
    # categories of unit_parser.py), so an agent and a person read the same
    # words.
    "inter": "Intersectoriel",
    "nonsect": "Non sectorisé",
    "urg": "Urgences",
}
AGE_LABELS: dict[str, str] = {"a": "adultes", "c": "enfants et adolescents", "y": "12-25 ans"}
# Kind of a commune's sector (the keys of a part) -> French adjective, e.g.
# "Secteur adulte confirmé par ..." (commune_checks.py and the app's
# checkSources say the same).
KIND_LABELS: dict[str, str] = {"a": "adulte", "c": "enfant"}
# Fourth item of a "chk" entry, ["a", key, page, "h"], when the document lists
# the communes of a hospital, not of a sector (commune_checks.py): the
# commune's sector is one of the hospital's, never a sector confirmation
# (coverage.py counts it apart, the app says "Établissement du secteur
# adulte confirmé par ...").
HOSPITAL_CHECK = "h"


def is_sector_check(entry: list) -> bool:
    """
    Whether a "chk" entry confirms the sector itself, not only the
    hospital it belongs to (HOSPITAL_CHECK).

    >>> is_sector_check(["a", "hdf-arrete", 25]), is_sector_check(["a", "dac34-fiches-sdre-2025", 37, "h"])
    (True, False)
    """
    return HOSPITAL_CHECK not in entry[3:]


def check_label(entry: list) -> str:
    """
    What a "chk" entry confirms, before the source's name.

    >>> check_label(["a", "hdf-arrete", 25]), check_label(["c", "k", 3, "h"])
    ('secteur adulte confirmé par', 'établissement du secteur enfant confirmé par')
    """
    what = f"secteur {KIND_LABELS[entry[0]]} confirmé par"
    return what if is_sector_check(entry) else f"établissement du {what}"


def esc_cell(text: str) -> str:
    """
    Make a text safe inside a Markdown table cell.

    Parameters
    ----------
    text : str
        Raw cell text, e.g. "1-49 | 2-50".

    Returns
    -------
    str
        The text with "|" escaped and line breaks turned into spaces, e.g.
        "1-49 \\| 2-50", so a cell never splits the row.
    """
    return text.replace("|", "\\|").replace("\n", " ")


def source_name(guide: dict) -> str:
    """
    Human name of a source, as the app prints it.

    Mirrors the private `sourceName` of web/common.js (one line each side,
    kept in both languages since the app has no Python and this module no
    JavaScript): a non-Psycom source has a "name", a Psycom guide is named
    after its department and edition.

    Parameters
    ----------
    guide : dict
        Entry of data["guides"], e.g. {"title": "Paris", "edition": "2021",
        "url": ...}.

    Returns
    -------
    str
        e.g. "guide Paris 2021", or the "name" of the source.
    """
    return guide.get("name") or f"guide {guide['title']} {guide['edition']}"


def link_url(guide: dict, page: int | str) -> str:
    """
    The "link" template of a source filled with a record's "page".

    >>> link_url({"link": "https://x.fr/?sect_id={}"}, 9600)
    'https://x.fr/?sect_id=9600'
    """
    return guide["link"].replace("{}", quote(str(page)))


def source_link(data: dict, key: str, page: int | str, what: str = "source") -> str:
    """
    Markdown link to the place of a source a record comes from.

    Mirrors `sourceLink` of web/common.js. For a PDF, the page (and the
    same page of its Wayback Machine copy when it has one); for a
    source with a "link" template (the ANAP map, see anap_parser.py), the
    template filled with the record's "page" (an INSEE code there), so every
    record can be checked online either way.

    Parameters
    ----------
    data : dict
        The data dict (build_data.py header).
    key : str
        Key of data["guides"]: the department for a Psycom record, the "g"
        of the record otherwise (the app reads it as `g ?? d`).
    page : int | str
        Physical page of the PDF (1-based), 0 for a web page, or the value
        for the "link" template, e.g. "01001".
    what : str
        Text before the source name.

    Returns
    -------
    str
        e.g. "[source : guide Paris 2021, page 162](https://...pdf#page=162)
        ([copie archivée](https://web.archive.org/web/...pdf#page=162))",
        "[source : carte ANAP ..., carte filtrée sur la commune 01001](https://...?Code%20INSEE=01001&...)",
        "[source : page « Les secteurs » de l'EPSAN, janvier 2026](https://www.ch-epsan.fr/secteurspsy.html) (...)"
        for a web page (page 0).
    """
    g = data["guides"][key]
    if "link" in g:
        return f"[{what} : {source_name(g)}, {g['at'].replace('{}', str(page))}]({link_url(g, page)})"
    # The Wayback Machine copy of the same PDF (see guides.GUIDES), in
    # case the publisher removes it. A web page (page 0, see
    # pdf_sources.PDF_SOURCES) is linked as a whole.
    at, text = (f"#page={page}", f", page {page}") if page else ("", "")
    archived = f" ([copie archivée]({g['archive']}{at}))" if g.get("archive") else ""
    return f"[{what} : {source_name(g)}{text}]({g['url']}{at}){archived}"


def structure_md(st: dict) -> str:
    """
    One structure (CMP, hospital, unit) as a Markdown list item.

    Parameters
    ----------
    st : dict
        Structure of a sector or unit: "n" name, "a" address, "p" phones,
        and the optional "f" fax, "e" emails, "note", "site" (see the
        build_data.py header).

    Returns
    -------
    str
        e.g. "- **CMP Javel** (site CMP Centre Eugène Millon), 3-5, rue
        Eugène Millon, 75015 Paris. Tél. 01 45 65 61 11"
    """
    head = f"- **{st['n']}**"
    if st.get("site"):
        head += f" (site {st['site']})"
    bits = [st["a"]] if st.get("a") else []
    if st.get("p"):
        bits.append("Tél. " + ", ".join(st["p"]))
    if st.get("f"):
        bits.append("Fax " + ", ".join(st["f"]))
    if st.get("e"):
        bits.append("Courriel " + ", ".join(st["e"]))
    line = head + (", " + ". ".join(bits) if bits else "")
    if st.get("note"):
        line += f"\n  {st['note']}"
    return line


def src_key(rec: dict) -> str:
    """Key of data["guides"] a record comes from: its "g", else its department."""
    return rec.get("g") or rec["d"]


def commune_href(c: dict) -> str:
    """Address of the page of a commune, e.g. "/md/commune/75115.md"."""
    return f"/md/commune/{c['insee']}.md"


def sector_href(code: str) -> str:
    """Address of the page of a sector, e.g. "/md/secteur/75G16.md"."""
    return f"/md/secteur/{code}.md"


def sector_link(code: str, data: dict) -> str:
    """Markdown link to a sector page, or the bare code when the sector is unknown."""
    return f"[{code}]({sector_href(code)})" if code in data["sectors"] else f"{code} (fiche introuvable)"


CAVEAT = (
    "Données extraites automatiquement de PDF officiels : l'extraction peut se tromper et les sources "
    "peuvent être anciennes. Vérifiez toujours dans la source (liens « page » de chaque fiche). "
    "En cas d'urgence : 15 (SAMU), ou 3114 (prévention du suicide)."
)


def cpoa_md(data: dict) -> str:
    """
    The CPOA of Sainte-Anne (data["cpoa"]) as a list item with its source.

    It is the psychiatric emergency desk the app offers whenever a search
    fails in Île-de-France (web/common.js cpoaHtml), so llms.txt names it
    the same way.

    Parameters
    ----------
    data : dict
        The data dict.

    Returns
    -------
    str
        e.g. "- **Centre psychiatrique d'orientation et d'accueil (CPOA)**,
        Hôpital Sainte-Anne, ... Tél. 01 45 65 81 09 ..." and its page link.
    """
    c = data["cpoa"]
    item = structure_md({"n": c["name"], "a": c["addr"], "p": c["phones"], "note": c.get("note", "")})
    return f"{item}\n  {source_link(data, c['d'], c['page'])}"


def render_llms_txt(data: dict, dept_names: dict[str, str], experimental: set[str]) -> str:
    """
    Content of /llms.txt: the entry point an agent is handed.

    Parameters
    ----------
    data : dict
        The data dict.
    dept_names : dict[str, str]
        Name of each department, e.g. {"75": "Paris", "60": "Oise"}.
    experimental : set[str]
        Departments outside the Psycom guides, e.g. {"60", "02"}.

    Returns
    -------
    str
        Markdown following llmstxt.org: title, summary quote, then sections
        of links.
    """
    depts = sorted({c["d"] for c in data["communes"]})
    lines = [
        "# psymap",
        "",
        "> Secteur de psychiatrie (adulte « G » et enfant/adolescent « I ») d'une adresse, avec les "
        "structures (CMP, hôpitaux, urgences) qui le desservent. Île-de-France d'après les guides santé "
        "mentale du Psycom ; en expérimental, l'Oise et l'Aisne d'après l'arrêté de sectorisation de "
        "l'ARS, et le reste de la France métropolitaine d'après la carte nationale de l'ANAP (secteurs "
        "et établissement désigné, sans les CMP sauf dans le Nord, le Pas-de-Calais et la Somme, où ils "
        "viennent de l'annuaire F2RSM Psy, dans la plupart des secteurs d'Ille-et-Vilaine, d'après le "
        "CH Guillaume Régnier, et dans les secteurs adultes de Toulouse, d'après le CH Gérard Marchant).",
        "",
        CAVEAT,
        "",
        "## Comment trouver le secteur d'une adresse",
        "",
        "1. Ouvrez la page du département ci-dessous et trouvez-y la commune.",
        "2. La page de la commune donne ses secteurs adulte et enfant. Si la commune est découpée "
        "par rues (Paris, certaines grandes villes), cherchez la rue dans son tableau ; la colonne "
        "« Numéros » dit quels numéros sont concernés (vide : toute la rue).",
        "3. La page du secteur donne le CMP (porte d'entrée habituelle), les autres structures et les "
        "unités qui le desservent.",
        "",
        "Les codes de secteur se lisent ainsi : 75G16 = Paris, secteur adulte (G) n°16 ; 75I07 = "
        "Paris, secteur infanto-juvénile (I) n°7.",
        "",
        "## Urgences",
        "",
        "Île-de-France, en cas de doute ou d'urgence psychiatrique (service parisien, accueil régional) :",
        "",
        cpoa_md(data),
        "",
        "Ailleurs : 15 (SAMU).",
        "",
        "## Départements",
        "",
    ]
    for d in depts:
        tag = " (expérimental)" if d in experimental else ""
        lines.append(f"- [{d} {dept_names.get(d, d)}](/md/departement/{d}.md){tag}")
    lines += [
        "",
        "## Données brutes",
        "",
        "- [data.jsonl](/data.jsonl) : la base structurée de l'Île-de-France, de l'Oise et de "
        "l'Aisne (communes, rues, secteurs, structures), un objet JSON par ligne, celle que lit "
        "l'application. Format décrit dans le README du dépôt.",
        "- [france.jsonl](/france.jsonl) : les autres départements (carte ANAP), même format, à "
        "ajouter à data.jsonl (ses communes suivent celles de data.jsonl).",
        "- [Application web](/) : la même recherche pour une personne, dans un navigateur.",
        "",
        "## Sources",
        "",
    ]
    for g in data["guides"].values():
        lines.append(f"- [{source_name(g)}]({g['url']})")
    lines += ["", f"Données générées le {data['generated']}.", ""]
    return "\n".join(lines)


def render_departement(d: str, data: dict, dept_names: dict[str, str], experimental: set[str]) -> str:
    """
    Page of a department: its communes and its non-sector structures.

    Parameters
    ----------
    d : str
        Department code, e.g. "75".
    data : dict
        The data dict.
    dept_names : dict[str, str]
        Name of each department.
    experimental : set[str]
        Departments outside the Psycom guides.

    Returns
    -------
    str
        Markdown page.
    """
    name = dept_names.get(d, d)
    lines = [f"# {d} {name}", ""]
    if d in experimental:
        lines += ["Département expérimental : hors guides du Psycom.", ""]
    lines += [CAVEAT, ""]
    units = [u for u in data["units"] if u["d"] == d]
    for cat, label in UNIT_LABELS.items():
        group = [u for u in units if u["cat"] == cat]
        if not group:
            continue
        lines += [f"## Structures : {label}", ""]
        for u in group:
            lines.append(unit_md(u, data))
        lines.append("")
    lines += ["## Communes", ""]
    for c in data["communes"]:
        if c["d"] == d:
            cp = ", ".join(c["cp"])
            lines.append(f"- [{c['name']}]({commune_href(c)}) ({cp})")
    lines.append("")
    return "\n".join(lines)


def unit_md(u: dict, data: dict) -> str:
    """
    A unit (structure listed outside the sector blocks) as a list item.

    Parameters
    ----------
    u : dict
        Entry of data["units"].
    data : dict
        The data dict.

    Returns
    -------
    str
        Its structure, then its sub-category, age, the sectors it serves
        and its source page on the following line.
    """
    extra = [x for x in (u.get("sub"), AGE_LABELS.get(u.get("age", ""))) if x]
    if u.get("s"):
        extra.append("secteurs " + ", ".join(sector_link(code, data) for code in u["s"]))
    extra.append(source_link(data, src_key(u), u["page"]))
    return structure_md(u["st"][0]) + "\n  " + " ; ".join(extra)


def issues_md(data: dict, issues: list[dict]) -> list[str]:
    """
    Section listing some issues with their sources.

    Mirrors issuesHtml of web/common.js (same heading, one item per issue
    followed by its source links).

    Parameters
    ----------
    data : dict
        The data dict.
    issues : list[dict]
        From issues.place_issues.

    Returns
    -------
    list[str]
        Lines, [] for no issue, e.g. ["## Sources en désaccord ou
        imprécises", "", "- Le quartier « Guilheméry » ... [Quartiers des
        CMP : ..., page 2](...)", ""].
    """
    if not issues:
        return []
    lines = ["## Sources en désaccord ou imprécises", ""]
    for i in issues:
        links = " ; ".join(source_link(data, key, page, what) for key, page, what in i["src"])
        lines.append(f"- {i['text']} {links}")
    return [*lines, ""]


def render_commune(c: dict, streets: list[list], data: dict) -> str:
    """
    Page of a commune: its sectors, and its street table if it has one.

    Parameters
    ----------
    c : dict
        Entry of data["communes"].
    streets : list[list]
        Rows of data["streets"] of this commune: [label, commune index,
        qualifier, ranges, adult, child, index page].
    data : dict
        The data dict.

    Returns
    -------
    str
        Markdown page.
    """
    lines = [f"# {c['name']} ({c['d']})", "", f"Code INSEE {c['insee']}, code(s) postal(aux) {', '.join(c['cp'])}."]
    if c.get("alias"):
        lines.append(f"Aussi appelée : {', '.join(c['alias'])}.")
    lines += ["", CAVEAT, ""]
    lines += issues_md(data, place_issues(issues=data.get("issues", []), insee=c["insee"]))
    if c["parts"]:
        lines += ["## Secteurs", ""]
        for p in c["parts"]:
            label = p["label"] if p.get("part") else c["name"]
            lines.append(f"- **{label}** : adulte {sector_link(p['a'], data)}, enfant {sector_link(p['c'], data)}")
            # A part with its own source (Lomme, an ANAP part of Lille whose
            # commune cites the street tool) cites it, as partSources of
            # web/results.js does.
            key = p.get("g") or src_key(c)
            if "pc" in p:
                # Arrêté of an ARS: adult and child tables on different pages,
                # or two documents, the child one in "gc" (commune_checks.fill_absent).
                lines.append(f"  {source_link(data, key, p['page'], 'adulte')} ; {source_link(data, p.get('gc', key), p['pc'], 'enfant')}")
            else:
                lines.append(f"  {source_link(data, key, p['page'])}")
        # An official document confirming the map's sectors (commune_checks.py).
        if c.get("chk"):
            # The sector confirmations first, then those of the hospital only.
            links = [source_link(data, x[1], x[2], check_label(x)) for x in sorted(c["chk"], key=lambda x: not is_sector_check(x))]
            lines.append(f"- Recoupement : {' ; '.join(links)}")
        lines.append("")
    if streets:
        lines += [
            "## Rues",
            "",
            "La commune est découpée par rues. « Numéros » : numéros de la rue concernés, vide pour toute la rue.",
            "",
            "| Rue | Numéros | Adulte | Enfant | Page |",
            "|---|---|---|---|---|",
        ]
        guide = data["guides"][src_key(c)]
        for label, _, qual, _, adult, child, page, *extra in streets:
            # A street table (street_tables) links each street's result
            # in the hospital's tool, a Psycom index its PDF page.
            url = link_url(guide, page) if "link" in guide else f"{guide['url']}#page={page}"
            # The child sector of some Toulouse numbers is blank in the source.
            child_cell = f"[{child}]({sector_href(child)})" if child else "non précisé"
            adult_cell = f"[{adult}]({sector_href(adult)})"
            # An adult sector from another source than the index (the GHU
            # Paris map, ghu_map.py), with the guide's when it differs.
            for x in extra:
                adult_cell += f" ({esc_cell(source_link(data, x['g'], 0))}{esc_cell('. ' + x['n']) if 'n' in x else ''})"
            lines.append(
                f"| {esc_cell(label)} | {esc_cell(qual)} | {adult_cell} | {child_cell} "
                f"| [{page}]({url}) |"
            )
        where = "résultat de chaque voie dans l'" if "link" in guide else "index des rues du "
        lines += ["", f"Pages : {where}{source_name(guide)}.", ""]
    if not c["parts"] and not streets:
        lines += ["Commune absente des sources : aucun secteur connu.", ""]
    return "\n".join(lines)


def render_secteur(code: str, data: dict, communes: list[str], units: list[dict]) -> str:
    """
    Page of a sector: its structures, the units serving it, its communes.

    Parameters
    ----------
    code : str
        Sector code, e.g. "75G16".
    data : dict
        The data dict.
    communes : list[str]
        Markdown links to the communes (wholly or partly) in the sector.
    units : list[dict]
        Entries of data["units"] whose "s" names this sector.

    Returns
    -------
    str
        Markdown page.
    """
    s = data["sectors"][code]
    kind = "adulte" if code[2] == "G" else "enfants et adolescents"
    lines = [f"# Secteur {code} ({kind})", ""]
    if s.get("att"):
        lines += [s["att"], ""]
    lines += [CAVEAT, "", "## Structures du secteur", ""]
    if s["st"]:
        lines += ["Le CMP (centre médico-psychologique) est la porte d'entrée habituelle.", ""]
        lines += [structure_md(st) for st in s["st"]]
    else:
        # ANAP sectors outside the 59, 62 and 80: the map gives the
        # établissement, not its CMPs.
        lines.append(NO_STRUCTURE)
    lines += ["", source_link(data, src_key(s), s["page"])]
    if s["shared"]:
        lines.append(f"Bloc commun avec {', '.join(sector_link(x, data) for x in s['shared'])}.")
    if not s["own"]:
        lines.append("Pas de page propre dans le guide : coordonnées tirées d'une liste intersectorielle.")
    lines.append("")
    lines += issues_md(data, place_issues(issues=data.get("issues", []), code=code))
    if units:
        lines += ["## Autres structures desservant ce secteur", ""]
        lines += [unit_md(u, data) for u in units]
        lines.append("")
    if communes:
        lines += ["## Communes du secteur", "", "En tout ou partie (voir la page de la commune).", ""]
        lines += [f"- {x}" for x in communes]
        lines.append("")
    return "\n".join(lines)


# Shown for a sector whose source lists no structure (ANAP map), same text
# as the app (web/results.js sectorHtml).
NO_STRUCTURE = "Pas de coordonnées dans la source : contactez l'établissement désigné pour connaître le CMP du secteur."


def render_pages(data: dict, dept_names: dict[str, str], experimental: set[str]) -> dict[str, str]:
    """
    Every Markdown page of the site.

    Parameters
    ----------
    data : dict
        The data dict, as read by datafile.read_data.
    dept_names : dict[str, str]
        Name of each department, e.g. {"75": "Paris", "02": "Aisne"}.
    experimental : set[str]
        Departments outside the Psycom guides, flagged as such.

    Returns
    -------
    dict[str, str]
        Path relative to the site root (no leading "/") -> content, e.g.
        {"llms.txt": "# psymap ...", "md/commune/75115.md": "# Paris 15e ..."}.
    """
    streets_of: dict[int, list[list]] = defaultdict(list)
    # Sector -> commune indices, from the commune parts and the street rows
    # (a Paris arrondissement is split by street only).
    in_sector: dict[str, set[int]] = defaultdict(set)
    for row in data["streets"]:
        streets_of[row[1]].append(row)
        in_sector[row[4]].add(row[1])
        in_sector[row[5]].add(row[1])
    for i, c in enumerate(data["communes"]):
        for p in c["parts"]:
            in_sector[p["a"]].add(i)
            in_sector[p["c"]].add(i)
    units_of: dict[str, list[dict]] = defaultdict(list)
    for u in data["units"]:
        for code in u.get("s", []):
            units_of[code].append(u)

    pages = {"llms.txt": render_llms_txt(data, dept_names, experimental)}
    for d in sorted({c["d"] for c in data["communes"]}):
        pages[f"md/departement/{d}.md"] = render_departement(d, data, dept_names, experimental)
    for i, c in enumerate(data["communes"]):
        pages[commune_href(c)[1:]] = render_commune(c, streets_of[i], data)
    for code in data["sectors"]:
        communes = [f"[{data['communes'][i]['name']}]({commune_href(data['communes'][i])})" for i in sorted(in_sector[code])]
        pages[sector_href(code)[1:]] = render_secteur(code, data, communes, units_of[code])
    return pages
