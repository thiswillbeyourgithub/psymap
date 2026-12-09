"""
Open a guide PDF with its broken character maps repaired.

Why: the 93 guide (and possibly later editions of others) embeds its
NunitoSans fonts as Type0 / Identity-H subsets whose ToUnicode CMap (the
table that turns a glyph id into text) only lists a few dozen of the glyphs
actually drawn. PyMuPDF then emits the glyph id itself as the character, so
the extracted text is garbage while the page looks fine:

    "Oospitalisations ā temps plein"   (glyph 0x4F is "H", 0x101 is "à")
    "1, rue Cabanis, ȁȂ ȅȆ ȇȆ ȉȂ ȁȊ"   (glyphs 0x201..0x20A are "0".."9")
    "l'équipe du q¡"                    ("CMP")

which breaks the phone numbers, the structure names (no "CMP")
and the notes. The embedded subsets carry no cmap nor glyph names, so the
glyph ids cannot be decoded from the fonts themselves.

How: three sources of glyph id -> text are combined, then written back as a
complete ToUnicode CMap into the document *in memory* (the file on disk is
never touched, and every later `get_text` call sees the fixed text):

1. Outline matching. The same PDF also embeds simple TrueType subsets of the
   same fonts, whose char code -> glyph (cmap) and char code -> text
   (ToUnicode) are correct. A glyph drawn by both kinds of subsets has the
   same outline and advance width, so the outline is used as a key: for
   example the "0" of the Italic simple subset has the outline of glyph
   0x201 of the Italic Type0 subset, hence 0x201 -> "0".
2. Family-wide glyph ids. The subsets keep the glyph numbering of the full
   font (777 glyphs), and every style of the family shares it (checked on
   the 93 guide: 81 glyph ids known in several styles, all agreeing except
   space vs no-break space). So a glyph id decoded in NunitoSans-Regular
   also decodes NunitoSans-Italic.
3. A small hand-made table (FALLBACK_GIDS) for the few glyphs drawn only by
   Type0 subsets, read from the context of the page (for example "entra?nement"
   and "bo?te" give "î").

Fonts whose ToUnicode is already complete are left as they are, so the
other guides go through unchanged.
"""

from __future__ import annotations

import io
import logging
import re
from collections import defaultdict
from pathlib import Path

import fitz  # PyMuPDF
from fontTools.ttLib import TTFont
from loguru import logger

# fontTools logs a warning for every subset font with a slightly malformed
# table ("1 extra bytes in post.stringData array" in the 93 guide). The fonts
# still load fine, so these warnings are only noise in the build output.
logging.getLogger("fontTools").setLevel(logging.ERROR)

# Glyph ids of a font family that no other font of the PDF decodes (see the
# module docstring, step 3), keyed like _numbering: family and glyph count,
# so that another NunitoSans build with another numbering is not affected.
# Read by hand from the words they appear in, in the 93 guide (2022 edition): "Mise en ?uvre", "entra?nement", "ta?-chi",
# "Schizo' Oui ?" (an association), "boîte aux lettres n? 35", "L'?le Saint-Denis" (Î, drawn
# only in Italic; it comes right after I = 0x54, Iacute, Ibreve in the glyph order) and "?A
# Delaunay Belleville" (the "ZA", zone d'activités, of route de la Poterie in Saint-Denis).
# Without an entry PyMuPDF prints the glyph id itself: 0x57 came out as "W", "l'Wle".
FALLBACK_GIDS: dict[tuple[str, int], dict[int, str]] = {
    ("NunitoSans", 777): {
        0x57: "Î",
        0xE8: "Z",
        0x18D: "œ",
        0x143: "î",
        0x145: "ï",
        0x24A: "!",
        0x2AE: "°",
    },
}

# A ToUnicode entry: "<01f6> <0066 0069>" (bfchar) or "<0202> <0203> <0031>"
# (bfrange). The target may hold several UTF-16 units ("fi" ligature) with
# spaces between them.
_HEX = r"<([0-9a-fA-F ]+)>"
_BFCHAR_RE = re.compile(rf"{_HEX}\s*{_HEX}")
_BFRANGE_RE = re.compile(rf"{_HEX}\s*{_HEX}\s*{_HEX}")


def _utf16(hexstr: str) -> str:
    """Decode the hex target of a CMap entry: "0066 0069" -> "fi"."""
    raw = bytes.fromhex(hexstr.replace(" ", ""))
    return raw.decode("utf-16-be", errors="replace")


