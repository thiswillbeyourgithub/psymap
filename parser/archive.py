"""
Wayback Machine captures of the web pages of PDF_SOURCES still marked
"archive_pending" (`build_data.py archive`).

A Santé.fr fiche or a hospital page is transcribed from a direct download of
the live page, and its entry waits with "archive_pending": True (see
pdf_sources.py) because Save Page Now (SPN) often refuses captures for hours
(a rate limit shared by all its users, outages). This command takes the
captures later, for every pending entry, least recently tried first:

1. if the Wayback Machine already has a capture of the URL taken since the
   page was queued (an earlier SPN request whose answer timed out), use it,
   else ask SPN for one (GET https://web.archive.org/save/<url>, which
   redirects to /web/<14-digit timestamp>/<url> once captured);
2. download the raw capture (/web/<timestamp>id_/<url>) over the local copy, a
   different previous copy kept as `<name>.pre-archive` (`replace_copy`);
3. rewrite the entry in its data/sources/*.json file: "archive_pending" becomes "archive"
   and "pinned", "sha256" becomes the capture's (`pin`).

The rows transcribed from the page are left alone: the build checks them
against the new file, so a page that changed since its transcription fails
the tests instead of going unnoticed. Hence: build and run the tests after.

The state of each pending page is kept in ARCHIVE_LOG_FILE, a git-ignored
markdown table, so a page SPN keeps refusing cannot go stale unseen:

    | key | url | added | last check | attempts | last result |
    |---|---|---|---|---|---|
    | sante-fr-cmp-acampado-chateaurenard-13g27 | https://www.sante.fr/... | 2026-12-23 00:40 | - | 0 | - |

A row is added the first time the command sees the entry pending and
dropped once it is pinned. Dates are UTC.

The log also holds "watch" rows, whose key is not a PDF_SOURCES key: pages
to capture that are no table entry (the street tools whose answers the
fetch_*_streets.py scripts save, a page whose capture triggers a TODO
change). They are added with `archive --watch KEY URL`, tried like the
pending entries, and once captured stay in the log with "captured
<timestamp>" until removed by hand.

Developed with Claude Code.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

from downloads import BROWSER_UA, NoRedirect, get
from pdf_sources import update_source

LOG_COLUMNS = ["key", "url", "added", "last check", "attempts", "last result"]
LOG_HEADER = (
    "# Pages en attente d'archivage Save Page Now\n\n"
    "Tenu par `python parser/build_data.py archive` : une ligne par source `archive_pending` de "
    "data/sources/, supprimée dès que sa capture est épinglée, et une ligne par page "
    "suivie (`archive --watch`), gardée avec « captured <horodatage> » jusqu'à suppression à la main. "
    "Dates en UTC.\n\n"
)
# The 14-digit timestamp of a Wayback capture URL, e.g. "20261223004012" in
# https://web.archive.org/web/20261223004012/https://www.sante.fr/...
CAPTURE_TS = re.compile(r"/web/(\d{14})/")


def now() -> str:
    """The current UTC time as the log writes it, e.g. "2026-12-23 00:40"."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")


def pending_sources(sources: dict[str, dict]) -> dict[str, str]:
    """
    The entries waiting for their capture, the answers to a form ("form")
    left out: a capture of their URL would only hold the empty form.

    Examples
    --------
    >>> pending_sources({"a": {"url": "u", "archive_pending": True}, "b": {"url": "v", "archive": "w"},
    ...                  "f": {"url": "u", "archive_pending": True, "form": True}})
    {'a': 'u'}
    """
    return {key: meta["url"] for key, meta in sources.items() if meta.get("archive_pending") and not meta.get("form")}


def read_log(path: Path) -> list[dict[str, str]]:
    """The rows of the log (see the module docstring), [] if it does not exist."""
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == len(LOG_COLUMNS) and cells[0] not in ("key", "---"):
            rows.append(dict(zip(LOG_COLUMNS, cells)))
    return rows


def write_log(path: Path, rows: list[dict[str, str]]) -> None:
    """
    Write the log atomically (a run interrupted mid-write keeps the old one).
    A symlinked log (a worktree pointing at the main checkout's) stays a link:
    the file it points to is the one replaced.
    """
    path = path.resolve()
    out = LOG_HEADER + "| " + " | ".join(LOG_COLUMNS) + " |\n|" + "---|" * len(LOG_COLUMNS) + "\n"
    out += "".join("| " + " | ".join(r[c] for c in LOG_COLUMNS) + " |\n" for r in rows)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(out, encoding="utf-8")
    tmp.replace(path)


