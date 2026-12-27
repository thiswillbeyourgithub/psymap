"""
Download and hash check of the source files (Psycom guides, PDF_SOURCES),
and the check of their URLs and Wayback copies (`check-sources`).
"""

from __future__ import annotations

import gzip
import hashlib
import http.client
import os
import time
import urllib.request
from pathlib import Path

import click
from loguru import logger

from downloads import BROWSER_UA
from pdf_sources import PDF_SOURCES, source_path
from paths import PDF_DIR
from guides import GUIDES, guide_path


def env_flag(name: str) -> bool:
    """
    Whether an environment variable is set to a true value.

    Parameters
    ----------
    name : str
        Variable name, e.g. "PSYMAP_DOWNLOAD_PDFS".

    Returns
    -------
    bool
        True for "1", "true", "yes", "on" (any case), False when unset or
        anything else, so that `VAR=0` really means off.
    """
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def sha256(path: Path) -> str:
    """Hex SHA-256 of a file, read by chunks (the PDFs weigh up to 7 MB)."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_bytes(*, url: str, attempts: int = 3) -> bytes:
    """
    Download a whole file into memory, retrying when the server cuts the
    response short.

    The GHU Paris server sometimes stops after ~4 MB of its 4.3 MB guide
    (http.client.IncompleteRead): each attempt reads the whole body, so the
    callers never see a truncated file (fetch_pdf writes only a complete
    body, check-sources hashes only a complete body). The Wayback Machine
    sometimes ends a body early without any error: a body shorter than its
    Content-Length counts as cut too. It also answers 429 when asked for
    several files in a row, hence the growing pause between attempts (2 s,
    then 4 s, ...). Some of its captures come gzip-encoded even unasked
    (Content-Encoding: gzip, which urllib keeps as is): the body is
    decompressed, so a local copy and its sha256 are the page itself.

    Parameters
    ----------
    url : str
        Address of the file.
    attempts : int
        Number of tries before giving up.

    Returns
    -------
    bytes
        The body.

    Raises
    ------
    OSError
        The last network error (http.client.IncompleteRead is one) when
        every attempt failed.
    """
    logger.info(f"downloading {url}")
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read()
                expected = resp.headers.get("Content-Length")
                encoding = resp.headers.get("Content-Encoding")
            if expected is not None and len(body) != int(expected):
                raise http.client.IncompleteRead(partial=body, expected=int(expected) - len(body))
            return gzip.decompress(body) if encoding == "gzip" else body
        except (OSError, http.client.HTTPException) as e:
            logger.warning(f"{url}: attempt {attempt}/{attempts} failed ({e!r})")
            if attempt == attempts:
                raise OSError(f"{url}: download failed: {e!r}") from e
            time.sleep(2 * attempt)
    raise AssertionError("unreachable: the last attempt returns or raises")


def fetch_pdf(*, url: str, path: Path, attempts: int = 3) -> None:
    """
    Download a PDF to a file (see fetch_bytes for the retries).

    Parameters
    ----------
    url : str
        Address of the PDF.
    path : Path
        Where to write it.
    attempts : int
        Number of tries before giving up.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fetch_bytes(url=url, attempts=attempts))


def check_pdf(*, path: Path, expected: str, label: str) -> None:
    """
    Check the SHA-256 of a downloaded PDF.

    Parameters
    ----------
    path : Path
        The PDF.
    expected : str
        Hex SHA-256 of the file the parsers were written against.
    label : str
        What the PDF is, for the messages ("75", "hdf-arrete").

    Raises
    ------
    click.ClickException
        On a mismatch, unless PSYMAP_ALLOW_PDF_HASH_MISMATCH is set (then
        only a warning is logged).
    """
    got = sha256(path)
    if got == expected:
        return
    msg = f"{label}: {path.name} has SHA-256 {got}, expected {expected} (new edition?)"
    if env_flag("PSYMAP_ALLOW_PDF_HASH_MISMATCH"):
        logger.warning(msg + ": used anyway (PSYMAP_ALLOW_PDF_HASH_MISMATCH), run the tests")
        return
    raise click.ClickException(msg + ". Set PSYMAP_ALLOW_PDF_HASH_MISMATCH=1 to use it anyway.")


