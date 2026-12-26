"""
Match the commune names printed in the Psycom guides to the official list
(geo.api.gouv.fr), and parse Paris house-number qualifiers.

Why canonicalize: the web app looks communes up by official name, INSEE code
and postcode, while the guides contain:

- typos and old names: "Montcourt-Fromonville" (Moncourt-Fromonville),
  "Périgny-sur-Yerres" (Périgny), "Éragny" (Éragny-sur-Oise);
- communes split between sectors: "Étampes Est" / "Étampes Ouest",
  "Saint-Denis (sud)", "Montreuil-sous-Bois (canton nord)";
- broken glyphs in the 93 guide, where the "B" of some fonts is lost:
  "ondy" (Bondy), "Les Pavillons-sous- ois" (Les Pavillons-sous-Bois).

The matching is: exact match on a normalized form, then a unique word-prefix
match, then a fuzzy match (difflib) with a high cutoff.
"""

from __future__ import annotations

import difflib
import re
import unicodedata

# Trailing words that name a part of a commune split between sectors.
PART_SUFFIX_RE = re.compile(r"^(.*?)\s+(Est|Ouest|Nord|Sud)$", re.IGNORECASE)
# "Saint-Denis (nord-est, nord-ouest)" -> part "nord-est, nord-ouest".
PART_PAREN_RE = re.compile(r"^(.*?)\s*\(([^)]*)\)\s*$")

# difflib ratio needed for a fuzzy match. "ondy" vs "bondy" is 0.89 and
# "saint remy la vanne" vs "saint remy de la vanne" is 0.93, while two distinct
# communes of the same department rarely exceed 0.8.
FUZZY_CUTOFF = 0.8
LIGATURES = str.maketrans({"œ": "oe", "Œ": "Oe", "æ": "ae", "Æ": "Ae"})


def normalize_name(name: str) -> str:
    """
    Normalize a place name for comparisons.

    Lower case, no accents, punctuation and apostrophes turned into spaces,
    "St"/"Ste" expanded.

    Examples
    --------
    >>> normalize_name("L’Île Saint-Denis")
    'l ile saint denis'
    >>> normalize_name("St-Ouen")
    'saint ouen'
    >>> normalize_name("Marcq-en-Barœul")
    'marcq en baroeul'

    Parameters
    ----------
    name : str
        Raw name.

    Returns
    -------
    str
        Normalized name.
    """
    # Apostrophes first: "L’Île" must become "l ile", not "lile" (the
    # typographic apostrophe has no ASCII decomposition and would vanish).
    name = re.sub(r"[’'`´]", " ", name)
    # Ligatures have no ASCII decomposition either: "Barœul" would become "barul".
    name = name.translate(LIGATURES)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"[^a-z0-9]+", " ", name).strip()
    name = re.sub(r"\bst\b", "saint", name)
    name = re.sub(r"\bste\b", "sainte", name)
    return name


def postcodes(communes: dict[str, list[dict]]) -> dict[tuple[str, str], str]:
    """
    (department, normalized commune name) -> first postcode of the commune.

    >>> postcodes({"67": [{"nom": "Val-de-Moder", "codesPostaux": ["67350", "67590"]}]})
    {('67', 'val de moder'): '67350'}
    """
    return {(d, normalize_name(c["nom"])): c["codesPostaux"][0] for d, found in communes.items() for c in found}


def label_postcode(name: str, postcode: dict[tuple[str, str], str], depts: list[str]) -> str | None:
    """
    The postcode of a commune name in the only one of `depts` having it,
    None if none or several do.

    >>> codes = {("34", "ganges"): "34190", ("30", "sauve"): "30610", ("34", "fos"): "34320", ("30", "fos"): "30000"}
    >>> [label_postcode(n, codes, ["34", "30"]) for n in ("GANGES", "SAUVE", "FOS", "NULLE PART")]
    ['34190', '30610', None, None]
    """
    found = [postcode[d, normalize_name(name)] for d in depts if (d, normalize_name(name)) in postcode]
    return found[0] if len(found) == 1 else None


