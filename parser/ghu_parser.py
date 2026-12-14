# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf", "fonttools", "click", "loguru"]
# ///
"""
Alternative names of the Paris structures, from the GHU Paris guide.

The Psycom guides name most Paris structures after their type only ("CMP",
"CATTP", "HJ"). The GHU Paris (the hospital group that runs most of the Paris
adult and child psychiatry) publishes its own "Guide des structures"
(January 2024, 44 pages, made with Microsoft Publisher) where the same places
carry a proper name: the 75G05 "CMP" at 7 rue de Bucarest is printed there as
"Centre Médico-Psychologique (CMP) Amsterdam". Patients and professionals
search for "cmp amsterdam", so these names are added to the data file as
search aliases (the web app displays and matches them, it never replaces the
Psycom name).

Layout of the GHU PDF, as found with `page.get_text("dict")`:

- A structure title is bold CenturyGothic, size 10, colored (blue 0x1f699e,
  sometimes gray 0x808080): "Centre Médico-Psychologique (CMP) Amsterdam".
  Long titles wrap on two lines ("Centre d'Accueil ... Denise" / "Grey
  (CATTP)", "Hospi-" / "talisation").
- Right below come one or several sites, each an address line ending with a
  postcode and city ("7, rue de Bucarest - 75008 Paris", possibly prefixed by
  a sector label "Secteur 75G22 : ") and "Tél : ..." lines.
- Category titles are plural ("Centres Médico-Psychologiques (CMP)") and are
  followed by one site per sector: they name nothing, so they are skipped.
- Arrondissement and sector headings are size 12, "Hospitalisation" is a
  title like any other (generic, so it never gives an alias).

Matching rules (`match_aliases`), precision first, because a wrong alias sends
a patient to the wrong place:

1. A GHU entry and a Psycom structure must share a phone number. Phones that
   are switchboards are ignored: a phone carried by more than two different
   street addresses, in the GHU guide or among the Psycom structures. (A
   phone printed with two titles or two addresses is not enough to drop it:
   the CMP Amsterdam phone is also given for the CEO SPOT at another
   address, and rules 2 and 3 tell them apart.)
2. When both have an address, the street number and a street-name word must
   agree (after removing accents and case). A missing Psycom address is
   accepted (the phone alone decides).
3. Both names must say what the structure is (CMP, CATTP, hospital de jour,
   AFT...) and the types must overlap: a CATTP that shares the phone of a CMP
   must not give its name to the CMP, and a title that states no type
   ("Unité de Gérontopsychiatrie", "NineTeen") is too risky to be used.
4. The alias is kept only if it brings a meaningful word the Psycom name
   does not already have ("Amsterdam"). Generic words (centre, médico,
   psychologique, jour, accueil...) never count. "Centre Médico-Psychologique
   (CMP) Amsterdam" is shortened to "CMP Amsterdam".
5. When several GHU entries qualify for one structure with different alias
   texts, the match is ambiguous and nothing is added.

Run `python parser/ghu_parser.py survey` to review the aliases found.

Written with Claude Code.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import click
import fitz
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent))
from communes import normalize_name  # noqa: E402
from hdf_parser import postcode_comma  # noqa: E402
from paths import OUT_FILE, PDF_DIR  # noqa: E402
from pdf_fonts import open_pdf  # noqa: E402
from sector_parser import extract_phones, split_fax  # noqa: E402

# Phone numbers are normalized by sector_parser.normalize_phone through
# extract_phones, so they are comparable with the ones of the data file.

# The sha256 is the one of the file downloaded on 2026-12-08. The GHU website
# answers 403 to non-browser user agents: send a Firefox User-Agent. Even
# then the server sometimes cuts the response short (http.client.
# IncompleteRead after ~4 MB out of 4320720 bytes): retry, and compare the
# hash.
# No "archive" (Wayback Machine copy, see build_data.GUIDES): the only
# snapshot (20261214113241) is another, smaller file (3.9 MB, probably cut
# short by the same server), so `check-sources` reports it as missing.
# TODO: save it again on web.archive.org and add it once its hash matches.
GHU_GUIDE = {
    "url": "https://www.ghu-paris.fr/sites/default/files/media/downloads/Guide%20des%20structures%20GHU_2024.pdf",
    "sha256": "0f9aed27a0e221f6ec2b2a4da7ea9f9392029f0360909f680de2478a5d19c0b8",
    "edition": "janvier 2024",
}


# Colors of structure titles (see module docstring) and their font size. The
# size-12 headings and the 11-pt intro text are excluded by the size window.
TITLE_COLORS = {0x1F699E, 0x808080}
TITLE_SIZE = (9.5, 10.5)

# A line with a 5-digit postcode is an address.
ADDRESS_RE = re.compile(r"\b\d{5}\b")
# "Secteur 75G22 : " / "Secteur 75G17 –18 " label in front of an address.
SECTOR_LABEL_RE = re.compile(r"^Secteurs?\s+\S+(?:\s*[-–]\s*\d+)?\s*[:|\-–]*\s*", re.IGNORECASE)
# "- Pôle 7ème arrondissement" suffix of a title (it names the hospital pole).
POLE_SUFFIX_RE = re.compile(r"\s*-\s*Pôle\b.*$")
# Plural category titles that introduce one site per sector.
PLURAL_WORDS = {
    "centres", "hopitaux", "unites", "consultations", "equipes", "ateliers",
    "foyers", "appartements", "services", "structures",
}  # fmt: skip

# Words that do not identify a place: they are in nearly every title.
GENERIC_WORDS = {
    # French function words
    "de", "du", "des", "la", "le", "les", "l", "d", "et", "a", "au", "aux", "en", "pour", "sur", "dans", "ou",
    # structure types and what they say about the care
    "centre", "centres", "medico", "psychologique", "psychologiques", "cmp", "cattp", "attp", "hdj", "hj",
    "hopital", "hopitaux", "jour", "accueil", "therapeutique", "therapeutiques", "temps", "partiel", "unite",
    "unites", "hospitalisation", "equipe", "equipes", "mobile", "consultation", "consultations", "foyer",
    "postcure", "soins", "soin", "service", "aft", "familial", "permanent", "crise", "cac", "cap", "atelier",
    "intersectoriel", "intersectorielle", "intersectoriels", "intersectorielles", "psychiatrie",
    "psychiatrique", "psychiatriques", "adulte", "adultes", "enfant", "enfants", "adolescent", "adolescents",
    "sujet", "age", "agee", "agees", "personnes", "pole", "site", "secteur", "arrondissement", "arr",
    "ieme", "eme", "er", "ere", "paris", "antenne", "direction", "pedopsychiatrie", "ans",
}  # fmt: skip

# "19", "19e", "19eme": numbers and ordinals alone never justify an alias.
WEAK_NUMBER_RE = re.compile(r"^\d+(?:e|eme|er|ere)?$")

# What a structure is, to forbid giving a CATTP name to a CMP. Patterns apply
# to normalize_name output.
TYPE_PATTERNS = {
    "cmp": r"\bcmp\b|medico psychologique",
    "cattp": r"\bcattp\b|\battp\b|accueil therapeutique",
    "hj": r"\bhdj\b|\bhj\b|hopital de jour|centre de jour",
    "hospi": r"hospitalisation",
    "aft": r"\baft\b|accueil familial",
    "crise": r"\bcac\b|\bcap\b|accueil et de crise|accueil permanent|centre de crise",
    "postcure": r"postcure",
    "mobile": r"equipe mobile|unite mobile|\bempsa\b|\bemmad\b|\beliahs\b|\bemili\b|\bempp\b",
}

# Street words that carry no identity ("rue", "de la"...).
STREET_NOISE = {
    "rue", "avenue", "av", "boulevard", "bd", "bld", "place", "quai", "passage", "impasse", "allee", "square",
    "cite", "villa", "route", "chemin", "cours", "porte", "esplanade", "parvis", "mail", "bis", "ter",
    "de", "du", "des", "la", "le", "les", "l", "d", "et", "paris", "general", "docteur", "dr",
}  # fmt: skip
STREET_TYPE_RE = re.compile(
    r"\b(rue|avenue|av|boulevard|bd|bld|place|quai|passage|impasse|allee|square|cite|villa|route|chemin|cours|"
    r"porte|esplanade|parvis|mail)\b"
)

# More than this many Psycom addresses on one phone: it is a switchboard.
MAX_ADDRESSES_PER_PHONE = 2


@dataclass
class GhuEntry:
    """
    One site of a structure in the GHU guide.

    Parameters
    ----------
    name : str
        Title as printed, whitespace normalized ("Centre Médico-Psychologique
        (CMP) Amsterdam").
    address : str
        Address as "7, rue de Bucarest, 75008 Paris".
    phones : list[str]
        Phones normalized like the data file ("01 48 78 05 21"), fax excluded.
    page : int
        1-based PDF page.
    """

    name: str
    address: str
    phones: list[str] = field(default_factory=list)
    page: int = 0


def ghu_guide_path() -> Path:
    """
    Local path of the GHU guide PDF.

    Returns
    -------
    Path
        Path in the (git-ignored) data directory; it may not exist, download
        it from `GHU_GUIDE["url"]` with a browser User-Agent.
    """
    return PDF_DIR / "Guide des structures GHU_2024.pdf"


# ---------------------------------------------------------------------------
# Reading the PDF
# ---------------------------------------------------------------------------


@dataclass
class _Line:
    """A text line of the PDF with the style that decides what it is."""

    text: str
    bold: bool
    size: float
    color: int


def _lines(page: fitz.Page) -> list[_Line]:
    """
    Text lines of a page with their dominant style.

    The style of a line is the one of its longest span, so a small superscript
    ("7|ème|") does not decide it.

    Parameters
    ----------
    page : fitz.Page
        Page to read.

    Returns
    -------
    list[_Line]
        Non-empty lines in content-stream order.
    """
    out: list[_Line] = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):  # image blocks have no lines
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            main = max(spans, key=lambda s: len(s["text"].strip()))
            text = re.sub(r"\s+", " ", "".join(s["text"] for s in line["spans"]).replace("\x07", "")).strip()
            out.append(_Line(text, "Bold" in main["font"], main["size"], main["color"]))
    return out


def _is_title(line: _Line) -> bool:
    """Whether a line is (a part of) a structure title, by style only."""
    return (
        line.bold
        and line.color in TITLE_COLORS
        and TITLE_SIZE[0] <= line.size <= TITLE_SIZE[1]
        and not line.text.startswith(">>")  # ">> Site Perray Vaucluse"
    )


def _is_heading(line: _Line) -> bool:
    """Whether a line is an arrondissement / sector heading (size 12 or more)."""
    return line.bold and line.size >= 11.5


def _title_continues(previous: str, line: str) -> bool:
    """
    Whether a title line continues the previous title line.

    Examples from the guide: "Hospi-" / "talisation", "Centre d'Accueil
    Thérapeutique à Temps Partiel" / "(CATTP)", "... personnes âgées Denise"
    / "Grey (CATTP)", "...Parentalités Com-" / "plexes et Internationales".

    Parameters
    ----------
    previous : str
        Title text so far.
    line : str
        Next title-styled line.

    Returns
    -------
    bool
        True when both are the same title.
    """
    if previous.endswith("-") or previous.count("(") > previous.count(")"):
        return True
    if line.startswith("(") or line[:1].islower():
        return True
    # A title without its closing acronym followed by a short "Grey (CATTP)".
    return not previous.endswith(")") and line.endswith(")") and len(line.split()) <= 3 and "(" in line


def _join_title(previous: str, line: str) -> str:
    """Join two lines of a title, gluing words cut by a hyphen."""
    if previous.endswith("-") and line[:1].islower() and not previous.endswith(" -"):
        return previous[:-1] + line
    return f"{previous} {line}"


def _clean_title(title: str) -> str:
    """Strip list dashes, the pole suffix and "(voir p.11)" notes of a title."""
    title = re.sub(r"^[-•]\s*", "", title)
    title = POLE_SUFFIX_RE.sub("", title)
    title = re.sub(r"\s*voir p\.\s*\d+\s*$", "", title)
    return re.sub(r"\s+", " ", title).strip(" -")


def _is_category(title: str) -> bool:
    """
    Whether a title is a plural category heading ("Centres Médico-Psychologiques (CMP)").

    Parameters
    ----------
    title : str
        Cleaned title.

    Returns
    -------
    bool
        True when any word is a plural generic noun: the title names no place.
    """
    return bool(set(normalize_name(title).split()) & PLURAL_WORDS)


def _clean_address(text: str) -> str:
    """
    Normalize a GHU address line to "7, rue de Bucarest, 75008 Paris".

    Examples
    --------
    >>> _clean_address("Secteur 75G22 : 8, rue Jean Dollfus - 75018 Paris ")
    '8, rue Jean Dollfus, 75018 Paris'
    >>> _clean_address("4 avenue de la Porte de Saint-Ouen - 75018 Paris (enceinte l'hôpital)")
    '4 avenue de la Porte de Saint-Ouen, 75018 Paris'

    Parameters
    ----------
    text : str
        Line containing a postcode.

    Returns
    -------
    str
        Cleaned address.
    """
    text = SECTOR_LABEL_RE.sub("", text)
    text = re.sub(r"\s*\(.*$", "", text)  # "(enceinte l'hôpital ...)"
    text = postcode_comma(text)
    return re.sub(r"\s+", " ", text).strip(" ,")


def parse_ghu_guide(pdf_path: Path) -> list[GhuEntry]:
    """
    Read every titled site (name, address, phones) of the GHU guide.

    Walks the lines of each page in stream order, remembering the current
    title. Each address line starts a site that collects the phones of the
    following "Tél" lines, until the next address, title or heading. Sites
    under category titles (plural) or with no title are dropped. The
    arrondissement / sector headings reset the title, so that a stray title of
    the previous section never names the next one.

    Parameters
    ----------
    pdf_path : Path
        Path of the GHU guide PDF.

    Returns
    -------
    list[GhuEntry]
        Entries in document order, including generic titles ("Hospitalisation")
        which `match_aliases` filters out.
    """
    entries: list[GhuEntry] = []
    with open_pdf(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            title: str | None = None  # current cleaned title, None = none/category
            raw_title = ""  # title being accumulated over wrapped lines
            last_was_title = False
            current: GhuEntry | None = None
            for line in _lines(page):
                if _is_heading(line):
                    title, raw_title, last_was_title, current = None, "", False, None
                elif _is_title(line):
                    if last_was_title and _title_continues(raw_title, line.text):
                        raw_title = _join_title(raw_title, line.text)
                    elif last_was_title:
                        # A second title right below a title is its subtitle
                        # ("Centre Médico-Psychologique (CMP)" then "Diagnostic,
                        # guidance, thérapie, rééducation"): it describes the
                        # care, the structure keeps the first one.
                        continue
                    else:
                        raw_title = line.text
                    last_was_title, current = True, None
                    cleaned = _clean_title(raw_title)
                    title = None if _is_category(cleaned) or not cleaned else cleaned
                else:
                    last_was_title = False
                    if ADDRESS_RE.search(line.text) and not re.search(r"t[ée]l", line.text, re.IGNORECASE):
                        if title is None:
                            current = None
                            continue
                        current = GhuEntry(name=title, address=_clean_address(line.text), page=page_no)
                        entries.append(current)
                    elif current is not None and re.search(r"t[ée]l", line.text, re.IGNORECASE):
                        for phone in split_fax(line.text)[0]:
                            if phone not in current.phones:
                                current.phones.append(phone)
    entries = [e for e in entries if e.phones]
    logger.info("GHU guide: {} sites with a title and a phone", len(entries))
    return entries


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------


def street_key(address: str) -> tuple[set[int], set[str]] | None:
    """
    Street numbers and street-name words of an address, for comparisons.

    Examples
    --------
    >>> street_key("7, rue de Bucarest, 75008 Paris")
    ({7}, {'bucarest'})
    >>> street_key("24-26, rue d'Hauteville - 75010 Paris")
    ({24, 26}, {'hauteville'})
    >>> street_key("Site Sainte-Anne, 1, rue Cabanis, 75014 Paris, Hospitalisations")
    ({1}, {'cabanis'})

    Parameters
    ----------
    address : str
        Address in any of the guides' formats.

    Returns
    -------
    tuple[set[int], set[str]] | None
        (numbers, words) with numbers the street number or the bounds of a
        range ("24-26", "18/20") and words the identifying words after the
        street type, or None when no "number, street type name" is found.
    """
    norm = normalize_name(address)
    m = STREET_TYPE_RE.search(norm)
    if not m:
        return None
    before = re.findall(r"\d+", norm[: m.start()])
    if not before:
        return None
    # The number is the last digits group before the street type: "1 rue",
    # "24 26 rue"; a range gives two numbers. A floor ("2eme etage") would
    # appear earlier and is ignored by taking only the trailing run.
    trailing = re.search(r"((?:\d+\s+)*\d+)\s*(?:bis|ter)?\s*$", norm[: m.start()])
    numbers = {int(n) for n in re.findall(r"\d+", trailing.group(1))} if trailing else {int(before[-1])}
    # Street words stop at the postcode: what follows is a city or a note.
    street = re.split(r"\b\d{5}\b", norm[m.end() :])[0]
    words = {w for w in street.split() if not w.isdigit() and w not in STREET_NOISE}
    return numbers, words


def same_place(a: str, b: str) -> bool:
    """
    Whether two addresses can be the same place.

    Parameters
    ----------
    a, b : str
        Addresses. When one has no recognizable "number street" part, there
        is nothing to contradict the phone match, so it is accepted.

    Returns
    -------
    bool
        False only when both are readable and the street number or the street
        words disagree.
    """
    ka, kb = street_key(a), street_key(b)
    if ka is None or kb is None:
        return True
    return bool(ka[0] & kb[0]) and bool(ka[1] & kb[1])


def structure_types(name: str) -> set[str]:
    """Types (keys of `TYPE_PATTERNS`) a structure name states."""
    norm = normalize_name(name)
    return {t for t, pat in TYPE_PATTERNS.items() if re.search(pat, norm)}


def make_alias(ghu_name: str, psymap_name: str) -> str | None:
    """
    Alias to add to a Psycom structure, if the GHU name teaches something.

    Examples
    --------
    >>> make_alias("Centre Médico-Psychologique (CMP) Amsterdam", "CMP")
    'CMP Amsterdam'
    >>> make_alias("Centre Médico-Psychologique (CMP)", "CMP") is None
    True

    Parameters
    ----------
    ghu_name : str
        Title as printed in the GHU guide.
    psymap_name : str
        Name of the Psycom structure.

    Returns
    -------
    str | None
        The alias (a type acronym followed by the distinctive part when the
        title has the "Long type name (ACRONYM) distinctive part" shape,
        else the title as printed), or None when every non-generic word of
        the title is already in the Psycom name.
    """
    known = set(normalize_name(psymap_name).split())
    # Numbers and ordinals ("4 a 12 ans", "19eme") are too weak to justify an alias.
    new = [
        w for w in normalize_name(ghu_name).split() if w not in GENERIC_WORDS and w not in known and not WEAK_NUMBER_RE.match(w)
    ]
    if not new:
        return None
    # Typographic quotes around a name ("La Pomme") are noise in a search box.
    alias = re.sub(r"\s+", " ", re.sub(r"[«»\"]", " ", ghu_name)).strip()
    # "Centre Médico-Psychologique (CMP) Amsterdam" -> "CMP Amsterdam" when
    # the words before the acronym are all generic type words.
    m = re.match(r"^(.*?)\s*\(([A-Z][A-Za-z/]{1,7})\)\s*[-–]?\s*(.*)$", alias)
    if m and m.group(3) and set(normalize_name(m.group(1)).split()) <= GENERIC_WORDS:
        alias = f"{m.group(2)} {m.group(3)}"
    return alias


def match_aliases(entries: list[GhuEntry], sectors: dict) -> dict[tuple[str, int], list[str]]:
    """
    Map GHU names onto Paris structures of the data file, as search aliases.

    See the module docstring for the rules. In short: shared phone, readable
    addresses that agree, compatible structure types, an alias that brings a
    new meaningful word, and no ambiguity.

    Parameters
    ----------
    entries : list[GhuEntry]
        Result of `parse_ghu_guide`.
    sectors : dict
        `data["sectors"]` as read by `datafile.read_data`: each sector has
        "st", a list of {"n": name, "a": address, "p": [phones], ...}.

    Returns
    -------
    dict[tuple[str, int], list[str]]
        {(sector code, structure index): [alias, ...]}, Paris sectors only,
        structures without alias absent.
    """
    # Phones printed with many street addresses in the GHU guide are
    # switchboards. A phone on two titles or two addresses is kept: a CMP and
    # its CATTP share a secretariat, and type compatibility, address
    # agreement and the ambiguity rule decide.
    ghu_streets: dict[str, set[str]] = defaultdict(set)
    ghu_by_phone: dict[str, list[GhuEntry]] = defaultdict(list)
    for e in entries:
        key = street_key(e.address)
        for p in e.phones:
            ghu_streets[p].add(repr((sorted(key[0]), sorted(key[1]))) if key else e.address)
            ghu_by_phone[p].append(e)

    paris = [
        (code, i, s)
        for code, sector in sectors.items()
        if code.startswith("75")
        for i, s in enumerate(sector["st"])
    ]
    # Psycom side switchboard check: many different addresses on one phone.
    psy_addresses: dict[str, set[str]] = defaultdict(set)
    for _, _, s in paris:
        key = street_key(s.get("a", ""))
        for p in s.get("p", []):
            if key:
                psy_addresses[p].add(repr((sorted(key[0]), sorted(key[1]))))

    out: dict[tuple[str, int], list[str]] = {}
    for code, i, s in paris:
        types = structure_types(s["n"])
        by_alias: dict[str, str] = {}  # normalized alias -> alias
        for p in s.get("p", []):
            if len(ghu_streets.get(p, ())) > MAX_ADDRESSES_PER_PHONE or len(psy_addresses.get(p, ())) > MAX_ADDRESSES_PER_PHONE:
                continue
            for e in ghu_by_phone.get(p, []):
                if s.get("a") and not same_place(s["a"], e.address):
                    continue
                e_types = structure_types(e.name)
                if not types & e_types:  # also true when either has no type
                    continue
                alias = make_alias(e.name, s["n"])
                if alias:
                    by_alias.setdefault(normalize_name(alias), alias)
        if len(by_alias) == 1:
            out[(code, i)] = list(by_alias.values())
        elif len(by_alias) > 1:
            logger.warning("{} #{} {!r}: ambiguous GHU names {}, skipped", code, i, s["n"], sorted(by_alias.values()))
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


@click.group()
def cli() -> None:
    """Review the GHU Paris guide aliases."""


@cli.command()
@click.option("--pdf", "pdf_path", type=click.Path(path_type=Path), default=None, help="GHU PDF (default: data dir).")
@click.option(
    "--data", "data_path", type=click.Path(path_type=Path), default=OUT_FILE, help="Built data file."
)
@click.option("--entries/--no-entries", "show_entries", default=False, help="Also print every parsed GHU site.")
def survey(pdf_path: Path | None, data_path: Path, show_entries: bool) -> None:
    """Print the proposed (sector, Psycom name, alias) triples."""
    from datafile import read_data

    entries = parse_ghu_guide(pdf_path or ghu_guide_path())
    if show_entries:
        for e in entries:
            click.echo(f"p{e.page}\t{e.name}\t{e.address}\t{', '.join(e.phones)}")
    sectors = read_data(data_path)["sectors"]
    aliases = match_aliases(entries, sectors)
    for (code, i), names in sorted(aliases.items()):
        for alias in names:
            click.echo(f"{code}\t{sectors[code]['st'][i]['n']}\t{alias}")
    logger.info("{} aliases for {} structures", sum(map(len, aliases.values())), len(aliases))


if __name__ == "__main__":
    cli()
