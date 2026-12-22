"""
HTTP helpers shared by the build (build_data.fetch_bytes) and the fetch
scripts (fetch_anap.py, fetch_finess.py, fetch_*_streets.py).
"""

import gzip
import urllib.parse
import urllib.request

# Some servers refuse the Python user agent (GHU Paris answers 403, the
# Tableau server and INSEE refuse some non-browser ones): every request
# looks like a browser's.
BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def get(url: str, timeout: int = 120, data: dict[str, str] | None = None) -> bytes:
    """
    The body of a GET request, or of a POST of the form `data` if given,
    with a browser user agent.

    The body is asked gzipped (a search page of the EPSM de la Sarthe weighs
    850 kB, 150 kB gzipped) and returned decompressed.
    """
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, body, headers={"User-Agent": BROWSER_UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        return gzip.decompress(body) if resp.headers.get("Content-Encoding") == "gzip" else body