def required_pdfs() -> dict[str, tuple[Path, dict[str, str]]]:
    """
    Every PDF the build cannot do without: the Psycom guides, then the
    regional documents (pdf_sources.PDF_SOURCES).

    Both tables share the "url" and "sha256" keys, so one download and check
    path serves them all (ensure_pdfs, `download`). The GHU Paris guide,
    source of the search aliases, is the "ghu-paris-guide-2024" entry.

    Returns
    -------
    dict[str, tuple[Path, dict[str, str]]]
        {label: (local path, entry with "url" and "sha256")}, e.g.
        ``{"75": (Path(".../Guide-75-PSYCOM_2021_WEB.pdf"), GUIDES["75"]),
        "hdf-arrete": (Path(".../raa-hdf-2024-110.pdf"), PDF_SOURCES["hdf-arrete"])}``.
    """
    out = {dept: (guide_path(dept), meta) for dept, meta in GUIDES.items()}
    out.update({key: (source_path(key), meta) for key, meta in PDF_SOURCES.items()})
    return out


def get_pdf(*, label: str, path: Path, meta: dict[str, str], force: bool = False) -> None:
    """
    Download a PDF unless it is already there (or `force`), then check it.

    Parameters
    ----------
    label : str
        What the PDF is, for the messages ("75", "hdf-arrete").
    path : Path
        Local path.
    meta : dict[str, str]
        Entry with the "url" and the expected "sha256".
    force : bool
        Download even when the file exists.
    """
    if path.exists() and not force:
        logger.info(f"{label}: {path.name} already there")
    elif meta.get("archive_pending"):
        logger.warning(f"{label}: {path.name} missing, and its live page cannot give the pinned file back "
                       "(pdf_sources archive_pending): kept without its copy until the Wayback capture is pinned")
        return
    else:
        fetch_pdf(url=meta[pinned_copy(meta)], path=path)
    check_pdf(path=path, expected=meta["sha256"], label=label)


def pinned_copy(meta: dict[str, str]) -> str:
    """
    Which copy of a source holds the pinned file: "url", or "archive" for a
    web page (pdf_sources.PDF_SOURCES "pinned"), whose live copy changes at
    every load (cookies banner, tokens) while its Wayback capture does not.

    Examples
    --------
    >>> pinned_copy({"url": "u"}), pinned_copy({"url": "u", "pinned": "archive"})
    ('url', 'archive')
    """
    return meta.get("pinned", "url")


def ensure_pdfs() -> None:
    """
    Make sure every required PDF (see required_pdfs) is present and is the
    expected file.

    Missing PDFs are downloaded when PSYMAP_DOWNLOAD_PDFS is set, else the
    build stops with the list of missing files (all of them at once, so one
    `download` fixes everything).
    """
    pdfs = required_pdfs()
    missing = [label for label, (path, meta) in pdfs.items() if not path.exists() and not meta.get("archive_pending")]
    if missing and not env_flag("PSYMAP_DOWNLOAD_PDFS"):
        raise click.ClickException(
            f"missing PDFs for {', '.join(missing)} in {PDF_DIR}: run the `download` command "
            "or set PSYMAP_DOWNLOAD_PDFS=1"
        )
    for label, (path, meta) in pdfs.items():
        get_pdf(label=label, path=path, meta=meta)


def source_status(*, meta: dict[str, str], path: Path, fetch=fetch_bytes) -> dict[str, str]:
    """
    Whether the online copies of a source still serve the pinned file.

    The pinned file is the one of "sha256", the parsers were written against
    it. Three copies are compared with it: the local one (data/, kept in
    case the publisher removes the PDF), the publisher's "url" and the
    Wayback Machine "archive". Each comes out as one word, e.g.
    ``{"local": "ok", "url": "ok", "archive": "different (b04efdad...)"}``:

    - "ok": same SHA-256;
    - "different (<first hash chars>)": another file (new edition, or a
      truncated copy, as the GHU guide snapshot);
    - "unreachable (<error>)": network or HTTP error (a 404 means the
      publisher moved or removed it: update "url", the archive still works);
    - "missing": no local copy (run `download`), or no "archive" entry.

    For a web page pinned to its archive (pinned_copy), the live "url" is
    only checked to answer: "ok" when reachable.

    Parameters
    ----------
    meta : dict[str, str]
        Source entry with "url", "sha256" and possibly "archive".
    path : Path
        Local copy.
    fetch : callable
        fetch_bytes, replaced by a fake in the tests (no network).

    Returns
    -------
    dict[str, str]
        {"local": ..., "url": ..., "archive": ...}.
    """
    def verdict(digest: str) -> str:
        return "ok" if digest == meta["sha256"] else f"different ({digest[:8]}...)"

    out = {"local": verdict(sha256(path)) if path.exists() else "missing"}
    for key in ("url", "archive"):
        if not meta.get(key):
            out[key] = "missing"
            continue
        try:
            body = fetch(url=meta[key])
            live_page = key == "url" and pinned_copy(meta) == "archive"
            out[key] = "ok" if live_page else verdict(hashlib.sha256(body).hexdigest())
        except OSError as e:
            out[key] = f"unreachable ({e})"
    return out