def parse_tounicode(cmap: str) -> dict[int, str]:
    """
    Read a ToUnicode CMap into {code: text}.

    Parameters
    ----------
    cmap : str
        The CMap program, for example
        "1 beginbfchar <01f6> <0066 0069> endbfchar
         1 beginbfrange <0202> <0203> <0031> endbfrange".

    Returns
    -------
    dict[int, str]
        For the example: {0x1F6: "fi", 0x202: "1", 0x203: "2"}.
        Array targets of bfrange ("<a> <b> [<..> <..>]") are not used by
        the guides and are skipped.
    """
    out: dict[int, str] = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", cmap, re.S):
        for src, dst in _BFCHAR_RE.findall(block):
            out[int(src.replace(" ", ""), 16)] = _utf16(dst)
    for block in re.findall(r"beginbfrange(.*?)endbfrange", cmap, re.S):
        for lo, hi, dst in _BFRANGE_RE.findall(block):
            first = _utf16(dst)
            for k in range(int(hi.replace(" ", ""), 16) - int(lo.replace(" ", ""), 16) + 1):
                # The last character is incremented along the range.
                out[int(lo.replace(" ", ""), 16) + k] = first[:-1] + chr(ord(first[-1]) + k)
    return out


def tounicode_cmap(mapping: dict[int, str]) -> bytes:
    """
    Write {glyph id: text} as a ToUnicode CMap for a 2-byte Identity-H font.

    Parameters
    ----------
    mapping : dict[int, str]
        For example {0x201: "0", 0x1F6: "fi"}.

    Returns
    -------
    bytes
        The CMap program, with bfchar blocks of at most 100 entries (the
        limit set by the CMap specification).
    """
    lines = [
        "/CIDInit /ProcSet findresource begin",
        "12 dict begin",
        "begincmap",
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        "/CMapName /Adobe-Identity-UCS def",
        "/CMapType 2 def",
        "1 begincodespacerange",
        "<0000> <FFFF>",
        "endcodespacerange",
    ]
    items = sorted(mapping.items())
    for i in range(0, len(items), 100):
        chunk = items[i : i + 100]
        lines.append(f"{len(chunk)} beginbfchar")
        for gid, text in chunk:
            dst = text.encode("utf-16-be").hex().upper()
            lines.append(f"<{gid:04X}> <{dst}>")
        lines.append("endbfchar")
    lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
    return "\n".join(lines).encode("ascii")


def _family(basefont: str) -> str:
    """Font family of a subset name: "SVFFAE+NunitoSans-Italic" -> "NunitoSans"."""
    return basefont.split("+")[-1].split("-")[0]


def _numbering(basefont: str, tt: TTFont) -> tuple[str, int]:
    """
    Key of the fonts sharing one glyph numbering: family and glyph count.

    Subsets that keep the numbering of the full font keep its glyph count
    too (777 for every NunitoSans style of the 93 guide), while subsetters
    that renumber the glyphs leave only the used ones, a count that differs
    from font to font. Pooling glyph ids across fonts is only sound in the
    first case, e.g. ("NunitoSans", 777).
    """
    return (_family(basefont), len(tt.getGlyphOrder()))


def _glyph_key(tt: TTFont, name: str) -> tuple | None:
    """
    Outline key of a glyph: advance width, points and contour ends.

    Composite glyphs (accented letters built from a base and an accent) are
    flattened by getCoordinates, so the key does not depend on the component
    glyph ids, which differ between subsets. Glyphs without outline (spaces)
    return None: they all look alike, the advance alone is too weak a key.
    """
    glyf = tt["glyf"]
    coords, ends, _flags = glyf[name].getCoordinates(glyf)
    if not len(coords):
        return None
    return (tt["hmtx"][name][0], tuple(map(tuple, coords)), tuple(ends))


def _tounicode_xref(doc: fitz.Document, xref: int) -> int | None:
    """Xref of the ToUnicode stream of a font, None when it has none."""
    kind, value = doc.xref_get_key(xref, "ToUnicode")
    return int(value.split()[0]) if kind == "xref" else None


def _identity_cid_to_gid(doc: fitz.Document, xref: int) -> bool:
    """Whether a Type0 font maps its codes to the same glyph ids (Identity-H
    encoding, CIDToGIDMap absent or /Identity), the only case handled."""
    if doc.xref_get_key(xref, "Encoding") != ("name", "/Identity-H"):
        return False
    kind, value = doc.xref_get_key(xref, "DescendantFonts")
    if kind != "array":
        return False
    descendant = int(value.strip("[]").split()[0])
    return doc.xref_get_key(descendant, "CIDToGIDMap") in (("null", "null"), ("name", "/Identity"))


def _recover_by_outline(tt: TTFont, mapping: dict[int, str], seen: dict[tuple, set[str]]) -> dict[int, str]:
    """Glyph ids of one font decoded by outline matching alone (step 1 of
    the module docstring): {gid: text} for the glyphs missing from
    `mapping` whose outline was seen with exactly one text."""
    out = {}
    for gid, name in enumerate(tt.getGlyphOrder()):
        if gid in mapping:
            continue
        key = _glyph_key(tt, name)
        texts = seen.get(key) if key else None
        if texts and len(texts) == 1:
            out[gid] = next(iter(texts))
    return out


