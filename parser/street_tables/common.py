"""
Helpers shared by the street tables: street type words and name rewriting, the
row readers of the tables, the parsing of the house numbers, the reading and
writing of their CSV and the scraping of the search forms of their tools.
"""

import csv
import hashlib
import html
import re
from collections.abc import Callable
from pathlib import Path

# Street type words of the Tours options, lower case, with their spelling in
# the labels ("Bd" and "boulevard" both give "boulevard").
TYPES = {
    "rue": "rue", "allée": "allée", "place": "place", "impasse": "impasse", "avenue": "avenue",
    "passage": "passage", "square": "square", "chemin": "chemin", "cour": "cour", "cours": "cours",
    "mail": "mail", "bd": "boulevard", "boulevard": "boulevard", "quai": "quai",
    "rond-point": "rond-point", "rond point": "rond-point", "promenade": "promenade", "route": "route",
    "carrefour": "carrefour", "jardin": "jardin", "galerie": "galerie", "pont": "pont",
    "esplanade": "esplanade", "carroi": "carroi", "caroi": "carroi", "chaussée": "chaussée",
    "groupe": "groupe", "ruelle": "ruelle", "parvis": "parvis", "galeries": "galeries",
    # Those of the Rouen list, and its abbreviations.
    "rampe": "rampe", "résidence": "résidence", "sente": "sente", "cité": "cité", "cavée": "cavée",
    "presqu’île": "presqu’île", "triège": "triège", "trémie": "trémie", "tour": "tour", "porte": "porte",
    "parc": "parc", "espace": "espace", "enclave": "enclave", "côte": "côte",
    "centre commercial": "centre commercial", "av.": "avenue", "pl.": "place", "imp.": "impasse",
    "pass.": "passage", "bvd": "boulevard", "rte": "route",
    # Those of the Le Mans tool, in capitals without accents.
    "allee": "allée", "cite": "cité", "lieu-dit": "lieu-dit", "escalier": "escalier", "passerelle": "passerelle",
    # Those of the Orléans tool, and its abbreviations.
    "venelle": "venelle", "sentier": "sentier", "ven": "venelle", "imp": "impasse", "pl": "place",
    "pass": "passage", "r": "rue", "all": "allée", "av": "avenue", "cloître": "cloître", "clos": "clos",
    # Those of the Tarbes list.
    "ch.": "chemin", "chem.": "chemin", "q.": "quai", "résid.": "résidence",
    # Those of the Grenoble list.
    "stade": "stade", "montée": "montée", "traverse": "traverse", "placette": "placette", "voie": "voie",
    "échangeur": "échangeur", "jardins": "jardins",
}

# Articles dropped in front of a name, as in the Psycom indexes ("Abeilles
# rue" for "rue des Abeilles"). Longest first.
ARTICLE_RE = re.compile(r"^(?:de la|de l[’'‘]|des|du|de|d[’'‘]|l[’'‘]|la|le|les|aux|au)(?:\s+|$|(?<=[’'‘]))", re.IGNORECASE)

# Words kept in lower case when a name in capitals is rewritten.
SMALL_WORDS = {"d", "l", "de", "du", "des", "la", "le", "les", "et", "sur", "sous", "en", "aux", "au"}


def _title(name: str) -> str:
    """
    A name with its words in capitals in title case.

    >>> _title("GARE DU CANAL"), _title("SAINT-AVERTIN"), _title("ANCIENS D’AFRIQUE")
    ('Gare du Canal', 'Saint-Avertin', 'Anciens d’Afrique')
    >>> _title("ALBERT 1er"), _title("66ème régiment d’infanterie")
    ('Albert 1er', '66ème régiment d’infanterie')
    """
    tokens = re.split(r"([ \-’'‘])", name)
    return "".join(
        t if not t.isupper() else t.lower() if i and t.lower() in SMALL_WORDS else t[:1] + t[1:].lower()
        for i, t in enumerate(tokens)
    )