def split_part(label: str) -> tuple[str, str]:
    """
    Split a guide commune label into the commune and the part of it.

    Examples
    --------
    >>> split_part("Saint-Denis (sud)")
    ('Saint-Denis', 'sud')
    >>> split_part("Étampes Est")
    ('Étampes', 'Est')
    >>> split_part("Aubervilliers")
    ('Aubervilliers', '')

    Parameters
    ----------
    label : str
        Commune label as printed in the index.

    Returns
    -------
    tuple[str, str]
        Commune name and part ("" when the whole commune is in one sector).
    """
    m = PART_PAREN_RE.match(label)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    m = PART_SUFFIX_RE.match(label)
    if m:
        return m.group(1).strip(), m.group(2)
    return label.strip(), ""


def match_commune(label: str, official: list[dict]) -> tuple[dict | None, str]:
    """
    Find the official commune of a guide label.

    Parameters
    ----------
    label : str
        Commune label as printed in the guide ("Saint-Denis (sud)", "ondy").
    official : list[dict]
        Official communes of the department, as returned by geo.api.gouv.fr
        ({"nom": ..., "code": ..., "codesPostaux": [...]}).

    Returns
    -------
    tuple[dict | None, str]
        The official commune (None when nothing matches, e.g. a commune merged
        into another since the guide was printed) and the part of the commune
        ("" for whole communes).
    """
    base, part = split_part(label)
    key = normalize_name(base)
    by_key = {normalize_name(c["nom"]): c for c in official}
    if key in by_key:
        return by_key[key], part
    # Word-prefix match in either direction: "saint ouen" -> "saint ouen sur
    # seine", "montreuil sous bois" -> "montreuil", "perigny sur yerres" ->
    # "perigny". Only accepted when unique, so "saint" alone matches nothing.
    prefix = [
        c
        for k, c in by_key.items()
        if k.startswith(key + " ") or key.startswith(k + " ")
    ]
    if len(prefix) == 1:
        return prefix[0], part
    close = difflib.get_close_matches(key, list(by_key), n=1, cutoff=FUZZY_CUTOFF)
    if close:
        return by_key[close[0]], part
    return None, part


# One element of a Paris qualifier: "1-49", "51-FIN", "13BIS-FIN", "2",
# "IMPAIRS", "PAIRS". The suffix BIS/TER/QUATER is ignored: 13bis is treated as 13,
# which is the safe side (the user sees the raw qualifier anyway).
RANGE_RE = re.compile(r"^(\d+)(?:BIS|TER|QUATER|B|T)?(?:-(\d+|FIN)(?:BIS|TER|QUATER|B|T)?)?$", re.IGNORECASE)
# One range of a Montreuil qualifier once arrows are normalized: "2>84", "109>Fin".
ARROW_RANGE_RE = re.compile(r"^(\d+)(?:>(\d+|FIN))?$", re.IGNORECASE)
# Montreuil qualifiers use arrows; "ʑ" is the same arrow with a broken glyph.
ARROW_RE = re.compile(r"\s*[>ʑ]\s*")
PARITY_WORDS = {"IMPAIRS": 1, "IMPAIR": 1, "PAIRS": 0, "PAIR": 0}