def repair_tounicode(doc: fitz.Document) -> int:
    """
    Complete the ToUnicode CMaps of the Type0 TrueType fonts of a document.

    See the module docstring for the method. The document is changed in
    memory only.

    Parameters
    ----------
    doc : fitz.Document
        An opened PDF.

    Returns
    -------
    int
        Number of glyph mappings added over all fonts (0 for a PDF whose
        maps were complete).
    """
    fonts: dict[int, tuple[str, str]] = {}  # xref -> (type, basefont)
    for page in doc:
        for xref, ext, ftype, basefont, *_ in page.get_fonts():
            if ext == "ttf":
                fonts[xref] = (ftype, basefont)

    # outline key -> texts seen for it. `broken` holds the fonts to repair:
    # xref -> (basefont, font, current map, ToUnicode xref).
    seen: dict[tuple, set[str]] = defaultdict(set)
    broken: dict[int, tuple[str, TTFont, dict[int, str], int]] = {}
    for xref, (ftype, basefont) in fonts.items():
        buf = doc.extract_font(xref)[3]
        tu_xref = _tounicode_xref(doc, xref)
        if not buf or tu_xref is None:
            continue
        try:
            tt = TTFont(io.BytesIO(buf))
            order = tt.getGlyphOrder()
            tt["glyf"]
        except Exception as e:  # unreadable or CFF-flavoured font
            logger.debug(f"font {basefont}: skipped ({e})")
            continue
        mapping = parse_tounicode(doc.xref_stream(tu_xref).decode("latin-1"))
        if ftype == "Type0":
            # Identity-H with the default identity CIDToGIDMap: the code is
            # the glyph id (a CIDToGIDMap stream would need decoding first).
            glyphs = {gid: order[gid] for gid in mapping if gid < len(order)}
            # Only a font without its own cmap is broken: MuPDF decodes the
            # glyphs missing from ToUnicode through the font cmap when there
            # is one (the Century Gothic subsets of the GHU guide), and emits
            # the bare glyph id otherwise (the NunitoSans subsets of the 93
            # guide). Rewriting the first kind could only make things worse.
            if "cmap" not in tt and _identity_cid_to_gid(doc, xref):
                broken[xref] = (basefont, tt, mapping, tu_xref)
        elif "cmap" in tt:
            # Simple font: code -> glyph name through the font's own cmap.
            # The (3,0) symbol cmap maps 0xF0xx, hence the & 0xFF.
            codes: dict[int, str] = {}
            for table in tt["cmap"].tables:
                for code, name in table.cmap.items():
                    codes.setdefault(code & 0xFF, name)
            glyphs = {code: codes[code] for code in mapping if code in codes}
        else:
            continue
        for code, name in glyphs.items():
            key = _glyph_key(tt, name)
            if key is not None:
                seen[key].add(mapping[code])

    # Step 1: per font recovery by outline. Step 2: pooled per numbering.
    pools: dict[tuple, dict[int, set[str]]] = defaultdict(lambda: defaultdict(set))
    for basefont, tt, mapping, _ in broken.values():
        for gid, text in {**_recover_by_outline(tt, mapping, seen), **mapping}.items():
            pools[_numbering(basefont, tt)][gid].add(text)
    for numbering, pool in pools.items():
        # Styles that disagree on a glyph id do not share a numbering after
        # all (the Century Gothic styles of the GHU guide all have 666
        # glyphs, numbered differently): no pooling then. Whitespace is not
        # telling, as a space and a no-break space share one glyph.
        clash = [gid for gid, texts in pool.items() if len({t for t in texts if t.strip()}) > 1]
        if clash:
            logger.debug(f"{numbering}: {len(clash)} glyph ids disagree, not pooled")
            pool.clear()

    added = 0
    for basefont, tt, mapping, tu_xref in broken.values():
        numbering = _numbering(basefont, tt)
        pooled = {gid: next(iter(t)) for gid, t in pools[numbering].items() if len(t) == 1}
        if not pooled:
            # Without a shared numbering, the outline recovery of this font
            # alone (pools hold it only when sharing was checked).
            pooled = _recover_by_outline(tt, mapping, seen)
        # Existing entries win, then the pooled ones, then the hand table.
        # Glyph ids absent from this subset are mapped too: they are never
        # drawn, so their entries are harmless, and spaces (no outline) can
        # not be told apart from the empty placeholders anyway.
        full = {**FALLBACK_GIDS.get(numbering, {}), **pooled, **mapping}
        if len(full) > len(mapping):
            added += len(full) - len(mapping)
            doc.update_stream(tu_xref, tounicode_cmap(full))
    return added


def open_pdf(path: Path | str) -> fitz.Document:
    """
    Open a PDF and repair its ToUnicode maps (see the module docstring).

    Every parser opens the guides through this function, so that all of
    them read the same text.

    Parameters
    ----------
    path : Path | str
        PDF file.

    Returns
    -------
    fitz.Document
        The document, with fixed maps in memory.
    """
    doc = fitz.open(path)
    added = repair_tounicode(doc)
    if added:
        logger.info(f"{Path(path).name}: {added} missing glyph mappings restored")
    return doc
