"""
Contact details on the lines of a guide (see sector_parser.py): phone and
fax numbers, addresses, floors and emails.
"""

from __future__ import annotations

import re

# A French phone number, with optional separators: "01 45 65 64 00",
# "01.45.65.64.00", "0145656400".
# The guides separate digit pairs with spaces, dots, no-break spaces, and in
# recent guides thin spaces (U+2009) or narrow no-break spaces (U+202F).
SEP = r"[ .   ]"
# Toll-free numbers are printed in 4-3-3 groups: "0800 971 721" (93 guide
# p82), "Tel public : 0800 835 790" (92 guide p25).
PHONE_RE = re.compile(rf"(?<!\d)(?:0\d(?:{SEP}?\d{{2}}){{4}}|08\d\d{SEP}?\d{{3}}{SEP}?\d{{3}})(?!\d)")
# After a full number the guides sometimes list siblings by their last digits:
# "01 46 74 31 09 / 31 11 / 31 12" or "01 41 44 38 87/38 88".
PHONE_SUFFIX_RE = re.compile(rf"^{SEP}*[/-]{SEP}*((?:\d{{2}}{SEP}?){{1,4}})(?!\d)")
# "01 45 65 64 00 fax 01 45 65 64 01", "fax : 01 69 25 43 88": everything
# after the label is a fax number.
FAX_RE = re.compile(r"\bfax\b\s*:?", re.IGNORECASE)

POSTCODE_RE = re.compile(r"\b(7[5789]|9[1-5])\d{3}\b")
# "31-33, rue Henri Rochefort" is an address, but "2 - 18 ans" is an age range
# (see `AGE_RE`), hence the comma or space required after "\d+-\d+".
ADDRESS_START_RE = re.compile(
    r"^(\d+[\s,]|\d+\s?(bis|ter|[A-D])\b|\d+-\d+[\s,]|(rue|avenue|av\.|bd|boulevard|place|allée|chemin|"
    r"route|quai|square|impasse|cours|esplanade|parvis|villa|cité|résidence|rond-point|"
    r"promenade|passage|sentier|mail)\b)",
    re.IGNORECASE,
)
# Age ranges of child structures ("2 - 18 ans", "0 à 3 ans"): a note, never an
# address.
AGE_RE = re.compile(r"\d+\s*ans\b", re.IGNORECASE)
# Opening hours ("24 heures sur 24, 7 jours sur 7", "8 h 30-18 h 30"): a note,
# never an address, although they start with a number like "13, rue ...".
HOURS_RE = re.compile(r"^\d+\s*(h|heures?|jours?)\b", re.IGNORECASE)
# Location inside a site ("6e étage", "Bâtiment Jean Delay"): part of the
# address, never a structure name.
FLOOR_RE = re.compile(
    r"^(\d+\s*(er|re|e|ème|ème)\s+étage|rez-de-|bâtiment|bat\.|pavillon|niveau|aile|escalier)",
    re.IGNORECASE,
)
# "mail 92g01-thoretton@eps-" (92 guide) or a plain "x@y.fr" line. Some
# guides have a broken "@" glyph extracted as "ʧ".
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*")
# "Site Henri Ey", "Site Sainte-Anne": a hospital site, written like a name.
SITE_RE = re.compile(r"^Site\s+\S")
# Second half of an email cut at a hyphen or a dot: "rogerprevot.fr".
EMAIL_TAIL_RE = re.compile(r"^[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}$")


def normalize_phone(raw: str) -> str:
    """
    Normalize a phone number to "01 23 45 67 89", or "0800 971 721" for the
    toll-free numbers, which are always printed that way.

    Examples
    --------
    >>> normalize_phone("01.45.65.64.00")
    '01 45 65 64 00'
    >>> normalize_phone("0800971721")
    '0800 971 721'

    Parameters
    ----------
    raw : str
        Phone as found in the text.

    Returns
    -------
    str
        Normalized number.
    """
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("080"):
        return f"{digits[:4]} {digits[4:7]} {digits[7:]}"
    return " ".join(digits[i : i + 2] for i in range(0, 10, 2))


