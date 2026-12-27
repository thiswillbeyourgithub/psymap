"""
Streets of Tours (CHRU, data/streets-tours.csv), whose label parser also
reads the Psycom-like labels of Rouen and Reims.
"""

from .common import ARTICLE_RE, SMALL_WORDS, _kind, _title

# "n° impairs" and the like, as the qualifiers of the Psycom indexes.
PARITY = {"n° impairs": "IMPAIRS", "n° pairs": "PAIRS", "côté pair": "PAIRS"}


def tours_label(raw: str) -> tuple[str, str]:
    """
    The label and qualifier of a street option of the Tours tool.

    The options read "NAME (type article first name) tail"; the label puts
    the type last, without the article, like the Psycom indexes. A tail
    other than a parity is kept as the qualifier, read by the user.

    Examples
    --------
    >>> tours_label("ABEILLES (rue des)")
    ('Abeilles rue', '')
    >>> tours_label("ADER (rue Clément)")
    ('Clément Ader rue', '')
    >>> tours_label("ARC (rue Jeanne d’)")
    ('Jeanne d’Arc rue', '')
    >>> tours_label("HEURTELOUP (Bd) n° pairs")
    ('Heurteloup boulevard', 'PAIRS')
    >>> tours_label("SAINT LAZARE (avenue) côté Sanitas")
    ('Saint Lazare avenue', 'côté Sanitas')
    >>> tours_label("PRESLE (impasse 57 rue de la)")
    ('57 rue de la Presle impasse', '')
    >>> tours_label("NOBEL (rond point Alfred)")
    ('Alfred Nobel rond-point', '')
    >>> tours_label("BOSC (rue du docteur)")
    ('Docteur Bosc rue', '')
    >>> tours_label("SINGE VERT (du)"), tours_label("CARPENTIER (Général)")
    (('Singe Vert', ''), ('Général Carpentier', ''))

    Options cut short by the source:

    >>> tours_label("DUBOURG (allée Charles"), tours_label("CHANTELOUP rue)"), tours_label("NATIONALE")
    (('Charles Dubourg allée', ''), ('Chanteloup rue', ''), ('Nationale', ''))
    """
    raw = " ".join(raw.split())
    if "(" not in raw and ")" in raw:
        # "CHANTELOUP rue)": the "(" is lost.
        head, tail = raw.split(")", 1)
        name, _, inner = head.rpartition(" ")
    else:
        name, _, rest = raw.partition("(")
        inner, _, tail = rest.partition(")")
    name, inner, tail = name.strip(), inner.strip(), tail.strip()
    kind, inner = _kind(inner)
    given = ARTICLE_RE.sub("", inner, count=1)
    # "rue du docteur": "Docteur Bosc rue", but "rue et voie": "et voie Narvik rue".
    if given.split(" ")[0] not in SMALL_WORDS:
        given = given[:1].upper() + given[1:]
    full = _title(name)
    if given:
        full = given + full if given.endswith(("’", "'", "‘")) else f"{given} {full}"
    label = f"{full} {kind}" if kind else full
    return label, PARITY.get(tail.lower(), tail)


def tours_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, int]]:
    """The rows of data/streets-tours.csv as (label, qualifier, adult CMP, child CMP, page)."""
    return [(*tours_label(r["voie"]), r["cmp"], "", int(r["id"])) for r in rows]