def _kind(inner: str) -> tuple[str | None, str]:
    """
    The street type starting the parenthesis of a street (None if none) and
    the rest of it.

    >>> _kind("rue Clément"), _kind("av. de"), _kind("Général")
    (('rue', 'Clément'), ('avenue', 'de'), (None, 'Général'))
    """
    for word in sorted(TYPES, key=len, reverse=True):
        if inner.lower() == word or inner.lower().startswith(word + " "):
            return TYPES[word], inner[len(word):].strip()
    return None, inner


def unique_rows(label: Callable[[str], list[tuple[str, str]]], adult: str) -> Callable[[list[dict[str, str]]], list[tuple[str, str, str, str, int]]]:
    """
    The "rows" of a PDF list with columns page, voie and `adult` (the adult
    sector or CMP of the street), as (label, qualifier, adult, "", page), a
    row per label of `label(voie)`.

    The lists repeat some streets (Reims: "André Gide (rue)" twice, "Gerbert
    impair(1-7)" and "impair(1 7)"): a repeated label, qualifier and adult
    is kept once, at its first page.
    """

    def rows_of(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, int]]:
        out = {}
        for r in rows:
            for lab, q in label(r["voie"]):
                out.setdefault((lab, q, r[adult]), (lab, q, r[adult], "", int(r["page"])))
        return list(out.values())

    return rows_of


def mulhouse_qualifier(numbers: str) -> str:
    """
    The Montreuil-style qualifier of the house numbers of a Mulhouse street.

    A parity followed by no number is a whole side ("PAIRS"), written as a
    range when other ranges follow or precede it (a lone parity word at the
    end is ambiguous to parse_qualifier).

    >>> mulhouse_qualifier(" IMPAIRS 1 À 19 - + N° PAIRS"), mulhouse_qualifier(" PAIRS")
    ('Impairs 1 > 19 - Pairs 2 > Fin', 'PAIRS')
    >>> mulhouse_qualifier(" impairs 3 à 73 et 119 à 143N° pairs 10 à la fin")
    'Impairs 3 > 73 - Impairs 119 > 143 - Pairs 10 > Fin'
    >>> mulhouse_qualifier("impairs début à 27 -  N° pairs 4 à 18"), mulhouse_qualifier(" 45"), mulhouse_qualifier("9 à 47)")
    ('Impairs 1 > 27 - Pairs 4 > 18', '45 > 45', '9 > 47')
    >>> mulhouse_qualifier(" pairs et impairs jusqu'au N° 65"), mulhouse_qualifier(" pairs et impairs à compter du  N° 65")
    ('1 > 65', '65 > Fin')
    """
    s = re.sub(r"\s+", " ", numbers.lower().replace("n°", " ").replace(".", " ").replace(")", " "))
    s = s.replace("pairs et impairs", "").replace("à la fin", "à fin")
    s = re.sub(r"jusqu'au (\d+)", r"1 à \1", s)
    s = re.sub(r"à compter du (\d+)", r"\1 à fin", s)
    parts, parity = [], ""
    for m in re.finditer(r"(impairs?|pairs?)|(\d+|début)(?: ?à ?(\d+|fin))?", s):
        if m.group(1):
            parity = "Impairs" if m.group(1).startswith("i") else "Pairs"
            if not re.match(r" ?(?:\d|début)", s[m.end():]):
                parts.append(parity)
                parity = ""
            continue
        first = "1" if m.group(2) == "début" else m.group(2)
        parts.append(f"{parity} {first} > {(m.group(3) or first).capitalize()}".lstrip())
    if len(parts) == 1 and parts[0] in ("Pairs", "Impairs"):
        return parts[0].upper()
    return " - ".join({"Pairs": "Pairs 2 > Fin", "Impairs": "Impairs 1 > Fin"}.get(p, p) for p in parts)


def type_last(name: str) -> str | None:
    """
    The label of a street reading "Type article name", the type put last
    without the article like the Psycom indexes; None if no type word starts
    it or nothing follows the type.

    >>> type_last("Rue de l'Abbé Didelot"), type_last("Grande Rue"), type_last("Place")
    ('Abbé Didelot rue', None, None)
    """
    kind, given = _kind(name)
    if not kind or not given:
        return None
    given = ARTICLE_RE.sub("", given, count=1)
    return f"{given[:1].upper()}{given[1:]} {kind}"