def extract_phones(line: str) -> list[str]:
    """
    Extract all phone numbers of a text line, expanding shortened siblings.

    Examples
    --------
    >>> extract_phones("01 46 74 31 09 / 31 11 / 31 12")
    ['01 46 74 31 09', '01 46 74 31 11', '01 46 74 31 12']
    >>> extract_phones("01 45 65 77 75 / 01 45 65 80 05")
    ['01 45 65 77 75', '01 45 65 80 05']

    Parameters
    ----------
    line : str
        Text line.

    Returns
    -------
    list[str]
        Normalized numbers.
    """
    out: list[str] = []
    pos = 0
    while True:
        m = PHONE_RE.search(line, pos)
        if not m:
            break
        base = normalize_phone(m.group(0))
        out.append(base)
        pos = m.end()
        # Expand "/ 31 11" style suffixes that only give the last pairs.
        while True:
            rest = line[pos:].lstrip(" /-   ")
            if PHONE_RE.match(rest):
                break  # a full number follows: the outer loop handles it
            sm = PHONE_SUFFIX_RE.match(line[pos:])
            if not sm:
                break
            suffix = re.sub(r"\D", "", sm.group(1))
            if len(suffix) % 2 or len(suffix) >= 10:
                break
            digits = base.replace(" ", "")
            sibling = normalize_phone(digits[: 10 - len(suffix)] + suffix)
            out.append(sibling)
            pos += sm.end()
    return out


def split_fax(line: str) -> tuple[list[str], list[str]]:
    """
    Split the numbers of a line into phones and fax numbers.

    Examples
    --------
    >>> split_fax("01 45 65 64 00 fax 01 45 65 64 01")
    (['01 45 65 64 00'], ['01 45 65 64 01'])
    >>> split_fax("fax : 01 69 25 43 88")
    ([], ['01 69 25 43 88'])

    Parameters
    ----------
    line : str
        Text line.

    Returns
    -------
    tuple[list[str], list[str]]
        Phones found before the "fax" label, numbers found after it.
    """
    m = FAX_RE.search(line)
    if not m:
        return extract_phones(line), []
    return extract_phones(line[: m.start()]), extract_phones(line[m.end() :])


def is_address(line: str) -> bool:
    """
    Tell whether a line looks like a street address or a postcode line.

    Parameters
    ----------
    line : str
        Text line.

    Returns
    -------
    bool
        True for "31-33, rue Henri Rochefort" or "75017 Paris", False for an
        age range like "2 - 18 ans", opening hours like "24 heures sur 24"
        or a phone line ("01 41 32 24 20" starts with a number too).

    Examples
    --------
    >>> is_address("13, rue du Sahel"), is_address("24 heures sur 24, 7 jours sur 7")
    (True, False)
    >>> is_address("01 41 32 24 20")
    False
    """
    if AGE_RE.search(line) or HOURS_RE.match(line) or PHONE_RE.match(line):
        return False
    return bool(POSTCODE_RE.search(line)) or bool(ADDRESS_START_RE.match(line))


def set_floor(address_lines: list[str], floor: str) -> list[str]:
    """
    Put a floor into a site address, replacing the floor of the site.

    Example: the site "15, avenue de la Porte de Choisy / 1er étage / 75013
    Paris" has a unit "Secteur 75G19 / 3e étage", whose address must read
    "15, avenue de la Porte de Choisy, 3e étage, 75013 Paris".

    Parameters
    ----------
    address_lines : list[str]
        Address lines of the site.
    floor : str
        Floor or building line of the unit.

    Returns
    -------
    list[str]
        New address lines: the floor goes before the postcode line.
    """
    out = [a for a in address_lines if not FLOOR_RE.match(a)]
    at = next((i for i, a in enumerate(out) if POSTCODE_RE.search(a)), len(out))
    return out[:at] + [floor] + out[at:]


