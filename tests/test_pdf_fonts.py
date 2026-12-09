"""
Tests of parser/pdf_fonts.py, the ToUnicode repair of the subset fonts.

The 93 guide uses Type0 subset fonts whose ToUnicode CMap misses many
glyphs: without the repair, MuPDF prints the glyph id instead of the
character ("ȁȂ ȅȆ" for "01 45", "Oospitalisations" for "Hospitalisations").
"""

import re

import pytest

pytest.importorskip("fitz")
pytest.importorskip("fontTools")

from build_data import guide_path  # noqa: E402
from pdf_fonts import open_pdf, parse_tounicode, tounicode_cmap  # noqa: E402

# Characters MuPDF emits for unmapped glyph ids of the 93 guide fonts: Latin
# Extended-A/B and IPA blocks (U+0100-U+02AF, "ȁ" is U+0201) and C0 control
# characters ("\u0004ppartements"). French text uses none of them, except
# "œ" (U+0153) and "Œ" (U+0152).
GLYPH_ID_CHARS = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001fĀ-őŔ-ʯ]")


def test_parse_tounicode_bfchar_and_bfrange() -> None:
    cmap = """
    2 beginbfchar
    <01f6> <0066 0069>
    <0003> <0020>
    endbfchar
    1 beginbfrange
    <0201> <0203> <0030>
    endbfrange
    """
    assert parse_tounicode(cmap) == {0x1F6: "fi", 0x3: " ", 0x201: "0", 0x202: "1", 0x203: "2"}


def test_tounicode_cmap_round_trip() -> None:
    # More than 100 entries, so that several bfchar blocks are written.
    mapping = {gid: chr(0x41 + gid % 26) for gid in range(250)}
    mapping[0x1F6] = "fi"
    mapping[0x18D] = "œ"
    assert parse_tounicode(tounicode_cmap(mapping).decode("ascii")) == mapping


def test_93_guide_text_is_decoded() -> None:
    path = guide_path("93")
    if not path.exists():
        pytest.skip("93 guide not downloaded, run `python parser/build_data.py download`")
    with open_pdf(path) as doc:
        text = "".join(page.get_text() for page in doc)
        # A glyph without any mapping is U+FFFD in the trace, while get_text
        # prints its id as a character: glyph 0x57 gave "l'Wle Saint-Denis".
        unmapped = [
            (pno + 1, span["font"])
            for pno, page in enumerate(doc)
            for span in page.get_texttrace()
            if any(c[0] == 0xFFFD for c in span["chars"])
        ]
    assert unmapped == []
    assert GLYPH_ID_CHARS.findall(text) == []
    assert "l’Île Saint-Denis" in text
    assert "ZA Delaunay Belleville" in text
    # Words garbled before the repair (93 guide p117 and p118).
    assert "Hospitalisations au long cours Pavillon « Trèfles »" in " ".join(text.split())
    assert "Mise en œuvre de programmes" in text


def test_data_texts_are_decoded(data: dict) -> None:
    """No glyph-id character reaches the app, in any department."""
    bad = []
    for u in data["units"]:
        for st in u["st"]:
            for field in ("n", "a", "note"):
                if GLYPH_ID_CHARS.search(st.get(field, "")):
                    bad.append((u["d"], u["page"], st[field][:60]))
    for s in data["streets"]:
        if GLYPH_ID_CHARS.search(s[0]):
            bad.append(("street", s[0]))
    assert bad == []