def street_rows(label: Callable[[str], list[tuple[str, str]]], page: Callable[[str], int | str] = int) -> Callable[[list[dict[str, str]]], list[tuple[str, str, str, str, int | str]]]:
    """
    The "rows" of a table with columns id, voie, adulte and enfant (the CMPs
    of the tool), as (label, qualifier, adult CMP, child CMP, page), a row
    per label of `label(voie)`, the page being `page(id)`.
    """
    return lambda rows: [(lab, q, r["adulte"], r["enfant"], page(r["id"])) for r in rows for lab, q in label(r["voie"])]


def select_options(page: str, select: str, value: str = r"\d+") -> list[tuple[str, str]]:
    """
    The (value, label) options of the select of a search form whose opening
    tag contains `select` (its id or name), without the empty option. `value`
    is the pattern of the option values (numeric ids by default; r'[^"]+' for
    forms whose values are slugs or names).

    >>> select_options('<select name="rue"><option value="">Toutes</option><option value="1" >11 NOVEMBRE (RUE DU)</option></select>', 'name="rue"')
    [('1', '11 NOVEMBRE (RUE DU)')]
    >>> select_options('<select id="communes" data-choices><option value="">-</option><option value="l-abergement"\\n >L&#039;Abergement</option></select>', 'id="communes"', r'[^"]+')
    [('l-abergement', "L'Abergement")]
    """
    m = re.search(r"<select[^>]*" + re.escape(select) + r".*?</select>", page, re.S)
    if m is None:
        raise ValueError(f"no select {select!r} in the page: it changed")
    return options(m.group(0), value)


def options(markup: str, value: str = r"\d+") -> list[tuple[str, str]]:
    """
    The (value, label) of the `<option>` tags of `markup` whose value matches
    the pattern `value`, unescaped: the body of select_options, also used on
    option lists that come without their select (FacetWP facets).

    >>> options('<option value="bouaye">BOUAYE (44340)</option><option value="">-</option>', r'[^"]+')
    [('bouaye', 'BOUAYE (44340)')]
    """
    return [
        (html.unescape(v), html.unescape(label).strip())
        for v, label in re.findall(r'<option value="(' + value + r')"[^>]*>([^<]*)', markup)
    ]


def form_build_id(page: str, form: str = "") -> str:
    """
    The "form_build_id" of a Drupal form, which the next post of the form
    sends: the first of the page, or of the first form whose opening tag
    contains `form` (a page can hold several forms).

    >>> form_build_id('<input type="hidden" name="form_build_id" value="form-x1" />')
    'form-x1'
    >>> form_build_id('<form id="a"><input name="form_build_id" value="form-a" /></form><form class="b"><input name="form_build_id" value="form-b" />', 'class="b"')
    'form-b'
    """
    m = re.search("<form[^>]*" + re.escape(form) + '.*?name="form_build_id" value="([^"]+)"' if form else 'name="form_build_id" value="([^"]+)"', page, re.DOTALL)
    if m is None:
        raise ValueError("no form_build_id in the page: it changed")
    return m.group(1)

def line_triples(text: str, second: re.Pattern, third: re.Pattern) -> list[tuple[str, str, str]]:
    """
    The (line, next line, line after) of a PDF page text whose two next lines
    match `second` and `third`, the layout of the street lists (a street,
    then its codes, each on its own line).

    >>> line_triples("NOM\\nAbbé Miroy (rue)\\n4\\n51G06\\njuin 2013\\n", re.compile(r"\\d+"), re.compile(r"51G\\d\\d"))
    [('Abbé Miroy (rue)', '4', '51G06')]
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return [
        (lines[i], lines[i + 1], lines[i + 2])
        for i in range(len(lines) - 2)
        if second.fullmatch(lines[i + 1]) and third.fullmatch(lines[i + 2])
    ]


def write_table(path: Path, rows: list[dict[str, str]]) -> str:
    """Write a street table CSV (columns: the keys of the first row) and return its SHA-256."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_table(path: Path) -> list[dict[str, str]]:
    """The rows of a street table CSV, e.g. ``[{"id": "9600", "voie": "BELLE-ISLE (rue de)", "cmp": "..."}]``."""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
