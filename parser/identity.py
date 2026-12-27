"""
Identity of the structures printed several times in the guides.

The same structure is often printed in several places: the CPOA of
Sainte-Anne is in the emergency list of every guide and in the Paris offer
of care, a CMP is both in its sector block and in an intersector list. The
copies are rarely written the same way, e.g. for the CPOA:

    name "Centre psychiatrique d'orientation et d'accueil (CPOA)"
    addr "Hôpital Sainte-Anne : 1, rue Cabanis - 75014 Paris"       (75 p30)

    name "Centre psychiatrique d'orientation et d'accueil (CPOA) Hôpital Sainte-Anne"
    addr "1, rue Cabanis, 75014 Paris"                              (75 p157)

    name "Centre psychiatrique d'orientation et d'accueil (CPOA)"
    addr "1, rue Cabanis - 75014 Paris"                             (77, 78, 91, 95)

The web app used to compare the exact address strings, so a search for
"cpoa" gave five results and a sector card could list the CPOA twice.

`assign_identities` gives every structure printed more than once the same
group number, written as the key "k" of its data file entry; the app
(web/structure-search.js structureId) uses it as the identity of the structure. Two
structures are the same when:

- their phones are the same set (order and copies ignored);
- their address core is the same: the normalized address from the street
  number to the postcode, so a site name before the street ("Hôpital
  Sainte-Anne :", "Site Fernand Widal,") and the punctuation do not count,
  while a building or a floor between them does ("1 rue cabanis pavillon e
  75014" is not "1 rue cabanis 75014");
- the words of one label are all in the other label, the label being the
  name followed by the address text before the street number: "CPOA" is in
  "CPOA Hôpital Sainte-Anne", and "SAU Hôpital Necker" is in "Service
  d'accueil des urgences (SAU) Hôpital Necker". The address text counts
  because the guides sometimes put the service there: "Grand Hôpital de
  l'Est Francilien" / "Site de Coulommiers, Urgences pédiatriques, 4, rue
  Gabriel Péri" is not "Grand Hôpital de l'Est Francilien" / "Site de
  Coulommiers, Urgences psychiatriques, 4, rue Gabriel Péri" (same
  switchboard 01 64 65 39 98). Requiring inclusion rather than equality
  also keeps apart "UNITÉ D'HOSPITALISATION 1 - CHSF" and "UNITÉ
  D'HOSPITALISATION 2 - CHSF" (01 61 69 61 69, Corbeil-Essonnes). The
  names alone must include each other as well, so a site name in the
  address does not make a service the copy of the site: "CMP République"
  is not "Unité intersectorielle de thérapie familiale" / "CMP République,
  39, avenue de la République" although its words are in that label;
- the extra words of the longer label say nothing about the age of the
  patients (AGE_WORD_PREFIXES): "Urgences" and "Urgences pédiatriques" of
  the Rambouillet hospital share a switchboard but are two services, while
  "Centre de prévention du suicide (CPS)" and "Centre de prévention du
  suicide (CPS) Pôle de psychogérontologie" are one.

Inclusion cannot simply be chained into groups: the bare
hospital "CENTRE HOSPITALIER LÉON BINET" is in both "HOSPITALISATION
COMPLÈTE - CENTRE HOSPITALIER LÉON BINET" and "UNITÉ D'HOSPITALISATION
PSYCHIATRIQUE - CENTRE HOSPITALIER LÉON BINET" (same switchboard), and
chaining through it would merge two services. So the groups are built
around the longest labels (the ones included in no other): every label
joins the longest label that includes it when there is exactly one, and
stays alone when there are several. The five CPOA copies above end in one
group because their longest labels have the same words:

    {"centre", "psychiatrique", ..., "cpoa", "hopital", "sainte", "anne"}
        (p30: name + address prefix; p157: name alone)
    {"centre", "psychiatrique", ..., "cpoa"}
        (77, 78, 91, 95: included in the above, joins it)

The records are not merged into one: a unit belongs to the guide and the
list it was printed in (`d`, `cat`, `s`, `z` decide on which sector cards
it shows), and every copy keeps its own source page. Only the identity is
shared, and the app shows each group once.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from communes import normalize_name

POSTCODE_RE = re.compile(r"^\d{5}$")
STREET_NUMBER_RE = re.compile(r"^\d{1,4}$")
# Words that tell which patients a service is for: two labels that differ by
# one of them are two services even when one label includes the other.
# Prefixes of normalized words (no accents, lower case), e.g. "pedia" covers
# "pediatrie", "pediatrique", "pediatriques". "ado" alone would also catch
# "adossees" ("Urgences généralistes adossées à des lits de psychiatrie").
AGE_WORD_PREFIXES = (
    "pedia",
    "pedopsy",
    "enfan",
    "infant",
    "adolesc",
    "adulte",
    "jeune",
    "juvenil",
    "mineur",
    "bebe",
    "perinat",
    "geria",
    "geronto",
    "senior",
)
# "age" as a word prefix would catch "agence", so the forms of "âgé" are
# listed whole ("Équipe mobile psychiatrie du sujet âgé").
AGE_WORDS = frozenset({"age", "agee", "ages", "agees"})


def split_address(address: str) -> tuple[str, str]:
    """
    Split an address into the text before the street and the place itself.

    Parameters
    ----------
    address : str
        Address as written in the guide.

    Returns
    -------
    tuple[str, str]
        The normalized words before the first street number (a site, a
        service), and the normalized words from the street number to the
        postcode (the place). When the street number or the postcode is
        missing, the prefix is empty and the place is the whole address.

    Examples
    --------
    >>> split_address("Hôpital Sainte-Anne : 1, rue Cabanis - 75014 Paris")
    ('hopital sainte anne', '1 rue cabanis 75014')
    >>> split_address("1, rue Cabanis, Pavillon E, 75014 Paris")
    ('', '1 rue cabanis pavillon e 75014')
    >>> split_address("Place du Chapitre, 91190 Gif-sur-Yvette")
    ('', 'place du chapitre 91190 gif sur yvette')
    """
    words = normalize_name(address).split()
    end = next((i for i, w in enumerate(words) if POSTCODE_RE.match(w)), None)
    start = next((i for i, w in enumerate(words) if STREET_NUMBER_RE.match(w)), None)
    if end is None or start is None or start > end:
        return "", " ".join(words)
    return " ".join(words[:start]), " ".join(words[start : end + 1])


def includes(longer: frozenset[str], shorter: frozenset[str]) -> bool:
    """
    Whether the label `shorter` is a copy of the label `longer`.

    Parameters
    ----------
    longer, shorter : frozenset[str]
        Normalized words of two labels (name and address prefix).

    Returns
    -------
    bool
        True when every word of `shorter` is in `longer` and the extra words
        of `longer` say nothing about the age of the patients.

    Examples
    --------
    >>> includes(frozenset({"urgences", "pediatriques"}), frozenset({"urgences"}))
    False
    >>> includes(frozenset({"cps", "pole", "psychogerontologie"}), frozenset({"cps"}))
    True
    >>> includes(frozenset({"cpoa", "hopital", "sainte", "anne"}), frozenset({"cpoa"}))
    True
    """
    if not shorter <= longer:
        return False
    return not any(w in AGE_WORDS or w.startswith(AGE_WORD_PREFIXES) for w in longer - shorter)


def _entries(sectors: dict[str, dict], units: list[dict]) -> Iterator[dict]:
    """Every structure entry ("st" items) of the sectors, then of the units."""
    for sector in sectors.values():
        yield from sector["st"]
    for unit in units:
        yield from unit["st"]


def assign_identities(sectors: dict[str, dict], units: list[dict]) -> int:
    """
    Set the key "k" of the structures printed more than once (in place).

    See the module docstring for when two structures are the same. Group
    numbers start at 0 and follow the order of the data file; structures
    printed once get no "k" (the app then compares their exact name,
    address and phones), which keeps the file small.

    Parameters
    ----------
    sectors : dict[str, dict]
        Data file sectors (see build_data.py), modified in place.
    units : list[dict]
        Data file units, modified in place.

    Returns
    -------
    int
        Number of groups.

    Examples
    --------
    >>> a = {"n": "CPOA", "a": "Hôpital X : 1, rue Y - 75014 Paris", "p": ["01 1", "01 2"]}
    >>> b = {"n": "CPOA Hôpital X", "a": "1, rue Y, 75014 Paris", "p": ["01 2", "01 1"]}
    >>> c = {"n": "CMP", "a": "1, rue Y, 75014 Paris", "p": ["01 1", "01 2"]}
    >>> assign_identities({"75G01": {"st": [a, c]}}, [{"st": [b]}])
    1
    >>> a["k"], b["k"], "k" in c
    (0, 0, False)
    """
    entries = list(_entries(sectors, units))
    # Candidates are bucketed by phones and address core, so names are only
    # compared within a bucket (a few entries) instead of all pairs (3000+).
    buckets: dict[tuple, list[int]] = {}
    for i, e in enumerate(entries):
        # Without a phone there is too little to tell two places apart.
        if e["p"]:
            buckets.setdefault((frozenset(e["p"]), split_address(e["a"])[1]), []).append(i)

    parent = list(range(len(entries)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for members in buckets.values():
        # Key of an entry: the words of its name, and the words of its label
        # (name and address prefix). Entries with the same key are copies.
        keys: dict[tuple[frozenset[str], frozenset[str]], list[int]] = {}
        for i in members:
            name = normalize_name(entries[i]["n"])
            prefix, _ = split_address(entries[i]["a"])
            # An empty name would be included in every name.
            if name:
                keys.setdefault((frozenset(name.split()), frozenset(f"{name} {prefix}".split())), []).append(i)
        for same in keys.values():
            for i in same[1:]:
                parent[find(i)] = find(same[0])

        def contains(longer: tuple, shorter: tuple) -> bool:
            # The names must include each other too, not only the labels: the
            # bare "CMP République" is in the label of "Unité intersectorielle
            # de thérapie familiale" / "CMP République, 39, avenue de la
            # République" (it is hosted there, with the CMP phone), but it is
            # another service.
            return longer != shorter and includes(longer[0], shorter[0]) and includes(longer[1], shorter[1])

        longest = [key for key in keys if not any(contains(o, key) for o in keys)]
        for key, same in keys.items():
            if key in longest:
                continue
            tops = [o for o in longest if contains(o, key)]
            # Included in two different services: the label is too vague to
            # tell which one it is (the bare hospital name of a switchboard).
            if len(tops) == 1:
                parent[find(same[0])] = find(keys[tops[0]][0])

    roots: dict[int, list[int]] = {}
    for i in range(len(entries)):
        roots.setdefault(find(i), []).append(i)
    groups = [g for g in roots.values() if len(g) > 1]
    groups.sort(key=min)
    for k, group in enumerate(groups):
        for i in group:
            entries[i]["k"] = k
    return len(groups)
