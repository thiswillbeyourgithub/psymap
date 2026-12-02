"""
Cross-check web/data.jsonl against the PDFs themselves.

Every row of a guide index (street or commune) carries exactly two sector
codes: adult and child. So on each index page, counting the code-looking
words of the PDF directly, without the table parser, must give twice the
number of rows the build extracted from that page. A dropped or duplicated
row shows up as a mismatch on its page.

Skipped when the PDFs are not downloaded (they are not committed, run
`python parser/build_data.py download`).
"""

import collections

import pytest

pytest.importorskip("fitz")
import fitz  # noqa: E402

from build_data import guide_path  # noqa: E402
from index_parser import CODE_RE, merge_star_codes  # noqa: E402
from pdf_layout import horizontal_words  # noqa: E402
from sector_parser import extract_phones  # noqa: E402


def rows_per_page(data: dict) -> collections.Counter:
    """Counter({(dept, pdf page): street + commune index rows})."""
    out: collections.Counter = collections.Counter()
    for s in data["streets"]:
        out[(data["communes"][s[1]]["d"], s[6])] += 1
    for c in data["communes"]:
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
    docs = {d: fitz.open(guide_path(d)) for d in depts}
    mismatches = []
    for (dept, page), n in sorted(per_page.items()):
        codes = count_codes(docs[dept][page - 1])
        if codes != 2 * n:
            mismatches.append((dept, page, n, codes))
    assert mismatches == []


def test_cpoa_phones_on_source_page(data: dict) -> None:
    """The CPOA block (hardcoded in build_data.CPOA) is still on its page."""
    cpoa = data["cpoa"]
    path = guide_path(cpoa["d"])
    if not path.exists():
        pytest.skip("PDF not downloaded")
    text = fitz.open(path)[cpoa["page"] - 1].get_text()
    assert "CPOA" in text
    # The PDF separates digit pairs with thin spaces: compare normalized
    # numbers, as the sector parser does.
    printed = {p for line in text.splitlines() for p in extract_phones(line)}
    assert set(cpoa["phones"]) <= printed
