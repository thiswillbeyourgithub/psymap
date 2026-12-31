"""
Cross-check web/data.jsonl against the PDFs themselves.

Every row of a guide index (street or commune) carries exactly two sector
codes: adult and child. So on each index page, counting the code-looking
words of the PDF directly, without the table parser, must give twice the
number of rows the build extracted from that page. A dropped or duplicated
row shows up as a mismatch on its page.

Likewise every phone number printed in the "SOINS SECTORISÉS" section of a
sector page must be attributed to some structure of the data file, as a
phone or a fax: a structure dropped by the sector parser shows up as a
phone of the PDF that the app never displays.

Both checks cover the Psycom guides only: records with a "g" key come from
other documents (Hauts-de-France, see parser/hdf_parser.py and
tests/test_hdf_parser.py).

Skipped when the PDFs are not downloaded (they are not committed, run
`python parser/build_data.py download`).
"""

import collections

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

from build_data import guide_path  # noqa: E402
from index_parser import CODE_RE, merge_star_codes  # noqa: E402
from pdf_fonts import open_pdf  # noqa: E402
from pdf_layout import horizontal_words  # noqa: E402
from sector_parser import extract_phones, is_section_end, page_lines  # noqa: E402


def rows_per_page(data: dict) -> collections.Counter:
    """Counter({(dept, pdf page): street + commune index rows})."""
    out: collections.Counter = collections.Counter()
    # The pieces of a guide row split by the GHU Paris map (ghu_map.py,
    # "q": the guide's qualifier) count as that one row.
    split = set()
    for s in data["streets"]:
        key = (data["communes"][s[1]]["d"], s[6])
        if len(s) > 7 and "q" in s[7]:
            if (key, s[0], s[7]["q"]) in split:
                continue
            split.add((key, s[0], s[7]["q"]))
        out[key] += 1
    for c in data["communes"]:
        if "g" in c:
            continue
        for p in c["parts"]:
            out[(c["d"], p["page"])] += 1
    return out


def count_codes(page: fitz.Page) -> int:
    """Sector codes printed on a page, footnotes excluded.

    The Paris footnote "* A : Rattachement au pôle adultes 5e, 6e et 7e
    arrondissements : Secteur 75I09 Sud" holds two code-like words that are
    not a row, so its line is skipped.
    """
    words = horizontal_words(page)
    foot = [w.yc for w in words if w.text == "Rattachement"]
    texts = [w.text for w in words if not any(abs(w.yc - y) < 3 for y in foot)]
    return sum(bool(CODE_RE.match(t)) for t in merge_star_codes(texts))


def test_index_rows_match_pdf_codes(data: dict) -> None:
    per_page = rows_per_page(data)
    depts = {d for d, _ in per_page}
    missing = [d for d in depts if not guide_path(d).exists()]
    if missing:
        pytest.skip(f"PDFs not downloaded for {sorted(missing)}")
    docs = {d: open_pdf(guide_path(d)) for d in depts}
    mismatches = []
    for (dept, page), n in sorted(per_page.items()):
        codes = count_codes(docs[dept][page - 1])
        if codes != 2 * n:
            mismatches.append((dept, page, n, codes))
    assert mismatches == []


def test_cpoa_phones_on_source_page(data: dict) -> None:
    """The CPOA block (hardcoded in guides.CPOA) is still on its page."""
    cpoa = data["cpoa"]
    path = guide_path(cpoa["d"])
    if not path.exists():
        pytest.skip("PDF not downloaded")
    text = open_pdf(path)[cpoa["page"] - 1].get_text()
    assert "CPOA" in text
    # The PDF separates digit pairs with thin spaces: compare normalized
    # numbers, as the sector parser does.
    printed = {p for line in text.splitlines() for p in extract_phones(line)}
    assert set(cpoa["phones"]) <= printed


def sector_section_phones(page: fitz.Page) -> list[str]:
    """Phones printed between "SOINS SECTORISÉS" and the next section header.

    The other sections of a sector page (intersectorial or non-sectorized
    structures, associations) are not shown by the app, so their phones are
    not expected in the data file.
    """
    out: list[str] = []
    inside = False
    for ln in page_lines(page):
        if ln.startswith("SOINS SECTORIS"):
            inside = True
        elif inside and is_section_end(ln):
            inside = False
        elif inside:
            out += extract_phones(ln)
    return out


def test_every_sector_phone_is_attributed(data: dict) -> None:
    """E.g. "URGENCES PSYCHIATRIQUES - CENTRE HOSPITALIER D'ARGENTEUIL"
    (95I01) once ended its block as if it were the "URGENCES" section
    header, and its phone 01 34 23 20 01 was shown nowhere.

    Only the pages of sectors with their own block are scanned: a block that
    continues on the next page is not checked past the page break. Neither
    are those of sectors whose guide CMP was replaced by a newer fiche
    (pdf_sources.py "first": a structure citing its own "g"), the guide's
    phone of that CMP being dropped on purpose, nor the pages they share with
    another sector (Paris page 165: 75G17 and 75G18, whose guide CMP gave way
    to the Saint-Didier fiche).
    """
    known: dict[str, set[str]] = collections.defaultdict(set)
    pages: dict[str, set[int]] = collections.defaultdict(set)
    replaced: dict[str, set[int]] = collections.defaultdict(set)
    for s in data["sectors"].values():
        if "g" in s:
            continue
        for st in s["st"]:
            known[s["d"]] |= set(st["p"]) | set(st.get("f", []))
        if any("g" in st for st in s["st"]):
            replaced[s["d"]].add(s["page"])
        elif s["own"]:
            pages[s["d"]].add(s["page"])
    pages = {d: p - replaced[d] for d, p in pages.items()}
    missing_pdfs = [d for d in pages if not guide_path(d).exists()]
    if missing_pdfs:
        pytest.skip(f"PDFs not downloaded for {sorted(missing_pdfs)}")
    lost = []
    for dept, dept_pages in sorted(pages.items()):
        doc = open_pdf(guide_path(dept))
        for page in sorted(dept_pages):
            lost += [(dept, page, p) for p in sector_section_phones(doc[page - 1]) if p not in known[dept]]
    assert lost == []
