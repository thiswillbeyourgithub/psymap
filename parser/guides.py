"""
The Psycom guides of Île-de-France (GUIDES: URL, archive, hash of each
PDF), the CPOA they all print and the communes they list that have since
merged into another.
"""

from __future__ import annotations

from pathlib import Path

from paths import PDF_DIR

# Psycom "Guide santé mentale" of each Île-de-France department.
# Listed on https://www.psycom.org/sorienter/les-guides-sante-mentale/
# "archive" is a Wayback Machine copy of the same file (same SHA-256, checked
# by the `check-sources` command), linked next to every source link so a
# result can still be checked if the publisher removes or replaces the PDF.
# The "id_" form serves the raw PDF, without the Wayback banner frame, so
# "#page=N" works on it like on the original.
# The 95 guide used to be at .../PSYCOM-GS95-WEB.pdf, which now redirects
# (301) to the same file under the name below.
# sha256 is the hash of the PDF the parsers were written and tested against:
# the parsers rely on the exact layout of each edition (see parser/*.py), so
# a different file (new edition uploaded at the same URL) is refused unless
# PSYMAP_ALLOW_PDF_HASH_MISMATCH is set, and then the tests tell what broke.
GUIDES: dict[str, dict[str, str]] = {
    "75": {
        "title": "Paris",
        "edition": "2021",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/Guide-75-PSYCOM_2021_WEB.pdf",
        "archive": "https://web.archive.org/web/20240831043950id_/https://www.psycom.org/wp-content/uploads/2024/04/Guide-75-PSYCOM_2021_WEB.pdf",
        "sha256": "5476a6714b61c1a2aa8dfacef9dc02358dc1f510f6b4734e677f56475680653b",
    },
    "77": {
        "title": "Seine-et-Marne",
        "edition": "2025",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide77_2025_WEB2.pdf",
        "archive": "https://web.archive.org/web/20261214113143id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide77_2025_WEB2.pdf",
        "sha256": "b57b3d64583f05c2c60b605fd5f1f3d2da56150130863c8edba6d1e82af9250b",
    },
    "78": {
        "title": "Yvelines",
        "edition": "2026",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide78_2026_WEB.pdf",
        "archive": "https://web.archive.org/web/20261214113216id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide78_2026_WEB.pdf",
        "sha256": "ad288a7ace7c7bd10e12996dfc3cf7c41c4fdf2a506b0e507551c7ba9119e770",
    },
    "91": {
        "title": "Essonne",
        "edition": "2026",
        "url": "https://www.psycom.org/wp-content/uploads/2026/10/PSYCOM_Guide91_WEB.pdf",
        "archive": "https://web.archive.org/web/20261214113230id_/https://www.psycom.org/wp-content/uploads/2026/10/PSYCOM_Guide91_WEB.pdf",
        "sha256": "71bcecdaeb44a39adffb1ca107e4c8fac1beb21e1c05a7fd4b0fa62b76eb77b3",
    },
    "92": {
        "title": "Hauts-de-Seine",
        "edition": "2018",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS92_2018_web.pdf",
        "archive": "https://web.archive.org/web/20261214113056id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS92_2018_web.pdf",
        "sha256": "35d21645b1cc546385f95d81af4bfce9641388016136d7d339c10d2b2be3e19b",
    },
    "93": {
        "title": "Seine-Saint-Denis",
        "edition": "2022",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide93_2022_WEB.pdf",
        "archive": "https://web.archive.org/web/20240830170044id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide93_2022_WEB.pdf",
        "sha256": "e6fdd1d7ab99e76c0a282297c322c8500da1550aa57e0a244919c9afbefa8dc5",
    },
    "94": {
        "title": "Val-de-Marne",
        "edition": "2018",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS94_2018_WEB.pdf",
        "archive": "https://web.archive.org/web/20240925211511id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_GS94_2018_WEB.pdf",
        "sha256": "a2678e38169e36e8f1a809ca92af2b3e899f0cadbb69f67618ffb237ae6ed7b4",
    },
    "95": {
        "title": "Val-d'Oise",
        "edition": "2025",
        "url": "https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide95_WEB.pdf",
        "archive": "https://web.archive.org/web/20261214113132id_/https://www.psycom.org/wp-content/uploads/2024/04/PSYCOM_Guide95_WEB.pdf",
        "sha256": "49d0087190b620192c83514cda6034c13cca9476c4c3baa2dba000412ba81391",
    },
}

# Regional psychiatric emergency service, shown by the web app whenever an
# address or a sector cannot be found ("call the CPOA"). It is not a sector,
# so the sector parser never sees it; every guide prints the same block
# (e.g. Paris guide p. 157 of the PDF, 95 guide p. 49), the Paris one is used
# as the source. tests/test_pdf_consistency.py checks that this page still
# carries these phone numbers, so a new edition of the guide that changes them
# fails the tests instead of silently showing stale numbers.
CPOA: dict = {
    "name": "Centre psychiatrique d'orientation et d'accueil (CPOA)",
    "addr": "Hôpital Sainte-Anne, 1, rue Cabanis, 75014 Paris",
    "phones": ["01 45 65 81 09", "01 45 65 81 10"],
    "note": "Urgences psychiatriques régionales, à partir de 16 ans, 24 heures sur 24, 7 jours sur 7.",
    "d": "75",
    "page": 157,
}

# Communes printed in a guide that have since merged into another commune.
# They are kept as a part of the new commune (their sectors did not change).
# - Pierrefitte-sur-Seine merged into Saint-Denis on 2025-01-01 (its postcode
#   93380 is now listed under Saint-Denis by geo.api).
# - Gouzangrez no longer exists in geo.api and its postcode 95450 is now
#   listed under Commeny, which is in the same sectors (95G12 / 95I02).
MERGED_COMMUNES: dict[str, dict[str, str]] = {
    "93": {"pierrefitte sur seine": "Saint-Denis"},
    "95": {"gouzangrez": "Commeny"},
}


def guide_path(dept: str) -> Path:
    """
    Local path of the PDF of a department guide.

    Parameters
    ----------
    dept : str
        Department number.

    Returns
    -------
    Path
        Path in the data directory, named like the remote file.
    """
    return PDF_DIR / GUIDES[dept]["url"].rsplit("/", 1)[1]