def new_row(key: str, url: str, added: str) -> dict[str, str]:
    """A log row never tried."""
    return dict(zip(LOG_COLUMNS, [key, url, added, "-", "0", "-"]))


def sync_log(
    rows: list[dict[str, str]], pending: dict[str, str], keys: set[str], added: str
) -> list[dict[str, str]]:
    """
    The log rows of the pending entries, then the watch rows (keys not in
    `keys`, the PDF_SOURCES keys): rows of entries no longer pending are
    dropped, new entries get a row dated `added`.

    Examples
    --------
    >>> rows = [new_row("a", "u", "d0"), new_row("pinned", "x", "d0"), new_row("w", "y", "d0")]
    >>> [(r["key"], r["added"]) for r in sync_log(rows, {"a": "u", "b": "v"}, {"a", "b", "pinned"}, "d1")]
    [('a', 'd0'), ('b', 'd1'), ('w', 'd0')]
    """
    known = {r["key"]: r for r in rows if r["key"] in pending}
    out = [known.get(key) or new_row(key, url, added) for key, url in pending.items()]
    return out + [r for r in rows if r["key"] not in keys]


def to_try(row: dict[str, str]) -> bool:
    """Whether the row still waits for a capture (a captured watch row does not)."""
    return not row["last result"].startswith("captured")


def capture_timestamp(location: str) -> str | None:
    """
    The timestamp of a Wayback capture URL, None if it is not one (SPN
    redirects to an error page when it refuses).

    Examples
    --------
    >>> capture_timestamp("https://web.archive.org/web/20261223004012/https://www.sante.fr/x")
    '20261223004012'
    >>> capture_timestamp("https://web.archive.org/save/error") is None
    True
    """
    m = CAPTURE_TS.search(location)
    return m.group(1) if m else None


def save_page_now(url: str, timeout: int = 150) -> str | None:
    """
    Ask SPN for a capture of `url`, return its timestamp, or None if SPN
    refused or failed.

    SPN answers the GET with a redirect to the new capture: the redirect is
    read, not followed (the capture itself is downloaded raw, with id_).
    """
    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(f"https://web.archive.org/save/{url}", headers={"User-Agent": BROWSER_UA})
    try:
        with opener.open(req, timeout=timeout) as resp:
            location = resp.headers.get("Location") or resp.geturl()
    except urllib.error.HTTPError as e:
        location = e.headers.get("Location") or ""
    except OSError as e:
        logger.warning(f"SPN {url}: {e!r}")
        return None
    return capture_timestamp(location)


def capture_since(url: str, since: str) -> str | None:
    """
    The timestamp of the Wayback capture of `url` closest to `since` (a log
    date, "2026-12-23 00:40"), if it was taken on that day or later, else None.
    """
    day = since[:10].replace("-", "")
    query = urllib.parse.urlencode({"url": url, "timestamp": day})
    try:
        found = json.loads(get(f"https://archive.org/wayback/available?{query}", timeout=60))
    except (OSError, ValueError) as e:
        logger.warning(f"Wayback availability {url}: {e!r}")
        return None
    ts = (found.get("archived_snapshots", {}).get("closest") or {}).get("timestamp", "")
    return ts if len(ts) == 14 and ts[:8] >= day else None


def pin(entry: dict, ts: str, sha: str) -> dict:
    """
    The pending entry `entry` pinned to its capture `ts`: "archive" and
    "pinned" replace "archive_pending" (at its place in the entry), the
    capture's hash replaces the live copy's.

    Examples
    --------
    >>> pin({"url": "https://x.fr/p", "archive_pending": True, "sha256": "0" * 64}, "20261223004012", "a" * 64)
    ... # doctest: +NORMALIZE_WHITESPACE
    {'url': 'https://x.fr/p', 'archive': 'https://web.archive.org/web/20261223004012id_/https://x.fr/p',
     'pinned': 'archive', 'sha256': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'}
    """
    if not entry.get("archive_pending"):
        raise ValueError(f"{entry['url']}: not pending")
    out: dict = {}
    for field, value in entry.items():
        if field == "archive_pending":
            out |= {"archive": f"https://web.archive.org/web/{ts}id_/{entry['url']}", "pinned": "archive"}
        else:
            out[field] = sha if field == "sha256" else value
    return out


