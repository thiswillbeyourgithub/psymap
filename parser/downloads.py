"""
HTTP helpers shared by the build (source_files.fetch_bytes wraps get) and the fetch
scripts (fetch_anap.py, fetch_finess.py, fetch_*_streets.py).
"""

import gzip
import http.client
import time
import urllib.error
import urllib.parse
import urllib.request

from loguru import logger

# Some servers refuse the Python user agent (GHU Paris answers 403, the
# Tableau server and INSEE refuse some non-browser ones): every request
# looks like a browser's.
BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def get(url: str, timeout: int = 120, data: dict[str, str] | None = None, headers: dict[str, str] | None = None, tries: int = 1, pause: int = 30) -> bytes:
    """
    The body of a GET request, or of a POST of the form `data` if given,
    with a browser user agent and the extra `headers` (the Drupal AJAX
    forms of fetch_pp33_communes.py answer an empty result without
    "X-Requested-With").

    The body is asked gzipped (a search page of the EPSM de la Sarthe weighs
    850 kB, 150 kB gzipped) and returned decompressed. A request failing
    (a server timing out once every few hundred requests, a body cut short)
    is sent again after a growing pause (`pause` seconds, then twice that,
    ...), up to `tries` times in all; the last failure is raised.
    """
    for attempt in range(1, tries):
        try:
            return get_once(url, timeout, data, headers)
        except (OSError, http.client.HTTPException) as e:
            logger.warning(f"{url}: {e!r}, try {attempt + 1} of {tries} in {pause * attempt} s")
            time.sleep(pause * attempt)
    return get_once(url, timeout, data, headers)


def get_once(url: str, timeout: int, data: dict[str, str] | None, headers: dict[str, str] | None) -> bytes:
    """
    One try of get. The GHU Paris server sometimes stops mid-body
    (http.client.IncompleteRead), and the Wayback Machine sometimes ends a
    body early without any error: a body shorter than its Content-Length
    raises IncompleteRead too, so no caller ever sees a truncated file.
    """
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, body, headers={"User-Agent": BROWSER_UA, "Accept-Encoding": "gzip", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        expected = resp.headers.get("Content-Length")
        encoding = resp.headers.get("Content-Encoding")
    if expected is not None and len(body) != int(expected):
        raise http.client.IncompleteRead(partial=body, expected=int(expected) - len(body))
    return gzip.decompress(body) if encoding == "gzip" else body


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Hand a redirect back as an HTTPError instead of following it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def redirect_target(url: str, data: dict[str, str], timeout: int = 60) -> str:
    """
    The Location a POST of the form `data` redirects to, not followed (the
    GHT Psychiatrie NPDC tool redirects to a result page whose URL names the
    CMP, and many streets share it).
    """
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode(), headers={"User-Agent": BROWSER_UA})
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=timeout) as resp:
            raise ValueError(f"{url}: no redirect (status {resp.status})")
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return urllib.parse.urljoin(url, e.headers["Location"])
        raise
