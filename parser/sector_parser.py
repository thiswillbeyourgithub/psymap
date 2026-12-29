"""
Parse the sector pages of the Psycom guides: for each sector code, find the
"SOINS SECTORISÉS / Secteur 75G04" block and extract its structures (CMP, HJ,
CATTP, hospitalisation...) with address, phone and fax numbers, emails and
descriptive notes.

We rely on the PDF content stream order (`page.get_text("dict")` without
sorting): in these InDesign exports it follows the logical reading flow of
each column, e.g.::

    SOINS SECTORISÉS
    Secteur 75G04
    Rattaché au GHU Paris psychiatrie
    & neurosciences
    CMP
    39, rue de Varenne
    75007 Paris
    01 45 65 64 00
    HJ
    ...
    STRUCTURES
    INTERSECTORIELLES          <- end of the sector block

which is much more reliable than reconstructing columns geometrically.

Text alone is ambiguous ("6e étage" or "Site Henri Ey" look like structure
names, "2 - 18 ans" looks like a street number), so every line also carries
the font style of its text (see `style_kind`). All the guides share the same
typographic conventions:

- structure names are colored and extra bold ("CMP Rochefort"),
- descriptions are italic ("Troubles aigus, subaigus", "2 - 18 ans"),
- addresses, phones, emails and in-block sector tags ("Secteur 75G19") are in
  a regular or light font,
- headings, attachments ("Rattaché au ...") and site names are bold.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from contact_details import AGE_RE, FLOOR_RE, POSTCODE_RE, SITE_RE, extract_email, extract_phones, is_address, is_url_piece, set_floor, split_fax
from guide_lines import Line, WHITE, furniture_length, is_section_end, join_lines, words_of
from sector_headings import Heading, HeadingScan, INLINE_SECTOR_RE, TAG_CONTINUATION_RE, TAG_RE, codes_overlap, find_block, is_heading, tag_codes
# Also imported from here by the tests.
from guide_lines import page_lines  # noqa: F401
from sector_headings import HEADING_RE, heading_codes  # noqa: F401

# The SAMU is listed with its short number alone on a bold line ("SAMU" /
# "15", 77, 78, 91 and 95 guides). Bare numbers on regular lines are index
# references and page numbers, hence the bold-only rule in parse_block.
SHORT_PHONES = {"15"}
# A structure name carrying its own acronym: in parentheses ("(CPOA)",
# "(CUMP 91)"), opening the name ("SAU Hôpital Armand Trousseau") or closing
# it ("Centre d'accueil et de crise CAC"). Site names have none, or only
# inside ("Siège social du CROUS de Paris"), which parse_block uses to tell a
# site from the next structure after a description.
OWN_ACRONYM_RE = re.compile(r"\([A-Z]{2,}[A-Z0-9 ]*\)|^[A-Z]{3,}\b|\b[A-Z]{3,}$")
# A line ending with a function word wraps a phrase onto the next line:
# "Centre hospitalier Intercommunal de" / "Villeneuve-Saint-Georges".
MID_PHRASE_RE = re.compile(r"(?:^|\s)(?:de|du|des|d’|d'|la|le|les|l’|l'|et|à|au|aux|en|sur)$", re.IGNORECASE)


# Page titles: "OFFRE DE SOINS ET D’ACCOMPAGNEMENTS CLASSÉE PAR ZONE DE
# PROXIMITÉ • 0-18 ANS", "... CLASSÉE PAR CATÉGORIE • 18 ANS ET +", and the
# 92 variant "OFFRE DE SOINS, D’ACCOMPAGNEMENTS ET D’ENTRAIDE, CLASSÉE PAR
# ZONE DE PROXIMITÉ" (styled like a structure name there).
TITLE_RE = re.compile(r"class[ée]e par (zone|cat[ée]gorie)", re.IGNORECASE)


def is_cmp_name(name: str) -> bool:
    """
    True for a "Centre médico-psychologique" style name (the usual entry
    point, listed first in a sector).

    >>> [is_cmp_name(n) for n in ("CMP Achères", "Centre médico-psychologique", "CMPEA Rambouillet", "Unité de préparation à la sortie (UPS)")]
    [True, True, True, False]
    """
    return bool(re.search(r"\bCMP\b|CENTRE M[ÉE]DICO|CMPP|CMP-?EA|CMPEA", name.upper()))


@dataclass
class Structure:
    """
    One care structure of a sector.

    Attributes
    ----------
    name : str
        Name lines joined ("CMP", "HJ", "Unités d'hospitalisation Site Henri
        Ey", "Unités d'hospitalisation « Sarah Bernhardt » - Unité d'entrants
        ouverte").
    address_lines : list[str]
        Address lines in reading order ("15, avenue de la Porte de Choisy",
        "3e étage", "75013 Paris"). See the `address` property.
    phones : list[str]
        Normalized phone numbers ("01 45 65 64 00"), fax excluded.
    fax : list[str]
        Fax numbers when labelled as such.
    emails : list[str]
        Email addresses.
    note_lines : list[str]
        Descriptive lines ("Troubles aigus, subaigus", "2 - 18 ans"). See the
        `note` property.
    owners : list[str]
        In a block shared by several sectors, the sectors this structure
        belongs to when the guide says so ("CMP Rochefort / Secteur 75G19"),
        else empty (it belongs to every sector of the block).
    site : str
        For a unit listed under a site header, the name of that site ("CMP
        Vaugirard" under "CMP Centre Eugène Millon", whose address it
        shares), else "".
    parent : Structure | None
        Site header this structure was split from, if any. Internal: lets the
        parser drop headers that only exist to give their address to units.
    """

    name: str = ""
    address_lines: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    fax: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    note_lines: list[str] = field(default_factory=list)
    owners: list[str] = field(default_factory=list)
    site: str = ""
    parent: "Structure | None" = field(default=None, repr=False, compare=False)

    @property
    def address(self) -> str:
        """
        Address lines joined with ", ", except a city wrapped after a hyphen
        ("92100 BOULOGNE-" + "BILLANCOURT"), which is joined back.
        """
        return join_lines(self.address_lines, sep=", ")

    @property
    def note(self) -> str:
        """Note lines joined into one text."""
        return join_lines(self.note_lines)

    @property
    def is_cmp(self) -> bool:
        """True for "Centre médico-psychologique" style entries (the usual entry point)."""
        return is_cmp_name(self.name)


@dataclass
class SectorInfo:
    """
    The parsed block of one sector.

    Attributes
    ----------
    code : str
        Sector code ("75G04").
    pdf_page : int
        1-based physical PDF page of the "Secteur XXX" heading.
    attachment : str
        "Rattaché à ..." line(s), i.e. the hospital running the sector.
    structures : list[Structure]
        Structures listed in the block.
    shared_with : list[str]
        Other codes of the heading when the block is shared
        ("Secteurs 75G14, 75G15, 75G16").
    own_block : bool
        False when the sector has no "SOINS SECTORISÉS" block and its info
        comes from an "INTERSECTORIEL" list (e.g. 95G01, 77G09) or from its
        base sector (95G05-A -> 95G05).
    """

    code: str
    pdf_page: int
    attachment: str = ""
    structures: list[Structure] = field(default_factory=list)
    shared_with: list[str] = field(default_factory=list)
    own_block: bool = True

    @property
    def phones(self) -> list[str]:
        """All distinct phone numbers of the sector, CMP first."""
        out: list[str] = []
        for s in sorted(self.structures, key=lambda s: not s.is_cmp):
            for p in s.phones:
                if p not in out:
                    out.append(p)
        return out


def merge_sub_sector_units(structures: list[Structure]) -> list[Structure]:
    """
    Merge the per-sub-sector units of one site that a merged sector keeps.

    The Paris guide p167 lists one site with a floor and a phone per sector:
    "Unités d'hospitalisation / Site Henri Ey / Secteur 75G19 / 3e étage /
    01 69 25 44 00 / Secteur 75G20 / 4e étage / 01 69 25 44 11 / Secteur
    75G21 / 5e étage / 01 69 25 44 21". parse_block makes one unit per tag,
    so the card of the merged sector 75G20-21 (both tags overlap its code)
    showed two "Unités d'hospitalisation" that only differed by their floor:
    the tag saying which sub-sector each one serves was lost, and users read
    them as duplicates. They become one structure whose note says which
    floor and phone serve which sub-sector:

        name  "Unités d'hospitalisation"
        addr  "Site Henri Ey, 15, avenue de la Porte de Choisy, 75013 Paris"
        p     ["01 69 25 44 11", "01 69 25 44 21"]
        note  "Secteur 75G20 : 4e étage, 01 69 25 44 11 ; Secteur 75G21 :
               5e étage, 01 69 25 44 21"

    Only units of the same site (same `parent`) with owner tags are merged,
    and only when their addresses agree once the floors are removed: a site
    whose units sit in different streets keeps them apart.

    Parameters
    ----------
    structures : list[Structure]
        Structures of a block, already filtered to one sector code.

    Returns
    -------
    list[Structure]
        Same list, each group of units replaced by one structure at the
        place of its first unit.
    """

    def street(s: Structure) -> tuple[str, ...]:
        """Address lines without the floor or building lines."""
        return tuple(a for a in s.address_lines if not FLOOR_RE.match(a))

    groups: dict[tuple, list[Structure]] = {}
    for s in structures:
        if s.parent is not None and s.owners:
            groups.setdefault((id(s.parent), street(s)), []).append(s)
    out: list[Structure] = []
    for s in structures:
        group = groups.get((id(s.parent), street(s))) if s.parent is not None and s.owners else None
        if group is None or len(group) < 2:
            out.append(s)
            continue
        if s is not group[0]:
            continue
        labels = []
        for u in group:
            floors = [a for a in u.address_lines if FLOOR_RE.match(a)]
            labels.append(f"Secteur {', '.join(u.owners)} : {', '.join([*floors, ' / '.join(u.phones)])}")
        merged = Structure(
            name=s.name,
            address_lines=list(street(s)),
            note_lines=[" ; ".join(labels)],
            owners=sorted({c for u in group for c in u.owners}),
            site=s.site,
            parent=s.parent,
        )
        for u in group:
            for attr in ("phones", "fax", "emails", "note_lines"):
                target = getattr(merged, attr)
                target += [v for v in getattr(u, attr) if v not in target]
        out.append(merged)
    return out


def parse_block(lines: list[str], code: str = "") -> tuple[str, list[Structure]]:
    """
    Turn the lines of a sector block into structures.

    A structure is: one or more name lines (colored bold), optional italic
    note lines, address lines, then phone, fax and email lines. Around that
    simple shape the guides have a few recurring layouts, all handled here:

    - Owner tags ("Secteur 75G19", "Secteurs 94G01 / 94G02") after a name
      give the sectors owning that structure; before a name, the sectors of
      every following structure.
    - A site header followed by units: "Site Henri Ey / address / Secteur
      75G19 / 3e étage / phone / Secteur 75G20 / 4e étage / phone", or
      "CMP Centre Eugène Millon / address / CMP Vaugirard / Secteur 75G14 :
      phone", or "Unités Sarah Bernhardt / - Unité d'entrants ouverte /
      address / phone". Each unit becomes a structure that copies the site
      address, and the header is dropped when it has no phone of its own.
    - After a phone, a new street address is a second site of the same
      structure, and a parenthesized text ("(déménagement prévu en 2019 :
      ...)") is a note.

    Parameters
    ----------
    lines : list[str]
        Lines after the "Secteur XXX" heading, up to the next stop line.
        `Line` objects; plain strings are read as "body" lines.
    code : str, optional
        Sector code. In shared blocks, structures owned by other sectors
        only are dropped.

    Returns
    -------
    tuple[str, list[Structure]]
        The "Rattaché à ..." attachment text and the structures.
    """
    lines = [ln if isinstance(ln, Line) else Line(ln) for ln in lines]
    n = len(lines)
    # Words printed in the block, to tell a word cut at a line end from a
    # compound word (see join_lines).
    vocabulary = words_of(" ".join(lines))
    i = 0

    # "Rattaché au GHU Paris psychiatrie" + "& neurosciences", or "Rattaché au
    # Centre hospitalier" + "les Murets": continuation lines share the exact
    # style of the first line. The 92 guide then lists the communes of the
    # sector in another font ("Gennevilliers", "Villeneuve-"), skipped below.
    attachment_parts: list[str] = []
    if i < n and lines[i].lower().startswith("rattach"):
        attachment_parts.append(lines[i])
        i += 1
        while (
            i < n
            and lines[i].style == lines[i - 1].style
            and lines[i].kind != "name"
            and not (TAG_RE.match(lines[i]) or extract_phones(lines[i]) or is_address(lines[i]))
        ):
            attachment_parts.append(lines[i])
            i += 1

    structures: list[Structure] = []
    cur: Structure | None = None
    # Last structure opened by a name line: the site whose name and address
    # units copy.
    base: Structure | None = None
    # name -> address -> phone. "name": reading the name and notes,
    # "address": reading address lines, "phone": numbers/emails seen.
    state = "name"
    # Index of the line that would go on with a website wrapped after "-"
    # or "/", see is_url_piece.
    url_next = -1
    # Owners announced before any name ("Secteurs 94G01 / ... / 94G05" then
    # "Équipe Mobile ..."): they apply to every following structure.
    block_owners: list[str] = []
    in_paren = False

    def start(name: str, *, parent: Structure | None = None, site: str = "", address: list[str] | None = None) -> Structure:
        """Open a new structure and make it current."""
        nonlocal cur, state
        cur = Structure(
            name=name,
            address_lines=list(address or []),
            owners=list(block_owners),
            site=site,
            parent=parent,
        )
        structures.append(cur)
        state = "address" if address else "name"
        return cur

    def unit(*, name: str = "", site: str = "", owners: list[str] | None = None) -> None:
        """Open a unit of the current site `base`, copying its address."""
        start(name or base.name, parent=base, site=site, address=base.address_lines)
        if owners:
            cur.owners = owners

    def read_tag(j: int) -> tuple[list[str], int]:
        """
        Codes of the tag at line j and the number of lines it spans.

        A codes-only line continues the tag when a separator joins the two
        ("Secteurs 94G01 / 94G02 / 94G03 / 94G04" + "/ 94G05") or when it
        has the same style as the tag ("Secteurs 77G01 77G02 77G03 77G04" +
        "77G05 77G06 77G07", 77 guide). The 77 continuations used to land in
        the address of the structure before the tag.
        """
        codes = tag_codes(lines[j])
        used = 1
        while j + used < n and TAG_CONTINUATION_RE.match(lines[j + used]) and (
            lines[j + used - 1].rstrip().endswith((",", "/"))
            or lines[j + used].startswith(("/", ",", "et "))
            or (lines[j].style[0] != "" and lines[j + used].style == lines[j].style)
        ):
            codes += tag_codes(lines[j + used])
            used += 1
        return codes, used

    while i < n:
        ln = lines[i]
        nxt = lines[i + 1] if i + 1 < n else Line("")

        # Before the first name, only tags matter: the 92 commune lists and
        # other preamble lines are not structures.
        if cur is None and ln.kind != "name":
            if TAG_RE.match(ln):
                block_owners, used = read_tag(i)
                i += used
                continue
            if not (extract_phones(ln) or is_address(ln)):
                i += 1
                continue
            # A structure without a styled name (unknown layout): keep its
            # data rather than losing phones.
            start("")

        if in_paren:
            cur.note_lines.append(ln)
            in_paren = ")" not in ln
            i += 1
            continue

        # Emails: "x@y.fr", "mail x@y.fr", possibly wrapped on two lines.
        if "@" in ln or "ʧ" in ln:
            email, used = extract_email(lines, i)
            if email and cur is not None and email not in cur.emails:
                cur.emails.append(email)
            i += used
            continue
        if is_url_piece(ln, continues=url_next == i):
            # The next line may go on with this website (see is_url_piece).
            if ln.rstrip().endswith(("-", "/")):
                url_next = i + 1
            i += 1
            continue

        # Owner tags: "Secteur 75G19", "Secteurs 94G01 / 94G02".
        if TAG_RE.match(ln):
            codes, used = read_tag(i)
            after = lines[i + used] if i + used < n else Line("")
            if state == "name" and cur is not None and cur.name and not cur.address_lines:
                cur.owners = codes
            elif after.kind == "name" or not after or base is None:
                # Introduces the next structures. Also when no named
                # structure came before (base is None): there is no site to
                # open a unit of, as on a continuation page of the 94 guide.
                block_owners = codes
            else:
                # "Site Henri Ey / address / Secteur 75G19 / 3e étage / phone":
                # a unit of the site.
                unit(owners=codes)
            i += used
            continue

        # "Secteur 75G14 : 01 45 65 61 19": a phone of one sector only.
        m = INLINE_SECTOR_RE.match(ln)
        if m:
            if state != "name" and base is not None and (cur.phones or cur is base):
                # "Site Sainte-Anne / address / Secteur 75G14 : 01 ... /
                # Secteur 75G15 : 01 ...": one unit of the site per sector.
                unit(owners=[m.group(1)])
            else:
                cur.owners = [m.group(1)]
            phones, fax = split_fax(ln[m.end() :])
            cur.phones += phones
            cur.fax += fax
            state = "phone"
            i += 1
            continue

        phones, fax = split_fax(ln)
        if not phones and ln.kind == "strong" and ln.strip() in SHORT_PHONES and cur is not None:
            phones = [ln.strip()]
        if phones or fax:
            cur.phones += [p for p in phones if p not in cur.phones]
            cur.fax += [p for p in fax if p not in cur.fax]
            state = "phone"
            i += 1
            continue

        if ln.kind == "name" and cur is not None and cur.name and state == "name" and SITE_RE.match(ln):
            # "Unités d'hospitalisation" / "Site Henri Ey": the site is where
            # the structure is, part of its address rather than of its name.
            cur.address_lines.append(ln)
            state = "address"
            i += 1
            continue
        if ln.kind == "name":
            # A name after an email is the next structure: "Équipe de
            # Liaison ... ELIAHS 13" / notes "Sur orientation du service
            # social..." / "eliahs13@asm13.org" (no address of its own) /
            # "SAFT Accueil familial thérapeutique" (75 guide p154) used to
            # make one structure. A name after notes is usually the site of
            # the same structure: "Unité de soins psycho-sociaux HJ" / notes
            # / "Institut Paris Brune" (75G17), "Consultations d'orientation
            # pédopsychiatrique (COP)" / notes / "Hôpital de la
            # Pitié-Salpêtrière" / notes / address (75 guide p29). But a
            # name with an acronym of its own is the next structure:
            # "Cellule d'urgence médico-psychologique 78 (CUMP 78)" / notes /
            # "Centre psychiatrique d'orientation et d'accueil (CPOA)" (78
            # guide p60) used to make one structure (see `OWN_ACRONYM_RE`).
            # Only the first name of a run of name lines counts: the first
            # line plus its lower case continuations ("Centre psychiatrique /
            # d'orientation et d'accueil CPOA", 93 guide p29). The run
            # "Consultations / HJ Centre jour Grain d'Aile / Équipe mobile
            # d'intervention précoce (EMIP)" after the notes of the
            # "Centre de psychopathologie périnatale (CPBB)" (75 guide p159)
            # lists services of the CPBB, which has no address of its own:
            # splitting at "(EMIP)" would drop the CPBB name. A name after
            # an italic bullet list is the next structure too: "Hospitalisation
            # à temps partiel :" / "- UTPA" / "12-16 ans" / "Hospitalisation
            # à temps complet" / "- Unité de soins ..." / "Service d'accueil
            # familial thérapeutique" (94 guide p28) used to make one name.
            new_after_notes = False
            if cur is not None and cur.note_lines and lines[i - 1].kind != "name":
                first_end = i + 1
                while (
                    first_end < n
                    and lines[first_end].kind == "name"
                    and lines[first_end][:1].islower()
                ):
                    first_end += 1
                first_name = " ".join(lines[i:first_end])
                new_after_notes = bool(OWN_ACRONYM_RE.search(first_name)) or any(
                    re.match(r"^[-–]\s+\S", x) for x in cur.note_lines
                )
            if (
                cur is None
                or state != "name"
                or cur.parent is not None
                or cur.emails
                or new_after_notes
            ):
                start(ln)
                base = cur
            elif not (len(ln.split()) >= 3 and cur.name.startswith(" ".join(ln.split()))):
                # A name line repeating the start of the name is a layout
                # slip of the guide: "Unité de pédopsychiatrie périnatale" /
                # "EPS Ville-Évrard" / "Unité de pédopsychiatrie périnatale"
                # (93 guide p39). Short lines ("CMP") are never dropped.
                cur.name = join_lines([cur.name, ln], vocabulary=vocabulary)
            i += 1
            continue

        # "- Unité d'entrants ouverte" under "Unités d'hospitalisation « Sarah
        # Bernhardt »": a named unit of that site. A bullet starting in lower
        # case right after a line ending with ":" or ";" is an item of a
        # sentence instead: "soient les circonstances :" / "- venant
        # d'elle-même ou accompagnée par des proches ;" / "- adressée par un
        # médecin, ..." under the CPOA (75 guide p30) used to make units named
        # "CPOA - adressée par ...", with the end of the sentence as their
        # address. It falls through to the note lines below. Lower case alone
        # is not enough: "Unités d'hospitalisation / address / phone / - unité
        # de suicidologie," (94 guide p85) lists real units. Italic bullets
        # are a description instead: "CAIRE 93 ... EPS Ville-Évrard" / "-
        # Favoriser le développement de" / ... / "- Participer à
        # l'homogénéisation" (93 guide p152) used to name the structure after
        # its last bullet.
        in_sentence = (
            ln[1:].strip()[:1].islower()
            and i > 0
            and lines[i - 1].rstrip().endswith((":", ";"))
        )
        if re.match(r"^[-–]\s+\S", ln) and not in_sentence and ln.kind != "note" and base is not None:
            item = ln[1:].strip()
            if MID_PHRASE_RE.search(item) and nxt[:1].islower():
                # An item wrapped after a function word: "- unité de
                # pathologies complexes et" / "résistantes." (94 guide p85),
                # whose tail ended the address.
                item = join_lines([item, nxt])
                i += 1
            # List punctuation is not part of the name ("- unité de
            # suicidologie," / ... / "résistantes.").
            unit(name=f"{base.name} - {item.rstrip(',;. ')}")
            i += 1
            continue

        # A unit named right before its phone, under a site header:
        # "CMP Centre Eugène Millon / address / CMP Vaugirard / Secteur
        # 75G14 : 01 ...", "Site des Hôpitaux de Saint-Maurice / address /
        # Unité d'hospitalisation Averroès / 01 ...", or a phone label "CMP /
        # address / Petite et jeune enfance : 2-6 ans : / 01 ...".
        if (
            base is not None
            and (state == "phone" or (state == "address" and cur is base))
            and not (is_address(ln) or FLOOR_RE.match(ln) or ln.startswith("("))
            and (INLINE_SECTOR_RE.match(nxt) or (ln.kind == "strong" and any(split_fax(nxt))))
        ):
            if ln.rstrip().endswith(":"):
                # French typography puts a no-break space before the colon.
                label = re.sub(r"[\s:]+$", "", ln)
                unit(name=f"{base.name} - {label}")
            else:
                unit(name=ln, site=base.name)
            i += 1
            continue

        # Descriptions: italic text, age ranges and bullet lists.
        if ln.startswith("•"):
            cur.note_lines.append(ln)
            i += 1
            continue
        if ln.kind == "note" or AGE_RE.search(ln):
            cur.note_lines.append(ln)
            i += 1
            continue

        if state == "phone":
            if ln.startswith("("):
                # "(déménagement prévu en 2019 :" ... "94360 Bry-sur-Marne)".
                cur.note_lines.append(ln)
                in_paren = ")" not in ln
            elif is_address(ln) and base is not None:
                # A second site of the same structure.
                start(base.name, address=[ln])
            elif FLOOR_RE.match(ln) and base is not None:
                start(base.name, parent=base, address=set_floor(base.address_lines, ln))
            elif is_address(nxt) and base is not None:
                # Site name line ("Centre hospitalier les Murets") before the
                # street address of a second site.
                start(base.name, address=[ln])
            else:
                cur.note_lines.append(ln)
            i += 1
            continue

        # state "name" or "address", a regular or bold line.
        wraps_site = bool(
            ln.kind == "strong" and MID_PHRASE_RE.search(ln) and i + 2 < n and is_address(lines[i + 2])
        )
        if is_address(ln) or FLOOR_RE.match(ln):
            if cur.parent is not None and FLOOR_RE.match(ln):
                cur.address_lines = set_floor(cur.address_lines, ln)
            else:
                cur.address_lines.append(ln)
            state = "address"
        elif state == "name" and cur.note_lines and ln[:1].islower():
            # Bold note running on a second line right before the address:
            # "Conventionnement avec" / "le secteur 75I04" / "13, rue du
            # Sahel" (75 guide p39). A site name never starts in lower case.
            cur.note_lines.append(ln)
        elif (
            state == "address"
            and ln.kind == "strong"
            and POSTCODE_RE.search(lines[i - 1])
            and getattr(nxt, "kind", "") != "strong"
        ):
            # Bold text right after the city line is a description or a
            # phone label, not part of the address: "55, boulevard Maréchal
            # Joffre - 77300 Fontainebleau" / "En journée, pavillon" /
            # "Mère-enfant" / phone (77 guide p23), "75014 Paris" /
            # "Hospitalisations complètes" / "(pavillon Benjamin Ball) :" /
            # phone (75 guide p165). The state moves to "phone" so that the
            # rest of the label ("(pavillon ...)") also goes to the notes.
            # Two bold lines in a row are a sub-unit header instead
            # ("94410 Saint-Maurice" / "Unité d'hospitalisation Louise
            # Michel" / "Porte P23", 75 guide p150), left to the unit rules.
            # Buildings printed there are regular text ("Pavillon 14 et 15")
            # and stay in the address.
            cur.note_lines.append(ln)
            state = "phone"
        elif (
            state == "address"
            or is_address(nxt)
            or FLOOR_RE.match(nxt)
            or wraps_site
        ):
            # Site or building name inside an address ("Centre hospitalier
            # les Murets" before "17 rue du Général Leclerc").
            if wraps_site and not is_address(nxt):
                # A bold site name wrapped after a function word is one
                # address line: "Centre hospitalier Intercommunal de" /
                # "Villeneuve-Saint-Georges" / "40, allée de la Source" (94
                # guide p77) put its first half in the notes, or would
                # read "... Intercommunal de, Villeneuve-Saint-Georges".
                # Regular text there is a description instead ("Dispositif
                # d'évaluation et de soins de" / "réhabilitation
                # psychosociale", 75 guide p174; "(Structure d'accueil
                # d'enfants en", 92 guide p38).
                ln = Line(join_lines([ln, nxt]), kind=ln.kind, style=ln.style)
                i += 1
            if cur.parent is not None and state == "address" and not cur.phones:
                cur.address_lines.append(ln)
            elif cur.parent is not None:
                cur.address_lines = [ln]
                state = "address"
            else:
                cur.address_lines.append(ln)
                state = "address"
        elif not cur.name:
            cur.name = ln
        else:
            cur.note_lines.append(ln)
        i += 1

    # A site header whose units carry the phones is not a structure of its
    # own ("Unités d'hospitalisation Site Henri Ey", "CMP Centre Eugène
    # Millon"): its name and address live on in its units.
    parents = {id(s.parent) for s in structures if s.parent is not None}
    structures = [
        s for s in structures if not (id(s) in parents and not (s.phones or s.fax or s.emails))
    ]
    if code:
        structures = [s for s in structures if not s.owners or codes_overlap(s.owners, [code])]
        structures = merge_sub_sector_units(structures)
    for s in structures:
        s.name = re.sub(r"\s+", " ", s.name).strip()
        # White lines are labels on a coloured background, never a
        # description: the map labels "Bobigny" / "Bondy" / ... after the CPOA
        # and the commune "NEUILLY-SUR-MARNE" above the CAC tag (93 guide p29),
        # or the banner "Pour les services d'urgences psychiatriques, se
        # reporter à la page 27..." (75 guide) used to end the notes.
        s.note_lines = [ln for ln in s.note_lines if getattr(ln, "style", ("", 0))[1] != WHITE]
    return join_lines(attachment_parts), structures


# Arrondissement label of the 75 lists: "3e arrondissement", "1er arrondissement".
ARRONDISSEMENT_RE = re.compile(r"^\d+(e|er) arrondissement$")


def is_label(line: Line, prev: Line | None) -> bool:
    """
    Whether a line is a zone, page or sub-category label, not text of the
    structure read before it.

    Labels have no lower case letter and come after the contact data of a
    structure: "SCOLARITÉ, FORMATION", "AUTRES", "POUR LES ÉTUDIANTS" (75
    guide), "PALAISEAU ET COMMUNES À PROXIMITÉ" (91), commune lists
    "ÉPINAY-SUR-SEINE, L’ÎLE SAINT-DENIS, ..." (93), "ACCÈS DIRECT" / "SUR
    PROCÉDURE" after a bold sentence (75 p126), the "CLICHY" / "22" /
    "ADULTES" page header of the 92 guide. They used to end up at the end of
    the notes of that structure. "3e arrondissement" labels of the 75 lists
    are caught too. Used by unit_parser on its lists and by `block_lines` on
    sector blocks (single commune zone labels "LEVALLOIS-PERRET" and the
    "ADULTES" page tab of the 92 guide).

    Upper case bold lines right after a name, or after another upper case
    bold line, are subtitles of the structure ("CMP - HÔPITAL NOVO" / "SITE
    DE PONTOISE", 95 guide) and stay. Names are never labels: the 78 and 91
    guides print them in upper case. A lone number is only a label in bold
    (page number): the regular "15" of a SAMU is its phone.

    Parameters
    ----------
    line : Line
        Line to test.
    prev : Line | None
        Last line kept before it, None at the start of a chunk.

    Examples
    --------
    >>> is_label(Line("AUTRES", kind="body"), Line("01 43 71 60 57", kind="body"))
    True
    >>> is_label(Line("SITE DE PONTOISE", kind="strong"), Line("CMP - HÔPITAL NOVO", kind="name"))
    False
    >>> is_label(Line("ACCÈS DIRECT", kind="strong"), Line("du 27 septembre 2013.", kind="strong"))
    True
    >>> is_label(Line("22", kind="strong"), Line("01 41 61 22 84", kind="body"))
    True
    >>> is_label(Line("15", kind="body"), Line("CUMP 77", kind="name"))
    False
    >>> is_label(Line("92230 GENNEVILLIERS", kind="body"), Line("37 rue Deslandes", kind="body"))
    False
    >>> is_label(Line("3e arrondissement", kind="strong"), None)
    True
    >>> is_label(Line("BILLANCOURT", kind="body"), Line("92100 BOULOGNE-", kind="body"))
    False
    """
    if line.kind not in ("strong", "body") or TAG_CONTINUATION_RE.match(line):
        # "77G05 77G06 77G07": second line of an owner tag, see
        # sector_parser.parse_block.
        return False
    if prev is not None and prev.rstrip().endswith("-"):
        # Wrapped end of an upper case word of the 92 guide: "92100
        # BOULOGNE-" + "BILLANCOURT" is one city, never a label.
        return False
    if ARRONDISSEMENT_RE.match(line):
        return True
    if any(c.islower() for c in line):
        return False
    if line.kind == "body" and any(c.isdigit() for c in line):
        # Address or phone of the 92 guide, whose cities are in upper case:
        # "92230 GENNEVILLIERS". Regular labels never hold a digit.
        return False
    if not any(c.isalpha() for c in line) and not (line.kind == "strong" and line.strip().isdigit()):
        return False
    return prev is None or prev.kind in ("body", "note") or (prev.kind == "strong" and not prev.isupper())


def block_lines(scan: HeadingScan, pno: int, lines: list[Line], heading: Heading) -> list[Line]:
    """
    Lines of a sector block, from its heading to the next section title or
    heading, continued on the next page when the page ends first.

    A long block runs over to the next page, e.g. 93I04 (93 guide p40-41):
    the content stream of p40 ends inside the block, and the stream of p41
    starts with the running title, the page number and the zone heading,
    then "CMP Enfants Tremblay-en-France" and six more 93I04 structures,
    then the next section title. A block ended by a title on its own page
    does not look at the next page.

    The top of the next page is page furniture, which must neither end the
    block nor stick to the last structure: the running title (bold on the
    93 and 77 guides, where it would match `STOP_RE`, name styled on the 92
    guide), the page number, the age group, the zone label ("ANTONY /
    BOURG-LA-REINE"), resource lines ("Ressources en addictologie : ..."),
    "Sur fond vert : ..." and "Légende : ..." lines (`furniture_length`).
    So on that page everything up to the first other structure name is
    dropped, unless a section title or heading comes first, which still
    ends the block (the structures of the new section are not ours).

    Every continuation found this way was checked against the PDFs: 92G05
    p23-24 ("EPS Roger Prévot au CASH de Nanterre", then the next section),
    92I03 p77-78, 94G03 p68-69, 94G10 p78-79, 93I04 p40-41, 77I02 p30-31...

    Parameters
    ----------
    scan : HeadingScan
        Output of `scan_headings` for the guide.
    pno : int
        Physical page of the heading.
    lines : list[Line]
        Lines of that page after the heading.
    heading : Heading
        Heading of the block.

    Returns
    -------
    list[Line]
        Block lines, without the closing title.
    """
    block: list[Line] = []
    pages = [lines] + ([scan.pages[pno]] if pno < len(scan.pages) else [])
    for k, page in enumerate(pages):
        # On the heading page every line after the heading is ours; on the
        # next page only from the first structure name on.
        started = k == 0
        i = 0
        while i < len(page):
            ln = page[i]
            # Furniture is dropped on both pages: the 92 guide stores its
            # title, page number and "Sur fond vert" legend at the end of
            # the content stream of the heading page, after the block.
            # The zone label printed at the page bottom ("NANTERRE /
            # NEUILLY-SUR-SEINE /" + "PUTEAU / SURESNES", bold upper case)
            # is furniture too here (whatever line came before it). Not in
            # `furniture_length`, because
            # unit_parser reads bold "LOGEMENT / HÉBERGEMENT" as a header.
            # Place names have no digit, unlike the wrapped end of a sector
            # tag ("Secteurs 94G01 / 94G02 / 94G03 / 94G04" + "/ 94G05"),
            # which is upper case too and must reach parse_block.
            zone_label = ln.kind == "strong" and ln.isupper() and "/" in ln and not re.search(r"\d", ln)
            skip = furniture_length(page, i) or (1 if TITLE_RE.search(ln) or zone_label else 0)
            if skip:
                i += skip
                continue
            if is_section_end(ln) or is_heading(ln, heading):
                return block
            # A single zone ("LEVALLOIS-PERRET") and the "ADULTES" page tab
            # of the 92 guide, after the data of the last structure, are
            # labels too (see `is_label`). This test comes after the section
            # end one because section titles ("OFFRE DE SOINS") look like
            # labels as well but must close the block.
            if block and not re.search(r"\d", ln) and is_label(ln, block[-1]):
                i += 1
                continue
            started = started or ln.kind == "name"
            if started:
                block.append(ln)
            i += 1
    return block


def parse_sector(scan: HeadingScan, code: str, hint_page: int | None) -> SectorInfo | None:
    """
    Locate and parse the block of one sector.

    Sub-sectors that have no heading of their own (the index of the 95 lists
    "Argenteuil 95G05-A" but the guide only describes "Secteur 95G05") fall
    back to the block of their base code, with `own_block` set to False.

    Parameters
    ----------
    scan : HeadingScan
        Output of `scan_headings` for the guide.
    code : str
        Sector code ("75G04", "93I01"...).
    hint_page : int | None
        Expected physical page (from the index printed page and the footer
        offset).

    Returns
    -------
    SectorInfo | None
        Parsed info, None if no heading lists this code.
    """
    found = find_block(scan, code, hint_page)
    lookup = code
    if found is None and "-" in code:
        lookup = code.split("-")[0]
        found = find_block(scan, lookup, hint_page)
    if found is None:
        return None
    pno, lines, heading = found
    block = block_lines(scan, pno, lines[heading.body_start :], heading)
    attachment, structures = parse_block(block, code=lookup)
    return SectorInfo(
        code=code,
        pdf_page=pno,
        attachment=attachment,
        structures=structures,
        shared_with=[c for c in heading.codes if c != lookup],
        own_block=heading.sectorised and lookup == code,
    )