def parse_qualifier(qualifier: str) -> list[list[int | None]] | None:
    """
    Parse a house-number qualifier into ranges.

    Two notations exist:

    - Paris: "1-111, 2-132". The parity of a range is the parity of its first
      number (odd numbers 1 to 111 and even numbers 2 to 132), and the next
      row of the street gives "113-FIN, 134-320".
    - Montreuil: "Pairs 2 > 84 - Impairs 1 > 105". The parity is explicit,
      a range without "Pairs"/"Impairs" covers both sides ("1 > 37 BIS").
      A trailing lone parity word ("Pairs 2 > 24 Impairs") is ambiguous (all
      odd numbers, or the odd numbers facing 2-24?), so such qualifiers are
      left unparsed for the user to read.

    Examples
    --------
    >>> parse_qualifier("1-111, 2-132")
    [[1, 1, 111], [0, 2, 132]]
    >>> parse_qualifier("51-FIN, 48-FIN")
    [[1, 51, None], [0, 48, None]]
    >>> parse_qualifier("IMPAIRS, 26-FIN")
    [[1, 1, None], [0, 26, None]]
    >>> parse_qualifier("2")
    [[0, 2, 2]]
    >>> parse_qualifier("")
    []
    >>> parse_qualifier("Pairs 86 ʑ 354 - Impairs 109 ʑ Fin")
    [[0, 86, 354], [1, 109, None]]
    >>> parse_qualifier("38 > 84 Impairs 85 > 93")
    [[None, 38, 84], [1, 85, 93]]
    >>> parse_qualifier("Pairs 2 > 24 Impairs") is None
    True
    >>> parse_qualifier("21 - 23- 25")
    [[None, 21, 21], [None, 23, 23], [None, 25, 25]]

    Parameters
    ----------
    qualifier : str
        Raw qualifier ("" for a whole street).

    Returns
    -------
    list[list[int | None]] | None
        One `[parity, first, last]` per element: parity 1 for odd, 0 for even,
        None for both; `last` None for "FIN" (end of the street). Empty list
        for a whole street, None if the qualifier could not be parsed (the app
        then shows the raw text and lets the user decide).
    """
    if ARROW_RE.search(qualifier) or re.search(r"\d\s*-\s+\d", qualifier):
        return parse_arrow_qualifier(qualifier)
    out: list[list[int | None]] = []
    for part in re.split(r"[,;]?\s+|,", qualifier.strip()):
        if not part:
            continue
        up = part.upper()
        if up in PARITY_WORDS:
            out.append(parity_side(PARITY_WORDS[up]))
            continue
        m = RANGE_RE.match(part)
        if not m:
            return None
        first = int(m.group(1))
        out.append([first % 2, first, range_end(first, m.group(2))])
    return out


def parity_side(parity: int) -> list[int | None]:
    """Range covering a whole side of the street: all odd or all even numbers."""
    return [parity, parity, None]


def range_end(first: int, end: str | None) -> int | None:
    """Last number of a range: same as `first` if absent, None for "FIN"."""
    if end is None:
        return first
    if end.upper() == "FIN":
        return None
    return int(end)


def parse_arrow_qualifier(qualifier: str) -> list[list[int | None]] | None:
    """
    Parse the Montreuil arrow notation (see `parse_qualifier`).

    Parameters
    ----------
    qualifier : str
        Raw qualifier containing ">" (or its broken glyph "ʑ").

    Returns
    -------
    list[list[int | None]] | None
        Ranges, or None if a token is not understood.
    """
    # "2 > 84 - Impairs 1 > 105" -> ["2>84", "Impairs", "1>105"]: arrows are
    # glued to their numbers first, so the remaining "-" are separators.
    tokens = [t for t in re.split(r"[\s,;]+|-", ARROW_RE.sub(">", qualifier.strip())) if t]
    out: list[list[int | None]] = []
    parity: int | None = None
    pending_word = False
    for tok in tokens:
        up = tok.upper()
        if up in PARITY_WORDS:
            if pending_word:
                return None
            parity, pending_word = PARITY_WORDS[up], True
            continue
        if up in ("BIS", "TER", "QUATER"):
            continue
        m = ARROW_RANGE_RE.match(tok)
        if not m:
            return None
        first = int(m.group(1))
        out.append([parity if pending_word else None, first, range_end(first, m.group(2))])
        # A parity word applies to the single range that follows it: in
        # "38 > 84 Impairs 85 > 93" the bare "38 > 84" covers both sides.
        pending_word = False
    # A parity word not followed by a range is ambiguous (see parse_qualifier).
    if pending_word:
        return None
    return out