def extract_email(lines: list[str], i: int) -> tuple[str, int]:
    """
    Read the email address starting at line `i`, joining a wrapped one.

    Examples of wrapped emails: "mail 92g01-thoretton@eps-" / "rogerprevot.fr"
    gives "92g01-thoretton@eps-rogerprevot.fr" (the hyphen is part of the
    domain, the break comes after it).

    Parameters
    ----------
    lines : list[str]
        Block lines.
    i : int
        Index of the line holding the "@" (or its broken "ʧ" glyph).

    Returns
    -------
    tuple[str, int]
        The email ("" if none could be read) and the number of lines used.
    """
    text = lines[i].replace("ʧ", "@")
    m = EMAIL_RE.search(text)
    if not m:
        return "", 1
    email = m.group(0)
    nxt = lines[i + 1] if i + 1 < len(lines) else ""
    # The address continues on the next line when it stops right after a
    # hyphen or a dot, or has no dot after the "@" yet ("x@eps-").
    cut = email.endswith(("-", ".")) or "." not in email.split("@")[1]
    if cut and EMAIL_TAIL_RE.match(nxt):
        return email + nxt, 2
    return email.rstrip("."), 1


def is_url_piece(line: str, continues: bool = False) -> bool:
    """
    Tell whether a line is a website or a piece of a wrapped one.

    Websites are not kept, but their wrapped tails used to end up in the
    notes: "www.eu-asso.fr/cmpp-camille-claudel-" / "et-jacques-prevert/" (93
    guide p34), "adef-residences.com/etablissement/" /
    "residence-handicap/la-maison-du-" / "pommier-pourpre/" (p118), or a
    website without "www." ("esatmetierstl.com/", p132). A piece is a single
    lower case token with a slash: addresses, names and notes have spaces or
    start in upper case or with a digit ("64/66, rue Robespierre").

    A website wrapped after a hyphen can go on with pieces without a slash:
    "www.sauvegarde93.fr/etap-ado-" / "service-accueil-ecoute-adolescents-"
    / "difficulte" (93 guide p82). These are only pieces when the caller
    says the line before was an unfinished website (`continues`): on its
    own a lower case token can be the wrapped end of a city ("Villeneuve-"
    / "la-Garenne").

    Parameters
    ----------
    line : str
        One line of a sector block.
    continues : bool
        Whether the line before was a website piece ending with "-" or "/".

    Returns
    -------
    bool
        True when the line is (part of) a website.

    Examples
    --------
    >>> [is_url_piece(x) for x in ["www.psycom.org", "marsoulan/", "64/66, rue Robespierre", "et/ou des proches"]]
    [True, True, False, False]
    >>> [is_url_piece("difficulte", continues=c) for c in (False, True)]
    [False, True]
    """
    text = line.strip()
    if text.lower().startswith(("www.", "http")):
        return True
    return " " not in text and "@" not in text and ("/" in text or continues) and text[:1].islower()


def dedupe_numbers(records: list[dict]) -> int:
    """
    Drop the phone and fax numbers a structure lists twice, keeping the
    first copy: two sources merged into one row, or a guide printing a
    number twice, used to show it twice on the same line (the Antoine
    Béclère emergency department, 01 45 37 42 16).

    Parameters
    ----------
    records : list[dict]
        Sectors and units, each with "st" structures ({"p": [...], "f":
        [...], ...}), changed in place.

    Returns
    -------
    int
        Numbers dropped.

    Examples
    --------
    >>> rec = {"st": [{"n": "SAU", "p": ["01 45 37 42 16", "01 45 37 42 16"], "f": ["01 1", "01 1"]}]}
    >>> dedupe_numbers([rec]), rec["st"][0]["p"], rec["st"][0]["f"]
    (2, ['01 45 37 42 16'], ['01 1'])
    """
    dropped = 0
    for rec in records:
        for s in rec.get("st", []):
            for key in ("p", "f"):
                if key in s:
                    kept = list(dict.fromkeys(s[key]))
                    dropped += len(s[key]) - len(kept)
                    s[key] = kept
    return dropped