def archive_pending(
    *, sources: dict[str, dict], sources_dir: Path, log: Path, local_path, hours: float, pause: int
) -> int:
    """
    Capture and pin the pending entries, and capture the watch rows, until
    none is left or `hours` have passed. Returns the number of entries
    pinned.

    Two failures in a row end a round (SPN limits are global, so the next
    pages would fail too; one failure may be the site), then `pause` seconds
    of sleep before the next round. `sources` is PDF_SOURCES as imported at
    start, `sources_dir` the data/sources directory whose files the pinned
    entries are rewritten in (pdf_sources.update_source), and
    `local_path(key)` the local copy of an entry (pdf_sources.source_path).
    """
    end = time.time() + hours * 3600
    done: set[str] = set()

    def sync() -> list[dict[str, str]]:
        pending = {k: u for k, u in pending_sources(sources).items() if k not in done}
        rows = sync_log(read_log(log), pending, set(sources), now())
        write_log(log, rows)
        return [r for r in rows if to_try(r)]

    while rows := sync():
        fails = 0
        for row in sorted(rows, key=lambda r: r["last check"]):
            ts = capture_since(row["url"], row["added"]) or save_page_now(row["url"])
            result = "SPN failed"
            if ts and row["key"] not in sources:
                result = f"captured {ts}"
            elif ts:
                try:
                    body = get(f"https://web.archive.org/web/{ts}id_/{row['url']}")
                except OSError as e:
                    result = f"capture {ts} not downloaded"
                    logger.warning(f"{row['key']}: {result} ({e!r})")
                else:
                    sha = replace_copy(local_path(row["key"]), body)
                    update_source(row["key"], lambda entry: pin(entry, ts, sha), sources_dir)
                    result = "pinned"
                    done.add(row["key"])
            record_try(log, row["key"], result)
            logger.info(f"{row['key']}: {result}")
            fails = 0 if ts else fails + 1
            if fails >= 2 or time.time() > end:
                break
            time.sleep(15)
        if time.time() > end:
            left = len(sync())
            logger.info(f"time is up, {len(done)} pinned, {left} left in {log}")
            return len(done)
        time.sleep(pause)
    logger.info(f"no page left to archive, {len(done)} pinned")
    return len(done)


def replace_copy(path: Path, body: bytes) -> str:
    """
    Write the capture `body` over the local copy `path` and return its
    SHA-256. A different previous copy is kept as `<name>.pre-archive`
    next to it: when the capture no longer holds the transcribed rows
    (page changed, or the copy was the answer to a click the capture
    cannot replay, see "form"), the tests fail and that copy is what
    the transcription was made from.

    Examples
    --------
    >>> import tempfile
    >>> d = Path(tempfile.mkdtemp())
    >>> (d / "p.html").write_bytes(b"live") and None
    >>> replace_copy(d / "p.html", b"live")[:8], sorted(f.name for f in d.iterdir())
    ('247610f4', ['p.html'])
    >>> replace_copy(d / "p.html", b"capture")[:8], (d / "p.html.pre-archive").read_bytes()
    ('460ee6aa', b'live')
    """
    if path.exists() and path.read_bytes() != body:
        path.replace(path.with_name(path.name + ".pre-archive"))
    path.write_bytes(body)
    return hashlib.sha256(body).hexdigest()


def watch(log: Path, key: str, url: str) -> None:
    """Add a watch row (see the module docstring), unless the key is logged already."""
    rows = read_log(log)
    if key in {r["key"] for r in rows}:
        raise ValueError(f"{key} is already in {log}")
    write_log(log, rows + [new_row(key, url, now())])


def record_try(log: Path, key: str, result: str) -> None:
    """Record a try in the log, re-read first so rows written meanwhile are kept."""
    rows = read_log(log)
    for r in rows:
        if r["key"] == key:
            r.update({"last check": now(), "attempts": str(int(r["attempts"]) + 1), "last result": result})
    write_log(log, rows)
